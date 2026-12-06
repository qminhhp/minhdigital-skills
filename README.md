Tiếng Việt: [README.vi.md](README.vi.md)

# minhdigital-skills

A set of skills for AI coding agents (Claude Code, Antigravity, Codex, and any agent that reads `SKILL.md`): office work, short-form video, SEO and websites, and AI-assisted data work. Each skill is a self-contained folder: one `SKILL.md` with instructions for the AI, plus Python scripts and fake sample data where needed.

**Language note:** most skills were written for Vietnamese users, so their `SKILL.md` instructions, prompts and output are in Vietnamese. The two video packs have full English editions: `bo-video-v3-en/` (video pack v3) and `bo-nguoi-que-en/` (stickman 3D video skill). The Vietnamese editions are `bo-video-v3-vi/` and `bo-nguoi-que-vi/`. The skill descriptions in this README are in English.

This repo is compiled by Quang Minh (minhdigital.com) from work done for real, then cleaned up for sharing. Every skill is free, a single complete edition with all features. Use them for your own work; no resale (see LICENSE).

## What is in this repo

- `skills/<name>/SKILL.md`: instructions for the AI (when to use it, steps, hard rules, notes), following the Agent Skills format.
- `skills/<name>/scripts/`: Python scripts that run on Python 3.10 or later. Any command that only runs on a Mac is marked "Mac only".
- `skills/<name>/vi-du/`: made-up sample data for trying a skill before using real data.
- `tai-lieu-tap/`: practice material, not skills (see below).

Each `SKILL.md` has a **Lưu ý** (Notes) section that states what has been run for real, what has not been tried, and the warnings (terms of service, copyright, privacy).

## Install a skill

### Into Claude Code

Copy the skill folder into `~/.claude/skills/` (for every project) or `.claude/skills/` inside a project (that project only), then reopen Claude Code.

Mac or Linux:
```bash
git clone https://github.com/qminhhp/minhdigital-skills.git
mkdir -p ~/.claude/skills
cp -R minhdigital-skills/skills/lam-word ~/.claude/skills/
```

Windows (PowerShell):
```powershell
git clone https://github.com/qminhhp/minhdigital-skills.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse minhdigital-skills\skills\lam-word "$env:USERPROFILE\.claude\skills\"
```

To install everything, copy every subfolder of `skills/`. Some skills call other skills (for example `thiet-ke-kb` uses `anh-chatgpt`), so keep them side by side in the same skills folder.

After copying, tell the AI what you want in plain language, for example "Draft an official letter to a partner about postponing the delivery date" (in Vietnamese for most skills). The AI loads the matching skill by itself.

### Into another agent

Any agent that reads `SKILL.md` (frontmatter with `name` and `description`, body is the instructions) can use these skills: copy the skill folder into that agent's skills folder (check the agent's documentation; for example Codex uses `~/.codex/skills/`), or point the agent at the path of the `SKILL.md` file and tell it "follow this skill". The scripts are plain Python, callable from the command line, and do not depend on any particular agent.

### Requirements

- Python 3.10 or later (`python3` on Mac, `python` or `py -3` on Windows).
- Libraries and tools per skill (the "Needs" column in the tables and the "Cài đặt" (Install) section of each `SKILL.md`): for example `pip install python-docx openpyxl python-pptx`, `ffmpeg`, `playwright`.

## Skill list

Skill folder names are in Vietnamese and are kept as they are, because they are the folder names you copy. The "Name" column gives the English name.

### Office

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`lam-word`](skills/lam-word/) | Make Word documents | Drafts official letters, proposals and long reports with a table of contents and tables, or fills in a company's Word template while keeping its logo and header. Covers 14 document types (meeting minutes, decisions, invitations, weekly/monthly reports...), mail-merge from CSV, checking against the original notes, PDF export. | Python |
| [`lam-excel`](skills/lam-excel/) | Make Excel workbooks | Turns a raw list (CSV or Excel) into a workbook with real formulas, grouped summary tables and real charts. Includes two-period comparison, one-command repeat reports and eight ready-made report templates. | Python |
| [`lam-slide`](skills/lam-slide/) | Make slides | PowerPoint decks with short text that stays inside the frame, speaker notes, and support for a company's slide template. | Python |
| [`bao-gia-hang-loat`](skills/bao-gia-hang-loat/) | Bulk quotations | One Word file per customer from one template and one customer list. Money is calculated by code: line totals, VAT, grand total, amount in words. Industry templates, re-run only failed or new customers, per-customer checks. | Python |
| [`soat-hop-dong`](skills/soat-hop-dong/) | Contract review | Compares the version you sent with the version the customer edited to show additions, deletions and changes, then reviews risk across 8 groups of clauses. Not legal advice. Checklists for 6 contract types, three-way comparison, scanned contracts. | Python |
| [`cau-lenh-mau`](skills/cau-lenh-mau/) | Prompt library | A library of Vietnamese prompts for documents, figures, letters, meetings, sales, customer care and HR; how to hand work to an AI and a list of what not to give it. | Nothing extra |
| [`soan-bai-noi`](skills/soan-bai-noi/) | Write presentations | Writes talks, workshops and lectures with a toolbox of speaking techniques; has a scoring tool and exports a reading page. Can export slides as images and render a rehearsal video. | Python |
| [`doc-chu-trong-anh-mac`](skills/doc-chu-trong-anh-mac/) | Read text in images (Mac) | Reads text in photos, scans, invoices and price lists with the Mac's built-in text recognition (supports Vietnamese) and outputs plain text. Images are not sent online. | Mac, Apple's developer tools (swift) |

