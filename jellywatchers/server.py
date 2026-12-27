"""Точка входа."""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import threading
import time
from http.server import ThreadingHTTPServer

from . import __version__
from .api import Handler
from .collector import Collector
from .config import Config
from .db import Store, now_iso
from . import backup, images, people, rules, setup
from .history import (
    discover_items,
    mark_missing_items,
    reconcile_activity,
    sync_catalog,
    sync_jellyfin,
    trim_item_people,
)
from .jellyfin import JellyfinClient
from .sessions import backfill_session_devices, merge_continuations


def make_handler(config: Config, store: Store, on_setup_complete=None):
    class Bound(Handler):
        pass

    Bound.config = config
    Bound.store = store
    if on_setup_complete is not None:
        Bound.on_setup_complete = staticmethod(on_setup_complete)
    return Bound


def _listen_parts(listen: str) -> tuple[str, int]:
    host, sep, port_raw = str(listen).rpartition(":")
    if not sep:
        raise ValueError(f"Неверный LISTEN_ADDR: {listen}")
    return host, int(port_raw)


def _display_host(host: str) -> str:
    return "127.0.0.1" if host in ("", "0.0.0.0") else host


def _setup_url(listen: str) -> str:
    try:
        host, port = _listen_parts(listen)
    except ValueError:
        return "http://127.0.0.1:8080/setup"
    return f"http://{_display_host(host)}:{port}/setup"


def _dashboard_url(listen: str) -> str:
    try:
        host, port = _listen_parts(listen)
    except ValueError:
        return "http://127.0.0.1:8080/"
    return f"http://{_display_host(host)}:{port}/"


def _print_setup_code_cli(regenerate: bool) -> int:
    try:
        config = Config.load(require_key=False)
    except RuntimeError as exc:
        print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
        return 2
    store = Store(os.path.join(config.data_dir, "jellywatchers.db"))
    try:
        if not setup.needs_setup(store):
            print(f"Настройка уже завершена. Дашборд: {_dashboard_url(config.listen)}")
            return 0
        if regenerate:
            code = setup.reset_code(store)
            label = "Новый одноразовый код"
        else:
            code, created = setup.ensure_code(store)
            if not created:
                print(f"Мастер настройки: {_setup_url(config.listen)}")
                print(
                    "Одноразовый код уже выдан. Если он утерян, выполните: "
                    "python3 run.py --regenerate-setup-code"
                )
                return 0
            label = "Одноразовый код"
        print(f"Мастер настройки: {_setup_url(config.listen)}")
        print(f"{label}: {code}")
        return 0
    except setup.SetupCompletedError as exc:
        print(f"Настройка уже завершена: {exc}")
        return 0
    finally:
        store.close()


def run_sync_cycle(store: Store, client: JellyfinClient, config: Config) -> None:
    """Один цикл периодической синхронизации.

    Каждый шаг изолирован: таймаут Jellyfin в одном запросе не должен
    блокировать обновление каталога медиатеки и остальные данные.
    """
    try:
        catalog = sync_catalog(store, client)
        print(
            f"[sync] медиатека: {catalog['movies']} фильмов, "
            f"{catalog['series']} сериалов, {catalog['episodes']} эпизодов",
            flush=True,
        )
    except Exception as exc:
        print(f"[sync] медиатека пропущена: {exc}", flush=True)

    found = {"added": 0}
    try:
        found = discover_items(store, client)
    except Exception as exc:
        print(f"[sync] поиск элементов пропущен: {exc}", flush=True)

    check = {"missing": 0}
    try:
        check = mark_missing_items(store, client)
    except Exception as exc:
        print(f"[sync] проверка медиатеки пропущена: {exc}", flush=True)

    try:
        current = rules.load(store, config)
        people.scan_people(
            store, client, interval_hours=people.scan_interval_hours(store)
        )
    except Exception as exc:
        print(f"[sync] проверка персон пропущена: {exc}", flush=True)

    fixed = {"fixed": 0, "checked": 0}
    merged = {"merged": 0}
    try:
        current = rules.load(store, config)
        fixed = reconcile_activity(
            store, client, complete_ratio=current.complete_ratio
        )
        merged = merge_continuations(
            store, current.merge_gap_seconds, current.complete_ratio
        )
    except Exception as exc:
        print(f"[sync] восстановление времени пропущено: {exc}", flush=True)

    if config is not None and getattr(config, "data_dir", None):
        try:
            current = rules.load(store, config)
            warmed = images.warm(
                config, store, client, ttl_days=current.image_cache_days
            )
            if warmed["saved"]:
                print(
                    f"[sync] кэш постеров обновлён: {warmed['saved']}",
                    flush=True,
                )
        except Exception as exc:
            print(f"[sync] кэш постеров пропущен: {exc}", flush=True)

    print(
        f"[sync] новых элементов {found['added']}, отсутствуют {check['missing']}, "
        f"восстановлено времени {fixed['fixed']} из {fixed['checked']}, "
        f"объединено продолжений {merged['merged']}",
        flush=True,
    )


