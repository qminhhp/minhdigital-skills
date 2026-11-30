---
name: fix-video
description: Fix a video that did not pass in exactly ONE round: read the user's saved rules and the check report, edit only the cards with problems in the plan file, rebuild (unchanged cards are reused so it is fast), check again and save each lesson as a dated rule. Use when the user says "fix this video", "adjust it following the check", "fix just these spots", or when the video check reports a failure.
---

# Fix the video in one round

Each fix round costs a whole build plus a check, so on the free plan **do only ONE round**. How to save quota: edit **only the cards that have a problem** in the plan file, do not rewrite the whole plan; the script rebuilds and reuses every scene that did not change.

Conventions: `<S>` = the folder that holds this SKILL.md; `<P>` = the project folder. Mac: `python3`, Windows: `python`. Before the first command run `ls "<S>/scripts"`.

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

1. Get the list of problems from the user, one per line with a second and a real description ("second 12: text over the face"), plus the [ ] items in `checks/.../report.md`. The user watching the video finds problems better than an AI guessing.
2. Begin the round (it prints `my-rules.md` and the check report and backs up the old plan; a second round is refused unless you add `--more`):
```
python3 "<S>/scripts/fix.py" begin "<P>/plans/<name>.json" --project "<P>"
```
   **Read the rules it prints and never break them again.**
3. Edit the plan: change `"text"`, `"scene"` (`"from"`, `"to"`, `"clip"`), `"position"` (`"top"`, `"middle"`, `"bottom"`) only on the cards with problems. Do not touch other cards.
4. Rebuild, check again and save the rules (one `--rule` per lesson, short and specific):
```
python3 "<S>/scripts/fix.py" finish "<P>/plans/<name>.json" --project "<P>" --rule "Never put text over a face in selfie shots"
```
5. Tell the user which cards changed and the new check result. **Stop**: no further round unless they ask.

For one more round: run step 2 again with `--more`, after asking the user, because it costs more quota.

## Output
- `plans/<name>.v1.json` (the old plan), `my-rules.md` (dated rules that later fixes read again), the new video in `export/`.

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
