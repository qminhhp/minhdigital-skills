---
name: stickman-3d
description: Make vertical 9:16 stickman explainer videos in a 3D look (classroom, park, supermarket, night camp, bedroom, office, kitchen, street) with CODE, running on the user's own computer, no credits, no watermark. The AI asks for the idea, writes the script, makes the voice, writes one JSON scenario, then the machine renders an MP4 with voice, word-accurate subtitles, soft background music and gentle sound effects. Use when the user says "make a stickman video", "3D stickman explainer", "make a video with code, no credits".
---

# Make 3D stickman videos with code

You (the AI) run the whole workflow: ask the idea → write the lines → make the voice → write the JSON scenario → render → **look at the contact sheet yourself** → fix → deliver the MP4. Scripts do the heavy work (3D drawing, subtitle phrasing, music mix, video assembly); you only write the lines and one small JSON file. Output: **1080x1920, 30 fps, -14 LUFS**, drawn with Three.js in a real Chrome on the user's computer: **no credits, no watermark, nothing is uploaded** (unless the user picks the Gemini voice).

Conventions: `<S>` = the folder holding this SKILL.md. `<PR>` = the user's project folder (holds `scenario.json`, `voice/`, `out/`; create it if missing). `<PY>` = Python with Pillow, numpy, Playwright: Mac `~/.nguoi-que/venv/bin/python`, Windows `%USERPROFILE%\.nguoi-que\venv\Scripts\python.exe`; if there is no venv use `python3` (Mac) or `py -3` (Windows). Run every command from `<PR>`. Every step prints its own timing.

## Hard rules
1. **One render at a time.** Never run two `render.py` together; the scripts hold an ffmpeg lock, do not work around it.
2. **Do not open a visible Chrome and do not install anything** without the user's consent. If something is missing run `check.py` and read its install instructions to the user.
3. **Long commands have hard limits**: render has `--han-khung` (default 1800 s); your own waiting loops must also have a limit and a counter, never wait forever.
4. **Only write what is certain.** Explainers often touch health or money: write softly ("often", "studies suggest"), invent no numbers, promise no cures. The user reads the lines before the voice is made.
5. **Voice licences are real** (section "Voice"): if the channel earns money, do NOT use OmniVoice.
6. Look at the images yourself before delivering; never deliver a video you have not looked at.

## Steps

### 0. Check the machine (once)
```
<PY> "<S>/scripts/check.py"
```
It prints a MISS line with install instructions for anything missing (Python, Pillow/numpy/Playwright, ffmpeg, Chrome or Edge); read them to the user and wait. whisper.cpp, OmniVoice and a Gemini key are optional. `<PY> "<S>/scripts/render.py" --list` prints every valid setting, lighting, action and anchor.

### 1. Ask for the idea (these five only)
- Topic and the **one question/belief** the video answers (e.g. "Why should you never shop when you are hungry?").
- Length (default 45-65 s, 8-11 scenes) and spoken language (`"language"`: en or vi).
- **Does the channel earn money (monetised, sponsored, selling)?** This decides the voice.
- How to get the voice: record myself / OmniVoice / Gemini / no voice yet (see "Voice", be honest about trade-offs).
- Two characters: names, **shirt colour and shirt details** (collar, badge, name tag, pocket, stripes) and accessories (baseball cap, beret, beanie, glasses, long hair / bun / short hair, bow, pencil behind the ear, tie). Default: Sam (blue shirt, cap + glasses), Mia (pink shirt, long hair + pencil).

### 2. Write the lines → `<PR>/scenario.json` (field `say`)
- 8-11 sentences, **8-16 words each**, spoken style, one idea each. **The first sentence is the hook**: a question or a curiosity gap, no long greeting.
- **Write numbers as words in `say`** ("three cups", "twenty-four hours"); `subtitle` may use digits ("*3 cups*") and the machine still matches it to the voice.
- One scene = one sentence = one setting/angle. End with a question inviting comments, or a piece of advice.
- `*word*` in `subtitle` highlights it yellow; `_` glues words that must not split (`ice_cream`), `|` forces a phrase break. A subtitle phrase is at most 7 words or 30 characters; the machine chunks by meaning using the voice's word timing (never splits after "the", "and", "of"... and prefers breaking before conjunctions and prepositions).

