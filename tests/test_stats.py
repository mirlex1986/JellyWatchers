"""Регрессионные тесты единого источника просмотров и ключей сессий."""

import json
import os
import tempfile
import time
import unittest
from datetime import timedelta
from unittest import mock

from jellywatchers.api import Handler
from jellywatchers.collector import Collector
from jellywatchers.config import Config
from jellywatchers.db import Store, iso, utc_now
from jellywatchers.history import save_item_people, trim_item_people
from jellywatchers.images import lookup as image_lookup, store as image_store
from jellywatchers import images, people, rules
from jellywatchers.sessions import merge_continuations
from jellywatchers.views import build_views


def make_store() -> Store:
    return Store(tempfile.mktemp(suffix=".db"))


class AllPlaysTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.handler = Handler.__new__(Handler)
        self.handler.store = self.store
        self.now = iso(utc_now())

    def tearDown(self):
        self.store.close()

    def seed(self, *, item_id, name, item_type="Movie", library=None):
        self.store.execute(
            "INSERT OR IGNORE INTO items(id,name,type,library,run_ticks,updated_at) "
            "VALUES(?,?,?,?,?,?)",
            (item_id, name, item_type, library, 1_000_000_000, self.now),
        )

    def seed_episode(self, *, item_id, series_id, series_name, number):
        self.store.execute(
            "INSERT OR IGNORE INTO items(id,name,type,series_id,series_name,"
            "season_number,episode_number,run_ticks,updated_at) "
            "VALUES(?,?,'Episode',?,?,1,?,?,?)",
            (item_id, f"Серия {number}", series_id, series_name, number,
             1_000_000_000, self.now),
        )

    def test_history_filters_have_no_source_group(self):
        self.assertNotIn("sources", self.handler._history_filters())

    def test_wrapped_series_needs_all_episodes(self):
        self.seed(item_id="m1", name="Фильм")
        self.seed_episode(item_id="e1", series_id="s1", series_name="Сериал", number=1)
        self.seed_episode(item_id="e2", series_id="s1", series_name="Сериал", number=2)
        year = utc_now().year
        at = f"{year:04d}-06-01T12:00:00Z"
        for user_id, episodes in (("u1", ("e1", "e2")), ("u2", ("e1",))):
            for item_id in episodes:
                self.store.execute(
                    "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
                    "VALUES(?,?,1,?,?)",
                    (user_id, item_id, at, at),
                )
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u1','m1',1,?,?)",
            (at, at),
        )
        wrapped = self.handler._wrapped({"year": [str(year)]})
        entry = next(x for x in wrapped["series"] if x["item_name"] == "Сериал")
        self.assertEqual(entry["plays"], 2)
        self.assertEqual(entry["viewers"], 1)
        # Фильм + сериал; два эпизода не должны считаться двумя тайтлами.
        self.assertEqual(wrapped["titles"], 2)

    def test_genre_filter_limits_titles_and_includes_matching_series(self):
        self.seed(item_id="m1", name="Фантастический фильм")
        self.seed(item_id="m2", name="Драматический фильм")
        self.seed(item_id="s1", name="Фантастический сериал", item_type="Series")
        self.seed_episode(item_id="e1", series_id="s1", series_name="Фантастический сериал", number=1)
        self.seed_episode(item_id="e2", series_id="s1", series_name="Фантастический сериал", number=2)
        self.store.execute(
            "UPDATE items SET genres=? WHERE id=?",
            (json.dumps(["фантастика"], ensure_ascii=False), "m1"),
        )
        self.store.execute(
            "UPDATE items SET genres=? WHERE id=?",
            (json.dumps(["драма"], ensure_ascii=False), "m2"),
        )
        self.store.execute(
            "UPDATE items SET genres=? WHERE id=?",
            (json.dumps(["фантастика"], ensure_ascii=False), "s1"),
        )
        for item_id in ("m1", "m2", "e1", "e2"):
            self.store.execute(
                "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
                "VALUES('u1',?,1,?,?)",
                (item_id, self.now, self.now),
            )
        self.store.execute(
            "INSERT INTO series_user_status(user_id,series_id,played,unplayed_count,"
            "last_played_at,updated_at) VALUES('u1','s1',1,0,?,?)",
            (self.now, self.now),
        )

        rows = self.handler._items({"genre": ["фантастика"], "limit": ["100"]})

        self.assertEqual({row["item_name"] for row in rows}, {
            "Фантастический фильм", "Фантастический сериал",
        })
        self.assertNotIn("Драматический фильм", {row["item_name"] for row in rows})

    def test_calendar_month_and_day(self):
        self.seed(item_id="m1", name="Фильм")
        self.seed_episode(item_id="e1", series_id="s1", series_name="Сериал", number=1)
        self.store.execute(
            "INSERT OR IGNORE INTO users(id,name,updated_at) VALUES('u1','Алекс',?)",
            (self.now,),
        )
        self.store.execute(
            "INSERT OR IGNORE INTO users(id,name,updated_at) VALUES('u2','Маша',?)",
            (self.now,),
        )
        for user_id, item_id, at in (
            ("u1", "m1", "2026-06-05T12:00:00Z"),
            ("u2", "m1", "2026-06-05T13:00:00Z"),
            ("u1", "e1", "2026-06-06T12:00:00Z"),
        ):
            self.store.execute(
                "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
                "VALUES(?,?,1,?,?)",
                (user_id, item_id, at, at),
            )

        month = self.handler._calendar({"month": ["2026-06"]})
        self.assertEqual(month["month"], "2026-06")
        self.assertEqual(len(month["days"]), 30)
        day5 = next(d for d in month["days"] if d["date"] == "2026-06-05")
        self.assertEqual(day5["plays"], 2)
        self.assertEqual(day5["titles"], 1)
        self.assertEqual({u["name"] for u in day5["users"]}, {"Алекс", "Маша"})
        summary = month["summary"]
        self.assertEqual(summary["total_plays"], 3)
        self.assertEqual(summary["active_days"], 2)
        self.assertEqual(summary["longest_streak"], 2)
        self.assertEqual(summary["best_day"], {"date": "2026-06-05", "plays": 2})

        day = self.handler._calendar_day({"date": ["2026-06-05"]})
        self.assertEqual(len(day), 2)
        self.assertEqual({row["item_name"] for row in day}, {"Фильм"})
        next_day = self.handler._calendar_day({"date": ["2026-06-06"]})
        self.assertEqual(len(next_day), 1)
        self.assertEqual(next_day[0]["series_id"], "s1")
        self.assertEqual(next_day[0]["series_name"], "Сериал")

    def test_status_play_is_added_once_and_marked(self):
        self.seed(item_id="m1", name="Фильм")
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u1','m1',1,? ,?)",
            (self.now, self.now),
        )
        plays = self.handler.all_plays()
        self.assertEqual(len(plays), 1)
        self.assertTrue(plays[0]["status_only"])
        self.assertEqual(plays[0]["completion"], 100.0)
        self.assertEqual(plays[0]["played_seconds"], 0.0)

    def test_summary_and_users_report_time_coverage(self):
        self.seed(item_id="m1", name="Только статус")
        self.seed(item_id="m2", name="С сессией")
        self.store.execute(
            "INSERT INTO users(id,name,updated_at) VALUES('u1','Алекс',?)", (self.now,)
        )
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u1','m1',1,?,?)",
            (self.now, self.now),
        )
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,last_seen_at,"
            "position_ticks,played_seconds) VALUES('k','u1','m2',?,?,0,60)",
            (self.now, self.now),
        )
        summary = self.handler._summary(None)
        self.assertEqual(summary["plays"], 2)
        self.assertEqual(summary["timed_plays"], 1)
        self.assertEqual(summary["untimed_plays"], 1)
        self.assertEqual(summary["time_coverage_pct"], 50.0)
        users = self.handler._users({"days": ["30"]})
        user = next(row for row in users if row["user_id"] == "u1")
        self.assertEqual(user["plays"], 2)
        self.assertEqual(user["timed_plays"], 1)
        self.assertEqual(user["untimed_plays"], 1)

    def test_session_suppresses_duplicate_status(self):
        self.seed(item_id="m1", name="Фильм")
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,last_seen_at,"
            "position_ticks,played_seconds) VALUES('k','u1','m1',?,?,0,60)",
            (self.now, self.now),
        )
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u1','m1',1,? ,?)",
            (self.now, self.now),
        )
        plays = self.handler.all_plays()
        self.assertEqual(len(plays), 1)
        self.assertFalse(plays[0].get("status_only"))
        self.assertEqual(plays[0]["played_seconds"], 60)

    def test_live_reports_paused_session(self):
        self.seed(item_id="m1", name="Фильм")
        self.store.execute(
            "INSERT INTO users(id,name,updated_at) VALUES('u1','Алекс',?)", (self.now,)
        )
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,last_seen_at,"
            "played_seconds,paused) VALUES('k','u1','m1',?,?,0,1)",
            (self.now, self.now),
        )
        self.handler.config = Config(
            jellyfin_url="", jellyfin_api_key="", listen="", data_dir="",
            poll_interval=10, stale_after=30, merge_gap_seconds=60, min_play_seconds=5,
            dash_user=None, dash_pass=None, device_id="",
        )
        live = self.handler._live()
        self.assertEqual(len(live), 1)
        self.assertTrue(live[0]["paused"])

    def test_live_reports_current_position_progress(self):
        self.seed(item_id="m1", name="Фильм")
        self.seed(item_id="m2", name="Без хронометража")
        self.store.execute("UPDATE items SET run_ticks=0 WHERE id='m2'")
        self.store.execute(
            "INSERT INTO users(id,name,updated_at) VALUES('u1','Алекс',?)", (self.now,)
        )
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,last_seen_at,"
            "position_ticks,played_seconds,completion) VALUES"
            "('k1','u1','m1',?,?,250000000,10,10),"
            "('k2','u1','m2',?,?,5000000,10,10)",
            (self.now, self.now, self.now, self.now),
        )
        self.handler.config = Config(
            jellyfin_url="", jellyfin_api_key="", listen="", data_dir="",
            poll_interval=10, stale_after=30, merge_gap_seconds=60, min_play_seconds=5,
            dash_user=None, dash_pass=None, device_id="",
        )
        live = {row["item_id"]: row for row in self.handler._live()}
        self.assertEqual(live["m1"]["position_ticks"], 250_000_000)
        self.assertEqual(live["m1"]["run_ticks"], 1_000_000_000)
        self.assertEqual(live["m1"]["progress_pct"], 25.0)
        self.assertIsNone(live["m2"]["progress_pct"])

    def test_collector_tracks_paused_state(self):
        config = Config(
            jellyfin_url="", jellyfin_api_key="", listen="", data_dir="",
            poll_interval=10, stale_after=30, merge_gap_seconds=60, min_play_seconds=5,
            dash_user=None, dash_pass=None, device_id="",
        )
        collector = Collector(config, self.store, None)
        now = utc_now()
        key = collector._track_session(
            "k", "u1", "m1", 0, 1_000_000_000, True, now, iso(now),
            ("DirectStream", "Chrome", "Desktop", "dev", "127.0.0.1", "direct", "direct", ""),
        )
        row = self.store.one("SELECT paused FROM play_sessions WHERE session_key=?", (key,))
        self.assertEqual(row["paused"], 1)

    def test_played_flag_without_session_is_not_a_library_play(self):
        self.seed(item_id="m1", name="Прости, детка")
        self.store.execute("UPDATE items SET library='Фильмы', missing=1 WHERE id='m1'")
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u1','m1',1,? ,?)",
            (self.now, self.now),
        )
        libraries = self.handler._libraries({"days": "30"})
        self.assertEqual(libraries, [])

    def test_deleted_item_with_session_stays_in_original_library(self):
        self.seed(item_id="m1", name="Уличный боец")
        self.store.execute("UPDATE items SET library='Фильмы', missing=1 WHERE id='m1'")
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,last_seen_at,"
            "position_ticks,played_seconds) VALUES('k','u1','m1',?,?,0,60)",
            (self.now, self.now),
        )
        libraries = self.handler._libraries({"days": "30"})
        self.assertEqual(len(libraries), 1)
        self.assertEqual(libraries[0]["library"], "Фильмы")
        self.assertEqual(libraries[0]["plays"], 1)

    def test_container_types_are_excluded(self):
        self.seed(item_id="s1", name="Сезон 1", item_type="Season")
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u1','s1',1,? ,?)",
            (self.now, self.now),
        )
        self.assertEqual(self.handler.all_plays(), [])

    def test_watched_only_filters_incomplete_session(self):
        self.seed(item_id="m1", name="Фильм")
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,last_seen_at,"
            "position_ticks,played_seconds,completion) VALUES('k','u1','m1',?,?,0,60,10)",
            (self.now, self.now),
        )
        self.assertEqual(self.handler.all_plays(watched_only=True), [])
        self.store.execute(
            "UPDATE play_sessions SET completion=100, played_seconds=1000 WHERE session_key='k'"
        )
        plays = self.handler.all_plays(watched_only=True)
        self.assertEqual(len(plays), 1)
        self.assertEqual(plays[0]["played_seconds"], 1000)


class SessionKeyTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        config = Config(
            jellyfin_url="http://x", jellyfin_api_key="k", listen="127.0.0.1:1",
            data_dir="/tmp", poll_interval=10, stale_after=30, merge_gap_seconds=300,
            min_play_seconds=5,
            dash_user=None, dash_pass=None, device_id="d",
        )
        self.collector = Collector(config, self.store, None)
        self.now = utc_now()

    def tearDown(self):
        self.store.close()

    def track(self, position, *, paused=False):
        self.now += timedelta(minutes=1)
        fields = ("DirectStream", "Infuse", "Apple TV", "dev", "ip", "", "", "")
        return self.collector._track_session(
            "key", "u1", "m1", position, 2_000_000_000, paused,
            self.now, iso(self.now), fields,
        )

    def test_restart_creates_separate_session(self):
        self.track(100_000_000)
        self.track(1_000_000_000)
        key = self.track(10_000_000)
        self.track(50_000_000)
        rows = self.store.query("SELECT session_key FROM play_sessions ORDER BY id")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["session_key"], "key")
        self.assertEqual(rows[1]["session_key"], key)
        self.assertTrue(key.startswith("key#"))

    def test_closed_session_is_reopened_not_duplicated(self):
        self.track(100_000_000)
        self.store.execute("UPDATE play_sessions SET ended_at=?", (iso(self.now),))
        self.track(200_000_000)
        rows = self.store.query("SELECT session_key, ended_at FROM play_sessions")
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["ended_at"])

    def test_device_switch_writes_separate_usage_slices(self):
        now = utc_now()
        fields_a = ("DirectStream", "Infuse", "Apple TV", "dev-a", "ip", "", "", "")
        fields_b = ("DirectStream", "Android", "Android TV", "dev-b", "ip", "", "", "")
        run_ticks = 4_000_000_000_000
        self.collector._track_session("A", "u1", "m1", 0, run_ticks, False, now, iso(now), fields_a)
        for minute, position, fields in (
            (1, 1_000_000_000_000, fields_a),
            (2, 2_000_000_000_000, fields_b),
            (3, 3_000_000_000_000, fields_b),
        ):
            moment = now + timedelta(minutes=minute)
            self.collector._track_session(
                "A", "u1", "m1", position, run_ticks, False,
                moment, iso(moment), fields,
            )
        slices = self.store.query(
            "SELECT client, device, seconds FROM session_devices ORDER BY id"
        )
        self.assertEqual(len(slices), 2)
        self.assertEqual(slices[0]["device"], "Apple TV")
        self.assertAlmostEqual(slices[0]["seconds"], 60.0, delta=1)
        self.assertEqual(slices[1]["device"], "Android TV")
        self.assertAlmostEqual(slices[1]["seconds"], 120.0, delta=2)


class ContinuationTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        config = Config(
            jellyfin_url="http://x", jellyfin_api_key="k", listen="127.0.0.1:1",
            data_dir="/tmp", poll_interval=10, stale_after=30, merge_gap_seconds=900,
            min_play_seconds=5, dash_user=None, dash_pass=None, device_id="d",
        )
        self.collector = Collector(config, self.store, None)
        self.now = utc_now()

    def tearDown(self):
        self.store.close()

    def seed(self, item_id="m1", run_ticks=1_000_000_000):
        self.store.execute(
            "INSERT OR IGNORE INTO items(id,name,type,run_ticks,updated_at) "
            "VALUES(?,?,?,?,?)",
            (item_id, "Сериал", "Series", run_ticks, iso(self.now)),
        )

    def test_device_switch_continues_existing_session(self):
        self.seed()
        first_start = iso(self.now - timedelta(minutes=25))
        first_end = iso(self.now - timedelta(minutes=9))
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,ended_at,"
            "last_seen_at,position_ticks,max_position_ticks,played_seconds,completion,"
            "client,device) VALUES('A','u1','m1',?,?,?,?,?,?,?,?,?)",
            (first_start, first_end, first_end, 30_000_000_000, 30_000_000_000,
             30.0, 30.0, "Infuse", "Apple TV"),
        )
        fields = ("DirectStream", "Jellyfin Android", "Android TV", "dev2", "ip", "", "", "")
        key = self.collector._track_session(
            "B", "u1", "m1", 100_000_000_000, 1_000_000_000, False,
            self.now, iso(self.now), fields,
        )
        rows = self.store.query("SELECT * FROM play_sessions")
        self.assertEqual(len(rows), 1)
        self.assertEqual(key, "A")
        self.assertIsNone(rows[0]["ended_at"])
        self.assertEqual(rows[0]["completion"], 100.0)
        self.assertEqual(rows[0]["device"], "Android TV")

    def test_merge_old_duplicate_sessions(self):
        self.seed()
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,ended_at,"
            "last_seen_at,position_ticks,max_position_ticks,played_seconds,completion,device) "
            "VALUES('A','u1','m1',?,?,?,?,?,?,?,?)",
            ("2026-12-11T15:17:06Z", "2026-12-11T15:55:05Z", "2026-12-11T15:54:55Z",
             22_692_400_004, 22_692_400_004, 37.0, 71.03, "Apple TV"),
        )
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,ended_at,"
            "last_seen_at,position_ticks,max_position_ticks,played_seconds,completion,device) "
            "VALUES('B','u1','m1',?,?,?,?,?,?,?,?)",
            ("2026-12-11T16:04:19Z", "2026-12-11T16:21:59Z", "2026-12-11T16:21:58Z",
             100_000_000_000, 100_000_000_000, 55.0, 100.0, "Android TV"),
        )
        result = merge_continuations(self.store, 900)
        rows = self.store.query("SELECT * FROM play_sessions")
        self.assertEqual(result["merged"], 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["completion"], 100.0)
        self.assertEqual(rows[0]["played_seconds"], 92.0)
        self.assertEqual(rows[0]["device"], "Apple TV → Android TV")
        self.assertEqual(rows[0]["started_at"], "2026-12-11T15:17:06Z")
        self.assertEqual(rows[0]["ended_at"], "2026-12-11T16:21:59Z")


class PlayedViewsTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.now = iso(utc_now())
        self.store.execute(
            "INSERT INTO items(id,name,type,run_ticks,updated_at) VALUES('m1','Фильм','Movie',?,?)",
            (1_000_000_000, self.now),
        )
        for key, started, played, completion in (
            ("A", "2026-12-11T15:17:06Z", 30.0, 30.0),
            ("B", "2026-12-11T16:04:19Z", 70.0, 100.0),
        ):
            self.store.execute(
                "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,ended_at,"
                "last_seen_at,played_seconds,completion) VALUES(?,?,?,?,?,?,?,?)",
                (key, "u1", "m1", started, started, started, played, completion),
            )
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,play_count,last_played_at,updated_at) "
            "VALUES('u1','m1',1,2,?,?)",
            (self.now, self.now),
        )

    def tearDown(self):
        self.store.close()

    def test_played_with_two_device_sessions_is_one_complete_view(self):
        views = build_views(self.store)
        self.assertEqual(len(views), 1)
        self.assertTrue(views[0]["complete"])
        self.assertEqual(views[0]["completion"], 100.0)


class ClientStatsTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.handler = Handler.__new__(Handler)
        self.handler.store = self.store
        self.now = iso(utc_now())

    def tearDown(self):
        self.store.close()

    def test_usage_slices_are_counted_per_platform(self):
        for client, device, seconds in (
            ("Infuse", "Apple TV", 600),
            ("Android", "Android TV", 2400),
        ):
            self.store.execute(
                "INSERT INTO session_devices(session_id,user_id,item_id,device_key,client,"
                "device,play_method,started_at,last_seen_at,seconds) "
                "VALUES(1,'u1','m1',?,?,?, 'DirectStream',?,?,?)",
                (device, client, device, self.now, self.now, seconds),
            )
        result = self.handler._clients({"days": "30"})
        clients = {row["name"]: row for row in result["clients"]}
        devices = {row["name"]: row for row in result["devices"]}
        self.assertEqual(clients["Infuse"]["hours"], 0.17)
        self.assertEqual(clients["Android"]["hours"], 0.67)
        self.assertEqual(devices["Apple TV"]["plays"], 1)
        self.assertEqual(devices["Android TV"]["plays"], 1)

    def test_usage_slices_are_counted_for_all_time(self):
        for client, device, seconds in (
            ("Infuse", "Apple TV", 600),
            ("Android", "Android TV", 2400),
        ):
            self.store.execute(
                "INSERT INTO session_devices(session_id,user_id,item_id,device_key,client,"
                "device,play_method,started_at,last_seen_at,seconds) "
                "VALUES(1,'u1','m1',?,?,?, 'DirectStream',?,?,?)",
                (device, client, device, self.now, self.now, seconds),
            )
        result = self.handler._clients({})
        clients = {row["name"]: row for row in result["clients"]}
        devices = {row["name"]: row for row in result["devices"]}
        self.assertEqual(clients["Infuse"]["hours"], 0.17)
        self.assertEqual(clients["Android"]["hours"], 0.67)
        self.assertEqual(devices["Apple TV"]["plays"], 1)
        self.assertEqual(devices["Android TV"]["plays"], 1)


if __name__ == "__main__":
    unittest.main()


class ActorTopTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.handler = Handler.__new__(Handler)
        self.handler.store = self.store
        self.now = iso(utc_now())

    def tearDown(self):
        self.store.close()

    def item(self, item_id, name, item_type="Movie", series_id=None, series_name=None):
        self.store.execute(
            "INSERT OR IGNORE INTO items(id,name,type,series_id,series_name,run_ticks,updated_at) "
            "VALUES(?,?,?,?,?,?,?)",
            (item_id, name, item_type, series_id, series_name, 1_000_000_000, self.now),
        )

    def person(self, person_id, name):
        self.store.execute(
            "INSERT OR IGNORE INTO people(id,name,image_tag) VALUES(?,?,?)",
            (person_id, name, None),
        )

    def cast(self, item_id, person_id, role=None):
        self.store.execute(
            "INSERT OR IGNORE INTO item_people(item_id,person_id,name,type,role) "
            "VALUES(?,?,?,'Actor',?)",
            (item_id, person_id, "Actor", role),
        )

    def played(self, user_id, item_id):
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES(?,?,1,?,?) ON CONFLICT(user_id,item_id) DO UPDATE SET "
            "played=1, last_played_at=excluded.last_played_at",
            (user_id, item_id, self.now, self.now),
        )

    def test_alias_merge_counts_one_actor_with_two_viewers(self):
        self.item("m1", "Фильм")
        self.person("p1", "Джош Хартнетт")
        self.person("p2", "Josh Hartnett")
        self.cast("m1", "p1")
        self.cast("m1", "p2")
        self.played("u1", "m1")
        self.played("u2", "m1")
        before = self.handler._actor_rows(self.handler.all_plays())
        self.assertEqual(len(before), 2)
        self.store.execute(
            "INSERT INTO person_aliases(alias_id,canonical_id,alias_name) VALUES('p2','p1','Josh Hartnett')"
        )
        rows = self.handler._actor_rows(self.handler.all_plays())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["person_id"], "p1")
        self.assertEqual(rows[0]["name"], "Джош Хартнетт")
        self.assertEqual(rows[0]["plays"], 2)
        self.assertEqual(rows[0]["titles"], 1)
        self.assertEqual(rows[0]["users"], 2)

    def test_actor_titles_count_unique_titles_and_match_actor_items(self):
        self.item("m1", "Главная гонка")
        self.person("p1", "Cynthia Kaye McWilliams")
        self.cast("m1", "p1")
        self.played("u1", "m1")
        self.played("u2", "m1")
        rows = self.handler._actors({})
        self.assertEqual(rows[0]["titles"], 1)
        self.assertEqual(rows[0]["plays"], 2)
        self.assertEqual(rows[0]["users"], 2)
        items = self.handler._actor_items({"person_id": ["p1"], "limit": ["100"]})
        self.assertEqual([r["item_name"] for r in items], ["Главная гонка"])

    def test_series_credits_actor_once_per_user(self):
        self.item("e1", "S01E01", "Episode", "s1", "Сериал")
        self.item("e2", "S01E02", "Episode", "s1", "Сериал")
        self.person("p1", "Вуди Харрельсон")
        self.cast("e1", "p1")
        self.cast("e2", "p1")
        self.played("u1", "e1")
        self.played("u1", "e2")
        rows = self.handler._actor_rows(self.handler.all_plays())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["plays"], 1)

    def test_series_session_and_status_count_as_one_title(self):
        self.item("e1", "S01E01", "Episode", "s1", "Сериал")
        self.item("e2", "S01E02", "Episode", "s1", "Сериал")
        self.person("p1", "Джоэнн Фрогатт")
        self.cast("e1", "p1")
        self.cast("e2", "p1")
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,ended_at,"
            "last_seen_at,position_ticks,max_position_ticks,played_seconds,completion,source) "
            "VALUES('k1','u1','e1',?,?,?,90000000,90000000,90.0,90.0,'poll')",
            (self.now, self.now, self.now),
        )
        self.played("u1", "e2")
        self.store.execute(
            "INSERT INTO series_user_status(user_id,series_id,played,unplayed_count,"
            "last_played_at,updated_at) VALUES('u1','s1',1,0,?,?)",
            (self.now, self.now),
        )
        rows = self.handler._actors({})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titles"], 1)
        self.assertEqual(rows[0]["plays"], 1)
        items = self.handler._actor_items({"person_id": ["p1"], "limit": ["100"]})
        self.assertEqual([row["item_name"] for row in items], ["Сериал"])

    def test_actor_items_include_partially_watched_series(self):
        self.item("e1", "S01E01", "Episode", "s1", "Сериал")
        self.item("e2", "S01E02", "Episode", "s1", "Сериал")
        self.person("p1", "Владимир Вдовиченков")
        self.cast("e1", "p1")
        self.played("u1", "e1")
        self.store.execute(
            "INSERT INTO series_user_status(user_id,series_id,played,unplayed_count,"
            "last_played_at,updated_at) VALUES('u1','s1',0,1,?,?)",
            (self.now, self.now),
        )
        rows = self.handler._actors({})
        self.assertEqual(rows[0]["titles"], 1)
        items = self.handler._actor_items({"person_id": ["p1"], "limit": ["100"]})
        self.assertEqual([row["item_name"] for row in items], ["Сериал"])
        self.assertEqual(items[0]["plays"], 1)

    def test_actor_items_include_roles_for_movies_and_series(self):
        self.item("m1", "Фильм")
        self.item("e1", "S01E01", "Episode", "s1", "Сериал")
        self.item("e2", "S01E02", "Episode", "s1", "Сериал")
        self.person("p1", "Владимир Вдовиченков")
        self.person("p2", "Vladimir Vdovichenkov")
        self.cast("m1", "p1", "Герой")
        self.cast("e1", "p2", "Никонов")
        self.cast("e2", "p2", "Никонов")
        self.store.execute(
            "INSERT INTO person_aliases(alias_id,canonical_id,alias_name) "
            "VALUES('p2','p1','Vladimir Vdovichenkov')"
        )
        self.played("u1", "m1")
        self.played("u1", "e1")
        rows = self.handler._actor_items({"person_id": ["p1"], "limit": ["100"]})
        by_name = {row["item_name"]: row for row in rows}
        self.assertEqual(by_name["Фильм"]["roles"], ["Герой"])
        self.assertEqual(by_name["Сериал"]["roles"], ["Никонов"])

    def test_actor_items_omit_empty_roles(self):
        self.item("m1", "Фильм")
        self.person("p1", "Актёр")
        self.cast("m1", "p1")
        self.played("u1", "m1")
        rows = self.handler._actor_items({"person_id": ["p1"], "limit": ["100"]})
        self.assertEqual(rows[0]["roles"], [])

    def test_global_and_user_actor_tops_differ(self):
        for item_id in ("m1", "m2"):
            self.item(item_id, item_id)
            self.cast(item_id, "p1")
        self.person("p1", "Мэттью Макконахи")
        self.played("u1", "m1")
        self.played("u2", "m2")
        self.assertEqual(self.handler._actors({})[0]["plays"], 2)
        self.assertEqual(self.handler._actors({"user_id": ["u1"]})[0]["plays"], 1)

    def test_actor_items_list_only_titles_with_actor_and_respect_user(self):
        for item_id, name in (("m1", "Фильм 1"), ("m2", "Фильм 2"), ("m3", "Фильм 3")):
            self.item(item_id, name)
        self.person("p1", "Джош Хартнетт")
        self.person("p2", "Josh Hartnett")
        self.person("p3", "Другой актёр")
        self.cast("m1", "p1")
        self.cast("m2", "p2")
        self.cast("m3", "p3")
        self.store.execute(
            "INSERT INTO person_aliases(alias_id,canonical_id,alias_name) VALUES('p2','p1','Josh Hartnett')"
        )
        self.played("u1", "m1")
        self.played("u2", "m2")
        self.played("u1", "m3")
        rows = self.handler._actor_items({"person_id": ["p1"], "limit": ["100"]})
        self.assertEqual({r["item_name"] for r in rows}, {"Фильм 1", "Фильм 2"})
        one = self.handler._actor_items(
            {"person_id": ["p1"], "user_id": ["u1"], "limit": ["100"]}
        )
        self.assertEqual([r["item_name"] for r in one], ["Фильм 1"])
        self.assertEqual(self.handler._actor_items({"person_id": ["p4"]}), [])


class ActorIngestTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def tearDown(self):
        self.store.close()

    def test_save_item_people_keeps_first_five_actors(self):
        people = [
            {"Id": f"p{i}", "Name": f"Актёр {i}", "Type": "Actor", "PrimaryImageTag": "t"}
            for i in range(7)
        ]
        people.append({"Id": "p9", "Name": "Режиссёр", "Type": "Creator"})
        save_item_people(self.store, "m1", people)
        rows = self.store.query(
            "SELECT person_id FROM item_people WHERE item_id='m1' ORDER BY rowid"
        )
        self.assertEqual([r["person_id"] for r in rows], [f"p{i}" for i in range(5)])
        self.assertEqual(
            self.store.query("SELECT COUNT(*) AS n FROM people")[0]["n"], 5
        )

    def test_trim_item_people_removes_existing_extra(self):
        for i in range(7):
            self.store.execute(
                "INSERT INTO item_people(item_id,person_id,name,type) VALUES('m1',?,?,'Actor')",
                (f"p{i}", f"Актёр {i}"),
            )
        trimmed = trim_item_people(self.store, 5)
        self.assertEqual(trimmed["items"], 1)
        self.assertEqual(trimmed["removed"], 2)
        self.assertEqual(
            self.store.query(
                "SELECT COUNT(*) AS n FROM item_people WHERE item_id='m1'"
            )[0]["n"],
            5,
        )


class ImageCacheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = Config(
            "http://localhost", "key", "127.0.0.1:8080", self.tmp.name,
            10, 30, 900, 5, None, None, "test",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_exact_width_is_preferred(self):
        image_store(self.config, "m1", "Primary", 80, "image/jpeg", b"a")
        image_store(self.config, "m1", "Primary", 160, "image/jpeg", b"b")
        self.assertEqual(image_lookup(self.config, "m1", "Primary", 80)[1], b"a")

    def test_missing_width_uses_nearest_larger(self):
        image_store(self.config, "m1", "Primary", 160, "image/jpeg", b"b")
        image_store(self.config, "m1", "Primary", 260, "image/jpeg", b"c")
        self.assertEqual(image_lookup(self.config, "m1", "Primary", 200)[1], b"c")

    def test_missing_width_uses_largest_smaller(self):
        image_store(self.config, "m1", "Backdrop", 900, "image/jpeg", b"d")
        self.assertEqual(image_lookup(self.config, "m1", "Backdrop", 1200)[1], b"d")

    def test_allow_smaller_false_does_not_return_smaller_version(self):
        image_store(self.config, "m1", "Primary", 80, "image/jpeg", b"small")
        self.assertIsNone(
            image_lookup(self.config, "m1", "Primary", 1200, allow_smaller=False)
        )
        image_store(self.config, "m1", "Primary", 160, "image/jpeg", b"large")
        self.assertEqual(
            image_lookup(self.config, "m1", "Primary", 150, allow_smaller=False)[1],
            b"large",
        )

    def test_warm_fetches_larger_photo_when_only_smaller_cached(self):
        image_store(self.config, "m1", "Primary", 80, "image/jpeg", b"small")
        client = mock.MagicMock()
        client.get_bytes.return_value = ("image/jpeg", b"260")
        fetched = images._fetch(
            self.config, "m1", "Primary", "/Items/m1/Images/Primary", 260, client
        )
        self.assertTrue(fetched)
        self.assertEqual(image_lookup(self.config, "m1", "Primary", 260)[1], b"260")

    def test_image_endpoint_fetches_highres_instead_of_upscaling_small_cache(self):
        image_store(self.config, "m1", "Primary", 80, "image/jpeg", b"small")
        handler = Handler.__new__(Handler)
        handler.config = self.config
        handler.store = make_store()
        self.addCleanup(handler.store.close)
        sent = []
        handler._send_image = lambda content_type, body: sent.append(
            (content_type, body)
        )
        client = mock.MagicMock()
        client.get_bytes.return_value = ("image/jpeg", b"large")
        with mock.patch(
            "jellywatchers.api.JellyfinClient", return_value=client
        ):
            handler._image(
                "/api/image/item/m1", {"width": ["1200"], "type": ["Primary"]}
            )
        self.assertEqual(sent, [("image/jpeg", b"large")])
        client.get_bytes.assert_called_once_with(
            "/Items/m1/Images/Primary", {"MaxWidth": 1200}
        )
        self.assertEqual(image_lookup(self.config, "m1", "Primary", 1200)[1], b"large")

    def test_image_endpoint_falls_back_to_smaller_cache_for_missing_remote(self):
        image_store(self.config, "m1", "Primary", 80, "image/jpeg", b"small")
        handler = Handler.__new__(Handler)
        handler.config = self.config
        handler.store = make_store()
        self.addCleanup(handler.store.close)
        sent = []
        handler._send_image = lambda content_type, body: sent.append(
            (content_type, body)
        )
        client = mock.MagicMock()
        client.get_bytes.side_effect = RuntimeError("offline")
        with mock.patch(
            "jellywatchers.api.JellyfinClient", return_value=client
        ):
            handler._image(
                "/api/image/item/m1", {"width": ["1200"], "type": ["Primary"]}
            )
        self.assertEqual(sent, [("image/jpeg", b"small")])

    def _handler(self):
        handler = Handler.__new__(Handler)
        handler.config = self.config
        handler.store = make_store()
        self.addCleanup(handler.store.close)
        return handler

    def _image_handler(self, sent):
        handler = self._handler()
        handler._send_image = lambda content_type, body: sent.append(
            (content_type, body)
        )
        return handler

    def test_store_writes_metadata_and_freshness_expires(self):
        image_store(
            self.config, "m1", "Primary", 260, "image/jpeg", b"a",
            etag='W/"1"', last_modified="Mon, 01 Jan 2024 00:00:00 GMT",
        )
        entry = images.lookup_entry(self.config, "m1", "Primary", 260)
        self.assertIsNotNone(entry)
        path = entry[0]
        self.assertTrue(os.path.exists(path))
        self.assertEqual(
            images.validators(path),
            {
                "If-None-Match": 'W/"1"',
                "If-Modified-Since": "Mon, 01 Jan 2024 00:00:00 GMT",
            },
        )
        self.assertTrue(images.is_fresh(path, 7))
        with mock.patch(
            "jellywatchers.images.time.time", return_value=time.time() + 8 * 86400
        ):
            self.assertFalse(images.is_fresh(path, 7))

    def test_fetch_skips_fresh_cache_and_revalidates_stale(self):
        store_db = make_store()
        self.addCleanup(store_db.close)
        image_store(
            self.config, "m1", "Primary", 260, "image/jpeg", b"old",
            store_db=store_db, etag='W/"1"', last_modified="Mon",
        )
        revision = images.revision(store_db)
        self.assertEqual(revision, 1)
        client = mock.MagicMock()
        self.assertFalse(images._fetch(
            self.config, "m1", "Primary", "/Items/m1/Images/Primary",
            260, client, ttl_days=7, store_db=store_db,
        ))
        client.get_image.assert_not_called()

        client.get_image.return_value = {
            "status": 200, "content_type": "image/jpeg", "body": b"new",
            "etag": 'W/"2"', "last_modified": "Tue",
        }
        with mock.patch(
            "jellywatchers.images.time.time", return_value=time.time() + 8 * 86400
        ):
            self.assertTrue(images._fetch(
                self.config, "m1", "Primary", "/Items/m1/Images/Primary",
                260, client, ttl_days=7, store_db=store_db,
            ))
        client.get_image.assert_called_once_with(
            "/Items/m1/Images/Primary", {"MaxWidth": 260},
            validators={"If-None-Match": 'W/"1"', "If-Modified-Since": "Mon"},
        )
        self.assertEqual(image_lookup(self.config, "m1", "Primary", 260)[1], b"new")
        self.assertEqual(images.revision(store_db), revision + 1)
        path = images.lookup_entry(self.config, "m1", "Primary", 260)[0]
        self.assertEqual(
            images.validators(path),
            {"If-None-Match": 'W/"2"', "If-Modified-Since": "Tue"},
        )

    def test_fetch_304_keeps_cache_and_refreshes_checked_at(self):
        store_db = make_store()
        self.addCleanup(store_db.close)
        image_store(
            self.config, "m1", "Primary", 260, "image/jpeg", b"old",
            store_db=store_db, etag='W/"1"', last_modified="Mon",
        )
        revision = images.revision(store_db)
        path = images.lookup_entry(self.config, "m1", "Primary", 260)[0]
        previous = images.checked_at(path)
        client = mock.MagicMock()
        client.get_image.return_value = {
            "status": 304, "content_type": "image/jpeg", "body": b"",
            "etag": 'W/"1"', "last_modified": "Mon",
        }
        future = time.time() + 8 * 86400
        with mock.patch("jellywatchers.images.time.time", return_value=future):
            self.assertFalse(images._fetch(
                self.config, "m1", "Primary", "/Items/m1/Images/Primary",
                260, client, ttl_days=7, store_db=store_db,
            ))
        self.assertEqual(image_lookup(self.config, "m1", "Primary", 260)[1], b"old")
        self.assertGreater(images.checked_at(path), previous)
        self.assertTrue(images.is_fresh(path, 7))
        self.assertEqual(images.revision(store_db), revision)

    def test_fetch_force_skips_fresh_cache_and_validators(self):
        store_db = make_store()
        self.addCleanup(store_db.close)
        image_store(
            self.config, "m1", "Primary", 260, "image/jpeg", b"old",
            store_db=store_db, etag='W/"1"', last_modified="Mon",
        )
        client = mock.MagicMock()
        client.get_image.return_value = {
            "status": 200, "content_type": "image/jpeg", "body": b"forced",
            "etag": 'W/"3"', "last_modified": "Wed",
        }
        self.assertTrue(images._fetch(
            self.config, "m1", "Primary", "/Items/m1/Images/Primary",
            260, client, ttl_days=30, force=True, store_db=store_db,
        ))
        client.get_image.assert_called_once_with(
            "/Items/m1/Images/Primary", {"MaxWidth": 260}, validators={},
        )
        self.assertEqual(image_lookup(self.config, "m1", "Primary", 260)[1], b"forced")

    def test_image_endpoint_serves_fresh_cache_without_remote(self):
        handler = self._handler()
        image_store(
            self.config, "m1", "Primary", 260, "image/jpeg", b"cached",
            store_db=handler.store,
        )
        sent = []
        handler._send_image = lambda content_type, body: sent.append(
            (content_type, body)
        )
        with mock.patch("jellywatchers.api.JellyfinClient") as client_cls:
            handler._image(
                "/api/image/item/m1", {"width": ["260"], "type": ["Primary"]}
            )
        self.assertEqual(sent, [("image/jpeg", b"cached")])
        client_cls.assert_not_called()

    def test_image_endpoint_revalidates_stale_cache_and_bumps_revision(self):
        handler = self._handler()
        image_store(
            self.config, "m1", "Primary", 1200, "image/jpeg", b"old",
            store_db=handler.store, etag='W/"1"', last_modified="Mon",
        )
        sent = []
        handler._send_image = lambda content_type, body: sent.append(
            (content_type, body)
        )
        client = mock.MagicMock()
        client.get_image.return_value = {
            "status": 200, "content_type": "image/jpeg", "body": b"new",
            "etag": 'W/"2"', "last_modified": "Tue",
        }
        with mock.patch(
            "jellywatchers.api.JellyfinClient", return_value=client
        ), mock.patch(
            "jellywatchers.images.time.time", return_value=time.time() + 8 * 86400
        ):
            handler._image(
                "/api/image/item/m1", {"width": ["1200"], "type": ["Primary"]}
            )
        self.assertEqual(sent, [("image/jpeg", b"new")])
        client.get_image.assert_called_once_with(
            "/Items/m1/Images/Primary", {"MaxWidth": 1200},
            validators={"If-None-Match": 'W/"1"', "If-Modified-Since": "Mon"},
        )
        self.assertEqual(image_lookup(self.config, "m1", "Primary", 1200)[1], b"new")
        self.assertEqual(images.revision(handler.store), 2)

    def test_image_endpoint_keeps_stale_cache_on_304(self):
        handler = self._handler()
        image_store(
            self.config, "m1", "Primary", 1200, "image/jpeg", b"old",
            store_db=handler.store, etag='W/"1"', last_modified="Mon",
        )
        sent = []
        handler._send_image = lambda content_type, body: sent.append(
            (content_type, body)
        )
        client = mock.MagicMock()
        client.get_image.return_value = {
            "status": 304, "content_type": "image/jpeg", "body": b"",
            "etag": 'W/"1"', "last_modified": "Mon",
        }
        with mock.patch(
            "jellywatchers.api.JellyfinClient", return_value=client
        ), mock.patch(
            "jellywatchers.images.time.time", return_value=time.time() + 8 * 86400
        ):
            handler._image(
                "/api/image/item/m1", {"width": ["1200"], "type": ["Primary"]}
            )
        self.assertEqual(sent, [("image/jpeg", b"old")])
        self.assertEqual(images.revision(handler.store), 1)

    def test_refresh_and_image_cache_settings_endpoints(self):
        handler = self._handler()
        image_store(self.config, "m1", "Primary", 260, "image/jpeg", b"a")
        image_store(self.config, "m1", "Backdrop", 1200, "image/jpeg", b"b")
        image_store(self.config, "m2", "Primary", 260, "image/jpeg", b"c")
        handler._setup_needed = lambda: False
        handler._authorized = lambda: True
        replies = []

        def post(path, payload):
            handler.path = path
            handler._read_json = lambda: payload
            handler._json = lambda data, status=200, headers=None: replies.append(
                (data, status)
            )
            handler.do_POST()
            return replies[-1]

        data, status = post("/api/images/refresh", {"scope": "item", "item_id": "m1"})
        self.assertEqual(status, 200)
        self.assertEqual(data, {"ok": True, "cleared": 2, "revision": 1})
        self.assertIsNone(image_lookup(self.config, "m1", "Primary", 260))
        self.assertEqual(image_lookup(self.config, "m2", "Primary", 260)[1], b"c")

        data, status = post("/api/images/refresh", {"scope": "all"})
        self.assertEqual(status, 200)
        self.assertEqual(data, {"ok": True, "cleared": 1, "revision": 2})
        self.assertIsNone(image_lookup(self.config, "m2", "Primary", 260))

        data, status = post("/api/images/refresh", {"scope": "unknown"})
        self.assertEqual(status, 400)
        self.assertEqual(data["error_code"], "invalid_scope")

        data, status = post("/api/images/refresh", {"scope": "item"})
        self.assertEqual(status, 400)
        self.assertEqual(data["error_code"], "item_id_required")

        data, status = post("/api/settings/image-cache", {"image_cache_days": 14})
        self.assertEqual(status, 200)
        self.assertEqual(data["image_cache_days"], 14)
        self.assertEqual(rules.load(handler.store).image_cache_days, 14)


class RulesTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def tearDown(self):
        self.store.close()

    def test_defaults(self):
        value = rules.load(self.store)
        self.assertEqual(value.complete_percent, 85)
        self.assertEqual(value.merge_gap_seconds, 900)
        self.assertEqual(value.min_play_seconds, 5)
        self.assertEqual(value.sync_interval_minutes, 15)
        self.assertEqual(value.excluded_libraries, ())
        self.assertEqual(value.excluded_users, ())
        self.assertEqual(value.excluded_items, ())
        self.assertEqual(value.image_cache_days, 7)

    def test_save_validates_and_deduplicates(self):
        saved = rules.save(self.store, {
            "complete_percent": 70,
            "merge_gap_minutes": 5,
            "min_play_seconds": 2,
            "sync_interval_minutes": 5,
            "excluded_libraries": ["Фильмы", "Фильмы", " Сериалы "],
            "excluded_users": ["u1", "u1"],
            "excluded_items": ["m1", "m1", " s1 "],
            "image_cache_days": 14,
        })
        self.assertEqual(saved.complete_ratio, 0.7)
        self.assertEqual(saved.merge_gap_seconds, 300)
        self.assertEqual(saved.min_play_seconds, 2)
        self.assertEqual(saved.sync_interval_minutes, 5)
        self.assertEqual(saved.excluded_libraries, ("Фильмы", "Сериалы"))
        self.assertEqual(saved.excluded_users, ("u1",))
        self.assertEqual(saved.excluded_items, ("m1", "s1"))
        self.assertEqual(rules.load(self.store), saved)
        self.assertEqual(saved.to_dict()["excluded_items"], ["m1", "s1"])
        self.assertEqual(saved.image_cache_days, 14)
        self.assertEqual(saved.to_dict()["image_cache_days"], 14)

    def test_values_are_clamped(self):
        saved = rules.save(self.store, {
            "complete_percent": 10,
            "merge_gap_seconds": 1,
            "min_play_seconds": 99999,
            "sync_interval_minutes": 0,
            "image_cache_days": 99999,
        })
        self.assertEqual(saved.complete_percent, 50)
        self.assertEqual(saved.merge_gap_seconds, 60)
        self.assertEqual(saved.min_play_seconds, 3600)
        self.assertEqual(saved.sync_interval_minutes, 1)
        self.assertEqual(saved.image_cache_days, 365)
        low = rules.save(self.store, {"image_cache_days": 0})
        self.assertEqual(low.image_cache_days, 1)


class RuleEffectsTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.handler = Handler.__new__(Handler)
        self.handler.store = self.store
        self.now = iso(utc_now())
        self.store.execute(
            "INSERT INTO items(id,name,type,library,run_ticks,updated_at) VALUES"
            "('m1','Фильм 1','Movie','Фильмы',1000000000,?),"
            "('m2','Фильм 2','Movie','Сериалы',1000000000,?)",
            (self.now, self.now),
        )

    def tearDown(self):
        self.store.close()

    def session(self, user_id, item_id, seconds):
        self.store.execute(
            "INSERT INTO play_sessions(session_key,user_id,item_id,started_at,last_seen_at,"
            "position_ticks,played_seconds,completion) VALUES(?,?,?,?,?,?,?,?)",
            (
                "k" + user_id + item_id, user_id, item_id, self.now, self.now,
                0, seconds, seconds,
            ),
        )

    def test_excluded_user_and_library_are_removed_from_plays(self):
        self.session("u1", "m1", 60)
        self.session("u2", "m2", 60)
        rules.save(self.store, {"excluded_users": ["u1"]})
        self.assertEqual(
            {p["user_id"] for p in self.handler.all_plays()}, {"u2"}
        )
        rules.save(self.store, {"excluded_users": [], "excluded_libraries": ["Фильмы"]})
        self.assertEqual(
            {p["item_id"] for p in self.handler.all_plays()}, {"m2"}
        )

    def test_excluded_user_removes_status_only_play(self):
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u1','m1',1,?,?)",
            (self.now, self.now),
        )
        rules.save(self.store, {"excluded_users": ["u1"]})
        self.assertEqual(self.handler.all_plays(), [])

    def test_excluded_items_remove_movie_episode_and_status_only(self):
        self.store.execute(
            "INSERT INTO items(id,name,type,series_id,series_name,run_ticks,updated_at) VALUES"
            "('s1','Сериал 1','Series',NULL,NULL,1000000000,?),"
            "('e1','Серия 1','Episode','s1','Сериал 1',1000000000,?),"
            "('s2','Сериал 2','Series',NULL,NULL,1000000000,?),"
            "('e2','Серия 2','Episode','s2','Сериал 2',1000000000,?)",
            (self.now,) * 4,
        )
        self.session("u1", "m1", 60)
        self.session("u1", "e1", 60)
        self.session("u1", "e2", 60)
        rules.save(self.store, {"excluded_items": ["m1", "s1"]})
        self.assertEqual(
            {p["item_id"] for p in self.handler.all_plays()}, {"e2"}
        )
        # Флаг Played из Jellyfin по эпизоду исключённого сериала тоже не считается.
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u2','e1',1,?,?)",
            (self.now, self.now),
        )
        self.assertEqual(
            {(p["user_id"], p["item_id"]) for p in self.handler.all_plays()}, {("u1", "e2")}
        )

    def test_excluded_items_are_filtered_in_history_and_daily(self):
        self.session("u1", "m1", 60)
        self.session("u2", "m2", 60)
        rules.save(self.store, {"excluded_items": ["m1"]})
        history = self.handler._history({})
        self.assertEqual({p["item_id"] for p in history}, {"m2"})
        daily = self.handler._daily({})
        self.assertEqual(sum(entry["plays"] for entry in daily), 1)

    def test_excluded_items_are_filtered_in_clients_and_listed(self):
        self.store.execute(
            "INSERT INTO session_devices(session_id,user_id,item_id,client,device,"
            "device_key,started_at,last_seen_at,seconds) VALUES"
            "(1,'u1','m1','Web','TV','k1',?,?,60),"
            "(2,'u2','m2','Web','TV','k2',?,?,60)",
            (self.now, self.now, self.now, self.now),
        )
        rules.save(self.store, {"excluded_items": ["m1"]})
        clients = self.handler._clients({})
        self.assertEqual(sum(entry["plays"] for entry in clients["clients"]), 1)
        listed = self.handler._excluded_items()
        self.assertEqual(listed["excluded"], ["m1"])
        self.assertEqual(listed["items"][0]["name"], "Фильм 1")
        self.assertEqual(listed["items"][0]["id"], "m1")
        self.assertEqual(listed["items"][0]["type"], "Movie")

    def test_min_seconds_filters_short_sessions(self):
        self.session("u1", "m1", 2)
        self.session("u2", "m1", 80)
        self.assertEqual(
            {p["user_id"] for p in self.handler.all_plays()}, {"u2"}
        )
        rules.save(self.store, {"min_play_seconds": 0})
        self.assertEqual(len(self.handler.all_plays()), 2)

    def test_complete_percent_changes_watched_filter(self):
        self.session("u1", "m1", 80)
        self.assertEqual(self.handler.all_plays(watched_only=True), [])
        rules.save(self.store, {"complete_percent": 75, "min_play_seconds": 0})
        plays = self.handler.all_plays(watched_only=True)
        self.assertEqual(len(plays), 1)
        self.assertTrue(plays[0]["complete"])


