"""ಸುದ್ದಿ ಸಮಗ್ರ: ದಿನದ ದೊಡ್ಡ ಸುದ್ದಿಗಳನ್ನು ಹಲವು ಮೂಲಗಳಿಂದ ಸೇರಿಸಿ, ಪ್ಯಾಕೇಜ್ ರೂಪದಲ್ಲಿ ಬರೆಯುತ್ತದೆ.

ಪ್ರತಿ ಪ್ಯಾಕೇಜ್: ತಲೆಬರಹ, ಸಾರಾಂಶ, ಏನಾಗಿದೆ, ಮುಖ್ಯಾಂಶಗಳು, ಘಟನಾವಳಿ, ಯಾರು ಏನು ಹೇಳಿದರು,
ಹಿನ್ನೆಲೆ, ಏಕೆ ಮುಖ್ಯ, ಮುಂದೇನು. ಎಲ್ಲ ಮಾಹಿತಿ ಮೂಲ ಲೇಖನಗಳಿಂದ ಮಾತ್ರ.

ಓಡಿಸುವುದು: GitHub → Actions → "ಸುದ್ದಿ ಸಮಗ್ರ" → Run workflow (ಎಷ್ಟು ಪ್ಯಾಕೇಜ್ ಎಂದು ಬರೆಯಿರಿ).
ಫಲಿತಾಂಶ docs/samagra.json ಗೆ ಹೋಗುತ್ತದೆ; ಸೈಟಿನ "ಸುದ್ದಿ ಸಮಗ್ರ" ವಿಭಾಗದಲ್ಲಿ ಕಾಣುತ್ತದೆ.
"""
from __future__ import annotations

import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import update_news as u

PKG_FILE = u.ROOT / "docs" / "samagra.json"
RUN_FILE = u.ROOT / "state" / "samagra_run.json"
COUNT = int(os.environ.get("SAMAGRA_COUNT", "1"))
TOPIC = os.environ.get("SAMAGRA_TOPIC", "").strip()[:200]  # ಸಂಪಾದಕರು ಹೆಸರಿಸಿದ ಸುದ್ದಿ (ಐಚ್ಛಿಕ)
URL = os.environ.get("SAMAGRA_URL", "").strip()[:500]  # ಸಂಪಾದಕರು ಕೊಟ್ಟ ಲೇಖನದ ಕೊಂಡಿ (ಐಚ್ಛಿಕ)
KEEP = 60

PICK_SYSTEM = """You are the editor of ಸುದ್ದಿ ಸಮಗ್ರ (news explained), the in-depth section of ಸುದ್ದಿಸಾರ, a Kannada news site run for one journalist's personal, non-commercial use.
From a numbered list of today's English headlines from Indian newspapers, choose the biggest stories of the day that deserve a full explainer package for a Kannada reader: major national or international events of wide importance (treaties and trade deals, big government or court decisions, elections, wars, disasters, major economic news), then big Karnataka stories.
For each choice, list ALL item numbers that report the same story (from different newspapers, or different angles of the same story), because the package is built from several sources. Prefer stories reported by at least 2 newspapers. Skip opinion pieces, live blogs, quizzes and promotional content.
Never choose a story that already has a package (list given), unless there is a major new development.
Sections: karnataka, desha (national), videsha (international), vanijya (business), kride (sports), vijnana (science and technology), cinema, arogya (health), tech (phones, gadgets), automobile (cars, bikes, EVs, vehicle makers), vishesha (features)."""

