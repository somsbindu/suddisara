"""AllNewsAPI ಪರೀಕ್ಷೆ (ದೋಷ ಹುಡುಕಾಟ). ಓದುವುದು ಮಾತ್ರ. ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import json, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, ".")
import allnews, update_news as u
def show(lab, d):
    a = (d or {}).get("articles") or []
    print(f"== {lab}: total {(d or {}).get('totalArticles')} got {len(a)}")
    for x in a[:6]:
        print("  ", x.get("publishedAt"), (x.get("source") or {}).get("url"), "|", (x.get("url") or "")[:90], "|", (x.get("title") or "")[:70])
P = ",".join(allnews.PUBLISHERS)
show("headlines in +pub", allnews._get("/headlines", publisher=P, country="in", max=20))
show("headlines pub only", allnews._get("/headlines", publisher=P, max=20))
show("search OR +pub", allnews._get("/search", publisher=P, q="Karnataka OR Bengaluru", max=20))
show("search in+pub no q", allnews._get("/search", publisher=P, country="in", max=20))
show("search pub www", allnews._get("/search", publisher="www.hindustantimes.com,www.thefederal.com", max=20))
print("MAX_AGE", u.MAX_AGE_HOURS)
