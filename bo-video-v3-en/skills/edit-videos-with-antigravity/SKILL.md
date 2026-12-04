---
name: edit-videos-with-antigravity
description: Starting point of the video skill pack for Antigravity (works with Claude Code too): make 4 sample video types (a running clip, an interior video with voice-over, an interior video with a virtual host, an automated virtual host), each in vertical 9:16 and horizontal 16:9. Use when the user says "edit a video", "get started", "make a video with Antigravity", "install the video skills", "I'm new, show me how to make videos", or does not know which skill of the pack to use.
---

# Edit videos with Antigravity: start here

This pack does one thing: it turns your clips and photos into a video with text, voice, and music, exported in vertical 9:16 and horizontal 16:9. **Scripts do the heavy work** (cutting, joining, drawing text, mixing music, measuring loudness). **The AI only does the light part**: it looks at a few sparse contact sheets and fills in a small plan file. That is how it saves the quota of the free plan.

Conventions: **`<S>`** = the folder that holds this SKILL.md; **`<P>`** = the project folder (the folder the user has open in the app). `<PY>` = the pack's own Python: Mac `~/.edit-ai/venv/bin/python`, Windows `~\.edit-ai\venv\Scripts\python.exe` (type it exactly like that, not inside quotes; an older manual install without this folder uses `python3` on Mac, `python` on Windows). Do not use the Mac's built-in `python3`: it is version 3.9, too old. Each command is ONE command; run the next one only when it has finished.

**The `<S>` path must be exact**, taken from the skill's path line in the skill list; never shorten or guess it. Before the first command run `ls "<S>/scripts"` (Windows: `dir "<S>\scripts"`); if you do not see the scripts, stop and get the right path.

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

## Step 0: ask the user once (all three questions in one message)

1. Which video type?
   - **1. Running clip**: yellow text cards + music over running shots (skill `text-cards`).
   - **2. Interior video with voice-over**: product shots + spoken lines + captions (skill `voiceover`).
   - **3. Interior video with a virtual host**: like type 2, plus 3 short host clips made in Google Flow (skill `virtual-host`).
   - **4. Automated virtual host**: one topic line in, a finished video out (skill `auto-host`).
2. Which format? **Vertical 9:16** (TikTok, Reels, Shorts), **horizontal 16:9** (YouTube) or **both** (the default; one build makes both).
3. Voice (types 2, 3, 4): **record it yourself** with a phone (the most real, recommended); **your own voice made on Google Colab** (free, easiest for beginners: just a 10-20 s sample and a Gmail account, Google's GPU does the work, nothing heavy downloaded to the computer); **voice files you already have** `cau-01.wav`... (for example made with the Colab notebook in the browser); **OmniVoice right on the computer** (no data leaves the computer, about 7 GB to download the first time, slow on a CPU-only machine); or **Gemini** (only if you already have a Google AI Studio key from a project with no billing; about 10 requests a day, and Google may use the text you send to improve its products)?

Be honest with the user from the start: types 3 and 4 need host clips that **they make themselves in Google Flow**. Flow's free plan gives about 50 credits a day (about 5 clips) and in Vietnam the clips carry a small watermark, on the Pro plan too (Flow help names only the Ultra 20x plan as unmarked). This pack NEVER clicks Flow for them. If they do not want to use Flow, type 4 has a 0-cost mode: a still character picture with slow motion.

## Step 1: start the project

```
<PY> "<S>/scripts/init.py" --project "<P>"
```
This makes the folders (`raw-clips`, `music`, `voice`, `host`, `plans`, `export`...) and checks the machine: Python 3.10+, ffmpeg, Pillow, font. If something is missing, ask the user to paste the one-line install command again (README.md, Install) into Terminal (Mac) or PowerShell (Windows): it brings its own Python and ffmpeg into `~/.edit-ai`, no admin rights needed. **Do not install anything system-wide yourself** (no `brew`, no `winget`, no `sudo`).

Ask the user to put things in the right place (real files inside the project folder, not shortcuts to an external drive):
- their clips or photos into `raw-clips/`;
- one music track they have the right to use into `music/` (the pack ships no music);
- types 2, 3, 4: their voice recording into `voice/` if they chose to record it.

## Step 2: the path for each type (EACH ROW IS A NEW CHAT)

| Type | Skills, in order |
|---|---|
| 1 Running | `manage-source` → `analyse-source` → `text-cards` → `check-video` |
| 2 Interior + voice | `manage-source` → `analyse-source` → `voiceover` → `check-video` |
| 3 Interior + virtual host | `manage-source` → `analyse-source` → `virtual-host` (stops for the Flow clips) → `check-video` |
| 4 Automated host | (`manage-source` + `analyse-source` if there are cutaway shots) → `auto-host` (stops ONCE for the Flow clips) → `check-video` |
| After checking, problems remain | `fix-video` (ONE round only) |

`check-text` runs automatically during a build; call it on its own when the user wants to check the text first.

Why one chat per step: a long chat makes every turn heavier and uses the quota faster. The state lives in the project's files, not in the chat, so a new chat loses nothing. At the end of each skill, remind the user to open a new chat and paste the opening line for the next step.

Sample opening lines (replace the parts in brackets):
- Manage clips: "I just copied my clips into this project's raw-clips folder. Use the manage-source skill: rename them, log them, and make light preview copies. Don't upload anything."
- Analyse: "Run the analyse-source skill for this project. When it's done, stop and tell me how many usable segments you found."
- Running: "Use the text-cards skill to make a 15-second video about [topic], music from the music folder. Stop when it is built; don't check it yet."
- Interior with voice: "Use the voiceover skill to make a 30-second video about [product] from the clips in raw-clips. Seven lines: the material, how it feels to use, which room it suits. No prices, no promotions. Export both 9:16 and 16:9."
- Virtual host: "Use the virtual-host skill to write 3 Flow prompts for a character [description]. Save them to host/ and stop and wait for me to download the clips."
- Automated: "Topic: [topic]. Use the auto-host skill end to end. Stop only once so I can make the clips in Flow. When I say 'downloaded', assemble and export both formats."
- Check: "Use the check-video skill on video [name]. Report the result, don't fix anything yet."

## Content rules of the sample videos (the user may change them, but ask before dropping one)

- No company, customer or employee names; no logos, signs, phone numbers, emails, licence plates or product codes on screen or in file names.
- Interior videos: no prices, percentages, "free", installments, feng shui or altar furniture. Add `"rules": ["noi-that"]` to the plan (or `--rules noi-that` when drafting) and the machine blocks these words.
- Virtual host: never points at the camera (open-palm gestures), modest clothing, no "AI" text on screen, no speech inside the clip (the voice-over is added later).
- No real person's face without permission; no clips, photos or music you have no right to use.

## When the AI retries a command more than three times with the same error

Stop at once and do exactly this: "Read the last error, fix exactly that line in the plan file, run the check once. Don't try anything else." Exit code 2 from any script means **the plan is wrong**: fix the plan file line by line, **never edit the scripts**.

## Stop and ask the user when

- The machine lacks Python, ffmpeg or Pillow.
- The user has not said the video type, the format, or where the voice comes from.
- A clip shows a stranger's face, a licence plate, a price tag, a logo, or a screen with personal information.
- They want to "turn off permission prompts" to go faster: do not; explain as in the Permissions section.
