import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).resolve().parents[2] / "app-be-mcp" / "server.py"


class MathMcpClient:
    def __init__(self, session: ClientSession):
        self.session = session

    @classmethod
    @asynccontextmanager
    async def connect(cls):
        parameters = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
        async with stdio_client(parameters) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield cls(session)

    async def tools(self) -> list[dict]:
        response = await self.session.list_tools()
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema,
                },
            }
            for tool in response.tools
        ]

    async def call(self, name: str, arguments: dict) -> str:
        result = await self.session.call_tool(name, arguments=arguments)
        return "\n".join(
            item.text for item in result.content if item.type == "text"
        )
