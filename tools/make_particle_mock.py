"""ಪಾರ್ಟಿಕಲ್ ರೀತಿಯ ವಿನ್ಯಾಸದ ಮಾದರಿ (ಈಗಿನ news.json ಸುದ್ದಿಗಳಿಂದ). ಸೈಟನ್ನು ಬದಲಿಸುವುದಿಲ್ಲ."""
import html, json, re
E = html.escape
d = json.load(open("docs/news.json", encoding="utf-8"))
S = sorted(d["stories"], key=lambda s: s["at"], reverse=True)
SN = {"karnataka": "ಕರ್ನಾಟಕ", "desha": "ದೇಶ", "videsha": "ವಿದೇಶ", "vanijya": "ವಾಣಿಜ್ಯ", "kride": "ಕ್ರೀಡೆ",
      "vijnana": "ವಿಜ್ಞಾನ", "cinema": "ಸಿನಿಮಾ", "arogya": "ಆರೋಗ್ಯ", "vishesha": "ವಿಶೇಷ"}
KN = {"The Hindu": "ದಿ ಹಿಂದೂ", "Deccan Herald": "ಡೆಕ್ಕನ್ ಹೆರಾಲ್ಡ್", "Times of India": "ಟೈಮ್ಸ್ ಆಫ್ ಇಂಡಿಯಾ", "News18": "ನ್ಯೂಸ್18",
      "NDTV": "ಎನ್‌ಡಿಟಿವಿ", "The Indian Express": "ಇಂಡಿಯನ್ ಎಕ್ಸ್‌ಪ್ರೆಸ್"}
img = lambda s: (s.get("img") or {}).get("u", "")
def sents(p):
    return [x.strip() + ("." if not x.strip().endswith(".") else "") for x in re.split(r"(?<=\.)\s+", p) if x.strip()]
def bullets(s, n=6):
    if s["id"] in HAND: return HAND[s["id"]]["bul"][:n]
    return []
def sub(s):
    if s["id"] in HAND: return HAND[s["id"]]["sub"]
    return re.sub(r"^[^:：]{2,25}[:：]\s*", "", sents(s.get("lead") or s["body"][0])[0])