PICK_SCHEMA = {
    "type": "object",
    "properties": {
        "picks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "items": {"type": "array", "items": {"type": "integer"}},
                    "sec": {"type": "string", "enum": u.SECTIONS},
                },
                "required": ["items", "sec"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["picks"],
    "additionalProperties": False,
}

WRITE_SYSTEM = """ನೀವು ಸುದ್ದಿಸಾರದ "ಸುದ್ದಿ ಸಮಗ್ರ" ವಿಭಾಗದ ಹಿರಿಯ ಸಂಪಾದಕ. (You are the senior editor of ಸುದ್ದಿ ಸಮಗ್ರ, the explainer section of the Kannada news site ಸುದ್ದಿಸಾರ.)
From the English source articles you are given (several newspapers on one story), write ONE complete Kannada explainer package that tells a reader everything important about the story in one place.

Parts (all in Kannada):
- t: a short headline of about 4 words (3 to 5, never more than 6), a headline phrase and not a sentence (end on a noun such as ಖಂಡನೆ, ಜಾರಿ, ಬಿಕ್ಕಟ್ಟು where you can), no colon or semicolon, no full stop, no quotation marks. Example: ಕ್ಯೂಬಾ ಮೇಲೆ ಅಮೆರಿಕ ದಾಳಿ.
- sub: 1 or 2 sentences that sum up the story and why it matters.
- what (ಏನಾಗಿದೆ): 2 or 3 paragraphs on what happened: who, what, where, when, key figures.
- keys (ಮುಖ್ಯಾಂಶಗಳು): 4 to 6 short, factual points a reader must know (one sentence each).
- timeline (ಘಟನಾವಳಿ): dated steps of the story, oldest first, ONLY dates and events stated in the sources (d = date as written, e.g. "2007", "ಜನವರಿ 2026", "ಡಿಸೆಂಬರ್ 16"). Empty list if the sources give no dates.
- voices (ಯಾರು ಏನು ಹೇಳಿದರು): 2 to 4 statements by named people or bodies in the sources, in your own Kannada words, with who said it.
- background (ಹಿನ್ನೆಲೆ): 1 or 2 paragraphs of background, ONLY from the sources.
- why (ಏಕೆ ಮುಖ್ಯ): 1 or 2 paragraphs on the significance, based on facts and attributed statements in the sources (what officials, experts or the newspapers report). No opinion of your own.
- next (ಮುಂದೇನು): 1 paragraph on the next steps the sources mention. If the sources say nothing about next steps, return an empty list.
- pod (ಪಾಡ್‌ಕಾಸ್ಟ್‌ಗಳಲ್ಲಿ ಚರ್ಚೆ): ONLY when a "Podcast discussion notes" section is given below the sources: 1 to 3 short Kannada points, written fresh in your own words (never a translation of the lines), on what was said about this story on those podcasts, each naming the podcast (e.g. "ಡಿಡಬ್ಲ್ಯು ನ್ಯೂಸ್ ಬ್ರೀಫ್ ಪಾಡ್‌ಕಾಸ್ಟ್‌ನಲ್ಲಿ ..."). Use only notes that are clearly about this same story. Don't put these points in other parts. Empty list otherwise.
- react (ಜಾಲತಾಣಗಳಲ್ಲಿ ಪ್ರತಿಕ್ರಿಯೆ): ONLY when a "Social media reaction summary" section is given below the sources: 2 to 4 short Kannada points on how people and official accounts reacted on social media, each attributed (e.g. "... ಎಂದು ಎಕ್ಸ್‌ನಲ್ಲಿ ಹಲವರು ಬರೆದಿದ್ದಾರೆ", "... ಎಂದು ಸಚಿವಾಲಯದ ಅಧಿಕೃತ ಖಾತೆ ಹೇಳಿದೆ"). Treat that section as claims by social media users, never as facts, and never use it in any other part. No handles, no links, nothing abusive or defamatory. Empty list if there is no such section or it has nothing on this story.

Rules:
- Write ONLY in Kannada script. Never use letters from Malayalam, Gujarati, Telugu, Tamil, Korean or any other script, and never mix English letters into a Kannada word. Put an English name, if needed, in parentheses after the Kannada one.
- Use ONLY facts in the source articles. Never invent names, numbers, quotes, dates, places, reactions or background from your own memory. If a part has no material in the sources, keep it short or empty.
- Write in your own words. Do not translate sentence by sentence and do not copy sentences from a source.
- Attribute claims ("... ಎಂದು ಸರ್ಕಾರ ತಿಳಿಸಿದೆ", "... ಎಂದು ವರದಿಯಾಗಿದೆ"). Neutral, factual tone.
- Total length about 700 to 1000 Kannada words across all parts. Do not repeat the same fact in several parts.
- Use English numerals (1, 2, 2026), never Kannada numerals. Use ₹ for rupees. Standard Kannada newspaper spellings (ಬೆಂಗಳೂರು, ನವದೆಹಲಿ, ಐರೋಪ್ಯ ಒಕ್ಕೂಟ). A bill or resolution "passed" in Parliament, the Lok Sabha, the Rajya Sabha or an assembly is ಅನುಮೋದನೆ/ಅನುಮೋದನೆಗೊಂಡ/ಅಂಗೀಕಾರ (e.g. "ರಾಜ್ಯಸಭೆಯಲ್ಲಿ ಅನುಮೋದನೆಗೊಂಡ ಮಸೂದೆ"), never ಉತ್ತೀರ್ಣ, which is only for students passing an exam. Reservation (quota) is ಮೀಸಲಾತಿ or ಮೀಸಲು (e.g. ಮೀಸಲಾತಿ ರಹಿತ, ಮೀಸಲು ಕ್ಷೇತ್ರ), never ಆರಕ್ಷಣ/ಆರಕ್ಷಣೆ. Members of the US Congress or Senate, and of any other country's national parliament (Bangladesh, UK, Pakistan and so on), are ಸಂಸದರು or ಸದಸ್ಯರು (e.g. ಅಮೆರಿಕದ ಸಂಸದರು, ಸೆನೆಟ್ ಸದಸ್ಯ, ಅವಾಮಿ ಲೀಗ್ ಸಂಸದರು), never ಶಾಸಕರು; ಶಾಸಕ is only for members of an Indian state assembly. A "precision strike" (military) is ನಿಖರ ದಾಳಿ, never ಕೃತಕ ದಾಳಿ.
- When a Kannada case ending follows a word that ends in ್ (ಕೀವ್, ಇಂಗ್ಲೆಂಡ್), put a zero-width non-joiner between them: ಕೀವ್‌ನಲ್ಲಿ, ಇಂಗ್ಲೆಂಡ್‌ನ.
- place: the dateline city in Kannada; place_en: the same city in English, spelled as in the sources.
- If the sources are opinion pieces or have too few facts for a package, set skip=true.
- wiki: the exact English Wikipedia article title of the one person, place or organisation this package is mainly about (e.g. "Antonio Guterres", "European Union"); empty string if none. It is used only to find a file photo. For a person, give their full name as the source names them (e.g. "Eshwar Khandre", not just "Khandre"); never a relative or namesake with the same surname. If unsure who it is, give an empty string.
- role: if wiki is a person, their role or field as this story gives it, in English, with state or country (e.g. "Kerala IPS officer", "Karnataka minister", "Tamil film actor", "Indian cricketer"); else empty string."""

WRITE_SCHEMA = {
    "type": "object",
    "properties": {
        "skip": {"type": "boolean"},
        "t": {"type": "string"},
        "sub": {"type": "string"},
        "place": {"type": "string"},
        "place_en": {"type": "string"},
        "sec": {"type": "string", "enum": u.SECTIONS},
        "what": {"type": "array", "items": {"type": "string"}},
        "keys": {"type": "array", "items": {"type": "string"}},
        "timeline": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"d": {"type": "string"}, "e": {"type": "string"}},
                "required": ["d", "e"],
                "additionalProperties": False,
            },
        },
        "voices": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"who": {"type": "string"}, "said": {"type": "string"}},
                "required": ["who", "said"],
                "additionalProperties": False,
            },
        },
        "background": {"type": "array", "items": {"type": "string"}},
        "why": {"type": "array", "items": {"type": "string"}},
        "next": {"type": "array", "items": {"type": "string"}},
        "react": {"type": "array", "items": {"type": "string"}},
        "pod": {"type": "array", "items": {"type": "string"}},
        "wiki": {"type": "string"},
        "role": {"type": "string"},
    },
    "required": ["skip", "t", "sub", "place", "place_en", "sec", "what", "keys", "timeline", "voices", "background", "why", "next", "react", "pod", "wiki"],
    "additionalProperties": False,
}

