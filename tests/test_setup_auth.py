"""Тесты первичной настройки, входа, сессий и установщика."""

from __future__ import annotations

import base64
import http.client
import json
import os
import re
import stat
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from jellywatchers import __version__, auth, i18n, setup
from jellywatchers.auth_pages import LOGIN_HTML, SETUP_HTML
from jellywatchers.config import Config
from jellywatchers.db import Store
from jellywatchers.i18n import ERRORS_EN
from jellywatchers.jellyfin import JellyfinError
from jellywatchers.server import make_handler

ROOT = Path(__file__).resolve().parent.parent


class FakeJellyfinClient:
    instances: list["FakeJellyfinClient"] = []

    def __init__(self, base_url, api_key, device_id="test-device", timeout=10):
        self.base_url = base_url
        self.api_key = api_key
        self.device_id = device_id
        self.timeout = timeout
        FakeJellyfinClient.instances.append(self)

    def authenticate(self, username, password):
        if password == "wrong-jellyfin-password":
            raise JellyfinError("Неверный логин или пароль Jellyfin")
        return "jellyfin-login-token"

    def info(self):
        return {"ServerName": "TestJellyfin", "Version": "10.9.0"}

    def get(self, path, params=None):
        if path == "/System/Configuration":
            return {"UICulture": "ru-RU"}
        return {}

    def get_bytes(self, path, params=None):
        return None


def http_call(port, method, path, body=None, headers=None, cookie=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    request_headers = {"Connection": "close"}
    if headers:
        request_headers.update(headers)
    if cookie:
        request_headers["Cookie"] = cookie
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
        request_headers["Content-Length"] = str(len(data))
    connection.request(method, path, body=data, headers=request_headers)
    response = connection.getresponse()
    raw = response.read()
    content_type = response.getheader("Content-Type") or ""
    parsed = None
    if "application/json" in content_type and raw:
        parsed = json.loads(raw.decode("utf-8"))
    result = {
        "status": response.status,
        "raw": raw,
        "json": parsed,
        "location": response.getheader("Location"),
        "set_cookie": response.getheader("Set-Cookie"),
        "www_authenticate": response.getheader("WWW-Authenticate"),
        "content_type": content_type,
    }
    connection.close()
    return result


def cookie_pair(set_cookie):
    return (set_cookie or "").split(";", 1)[0]


class ConfigLoadTest(unittest.TestCase):
    def test_file_values_and_env_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            file_data = {
                "jellyfin_url": "http://file-jf:8096/",
                "jellyfin_api_key": "file-key",
                "jellyfin_public_url": "http://file-public:8096/",
                "listen": "127.0.0.1:8091",
                "poll_interval": 20,
                "external_images": False,
                "tmdb_api_key": "file-tmdb",
                "tvdb_api_key": "file-tvdb",
                "tvdb_pin": "file-pin",
                "device_id": "file-device",
            }
            with open(os.path.join(tmp, "config.json"), "w", encoding="utf-8") as fh:
                json.dump(file_data, fh)

            with mock.patch.dict(os.environ, {"DATA_DIR": tmp}, clear=True):
                cfg = Config.load()
            self.assertEqual(cfg.data_dir, os.path.abspath(tmp))
            self.assertEqual(cfg.jellyfin_url, "http://file-jf:8096")
            self.assertEqual(cfg.jellyfin_api_key, "file-key")
            self.assertEqual(cfg.jellyfin_public_url, "http://file-public:8096")
            self.assertEqual(cfg.listen, "127.0.0.1:8091")
            self.assertEqual(cfg.poll_interval, 20)
            self.assertEqual(cfg.stale_after, 60)
            self.assertEqual(cfg.device_id, "file-device")
            self.assertEqual(cfg.tmdb_api_key, "file-tmdb")
            self.assertEqual(cfg.tvdb_api_key, "file-tvdb")
            self.assertEqual(cfg.tvdb_pin, "file-pin")
            self.assertFalse(cfg.external_images)

            env = {
                "DATA_DIR": tmp,
                "JELLYFIN_URL": "http://env-jf:8096/",
                "JELLYFIN_API_KEY": "env-key",
                "LISTEN_ADDR": "0.0.0.0:9099",
                "EXTERNAL_IMAGES": "1",
                "TMDB_API_KEY": "   ",
                "POLL_INTERVAL": "7",
            }
            with mock.patch.dict(os.environ, env, clear=True):
                cfg = Config.load()
            self.assertEqual(cfg.jellyfin_url, "http://env-jf:8096")
            self.assertEqual(cfg.jellyfin_api_key, "env-key")
            self.assertEqual(cfg.listen, "0.0.0.0:9099")
            self.assertTrue(cfg.external_images)
            self.assertEqual(cfg.tmdb_api_key, "file-tmdb")
            self.assertEqual(cfg.poll_interval, 7)
            self.assertEqual(cfg.stale_after, 30)

    def test_require_key_and_invalid_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"DATA_DIR": tmp}, clear=True):
                with self.assertRaises(RuntimeError) as ctx:
                    Config.load()
                self.assertIn("JELLYFIN_API_KEY", str(ctx.exception))
                cfg = Config.load(require_key=False)
                self.assertEqual(cfg.jellyfin_api_key, "")
                self.assertEqual(cfg.jellyfin_url, "http://127.0.0.1:8096")

            with open(os.path.join(tmp, "config.json"), "w", encoding="utf-8") as fh:
                fh.write("{not json")
            with mock.patch.dict(os.environ, {"DATA_DIR": tmp}, clear=True):
                with self.assertRaises(RuntimeError):
                    Config.load(require_key=False)

            with open(os.path.join(tmp, "config.json"), "w", encoding="utf-8") as fh:
                json.dump({"jellyfin_url": "ftp://bad", "jellyfin_api_key": "k"}, fh)
            with mock.patch.dict(os.environ, {"DATA_DIR": tmp}, clear=True):
                with self.assertRaises(RuntimeError):
                    Config.load()


class SetupUnitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(os.path.join(self.tmp.name, "jw.db"))
        self.addCleanup(self.store.close)
        FakeJellyfinClient.instances.clear()

    def test_one_time_code_is_hashed_normalized_and_resettable(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertTrue(setup.needs_setup(self.store))
            code, created = setup.ensure_code(self.store)
            self.assertTrue(created)
            self.assertRegex(code, r"^[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}$")
            stored = self.store.get_meta(setup.META_CODE_HASH)
            self.assertNotIn(code.replace("-", ""), stored)
            self.assertTrue(stored.startswith("pbkdf2_sha256$"))
            self.assertEqual(setup.ensure_code(self.store), (None, False))
            self.assertFalse(setup.verify_code(self.store, "0000-0000-0000"))
            self.assertTrue(setup.verify_code(self.store, code.lower()))
            self.assertTrue(setup.verify_code(self.store, code.replace("-", " ")))

            token = setup.new_setup_cookie(self.store)
            self.assertTrue(setup.authorized(self.store, f"a=b; jw_setup={token}"))
            self.assertFalse(setup.authorized(self.store, "jw_setup=wrong"))
            self.assertFalse(setup.authorized(self.store, ""))
            self.assertIn("HttpOnly", setup.setup_cookie_header(token))

            new_code = setup.reset_code(self.store)
            self.assertNotEqual(new_code, code)
            self.assertFalse(setup.verify_code(self.store, code))
            self.assertTrue(setup.verify_code(self.store, new_code))
            self.assertFalse(setup.authorized(self.store, f"jw_setup={token}"))

            with mock.patch.dict(os.environ, {"JELLYFIN_API_KEY": "legacy-key"}):
                self.assertFalse(setup.needs_setup(self.store))

    def test_connection_login_returns_token_but_complete_stores_it(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch.object(setup, "JellyfinClient", FakeJellyfinClient):
                result = setup.test_connection({
                    "jellyfin_url": "http://jellyfin.local:8096/",
                    "username": "admin",
                    "password": "secret",
                })
                self.assertTrue(result["ok"])
                self.assertEqual(result["jellyfin_url"], "http://jellyfin.local:8096")
                self.assertEqual(result["server_name"], "TestJellyfin")
                self.assertEqual(result["access_token"], "jellyfin-login-token")

                cfg = Config.load(self.tmp.name, require_key=False)
                completed = setup.complete(self.store, {
                    "jellyfin_url": "http://jellyfin.local:8096",
                    "username": "admin",
                    "password": "secret",
                    "listen": "127.0.0.1:8123",
                    "auth_enabled": True,
                    "auth_user": "alice",
                    "auth_pass": "alice-secret",
                    "sync_interval_minutes": 25,
                    "external_images": False,
                }, cfg)
            path = os.path.join(self.tmp.name, "config.json")
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
            with open(path, "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            self.assertEqual(saved["jellyfin_api_key"], "jellyfin-login-token")
            self.assertEqual(saved["listen"], "127.0.0.1:8123")
            self.assertFalse(saved["external_images"])
            self.assertEqual(saved["poll_interval"], 10)
            self.assertTrue(completed["ok"])
            self.assertTrue(completed["auth_enabled"])
            self.assertEqual(self.store.get_meta(setup.META_COMPLETE), "1")
            self.assertEqual(self.store.get_meta(setup.META_CODE_HASH), "")
            self.assertEqual(self.store.get_meta("rules_sync_interval_minutes"), "25")
            self.assertTrue(auth.verify_credentials(self.store, "alice", "alice-secret"))
            self.assertEqual(self.store.get_meta(i18n.META_LANG), "ru")
            self.assertFalse(setup.needs_setup(self.store))
            with self.assertRaises(setup.SetupCompletedError):
                setup.complete(self.store, {"jellyfin_url": "http://jellyfin.local:8096",
                                            "api_key": "x"}, cfg)
            self.assertEqual(setup.state(self.store, cfg)["auth_user"], "alice")
            self.assertTrue(setup.state(self.store, cfg)["completed"] is False)

    def test_connection_errors(self):
        with mock.patch.object(setup, "JellyfinClient", FakeJellyfinClient):
            with self.assertRaises(ValueError):
                setup.test_connection({"jellyfin_url": "ftp://bad", "api_key": "k"})
            with self.assertRaises(ValueError):
                setup.test_connection({"jellyfin_url": "http://jf:8096"})
            with self.assertRaises(JellyfinError):
                setup.test_connection({
                    "jellyfin_url": "http://jf:8096",
                    "username": "admin",
                    "password": "wrong-jellyfin-password",
                })
            with self.assertRaises(ValueError):
                setup.parse_listen("192.168.0.1:8080")
            with self.assertRaises(ValueError):
                setup.parse_listen("127.0.0.1:70000")
            with self.assertRaises(ValueError):
                setup.parse_listen("127.0.0.1:abc")


class AuthUnitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(os.path.join(self.tmp.name, "jw.db"))
        self.addCleanup(self.store.close)

    def test_hash_and_verify(self):
        first = auth.hash_password("secret-1")
        second = auth.hash_password("secret-1")
        self.assertNotEqual(first, second)
        self.assertNotIn("secret-1", first)
        self.assertTrue(auth.verify_password("secret-1", first))
        self.assertFalse(auth.verify_password("secret-2", first))
        self.assertFalse(auth.verify_password("secret-1", "broken"))
        self.assertFalse(auth.verify_password("secret-1", "pbkdf2_sha256$x$y$z"))

    def test_configure_sessions_and_password_change(self):
        with self.assertRaises(ValueError):
            auth.configure(self.store, True)
        with self.assertRaises(ValueError):
            auth.configure(self.store, True, "alice", "123")
        auth.configure(self.store, True, "alice", "alice-1")
        self.assertTrue(auth.is_enabled(self.store))
        self.assertEqual(auth.configured_user(self.store), "alice")
        self.assertTrue(auth.verify_credentials(self.store, "alice", "alice-1"))
        self.assertFalse(auth.verify_credentials(self.store, "bob", "alice-1"))

        one = auth.create_session(self.store, "alice")
        two = auth.create_session(self.store, "bob")
        self.assertEqual(auth.session_user(self.store, f"jw_session={one}"), "alice")
        self.assertEqual(auth.session_user(self.store, f"x=1; jw_session={two}"), "bob")
        self.assertIsNone(auth.session_user(self.store, "jw_session=unknown"))

        with self.assertRaises(ValueError) as ctx:
            auth.change_password(self.store, "wrong", "alice-2")
        self.assertIn("текущий", str(ctx.exception))
        self.assertEqual(auth.session_user(self.store, f"jw_session={one}"), "alice")
        with self.assertRaises(ValueError):
            auth.change_password(self.store, "alice-1", "123")
        auth.change_password(self.store, "alice-1", "alice-2")
        self.assertIsNone(auth.session_user(self.store, f"jw_session={one}"))
        self.assertIsNone(auth.session_user(self.store, f"jw_session={two}"))
        self.assertFalse(auth.verify_credentials(self.store, "alice", "alice-1"))
        self.assertTrue(auth.verify_credentials(self.store, "alice", "alice-2"))

        token = auth.create_session(self.store, "alice")
        auth.destroy_session(self.store, f"jw_session={token}")
        self.assertIsNone(auth.session_user(self.store, f"jw_session={token}"))
        token = auth.create_session(self.store, "alice")
        self.assertIn("HttpOnly", auth.session_cookie(token))
        self.assertIn("Max-Age=0", auth.clear_session_cookie())
        auth.configure(self.store, False)
        self.assertFalse(auth.is_enabled(self.store))
        self.assertIsNone(auth.session_user(self.store, f"jw_session={token}"))
        with self.assertRaises(ValueError):
            auth.change_password(self.store, "alice-2", "alice-3")

    def test_expired_session_is_rejected(self):
        auth.configure(self.store, True, "alice", "alice-1")
        token = auth.create_session(self.store, "alice")
        self.store.execute(
            "UPDATE auth_sessions SET expires_at = ?",
            ("2000-01-01T00:00:00+00:00",),
        )
        self.assertIsNone(auth.session_user(self.store, f"jw_session={token}"))
        row = self.store.one("SELECT COUNT(*) AS n FROM auth_sessions")
        self.assertEqual(row["n"], 0)


class EnglishAuthPagesTest(unittest.TestCase):
    def test_setup_and_login_pages_have_no_cyrillic_in_english(self):
        context = {
            "lang": "en",
            "selected": "en",
            "status": "Selected manually: English",
            "setup": {
                "verified": False,
                "jellyfin_url": "http://127.0.0.1:8096",
                "listen_host": "127.0.0.1",
                "listen_port": 8080,
                "auth_enabled": False,
            },
            "auth": {"enabled": False, "authenticated": True, "user": None},
        }
        for template in (SETUP_HTML, LOGIN_HTML):
            html = i18n.render_html(template, "en", context)
            self.assertIn('<html lang="en">', html)
            self.assertIn("window.JW_I18N=", html)
            self.assertNotRegex(html, "[А-Яа-яЁё]")

    def test_inline_handlers_are_exposed_globally(self):
        for template, export_pattern in (
            (SETUP_HTML, r"Object\.assign\(window,\{([^}]*)\}\)"),
            (LOGIN_HTML, r"window\.setLanguage=setLanguage"),
        ):
            handlers = set(re.findall(
                r'on(?:click|change)="([A-Za-z_$][\w$]*)\(', template
            ))
            self.assertTrue(handlers)
            if export_pattern.startswith("Object"):
                exports = set(re.findall(
                    r"[A-Za-z_$][\w$]*", re.search(export_pattern, template).group(1)
                ))
                self.assertTrue(handlers <= exports, handlers - exports)
            else:
                self.assertRegex(template, export_pattern)

    def test_new_error_codes_are_translated(self):
        for code in (
            "setup_required", "setup_completed", "setup_code_invalid", "setup_locked",
            "setup_invalid", "setup_connection_failed", "port_in_use", "auth_disabled",
            "invalid_credentials", "auth_required", "invalid_current_password",
            "password_too_short", "password_change_failed",
        ):
            self.assertIn(code, ERRORS_EN)
            self.assertNotRegex(ERRORS_EN[code], "[А-Яа-яЁё]")


class HttpIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(os.path.join(self.tmp.name, "jw.db"))
        self.addCleanup(self.store.close)
        self.env_patch = mock.patch.dict(os.environ, {}, clear=False)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        for name in ("JELLYFIN_API_KEY", "DATA_DIR", "DASH_USER", "DASH_PASS"):
            os.environ.pop(name, None)
        self.server = None
        self.thread = None

    def tearDown(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
        if self.thread is not None:
            self.thread.join(timeout=3)
            self.thread = None

    def _start(self, config, callback=None):
        self.server = __import__("http.server", fromlist=["ThreadingHTTPServer"]).ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(config, self.store, callback)
        )
        self.server.daemon_threads = True
        port = self.server.server_address[1]
        from dataclasses import replace
        bound_config = replace(config, listen=f"127.0.0.1:{port}")
        self.server.RequestHandlerClass.config = bound_config
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return port, bound_config

    def _base_config(self, **overrides):
        values = dict(
            jellyfin_url="http://127.0.0.1:8096",
            jellyfin_api_key="",
            listen="127.0.0.1:8080",
            data_dir=self.tmp.name,
            poll_interval=10,
            stale_after=30,
            merge_gap_seconds=900,
            min_play_seconds=5,
            dash_user=None,
            dash_pass=None,
            device_id="test-device",
        )
        values.update(overrides)
        return Config(**values)

    def test_full_setup_login_password_and_logout_flow(self):
        with mock.patch.object(setup, "JellyfinClient", FakeJellyfinClient):
            cfg = self._base_config()
            restart_event = threading.Event()
            port, cfg = self._start(cfg, restart_event.set)

            # До настройки доступны только /setup, /api/setup/* и /api/health.
            self.assertEqual(http_call(port, "GET", "/")["location"], "/setup")
            self.assertEqual(http_call(port, "GET", "/login")["location"], "/setup")
            self.assertEqual(http_call(port, "GET", "/actors")["status"], 302)
            live = http_call(port, "GET", "/api/live")
            self.assertEqual(live["status"], 409)
            self.assertEqual(live["json"]["error_code"], "setup_required")
            health = http_call(port, "GET", "/api/health")
            self.assertEqual(health["status"], 200)
            self.assertTrue(health["json"]["ok"])
            self.assertEqual(health["json"]["version"], __version__)
            page = http_call(port, "GET", "/setup", headers={"Cookie": "jw_lang=ru"})
            self.assertEqual(page["status"], 200)
            self.assertIn("Подтвердите код настройки", page["raw"].decode("utf-8"))
            self.assertIn(f'"app_version": "{__version__}"', page["raw"].decode("utf-8"))
            state = http_call(port, "GET", "/api/setup/state")
            self.assertEqual(state["status"], 200)
            self.assertFalse(state["json"]["verified"])
            self.assertFalse(state["json"]["has_jellyfin_key"])
            self.assertNotIn("api_key", state["json"])

            # Без подтверждённого кода мастер закрыт.
            code = setup.set_code(self.store)
            bad = http_call(port, "POST", "/api/setup/verify", {"code": "0000-0000-0000"})
            self.assertEqual(bad["status"], 400)
            self.assertEqual(bad["json"]["error_code"], "setup_code_invalid")
            locked = http_call(port, "POST", "/api/setup/test-connection", {
                "jellyfin_url": "http://jellyfin.local:8096", "api_key": "key",
            })
            self.assertEqual(locked["status"], 403)
            self.assertEqual(locked["json"]["error_code"], "setup_locked")
            locked = http_call(port, "POST", "/api/setup/complete", {
                "jellyfin_url": "http://jellyfin.local:8096", "api_key": "key",
            })
            self.assertEqual(locked["status"], 403)

            verified = http_call(port, "POST", "/api/setup/verify", {
                "code": code.lower().replace("-", " "),
            })
            self.assertEqual(verified["status"], 200)
            self.assertTrue(verified["json"]["ok"])
            setup_cookie = cookie_pair(verified["set_cookie"])
            self.assertTrue(setup_cookie.startswith("jw_setup="))
            self.assertIn("HttpOnly", verified["set_cookie"])
            state = http_call(port, "GET", "/api/setup/state", cookie=setup_cookie)
            self.assertTrue(state["json"]["verified"])

            # Проверка подключения по API-ключу и по логину/паролю.
            test_key = http_call(port, "POST", "/api/setup/test-connection", {
                "jellyfin_url": "http://jellyfin.local:8096/", "api_key": "secret-key",
            }, cookie=setup_cookie)
            self.assertEqual(test_key["status"], 200)
            self.assertEqual(test_key["json"]["server_name"], "TestJellyfin")
            self.assertEqual(test_key["json"]["version"], "10.9.0")
            self.assertNotIn("access_token", test_key["json"])
            test_login = http_call(port, "POST", "/api/setup/test-connection", {
                "jellyfin_url": "http://jellyfin.local:8096",
                "username": "admin", "password": "secret",
            }, cookie=setup_cookie)
            self.assertEqual(test_login["status"], 200)
            self.assertNotIn("access_token", test_login["json"])

            failed_login = http_call(port, "POST", "/api/setup/test-connection", {
                "jellyfin_url": "http://jellyfin.local:8096",
                "username": "admin", "password": "wrong-jellyfin-password",
            }, cookie=setup_cookie)
            self.assertEqual(failed_login["status"], 400)
            self.assertEqual(failed_login["json"]["error_code"], "setup_connection_failed")

            complete = http_call(port, "POST", "/api/setup/complete", {
                "jellyfin_url": "http://jellyfin.local:8096",
                "api_key": "secret-key",
                "jellyfin_public_url": "http://192.168.0.50:8096",
                "listen": f"127.0.0.1:{port}",
                "auth_enabled": True,
                "auth_user": "alice",
                "auth_pass": "alice-secret",
                "sync_interval_minutes": 30,
                "external_images": False,
                "tmdb_api_key": "tmdb-key",
                "tvdb_api_key": "tvdb-key",
                "tvdb_pin": "1234",
            }, cookie=setup_cookie)
            self.assertEqual(complete["status"], 200, complete["raw"])
            self.assertTrue(complete["json"]["ok"])
            self.assertTrue(complete["json"]["restart"])
            self.assertEqual(complete["json"]["listen"], f"127.0.0.1:{port}")
            self.assertTrue(complete["json"]["auth_enabled"])
            self.assertTrue(restart_event.wait(2), "callback завершения настройки не вызван")

            with open(os.path.join(self.tmp.name, "config.json"), "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            self.assertEqual(stat.S_IMODE(os.stat(os.path.join(self.tmp.name, "config.json")).st_mode), 0o600)
            self.assertEqual(saved["jellyfin_url"], "http://jellyfin.local:8096")
            self.assertEqual(saved["jellyfin_api_key"], "secret-key")
            self.assertEqual(saved["jellyfin_public_url"], "http://192.168.0.50:8096")
            self.assertEqual(saved["listen"], f"127.0.0.1:{port}")
            self.assertFalse(saved["external_images"])
            self.assertEqual(saved["tmdb_api_key"], "tmdb-key")
            self.assertEqual(saved["tvdb_api_key"], "tvdb-key")
            self.assertEqual(saved["tvdb_pin"], "1234")
            self.assertEqual(self.store.get_meta("rules_sync_interval_minutes"), "30")
            self.assertTrue(auth.verify_credentials(self.store, "alice", "alice-secret"))

            # Повторный мастер после завершения закрыт.
            self.assertEqual(http_call(port, "GET", "/setup")["status"], 404)
            self.assertEqual(http_call(port, "GET", "/api/setup/state")["status"], 404)
            repeated = http_call(port, "POST", "/api/setup/complete", {"jellyfin_url": "http://x:1"})
            self.assertEqual(repeated["status"], 404)
            self.assertEqual(repeated["json"]["error_code"], "setup_completed")

            # Включён вход: страницы ведут на /login, API отвечают 401.
            root = http_call(port, "GET", "/")
            self.assertEqual(root["status"], 302)
            self.assertEqual(root["location"], "/login")
            live = http_call(port, "GET", "/api/live")
            self.assertEqual(live["status"], 401)
            self.assertEqual(live["json"]["error_code"], "auth_required")
            login_page = http_call(port, "GET", "/login")
            self.assertEqual(login_page["status"], 200)
            login_html = login_page["raw"].decode("utf-8")
            self.assertIn(f'"app_version": "{__version__}"', login_html)
            self.assertIn("window.JW_I18N=", login_html)
            auth_state = http_call(port, "GET", "/api/auth/state")
            self.assertEqual(auth_state["json"], {
                "enabled": True, "authenticated": False, "user": None,
                "legacy": False, "session": False,
            })
            self.assertEqual(http_call(port, "GET", "/api/health")["status"], 200)

            wrong = http_call(port, "POST", "/api/login", {"username": "alice", "password": "bad"})
            self.assertEqual(wrong["status"], 401)
            self.assertEqual(wrong["json"]["error_code"], "invalid_credentials")
            login = http_call(port, "POST", "/api/login", {
                "username": "alice", "password": "alice-secret",
            })
            self.assertEqual(login["status"], 200)
            self.assertTrue(login["json"]["ok"])
            session_cookie = cookie_pair(login["set_cookie"])
            self.assertTrue(session_cookie.startswith("jw_session="))
            self.assertIn("HttpOnly", login["set_cookie"])
            page = http_call(port, "GET", "/", cookie=session_cookie)
            self.assertEqual(page["status"], 200)
            page_html = page["raw"].decode("utf-8")
            self.assertIn(f'"app_version": "{__version__}"', page_html)
            self.assertIn('id="appVersion"', page_html)
            self.assertIn('id="settingsVersion"', page_html)
            state = http_call(port, "GET", "/api/auth/state", cookie=session_cookie)["json"]
            self.assertTrue(state["authenticated"])
            self.assertEqual(state["user"], "alice")
            self.assertTrue(state["session"])
            self.assertEqual(http_call(port, "GET", "/login", cookie=session_cookie)["location"], "/")

            # Смена пароля: проверки, инвалидация сессий, повторный вход.
            no_cookie = http_call(port, "POST", "/api/auth/password", {
                "current_password": "alice-secret", "new_password": "alice-new",
            })
            self.assertEqual(no_cookie["status"], 401)
            bad_current = http_call(port, "POST", "/api/auth/password", {
                "current_password": "wrong", "new_password": "alice-new",
            }, cookie=session_cookie)
            self.assertEqual(bad_current["status"], 400)
            self.assertEqual(bad_current["json"]["error_code"], "invalid_current_password")
            short = http_call(port, "POST", "/api/auth/password", {
                "current_password": "alice-secret", "new_password": "123",
            }, cookie=session_cookie)
            self.assertEqual(short["status"], 400)
            self.assertEqual(short["json"]["error_code"], "password_too_short")
            changed = http_call(port, "POST", "/api/auth/password", {
                "current_password": "alice-secret", "new_password": "alice-new",
            }, cookie=session_cookie)
            self.assertEqual(changed["status"], 200)
            self.assertTrue(changed["json"]["relogin"])
            self.assertIn("Max-Age=0", changed["set_cookie"])
            self.assertEqual(http_call(port, "GET", "/api/live", cookie=session_cookie)["status"], 401)
            self.assertEqual(http_call(port, "POST", "/api/login", {
                "username": "alice", "password": "alice-secret",
            })["status"], 401)
            login_new = http_call(port, "POST", "/api/login", {
                "username": "alice", "password": "alice-new",
            })
            self.assertEqual(login_new["status"], 200)
            new_cookie = cookie_pair(login_new["set_cookie"])
            logout = http_call(port, "POST", "/api/logout", {}, cookie=new_cookie)
            self.assertEqual(logout["status"], 200)
            self.assertIn("Max-Age=0", logout["set_cookie"])
            self.assertEqual(http_call(port, "GET", "/api/live", cookie=new_cookie)["status"], 401)

    def test_legacy_env_basic_auth_keeps_challenge(self):
        self.store.set_meta(setup.META_COMPLETE, "1")
        cfg = self._base_config(
            jellyfin_api_key="key", dash_user="admin", dash_pass="pw",
        )
        port, _ = self._start(cfg)

        root = http_call(port, "GET", "/")
        self.assertEqual(root["status"], 401)
        self.assertIn('Basic realm="JellyWatchers"', root["www_authenticate"] or "")
        self.assertEqual(root["raw"], b"")
        live = http_call(port, "GET", "/api/live")
        self.assertEqual(live["status"], 401)
        self.assertIn("Basic realm", live["www_authenticate"] or "")
        self.assertEqual(http_call(port, "GET", "/api/health")["status"], 200)

        bad = "Basic " + base64.b64encode(b"admin:wrong").decode("ascii")
        self.assertEqual(http_call(port, "GET", "/", headers={"Authorization": bad})["status"], 401)
        good = "Basic " + base64.b64encode(b"admin:pw").decode("ascii")
        page = http_call(port, "GET", "/", headers={"Authorization": good})
        self.assertEqual(page["status"], 200)
        self.assertIn(b"JellyWatchers", page["raw"])
        state = http_call(port, "GET", "/api/auth/state", headers={"Authorization": good})["json"]
        self.assertFalse(state["enabled"])
        self.assertTrue(state["legacy"])
        self.assertTrue(state["authenticated"])
        self.assertEqual(state["user"], "admin")
        self.assertEqual(http_call(port, "GET", "/setup", headers={"Authorization": good})["status"], 404)
        login_page = http_call(port, "GET", "/login", headers={"Authorization": good})
        self.assertEqual(login_page["status"], 302)
        self.assertEqual(login_page["location"], "/")


class InstallScriptTest(unittest.TestCase):
    def _run(self, args, env_home):
        env = dict(os.environ)
        env["HOME"] = env_home
        env["JW_INSTALL_HEALTH_TIMEOUT"] = "2"
        return subprocess.run(
            ["bash", str(ROOT / "deploy" / "install.sh")] + args,
            cwd=str(ROOT), env=env, text=True, capture_output=True, timeout=60,
        )

    def test_dry_run_creates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = os.path.join(tmp, "home")
            target = os.path.join(tmp, "not-created", "app")
            data = os.path.join(tmp, "not-created", "data")
            result = self._run([
                "--dry-run", "--no-systemd", "--yes", "--dir", target,
                "--data-dir", data, "--listen", "127.0.0.1:18097",
                "--jellyfin-url", "http://127.0.0.1:8096",
                "--config", os.path.join(tmp, "jw.env"),
            ], home)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertFalse(os.path.exists(os.path.join(tmp, "not-created")))
            self.assertIn("/setup", result.stdout)

    def test_install_is_idempotent_and_preserves_existing_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = os.path.join(tmp, "home")
            os.makedirs(home)
            target = os.path.join(tmp, "app")
            data = os.path.join(tmp, "data")
            env_file = os.path.join(tmp, "jw.env")
            args = [
                "--no-systemd", "--yes", "--dir", target, "--data-dir", data,
                "--config", env_file, "--listen", "127.0.0.1:18098",
                "--jellyfin-url", "http://jellyfin.test:8096",
                "--jellyfin-api-key", "first-key",
            ]
            first = self._run(args, home)
            self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
            self.assertTrue(os.path.exists(os.path.join(target, "run.py")))
            self.assertTrue(os.path.exists(os.path.join(target, "jellywatchers", "server.py")))
            self.assertFalse(os.path.exists(os.path.join(target, "ROADMAP.md")))
            self.assertTrue(os.path.exists(os.path.join(data, "jellywatchers.db")))
            config_path = os.path.join(data, "config.json")
            self.assertEqual(stat.S_IMODE(os.stat(config_path).st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(os.stat(env_file).st_mode), 0o600)
            with open(config_path, "r", encoding="utf-8") as fh:
                config_text = fh.read()
            config_data = json.loads(config_text)
            self.assertEqual(config_data["jellyfin_url"], "http://jellyfin.test:8096")
            self.assertEqual(config_data["jellyfin_api_key"], "first-key")
            self.assertEqual(config_data["listen"], "127.0.0.1:18098")
            with open(env_file, "r", encoding="utf-8") as fh:
                env_text = fh.read()
            self.assertIn("DATA_DIR=", env_text)
            self.assertIn(data, env_text)
            self.assertIn("/setup", first.stdout)
            self.assertIn("Одноразовый код:", first.stdout)

            # Повторный запуск с другими параметрами не перезаписывает config.json/БД/env.
            import sqlite3
            connection = sqlite3.connect(os.path.join(data, "jellywatchers.db"))
            try:
                connection.execute("INSERT OR REPLACE INTO meta(key, value) VALUES('probe', 'kept')")
                connection.commit()
            finally:
                connection.close()
            second = self._run([
                "--no-systemd", "--yes", "--dir", target, "--data-dir", data,
                "--config", env_file, "--listen", "127.0.0.1:18099",
                "--jellyfin-url", "http://other.test:8096",
                "--jellyfin-api-key", "second-key",
            ], home)
            self.assertEqual(second.returncode, 0, second.stderr + second.stdout)
            with open(config_path, "r", encoding="utf-8") as fh:
                self.assertEqual(fh.read(), config_text)
            self.assertIn("127.0.0.1:18098", second.stdout)
            connection = sqlite3.connect(os.path.join(data, "jellywatchers.db"))
            try:
                row = connection.execute("SELECT value FROM meta WHERE key='probe'").fetchone()
            finally:
                connection.close()
            self.assertEqual(row[0], "kept")
            self.assertIn("/setup", second.stdout)
            self.assertIn("Одноразовый код:", second.stdout)

            # Явный --force-config обновляет сохранённые параметры.
            forced = self._run([
                "--no-systemd", "--yes", "--force-config", "--dir", target,
                "--data-dir", data, "--config", env_file,
                "--listen", "127.0.0.1:18099",
                "--jellyfin-url", "http://other.test:8096",
                "--jellyfin-api-key", "second-key",
            ], home)
            self.assertEqual(forced.returncode, 0, forced.stderr + forced.stdout)
            with open(config_path, "r", encoding="utf-8") as fh:
                updated = json.load(fh)
            self.assertEqual(updated["listen"], "127.0.0.1:18099")
            self.assertEqual(updated["jellyfin_api_key"], "second-key")


if __name__ == "__main__":
    unittest.main()
