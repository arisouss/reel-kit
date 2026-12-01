---
name: tick
description: "A waiting ring turns into a red tick on the word (reel-kit). Use when the user types /tick or asks for this on a video."
---

# /tick

A waiting ring turns into a red tick on the word.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`result`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "result", "title": "Result", "at": N}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
