---
name: captions
description: "Change the caption look (reel-kit). Use when the user types /captions or asks for this on a video."
---

# /captions

Change the caption look.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

In `stage.json` set `"captions"` to `pill` (default: words build in, key words on a red pill), `box` (one black box, the current word red), `karaoke` (the whole line shows, each word lights up as it is said) or `word` (one big word at a time). Then render the final again.
