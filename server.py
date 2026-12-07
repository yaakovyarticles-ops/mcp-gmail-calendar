"""gmail-calendar: an MCP server that exposes Gmail and Google Calendar tools.

Run by the agent over stdio:  uv run server.py
There is deliberately NO tool that sends or deletes anything.
The agent prepares; a human sends.
"""

from __future__ import annotations

import base64
from datetime import datetime, timedelta
from email.message import EmailMessage
from zoneinfo import ZoneInfo

from mcp.server.fastmcp import FastMCP

from google_auth import calendar_service, gmail_service

TZ_NAME = "Asia/Jerusalem"
TZ = ZoneInfo(TZ_NAME)

mcp = FastMCP("gmail-calendar")


def _parse_dt(value: str) -> datetime:
    """Parse an ISO date-time; naive values are taken as Asia/Jerusalem."""
    dt = datetime.fromisoformat(value)
    return dt if dt.tzinfo else dt.replace(tzinfo=TZ)


def _header(headers: list[dict], name: str) -> str:
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def _decode_body(payload: dict) -> str:
    """Return the first text/plain part of a Gmail message payload."""
    if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", "replace")
    for part in payload.get("parts", []) or []:
        text = _decode_body(part)
        if text:
            return text
    return ""


# ---------------------------------------------------------------- Gmail tools


@mcp.tool()
def search_emails(query: str, max_results: int = 10) -> list[dict]:
    """Search the user's Gmail. `query` uses Gmail search syntax
    (e.g. 'from:dana subject:report newer_than:7d'). Returns id, from, subject,
    date and a short snippet for each match."""
    svc = gmail_service()
    res = svc.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
    out = []
    for m in res.get("messages", []):
        msg = svc.users().messages().get(
            userId="me", id=m["id"], format="metadata",
            metadataHeaders=["From", "Subject", "Date"],
        ).execute()
        headers = msg.get("payload", {}).get("headers", [])
        out.append({
            "id": m["id"],
            "from": _header(headers, "From"),
            "subject": _header(headers, "Subject"),
            "date": _header(headers, "Date"),
            "snippet": msg.get("snippet", ""),
        })
    return out


@mcp.tool()
def read_email(message_id: str) -> dict:
    """Read one Gmail message by its id (from search_emails) and return its
    headers and plain-text body."""
    msg = gmail_service().users().messages().get(userId="me", id=message_id, format="full").execute()
    headers = msg.get("payload", {}).get("headers", [])
    return {
        "id": message_id,
        "from": _header(headers, "From"),
        "to": _header(headers, "To"),
        "subject": _header(headers, "Subject"),
        "date": _header(headers, "Date"),
        "body": _decode_body(msg.get("payload", {})),
    }


@mcp.tool()
def create_draft(to: str, subject: str, body: str) -> dict:
    """Create a Gmail DRAFT (it is not sent). Use 'me' as `to` to address the
    user themself. Returns the draft id."""
    svc = gmail_service()
    if to.strip().lower() == "me":
        to = svc.users().getProfile(userId="me").execute()["emailAddress"]
    message = EmailMessage()
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    draft = svc.users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()
    return {"draft_id": draft["id"], "to": to, "subject": subject, "status": "draft created (not sent)"}


# ------------------------------------------------------------- Calendar tools


@mcp.tool()
def list_events(days_ahead: int = 7, max_results: int = 20) -> list[dict]:
    """List upcoming events on the primary Google Calendar, from now until
    `days_ahead` days ahead. Times are in Asia/Jerusalem."""
    now = datetime.now(TZ)
    res = calendar_service().events().list(
        calendarId="primary",
        timeMin=now.isoformat(),
        timeMax=(now + timedelta(days=days_ahead)).isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=max_results,
        timeZone=TZ_NAME,
    ).execute()
    return [
        {
            "id": e["id"],
            "summary": e.get("summary", "(no title)"),
            "start": e["start"].get("dateTime", e["start"].get("date")),
            "end": e["end"].get("dateTime", e["end"].get("date")),
        }
        for e in res.get("items", [])
    ]


@mcp.tool()
def find_free_slots(date: str, duration_minutes: int = 60,
                    day_start: str = "08:00", day_end: str = "20:00") -> list[dict]:
    """Find free time slots on `date` (YYYY-MM-DD) between `day_start` and
    `day_end` (HH:MM, Asia/Jerusalem) that are at least `duration_minutes` long."""
    start = _parse_dt(f"{date}T{day_start}")
    end = _parse_dt(f"{date}T{day_end}")
    fb = calendar_service().freebusy().query(body={
        "timeMin": start.isoformat(),
        "timeMax": end.isoformat(),
        "timeZone": TZ_NAME,
        "items": [{"id": "primary"}],
    }).execute()
    busy = sorted(
        (_parse_dt(b["start"]).astimezone(TZ), _parse_dt(b["end"]).astimezone(TZ))
        for b in fb["calendars"]["primary"]["busy"]
    )
    slots, cursor = [], start
    for b_start, b_end in busy + [(end, end)]:
        if (b_start - cursor) >= timedelta(minutes=duration_minutes):
            slots.append({"start": cursor.isoformat(), "end": b_start.isoformat()})
        cursor = max(cursor, b_end)
    return slots


@mcp.tool()
def create_event(summary: str, start: str, end: str | None = None,
                 description: str = "") -> dict:
    """Create an event on the primary Google Calendar. `start`/`end` are ISO
    date-times (e.g. '2026-12-07T18:30'); naive times are Asia/Jerusalem.
    If `end` is omitted the event lasts one hour."""
    start_dt = _parse_dt(start)
    end_dt = _parse_dt(end) if end else start_dt + timedelta(hours=1)
    event = calendar_service().events().insert(calendarId="primary", body={
        "summary": summary,
        "description": description,
        "start": {"dateTime": start_dt.isoformat(), "timeZone": TZ_NAME},
        "end": {"dateTime": end_dt.isoformat(), "timeZone": TZ_NAME},
    }).execute()
    return {
        "event_id": event["id"],
        "summary": summary,
        "start": start_dt.isoformat(),
        "end": end_dt.isoformat(),
        "link": event.get("htmlLink"),
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
