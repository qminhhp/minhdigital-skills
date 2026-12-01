# Video skill pack v3 (Antigravity and Claude Code)

> Install from the GitHub repo `qminhhp/minhdigital-skills`: `git clone https://github.com/qminhhp/minhdigital-skills.git`, then `python3 minhdigital-skills/bo-video-v3-en/cai-dat.py --only claude`. The one-line install below uses the zip on minhdigital.com; both give the same result.

This pack helps a beginner make **4 kinds of video**, each exported in **vertical 9:16** and **horizontal 16:9**:

1. Running clip: yellow text cards + music over running shots.
2. Interior video with a voice-over: product shots + spoken lines + captions.
3. Interior video with a virtual host: like type 2, plus 3 short host clips made in Google Flow.
4. Automated virtual host: one topic line in, the machine does the rest (it stops once so you can make the clips in Flow).

How it **saves quota** on the free plan: **scripts do the heavy work** (cutting, joining, drawing text, mixing music, measuring -14 LUFS loudness); the AI only looks at a few sparse contact sheets and fills in a small plan file. Works on Mac and Windows, with Antigravity, Claude Code or Codex.

## Install (one line)

You need Python 3.10 or newer and ffmpeg (see "What your computer needs" below). Paste exactly one line into Terminal (Mac) or PowerShell (Windows). Read it before you run it: it downloads the zip file into your Downloads folder, unzips it, and runs the installer. The installer **installs nothing system-wide**.

**For Antigravity only** (recommended if Antigravity is the only assistant you use):

Mac:
```
cd ~/Downloads && curl -fsSLO https://minhdigital.com/wp-content/uploads/qua/le/edit-videos-with-antigravity-v5.zip && unzip -oq edit-videos-with-antigravity-v5.zip && python3 edit-videos-with-antigravity/cai-dat.py --only antigravity
```
Windows (PowerShell):
```
cd $HOME\Downloads; iwr https://minhdigital.com/wp-content/uploads/qua/le/edit-videos-with-antigravity-v5.zip -OutFile edit-videos-with-antigravity-v5.zip; Expand-Archive -Force edit-videos-with-antigravity-v5.zip .; py -3 edit-videos-with-antigravity\cai-dat.py --only antigravity
```

To install for every assistant found on the computer (Antigravity, Claude Code, Codex) drop the `--only antigravity` part. Claude Code only: `--only claude`. Codex only: `--only codex`.

**The installer never overwrites a skill with the same name.** If it finds one it stops, copies nothing, lists the clashes and asks you: replace with the new version (run the same line again with `--replace`), install for one assistant only (`--only ...`), or copy to another folder (`--dest FOLDER`). The v3 skill names differ from older packs, so clashes are unusual.

Other options: `--home FOLDER` (where the private Python environment and the font go, default `~/.edit-ai`; if you change it, set the environment variable `EDIT_AI_HOME` to match), `--copy-only` (just copy the skills), `--check-only` (just check the machine), `--install-ffmpeg` (Windows: download ffmpeg for your user only).

When it is done, **reopen the app** and tell the AI: "Use the edit-videos-with-antigravity skill to help me get started".

## What your computer needs
- Python 3.10+ (Windows: tick "Add Python to PATH" when installing; use `python` or `py -3`; Mac uses `python3`).
- ffmpeg (Mac: `brew install ffmpeg`; Windows: `python cai-dat.py --install-ffmpeg`).
- The installer makes a private Python environment and installs Pillow (the text-drawing library). The machine places text away from faces if you also install OpenCV (optional): `pip install opencv-python-headless` inside the private environment; without it text goes to fixed places.

## The skills in this pack

| Skill | Job |
|---|---|
| `edit-videos-with-antigravity` | Starting point: asks which type you want, gives the path step by step |
| `manage-source` | Scan clips/photos, neutral-named copies, a log, light previews |
| `analyse-source` | A script drops dark/shaky/duplicate slots, sparse sheets; the AI only fills descriptions |
| `text-cards` | Type 1: text cards + music, any topic |
| `voiceover` | Type 2: voice-over + scenes per sentence + captions |
| `virtual-host` | Type 3: Flow prompts + the host cut in for 2 / 1.5 / 2 seconds |
| `auto-host` | Type 4: from one topic line; 0-cost still-picture mode |
| `check-text` | Text and content-rule check |
| `check-video` | Machine measurements + contact sheets |
| `fix-video` | Fix only the bad cards, one round, saves your rules |

