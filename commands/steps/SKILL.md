---
name: steps
description: "Your process as steps, A to B to C, each on its word (reel-kit). Use when the user types /steps or asks for this on a video."
---

# /steps

Your process as steps, A to B to C, each on its word.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`flow`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "flow", "steps": [{"text": "...", "at": N}]}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
