"""Локализация интерфейса JellyWatchers.

Язык «Авто» определяется только по настройке Jellyfin: русский сервер даёт
русский интерфейс, всё остальное (включая неподдерживаемые языки вроде de)
откатывается на английский. Явный выбор пользователя в настройках имеет
приоритет над автоопределением.
"""

from __future__ import annotations

import json
from functools import lru_cache

from .db import iso, utc_now
from .i18n_en import EN_PHRASES

SUPPORTED = ("ru", "en")
COOKIE_NAME = "jw_lang"
META_RAW = "jellyfin_ui_language_raw"
META_LANG = "jellyfin_ui_language"
META_SYNCED = "jellyfin_ui_language_synced_at"

ERRORS_EN = {
    "not_found": "Not found",
    "interval_days_invalid": "interval_days must be a number",
    "backup_unknown": "Unknown backup",
    "person_id_required": "person_id is required",
    "empty_or_too_large": "Request is empty or too large",
    "invalid_json": "Invalid JSON",
    "expected_object": "Expected a JSON object",
    "backup_none": "No backups found",
    "backup_read_failed": "Could not read the backup",
    "alias_ids_not_list": "alias_ids must be a list",
    "actor_not_found": "Main actor not found",
    "alias_id_required": "alias_id is required",
    "user_id_required": "user_id is required",
    "item_id_required": "item_id is required",
    "item_not_found": "Item not found",
    "setup_required": "Initial setup is required",
    "setup_completed": "Initial setup is already complete",
    "setup_code_invalid": "Invalid one-time setup code",
    "setup_locked": "Confirm the one-time setup code first",
    "setup_invalid": "Check the setup fields",
    "setup_connection_failed": "Could not connect to Jellyfin",
    "port_in_use": "The selected port is already in use",
    "auth_disabled": "Login is disabled",
    "invalid_credentials": "Invalid username or password",
    "auth_required": "Sign in required",
    "invalid_current_password": "Current password is incorrect",
    "password_too_short": "Password must be at least 6 characters",
    "password_change_failed": "Could not change the password",
    "invalid_scope": "Scope must be all or item",
}

LANG_LABELS = {
    "ru": {"ru": "русский", "en": "Russian"},
    "en": {"ru": "English", "en": "English"},
}


def normalize_lang(raw) -> str:
    """Поддерживаемые языки: ru* -> ru, всё остальное -> en."""
    text = str(raw or "").strip().lower().replace("_", "-")
    return "ru" if text.startswith("ru") else "en"


def resolve_jellyfin_language(raw) -> str:
    return normalize_lang(raw)


def parse_cookie(header: str | None) -> dict[str, str]:
    cookies: dict[str, str] = {}
    for chunk in str(header or "").split(";"):
        if "=" not in chunk:
            continue
        name, value = chunk.split("=", 1)
        name = name.strip()
        if name:
            cookies[name] = value.strip()
    return cookies


def _selected(cookie_header: str | None) -> str:
    value = parse_cookie(cookie_header).get(COOKIE_NAME, "auto").strip().lower()
    return value if value in ("auto", "ru", "en") else "auto"


def _status_text(lang: str, selected: str, source: str, raw: str, jellyfin_lang: str) -> str:
    if selected == "ru":
        return "Выбрано вручную: Русский" if lang == "ru" else "Selected manually: Russian"
    if selected == "en":
        return "Выбрано вручную: English" if lang == "ru" else "Selected manually: English"
    if source == "jellyfin":
        raw_text = str(raw or "").strip()
        if raw_text.lower().replace("_", "-").startswith("ru"):
            return (
                "Авто (Jellyfin: русский)"
                if lang == "ru"
                else "Auto (Jellyfin: Russian)"
            )
        if raw_text.lower().replace("_", "-").startswith("en"):
            return (
                "Авто (Jellyfin: English)"
                if lang == "ru"
                else "Auto (Jellyfin: English)"
            )
        if not raw_text:
            return (
                "Авто (Jellyfin: язык не задан → English)"
                if lang == "ru"
                else "Auto (Jellyfin: not set → English)"
            )
        fallback = "English" if jellyfin_lang == "en" else "русский"
        return (
            f"Авто (Jellyfin: {raw_text} → {fallback})"
            if lang == "ru"
            else f"Auto (Jellyfin: {raw_text} → {'English' if fallback == 'English' else 'Russian'})"
        )
    return "Авто (English)" if lang == "ru" else "Auto (English)"


def resolve_language(store, cookie_header: str | None = None) -> dict:
    selected = _selected(cookie_header)
    raw = str(store.get_meta(META_RAW, "") or "")
    lang_meta = str(store.get_meta(META_LANG, "") or "")
    synced = str(store.get_meta(META_SYNCED, "") or "")
    # Ключ raw мог быть сохранён при синхронизации даже пустым.
    known = bool(synced) or store.get_meta(META_RAW, None) is not None
    jellyfin_lang = (
        normalize_lang(lang_meta or raw) if known else "en"
    )

    if selected in ("ru", "en"):
        lang = selected
        mode = "explicit"
        source = "user"
    elif known:
        lang = jellyfin_lang
        mode = "auto"
        source = "jellyfin"
    else:
        lang = "en"
        mode = "auto"
        source = "fallback"

    return {
        "lang": lang,
        "selected": selected,
        "mode": mode,
        "source": source,
        "status": _status_text(lang, selected, source, raw, jellyfin_lang),
        "jellyfin_raw": raw,
        "jellyfin_lang": jellyfin_lang,
        "jellyfin_synced_at": synced,
    }


def fetch_jellyfin_language(store, client) -> dict | None:
    """Читает язык интерфейса Jellyfin; ошибки не ломают синхронизацию."""
    try:
        config = client.get("/System/Configuration")
    except Exception:
        return None
    if not isinstance(config, dict):
        return None
    raw = config.get("UICulture") or config.get("PreferredMetadataLanguage") or ""
    raw = str(raw).strip()
    normalized = resolve_jellyfin_language(raw)
    synced = iso(utc_now())
    store.set_meta(META_RAW, raw)
    store.set_meta(META_LANG, normalized)
    store.set_meta(META_SYNCED, synced)
    return {
        "raw": raw,
        "lang": normalized,
        "synced_at": synced,
    }


@lru_cache(maxsize=8)
def translate_html(template: str, lang: str) -> str:
    if lang != "en":
        return template
    result = template
    # Длинные фразы заменяем первыми, чтобы короткие не портили шаблоны.
    for source in sorted(EN_PHRASES, key=len, reverse=True):
        result = result.replace(source, EN_PHRASES[source])
    return result


def render_html(template: str, lang: str, context: dict | None = None) -> str:
    lang = lang if lang in SUPPORTED else "ru"
    html = translate_html(template, lang)
    html = html.replace('<html lang="ru">', f'<html lang="{lang}">', 1)
    if context is not None:
        payload = dict(context)
        payload["lang"] = lang
        payload.setdefault("errors", ERRORS_EN)
        data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
        injection = f"<script>window.JW_I18N={data};</script>"
        html = html.replace("</head>", injection + "</head>", 1)
    return html
