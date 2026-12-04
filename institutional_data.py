from io import StringIO

import pandas as pd
import requests

HEADERS = {"User-Agent": "Mozilla/5.0 DailyStockMarketAnalyst/1.0"}
BULK = "https://archives.nseindia.com/content/equities/bulk.csv"
BLOCK = "https://archives.nseindia.com/content/equities/block.csv"


def _safe_csv(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=8)
        response.raise_for_status()
        return pd.read_csv(StringIO(response.text))
    except Exception as exc:
        print("Institutional CSV fetch failed:", repr(exc))
        return pd.DataFrame()


def get_bulk_deals():
    return _safe_csv(BULK)


def get_block_deals():
    return _safe_csv(BLOCK)


def institutional_score(symbol, bulk, block):
    clean_symbol = symbol.replace(".NS", "").upper()
    notes = []
    found = False
    for frame, label in ((bulk, "Bulk deal"), (block, "Block deal")):
        if frame is not None and not frame.empty and "Symbol" in frame.columns:
            matches = frame[frame["Symbol"].astype(str).str.upper() == clean_symbol]
            if not matches.empty:
                found = True
                notes.append(f"{label} activity detected; buy/sell direction requires transaction-level verification")
    # Deal presence is not inherently bullish or bearish; never award a positive score without direction.
    return (1 if found else 0), notes
