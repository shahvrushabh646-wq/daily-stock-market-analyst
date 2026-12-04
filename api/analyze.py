import json
import math
import os
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def json_safe(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if hasattr(value, "tolist"):
        return json_safe(value.tolist())
    if hasattr(value, "item"):
        try:
            return json_safe(value.item())
        except (ValueError, TypeError):
            pass
    return str(value)


def health_payload():
    return {
        "status": "ok",
        "service": "daily-stock-market-analyst",
        "message": "API is running. Submit POST /api/analyze for stock analysis.",
        "analysis_endpoint": "POST /api/analyze",
    }


class handler(BaseHTTPRequestHandler):
    def _send(self, status, payload):
        body = json.dumps(json_safe(payload), allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0].rstrip("/")
        if path in ("/", "/api/health", "/api/analyze", "/health", ""):
            return self._send(200, health_payload())
        return self._send(404, {"error": "Route not found", "path": path})

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Allow", "GET, POST, HEAD, OPTIONS")
        self.end_headers()

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 10000:
                return self._send(400 if length <= 0 else 413, {"error": "Invalid request size"})
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return self._send(400, {"error": "Request body must be valid JSON"})
            if not isinstance(payload, dict):
                return self._send(400, {"error": "Request body must be a JSON object"})

            from config import CONFIG, SECTORS
            from fii_dii import fetch_fii_dii
            from institutional_data import get_block_deals, get_bulk_deals, institutional_score
            from market_data import get_daily_data, get_intraday_data
            from news_data import get_news
            from report import daily_report
            from strategy_engine import evaluate, plan

            symbol = str(payload.get("symbol", "")).upper().strip()
            sector = str(payload.get("sector", "")).strip()
            try:
                capital = float(payload.get("capital", CONFIG["capital"]))
            except (TypeError, ValueError):
                return self._send(400, {"error": "Capital must be a valid number"})

            if not math.isfinite(capital) or not 1000 <= capital <= 100000000:
                return self._send(400, {"error": "Capital must be between ₹1,000 and ₹10 crore"})
            if sector not in SECTORS or symbol not in SECTORS.get(sector, []):
                return self._send(400, {"error": "Select a valid stock from the selected sector"})

            # Independent providers run concurrently to reduce serverless execution time.
            with ThreadPoolExecutor(max_workers=6) as pool:
                daily_future = pool.submit(get_daily_data, symbol)
                intraday_future = pool.submit(get_intraday_data, symbol)
                fii_future = pool.submit(fetch_fii_dii)
                bulk_future = pool.submit(get_bulk_deals)
                block_future = pool.submit(get_block_deals)
                news_future = pool.submit(get_news, symbol)

                daily = daily_future.result(timeout=25)
                intraday = intraday_future.result(timeout=20)
                fii, dii, flow_source = fii_future.result(timeout=12)
                bulk = bulk_future.result(timeout=12)
                block = block_future.result(timeout=12)
                news_score, news_items = news_future.result(timeout=12)

            if daily is None or daily.empty or len(daily) < 60:
                return self._send(503, {
                    "error": "Market price history is unavailable or insufficient. The data provider did not return at least 60 daily candles.",
                    "symbol": symbol,
                    "retryable": True,
                })
            daily.attrs["symbol"] = symbol

            institutional, institutional_notes = institutional_score(symbol, bulk, block)
            result = evaluate(daily, intraday, fii, dii, institutional, news_score)
            analyzed = result["df"]
            analyzed.attrs["symbol"] = symbol
            trade_plan = plan(
                analyzed, capital,
                CONFIG["risk_per_trade_pct"],
                CONFIG["min_risk_reward"],
                score=result["score"],
            )

            chart_rows = []
            for stamp, row in analyzed.tail(100).iterrows():
                def finite_number(value):
                    try:
                        number = float(value)
                        return number if math.isfinite(number) else None
                    except (TypeError, ValueError):
                        return None
                chart_rows.append({
                    "date": stamp.isoformat() if hasattr(stamp, "isoformat") else str(stamp),
                    "open": finite_number(row["Open"]),
                    "high": finite_number(row["High"]),
                    "low": finite_number(row["Low"]),
                    "close": finite_number(row["Close"]),
                    "ema20": finite_number(row["EMA20"]),
                    "ema50": finite_number(row["EMA50"]),
                })

            response = {
                "status": "ok",
                "analysis_type": "rule_based_research",
                "symbol": symbol,
                "sector": sector,
                "score": int(result["score"]),
                "decision": trade_plan["decision"],
                "entry": trade_plan["entry"],
                "stop_loss": trade_plan["stop_loss"],
                "targets": trade_plan["targets"],
                "risk_reward": trade_plan["risk_reward"],
                "quantity": trade_plan["quantity"],
                "capital": capital,
                "fii": fii,
                "dii": dii,
                "flow_source": flow_source,
                "institutional_notes": institutional_notes,
                "reasons": result["reasons"],
                "news": news_items,
                "chart": chart_rows,
                "report": daily_report(result, trade_plan, fii, dii, flow_source, news_items),
                "data_as_of": chart_rows[-1]["date"] if chart_rows else None,
                "data_provider": "Yahoo Finance via yfinance",
            }
            return self._send(200, response)
        except Exception as exc:
            print("Analysis endpoint error:", repr(exc))
            traceback.print_exc()
            return self._send(500, {
                "status": "error",
                "error": "Analysis failed while loading market data or calculating indicators.",
                "detail": type(exc).__name__,
                "retryable": True,
            })

    def log_message(self, fmt, *args):
        print("API:", fmt % args)