class FakePeopleClient:
    def persons(self):
        return [
            {"Id": "p1", "Name": "Javier Bardem", "PrimaryImageTag": "t1",
             "ProviderIds": {"Imdb": "nm0000849", "Tmdb": "3810"}},
            {"Id": "p2", "Name": "Хавьер Бардем",
             "ProviderIds": {"Imdb": "nm0000849", "Tmdb": "3810"}},
            {"Id": "p3", "Name": "Другой", "ProviderIds": {"Imdb": "nm9999999"}},
        ]


class ActorDuplicateTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.client = FakePeopleClient()

    def tearDown(self):
        self.store.close()

    def test_scan_finds_duplicates_and_hides_aliases_and_ignored(self):
        self.assertEqual(people.scan_people(self.store, self.client, force=True), 3)
        groups = people.find_duplicates(self.store, {})
        imdb = [g for g in groups if g["provider"] == "IMDb" and g["value"] == "nm0000849"]
        self.assertEqual(len(imdb), 1)
        self.assertEqual({p["id"] for p in imdb[0]["people"]}, {"p1", "p2"})
        self.assertEqual(people.find_duplicates(self.store, {"p2": "p1"}), [])
        self.store.execute(
            "INSERT INTO person_provider_ids(person_id,ignored) VALUES('p2',1) "
            "ON CONFLICT(person_id) DO UPDATE SET ignored=1"
        )
        self.assertEqual(people.find_duplicates(self.store, {}), [])

    def test_imdb_and_tmdb_overlaps_form_one_group(self):
        for person_id, name, imdb, tmdb in (
            ("p1", "Javier Bardem", "nm1", "3810"),
            ("p2", "Хавьер Бардем", "nm1", ""),
            ("p3", "J. Bardem", "", "3810"),
        ):
            self.store.execute(
                "INSERT INTO people(id,name,image_tag) VALUES(?,?,'')",
                (person_id, name),
            )
            self.store.execute(
                "INSERT INTO person_provider_ids(person_id,imdb_id,tmdb_id) VALUES(?,?,?)",
                (person_id, imdb, tmdb),
            )
        groups = people.find_duplicates(self.store, {})
        self.assertEqual(len(groups), 1)
        self.assertEqual({p["id"] for p in groups[0]["people"]}, {"p1", "p2", "p3"})
        self.assertEqual(
            {(p["provider"], p["value"]) for p in groups[0]["providers"]},
            {("IMDb", "nm1"), ("TMDb", "3810")},
        )
        self.assertEqual(groups[0]["confidence"], 100)
        self.assertEqual(groups[0]["confidence_label"], "Высокая")
        self.assertEqual(groups[0]["confidence_tone"], "high")
        self.assertIn("совпадает IMDb", groups[0]["reasons"])
        self.assertIn("совпадает TMDb", groups[0]["reasons"])

    def test_transliterated_name_forms_group(self):
        for person_id, name, imdb, tmdb, tvdb in (
            ("p1", "Helen Mirren", "", "", "296967"),
            ("p2", "Хелен Миррен", "nm0000545", "15735", ""),
        ):
            self.store.execute(
                "INSERT INTO people(id,name,image_tag) VALUES(?,?,'')",
                (person_id, name),
            )
            self.store.execute(
                "INSERT INTO person_provider_ids(person_id,imdb_id,tmdb_id,tvdb_id) "
                "VALUES(?,?,?,?)",
                (person_id, imdb, tmdb, tvdb),
            )
        groups = people.find_duplicates(self.store, {})
        self.assertEqual(len(groups), 1)
        self.assertEqual({p["id"] for p in groups[0]["people"]}, {"p1", "p2"})
        self.assertEqual(groups[0]["provider"], "IMDb")
        self.assertEqual(groups[0]["value"], "nm0000545")
        self.assertEqual(
            {(p["provider"], p["value"]) for p in groups[0]["providers"]},
            {("IMDb", "nm0000545"), ("TMDb", "15735"), ("TVDB", "296967")},
        )
        self.assertEqual(groups[0]["confidence"], 90)
        self.assertEqual(groups[0]["confidence_label"], "Высокая")
        self.assertEqual(groups[0]["confidence_tone"], "high")
        self.assertIn("имена совпадают", groups[0]["reasons"])
        self.assertNotIn("совпадает IMDb", groups[0]["reasons"])

    def test_approximate_transliteration_groups_pierce_brosnan(self):
        for person_id, name, imdb, tvdb in (
            ("p1", "Pierce Brosnan", "", "254202"),
            ("p2", "Пирс Броснан", "nm0000112", "7879074"),
        ):
            self.store.execute(
                "INSERT INTO people(id,name,image_tag) VALUES(?,?,'')",
                (person_id, name),
            )
            self.store.execute(
                "INSERT INTO person_provider_ids(person_id,imdb_id,tvdb_id) "
                "VALUES(?,?,?)",
                (person_id, imdb, tvdb),
            )
        groups = people.find_duplicates(self.store, {})
        self.assertEqual(len(groups), 1)
        self.assertEqual({p["id"] for p in groups[0]["people"]}, {"p1", "p2"})
        self.assertEqual(groups[0]["provider"], "IMDb")
        self.assertEqual(groups[0]["value"], "nm0000112")
        self.assertEqual(
            {(p["provider"], p["value"]) for p in groups[0]["providers"]},
            {("IMDb", "nm0000112"), ("TVDB", "254202"), ("TVDB", "7879074")},
        )
        self.assertEqual(groups[0]["confidence"], 85)
        self.assertEqual(groups[0]["confidence_label"], "Средняя")
        self.assertEqual(groups[0]["confidence_tone"], "medium")
        self.assertIn("имена похожи на 85%", groups[0]["reasons"])

    def test_duplicate_members_include_titles_from_catalog_and_history(self):
        for person_id, name, imdb in (
            ("p1", "Javier Bardem", "nm0000849"),
            ("p2", "Хавьер Бардем", "nm0000849"),
        ):
            self.store.execute(
                "INSERT INTO people(id,name,image_tag) VALUES(?,?,'')",
                (person_id, name),
            )
            self.store.execute(
                "INSERT INTO person_provider_ids(person_id,imdb_id) VALUES(?,?)",
                (person_id, imdb),
            )

        def catalog_item(item_id, name, item_type="Movie", series_id=None,
                         series_name=None, missing=0):
            self.store.execute(
                "INSERT INTO catalog_items(id,name,type,series_id,series_name,"
                "missing,updated_at) VALUES(?,?,?,?,?,?,?)",
                (item_id, name, item_type, series_id, series_name, missing,
                 "2026-01-01T00:00:00Z"),
            )

        def history_item(item_id, name, item_type="Movie", series_id=None,
                         series_name=None, missing=0):
            self.store.execute(
                "INSERT INTO items(id,name,type,series_id,series_name,missing,updated_at) "
                "VALUES(?,?,?,?,?,?,?)",
                (item_id, name, item_type, series_id, series_name, missing,
                 "2026-01-01T00:00:00Z"),
            )

        def tag_catalog(item_id, person_id):
            self.store.execute(
                "INSERT INTO catalog_people(item_id,person_id,name) VALUES(?,?,?)",
                (item_id, person_id, person_id),
            )

        def tag_history(item_id, person_id, kind="Actor"):
            self.store.execute(
                "INSERT INTO item_people(item_id,person_id,name,type) VALUES(?,?,?,?)",
                (item_id, person_id, person_id, kind),
            )

        # Каталог: фильм, сериал и два эпизода одного сериала.
        catalog_item("cm1", "Фильм из каталога")
        tag_catalog("cm1", "p1")
        tag_catalog("cm1", "p2")
        catalog_item("cs1", "Сериал из каталога", "Series")
        tag_catalog("cs1", "p1")
        catalog_item("ce1", "Серия 1", "Episode", "cs1", "Сериал из каталога")
        tag_catalog("ce1", "p1")
        catalog_item("ce2", "Серия 2", "Episode", "cs1", "Сериал из каталога")
        tag_catalog("ce2", "p1")
        catalog_item("cm_missing", "Удалённый фильм", missing=1)
        tag_catalog("cm_missing", "p1")

        # История: фильм, эпизоды сериала, дубль названия и удалённый элемент.
        history_item("hm1", "Фильм из истории")
        tag_history("hm1", "p1")
        history_item("hm_dup", "Фильм из каталога")
        tag_history("hm_dup", "p1")
        history_item("he1", "Серия 1", "Episode", "hs1", "Сериал из истории")
        tag_history("he1", "p2")
        history_item("he2", "Серия 2", "Episode", "hs1", "Сериал из истории")
        tag_history("he2", "p2")
        history_item("hm_missing", "Удалённый из истории", missing=1)
        tag_history("hm_missing", "p1")
        tag_history("hm_dup", "p1", kind="Director")

        groups = people.find_duplicates(self.store, {})
        self.assertEqual(len(groups), 1)
        members = {p["id"]: p for p in groups[0]["people"]}
        self.assertEqual(
            members["p1"]["titles"],
            ["Сериал из каталога", "Фильм из истории", "Фильм из каталога"],
        )
        self.assertEqual(
            members["p2"]["titles"],
            ["Сериал из истории", "Фильм из каталога"],
        )

    def test_scan_interval_is_clamped_and_persisted(self):
        self.assertEqual(people.set_scan_interval_hours(self.store, 72), 72)
        self.assertEqual(people.scan_interval_hours(self.store), 72)
        self.assertEqual(people.set_scan_interval_hours(self.store, 999), 168)
        with self.assertRaises(ValueError):
            people.set_scan_interval_hours(self.store, "нет")

    def test_ignored_actor_is_excluded_from_top(self):
        self.store.execute(
            "INSERT INTO items(id,name,type,run_ticks,updated_at) VALUES('m1','Фильм','Movie',1000,'2026-01-01T00:00:00Z')"
        )
        self.store.execute(
            "INSERT INTO people(id,name,image_tag) VALUES('p1','Javier Bardem','')"
        )
        self.store.execute(
            "INSERT INTO item_people(item_id,person_id,name,type) VALUES('m1','p1','Javier Bardem','Actor')"
        )
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES('u1','m1',1,'2026-01-01T00:00:00Z','2026-01-01T00:00:00Z')"
        )
        handler = Handler.__new__(Handler)
        handler.store = self.store
        self.assertEqual(len(handler._actor_rows(handler.all_plays())), 1)
        self.store.execute(
            "INSERT INTO person_provider_ids(person_id,ignored) VALUES('p1',1)"
        )
        self.assertEqual(handler._actor_rows(handler.all_plays()), [])
        self.assertEqual(handler._actor_items({"person_id": ["p1"]}), [])


