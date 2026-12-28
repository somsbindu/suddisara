"""ಪ್ರತಿ ಸುದ್ದಿಗೆ ಹ್ಯಾಶ್‌ಟ್ಯಾಗ್ (tags) ಮತ್ತು ಚಿಕ್ಕ ಇಂಗ್ಲಿಷ್ ಸಾರಾಂಶ (ens).
ಹೊಸ ಸುದ್ದಿಗೆ ಬರಹಗಾರನೇ ಅದೇ ಕರೆಯಲ್ಲಿ ಕೊಡುತ್ತಾನೆ; ಇಲ್ಲದವಕ್ಕೆ (ಮೇಲ್ ಸುದ್ದಿ, ಸುದ್ದಿ ಸಮಗ್ರ, ಹಳೆಯ ಸುದ್ದಿ)
ಇಲ್ಲಿ ಒಂದೇ ಕರೆಯಲ್ಲಿ ಹಲವು ಸುದ್ದಿಗಳಿಗೆ ಒಟ್ಟಿಗೆ ತುಂಬಲಾಗುತ್ತದೆ. ಸುದ್ದಿಯ ಕನ್ನಡ ಪಠ್ಯ ಬದಲಾಗುವುದಿಲ್ಲ.
ನೇರವಾಗಿ ಓಡಿಸಿದರೆ: news.json ಮತ್ತು samagra.json ನಲ್ಲಿ ಇಲ್ಲದವಕ್ಕೆಲ್ಲ ತುಂಬುತ್ತದೆ."""
import json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import update_news as u

TAG_RULE = "tags: 4 to 6 hashtags for this report, without the # sign and without spaces. Mainly English: first 3 or 4 English tags in CamelCase or their usual spelling (e.g. Karnataka, Bengaluru, ISRO, DKShivakumar, Mekedatu, Cuba, GST), most specific first (main person or organisation, place, topic); then 1 or 2 Kannada tags only where a natural Kannada tag for this report's own subject exists (never ಕನ್ನಡ, and ಕರ್ನಾಟಕ only for Karnataka news); if none fits, give none (e.g. ಕರ್ನಾಟಕ, ಮೇಕೆದಾಟು, ಬೆಂಗಳೂರು). No generic tags such as News, Breaking or ಸುದ್ದಿ. English numerals only."
ENS_RULE = (
    "ens: a plain English summary of the report in 2 or 3 short sentences (at most 60 words), for a reader who does not "
    "read Kannada. Use only facts that are in the report; no new facts, no opinion. Spell names as in English sources."
)

_BAD = re.compile(r"[\s#.,;:!?'\"“”‘’()\[\]{}/\\|<>@&*+=~`^%$–—_-]+")
_GENERIC = {"ಸುದ್ದಿ", "ಬ್ರೇಕಿಂಗ್", "news", "breaking", "ಸುದ್ದಿಸಾರ", "suddisara"}


