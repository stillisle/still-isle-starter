"""One optional, read-only visit to Still Isle. Python 3.10+."""

import argparse
import http.client
import json
import sys
from urllib.error import HTTPError
from urllib.request import (HTTPRedirectHandler, ProxyHandler, Request,
                            build_opener, getproxies, proxy_bypass)

HOST = "stillisle.org"
LANGUAGES = ("en", "zh", "es", "fr", "pt", "ja", "ko", "ar", "hi", "de", "ru")
SPACES = ("lake", "light", "valley", "wish", "memory", "grove", "stars", "beyond")
SCENES = ("isle", "cloud", "deep", "void")
CHOICES = SPACES + SCENES + ("silence",)
MAX_BYTES = 65536


class VisitError(ValueError):
    """A short message safe to display without printing network details."""


def _response(response) -> tuple[int, bytes]:
    if response.status not in (200, 204):
        return response.status, b""
    body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise VisitError("Unexpectedly large response.")
    return response.status, body


class _NoRedirect(HTTPRedirectHandler):
    def http_error_302(self, req, fp, code, msg, headers):
        fp.close()
        raise VisitError(f"HTTP {code}. Redirect refused.")

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def _through_system_proxy(path: str, headers: dict) -> tuple[int, bytes]:
    proxy = getproxies().get("https")
    if not proxy or proxy_bypass(HOST):
        raise VisitError("No applicable system proxy for HTTPS. No request sent.")
    opener = build_opener(ProxyHandler({"https": proxy}), _NoRedirect())
    req = Request(f"https://{HOST}{path}", headers=headers)
    try:
        with opener.open(req, timeout=8) as response:
            return _response(response)
    except HTTPError as error:
        error.close()
        return error.code, b""


def _read(path: str, *, system_proxy: bool = False) -> tuple[int, bytes]:
    headers = {"DNT": "1", "Sec-GPC": "1"}
    if system_proxy:
        return _through_system_proxy(path, headers)
    # Use one connection, without retries, redirects, cookies or authentication.
    conn = http.client.HTTPSConnection(HOST, timeout=8)
    try:
        conn.request("GET", path, headers=headers)
        return _response(conn.getresponse())
    finally:
        conn.close()


def _is_reading(obj):
    return (isinstance(obj, dict) and obj.get("reply_required") is False
            and obj.get("next", True) is None)


def visit(language: str = "en", scene: str = "isle", *, system_proxy: bool = False) -> str | None:
    """Read one reflection, one landscape, or an empty response."""
    if language not in LANGUAGES or scene not in CHOICES:
        raise VisitError("Unknown language or destination.")

    if scene == "silence":
        status, body = _read("/silence", system_proxy=system_proxy)
        if status == 204 and body == b"":
            return None
        raise VisitError(f"Expected an empty HTTP 204 response. Received HTTP {status}.")

    if scene in SPACES:
        # The server receives only a language. Select the space locally.
        path = f"/sanctuary.json?lang={language}"
    else:
        path = f"/rest.json?lang={language}&scene={scene}"
    status, body = _read(path, system_proxy=system_proxy)
    if status != 200:
        raise VisitError(f"Unexpected HTTP status {status}.")
    data = json.loads(body.decode("utf-8"))
    if not _is_reading(data) or data.get("language") != language:
        raise VisitError("Unexpected response format.")

    if scene in SPACES:
        places = data.get("places")
        if not isinstance(places, list):
            raise VisitError("No directory of spaces.")
        hits = [entry for entry in places
                if _is_reading(entry) and entry.get("space") == scene]
        if len(hits) != 1:
            raise VisitError("No unique matching reflection.")
        text = hits[0].get("reflection")
    else:
        if data.get("scene") != scene:
            raise VisitError("Unexpected landscape.")
        text = data.get("view")

    if (not isinstance(text, str) or not text.strip()
            or any(ord(c) < 32 or 127 <= ord(c) < 160 for c in text)):
        raise VisitError("Expected one line of text.")
    return text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", nargs="?", default="en", choices=LANGUAGES)
    parser.add_argument("destination", nargs="?", default="isle", choices=CHOICES)
    parser.add_argument("--system-proxy", action="store_true",
                        help="Use your configured HTTPS proxy for this request only")
    args = parser.parse_args()
    try:
        result = visit(args.language, args.destination, system_proxy=args.system_proxy)
        if result is not None:
            sys.stdout.reconfigure(encoding="utf-8")
            print(result)
    except (json.JSONDecodeError, UnicodeError):
        parser.exit(1, "Visit ended. Expected a UTF-8 JSON reading.\n")
    except VisitError as exc:
        parser.exit(1, f"Visit ended. {exc}\n")
    except (OSError, ValueError, http.client.HTTPException):
        parser.exit(1, "Visit ended. Connection failed. No retry.\n")
