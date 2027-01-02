"""ಸುದ್ದಿಸಾರ: RSS ಮೂಲಗಳಿಂದ ಸುದ್ದಿ ತರಿಸಿ, Claude ಎಪಿಐ ಮೂಲಕ ಕನ್ನಡ ವರದಿ ಬರೆದು docs/news.json ಗೆ ಸೇರಿಸುತ್ತದೆ.

ಪ್ರತಿ ಓಟ (run):
  1. feeds.json ನ ಎಲ್ಲ RSS ಮೂಲಗಳಿಂದ ಕಳೆದ ಕೆಲವು ಗಂಟೆಗಳ ಸುದ್ದಿ ತಲೆಬರಹಗಳನ್ನು ತರಿಸುತ್ತದೆ.
  2. ಹಿಂದೆ ನೋಡಿದ ಲಿಂಕ್‌ಗಳನ್ನು ಬಿಡುತ್ತದೆ (state/seen.json).
  3. ಒಂದು Claude ಕರೆ: ಒಂದೇ ಘಟನೆಯ ಸುದ್ದಿಗಳನ್ನು ಗುಂಪು ಮಾಡಿ, ಮುಖ್ಯವಾದ ಕೆಲವನ್ನು ಆರಿಸುತ್ತದೆ.
  4. ಆರಿಸಿದ ಪ್ರತಿ ಸುದ್ದಿಗೆ ಮೂಲ ಲೇಖನದ ಪಠ್ಯ ತರಿಸಿ, Claude ಹೊಸದಾಗಿ 100–200 ಪದಗಳ ಕನ್ನಡ ವರದಿ ಬರೆಯುತ್ತದೆ.
  5. ಹೊಸ ವರದಿಗಳನ್ನು docs/news.json ಮೇಲ್ಭಾಗಕ್ಕೆ ಸೇರಿಸಿ, ಗರಿಷ್ಠ 150 ಸುದ್ದಿ ಇಟ್ಟುಕೊಳ್ಳುತ್ತದೆ.

ಬೇಕಾದದ್ದು: ANTHROPIC_API_KEY (GitHub Secrets ನಲ್ಲಿ). ಇತರ ಐಚ್ಛಿಕ ಸೆಟ್ಟಿಂಗ್‌ಗಳು ಕೆಳಗೆ (env).
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import anthropic
import feedparser
import requests
import trafilatura

ROOT = Path(__file__).resolve().parent
FEEDS_FILE = ROOT / "feeds.json"
NEWS_FILE = ROOT / "docs" / "news.json"
SEEN_FILE = ROOT / "state" / "seen.json"
RUN_FILE = ROOT / "state" / "last_run.json"  # ಕೊನೆಯ ಓಟದ ವರದಿ (ದೋಷಗಳು, ಖರ್ಚು)

# ---- ಸೆಟ್ಟಿಂಗ್‌ಗಳು (GitHub workflow ನಲ್ಲಿ ಬದಲಿಸಬಹುದು) ----
# SUDDI_PROVIDER: "anthropic" (Claude ಎಪಿಐ) ಅಥವಾ "openai" (TensorFactory ನಂತಹ OpenAI ಮಾದರಿಯ ಎಪಿಐ)
PROVIDER = os.environ.get("SUDDI_PROVIDER", "anthropic").strip().lower()
BASE_URL = os.environ.get("SUDDI_BASE_URL", "https://api.tensorfactory.ai/v1").rstrip("/")
DEFAULT_MODEL = "claude-opus-5-5" if PROVIDER == "anthropic" else "deepseek/deepseek-v4-pro"
MODEL = os.environ.get("SUDDI_MODEL") or DEFAULT_MODEL
# ಬದಲಿ ಬರಹಗಾರ (ಐಚ್ಛಿಕ): ಮುಖ್ಯ ಎಪಿಐ ಕೆಲಸ ಮಾಡದಿದ್ದಾಗ ಮಾತ್ರ. ಕೀ ಇಲ್ಲದಿದ್ದರೆ ಬಳಸುವುದಿಲ್ಲ.
BACKUP_BASE_URL = os.environ.get("SUDDI_BACKUP_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
BACKUP_MODEL = os.environ.get("SUDDI_BACKUP_MODEL", "")
BACKUP_MAX_CALLS = int(os.environ.get("SUDDI_BACKUP_MAX_CALLS", "6"))  # ಒಂದು ಓಟದಲ್ಲಿ ಬದಲಿ ಕರೆಗಳ ಮಿತಿ (ಖರ್ಚು, ಸಮಯ)
_backup_used = 0
EFFORT = os.environ.get("SUDDI_EFFORT", "medium")          # low | medium | high (Claude ಗೆ)
REASONING = os.environ.get("SUDDI_REASONING", "")          # openai ಎಪಿಐಗೆ reasoning_effort (ಖಾಲಿ = ಕಳುಹಿಸುವುದಿಲ್ಲ)
MAX_NEW = int(os.environ.get("SUDDI_MAX_STORIES", "6"))     # ಪ್ರತಿ ಓಟದಲ್ಲಿ ಗರಿಷ್ಠ ಹೊಸ ಸುದ್ದಿ
MAX_VIEWS = int(os.environ.get("SUDDI_MAX_VIEWS", "2"))     # ಪ್ರತಿ ಓಟದಲ್ಲಿ ಎಷ್ಟು ವಿವಾದದ ಸುದ್ದಿಗೆ 'ಎರಡು ನೋಟ' (0 = ಬೇಡ)
MAX_AGE_HOURS = float(os.environ.get("SUDDI_MAX_AGE_HOURS", "12"))
# ಫೀಡ್‌ನ ದಿನಾಂಕ ಹೊಸದಾಗಿದ್ದರೂ ಲೇಖನದ ಪುಟದಲ್ಲಿರುವ ಮೂಲ ಪ್ರಕಟಣೆ ದಿನಾಂಕ ಇದಕ್ಕಿಂತ ಹಳೆಯದಾದರೆ ಬಿಡಿ
ARTICLE_MAX_AGE_HOURS = float(os.environ.get("SUDDI_ARTICLE_MAX_AGE_HOURS", "36"))
KEEP_STORIES = int(os.environ.get("SUDDI_KEEP", "150"))
KEEP_SECS = {"vishesha"}  # ಈ ವಿಭಾಗಗಳ ಸುದ್ದಿಗಳು 150 ಮಿತಿ ಮೀರಿದರೂ ಸೈಟಿನಲ್ಲೇ ಉಳಿಯುತ್ತವೆ


def keep_stories(stories: list) -> list:
    """ಮೊದಲ KEEP_STORIES ಸುದ್ದಿಗಳು ಮತ್ತು ಅದರಾಚೆಗಿನ ವಿಶೇಷ ವಿಭಾಗದ ಸುದ್ದಿಗಳು."""
    return stories[:KEEP_STORIES] + [x for x in stories[KEEP_STORIES:] if x.get("sec") in KEEP_SECS]
MAX_CANDIDATES = 90

IST = timezone(timedelta(hours=5, minutes=30))
SECTIONS = ["karnataka", "desha", "videsha", "vanijya", "kride", "vijnana", "cinema", "arogya", "tech", "automobile", "vishesha"]
KN_MONTH_SHORT = ["ಜ", "ಫೆ", "ಮಾ", "ಏ", "ಮೇ", "ಜೂ", "ಜು", "ಆ", "ಸೆ", "ಅ", "ನ", "ಡಿ"]
UA = "Mozilla/5.0 (compatible; SuddisaraBot/1.0; personal non-commercial news reader)"
# ಫೀಡ್‌ಗಳಿಗೆ ನಮ್ಮ ಸ್ಪಷ್ಟ ಗುರುತು (ನ್ಯೂಸ್18 ಹಳೆಯ ಗುರುತನ್ನು ತಡೆಯುತ್ತದೆ, ಇದನ್ನು ಒಪ್ಪುತ್ತದೆ; ಉಳಿದವಕ್ಕೂ ಸರಿ)
FEED_UA = "SuddisaraBot/1.0 (+https://github.com/somsbindu/suddisara; RSS reader)"
FEED_UA_HOSTS = ("news18.com",)  # ಲೇಖನದ ಪುಟಕ್ಕೂ ಈ ಗುರುತು ಬೇಕಾದ ತಾಣಗಳು

# ಅಂದಾಜು ದರ (USD, 10 ಲಕ್ಷ ಟೋಕನ್‌ಗೆ). ಖರ್ಚಿನ ಲೆಕ್ಕ ತೋರಿಸಲು ಮಾತ್ರ.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    # TensorFactory ದರಗಳು (ಅವರ docs ಪುಟದಿಂದ, 17 ಡಿಸೆಂಬರ್ 2026). ಬದಲಾಗಬಹುದು.
    "deepseek/deepseek-v4-pro": (0.825, 3.125),
    "z-ai/glm-5.3": (0.75, 1.375),
    "google/gemma-4-31b-it": (0.138, 0.413),
    "moonshotai/kimi-k3": (0.563, 12.0),
    "qwen/qwen3.8-27b": (0.06, 0.42),
    "deepseek/deepseek-v4.1-flash": (0.125, 0.75),
}

_client = None  # Claude client, ಬೇಕಾದಾಗ ಮಾತ್ರ ಮಾಡಲಾಗುತ್ತದೆ


def claude_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # ANTHROPIC_API_KEY ಅನ್ನು ತಾನಾಗಿಯೇ ಓದುತ್ತದೆ
    return _client
usage_total = {"in": 0, "out": 0, "cache_read": 0}
run_errors: list[str] = []  # ಈ ಓಟದ ಎಪಿಐ ದೋಷಗಳು; state/last_run.json ನಲ್ಲಿ ಉಳಿಯುತ್ತವೆ


def note_error(msg: str) -> None:
    """ದೋಷವನ್ನು ತೋರಿಸಿ, ಓಟದ ವರದಿಗೂ ಸೇರಿಸುತ್ತದೆ (ಕೀ ಇದ್ದರೆ ಮರೆಮಾಡಿ)."""
    for k in ("SUDDI_API_KEY", "ANTHROPIC_API_KEY", "SUDDI_BACKUP_API_KEY"):
        v = os.environ.get(k)
        if v and len(v) > 6:
            msg = msg.replace(v, "***")
    msg = re.sub(r"(?i)bearer\s+\S+", "Bearer ***", msg)
    print(msg, file=sys.stderr)
    if len(run_errors) < 20:
        run_errors.append(msg.strip()[:400])


# ---------------------------------------------------------------- ಸಹಾಯಕಗಳು
def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    tmp.replace(path)


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def link_key(url: str) -> str:
    p = urlparse(url)
    return hashlib.sha1(f"{p.netloc}{p.path}".lower().encode()).hexdigest()[:16]


def entry_time(e) -> datetime | None:
    for k in ("published_parsed", "updated_parsed"):
        t = e.get(k)
        if t:
            return datetime(*t[:6], tzinfo=timezone.utc)
    return None


def track_usage(resp) -> None:
    u = resp.usage
    usage_total["in"] += (u.input_tokens or 0) + (getattr(u, "cache_creation_input_tokens", 0) or 0)
    usage_total["cache_read"] += getattr(u, "cache_read_input_tokens", 0) or 0
    usage_total["out"] += u.output_tokens or 0


def parse_json_text(text: str) -> dict | None:
    """ಉತ್ತರದ ಪಠ್ಯದಿಂದ JSON ವಸ್ತುವನ್ನು ಹೊರತೆಗೆಯುತ್ತದೆ (```json ಬೇಲಿ ಇದ್ದರೂ)."""
    text = (text or "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    a, b = text.find("{"), text.rfind("}")
    if a != -1 and b > a:
        try:
            return json.loads(text[a : b + 1])
        except json.JSONDecodeError:
            return None
    return None


# TensorFactory ಯ json_schema ಮೋಡ್ 17-12-2026 ರಾತ್ರಿಯಿಂದ ಉದ್ದದ ಉತ್ತರಗಳನ್ನು ಅರ್ಧಕ್ಕೆ ಕತ್ತರಿಸುತ್ತಿದೆ
# ("{ \"body\": x" ಮಾತ್ರ ಬರುತ್ತದೆ). ಹಾಗಾಗಿ ಸಾಮಾನ್ಯ JSON ಸೂಚನೆಯೇ ಮೊದಲ ಆಯ್ಕೆ; SUDDI_JSON_SCHEMA=1 ಆದರೆ ಮಾತ್ರ ಆ ಮೋಡ್.
_schema_ok = os.environ.get("SUDDI_JSON_SCHEMA", "0") == "1"  # ಮಾದರಿ json_schema ಒಪ್ಪದಿದ್ದರೆ False ಆಗುತ್ತದೆ



# TensorFactory/DeepSeek 17-12-2026 ರಾತ್ರಿಯಿಂದ ಕನ್ನಡ ಪದಗಳ ಪಟ್ಟಿಯನ್ನು (array of strings) ಬರೆಯುವಾಗ ಉತ್ತರವನ್ನು
# ಅರ್ಧಕ್ಕೆ ನಿಲ್ಲಿಸುತ್ತಿದೆ ("body":  x). ಹಾಗಾಗಿ ಅಂಥ ಪಟ್ಟಿಗಳನ್ನು ಖಾಲಿ ಸಾಲಿನಿಂದ ಬೇರ್ಪಡಿಸಿದ ಒಂದೇ ಪಠ್ಯವಾಗಿ ಕೇಳಿ,
# ಬಂದ ನಂತರ ಮತ್ತೆ ಪಟ್ಟಿಯಾಗಿಸಲಾಗುತ್ತದೆ.
def _flat_schema(sch):
    if not isinstance(sch, dict):
        return sch
    if sch.get("type") == "array" and (sch.get("items") or {}).get("type") == "string":
        return {"type": "string", "description": "one string; separate the items with a blank line"}
    out = dict(sch)
    if "properties" in sch:
        out["properties"] = {k: _flat_schema(v) for k, v in sch["properties"].items()}
    if "items" in sch:
        out["items"] = _flat_schema(sch["items"])
    return out


def _unflat(val, sch):
    if not isinstance(sch, dict):
        return val
    if sch.get("type") == "array" and (sch.get("items") or {}).get("type") == "string":
        if isinstance(val, list):
            return [str(x) for x in val]
        if isinstance(val, str):
            return [x.strip() for x in re.split(r"\n\s*\n|\n", val) if x.strip()]
        return val
    if isinstance(val, dict) and "properties" in sch:
        return {k: _unflat(v, sch["properties"].get(k, {})) for k, v in val.items()}
    if isinstance(val, list) and "items" in sch:
        return [_unflat(x, sch["items"]) for x in val]
    return val


def ask_openai_compat(system: str, user: str, schema: dict, max_tokens: int = 8000,
                      base_url: str | None = None, key_env: str = "SUDDI_API_KEY",
                      model: str | None = None) -> dict | None:
    """OpenAI ಮಾದರಿಯ /chat/completions ಎಪಿಐಗೆ (ಉದಾ: TensorFactory, NVIDIA) ಒಂದು ಕರೆ."""
    global _schema_ok
    key = os.environ.get(key_env, "").strip()  # ಅಂಟಿಸುವಾಗ ಬಂದ ಖಾಲಿ ಜಾಗ ತೆಗೆಯಿರಿ
    base_url = base_url or BASE_URL
    orig_schema, schema = schema, _flat_schema(schema)
    user_msg = (
        user
        + "\n\nReply with ONE JSON object only, no other text, matching this JSON schema:\n"
        + json.dumps(schema, ensure_ascii=False)
    )
    body = {
        "model": model or MODEL,
        "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user_msg}],
    }
    if REASONING:
        body["reasoning_effort"] = REASONING
    json_retried = False
    for attempt in range(3):
        if _schema_ok:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "result", "schema": schema}}
        else:
            body.pop("response_format", None)
        try:
            r = requests.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json=body,
                timeout=300,
            )
        except requests.RequestException as e:
            # ದೋಷ ಸಂದೇಶದಲ್ಲಿ ಕೀ ಬರಬಹುದು, ಹಾಗಾಗಿ ಅದರ ಪ್ರಕಾರ ಮಾತ್ರ ದಾಖಲಿಸಿ
            note_error(f"  ! ಎಪಿಐ ಸಂಪರ್ಕ ದೋಷ ({type(e).__name__})")
            time.sleep(5)
            continue
        if r.status_code == 400 and _schema_ok and ("response_format" in r.text or "json_schema" in r.text):
            note_error("  ! ಈ ಮಾದರಿ json_schema ಒಪ್ಪುವುದಿಲ್ಲ; ಸಾಮಾನ್ಯ JSON ಸೂಚನೆಯೊಂದಿಗೆ ಮುಂದುವರಿಸಲಾಗುತ್ತದೆ.")
            _schema_ok = False
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            note_error(f"  ! ಎಪಿಐ {r.status_code}; ಸ್ವಲ್ಪ ಕಾದು ಮತ್ತೆ ಪ್ರಯತ್ನ.")
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code != 200:
            note_error(f"  ! ಎಪಿಐ ದೋಷ {r.status_code}: {r.text[:300]}")
            return None
        data = r.json()
        u = data.get("usage") or {}
        usage_total["in"] += u.get("prompt_tokens", 0) or 0
        usage_total["out"] += u.get("completion_tokens", 0) or 0
        choice = (data.get("choices") or [{}])[0]
        if choice.get("finish_reason") == "length":
            note_error("  ! ಉತ್ತರ ಅರ್ಧಕ್ಕೆ ನಿಂತಿತು; ಬಿಡಲಾಗಿದೆ.")
            return None
        content = (choice.get("message") or {}).get("content") or ""
        result = parse_json_text(content)
        missing = [k for k in schema.get("required", []) if not isinstance(result, dict) or k not in result]
        if result is not None and missing:
            print(f"  ! ಉತ್ತರದಲ್ಲಿ ಕ್ಷೇತ್ರಗಳಿಲ್ಲ: {missing}")
            result = None
        if result is not None:
            result = _unflat(result, orig_schema)
        if result is None:
            if attempt < 2 and not json_retried:
                # ಮಾದರಿ ಕೆಲವೊಮ್ಮೆ ಅರ್ಧ ಅಥವಾ ಖಾಲಿ ಉತ್ತರ ಕೊಡುತ್ತದೆ; ಒಮ್ಮೆ ಮತ್ತೆ ಕೇಳಿ
                json_retried = True
                print(f"  ! JSON ಓದಲು ಆಗಲಿಲ್ಲ ({len(content)} ಅಕ್ಷರ, finish={choice.get('finish_reason')}, ಆರಂಭ={content[:40]!r}); ಮತ್ತೆ ಕೇಳಲಾಗುತ್ತಿದೆ.")
                continue
            note_error("  ! JSON ಓದಲು ಆಗಲಿಲ್ಲ; ಬಿಡಲಾಗಿದೆ.")
        return result
    return None


def ask_claude(system: str, user: str, schema: dict, max_tokens: int = 8000) -> dict | None:
    """ಮಾದರಿಗೆ ಒಂದು ಕರೆ; JSON ಉತ್ತರ ಹಿಂದಿರುಗಿಸುತ್ತದೆ. ನಿರಾಕರಣೆ/ದೋಷವಾದರೆ None."""
    if PROVIDER != "anthropic":
        res = ask_openai_compat(system, user, schema, max_tokens)
        global _backup_used
        if (res is None and BACKUP_MODEL and os.environ.get("SUDDI_BACKUP_API_KEY", "").strip()
                and _backup_used < BACKUP_MAX_CALLS):
            _backup_used += 1
            print(f"  ~ ಮುಖ್ಯ ಎಪಿಐ ವಿಫಲ; ಬದಲಿ ಮಾದರಿ ({BACKUP_MODEL}) ಬಳಸಲಾಗುತ್ತಿದೆ ({_backup_used}/{BACKUP_MAX_CALLS}).")
            res = ask_openai_compat(system, user, schema, max_tokens, base_url=BACKUP_BASE_URL,
                                    key_env="SUDDI_BACKUP_API_KEY", model=BACKUP_MODEL)
        return res
    client = claude_client()
    kwargs = dict(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        cache_control={"type": "ephemeral"},
        output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": schema}},
        messages=[{"role": "user", "content": user}],
    )
    try:
        if MODEL.startswith("claude-haiku"):
            resp = client.messages.create(**kwargs)
        else:
            # ಸುರಕ್ಷತಾ ನಿರಾಕರಣೆಯಾದರೆ Anthropic ಸೂಚಿಸುವ ಬದಲಿ ಮಾದರಿಯಲ್ಲಿ ಮತ್ತೆ ಪ್ರಯತ್ನ
            resp = client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs
            )
    except anthropic.APIStatusError as e:
        note_error(f"  ! Claude ದೋಷ {e.status_code}: {e.message}")
        return None
    except anthropic.APIConnectionError as e:
        note_error(f"  ! Claude ಸಂಪರ್ಕ ದೋಷ: {e}")
        return None
    track_usage(resp)
    if resp.stop_reason == "refusal":
        note_error("  ! Claude ಈ ಸುದ್ದಿ ಬರೆಯಲು ನಿರಾಕರಿಸಿತು; ಬಿಡಲಾಗಿದೆ.")
        return None
    if resp.stop_reason == "max_tokens":
        note_error("  ! ಉತ್ತರ ಅರ್ಧಕ್ಕೆ ನಿಂತಿತು; ಬಿಡಲಾಗಿದೆ.")
        return None
    text = next((b.text for b in resp.content if b.type == "text"), "")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        note_error("  ! JSON ಓದಲು ಆಗಲಿಲ್ಲ; ಬಿಡಲಾಗಿದೆ.")
        return None


# ---------------------------------------------------------------- 1. RSS ತರಿಸುವುದು
def fetch_candidates(cfg: dict, seen: dict) -> list[dict]:
    blocked = set(cfg.get("blocked_domains", []))
    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_HOURS)
    out, keys = [], set()
    for f in cfg["feeds"]:
        try:
            r = requests.get(f["url"], headers={"User-Agent": FEED_UA,
                                                "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.5"},
                             timeout=25)
            r.raise_for_status()
            parsed = feedparser.parse(r.content)
        except Exception as e:  # ಒಂದು ಮೂಲ ಕೆಲಸ ಮಾಡದಿದ್ದರೂ ಉಳಿದವು ಮುಂದುವರಿಯುತ್ತವೆ
            print(f"  - {f['name']} ({f['url']}): ತರಿಸಲಾಗಲಿಲ್ಲ ({e})")
            continue
        n = 0
        for e in parsed.entries:
            link = e.get("link", "")
            title = clean(e.get("title", ""))
            if not link or not title:
                continue
            host = urlparse(link).netloc.lower()
            if any(host.endswith(b) for b in blocked):
                continue
            if f.get("link_contains") and not any(s in link.lower() for s in f["link_contains"]):
                continue
            t = entry_time(e)
            if t and t < cutoff:
                continue
            k = link_key(link)
            if k in seen or k in keys:
                continue
            keys.add(k)
            cats = [c.get("term", "") for c in e.get("tags", [])] if e.get("tags") else []
            out.append({
                "key": k, "source": f["name"], "link": link, "title": title,
                "summary": clean(e.get("summary", ""))[:400], "sec_hint": f.get("sec", "auto"),
                "category": ", ".join(c for c in cats if c)[:60],
                "time": (t or datetime.now(timezone.utc)).isoformat(),
            })
            n += 1
        print(f"  + {f['name']}: {n} ಹೊಸ ಐಟಂ")
    try:  # AllNewsAPI: ನಾಲ್ಕು ಹೆಚ್ಚುವರಿ ಪತ್ರಿಕೆಗಳು (ಓಟಕ್ಕೆ 5 ಕರೆ); ವಿಫಲವಾದರೂ ಫೀಡ್‌ಗಳು ಮುಂದುವರಿಯುತ್ತವೆ
        import allnews
        out += allnews.candidates(seen, keys, cutoff, link_key, clean)
    except Exception as e:
        print(f"  - AllNewsAPI ಬಿಡಲಾಗಿದೆ ({type(e).__name__})")
    try:  # FreeNewsAPI: ಕರ್ನಾಟಕ ಸುದ್ದಿ (ಓಟಕ್ಕೆ ಗರಿಷ್ಠ 8 ಕರೆ)
        import freenews
        out += freenews.candidates(seen, keys, cutoff, link_key, clean)
    except Exception as e:
        print(f"  - FreeNewsAPI ಬಿಡಲಾಗಿದೆ ({type(e).__name__})")
    out.sort(key=lambda c: c["time"], reverse=True)
    return out[:MAX_CANDIDATES]


# ---------------------------------------------------------------- 2. ಆಯ್ಕೆ ಮತ್ತು ಗುಂಪು
PICK_SYSTEM = """You are the night editor of ಸುದ್ದಿಸಾರ, a Kannada-language news agency site (style: a wire service like IANS) run for one journalist's personal, non-commercial use.
You get a numbered list of fresh English headlines from Indian newspapers' RSS feeds, and the headlines the site already carries.
Pick the most newsworthy distinct events for a Kannada reader. Group items that report the same event. Never pick an event the site already covers unless there is a clear new development.
Priority: first, every major national or international event of wide importance (treaties and trade agreements, big government or Supreme Court decisions, elections, wars, major disasters, big economic news); always pick these and mark them hot=true. Then Karnataka and Bengaluru, then other national, international, business, sports, science/technology, health and cinema news. Skip opinion pieces, editorials, live blogs, quizzes, horoscopes, photo galleries and promotional content.
Sections: karnataka, desha (national), videsha (international), vanijya (business), kride (sports), vijnana (science and technology), cinema, arogya (health), tech (phones, laptops, tablets, watches and other gadgets), automobile (cars, bikes, scooters, EVs, trucks and the vehicle industry), vishesha (features).
tech is for consumer gadgets: launches, prices, specifications and reviews of phones, laptops, tablets, watches and similar devices. automobile is for vehicles: launches, prices, specifications, reviews and sales of cars, bikes, scooters, electric vehicles and commercial vehicles, and news of vehicle makers (Tata Motors, Maruti, Mahindra, Ola Electric, Ather, Royal Enfield and so on). Science, space, AI policy and telecom regulation stay in vijnana. In every run, if the fresh items include such a gadget or vehicle launch or review, pick one tech or automobile event (not counted as a priority above), Year-end roundups and "best X" or price-range guides are fine for tech and automobile; skip only sale, discount, coupon and shopping-deal posts.
Mark hot=true only for major breaking news.
Mark contested=true only when the items show a real public dispute with two sides that have both spoken (government and opposition, two countries, two parties in court, a policy and its critics). Accidents, crimes, weather, sport results, deaths and market reports are contested=false."""

PICK_SCHEMA = {
    "type": "object",
    "properties": {
        "picks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "items": {"type": "array", "items": {"type": "integer"}},
                    "sec": {"type": "string", "enum": SECTIONS},
                    "hot": {"type": "boolean"},
                    "contested": {"type": "boolean"},
                },
                "required": ["items", "sec", "hot", "contested"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["picks"],
    "additionalProperties": False,
}


def _words(t: str) -> set[str]:
    stop = {"the", "a", "an", "of", "in", "on", "for", "to", "and", "with", "at", "by", "from", "as", "is", "are", "after", "over", "says", "say"}
    ws = {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2 and w not in stop}
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in ws}


def already_covered(group: list[dict], stories: list[dict]) -> bool:
    """ಈ ಗುಂಪಿನ ಇಂಗ್ಲಿಷ್ ತಲೆಬರಹ ಕಳೆದ 24 ಗಂಟೆಯಲ್ಲಿ ಬರೆದ ಸುದ್ದಿಯ ಮೂಲ ತಲೆಬರಹಕ್ಕೆ ತುಂಬಾ ಹೋಲಿದರೆ True."""
    day = (datetime.now(IST) - timedelta(hours=24)).isoformat()
    olds = [_words(t) for st in stories if st.get("at", "") >= day for t in (st.get("en") or ([st["ens"][:200]] if st.get("ens") else []))]  # ಸಂಪಾದಕರ ಸುದ್ದಿಗೆ "en" ಇಲ್ಲ: ಇಂಗ್ಲಿಷ್ ಸಾರಾಂಶದಿಂದ ಹೋಲಿಕೆ
    for c in group:
        a = _words(c["title"])
        for b in olds:
            common = len(a & b)
            if common >= 4 and common / min(len(a), len(b)) >= 0.6:
                return True
    return False


def pick_stories(cands: list[dict], existing_titles: list[str]) -> list[dict] | None:
    lines = [
        f"[{i}] ({c['source']}; hint={c['sec_hint']}{'; ' + c['category'] if c['category'] else ''}) {c['title']}"
        + (f" — {c['summary'][:160]}" if c["summary"] and c["summary"] != c["title"] else "")
        for i, c in enumerate(cands)
    ]
    user = (
        f"Pick up to {MAX_NEW} events.\n\nHeadlines already on the site (Kannada, with the English source headline where known). Do not pick any event in this list again, even from another newspaper, unless there is a clear new development:\n"
        + "\n".join(f"- {t}" for t in existing_titles[:40])
        + "\n\nFresh items:\n" + "\n".join(lines)
    )
    res = ask_claude(PICK_SYSTEM, user, PICK_SCHEMA, max_tokens=6000)
    if res is None:
        return None  # ಎಪಿಐ ಕೆಲಸ ಮಾಡಲಿಲ್ಲ: ತಲೆಬರಹಗಳನ್ನು 'ನೋಡಿದ' ಎಂದು ಗುರುತಿಸಬಾರದು
    picks = (res.get("picks") or [])[:MAX_NEW]
    picks = [p for p in picks if p["items"] and all(0 <= i < len(cands) for i in p["items"])]
    return ensure_tech(picks, cands)


_PROMO_RE = re.compile(r"\b(deals?|discount|sale|coupon|offers?|cashback|amazon|flipkart|big billion|prime day)\b", re.I)


def ensure_tech(picks: list[dict], cands: list[dict]) -> list[dict]:
    """ಪ್ರತಿ ಓಟದಲ್ಲಿ ಒಂದು ಟೆಕ್ (ವಾಹನ/ಗ್ಯಾಜೆಟ್) ಸುದ್ದಿ: ಮಾದರಿ ಆರಿಸದಿದ್ದರೆ ಟೆಕ್ ಫೀಡ್‌ನ ಹೊಸ ಐಟಂ ಸೇರಿಸಿ.
    ಒಟ್ಟು ಸುದ್ದಿಗಳ ಸಂಖ್ಯೆ MAX_NEW ಮೀರುವುದಿಲ್ಲ, ಹಾಗಾಗಿ ಖರ್ಚು ಬದಲಾಗುವುದಿಲ್ಲ."""
    if any(p.get("sec") in ("tech", "automobile") for p in picks):
        return picks
    used = {i for p in picks for i in p["items"]}
    pool = [i for i, c in enumerate(cands)
            if c.get("sec_hint") in ("tech", "automobile") and i not in used and not _PROMO_RE.search(c["title"])]
    if not pool:
        return picks
    i = max(pool, key=lambda j: cands[j]["time"])
    tp = {"items": [i], "sec": cands[i]["sec_hint"], "hot": False, "contested": False}
    if len(picks) >= MAX_NEW:
        cut = next((k for k in range(len(picks) - 1, -1, -1) if not picks[k].get("hot")), None)
        if cut is None:
            return picks
        picks = picks[:cut] + picks[cut + 1:]
    print(f"  + ಟೆಕ್ ಸುದ್ದಿ ಸೇರಿಸಲಾಗಿದೆ: {cands[i]['title'][:70]}")
    return picks + [tp]


# ---------------------------------------------------------------- 3. ಲೇಖನದ ಪಠ್ಯ
_PUB_KEYS = ("article:published_time", "og:article:published_time", "article:published", "datepublished",
             "publish-date", "publish_date", "publishdate", "pubdate", "dc.date.issued", "parsely-pub-date",
             "sailthru.date", "date")
_META_RE = re.compile(r"<meta\b[^>]*>", re.I)
_ATTR_RE = re.compile(r'([a-zA-Z:_.-]+)\s*=\s*["\']([^"\']*)["\']')
_JSONLD_RE = re.compile(r'"datePublished"\s*:\s*"([^"]+)"')
_TIME_RE = re.compile(r'<time\b[^>]*itemprop=["\']datePublished["\'][^>]*datetime=["\']([^"\']+)', re.I)


def _parse_dt(v: str) -> datetime | None:
    v = (v or "").strip()
    if not re.match(r"\d{4}-\d{2}-\d{2}", v):
        return None
    try:
        d = datetime.fromisoformat(v.replace("Z", "+00:00").replace(" ", "T", 1))
    except ValueError:
        try:
            d = datetime.fromisoformat(v[:10])
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=IST)


def page_published(html_text: str) -> datetime | None:
    """ಲೇಖನದ ಪುಟದಲ್ಲಿರುವ ಮೂಲ ಪ್ರಕಟಣೆ ದಿನಾಂಕ (ಮೆಟಾ, JSON-LD, time ಟ್ಯಾಗ್). ಹಲವು ಸಿಕ್ಕರೆ ಅತಿ ಹಳೆಯದು."""
    found = []
    for m in _META_RE.finditer(html_text[:300000]):
        a = {k.lower(): v for k, v in _ATTR_RE.findall(m.group(0))}
        key = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
        if key in _PUB_KEYS and a.get("content"):
            found.append(_parse_dt(a["content"]))
    found = [d for d in found if d and d.year >= 1990]
    if found:  # ಪುಟದ ಮೆಟಾ ದಿನಾಂಕಗಳು ಪುಟಕ್ಕೇ ಸೇರಿದವು
        return min(found)
    # ಇಲ್ಲದಿದ್ದರೆ ಮೊದಲ JSON-LD/time ದಿನಾಂಕ ಮಾತ್ರ (ಪಕ್ಕದ 'ಸಂಬಂಧಿತ ಸುದ್ದಿ'ಗಳ ದಿನಾಂಕ ಬೇಡ)
    for rx in (_JSONLD_RE, _TIME_RE):
        for x in rx.findall(html_text[:500000]):
            d = _parse_dt(x)
            if d and d.year >= 1990:
                return d
    return None


def article_page(url: str) -> tuple[str, datetime | None]:
    """ಲೇಖನದ ಪಠ್ಯ ಮತ್ತು ಪುಟದ ಮೂಲ ಪ್ರಕಟಣೆ ದಿನಾಂಕ."""
    try:
        host = (urlparse(url).hostname or "")
        ua = FEED_UA if any(host == h or host.endswith("." + h) for h in FEED_UA_HOSTS) else UA
        r = requests.get(url, headers={"User-Agent": ua}, timeout=25)
        if r.status_code != 200:
            return "", None
        text = (trafilatura.extract(r.text, include_comments=False, include_tables=False) or "")[:7000]
        return text, page_published(r.text)
    except Exception:
        return "", None


def article_text(url: str) -> str:
    return article_page(url)[0]


def is_stale(published: datetime | None) -> bool:
    return bool(published) and published < datetime.now(timezone.utc) - timedelta(hours=ARTICLE_MAX_AGE_HOURS)


# ---------------------------------------------------------------- 4. ಕನ್ನಡ ವರದಿ
WRITE_SYSTEM = """ನೀವು ಸುದ್ದಿಸಾರ ಕನ್ನಡ ಸುದ್ದಿ ಸಂಸ್ಥೆಯ ಹಿರಿಯ ವರದಿಗಾರ. (You are a senior reporter at ಸುದ್ದಿಸಾರ, a Kannada news agency.)
Write ONE original Kannada wire report from the English source material you are given.

Rules:
- Write ONLY in Kannada script. Never use letters from Malayalam, Gujarati, Telugu, Tamil, Korean, Ethiopic or any other script, and never mix English letters into a Kannada word. Put an English name, if needed, in parentheses after the Kannada one.
- Use ONLY facts in the source material. Never invent names, numbers, quotes, places, dates or reactions. If something is unclear, leave it out.
- Write in your own words, as a fresh report. Do not translate sentence by sentence and do not copy any sentence or headline from a source.
- Attribute claims ("... ಎಂದು ಪೊಲೀಸರು ತಿಳಿಸಿದ್ದಾರೆ", "... ಎಂದು ವರದಿಯಾಗಿದೆ"). Neutral, factual tone, no opinion.
- Length: follow the length target given with the sources. Paragraph 1 is the lead: who, what, where, when. Middle paragraphs: details, figures and attributed statements in order of importance. Last paragraph: background or what happens next, only from the sources.
- Never pad or guess to reach the length. If the facts run out, write a shorter report (at least 100 words). If the sources do not have enough facts for 100 words, set skip=true.
- Use English numerals (1, 2, 2026), never Kannada numerals. Use ₹ for rupees (₹200 ಕೋಟಿ). Standard Kannada newspaper spellings for names and places (ಬೆಂಗಳೂರು, ನವದೆಹಲಿ, ಮುಖ್ಯಮಂತ್ರಿ). A bill or resolution "passed" in Parliament, the Lok Sabha, the Rajya Sabha or an assembly is ಅನುಮೋದನೆ/ಅನುಮೋದನೆಗೊಂಡ/ಅಂಗೀಕಾರ (e.g. "ರಾಜ್ಯಸಭೆಯಲ್ಲಿ ಅನುಮೋದನೆಗೊಂಡ ಮಸೂದೆ"), never ಉತ್ತೀರ್ಣ, which is only for students passing an exam. Reservation (quota) is ಮೀಸಲಾತಿ or ಮೀಸಲು (e.g. ಮೀಸಲಾತಿ ರಹಿತ, ಮೀಸಲು ಕ್ಷೇತ್ರ), never ಆರಕ್ಷಣ/ಆರಕ್ಷಣೆ. Members of the US Congress or Senate, and of any other country's national parliament (Bangladesh, UK, Pakistan and so on), are ಸಂಸದರು or ಸದಸ್ಯರು (e.g. ಅಮೆರಿಕದ ಸಂಸದರು, ಸೆನೆಟ್ ಸದಸ್ಯ, ಅವಾಮಿ ಲೀಗ್ ಸಂಸದರು), never ಶಾಸಕರು; ಶಾಸಕ is only for members of an Indian state assembly. A "precision strike" (military) is ನಿಖರ ದಾಳಿ, never ಕೃತಕ ದಾಳಿ.
- sub: ONE short Kannada sentence (at most 20 words) that sums up the news for a reader who sees only the headline; do not repeat the headline or the first sentence of the report, and no dateline.
- pts: exactly 5 short Kannada summary points (8 to 16 words each), most important first, each one fact from the report (who did what, figures, reactions, what next). No dateline, no repetition, only facts in the report.
- qa_q and qa_a: 3 questions a Kannada reader would ask about this news (qa_q) and their answers (qa_a, 1 or 2 sentences each, in the same order), answered ONLY from the source material. If the sources cannot answer a question, ask a different one; if fewer than 3 can be answered, give fewer.
- Headline (t): a short Kannada news headline of about 4 words (3 to 5 words, never more than 6). Write it as a headline phrase, not as a sentence: end on a noun where you can (ಖಂಡನೆ, ಅನುಮೋದನೆ, ಜಾರಿ, ರದ್ದು, ಗೆಲುವು, ಏರಿಕೆ) rather than a verb like ಮಾಡಿದರು/ಆಗಿದೆ/ನೀಡಿದ, no 'ಎಂದು ಹೇಳಿದರು', no colon or semicolon, no second clause, no quotation marks, no full stop. The sub line carries the detail. Examples: ಕ್ಯೂಬಾ ದಾಳಿಗೆ ಗುಟೆರಸ್ ಖಂಡನೆ / ರಾಜ್ಯಸಭೆಯಲ್ಲಿ ಜಿಎಸ್‌ಟಿ ಮಸೂದೆ ಅನುಮೋದನೆ / ಚೀನಾದಲ್ಲಿ ಎಐ ಕಾನೂನು ಜಾರಿ / ಕ್ಯೂಬಾಕ್ಕೆ 24 ವಿಮಾನ ರದ್ದು.
- place: the dateline city in Kannada where the news happened or was reported from (e.g. ಬೆಂಗಳೂರು, ನವದೆಹಲಿ, ವಾಷಿಂಗ್ಟನ್).
- If it happened in a small town or village, use the well-known city or state as the dateline (e.g. ಗೋವಾ, ಮೈಸೂರು) and name the small place in the body.
- place_en: the same city in English, spelled exactly as it appears in the source material.
- When a Kannada case ending follows a word that ends in ್ (an English name like ಕೀವ್, ಇಂಗ್ಲೆಂಡ್), put a zero-width non-joiner between them so the letters do not merge: ಕೀವ್‌ನಲ್ಲಿ, ಇಂಗ್ಲೆಂಡ್‌ನ, ಸಿದ್ಧಾರ್ಥ್‌ಗೆ.
- sec: the best section. hot: true only for major breaking news.
- Opinion pieces and editorials are not news: set skip=true.
- wiki: the exact English Wikipedia article title of the one person, place or organisation this story is mainly about (e.g. "A. Raja", "Belagavi", "Antonio Guterres"); empty string if none. It is used only to find a file photo. For a person, give their full name as the source names them (e.g. "Eshwar Khandre", not just "Khandre"); never a relative or namesake with the same surname. If unsure who it is, give an empty string.
- role: if wiki is a person, their role or field as this story gives it, in English, with state or country (e.g. "Kerala IPS officer", "Karnataka minister", "Tamil film actor", "Indian cricketer"); else empty string.
- tags: 4 to 6 hashtags for this report, without the # sign and without spaces. Mainly English: first 3 or 4 English tags in CamelCase or their usual spelling (e.g. Karnataka, Bengaluru, ISRO, DKShivakumar, Mekedatu, Cuba, GST), most specific first (main person or organisation, place, topic); then 1 or 2 Kannada tags only where a natural Kannada tag for this report's own subject exists (never ಕನ್ನಡ, and ಕರ್ನಾಟಕ only for Karnataka news); if none fits, give none (e.g. ಕರ್ನಾಟಕ, ಮೇಕೆದಾಟು, ಬೆಂಗಳೂರು). No generic tags such as News, Breaking or ಸುದ್ದಿ. English numerals only.
- ens: a plain English summary of your report in 2 or 3 short sentences (at most 60 words), for a reader who does not read Kannada. Only facts in your report; no new facts, no opinion."""

WRITE_SCHEMA = {
    "type": "object",
    "properties": {
        "skip": {"type": "boolean"},
        "t": {"type": "string"},
        "place": {"type": "string"},
        "place_en": {"type": "string"},
        "sec": {"type": "string", "enum": SECTIONS},
        "hot": {"type": "boolean"},
        "body": {"type": "array", "items": {"type": "string"}},
        "sub": {"type": "string"},
        "pts": {"type": "array", "items": {"type": "string"}},
        "qa_q": {"type": "array", "items": {"type": "string"}},
        "qa_a": {"type": "array", "items": {"type": "string"}},
        "wiki": {"type": "string"},
        "role": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "ens": {"type": "string"},
    },
    "required": ["skip", "t", "place", "place_en", "sec", "hot", "body", "sub", "pts", "qa_q", "qa_a", "wiki", "tags", "ens"],
    "additionalProperties": False,
}


def kannada_words(body: list[str]) -> int:
    return len(" ".join(body).split())


def script_problem(text: str) -> str | None:
    """ಕನ್ನಡ ವರದಿಯಲ್ಲಿ ಬೇರೆ ಲಿಪಿಯ ಅಕ್ಷರ ಅಥವಾ ಸೇರಿಕೊಂಡ ಇಂಗ್ಲಿಷ್ ಪದಗಳಿದ್ದರೆ ಕಾರಣ ಹಿಂದಿರುಗಿಸುತ್ತದೆ."""
    for ch in text:
        o = ord(ch)
        if 0x0C80 <= o <= 0x0CFF or o < 0x80 or ch in "₹–—‘’“”…•·×°\u200c\u200d\u00a0":
            continue
        return f"ಬೇರೆ ಲಿಪಿಯ ಅಕ್ಷರ: {ch!r}"
    if re.search(r"[\u0C80-\u0CFF][A-Za-z]|[A-Za-z][\u0C80-\u0CFF]", text):
        return "ಕನ್ನಡ ಪದದೊಳಗೆ ಇಂಗ್ಲಿಷ್ ಅಕ್ಷರ"
    outside = re.sub(r"\([^)]*\)", " ", text)  # ಆವರಣದೊಳಗಿನ ಇಂಗ್ಲಿಷ್ ಹೆಸರುಗಳು ಸರಿ
    m = re.search(r"\b[a-z]{2,}\b", outside)
    if m:
        return f"ಕನ್ನಡ ವಾಕ್ಯದಲ್ಲಿ ಇಂಗ್ಲಿಷ್ ಪದ: {m.group(0)}"
    return None


# ಪದದ ಕೊನೆಯ ್ ಮತ್ತು ವಿಭಕ್ತಿ ಪ್ರತ್ಯಯ ಒತ್ತಕ್ಷರವಾಗಿ ಸೇರಿಕೊಳ್ಳದಂತೆ ZWNJ (ಕೀವ್ನಲ್ಲಿ -> ಕೀವ್‌ನಲ್ಲಿ)
_SUFFIX = r"(?:ನಲ್ಲಿ|ನಿಂದ|ನ್ನು|ನಂತಹ|ನಂತೆ|ನವರು|ಗೆ|ಗಳು|ಗಳ|ಗಳನ್ನು|ಗಳಲ್ಲಿ|ಗಳಿಗೆ|ಗಳಿಂದ|ರಂತಹ|ರಂತೆ|ನ)"
_ZWNJ_RE = re.compile(r"([\u0C95-\u0CB9])\u0CCD(?=(" + _SUFFIX + r")(?![\u0C80-\u0CFF\u200c]))")
_KEEP_WORDS = {"ನಿರ್ಗಳ", "ಖರ್ಗೆ", "ದುರ್ಗೆ"}  # ಕನ್ನಡ ಪದ/ಹೆಸರು: ಇವುಗಳಲ್ಲಿ ZWNJ ಬೇಡ
# ಸಂಸ್ಕೃತ ಉಪಸರ್ಗಗಳ ನಂತರ ZWNJ ಬೇಡ (ಪುನರ್‌ನಿರ್ಮಾಣ -> ಪುನರ್ನಿರ್ಮಾಣ)
_PREFIX_ZWNJ_RE = re.compile(r"(?<![\u0C80-\u0CFF])(ಪುನರ್|ಅಂತರ್|ಬಹಿರ್|ದುರ್|ನಿರ್)\u200c(?=[\u0C95-\u0CB9])")


def clean_zwnj(text: str) -> str:
    """ತಪ್ಪಾಗಿ ಸೇರಿದ ZWNJ ತೆಗೆಯುವುದು (ಖರ್‌ಗೆ -> ಖರ್ಗೆ)."""
    def word(m):
        w = m.group(0)
        bare = w.replace("\u200c", "")
        return bare if bare in _KEEP_WORDS else w
    text = re.sub(r"[\u0C80-\u0CFF\u200c]+", word, text)
    return _PREFIX_ZWNJ_RE.sub(r"\1", text)
_NO_BARE_NA = set("ತಪಗಘಮಶಷಹ")  # ರತ್ನ, ಸ್ವಪ್ನ, ಲಗ್ನ, ವಿಘ್ನ, ನಿಮ್ನ ಇಂಥ ಪದಗಳನ್ನು ಮುಟ್ಟಬೇಡ


def fix_zwnj(text: str) -> str:
    def word_fix(w: str) -> str:
        if w in _KEEP_WORDS:
            return w
        def rep(m):
            prev, suf = m.group(1), m.group(2)
            if suf[0] == prev:  # ಡಬಲ್ ಅಕ್ಷರ (ಅಕ್ಕ, ಅಣ್ಣ) ಹಾಗೆಯೇ
                return m.group(0)
            if suf == "ನ" and prev in _NO_BARE_NA:
                return m.group(0)
            return prev + "\u0CCD\u200c"
        return _ZWNJ_RE.sub(rep, w)
    return clean_zwnj(re.sub(r"[\u0C80-\u0CFF\u200c]+", lambda m: word_fix(m.group(0)), text))


_HOUSE_RE = re.compile(r"ಮಸೂದೆ|ವಿಧೇಯಕ|ಸಭೆ|ಸಂಸತ್|ಶಾಸನ|ನಿರ್ಣಯ|ಕಾಯ್ದೆ")
_EXAM_RE = re.compile(r"ವಿದ್ಯಾರ್ಥಿ|ಪರೀಕ್ಷೆ|ಫಲಿತಾಂಶ|ಅಂಕ")


_RESERVE = (("ಆರಕ್ಷಣೆಯನ್ನು", "ಮೀಸಲಾತಿಯನ್ನು"), ("ಆರಕ್ಷಣವನ್ನು", "ಮೀಸಲಾತಿಯನ್ನು"), ("ಆರಕ್ಷಣೆಯಲ್ಲಿ", "ಮೀಸಲಾತಿಯಲ್ಲಿ"),
            ("ಆರಕ್ಷಣದಲ್ಲಿ", "ಮೀಸಲಾತಿಯಲ್ಲಿ"), ("ಆರಕ್ಷಣೆಯ", "ಮೀಸಲಾತಿಯ"), ("ಆರಕ್ಷಣದ", "ಮೀಸಲಾತಿಯ"),
            ("ಆರಕ್ಷಣೆಯು", "ಮೀಸಲಾತಿಯು"), ("ಆರಕ್ಷಣವು", "ಮೀಸಲಾತಿಯು"), ("ಆರಕ್ಷಣೆಗೆ", "ಮೀಸಲಾತಿಗೆ"),
            ("ಆರಕ್ಷಣಕ್ಕೆ", "ಮೀಸಲಾತಿಗೆ"), ("ಆರಕ್ಷಣೆ", "ಮೀಸಲಾತಿ"), ("ಆರಕ್ಷಣ", "ಮೀಸಲಾತಿ"))


_KRUTAKA_RE = re.compile(r"ಕೃತಕ[\s\u200c\u200d]*(?=ದಾಳ)")


def fix_terms(text: str) -> str:
    """ಸದನದಲ್ಲಿ ಮಸೂದೆ 'ಪಾಸ್' = ಅನುಮೋದನೆ (ಉತ್ತೀರ್ಣ ವಿದ್ಯಾರ್ಥಿಗಳಿಗೆ ಮಾತ್ರ); reservation = ಮೀಸಲಾತಿ/ಮೀಸಲು, ಆರಕ್ಷಣ ಅಲ್ಲ."""
    if "ಕೃತಕ" in text:  # precision strike = ನಿಖರ ದಾಳಿ (ಸಂಪಾದಕರ ನಿಯಮ)
        text = _KRUTAKA_RE.sub("ನಿಖರ ", text)
    if "ಆರಕ್ಷಣ" in text:
        for a, b in _RESERVE:
            text = text.replace(a, b)
    if "ಉತ್ತೀರ್ಣ" not in text or not _HOUSE_RE.search(text) or _EXAM_RE.search(text):
        return text
    for a, b in (("ಉತ್ತೀರ್ಣವಾಗಿದೆ", "ಅನುಮೋದನೆಗೊಂಡಿದೆ"), ("ಉತ್ತೀರ್ಣಗೊಂಡಿದೆ", "ಅನುಮೋದನೆಗೊಂಡಿದೆ"),
                 ("ಉತ್ತೀರ್ಣವಾಯಿತು", "ಅನುಮೋದನೆಗೊಂಡಿತು"), ("ಉತ್ತೀರ್ಣಗೊಂಡಿತು", "ಅನುಮೋದನೆಗೊಂಡಿತು"),
                 ("ಉತ್ತೀರ್ಣವಾದ", "ಅನುಮೋದನೆಗೊಂಡ"), ("ಉತ್ತೀರ್ಣಗೊಂಡ", "ಅನುಮೋದನೆಗೊಂಡ"), ("ಉತ್ತೀರ್ಣ", "ಅನುಮೋದನೆ")):
        text = text.replace(a, b)
    return text


_US_RE = re.compile(r"\bU\.?S\.?\b|United States|\bAmerica|Washington|\bCongress(?:man|woman|men|women|ional)\b|"
                    r"\bSenat(?:e|or)|House of Representatives|Republican|Democrat|White House")
_IN_HOUSE_RE = re.compile(r"\bMLAs?\b|(?<!National )Assembly|Vidhan|Legislative Council|state legislat", re.I)
_FOREIGN_HOUSE_RE = re.compile(r"\bMPs?\b|lawmakers?|legislators?|[Pp]arliament|Senat(?:e|or)|Congress(?:man|woman)|"
                               r"National Assembly|Duma|Knesset|Bundestag|Jatiya Sangsad")
_SHASAKA_RE = re.compile(r"ಶಾಸಕ(?!ಾಂಗ)")


def fix_us_lawmakers(story: dict, sources_en: str) -> int:
    """ಅಮೆರಿಕ ಮತ್ತು ವಿದೇಶಿ ಸಂಸತ್ತಿನ ಸುದ್ದಿಗಳಲ್ಲಿ ಮಾತ್ರ ಶಾಸಕ → ಸಂಸದ (ಭಾರತದ ವಿಧಾನಸಭೆ ಸುದ್ದಿಗಳಲ್ಲಿ ಶಾಸಕ ಸರಿ)."""
    foreign = _US_RE.search(sources_en) or (story.get("sec") == "videsha" and _FOREIGN_HOUSE_RE.search(sources_en))
    if not foreign or _IN_HOUSE_RE.search(sources_en):
        return 0
    n = 0

    def walk(x):
        nonlocal n
        if isinstance(x, str):
            y, k = _SHASAKA_RE.subn("ಸಂಸದ", x)
            n += k
            return y
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, dict):
            return {k: (v if k in ("links", "en", "img", "id", "wiki", "role", "src") else walk(v)) for k, v in x.items()}
        return x

    for key in ("t", "body", "views", "lead", "why", "keys", "said", "next", "sub", "pts", "qa"):
        if key in story:
            story[key] = walk(story[key])
    return n


def _clean_line(t) -> str:
    t = re.sub(r"^\s*(?:[-•*·]|\d+[.)])\s*", "", str(t or "")).strip()
    t = t.translate(str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789"))
    t = fix_terms(fix_zwnj(t))
    return "" if (not t or script_problem(t)) else t


def summary_extras(res: dict) -> dict:
    """ಪಾರ್ಟಿಕಲ್ ರೀತಿಯ ಒಂದು ಸಾಲಿನ ಸಾರ, 5 ಅಂಶಗಳು, 3 ಪ್ರಶ್ನೋತ್ತರ. ದೋಷವಿರುವ ಸಾಲು ಬಿಡಲಾಗುತ್ತದೆ, ವರದಿ ಉಳಿಯುತ್ತದೆ."""
    out = {}
    sub = _clean_line(res.get("sub"))
    if sub:
        out["sub"] = sub
    pts = [x for x in (_clean_line(p) for p in (res.get("pts") or [])) if x][:6]
    if len(pts) >= 3:
        out["pts"] = pts
    qs, ans = res.get("qa_q") or [], res.get("qa_a") or []
    qa = []
    for q, a in zip(qs, ans):
        q, a = _clean_line(q), _clean_line(a)
        if q and a:
            qa.append({"q": q, "a": a})
    if qa:
        out["qa"] = qa[:3]
    return out


def place_ok(place_en: str, user: str) -> bool:
    p = place_en.strip().lower()
    return bool(p) and p in user.lower()


def write_story(group: list[dict], pick: dict) -> dict | None:
    parts = []
    for i, c in enumerate(group[:3]):
        text, published = article_page(c["link"]) if i < 2 else ("", None)
        if not text and c.get("text") and i < 2:  # AllNewsAPI ಕೊಟ್ಟ ಪೂರ್ಣ ಪಠ್ಯ (ಪುಟ ತೆರೆಯದಿದ್ದಾಗ)
            text = c["text"]
        if i == 0 and is_stale(published):
            # ಫೀಡ್‌ನಲ್ಲಿ ಹೊಸ ದಿನಾಂಕ ಇದ್ದರೂ ಲೇಖನ ಹಳೆಯದು (ಉದಾ: ಪತ್ರಿಕೆ ಹಳೆಯ ಲೇಖನವನ್ನು ಮತ್ತೆ ಫೀಡ್‌ಗೆ ಹಾಕಿದಾಗ)
            print(f"  ! ಹಳೆಯ ಲೇಖನ (ಮೂಲ ದಿನಾಂಕ {published:%Y-%m-%d}); ಬಿಡಲಾಗಿದೆ: {c['title'][:60]}")
            pick["_stale"] = True
            return None
        if i > 0 and is_stale(published):
            continue
        parts.append(
            f"### Source {i + 1}: {c['source']}\nHeadline: {c['title']}\nPublished: {c['time']}\n"
            f"Feed summary: {c['summary'] or '-'}\n"
            f"Article text:\n{text or '(article text not available; use only the headline and summary)'}"
        )
    has_text = any("Article text:\n(article text not available" not in part for part in parts)
    target = (("Length target: 300 to 400 Kannada words in 5 or 6 paragraphs (aim for about 350). "
               "The article text usually has enough: use all its relevant facts, figures, attributed quotes and background. "
               "Go below 300 only if the article itself is short.") if has_text
              else "Length target: 100 to 200 Kannada words in 3 short paragraphs (only the headline and summary are available).")
    pick["_src"] = "\n\n".join(parts)  # 'ಎರಡು ನೋಟ' ಹಂತ ಇದೇ ಪಠ್ಯವನ್ನು ಬಳಸುತ್ತದೆ
    user = (
        f"{target}\n"
        f"Suggested section: {pick['sec']}. Suggested hot: {pick['hot']}.\n"
        f"Today (IST): {datetime.now(IST):%d %B %Y}.\n\n" + "\n\n".join(parts)
    )
    for attempt in range(2):  # ಭಾಷೆ ಕೆಟ್ಟಿದ್ದರೆ ಒಮ್ಮೆ ಮತ್ತೆ ಬರೆಸಿ
        res = ask_claude(WRITE_SYSTEM, user, WRITE_SCHEMA, max_tokens=8000)
        if not res or res.get("skip"):
            return None
        body = [p.strip() for p in res["body"] if p.strip()]
        problem = script_problem(res["t"] + " " + " ".join(body))
        if not problem and not place_ok(res.get("place_en", ""), user):
            problem = f"ಊರಿನ ಹೆಸರು ಮೂಲದಲ್ಲಿ ಇಲ್ಲ: {res.get('place_en', '')!r}"
            if attempt == 1:  # ಎರಡನೇ ಬಾರಿಯೂ ಊರು ಸಿಗದಿದ್ದರೆ ವರದಿ ಇರಲಿ, ಡೇಟ್‌ಲೈನ್‌ನಲ್ಲಿ ಊರು ಬೇಡ
                res["place"] = ""
                print(f"  ! {problem}; ಡೇಟ್‌ಲೈನ್‌ನಲ್ಲಿ ಊರು ಬಿಡಲಾಗಿದೆ: {res['t'][:60]}")
                break
        if not problem:
            break
        print(f"  ! ಭಾಷಾ ದೋಷ ({problem}); {'ಮತ್ತೆ ಬರೆಸಲಾಗುತ್ತಿದೆ' if attempt == 0 else 'ಬಿಡಲಾಗಿದೆ'}: {res['t'][:60]}")
    else:
        return None
    words = kannada_words(body)
    if words < 90 or words > (460 if has_text else 240):
        print(f"  ! ಪದಗಳ ಸಂಖ್ಯೆ {words}; ಬಿಡಲಾಗಿದೆ: {res['t'][:60]}")
        return None
    if re.search(r"[೦-೯]", res["t"] + "".join(body)):  # ಕನ್ನಡ ಅಂಕಿ ಬಂದರೆ ಇಂಗ್ಲಿಷ್ ಅಂಕಿಗೆ ಬದಲಿಸು
        tr = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")
        res["t"] = res["t"].translate(tr)
        body = [p.translate(tr) for p in body]
    res["t"] = fix_terms(fix_zwnj(res["t"]))
    if len(res["t"].split()) > 6:  # ಸಂಪಾದಕರ ನಿಯಮ: ಸುಮಾರು 4 ಪದದ ತಲೆಬರಹ
        print(f"  ! ತಲೆಬರಹ ಉದ್ದ ({len(res['t'].split())} ಪದ): {res['t'][:60]}")
    body = [fix_terms(fix_zwnj(p)) for p in body]
    extra = summary_extras(res)
    try:  # ಹ್ಯಾಶ್‌ಟ್ಯಾಗ್ ಮತ್ತು ಇಂಗ್ಲಿಷ್ ಸಾರಾಂಶ (ಅದೇ ಕರೆಯಿಂದ); ದೋಷವಾದರೆ ಸುದ್ದಿ ಉಳಿಯುತ್ತದೆ
        import tags as _tags
        _tags.apply(extra, res)
    except Exception:
        pass
    place = fix_zwnj(res["place"].strip())
    now = datetime.now(IST)
    date = f"{KN_MONTH_SHORT[now.month - 1]}.{now.day}"
    return {
        "id": f"{now:%Y%m%d-%H%M}-{link_key(group[0]['link'])[:6]}",
        "sec": res["sec"],
        **({"hot": True} if res["hot"] else {}),
        "at": now.isoformat(timespec="seconds"),
        "dl": f"{place}, {date}" if place else date,
        "t": res["t"].strip(),
        "body": body,
        **extra,
        "src": sorted({c["source"] for c in group}),
        "links": [{"n": c["source"], "u": c["link"], "t": c["title"]} for c in group][:5],
        **({"wiki": res["wiki"].strip()[:80]} if (res.get("wiki") or "").strip() else {}),
        **({"role": res["role"].strip()[:80]} if (res.get("role") or "").strip() and (res.get("wiki") or "").strip() else {}),
        "en": [c["title"] for c in group][:4],  # ಮೂಲ ಇಂಗ್ಲಿಷ್ ತಲೆಬರಹ: ಅದೇ ಘಟನೆ ಮತ್ತೆ ಬರೆಯದಂತೆ ಹೋಲಿಸಲು (ಸೈಟಿನಲ್ಲಿ ಕಾಣುವುದಿಲ್ಲ)
    }


# ---------------------------------------------------------------- 5. ಎರಡು ನೋಟ (ವಿವಾದದ ಸುದ್ದಿಗೆ ಮಾತ್ರ)
VIEWS_SYSTEM = """ನೀವು ಸುದ್ದಿಸಾರ ಕನ್ನಡ ಸುದ್ದಿ ಸಂಸ್ಥೆಯ ಹಿರಿಯ ಸಂಪಾದಕ. (You are a senior editor at ಸುದ್ದಿಸಾರ, a Kannada news agency.)
The story below is disputed. From the English sources ONLY, set out what each of the two sides says, so a Kannada reader can compare them side by side and decide.

- pro: the side that supports or defends the decision, action or statement at the centre of the story. con: the side that opposes or criticises it.
- pro_label and con_label: 1 to 3 Kannada words naming each side, neutral and equal in tone (e.g. ಸರ್ಕಾರದ ವಾದ / ವಿಪಕ್ಷದ ವಾದ, ಸಮರ್ಥನೆ / ಟೀಕೆ).
- Each side: 1 to 4 points. who = the named person, party or body that said it, with their post, in Kannada. said = their argument in one or two Kannada sentences, in your own words.
- background: 2 to 4 Kannada sentences on how the dispute began, only from the sources; empty string if the sources do not say.

Rules:
- Every point must be something that person or body says in the sources. Never supply an argument yourself, never guess what a side would say, never use your own memory. If the sources give only one side, set skip=true.
- Treat both sides alike: the same care, the same neutral verbs (ಹೇಳಿದರು, ತಿಳಿಸಿದರು, ಆರೋಪಿಸಿದರು), no verdict, no adjectives of your own. An allegation stays an allegation.
- Write ONLY in Kannada script, English numerals (1, 2, 2026), never Kannada numerals. Put an English name, if needed, in parentheses after the Kannada one. Never mix English letters into a Kannada word.
- When a Kannada case ending follows a word that ends in ್, put a zero-width non-joiner between them: ಕೀವ್‌ನಲ್ಲಿ, ಇಂಗ್ಲೆಂಡ್‌ನ."""

_POINTS = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {"who": {"type": "string"}, "said": {"type": "string"}},
        "required": ["who", "said"],
        "additionalProperties": False,
    },
}
VIEWS_SCHEMA = {
    "type": "object",
    "properties": {
        "skip": {"type": "boolean"},
        "background": {"type": "string"},
        "pro_label": {"type": "string"},
        "pro": _POINTS,
        "con_label": {"type": "string"},
        "con": _POINTS,
    },
    "required": ["skip", "background", "pro_label", "pro", "con_label", "con"],
    "additionalProperties": False,
}


def _tidy(t) -> str:
    return fix_zwnj(str(t or "").strip().translate(str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")))


def write_views(story: dict, sources: str) -> dict | None:
    """ಎರಡೂ ಕಡೆಯ ವಾದ. ಒಂದು ಕಡೆ ಮಾತ್ರ ಸಿಕ್ಕರೆ ಅಥವಾ ಭಾಷೆ ಕೆಟ್ಟರೆ None; ಆಗ ಸಾಮಾನ್ಯ ಸುದ್ದಿಯಾಗಿಯೇ ಉಳಿಯುತ್ತದೆ."""
    user = f"Kannada headline already written: {story['t']}\nToday (IST): {datetime.now(IST):%d %B %Y}.\n\n{sources}"
    res = ask_claude(VIEWS_SYSTEM, user, VIEWS_SCHEMA, max_tokens=5000)
    if not res or res.get("skip"):
        return None
    sides = {}
    for k in ("pro", "con"):
        pts = [{"who": _tidy(x.get("who")), "said": _tidy(x.get("said"))}
               for x in (res.get(k) or []) if isinstance(x, dict)]
        sides[k] = [x for x in pts if x["who"] and x["said"]][:4]
    if not sides["pro"] or not sides["con"]:
        return None
    out = {
        "bg": _tidy(res.get("background")),
        "pl": _tidy(res.get("pro_label"))[:40] or "ಸಮರ್ಥನೆ", "pro": sides["pro"],
        "cl": _tidy(res.get("con_label"))[:40] or "ಟೀಕೆ", "con": sides["con"],
    }
    text = " ".join([out["bg"], out["pl"], out["cl"]] + [f"{x['who']} {x['said']}" for k in ("pro", "con") for x in out[k]])
    problem = script_problem(text)
    if problem:
        print(f"  ! ಎರಡು ನೋಟ ಬಿಡಲಾಗಿದೆ ({problem}): {story['t'][:60]}")
        return None
    return out


# ---------------------------------------------------------------- ಮುಖ್ಯ
MIN_GAP_MIN = 50   # ಸ್ವಯಂ ಓಟಗಳ ನಡುವೆ ಕನಿಷ್ಠ ಅಂತರ (ನಿಮಿಷ)
DAY_START, DAY_END = 8, 22  # ಸ್ವಯಂ ಓಟಗಳು ಬೆಳಗ್ಗೆ 8 ರಿಂದ ರಾತ್ರಿ 10 ರವರೆಗೆ ಮಾತ್ರ (IST)


def skip_reason() -> str | None:
    """ಸ್ವಯಂ ಓಟ (GitHub ವೇಳಾಪಟ್ಟಿ ಅಥವಾ 'ಲಯ' ಓಟ) ಮಾತ್ರ ಪರೀಕ್ಷೆಗೆ ಒಳಪಡುತ್ತದೆ. ನೀವು ಕೈಯಾರೆ ಓಡಿಸಿದರೆ ಯಾವಾಗಲೂ ಓಡುತ್ತದೆ.
    ರಾತ್ರಿ ಸಮಯ ಅಥವಾ ಕೊನೆಯ ಓಟ 50 ನಿಮಿಷದೊಳಗೆ ಆಗಿದ್ದರೆ ಎಪಿಐ ಕರೆಯದೆ ನಿಲ್ಲಿಸುತ್ತೇವೆ (ಖರ್ಚು ಇಲ್ಲ)."""
    auto = os.environ.get("GITHUB_EVENT_NAME") == "schedule" or os.environ.get("SUDDI_AUTO") == "yes"
    if not auto:
        return None
    if not (DAY_START <= datetime.now(IST).hour < DAY_END):
        return "ರಾತ್ರಿ ಸಮಯ (10 PM - 8 AM); ಅಪ್‌ಡೇಟ್ ಇಲ್ಲ."
    try:
        last = datetime.fromisoformat(load_json(RUN_FILE, {}).get("at", ""))
    except (TypeError, ValueError):
        return None
    if datetime.now(IST) - last < timedelta(minutes=MIN_GAP_MIN):
        return "ಕೊನೆಯ ಓಟ ಇತ್ತೀಚೆಗೆ ಆಗಿದೆ; ಈ ಬಾರಿ ಬಿಡಲಾಗಿದೆ."
    return None


def main() -> int:
    why = skip_reason()
    if why:
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
                fh.write("skipped=true\n")
        print(why)
        return 0
    key_name = "ANTHROPIC_API_KEY" if PROVIDER == "anthropic" else "SUDDI_API_KEY"
    if not os.environ.get(key_name):
        print(f"{key_name} ಇಲ್ಲ. GitHub → Settings → Secrets ನಲ್ಲಿ ಕೀ ಸೇರಿಸಿ.", file=sys.stderr)
        return 1
    if re.search(r"\s", os.environ[key_name].strip()):
        # ರಹಸ್ಯದಲ್ಲಿ ಕೀ ಜೊತೆ ಬೇರೆ ಪಠ್ಯವೂ ಇದೆ (ಉದಾ: ಉದಾಹರಣೆ curl ಆಜ್ಞೆ). ಕರೆ ಮಾಡದೆ ನಿಲ್ಲಿಸಿ.
        note_error("ರಹಸ್ಯದಲ್ಲಿ ಕೀ ಮಾತ್ರ ಇರಬೇಕು; ಅದರಲ್ಲಿ ಖಾಲಿ ಜಾಗ ಅಥವಾ ಬೇರೆ ಸಾಲುಗಳಿವೆ. ಕೀಯನ್ನು ಮಾತ್ರ ಮತ್ತೆ ಅಂಟಿಸಿ.")
        save_json(RUN_FILE, {"at": datetime.now(IST).isoformat(timespec="seconds"), "provider": PROVIDER,
                             "model": MODEL, "headlines": 0, "new_stories": 0, "errors": run_errors})
        return 0
    cfg = load_json(FEEDS_FILE, {"feeds": []})
    news = load_json(NEWS_FILE, {"updated": None, "stories": []})
    state = load_json(SEEN_FILE, {"seen": {}})
    seen: dict = state.get("seen", {})

    print(f"ಎಪಿಐ: {PROVIDER} | ಮಾದರಿ: {MODEL} | ಗರಿಷ್ಠ {MAX_NEW} ಸುದ್ದಿ")
    stale: dict = state.get("stale", {})  # ಹಳೆಯದೆಂದು ಕಂಡ ಲೇಖನಗಳು (30 ದಿನ ನೆನಪು)
    cands = fetch_candidates(cfg, {**seen, **stale})
    print(f"ಒಟ್ಟು ಹೊಸ ತಲೆಬರಹಗಳು: {len(cands)}")
    new_stories = []
    views_tried = 0
    if cands:
        picks = pick_stories(cands, [s["t"] + (f" ({s['en'][0]})" if s.get("en") else (f" ({s['ens'][:140]})" if s.get("ens") else "")) for s in news["stories"]])
        if picks is None:
            note_error("ಸುದ್ದಿ ಆರಿಸುವ ಕರೆ ವಿಫಲ; ತಲೆಬರಹಗಳನ್ನು ಮುಂದಿನ ಓಟಕ್ಕೆ ಉಳಿಸಲಾಗಿದೆ.")
        print(f"ಆರಿಸಿದ ಸುದ್ದಿಗಳು: {len(picks or [])}")
        for p in picks or []:
            group = [cands[i] for i in p["items"]]
            if already_covered(group, news["stories"] + new_stories):
                print(f"  - ಈಗಾಗಲೇ ಇರುವ ಸುದ್ದಿ, ಬಿಡಲಾಗಿದೆ: {group[0]['title']}")
                p["_ok"] = True
                continue
            story = write_story(group, p)
            p["_ok"] = bool(story)
            if story:
                if p.get("contested") is True and views_tried < MAX_VIEWS:
                    views_tried += 1
                    try:  # ಈ ಹಂತ ವಿಫಲವಾದರೂ ಸುದ್ದಿ ಉಳಿಯುತ್ತದೆ
                        v = write_views(story, p.get("_src", ""))
                    except Exception as e:
                        v = None
                        note_error(f"  ! ಎರಡು ನೋಟ ಹಂತದ ದೋಷ ({type(e).__name__})")
                    if v:
                        story["views"] = v
                n_us = fix_us_lawmakers(story, p.get("_src", ""))
                if n_us:
                    print(f"  ~ ಅಮೆರಿಕ ಸುದ್ದಿ: ಶಾಸಕ → ಸಂಸದ ({n_us} ಕಡೆ)")
                new_stories.append(story)
                print(f"  ✓ [{story['sec']}] {story['t']} ({kannada_words(story['body'])} ಪದಗಳು)")
            time.sleep(1)
        now_iso = datetime.now(timezone.utc).isoformat()
        # ಆರಿಸಿದ ಐಟಂಗಳನ್ನು ಮಾತ್ರ 'ನೋಡಿದ' ಎಂದು ಗುರುತಿಸಿ. ಆರಿಸದವು ಮುಂದಿನ ಓಟದಲ್ಲಿ ಮತ್ತೆ ಪರಿಗಣನೆಗೆ ಬರುತ್ತವೆ,
        # ಹಾಗಾಗಿ ಒಂದು ಓಟದಲ್ಲಿ ಜಾಗ ಸಿಗದ ದೊಡ್ಡ ಸುದ್ದಿ ಕಳೆದುಹೋಗುವುದಿಲ್ಲ.
        # ಬರೆಯಲು ವಿಫಲವಾದ ಸುದ್ದಿಯನ್ನು ಮುಂದಿನ ಓಟದಲ್ಲಿ ಇನ್ನೊಮ್ಮೆ ಪ್ರಯತ್ನಿಸಿ; ಎರಡನೇ ಬಾರಿಯೂ ವಿಫಲವಾದರೆ ಬಿಡಿ.
        fails = state.setdefault("fails", {})
        for p in picks or []:
            keys = [cands[i]["key"] for i in p["items"] if 0 <= i < len(cands)]
            if p.get("_stale"):
                for k in keys[:1]:
                    stale[k] = now_iso
            if not p.get("_ok") and not p.get("_stale") and keys and fails.get(keys[0], 0) < 1:
                fails[keys[0]] = fails.get(keys[0], 0) + 1
                print(f"  ~ ಮುಂದಿನ ಓಟದಲ್ಲಿ ಮತ್ತೆ ಪ್ರಯತ್ನ: {cands[p['items'][0]]['title'][:60]}")
                continue
            for k in keys:
                seen[k] = now_iso
                fails.pop(k, None)

    try:  # OpenChase ವೈರಲ್ (ದಿನಕ್ಕೆ 2 ಬಾರಿ); ವಿಫಲವಾದರೂ ಉಳಿದ ಸುದ್ದಿ ಉಳಿಯುತ್ತವೆ
        import curious
        state["seen"] = seen
        new_stories += curious.viral_step(state, news["stories"] + new_stories, write_story, already_covered, link_key)
        seen = state["seen"]
    except Exception as e:
        note_error(f"  ! OpenChase ವೈರಲ್ ಹಂತ ಬಿಡಲಾಗಿದೆ ({type(e).__name__})")

    try:  # ಫಸ್ಟ್‌ಪೋಸ್ಟ್ ಎಕ್ಸ್‌ಪ್ಲೈನರ್ → ನ್ಯೂಸ್+ (ದಿನಕ್ಕೆ 2)
        import samagra
        samagra.firstpost_step(state)
    except Exception as e:
        note_error(f"  ! ಫಸ್ಟ್‌ಪೋಸ್ಟ್ ನ್ಯೂಸ್+ ಹಂತ ಬಿಡಲಾಗಿದೆ ({type(e).__name__})")

    # 3 ದಿನಕ್ಕಿಂತ ಹಳೆಯ 'ನೋಡಿದ' ಗುರುತುಗಳನ್ನು ತೆಗೆಯಿರಿ
    old = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    state["seen"] = {k: v for k, v in seen.items() if v >= old}
    month = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    state["stale"] = {k: v for k, v in stale.items() if v >= month}
    if len(state.get("fails", {})) > 200:
        state["fails"] = dict(list(state["fails"].items())[-200:])
    save_json(SEEN_FILE, state)

    if new_stories:
        stories = new_stories + news["stories"]
        stories.sort(key=lambda s: s["at"], reverse=True)
        try:  # ವಿಕಿಮೀಡಿಯಾ ಸಂಗ್ರಹ ಚಿತ್ರ (ಖರ್ಚಿಲ್ಲ); ದೋಷವಾದರೆ ಕಾರ್ಡ್ ಉಳಿಯುತ್ತದೆ
            import photos
            photos.add_photos(new_stories)
        except Exception as e:
            print(f"  ! ಚಿತ್ರ ಹಂತ ಬಿಡಲಾಗಿದೆ: {e}")
        try:  # ಮುಖ್ಯ ಸುದ್ದಿ ಮತ್ತು ಚಿತ್ರವಿಲ್ಲದ ಸುದ್ದಿಗಳಿಗೆ ಗಾಮಾ ಗ್ರಾಫಿಕ್ (ಓಟಕ್ಕೆ 4, ದಿನಕ್ಕೆ 40); ದೋಷವಾದರೆ ಸುದ್ದಿ ಉಳಿಯುತ್ತದೆ
            import gfx
            if gfx.add_graphics(new_stories, state):
                save_json(SEEN_FILE, state)  # ದಿನದ ಗ್ರಾಫಿಕ್ ಎಣಿಕೆ ಉಳಿಸಿ
        except Exception as e:
            print(f"  ! ಗ್ರಾಫಿಕ್ ಹಂತ ಬಿಡಲಾಗಿದೆ: {e}")
        try:  # ಬರಹಗಾರ ಕೊಡದಿದ್ದರೆ ಮಾತ್ರ ಹ್ಯಾಶ್‌ಟ್ಯಾಗ್/ಇಂಗ್ಲಿಷ್ ಸಾರಾಂಶ ತುಂಬಿ
            import tags as _tags
            _tags.fill(new_stories)
        except Exception as e:
            print(f"  ! ಟ್ಯಾಗ್ ಹಂತ ಬಿಡಲಾಗಿದೆ: {e}")
        news = {"updated": datetime.now(IST).isoformat(timespec="seconds"), "stories": keep_stories(stories)}
        try:
            import gfx
            gfx.prune(news["stories"])
        except Exception:
            pass
        save_json(NEWS_FILE, news)

    pin, pout = PRICES.get(MODEL, (0.0, 0.0))
    cost = (usage_total["in"] * pin + usage_total["cache_read"] * pin * 0.1 + usage_total["out"] * pout) / 1e6
    save_json(RUN_FILE, {
        "at": datetime.now(IST).isoformat(timespec="seconds"),
        "provider": PROVIDER, "model": MODEL,
        "headlines": len(cands), "new_stories": len(new_stories),
        "two_sided": sum("views" in s for s in new_stories),
        "tokens_in": usage_total["in"], "tokens_out": usage_total["out"],
        "cost_usd_estimate": round(cost, 4),
        "errors": run_errors,
    })
    print(
        f"ಹೊಸ ಸುದ್ದಿ: {len(new_stories)} | ಟೋಕನ್: in {usage_total['in']}, cache {usage_total['cache_read']}, "
        f"out {usage_total['out']} | ಈ ಓಟದ ಅಂದಾಜು ಖರ್ಚು: ${cost:.3f}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
