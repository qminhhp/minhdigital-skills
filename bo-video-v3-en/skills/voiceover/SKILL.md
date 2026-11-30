---
name: voiceover
description: Make an interior (or product, or any intro) video with a voice-over: the AI writes short lines the user approves, the voice comes from the user's own recording, free Gemini or the computer's voice, then scenes follow each sentence, captions appear in chunks, music ducks under speech, exported in vertical 9:16 and horizontal 16:9. Use when the user says "make a video with a voice-over", "a product intro video with narration", "interior video with a spoken script", after the clips were managed and analysed.
---

# Make a video with a voice-over (type 2: interior)

From a text file of lines (one sentence per line) to a video: voice, scenes matched to each sentence, captions in chunks of 4-5 words, background music that ducks under speech, -14 LUFS, both formats in one build. You write the lines, **the user approves them before any voice is made**.

Conventions: `<S>` = the folder that holds this SKILL.md; `<P>` = the project folder. Mac: `python3`, Windows: `python`. Before the first command run `ls "<S>/scripts"`.

## Permissions: ask normally, never tell the user to switch them off

The app shows a permission box ("Allow ...?") when you run a command. That box is the user's safety brake. Your rules:

- **Run commands normally and wait for the user to approve** ("Yes, allow this time"). Never pick the "always allow in every project" line.
- **NEVER tell the user to turn permission prompts off**, switch to Turbo/Auto mode or change permission settings to go faster. **NEVER use a flag that skips permissions** in any AI tool (for example `--dangerously-skip-permissions`).
- Each command does one thing and uses a full path inside the project folder, so the box is short and readable and a whole video needs only about 10 commands.
- A command was refused: tell the user what it was going to do, then ask. Do not look for a way around it.
- A box shows a path outside the project folder, or `rm`, or `sudo`: explain it plainly and advise the user to choose "No".

## Save quota (the free plan counts how much WORK the AI does)

- **No research.** Do not download videos to study them, do not search the web, do not read files outside this skill's list.
- **Do not open clips yourself.** Open only the contact sheets the scripts make (`analysis/sheet-*.jpg`, `checks/.../sheet-*.jpg`, `host/check-*.jpg`). Open each sheet once.
- **Write only what the script asks for**: a short text file or a small plan file. Copy the sample in `examples/` and edit it; do not write from scratch.
- **One step per chat.** When a step is done, tell the user to open a new chat.
- Pick a low thinking level ("Low") for filling the plan if the app lets you.
- **Fix at most one round.** If you catch yourself retrying a command more than three times: stop, read the last error, fix exactly one line, run once.

## Steps

1. **Needs**: `source/` scanned and `analysis/` done, a music track the user may use in `music/`. Ask the user: which product, 6-8 things to say (material, how it feels, which room it suits...), and where the voice comes from (record / Gemini / computer voice).
2. **Write the lines** into `plans/lines.txt`: 6-8 sentences, one per line, 8-16 words each, natural spoken English. After a `|` you may add a scene tag (`material`, `wide`, `armrest`...) taken from `source-text.md`. `*word*` highlights a word in the caption. Copy the sample `examples/lines-interior.txt`.
   - **Write only what the user told you or what is visible in the clips.** Never invent specs (sizes, origin, durability).
   - Interior videos: no prices, no percentages, no "free", no installments, no feng shui, no altar furniture. Avoid words a synthetic voice reads badly (foreign names, symbols).
3. **STOP: let the user re-read the lines.** Say plainly "the AI can invent specs, please read every sentence". Continue only when they agree (they may edit `lines.txt` by hand).
4. **Make the voice first** (the real length of the voice decides each scene's length). Pick one of the three (read the "Voice" section below):
```
python3 "<S>/scripts/voice.py" plans/lines.txt --lang en --mode own --project "<P>"
python3 "<S>/scripts/voice.py" plans/lines.txt --lang en --mode gemini --project "<P>"
python3 "<S>/scripts/voice.py" plans/lines.txt --lang en --mode system --project "<P>"
```
   Output: `voice/cau-01.wav`... Ask the user to listen to the first file (by ear; do not ask the AI to listen).
5. **Draft the plan** (the machine splits scenes by the voice length and the tags, costs no quota):
```
python3 "<S>/scripts/build.py" draft --project "<P>" --name interior --type voiceover --lang en --lines plans/lines.txt --music music/<track> --rules noi-that
```
6. **Check, then build.** The check prints the "TO CONFIRM" list (figures, unusual words: ask the user) and stops on a forbidden word:
```
python3 "<S>/scripts/build.py" check "<P>/plans/interior.json" --project "<P>"
python3 "<S>/scripts/build.py" build "<P>/plans/interior.json" --project "<P>"
```
   Output: `export/interior-9x16.mp4` and `export/interior-16x9.mp4`. It can take a few minutes: it may look stuck but it is working; never start a second copy on top. Changed a line after the voice was made: run `voice.py ... --redo` for the changed sentences.
7. Give the user the paths; remind them to open a new chat and use **check-video**.

## Voice
- **own (record it yourself), recommended**: the user records with a phone, about half a second of silence between sentences, and puts ONE file in `voice/` (the machine splits it at the pauses and tells you if the number of parts differs from the number of sentences), or one file per sentence `cau-01.wav`, `cau-02.wav`... Record somewhere quiet, in the order of the lines.
- **gemini (free, Vietnamese and English)**: needs the user's OWN Google AI Studio key. They get it at aistudio.google.com (Get API key) and **save it themselves in the file `~/.edit-ai/aistudio-key.txt`** (one line; Windows: `%USERPROFILE%\.edit-ai\aistudio-key.txt`). **Never ask the user to paste the key into the chat, never print the key, never write it into the project.** Be honest: on the free tier Google may use the text you send to improve its products; send nothing private. Google does not publish the daily free limit; when it runs out, wait and run again (finished sentences are kept). Pick the voice with `--voice Kore` (default), the style with `--style "warm and calm"`.
- **system (the computer's voice)**: Mac uses its built-in voice, Windows uses an installed voice; it sounds robotic, only for a test. If Windows has no voice for the language it reports an error: use own or gemini.

## Output
- `voice/cau-NN.wav`, `plans/<name>.json`, `export/<name>-9x16.mp4`, `export/<name>-16x9.mp4`, `export/<name>-<format>.dung.json`.

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
- The machine says "key missing" with gemini: tell the user how to save the key themselves; never ask them to send it to you.
