import json
import math
import unittest
from datetime import datetime

import numpy as np
import pandas as pd

from api.analyze import json_safe
from fii_dii import fetch_fii_dii
from report import daily_report
from strategy_engine import evaluate, plan


class SmokeTests(unittest.TestCase):
    def setUp(self):
        dates = pd.date_range("2024-01-01", periods=260, freq="B")
        close = np.linspace(100, 180, len(dates))
        self.daily = pd.DataFrame({
            "Open": close - 0.5,
            "High": close + 1.5,
            "Low": close - 1.5,
            "Close": close,
            "Volume": np.full(len(dates), 100000, dtype=float),
        }, index=dates)
        self.daily.attrs["symbol"] = "TEST.NS"

    def test_api_module_imports_without_market_data_side_effects(self):
        from api.analyze import handler
        self.assertTrue(issubclass(handler, __import__("http.server").server.BaseHTTPRequestHandler))

    def test_missing_fii_dii_is_not_fabricated(self):
        fii, dii, source = fetch_fii_dii()
        self.assertIsNone(fii)
        self.assertIsNone(dii)
        self.assertIn("unavailable", source)

    def test_strategy_accepts_missing_flows(self):
        result = evaluate(self.daily, None, None, None, 0, 0)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
        trade = plan(result["df"], 100000, 0.75, 2.0)
        self.assertTrue(math.isfinite(trade["entry"]))
        self.assertTrue(math.isfinite(trade["stop_loss"]))
        self.assertEqual(len(trade["targets"]), 3)

    def test_report_accepts_missing_flows(self):
        result = evaluate(self.daily, None, None, None, 0, 0)
        trade = plan(result["df"])
        report = daily_report(result, trade, None, None, "unavailable", [])
        self.assertIn("Unavailable", report)
        self.assertIn("NEUTRAL", report)

    def test_json_serialization(self):
        payload = {"date": datetime(2026, 12, 4), "score": np.int64(5), "missing": float("nan")}
        encoded = json.dumps(payload, default=json_safe, allow_nan=False)
        self.assertIn("2026-12-04", encoded)
        self.assertIn('"score": 5', encoded)
        self.assertIn('"missing": null', encoded)


if __name__ == "__main__":
    unittest.main()
