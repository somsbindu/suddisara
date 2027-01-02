"""OpenChase ಕೀ ಪರೀಕ್ಷೆ: ಉಳಿಕೆ ಕ್ರೆಡಿಟ್, ವೈರಲ್ ಅಭ್ಯರ್ಥಿಗಳು ಮತ್ತು ಒಂದು ಪ್ರತಿಕ್ರಿಯೆ ಸಾರ. ಸೈಟ್ ಬದಲಾಗುವುದಿಲ್ಲ. ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import json, os, sys
sys.path.insert(0, ".")
import curious as c
if not c.key():
    print("CURIOUSNEWS ರಹಸ್ಯ ಇಲ್ಲ"); sys.exit(1)
print("balance:", json.dumps(c.balance()))
v = c.viral_candidates(max_stories=6)
print("viral candidates:", json.dumps(v, ensure_ascii=False, indent=1)[:4000])
print("credits so far:", c.used["credits"])
topic = os.environ.get("TOPIC") or "US Israel strikes on Iran"
r = c.reactions(topic)
print("reactions for", topic, ":\n", r[:2500])
print("credits used:", c.used["credits"])
print("balance after:", json.dumps(c.balance()))
