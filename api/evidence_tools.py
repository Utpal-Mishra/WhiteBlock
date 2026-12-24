"""Deterministic evidence retrieval contract for future AI orchestration."""
from datetime import datetime, timezone

ALLOWED_FIELDS = frozenset({"access_type", "maximum_stay_minutes", "opening_hours_raw", "pricing_raw", "height_restriction_raw", "accessible_spaces", "ev_spaces"})

def evidence_context(records, field, now=None):
    """Return cited metadata only; never infer permission from missing evidence."""
    if field not in ALLOWED_FIELDS:
        raise ValueError("Unsupported evidence field")
    now = now or datetime.now(timezone.utc)
    matches = []
    for record in records:
        if record.field_name != field:
            continue
        stamp = record.source_timestamp
        if stamp is not None and stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        age = (now - stamp).total_seconds() if stamp else None
        matches.append({
            "evidence_id": record.evidence_id,
            "source_key": record.source_key,
            "source_url": record.source_url,
            "source_timestamp": stamp.isoformat() if stamp else None,
            "truth_state": record.truth_state,
            "age_seconds": age if age is not None and age >= 0 else None,
            "confidence": record.confidence,
        })
    return {
        "field": field,
        "status": "evidence_found" if matches else "unknown",
        "evidence": matches[:20],
        "truncated": len(matches) > 20,
        "permission_established": False,
        "notice": "Evidence metadata is not a determination of legal access or current availability.",
    }
