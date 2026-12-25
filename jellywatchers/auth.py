"""Сессии и пароль встроенного дашборда (stdlib: PBKDF2 + SQLite)."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import timedelta

from .db import iso, now_iso, parse_iso, utc_now

META_ENABLED = "auth_enabled"
META_USER = "auth_user"
META_HASH = "auth_password_hash"
SESSION_COOKIE = "jw_session"
SESSION_DAYS = 30
PBKDF2_ITERATIONS = 200_000
MIN_PASSWORD_LENGTH = 6


def _cookie_value(header: str | None, name: str) -> str:
    for part in (header or "").split(";"):
        key, sep, value = part.strip().partition("=")
        if sep and key == name:
            return value
    return ""


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_password(password: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations_raw, salt, expected = stored.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iterations_raw)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations
        ).hex()
        return hmac.compare_digest(digest, expected)
    except (ValueError, TypeError):
        return False


def is_enabled(store) -> bool:
    return bool(
        store.get_meta(META_ENABLED) == "1"
        and store.get_meta(META_USER)
        and store.get_meta(META_HASH)
    )


def configured_user(store) -> str | None:
    return store.get_meta(META_USER) or None


def configure(store, enabled: bool, username: str | None = None,
              password: str | None = None) -> None:
    """Включает/выключает вход по логину и паролю для дашборда."""
    if not enabled:
        store.set_meta(META_ENABLED, "0")
        destroy_all_sessions(store)
        return
    name = (username or "").strip()
    if not name:
        raise ValueError("Не задан логин")
    existing = store.get_meta(META_HASH)
    if password:
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"Пароль должен быть не короче {MIN_PASSWORD_LENGTH} символов"
            )
        new_hash = hash_password(password)
    elif existing:
        new_hash = existing
    else:
        raise ValueError("Не задан пароль")
    if name != store.get_meta(META_USER) or (password and existing):
        destroy_all_sessions(store)
    store.set_meta(META_USER, name)
    store.set_meta(META_HASH, new_hash)
    store.set_meta(META_ENABLED, "1")


def verify_credentials(store, username: str, password: str) -> bool:
    if not is_enabled(store):
        return False
    expected_user = store.get_meta(META_USER)
    stored_hash = store.get_meta(META_HASH)
    user_ok = hmac.compare_digest((username or "").strip(), expected_user)
    password_ok = verify_password(password or "", stored_hash)
    return bool(user_ok and password_ok)


def cleanup_sessions(store) -> None:
    store.execute("DELETE FROM auth_sessions WHERE expires_at <= ?", (now_iso(),))


def create_session(store, username: str) -> str:
    cleanup_sessions(store)
    token = secrets.token_urlsafe(32)
    created = utc_now()
    expires = created + timedelta(days=SESSION_DAYS)
    store.execute(
        "INSERT INTO auth_sessions(token_hash, username, created_at, expires_at) VALUES(?,?,?,?)",
        (_token_hash(token), username, iso(created), iso(expires)),
    )
    return token


def session_user(store, cookie_header: str | None) -> str | None:
    token = _cookie_value(cookie_header, SESSION_COOKIE)
    if not token:
        return None
    row = store.one(
        "SELECT username, expires_at FROM auth_sessions WHERE token_hash = ?",
        (_token_hash(token),),
    )
    if not row:
        return None
    try:
        if parse_iso(row["expires_at"]) <= utc_now():
            store.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (_token_hash(token),))
            return None
    except (ValueError, TypeError):
        return None
    return str(row["username"])


def destroy_session(store, cookie_header: str | None) -> None:
    token = _cookie_value(cookie_header, SESSION_COOKIE)
    if token:
        store.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (_token_hash(token),))


def destroy_all_sessions(store) -> None:
    store.execute("DELETE FROM auth_sessions")


def change_password(store, current_password: str, new_password: str) -> None:
    if not is_enabled(store):
        raise ValueError("Вход по паролю не включён")
    if not verify_password(current_password or "", store.get_meta(META_HASH)):
        raise ValueError("Неверный текущий пароль")
    if len(new_password or "") < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Пароль должен быть не короче {MIN_PASSWORD_LENGTH} символов"
        )
    store.set_meta(META_HASH, hash_password(new_password))
    destroy_all_sessions(store)


def session_cookie(token: str, max_age: int = SESSION_DAYS * 86400) -> str:
    return f"{SESSION_COOKIE}={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Lax"


def clear_session_cookie() -> str:
    return f"{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"
