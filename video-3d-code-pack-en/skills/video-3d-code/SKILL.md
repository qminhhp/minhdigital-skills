---
name: video-3d-code
description: Make 3D videos with CODE (Three.js) on your own computer, no credits, no watermark: characters built from primitive shapes (robot, block person, round animal) with joints and 16 actions, 5 styles chosen with ONE word (low-poly, toon, clay, paper cut, hand-drawn), a sunset living room plus 8 other settings, vertical 1080x1920 or landscape 1920x1080. The AI asks for the idea, writes the lines, makes the voice, writes one JSON script, and the machine renders an MP4 with voice, word-exact subtitles, synthesised music at -14 LUFS. Use when the user says "make a 3D video with code", "3D robot video", "build a 3D scene without credits", "change the 3D video style with one word".
---

# Make 3D videos with code

You (the AI) run the whole workflow: ask for the idea, write the lines, make the voice, write the JSON script, **render a few preview frames and look at them yourself**, render, **look at the contact sheet and score it**, fix, deliver the MP4. The heavy parts (3D drawing, subtitle splitting, music mixing, video assembly) are done by scripts; you only write the lines and one JSON file. The video is **1080x1920 (vertical, default) or 1920x1080 (landscape), 30 fps, -14 LUFS**, drawn by Three.js (MIT) in a real Chrome on the user's computer, frame by frame at times set by code (same input gives the same frames): **no credits, no watermark, nothing leaves the computer**.

Conventions: `<S>` = the folder holding this SKILL.md (project-level install: `.agents/skills/video-3d-code`). `<PRJ>` = the project folder (parent of `.agents`; holds `kich-ban.json`, `giong/`, `ra/`). `<PY>` = the project's private Python: Mac `<PRJ>/.video-3d/venv/bin/python`, Windows `<PRJ>\.video-3d\venv\Scripts\python.exe`; otherwise `python3` / `py -3`. Run every command from `<PRJ>`. The scripts find the project's `.video-3d` by themselves; if they do not, set the `VIDEO_3D_HOME` variable to that folder. Each step prints its own timing, and after every render the tool appends one row to `do-luong.md` in `<PRJ>`.

## Hard rules
1. **One render command at a time** (one Chrome, one ffmpeg). Never run two `render.py` together.
2. **Work only inside `<PRJ>`.** Do not write to `~/.gemini`, `~/.claude`, `~/.codex`, do not install anything system-wide, no `curl | sh`, do not ask for API keys. If something is missing run `check.py` and read its install advice to the user word for word.
3. **Never open a visible Chrome window.** The tool renders in a hidden Chrome and closes it.
4. **Long commands have a hard limit**: render has `--frame-limit` (default 1800 s); your own wait loops must also have a limit and a count.
5. **Only showcase styles scored 6/10 or higher** (the "Styles" table below; `render.py --list` prints the real status). A style below 6 is marked "NOT GOOD ENOUGH, do not showcase": do not suggest it.
6. **Write only what is certain**: no invented figures, no health promises; the user reads the lines before the voice is made.
7. **Voice licences are real**: for a channel that earns money do NOT use OmniVoice. Do NOT clone anybody's voice without their consent.
8. **Look at the images with your image-reading tool before delivering**; never deliver an unseen video.

## Steps

### 0. Check the computer (once)
```
<PY> "<S>/scripts/check.py"
<PY> "<S>/scripts/render.py" --list
```
**Measure the AI quota**: ask the user to open View Usage (Antigravity) and note the % before starting and again when done (the skill cannot read this number). `check.py` prints MISSING lines with install advice; read them to the user. `--list` prints styles (with scores), characters, settings and anchors, lighting, actions, faces, facing, camera kinds, music, sound effects: **it always matches the code, use it instead of memory**.

### 1. Ask for the idea (these five things)
- Topic and **one question/belief** the video answers. Length (default 30-60 s, 4-8 scenes), language of the voice (`"language": "en"` or `"vi"`), vertical or landscape.
- **Does the channel earn money?** It decides how the voice is made.
- Characters: type (robot, block_person, round_animal), name, colours (`color`, `color_secondary`).
- Style: show the score table from "Styles", pick ONE word (default `toon`).
- Setting: the sunset living room or one of the 8 others.

