# Story cartoon from images: narrated story videos with voice, subtitles and music, no credits

This skill lets an AI (Antigravity or Claude Code) make a vertical 1080x1920 storytelling video from **images you create in ChatGPT**: the AI writes the scene script and prints the image prompts (paste them into ChatGPT; the character stays the same because a character description is repeated at the start of every prompt), you drop the images into a folder, and the machine adds **camera motion (push in, pull out, pan, light shake, breathing), sparkles/dust, a voice-over, word-exact subtitles and your own background music**, then exports an MP4.

- The render runs entirely on your computer (Mac or Windows): **no credits**, nothing is uploaded.
- **The tool never generates images.** You create them in ChatGPT. ChatGPT images carry no watermark (measured 2026-12-06); Google Flow and Gemini images in Vietnam carry a four-point-star watermark at the bottom right. The tool only **reports** watermarks: it does **not remove, cover or crop** them.
- No AI music and no sound effects: the music is a track you download from the YouTube Audio Library and drop into `nhac/`.

## One-line install (easiest)
Mac (Terminal):
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon.sh | bash
```
Windows (PowerShell):
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon.ps1 | iex
```
The installer fetches Python 3.12, Pillow, numpy, Playwright, ffmpeg (and a private Chromium if the computer has neither Chrome nor Edge) into `~/.story-cartoon`; no admin password; by default it installs the skill for Antigravity only; it NEVER overwrites a same-named skill (it stops and prints a command so you can decide). Mac: the first time numpy/Pillow load, macOS may check signatures for a few minutes, do not close the window. When it finishes, reopen Antigravity and type: "Use the story-cartoon skill, check my computer and then make a story cartoon video". Uninstall: delete `~/.story-cartoon` and the `story-cartoon` skill folder.

The rest of this page is the manual install (if you already have Python/ffmpeg or want to do each step yourself).

## Requirements
| Item | How | Required |
|---|---|---|
| Python 3.9 or newer | Mac: `brew install python`; Windows: python.org | yes |
| Pillow, numpy, Playwright | see the install line below | yes |
| ffmpeg | Mac: `brew install ffmpeg`; Windows PowerShell: `winget install Gyan.FFmpeg` | yes |
| Google Chrome (or Edge, built into Windows) | google.com/chrome | yes |
| ChatGPT (your account, your browser) | to make the images | yes (or bring your own vertical 9:16 images) |
| whisper.cpp + a model | word-exact subtitles (without it the tool estimates, ~0.1-0.3 s off) | no |
| OmniVoice / rembg | **non-commercial** AI voice / character cut-out | no |

Install the Python libraries into a private folder (the system Python is untouched):
- Mac: `python3 -m venv ~/.story-cartoon/venv` then `~/.story-cartoon/venv/bin/python -m pip install pillow numpy playwright`
- Windows (PowerShell): `py -3 -m venv $HOME\.story-cartoon\venv` then `$HOME\.story-cartoon\venv\Scripts\python.exe -m pip install pillow numpy playwright`