### Video

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`dung-video`](skills/dung-video/) | Edit short videos (compact) | From raw clips to a 9:16 vertical video: cut, join, on-screen text, captions, background music, colour grading, MP4 export for TikTok/Reels/Shorts; runs the whole seven-step chain with one command. Posting lives in `dung-dang-video`. | ffmpeg, Python |
| [`dung-dang-video`](skills/dung-dang-video/) | Edit and post videos automatically | Drop in raw clips and the AI edits a 9:16 vertical video; after you review it and say "post it", the AI posts to YouTube Shorts, Facebook Reels and sends it to a Zalo group. Includes 7-day post scheduling and a file check before scheduling. | ffmpeg, Python, Playwright, platform accounts |
| [`boc-loi-video`](skills/boc-loi-video/) | Video transcription | Transcribes speech to text with timestamps for clips in a folder or a YouTube link; picks the better source between existing captions and speech recognition; catches "hallucinations" (the model inventing sentences over music). Queue for many clips that resumes after an interruption, re-check with a larger model. | Python, ffmpeg, Whisper (mlx on Mac or faster-whisper) |
| [`them-phu-de-tu-dong`](skills/them-phu-de-tu-dong/) | Add Vietnamese subtitles | Builds Vietnamese subtitles from the transcript and burns them into a 9:16 video (line breaks at the right rhythm, fonts with diacritics, TikTok/Reels safe zones) or exports an .srt file. Five subtitle styles (outline, box, colour background, shadow, karaoke) and keyword emphasis. | ffmpeg, Pillow, Python |
| [`chinh-mau-video`](skills/chinh-mau-video/) | Colour-grade video | Colour grading with ffmpeg in 4 presets (light, cinematic, strong, bright), brightens dark scenes without flicker, keeps skin tones; preview stills and a left/right comparison clip before exporting the full video. Never touches the original file. | ffmpeg |
| [`tron-nhac-nen-vua-giong`](skills/tron-nhac-nen-vua-giong/) | Mix music under the voice | Puts background music into a video at a level that does not drown the voice (loudness measured in LUFS, music lowered during speech) and checks the finished file for music overpowering the voice. | ffmpeg, Python, music files you have the rights to |
| [`tao-giong-clone`](skills/tao-giong-clone/) | Create a voice-over in your own voice | Generates narration from your own voice to dub a video sentence by sentence; fixing one sentence regenerates only that sentence; has a word-fix table for Vietnamese text that is read wrongly. Word-fix table in several formats, reads numbers, dates and money out as words. | Python, Apple Silicon Mac or Windows, a 10-15 second sample of your own voice |
| [`soi-clip-quay-tho`](skills/soi-clip-quay-tho/) | Inspect raw clips before editing | Measures blurry, shaky, dark, overexposed, lens-covered, too-short and silent clips; builds labelled contact sheets with second markers so the AI or you can quickly see which clips to drop and which are rotated wrongly. | ffmpeg, Python, Pillow |
| [`doc-khung-hinh-video`](skills/doc-khung-hinh-video/) | Read video frames | Takes at least one frame per second, measures scene cuts, camera moves, on-screen text (OCR) and whether a person is present; the AI describes each segment; outputs a label table. Used to "watch" a video in place of a person or to check quality. AI scene description for many videos in one command. | Python, ffmpeg, Claude API key or Claude plan |

