# 3D-by-code video skill (version 1)

One skill for Antigravity (and Claude Code, Codex): the AI writes a JSON script, the machine draws the 3D scene with Three.js (characters built from blocks, 16 actions, 10 facial expressions, 5 styles: low-poly, toon, clay, paper cut, hand-drawn), adds a voice-over, word-exact subtitles, synthesised music and renders a vertical 1080x1920 or landscape 1920x1080 MP4. Runs on your own computer, no credits, no watermark.

## One-line install (project-level: everything stays in one folder)

Mac (Terminal): make a folder of its own and run the lines inside it.
```
mkdir video-3d && cd video-3d
curl -fsSL https://minhdigital.com/install/video-3d-code.sh -o install-3d.sh
less install-3d.sh      (read it, press q; to run it, go to the next step)
bash install-3d.sh
```
Windows (PowerShell):
```
mkdir video-3d; cd video-3d
irm https://minhdigital.com/install/video-3d-code.ps1 -OutFile install-3d.ps1
notepad install-3d.ps1   (read it, close it; to run it, go to the next step)
powershell -ExecutionPolicy Bypass -File .\install-3d.ps1
```
The installer fetches Python 3.12, the libraries, ffmpeg and (only if the computer has neither Chrome nor Edge) a private Chromium, all inside the project's `.video-3d`; the skill goes to `.agents/skills/video-3d-code`; an `AGENTS.md` (safety rules for the AI) is added. It does NOT write to `~/.gemini`, `~/.claude`, `~/.codex`; no admin password; it NEVER overwrites a same-named skill or an existing AGENTS.md. Mac: the first time numpy/Pillow load, macOS may check signatures for a few minutes, do not close the window.

After install: open Antigravity, click Add Folder / New Project and pick this `video-3d` folder (this click cannot be automated), then type: "Use the video-3d-code skill, check my computer and then make a 3D-by-code video".

## Manual install
If the computer already has Python 3.10+ and ffmpeg: inside the project folder run `python3 install.py --in-project .` (Windows: `py -3 install.py --in-project .`). `--only claude` (system-wide for Claude Code) still exists, `--help` for everything.

## Voice and licences
The skill bundles no images, voices or music: the picture is drawn by code, music is synthesised. Voice: recording your own is the safest (especially for a channel that earns money); OmniVoice is free but its model weights are CC-BY-NC: non-commercial only. Three.js is MIT, Be Vietnam Pro font OFL. Details in `.agents/skills/video-3d-code/README.md`.

Uninstall: delete the `.video-3d` folder and `.agents/skills/video-3d-code` inside the project.
