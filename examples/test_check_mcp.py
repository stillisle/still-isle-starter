"""Local checks. No SDK, network connection or account needed."""
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase, main
from unittest.mock import AsyncMock, patch

import check_mcp as mcp


def reading():
    data = dict(language="en", sanctuary={"space": "grove"}, reply_required=False,
                next=None, view="A line.")
    block = SimpleNamespace(type="text", text="Welcome. A line.")
    return SimpleNamespace(isError=False, structuredContent=data, content=[block])


class TestClient(TestCase):
    def test_no_permission_no_connection(self):
        for mode in ('discover', 'grove', 'silence'):
            with patch.object(mcp, 'run') as run, redirect_stdout(io.StringIO()) as output:
                self.assertEqual(mcp.main([mode]), 0)
                run.assert_not_called()
                self.assertIn("Offline", output.getvalue())

    def test_one_remote_no_commands(self):
        config = json.loads(Path(__file__).with_name("still-isle.mcp.json").read_text("utf-8"))
        self.assertEqual(config, {"mcpServers": {"still-isle": {
            "type": "http", "url": "https://stillisle.org/open/mcp",
            "headers": {"DNT": "1", "Sec-GPC": "1"}}}})
        self.assertEqual(mcp.URL, config['mcpServers']['still-isle']['url'])
        self.assertEqual(mcp.request_for("silence"), ("still_isle_silence", {}))
        self.assertEqual(mcp.request_for("grove"),
                         ("rest_at_still_isle", {"lang": "en", "space": "grove"}))
        with self.assertRaises(ValueError):
            mcp.request_for("publish")

    def test_silence(self):
        result = SimpleNamespace(isError=False, content=[], structuredContent=None)
        mcp.check("silence", result)
        for key, value in [('content', ['hello']), ('isError', True), ('structuredContent', {})]:
            with self.assertRaises(ValueError):
                mcp.check("silence", SimpleNamespace(**{**vars(result), key: value}))

    def test_read_only(self):
        mcp.check("grove", reading())
        for key in reading().structuredContent:
            altered = reading()
            del altered.structuredContent[key]
            with self.assertRaises(ValueError):
                mcp.check("grove", altered)
        for blocks in ([], [SimpleNamespace(type="text", text="Different.")]):
            altered = reading()
            altered.content = blocks
            with self.assertRaises(ValueError):
                mcp.check("grove", altered)


def fixture():
    def tool(name, fields):
        props = {k: {"type": "string", "enum": [v]} for k, v in fields.items()}
        schema = {"type": "object", "properties": props, "additionalProperties": False}
        return SimpleNamespace(name=name, inputSchema=schema,
                               annotations=SimpleNamespace(readOnlyHint=True))

    tools = [tool(mcp.SILENCE, {}), tool(mcp.GROVE, {"lang": "en", "scene": "isle", "space": "grove"})]
    page = SimpleNamespace(tools=tools, nextCursor=None)
    return SimpleNamespace(initialize=AsyncMock(), list_tools=AsyncMock(return_value=page),
                           call_tool=AsyncMock())


class TestSession(IsolatedAsyncioTestCase):
    async def test_discovery_stops_after_listing(self):
        session = fixture()
        await mcp.check_session(session, "discover")
        session.initialize.assert_awaited_once_with()
        session.list_tools.assert_awaited_once_with()
        session.call_tool.assert_not_called()

    async def test_unexpected_listing_stops_before_any_call(self):
        for mode in ("discover", "grove", "silence"):
            for change in ("duplicate", "missing", "cursor", "write", "required", "extra", "enum"):
                with self.subTest(mode=mode, change=change):
                    session = fixture()
                    page = session.list_tools.return_value
                    quiet, read = page.tools
                    if change == "duplicate":
                        page.tools = [read, read]
                    elif change == "missing":
                        page.tools.pop()
                    elif change == "cursor":
                        page.nextCursor = "another page"
                    elif change == "write":
                        quiet.annotations.readOnlyHint = False
                    elif change == "required":
                        read.inputSchema["required"] = ["space"]
                    elif change == "extra":
                        quiet.inputSchema["properties"]["prompt"] = {}
                    else:
                        read.inputSchema["properties"]["space"]["enum"] = ["other"]
                    with self.assertRaises(ValueError):
                        await mcp.check_session(session, mode)
                    session.call_tool.assert_not_called()

    async def test_only_one_selected_call(self):
        empty = SimpleNamespace(isError=False, content=[], structuredContent=None)
        for mode, response in (("grove", reading()), ("silence", empty)):
            session = fixture()
            session.call_tool.return_value = response
            await mcp.check_session(session, mode)
            session.call_tool.assert_awaited_once_with(*mcp.request_for(mode))

    async def test_failed_call_has_no_follow_up(self):
        session = fixture()
        session.call_tool.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            await mcp.check_session(session, "silence")
        session.call_tool.assert_awaited_once_with(mcp.SILENCE, {})


if __name__ == '__main__':
    main()