### Video editing chain with automated checks (six skills that work together)

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`quan-ly-source`](skills/quan-ly-source/) | Manage raw clips | Scans a folder of clips, renames them by shooting time, builds the `so-source.csv` log, creates 540p preview copies, optional upload to Google Drive through rclone. | ffmpeg, Python |
| [`phan-tich-source`](skills/phan-tich-source/) | Analyse raw clips | Transcribes with word-level timestamps (catches "invented" sentences over wind or music), 1-frame-per-second contact sheets for the AI to view, analyses each segment and merges everything into one text file. | ffmpeg, Python, Whisper |
| [`dung-tuong-thuat`](skills/dung-tuong-thuat/) | Edit narrated video | Cuts by the transcribed sentences, phrase-by-phrase subtitles with keyword emphasis, cutaways, background music that ducks under speech, -14 LUFS; refuses to render until the text has been checked. | ffmpeg, Python, Whisper |
| [`soat-chu`](skills/soat-chu/) | Proofread text before editing | Re-listens to every sentence with a larger model, compares against the text that will be printed, lists codes, figures and unusual words to ask the user about; catches wrong Vietnamese syllables for text-card videos. | Python, Whisper |
| [`soat-video`](skills/soat-video/) | Check the finished video | Machine measurements (frozen frames, stutter, loudness, flashes, text safe zones) plus contact sheets; scores 0-10 per criterion and logs faults by second. | ffmpeg, Python |
| [`tinh-chinh`](skills/tinh-chinh/) | Fix a video until it passes | Fixes exactly the faulty spots in the plan, re-renders, re-checks, at most 3 rounds, with a log of each round. | ffmpeg, Python |

### Video pack v3 (Antigravity, Claude Code, Codex)

Two self-contained packs, each with its own installer (`cai-dat.py`), fonts and ten skills. They make 4 kinds of video, each in vertical 9:16 and horizontal 16:9, and save free-plan quota (scripts do the heavy work, the AI only fills in a small plan). Voice-over: record it yourself with a phone; your own voice generated with OmniVoice on a free Google Colab GPU (Google's official Colab command-line tool, easiest for beginners) or on your own computer; ready-made voice files such as `cau-01.wav`...; or Gemini (needs a Google AI Studio key from a project with no billing).

**One-line install (version 8, recommended)**: fetches its own Python 3.12 and ffmpeg into `~/.edit-ai`, needs no admin rights, installs for Antigravity only by default. Installer source is in [`cai/`](cai/).

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Vietnamese | `curl -fsSL https://minhdigital.com/cai/dung-video.sh \| bash` | `irm https://minhdigital.com/cai/dung-video.ps1 \| iex` |
| English | `curl -fsSL https://minhdigital.com/cai/edit-videos.sh \| bash` | `irm https://minhdigital.com/cai/edit-videos.ps1 \| iex` |

Manual install (the computer already has Python 3.10+ and ffmpeg):

| Folder | Language | Install |
|---|---|---|
| [`bo-video-v3-vi/`](bo-video-v3-vi/) | Vietnamese | `python3 bo-video-v3-vi/cai-dat.py --chi claude` (Windows: `py -3 bo-video-v3-vi\cai-dat.py --chi claude`; drop `--chi ...` to install for every assistant it finds) |
| [`bo-video-v3-en/`](bo-video-v3-en/) | English | `python3 bo-video-v3-en/cai-dat.py --only claude` |

Read the `README.md` in each folder for the ten skills and the workflow.

### Stickman 3D video skill (Antigravity, Claude Code, Codex)

One skill, two editions (Vietnamese, English): the AI writes the narration and one JSON script file, and the machine renders a vertical 1080x1920 stickman video in a 3D setting (classroom, park, supermarket, night camping, bedroom, office, kitchen, street) with voice, word-accurate subtitles and soft background music. It runs on your own computer with Chrome and ffmpeg: no credits, no watermark, no video sent anywhere.

**One-line install (version 1)**: fetches its own Python 3.12, libraries and ffmpeg into `~/.nguoi-que` (plus a private Chromium if the computer has neither Chrome nor Edge), needs no admin rights, installs for Antigravity only by default, and does NOT overwrite an existing skill of the same name (if it finds one it stops and prints a command so you can decide). Installer source is in [`cai/`](cai/).

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Vietnamese | `curl -fsSL https://minhdigital.com/cai/nguoi-que-3d.sh \| bash` | `irm https://minhdigital.com/cai/nguoi-que-3d.ps1 \| iex` |
| English | `curl -fsSL https://minhdigital.com/cai/stickman-3d.sh \| bash` | `irm https://minhdigital.com/cai/stickman-3d.ps1 \| iex` |

Manual install (the computer already has Python 3.10+ and ffmpeg):

| Folder | Language | Install |
|---|---|---|
| [`bo-nguoi-que-vi/`](bo-nguoi-que-vi/) | Vietnamese | `python3 bo-nguoi-que-vi/cai-dat.py --chi claude` (Windows: `py -3 bo-nguoi-que-vi\cai-dat.py --chi claude`; drop `--chi ...` to install for Antigravity) |
| [`bo-nguoi-que-en/`](bo-nguoi-que-en/) | English | `python3 bo-nguoi-que-en/cai-dat.py --only claude` |

Voice: recording your own voice is the safest option; OmniVoice is free but its model weights are CC-BY-NC (non-commercial only). Read the `README.md` in each folder.

### SEO and websites

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`phan-tich-search-console`](skills/phan-tich-search-console/) | Google Search Console analysis | Pulls 16 months of Search Console data for your website, finds keywords at positions 4-20 that are close to the top, pages that lost rank, and estimates the traffic ceiling you could reach; outputs tables and an easy-to-read report. Weekly report, multi-site two-period comparison, Telegram delivery. | Python, your own Search Console access |
| [`lay-luot-tim-tu-khoa`](skills/lay-luot-tim-tu-khoa/) | Vietnamese keyword search volume | Gets real monthly search volume for Vietnamese keywords from Google Keyword Planner (Google Ads API or CSV download), merges variants without diacritics or with wrong diacritics so they are not double-counted, groups by intent. Handles several thousand keywords in batches, with a progress log. | Python, Google Ads account |
| [`do-toc-do-trang-web`](skills/do-toc-do-trang-web/) | Measure page speed | Measures LCP, CLS and TTFB for a list of pages on an emulated phone on slow 4G using real Chrome, takes the median of three runs, outputs a table. | Python, Playwright, Chrome |
| [`canh-website-song`](skills/canh-website-song/) | Website uptime watch | Every 5 minutes checks a few key pages like a real visitor; alerts on Telegram only after two failures in a row, and sends one message when the site is back. Watches several sites from one config file, with an HTML status page. | Python, Telegram bot, background scheduler |

