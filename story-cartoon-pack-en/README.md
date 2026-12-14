# Story cartoon video skill (version 1.1)

One skill for Antigravity (and Claude Code, Codex): the AI writes the scene script and prints the image prompts, you create the images in ChatGPT and drop them in a folder, and the machine adds light motion, a voice-over, word-exact subtitles, your own background music and renders a vertical 1080x1920 MP4. Runs on your own computer, no Flow credits.

## One-line install

Mac (Terminal):
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon.sh | bash
```
Windows (PowerShell):
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon.ps1 | iex
```
The installer fetches Python 3.12, the libraries, ffmpeg and (only if the computer has neither Chrome nor Edge) a private Chromium, all inside `~/.story-cartoon`; no admin password; by default it installs the skill for Antigravity only; it NEVER overwrites a same-named skill (it stops and prints a command so you can decide). Mac: the first time numpy/Pillow load, macOS may check signatures for a few minutes, do not close the window. Reopen Antigravity and type: "Use the story-cartoon skill, check my computer and then make a story cartoon video".

## Manual install
If the computer already has Python 3.10+ and ffmpeg: `python3 cai-dat.py` (Windows: `py -3 cai-dat.py`). Add `--only claude` for Claude Code, `--browser` to download a private Chromium when there is no Chrome/Edge, `--help` for everything.

## What has and has not been tried
- Apple-silicon Mac with Chrome (7 Dec 2026): the installer ran in a temporary home folder (fresh install, run again, stop on a hand-edited skill, replace with `STORY_CARTOON_THAY=1`, forced private Chromium path), a 3-scene 19.1 s test video with voice took 46.7 s (one run); the 16:9 landscape frame was tested with images cropped from vertical ones, no real 16:9 images yet.
- Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, Chrome installed, 7 Dec 2026, temporary home folder): the `.ps1` installer ran for real: version 1.0 installed from the web and then upgraded to 1.1 without any override variable, exit code 0, the old copy kept in `~/.story-cartoon/sao-luu-skill`; 3 test renders with a fresh Chrome profile each time, 0 black frames, the checks by numbers found 0 errors. Brightness differs slightly between renders on that machine (two alternating kinds of result), cause not found.
- Not tried: older Windows 10, PowerShell 7, the real Antigravity reading SKILL.md and making a whole video, an Intel Mac, a Mac without Chrome, whisper.cpp on Windows (not installed by the installer), Gemini voices, listening to the English voice.

## Images, voice and licences
The skill does NOT generate images and bundles no images, voices or music. You create the images in ChatGPT (no watermark when measured on 2026-12-06; Google Flow and Gemini images in Vietnam carry a four-point-star watermark, the skill only reports it and never removes it). Recording your own voice is the safest way (especially for a channel that earns money); OmniVoice is free but its model weights are CC-BY-NC: non-commercial only. Music comes from the YouTube Audio Library, read each track's conditions. Details in `skills/story-cartoon/README.md`.

Uninstall: delete `~/.story-cartoon` and the `story-cartoon` skill folder inside Antigravity's skills folder.
