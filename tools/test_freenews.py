"""FreeNewsAPI ಪರೀಕ್ಷೆ: ಗಂಟೆಯ ಓಟಕ್ಕೆ ಸಿಗುವ ಅಭ್ಯರ್ಥಿಗಳು. ಓದುವುದು ಮಾತ್ರ; ಸೈಟ್ ಬದಲಾಗುವುದಿಲ್ಲ. ಕೀ ಮುದ್ರಣವಾಗುವುದಿಲ್ಲ."""
import sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, ".")
import freenews, update_news as u
if not freenews.key():
    print("swaranews ರಹಸ್ಯ ಇಲ್ಲ"); sys.exit(1)
for x in freenews.candidates({}, set(), datetime.now(timezone.utc) - timedelta(hours=u.MAX_AGE_HOURS), u.link_key, u.clean):
    print("-", x["time"][:16], x["source"], "|", x["title"][:90], "| text", len(x["text"]), "|", x["link"][:70])
