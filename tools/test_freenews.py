"""FreeNewsAPI (ರಹಸ್ಯ swaranews) ಪರೀಕ್ಷೆ. ಓದುವುದು ಮಾತ್ರ; ಸೈಟ್ ಬದಲಾಗುವುದಿಲ್ಲ. ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import collections, json, os, sys
import requests
KEY = os.environ.get("FREENEWS_KEY", "").strip()
if not KEY:
    print("swaranews ರಹಸ್ಯ ಇಲ್ಲ"); sys.exit(1)
B = "https://api.freenewsapi.io/v1"
red = lambda t: str(t).replace(KEY, "***")

def get(path, **p):
    try:
        r = requests.get(B + path, params=p, headers={"x-api-key": KEY}, timeout=40)
    except Exception as e:
        print("  ! ಸಂಪರ್ಕ ದೋಷ", type(e).__name__); return None
    lim = {k: v for k, v in r.headers.items() if "limit" in k.lower() or "remaining" in k.lower() or "quota" in k.lower()}
    if lim:
        print("  headers:", lim)
    if r.status_code >= 400:
        print("  ! HTTP", r.status_code, red(r.text[:300])); return None
    try:
        return r.json()
    except Exception:
        print("  ! json ಅಲ್ಲ", red(r.text[:200])); return None

def items(d):
    if isinstance(d, list):
        return d
    for k in ("data", "articles", "results", "news", "items"):
        if isinstance((d or {}).get(k), list):
            return d[k]
    return []

def show(label, d, n=10):
    print(f"\n== {label}")
    if d is None:
        return
    if isinstance(d, dict):
        print("   keys:", list(d.keys())[:20], {k: d[k] for k in d if not isinstance(d[k], (list, dict))})
    its = items(d)
    print("   count:", len(its))
    if its and isinstance(its[0], dict):
        print("   item keys:", list(its[0].keys()))
    for a in its[:n]:
        if not isinstance(a, dict):
            print("  -", str(a)[:120]); continue
        pub = a.get("publisher") or a.get("source") or {}
        pubn = pub.get("name") or pub.get("domain") if isinstance(pub, dict) else pub
        print("  -", a.get("published_at") or a.get("publishedAt") or a.get("date"), "|", pubn, "|", a.get("language"), a.get("country"), "|",
              (a.get("title") or a.get("name") or a.get("code") or "")[:100])

show("languages country=in", get("/languages", country="in"), n=30)
show("news language=kn", get("/news", language="kn"))
show("news language=kn country=in", get("/news", language="kn", country="in"))
show("news language=en country=in", get("/news", language="en", country="in"), n=10)
show("news in_title=Karnataka", get("/news", in_title="Karnataka", country="in"), n=10)
show("news q=ಬೆಂಗಳೂರು", get("/news", q="ಬೆಂಗಳೂರು"), n=10)
