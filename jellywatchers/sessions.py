"""Склейка сессий, которые на самом деле были одним просмотром.

Jellyfin отдаёт у каждой сессии свой ``Session.Id`` и ``DeviceId``. Если
пользователь начал фильм на одном устройстве, а закончил на другом, в БД
появляются две строки. По времени они рядом, belong одному ``(user, item)``
и вместе дают один просмотр. Это правило применяется и к уже накопленным
дублям, и к новым сессиям.
"""

from __future__ import annotations

from .db import Store, parse_iso
from .views import COMPLETE_RATIO

TICKS = 10_000_000
JOIN = " → "


def _join_values(values: list[str]) -> str:
    result: list[str] = []
    for value in values:
        if value and (not result or result[-1] != value):
            result.append(value)
    return JOIN.join(result)


def _end_time(row: dict) -> str:
    return row.get("ended_at") or row.get("last_seen_at") or row.get("started_at") or ""


def is_continuation(
    previous: dict, started, gap_seconds: int, complete_ratio: float = COMPLETE_RATIO
) -> bool:
    """Новая сессия того же (user, item) — продолжение прежней?"""
    try:
        gap = (started - parse_iso(_end_time(previous))).total_seconds()
    except (ValueError, TypeError):
        return False
    prev_complete = float(previous.get("completion") or 0) >= complete_ratio * 100
    return abs(gap) <= gap_seconds and not (prev_complete and gap > 60)


def _merge_chain(store: Store, chain: list[dict], run_ticks: int) -> bool:
    if len(chain) < 2:
        return False
    primary = chain[0]
    run_seconds = run_ticks / TICKS if run_ticks else 0.0

    played = sum(float(row.get("played_seconds") or 0) for row in chain)
    if run_seconds > 0:
        played = min(played, run_seconds)

    max_position = max(
        max(int(row.get("max_position_ticks") or 0), int(row.get("position_ticks") or 0))
        for row in chain
    )
    completion = max(float(row.get("completion") or 0) for row in chain)
    if run_seconds > 0:
        completion = max(completion, max_position * 100.0 / run_seconds)
    completion = min(100.0, round(completion, 2))

    def joined(column: str) -> str:
        return _join_values([str(row.get(column) or "") for row in chain])

    def last(column: str) -> str:
        for row in reversed(chain):
            if row.get(column):
                return str(row[column])
        return ""

    store.execute(
        "UPDATE play_sessions SET started_at=?,ended_at=?,last_seen_at=?,"
        "position_ticks=?,max_position_ticks=?,played_seconds=?,completion=?,"
        "client=?,device=?,device_id=?,play_method=?,ip=?,video_codec=?,audio_codec=?,"
        "transcode_reason=? WHERE id=?",
        (
            min(str(row["started_at"]) for row in chain),
            max(_end_time(row) for row in chain),
            max(str(row.get("last_seen_at") or row["started_at"]) for row in chain),
            int(chain[-1].get("position_ticks") or 0),
            max_position,
            round(played, 3),
            completion,
            joined("client"),
            joined("device"),
            last("device_id"),
            last("play_method"),
            last("ip"),
            last("video_codec"),
            last("audio_codec"),
            last("transcode_reason"),
            primary["id"],
        ),
    )
    for row in chain[1:]:
        store.execute(
            "UPDATE session_devices SET session_id=? WHERE session_id=?",
            (primary["id"], row["id"]),
        )
        store.execute("DELETE FROM play_sessions WHERE id=?", (row["id"],))
    return True


def backfill_session_devices(store: Store) -> dict:
    """Заполнить таблицу устройств данными уже существующих сессий.

    Новые сессии пишут срезы при каждом опросе, поэтому для старых строк, у
    которых срезов ещё нет, берём их итоговые client/device и время.
    """
    rows = store.query(
        "SELECT ps.* FROM play_sessions ps "
        "LEFT JOIN (SELECT DISTINCT session_id FROM session_devices) d "
        "ON d.session_id=ps.id "
        "WHERE d.session_id IS NULL AND ps.played_seconds>0"
    )
    for row in rows:
        client = str(row.get("client") or "")
        device = str(row.get("device") or "")
        device_id = str(row.get("device_id") or "")
        device_key = device_id or f"{client}|{device}"
        store.execute(
            "INSERT INTO session_devices(session_id,user_id,item_id,device_key,client,device,"
            "device_id,play_method,transcode,started_at,last_seen_at,seconds,source) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'legacy')",
            (
                row["id"], row.get("user_id"), row.get("item_id"), device_key,
                client, device, device_id, str(row.get("play_method") or ""),
                1 if row.get("play_method") == "Transcode" else 0,
                row["started_at"], row.get("ended_at") or row["last_seen_at"],
                round(float(row.get("played_seconds") or 0), 3),
            ),
        )
    return {"added": len(rows)}


def merge_continuations(
    store: Store, gap_seconds: int = 900, complete_ratio: float = COMPLETE_RATIO
) -> dict:
    """Объединить соседние сессии одного зрителя и тайтла.

    Порог ``gap_seconds`` — максимальный разрыв между окончанием одной сессии
    и началом следующей (или их пересечение), которые считаются продолжением.
    """
    rows = store.query(
        "SELECT ps.*, i.run_ticks FROM play_sessions ps "
        "LEFT JOIN items i ON i.id=ps.item_id "
        "ORDER BY ps.user_id, ps.item_id, ps.started_at, ps.id"
    )
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        groups.setdefault((row.get("user_id") or "", row.get("item_id") or ""), []).append(row)

    merged = 0
    for group in groups.values():
        chain: list[dict] = []

        def flush() -> None:
            nonlocal merged, chain
            if not chain:
                return
            if _merge_chain(store, chain, int(chain[0].get("run_ticks") or 0)):
                merged += len(chain) - 1
            chain = []

        for row in group:
            if not chain:
                if row.get("ended_at"):
                    chain = [row]
                continue
            previous = chain[-1]
            if not row.get("ended_at"):
                flush()
                continue
            if is_continuation(
                previous, parse_iso(str(row["started_at"])), gap_seconds, complete_ratio
            ):
                chain.append(row)
            else:
                flush()
                chain = [row]
        flush()
    return {"merged": merged}
