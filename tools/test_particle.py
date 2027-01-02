"""Particle (ರಹಸ್ಯ samiteapi) ಪರೀಕ್ಷೆ: ಹುಡುಕಾಟ ಫಲಿತಾಂಶದ ರಚನೆ (1 ಕರೆ, ~$0.03). ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import json, os, sys
sys.path.insert(0, ".")
import particle
r = particle._get("/v1/podcasts/episodes/search", semantic_search="Iran US strikes Strait of Hormuz", limit=3)
def trim(x, d=0):
    if isinstance(x, dict): return {k: trim(v, d+1) for k, v in list(x.items())[:20] if "key" not in k.lower()}
    if isinstance(x, list): return [trim(v, d+1) for v in x[:2]]
    if isinstance(x, str): return x[:160]
    return x
print(json.dumps(trim(r), ensure_ascii=False, indent=1)[:4000])
print("usage", particle._get("/v1/me/usage"))
