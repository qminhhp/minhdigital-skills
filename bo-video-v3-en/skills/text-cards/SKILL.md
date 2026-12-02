---
name: text-cards
description: Make a text-card video: scenes joined one after another, yellow text appearing one short line at a time, background music, exported in vertical 9:16 and horizontal 16:9 at -14 LUFS. Made for running clips but any topic works; it accepts scenes without people and photos. Use when the user says "make a text-card video", "a running video with text and music", "a 15-second video with short lines", after the clips were managed and analysed.
---

# Make a text-card video (type 1: running)

An 8-25 second video of 4-8 cards: each card is one scene and one short line of text (9 words at most), with background music. The machine places the text **away from faces** (if OpenCV is installed), cuts the scenes, mixes the music and measures -14 LUFS. You only write the lines.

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

## Steps

1. Needs: `source/` scanned, `analysis/` done (if not, the machine uses whole clips minus 0.4 s at each end), and a music track the user has the right to use in `music/`. Ask the user for the topic and the music file name if you do not have them.
2. Write `plans/lines.txt`: **one text card per line**, 4-8 lines, 9 words at most each, `*word*` makes a word yellow-highlighted, an optional `| tag` after a bar hints which scene to use. Copy the sample `examples/lines-text-cards.txt` and edit it. Never invent figures; figures come only from the user.
3. Make a draft plan (the machine splits scenes from the usable ranges, 2.5 s per card):
```
<PY> "<S>/scripts/build.py" draft --project "<P>" --name morning-run --type text-cards --lang en --lines plans/lines.txt --set <set-name> --music music/<track> --card-dur 2.5
```
   For an interior video or any content rules of your own add `--rules noi-that`.
4. Open `plans/morning-run.json` and skim it: only fix text or change the scene of a card that looks wrong (edit `"clip"`, `"from"`, `"to"`). For one format only, edit `"formats"`. Validate without building:
```
<PY> "<S>/scripts/build.py" check "<P>/plans/morning-run.json" --project "<P>"
```
   Errors come one per line: fix the plan file, never the script. Ask the user about the "TO CONFIRM" list (figures, unusual words).
5. Build (both formats; for one format add `--formats vertical` or `--formats horizontal`):
```
<PY> "<S>/scripts/build.py" build "<P>/plans/morning-run.json" --project "<P>"
```
   Output: `export/morning-run-9x16.mp4` and `export/morning-run-16x9.mp4`, about 1-2 minutes per format on an ordinary computer. It may look stuck but it is working; never start a second copy on top of it.
6. Give the user the two paths. Stop. Remind them to open a new chat and use **check-video**.

## Picture rules (for running videos)
No bare feet, no loose puffy jackets, no licence plates, no phone numbers. Only footage the user has the right to use.

## Output
- `plans/<name>.json`, `export/<name>-9x16.mp4`, `export/<name>-16x9.mp4`, `export/<name>-<format>.dung.json` (records the text and its place, for checking).

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
