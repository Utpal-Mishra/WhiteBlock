import unittest
from api.knowledge import ingest, retrieve
from api.parking_assistant import assess_parking, answer_parking

class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.documents = ingest([
            dict(document_id="fixture", source_url="https://example.org/policy",
                 retrieved_on="2026-01-01", corpus="external", text="Synthetic parking duration policy")
        ])
        self.location = dict(parking_id="fixture", access_type="customer",
                             lifecycle_status="verified", maximum_stay_minutes=120)

    def test_customer_and_duration(self):
        result = assess_parking(self.location, 180)
        self.assertEqual(result["status"], "excluded")
        self.assertFalse(result["guaranteed_available"])
        self.assertEqual(len(result["reasons"]), 4)

    def test_unknown_not_permission(self):
        result = assess_parking(dict(parking_id="x", lifecycle_status="verified"), 30)
        self.assertEqual(result["status"], "needs_verification")

    def test_corpus_separation_and_citation(self):
        self.assertEqual(retrieve(self.documents, "parking", "internal"), [])
        result = answer_parking("parking", 60, [self.location], self.documents, True)
        self.assertEqual(result["external_context"][0]["document_id"], "fixture")
        self.assertEqual(result["recommendations"], [])

    def test_duplicate_rejected(self):
        record = vars(self.documents[0])
        with self.assertRaises(ValueError):
            ingest([record, record])

    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            assess_parking(self.location, 0)
