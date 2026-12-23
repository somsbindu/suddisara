"""ಸುದ್ದಿಸಾರ: ಪ್ರತಿ ಸುದ್ದಿಗೆ ವಿಕಿಮೀಡಿಯಾ ಕಾಮನ್ಸ್‌ನ ಮುಕ್ತ ಪರವಾನಗಿಯ ಸಂಗ್ರಹ ಚಿತ್ರ (ಖರ್ಚಿಲ್ಲ).

ಸುದ್ದಿಯ ಮುಖ್ಯ ವ್ಯಕ್ತಿ, ಸ್ಥಳ ಅಥವಾ ಸಂಸ್ಥೆಯ ವಿಕಿಪೀಡಿಯಾ ಪುಟದ ಮುಖ್ಯ ಚಿತ್ರವನ್ನು ಹುಡುಕುತ್ತದೆ.
ಚಿತ್ರ ಕಾಮನ್ಸ್‌ನಲ್ಲಿದ್ದು CC BY, CC BY-SA, CC0 ಅಥವಾ ಸಾರ್ವಜನಿಕ ಸ್ವತ್ತು ಆಗಿದ್ದರೆ ಮಾತ್ರ ಬಳಸುತ್ತದೆ,
ಛಾಯಾಗ್ರಾಹಕರ ಹೆಸರು ಮತ್ತು ಪರವಾನಗಿಯೊಂದಿಗೆ. ಸಿಗದಿದ್ದರೆ ಸೈಟ್ ತಲೆಬರಹದ ಕಾರ್ಡ್ ತೋರಿಸುತ್ತದೆ.

ಬಳಕೆ: python photos.py            (ಚಿತ್ರ ಇಲ್ಲದ ಎಲ್ಲ ಸುದ್ದಿ ಮತ್ತು ಪ್ಯಾಕೇಜ್‌ಗಳಿಗೆ)
"""
from __future__ import annotations

import html
import json
import os
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
NEWS_FILE = ROOT / "docs" / "news.json"
PKG_FILE = ROOT / "docs" / "samagra.json"
UA = {"User-Agent": "SuddisaraBot/1.0 (https://github.com/somsbindu/suddisara; personal Kannada news site)"}
WIKI = "https://en.wikipedia.org/w/api.php"
COMMONS = "https://commons.wikimedia.org/w/api.php"
OK_LIC = re.compile(r"^(cc[ -]by(-sa)?([ -][\d.]+)?|cc0|public domain|pd\b|pd-|godl|gfdl|attribution)", re.I)
BAD_LIC = re.compile(r"\b(nc|nd)\b|non-?commercial|no ?deriv|fair use", re.I)
BAD_FILE = re.compile(r"logo|signature|icon|seal|emblem|coat_of_arms|wordmark|locator|location|blank|flag|map|orthographic|projection|globe|\.svg$|\.gif$|\.tif|diagram|outline", re.I)
# ದೇಶ, ಖಂಡ, ಸಮುದ್ರ, ಜಿಲ್ಲೆ, ಸಾಮಾನ್ಯ ವಿಷಯಗಳ ಪುಟ ಬೇಡ (ಧ್ವಜ, ನಕ್ಷೆ, ಸಂಬಂಧವಿಲ್ಲದ ಚಿತ್ರ ಬರುತ್ತವೆ)
BAD_DESC = re.compile(r"^(country|sovereign|continent|(marginal |inland )?sea\b|ocean|river|region|district|province|territory|union territory|state\b|subcontinent|peninsula|island|list of|concept|type of|form of|geographic)|cryptocurrency|meme coin", re.I)
PERSON_DESC = re.compile(r"politician|minister|ias|ips|police|administrator|monk|spiritual|guru|actor|actress|cricketer|player|singer|businessm|businessw|industrialist|"
                         r"journalist|judge|lawyer|officer|leader|activist|writer|author|athlete|footballer|"
                         r"film ?maker|director|producer|entrepreneur|economist|scientist|diplomat|bureaucrat|"
                         r"civil servant|social worker|born \d|\(born|\d{4}[–-]\d{4}|\d{4}[–-]$", re.I)
