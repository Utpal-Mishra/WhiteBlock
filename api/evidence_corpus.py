"""Convert attributed evidence metadata into internal retrieval documents."""
from datetime import date
from api.knowledge import Document

def build_evidence_corpus(evidence_by_parking, retrieved_on):
    date.fromisoformat(retrieved_on)
    documents = {}
    for parking_id, context in evidence_by_parking.items():
        for record in context.get("evidence", []):
            source = record.get("source_url")
            if not source or record.get("evidence_id") is None:
                continue
            key = f"parking-evidence:{parking_id}:{record['evidence_id']}"
            text = (
                f"Parking asset {parking_id}; field {context.get('field')}; "
                f"source {record.get('source_key')}; source timestamp {record.get('source_timestamp')}; "
                f"truth state {record.get('truth_state')}. "
                "Metadata only: no parking permission or restriction value established."
            )
            try:
                documents[key] = Document(key, source, retrieved_on, "internal", text)
            except ValueError:
                continue
    return list(documents.values())