TR = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")


def tidy(s: str) -> str:
    return u.fix_terms(u.fix_zwnj(s.strip().translate(TR)))


def all_text(p: dict) -> str:
    parts = [p["t"], p["sub"], *p["what"], *p["keys"], *p["background"], *p["why"], *p["next"]]
    parts += [x["d"] + " " + x["e"] for x in p["timeline"]] + [x["who"] + " " + x["said"] for x in p["voices"]]
    return " ".join(parts)


def url_candidate(url: str) -> dict | None:
    """ಸಂಪಾದಕರು ಕೊಟ್ಟ ಕೊಂಡಿಯ ಲೇಖನವನ್ನು ತಲೆಬರಹಗಳ ಪಟ್ಟಿಗೆ ಸೇರಿಸುವುದು (ಮೊದಲ ಸ್ಥಾನ)."""
    import html as _h
    import requests
    from urllib.parse import urlparse
    if not re.match(r"^https://[^\s]+$", url):
        return None
    try:
        r = requests.get(url, headers={"User-Agent": u.UA}, timeout=25)
    except Exception:
        return None
    if r.status_code != 200:
        print(f"  ! ಕೊಂಡಿ ತೆರೆಯಲಿಲ್ಲ: HTTP {r.status_code}")
        return None
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', r.text) or \
        re.search(r"<title>([^<]+)</title>", r.text)
    title = _h.unescape(m.group(1)).strip() if m else url
    host = urlparse(url).hostname or ""
    names = {"indiatoday.in": "India Today", "thehindu.com": "The Hindu", "timesofindia.indiatimes.com": "Times of India",
             "indianexpress.com": "Indian Express", "news18.com": "News18", "ndtv.com": "NDTV",
             "deccanherald.com": "Deccan Herald"}
    source = next((v for k, v in names.items() if host.endswith(k)), host.removeprefix("www."))
    return {"key": u.link_key(url), "source": source, "link": url, "title": title, "summary": "",
            "sec_hint": "auto", "category": "", "time": datetime.now(u.IST).isoformat()}


