import pandas as pd

try:
    import yfinance as yf
except Exception:
    yf = None


def _clean(df):
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [column[0] for column in df.columns]
    df = df.rename(columns=str.title)
    required = ["Open", "High", "Low", "Close", "Volume"]
    return df[required].dropna() if all(column in df.columns for column in required) else pd.DataFrame()


def get_daily_data(symbol, period="2y"):
    if yf is None:
        return pd.DataFrame()
    try:
        data = yf.download(
            symbol, period=period, interval="1d",
            auto_adjust=False, progress=False, threads=False, timeout=12,
        )
        return _clean(data)
    except Exception as exc:
        print("Daily market data fetch failed:", repr(exc))
        return pd.DataFrame()


def get_intraday_data(symbol, interval="15m", period="5d"):
    if yf is None:
        return pd.DataFrame()
    try:
        data = yf.download(
            symbol, period=period, interval=interval,
            auto_adjust=False, progress=False, threads=False, timeout=10,
        )
        return _clean(data)
    except Exception as exc:
        print("Intraday market data fetch failed:", repr(exc))
        return pd.DataFrame()
