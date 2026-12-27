"""preview/mock/*.html ಪುಟಗಳ ಚಿತ್ರ (ಎಐ ಇಲ್ಲ, ಖರ್ಚಿಲ್ಲ)."""
import functools, http.server, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory="preview/mock")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8766), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch()
    for name in ("site/index.html#x", "site/index.html#story-20261227-0859-d47946"):
        for dev, vp, full in (("desktop", {"width": 1280, "height": 1000}, False), ("phone", {"width": 412, "height": 900}, True)):
            pg = b.new_page(viewport=vp, color_scheme="light")
            pg.goto(f"http://127.0.0.1:8766/{name}", wait_until="networkidle")
            pg.wait_for_timeout(1500)
            pg.screenshot(path=f"preview/mock-{('pts-story' if 'story-' in name else 'pts-home')}-{dev}.png", full_page=full)
            pg.close()
    b.close()
print("ok")
