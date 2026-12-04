import pandas as pd
BULK="https://archives.nseindia.com/content/equities/bulk.csv"
BLOCK="https://archives.nseindia.com/content/equities/block.csv"

def _safe_csv(url):
    try:return pd.read_csv(url)
    except Exception:return pd.DataFrame()

def get_bulk_deals():return _safe_csv(BULK)
def get_block_deals():return _safe_csv(BLOCK)

def institutional_score(symbol,bulk,block):
    sym=symbol.replace(".NS","").upper();score=0;notes=[]
    for df,label in [(bulk,"Bulk deal"),(block,"Block deal")]:
        if not df.empty and "Symbol" in df.columns:
            m=df[df.Symbol.astype(str).str.upper()==sym]
            if not m.empty:score+=10;notes.append(f"{label} activity")
    return score,notes
