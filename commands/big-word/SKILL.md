---
name: big-word
description: "One word or number slams in huge above you (reel-kit). Use when the user types /big-word or asks for this on a video."
---

# /big-word

One word or number slams in huge above you.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`bigword`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "bigword", "text": "STOPPED", "at": N, "sub": "...", "sub_at": N}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
