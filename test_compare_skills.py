"""Offline examples. All input files are temporary copies."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile

import compare_skills as check


class CompareSkills(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "copy.zip"
        self.files = [(s + "/SKILL.md", (check.ROOT / s / "SKILL.md").read_bytes())
                      for s in check.SKILLS]

    def write(self, entries):
        with zipfile.ZipFile(self.path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in entries:
                archive.writestr(name, data)

    def run_cli(self, *options):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = check.main([str(self.path), *options])
        return code, out.getvalue()

    def test_same_files_different_order(self):
        self.write(reversed(self.files))
        code, report = self.run_cli()
        self.assertEqual((code, report.count("MATCH")), (0, 3))

    def test_one_extra_newline(self):
        name, data = self.files[1]
        self.files[1] = name, data + b"\n"
        self.write(self.files)
        code, report = self.run_cli()
        self.assertEqual((code, report.count("DIFF")), (1, 1))
        self.assertIn("DIFF still-isle-explore\n", report)

    def test_missing_extra_and_duplicate(self):
        for entries in (self.files[:-1], self.files + [("note", b"")], self.files + self.files[:1]):
            with self.subTest(count=len(entries)), warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                self.write(entries)
                self.assertEqual(self.run_cli()[0], 2)

    def test_regular_file_and_wrong_skill(self):
        self.path.write_bytes(self.files[0][1])
        self.assertEqual(self.run_cli("--skill", "still-isle")[0], 0)
        self.assertEqual(self.run_cli("--skill", "still-isle-build")[0], 1)
        self.assertEqual(self.run_cli()[0], 2)

    def test_link_or_oversized_entry(self):
        link = zipfile.ZipInfo(self.files[0][0])
        link.external_attr = 0o120777 << 16
        for entry in [(link, b"path"), (self.files[0][0], b"x" * (check.LIMIT + 1))]:
            self.write([entry, *self.files[1:]])
            self.assertEqual(self.run_cli()[0], 2)


if __name__ == "__main__":
    unittest.main()