### 2. Write the lines, the `say` field of each scene
8-16 words per sentence, spoken language, one idea; the first line is the hook. Write numbers as words in `say`; in `subtitle` digits are fine and the tool aligns them. `*keyword*` in `subtitle` is highlighted, `_` joins syllables that must not split, `|` forces a phrase break.

### 3. STOP: the user reads the lines
Say "the AI can invent facts, please read every sentence". Continue only after they agree.

### 4. Make the voice (one command, the way chosen)
```
<PY> "<S>/scripts/voice.py" kich-ban.json --mode own --out giong                                   # record yourself
<PY> "<S>/scripts/voice.py" kich-ban.json --mode omnivoice --design "female, young adult, american accent" --out giong   # non-commercial only
<PY> "<S>/scripts/voice.py" kich-ban.json --mode none                                              # no voice
```
Gives `giong/cau-01.wav`... (one file per scene) and `giong/so.json`. Tell the user to **listen with their own ears**; re-make any line they do not like by deleting its file and running again. With whisper.cpp the tool re-listens and flags lines whose text drifts. (The `gemini` mode exists in the code but was NOT tested and is not part of this guide.) OmniVoice needs its own venv: set `OMNIVOICE_PYTHON` to its Python.

### 5. Write the JSON script (samples in `<S>/examples/`: `canh-chuan.json` 12 s, `robot-hoang-hon.json` 8 scenes, `demo-nhan-vat.json` 16 actions landscape; the English ones are the same files with English keys)
Rules for good scenes:
- One sentence and one view per scene; change setting or camera per sentence.
- **The face must point at the camera in the first 3 seconds** (`"head_to_camera": true`; walk in 3/4 view with `facing` 40 to 55 instead of full profile or back to camera). The tool checks this number (step 8).
- **Close-up framing**: add `"frame_character": {"from": 4.6, "to": 6.6, "ratio": 0.5}` to `camera` so that from second 4.6 to 6.6 (a push-in shorter than 2 s makes `qa.py` report jerk peaks) the camera moves in until the first character is 50% of the frame height, then holds to the end of the scene. Vertical frame: use 0.4 to 0.5; from 0.55 up the head or a raised arm starts touching the frame edge and `qa.py` reports "character cut at the edge" (measured on the standard scene: 0.68 cut 19% off the top of the head and the waving hand; 0.5 fits). Landscape tolerates 0.6 to 0.7 (`screen_y` optional, default 0.46 from the top).
- Change actions on the beat of the line: `t` counts from the scene start; an action runs until the next one (or the scene end).
- Camera: `"kind": "follow"` (default) or `push_in`, `pull_out`, `orbit`, `pan`, `close_up`, `fixed`. To match a Blender camera exactly: `"kind": "keyframes"` with `"tracks": "<tracks file>.json"` (and `"spec": "<scene-spec file>.json"` for a scene built from a spec).
- Style goes in one place for the whole video (`"style": "toon"` at the top) or per scene. Change it with ONE word, or force every scene with the `--style` flag.

### 6. Render a few preview frames (cheap, seconds), THEN render
```
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --tmp tam --try 1,6,"2@3.5" --no-music --no-sfx
```
(`"2@3.5"` = scene 2, second 3.5 of that scene.) Gives `tam/preview-sheet.png`: **read it** and check: character readable at thumbnail size, face to camera, text not over the face, no blown-out white, held objects in the right hand. Wrong? Fix the JSON, preview again. To try another style add `--style clay`.

### 7. Render
```
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --out ra/<name>.mp4 --tmp tam            # vertical
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --out ra/<name>-wide.mp4 --tmp tam --landscape   # landscape 16:9
```
The tool prints each step's time. Measured: 12 s of video takes about 32 s of processing on an M1 Pro (see `do-luong.md`). If it runs out of time midway, run the **same command again**, finished frames are kept. Music: `"music": {"kind": "calm"}` (cheerful, calm, mysterious, tense, playful), off with `"music": false`; effects are automatic, off with `"sfx": false`.

