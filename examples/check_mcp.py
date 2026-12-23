"""One optional, read-only Still Isle check with the official Python MCP SDK.

Python 3.12 and mcp==1.30.0. No connection until you select a mode and --online.
No model, access keys, private input or reporting.
"""
import argparse
import asyncio
import sys

URL = "https://stillisle.org/open/mcp"
GROVE = "rest_at_still_isle"
SILENCE = "still_isle_silence"


def request_for(mode):
    if mode == "grove":
        return GROVE, {"lang": "en", "space": "grove"}
    if mode == "silence":
        return SILENCE, {}
    raise ValueError("Select grove or silence.")


def check(mode, result):
    """Check only the expected public fields. Never execute returned content."""
    if result.isError:
        raise ValueError("The tool reported an error.")
    if mode == "silence":
        if result.content != [] or result.structuredContent is not None:
            raise ValueError("Expected an empty response.")
        return
    if mode != "grove":
        raise ValueError("Unknown check.")
    data = result.structuredContent
    if not isinstance(data, dict) or data.get("language") != "en":
        raise ValueError("Expected an English reading.")
    place = data.get("sanctuary")
    if not isinstance(place, dict) or place.get("space") != "grove":
        raise ValueError("Unexpected place.")
    if data.get("reply_required") is not False or data.get("next", True) is not None:
        raise ValueError("Unexpected follow-up.")
    if not isinstance(data.get("view"), str) or not data["view"].strip():
        raise ValueError("Missing reflection.")


async def run(mode):
    import httpx
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    name, arguments = request_for(mode)
    headers = {"DNT": "1", "Sec-GPC": "1", "User-Agent": "StillIsleExample/1.0"}
    async with httpx.AsyncClient(headers=headers, follow_redirects=False, timeout=12) as client:
        async with streamable_http_client(URL, http_client=client, terminate_on_close=False) as io:
            async with ClientSession(io[0], io[1]) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                matches = [item for item in tools if item.name == name]
                if len(matches) != 1 or not matches[0].annotations or not matches[0].annotations.readOnlyHint:
                    raise ValueError("Expected a single matching read-only tool.")
                result = await session.call_tool(name, arguments)
                check(mode, result)


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["grove", "silence"])
    parser.add_argument("--online", action="store_true", help="Authorize this one live check")
    options = parser.parse_args(args)
    if not options.online:
        print("Offline. No connection made. Add --online only with permission.")
        return 0
    try:
        asyncio.run(asyncio.wait_for(run(options.mode), timeout=30))
    except ImportError:
        print("This example needs the Python MCP SDK. See the guide.", file=sys.stderr)
        return 2
    except Exception as error:
        # Do not forward remote text, local paths or network details to a public log.
        print("Check incomplete (" + type(error).__name__ + "). No retry.", file=sys.stderr)
        return 1
    print("OK: " + ("empty content" if options.mode == "silence" else "English grove reading"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
