# stick-world

Flat ink stick figures walk and point inside a bright, colour-filled 3D world where every object has a thick ink outline.
Tóm tắt (VI): người que nét mực phẳng đi lại trong thế giới 3D tô màu tươi có viền mực, máy quay chậm, phụ đề vàng từng từ.

Sample: `canh.js` + `kich-ban.json` = "Why is the sky blue?" (6 scenes, ~36 s). Preview: `mau/sheet.png`.

## Look
- Palette (hex): sky `#4fa8f0` to `#bfe6ff`, grass `#7ccf5a` / `#5fb14a`, hills `#9ad66b`, trunk `#a8693b`, leaves `#4fbf5a` / `#8fd65a`,
  sun `#ffd23f`, ink `#17161c`, card white `#fffdf5`. Accent rainbow: `#ff4b3e #ff9f1c #ffe14d #4cd964 #2f7bff #8b5cf6`.
  Sunset variant: sky `#ff8a5b` to `#ffd59a` (warm and bright, never dark).
- Shapes: soft primitives only (spheres, low-poly icosahedron crowns, cylinders, boxes). No textures.
- Line: every 3D object gets an ink outline (inverted hull, `outline(mesh, scale)`); the people are pure ink strokes
  (cylinders + joint balls, about 26 px wide at mid shot) with a white round face, two dot eyes and a smile.
- Material: `MeshToonMaterial` with a 3-step gradient (flat cartoon bands). Props that must read as "light" use flat
  (unlit) colour.
- Light: bright day, hemisphere light + one sun. No shadows from the renderer; a soft dark ellipse under each person.

## Motion & camera
- People: walk cycle tied to distance (no foot sliding), point, look up, wave. They are flat drawings that always face
  the camera (billboard), so poses read like a 2D cartoon inside a 3D place.
- Camera: slow push-ins and gentle drifts only (`camMove`, ease in-out over the whole scene). Low angle (camera about
  0.6 m high looking up) so the sky fills the top and the person stays big. Never whip, never shake.
- World life: clouds drift, trees sway a little, the sun's rays turn slowly.
- Cuts: quick black dip (engine default 0.16 s).

## Captions
- Machine subtitles, look `pop`: big bold words appear one by one, the word being said is yellow and slightly bigger,
  thick dark outline, no box. Keywords in `*stars*` stay yellow.
- In-picture text: white cards with ink outline (`label()`), short (1-3 words), text comes from the scene's `labels`.
- Hook title: engine `big_text` (yellow, ink outline) for the first 2-2.5 s.

## Music & sound
- Music `playful` (or `cheerful`). Effects: engine automatic (whoosh at cuts, pop on the hook title).

## Story formula
- Hook in the first 2 s: a question written big (`big_text`) while the person walks in and looks/points at the thing.
- 5-7 scenes, 5-7 s each; one idea per scene; each scene has one clear prop (prism, molecules, waves board, arrows).
- Explain with a physical metaphor the person can point at, end with a bright payoff scene (sunset, smile, wave).

## 5 bright sample topics
1. Why is the sky blue? (the sample)
2. How does a rainbow form after rain?
3. Why do we see lightning before we hear thunder? (daytime storm far away, person safe in a field)
4. How do bees turn flowers into honey?
5. Why does a ball bounce higher on a hard floor than on grass?

## How to adapt canh.js
1. Copy `styles/stick-world/canh.js` into the project and keep the SHARED HELPERS block unchanged
   (`toon`, `outline`, `inked`, `camMove`, class `Stick`, `walkPhase`, sky, `label`).
2. In `khoiTao()` keep the world (ground, hills, trees, clouds, sun, person). Delete props you do not need
   (prism, beams, molecules, board, arrows) and add yours with `inked(geometry, colour, outlineScale)`.
3. Write one entry in `SHOTS` per scene: `shotName(tc, api) { ...pose people, move props, camMove(...) }`.
   `tc` is the time inside the scene, `api.dur` its length. Name the shot in `kich-ban.json` (`"shot": "shotName"`).
4. Pose the person with `W0.ana.pose({x, z, dir, walk, arms: {L: [upper, bend], R: [upper, bend]}, look: [dx, dy]}, cam.position)`.
   Arm angles are radians from straight down; about 1.6 = pointing sideways, 2.1 = pointing up-forward. Do not go past
   2.3 or the arm crosses the head.
5. Framing (vertical 9:16 is narrow: about 3 m wide at 5.5 m away): person at x -0.6 to -0.8, prop at x 0.4 to 1.2,
   camera x between them. Keep everything above the subtitle band (bottom third).
6. Put any words shown in the picture in the scene's `labels` (so another language only edits the JSON).
7. Run `--try` with 8-10 times (two per scene), read the sheet, fix, then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: black stick person + outlined cartoon world + bright sky must be obvious.
- The person is fully inside the frame (head and hands not cut), feet on the ground (not sinking, not floating).
- Arms never cross the face; hands do not go through props (pointing hand stops before the object).
- Props do not pass through each other (light balls through molecules, waves through the board).
- Labels inside the frame and not covering the person; subtitles readable over the grass.
- `qa.py`: 0 jerk peaks away from cuts, loudness -14 LUFS, no blown-out white.

## Known limits
- People are 2D drawings: they cannot turn around in depth or sit on furniture convincingly.
- No real shadows (only the ellipse); objects far behind can look pasted when the camera moves fast.
- Only one person type (stroke width and face colour can change; no clothes).
- Measured on one Mac (M1 Max, low priority): see the score file and `do-luong.md`.
