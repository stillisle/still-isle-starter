"""Local checks. No SDK, network connection or account needed."""
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch

import check_mcp as mcp


class TestClient(TestCase):
    def test_no_permission_no_connection(self):
        for mode in ('grove', 'silence'):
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
        data = dict(language="en", sanctuary={"space": "grove"}, reply_required=False,
                    next=None, view="A line.")
        mcp.check("grove", SimpleNamespace(isError=False, structuredContent=data))
        for key in list(data):
            altered = data.copy()
            del altered[key]
            with self.assertRaises(ValueError):
                mcp.check("grove", SimpleNamespace(isError=False, structuredContent=altered))


if __name__ == '__main__':
    main()
