import json
import math
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit


def json_safe(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if hasattr(value, "item"):
        return json_safe(value.item())
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return str(value)


class handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, default=json_safe, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path in ("/api/health", "/health", "/api", "/api/index") or path.endswith("/health"):
            return self.send_json(200, {"status": "ok", "service": "daily-stock-market-analyst"})
        return self.send_json(404, {"error": "Route not found"})

    def do_POST(self):
        path = urlsplit(self.path).path.rstrip("/")
        if path not in ("/api/analyze", "/analyze", "/api", "/api/index") and not path.endswith("/analyze"):
            return self.send_json(404, {"error": "Route not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 10000:
                return self.send_json(413, {"error": "Request too large"})
            payload = json.loads(self.rfile.read(length) or b"{}")
            symbol = str(payload.get("symbol", "")).upper().strip()
            sector = str(payload.get("sector", "")).strip()
            try:
                capital = float(payload.get("capital", 100000))
            except (TypeError, ValueError):
                return self.send_json(400, {"error": "Capital must be a valid number"})
            if not math.isfinite(capital) or not 1000 <= capital <= 100000000:
                return self.send_json(400, {"error": "Capital must be between ₹1,000 and ₹10 crore"})

            # Heavy dependencies are loaded only for stock-analysis requests.
            from config import CONFIG, SECTORS
            from fii_dii import fetch_fii_dii
            from institutional_data import get_block_deals, get_bulk_deals, institutional_score
            from market_data import get_daily_data, get_intraday_data
            from news_data import get_news
            from report import daily_report
            from strategy_engine import evaluate, plan

            if symbol not in SECTORS.get(sector, []):
                return self.send_json(400, {"error": "Select a valid stock from the selected sector"})

            daily = get_daily_data(symbol)
            if daily is None or daily.empty or len(daily) < 25:
                return self.send_json(503, {"error": "Market data is currently unavailable for this stock. Please try again later."})
            daily.attrs["symbol"] = symbol
            intraday = get_intraday_data(symbol)
            fii, dii, source = fetch_fii_dii()
            bulk, block = get_bulk_deals(), get_block_deals()
            institutional, institutional_notes = institutional_score(symbol, bulk, block)
            news_score, news_items = get_news(symbol)
            result = evaluate(daily, intraday, fii, dii, institutional, news_score)
            result["df"].attrs["symbol"] = symbol
            trade_plan = plan(result["df"], capital, CONFIG["risk_per_trade_pct"], CONFIG["min_risk_reward"])

            chart_rows = []
            for stamp, row in result["df"].tail(100).iterrows():
                ema20, ema50 = float(row["EMA20"]), float(row["EMA50"])
                chart_rows.append({
                    "date": stamp.isoformat() if hasattr(stamp, "isoformat") else str(stamp),
                    "open": float(row["Open"]), "high": float(row["High"]),
                    "low": float(row["Low"]), "close": float(row["Close"]),
                    "ema20": ema20 if math.isfinite(ema20) else None,
                    "ema50": ema50 if math.isfinite(ema50) else None,
                })

            response = {
                "symbol": symbol, "sector": sector, "score": result["score"],
                "decision": trade_plan["decision"], "entry": trade_plan["entry"],
                "stop_loss": trade_plan["stop_loss"], "targets": trade_plan["targets"],
                "risk_reward": trade_plan["risk_reward"], "quantity": trade_plan["quantity"],
                "capital": capital, "fii": fii, "dii": dii, "flow_source": source,
                "institutional_notes": institutional_notes, "reasons": result["reasons"],
                "news": news_items, "chart": chart_rows,
                "report": daily_report(result, trade_plan, fii, dii, source, news_items),
                "data_as_of": chart_rows[-1]["date"] if chart_rows else None,
            }
            return self.send_json(200, response)
        except Exception as exc:
            print("Analysis endpoint error:", repr(exc))
            return self.send_json(500, {"error": "Analysis failed. Check Vercel Function Logs for the server-side cause."})

    def log_message(self, fmt, *args):
        print("API:", fmt % args)
