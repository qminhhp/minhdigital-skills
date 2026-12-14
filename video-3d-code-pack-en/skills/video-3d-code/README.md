# 3D video with code (Three.js): robot, block person, round animal, 5 styles, no credits

This skill lets an AI (Antigravity, Claude Code, Codex) make **3D videos drawn by code** on your own computer: characters built from primitive shapes with joints (robot, block person, round animal), **16 actions** (walk, run, wave, point, nod, jump, sit, fall...), **10 facial expressions**, **9 settings** (a sunset living room and 8 others), follow / push-in / orbit / close-up cameras, **5 styles chosen with one word**, a voice-over, word-exact subtitles, synthesised music, a vertical 1080x1920 or landscape 1920x1080 MP4 at -14 LUFS.

- Runs entirely on your computer (Mac or Windows): **no credits, no watermark, no video leaves the machine**. The picture is not an AI image: it is drawn by code.
- **Project-level** install: everything lives in ONE folder (skill in `.agents/skills/`, private Python/ffmpeg in `.video-3d/`, safety rules for the AI in `AGENTS.md`). Nothing is written to `~/.gemini`, `~/.claude` or `~/.codex`.

## Install (two steps: download, read, then run)
Mac (Terminal):
```
mkdir video-3d && cd video-3d
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code.sh -o install-3d.sh
less install-3d.sh
bash install-3d.sh
```
Windows (PowerShell):
```
mkdir video-3d; cd video-3d
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code.ps1 -OutFile install-3d.ps1
notepad install-3d.ps1
powershell -ExecutionPolicy Bypass -File .\install-3d.ps1
```
The installer fetches Python 3.12, Pillow, numpy, Playwright, ffmpeg (and a private Chromium if the computer has neither Chrome nor Edge) into `.video-3d`; no admin password; it never overwrites a same-named skill or an existing `AGENTS.md` (it stops, or writes `AGENTS-video-3d.md` beside it). After install: open Antigravity, **Add Folder / New Project**, pick the `video-3d` folder (the only manual click), then type: "Use the video-3d-code skill, check my computer and then make a 3D-by-code video". Uninstall: delete `.video-3d` and `.agents/skills/video-3d-code`.

Manual install if you already have Python 3.10+ and ffmpeg: inside the project folder run `python3 install.py --in-project .`.

## Styles (change with one word in the JSON or the `--style` flag)
Scores are the AI's own rating by the test "can you tell the style at once from a thumbnail" on the standard scene (a robot walking through the sunset living room, 12 s, with a close-up from second 6 to 12); n=1 scene, no second rater. The skill's rule: below 6/10 is not shown in the guide.
| Word | Score | Weakness |
|---|---|---|
| `low_poly` | 7.5 | faint shadows, no depth of field |
| `toon` | 8.0 | floor light bands become big patches |
| `clay` | 6.5 | looks more like felt than glossy clay |
| `paper_cut` | 7.0 | the background is still a few big sheets |
| `hand_drawn` | 6.0 | dull grey-brown tone, hatching hard to see at thumbnail size |

## Speed (measured on one machine, see `do-luong.md`)
12 seconds of vertical 1080x1920 video take about 32 seconds of processing on a Mac M1 Pro (drawing 360 frames 27 s, ffmpeg 4 s). A computer without browser GPU still runs but slower.

## Voice and licences
The skill bundles NO images, voices or music: the picture is drawn by code, the music is synthesised by maths. **Voice**: recording your own is the safest (especially for a channel that earns money). OmniVoice is free but its model weights are CC-BY-NC: **non-commercial only**; it needs its own venv, set `OMNIVOICE_PYTHON`. A licence table is printed after every render (`ra/<name>.giay-phep.txt`). Three.js is MIT, Be Vietnam Pro font OFL. Details: `LICENSE-THIRD-PARTY.txt`.

## Real weak spots
Hand-drawn is only 6.0/10 (just above the threshold), clay 6.5; landscape reaches a character 68% of the frame height only when the scene sets `frame_character` (measured on the standard landscape scene); other scenes reuse camera paths built for vertical, so the character stays small; no depth of field, reflections or true soft shadows; no glTF import; music and effects were measured by numbers but not listened to (listen before publishing).

## Files in the skill
`SKILL.md` (for the AI), `scripts/` (render, voice, align, audio, cham, qa3d, check, sheet...), `khung/` (Three.js r170, characters, styles, settings), `data/diem-phong-cach.json`, `examples/` (standard scene, 8-scene story, 16-action demo, `spec-blender/` a copy of the scene spec and camera tracks), `do-luong.md`.

