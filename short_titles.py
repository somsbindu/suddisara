"""ಈಗಿರುವ ತಾನಾಗಿ ಬರೆದ ಸುದ್ದಿಗಳ ತಲೆಬರಹವನ್ನು ಸುಮಾರು 4 ಪದಕ್ಕೆ ಇಳಿಸುವುದು (ಸಂಪಾದಕರ ನಿಯಮ, Dec 29).
ಸಂಪಾದಕರೇ ಬರೆದ ಸುದ್ದಿಗಳು (own:true, -mail/-nav/-somu) ಬದಲಾಗುವುದಿಲ್ಲ. ಹಳೆಯ ತಲೆಬರಹ t_long ನಲ್ಲಿ ಉಳಿಯುತ್ತದೆ."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import update_news as u

MINE = re.compile(r"-(mail|nav|somu)\d+$")
SYSTEM = (
    "You shorten Kannada news headlines for a Kannada news site. For each item you get its id, the current headline "
    "and a one-line summary. Write a new headline of about 4 Kannada words (3 to 5 words, never more than 6). "
    "It must be a headline phrase, not a sentence: end on a noun where you can (ಖಂಡನೆ, ಅನುಮೋದನೆ, ಜಾರಿ, ರದ್ದು, ಗೆಲುವು, "
    "ಏರಿಕೆ, ಬಂಧನ, ಸಾವು) rather than a verb like ಮಾಡಿದರು/ಆಗಿದೆ/ನೀಡಿದ; no colon, semicolon, quotation marks, question mark "
    "or full stop; no second clause. Keep the main fact and the main name or place; do not add any fact that is not in "
    "the current headline or summary. English numerals only. A bill passed is ಅನುಮೋದನೆ (never ಉತ್ತೀರ್ಣ); reservation is "
    "ಮೀಸಲಾತಿ (never ಆರಕ್ಷಣ); members of a foreign parliament are ಸಂಸದರು (never ಶಾಸಕರು); precision strike is ನಿಖರ ದಾಳಿ. "
    "Put a zero-width non-joiner between a word ending in ್ and a case ending (ಜಿಎಸ್‌ಟಿ, ಇಂಗ್ಲೆಂಡ್‌ನಲ್ಲಿ). "
    "Examples: ಕ್ಯೂಬಾ ದಾಳಿಗೆ ಗುಟೆರಸ್ ಖಂಡನೆ / ರಾಜ್ಯಸಭೆಯಲ್ಲಿ ಜಿಎಸ್‌ಟಿ ಮಸೂದೆ ಅನುಮೋದನೆ / ಚೀನಾದಲ್ಲಿ ಎಐ ಕಾನೂನು ಜಾರಿ. "
    "Return every id given, once."
)
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["items"],
          "properties": {"items": {"type": "array", "items": {
              "type": "object", "additionalProperties": False, "required": ["id", "t"],
              "properties": {"id": {"type": "string"}, "t": {"type": "string"}}}}}}


def clean(t: str) -> str:
    t = t.strip().strip('"“”‘’\'').rstrip(".।")
    t = t.translate(str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789"))
    return u.fix_terms(u.fix_zwnj(re.sub(r"\s+", " ", t)))


def main():
    p = ROOT / "docs" / "news.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    stories = data["stories"] if isinstance(data, dict) else data
    todo = [s for s in stories if not s.get("own") and not MINE.search(s["id"])
            and "t_long" not in s and len(s["t"].split()) > 5]
    print(f"ಚಿಕ್ಕದು ಮಾಡಬೇಕಾದ ತಲೆಬರಹಗಳು: {len(todo)}")
    done = 0
    for i in range(0, len(todo), 25):
        batch = todo[i:i + 25]
        lines = []
        for s in batch:
            summ = (s.get("sub") or (s.get("pts") or [""])[0] or (s.get("body") or [""])[0])[:220]
            lines.append(f"id: {s['id']}\nheadline: {s['t']}\nsummary: {summ}")
        res = u.ask_claude(SYSTEM, "\n\n".join(lines), SCHEMA, max_tokens=6000)
        if not res:
            print("  ! ಕರೆ ವಿಫಲ; ಈ ಗುಂಪು ಬಿಡಲಾಗಿದೆ")
            continue
        got = {x["id"]: clean(x["t"]) for x in res.get("items", [])}
        for s in batch:
            t = got.get(s["id"], "")
            n = len(t.split())
            if not t or n < 2 or n > 6 or u.script_problem(t) or re.search(r"[:;?\"]", t):
                print(f"  - ಬಿಟ್ಟಿದೆ ({n} ಪದ): {s['t'][:50]} → {t!r}")
                continue
            print(f"  {s['t'][:70]}\n    → {t}")
            s["t_long"], s["t"] = s["t"], t
            done += 1
    p.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"ಬದಲಾದ ತಲೆಬರಹಗಳು: {done}")


if __name__ == "__main__":
    main()
