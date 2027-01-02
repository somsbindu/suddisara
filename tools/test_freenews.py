"""FreeNewsAPI ಪರೀಕ್ಷೆ: details ರಚನೆ. ಓದುವುದು ಮಾತ್ರ. ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import json, os, sys, time
import requests
KEY = os.environ.get("FREENEWS_KEY", "").strip()
B = "https://api.freenewsapi.io/v1"
def get(path, **p):
    r = requests.get(B + path, params=p, headers={"x-api-key": KEY}, timeout=40)
    print(path, r.status_code)
    return r.json() if r.ok else None
d = get("/news", in_title="Karnataka", country="in")
print(json.dumps((d or {}).get("meta"), ensure_ascii=False)[:500])
it = (d or {}).get("data") or []
print(json.dumps(it[:2], ensure_ascii=False)[:900])
time.sleep(1)
if it:
    x = get("/details", uuid=it[0]["uuid"])
    s = json.dumps(x, ensure_ascii=False)
    print(s[:1500].replace(KEY, "***"))
