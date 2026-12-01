---
name: match
description: "This goes with that: each thing lights up, then a line draws to its partner (reel-kit). Use when the user types /match or asks for this on a video."
---

# /match

This goes with that: each thing lights up, then a line draws to its partner.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`match`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "match", "pairs": [{"a": "...", "at": N, "b": "...", "link_at": N}]}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
