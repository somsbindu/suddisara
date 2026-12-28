"""ರೈಲು ರಡಾರ್: ಸಂಪಾದಕರ ರೈಲು ಮೇಲ್ ಅನ್ನು docs/railu.json ಗೆ ಸೇರಿಸುತ್ತದೆ (ಹೊಸದು ಮೇಲೆ).
ಬಳಕೆ: python3 -I tools/railu_add.py <mail.txt> <morning|evening|alert> <YYYY-MM-DDTHH:MM>
ಕಡತದ ಮೊದಲ ಸಾಲು ತಲೆಬರಹ; ನಂತರ ಪ್ಯಾರಾಗಳು; '- ' ಸಾಲುಗಳು ಪಟ್ಟಿ; '## ' ಸಾಲು ಉಪಶೀರ್ಷಿಕೆ.
'Source:' ಸಾಲು ಬಿಡಲಾಗುತ್ತದೆ. ಅದೇ ಸಮಯ ಮತ್ತು ಬಗೆಯ ಹಳೆಯ ನಮೂದು ಇದ್ದರೆ ಬದಲಾಗುತ್ತದೆ."""
import json, re, sys
src, kind, at = sys.argv[1], sys.argv[2], sys.argv[3]
assert kind in ("morning", "evening", "alert"), kind
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", at), at
lines = [l.rstrip() for l in open(src, encoding="utf-8").read().splitlines()]
lines = [l.strip() for l in lines if l.strip() and not l.strip().startswith("Source:")]
title, blocks = lines[0], []
for l in lines[1:]:
    if l.startswith("- "):
        if not blocks or "li" not in blocks[-1]:
            blocks.append({"li": []})
        blocks[-1]["li"].append(l[2:].strip())
    elif l.startswith("## "):
        blocks.append({"h": l[3:].strip()})
    else:
        blocks.append({"p": l})
pid = f"{at[:10].replace('-', '')}-{at[11:].replace(':', '')}-{kind}"
p = "docs/railu.json"
try:
    d = json.load(open(p, encoding="utf-8"))
except FileNotFoundError:
    d = {"updated": None, "posts": []}
d["posts"] = [x for x in d["posts"] if x["id"] != pid]
d["posts"].append({"id": pid, "at": at + ":00+05:30", "kind": kind, "t": title, "blocks": blocks})
d["posts"].sort(key=lambda x: x["at"], reverse=True)
d["updated"] = at + ":00+05:30"
open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print(f"ರೈಲು ರಡಾರ್ {pid}: {title} ({len(blocks)} ಭಾಗ)")
