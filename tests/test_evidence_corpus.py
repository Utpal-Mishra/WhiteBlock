import unittest
from api.evidence_corpus import build_evidence_corpus
from api.knowledge import retrieve

class EvidenceCorpusTests(unittest.TestCase):
    def test_attributed_metadata(self):
        context = {"asset": {"field": "maximum_stay_minutes", "evidence": [
            {"evidence_id": 1, "source_url": "https://example.org/source", "truth_state": "observed"},
            {"evidence_id": 2, "source_url": None}
        ]}}
        docs = build_evidence_corpus(context, "2026-12-25")
        self.assertEqual(len(docs), 1)
        self.assertEqual(retrieve(docs, "asset", "internal")[0]["document_id"], "parking-evidence:asset:1")
        self.assertIn("no parking permission", docs[0].text)
