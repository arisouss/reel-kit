---
name: checklist
description: "A checklist above you: each step ticks on the word that says it (reel-kit). Use when the user types /checklist or asks for this on a video."
---

# /checklist

A checklist above you: each step ticks on the word that says it.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`checklist`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "checklist", "title": "...", "items": [{"text": "...", "at": N}]}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
