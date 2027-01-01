"""Session calculations only from independently reviewed, asset-specific evidence."""
from datetime import date, datetime
from urllib.parse import urlparse
from api.parking_rules import assess_window, estimate_flat_hourly_cost
from api.parking_assistant import assess_parking

def reviewed_rule(profiles, parking_id, field, context, as_of):
    if context.get("field") != field or context.get("parking_id") != parking_id or context.get("truncated"):
        return None
    # Multiple evidence records may conflict; do not silently select one.
    evidence = context.get("evidence", [])
    if len(evidence) != 1:
        return None
    record = evidence[0]
    matches = [p for p in profiles if p.get("parking_id") == parking_id and p.get("field") == field]
    if len(matches) != 1:
        return None
    profile = matches[0]
    try:
        reviewed = date.fromisoformat(profile["reviewed_on"])
        expires = date.fromisoformat(profile["valid_until"])
        age = record["age_seconds"]
        source = urlparse(record["source_url"])
        if not (profile["evidence_id"] == record["evidence_id"] and
                profile["source_url"] == record["source_url"] and
                source.scheme == "https" and source.hostname and not source.username and not source.password and
                record["truth_state"] == "observed" and
                type(age) in (float, int) and 0 <= age <= 90 * 86400 and
                reviewed <= as_of <= expires and (as_of-reviewed).days <= 90):
            return None
    except (ValueError, KeyError, TypeError):
        return None
    return profile

def assess_session(location, duration, arrival, contexts, profiles, customer=False):
    base = assess_parking(location, duration, customer)
    opening, cost = "unknown", None
    if arrival is not None and arrival.tzinfo is not None:
        from zoneinfo import ZoneInfo
        day = arrival.astimezone(ZoneInfo("Europe/Dublin")).date()
        parking_id = location["parking_id"]
        window = reviewed_rule(profiles, parking_id, "opening_hours_raw", contexts.get("opening_hours_raw", {}), day)
        price = reviewed_rule(profiles, parking_id, "pricing_raw", contexts.get("pricing_raw", {}), day)
        if window and window.get("rule_type") == "weekly_windows":
            opening = assess_window(arrival, duration, window.get("windows", []), True)
        if opening == "outside_window":
            base["status"] = "excluded"
            base["reasons"].append("Outside reviewed opening window")
        if opening == "within_window" and base["status"] != "excluded" and price and price.get("rule_type") == "flat_prorated_hourly_eur":
            cost = estimate_flat_hourly_cost(duration, price.get("hourly_eur"), True)
    base["opening_assessment"] = opening
    base["estimated_cost_eur"] = cost
    if opening != "unknown":
        base["reasons"] = [r for r in base["reasons"] if r != "Opening at requested time not established"]
    if cost is not None:
        base["reasons"] = [r for r in base["reasons"] if r != "Total cost not established"]
    return base
