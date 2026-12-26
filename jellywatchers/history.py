"""Импорт истории: плагин Playback Reporting (точно) и API Jellyfin (приблизительно)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

from . import i18n
from .config import Config
from .db import Store, iso, now_iso, utc_now
from .jellyfin import JellyfinClient
from .views import COMPLETE_RATIO


def _parse_jellyfin(value: str) -> datetime:
    value = re.sub(r"\.(\d{6})\d+", r".\1", value.strip().replace("Z", "+00:00"))
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _upsert_item(store: Store, item_id: str, name: str, item_type: str) -> None:
    store.execute(
        "INSERT INTO items(id,name,type,updated_at) VALUES(?,?,?,?) "
        "ON CONFLICT(id) DO UPDATE SET name=excluded.name, type=excluded.type",
        (item_id, name, item_type, now_iso()),
    )


def library_roots(client: JellyfinClient) -> list[tuple[str, str]]:
    """Корневые пути медиатек Jellyfin: (путь, название библиотеки)."""
    roots: list[tuple[str, str]] = []
    try:
        folders = client.get("/Library/VirtualFolders")
    except Exception:
        folders = None
    if isinstance(folders, list):
        for lib in folders:
            name = str(lib.get("Name") or "")
            for location in lib.get("Locations") or []:
                roots.append((str(location).rstrip("/"), name))
    if roots:
        return roots
    try:
        data = client.get("/Library/MediaFolders")
    except Exception:
        return []
    items = (data or {}).get("Items", []) if isinstance(data, dict) else []
    for lib in items:
        name = str(lib.get("Name") or "")
        path = str(lib.get("Path") or "").rstrip("/")
        if path:
            roots.append((path, name))
    return roots


def library_for(path: str, roots: list[tuple[str, str]]) -> str | None:
    """Библиотека по самому длинному совпавшему корню пути."""
    best: tuple[int, str] | None = None
    for root, name in roots:
        if path == root or path.startswith(root + "/"):
            if best is None or len(root) > best[0]:
                best = (len(root), name)
    return best[1] if best else None


def reconcile_activity(
    store: Store, client: JellyfinClient, days: int = 7,
    complete_ratio: float = COMPLETE_RATIO,
) -> dict:
    """Восстановить время завершённых просмотров из Activity Log Jellyfin.

    Jellyfin не хранит PlayDuration: в UserData только PlayCount и LastPlayedDate.
    Но Activity Log содержит события VideoPlayback и VideoPlaybackStopped с
    реальными timestamp. Если наш опрос пропустил часть сессии (например, из-за
    ошибки), досчитываем время по этим интервалам, с потолком по хронометражу.
    """
    since = iso(utc_now() - timedelta(days=days))
    rows = store.query(
        "SELECT s.user_id, s.item_id, s.last_played_at, i.run_ticks "
        "FROM user_item_status s JOIN items i ON i.id=s.item_id "
        "WHERE s.played=1 AND s.last_played_at>=?",
        (since,),
    )
    checked = 0
    fixed = 0
    for row in rows:
        run_seconds = int(row["run_ticks"] or 0) / 10_000_000.0
        if run_seconds <= 0:
            continue
        session = store.one(
            "SELECT * FROM play_sessions WHERE user_id=? AND item_id=? "
            "ORDER BY started_at DESC LIMIT 1",
            (row["user_id"], row["item_id"]),
        )
        if not session:
            continue
        checked += 1
        if float(session["played_seconds"] or 0) >= run_seconds * complete_ratio:
            continue
        data = client.get(
            "/System/ActivityLog/Entries",
            {
                "StartIndex": "0",
                "Limit": "100",
                "ItemId": row["item_id"],
                "UserId": row["user_id"],
            },
        )
        events = []
        for event in (data or {}).get("Items", []):
            event_type = event.get("Type")
            if event_type not in ("VideoPlayback", "VideoPlaybackStopped"):
                continue
            try:
                moment = _parse_jellyfin(str(event.get("Date") or ""))
            except ValueError:
                continue
            events.append((moment, event_type))
        events.sort(key=lambda pair: pair[0])
        total = 0.0
        opened = None
        previous_stop = None
        last_stop = None
        for moment, event_type in events:
            if event_type == "VideoPlayback":
                opened = moment
                continue
            start = opened or previous_stop
            if start is not None:
                total += max(0.0, (moment - start).total_seconds())
            opened = None
            previous_stop = moment
            last_stop = moment
        total = min(total, run_seconds)
        if total <= float(session["played_seconds"] or 0):
            continue
        store.execute(
            "UPDATE play_sessions SET played_seconds=?, ended_at=COALESCE(?, ended_at), "
            "max_position_ticks=?, completion=100 WHERE id=?",
            (
                round(total, 3),
                iso(last_stop) if last_stop else None,
                int(row["run_ticks"]),
                session["id"],
            ),
        )
        fixed += 1
    return {"checked": checked, "fixed": fixed}


def save_item_people(store: Store, item_id: str, people: list | None, limit: int = 5) -> None:
    """Сохранить первых N актёров элемента (в порядке Jellyfin — самых знаменитых)."""
    if not item_id:
        return
    store.execute("DELETE FROM item_people WHERE item_id=? AND type='Actor'", (item_id,))
    actors: list[dict] = []
    seen: set[str] = set()
    for person in people or []:
        if not isinstance(person, dict):
            continue
        person_id = str(person.get("Id") or "")
        kind = str(person.get("Type") or "")
        if not person_id or kind != "Actor" or person_id in seen:
            continue
        seen.add(person_id)
        actors.append(person)
        if len(actors) >= limit:
            break
    for person in actors:
        person_id = str(person.get("Id") or "")
        name = str(person.get("Name") or "")
        tag = str(person.get("PrimaryImageTag") or "") or None
        store.execute(
            "INSERT INTO people(id,name,image_tag) VALUES(?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name, "
            "image_tag=COALESCE(excluded.image_tag, people.image_tag)",
            (person_id, name, tag),
        )
        store.execute(
            "INSERT INTO item_people(item_id,person_id,name,type,role) VALUES(?,?,?,?,?) "
            "ON CONFLICT(item_id,person_id,type) DO UPDATE SET "
            "name=excluded.name, role=excluded.role",
            (
                item_id,
                person_id,
                name,
                "Actor",
                str(person.get("Role") or "") or None,
            ),
        )


def trim_item_people(store: Store, limit: int = 5) -> dict:
    """Удалить лишних актёров, сохранённых до ограничения в 5 на элемент."""
    removed = 0
    groups = store.query(
        "SELECT item_id FROM item_people WHERE type='Actor' "
        "GROUP BY item_id HAVING COUNT(*)>?",
        (limit,),
    )
    for group in groups:
        rows = store.query(
            "SELECT rowid FROM item_people WHERE item_id=? AND type='Actor' ORDER BY rowid",
            (group["item_id"],),
        )
        for row in rows[limit:]:
            store.execute("DELETE FROM item_people WHERE rowid=?", (row["rowid"],))
            removed += 1
    return {"items": len(groups), "removed": removed}


def discover_items(store: Store, client: JellyfinClient, limit: int = 500) -> dict:
    """Добавить в items всё, что Jellyfin считает просмотренным хотя бы одним пользователем.

    Нужно после сброса базы: mark_missing_items умеет обновлять только уже известные id.
    """
    seen: set[str] = set()
    added = 0
    for user in client.users():
        user_id = str(user.get("Id") or "")
        if not user_id:
            continue
        for item in client.played_items(user_id, limit):
            item_id = str(item.get("Id") or "")
            if not item_id or item_id in seen:
                continue
            seen.add(item_id)
            exists = store.one("SELECT 1 FROM items WHERE id=?", (item_id,))
            store.execute(
                "INSERT INTO items(id,name,type,series_name,season_number,episode_number,run_ticks,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
                "name=excluded.name, type=excluded.type, "
                "series_name=COALESCE(excluded.series_name, series_name), "
                "season_number=COALESCE(excluded.season_number, season_number), "
                "episode_number=COALESCE(excluded.episode_number, episode_number), "
                "run_ticks=COALESCE(excluded.run_ticks, run_ticks)",
                (
                    item_id,
                    str(item.get("Name") or "Unknown"),
                    str(item.get("Type") or ""),
                    str(item.get("SeriesName") or "") or None,
                    item.get("ParentIndexNumber"),
                    item.get("IndexNumber"),
                    item.get("RunTimeTicks"),
                    now_iso(),
                ),
            )
            save_item_people(store, item_id, item.get("People"))
            if not exists:
                added += 1
    return {"seen": len(seen), "added": added}


def mark_missing_items(store: Store, client: JellyfinClient) -> dict:
    """Отметить элементы, которых больше нет в медиатеке Jellyfin,
    и сохранить библиотеку, хронометраж и статус просмотра по пользователям."""
    ids = [row["id"] for row in store.query("SELECT id FROM items")]
    users = [u for u in client.users() if u.get("Id")]
    roots = library_roots(client)
    missing = 0
    for offset in range(0, len(ids), 50):
        chunk = ids[offset:offset + 50]
        if not chunk:
            continue
        try:
            found = client.get(
                "/Items",
                {
                    "Ids": ",".join(chunk),
                    "Limit": len(chunk),
                    "Fields": "RunTimeTicks,Path,Overview,ProviderIds,ProductionYear,Genres,People",
                    "EnableTotalRecordCount": "false",
                },
            )
        except Exception:
            continue
        present = {
            str(item.get("Id")): item
            for item in (found or {}).get("Items", [])
        }
        for item_id in chunk:
            item = present.get(item_id)
            absent = item is None
            run_ticks = item.get("RunTimeTicks") if item else None
            library = library_for(str(item.get("Path") or ""), roots) if item else None
            series_id = str(item.get("SeriesId") or "") or None if item else None
            series_name = str(item.get("SeriesName") or "") or None if item else None
            provider_ids = (item.get("ProviderIds") or {}) if item else {}
            genres = json.dumps(item.get("Genres") or [], ensure_ascii=False) if item and item.get("Genres") else None
            store.execute(
                "UPDATE items SET missing=?, run_ticks=COALESCE(?, run_ticks), "
                "library=COALESCE(?, library), series_id=COALESCE(?, series_id), "
                "series_name=COALESCE(?, series_name), overview=COALESCE(?, overview), "
                "imdb_id=COALESCE(?, imdb_id), tmdb_id=COALESCE(?, tmdb_id), "
                "tvdb_id=COALESCE(?, tvdb_id), production_year=COALESCE(?, production_year), "
                "genres=COALESCE(?, genres) "
                "WHERE id=?",
                (
                    1 if absent else 0,
                    run_ticks,
                    library,
                    series_id,
                    series_name,
                    str(item.get("Overview") or "") or None if item else None,
                    str(provider_ids.get("Imdb") or "") or None,
                    str(provider_ids.get("Tmdb") or "") or None,
                    str(provider_ids.get("Tvdb") or "") or None,
                    item.get("ProductionYear") if item else None,
                    genres,
                    item_id,
                ),
            )
            if item and not absent:
                save_item_people(store, item_id, item.get("People"))
            if absent:
                missing += 1

    # Флаг «просмотрено» Jellyfin хранит отдельно для каждого пользователя.
    now = now_iso()
    series_ids = sorted(
        {
            row["series_id"]
            for row in store.query("SELECT DISTINCT series_id FROM items WHERE series_id IS NOT NULL")
        }
    )
    for user in users:
        user_id = str(user["Id"])
        for offset in range(0, len(ids), 50):
            chunk = ids[offset:offset + 50]
            if not chunk:
                continue
            try:
                found = client.get(
                    "/Items",
                    {
                        "Ids": ",".join(chunk),
                        "userId": user_id,
                        "Limit": len(chunk),
                        "Fields": "RunTimeTicks",
                        "EnableTotalRecordCount": "false",
                    },
                )
            except Exception:
                continue
            for item in (found or {}).get("Items", []):
                item_id = str(item.get("Id"))
                user_data = item.get("UserData") or {}
                last_played = None
                if user_data.get("LastPlayedDate"):
                    try:
                        last_played = iso(_parse_jellyfin(str(user_data["LastPlayedDate"])))
                    except ValueError:
                        last_played = None
                store.execute(
                    "INSERT INTO user_item_status(user_id, item_id, played, play_count, last_played_at, updated_at) "
                    "VALUES(?, ?, ?, ?, ?, ?) ON CONFLICT(user_id, item_id) DO UPDATE SET "
                    "played=excluded.played, play_count=excluded.play_count, "
                    "last_played_at=COALESCE(excluded.last_played_at, last_played_at), "
                    "updated_at=excluded.updated_at",
                    (
                        user_id,
                        item_id,
                        1 if user_data.get("Played") else 0,
                        int(user_data.get("PlayCount") or 0),
                        last_played,
                        now,
                    ),
                )
        # У сериала свой статус: сколько серий ещё не просмотрено.
        for offset in range(0, len(series_ids), 50):
            chunk = series_ids[offset:offset + 50]
            if not chunk:
                continue
            try:
                found = client.get(
                    "/Items",
                    {
                        "Ids": ",".join(chunk),
                        "userId": user_id,
                        "Limit": len(chunk),
                        "EnableTotalRecordCount": "false",
                    },
                )
            except Exception:
                continue
            for item in (found or {}).get("Items", []):
                series_id = str(item.get("Id"))
                user_data = item.get("UserData") or {}
                last_played = None
                if user_data.get("LastPlayedDate"):
                    try:
                        last_played = iso(_parse_jellyfin(str(user_data["LastPlayedDate"])))
                    except ValueError:
                        last_played = None
                store.execute(
                    "INSERT INTO series_user_status(user_id, series_id, played, unplayed_count, last_played_at, updated_at) "
                    "VALUES(?, ?, ?, ?, ?, ?) ON CONFLICT(user_id, series_id) DO UPDATE SET "
                    "played=excluded.played, unplayed_count=excluded.unplayed_count, "
                    "last_played_at=COALESCE(excluded.last_played_at, last_played_at), "
                    "updated_at=excluded.updated_at",
                    (
                        user_id,
                        series_id,
                        1 if user_data.get("Played") else 0,
                        int(user_data.get("UnplayedItemCount") or 0),
                        last_played,
                        now,
                    ),
                )
    store.set_meta("last_library_check", now_iso())
    return {"checked": len(ids), "missing": missing}


def _jellyfin_paged(
    client: JellyfinClient, path: str, params: dict, limit: int = 500
) -> list[dict]:
    result: list[dict] = []
    start = 0
    while True:
        query = dict(params)
        query["StartIndex"] = str(start)
        query["Limit"] = str(limit)
        data = client.get(path, query)
        batch = (data or {}).get("Items", []) if isinstance(data, dict) else []
        if not batch:
            break
        result.extend(batch)
        if len(batch) < limit:
            break
        start += len(batch)
    return result


def _jellyfin_date(value: object) -> str | None:
    if not value:
        return None
    try:
        return iso(_parse_jellyfin(str(value)))
    except (TypeError, ValueError):
        return None


def sync_catalog(store: Store, client: JellyfinClient, limit: int = 500) -> dict:
    """Полная синхронизация медиатеки Jellyfin в отдельные catalog-таблицы.

    Статистика (`items`, `user_item_status`) не затрагивается. Сначала
    загружаем все данные из Jellyfin, затем пишем в БД.
    """
    now = now_iso()
    # Запрос с People по всем эпизодам у Jellyfin занимает ~20 секунд,
    # поэтому тянем персоны отдельно и только для фильмов и сериалов.
    old_timeout = getattr(client, "timeout", None)
    if old_timeout is not None:
        client.timeout = max(old_timeout, 60)
    try:
        users = client.users()
        roots = library_roots(client)
        fields = (
            "Path,Overview,ProviderIds,ProductionYear,Genres,DateCreated,"
            "RunTimeTicks,SeriesId,SeriesName,ParentIndexNumber,IndexNumber"
        )
        items = _jellyfin_paged(
            client,
            "/Items",
            {
                "Recursive": "true",
                "IncludeItemTypes": "Movie,Series,Episode",
                "Fields": fields,
                "EnableTotalRecordCount": "false",
            },
            limit,
        )
        people_items = _jellyfin_paged(
            client,
            "/Items",
            {
                "Recursive": "true",
                "IncludeItemTypes": "Movie,Series",
                "Fields": "People",
                "EnableTotalRecordCount": "false",
            },
            limit,
        )
        media_items = _jellyfin_paged(
            client,
            "/Items",
            {
                "Recursive": "true",
                "IncludeItemTypes": "Movie,Series,Episode",
                "Fields": "Path,MediaSources",
                "EnableTotalRecordCount": "false",
            },
            limit,
        )
        user_items: dict[str, list[dict]] = {}
        for user in users:
            user_id = str(user.get("Id") or "")
            if not user_id:
                continue
            user_items[user_id] = _jellyfin_paged(
                client,
                f"/Users/{user_id}/Items",
                {
                    "Recursive": "true",
                    "IncludeItemTypes": "Movie,Series,Episode",
                    "Fields": "UserDataLastPlayedDate",
                    "EnableTotalRecordCount": "false",
                },
                limit,
            )
        # Язык интерфейса Jellyfin кэшируем для «Авто»-локализации.
        # Ошибка запроса не должна ломать синхронизацию каталога.
        try:
            i18n.fetch_jellyfin_language(store, client)
        except Exception:
            pass
    finally:
        if old_timeout is not None:
            client.timeout = old_timeout

    people_by_item: dict[str, list[dict]] = {}
    for item in people_items:
        item_id = str(item.get("Id") or "")
        if item_id:
            people_by_item[item_id] = item.get("People") or []

    media_by_item: dict[str, dict] = {}
    for item in media_items:
        item_id = str(item.get("Id") or "")
        if not item_id:
            continue
        sources = item.get("MediaSources") or []
        first = sources[0] if sources else {}
        size_bytes = sum(int(source.get("Size") or 0) for source in sources)
        media_by_item[item_id] = {
            "size_bytes": size_bytes,
            "media_path": str(item.get("Path") or first.get("Path") or "") or None,
            "container": str(first.get("Container") or "") or None,
            "bitrate": int(first.get("Bitrate") or 0) or None,
            "media_sources_count": len(sources),
        }

    for user in users:
        user_id = str(user.get("Id") or "")
        if not user_id:
            continue
        store.execute(
            "INSERT INTO users(id,name,updated_at) VALUES(?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name",
            (user_id, str(user.get("Name") or "Unknown"), now),
        )

    present: dict[str, dict] = {}
    for item in items:
        item_id = str(item.get("Id") or "")
        if item_id:
            present[item_id] = item

    existing = {row["id"] for row in store.query("SELECT id FROM catalog_items")}
    counts = {"Movie": 0, "Series": 0, "Episode": 0}
    for item_id, item in present.items():
        item_type = str(item.get("Type") or "")
        if item_type in counts:
            counts[item_type] += 1
        provider_ids = item.get("ProviderIds") or {}
        genres = item.get("Genres") or []
        media = media_by_item.get(item_id) or {}
        store.execute(
            "INSERT INTO catalog_items(id,name,type,series_id,series_name,season_number,"
            "episode_number,run_ticks,library,overview,production_year,genres,imdb_id,"
            "tmdb_id,tvdb_id,date_created,missing,updated_at,size_bytes,media_path,"
            "container,bitrate,media_sources_count) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name, type=excluded.type, "
            "series_id=excluded.series_id, series_name=excluded.series_name, "
            "season_number=excluded.season_number, episode_number=excluded.episode_number, "
            "run_ticks=excluded.run_ticks, library=excluded.library, overview=excluded.overview, "
            "production_year=excluded.production_year, genres=excluded.genres, "
            "imdb_id=excluded.imdb_id, tmdb_id=excluded.tmdb_id, tvdb_id=excluded.tvdb_id, "
            "date_created=excluded.date_created, missing=0, updated_at=excluded.updated_at, "
            "size_bytes=excluded.size_bytes, media_path=excluded.media_path, "
            "container=excluded.container, bitrate=excluded.bitrate, "
            "media_sources_count=excluded.media_sources_count",
            (
                item_id,
                str(item.get("Name") or "Unknown"),
                item_type,
                str(item.get("SeriesId") or "") or None,
                str(item.get("SeriesName") or "") or None,
                item.get("ParentIndexNumber"),
                item.get("IndexNumber"),
                item.get("RunTimeTicks"),
                library_for(str(item.get("Path") or ""), roots),
                str(item.get("Overview") or "") or None,
                item.get("ProductionYear"),
                json.dumps(genres, ensure_ascii=False) if genres else None,
                str(provider_ids.get("Imdb") or "") or None,
                str(provider_ids.get("Tmdb") or "") or None,
                str(provider_ids.get("Tvdb") or "") or None,
                _jellyfin_date(item.get("DateCreated")),
                now,
                int(media.get("size_bytes") or 0),
                media.get("media_path"),
                media.get("container"),
                media.get("bitrate"),
                int(media.get("media_sources_count") or 0),
            ),
        )
        store.execute("DELETE FROM catalog_people WHERE item_id=?", (item_id,))
        # Сохраняем весь актёрский состав, а не только первых по списку Jellyfin:
        # иначе актёры из дальше топ-10 не находят свои тайтлы в дублях.
        actors = [
            p for p in (people_by_item.get(item_id) or [])
            if str(p.get("Type") or "Actor") == "Actor" and p.get("Id")
        ]
        for position, person in enumerate(actors):
            person_id = str(person.get("Id") or "")
            store.execute(
                "INSERT OR IGNORE INTO catalog_people(item_id,person_id,name,role,position) "
                "VALUES(?,?,?,?,?)",
                (
                    item_id,
                    person_id,
                    str(person.get("Name") or "Unknown"),
                    str(person.get("Role") or "") or None,
                    position,
                ),
            )

    missing_ids = existing - set(present)
    for item_id in missing_ids:
        store.execute(
            "UPDATE catalog_items SET missing=1, updated_at=? WHERE id=?",
            (now, item_id),
        )

    status_count = 0
    for user_id, rows in user_items.items():
        for item in rows:
            item_id = str(item.get("Id") or "")
            if not item_id or item_id not in present:
                continue
            data = item.get("UserData") or {}
            store.execute(
                "INSERT INTO catalog_user_status(user_id,item_id,played,play_count,"
                "last_played_at,updated_at) VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(user_id,item_id) DO UPDATE SET played=excluded.played, "
                "play_count=excluded.play_count, last_played_at=excluded.last_played_at, "
                "updated_at=excluded.updated_at",
                (
                    user_id,
                    item_id,
                    1 if data.get("Played") else 0,
                    int(data.get("PlayCount") or 0),
                    _jellyfin_date(data.get("LastPlayedDate")),
                    now,
                ),
            )
            status_count += 1

    store.set_meta("catalog_last_sync", now)
    return {
        "items": len(present),
        "movies": counts["Movie"],
        "series": counts["Series"],
        "episodes": counts["Episode"],
        "missing": len(missing_ids),
        "users": len(user_items),
        "statuses": status_count,
    }


def sync_jellyfin(config: Config, store: Store, client: JellyfinClient, limit: int = 500) -> dict:
    users = client.users()
    seen = 0
    added = 0
    for user in users:
        user_id = str(user.get("Id") or "")
        if not user_id:
            continue
        store.execute(
            "INSERT INTO users(id,name,updated_at) VALUES(?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name",
            (user_id, str(user.get("Name") or "Unknown"), now_iso()),
        )
        for item in client.played_items(user_id, limit):
            seen += 1
            item_id = str(item.get("Id") or "")
            last = (item.get("UserData") or {}).get("LastPlayedDate")
            if not item_id or not last:
                continue
            try:
                moment = _parse_jellyfin(str(last))
            except ValueError:
                continue
            started = iso(moment)
            nearby = (config.stale_after * 3)
            left = iso(moment - timedelta(seconds=nearby))
            right = iso(moment + timedelta(seconds=nearby))
            if store.one(
                "SELECT 1 FROM play_sessions WHERE user_id=? AND item_id=? "
                "AND started_at BETWEEN ? AND ? LIMIT 1",
                (user_id, item_id, left, right),
            ):
                continue
            seconds = int(item.get("RunTimeTicks") or 0) / 10_000_000.0
            if seconds <= 0 or seconds > 24 * 3600:
                seconds = 0.0
            _upsert_item(
                store,
                item_id,
                str(item.get("Name") or "Unknown"),
                str(item.get("Type") or ""),
            )
            store.execute(
                "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,ended_at,"
                "last_seen_at,played_seconds,completion,source) "
                "VALUES(?,?,?,?,?,?,?,100,'jellyfin')",
                (
                    f"jf:{user_id}:{item_id}:{started}",
                    user_id,
                    item_id,
                    started,
                    iso(moment + timedelta(seconds=seconds)),
                    started,
                    round(seconds, 3),
                ),
            )
            added += 1
    store.set_meta("last_jellyfin_sync", now_iso())
    return {"source": "jellyfin", "users": len(users), "items_seen": seen, "added": added}
