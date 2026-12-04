import re

import requests

try:
    import feedparser
except Exception:
    feedparser = None

POS = {"beat": 2, "upgrade": 2, "profit": 2, "growth": 2, "order win": 3, "contract": 2, "expansion": 2, "buyback": 2, "dividend": 1, "approval": 2, "record": 2, "strong": 2}
NEG = {"loss": -2, "downgrade": -2, "penalty": -2, "probe": -2, "investigation": -2, "fraud": -3, "resign": -2, "delay": -1, "cut": -2, "warning": -2, "sell-off": -2, "weak": -2}


def clean(text):
    return re.sub(r"<[^>]+>", "", text or "").lower()


def sentiment(text):
    text = clean(text)
    score = sum(value for word, value in POS.items() if word in text)
    score += sum(value for word, value in NEG.items() if word in text)
    return max(-3, min(3, score))


def get_news(symbol, limit=10):
    if feedparser is None:
        return 0, []
    query = symbol.replace(".NS", "")
    url = f"https://news.google.com/rss/search?q={query}+stock+India&hl=en-IN&gl=IN&ceid=IN:en"
    try:
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
        response.raise_for_status()
        feed = feedparser.parse(response.content)
        items = []
        for entry in feed.entries[:limit]:
            title = entry.get("title", "")
            items.append({
                "title": title,
                "link": entry.get("link", ""),
                "published": entry.get("published", ""),
                "score": sentiment(title),
            })
        total = sum(item["score"] for item in items)
        return max(-10, min(10, total)), items
    except Exception as exc:
        print("News fetch failed:", repr(exc))
        return 0, []
