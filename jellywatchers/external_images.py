"""Запасные источники постеров актёров, если Jellyfin не отдал картинку."""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import urllib.request

from . import __version__
from .config import Config

USER_AGENT = f"JellyWatchers/{__version__} (self-hosted Jellyfin dashboard)"
TIMEOUT = 6
MISS_TTL = 24 * 3600
MISS_KEY = "external_person_image_miss"
TVDB_TOKEN_TTL = 12 * 3600
MAX_IMAGE_BYTES = 8 * 1024 * 1024
IMDB_ID_RE = re.compile(r"^nm\d+$")

_tvdb_lock = threading.Lock()
_tvdb_token = {"value": "", "expires": 0.0}
_miss_lock = threading.Lock()


def _get_json(url: str, headers: dict | None = None, data: bytes | None = None):
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            **(headers or {}),
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.load(response)


def _fetch_image(url: str) -> tuple[str, bytes] | None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        content_type = (response.headers.get_content_type() or "").lower()
        if not content_type.startswith("image/"):
            return None
        body = response.read(MAX_IMAGE_BYTES + 1)
    if not body or len(body) > MAX_IMAGE_BYTES:
        return None
    return content_type, body


def _tmdb_get(config: Config, path: str):
    key = (config.tmdb_api_key or "").strip()
    if not key:
        return None
    url = "https://api.themoviedb.org/3" + path
    headers = {"Accept": "application/json"}
    if key.startswith("eyJ") and key.count(".") == 2:
        # v4 Read Access Token
        headers["Authorization"] = f"Bearer {key}"
    else:
        separator = "&" if "?" in url else "?"
        url += separator + "api_key=" + urllib.parse.quote(key, safe="")
    return _get_json(url, headers=headers)


def _tmdb_person_image(config: Config, tmdb_id: str, width: int) -> tuple[str, bytes] | None:
    value = str(tmdb_id or "").strip()
    if not value.isdigit():
        return None
    data = _tmdb_get(config, f"/person/{value}")
    path = str((data or {}).get("profile_path") or "").strip()
    if not path.startswith("/"):
        return None
    if width <= 185:
        size = "w185"
    elif width <= 300:
        size = "w300"
    else:
        size = "original"
    url = "https://image.tmdb.org/t/p/" + size + urllib.parse.quote(path, safe="/")
    return _fetch_image(url)


def _tvdb_login(config: Config) -> str:
    key = (config.tvdb_api_key or "").strip()
    if not key:
        return ""
    payload = {"apikey": key}
    pin = (config.tvdb_pin or "").strip()
    if pin:
        payload["pin"] = pin
    data = _get_json(
        "https://api4.thetvdb.com/v4/login",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        data=json.dumps(payload).encode("utf-8"),
    )
    return str(((data or {}).get("data") or {}).get("token") or "")


def _tvdb_token_get(config: Config) -> str:
    now = time.time()
    with _tvdb_lock:
        if _tvdb_token["value"] and float(_tvdb_token["expires"]) > now:
            return str(_tvdb_token["value"])
        token = _tvdb_login(config)
        if token:
            _tvdb_token["value"] = token
            _tvdb_token["expires"] = now + TVDB_TOKEN_TTL
        return token


def _tvdb_person_image(config: Config, tvdb_id: str, width: int) -> tuple[str, bytes] | None:
    value = str(tvdb_id or "").strip()
    if not value.isdigit():
        return None
    token = _tvdb_token_get(config)
    if not token:
        return None
    data = _get_json(
        f"https://api4.thetvdb.com/v4/people/{value}/extended",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
    )
    person = (data or {}).get("data") or {}
    image = str(person.get("image") or "").strip()
    if not image:
        for art in person.get("artworks") or []:
            if isinstance(art, dict) and art.get("image"):
                image = str(art["image"]).strip()
                if image:
                    break
    if not image:
        return None
    return _fetch_image(image)


def _wikidata_image(imdb_id: str, width: int) -> tuple[str, bytes] | None:
    value = str(imdb_id or "").strip()
    if not IMDB_ID_RE.fullmatch(value):
        return None
    query = f'SELECT ?image WHERE {{ ?item wdt:P345 "{value}"; wdt:P18 ?image. }} LIMIT 1'
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode(
        {"format": "json", "query": query}
    )
    data = _get_json(url, headers={"Accept": "application/sparql-results+json"})
    bindings = (((data or {}).get("results") or {}).get("bindings") or [])
    if not bindings:
        return None
    uri = str((bindings[0].get("image") or {}).get("value") or "")
    marker = "/Special:FilePath/"
    if marker not in uri:
        return None
    filename = urllib.parse.unquote(uri.split(marker, 1)[1].split("?", 1)[0])
    if not filename:
        return None
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(
        filename, safe=""
    )
    url += "?" + urllib.parse.urlencode({"width": width})
    return _fetch_image(url)


def _person_providers(store_db, person_id: str) -> dict:
    current = str(person_id or "")
    seen: set[str] = set()
    row = None
    for _ in range(6):
        if not current or current in seen:
            break
        seen.add(current)
        row = store_db.one(
            "SELECT imdb_id, tmdb_id, tvdb_id FROM person_provider_ids WHERE person_id=?",
            (current,),
        )
        if row and any(row.get(key) for key in ("imdb_id", "tmdb_id", "tvdb_id")):
            return row
        alias = store_db.one(
            "SELECT canonical_id FROM person_aliases WHERE alias_id=?", (current,)
        )
        if not alias:
            break
        current = str(alias["canonical_id"] or "")
    return row or {"imdb_id": None, "tmdb_id": None, "tvdb_id": None}


def _is_recent_miss(store_db, person_id: str) -> bool:
    try:
        data = json.loads(store_db.get_meta(MISS_KEY, "{}"))
    except (TypeError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    stamp = data.get(person_id)
    return isinstance(stamp, (int, float)) and time.time() - stamp < MISS_TTL


def _remember_miss(store_db, person_id: str) -> None:
    now = time.time()
    with _miss_lock:
        try:
            data = json.loads(store_db.get_meta(MISS_KEY, "{}"))
            if not isinstance(data, dict):
                data = {}
        except (TypeError, ValueError):
            data = {}
        data = {
            key: stamp
            for key, stamp in data.items()
            if isinstance(stamp, (int, float)) and now - stamp < MISS_TTL
        }
        data[person_id] = now
        store_db.set_meta(MISS_KEY, json.dumps(data, ensure_ascii=False))


def fetch_person(
    config: Config,
    store_db,
    person_id: str,
    width: int,
) -> tuple[str, bytes] | None:
    """Найти постер актёра вне Jellyfin: TMDb → TVDB → IMDb через Wikidata/Commons."""
    if not config.external_images:
        return None
    person_id = str(person_id or "")
    if not person_id or _is_recent_miss(store_db, person_id):
        return None

    providers = _person_providers(store_db, person_id)
    attempts = []
    if config.tmdb_api_key and providers.get("tmdb_id"):
        attempts.append(
            lambda: _tmdb_person_image(config, str(providers["tmdb_id"]), width)
        )
    if config.tvdb_api_key and providers.get("tvdb_id"):
        attempts.append(
            lambda: _tvdb_person_image(config, str(providers["tvdb_id"]), width)
        )
    if providers.get("imdb_id"):
        attempts.append(lambda: _wikidata_image(str(providers["imdb_id"]), width))
    if not attempts:
        return None

    for attempt in attempts:
        try:
            result = attempt()
        except Exception:
            result = None
        if result:
            return result
    _remember_miss(store_db, person_id)
    return None
