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
msg = user + "\n\nReply with ONE JSON object only, no other text, matching this JSON schema:\n" + json.dumps(u.WRITE_SCHEMA, ensure_ascii=False)
key = os.environ["SUDDI_API_KEY"].strip()
body = {"model": u.MODEL, "max_tokens": 8000,
        "messages": [{"role": "system", "content": u.WRITE_SYSTEM}, {"role": "user", "content": msg}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "result", "schema": u.WRITE_SCHEMA}}}
r = requests.post(f"{u.BASE_URL}/chat/completions", headers={"Authorization": f"Bearer {key}"}, json=body, timeout=300)
print("status", r.status_code)
d = r.json(); ch = (d.get("choices") or [{}])[0]; m = ch.get("message") or {}
print("finish:", ch.get("finish_reason"), "| usage:", d.get("usage"))
print("refusal:", repr(m.get("refusal")))
print("content:", repr((m.get("content") or "")[:400]))
print("article head:", repr(text[:300]))