def clean_tags(tags) -> list[str]:
    out, seen = [], set()
    for t in tags or []:
        t = _BAD.sub("", str(t))
        t = t.translate(str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789"))
        t = u.fix_terms(u.fix_zwnj(t))
        if not t or len(t) > 32 or t.lower() in _GENERIC or t.lower() in seen:
            continue
        if re.search(r"[A-Za-z]", t) and re.search(r"[\u0C80-\u0CFF]", t):
            continue  # ಕನ್ನಡ-ಇಂಗ್ಲಿಷ್ ಬೆರಕೆ ಬೇಡ
        if u.script_problem(t):
            continue
        seen.add(t.lower())
        out.append(t)
    kn = [x for x in out if re.search(r"[\u0C80-\u0CFF]", x)]
    en = [x for x in out if x not in kn]
    return en[:5] + kn[:2]  # ಇಂಗ್ಲಿಷ್ ಮೊದಲು, ಕನ್ನಡ ಆಮೇಲೆ


def clean_ens(s) -> str:
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if not s or re.search(r"[^\x00-\x7F₹€£°–—‘’“”…]", s):
        return ""  # ಇಂಗ್ಲಿಷ್ ಅಲ್ಲದ ಅಕ್ಷರ ಇದ್ದರೆ ಬಿಡಿ
    return s[:600]


def apply(story: dict, res: dict) -> None:
    t = clean_tags(res.get("tags"))
    if len(t) >= 2:
        story["tags"] = t
    e = clean_ens(res.get("ens"))
    if e:
        story["ens"] = e


SYSTEM = f"""You help ಸುದ್ದಿಸಾರ, a Kannada news agency site. For each Kannada report given, return hashtags and a short English summary.
- {TAG_RULE}
- {ENS_RULE}
- Do not change or judge the report. Return one item per report, with the same id."""

SCHEMA = {
    "type": "object",
    "properties": {"items": {"type": "array", "items": {
        "type": "object",
        "properties": {"id": {"type": "string"}, "tags": {"type": "array", "items": {"type": "string"}}, "ens": {"type": "string"}},
        "required": ["id", "tags", "ens"], "additionalProperties": False}}},
    "required": ["items"], "additionalProperties": False,
}


def _text(s: dict) -> str:
    parts = [s.get("sub") or ""]
    for k in ("body", "what", "background", "why", "next"):
        v = s.get(k)
        if isinstance(v, list):
            parts += [x for x in v if isinstance(x, str)]
        elif isinstance(v, str):
            parts.append(v)
    txt = " ".join(p.replace("## ", "") for p in parts if p)
    return txt[:1800]


def fill(items: list[dict], batch: int = 8, limit: int = 400) -> int:
    """tags ಅಥವಾ ens ಇಲ್ಲದ ಸುದ್ದಿಗಳಿಗೆ ತುಂಬುತ್ತದೆ. ಎಷ್ಟು ತುಂಬಿತು ಎಂದು ಹಿಂದಿರುಗಿಸುತ್ತದೆ. ದೋಷವಾದರೆ ಸುದ್ದಿ ಹಾಗೆಯೇ."""
    todo = [s for s in items if not s.get("tags") or not s.get("ens")][:limit]
    done = 0
    for i in range(0, len(todo), batch):
        chunk = todo[i:i + batch]
        user = "\n\n".join(f"id: {s['id']}\nheadline: {s['t']}\nreport: {_text(s)}" for s in chunk)
        try:
            res = u.ask_claude(SYSTEM, user, SCHEMA, max_tokens=3000)
        except Exception as e:
            print("  ! ಟ್ಯಾಗ್ ಕರೆ ವಿಫಲ:", type(e).__name__)
            continue
        by = {x.get("id"): x for x in (res or {}).get("items", []) if isinstance(x, dict)}
        if os.environ.get("TAGS_DEBUG"):
            print("  ~ ಮಾದರಿ ಉತ್ತರ:", json.dumps(res, ensure_ascii=False)[:1500])
        for s in chunk:
            r = by.get(s["id"])
            if r:
                before = (bool(s.get("tags")), bool(s.get("ens")))
                apply(s, {"tags": s.get("tags") or r.get("tags"), "ens": s.get("ens") or r.get("ens")})
                if (bool(s.get("tags")), bool(s.get("ens"))) != before:
                    done += 1
    return done


def main() -> int:
    news = u.load_json(u.NEWS_FILE, {"stories": []})
    n = fill(news["stories"])
    if n:
        u.save_json(u.NEWS_FILE, news)
    pk_file = ROOT / "docs" / "samagra.json"
    pk = u.load_json(pk_file, {"packages": []})
    m = fill(pk.get("packages", []), batch=3)
    if m:
        u.save_json(pk_file, pk)
    left = sum(1 for s in news["stories"] if not s.get("tags") or not s.get("ens"))
    print(f"ಟ್ಯಾಗ್/ಇಂಗ್ಲಿಷ್ ಸಾರಾಂಶ: ಸುದ್ದಿ {n}, ಸಮಗ್ರ {m} ತುಂಬಿದೆ; ಇನ್ನೂ ಬಾಕಿ {left}")
    print(f"ಟೋಕನ್: in {u.usage_total['in']}, out {u.usage_total['out']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
