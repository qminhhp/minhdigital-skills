---
name: video-styles
description: Make short videos in one of 16 named visual styles (stick-world, xray-cutaway, whiteboard-marker, blueprint-explainer, newsprint-editorial, claymation, pixel art, isometric infographic and more, or your own) with CODE on your own computer, no credits, no watermark. Every style ships a WORKING sample scene (canh.js) that was rendered and checked; the AI copies it and edits it for the new topic instead of writing a whole app from scratch, so it costs little AI quota and the result really looks like the style. One deterministic machine adds voice, word-timed subtitles, synthesised music at -14 LUFS and exports a vertical 1080x1920 or landscape 1920x1080 MP4, then checks it by numbers. Use when the user says "make a video in the stick-world / x-ray / whiteboard / clay / pixel style", "explainer video with code", "make a style video without credits", "create my own video style".
---

# Video styles made with code

You (the AI) run the whole workflow: ask for the topic and the style, write the lines, make the voice, **copy the style's sample scene and edit it for the topic**, render a few preview frames and look at them yourself, render, check by numbers and by eye, fix, deliver the MP4. The machine (scripts) does the heavy and repetitive parts: drawing every frame in a hidden Chrome at times set by code (same input, same frames), word timing, subtitles, music, mixing, export, checks. **No credits, no watermark, nothing leaves the computer.**

Why this is cheaper and closer to the look than "a style written as text": each style folder has a scene file that already renders correctly (`styles/<name>/canh.js`, 300-450 lines, with a filled-in example script and a preview sheet). You change shots, props, colours and words; the shared helpers stay. Do not write a new app, a bundler setup or a framework.

Besides the 16 styles the folder keeps an older **block-character mode** (one 3D character engine with 5 material looks: low_poly, toon, dat_set, giay_cat, tay_ve; `render.py` without `--scene-code`). It is a bonus and is NOT counted among the 16: the five looks share one robot and one room, so they look alike.

Conventions: `<S>` = the folder holding this SKILL.md (project install: `.agents/skills/video-styles`). `<PRJ>` = the project folder (parent of `.agents`; holds `kich-ban.json`, `canh.js`, `giong/`, `ra/`). `<PY>` = the project's private Python: Mac `<PRJ>/.video-3d/venv/bin/python`, Windows `<PRJ>\.video-3d\venv\Scripts\python.exe`. (The runtime folder is shared with the `video-3d-code` skill on purpose: same Python, libraries, ffmpeg and browser, so installing both in one project downloads nothing twice.) Run every command from `<PRJ>`. If the scripts do not find `.video-3d`, set `VIDEO_3D_HOME` to it.

## Hard rules
1. **One render command at a time** (one Chrome, one ffmpeg). Never run two `render.py` together.
2. **Work only inside `<PRJ>`.** Do not write to `~/.gemini`, `~/.claude`, `~/.codex`; install nothing system-wide; no `curl | sh`; never ask for API keys. If something is missing run `check.py` and read its advice to the user word for word.
3. **Never open a visible Chrome window.** The tool renders in a hidden Chrome and closes it.
4. **Hard time limits**: render has `--frame-limit` (default 1800 s). Your own waits must have a limit too.
5. **Deterministic scene code**: the picture must be a function of `t` only. In `canh.js` never use `Math.random`, `Date`, `performance.now`, `requestAnimationFrame`, timers or `THREE.Clock`; use `api.rand(seed)` / `api.rng(seed)`. Build meshes once in `khoiTao`, only move them in `ve`. The tool refuses a scene file that breaks this and names the line.
6. **Only showcase styles marked PASS** (table below; `render.py --list` prints the real status).
7. **Write only what is certain**: no invented figures, no health promises; the user reads the lines before the voice is made.
8. **Voice licences are real**: for a channel that earns money do NOT use OmniVoice; never clone a voice without consent.
9. **Look at the images with your image-reading tool before delivering**; never deliver an unseen video.
10. Bright, clean topics only (science, objects, nature, everyday tips). No violence, crime, death, horror, religion, holidays, sad themes. Do not copy other channels' characters, logos, names or music.

