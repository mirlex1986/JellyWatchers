"""Дисковый кэш постеров: Jellyfin может удалить элемент, а история остаётся."""

from __future__ import annotations

import glob
import json
import os
import shutil
import time

from .config import Config
from .db import Store
from .jellyfin import JellyfinClient

EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
}
CONTENT_TYPES = {value: key for key, value in EXTENSIONS.items()}
REVISION_KEY = "image_cache_rev"


def _folder(config: Config, object_id: str) -> str:
    safe = "".join(ch for ch in object_id if ch.isalnum() or ch in "-_")
    return os.path.join(config.data_dir, "images", safe or "unknown")


def _meta_path(path: str) -> str:
    return os.path.splitext(path)[0] + ".json"


def _read_meta(path: str) -> dict:
    try:
        with open(_meta_path(path), "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_meta(path: str, data: dict) -> None:
    meta_path = _meta_path(path)
    try:
        os.makedirs(os.path.dirname(meta_path), exist_ok=True)
        tmp = meta_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        os.replace(tmp, meta_path)
    except OSError:
        pass


def lookup_entry(
    config: Config,
    object_id: str,
    image_type: str,
    width: int,
    *,
    allow_smaller: bool = True,
) -> tuple[str, str, bytes] | None:
    """Найти кэшированное изображение: путь, content-type и содержимое.

    Если точного размера нет, выбирается ближайший больший (его можно
    уменьшить в браузере), а при allow_smaller=True — и наибольший меньший.
    """
    folder = _folder(config, object_id)

    def is_image(path: str) -> bool:
        return path.rsplit(".", 1)[-1].lower() in CONTENT_TYPES

    exact = [p for p in glob.glob(os.path.join(folder, f"{image_type}-{width}.*")) if is_image(p)]
    if exact:
        path = sorted(exact)[0]
    else:
        prefix = f"{image_type}-"
        candidates: list[tuple[int, str]] = []
        for candidate in glob.glob(os.path.join(folder, f"{image_type}-*.*")):
            if not is_image(candidate):
                continue
            stem = os.path.basename(candidate).rsplit(".", 1)[0]
            if not stem.startswith(prefix):
                continue
            try:
                cached_width = int(stem[len(prefix):])
            except ValueError:
                continue
            candidates.append((cached_width, candidate))
        if not candidates:
            return None
        larger = [item for item in candidates if item[0] >= width]
        if larger:
            path = min(larger)[1]
        elif allow_smaller:
            path = max(candidates)[1]
        else:
            return None
    content_type = CONTENT_TYPES.get(path.rsplit(".", 1)[-1].lower(), "image/jpeg")
    try:
        with open(path, "rb") as fh:
            return path, content_type, fh.read()
    except OSError:
        return None


def lookup(
    config: Config,
    object_id: str,
    image_type: str,
    width: int,
    *,
    allow_smaller: bool = True,
) -> tuple[str, bytes] | None:
    entry = lookup_entry(
        config, object_id, image_type, width, allow_smaller=allow_smaller
    )
    if not entry:
        return None
    return entry[1], entry[2]


def validators(path: str) -> dict[str, str]:
    """Условные заголовки для перепроверки картинки в Jellyfin."""
    meta = _read_meta(path)
    result: dict[str, str] = {}
    if meta.get("etag"):
        result["If-None-Match"] = str(meta["etag"])
    if meta.get("last_modified"):
        result["If-Modified-Since"] = str(meta["last_modified"])
    return result


def checked_at(path: str) -> float:
    meta = _read_meta(path)
    try:
        value = float(meta.get("checked_at"))
        if value > 0:
            return value
    except (TypeError, ValueError):
        pass
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0


def is_fresh(path: str, ttl_days: int | float) -> bool:
    ttl = max(0.0, float(ttl_days)) * 86400.0
    try:
        return time.time() - checked_at(path) < ttl
    except (TypeError, ValueError):
        return False


def mark_checked(path: str, response: dict | None = None) -> None:
    meta = _read_meta(path)
    meta["checked_at"] = time.time()
    if isinstance(response, dict):
        if response.get("etag"):
            meta["etag"] = str(response["etag"])
        if response.get("last_modified"):
            meta["last_modified"] = str(response["last_modified"])
    _write_meta(path, meta)


def store(
    config: Config,
    object_id: str,
    image_type: str,
    width: int,
    content_type: str,
    body: bytes,
    *,
    store_db: Store | None = None,
    etag: str = "",
    last_modified: str = "",
    bump: bool = True,
) -> bool:
    ext = EXTENSIONS.get((content_type or "").split(";")[0].strip().lower())
    if not ext or not body:
        return False
    folder = _folder(config, object_id)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{image_type}-{width}.{ext}")
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(body)
    os.replace(tmp, path)
    # Если тип картинки изменился, убираем старый файл того же размера.
    for old in glob.glob(os.path.join(folder, f"{image_type}-{width}.*")):
        if old == path or old.endswith(".json") or old.endswith(".tmp"):
            continue
        if old.rsplit(".", 1)[-1].lower() in CONTENT_TYPES:
            try:
                os.remove(old)
            except OSError:
                pass
    _write_meta(
        path,
        {
            "checked_at": time.time(),
            "etag": str(etag or ""),
            "last_modified": str(last_modified or ""),
        },
    )
    if store_db is not None and bump:
        bump_revision(store_db)
    return True


def revision(store_db: Store) -> int:
    try:
        return max(0, int(store_db.get_meta(REVISION_KEY, "0") or 0))
    except (TypeError, ValueError):
        return 0


def bump_revision(store_db: Store) -> int:
    value = revision(store_db) + 1
    store_db.set_meta(REVISION_KEY, str(value))
    return value


def clear(config: Config, object_id: str | None = None) -> int:
    """Удалить кэш картинок элемента или весь кэш. Возвращает число файлов."""
    root = os.path.join(config.data_dir, "images")
    target = _folder(config, object_id) if object_id else root
    removed = 0
    for folder, _, files in os.walk(target):
        for name in files:
            if name.rsplit(".", 1)[-1].lower() in CONTENT_TYPES:
                removed += 1
    try:
        if object_id:
            shutil.rmtree(target)
        else:
            shutil.rmtree(root)
    except FileNotFoundError:
        pass
    except OSError:
        pass
    return removed


def _fetch(
    config: Config,
    object_id: str,
    image_type: str,
    remote: str,
    width: int,
    client: JellyfinClient,
    *,
    ttl_days: int | float = 7,
    force: bool = False,
    store_db: Store | None = None,
) -> bool:
    entry = lookup_entry(config, object_id, image_type, width, allow_smaller=False)
    if entry and not force and is_fresh(entry[0], ttl_days):
        return False
    headers = {} if force or not entry else validators(entry[0])
    try:
        response = fetch_remote(client, remote, width, headers)
    except Exception:
        if entry:
            mark_checked(entry[0])
        return False
    if not isinstance(response, dict):
        return False
    status = int(response.get("status") or 0)
    if status == 304:
        if entry:
            mark_checked(entry[0], response)
        return False
    if status != 200 or not response.get("body"):
        if entry:
            mark_checked(entry[0], response)
        return False
    return store(
        config,
        object_id,
        image_type,
        width,
        str(response.get("content_type") or "image/jpeg"),
        bytes(response.get("body") or b""),
        store_db=store_db,
        etag=str(response.get("etag") or ""),
        last_modified=str(response.get("last_modified") or ""),
    )


def fetch_remote(client, remote: str, width: int, headers: dict | None = None) -> dict | None:
    """Получить картинку из Jellyfin или простого клиента с get_bytes."""
    headers = headers or {}
    getter = getattr(client, "get_image", None)
    if callable(getter):
        result = getter(remote, {"MaxWidth": width}, validators=headers)
        if isinstance(result, dict):
            return result
    legacy = getattr(client, "get_bytes", None)
    if not callable(legacy):
        return None
    found = legacy(remote, {"MaxWidth": width})
    if not found:
        return None
    content_type, body = found
    return {"status": 200, "content_type": content_type, "body": body}


def warm(
    config: Config,
    store_db: Store,
    client: JellyfinClient,
    item_width: int = 260,
    backdrop_width: int = 1200,
    user_width: int = 96,
    person_width: int = 160,
    person_limit: int = 50,
    ttl_days: int | float = 7,
    force: bool = False,
) -> dict:
    """Скачать постеры и бэкдропы и перепроверить устаревшие в Jellyfin."""
    item_ids = {row["id"] for row in store_db.query("SELECT id FROM items WHERE missing=0")}
    series_ids = {
        row["series_id"]
        for row in store_db.query("SELECT DISTINCT series_id FROM items WHERE series_id IS NOT NULL")
    }
    targets = sorted(item_ids | series_ids)
    saved = 0
    for object_id in targets:
        for image_type, width in (("Primary", item_width), ("Backdrop", backdrop_width)):
            if _fetch(
                config,
                object_id,
                image_type,
                f"/Items/{object_id}/Images/{image_type}",
                width,
                client,
                ttl_days=ttl_days,
                force=force,
                store_db=store_db,
            ):
                saved += 1
    users = [row["id"] for row in store_db.query("SELECT id FROM users")]
    for object_id in users:
        if _fetch(
            config,
            object_id,
            "Primary",
            f"/Users/{object_id}/Images/Primary",
            user_width,
            client,
            ttl_days=ttl_days,
            force=force,
            store_db=store_db,
        ):
            saved += 1
    # Постеры актёров греем только для популярных: полный список на 1000+ человек
    # задерживал бы старт сервиса на минуты. Остальные подтянутся по запросу.
    persons = [
        str(row["person_id"])
        for row in store_db.query(
            "SELECT ip.person_id, COUNT(DISTINCT s.user_id || ':' || COALESCE(i.series_id, i.id)) AS plays "
            "FROM item_people ip "
            "JOIN user_item_status s ON s.item_id=ip.item_id AND s.played=1 "
            "LEFT JOIN items i ON i.id=ip.item_id "
            "WHERE ip.type='Actor' GROUP BY ip.person_id "
            "ORDER BY plays DESC LIMIT ?",
            (person_limit,),
        )
    ]
    for object_id in persons:
        if _fetch(
            config,
            object_id,
            "Primary",
            f"/Items/{object_id}/Images/Primary",
            person_width,
            client,
            ttl_days=ttl_days,
            force=force,
            store_db=store_db,
        ):
            saved += 1
    return {
        "items": len(targets), "users": len(users),
        "people": len(persons), "saved": saved,
    }
