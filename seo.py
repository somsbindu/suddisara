"""ಗೂಗಲ್ ಓದಲು ಸ್ಥಿರ ಪುಟಗಳು ಮತ್ತು ಸೈಟ್‌ಮ್ಯಾಪ್‌ಗಳು.

ಮುಖಪುಟ ಜಾವಾಸ್ಕ್ರಿಪ್ಟ್ ಆ್ಯಪ್ (#story-...), ಗೂಗಲ್ ಅದನ್ನು ಬೇರೆ ಬೇರೆ ಪುಟವಾಗಿ ಓದುವುದಿಲ್ಲ.
ಹಾಗಾಗಿ ಪ್ರತಿ ಸುದ್ದಿಗೆ docs/s/<id>.html, ಸುದ್ದಿ ಸಮಗ್ರಕ್ಕೆ docs/k/<id>.html,
ವಿಭಾಗಕ್ಕೆ docs/sec/<sec>.html, ಹ್ಯಾಶ್‌ಟ್ಯಾಗ್‌ಗೆ docs/t/<tag>.html ಮಾಡುತ್ತದೆ.
ಜೊತೆಗೆ docs/sitemap.xml, docs/news-sitemap.xml (48 ಗಂಟೆ), docs/robots.txt.

ಸುದ್ದಿಗಳು news.json ನಿಂದ ಹೊರಬಿದ್ದರೂ (150 ಮಿತಿ) ಪುಟ ಉಳಿಯಲು state/archive/YYYY-MM.json ನಲ್ಲಿ
ಪಠ್ಯ ಇಡುತ್ತದೆ. ಉದ್ದೇಶಪೂರ್ವಕವಾಗಿ ತೆಗೆದ ಸುದ್ದಿ (ಈಗಿನ ಅತ್ಯಂತ ಹಳೆಯ ಸುದ್ದಿಗಿಂತ ಹೊಸದಾಗಿದ್ದು
ಪಟ್ಟಿಯಲ್ಲಿ ಇಲ್ಲದ್ದು) ಆರ್ಕೈವ್‌ನಿಂದಲೂ ಪುಟದಿಂದಲೂ ತೆಗೆಯಲಾಗುತ್ತದೆ.
"""
import html
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
ARCH = ROOT / "state" / "archive"
SITE = "https://suddisara.com"
NAME = "ಸುದ್ದಿಸಾರ"
IST = timezone(timedelta(hours=5, minutes=30))
SECS = {"karnataka": "ಕರ್ನಾಟಕ", "desha": "ದೇಶ", "videsha": "ವಿದೇಶ", "vanijya": "ವಾಣಿಜ್ಯ",
        "kride": "ಕ್ರೀಡೆ", "vijnana": "ವಿಜ್ಞಾನ-ತಂತ್ರಜ್ಞಾನ", "cinema": "ಚಿತ್ರ ಜಗಲಿ", "arogya": "ಆರೋಗ್ಯ",
        "tech": "ಟೆಕ್", "automobile": "ಗ್ಯಾರೇಜ್", "ecommerce": "ಇ-ಕಾಮನ್", "vishesha": "ವಿಶೇಷ", "viral": "ವೈರಲ್"}
KEEP_FIELDS = ("id", "sec", "at", "upd", "dl", "t", "body", "pts", "src", "links", "own", "img", "gfx", "ens", "tags", "pic", "sub", "hl", "extra", "embed", "kick")
MINE = re.compile(r"-(mail|nav|somu)\d+$")

e = lambda x: html.escape(str(x or ""), quote=True)


def _dt(s):
    try:
        d = datetime.fromisoformat(s)
        return d if d.tzinfo else d.replace(tzinfo=IST)
    except Exception:
        return datetime.now(IST)


def _kdate(s):
    d = _dt(s).astimezone(IST)
    m = ["ಜನವರಿ", "ಫೆಬ್ರವರಿ", "ಮಾರ್ಚ್", "ಏಪ್ರಿಲ್", "ಮೇ", "ಜೂನ್", "ಜುಲೈ", "ಆಗಸ್ಟ್", "ಸೆಪ್ಟೆಂಬರ್",
         "ಅಕ್ಟೋಬರ್", "ನವೆಂಬರ್", "ಡಿಸೆಂಬರ್"][d.month - 1]
    return f"{d.day} {m} {d.year}, {d:%H:%M} IST"


