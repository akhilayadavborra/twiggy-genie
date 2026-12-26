
import asyncio
import os

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    token = os.environ.get("TWIGGY_TEST_TOKEN")

    if not token:
        raise RuntimeError("TWIGGY_TEST_TOKEN is not set.")

    async with streamablehttp_client(
        "http://127.0.0.1:8001/mcp",
        headers={"Authorization": f"Bearer {token}"},
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            result = await session.call_tool(
                "search_restaurants",
                arguments={
                    "city": "Hyderabad",
                    "dish_query": "Paneer Biryani",
                },
            )

            for content in result.content:
                if hasattr(content, "text"):
                    print(content.text)

            print("MCP tool error:", result.isError)


if __name__ == "__main__":
    asyncio.run(main())
