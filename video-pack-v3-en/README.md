# Video skill pack v3 (Antigravity and Claude Code)

This pack helps a beginner make **4 kinds of video**, each exported in **vertical 9:16** and **horizontal 16:9**:

1. Running clip: yellow text cards + music over running shots.
2. Interior video with a voice-over: product shots + spoken lines + captions.
3. Interior video with a virtual host: like type 2, plus 3 short host clips made in Google Flow.
4. Automated virtual host: one topic line in, the machine does the rest (it stops once so you can make the clips in Flow).

How it **saves quota** on the free plan: **scripts do the heavy work** (cutting, joining, drawing text, mixing music, measuring -14 LUFS loudness); the AI only looks at a few sparse contact sheets and fills in a small plan file. Works on Mac and Windows, with Antigravity, Claude Code or Codex.

## Install: paste exactly ONE line (version 9)

No need to install Python or ffmpeg first, no computer password. The line puts everything into **one private folder `~/.edit-ai`** (Windows: `C:\Users\<your name>\.edit-ai`), leaves the computer's own Python and ffmpeg alone and edits no configuration file. By default it installs the skills for **Antigravity** only.

**Mac**: open the **Terminal** app (Command + Space, type Terminal, Enter), paste this line and press Enter:
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.sh | bash
```
**Windows**: press the Windows key, type **PowerShell**, open it (no "Run as administrator" needed), paste this line and press Enter:
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.ps1 | iex
```

