# Blender in one prompt (version 1.0.0): the AI installs Blender and makes the animation

Paste ONE prompt into Claude Code or Antigravity, opened in an empty folder. The AI installs **Blender 5.3.1 (the official build)**, its own Python, ffmpeg and a skill that knows Blender 5.x, then makes your animation: a 2D Grease Pencil scene, or a 2.5D camera move out of one painting. Everything is installed **inside that folder**: no admin password, nothing in `~/.claude`, `~/.gemini` or `~/.codex`, no change to your shell settings. Delete the folder and it is gone.

This is the **English** edition (the AI talks to you in English and the skill is written in English). Vietnamese edition: [../blender-1-prompt-vi/](../blender-1-prompt-vi/).

## The prompt (copy, paste, press Enter)

Make a new empty folder, open Claude Code (or Antigravity) in it, and paste:

```
Install the "Blender 1 prompt" kit into this folder by following the instructions at
https://github.com/qminhhp/minhdigital-skills/tree/main/blender-1-prompt-en
(read the installer before you run it). When it is installed, make me a 2D animation
5 seconds long: a round bird standing on a log in a flower meadow, daytime, blinking,
breathing, one little hop, the grass swaying, the camera drifting gently.
Show me 3 frames before you export the video.
```

Change the scene to anything you like ("a small boat on a calm blue lake, daytime, ..."). The AI reads [INSTALL-FOR-AI.md](INSTALL-FOR-AI.md), downloads the installer, reads it, runs it, then reads the skill and works. Claude Code will ask your permission to run commands a few times: say yes to commands that stay in this folder.

## Install by hand (if you prefer to do it yourself)

Mac (Terminal):
```
mkdir my-animation && cd my-animation
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt.sh -o install-blender.sh
less install-blender.sh      (read it, press q)
bash install-blender.sh
```
Windows (PowerShell):
```
mkdir my-animation; cd my-animation
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt.ps1 -OutFile install-blender.ps1
notepad install-blender.ps1   (read it, close it)
powershell -ExecutionPolicy Bypass -File .\install-blender.ps1
```
When it says **INSTALLED**, test it (Mac: `.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/smoke_test.py`; Windows: `.blender-ai\venv\Scripts\python.exe .claude\skills\blender-1-prompt\tools\smoke_test.py`): a picture `ra/smoke_test.png` with a green floor, a red ball, a blue cube and a yellow cone must appear.

## What your computer needs

- **Mac with an Apple chip (M1 or newer).** Blender 5.3 has **no build for Intel Macs**, so the installer stops there with an explanation. **Windows 10 or 11, 64-bit.** Linux is not supported yet.
- About **3 GB of free disk space** in the project folder. The download is about **450 MB on Mac, 550 MB on Windows** (most of it is Blender itself; the rest is Python, libraries and ffmpeg); 3 to 10 minutes depending on your connection.
- No admin rights. No paid API key. No graphics card needed (EEVEE renders 2D and 2.5D scenes in about half a second to one second per frame on an Apple M1 Max; a weaker computer is slower: see the table).

## What the installer does, step by step

1. Finds out which system you have (Mac Apple chip or Windows 64-bit); stops with an explanation on anything else.
2. Downloads the official **Blender 5.3.1** from download.blender.org and checks its sha256. Mac: takes `Blender.app` out of the `.dmg`; Windows: unzips the portable build. It lands in `.blender-ai/blender/`.
3. Gets its own **Python 3.12** (through `uv`) and a virtual environment with numpy, Pillow and OpenCV (headless), plus a static **ffmpeg**: all in `.blender-ai/`.
4. Copies the skill into `.claude/skills/blender-1-prompt/` and `.agents/skills/blender-1-prompt/` of the project (never over a different skill with the same name: it stops and asks), writes `CLAUDE.md` and `AGENTS.md` (only when they do not exist yet), writes `.blender-ai/env.json`, makes the `ra/` output folder.
5. Prints **INSTALLED** and the test command. A download that breaks halfway is resumed when you run the same command again; what was already downloaded is kept.

## What was tried on which computer

| Computer | System | Result | Time to install | Test render (1 frame, EEVEE, 1920x1080) |
|---|---|---|---|---|
| Apple M1 Max, 32-core GPU | macOS 15 | exit code 0, `.blender-ai` = 1.3 GB, real `~/.claude` / `~/.gemini` untouched | 1 min 46 s (411 MB downloaded) | 6.0 s including Blender start-up (computer busy with other work) |
| Ryzen 5 3500 + GTX 1660 SUPER | Windows 11 | exit code 0, 1.5 GB | 46 s (534 MB downloaded) | 4.6 s including start-up (render itself 2.3 s) |
| Xeon 36 threads + GTX 750 (old card) | Windows 10 | exit code 0, 1.4 GB | 2 min 12 s (534 MB downloaded) | 15 s including start-up (render itself 9.3 s) |

Running the installer a second time downloads nothing (1 to 5 s). Tested on 22 Dec 2026 in throw-away folders; download times depend on the connection.

## Remove it

Delete the folders `.blender-ai`, `.claude/skills/blender-1-prompt` and `.agents/skills/blender-1-prompt` of the project (and `CLAUDE.md`, `AGENTS.md`, `ra/` if you want everything gone). Nothing else was touched.

## The seven traps of Blender 5.x that the skill already handles

Old Blender tutorials and AI answers break on Blender 5.x. The skill carries the fixes, measured on Blender 5.3.1:

1. Run Blender in the background, one at a time, through a lock, with a hard time limit and at most 60 frames per command.
2. Probe the real API with a tiny command before writing names (enum values and node sockets changed).
3. A Grease Pencil stroke is filled with colour only when `stroke.fill_id > 0` (otherwise the fill disappears silently).
4. Set `layer.use_lights = False` on every 2D layer (otherwise the picture is dark grey).
5. Convert sRGB colours to linear and use the `Standard` view transform (otherwise colours are too dark and flat).
6. After every change render a few frames, make a contact sheet and look at it (Defocus, glow, rim light, fills and masks can be wrong without any error).
7. Render in pieces, then encode the MP4 with exactly one ffmpeg command (landscape and vertical).

## Licence

The pack's code and documents: see [LICENSE.txt](LICENSE.txt) (use freely for your own work and channel; no resale). **Blender is not part of this pack and is not redistributed:** the installer downloads the official build from download.blender.org (Blender is free software under the GNU GPL). Python, uv, numpy, Pillow, OpenCV and ffmpeg are downloaded from their own official sources under their own licences. The three small sample images in the 2.5D example are demo pictures for this pack, for trying the example only.

## What has not been tried

Intel Mac (impossible: no Blender build), Linux, 8 GB computers, very old graphics drivers, antivirus programs that block downloads. Measure on your own computer with the test command before you start a long job.
