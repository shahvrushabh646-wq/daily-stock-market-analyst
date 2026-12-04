import sys
import traceback
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

st.set_page_config(page_title="Daily Stock Market Analyst", layout="wide")
st.title("Daily Stock Market Analyst")

try:
    from config import SECTORS, CONFIG
    from market_data import get_daily_data, get_intraday_data
    from fii_dii import fetch_fii_dii, market_flow_score
    from institutional_data import get_bulk_deals, get_block_deals, institutional_score
    from news_data import get_news
    from strategy_engine import evaluate, plan
    from report import daily_report
    import plotly.graph_objects as go
    st.success("All modules loaded successfully")
except Exception as exc:
    st.error("Import error: " + str(exc))
    st.code(traceback.format_exc())
    st.stop()

fii, dii, source = fetch_fii_dii()
st.info(f"FII Net: {fii:+.2f} | DII Net: {dii:+.2f} | Source: {source}")

sector = st.selectbox("Sector", list(SECTORS.keys()))
symbol = st.selectbox("Stock", SECTORS[sector])
capital = st.number_input("Capital", value=CONFIG["capital"], step=10000.0)

if st.button("Analyze"):
    daily = get_daily_data(symbol)
    intraday = get_intraday_data(symbol)
    if daily.empty:
        st.error("Live data unavailable.")
    else:
        bulk = get_bulk_deals()
        block = get_block_deals()
        institutional, _ = institutional_score(symbol, bulk, block)
        news_score, items = get_news(symbol)
        result = evaluate(daily, intraday, fii, dii, institutional, news_score)
        result["df"].attrs["symbol"] = symbol
        trade_plan = plan(result["df"], capital)

        st.subheader(symbol)
        a, b, c, d = st.columns(4)
        a.metric("Score", result["score"])
        b.metric("Decision", trade_plan["decision"])
        c.metric("Entry", trade_plan["entry"])
        d.metric("Stop Loss", trade_plan["stop_loss"])

        a, b, c = st.columns(3)
        a.metric("Target 1", trade_plan["targets"][0])
        b.metric("Target 2", trade_plan["targets"][1])
        c.metric("Target 3", trade_plan["targets"][2])
        st.metric("Risk:Reward", f"1:{trade_plan['risk_reward']}")
        st.metric("Quantity", trade_plan["quantity"])

        st.subheader("Reasons")
        for reason in result["reasons"]:
            st.write(f"- {reason}")

        st.subheader("News")
        for item in items:
            st.write(f"- [{item['score']}] {item['title']}")

        st.subheader("Chart")
        fig = go.Figure(go.Candlestick(
            x=daily.index, open=daily["Open"], high=daily["High"],
            low=daily["Low"], close=daily["Close"]
        ))
        fig.add_trace(go.Scatter(x=daily.index, y=result["df"]["EMA20"], name="EMA20"))
        fig.add_trace(go.Scatter(x=daily.index, y=result["df"]["EMA50"], name="EMA50"))
        fig.update_layout(height=500, xaxis_rangeslider_visible=False)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Daily Report")
        st.code(daily_report(result, trade_plan, fii, dii, source, items))
