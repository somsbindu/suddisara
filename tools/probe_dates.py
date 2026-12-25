"""ಸೈಟಿನ ಸುದ್ದಿಗಳ ಮೂಲ ಲೇಖನದ ಪ್ರಕಟಣೆ ದಿನಾಂಕ ಮತ್ತು ದಿನಾಂಕವಿಲ್ಲದ ಫೀಡ್ ಐಟಂಗಳ ಪರೀಕ್ಷೆ (ಎಐ ಇಲ್ಲ, ಖರ್ಚಿಲ್ಲ)."""
import json, time, sys
import requests, feedparser
sys.path.insert(0, ".")
import update_news as u

news = json.load(open("docs/news.json", encoding="utf-8"))
for s in news["stories"][:120]:
    links = s.get("links") or []
    if not links:
        continue
    _, d = u.article_page(links[0]["u"])
    flag = "STALE" if u.is_stale(d) else "ok"
    print(f"STORY {flag} {s['id']} page={d.isoformat() if d else '-'} {links[0]['n']} | {s['t'][:70]}")
    time.sleep(0.5)

cfg = json.load(open("feeds.json"))
for f in cfg["feeds"]:
    try:
        r = requests.get(f["url"], headers={"User-Agent": u.FEED_UA}, timeout=25)
        es = feedparser.parse(r.content).entries
    except Exception as e:
        print(f"FEED ERR {f['name']} {e}"); continue
    nodate = [e for e in es if not u.entry_time(e)]
    print(f"FEED {f['name']} items={len(es)} nodate={len(nodate)} {f['url']}")
    for e in es:
        if "jharkhand" in (e.get("link", "") + e.get("title", "")).lower():
            _, d = u.article_page(e.get("link", ""))
            print(f"  JH feed={u.entry_time(e)} page={d} {e.get('title','')[:70]} {e.get('link','')}")
