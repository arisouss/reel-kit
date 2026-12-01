"""reel-kit setup, the part that is the same on Mac and Windows. setup.sh (Mac) and setup.ps1 (Windows) run it with
the reel-kit Python after they made sure ffmpeg, Node and Python are there.
It installs the video renderer (Remotion) into ~/.reel-kit/remotion, downloads the person cutout model and the sound
effects, and prints READY when everything is in place. Safe to run again: it skips what is already there."""
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
T = Path(os.environ.get("REEL_KIT_TOOLS", Path.home() / ".reel-kit"))
REMOTION_VERSION = "4.0.537"
MODEL = T / "models" / "mediapipe" / "selfie_multiclass_256x256.tflite"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/"
             "selfie_multiclass_256x256.tflite")


def run(cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print((r.stdout + r.stderr)[-1500:])
        sys.exit(f"SETUP FAILED: {' '.join(str(c) for c in cmd[:3])} ...")
    return r


def download(url, dst):
    if dst.exists() and dst.stat().st_size > 0:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "reel-kit-setup"})
    tmp = dst.with_suffix(dst.suffix + ".part")
    tmp.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    tmp.replace(dst)


def renderer():
    rd = T / "remotion"
    cli = rd / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
    if cli.exists():
        return cli
    print("Installing the video renderer (one time, 1 to 3 minutes)...", flush=True)
    rd.mkdir(parents=True, exist_ok=True)
    pkg = {"name": "reel-kit-renderer", "private": True, "dependencies": {
        "@remotion/bundler": REMOTION_VERSION, "@remotion/cli": REMOTION_VERSION, "@remotion/renderer": REMOTION_VERSION,
        "remotion": REMOTION_VERSION, "react": "18.3.1", "react-dom": "18.3.1"}}
    (rd / "package.json").write_text(json.dumps(pkg, indent=1), encoding="utf-8")
    npm = shutil.which("npm") or "npm"
    run([npm, "install", "--silent", "--no-fund", "--no-audit"], cwd=rd)
    run([shutil.which("node") or "node", cli, "browser", "ensure"], cwd=rd)
    return cli


def main():
    for d in ("models/mediapipe", "sounds", "remotion"):
        (T / d).mkdir(parents=True, exist_ok=True)
    cli = renderer()
    # the person cutout model (Google MediaPipe, Apache 2.0)
    download(MODEL_URL, MODEL)
    # the sound effects: free Mixkit sounds, downloaded here on your computer (their licence does not allow sharing the files)
    for s in json.loads((KIT / "assets" / "sfx" / "kit.json").read_text(encoding="utf-8"))["sounds"].values():
        download(s["source_url"], T / "sounds" / s["file"])
    import cv2, faster_whisper, mediapipe, numpy, PIL  # noqa: F401,E401 - fails loudly if the Python part is broken
    missing = [p for p in (MODEL, cli) if not p.exists()]
    if missing or not (shutil.which("ffmpeg") and shutil.which("ffprobe") and shutil.which("node")):
        sys.exit(f"SETUP FAILED: missing {[str(m) for m in missing] or 'ffmpeg, ffprobe or node on the PATH'}")
    print("READY")


if __name__ == "__main__":
    main()
