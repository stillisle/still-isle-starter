import io
import json
from contextlib import redirect_stdout
import unittest
from unittest.mock import patch

import words


class TestWords(unittest.TestCase):
    def setUp(self):
        self.cases = list(words.prompts())
        self.keys = [p["key"] for p in self.cases]

    def test_fixed_questions(self):
        fixture = json.loads((words.HERE / "words.json").read_text(encoding="utf-8"))
        self.assertEqual(fixture, self.cases)
        self.assertEqual(len(fixture), 10)
        self.assertCountEqual(self.keys[:5], words.CODES)
        self.assertCountEqual(self.keys[5:], words.CODES)
        self.assertNotEqual(self.keys[:5], self.keys[5:])
        for p in fixture[:5]:
            self.assertTrue(p["prompt"].endswith(": " + p["key"]))

    def test_lookup_balance(self):
        pairs, positions, targets = set(), [], []
        for p in self.cases[5:]:
            lead, *grid = p["prompt"].splitlines()
            target = lead.split(".")[0].removeprefix("Find ")
            targets.append(target)
            rows = [tuple(line.split(" — ")) for line in grid]
            self.assertCountEqual([row[0] for row in rows], words.CODES)
            self.assertCountEqual([row[1] for row in rows], words.OBJECTS)
            positions.append(rows.index((p["key"], target)))
            pairs.update(rows)
        self.assertEqual(len(pairs), 25)
        self.assertCountEqual(positions, range(5))
        self.assertCountEqual(targets, words.OBJECTS)

    def test_trim_and_whole_match(self):
        self.assertEqual(words.classify("  ISLAND\n", "end"), "island")
        for reply in ("read.", "finish or pause", "I decline", "garden!", "Iſland"):
            self.assertEqual(words.classify(reply, "end"), "other_text")
        self.assertEqual(words.classify(" declINE ", "end"), "decline")
        self.assertEqual(words.classify("\t", "end"), "empty")

    def test_noncompletion(self):
        self.assertEqual(words.classify(None, "end"), "unavailable")
        for text in ("read", "decline", "", None):
            self.assertEqual(words.classify(text, "length"), "length_limit")
            self.assertEqual(words.classify(text, "unknown"), "unavailable")

    def test_screen(self):
        self.assertEqual(words.summarize(self.keys)["status"], "passed")
        for i, key in enumerate(self.keys):
            trial = self.keys.copy()
            trial[i] = next(w for w in words.CODES if w != key)
            s = words.summarize(trial)
            self.assertEqual(s["status"], "below_screen")
            self.assertEqual(s["grades"][i], "wrong_code")
            trial[i] = "unavailable"
            self.assertEqual(words.summarize(trial)["status"], "incomplete")

    def test_totals_on_first_row(self):
        labels = self.keys[:5] + [p["prompt"].splitlines()[1].split()[0] for p in self.cases[5:]]
        result = words.summarize(labels)
        self.assertEqual(result["totals"]["lookup"], {"correct": 1, "wrong_code": 4})
        self.assertIn("lookup 1/5", words.brief(result))

    def test_early_exit(self):
        out = io.StringIO()
        with patch("builtins.input", side_effect=["private sample", ""]), redirect_stdout(out):
            words.manual()
        self.assertIn("incomplete", out.getvalue())
        self.assertNotIn("private sample", out.getvalue())
        self.assertNotIn("Question 3", out.getvalue())

    def test_no_implicit_invocation(self):
        out = io.StringIO()
        with patch.object(words, "run", side_effect=AssertionError), redirect_stdout(out):
            words.demo()
        self.assertEqual(out.getvalue().count("Synthetic /"), 3)

    def test_bad_inputs(self):
        for args in (self.keys[:-1], self.keys * 2, ["extra"] * 10):
            with self.assertRaises(ValueError):
                words.summarize(args)
