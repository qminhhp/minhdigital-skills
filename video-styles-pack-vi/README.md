# Video styles made with code (version 1.0.0): 16 named styles

![The 16 styles, one frame from each sample video](styles-grid.jpg)

One skill for Antigravity (and Claude Code, Codex). Pick a topic and one of **16 named visual styles** (stick people in a 3D world, x-ray cutaway, whiteboard marker, blueprint, newsprint, picture book, shadow theatre, rubber-hose cartoon, comic list, voxel world, glossy objects, and more). Every style ships a **working sample scene (`canh.js`) that was rendered and checked**: the AI copies it and edits it for your topic instead of writing a whole app, so it uses little AI quota and the result really looks like the style. One deterministic machine adds the voice, word-timed subtitles, synthesised music at -14 LUFS, exports a vertical 1080x1920 or landscape 1920x1080 MP4 and checks it by numbers. It runs on your computer: **no credits, no watermark, nothing locked, no need to like or comment** - the zip is a free download.

This is the **Vietnamese** edition (the AI talks to you, the sample scripts and the voice language are Vietnamese). Vietnamese README: [README.vi.md](README.vi.md).

## One-line install (project-level: everything stays in one folder)
Mac / Linux (Terminal; Linux is not tested):
```
mkdir video-styles && cd video-styles
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.sh -o install-styles.sh
less install-styles.sh      (read it, press q)
bash install-styles.sh
```
Windows (PowerShell):
```
mkdir video-styles; cd video-styles
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.ps1 -OutFile install-styles.ps1
notepad install-styles.ps1   (read it, close it)
powershell -ExecutionPolicy Bypass -File .\install-styles.ps1
```
The installer fetches Python 3.12, the libraries, ffmpeg and (only without Chrome/Edge) a private Chromium into the project's `.video-3d` (shared with the video-3d-code skill if you install both: nothing is downloaded twice); the skill goes to `.agents/skills/video-styles-vi`; an `AGENTS.md` is added. It does NOT write to `~/.gemini`, `~/.claude`, `~/.codex`; no admin password; it NEVER overwrites a same-named skill or an existing AGENTS.md. Downloads are checked against sha256.

After install: open Antigravity, click Add Folder and pick this folder, then type: "Use the video-styles-vi skill, check my computer and then make a video in one of the styles".

Manual install: with Python 3.10+ and ffmpeg already on the computer, inside the project folder run `python3 install.py --in-project .`. Uninstall: delete `.agents/skills/video-styles-vi` (and `.video-3d` when no other skill uses it).

## What your computer needs
- Mac (Apple chip tested; Intel Mac not tried) or Windows 10/11. No admin rights.
- **No discrete graphics card needed**: the sample videos were also rendered on an Apple-silicon Mac (integrated graphics; about 25 s of processing per second of video while the Mac was busy with other work). A graphics card makes it faster: 3.2-4.9 s per video second with a GTX 1660 SUPER. Not tried: a PC with only Intel integrated graphics.
- **Disk: about 460 MB per project on a Mac, about 565 MB on Windows** (measured: the private runtime `.video-3d` is about 450 MB on the Mac and 555 MB on Windows, the skill about 8 MB; the installer downloads about 70 MB on the Mac and 135 MB on Windows, plus the Python libraries; a fresh install took 14 s on the Mac and about a minute on Windows). Memory use was not measured; not tried on 8 GB computers.
- Google Chrome or Edge is used when present (hidden, never a window); otherwise a private Chromium is downloaded.

## The 16 styles
Score = the AI's own rating "can you tell the style from a 160 px thumbnail", **n = 1 sample video per style, no second rater**; PASS = 7 or more. Details and the remaining flaws of each sample: `styles/<name>/STYLE.md` and `styles/<name>/score.json`. The sample MP4 files are on the release page (kept out of the zip to keep it small).

