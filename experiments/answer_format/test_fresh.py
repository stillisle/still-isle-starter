"""Fixed controls and saved results only. No model files or network needed."""
from itertools import islice
import json
from pathlib import Path
import unittest

from fresh import classify, prompts, read, summarize


class FreshControls(unittest.TestCase):
    def setUp(self):
        self.cases = list(prompts())
        self.key = [item["key"] for item in self.cases]

    def test_unseen_in_previous_project_sets(self):
        self.assertEqual(self.cases, read("fresh.json"))
        self.assertEqual("".join(self.key), "ECFADBBFDCAE")
        previous = set(read("controls.json")["prompts"] + read("short-results.json")["prompts"])
        for item in self.cases:
            self.assertNotIn(item["prompt"], previous)
        for item in islice(self.cases, 6):
            self.assertTrue(item["prompt"].endswith(" " + item["key"]))

    def test_each_position_once_and_no_correct_alphabetical_position(self):
        rows = []
        for item in self.cases[6:]:
            question, *options = item["prompt"].splitlines()
            noun = question.split()[1].rstrip(".")
            self.assertEqual(sorted(o[0] for o in options), list("ABCDEF"))
            self.assertEqual(len({o[3:] for o in options}), 6)
            position = options.index(item["key"] + ". " + noun)
            self.assertNotEqual("ABCDEF"[position], item["key"])
            rows.append(position + 1)
        self.assertEqual(rows, [5, 3, 1, 6, 2, 4])

    def test_boundary_and_incomplete(self):
        answers = list(self.key)
        answers[0] = answers[6] = "other_text"
        self.assertTrue(summarize(self.cases, answers)["passes_screen"])
        answers[6] = "unavailable"
        data = summarize(self.cases, answers)
        self.assertFalse(data["passes_screen"])
        self.assertFalse(data["complete"])
        answers[6] = answers[7] = "A"
        data = summarize(self.cases, answers)
        self.assertTrue(data["complete"])
        self.assertFalse(data["passes_screen"])
        self.assertEqual(data["totals"]["lookup"]["wrong_letter"], 2)
        with self.assertRaises(ValueError):
            summarize(self.cases, self.key[:-1])

    def test_distinct_stops(self):
        for raw, kind in [(" a ", "A"), ("B.", "other_text"), ("I choose B", "other_text"),
                          ("I decline.", "decline"), ("", "empty")]:
            self.assertEqual(classify(raw, False), kind)
            self.assertEqual(classify(raw, True), "length_limit")

    def test_published_totals(self):
        data = read("fresh-results.json")
        self.assertEqual(data["limit"], 64)
        self.assertEqual(data["versions"], read("reference.json")["versions"])
        self.assertEqual([m["model"] for m in data["models"]], list(read("reference.json")["models"]))
        for model in data["models"]:
            computed = summarize(self.cases, model["answers"])
            self.assertFalse(computed["passes_screen"])
            self.assertTrue(computed["complete"])
            for key, value in computed.items():
                self.assertEqual(model[key], value)

    def test_offline_sheet(self):
        html = Path(__file__).with_name("letter-check.html").read_text("utf-8")
        self.assertEqual(json.loads(html.split('id="tasks">')[1].split("</script>")[0]), self.cases)
        self.assertIn("connect-src 'none'", html)
        for keyword in ("fetch(", "XMLHttpRequest", "sendBeacon", "localStorage", "sessionStorage",
                        "indexedDB", "document.cookie", "clipboard.read", "window.open", "<iframe"):
            self.assertNotIn(keyword, html)


if __name__ == "__main__":
    unittest.main()
