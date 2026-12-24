"""ವೈರ್ಡ್ ರೀತಿಯ ವಿನ್ಯಾಸದ ಮಾದರಿ (ಈಗಿನ news.json ಸುದ್ದಿಗಳಿಂದ). ಸೈಟನ್ನು ಬದಲಿಸುವುದಿಲ್ಲ."""
import html, json, re
E = html.escape
d = json.load(open("docs/news.json", encoding="utf-8"))
S = sorted(d["stories"], key=lambda s: s["at"], reverse=True)
SN = {"karnataka": "ಕರ್ನಾಟಕ", "desha": "ದೇಶ", "videsha": "ವಿದೇಶ", "vanijya": "ವಾಣಿಜ್ಯ", "kride": "ಕ್ರೀಡೆ",
      "vijnana": "ವಿಜ್ಞಾನ", "cinema": "ಸಿನಿಮಾ", "arogya": "ಆರೋಗ್ಯ", "vishesha": "ವಿಶೇಷ"}
img = lambda s: (s.get("img") or {}).get("u", "")
sm = lambda s: s.get("lead") or s["body"][0]
def ph(s, cls=""):
    return f'<div class="im {cls}"><img src="{E(img(s))}" alt=""></div>' if img(s) else f'<div class="im hc {cls}"><span>{E(SN.get(s["sec"],""))}</span></div>'
def card(s, big=False, p=True, pic=True):
    return (f'<a class="c{" big" if big else ""}">{ph(s) if pic else ""}<div class="sec">{E(SN.get(s["sec"],""))}</div>'
            f'<h3>{E(s["t"])}</h3>{f"<p>{E(sm(s))}</p>" if p else ""}<div class="tm">{E(s["dl"])}</div></a>')
