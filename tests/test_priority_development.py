import json
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from api.knowledge import ingest, retrieve
from api.session_assessment import assess_session
from api.parking_rules import estimate_flat_hourly_cost, assess_window
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from backtest_parking_availability import backtest
from audit_parking_evidence_quality import audit_snapshot

ROOT=Path(__file__).resolve().parents[1]

class PriorityTests(unittest.TestCase):
    def test_scoped_corpus(self):
        docs=ingest(json.loads((ROOT/"config/parking_knowledge.json").read_text()))
        self.assertEqual(len(docs),9)
        as_of=date(2027,1,1)
        self.assertEqual(retrieve(docs,"parking","external",as_of=as_of),[])
        found=retrieve(docs,"parking payment","external",region="cork",as_of=as_of)
        self.assertTrue(found)
        self.assertTrue(all(x["region"]=="cork" and x["context_only"] for x in found))
        self.assertEqual(retrieve(docs,"parking","external",region="cork",as_of=date(2026,1,1)),[])

    def test_reviewed_rule_and_ambiguity(self):
        asset=dict(parking_id="fixture",access_type="public",lifecycle_status="verified",maximum_stay_minutes=120)
        arrival=datetime(2027,1,1,10,tzinfo=timezone.utc)
        common=dict(parking_id="fixture",source_url="https://example.org/rules",reviewed_on="2027-01-01",valid_until="2027-02-01")
        profiles=[dict(**common,evidence_id=1,field="opening_hours_raw",rule_type="weekly_windows",windows=[[4,540,720]]),
                  dict(**common,evidence_id=2,field="pricing_raw",rule_type="flat_prorated_hourly_eur",hourly_eur="2.40")]
        contexts={p["field"]:dict(parking_id="fixture",field=p["field"],truncated=False,
                    evidence=[dict(evidence_id=p["evidence_id"],source_url=p["source_url"],truth_state="observed",age_seconds=10)]) for p in profiles}
        answer=assess_session(asset,90,arrival,contexts,profiles)
        self.assertEqual(answer["opening_assessment"],"within_window")
        self.assertEqual(answer["estimated_cost_eur"],"3.60")
        self.assertEqual(answer["status"],"needs_verification")
        self.assertEqual(assess_session(asset,180,arrival,contexts,profiles)["status"],"excluded")
        contexts["opening_hours_raw"]["evidence"].append(contexts["opening_hours_raw"]["evidence"][0])
        self.assertEqual(assess_session(asset,90,arrival,contexts,profiles)["opening_assessment"],"unknown")
        self.assertIsNone(assess_session(asset,90,arrival,contexts,[])["estimated_cost_eur"])

    def test_malformed_window_and_tariff(self):
        self.assertIsNone(estimate_flat_hourly_cost(60,"bad",True))
        self.assertEqual(assess_window(datetime.now(timezone.utc),60,[[0,"bad",120]],True),"unknown")

    def test_backtest_no_future_or_conflicts(self):
        start=datetime(2026,12,1,tzinfo=timezone.utc)
        rows=[dict(parking_id="a",source_key="synthetic",truth_state="observed",available_spaces=5,
                   capacity_at_observation=10,observed_at=(start+timedelta(days=i)).isoformat()) for i in range(20)]
        rows.append(dict(rows[0],available_spaces=9))
        rows.append(dict(rows[0],observed_at="2029-01-01T00:00:00Z"))
        report=backtest(rows,start+timedelta(days=25))
        self.assertEqual(report["assets"]["a"]["conflicting_timestamps"],1)
        self.assertEqual(report["assets"]["a"]["unique_observations"],19)
        self.assertEqual(report["assets"]["a"]["mae"],0)
        self.assertFalse(report["ranking_enabled"])
        self.assertEqual(backtest(rows[:4],start+timedelta(days=25))["status"],"insufficient_history")

    def test_evidence_quality(self):
        report=audit_snapshot({"locations":[{"parking_id":"a","name":"A","access_type":"unknown","accessible_spaces":0},{"parking_id":"a","name":"A","access_type":"customer"}]})
        self.assertEqual(report["repeated_ids"],1)
        self.assertEqual(report["unknown_access_rows"],1)
        self.assertEqual(report["field_presence_not_verification"]["accessible_spaces"],1)
        self.assertFalse(report["recommendability_established"])

    def test_model_only_reorders_attributed_public_context(self):
        from unittest.mock import MagicMock
        from api.local_model import select_context
        docs=ingest(json.loads((ROOT/"config/parking_knowledge.json").read_text()))
        matches=retrieve(docs,"parking","external",region="cork",as_of=date(2027,1,1))
        ids=[x["document_id"] for x in matches]
        opener=MagicMock()
        response=opener.open.return_value.__enter__.return_value
        response.read.return_value=json.dumps({"response":json.dumps({"ids":ids[::-1]})}).encode()
        self.assertEqual(select_context(matches,"fixture",opener=opener),matches[::-1])
        response.read.return_value=json.dumps({"response":json.dumps({"ids":["fake"]})}).encode()
        self.assertEqual(select_context(matches,"fixture",opener=opener),matches)
