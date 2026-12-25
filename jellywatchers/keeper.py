"""«Хранитель медиатеки»: аудит библиотеки по просмотрам и размерам.

Модуль только читает каталог и статусы. Он ничего не удаляет и не меняет
медиатеку Jellyfin — это отчёт с кандидатами и потенциальной экономией места.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime

from .db import Store, iso, parse_iso, utc_now

DEFAULT_BALLAST_DAYS = 180
DEFAULT_ONE_WATCHER_DAYS = 180
DEFAULT_INCLUDE_4K_DUPLICATES = True

META_BALLAST_DAYS = "keeper_ballast_days"
META_ONE_WATCHER_DAYS = "keeper_one_watcher_days"
META_INCLUDE_4K = "keeper_include_4k_duplicates"

CATEGORY_LABELS = {
    "ballast": "Балласт",
    "one_watcher": "Один зритель, давно",
    "duplicates": "4K-дубли",
}


def _as_int(value, default: int, low: int, high: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    return max(low, min(high, number))


def _as_bool(value, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().casefold()
        if text in ("1", "true", "yes", "on", "да"):
            return True
        if text in ("0", "false", "no", "off", "нет"):
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def load_settings(store: Store) -> dict:
    raw_ballast = store.get_meta(META_BALLAST_DAYS)
    raw_one = store.get_meta(META_ONE_WATCHER_DAYS)
    raw_4k = store.get_meta(META_INCLUDE_4K)
    return {
        "ballast_days": _as_int(
            raw_ballast, DEFAULT_BALLAST_DAYS, 1, 3650
        ),
        "one_watcher_days": _as_int(
            raw_one, DEFAULT_ONE_WATCHER_DAYS, 1, 3650
        ),
        "include_4k_duplicates": _as_bool(
            raw_4k, DEFAULT_INCLUDE_4K_DUPLICATES
        ),
    }


def save_settings(store: Store, payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Ожидается объект настроек")
    current = load_settings(store)
    ballast = _as_int(
        payload.get("ballast_days", current["ballast_days"]),
        current["ballast_days"], 1, 3650,
    )
    one_watcher = _as_int(
        payload.get("one_watcher_days", current["one_watcher_days"]),
        current["one_watcher_days"], 1, 3650,
    )
    include_4k = _as_bool(
        payload.get("include_4k_duplicates", current["include_4k_duplicates"]),
        current["include_4k_duplicates"],
    )
    store.set_meta(META_BALLAST_DAYS, str(ballast))
    store.set_meta(META_ONE_WATCHER_DAYS, str(one_watcher))
    store.set_meta(META_INCLUDE_4K, "1" if include_4k else "0")
    return {
        "ballast_days": ballast,
        "one_watcher_days": one_watcher,
        "include_4k_duplicates": include_4k,
    }


def catalog_item_size(
    store: Store,
    item_id: str,
    item_type: str | None = None,
    series_name: str | None = None,
) -> int:
    """Размер элемента каталога; для сериала — сумма доступных эпизодов."""
    if item_type == "Series":
        row = store.one(
            "SELECT * FROM catalog_items WHERE id=? AND type='Series'",
            (item_id,),
        )
        if not row and series_name:
            row = store.one(
                "SELECT * FROM catalog_items WHERE type='Series' AND name=? "
                "ORDER BY missing, updated_at DESC LIMIT 1",
                (series_name,),
            )
        if not row or int(row.get("missing") or 0):
            return 0
        episodes = store.query(
            "SELECT size_bytes, missing FROM catalog_items "
            "WHERE series_id=? AND type='Episode'",
            (row["id"],),
        )
        return sum(
            max(0, int(ep.get("size_bytes") or 0))
            for ep in episodes
            if not int(ep.get("missing") or 0)
        )
    row = store.one(
        "SELECT size_bytes, missing FROM catalog_items WHERE id=?",
        (item_id,),
    )
    if not row or int(row.get("missing") or 0):
        return 0
    return max(0, int(row.get("size_bytes") or 0))


def _activity(row: dict) -> bool:
    return int(row.get("played") or 0) == 1 or int(row.get("play_count") or 0) > 0


def _genres(raw) -> list[str]:
    if isinstance(raw, list):
        return [str(x) for x in raw if x]
    if not raw:
        return []
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return [str(x) for x in value if x] if isinstance(value, list) else []


def _is_4k(item: dict) -> bool:
    bits = [
        str(item.get("library") or ""),
        str(item.get("media_path") or ""),
        str(item.get("name") or ""),
    ]
    return any("4k" in bit.casefold() or "4к" in bit.casefold() for bit in bits)


def _norm_title(name: str) -> str:
    return re.sub(r"[^0-9a-zа-яё]+", " ", str(name or "").casefold()).strip()


def _parse_dt(value) -> datetime | None:
    if not value:
        return None
    try:
        dt = parse_iso(str(value))
    except (TypeError, ValueError):
        return None
    return dt


def _age_days(value, now: datetime) -> int | None:
    dt = _parse_dt(value)
    if not dt:
        return None
    return max(0, int((now - dt).total_seconds() // 86400))


def _duplicate_groups(items: list[dict]) -> list[list[dict]]:
    """Группы дублей по ProviderIds, с откатом на нормализованное имя+год."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    keys_by_id: dict[str, list[str]] = {}
    for item in items:
        keys: list[str] = []
        for col, prefix in (
            ("imdb_id", "imdb"), ("tmdb_id", "tmdb"), ("tvdb_id", "tvdb"),
        ):
            value = str(item.get(col) or "").strip()
            if value:
                keys.append(f"{prefix}:{value.casefold()}")
        if not keys:
            title = _norm_title(item.get("name") or "")
            year = item.get("production_year") or ""
            if title:
                keys.append(f"title:{title}:{year}")
        keys_by_id[item["id"]] = keys
        for key in keys:
            union(f"item:{item['id']}", key)

    grouped: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        roots = keys_by_id.get(item["id"]) or []
        root = find(f"item:{item['id']}") if roots else f"item:{item['id']}"
        grouped[root].append(item)
    return [group for group in grouped.values() if len(group) > 1]


