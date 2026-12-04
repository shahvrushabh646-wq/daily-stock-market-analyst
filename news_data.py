import re
try:
    import feedparser
except Exception:
    feedparser=None

POS={"beat":2,"upgrade":2,"profit":2,"growth":2,"order win":3,"contract":2,"expansion":2,"buyback":2,"dividend":1,"approval":2,"record":2,"strong":2}
NEG={"loss":-2,"downgrade":-2,"penalty":-2,"probe":-2,"investigation":-2,"fraud":-3,"resign":-2,"delay":-1,"cut":-2,"warning":-2,"sell-off":-2,"weak":-2}

def clean(text):return re.sub(r"<[^>]+>","",text or "").lower()

def sentiment(text):
    t=clean(text);score=0
    for w,v in POS.items():
        if w in t:score+=v
    for w,v in NEG.items():
        if w in t:score+=v
    return max(-3,min(3,score))

def get_news(symbol,limit=10):
    query=symbol.replace(".NS","")
    if feedparser is None:return 0,[]
    url=f"https://news.google.com/rss/search?q={query}+stock+India&hl=en-IN&gl=IN&ceid=IN:en"
    try:
        feed=feedparser.parse(url)
        items=[]
        for e in feed.entries[:limit]:
            title=e.get("title","");link=e.get("link","");published=e.get("published","")
            items.append({"title":title,"link":link,"published":published,"score":sentiment(title)})
        return max(-10,min(10,sum(i["score"] for i in items))),items
    except Exception:
        return 0,[]
