"""Дисковый кэш постеров: Jellyfin может удалить элемент, а история остаётся."""

from __future__ import annotations

import glob
import os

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


def _folder(config: Config, object_id: str) -> str:
    safe = "".join(ch for ch in object_id if ch.isalnum() or ch in "-_")
    return os.path.join(config.data_dir, "images", safe or "unknown")


def lookup(config: Config, object_id: str, image_type: str, width: int) -> tuple[str, bytes] | None:
    """Найти кэшированное изображение; если точного размера нет — ближайший.

    Больший размер предпочтительнее: уменьшить картинку браузер может,
    а растягивать маленькую — плохо. Для удалённых элементов это единственный
    способ показать шапку или постер, запрошенный в новом размере.
    """
    folder = _folder(config, object_id)
    exact = glob.glob(os.path.join(folder, f"{image_type}-{width}.*"))
    if exact:
        path = sorted(exact)[0]
    else:
        prefix = f"{image_type}-"
        candidates: list[tuple[int, str]] = []
        for candidate in glob.glob(os.path.join(folder, f"{image_type}-*.*")):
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
        path = (min(larger) if larger else max(candidates))[1]
    content_type = CONTENT_TYPES.get(path.rsplit(".", 1)[-1], "image/jpeg")
    try:
        with open(path, "rb") as fh:
            return content_type, fh.read()
    except OSError:
        return None


def store(
    config: Config,
    object_id: str,
    image_type: str,
    width: int,
    content_type: str,
    body: bytes,
) -> None:
    ext = EXTENSIONS.get((content_type or "").split(";")[0].strip().lower())
    if not ext or not body:
        return
    folder = _folder(config, object_id)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{image_type}-{width}.{ext}")
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(body)
    os.replace(tmp, path)


def _fetch(
    config: Config,
    object_id: str,
    image_type: str,
    remote: str,
    width: int,
    client: JellyfinClient,
) -> bool:
    if lookup(config, object_id, image_type, width):
        return False
    try:
        found = client.get_bytes(remote, {"MaxWidth": width})
    except Exception:
        return False
    if not found:
        return False
    store(config, object_id, image_type, width, found[0], found[1])
    return True


def warm(
    config: Config,
    store_db: Store,
    client: JellyfinClient,
    item_width: int = 260,
    backdrop_width: int = 1200,
    user_width: int = 96,
    person_width: int = 160,
    person_limit: int = 50,
) -> dict:
    """Скачать постеры и бэкдропы, пока Jellyfin их ещё отдаёт."""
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
        ):
            saved += 1
    return {
        "items": len(targets), "users": len(users),
        "people": len(persons), "saved": saved,
    }
