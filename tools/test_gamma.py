"""ಗಾಮಾ ಎಪಿಐ ಪರೀಕ್ಷೆ: ಒಂದು ಸುದ್ದಿಗೆ ಒಂದೇ ಕನ್ನಡ ಸಾಮಾಜಿಕ ಮಾಧ್ಯಮ ಕಾರ್ಡ್ (1x1, ಚಿತ್ರಗಳಿಲ್ಲ) ಮಾಡಿ PNG ಉಳಿಸುತ್ತದೆ.
ಕೀಯನ್ನು ಎಂದೂ ಮುದ್ರಿಸುವುದಿಲ್ಲ. ಗಾಮಾ ಖಾತೆಯ ಕ್ರೆಡಿಟ್‌ನಿಂದ ಸುಮಾರು 1-3 ಕ್ರೆಡಿಟ್ ಬಳಸುತ್ತದೆ."""
import json, os, re, sys, time, zipfile, io
import requests
key = os.environ.get("GAMMA_KEY", "").strip()
if not key:
    print("GAMMA: ಕೀ ಸಿಗಲಿಲ್ಲ (SWARAS)"); sys.exit(0)
print("GAMMA key prefix ok:", key.startswith("sk-gamma-"))
d = json.load(open("docs/news.json", encoding="utf-8"))
s = next((x for x in d["stories"] if x.get("sec") == "tech" and x.get("pts")), d["stories"][0])
pts = s.get("pts", [])[:3]
text = s["t"] + "\n\n" + "\n".join(f"- {p}" for p in pts) + "\n\nಸುದ್ದಿಸಾರ"
print("STORY", s["id"], s["t"])
H = {"X-API-KEY": key, "Content-Type": "application/json"}
base = "https://public-api.gamma.app/v1.0"
body = {"inputText": text, "textMode": "preserve", "format": "social", "numCards": 1,
        "cardSplit": "auto", "imageOptions": {"source": "noImages"},
        "cardOptions": {"dimensions": "1x1"}, "textOptions": {"language": "kn"}, "exportAs": "png",
        "additionalInstructions": "Keep all text exactly in Kannada as given. Saffron and dark blue colours. News graphic for a Kannada news site."}
r = requests.post(f"{base}/generations", headers=H, json=body, timeout=60)
print("POST", r.status_code, r.text[:400].replace(key, "***"))
if r.status_code == 400 and "language" in r.text:
    body["textOptions"].pop("language")
    r = requests.post(f"{base}/generations", headers=H, json=body, timeout=60)
    print("POST2", r.status_code, r.text[:400].replace(key, "***"))
if not r.ok:
    sys.exit(0)
gid = r.json().get("generationId") or r.json().get("id")
for i in range(60):
    time.sleep(10)
    g = requests.get(f"{base}/generations/{gid}", headers=H, timeout=30).json()
    if g.get("status") in ("completed", "failed"):
        break
print("STATUS", g.get("status"), "| credits", g.get("credits"), "| warnings", g.get("warnings"))
url = g.get("exportUrl")
print("GAMMA URL", g.get("gammaUrl"))
if url:
    b = requests.get(url, timeout=60).content
    os.makedirs("preview", exist_ok=True)
    if b[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(b)); n = z.namelist()[0]; b = z.read(n)
    open("preview/gamma-test.png", "wb").write(b)
    print("SAVED preview/gamma-test.png", len(b))