General flow: manage clips → analyse clips → one build skill → check video → (if it did not pass) fix once. **One chat per step**: the state lives in the project's files so nothing is lost, and quota is used more slowly.

## The project folder

```
<project>/
  raw-clips/       your clips and photos (real files, not shortcuts)
  source/          standard-named copies clip-01, clip-02... (originals are never touched)
  previews/        light previews
  analysis/        measurements, descriptions, sheets
  music/           music you have the right to use (the pack ships none)
  voice/           the voice cau-01.wav... (or your recording)
  host/            host clips made in Flow, Flow prompts, check images
  plans/           the JSON plan files
  export/          finished videos (-9x16.mp4 and -16x9.mp4)
  checks/          check results
  my-rules.md      your rules, dated
```

## The honest limits

- **The free Antigravity plan has a weekly quota**, Google does not publish the number, and the quota follows how much work the AI does. The pack is designed to make the AI do little (see above) but there is **no measurement for the free plan yet**: the tests ran on a Google AI Pro account.
- **Host clips (types 3, 4) are made in Google Flow, by you.** The free plan gives about 50 credits a day (about 5 clips) and in Vietnam the clips carry a visible watermark. Never let software or an AI click Flow for you. There is a 0-cost mode with a moving still picture (not a real person speaking).
- **Voice** (three ways, in this order): (1) **record it yourself** with a phone, the most real; (2) **OmniVoice**: your own voice made on your computer from one 10-20 s sample, free, no data leaves the computer, about 7 GB to download the first time, no graphics card needed, slow on a CPU-only machine; (3) **Gemini** in Google AI Studio, free only while the key's project has NO billing account (link one and you are charged from the first call), about 10 requests a day per model, and Google may use the text you send to improve its products, so send nothing private. The computer's built-in voice was removed on 01/12/2026.
- **Permissions**: Antigravity shows a permission box when it runs a command. Click "Allow this time". The pack never tells you to turn permission prompts off and never uses a flag that skips permissions.
- The pack ships no music and no clips. Use only clips, photos and music you have the right to use.
- Google's prices and limits were read on 30 Nov 2026 and may change.

## What changed

**Version 5 (1 Dec 2026): three repeated faults seen in real runs are fixed, and the checker now catches all three.**
- **A stray `*` on the burned-in text** (for example "RUN SLOWLY*,"): the closing `*` right before punctuation (`*slowly*,`) was treated as part of the word by the text drawer. Text is now split by its own mark reader, and every piece of markdown an AI tends to leave in (`**bold**`, `_italic_`, `` `code` ``, `#`, bullets, a lone `*`) is cleaned out of every burned-in text and voice line; a plan with stray symbols gets a NOTE. Check-video has a new **C5**: it checks the text the machine REALLY drew (a video built by an older version is tested with the old drawing rule and reported).
- **Off-topic clips** (a running clip slipping into a sofa video because they shared `source/`): clips now have a **set** (name prefix, or a sub-folder of `raw-clips/`, `set` column in the log), each video declares `"set"` in the plan, and the machine refuses clips from outside the set (allow with `"allow-other-set": true`). `draft` takes `--set` and never mixes several sets. Check-video **C7**.
- **Repeated shots** (the same piece of a clip used twice, even less than 2 s apart in the source clip: a slow pan looks identical): the plan check and `draft` keep at least 2 s between two uses of one clip; out of unused footage it reports an error instead of repeating silently (allow with `"allow-repeat": true`). Check-video **C8** (from the scene data) and **C9** (compares the real pictures, so it also catches the same footage under two file names).
- **White text over a white background is hard to read**: the machine measures the brightness behind each piece of text and draws a rounded dark band behind it on a bright picture. Check-video **C6** measures the contrast (at least 3:1) on the finished video.
- Check-video now has 18 checks (13 before).

## Content rules of the sample videos
No company, customer or employee names; no logos. Interior videos: no prices, %, "free", installments, feng shui, altar furniture (turn on with `"rules": ["noi-that"]`). Virtual host: never points at the camera, modest clothing, no "AI" text on screen. You can add your own rules in `content-rules.txt`.

## Licence
See `GIAY-PHEP.txt`: free to use, may not be resold. The Be Vietnam Pro font is under the OFL licence (`font/OFL.txt`).
