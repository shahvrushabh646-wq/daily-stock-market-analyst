import requests,re
HEADERS={"User-Agent":"Mozilla/5.0"}
NSE_URL="https://www.nseindia.com/reports/fii-dii"

def fetch_fii_dii():
    try:
        s=requests.Session();s.headers.update(HEADERS)
        s.get("https://www.nseindia.com",timeout=10)
        r=s.get(NSE_URL,timeout=15);r.raise_for_status()
        nums=re.findall(r"([-+]?\d+(?:\.\d+)?)",r.text)
        if len(nums)>=2:return float(nums[-2]),float(nums[-1]),"NSE live"
    except Exception:pass
    return 0.0,0.0,"fallback"

def market_flow_score(fii,dii):
    s=0;n=[]
    if fii>0:s+=5;n.append("FII net buying")
    elif fii<0:s-=5;n.append("FII net selling")
    if dii>0:s+=5;n.append("DII net buying")
    elif dii<0:s-=5;n.append("DII net selling")
    return s,n
