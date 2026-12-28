"""ರೈಲು ರಡಾರ್: ಸಂಪಾದಕರ ರೈಲು ಮೇಲ್ ಅನ್ನು docs/railu.json ಗೆ ಸೇರಿಸುತ್ತದೆ (ಹೊಸದು ಮೇಲೆ).
ಬಳಕೆ: python3 -I tools/railu_add.py <mail.md> <morning|evening|alert|first> <YYYY-MM-DDTHH:MM> ["ತಲೆಬರಹ"]
ಮೇಲ್ ರೂಪ: ಮೊದಲ '## ' ಮೊದಲಿನ ಸಾಲುಗಳು ಮೇಲ್ಭಾಗ (ಹೆಸರು/ದಿನಾಂಕ ಸಾಲು ಬಿಟ್ಟು ಉಳಿದವು ಸಾರಾಂಶ),
'## ' ವಿಭಾಗ, '- ವಿಳಂಬ | ಸಂಖ್ಯೆ | ಹೆಸರು | ವಿವರ | ಗಮ್ಯ | live: https://..' ವಿಳಂಬದ ಸಾಲು,
'|' ಸಾಲುಗಳು ಕೋಷ್ಟಕ, ಉಳಿದವು ಪ್ಯಾರಾ (ಒಳಗಿನ https ಕೊಂಡಿಗಳು ಪುಟದಲ್ಲಿ ಕೊಂಡಿಯಾಗುತ್ತವೆ).
ಅದೇ ಸಮಯ ಮತ್ತು ಬಗೆಯ ಹಳೆಯ ನಮೂದು ಇದ್ದರೆ ಬದಲಾಗುತ್ತದೆ."""
import json, re, sys
src, kind, at = sys.argv[1], sys.argv[2], sys.argv[3]
title = sys.argv[4] if len(sys.argv) > 4 else ""
assert kind in ("morning", "evening", "alert", "first"), kind
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", at), at
URL = re.compile(r"^https://[^\s\"'<>]+$")
LIVE = "https://etrain.in/live-train-status/"
lines = [l.strip() for l in open(src, encoding="utf-8").read().splitlines()]
lines = [l for l in lines if l and not l.startswith("Source:") and not l.startswith("(mail cited")]
first_h = next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines))
head = [l for l in lines[:first_h] if "ರೈಲು ರಡಾರ್" not in l and not re.search(r"\d{4} \|", l) and not l.startswith("ಕರ್ನಾಟಕದ ರೈಲಿನ")]
blocks, row_links = [], False
for l in lines[first_h:]:
    if l.startswith("## "):
        blocks.append({"h": l[3:].strip()})
    elif l.startswith("(Each row also had live link"):
        row_links = LIVE in l
    elif l.startswith("|"):
        cells = [c.strip() for c in l.strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue
        if not blocks or "tbl" not in blocks[-1]:
            blocks.append({"tbl": [cells]})
        else:
            blocks[-1]["tbl"].append(cells)
    elif l.startswith("- "):
        p = [x.strip() for x in l[2:].split(" | ")]
        u = ""
        if p and p[-1].startswith("live:"):
            u = p.pop()[5:].strip()
        if not URL.match(u):
            u = ""
        if len(p) >= 4:
            d = {"d": p[0], "no": p[1], "n": p[2], "x": " ".join(p[3:-1]) if len(p) > 4 else p[3], "dest": p[-1] if len(p) > 4 else "", "u": u}
        else:
            t = " ".join(p)
            m = re.match(r"(.*?)\s*\|?\s*live:\s*(https://\S+)$", t)
            if m:
                t, u = m.group(1).rstrip(" |"), m.group(2)
            d = {"d": "", "no": "", "n": "", "x": t, "dest": "", "u": u if URL.match(u or "") else ""}
        if not blocks or "dl" not in blocks[-1]:
            blocks.append({"dl": []})
        blocks[-1]["dl"].append(d)
    else:
        blocks.append({"p": l})
if row_links:
    for b in blocks:
        if "tbl" in b:
            b["rowu"] = [""] + [LIVE + m.group(0) if (m := re.match(r"\d{5}\b", r[0])) else "" for r in b["tbl"][1:]]
pid = f"{at[:10].replace('-', '')}-{at[11:].replace(':', '')}-{kind}"
p = "docs/railu.json"
try:
    d = json.load(open(p, encoding="utf-8"))
except FileNotFoundError:
    d = {"updated": None, "posts": []}
d["posts"] = [x for x in d["posts"] if x["id"] != pid]
d["posts"].append({"id": pid, "at": at + ":00+05:30", "kind": kind, "t": title or (head[0] if head else "ರೈಲು ರಡಾರ್"), "sum": head if title else head[1:], "blocks": blocks})
d["posts"].sort(key=lambda x: x["at"], reverse=True)
d["updated"] = at + ":00+05:30"
open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print(f"ರೈಲು ರಡಾರ್ {pid}: {len(blocks)} ಭಾಗ, ವಿಳಂಬ {sum(len(b.get('dl', [])) for b in blocks)}, ಕೋಷ್ಟಕ ಸಾಲು {sum(len(b.get('tbl', []))-1 for b in blocks if 'tbl' in b)}")
