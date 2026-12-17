# paper-parallax

A 2.5D picture book: flat watercolour-and-ink paintings stand in layers (sky, far hills, mid hills, near hills, meadow, actors, foreground leaves) and a slow camera slide makes the near layers move more than the far ones. Characters are paper cut-outs with simple joints.
Tóm tắt (VI): sách tranh 2.5D nhiều lớp tranh màu nước viền mực, máy quay trượt chậm tạo thị sai, nhân vật cắt giấy có khớp, nắng ban ngày, phụ đề giấy kem.

Sample: `canh.js` + `kich-ban.json` = "How does one tiny seed become a whole forest?" (6 scenes, ~44 s). Preview: `mau/`.

## Look
- Palette (hex): sky `#8fd0ee` to `#cdeee6` to `#fff1cf` (warm at the horizon), hills `#b9dcc2 #a9d6a8 / #9ed48a #8ccb7e / #7fc36c #6db860`, meadow `#8fd06c`,
  leaves `#5aa95f #7cc96b #3f9a63`, trunk `#a8744c`, soil `#b88356 #a2714a #8a5c3a`, sun `#ffd45c`, ink `#3a3358` (indigo, never pure black), paper `#fff8e8`, accents coral `#f2876a`, pink `#f7b6c2`, teal `#4fb3a9`, straw `#f3c75a`.
- Shapes: soft rounded blobs and gentle hills; trees are a trunk plus a cluster of round or oval crowns (or stacked pine tiers). No hard geometry.
- Line: every shape has a soft indigo ink outline (2.5-4.5 px at 1080 wide), slightly translucent, plus a darker pooled edge inside, like watercolour drying.
- Material: each layer is a `wash()` painting: flat colour + uneven pigment blotches + paper grain + a light-top-left / shade-bottom-right gradient. Characters also get a cream paper-cut edge.
- Light: bright morning day, big paper sun with rays, three faint warm light shafts over the picture, a paper-fibre overlay and warm vignette on top of everything.
- Depth: the layers differ in distance (sky 30 back, far hills 22, mid hills 14, near hills 8, meadow 1, actors 0, foreground leaves 3 in front). Painted soft shadows between hill layers help the stacking read.

## Motion & camera
- Camera: only slow horizontal slides and gentle pushes (`camMove(from, to, u)`, ease in-out over the whole scene); the camera never rotates, so every layer stays a flat picture. Vertical moves (rising with a shoot) are allowed.
- Characters: kid with joints at neck, shoulders and hips (walk cycle, point, wave); a squirrel (tail, head, legs), a bird (wing), leaves that open on hinges. Everything pops in with `ease.outBack`.
- World life: clouds drift (faster in time-lapse), sun rays turn, trees sway a little, foreground leaves sway.
- Cuts: a cream page sweeps across and away (0.3 s each side). Never a black dip.

## Captions
- Machine subtitles, look `ink`: cream box, hand lettering, keywords red.
- In-picture text: paper tags with a string hole and a dotted leader (`label()`), hand font 46 px, short (1-3 words), text from the scene's `labels`.
- Hook title: engine `big_text` (yellow, ink outline) for the first 2-2.5 s.

## Music & sound
- Music `calm` (gentle, light). Effects: engine automatic.

## Story formula
- Hook in the first 2 s: the question written big, a character walking in with the subject held up, a bubble that shows it large.
- 5-7 scenes, 6-8 s each; one idea per scene; each scene has one clear hero object (seed, root, shoot, tree, squirrel, forest) and one label per idea.
- Time-lapse for growth, cut-away for hidden things (soil panel), end on a wide payoff (the whole forest, the kid waving).

## 5 bright sample topics
1. How does one tiny seed become a whole forest? (the sample)
2. How does a caterpillar turn into a butterfly? (leaf, cocoon panel, wings opening on hinges)
3. Why do bees dance? (meadow, flowers in layers, bee path in front of the hive)
4. How does a river reach the sea? (strip of layers sliding sideways: spring, hills, town bridge, delta)
5. Where does rain come from? (sun, sea layer, rising mist, cloud, rain on a green hill)

## How to adapt canh.js
1. Copy `styles/paper-parallax/canh.js` and keep the SHARED HELPERS (`wash`, `tube`, `lay`, `label`, `cue`, `camMove`, `pageTurn`).
2. Keep or repaint the WORLD (`buildWorld`: sky, sun, clouds, three hill layers, meadow, foreground leaves). Change colours in `P` only.
3. Replace the ACTORS (`buildActors`): paint each part on its own canvas with `wash(g, buildPath, colour, rng, {ow, blots, pool, edge})`, then `lay(canvas, w, h, x, y, z, renderOrder, {px, py})`; `px, py` = the hinge inside the picture (py = 0 is the bottom). A joint = a part parented to another part's group.
4. One entry in `SHOTS` per scene: `shotName(tc, api)` sets the camera with `camMove(...)`, poses parts, shows/hides items (`hideAll()` runs first). Name it in `kich-ban.json` (`"shot"`).
5. Put every word shown in the picture in the scene's `labels` and every "appears when said" moment in `cues` (`{"drop": "lands"}` means `cue('drop', 0.9)` is the second that word is spoken). Translations only edit JSON.
6. Render order: higher = nearer; keep it consistent with z (sky 0, hills 10-60, meadow 95, actors 100+, soil panel 130, foreground 120).
7. Keep all action between y = 300 and y = 1250 px (subtitle band is below); run `--try` with 2 times per scene, read the sheet, fix, render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: soft painted layers, ink outlines, paper tags and a paper-cut kid must be obvious; the layers must visibly differ in distance.
- The camera slide shows parallax (near flowers and leaves move more than hills); no layer edge or empty strip shows at any frame.
- Tags and labels inside the frame, not on top of the subject; subtitles readable over meadow and soil.
- Cut-outs do not pass through each other (squirrel and mound, stem and soil panel edge, kid and tree).
- Page-turn cuts: no half-drawn frame; no black frame anywhere.
- `qa.py`: 0 jerk peaks away from cuts, loudness -14 LUFS, no blown-out white (paper tags and clouds are off-white).

## Known limits
- Layers are flat pictures: no real perspective turning, a character cannot turn around; the camera must not rotate or the planes reveal their edges.
- The 3 hill layers and meadow are repeated per scene, so the horizon is the same in every scene; change `buildWorld` for a different place.
- The squirrel and bird are small simple cut-outs; the kid has one costume. Foreground leaves can cover the top corners.
- Textures are painted at 1536-3072 px wide, so very near layers look a little soft at 1080x1920.
- Vertical 9:16 only in the sample (landscape needs wider planes).
