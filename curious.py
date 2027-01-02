"""OpenChase (ರಹಸ್ಯ CURIOUSNEWS) ಕ್ಲೈಂಟ್: ಸಾಮಾಜಿಕ ಜಾಲ ಮತ್ತು ಸುದ್ದಿ ತಾಣಗಳ ಈಗಿನ ಪೋಸ್ಟ್‌ಗಳು.
ವೈರಲ್: ಭಾರತದಲ್ಲಿ ಹೆಚ್ಚು ಹರಿದಾಡುತ್ತಿರುವ ಕುತೂಹಲದ ಕಥೆಗಳು, ವಿಶ್ವಾಸಾರ್ಹ ಪತ್ರಿಕೆಯ ವರದಿ ಇದ್ದರೆ ಮಾತ್ರ.
ನ್ಯೂಸ್+: ದೊಡ್ಡ ಸುದ್ದಿಗೆ ಜನರ ಮತ್ತು ಅಧಿಕೃತ ಖಾತೆಗಳ ಪ್ರತಿಕ್ರಿಯೆಯ ಸಾರ.
ಕೀ ಎಂದೂ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ. ಸಾಮಾಜಿಕ ಜಾಲದ ಫೋಟೋ/ವಿಡಿಯೋ ಬಳಸುವುದಿಲ್ಲ, ಪಠ್ಯ ಮಾತ್ರ."""
import os, time
from urllib.parse import urlparse
import requests

BASE = "https://api.openchase.ai/v1"
# ಸಂಪಾದಕರು ಇಷ್ಟಪಡುವ ಪತ್ರಿಕೆಗಳು ಮತ್ತು ಕೆಲವು ಪ್ರಮುಖ ರಾಷ್ಟ್ರೀಯ ತಾಣಗಳು (Sunday Guardian ಬೇಡ)
TRUSTED = {
    "thehindu.com": "The Hindu", "timesofindia.indiatimes.com": "Times of India",
    "indianexpress.com": "Indian Express", "news18.com": "News18", "ndtv.com": "NDTV",
    "deccanherald.com": "Deccan Herald", "hindustantimes.com": "Hindustan Times",
    "indiatoday.in": "India Today", "livemint.com": "Mint", "economictimes.indiatimes.com": "Economic Times",
    "thehindubusinessline.com": "BusinessLine", "moneycontrol.com": "Moneycontrol",
}
BLOCKED = ("sundayguardianlive.com",)
used = {"credits": 0}


def key() -> str:
    return os.environ.get("CURIOUS_KEY", "").strip()


