"""Объединение отрезков в один просмотр по хронометражу элемента.

Если элемент есть в медиатеке и известен его RunTimeTicks, отрезки складываются
до 85% хронометража (15% — на титры/погрешность). Для удалённых элементов и
элементов без длительности остаётся старое поведение: одна строка на отрезок.
"""

from __future__ import annotations

from collections import defaultdict

from .db import Store

TICKS = 10_000_000
COMPLETE_RATIO = 0.85
STANDALONE_RATIO = 0.95
RESTART_RATIO = 0.05


def _base(seg: dict, run_seconds: float, known: bool, complete_ratio: float = COMPLETE_RATIO) -> dict:
    max_position = float(
        seg.get("max_position_ticks") or seg.get("position_ticks") or 0
    ) / TICKS
    played_seconds = float(seg.get("played_seconds") or 0)
    completion = float(seg.get("completion") or 0)
    if known and run_seconds:
        by_time = min(100.0, played_seconds / run_seconds * 100.0)
        by_position = min(100.0, max_position / run_seconds * 100.0)
        completion = max(completion, by_time, by_position)
    return {
        "view_key": f"v:{seg.get('user_id')}:{seg.get('item_id')}:{seg.get('id')}",
        "user_id": seg.get("user_id"),
        "user_name": seg.get("user_name"),
        "item_id": seg.get("item_id"),
        "item_name": seg.get("item_name"),
        "item_type": seg.get("item_type"),
        "series_id": seg.get("series_id"),
        "series_name": seg.get("series_name"),
        "season_number": seg.get("season_number"),
        "episode_number": seg.get("episode_number"),
        "missing": seg.get("missing") or 0,
        "started_at": seg.get("started_at"),
        "ended_at": seg.get("ended_at") or seg.get("started_at"),
        "played_seconds": float(seg.get("played_seconds") or 0),
        "completion": round(completion, 2),
        "play_method": seg.get("play_method") or "",
        "client": seg.get("client") or "",
        "device": seg.get("device") or "",
        "source": seg.get("source") or "poll",
        "run_seconds": round(run_seconds, 1),
        "max_position": round(max_position, 1),
        "segments": 1,
        "complete": bool(known and run_seconds and completion >= complete_ratio * 100),
        "known_runtime": known,
        "_sources": {seg.get("source") or "poll"},
        "_segments": [
            {
                "started_at": seg.get("started_at"),
                "ended_at": seg.get("ended_at"),
                "played_seconds": float(seg.get("played_seconds") or 0),
                "play_method": seg.get("play_method") or "",
                "client": seg.get("client") or "",
                "device": seg.get("device") or "",
                "source": seg.get("source") or "poll",
            }
        ],
    }


def _add(view: dict, seg: dict, run_seconds: float, known: bool) -> None:
    view["played_seconds"] += float(seg.get("played_seconds") or 0)
    view["max_position"] = max(
        view.get("max_position") or 0,
        float(seg.get("max_position_ticks") or seg.get("position_ticks") or 0) / TICKS,
    )
    ended = seg.get("ended_at") or seg.get("started_at")
    if ended and (not view["ended_at"] or ended > view["ended_at"]):
        view["ended_at"] = ended
    view["segments"] += 1
    view["play_method"] = seg.get("play_method") or view["play_method"]
    view["client"] = seg.get("client") or view["client"]
    view["device"] = seg.get("device") or view["device"]
    view["_sources"].add(seg.get("source") or "poll")
    view["_segments"].append(
        {
            "started_at": seg.get("started_at"),
            "ended_at": seg.get("ended_at"),
            "played_seconds": float(seg.get("played_seconds") or 0),
            "play_method": seg.get("play_method") or "",
            "client": seg.get("client") or "",
            "device": seg.get("device") or "",
            "source": seg.get("source") or "poll",
        }
    )
    if known and run_seconds:
        by_time = view["played_seconds"] / run_seconds * 100.0
        by_position = view.get("max_position", 0) / run_seconds * 100.0
        view["completion"] = round(min(100.0, max(by_time, by_position)), 2)


def _finish(view: dict, run_seconds: float, known: bool, complete_ratio: float = COMPLETE_RATIO) -> dict:
    if known and run_seconds:
        view["complete"] = view["completion"] >= complete_ratio * 100
    view["source"] = "mix" if len(view["_sources"]) > 1 else next(iter(view["_sources"]))
    view["played_seconds"] = round(view["played_seconds"], 3)
    view.pop("_sources", None)
    return view


