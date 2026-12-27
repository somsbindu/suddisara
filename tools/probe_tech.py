"""ಟೆಕ್ ವಿಭಾಗಕ್ಕೆ ಉಚಿತ ಫೀಡ್‌ಗಳ ಪರೀಕ್ಷೆ. ಎಐ ಬಳಸುವುದಿಲ್ಲ, ಖರ್ಚಿಲ್ಲ."""
import feedparser, requests, time
UA = "SuddisaraBot/1.0 (+https://github.com/somsbindu/suddisara; RSS reader)"
C = [
 ("The Hindu gadgets", "https://www.thehindu.com/sci-tech/technology/gadgets/feeder/default.rss"),
 ("The Hindu technology", "https://www.thehindu.com/sci-tech/technology/feeder/default.rss"),
 ("The Hindu motoring", "https://www.thehindu.com/life-and-style/motoring/feeder/default.rss"),
 ("TOI auto", "https://timesofindia.indiatimes.com/rssfeeds/74317216.cms"),
 ("TOI tech", "https://timesofindia.indiatimes.com/rssfeeds/66949542.cms"),
 ("TOI gadgets", "https://timesofindia.indiatimes.com/rssfeeds/5880659.cms"),
 ("News18 tech", "https://www.news18.com/rss/tech.xml"),
 ("News18 auto", "https://www.news18.com/rss/auto.xml"),
 ("Indian Express auto", "https://indianexpress.com/section/auto/feed/"),
 ("Indian Express tech", "https://indianexpress.com/section/technology/feed"),
 ("NDTV carandbike", "https://feeds.feedburner.com/carandbike-latest"),
 ("NDTV gadgets360", "https://feeds.feedburner.com/gadgets360-latest"),
 ("NDTV gadgets", "https://feeds.feedburner.com/ndtvnews-gadgets"),
 ("Deccan Herald tech", "https://www.deccanherald.com/technology/feed"),
]
now = time.time()
for name, url in C:
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=20)
        f = feedparser.parse(r.content)
        ages = [(now - time.mktime(e.published_parsed)) / 3600 for e in f.entries if e.get("published_parsed")]
        fresh = sum(1 for a in ages if a < 24)
        print(f"TECH {name} | {r.status_code} | items {len(f.entries)} | <24h {fresh} | newest {min(ages):.1f}h" if ages else f"TECH {name} | {r.status_code} | items {len(f.entries)} | no dates")
        for e in f.entries[:3]:
            print("   -", e.get("title", "")[:90])
    except Exception as ex:
        print(f"TECH {name} | ERR {type(ex).__name__}")