## Changes
- **Version 1.1.1 (7 Dec 2026):** the skill's pictures and scripts are the same as version 1.1; the way pictures are drawn (`render.py`) is unchanged, so the same input still renders the exact same MP4 (measured on Mac: two renders with version 1.1 and two with version 1.1.1 on the same input gave the same md5). Two loose ends of version 1.1 fixed. (1) The checker for a character cut by the frame edge and a subtitle covering the character raised too many false alarms, and the skill's own standard scene got 13 marks. Running the old standard scene through the corrected checker leaves 6 marks, and those 6 are real (the close-up from second 6 to 11 with `ratio` 0.68 cut the robot by 4 to 21% of its width or height at the frame edge); the other 7 were false alarms caused by a loose box. The character box is now computed from the real geometry instead of a loose box; a character whose centre is outside the frame (walking in or out) is skipped; an edge cut is reported only when it lasts 1.5 s or more; a subtitle only counts when it covers the head and body (covering the feet does not count; limits: more than 10% of the body or 5% of the head). The standard scene (Vietnamese and English) pulls the close-up back from 0.68 to 0.5 of the frame height; `cb-3-can-mat` declares its close-up on purpose at 0.42; `robot-hoang-hon` (both languages) moves the camera back and shifts positions. Result: all 7 examples pass the checker with 0 marks (version 1.1: the standard scene had 13); three scenes that are cut or touch the edge on purpose are still caught (6, 6 and 6 marks); a subtitle over the body or head is reported, one only over the feet is not (tested with prepared measurements, not on a real video). The limits were chosen on a small number of cases (3 deliberate scenes, 7 examples), not a large sample. (2) Chrome losing its WebGL context on the Windows test computer: the condition that causes it was found, and it is not a fault of the skill. Every loss happened when running inside a scheduled task of the SYSTEM account (session 0, no desktop). Same computer, with the stickman skill's test (2 scenes, 411 frames, 3 renders in a row): run in the desktop session of the logged-in user, 9 renders gave 0 WebGL losses, 73 to 83 s each (this skill's standard scene rendered 3 times in that session also gave 0 losses, 44 to 48 s); run in session 0, many renders lost it at the very first frame, and one had to reopen Chrome 8 times and stopped with an ERROR (code 2, no video). Chrome flags tried in session 0 (n=6 renders each, 2 s between reopenings) did not reduce it: default 2 of 6 renders had a loss, `--use-angle=d3d11` 5 of 6, `--disable-gpu-watchdog` 3 of 6, `--in-process-gpu` 5 of 6; drawing on the CPU (SwiftShader) is about 4 times slower and still lost the context at times in session 0. So the renderer is unchanged; advice: on Windows run the command from a terminal opened on the desktop you are logged in to (Antigravity users usually already do), not from a service, a scheduled task of the SYSTEM account or an SSH session. An SSH session (also session 0) was not measured separately and no other Windows computer was tried. (3) The installer can upgrade from version 1.1 (an unedited skill is upgraded, the old copy is kept in `.video-3d/sao-luu-skill`).
- **Version 1.1 (7 Dec 2026):** pictures and scripts are the same as version 1.0. Five fixes after a real run on Windows 11: (1) the installer can upgrade from version 1.0 (an unedited skill is upgraded and the old copy is kept in `.video-3d/sao-luu-skill` inside the project; a hand-edited skill still stops, exit code 3); the fingerprint is sorted by the POSIX path string so it is the same on Mac and Windows; (2) the first render after a fresh Chrome start could begin with a few black frames (sometimes with `CONTEXT_LOST_WEBGL`) and still print DONE: the machine now warms up, waits for the WebGL context, checks every frame, captures a black/blank frame, or a screenshot that errors again (up to 4 times) and, if it is still bad, prints an ERROR, exits with code 2 and writes no video; when Chrome loses its WebGL context (busy or reset GPU) the machine drops the frame being drawn, waits 6 to 30 s, reopens the browser and goes on, finished frames are kept, up to 8 times and then an ERROR (before, what was drawn after the loss could be darker and still print DONE); (3) the line "NOTE: you used a non-default --nha" is no longer printed in project mode (it always appeared although no variable has to be set); (4) the installer's "Time" line now includes the final skill-copy step. (5) the checker now reports two faults it used to miss: a character touching or cut off by the frame edge and a subtitle covering the character (both `render.py` and `qa.py` report them). The same input still renders the exact same MP4 on Mac (measured: three renders, same md5).
