"""AllNewsAPI (ರಹಸ್ಯ ALLNEWSAPI, ಸಂಪಾದಕರ ಸ್ಟಾರ್ಟರ್ ಯೋಜನೆ: ದಿನಕ್ಕೆ 5,000 ಕರೆ, ಕರೆಗೆ 20 ಸುದ್ದಿ).
ಗಂಟೆಯ ಓಟಕ್ಕೆ ನಾಲ್ಕು ಹೊಸ ಪತ್ರಿಕೆಗಳ ಭಾರತ ಮತ್ತು ಕರ್ನಾಟಕದ ಸುದ್ದಿ: ಓಟಕ್ಕೆ 2 ಕರೆ (ದಿನಕ್ಕೆ ಸುಮಾರು 30).
ಕೀ ಎಂದೂ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ. ಲೇಖನದ ಚಿತ್ರ ಬಳಸುವುದಿಲ್ಲ."""
import os
from datetime import datetime, timezone
import requests

BASE = "https://api.allnewsapi.com"
PUBLISHERS = {  # ಡೊಮೇನ್: ಮೂಲದ ಸಾಲಿನ ಹೆಸರು
    "hindustantimes.com": "Hindustan Times",
    "thefederal.com": "The Federal",
    "firstpost.com": "Firstpost",
    "tribuneindia.com": "The Tribune",
}
JUNK = ("/shopping", "/lifestyle/fashion", "/astrology", "/horoscope", "/photos/", "/web-stories", "/videos/",
        "deal", "discount", " sale", "coupon", "horoscope", "quiz", "live updates", "live:")


def key() -> str:
    return os.environ.get("ALLNEWS_KEY", "").strip()


def _get(path: str, **params) -> dict | None:
    k = key()
    if not k:
        return None
    try:
        r = requests.get(BASE + path, params={"apikey": k, **params}, timeout=40)
    except Exception as e:
        print(f"  - AllNewsAPI: ಸಂಪರ್ಕ ದೋಷ ({type(e).__name__})")
        return None
    if r.status_code >= 400:
        print(f"  - AllNewsAPI {path}: HTTP {r.status_code} {r.text[:160].replace(k, '***')}")
        return None
    try:
        return r.json()
    except Exception:
        return None


def _host(url: str) -> str:
    from urllib.parse import urlparse
    h = (urlparse(url or "").hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def candidates(seen: dict, keys: set, cutoff: datetime, link_key, clean) -> list[dict]:
    if not key():
        return []
    pubs = ",".join(PUBLISHERS)
    arts = []
    for path, extra in (("/headlines", {"country": "in"}), ("/search", {"q": "Karnataka OR Bengaluru"})):
        d = _get(path, publisher=pubs, max=20, content="true", sortby="publishedAt", **extra)
        arts += (d or {}).get("articles") or []
    out = []
    for a in arts:
        link, title = a.get("url") or "", clean(a.get("title") or "")
        host = _host(link)
        name = next((n for dom, n in PUBLISHERS.items() if host == dom or host.endswith("." + dom)), None)
        if not name or not title or any(j in (link.lower() + " " + title.lower()) for j in JUNK):
            continue
        try:
            t = datetime.fromisoformat((a.get("publishedAt") or "").replace("Z", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
        except Exception:
            t = None
        if not t or t < cutoff:
            continue
        k = link_key(link)
        if k in seen or k in keys:
            continue
        keys.add(k)
        out.append({
            "key": k, "source": name, "link": link, "title": title,
            "summary": clean(a.get("description") or "")[:400], "sec_hint": "auto", "category": "",
            "time": t.isoformat(), "text": (a.get("content") or "")[:7000],
        })
    print(f"  + AllNewsAPI (HT, Federal, Firstpost, Tribune): {len(out)} ಹೊಸ ಐಟಂ")
    return out
