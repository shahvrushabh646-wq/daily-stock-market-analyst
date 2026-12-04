from core.indicators import add_indicators
from core.candles import candle_study

def evaluate(daily,intraday=None,fii=0,dii=0,inst=0,news=0):
    if daily is None or daily.empty or len(daily)<25:
        sym=daily.attrs.get("symbol","UNKNOWN") if hasattr(daily,"attrs") else "UNKNOWN"
        return {"symbol":sym,"score":0,"reasons":["Insufficient data"],"df":daily}
    df=add_indicators(daily);l=df.iloc[-1];s=0;r=[]
    if l.Close>l.EMA20>l.EMA50:s+=20;r.append("Bullish trend")
    if 55<l.RSI<75:s+=10;r.append("Healthy RSI")
    if l.MACD>l.MACD_SIGNAL:s+=10;r.append("MACD bullish")
    if l.Close>df.High.iloc[-21:-1].max():s+=20;r.append("20-day breakout")
    if l.VOLUME_RATIO>1.5:s+=10;r.append(f"Volume {l.VOLUME_RATIO:.2f}x")
    for k,v in candle_study(df).items():
        if v:s+=5;r.append(f"Candle: {k}")
    if fii>0 or dii>0:s+=5;r.append("FII/DII supportive")
    if inst>0:s+=10;r.append("Institutional activity")
    if news>0:s+=10;r.append("Positive news")
    if intraday is not None and not intraday.empty:
        iv=add_indicators(intraday)
        if iv.Close.iloc[-1]>iv.VWAP.iloc[-1]:s+=10;r.append("VWAP reclaim")
    return {"symbol":daily.attrs.get("symbol","UNKNOWN"),"score":min(s,100),"reasons":r,"df":df}

def plan(df,capital=100000,risk=0.75,min_rr=2.0):
    if df is None or df.empty:return {"entry":0,"stop_loss":0,"targets":[0,0,0],"risk_reward":0,"quantity":0,"decision":"WAIT"}
    l=df.iloc[-1];e=float(l.Close);st=float(min(l.Low,l.EMA20)-0.25*l.ATR);rk=max(e-st,.01)
    t=[e+2*rk,e+3*rk,e+4*rk];rr=(t[0]-e)/rk;q=int(capital*risk/100/rk)
    return {"entry":round(e,2),"stop_loss":round(st,2),"targets":[round(x,2) for x in t],"risk_reward":round(rr,2),"quantity":q,"decision":"BUY CANDIDATE" if rr>=min_rr and q>0 else "WAIT"}
