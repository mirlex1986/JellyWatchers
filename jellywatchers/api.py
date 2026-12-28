"""HTTP API и дашборд."""

from __future__ import annotations

import base64
import csv
import hmac
import io
import json
import os
import re
import socket
import subprocess
import threading
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, quote, unquote, urlparse, urlsplit

from . import __version__, auth, backup, external_images, i18n, images, keeper, people, rules, setup
from .config import Config
from .db import Store, iso, parse_iso, utc_now
from .history import sync_jellyfin
from .jellyfin import JellyfinClient, JellyfinError
from .views import build_views
from .auth_pages import LOGIN_HTML, SETUP_HTML
from .web import HTML


def _host_uptime() -> float | None:
    try:
        with open("/proc/uptime", encoding="utf-8") as fh:
            return max(0.0, float(fh.read().split()[0]))
    except (OSError, ValueError, IndexError):
        return None


def _host_load() -> list[float] | None:
    try:
        with open("/proc/loadavg", encoding="utf-8") as fh:
            return [float(value) for value in fh.read().split()[:3]]
    except (OSError, ValueError):
        return None


def _host_memory() -> dict | None:
    try:
        values: dict[str, int] = {}
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                values[key] = int(rest.split()[0]) * 1024
        total = values.get("MemTotal", 0)
        available = values.get("MemAvailable", values.get("MemFree", 0))
        if total <= 0:
            return None
        return {
            "total": total,
            "available": max(0, available),
            "used": max(0, total - available),
        }
    except (OSError, ValueError, IndexError):
        return None


def _service_uptime(host_uptime: float | None) -> int | None:
    """Время работы Jellyfin по systemd, если сервис доступен локально."""
    if host_uptime is None:
        return None
    try:
        result = subprocess.run(
            ["systemctl", "show", "jellyfin", "--property=ActiveEnterTimestampMonotonic",
             "--value"],
            capture_output=True, text=True, timeout=2, check=False,
        )
        raw = result.stdout.strip()
        if result.returncode == 0 and raw.isdigit():
            started = int(raw) / 1_000_000
            if started > 0:
                return max(0, int(host_uptime - started))
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return None


def _storage_volumes(storage: dict) -> list[dict]:
    """Сводит папки Jellyfin в уникальные тома: / и /media не дублируются."""
    groups: dict[str, dict] = {}

    def add(folder: object, library: str | None = None) -> None:
        if not isinstance(folder, dict):
            return
        path = str(folder.get("Path") or "")
        free = int(folder.get("FreeSpace") or 0)
        used = int(folder.get("UsedSpace") or 0)
        if not path or (free <= 0 and used <= 0):
            return
        key = str(folder.get("DeviceId") or path)
        group = groups.setdefault(key, {
            "mount": key if key.startswith("/") else path,
            "free": free,
            "used": used,
            "storage_type": str(folder.get("StorageType") or ""),
            "folders": set(),
            "libraries": set(),
        })
        group["free"] = min(group["free"], free)
        group["used"] = max(group["used"], used)
        group["folders"].add(path)
        if library:
            group["libraries"].add(library)

    for key, folder in storage.items():
        if key != "Libraries":
            add(folder)
    for library in storage.get("Libraries", []) or []:
        if not isinstance(library, dict):
            continue
        name = str(library.get("Name") or "")
        for folder in library.get("Folders", []) or []:
            add(folder, name)

    volumes = []
    for group in groups.values():
        total = group["free"] + group["used"]
        volumes.append({
            "mount": group["mount"],
            "free": group["free"],
            "used": group["used"],
            "total": total,
            "used_pct": round(group["used"] * 100.0 / total, 1) if total else 0.0,
            "storage_type": group["storage_type"],
            "folders": sorted(group["folders"]),
            "libraries": sorted(group["libraries"]),
        })
    volumes.sort(key=lambda item: (item["mount"] != "/", item["mount"]))
    return volumes


def _storage_libraries(storage: dict) -> list[dict]:
    result = []
    for library in storage.get("Libraries", []) or []:
        if not isinstance(library, dict):
            continue
        result.append({
            "name": str(library.get("Name") or ""),
            "paths": [
                str(folder.get("Path") or "")
                for folder in library.get("Folders", []) or []
                if isinstance(folder, dict) and folder.get("Path")
            ],
        })
    return sorted(result, key=lambda item: item["name"].casefold())


def public_jellyfin_url(config, host: str = "") -> str:
    """Адрес Jellyfin для ссылок в браузере.

    Если задан JELLYFIN_PUBLIC_URL, используем его. Иначе берём хост из
    запроса к дашборду (браузер пользователя), а схему и порт — из
    JELLYFIN_URL, чтобы ссылка не вела на 127.0.0.1 с удалённого устройства.
    """
    explicit = (getattr(config, "jellyfin_public_url", None) or "").strip().rstrip("/")
    if explicit:
        return explicit
    internal = str(getattr(config, "jellyfin_url", "") or "").strip().rstrip("/")
    if not internal:
        return ""
    request_host = (host or "").split(",", 1)[0].strip()
    if not request_host or any(ch in request_host for ch in "/\\@?# \t\r\n"):
        return internal
    try:
        parsed = urlsplit(internal)
        hostname = urlsplit("//" + request_host).hostname
        port = parsed.port
    except ValueError:
        return internal
    if not hostname:
        return internal
    if ":" in hostname:
        hostname = f"[{hostname}]"
    netloc = f"{hostname}:{port}" if port is not None else hostname
    return parsed._replace(netloc=netloc).geturl().rstrip("/")