# ತಂಡ, ಹಾಡು, ಸಿನಿಮಾ, ಪ್ರಶಸ್ತಿ, ಟಿವಿ ಸರಣಿ ಇಂಥ ಪುಟಗಳು ಸುದ್ದಿಯ ಚಿತ್ರಕ್ಕೆ ಬೇಡ (The Residents, Years & Years)
BAD_KIND = re.compile(r"\b(band|musical group|music group|pop group|rock group|duo|album|single by|song|award|"
                      r"television series|tv series|sitcom|miniseries|web series|\d{4} film|[a-z]+ film$|film series|"
                      r"novel|video game|comic|fictional|collective|record label|rapper|discography)\b", re.I)
CITY_DESC = re.compile(r"^(capital|city|town|village|metropolis|megacity|municipality|neighbourhood|suburb|national capital)", re.I)
SMALL = {"of", "the", "and", "de", "for", "in", "on", "la", "le", "von", "van", "da", "di", "bin", "al"}
STOP = {"the", "a", "an", "in", "on", "at", "of", "for", "to", "and", "with", "after", "as", "by", "from", "over",
        "amid", "how", "why", "what", "who", "when", "watch", "live", "updates", "news", "latest", "breaking",
        "exclusive", "explained", "opinion", "video", "photos", "cm", "pm", "mp", "mla", "govt", "minister",
        "chief", "court", "police", "says", "said", "day", "top", "new", "first", "india's", "report", "party",
        "highlights", "consensus", "ministers", "leaders", "january", "february", "march", "april", "may", "june",
        "july", "august", "september", "october", "november", "december", "monday", "tuesday", "wednesday",
        "thursday", "friday", "saturday", "sunday", "mlas", "mps", "ips", "ias", "noc", "one", "two", "three"}
GENERIC = {"india", "indian"}  # ಎಲ್ಲ ಸುದ್ದಿಗೂ ಬರುವ ಪದ; ಕೊನೆಯ ಆಯ್ಕೆ ಮಾತ್ರ
_s = requests.Session()
_s.headers.update(UA)


def get(url: str, params: dict) -> dict:
    for i in range(3):
        try:
            r = _s.get(url, params={**params, "format": "json", "formatversion": 2}, timeout=20)
            if r.status_code == 200:
                return r.json()
        except (requests.RequestException, ValueError):
            pass
        time.sleep(1 + i)
    return {}


def clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def norm(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1}


def candidates(story: dict) -> list[str]:
    """ಇಂಗ್ಲಿಷ್ ತಲೆಬರಹಗಳಿಂದ ವ್ಯಕ್ತಿ/ಸ್ಥಳದ ಹೆಸರು; ಮಾದರಿ ಸೂಚಿಸಿದ wiki ಹೆಸರು ಮೊದಲು."""
    out: list[str] = []
    if story.get("wiki"):
        out.append(story["wiki"].strip())
    rank: dict[str, tuple] = {}
    for ti, title in enumerate(story.get("en", [])[:3]):
        title = re.sub(r"[‘’“”\"]|'(?=\s|$)|(?<=\s)'|^'", " ", title).replace("’", "'")
        for m in re.finditer(r"(?:[A-Z][\w'.&-]*\.?)(?:\s+(?:[A-Z][\w'.&-]*\.?|of|de|and))*", title):
            p = re.sub(r"'s$", "", m.group(0).strip(" .,:;-")).strip()
            p = re.sub(r"\s+(of|de|and)$", "", p)
            words = p.split()
            while words and words[0].lower() in STOP:
                words = words[1:]
            p = " ".join(words)
            if len(p) < 3 or p.lower() in STOP:
                continue
            if p not in out:
                out.append(p)
                rank[p] = (ti, p.lower() in GENERIC, -len(p.split()), -len(p))
    # ಉದ್ದದ ಹೆಸರು (ಪೂರ್ಣ ಹೆಸರು) ಮೊದಲು, 'ಇಂಡಿಯಾ' ಕೊನೆಗೆ
    first = out[:1] if story.get("wiki") else []
    rest = sorted(out[len(first):], key=lambda p: rank.get(p, (9,)))
    return (first + rest)[:5]


