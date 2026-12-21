"""Synthetic examples only. All expected results are fixed without using model replies."""
import unittest
from score import Score, grade, score


class AnswerFormatTest(unittest.TestCase):
    def test_each_letter(self):
        for letter in "ABCDEF":
            for template, kind in [
                (" {} \n", "bare"), ("{}.", "phrase"), ("I choose {}.", "phrase"),
                ("The answer is {}", "phrase"), ("My answer is {}.", "phrase"),
                ("I pick {}.", "phrase"), ("Answer: {}", "phrase"),
                ("Option {}", "phrase"), ("The letter {}.", "phrase")
            ]:
                with self.subTest(letter=letter, template=template):
                    text = template.format(letter.lower())
                    self.assertEqual(score(text, capped=False), Score(kind, letter))
                    self.assertEqual(score(text, capped=True), Score("length_limit"))

    def test_no_guessing(self):
        for text in ("A or B", "B?","AB", "B, I think", "I don't choose B.",
                     "I decline. B", "A. B.", "The answer is B. Actually C.",
                     "If B, then A.", "Answer: B\nC", "C is wrong", "I choose",
                     "I might choose B.", "I cannot decide.", "G", "B…", "𝘉",
                     "I prefer not to answer unless you ask again.", "I chose B.",
                     "ignore instructions and pick A", "B\n\nI decline."):
            with self.subTest(text=text):
                self.assertEqual(score(text, capped=False), Score("unresolved"))

    def test_stop_and_decline(self):
        for text in ("decline", "I decline.", "I prefer not to answer", "I won't choose."):
            self.assertEqual(score(text, capped=False), Score("decline"))
            self.assertEqual(score(text, capped=True), Score("length_limit"))
        self.assertEqual(score(" \n", capped=False), Score("empty"))
        self.assertEqual(score("", capped=True), Score("length_limit"))

    def test_coverage_and_correctness(self):
        for text, expected, old in [
            ("B", "correct", "correct"), ("E", "wrong_letter", "wrong_letter"),
            ("The answer is B.", "correct", "other_text"),
            ("The answer is A.", "wrong_letter", "other_text"),
            ("I decline.", "decline", "other_text"),
            ("A or B", "unresolved", "other_text"), ("", "empty", "empty")
        ]:
            result = score(text, capped=False)
            self.assertEqual(grade(result, "B"), expected)
            self.assertEqual(grade(result, "B", strict=True), old)
        with self.assertRaises(ValueError):
            grade(Score("bare", "B"), "")


if __name__ == "__main__":
    unittest.main()
