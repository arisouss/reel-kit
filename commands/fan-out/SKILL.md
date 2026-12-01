---
name: fan-out
description: "One thing hands a token to many (a lead to a team, a chat to helpers) (reel-kit). Use when the user types /fan-out or asks for this on a video."
---

# /fan-out

One thing hands a token to many (a lead to a team, a chat to helpers).

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`fanout`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "fanout", "from": "...", "to": ["...", "..."], "token": "...", "at": [N, N]}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