def _slug(tag):
    return re.sub(r"[^0-9A-Za-z\u0C80-\u0CFF\u200c\u200d._-]", "_", tag)[:80] or "_"


def tag_url(tag):
    return f"/t/{quote(_slug(tag))}.html"


def _abs(u):
    if not u:
        return ""
    return u if u.startswith("http") else f"{SITE}/{u.lstrip('/')}"


def _write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p.read_text(encoding="utf-8") == text:
        return False
    p.write_text(text, encoding="utf-8")
    return True


def _img_of(s):
    """(url, credit) — ಫೈಲ್ ಅಳಿಸಿಹೋಗಿದ್ದರೆ ಖಾಲಿ."""
    pc = s.get("pic")  # ಸಂಪಾದಕರು ಕಳಿಸಿದ ಚಿತ್ರ ಮೊದಲು
    if isinstance(pc, dict) and str(pc.get("u", "")).startswith("p/") and (DOCS / pc["u"]).exists():
        return pc["u"], (pc.get("cap") or f"ಚಿತ್ರ: {pc.get('credit', '')}").strip()
    im = s.get("img")
    if isinstance(im, dict) and im.get("u"):
        u = im["u"]
        if not u.startswith("http") and not (DOCS / u).exists():
            return "", ""
        cr = im.get("cap") or (f"ಸಂಗ್ರಹ ಚಿತ್ರ: {im.get('by')} ({im.get('lic')}), ವಿಕಿಮೀಡಿಯ ಕಾಮನ್ಸ್" if im.get("by") else "")
        return u, cr
    g = s.get("gfx")
    if g and (DOCS / g).exists():
        return g, "ಸುದ್ದಿಸಾರ ಗ್ರಾಫಿಕ್"
    return "", ""


CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#121212);--ink:light-dark(#151515,#f1f1ee);--mute:light-dark(#5c5c58,#a9a9a3);--line:light-dark(#e2e1dc,#2e2e2c);--b:light-dark(#13315c,#9cc3ff);--acc:#f5a623}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.75 "Anek Kannada","Anek Latin",system-ui,sans-serif}
a{color:var(--b)}header{background:#0d1b2a;border-bottom:3px solid var(--acc)}header .w{display:flex;align-items:center;justify-content:space-between;gap:12px;padding-block:10px}
header a{color:#fff;text-decoration:none}.logo{font:800 30px/1.3 "Anek Kannada",sans-serif}.w{max-width:760px;margin:0 auto;padding-inline:18px}
nav{font-size:14px}nav a{margin-left:12px}h1,h2{font-family:"Anek Kannada","Anek Latin",sans-serif;font-weight:700;line-height:1.3}h1{font-size:30px;margin:8px 0 6px}
.k{font-size:14px;font-weight:700;color:var(--b);text-decoration:none}.m{color:var(--mute);font-size:14px;margin-bottom:14px}
figure{margin:12px 0}figure img{display:block;width:100%;height:auto;max-height:460px;object-fit:contain;background:#0d1b2a;border-radius:6px}figcaption{color:var(--mute);font-size:13px}
.en{border-left:4px solid var(--acc);background:light-dark(#fff8ec,#2a2215);padding:10px 14px;margin:20px 0;font:15px/1.6 "Anek Latin","Anek Kannada",system-ui,sans-serif}
.en b{display:block;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}.tg a{display:inline-block;margin:0 8px 6px 0;font-size:14px;text-decoration:none}
.src{color:var(--mute);font-size:13px}.own{color:#c2410c;font-weight:700}ul.l{padding:0;list-style:none}ul.l li{border-bottom:1px solid var(--line);padding:10px 0}
ul.l small{display:block;color:var(--mute)}table{border-collapse:collapse;width:100%}td{border:1px solid var(--line);padding:6px 8px;vertical-align:top}
.box{border:1px solid var(--line);border-radius:6px;padding:10px 14px;margin:16px 0}footer{border-top:1px solid var(--line);margin-top:30px;padding:18px 0;color:var(--mute);font-size:13px}"""


def _page(title, desc, canon, body, extra_head="", kw=(), img="", typ="article"):
    t = f"{title} | {NAME}" if title != NAME else NAME
    metas = [f'<meta name="description" content="{e(desc)}">', f'<link rel="canonical" href="{e(canon)}">',
             f'<meta property="og:site_name" content="{NAME}">', f'<meta property="og:type" content="{typ}">',
             f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(desc)}">',
             f'<meta property="og:url" content="{e(canon)}">', '<meta property="og:locale" content="kn_IN">']
    if kw:
        metas.append(f'<meta name="keywords" content="{e(", ".join(kw))}">')
    if img:
        metas += [f'<meta property="og:image" content="{e(_abs(img))}">', '<meta name="twitter:card" content="summary_large_image">']
    nav = "".join(f'<a href="/sec/{k}.html">{v}</a>' for k, v in list(SECS.items())[:5])
    return f"""<!DOCTYPE html>
<html lang="kn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(t)}</title>
{chr(10).join(metas)}
{extra_head}<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Anek+Kannada:wdth,wght@100,400;100,500;100,700;100,800&family=Anek+Latin:wght@400;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<header><div class="w"><a class="logo" href="/">{NAME}</a><nav>{nav}</nav></div></header>
<main class="w">
{body}
</main>
<footer><div class="w"><a href="/">{NAME}</a> · ಕನ್ನಡ ಸುದ್ದಿ ಸಂಸ್ಥೆ</div></footer>
</body>
</html>
"""


def _ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"


def story_page(s):
    sid, sec = s["id"], s.get("sec", "")
    canon = f"{SITE}/s/{sid}.html"
    body = [p for p in (s.get("body") or []) if isinstance(p, str)]
    desc = (s.get("sub") or next((p for p in body if not p.startswith(("## ","!img "))), s["t"]))[:300]
    img, cr = _img_of(s)
    tags = [t for t in (s.get("tags") or []) if isinstance(t, str)]
    own = s.get("own") or bool(MINE.search(sid))
    mod = s.get("upd") or s.get("at")
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": s["t"][:110],
          "datePublished": _dt(s["at"]).isoformat(), "dateModified": _dt(mod).isoformat(),
          "inLanguage": "kn", "mainEntityOfPage": canon, "articleSection": SECS.get(sec, sec),
          "author": {"@type": "Organization", "name": NAME, "url": SITE},
          "publisher": {"@type": "Organization", "name": NAME, "url": SITE},
          "description": desc}
    if img:
        ld["image"] = [_abs(img)]
    if tags:
        ld["keywords"] = tags
    if s.get("ens"):
        ld["abstract"] = s["ens"]
    h = [f'<a class="k" href="/sec/{e(sec)}.html">{e(SECS.get(sec, sec))}</a>', f"<h1>{e(s['t'])}</h1>",
         f'<div class="m">{"<span class=own>ಸುದ್ದಿಸಾರ ವರದಿ</span> · " if own else ""}{e(s.get("dl"))}{" · " if s.get("dl") else ""}'
         f'<time datetime="{e(_dt(s["at"]).isoformat())}">{e(_kdate(s["at"]))}</time></div>']
    if img:
        full = isinstance(s.get("pic"), dict) and s["pic"].get("full")
        h.append(f'<figure><img src="{e(_abs(img))}" alt="{e(s["t"])}" loading="eager"{' style="max-height:none"' if full else ''}><figcaption>{e(cr)}</figcaption></figure>')
    eu = (s.get("embed") or {}).get("u", "") if isinstance(s.get("embed"), dict) else ""
    if re.match(r"^https://gamma\.app/embed/[\w-]+$", eu):
        vu = eu.replace("/embed/", "/docs/")
        h.append(f'<p style="text-align:center;margin:14px 0"><a href="{e(vu)}" target="_blank" rel="noopener" style="display:inline-block;background:#f59e0b;color:#0d1b2a;font-weight:700;padding:10px 22px;border-radius:999px;text-decoration:none">ಪ್ರಸ್ತುತಿ ನೋಡಿ ↗</a></p>')
    if s.get("sub"):
        h.insert(2, f'<p class="m" style="font-size:18px">{e(s["sub"])}</p>')
    if s.get("kick"):  # ಸಂಪಾದಕರ ಶೀರ್ಷಿಕೆ ಮೇಲಿನ ಸಾಲು
        h.insert(1, f'<p class="m" style="color:#e8740c;font-weight:700;margin:6px 0 0">{e(s["kick"])}</p>')
    hl = [x for x in (s.get("hl") or []) if isinstance(x, str)]
    if hl:
        h.append('<p class="m">' + " | ".join(e(x) for x in hl) + "</p>")
    for p in body:
        m = re.match(r"^!img (p/[\w-]+\.jpg)\|(.*)$", p)
        if m and (DOCS / m.group(1)).exists():
            h.append(f'<figure><img src="{e(_abs(m.group(1)))}" alt="" loading="lazy"><figcaption>{e(m.group(2))}</figcaption></figure>')
        elif not p.startswith("!img "):
            h.append(f"<h2>{e(p[3:])}</h2>" if p.startswith("## ") else f"<p>{e(p)}</p>")
    for b in s.get("extra") or []:
        if not isinstance(b, dict):
            continue
        S = lambda xs: [x for x in xs or [] if isinstance(x, str)]
        if b.get("box"):
            h.append(f'<div class="box"><b>{e(b["box"])}</b><ul>' + "".join(f"<li>{e(x)}</li>" for x in S(b.get("items"))) + "</ul></div>")
        elif b.get("h"):
            h.append(f"<h2>{e(b['h'])}</h2>")
        elif b.get("p"):
            h.append(f"<p>{e(b['p'])}</p>")
        elif b.get("bx"):
            h.append(f'<div class="box"><b>{e(b["bx"])}</b>' + "".join(f"<p>{e(x)}</p>" for x in S(b.get("ps"))) + ("<ul>" + "".join(f"<li>{e(x)}</li>" for x in S(b.get("ul"))) + "</ul>" if b.get("ul") else "") + "</div>")
        elif b.get("stats"):
            h.append(f'<div class="box"><b>{e(b.get("t") or "")}</b><ul>' + "".join(f"<li>{e(x[0])}: {e(x[1])}</li>" for x in b["stats"] if isinstance(x, list) and len(x) == 2) + "</ul></div>")
        elif b.get("cols"):
            h.append(f'<div class="box"><b>{e(b.get("t") or "")}</b>' + "".join(f"<p><b>{e(c.get('h') or '')}</b></p><ul>" + "".join(f"<li>{e(x)}</li>" for x in S(c.get("ul"))) + "</ul>" for c in b["cols"] if isinstance(c, dict)) + "</div>")
        elif b.get("tl"):
            h.append("<ul>" + "".join(f"<li><b>{e(x.get('y') or '')}: {e(x.get('h') or '')}</b> {e(x.get('p') or '')}</li>" for x in b["tl"] if isinstance(x, dict)) + "</ul>")
        elif b.get("tbl"):
            h.append("<table>" + "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in b["tbl"] if isinstance(r, list)) + "</table>")
        elif b.get("qa"):
            h.append("".join(f"<p><b>{e(x.get('q') or '')}</b><br>{e(x.get('a') or '')}</p>" for x in b["qa"] if isinstance(x, dict)))
        elif b.get("src"):
            h.append(f'<p class="src">{e(b["src"])}</p>')
    pts = [p for p in (s.get("pts") or []) if isinstance(p, str)]
    if pts:
        h.append('<div class="box"><b>ಮುಖ್ಯಾಂಶಗಳು</b><ul>' + "".join(f"<li>{e(p)}</li>" for p in pts) + "</ul></div>")
    if s.get("ens"):
        h.append(f'<div class="en" lang="en"><b>In English</b>{e(s["ens"])}</div>')
    if tags:
        h.append('<p class="tg">' + "".join(f'<a href="{e(tag_url(t))}">#{e(t)}</a>' for t in tags) + "</p>")
    if not own and s.get("src"):
        h.append(f'<p class="src">ಮೂಲ: {e(", ".join(x for x in s["src"] if isinstance(x, str)))}</p>')
    h.append(f'<p><a href="/#story-{e(sid)}">ಸುದ್ದಿಸಾರದಲ್ಲಿ ಓದಿ</a> · <a href="/sec/{e(sec)}.html">{e(SECS.get(sec, sec))}: ಇನ್ನಷ್ಟು ಸುದ್ದಿ</a></p>')
    return _page(s["t"], desc, canon, "\n".join(h), _ld(ld), tags, img)


def pkg_page(p):
    pid = p["id"]
    canon = f"{SITE}/k/{pid}.html"
    h = ['<a class="k" href="/#samagra">ನ್ಯೂಸ್+</a>', f"<h1>{e(p['t'])}</h1>"]
    if p.get("sub"):
        h.append(f'<p class="m" style="font-size:18px">{e(p["sub"])}</p>')
    h.append(f'<div class="m"><time datetime="{e(_dt(p["at"]).isoformat())}">{e(_kdate(p["at"]))}</time></div>')
    img, cr = _img_of(p)
    if img:
        h.append(f'<figure><img src="{e(_abs(img))}" alt="{e(p["t"])}"><figcaption>{e(cr)}</figcaption></figure>')
    txt = []
    for b in p.get("blocks") or []:
        if not isinstance(b, dict):
            continue
        if b.get("by"):
            h.append(f'<p class="m">{e(b["by"])}</p>')
        if b.get("h"):
            h.append(f"<h2>{e(b['h'])}</h2>")
        if b.get("k"):
            h.append(f"<p><b>{e(b['k'])}</b></p>")
        if b.get("p"):
            h.append(f"<p>{e(b['p'])}</p>"); txt.append(b["p"])
        if b.get("stats"):
            h.append('<ul>' + "".join(f"<li><b>{e(a)}</b> {e(c)}</li>" for a, c in b["stats"]) + "</ul>")
        if b.get("ul"):
            h.append('<ul>' + "".join(f"<li>{e(x)}</li>" for x in b["ul"]) + "</ul>")
        if b.get("tbl"):
            h.append('<table>' + "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in b["tbl"]) + "</table>")
        if b.get("box"):
            h.append(f'<div class="box"><b>{e(b["box"])}</b><ul>' + "".join(
                f"<li><b>{e(a)}</b> {e(c)}</li>" for a, c in (b.get("items") or [])) + "</ul></div>")
    for key, lab in (("what", "ಏನಾಯಿತು"), ("keys", "ಮುಖ್ಯಾಂಶಗಳು"), ("background", "ಹಿನ್ನೆಲೆ"), ("why", "ಏಕೆ ಮುಖ್ಯ"), ("next", "ಮುಂದೇನು")):
        v = [x for x in (p.get(key) or []) if isinstance(x, str)]
        if v:
            h.append(f"<h2>{lab}</h2>" + "".join(f"<p>{e(x)}</p>" for x in v)); txt += v
    if p.get("timeline"):
        h.append("<h2>ಘಟನಾವಳಿ</h2><ul>" + "".join(f"<li><b>{e(x.get('d'))}</b> {e(x.get('e'))}</li>" for x in p["timeline"] if isinstance(x, dict)) + "</ul>")
    if p.get("voices"):
        h.append("<h2>ಯಾರು ಏನು ಹೇಳಿದರು</h2>" + "".join(f"<p><b>{e(x.get('who'))}:</b> {e(x.get('said'))}</p>" for x in p["voices"] if isinstance(x, dict)))
    if p.get("pod"):
        h.append("<h2>ಪಾಡ್‌ಕಾಸ್ಟ್‌ಗಳಲ್ಲಿ ಚರ್ಚೆ</h2>" + "".join(f"<p>{e(x)}</p>" for x in p["pod"] if isinstance(x, str))
                 + "<p class=src>ಮೂಲ: " + ", ".join((f'<a href="{e(r["u"])}" rel="nofollow noopener" target="_blank">{e(r["show"])}: {e(r["ep"])}</a>' if r.get("u") else f'{e(r.get("show"))}: {e(r.get("ep"))}') for r in (p.get("podsrc") or []) if isinstance(r, dict)) + " (Particle ಮೂಲಕ)</p>")
    if p.get("react"):
        h.append("<h2>ಜಾಲತಾಣಗಳಲ್ಲಿ ಪ್ರತಿಕ್ರಿಯೆ</h2>" + "".join(f"<p>{e(x)}</p>" for x in p["react"] if isinstance(x, str))
                 + "<p><small>ಸಾಮಾಜಿಕ ಜಾಲತಾಣಗಳ ಪೋಸ್ಟ್‌ಗಳ ಸಾರ; ಇವು ಬಳಕೆದಾರರ ಹೇಳಿಕೆಗಳು, ಪರಿಶೀಲಿತ ಸುದ್ದಿಯಲ್ಲ.</small></p>")
    if p.get("ens"):
        h.append(f'<div class="en" lang="en"><b>In English</b>{e(p["ens"])}</div>')
    tags = [t for t in (p.get("tags") or []) if isinstance(t, str)]
    if tags:
        h.append('<p class="tg">' + "".join(f'<a href="{e(tag_url(t))}">#{e(t)}</a>' for t in tags) + "</p>")
    h.append(f'<p><a href="/#pkg-{e(pid)}">ಸುದ್ದಿಸಾರದಲ್ಲಿ ಓದಿ</a></p>')
    desc = (p.get("sub") or (txt[0] if txt else p["t"]))[:300]
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": p["t"][:110],
          "datePublished": _dt(p["at"]).isoformat(), "dateModified": _dt(p.get("upd") or p["at"]).isoformat(),
          "inLanguage": "kn", "mainEntityOfPage": canon, "description": desc,
          "author": {"@type": "Organization", "name": NAME, "url": SITE},
          "publisher": {"@type": "Organization", "name": NAME, "url": SITE}}
    if img:
        ld["image"] = [_abs(img)]
    if tags:
        ld["keywords"] = tags
    return _page(p["t"], desc, canon, "\n".join(h), _ld(ld), tags, img)


def list_page(title, canon, items, intro="", noindex=False):
    li = "".join(f'<li><a href="/s/{e(s["id"])}.html">{e(s["t"])}</a><small>{e(SECS.get(s.get("sec"), ""))} · {e(_kdate(s["at"]))}</small></li>' for s in items)
    body = f"<h1>{e(title)}</h1>{intro}<ul class=l>{li}</ul>"
    extra = '<meta name="robots" content="noindex,follow">\n' if noindex else ""
    return _page(title, f"{title}: {NAME} ಸುದ್ದಿಗಳು", canon, body, extra, typ="website")


def _load_archive():
    arch = {}
    for f in sorted(ARCH.glob("*.json")):
        try:
            arch.update(json.loads(f.read_text(encoding="utf-8")))
        except Exception as ex:
            print("  ! ಆರ್ಕೈವ್ ಓದಲಾಗಲಿಲ್ಲ", f.name, ex)
    return arch


def _save_archive(arch):
    by = {}
    for sid, s in arch.items():
        by.setdefault(_dt(s["at"]).astimezone(IST).strftime("%Y-%m"), {})[sid] = s
    for f in ARCH.glob("*.json"):
        if f.stem not in by:
            f.unlink()
    for m, d in by.items():
        _write(ARCH / f"{m}.json", json.dumps(dict(sorted(d.items())), ensure_ascii=False, indent=0) + "\n")


def build():
    news = json.loads((DOCS / "news.json").read_text(encoding="utf-8"))
    cur = [s for s in news.get("stories", []) if s.get("id") and s.get("t") and s.get("at")]
    pk = json.loads((DOCS / "samagra.json").read_text(encoding="utf-8")).get("packages", []) if (DOCS / "samagra.json").exists() else []
    arch = _load_archive()
    cur_ids = {s["id"] for s in cur}
    # ವಿಶೇಷ ವಿಭಾಗದ ಹಳೆಯ ಸುದ್ದಿಗಳು 150 ಮಿತಿ ಮೀರಿ ಉಳಿಯುತ್ತವೆ; ಅವುಗಳ ದಿನಾಂಕದಿಂದ ಆರ್ಕೈವ್ ಸುದ್ದಿಗಳು ತೆಗೆದದ್ದೆಂದು ಎಣಿಸಬಾರದು
    oldest = min((_dt(s["at"]) for s in cur if s.get("sec") != "vishesha"), default=datetime.now(IST))
    gone = [sid for sid, s in arch.items() if sid not in cur_ids and _dt(s["at"]) >= oldest]
    for sid in gone:  # ಉದ್ದೇಶಪೂರ್ವಕವಾಗಿ ತೆಗೆದ ಸುದ್ದಿ
        arch.pop(sid, None)
    for s in cur:
        arch[s["id"]] = {k: s[k] for k in KEEP_FIELDS if k in s}
    _save_archive(arch)
    # ಜ.3 ಅವರ ಕೋರಿಕೆ ("ಕನಿಷ್ಠ ಒಂದು ವಾರವಾದರೂ ಇರಲಿ"): news.json ನಿಂದ ಹೊರಬಿದ್ದ ಕಳೆದ 7 ದಿನಗಳ ಸುದ್ದಿ docs/older.json ನಲ್ಲಿ; ಮುಖಪುಟ ಹಿನ್ನೆಲೆಯಲ್ಲಿ ತರಿಸುತ್ತದೆ
    wk = datetime.now(IST) - timedelta(days=7)
    older = sorted((s for sid, s in arch.items() if sid not in cur_ids and _dt(s["at"]) >= wk), key=lambda s: _dt(s["at"]), reverse=True)
    _write(DOCS / "older.json", json.dumps({"updated": datetime.now(IST).isoformat(timespec="seconds"), "stories": older}, ensure_ascii=False, separators=(",", ":")) + "\n")

    stories = sorted(arch.values(), key=lambda s: _dt(s["at"]), reverse=True)
    n_new = 0
    want = set()
    for s in stories:
        want.add(f"{s['id']}.html")
        n_new += _write(DOCS / "s" / f"{s['id']}.html", story_page(s))
    for f in (DOCS / "s").glob("*.html"):
        if f.name not in want:
            f.unlink()
    kwant = set()
    for p in pk:
        if p.get("id") and p.get("t") and p.get("at"):
            kwant.add(f"{p['id']}.html")
            n_new += _write(DOCS / "k" / f"{p['id']}.html", pkg_page(p))
    for f in (DOCS / "k").glob("*.html") if (DOCS / "k").exists() else []:
        if f.name not in kwant:
            f.unlink()
    for k, v in SECS.items():
        items = [s for s in stories if s.get("sec") == k][:60]
        _write(DOCS / "sec" / f"{k}.html", list_page(v, f"{SITE}/sec/{k}.html", items))
    tagmap = {}
    for s in stories:
        for t in s.get("tags") or []:
            if isinstance(t, str) and t:
                tagmap.setdefault(_slug(t), (t, []))[1].append(s)
    twant = set()
    for sl, (t, items) in tagmap.items():
        twant.add(f"{sl}.html")
        _write(DOCS / "t" / f"{sl}.html", list_page(f"#{t}", f"{SITE}{tag_url(t)}", items[:60], noindex=len(items) < 2))
    for f in (DOCS / "t").glob("*.html") if (DOCS / "t").exists() else []:
        if f.name not in twant:
            f.unlink()

    # ಸೈಟ್‌ಮ್ಯಾಪ್
    upd = _dt(news.get("updated") or datetime.now(IST).isoformat()).isoformat()
    rows = [(f"{SITE}/", upd)]
    rows += [(f"{SITE}/sec/{k}.html", upd) for k in SECS]
    rows += [(f"{SITE}/k/{p['id']}.html", _dt(p.get("upd") or p["at"]).isoformat()) for p in pk if p.get("id") and p.get("at")]
    rows += [(f"{SITE}/s/{s['id']}.html", _dt(s.get("upd") or s["at"]).isoformat()) for s in stories]
    rows += [(f"{SITE}{tag_url(t)}", _dt(items[0]["at"]).isoformat()) for t, items in tagmap.values() if len(items) >= 2]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{e(u)}</loc><lastmod>{m}</lastmod></url>" for u, m in rows]
    sm.append("</urlset>")
    _write(DOCS / "sitemap.xml", "\n".join(sm) + "\n")
    cut = datetime.now(IST) - timedelta(hours=48)
    fresh = [s for s in stories if _dt(s["at"]) >= cut][:1000] + \
            [dict(p, _k=1) for p in pk if p.get("at") and _dt(p["at"]) >= cut]
    ns = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">']
    for s in fresh:
        loc = f"{SITE}/{'k' if s.get('_k') else 's'}/{s['id']}.html"
        ns.append(f"<url><loc>{e(loc)}</loc><news:news><news:publication><news:name>{NAME}</news:name>"
                  f"<news:language>kn</news:language></news:publication><news:publication_date>{_dt(s['at']).isoformat()}"
                  f"</news:publication_date><news:title>{e(s['t'])}</news:title></news:news></url>")
    ns.append("</urlset>")
    _write(DOCS / "news-sitemap.xml", "\n".join(ns) + "\n")
    _write(DOCS / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/news-sitemap.xml\n")
    print(f"SEO: ಸುದ್ದಿ ಪುಟ {len(stories)} (ಹೊಸ/ಬದಲಾದ {n_new}), ತೆಗೆದದ್ದು {len(gone)}, ಸಮಗ್ರ {len(kwant)}, "
          f"ಟ್ಯಾಗ್ ಪುಟ {len(tagmap)}, ನ್ಯೂಸ್ ಸೈಟ್‌ಮ್ಯಾಪ್ {len(fresh)}")


if __name__ == "__main__":
    build()