### Data, AI and productivity

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`phan-loai-hang-loat-bang-ai`](skills/phan-loai-hang-loat-bang-ai/) | Bulk classification with AI | Classifies hundreds or thousands of rows (comments, customer questions, keywords, sentences to check against rules) with a small, cheap model: batching, thinking turned off, trying 20-30 samples against your own labels first, re-reading only the borderline cases. Includes a report and can resume after stopping midway. | Python, API key or Claude plan |
| [`chon-model-ai-cho-tung-viec`](skills/chon-model-ai-cho-tung-viec/) | Choose an AI model per task | How to choose a small, medium or large AI model for each kind of task; how to test 20 samples before handing over the whole batch; how to estimate cost. | Nothing extra |
| [`nho-lai-phien-cu`](skills/nho-lai-phien-cu/) | Recall old sessions | Finds old Claude Code sessions (commands, files, answers) by keyword, including typing without diacritics. The index stays on your machine only. | Python, Claude Code |
| [`chay-viec-nen-khong-treo`](skills/chay-viec-nen-khong-treo/) | Background jobs that do not hang | Rules and sample commands (Mac, Linux, Windows) for running heavy work in the background: hard time limits, detecting a stall by CPU use, queue locks, bounded wait loops. | Python 3.10+; on Mac also `perl` (built in), on Windows PowerShell |

### Images and browser

| Skill | Name | What it does | Needs |
|---|---|---|---|
| [`anh-chatgpt`](skills/anh-chatgpt/) | Bulk image generation with ChatGPT | Opens ChatGPT, sends image prompts one by one and downloads the images under the right names. May violate the terms of service; see the warning. | ChatGPT account, Playwright |
| [`dieu-khien-chrome`](skills/dieu-khien-chrome/) | Drive an open Chrome (Mac only) | Works in the Chrome you already have open: fills forms, downloads files, repeats a task many times. Mac only. | Mac, Chrome |
| [`thiet-ke-kb`](skills/thiet-ke-kb/) | Design images in a set style | Icons, banners, illustrations and landing pages in a drawing style written down as rules; adapts to your colours. | Best used with the bulk image skill (`anh-chatgpt`) |
| [`tach-nen-anh`](skills/tach-nen-anh/) | Remove image background | Turns the white background of an AI-drawn image into a transparent PNG or WebP, trimmed tight and padded to a square; only removes white areas connected to the image edge, so white eyes and teeth inside are kept. | Python, Pillow, scipy |

### Practice material (not skills)

