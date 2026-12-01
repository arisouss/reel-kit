#!/usr/bin/env bash
# reel-kit one-time setup. Safe to run again: it skips what is already there and prints READY at the end.
# Everything goes into ~/.reel-kit (about 2 GB): a Python environment, the video renderer, two small AI models
# (speech-to-text and the person cutout) and the sound effects. Nothing is sent anywhere.
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"
T="${REEL_KIT_TOOLS:-$HOME/.reel-kit}"
mkdir -p "$T/models/mediapipe" "$T/sounds" "$T/remotion"

have() { command -v "$1" >/dev/null 2>&1; }
brew_or_stop() {  # $1 = command, $2 = brew package, $3 = what to tell the user
  if have "$1"; then return; fi
  if have brew; then echo "Installing $2 (one time)..."; brew install "$2" >/dev/null; else echo "NEED_$3"; exit 1; fi
}

[ "$(uname)" = "Darwin" ] || echo "Note: reel-kit is tested on macOS. Linux should work; Windows is not supported yet."
if ! have brew && { ! have ffmpeg || ! have node; }; then
  echo "NEED_HOMEBREW: install Homebrew first (paste the line from https://brew.sh into Terminal), then run this again"; exit 1
fi
brew_or_stop ffmpeg ffmpeg FFMPEG
brew_or_stop node node NODE

# Python 3.10 to 3.12 (mediapipe does not support every newer version yet)
PY=""
for v in python3.12 python3.11 python3.10; do
  if have "$v"; then PY="$v"; break; fi
done
if [ -z "$PY" ]; then
  if have brew; then echo "Installing Python 3.12 (one time)..."; brew install python@3.12 >/dev/null; PY=python3.12
  else echo "NEED_PYTHON: install Python 3.12 from python.org, then run this again"; exit 1; fi
fi
if [ ! -x "$T/venv/bin/python" ]; then "$PY" -m venv "$T/venv"; fi
if ! "$T/venv/bin/python" -c "import mediapipe, cv2, PIL, numpy, faster_whisper" 2>/dev/null; then
  echo "Installing the Python parts (one time, 2 to 4 minutes)..."
  "$T/venv/bin/python" -m pip install -q --upgrade pip
  "$T/venv/bin/python" -m pip install -q numpy==2.5.4 opencv-python-headless==4.14.0.94 pillow==13.0.0 mediapipe==1.1.1 faster-whisper==1.2.1
fi

# the renderer (Remotion: free for individuals and teams of up to 3, see remotion.dev/license)
if [ ! -d "$T/remotion/node_modules/@remotion/cli" ]; then
  echo "Installing the video renderer (one time, 1 to 3 minutes)..."
  cat > "$T/remotion/package.json" <<'EOF'
{"name": "reel-kit-renderer", "private": true, "dependencies": {
 "@remotion/bundler": "4.0.537", "@remotion/cli": "4.0.537", "@remotion/renderer": "4.0.537", "remotion": "4.0.537",
 "react": "18.3.1", "react-dom": "18.3.1"}}
EOF
  (cd "$T/remotion" && npm install --silent --no-fund --no-audit >/dev/null 2>&1 && ./node_modules/.bin/remotion browser ensure >/dev/null 2>&1)
fi

# the person cutout model (Google MediaPipe, Apache 2.0)
M="$T/models/mediapipe/selfie_multiclass_256x256.tflite"
[ -s "$M" ] || curl -fsSL -o "$M" "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite"

# the sound effects: free Mixkit sounds, downloaded here on your computer (their licence does not allow sharing the files)
"$T/venv/bin/python" - "$KIT/assets/sfx/kit.json" "$T/sounds" <<'EOF'
import json, sys, urllib.request
from pathlib import Path
kit, out = json.load(open(sys.argv[1]))["sounds"], Path(sys.argv[2])
for s in kit.values():
    f = out / s["file"]
    if not f.exists() or f.stat().st_size == 0:
        req = urllib.request.Request(s["source_url"], headers={"User-Agent": "reel-kit-setup"})
        f.write_bytes(urllib.request.urlopen(req, timeout=30).read())
EOF

"$T/venv/bin/python" -c "import mediapipe, cv2, PIL, numpy, faster_whisper" && [ -s "$M" ] && [ -d "$T/remotion/node_modules/@remotion/cli" ] && echo READY
