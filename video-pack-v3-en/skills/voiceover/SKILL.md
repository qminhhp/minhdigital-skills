---
name: voiceover
description: Make an interior (or product, or any intro) video with a voice-over: the AI writes short lines the user approves, the voice comes from the user's own recording (recommended), their own voice made with OmniVoice on a free Google Colab GPU (easiest for beginners) or on their computer, ready-made voice files cau-01.wav..., or Gemini (if they have an AI Studio key), then scenes follow each sentence, captions appear in chunks, music ducks under speech, exported in vertical 9:16 and horizontal 16:9. Use when the user says "make a video with a voice-over", "a product intro video with narration", "interior video with a spoken script", after the clips were managed and analysed.
---

# Make a video with a voice-over (type 2: interior)

From a text file of lines (one sentence per line) to a video: voice, scenes matched to each sentence, captions in chunks of 4-5 words, background music that ducks under speech, -14 LUFS, both formats in one build. You write the lines, **the user approves them before any voice is made**.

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

1. **Needs**: `source/` scanned and `analysis/` done, a music track the user may use in `music/`. Ask the user: which product, 6-8 things to say (material, how it feels, which room it suits...), and where the voice comes from (record / Colab / ready-made / OmniVoice on the computer / Gemini: read the "Voice" section below and be honest about the pros and cons of each).
2. **Write the lines** into `plans/lines.txt`: 6-8 sentences, one per line, 8-16 words each, natural spoken English. After a `|` you may add a scene tag (`material`, `wide`, `armrest`...) taken from `source-text.md`. `*word*` highlights a word in the caption. Copy the sample `examples/lines-interior.txt`.
   - **Write only what the user told you or what is visible in the clips.** Never invent specs (sizes, origin, durability).
   - Interior videos: no prices, no percentages, no "free", no installments, no feng shui, no altar furniture. Avoid words a machine-made voice reads badly (foreign names, symbols).
