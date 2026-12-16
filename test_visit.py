"""Offline contract checks. Run with python -B -m unittest -v."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

import visit


def encoded(payload):
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def reading(**fields):
    return dict(reply_required=False, next=None, **fields)


class VisitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        page = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
        decoder = json.JSONDecoder()
        cls.catalog = decoder.raw_decode(page.split("const catalog=", 1)[1])[0]
        cls.views = decoder.raw_decode(page.split("const views=", 1)[1])[0]

    def setUp(self):
        connection = patch("visit.http.client.HTTPSConnection")
        self.connect = connection.start()
        self.addCleanup(connection.stop)
        self.conn = self.connect.return_value
        self.response = self.conn.getresponse.return_value

    def reply(self, status, body):
        self.connect.reset_mock()
        self.response.status = status
        self.response.read.return_value = body

    def assert_read_once(self, path):
        self.connect.assert_called_once_with("stillisle.org", timeout=8)
        self.conn.request.assert_called_once_with(
            "GET", path, headers={"DNT": "1", "Sec-GPC": "1"})
        self.conn.close.assert_called_once_with()

    def test_offline_samples_in_all_languages(self):
        self.assertEqual(len(visit.LANGUAGES), 11)
        self.assertEqual(len(visit.SPACES), 8)
        self.assertEqual(set(self.catalog), set(visit.LANGUAGES))
        self.assertEqual(set(self.views), set(visit.LANGUAGES))
        for lang in visit.LANGUAGES:
            places = self.catalog[lang]
            self.assertCountEqual([p["space"] for p in places], visit.SPACES)
            for place in places:
                with self.subTest(language=lang, space=place["space"]):
                    self.reply(200, encoded(reading(language=lang, places=places)))
                    self.assertEqual(visit.visit(lang, place["space"]), place["reflection"])
                    self.assert_read_once(f"/sanctuary.json?lang={lang}")
            self.reply(200, encoded(self.views[lang]))
            self.assertEqual(visit.visit(lang, "isle"), self.views[lang]["view"])
            self.assert_read_once(f"/rest.json?lang={lang}&scene=isle")

    def test_landscapes(self):
        for key in visit.SCENES:
            self.reply(200, encoded(reading(language="zh", scene=key, view="一盏灯。")))
            self.assertEqual(visit.visit("zh", key), "一盏灯。")
            self.assert_read_once(f"/rest.json?lang=zh&scene={key}")

    def test_silence_requires_an_empty_response(self):
        self.reply(204, b"")
        self.assertIsNone(visit.visit("fr", "silence"))
        self.assert_read_once("/silence")
        for code, body in [(200, b""), (204, b"extra")]:
            self.reply(code, body)
            with self.assertRaises(ValueError):
                visit.visit("fr", "silence")
            self.assert_read_once("/silence")

    def test_invalid_options_stay_local(self):
        for args in [("en", "deep&message=example"), ("context", "isle"), ("zh", "private")]:
            with self.assertRaises(ValueError):
                visit.visit(*args)
        self.connect.assert_not_called()

    def test_invalid_responses_and_redirects(self):
        leaf = reading(space="grove", reflection="A leaf")
        for body in [
            b"", b"[1]", b"x" * (visit.MAX_BYTES + 1),
            encoded(reading(language="en", places=[])),
            encoded(reading(language="en", places=[leaf, leaf])),
            encoded(reading(language="de", places=[leaf])),
            encoded(reading(language="en", places=[dict(leaf, next="/more")])),
            encoded(reading(language="en", places=[dict(leaf, reflection="\x1b[31m")])),
            encoded(dict(reading(language="en", places=[leaf]), reply_required=True)),
        ]:
            self.reply(200, body)
            with self.assertRaises(ValueError):
                visit.visit("en", "grove")
            self.assert_read_once("/sanctuary.json?lang=en")
        for code in [301, 302, 403, 503]:
            self.reply(code, b"")
            with self.assertRaises(ValueError):
                visit.visit()
            self.assert_read_once("/rest.json?lang=en&scene=isle")

    def test_network_errors_close_connection(self):
        self.conn.getresponse.side_effect = TimeoutError("timeout")
        with self.assertRaises(TimeoutError):
            visit.visit("en", "valley")
        self.assert_read_once("/sanctuary.json?lang=en")


if __name__ == "__main__":
    unittest.main()
