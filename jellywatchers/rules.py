"""Пороги и исключения статистики, настраиваемые из интерфейса.

Значения хранятся в таблице meta рядом с другими настройками сервиса.
Переменные окружения остаются значениями по умолчанию, пока пользователь
ничего не поменял в окне настроек.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from .db import Store

DEFAULT_COMPLETE_RATIO = 0.85
DEFAULT_MERGE_GAP_SECONDS = 900
DEFAULT_MIN_PLAY_SECONDS = 5
DEFAULT_SYNC_INTERVAL_MINUTES = 15
DEFAULT_IMAGE_CACHE_DAYS = 7

KEY_COMPLETE = "rules_complete_ratio"
KEY_GAP = "rules_merge_gap_seconds"
KEY_MIN_PLAY = "rules_min_play_seconds"
KEY_LIBRARIES = "rules_excluded_libraries"
KEY_USERS = "rules_excluded_users"
KEY_ITEMS = "rules_excluded_items"
KEY_SYNC_INTERVAL = "rules_sync_interval_minutes"
KEY_IMAGE_CACHE_DAYS = "rules_image_cache_days"


def _as_float(value: Any, default: float, low: float, high: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if number != number or number in (float("inf"), float("-inf")):
        return default
    return min(high, max(low, number))


def _as_int(value: Any, default: int, low: int, high: int) -> int:
    return int(round(_as_float(value, float(default), float(low), float(high))))


def _as_list(value: Any) -> tuple[str, ...]:
    if isinstance(value, str):
        raw = value.replace("\n", ",").split(",")
    elif isinstance(value, (list, tuple, set)):
        raw = [str(item) for item in value]
    else:
        raw = []
    result: list[str] = []
    for item in raw:
        text = str(item).strip()
        if text and text not in result:
            result.append(text)
    return tuple(result)


@dataclass(frozen=True)
class Rules:
    complete_ratio: float = DEFAULT_COMPLETE_RATIO
    merge_gap_seconds: int = DEFAULT_MERGE_GAP_SECONDS
    min_play_seconds: int = DEFAULT_MIN_PLAY_SECONDS
    sync_interval_minutes: int = DEFAULT_SYNC_INTERVAL_MINUTES
    image_cache_days: int = DEFAULT_IMAGE_CACHE_DAYS
    excluded_libraries: tuple[str, ...] = ()
    excluded_users: tuple[str, ...] = ()
    excluded_items: tuple[str, ...] = ()

    @property
    def complete_percent(self) -> int:
        return int(round(self.complete_ratio * 100))

    def to_dict(self) -> dict:
        return {
            "complete_percent": self.complete_percent,
            "complete_ratio": round(self.complete_ratio, 4),
            "merge_gap_seconds": self.merge_gap_seconds,
            "merge_gap_minutes": round(self.merge_gap_seconds / 60.0, 1),
            "min_play_seconds": self.min_play_seconds,
            "sync_interval_minutes": self.sync_interval_minutes,
            "image_cache_days": self.image_cache_days,
            "excluded_libraries": list(self.excluded_libraries),
            "excluded_users": list(self.excluded_users),
            "excluded_items": list(self.excluded_items),
        }


def load(store: Store, config: Any = None) -> Rules:
    gap_default = (
        getattr(config, "merge_gap_seconds", DEFAULT_MERGE_GAP_SECONDS)
        if config is not None else DEFAULT_MERGE_GAP_SECONDS
    )
    min_default = (
        getattr(config, "min_play_seconds", DEFAULT_MIN_PLAY_SECONDS)
        if config is not None else DEFAULT_MIN_PLAY_SECONDS
    )

    def meta(key: str) -> Any:
        value = store.get_meta(key, "")
        if isinstance(value, str) and value.startswith(("[", "{")):
            try:
                return json.loads(value)
            except ValueError:
                return ""
        return value

    percent = _as_int(meta(KEY_COMPLETE), int(round(DEFAULT_COMPLETE_RATIO * 100)), 50, 100)
    return Rules(
        complete_ratio=percent / 100.0,
        merge_gap_seconds=_as_int(meta(KEY_GAP), gap_default, 60, 86400),
        min_play_seconds=_as_int(meta(KEY_MIN_PLAY), min_default, 0, 3600),
        sync_interval_minutes=_as_int(
            meta(KEY_SYNC_INTERVAL), DEFAULT_SYNC_INTERVAL_MINUTES, 1, 1440
        ),
        image_cache_days=_as_int(
            meta(KEY_IMAGE_CACHE_DAYS), DEFAULT_IMAGE_CACHE_DAYS, 1, 365
        ),
        excluded_libraries=_as_list(meta(KEY_LIBRARIES)),
        excluded_users=_as_list(meta(KEY_USERS)),
        excluded_items=_as_list(meta(KEY_ITEMS)),
    )


def save(store: Store, payload: dict, config: Any = None) -> Rules:
    if not isinstance(payload, dict):
        raise ValueError("expected object")
    current = load(store, config)

    def pick(*names: str) -> Any:
        for name in names:
            if name in payload:
                return payload[name]
        return None

    percent = _as_int(
        pick("complete_percent", "complete_ratio_percent"),
        current.complete_percent, 50, 100,
    )
    if "complete_ratio" in payload and "complete_percent" not in payload:
        try:
            ratio = float(payload["complete_ratio"])
            if 0 < ratio <= 1:
                percent = int(round(min(100, max(50, ratio * 100))))
        except (TypeError, ValueError):
            pass
    gap = _as_int(
        pick("merge_gap_seconds", "merge_gap_minutes"),
        current.merge_gap_seconds, 60, 86400,
    )
    if "merge_gap_minutes" in payload and "merge_gap_seconds" not in payload:
        try:
            minutes = float(payload["merge_gap_minutes"])
            if minutes > 0:
                gap = _as_int(minutes * 60, current.merge_gap_seconds, 60, 86400)
        except (TypeError, ValueError):
            pass
    min_play = _as_int(
        pick("min_play_seconds", "min_seconds"),
        current.min_play_seconds, 0, 3600,
    )
    sync_interval = _as_int(
        pick("sync_interval_minutes", "sync_minutes"),
        current.sync_interval_minutes, 1, 1440,
    )
    image_cache_days = _as_int(
        pick("image_cache_days", "image_cache_ttl_days"),
        current.image_cache_days, 1, 365,
    )
    libraries = _as_list(pick("excluded_libraries", "libraries", current.excluded_libraries))
    users = _as_list(pick("excluded_users", "users", current.excluded_users))
    items = _as_list(pick("excluded_items", "items", current.excluded_items))

    store.set_meta(KEY_COMPLETE, str(percent))
    store.set_meta(KEY_GAP, str(gap))
    store.set_meta(KEY_MIN_PLAY, str(min_play))
    store.set_meta(KEY_SYNC_INTERVAL, str(sync_interval))
    store.set_meta(KEY_IMAGE_CACHE_DAYS, str(image_cache_days))
    store.set_meta(KEY_LIBRARIES, json.dumps(list(libraries), ensure_ascii=False))
    store.set_meta(KEY_USERS, json.dumps(list(users), ensure_ascii=False))
    store.set_meta(KEY_ITEMS, json.dumps(list(items), ensure_ascii=False))
    return Rules(
        complete_ratio=percent / 100.0,
        merge_gap_seconds=gap,
        min_play_seconds=min_play,
        sync_interval_minutes=sync_interval,
        image_cache_days=image_cache_days,
        excluded_libraries=libraries,
        excluded_users=users,
        excluded_items=items,
    )
