"""Particle (ರಹಸ್ಯ samiteapi): ನ್ಯೂಸ್+ಗೆ ಮಾತ್ರ, ಬೇಡಿಕೆಯ ಮೇರೆಗೆ. ವಿಷಯದ ಬಗ್ಗೆ ನಾಯಕರು ಅಥವಾ ತಜ್ಞರು ಪಾಡ್‌ಕಾಸ್ಟ್‌ನಲ್ಲಿ
ಮಾತಾಡಿದ್ದಾರೆಯೇ ಎಂದು ಹುಡುಕುವ ನೆರವು. ಪಠ್ಯವನ್ನು ಹಾಗೆಯೇ ಹಾಕುವುದಿಲ್ಲ; ಬರಹಗಾರರು ಕನ್ನಡದಲ್ಲಿ ಹೊಸದಾಗಿ ಬರೆದು
ಪಾಡ್‌ಕಾಸ್ಟ್, ಸಂಚಿಕೆಯ ಹೆಸರು ಸೂಚಿಸುತ್ತಾರೆ. ಪ್ಯಾಕೇಜಿಗೆ 1 ಕರೆ (~$0.03). ಜ.3 ಅವರ "ಸೇರಿಸಿ": ಉಚಿತ $10 ಮುಗಿಯುವವರೆಗೆ ಮಾತ್ರ.
ಕೀ ಎಂದೂ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import json, os, urllib.request, urllib.parse
from pathlib import Path

B = "https://api.particle.pro"
CAP = int(os.environ.get("PARTICLE_CAP", "300"))  # ಉಚಿತ $10 ≈ 330 ಹುಡುಕಾಟ; ಅದಕ್ಕಿಂತ ಮೊದಲೇ ನಿಲ್ಲಿಸುತ್ತದೆ
USE = Path("state/particle_usage.json")


def key() -> str:
    return os.environ.get("PARTICLE_KEY", "").strip()


def _get(path: str, **q):
    u = B + path + ("?" + urllib.parse.urlencode(q) if q else "")
    r = urllib.request.Request(u, headers={"X-API-Key": key(), "Accept": "application/json", "User-Agent": "suddisara"})
    try:
        with urllib.request.urlopen(r, timeout=45) as f:
            return json.loads(f.read().decode())
    except Exception as e:
        print("  ! Particle ಕರೆ ವಿಫಲ", type(e).__name__, getattr(e, "code", ""))
        return None


def _used() -> int:
    try:
        return int(json.loads(USE.read_text()).get("calls", 0))
    except Exception:
        return 0


def _count():
    USE.parent.mkdir(exist_ok=True)
    USE.write_text(json.dumps({"calls": _used() + 1, "cap": CAP}) + "\n")


def podcast_notes(topic_en: str) -> str:
    """ಇಂಗ್ಲಿಷ್ ಸಾರ: ಪಾಡ್‌ಕಾಸ್ಟ್ ಹೆಸರು, ಸಂಚಿಕೆ, ದಿನಾಂಕ, ಮಾತಾಡಿದವರು, ಅವರು ಹೇಳಿದ್ದರ ತುಣುಕು. ಖಾಲಿಯಾದರೆ ಏನೂ ಸೇರುವುದಿಲ್ಲ."""
    if not key():
        return ""
    if _used() >= CAP:
        print(f"  ~ Particle ಮಿತಿ ({CAP} ಕರೆ) ಮುಗಿದಿದೆ; ಬಿಡಲಾಗಿದೆ")
        return ""
    d = _get("/v1/podcasts/episodes/search", semantic_search=topic_en[:200], limit=5)
    _count()
    items = (d or {}).get("data") or (d or {}).get("results") or []
    out = []
    for x in items[:5]:
        ep = x.get("episode") or {}
        pod = ep.get("podcast") or {}
        show = pod.get("title") or pod.get("name") or ""
        title = ep.get("title") or ""
        date = str(ep.get("published_at") or "")[:10]
        seg = x.get("segment") or {}
        text = seg.get("text") if isinstance(seg, dict) else str(seg)
        sp = x.get("speakers") or []
        who = ", ".join(s.get("name", "") for s in sp if isinstance(s, dict) and s.get("name"))[:120]
        if show and title and text:
            out.append(f"- Podcast: {show} | Episode: {title} | Date: {date} | Speakers: {who or 'unknown'}\n  Said: {str(text)[:600]}")
    return "\n".join(out)[:3500]
