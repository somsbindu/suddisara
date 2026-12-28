"""ಸಂಪಾದಕರ ವಿಡಿಯೋವನ್ನು ಸೈಟಿಗೆ ಸೇರಿಸುವುದು.
ಬಳಕೆ: python tools/video_add.py <ಮೂಲ.mp4> <id> "<ತಲೆಬರಹ>" ["<ಒಂದು ಸಾಲು>"]
mp4 ಅನ್ನು H.264, ಗರಿಷ್ಠ 1080 ಪಿಕ್ಸೆಲ್, ಸುಮಾರು 15 MB ಒಳಗೆ ಸಂಕುಚಿಸಿ docs/v/ ಗೆ ಹಾಕುತ್ತದೆ,
1 ಸೆಕೆಂಡಿನ ಚೌಕಟ್ಟನ್ನು ಪೋಸ್ಟರ್ ಮಾಡುತ್ತದೆ, docs/videos.json ಗೆ ಸೇರಿಸುತ್ತದೆ."""
import json, re, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))


def probe(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", str(f)],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    st = j["streams"][0]
    return int(st["width"]), int(st["height"]), float(j["format"]["duration"])


def _encode(src, mp4, scale, dur):
    kbps = max(600, min(3500, int(15 * 8 * 1024 / max(dur, 1)) - 128))  # ಸುಮಾರು 15 MB ಒಳಗೆ
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", scale, "-c:v", "libx264", "-preset", "slow",
                    "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.5)}k", "-bufsize", f"{kbps * 2}k",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(mp4)], check=True)


def main():
    src, vid, title = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    sub = sys.argv[4] if len(sys.argv) > 4 else ""
    assert re.fullmatch(r"[\w-]+", vid), "id: ಅಕ್ಷರ, ಅಂಕಿ, - ಮಾತ್ರ"
    w, h, dur = probe(src)
    vert = h > w
    scale = "scale=-2:'min(1920,ih)'" if vert else "scale='min(1920,iw)':-2"
    out_dir = ROOT / "docs" / "v"
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4, jpg = out_dir / f"{vid}.mp4", out_dir / f"{vid}.jpg"
    codec = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt",
                            "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip()
    if src.stat().st_size <= 15 * 1024 * 1024 and codec == "h264,yuv420p" and max(w, h) <= 1920:
        # ಈಗಾಗಲೇ ಚಿಕ್ಕ ಮತ್ತು ಸರಿಯಾದ ರೂಪದಲ್ಲಿದೆ: ಗುಣಮಟ್ಟ ಕಳೆಯದೆ ಹಾಗೆಯೇ, ವೆಬ್‌ಗೆ ತಕ್ಕಂತೆ ಮಾತ್ರ
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-c", "copy", "-movflags", "+faststart", str(mp4)], check=True)
    else:
        _encode(src, mp4, scale, dur)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(min(6.5, dur / 3)), "-i", str(mp4), "-frames:v", "1", "-q:v", "3", str(jpg)], check=True)
    p = ROOT / "docs" / "videos.json"
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"videos": []}
    data["videos"] = [v for v in data["videos"] if v.get("id") != vid]
    m, s = divmod(round(dur), 60)
    data["videos"].append({"id": vid, "t": title, "sub": sub, "at": datetime.now(IST).isoformat(timespec="seconds"),
                           "src": f"v/{vid}.mp4", "poster": f"v/{vid}.jpg", "ratio": "9:16" if vert else "16:9",
                           "dur": f"{m}:{s:02d} ನಿಮಿಷ"})
    data["updated"] = datetime.now(IST).isoformat(timespec="seconds")
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ಸೇರಿಸಲಾಗಿದೆ: {vid} ({w}x{h}, {dur:.0f} ಸೆ, {mp4.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
