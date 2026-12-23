"""ಬಣ್ಣದ ಆಯ್ಕೆಗಳ ಮಾದರಿ ಚಿತ್ರಗಳು (ಎಐ ಇಲ್ಲ, ಖರ್ಚಿಲ್ಲ). preview/ ಫೋಲ್ಡರ್‌ಗೆ."""
import functools, http.server, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

THEMES = {
    "0-now": "",
    "1-saffron-navy": ":root{--brand:#13315c;--brandt:light-dark(#13315c,#9cc3ff);--acc:#f5a623;--alt:#c2410c;--blk:#0d1b2a}"
                      ".vs div{background:#fdeccc}.vs div+div{background:#dde6f3}",
    "2-yellow-red": ":root{--brand:#b3121b;--brandt:light-dark(#b3121b,#ff9a9a);--acc:#ffcc00;--alt:#1e3a8a;--blk:#1a1a1a}"
                    ".vs div{background:#fff3c4}.vs div+div{background:#fbdcdc}",
    "3-blue": ":root{--brand:#0a4d8c;--brandt:light-dark(#0a4d8c,#8ecbff);--acc:#7fd1ff;--alt:#d9480f;--blk:#10202f}"
              ".vs div{background:#dcefff}.vs div+div{background:#ffe8d9}",
}
out = Path("preview"); out.mkdir(exist_ok=True)
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory="docs")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, css in THEMES.items():
        for dev, vp in (("desktop", {"width": 1280, "height": 1100}), ("phone", {"width": 412, "height": 900})):
            pg = b.new_page(viewport=vp, device_scale_factor=1, color_scheme="light")
            pg.goto("http://127.0.0.1:8765/index.html", wait_until="networkidle")
            if css:
                pg.add_style_tag(content=css)
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(out / f"{name}-{dev}.png"), type="png")
            pg.close()
    b.close()
print("ok", sorted(x.name for x in out.iterdir()))