3. **STOP: let the user re-read the lines.** Say plainly "the AI can invent specs, please read every sentence". Continue only when they agree (they may edit `lines.txt` by hand).
4. **Make the voice first** (the real length of the voice decides each scene's length). Run ONE line, the way the user chose (read the "Voice" section below):
```
<PY> "<S>/scripts/voice.py" plans/lines.txt --lang en --mode own --project "<P>"
<PY> "<S>/scripts/voice.py" plans/lines.txt --lang en --mode colab --project "<P>"
<PY> "<S>/scripts/voice.py" plans/lines.txt --lang en --mode ready --project "<P>"
<PY> "<S>/scripts/voice.py" plans/lines.txt --lang en --mode omnivoice --project "<P>"
<PY> "<S>/scripts/voice.py" plans/lines.txt --lang en --mode gemini --project "<P>"
```
   Output: `voice/cau-01.wav`... Ask the user to listen to the first file (by ear; do not ask the AI to listen).
5. **Draft the plan** (the machine splits scenes by the voice length and the tags, costs no quota):
```
<PY> "<S>/scripts/build.py" draft --project "<P>" --name interior --type voiceover --lang en --lines plans/lines.txt --set <set-name> --music music/<track> --rules noi-that
```
6. **Check, then build.** The check prints the "TO CONFIRM" list (figures, unusual words: ask the user) and stops on a forbidden word:
```
<PY> "<S>/scripts/build.py" check "<P>/plans/interior.json" --project "<P>"
<PY> "<S>/scripts/build.py" build "<P>/plans/interior.json" --project "<P>"
```
   Output: `export/interior-9x16.mp4` and `export/interior-16x9.mp4`. It can take a few minutes: it may look stuck but it is working; never start a second copy on top. Changed a line after the voice was made: run `voice.py ... --redo` for the changed sentences.
7. Give the user the paths; remind them to open a new chat and use **check-video**.

## Voice
Suggested order: (1) record it yourself, (2) Colab (your own voice, made on Google's free GPU: easiest for beginners), (3) ready-made files, (4) OmniVoice on the computer, (5) Gemini. Ask the user which one they want and be honest about the pros and cons.

**(1) own (record it yourself), recommended**: the user records with a phone, about half a second of silence between sentences, and puts ONE file in `voice/` (the machine splits it at the pauses and tells you if the number of parts differs from the number of sentences), or one file per sentence `cau-01.wav`, `cau-02.wav`... Record somewhere quiet, in the order of the lines. The most real, costs nothing, no data leaves the computer.

**(2) colab (YOUR OWN voice, made with OmniVoice on a free Google Colab T4 GPU), easiest for beginners**: the machine uses Google's official Colab command-line tool, asks for a VM, makes the voice, downloads `cau-01.wav`... into `voice/` and STOPS the VM by itself. The user's computer does not download the 7 GB voice model.
- Needs: a Google (Gmail) account and a voice sample exactly as in (4) below: `voice/sample/sample.wav` (or a file `voice/voice-sample.wav` straight in `voice/`), with the sample text `sample.txt` / `voice-sample.txt` next to it (recommended; without it the VM listens to the sample itself, about 1 minute longer).
- **Sign in to Colab ONCE** (never ask for the Gmail password):
```
<PY> "<S>/scripts/voice.py" --colab-login --project "<P>"
```
  It prints a link. Give the user the link EXACTLY and say: "Open this link, pick your Gmail account, click Continue / Allow. Google shows a code: click the copy button and paste it into the chat for me." When they paste it, run:
```
<PY> "<S>/scripts/voice.py" --colab-code "<CODE>" --project "<P>"
```
  "SIGNED IN TO COLAB" means done. A code works once, expires in a few minutes and is useless on another computer. "Google did not accept this code": run the sign-in command again for a new link. A user who prefers to do it in Terminal/PowerShell: paste the sign-in command with `--ask-code` there, it asks for the code right there. When the AI runs the sign-in command it NEVER adds `--ask-code` (the command would sit waiting and the code pasted into the chat would stay queued). The first time, the command installs the Colab tool into `~/.edit-ai` (about 1 minute), nothing system-wide. Sign out: delete the file `~/.edit-ai/colab/token.json`.
- **Make the voice**: the `--mode colab` line in step 4. It runs for a few minutes and prints its progress ("asking for a VM", "installing OmniVoice", "sentence 1/7"...); never start a second command on top. Measured 03/12/2026 (free Colab, T4): the whole 7-sentence command took about 7 minutes: 4.5 minutes waiting for Google to hand out a GPU VM (up to 10 when busy), almost 1 minute installing OmniVoice, 36 s to download and load the voice model, only 15 s for the 7 sentences; the VM ran about 2.5 minutes in all, then was stopped. A free account is not charged compute units (still 0.00).
- Be honest: the voice sample and the lines are sent to the Colab VM in the user's own Google account. The free GPU has a daily limit Google does not publish; when it runs out the machine says "Free Colab has no GPU machine for you right now": try again in 30-60 minutes, or switch to (4). **One session per account at a time; never make extra accounts to get around the limit.** If another Colab tab is running in the browser, the command stops and says so: ask the user to disconnect that tab first. Only use the user's own voice or the voice of someone who agreed.

**(3) ready (voice files you already have)**: the user already has `cau-01.wav`, `cau-02.wav`... (for example made with the Colab notebook in the browser, the fallback when the Colab command does not work; or recorded sentence by sentence). Ask them to copy the files **straight into `voice/`** (not in a sub-folder, names unchanged), one file per line of `lines.txt`, in order. The `--mode ready` line only checks that every file is there, converts to 48 kHz, trims silence and levels them; **no new voice is made, nothing is sent anywhere**. A missing file is named in the error. A line changed after the voice was made must be re-made where it was made.

**(4) omnivoice (YOUR OWN voice, made right on your computer, free)**: the user records ONE 10-20 s sample and the machine reads all the lines in that voice (the OmniVoice engine, Apache-2.0 licence, inside minhdigital's "Tao giong" app).
- Recording the sample: speak continuously and naturally, somewhere quiet, no music, about half a second of silence at the start and the end. Copy it to `voice/sample/sample.wav` (m4a, mp3 also fine). Better type exactly what was said into `voice/sample/sample.txt` (one line); without it the machine listens to the sample itself and downloads about 1.6 GB more.
- The sample must be cut on word boundaries: start inside the silence before the first word, end after the last word has fully died away. Cut mid-word and every sentence made afterwards gets a stray "uh" at its start. The machine cuts at the pauses and fades both ends; a sample longer than 22 s without `sample.txt` makes it pick an 8-14 s span itself; with `sample.txt` the sample must be exactly the 10-20 s whose text you wrote.
- Not installed yet: the command prints a one-line installer (Mac: `cai-v3.sh`, Windows: `cai-win-v3b.ps1`, from the GitHub repo qminhhp/minhdigital-skills, installs into `~/TaoGiong`, no admin rights). Tell the user it downloads about 7 GB and needs 15 GB of free disk, and to read the installer before running it. Installed elsewhere: set `OMNIVOICE_PYTHON` to its python.
- Be honest: free; runs entirely on the computer, no text or voice is sent out; no graphics card needed; only use your own voice or the voice of someone who agreed. Speed (measured 01/12/2026): an Apple-silicon Mac takes about 8 s per sentence (model already downloaded); a CPU-only Windows PC (36-thread Xeon, 24 threads used) takes about 85 s per sentence, so an 8-sentence video takes about 12 minutes, plus the one-time model download; a 16 GB RAM machine has worked, less has not been tried. A machine-made voice sometimes mispronounces a tone or an unusual word (3 to 7 Vietnamese sentences measured: the speech-to-text re-check matched the text at 0.88 to 0.97, some sentences with a wrong tone); tell the user to listen to every sentence by ear and redo the ones they do not like. One command at a time, never start a second on top.
- Not happy with a sentence: `--redo` (makes the whole set again with a new random voice take), or delete just the `cau-NN.wav` files to redo and run the command again.

**(5) gemini (only if the user already has an AI Studio key; free with conditions)**:
- The user's OWN Google AI Studio key, from aistudio.google.com: Projects page, create a NEW project, then Create API key inside it. **The project must NOT have a billing account**; the API Keys page must show "Free tier". Never use a key from a project that has billing. **They save the key themselves in the file `~/.edit-ai/aistudio-key.txt`** (one line; Windows: `%USERPROFILE%\.edit-ai\aistudio-key.txt`). **Never ask the user to paste the key into the chat, never print the key, never write it into the project.**
- Linking billing means you are charged from the first call: $0.0135 per minute of voice (Flash TTS; Flash-Lite $0.009/min) through 2026, doubling on 1 Jan 2027.
- On the free tier Google may use the text you send to improve its products: send nothing private. Limit measured 01/12/2026: about 10 requests per day per model (the message says "limit: 10 requests per day on Free Tier"), enough for one 8-sentence video a day. When it runs out, wait or use `--model lite` (another model, its own quota); finished sentences are kept.
- Pick the voice with `--voice Kore` (default), the style with `--style "warm and calm"`, the model with `--model flash` (default, `gemini-3.8-flash-tts`) or `--model lite`. Test of 10 Vietnamese and 10 English sentences: the speech-to-text re-check matched the text at about 0.95 (Vietnamese) and 0.99 (English), 5-10 s per sentence.

## Output
- `voice/cau-NN.wav`, `plans/<name>.json`, `export/<name>-9x16.mp4`, `export/<name>-16x9.mp4`, `export/<name>-<format>.dung.json`.

## Stop and ask the user when

- A script fails and you do not understand it after one fix.
- A contact sheet shows a stranger's face, a licence plate, a phone number, a price tag, a logo, or a screen with personal information.
- The user says "it's fine" while the machine says it is not: write down what they said and do not change the measurements.
- The machine says "key missing" with gemini: tell the user how to save the key themselves; never ask them to send it to you.
- The machine says OmniVoice or the voice sample is missing: follow the message in the error, and do not install anything until the user agrees to the download of about 7 GB.
- The machine says "NOT SIGNED IN TO COLAB": do exactly the two sign-in steps in (2); never ask for a password, never open the browser for the user.
- The machine says "no free GPU" or "another VM session running": stop, read that sentence to the user, do not retry in a loop.