class Handler(BaseHTTPRequestHandler):
    config: Config
    store: Store
    server_version = f"JellyWatchers/{__version__}"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args) -> None:
        if args and str(args[1]).startswith(("4", "5")):
            print(f"[http] {self.address_string()} {fmt % args}", flush=True)

    def _send(self, status: int, body: bytes, content_type: str,
              headers: list[tuple[str, str]] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in headers or []:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status: int = 200,
              headers: list[tuple[str, str]] | None = None) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8", headers)

    def _redirect(self, location: str,
                  headers: list[tuple[str, str]] | None = None) -> None:
        self._send(302, b"", "text/plain; charset=utf-8",
                   [("Location", location)] + list(headers or []))

    def _image(self, path: str, query: dict) -> None:
        parts = path.split("/")
        if len(parts) < 5 or parts[3] not in ("item", "user", "person"):
            return self._json({"error": "not found", "error_code": "not_found"}, 404)
        object_id = unquote(parts[4])
        if not object_id:
            return self._json({"error": "not found", "error_code": "not_found"}, 404)
        width = self._param_int(query, "width", 320, 40, 1200)
        image_type = "Primary"
        if parts[3] == "item":
            image_type = (query.get("type") or ["Primary"])[0]
            if image_type not in {"Primary", "Backdrop", "Logo", "Banner", "Thumb", "Box", "BoxRear"}:
                image_type = "Primary"

        cached = images.lookup_entry(
            self.config, object_id, image_type, width, allow_smaller=False
        )
        rule = rules.load(self.store, getattr(self, "config", None))
        if cached and images.is_fresh(cached[0], rule.image_cache_days):
            return self._send_image(cached[1], cached[2])

        client = JellyfinClient(
            self.config.jellyfin_url, self.config.jellyfin_api_key, self.config.device_id
        )
        if parts[3] == "user":
            remote = f"/Users/{quote(object_id, safe='')}/Images/Primary"
        else:
            remote = f"/Items/{quote(object_id, safe='')}/Images/{image_type}"
        response = None
        try:
            response = images.fetch_remote(
                client,
                remote,
                width,
                images.validators(cached[0]) if cached else {},
            )
        except Exception:
            response = None
        if cached:
            status = int((response or {}).get("status") or 0)
            if status == 304:
                images.mark_checked(cached[0], response)
                return self._send_image(cached[1], cached[2])
            body = (response or {}).get("body")
            if status == 200 and body:
                content_type = str(response.get("content_type") or "image/jpeg")
                images.store(
                    self.config,
                    object_id,
                    image_type,
                    width,
                    content_type,
                    bytes(body),
                    store_db=self.store,
                    etag=str(response.get("etag") or ""),
                    last_modified=str(response.get("last_modified") or ""),
                )
                return self._send_image(content_type, bytes(body))
            if status in (404, 410):
                images.mark_checked(cached[0], response)
            return self._send_image(cached[1], cached[2])

        result = None
        if response and int(response.get("status") or 0) == 200 and response.get("body"):
            result = (
                str(response.get("content_type") or "image/jpeg"),
                bytes(response.get("body") or b""),
            )
            etag = str(response.get("etag") or "")
            last_modified = str(response.get("last_modified") or "")
        else:
            etag = ""
            last_modified = ""
        if result is None and parts[3] == "item":
            result = self._image_by_name(client, object_id, image_type, width)
        if result is None and parts[3] == "person":
            result = external_images.fetch_person(self.config, self.store, object_id, width)
        if result is None:
            # Для удалённого из Jellyfin элемента остаётся только кэш; если
            # есть лишь меньший размер, показываем его вместо 404.
            fallback = images.lookup(self.config, object_id, image_type, width)
            if fallback:
                return self._send_image(*fallback)
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        content_type, body = result
        images.store(
            self.config,
            object_id,
            image_type,
            width,
            content_type,
            body,
            store_db=self.store,
            etag=etag,
            last_modified=last_modified,
        )
        self._send_image(content_type, body)

    def _send_image(self, content_type: str, body: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type or "image/jpeg")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(body)

    def _image_by_name(self, client: JellyfinClient, old_id: str, image_type: str, width: int):
        """Плагин хранит старые ID: ищем текущий элемент по названию и берём его постер."""
        cache_key = "image_map"
        try:
            mapping = json.loads(self.store.get_meta(cache_key, "{}"))
        except (ValueError, TypeError):
            mapping = {}
        if old_id in mapping:
            current_id = mapping[old_id]
            try:
                result = client.get_bytes(
                    f"/Items/{quote(current_id, safe='')}/Images/{image_type}",
                    {"MaxWidth": width},
                )
                if result:
                    return result
            except Exception:
                pass

        row = self.store.one("SELECT name FROM items WHERE id=?", (old_id,))
        if not row:
            return None
        name = str(row["name"] or "")
        term = name.split(" - ")[-1].strip() if " - " in name else name
        if not term:
            return None
        try:
            found = client.get(
                "/Items",
                {"SearchTerm": term, "Limit": 10, "Recursive": "true"},
            )
        except Exception:
            return None
        for candidate in (found or {}).get("Items", []):
            if str(candidate.get("Name") or "").lower() != term.lower():
                continue
            current_id = str(candidate.get("Id") or "")
            if not current_id:
                continue
            mapping[old_id] = current_id
            self.store.set_meta(cache_key, json.dumps(mapping))
            try:
                return client.get_bytes(
                    f"/Items/{quote(current_id, safe='')}/Images/{image_type}",
                    {"MaxWidth": width},
                )
            except Exception:
                return None
        return None

    def _public_jellyfin_url(self) -> str:
        headers = getattr(self, "headers", None)
        host = headers.get("Host", "") if headers else ""
        return public_jellyfin_url(getattr(self, "config", None), host)

    def _cookie_header(self) -> str | None:
        headers = getattr(self, "headers", None)
        return headers.get("Cookie") if headers is not None else None

    def _basic_configured(self) -> bool:
        return bool(
            getattr(self.config, "dash_user", None)
            and getattr(self.config, "dash_pass", None)
        )

    def _basic_ok(self) -> bool:
        if not self._basic_configured():
            return False
        headers = getattr(self, "headers", None)
        header = headers.get("Authorization", "") if headers is not None else ""
        if not header.startswith("Basic "):
            return False
        try:
            decoded = base64.b64decode(header[6:].strip()).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            return False
        user, _, password = decoded.partition(":")
        return hmac.compare_digest(user, self.config.dash_user or "") and hmac.compare_digest(
            password, self.config.dash_pass or ""
        )

    def _session_user(self) -> str | None:
        if not auth.is_enabled(self.store):
            return None
        return auth.session_user(self.store, self._cookie_header())

    def _authorized(self) -> bool:
        if self._basic_ok():
            return True
        if auth.is_enabled(self.store):
            return bool(self._session_user())
        if self._basic_configured():
            return False
        return True

    def _auth_state(self) -> dict:
        enabled = auth.is_enabled(self.store)
        legacy = self._basic_configured()
        session_user = self._session_user()
        basic = self._basic_ok()
        if not enabled and not legacy:
            authenticated = True
        else:
            authenticated = bool(session_user or basic)
        return {
            "enabled": enabled,
            "authenticated": authenticated,
            "user": session_user or (
                getattr(self.config, "dash_user", None) if basic else None
            ),
            "legacy": legacy,
            "session": bool(session_user),
        }

    def _deny(self) -> None:
        if self._basic_configured():
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="JellyWatchers"')
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._json({"error": "Требуется вход", "error_code": "auth_required"}, 401)

    @staticmethod
    def _param_int(query: dict, name: str, default: int, low: int, high: int) -> int:
        try:
            return max(low, min(high, int(query.get(name, [default])[0])))
        except (ValueError, TypeError, IndexError):
            return default

    def _filter_user(self, query: dict) -> str | None:
        return (query.get("user_id") or [""])[0] or None

    def _days(self, query: dict) -> int | None:
        """Период в днях или None для «всей истории»."""
        raw = (query.get("days") or [""])[0]
        if not raw:
            return None
        return self._param_int(query, "days", 30, 1, 3650)

    def _since(self, days: int | None) -> str | None:
        return None if days is None else iso(utc_now() - timedelta(days=days))

    def _page(self, template: str = HTML, extra: dict | None = None) -> None:
        context = i18n.resolve_language(self.store, self._cookie_header())
        state = self._auth_state()
        context.update(state)
        context["auth"] = state
        context["app_version"] = __version__
        context["image_rev"] = images.revision(self.store)
        if extra:
            context.update(extra)
        html = i18n.render_html(template, context["lang"], context)
        self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")

    def _setup_page(self) -> None:
        self._page(
            SETUP_HTML,
            {"setup": setup.state(self.store, self.config, self._cookie_header())},
        )

    def _login_page(self) -> None:
        self._page(LOGIN_HTML)

    def _setup_needed(self) -> bool:
        return setup.needs_setup(self.store)

    def _setup_payload(self, payload: dict) -> dict:
        data = dict(payload)
        has_key = any(
            str(data.get(key) or "").strip() for key in ("api_key", "jellyfin_api_key")
        )
        login = any(
            str(data.get(key) or "").strip() for key in ("username", "jellyfin_login")
        )
        password = any(str(data.get(key) or "") for key in ("password", "jellyfin_password"))
        if not has_key and not (login and password):
            existing = (getattr(self.config, "jellyfin_api_key", "") or "").strip()
            if existing:
                data["api_key"] = existing
        return data

    def _handle_setup_post(self, path: str) -> None:
        if not self._setup_needed():
            return self._json(
                {"error": "Настройка уже завершена", "error_code": "setup_completed"},
                404,
            )
        if path == "/api/setup/verify":
            payload = self._read_json()
            if payload is None:
                return
            code = str(payload.get("code") or payload.get("setup_code") or "")
            if not setup.verify_code(self.store, code):
                return self._json(
                    {"error": "Неверный код настройки", "error_code": "setup_code_invalid"},
                    400,
                )
            token = setup.new_setup_cookie(self.store)
            return self._json(
                {"ok": True},
                headers=[("Set-Cookie", setup.setup_cookie_header(token))],
            )
        if path not in ("/api/setup/test-connection", "/api/setup/complete"):
            return self._json({"error": "not found", "error_code": "not_found"}, 404)
        if not setup.authorized(self.store, self._cookie_header()):
            return self._json(
                {"error": "Сначала подтвердите код настройки", "error_code": "setup_locked"},
                403,
            )
        payload = self._read_json()
        if payload is None:
            return
        data = self._setup_payload(payload)
        if path == "/api/setup/test-connection":
            try:
                result = setup.test_connection(data)
            except JellyfinError as exc:
                return self._json(
                    {"error": str(exc), "error_code": "setup_connection_failed"}, 400
                )
            except ValueError as exc:
                return self._json(
                    {"error": str(exc), "error_code": "setup_invalid"}, 400
                )
            result = dict(result)
            result.pop("access_token", None)
            return self._json(result)
        try:
            result = setup.complete(self.store, data, self.config)
        except setup.SetupCompletedError:
            return self._json(
                {"error": "Настройка уже завершена", "error_code": "setup_completed"},
                404,
            )
        except setup.PortInUseError as exc:
            return self._json({"error": str(exc), "error_code": "port_in_use"}, 409)
        except JellyfinError as exc:
            return self._json(
                {"error": str(exc), "error_code": "setup_connection_failed"}, 400
            )
        except ValueError as exc:
            return self._json({"error": str(exc), "error_code": "setup_invalid"}, 400)
        self._json(result)
        callback = getattr(type(self), "on_setup_complete", None)
        if callable(callback):
            threading.Thread(target=callback, daemon=True).start()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        if path == "/api/health":
            return self._json({"ok": True, "version": __version__})
        if self._setup_needed():
            if path == "/setup":
                return self._setup_page()
            if path == "/api/setup/state":
                return self._json(
                    setup.state(self.store, self.config, self._cookie_header())
                )
            if path.startswith("/api/"):
                return self._json(
                    {
                        "error": "Сначала завершите первичную настройку",
                        "error_code": "setup_required",
                    },
                    409,
                )
            return self._redirect("/setup")
        if path == "/setup" or path.startswith("/api/setup/"):
            return self._json(
                {"error": "Настройка уже завершена", "error_code": "setup_completed"},
                404,
            )
        if path == "/login":
            if auth.is_enabled(self.store) and not self._authorized():
                return self._login_page()
            return self._redirect("/")
        if path == "/api/auth/state":
            return self._json(self._auth_state())
        if (
            path in ("/", "/actors", "/server", "/library")
            and auth.is_enabled(self.store)
            and not self._authorized()
        ):
            return self._redirect("/login")
        if not self._authorized():
            return self._deny()
        if path.startswith("/api/image/"):
            return self._image(path, query)
        routes = {
            "/": lambda: self._page(),
            "/actors": lambda: self._page(),
            "/server": lambda: self._page(),
            "/library": lambda: self._page(),
            "/api/status": lambda: self._json(self._status()),
            "/api/server": lambda: self._json(self._server()),
            "/api/live": lambda: self._json(self._live(query)),
            "/api/history": lambda: self._json(self._history(query)),
            "/api/history/filters": lambda: self._json(self._history_filters()),
            "/api/events": lambda: self._json(self._events(query)),
            "/api/stats/summary": lambda: self._json(
                self._summary(self._days(query), self._filter_user(query))
            ),
            "/api/stats/users": lambda: self._json(self._users(query)),
            "/api/stats/items": lambda: self._json(self._items(query)),
            "/api/stats/daily": lambda: self._json(self._daily(query)),
            "/api/stats/monthly": lambda: self._json(self._monthly(query)),
            "/api/stats/calendar": lambda: self._json(self._calendar(query)),
            "/api/stats/calendar/day": lambda: self._json(self._calendar_day(query)),
            "/api/stats/weekdays": lambda: self._json(self._weekdays(query)),
            "/api/stats/libraries": lambda: self._json(self._libraries(query)),
            "/api/stats/genres": lambda: self._json(self._genres(query)),
            "/api/stats/actors": lambda: self._json(self._actors(query)),
            "/api/stats/actor-items": lambda: self._json(self._actor_items(query)),
            "/api/actors/people": lambda: self._json(self._actor_people()),
            "/api/actors/duplicates": lambda: self._json(self._actor_duplicates()),
            "/api/stats/wrapped": lambda: self._json(self._wrapped(query)),
            "/api/stats/clients": lambda: self._json(self._clients(query)),
            "/api/stats/user": lambda: self._json(self._user_detail(query)),
            "/api/stats/item": lambda: self._json(self._item_detail(query)),
            "/api/library": lambda: self._json(self._library_list(query)),
            "/api/library/item": lambda: self._json(self._library_item(query)),
            "/api/keeper": lambda: self._json(self._keeper(query)),
            "/api/keeper/export": lambda: self._keeper_export(query),
            "/api/keeper/settings": lambda: self._json(keeper.load_settings(self.store)),
            "/api/backup": lambda: self._json(self._backup_info()),
            "/api/backup/download": lambda: self._backup_download(),
            "/api/settings/rules": lambda: self._json(
                rules.load(self.store, getattr(self, "config", None)).to_dict()
            ),
            "/api/settings/excluded-items": lambda: self._json(self._excluded_items()),
        }
        handler = routes.get(path)
        return handler() if handler else self._json({"error": "not found", "error_code": "not_found"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/")
        if path.startswith("/api/setup/"):
            return self._handle_setup_post(path)
        if self._setup_needed():
            return self._json(
                {
                    "error": "Сначала завершите первичную настройку",
                    "error_code": "setup_required",
                },
                409,
            )
        if path == "/api/login":
            payload = self._read_json()
            if payload is None:
                return
            if not auth.is_enabled(self.store):
                return self._json(
                    {"error": "Вход по логину и паролю выключен", "error_code": "auth_disabled"},
                    400,
                )
            username = str(payload.get("username") or payload.get("user") or "").strip()
            password = str(payload.get("password") or "")
            if not auth.verify_credentials(self.store, username, password):
                return self._json(
                    {"error": "Неверный логин или пароль", "error_code": "invalid_credentials"},
                    401,
                )
            stored_user = auth.configured_user(self.store) or username
            token = auth.create_session(self.store, stored_user)
            return self._json(
                {"ok": True, "user": stored_user},
                headers=[("Set-Cookie", auth.session_cookie(token))],
            )
        if path == "/api/logout":
            auth.destroy_session(self.store, self._cookie_header())
            return self._json(
                {"ok": True}, headers=[("Set-Cookie", auth.clear_session_cookie())]
            )
        if path not in (
            "/api/sync/jellyfin",
            "/api/backup",
            "/api/backup/run",
            "/api/backup/delete",
            "/api/actors/merge",
            "/api/actors/unmerge",
            "/api/actors/scan",
            "/api/actors/scan-interval",
            "/api/actors/ignore",
            "/api/settings/rules",
            "/api/settings/image-cache",
            "/api/images/refresh",
            "/api/keeper/settings",
            "/api/auth/password",
            "/webhook/jellyfin",
        ):
            return self._json({"error": "not found", "error_code": "not_found"}, 404)
        if not self._authorized():
            return self._deny()
        if path == "/api/auth/password":
            if not auth.is_enabled(self.store):
                return self._json(
                    {"error": "Вход по логину и паролю выключен", "error_code": "auth_disabled"},
                    400,
                )
            payload = self._read_json()
            if payload is None:
                return
            try:
                auth.change_password(
                    self.store,
                    str(payload.get("current_password") or ""),
                    str(payload.get("new_password") or ""),
                )
            except ValueError as exc:
                message = str(exc)
                code = (
                    "invalid_current_password"
                    if "текущий" in message
                    else "password_too_short"
                    if "Пароль" in message
                    else "password_change_failed"
                )
                return self._json({"error": message, "error_code": code}, 400)
            return self._json(
                {"ok": True, "relogin": True},
                headers=[("Set-Cookie", auth.clear_session_cookie())],
            )
        if path == "/api/backup":
            payload = self._read_json()
            if payload is None:
                return
            try:
                days = int(payload.get("interval_days"))
            except (TypeError, ValueError):
                return self._json({"error": "interval_days должен быть числом", "error_code": "interval_days_invalid"}, 400)
            self.store.set_meta("backup_interval_days", str(max(0, min(365, days))))
            return self._json(self._backup_info())
        if path == "/api/backup/run":
            try:
                made = backup.run_backup(self.config, self.store)
            except Exception as exc:
                return self._json({"error": str(exc)}, 500)
            info = self._backup_info()
            info["created"] = made
            return self._json(info)
        if path == "/api/backup/delete":
            payload = self._read_json()
            if payload is None:
                return
            name = str(payload.get("file") or "")
            known = {entry["file"] for entry in backup.list_backups(self.config)}
            if name not in known or os.path.basename(name) != name:
                return self._json({"error": "неизвестная копия", "error_code": "backup_unknown"}, 404)
            try:
                os.remove(os.path.join(backup.backup_dir(self.config), name))
            except OSError as exc:
                return self._json({"error": str(exc)}, 500)
            return self._json(self._backup_info())
        if path == "/api/settings/rules":
            payload = self._read_json()
            if payload is None:
                return
            try:
                result = rules.save(self.store, payload, self.config)
            except (ValueError, TypeError) as exc:
                return self._json({"error": str(exc)}, 400)
            return self._json(result.to_dict())
        if path == "/api/settings/image-cache":
            payload = self._read_json()
            if payload is None:
                return
            try:
                result = rules.save(self.store, payload, self.config)
            except (ValueError, TypeError) as exc:
                return self._json({"error": str(exc)}, 400)
            return self._json(result.to_dict())
        if path == "/api/images/refresh":
            payload = self._read_json()
            if payload is None:
                return
            scope = str(payload.get("scope") or "all").strip().lower()
            if scope not in ("all", "item"):
                return self._json(
                    {"error": "scope должен быть all или item", "error_code": "invalid_scope"},
                    400,
                )
            if scope == "item":
                item_id = str(payload.get("item_id") or "").strip()
                if not item_id:
                    return self._json(
                        {"error": "item_id обязателен", "error_code": "item_id_required"},
                        400,
                    )
                cleared = images.clear(self.config, item_id)
            else:
                cleared = images.clear(self.config)
            revision = images.bump_revision(self.store)
            return self._json({"ok": True, "cleared": cleared, "revision": revision})
        if path == "/api/keeper/settings":
            payload = self._read_json()
            if payload is None:
                return
            try:
                result = keeper.save_settings(self.store, payload)
            except (ValueError, TypeError) as exc:
                return self._json({"error": str(exc)}, 400)
            return self._json(result)
        if path == "/api/actors/scan-interval":
            payload = self._read_json()
            if payload is None:
                return
            try:
                people.set_scan_interval_hours(self.store, payload.get("hours"))
            except ValueError as exc:
                return self._json({"error": str(exc)}, 400)
            return self._json(self._actor_duplicates())
        if path == "/api/actors/scan":
            client = JellyfinClient(
                self.config.jellyfin_url, self.config.jellyfin_api_key, self.config.device_id
            )
            try:
                people.scan_people(
                    self.store,
                    client,
                    force=True,
                    interval_hours=people.scan_interval_hours(self.store),
                )
            except Exception as exc:
                return self._json({"error": str(exc)}, 500)
            return self._json(self._actor_duplicates())
        if path == "/api/actors/ignore":
            payload = self._read_json()
            if payload is None:
                return
            person_id = str(payload.get("person_id") or "")
            if not person_id:
                return self._json({"error": "person_id обязателен", "error_code": "person_id_required"}, 400)
            ignored = 1 if payload.get("ignored") else 0
            self.store.execute(
                "INSERT INTO person_provider_ids(person_id,ignored) VALUES(?,?) "
                "ON CONFLICT(person_id) DO UPDATE SET ignored=excluded.ignored",
                (person_id, ignored),
            )
            return self._json(self._actor_duplicates())
        if path in ("/api/actors/merge", "/api/actors/unmerge"):
            payload = self._read_json()
            if payload is None:
                return
            result = (self._merge_actors(payload) if path == "/api/actors/merge"
                      else self._unmerge_actor(payload))
            if "error" in result:
                return self._json(result, 400)
            return self._json(self._actor_people())
        if path == "/api/sync/jellyfin":
            limit = self._param_int(parse_qs(urlparse(self.path).query), "limit", 500, 1, 5000)
            client = JellyfinClient(
                self.config.jellyfin_url, self.config.jellyfin_api_key, self.config.device_id
            )
            try:
                return self._json(sync_jellyfin(self.config, self.store, client, limit))
            except Exception as exc:
                return self._json({"error": str(exc)}, 500)
        return self._webhook()

    def _read_json(self) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 1_048_576:
            self._json({"error": "empty or too large", "error_code": "empty_or_too_large"}, 400)
            return None
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._json({"error": "invalid json", "error_code": "invalid_json"}, 400)
            return None
        if not isinstance(payload, dict):
            self._json({"error": "expected object", "error_code": "expected_object"}, 400)
            return None
        return payload

    def _backup_info(self) -> dict:
        backups = backup.list_backups(self.config)
        return {
            "interval_days": backup.interval_days(self.store),
            "keep": backup.DEFAULT_KEEP,
            "last_backup": backups[0]["at"] if backups else None,
            "backups": backups,
        }

    def _backup_download(self) -> None:
        backups = backup.list_backups(self.config)
        if not backups:
            return self._json({"error": "нет резервных копий", "error_code": "backup_none"}, 404)
        name = backups[0]["file"]
        try:
            with open(os.path.join(backup.backup_dir(self.config), name), "rb") as fh:
                body = fh.read()
        except OSError:
            return self._json({"error": "не могу прочитать копию", "error_code": "backup_read_failed"}, 500)
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _webhook(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 1_048_576:
            return self._json({"error": "empty or too large", "error_code": "empty_or_too_large"}, 400)
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self._json({"error": "invalid json", "error_code": "invalid_json"}, 400)
        if not isinstance(payload, dict):
            return self._json({"error": "expected object", "error_code": "expected_object"}, 400)
        user = payload.get("User") or {}
        item = payload.get("Item") or {}
        self.store.execute(
            "INSERT INTO events(at,event_type,user_id,item_id,payload) VALUES(?,?,?,?,?)",
            (iso(utc_now()),
             str(payload.get("NotificationType") or payload.get("Event") or "Unknown"),
             str(user.get("Id") or ""), str(item.get("Id") or ""),
             json.dumps(payload, ensure_ascii=False)),
        )
        self._json({"ok": True})

    def _status(self) -> dict:
        counts = {
            table: self.store.one(f"SELECT COUNT(*) AS n FROM {table}")["n"]
            for table in ("play_sessions", "users", "items", "events")
        }
        language = i18n.resolve_language(self.store, self.headers.get("Cookie"))
        return {
            "version": __version__,
            "jellyfin_url": self.config.jellyfin_url,
            "poll_interval": self.config.poll_interval,
            "service_started_at": self.store.get_meta("service_started_at"),
            "counts": counts,
            "last_poll": self.store.get_meta("last_poll"),
            "last_pr_import": self.store.get_meta("last_pr_import"),
            "last_jellyfin_sync": self.store.get_meta("last_jellyfin_sync"),
            "last_error": self.store.get_meta("last_error"),
            "ui_language": language["lang"],
            "ui_language_selected": language["selected"],
            "ui_language_source": language["source"],
            "jellyfin_ui_language": language["jellyfin_raw"],
        }

    def _server(self) -> dict:
        client = JellyfinClient(
            self.config.jellyfin_url, self.config.jellyfin_api_key, self.config.device_id
        )
        info: dict = {}
        storage: dict = {}
        errors: list[str] = []
        try:
            info = client.info()
        except Exception as exc:
            errors.append(f"Jellyfin: {exc}")
        try:
            storage = client.storage()
        except Exception as exc:
            errors.append(f"Хранилище: {exc}")

        host_uptime = _host_uptime()
        started = self.store.get_meta("process_started_at")
        watchers_uptime = None
        if started:
            try:
                watchers_uptime = max(
                    0, int((utc_now() - parse_iso(str(started))).total_seconds())
                )
            except (TypeError, ValueError):
                watchers_uptime = None

        return {
            "hostname": socket.gethostname(),
            "host_uptime_seconds": host_uptime,
            "jellyfin_uptime_seconds": _service_uptime(host_uptime),
            "jellywatchers_uptime_seconds": watchers_uptime,
            "load": _host_load(),
            "memory": _host_memory(),
            "jellyfin": {
                "name": info.get("ServerName"),
                "version": info.get("Version"),
                "pending_restart": bool(info.get("HasPendingRestart")),
                "update_available": bool(info.get("HasUpdateAvailable")),
                "operating_system": (
                    info.get("OperatingSystemDisplayName")
                    or info.get("OperatingSystem")
                    or None
                ),
            },
            "volumes": _storage_volumes(storage),
            "libraries": _storage_libraries(storage),
            "errors": errors,
            "collected_at": iso(utc_now()),
        }

    def _live(self, query: dict | None = None) -> list[dict]:
        threshold = iso(utc_now() - timedelta(seconds=self.config.stale_after * 2))
        user_id = self._filter_user(query or {})
        sql = (
            "SELECT ps.user_id,ps.item_id,ps.started_at,ps.played_seconds,ps.completion,ps.paused,"
            "ps.position_ticks,ps.play_method,ps.client,ps.device,ps.ip,ps.video_codec,ps.audio_codec,"
            "u.name AS user_name,i.name AS item_name,i.type AS item_type,i.series_name,i.missing AS missing,"
            "i.run_ticks,i.season_number,i.episode_number FROM play_sessions ps "
            "LEFT JOIN users u ON u.id=ps.user_id LEFT JOIN items i ON i.id=ps.item_id "
            "WHERE ps.ended_at IS NULL AND ps.last_seen_at>=?"
        )
        params: list = [threshold]
        if user_id:
            sql += " AND ps.user_id=?"
            params.append(user_id)
        sql += " ORDER BY ps.started_at DESC"
        rows = self.store.query(sql, params)
        for row in rows:
            row["paused"] = bool(row.get("paused"))
            position = int(row.get("position_ticks") or 0)
            runtime = int(row.get("run_ticks") or 0)
            row["position_ticks"] = position
            row["run_ticks"] = runtime
            row["progress_pct"] = (
                round(min(100.0, position * 100.0 / runtime), 1) if runtime > 0 else None
            )
        return rows

    def _history(self, query: dict) -> list[dict]:
        limit = self._param_int(query, "limit", 200, 1, 5000)
        user_ids = {value for value in (query.get("user_id") or []) if value}
        types = {
            value
            for value in ((query.get("type") or [""])[0] or "").split(",")
            if value
        }
        devices = {value for value in (query.get("device") or []) if value}
        raw_days = query.get("days", [None])[0]
        since = None
        if raw_days:
            try:
                days = max(1, min(3650, int(raw_days)))
                since = self._since(days)
            except (ValueError, TypeError):
                since = None
        rule = rules.load(self.store, getattr(self, "config", None))
        views = build_views(
            self.store, since=since,
            complete_ratio=rule.complete_ratio,
            min_play_seconds=rule.min_play_seconds,
            excluded_libraries=rule.excluded_libraries,
            excluded_users=rule.excluded_users,
            excluded_items=rule.excluded_items,
        )
        result = []
        for view in views:
            if user_ids and view.get("user_id") not in user_ids:
                continue
            if types:
                item_type = view.get("item_type") or ""
                kind = (
                    "movie"
                    if item_type == "Movie"
                    else "series"
                    if item_type in ("Episode", "Season") or view.get("series_name")
                    else "other"
                )
                if kind not in types:
                    continue
            if devices and (view.get("device") or "") not in devices:
                continue
            result.append(view)
            if len(result) >= limit:
                break
        return result

    def _history_filters(self) -> dict:
        return {
            "users": [
                {"id": row["id"], "name": row["name"]}
                for row in self.store.query("SELECT id, name FROM users ORDER BY name")
            ],
            "types": [
                {"id": "movie", "name": "Фильмы"},
                {"id": "series", "name": "Сериалы"},
            ],
            "libraries": [
                row["library"]
                for row in self.store.query(
                    "SELECT DISTINCT library FROM items "
                    "WHERE library IS NOT NULL AND library<>'' ORDER BY library"
                )
            ],
            "devices": [
                row["device"]
                for row in self.store.query(
                    "SELECT DISTINCT device FROM play_sessions "
                    "WHERE device IS NOT NULL AND device<>'' ORDER BY device"
                )
            ],
        }

    def _events(self, query: dict) -> list[dict]:
        limit = self._param_int(query, "limit", 50, 1, 200)
        return self.store.query(
            "SELECT at,event_type,user_id,item_id,payload FROM events ORDER BY id DESC LIMIT ?",
            (limit,),
        )

    def _monthly(self, query: dict | None = None) -> list[dict]:
        """Просмотры по месяцам за последние 12 месяцев."""
        query = query or {}
        user_id = self._filter_user(query)
        now = utc_now()
        months: list[str] = []
        for offset in range(11, -1, -1):
            month = now.month - offset
            year = now.year
            while month <= 0:
                month += 12
                year -= 1
            months.append(f"{year:04d}-{month:02d}")
        since = months[0] + "-01T00:00:00Z"
        counts = {key: 0 for key in months}
        for play in self.all_plays(since, user_id=user_id, watched_only=True):
            key = (play.get("started_at") or "")[:7]
            if key in counts:
                counts[key] += 1
        return [{"month": key, "plays": counts[key]} for key in months]

    @staticmethod
    def _calendar_title_key(play: dict) -> str:
        if play.get("series_id") or play.get("series_name") or play.get("item_type") == "Episode":
            return "series:" + str(
                play.get("series_id") or (play.get("series_name") or "").casefold()
            )
        return "item:" + str(play.get("item_id") or "")

    def _calendar(self, query: dict):
        """Просмотры по дням: старая лента за N дней или месяц для календаря-дневника."""
        month = (query.get("month") or [""])[0]
        if month:
            return self._calendar_month(query, month)
        days = self._param_int(query, "days", 180, 30, 365)
        user_id = self._filter_user(query)
        since = iso(utc_now() - timedelta(days=days))
        counts: dict[str, int] = {}
        for play in self.all_plays(since, user_id=user_id, watched_only=True):
            key = (play.get("started_at") or "")[:10]
            if key:
                counts[key] = counts.get(key, 0) + 1
        result = []
        for offset in range(days - 1, -1, -1):
            day = (utc_now().date() - timedelta(days=offset)).isoformat()
            result.append({"date": day, "plays": counts.get(day, 0)})
        return result

    def _calendar_month(self, query: dict, month: str) -> dict:
        user_id = self._filter_user(query)
        try:
            start = datetime.strptime(month, "%Y-%m").date().replace(day=1)
        except ValueError:
            start = utc_now().date().replace(day=1)
        month = start.strftime("%Y-%m")
        next_month = (
            date(start.year + 1, 1, 1)
            if start.month == 12
            else date(start.year, start.month + 1, 1)
        )
        since = f"{start.isoformat()}T00:00:00Z"
        until = f"{next_month.isoformat()}T00:00:00Z"
        counts: dict[str, int] = {}
        day_users: dict[str, dict[str, str]] = {}
        day_titles: dict[str, set[str]] = {}
        for play in self.all_plays(since, user_id=user_id, watched_only=True):
            at = play.get("started_at") or ""
            if not at or at < since or at >= until:
                continue
            key = at[:10]
            counts[key] = counts.get(key, 0) + 1
            uid = str(play.get("user_id") or "")
            if uid:
                day_users.setdefault(key, {})[uid] = str(play.get("user_name") or "")
            day_titles.setdefault(key, set()).add(self._calendar_title_key(play))
        days = []
        day_count = (next_month - start).days
        for offset in range(day_count):
            day = start + timedelta(days=offset)
            key = day.isoformat()
            users = [
                {"id": uid, "name": name}
                for uid, name in sorted(
                    day_users.get(key, {}).items(),
                    key=lambda item: ((item[1] or "").casefold(), item[0]),
                )
            ]
            days.append(
                {
                    "date": key,
                    "plays": counts.get(key, 0),
                    "titles": len(day_titles.get(key, set())),
                    "users": users,
                }
            )
        total_plays = sum(item["plays"] for item in days)
        active_days = sum(1 for item in days if item["plays"] > 0)
        best = max(days, key=lambda item: (item["plays"], item["date"]), default=None)
        best_day = (
            {"date": best["date"], "plays": best["plays"]}
            if best and best["plays"]
            else None
        )
        longest_streak = 0
        run = 0
        for item in days:
            if item["plays"] > 0:
                run += 1
                longest_streak = max(longest_streak, run)
            else:
                run = 0
        today = utc_now().date()
        current_streak = 0
        if start <= today < next_month:
            idx = (today - start).days
            if idx > 0 and days[idx]["plays"] == 0:
                idx -= 1
            while idx >= 0 and days[idx]["plays"] > 0:
                current_streak += 1
                idx -= 1
        return {
            "month": month,
            "days": days,
            "summary": {
                "total_plays": total_plays,
                "active_days": active_days,
                "total_days": len(days),
                "average_per_active_day": (
                    round(total_plays / active_days, 1) if active_days else 0
                ),
                "best_day": best_day,
                "current_streak": current_streak,
                "longest_streak": longest_streak,
                "is_current_month": start.year == today.year and start.month == today.month,
            },
        }

    def _calendar_day(self, query: dict) -> list[dict]:
        raw_date = (query.get("date") or [""])[0]
        try:
            day = date.fromisoformat(raw_date)
        except ValueError:
            return []
        start = f"{day.isoformat()}T00:00:00Z"
        until = f"{(day + timedelta(days=1)).isoformat()}T00:00:00Z"
        user_id = self._filter_user(query)
        plays = [
            play
            for play in self.all_plays(start, user_id=user_id, watched_only=True)
            if (play.get("started_at") or "") >= start
            and (play.get("started_at") or "") < until
        ]
        item_ids = sorted({str(play.get("item_id")) for play in plays if play.get("item_id")})
        meta: dict[str, dict] = {}
        if item_ids:
            marks = ",".join("?" for _ in item_ids)
            meta = {
                str(row["id"]): row
                for row in self.store.query(
                    "SELECT id, series_id, series_name, type AS item_type FROM items "
                    f"WHERE id IN ({marks})",
                    item_ids,
                )
            }
        result = []
        for play in plays:
            item_id = str(play.get("item_id") or "")
            info = meta.get(item_id) or {}
            result.append(
                {
                    "user_id": play.get("user_id"),
                    "user_name": play.get("user_name"),
                    "item_id": item_id,
                    "item_name": play.get("item_name"),
                    "item_type": play.get("item_type") or info.get("item_type"),
                    "series_id": play.get("series_id") or info.get("series_id"),
                    "series_name": play.get("series_name") or info.get("series_name"),
                    "season_number": play.get("season_number"),
                    "episode_number": play.get("episode_number"),
                    "started_at": play.get("started_at"),
                    "ended_at": play.get("ended_at"),
                    "played_seconds": play.get("played_seconds") or 0,
                    "play_method": play.get("play_method") or "",
                    "client": play.get("client") or "",
                    "device": play.get("device") or "",
                    "missing": play.get("missing") or 0,
                    "status_only": bool(play.get("status_only")),
                }
            )
        result.sort(
            key=lambda item: (
                item.get("started_at") or "",
                item.get("user_name") or "",
                item.get("item_name") or "",
            )
        )
        return result

    def _status_extra_plays(self, since: str | None) -> dict[str, int]:
        """Просмотры из флагов Jellyfin, которых нет в наших сессиях."""
        extra: dict[str, int] = {}
        for play in self.all_plays(since):
            if play.get("status_only"):
                extra[play["user_id"]] = extra.get(play["user_id"], 0) + 1
        return extra

    def _summary(self, days: int, user_id: str | None = None) -> dict:
        since = self._since(days)
        plays = self.all_plays(since, user_id=user_id)
        seconds = sum(play["played_seconds"] for play in plays)
        transcodes = sum(1 for play in plays if play["play_method"] == "Transcode")
        total = len(plays)
        timed = sum(1 for play in plays if not play.get("status_only"))
        return {
            "days": days,
            "plays": total,
            "timed_plays": timed,
            "untimed_plays": total - timed,
            "time_coverage_pct": round(timed * 100.0 / total, 1) if total else 0.0,
            "watch_hours": round(seconds / 3600.0, 2),
            "users": len({play["user_id"] for play in plays if play.get("user_id")}),
            "users_total": self.store.one("SELECT COUNT(*) AS n FROM users")["n"],
            "transcodes": transcodes,
            "transcode_pct": round(transcodes * 100.0 / total, 1) if total else 0.0,
            "live": self.store.one("SELECT COUNT(*) AS n FROM play_sessions WHERE ended_at IS NULL")["n"],
            "segments": self.store.one("SELECT COUNT(*) AS n FROM play_sessions")["n"],
        }

    def _users(self, query: dict) -> list[dict]:
        since = self._since(self._days(query))
        user_id = self._filter_user(query)
        plays = self.all_plays(since, user_id=user_id)
        users = {
            row["id"]: {
                "user_id": row["id"],
                "user_name": row["name"],
                "plays": 0,
                "titles": 0,
                "hours": 0.0,
                "timed_plays": 0,
            }
            for row in self.store.query("SELECT id, name FROM users")
        }
        if user_id:
            users = {key: value for key, value in users.items() if key == user_id}
        titles: dict[str, set[str]] = {}
        for play in plays:
            uid = play.get("user_id")
            if not uid:
                continue
            entry = users.setdefault(
                uid,
                {"user_id": uid, "user_name": None, "plays": 0, "titles": 0,
                 "hours": 0.0, "timed_plays": 0},
            )
            entry["plays"] += 1
            if not play.get("status_only"):
                entry["timed_plays"] += 1
            entry["hours"] += play["played_seconds"] / 3600.0
            item_type = play.get("item_type") or ""
            key = (
                f"series:{play.get('series_id') or play.get('series_name') or play['item_id']}"
                if item_type in ("Episode", "Season") or play.get("series_id")
                else play["item_id"]
            )
            titles.setdefault(uid, set()).add(key)
        for row in self.store.query(
            "SELECT user_id, series_id FROM series_user_status WHERE played=1"
        ):
            titles.setdefault(row["user_id"], set()).add(f"series:{row['series_id']}")
        result = list(users.values())
        for entry in result:
            entry["hours"] = round(entry["hours"], 2)
            entry["titles"] = len(titles.get(entry["user_id"], ()))
            entry["untimed_plays"] = entry["plays"] - entry["timed_plays"]
        return sorted(result, key=lambda e: (-e["hours"], -e["plays"], e["user_name"] or ""))

    SERIES_RE = re.compile(r"^(.*?)\s+-\s+(?:[sS]\d+[eE]\d+|Season\s+\d+)")

    def _series_label(self, name: str) -> str:
        match = self.SERIES_RE.match(name or "")
        return match.group(1).strip() if match else (name or "")

    def _items(self, query: dict, *, require_complete_series: bool = True) -> list[dict]:
        days = self._days(query)
        limit = self._param_int(query, "limit", 10, 1, 100)
        kind = (query.get("kind") or [""])[0]
        person_id = (query.get("person_id") or [""])[0]
        genre = (query.get("genre") or [""])[0]
        watched_only = str((query.get("watched_only") or [""])[0]).lower() in ("1", "true")
        plays = self.all_plays(
            self._since(days),
            user_id=self._filter_user(query),
            watched_only=watched_only,
        )
        if person_id:
            plays = self._plays_for_person(plays, person_id)
        meta = {
            row["id"]: row
            for row in self.store.query(
                "SELECT id, name, type, series_id, series_name, missing, genres FROM items"
            )
        }
        if genre:
            genre_item_ids = {
                item_id for item_id, row in meta.items()
                if genre in self._genres_of(row.get("genres"))
            }
            genre_series_ids = {
                item_id for item_id, row in meta.items()
                if row.get("type") == "Series"
                and genre in self._genres_of(row.get("genres"))
            }
            genre_series_names = {
                (row.get("name") or "").strip().casefold()
                for item_id, row in meta.items()
                if item_id in genre_series_ids and row.get("name")
            }

            def matches_genre(view: dict) -> bool:
                if view.get("item_id") in genre_item_ids:
                    return True
                info = meta.get(view.get("item_id")) or {}
                series_id = info.get("series_id") or view.get("series_id") or ""
                if series_id and series_id in genre_series_ids:
                    return True
                series_name = (
                    info.get("series_name") or view.get("series_name") or ""
                ).strip().casefold()
                return bool(series_name and series_name in genre_series_names)

            plays = [view for view in plays if matches_genre(view)]
        series_ids = {
            (row["series_name"] or "").strip().casefold(): row["series_id"]
            for row in meta.values()
            if row.get("series_id") and row.get("series_name")
        }
        series_status = {
            (row["user_id"], row["series_id"]): row
            for row in self.store.query(
                "SELECT user_id, series_id, unplayed_count FROM series_user_status"
            )
        }
        played_items = {
            (row["user_id"], row["item_id"])
            for row in self.store.query(
                "SELECT user_id, item_id FROM user_item_status WHERE played=1"
            )
        }
        grouped: dict[str, dict] = {}
        for view in plays:
            item_id = view["item_id"]
            if not item_id:
                continue
            info = meta.get(item_id) or {}
            item_type = view["item_type"] or ""
            episode = item_type in ("Episode", "Season") or bool(info.get("series_id"))
            if episode:
                # Эпизоды и сезоны не считаем отдельно: суммируем по сериалу.
                series_name = info.get("series_name") or self._series_label(view["item_name"])
                series_id = info.get("series_id") or series_ids.get(
                    (series_name or "").strip().casefold(), ""
                )
                key = f"series:{series_id or series_name or item_id}"
                entry = grouped.setdefault(
                    key,
                    {
                        "item_id": series_id or item_id,
                        "item_name": series_name,
                        "item_type": "Series",
                        "kind": "series",
                        "series_id": series_id,
                        "series_name": series_name,
                        "missing": 1,
                        "plays": 0,
                        "hours": 0.0,
                        "last_played": "",
                        "viewers": set(),
                        "user_complete": {},
                        "user_incomplete": {},
                    },
                )
            else:
                entry = grouped.setdefault(
                    item_id,
                    {
                        "item_id": item_id,
                        "item_name": view["item_name"],
                        "item_type": view["item_type"],
                        "kind": "movie" if item_type == "Movie" else "other",
                        "series_name": view["series_name"],
                        "missing": view["missing"],
                        "plays": 0,
                        "hours": 0.0,
                        "last_played": "",
                        "viewers": set(),
                        "user_complete": {},
                        "user_incomplete": {},
                    },
                )
            entry["plays"] += 1
            entry["genres_raw"] = entry.get("genres_raw") or info.get("genres")
            entry["production_year"] = (
                entry.get("production_year") or info.get("production_year")
            )
            entry["hours"] += view["played_seconds"] / 3600.0
            entry["missing"] = 1 if (entry["missing"] and view["missing"]) else 0
            started = view.get("started_at") or ""
            if started > entry["last_played"]:
                entry["last_played"] = started
            if view["user_id"]:
                uid = view["user_id"]
                entry["viewers"].add(uid)
                complete = bool(view.get("complete"))
                known = bool(view.get("known_runtime"))
                previous = entry["user_complete"].get(uid)
                if entry["kind"] == "series":
                    entry["user_complete"][uid] = (
                        complete if previous is None else (previous and complete)
                    )
                else:
                    entry["user_complete"][uid] = (
                        complete if previous is None else (previous or complete)
                    )
                entry["user_incomplete"][uid] = entry["user_incomplete"].get(uid, False) or (
                    known and not complete
                )
        result = []
        for entry in grouped.values():
            entry["hours"] = round(entry["hours"], 2)
            raw_plays = entry["plays"]
            qualifying = set()
            for uid in entry["viewers"]:
                if entry["kind"] == "series":
                    if require_complete_series:
                        status = series_status.get((uid, entry.get("series_id") or ""))
                        # Сериал попадает в топ, только когда просмотрены все серии.
                        ok = bool(status) and int(status["unplayed_count"]) == 0
                    else:
                        # В карточке актёра показываем все тайтлы, которые
                        # учитываются в его топе, включая начатые сериалы.
                        ok = True
                elif entry["kind"] == "movie":
                    ok = (
                        entry["user_complete"].get(uid, False)
                        or (uid, entry["item_id"]) in played_items
                        or not entry["user_incomplete"].get(uid, False)
                    )
                else:
                    ok = True
                if ok:
                    qualifying.add(uid)
            if not qualifying:
                continue
            entry.pop("viewers", None)
            entry.pop("user_complete", None)
            entry.pop("user_incomplete", None)
            viewers = len(qualifying)
            if entry["kind"] == "series":
                # Сериал считаем по зрителям: 10 серий одним человеком = 1 просмотр.
                entry["episodes"] = raw_plays
                entry["plays"] = viewers
            entry["viewers"] = viewers
            result.append(entry)
        if kind in ("movie", "series"):
            result = [entry for entry in result if entry["kind"] == kind]
        # Сначала больше зрителей, затем более свежий просмотр.
        result.sort(key=lambda e: e["last_played"], reverse=True)
        result.sort(key=lambda e: -e["viewers"])
        return result[:limit]

    def _daily(self, query: dict) -> list[dict]:
        days = self._days(query)
        rule = rules.load(self.store, getattr(self, "config", None))
        views = build_views(
            self.store, since=self._since(days), user_id=self._filter_user(query),
            complete_ratio=rule.complete_ratio,
            min_play_seconds=rule.min_play_seconds,
            excluded_libraries=rule.excluded_libraries,
            excluded_users=rule.excluded_users,
            excluded_items=rule.excluded_items,
        )
        # Чем длиннее период, тем крупнее корзина, иначе график не помещается.
        if days is None:
            bucket = "month"
        elif days > 31:
            bucket = "week"
        else:
            bucket = "day"
        grouped: dict[str, dict] = {}
        for view in views:
            started = view["started_at"] or ""
            if not started:
                continue
            if bucket == "month":
                key = started[:7]
            elif bucket == "week":
                moment = datetime.fromisoformat(started.replace("Z", "+00:00"))
                key = (moment.date() - timedelta(days=moment.weekday())).isoformat()
            else:
                key = started[:10]
            entry = grouped.setdefault(
                key, {"day": key, "bucket": bucket, "plays": 0, "hours": 0.0}
            )
            entry["plays"] += 1
            entry["hours"] += view["played_seconds"] / 3600.0
        result = sorted(grouped.values(), key=lambda e: e["day"])
        for entry in result:
            entry["hours"] = round(entry["hours"], 2)
        return result

    WEEKDAYS = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")

    def _weekdays(self, query: dict) -> list[dict]:
        days = self._days(query)
        since = self._since(days)
        plays = self.all_plays(since, user_id=self._filter_user(query), watched_only=True)
        buckets = {
            index: {"weekday": index, "label": self.WEEKDAYS[index], "plays": 0, "hours": 0.0}
            for index in range(7)
        }
        for play in plays:
            started = play.get("started_at")
            if not started:
                continue
            try:
                weekday = datetime.fromisoformat(started.replace("Z", "+00:00")).weekday()
            except ValueError:
                continue
            buckets[weekday]["plays"] += 1
            buckets[weekday]["hours"] += play["played_seconds"] / 3600.0
        result = [buckets[index] for index in range(7)]
        for entry in result:
            entry["hours"] = round(entry["hours"], 2)
        return result

    def _libraries(self, query: dict) -> list[dict]:
        plays = self.all_plays(
            self._since(self._days(query)), user_id=self._filter_user(query)
        )
        rows = self.store.query(
            "SELECT id, library, missing, type, series_id, series_name FROM items"
        )
        meta = {row["id"]: row for row in rows}
        # Эпизод, впервые замеченный в live-сессии после стартовой проверки
        # медиатеки, может быть без библиотеки. Берём её у других элементов
        # того же сериала: сначала по series_id, затем по названию.
        series_library: dict[str, str] = {}
        for row in rows:
            if not row["library"]:
                continue
            if row["series_id"]:
                series_library.setdefault(f"id:{row['series_id']}", row["library"])
            if row["series_name"]:
                series_library.setdefault(f"name:{row['series_name']}", row["library"])
        grouped: dict[str, dict] = {}
        for play in plays:
            # У флага Played без сессии нет ни времени, ни устройства. В блоке
            # «Библиотеки» such запись давала бы фантомный просмотр 0м.
            if play.get("status_only"):
                continue
            item = meta.get(play["item_id"]) or {}
            # Библиотека — это счётчик того, где смотрели. Даже если элемент
            # позже удалили из медиатеки, его прошедшие просмотры остаются
            # в той библиотеке, где он был на момент просмотра.
            library = item.get("library")
            if not library and item.get("type") == "Episode":
                series_id = item.get("series_id")
                series_name = item.get("series_name")
                if series_id:
                    library = series_library.get(f"id:{series_id}")
                if not library and series_name:
                    library = series_library.get(f"name:{series_name}")
            name = library or "Без библиотеки"
            entry = grouped.setdefault(
                name,
                {"library": name, "plays": 0, "hours": 0.0, "viewers": set()},
            )
            entry["plays"] += 1
            entry["hours"] += play["played_seconds"] / 3600.0
            if play.get("user_id"):
                entry["viewers"].add(play["user_id"])
        total = sum(entry["hours"] for entry in grouped.values()) or 1.0
        result = []
        for entry in grouped.values():
            entry["hours"] = round(entry["hours"], 2)
            entry["users"] = len(entry.pop("viewers"))
            entry["share"] = round(entry["hours"] * 100.0 / total, 1)
            result.append(entry)
        result.sort(key=lambda entry: (-entry["hours"], -entry["plays"]))
        return result

    @staticmethod
    def _genres_of(raw: str | None) -> list[str]:
        if not raw:
            return []
        try:
            value = json.loads(raw)
        except (TypeError, ValueError):
            value = str(raw).split(",")
        if not isinstance(value, list):
            return []
        return [str(genre).strip() for genre in value if str(genre).strip()]

    @staticmethod
    def _is_watched(view: dict) -> bool:
        """Просмотр засчитывается, если он завершён или завершённость неизвестна."""
        return bool(view.get("complete")) or not view.get("known_runtime")

    EXCLUDED_TYPES = (
        "Series", "Season", "Folder", "CollectionFolder", "BoxSet", "Playlist", "UserView"
    )

    def all_plays(
        self,
        since: str | None = None,
        *,
        user_id: str | None = None,
        watched_only: bool = False,
        include_segments: bool = False,
    ) -> list[dict]:
        """Единый источник просмотров: наши сессии + флаги Played из Jellyfin.

        Один (.user_id, .item_id) считается один раз. У записей из Jellyfin нет
        времени и истории, поэтому поля времени пустые, а completion = 100.
        """
        rule = rules.load(self.store, getattr(self, "config", None))
        rows = build_views(
            self.store, since=since, user_id=user_id, include_segments=include_segments,
            complete_ratio=rule.complete_ratio,
            min_play_seconds=rule.min_play_seconds,
            excluded_libraries=rule.excluded_libraries,
            excluded_users=rule.excluded_users,
            excluded_items=rule.excluded_items,
        )
        if watched_only:
            rows = [row for row in rows if self._is_watched(row)]
        seen = {(row.get("user_id"), row.get("item_id")) for row in rows}
        placeholders = ",".join("?" for _ in self.EXCLUDED_TYPES)
        sql = (
            "SELECT s.user_id, s.item_id, s.last_played_at, u.name AS user_name, "
            "i.name AS item_name, i.type AS item_type, i.series_id, i.series_name, i.missing, "
            "i.season_number, i.episode_number "
            "FROM user_item_status s "
            "LEFT JOIN users u ON u.id=s.user_id "
            "JOIN items i ON i.id=s.item_id "
            f"WHERE s.played=1 AND i.type NOT IN ({placeholders})"
        )
        params: list = list(self.EXCLUDED_TYPES)
        if user_id:
            sql += " AND s.user_id=?"
            params.append(user_id)
        if rule.excluded_users:
            marks = ",".join("?" for _ in rule.excluded_users)
            sql += f" AND s.user_id NOT IN ({marks})"
            params.extend(rule.excluded_users)
        if rule.excluded_libraries:
            marks = ",".join("?" for _ in rule.excluded_libraries)
            sql += f" AND COALESCE(i.library,'') NOT IN ({marks})"
            params.extend(rule.excluded_libraries)
        if rule.excluded_items:
            marks = ",".join("?" for _ in rule.excluded_items)
            sql += (
                f" AND COALESCE(s.item_id,'') NOT IN ({marks})"
                f" AND COALESCE(i.series_id,'') NOT IN ({marks})"
            )
            params.extend(rule.excluded_items)
            params.extend(rule.excluded_items)
        if since:
            sql += " AND s.last_played_at>=?"
            params.append(since)
        for row in self.store.query(sql, params):
            if (row["user_id"], row["item_id"]) in seen:
                continue
            at = row["last_played_at"] or ""
            if watched_only and not at:
                continue
            rows.append(
                {
                    "view_key": f"status:{row['user_id']}:{row['item_id']}",
                    "user_id": row["user_id"],
                    "user_name": row["user_name"],
                    "item_id": row["item_id"],
                    "item_name": row["item_name"],
                    "item_type": row["item_type"],
                    "series_id": row["series_id"],
                    "series_name": row["series_name"],
                    "missing": row["missing"] or 0,
                    "season_number": row["season_number"],
                    "episode_number": row["episode_number"],
                    "started_at": at,
                    "ended_at": at,
                    "played_seconds": 0.0,
                    "completion": 100.0,
                    "complete": True,
                    "known_runtime": False,
                    "play_method": "",
                    "client": "",
                    "device": "",
                    "source": "jellyfin",
                    "segments": 0,
                    "status_only": True,
                }
            )
            seen.add((row["user_id"], row["item_id"]))
        return rows

    def _person_alias_map(self) -> dict[str, str]:
        return {
            str(row["alias_id"]): str(row["canonical_id"])
            for row in self.store.query("SELECT alias_id, canonical_id FROM person_aliases")
        }

    def _canonical_person(self, person_id: str, aliases: dict[str, str] | None = None) -> str:
        aliases = self._person_alias_map() if aliases is None else aliases
        current = str(person_id or "")
        seen: set[str] = set()
        while current in aliases and current not in seen:
            seen.add(current)
            current = aliases[current]
        return current

    def _people_index(self) -> tuple[dict, dict, dict]:
        people = {
            str(row["id"]): dict(row)
            for row in self.store.query("SELECT id, name, image_tag FROM people")
        }
        aliases = self._person_alias_map()
        canonical = {pid: self._canonical_person(pid, aliases) for pid in people}
        return people, aliases, canonical

    def _ignored_people(self) -> set[str]:
        return {
            str(row["person_id"])
            for row in self.store.query(
                "SELECT person_id FROM person_provider_ids WHERE ignored=1"
            )
        }

    def _actor_item_people(self) -> dict[str, set[str]]:
        """Актёры по тайтлам, включая кредиты на контейнерах сериалов и сезонов.

        В Jellyfin актёры часто привязаны к сериалу или сезону, а просмотры
        учитываются по эпизодам. Разворачиваем такие кредиты на эпизоды, иначе
        сериал пропадает из топа и из карточки актёра.
        """
        people, aliases, canonical = self._people_index()
        by_item: dict[str, set[str]] = {}
        containers: dict[str, list[str]] = {}
        for row in self.store.query(
            "SELECT ip.item_id, ip.person_id, i.type AS item_type, "
            "i.series_id, i.series_name "
            "FROM item_people ip LEFT JOIN items i ON i.id=ip.item_id "
            "WHERE ip.type='Actor'"
        ):
            pid = str(row["person_id"] or "")
            if not pid:
                continue
            item_id = str(row["item_id"] or "")
            if not item_id:
                continue
            cid = canonical.get(pid, self._canonical_person(pid, aliases))
            by_item.setdefault(item_id, set()).add(cid)
            if row["item_type"] == "Series":
                keys = [item_id]
            elif row["item_type"] == "Season":
                keys = []
                if row["series_id"]:
                    keys.append(str(row["series_id"]))
                if row["series_name"]:
                    keys.append("name:" + str(row["series_name"]).strip().casefold())
            else:
                keys = []
            for key in keys:
                containers.setdefault(key, []).append(item_id)
        if containers:
            for row in self.store.query(
                "SELECT id, series_id, series_name FROM items WHERE type='Episode'"
            ):
                keys = []
                if row["series_id"]:
                    keys.append(str(row["series_id"]))
                if row["series_name"]:
                    keys.append("name:" + str(row["series_name"]).strip().casefold())
                cids: set[str] = set()
                for key in keys:
                    for container_id in containers.get(key, ()):
                        cids.update(by_item.get(container_id, ()))
                if cids:
                    by_item.setdefault(str(row["id"]), set()).update(cids)
        return by_item

    def _actor_duplicates(self) -> dict:
        ignored = self._ignored_people()
        ignored_people = [
            {"id": str(row["id"]), "name": row["name"] or ""}
            for row in self.store.query("SELECT id,name FROM people ORDER BY name COLLATE NOCASE")
            if str(row["id"]) in ignored
        ]
        return {
            "scanned_at": people.scanned_at(self.store),
            "interval_hours": people.scan_interval_hours(self.store),
            "groups": people.find_duplicates(self.store, self._person_alias_map()),
            "ignored": sorted(ignored),
            "ignored_people": ignored_people,
        }

    @staticmethod
    def _actor_title_key(play: dict) -> tuple[str, str]:
        """Ключ тайтла для актёров: сериал целиком или отдельный фильм."""
        item_id = str(play.get("item_id") or "")
        series_key = str(play.get("series_id") or "")
        if (not series_key and play.get("item_type") in ("Episode", "Season")
                and play.get("series_name")):
            series_key = "name:" + str(play["series_name"]).strip().casefold()
        return ("series", series_key) if series_key else ("item", item_id)

    def _actor_rows(self, plays: list[dict], limit: int = 30) -> list[dict]:
        """Один актёр = один тайтл у пользователя; сериал считается один раз."""
        people, _, _ = self._people_index()
        ignored = self._ignored_people()
        actors_by_item = self._actor_item_people()
        grouped: dict[str, dict] = {}
        seen: set[tuple] = set()
        for play in plays:
            item_id = str(play.get("item_id") or "")
            if not item_id:
                continue
            title_key = self._actor_title_key(play)
            for cid in actors_by_item.get(item_id, []):
                if cid in ignored:
                    continue
                key = (play.get("user_id"), title_key[0], title_key[1], cid)
                if key in seen:
                    continue
                seen.add(key)
                entry = grouped.setdefault(
                    cid,
                    {
                        "person_id": cid,
                        "name": str((people.get(cid) or {}).get("name") or cid),
                        "plays": 0,
                        "titles": set(),
                        "viewers": set(),
                    },
                )
                entry["plays"] += 1
                entry["titles"].add(title_key)
                if play.get("user_id"):
                    entry["viewers"].add(play["user_id"])
        total = sum(entry["plays"] for entry in grouped.values()) or 1
        result = []
        for entry in grouped.values():
            entry["users"] = len(entry.pop("viewers"))
            entry["titles"] = len(entry["titles"])
            entry["share"] = round(entry["plays"] * 100.0 / total, 1)
            result.append(entry)
        result.sort(key=lambda entry: (-entry["titles"], -entry["users"], -entry["plays"], entry["name"]))
        return result[:limit]

    def _actors(self, query: dict) -> list[dict]:
        since = self._since(self._days(query))
        plays = self.all_plays(since, user_id=self._filter_user(query), watched_only=True)
        limit = self._param_int(query, "limit", 30, 1, 100)
        return self._actor_rows(plays, limit)

    def _plays_for_person(self, plays: list[dict], person_id: str) -> list[dict]:
        """Оставить просмотры тайтлов, где участвует актёр (с учётом дублей)."""
        _, aliases, _ = self._people_index()
        target = self._canonical_person(person_id, aliases)
        if target in self._ignored_people():
            return []
        by_item = self._actor_item_people()
        return [play for play in plays if target in by_item.get(str(play.get("item_id") or ""), ())]

    def _actor_items(self, query: dict) -> list[dict]:
        """Тайтлы, в которых играет актёр: общий список или выбранного пользователя."""
        person_id = (query.get("person_id") or [""])[0]
        if not person_id:
            return []
        sub = dict(query)
        sub["watched_only"] = ["1"]
        sub["limit"] = [str(self._param_int(query, "limit", 100, 1, 100))]
        rows = self._items(sub, require_complete_series=False)
        return self._actor_item_roles(rows, person_id)

    def _actor_item_roles(self, rows: list[dict], person_id: str) -> list[dict]:
        """Добавить роли актёра из item_people к его тайтлам."""
        if not rows:
            return rows
        _, aliases, _ = self._people_index()
        target = self._canonical_person(person_id, aliases)
        alias_ids = {
            str(alias_id)
            for alias_id, canonical_id in aliases.items()
            if self._canonical_person(canonical_id, aliases) == target
        }
        alias_ids.add(target)
        alias_ids.add(str(person_id))
        marks = ",".join("?" for _ in alias_ids)
        role_rows = self.store.query(
            "SELECT ip.item_id, ip.role, i.series_id, i.series_name, i.type AS item_type "
            "FROM item_people ip LEFT JOIN items i ON i.id=ip.item_id "
            f"WHERE ip.type='Actor' AND ip.person_id IN ({marks}) "
            "AND ip.role IS NOT NULL AND TRIM(ip.role)<>'' "
            "ORDER BY CASE i.type WHEN 'Series' THEN 0 WHEN 'Movie' THEN 0 "
            "WHEN 'Season' THEN 1 ELSE 2 END, ip.item_id, ip.role",
            sorted(alias_ids),
        )
        by_item: dict[str, list[str]] = {}
        by_series: dict[str, list[str]] = {}
        by_series_name: dict[str, list[str]] = {}
        for row in role_rows:
            item_id = str(row["item_id"] or "")
            role = str(row["role"] or "").strip()
            if not role:
                continue
            for mapping, key in (
                (by_item, item_id),
                (by_series, str(row["series_id"] or "")),
                (
                    by_series_name,
                    str(row["series_name"] or "").strip().casefold(),
                ),
            ):
                if key:
                    values = mapping.setdefault(key, [])
                    if role not in values:
                        values.append(role)
        result = []
        for row in rows:
            roles: list[str] = []
            item_id = str(row.get("item_id") or "")
            if row.get("kind") == "series" or row.get("item_type") == "Series":
                series_id = str(row.get("series_id") or item_id)
                series_name = str(row.get("series_name") or "").strip().casefold()
                candidates = (
                    by_item.get(series_id, [])
                    + by_series.get(series_id, [])
                    + by_series_name.get(series_name, [])
                )
            else:
                candidates = by_item.get(item_id, [])
            for role in candidates:
                if role and role not in roles:
                    roles.append(role)
            result.append({**row, "roles": roles})
        return result

    def _actor_people(self) -> dict:
        people, aliases, canonical = self._people_index()
        plays = self.all_plays(None, watched_only=True)
        counts = {row["person_id"]: row["plays"] for row in self._actor_rows(plays, 1000)}
        persons = []
        for pid, info in people.items():
            canon = canonical.get(pid, self._canonical_person(pid, aliases))
            persons.append({
                "id": pid,
                "name": str(info.get("name") or pid),
                "canonical_id": canon,
                "plays": counts.get(canon, 0),
            })
        persons.sort(key=lambda p: (-p["plays"], p["name"]))
        groups: dict[str, list[str]] = {}
        for alias_id, canon in aliases.items():
            groups.setdefault(canon, []).append(alias_id)
        grouped = []
        for canon, ids in groups.items():
            grouped.append({
                "canonical_id": canon,
                "canonical_name": str((people.get(canon) or {}).get("name") or canon),
                "aliases": [
                    {"id": aid, "name": str((people.get(aid) or {}).get("name") or aid)}
                    for aid in sorted(ids)
                ],
            })
        grouped.sort(key=lambda g: g["canonical_name"])
        return {"people": persons, "groups": grouped}

    def _merge_actors(self, payload: dict) -> dict:
        people, aliases, _ = self._people_index()
        canonical = self._canonical_person(str(payload.get("canonical_id") or ""), aliases)
        alias_ids = payload.get("alias_ids")
        if not isinstance(alias_ids, list):
            return {"error": "alias_ids должен быть списком", "error_code": "alias_ids_not_list"}
        if canonical not in people:
            return {"error": "неизвестный основной актёр", "error_code": "actor_not_found"}
        changed = 0
        for raw in alias_ids:
            aid = str(raw or "")
            if not aid or aid == canonical or aid not in people:
                continue
            for other, target in list(aliases.items()):
                if target == aid:
                    self.store.execute(
                        "UPDATE person_aliases SET canonical_id=? WHERE alias_id=?",
                        (canonical, other),
                    )
                    aliases[other] = canonical
            self.store.execute(
                "INSERT INTO person_aliases(alias_id,canonical_id,alias_name,source) "
                "VALUES(?,?,?,?) ON CONFLICT(alias_id) DO UPDATE SET "
                "canonical_id=excluded.canonical_id, alias_name=excluded.alias_name",
                (aid, canonical, str(people[aid].get("name") or ""), "manual"),
            )
            aliases[aid] = canonical
            changed += 1
        return {"merged": changed, "canonical_id": canonical}

    def _unmerge_actor(self, payload: dict) -> dict:
        alias_id = str(payload.get("alias_id") or "")
        if not alias_id:
            return {"error": "alias_id обязателен", "error_code": "alias_id_required"}
        self.store.execute("DELETE FROM person_aliases WHERE alias_id=?", (alias_id,))
        return {"unmerged": alias_id}

    def _genres(self, query: dict) -> list[dict]:
        since = self._since(self._days(query))
        plays = self.all_plays(since, user_id=self._filter_user(query), watched_only=True)
        meta = {
            row["id"]: row
            for row in self.store.query("SELECT id, genres FROM items")
        }
        grouped: dict[str, dict] = {}
        for play in plays:
            for genre in self._genres_of(meta.get(play["item_id"], {}).get("genres")):
                entry = grouped.setdefault(
                    genre, {"genre": genre, "plays": 0, "viewers": set()}
                )
                entry["plays"] += 1
                if play.get("user_id"):
                    entry["viewers"].add(play["user_id"])
        total = len(plays) or 1
        result = []
        for entry in grouped.values():
            entry["users"] = len(entry.pop("viewers"))
            entry["share"] = round(entry["plays"] * 100.0 / total, 1)
            result.append(entry)
        result.sort(key=lambda entry: (-entry["plays"], entry["genre"]))
        return result[:15]

    def _wrapped(self, query: dict) -> dict:
        years = sorted(
            {
                int(str(row["year"]))
                for row in self.store.query(
                    "SELECT DISTINCT substr(started_at,1,4) AS year FROM play_sessions "
                    "WHERE started_at IS NOT NULL AND started_at<>'' "
                    "UNION SELECT DISTINCT substr(last_played_at,1,4) FROM user_item_status "
                    "WHERE played=1 AND last_played_at IS NOT NULL"
                )
                if str(row["year"] or "").isdigit()
            },
            reverse=True,
        )
        current = years[0] if years else utc_now().year
        try:
            year = int((query.get("year") or [""])[0])
        except (TypeError, ValueError):
            year = current
        if years and year not in years:
            year = current
        since = f"{year:04d}-01-01T00:00:00Z"
        until = f"{year + 1:04d}-01-01T00:00:00Z"
        entries = [
            play
            for play in self.all_plays(
                since, user_id=self._filter_user(query), watched_only=True
            )
            if (play.get("started_at") or "") < until
        ]
        rule = rules.load(self.store, getattr(self, "config", None))
        excluded_items = set(rule.excluded_items)
        meta = {
            row["id"]: row
            for row in self.store.query(
                "SELECT id, type, series_id, series_name, genres FROM items"
            )
        }
        # В итогах года сериал учитывается только если зритель посмотрел все его серии.
        series_total: dict[str, int] = {}
        for row in meta.values():
            if row["type"] == "Episode":
                if row["id"] in excluded_items or (row.get("series_id") or "") in excluded_items:
                    continue
                key = row["series_id"] or row["series_name"] or ""
                if key:
                    series_total[key] = series_total.get(key, 0) + 1
        series_seen: dict[tuple[str, str], int] = {}
        for row in self.store.query(
            "SELECT s.user_id, s.item_id, i.series_id, i.series_name "
            "FROM user_item_status s JOIN items i ON i.id=s.item_id "
            "WHERE s.played=1 AND i.type='Episode'"
        ):
            if row["item_id"] in excluded_items or (row["series_id"] or "") in excluded_items:
                continue
            key = row["series_id"] or row["series_name"] or ""
            if not key:
                continue
            pair = (row["user_id"] or "", key)
            series_seen[pair] = series_seen.get(pair, 0) + 1
        series_complete = {
            pair
            for pair, count in series_seen.items()
            if count >= series_total.get(pair[1], 0)
        }
        filtered = []
        for view in entries:
            info = meta.get(view["item_id"]) or {}
            item_type = view.get("item_type") or ""
            if item_type in ("Episode", "Season") or info.get("series_id"):
                key = (
                    info.get("series_id")
                    or info.get("series_name")
                    or self._series_label(view.get("item_name") or "")
                )
                if (view.get("user_id") or "", key) not in series_complete:
                    continue
            filtered.append(view)
        entries = filtered
        movies: dict[str, dict] = {}
        series: dict[str, dict] = {}
        days: dict[str, int] = {}
        users: dict[str, dict] = {}
        weekdays: dict[int, int] = {}
        genres: dict[str, int] = {}
        for view in entries:
            info = meta.get(view["item_id"]) or {}
            started = view.get("started_at") or ""
            if started[:10]:
                days[started[:10]] = days.get(started[:10], 0) + 1
            user_id = view.get("user_id") or ""
            if user_id:
                user = users.setdefault(
                    user_id,
                    {"user_id": user_id, "user_name": view.get("user_name") or "", "plays": 0},
                )
                user["plays"] += 1
            try:
                weekday = datetime.fromisoformat(started.replace("Z", "+00:00")).weekday()
                weekdays[weekday] = weekdays.get(weekday, 0) + 1
            except ValueError:
                pass
            for genre in self._genres_of(info.get("genres")):
                genres[genre] = genres.get(genre, 0) + 1
            item_type = view.get("item_type") or ""
            if item_type in ("Episode", "Season") or info.get("series_id"):
                series_name = info.get("series_name") or self._series_label(
                    view.get("item_name") or ""
                )
                key = info.get("series_id") or series_name or view.get("item_id") or ""
                entry = series.setdefault(
                    key,
                    {
                        "item_name": series_name or "Сериал",
                        "plays": 0,
                        "viewers": set(),
                        "last_played": "",
                    },
                )
            elif item_type == "Movie":
                key = view.get("item_id") or ""
                entry = movies.setdefault(
                    key,
                    {
                        "item_id": key,
                        "item_name": view.get("item_name") or "",
                        "plays": 0,
                        "viewers": set(),
                        "last_played": "",
                    },
                )
            else:
                continue
            entry["plays"] += 1
            if user_id:
                entry["viewers"].add(user_id)
            if started > entry["last_played"]:
                entry["last_played"] = started
        for entry in (*movies.values(), *series.values()):
            entry["viewers"] = len(entry.pop("viewers"))
        best_day = max(days.items(), key=lambda pair: (pair[1], pair[0])) if days else None
        top_user = max(users.values(), key=lambda entry: (entry["plays"], entry["user_name"])) if users else None
        top_weekday = max(weekdays.items(), key=lambda pair: (pair[1], -pair[0])) if weekdays else None
        top_genre = max(genres.items(), key=lambda pair: (pair[1], pair[0])) if genres else None
        return {
            "year": year,
            "years": years,
            "plays": len(entries),
            # Тайтл — это фильм или сериал целиком; эпизоды отдельными тайтлами не считаем.
            "titles": len(movies) + len(series),
            "viewers": len(users),
            "movies": sorted(
                movies.values(),
                key=lambda entry: (-entry["viewers"], -entry["plays"], entry["item_name"]),
            )[:5],
            "series": sorted(
                series.values(),
                key=lambda entry: (-entry["viewers"], -entry["plays"], entry["item_name"]),
            )[:5],
            "best_day": {"date": best_day[0], "plays": best_day[1]} if best_day else None,
            "top_user": top_user,
            "top_weekday": (
                {
                    "weekday": top_weekday[0],
                    "label": self.WEEKDAYS[top_weekday[0]],
                    "plays": top_weekday[1],
                }
                if top_weekday
                else None
            ),
            "top_genre": {"genre": top_genre[0], "plays": top_genre[1]} if top_genre else None,
        }

    @staticmethod
    def _collect_client(group: dict, name: str, view: dict) -> None:
        entry = group.setdefault(
            name,
            {"name": name, "plays": 0, "hours": 0.0, "transcodes": 0, "viewers": set()},
        )
        entry["plays"] += 1
        entry["hours"] += view["played_seconds"] / 3600.0
        if view.get("play_method") == "Transcode":
            entry["transcodes"] += 1
        if view.get("user_id"):
            entry["viewers"].add(view["user_id"])

    @staticmethod
    def _finish_clients(group: dict) -> list[dict]:
        result = []
        for entry in group.values():
            entry["hours"] = round(entry["hours"], 2)
            entry["users"] = len(entry.pop("viewers"))
            plays = entry["plays"]
            entry["transcode_pct"] = (
                round(entry.pop("transcodes") * 100.0 / plays, 1) if plays else 0.0
            )
            result.append(entry)
        result.sort(key=lambda entry: (-entry["hours"], -entry["plays"]))
        return result[:10]

    def _clients(self, query: dict) -> dict:
        since = self._since(self._days(query))
        user_id = self._filter_user(query)
        rule = rules.load(self.store, getattr(self, "config", None))
        sql = (
            "SELECT d.client AS client, d.device AS device, d.play_method AS play_method, "
            "d.transcode AS transcode, d.seconds AS seconds, d.user_id AS user_id "
            "FROM session_devices d"
        )
        if rule.excluded_libraries or rule.excluded_items:
            sql += " LEFT JOIN items i ON i.id=d.item_id"
        params: list = []
        conditions: list[str] = []
        if since:
            conditions.append("d.last_seen_at>=?")
            params.append(since)
        if user_id:
            conditions.append("d.user_id=?")
            params.append(user_id)
        if rule.excluded_users:
            marks = ",".join("?" for _ in rule.excluded_users)
            conditions.append(f"d.user_id NOT IN ({marks})")
            params.extend(rule.excluded_users)
        if rule.excluded_libraries:
            marks = ",".join("?" for _ in rule.excluded_libraries)
            conditions.append(f"COALESCE(i.library,'') NOT IN ({marks})")
            params.extend(rule.excluded_libraries)
        if rule.excluded_items:
            marks = ",".join("?" for _ in rule.excluded_items)
            conditions.append(f"COALESCE(d.item_id,'') NOT IN ({marks})")
            conditions.append(f"COALESCE(i.series_id,'') NOT IN ({marks})")
            params.extend(rule.excluded_items)
            params.extend(rule.excluded_items)
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        slices = self.store.query(sql, params)
        clients: dict[str, dict] = {}
        devices: dict[str, dict] = {}
        if not slices:
            views = build_views(
                self.store, since=since, user_id=user_id,
                complete_ratio=rule.complete_ratio,
                min_play_seconds=rule.min_play_seconds,
                excluded_libraries=rule.excluded_libraries,
                excluded_users=rule.excluded_users,
                excluded_items=rule.excluded_items,
            )
            for view in views:
                self._collect_client(clients, view.get("client") or "Неизвестно", view)
                self._collect_client(devices, view.get("device") or "Неизвестно", view)
        else:
            for row in slices:
                view = {
                    "played_seconds": float(row["seconds"] or 0),
                    "play_method": "Transcode" if row["transcode"] else "DirectStream",
                    "user_id": row["user_id"],
                }
                self._collect_client(clients, row["client"] or "Неизвестно", view)
                self._collect_client(devices, row["device"] or "Неизвестно", view)
        return {
            "clients": self._finish_clients(clients),
            "devices": self._finish_clients(devices),
        }

    def _user_detail(self, query: dict) -> dict:
        user_id = (query.get("user_id") or [""])[0]
        if not user_id:
            return {"error": "user_id обязателен", "error_code": "user_id_required"}
        days = self._days(query)
        since = self._since(days)
        user = self.store.one("SELECT id,name FROM users WHERE id=?", (user_id,)) or {
            "id": user_id, "name": "Unknown",
        }
        plays = [
            play
            for play in self.all_plays(since, include_segments=True)
            if play.get("user_id") == user_id
        ]
        meta = {
            row["id"]: row
            for row in self.store.query(
                "SELECT id, series_id, series_name, genres, production_year FROM items"
            )
        }
        catalog_meta = {
            row["id"]: row
            for row in self.store.query(
                "SELECT id, series_id, series_name, genres, production_year FROM catalog_items"
            )
        }
        series_ids = {
            (row["series_name"] or "").strip().casefold(): row["series_id"]
            for row in meta.values()
            if row.get("series_id") and row.get("series_name")
        }
        series_status = {
            row["series_id"]: row
            for row in self.store.query(
                "SELECT series_id, played, unplayed_count, last_played_at "
                "FROM series_user_status WHERE user_id=?",
                (user_id,),
            )
        }
        titles_map: dict[str, dict] = {}
        for view in plays:
            item_id = view["item_id"]
            if not item_id:
                continue
            info = meta.get(item_id) or {}
            item_type = view["item_type"] or ""
            episode = item_type in ("Episode", "Season") or bool(info.get("series_id"))
            if episode:
                # Эпизоды и сезоны не показываем отдельно: суммируем по сериалу.
                series_name = info.get("series_name") or self._series_label(view["item_name"])
                series_id = info.get("series_id") or series_ids.get(
                    (series_name or "").strip().casefold(), ""
                )
                key = f"series:{series_id or series_name or item_id}"
                entry = titles_map.setdefault(
                    key,
                    {
                        "item_id": series_id or item_id,
                        "item_name": series_name,
                        "item_type": "Series",
                        "kind": "series",
                        "series_id": series_id,
                        "series_name": series_name,
                        "missing": 1,
                        "plays": 0,
                        "hours": 0.0,
                        "last_played": "",
                        "any_complete": False,
                        "known_incomplete": False,
                        "genres_raw": None,
                        "production_year": None,
                    },
                )
            else:
                entry = titles_map.setdefault(
                    item_id,
                    {
                        "item_id": item_id,
                        "item_name": view["item_name"],
                        "item_type": view["item_type"],
                        "kind": "movie" if item_type == "Movie" else "other",
                        "series_name": view["series_name"],
                        "missing": view["missing"],
                        "plays": 0,
                        "hours": 0.0,
                        "last_played": "",
                        "any_complete": False,
                        "known_incomplete": False,
                        "genres_raw": None,
                        "production_year": None,
                    },
                )
            entry["plays"] += 1
            entry["hours"] += view["played_seconds"] / 3600.0
            entry["missing"] = 1 if (entry["missing"] and view["missing"]) else 0
            complete = bool(view.get("complete"))
            known = bool(view.get("known_runtime"))
            entry["any_complete"] = entry["any_complete"] or complete
            entry["known_incomplete"] = entry["known_incomplete"] or (known and not complete)
            started = view.get("started_at") or ""
            if started > entry["last_played"]:
                entry["last_played"] = started
        for entry in titles_map.values():
            if entry["kind"] != "series":
                continue
            status = series_status.get(entry.get("series_id") or "") or {}
            last = status.get("last_played_at") or ""
            if last > entry["last_played"]:
                entry["last_played"] = last
        watched: list[dict] = []
        watched_keys: set[str] = set()
        for key, entry in titles_map.items():
            any_complete = entry.pop("any_complete", False)
            known_incomplete = entry.pop("known_incomplete", False)
            if entry["kind"] == "series":
                status = series_status.get(entry.get("series_id") or "")
                ok = bool(status) and int(status["unplayed_count"]) == 0
            elif any_complete or not known_incomplete:
                ok = True
            else:
                ok = False
            if ok:
                watched.append(entry)
                watched_keys.add(key)

        def completion_of(entries: list[tuple[str, dict]]) -> dict:
            total = len(entries)
            done = sum(1 for key, _ in entries if key in watched_keys)
            return {
                "completed": done,
                "total": total,
                "percent": round(done * 100.0 / total, 1) if total else 0.0,
            }

        all_entries = list(titles_map.items())
        completion = completion_of(all_entries)
        completion["movies"] = completion_of(
            [(key, entry) for key, entry in all_entries if entry["kind"] == "movie"]
        )
        completion["series"] = completion_of(
            [(key, entry) for key, entry in all_entries if entry["kind"] == "series"]
        )

        genre_counts: dict[str, int] = {}
        genre_names: dict[str, str] = {}
        decade_counts: dict[int, int] = {}
        for entry in titles_map.values():
            if entry["kind"] == "series":
                series_id = entry.get("series_id") or ""
                info = (
                    meta.get(series_id)
                    or catalog_meta.get(series_id)
                    or {}
                )
            else:
                item_id = entry.get("item_id") or ""
                info = meta.get(item_id) or catalog_meta.get(item_id) or {}
            genres_raw = info.get("genres") or entry.get("genres_raw")
            seen_genres: set[str] = set()
            for genre in self._genres_of(genres_raw):
                gkey = genre.casefold()
                if not gkey or gkey in seen_genres:
                    continue
                seen_genres.add(gkey)
                genre_names.setdefault(gkey, genre)
                genre_counts[gkey] = genre_counts.get(gkey, 0) + 1
            year = info.get("production_year") or entry.get("production_year")
            try:
                year_value = int(year)
            except (TypeError, ValueError):
                year_value = 0
            if 1800 <= year_value <= 2200:
                decade = (year_value // 10) * 10
                decade_counts[decade] = decade_counts.get(decade, 0) + 1

        total_titles = len(titles_map) or 1
        favorite_genres = [
            {
                "genre": genre_names[key],
                "titles": count,
                "share": round(count * 100.0 / total_titles, 1),
            }
            for key, count in sorted(
                genre_counts.items(), key=lambda pair: (-pair[1], genre_names[pair[0]])
            )[:8]
        ]
        favorite_decades = [
            {
                "decade": decade,
                "titles": count,
                "share": round(count * 100.0 / total_titles, 1),
            }
            for decade, count in sorted(decade_counts.items(), key=lambda pair: (-pair[1], -pair[0]))[:8]
        ]
        last_activity = max(
            (entry.get("last_played") or "" for entry in titles_map.values()),
            default="",
        )

        titles = sorted(
            watched, key=lambda e: e.get("last_played") or "", reverse=True
        )[:200]
        for entry in titles:
            entry["hours"] = round(entry["hours"], 2)
            if entry["kind"] == "series":
                entry["episodes"] = entry["plays"]
        for entry in titles_map.values():
            entry.pop("genres_raw", None)
            entry.pop("production_year", None)
        sessions = sorted(plays, key=lambda v: v.get("started_at") or "", reverse=True)
        actor_plays = [p for p in plays if self._is_watched(p)]
        actors = self._actor_rows(actor_plays, 10)
        total_plays = len(plays)
        timed_plays = sum(1 for view in plays if not view.get("status_only"))
        return {
            "user": user,
            "days": days,
            "plays": total_plays,
            "timed_plays": timed_plays,
            "untimed_plays": total_plays - timed_plays,
            "time_coverage_pct": round(timed_plays * 100.0 / total_plays, 1) if total_plays else 0.0,
            "watch_hours": round(sum(v["played_seconds"] for v in plays) / 3600.0, 2),
            "titles_count": len(titles),
            "completion": completion,
            "last_activity": last_activity,
            "favorite_genres": favorite_genres,
            "favorite_decades": favorite_decades,
            "movies": [e for e in titles if e["kind"] == "movie"],
            "series": [e for e in titles if e["kind"] == "series"],
            "actors": actors,
            "sessions": sessions[:200],
        }

    @staticmethod
    def _catalog_genres(raw: str | None) -> list[str]:
        if not raw:
            return []
        try:
            value = json.loads(raw)
        except (TypeError, ValueError):
            return []
        return [str(x) for x in value] if isinstance(value, list) else []

    def _catalog_context(self) -> dict:
        items = {
            row["id"]: row
            for row in self.store.query("SELECT * FROM catalog_items")
        }
        statuses: dict[str, list[dict]] = {}
        status_map: dict[tuple[str, str], dict] = {}
        for row in self.store.query("SELECT * FROM catalog_user_status"):
            statuses.setdefault(row["item_id"], []).append(row)
            status_map[(row["user_id"], row["item_id"])] = row
        users = [
            {"id": row["id"], "name": row["name"]}
            for row in self.store.query("SELECT id, name FROM users ORDER BY name")
        ]
        user_names = {u["id"]: u["name"] for u in users}
        episodes_by_series: dict[str, list[dict]] = {}
        for item in items.values():
            if item.get("type") == "Episode" and item.get("series_id"):
                episodes_by_series.setdefault(item["series_id"], []).append(item)
        return {
            "items": items,
            "statuses": statuses,
            "status_map": status_map,
            "users": users,
            "user_names": user_names,
            "episodes_by_series": episodes_by_series,
        }

    def _excluded_items(self) -> dict:
        rule = rules.load(self.store, getattr(self, "config", None))
        excluded = list(rule.excluded_items)
        if not excluded:
            return {"items": [], "excluded": []}
        cats = {
            str(row["id"]): row
            for row in self.store.query(
                "SELECT id, name, type, series_name, missing, library FROM catalog_items"
            )
        }
        hist = {
            str(row["id"]): row
            for row in self.store.query(
                "SELECT id, name, type, series_name, missing FROM items"
            )
        }
        items = []
        for item_id in excluded:
            row = cats.get(item_id) or hist.get(item_id) or {}
            items.append({
                "id": item_id,
                "name": row.get("name") or item_id,
                "type": row.get("type") or "",
                "series_name": row.get("series_name") or "",
                "library": row.get("library") or "",
                "missing": int(row.get("missing") or 0),
            })
        return {"items": items, "excluded": excluded}

    def _library_list(self, query: dict) -> dict:
        ctx = self._catalog_context()
        items = ctx["items"]
        statuses = ctx["statuses"]
        user_names = ctx["user_names"]
        user_filter = self._filter_user(query)
        q = (query.get("q") or [""])[0].strip().casefold()
        kind = (query.get("type") or [""])[0].strip().lower()
        library = (query.get("library") or [""])[0].strip()
        genre = (query.get("genre") or [""])[0].strip()
        year_raw = (query.get("year") or [""])[0].strip()
        status = (query.get("status") or ["all"])[0].strip().lower()
        sort = (query.get("sort") or ["recent"])[0].strip().lower()
        stale_days = self._param_int(query, "stale_days", 90, 1, 3650)
        recent_days = self._param_int(query, "recent_days", 30, 1, 3650)
        rule = rules.load(self.store, getattr(self, "config", None))
        excluded_items = set(rule.excluded_items)

        def is_excluded(item: dict) -> bool:
            return bool(
                str(item.get("id") or "") in excluded_items
                or str(item.get("series_id") or "") in excluded_items
            )

        now = utc_now()
        stale_cutoff = iso(now - timedelta(days=stale_days))
        recent_cutoff = iso(now - timedelta(days=recent_days))
        year = None
        if year_raw:
            try:
                year = int(year_raw)
            except ValueError:
                year = None

        def activity(row: dict) -> bool:
            return int(row.get("played") or 0) == 1 or int(row.get("play_count") or 0) > 0

        def movie_view(item: dict) -> dict:
            rows = [r for r in statuses.get(item["id"], []) if activity(r)]
            watcher_ids = {r["user_id"] for r in rows}
            last_all = max((r.get("last_played_at") or "" for r in rows), default="")
            if user_filter:
                user_row = ctx["status_map"].get((user_filter, item["id"]))
                user_watched = bool(user_row and activity(user_row))
                last_played = (user_row or {}).get("last_played_at") or None
            else:
                user_watched = bool(watcher_ids)
                last_played = last_all or None
            return {
                "id": item["id"],
                "name": item["name"],
                "type": "Movie",
                "year": item.get("production_year"),
                "library": item.get("library") or "",
                "genres": self._catalog_genres(item.get("genres")),
                "date_created": item.get("date_created"),
                "missing": int(item.get("missing") or 0),
                "run_ticks": item.get("run_ticks"),
                "watchers": len(watcher_ids),
                "watcher_names": [
                    user_names.get(uid, "Unknown")
                    for uid in sorted(watcher_ids)
                    if uid in user_names
                ][:3],
                "last_played": last_played,
                "user_watched": user_watched,
                "excluded": is_excluded(item),
                "total_episodes": None,
                "episodes_watched": None,
                "progress_pct": None,
            }

        def series_view(item: dict) -> dict:
            episodes = ctx["episodes_by_series"].get(item["id"], [])
            episode_ids = {ep["id"] for ep in episodes}
            total_eps = len(episodes)
            per_user: dict[str, dict] = {}
            watched_episode_ids: set[str] = set()
            for ep_id in episode_ids:
                for row in statuses.get(ep_id, []):
                    if not activity(row):
                        continue
                    uid = row["user_id"]
                    entry = per_user.setdefault(
                        uid, {"last": "", "played_eps": set(), "started_eps": set()}
                    )
                    entry["started_eps"].add(ep_id)
                    if int(row.get("played") or 0) == 1:
                        entry["played_eps"].add(ep_id)
                    if row.get("last_played_at"):
                        entry["last"] = max(entry["last"], row["last_played_at"])
                    watched_episode_ids.add(ep_id)
            for row in statuses.get(item["id"], []):
                if not activity(row):
                    continue
                # Jellyfin может отдавать Played=true у сериала без серий
                # (UnplayedItemCount=0). Не считаем это просмотром.
                if (
                    total_eps == 0
                    and int(row.get("play_count") or 0) == 0
                    and not row.get("last_played_at")
                ):
                    continue
                uid = row["user_id"]
                entry = per_user.setdefault(
                    uid, {"last": "", "played_eps": set(), "started_eps": set()}
                )
                if row.get("last_played_at"):
                    entry["last"] = max(entry["last"], row["last_played_at"])
            watcher_ids = set(per_user)
            if user_filter:
                user_watched = user_filter in watcher_ids
                last_played = (per_user.get(user_filter) or {}).get("last") or None
            else:
                user_watched = bool(watcher_ids)
                last_played = max(
                    (entry.get("last") or "" for entry in per_user.values()), default=""
                ) or None
            progress = round(
                (len(watched_episode_ids) * 100.0 / total_eps), 1
            ) if total_eps else None
            return {
                "id": item["id"],
                "name": item["name"],
                "type": "Series",
                "year": item.get("production_year"),
                "library": item.get("library") or "",
                "genres": self._catalog_genres(item.get("genres")),
                "date_created": item.get("date_created"),
                "missing": int(item.get("missing") or 0),
                "run_ticks": item.get("run_ticks"),
                "watchers": len(watcher_ids),
                "watcher_names": [
                    user_names.get(uid, "Unknown")
                    for uid in sorted(watcher_ids)
                    if uid in user_names
                ][:3],
                "last_played": last_played,
                "user_watched": user_watched,
                "excluded": is_excluded(item),
                "total_episodes": total_eps,
                "episodes_watched": len(watched_episode_ids),
                "progress_pct": progress,
            }

        base: list[dict] = []
        for item in items.values():
            if item.get("type") not in ("Movie", "Series"):
                continue
            if kind in ("movie", "movies") and item.get("type") != "Movie":
                continue
            if kind in ("series", "tv") and item.get("type") != "Series":
                continue
            if q and q not in str(item.get("name") or "").casefold():
                continue
            if library and (item.get("library") or "") != library:
                continue
            if year is not None and item.get("production_year") != year:
                continue
            if genre:
                if genre not in self._catalog_genres(item.get("genres")):
                    continue
            base.append(item)

        all_top = [x for x in items.values() if x.get("type") in ("Movie", "Series")]
        libraries = sorted({
            str(x.get("library") or "") for x in all_top if not x.get("missing")
        } - {""})
        genres = sorted({
            g for x in all_top if not x.get("missing")
            for g in self._catalog_genres(x.get("genres"))
        })
        years = sorted({
            int(x["production_year"]) for x in all_top
            if not x.get("missing") and x.get("production_year")
        }, reverse=True)

        summary_base = [series_view(x) if x.get("type") == "Series" else movie_view(x)
                        for x in base if not x.get("missing")]
        deleted_base = [x for x in base if x.get("missing")]
        summary = {
            "total": len(summary_base),
            "watched": sum(1 for x in summary_base if x["user_watched"]),
            "unwatched": sum(1 for x in summary_base if not x["user_watched"]),
            "one_watcher": sum(
                1 for x in summary_base
                if x["watchers"] == 1 and (not user_filter or x["user_watched"])
            ),
            "stale": sum(
                1 for x in summary_base
                if x["last_played"] and x["last_played"] < stale_cutoff
                and (not user_filter or x["user_watched"])
            ),
            "recent": sum(
                1 for x in summary_base
                if x["date_created"] and x["date_created"] >= recent_cutoff
            ),
            "deleted": len(deleted_base),
            "movies": sum(1 for x in summary_base if x["type"] == "Movie"),
            "series": sum(1 for x in summary_base if x["type"] == "Series"),
        }

        result: list[dict] = []
        for raw in base:
            if status == "deleted":
                if not raw.get("missing"):
                    continue
            elif raw.get("missing"):
                continue
            row = series_view(raw) if raw.get("type") == "Series" else movie_view(raw)
            if status == "watched" and not row["user_watched"]:
                continue
            if status == "unwatched":
                if user_filter:
                    if row["user_watched"]:
                        continue
                elif row["watchers"]:
                    continue
            if status == "one_watcher":
                if row["watchers"] != 1:
                    continue
                if user_filter and not row["user_watched"]:
                    continue
            if status == "stale":
                if not row["last_played"] or row["last_played"] >= stale_cutoff:
                    continue
                if user_filter and not row["user_watched"]:
                    continue
            if status == "recent":
                if not row["date_created"] or row["date_created"] < recent_cutoff:
                    continue
            result.append(row)

        if sort == "title":
            result.sort(key=lambda x: str(x.get("name") or "").casefold())
        elif sort == "year":
            result.sort(key=lambda x: (-(int(x.get("year") or 0)), str(x.get("name") or "").casefold()))
        elif sort == "duration":
            result.sort(key=lambda x: (-(int(x.get("run_ticks") or 0)), str(x.get("name") or "").casefold()))
        elif sort == "last_played":
            result.sort(key=lambda x: (x.get("last_played") is not None, x.get("last_played") or ""), reverse=True)
        elif sort == "viewers":
            result.sort(key=lambda x: (x["watchers"], x.get("last_played") or ""), reverse=True)
        else:
            result.sort(key=lambda x: (x.get("date_created") or "", str(x.get("name") or "").casefold()), reverse=True)

        return {
            "items": result,
            "total": len(result),
            "summary": summary,
            "filters": {"libraries": libraries, "genres": genres, "years": years},
            "stale_days": stale_days,
            "recent_days": recent_days,
            "updated_at": self.store.get_meta("catalog_last_sync"),
            "user_id": user_filter,
            "users": ctx["users"],
            "jellyfin_url": self._public_jellyfin_url(),
        }

    def _library_item(self, query: dict) -> dict:
        item_id = (query.get("item_id") or [""])[0]
        if not item_id:
            return {"error": "item_id обязателен", "error_code": "item_id_required"}
        item = self.store.one("SELECT * FROM catalog_items WHERE id=?", (item_id,))
        if not item:
            return {"error": "Элемент не найден", "error_code": "item_not_found"}
        rule = rules.load(self.store, getattr(self, "config", None))
        ctx = self._catalog_context()
        statuses = ctx["statuses"]
        status_map = ctx["status_map"]
        user_names = ctx["user_names"]
        users = ctx["users"]
        is_series = item.get("type") == "Series"
        episodes = []
        if is_series:
            episodes = sorted(
                ctx["episodes_by_series"].get(item_id, []),
                key=lambda x: (
                    int(x.get("season_number") or 0),
                    int(x.get("episode_number") or 0),
                    str(x.get("name") or ""),
                ),
            )
        episode_ids = {ep["id"] for ep in episodes}

        # Размер сериала — сумма доступных эпизодов; сезоны и серии
        # отдельно не хранят собственный размер.
        size_bytes = keeper.catalog_item_size(
            self.store,
            item_id,
            "Series" if is_series else None,
            item.get("name") if is_series else None,
        )

        def activity(row: dict) -> bool:
            return int(row.get("played") or 0) == 1 or int(row.get("play_count") or 0) > 0

        watchers: list[dict] = []
        if is_series:
            total_eps = len(episodes)
            for user in users:
                uid = user["id"]
                played_eps: set[str] = set()
                started_eps: set[str] = set()
                last = ""
                play_count = 0
                for ep_id in episode_ids:
                    row = status_map.get((uid, ep_id))
                    if not row or not activity(row):
                        continue
                    started_eps.add(ep_id)
                    if int(row.get("played") or 0) == 1:
                        played_eps.add(ep_id)
                    play_count += int(row.get("play_count") or 0)
                    if row.get("last_played_at"):
                        last = max(last, row["last_played_at"])
                series_row = status_map.get((uid, item_id))
                series_active = bool(
                    series_row
                    and activity(series_row)
                    and (
                        total_eps > 0
                        or int(series_row.get("play_count") or 0) > 0
                        or bool(series_row.get("last_played_at"))
                    )
                )
                if series_active:
                    play_count += int(series_row.get("play_count") or 0)
                    if series_row.get("last_played_at"):
                        last = max(last, series_row["last_played_at"])
                if not started_eps and not series_active:
                    continue
                progress = round(len(played_eps) * 100.0 / total_eps, 1) if total_eps else 0.0
                watchers.append({
                    "user_id": uid,
                    "user_name": user["name"],
                    "played": 1 if (total_eps and len(played_eps) >= total_eps) else 0,
                    "play_count": play_count,
                    "last_played_at": last or None,
                    "watched_episodes": len(played_eps),
                    "started_episodes": len(started_eps),
                    "total_episodes": total_eps,
                    "progress_pct": progress,
                })
        else:
            for user in users:
                uid = user["id"]
                row = status_map.get((uid, item_id))
                if not row or not activity(row):
                    continue
                watchers.append({
                    "user_id": uid,
                    "user_name": user["name"],
                    "played": int(row.get("played") or 0),
                    "play_count": int(row.get("play_count") or 0),
                    "last_played_at": row.get("last_played_at"),
                })
        watchers.sort(
            key=lambda x: (x.get("last_played_at") or "", x.get("user_name") or ""),
            reverse=True,
        )

        episode_list = []
        if is_series:
            for ep in episodes:
                ep_watchers = []
                for user in users:
                    row = status_map.get((user["id"], ep["id"]))
                    if not row or not activity(row):
                        continue
                    ep_watchers.append({
                        "user_id": user["id"],
                        "user_name": user["name"],
                        "played": int(row.get("played") or 0),
                        "play_count": int(row.get("play_count") or 0),
                        "last_played_at": row.get("last_played_at"),
                    })
                ep_watchers.sort(key=lambda x: x.get("user_name") or "")
                episode_list.append({
                    "id": ep["id"],
                    "name": ep["name"],
                    "season_number": ep.get("season_number"),
                    "episode_number": ep.get("episode_number"),
                    "run_ticks": ep.get("run_ticks"),
                    "missing": int(ep.get("missing") or 0),
                    "watched_by": ep_watchers,
                })

        cast = [
            {"id": row["person_id"], "name": row["name"], "role": row.get("role") or ""}
            for row in self.store.query(
                "SELECT person_id, name, role FROM catalog_people WHERE item_id=? "
                "ORDER BY position, name",
                (item_id,),
            )
        ]
        if is_series:
            views = build_views(
                self.store, series_id=item_id, include_segments=True,
                complete_ratio=rule.complete_ratio,
                min_play_seconds=rule.min_play_seconds,
                excluded_libraries=rule.excluded_libraries,
                excluded_users=rule.excluded_users,
                excluded_items=rule.excluded_items,
            )
        else:
            views = build_views(
                self.store, item_id=item_id, include_segments=True,
                complete_ratio=rule.complete_ratio,
                min_play_seconds=rule.min_play_seconds,
                excluded_libraries=rule.excluded_libraries,
                excluded_users=rule.excluded_users,
                excluded_items=rule.excluded_items,
            )
        sessions = sorted(
            views, key=lambda view: view.get("started_at") or "", reverse=True
        )[:50]
        item_excluded = bool(
            str(item.get("id") or "") in set(rule.excluded_items)
            or str(item.get("series_id") or "") in set(rule.excluded_items)
        )
        return {
            "item": {
                "id": item["id"],
                "name": item["name"],
                "type": item.get("type"),
                "series_id": item.get("series_id"),
                "series_name": item.get("series_name"),
                "season_number": item.get("season_number"),
                "episode_number": item.get("episode_number"),
                "run_ticks": item.get("run_ticks"),
                "library": item.get("library") or "",
                "overview": item.get("overview") or "",
                "production_year": item.get("production_year"),
                "genres": self._catalog_genres(item.get("genres")),
                "imdb_id": item.get("imdb_id"),
                "tmdb_id": item.get("tmdb_id"),
                "tvdb_id": item.get("tvdb_id"),
                "date_created": item.get("date_created"),
                "size_bytes": size_bytes,
                "missing": int(item.get("missing") or 0),
                "excluded": item_excluded,
            },
            "watchers": watchers,
            "episodes": episode_list,
            "cast": cast,
            "sessions": sessions,
            "total_episodes": len(episode_list) if is_series else None,
            "jellyfin_url": self._public_jellyfin_url(),
        }

    def _keeper(self, query: dict) -> dict:
        data = keeper.audit(self.store)
        candidates = list(data.get("candidates") or [])
        category = (query.get("category") or [""])[0]
        library = (query.get("library") or [""])[0]
        q = (query.get("q") or [""])[0].strip().casefold()
        try:
            min_size = int((query.get("min_size") or ["0"])[0])
        except (TypeError, ValueError):
            min_size = 0
        if category:
            candidates = [c for c in candidates if c.get("category") == category]
        if library:
            candidates = [c for c in candidates if c.get("library") == library]
        if q:
            candidates = [
                c for c in candidates
                if q in str(c.get("name") or "").casefold()
                or q in str(c.get("reason") or "").casefold()
            ]
        if min_size > 0:
            candidates = [c for c in candidates if int(c.get("size_bytes") or 0) >= min_size]
        sort = (query.get("sort") or ["size"])[0]
        if sort == "name":
            candidates.sort(key=lambda c: str(c.get("name") or "").casefold())
        elif sort == "watchers":
            candidates.sort(key=lambda c: (int(c.get("watchers") or 0), -int(c.get("size_bytes") or 0)))
        elif sort == "last_played":
            candidates.sort(key=lambda c: c.get("last_played") or "", reverse=True)
        else:
            candidates.sort(key=lambda c: (-int(c.get("size_bytes") or 0), str(c.get("name") or "").casefold()))
        libraries = sorted({
            str(c.get("library")) for c in (data.get("candidates") or []) if c.get("library")
        })
        return {
            **data,
            "candidates": candidates,
            "filtered_count": len(candidates),
            "filters": {"libraries": libraries},
        }

    def _keeper_export(self, query: dict) -> None:
        data = self._keeper(query)
        fmt = (query.get("format") or ["csv"])[0].lower()
        if fmt == "json":
            body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
            content_type = "application/json; charset=utf-8"
            filename = "keeper.json"
        else:
            out = io.StringIO()
            writer = csv.writer(out)
            writer.writerow([
                "category", "category_label", "title", "type", "year", "library",
                "size_bytes", "size_gb", "reason", "watchers", "last_played",
                "media_path", "item_id", "in_catalog",
            ])
            labels = keeper.CATEGORY_LABELS
            for c in data.get("candidates") or []:
                size = int(c.get("size_bytes") or 0)
                writer.writerow([
                    c.get("category") or "",
                    labels.get(c.get("category"), ""),
                    c.get("name") or "",
                    c.get("type") or "",
                    c.get("year") or "",
                    c.get("library") or "",
                    size,
                    f"{size / (1024 ** 3):.2f}" if size else "0.00",
                    c.get("reason") or "",
                    int(c.get("watchers") or 0),
                    c.get("last_played") or "",
                    c.get("media_path") or "",
                    c.get("id") or "",
                    "1" if c.get("in_catalog", True) else "0",
                ])
            body = ("\ufeff" + out.getvalue()).encode("utf-8")
            content_type = "text/csv; charset=utf-8"
            filename = "keeper.csv"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _item_detail(self, query: dict) -> dict:
        item_id = (query.get("item_id") or [""])[0]
        series_name = (query.get("series_name") or [""])[0]
        if not item_id and not series_name:
            return {"error": "item_id обязателен", "error_code": "item_id_required"}
        days = self._days(query)
        since = self._since(days)
        all_plays = self.all_plays(since, watched_only=True, include_segments=True)
        meta = {
            row["id"]: row
            for row in self.store.query("SELECT id, series_id, series_name FROM items")
        }

        if series_name:
            # Детали сериала: собираем все эпизоды с этим названием, включая удалённые.
            views = []
            for view in all_plays:
                info = meta.get(view["item_id"]) or {}
                label = info.get("series_name") or self._series_label(view["item_name"])
                if label == series_name:
                    views.append(view)
            series_id = next(
                (
                    info["series_id"]
                    for info in meta.values()
                    if info.get("series_name") == series_name and info.get("series_id")
                ),
                "",
            )
            item = {
                "id": series_id or (views[0]["item_id"] if views else ""),
                "name": series_name,
                "type": "Series",
                "series_name": series_name,
                "missing": 0,
            }
        else:
            item = self.store.one(
                "SELECT id,name,type,series_name,missing,overview,imdb_id,tmdb_id,tvdb_id,"
                "production_year,run_ticks FROM items WHERE id=?",
                (item_id,),
            )
            if item:
                views = [view for view in all_plays if view["item_id"] == item_id]
            else:
                series = self.store.one(
                    "SELECT series_name FROM items WHERE series_id=? AND series_name IS NOT NULL LIMIT 1",
                    (item_id,),
                )
                if series:
                    item = {
                        "id": item_id,
                        "name": series["series_name"] or "Сериал",
                        "type": "Series",
                        "series_name": series["series_name"],
                        "missing": 0,
                    }
                    views = [
                        view for view in all_plays if view.get("series_id") == item_id
                    ]
                else:
                    item = {
                        "id": item_id, "name": "Unknown", "type": "", "series_name": "",
                        "missing": 0,
                    }
                    views = [view for view in all_plays if view["item_id"] == item_id]
        if item.get("run_ticks"):
            item["run_seconds"] = round(item["run_ticks"] / 10_000_000)
            item.pop("run_ticks", None)
        item["size_bytes"] = keeper.catalog_item_size(
            self.store,
            item.get("id") or item_id,
            item.get("type"),
            item.get("series_name") or series_name or item.get("name"),
        )
        all_views = sorted(views, key=lambda view: view.get("started_at") or "", reverse=True)
        users_map: dict[str, dict] = {}
        for view in all_views:
            uid = view["user_id"]
            if not uid:
                continue
            entry = users_map.setdefault(
                uid,
                {"user_id": uid, "user_name": view["user_name"], "plays": 0, "hours": 0.0},
            )
            entry["plays"] += 1
            entry["hours"] += view["played_seconds"] / 3600.0
        users = sorted(users_map.values(), key=lambda e: (-e["hours"], -e["plays"]))[:100]
        for entry in users:
            entry["hours"] = round(entry["hours"], 2)
        return {
            "item": item,
            "days": days,
            "plays": len(views),
            "watch_hours": round(sum(v["played_seconds"] for v in views) / 3600.0, 2),
            "viewers": len(users_map),
            "users": users,
            "sessions": all_views[:200],
        }