### 3. STOP: the user reads the lines
Say plainly "the AI can invent facts, please read every sentence". Continue only after they agree (they can edit `say` in the JSON).

### 4. Make the voice (one command, as chosen)
```
<PY> "<S>/scripts/voice.py" scenario.json --mode own --out voice
<PY> "<S>/scripts/voice.py" scenario.json --mode omnivoice --out voice --sample voice/sample/sample.wav --sample-text "text spoken in the sample"
<PY> "<S>/scripts/voice.py" scenario.json --mode gemini --out voice
<PY> "<S>/scripts/voice.py" scenario.json --mode none            # no voice
```
Writes `voice/cau-01.wav`... (one file per scene) and `voice/so.json`. Ask the user to **listen with their own ears** (do not ask the AI to listen); for a sentence they dislike delete that file and run the same command again (or `--redo` for all). With whisper.cpp installed the machine listens back and flags sentences whose words differ. OmniVoice without a sample designs a voice from a text description (`--design "female, young adult, american accent"`).

### 5. Write the scenario JSON (see "JSON structure"; template `<S>/examples/stickman-hungry-shopping.json`)
Rules for good scenes:
- **Change the setting or the camera angle every sentence**; use at least 4 different settings. Every scene has `big_text` (1-3 uppercase words); the first scene uses `kind: hook` (2 short lines).
- **Two characters interact** in most scenes: one `talk`s/`point`s/`hand_over`s, the other `listen`s/`nod`s/`laugh`s; face them toward each other (`facing` 1 = looks right, -1 = looks left). For dialogue keep them 1-1.6 m apart.
- Set `position` by **anchor name** ("desk", "in_front_of_fridge"...) or `[x,y,z]`; `offset` shifts it.
- Change actions with the rhythm of the line (`t` is seconds from the scene start, 0-6): a 5-second scene should have two actions.
- The camera **frames itself** by default (characters fill the frame, feet at 90% of the scene area): only use `angle` (orbit, degrees), `zoom`, `closeness` (closer when >1; use 1.3 for lying-down scenes). Never set camera coordinates by hand.
- Sitting actions (`sit`, `type`, `sit_talk`) need a chair/log/bench: use the `desk` anchor (office); on a log in the night camp use `[x,0.12,z]`.
- Lying scenes (`lie`, `fall`): use `on_bed` or `y=0`.

### 6. Preview a few frames (cheap, 20-30 s) BEFORE the full render
```
<PY> "<S>/scripts/render.py" scenario.json --voice voice --tmp tmp --try 1,6,12,20,30 --no-music --no-sfx
```
Writes `tmp/preview-sheet.png` (a sheet of those moments). **Read that image** and check: (a) characters fill the frame, no empty floor; (b) big text does not cover hands/feet; (c) both characters are in frame, nothing cut at the edge; (d) faces/expressions are readable; (e) held items are in the right hand. Fix the JSON and preview again if not.

### 7. Render
```
<PY> "<S>/scripts/render.py" scenario.json --voice voice --out out/<name>.mp4 --tmp tmp
```
The machine prints the time of each step: word timing + subtitle phrases, music + effects + mix, drawing frames in Chrome, ffmpeg assembly. Measured: a 55-second video takes about 2-3 minutes on a machine with a GPU (see README). If it hits the limit, run the **same command again**: finished frames are kept.
Music: default "calm"; change with `"music": {"style": "cheerful"}` (cheerful, calm, mysterious, tense, playful), turn off with `"music": false`. Gentle sound effects are placed automatically; turn off with `"sfx": false`. Music ducks under speech automatically.

