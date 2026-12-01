---
name: type-wall
description: "Your words march in big rows behind your head (reel-kit). Use when the user types /type-wall or asks for this on a video."
---

# /type-wall

Your words march in big rows behind your head.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

This is a stage-kit effect behind the speaker. Run prep with `--cutout` (section A step 1). Add it to `stage.json` under `"behind"` on a CLOSE shot:

```json
{"type": "typewall", "from": N, "to": N}
```

Then render (section A steps 5 and 6). Use `"strict": false` if this is the only effect.