def audit(store: Store, settings: dict | None = None, now: datetime | None = None) -> dict:
    settings = settings or load_settings(store)
    now = now or utc_now()
    ballast_days = int(settings.get("ballast_days") or DEFAULT_BALLAST_DAYS)
    one_watcher_days = int(settings.get("one_watcher_days") or DEFAULT_ONE_WATCHER_DAYS)
    include_4k = bool(settings.get("include_4k_duplicates", DEFAULT_INCLUDE_4K_DUPLICATES))

    rows = [dict(r) for r in store.query("SELECT * FROM catalog_items")]
    users = {row["id"]: row["name"] for row in store.query("SELECT id, name FROM users")}
    statuses_by_item: dict[str, list[dict]] = defaultdict(list)
    for row in store.query("SELECT * FROM catalog_user_status"):
        statuses_by_item[row["item_id"]].append(dict(row))

    episodes_by_series: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if row.get("type") == "Episode" and row.get("series_id"):
            episodes_by_series[row["series_id"]].append(row)

    top = [
        row for row in rows
        if row.get("type") in ("Movie", "Series") and not int(row.get("missing") or 0)
    ]

    def item_size(row: dict) -> int:
        if row.get("type") == "Series":
            episodes = episodes_by_series.get(row["id"]) or []
            return sum(
                max(0, int(ep.get("size_bytes") or 0))
                for ep in episodes
                if not int(ep.get("missing") or 0)
            )
        return max(0, int(row.get("size_bytes") or 0))

    def watcher_info(row: dict) -> tuple[set[str], str | None]:
        item_id = row["id"]
        ids = {item_id}
        if row.get("type") == "Series":
            ids.update(ep["id"] for ep in episodes_by_series.get(item_id) or [])
        watcher_ids: set[str] = set()
        last_played: str | None = None
        for iid in ids:
            for status in statuses_by_item.get(iid, []):
                if not _activity(status):
                    continue
                watcher_ids.add(status["user_id"])
                played_at = status.get("last_played_at")
                if played_at and (not last_played or played_at > last_played):
                    last_played = played_at
        return watcher_ids, last_played

    def make_candidate(row: dict, category: str, reason: str, *,
                       reason_key: str = "", reason_params: dict | None = None,
                       size_bytes: int | None = None, watcher_ids=None,
                       last_played=None, in_catalog=True) -> dict:
        watchers = watcher_ids or set()
        return {
            "id": row.get("id"),
            "name": row.get("name") or "",
            "type": row.get("type") or "",
            "year": row.get("production_year"),
            "library": row.get("library") or "",
            "size_bytes": int(size_bytes if size_bytes is not None else item_size(row)),
            "reason": reason,
            "reason_key": reason_key,
            "reason_params": reason_params or {},
            "category": category,
            "watchers": len(watchers),
            "watcher_names": sorted(users.get(uid, uid) for uid in watchers)[:5],
            "last_played": last_played,
            "date_created": row.get("date_created"),
            "media_path": row.get("media_path"),
            "missing": int(row.get("missing") or 0),
            "in_catalog": in_catalog,
        }

    candidates: list[dict] = []
    total_size = 0
    watcher_cache: dict[str, tuple[set[str], str | None]] = {}

    for row in top:
        size = item_size(row)
        total_size += size
        watcher_ids, last_played = watcher_info(row)
        watcher_cache[row["id"]] = (watcher_ids, last_played)
        if len(watcher_ids) == 0:
            age = _age_days(row.get("date_created"), now)
            if age is not None and age > ballast_days:
                candidates.append(make_candidate(
                    row, "ballast",
                    f"Никто не смотрел · добавлен {age} дн. назад",
                    reason_key="ballast", reason_params={"age": age},
                    size_bytes=size, watcher_ids=watcher_ids,
                ))
        elif len(watcher_ids) == 1 and last_played:
            idle = _age_days(last_played, now)
            if idle is not None and idle > one_watcher_days:
                who = users.get(next(iter(watcher_ids)), "один зритель")
                candidates.append(make_candidate(
                    row, "one_watcher",
                    f"Смотрел только {who} · {idle} дн. назад",
                    reason_key="one_watcher",
                    reason_params={"who": who, "idle": idle},
                    size_bytes=size, watcher_ids=watcher_ids,
                    last_played=last_played,
                ))

    # 4K-дубли: показываем обычную версию как кандидата на удаление,
    # если рядом есть 4K-версия того же тайтла.
    if include_4k:
        for group in _duplicate_groups(top):
            four_k = [item for item in group if _is_4k(item)]
            non_4k = [item for item in group if not _is_4k(item)]
            if not four_k or not non_4k:
                continue
            four_k_names = ", ".join(item.get("name") or "" for item in four_k)
            for item in non_4k:
                watcher_ids, last_played = watcher_cache.get(
                    item["id"], watcher_info(item)
                )
                candidates.append(make_candidate(
                    item, "duplicates",
                    f"Есть 4K-версия: {four_k_names}",
                    reason_key="duplicates", reason_params={"names": four_k_names},
                    size_bytes=item_size(item), watcher_ids=watcher_ids,
                    last_played=last_played,
                ))

    # Сортировка по размеру, затем по названию — детерминированно.
    candidates.sort(key=lambda c: (-int(c.get("size_bytes") or 0), c["name"].casefold()))

    categories = []
    for cid, label in CATEGORY_LABELS.items():
        subset = [c for c in candidates if c["category"] == cid]
        categories.append({
            "id": cid,
            "label": label,
            "count": len(subset),
            "size_bytes": sum(int(c.get("size_bytes") or 0) for c in subset),
        })

    savings: dict[str, int] = {}
    for candidate in candidates:
        if candidate["category"] not in ("ballast", "one_watcher", "duplicates"):
            continue
        cid = candidate["id"]
        size = max(0, int(candidate.get("size_bytes") or 0))
        if size > savings.get(cid, 0):
            savings[cid] = size

    return {
        "settings": {
            "ballast_days": ballast_days,
            "one_watcher_days": one_watcher_days,
            "include_4k_duplicates": include_4k,
        },
        "total_size_bytes": total_size,
        "potential_savings_bytes": sum(savings.values()),
        "categories": categories,
        "candidates": candidates,
        "updated_at": store.get_meta("catalog_last_sync"),
        "generated_at": iso(now),
    }
