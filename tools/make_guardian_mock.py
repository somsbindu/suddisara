"""ಗಾರ್ಡಿಯನ್ ರೀತಿಯ ವಿನ್ಯಾಸದ ಮಾದರಿ (ಈಗಿನ news.json ಸುದ್ದಿಗಳಿಂದ). ಸೈಟನ್ನು ಬದಲಿಸುವುದಿಲ್ಲ."""
import html, json, re
E = html.escape
d = json.load(open("docs/news.json", encoding="utf-8"))
S = sorted(d["stories"], key=lambda s: s["at"], reverse=True)
SN = {"karnataka": "ಕರ್ನಾಟಕ", "desha": "ದೇಶ", "videsha": "ವಿದೇಶ", "vanijya": "ವಾಣಿಜ್ಯ", "kride": "ಕ್ರೀಡೆ",
      "vijnana": "ವಿಜ್ಞಾನ", "cinema": "ಸಿನಿಮಾ", "arogya": "ಆರೋಗ್ಯ", "vishesha": "ವಿಶೇಷ"}
SC = {"karnataka": "#c2410c", "desha": "#13315c", "videsha": "#0f6e74", "vanijya": "#8a5a00", "kride": "#1f7a3a",
      "vijnana": "#5b3a8c", "cinema": "#a3195b", "arogya": "#0b6e99", "vishesha": "#444"}
def img(s): return (s.get("img") or {}).get("u", "")
def sm(s): return s.get("lead") or s["body"][0]
def kick(s):  # ತಲೆಬರಹದ ಮೊದಲ ಭಾಗ (ಕೊಲನ್‌ಗಿಂತ ಮುಂಚೆ) ಬಣ್ಣದ ಕಿಕರ್
    t = s["t"]; m = re.match(r"^([^:]{2,28}):\s*(.+)$", t)
    k, h = (m.group(1), m.group(2)) if m else (SN.get(s["sec"], ""), t)
    return f'<span class="k" style="color:{SC.get(s["sec"],"#13315c")}">{E(k)} /</span> {E(h)}'
withimg = [s for s in S if img(s)]
lead = (withimg or S)[0]
rest = [s for s in S if s is not lead]
sub = rest[:2]; four = rest[2:6]; more = rest[6:12]
def card(s, cls="", pic=True, p=True):
    im = f'<img src="{E(img(s))}" alt="">' if pic and img(s) else ""
    return f'<a class="c {cls}" style="--sc:{SC.get(s["sec"],"#13315c")}">{im}<h3>{kick(s)}</h3>{f"<p>{E(sm(s))}</p>" if p else ""}<div class="tm">{E(s["dl"])}</div></a>'
secs = []
for k in ["karnataka", "desha", "videsha", "kride"]:
    l = [s for s in S if s["sec"] == k][:4]
    if l: secs.append(f'<section class="sec" style="--sc:{SC[k]}"><h2>{SN[k]}</h2><div class="row4">{"".join(card(s, pic=i==0, p=i==0) for i, s in enumerate(l))}</div></section>')
