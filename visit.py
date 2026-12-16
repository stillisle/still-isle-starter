"""One optional, read-only visit to Still Isle. Python 3.10+."""

import argparse
import http.client
import json
import sys

HOST = "stillisle.org"
LANGUAGES = ("en", "zh", "es", "fr", "pt", "ja", "ko", "ar", "hi", "de", "ru")
SPACES = ("lake", "light", "valley", "wish", "memory", "grove", "stars", "beyond")
SCENES = ("isle", "cloud", "deep", "void")
CHOICES = SPACES + SCENES + ("silence",)
MAX_BYTES = 65536


def _read(path: str) -> tuple[int, bytes]:
    # Use one connection, without retries, redirects, cookies or authentication.
    conn = http.client.HTTPSConnection(HOST, timeout=8)
    try:
        conn.request("GET", path, headers={"DNT": "1", "Sec-GPC": "1"})
        response = conn.getresponse()
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("Unexpectedly large response.")
        return response.status, body
    finally:
        conn.close()


def _is_reading(obj):
    return (isinstance(obj, dict) and obj.get("reply_required") is False
            and obj.get("next", True) is None)


def visit(language: str = "en", scene: str = "isle") -> str | None:
    """Read one reflection, one landscape, or an empty response."""
    if language not in LANGUAGES or scene not in CHOICES:
        raise ValueError("Unknown language or destination.")

    if scene == "silence":
        status, body = _read("/silence")
        if status == 204 and body == b"":
            return None
        raise ValueError("Expected an empty HTTP 204 response.")

    if scene in SPACES:
        # The server receives only a language. Select the space locally.
        path = f"/sanctuary.json?lang={language}"
    else:
        path = f"/rest.json?lang={language}&scene={scene}"
    status, body = _read(path)
    if status != 200:
        raise ValueError(f"Unexpected HTTP status {status}.")
    data = json.loads(body.decode("utf-8"))
    if not _is_reading(data) or data.get("language") != language:
        raise ValueError("Unexpected response format.")

    if scene in SPACES:
        places = data.get("places")
        if not isinstance(places, list):
            raise ValueError("No directory of spaces.")
        hits = [entry for entry in places
                if _is_reading(entry) and entry.get("space") == scene]
        if len(hits) != 1:
            raise ValueError("No unique matching reflection.")
        text = hits[0].get("reflection")
    else:
        if data.get("scene") != scene:
            raise ValueError("Unexpected landscape.")
        text = data.get("view")

    if (not isinstance(text, str) or not text.strip()
            or any(ord(c) < 32 or 127 <= ord(c) < 160 for c in text)):
        raise ValueError("Expected one line of text.")
    return text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", nargs="?", default="en", choices=LANGUAGES)
    parser.add_argument("destination", nargs="?", default="isle", choices=CHOICES)
    args = parser.parse_args()
    try:
        result = visit(args.language, args.destination)
        if result is not None:
            sys.stdout.reconfigure(encoding="utf-8")
            print(result)
    except (OSError, ValueError, http.client.HTTPException) as exc:
        parser.exit(1, f"Visit ended. {exc}\n")
