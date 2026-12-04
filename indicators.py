import pandas as pd

def ema(s,n):return s.ewm(span=n,adjust=False).mean()
def rsi(c,n=14):
 d=c.diff();g=d.clip(lower=0).rolling(n).mean();l=(-d.clip(upper=0)).rolling(n).mean();rs=g/l.replace(0,1e-9);return 100-100/(1+rs)
def macd(c,f=12,s=26,sig=9):
 line=ema(c,f)-ema(c,s);sig=ema(line,sig);return line,sig,line-sig
def atr(df,n=14):
 tr=pd.concat([df.High-df.Low,(df.High-df.Close.shift()).abs(),(df.Low-df.Close.shift()).abs()],axis=1).max(axis=1);return tr.rolling(n).mean()
def add_indicators(df):
 o=df.copy();o["EMA20"]=ema(o.Close,20);o["EMA50"]=ema(o.Close,50);o["EMA200"]=ema(o.Close,200);o["RSI"]=rsi(o.Close);o["MACD"],o["MACD_SIGNAL"],o["MACD_HIST"]=macd(o.Close);o["ATR"]=atr(o);o["VOL_AVG20"]=o.Volume.rolling(20).mean();o["VOLUME_RATIO"]=o.Volume/o.VOL_AVG20.replace(0,1e-9);o["VWAP"]=((o.High+o.Low+o.Close)/3*o.Volume).cumsum()/o.Volume.cumsum().replace(0,1e-9);return o
