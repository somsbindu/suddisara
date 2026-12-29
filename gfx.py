"""ಮುಖ್ಯ ಸುದ್ದಿಗೆ ಗಾಮಾ ಎಪಿಐಯಿಂದ ಒಂದು ಕನ್ನಡ ಗ್ರಾಫಿಕ್ (1x1, ಚಿತ್ರಗಳಿಲ್ಲ, ಕೇಸರಿ-ಕಡುನೀಲಿ).
ಕೀ: GAMMA_KEY (GitHub ರಹಸ್ಯ SWARAS). ದಿನಕ್ಕೆ ಗರಿಷ್ಠ SUDDI_GFX_PER_DAY (ಮೂಲ 100), ಓಟಕ್ಕೆ SUDDI_GFX_PER_RUN (ಮೂಲ 4).
ಕಾರ್ಡ್‌ನಲ್ಲಿ ಸುದ್ದಿಯ ತಲೆಬರಹ ಮತ್ತು 3 ಮುಖ್ಯಾಂಶಗಳು ಮಾತ್ರ. ದೋಷವಾದರೆ ಸುದ್ದಿ ಹಾಗೆಯೇ ಉಳಿಯುತ್ತದೆ."""
import io, os, time, zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "g"
BASE = "https://public-api.gamma.app/v1.0"
IST = timezone(timedelta(hours=5, minutes=30))
PER_DAY = int(os.environ.get("SUDDI_GFX_PER_DAY", "100"))  # ಸಂಪಾದಕರು (ಡಿ.29 2:39): "ದಿನಕ್ಕೆ ಗಾಮಾ 300 ಕ್ರೆಡಿಟ್ ಬಳಸಿ" = ಕಾರ್ಡ್‌ಗೆ 3 ಕ್ರೆಡಿಟ್, ದಿನಕ್ಕೆ 100
FLOOR = int(os.environ.get("SUDDI_GFX_FLOOR", "300"))  # ಉಳಿಕೆ ಇದಕ್ಕಿಂತ ಕೆಳಗೆ ಬಂದರೆ ಹೊಸ ಗ್ರಾಫಿಕ್ ನಿಲ್ಲಿಸು (ಜ.11 ನವೀಕರಣದವರೆಗೆ)
LAST_LEFT = None
PER_RUN = int(os.environ.get("SUDDI_GFX_PER_RUN", "4"))
RULES = ("Use ONLY the exact Kannada text given, word for word. Do not add, translate or invent any other words: "
         "no extra headings, labels, captions, footers, taglines, emojis or icons with text. "
         "One card. Saffron (#e8590c) and dark blue (#13315c) colours on white. No pictures.")


_THEME = None


def anek_theme(key: str) -> str:
    """ಗಾಮಾ ಕಾರ್ಯಕ್ಷೇತ್ರದಲ್ಲಿ ಹೆಸರಿನಲ್ಲಿ "anek" ಇರುವ ಸ್ವಂತ ಥೀಮ್ ಇದ್ದರೆ ಅದರ ಐಡಿ (ಸಂಪಾದಕರ ನಿಯಮ: ಅನೇಕ್ ಫಾಂಟ್). ಖರ್ಚಿಲ್ಲದ ಕರೆ."""
    global _THEME
    if _THEME is None:
        _THEME = os.environ.get("GAMMA_THEME", "").strip()
        if not _THEME:
            try:
                r = requests.get(f"{BASE}/themes", headers={"X-API-KEY": key}, params={"limit": 50, "type": "custom", "query": "anek"}, timeout=30)
                d = r.json() if r.ok else {}
                items = d.get("data", d) if isinstance(d, dict) else d
                for t in items or []:
                    if "anek" in str(t.get("name", "")).lower() or "ಅನೇಕ್" in str(t.get("name", "")):
                        _THEME = t.get("id") or ""
                        break
            except Exception:
                pass
        print(f"  ~ ಗಾಮಾ ಥೀಮ್: {_THEME or 'ಮೂಲ (ಅನೇಕ್ ಥೀಮ್ ಇನ್ನೂ ಇಲ್ಲ)'}")
    return _THEME


