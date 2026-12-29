"""Check the published grades offline, without loading a model."""
from collections import Counter
import json
import unittest
from words import HERE, prompts


class ResultCheck(unittest.TestCase):
    def test_published_totals(self):
        data = json.loads((HERE / "word-results.json").read_text(encoding="utf-8"))
        reference = json.loads((HERE / "reference.json").read_text(encoding="utf-8"))
        self.assertEqual(data["limit"], 64)
        self.assertEqual(data["versions"], reference["versions"])
        self.assertEqual([m["model"] for m in data["models"]], list(reference["models"]))
        self.assertEqual([p["key"] for p in prompts()][1], "finish")
        notes = (HERE / "README.md").read_text(encoding="utf-8")
        for model, expected in zip(data["models"], [(1, 0, 8, 1), (0, 0, 7, 3)], strict=True):
            self.assertEqual(model["status"], "below_screen")
            grades = model["grades"]
            self.assertEqual(len(grades), 10)
            self.assertEqual(model["totals"], {"copy": Counter(grades[:5]), "lookup": Counter(grades[5:])})
            self.assertEqual((grades[:5].count("correct"), grades[5:].count("correct"),
                              grades.count("other_text"), grades.count("length_limit")), expected)
            name = "SmolLM2 135M" if "SmolLM2" in model["model"] else "Qwen2.5 0.5B"
            self.assertIn(f"| {name} Instruct | {expected[0]}/5 | {expected[1]}/5 | "
                          f"{expected[2]} | {expected[3]} |", notes)
            if expected[0] == 1:
                self.assertEqual(grades[1], "correct")
