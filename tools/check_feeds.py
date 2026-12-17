"""ಹೊಸ ಸುದ್ದಿ ಮೂಲಗಳನ್ನು ಪರೀಕ್ಷಿಸುತ್ತದೆ (ಉಚಿತ: ಯಾವುದೇ ಎಐ ಕರೆ ಇಲ್ಲ).
ಪ್ರತಿ RSS ವಿಳಾಸಕ್ಕೆ: ಸಿಕ್ಕಿತೇ, ಎಷ್ಟು ಸುದ್ದಿ, ಹೊಸದು ಯಾವಾಗ, ಮೊದಲ ಲೇಖನದ ಪಠ್ಯ ಎಷ್ಟು ಉದ್ದ.
ಫಲಿತಾಂಶ state/feed_check.json ನಲ್ಲಿ."""
import json, sys, time
from datetime import datetime, timezone
from pathlib import Path
import feedparser, requests, trafilatura

UA = "Mozilla/5.0 (compatible; SuddisaraBot/1.0; personal non-commercial news reader)"
urls = [u.strip() for u in Path(sys.argv[1]).read_text().splitlines() if u.strip() and not u.startswith("#")]
out = []
for u in urls:
    row = {"url": u}
    try:
        r = requests.get(u, headers={"User-Agent": UA}, timeout=25)
        row["status"] = r.status_code
        row["type"] = r.headers.get("content-type", "")[:60]
        p = feedparser.parse(r.content)
        row["items"] = len(p.entries)
        row["raw_head"] = r.text[:4000]
        import re as _re
        stamps = sorted(m for e in p.entries for m in _re.findall(r"(20\d{12})/?$", e.get("link", "")))
        row["link_stamps"] = [stamps[0], stamps[-1]] if stamps else None
        if p.entries:
            e = p.entries[0]
            row["first_title"] = (e.get("title") or "")[:120]
            row["first_link"] = (e.get("link") or "")[:200]
            ts = e.get("published_parsed") or e.get("updated_parsed")
            row["summary_words"] = len((e.get("summary") or "").split())
            row["summary_sample"] = (e.get("summary") or "")[:300]
            row["entry_keys"] = sorted(e.keys())
            row["newest"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", ts) if ts else None
            if row["first_link"]:
                try:
                    a = requests.get(row["first_link"], headers={"User-Agent": UA}, timeout=25)
                    txt = trafilatura.extract(a.text) or ""
                    row["article_status"] = a.status_code
                    row["article_words"] = len(txt.split())
                except Exception as ex:
                    row["article_error"] = str(ex)[:120]
    except Exception as ex:
        row["error"] = str(ex)[:160]
    print(json.dumps(row, ensure_ascii=False))
    out.append(row)
Path("state").mkdir(exist_ok=True)
Path("state/feed_check.json").write_text(json.dumps(
    {"at": datetime.now(timezone.utc).isoformat(), "results": out}, ensure_ascii=False, indent=1))
