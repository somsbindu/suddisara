"""ಎಲ್ಲ ಫೀಡ್‌ಗಳನ್ನು ಹಳೆಯ ಮತ್ತು ಹೊಸ ಗುರುತಿನಿಂದ (User-Agent) ಪರೀಕ್ಷಿಸುವುದು (ಎಐ ಇಲ್ಲ, ಖರ್ಚಿಲ್ಲ)."""
import json, time, requests, feedparser

UAS = {
    "old": "Mozilla/5.0 (compatible; SuddisaraBot/1.0; personal non-commercial news reader)",
    "new": "SuddisaraBot/1.0 (+https://github.com/somsbindu/suddisara; RSS reader)",
}
feeds = json.load(open("feeds.json"))["feeds"]
res = {}
for f in feeds:
    for name, ua in UAS.items():
        try:
            r = requests.get(f["url"], headers={"User-Agent": ua, "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.5"}, timeout=25)
            n = len(feedparser.parse(r.content).entries) if r.status_code == 200 else 0
            res[(f["url"], name)] = (r.status_code, n)
            link = ""
            if name == "new" and n:
                e = feedparser.parse(r.content).entries[0]
                a = requests.get(e.get("link", ""), headers={"User-Agent": ua}, timeout=25)
                link = f" article={a.status_code}"
            print(f"{name} {r.status_code} items={n}{link} {f['name']} {f['url']}")
        except Exception as e:
            print(f"{name} ERR {f['name']} {f['url']} {e}")
        time.sleep(1)
old_ok = sum(1 for (u, n), v in res.items() if n == "old" and v[1])
new_ok = sum(1 for (u, n), v in res.items() if n == "new" and v[1])
print(f"SUMMARY old_ok={old_ok} new_ok={new_ok} total={len(feeds)}")
for f in feeds:
    o, n = res.get((f["url"], "old")), res.get((f["url"], "new"))
    if o and n and bool(o[1]) != bool(n[1]):
        print("DIFF", f["url"], "old", o, "new", n)