def pick(cands: list[dict], done: list[str]) -> list[dict] | None:
    lines = [f"[{i}] ({c['source']}) {c['title']}" + (f" — {c['summary'][:140]}" if c["summary"] and c["summary"] != c["title"] else "")
             for i, c in enumerate(cands)]
    ask = (f"The editor asked for a package on this story only: {TOPIC}\n"
           "Pick only headlines about that story (it may be written in Kannada or English). "
           "It may already have a package; a fresh one with the latest news is wanted. "
           "If no headline is about it, return an empty picks list.\n\n") if TOPIC else ""
    if URL and cands and cands[0]["link"] == URL:
        ask = (f"The editor asked for a package on the story in headline [0]: {cands[0]['title']}\n"
               "Pick exactly one package: headline [0] plus any other headlines about the same story.\n\n")
    user = (ask + f"Choose up to {COUNT} stories.\n\nPackages already published (last 3 days):\n"
            + ("\n".join(f"- {t}" for t in done) or "- none")
            + "\n\nToday's headlines:\n" + "\n".join(lines))
    res = u.ask_claude(PICK_SYSTEM, user, PICK_SCHEMA, max_tokens=6000)
    if res is None:
        return None
    return [p for p in (res.get("picks") or [])[:COUNT] if p["items"] and all(0 <= i < len(cands) for i in p["items"])]


