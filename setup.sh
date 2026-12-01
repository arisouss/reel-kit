#!/usr/bin/env bash
# reel-kit one-time setup. Safe to run again: it skips what is already there and prints READY at the end.
# Everything goes into ~/.reel-kit (about 2 GB): a Python environment, the video renderer, two small AI models
# (speech-to-text and the person cutout) and the sound effects. Nothing is sent anywhere.
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"
T="${REEL_KIT_TOOLS:-$HOME/.reel-kit}"
mkdir -p "$T"

have() { command -v "$1" >/dev/null 2>&1; }
brew_or_stop() {  # $1 = command, $2 = brew package, $3 = what to tell the user
  if have "$1"; then return; fi
  if have brew; then echo "Installing $2 (one time)..."; brew install "$2" >/dev/null; else echo "NEED_$3"; exit 1; fi
}

[ "$(uname)" = "Darwin" ] || echo "Note: reel-kit is tested on macOS. Linux should work. On Windows, run setup.ps1 instead."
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
  "$T/venv/bin/python" -m pip install -q -r "$KIT/fx/requirements.txt"
fi

# the renderer (Remotion: free for individuals and teams of up to 3, see remotion.dev/license), the cutout model and
# the sound effects: the same step on Mac and Windows. It prints READY at the end.
"$T/venv/bin/python" "$KIT/scripts/setup_tools.py"
