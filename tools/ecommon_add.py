"""ಇ-ಕಾಮನ್: ಸಂಪಾದಕರ ದರ ಹೋಲಿಕೆ ಮೇಲ್ (mail-inbox ನ .md) ಅನ್ನು docs/ecommon.json ಗೆ ಸೇರಿಸುತ್ತದೆ.
ಹೊಸ ದಿನದ ಆವೃತ್ತಿ ಮೇಲೆ, ಹಳೆಯವು ಸಂಗ್ರಹದಲ್ಲಿ. ಅಂಕಿಗಳು ಮೇಲ್‌ನಲ್ಲಿದ್ದಂತೆಯೇ.
ಬಳಕೆ: python3 -I tools/ecommon_add.py FILE.md YYYY-MM-DD
"""
import json, re, sys, os
from datetime import datetime, timezone, timedelta
STORES = ["Amazon", "Flipkart", "Croma", "Reliance Digital", "Vijay Sales"]
path, date = sys.argv[1], sys.argv[2]
lines = [l.rstrip() for l in open(path, encoding="utf-8")]
i = lines.index(next(l for l in lines if l.startswith("ಇ-ಕಾಮನ್")))
title = lines[i]
dl = lines[i + 1]
label, checked = [x.strip() for x in dl.split("·", 1)]
checked = checked.replace("ದರ ಪರಿಶೀಲಿಸಿದ ಸಮಯ:", "").strip()
caution = lines[i + 2].strip()
top, cats, notes = [], [], []
cur = None
def price(tok):
    tok = tok.strip()
    if tok in ("–", "-", ""): return None
    m = re.match(r"^(₹[\d,]+)(?:\s*\(MRP ([\d,]+)\))?$", tok)
    if not m: raise SystemExit("ದರ ಓದಲಾಗಲಿಲ್ಲ: " + tok)
    return [m.group(1), ("₹" + m.group(2)) if m.group(2) else ""]
for l in lines[i + 3:]:
    s = l.strip()
    if not s or s.startswith("Rows (") or s.startswith("(The mail"): continue
    m = re.match(r"^([1-9])\. (.+)$", s)
    if m and not cats: top.append(m.group(2)); continue
    if s.startswith("ಅತ್ಯುತ್ತಮ"): continue
    if s.startswith("## "):
        cur = {"h": s[3:].strip(), "rows": [], "note": ""}; cats.append(cur); continue
    if s.startswith("- ") and cur is not None:
        name, rest = s[2:].split(": ", 1)
        if "→" not in rest:
            cur["note"] = (name + ": " + rest); continue
        ps, low = [x.strip() for x in rest.split("→", 1)]
        parts = ps.split(" / ")
        if len(parts) != 5: raise SystemExit("5 ದರ ಇಲ್ಲ: " + s)
        m2 = re.match(r"^(.*?) (₹[\d,]+), (.+)$", low)
        if not m2: raise SystemExit("ಅತಿ ಕಡಿಮೆ ಓದಲಾಗಲಿಲ್ಲ: " + low)
        stores = [x.strip() for x in m2.group(1).split(",")]
        assert all(x in STORES for x in stores), stores
        cur["rows"].append({"n": name.strip(), "p": [price(x) for x in parts],
                            "low": {"s": stores, "v": m2.group(2)}, "save": m2.group(3).strip()})
        continue
    if s.startswith("ಟಿಪ್ಪಣಿ") or s.startswith("ಉಳಿತಾಯ ="):
        notes.append(s); continue
assert len(top) == 5 and cats, (len(top), len(cats))
ed = {"date": date, "title": title, "label": label, "checked": checked, "caution": caution,
      "stores": STORES, "top": top, "cats": cats, "notes": notes}
out = "docs/ecommon.json"
d = json.load(open(out)) if os.path.exists(out) else {"updated": None, "editions": []}
d["editions"] = [e for e in d["editions"] if e["date"] != date]
d["editions"].insert(0, ed)
d["editions"].sort(key=lambda e: e["date"], reverse=True)
d["updated"] = datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(timespec="seconds")
json.dump(d, open(out, "w"), ensure_ascii=False, indent=1)
print("ಇ-ಕಾಮನ್:", date, "ವಿಭಾಗ", len(cats), "ಸಾಲು", sum(len(c["rows"]) for c in cats))