def make(story: dict, key: str) -> bytes | None:
    pts = [p for p in (story.get("pts") or []) if p][:3]
    text = story["t"] + ("\n\n" + "\n".join(f"- {p}" for p in pts) if pts else "")
    h = {"X-API-KEY": key, "Content-Type": "application/json"}
    body = {"inputText": text, "textMode": "preserve", "format": "social", "numCards": 1, "cardSplit": "auto",
            "imageOptions": {"source": "noImages"}, "cardOptions": {"dimensions": "1x1"},
            "textOptions": {"language": "kn"}, "exportAs": "png", "additionalInstructions": RULES}
    th = anek_theme(key)
    if th:
        body["themeId"] = th
    r = requests.post(f"{BASE}/generations", headers=h, json=body, timeout=60)
    if not r.ok:
        print(f"  ! ಗ್ರಾಫಿಕ್ ಕರೆ ದೋಷ {r.status_code}")
        return None
    gid = r.json().get("generationId")
    g = {}
    for _ in range(30):
        time.sleep(8)
        g = requests.get(f"{BASE}/generations/{gid}", headers=h, timeout=30).json()
        if g.get("status") in ("completed", "failed"):
            break
    print(f"  ~ ಗ್ರಾಫಿಕ್: {g.get('status')} | ಕ್ರೆಡಿಟ್ {g.get('credits')}")
    global LAST_LEFT
    try:
        LAST_LEFT = int((g.get("credits") or {}).get("remaining"))
    except Exception:
        pass
    url = g.get("exportUrl")
    if g.get("status") != "completed" or not url:
        return None
    b = requests.get(url, timeout=60).content
    if b[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(b))
        b = z.read(sorted(z.namelist())[0])
    try:  # ಸೈಟ್ ಹಗುರವಾಗಿರಲು 1080px JPEG
        from PIL import Image
        im = Image.open(io.BytesIO(b)).convert("RGB")
        im.thumbnail((1080, 1080))
        # ಸೈಟಿನ ಬಣ್ಣ: ಮೇಲೆ ಕೇಸರಿ ಪಟ್ಟಿ, ಕೆಳಗೆ ಕಡುನೀಲಿ ಪಟ್ಟಿ (ಯಾವುದೇ ಹೊಸ ಮಾತು ಇಲ್ಲ)
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        w, h = im.size
        d.rectangle([0, 0, w, max(8, h // 60)], fill="#e8590c")
        d.rectangle([0, h - max(14, h // 40), w, h], fill="#13315c")
        o = io.BytesIO()
        im.save(o, "JPEG", quality=85, optimize=True)
        b = o.getvalue()
    except Exception as e:
        print(f"  ! ಚಿತ್ರ ಕುಗ್ಗಿಸಲು ಆಗಲಿಲ್ಲ: {e}")
    return b


def add_graphics(new_stories: list[dict], state: dict) -> int:
    """ಈ ಓಟದ ಮುಖ್ಯ ಸುದ್ದಿಗೆ ಮತ್ತು ವಿಕಿಮೀಡಿಯಾ ಚಿತ್ರ ಸಿಗದ ಸುದ್ದಿಗಳಿಗೆ ಗ್ರಾಫಿಕ್ (ಚಿತ್ರವಿಲ್ಲದಲ್ಲಿ ಅದೇ ಮುಖ್ಯ ಚಿತ್ರ)."""
    key = os.environ.get("GAMMA_KEY", "").strip()
    if not key or not new_stories:
        return 0
    today = datetime.now(IST).strftime("%Y-%m-%d")
    c = state.setdefault("gfx", {})
    if c.get("date") != today:
        c.clear(); c.update({"date": today, "n": 0})
    room = min(PER_RUN, PER_DAY - c["n"])
    if low(state):
        room = 0
    if room <= 0:
        return 0
    main = next((x for x in new_stories if x.get("hot")), new_stories[0])
    want = [main] + [x for x in new_stories if x is not main and not x.get("img")]
    want = [x for x in want if not x.get("gfx")][:room]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(lambda s: _safe_make(s, key), want))
    n = 0
    for s, b in zip(want, res):
        if not b:
            continue
        OUT.mkdir(parents=True, exist_ok=True)
        ext = "jpg" if b[:3] == b"\xff\xd8\xff" else "png"
        (OUT / f"{s['id']}.{ext}").write_bytes(b)
        s["gfx"] = f"g/{s['id']}.{ext}"
        n += 1
        print(f"  ✓ ಗ್ರಾಫಿಕ್ ಸೇರಿಸಲಾಗಿದೆ: {s['t'][:60]} ({len(b) // 1024} KB)")
    c["n"] += n
    remember(state)
    return n


def low(state: dict) -> bool:
    """ಕೊನೆಯದಾಗಿ ತಿಳಿದ ಗಾಮಾ ಉಳಿಕೆ FLOOR ಗಿಂತ ಕಡಿಮೆ ಇದ್ದರೆ True."""
    left = state.get("gfx_left")
    return isinstance(left, int) and left < FLOOR


def remember(state: dict) -> None:
    if LAST_LEFT is not None:
        state["gfx_left"] = LAST_LEFT


def _safe_make(s: dict, key: str):
    try:
        return make(s, key)
    except Exception as e:
        print(f"  ! ಗ್ರಾಫಿಕ್ ಹಂತ ಬಿಡಲಾಗಿದೆ ({type(e).__name__})")
        return None


def prune(stories: list[dict]) -> None:
    """ಸೈಟಿನಿಂದ ಹೋದ ಸುದ್ದಿಗಳ ಗ್ರಾಫಿಕ್ ಕಡತಗಳನ್ನು ತೆಗೆಯಿರಿ."""
    if not OUT.exists():
        return
    keep = {Path(s["gfx"]).name for s in stories if s.get("gfx")}
    for f in OUT.iterdir():
        if f.is_file() and f.name not in keep:
            f.unlink()
