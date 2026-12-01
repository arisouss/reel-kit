---
name: reel-script
description: "Write what to say for a reel, line by line, with the effect that goes on each line, before you film (reel-kit). Use when the user types /reel-script or asks for this on a video."
---

# /reel-script

Write what to say for a reel, line by line, with the effect that goes on each line, before you film.

Read `~/.claude/skills/reel-kit/SKILL.md` first (setup, paths, rules), then do this.

Ask (in one message) for the topic, who it is for, and how long (15 to 40 seconds). Then write:

1. Three hook options for the first line (under 10 words each, a surprise, a number they really have, or a strong claim they can back).
2. The script: short spoken lines, one idea each, in their own voice (plain words, no hype words). Mark the line to pause after.
3. A table: line | what they say | effect | the command (for example `/pills` on a list, `/big-word` on one strong word, `/match` on "X goes with Y", `/orbit` or `/clone` on the hook, `/neon` or `/cover` on a title line, `/zoom` on the ending). At most one effect per line, 4 to 7 in all.
4. How to film it: phone vertical at eye level, face in the middle third, light in front, a quiet room, 1 second of silence before and after each line, two takes of the hook.

After they film, `/edit-reel` uses this table as the plan.
