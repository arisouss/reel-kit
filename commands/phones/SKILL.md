---
name: phones
description: "Phones side by side with your words on each screen, one gets picked (reel-kit). Use when the user types /phones or asks for this on a video."
---

# /phones

Phones side by side with your words on each screen, one gets picked.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`phones`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "phones", "at": [N, N], "labels": ["...", "..."], "pick": 0, "pick_at": N}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
