"""ಸುದ್ದಿ ಸಮಗ್ರ ಪ್ಯಾಕೇಜ್‌ಗೆ ಗಾಮಾ ಕಾರ್ಡ್‌ಗಳು. ಕೀ: GAMMA_KEY (ರಹಸ್ಯ SWARAS).
MODE=themes: ಥೀಮ್ ಪಟ್ಟಿ ಮಾತ್ರ (ಖರ್ಚಿಲ್ಲ). MODE=make: SPEC ಕಡತದ ಪ್ರತಿ ಕಾರ್ಡ್‌ಗೆ THEMES ಪಟ್ಟಿಯ ಪ್ರತಿ ಥೀಮ್‌ನಲ್ಲಿ ಒಂದು ಚಿತ್ರ.
ಚಿತ್ರಗಳು preview/pkgcards/ ಗೆ. ಸೈಟ್ ಬದಲಾಗುವುದಿಲ್ಲ. MAX_CREDITS ಮೀರಿದರೆ ನಿಲ್ಲುತ್ತದೆ."""
import io, json, os, sys, time, zipfile
from pathlib import Path
import requests
ROOT = Path(__file__).resolve().parent.parent
BASE = "https://public-api.gamma.app/v1.0"
KEY = os.environ.get("GAMMA_KEY", "").strip()
H = {"X-API-KEY": KEY, "Content-Type": "application/json"}
RULES = ("Use ONLY the exact Kannada text given, word for word, including every number. Do not add, translate, "
         "shorten or invent any words: no extra headings, labels, captions, footers, taglines or emojis. "
         "Keep tables as tables and lists as lists. One card. Make it colourful and vibrant: bold accent colours, "
         "colourful table header and rows, large clear Kannada text. No pictures or photos.")

def themes():
    r = requests.get(f"{BASE}/themes", headers=H, params={"limit": 50, "type": "custom"}, timeout=30)
    print("THEMES", r.status_code)
    d = r.json()
    items = d.get("data", d) if isinstance(d, dict) else d
    for t in items or []:
        print("THEME", t.get("id"), "|", t.get("name"), "|", t.get("type"), "|", t.get("colorKeywords") or t.get("colors") or "")

def make():
    spec = json.loads((ROOT / os.environ["SPEC"]).read_text(encoding="utf-8"))
    sys.path.insert(0, str(ROOT)); import gfx
    th = [x for x in os.environ.get("THEMES", "").split(",") if x.strip()] or [gfx.anek_theme(KEY)]
    only = set(x for x in os.environ.get("ONLY", "").split(",") if x)
    cap = int(os.environ.get("MAX_CREDITS", "50"))
    out = ROOT / "preview" / "pkgcards"; out.mkdir(parents=True, exist_ok=True)
    used = 0
    for c in spec:
        if only and c["name"] not in only: continue
        for i, t in enumerate(th):
            if used + 4 > cap:
                print("STOP credit cap", used); return
            body = {"inputText": c["text"], "textMode": "preserve", "format": "social", "numCards": 1, "cardSplit": "inputTextBreaks",
                    "imageOptions": {"source": "noImages"}, "cardOptions": {"dimensions": c.get("dims", "1x1")},
                    "textOptions": {"language": "kn"}, "exportAs": "png", "additionalInstructions": RULES + " " + c.get("extra", "")}
            if t: body["themeId"] = t.strip()
            r = requests.post(f"{BASE}/generations", headers=H, json=body, timeout=60)
            if not r.ok:
                print("ERR", c["name"], t, r.status_code, r.text[:300]); continue
            gid = r.json().get("generationId"); g = {}
            for _ in range(40):
                time.sleep(8)
                g = requests.get(f"{BASE}/generations/{gid}", headers=H, timeout=30).json()
                if g.get("status") in ("completed", "failed"): break
            cr = g.get("credits") or {}
            used += int(cr.get("deducted") or 3) if isinstance(cr, dict) else 3
            print("GEN", c["name"], t or "default", g.get("status"), "credits", cr, "used", used)
            url = g.get("exportUrl")
            if not url: continue
            b = requests.get(url, timeout=60).content
            if b[:2] == b"PK":
                z = zipfile.ZipFile(io.BytesIO(b)); b = z.read(sorted(z.namelist())[0])
            (out / f"{c['name']}-{i}.png").write_bytes(b)
    print("TOTAL used", used)

if __name__ == "__main__":
    if not KEY: sys.exit("no key")
    themes() if os.environ.get("MODE") == "themes" else make()
