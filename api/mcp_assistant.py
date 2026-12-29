"""Local MCP-backed assistant; no remote transport or model credentials."""
import json
import sys
from datetime import datetime, timezone
from api.evidence_corpus import build_evidence_corpus
from api.knowledge import retrieve
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from api.parking_assistant import answer_parking

def unpack(result):
    if result.isError:
        raise RuntimeError("Parking tool failed")
    if result.structuredContent is not None:
        return result.structuredContent
    if len(result.content) != 1 or result.content[0].type != "text":
        raise RuntimeError("Unexpected parking tool response")
    return json.loads(result.content[0].text)

async def run_assistant(query, duration, latitude, longitude, documents, customer=False):
    params = StdioServerParameters(command=sys.executable, args=["-m", "api.mcp_server"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            response = unpack(await session.call_tool("search_parking", {
                "latitude": latitude, "longitude": longitude, "radius_km": 5, "limit": 8
            }))
            locations = response["inventory"]["locations"]
            answer = answer_parking(query, duration, locations, documents, customer)
            answer["parking_evidence"] = {}
            for location in locations:
                parking_id = location["parking_id"]
                answer["parking_evidence"][parking_id] = unpack(await session.call_tool(
                    "get_parking_evidence", {"parking_id": parking_id, "field": "maximum_stay_minutes"}))
            internal = build_evidence_corpus(answer['parking_evidence'], datetime.now(timezone.utc).date().isoformat())
            answer['internal_context'] = retrieve(list(documents) + internal, query, 'internal')
            return answer