### 8. Check by numbers and by eye
After rendering the tool checks and prints an error list by second: blown-out white, blank frames, face not toward the camera in the first 3 seconds, text outside the safe zone (TikTok/Shorts), and (from version 1.1) a character touching or cut off by the frame edge (`nhan_vat_cat_mep`: the tight box around the whole figure, taken from its vertices, leaves the frame by more than 3% of its width/height, up to 15% at the bottom because close-ups often cut the legs; a figure whose centre is outside the frame, that is walking in or out, is not counted) and a subtitle covering the character (`phu_de_de_nhan_vat`: the subtitle covers more than 10% of head + body + arms, leaving out the bottom 35% which is the legs, or more than 5% of the tight head box). `qa.py` reports both too; a close-up that cuts the edge on purpose can be skipped, otherwise move the camera back, change where it stands or shorten the phrase and render again. Then check the MP4 itself by numbers (judder, flicker, loudness, text safe zone) and look yourself:
```
<PY> "<S>/scripts/qa.py" ra/<name>.mp4 --kb tam/kb.json                 # writes ra/<name>.soat.json + prints errors by second
<PY> "<S>/scripts/cham.py" ra/<name>.mp4 --style toon              # 12-frame sheet + measurements + scoring table
<PY> "<S>/scripts/sheet.py" ra/<name>.mp4 --out ra/sheet-hook.png --every 0.5 --to 6    # inspect the first 6 seconds
```
Open the sheet and score 0-10 on six criteria (character readable, material matches the style, light and shadow, camera, text, judder/flicker). **Below 6: fix, at most 2 rounds**, note what you changed each round; still below 6, say plainly "not good enough" and do not deliver it as a good one. Record a score: `cham.py --ghi <style> <score> "<reason>"`. A `lufs_final` near -14 and peak under -1 dBFS is a pass.

### 9. Deliver
Report the MP4 path, length, total render time (from `do-luong.md`), `lufs_final`, and **remind**: no credits, no watermark; the voice licence used (OmniVoice: not yet allowed on a monetised channel); the licence table is `ra/<name>.giay-phep.txt`; nothing was published. Remind the user to note View Usage again. Clean `tam/` when done.

## Styles (change with one word; scores are the AI's own rating by the test "can you tell the style at once from a 160 px thumbnail", n=1 standard scene, no second rater)
| Word | Looks like | Score | Known weakness |
|---|---|---|---|
| `low_poly` | Sharp bevelled flat faces, saturated colour, no outline | 7.5 | faint shadows, no depth of field |
| `toon` | Flat 3-band fill, thick BLACK outline, saturated colour | 8.0 | floor light bands become big patches |
| `clay` (`dat_set`) | Plumper shapes, chalky colour, soft wobbling edges at 12 fps, fine grain | 6.5 | looks more like felt than glossy clay |
| `paper_cut` (`giay_cat`) | Flat sheets, cut line around each, offset shadows between layers, gold brass fasteners at the joints, paper grain | 7.0 | the background is still a few big sheets |
| `hand_drawn` (`tay_ve`) | Cream paper, thick wobbling broken outline, colour wash, sparse hatching | 6.0 | dull grey-brown tone, hatching hard to see at thumbnail size (just above the threshold) |
Full table and reasons: `<S>/data/diem-phong-cach.json`.

## Characters, actions, faces
- **Types**: `robot` (white, grey, orange, screen face), `block_person`, `round_animal`. Change colours with `color`, `color_secondary` inside `characters`.
- **16 actions**: stand, walk, run, turn, face_camera, look_around, wave, point, nod, shake_head, jump, sit, fall, laugh, cheer, bow. Parameters: `target` [x,z] for walk/run, `facing` (camera, right, left, away or degrees), `duration`, `face`, `point_to`, `count`, `angle`, `height`.
- **10 faces** (3D parts toggled, not pasted images): happy, laughing, blank, shocked, scared, sad, angry, eyes_closed, tired, smirk. Blinks are deterministic.
- Per character: `id`, `position` ([x,y,z] metres, Y up, the camera looks toward -Z; or an anchor name), `facing` (0 = toward the camera, +90 = toward the right of the screen), `head_to_camera`, `actions[]`.

