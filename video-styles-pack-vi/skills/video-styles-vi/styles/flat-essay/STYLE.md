# flat-essay

A tidy flat-vector lecture: a light grey page, big pale colour blocks, solid red and deep-blue tiles, clean flat clocks and maps, a faceless-minimal stick person, a slide-style top rail with progress bars.
Nothing has an ink outline, a texture or a shadow. Pages change by a camera that zooms out, glides to the next page on the desk and zooms back in. Canvas 2D only (no 3D).
Tóm tắt (VI): bài giảng hình phẳng gọn gàng: nền xám sáng, mảng màu nhạt lớn, ô đỏ và xanh đậm đặc, đồng hồ/bản đồ phẳng, người que tối giản, thanh tiến độ như slide; chuyển trang bằng máy quay zoom ra, trượt sang trang kế rồi zoom vào.

Sample: `canh.js` + `kich-ban.json` = "Why are there 60 minutes in an hour?" (6 scenes, ~41 s). Preview: `mau/`. No extra fonts needed (Be Vietnam Pro is bundled with the engine).

## Look
- Palette (hex): page `#ECEBE6`, desk (seen only while pages change) `#C9C9C2`, ink slate `#2B3038`, grey `#7B818B` / `#D6D6CF`, white `#FAFAF7`,
  vermilion red `#E8452C`, deep blue `#1F3F94` (+ `#8DA4D8`), pale blue `#CAD6EE`, pale yellow `#F6E9B4`. Few colours: grey + red + blue + pale yellow. Always bright.
- Shapes: only circles, rounded rectangles, wedges and straight lines, filled flat. NO outlines, no paper grain, no shadows, no gradients.
- Page furniture (same on every page): page number in red top left, small grey caps "kicker", six progress bars top right (past = slate, now = red, next = light grey),
  a short red bar over a 2-line bold sans title (the key word in red), a footer note with a red square, and a 4-block colour strip at the very bottom.
- One huge pale disc per page in a changing corner (yellow or blue) gives the page its colour block; it drifts slowly.
- Stick person: round slate head with two dot eyes and a small smile, red pill torso, straight slate limbs of equal width, no hands. Always happy.
- Clock: dark rim, white face, 12 or 60 ticks, a red wedge that shows the minutes, slate hands, red hub.
- Map: a rounded card of pale blue water, a pale yellow land polygon, blue river strokes drawn along their length, a red pin, a dark label pill.
- Type: Be Vietnam Pro Black for titles and big numbers, Bold for labels. Labels in the picture are 34 px or bigger.

## Motion & camera
- Items pop in (tiles scale 0.72 to 1 with a small bounce), wipe in (titles), rise 30 px and fade in (labels), or draw along their length (rivers, arrows). Clock wedges fill while the minute hand turns.
- Page change (0.9 s): the camera zooms out to about 64 %, glides to the next page placed to the right (`"move": "slide"`) or below (`"move": "rise"`), then zooms back in. The pages show rounded corners on the grey desk while zoomed out.
- Inside a page: a slow 3 % push-in, drifting colour disc, spinning minute hand, a person who sways, so no frame is ever frozen.

## Captions
- Machine subtitles, look `classic` (dark translucent card, white text, keywords yellow).
- In-picture words come from the scene's `labels`; rail text from `kicker`, footer from `note`. No engine `big_text`.

## Music & sound
- Music `calm`. Effects: engine automatic (a whoosh at each page change).

## Story formula
- Hook in the first 2 s: the question as a 2-line title while a big clock starts to fill red and a tile shows the answer ("60") next to the doubted option ("100?").
- 5-7 pages, one idea each, in this order: the question, the origin (map), the reason (chips and bars), the payoff (fractions on clocks), the history (3 steps joined by arrows), the answer (clock, check mark, waving person).
- Every number must be checkable and has a short footer note. Write history carefully ("many historians think", "later") when facts are not exact.

## 5 bright sample topics
1. Why are there 60 minutes in an hour? (the sample)
2. Why is a week seven days long? (map of the sky, a 7-chip row; keep the history hedged)
3. Why do we say "OK"? (timeline of pages; check dates against a source first)
4. Why is a dozen twelve? (chips of the divisors of 12, clocks, a 12 against a 10 bar chart)
5. Why does the Earth have seasons? (flat orbit diagram with a tilted axis, two clocks of daylight hours; check each number)

## How to adapt canh.js
1. Copy `styles/flat-essay/canh.js` into the project; keep the SHARED HELPERS (`txt`, `head`, `tile`, `strokePath`, `clock`, `fig`, `POSE`, `DECO`, `pageBase`, `plan`, `ve`).
2. Write one `SHOTS` entry per scene: `name(L, Y) { return [items] }` with `L` = the scene's `labels` and `Y` = its `sync` map. Items: `HEAD(L)` (the 2-line title) and `{k: 'fn', f: (g, p, lt) => draw, d, at | word}` where `p` = 0..1 progress and `lt` = seconds in the scene.
   Draw with the helpers: `tile(...)`, `clock(g, cx, cy, r, {ticks, wedge: [m0, m1], minute})`, `fig(g, x_feet, y_feet, height, POSE.wave(lt), lt)`, `strokePath(g, pts, col, width, p)`, `txt(g, text, x, y, size, col, {w, align, maxW})`, `disc`, `rr`.
3. Timing: items run one after another, or start on a spoken word (`word: Y.name`, with `"sync": {"name": "spoken word"}` in the JSON), or at a time (`at`). `plan()` squeezes everything to end 0.5 s before the page change; `at: 99` means "last".
4. Page is 1080 x 1920. Keep art between y 450 and 1290 (title above, subtitle band 1310-1600, footer below). Put the main subject box in `BOXES` (for the checker).
5. Each scene in the JSON needs `shot`, `move`, `kicker`, `note`, `labels`, `sync`. A translation edits only JSON (words, numbers like 3,600 / 3.600).
6. Run `--try` with two times per scene and one time inside each page change; read the sheet; then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: light grey page, a big pale colour block, solid red/blue tiles, a flat clock or map, slate title with a red word, 4-block strip at the bottom.
- The page change is smooth: both pages visible on the desk with rounded corners, no black or blank frame.
- Nothing is still being drawn when the page change starts; the bars and labels never touch each other; nothing sits in the subtitle band (y 1310-1600) except the machine subtitle.
- The stick person never covers a label; clock hands are inside the face; numbers match the footer note (do the sum again).

## Known limits
- The stick person has simple fixed poses (idle, wave, present, point), no walking.
- The map is abstract (two rivers and a coast), not a real geographic outline.
- Text wipes in as a block, not letter by letter; the engine's `classic` subtitle card is grey and translucent, not flat white.
- Scores are the building agent's own rating of one sample video per language (n=1).
