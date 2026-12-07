---
name: story-cartoon
description: Make a vertical 9:16 (or landscape 16:9) animated storytelling video from IMAGES (made in ChatGPT) plus code-driven motion, a voice-over, word-exact subtitles and your own background music, rendered on your own computer (Mac or Windows) with no credits. The AI asks for the idea, writes the scene script, prints the image prompts for you to paste into ChatGPT, checks the four image corners for a visible watermark (report only), makes the voice, then the machine renders a 1080x1920 30 fps MP4 at -14 LUFS. Use when the user says "make a story cartoon from images", "turn my ChatGPT images into a narrated video", "kids story video with a cartoon character", "animate these pictures with a voice".
---

# Story cartoon from images

You (the AI) run the whole workflow: ask for the idea -> write the scene script -> **print the image prompts** for the user to paste into ChatGPT -> the user drops the images into `anh/` -> **watermark check** -> voice -> (cut out the character if wanted) -> music -> render -> **look at the contact sheet yourself** and score -> deliver the MP4. The heavy parts (word timing, subtitles, motion, music mixing, video assembly) are done by scripts. The video comes out at **1080x1920, 30 fps, -14 LUFS**, drawn by real Chrome + ffmpeg on the user's computer: **no credits, nothing sent out** (unless the user picks the Gemini voice). The user makes the images in ChatGPT in their own browser; this skill does NOT generate images itself.

Conventions: `<S>` = folder holding this SKILL.md. `<DA>` = the user's project folder (holds `kich-ban.json`, `anh/`, `giong/`, `nhac/`, `xuat/`; create it if missing). `<PY>` = Python with Pillow, numpy, Playwright: Mac `~/.story-cartoon/venv/bin/python`, Windows `%USERPROFILE%\.story-cartoon\venv\Scripts\python.exe`; without a venv use `python3` (Mac) or `py -3` (Windows). Run every command from `<DA>`. Each step prints its own timing. (Folder and file names like `anh/`, `giong/`, `nhac/`, `xuat/`, `kich-ban.json` are Vietnamese on purpose and shared by both language versions; JSON keys may be English, see below.)

## Hard rules
1. **One render command at a time**, each using exactly ONE ffmpeg (the scripts hold a lock; do not work around it; never pipe two ffmpeg into each other).
2. **Watermarks are REPORT ONLY.** Never remove, cover, crop or "clean" a watermark of any tool. If an image carries one, tell the user and suggest re-creating it with another tool.
3. **Do not open a visible Chrome window and do not install anything** without the user's consent. If something is missing, run `check.py` and read the install instructions to the user word for word. Do not install the skill into the app's skills folder on the user's behalf.
4. **Long commands have hard time limits** (render `--frame-limit`, default 1800 s); your own wait loops must have a limit and a counter.
5. **Licences are real**: OmniVoice voices are non-commercial; music must follow the terms of the track in the YouTube Audio Library; images follow the terms of the image tool. The machine never guesses a licence for the user: where unsure it says "read the terms yourself".
6. **Write only what is certain** (especially health or money): no invented figures. The user re-reads the script before the voice is made.
7. Look at the images yourself (image-reading tool) before delivering; never deliver a video you have not looked at.

## Steps

### 0. Check the machine (once)
```
<PY> "<S>/scripts/check.py"
```
If something is missing (Python, Pillow/numpy/Playwright, ffmpeg, Chrome or Edge) it prints a MISS line with the install command; read it to the user and wait. whisper.cpp (word-exact subtitles), OmniVoice, rembg and a Gemini key are optional. `<PY> "<S>/scripts/render.py" --list` prints the motion styles, particles and transitions.

### 1. Ask for the idea (these 6 things, nothing extra)
- The topic and **one message** the story leaves.
- Length (default 45-60 s, 6-10 scenes) and the spoken language (vi or en).
- **The main character**: species/person, colours, eyes, ears, accessories... (the part that does NOT change between scenes).
- Image style (default: cute 3D cartoon, warm light).
- **Is the channel monetised (monetisation on, sponsored, selling)?** This decides how the voice is made.
- How to get the voice: record yourself / OmniVoice / Gemini (see "Voice").

