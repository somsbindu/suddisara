"""ನೇರ ಸೈಟನ್ನು ಐಫೋನ್ ರೀತಿಯಲ್ಲಿ (ಡಾರ್ಕ್ ಮೋಡ್) ನೋಡುವ ಪರೀಕ್ಷೆ (ಎಐ ಇಲ್ಲ, ಖರ್ಚಿಲ್ಲ)."""
import urllib.request, time
from playwright.sync_api import sync_playwright
URL = "https://somsbindu.github.io/suddisara/"
html = urllib.request.urlopen(URL + "?t=" + str(int(time.time()))).read().decode("utf-8")
print("LIVE has light-fix:", ":root,:root[data-theme=dark]{color-scheme:light}" in html, "| has scard:", "function scard(" in html, "| len", len(html))
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ("dark", "light"):
        ctx = b.new_context(**p.devices["iPhone 13"], color_scheme=scheme)
        pg = ctx.new_page()
        pg.goto(URL, wait_until="networkidle")
        pg.wait_for_timeout(2000)
        bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
        nav = pg.evaluate("(()=>{const a=document.querySelector('#nav a[aria-current]');return a?getComputedStyle(a).backgroundColor:'-'})()")
        print("SCHEME", scheme, "body bg", bg, "| current nav", nav)
        pg.screenshot(path=f"preview/live-iphone-{scheme}.png")
        ctx.close()
    b.close()
