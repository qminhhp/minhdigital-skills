# Stickman 3D video skill (version 1.2)

One skill for Antigravity (and Claude Code, Codex): the AI writes the script and one JSON file, the machine renders a vertical 1080x1920 MP4 with voice, word-accurate subtitles and soft background music. Runs on your own computer, no credits, no watermark.

## One-line install

Mac (Terminal):
```
curl -fsSL https://minhdigital.com/install/stickman-3d.sh | bash
```
Windows (PowerShell):
```
irm https://minhdigital.com/install/stickman-3d.ps1 | iex
```
The installer fetches Python 3.12, the libraries, ffmpeg and (only if the computer has neither Chrome nor Edge) a private Chromium, all inside `~/.nguoi-que`; no admin password; by default it installs the skill for Antigravity only; it NEVER overwrites a same-named skill (it stops and prints a command so you can decide). Reopen Antigravity and type: "Use the stickman-3d skill, check my computer and then make a stickman video".

## Manual install
If the computer already has Python 3.10+ and ffmpeg: `python3 cai-dat.py` (Windows: `py -3 cai-dat.py`). Add `--only claude` for Claude Code, `--browser` to download a private Chromium when there is no Chrome/Edge, `--help` for everything.

## Upgrading from version 1.1
Paste the same install command again. An unedited version 1.1 skill is upgraded and the old copy is kept in `~/.nguoi-que/sao-luu-skill/<time>/`; a skill you edited by hand makes the installer stop (exit code 3) and print a command so you can decide, it never overwrites.

## What has and has not been tried
- Apple-silicon Mac with Chrome: fresh install, run again, upgrade, stop on a hand-edited skill, a test render, all in a temporary home folder (7 Dec 2026).
- Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, Chrome installed): the `.ps1` installer, fresh install 28 s, run again 1 s, a 13.7 s test video took 77 s (7 Dec 2026, one run). Version 1.2 fixes the two problems found in that run: the `irm | iex` line now reports a result code through `$LASTEXITCODE`; the "Computer:" line names Windows 11 correctly (build 22000 or higher).
- Not tried: older Windows 10, PowerShell 7, a computer without `curl.exe` or `tar.exe`, a computer with only Edge or with neither Chrome nor Edge (the private Chromium download works on Mac, not yet run on Windows), OmniVoice/Gemini voices and whisper.cpp on Windows, an Intel Mac, the full AI flow in Antigravity making a whole video.

## Voice and licences
Recording your own voice is the safest way (especially for a channel that earns money). OmniVoice is free but its model weights are CC-BY-NC: non-commercial only. Details in `skills/stickman-3d/README.md`.

Uninstall: delete `~/.nguoi-que` and the `stickman-3d` skill folder inside Antigravity's skills folder.
