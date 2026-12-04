import pandas as pd
try:
    import yfinance as yf
except Exception:
    yf=None

def _clean(df):
    if df is None or df.empty:return pd.DataFrame()
    if isinstance(df.columns,pd.MultiIndex):df.columns=[x[0] for x in df.columns]
    df=df.rename(columns=str.title)
    need=["Open","High","Low","Close","Volume"]
    return df[need].dropna() if all(c in df.columns for c in need) else pd.DataFrame()

def get_daily_data(s,period="2y"):
    if yf is None:return pd.DataFrame()
    try:return _clean(yf.download(s,period=period,interval="1d",auto_adjust=False,progress=False))
    except Exception:return pd.DataFrame()

def get_intraday_data(s,interval="15m",period="5d"):
    if yf is None:return pd.DataFrame()
    try:return _clean(yf.download(s,period=period,interval=interval,auto_adjust=False,progress=False))
    except Exception:return pd.DataFrame()
