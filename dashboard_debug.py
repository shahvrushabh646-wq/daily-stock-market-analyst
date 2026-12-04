import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
st.set_page_config(page_title="Daily Stock Market Analyst", layout="wide")
st.title("Daily Stock Market Analyst")

try:
    from config import SECTORS, CONFIG
    from data.market_data import get_daily_data, get_intraday_data
    from data.fii_dii import fetch_fii_dii, market_flow_score
    from data.institutional_data import get_bulk_deals, get_block_deals, institutional_score
    from data.news_data import get_news
    from strategies.strategy_engine import evaluate, plan
    from reports.report import daily_report
    import plotly.graph_objects as go
    st.success("All modules loaded successfully")
except Exception as e:
    st.error("Import error: " + str(e))
    st.code(traceback.format_exc())
    st.stop()

fii, dii, source = fetch_fii_dii()
st.info(f"FII Net: {fii:+.2f} | DII Net: {dii:+.2f} | Source: {source}")

sector = st.selectbox("Sector", list(SECTORS.keys()))
symbol = st.selectbox("Stock", SECTORS[sector])
cap = st.number_input("Capital", value=CONFIG["capital"], step=10000.0)

if st.button("Analyze"):
    daily = get_daily_data(symbol)
    intra = get_intraday_data(symbol)
    if daily.empty:
        st.error("Live data unavailable.")
    else:
        bulk = get_bulk_deals()
        block = get_block_deals()
        inst, _ = institutional_score(symbol, bulk, block)
        flow, _ = market_flow_score(fii, dii)
        news, items = get_news(symbol)
        r = evaluate(daily, intra, fii, dii, inst, news)
        r["df"].attrs["symbol"] = symbol
        p = plan(r["df"], cap)
        st.subheader(symbol)
        a,b,c,d = st.columns(4)
        a.metric("Score", r["score"]); b.metric("Decision", p["decision"]); c.metric("Entry", p["entry"]); d.metric("Stop Loss", p["stop_loss"])
        a,b,c = st.columns(3)
        a.metric("Target 1", p["targets"][0]); b.metric("Target 2", p["targets"][1]); c.metric("Target 3", p["targets"][2])
        st.metric("Risk:Reward", f"1:{p['risk_reward']}"); st.metric("Quantity", p["quantity"])
        st.subheader("Reasons")
        for x in r["reasons"]: st.write(f"- {x}")
        st.subheader("News")
        for x in items: st.write(f"- [{x['score']}] {x['title']}")
        st.subheader("Chart")
        fig = go.Figure(go.Candlestick(x=daily.index, open=daily["Open"], high=daily["High"], low=daily["Low"], close=daily["Close"]))
        fig.add_trace(go.Scatter(x=daily.index, y=r["df"]["EMA20"], name="EMA20"))
        fig.add_trace(go.Scatter(x=daily.index, y=r["df"]["EMA50"], name="EMA50"))
        fig.update_layout(height=500, xaxis_rangeslider_visible=False)
        st.plotly_chart(fig, use_container_width=True)
        st.subheader("Daily Report")
        st.code(daily_report(r, p, fii, dii, source, items))