| Style | Looks like | Status | Score | Sample topic |
|---|---|---|---|---|
| `stick-world` | Flat ink stick people in a bright 3D cartoon world with ink outlines, pop-word yellow subtitles | PASS | 8.5 | Why is the sky blue? |
| `xray-cutaway` | A machine in a bright studio turns to x-ray glass; brass gears mesh, cyan energy, callouts, slow-mo 4x/16x | PASS | 8.0 | What is inside a wind-up toy car? |
| `whiteboard-marker` | Cream paper, marker lines drawing themselves, 4 colours, hand lettering, a moving pen | PASS | 8.2 (VI 8.0) | A tree is built from thin air |
| `blueprint-explainer` | Navy engineering sheet with a fine grid, lines that draw themselves, orange dimension arrows, a big counter that changes with the spoken word | PASS | 7.5 | How many people to hold hands around the Earth? |
| `newsprint-editorial` | Cream newsprint, bold serif headlines, a yellow highlighter bar that follows the words, cut-paper shapes, charts that draw themselves | PASS | 8.0 | Why do we need a leap year? |
| `blocky-world` | A bright daytime world built from cubes: boxy characters, voxel trees and houses, a game-style flying camera | PASS | 7.5 | Why do we build houses with triangle roofs? |
| `glossy-satisfying` | Shiny glossy objects in a pastel studio with a mirror floor: macro close-ups, parts sliding into place, clean cross-sections | PASS | 7.0 | Inside a pencil sharpener |
| `paper-parallax` | A 2.5D picture book: layered watercolour-and-ink paintings, paper cut-out characters, a slow parallax camera | PASS | 7.8 | How does one tiny seed become a whole forest? |
| `shadow-theater` | Shadow-puppet show on a bright warm paper screen: black jointed silhouettes with lace holes, translucent coloured water | PASS | 8.0 | The thirsty crow and the pitcher |
| `rubber-hose` | 1930s rubber-hose cartoon in bright pastels: noodle limbs, white mitts, thick boiling ink lines, bouncing on the beat | PASS | 8.5 | Why does bread rise? |
| `comic-listicle` | A numbered list as a roughly drawn comic: shaky outlines, flat colour, #1 #2 #3 badges, loud banners, speech bubbles | PASS | 8.5 | 3 everyday things invented by accident |
| `clay-stopmotion` | A plasticine world shot frame by frame: lumpy clay objects with fingerprints, 12 frames per second, a small hand-nudged wobble | PASS | 7.5 | Why does popcorn pop? |
| `toy-city` | A miniature toy town from high above with a tilt-shift blur: pastel daylight, rounded blocks, little cars on lanes, clean info pins | PASS | 8.0 | How does a roundabout keep traffic moving? |
| `pixel-retro` | A bright 8/16-bit game world on a tiny canvas blown up with hard pixels: 16 colours, hero sprite, scrolling meadow, game menus | PASS | 8.5 | Why do cats land on their feet? |
| `isometric-infographic` | A clean 3D diagram from an isometric camera: pastel blocks on a light floor, glowing pipes, numbered labels, parts that rise or lift apart | PASS | 8.0 | How does a water tower give your tap its pressure? |
| `flat-essay` | A tidy flat-vector lecture: light grey page, big pale colour blocks, solid red and blue tiles, flat clocks and maps, a minimal stick person | PASS | 7.8 | Why are there 60 minutes in an hour? |

Besides the 16 styles the folder keeps an older block-character mode (one 3D character engine with 5 material looks: low_poly, toon, dat_set, giay_cat, tay_ve). It is a bonus and is not counted: the five looks share one robot and one room, so they look alike.

**Create your own style:** the skill contains the full prompt (it learns the general look from 3-4 reference videos you name, and writes `styles/my-<name>/`). Nothing is hidden or locked.

## Measured (author's own, 17 Dec 2026, n = 1 video per style)
Antigravity with the model **Gemini 4 Hydrogen Medium** on a **Pro** account (**not the free plan**): 3 videos (stick-world, xray-cutaway, whiteboard-marker), each 5.3-6 minutes from topic to finished MP4 with 2 human turns (topic, then approve the lines). The 3 videos used 3 points of the weekly quota (83 to 80 %) and 6 points of the 5-hour quota (100 to 94 %), each reading is +-1 %; about 160,000-220,000 tokens per video; 25 commands run by the AI, none outside the project, no permission request in that run (it used the command-line version with permissions pre-approved; in the Antigravity app the same flow showed 3-5 Allow boxes per video, all for commands inside the project); the model did not get stuck. **The free plan was not measured** (its quota is smaller): measure with View Usage or `agy usage` before and after on your own account.

## Licences, voice
No images, voices or music are bundled: the picture is drawn by code, music is synthesised. Recording your own voice is the safest; **OmniVoice is non-commercial only (model weights CC-BY-NC): for a channel that earns money, record your own voice.** Three.js MIT, Be Vietnam Pro and Patrick Hand fonts OFL, DejaVu fonts for two styles (see `LICENSE-THIRD-PARTY.txt`). Code and docs: see `LICENSE.txt` (use freely for your own work; no resale).

## What has and has not been tried
See the release notes for the install tests (Apple-silicon Mac and Windows 11, each in a throw-away home folder, run before release). Not tried: Intel Mac, Linux, Windows with only integrated graphics, 8 GB computers, the free Antigravity plan, listening to the music and effects by ear.
