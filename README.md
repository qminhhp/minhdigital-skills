Tiếng Việt: [README.vi.md](README.vi.md)

# minhdigital-skills

A set of skills for AI coding agents (Claude Code, Antigravity, Codex, and any agent that reads `SKILL.md`): office work, short-form video, SEO and websites, and AI-assisted data work. Each skill is a self-contained folder: one `SKILL.md` with instructions for the AI, plus Python scripts and fake sample data where needed.

**Language note:** most skills were written for Vietnamese users, so their `SKILL.md` instructions, prompts and output are in Vietnamese. The video packs and the three code-driven video skills have full English editions: `video-pack-v3-en/` (video pack v3), `stickman-3d-pack-en/` (stickman 3D video skill), `video-3d-code-pack-en/` (3D video with code skill) and `story-cartoon-pack-en/` (story cartoon video skill). The Vietnamese editions are `video-pack-v3-vi/`, `stickman-3d-pack-vi/`, `video-3d-code-pack-vi/` and `story-cartoon-pack-vi/`. The skill descriptions in this README are in English.

**Project files (not skills):** `blender-noahs-ark-en/` and `blender-noahs-ark-vi/` hold the prompts, the AI-written `noah.py` and `assemble.py` for the 3D short film "Noah's Ark" made with Blender + AI (8 Dec 2026).

This repo is compiled by Quang Minh (minhdigital.com) from work done for real, then cleaned up for sharing. Every skill is free, a single complete edition with all features. Use them for your own work; no resale (see LICENSE).

## What is in this repo

- `skills/<name>/SKILL.md`: instructions for the AI (when to use it, steps, hard rules, notes), following the Agent Skills format.
- `skills/<name>/scripts/`: Python scripts that run on Python 3.10 or later. Any command that only runs on a Mac is marked "Mac only".
- `skills/<name>/vi-du/`: made-up sample data for trying a skill before using real data.
- `practice-docs/`: practice material, not skills (see below).
- [`DOWNLOADS.md`](DOWNLOADS.md): a zip of every skill, attached to a [GitHub Release](https://github.com/qminhhp/minhdigital-skills/releases).
- `legacy/`: the frozen first video pack (`video-antigravity-legacy-vi`), kept for people who already use it.
- `install/`: source of the one-line installers (`edit-videos*`, `stickman-3d*`, `video-3d-code*`, `story-cartoon*`, `video-styles*`, `blender-1-prompt*`) served straight from this repo through raw.githubusercontent.com (the old minhdigital.com/install/ addresses still work).

Each `SKILL.md` has a **Lưu ý** (Notes) section that states what has been run for real, what has not been tried, and the warnings (terms of service, copyright, privacy).

## Install a skill

### Into Claude Code

Copy the skill folder into `~/.claude/skills/` (for every project) or `.claude/skills/` inside a project (that project only), then reopen Claude Code.

Mac or Linux:
```bash
git clone https://github.com/qminhhp/minhdigital-skills.git
mkdir -p ~/.claude/skills
cp -R minhdigital-skills/skills/word-docs ~/.claude/skills/
```

Windows (PowerShell):
```powershell
git clone https://github.com/qminhhp/minhdigital-skills.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse minhdigital-skills\skills\word-docs "$env:USERPROFILE\.claude\skills\"
```

To install everything, copy every subfolder of `skills/`. Some skills call other skills (for example `kb-style-design` uses `chatgpt-images`), so keep them side by side in the same skills folder.

After copying, tell the AI what you want in plain language, for example "Draft an official letter to a partner about postponing the delivery date" (in Vietnamese for most skills). The AI loads the matching skill by itself.

### Into another agent

Any agent that reads `SKILL.md` (frontmatter with `name` and `description`, body is the instructions) can use these skills: copy the skill folder into that agent's skills folder (check the agent's documentation; for example Codex uses `~/.codex/skills/`), or point the agent at the path of the `SKILL.md` file and tell it "follow this skill". The scripts are plain Python, callable from the command line, and do not depend on any particular agent.

### Requirements

- Python 3.10 or later (`python3` on Mac, `python` or `py -3` on Windows).
- Libraries and tools per skill (the "Needs" column in the tables and the "Cài đặt" (Install) section of each `SKILL.md`): for example `pip install python-docx openpyxl python-pptx`, `ffmpeg`, `playwright`.

## Skill list

Skill folder names are in English kebab-case (renamed on 07/12/2026; see "Renamed on 07/12/2026" below), and they are the folder names you copy. The "Name" column gives a plain description of the skill. In the Vietnamese packs, skill names end in `-vi`.

### Office

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`word-docs`](skills/word-docs/) | Make Word documents | Drafts official letters, proposals and long reports with a table of contents and tables, or fills in a company's Word template while keeping its logo and header. Covers 14 document types (meeting minutes, decisions, invitations, weekly/monthly reports...), mail-merge from CSV, checking against the original notes, PDF export. | Python |
| [`excel-workbooks`](skills/excel-workbooks/) | Make Excel workbooks | Turns a raw list (CSV or Excel) into a workbook with real formulas, grouped summary tables and real charts. Includes two-period comparison, one-command repeat reports and eight ready-made report templates. | Python |
| [`slide-decks`](skills/slide-decks/) | Make slides | PowerPoint decks with short text that stays inside the frame, speaker notes, and support for a company's slide template. | Python |
| [`bulk-quotes`](skills/bulk-quotes/) | Bulk quotations | One Word file per customer from one template and one customer list. Money is calculated by code: line totals, VAT, grand total, amount in words. Industry templates, re-run only failed or new customers, per-customer checks. | Python |
| [`contract-review`](skills/contract-review/) | Contract review | Compares the version you sent with the version the customer edited to show additions, deletions and changes, then reviews risk across 8 groups of clauses. Not legal advice. Checklists for 6 contract types, three-way comparison, scanned contracts. | Python |
| [`prompt-library`](skills/prompt-library/) | Prompt library | A library of Vietnamese prompts for documents, figures, letters, meetings, sales, customer care and HR; how to hand work to an AI and a list of what not to give it. | Nothing extra |
| [`talk-writer`](skills/talk-writer/) | Write presentations | Writes talks, workshops and lectures with a toolbox of speaking techniques; has a scoring tool and exports a reading page. Can export slides as images and render a rehearsal video. | Python |
| [`mac-image-ocr`](skills/mac-image-ocr/) | Read text in images (Mac) | Reads text in photos, scans, invoices and price lists with the Mac's built-in text recognition (supports Vietnamese) and outputs plain text. Images are not sent online. | Mac, Apple's developer tools (swift) |