def good_title(title: str, hint: bool) -> bool:
    """ಸ್ಪಷ್ಟ ವ್ಯಕ್ತಿ, ಸಂಸ್ಥೆ, ಕಟ್ಟಡ, ನಗರದ ಹೆಸರು ಮಾತ್ರ (ಸಾಮಾನ್ಯ ಪದ ಬೇಡ)."""
    t = re.sub(r"\s*\(.*?\)", "", title).strip()
    if not re.match(r"[A-Z0-9]", t):
        return False
    words = t.split()
    if words[-1].lower() in {"sea", "ocean", "river", "gulf", "bay", "strait", "mountains", "desert", "lake"}:
        return False
    if any(w[0].islower() and w.lower() not in SMALL for w in words):
        return False  # "Supreme court", "Free trade agreements of India"
    return hint or len(words) >= 2  # ಒಂದೇ ಪದದ ಪುಟ ಮಾದರಿ ಸೂಚಿಸಿದರೆ ಮಾತ್ರ


def _name_words(s: str) -> set[str]:
    # ಆದ್ಯಕ್ಷರಗಳು (H. D., B. S., HD) ಬಿಟ್ಟು ಹೆಸರಿನ ಪದಗಳು
    return {w for w in norm(re.sub(r"\s*\(.*?\)", "", s)) if len(w) > 2}


# ವ್ಯಕ್ತಿಯ ಹುದ್ದೆ/ಕ್ಷೇತ್ರ: ಸುದ್ದಿಯ ಪಾತ್ರ ಮತ್ತು ವಿಕಿಪೀಡಿಯಾ ವಿವರಣೆ ಒಂದೇ ವರ್ಗದಲ್ಲಿರಬೇಕು
# (ಐಪಿಎಸ್ ಅಧಿಕಾರಿ ಅಜಿತ್ ಕುಮಾರ್ ≠ ನಟ ಅಜಿತ್ ಕುಮಾರ್)
ROLES = {
    "politics": (r"politician|minister|\bmla\b|\bmp\b|member of (the )?(parliament|legislative)|legislator|senator|"
                 r"congressman|lawmaker|president|prime minister|chief minister|governor|head of state|leader of|"
                 r"supreme leader|chancellor|party leader|opposition leader|speaker|mayor|monarch|king|queen|emperor|"
                 r"ಸಚಿವ|ಶಾಸಕ|ಸಂಸದ|ಮುಖ್ಯಮಂತ್ರಿ|ಪ್ರಧಾನಿ|ಪ್ರಧಾನ ?ಮಂತ್ರಿ|ಮಂತ್ರಿ|ರಾಷ್ಟ್ರಪತಿ|ಅಧ್ಯಕ್ಷ|ರಾಜಕಾರಣಿ|ರಾಜ್ಯಪಾಲ|ಸ್ಪೀಕರ್|ಸಭಾಧ್ಯಕ್ಷ|ಮೇಯರ್|ನಾಯಕ"),
    "civil": (r"\bias\b|\bips\b|\bifs\b|civil servant|bureaucrat|administrator|police officer|police chief|"
              r"director general of police|\bdgp\b|commissioner|collector|secretary|diplomat|ambassador|"
              r"ಐಎಎಸ್|ಐಪಿಎಸ್|ಐಎಫ್‌?ಎಸ್|ಅಧಿಕಾರಿ|ಜಿಲ್ಲಾಧಿಕಾರಿ|ಆಯುಕ್ತ|ಕಾರ್ಯದರ್ಶಿ|ಡಿಜಿಪಿ|ರಾಯಭಾರಿ|ಪೊಲೀಸ್ ವರಿಷ್ಠ"),
    "film": (r"actor|actress|film|cinema|director|producer|singer|musician|composer|playback|television|"
             r"ನಟ|ನಟಿ|ಸಿನಿಮಾ|ಚಿತ್ರನಟ|ನಿರ್ದೇಶಕ|ನಿರ್ಮಾಪಕ|ಗಾಯಕ|ಗಾಯಕಿ|ಸಂಗೀತ"),
    "sport": (r"cricketer|cricket|footballer|football|player|athlete|tennis|badminton|hockey|boxer|wrestler|"
              r"chess|grandmaster|olympi|sprinter|coach|batter|batsman|bowler|captain|\btest\b|\bodi\b|t20|pacer|spinner|"
              r"ಕ್ರಿಕೆಟ್|ಆಟಗಾರ|ವೇಗಿ|ಸ್ಪಿನ್ನರ್|ಟೆಸ್ಟ್|ಏಕದಿನ|ಟಿ20|ಪಂದ್ಯ|ಆಟಗಾರ್ತಿ|ಬ್ಯಾಟರ್|ಬೌಲರ್|ಕ್ರೀಡಾಪಟು|ನಾಯಕತ್ವ|ಕೋಚ್|ತರಬೇತುದಾರ|ಚೆಸ್|ಒಲಿಂಪಿಕ್"),
    "law": (r"judge|justice|lawyer|advocate|attorney|jurist|ನ್ಯಾಯಮೂರ್ತಿ|ನ್ಯಾಯಾಧೀಶ|ವಕೀಲ"),
    "business": (r"businessm|businessw|business executive|industrialist|entrepreneur|\bceo\b|chairman|chairperson|"
                 r"founder|investor|banker|ಉದ್ಯಮಿ|ಸಿಇಒ|ಸ್ಥಾಪಕ|ಬ್ಯಾಂಕರ್|ಹೂಡಿಕೆದಾರ"),
    "military": (r"army|navy|naval|air force|general\b|commander|military|soldier|ಸೇನೆ|ಸೇನಾ|ಯೋಧ|ಜನರಲ್|ನೌಕಾಪಡೆ|ವಾಯುಪಡೆ"),
    "religion": (r"spiritual|guru|priest|pope|cleric|seer|swami|monk|religious|ಸ್ವಾಮೀಜಿ|ಮಠಾಧೀಶ|ಗುರು|ಅರ್ಚಕ|ಪೋಪ್"),
    "writing": (r"writer|author|poet|novelist|journalist|editor|ಲೇಖಕ|ಕವಿ|ಸಾಹಿತಿ|ಪತ್ರಕರ್ತ|ಸಂಪಾದಕ"),
    "science": (r"scientist|physicist|economist|engineer|researcher|professor|academic|doctor|physician|"
                r"ವಿಜ್ಞಾನಿ|ಅರ್ಥಶಾಸ್ತ್ರಜ್ಞ|ಎಂಜಿನಿಯರ್|ಪ್ರಾಧ್ಯಾಪಕ|ವೈದ್ಯ"),
    "activism": (r"activist|social worker|campaigner|ಹೋರಾಟಗಾರ|ಸಾಮಾಜಿಕ ಕಾರ್ಯಕರ್ತ"),
}
_ROLE_RE = {k: re.compile(v, re.I) for k, v in ROLES.items()}


