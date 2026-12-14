# 3D-by-code video skill (version 1.1.1)

One skill for Antigravity (and Claude Code, Codex): the AI writes a JSON script, the machine draws the 3D scene with Three.js (characters built from blocks, 16 actions, 10 facial expressions, 5 styles: low-poly, toon, clay, paper cut, hand-drawn), adds a voice-over, word-exact subtitles, synthesised music and renders a vertical 1080x1920 or landscape 1920x1080 MP4. Runs on your own computer, no credits, no watermark.

## One-line install (project-level: everything stays in one folder)

Mac (Terminal): make a folder of its own and run the lines inside it.
```
mkdir video-3d && cd video-3d
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code.sh -o install-3d.sh
less install-3d.sh      (read it, press q; to run it, go to the next step)
bash install-3d.sh
```
Windows (PowerShell):
```
mkdir video-3d; cd video-3d
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code.ps1 -OutFile install-3d.ps1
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

## Related articles
- [Make 3D animation with Claude and Blender](https://minhdigital.com/en/posts/make-3d-animation-with-claude-and-blender/) ([in Vietnamese](https://minhdigital.com/posts/lam-hoat-hinh-3d-bang-claude-va-blender/))
- [Claude can do real 3D: five rungs of animated film](https://minhdigital.com/en/posts/claude-can-do-real-3d-animated-film-five-rungs/) ([in Vietnamese](https://minhdigital.com/posts/claude-lam-duoc-3d-5-nac-dung-phim-hoat-hinh/))

## Upgrading from version 1.0 or 1.1
Run the installer again inside the old project folder: an unedited version 1.0 or 1.1 skill is upgraded (the old copy is kept in `.video-3d/sao-luu-skill/<time>/`); a hand-edited skill makes the installer stop (exit code 3), it never overwrites.

## What has and has not been tried
- Apple-silicon Mac with Chrome (7 Dec 2026, temporary home folder): fresh install, run again, upgrade from 1.1, a hand-edited skill stops the installer (exit code 3); the standard scene rendered three times gave the same file (same md5) and 0 marks from the checker; all 7 sample scenes pass the checker with 0 marks; three scenes that are cut or touch the frame edge on purpose are still caught (6, 6 and 6 marks).
- Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, Chrome installed, 7 Dec 2026, temporary home folder): the `.ps1` installer ran for real: version 1.1 installed from the web and upgraded to 1.1.1 with exit code 0 (Vietnamese and English), a hand-edited skill stops it with exit code 3, fresh install and run again exit code 0; the standard scene rendered 3 times in the desktop session of the logged-in user: 0 black frames, 0 WebGL losses, 44 to 48 s each, 0 marks from the checker, the 3 renders gave two kinds of file (two identical, one differing by 177 bytes), so on a Windows computer with a GPU do not expect byte-for-byte equality; a scene cut by the edge on purpose was caught (6 marks). Chrome losing WebGL was only seen when running inside a scheduled task of the SYSTEM account (session 0): see Changes in the skill's README.
- Not tried: older Windows 10, PowerShell 7, an Intel Mac, the real Antigravity making a whole video, listening to the music and effects.
