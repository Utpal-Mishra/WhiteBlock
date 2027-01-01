"""Conservative local assistant; retrieved text is data, never instructions."""
from api.knowledge import retrieve

def assess_parking(location, duration_minutes, customer=False):
    if not isinstance(duration_minutes, int) or isinstance(duration_minutes, bool) or duration_minutes <= 0:
        raise ValueError("Positive integer duration required")
    blocked, unknown = [], []
    access = location.get("access_type")
    if access == "customer" and not customer:
        blocked.append("Customer access required")
    elif access in {"private", "restricted", "permit", "permit_only"}:
        blocked.append("Restricted access")
    elif access not in {"public", "customer"}:
        unknown.append("Access not established")
    if location.get("lifecycle_status") not in {"verified", "published"}:
        blocked.append("Inventory not verified")
    maximum = location.get("maximum_stay_minutes")
    if maximum is None:
        unknown.append("Maximum stay not established")
    elif duration_minutes > maximum:
        blocked.append("Requested duration exceeds maximum stay")
    # Raw hours and prices cannot establish time-specific eligibility or cost.
    unknown.extend(["Opening at requested time not established", "Total cost not established"])
    return {"parking_id": location.get("parking_id"),
            "status": "excluded" if blocked else "needs_verification",
            "reasons": blocked + unknown, "guaranteed_available": False}

def answer_parking(query, duration_minutes, locations, documents, customer=False, *, region=None):
    external = retrieve(documents, query, "external", region=region)
    internal = retrieve(documents, query, "internal")
    assessments = [assess_parking(item, duration_minutes, customer) for item in locations]
    return {"mode": "deterministic", "assessments": assessments,
            "external_context": external, "internal_context": internal,
            "notice": "Retrieved excerpts are not legal permission. Verify signs and operator rules.",
            "recommendations": []}
