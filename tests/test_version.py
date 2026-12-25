"""Тесты единой версии приложения: пакет, UI, API-клиенты и README."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from jellywatchers import __version__, external_images, i18n
from jellywatchers.api import Handler
from jellywatchers.jellyfin import JellyfinClient
from jellywatchers.web import HTML
from jellywatchers.auth_pages import LOGIN_HTML, SETUP_HTML

ROOT = Path(__file__).resolve().parent.parent


class VersionTest(unittest.TestCase):
    def test_version_is_semver_and_exposed_everywhere(self):
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+$")
        self.assertEqual(Handler.server_version, f"JellyWatchers/{__version__}")
        headers = JellyfinClient("http://127.0.0.1:8096", "key", "device")._headers()
        self.assertIn(f'Version="{__version__}"', headers["Authorization"])
        self.assertIn(f"JellyWatchers/{__version__}", external_images.USER_AGENT)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"version-{__version__}-", readme)
        self.assertRegex(
            readme,
            rf"Текущая стабильная версия в ветке `master` — \*\*{re.escape(__version__)}\*\*",
        )

    def test_version_is_injected_into_all_pages(self):
        for template in (HTML, SETUP_HTML, LOGIN_HTML):
            html = i18n.render_html(template, "en", {
                "lang": "en", "app_version": __version__,
            })
            self.assertIn(f'"app_version": "{__version__}"', html)
            self.assertNotRegex(html, "[А-Яа-яЁё]")
        html = i18n.render_html(HTML, "ru", {
            "lang": "ru", "app_version": __version__,
        })
        self.assertIn('id="appVersion"', html)
        self.assertIn('id="settingsVersion"', html)


if __name__ == "__main__":
    unittest.main()