### 8. Look at the finished video and grade it
```
<PY> "<S>/scripts/sheet.py" out/<name>.mp4 --out out/sheet-<name>.png
<PY> "<S>/scripts/sheet.py" out/<name>.mp4 --out out/sheet-hook.png --every 0.5 --to 6    # the first 6 seconds closely
```
Read both images. Grade 0-10 on: layout (fills the frame), subtitles (phrases do not break mid-idea, nothing covers the characters), two-character interaction, 3-second hook, variety of settings. **Below 8, fix it** (change camera/position/actions, adjust `subtitle` with `_` and `|`) and render again; at most 3 rounds, noting what you changed each round. A reported `lufs_final` near -14 with peak below -1 dBFS is good.

### 9. Deliver
Report the MP4 path, length, total render time, `lufs_final`, and **remind**: no credits used, no watermark; the voice licence in use (if OmniVoice: not yet allowed on a monetised channel); nothing was posted online. Clean up `tmp/` when done (the machine already deletes frames, keeping `subtitles.json` and `stats.json`).

## Voice: 3 options, honest licences
| Option | Cost | Licence / conditions | When |
|---|---|---|---|
| **1. Record your own voice** (`--mode own`) | free | Your own voice, no third-party licence, nothing leaves your computer | **Recommended, especially when the channel earns money.** Record with a phone: one file per scene `cau-01.m4a`... or one long recording with half a second of silence between sentences |
| **2. OmniVoice** (`--mode omnivoice`) | free, runs on your computer or Colab | Code is Apache-2.0 but the **model weights are CC-BY-NC = NO commercial use**. Needs torch, downloads several GB, ~15 GB free disk | Learning, tests, non-monetised videos. Clone a voice only if it is your own or the person agreed |
| **3. Gemini TTS free tier** (`--mode gemini`) | free while the key's project has **no billing account** | ~10 requests/day/model; **Google may use the text you send to improve its products** (send nothing private); attaching billing means you are charged from the first call. Save the key in `~/.nguoi-que/aistudio-key.txt` or env `GEMINI_API_KEY`, **never paste it into the chat** | When recording is inconvenient and the video is not sensitive. The call path is untested in this version |
| No voice (`--mode none`) | free | none | Still produces a video with subtitles + music (scene length estimated from the word count) |