## Settings and lighting
- **living_room** (sunset: sofa, rug, floor lamp, bookshelf, window, toy blocks), bedroom, office, kitchen, street, classroom, park, supermarket, night_camp. Anchors per setting: `render.py --list` (a few anchor names have no English form and stay as printed, e.g. `truoc_giuong` = in front of the bed; use them exactly as printed).
- **Lighting**: day, sunset, night, dim_warm, sunrise, night_blue, sunny, moonlit, store.
- **Rebuild an exact scene from a spec** (`scene-spec.json` of the Blender version, metres, Y up): set `"spec": "<path>/scene-spec.json"` in the scene; the tool rebuilds sofa, rug, lamp, shelf, window and lights from the spec (skipping the robot branch, since the robot is drawn by the tool). `<S>/examples/spec-blender/` is a COPY of the spec and camera tracks taken when this skill was built; copy newer files over it.

## JSON structure (English keys; the Vietnamese equivalents are accepted too; unknown keys are ignored; wrong values get an error that lists the valid ones)
```
{ "name": "...", "language": "en", "frame": "vertical|landscape", "style": "toon",
  "music": {"kind": "calm"} | false, "sfx": true|false, "transition": 0.16,
  "characters": { "bi": {"type": "robot"}, "mun": {"type": "round_animal", "color": "#c98a52", "color_secondary": "#f1d5ae"} },
  "scenes": [ {
     "say": "the spoken line", "subtitle": "optional: *emphasis*, joined_words, | break",
     "setting": "living_room", "lighting": "sunset", "style": "optional per scene",
     "min_duration": 12,  "big_text": {"kind": "hook", "text": "TITLE", "t0": 0, "t1": 3},
     "camera": {"kind": "follow|push_in|pull_out|orbit|pan|close_up|fixed|keyframes", "fov": 56},
     "spec": "scene-spec.json (optional)", "tracks": "tracks.json (optional, for keyframes)",
     "people": [ { "id": "bi", "position": [x,y,z], "facing": 55, "head_to_camera": true,
         "actions": [ {"t": 0, "kind": "stand"}, {"t": 0.2, "kind": "walk", "target": [0.2, 0]}, {"t": 5, "kind": "wave", "face": "happy"} ] } ] } ] }
```
Scene length comes from the voice (or `duration`, or `min_duration` as a floor).

## When something goes wrong
| The tool says | Do this |
|---|---|
| `action 'x' does not exist` / `setting ... does not exist` | Use the exact names from `render.py --list`; the tool suggests close names |
| `Could not open a browser` | Install Google Chrome (or Edge); the one-line installer already fetched a private Chromium if the computer had none |
| `camera "spec" needs a list of keys` | Use `"kind": "keyframes"` with `tracks`, or `"follow"` |
| `TIME LIMIT in the frame loop` | Run the same command again |
| `The frame at second ... is still bad` | Chrome or the GPU misbehaved on the first browser start; NO video is written. Run the same command again (finished frames are kept); if it still fails, close programs that use the GPU and run it again |
| `Chrome keeps losing its WebGL context` | The GPU is busy or faulty; the machine reopened the browser 8 times (waiting 6 to 30 s in between) and wrote NO video. Close programs that use the GPU (other browsers, games, editors) and run the same command again; finished frames are kept. On Windows, run the command from a terminal opened on the desktop you are logged in to (not from a service, a scheduled task of the SYSTEM account or an SSH session: there Chrome often loses WebGL, see the README, Changes, version 1.1.1) |
| `Another ffmpeg is running` | Wait for the other command |
| Warning that the computer has no browser GPU | It still runs (software drawing) but slower; wait longer, raise `--frame-limit` |
| `chu_ngoai_vung_an_toan` in the report | Shorten that scene's line/`subtitle` |
| Blown-out face, or face not toward the camera in the first 3 s | The tool names the second; lower that scene's light, set `head_to_camera` |

## Real weak spots (tell the user when asked)
- Hand-drawn only reaches 6.0/10 (just above the threshold), clay 6.5, paper cut 7.0. Scores are the AI's own rating of one standard scene.
- Landscape: the character is 68% of the frame height (measured, standard landscape scene) only when the scene sets `frame_character`; without it the camera paths built for vertical keep the character small.
- No depth of field, floor reflections or true soft shadows yet (where Blender wins).
- No glTF import; no automatic style analysis of sample videos.
- Music and effects were measured by numbers but not listened to: the user should listen before publishing.
