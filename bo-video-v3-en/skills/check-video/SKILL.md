---
name: check-video
description: Check a finished video with the machine's measurements (size, 30 fps, loudness -14 LUFS, true peak, frozen frames, black frames, silence, text inside the vertical safe zone, spelling and content rules of the burned-in text, stray symbols such as * on screen, text contrast over the picture, clips of the right set, repeated shots) plus a few contact sheets so the AI can look for what a machine cannot see. Use when the user says "check the video", "test the video before posting", "is this video good enough", or right after a build.
---

# Check the finished video

The machine measures what can be measured and prints every result. **There is no self-given AI score**: a score the AI gives itself runs about a point higher than the real one, so you only look at the sheets for problems the machine cannot see and write them down by second.

Conventions: `<S>` = the folder that holds this SKILL.md; `<P>` = the project folder. `<PY>` = the pack's own Python: Mac `~/.edit-ai/venv/bin/python`, Windows `~\.edit-ai\venv\Scripts\python.exe` (type it exactly like that, not inside quotes; an older manual install without this folder uses `python3` on Mac, `python` on Windows). Do not use the Mac's built-in `python3`: it is version 3.9, too old. Before the first command run `ls "<S>/scripts"`.

## Permissions: ask normally, never tell the user to switch them off

The app shows a permission box ("Allow ...?") when you run a command. That box is the user's safety brake. Your rules:

- **Run commands normally and wait for the user to approve** ("Yes, allow this time"). Never pick the "always allow in every project" line.
- **NEVER tell the user to turn permission prompts off**, switch to Turbo/Auto mode or change permission settings to go faster. **NEVER use a flag that skips permissions** in any AI tool (for example `--dangerously-skip-permissions`).
- Each command does one thing and uses a full path inside the project folder, so the box is short and readable and a whole video needs only about 10 commands.
- A command was refused: tell the user what it was going to do, then ask. Do not look for a way around it.
- A box shows a path outside the project folder, or `rm`, or `sudo`: explain it plainly and advise the user to choose "No".

## Save quota (the free plan counts how much WORK the AI does)

- **No research.** Do not download videos to study them, do not search the web, do not read files outside this skill's list.
- **Do not open clips yourself.** Open only the contact sheets the scripts make (`analysis/sheet-*.jpg`, `checks/.../sheet-*.jpg`, `host/check-*.jpg`). Open each sheet once.
- **Write only what the script asks for**: a short text file or a small plan file. Copy the sample in `examples/` and edit it; do not write from scratch.
- **One step per chat.** When a step is done, tell the user to open a new chat.
- Pick a low thinking level ("Low") for filling the plan if the app lets you.
- **Fix at most one round.** If you catch yourself retrying a command more than three times: stop, read the last error, fix exactly one line, run once.

## Steps

1. Measure (one command per file; for both formats run it twice, one at a time):
```
<PY> "<S>/scripts/check-video.py" "<P>/export/<name>-9x16.mp4" --project "<P>"
```
   The machine checks: K1 size, K2 30 fps, K3 h264/yuv420p/has audio, K4 length matches the plan, K5 frozen picture over 1.6 s, K6 black frames, A1 loudness -14 LUFS (±1), A2 true peak, A3 silence over 2 s, C1 text inside the safe zone (vertical only: clear of the top bar, the buttons on the right and the caption area below), C2 readable text size, C3 text breaks no content rule, C4 spelling, **C5 no stray symbols (`*`, `_`, `` ` ``, `#`) in the text really burned into the picture**, **C6 the text has at least 3:1 contrast over the picture behind it (a dark band on a bright picture)**, **C7 every clip belongs to the video's set (topic)**, **C8 no piece of a clip is used twice (overlapping or less than 2 s apart in the source clip)**, **C9 no two shots look identical**. A video built by an older version (no scene data) shows [ ] on C5/C7/C8: rebuild it with the new version. Results go to `checks/<name>-<format>/report.md` and `result.json`.
2. **Open** the sheet printed at the end (`checks/<name>-<format>/sheet-01.jpg`, one tile per 1.5 s). Look only at these sheets; do not open the video. Look for: text over a face, wrong or accent-less text, a logo / price tag / licence plate in the picture, a finger pointing at the camera, repeated shots, jumpy cuts.
3. Tell the user exactly two things: (a) the machine result, each failed [ ] item with its number; (b) the problems you saw on the sheets, one per line with a second ("second 12: text over the face"). Do not give a score.
4. All passed: done. Problems: ask the user whether to fix, then go to skill **fix-video** (one round).

Exit code 0 = the machine checks passed, 1 = something failed.

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
- The video is under 5 seconds or unusually over 3 minutes.
- Two checks both report that they could not read a measurement.
