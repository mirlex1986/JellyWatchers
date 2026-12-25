"""Тесты «Хранителя медиатеки»: настройки, аудит и API."""

import io
import json
import tempfile
import unittest
from datetime import timedelta

from jellywatchers import keeper
from jellywatchers.api import Handler
from jellywatchers.db import Store, iso, utc_now

GB = 1024 ** 3


class KeeperTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(tempfile.mktemp(suffix=".db"))
        self.handler = Handler.__new__(Handler)
        self.handler.store = self.store
        self.now = utc_now()
        self.old = iso(self.now - timedelta(days=300))
        self.recent = iso(self.now - timedelta(days=10))
        self.created_old = iso(self.now - timedelta(days=400))
        self.created_recent = iso(self.now - timedelta(days=5))
        now_text = iso(self.now)

        for uid, name in (("u1", "Алексей"), ("u2", "Катя")):
            self.store.execute(
                "INSERT INTO users(id,name,updated_at) VALUES(?,?,?)",
                (uid, name, now_text),
            )

        items = [
            # Балласт: никто не смотрел, добавлен 400 дней назад.
            ("m_ballast", "Балласт", "Movie", None, "Фильмы", 3 * GB,
             "/films/ballast.mkv", 0, self.created_old, None, None),
            # Один зритель, давно (300 дней).
            ("m_one", "Один зритель", "Movie", None, "Фильмы", 5 * GB,
             "/films/one.mkv", 0, self.created_old, None, None),
            # Недавний просмотр — не кандидат.
            ("m_recent", "Свежий", "Movie", None, "Фильмы", 1 * GB,
             "/films/recent.mkv", 0, self.created_old, None, None),
            # Никто не смотрел, но добавлен недавно — не балласт.
            ("m_nonew", "Новинка", "Movie", None, "Фильмы", 1 * GB,
             "/films/new.mkv", 0, self.created_recent, None, None),
            # Сериал: один зритель, эпизод давно; размер — сумма эпизодов.
            ("s1", "Сериал", "Series", None, "Сериалы", 0,
             "/serials/s1", 0, self.created_old, None, None),
            # Пустой сериал — пробел.
            ("s_empty", "Пустой сериал", "Series", None, "Сериалы", 0,
             "/serials/empty", 0, self.created_recent, None, None),
            # Отсутствующий элемент — пробел, не кандидат на освобождение.
            ("m_missing", "Пропавший", "Movie", None, "Фильмы", 0,
             "/films/missing.mkv", 1, self.created_old, None, None),
            # 4K-дубли: обе версии смотрят оба пользователя.
            ("m_dune", "Дюна", "Movie", None, "Фильмы", 4 * GB,
             "/films/dune.mkv", 0, self.created_old, "tt1", None),
            ("m_dune_4k", "Дюна 4K", "Movie", None, "4K", 10 * GB,
             "/4k/dune.mkv", 0, self.created_old, "tt1", None),
            # 4K-дубль, где обычная версия — ещё и балласт.
            ("m_matrix", "Матрица", "Movie", None, "Фильмы", 2 * GB,
             "/films/matrix.mkv", 0, self.created_old, "tt2", None),
            ("m_matrix_4k", "Матрица 4K", "Movie", None, "4K", 8 * GB,
             "/4k/matrix.mkv", 0, self.created_old, "tt2", None),
            # Неполный элемент: нет размера и пути.
            ("m_nosize", "Без размера", "Movie", None, "Фильмы", 0,
             None, 0, self.created_recent, None, None),
        ]
        for (iid, name, typ, series_id, library, size, path, missing,
             created, imdb, _tmdb) in items:
            self.store.execute(
                "INSERT INTO catalog_items(id,name,type,series_id,library,"
                "production_year,date_created,missing,updated_at,size_bytes,"
                "media_path,imdb_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (iid, name, typ, series_id, library, 2020, created, missing,
                 now_text, size, path, imdb),
            )

        for iid, name, season, number, size in (
            ("e1", "Серия 1", 1, 1, 1 * GB),
            ("e2", "Серия 2", 1, 2, 1 * GB),
        ):
            self.store.execute(
                "INSERT INTO catalog_items(id,name,type,series_id,series_name,"
                "season_number,episode_number,library,missing,updated_at,"
                "size_bytes,media_path) VALUES(?,?,?,?,?,?,?,?,0,?,?,?)",
                (iid, name, "Episode", "s1", "Сериал", season, number,
                 "Сериалы", now_text, size, f"/serials/s1/{iid}.mkv"),
            )

        statuses = [
            ("u1", "m_one", 1, 1, self.old),
            ("u1", "m_recent", 1, 1, self.recent),
            ("u1", "e1", 1, 1, self.old),
            ("u1", "m_dune", 1, 1, self.recent),
            ("u2", "m_dune", 1, 1, self.recent),
            ("u1", "m_dune_4k", 1, 1, self.recent),
            ("u2", "m_dune_4k", 1, 1, self.recent),
            ("u1", "m_matrix_4k", 1, 1, self.recent),
            ("u2", "m_matrix_4k", 1, 1, self.recent),
        ]
        for uid, iid, played, count, last in statuses:
            self.store.execute(
                "INSERT INTO catalog_user_status(user_id,item_id,played,"
                "play_count,last_played_at,updated_at) VALUES(?,?,?,?,?,?)",
                (uid, iid, played, count, last, now_text),
            )

        # История содержит элемент, которого нет в каталоге.
        self.store.execute(
            "INSERT INTO items(id,name,type,library,missing,updated_at) "
            "VALUES(?,?,?,?,0,?)",
            ("hist1", "Старый сериал", "Series", "Сериалы", now_text),
        )

    def tearDown(self):
        self.store.close()

    def audit(self, settings=None):
        return keeper.audit(self.store, settings=settings, now=self.now)

    def test_settings_defaults_save_and_clamp(self):
        self.assertEqual(keeper.load_settings(self.store), {
            "ballast_days": 180,
            "one_watcher_days": 180,
            "include_4k_duplicates": True,
        })
        saved = keeper.save_settings(self.store, {
            "ballast_days": 365,
            "one_watcher_days": "90",
            "include_4k_duplicates": "нет",
        })
        self.assertEqual(saved, {
            "ballast_days": 365,
            "one_watcher_days": 90,
            "include_4k_duplicates": False,
        })
        self.assertEqual(keeper.load_settings(self.store), saved)
        clamped = keeper.save_settings(self.store, {
            "ballast_days": 0,
            "one_watcher_days": 99999,
            "include_4k_duplicates": True,
        })
        self.assertEqual(clamped["ballast_days"], 1)
        self.assertEqual(clamped["one_watcher_days"], 3650)
        self.assertTrue(clamped["include_4k_duplicates"])
        with self.assertRaises(ValueError):
            keeper.save_settings(self.store, ["not", "a", "dict"])

    def test_audit_categories_sizes_and_savings(self):
        data = self.audit()
        by_cat = {c["id"]: c for c in data["categories"]}
        self.assertEqual([c["id"] for c in data["categories"]],
                         ["ballast", "one_watcher", "duplicates"])
        self.assertEqual(by_cat["ballast"]["count"], 2)
        self.assertEqual(by_cat["ballast"]["size_bytes"], 5 * GB)
        self.assertEqual(by_cat["one_watcher"]["count"], 2)
        self.assertEqual(by_cat["one_watcher"]["size_bytes"], 7 * GB)
        self.assertEqual(by_cat["duplicates"]["count"], 2)
        self.assertEqual(by_cat["duplicates"]["size_bytes"], 6 * GB)

        self.assertEqual(data["total_size_bytes"], 36 * GB)
        # m_matrix учтён и в балласте, и в дублях, но экономия — один раз.
        self.assertEqual(data["potential_savings_bytes"], 16 * GB)
        self.assertEqual(data["settings"], keeper.load_settings(self.store))

        candidates = {c["id"]: c for c in data["candidates"]}
        self.assertEqual(candidates["m_ballast"]["category"], "ballast")
        self.assertEqual(candidates["m_ballast"]["watchers"], 0)
        self.assertIn("400 дн.", candidates["m_ballast"]["reason"])
        self.assertEqual(candidates["m_ballast"]["reason_key"], "ballast")
        self.assertGreaterEqual(candidates["m_ballast"]["reason_params"]["age"], 400)
        self.assertEqual(candidates["m_one"]["category"], "one_watcher")
        self.assertEqual(candidates["m_one"]["watcher_names"], ["Алексей"])
        self.assertIn("300 дн.", candidates["m_one"]["reason"])
        self.assertEqual(candidates["m_one"]["reason_key"], "one_watcher")
        self.assertEqual(candidates["m_one"]["reason_params"]["who"], "Алексей")
        self.assertGreaterEqual(candidates["m_one"]["reason_params"]["idle"], 300)
        self.assertEqual(candidates["s1"]["category"], "one_watcher")
        self.assertEqual(candidates["s1"]["size_bytes"], 2 * GB)
        self.assertEqual(candidates["m_dune"]["category"], "duplicates")
        self.assertIn("Дюна 4K", candidates["m_dune"]["reason"])
        self.assertEqual(candidates["m_dune"]["reason_key"], "duplicates")
        self.assertIn("Дюна 4K", candidates["m_dune"]["reason_params"]["names"])
        self.assertNotIn("m_dune_4k", candidates)
        self.assertNotIn("m_missing", candidates)
        self.assertNotIn("s_empty", candidates)
        self.assertNotIn("m_nosize", candidates)
        self.assertNotIn("hist1", candidates)
        self.assertNotIn("m_recent", candidates)
        self.assertNotIn("m_nonew", candidates)

        # Кандидаты отсортированы по размеру по убыванию.
        sizes = [c["size_bytes"] for c in data["candidates"]]
        self.assertEqual(sizes, sorted(sizes, reverse=True))

    def test_audit_thresholds_and_disable_4k_duplicates(self):
        wide = self.audit({"ballast_days": 500, "one_watcher_days": 400,
                           "include_4k_duplicates": False})
        by_cat = {c["id"]: c for c in wide["categories"]}
        self.assertEqual(by_cat["ballast"]["count"], 0)
        self.assertEqual(by_cat["one_watcher"]["count"], 0)
        self.assertEqual(by_cat["duplicates"]["count"], 0)
        self.assertEqual(wide["potential_savings_bytes"], 0)
        self.assertEqual(wide["candidates"], [])

        narrow = self.audit({"ballast_days": 1, "one_watcher_days": 1,
                             "include_4k_duplicates": True})
        by_cat = {c["id"]: c for c in narrow["categories"]}
        # m_nonew, m_nosize и s_empty добавлены 5 дней назад — становятся балластом.
        self.assertEqual(by_cat["ballast"]["count"], 5)
        self.assertIn("m_nonew", {c["id"] for c in narrow["candidates"]})

    def test_audit_ignores_missing_and_incomplete_items(self):
        data = self.audit()
        ids = {c["id"] for c in data["candidates"]}
        # Отсутствующие, пустые и неполные элементы больше не показываются.
        self.assertNotIn("m_missing", ids)
        self.assertNotIn("s_empty", ids)
        self.assertNotIn("m_nosize", ids)
        self.assertNotIn("hist1", ids)

    def test_keeper_api_filters_and_sorting(self):
        data = self.handler._keeper({})
        self.assertEqual(data["filtered_count"], len(data["candidates"]))
        self.assertEqual(data["filters"]["libraries"], ["Сериалы", "Фильмы"])

        ballast = self.handler._keeper({"category": ["ballast"]})
        self.assertEqual(ballast["filtered_count"], 2)
        self.assertTrue(all(c["category"] == "ballast"
                            for c in ballast["candidates"]))
        # Сводные категории не фильтруются.
        self.assertEqual(len(ballast["categories"]), 3)

        films = self.handler._keeper({"library": ["Фильмы"]})
        self.assertTrue(all(c["library"] == "Фильмы"
                            for c in films["candidates"]))

        searched = self.handler._keeper({"q": ["4K"]})
        self.assertEqual({c["id"] for c in searched["candidates"]},
                         {"m_dune", "m_matrix"})
        big = self.handler._keeper({"min_size": [str(4 * GB)]})
        self.assertTrue(all(c["size_bytes"] >= 4 * GB
                            for c in big["candidates"]))

        by_name = self.handler._keeper({"sort": ["name"]})
        names = [c["name"].casefold() for c in by_name["candidates"]]
        self.assertEqual(names, sorted(names))

        by_watchers = self.handler._keeper({"sort": ["watchers"]})
        counts = [c["watchers"] for c in by_watchers["candidates"]]
        self.assertEqual(counts, sorted(counts))

        bad_size = self.handler._keeper({"min_size": ["abc"]})
        self.assertEqual(bad_size["filtered_count"], len(data["candidates"]))

    def test_keeper_export_csv_and_json(self):
        def export(query):
            h = Handler.__new__(Handler)
            h.store = self.store
            h.wfile = io.BytesIO()
            h.send_response = lambda code: setattr(h, "status", code)
            h.send_header = lambda k, v: h.headers.__setitem__(k, v)
            h.headers = {}
            h.end_headers = lambda: None
            h._keeper_export(query)
            return h

        csv_handler = export({"category": ["ballast"]})
        self.assertEqual(csv_handler.status, 200)
        self.assertEqual(csv_handler.headers["Content-Type"],
                         "text/csv; charset=utf-8")
        self.assertIn("keeper.csv", csv_handler.headers["Content-Disposition"])
        body = csv_handler.wfile.getvalue().decode("utf-8")
        self.assertTrue(body.startswith("\ufeff"))
        self.assertIn("category_label", body.splitlines()[0])
        self.assertIn("Балласт", body)
        self.assertIn("Матрица", body)
        self.assertNotIn("Дюна", body)

        json_handler = export({"format": ["json"], "category": ["ballast"]})
        self.assertEqual(json_handler.status, 200)
        self.assertEqual(json_handler.headers["Content-Type"],
                         "application/json; charset=utf-8")
        self.assertIn("keeper.json", json_handler.headers["Content-Disposition"])
        payload = json.loads(json_handler.wfile.getvalue().decode("utf-8"))
        self.assertEqual(payload["filtered_count"], 2)


if __name__ == "__main__":
    unittest.main()
