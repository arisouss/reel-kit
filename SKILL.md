---
name: reel-kit
description: The engine behind the reel-kit commands (/edit-reel, /reel-script, /orbit, /clone, /neon, /carousel and 30 more). Edits a raw vertical talking-head video into a short-form reel - tight cut, captions, cards that act out your words, effects around you, sound - and renders it on your computer for free. Use when the user types any reel-kit command, asks to edit a reel or short, or names one of the effects.
---

# reel-kit

You edit the user's raw phone video (vertical, them talking to camera) into a reel. Everything runs on their computer for free.
The user is usually not technical: keep replies short, do the work for them, never ask them to run commands themselves.

Paths: `KIT` is this skill's folder (`~/.claude/skills/reel-kit`). `PY` is the reel-kit Python:
- Mac: `~/.reel-kit/venv/bin/python`
- Windows: `~/.reel-kit/venv/Scripts/python.exe` (in PowerShell write it as `& "$HOME\.reel-kit\venv\Scripts\python.exe"`)
Run every script with `PY` and an absolute path, for example `~/.reel-kit/venv/bin/python ~/.claude/skills/reel-kit/scripts/stage_prep.py "<video>"`. Put quotes around every path (Windows user folders often have spaces).

## 0. First run (once per computer)
- Mac: run `bash KIT/install.sh` (or `bash KIT/setup.sh` if the commands are already there).
- Windows: run `powershell -ExecutionPolicy Bypass -File "KIT/install.ps1"` (or `setup.ps1`). This only allows this one script to run; it changes no setting. Missing ffmpeg, Node and Python come from winget, for this user, no admin.
It prints `READY` (first time: about 5 to 8 minutes, about 2 GB in `~/.reel-kit`).
- `NEED_HOMEBREW` (Mac): ask the user to paste the one-line installer from https://brew.sh into the Terminal app, then run setup again.
- `NEED_RESTART` (Windows): a tool was just installed. Ask the user to close and reopen Claude Code, then run setup again.
- `NEED_PYTHON`, `NEED_FFMPEG`, `NEED_NODE`: ask the user to install that one (Python 3.12 from python.org, ffmpeg from ffmpeg.org, Node LTS from nodejs.org), then run setup again.
Speech-to-text downloads its model (about 500 MB) the first time a video is transcribed.

## Two engines
1. **The stage kit** (`scripts/`, `remotion/stage/`): the whole edit. Tight cut, one row of captions, layouts that change every 1 to 2 seconds, animated cards above the speaker that act out the words, effects behind them, 3 to 5 sound effects, loudness to -14 LUFS. Driven by one small plan file, `stage.json`.
2. **The effects engine** (`fx/`, by Vibha Ramprakash, MIT): one effect on any clip - orbit, spotlight, neon sign, magazine cover, headline wall, before/after and more. It tracks the face and can put things behind the head.

## A. The whole edit (/edit-reel, or "edit this video")
1. **Prep** (about 1 to 2 minutes): `PY KIT/scripts/stage_prep.py "<video>" --cutout`. The work folder `WD` is `<video folder>/<video name>_edit/`. It writes `transcript.txt` and the tight cut (silences and restarts removed, never a word cut). Read `transcript.txt`. If a sentence was restarted or flubbed, put the word numbers to drop in `WD/drops_manual.json` (`{"drop_words": [12, 13, 14]}`) and run prep again. `--cutout` makes `subject.webm` in the background (needed only for type wall and clone).
2. **Words:** `PY KIT/scripts/stage_plan.py "WD" --words` prints every word with its number.
3. **Plan:** write `WD/stage.json`. Format and every card: the header of `scripts/stage_plan.py`. The rules the checker enforces:
   - shots are `CLOSE` (full frame on the speaker), `STAGE` (speaker shrinks into a box in the bottom half, a card above), `TAKEOVER` (the card fills the frame, their voice goes on);
   - the first and last shots are CLOSE; takeovers are 25 to 40% of the reel; something changes at least every 2.5 seconds;
   - every card lands on the word it shows; on-screen text uses only the speaker's own words (add new words to `allow_text` only with the user's OK); a number only if they said it.
   Pick the card that acts out each line: a list -> `chips`, steps -> `flow`, a choice -> `pick`, "this goes with that" -> `match`, a result -> `result`, one strong word -> `bigword`, something typed -> `prompt`, a to-do -> `checklist`, one thing handing work to many -> `fanout`, on/off -> `switch`, a number they say -> `counter`. Use `behind` effects (`typewall`, `clone`) on CLOSE shots for the hook or the ending.