# ಮಾದರಿಗಾಗಿ ಕೈಯಲ್ಲಿ ಬರೆದ ಚಿಕ್ಕ ಸಾರಾಂಶ (ಜಾರಿಯಾದರೆ ಇದನ್ನು ಮಾದರಿ ವರದಿಯ ಜೊತೆಗೇ ಬರೆಯುತ್ತದೆ)
HAND = {"20261226-1246-765736": {
    "sub": "ಸರ್ಕಾರ ಎಚ್ಚೆತ್ತುಕೊಳ್ಳುವ ಮೊದಲು ಇನ್ನೆಷ್ಟು ಜೀವ ಹೋಗಬೇಕು ಎಂದು ರಾಹುಲ್ ಪ್ರಶ್ನೆ; ತನಿಖೆಗೆ ವಿಶೇಷ ತಂಡ.",
    "bul": ["ಪೂರ್ವ ಜೈಂತಿಯಾ ಬೆಟ್ಟದ ಅಕ್ರಮ ಇಲಿ-ರಂಧ್ರ ಗಣಿ ಸ್ಫೋಟದಲ್ಲಿ ಅಸ್ಸಾಂನ 8 ಕಾರ್ಮಿಕರು ಸಾವು.",
            "ಸುಮಾರು 15 ಮಂದಿ ಇನ್ನೂ ಸಿಲುಕಿದ್ದಾರೆ ಎಂದು ರಾಹುಲ್ ಗಾಂಧಿ ಹೇಳಿಕೆ.",
            "ಒಂದು ವರ್ಷದ ಹಿಂದೆ ಇದೇ ಪ್ರದೇಶದಲ್ಲಿ 33 ಮಂದಿ ಮೃತಪಟ್ಟಿದ್ದರು.",
            "ನಿಷೇಧವಿದ್ದರೂ ಅಕ್ರಮ ಗಣಿಗಳು ಸರ್ಕಾರದ ರಕ್ಷಣೆಯಲ್ಲಿ ನಡೆಯುತ್ತಿವೆ ಎಂದು ಆರೋಪ.",
            "ವಿಶೇಷ ತನಿಖಾ ತಂಡ ರಚನೆ; ಎನ್‌ಡಿಆರ್‌ಎಫ್, ಎಸ್‌ಡಿಆರ್‌ಎಫ್‌ನಿಂದ ಶೋಧ."],
    "qa": [("ಎಷ್ಟು ಮಂದಿ ಮೃತಪಟ್ಟಿದ್ದಾರೆ?", "ಅಸ್ಸಾಂನ 8 ಕಾರ್ಮಿಕರು. ಸುಮಾರು 15 ಮಂದಿ ಸಿಲುಕಿರುವ ಶಂಕೆ ಇದೆ."),
           ("ತನಿಖೆ ಎಲ್ಲಿಗೆ ಬಂದಿದೆ?", "ಮೇಘಾಲಯ ಪೊಲೀಸರು ವಿಶೇಷ ತನಿಖಾ ತಂಡ ರಚಿಸಿದ್ದಾರೆ. ಆರಂಭಿಕ ಪರಿಶೀಲನೆಯಲ್ಲಿ ಶವ ಪತ್ತೆಯಾಗಿಲ್ಲ, ಸ್ಫೋಟಕದ ವಾಸನೆ ಕಂಡುಬಂದಿದೆ."),
           ("ರಾಹುಲ್ ಗಾಂಧಿ ಏನು ಒತ್ತಾಯಿಸಿದ್ದಾರೆ?", "ನಿಷೇಧ ಜಾರಿ, ಗಣಿ ಮಾಲೀಕರು ಮತ್ತು ಅವರನ್ನು ರಕ್ಷಿಸುವ ರಾಜಕಾರಣಿಗಳ ಬಂಧನ, ವಲಸೆ ಕಾರ್ಮಿಕರ ನೋಂದಣಿ ಮತ್ತು ವಿಮೆ.")]}}
def srcs(s):
    names = []
    for l in s.get("links", []):
        k = KN.get(l["n"], l["n"])
        if k not in names: names.append(k)
    return names
def chip(s):
    n = len(s.get("links", [])) or 1
    return f'<div class="chip"><span class="dots">{"".join("<i></i>" for _ in range(min(n,4)))}</span>{n} ಲೇಖನಗಳು · {E(" · ".join(srcs(s)))}</div>'
def ph(s, cls=""):
    return f'<div class="im {cls}"><img src="{E(img(s))}" alt=""></div>' if img(s) else f'<div class="im hc {cls}"><span>{E(SN.get(s["sec"],""))}</span></div>'
def card(s):
    bl = "".join(f"<li>{E(b)}</li>" for b in bullets(s, 3))
    return (f'<a class="card"><div class="ct"><div class="sec">{E(SN.get(s["sec"],""))}</div>{chip(s)}'
            f'<h3>{E(s["t"])}</h3><p class="sub">{E(sub(s))}</p><ul>{bl}</ul></div>{ph(s,"side")}</a>')