### Video

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`video-edit`](skills/video-edit/) | Edit short videos (compact) | From raw clips to a 9:16 vertical video: cut, join, on-screen text, captions, background music, colour grading, MP4 export for TikTok/Reels/Shorts; runs the whole seven-step chain with one command. Posting lives in `video-edit-and-post`. | ffmpeg, Python |
| [`video-edit-and-post`](skills/video-edit-and-post/) | Edit and post videos automatically | Drop in raw clips and the AI edits a 9:16 vertical video; after you review it and say "post it", the AI posts to YouTube Shorts, Facebook Reels and sends it to a Zalo group. Includes 7-day post scheduling and a file check before scheduling. | ffmpeg, Python, Playwright, platform accounts |
| [`video-transcribe`](skills/video-transcribe/) | Video transcription | Transcribes speech to text with timestamps for clips in a folder or a YouTube link; picks the better source between existing captions and speech recognition; catches "hallucinations" (the model inventing sentences over music). Queue for many clips that resumes after an interruption, re-check with a larger model. | Python, ffmpeg, Whisper (mlx on Mac or faster-whisper) |
| [`auto-subtitles`](skills/auto-subtitles/) | Add Vietnamese subtitles | Builds Vietnamese subtitles from the transcript and burns them into a 9:16 video (line breaks at the right rhythm, fonts with diacritics, TikTok/Reels safe zones) or exports an .srt file. Five subtitle styles (outline, box, colour background, shadow, karaoke) and keyword emphasis. | ffmpeg, Pillow, Python |
| [`video-color-grade`](skills/video-color-grade/) | Colour-grade video | Colour grading with ffmpeg in 4 presets (light, cinematic, strong, bright), brightens dark scenes without flicker, keeps skin tones; preview stills and a left/right comparison clip before exporting the full video. Never touches the original file. | ffmpeg |
| [`music-mix-under-voice`](skills/music-mix-under-voice/) | Mix music under the voice | Puts background music into a video at a level that does not drown the voice (loudness measured in LUFS, music lowered during speech) and checks the finished file for music overpowering the voice. | ffmpeg, Python, music files you have the rights to |
| [`voice-clone`](skills/voice-clone/) | Create a voice-over in your own voice | Generates narration from your own voice to dub a video sentence by sentence; fixing one sentence regenerates only that sentence; has a word-fix table for Vietnamese text that is read wrongly. Word-fix table in several formats, reads numbers, dates and money out as words. | Python, Apple Silicon Mac or Windows, a 10-15 second sample of your own voice |
| [`raw-clip-inspect`](skills/raw-clip-inspect/) | Inspect raw clips before editing | Measures blurry, shaky, dark, overexposed, lens-covered, too-short and silent clips; builds labelled contact sheets with second markers so the AI or you can quickly see which clips to drop and which are rotated wrongly. | ffmpeg, Python, Pillow |
| [`video-frame-reader`](skills/video-frame-reader/) | Read video frames | Takes at least one frame per second, measures scene cuts, camera moves, on-screen text (OCR) and whether a person is present; the AI describes each segment; outputs a label table. Used to "watch" a video in place of a person or to check quality. AI scene description for many videos in one command. | Python, ffmpeg, Claude API key or Claude plan |

### Video editing chain with automated checks (six skills that work together)

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`footage-manager`](skills/footage-manager/) | Manage raw clips | Scans a folder of clips, renames them by shooting time, builds the `so-source.csv` log, creates 540p preview copies, optional upload to Google Drive through rclone. | ffmpeg, Python |
| [`footage-analysis`](skills/footage-analysis/) | Analyse raw clips | Transcribes with word-level timestamps (catches "invented" sentences over wind or music), 1-frame-per-second contact sheets for the AI to view, analyses each segment and merges everything into one text file. | ffmpeg, Python, Whisper |
| [`narrated-video`](skills/narrated-video/) | Edit narrated video | Cuts by the transcribed sentences, phrase-by-phrase subtitles with keyword emphasis, cutaways, background music that ducks under speech, -14 LUFS; refuses to render until the text has been checked. | ffmpeg, Python, Whisper |
| [`caption-proofread`](skills/caption-proofread/) | Proofread text before editing | Re-listens to every sentence with a larger model, compares against the text that will be printed, lists codes, figures and unusual words to ask the user about; catches wrong Vietnamese syllables for text-card videos. | Python, Whisper |
| [`video-quality-check`](skills/video-quality-check/) | Check the finished video | Machine measurements (frozen frames, stutter, loudness, flashes, text safe zones) plus contact sheets; scores 0-10 per criterion and logs faults by second. | ffmpeg, Python |
| [`video-refine`](skills/video-refine/) | Fix a video until it passes | Fixes exactly the faulty spots in the plan, re-renders, re-checks, at most 3 rounds, with a log of each round. | ffmpeg, Python |

### Video pack v3 (Antigravity, Claude Code, Codex)

