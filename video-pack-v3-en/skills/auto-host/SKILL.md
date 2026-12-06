---
name: auto-host
description: Make a virtual-host video almost automatically from ONE topic line: the AI writes 6-8 lines and the character's actions, scripts make the voice and the Flow prompts and then STOP exactly once so the user can make the clips in Flow, then assemble and export vertical and horizontal. A 0-cost mode uses a still character picture with slow motion instead of clips. Use when the user says "make an automated virtual host video", "just give a topic and make the whole video", "make many virtual-host videos".
---

# Automated virtual host from one topic line (type 4)

One topic line in, one video out: the lines, the Flow prompts, the voice, the assembly, captions, music, both formats. **Only ONE step cannot be automated**: making the clips in Google Flow, because the free plan has no API and letting a bot click it risks a block. The user clicks a few times, the machine does the rest. 50 credits a day means about 1-2 host videos a day (2-4 clips each), and in Vietnam the clips carry a small watermark, on the Pro plan too (say so).

**0-cost mode**: no credits, or no wish for a watermark: use `"mode": "still"`: a character picture (made with Nano Banana in Flow, which costs no credits for images, or a picture the user may use) with slow motion, the voice-over and captions. Tell viewers plainly that it is not a real person speaking.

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

## Part A: prepare, then STOP exactly once

1. Ask the user: the topic, the character (1-2 English sentences, modest clothing), where the voice comes from (see skill **voiceover**), mode `flow` or `still`, and whether there are cutaway clips in `source/`.
2. Write `host/auto-host.json` (copy `examples/auto-host.json`): `"name"`, `"topic"`, `"language"`, `"lines"` (6-8 sentences, 8-16 words each, **the user approves them**), `"character"` + `"shots"` (3 short English actions) for mode flow, `"music"`, `"rules"`, `"set"` (the set of product clips in `source/`, e.g. `"dining"`: the machine inserts shots of that set every third line; to choose them yourself add `"cutaways": ["dining-01", ...]`). The lines say only what the user supplied; never invent figures.
3. Run:
```
<PY> "<S>/scripts/auto-host.py" prepare host/auto-host.json --project "<P>" --voice-mode own
```
   (`--voice-mode own`, `colab`, `co-san` (ready-made files), `omnivoice` or `gemini` as chosen; `colab` needs a one-time sign-in as in the voiceover skill, part (2)). The machine checks the lines (blocks forbidden words), makes the voice, writes `host/flow-prompts.txt` and `host/flow-guide.txt`, then prints "STOPPED".
4. **STOP.** Tell the user: "Make the clips in Flow following host/flow-guide.txt, download kol-1.mp4, kol-2.mp4, kol-3.mp4 into the host/ folder, then tell me 'downloaded'." Mode still: no Flow, only the character picture in `host/`.

## Part B: assemble (the user says "downloaded")

```
<PY> "<S>/scripts/auto-host.py" assemble host/auto-host.json --project "<P>"
```
The machine checks the clips, builds the plan (re-using a HOST clip with a different crop when they run out; a cutaway every third sentence, taken only from the ONE set written in `"set"` and never repeating a range) and builds both formats. Then **open** `host/check-*.jpg` (a finger pointing at the camera, strange text/logos) and use skill **check-video** in a new chat.

Many videos: change `"name"`, `"topic"` and `"lines"` in a new `auto-host.json`, keep the character; every new video needs new Flow clips (or use mode still, no credits).

## Picture rules
Never points at the camera, modest clothing, no "AI" text on screen, no speech inside the clip (the voice-over is added later), the character is invented or used with permission.

## Output
- `host/auto-host.json`, `voice/cau-NN.wav`, `host/flow-prompts.txt`, `plans/<name>.json`, `export/<name>-9x16.mp4`, `export/<name>-16x9.mp4`.

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
- The user says "downloaded" but there are no checked clips: the machine says so; do not guess, ask them.
