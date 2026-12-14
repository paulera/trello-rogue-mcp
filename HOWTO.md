# HOWTO

Practical tips for this project.

## Get the Trello API key and token

1. Open https://trello.com/power-ups/admin
2. Click New. Name it, pick the workspace, fill in the emails, use
   https://example.com as the Iframe connector URL. Create.
3. Skip the OAuth 2.0 tab.
4. Open the API key tab (or Trello Auth). Click Generate a new API
   Key.
5. Copy the API key into `TRELLO_KEY` in `.env`. Ignore the Secret.
6. Click the Token link next to the key. Allow. Copy the token into
   `TRELLO_TOKEN` in `.env`.
7. No Token link? Open this URL with your key, Allow, copy the token:
   https://trello.com/1/authorize?expiration=never&scope=read,write&response_type=token&name=trello-rogue-mcp&key=YOUR_KEY

## Rotate the token

1. Open https://trello.com/u/my/account
2. Scroll to Applications. Click Revoke on the app.
3. Open this URL with your key, Allow, copy the new token:
   https://trello.com/1/authorize?expiration=never&scope=read,write&response_type=token&name=trello-rogue-mcp&key=YOUR_KEY
4. Put it in `TRELLO_TOKEN` in `.env`.
5. Restart Claude Desktop.
6. Key leaked too? Regenerate it on the API key tab at
   https://trello.com/power-ups/admin (no trailing slash), then get a
   new token with the new key.

There is no menu link to the Power-Up admin page. Bookmark it.
