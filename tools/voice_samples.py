"""ಒಂದೇ ಪ್ಯಾಕೇಜ್ ತುಣುಕನ್ನು ಹಲವು ಕನ್ನಡ ಧ್ವನಿಗಳಲ್ಲಿ ಓದಿಸಿ ಹೋಲಿಕೆ (ಸೈಟ್ ಬದಲಾಗುವುದಿಲ್ಲ)."""
import json, os, sys
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tts
key = os.environ.get("XI_KEY", "").strip()
pk = json.load(open("docs/samagra.json", encoding="utf-8"))["packages"]
p = next(x for x in pk if x["id"] == os.environ.get("PKG_ID", "s20261227-2107-ae5cb1"))
text = tts.pkg_text(p)
n = int(os.environ.get("MAXC", "420"))
text = text[:n].rsplit(".", 1)[0] + "."
print("CHARS", len(text))
out = Path("preview/voices"); out.mkdir(parents=True, exist_ok=True)
for pair in os.environ["VOICES"].split(","):
    name, vid = pair.split(":")
    r = requests.post(f"{tts.API}/{vid}?output_format=mp3_44100_64", headers={"xi-api-key": key}, timeout=180,
                      json={"text": text, "model_id": tts.MODEL, "language_code": "kn"})
    ok = r.ok and r.headers.get("content-type", "").startswith("audio")
    print("VOICE", name, vid, r.status_code, len(r.content) if ok else r.text[:200])
    if ok:
        (out / f"{name}.mp3").write_bytes(r.content)
