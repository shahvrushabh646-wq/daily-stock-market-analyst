from indicators import add_indicators
from candles import candle_study


def evaluate(daily, intraday=None, fii=0, dii=0, inst=0, news=0):
    if daily is None or daily.empty or len(daily) < 25:
        symbol = daily.attrs.get("symbol", "UNKNOWN") if hasattr(daily, "attrs") else "UNKNOWN"
        return {"symbol": symbol, "score": 0, "reasons": ["Insufficient data"], "df": daily}

    df = add_indicators(daily)
    latest = df.iloc[-1]
    score = 0
    reasons = []

    if latest.Close > latest.EMA20 > latest.EMA50:
        score += 20
        reasons.append("Bullish trend")
    if 55 < latest.RSI < 75:
        score += 10
        reasons.append("Healthy RSI")
    if latest.MACD > latest.MACD_SIGNAL:
        score += 10
        reasons.append("MACD bullish")
    if latest.Close > df.High.iloc[-21:-1].max():
        score += 20
        reasons.append("20-day breakout")
    if latest.VOLUME_RATIO > 1.5:
        score += 10
        reasons.append(f"Volume {latest.VOLUME_RATIO:.2f}x")

    for pattern, detected in candle_study(df).items():
        if detected:
            score += 5
            reasons.append(f"Candle: {pattern}")
    fii_value = float(fii or 0)
    dii_value = float(dii or 0)
    if fii_value > 0 or dii_value > 0:
        score += 5
        reasons.append("FII/DII supportive")
    if inst > 0:
        score += 10
        reasons.append("Institutional activity")
    if news > 0:
        score += 10
        reasons.append("Positive news")

    if intraday is not None and not intraday.empty:
        intraday_indicators = add_indicators(intraday)
        if intraday_indicators.Close.iloc[-1] > intraday_indicators.VWAP.iloc[-1]:
            score += 10
            reasons.append("VWAP reclaim")

    return {
        "symbol": daily.attrs.get("symbol", "UNKNOWN"),
        "score": min(score, 100),
        "reasons": reasons,
        "df": df,
    }


def plan(df, capital=100000, risk=0.75, min_rr=2.0):
    if df is None or df.empty:
        return {
            "entry": 0, "stop_loss": 0, "targets": [0, 0, 0],
            "risk_reward": 0, "quantity": 0, "decision": "WAIT",
        }

    latest = df.iloc[-1]
    entry = float(latest.Close)
    stop_loss = float(min(latest.Low, latest.EMA20) - 0.25 * latest.ATR)
    risk_per_share = max(entry - stop_loss, 0.01)
    targets = [entry + 2 * risk_per_share, entry + 3 * risk_per_share, entry + 4 * risk_per_share]
    risk_reward = (targets[0] - entry) / risk_per_share
    quantity = int(capital * risk / 100 / risk_per_share)

    return {
        "entry": round(entry, 2),
        "stop_loss": round(stop_loss, 2),
        "targets": [round(value, 2) for value in targets],
        "risk_reward": round(risk_reward, 2),
        "quantity": quantity,
        "decision": "BUY CANDIDATE" if risk_reward >= min_rr and quantity > 0 else "WAIT",
    }
