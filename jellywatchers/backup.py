"""Периодические резервные копии SQLite."""

from __future__ import annotations

import os
import threading
import time
from datetime import datetime, timedelta, timezone

from .config import Config
from .db import Store, now_iso, parse_iso, utc_now

DEFAULT_INTERVAL_DAYS = 7
DEFAULT_KEEP = 12
CHECK_EVERY_SECONDS = 3600


def backup_dir(config: Config) -> str:
    return os.path.join(config.data_dir, "backups")


def interval_days(store: Store) -> int:
    raw = store.get_meta("backup_interval_days", str(DEFAULT_INTERVAL_DAYS))
    try:
        return max(0, int(raw))
    except ValueError:
        return DEFAULT_INTERVAL_DAYS


def list_backups(config: Config) -> list[dict]:
    folder = backup_dir(config)
    try:
        names = sorted(os.listdir(folder), reverse=True)
    except OSError:
        return []
    result = []
    for name in names:
        if not name.endswith(".db"):
            continue
        path = os.path.join(folder, name)
        try:
            stat = os.stat(path)
        except OSError:
            continue
        result.append(
            {
                "file": name,
                "bytes": stat.st_size,
                "at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                ),
            }
        )
    return result


def _prune(config: Config, keep: int = DEFAULT_KEEP) -> None:
    for entry in list_backups(config)[keep:]:
        try:
            os.remove(os.path.join(backup_dir(config), entry["file"]))
        except OSError:
            pass


def run_backup(config: Config, store: Store, keep: int = DEFAULT_KEEP) -> dict:
    stamp = utc_now().strftime("%Y%m%d-%H%M%S")
    name = f"jellywatchers-{stamp}.db"
    path = os.path.join(backup_dir(config), name)
    store.backup_to(path)
    at = now_iso()
    store.set_meta("last_backup", at)
    _prune(config, keep)
    return {"file": name, "bytes": os.path.getsize(path), "at": at}


def maybe_backup(config: Config, store: Store) -> dict | None:
    days = interval_days(store)
    if days <= 0:
        return None
    last = store.get_meta("last_backup", "")
    if last:
        try:
            if utc_now() - parse_iso(last) < timedelta(days=days):
                return None
        except ValueError:
            pass
    return run_backup(config, store)


def start_scheduler(config: Config, store: Store) -> threading.Thread:
    def loop() -> None:
        while True:
            try:
                made = maybe_backup(config, store)
                if made:
                    print(f"Резервная копия: {made['file']} ({made['bytes']} байт)", flush=True)
            except Exception as exc:  # планировщик не должен падать
                print(f"Резервная копия не создана: {exc}", flush=True)
            time.sleep(CHECK_EVERY_SECONDS)

    thread = threading.Thread(target=loop, name="backup", daemon=True)
    thread.start()
    return thread
