"""REST-клиент Jellyfin. Jellyfin 12 требует полный заголовок MediaBrowser."""

from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from . import __version__


class JellyfinError(RuntimeError):
    pass


class JellyfinClient:
    def __init__(self, base_url: str, api_key: str, device_id: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.device_id = device_id
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {
            "Accept": "application/json",
            "X-Emby-Token": self.api_key,
            "Authorization": (
                'MediaBrowser Client="JellyWatchers", Device="JellyWatchersServer", '
                f'DeviceId="{self.device_id}", Version="{__version__}", Token="{self.api_key}"'
            ),
        }

    def authenticate(self, username: str, password: str) -> str:
        """Вход администратора Jellyfin; возвращает AccessToken для API."""
        url = self.base_url + "/Users/AuthenticateByName"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": (
                'MediaBrowser Client="JellyWatchers", Device="JellyWatchersServer", '
                f'DeviceId="{self.device_id}", Version="{__version__}"'
            ),
        }
        body = json.dumps(
            {"Username": username, "Pw": password}, ensure_ascii=False
        ).encode("utf-8")
        request = Request(url, data=body, headers=headers, method="POST")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            payload = exc.read().decode("utf-8", errors="replace")[:200]
            raise JellyfinError(f"Jellyfin HTTP {exc.code}: {payload}") from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise JellyfinError(f"Не удалось войти в Jellyfin: {exc}") from exc
        token = data.get("AccessToken") if isinstance(data, dict) else None
        if not token:
            raise JellyfinError("Jellyfin не вернул AccessToken")
        return str(token)

    def get(self, path: str, params: dict | None = None):
        url = self.base_url + path
        if params:
            url += "?" + urlencode(params)
        request = Request(url, headers=self._headers(), method="GET")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:200]
            raise JellyfinError(f"Jellyfin HTTP {exc.code}: {body}") from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise JellyfinError(f"Не удалось получить {path}: {exc}") from exc

    def get_bytes(self, path: str, params: dict | None = None):
        """Возвращает (content_type, bytes) или None для 404."""
        url = self.base_url + path
        if params:
            url += "?" + urlencode(params)
        request = Request(url, headers=self._headers(), method="GET")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return response.headers.get("Content-Type", "image/jpeg"), response.read()
        except HTTPError as exc:
            if exc.code == 404:
                return None
            body = exc.read().decode("utf-8", errors="replace")[:200]
            raise JellyfinError(f"Jellyfin HTTP {exc.code}: {body}") from exc
        except (URLError, TimeoutError) as exc:
            raise JellyfinError(f"Не удалось получить {path}: {exc}") from exc

    def get_image(self, path: str, params: dict | None = None,
                  validators: dict | None = None) -> dict:
        """Запрос картинки с поддержкой условного GET (Last-Modified/ETag).

        Возвращает словарь со status, content_type, body, etag, last_modified.
        Для 304 тело пустое. Для 404 возвращает status=404 без исключения.
        """
        url = self.base_url + path
        if params:
            url += "?" + urlencode(params)
        headers = self._headers()
        for name, value in (validators or {}).items():
            if value:
                headers[str(name)] = str(value)
        request = Request(url, headers=headers, method="GET")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return {
                    "status": int(getattr(response, "status", 200) or 200),
                    "content_type": response.headers.get("Content-Type", "image/jpeg"),
                    "body": response.read(),
                    "etag": response.headers.get("ETag", "") or "",
                    "last_modified": response.headers.get("Last-Modified", "") or "",
                }
        except HTTPError as exc:
            if exc.code == 304:
                return {
                    "status": 304,
                    "content_type": "",
                    "body": b"",
                    "etag": exc.headers.get("ETag", "") or "",
                    "last_modified": exc.headers.get("Last-Modified", "") or "",
                }
            if exc.code == 404:
                return {
                    "status": 404,
                    "content_type": "",
                    "body": b"",
                    "etag": "",
                    "last_modified": "",
                }
            body = exc.read().decode("utf-8", errors="replace")[:200]
            raise JellyfinError(f"Jellyfin HTTP {exc.code}: {body}") from exc
        except (URLError, TimeoutError) as exc:
            raise JellyfinError(f"Не удалось получить {path}: {exc}") from exc

    def info(self) -> dict:
        return self.get("/System/Info")

    def storage(self) -> dict:
        data = self.get("/System/Info/Storage")
        return data if isinstance(data, dict) else {}

    def persons(self) -> list[dict]:
        data = self.get(
            "/Items",
            {
                "IncludeItemTypes": "Person",
                "Fields": "ProviderIds,Name,PrimaryImageTag",
                "Recursive": "true",
            },
        )
        return data.get("Items", []) if isinstance(data, dict) else []

    def users(self) -> list[dict]:
        data = self.get("/Users")
        return data if isinstance(data, list) else []

    def sessions(self) -> list[dict]:
        data = self.get("/Sessions")
        return data if isinstance(data, list) else []

    def played_items(self, user_id: str, limit: int = 500) -> list[dict]:
        data = self.get(
            f"/Users/{quote(user_id, safe='')}/Items",
            {
                "Filters": "IsPlayed",
                "SortBy": "DatePlayed",
                "SortOrder": "Descending",
                "Recursive": "true",
                "Fields": "UserDataLastPlayedDate,RunTimeTicks,People",
                "Limit": limit,
                "EnableTotalRecordCount": "true",
            },
        )
        return data.get("Items", []) if isinstance(data, dict) else []
