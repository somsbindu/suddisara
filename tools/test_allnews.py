"""AllNewsAPI ಪರೀಕ್ಷೆ: ಗಂಟೆಯ ಓಟಕ್ಕೆ ಸಿಗುವ ಅಭ್ಯರ್ಥಿಗಳು. ಓದುವುದು ಮಾತ್ರ; ಸೈಟ್ ಬದಲಾಗುವುದಿಲ್ಲ. ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import json, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, ".")
import allnews, update_news as u
if not allnews.key():
    print("ALLNEWSAPI ರಹಸ್ಯ ಇಲ್ಲ"); sys.exit(1)
us = lambda: {k: v for k, v in (allnews._get("/usage") or {}).items() if k.startswith("requests")}
print("usage:", json.dumps(us()))
c = allnews.candidates({}, set(), datetime.now(timezone.utc) - timedelta(hours=u.MAX_AGE_HOURS), u.link_key, u.clean)
for x in c:
    print("-", x["time"][:16], x["source"], "|", x["title"][:100], "| text", len(x["text"]))
print("usage after:", json.dumps(us()))
fp = allnews.firstpost_explainers(u.link_key, u.clean)
for x in fp:
    print("FP", x["time"][:10], "|", x["title"][:100], "| text", len(x["text"]), "|", x["link"][:80])
