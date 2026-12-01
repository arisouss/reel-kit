"""reel-kit smoke test, run by GitHub on a Windows and a Mac computer after every change (.github/workflows/test.yml).
It edits a short test video from start to finish the way /edit-reel does: prep, words, a plan with three layouts,
a type wall behind the speaker, the preview render, then one effect, the carousel and a stabilize.
Input: a folder with talk.mp4 (tests/presenter.mp4, an AI-made presenter, plus speech from the computer's own voice).
Run it with the reel-kit Python:  PY tests/smoke_test.py <folder>"""
import json
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
PY = sys.executable


def source_spikes(video):
    """The same click test stage_build.py runs on the mix, here on the test voice itself (to tell input from kit)."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.float32)
    w = 144
    n = len(a) // w
    A = a[:n * w].reshape(n, w)
    r = np.sqrt((A ** 2).mean(axis=1)) + 1e-6
    pk = np.abs(A).max(axis=1)
    out = []
    for h in range(9, n - 9):
        if pk[h] >= 0.3 * np.abs(a).max() and 20 * np.log10(r[h] / np.median(np.r_[r[h - 8:h - 1], r[h + 2:h + 9]])) >= 14:
            t = round(h * w / 48000, 3)
            if not out or t - out[-1] > 0.1:
                out.append(t)
    return out


def run(script, *args):
    """Runs a kit script the way Claude does: plain Python, no UTF-8 flag (the scripts must handle that themselves)."""
    cmd = [PY, str(KIT / script), *map(str, args)]
    print(">", " ".join(cmd[1:]), flush=True)
    r = subprocess.run(cmd, capture_output=True)
    out = (r.stdout + r.stderr).decode("utf-8", "replace")
    print(out[-2500:], flush=True)
    if r.returncode:
        if script.endswith("stage_build.py"):
            print("clicks already in the test voice (tight.mp4, same test scaled to its own peak):", source_spikes(Path(args[0]) / "tight.mp4"))
        sys.exit(f"SMOKE TEST FAILED at {script}")
    return out


def must(p):
    p = Path(p)
    if not p.exists() or p.stat().st_size == 0:
        sys.exit(f"SMOKE TEST FAILED: {p} is missing")
    print("ok:", p.name, p.stat().st_size, "bytes")


def main():
    work = Path(sys.argv[1]).resolve()
    video = work / "talk.mp4"
    run("scripts/stage_prep.py", video)
    wd = work / "talk_edit"
    run("scripts/cutout.py", wd)
    must(wd / "subject.webm")
    run("scripts/stage_plan.py", wd, "--words")
    words = json.loads((wd / "tight_words.json").read_text(encoding="utf-8"))["words"]
    n = len(words)
    if n < 12:
        sys.exit(f"SMOKE TEST FAILED: only {n} words heard")
    clean = [re.sub(r"[^\w'-]", "", w["w"]) for w in words]
    a, b, c = n // 4, n // 2, (3 * n) // 4
    spec = {
        "strict": False,
        "shots": [
            {"layout": "CLOSE", "from": 0},
            {"layout": "STAGE", "from": a, "card": {"type": "bigword", "text": clean[a + 1].upper(), "at": a + 1}},
            {"layout": "TAKEOVER", "from": b, "card": {"type": "chips", "items": [
                {"text": clean[b + 1], "at": b + 1}, {"text": clean[b + 2], "at": b + 2}]}},
            {"layout": "CLOSE", "from": c},
        ],
        "behind": [{"type": "typewall", "from": 0, "to": a - 1}],
    }
    (wd / "stage.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    run("scripts/stage_plan.py", wd)
    run("scripts/stage_build.py", wd, "--preview")
    must(wd / "stage" / "preview.mp4")
    run("fx/scripts/fx.py", "led-sign", video, work / "neon.png", "--start", "0", "--end", "2", "--text", "TEST", "--still", "1")
    must(next(work.glob("neon*.png")))
    run("scripts/video_carousel.py", wd)
    must(next(wd.rglob("carousel_sheet.jpg")))
    run("scripts/quick_fx.py", "stabilize", video, work / "steady.mp4")
    must(work / "steady.mp4")
    print("SMOKE TEST PASSED")


if __name__ == "__main__":
    main()
