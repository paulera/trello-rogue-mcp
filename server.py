#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp>=2,<3", "httpx", "python-dotenv"]
# ///
"""
my own trello MCP server to allow agents to do stuff that the
official Trello connector can't do.
"""

import os
import re
from pathlib import Path

import httpx
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

load_dotenv(Path(__file__).parent / ".env")

KEY = os.environ["TRELLO_KEY"]
TOKEN = os.environ["TRELLO_TOKEN"]
API = "https://api.trello.com/1"

mcp = MCPServer("trello-rogue-mcp")


def card_id(card: str) -> str:
    """Accept a card id, a short link, a trello.com/c/... URL or a connector ARI."""
    m = re.search(r"trello\.com/c/([A-Za-z0-9]+)", card)
    if m:
        return m.group(1)
    return card.strip().rsplit("/", 1)[-1]


@mcp.tool()
def set_card_due(card: str, due: str | None = None, due_complete: bool | None = None) -> dict:
    """Set or clear a Trello card's due date.

    card: card id, short link, card URL (https://trello.com/c/...) or ARI.
    due: ISO 8601 date-time in UTC (e.g. 2026-12-16T08:00:00.000Z).
         Leave empty or null to remove the due date.
    due_complete: optionally mark the due date done (true) or not done (false).
    """
    # Trello ignores a JSON null; the query string "due=null" clears the date.
    params = {"key": KEY, "token": TOKEN, "due": due or "null"}
    if due_complete is not None:
        params["dueComplete"] = str(due_complete).lower()
    r = httpx.put(f"{API}/cards/{card_id(card)}", params=params, timeout=30)
    r.raise_for_status()
    c = r.json()
    return {"name": c["name"], "due": c["due"], "dueComplete": c["dueComplete"], "url": c["shortUrl"]}

@mcp.tool()
def ping() -> dict:
    """Check if Trello server is communicating with this MCP server by returnig the username
    """

    params = {"key": KEY, "token": TOKEN, "fields": "username"}
    r = httpx.get(f"{API}/members/me", params=params, timeout=30)
    r.raise_for_status()
    c = r.json()
    return {"ok": True, "username": c["username"]}



if __name__ == "__main__":
    mcp.run()
