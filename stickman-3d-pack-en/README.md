# Stickman 3D video skill (version 1.1)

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

## Voice and licences
Recording your own voice is the safest way (especially for a channel that earns money). OmniVoice is free but its model weights are CC-BY-NC: non-commercial only. Details in `skills/stickman-3d/README.md`.

Uninstall: delete `~/.nguoi-que` and the `stickman-3d` skill folder inside Antigravity's skills folder.