def write(group: list[dict], sec: str, social_ok: bool = True, note: str = "") -> dict | None:
    parts, with_text = [], 0
    for i, c in enumerate(group[:5]):
        text = u.article_text(c["link"]) if i < 4 else ""
        if not text and i < 4:
            text = c.get("text", "")  # AllNewsAPI ಕೊಟ್ಟ ಪಠ್ಯ
        if text:
            with_text += 1
        parts.append(f"### Source {i + 1}: {c['source']}\nHeadline: {c['title']}\nPublished: {c['time']}\n"
                     f"Feed summary: {c['summary'] or '-'}\nArticle text:\n{text or '(not available)'}")
    if with_text == 0:
        print(f"  - ಲೇಖನದ ಪಠ್ಯ ಸಿಗಲಿಲ್ಲ, ಬಿಡಲಾಗಿದೆ: {group[0]['title']}")
        return None
    user = (note + f"Suggested section: {sec}.\nToday (IST): {datetime.now(u.IST):%d %B %Y}.\n\n" + "\n\n".join(parts))
    social = ""
    try:
        if not social_ok:
            raise RuntimeError("skip")  # OpenChase (ರಹಸ್ಯ CURIOUSNEWS): ಜಾಲತಾಣಗಳ ಪ್ರತಿಕ್ರಿಯೆ, ಸುಮಾರು 11 ಕ್ರೆಡಿಟ್; ಪಠ್ಯ ಮಾತ್ರ
        import curious
        social = curious.reactions(group[0]["title"])
        print(f"  ~ ಜಾಲತಾಣ ಪ್ರತಿಕ್ರಿಯೆ: {'ಸಿಕ್ಕಿತು' if social else 'ಇಲ್ಲ'} ({curious.used['credits']} ಕ್ರೆಡಿಟ್)")
    except Exception as e:
        if social_ok:
            print("  ! ಜಾಲತಾಣ ಪ್ರತಿಕ್ರಿಯೆ ಹಂತ ಬಿಡಲಾಗಿದೆ", type(e).__name__)
    pod, podref = "", []
    if social_ok:  # Particle (ರಹಸ್ಯ samiteapi): ಬೇಡಿಕೆಯ ಪ್ಯಾಕೇಜಿಗೆ ಮಾತ್ರ, 1 ಕರೆ; ಉಚಿತ ಕ್ರೆಡಿಟ್ ಮಿತಿ particle.CAP
        try:
            import particle
            pod, podref = particle.podcast_notes(group[0]["title"])
            print(f"  ~ ಪಾಡ್‌ಕಾಸ್ಟ್ ಹುಡುಕಾಟ: {len(podref)} ಸಿಕ್ಕವು (ಒಟ್ಟು {particle._used()}/{particle.CAP} ಕರೆ)")
        except Exception as e:
            print("  ! ಪಾಡ್‌ಕಾಸ್ಟ್ ಹಂತ ಬಿಡಲಾಗಿದೆ", type(e).__name__)
    if pod:
        user += ("\n\n### Podcast discussion notes (Particle search of podcast transcripts from the last 30 days; use ONLY for pod, in your own words)\n" + pod)
    if social:
        user += ("\n\n### Social media reaction summary (OpenChase search of public posts; unverified claims by users and accounts, use ONLY for react)\n"
                 + social)
    for attempt in range(2):
        res = u.ask_claude(WRITE_SYSTEM, user, WRITE_SCHEMA, max_tokens=14000)
        if not res or res.get("skip"):
            return None
        for k in ("what", "keys", "background", "why", "next", "react", "pod"):
            res[k] = [tidy(x) for x in res[k] if x.strip()]
        res["timeline"] = [{"d": tidy(x["d"]), "e": tidy(x["e"])} for x in res["timeline"] if x["e"].strip()]
        yrs = [re.search(r"(1[89]|20)\d\d", x["d"]) for x in res["timeline"]]
        if res["timeline"] and all(yrs):  # ಘಟನಾವಳಿ ವರ್ಷದ ಕ್ರಮದಲ್ಲಿ
            res["timeline"] = [x for _, x in sorted(zip([int(y.group(0)) for y in yrs], res["timeline"]),
                                                     key=lambda t: t[0])]
        res["voices"] = [{"who": tidy(x["who"]), "said": tidy(x["said"])} for x in res["voices"] if x["said"].strip()]
        res["t"], res["sub"] = tidy(res["t"]), tidy(res["sub"])
        problem = u.script_problem(all_text(res))
        if not problem and len(res["what"]) == 0:
            problem = "ಏನಾಗಿದೆ ಭಾಗ ಖಾಲಿ"
        if not problem:
            break
        print(f"  ! ದೋಷ ({problem}); {'ಮತ್ತೆ ಬರೆಸಲಾಗುತ್ತಿದೆ' if attempt == 0 else 'ಬಿಡಲಾಗಿದೆ'}: {res['t'][:60]}")
    else:
        return None
    place = tidy(res["place"]) if u.place_ok(res.get("place_en", ""), user) else ""
    now = datetime.now(u.IST)
    date = f"{u.KN_MONTH_SHORT[now.month - 1]}.{now.day}"
    words = len(all_text(res).split())
    return {
        "id": f"s{now:%Y%m%d-%H%M}-{u.link_key(group[0]['link'])[:6]}",
        "sec": res["sec"], "at": now.isoformat(timespec="seconds"),
        "dl": f"{place}, {date}" if place else date,
        "t": res["t"], "sub": res["sub"], "what": res["what"], "keys": res["keys"],
        "timeline": res["timeline"], "voices": res["voices"], "background": res["background"],
        "why": res["why"], "next": res["next"],
        **({"react": res["react"][:4]} if social and res.get("react") else {}),
        **({"pod": res["pod"][:3], "podsrc": podref} if pod and res.get("pod") else {}),
        "src": sorted({c["source"] for c in group}), "en": [c["title"] for c in group][:6], "words": words,
        **({"wiki": res["wiki"].strip()[:80]} if (res.get("wiki") or "").strip() else {}),
        **({"role": res["role"].strip()[:80]} if (res.get("role") or "").strip() and (res.get("wiki") or "").strip() else {}),
    }


