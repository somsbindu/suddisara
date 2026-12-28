"""ಸಂಸ್ಕೃತಿ ಸುತ್ತಾಟ: ಸಂಪಾದಕರ ದಿನದ ಕಾರ್ಯಕ್ರಮ ಪಟ್ಟಿಯನ್ನು docs/sanskriti.json ಗೆ ಸೇರಿಸುತ್ತದೆ.
ಬಳಕೆ: python3 -I tools/sanskriti_add.py <mail.md> <YYYY-MM-DD>
ಮೇಲ್ ಪಠ್ಯದ ರೂಪ: 'ಇಂದಿನ ಆಯ್ಕೆ: ...' ಸಾಲು (ಹಿಂದಿನ ಸಾಲು ದಿನಾಂಕ), ಗುಂಪು ತಲೆಬರಹಗಳು,
ಪ್ರತಿ ಕಾರ್ಯಕ್ರಮ '- ದಿನ | ಊರು · ಬಗೆ | ಹೆಸರು | ಸಮಯ | ಸ್ಥಳ | ಶುಲ್ಕ | ಒಂದು ಸಾಲು | https://...' ,
ಕೊನೆಯ ಪ್ಯಾರಾ ಸೂಚನೆ. ಅದೇ ದಿನದ ಹಳೆಯ ಆವೃತ್ತಿ ಇದ್ದರೆ ಬದಲಾಗುತ್ತದೆ; ಹಿಂದಿನ ದಿನಗಳು ಉಳಿಯುತ್ತವೆ."""
import json, re, sys, datetime
src, date = sys.argv[1], sys.argv[2]
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", date)
lines = [l.strip() for l in open(src, encoding="utf-8").read().splitlines()]
lines = [l for l in lines if l and not l.startswith("Source:")]
pi = next(i for i, l in enumerate(lines) if l.startswith("ಇಂದಿನ ಆಯ್ಕೆ:"))
head, pick = lines[pi - 1], lines[pi].split(":", 1)[1].strip()
groups, note, rest = [], "", lines[pi + 1:]
for i, l in enumerate(rest):
    if l.startswith("- "):
        p = [x.strip() for x in l[2:].split(" | ")]
        if len(p) != 8:
            sys.exit(f"ಸಾಲು ಸರಿಯಿಲ್ಲ ({len(p)} ಭಾಗ): {l[:80]}")
        url = p[7] if re.match(r"^https://[^\s\"'<>]+$", p[7]) else ""
        city, _, typ = p[1].partition(" · ")
        if not groups:
            groups.append({"h": "ಕಾರ್ಯಕ್ರಮಗಳು", "items": []})
        groups[-1]["items"].append({"when": p[0], "city": city.strip(), "type": typ.strip(), "t": p[2],
                                    "time": p[3], "venue": p[4], "fee": p[5], "line": p[6], "url": url})
    elif any(x.startswith("- ") for x in rest[i + 1:]):
        groups.append({"h": l, "items": []})
    else:
        note = (note + " " + l).strip()
n = sum(len(g["items"]) for g in groups)
assert n, "ಕಾರ್ಯಕ್ರಮ ಸಿಕ್ಕಿಲ್ಲ"
p = "docs/sanskriti.json"
try:
    d = json.load(open(p, encoding="utf-8"))
except FileNotFoundError:
    d = {"updated": None, "editions": []}
d["editions"] = [e for e in d["editions"] if e["date"] != date]
d["editions"].append({"date": date, "head": head, "pick": pick, "groups": groups, "note": note})
d["editions"].sort(key=lambda e: e["date"], reverse=True)
d["updated"] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).isoformat(timespec="seconds")
open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print(f"ಸಂಸ್ಕೃತಿ ಸುತ್ತಾಟ {date}: {len(groups)} ಗುಂಪು, {n} ಕಾರ್ಯಕ್ರಮ")
