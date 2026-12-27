"""ಎಲೆವೆನ್ ಲ್ಯಾಬ್ಸ್ ಕೀ ಪರೀಕ್ಷೆ: ಖಾತೆ ಕ್ರೆಡಿಟ್, ಧ್ವನಿಗಳು, ಒಂದು ಸುದ್ದಿಯ ಕನ್ನಡ ಓದು. ಕೀ ಮುದ್ರಿಸುವುದಿಲ್ಲ."""
import json, os, sys
from pathlib import Path
import requests
key = os.environ.get("XI_KEY", "").strip()
if not key:
    print("KEY ಸಿಗಲಿಲ್ಲ"); sys.exit(0)
B = "https://api.elevenlabs.io/v1"
H = {"xi-api-key": key}
r = requests.get(f"{B}/user/subscription", headers=H, timeout=30)
print("SUB", r.status_code)
if r.ok:
    j = r.json()
    for k in ("tier", "character_count", "character_limit", "next_character_count_reset_unix", "status", "can_extend_character_limit"):
        print("SUB", k, j.get(k))
else:
    print("SUB body", r.text[:300])
r = requests.get(f"{B}/voices", headers=H, timeout=30)
print("VOICES", r.status_code)
voices = r.json().get("voices", []) if r.ok else []
for v in voices[:40]:
    print("VOICE", v.get("voice_id"), v.get("name"), v.get("category"), (v.get("labels") or {}).get("gender"), (v.get("labels") or {}).get("accent"))
vid = os.environ.get("VOICE") or next((v["voice_id"] for v in voices if v.get("category") == "premade"), None) or (voices[0]["voice_id"] if voices else "JBFqnCBsd6RMkjVDRZzb")
s = json.load(open("docs/news.json", encoding="utf-8"))["stories"]
st = next(x for x in s if x.get("body"))
paras = st["body"] if isinstance(st["body"], list) else [st["body"]]
text = st["t"] + ".\n\n" + "\n\n".join(paras)
text = text[:int(os.environ.get("MAXC") or 1400)]
print("STORY", st["id"], st["t"])
print("CHARS", len(text))
out = Path("preview"); out.mkdir(exist_ok=True)
for model in os.environ.get("MODELS", "eleven_v3").split(","):
    body = {"text": text, "model_id": model, "language_code": "kn"}
    r = requests.post(f"{B}/text-to-speech/{vid}?output_format=mp3_44100_128", headers=H, json=body, timeout=180)
    print("TTS", model, vid, r.status_code, r.headers.get("character-cost") or r.headers.get("x-character-count"), len(r.content))
    if r.ok and r.headers.get("content-type", "").startswith("audio"):
        (out / f"tts-{model}-{vid}.mp3").write_bytes(r.content)
    else:
        print("TTS body", r.text[:400])
r = requests.get(f"{B}/user/subscription", headers=H, timeout=30)
if r.ok:
    print("SUB after", r.json().get("character_count"), "/", r.json().get("character_limit"))
