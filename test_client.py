"""End-to-end check of the gmail-calendar MCP server over stdio.

Starts server.py exactly the way an agent does, lists its tools, then runs the
exercise: a Gmail draft "L06 test" to myself and a calendar event "MCP works"
4 hours from now.

    GOOGLE_PRIVATE_DIR=~/my-private uv run test_client.py
"""

import asyncio
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent


async def main() -> None:
    params = StdioServerParameters(
        command="uv",
        args=["run", "--directory", str(HERE), "server.py"],
        env={**os.environ},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("tools/list ->", [t.name for t in tools.tools])

            draft = await session.call_tool("create_draft", {
                "to": "me",
                "subject": "L06 test",
                "body": "This draft was created by the gmail-calendar MCP server (Exercise 03, biu-yayo).",
            })
            print("create_draft ->", draft.content[0].text)

            start = (datetime.now(ZoneInfo("Asia/Jerusalem")) + timedelta(hours=4)).replace(second=0, microsecond=0)
            event = await session.call_tool("create_event", {
                "summary": "MCP works",
                "start": start.isoformat(),
                "description": "Created by the gmail-calendar MCP server (Exercise 03, biu-yayo).",
            })
            print("create_event ->", event.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