Re-check any time (installs nothing, changes nothing): `python scripts/check.py` (with the venv's python). Anything missing is printed as a MISS line with the install command.

## Install the skill in Antigravity or Claude Code
Copy the **whole `story-cartoon` folder** (the folder holding this SKILL.md) into the skills folder of the tool you use and restart the tool:
- Antigravity: `~/.gemini/config/skills/` (or `~/.gemini/antigravity/skills/`)
- Claude Code: `~/.claude/skills/`
Copy by hand so you know exactly what goes where. Uninstall by deleting that folder.

## Your first video
Open Antigravity or Claude Code and say: **"Use the story-cartoon skill to make me an animated story video about ..."**. The AI will:
1. Ask for the idea, the character, the length, and **whether the channel is monetised** (to pick a voice with the right licence).
2. Write the script and **stop for you to re-read it** (the AI may invent facts).
3. Print the **image prompts** scene by scene for you to paste into ChatGPT (attach the scene-1 image from scene 2); you download the images into `anh/`.
4. **Check the four corners** of each image for a watermark (report only) and check the folder.
5. Make the voice (or ask you to record), **you listen with your own ears**; you drop your music into `nhac/`.
6. Preview a few frames, render the MP4, look at the contact sheet, score it, fix until it passes, then hand you `xuat/phim-1.mp4` with **the time of every step, credits spent (0) and the licence of each component**.

Trying it without the AI: `examples/zebra-stripes.json` is a sample script "Why zebras have stripes" (8 scenes). Make a project folder, copy the JSON to `kich-ban.json`, run `python scripts/prompts.py kich-ban.json` for the image prompts. The skill does NOT ship sample images (unclear whether they may be published); create your own.

## Landscape video for regular YouTube
The default is a vertical 1080x1920 video (TikTok, Shorts, Reels). For a landscape 1920x1080 video for regular YouTube, add `"frame": "landscape"` to kich-ban.json and use 16:9 landscape images (`prompts.py` prints landscape image prompts by itself). Landscape has so far only been tried with images cropped from portrait ones, not with real 16:9 images.

## Project folder
```
project/
  kich-ban.json      script (lines, image prompts, motion)
  anh/               a1.png, a2.png ... (any names, sorted by natural number); a3.lop.png = optional cut-out character layer
  giong/             cau-01.wav ... (one file per scene; voice.py makes or normalises them)
  nhac/              your track + nguon.txt (track name, credit line)
  xuat/              phim-1.mp4, contact sheets, soat.json, licences
```

## Voice: pick by licence
| Way | Price | What to know |
|---|---|---|
| **Record your own voice** (recommended) | free | Your voice, no third-party licence. **Choose it for monetised channels.** |
| **OmniVoice** (your machine or Colab) | free | Code Apache-2.0 but the **model weights are CC-BY-NC: no commercial use.** Learning, tests, non-monetised videos only. |
| **Gemini TTS free tier** | free with conditions | Key from a Google AI Studio project **with no billing account**; ~10 requests/day/model; Google may use the text you send to improve its products. The call path is not tested in this version. |

## Notes for Windows and macOS
- Windows PowerShell: if you redirect a script's output to a file (`> log.txt`) and accented text is garbled, run `[Console]::OutputEncoding=[Text.Encoding]::UTF8` first. Running directly in the window is fine.
- Mac: the first time a Python library (numpy, Pillow) is loaded, macOS may verify its signature for a very long time (measured 12 minutes on a heavily loaded machine), then every later load is fast; do not kill the process early.
- whisper.cpp can be installed yet crash (measured: a Windows build reported `GGML_ASSERT(buffer)` on one machine); the tool then estimates word timing and says so.

## Render time (measured 2026-12-07, 47-second video, 8 scenes, 1080x1920, 30 fps)
| Computer | One full render | Note |
|---|---|---|
| Mac M1 Pro, 10 cores | about 100 s | machine in use and busy; drawing 1407 frames in Chrome took 70 s |
| Windows 11, Ryzen 5 3500 (6 cores), GTX 1660 SUPER | about 156 s | machine in use; whisper.cpp failed on this machine so subtitles used estimated word times |
Reference only: your computer may be slower or faster. Image scaling, voice and music add roughly 5 to 10 s.

## FAQ
- **Machine hung midway?** Run the exact same command; drawn frames are kept and only the missing ones are drawn.
- **Soft images?** Images smaller than 1080x1920 must be scaled up; the tool upscales with Lanczos and sharpens lightly. Bigger images are sharper.
- **The character does not blink or move its limbs?** Correct: the source is a still image. You get camera motion, sparkles, and (optional, with a cut-out layer) bobbing/breathing with the voice.
- **An image is flagged as watermarked?** The tool only reports it. Re-create the image in ChatGPT; do not erase the watermark.
- **Another track?** `"music": {"file": "nhac/name.mp3"}`; write the track name and credit requirement in `nhac/nguon.txt`.

## Component licences
Font Be Vietnam Pro (SIL OFL 1.1, `khung/font/OFL.txt`). The render and motion code in this bundle was written by the maker. Images, voice and music are yours, under the terms of the tools/libraries you use (the tool prints a licence table after every render).

## Changes
- **Version 1.1 (7 Dec 2026):** pictures and scripts are the same as version 1.0. Three fixes after a real run on Windows 11: (1) the installer can upgrade from version 1.0 (an unedited skill is upgraded and the old copy is kept in `~/.story-cartoon/sao-luu-skill`; a hand-edited skill still stops, exit code 3); the folder fingerprint is sorted by the POSIX path string so it is the same on Mac and Windows; (2) the first render after a fresh Chrome start could begin with a few black frames and still print DONE: the machine now warms up before frame 0, checks every captured frame, captures a black/blank frame or a screenshot that errors again (up to 4 times) and, if it is still bad, prints an ERROR, exits with code 2 and writes no video; (3) the installer's "Time" line now includes the final skill-copy step. The same input still renders the exact same MP4 on Mac (measured: three renders, same md5); on a Windows computer with a GPU the brightness can differ slightly between renders.
