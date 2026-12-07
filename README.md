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

The exercise task:

```
Write a Gmail draft to myself with the subject "L06 test" and add a calendar
event for today, 4 hours from now, called "MCP works".
```

**Claude Code — the agent chose the tools itself.** The server is registered
(`claude mcp list` → `✔ Connected`); given the prompt in plain English, Claude Code
picked `create_draft` and `create_event` from the server's menu. Run on 2026-12-07
at 11:23 (output of `claude -p`, recipient address replaced with `<me>`):

![Claude Code run](screenshots/claude-code.png)

**Gmail — the "L06 test" draft:**

![Gmail draft](screenshots/gmail-draft.png)

**Google Calendar — the "MCP works" event, 4 hours after the run:**

![Calendar event](screenshots/calendar-event.png)

*(Other mailbox and calendar items are blanked out for privacy. The Gmail and
Calendar screenshots are from the first run at 11:06, made with
[test_client.py](test_client.py); the Claude Code run at 11:23 created a second
draft and event the same way, at 15:23, which were then removed to avoid duplicates.)*

### Protocol-level test

[test_client.py](test_client.py) starts the server over stdio exactly like an agent
does and calls the tools directly — useful to check the server without a model:

```
tools/list   -> ['search_emails', 'read_email', 'create_draft', 'list_events', 'find_free_slots', 'create_event']
create_draft -> {"subject": "L06 test", "status": "draft created (not sent)", ...}
create_event -> {"summary": "MCP works", "start": "2026-12-07T15:06:00+02:00", "end": "2026-12-07T16:06:00+02:00", ...}
```

## Project structure

```
mcp-gmail-calendar/
├── server.py        # the MCP server: 6 tools
├── google_auth.py   # loads token.json from GOOGLE_PRIVATE_DIR
├── test_client.py   # MCP client: runs the exercise end to end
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
Reviewed and tested by Yoav Haramaty
