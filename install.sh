#!/usr/bin/env bash
# Adds every reel-kit command (/orbit, /clone, /edit-reel ...) to Claude Code, then runs the one-time setup.
# Run it from the reel-kit folder in ~/.claude/skills/reel-kit. Safe to run again (it also updates the commands).
# Never overwrites a skill of yours with the same name: it skips it and says so.
#   bash install.sh             add the commands and set up the tools
#   bash install.sh --remove    take the commands out again (the tools in ~/.reel-kit stay; delete that folder to free 2 GB)
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"
SK="$HOME/.claude/skills"
mkdir -p "$SK"
added=0; skipped=""
for d in "$KIT"/commands/*/; do
  n="$(basename "$d")"; dst="$SK/$n"
  if [ "$1" = "--remove" ]; then
    [ -L "$dst" ] && [ "$(readlink "$dst")" = "${d%/}" ] && rm "$dst"
    continue
  fi
  if [ -e "$dst" ] && [ ! -L "$dst" ]; then skipped="$skipped /$n"; continue; fi
  ln -sfn "${d%/}" "$dst"; added=$((added + 1))
done
if [ "$1" = "--remove" ]; then echo "reel-kit commands removed."; exit 0; fi
echo "Added $added reel-kit commands."
[ -n "$skipped" ] && echo "Skipped (you already have a skill with that name):$skipped"
bash "$KIT/setup.sh"
echo "Restart Claude Code, then type /edit-reel or any effect, like /orbit."
