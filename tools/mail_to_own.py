"""ಸಂಪಾದಕರ ಗಂಟೆಯ ಮೇಲ್ (mail-inbox/*.md) -> preview/own/*.json (own_stories.py ಗೆ).
ಬಳಕೆ: python tools/mail_to_own.py <md> <out.json> <sec1,sec2,...> [hot ಸಂಖ್ಯೆಗಳು 1,3]"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import update_news as u

# ಮೇಲ್‌ನ ಸರಳ ಪಠ್ಯದಲ್ಲಿ ಪದದ ಮಧ್ಯೆ ಕಳೆದುಹೋದ ZWNJ (ಇಂಗ್ಲಿಷ್ ಪದಗಳು)
MID = {"ಎಚ್ಡಿಎಫ್ಸಿ": "ಎಚ್‌ಡಿಎಫ್‌ಸಿ", "ಬೀಚ್ನಲ್ಲಿ": "ಬೀಚ್‌ನಲ್ಲಿ", "ವಾಷಿಂಗ್ಟನ್ನ": "ವಾಷಿಂಗ್ಟನ್‌ನ", "ಬೋರ್ಹೋಲ್": "ಬೋರ್‌ಹೋಲ್", "ಎಸ್ಯುವಿ": "ಎಸ್‌ಯುವಿ", "ಎಕ್ಸ್ಪ್ರೆಸ್ವೇ": "ಎಕ್ಸ್‌ಪ್ರೆಸ್‌ವೇ", "ಎನ್ವಿಡಿಯಾ": "ಎನ್‌ವಿಡಿಯಾ",
       "ಇಂಟರ್ನ್ಯಾಷನಲ್": "ಇಂಟರ್‌ನ್ಯಾಷನಲ್", "ಸೂಪರ್ಫಿ": "ಸೂಪರ್‌ಫಿ", "ಆಸುಸ್ಟೆಕ್": "ಆಸುಸ್‌ಟೆಕ್", "ಆರ್ಬಿಐ": "ಆರ್‌ಬಿಐ",
       "ಡೀಪ್ಮೈಂಡ್": "ಡೀಪ್‌ಮೈಂಡ್", "ಎನ್ಡಿಆರ್ಎಫ್": "ಎನ್‌ಡಿಆರ್‌ಎಫ್", "ಎನ್ಆರ್ಇ": "ಎನ್‌ಆರ್‌ಇ", "ಪೋರ್ಟ್ಫೋಲಿಯೋ": "ಪೋರ್ಟ್‌ಫೋಲಿಯೋ",
       "ಇಂಡಸ್ಲಾ": "ಇಂಡಸ್‌ಲಾ", "ಸಿಟಿಜನ್ಶಿಪ್": "ಸಿಟಿಜನ್‌ಶಿಪ್", "ಸಾಫ್ಟ್ವೇರ್": "ಸಾಫ್ಟ್‌ವೇರ್", "ಆನ್ಶೋರ್": "ಆನ್‌ಶೋರ್",
       "ಎನ್ಎಸ್ಎ": "ಎನ್‌ಎಸ್‌ಎ", "ಎಐಸಿಸಿ": "ಎಐಸಿಸಿ", "ಎನ್ಒಸಿ": "ಎನ್‌ಒಸಿ", "ಎಲ್ಆ್ಯಂಡ್ಟಿ": "ಎಲ್‌ಆ್ಯಂಡ್‌ಟಿ", "ಎಲ್ಟಿಎನ್": "ಎಲ್‌ಟಿಎನ್",
       "ಡಿಎಸ್ಎಕ್ಸ್": "ಡಿಎಸ್‌ಎಕ್ಸ್", "ಹೈಪರ್ಲೂಪ್": "ಹೈಪರ್‌ಲೂಪ್", "ಮ್ಯಾಗ್ಲೆವ್": "ಮ್ಯಾಗ್ಲೆವ್", "ಆನ್ಲೈನ್": "ಆನ್‌ಲೈನ್", "ಪೋರ್ಟಲ್ನ": "ಪೋರ್ಟಲ್‌ನ"}
NAMES = {"newindianexpress": "The New Indian Express", "cnn": "CNN", "thehindu": "The Hindu", "aninews": "ANI", "cnn": "CNN", "defence24": "Defence24", "theguardian": "The Guardian",
         "business-standard": "Business Standard", "timesofindia": "Times of India", "ndtv": "NDTV", "news18": "News18",
         "deccanherald": "Deccan Herald", "indianexpress": "The Indian Express", "reuters": "Reuters", "economictimes": "The Economic Times", "larsentoubro": "L&T", "english": "NV"}
DL = {"ಬೆಂಗಳೂರು": "ಬೆಂಗಳೂರು", "ಮುಂಬೈ": "ಮುಂಬೈ"}


def fix(t: str) -> str:
    t = t.strip().replace("*", "")
    for a, b in MID.items():
        t = t.replace(a, b)
    return u.fix_terms(u.fix_zwnj(t))


def parse(md: str, secs: list[str], hot: set[int], stamp: str, day: str):
    parts = re.split(r"\n#### \d+\. ", md)[1:]
    out = []
    for n, (p, sec) in enumerate(zip(parts, secs), 1):
        lines = p.split("\n")
        txt = "\n".join(lines[1:])
        m = re.search(r"\nSources?: (.*)", txt)
        src_line = m.group(1) if m else ""
        txt = txt[:m.start()] if m else txt
        paras = [x.strip() for x in txt.strip().split("\n\n") if x.strip() and not x.startswith("===")]
        body, extra = [], []
        for i, x in enumerate(paras):
            mm = re.match(r"\*([^*]+):\*\s*(.*)", x, re.S)
            if mm and i > 0:
                extra += [{"h": fix(mm.group(1))}, {"p": fix(mm.group(2))}]
            elif extra:
                extra.append({"p": fix(x)})
            else:
                body.append(fix(x))
        pm = re.match(r"([^:/]+?)\s*(?:/[^:]*)?:", body[0]) if body else None
        place = pm.group(1).strip() if pm and len(pm.group(1)) <= 25 else ""
        links = []
        for seg in [s for s in src_line.split(" | ") if "https://" in s]:
            url = re.search(r"https://\S+", seg).group(0)
            host = re.search(r"https://(?:www\.)?([a-z0-9-]+)", url).group(1)
            links.append({"n": NAMES.get(host, host), "u": url, "t": ""})
        s = {"id": f"{stamp}-mail{n:02d}", "sec": sec, "at": f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}T{stamp[9:11]}:{stamp[11:13]}:00+05:30",
             "dl": f"{place}, {day}" if place else day, "t": fix(lines[0]), "body": body,
             "src": sorted({l["n"] for l in links}), "links": links}
        if extra: s["extra"] = extra
        if n in hot: s["hot"] = True
        out.append({"story": s, "replace": []})
    return out


if __name__ == "__main__":
    md, outp, secs = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
    hot = {int(x) for x in (sys.argv[4].split(",") if len(sys.argv) > 4 and sys.argv[4] else [])}
    stamp = re.search(r"(\d{4})-(\d{2})-(\d{2})-(\d{4})", md).groups()
    st = f"{stamp[0]}{stamp[1]}{stamp[2]}-{stamp[3]}"
    months = {"12": "ಡಿ", "01": "ಜ", "02": "ಫೆ", "03": "ಮಾ", "04": "ಏ", "05": "ಮೇ", "06": "ಜೂ", "07": "ಜು", "08": "ಆ", "09": "ಸೆ", "10": "ಅ", "11": "ನ"}
    day = f"{months[stamp[1]]}.{int(stamp[2])}"
    items = parse(Path(md).read_text(encoding="utf-8"), secs, hot, st, day)
    Path(outp).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    for it in items:
        s = it["story"]
        allt = [s["t"]] + s["body"] + [e.get("p", "") + e.get("h", "") for e in s.get("extra", [])]
        sus = sorted({w for t in allt for w in re.findall(r"[\u0C80-\u0CFF\u200c]+", t)
                      if re.search(r"್[ಕ-ಹ]", w.replace("\u200c", "")) and re.search(r"(ಫ್|ಸ್|ಟ್|ಪ್|ರ್|ನ್|ಡ್|ಕ್)[ಫಸಟಪರನಡಕಮವಶಲಯ]", w) and "\u200c" not in w})
        print(s["id"], s["sec"], s["dl"], "|", s["t"][:70], "| hot" if s.get("hot") else "")
        print("   ಪರಿಶೀಲಿಸಿ:", sus[:30])
