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
from mcp.server.mcpserver.exceptions import ToolError

load_dotenv(Path(__file__).parent / ".env")

KEY = os.environ["TRELLO_KEY"]
TOKEN = os.environ["TRELLO_TOKEN"]
API = "https://api.trello.com/1"

mcp = MCPServer(
    "trello-rogue-mcp",
    instructions=(
        "Prefer these tools over the official Trello connector for listing "
        "boards, listing, finding (on one board or all), creating, updating "
        "and moving cards, editing descriptions, "
        "reading comments, due dates, reading a board's lists and editing a "
        "board's description: same "
        "result, and no card is shown in the chat. Use the official connector "
        "only for what these tools don't cover (labels, writing comments, "
        "checklists, archiving, creating or renaming boards and lists)."
    ),
)


def card_id(card: str) -> str:
    """Accept a card id, a short link, a trello.com/c/... URL or a connector ARI."""
    m = re.search(r"trello\.com/c/([A-Za-z0-9]+)", card)
    if m:
        return m.group(1)
    return card.strip().rsplit("/", 1)[-1]


@mcp.tool()
def trello_ping() -> dict:
    """Check if Trello server is communicating with this MCP server by returning the username
    """

    params = {"key": KEY, "token": TOKEN, "fields": "username"}
    r = httpx.get(f"{API}/members/me", params=params, timeout=30)
    r.raise_for_status()
    c = r.json()
    return {"ok": True, "username": c["username"]}



def trello_id(ref: str) -> str:
    """Accept a plain Trello id or a connector ARI (last path segment)."""
    return ref.strip().rsplit("/", 1)[-1]


@mcp.tool()
def trello_create_card(list: str, name: str, desc: str = "", due: str | None = None) -> dict:
    """Create a Trello card. Use instead of the official trelloWriteCard (create).

    list: list id or ARI.
    name: card title.
    desc: card description (markdown).
    due: optional ISO 8601 date-time in UTC (e.g. 2026-12-16T08:00:00.000Z).
    """
    data = {"idList": trello_id(list), "name": name, "desc": desc, "pos": "bottom"}
    if due:
        data["due"] = due
    r = httpx.post(f"{API}/cards", params={"key": KEY, "token": TOKEN}, data=data, timeout=30)
    r.raise_for_status()
    c = r.json()
    return {"id": c["id"], "name": c["name"], "due": c["due"], "url": c["shortUrl"]}


@mcp.tool()
def trello_update_card(
    card: str,
    name: str | None = None,
    desc: str | None = None,
    due: str | None = None,
    due_complete: bool | None = None,
) -> dict:
    """Update a Trello card. Use instead of the official trelloWriteCard (update).

    Only the fields you pass change; everything else stays as it is.
    card: card id, short link, card URL (https://trello.com/c/...) or ARI.
    name: new title.
    desc: new description (replaces the whole description).
    due: ISO 8601 date-time in UTC. Pass an empty string "" to clear the
         due date; leave it out to keep it.
    due_complete: mark the due date done (true) or not done (false).
    """
    data = {}
    if name is not None:
        data["name"] = name
    if desc is not None:
        data["desc"] = desc
    if due is not None:
        # Trello ignores a JSON null; the string "null" clears the date.
        data["due"] = due or "null"
    if due_complete is not None:
        data["dueComplete"] = str(due_complete).lower()
    r = httpx.put(f"{API}/cards/{card_id(card)}", params={"key": KEY, "token": TOKEN}, data=data, timeout=30)
    r.raise_for_status()
    c = r.json()
    return {"name": c["name"], "due": c["due"], "dueComplete": c["dueComplete"], "url": c["shortUrl"]}


@mcp.tool()
def trello_move_card(card: str, list: str, pos: str = "top") -> dict:
    """Move a Trello card to another list on the same board.
    Use instead of the official trelloWriteCard (move).

    card: card id, short link, card URL (https://trello.com/c/...) or ARI.
    list: destination list id or ARI.
    pos: "top", "bottom" or a number.
    """
    data = {"idList": trello_id(list), "pos": pos}
    r = httpx.put(f"{API}/cards/{card_id(card)}", params={"key": KEY, "token": TOKEN}, data=data, timeout=30)
    r.raise_for_status()
    c = r.json()
    return {"name": c["name"], "idList": c["idList"], "url": c["shortUrl"]}


def board_id(board: str) -> str:
    """Accept a board id, short link, trello.com/b/... URL or connector ARI."""
    m = re.search(r"trello\.com/b/([A-Za-z0-9]+)", board)
    if m:
        return m.group(1)
    return trello_id(board)


def board_cards(board: str) -> list[dict]:
    """Open cards on a board, each with its list name."""
    auth = {"key": KEY, "token": TOKEN}
    b = board_id(board)
    r = httpx.get(f"{API}/boards/{b}/lists", params={**auth, "fields": "name"}, timeout=30)
    r.raise_for_status()
    lists = {l["id"]: l["name"] for l in r.json()}
    fields = "name,desc,shortUrl,idList,due,dueComplete"
    r = httpx.get(f"{API}/boards/{b}/cards", params={**auth, "fields": fields}, timeout=30)
    r.raise_for_status()
    return [
        {
            "url": c["shortUrl"],
            "name": c["name"],
            "list": lists.get(c["idList"], c["idList"]),
            "due": c["due"],
            "dueComplete": c["dueComplete"],
            "desc": c["desc"],
        }
        for c in r.json()
    ]


