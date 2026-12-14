# trello-rogue-mcp

Local MCP server for Trello actions the official Trello connector can't do (e.g.
setting a due date), and quieter replacements (no card noise in the chat) for
some other existing actions.

## Tools

- `trello_ping()` - checks that the server can reach Trello with the key and
  token. Returns `{"ok": true, "username": ...}`.
- `trello_create_card(list, name, desc="", due=None)` - create a card at
  the bottom of a list.
- `trello_update_card(card, name, desc, due, due_complete)` - change only
  the fields passed. `due=""` clears the due date; leaving `due` out keeps it.
- `trello_move_card(card, list, pos="top")` - move a card to another list
  on the same board.
- `trello_list_cards(board, include_desc=False)` - the open cards on a
  board, each with its list name, due date and short URL.
- `trello_list_boards()` - the open boards you can see, with id, name and
  short URL.
- `trello_find_card(text, board=None)` - open cards whose title or
  description contains a text (case-insensitive), descriptions included.
  Without `board` it searches every open board and adds the board name to
  each match.
- `trello_edit_card_desc(card, old, new)` - replace one exact piece of a
  card's description (it must appear once); the rest stays untouched.
- `trello_list_comments(board, since=None)` - comments on a board's cards,
  newest first, with card, author, date and text.
- `trello_list_lists(board)` - the open lists on a board, in order, with
  the ids that `trello_create_card` and `trello_move_card` need.
- `trello_update_board_desc(board, desc)` - replace a board's description.

`card` takes a card id, short link, `https://trello.com/c/...` URL or
connector ARI. `list` takes a list id or connector ARI. `board` takes a board
id, short link, `https://trello.com/b/...` URL or connector ARI. Dates are ISO
8601 UTC. The server also sends instructions telling the model to prefer
these tools over the official Trello connector for listing boards,
listing, finding and writing cards and reading comments (no card shown in the chat).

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