## Steps

### 0. Check the computer and note the quota (once)
```
<PY> "<S>/scripts/check.py"
<PY> "<S>/scripts/render.py" --list
```
**If `check.py` prints `OmniVoice found (via …)`, the AI voice is already installed: never offer to install OmniVoice** (it is several GB). Only when it prints `MISS` for OmniVoice may you offer it, and only after asking the user.

Note the AI quota **before** you start (and again at the end): running Antigravity on the command line, run `agy usage` yourself (it prints the weekly and the 5-hour % left); running inside the app, ask the user to open **View Usage** and tell you both numbers. `--list` prints the styles with their status (look for FREE-MODE STYLES).

### 1. Ask (these five things)
- Topic and the **one question** the video answers; length (default 30-45 s, 5-7 scenes).
- **Style**: show the table below (PASS styles only) and let the user pick one. Open `<S>/styles/<name>/STYLE.md` and `<S>/styles/<name>/mau/sheet.png` (look at the sheet) before you go on.
- Vertical (default) or landscape. Voice language (`"language": "en"` or `"vi"`).
- **Does the channel earn money?** It decides how the voice is made.

### 2. Write the lines (`say` of each scene)
8-16 words per sentence, spoken language, one idea per scene; **sentence 1 is the hook** (a question or a surprise, said in under 2 s). Follow the "Story formula" of the style. Numbers as words in `say`; `subtitle` may use digits, `*keyword*` highlights, `|` forces a phrase break.

### 3. STOP: the user reads the lines
Say "the AI can get facts wrong, please read every sentence". Continue only after they agree.

### 4. Make the voice
```
<PY> "<S>/scripts/voice.py" kich-ban.json --mode own --out giong          # the user records (safest)
<PY> "<S>/scripts/voice.py" kich-ban.json --mode omnivoice --design "female, young adult" --out giong   # non-commercial only
<PY> "<S>/scripts/voice.py" kich-ban.json --mode none                     # no voice: subtitles + music
```
Scene length follows the voice (or the word count when there is no voice).

### 5. Copy the sample scene and EDIT it (do not write from scratch)
```
cp "<S>/styles/<name>/canh.js" canh.js
cp "<S>/styles/<name>/kich-ban.json" kich-ban.json       # then replace the lines with yours
```
- Follow "How to adapt canh.js" in the style's STYLE.md. Keep the SHARED HELPERS block as it is; change the OBJECT/WORLD part and the `SHOTS`.
- Each scene in `kich-ban.json` names its `"shot"`; any extra field you add to a scene (for example `"labels": [...]`) reaches the code as `api.sc.<field>`. Put every word shown in the picture in `labels`, so a translation only edits JSON.
- Keep `"scene_code": "canh.js"` at the top of `kich-ban.json` (or pass `--scene-code canh.js`).

### 6. Preview a few frames (cheap) and look at them
```
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --tmp tam --try 1,"2@1","2@4","3@2","4@2","5@3","6@2" --no-music --no-sfx
```
(`"2@4"` = scene 2, second 4.) Read `tam/preview-sheet.png` against the style's QA checklist. A JavaScript error in `canh.js` stops the tool with the message and the **line and column**: fix that line and run again.

### 7. Render
```
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --out ra/<name>.mp4 --tmp tam               # vertical
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --out ra/<name>-wide.mp4 --tmp tam --landscape   # 16:9
```
If it stops on its time limit, run the **same command** again (finished frames are kept).