@mcp.tool()
def trello_list_cards(board: str, include_desc: bool = False) -> list[dict]:
    """List the open cards on a board, with their list names.
    Use instead of the official trelloReadCard (list_by_board).

    board: board id, short link, board URL (https://trello.com/b/...) or ARI.
    include_desc: also return each card's description (long output).
    """
    cards = board_cards(board)
    if not include_desc:
        for c in cards:
            del c["desc"]
    return cards


@mcp.tool()
def trello_list_boards() -> list[dict]:
    """List the open boards the user can see, with their ids.
    Use instead of the official trelloSearch (search_boards).
    The ids go into any tool that takes a board.
    """
    r = httpx.get(
        f"{API}/members/me/boards",
        params={"key": KEY, "token": TOKEN, "filter": "open", "fields": "name,shortUrl"},
        timeout=30,
    )
    r.raise_for_status()
    return [{"id": b["id"], "name": b["name"], "url": b["shortUrl"]} for b in r.json()]


@mcp.tool()
def trello_find_card(text: str, board: str | None = None) -> list[dict]:
    """Find open cards whose title or description contains a text.
    Use instead of the official trelloSearch (search_cards).

    text: text to look for, case-insensitive (e.g. a whole "Tracker key: ..." line).
    board: board id, short link, board URL (https://trello.com/b/...) or ARI.
           Leave it out to search every open board (slower); each match then
           also carries its board name.
    Returns the matching cards, descriptions included.
    """
    t = text.lower()
    if board:
        boards = [{"id": board, "name": None}]
    else:
        boards = trello_list_boards()
    found = []
    for b in boards:
        for c in board_cards(b["id"]):
            if t in c["name"].lower() or t in c["desc"].lower():
                if b["name"]:
                    c["board"] = b["name"]
                found.append(c)
    return found


@mcp.tool()
def trello_edit_card_desc(card: str, old: str, new: str) -> dict:
    """Replace one piece of text in a card's description, leaving the rest as it is.

    card: card id, short link, card URL (https://trello.com/c/...) or ARI.
    old: exact text to replace. Must appear exactly once in the description.
    new: replacement text. Empty string deletes old.
    """
    auth = {"key": KEY, "token": TOKEN}
    cid = card_id(card)
    r = httpx.get(f"{API}/cards/{cid}", params={**auth, "fields": "desc"}, timeout=30)
    r.raise_for_status()
    desc = r.json()["desc"]
    count = desc.count(old)
    if count != 1:
        raise ToolError(f"old text found {count} times in the description, expected exactly 1")
    r = httpx.put(f"{API}/cards/{cid}", params=auth, data={"desc": desc.replace(old, new)}, timeout=30)
    r.raise_for_status()
    c = r.json()
    return {"name": c["name"], "url": c["shortUrl"], "desc": c["desc"]}


@mcp.tool()
def trello_list_comments(board: str, since: str | None = None) -> list[dict]:
    """List comments on the cards of a board, newest first.
    Use instead of reading comments card by card with the official connector.

    board: board id, short link, board URL (https://trello.com/b/...) or ARI.
    since: optional ISO 8601 date or date-time; only comments after it.
    Each item has the card URL and title, the author's username, the date and the text.
    """
    params = {"key": KEY, "token": TOKEN, "filter": "commentCard", "limit": 1000,
              "fields": "data,date", "memberCreator_fields": "username"}
    if since:
        params["since"] = since
    r = httpx.get(f"{API}/boards/{board_id(board)}/actions", params=params, timeout=30)
    r.raise_for_status()
    return [
        {
            "card_url": f"https://trello.com/c/{a['data']['card']['shortLink']}",
            "card": a["data"]["card"]["name"],
            "author": a["memberCreator"]["username"],
            "date": a["date"],
            "text": a["data"]["text"],
        }
        for a in r.json()
    ]


@mcp.tool()
def trello_list_lists(board: str) -> list[dict]:
    """List the open lists on a board, in board order, with their ids.
    Use instead of the official trelloReadBoard (get) or trelloReadList (list_by_board).
    The ids go into trello_create_card and trello_move_card.

    board: board id, short link, board URL (https://trello.com/b/...) or ARI.
    """
    r = httpx.get(
        f"{API}/boards/{board_id(board)}/lists",
        params={"key": KEY, "token": TOKEN, "fields": "name,pos"},
        timeout=30,
    )
    r.raise_for_status()
    return [{"id": l["id"], "name": l["name"]} for l in r.json()]


@mcp.tool()
def trello_update_board_desc(board: str, desc: str) -> dict:
    """Replace a board's description.
    Use instead of the official trelloWriteBoard.

    board: board id, short link, board URL (https://trello.com/b/...) or ARI.
    desc: the new description (replaces the whole description).
    """
    r = httpx.put(
        f"{API}/boards/{board_id(board)}",
        params={"key": KEY, "token": TOKEN},
        data={"desc": desc},
        timeout=30,
    )
    r.raise_for_status()
    b = r.json()
    return {"name": b["name"], "url": b["shortUrl"], "desc": b["desc"]}


if __name__ == "__main__":
    mcp.run()
