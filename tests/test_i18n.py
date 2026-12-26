"""Тесты локализации: определение языка, кэш Jellyfin и перевод интерфейса."""

import json
import re
import tempfile
import unittest

from jellywatchers import i18n
from jellywatchers.db import Store, iso, utc_now
from jellywatchers.i18n_en import EN_PHRASES
from jellywatchers.web import HTML


class FakeLanguageClient:
    def __init__(self, config=None, error=None):
        self.config = config
        self.error = error

    def get(self, path, params=None):
        if self.error:
            raise self.error
        if path == "/System/Configuration":
            return self.config if self.config is not None else {}
        return {}


class I18nTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(tempfile.mktemp(suffix=".db"))

    def tearDown(self):
        self.store.close()

    def _cache_jellyfin(self, raw, lang=None):
        self.store.set_meta(i18n.META_RAW, raw)
        self.store.set_meta(i18n.META_LANG, lang or i18n.normalize_lang(raw))
        self.store.set_meta(i18n.META_SYNCED, iso(utc_now()))

    def test_catalog_has_no_cyrillic_values(self):
        self.assertGreater(len(EN_PHRASES), 400)
        for source, value in EN_PHRASES.items():
            self.assertTrue(source, "пустой ключ перевода")
            self.assertNotRegex(value, "[А-Яа-яЁё]", source)

    def test_english_html_has_no_cyrillic_and_has_lang_and_context(self):
        html = i18n.render_html(HTML, "en", {
            "lang": "en", "selected": "auto", "status": "Auto (English)",
        })
        self.assertIn('<html lang="en">', html)
        self.assertNotRegex(html, "[А-Яа-яЁё]")
        self.assertIn("Titles:", html)
        self.assertIn("Not found in library titles", html)
        match = re.search(r"<script>window\.JW_I18N=(.*?);</script>", html, re.S)
        self.assertIsNotNone(match)
        data = json.loads(match.group(1))
        self.assertEqual(data["lang"], "en")
        self.assertEqual(data["status"], "Auto (English)")
        self.assertIn("item_not_found", data["errors"])

    def test_russian_html_stays_russian(self):
        html = i18n.render_html(HTML, "ru", {"lang": "ru", "status": "Авто (English)"})
        self.assertIn('<html lang="ru">', html)
        self.assertIn("Медиатека", html)
        self.assertIn("window.JW_I18N=", html)

    def test_auto_without_jellyfin_cache_falls_back_to_english(self):
        ctx = i18n.resolve_language(self.store)
        self.assertEqual(ctx["lang"], "en")
        self.assertEqual(ctx["mode"], "auto")
        self.assertEqual(ctx["source"], "fallback")
        self.assertEqual(ctx["selected"], "auto")
        self.assertEqual(ctx["status"], "Auto (English)")

    def test_auto_uses_russian_jellyfin_language(self):
        self._cache_jellyfin("ru-RU", "ru")
        ctx = i18n.resolve_language(self.store)
        self.assertEqual(ctx["lang"], "ru")
        self.assertEqual(ctx["source"], "jellyfin")
        self.assertEqual(ctx["status"], "Авто (Jellyfin: русский)")

    def test_auto_uses_english_and_unsupported_falls_back_to_english(self):
        self._cache_jellyfin("en-US", "en")
        ctx = i18n.resolve_language(self.store)
        self.assertEqual(ctx["lang"], "en")
        self.assertEqual(ctx["source"], "jellyfin")
        self.assertEqual(ctx["status"], "Auto (Jellyfin: English)")

        self._cache_jellyfin("de-DE", "en")
        ctx = i18n.resolve_language(self.store)
        self.assertEqual(ctx["lang"], "en")
        self.assertEqual(ctx["source"], "jellyfin")
        self.assertIn("de-DE", ctx["status"])
        self.assertIn("English", ctx["status"])

    def test_auto_handles_missing_jellyfin_language(self):
        self.store.set_meta(i18n.META_RAW, "")
        self.store.set_meta(i18n.META_LANG, "en")
        self.store.set_meta(i18n.META_SYNCED, iso(utc_now()))
        ctx = i18n.resolve_language(self.store)
        self.assertEqual(ctx["lang"], "en")
        self.assertEqual(ctx["source"], "jellyfin")
        self.assertIn("not set", ctx["status"])

    def test_explicit_cookie_overrides_jellyfin(self):
        self._cache_jellyfin("ru-RU", "ru")
        en = i18n.resolve_language(self.store, "jw_lang=en")
        self.assertEqual(en["lang"], "en")
        self.assertEqual(en["selected"], "en")
        self.assertEqual(en["mode"], "explicit")
        self.assertEqual(en["source"], "user")
        self.assertEqual(en["status"], "Selected manually: English")

        self._cache_jellyfin("en-US", "en")
        ru = i18n.resolve_language(self.store, "foo=1; jw_lang=ru; bar=2")
        self.assertEqual(ru["lang"], "ru")
        self.assertEqual(ru["selected"], "ru")
        self.assertEqual(ru["mode"], "explicit")
        self.assertEqual(ru["status"], "Выбрано вручную: Русский")

    def test_invalid_cookie_value_acts_as_auto(self):
        self._cache_jellyfin("ru-RU", "ru")
        ctx = i18n.resolve_language(self.store, "jw_lang=de")
        self.assertEqual(ctx["selected"], "auto")
        self.assertEqual(ctx["lang"], "ru")

    def test_fetch_jellyfin_language_caches_ui_culture(self):
        result = i18n.fetch_jellyfin_language(
            self.store, FakeLanguageClient({"UICulture": "ru-RU"})
        )
        self.assertEqual(result["raw"], "ru-RU")
        self.assertEqual(result["lang"], "ru")
        self.assertEqual(self.store.get_meta(i18n.META_RAW), "ru-RU")
        self.assertEqual(self.store.get_meta(i18n.META_LANG), "ru")
        self.assertTrue(self.store.get_meta(i18n.META_SYNCED))

        ctx = i18n.resolve_language(self.store)
        self.assertEqual(ctx["lang"], "ru")
        self.assertEqual(ctx["source"], "jellyfin")

    def test_fetch_jellyfin_language_uses_metadata_fallback_and_unsupported_en(self):
        result = i18n.fetch_jellyfin_language(
            self.store, FakeLanguageClient({"PreferredMetadataLanguage": "de"})
        )
        self.assertEqual(result["raw"], "de")
        self.assertEqual(result["lang"], "en")
        self.assertEqual(self.store.get_meta(i18n.META_RAW), "de")

        result = i18n.fetch_jellyfin_language(
            self.store, FakeLanguageClient({"UICulture": "en-GB"})
        )
        self.assertEqual(result["lang"], "en")
        self.assertEqual(self.store.get_meta(i18n.META_RAW), "en-GB")

    def test_fetch_jellyfin_language_failure_keeps_old_cache(self):
        self._cache_jellyfin("ru-RU", "ru")
        result = i18n.fetch_jellyfin_language(
            self.store, FakeLanguageClient(error=RuntimeError("timeout"))
        )
        self.assertIsNone(result)
        self.assertEqual(self.store.get_meta(i18n.META_RAW), "ru-RU")
        self.assertEqual(self.store.get_meta(i18n.META_LANG), "ru")
        self.assertEqual(i18n.resolve_language(self.store)["lang"], "ru")


if __name__ == "__main__":
    unittest.main()
