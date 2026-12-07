# gmail-calendar — MCP server for Gmail drafts and Google Calendar

Exercise 03 · group **biu-yayo** · Yaakov Geppert & Yoav Haramaty

An MCP server, written in Python with FastMCP and run with `uv`, that gives any AI agent
(Claude Code, agy, Codex) six Gmail and Calendar tools. The agent understands the request
and picks a tool; the server only calls the Google API. Requirements are in [PRD.md](PRD.md).

| Tool | What it does |
|------|--------------|
| `search_emails` | Search Gmail (Gmail search syntax) |
| `read_email` | Read one message |
| `create_draft` | Create a **draft** (never sends) |
| `list_events` | Upcoming calendar events |
| `find_free_slots` | Free time on a given day |
| `create_event` | Add a calendar event |

There is intentionally **no send or delete tool**.

## Result

The exercise prompt, run in Claude Code:

```
Write a Gmail draft to myself with the subject "L06 test" and add a calendar
event for today, 4 hours from now, called "MCP works".
```

**Gmail — the draft created by `create_draft`:**

![Gmail draft](screenshots/gmail-draft.png)

**Google Calendar — the event created by `create_event`:**

![Calendar event](screenshots/calendar-event.png)

**Claude Code — the server connected (`/mcp`) and the tool calls:**

![Claude Code](screenshots/claude-code.png)

## Project structure

```
mcp-gmail-calendar/
├── server.py        # the MCP server: 6 tools
├── google_auth.py   # loads token.json from GOOGLE_PRIVATE_DIR
├── pyproject.toml   # dependencies (mcp<2, google-api-python-client, ...)
├── PRD.md
├── README.md
├── screenshots/
└── .gitignore       # blocks token.json and client_secret*.json
```

Secrets live **outside** the repo, in a private folder (the one from L05):

```
~/my-private/
├── client_secret_....json   # OAuth client (Desktop app) from Google Cloud
└── token.json               # created on first login
```

## Setup

1. Install [uv](https://docs.astral.sh/uv/), then:
   ```bash
   uv sync
   ```
2. In Google Cloud Console: enable the **Gmail API** and **Google Calendar API**, create an
   OAuth client of type *Desktop app*, and download `client_secret_....json` into your private folder.
3. Log in once, which creates `token.json`:
   ```bash
   GOOGLE_PRIVATE_DIR=~/my-private uv run google_auth.py
   ```

## Register the server with an agent

**Claude Code:**
```bash
claude mcp add gmail-calendar --scope user \
  -e GOOGLE_PRIVATE_DIR=$HOME/my-private \
  -- uv run --directory /full/path/to/mcp-gmail-calendar server.py
```
Then type `/mcp` in Claude Code. You should see `gmail-calendar ✔ 6 tools`.

**agy / any host with a JSON config (`mcp_config.json`):**
```json
{
  "mcpServers": {
    "gmail-calendar": {
      "command": "uv",
      "args": ["run", "--directory", "/full/path/to/mcp-gmail-calendar", "server.py"],
      "env": { "GOOGLE_PRIVATE_DIR": "/full/path/to/my-private" }
    }
  }
}
```

## Safety

- Drafts only: the agent prepares, a human sends.
- Secrets never enter the repo (`GOOGLE_PRIVATE_DIR` + `.gitignore`).
- All times use Asia/Jerusalem.
