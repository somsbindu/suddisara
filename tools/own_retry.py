"""ಸಂಪಾದಕರ ಸುದ್ದಿ ಓಟದ ಕೊನೆಯಲ್ಲಿ push ತಿಕ್ಕಾಟ (conflict) ಆದರೆ ಮತ್ತೆ ಯತ್ನಿಸಲು.
save: ಈ ಓಟ ಹಾಕಿದ ಸುದ್ದಿ ಮತ್ತು ಗ್ರಾಫಿಕ್‌ಗಳನ್ನು /tmp ಗೆ ಉಳಿಸುತ್ತದೆ.
apply: origin/main ಮೇಲೆ ಅವನ್ನು ಮತ್ತೆ ಸೇರಿಸುತ್ತದೆ (ಗಾಮಾಗೆ ಮತ್ತೆ ಕರೆ ಇಲ್ಲ)."""
import json, os, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
NEWS, SEEN, G = ROOT / "docs/news.json", ROOT / "state/seen.json", ROOT / "docs/g"
TMP = Path("/tmp/own_retry")

def load(p, d):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except Exception: return d

def ids_and_replace():
    ids, rep = [x for x in os.environ.get("GFX_IDS", "").split(",") if x.strip()], []
    f = os.environ.get("OWN_FILE", "").strip()
    if f and (ROOT / f).exists():
        for it in json.loads((ROOT / f).read_text(encoding="utf-8")):
            ids.append(it["story"]["id"]); rep += it.get("replace", [])
    return ids, rep

def save():
    ids, rep = ids_and_replace()
    news = load(NEWS, {"stories": []}); st = load(SEEN, {})
    keep = [s for s in news["stories"] if s["id"] in ids]
    TMP.mkdir(parents=True, exist_ok=True); (TMP / "g").mkdir(exist_ok=True)
    for s in keep:
        g = s.get("gfx")
        if g and (ROOT / "docs" / g).exists(): shutil.copy2(ROOT / "docs" / g, TMP / "g")
    (TMP / "save.json").write_text(json.dumps({"stories": keep, "replace": rep, "gfx": st.get("gfx"), "gfx_left": st.get("gfx_left")}, ensure_ascii=False), encoding="utf-8")
    print("ಉಳಿಸಿದ್ದು:", len(keep))

def apply():
    sv = json.loads((TMP / "save.json").read_text(encoding="utf-8"))
    news = load(NEWS, {"stories": []}); st = load(SEEN, {})
    news["stories"] = [s for s in news["stories"] if s["id"] not in sv["replace"]]
    by = {s["id"]: s for s in news["stories"]}
    for s in sv["stories"]:
        if s["id"] in by:  # ಈಗಾಗಲೇ ಇದೆ: ಗ್ರಾಫಿಕ್ ಮಾತ್ರ ಸೇರಿಸು, ಪಠ್ಯ ಮುಟ್ಟಬೇಡ
            if s.get("gfx") and not by[s["id"]].get("gfx"): by[s["id"]]["gfx"] = s["gfx"]
        else:
            news["stories"].append(s)
    news["stories"].sort(key=lambda x: x.get("at", ""), reverse=True)
    G.mkdir(parents=True, exist_ok=True)
    for f in (TMP / "g").iterdir(): shutil.copy2(f, G / f.name)
    g0, g1 = st.get("gfx") or {}, sv.get("gfx") or {}
    if g1:
        st["gfx"] = g1 if g0.get("date") != g1.get("date") else {**g1, "n": max(g0.get("n", 0), g1.get("n", 0))}
    if sv.get("gfx_left") is not None: st["gfx_left"] = sv["gfx_left"]
    NEWS.write_text(json.dumps(news, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    SEEN.write_text(json.dumps(st, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print("ಮತ್ತೆ ಸೇರಿಸಿದ್ದು:", len(sv["stories"]))

{"save": save, "apply": apply}[sys.argv[1]]()
