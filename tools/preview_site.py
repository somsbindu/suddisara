"""ಸೈಟಿನ ಈಗಿನ docs/ ಪುಟದ ಚಿತ್ರ (ಪರಿಶೀಲನೆಗೆ, ಖರ್ಚಿಲ್ಲ)."""
import functools, http.server, json, threading
from playwright.sync_api import sync_playwright
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory="docs")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8767), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
d = json.load(open("docs/news.json", encoding="utf-8"))
sid = next((s["id"] for s in d["stories"] if s.get("keys") and s.get("img")), d["stories"][0]["id"])
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, h in (("home", ""), ("story", "#story-" + sid), ("vanijya", "#vanijya"), ("kride", "#kride"), ("videsha", "#videsha")):
        for dev, vp in (("wide", {"width": 1920, "height": 1300}), ("desktop", {"width": 1280, "height": 1400}), ("phone", {"width": 412, "height": 1600})):
            pg = b.new_page(viewport=vp, color_scheme="light")
            pg.goto("http://127.0.0.1:8767/index.html" + h, wait_until="networkidle")
            pg.wait_for_timeout(2500)
            pg.screenshot(path=f"preview/site-{name}-{dev}.png")
            pg.close()
    b.close()
print("ok")