CSS = '''<link href="https://fonts.googleapis.com/css2?family=Anek+Kannada:wdth,wght@75..100,500..800&family=Noto+Sans+Kannada:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--brand:#13315c;--acc:#f5a623;--ink:#14171f;--mute:#5c6372;--line:#e6e8ee;--bg:#f4f5f8;--h:"Anek Kannada",sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 "Noto Sans Kannada",sans-serif}a{color:inherit;text-decoration:none}
.top{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0}.top .w{display:flex;align-items:center;gap:22px;height:64px}
.w{max-width:1180px;margin:0 auto;padding:0 22px}
.logo{font:800 30px/1 var(--h);color:var(--brand)}.logo b{color:var(--acc)}
.pills{display:flex;gap:8px;overflow:hidden}.pills span{font:700 14px var(--h);padding:6px 14px;border-radius:99px;background:var(--bg);color:var(--mute);white-space:nowrap}
.pills span.on{background:var(--brand);color:#fff}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:26px;padding:24px 0}
.card{display:grid;grid-template-columns:minmax(0,1fr) 220px;gap:18px;background:#fff;border:1px solid var(--line);border-radius:18px;padding:18px 20px;margin-bottom:16px}
.card h3{font:800 25px/1.28 var(--h);margin:6px 0 6px}.sub{color:var(--mute);margin:0 0 8px;font-size:15.5px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.art .sub{display:block}
.card ul{margin:0;padding-left:18px;font-size:15px}.card li{margin:3px 0}.card li::marker{color:var(--acc)}
.sec{font:800 12.5px var(--h);letter-spacing:.06em;color:var(--acc)}
.chip{display:inline-flex;align-items:center;gap:8px;font:700 13px var(--h);color:var(--mute);margin-left:8px}
.dots{display:inline-flex}.dots i{width:16px;height:16px;border-radius:50%;background:var(--brand);border:2px solid #fff;margin-left:-5px}.dots i:nth-child(2){background:var(--acc)}.dots i:nth-child(3){background:#7a8aa8}.dots i:first-child{margin-left:0}
.im{border-radius:14px;overflow:hidden;background:#dde}.im img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% 25%}
.side{aspect-ratio:1/1}.hc{display:grid;place-items:center;background:var(--brand)}.hc span{color:#fff;font:800 24px var(--h)}
.box{background:#fff;border:1px solid var(--line);border-radius:18px;padding:16px 18px;margin-bottom:16px}
.box h4{font:800 15px var(--h);margin:0 0 8px;color:var(--brand)}.box a{display:block;padding:9px 0;border-top:1px solid var(--line);font:700 16px/1.35 var(--h)}
.box a small{display:block;font:600 12px var(--h);color:var(--mute)}
/* story */
.art{max-width:820px;margin:0 auto;padding:26px 22px 60px}
.art h1{font:800 42px/1.22 var(--h);margin:10px 0 8px}.art .sub{font-size:18px;color:#333}
.strip{display:grid;grid-template-columns:1fr;gap:10px;margin:18px 0 6px}.strip .im{aspect-ratio:16/10}.strip .hc span{font-size:20px}
.cap{font-size:12.5px;color:var(--mute);margin:4px 0 18px}
.tabs{display:flex;gap:6px;background:#fff;border:1px solid var(--line);border-radius:99px;padding:5px;margin:8px 0 18px;overflow:auto}
.tabs span{font:700 15px var(--h);padding:7px 16px;border-radius:99px;color:var(--mute);white-space:nowrap}.tabs span.on{background:var(--brand);color:#fff}
.panel{background:#fff;border:1px solid var(--line);border-radius:18px;padding:18px 22px;margin-bottom:16px}
.panel h2{font:800 20px var(--h);margin:0 0 10px;color:var(--brand)}
.ov{margin:0;padding-left:20px;font-size:17px;line-height:1.75}.ov li{margin:6px 0}.ov li::marker{color:var(--acc);font-size:1.2em}
.panel p{font-size:17px;line-height:1.85;margin:0 0 14px}
.src a{display:flex;gap:10px;align-items:center;padding:9px 0;border-top:1px solid var(--line);font-size:15px}.src a:first-of-type{border-top:0}
.src b{flex:none;font:800 13px var(--h);background:var(--bg);border-radius:8px;padding:3px 9px;color:var(--brand)}
.q{border-left:4px solid var(--acc);padding:4px 0 4px 14px;margin:10px 0}.q b{display:block;font:800 15px var(--h);color:var(--brand)}
.qa{border-top:1px solid var(--line);padding:10px 0}.qa:first-of-type{border-top:0}.qa b{display:block;font:800 17px var(--h)}
.note{font-size:12.5px;color:var(--mute)}
@media(max-width:820px){.grid{grid-template-columns:1fr}.card{grid-template-columns:1fr}.card .side{order:-1;aspect-ratio:16/9}.art h1{font-size:30px}.strip{grid-template-columns:1fr}.strip .im+.im{display:none}}
</style>'''
TOP = '<!doctype html><html lang="kn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' + CSS + '</head><body>'
BAR = ('<div class="top"><div class="w"><div class="logo">ಸುದ್ದಿ<b>ಸಾರ</b></div><div class="pills">'
       + "".join(f'<span class="{"on" if i == 0 else ""}">{x}</span>' for i, x in enumerate(["ಪ್ರಮುಖ", "ಕರ್ನಾಟಕ", "ದೇಶ", "ವಿದೇಶ", "ವಾಣಿಜ್ಯ", "ಕ್ರೀಡೆ", "ಸಿನಿಮಾ", "ಸುದ್ದಿ ಸಮಗ್ರ"]))
       + '</div></div></div>')
