"""Free clip fixes that Shorty sells as tools, done with the ffmpeg we already have ().

Usage : python quick_fx.py stabilize <in.mp4> <out.mp4>
        python quick_fx.py slowmo <in.mp4> <out.mp4> --from 3.2 --to 4.4 [--speed 0.5]
stabilize: ffmpeg deshake, then a 4% crop back to full size so the moving edges never show.
slowmo : motion-interpolated slow motion (minterpolate) for one stretch; sound is dropped for that stretch
           (use it on B-roll or a silent beat, never under his words).
Run on the raw clip before stage_prep.py, or on a B-roll clip before it goes into a TAKEOVER.
"""
import os as _os, subprocess as _sp, sys as _sys
if _os.name == "nt" and not _sys.flags.utf8_mode:  # Windows: rerun in UTF-8 mode (file text, printed symbols, tool output)
    _sys.exit(_sp.call([_sys.executable, "-X", "utf8", *_sys.argv]))
import subprocess
import sys

from common import FFMPEG, fail, ok, probe


def arg(name, default=None):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


if __name__ == "__main__":
    mode, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
    v = next(s for s in probe(src)["streams"] if s["codec_type"] == "video")
    w, h = int(v["width"]), int(v["height"])
    if mode == "stabilize":
        vf = f"deshake=rx=32:ry=32,crop=iw*0.96:ih*0.96,scale={w}:{h}"
        cmd = [FFMPEG, "-v", "error", "-y", "-i", src, "-vf", vf, "-c:v", "libx264", "-crf", "16", "-c:a", "copy", out]
    elif mode == "slowmo":
        a, b, sp = arg("--from"), arg("--to"), arg("--speed", 0.5)
        if a is None or b is None or not (0.2 <= sp < 1):
            fail("slowmo needs --from and --to, and --speed between 0.2 and 1")
        fc = (f"[0:v]trim=0:{a},setpts=PTS-STARTPTS[v0];[0:v]trim={a}:{b},setpts=PTS-STARTPTS,minterpolate=fps={round(30 / sp)}:mi_mode=mci:mc_mode=aobmc,"
              f"setpts=PTS/{sp},fps=30[v1];[0:v]trim=start={b},setpts=PTS-STARTPTS[v2];[v0][v1][v2]concat=n=3:v=1:a=0[v]")
        cmd = [FFMPEG, "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264", "-crf", "16", "-r", "30", out]
    else:
        fail("mode must be stabilize or slowmo")
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        fail(r.stderr[-500:])
    ok(f"{mode}: {out}")
