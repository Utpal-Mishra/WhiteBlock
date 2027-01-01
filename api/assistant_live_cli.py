"""Run a local MCP parking search with bundled or explicitly provided corpus."""
import argparse
import asyncio
import json
from datetime import datetime
from pathlib import Path
from api.knowledge import ingest, REGIONS
from api.mcp_assistant import run_assistant

CONFIG = Path(__file__).resolve().parents[1] / "config"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--latitude", type=float, required=True)
    parser.add_argument("--longitude", type=float, required=True)
    parser.add_argument("--duration", type=int, required=True)
    parser.add_argument("--documents", type=Path, default=CONFIG / "parking_knowledge.json")
    parser.add_argument("--rules", type=Path, default=CONFIG / "reviewed_session_rules.json")
    parser.add_argument("--region", choices=sorted(REGIONS))
    parser.add_argument("--arrival", type=datetime.fromisoformat)
    parser.add_argument("--customer", action="store_true")
    args = parser.parse_args()
    if not (-90 <= args.latitude <= 90 and -180 <= args.longitude <= 180 and 0 < args.duration <= 10080):
        parser.error("Invalid coordinates or duration")
    if args.arrival and args.arrival.tzinfo is None:
        parser.error("Arrival must include UTC offset")
    documents = ingest(json.loads(args.documents.read_text(encoding="utf-8")))
    profiles = json.loads(args.rules.read_text(encoding="utf-8"))
    result = asyncio.run(run_assistant(args.query, args.duration, args.latitude,
                                       args.longitude, documents, args.customer,
                                       region=args.region, arrival=args.arrival, profiles=profiles))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
