"""ಚಿತ್ರ ಜಗಲಿ: ಸಂಪಾದಕರ ಸಿನಿಮಾ ಸಂಚಿಕೆ ಮೇಲ್ ಅನ್ನು docs/chitra.json ಗೆ ಸೇರಿಸುತ್ತದೆ (ಹೊಸದು ಮೇಲೆ).
ಬಳಕೆ: python3 -I tools/chitra_add.py <mail.md> <YYYY-MM-DDTHH:MM> "<ತಲೆಬರಹ>"
ಮೇಲ್ ರೂಪ: 'ಈ ವಾರದ ಹೈಲೈಟ್:' ಸಾಲು, ದಿನಾಂಕ ವ್ಯಾಪ್ತಿಯ ಸಾಲು ('|' ಇರುವ), 'NN • ಭಾಷೆ' ಗುಂಪು ತಲೆಬರಹ,
'| ದಿನ | ಚಿತ್ರ | ಒಂದು ಸಾಲು | https://.. |' ಸಾಲುಗಳು ('(same X link)' ಆದರೆ ಹಿಂದಿನ ಅದೇ ತಾಣದ ಕೊಂಡಿ),
ನಂತರ 🎞️/📺 ವಿಭಾಗಗಳು (ಪ್ಯಾರಾ), 'ಗಮನಿಸಿ:' ಸೂಚನೆ. 'ಟೆಸ್ಟ್' ಪದದ ಸಾಲುಗಳು ಬಿಡಲಾಗುತ್ತದೆ."""
import json, re, sys
src, at, title = sys.argv[1], sys.argv[2], sys.argv[3]
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", at)
URL = re.compile(r"^https://[^\s\"'<>]+$")
lines = [l.strip() for l in open(src, encoding="utf-8").read().splitlines()]
lines = [l for l in lines if l and not l.startswith("Source:") and "ಟೆಸ್ಟ್" not in l]
ed = {"id": at[:10].replace("-", "") + "-" + at[11:].replace(":", ""), "at": at + ":00+05:30", "t": title,
      "range": "", "hl": "", "langs": [], "secs": [], "note": "", "next": ""}
last_by_host, cur = {}, None
for l in lines:
    if l.startswith("ಈ ವಾರದ ಹೈಲೈಟ್:"):
        ed["hl"] = l.split(":", 1)[1].strip()
    elif not ed["range"] and "|" in l and not l.startswith("|") and re.search(r"20\d\d", l):
        ed["range"] = l
    elif re.match(r"^\d\d\s*•\s*\S", l):
        cur = {"h": l.split("•", 1)[1].strip(), "rows": []}; ed["langs"].append(cur)
    elif l.startswith("|") and cur is not None and not any(x.get("h") for x in ed["secs"]):
        c = [x.strip() for x in l.strip("|").split("|")]
        if len(c) < 4:
            continue
        u = c[3]
        m = re.match(r"\(same (\w+) link\)", u)
        if m:
            u = next((v for k, v in last_by_host.items() if m.group(1).lower() in k), "")
        if URL.match(u):
            last_by_host[u.split("/")[2]] = u
        else:
            u = ""
        cur["rows"].append({"when": c[0], "t": c[1], "line": c[2], "u": u})
    elif l[:2] in ("🎞", "📺") or l.startswith("🎞️") or l.startswith("📺"):
        ed["secs"].append({"h": re.sub(r"^\W+\s*", "", l), "p": []})
    elif l.startswith("ಗಮನಿಸಿ:"):
        ed["note"] = l
    elif l.startswith("ಮುಂದಿನ ಸಂಚಿಕೆ:"):
        ed["next"] = l
    elif ed["secs"]:
        ed["secs"][-1]["p"].append(l)
n = sum(len(x["rows"]) for x in ed["langs"])
assert n, "ಚಿತ್ರ ಸಿಕ್ಕಿಲ್ಲ"
p = "docs/chitra.json"
try:
    d = json.load(open(p, encoding="utf-8"))
except FileNotFoundError:
    d = {"updated": None, "editions": []}
d["editions"] = [e for e in d["editions"] if e["id"] != ed["id"]]
d["editions"].append(ed)
d["editions"].sort(key=lambda e: e["at"], reverse=True)
d["updated"] = ed["at"]
open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print(f"ಚಿತ್ರ ಜಗಲಿ {ed['id']}: {len(ed['langs'])} ಭಾಷೆ, {n} ಚಿತ್ರ, {len(ed['secs'])} ವಿಭಾಗ")
