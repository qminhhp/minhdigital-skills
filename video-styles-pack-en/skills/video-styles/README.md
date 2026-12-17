# video-styles (skill folder)

Read `SKILL.md` first: it is the workflow the AI follows. This file is for people.

## What is inside
- `styles/<name>/`: one folder per style: `STYLE.md` (style card), `canh.js` (working sample scene), `kich-ban.json`
  (sample script), `score.json` (the AI's own rating, n=1; PASS = 7 or more), `mau/sheet.png` (frames of the rendered sample; the sample MP4 files are on the release page, not in the zip).
- `scripts/`: the machine. `render.py` (free mode with `--scene-code canh.js`, the older 3D character mode without it),
  `voice.py`, `align.py`, `audio.py` (synthesised music), `qa.py`, `sheet.py`, `cham.py`, `licence.py`, `check.py`.
- `khung/`: the frame engines. `tu-do.html` + `may-tu-do.js` = free mode (loads your `canh.js`, gives it Three.js r170,
  a 2D canvas and deterministic helpers, then draws the subtitles); `index.html` + `may-3d.js` = character mode.
- `khung/font/`: Be Vietnam Pro and Patrick Hand (both SIL OFL 1.1, Vietnamese accents included).

## Free mode in one minute
```
cp .agents/skills/video-styles/styles/whiteboard-marker/canh.js canh.js
cp .agents/skills/video-styles/styles/whiteboard-marker/kich-ban.json kich-ban.json
.video-3d/venv/bin/python .agents/skills/video-styles/scripts/voice.py kich-ban.json --mode none
.video-3d/venv/bin/python .agents/skills/video-styles/scripts/render.py kich-ban.json --try 1,5,12
.video-3d/venv/bin/python .agents/skills/video-styles/scripts/render.py kich-ban.json --out ra/test.mp4
```
The same input always gives the same frames: the scene file may not use clocks or `Math.random` (the tool checks).

## Licences
Code and docs: see LICENSE.txt of the pack. Third parties: `LICENSE-THIRD-PARTY.txt`. No images, voices or music are
bundled; the music is synthesised by `audio.py`. Voice: your own recording is the safest; OmniVoice is non-commercial only.

## Changes
- 1.0.0 (17 Dec 2026): first release. Free mode (`--scene-code`, `"scene_code"`), 16 styles with working sample scenes (see the table in `SKILL.md`), subtitle looks `classic`, `pop`, `ink`, `label`, scene errors reported with their line and column, static determinism check, Patrick Hand font, `render.py --list` shows the free-mode styles from their `score.json`, `check.py` finds OmniVoice through `OMNIVOICE_PYTHON`, a fixed `do-luong.md` table, a cut colour for bright styles (`options.transitionColor`). The older block-character mode (5 material looks) is kept as a bonus and is not counted among the 16 styles.
