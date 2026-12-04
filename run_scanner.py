from config import SECTORS,CONFIG
from data.market_data import get_daily_data,get_intraday_data
from data.fii_dii import fetch_fii_dii,market_flow_score
from data.institutional_data import get_bulk_deals,get_block_deals,institutional_score
from data.news_data import get_news
from strategies.strategy_engine import evaluate,plan
from reports.report import daily_report

def run():
    fii,dii,source=fetch_fii_dii()
    bulk=get_bulk_deals();block=get_block_deals();results=[]
    for sector,stocks in SECTORS.items():
        for s in stocks:
            try:
                d=get_daily_data(s);i=get_intraday_data(s)
                if d.empty:continue
                inst,_=institutional_score(s,bulk,block);news,items=get_news(s,limit=5)
                r=evaluate(d,i,fii,dii,inst,news);r["df"].attrs["symbol"]=s
                p=plan(r["df"],CONFIG["capital"],CONFIG["risk_per_trade_pct"],CONFIG["min_risk_reward"])
                results.append((sector,r,p,items))
            except Exception as e:print("Error",s,e)
    results.sort(key=lambda x:x[1]["score"],reverse=True)
    if not results:print("No valid data.");return
    best=results[0]
    print(daily_report(best[1],best[2],fii,dii,source,best[3]))
    print("TOP 5")
    for sector,r,p,items in results[:5]:print(r["symbol"],sector,r["score"],p["decision"])
if __name__=="__main__":run()