def _call(method: str, path: str, body: dict | None = None, timeout: int = 60) -> dict | None:
    k = key()
    if not k:
        return None
    for attempt in range(4):
        try:
            r = requests.request(method, BASE + path, json=body, timeout=timeout,
                                 headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"})
        except Exception as e:
            print(f"  ! OpenChase {path}: ಸಂಪರ್ಕ ದೋಷ ({type(e).__name__})")
            return None
        if r.status_code in (429, 503):
            time.sleep(min(int(r.headers.get("Retry-After", "5") or 5), 30))
            continue
        if r.status_code >= 400:
            print(f"  ! OpenChase {path}: HTTP {r.status_code} {r.text[:200]}")
            return None
        try:
            d = r.json()
        except Exception:
            return None
        c = d.get("credits") if isinstance(d, dict) else None
        if isinstance(c, dict) and isinstance(c.get("used"), (int, float)):
            used["credits"] += c["used"]
        return d
    return None


def balance() -> dict | None:
    return _call("GET", "/balance")


def trusted_name(url: str) -> str | None:
    host = urlparse(url or "").netloc.lower().removeprefix("www.").removeprefix("m.")
    if any(host.endswith(b) for b in BLOCKED):
        return None
    for d, n in TRUSTED.items():
        if host == d or host.endswith("." + d):
            return n
    return None


def search(q: str, **kw) -> dict | None:
    body = {"q": q, "window": kw.pop("window", "24h"), "countries": kw.pop("countries", ["in"]),
            "platforms": kw.pop("platforms", ["publications", "x", "instagram", "youtube"]),
            "limit": kw.pop("limit", 60)}
    body.update(kw)
    return _call("POST", "/search", body)


def fetch(ids: list[str]) -> list[dict]:
    if not ids:
        return []
    d = _call("POST", "/fetch", {"ids": ids[:50]})
    if not d:
        return []
    return d.get("results") or d.get("items") or []


def answer(search_id: str) -> dict | None:
    return _call("POST", f"/search/{search_id}/answer", timeout=120)


VIRAL_Q = "viral story India"
VIRAL_SIGNAL = ("an unusual, quirky, surprising or heartwarming human-interest story that people are sharing, "
                "not politics, war, crime, accidents, deaths or market news")


def viral_candidates(max_stories: int = 3) -> list[dict]:
    """ಭಾರತದಲ್ಲಿ ಹರಿದಾಡುತ್ತಿರುವ ಕಥೆಗಳು; ಪ್ರತಿ ಕಥೆಗೆ ವಿಶ್ವಾಸಾರ್ಹ ಪತ್ರಿಕೆಯ ವರದಿ ಕೊಂಡಿ ಇದ್ದರೆ ಮಾತ್ರ."""
    d = search(VIRAL_Q, signal=VIRAL_SIGNAL, platforms=["publications"], limit=60)
    if not d:
        return []
    def ok(r):  # ವರ್ಗೀಕರಣದಲ್ಲಿ "ಕುತೂಹಲದ ಕಥೆ" ಎಂದು ಖಚಿತವಾದವು ಮಾತ್ರ; ಯುದ್ಧ, ಅಪರಾಧ, ಸಾವು, ಫ್ಯಾಕ್ಟ್ ಚೆಕ್ ಬೇಡ
        sig = (r.get("signals") or {}).get("signal") or {}
        t = (r.get("title") or "").lower()
        bad = ("fact check", "killed", "dead", "death", "murder", "strike", "attack", "war ", "rape", "suicide", "accident")
        return sig.get("match") is True and not sig.get("inconclusive") and not any(b in t for b in bad)
    res = [r for r in d.get("results", []) if ok(r)]
    counts = {s.get("story"): s.get("count", 0) for s in d.get("stories", []) if s.get("story") is not None}
    pubs = [r for r in res if r.get("platform") == "publications"]
    linked = {x.get("id"): x for x in fetch([r["id"] for r in pubs])}
    by_story: dict = {}
    for r in pubs:
        x = linked.get(r["id"]) or {}
        name = trusted_name(x.get("url", ""))
        if not name:
            continue
        sid = r.get("story") if r.get("story") is not None else f"solo-{r['id']}"
        by_story.setdefault(sid, []).append({"title": r.get("title", ""), "url": x["url"], "source": name,
                                             "published": r.get("published")})
    ranked = sorted(by_story.items(), key=lambda kv: counts.get(kv[0], 1), reverse=True)
    out = []
    for sid, items in ranked[:max_stories]:
        out.append({"story": sid, "shares": counts.get(sid, 1), "items": items[:2]})
    return out


def reactions(topic_en: str) -> str:
    """ನ್ಯೂಸ್+: ವಿಷಯದ ಕುರಿತು ಜನರ ಮತ್ತು ಅಧಿಕೃತ ಖಾತೆಗಳ ಪ್ರತಿಕ್ರಿಯೆಯ ಸಾರ (ಇಂಗ್ಲಿಷ್ ಪಠ್ಯ). ಖಾಲಿಯಾದರೆ ಏನೂ ಸೇರಿಸುವುದಿಲ್ಲ."""
    d = search(topic_en[:200], window="7d", platforms=["x", "youtube", "instagram", "reddit", "facebook"], limit=40)
    if not d or not d.get("results") or not d.get("search_id"):
        return ""
    a = answer(d["search_id"])
    if not a or not a.get("answer"):
        return ""
    lines = [a["answer"].strip()]
    for p in (a.get("points") or [])[:6]:
        lab, det = (p.get("label") or "").strip(), (p.get("detail") or "").strip()
        pl = p.get("platforms") or []
        plats = pl if isinstance(pl, str) else ", ".join(pl)
        if det:
            lines.append(f"- {lab}: {det}" + (f" ({plats})" if plats else ""))
    return "\n".join(lines)[:3000]


def viral_step(state: dict, stories: list[dict], write_story, already_covered, link_key, max_new: int = 2) -> list[dict]:
    """ದಿನಕ್ಕೆ ಎರಡು ಬಾರಿ (ಮಧ್ಯಾಹ್ನ 1 ಮತ್ತು ಸಂಜೆ 7ರ ನಂತರದ ಮೊದಲ ಓಟ) ವೈರಲ್ ವಿಭಾಗಕ್ಕೆ 1-2 ಸುದ್ದಿ.
    ವಿಶ್ವಾಸಾರ್ಹ ಪತ್ರಿಕೆಯ ಲೇಖನದಿಂದಲೇ ಬರೆಯುತ್ತದೆ; ಮೂಲದ ಸಾಲು ಪತ್ರಿಕೆಯ ಹೆಸರು. ಸುಮಾರು 4 ಕ್ರೆಡಿಟ್."""
    from datetime import datetime, timedelta, timezone
    if not key():
        return []
    ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    slot = "13" if 13 <= ist.hour < 19 else ("19" if 19 <= ist.hour < 22 else None)
    if not slot:
        return []
    tag = f"{ist:%Y-%m-%d}-{slot}"
    if state.get("curious_last") == tag:
        return []
    state["curious_last"] = tag
    seen = state.get("seen", {})
    out = []
    for c in viral_candidates(max_stories=6):
        if len(out) >= max_new:
            break
        group = [{"key": link_key(x["url"]), "source": x["source"], "link": x["url"], "title": x["title"],
                  "time": x.get("published") or "", "summary": "", "sec_hint": "viral", "category": ""}
                 for x in c["items"]]
        group = [g for g in group if g["key"] not in seen]
        if not group or already_covered(group, stories + out):
            continue
        st = write_story(group, {"sec": "viral", "hot": False})
        for g in group:
            seen[g["key"]] = datetime.now(timezone.utc).isoformat()
        if st:
            st["sec"] = "viral"
            out.append(st)
            print(f"  ✓ [viral/OpenChase] {st['t']}")
    print(f"  ~ OpenChase: {used['credits']} ಕ್ರೆಡಿಟ್ ಬಳಕೆ")
    return out
