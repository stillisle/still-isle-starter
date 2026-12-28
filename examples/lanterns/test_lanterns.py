"""Local tests. Run python -B -m unittest discover -s examples/lanterns."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import socket
import unittest
from unittest.mock import patch

import read


class Lanterns(unittest.TestCase):
    def invoke(self, *args):
        out, err = StringIO(), StringIO()
        with patch.object(socket, "socket", side_effect=AssertionError("network")), \
                redirect_stdout(out), redirect_stderr(err):
            result = read.main(args)
        return result, out.getvalue(), err.getvalue()

    def test_all_presets(self):
        expected = json.loads(read.SNAPSHOT.read_text(encoding="utf-8"))
        self.assertEqual(set(expected), {"en", "zh"})
        for lang in expected:
            self.assertEqual(set(expected[lang]), {"default", "thanks", "journey", "rest"})
            for preset, item in expected[lang].items():
                with self.subTest(lang=lang, preset=preset):
                    self.assertEqual(item["light"], None if preset == "default" else preset)
                    code, out, err = self.invoke(lang, preset)
                    self.assertEqual((code, err), (0, ""))
                    self.assertEqual(out.splitlines(), [item["description"], item["message"], item["closing"]])
                    self.assertNotRegex(out, r"https?://|www\.")
        self.assertIn("couldn’t", self.invoke("en", "thanks")[1])
        self.assertIn("青玉灯", self.invoke("zh", "journey")[1])

    def test_invalid_arguments_are_never_echoed(self):
        for args in [[], ["zh"], ["private", "rest"], ["en", "private"],
                     ["en", "thanks", "private"], ["https://private.invalid"]]:
            code, out, err = self.invoke(*args)
            self.assertEqual((code, out), (2, ""))
            self.assertNotIn("private", err)

    def test_unavailable(self):
        for error in [OSError("private"), ValueError("private")]:
            with patch.object(read.Path, "read_text", side_effect=error):
                code, out, err = self.invoke("en", "journey")
                self.assertEqual((code, out), (1, ""))
                self.assertNotIn("private", err)

    def test_wrong_contract(self):
        original = json.loads(read.SNAPSHOT.read_text(encoding="utf-8"))["en"]["rest"]
        for key, value in [("next", "private"), ("reply_required", True),
                           ("action_required", 0), ("language", "zh"), ("place", "elsewhere"),
                           ("light", "thanks"), ("message", "private\nnote"), ("closing", None)]:
            bad = {"en": {"rest": {**original, key: value}}}
            with patch.object(read.Path, "read_text", return_value=json.dumps(bad)):
                code, out, err = self.invoke("en", "rest")
                self.assertEqual((code, out), (1, ""))
                self.assertNotIn("private", err)

    def test_only_public_fields_are_printed(self):
        note = json.loads(read.SNAPSHOT.read_text(encoding="utf-8"))["en"]["rest"]
        note["personal"] = "private"
        self.assertNotIn("private", read.render({"en": {"rest": note}}, "en", "rest"))
