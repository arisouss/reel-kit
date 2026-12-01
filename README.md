# reel-kit

Free video editing inside Claude Code. Drop in a raw phone video, type `/edit-reel`, and get a finished reel: tight cut, captions, cards that act out your words, effects around you, sound design. Or add one effect at a time: `/orbit`, `/clone`, `/neon`, `/carousel` and 30 more.

Made by [@itsarisouss](https://instagram.com/itsarisouss). Free, no account, it runs on your computer.

## Install (Mac)

Open Claude Code and paste:

> Install reel-kit: clone https://github.com/arisouss/reel-kit into ~/.claude/skills/reel-kit and run its install.sh

Claude does the rest (about 5 to 8 minutes the first time, about 2 GB). Then restart Claude Code.

## Use it

Drag your video into Claude Code and type a command:

| Type | What happens |
|---|---|
| `/reel-script` | Claude writes what to say, line by line, with the effect for each line. Film it, then: |
| `/edit-reel` | The whole edit. Claude picks the cuts, cards, effects and sounds, shows you a preview, then renders |
| `/orbit` `/carousel-spin` `/spotlight` `/glitter` `/neon` `/cover` `/headline-wall` `/reel-wall` `/before-after` `/zoom` `/strike` `/word-behind` | One effect around you |
| `/type-wall` `/clone` | Your words or copies of you behind you |
| `/prompt-box` `/checklist` `/pills` `/big-word` `/match` `/steps` `/fan-out` `/tick` `/switch` `/pick` `/phones` `/counter` `/green-screen` | A card above you that acts out what you say |
| `/captions` `/trial-reels` `/carousel` `/stabilize` `/slowmo` | Caption styles, test versions, a carousel from your reel, clip fixes |

Say when: "/orbit when I say 'team'", "/big-word on 'free'", "/neon saying FREE EDITS".

## Good to know

- Mac only for now. It installs ffmpeg, Node and Python through Homebrew if they are missing.
- On-screen words come from what you say. It never makes up numbers or quotes.
- You approve a preview before the final render.
- Built on Vibha Ramprakash's free effects (MIT) and other open parts: see THIRD-PARTY.md.
- Remove the commands: `bash ~/.claude/skills/reel-kit/install.sh --remove`.
