"""NVIDIA ಎಪಿಐ ಪರೀಕ್ಷೆ: ಲಭ್ಯ ಮಾದರಿಗಳ ಪಟ್ಟಿ, ನಂತರ ಒಂದೇ ಸುದ್ದಿಯನ್ನು ಕೆಲವು ಮಾದರಿಗಳಲ್ಲಿ ಕನ್ನಡದಲ್ಲಿ ಬರೆಸಿ ಹೋಲಿಕೆ.
ಕೀಯನ್ನು ಎಂದೂ ಮುದ್ರಿಸುವುದಿಲ್ಲ. NVIDIA ಉಚಿತ ಮಿತಿಯಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ; TensorFactory ಖರ್ಚು ಇಲ್ಲ."""
import os, re, subprocess, sys, time
import requests
key = os.environ.get("NVIDIA_API_KEY", "").strip()
if not key:
    print("NVIDIA_API_KEY ಇನ್ನೂ ಸೇರಿಸಿಲ್ಲ."); sys.exit(0)
if re.search(r"\s", key) or not key.startswith("nvapi-"):
    print("ರಹಸ್ಯದಲ್ಲಿ nvapi- ನಿಂದ ಶುರುವಾಗುವ ಕೀ ಮಾತ್ರ ಇರಬೇಕು."); sys.exit(0)
BASE = "https://integrate.api.nvidia.com/v1"
r = requests.get(f"{BASE}/models", headers={"Authorization": f"Bearer {key}"}, timeout=30)
print("MODELS status", r.status_code)
ids = sorted(m["id"] for m in (r.json().get("data") or [])) if r.ok else []
want = re.compile(r"kimi|glm|deepseek|qwen|minimax|nemotron-3|llama-4|sarvam|gemma", re.I)
for i in ids:
    if want.search(i):
        print("MODEL", i)
order = [m for m in os.environ.get("NV_TRY", "").split(",") if m.strip()]
if not order:
    pref = ["moonshotai/kimi", "z-ai/glm", "deepseek-ai/deepseek", "qwen/qwen3", "minimaxai/minimax", "nvidia/nemotron-3-ultra"]
    for p in pref:
        hit = next((i for i in ids if i.lower().startswith(p)), None)
        if hit and hit not in order:
            order.append(hit)
for m in order[:3]:
    print(f"\n===== TRY {m}")
    env = dict(os.environ, SUDDI_PROVIDER="openai", SUDDI_BASE_URL=BASE, SUDDI_API_KEY=key, SUDDI_MODEL=m)
    t = time.time()
    p = subprocess.run([sys.executable, "tools/debug_call.py"], env=env, capture_output=True, text=True, timeout=900)
    out = (p.stdout + "\n" + p.stderr).replace(key, "***")
    print(out[-3500:])
    print(f"TIME {time.time() - t:.0f}s")