Two self-contained packs, each with its own installer (`cai-dat.py`), fonts and ten skills. They make 4 kinds of video, each in vertical 9:16 and horizontal 16:9, and save free-plan quota (scripts do the heavy work, the AI only fills in a small plan). Voice-over: record it yourself with a phone; your own voice generated with OmniVoice on a free Google Colab GPU (Google's official Colab command-line tool, easiest for beginners) or on your own computer; ready-made voice files such as `cau-01.wav`...; or Gemini (needs a Google AI Studio key from a project with no billing).

**One-line install (version 9, recommended)**: fetches its own Python 3.12 and ffmpeg into `~/.edit-ai`, needs no admin rights, installs for Antigravity only by default. Installer source is in [`install/`](install/).

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Vietnamese | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos-vi.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos-vi.ps1 \| iex` |
| English | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.ps1 \| iex` |

Manual install (the computer already has Python 3.10+ and ffmpeg):

| Folder | Language | Install |
|---|---|---|
| [`video-pack-v3-vi/`](video-pack-v3-vi/) | Vietnamese | `python3 video-pack-v3-vi/cai-dat.py --chi claude` (Windows: `py -3 video-pack-v3-vi\cai-dat.py --chi claude`; drop `--chi ...` to install for every assistant it finds) |
| [`video-pack-v3-en/`](video-pack-v3-en/) | English | `python3 video-pack-v3-en/cai-dat.py --only claude` |

Read the `README.md` in each folder for the ten skills and the workflow.

### Stickman 3D video skill (Antigravity, Claude Code, Codex)

One skill, two editions (Vietnamese, English): the AI writes the narration and one JSON script file, and the machine renders a vertical 1080x1920 stickman video in a 3D setting (classroom, park, supermarket, night camping, bedroom, office, kitchen, street) with voice, word-accurate subtitles and soft background music. It runs on your own computer with Chrome and ffmpeg: no credits, no watermark, no video sent anywhere.

**One-line install (version 1.3.1)**: fetches its own Python 3.12, libraries and ffmpeg into `~/.nguoi-que` (plus a private Chromium if the computer has neither Chrome nor Edge), needs no admin rights, installs for Antigravity only by default, and does NOT overwrite an existing skill of the same name (if it finds one it stops and prints a command so you can decide). Installer source is in [`install/`](install/). Version 1.1, 1.2 or 1.3 already on the computer: paste the same command again; an unedited 1.1, 1.2 or 1.3 skill is upgraded, on Windows too (the old copy is kept in `~/.nguoi-que/sao-luu-skill/`), a skill you edited by hand makes the installer stop and ask.

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Vietnamese | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d-vi.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d-vi.ps1 \| iex` |
| English | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d.ps1 \| iex` |

Manual install (the computer already has Python 3.10+ and ffmpeg):

| Folder | Language | Install |
|---|---|---|
| [`stickman-3d-pack-vi/`](stickman-3d-pack-vi/) | Vietnamese | `python3 stickman-3d-pack-vi/cai-dat.py --chi claude` (Windows: `py -3 stickman-3d-pack-vi\cai-dat.py --chi claude`; drop `--chi ...` to install for Antigravity) |
| [`stickman-3d-pack-en/`](stickman-3d-pack-en/) | English | `python3 stickman-3d-pack-en/cai-dat.py --only claude` |

**Tested so far (7 Dec 2026):** the `.sh` installers on an Apple-silicon Mac in a temporary home folder (fresh install, run again, upgrade from 1.1, stop on a hand-edited skill, a test render). The Windows `.ps1` installer ran for real on one Windows 11 Pro computer (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, Chrome installed): fresh install 28 s, run again 1 s, English edition 2 s, a 2-scene test render (13.7 s of video) took 77 s, each one run. Version 1.3 was tried again on that computer (temporary home folder, a fresh Chrome profile for every render): upgrade from 1.1 (Vietnamese and English) and from 1.2 without any override variable, exit code 0; a hand-edited skill still stops with exit code 3; 3 renders in a row all produced a video with 0 black frames in the first 60 frames, but in 2 of the 3 Chrome lost its WebGL context at the first frame and the machine reopened the browser by itself (1 and 6 times, the longest render took 209 s instead of about 87 s); in an earlier round 1 of 3 renders stopped with an ERROR (exit code 2, no video) before the waiting between reopenings was lengthened. Renders on Windows look the same but are not guaranteed to match byte for byte; on Mac three renders give the same file. The first 1.2 run found two problems, fixed in version 1.2: the `irm | iex` line now reports a result code through `$LASTEXITCODE`, and the "Computer:" line names Windows 11 correctly. Later measurement (7 Dec 2026, the version is still 1.3): the WebGL losses were only seen when running inside a scheduled task of the SYSTEM account (session 0). Same computer, same 2-scene test, 3 renders in a row: run in the desktop session of the logged-in user, 9 renders gave 0 losses, 73 to 83 s each; run in session 0, many renders lost it at the first frame and one stopped with an ERROR (exit code 2); Chrome flags tried in session 0 (n=6 each: default 2 of 6 renders with a loss, `--use-angle=d3d11` 5 of 6, `--disable-gpu-watchdog` 3 of 6, `--in-process-gpu` 5 of 6) did not reduce it, and drawing on the CPU is about 4 times slower. On Windows run from a terminal on the logged-in desktop, not from a service, a SYSTEM scheduled task or SSH (SSH was not measured separately; one Windows computer). Not tried: older Windows 10, PowerShell 7, a computer without `curl.exe` or `tar.exe`, a computer with only Edge or with neither Chrome nor Edge (the private Chromium path), OmniVoice/Gemini voices and whisper.cpp on Windows, an Intel Mac, the whole AI flow inside Antigravity.

Voice: recording your own voice is the safest option; OmniVoice is free but its model weights are CC-BY-NC (non-commercial only). Read the `README.md` in each folder.

### 3D video with code skill (Antigravity, Claude Code, Codex)

One skill, two editions (Vietnamese `video-3d-code-vi`, English `video-3d-code`): the AI writes the narration and one JSON script file, and the machine draws a real 3D scene with Three.js in a hidden Chrome on your computer: characters built from primitive shapes with joints (robot, block person, round animal), 16 actions, 10 facial expressions, a sunset living room and 8 other settings, and 5 styles picked with one word (low-poly, toon, clay, paper cut, hand-drawn). It renders a vertical 1080x1920 or landscape 1920x1080 MP4 with voice, word-accurate subtitles and synthesised music: no credits, no watermark, no video sent anywhere, and the picture is not an AI image.

**Project-level install (download, read, then run)**: everything stays in ONE folder you create (the skill in `.agents/skills/`, a private Python and ffmpeg in `.video-3d/`, an `AGENTS.md` with safety rules for the AI). Nothing is written to `~/.gemini`, `~/.claude` or `~/.codex`, no admin rights, and it never overwrites a same-named skill or an existing `AGENTS.md`. Installer source is in [`install/`](install/). Mac (Terminal), one line at a time:

```
mkdir video-3d && cd video-3d
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code.sh -o install-3d.sh
less install-3d.sh
bash install-3d.sh
```

Windows (PowerShell), one line at a time:

```
mkdir video-3d; cd video-3d
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code.ps1 -OutFile install-3d.ps1
notepad install-3d.ps1
powershell -ExecutionPolicy Bypass -File .\install-3d.ps1
```

For the Vietnamese edition use `video-3d-code-vi` in the two web addresses. After the install, open Antigravity, click Add Folder or New Project and pick the `video-3d` folder (the only manual click).

Manual install (the computer already has Python 3.10+ and ffmpeg): inside your project folder run `python3 <path>/video-3d-code-pack-en/install.py --in-project .` (Vietnamese edition: `video-3d-code-pack-vi/install.py --vao-du-an .`).

| Folder | Language |
|---|---|
| [`video-3d-code-pack-vi/`](video-3d-code-pack-vi/) | Vietnamese |
| [`video-3d-code-pack-en/`](video-3d-code-pack-en/) | English |

**Tested so far:** on one Mac M1 Pro: the 5 styles on a standard scene, landscape, an 8-scene story with Vietnamese and English voices, a 16-action demo; checks by numbers found 0 errors in the final renders (landscape alone has one jerk peak). The installer ran in a temporary home folder on the Mac (exit code 0, about 13 s) without touching the real skill folders. Style scores (toon 8.0, low-poly 7.5, paper cut 7.0, clay 6.5, hand-drawn 6.0 out of 10) were given by the AI itself on one scene (n=1), with no second reviewer. The Windows `.ps1` installer ran for real on a Windows 11 Pro computer (7 Dec 2026, temporary home folder, Windows PowerShell 5.1, GTX 1660 SUPER): version 1.0 installed from the web and upgraded to 1.1 with exit code 0 and no stray NOTE line; 3 test renders with a fresh Chrome profile each time, 0 black frames, the checker gives the same numbers as on Mac; in 2 of 9 renders (three rounds of three) Chrome lost its WebGL context (once in the middle, at second 1.77) and the machine reopened the browser by itself, the videos came out with the same md5 as the others (those runs were inside a scheduled task of the SYSTEM account, session 0). Version 1.1.1 was tried again on that computer: upgrade from 1.1 (Vietnamese and English) with exit code 0, a hand-edited skill stops it with exit code 3; the standard scene rendered 3 times in the desktop session of the logged-in user: 0 WebGL losses, 44 to 48 s each, 0 marks from the checker, two kinds of file (two identical, one differing by 177 bytes); all 7 sample scenes pass the checker with 0 marks and three scenes that are cut or touch the frame edge on purpose are still caught (6, 6, 6 marks); on Mac three renders give the same file. **Not tried:** older Windows 10, PowerShell 7; Antigravity has not run the whole flow (only single scripts and the installer); an Intel Mac; listening to the music and effects by ear. Voice: recording your own is the safest option; OmniVoice is free but its model weights are CC-BY-NC (non-commercial only). Three.js is MIT, the font Be Vietnam Pro is OFL.

### Video styles with code skill (Antigravity, Claude Code, Codex)

One skill, two editions (Vietnamese `video-styles-vi`, English `video-styles`): pick a topic and one of **16 named visual styles** (stick people in a 3D world, x-ray cutaway, whiteboard marker, blueprint, newsprint, picture book, shadow theatre, rubber-hose cartoon, comic list, voxel world, glossy objects, clay stop-motion, toy city, pixel retro, isometric infographic, flat essay). Each style ships a working sample scene that was rendered and checked, so the AI edits it instead of writing an app (little AI quota, the look matches). Voice, word-timed subtitles, synthesised music and a 1080x1920 or 1920x1080 MP4 come from one deterministic machine on your computer: no credits, no watermark, nothing locked, no need to like or comment. Project-level install (download, read, then run):

```
mkdir video-styles && cd video-styles
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles.sh -o install-styles.sh
less install-styles.sh
bash install-styles.sh
```
```
mkdir video-styles; cd video-styles
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles.ps1 -OutFile install-styles.ps1
notepad install-styles.ps1
powershell -ExecutionPolicy Bypass -File .\install-styles.ps1
```
For the Vietnamese edition use `video-styles-vi` in the two web addresses.

| Folder | Language |
|---|---|
| [`video-styles-pack-vi/`](video-styles-pack-vi/) | Vietnamese |
| [`video-styles-pack-en/`](video-styles-pack-en/) | English |

**Tested so far:** see the release notes (`RELEASE-NOTES.md`): install tried on an Apple-silicon Mac and a Windows 11 PC in throw-away home folders, 16 samples rendered and checked, scores are the AI's own (n=1). Measured with Antigravity and Gemini 4 Hydrogen Medium on a **Pro** account (not the free plan): 3 videos used 3 points of the weekly quota. **Not tried:** the free plan, Intel Mac, Linux, 8 GB computers.

### Blender 1 prompt (Claude Code, Antigravity)

Paste ONE prompt into Claude Code or Antigravity opened in an empty folder: the AI reads and runs the installer, which puts the **official Blender 5.3.1** (checked against Blender's own sha256 list), a private Python 3.12 with numpy, Pillow and OpenCV, ffmpeg and the `blender-1-prompt` skill inside that folder only (`.blender-ai/`, `.claude/skills/`, `.agents/skills/`). No admin password, nothing written to `~/.claude`, `~/.gemini` or `~/.codex`, no shell profile changes. The skill carries the seven traps of Blender 5.x scripting (silent Grease Pencil fill loss, lights on 2D layers, colour space, the new compositor API...), a one-Blender-at-a-time lock, 60-frame render chunks, contact sheets for the AI to look at, one-ffmpeg landscape + vertical MP4, and two working samples (2D Grease Pencil bird, 2.5D parallax from a painting). Apple-silicon Mac or 64-bit Windows 10/11; Blender 5.3 has no Intel Mac build. Start here: [`blender-1-prompt-en/`](blender-1-prompt-en/) (Vietnamese: [`blender-1-prompt-vi/`](blender-1-prompt-vi/)).

### Story cartoon video skill (Antigravity, Claude Code, Codex)

One skill, two editions (Vietnamese `story-cartoon-vi`, English `story-cartoon`): the AI writes the scene script and prints the image prompts, you create the images in ChatGPT and drop them in a folder, and the machine adds light motion (push in, pull out, pan, handheld shake), a voice-over, word-accurate subtitles and your own background music, then renders a vertical 1080x1920 MP4 (landscape 1920x1080 is possible too). The rendering runs on your computer: no Flow credits. The skill does not create images and bundles no images, voices or music; ChatGPT images showed no watermark when measured on 6 Dec 2026 (Google Flow and Gemini images in Vietnam carry a star watermark; the skill only reports a watermark, it never removes one). The terms for using ChatGPT images on a channel that earns money have not been read closely by the author: read the current terms yourself.

**One-line install**: fetches its own Python 3.12, libraries and ffmpeg into `~/.story-cartoon` (plus a private Chromium if the computer has neither Chrome nor Edge), no admin rights, installs for Antigravity only by default, never overwrites a same-named skill (it stops and prints a command so you can decide). Installer source is in [`install/`](install/).

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Vietnamese | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon-vi.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon-vi.ps1 \| iex` |
| English | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon.ps1 \| iex` |

Manual install (the computer already has Python 3.10+ and ffmpeg):

| Folder | Language | Install |
|---|---|---|
| [`story-cartoon-pack-vi/`](story-cartoon-pack-vi/) | Vietnamese | `python3 story-cartoon-pack-vi/cai-dat.py --chi claude` (Windows: `py -3 story-cartoon-pack-vi\cai-dat.py --chi claude`; drop `--chi ...` to install for Antigravity) |
| [`story-cartoon-pack-en/`](story-cartoon-pack-en/) | English | `python3 story-cartoon-pack-en/cai-dat.py --only claude` |

**Tested so far:** an 8-scene story video (47 s) rendered on a Mac M1 Pro (99.8 s) and on a Windows 11 computer (156 s; built with the scripts, set up by hand), one run each; the `.sh` installer ran in a temporary home folder on the Mac (fresh install, run again, stop on a hand-edited skill, replace, forced private Chromium path, a 3-scene test render). The Windows `.ps1` installer ran for real on a Windows 11 Pro computer (7 Dec 2026, temporary home folder, Windows PowerShell 5.1, GTX 1660 SUPER): version 1.0 installed from the web and upgraded to 1.1 with exit code 0; 3 test renders with a fresh Chrome profile each time, 0 black frames, 0 errors by the checks by numbers; brightness differs slightly between renders on that machine (two alternating kinds of result), cause not found. **Not tried:** older Windows 10, PowerShell 7; Antigravity has not run the whole flow; an Intel Mac; whisper.cpp on Windows; Gemini voices; the landscape frame with real 16:9 images. Voice: recording your own is the safest option; OmniVoice is free but its model weights are CC-BY-NC (non-commercial only). Music: a track from the YouTube Audio Library, read each track's conditions.

### SEO and websites

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`search-console-analysis`](skills/search-console-analysis/) | Google Search Console analysis | Pulls 16 months of Search Console data for your website, finds keywords at positions 4-20 that are close to the top, pages that lost rank, and estimates the traffic ceiling you could reach; outputs tables and an easy-to-read report. Weekly report, multi-site two-period comparison, Telegram delivery. | Python, your own Search Console access |
| [`keyword-volume`](skills/keyword-volume/) | Vietnamese keyword search volume | Gets real monthly search volume for Vietnamese keywords from Google Keyword Planner (Google Ads API or CSV download), merges variants without diacritics or with wrong diacritics so they are not double-counted, groups by intent. Handles several thousand keywords in batches, with a progress log. | Python, Google Ads account |
| [`page-speed-test`](skills/page-speed-test/) | Measure page speed | Measures LCP, CLS and TTFB for a list of pages on an emulated phone on slow 4G using real Chrome, takes the median of three runs, outputs a table. | Python, Playwright, Chrome |
| [`website-uptime`](skills/website-uptime/) | Website uptime watch | Every 5 minutes checks a few key pages like a real visitor; alerts on Telegram only after two failures in a row, and sends one message when the site is back. Watches several sites from one config file, with an HTML status page. | Python, Telegram bot, background scheduler |

### Data, AI and productivity

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`bulk-ai-classify`](skills/bulk-ai-classify/) | Bulk classification with AI | Classifies hundreds or thousands of rows (comments, customer questions, keywords, sentences to check against rules) with a small, cheap model: batching, thinking turned off, trying 20-30 samples against your own labels first, re-reading only the borderline cases. Includes a report and can resume after stopping midway. | Python, API key or Claude plan |
| [`ai-model-picker`](skills/ai-model-picker/) | Choose an AI model per task | How to choose a small, medium or large AI model for each kind of task; how to test 20 samples before handing over the whole batch; how to estimate cost. | Nothing extra |
| [`session-recall`](skills/session-recall/) | Recall old sessions | Finds old Claude Code sessions (commands, files, answers) by keyword, including typing without diacritics. The index stays on your machine only. | Python, Claude Code |
| [`safe-background-jobs`](skills/safe-background-jobs/) | Background jobs that do not hang | Rules and sample commands (Mac, Linux, Windows) for running heavy work in the background: hard time limits, detecting a stall by CPU use, queue locks, bounded wait loops. | Python 3.10+; on Mac also `perl` (built in), on Windows PowerShell |

