---
name: virtual-host
description: Make an interior video with a virtual host: write Google Flow prompts for a character (one consistent face, never points at the camera, modest clothing, no text in the scene), the user makes the clips in Flow, then cut the host in for 2 s at the start, 1.5 s in the middle and 2 s at the end around real product shots and one continuous voice-over. Use when the user says "make a video with a virtual host", "virtual presenter", "write Flow prompts for a character", "cut the character clips into my interior video".
---

# Make a video with a virtual host (type 3)

A product video where a virtual host appears **three very short times** (start, middle, end); the rest is real product footage and one continuous voice-over. The host clips are **made by the user in Google Flow**: this pack only writes the prompts and does the cutting, and **NEVER clicks Flow for them** (Google may block the account).

Be honest with the user before starting: Flow's free plan gives about 50 credits a day (about 5 Veo 3.1 Lite clips of 8 seconds), not carried over; **in Vietnam the clips carry a small watermark** (a star in the lower right corner), on the Pro plan too; at peak hours (9 pm to midnight Vietnam time) free users may not be able to generate; Flow's help page states nothing about commercial use. Flow help names only the Ultra 20x plan as unmarked; the Pro plan adds 1,000 credits a month but keeps the watermark. Figures read on 30 Nov and 2 Dec 2026, they may change.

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

## Three rules of the build machine: one set of clips, no repeated shots, clean text

- **One video uses clips of ONE set (topic).** A set = clips about the same topic: the name prefix (`sofa-01`, `run-03`) or a sub-folder of `raw-clips/` (`raw-clips/sofa/` becomes `sofa-01`...); the log `clip-log.csv` has a `set` column. If `source/` holds several sets, **ask the user which set this video is about**, then write `"set": "sofa"` in the plan (or `--set sofa` when drafting). The machine refuses clips from outside the set (for example a running clip slipping into a sofa video). Only when the user really wants it, set `"allow-other-set": true`.
- **No repeated shots.** Two scenes must not use the same clip if the two ranges overlap or sit less than 2 seconds apart in the source clip (a slow pan looks identical a few seconds later). The machine reports "Repeated shot" and stops; fix it by switching to another clip or range of the set. Out of unused footage: tell the user (add clips to the set, shorten the script); only if they agree set `"allow-repeat": true`. One long shot cut in two back to back does not count as a repeat.
- **On-screen text uses only `*word*` to turn a word yellow.** No other markdown (`**bold**`, `_italic_`, `` `code` ``, `#`, bullets). The machine cleans it and prints a NOTE, but write it clean from the start.
- **Text gets a dark band by itself when the picture behind it is bright** (white text over a white table is hard to read); check-video measures the contrast of the text against the picture behind it.

## Part A: write the Flow prompts, then STOP

1. Ask the user about the character: age, hair, face, modest clothing, the setting. The character is invented; **never use a real person's face without permission**.
2. Write `host/host-shots.json` (copy `examples/host-shots.json`): `"character"` with `"desc"` (English, 1-2 sentences) and `"outfit"`; `"shots"` = 3 shots `open`, `middle`, `close`, each with a short English `"action"`, for example: stands next to the dining table, opens one palm towards the table, smiles. **Write only the action**; the machine adds the safety rules.
3. Run:
```
<PY> "<S>/scripts/host-prompts.py" prompts host/host-shots.json --project "<P>"
```
   The machine rejects actions with: pointing, speaking, text/signs/logos, revealing clothing. On an error, rewrite the action.
4. It writes `host/flow-prompts.txt` (one image prompt + one prompt per clip) and `host/flow-guide.txt` (the click-by-click steps in Flow). Hand both to the user.
5. **STOP.** Say: "Make the character image and the 3 clips in Flow following the guide, download them as kol-1.mp4, kol-2.mp4, kol-3.mp4 into the host/ folder, then tell me 'downloaded'." Remind them to open a new chat for part B.

## Part B: cut it together (after the user says "downloaded")

1. Check the clips: the machine finds where real motion starts, cuts the page-flip effect Veo sometimes adds at the end, and makes check images:
```
<PY> "<S>/scripts/host-check.py" --project "<P>"
```
2. **Open** `host/check-kol-1.jpg`... (one tile every half second) and look for: a finger pointing straight at the camera, strange text or logos in the scene, extra fingers, a distorted face. Leave a bad clip out of the later steps (or ask the user to make it again).
3. Write the lines following skill **voiceover** (its steps 2, 3 and 4: 6-8 lines, the user approves, make the voice). Then draft the product video:
```
<PY> "<S>/scripts/build.py" draft --project "<P>" --name interior-host --type host --lang en --lines plans/lines.txt --set <set-name> --music music/<track> --rules noi-that
```
4. Put the host in (2 s at the start, 1.5 s in the middle, 2 s at the end; the voice-over keeps running whatever the picture does):
```
<PY> "<S>/scripts/host-prompts.py" insert plans/interior-host.json --host kol-1,kol-2,kol-3 --project "<P>"
```
5. Build both formats:
```
<PY> "<S>/scripts/build.py" build "<P>/plans/interior-host.json" --project "<P>"
```
   Vertical clips in the horizontal format are centred over a blurred copy of the same shot. The host should stay under about half of the running time (the machine warns when over).
6. Give the paths; remind the user to open a new chat and use **check-video**.

## Picture rules
No "AI" or "made by AI" text on screen. Never points at the camera, modest clothing. The character is invented or used with permission.

## Output
- `host/flow-prompts.txt`, `host/flow-guide.txt`, `host/kiem.json`, `host/check-*.jpg`, `plans/<name>.json`, `export/<name>-9x16.mp4`, `export/<name>-16x9.mp4`.

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
- The user has no Flow clips: do not go on; point to the 0-cost fallback of skill **auto-host** (a still character picture with motion).
