---
name: clone
description: "Copies of you pop out to the sides (reel-kit). Use when the user types /clone or asks for this on a video."
---

# /clone

Copies of you pop out to the sides.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit effect behind the speaker. Run prep with `--cutout` (section A step 1). Add it to `stage.json` under `"behind"` on a CLOSE shot:

```json
{"type": "clone", "at": [N, N]}
```

Then render (section A steps 5 and 6). Use `"strict": false` if this is the only effect.
