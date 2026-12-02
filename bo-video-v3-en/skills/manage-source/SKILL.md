---
name: manage-source
description: Scan the user's raw clip and photo folder, make neutral-named copies (the originals are untouched), write a clip log and light preview copies so the later steps are fast. Use when the user says "manage my clips", "scan my clips", "rename my clips", "log my footage", after the clips were copied into the project's raw-clips folder.
---

# Manage your raw clips and photos

Job: turn `raw-clips/` into `source/` (standard names `clip-01`, `clip-02`... or a prefix you choose), `clip-log.csv` (the log) and `previews/` (640-pixel copies so later steps read fast). Clips and photos both work. **Never delete, rename or move the user's originals**: this skill only makes copies (or hard links on the same drive).

Conventions: `<S>` = the folder that holds this SKILL.md; `<P>` = the project folder. `<PY>` = the pack's own Python: Mac `~/.edit-ai/venv/bin/python`, Windows `~\.edit-ai\venv\Scripts\python.exe` (type it exactly like that, not inside quotes; an older manual install without this folder uses `python3` on Mac, `python` on Windows). Do not use the Mac's built-in `python3`: it is version 3.9, too old. Take the `<S>` path verbatim from the skill list; before the first command run `ls "<S>/scripts"`.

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

1. Check the project has `raw-clips/` with real files in it (not shortcuts to an external drive).
2. Scan, with a prefix that matches the content (`run`, `sofa`, `table`, `clip`...). The new names show on screen and in the log, so they must be clean: no company, customer or product-code names.
```
<PY> "<S>/scripts/scan.py" --project "<P>" --prefix run
```
   **Several topics in one project** (for example sofa clips mixed with running clips): put each topic in ONE sub-folder of `raw-clips/` (`raw-clips/sofa/`, `raw-clips/run/`). The new names follow the sub-folder (`sofa-01`, `run-01`...) and the log gets a `set` column. From then on each video uses clips of ONE set only; the build machine refuses clips from outside the set.
3. Read the summary: how many clips, how many photos, the warnings column (clips under 1.5 s, low resolution).
4. Tell the user in one sentence: "N clips and M photos are in source/, the log is clip-log.csv." Remind them to open a new chat for **analyse-source**.

If there are very many clips and the machine is slow, add `--no-preview`; later steps then read the originals directly, which is slower.

## Output
- `source/` standard-named copies; `clip-log.csv` (id, original name, kind, length, size, fps, shot time, warnings); `previews/` light copies.

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
- `raw-clips/` is empty, or holds only shortcuts.
- Some file is reported "cannot read": ask the user whether to skip it.
