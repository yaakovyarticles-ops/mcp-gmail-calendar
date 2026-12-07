# PRD — gmail-calendar MCP Server

**Course:** AI Agents & Vibe Coding (361.1005), Exercise 03 · **Group:** biu-yayo
**Team:** Yaakov Geppert, Yoav Haramaty

## 1. Problem
In L05 we built `main.py`, a fixed program that creates one Gmail draft and one
calendar event. Every new request (search mail, check whether the calendar is busy)
needs a new prompt and a new program. The tools are locked to one script and one agent.

## 2. Goal
Wrap the same Google APIs in an **MCP server** so that any MCP host (Claude Code,
agy, Codex) can use them in free language. The model chooses the tool; the server
only executes it.

**Success criterion (the exercise):** from Claude Code, the prompt
> Write a Gmail draft to myself with the subject "L06 test" and add a calendar
> event for today, 4 hours from now, called "MCP works".

produces a real draft in Gmail and a real event in Google Calendar, through the
`create_draft` and `create_event` tools.

## 3. Users
- The student, talking to an agent in plain language.
- The agent (MCP host), which reads the tool menu and calls tools.

## 4. Functional requirements
| # | Tool | Google API | Behaviour |
|---|------|------------|-----------|
| F1 | `search_emails(query, max_results)` | `users.messages.list/get` | Search with Gmail syntax; return id, from, subject, date, snippet |
| F2 | `read_email(message_id)` | `users.messages.get` | Return headers + plain-text body |
| F3 | `create_draft(to, subject, body)` | `users.drafts.create` | Create a **draft only**; `to="me"` resolves to the user's address |
| F4 | `list_events(days_ahead, max_results)` | `events.list` | Upcoming events on the primary calendar |
| F5 | `find_free_slots(date, duration_minutes, day_start, day_end)` | `freebusy.query` | Free gaps of at least the given length |
| F6 | `create_event(summary, start, end, description)` | `events.insert` | New event; default length 1 hour |

## 5. Non-functional requirements
- **Safety:** no tool sends or deletes anything (`users.messages.send` is not exposed). The agent prepares, a human sends.
- **Secrets:** `client_secret*.json` and `token.json` stay in a private folder outside the repo, located by `GOOGLE_PRIVATE_DIR`. `.gitignore` blocks them as a safety net.
- **Time zone:** Asia/Jerusalem for every time input and output.
- **Stack:** Python, FastMCP (`mcp` SDK v1), run with `uv`, stdio transport.
- **Scopes:** `gmail.modify`, `calendar` (same as L05; no new secret).

## 6. Architecture
```
You ── Claude Code (Host + MCP client) ──stdio── server.py (gmail-calendar, no model)
                    │                                   │
               Claude model                      google_auth.py + token.json
                                                        │
                                              Gmail API · Calendar API
```
The model lives on the client side only; the server is a toolbox.

## 7. Out of scope
Sending or deleting mail, deleting or editing events, attachments, multiple calendars,
remote (HTTP) transport.

## 8. Acceptance tests
1. `/mcp` in Claude Code shows `gmail-calendar ✔ 6 tools`.
2. The exercise prompt creates the "L06 test" draft and the "MCP works" event 4 hours from now (screenshots in README).
3. Asking the agent to *send* an email results in a draft only — there is no send tool.
4. `git status` never shows `token.json` or `client_secret*.json`.
