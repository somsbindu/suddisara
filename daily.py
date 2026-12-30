"""ಮೇಲ್ಭಾಗದ ದಿನದ ಫಲಕ: docs/daily.json (ದಿನಕ್ಕೊಮ್ಮೆ, ಬೆಳಗ್ಗೆ 8).

- ಇಂದಿನ ದಿನ ವಿಶೇಷ ಮತ್ತು ಇತಿಹಾಸದಲ್ಲಿ ಇಂದು: ಗ್ರಾಕ್ (ರಹಸ್ಯ SAMITE), ದಿನಕ್ಕೆ ಒಂದು ಕರೆ.
  ಗ್ರಾಕ್ ತಾನು ಖಚಿತವಿಲ್ಲ ಎಂದದ್ದು, ವರ್ಷ ತಪ್ಪಿದ್ದು, ಕನ್ನಡ ಇಲ್ಲದ್ದು ಬಿಡಲಾಗುತ್ತದೆ.
- ಹವಾಮಾನ: Open-Meteo (ಉಚಿತ, ಕೀ ಇಲ್ಲ), ಬೆಂಗಳೂರು. ಅಂಕಿಗಳು ನಿಜವಾದ ಮುನ್ಸೂಚನೆಯಿಂದ.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "daily.json"
IST = timezone(timedelta(hours=5, minutes=30))
MON_KN = ["ಜನವರಿ", "ಫೆಬ್ರವರಿ", "ಮಾರ್ಚ್", "ಏಪ್ರಿಲ್", "ಮೇ", "ಜೂನ್", "ಜುಲೈ", "ಆಗಸ್ಟ್", "ಸೆಪ್ಟೆಂಬರ್", "ಅಕ್ಟೋಬರ್", "ನವೆಂಬರ್", "ಡಿಸೆಂಬರ್"]
WMO = {0: "ಶುಭ್ರ ಆಕಾಶ", 1: "ಬಹುತೇಕ ಶುಭ್ರ", 2: "ಭಾಗಶಃ ಮೋಡ", 3: "ಮೋಡ ಕವಿದ ವಾತಾವರಣ", 45: "ಮಂಜು", 48: "ಮಂಜು",
       51: "ತುಂತುರು ಮಳೆ", 53: "ತುಂತುರು ಮಳೆ", 55: "ತುಂತುರು ಮಳೆ", 61: "ಲಘು ಮಳೆ", 63: "ಮಳೆ", 65: "ಭಾರಿ ಮಳೆ",
       80: "ಅಲ್ಲಲ್ಲಿ ಮಳೆ", 81: "ಮಳೆ", 82: "ಭಾರಿ ಮಳೆ", 95: "ಗುಡುಗು ಸಹಿತ ಮಳೆ", 96: "ಗುಡುಗು ಸಹಿತ ಮಳೆ", 99: "ಗುಡುಗು ಸಹಿತ ಮಳೆ"}
KN = re.compile(r"[\u0C80-\u0CFF]")
KN_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")


def weather(today):
    r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=30, params={
        "latitude": 12.97, "longitude": 77.59, "timezone": "Asia/Kolkata", "forecast_days": 1,
        "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max"})
    r.raise_for_status()
    d = r.json()["daily"]
    if d["time"][0] != today.isoformat():
        raise ValueError(f"ಹವಾಮಾನ ದಿನಾಂಕ ಹೊಂದುತ್ತಿಲ್ಲ: {d['time'][0]}")
    code = int(d["weathercode"][0])
    return {"city": "ಬೆಂಗಳೂರು", "cond": WMO.get(code, WMO.get(code // 10 * 10, "")),
            "max": round(d["temperature_2m_max"][0]), "min": round(d["temperature_2m_min"][0]),
            "rain": d.get("precipitation_probability_max", [None])[0], "src": "Open-Meteo"}


def _clean(t):
    import update_news as u
    t = (t or "").translate(KN_DIGITS).strip()
    for f in (u.fix_terms, u.fix_zwnj):
        try:
            t = f(t)
        except Exception:
            pass
    return t


def grok(today):
    key = os.environ.get("SUDDI_DAILY_KEY")
    if not key:
        raise RuntimeError("SAMITE ಕೀ ಇಲ್ಲ")
    en_date = f"{today.day} {today.strftime('%B')}"
    prompt = (
        f"Today is {en_date} {today.year} (India). Return JSON only, no prose:\n"
        '{"date":"<day> <Month>","special":{"kn":"","en":"","sure":true},"history":[{"year":0,"kn":"","en":"","sure":true}]}\n'
        f"special: one observance or notable day that is officially or widely marked on {en_date} every year "
        "Check in this order: days the Karnataka government marks (for example the jayanti of a Kannada poet or saint, observed as a state day), "
        "Indian national days, then international UN days. If none is well established, set special to null.\n"
        f"history: 2 well-known, verifiable events that happened on {en_date} (exact day and month), including births or deaths of "
        "famous people. Karnataka first, then India, then major world events. Year must be exact.\n"
        "kn: one short Kannada sentence (max 14 words), plain newspaper Kannada, English numerals only (0-9), "
        "no Kannada digits. en: the same fact in English. sure: false if you are not certain of the date or facts. "
        "Never invent. If unsure about an item, leave it out."
    )
    r = requests.post("https://api.x.ai/v1/chat/completions", timeout=120,
                      headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                      json={"model": os.environ.get("SUDDI_DAILY_MODEL", "grok-4.5"), "temperature": 0,
                            "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    j = r.json()
    txt = j["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", txt, re.S)
    res = json.loads(m.group(0))
    print("  ~ ಗ್ರಾಕ್ ಟೋಕನ್:", j.get("usage"))
    if (res.get("date") or "").strip().lower() != en_date.lower():
        print("  ! ಗ್ರಾಕ್ ದಿನಾಂಕ ಹೊಂದುತ್ತಿಲ್ಲ:", res.get("date"))
        return None, []
    sp = res.get("special")
    special = None
    if isinstance(sp, dict) and sp.get("sure") is True and KN.search(sp.get("kn") or ""):
        special = {"kn": _clean(sp["kn"]), "en": (sp.get("en") or "").strip()}
    hist = []
    for h in res.get("history") or []:
        try:
            y = int(h.get("year"))
        except Exception:
            continue
        if h.get("sure") is True and 1 <= y < today.year and KN.search(h.get("kn") or ""):
            hist.append({"year": y, "kn": _clean(h["kn"]), "en": (h.get("en") or "").strip()})
    return special, sorted(hist, key=lambda x: x["year"])[:2]


def main():
    now = datetime.now(IST)
    today = now.date()
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    if os.environ.get("SUDDI_DAILY_IF_MISSING") and old.get("date") == today.isoformat():
        print("ಇಂದಿನ ಫಲಕ ಆಗಲೇ ಇದೆ, ಏನೂ ಮಾಡುವುದಿಲ್ಲ.")
        return
    out = {"date": today.isoformat(), "label": f"{today.day} {MON_KN[today.month - 1]} {today.year}",
           "made": now.isoformat(timespec="seconds")}
    try:
        out["weather"] = weather(today)
    except Exception as e:
        print("  ! ಹವಾಮಾನ ಸಿಗಲಿಲ್ಲ:", e)
    try:
        sp, hist = grok(today)
        if sp:
            out["special"] = sp
        if hist:
            out["history"] = hist
    except Exception as e:
        print("  ! ಗ್ರಾಕ್ ಹಂತ ಬಿಡಲಾಗಿದೆ:", e)
    if old.get("date") == out["date"]:  # ಇಂದೇ ಮತ್ತೆ ಓಡಿದರೆ ಸಿಗದ ಭಾಗ ಹಳೆಯದರಿಂದ
        for k in ("special", "history", "weather"):
            if k not in out and old.get(k):
                out[k] = old[k]
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("ದಿನದ ಫಲಕ:", json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
