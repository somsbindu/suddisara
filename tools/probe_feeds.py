"""ಇಂಡಿಯನ್ ಎಕ್ಸ್‌ಪ್ರೆಸ್, ನ್ಯೂಸ್18 ಫೀಡ್‌ಗಳು ಏಕೆ 403 ಕೊಡುತ್ತಿವೆ ಎಂದು ನೋಡುವ ಪರೀಕ್ಷೆ (ಎಐ ಇಲ್ಲ, ಖರ್ಚಿಲ್ಲ)."""
import re, time, requests, feedparser

UAS = {
    "old": "Mozilla/5.0 (compatible; SuddisaraBot/1.0; personal non-commercial news reader)",
    "feedbot": "SuddisaraBot/1.0 (+https://github.com/somsbindu/suddisara; RSS reader)",
}
URLS = [
    "https://indianexpress.com/section/india/feed/",
    "https://indianexpress.com/feed/",
    "https://www.news18.com/rss/india.xml",
    "https://www.news18.com/commonfeeds/v1/eng/rss/india.xml",
]
for host in ("https://indianexpress.com/robots.txt", "https://www.news18.com/robots.txt"):
    try:
        r = requests.get(host, headers={"User-Agent": UAS["feedbot"]}, timeout=20)
        lines = [l for l in r.text.splitlines() if re.search(r"(?i)user-agent|disallow.*(feed|rss)|crawl-delay", l)]
        print("ROBOTS", host, r.status_code, lines[:25])
    except Exception as e:
        print("ROBOTS", host, "ERR", e)
for rnd in range(3):
    for u in URLS:
        for name, ua in UAS.items():
            hdr = {"User-Agent": ua, "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.5"}
            try:
                r = requests.get(u, headers=hdr, timeout=25)
                h = {k: v for k, v in r.headers.items() if k.lower() in ("server", "cf-ray", "x-cache", "x-akamai-transformed", "akamai-grn", "x-amz-cf-id", "retry-after", "content-type", "via")}
                n = len(feedparser.parse(r.content).entries) if r.status_code == 200 else 0
                body = re.sub(r"\s+", " ", r.text[:300]) if r.status_code != 200 else ""
                print(f"R{rnd} {r.status_code} items={n} ua={name} {u} {h} {body}")
            except Exception as e:
                print(f"R{rnd} ERR ua={name} {u} {e}")
            time.sleep(2)
    time.sleep(20)
