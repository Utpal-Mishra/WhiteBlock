import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from api.evidence_tools import evidence_context

class EvidenceToolsTest(unittest.TestCase):
    def test_missing_is_unknown(self):
        result = evidence_context([], "access_type")
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(result["permission_established"])

    def test_unsupported_field(self):
        with self.assertRaises(ValueError):
            evidence_context([], "available_spaces")

    def test_metadata_only_and_bounded(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        record = SimpleNamespace(field_name="access_type", evidence_id=1,
            source_key="test", source_url=None, source_timestamp=now,
            truth_state="observed", confidence=1.0, evidence_payload={"secret": "excluded"})
        result = evidence_context([record]*21, "access_type", now)
        self.assertEqual(len(result["evidence"]), 20)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["evidence"][0]["age_seconds"], 0)
        self.assertNotIn("evidence_payload", result["evidence"][0])
        self.assertFalse(result["permission_established"])
