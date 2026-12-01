"""Shared paths and helpers for the reel-kit scripts."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
# setup.sh puts the tools here: a Python venv, the Remotion renderer, the speech and cutout models, the sounds
TOOLS = Path(os.environ.get("REEL_KIT_TOOLS", Path.home() / ".reel-kit"))
FFMPEG = Path(shutil.which("ffmpeg") or "ffmpeg")
FFPROBE = Path(shutil.which("ffprobe") or "ffprobe")
NODE = shutil.which("node") or "node"
REMOTION = TOOLS / "remotion"
MODELS = TOOLS / "models"
SOUNDS = TOOLS / "sounds"

STYLE = json.loads((SKILL / "style.json").read_text(encoding="utf-8"))


def load_brand(work=None):
    """The house look (brand.json next to this kit), with any keys from the work folder's brand.json on top."""
    brand = json.loads((SKILL / "brand.json").read_text(encoding="utf-8"))
    if work and (Path(work) / "brand.json").exists():
        brand.update(json.loads((Path(work) / "brand.json").read_text(encoding="utf-8")))
    return brand


_WD = sys.argv[1] if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir() else None
STYLE["brand"] = load_brand(_WD)


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def save(p, obj):
    Path(p).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")


def run(cmd, **kw):
    kw.setdefault("capture_output", True)
    kw.setdefault("text", True)
    return subprocess.run([str(c) for c in cmd], **kw)


def probe(path):
    out = run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout
    return json.loads(out)


def fail(msg):
    print("CHECK FAILED: " + msg)
    sys.exit(1)


def ok(msg):
    print("CHECK PASSED: " + msg)


def fmt_t(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def audio_db(path, sr=16000):
    """Loudness of the audio in 10 ms frames, in dB, plus the room-noise floor (10th percentile).
    Used to put every cut in real silence."""
    import numpy as np
    raw = run([FFMPEG, "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], text=False).stdout
    a = np.frombuffer(raw, np.float32)
    hop = sr // 100
    n = len(a) // hop
    db = 20 * np.log10(np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-9)
    return db, float(np.percentile(db, 10))


def quietest(db, t0, t1):
    """Time (s) of the quietest 10 ms frame between t0 and t1, and its dB."""
    import numpy as np
    i0, i1 = max(0, int(round(t0 * 100))), min(len(db) - 1, int(round(t1 * 100)))
    if i1 <= i0:
        i = max(0, min(len(db) - 1, i0))
        return i / 100.0, float(db[i])
    # smooth over 30 ms so one quiet frame inside a word does not win
    seg = np.convolve(db[i0:i1 + 1], np.ones(3) / 3, mode="same")
    k = int(np.argmin(seg))
    return (i0 + k) / 100.0, float(seg[k])


def silent_edge(db, floor, t, limit, direction, quiet_db=5.0, run_frames=4):
    """Walk from time t toward limit (direction -1 = back, +1 = forward) and return the first moment where the sound
    has been at room level (floor + quiet_db) for run_frames x 10 ms. That is where a cut is inaudible.
    Returns None if there is no such moment before the limit."""
    import numpy as np
    sm = np.convolve(db, np.ones(3) / 3, mode="same") - floor
    i, stop, run_ = int(round(t * 100)), int(round(limit * 100)), 0
    i = max(0, min(len(sm) - 1, i))
    stop = max(0, min(len(sm) - 1, stop))
    while (i >= stop) if direction < 0 else (i <= stop):
        run_ = run_ + 1 if sm[i] <= quiet_db else 0
        if run_ >= run_frames:
            # centre of the quiet run
            return (i + direction * -(run_frames // 2)) / 100.0
        i += direction
    return None