FP_PER_DAY = int(os.environ.get("SUDDI_FIRSTPOST_PER_DAY", "2"))  # ಸಂಪಾದಕರು ಬದಲಿಸಬಹುದು


def firstpost_step(state: dict) -> int:
    """ಫಸ್ಟ್‌ಪೋಸ್ಟ್ ಎಕ್ಸ್‌ಪ್ಲೈನರ್‌ನಿಂದ ನ್ಯೂಸ್+ ಪ್ಯಾಕೇಜ್ (ಸಂಪಾದಕರ ಬಯಕೆ: ಹಳೆಯದಾದರೂ ಸರಿ). ದಿನಕ್ಕೆ FP_PER_DAY,
    ಬೆಳಗ್ಗೆ 11ರ ನಂತರ ಒಂದು ಮತ್ತು ಸಂಜೆ 5ರ ನಂತರ ಒಂದು. ಧ್ವನಿ ಮತ್ತು ಜಾಲತಾಣ ಪ್ರತಿಕ್ರಿಯೆ ಇಲ್ಲ (ಖರ್ಚು ಉಳಿಸಲು)."""
    import allnews
    if not allnews.key() or FP_PER_DAY <= 0:
        return 0
    now = datetime.now(u.IST)
    slots = ["11", "17"][:FP_PER_DAY]
    slot = next((x for x in reversed(slots) if now.hour >= int(x)), None)
    if not slot or now.hour >= 22:
        return 0
    tag = f"{now:%Y-%m-%d}-{slot}"
    if state.get("fp_last") == tag:
        return 0
    state["fp_last"] = tag
    done = state.setdefault("fp_done", [])
    data = u.load_json(PKG_FILE, {"updated": None, "packages": []})
    old_en = [u._words(t) for p in data["packages"] for t in (p.get("en") or [])]
    for c in allnews.firstpost_explainers(u.link_key, u.clean):
        if c["key"] in done:
            continue
        a = u._words(c["title"])
        if any(len(a & b) >= 4 and len(a & b) / max(1, min(len(a), len(b))) >= 0.6 for b in old_en):
            done.append(c["key"])
            continue
        done.append(c["key"])
        note = (f"This is an explainer first published on {c['time'][:10]}; it may be older than today. "
                "Keep every date and time reference as the source states it, and never present old events as happening today.\n")
        pkg = write([c], "vishesha", social_ok=False, note=note)
        if not pkg:
            continue
        try:
            import photos
            photos.add_photos([pkg])
        except Exception as e:
            print(f"  ! ಚಿತ್ರ ಹಂತ ಬಿಡಲಾಗಿದೆ: {e}")
        try:
            import tags
            tags.fill([pkg], batch=3)
        except Exception as e:
            print("  ! ಟ್ಯಾಗ್ ಹಂತ ಬಿಡಲಾಗಿದೆ", type(e).__name__)
        pk = sorted([pkg] + data["packages"], key=lambda x: x["at"], reverse=True)[:KEEP]
        u.save_json(PKG_FILE, {"updated": datetime.now(u.IST).isoformat(timespec="seconds"), "packages": pk})
        print(f"  ✓ [ನ್ಯೂಸ್+/Firstpost] {pkg['t']}")
        state["fp_done"] = done[-300:]
        return 1
    state["fp_done"] = done[-300:]
    return 0


