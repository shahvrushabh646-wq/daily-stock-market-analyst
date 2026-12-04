def bullish_engulfing(df):
 if len(df)<2:return False
 p,c=df.iloc[-2],df.iloc[-1];return p.Close<p.Open and c.Close>c.Open and c.Close>p.Open and c.Open<p.Close
def hammer(df):
 c=df.iloc[-1];b=abs(c.Close-c.Open);lo=min(c.Open,c.Close)-c.Low;hi=c.High-max(c.Open,c.Close);return lo>2*b and hi<b
def inside_bar(df):
 if len(df)<2:return False
 p,c=df.iloc[-2],df.iloc[-1];return c.High<p.High and c.Low>p.Low
def breakout(df,n=20):
 if len(df)<n+1:return False
 return df.Close.iloc[-1]>df.High.iloc[-n:-1].max()
def candle_study(df):return {"Bullish Engulfing":bullish_engulfing(df),"Hammer":hammer(df),"Inside Bar":inside_bar(df),"20-Day Breakout":breakout(df)}
