---
name: trial-reels
description: "Three test versions of a finished reel to try on non-followers (reel-kit). Use when the user types /trial-reels or asks for this on a video."
---

# /trial-reels

Three test versions of a finished reel to try on non-followers.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

Run `PY KIT/scripts/trial_reels.py "<final.mp4>" "<folder>/trials" [--hook from to]`: 1.1x faster, a cold open that starts on the strongest line (pick it from the transcript, `--hook` in seconds of the final), and a closer frame. No new words are added.
