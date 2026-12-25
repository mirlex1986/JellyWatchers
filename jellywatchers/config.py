"""Конфигурация из окружения."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

CONFIG_FILENAME = "config.json"


def _int_env(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return max(minimum, int(raw))
    except ValueError:
        return default


def _bool_env(name: str, default: bool = True) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


@dataclass(frozen=True)
class Config:
    jellyfin_url: str
    jellyfin_api_key: str
    listen: str
    data_dir: str
    poll_interval: int
    stale_after: int
    merge_gap_seconds: int
    min_play_seconds: int
    dash_user: str | None
    dash_pass: str | None
    device_id: str
    tmdb_api_key: str | None = None
    tvdb_api_key: str | None = None
    tvdb_pin: str | None = None
    external_images: bool = True
    jellyfin_public_url: str | None = None

    @classmethod
    def from_env(cls) -> "Config":
        url = os.getenv("JELLYFIN_URL", "http://127.0.0.1:8096").strip().rstrip("/")
        public_url = os.getenv("JELLYFIN_PUBLIC_URL", "").strip().rstrip("/")
        key = os.getenv("JELLYFIN_API_KEY", "").strip()
        if not key:
            raise RuntimeError("Не задан JELLYFIN_API_KEY")
        if not url.startswith(("http://", "https://")):
            raise RuntimeError("JELLYFIN_URL должен начинаться с http:// или https://")
        if public_url and not public_url.startswith(("http://", "https://")):
            raise RuntimeError(
                "JELLYFIN_PUBLIC_URL должен начинаться с http:// или https://"
            )
        poll = _int_env("POLL_INTERVAL", 10)
        return cls(
            jellyfin_url=url,
            jellyfin_api_key=key,
            listen=os.getenv("LISTEN_ADDR", "127.0.0.1:8080").strip(),
            data_dir=os.path.abspath(
                os.getenv("DATA_DIR", os.path.expanduser("~/.local/share/jellywatchers"))
            ),
            poll_interval=poll,
            stale_after=_int_env("STALE_AFTER_SECONDS", max(30, poll * 3)),
            merge_gap_seconds=_int_env("SESSION_MERGE_GAP_SECONDS", 900, minimum=60),
            min_play_seconds=_int_env("MIN_PLAY_SECONDS", 5, minimum=0),
            dash_user=os.getenv("DASH_USER") or None,
            dash_pass=os.getenv("DASH_PASS") or None,
            device_id=os.getenv("DEVICE_ID", "jellywatchers-server"),
            tmdb_api_key=os.getenv("TMDB_API_KEY", "").strip() or None,
            tvdb_api_key=os.getenv("TVDB_API_KEY", "").strip() or None,
            tvdb_pin=os.getenv("TVDB_PIN", "").strip() or None,
            external_images=_bool_env("EXTERNAL_IMAGES", True),
            jellyfin_public_url=public_url or None,
        )

    @classmethod
    def load(cls, data_dir: str | None = None, require_key: bool = True) -> "Config":
        """Загружает конфигурацию из $DATA_DIR/config.json, перекрывая её env.

        Переменные окружения имеют приоритет. Пустой файл допустим в режиме
        первичной настройки (require_key=False), пока мастер не сохранил ключ.
        """
        base_dir = os.path.abspath(
            os.path.expanduser(data_dir or os.getenv("DATA_DIR", "~/.local/share/jellywatchers"))
        )
        path = os.path.join(base_dir, CONFIG_FILENAME)
        data: dict = {}
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    loaded = json.load(fh)
                if not isinstance(loaded, dict):
                    raise ValueError("ожидается JSON-объект")
                data = loaded
            except (OSError, ValueError) as exc:
                raise RuntimeError(f"Не удалось прочитать {path}: {exc}") from exc

        def text(env_name: str, key: str, default: str = "") -> str:
            env_value = os.getenv(env_name)
            if env_value is not None and env_value.strip():
                return env_value.strip()
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
            return default

        def integer(env_name: str, key: str, default: int, minimum: int = 1) -> int:
            env_value = os.getenv(env_name)
            if env_value is not None and env_value.strip():
                try:
                    return max(minimum, int(env_value))
                except ValueError:
                    return default
            value = data.get(key)
            if isinstance(value, (int, float)) or (
                isinstance(value, str) and value.strip().lstrip("-").isdigit()
            ):
                try:
                    return max(minimum, int(value))
                except (TypeError, ValueError):
                    pass
            return default

        url = text("JELLYFIN_URL", "jellyfin_url", "http://127.0.0.1:8096").rstrip("/")
        public_url = text(
            "JELLYFIN_PUBLIC_URL", "jellyfin_public_url", ""
        ).rstrip("/")
        key = text("JELLYFIN_API_KEY", "jellyfin_api_key", "")
        if require_key and not key:
            raise RuntimeError("Не задан JELLYFIN_API_KEY")
        if not url.startswith(("http://", "https://")):
            raise RuntimeError("JELLYFIN_URL должен начинаться с http:// или https://")
        if public_url and not public_url.startswith(("http://", "https://")):
            raise RuntimeError(
                "JELLYFIN_PUBLIC_URL должен начинаться с http:// или https://"
            )
        poll = integer("POLL_INTERVAL", "poll_interval", 10)
        external_raw = os.getenv("EXTERNAL_IMAGES")
        if external_raw is not None and external_raw.strip():
            external = external_raw.strip().lower() not in {"0", "false", "no", "off"}
        elif isinstance(data.get("external_images"), bool):
            external = data["external_images"]
        else:
            external = True
        return cls(
            jellyfin_url=url,
            jellyfin_api_key=key,
            listen=text("LISTEN_ADDR", "listen", "127.0.0.1:8080"),
            data_dir=base_dir,
            poll_interval=poll,
            stale_after=integer("STALE_AFTER_SECONDS", "stale_after", max(30, poll * 3)),
            merge_gap_seconds=integer(
                "SESSION_MERGE_GAP_SECONDS", "merge_gap_seconds", 900, minimum=60
            ),
            min_play_seconds=integer("MIN_PLAY_SECONDS", "min_play_seconds", 5, minimum=0),
            dash_user=os.getenv("DASH_USER") or None,
            dash_pass=os.getenv("DASH_PASS") or None,
            device_id=text("DEVICE_ID", "device_id", "jellywatchers-server"),
            tmdb_api_key=text("TMDB_API_KEY", "tmdb_api_key", "") or None,
            tvdb_api_key=text("TVDB_API_KEY", "tvdb_api_key", "") or None,
            tvdb_pin=text("TVDB_PIN", "tvdb_pin", "") or None,
            external_images=external,
            jellyfin_public_url=public_url or None,
        )
