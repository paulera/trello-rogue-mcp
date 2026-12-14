# trello-rogue-mcp

Local MCP server for Trello actions the official Trello connector can't do.

## Tools

- `ping()` - checks that the server can reach Trello with the key and
  token. Returns `{"ok": true, "username": ...}`.
- `set_card_due(card, due=None, due_complete=None)` - set or clear a card's due date.
  `card` takes a card id, short link, `https://trello.com/c/...` URL or connector ARI.
  `due` is ISO 8601 UTC. Empty or null clears the date, so a call with only
  `due_complete` also clears it.

## Setup

1. Install uv: https://docs.astral.sh/uv/getting-started/installation/
2. Get a Trello API key and token: see [HOWTO.md](HOWTO.md).
3. Copy `.env.example` to `.env` and fill in the key and token.
4. Add this to the `mcpServers` block of the Claude Desktop config
   and restart Claude. The config file is at:
   - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - Windows: `%APPDATA%\Claude\claude_desktop_config.json`
   - Linux: `~/.config/Claude/claude_desktop_config.json`

```json
"trello-rogue-mcp": {
  "command": "<uv path>",
  "args": ["run", "--script", "<project path>/server.py"]
}
```

Replace `<uv path>` and `<project path>` with absolute paths in your
environment: Claude Desktop may not see your shell's PATH. Find uv with
`which uv` (macOS, Linux) or `where uv` (Windows).

With Claude Code (any OS), one command replaces the config file:

```
claude mcp add --scope user trello-rogue-mcp -- uv run --script <project path>/server.py
```

5. Check it works by asking Claude:

```
Use the trello-rogue-mcp MCP server to ping Trello and confirm what
is the username provided by it. Do not infer from my username, use what
the MCP server replies.
```

## Files

- `server.py` - the whole server.
- `.env.example` - template for `.env`.
- [HOWTO.md](HOWTO.md) - practical tips: key and token, token rotation.
- `AGENTS.md` - rules for coding agents working on this project.

## Reaching Trello API manually

Using Python REPL:

Run the REPL with `uv run --with httpx --with python-dotenv python` and paste these commands:

```python
import os, httpx
from dotenv import load_dotenv
load_dotenv(".env")
API = "https://api.trello.com/1"
params = {"key": os.environ["TRELLO_KEY"], "token": os.environ["TRELLO_TOKEN"], "fields": "username"}
r = httpx.get(f"{API}/members/me", params=params, timeout=30)
r.status_code, r.json()
```
