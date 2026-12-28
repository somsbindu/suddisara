"""ಸಂಪಾದಕರೇ ಬರೆದ ಸುದ್ದಿಗಳನ್ನು (ಉದಾ: ಗಂಟೆಯ ಮೇಲ್) ಅವರು ಬರೆದಂತೆಯೇ ಸೈಟಿಗೆ ಹಾಕುತ್ತದೆ.
OWN_FILE: [{"story": {...}, "replace": [ಹಳೆಯ ಸುದ್ದಿ id ...]}] . ಎಐ ಬರಹ ಇಲ್ಲ; ಚಿತ್ರ ಮತ್ತು ಮುಖ್ಯ ಸುದ್ದಿಗೆ ಗಾಮಾ ಗ್ರಾಫಿಕ್ ಮಾತ್ರ."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import update_news as u
import photos, gfx

items = json.loads((ROOT / os.environ["OWN_FILE"]).read_text(encoding="utf-8"))
news = u.load_json(u.NEWS_FILE, {"stories": []})
state = u.load_json(u.SEEN_FILE, {})
by_id = {s["id"]: s for s in news["stories"]}
have = set(by_id)
new = []
for it in items:
    s = it["story"]
    if s["id"] in have:
        print("ಈಗಾಗಲೇ ಇದೆ:", s["id"]); continue
    old = [by_id[i] for i in it.get("replace", []) if i in by_id]
    en = []
    for o in old:
        en += o.get("en", [])
        if not s.get("img") and o.get("img") and (o.get("wiki") or "") == (s.get("wiki") or "-"):
            s["img"] = o["img"]  # ಅದೇ ವ್ಯಕ್ತಿಯ ಚಿತ್ರ ಹಳೆಯ ಸುದ್ದಿಯಲ್ಲಿ ಪರಿಶೀಲನೆಯಾಗಿತ್ತು
    for l in s.get("links", []):
        slug = re.sub(r"\.(ece|cms|html?)$", "", l["u"].rstrip("/").split("/")[-1])
        slug = re.sub(r"article\d+|\d{6,}", "", slug).replace("-", " ").strip()
        if slug: en.append(slug)
    s["en"] = en[:8]
    s.pop("mine", None)
    news["stories"] = [x for x in news["stories"] if x["id"] not in it.get("replace", [])]
    for o in old: print("  - ತೆಗೆದದ್ದು:", o["id"], o["t"][:70])
    new.append(s)
    print("  + ಹಾಕಿದ್ದು:", s["id"], s["sec"], s["t"][:70])
news["stories"] = sorted(new + news["stories"], key=lambda x: x.get("at", ""), reverse=True)
try:
    print("ಚಿತ್ರ:", photos.add_photos(new))
except Exception as e:
    print("  ! ಚಿತ್ರ ಹಂತ ಬಿಡಲಾಗಿದೆ", type(e).__name__)
for s in [x for x in new if x.get("hot")]:
    gfx.add_graphics([s], state)
gfx.prune(news["stories"])
from datetime import datetime
news["updated"] = datetime.now(u.IST).isoformat(timespec="seconds")
u.save_json(u.NEWS_FILE, news)
u.save_json(u.SEEN_FILE, state)
print("ಒಟ್ಟು ಸುದ್ದಿ:", len(news["stories"]))
