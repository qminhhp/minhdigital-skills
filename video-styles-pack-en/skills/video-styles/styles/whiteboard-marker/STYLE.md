# whiteboard-marker

Warm paper; felt-tip marker lines draw themselves while the voice talks; four marker colours; hand lettering;
simple doodles appear on the beat of the words; a marker pen moves with the line. Canvas 2D only (no 3D).
Tóm tắt (VI): giấy ấm, nét bút dạ tự vẽ dần theo lời, 4 màu bút, chữ viết tay, hình minh hoạ đơn giản hiện đúng lúc nói, có cây bút chạy theo nét.

Sample: `canh.js` + `kich-ban.json` = "A tree is built from thin air" (6 scenes, ~36 s). Preview: `mau/sheet.png`.

## Look
- Palette (hex): paper `#f7f1e3` with specks and a soft vignette; markers ink `#1f2a44`, red `#d63a2f`, blue `#2a6fdb`,
  green `#2f9e44`; extra sun orange `#e8a317`, root brown `#8a5a2b`, highlighter `rgba(255,214,64,0.55)`.
- Shapes: doodles from a few helpers (circle, blob, leaf, arrow, sun, drop, check, wavy line, box), each point
  jittered ONCE so lines wobble like a hand but never "boil".
- Line: round-cap marker strokes about 12-16 px with a faint light streak (felt tip); colouring is diagonal
  hatching clipped to the shape, swept left to right.
- Lettering: Patrick Hand (OFL, bundled) revealed left to right, small random tilt.
- Light: flat paper, no lighting. Never pure white (the paper is cream so nothing burns out).

## Motion & camera
- Everything is a reveal over time: lines grow along their length, hatching sweeps, words write themselves.
- A marker pen sits at the drawing tip, glides (lifted) to the next item, rests at the right when done.
- Camera: one page per scene on a long board; a 0.84 s slide to the next page at each cut (no black dip);
  a slow 3.5% push-in inside each scene so no frame is ever frozen.

## Captions
- Machine subtitles, look `ink`: Patrick Hand on a cream card with a thin ink border, keywords red.
- In-picture words are hand lettering from the scene's `labels` (short: 1-4 words).
- No engine `big_text`: the hook title is hand-written at the top in the first second.

## Music & sound
- Music `calm` (or `playful`). Effects: engine automatic (a whoosh at each page slide).

## Story formula
- Hook in the first 2 s: a hand-written question at the top while the main doodle starts.
- 5-7 scenes, one page each: one idea, one main doodle, 1-3 words, arrows that show cause and effect.
- Build to a simple "equation" or summary page, end on a smiling doodle + check mark.

## 5 bright sample topics
1. A tree is built from thin air (the sample)
2. Why does bread rise? (yeast bubbles)
3. How does a fridge keep food cold?
4. Why do we yawn? (keep it light, no medical claims)
5. How do magnets pick up paper clips?

## How to adapt canh.js
1. Copy `styles/whiteboard-marker/canh.js` into the project; keep the SHARED HELPERS (paper, `jit`, `drawPath`,
   `drawHatch`, `drawText`, `drawHl`, `plan`, `pen`, `camAt`) and the shape helpers.
2. Write one `SHOTS` entry per scene returning a list of items:
   `{k: 'path', pts, col, w}` line, `{k: 'hatch', pts, col, alpha}` colouring, `{k: 'text', txt, x, y, size, col, rot}`,
   `{k: 'hl', x, y, w, h}` highlighter. Order = drawing order.
3. Timing: leave it to `plan()` (one item after another), or start an item on a spoken word with `word: 'sun'`
   (time from the subtitle timing), or at a second with `at: 1.2`. `plan()` squeezes everything to end 0.75 s before the cut.
4. Page coordinates are 1080 x 1920. Keep drawings between y 260 and 1250 (the subtitle band is below), x 90-990.
5. Words in the picture and sync words go in the scene's `labels` (see each shot's comment for the order), so a
   translated `kich-ban.vi.json` changes only JSON.
6. Run `--try` with two times per scene (one early, one late); read the sheet; then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: cream paper, thick coloured marker doodles, hand lettering must be obvious.
- Each doodle appears near the word that names it; nothing is still being drawn when the page slides away.
- Words do not overlap doodles; nothing sits in the subtitle band; the pen never hides a word for long.
- Lines are smooth (no boiling between frames); hatching stays inside its shape.
- `qa.py`: 0 freezes (the slow push-in keeps frames changing), 0 jerk peaks away from the page slides.

## Known limits
- Doodles are built from simple helpers; detailed drawings (faces, hands, buildings) take many points by hand.
- The pen is a drawn icon, not a filmed hand.
- Text reveal is a left-to-right wipe, not stroke-by-stroke handwriting.
- Measured on one Mac (M1 Max, low priority): see the score file and `do-luong.md`.
