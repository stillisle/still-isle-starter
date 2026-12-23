"""Compare a local Still Isle ZIP or one SKILL.md with this checkout. Offline."""
import argparse
from pathlib import Path
import stat
import sys
import zlib
from zipfile import BadZipFile, LargeZipFile, ZIP_STORED, ZIP_DEFLATED, ZipFile

SKILLS = ("still-isle", "still-isle-explore", "still-isle-build")
ROOT = Path(__file__).resolve().parent / "skills"
LIMIT = 1_048_576


def compare_file(path, skill, root):
    expected = (root / skill / "SKILL.md").read_bytes()
    if not path.is_file() or path.is_symlink() or path.stat().st_size > LIMIT:
        raise ValueError("Expected a regular file no larger than 1 MiB.")
    with path.open("rb") as stream:
        return {skill: expected == stream.read(LIMIT + 1)}


def compare_zip(path, root):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > LIMIT:
        raise ValueError("Expected a regular ZIP no larger than 1 MiB.")
    names = {f"{skill}/SKILL.md": skill for skill in SKILLS}
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(names):
            raise ValueError("Expected exactly three skill files, once each, with no extras.")
        results = {}
        for name, skill in names.items():
            entry = archive.getinfo(name)
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if (mode not in (0, stat.S_IFREG) or entry.flag_bits & 1
                    or entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                    or entry.file_size > LIMIT):
                raise ValueError("Unexpected entry type, size or compression.")
            expected = (root / name).read_bytes()
            with archive.open(entry) as stream:
                results[skill] = stream.read(LIMIT + 1) == expected
        return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Saved website ZIP or a single local file")
    parser.add_argument("--skill", choices=SKILLS, help="Compare just one file")
    args = parser.parse_args(argv)
    try:
        results = (compare_file(args.path, args.skill, ROOT) if args.skill
                   else compare_zip(args.path, ROOT))
    except (OSError, ValueError, BadZipFile, LargeZipFile, EOFError, RuntimeError, zlib.error) as exc:
        print(f"Cannot compare. {type(exc).__name__}. Check the input and checkout.", file=sys.stderr)
        return 2
    for skill, same in results.items():
        print("MATCH" if same else "DIFF", skill)
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
