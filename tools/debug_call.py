"""ಒಂದು ಸಣ್ಣ ಪರೀಕ್ಷಾ ಕರೆ: ವಿಫಲವಾದ ಸುದ್ದಿಗೆ ಮಾದರಿ ಏನು ಉತ್ತರ ಕೊಡುತ್ತಿದೆ ಎಂದು ನೋಡಲು (ಕೀ ಮುದ್ರಿಸುವುದಿಲ್ಲ)."""
import json, os, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import update_news as u

WORD = os.environ.get("DEBUG_WORD", "squash").lower()
cands = u.fetch_candidates(u.load_json(u.FEEDS_FILE, {"feeds": []}), {})
c = next((x for x in cands if WORD in x["title"].lower()), None)
print("ಒಟ್ಟು ತಲೆಬರಹ:", len(cands))
if not c:
    c = next((x for x in cands if x["source"] == "The Hindu"), cands[0] if cands else None)
if not c:
    print("ಸಿಗಲಿಲ್ಲ"); sys.exit()
print("ಸುದ್ದಿ:", c["title"], "|", c["source"])
text = u.article_text(c["link"])
print("ಲೇಖನ ಉದ್ದ:", len(text))
user = (f"Length target: 300 to 400 Kannada words.\nSuggested section: auto. Suggested hot: False.\n"
        f"Today (IST): {datetime.now(u.IST):%d %B %Y}.\n\n### Source 1: {c['source']}\nHeadline: {c['title']}\n"
        f"Published: {c['time']}\nFeed summary: {c['summary'] or '-'}\nArticle text:\n{text or '(none)'}")
res = u.ask_claude(u.WRITE_SYSTEM, user, u.WRITE_SCHEMA, max_tokens=8000)
print("ಫಲಿತಾಂಶ:", "ಸಿಕ್ಕಿತು" if res else "ಇಲ್ಲ", "| ಪದಗಳು:", u.kannada_words(res["body"]) if res else 0, "| ಕ್ಷೇತ್ರಗಳು:", sorted(res) if res else None)
if res: print("ತಲೆಬರಹ:", res["t"], "| wiki:", res.get("wiki"))
print("ಟೋಕನ್:", u.usage_total)
