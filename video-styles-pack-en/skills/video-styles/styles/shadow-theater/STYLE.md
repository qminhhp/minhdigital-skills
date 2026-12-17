# shadow-theater

A shadow-puppet show on a bright warm paper screen lit from behind: black cut-out puppets with jointed limbs, lace-like holes and scalloped edges that let the light through; glass and water are translucent coloured film.
Tóm tắt (VI): rối bóng trên màn giấy vàng cam sáng, bóng đen có khớp xoay quanh chốt, viền ren và lỗ cắt lộ ánh sáng, nước và kính là màng màu trong suốt, phụ đề giấy kem.

Sample: `canh.js` + `kich-ban.json` = "The thirsty crow and the pitcher: how stones raise the water" (6 scenes, ~43 s). Preview: `mau/`. Topics are fables or science only: no myth, no religion.

## Look
- Screen (always BRIGHT and warm, never dark): radial light `#fff4c4` (lamp hot spot, centre) to `#ffdc8e` to `#f9b85c` to `#ee9d44` (edges), faint paper fibres and seams, a soft flicker of the hot spot (a few percent, fast sine, no random).
- Puppets: warm black `#1c1209` silhouettes only (no outline colour). Light shows through holes: rows of round holes along the edge (scalloped fringe) and an inner row (lace), small teardrop holes in wings, eye holes with a dot, vein cut-outs in leaves, a ring of holes in the sun.
- Film (translucent colour, drawn behind the black parts): water `rgba(120,215,232) -> rgba(48,160,198)` with a white surface line and ripples, glass tint `rgba(255,226,150,0.3)`, light-bulb glass `rgba(255,214,70)`. Black parts stay on top, so stones inside the water stay black.
- Frame: slim wood posts `#8a4a20 #b87430`, a scalloped vermilion valance `#c9472b` with gold trim `#f4c24e` on top (about 100 px), a wooden table at the bottom (below y = 1655) where the puppet rods end. Everything on the frame is warm and light.
- Shadow softness: every frame the black layer is drawn twice, a 7 px blur at 30 % (soft penumbra) and a 1.3 px blur at 96 % (crisp core).
- Rods: one thin black rod from the crow's body down to the table (authentic puppetry); hidden by the table.

## Motion & camera
- Joints: each puppet part turns around a pin (`part(g, canvas, pinX, pinY, x, y, angle)`): wing around the shoulder, neck around its root (and it STRETCHES with `sy`), head around the neck top, legs around the hips, tail around its root. Inverse "aim" (`aimLocal`) turns the neck and head so the beak reaches a target or as near as the neck allows.
- Camera: slow zoom about a point (1.00 to 1.06 over a scene); one close-up zoom (1.55x) for the explanation scene. The frame (valance, posts, table) never moves.
- Cuts: the lamp flares up to a bright warm flash (0.3 s each side), never a dark dip.
- Physics you can show with numbers: the water level is computed from the pitcher's real inside width and the stones' area, so the water rises by exactly the room each stone takes (see `levelFor`).

## Captions
- Machine subtitles, look `ink`: cream box, hand lettering, keywords red.
- In-picture text: paper tags (cream, brown line, red ink, hand font 46 px) with an optional dotted leader to a point (`label()`); text from the scene's `labels` ("stones: {n}" is replaced by the counter).
- Hook title: engine `big_text` (yellow, ink outline) over the valance, first 2-2.5 s.

## Music & sound
- Music `calm` (soft, plucked feel). Effects: engine automatic.

## Story formula
- Hook in the first 2 s: the question large on top while the main puppet flies in and the problem object (low water) is already visible.
- 5-7 scenes, 6-8 s each: problem, failed try (show the gap with a dashed arrow), idea (light bulb cut-out), action in repeated swoops, close-up "why" with an equal-space diagram, happy ending (drinks, hops, flies off, stars).
- Fable plus one checkable fact (here: stones take up space; real crows can do the trick).

## 5 bright sample topics
1. The thirsty crow and the pitcher: how stones raise the water (the sample)
2. The tortoise and the hare: why steady speed adds up (distance = speed x time on a flat road)
3. The ant and the grasshopper: how a colony stores food for the year
4. The fox and the stork's long beak: why a tall narrow jar suits a long beak (shape and reach)
5. The wind and the sun: why dark clothes feel warmer (a daylight experiment with two cloth puppets)

## How to adapt canh.js
1. Copy `styles/shadow-theater/canh.js`; keep the SHARED HELPERS and the STAGE (`bakeStage`, `render`, `flash`, `label`).
2. In `bakeParts` replace the crow, pitcher and pebbles with your puppets: fill a shape in `INK` (`fillInk`), then punch light holes with `punch`, `holes`, `lace` (k = 1 scallops the edge, k < 1 makes an inner row). Give every moving part its own canvas and note its pin.
3. Draw puppets in `drawCrow`-style functions with nested `g.translate/rotate`; use `aimLocal` for neck-and-head reach.
4. One entry in `SHOTS` per scene fills the state `S` (crow pose, `nLand` stone landing times, `falling`, `bulb`, `overlay`, `stars`, `band`) for time `tc`; `render(t, n)` does screen, film, shadows, frame. Name the shot in `kich-ban.json`.
5. Put every word shown in the picture in `labels`, every "when said" moment in `cues` (`{"idea": "idea"}`).
6. Keep all action between y = 300 and y = 1250 (the ground line is y = 1240); the table starts at 1655.
7. Run `--try` with 2 times per scene, read the sheet, fix, render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: bright orange screen, black silhouettes, scalloped valance and a teal water window must be obvious; the screen is never dark.
- Silhouettes do not merge into an unreadable blob where they overlap (crow over pitcher rim, crow over the stone pile).
- Water level only goes up when a stone lands; stones inside are below the surface; the crow's beak reaches the water only in the last scene.
- Nothing important is cut by the frame edge; tags are not on top of the crow's head or beak.
- Light-bulb, stars, question mark show holes (light) and are not solid blobs.
- `qa.py`: no jerk peaks away from cuts, loudness -14 LUFS, no blown-out white (the flash is warm cream `#fff1c4`).

## Known limits
- Silhouettes are flat and face left or right only; no turning in depth.
- The pitcher's water maths is exact for the stones and the pitcher drawn here; a new vessel needs its own width table (`PW`) and stone slots.
- The crow is one baked design; other animals need new parts and their own pins.
- The camera zoom does not move the frame (valance, posts, table), which is intended.
- Vertical 9:16 only in the sample.
