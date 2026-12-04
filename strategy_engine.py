import math

from indicators import add_indicators
from candles import candle_study


def _number(value, default=0.0):
    try:
        result = float(value)
        return result if math.isfinite(result) else default
    except (TypeError, ValueError):
        return default


def evaluate(daily, intraday=None, fii=None, dii=None, inst=0, news=0):
    if daily is None or daily.empty or len(daily) < 60:
        symbol = daily.attrs.get("symbol", "UNKNOWN") if hasattr(daily, "attrs") else "UNKNOWN"
        return {"symbol": symbol, "score": 0, "reasons": ["Insufficient price history (minimum 60 daily candles)"], "df": daily}

    df = add_indicators(daily)
    latest = df.iloc[-1]
    score = 0
    reasons = []

    if all(math.isfinite(_number(latest.get(key), float("nan"))) for key in ("Close", "EMA20", "EMA50")) and latest.Close > latest.EMA20 > latest.EMA50:
        score += 25
        reasons.append("Bullish trend: price above EMA20 above EMA50")
    elif latest.Close < latest.EMA20 < latest.EMA50:
        reasons.append("Bearish trend")

    rsi_value = _number(latest.get("RSI"), float("nan"))
    if math.isfinite(rsi_value) and 55 < rsi_value < 70:
        score += 10
        reasons.append("Positive RSI momentum")
    elif math.isfinite(rsi_value) and rsi_value >= 75:
        reasons.append("RSI overbought: avoid chasing")

    if _number(latest.get("MACD"), float("nan")) > _number(latest.get("MACD_SIGNAL"), float("nan")):
        score += 10
        reasons.append("MACD bullish")

    if latest.Close > df.High.iloc[-21:-1].max():
        score += 15
        reasons.append("20-day price breakout")

    volume_ratio = _number(latest.get("VOLUME_RATIO"), 0)
    if volume_ratio > 1.5:
        score += 10
        reasons.append(f"Volume confirmation: {volume_ratio:.2f}x average")

    patterns = candle_study(df)
    detected = [name for name, active in patterns.items() if active and name != "20-Day Breakout"]
    if detected:
        score += min(10, 5 * len(detected))
        reasons.extend(f"Candle pattern: {name}" for name in detected)

    for label, value in (("FII", fii), ("DII", dii)):
        if value is not None:
            flow = _number(value, 0)
            if flow > 0:
                score += 3
                reasons.append(f"{label} net buying (reported)")
            elif flow < 0:
                score -= 3
                reasons.append(f"{label} net selling (reported)")
        else:
            reasons.append(f"{label} flow unavailable; excluded from score")

    if inst:
        # Deal presence alone does not reveal whether institutions bought or sold.
        reasons.append("Bulk/block deal activity detected; direction not verified")

    news_value = _number(news, 0)
    if news_value > 0:
        score += 5
        reasons.append("Positive news sentiment")
    elif news_value < 0:
        score -= 5
        reasons.append("Negative news sentiment")

    if intraday is not None and not intraday.empty and len(intraday) >= 20:
        intra = add_indicators(intraday)
        close_value = _number(intra.Close.iloc[-1], float("nan"))
        vwap_value = _number(intra.VWAP.iloc[-1], float("nan"))
        if math.isfinite(close_value) and math.isfinite(vwap_value) and close_value > vwap_value:
            score += 10
            reasons.append("Intraday price above VWAP")

    return {
        "symbol": daily.attrs.get("symbol", "UNKNOWN"),
        "score": max(0, min(int(score), 100)),
        "reasons": reasons or ["No strong positive setup detected"],
        "df": df,
    }


def plan(df, capital=100000, risk=0.75, min_rr=2.0, score=0):
    empty = {
        "entry": 0, "stop_loss": 0, "targets": [0, 0, 0],
        "risk_reward": 0, "quantity": 0, "decision": "WAIT",
    }
    if df is None or df.empty:
        return empty

    latest = df.iloc[-1]
    entry = _number(latest.get("Close"), float("nan"))
    atr_value = _number(latest.get("ATR"), float("nan"))
    ema20 = _number(latest.get("EMA20"), float("nan"))
    low = _number(latest.get("Low"), float("nan"))

    if not all(math.isfinite(x) and x > 0 for x in (entry, atr_value, ema20, low)):
        return empty

    stop_loss = min(low, ema20) - 0.25 * atr_value
    risk_per_share = entry - stop_loss
    if not math.isfinite(risk_per_share) or risk_per_share <= 0:
        return empty

    capital_value = _number(capital, 0)
    risk_pct = _number(risk, 0)
    if capital_value < 1000 or risk_pct <= 0:
        return empty

    risk_amount = capital_value * risk_pct / 100
    risk_quantity = int(risk_amount // risk_per_share)
    affordable_quantity = int(capital_value // entry)
    quantity = max(0, min(risk_quantity, affordable_quantity))

    targets = [entry + multiple * risk_per_share for multiple in (2, 3, 4)]
    risk_reward = (targets[0] - entry) / risk_per_share
    trend_confirmed = entry > ema20 > _number(latest.get("EMA50"), float("nan"))
    qualified = _number(score, 0) >= 55 and trend_confirmed and risk_reward >= min_rr and quantity > 0

    return {
        "entry": round(entry, 2),
        "stop_loss": round(stop_loss, 2),
        "targets": [round(value, 2) for value in targets],
        "risk_reward": round(risk_reward, 2),
        "quantity": quantity,
        "decision": "BUY CANDIDATE" if qualified else "WAIT",
    }
