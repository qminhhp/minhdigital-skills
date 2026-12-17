# newsprint-editorial

Cream newsprint with paper grain and a double-rule masthead; bold serif headlines inked in line by line while a yellow highlighter bar sweeps behind the key words;
cut-paper objects with a white scissor edge and a drop shadow; bar and line charts that draw themselves; pages that turn or slide in. Canvas 2D only (no 3D).
Tóm tắt (VI): giấy báo kem có vân, tiêu đề serif đậm, gạch highlight vàng chạy theo lời, vật cắt giấy có viền trắng và bóng đổ, biểu đồ vẽ dần, chuyển trang kiểu lật/trượt.

Sample: `canh.js` + `kich-ban.json` = "Why do we need a leap year?" (6 scenes, ~43 s; every number is checkable, see the `source` line on each page). Preview: `mau/`.

## Look
- Palette (hex): newsprint `#F2EAD3` (yellowed edges), ink `#1B1A17`, highlighter `#FFD23F`, editor red `#D8442F`, blue `#2F6DB5` / `#7DB6DE` / `#BFE0F5`, green `#3E9B5A`,
  sun orange `#F4A21D`, paper white `#FFFDF4` (the cut edge), grey `#8C8470` for secondary text. Bright and light: no dark pages.
- Page furniture: masthead (serif bold name left, red kicker right), thick + thin double rule, footer rule with an italic `source` line and the page number.
- Headlines: DejaVu Serif Bold (in `fonts/`), 98 px, tight letter spacing, left aligned at x = 90, 2 lines; labels and chart text in Be Vietnam Pro (sans) for contrast.
- Cut-paper: every object is a polygon with a slightly uneven scissor edge (fixed once), a 14 px cream border, a soft shadow offset down-right, a fibre texture multiplied on top and a light-to-dark shading.
  Layering order gives depth (back sheet, front sheet, band, rings).
- Charts: ink axes, dotted guide lines, paper-strip bars, a thick red data line with a yellow or red paper dot at the points that matter, labels with a thin leader line.
- Paper clock: cream disc, orange wedge for the hours, red pin. Sun: zigzag orange sheet + yellow disc. Earth: blue disc + two green scraps.
- Light: flat page, light from the top left (only the shadows and the shading know about it).

## Motion & camera
- Headline lines ink in one after another; the highlighter bar sweeps behind the key phrase on its spoken word (`hlWord`).
- Cut-outs drop in (scale 0.8 to 1 with a small bounce); bars grow; the data line runs; numbers count up; a red stamp slams down.
- Page change: `"turn": "flip"` folds the old page away to the left spine (shaded, with a cast shadow); `"turn": "slide"` lays the new sheet over the old one from the bottom. 0.7 s.
- Camera: a slow 3 % push-in on every page, so no frame is ever frozen.

## Captions
- Machine subtitles, look `label` (light card with a teal bar, like a news lower third).
- In-picture words come from the scene's `labels`; masthead, kicker, footer from `mast`, `kicker`, `source`.
- No engine `big_text`: the headline is the title.

## Music & sound
- Music `cheerful`. Effects: engine automatic (a whoosh at each page change).

## Story formula
- Hook in the first 2 s: the question as the headline of a front page, a cut-paper object that answers it (here: a calendar showing 29).
- 5-7 pages: one fact per page, each with a visual that proves it (orbit, clock, line chart, bar chart, rule cards); every number has a source line.
- Build from "what we see" to "why" to "the rule"; end with a result page and a stamp.

## 5 bright sample topics
1. Why do we need a leap year? (the sample)
2. Why do bananas curve upward? (they grow away from gravity as the bunch hangs down; cut-paper bananas, a bar chart of how the angle changes, check each number)
3. Why are most pencils yellow? (history of the yellow pencil, a timeline strip; check dates against a source)
4. Why is a day 24 hours? (clock, sundial, simple arithmetic)
5. Why does the Moon always show us the same face? (orbit and spin in the same time; cut-paper Moon and Earth)

## How to adapt canh.js
1. Copy the style folder (`canh.js` and `fonts/`) into the project; keep the SHARED HELPERS (`makePaper`, `paperCut`, `drawText`, `drawHead`, `drawBar`, `drawClock`, `drawStamp`, `plan`, `pageBase`, `drawPage`, `ve`).
2. Write one `SHOTS` entry per scene: `name(L, Y) { return [items...] }`. Items: `{k:'head', lines, size, y, hl, hlWord}`, `{k:'kicker', txt, y}`, `{k:'text', txt, x, y, size, col, font:'sans'|'serif'|'serifb'}`,
   `{k:'cut', pts, col, rot, pivot}` (shapes: `rectP`, `discP`, `zigP`, `blobP`, `ribbonP`, wrapped in `rough(pts, seed)`), `{k:'bar', x, y, w, h, col}`, `{k:'path', pts, col, w, dash}`,
   `{k:'num', from, to, dec}`, `{k:'clock', cx, cy, r, hours}`, `{k:'planet', cx, cy, rx, ry, r, turns}`, `{k:'stamp', txt, x, y}`. Order = drawing order.
3. Timing: `plan()` runs items one after another, or `word: Y.name` (the scene's `"sync": {"name": "spoken word"}` in JSON) starts one on that word, or `at` seconds.
4. Page is 1080 x 1920. Keep art between y 480 and 1280 (headline above, subtitle band 1310-1600, footer 1738+). Put subject boxes in `BOXES`.
5. Chart data live in the shot (`px`, `py` map data to page coordinates); keep the numbers in `labels` and the footer `source` so a translation only edits JSON.
6. Run `--try` with two times per scene and one time inside each page change; read the sheet; then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: cream page, serif headline with a yellow bar, cut-paper shapes with shadows, one chart or one picture per page.
- The highlighter bar is behind the right words at the right time; nothing is still being drawn when the page turn starts.
- No text over text; chart labels do not touch the data line; nothing sits in the subtitle band; paper shapes are not cut by the page edge.
- Every number on the page matches `kich-ban.json` and its `source` line (do the sum again).
- `qa.py`: 0 freezes, no jerk peaks except the page turns.

## Known limits
- The serif is DejaVu Serif Bold (full Vietnamese), wider than a newspaper face; headlines shrink to fit 920 px.
- `fonts/` must travel with `canh.js` (the render server serves files beside it); if it is missing, Georgia / Times are used.
- A simple map is not in the sample: build one from `blobP` scraps (cut-paper countries) on a `rectP` sheet with `drawBar`-style labels.
- Page turn shows the front of the old page only (no back side); vertical 1080x1920 is the shipped format.
