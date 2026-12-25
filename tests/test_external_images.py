"""Тесты запасных источников постеров актёров."""

import tempfile
import time
import unittest
from unittest import mock

from jellywatchers import external_images
from jellywatchers.config import Config
from jellywatchers.db import Store


def make_config(**overrides) -> Config:
    values = dict(
        jellyfin_url="",
        jellyfin_api_key="",
        listen="",
        data_dir="",
        poll_interval=10,
        stale_after=30,
        merge_gap_seconds=60,
        min_play_seconds=5,
        dash_user=None,
        dash_pass=None,
        device_id="",
        tmdb_api_key="tmdb-key",
        tvdb_api_key="tvdb-key",
        tvdb_pin="tvdb-pin",
        external_images=True,
    )
    values.update(overrides)
    return Config(**values)


class ExternalImagesTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(tempfile.mktemp(suffix=".db"))
        external_images._tvdb_token.update({"value": "", "expires": 0.0})

    def tearDown(self):
        self.store.close()
        external_images._tvdb_token.update({"value": "", "expires": 0.0})

    def seed_person(self, person_id, *, imdb=None, tmdb=None, tvdb=None):
        self.store.execute(
            "INSERT INTO person_provider_ids(person_id,imdb_id,tmdb_id,tvdb_id) "
            "VALUES(?,?,?,?) ON CONFLICT(person_id) DO UPDATE SET "
            "imdb_id=excluded.imdb_id, tmdb_id=excluded.tmdb_id, tvdb_id=excluded.tvdb_id",
            (person_id, imdb, tmdb, tvdb),
        )

    def test_tmdb_is_tried_first_and_alias_uses_canonical_ids(self):
        self.seed_person("canonical", imdb="nm0000545", tmdb="15735", tvdb="296967")
        self.store.execute(
            "INSERT INTO person_aliases(alias_id,canonical_id,alias_name,source) "
            "VALUES('alias','canonical','Алиас','manual')"
        )
        config = make_config()
        with mock.patch.object(
            external_images, "_tmdb_person_image", return_value=("image/jpeg", b"tmdb")
        ) as tmdb, mock.patch.object(external_images, "_tvdb_person_image") as tvdb, \
                mock.patch.object(external_images, "_wikidata_image") as wikidata:
            result = external_images.fetch_person(config, self.store, "alias", 160)
        self.assertEqual(result, ("image/jpeg", b"tmdb"))
        tmdb.assert_called_once_with(config, "15735", 160)
        tvdb.assert_not_called()
        wikidata.assert_not_called()

    def test_fallbacks_tmdb_to_tvdb_to_imdb_and_caches_miss(self):
        self.seed_person("p1", imdb="nm0000112", tmdb="517", tvdb="7879074")
        config = make_config()
        with mock.patch.object(
            external_images, "_tmdb_person_image", side_effect=RuntimeError("network")
        ) as tmdb, mock.patch.object(
            external_images, "_tvdb_person_image", return_value=None
        ) as tvdb, mock.patch.object(
            external_images, "_wikidata_image", return_value=("image/jpeg", b"imdb")
        ) as wikidata:
            result = external_images.fetch_person(config, self.store, "p1", 160)
        self.assertEqual(result, ("image/jpeg", b"imdb"))
        self.assertEqual(tmdb.call_count, 1)
        self.assertEqual(tvdb.call_count, 1)
        self.assertEqual(wikidata.call_count, 1)

        with mock.patch.object(
            external_images, "_tmdb_person_image", return_value=None
        ) as tmdb2, mock.patch.object(
            external_images, "_tvdb_person_image", return_value=None
        ) as tvdb2, mock.patch.object(
            external_images, "_wikidata_image", return_value=None
        ) as wikidata2:
            self.assertIsNone(external_images.fetch_person(config, self.store, "p1", 160))
            self.assertIsNone(external_images.fetch_person(config, self.store, "p1", 160))
        self.assertEqual(tmdb2.call_count, 1)
        self.assertEqual(tvdb2.call_count, 1)
        self.assertEqual(wikidata2.call_count, 1)

    def test_external_images_can_be_disabled(self):
        self.seed_person("p1", imdb="nm0000112")
        config = make_config(external_images=False)
        with mock.patch.object(external_images, "_wikidata_image") as wikidata:
            self.assertIsNone(external_images.fetch_person(config, self.store, "p1", 160))
        wikidata.assert_not_called()

    def test_tmdb_person_image_builds_cdn_url(self):
        config = make_config(tmdb_api_key="key")
        with mock.patch.object(
            external_images, "_tmdb_get", return_value={"profile_path": "/abc.jpg"}
        ) as get, mock.patch.object(
            external_images, "_fetch_image", return_value=("image/jpeg", b"img")
        ) as fetch:
            result = external_images._tmdb_person_image(config, "15735", 160)
        self.assertEqual(result, ("image/jpeg", b"img"))
        get.assert_called_once_with(config, "/person/15735")
        fetch.assert_called_once_with("https://image.tmdb.org/t/p/w185/abc.jpg")

    def test_tvdb_person_image_uses_token_and_image_url(self):
        config = make_config()
        external_images._tvdb_token.update(
            {"value": "token", "expires": time.time() + 3600}
        )
        with mock.patch.object(
            external_images, "_get_json", return_value={
                "data": {"image": "https://artworks.thetvdb.com/banners/actor.jpg"}
            }
        ) as get_json, mock.patch.object(
            external_images, "_fetch_image", return_value=("image/jpeg", b"img")
        ) as fetch:
            result = external_images._tvdb_person_image(config, "296967", 160)
        self.assertEqual(result, ("image/jpeg", b"img"))
        url = get_json.call_args.args[0]
        self.assertTrue(url.endswith("/people/296967/extended"))
        self.assertEqual(
            get_json.call_args.kwargs["headers"]["Authorization"], "Bearer token"
        )
        fetch.assert_called_once_with("https://artworks.thetvdb.com/banners/actor.jpg")

    def test_wikidata_image_resolves_commons_file_and_width(self):
        with mock.patch.object(
            external_images, "_get_json",
            return_value={
                "results": {
                    "bindings": [{
                        "image": {
                            "value": "http://commons.wikimedia.org/wiki/"
                                     "Special:FilePath/PierceBrosnan-byPhilipRomano.jpg"
                        }
                    }]
                }
            },
        ) as get_json, mock.patch.object(
            external_images, "_fetch_image", return_value=("image/jpeg", b"img")
        ) as fetch:
            result = external_images._wikidata_image("nm0000112", 160)
        self.assertEqual(result, ("image/jpeg", b"img"))
        self.assertIn("wdt%3AP345", get_json.call_args.args[0])
        self.assertEqual(
            fetch.call_args.args[0],
            "https://commons.wikimedia.org/wiki/Special:FilePath/"
            "PierceBrosnan-byPhilipRomano.jpg?width=160",
        )
        with mock.patch.object(external_images, "_get_json") as get_json_bad:
            self.assertIsNone(external_images._wikidata_image("bad-id", 160))
        get_json_bad.assert_not_called()


if __name__ == "__main__":
    unittest.main()