### 8. Check by numbers and by eye
```
<PY> "<S>/scripts/qa.py" ra/<name>.mp4 --kb tam/kb.json
<PY> "<S>/scripts/sheet.py" ra/<name>.mp4 --out ra/sheet-a.png --every 0.5 --from 0 --to 18 --cols 8 --width 200
<PY> "<S>/scripts/sheet.py" ra/<name>.mp4 --out ra/sheet-b.png --every 0.5 --from 18 --to 45 --cols 8 --width 200
```
Look at **every 0.5 s around each cut and each contact** (gears meshing, hands near props): one frame per second misses objects passing through each other. Score 0-10: "can you name the style from a 160 px thumbnail?", nothing cut by the frame edge, no text over text, nothing passing through anything. **Below 7: fix and render again (at most 3 rounds)**; write down what you changed. `qa.py` checks judder, freezes, flashes, loudness (-14 LUFS), subtitle safe area and blown-out white (`giat` = judder: 10 means no jump away from a cut, no freeze and almost no identical frames; 7 means up to 3 jumps or many identical frames, e.g. a drawing that pauses while the pen is idle, or deliberately stepped motion such as clay stop-motion and pixel sprites: judge those by eye, 7 is expected there; 4 means a long freeze or more than 3 jumps); if `canh.js` exports `hop(t, api)` it also flags the main subject cut by the edge or covered by a subtitle.

### 9. Deliver
Report the MP4 path, length, render time (from `do-luong.md`), loudness, your score and its reasons; the licence table `ra/<name>.giay-phep.txt`; nothing was published. **Read the quota again** (`agy usage`, or ask the user for View Usage) and write both numbers in the last two columns of the row of `do-luong.md` (`weekly% / 5-hour%`; fixed table, see that file). Delete `tam/` when done.

## Styles (16; score = the AI's own rating "can you tell the style from a 160 px thumbnail", n = 1 sample video, no second rater; PASS = score 7 or more)
| Style | Looks like | Status | Score | Sample topic |
|---|---|---|---|---|
| `stick-world` | Flat ink stick people in a bright 3D cartoon world with ink outlines, pop-word yellow subtitles | PASS | 8.5 | Why is the sky blue? |
| `xray-cutaway` | A machine in a bright studio turns to x-ray glass; brass gears mesh, cyan energy, callouts, slow-mo 4x/16x | PASS | 8.0 | What is inside a wind-up toy car? |
| `whiteboard-marker` | Cream paper, marker lines drawing themselves, 4 colours, hand lettering, a moving pen | PASS | 8.2 (VI 8.0) | A tree is built from thin air |
| `blueprint-explainer` | Navy engineering sheet with a fine grid, lines that draw themselves, orange dimension arrows, a big counter that changes with the spoken word | PASS | 7.5 | How many people to hold hands around the Earth? |
| `newsprint-editorial` | Cream newsprint, bold serif headlines, a yellow highlighter bar that follows the words, cut-paper shapes, charts that draw themselves | PASS | 8.0 | Why do we need a leap year? |
| `blocky-world` | A bright daytime world built from cubes: boxy characters, voxel trees and houses, a game-style flying camera | PASS | 7.5 | Why do we build houses with triangle roofs? |
| `glossy-satisfying` | Shiny glossy objects in a pastel studio with a mirror floor: macro close-ups, parts sliding into place, clean cross-sections | PASS | 7.0 | Inside a pencil sharpener |
| `paper-parallax` | A 2.5D picture book: layered watercolour-and-ink paintings, paper cut-out characters, a slow parallax camera | PASS | 7.8 | How does one tiny seed become a whole forest? |
| `shadow-theater` | Shadow-puppet show on a bright warm paper screen: black jointed silhouettes with lace holes, translucent coloured water | PASS | 8.0 | The thirsty crow and the pitcher |
| `rubber-hose` | 1930s rubber-hose cartoon in bright pastels: noodle limbs, white mitts, thick boiling ink lines, bouncing on the beat | PASS | 8.5 | Why does bread rise? |
| `comic-listicle` | A numbered list as a roughly drawn comic: shaky outlines, flat colour, #1 #2 #3 badges, loud banners, speech bubbles | PASS | 8.5 | 3 everyday things invented by accident |
| `clay-stopmotion` | A plasticine world shot frame by frame: lumpy clay objects with fingerprints, 12 frames per second, a small hand-nudged wobble | PASS | 7.5 | Why does popcorn pop? |
| `toy-city` | A miniature toy town from high above with a tilt-shift blur: pastel daylight, rounded blocks, little cars on lanes, clean info pins | PASS | 8.0 | How does a roundabout keep traffic moving? |
| `pixel-retro` | A bright 8/16-bit game world on a tiny canvas blown up with hard pixels: 16 colours, hero sprite, scrolling meadow, game menus | PASS | 8.5 | Why do cats land on their feet? |
| `isometric-infographic` | A clean 3D diagram from an isometric camera: pastel blocks on a light floor, glowing pipes, numbered labels, parts that rise or lift apart | PASS | 8.0 | How does a water tower give your tap its pressure? |
| `flat-essay` | A tidy flat-vector lecture: light grey page, big pale colour blocks, solid red and blue tiles, flat clocks and maps, a minimal stick person | PASS | 7.8 | Why are there 60 minutes in an hour? |