4. **Check:** `PY KIT/scripts/stage_plan.py "WD"`. Fix the plan until it says CHECK PASSED (never loosen the limits for a full reel).
5. **Preview:** `PY KIT/scripts/stage_build.py "WD" --preview` (about 30 to 60 seconds). Show the user `WD/stage/preview.mp4` and `WD/stage/storyboard.png` and wait for their OK or notes.
6. **Final:** `PY KIT/scripts/stage_build.py "WD" --final` -> `WD/stage/final.mp4` (1080x1920, -14 LUFS). A change later ("bigger word on line 3", "swap that card") is an edit to `stage.json` and one more `--final`, about a minute.
7. **Effects on top (optional):** an fx effect can go on a CLOSE shot of the final (see B, use the shot's time window in `final.mp4`).

Options in `stage.json`: `"captions": "pill" | "box" | "karaoke" | "word"`, `"sounds": "none"`, `"strict": false` (pacing rules only warn: for one-card demos), `"em": [word numbers]` (red caption words), `"last_word": N`, `"face": [x, y]`.
Colours: a `WD/brand.json` with `{"ink": "#0E0E0E", "accent": "#FF3B2F", "white": "#FFFFFF", "muted": "#9A9AA5"}` changes the cards' colours.

## B. One effect on a clip (the fx commands)
1. Timing: if the user names a word or a moment, run `PY KIT/fx/scripts/words.py "<video>"` and use those times. Short windows look best: 1.5 to 4 seconds.
2. Write `<video name>_effects.json` next to the video: `{"effects": [{"fx": "orbit", "start": 3.2, "end": 6.0}]}` (options as extra keys).
3. Check frames first: `PY KIT/fx/scripts/fx.py --plan <plan.json> "<video>" <folder>/check.png --still 4.5`. Look at the PNG. Text must never cover the face; move it or shorten it.
4. Render: `PY KIT/fx/scripts/fx.py --plan <plan.json> "<video>" "<video name>_effects.mp4"`. Their audio stays.
Text in effects comes from the speaker's words. Never use another creator's name or handle, and never a made-up number (`total`, `to` and view counts only when the user gives their real ones).

## C. One card or layout (the card commands: /pills, /big-word, /match ...)
Run A steps 1 and 2, then write a short `stage.json`: CLOSE at the start, the asked card on the line the user named (or the line that fits best) in a STAGE shot, CLOSE to the end, with `"strict": false`. Then A step 5 and 6. If the user already has a `stage.json`, add the card there instead.

## D. Extras
- Trial reels (3 test versions of a finished reel: faster, cold open on the best line, closer framing): `PY KIT/scripts/trial_reels.py "WD/stage/final.mp4" "WD/trials" [--hook from to]`.
- Carousel from the video (1080x1350 slides from the speaker's lines, with a still of them): `PY KIT/scripts/video_carousel.py "WD"`. Check `carousel/carousel_sheet.jpg`.
- Stabilize or slow motion on a clip: `PY KIT/scripts/quick_fx.py stabilize <in> <out>` or `slowmo <in> <out> --from 3.2 --to 4.4 [--speed 0.5]`.

## Rules
- The user approves the preview before the final. They draft, the user decides.
- Never cover the face. Never fake a screen, a number, a quote or a logo.
- Sounds are real recorded effects (Mixkit free licence), at most 5 per reel, never over the voice.
- Tell the user where the file is in one line, and remind them to watch it before posting.
