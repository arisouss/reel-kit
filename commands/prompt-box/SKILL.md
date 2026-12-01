---
name: prompt-box
description: "What you tell the AI types itself into a chat box above you, then the send button lights up (reel-kit). Use when the user types /prompt-box or asks for this on a video."
---

# /prompt-box

What you tell the AI types itself into a chat box above you, then the send button lights up.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit card (`prompt`). Follow section C of the engine: put this card on the line the user names, or the line where it fits best, in a STAGE shot (TAKEOVER to fill the frame):

```json
{"type": "prompt", "title": "Claude", "text": "<their words>", "at": N, "send": N}
```

`N` is a word number from `stage_plan.py --words`. Text on the card comes from the speaker's own words.
