import json
import math
import os
import sys
import traceback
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
    raise TypeError("Cannot serialize " + type(value).__name__)


class handler(BaseHTTPRequestHandler):
    def _send(self, status, payload):
        body = json.dumps(payload, default=json_safe, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0].rstrip("/")
        if path in ("/api/health", "/api/analyze", "/health", ""):
            return self._send(200, {
                "status": "ok",
                "service": "daily-stock-market-analyst",
                "message": "API is running. Submit POST /api/analyze for stock analysis."
            })
        return self._send(404, {"error": "Route not found"})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 10000:
                return self._send(400 if length <= 0 else 413, {"error": "Invalid request size"})
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return self._send(400, {"error": "Request body must be valid JSON"})

            # Heavy dependencies load only for analysis; health checks stay lightweight.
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

            allowed = {item for stocks in SECTORS.values() for item in stocks}
            if symbol not in allowed or symbol not in SECTORS.get(sector, []):
                return self._send(400, {"error": "Select a valid stock from the selected sector"})
            if not math.isfinite(capital) or not 1000 <= capital <= 100000000:
                return self._send(400, {"error": "Capital must be between ₹1,000 and ₹10 crore"})

            daily = get_daily_data(symbol)
            if daily is None or daily.empty or len(daily) < 60:
                return self._send(503, {"error": "Market price history is unavailable or insufficient. Please retry later."})
            daily.attrs["symbol"] = symbol

            intraday = get_intraday_data(symbol)
            fii, dii, source = fetch_fii_dii()
            bulk, block = get_bulk_deals(), get_block_deals()
            institutional, institutional_notes = institutional_score(symbol, bulk, block)
            news_score, news_items = get_news(symbol)

            result = evaluate(daily, intraday, fii, dii, institutional, news_score)
            analyzed = result["df"]
            analyzed.attrs["symbol"] = symbol
            trade_plan = plan(
                analyzed, capital,
                CONFIG["risk_per_trade_pct"],
                CONFIG["min_risk_reward"],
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
                "symbol": symbol, "sector": sector,
                "score": int(result["score"]),
                "decision": trade_plan["decision"],
                "entry": trade_plan["entry"],
                "stop_loss": trade_plan["stop_loss"],
                "targets": trade_plan["targets"],
                "risk_reward": trade_plan["risk_reward"],
                "quantity": trade_plan["quantity"],
                "capital": capital,
                "fii": fii, "dii": dii, "flow_source": source,
                "institutional_notes": institutional_notes,
                "reasons": result["reasons"], "news": news_items,
                "chart": chart_rows,
                "report": daily_report(result, trade_plan, fii, dii, source, news_items),
                "data_as_of": chart_rows[-1]["date"] if chart_rows else None,
            }
            return self._send(200, response)
        except Exception as exc:
            print("Analysis endpoint error:", repr(exc))
            traceback.print_exc()
            return self._send(500, {
                "error": "Analysis failed while loading market data or calculating indicators.",
                "detail": type(exc).__name__
            })

    def log_message(self, fmt, *args):
        print("API:", fmt % args)
