import unittest
from datetime import datetime, timezone
from api.parking_rules import assess_window, estimate_flat_hourly_cost

class RulesTests(unittest.TestCase):
    def test_unknown_cost(self):
        self.assertIsNone(estimate_flat_hourly_cost(120, 2))
    def test_verified_cost(self):
        self.assertEqual(estimate_flat_hourly_cost(90, "2.40", True), "3.60")
    def test_window(self):
        arrival = datetime(2026, 12, 21, 10, tzinfo=timezone.utc)
        self.assertEqual(assess_window(arrival, 60, [(0, 540, 720)], True), "within_window")
        self.assertEqual(assess_window(arrival, 180, [(0, 540, 720)], True), "outside_window")
        self.assertEqual(assess_window(arrival, 60, [(0, 540, 720)]), "unknown")