def role_set(text: str) -> set[str]:
    return {k for k, r in _ROLE_RE.items() if r.search(text or "")}


def story_roles(story: dict, name: str) -> set[str]:
    """ಸುದ್ದಿ ಆ ವ್ಯಕ್ತಿಗೆ ಕೊಟ್ಟ ಹುದ್ದೆ/ಕ್ಷೇತ್ರ. ಮಾದರಿ ಕೊಟ್ಟ role ಮೊದಲು, ಇಲ್ಲದಿದ್ದರೆ ಇಂಗ್ಲಿಷ್ ತಲೆಬರಹದಲ್ಲಿ
    ಹೆಸರಿನ ಸುತ್ತಲಿನ ಪದಗಳು, ಅದೂ ಇಲ್ಲದಿದ್ದರೆ ಕನ್ನಡ ತಲೆಬರಹ ಮತ್ತು ಮೊದಲ ಪ್ಯಾರಾ."""
    if (story.get("role") or "").strip():
        return role_set(story["role"])
    last = [w for w in re.findall(r"[a-z]+", name.lower()) if len(w) > 2]
    near = set()
    for h in story.get("en", [])[:3]:
        words = re.findall(r"[\w'.&-]+", h)
        for i, w in enumerate(words):
            if last and re.sub(r"'s$|[.']", "", w.lower()) in last:
                near |= role_set(" ".join(words[max(0, i - 6):i + 4]))
    if near:
        return near
    body = story.get("body") or story.get("what") or []
    first = body[0] if isinstance(body, list) and body else ""
    return role_set(" ".join([story.get("t", ""), story.get("sub", ""), first[:600]]))


