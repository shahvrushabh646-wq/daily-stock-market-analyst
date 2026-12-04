import streamlit as st
import plotly.graph_objects as go

from config import SECTORS, CONFIG
from market_data import get_daily_data, get_intraday_data
from fii_dii import fetch_fii_dii, market_flow_score
from institutional_data import get_bulk_deals, get_block_deals, institutional_score
from news_data import get_news
from strategy_engine import evaluate, plan
from report import daily_report

st.set_page_config(page_title="Daily Stock Market Analyst", layout="wide")
st.title("Daily Stock Market Analyst")
st.caption("FII/DII + all-sector + news scanning. Educational research tool only.")

fii, dii, source = fetch_fii_dii()
st.info(f"FII Net: {fii:+.2f} | DII Net: {dii:+.2f} | Source: {source}")

sector = st.selectbox("Sector", list(SECTORS.keys()))
symbol = st.selectbox("Stock", SECTORS[sector])
cap = st.number_input("Capital", value=CONFIG["capital"], step=10000.0)

if st.button("Analyze"):
    daily = get_daily_data(symbol)
    intra = get_intraday_data(symbol)
    if daily.empty:
        st.error("Live data unavailable. Check internet/yfinance.")
    else:
        bulk = get_bulk_deals()
        block = get_block_deals()
        inst, _ = institutional_score(symbol, bulk, block)
        news, items = get_news(symbol)
        result = evaluate(daily, intra, fii, dii, inst, news)
        result["df"].attrs["symbol"] = symbol
        plan_result = plan(result["df"], cap)

        st.subheader(symbol)
        a, b, c, d = st.columns(4)
        a.metric("Score", result["score"])
        b.metric("Decision", plan_result["decision"])
        c.metric("Entry", plan_result["entry"])
        d.metric("Stop Loss", plan_result["stop_loss"])

        a, b, c = st.columns(3)
        a.metric("Target 1", plan_result["targets"][0])
        b.metric("Target 2", plan_result["targets"][1])
        c.metric("Target 3", plan_result["targets"][2])
        st.metric("Risk:Reward", f"1:{plan_result['risk_reward']}")
        st.metric("Quantity", plan_result["quantity"])

        st.subheader("Reasons")
        for reason in result["reasons"]:
            st.write(f"- {reason}")

        st.subheader("News")
        for item in items:
            st.write(f"- [{item['score']}] {item['title']}")

        st.subheader("Chart")
        fig = go.Figure(go.Candlestick(
            x=daily.index, open=daily["Open"], high=daily["High"],
            low=daily["Low"], close=daily["Close"], name="Price"
        ))
        fig.add_trace(go.Scatter(
            x=daily.index, y=result["df"]["EMA20"], name="EMA20"
        ))
        fig.add_trace(go.Scatter(
            x=daily.index, y=result["df"]["EMA50"], name="EMA50"
        ))
        fig.update_layout(height=500, xaxis_rangeslider_visible=False)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Daily Report")
        st.code(daily_report(result, plan_result, fii, dii, source, items))
