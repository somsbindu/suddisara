"""ಸರ್ವಂ ಎಪಿಐ ಕೀ (ರಹಸ್ಯ NEWSOAPI) ಪರೀಕ್ಷೆ: ಕೀ ಕೆಲಸ ಮಾಡುತ್ತದೆಯೇ, ಒಂದೇ ಸುದ್ದಿಯನ್ನು
ಡೀಪ್‌ಸೀಕ್ V4 Pro (ಈಗಿನ ಬರಹಗಾರ) ಮತ್ತು ಸರ್ವಂ 105B ಎರಡರಲ್ಲೂ ಬರೆಸಿ ಹೋಲಿಕೆ, ಒಂದು ಚಿಕ್ಕ ಕನ್ನಡ ಧ್ವನಿ ಮಾದರಿ.
ಕೀ ಮುದ್ರಿಸುವುದಿಲ್ಲ. ಫಲಿತಾಂಶ preview/sarvam/ ಗೆ."""
import base64, json, os, sys, time
from datetime import datetime
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import update_news as u

OUT = Path(u.ROOT) / "preview" / "sarvam"; OUT.mkdir(parents=True, exist_ok=True)
SK = os.environ.get("SARVAM_KEY", "").strip()
TF = os.environ.get("TF_KEY", "").strip()
print("KEY: ಉದ್ದ", len(SK), "| ಆರಂಭ sk_?", SK.startswith("sk_"))
H = {"api-subscription-key": SK, "Authorization": f"Bearer {SK}", "Content-Type": "application/json"}

# 1) ಕೀ ಪರೀಕ್ಷೆ: ಚಿಕ್ಕ ಕರೆ
r = requests.post("https://api.sarvam.ai/v1/chat/completions", headers=H, timeout=120, json={
    "model": "sarvam-105b", "max_tokens": 60, "reasoning_effort": None,
    "messages": [{"role": "user", "content": "ಒಂದು ವಾಕ್ಯದಲ್ಲಿ: ಬೆಂಗಳೂರು ಯಾವ ರಾಜ್ಯದ ರಾಜಧಾನಿ?"}]})
print("PING:", r.status_code, r.text[:300] if r.status_code != 200 else (r.json()["choices"][0]["message"].get("content") or "")[:200])
if r.status_code == 200: print("PING_USAGE:", r.json().get("usage"))
for k in ("x-ratelimit-limit-requests", "x-ratelimit-remaining-requests", "x-credits-remaining", "x-remaining-credits"):
    if r.headers.get(k): print("HDR", k, r.headers.get(k))

# 2) ಒಂದೇ ಸುದ್ದಿ, ಎರಡು ಬರಹಗಾರರು
cands = u.fetch_candidates(u.load_json(u.FEEDS_FILE, {"feeds": []}), {})
c = (next((x for x in cands if x["source"] == "The Hindu" and "/karnataka/" in x["link"]), None)
     or next((x for x in cands if x["source"] == "The Hindu" and "tamil" not in x["link"] and "cuba" not in x["title"].lower()), cands[0]))
print("STORY:", c["title"], "|", c["source"], "|", c["link"])
_orig = u.requests.post
def post(url, **kw):
    if "sarvam.ai" in url:
        kw["headers"] = {**(kw.get("headers") or {}), "api-subscription-key": SK}
        if "/chat/completions" in url and isinstance(kw.get("json"), dict):
            kw["json"] = {**kw["json"], "reasoning_effort": None}  # ಯೋಚನೆ ಆಫ್: ಟೋಕನ್ ಉಳಿತಾಯ
    resp = _orig(url, **kw)
    if "sarvam.ai" in url and "/chat/" in url:
        try:
            ch = resp.json()["choices"][0]
            print("  SARVAM_RAW finish", ch.get("finish_reason"), "| content", len(ch["message"].get("content") or ""),
                  "| reasoning", len(ch["message"].get("reasoning_content") or ""), "|", (ch["message"].get("content") or "")[:160].replace("\n", " "))
        except Exception as e:
            print("  SARVAM_RAW", resp.status_code, resp.text[:200])
    return resp
u.requests.post = post
res = {"story": {"title": c["title"], "source": c["source"], "link": c["link"]}}
for name, base, model, key, reas in [("deepseek", "https://api.tensorfactory.ai/v1", "deepseek/deepseek-v4-pro", TF, ""),
                                     ("sarvam", "https://api.sarvam.ai/v1", "sarvam-105b", SK, "")]:
    u.BASE_URL, u.MODEL, u.REASONING = base, model, reas
    os.environ["SUDDI_API_KEY"] = key
    u.usage_total = {"in": 0, "out": 0, "cache_read": 0}
    t0 = time.time()
    st = u.write_story([c], {"sec": "desha", "hot": False})
    res[name] = {"ok": bool(st), "secs": int(time.time() - t0), "usage": dict(u.usage_total), "story": st}
    print(name.upper(), "ok" if st else "FAILED", res[name]["secs"], "s", u.usage_total,
          "| words", u.kannada_words(st["body"]) if st else "-")
    if st:
        print("  T:", st["t"]); [print("  P:", p) for p in st["body"]]
(OUT / "compare.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

# 3) ಧ್ವನಿ: 30 ಸೆಕೆಂಡ್ ಒಳಗೆ
src = (res.get("sarvam") or {}).get("story") or (res.get("deepseek") or {}).get("story") or {}
text = (src.get("body") or ["ಸುದ್ದಿಸಾರಕ್ಕೆ ಸ್ವಾಗತ. ಇದು ಸರ್ವಂ ಧ್ವನಿಯ ಪರೀಕ್ಷೆ."])[0][:330]
for model, spk in [("bulbul:v4-flash", "suchitra_kn_narration"), ("bulbul:v4-flash", "prajwal_kn_narration")]:
    r = requests.post("https://api.sarvam.ai/text-to-speech", headers={"api-subscription-key": SK, "Content-Type": "application/json"},
                      timeout=120, json={"text": text, "language_code": "kn-IN", "model": model, "speaker": spk,
                                         "output_audio_codec": "mp3", "speech_sample_rate": 24000})
    print("TTS", spk, r.status_code, len(text), "chars", "" if r.status_code == 200 else r.text[:300])
    if r.status_code == 200:
        b = base64.b64decode("".join(r.json()["audios"]))
        (OUT / f"sarvam-{spk}.mp3").write_bytes(b); print("  bytes", len(b))
