---
name: analyse-source
description: Read clips and photos in a quota-saving way. The script measures brightness, shake and duplicates, drops the bad slots, then makes SPARSE contact sheets (one frame every 2 seconds) of what is left; the AI only looks at the sheets and fills in short descriptions. Use when the user says "analyse my clips", "read my clips", "look at my footage", "make a text version of the clips", after the manage-clips step.
---

# Analyse clips in a quota-saving way

Making the AI read pictures is the heaviest part of the whole workflow, so this skill pushes almost all of it to a script: it cuts each clip into 2-second slots, measures brightness and shake, finds duplicate shots across clips, **drops dark, very shaky and duplicate slots**, and puts what remains on small sheets (12 tiles per sheet, one frame per 2 seconds). You only **look at the sheets and fill in a few words**. Speech is not transcribed (no speech recognition) unless the user asks. Photos work too: one tile per photo.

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

1. Make the sheets (one command, measured by the machine, costs no quota):
```
<PY> "<S>/scripts/sheets.py" --project "<P>"
```
   Too many clips (more than about 6 sheets): ask the user which clips they will use, then run again with `--only run-01,run-03`. Add `--dense` (one frame per second, costs more) only if the user asks for a close look.
2. **Open each sheet** `analysis/sheet-NN.jpg` (and `sheet-photos-NN.jpg` if there are photos). Every tile says `id @second`. Do not open any other clip.
3. In EACH file `analysis/<id>.json`, edit EXACTLY these fields and leave the numbers alone:
   - `"desc"`: one sentence for the whole clip (what scene, what angle), at least 8 characters.
   - `"tag"` of each slot: 1-3 short tags (`run`, `road`, `sofa`, `wood`, `feet`, `wide`...) so the build step can pick scenes that fit the words.
   - A slot you see is bad but the machine kept (logo, price tag, licence plate, phone number, a stranger's face, a finger pointing at the camera, blur): set `"usable": false` and write the reason in that slot's `"desc"`.
   - Slots the machine dropped (`"auto"` is not `ok`) stay as they are.
4. Merge and check:
```
<PY> "<S>/scripts/merge.py" --project "<P>"
```
   Errors come one per line (missing description...): fix exactly that line and run again. On success it writes `source-text.md`.
5. Tell the user in one sentence: "N usable ranges, M seconds in total." Remind them to open a new chat for the build step.

## Output
- `analysis/<id>.json` (measurements + descriptions), `analysis/sheet-*.jpg`, `source-text.md` (table of usable ranges).

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
