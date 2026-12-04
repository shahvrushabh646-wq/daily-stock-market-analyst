def daily_report(r,p,f,d,source="",news_items=None):
    reasons="\n".join(f"- {x}" for x in r["reasons"]) or "- No setup"
    news="\n".join(f"- {x['title']} (score {x['score']})" for x in (news_items or [])) or "- No major news"
    bias = "BULLISH" if (f or 0)>0 or (d or 0)>0 else ("BEARISH" if (f or 0)<0 or (d or 0)<0 else "NEUTRAL / FLOWS UNAVAILABLE")
    fii_text = f"{f:+.2f} crore" if f is not None else "Unavailable (not verified)"
    dii_text = f"{d:+.2f} crore" if d is not None else "Unavailable (not verified)"
    return f"""DATE: TODAY
MARKET BIAS: {bias}
FII NET: {fii_text}
DII NET: {dii_text}
DATA SOURCE: {source}

TOP STOCK: {r['symbol']}
SCORE: {r['score']}/100

{reasons}

NEWS:
{news}

ENTRY: {p['entry']}
STOP LOSS: {p['stop_loss']}
TARGET 1: {p['targets'][0]}
TARGET 2: {p['targets'][1]}
TARGET 3: {p['targets'][2]}
RISK:REWARD: 1:{p['risk_reward']}
QUANTITY: {p['quantity']}
DECISION: {p['decision']}
"""
