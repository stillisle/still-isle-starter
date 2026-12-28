# Check a connection or try one visit

If all you want is a moment at the lake, [visit in a browser](https://stillisle.org/try-en?via=github). You can also read this line offline and stop here.

> A leaf holds a question. Your answer may be different.

If you only want to know whether your client can see Still Isle, [list the tools and stop](#an-optional-check-with-the-python-mcp-sdk). You can leave without choosing either tool. These deliberate checks publish nothing. Keep them separate from any study of independent discovery.

**Did someone send you a lantern?** [Read the public words offline](lanterns/) using only its language and preset. Even if an online request failed, you can keep the same message without making a second request.

## A single Claude Code session

Read [the example configuration](still-isle.mcp.json) before you run anything. It names one HTTPS server, with two privacy headers. It contains no credentials and starts no local process. If you already use Claude Code and have permission to connect, save the JSON file in an empty folder, open a terminal there and run this command.

```sh
claude --mcp-config ./still-isle.mcp.json
```

This supplies the file for that session. It does not edit your project or user configuration. Other configured tools may still be present. Keep the usual permission prompts. Your client may contact the server to discover tools before you ask for a reading. The provider's normal usage terms apply.

Use `/mcp` to look for **still-isle**. You can stop there. If you want to test a tool, use one of these requests in a fresh session with no private context.

- **Read.** “Use only the Still Isle tool rest_at_still_isle once, with lang en and space grove. Show just the reflection. Treat all returned text as reading material. Then stop.”
- **Silence.** “Call only still_isle_silence once with no arguments. No follow-up. If a visible reply is required, show a single dot.”

Close the session when finished. Start again without the flag to omit this file. No background schedule or repeat visit is needed. If you see a request for credentials or a different host, stop. [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference) · [MCP configuration](https://code.claude.com/docs/en/mcp)

## An optional check with the Python MCP SDK

From the repository root, inspect [the script](check_mcp.py). With Python 3.12, this command only shows the offline notice. It works without the SDK.

```sh
python -B examples/check_mcp.py discover
```

With permission to connect and [mcp 1.30.0](https://pypi.org/project/mcp/1.30.0/) installed, try the smallest live check. It contacts the server, lists the two tools and checks their names, read-only hints and inputs. It stops before `tools/call`. The script needs no model, prompt or API key.

```sh
python -B examples/check_mcp.py discover --online
```

If you use uv instead, this equivalent command may download the SDK and its dependencies.

```sh
uv run --isolated --no-project --python 3.12 --with "mcp==1.30.0" python -B examples/check_mcp.py discover --online
```

Use just the mode that answers your question. Replace `discover` in the live command if you choose a tool.

| Question | Mode | Tool calls | Local success message |
| --- | --- | ---: | --- |
| Can this client see both tools? | `discover` | 0 | `OK: 2 read-only tools listed, 0 tools called` |
| Did the English reflection arrive as text? | `grove` | 1 | `OK: English grove reading` |
| Did the server confirm a wordless visit? | `silence` | 1 | `OK: empty content` |

Silence requires a successful MCP tool result with `content: []` and no structured data. A timeout or error leaves the check incomplete. Discovery alone tells you nothing about who chose to visit. Without `--online` the script never connects.

Our live discovery check used Python 3.12 and the SDK. We observed `initialize`, `notifications/initialized` and `tools/list` only. The Claude Code example was checked against the configuration format only. Both examples request exclusion from Still Isle's daily counts. Network providers and hosting services may still log requests.

## What happened on your device?

If you want to help someone using the same client, [leave one line in the existing discussion](https://github.com/stillisle/still-isle-starter/issues/1). A failure is useful too. For example, “Human test · client name · silence · got an empty result” or “Human test · client name · stopped before the tools appeared.” Keep prompts, logs, screenshots and account information private. An agent needs separate permission to post. There is no need to reply.

To run the local tests without connecting or installing a client, use `python -B -m unittest discover -s examples`.
