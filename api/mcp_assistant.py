"""Local MCP-backed assistant, bounded and read-only."""
import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from api.evidence_corpus import build_evidence_corpus
from api.knowledge import retrieve
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from api.parking_assistant import answer_parking
from api.session_assessment import assess_session
from api.local_model import select_context

FIELDS = ("maximum_stay_minutes", "access_type", "opening_hours_raw", "pricing_raw")

def unpack(result):
    if result.isError:
        raise RuntimeError("Parking tool failed")
    if result.structuredContent is not None:
        return result.structuredContent
    if len(result.content) != 1 or result.content[0].type != "text":
        raise RuntimeError("Unexpected parking tool response")
    return json.loads(result.content[0].text)

async def run_assistant(query, duration, latitude, longitude, documents, customer=False, *, region=None, arrival=None, profiles=()):
    database = os.environ.get("DATABASE_URL", "").strip()
    if not database:
        raise RuntimeError("Local parking database is not configured")
    env = {"DATABASE_URL": database, "WHITEBLOCK_MCP_READ_ONLY": "1", "PGOPTIONS": "-c default_transaction_read_only=on -c statement_timeout=5000"}
    params = StdioServerParameters(command=sys.executable, args=["-m", "api.mcp_server"], env=env)
    async with asyncio.timeout(45):
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                response = unpack(await session.call_tool("search_parking", {
                    "latitude": latitude, "longitude": longitude, "radius_km": 5, "limit": 8
                }))
                locations = response["inventory"]["locations"]
                answer = answer_parking(query, duration, locations, documents, customer, region=region)
                answer["parking_evidence"] = {}
                internal, assessments = [], []
                today = datetime.now(timezone.utc).date().isoformat()
                for location in locations:
                    parking_id = location["parking_id"]
                    contexts = {}
                    for field in FIELDS:
                        contexts[field] = unpack(await session.call_tool(
                            "get_parking_evidence", {"parking_id": parking_id, "field": field}))
                        internal.extend(build_evidence_corpus({parking_id: contexts[field]}, today))
                    answer["parking_evidence"][parking_id] = contexts
                    assessments.append({"name": location["name"], **assess_session(location, duration, arrival, contexts, profiles, customer)})
                answer["assessments"] = assessments
                answer["internal_context"] = retrieve(list(documents) + internal, query, "internal")
                answer["inventory_count"] = len(locations)
                answer["external_context"] = await asyncio.to_thread(select_context, answer["external_context"], os.environ.get("WHITEBLOCK_LOCAL_MODEL"))
                return answer
