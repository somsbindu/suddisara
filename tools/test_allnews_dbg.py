import sys; sys.path.insert(0, ".")
import allnews
for pub in ("thefederal.com", "firstpost.com", "tribuneindia.com"):
    for extra in ({"country": "in"}, {}):
        d = allnews._get("/search", publisher=pub, max=3, sortby="publishedAt", **extra)
        a = (d or {}).get("articles") or []
        print(pub, extra, (d or {}).get("totalArticles"), [x.get("publishedAt") for x in a])