def _serve_setup(
    config: Config, host: str, port: int, store: Store, stop_requested: threading.Event
) -> bool:
    """Поднять только мастер /setup. True — настройка завершена, нужен перезапуск."""
    code, created = setup.ensure_code(store)
    restart_event = threading.Event()

    def on_setup_complete() -> None:
        time.sleep(0.25)
        restart_event.set()
        server.shutdown()

    server = ThreadingHTTPServer(
        (host, port), make_handler(config, store, on_setup_complete=on_setup_complete)
    )
    server.daemon_threads = True

    def shutdown(*_: object) -> None:
        stop_requested.set()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print(f"JellyWatchersServer {__version__}: первичная настройка", flush=True)
    print(f"Мастер настройки: {_setup_url(config.listen)}", flush=True)
    if created and code:
        print(f"Одноразовый код: {code}", flush=True)
    print(
        "Если код утерян, выполните: python3 run.py --regenerate-setup-code",
        flush=True,
    )
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return restart_event.is_set() and not stop_requested.is_set()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="JellyWatchersServer")
    parser.add_argument("--check", action="store_true", help="проверить Jellyfin и выйти")
    parser.add_argument("--sync-jellyfin", action="store_true", help="импорт истории из Jellyfin API")
    parser.add_argument("--limit", type=int, default=500, help="лимит элементов на пользователя")
    parser.add_argument(
        "--setup-code",
        action="store_true",
        help="показать адрес мастера и одноразовый код настройки и выйти",
    )
    parser.add_argument(
        "--regenerate-setup-code",
        action="store_true",
        help="выпустить новый одноразовый код настройки и выйти",
    )
    args = parser.parse_args(argv)

    if args.setup_code or args.regenerate_setup_code:
        return _print_setup_code_cli(args.regenerate_setup_code)

    stop_requested = threading.Event()

    while True:
        try:
            base_config = Config.load(require_key=False)
        except RuntimeError as exc:
            print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
            return 2
        try:
            host, port = _listen_parts(base_config.listen)
        except ValueError:
            print(f"Неверный LISTEN_ADDR: {base_config.listen}", file=sys.stderr)
            return 2
        store = Store(os.path.join(base_config.data_dir, "jellywatchers.db"))

        if setup.needs_setup(store):
            if args.check or args.sync_jellyfin:
                store.close()
                print(
                    "Сначала завершите первичную настройку через /setup",
                    file=sys.stderr,
                )
                return 2
            try:
                restart = _serve_setup(base_config, host, port, store, stop_requested)
            except OSError as exc:
                print(f"Не удалось запустить мастер настройки: {exc}", file=sys.stderr)
                return 2
            finally:
                store.close()
            if restart and not stop_requested.is_set():
                continue
            return 0

        try:
            config = Config.load(require_key=True)
        except RuntimeError as exc:
            store.close()
            print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
            return 2
        try:
            host, port = _listen_parts(config.listen)
        except ValueError:
            store.close()
            print(f"Неверный LISTEN_ADDR: {config.listen}", file=sys.stderr)
            return 2

        try:
            rule = rules.load(store, config)
            if not store.get_meta("service_started_at"):
                store.set_meta("service_started_at", now_iso())
            store.set_meta("process_started_at", now_iso())
            client = JellyfinClient(
                config.jellyfin_url, config.jellyfin_api_key, config.device_id
            )

            if args.check or args.sync_jellyfin:
                try:
                    if args.check:
                        info = client.info()
                        print(f"Jellyfin {info.get('Version')}: {info.get('ServerName')}")
                        print(f"Пользователей: {len(client.users())}")
                    if args.sync_jellyfin:
                        print(
                            json.dumps(
                                sync_jellyfin(config, store, client, args.limit),
                                ensure_ascii=False,
                            )
                        )
                        print(
                            json.dumps(
                                sync_catalog(store, client, args.limit),
                                ensure_ascii=False,
                            )
                        )
                    return 0
                except Exception as exc:
                    print(f"Ошибка: {exc}", file=sys.stderr)
                    return 1

            try:
                found = discover_items(store, client)
                print(
                    f"Элементы Jellyfin: {found['seen']} просмотренных "
                    f"(новых {found['added']})",
                    flush=True,
                )
            except Exception as exc:
                print(f"Поиск элементов пропущен: {exc}", flush=True)

            try:
                check = mark_missing_items(store, client)
                print(
                    f"Проверка медиатеки: {check['missing']} из {check['checked']} "
                    "элементов отсутствуют",
                    flush=True,
                )
            except Exception as exc:
                print(f"Проверка медиатеки пропущена: {exc}", flush=True)

            try:
                catalog = sync_catalog(store, client)
                print(
                    f"Медиатека: {catalog['movies']} фильмов, {catalog['series']} сериалов, "
                    f"{catalog['episodes']} эпизодов, отсутствуют {catalog['missing']}",
                    flush=True,
                )
            except Exception as exc:
                print(f"Синхронизация медиатеки пропущена: {exc}", flush=True)

            try:
                trimmed = trim_item_people(store, 5)
                if trimmed["removed"]:
                    print(
                        f"Актёры: оставлено по 5 на элемент, удалено лишних {trimmed['removed']}",
                        flush=True,
                    )
            except Exception as exc:
                print(f"Ограничение актёров пропущено: {exc}", flush=True)

            try:
                scanned = people.scan_people(
                    store, client, interval_hours=people.scan_interval_hours(store)
                )
                if scanned:
                    print(f"Проверка персон: {scanned} записей", flush=True)
            except Exception as exc:
                print(f"Проверка персон пропущена: {exc}", flush=True)

            try:
                fixed = reconcile_activity(store, client, complete_ratio=rule.complete_ratio)
                merged = merge_continuations(store, rule.merge_gap_seconds, rule.complete_ratio)
                backfilled = backfill_session_devices(store)
                print(
                    f"Восстановление времени: {fixed['fixed']} из {fixed['checked']}; "
                    f"объединено продолжений: {merged['merged']}; "
                    f"устройств в историю: {backfilled['added']}",
                    flush=True,
                )
            except Exception as exc:
                print(f"Восстановление времени пропущено: {exc}", flush=True)

            try:
                warmed = images.warm(
                    config, store, client, ttl_days=rule.image_cache_days
                )
                print(
                    f"Кэш постеров: {warmed['saved']} новых из {warmed['items']} элементов, "
                    f"{warmed['users']} пользователей и {warmed['people']} актёров",
                    flush=True,
                )
            except Exception as exc:
                print(f"Кэш постеров пропущен: {exc}", flush=True)

            collector = Collector(config, store, client)
            collector.start()

            def sync_loop() -> None:
                stop = threading.Event()
                last_sync = time.monotonic()
                while True:
                    interval = max(1, int(rules.load(store, config).sync_interval_minutes)) * 60
                    remaining = last_sync + interval - time.monotonic()
                    if remaining <= 0:
                        try:
                            run_sync_cycle(store, client, config)
                        except Exception as exc:
                            print(f"[sync] {type(exc).__name__}: {exc}", flush=True)
                        last_sync = time.monotonic()
                        continue
                    if stop.wait(min(remaining, 5)):
                        return

            threading.Thread(target=sync_loop, name="status-sync", daemon=True).start()
            backup.start_scheduler(config, store)
            try:
                server = ThreadingHTTPServer((host, port), make_handler(config, store))
            except OSError as exc:
                collector.stop()
                print(f"Не удалось запустить HTTP-сервер: {exc}", file=sys.stderr)
                return 2
            server.daemon_threads = True

            def shutdown(*_: object) -> None:
                stop_requested.set()
                threading.Thread(target=server.shutdown, daemon=True).start()

            signal.signal(signal.SIGINT, shutdown)
            signal.signal(signal.SIGTERM, shutdown)
            print(f"JellyWatchersServer {__version__}: http://{host}:{port}", flush=True)
            print(
                f"Jellyfin: {config.jellyfin_url} (опрос каждые {config.poll_interval}с)",
                flush=True,
            )
            print(
                f"Синхронизация медиатеки: каждые {rule.sync_interval_minutes} мин",
                flush=True,
            )
            print(f"БД: {os.path.join(config.data_dir, 'jellywatchers.db')}", flush=True)
            try:
                server.serve_forever()
            finally:
                collector.stop()
                server.server_close()
        finally:
            store.close()
        return 0