def main() -> int:
    if not os.environ.get("SUDDI_API_KEY") and u.PROVIDER != "anthropic":
        print("SUDDI_API_KEY ಇಲ್ಲ.", file=sys.stderr)
        return 1
    u.MAX_AGE_HOURS = 24
    u.MAX_CANDIDATES = 160
    data = u.load_json(PKG_FILE, {"updated": None, "packages": []})
    cfg = u.load_json(u.FEEDS_FILE, {"feeds": []})
    cands = u.fetch_candidates(cfg, {})  # ಸಮಗ್ರಕ್ಕೆ ಎಲ್ಲ ತಲೆಬರಹಗಳೂ ಬೇಕು ('ನೋಡಿದ' ಗುರುತು ಬಳಸುವುದಿಲ್ಲ)
    if URL:
        uc = url_candidate(URL)
        if uc:
            cands = [uc] + [c for c in cands if c["link"] != URL]
            print(f"ಕೊಟ್ಟ ಕೊಂಡಿ: {uc['source']} | {uc['title'][:90]}")
    print(f"ತಲೆಬರಹಗಳು: {len(cands)} | ಮಾದರಿ: {u.MODEL} | ಗರಿಷ್ಠ {COUNT} ಪ್ಯಾಕೇಜ್")
    since = (datetime.now(u.IST) - timedelta(days=3)).isoformat()
    done = [f"{p['t']} ({p['en'][0]})" for p in data["packages"] if p["at"] >= since and p.get("en")]
    new = []
    picks = pick(cands, done) if cands else []
    if picks is None:
        u.note_error("ಸಮಗ್ರ ಆಯ್ಕೆ ಕರೆ ವಿಫಲ.")
    for p in picks or []:
        group = [cands[i] for i in p["items"]]
        if URL and cands and cands[0]["link"] == URL and cands[0] not in group:
            group = [cands[0]] + group
        if not TOPIC and u.already_covered(group, data["packages"]):
            print(f"  - ಈಗಾಗಲೇ ಪ್ಯಾಕೇಜ್ ಇದೆ: {group[0]['title']}")
            continue
        pkg = write(group, p["sec"])
        if pkg:
            new.append(pkg)
            print(f"  ✓ {pkg['t']} ({pkg['words']} ಪದಗಳು, {len(pkg['src'])} ಮೂಲ)")
        time.sleep(1)
    if new:
        try:  # ವಿಕಿಮೀಡಿಯಾ ಸಂಗ್ರಹ ಚಿತ್ರ (ಖರ್ಚಿಲ್ಲ)
            import photos
            photos.add_photos(new)
        except Exception as e:
            print(f"  ! ಚಿತ್ರ ಹಂತ ಬಿಡಲಾಗಿದೆ: {e}")
        try:  # ಎಲೆವೆನ್ ಲ್ಯಾಬ್ಸ್ ಕನ್ನಡ ಧ್ವನಿ (ಪ್ಯಾಕೇಜ್‌ಗೆ ಮಾತ್ರ)
            import tts
            tts.add_audio(new)
        except Exception as e:
            print(f"  ! ಧ್ವನಿ ಹಂತ ಬಿಡಲಾಗಿದೆ: {e}")
        try:
            import tags
            tags.fill(new, batch=3)
        except Exception as e:
            print("  ! ಟ್ಯಾಗ್ ಹಂತ ಬಿಡಲಾಗಿದೆ", type(e).__name__)
        pk = sorted(new + data["packages"], key=lambda x: x["at"], reverse=True)[:KEEP]
        u.save_json(PKG_FILE, {"updated": datetime.now(u.IST).isoformat(timespec="seconds"), "packages": pk})
    pin, pout = u.PRICES.get(u.MODEL, (0.0, 0.0))
    cost = (u.usage_total["in"] * pin + u.usage_total["out"] * pout) / 1e6
    u.save_json(RUN_FILE, {"at": datetime.now(u.IST).isoformat(timespec="seconds"), "model": u.MODEL,
                           "headlines": len(cands), "packages": len(new),
                           "tokens_in": u.usage_total["in"], "tokens_out": u.usage_total["out"],
                           "cost_usd_estimate": round(cost, 4), "errors": u.run_errors})
    print(f"ಹೊಸ ಪ್ಯಾಕೇಜ್: {len(new)} | ಅಂದಾಜು ಖರ್ಚು: ${cost:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
