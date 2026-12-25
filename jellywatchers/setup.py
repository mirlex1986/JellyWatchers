"""Первичная настройка сервиса: одноразовый код, мастер /setup и config.json."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import socket
import tempfile

from . import auth, i18n, rules
from .config import CONFIG_FILENAME, Config
from .db import now_iso
from .jellyfin import JellyfinClient

META_COMPLETE = "setup_completed"
META_COMPLETED_AT = "setup_completed_at"
META_CODE_HASH = "setup_code_hash"
META_CODE_CREATED = "setup_code_created_at"
META_COOKIE_HASH = "setup_cookie_hash"
SETUP_COOKIE = "jw_setup"
ALLOWED_LISTEN_HOSTS = {"127.0.0.1", "0.0.0.0"}


class SetupCompletedError(RuntimeError):
    pass


class PortInUseError(ValueError):
    pass


def needs_setup(store) -> bool:
    """Нужен ли мастер. Старый env-режим с JELLYFIN_API_KEY его не требует."""
    if store.get_meta(META_COMPLETE) == "1":
        return False
    if (os.getenv("JELLYFIN_API_KEY") or "").strip():
        return False
    return True


def _normalize_code(code: str) -> str:
    return "".join(ch for ch in str(code or "").upper() if ch.isalnum())


def _cookie_value(header: str | None, name: str) -> str:
    for part in (header or "").split(";"):
        key, sep, value = part.strip().partition("=")
        if sep and key == name:
            return value
    return ""


def set_code(store) -> str:
    raw = secrets.token_hex(6).upper()
    code = f"{raw[:4]}-{raw[4:8]}-{raw[8:12]}"
    store.set_meta(META_CODE_HASH, auth.hash_password(_normalize_code(code)))
    store.set_meta(META_CODE_CREATED, now_iso())
    store.set_meta(META_COOKIE_HASH, "")
    return code


def ensure_code(store) -> tuple[str | None, bool]:
    """Возвращает (код, создан_сейчас). Уже выданный код повторно не печатается."""
    if not needs_setup(store):
        return None, False
    if store.get_meta(META_CODE_HASH):
        return None, False
    return set_code(store), True


def reset_code(store) -> str:
    if not needs_setup(store):
        raise SetupCompletedError("Настройка уже завершена")
    return set_code(store)


def code_exists(store) -> bool:
    return bool(store.get_meta(META_CODE_HASH))


def verify_code(store, code: str) -> bool:
    stored = store.get_meta(META_CODE_HASH)
    if not stored or store.get_meta(META_COMPLETE) == "1":
        return False
    return auth.verify_password(_normalize_code(code), stored)


def new_setup_cookie(store) -> str:
    token = secrets.token_urlsafe(32)
    store.set_meta(META_COOKIE_HASH, hashlib.sha256(token.encode("utf-8")).hexdigest())
    return token


def authorized(store, cookie_header: str | None) -> bool:
    expected = store.get_meta(META_COOKIE_HASH)
    token = _cookie_value(cookie_header, SETUP_COOKIE)
    if not expected or not token:
        return False
    actual = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return hmac.compare_digest(actual, expected)


def setup_cookie_header(token: str, max_age: int = 3600) -> str:
    return f"{SETUP_COOKIE}={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Lax"


def clear_cookie_metas(store) -> None:
    store.set_meta(META_CODE_HASH, "")
    store.set_meta(META_CODE_CREATED, "")
    store.set_meta(META_COOKIE_HASH, "")


def config_path(data_dir: str) -> str:
    return os.path.join(data_dir, CONFIG_FILENAME)


def read_config_file(data_dir: str) -> dict:
    path = config_path(data_dir)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            loaded = json.load(fh)
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, ValueError):
        return {}


def write_config_file(data_dir: str, data: dict) -> str:
    os.makedirs(data_dir, mode=0o700, exist_ok=True)
    path = config_path(data_dir)
    fd, tmp = tempfile.mkstemp(prefix=".config-", suffix=".json", dir=data_dir)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
        os.chmod(path, 0o600)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def _normalize_url(value: str) -> str:
    url = (value or "").strip().rstrip("/")
    if not url.startswith(("http://", "https://")) or len(url) <= 8:
        raise ValueError("Адрес Jellyfin должен начинаться с http:// или https://")
    return url


def _connection(payload: dict) -> tuple[str, str, dict]:
    url = _normalize_url(str(payload.get("jellyfin_url") or ""))
    api_key = str(
        payload.get("api_key") or payload.get("jellyfin_api_key") or ""
    ).strip()
    username = str(payload.get("username") or payload.get("jellyfin_login") or "").strip()
    password = str(payload.get("password") or payload.get("jellyfin_password") or "")
    device_id = str(payload.get("device_id") or "jellywatchers-server")
    if api_key:
        key = api_key
        client = JellyfinClient(url, key, device_id)
    elif username and password:
        token = JellyfinClient(url, "", device_id).authenticate(username, password)
        key = token
        client = JellyfinClient(url, key, device_id)
    else:
        raise ValueError("Укажите API-ключ или логин и пароль администратора Jellyfin")
    info = client.info()
    if not isinstance(info, dict):
        info = {}
    return url, key, info


def test_connection(payload: dict) -> dict:
    url, key, info = _connection(payload)
    used_login = bool(
        not (payload.get("api_key") or payload.get("jellyfin_api_key"))
        and (payload.get("username") or payload.get("jellyfin_login"))
    )
    return {
        "ok": True,
        "jellyfin_url": url,
        "server_name": str(info.get("ServerName") or ""),
        "version": str(info.get("Version") or ""),
        "access_token": key if used_login else None,
    }


def parse_listen(listen: str) -> tuple[str, int]:
    host, sep, port_raw = str(listen or "").rpartition(":")
    if not sep or host not in ALLOWED_LISTEN_HOSTS:
        raise ValueError("LISTEN_ADDR должен быть 127.0.0.1:ПОРТ или 0.0.0.0:ПОРТ")
    try:
        port = int(port_raw)
    except ValueError as exc:
        raise ValueError("Порт должен быть числом") from exc
    if port < 1 or port > 65535:
        raise ValueError("Порт должен быть от 1 до 65535")
    return host, port


def _listen_from_payload(payload: dict) -> str:
    if payload.get("listen"):
        raw = str(payload.get("listen") or "").strip()
        host, port = parse_listen(raw)
        return f"{host}:{port}"
    host = str(payload.get("listen_host") or "").strip()
    if host == "localhost":
        host = "127.0.0.1"
    port_raw = payload.get("listen_port", payload.get("port"))
    if host not in ALLOWED_LISTEN_HOSTS:
        raise ValueError("Адрес прослушивания должен быть 127.0.0.1 или 0.0.0.0")
    try:
        port = int(port_raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("Порт должен быть числом") from exc
    if port < 1 or port > 65535:
        raise ValueError("Порт должен быть от 1 до 65535")
    return f"{host}:{port}"


def _port_is_free(host: str, port: int) -> bool:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((host, port))
        sock.close()
        return True
    except OSError:
        return False


def _check_new_listen(new_listen: str, current_listen: str) -> None:
    new_host, new_port = parse_listen(new_listen)
    try:
        _, current_port = parse_listen(current_listen)
    except ValueError:
        current_port = None
    if new_port != current_port and not _port_is_free(new_host, new_port):
        raise PortInUseError(f"Порт {new_port} уже занят")


def state(store, config, cookie_header: str | None = None) -> dict:
    try:
        host, port = parse_listen(config.listen)
    except ValueError:
        host, port = "127.0.0.1", 8080
    return {
        "completed": False,
        "verified": authorized(store, cookie_header),
        "jellyfin_url": config.jellyfin_url,
        "jellyfin_public_url": config.jellyfin_public_url or "",
        "has_jellyfin_key": bool(config.jellyfin_api_key),
        "listen": config.listen,
        "listen_host": host,
        "listen_port": port,
        "auth_enabled": store.get_meta(auth.META_ENABLED) == "1",
        "auth_user": store.get_meta(auth.META_USER) or "",
        "sync_interval_minutes": _sync_interval(store),
        "external_images": bool(config.external_images),
    }


def _sync_interval(store) -> int:
    raw = store.get_meta(rules.KEY_SYNC_INTERVAL)
    try:
        value = int(raw)
        return max(1, min(1440, value))
    except (TypeError, ValueError):
        return 15


def complete(store, payload: dict, current_config: Config) -> dict:
    if store.get_meta(META_COMPLETE) == "1":
        raise SetupCompletedError("Настройка уже завершена")

    url, api_key, info = _connection(payload)
    public_url = str(
        payload.get("jellyfin_public_url") or payload.get("public_url") or ""
    ).strip().rstrip("/")
    if public_url and not public_url.startswith(("http://", "https://")):
        raise ValueError(
            "Публичный адрес Jellyfin должен начинаться с http:// или https://"
        )

    listen = _listen_from_payload(payload)
    _check_new_listen(listen, current_config.listen)

    auth_enabled = bool(payload.get("auth_enabled"))
    username = str(payload.get("auth_user") or payload.get("auth_username") or "").strip()
    password = str(payload.get("auth_pass") or payload.get("auth_password") or "")
    if auth_enabled:
        if not username:
            raise ValueError("Не задан логин")
        if not password and not store.get_meta(auth.META_HASH):
            raise ValueError("Не задан пароль")
        if password and len(password) < auth.MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"Пароль должен быть не короче {auth.MIN_PASSWORD_LENGTH} символов"
            )

    sync_minutes = _sync_interval(store)
    if payload.get("sync_interval_minutes") not in (None, ""):
        try:
            sync_minutes = int(payload.get("sync_interval_minutes"))
        except (TypeError, ValueError) as exc:
            raise ValueError("Периодичность синхронизации должна быть числом") from exc
        if sync_minutes < 1 or sync_minutes > 1440:
            raise ValueError("Периодичность синхронизации должна быть от 1 до 1440 минут")

    if "external_images" in payload:
        external_images = bool(payload.get("external_images"))
    else:
        external_images = bool(getattr(current_config, "external_images", True))

    file_data = read_config_file(current_config.data_dir)

    def optional_secret(key: str, payload_names: tuple[str, ...], current):
        for name in payload_names:
            if name in payload:
                value = str(payload.get(name) or "").strip()
                if value:
                    return value
                # Пустое значение очищает только явно переданный ключ.
                return None
        existing = file_data.get(key)
        if isinstance(existing, str) and existing.strip():
            return existing.strip()
        return current if current else None

    updated = dict(file_data)
    updated.update(
        {
            "jellyfin_url": url,
            "jellyfin_api_key": api_key,
            "jellyfin_public_url": public_url or None,
            "listen": listen,
            "poll_interval": current_config.poll_interval,
            "stale_after": current_config.stale_after,
            "merge_gap_seconds": current_config.merge_gap_seconds,
            "min_play_seconds": current_config.min_play_seconds,
            "device_id": current_config.device_id,
            "external_images": external_images,
            "tmdb_api_key": optional_secret(
                "tmdb_api_key", ("tmdb_api_key",), current_config.tmdb_api_key
            ),
            "tvdb_api_key": optional_secret(
                "tvdb_api_key", ("tvdb_api_key",), current_config.tvdb_api_key
            ),
            "tvdb_pin": optional_secret("tvdb_pin", ("tvdb_pin",), current_config.tvdb_pin),
        }
    )
    write_config_file(current_config.data_dir, updated)
    auth.configure(store, auth_enabled, username, password)
    store.set_meta(rules.KEY_SYNC_INTERVAL, str(sync_minutes))
    store.set_meta(META_COMPLETE, "1")
    store.set_meta(META_COMPLETED_AT, now_iso())
    clear_cookie_metas(store)

    # Обновляем кэш языка из Jellyfin, чтобы «Авто» сразу знал ru/en.
    try:
        client = JellyfinClient(url, api_key, current_config.device_id)
        i18n.fetch_jellyfin_language(store, client)
    except Exception:
        pass

    return {
        "ok": True,
        "restart": True,
        "listen": listen,
        "auth_enabled": auth_enabled,
        "jellyfin_url": url,
        "server_name": str(info.get("ServerName") or ""),
    }