## JSON structure (English keys; unknown keys are ignored; a wrong value gets an error with the valid list)
```
{ "name": "...", "language": "en",
  "music": {"style": "playful", "bpm": 118, "volume": 1.0, "duck": 0.6} | false,   "sfx": true|false,   "transition": 0.16,
  "characters": { "Sam": {"shirt": {"color": "#3f7fd0", "details": ["collar","badge"], "label": "SAM"}, "accessories": ["baseball_cap","glasses"]},
                  "Mia": {"shirt": {"color": "#d6578f", "details": ["name_tag"], "label": "MIA"}, "accessories": ["long_hair","pencil"]} },
  "character_style": "big_head" | "plain_stick",   (default big_head; plain_stick = the white stick figure of version 1.0; per character use "style" inside characters)
  "scenes": [ {
     "say": "spoken line (numbers as words)",   "subtitle": "optional: *emphasis*, glued_words, | break",
     "setting": "kitchen",   "lighting": "sunrise",   "lights_off_at": 1.2 (seconds, optional),
     "big_text": {"kind": "hook|label", "text": "NEVER SHOP\nHUNGRY", "t0": 0, "t1": 3.6},
     "people": [ { "id": "Sam", "position": "in_front_of_fridge" | [x,y,z] | {"anchor":"...","offset":[x,y,z]}, "facing": 1 | -1,
         "moves": [{"t":0,"position":[..]},{"t":4,"position":[..]}],              (walk/run: remember a walk|run|push_cart action)
         "actions": [ {"t": 0, "do": "talk", "face": "happy", "hold": "cup", "symbol": "?", "speed": 1.0} ] } ],
     "camera": {"angle": [-4, 4], "zoom": [1.0, 1.08], "closeness": 1.0, "center": [x,z], "shake": 0.006},
     "props": [{"type": "box|sphere|cylinder|cone", "position": [x,y,z], "size": [w,h,d], "color": "#aabbcc"}],
     "sfx": [{"t": 1.2, "type": "pop", "volume": 1.0}],  "board_text": "text on the board (classroom)", "sign_1": "sign text (supermarket)" } ] }
```
`render.py --list` is the full lookup table (always in sync with the code). Summary:
- **Settings** (anchors): bedroom (in_front_of_bed, beside_bed, on_bed, window), office (desk, in_front_of_desk, by_bookshelf), kitchen (in_front_of_fridge, by_coffee_machine, at_counter), street (sidewalk, road), classroom (board, teacher_desk, student_desk), park (bench, path, tree_corner), supermarket (aisle, shelf_left, checkout), night_camp (campfire_left, campfire_right, in_front_of_tent, near_fire).
- **Lighting**: dim_warm, day, sunset, sunrise, night_blue, sunny (park), moonlit (camp), store.
- **Actions**: stand, walk, run, push_cart, wave, cheer, type, sit, sit_talk, drink, eat, open_fridge, read, phone, drowsy, nod_off, fall, lie, slump, talk, listen, point, shake_hands, hand_over, laugh, jump, nod, refuse, startle, hands_on_hips, hold_sign. Action changes blend smoothly over 0.28 s.
- **Faces**: blank, shocked, scared, tired, eyes_closed, happy, laughing, angry (gritted teeth), sad (with a tear), smirk (half-lidded eyes, one raised brow), deadpan. **Held items**: cup, book, phone, bag, basket, cart, ball, apple, sign. **Symbols** above the head: "?", "!", "Zzz".
- **Accessories**: baseball_cap (or `cap`), beret, beanie, long_hair, bun, short_hair, glasses, pencil, bow, tie (or `{"kind":"baseball_cap","color":"#2e6fd6"}`).
- **Shirt** (style `big_head`): `"shirt": "#colour"` or `{"color":"#colour","details":["collar","badge","name_tag","pocket","stripes"],"label":"SAM"}`. If omitted, a colour is picked from the character name. The badge is a generic star, not anyone's logo: do not redraw another channel's characters, logos, names or signs.
- **Version 1.1 settings** carry many small props (signs, pictures, screens, shelf items), warm/cool light and a cast shadow of each character on the floor; sign text follows `language`. Kitchen, office, supermarket, bedroom and classroom are the richest.
- Scene length comes from the voice length; with no voice it is estimated from the word count (or write `duration` in seconds).

## How the layout works (so you do not hand-tune)
The 3D scene fills the top 1080x1480; a 1080x440 subtitle band with a progress bar sits below. Subtitles **never cover the characters**. The camera frames the characters itself (feet at ~90% of the scene area, head clear of the big text). Big text sits at the top. Scene cuts dip to black for 0.16 s. Characters are 2D figures with a big round inked head, a coloured shirt body and black stick limbs (bent elbows and knees) placed in the 3D scene, always facing the camera, with real cast shadows on floor and walls.

## When something fails
| The machine says | What to do |
|---|---|
| `Scene N: action 'x' unknown` | Use the exact names in the list printed with the error, or `--list` |
| `anchor ... not in <setting>` | Use an anchor of that very setting or `[x,y,z]` |
| `Cannot open a browser` | Install Google Chrome (or Edge on Windows) or `python -m playwright install chromium` |
| `WARNING: no GPU available to the browser` | It still runs but slowly, a few frames per second; wait longer, raise `--han-khung` |
| `TIME LIMIT in the frame loop` | Run the same command again to continue |
| `The frame at second ... is still bad` | Chrome or the GPU misbehaved on the first browser start; NO video is written. Run the same command again (finished frames are kept); if it still fails, close programs that use the GPU and run it again |
| `Chrome keeps losing its WebGL context` | The GPU is busy or faulty; the machine reopened the browser 8 times (waiting 6 to 30 s in between) and wrote NO video. Close programs that use the GPU (other browsers, games, editors) and run the same command again; finished frames are kept |
| `Another ffmpeg has been running` | Wait for the other command; never run two renders at once |
| `listen ... NN% <- LISTEN` (voice.py) | A sentence was misread: regenerate that sentence, the user listens with their ears |
| Subtitle splits a compound | Glue words with `_` in `subtitle` |