def _w_eq(a: str, b: str) -> bool:
    # Eshwar = Eshwara, Siddaramaiah = Siddaramaih ಇಂಥ ಕಾಗುಣಿತ ವ್ಯತ್ಯಾಸ
    return a == b or (min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a)) and abs(len(a) - len(b)) <= 2)


def _sub(a: set[str], b: set[str]) -> bool:
    return all(any(_w_eq(x, y) for y in b) for x in a)


def same_person(query: str, title: str, ctx: set[str] | None = None) -> bool:
    """ಅಡ್ಡಹೆಸರು ಒಂದೇ ಆದರೆ ಸಾಲದು: ಮೊದಲ ಹೆಸರೂ ಹೊಂದಬೇಕು (ಈಶ್ವರ ಖಂಡ್ರೆ ≠ ಸಾಗರ್ ಖಂಡ್ರೆ)."""
    q, t = _name_words(query), _name_words(title)
    if not t:
        return False
    if (_sub(q, t) and _sub(t, q)) or (len(q) >= 2 and _sub(q, t)) or (len(t) >= 2 and _sub(t, q)):
        return True
    # ತಲೆಬರಹದಲ್ಲೇ ಪೂರ್ಣ ಹೆಸರು ಇದ್ದರೆ (Kim Jong Un)
    return bool(ctx) and len(t) >= 2 and _sub(t, {w for w in ctx if len(w) > 2})


