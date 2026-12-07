# 3D-by-code video skill (version 1.1)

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

## Upgrading from version 1.0
Run the installer again inside the old project folder: an unedited version 1.0 skill is upgraded (the old copy is kept in `.video-3d/sao-luu-skill/<time>/`); a hand-edited skill makes the installer stop (exit code 3), it never overwrites.

## What has and has not been tried
- Apple-silicon Mac with Chrome (7 Dec 2026, temporary home folder): fresh install, run again, upgrade from 1.0, test renders (three renders gave the same file, same md5), the checker catches a character cut by the frame edge and a subtitle covering the character.
- Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, Chrome installed, 7 Dec 2026, temporary home folder): the `.ps1` installer ran for real: version 1.0 installed from the web and upgraded to 1.1 with exit code 0 and no stray NOTE line; 3 test renders with a fresh Chrome profile each time, 0 black frames; the checker gives the same numbers as on Mac. In 2 of 9 renders (three rounds of three) Chrome lost its WebGL context (once in the middle, at second 1.77) and the machine reopened the browser by itself; the videos came out with the same md5 as the others.
- Not tried: older Windows 10, PowerShell 7, an Intel Mac, the real Antigravity making a whole video, listening to the music and effects.
