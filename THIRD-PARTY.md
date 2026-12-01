# What reel-kit is built on

| Part | Where | Licence |
|---|---|---|
| The effects engine (orbit, spotlight, neon, cover, headline wall, before/after and more) | `fx/` | MIT, (c) 2026 Vibha Ramprakash, from her free claude-video-effects. Thank you, Vibha. Changed here: no default handle or made-up totals, a `lift` option for the LED sign, one line at the top so it runs in UTF-8 mode on Windows |
| Fonts in `fx/fonts/` | `fx/fonts/` | SIL Open Font License or Apache 2.0, see the files there |
| Roboto | `assets/fonts/` | Apache 2.0 |
| Face detector (YuNet) | `fx/models/` | MIT, OpenCV Zoo |
| Selfie segmenter models (MediaPipe) | `fx/models/`, downloaded by setup | Apache 2.0, Google |
| Speech to text (faster-whisper, Whisper small) | downloaded on first use | MIT |
| Remotion (the renderer) | installed by setup | Free for individuals and teams of up to 3 people; bigger companies need a Remotion company licence. See remotion.dev/license |
| Sound effects | downloaded by setup from Mixkit, never stored in this repo | Mixkit Sound Effects Free License (free to use in your videos; the files may not be shared on their own) |
