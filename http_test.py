"""Live Streamable HTTP smoke test.

Requires a running server and RIKKAHUB_HISTORY_TOKEN in the environment.
"""
import asyncio
import os

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main() -> None:
    url = os.getenv("RIKKAHUB_HISTORY_TEST_URL", "http://127.0.0.1:8766/mcp")
    token = os.environ["RIKKAHUB_HISTORY_TOKEN"]
    headers = {"Authorization": f"Bearer {token}"}
    timeout = httpx.Timeout(60, read=None)
    async with (
        httpx.AsyncClient(headers=headers, timeout=timeout) as http_client,
        streamable_http_client(url, http_client=http_client) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        tools = await session.list_tools()
        print([tool.name for tool in tools.tools])
        result = await session.call_tool("recent_conversations", {"limit": 2})
        print(result.content[0].text[:400])


if __name__ == "__main__":
    asyncio.run(main())
