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
import copy
key = os.environ["SUDDI_API_KEY"].strip()
H = {"Authorization": f"Bearer {key}"}
def go(label, schema, extra):
    msg = user + extra + "\n\nReply with ONE JSON object only, no other text, matching this JSON schema:\n" + json.dumps(schema, ensure_ascii=False)
    b = {"model": u.MODEL, "max_tokens": 8000,
         "messages": [{"role": "system", "content": u.WRITE_SYSTEM}, {"role": "user", "content": msg}]}
    r = requests.post(f"{u.BASE_URL}/chat/completions", headers=H, json=b, timeout=300)
    d = r.json(); ch = (d.get("choices") or [{}])[0]; c = (ch.get("message") or {}).get("content") or ""
    res = u.parse_json_text(c)
    print(label, "len", len(c), "finish", ch.get("finish_reason"), "out", (d.get("usage") or {}).get("completion_tokens"), "parse", res is not None)
    print(label, "tail", repr(c[-150:]))
s1 = copy.deepcopy(u.WRITE_SCHEMA); s1["properties"]["body"] = {"type": "string"}
go("A-string", s1, "\nPut the whole report in body as ONE string, paragraphs separated by a blank line.")
s2 = copy.deepcopy(u.WRITE_SCHEMA); s2["properties"]["paras"] = s2["properties"].pop("body"); s2["required"] = [k if k != "body" else "paras" for k in s2["required"]]
go("B-paras", s2, "\nPut the report paragraphs in paras (array of strings).")
