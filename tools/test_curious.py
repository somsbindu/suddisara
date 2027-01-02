"""OpenChase ಕೀ ಪರೀಕ್ಷೆ: ಉಳಿಕೆ ಕ್ರೆಡಿಟ್ ಮತ್ತು ಒಂದು ವೈರಲ್ ಹುಡುಕಾಟ. ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import json, os, sys
sys.path.insert(0, ".")
import curious as c
if not c.key():
    print("CURIOUSNEWS ರಹಸ್ಯ ಇಲ್ಲ"); sys.exit(1)
print("balance:", json.dumps(c.balance()))
d = c.search(c.VIRAL_Q, signal=c.VIRAL_SIGNAL)
if not d:
    print("search failed"); sys.exit(1)
print("keys:", list(d.keys()))
print("credits:", d.get("credits"))
print("stories:", json.dumps(d.get("stories", [])[:10], ensure_ascii=False))
for r in d.get("results", [])[:30]:
    print(r.get("platform"), r.get("story"), r.get("source"), (r.get("signals") or {}), "|", (r.get("title") or "")[:90])
pubs = [r["id"] for r in d.get("results", []) if r.get("platform") == "publications"]
fx = c.fetch(pubs)
print("fetch n:", len(fx), "keys:", list(fx[0].keys()) if fx else None)
for x in fx[:20]:
    print(" ", x.get("url"), "->", c.trusted_name(x.get("url", "")))
print("candidates:", json.dumps(c.viral_candidates(), ensure_ascii=False, indent=1)[:3000])
print("balance after:", json.dumps(c.balance()))
