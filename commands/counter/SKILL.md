---
name: counter
description: "The number you say rolls up digit by digit (only a number you really said) (reel-kit). Use when the user types /counter or asks for this on a video."
---

# /counter

The number you say rolls up digit by digit (only a number you really said).

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`counter`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "counter", "to": "240", "suffix": "%", "label": "...", "at": N}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
