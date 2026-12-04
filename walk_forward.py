import pandas as pd,numpy as np

def walk_forward(df,train_window=120,test_window=20):
    if df is None or df.empty or len(df)<train_window+test_window:return pd.DataFrame()
    results=[]
    for start in range(0,len(df)-train_window-test_window+1,test_window):
        train=df.iloc[start:start+train_window]
        test=df.iloc[start+train_window:start+train_window+test_window]
        if test.empty:continue
        entry=test.Close.iloc[0];exit_=test.Close.iloc[-1]
        ret=(exit_-entry)/entry*100
        results.append({"train_start":train.index[0],"test_start":test.index[0],"return_pct":ret})
    return pd.DataFrame(results)
