"""ಸಂಪಾದಕರೇ ಬರೆದ ಸುದ್ದಿಗಳನ್ನು (ಉದಾ: ಗಂಟೆಯ ಮೇಲ್) ಅವರು ಬರೆದಂತೆಯೇ ಸೈಟಿಗೆ ಹಾಕುತ್ತದೆ.
OWN_FILE: [{"story": {...}, "replace": [ಹಳೆಯ ಸುದ್ದಿ id ...]}] . ಎಐ ಬರಹ ಇಲ್ಲ; ಚಿತ್ರ ಮತ್ತು ಮುಖ್ಯ ಸುದ್ದಿಗೆ ಗಾಮಾ ಗ್ರಾಫಿಕ್ ಮಾತ್ರ."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import update_news as u
import photos, gfx

GFX_IDS = [x for x in os.environ.get("GFX_IDS", "").split(",") if x.strip()]
if GFX_IDS:
    # ಸಂಪಾದಕರು ಕೇಳಿದ ಸುದ್ದಿಗಳಿಗೆ ಮಾತ್ರ ಗ್ರಾಫಿಕ್ (ದಿನದ ಮಿತಿ ಮೀರಿ, ಅವರ ಒಪ್ಪಿಗೆಯಂತೆ)
    news = u.load_json(u.NEWS_FILE, {"stories": []})
    key = os.environ.get("GAMMA_KEY", "").strip()
    for s in news["stories"]:
        if s["id"] in GFX_IDS and not s.get("gfx"):
            b = gfx.make(s, key)
            if b:
                gfx.OUT.mkdir(parents=True, exist_ok=True)
                ext = "jpg" if b[:3] == b"\xff\xd8\xff" else "png"
                (gfx.OUT / f"{s['id']}.{ext}").write_bytes(b)
                s["gfx"] = f"g/{s['id']}.{ext}"
                print("  ✓ ಗ್ರಾಫಿಕ್:", s["t"][:60])
    u.save_json(u.NEWS_FILE, news)
    sys.exit(0)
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
    print("ಚಿತ್ರ:", photos.add_photos([x for x in new if not x.get("pic") and not x.get("embed")]))  # ಸಂಪಾದಕರ ಚಿತ್ರ ಇದ್ದರೆ ಬೇರೆ ಚಿತ್ರ ಬೇಡ
except Exception as e:
    print("  ! ಚಿತ್ರ ಹಂತ ಬಿಡಲಾಗಿದೆ", type(e).__name__)
for s in [x for x in new if (x.get("hot") or not x.get("img")) and not x.get("pic") and not x.get("embed")]:  # ಮುಖ್ಯ ಸುದ್ದಿ ಮತ್ತು ಫೋಟೋ ಇಲ್ಲದವಕ್ಕೆ
    gfx.add_graphics([s], state)
gfx.prune(news["stories"])
try:  # ಹ್ಯಾಶ್‌ಟ್ಯಾಗ್ ಮತ್ತು ಇಂಗ್ಲಿಷ್ ಸಾರಾಂಶ; ಸಂಪಾದಕರ ಪಠ್ಯ ಬದಲಾಗುವುದಿಲ್ಲ
    import tags
    print("ಟ್ಯಾಗ್:", tags.fill(new))
except Exception as e:
    print("  ! ಟ್ಯಾಗ್ ಹಂತ ಬಿಡಲಾಗಿದೆ", type(e).__name__)
from datetime import datetime
news["updated"] = datetime.now(u.IST).isoformat(timespec="seconds")
u.save_json(u.NEWS_FILE, news)
u.save_json(u.SEEN_FILE, state)
print("ಒಟ್ಟು ಸುದ್ದಿ:", len(news["stories"]))