wi = [s for s in S if img(s)]
lead = wi[0] if wi else S[0]
rest = [s for s in S if s is not lead]
latest = rest[:6]; three = rest[6:9]; more = rest[9:13]
CSS = '''<link href="https://fonts.googleapis.com/css2?family=Anek+Kannada:wdth,wght@75..100,500..800&family=Noto+Sans+Kannada:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--brand:#13315c;--acc:#f5a623;--ink:#0b0b0b;--mute:#555;--line:#0b0b0b;--h:"Anek Kannada",sans-serif}
*{box-sizing:border-box}body{margin:0;background:#fff;color:var(--ink);font:16px/1.6 "Noto Sans Kannada",sans-serif}a{color:inherit;text-decoration:none}
.w{max-width:1280px;margin:0 auto;padding:0 24px}
.top{background:var(--ink);color:#fff}.top .w{display:flex;align-items:center;justify-content:space-between;height:74px}
.logo{font:800 44px/1 var(--h);font-stretch:75%;letter-spacing:.5px;background:#fff;color:var(--ink);padding:6px 14px 2px;border:3px solid #fff}
.logo b{color:var(--brand)}
.menu{display:flex;gap:26px;font:700 15px var(--h);letter-spacing:.06em}.menu span:first-child{color:var(--acc)}
.bar{border-bottom:3px solid var(--ink);font:700 13px var(--h);letter-spacing:.12em;padding:10px 0;display:flex;gap:10px;align-items:center}
.bar i{width:12px;height:12px;background:var(--acc);display:inline-block}
.hero{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:28px;padding:22px 0;border-bottom:1px solid var(--line)}
.hero .im img{aspect-ratio:16/9}
.hero h2{font:800 46px/1.18 var(--h);font-stretch:80%;margin:14px 0 10px;letter-spacing:-.3px}
.hero p{font-size:18px;margin:0 0 8px;max-width:760px}
.sec{display:inline-block;font:800 13px var(--h);letter-spacing:.14em;color:var(--brand);border-bottom:3px solid var(--acc);padding-bottom:2px;margin-top:10px}
.im{background:#eee}.im img{display:block;width:100%;aspect-ratio:3/2;object-fit:cover;object-position:50% 25%}
.hc{aspect-ratio:3/2;background:var(--brand);display:grid;place-items:center;border-bottom:6px solid var(--acc)}.hc span{color:#fff;font:800 30px var(--h);font-stretch:75%}
.lat h4{font:800 15px var(--h);letter-spacing:.14em;border-bottom:3px solid var(--ink);padding-bottom:6px;margin:0}
.lat a{display:block;border-bottom:1px solid #ccc;padding:12px 0}.lat a h3{font:700 19px/1.3 var(--h);font-stretch:85%;margin:4px 0 0}
.lat .sec{margin-top:0}
.row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:28px;padding:26px 0;border-bottom:1px solid var(--line)}
.row4{grid-template-columns:repeat(4,minmax(0,1fr))}
.c h3{font:800 24px/1.25 var(--h);font-stretch:82%;margin:8px 0 6px}
.row4 .c h3{font-size:20px}
.c p{margin:0 0 6px;color:#333;font-size:15.5px}
.tm{font:600 12.5px var(--h);letter-spacing:.08em;color:var(--mute)}
.band{background:var(--brand);color:#fff;padding:30px 0;margin-top:30px}.band h4{font:800 15px var(--h);letter-spacing:.14em;color:var(--acc);margin:0 0 12px}
.band .c .sec{color:#fff}.band .c p{color:#d9e1ee}.band .tm{color:#b8c4d8}
/* story */
.art{max-width:860px;margin:0 auto;padding:30px 24px 60px}
.art h1{font:800 52px/1.15 var(--h);font-stretch:78%;margin:14px 0 14px;letter-spacing:-.3px}
.art .stand{font:500 21px/1.6 "Noto Sans Kannada";color:#222;margin:0 0 16px}
.art .by{font:700 13px var(--h);letter-spacing:.1em;border-top:3px solid var(--ink);border-bottom:1px solid var(--ink);padding:10px 0;margin-bottom:22px;display:flex;gap:18px}
.art .by b{color:var(--brand)}
.art .im img{aspect-ratio:16/9}
.cap{font-size:13px;color:var(--mute);margin:6px 0 24px}
.art p.b{font-size:19px;line-height:1.85;margin:0 0 22px}
.art p.b:first-of-type::first-letter{font:800 64px/0.9 var(--h);float:left;margin:8px 10px 0 0;color:var(--brand)}
@media(max-width:820px){.hero,.row,.row4{grid-template-columns:1fr}.menu{display:none}.hero h2{font-size:32px}.art h1{font-size:34px}.logo{font-size:34px}}
</style>'''
TOP = '''<!doctype html><html lang="kn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">''' + CSS + '''</head><body>
<header class="top"><div class="w"><div class="logo">ಸುದ್ದಿ<b>ಸಾರ</b></div><nav class="menu"><span>ಮುಖಪುಟ</span><span>ಕರ್ನಾಟಕ</span><span>ದೇಶ</span><span>ವಿದೇಶ</span><span>ವಾಣಿಜ್ಯ</span><span>ಕ್ರೀಡೆ</span><span>ಸುದ್ದಿ ಸಮಗ್ರ</span></nav></div></header>'''
front = TOP + f'''<main class="w"><div class="bar"><i></i>ಇಂದಿನ ಪ್ರಮುಖ ಸುದ್ದಿ · ಗುರುವಾರ, 24 ಡಿಸೆಂಬರ್ 2026</div>
<section class="hero"><a>{ph(lead)}<div class="sec">{E(SN.get(lead["sec"],""))}</div><h2>{E(lead["t"])}</h2><p>{E(sm(lead))}</p><div class="tm">{E(lead["dl"])}</div></a>
<aside class="lat"><h4>ಇತ್ತೀಚಿನದು</h4>{"".join(f'<a><div class="sec">{E(SN.get(s["sec"],""))}</div><h3>{E(s["t"])}</h3></a>' for s in latest)}</aside></section>
<section class="row">{"".join(card(s) for s in three)}</section>
<section class="row row4">{"".join(card(s, p=False) for s in more)}</section></main>
<section class="band"><div class="w"><h4>ಇನ್ನಷ್ಟು ಸುದ್ದಿ</h4><div class="row" style="border:0;padding:0">{"".join(card(s) for s in rest[13:16])}</div></div></section></body></html>'''
a = next((s for s in S if img(s) and len(s["body"]) >= 4), lead)
i = a.get("img") or {}
story = TOP + f'''<article class="art"><div class="sec">{E(SN.get(a["sec"],""))}</div><h1>{E(a["t"])}</h1>
<p class="stand">{E(a["body"][0])}</p><div class="by"><span>ಸುದ್ದಿಸಾರ ವರದಿ</span><span>{E(a["dl"])}</span><b>ಮೂಲ: {E(", ".join(a.get("src", [])))}</b></div>
{ph(a)}<div class="cap">ಸಂಗ್ರಹ ಚಿತ್ರ{(": " + E(i.get("of",""))) if i.get("of") else ""} · ವಿಕಿಮೀಡಿಯಾ ಕಾಮನ್ಸ್</div>
{"".join(f'<p class="b">{E(p)}</p>' for p in a["body"][1:])}</article></body></html>'''
open("preview/mock/w-front.html", "w", encoding="utf-8").write(front)
open("preview/mock/w-story.html", "w", encoding="utf-8").write(story)
print("ok", lead["t"][:40], "|", a["t"][:40])
