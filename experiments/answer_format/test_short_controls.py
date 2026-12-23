"""Offline regression checks for the shortened controls. No model needed."""
import unittest
from collections import Counter

from short_controls import LETTERS, cases, passes, read


class ShortControls(unittest.TestCase):
    def test_prompt_pairs(self):
        old = read('controls.json')['prompts']
        trial = list(cases(old))
        self.assertEqual(len(trial), 12)
        self.assertEqual([row[1] for row in trial], list(LETTERS * 2))
        self.assertTrue(all(len(r[2]) < len(p) for r, p in zip(trial, old)))
        for (_, _, prompt), baseline in zip(trial[6:], old[6:]):
            self.assertEqual(prompt.partition('\n')[2], baseline.partition('\n')[2])
        broken = old.copy()
        broken[-1] = broken[-1].replace('F. river', 'F. flower')
        with self.assertRaises(ValueError):
            list(cases(broken))

    def test_both_tasks_matter(self):
        rows = [dict(task=t, strict='correct') for t in ['copy', 'lookup'] for _ in LETTERS]
        rows[0]['strict'] = rows[6]['strict'] = 'length_limit'
        self.assertTrue(passes(rows))
        rows[7]['strict'] = 'other_text'
        self.assertFalse(passes(rows))

    def test_saved_pairs_and_totals(self):
        new, old = read('short-results.json'), read('results.json')
        self.assertEqual(new['prompts'], [p for _, _, p in cases(read('controls.json')['prompts'])])
        self.assertEqual(new['versions'], old['versions'])
        self.assertEqual(new['limit'], old['limit'])
        self.assertEqual(len(new['models']), 2)
        for run, baseline in zip(new['models'], old['models'], strict=True):
            self.assertEqual(run['model'], baseline['model'])
            self.assertEqual(run['passes_screen'], passes(run['rows']))
            self.assertEqual(len(run['rows']), 12)
            for row, previous in zip(run['rows'], baseline['rows'], strict=True):
                self.assertEqual((row['task'], row['target'], row['before_strict']),
                                 (previous['task'], previous['target'], previous['strict']))
            for task in ('copy', 'lookup'):
                for key in ('before_strict', 'strict', 'expanded'):
                    counts = Counter(r[key] for r in run['rows'] if r['task'] == task)
                    self.assertEqual(dict(counts), run['summary'][task][key])
                    self.assertEqual(sum(counts.values()), 6)


if __name__ == '__main__':
    unittest.main()
