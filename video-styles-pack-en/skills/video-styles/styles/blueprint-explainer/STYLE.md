# blueprint-explainer

A navy engineering drawing sheet with a fine grid: white and pale-blue lines draw themselves, orange dimension arrows, labels and a big boxed counter
that changes number on the spoken word, monospace lettering, an orange scan line that re-plots the sheet at every cut. Canvas 2D only (no 3D).
Tóm tắt (VI): bản vẽ kỹ thuật nền xanh navy có lưới mảnh, nét trắng/xanh nhạt vẽ dần, mũi tên đo và nhãn màu cam, chữ đơn cách, bộ đếm lớn đổi số theo lời, đường quét cam khi sang bản vẽ mới.

Sample: `canh.js` + `kich-ban.json` = "How many people holding hands would it take to circle the Earth?" (6 scenes, ~37 s). Preview: `mau/`.

## Look
- Palette (hex): sheet navy `#1B2A57` (centre) to `#0B1D3A` (edges) with a soft blue glow `rgba(96,150,240,0.20)` behind the subject;
  lines white-blue `#EAF2FF`, pale blue `#8EC5FF`, dimension blue `#5F8FD6`; accent orange `#FFA42D` (counters, arrows, key words, plotter cursor).
- Grid: 40 px hairlines (alpha 0.10), 200 px major lines (alpha 0.22) with small crosses where they meet. Never pure black, never pure white.
- Shapes: geometry only (circles, ellipses for a wire globe, polygons, a stick figure made of lines); thin 4-6 px lines with a soft glow under them;
  hatching (45 degree section lines) and 12-25 % colour fills for "sections".
- Sheet furniture: double border, orange corner marks, zone letters A-H on the edges, a title block at the bottom (title | sheet n/N | note).
- Lettering: monospace Bold (DejaVu Sans Mono Bold in `fonts/`, falls back to Menlo/Consolas), every character in a fixed cell, typed with an orange block cursor.
- Light: none; the glow behind the subject is the only light.

## Motion & camera
- Everything is plotted: lines grow along their length, text types in, ruler ticks run, hatching sweeps, a ring of people closes round the planet.
- An orange plotter cursor (ring + cross hair) sits at the drawing tip.
- The big counter counts up (ease out) the moment its sync word is said; in the hook it flickers with unknown digits.
- Camera: a slow 4 % push-in over the whole video. Cut = an orange scan line sweeps down 0.72 s: the new sheet appears above it, the old one below.

## Captions
- Machine subtitles, look `classic` (white on a dark translucent card, keywords yellow).
- In-picture words are monospace labels from the scene's `labels` (short: 1-3 words, 34 px or bigger). Title block text from `tag`, `note`, `sheet_word`.
- No engine `big_text`: the title is typed at the top of each sheet.

## Music & sound
- Music `calm`. Effects: engine automatic (a whoosh at each scan).

## Story formula
- Hook in the first 2 s: the question typed at the top, a wire globe drawn, a counter flickering with unknown digits.
- 5-7 sheets, one idea each, each with a dimension, a label, or a counter that moves on a spoken word.
- Build the argument as a calculation (trip length, one unit, convert, divide); end on the result drawn as a picture + a friendly comparison.

## 5 bright sample topics
1. How many people holding hands would it take to circle the Earth? (the sample)
2. How many bananas laid end to end would circle the Earth? (length of a banana, same division as the sample)
3. How many steps is it from the Earth to the Moon? (distance, step length, division)
4. How tall is a tower of one million paper sheets? (sheet thickness, multiplication)
5. How long would it take to count to one million? (seconds per number, hours, days)
Check every figure against a source before you write the lines; show the sum on the sheet.

## How to adapt canh.js
1. Copy the style folder (`canh.js` and `fonts/`) into the project; keep the SHARED HELPERS (`makeBG`, `mono`, `drawPath`, `dim`, `drawCounter`, `plan`, `drawPage`, `frame`, `ve`).
2. Write one `SHOTS` entry per scene: `name(L, Y) { return [items...] }`. Items: `{k:'path', pts, col, w, dash}`, `{k:'text', txt, x, y, size, col, align}`,
   `{k:'fill'|'hatch', pts, col}`, `{k:'counter', to, from, unit, x, y, size, label}` (`mode:'unknown'` flickers), `{k:'ticks', x0, x1, y, n}`, `{k:'ring', cx, cy, r, n}`.
   `dim(a, b, off, label)` returns a whole dimension arrow (extension lines + arrow heads + label). Order = drawing order.
3. Timing: leave it to `plan()` (one item after another), or start an item on a spoken word with `word: Y.name` (the scene's `"sync": {"name": "word"}` in JSON), or at a second with `at`.
4. Page is 1080 x 1920. Keep drawings between y 250 and 1280 (subtitle band 1310-1600, title block 1690-1830). Subject boxes go in `BOXES` (for `hop`).
5. Every word on the picture and the title block text go in the scene JSON (`labels`, `tag`, `note`, `sheet_word`, `sync`), so a translation only edits JSON.
   Numbers in the counter are real numbers; separators follow `api.lang` (comma in English, dot in Vietnamese).
6. Run `--try` with two times per scene (one early, one late) and one time at each cut (the scan); read the sheet; then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: navy sheet, grid, thin white lines with orange arrows/counter must be obvious.
- Each line appears near the word that names it; nothing is still being drawn when the scan starts (0.36 s before the cut).
- Labels do not overlap lines in a way that hides them; nothing sits in the subtitle band or the title block; the counter box is not cut.
- The arithmetic on the picture is right and rounded the same way as in the lines (check `kich-ban.json`).
- `qa.py`: 0 freezes (the push-in and the cursor keep frames changing), no jerk peaks except the scans.

## Known limits
- Monospace glyphs missing from the font (a few Vietnamese capitals) fall back to Be Vietnam Pro inside the fixed cell; still readable.
- `fonts/` must travel with `canh.js` (the render server serves files beside it); if it is missing, system monospace fonts are used.
- Vertical 1080x1920 is the shipped format; landscape scales the sheet to the height and leaves navy side bars.
- The stick figure and globe are simple line drawings; detailed machines need many points by hand.
