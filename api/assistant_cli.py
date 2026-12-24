"""Run python -m api.assistant_cli --help for the local assistant."""
import argparse
import json
from pathlib import Path
from api.knowledge import ingest
from api.parking_assistant import answer_parking

def main():
    parser = argparse.ArgumentParser(description="Local evidence-grounded parking assistant")
    parser.add_argument("query")
    parser.add_argument("--duration", required=True, type=int)
    parser.add_argument("--documents", required=True, type=Path)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--customer", action="store_true")
    args = parser.parse_args()
    documents = ingest(json.loads(args.documents.read_text(encoding="utf-8")))
    locations = json.loads(args.inventory.read_text(encoding="utf-8"))
    print(json.dumps(answer_parking(args.query, args.duration, locations, documents, args.customer), indent=2))

if __name__ == "__main__":
    main()