### 2. Write the script -> `<DA>/kich-ban.json`
Example: `<S>/examples/zebra-stripes.json`. One or two short sentences per scene (8-22 words), spoken style, one idea; **scene 1 is the hook**; finish with a question or a closing line. Write numbers as words in `say`. `*keyword*` in `subtitle` turns yellow; `_` glues syllables that must not be split; `|` forces a phrase break.
Besides the lines the script has:
- `character`: a concrete description of the character in English (only the parts that never change; things that change per scene, such as coat colour, go in that scene's `image_prompt`).
- `style`: one sentence of image style (English).
- `image_source`: `"chatgpt"` (or `"flow"`, `"gemini"`) so the licence table is correct.
- `frame`: `"vertical"` (default, 9:16, 1080x1920: TikTok, Shorts, Reels) or `"landscape"` (16:9, 1920x1080: regular YouTube). Ask where the video will be posted. With landscape, `prompts.py` prints 16:9 image prompts and the images must be landscape (portrait images lose most of the picture). Landscape has so far only been tried with images cropped from portrait ones (not real 16:9 art): tell the user honestly and look at the contact sheet more carefully than usual.
- Per scene: `image_prompt` (English: where, what the character does, the light), `motion` (CHANGE the style between neighbouring scenes), `particles` (`sparkle` for magic, `dust` for countryside, `bokeh`, `none`), `focus` `[x,y]` (0-1: where the camera aims, usually the face, e.g. `[0.5,0.38]`).
- `title` (big text for the first 6 s, `*emphasis*`), `pronunciation_fixes` (e.g. `{"Zo": "Zoh"}`: changes only the text GIVEN TO THE VOICE, subtitles keep the original), `music` (step 8), `transition` (`fade` crossfade | `slide` | `cut`).

### 3. STOP: the user re-reads the lines
Say plainly "the AI may invent facts, please read every line". Continue only when they agree.

### 4. Print the image prompts for the user to paste into ChatGPT
```
<PY> "<S>/scripts/prompts.py" kich-ban.json
```
It prints one prompt per scene (the character description repeated VERBATIM at the start of every prompt; from scene 2 a line asks to use the scene-1 image as the character reference) plus a character-consistency table, and writes `anh-prompt.txt`. Give it to the user: paste ONE prompt at a time into ChatGPT (one conversation for the whole set, attaching the scene-1 image from scene 2 on) and download the images into `anh/` in scene order (any names). **Say clearly**: ChatGPT images carry no watermark (measured 2026-12-06); Google Flow and Gemini images in Vietnam carry a four-point star at the bottom right that cannot be removed (except on the Ultra 20x plan). Recommend ChatGPT.

### 5. The user drops the images into `anh/` -> check
```
<PY> "<S>/scripts/prep.py" kich-ban.json
<PY> "<S>/scripts/watermark.py" anh --corners tam/corners.jpg
```
`prep.py` reports in plain words: missing images/voice, images off the frame ratio (9:16, or 16:9 with `"frame": "landscape"`; will be cropped), images smaller than the frame (will be scaled up). `watermark.py` recognises Google's four-point star and **only reports**; it does NOT recognise text/logo watermarks of other tools, so **always open `tam/corners.jpg` with the image-reading tool and look at the four corners of every image yourself**. If a watermark is there: tell the user, do NOT remove/cover/crop it, and suggest re-creating the image with ChatGPT.

### 6. Voice (one command, per the chosen way)
```
<PY> "<S>/scripts/voice.py" kich-ban.json --mode own --out giong
<PY> "<S>/scripts/voice.py" kich-ban.json --mode omnivoice --out giong --sample giong/mau/mau.wav --sample-text "text spoken in the sample"
<PY> "<S>/scripts/voice.py" kich-ban.json --mode gemini --out giong
<PY> "<S>/scripts/voice.py" kich-ban.json --mode none        # no voice
```
Produces `giong/cau-01.wav`... (48 kHz, one file per scene) and `giong/so.json`. Tell the user to **listen with their own ears**; for a bad line delete that file (or `--only 3,7`) and run again. With whisper.cpp the tool listens back and flags lines whose words differ (like the 94% match in the trial): fix with `pronunciation_fixes` or change the hard word. Voice already made elsewhere (an ElevenLabs mp3...): put `cau-NN.mp3` in `giong/` and run `--mode own --voice-source other` so the tool normalises it and records the right source.

### 7. (Optional) Cut the character out so it bobs/breathes with the voice
```
<PY> "<S>/scripts/cutout.py" anh/a3.png --mode key       # character image on a plain single-colour background
<PY> "<S>/scripts/cutout.py" anh/a3.png --mode rembg     # needs rembg
```
Writes `anh/a3.lop.png`; render picks it up. The background pans slowly, the character pans a little faster and bobs/breathes with the voice amplitude. **Be honest with the user**: the colour-key path was only tested on a synthetic drawing, rembg not tested; no eye blinks or limb movement (the source is a still image); if not needed skip it, the video still has camera motion + particles.

### 8. Music
The user downloads music from the **YouTube Audio Library** (YouTube Studio -> Audio library), drops it into `nhac/`; ask for the track name and attribution requirement and write them in `nhac/nguon.txt` (first line: track, artist, the credit line to paste in the description). The tool loops/trims it to the video length, fades in/out and **automatically ducks the music under the voice**. Pick a track: `"music": {"file": "nhac/name.mp3", "volume": 1.0, "duck": 10}`; turn off: `"music": false`. The tool makes NO AI music and has no sound effects.

### 9. Preview a few frames (cheap), THEN render
```
<PY> "<S>/scripts/render.py" kich-ban.json --tmp tam --try 1,6,12,20,30
```
Writes `tam/preview-sheet.png`. **Read it**: is the character's head cut off? does text cover the face? is the title legible? If not, fix `focus`, `motion`, `subtitle`.

### 10. Render
```
<PY> "<S>/scripts/render.py" kich-ban.json --tmp tam --out xuat/phim-1.mp4
```
It prints the time of each step and writes `xuat/phim-1.mp4`, `phim-1.so-do.json`, `phim-1.giay-phep.txt`. If it hits the time limit: run **the exact same command** again, drawn frames are kept. `--tmp` must be a LOCAL disk (not a network drive).

### 11. Look, check, score
```
<PY> "<S>/scripts/sheet.py" xuat/phim-1.mp4 --out xuat/sheet-phim-1.png                    # 1 frame / 2 s
<PY> "<S>/scripts/sheet.py" xuat/phim-1.mp4 --out xuat/sheet-hook.png --every 0.5 --to 6   # inspect the first 6 s
<PY> "<S>/scripts/qa.py" xuat/phim-1.mp4 --kb tam/kb.json                                   # measurements: jerk, flicker, loudness, safe area
```
Read both images. Score 0-10: **looks** (consistent, undistorted character), **motion** (smooth, varied between scenes), **text legible on a phone** (large, high contrast, above the TikTok/Shorts UI), **3-second hook**, plus the measured scores. **Below 8: fix** and render again; at most 3 rounds, note what each round changed.

### 12. Deliver
Report: MP4 path, length, **time of every step**, `lufs_final` (-14 +-0.5 expected), **credits spent (0)**, the licence table per component (images, voice, music: printed by the tool and saved as `.giay-phep.txt`), the music credit line for the description, and what could not be done. Remind: nothing has been posted online. Clean `tam/` when done (the tool deletes the frames itself).

## Voice: 3 choices, honest licences
| Way | Cost | Licence / conditions | When |
|---|---|---|---|
| **1. Record your own voice** (`--mode own`) | free | Your own voice, no third-party licence, no data leaves the computer | **Recommended, especially for monetised channels.** Record with a phone: one file per scene `cau-01.m4a`... or one long recording with half a second of silence between sentences |
| **2. OmniVoice** (`--mode omnivoice`) | free, on your machine or Colab | Code is Apache-2.0 but the **model weights are CC-BY-NC = NO commercial use**. Needs torch, a model download of a few GB, ~15 GB free disk | Learning, tests, non-monetised videos. Clone a voice only if it is yours or the person agreed |
| **3. Gemini TTS free tier** (`--mode gemini`) | free while the key's project has **no billing account** | ~10 requests/day/model; **Google may use the text you send to improve its products**; attaching billing means being charged. Key in `~/.story-cartoon/aistudio-key.txt` or `GEMINI_API_KEY`, **never paste the key in chat** | When recording is inconvenient and the video is not sensitive. The call path follows Google's docs, **not tested in this version** |
| No voice (`--mode none`) | free | none | Still makes a video with subtitles + music |

## JSON structure (English keys in this version; the Vietnamese keys are accepted too)
```
{ "name": "...", "language": "en", "image_source": "chatgpt", "frame": "vertical|landscape",
  "title": "Why do zebras have *stripes*?"  |  {"text": "...", "t1": 6},
  "character": "Zo, a cute baby foal with ...",  "style": "Cute 3D Pixar-style ...",
  "pronunciation_fixes": {"Zo": "Zoh"},
  "music": {"file": "nhac/name.mp3", "volume": 1.0, "duck": 10} | false,     "transition": "fade|slide|cut",
  "scenes": [ { "say": "spoken line", "subtitle": "optional: *emphasis*, glued_words, | break",
              "image_prompt": "scene description in English", "image": "anh/name.png (optional, default by order)",
              "motion": "push_in", "particles": "sparkle", "focus": [0.5, 0.4],
              "layer": "anh/name.lop.png (optional)", "chan": [0.5, 1.0], "duration": 6 (only without voice) } ] }
```
- **Motion** (`render.py --list`): `push_in`, `pull_out`, `pan_left`, `pan_right`, `pan_up`, `pan_down`, `hold_shake` (light handheld shake), `breathe` (slow zoom in/out), `diagonal` (diagonal push-in). If unset the tool rotates through them.
- **Particles**: `sparkle`, `dust`, `bokeh`, `none`. **Transitions**: `fade` (crossfade; the old scene keeps moving), `slide`, `cut`.
- Subtitles: Be Vietnam Pro 66 px, dark outline on a soft box, at most 3 lines, at y 1310-1600 (above the TikTok/Shorts UI), 3-4 word phrases timed by word (whisper), keywords in yellow. The tool checks that every phrase fits the safe area.

## Errors
| Tool says | Do |
|---|---|
| `N scenes but the anh/ folder holds only M images` | Drop more images into `anh/` (in scene order) or remove scenes |
| `giong/ has N/M files` | Run `voice.py` again to complete, or delete them all to render without voice |
| `aspect ratio is far from vertical 9:16` | Re-create the image in 9:16 (square/landscape images lose most of the picture) |
| `Cannot open a browser` | Install Google Chrome (or Edge on Windows) or `python -m playwright install chromium` |
| `TIME LIMIT in the frame loop` | Run the exact same command again to continue |
| `The frame at second ... is still bad` | Chrome or the GPU misbehaved on the first browser start; NO video is written. Run the same command again (finished frames are kept); if it still fails, close programs that use the GPU and run it again |
| `Another ffmpeg has been running` | Wait for the other command; never run two renders at once |
| `match 0.xx <- LISTEN` | The line was misread: recreate that line (`--only N`), the user listens with their ears |
| `subtitle timing estimated` | No whisper.cpp or a poor match: install whisper.cpp (see `check.py`) |
