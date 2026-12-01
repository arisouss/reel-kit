---
name: pick
description: "Options appear, a ring scans them and settles on one (reel-kit). Use when the user types /pick or asks for this on a video."
---

# /pick

Options appear, a ring scans them and settles on one.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`pick`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "pick", "title": "...", "options": ["...", "..."], "open": N, "at": N, "pick": 0}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
