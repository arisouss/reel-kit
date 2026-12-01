---
name: switch
description: "A toggle flips, with an optional strike through the old way (reel-kit). Use when the user types /switch or asks for this on a video."
---

# /switch

A toggle flips, with an optional strike through the old way.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`switch`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "switch", "label": "...", "at": N, "strike": N}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