def build_views(
    store: Store,
    *,
    since: str | None = None,
    user_id: str | None = None,
    item_id: str | None = None,
    series_id: str | None = None,
    limit: int | None = None,
    include_segments: bool = False,
    complete_ratio: float = COMPLETE_RATIO,
    min_play_seconds: float = 0,
    excluded_libraries: tuple[str, ...] = (),
    excluded_users: tuple[str, ...] = (),
    excluded_items: tuple[str, ...] = (),
) -> list[dict]:
    threshold = complete_ratio * 100.0

    def keep(view: dict, jellyfin_played: bool) -> bool:
        return jellyfin_played or float(view.get("played_seconds") or 0) >= min_play_seconds

    sql = (
        "SELECT ps.id, ps.user_id, ps.item_id, ps.started_at, ps.ended_at, ps.position_ticks, "
        "ps.max_position_ticks, "
        "ps.played_seconds, ps.completion, ps.play_method, ps.client, ps.device, ps.source, "
        "u.name AS user_name, i.name AS item_name, i.type AS item_type, i.series_id, i.series_name, "
        "i.season_number, i.episode_number, i.run_ticks, i.missing, i.library "
        "FROM play_sessions ps "
        "LEFT JOIN users u ON u.id=ps.user_id "
        "LEFT JOIN items i ON i.id=ps.item_id WHERE 1=1"
    )
    params: list = []
    if since:
        sql += " AND ps.started_at>=?"
        params.append(since)
    if user_id:
        sql += " AND ps.user_id=?"
        params.append(user_id)
    if item_id:
        sql += " AND ps.item_id=?"
        params.append(item_id)
    if series_id:
        sql += " AND i.series_id=?"
        params.append(series_id)
    if excluded_users:
        marks = ",".join("?" for _ in excluded_users)
        sql += f" AND ps.user_id NOT IN ({marks})"
        params.extend(excluded_users)
    if excluded_libraries:
        marks = ",".join("?" for _ in excluded_libraries)
        sql += f" AND COALESCE(i.library,'') NOT IN ({marks})"
        params.extend(excluded_libraries)
    if excluded_items:
        marks = ",".join("?" for _ in excluded_items)
        sql += (
            f" AND COALESCE(ps.item_id,'') NOT IN ({marks})"
            f" AND COALESCE(i.series_id,'') NOT IN ({marks})"
        )
        params.extend(excluded_items)
        params.extend(excluded_items)
    sql += " ORDER BY ps.user_id, ps.item_id, ps.started_at, ps.id"
    rows = store.query(sql, tuple(params))

    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[(row.get("user_id"), row.get("item_id"))].append(row)

    played = {
        (row["user_id"], row["item_id"]): row
        for row in store.query("SELECT user_id, item_id, played, play_count FROM user_item_status")
    }

    views: list[dict] = []
    for key, segments in grouped.items():
        segments.sort(key=lambda s: (s.get("started_at") or "", s.get("id") or 0))
        run_seconds = float(segments[0].get("run_ticks") or 0) / TICKS
        known = bool(run_seconds > 0 and not segments[0].get("missing"))
        status = played.get(key) or {}
        jellyfin_played = bool(status.get("played"))

        if not known:
            for seg in segments:
                finished = _finish(
                    _base(seg, run_seconds, False, complete_ratio),
                    run_seconds, False, complete_ratio,
                )
                if keep(finished, jellyfin_played):
                    views.append(finished)
            continue

        # Jellyfin считает элемент просмотренным: склеиваем все отрезки в один
        # просмотр. PlayCount может быть 2+, когда зритель продолжил на другом
        # устройстве, поэтому он не должен разделять просмотр.
        if jellyfin_played:
            merged = _base(segments[0], run_seconds, True, complete_ratio)
            for seg in segments[1:]:
                _add(merged, seg, run_seconds, True)
            finished = _finish(merged, run_seconds, True, complete_ratio)
            finished["complete"] = True
            finished["completion"] = 100.0
            views.append(finished)
            continue

        current: dict | None = None
        for seg in segments:
            if current is None:
                current = _base(seg, run_seconds, True, complete_ratio)
                if current["completion"] >= threshold:
                    finished = _finish(current, run_seconds, True, complete_ratio)
                    if keep(finished, jellyfin_played):
                        views.append(finished)
                    current = None
                continue

            position = int(seg.get("position_ticks") or 0)
            restart = False
            if position and position < run_seconds * RESTART_RATIO * TICKS:
                if current["played_seconds"] >= run_seconds * 0.20:
                    restart = True
            if (
                not restart
                and float(seg.get("played_seconds") or 0) >= run_seconds * STANDALONE_RATIO
                and current["played_seconds"] > run_seconds * 0.10
            ):
                restart = True
            if restart:
                finished = _finish(current, run_seconds, True, complete_ratio)
                if keep(finished, jellyfin_played):
                    views.append(finished)
                current = _base(seg, run_seconds, True, complete_ratio)
                continue

            _add(current, seg, run_seconds, True)
            if current["completion"] >= threshold:
                finished = _finish(current, run_seconds, True, complete_ratio)
                if keep(finished, jellyfin_played):
                    views.append(finished)
                current = None

        if current is not None:
            finished = _finish(current, run_seconds, True, complete_ratio)
            if jellyfin_played:
                finished["complete"] = True
                finished["completion"] = 100.0
            if keep(finished, jellyfin_played):
                views.append(finished)

    views.sort(key=lambda v: (v.get("started_at") or ""), reverse=True)
    if limit:
        views = views[:limit]
    if not include_segments:
        for view in views:
            view.pop("_segments", None)
    return views
