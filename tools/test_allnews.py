"""AllNewsAPI ಪರೀಕ್ಷೆ: ಕನ್ನಡ ಮತ್ತು ಭಾರತದ ಸುದ್ದಿ ಸಿಗುತ್ತದೆಯೇ. ಓದುವುದು ಮಾತ್ರ; ಸೈಟ್ ಬದಲಾಗುವುದಿಲ್ಲ. ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import collections, json, os, sys
import requests
KEY = os.environ.get("ALLNEWS_KEY", "").strip()
if not KEY:
    print("ALLNEWSAPI ರಹಸ್ಯ ಇಲ್ಲ"); sys.exit(1)
B = "https://api.allnewsapi.com"

def red(t):
    return str(t).replace(KEY, "***")

def get(path, **p):
    try:
        r = requests.get(B + path, params={"apikey": KEY, **p}, timeout=40)
    except Exception as e:
        print("  ! ಸಂಪರ್ಕ ದೋಷ", type(e).__name__); return None
    if r.status_code >= 400:
        print("  ! HTTP", r.status_code, red(r.text[:300])); return None
    try:
        return r.json()
    except Exception:
        print("  ! json ಅಲ್ಲ", red(r.text[:200])); return None

def show(label, d, n=12):
    if not d:
        print(f"\n== {label}: ಏನೂ ಇಲ್ಲ"); return
    arts = d.get("articles") or []
    pubs = collections.Counter((a.get("source") or {}).get("url") or (a.get("source") or {}).get("name") for a in arts)
    langs = collections.Counter(a.get("lang") for a in arts)
    print(f"\n== {label}: total {d.get('totalArticles')} | got {len(arts)} | langs {dict(langs)}")
    print("   publishers:", dict(pubs.most_common(15)))
    for a in arts[:n]:
        print("  -", a.get("publishedAt"), "|", (a.get("source") or {}).get("name"), "|", a.get("lang"), a.get("country"), "|", (a.get("title") or "")[:100],
              "| img" if a.get("image") else "", "| content" if a.get("content") else "")

u = get("/usage")
print("usage:", json.dumps({k: v for k, v in (u or {}).items() if k not in ("workspaceId", "workspaceName")}))
show("lang=hi country=in", get("/headlines", lang="hi", country="in", max=20), n=6)
show("q=ಬೆಂಗಳೂರು", get("/search", q="ಬೆಂಗಳೂರು", max=20))
show("headlines country=in", get("/headlines", country="in", max=20), n=20)
show("q=Karnataka country=in", get("/search", q="Karnataka", country="in", max=20), n=15)
d = get("/search", q="Karnataka", country="in", max=3, content="true")
arts = (d or {}).get("articles") or []
if arts:
    print("\ncontent length sample:", [len(a.get("content") or "") for a in arts])
u = get("/usage")
print("\nusage after:", json.dumps({k: v for k, v in (u or {}).items() if k not in ("workspaceId", "workspaceName")}))
