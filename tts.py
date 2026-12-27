"""ಸುದ್ದಿ ಸಮಗ್ರ ಪ್ಯಾಕೇಜ್‌ಗೆ ಎಲೆವೆನ್ ಲ್ಯಾಬ್ಸ್ ಕನ್ನಡ ಧ್ವನಿ (ಸಂಪಾದಕರ ಆಯ್ಕೆ: ಪ್ಯಾಕೇಜ್‌ಗೆ ಮಾತ್ರ).
ಕೀ: XI_KEY (GitHub ರಹಸ್ಯ SOMU). ಧ್ವನಿ: XI_VOICE. ಒಂದು ಪ್ಯಾಕೇಜ್‌ಗೆ ಸುಮಾರು 3,000 ಅಕ್ಷರ.
ದೋಷವಾದರೆ ಪ್ಯಾಕೇಜ್ ಧ್ವನಿ ಇಲ್ಲದೆ ಉಳಿಯುತ್ತದೆ."""
import os
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "a"
API = "https://api.elevenlabs.io/v1/text-to-speech"
VOICE = os.environ.get("XI_VOICE", "").strip() or "JBFqnCBsd6RMkjVDRZzb"
MODEL = os.environ.get("XI_MODEL", "eleven_v3")
MAX_CHARS = 4800  # ಒಂದು ಕರೆಯ ಮಿತಿ 5,000


def pkg_text(p: dict) -> str:
    parts = [p["t"] + ".", p.get("sub", ""), (p.get("dl") + ". " if p.get("dl") else "") + " ".join(p.get("what", []))]
    for head, key in (("ಮುಖ್ಯಾಂಶಗಳು", "keys"), ("ಹಿನ್ನೆಲೆ", "background"), ("ಏಕೆ ಮುಖ್ಯ", "why"), ("ಮುಂದೇನು", "next")):
        if p.get(key):
            parts.append(head + ". " + " ".join(x.rstrip(".") + "." for x in p[key]))
    text = "\n\n".join(x for x in parts if x.strip())
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS].rsplit(".", 1)[0] + "."
    return text


def add_audio(pkgs: list[dict]) -> int:
    key = os.environ.get("XI_KEY", "").strip()
    if not key:
        return 0
    n = 0
    for p in pkgs:
        text = pkg_text(p)
        try:
            r = requests.post(f"{API}/{VOICE}?output_format=mp3_44100_64", timeout=240,
                              headers={"xi-api-key": key},
                              json={"text": text, "model_id": MODEL, "language_code": "kn"})
        except Exception as e:
            print(f"  ! ಧ್ವನಿ ಕರೆ ವಿಫಲ ({type(e).__name__})")
            continue
        if not r.ok or not r.headers.get("content-type", "").startswith("audio"):
            print(f"  ! ಧ್ವನಿ ದೋಷ {r.status_code}: {r.text[:160]}")
            continue
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{p['id']}.mp3").write_bytes(r.content)
        p["audio"] = f"a/{p['id']}.mp3"
        n += 1
        print(f"  ✓ ಧ್ವನಿ: {p['t'][:50]} ({len(text)} ಅಕ್ಷರ, {len(r.content) // 1024} KB)")
    return n
