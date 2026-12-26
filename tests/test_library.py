"""Тесты медиатеки: синхронизация каталога и API."""

import os
import tempfile
import unittest
from datetime import timedelta
from unittest import mock

from jellywatchers.api import Handler, public_jellyfin_url
from jellywatchers.config import Config
from jellywatchers.db import Store, iso, utc_now
from jellywatchers.history import sync_catalog


class FakeClient:
    def __init__(self, items, users, roots=None, statuses=None, configuration=None,
                 configuration_error=None):
        self.items = items
        self._users = users
        self.roots = roots or []
        self.statuses = statuses or {}
        self.configuration = configuration
        self.configuration_error = configuration_error

    def users(self):
        return self._users

    def get(self, path, params=None):
        params = params or {}
        if path == "/System/Configuration":
            if self.configuration_error:
                raise self.configuration_error
            return self.configuration if self.configuration is not None else {}
        if path == "/Library/VirtualFolders":
            return [{"Name": name, "Locations": locations} for name, locations in self.roots]
        if path == "/Items":
            return self._page(self.items, params)
        if path.startswith("/Users/") and path.endswith("/Items"):
            uid = path.split("/")[2]
            rows = []
            for item in self.items:
                data = dict(item)
                data["UserData"] = self.statuses.get(uid, {}).get(item["Id"], {})
                rows.append(data)
            return self._page(rows, params)
        return {}

    @staticmethod
    def _page(rows, params):
        start = int(params.get("StartIndex") or 0)
        limit = int(params.get("Limit") or len(rows) or 1)
        return {"Items": rows[start:start + limit], "TotalRecordCount": len(rows)}


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(tempfile.mktemp(suffix=".db"))
        self.handler = Handler.__new__(Handler)
        self.handler.store = self.store
        self.now = utc_now()
        self.old = iso(self.now - timedelta(days=120))
        self.recent = iso(self.now - timedelta(days=3))
        self.created_recent = iso(self.now - timedelta(days=2))
        self.created_old = iso(self.now - timedelta(days=200))
        self.users = [
            {"Id": "u1", "Name": "Алексей"},
            {"Id": "u2", "Name": "Катя"},
        ]
        self.items = [
            {
                "Id": "m_new", "Name": "Новый фильм", "Type": "Movie",
                "Path": "/films/new.mkv", "Overview": "Описание",
                "ProductionYear": 2024, "Genres": ["Драма"], "RunTimeTicks": 72000000000,
                "DateCreated": self.created_recent, "People": [
                    {"Id": "p1", "Name": "Актёр", "Type": "Actor", "Role": "Главный"},
                ],
                "ProviderIds": {"Imdb": "tt1"},
                "MediaSources": [
                    {"Size": 1073741824, "Container": "mkv", "Bitrate": 5000000},
                ],
            },
            {
                "Id": "m_old", "Name": "Старый фильм", "Type": "Movie",
                "Path": "/films/old.mkv", "ProductionYear": 2001,
                "Genres": ["Комедия"], "RunTimeTicks": 54000000000,
                "DateCreated": self.created_old,
                "MediaSources": [{"Size": 2147483648}],
            },
            {
                "Id": "s1", "Name": "Сериал", "Type": "Series",
                "Path": "/serials/s1", "ProductionYear": 2020, "Genres": ["Драма"],
                "DateCreated": self.created_old,
            },
            {
                "Id": "e1", "Name": "Серия 1", "Type": "Episode",
                "SeriesId": "s1", "SeriesName": "Сериал", "ParentIndexNumber": 1,
                "IndexNumber": 1, "Path": "/serials/s1/e1.mkv",
                "RunTimeTicks": 30000000000,
                "MediaSources": [{"Size": 536870912}],
            },
            {
                "Id": "e2", "Name": "Серия 2", "Type": "Episode",
                "SeriesId": "s1", "SeriesName": "Сериал", "ParentIndexNumber": 1,
                "IndexNumber": 2, "Path": "/serials/s1/e2.mkv",
                "RunTimeTicks": 30000000000,
                "MediaSources": [{"Size": 536870912}],
            },
        ]
        self.roots = [("Фильмы", ["/films"]), ("Сериалы", ["/serials"])]
        self.statuses = {
            "u1": {
                "m_new": {"Played": False, "PlayCount": 1, "LastPlayedDate": self.recent},
                "m_old": {"Played": True, "PlayCount": 1, "LastPlayedDate": self.old},
                "e1": {"Played": True, "PlayCount": 1, "LastPlayedDate": self.recent},
                "e2": {"Played": False, "PlayCount": 0},
            },
            "u2": {
                "m_new": {"Played": False, "PlayCount": 0},
                "e1": {"Played": False, "PlayCount": 1, "LastPlayedDate": self.recent},
            },
        }
        self.client = FakeClient(self.items, self.users, self.roots, self.statuses)

    def tearDown(self):
        self.store.close()

    def sync(self, items=None):
        client = FakeClient(items if items is not None else self.items, self.users,
                            self.roots, self.statuses)
        return sync_catalog(self.store, client, limit=2)

    def test_sync_catalog_paginates_and_marks_missing(self):
        result = self.sync()
        self.assertEqual(result["movies"], 2)
        self.assertEqual(result["series"], 1)
        self.assertEqual(result["episodes"], 2)
        self.assertEqual(result["users"], 2)
        self.assertEqual(result["statuses"], 10)
        movie = self.store.one("SELECT * FROM catalog_items WHERE id='m_new'")
        self.assertEqual(movie["library"], "Фильмы")
        self.assertEqual(movie["imdb_id"], "tt1")
        self.assertEqual(movie["date_created"], self.created_recent)
        self.assertEqual(movie["size_bytes"], 1073741824)
        self.assertEqual(movie["media_path"], "/films/new.mkv")
        self.assertEqual(movie["container"], "mkv")
        self.assertEqual(movie["bitrate"], 5000000)
        self.assertEqual(movie["media_sources_count"], 1)
        episode = self.store.one("SELECT * FROM catalog_items WHERE id='e1'")
        self.assertEqual(episode["size_bytes"], 536870912)
        people = self.store.query("SELECT * FROM catalog_people WHERE item_id='m_new'")
        self.assertEqual(len(people), 1)
        self.assertEqual(people[0]["name"], "Актёр")
        status = self.store.one(
            "SELECT * FROM catalog_user_status WHERE user_id='u1' AND item_id='m_old'"
        )
        self.assertEqual(status["played"], 1)
        self.assertEqual(self.store.get_meta("catalog_last_sync") is not None, True)

        # При следующей синхронизации старый фильм исчез из Jellyfin.
        result2 = self.sync([x for x in self.items if x["Id"] != "m_old"])
        self.assertEqual(result2["missing"], 1)
        old = self.store.one("SELECT * FROM catalog_items WHERE id='m_old'")
        self.assertEqual(old["missing"], 1)

    def test_sync_catalog_keeps_all_actors_for_duplicate_titles(self):
        items = [dict(item) for item in self.items]
        for item in items:
            if item["Id"] == "m_new":
                item["People"] = [
                    {
                        "Id": f"p{i:02d}",
                        "Name": f"Актёр {i:02d}",
                        "Type": "Actor",
                        "Role": f"Роль {i:02d}",
                    }
                    for i in range(1, 15)
                ]
        self.sync(items)
        people = self.store.query(
            "SELECT person_id, name FROM catalog_people "
            "WHERE item_id='m_new' ORDER BY position"
        )
        self.assertEqual(len(people), 14)
        self.assertEqual(people[0]["person_id"], "p01")
        self.assertEqual(people[-1]["person_id"], "p14")
        self.assertEqual(people[-1]["name"], "Актёр 14")

    def test_sync_catalog_caches_jellyfin_language(self):
        client = FakeClient(
            self.items, self.users, self.roots, self.statuses,
            configuration={"UICulture": "ru-RU"},
        )
        sync_catalog(self.store, client, limit=2)
        self.assertEqual(self.store.get_meta("jellyfin_ui_language_raw"), "ru-RU")
        self.assertEqual(self.store.get_meta("jellyfin_ui_language"), "ru")
        self.assertTrue(self.store.get_meta("jellyfin_ui_language_synced_at"))

        # Ошибка /System/Configuration не ломает синхронизацию и не стирает кэш.
        broken = FakeClient(
            self.items, self.users, self.roots, self.statuses,
            configuration_error=RuntimeError("timeout"),
        )
        sync_catalog(self.store, broken, limit=2)
        self.assertEqual(self.store.get_meta("jellyfin_ui_language_raw"), "ru-RU")
        self.assertEqual(self.store.get_meta("jellyfin_ui_language"), "ru")

    def test_library_list_filters_summary_and_detail(self):
        self.sync()
        data = self.handler._library_list({})
        self.assertEqual(data["summary"]["total"], 3)
        self.assertEqual(data["summary"]["movies"], 2)
        self.assertEqual(data["summary"]["series"], 1)
        self.assertEqual(data["summary"]["watched"], 3)
        self.assertEqual(data["summary"]["unwatched"], 0)
        self.assertEqual(data["summary"]["recent"], 1)
        self.assertEqual(data["filters"]["libraries"], ["Сериалы", "Фильмы"])
        self.assertIn("Драма", data["filters"]["genres"])

        unwatched = self.handler._library_list({"status": ["unwatched"]})
        self.assertEqual(unwatched["total"], 0)
        stale = self.handler._library_list({"status": ["stale"]})
        self.assertEqual(stale["items"][0]["id"], "m_old")
        recent = self.handler._library_list({"status": ["recent"]})
        self.assertEqual(recent["items"][0]["id"], "m_new")
        searched = self.handler._library_list({"q": ["сериал"]})
        self.assertEqual(searched["total"], 1)
        one = self.handler._library_list({"status": ["one_watcher"]})
        self.assertEqual({x["id"] for x in one["items"]}, {"m_new", "m_old"})

        # Глазами Кати: m_old не просмотрен, m_new начат, сериал начат.
        for_user = self.handler._library_list({"user_id": ["u2"]})
        self.assertEqual(for_user["summary"]["watched"], 1)
        self.assertEqual(for_user["summary"]["unwatched"], 2)

        detail = self.handler._library_item({"item_id": ["s1"]})
        self.assertEqual(detail["item"]["name"], "Сериал")
        self.assertEqual(detail["total_episodes"], 2)
        self.assertEqual(detail["item"]["size_bytes"], 1073741824)
        self.assertEqual(len(detail["episodes"]), 2)
        self.assertEqual(len(detail["watchers"]), 2)
        e1 = next(x for x in detail["episodes"] if x["id"] == "e1")
        self.assertEqual({w["user_name"] for w in e1["watched_by"]}, {"Алексей", "Катя"})

        movie_detail = self.handler._library_item({"item_id": ["m_new"]})
        self.assertEqual(movie_detail["item"]["size_bytes"], 1073741824)
        self.assertEqual(movie_detail["cast"][0]["name"], "Актёр")
        self.assertEqual(movie_detail["watchers"][0]["user_name"], "Алексей")
        self.assertEqual(self.handler._library_item({"item_id": ["nope"]})["error"], "Элемент не найден")

    def test_series_size_sums_episodes_and_ignores_missing(self):
        self.sync()
        detail = self.handler._library_item({"item_id": ["s1"]})
        self.assertEqual(detail["item"]["size_bytes"], 2 * 536870912)

        # Один эпизод исчез из Jellyfin — его размер больше не учитывается.
        self.sync([x for x in self.items if x["Id"] != "e2"])
        detail = self.handler._library_item({"item_id": ["s1"]})
        self.assertEqual(detail["item"]["size_bytes"], 536870912)

        # Пропавший фильм не показывает старый размер файла.
        self.sync([x for x in self.items if x["Id"] != "m_old"])
        movie = self.handler._library_item({"item_id": ["m_old"]})
        self.assertEqual(movie["item"]["size_bytes"], 0)

    def test_stats_item_detail_includes_catalog_size(self):
        self.sync()
        now_text = iso(utc_now())
        self.store.execute(
            "INSERT INTO items(id,name,type,library,missing,updated_at) "
            "VALUES(?,?,?,?,0,?)",
            ("m_new", "Новый фильм", "Movie", "Фильмы", now_text),
        )
        for ep_id in ("e1", "e2"):
            self.store.execute(
                "INSERT INTO items(id,name,type,series_name,series_id,updated_at) "
                "VALUES(?,?,?,?,?,?)",
                (ep_id, "Серия", "Episode", "Сериал", "s1", now_text),
            )

        movie = self.handler._item_detail({"item_id": ["m_new"]})
        self.assertEqual(movie["item"]["size_bytes"], 1073741824)
        series = self.handler._item_detail({"series_name": ["Сериал"]})
        self.assertEqual(series["item"]["size_bytes"], 1073741824)
        series_by_id = self.handler._item_detail({"item_id": ["s1"]})
        self.assertEqual(series_by_id["item"]["size_bytes"], 1073741824)

        # Без каталога размер нулевой, карточка истории продолжает работать.
        self.store.execute(
            "INSERT INTO items(id,name,type,library,missing,updated_at) "
            "VALUES(?,?,?,?,0,?)",
            ("old_only", "Только история", "Movie", "Фильмы", now_text),
        )
        old = self.handler._item_detail({"item_id": ["old_only"]})
        self.assertEqual(old["item"]["size_bytes"], 0)

    def test_empty_series_with_vacuous_played_flag_has_no_watchers(self):
        items = self.items + [{
            "Id": "s_empty", "Name": "Пустой сериал", "Type": "Series",
            "Path": "/serials/s_empty", "ProductionYear": 2026,
            "Genres": ["Драма"], "DateCreated": self.created_recent,
        }]
        statuses = {uid: dict(rows) for uid, rows in self.statuses.items()}
        for uid in statuses:
            statuses[uid]["s_empty"] = {
                "Played": True, "PlayCount": 0, "LastPlayedDate": None,
            }
        client = FakeClient(items, self.users, self.roots, statuses)
        sync_catalog(self.store, client, limit=2)
        data = self.handler._library_list({"q": ["пустой"]})
        self.assertEqual(data["total"], 1)
        row = data["items"][0]
        self.assertEqual(row["watchers"], 0)
        self.assertFalse(row["user_watched"])
        detail = self.handler._library_item({"item_id": ["s_empty"]})
        self.assertEqual(detail["total_episodes"], 0)
        self.assertEqual(detail["watchers"], [])

    def _config(self, public_url=None):
        return Config(
            jellyfin_url="http://127.0.0.1:8096",
            jellyfin_api_key="k",
            listen="",
            data_dir="",
            poll_interval=10,
            stale_after=30,
            merge_gap_seconds=60,
            min_play_seconds=5,
            dash_user=None,
            dash_pass=None,
            device_id="",
            jellyfin_public_url=public_url,
        )

    def test_jellyfin_links_use_public_url_or_request_host(self):
        self.sync()
        self.handler.config = self._config()
        self.handler.headers = {"Host": "192.168.0.83:8080"}
        self.assertEqual(
            self.handler._library_list({})["jellyfin_url"],
            "http://192.168.0.83:8096",
        )
        self.assertEqual(
            self.handler._library_item({"item_id": ["m_new"]})["jellyfin_url"],
            "http://192.168.0.83:8096",
        )

        # Явный публичный адрес важнее заголовка Host и нормализуется без слэша.
        self.handler.config = self._config("https://media.example.ru/jellyfin/")
        self.assertEqual(
            self.handler._library_list({})["jellyfin_url"],
            "https://media.example.ru/jellyfin",
        )
        self.assertEqual(
            self.handler._library_item({"item_id": ["m_new"]})["jellyfin_url"],
            "https://media.example.ru/jellyfin",
        )

        # Без Host или с подозрительным Host возвращаем внутренний адрес.
        self.handler.config = self._config()
        self.handler.headers = {"Host": "evil.example/x"}
        self.assertEqual(
            self.handler._library_list({})["jellyfin_url"],
            "http://127.0.0.1:8096",
        )
        self.handler.headers = {}
        self.assertEqual(
            self.handler._library_item({"item_id": ["m_new"]})["jellyfin_url"],
            "http://127.0.0.1:8096",
        )
        self.assertEqual(
            public_jellyfin_url(self._config(), "[2001:db8::1]:8080"),
            "http://[2001:db8::1]:8096",
        )


class PublicUrlConfigTest(unittest.TestCase):
    def test_public_url_is_optional_and_validated(self):
        base = {
            "JELLYFIN_API_KEY": "k",
            "JELLYFIN_URL": "http://127.0.0.1:8096",
        }
        with mock.patch.dict(os.environ, base, clear=True):
            self.assertIsNone(Config.from_env().jellyfin_public_url)
        with mock.patch.dict(
            os.environ,
            {**base, "JELLYFIN_PUBLIC_URL": "http://192.168.0.83:8096/"},
            clear=True,
        ):
            self.assertEqual(
                Config.from_env().jellyfin_public_url,
                "http://192.168.0.83:8096",
            )
        with mock.patch.dict(
            os.environ,
            {**base, "JELLYFIN_PUBLIC_URL": "ftp://192.168.0.83:8096"},
            clear=True,
        ):
            with self.assertRaises(RuntimeError):
                Config.from_env()


if __name__ == "__main__":
    unittest.main()
