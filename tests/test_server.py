"""Тесты периодической синхронизации сервера."""

import tempfile
import unittest
from unittest import mock

from jellywatchers import server
from jellywatchers.db import Store


class SyncCycleTest(unittest.TestCase):
    def test_catalog_sync_runs_when_discovery_times_out(self):
        store = Store(tempfile.mktemp(suffix=".db"))
        self.addCleanup(store.close)
        current = mock.Mock(complete_ratio=0.9, merge_gap_seconds=900)
        with (
            mock.patch.object(
                server, "discover_items", side_effect=RuntimeError("timed out")
            ),
            mock.patch.object(
                server,
                "mark_missing_items",
                return_value={"missing": 0, "checked": 0},
            ),
            mock.patch.object(
                server,
                "sync_catalog",
                return_value={
                    "movies": 1,
                    "series": 0,
                    "episodes": 0,
                    "missing": 0,
                },
            ) as catalog,
            mock.patch.object(server.rules, "load", return_value=current),
            mock.patch.object(server.people, "scan_interval_hours", return_value=24),
            mock.patch.object(server.people, "scan_people", return_value=0),
            mock.patch.object(
                server,
                "reconcile_activity",
                return_value={"fixed": 0, "checked": 0},
            ),
            mock.patch.object(
                server, "merge_continuations", return_value={"merged": 0}
            ),
        ):
            server.run_sync_cycle(store, object(), None)
        catalog.assert_called_once()


if __name__ == "__main__":
    unittest.main()
