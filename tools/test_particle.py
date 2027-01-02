"""Particle (ರಹಸ್ಯ samiteapi) ಪರೀಕ್ಷೆ: ಓದುವುದು ಮಾತ್ರ, ಸುಮಾರು 4 ಕರೆ (~$0.05). ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import json, os, urllib.request, urllib.parse
K = os.environ.get("PARTICLE_KEY", "")
B = "https://api.particle.pro"
def get(p, **q):
    u = B + p + ("?" + urllib.parse.urlencode(q) if q else "")
    r = urllib.request.Request(u, headers={"X-API-Key": K, "Accept": "application/json", "User-Agent": "suddisara-test"})
    try:
        with urllib.request.urlopen(r, timeout=40) as f:
            return f.status, json.loads(f.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, (e.read().decode()[:400])
def show(name, res, n=6):
    st, d = res
    print(f"== {name}: HTTP {st}")
    if not isinstance(d, dict):
        print(str(d)[:400]); return
    items = d.get("data") or d.get("results") or d.get("episodes") or d.get("items")
    if isinstance(items, list):
        print(" count", len(items), "keys", list(items[0])[:15] if items else [])
        for x in items[:n]:
            t = x.get("title") or x.get("name") or x.get("episode_title") or ""
            pod = (x.get("podcast") or {}).get("title") if isinstance(x.get("podcast"), dict) else x.get("podcast_title")
            print("  -", str(t)[:90], "|", pod, "|", x.get("language"), "|", str(x.get("published_at") or x.get("date") or "")[:10])
    else:
        safe = {k: v for k, v in d.items() if "key" not in k.lower() and "token" not in k.lower() and "email" not in k.lower()}
        print(json.dumps(safe, ensure_ascii=False)[:700])
if not K:
    raise SystemExit("ಕೀ ಇಲ್ಲ")
show("me (free)", get("/v1/me"))
show("me/usage (free)", get("/v1/me/usage"))
show("episodes search Karnataka", get("/v1/podcasts/episodes/search", keyword_search="Karnataka", limit=10))
show("episodes language=kn", get("/v1/podcasts/episodes", language="kn", limit=10))
show("stories (no filter)", get("/v1/stories", limit=5))
