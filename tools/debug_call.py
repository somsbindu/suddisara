"""ಒಂದು ಸಣ್ಣ ಪರೀಕ್ಷಾ ಕರೆ: ವಿಫಲವಾದ ಸುದ್ದಿಗೆ ಮಾದರಿ ಏನು ಉತ್ತರ ಕೊಡುತ್ತಿದೆ ಎಂದು ನೋಡಲು (ಕೀ ಮುದ್ರಿಸುವುದಿಲ್ಲ)."""
import json, os, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import update_news as u

WORD = (os.environ.get("DEBUG_WORD") or "squash").lower()
import time; T0 = time.time()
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
st = u.write_story([c], {"sec": "desha", "hot": False})
print("ಫಲಿತಾಂಶ:", "ಸಿಕ್ಕಿತು" if st else "ಇಲ್ಲ")
if st:
    print("ತಲೆಬರಹ:", st["t"], "| ಪ್ಯಾರಾ:", len(st["body"]), "| ಪದಗಳು:", u.kannada_words(st["body"]), "| wiki:", st.get("wiki"))
print("ಟೋಕನ್:", u.usage_total)
if st:
    print("ಸಾರ:", st.get("sub"))
    for x in st.get("pts", []): print("  •", x)
    for x in st.get("qa", []): print("  ಪ್ರ:", x["q"], "| ಉ:", x["a"])
if st and os.environ.get("SHOW_BODY"):
    for i, para in enumerate(st["body"], 1): print(f"P{i}:", para)
print("MODEL:", u.MODEL, "| TIME:", int(time.time() - T0), "s")
pin, pout = u.PRICES.get(u.MODEL, (0, 0))
print("COST:", round((u.usage_total["in"] * pin + u.usage_total["out"] * pout) / 1e6, 5))
