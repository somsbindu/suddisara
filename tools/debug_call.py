"""ಒಂದು ಸಣ್ಣ ಪರೀಕ್ಷಾ ಕರೆ: ಮಾದರಿ ಏನು ಉತ್ತರ ಕೊಡುತ್ತಿದೆ ಎಂದು ನೋಡಲು (ಕೀ ಮುದ್ರಿಸುವುದಿಲ್ಲ)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import update_news as u

user = ("Source report (The Hindu): Indian men's squash team won a historic bronze medal at the "
        "World Squash Team Championships in Hong Kong on Thursday, beating Egypt in the quarterfinal.\n"
        "Write a short Kannada news report.\nToday (IST): 17 December 2026.")
msg = user + "\n\nReply with ONE JSON object only, no other text, matching this JSON schema:\n" + json.dumps(u.WRITE_SCHEMA, ensure_ascii=False)
key = os.environ["SUDDI_API_KEY"].strip()
for label, rf in (("json_schema", True), ("plain", False)):
    body = {"model": u.MODEL, "max_tokens": 4000,
            "messages": [{"role": "system", "content": u.WRITE_SYSTEM}, {"role": "user", "content": msg}]}
    if rf:
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "result", "schema": u.WRITE_SCHEMA}}
    r = requests.post(f"{u.BASE_URL}/chat/completions", headers={"Authorization": f"Bearer {key}"}, json=body, timeout=300)
    print("==", label, r.status_code)
    if r.status_code != 200:
        print(r.text[:500]); continue
    d = r.json(); c = (d.get("choices") or [{}])[0]; m = c.get("message") or {}
    print("finish:", c.get("finish_reason"), "| keys:", list(m.keys()), "| usage:", d.get("usage"))
    print("content:", repr((m.get("content") or "")[:600]))
    for k in ("reasoning_content", "reasoning"):
        if m.get(k): print(k, "len", len(m[k]), "tail:", repr(m[k][-300:]))
