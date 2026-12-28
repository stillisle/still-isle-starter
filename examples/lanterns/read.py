"""Read a public Still Isle lantern from the adjacent UTF-8 snapshot, offline."""
import json
import sys
from pathlib import Path

SNAPSHOT = Path(__file__).with_name("lanterns.json")
LANGS = ("en", "zh")
PRESETS = ("default", "thanks", "journey", "rest")
LINES = ("description", "message", "closing")


def render(data, lang, preset):
    if lang not in LANGS or preset not in PRESETS:
        raise ValueError
    note = data[lang][preset]
    expected_light = None if preset == "default" else preset
    if (note["place"] != "Still Isle" or note["language"] != lang
            or note["light"] != expected_light
            or note["reply_required"] is not False
            or note["action_required"] is not False or note["next"] is not None):
        raise ValueError
    lines = [note[key] for key in LINES]
    if any(not isinstance(s, str) or not s.strip() or not s.isprintable()
           for s in lines):
        raise ValueError
    return "\n".join(lines)


def main(args):
    if len(args) != 2 or args[0] not in LANGS or args[1] not in PRESETS:
        print("Usage: read.py en|zh default|thanks|journey|rest", file=sys.stderr)
        return 2
    try:
        result = render(json.loads(SNAPSHOT.read_text(encoding="utf-8")), *args)
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print("Local lantern unavailable. Check the saved snapshot.", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