def wiki_page(q: str, ctx: set[str], hint: bool = False, story: dict | None = None) -> tuple[str, str] | None:
    """ಹುಡುಕಾಟದ ಮೊದಲ ವಿಕಿಪೀಡಿಯಾ ಪುಟ ಮತ್ತು ಅದರ ಮುಖ್ಯ ಚಿತ್ರದ ಕಡತ ಹೆಸರು, ಹೆಸರು ಹೊಂದಿದರೆ ಮಾತ್ರ."""
    d = get(WIKI, {"action": "query", "generator": "search", "gsrsearch": q, "gsrlimit": 3,
                   "prop": "pageimages|pageprops|description", "piprop": "name", "ppprop": "disambiguation",
                   "redirects": 1})
    pages = sorted((d.get("query") or {}).get("pages", []), key=lambda p: p.get("index", 99))
    qw = norm(q)
    for p in pages:
        if "disambiguation" in (p.get("pageprops") or {}) or not p.get("pageimage"):
            continue
        desc = p.get("description", "")
        dbg("ಪುಟ:", q, "→", p["title"], "|", desc, "|", p.get("pageimage"))
        if not good_title(p["title"], hint) or BAD_DESC.search(desc) or BAD_KIND.search(desc) \
                or (not hint and CITY_DESC.search(desc)):
            continue
        tw = norm(re.sub(r"\s*\(.*?\)", "", p["title"]))
        # ವ್ಯಕ್ತಿಯ ಪುಟವಾದರೆ ಪೂರ್ಣ ಹೆಸರು ಹೊಂದಬೇಕು: ಅಡ್ಡಹೆಸರು ಮಾತ್ರ ಹೊಂದಿದರೆ ಸಾಲದು
        # (ಈಶ್ವರ ಖಂಡ್ರೆ ಬದಲು ಮಗ ಸಾಗರ್ ಖಂಡ್ರೆ ಬರಬಾರದು; ವಂಶಾಡಳಿತ ರಾಜಕೀಯದಲ್ಲಿ ಇದು ಸಾಮಾನ್ಯ)
        person = bool(PERSON_DESC.search(desc))
        if person and not same_person(q, p["title"], ctx):
            dbg("ಬೇರೆ ವ್ಯಕ್ತಿ (ಹೆಸರು ಪೂರ್ತಿ ಹೊಂದುತ್ತಿಲ್ಲ):", q, "→", p["title"])
            continue
        if person:
            sr, dr = story_roles(story or {}, q), role_set(desc)
            if not sr or not dr or not (sr & dr):
                dbg("ಹುದ್ದೆ ಹೊಂದುತ್ತಿಲ್ಲ:", q, "→", p["title"], "| ಸುದ್ದಿ:", sorted(sr), "| ವಿಕಿ:", sorted(dr))
                if hint:
                    return NO_PHOTO  # ಮುಖ್ಯ ವ್ಯಕ್ತಿಯ ಪುಟ ಒಪ್ಪಿಗೆಯಾಗದಿದ್ದರೆ ಬೇರೆ ಚಿತ್ರ (ಕ್ರೀಡಾಂಗಣ, ಇನ್ನೊಬ್ಬರು) ಬೇಡ
                continue
            # ಮಾದರಿ ಸೂಚಿಸಿದ ಮುಖ್ಯ ವ್ಯಕ್ತಿಯಲ್ಲದ ಇನ್ನೊಬ್ಬ ವ್ಯಕ್ತಿಯ ಫೋಟೋ ಬೇಡ (ಸ್ಮಿತ್ ಸುದ್ದಿಗೆ ಬಾರ್ಡರ್ ಫೋಟೋ)
            main = (story or {}).get("wiki", "").strip()
            if main and not hint and not same_person(main, p["title"]):
                dbg("ಮುಖ್ಯ ವ್ಯಕ್ತಿಯಲ್ಲ:", p["title"], "| ಮುಖ್ಯ:", main)
                continue
            # ಅದೇ ಹೆಸರಿನ ಇನ್ನೊಬ್ಬ ವ್ಯಕ್ತಿಯೂ ಹುಡುಕಾಟದಲ್ಲಿದ್ದರೆ ಸಂಶಯ: ಫೋಟೋ ಬೇಡ
            twins = [o for o in pages if o is not p and PERSON_DESC.search(o.get("description", ""))
                     and not re.search(r"\b(of|history|trial|resignation|death|assassination|presidency|premiership|"
                                       r"career|family|list|government|ministry|cabinet)\b", o["title"], re.I)
                     and same_person(q, o["title"], ctx) and (sr & role_set(o.get("description", "")))]
            if twins:
                dbg("ಒಂದೇ ಹೆಸರಿನ ಇಬ್ಬರು:", p["title"], "/", twins[0]["title"])
                return NO_PHOTO
        # ಪುಟದ ಹೆಸರಿನ ಪದಗಳು ಹುಡುಕಿದ ಹೆಸರಿನಲ್ಲಿ ಅಥವಾ ತಲೆಬರಹದಲ್ಲಿ ಇರಬೇಕು (ತಪ್ಪು ವ್ಯಕ್ತಿ ಬರದಂತೆ)
        # ಮಾದರಿ ಸೂಚಿಸಿದ ಹೆಸರಾದರೆ ಅರ್ಧಕ್ಕಿಂತ ಹೆಚ್ಚು ಪದ ಹೊಂದಿದರೆ ಸಾಕು
        if tw and ((tw <= (qw | ctx) and (tw & qw)) or (hint and len(tw & qw) * 2 >= len(qw) >= 2)):
            return p["title"], p["pageimage"]
    return None


DEBUG = os.environ.get("PHOTOS_DEBUG") == "1"
NO_PHOTO = ("", "")  # ಸಂಶಯ: ಈ ಸುದ್ದಿಗೆ ಫೋಟೋ ಬೇಡ


def dbg(*a):
    if DEBUG:
        print("    ·", *a)


def commons_info(fname: str) -> dict | None:
    if BAD_FILE.search(fname):
        dbg("ಕಡತ ಹೆಸರು ಬೇಡ:", fname)
        return None
    d = get(COMMONS, {"action": "query", "titles": "File:" + fname, "prop": "imageinfo",
                      "iiprop": "url|extmetadata|mime", "iiurlwidth": 960})
    pages = (d.get("query") or {}).get("pages", [])
    if not pages or pages[0].get("missing") or not pages[0].get("imageinfo"):
        dbg("ಕಾಮನ್ಸ್‌ನಲ್ಲಿ ಇಲ್ಲ:", fname)
        return None  # ಕಾಮನ್ಸ್‌ನಲ್ಲಿ ಇಲ್ಲ (ವಿಕಿಪೀಡಿಯಾದ ನ್ಯಾಯಬಳಕೆ ಚಿತ್ರ): ಬಳಸುವಂತಿಲ್ಲ
    ii = pages[0]["imageinfo"][0]
    md = ii.get("extmetadata") or {}
    lic = clean((md.get("LicenseShortName") or {}).get("value", ""))
    if not lic or not OK_LIC.search(lic) or BAD_LIC.search(lic):
        dbg("ಪರವಾನಗಿ ಸರಿಯಿಲ್ಲ:", fname, lic)
        return None
    if "image/" not in ii.get("mime", "image/"):
        return None
    artist = clean((md.get("Artist") or {}).get("value", "")) or clean((md.get("Credit") or {}).get("value", ""))
    artist = artist[:80] or "ಅಜ್ಞಾತ"
    return {"u": ii.get("thumburl") or ii["url"], "by": artist, "lic": lic,
            "page": ii.get("descriptionurl", ""), "w": ii.get("thumbwidth"), "h": ii.get("thumbheight")}