FEAT = [s for s in S if s["id"] in HAND]
feed = FEAT + [s for s in S if s["id"] not in HAND][:6]
lat = S[7:14]
front = TOP + BAR + '<div class="w grid"><div>' + "".join(card(s) for s in feed) + '</div><aside><div class="box"><h4>ಇತ್ತೀಚಿನದು</h4>' + \
    "".join(f'<a>{E(s["t"])}<small>{E(SN.get(s["sec"],""))} · {E(s["dl"])}</small></a>' for s in lat) + '</div></aside></div></body></html>'
pool = [s for s in S if s.get("img") and s.get("views")]
st = max(pool[:12], key=lambda s: len(s.get("links", []))) if pool else S[0]
v = st.get("views") or {}
quotes = "".join(f'<div class="q"><b>{E(x["who"])}</b>{E(x["said"])}</div>' for x in (v.get("pro", []) + v.get("con", []))[:4])
st = FEAT[0] if FEAT else st
v = st.get("views") or {}
quotes = "".join(f'<div class="q"><b>{E(x["who"])}</b>{E(x["said"])}</div>' for x in (v.get("pro", []) + v.get("con", []))[:4])
QA = HAND.get(st["id"], {}).get("qa", [])
qa = "".join(f'<div class="qa"><b>{E(q)}</b>{E(a)}</div>' for q, a in QA)
others = [s for s in S if s is not st and s.get("img")][:1]
story = TOP + BAR + f'''<div class="art"><div class="sec">{E(SN.get(st["sec"],""))}</div> {chip(st)}
<h1>{E(st["t"])}</h1><p class="sub">{E(sub(st))}</p>
<div class="strip one">{ph(st)}</div><div class="cap">ಸಂಗ್ರಹ ಚಿತ್ರ · {E(st["dl"])}</div>
<div class="tabs"><span class="on">ಸಾರಾಂಶ</span><span>ಪೂರ್ಣ ವರದಿ</span><span>ಮೂಲಗಳು</span><span>ಹೇಳಿಕೆಗಳು</span><span>ಪ್ರಶ್ನೆಗಳು</span></div>
<div class="panel"><h2>ಸಾರಾಂಶ</h2><ul class="ov">{"".join(f"<li>{E(b)}</li>" for b in bullets(st))}</ul></div>
<div class="panel"><h2>ಪೂರ್ಣ ವರದಿ</h2>{"".join(f"<p>{E(p)}</p>" for p in st["body"][:3])}</div>
<div class="panel src"><h2>ಮೂಲಗಳು</h2>{"".join(f'<a><b>{E(KN.get(l["n"], l["n"]))}</b>{E(l.get("t",""))}</a>' for l in st.get("links", []))}</div>
<div class="panel"><h2>ಹೇಳಿಕೆಗಳು</h2>{quotes or "<p>-</p>"}</div>
<div class="panel"><h2>ಪ್ರಶ್ನೆಗಳು</h2>{qa}</div>
</div></body></html>'''
import os
os.makedirs("preview/mock", exist_ok=True)
open("preview/mock/p-front.html", "w", encoding="utf-8").write(front)
open("preview/mock/p-story.html", "w", encoding="utf-8").write(story)
print("ok", st["id"])
