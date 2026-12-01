"""Trial reels: 3 versions of a finished reel to test on non-followers (Instagram "Trial reels"), in about 30 s ().

Usage : python trial_reels.py <final.mp4> <out_folder> [--hook 17.7 21.0]
Makes : trial_a_faster.mp4 the same reel 1.1x faster (voice pitch kept)
        trial_b_coldopen.mp4 starts on his strongest line (--hook from to, in the final's seconds), then the whole reel
        trial_c_closer.mp4 tighter framing: a 12% crop from the top-centre, scaled back to 1080x1920
No new words: every version uses only what is already in the reel . A new hook TEXT needs your OK first.
Default hook: the last 3.3 s before the fade (most reels end on the payoff line).
"""
import os as _os, subprocess as _sp, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode:  # Windows: rerun in UTF-8 mode (file text, printed symbols, tool output)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8", *_sys.argv]))
import subprocess
import sys
from pathlib import Path

from common import FFMPEG, fail, ok, probe

FF = str(FFMPEG)


def run(args):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if r.returncode:
        fail(r.stderr[-600:])


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    dur = float(probe(src)["format"]["duration"])
    if "--hook" in sys.argv:
        k = sys.argv.index("--hook")
        h0, h1 = float(sys.argv[k + 1]), float(sys.argv[k + 2])
    else:
        h1 = dur - 0.8
        h0 = max(0.0, h1 - 3.3)
    enc = ["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    run([FF, "-v", "error", "-y", "-i", src, "-filter_complex", "[0:v]setpts=PTS/1.1[v];[0:a]atempo=1.1[a]", "-map", "[v]", "-map", "[a]", *enc, out / "trial_a_faster.mp4"])
    fc = (f"[0:v]trim={h0}:{h1},setpts=PTS-STARTPTS[hv];[0:a]atrim={h0}:{h1},asetpts=PTS-STARTPTS,afade=t=out:st={h1 - h0 - 0.08}:d=0.08[ha];"
          f"[0:v]setpts=PTS-STARTPTS[fv];[0:a]afade=t=in:d=0.05[fa];[hv][ha][fv][fa]concat=n=2:v=1:a=1[v][a]")
    run([FF, "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", *enc, out / "trial_b_coldopen.mp4"])
    run([FF, "-v", "error", "-y", "-i", src, "-vf", "crop=iw*0.88:ih*0.88:(iw-iw*0.88)/2:0,scale=1080:1920", "-c:a", "copy",
         "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out / "trial_c_closer.mp4"])
    ok(f"3 trial versions in {out} (cold open uses {h0:.1f} to {h1:.1f} s)")