Details: `<S>/styles/<name>/STYLE.md`, score file `<S>/styles/<name>/score.json`, preview frames `<S>/styles/<name>/mau/sheet.png`. The sample MP4 files are not in the zip (keep it small); they are on the GitHub release page.

## Free mode: what the scene file gets
`canh.js` is an ES module served from `<PRJ>`:
```
export const options = { subtitleStyle: 'classic' | 'pop' | 'ink' | 'label', subtitles: true, transition: 'dip' | 'none', transitionColor: '#rrggbb' /* colour of the dip, default black; use a light one on bright styles */ };
export async function khoiTao(api) { /* once: build meshes, textures, offscreen canvases */ }
export function ve(t, api) { /* every frame: pose and draw for time t; for 3D call api.renderer.render(scene, camera) */ }
export function hop(t, api) { return [[x0, y0, x1, y1]]; }   // optional: boxes (px) of the main subject, for the checker
```
`api`: `THREE` (r170), `renderer` (WebGL canvas, bottom layer), `ctx` (2D canvas above it, cleared every frame), `W`, `H`, `ngang`/`landscape`, `t`, `canh`/`scene` (index), `tCanh`/`sceneTime` (seconds in the scene), `dur`, `u` (0-1 through the scene), `dsCanh`/`scenes` (every scene: `t0`, `t1`, `dur`, `say`, `subtitle`, `cum` phrases with times, `words` with estimated times, plus every extra field of the JSON scene), `sc` (current scene), `rand(seed)`, `rng(seed)`, `ease` (`inOut`, `in`, `out`, `outBack`, `outElastic`, `pulse`...), `clamp`, `lerp`, `wordTime(word[, scene])`, `font`, `fontHand` (Patrick Hand), `safe` (subtitle and top zones), `subBox` (the subtitle box this frame, or null). The machine draws the subtitles and the cut dip on the top layer after `ve`. Subtitles off: `"subtitles": false` in a scene or `options.subtitles = false`.

## Create your own style
Paste this to the AI (fill in the brackets):
```
Use the video-styles skill. I want a new style called my-[name]. Reference videos (3-4, mine or ones I may learn from):
[url 1] [url 2] [url 3]
1. Inside this project only, use yt-dlp from the project's .video-3d (install it there with
   <PY> -m pip install yt-dlp if missing) to download each video's subtitles and a few frames, not the whole video:
   <PY> -m yt_dlp --skip-download --write-auto-subs --sub-langs en,vi -o "ref/%(id)s" [url]
   <PY> -m yt_dlp -f "bv*[height<=720]" --download-sections "*0-20" -o "ref/%(id)s.mp4" [url]
   then extract 1 frame per second of the first 20 s with ffmpeg into ref/<id>/ (one ffmpeg at a time) and LOOK at them.
2. Write what the look has in common: palette (hex), shapes, line, material, light, camera, captions, pacing, hook.
   Learn only the general look. Do NOT copy characters, logos, channel names, music or exact scenes.
3. Create styles/my-[name]/STYLE.md with the same sections as <S>/styles/stick-world/STYLE.md
   (Look, Motion & camera, Captions, Music & sound, Story formula, 5 bright topics, How to adapt canh.js, QA checklist, Known limits).
4. Start styles/my-[name]/canh.js from the closest existing style (3D world: stick-world; object/mechanism: xray-cutaway;
   flat drawing: whiteboard-marker), keep its shared helpers, change the look. Write kich-ban.json for topic 1 (5-7 scenes).
5. Preview with --try, compare side by side with the reference frames, fix (at most 3 rounds), render the sample,
   score it honestly with the 160 px test, write score.json, and delete ref/ when done.
```
Render a style that lives in the project: `render.py kich-ban.json --scene-code styles/my-[name]/canh.js`.

