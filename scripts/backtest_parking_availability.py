"""Chronological expanding-window evaluation; never changes live ranking."""
from __future__ import annotations
import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from math import sqrt
from pathlib import Path
from statistics import mean
from build_cork_availability_baseline import parse_timestamp, valid_history_record, read_jsonl

def backtest(rows, as_of):
    groups = defaultdict(lambda: defaultdict(set))
    for row in rows:
        if not valid_history_record(row) or type(row["available_spaces"]) is not int or type(row["capacity_at_observation"]) is not int:
            continue
        stamp = parse_timestamp(row["observed_at"])
        if stamp <= as_of:
            groups[row["parking_id"]][stamp].add((row["capacity_at_observation"], row["available_spaces"]))
    results = {}
    for parking_id, observations in sorted(groups.items()):
        valid = [(stamp, *next(iter(values))) for stamp, values in sorted(observations.items()) if len(values) == 1]
        conflicts = sum(len(values) > 1 for values in observations.values())
        errors, persistence, brier, bins = [], [], [], defaultdict(list)
        split = max(12, int(len(valid)*0.8))
        for i in range(split, len(valid)):
            stamp, capacity, actual = valid[i]
            prior = [available for _, cap, available in valid[:i] if cap == capacity]
            if len(prior) < 12:
                continue
            prediction = mean(prior)
            probability = mean([value > 0 for value in prior])
            errors.append(prediction-actual)
            persistence.append(prior[-1]-actual)
            brier.append((probability-int(actual > 0))**2)
            bins[min(4, int(probability*5))].append((probability, int(actual > 0)))
        results[parking_id] = {
            "unique_observations": len(valid), "conflicting_timestamps": conflicts,
            "evaluated": len(errors), "status": "evaluated" if errors else "insufficient_history",
            "mae": round(mean(map(abs, errors)), 4) if errors else None,
            "rmse": round(sqrt(mean([x*x for x in errors])),4) if errors else None,
            "persistence_mae": round(mean(map(abs,persistence)),4) if errors else None,
            "brier_any_space": round(mean(brier),4) if errors else None,
            "calibration": [{"bin": k, "n": len(v), "predicted": round(mean(x[0] for x in v),4),
                             "observed": round(mean(x[1] for x in v),4)} for k,v in sorted(bins.items())]
        }
    return {"schema_version":"1.0", "ranking_enabled":False, "method":"expanding chronological 80/20 holdout; same-capacity history, 12 prior observations minimum",
            "status":"evaluated" if any(r["evaluated"] for r in results.values()) else "insufficient_history",
            "assets":results}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    report=backtest(read_jsonl(args.history),datetime.now(timezone.utc))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":
    main()