HEAD = '''<!doctype html><html lang="kn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+Kannada:wght@500;700;800&family=Noto+Sans+Kannada:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{--brand:#13315c;--acc:#f5a623;--ink:#121212;--mute:#5d5d5d;--line:#dcdcdc;--serif:"Noto Serif Kannada",serif}
*{box-sizing:border-box}body{margin:0;background:#fff;color:var(--ink);font:16px/1.6 "Noto Sans Kannada",sans-serif}a{color:inherit;text-decoration:none}
.mast{background:var(--brand);color:#fff}.mast .w{display:flex;justify-content:space-between;align-items:flex-end;padding:14px 20px 10px}
.logo{font:800 64px/1.1 var(--serif);letter-spacing:-.5px}.logo span{color:var(--acc)}
.date{font-size:14px;color:#cfd8e6;padding-bottom:12px}
.nav{background:var(--brand);border-top:1px solid #2c4a77}.nav .w{display:flex;gap:0;overflow:auto}
.nav a{font:700 16px var(--serif);color:#fff;padding:10px 16px 12px;border-right:1px solid #2c4a77;white-space:nowrap}
.nav a:first-child{border-left:1px solid #2c4a77;box-shadow:inset 0 -4px 0 var(--acc)}
.w{max-width:1260px;margin:0 auto;padding:0 20px}
.lane{border-top:1px solid var(--line);margin-top:18px;padding-top:6px}
.lane>h2,.sec>h2{font:800 22px var(--serif);color:var(--brand);margin:0 0 8px;border-top:4px solid var(--brand);padding-top:6px;display:inline-block}
.top{display:grid;grid-template-columns:2fr 1fr;gap:20px}
.c{display:block;border-top:1px solid var(--line);padding-top:8px;background:#fff}
.c img{width:100%;aspect-ratio:5/3;object-fit:cover;object-position:50% 25%;display:block;margin-bottom:8px}
.c h3{font:700 19px/1.35 var(--serif);margin:0 0 6px}.c .k{font-weight:800}
.c p{margin:0 0 6px;font-size:15px;color:#333}
.c .tm{font-size:12.5px;color:var(--mute)}
.c:hover h3{text-decoration:underline;text-decoration-thickness:1px}
.lead{display:grid;grid-template-columns:1.3fr 1fr;gap:18px;border-top:2px solid var(--sc)}
.lead img{aspect-ratio:4/3;margin:0}.lead h3{font-size:31px;line-height:1.28}.lead p{font-size:16.5px}
.side .c+.c{margin-top:14px}
.row4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:20px}
.sec{margin-top:30px}.sec>h2{border-color:var(--sc);color:var(--sc)}
.foot{background:var(--brand);color:#cfd8e6;margin-top:40px;padding:22px 0;font-size:14px}
/* ಸುದ್ದಿ ಪುಟ */
.art{max-width:1260px;margin:0 auto;padding:22px 20px 60px;display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:40px}
.art .kk{font:800 16px var(--serif);color:var(--sc)}
.art h1{font:800 38px/1.25 var(--serif);margin:6px 0 12px}
.art .stand{font:500 20px/1.6 var(--serif);color:#333;margin:0 0 14px}
.art .by{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:8px 0;font-size:14px;color:var(--mute);margin-bottom:16px}
.art figure{margin:0 0 20px}.art figure img{width:100%;aspect-ratio:16/9;object-fit:cover;object-position:50% 20%}
.art figcaption{font-size:13px;color:var(--mute);margin-top:4px}
.art .b p{font-size:18px;line-height:1.8;margin:0 0 18px}
.art .b h4{font:800 19px var(--serif);color:var(--sc);margin:22px 0 6px}
.art .b ul{font-size:18px;line-height:1.8;padding-left:22px}.art .b li::marker{color:var(--sc)}
.most h2{font:800 20px var(--serif);border-top:4px solid var(--brand);padding-top:6px;margin:0 0 6px}
.most ol{margin:0;padding:0;list-style:none;counter-reset:n}.most li{counter-increment:n;display:grid;grid-template-columns:40px 1fr;gap:8px;border-top:1px solid var(--line);padding:10px 0;font:700 16px/1.4 var(--serif)}
.most li::before{content:counter(n);font:800 30px/1 var(--serif);color:var(--acc)}
@media(max-width:820px){.top,.lead,.art{grid-template-columns:1fr}.row4{grid-template-columns:1fr 1fr}.logo{font-size:44px}.date{display:none}.lead h3{font-size:25px}.art h1{font-size:28px}}
</style></head><body>
<header class="mast"><div class="w"><div class="logo">ಸುದ್ದಿ<span>ಸಾರ</span></div><div class="date">ಗುರುವಾರ, 24 ಡಿಸೆಂಬರ್ 2026</div></div></header>
<nav class="nav"><div class="w"><a>ಮುಖಪುಟ</a><a>ಕರ್ನಾಟಕ</a><a>ದೇಶ</a><a>ವಿದೇಶ</a><a>ವಾಣಿಜ್ಯ</a><a>ಕ್ರೀಡೆ</a><a>ಸುದ್ದಿ ಸಮಗ್ರ</a><a>ಎರಡು ನೋಟ</a></div></nav>'''
front = HEAD + f'''<main class="w"><div class="lane"><h2>ಮುಖ್ಯ ಸುದ್ದಿ</h2>
<div class="top"><div>{card(lead, "lead")}</div><div class="side">{"".join(card(s, pic=i==0) for i, s in enumerate(sub))}</div></div>
<div class="row4" style="margin-top:20px">{"".join(card(s, p=False) for s in four)}</div></div>
{"".join(secs)}</main><div class="foot"><div class="w">ಸುದ್ದಿಸಾರ · ಕನ್ನಡ ಸುದ್ದಿ ಸಂಸ್ಥೆ</div></div></body></html>'''
a = next((s for s in S if s.get("keys") and img(s)), lead)
m = re.match(r"^([^:]{2,28}):\s*(.+)$", a["t"]); kk, hh = (m.group(1), m.group(2)) if m else (SN.get(a["sec"], ""), a["t"])
i = a.get("img") or {}
L = lambda h, t: f"<h4>{h}</h4><p>{E(t)}</p>" if t else ""
body = (L("ಏಕೆ ಮುಖ್ಯ", a.get("why")) + "<h4>ಮುಖ್ಯಾಂಶಗಳು</h4><ul>" + "".join(f"<li>{E(k)}</li>" for k in a.get("keys", [])) + "</ul>"
        + L("ಅವರು ಹೇಳಿದ್ದು", a.get("said")) + L("ಮುಂದೇನು", a.get("next"))) if a.get("keys") else "".join(f"<p>{E(p)}</p>" for p in a["body"][1:])
story = HEAD + f'''<div class="art" style="--sc:{SC.get(a["sec"],"#13315c")}"><article><div class="kk">{E(SN.get(a["sec"],""))} / {E(kk)}</div><h1>{E(hh)}</h1>
<p class="stand">{E(sm(a))}</p><div class="by">ಸುದ್ದಿಸಾರ ವರದಿ · {E(a["dl"])} · ಮೂಲ: {E(", ".join(a.get("src", [])))}</div>
<figure><img src="{E(img(a))}" alt=""><figcaption>ಸಂಗ್ರಹ ಚಿತ್ರ{(": " + E(i.get("of",""))) if i.get("of") else ""} · ವಿಕಿಮೀಡಿಯಾ ಕಾಮನ್ಸ್</figcaption></figure>
<div class="b">{body}</div></article>
<aside class="most"><h2>ಇತ್ತೀಚಿನ ಸುದ್ದಿಗಳು</h2><ol>{"".join(f"<li>{E(s['t'])}</li>" for s in S[:6] if s is not a)}</ol></aside></div></body></html>'''
open("preview/mock/g-front.html", "w", encoding="utf-8").write(front)
open("preview/mock/g-story.html", "w", encoding="utf-8").write(story)
print("ok", lead["t"][:40], "|", a["t"][:40])