## When something goes wrong
| The tool says | Do this |
|---|---|
| `Error in the scene file: canh.js ve(t=...)... at canh.js line N` | Fix line N of `canh.js`, preview again |
| `uses something that makes the video non-deterministic: line N` | Replace it with `api.rand`/`api.rng` or a function of `t` |
| `missing export function ve(t, api)` | Export `ve` from the scene file |
| `unknown shot "x"` | Use a shot name that exists in `SHOTS`, or add it |
| `The frame at second ... is still bad` | Your `ve` drew a single flat colour (an empty frame) or the GPU hiccupped: draw a background every frame; run again |
| `subtitle phrase(s) outside the safe area` | Shorten that scene's `subtitle` or add a `|` break |
| `chay_sang` (blown-out white) in the check | Make large white areas off-white (below 250) |
| `Could not open a browser` | Install Google Chrome (or Edge); the installer fetches a private Chromium when there is none |

## Measured (author's own, 17 Dec 2026; n = 1 video per style)
Antigravity, model **Gemini 4 Hydrogen Medium**, a **Pro** account (NOT the free plan), skill installed project-level, English voice by OmniVoice, topic given in one message:
| Style | Video s | Render s | s per video s | Topic to finished MP4 | Weekly % left, before / after | 5-hour % left, before / after |
|---|---|---|---|---|---|---|
| `stick-world` | 31.5 | 123.4 (+26.0 voice) | 3.92 | 5.3-6 min | 83 / 81 | 100 / 97 |
| `xray-cutaway` | 33.1 | 162.3 | 4.90 | 5.3-6 min | 81 / 80 | 97 / 95 |
| `whiteboard-marker` | 32.0 | 108.8 | 3.40 | 5.3-6 min | 80 / 80 | 95 / 94 |
- **Three videos used 3 points of the weekly quota (83 to 80 %) and 6 points of the 5-hour quota (100 to 94 %)**; each reading is rounded to 1 %, so the true figures are +-1 per reading. About 160,000-220,000 tokens per video. 2 human turns per video (topic, then approve the lines).
- 25 commands run by the AI, 0 outside the project folder, 0 permission requests; Hydrogen did not get stuck; no command had to be repeated for errors.
- Install: 11-14 s on a fast line, about 68 MB download plus the Python libraries; `.video-3d` takes about 450 MB per project on a Mac and 555 MB on Windows, plus about 8 MB for the skill (the Windows installer downloads about 135 MB).
- Render speed: 3.2-4.9 s of processing per second of video on a PC with a GTX 1660 (a machine with no discrete GPU is slower: 25 s per second on a Mac that was busy with other work).
- **The free plan was not measured**: its quota is smaller than the Pro account's. Measure with View Usage (or `agy usage`) before and after on your own account; do not assume a number.

## Real weak spots (tell the user when asked)
- Scores are the AI's own rating of one sample video per style, no second rater. Some samples still have small flaws; each `score.json` lists them.
- Measured on one Pro account with one model (Hydrogen Medium); the free plan, other models and other machines are not measured.
- Windows: the render ran on Windows 10 and Windows 11 PCs (hidden Chrome with the graphics card); the `.ps1` one-line installer was tried in a throw-away home folder on Windows 11 (see the release notes for the result).
- Gear teeth are simple trapezoids; the x-ray glass is a shader effect; stick people are flat drawings.
- Music and effects were measured by numbers, not judged by ear.