Read the script before you run it (open that same link in a browser to see all of it). It does 6 stages and prints each one:
1. Download this skill pack (zip), check its sha256.
2. Download **uv** (Astral's Python tool, version 0.13.8, from its official GitHub releases), check sha256.
3. uv fetches a **private Python 3.12** (the official python-build-standalone builds, checked by uv) + a private environment + **Pillow**.
4. Download static **ffmpeg + ffprobe 9.1**, check sha256: Mac from [ffmpeg.martin-riedl.de](https://ffmpeg.martin-riedl.de) (Apple silicon and Intel, signed builds); Windows the "essentials" build of [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) (the copy kept on GitHub GyanD/codexffmpeg). Both are sources ffmpeg.org lists or links to. The sha256 codes are written in the script; a download that differs by one byte stops the install.
5. Final check (test-runs ffmpeg and Python).
6. Copy the 10 skills for Antigravity, then print **INSTALL COMPLETE**, the list of skills and "Quit Antigravity (Command + Q) and open it again".

**Measured on 2 Dec 2026** (home fibre, simulated clean machine): Apple-silicon Mac about 15-20 s, about 100 MB downloaded, about 270 MB on disk; the Intel-Mac branch about 45 s, about 110 MB; 64-bit Windows 10 about 35 s, about 155 MB downloaded (the Windows ffmpeg is bigger), about 350 MB on disk. A slower connection takes proportionally longer (e.g. 10 Mbps: about 2-3 minutes).

**Safe to run again**: paste the same line any time (reinstall, repair, the network dropped half way). Nothing already there is downloaded again; skills already at this version are left as they are. **It never overwrites a same-named skill of another version**: it stops, copies nothing, lists them and prints the line to replace them if you want (when replaced, the old copy is kept in `~/.edit-ai/sao-luu-skill/`) (Mac: `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.sh | EDIT_AI_THAY=1 bash`; Windows: `$env:EDIT_AI_THAY="1"; irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.ps1 | iex`).

For another assistant: on Mac add `EDIT_AI_CHI=claude` (or `codex`, `antigravity,claude`) right before the word `bash`; on Windows run `$env:EDIT_AI_CHI="claude"` before the `irm` line.

**Uninstall**: delete the folder `~/.edit-ai` and the skill folders printed during the install (`~/.gemini/config/skills/<skill name>`...).

When it is done, **quit Antigravity completely and open it again**, then tell the AI: "Use the edit-videos-with-antigravity skill to help me get started".

### The manual way (if you prefer not to use the line above)

Your computer must already have Python 3.10 or newer and ffmpeg (you install them yourself). The Mac's built-in `python3` is 3.9, too old.

Mac:
```
cd ~/Downloads && curl -fsSLO https://github.com/qminhhp/minhdigital-skills/releases/download/edit-videos-with-antigravity-v9/edit-videos-with-antigravity-v9.zip && unzip -oq edit-videos-with-antigravity-v9.zip && python3 edit-videos-with-antigravity/cai-dat.py --only antigravity
```
Windows (PowerShell):
```
cd $HOME\Downloads; iwr https://github.com/qminhhp/minhdigital-skills/releases/download/edit-videos-with-antigravity-v9/edit-videos-with-antigravity-v9.zip -OutFile edit-videos-with-antigravity-v9.zip; Expand-Archive -Force edit-videos-with-antigravity-v9.zip .; py -3 edit-videos-with-antigravity\cai-dat.py --only antigravity
```
Drop `--only antigravity` to install for every assistant found (Antigravity, Claude Code, Codex); `--only claude` or `--only codex` picks one. A same-named skill of another version makes the installer stop and ask: replace (`--replace`), one assistant only (`--only ...`), or another folder (`--dest FOLDER`). Other options: `--home FOLDER` (where the private Python environment and the font go, default `~/.edit-ai`; if you change it, set `EDIT_AI_HOME` to match), `--copy-only`, `--check-only`, `--install-ffmpeg` (Windows: download ffmpeg for your user only).

## What your computer needs
- With the one-line install: internet, about 1.5 GB free disk (Mac) or 2 GB (Windows), macOS 11 or newer or 64-bit Windows 10/11.
- The skills' scripts use the private Python (`~/.edit-ai/venv`) and the private ffmpeg (`~/.edit-ai/bin`) first, then whatever the computer has.
- The machine places text away from faces if you also install OpenCV (optional): Mac `~/.edit-ai/venv/bin/python -m pip install opencv-python-headless`; Windows `~\.edit-ai\venv\Scripts\python.exe -m pip install opencv-python-headless`. Without it text goes to fixed places.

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
- **Host clips (types 3, 4) are made in Google Flow, by you.** The free plan gives about 50 credits a day (about 5 clips) and in Vietnam the clips carry a small watermark (the Pro plan too; Flow help names only the Ultra 20x plan as unmarked). Never let software or an AI click Flow for you. There is a 0-cost mode with a moving still picture (not a real person speaking).
- **Voice** (suggested order): (1) **record it yourself** with a phone, the most real; (2) **Google Colab**: your own voice made with OmniVoice on Google's free T4 GPU, easiest for beginners (sign in to Gmail once with a link + code; measured 3 Dec: 7 sentences in about 7 minutes, mostly waiting for Google to hand out a GPU, the voice itself 15 s; the voice sample and the lines are sent to the Colab VM of your account; the free GPU has a daily limit Google does not publish; one session per account at a time, never make extra accounts to get around it); (3) **ready-made**: `cau-01.wav`... files you already have (for example made with the Colab notebook in the browser), only checked and levelled; (4) **OmniVoice on the computer**: free, no data leaves the computer, about 7 GB to download the first time, slow on a CPU-only machine; (5) **Gemini** in Google AI Studio, free only while the key's project has NO billing account (link one and you are charged from the first call), about 10 requests a day per model, and Google may use the text you send to improve its products, so send nothing private.
- **Permissions**: Antigravity shows a permission box when it runs a command. Click "Allow this time". The pack never tells you to turn permission prompts off and never uses a flag that skips permissions.
- The pack ships no music and no clips. Use only clips, photos and music you have the right to use.
- Google's prices and limits were read on 30 Nov 2026 and may change.

## What changed

**Version 9 (14 Dec 2026): every download and install link now points to GitHub.**
- The install commands, the zip and the voice-app installer (`voice-setup/`) come from github.com/qminhhp/minhdigital-skills, so a browser, an antivirus or an AI agent no longer has to trust an unfamiliar domain. The skills themselves are unchanged.

**Version 8 (4 Dec 2026): no more mixed-up voices between videos, cleaner Flow prompts.**
- **The right voice for each video**: making a second video in the same project with different lines used to keep the previous video's `cau-01.wav`... and build with the wrong voice. Now any line whose text changed has its old file moved to an old folder (not deleted) and made again; every line also keeps a copy named by its text, so an old video can be rebuilt with its own voice; if the right voice is missing the build stops and says so.
- **Flow prompts** no longer contain "9:16" (Flow used to draw it at the top of the picture); you still pick the frame shape in Flow.
- **Flow watermark** stated plainly: in Vietnam the Pro plan has the small watermark too; Flow help names only the Ultra 20x plan as unmarked.
- **Auto-host (type 4)**: setting `"set"` (the product clip set) inserts shots of that set every third line by itself; still-image mode uses only the newest character image in `host/` and skips check images (it used to mix in the check grid and another video's character).

**Version 7 (3 Dec 2026): the virtual host keeps her mouth closed more reliably; a smoother Colab sign-in.**
- The Flow prompt for the virtual host (types 3, 4) is clearer: she stays silent the whole clip, lips gently closed in a soft smile, never talks and never opens her mouth (the old prompt sometimes gave a host moving her lips).
- The Colab sign-in no longer sits waiting for a code in the AI's terminal (in Antigravity the command used to hang and the code pasted into the chat stayed queued). When the AI runs the sign-in it only prints the link; you paste the code into the chat. To type the code yourself in Terminal/PowerShell, add `--ask-code`.

**Version 6 (2 Dec 2026): install with exactly one line, plus a voice made on Google Colab.**
- **One line** (Mac Terminal or Windows PowerShell) brings a private Python 3.12, a private ffmpeg (sha256-checked) and Pillow into `~/.edit-ai`, with no admin rights, without touching the computer's Python/ffmpeg and without editing any configuration file. Safe to run again and again: nothing already there is downloaded again, skills of the same version are left as they are, same-named skills of another version make it stop and ask.
- Every script uses ffmpeg/ffprobe from `~/.edit-ai/bin` first, then the computer's. The skills run scripts with the private Python `~/.edit-ai/venv` (the Mac's built-in Python 3.9 is too old).
- **Voice on Google Colab** (`--mode colab`): OmniVoice runs on a free T4 GPU through Google's official Colab command-line tool; the AI gives you a sign-in link, you paste the code into the chat; the VM stops by itself when done or on an error.
- **Ready-made voice** (`--mode ready`): uses the `cau-01.wav`... files already in `voice/` (for example made with the Colab notebook), no new voice is made.

**Version 5 (1 Dec 2026): three repeated faults seen in real runs are fixed, and the checker now catches all three.**
- **A stray `*` on the burned-in text** (for example "RUN SLOWLY*,"): the closing `*` right before punctuation (`*slowly*,`) was treated as part of the word by the text drawer. Text is now split by its own mark reader, and every piece of markdown an AI tends to leave in (`**bold**`, `_italic_`, `` `code` ``, `#`, bullets, a lone `*`) is cleaned out of every burned-in text and voice line; a plan with stray symbols gets a NOTE. Check-video has a new **C5**: it checks the text the machine REALLY drew (a video built by an older version is tested with the old drawing rule and reported).
- **Off-topic clips** (a running clip slipping into a sofa video because they shared `source/`): clips now have a **set** (name prefix, or a sub-folder of `raw-clips/`, `set` column in the log), each video declares `"set"` in the plan, and the machine refuses clips from outside the set (allow with `"allow-other-set": true`). `draft` takes `--set` and never mixes several sets. Check-video **C7**.
- **Repeated shots** (the same piece of a clip used twice, even less than 2 s apart in the source clip: a slow pan looks identical): the plan check and `draft` keep at least 2 s between two uses of one clip; out of unused footage it reports an error instead of repeating silently (allow with `"allow-repeat": true`). Check-video **C8** (from the scene data) and **C9** (compares the real pictures, so it also catches the same footage under two file names).
- **White text over a white background is hard to read**: the machine measures the brightness behind each piece of text and draws a rounded dark band behind it on a bright picture. Check-video **C6** measures the contrast (at least 3:1) on the finished video.
- Check-video now has 18 checks (13 before).

## Content rules of the sample videos
No company, customer or employee names; no logos. Interior videos: no prices, %, "free", installments, feng shui, altar furniture (turn on with `"rules": ["noi-that"]`). Virtual host: never points at the camera, modest clothing, no "AI" text on screen. You can add your own rules in `content-rules.txt`.

## Tutorials
- [Edit videos free with Antigravity](https://minhdigital.com/en/posts/edit-videos-free-antigravity/) ([in Vietnamese](https://minhdigital.com/posts/edit-video-mien-phi-bang-antigravity/))
- [Edit videos with AI for complete beginners](https://minhdigital.com/en/posts/edit-videos-with-ai-for-complete-beginners/) ([in Vietnamese](https://minhdigital.com/posts/dung-video-bang-ai-cho-nguoi-moi/))

## Licence
See `GIAY-PHEP.txt`: free to use, may not be resold. The Be Vietnam Pro font is under the OFL licence (`font/OFL.txt`).
