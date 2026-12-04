from config import SECTORS, CONFIG
from market_data import get_daily_data, get_intraday_data
from fii_dii import fetch_fii_dii
from institutional_data import get_bulk_deals, get_block_deals, institutional_score
from news_data import get_news
from strategy_engine import evaluate, plan
from report import daily_report


def run():
    fii, dii, source = fetch_fii_dii()
    bulk = get_bulk_deals()
    block = get_block_deals()
    results = []

    for sector, stocks in SECTORS.items():
        for symbol in stocks:
            try:
                daily = get_daily_data(symbol)
                intraday = get_intraday_data(symbol)
                if daily is None or daily.empty:
                    continue
                daily.attrs["symbol"] = symbol
                institutional, _ = institutional_score(symbol, bulk, block)
                news_score, items = get_news(symbol, limit=5)
                result = evaluate(daily, intraday, fii, dii, institutional, news_score)
                result["df"].attrs["symbol"] = symbol
                trade_plan = plan(
                    result["df"],
                    CONFIG["capital"],
                    CONFIG["risk_per_trade_pct"],
                    CONFIG["min_risk_reward"],
                    score=result["score"],
                )
                results.append((sector, result, trade_plan, items))
            except Exception as exc:
                print(f"Error scanning {symbol}: {exc}")

    results.sort(key=lambda item: item[1]["score"], reverse=True)
    if not results:
        print("No valid market data returned. Check data provider connectivity.")
        return

    best = results[0]
    print(daily_report(best[1], best[2], fii, dii, source, best[3]))
    print("TOP 5")
    for sector, result, trade_plan, items in results[:5]:
        print(result["symbol"], sector, result["score"], trade_plan["decision"])


if __name__ == "__main__":
    run()