### Images and browser

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`chatgpt-images`](skills/chatgpt-images/) | Bulk image generation with ChatGPT | Opens ChatGPT, sends image prompts one by one and downloads the images under the right names. May violate the terms of service; see the warning. | ChatGPT account, Playwright |
| [`chrome-control`](skills/chrome-control/) | Drive an open Chrome (Mac only) | Works in the Chrome you already have open: fills forms, downloads files, repeats a task many times. Mac only. | Mac, Chrome |
| [`kb-style-design`](skills/kb-style-design/) | Design images in a set style | Icons, banners, illustrations and landing pages in a drawing style written down as rules; adapts to your colours. | Best used with the bulk image skill (`chatgpt-images`) |
| [`image-bg-remove`](skills/image-bg-remove/) | Remove image background | Turns the white background of an AI-drawn image into a transparent PNG or WebP, trimmed tight and padded to a square; only removes white areas connected to the image edge, so white eyes and teeth inside are kept. | Python, Pillow, scipy |

### Practice material (not skills)

| Folder | Contents |
|---|---|
| [`practice-docs/sample-data/`](practice-docs/sample-data/) | A fake data folder for an interior-design company, deliberately messy (duplicate files, "FINAL-edit-2" files, invoice photos, complaint letters) for practising with the office skills. Open `00-BAT-DAU-O-DAY.txt` first. Every name, phone number, price and invoice is made up. |
| [`practice-docs/guide-sheet/`](practice-docs/guide-sheet/) | Five guide sheets (in Vietnamese): 13 ready-to-paste prompts, turning on the mode where the AI works on its own, tidy data, 7 days at 15 minutes a day, and moving up to level 3 and level 4. |

