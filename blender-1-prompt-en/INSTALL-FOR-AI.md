# Instructions for the AI (Claude Code, Antigravity, Codex): install the blender-1-prompt kit

The user pasted a prompt that sent you here. Do these steps in order. Talk to the user in plain, friendly English; they may be a beginner.

## 1. Check the folder

You must be in an empty folder or a project folder the user made for this: NOT the user's Home folder, NOT a drive root (`/`, `C:\`), NOT a system folder.
Run `pwd` (Windows: `cd`) and look. If it is Home or a root, stop and ask the user to make a new folder (for example `my-animation`), open you inside it, and paste the prompt again.

## 2. Pick the installer for this system

| System | Installer |
|---|---|
| Mac with an Apple chip (`uname -m` prints `arm64`) | `blender-1-prompt.sh` |
| Mac with an Intel chip (`uname -m` prints `x86_64`) | STOP. Blender 5.3 has no build for Intel Macs. Explain this kindly; do not try another Blender version. |
| Windows 10 or 11, 64-bit | `blender-1-prompt.ps1` (use PowerShell) |
| Linux | not supported yet; say so and stop |

(Vietnamese pack: the files are `blender-1-prompt-vi.sh` and `blender-1-prompt-vi.ps1`. The English pack, this one, uses the names in the table.)

## 3. Download the installer to a FILE, READ it, then run it

Never pipe a download into a shell. Download, open and read it, tell the user in two sentences what it does, then run it.

Mac:
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt.sh -o install-blender.sh
cat install-blender.sh
bash install-blender.sh
```
Windows (PowerShell):
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt.ps1 -OutFile install-blender.ps1
Get-Content .\install-blender.ps1
powershell -ExecutionPolicy Bypass -File .\install-blender.ps1
```
Tell the user BEFORE you run it: the installer downloads about 450 MB (Mac) or 550 MB (Windows), takes 1 to 10 minutes depending on the connection, and installs only inside this folder (no admin password, nothing in `~/.claude`, `~/.gemini`, `~/.codex`, no shell settings). Claude Code will ask permission to run the commands: they may say yes.
Use a long time limit for the command (at least 15 minutes) and wait for it to finish. Do not start other work in the meantime.
If your command tool has a shorter limit (Claude Code: 10 minutes at most), run it in the background with its output in a file, e.g. `bash install-blender.sh > install.log 2>&1` as a background command, and read `install.log` every minute until it shows `CÀI XONG / INSTALLED` or `NOT INSTALLED YET`. If the installer was cut off half way, simply run the same command again: it continues where it stopped.
On a Mac the FIRST start of Blender can take several minutes while macOS checks the app; the installer waits for it (up to 25 minutes) and prints a line saying so. Do not kill it and do not try to start Blender yourself in the meantime.

## 4. If the network breaks

Run exactly the same command again. Parts that were already downloaded are kept and the download resumes. Do not delete `.blender-ai` to "start clean" unless the installer says a file is corrupt.

## 5. Check the result

All of these must be true:
- the installer printed a box with `CÀI XONG / INSTALLED`;
- the file `.blender-ai/env.json` exists;
- the file `.claude/skills/blender-1-prompt/SKILL.md` exists (and `.agents/skills/blender-1-prompt/SKILL.md`);
- the smoke test works. Mac: `.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/smoke_test.py` ; Windows: `.blender-ai\venv\Scripts\python.exe .claude\skills\blender-1-prompt\tools\smoke_test.py`.
  It must print `SMOKE TEST OK` and write `ra/smoke_test.png`. Open that picture and check you really see a green floor with a red ball, a blue cube and a yellow cone. Tell the user what you saw and how many seconds one frame took.

If something fails, read the message, fix the cause inside the project folder, and run again. If you cannot fix it, tell the user exactly what failed (copy the message) and stop; do not install anything system-wide.

## 6. A skill with the same name already exists (exit code 3)

The installer never overwrites a different skill with the same name. If it ends with exit code 3 and the text "A SKILL WITH THE SAME NAME BUT A DIFFERENT VERSION EXISTS", ask the user whether to replace it. If yes, run the installer again with the environment variable `BLENDER_1P_THAY=1` (Mac: `BLENDER_1P_THAY=1 bash install-blender.sh`; PowerShell: `$env:BLENDER_1P_THAY = "1"` and then the same command). The old copy is kept in `.blender-ai/sao-luu-skill/`, nothing is lost.

## 7. Then do the job

Read `.claude/skills/blender-1-prompt/SKILL.md` (Antigravity or Codex: `.agents/skills/blender-1-prompt/SKILL.md`) completely, and do what the user asked in their prompt, following the skill: probe the API, render a draft, LOOK at the pictures, fix, render in pieces of at most 60 frames, encode with `encode.py`. If the user asked to see 3 frames first, show them and wait.

## Safety rules (always)

- Work only inside the project folder. Do not write to `~/.claude`, `~/.gemini`, `~/.codex`, `~/.agents`, `~/.config`.
- No `sudo`, no `brew`, no `winget`, no `pip install` into the system Python, no `npm -g`. Use the project's own Python (`.blender-ai/venv`).
- Run Blender only through `blender_run.py` of the skill. One Blender at a time.
- Do not publish, upload or send anything. Keep the content bright, friendly and daytime.