class UserDetailTest(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.handler = Handler.__new__(Handler)
        self.handler.store = self.store
        self.now = iso(utc_now())

    def tearDown(self):
        self.store.close()

    def item(self, item_id, name, item_type="Movie", series_id=None,
             series_name=None, genres=None, year=None):
        self.store.execute(
            "INSERT INTO items(id,name,type,series_id,series_name,genres,"
            "production_year,run_ticks,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (item_id, name, item_type, series_id, series_name,
             json.dumps(genres, ensure_ascii=False) if genres else None,
             year, 1_000_000_000, self.now),
        )

    def catalog(self, item_id, name, item_type, genres=None, year=None):
        self.store.execute(
            "INSERT INTO catalog_items(id,name,type,genres,production_year,updated_at) "
            "VALUES(?,?,?,?,?,?)",
            (item_id, name, item_type,
             json.dumps(genres, ensure_ascii=False) if genres else None,
             year, self.now),
        )

    def played(self, user_id, item_id):
        self.store.execute(
            "INSERT INTO user_item_status(user_id,item_id,played,last_played_at,updated_at) "
            "VALUES(?,?,1,?,?)",
            (user_id, item_id, self.now, self.now),
        )

    def test_user_detail_completion_tastes_and_last_activity(self):
        self.store.execute(
            "INSERT INTO users(id,name,updated_at) VALUES(?,?,?)",
            ("u1", "Алиса", self.now),
        )
        self.item("m1", "Старый фильм", genres=["Драма", "Фантастика"], year=1999)
        self.item("m2", "Новый фильм", genres=["Драма"], year=2021)
        self.item("e1", "S01E01", "Episode", "s1", "Сериал", year=2011)
        self.item("e2", "S01E02", "Episode", "s1", "Сериал", year=2011)
        self.item("e3", "S02E01", "Episode", "s2", "Начатый сериал", year=2004)
        # Метаданные сериалов берутся из каталога, если в истории их нет.
        self.catalog("s1", "Сериал", "Series", genres=["Драма"], year=2010)
        self.catalog("s2", "Начатый сериал", "Series", genres=["Комедия"], year=2004)
        for item_id in ("m1", "m2", "e1", "e2", "e3"):
            self.played("u1", item_id)
        self.store.execute(
            "INSERT INTO series_user_status(user_id,series_id,played,unplayed_count,"
            "last_played_at,updated_at) VALUES('u1','s1',1,0,?,?)",
            (self.now, self.now),
        )
        self.store.execute(
            "INSERT INTO series_user_status(user_id,series_id,played,unplayed_count,"
            "last_played_at,updated_at) VALUES('u1','s2',0,1,?,?)",
            (self.now, self.now),
        )

        detail = self.handler._user_detail({"user_id": ["u1"]})
        self.assertEqual(detail["completion"]["completed"], 3)
        self.assertEqual(detail["completion"]["total"], 4)
        self.assertEqual(detail["completion"]["percent"], 75.0)
        self.assertEqual(detail["completion"]["movies"]["percent"], 100.0)
        self.assertEqual(detail["completion"]["series"]["completed"], 1)
        self.assertEqual(detail["completion"]["series"]["total"], 2)
        self.assertEqual(detail["last_activity"], self.now)
        genres = {row["genre"]: row for row in detail["favorite_genres"]}
        self.assertEqual(genres["Драма"]["titles"], 3)
        self.assertEqual(genres["Драма"]["share"], 75.0)
        decades = {row["decade"]: row for row in detail["favorite_decades"]}
        self.assertEqual(set(decades), {1990, 2000, 2010, 2020})
        self.assertEqual([row["decade"] for row in detail["favorite_decades"]],
                         [2020, 2010, 2000, 1990])

    def test_user_detail_without_plays_has_empty_tastes(self):
        self.store.execute(
            "INSERT INTO users(id,name,updated_at) VALUES(?,?,?)",
            ("u2", "Боб", self.now),
        )
        detail = self.handler._user_detail({"user_id": ["u2"]})
        self.assertEqual(detail["completion"]["percent"], 0.0)
        self.assertEqual(detail["last_activity"], "")
        self.assertEqual(detail["favorite_genres"], [])
        self.assertEqual(detail["favorite_decades"], [])
