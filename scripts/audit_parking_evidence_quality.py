"""Read-only inventory gap diagnostics; no entity merge, candidate promotion or ranking."""
import argparse
import json
from collections import Counter
from pathlib import Path

FIELDS = ("access_type", "maximum_stay_minutes", "opening_hours_raw", "pricing_raw", "capacity", "accessible_spaces", "ev_spaces")

def known(value):
    return value is not None and value is not False and not (isinstance(value,str) and value.strip().casefold() in {"", "unknown", "unverified", "n/a"})

def audit_snapshot(payload):
    rows = payload.get("locations", [])
    ids = Counter(str(r.get("parking_id")) for r in rows if r.get("parking_id"))
    names = Counter(str(r.get("name","")).casefold().strip() for r in rows if r.get("name"))
    public = sum(r.get("access_type")=="public" for r in rows)
    return {
        "snapshot_rows":len(rows), "distinct_parking_ids":len(ids), "missing_ids":sum(not r.get("parking_id") for r in rows),
        "repeated_ids":sum(count-1 for count in ids.values() if count>1),
        "repeated_name_groups_for_review":sum(count>1 for count in names.values()),
        "public_access_rows":public, "customer_access_rows":sum(r.get("access_type")=="customer" for r in rows),
        "unknown_access_rows":sum(not known(r.get("access_type")) for r in rows),
        "field_presence_not_verification":{f:sum(known(r.get(f)) for r in rows) for f in FIELDS},
        "recommendability_established":False,
    }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshot-dir",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    files=("parking_snapshot.json","cork_county_parking_snapshot.json","dublin_parking_snapshot.json","kildare_parking_snapshot.json","wicklow_parking_snapshot.json","bray_parking_snapshot.json")
    reports={}
    for name in files:
        path=a.snapshot_dir/name
        reports[name]={"status":"unavailable"} if not path.exists() else {"status":"present",**audit_snapshot(json.loads(path.read_text()))}
    aggregate={"schema_version":"1.0","disclaimer":"Snapshots may overlap. Counts are rows, not coverage rates or legal permission. Repeated names are review cues only.","snapshots":reports}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(aggregate,indent=2)+"\n")

if __name__=="__main__":
    main()
