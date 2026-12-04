import json
import math
import unittest
from datetime import datetime

import numpy as np
import pandas as pd

from api.analyze import health_payload, json_safe
from fii_dii import fetch_fii_dii
from institutional_data import institutional_score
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

    def test_health_payload_advertises_post_route(self):
        payload = health_payload()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["analysis_endpoint"], "POST /api/analyze")

    def test_missing_fii_dii_is_not_fabricated(self):
        fii, dii, source = fetch_fii_dii()
        self.assertIsNone(fii)
        self.assertIsNone(dii)
        self.assertIn("unavailable", source)

    def test_strategy_accepts_missing_flows(self):
        result = evaluate(self.daily, None, None, None, 0, 0)
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)
        trade = plan(result["df"], 100000, 0.75, 2.0, score=result["score"])
        self.assertTrue(math.isfinite(trade["entry"]))
        self.assertTrue(math.isfinite(trade["stop_loss"]))
        self.assertEqual(len(trade["targets"]), 3)
        self.assertLessEqual(trade["quantity"], int(100000 // trade["entry"]))

    def test_low_score_never_generates_buy_candidate(self):
        result = evaluate(self.daily, None, None, None, 0, 0)
        trade = plan(result["df"], 100000, 0.75, 2.0, score=0)
        self.assertEqual(trade["decision"], "WAIT")

    def test_unverified_deal_presence_does_not_increase_score(self):
        without_deal = evaluate(self.daily, None, None, None, 0, 0)
        with_deal = evaluate(self.daily, None, None, None, 1, 0)
        self.assertEqual(without_deal["score"], with_deal["score"])
        self.assertTrue(any("direction not verified" in x for x in with_deal["reasons"]))

    def test_report_accepts_missing_flows(self):
        result = evaluate(self.daily, None, None, None, 0, 0)
        trade = plan(result["df"])
        report = daily_report(result, trade, None, None, "unavailable", [])
        self.assertIn("Unavailable", report)
        self.assertIn("NEUTRAL", report)

    def test_json_serialization(self):
        payload = {"date": datetime(2026, 12, 4), "score": np.int64(5), "missing": float("nan")}
        encoded = json.dumps(json_safe(payload), allow_nan=False)
        self.assertIn("2026-12-04", encoded)
        self.assertIn('"score": 5', encoded)
        self.assertIn('"missing": null', encoded)


if __name__ == "__main__":
    unittest.main()