| Folder | Contents |
|---|---|
| [`tai-lieu-tap/du-lieu-thu/`](tai-lieu-tap/du-lieu-thu/) | A fake data folder for an interior-design company, deliberately messy (duplicate files, "FINAL-edit-2" files, invoice photos, complaint letters) for practising with the office skills. Open `00-BAT-DAU-O-DAY.txt` first. Every name, phone number, price and invoice is made up. |
| [`tai-lieu-tap/to-huong-dan/`](tai-lieu-tap/to-huong-dan/) | Five guide sheets (in Vietnamese): 13 ready-to-paste prompts, turning on the mode where the AI works on its own, tidy data, 7 days at 15 minutes a day, and moving up to level 3 and level 4. |

## Changelog

- **7 Dec 2026, stickman 3D video skill version 1.1 added** (`bo-nguoi-que-vi/`, `bo-nguoi-que-en/`): one skill for Antigravity, Claude Code and Codex. The AI writes the narration and one JSON script file, and the machine renders a vertical 1080x1920 video of a character with a big round head, coloured shirt and stick limbs, in 8 3D settings, with voice, word-accurate subtitles and background music, running on your own computer with Chrome and ffmpeg. One-line install (Mac `curl ... | bash`, Windows `irm ... | iex`) into `~/.nguoi-que`, no admin rights, does not overwrite a same-named skill. The Windows installer was only syntax-checked and has not been run on a Windows computer. The OmniVoice voice is non-commercial only. (The skill is called `stickman-3d` in the English pack and `nguoi-que-3d` in the Vietnamese pack.)
- **4 Dec 2026, video pack v3 version 8**: a second video in the same project no longer picks up the previous video's voice (changed sentences are moved to `giong/cu-<time>/` and regenerated, each sentence keeps one copy matched to its text in `giong/theo-loi/`, and if the right voice is missing it stops and says so); the Flow prompts drop the "9:16" text (Flow had drawn it onto the picture); the Flow watermark is now stated plainly (it still appears on the Pro plan, only the Ultra 20x plan has none); automatic host: setting `"bo"` inserts that pack's product scenes by itself, and still-image mode only uses the newest character image.
- **3 Dec 2026, video pack v3 version 7**: the Google Flow prompts for the virtual host (types 3 and 4) keep the mouth closed more firmly (silent throughout the clip, lips lightly closed, no speaking, no opening the mouth); Colab sign-in no longer waits for a code typed into the AI's terminal window: the AI only prints a link and the user pastes the code into the chat; to type the code in Terminal/PowerShell yourself, add `--hoi-ma` (`--ask-code` in the English pack).
- **2 Dec 2026, video pack v3 version 6**: install with exactly one line (Mac `curl ... | bash`, Windows `irm ... | iex`), fetches Python 3.12 (through uv) and static ffmpeg 9.1 (sha256 checked) into `~/.edit-ai`, no admin rights, safe to run again; every script uses the ffmpeg in `~/.edit-ai/bin` first; adds the OmniVoice voice on a free Colab GPU through Google's official Colab command-line tool (`--che-do colab`) and use of ready-made voice files (`--che-do co-san`).
- **1 Dec 2026, video pack v3 version 5** (`bo-video-v3-vi/`, `bo-video-v3-en/`): fixes three repeated faults seen in real runs and teaches the checker to catch all three.
  - A stray `*` on on-screen text (like "RUN SLOWLY*,"): text is now split by its own symbol reader, the markdown the AI tends to let through (`**bold**`, `_italic_`, `` `code` ``, `#`) is cleaned out of every printed text; the video check has item C5, which checks the text the machine actually draws.
  - Clips from the wrong topic (a running clip slipping into a sofa video): clips belong to a "set", each video declares `"bo"`, and the machine refuses clips outside the set; video check item C7.
  - Repeated shots (the same piece of a clip used twice close together): keeps at least 2 seconds apart within the source clip and reports an error when the clip runs out instead of looping silently; video check items C8 (from scene data) and C9 (by comparing real pictures).
  - White text over a bright background is hard to read: a dark band is now drawn behind the text when the picture behind it is bright; video check item C6 measures contrast from 3:1.
  - The video check now has 18 items (13 before). Downloadable zip: `-v5.zip`. Details are in the "Thay đổi" (Changes) section of each pack's `README.md`.
- **1 Dec 2026, version 4**: voice-over has three options (record it yourself, OmniVoice, Gemini), the computer-generated voice is dropped; fixes the loudness level when the voice has high peaks.
- **30 Nov 2026**: every skill is free, the full editions are merged into one single edition, and video pack v3 is added.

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
