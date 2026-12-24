import unittest
from unittest.mock import patch, Mock
import importlib.util

@unittest.skipUnless(importlib.util.find_spec("mcp"), "Install requirements-mcp.txt")
class MCPAdapterTests(unittest.TestCase):
    def test_inventory_is_not_permission(self):
        from api.mcp_server import search_parking
        with patch("api.mcp_server.nearby_parking") as nearby:
            nearby.return_value.model_dump.return_value = {"locations": []}
            result = search_parking(53.3, -6.2)
            self.assertFalse(nearby.call_args.kwargs["include_restricted"])
            self.assertIn("not a reservation", result["notice"])

    def test_evidence_delegation(self):
        from api.mcp_server import get_parking_evidence
        with patch("api.mcp_server.parking_evidence_context", return_value={"status": "unknown"}) as evidence:
            self.assertEqual(get_parking_evidence("test", "access_type"), {"status": "unknown"})
            evidence.assert_called_once_with("test", "access_type")
