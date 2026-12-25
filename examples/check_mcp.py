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
MESSAGES = {
    "discover": "2 read-only tools listed, 0 tools called",
    "grove": "English grove reading",
    "silence": "empty content",
}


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
    if (len(result.content) != 1 or result.content[0].type != "text"
            or data["view"] not in result.content[0].text):
        raise ValueError("Expected the reflection in a text block.")


async def check_session(session, mode):
    """Discover the documented tools, then stop unless a call was requested."""
    if mode not in MESSAGES:
        raise ValueError("Unknown check.")
    await session.initialize()
    listing = await session.list_tools()
    tools = listing.tools
    if (listing.nextCursor is not None or len(tools) != 2
            or {tool.name for tool in tools} != {GROVE, SILENCE}):
        raise ValueError("Unexpected tool list.")
    for tool in tools:
        if not tool.annotations or tool.annotations.readOnlyHint is not True:
            raise ValueError("Missing read-only hint.")
        schema = tool.inputSchema
        fields = schema.get("properties")
        if (schema.get("type") != "object" or schema.get("additionalProperties") is not False
                or schema.get("required", []) != [] or not isinstance(fields, dict)):
            raise ValueError("Unexpected input schema.")
        if tool.name == SILENCE:
            if fields:
                raise ValueError("Silence should take no arguments.")
        elif (set(fields) != {"lang", "scene", "space"}
              or any(not isinstance(f, dict) or f.get("type") != "string"
                     or not isinstance(f.get("enum"), list) or not f["enum"]
                     for f in fields.values())
              or "en" not in fields["lang"]["enum"] or "grove" not in fields["space"]["enum"]):
            raise ValueError("Unexpected reading options.")
    if mode == "discover":
        return
    name, arguments = request_for(mode)
    check(mode, await session.call_tool(name, arguments))


async def run(mode):
    import httpx
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    headers = {"DNT": "1", "Sec-GPC": "1", "User-Agent": "StillIsleExample/1.0"}
    async with httpx.AsyncClient(headers=headers, follow_redirects=False, timeout=12) as client:
        async with streamable_http_client(URL, http_client=client, terminate_on_close=False) as io:
            async with ClientSession(io[0], io[1]) as session:
                await check_session(session, mode)


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=list(MESSAGES))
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
    print("OK: " + MESSAGES[options.mode])
    return 0


if __name__ == "__main__":
    sys.exit(main())
