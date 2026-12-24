import unittest
import importlib.util
import sys

@unittest.skipUnless(importlib.util.find_spec("mcp"), "Optional MCP dependency")
class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_handshake_and_registry(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        params = StdioServerParameters(command=sys.executable, args=["-m", "api.mcp_server"])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                self.assertEqual({tool.name for tool in result.tools},
                                 {"search_parking", "get_parking_evidence"})
