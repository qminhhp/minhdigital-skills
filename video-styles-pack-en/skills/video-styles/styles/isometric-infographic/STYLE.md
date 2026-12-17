# isometric-infographic

A clean 3D diagram seen from an isometric (orthographic) camera: pastel blocks on a light floor, soft shadows, pipes with softly glowing flow,
numbered labels and dimension arrows, parts that grow up out of the floor or lift apart to show layers.
Tóm tắt (VI): sơ đồ 3D góc isometric (camera trực giao), khối pastel sạch trên nền sáng, ống có dòng chảy phát sáng nhẹ, nhãn số và mũi tên đo, khối mọc lên hoặc tách lớp theo lời, bóng đổ mềm.

Sample: `canh.js` + `kich-ban.json` = "How does a water tower give your tap its pressure?" (6 scenes, ~38 s). Preview: `mau/`.

## Look
- Palette (hex): background `#f8fbff` to `#e4edf9`, floor `#eef3fa` (grid lines `#cfdcee`), mint `#9fe3cf`, lilac `#bdb7f4`, peach `#ffc7b0`, butter `#ffe6a0`,
  rose `#ffc3d3`, sky `#b9dcff`, leaf `#bfe8c8`, steel `#cdd9ea`; water `#6cc7ff`, glow `#27c8ff`; label ink `#23405e`, accents coral `#ff8573` and teal `#14a8c4`.
- Shapes: boxes, cylinders, cones, short pipes. No textures, no outlines; the faces read by light alone (top brightest, the two sides in two tones).
- Camera: `OrthographicCamera` placed at (+26, +24.5, +26) from its target, so world axes run at 30 degrees; `H` (world units visible vertically) sets the zoom.
- Light: hemisphere (white / pale blue, 1.9) + one warm sun (1.5) from the front-left with a soft 2048 shadow map; `PCFSoftShadowMap`. Never dark.
- Glow: every pipe has a shader with travelling light pulses along its length (`pipe()`), plus a faint cyan shell around it. The water tank is translucent with a lit water column inside.

## Motion & camera
- Parts grow: `grow(group, k)` scales a part up from its base with a small overshoot, staggered by spoken words (`api.wordTime`).
- Layers lift apart (the tank rises on its legs, `S.lift`), a dimension arrow measures it. Pipes draw themselves (`reveal` along the length), pulses then run.
- Camera: slow glide and zoom between two framings per scene (`camMove`, ease in-out); never shakes, never rotates (the isometric angle is fixed).
- Cuts: light dip (`transitionColor #f3f8fd`), never black.

## Captions
- Machine subtitles, look `label` (white card with a teal bar). In-picture words are cards with a coloured dot (`card/tag`), 42 px on the 1080 frame; dimension arrows (`dim`)
  with a card in the middle; big counter text (`numPop`) for the key rule; mini bar-chart card (`chart`). All words come from the scene's `labels`, sync words from `sync`.
- No engine `big_text`: the hook title is drawn by `canh.js` for the first 3.8 s.

## Music & sound
- Music `cheerful`. Effects: engine automatic (whoosh at cuts).

## Story formula
- Hook in the first 2 s: the whole town grows block by block under the question, pipes fill with glowing flow, taps open.
- 5-7 scenes, 5-7 s each: where the water sits (layers lift apart with a measured height), the rule with a number (stacked bands, 10 m = 1 bar, a gauge),
  where it goes (pipes to every house), what refills it (pump, rising water level), payoff (the tap opens, a big arrow and one word: GRAVITY, then pull back).
- Every number on screen is a fact that can be checked (about 0.1 bar per metre of water height); say it as words, show it as digits.

## 5 bright sample topics
1. How does a water tower give your tap its pressure? (the sample)
2. How does a drawbridge lift? (counterweights and chains)
3. How does a lock lift a boat up a canal? (gates, water levels, valves)
4. How does a wind turbine feed a street? (blades, gearbox, cable, houses)
5. How does a recycling plant sort paper, glass and metal? (belt, magnet, air jet, bins)

## How to adapt canh.js
1. Copy `styles/isometric-infographic/canh.js` and keep the SHARED HELPERS (`std`, `mk`, `boxAt`, `cylAt`, `grow`, `pipe`, `isoCam`, `camMove`, `px`, `card`, `tag`, `dim`, `bigArrow`, `chart`, `numPop`).
2. Replace the WORLD part (`makeFloor`, `makeTower`, `makeHouse`, `makeWorld`) with your objects; each movable part is a `Group` whose origin is its base. Pipes: `pipe(root, [[x,y,z], ...], radius, { shellR: 2.1, s0 })`.
3. `applyState(S, api)` maps the state `S` (how grown each part is, flow strength, water level, lift) to the objects; give your parts fields in `DEFAULT`.
4. One entry in `SHOTS` per scene (`"shot"` in the JSON): build `S` from `prog(api, key, fallbackSecond)`, call `camMove` then `applyState`, then draw labels.
   `"sync": {"key": "spoken word"}` in each JSON scene maps a key to that language's word, so Vietnamese uses its own word times.
5. Framing (vertical is narrow): an 8 x 8 floor needs H about 20; a close-up of one object H 6-12. Keep labels between y 300 and 1250 px; `HB` returns the subject box for the checker.
6. Run `--try` with two times per scene, read the sheet, fix, then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: pastel isometric blocks on a light floor with a glowing blue pipe line must be obvious.
- Nothing passes through anything (pipes enter walls only where they end; stacked bands stand beside the legs, not inside them).
- Labels inside the frame, not over each other, not covering the subject; subtitles readable over the floor.
- `qa.py`: 0 jerk peaks away from cuts, loudness -14 LUFS, no blown-out white (floor stays below 250).

## Known limits
- Translucent shells are single-layer alpha (no sorting between two glass parts); keep only one glass part in view.
- Pipes are straight pieces with round joints (no curved bends). Glow is a shader, not true bloom.
- Soft shadow is one sun and one map: thin parts (braces) can shimmer a little when the camera zooms.
