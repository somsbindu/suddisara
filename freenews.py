"""FreeNewsAPI (ರಹಸ್ಯ swaranews, ಉಚಿತ: ದಿನಕ್ಕೆ 5,000 ಕರೆ, ಸೆಕೆಂಡಿಗೆ 2). ಗಂಟೆಯ ಓಟಕ್ಕೆ ಕರ್ನಾಟಕ ಸುದ್ದಿ:
ಶೀರ್ಷಿಕೆಯಲ್ಲಿ Karnataka / Bengaluru ಇರುವ ಭಾರತದ ಇಂಗ್ಲಿಷ್ ಸುದ್ದಿ. ಓಟಕ್ಕೆ 2 ಹುಡುಕಾಟ + ಗರಿಷ್ಠ 6 ವಿವರ ಕರೆ.
ಕೀ ಎಂದೂ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ. ಲೇಖನದ ಚಿತ್ರ ಬಳಸುವುದಿಲ್ಲ."""
import os, re, time
from datetime import datetime, timezone
import requests

BASE = "https://api.freenewsapi.io/v1"
BLOCKED = ("sunday guardian",)
MAX_DETAILS = 6


def key() -> str:
    return os.environ.get("FREENEWS_KEY", "").strip()


def _get(path: str, **params) -> dict | None:
    k = key()
    if not k:
        return None
    for attempt in range(3):
        try:
            r = requests.get(BASE + path, params=params, headers={"x-api-key": k}, timeout=40)
        except Exception as e:
            print(f"  - FreeNewsAPI: ಸಂಪರ್ಕ ದೋಷ ({type(e).__name__})")
            return None
        if r.status_code == 429:
            time.sleep(1.5)
            continue
        time.sleep(0.6)  # ಸೆಕೆಂಡಿಗೆ 2 ಕರೆಯ ಮಿತಿ
        if r.status_code >= 400:
            print(f"  - FreeNewsAPI {path}: HTTP {r.status_code}")
            return None
        try:
            return r.json()
        except Exception:
            return None
    return None


def _latin(t: str) -> bool:
    letters = re.findall(r"[^\W\d_]", t)
    return bool(letters) and sum(c.isascii() for c in letters) / len(letters) > 0.8


def candidates(seen: dict, keys: set, cutoff: datetime, link_key, clean) -> list[dict]:
    if not key():
        return []
    items, uu = [], set()
    for word in ("Karnataka", "Bengaluru"):
        for x in (_get("/news", in_title=word, country="in") or {}).get("data") or []:
            if x.get("uuid") in uu:
                continue
            uu.add(x.get("uuid"))
            items.append(x)
    out, details = [], 0
    for x in sorted(items, key=lambda x: x.get("published_at") or "", reverse=True):
        title, pub = clean(x.get("title") or ""), (x.get("publisher") or "").strip()
        if not title or not pub or any(b in pub.lower() for b in BLOCKED) or not _latin(title):
            continue
        try:
            t = datetime.fromisoformat((x.get("published_at") or "").replace("Z", "+00:00"))
        except Exception:
            continue
        if t < cutoff or details >= MAX_DETAILS:
            continue
        details += 1
        d = ((_get("/details", uuid=x["uuid"]) or {}).get("data")) or {}
        link = d.get("original_url") or ""
        if not link or "sundayguardianlive" in link:
            continue
        k = link_key(link)
        if k in seen or k in keys:  # ಫೀಡ್‌ನಲ್ಲಿ ಈಗಾಗಲೇ ಇರುವ ಅದೇ ಲೇಖನ
            continue
        keys.add(k)
        out.append({
            "key": k, "source": pub, "link": link, "title": title,
            "summary": clean(d.get("incipit") or "")[:400], "sec_hint": "auto", "category": "",
            "time": t.isoformat(), "text": (d.get("body") or "")[:7000],
        })
    print(f"  + FreeNewsAPI (ಕರ್ನಾಟಕ): {len(out)} ಹೊಸ ಐಟಂ")
    return out
