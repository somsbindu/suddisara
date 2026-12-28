"""ಹೊಸ ಎಪಿಐ ಕೀ ಪರೀಕ್ಷೆ: ಕೀ ಯಾವ ಸೇವೆಯದು (Groq: gsk_, xAI Grok: xai-) ಎಂದು ಗುರುತಿಸಿ, ಮಾದರಿಗಳ ಪಟ್ಟಿ,
ನಂತರ ಒಂದು ಸುದ್ದಿಯನ್ನು ಕನ್ನಡದಲ್ಲಿ ಬರೆಸಿ ನೋಡುತ್ತದೆ. ಕೀಯನ್ನು ಎಂದೂ ಮುದ್ರಿಸುವುದಿಲ್ಲ. ಸೈಟ್ ಬದಲಾಗುವುದಿಲ್ಲ."""
import os, re, subprocess, sys, time
import requests
key = os.environ.get("TEST_KEY", "").strip()
if not key:
    print("KEY ಸಿಗಲಿಲ್ಲ"); sys.exit(0)
if os.environ.get("SVC") == "kimi":  # ಸಂಪಾದಕರು ತಿಳಿಸಿದಂತೆ ಕಿಮಿ (ಮೂನ್‌ಶಾಟ್) ಕೀ; ಆ ಸೇವೆಗೆ ಮಾತ್ರ
    svc, base, pref = "Kimi (Moonshot)", "https://api.moonshot.ai/v1", ["kimi-k2.6", "kimi-k2.5", "kimi-k2-turbo", "kimi-k2", "kimi-latest"]
elif key.startswith("gsk_"):
    svc, base, pref = "Groq", "https://api.groq.com/openai/v1", ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "moonshotai/kimi", "llama"]
elif key.startswith("xai-"):
    svc, base, pref = "xAI Grok", "https://api.x.ai/v1", ["grok-4.5", "grok-4", "grok-3"]
else:
    print("KEY ಆರಂಭ ಗುರುತಿಸಲಾಗಲಿಲ್ಲ:", key[:4] + "…"); svc, base, pref = "unknown", "", []
print("SERVICE", svc)
if not base:
    sys.exit(0)
r = requests.get(f"{base}/models", headers={"Authorization": f"Bearer {key}"}, timeout=30)
print("MODELS status", r.status_code, "" if r.ok else r.text[:200].replace(key, "***"))
ids = sorted(m["id"] for m in (r.json().get("data") or [])) if r.ok else []
for i in ids:
    print("MODEL", i)
lim = {k: v for k, v in r.headers.items() if "ratelimit" in k.lower()}
print("RATELIMIT headers", lim)
if os.environ.get("PING"):  # ಒಂದು ಚಿಕ್ಕ ಕರೆ: ದೋಷದ ಕಾರಣ ನೋಡಲು (ಕೀ ಮುದ್ರಿಸುವುದಿಲ್ಲ)
    for m in [x for x in os.environ["PING"].split(",") if x]:
        r = requests.post(f"{base}/chat/completions", headers={"Authorization": f"Bearer {key}"},
                          json={"model": m, "messages": [{"role": "user", "content": "Reply with: ok"}], "max_tokens": 5}, timeout=60)
        print("PING", m, r.status_code, r.text[:400].replace(key, "***"))
        print("PINGHDR", {k: v for k, v in r.headers.items() if any(w in k.lower() for w in ("limit", "remain", "retry"))})
    sys.exit(0)
order = [m for m in os.environ.get("TRY", "").split(",") if m.strip()]
if not order:
    for p in pref:
        hit = next((i for i in ids if i.startswith(p)), None)
        if hit and hit not in order:
            order.append(hit)
for m in order[:2]:
    print(f"\n===== TRY {m}")
    env = dict(os.environ, SUDDI_PROVIDER="openai", SUDDI_BASE_URL=base, SUDDI_API_KEY=key, SUDDI_MODEL=m)
    t = time.time()
    try:
        p = subprocess.run([sys.executable, "tools/debug_call.py"], env=env, capture_output=True, text=True, timeout=420)
        out = p.stdout + "\n" + p.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT 420s"
    print(out.replace(key, "***")[-3000:])
    print(f"TIME {time.time() - t:.0f}s")