def find_photo(story: dict) -> dict | None:
    ctx = set()
    for t in story.get("en", [])[:3]:
        ctx |= norm(t)
    if story.get("wiki"):
        ctx |= norm(story["wiki"])
    tried = set()
    hint = (story.get("wiki") or "").strip()
    for q in candidates(story):
        hit = wiki_page(q, ctx, hint=bool(hint) and q == hint, story=story)
        if hit == NO_PHOTO:
            return None
        if not hit or hit[1] in tried:
            continue
        tried.add(hit[1])
        info = commons_info(hit[1])
        if info:
            info["of"] = hit[0]
            return info
    return None


def add_photos(items: list[dict], limit: int = 200) -> int:
    """ಚಿತ್ರ ಇಲ್ಲದ, ಇನ್ನೂ ಪ್ರಯತ್ನಿಸದ ಸುದ್ದಿಗಳಿಗೆ ಚಿತ್ರ ಸೇರಿಸುತ್ತದೆ. ಸೇರಿಸಿದ ಸಂಖ್ಯೆ ಹಿಂದಿರುಗಿಸುತ್ತದೆ."""
    n = 0
    for s in items[:limit]:
        if s.get("img") or s.get("img_tried"):
            continue
        try:
            info = find_photo(s)
        except Exception as e:  # ಚಿತ್ರ ಸಿಗದಿದ್ದರೆ ಸುದ್ದಿ ನಿಲ್ಲಬಾರದು
            print(f"  ! ಚಿತ್ರ ಹುಡುಕಲು ಆಗಲಿಲ್ಲ: {e}")
            continue
        if info:
            s["img"] = info
            n += 1
            print(f"  ಚಿತ್ರ: {s['t'][:40]} → {info['of']} ({info['lic']})")
        else:
            s["img_tried"] = 1
    return n


def _run(path: Path, key: str) -> int:
    if not path.exists():
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    redo = os.environ.get("PHOTOS_REDO", "").lower()
    before = {}
    if redo in ("yes", "y", "1", "true", "all"):
        for x in data.get(key, []):
            x.pop("img_tried", None)
            if redo == "all" and x.get("img"):
                before[x.get("id")] = x.pop("img").get("of")
    n = add_photos(data.get(key, []))
    for x in data.get(key, []):
        if x.get("id") in before and (x.get("img") or {}).get("of") != before[x["id"]]:
            print(f"  ಬದಲಾಯಿತು: {x['t'][:50]} | {before[x['id']]} → {(x.get('img') or {}).get('of', 'ತಲೆಬರಹದ ಕಾರ್ಡ್')}")
    if n or any(x.get("img_tried") for x in data.get(key, [])):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return n


if __name__ == "__main__":
    a = _run(NEWS_FILE, "stories")
    b = _run(PKG_FILE, "packages")
    total = len(json.loads(NEWS_FILE.read_text(encoding="utf-8"))["stories"])
    have = sum(1 for s in json.loads(NEWS_FILE.read_text(encoding="utf-8"))["stories"] if s.get("img"))
    print(f"ಹೊಸ ಚಿತ್ರ: ಸುದ್ದಿ {a}, ಪ್ಯಾಕೇಜ್ {b} | ಒಟ್ಟು {total} ಸುದ್ದಿಗಳಲ್ಲಿ {have} ಸುದ್ದಿಗೆ ಚಿತ್ರ ಇದೆ")
