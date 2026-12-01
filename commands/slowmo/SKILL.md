---
name: slowmo
description: "Smooth slow motion on one part of a clip (reel-kit). Use when the user types /slowmo or asks for this on a video."
---

# /slowmo

Smooth slow motion on one part of a clip.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

Run `PY KIT/scripts/quick_fx.py slowmo "<in>" "<out>" --from S --to S --speed 0.5`. The sound is dropped for that stretch, so use it on a silent moment.
