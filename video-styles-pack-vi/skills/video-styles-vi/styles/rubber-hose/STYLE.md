# rubber-hose

1930s "rubber hose" cartoon look on canvas 2D: noodle arms and legs with no joints, white mitts, pie-cut eyes, thick ink lines that boil,
everything bouncing on a beat, but in bright pastel colour with light film grain and a vintage title plate.
Tóm tắt (VI): hoạt hình "ống cao su" kiểu 1930: tay chân uốn mềm không khớp, găng tay trắng, mắt bánh, nét mực dày rung nhẹ, nhún nhảy theo nhịp, màu pastel tươi, hạt phim nhẹ, bảng tiêu đề kiểu cổ.

Sample: `canh.js` + `kich-ban.json` = "Why does bread rise?" (6 scenes, ~40 s). Characters are our own designs (a bread loaf host and round yeast cells), no brand characters. Preview: `mau/`.

## Look
- Palette (hex): ink `#17120f`, cream `#fff3cf`, tomato `#ef4b30`, butter `#ffd23f`, sky `#58b8e6`, mint `#7fd8a6`, pink `#ff9db8`.
  Backgrounds are two-tone sunburst pairs, never dark: yellow `#ffe27a/#ffd24d`, mint `#c9eed8/#b2e6c8`, sky `#c4e8f8/#a9dcf3`, peach `#ffdcc6/#ffcaa6`, butter `#fff0a8/#ffe07a`, pink `#ffd3df/#ffc0d2`.
- Shapes: soft blobs and rounded rectangles; every object gets a 7-11 px ink outline; props (bowl, oven, thermometer, bread slice) have faces or hose legs when they are "actors".
- Characters: body in one flat colour with a darker band and a pale highlight; limbs are black noodles 26-32 px wide drawn as an S-curve (`hose()`), white three-line mitts (`mitt()`), big red or blue shoes (`shoe()`), pie-cut eyes (`pieEye()`: white oval, black pupil with a wedge cut out), wide open smile with tongue (`mouth()`), pink cheeks, a bean nose.
- Line: ink lines re-jitter 15 times a second (`jit()`, "boiling"), the picture itself moves smoothly.
- Film: grain frames cycled at 12 per second (alpha 0.16), soft brown vignette, a rare vertical scratch and dust specks, a tiny brightness flicker. Keep it light: nothing may blow out or turn the picture grey.
- Title plate: cream plate, double border (ink + red), star corners, letters that bounce one after another with an ink drop shadow; letters in orange and tomato.

## Motion & camera
- Everything bounces on a 120 bpm beat (0.5 s): squash on landing, stretch in the air, feet kick alternately, arms pump. Props bob too (ribbons float, bubbles wobble, ovens hum with steam).
- Squash and stretch on every actor; props pop in with an overshoot (`ease.outBack`) when the word is said (`api.wordTime` through the scene's `sync` list).
- Camera: a locked stage with a 3% slow push-in inside each scene; backgrounds slowly turn (sunburst rotation). Never shake or whip.
- Cuts: an ink iris wipe (0.4 s close to a small dot, 0.4 s open) at every scene change; the hole never closes completely, so no frame is a flat colour.

## Captions
- Machine subtitles, look `pop`: bold words appear one by one, the spoken word turns yellow, thick dark outline, no box.
- In-picture words: cream ribbon labels (`ribbon()`, 40-56 px, shrink to fit, ink shadow); the hook title is the title plate (no engine `big_text`).

## Music & sound
- Music `playful` (a bouncy loop that suits the 120 bpm beat). Effects: engine automatic (whoosh at cuts, pop on titles). No vinyl noise is added.

## Story formula
- Hook in the first 2 s: the vintage title plate with the question already on screen at frame 0, the host dancing under it, bouncing question marks.
- 5-7 scenes of 5-8 s: one idea each, one actor or prop that "does" the idea (yeast eats and burps, dough grows, oven hums); one or two ribbon labels per scene.
- End on a bright payoff scene (the finished object with a face, the host waving, a thank-you ribbon).

## 5 bright sample topics
1. Why does bread rise? (the sample: yeast makes gas, dough traps it)
2. How does popcorn pop? (water inside the kernel turns to steam)
3. Why do bubbles in soda fizz? (dissolved gas escapes)
4. Why do leaves change colour in autumn? (green fades, other pigments show)
5. How does a kettle whistle? (steam rushes through a small gap)

## How to adapt canh.js
1. Copy `styles/rubber-hose/canh.js`; keep the SHARED HELPERS block as it is (`hs`, `jit`, `hose`, `mitt`, `shoe`, `pieEye`, `mouth`, `blobPath`, `ribbon`, `titlePlate`, `sunburst`, `floor`, film overlay, `iris`).
2. Re-skin the host: change the body path in `bread()` and the colours in `loaf()` (a kettle: round body + spout + lid; a light bulb: round glass + screw base). Keep the limb, eye, mouth and shoe calls. `yeast()` is the small round helper: reuse it as any tiny creature (water drop, spark, bee).
3. Write one entry per scene in `SHOTS`: `shotName(tc, api, L, S) { ... }` where `tc` is time inside the scene, `L` = the scene's `labels`, `S` = its `sync` words. Name the shot in `kich-ban.json` (`"shot": "shotName"`).
4. Props are small functions (`bowl`, `doughDome`, `sliceShape`, oven code inside `oven`): copy one, change the shape. Give "actor" props hose arms (`hose` + `mitt`) and hose legs (`hose` + `shoe`) so they look like the same cartoon.
5. Layout (1080 x 1920): ground line at y 1180, content between y 300 and y 1260, subtitles below (y 1310-1600). Host about 450 px tall at s=1; keep the host above the subtitle band.
6. Put every word shown in the picture in the scene's `labels` and the spoken trigger words in `sync` (so another language only edits JSON; ribbons shrink to fit longer words).
7. Run `--try` with two times per scene, read the sheet, fix, then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: thick ink outlines, noodle limbs, white mitts, big shoes, pastel sunburst + checker floor must be obvious.
- Mitts and shoes are attached to their hoses (no floating hands); no limb crosses a face; nobody is cut by the frame edge.
- Ribbons never cover a face or a prop's face; two ribbons do not overlap; nothing sits under the subtitle band.
- Iris frames at scene cuts are a short black circle wipe, not a long black hold.
- `qa.py`: 0 jerk peaks away from cuts, loudness -14 LUFS, no blown-out white (cream plate stays below 250).

## Known limits
- No real 1930s hand-drawn irregularity: the wobble is a small boil, not redrawn frames; walk cycles are bounces on the spot (no travelling across the screen).
- Fonts are the bundled Be Vietnam Pro / Patrick Hand; the "old" feel of the title comes from the plate and bouncing letters, not from a serif typeface.
- Film grain is light on purpose so the picture stays bright and the subtitles readable.
- Measured on one machine only: see the score file and `do-luong.md`.
