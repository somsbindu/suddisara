"""ಬಳಕೆದಾರರು ಕೇಳಿದ ಸುದ್ದಿಗಳನ್ನು ಕೊಟ್ಟ ಲೇಖನ ಕೊಂಡಿಗಳಿಂದ ಬರೆದು ಸೈಟಿಗೆ ಸೇರಿಸುತ್ತದೆ (ಒಮ್ಮೆಗೆ ಮಾತ್ರ).
ಬಳಕೆ: SUDDI_MANUAL ನಲ್ಲಿ JSON ಪಟ್ಟಿ: [{"sec": "tech", "items": [{"source", "link", "title", "time", "summary"}]}]
ಕೈಯಾರೆ ಆರಿಸಿದ ಸುದ್ದಿಗಳಾದ್ದರಿಂದ 36 ಗಂಟೆಯ ಹಳೆಯ-ಲೇಖನ ಪರೀಕ್ಷೆ ಇಲ್ಲಿ ಅನ್ವಯಿಸುವುದಿಲ್ಲ."""
import json, os, sys
from datetime import datetime
os.environ["SUDDI_ARTICLE_MAX_AGE_HOURS"] = "100000"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import update_news as u

picks = json.loads(os.environ["SUDDI_MANUAL"])
news = u.load_json(u.NEWS_FILE, {"updated": None, "stories": []})
new = []
for p in picks:
    group = [{"key": u.link_key(c["link"]), "source": c["source"], "link": c["link"], "title": c["title"],
              "summary": c.get("summary", ""), "sec_hint": p["sec"], "category": "", "time": c["time"]}
             for c in p["items"]]
    pick = {"items": list(range(len(group))), "sec": p["sec"], "hot": False, "contested": False}
    if u.already_covered(group, news["stories"] + new):
        print(f"  - ಈಗಾಗಲೇ ಇದೆ: {group[0]['title']}")
        continue
    st = u.write_story(group, pick)
    if not st:
        print(f"  ! ಬರೆಯಲಾಗಲಿಲ್ಲ: {group[0]['title']}")
        continue
    st["sec"] = p["sec"]  # ಬಳಕೆದಾರರು ಹೇಳಿದ ವಿಭಾಗ
    u.fix_us_lawmakers(st, pick.get("_src", ""))
    new.append(st)
    print(f"  ✓ [{st['sec']}] {st['t']} ({u.kannada_words(st['body'])} ಪದಗಳು)")
if new:
    try:
        import photos
        photos.add_photos(new)
    except Exception as e:
        print(f"  ! ಚಿತ್ರ ಹಂತ ಬಿಡಲಾಗಿದೆ: {e}")
    stories = sorted(new + news["stories"], key=lambda s: s["at"], reverse=True)
    u.save_json(u.NEWS_FILE, {"updated": datetime.now(u.IST).isoformat(timespec="seconds"),
                              "stories": stories[:u.KEEP_STORIES]})
pin, pout = u.PRICES.get(u.MODEL, (0.0, 0.0))
t = u.usage_total
print(f"ಹೊಸ ಸುದ್ದಿ: {len(new)} | ಖರ್ಚು: ${(t['in'] * pin + t['cache_read'] * pin * 0.1 + t['out'] * pout) / 1e6:.3f}")
