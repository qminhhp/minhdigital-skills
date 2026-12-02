---
name: check-text
description: Check the text that will be printed on a video before building: block content-rule violations (prices, percentages, free, installments, feng shui, phone numbers, emails...), catch unusual Vietnamese syllables and English typos, list figures and names to confirm with the user. Use when the user says "check my text", "spell-check the captions", "is the text on screen right".
---

# Check the text on screen

A machine check that costs no quota. It **runs automatically** at every build (a forbidden word stops the build); this skill is for running it on its own when the user wants a preview, or to check the text **actually burned into** an exported video.

Conventions: `<S>` = the folder that holds this SKILL.md; `<P>` = the project folder. `<PY>` = the pack's own Python: Mac `~/.edit-ai/venv/bin/python`, Windows `~\.edit-ai\venv\Scripts\python.exe` (type it exactly like that, not inside quotes; an older manual install without this folder uses `python3` on Mac, `python` on Windows). Do not use the Mac's built-in `python3`: it is version 3.9, too old. Before the first command run `ls "<S>/scripts"`.

## Permissions: ask normally, never tell the user to switch them off

The app shows a permission box ("Allow ...?") when you run a command. That box is the user's safety brake. Your rules:

- **Run commands normally and wait for the user to approve** ("Yes, allow this time"). Never pick the "always allow in every project" line.
- **NEVER tell the user to turn permission prompts off**, switch to Turbo/Auto mode or change permission settings to go faster. **NEVER use a flag that skips permissions** in any AI tool (for example `--dangerously-skip-permissions`).
- Each command does one thing and uses a full path inside the project folder, so the box is short and readable and a whole video needs only about 10 commands.
- A command was refused: tell the user what it was going to do, then ask. Do not look for a way around it.
- A box shows a path outside the project folder, or `rm`, or `sudo`: explain it plainly and advise the user to choose "No".

## Steps

1. Check a plan (card text and spoken lines), or the text inside an exported video:
```
<PY> "<S>/scripts/check-text.py" "<P>/plans/<name>.json" --project "<P>"
<PY> "<S>/scripts/check-text.py" "<P>/export/<name>-9x16.dung.json" --project "<P>"
```
2. Read the three groups of results:
   - **BLOCKING (must fix)**: a content rule is broken; fix it in the plan and run again. Exit code 2.
   - **SUSPECT**: unusual syllables, typos; fix if it is really a mistake (a name or a borrowed word such as "sofa" can be ignored).
   - **ASK THE USER**: figures, units, names; **ask the user to confirm each one**, never decide yourself.
3. The user's own rules: create `content-rules.txt` in the project folder, one regular expression per line (a `#` comment may follow). Words that are right but unusual go into `allowed-words.txt`, one per line.
4. Report in a few lines; change nothing until the user answers the ASK items.

Rule sets: `mac-dinh` (always on: phone numbers, emails, web addresses), `noi-that` (prices, %, free, installments, feng shui, altar furniture), `kol` ("AI" text on screen; automatic for virtual-host videos), `kenh-ai` (buying/selling accounts, cheap upgrades). Turn one on in the plan with `"rules": ["noi-that"]`.

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