## Tutorials and related articles

Step-by-step articles on minhdigital.com that go with these skills. Each has an English edition and a Vietnamese edition.

| Topic | Related skills | Articles |
|---|---|---|
| Edit short videos with AI | [`video-pack-v3-en/`](video-pack-v3-en/) | [Edit videos free with Antigravity](https://minhdigital.com/en/posts/edit-videos-free-antigravity/) ([in Vietnamese](https://minhdigital.com/posts/edit-video-mien-phi-bang-antigravity/)); [Edit videos with AI for complete beginners](https://minhdigital.com/en/posts/edit-videos-with-ai-for-complete-beginners/) ([in Vietnamese](https://minhdigital.com/posts/dung-video-bang-ai-cho-nguoi-moi/)) |
| Your own voice for narration | [`voice-clone`](skills/voice-clone/) | [Clone your own voice for video narration](https://minhdigital.com/en/posts/clone-your-own-voice-for-video-narration/) ([in Vietnamese](https://minhdigital.com/posts/tao-giong-doc-cho-video-bang-giong-cua-minh/)) |
| 3D video with AI | [`video-3d-code-pack-en/`](video-3d-code-pack-en/) | [Make 3D animation with Claude and Blender](https://minhdigital.com/en/posts/make-3d-animation-with-claude-and-blender/) ([in Vietnamese](https://minhdigital.com/posts/lam-hoat-hinh-3d-bang-claude-va-blender/)); [Claude can do real 3D: five rungs of animated film](https://minhdigital.com/en/posts/claude-can-do-real-3d-animated-film-five-rungs/) ([in Vietnamese](https://minhdigital.com/posts/claude-lam-duoc-3d-5-nac-dung-phim-hoat-hinh/)) |
| Working with AI on files and moving up from chat | [`practice-docs/`](practice-docs/) and the office skills | [Let AI work on a copy of your folder](https://minhdigital.com/en/posts/let-ai-work-on-a-copy-of-your-folder/) ([in Vietnamese](https://minhdigital.com/posts/cho-ai-lam-viec-tren-ban-sao-thu-muc/)); [Level up your AI use](https://minhdigital.com/en/posts/level-up-your-ai-use/) ([in Vietnamese](https://minhdigital.com/posts/leo-trinh-su-dung-ai/)) |

## Changelog

- **25 Dec 2026, `video-transcribe` v5 and `auto-subtitles` v5**: (1) `video-transcribe` now finds the speech recogniser installed in the project `.venv` (mlx-whisper on Apple-silicon Macs; faster-whisper elsewhere, by re-running itself with the `.venv` Python), not only on PATH; (2) `auto-subtitles` chooses line and subtitle breaks by punctuation, pauses in the audio and a list of common Vietnamese compound words, so pairs like "công | việc" are no longer split; (3) the guides explain the difference between installing into a project (`.agents/skills`) and the global install done by `cai-dat.sh`. The faster-whisper `.venv` path and the new breaking code have not been run on Windows.
- **22 Dec 2026, new skill: Blender 1 prompt 1.0.0** (packs `blender-1-prompt-en|vi`; installers `install/blender-1-prompt*.sh|ps1`; releases `blender-1-prompt-v1.0.0`, `blender-1-prompt-vi-v1.0.0`). Project-level install of the official Blender 5.3.1 + private Python + ffmpeg + skill with the Blender 5.x traps; tried on an Apple-silicon Mac and two Windows PCs (numbers in the pack README).
- **17 Dec 2026, new skill: video styles with code 1.0.0** (packs `video-styles-pack-vi|en`; installers `install/video-styles*.sh|ps1`; releases `video-styles-v1.0.0`, `video-styles-vi-v1.0.0`). 16 named styles, each with a working sample scene; no lock, no like/comment needed. Scores are the AI's own rating (n=1).
- **8 Dec 2026, patch release: stickman 3D 1.3.1** (packs `stickman-3d-pack-vi|en`; new installers `install/stickman-3d*.sh|ps1`). 1.3.1: fix the big-head style drawing a second ring inside the head outline. The head outline was stroked along the path of the face shading, so every big-head character had a thick ring plus a second ring slightly inside it; it is now stroked along the head circle itself and the face shading is kept. Checked by rendering the same two stickman videos again: the pictures match the old ones except for the head (outline and the head's shadow on the floor), audio and length are unchanged, characters facing left are fixed too, and the old white stick figure (`plain_stick`) renders byte for byte the same. The installer upgrades an unedited 1.3 skill in place (the old copy is kept in `~/.nguoi-que/sao-luu-skill/`).
- **7 Dec 2026, patch release: 3D video with code 1.1.1** (packs `video-3d-code-pack-vi|en`; new installers `install/video-3d-code*.sh|ps1`). The way pictures are drawn is unchanged (same input, same MP4 on Mac). (1) The checker for a character cut by the frame edge and a subtitle covering the character raised false alarms, and the skill's own standard scene got 13 marks: 6 were real (a close-up cut the robot at the frame edge; the close-up was pulled back from 0.68 to 0.5 of the frame height) and 7 were false alarms (the character box is now computed from the real geometry, a character whose centre is outside the frame is skipped, an edge cut counts only when it lasts 1.5 s or more, a subtitle counts only over the head and body). Result: all 7 sample scenes pass the checker with 0 marks, three scenes that are cut or touch the edge on purpose are still caught (6, 6, 6 marks); a subtitle over the body or head is reported, one only over the feet is not (tested with prepared measurements); the limits come from a small number of cases. (2) Chrome losing WebGL on the Windows test computer: not a fault of the skill, only seen inside a scheduled task of the SYSTEM account (session 0); in the logged-in desktop session 0 losses in 9 stickman renders and 3 renders of this skill; Chrome flags and CPU drawing did not help, so the renderer is unchanged and the READMEs now say to run from a terminal on the logged-in desktop. (3) The installer upgrades from 1.1. Stickman stays at 1.3 (a note about the Windows session was added to its page and to this README).
- **7 Dec 2026, patch release: stickman 3D 1.3, story cartoon 1.1, 3D video with code 1.1** (packs `stickman-3d-pack-vi|en`, `story-cartoon-pack-vi|en`, `video-3d-code-pack-vi|en`; new installers in `install/`). Fixes after the three skills ran for real on Windows 11: (1) upgrading an unedited older skill no longer stops with exit code 3 on Windows (the folder fingerprint was sorted by `Path` objects, which Windows orders differently from Mac; it is now sorted by the POSIX path string, and the known old fingerprints still match on both systems); the story cartoon and 3D installers can now upgrade from 1.0 as well; (2) every renderer warms up before frame 0, checks each captured frame for a black or blank picture, captures it again (and a screenshot that errors), and if it is still bad prints an ERROR and exits with code 2 without writing a video; the stickman and 3D renderers also reopen Chrome when it loses its WebGL context (up to 8 times, waiting 6 to 30 s in between; before, the video could come out darker and still print DONE); (3) the 3D installer no longer prints the stray "NOTE: --nha" line in project mode, and the "Time" line of all three installers counts the last step; (4) 3D video with code: `qa.py` and `render.py` now report a character touching or cut off by the frame edge and a subtitle covering the character (before they reported 0 errors on such pictures). Same inputs still give the same MP4 on Mac (three skills, three renders each, same md5 before and after).
- **7 Dec 2026, two new skills and stickman 1.2**: (1) **3D video with code** (`video-3d-code-pack-vi/`, `video-3d-code-pack-en/`; skill `video-3d-code-vi` / `video-3d-code`), project-level install, Three.js 3D scenes, 5 styles; (2) **story cartoon video** (`story-cartoon-pack-vi/`, `story-cartoon-pack-en/`; skill `story-cartoon-vi` / `story-cartoon`), videos from ChatGPT images with voice, subtitles and music. The Windows `.ps1` installers of these two skills have not been run on a Windows computer, and Antigravity has not run their whole flow yet. (3) **Stickman 3D video skill version 1.2**: the Windows installer ran for real on Windows 11 (fresh install 28 s, a 13.7 s test video in 77 s) and two problems it found are fixed (the `irm | iex` line reports a result code through `$LASTEXITCODE`; the "Computer:" line names Windows 11); the installer now upgrades an unedited version 1.1 skill (old copy kept in `~/.nguoi-que/sao-luu-skill/`). The same two fixes are in the new installers. The story cartoon skill uses `~/.story-cartoon` as its private folder.
- **7 Dec 2026, English names everywhere**: every skill, bundle, installer folder, practice folder and minhdigital.com address was renamed to English (old addresses redirect with a 301). Skills are unchanged apart from their names. Table of old and new names in "Renamed on 07/12/2026" below; why `~/.nguoi-que` and `~/.edit-ai` keep their names is explained there too.
- **7 Dec 2026, stickman 3D video skill version 1.1 added** (`stickman-3d-pack-vi/`, `stickman-3d-pack-en/`): one skill for Antigravity, Claude Code and Codex. The AI writes the narration and one JSON script file, and the machine renders a vertical 1080x1920 video of a character with a big round head, coloured shirt and stick limbs, in 8 3D settings, with voice, word-accurate subtitles and background music, running on your own computer with Chrome and ffmpeg. One-line install (Mac `curl ... | bash`, Windows `irm ... | iex`) into `~/.nguoi-que`, no admin rights, does not overwrite a same-named skill. At that time the Windows installer had only been syntax-checked; later the same day it ran on Windows 11 and version 1.2 followed (see above). The OmniVoice voice is non-commercial only. (The skill is called `stickman-3d` in the English pack and `stickman-3d-vi` in the Vietnamese pack.)
- **14 Dec 2026, video pack v3 version 9 and GitHub-only downloads**: every download and install link on minhdigital.com now points to this repo (GitHub Releases for the zips, raw.githubusercontent.com for the installers); the voice-app installer moved to `voice-setup/`; the first video pack is kept in `legacy/`; see [DOWNLOADS.md](DOWNLOADS.md).
- **4 Dec 2026, video pack v3 version 8**: a second video in the same project no longer picks up the previous video's voice (changed sentences are moved to `giong/cu-<time>/` and regenerated, each sentence keeps one copy matched to its text in `giong/theo-loi/`, and if the right voice is missing it stops and says so); the Flow prompts drop the "9:16" text (Flow had drawn it onto the picture); the Flow watermark is now stated plainly (it still appears on the Pro plan, only the Ultra 20x plan has none); automatic host: setting `"bo"` inserts that pack's product scenes by itself, and still-image mode only uses the newest character image.
- **3 Dec 2026, video pack v3 version 7**: the Google Flow prompts for the virtual host (types 3 and 4) keep the mouth closed more firmly (silent throughout the clip, lips lightly closed, no speaking, no opening the mouth); Colab sign-in no longer waits for a code typed into the AI's terminal window: the AI only prints a link and the user pastes the code into the chat; to type the code in Terminal/PowerShell yourself, add `--hoi-ma` (`--ask-code` in the English pack).
- **2 Dec 2026, video pack v3 version 6**: install with exactly one line (Mac `curl ... | bash`, Windows `irm ... | iex`), fetches Python 3.12 (through uv) and static ffmpeg 9.1 (sha256 checked) into `~/.edit-ai`, no admin rights, safe to run again; every script uses the ffmpeg in `~/.edit-ai/bin` first; adds the OmniVoice voice on a free Colab GPU through Google's official Colab command-line tool (`--che-do colab`) and use of ready-made voice files (`--che-do co-san`).
- **1 Dec 2026, video pack v3 version 5** (`video-pack-v3-vi/`, `video-pack-v3-en/`): fixes three repeated faults seen in real runs and teaches the checker to catch all three.
  - A stray `*` on on-screen text (like "RUN SLOWLY*,"): text is now split by its own symbol reader, the markdown the AI tends to let through (`**bold**`, `_italic_`, `` `code` ``, `#`) is cleaned out of every printed text; the video check has item C5, which checks the text the machine actually draws.
  - Clips from the wrong topic (a running clip slipping into a sofa video): clips belong to a "set", each video declares `"bo"`, and the machine refuses clips outside the set; video check item C7.
  - Repeated shots (the same piece of a clip used twice close together): keeps at least 2 seconds apart within the source clip and reports an error when the clip runs out instead of looping silently; video check items C8 (from scene data) and C9 (by comparing real pictures).
  - White text over a bright background is hard to read: a dark band is now drawn behind the text when the picture behind it is bright; video check item C6 measures contrast from 3:1.
  - The video check now has 18 items (13 before). Downloadable zip: `-v5.zip`. Details are in the "Thay đổi" (Changes) section of each pack's `README.md`.
- **1 Dec 2026, version 4**: voice-over has three options (record it yourself, OmniVoice, Gemini), the computer-generated voice is dropped; fixes the loudness level when the voice has high peaks.
- **30 Nov 2026**: every skill is free, the full editions are merged into one single edition, and video pack v3 is added.

## Renamed on 07/12/2026: old to new

On 07/12/2026 every public folder, skill and web address got an English name, so the repo and minhdigital.com read the same way for English-speaking users. Nothing was removed: the content of each skill is unchanged except that the skill name and the cross-references to other skills now use the new name.

Folders and installers:

| Old | New |
|---|---|
| `bo-video-v3-vi` | `video-pack-v3-vi` |
| `bo-video-v3-en` | `video-pack-v3-en` |
| `bo-nguoi-que-vi` | `stickman-3d-pack-vi` |
| `bo-nguoi-que-en` | `stickman-3d-pack-en` |
| `cai/` | `install/` |
| `cai/dung-video.sh, .ps1` | `install/edit-videos-vi.sh, .ps1` |
| `cai/nguoi-que-3d.sh, .ps1` | `install/stickman-3d-vi.sh, .ps1` |
| `tai-lieu-tap/` | `practice-docs/` |
| `tai-lieu-tap/du-lieu-thu/` | `practice-docs/sample-data/` |
| `tai-lieu-tap/to-huong-dan/` | `practice-docs/guide-sheet/` |
| `colab/omnivoice-tao-giong.ipynb` | `colab/omnivoice-voice-clone-vi.ipynb` |

Skills (the `name:` in each `SKILL.md` was changed together with the folder; skills in the Vietnamese pack end in `-vi`, the English pack's skills already had English names):

| Old skill folder and `name:` | New |
|---|---|
| `skills/chon-model-ai-cho-tung-viec` | `skills/ai-model-picker` |
| `skills/them-phu-de-tu-dong` | `skills/auto-subtitles` |
| `skills/phan-loai-hang-loat-bang-ai` | `skills/bulk-ai-classify` |
| `skills/bao-gia-hang-loat` | `skills/bulk-quotes` |
| `skills/soat-chu` | `skills/caption-proofread` |
| `skills/anh-chatgpt` | `skills/chatgpt-images` |
| `skills/dieu-khien-chrome` | `skills/chrome-control` |
| `skills/soat-hop-dong` | `skills/contract-review` |
| `skills/lam-excel` | `skills/excel-workbooks` |
| `skills/phan-tich-source` | `skills/footage-analysis` |
| `skills/quan-ly-source` | `skills/footage-manager` |
| `skills/tach-nen-anh` | `skills/image-bg-remove` |
| `skills/thiet-ke-kb` | `skills/kb-style-design` |
| `skills/lay-luot-tim-tu-khoa` | `skills/keyword-volume` |
| `skills/doc-chu-trong-anh-mac` | `skills/mac-image-ocr` |
| `skills/tron-nhac-nen-vua-giong` | `skills/music-mix-under-voice` |
| `skills/dung-tuong-thuat` | `skills/narrated-video` |
| `skills/do-toc-do-trang-web` | `skills/page-speed-test` |
| `skills/cau-lenh-mau` | `skills/prompt-library` |
| `skills/soi-clip-quay-tho` | `skills/raw-clip-inspect` |
| `skills/chay-viec-nen-khong-treo` | `skills/safe-background-jobs` |
| `skills/phan-tich-search-console` | `skills/search-console-analysis` |
| `skills/nho-lai-phien-cu` | `skills/session-recall` |
| `skills/lam-slide` | `skills/slide-decks` |
| `skills/soan-bai-noi` | `skills/talk-writer` |
| `skills/chinh-mau-video` | `skills/video-color-grade` |
| `skills/dung-video` | `skills/video-edit` |
| `skills/dung-dang-video` | `skills/video-edit-and-post` |
| `skills/doc-khung-hinh-video` | `skills/video-frame-reader` |
| `skills/soat-video` | `skills/video-quality-check` |
| `skills/tinh-chinh` | `skills/video-refine` |
| `skills/boc-loi-video` | `skills/video-transcribe` |
| `skills/tao-giong-clone` | `skills/voice-clone` |
| `skills/canh-website-song` | `skills/website-uptime` |
| `skills/lam-word` | `skills/word-docs` |
| `video-pack-v3-vi/skills/dung-video-antigravity` | `video-pack-v3-vi/skills/edit-videos-with-antigravity-vi` |
| `video-pack-v3-vi/skills/quan-ly-clip` | `video-pack-v3-vi/skills/manage-source-vi` |
| `video-pack-v3-vi/skills/doc-clip-tiet-kiem` | `video-pack-v3-vi/skills/analyse-source-vi` |
| `video-pack-v3-vi/skills/dung-video-the-chu` | `video-pack-v3-vi/skills/text-cards-vi` |
| `video-pack-v3-vi/skills/dung-video-long-tieng` | `video-pack-v3-vi/skills/voiceover-vi` |
| `video-pack-v3-vi/skills/dung-video-kol-ao` | `video-pack-v3-vi/skills/virtual-host-vi` |
| `video-pack-v3-vi/skills/dung-video-kol-tu-dong` | `video-pack-v3-vi/skills/auto-host-vi` |
| `video-pack-v3-vi/skills/soat-chu-tren-hinh` | `video-pack-v3-vi/skills/check-text-vi` |
| `video-pack-v3-vi/skills/soat-video-thanh-pham` | `video-pack-v3-vi/skills/check-video-vi` |
| `video-pack-v3-vi/skills/sua-video-mot-vong` | `video-pack-v3-vi/skills/fix-video-vi` |
| `bo-nguoi-que-vi/skills/nguoi-que-3d` | `stickman-3d-pack-vi/skills/stickman-3d-vi` |

Web addresses:

| Old URL | New URL |
|---|---|
| `https://minhdigital.com/cai/...` | `https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/...` |
| `https://minhdigital.com/qua/<old-name>/` | `https://minhdigital.com/gifts/<new-name>/` (English pages: `/en/gifts/...`) |
| `https://minhdigital.com/wp-content/uploads/qua/le/<old-name>-vN.zip` | `https://minhdigital.com/wp-content/uploads/gifts/<new-name>-vN.zip` |

Every old URL answers with a permanent redirect (301) to the new one, so saved links keep working.

**If you already installed a skill under its old name:** the installers and `cai-dat.py` never touch or delete it. They install the new name next to it and print one line saying the old copy still exists (old name, new name, folder). Delete the old folder yourself when you no longer need it.

**Folders on your own computer keep their old names on purpose.** `~/.nguoi-que` (stickman 3D tools, Python, ffmpeg) and `~/.edit-ai` (video pack tools, saved settings and skill backups) are working folders already filled with files of people who installed earlier. Renaming them would make a re-install download everything again and could break a project in progress, so they stay as they are. They are not part of any address and nothing links to them.

**Not renamed (still Vietnamese on purpose):** file and folder names inside skills (`vi-du/`, `kich-ban.json`, `cai-dat.*` and similar), because scripts and instructions refer to them by name; file names inside `practice-docs/`, which are the made-up office files themselves; the `cai-dat.py`, `cai-dat.sh`, `cai-dat.ps1` and `GIAY-PHEP.txt` files in the packs.

## Ground rules

- **Check the AI's output**: money, dates, people's names and contract terms must always be checked against the source. The contract review is not legal advice and does not replace a lawyer.
- **Do not give the AI** real customer data, passwords, keys or confidential documents. Try it on fake data first.
- **Skills that drive web interfaces** (ChatGPT, Zalo, Facebook, Chrome) may violate a service's terms and can get an account locked; do not use them in bulk on social media accounts.
- **Skills that download or transcribe video**: use only your own videos or ones you have permission for. **Voice-cloning skills**: clone only your own voice or the voice of someone who has agreed in writing.
- **Skills that call a paid API** estimate the cost before running; read that number.

## Contributing and contact

Found a bug or have a suggestion: open an issue on GitHub, or get in touch through [minhdigital.com](https://minhdigital.com).

## License

Use and modify for your own work, no resale; see [LICENSE](LICENSE) (the English text is the governing version; Vietnamese translation in [LICENSE.vi.md](LICENSE.vi.md)). Copyright belongs to the author, Quang Minh, minhdigital.com.
