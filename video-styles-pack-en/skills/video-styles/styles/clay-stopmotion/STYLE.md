# clay-stopmotion

A plasticine world shot frame by frame: round, lumpy clay objects and a clay buddy with fingerprints and thumb dents, a wooden desk and a
painted cardboard backdrop in soft daylight, and motion that only changes 12 times a second with a small hand-nudged wobble at every step.
Tóm tắt (VI): thế giới đất nặn quay stop-motion: vật và nhân vật tròn trịa có vân tay và vết ấn, bàn gỗ, phông bìa sơn, ánh sáng ngày mềm, chuyển động giật 12 hình/giây và rung nhẹ như tay người dời.

Sample: `canh.js` + `kich-ban.json` = "Why does popcorn pop?" (6 scenes, about 39 s). Preview: `mau/sheet.png`.

## Look
- Palette (hex): clay red `#ec4b3c`, yellow `#ffc61f`, hull gold `#e9a21b`, cream `#fff0cf`, blue `#3f8be0`, green `#58bd57`, teal `#2fb5aa`, orange `#f58a2b`,
  pink `#ff8fa3`, skin `#ffb78a`, ink brown `#4a2a14`; desk wood `#d9a463`; backdrop pastel per scene (sky `#bfe6f5`, peach `#ffd9b8`, rose `#ffc7b8`, lime `#cfeaa8`).
- Shapes: every object is a ball, rod or lathe shape pushed around by smooth noise (`lump()`), so nothing is a perfect sphere. Rods are capsules.
  Faces are painted on with small flat lumps (eyes, cheeks, mouth); arms are sausages on pivots. No sharp edges anywhere; flat clay slabs get a bevel.
- Material: matte standard material (roughness 0.82), marbling from vertex colours (+/- 7%), and ONE shared fingerprint/dent bump map (canvas, made once, seeded).
- Light: bright studio daylight: hemisphere + a warm key light with soft shadows + a cool fill + a small soft environment so the clay never looks flat. Never dark.
- Set: a wooden desk (planks, grain, knots) and a painted cardboard wall behind (fine corrugation stripes). The wall colour changes per scene.

## Motion & camera
- Stop-motion clock: `stepClock(api)` makes `S = floor(tCanh * 12)` and `TS = S / 12`. Everything is posed for `TS`, so each picture is held 2 or 3 frames at 30 fps.
- `put(obj, x, y, z, rx, ry, rz, scale, j)` poses an object and adds a seeded wobble (position, rotation, squash) that changes at every step: the clay "boils". Use `j` 0.2-1.5.
- The fingerprints boil too: the bump texture offset is re-seeded at every step.
- The camera is a tripod nudged between photos: `camAt()` moves by step with a tiny jitter. Slow pushes, no whip pans.
- Pops, jumps and falls are drawn with a parabola of `TS` (`popAt`), so a flight is 8-12 photos, not smooth. Anticipation first: a rattle that grows, then the release.

## Captions
- Machine subtitles `pop`: white chunky words, the spoken word turns yellow. Keep scene lines short.
- In-picture labels (`plaque()`): a cream clay name plaque with a wobbly outline, brown ink text (BeVietnamPro 900, 54 px), a colour dot, a leader line to the part.
  Pop-in with `outBack` on stepped time; the outline jitters at every step. All words come from the scene's `labels`.
- Hook title: engine `big_text` (yellow with a dark outline) for the first 2.2 s.

## Music & sound
- Music `cheerful`. Effects: engine automatic (whoosh at cuts, pop on the hook title). The cut dip is a warm cream flash (`transitionColor`).

## Story formula
- Hook in the first 2 s: the buddy and a pan of kernels; a first kernel pops within 1.5 s.
- 6 scenes, 5-7 s each: question, cut it open, heat, pressure (dial + crack), the pop itself, the happy bowl.
- One idea per scene and one label per idea. Facts only from sources you can name (here: water inside the starch turns to steam, pressure rises, the shell cracks).

## 5 bright sample topics
1. Why does popcorn pop? (the sample)
2. Why does bread rise in the oven? (yeast gas bubbles in the dough)
3. How does a seed push up through the soil? (root first, then shoot)
4. Why do ice cubes crack in a drink? (warm liquid meets very cold ice)
5. How does a magnet pick up paper clips? (the clips become tiny magnets)

## How to adapt canh.js
1. Copy `styles/clay-stopmotion/canh.js` into the project; keep the SHARED HELPERS unchanged
   (`lump`, `makeBump`, `cm`, `blob`, `sausage`, `stepClock`, `put`, `camAt`, `plaque`).
2. Replace the OBJECTS part (kernel, pot, bowl, thermometer, gauge, popcorn, Pip) with your props built from `blob()` / `sausage()` / lathe shapes;
   keep every prop registered through `reg()` so it has an id (the wobble seed) and casts shadows.
3. For a cut-open view keep the clipping-plane trick (`setPlane`): a half mesh + a flat bevelled clay cut face drawn from the same outline.
4. Write one `SHOTS` entry per scene and name it in `kich-ban.json` (`"shot"`). Pose every visible object with `put()` and hide the rest with `hide()`.
   A scene starts from nothing: every shot function must set the visibility of everything.
5. Framing (vertical is narrow, about 2.7 m wide at the subject): stack things up, not sideways. Keep labels between y 340 and 1260 px (`plaque` clamps them).
6. Run `--try` with two or three times per scene (one before and one after each event), read the sheet, then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: round lumpy clay shapes with fingerprints on a wooden desk, never plastic-smooth or flat.
- Motion changes in steps (two or three equal frames, then a change); no smooth glide except the machine subtitles.
- No popcorn or part passes through the pan, bowl or buddy (check the flight arcs and landing spots); nothing cut by the frame edge.
- Labels readable, not over the subtitle, not covering the buddy's face.
- `qa.py`: no blown-out white (the cream popcorn stays below 250), no empty or black frame, no stall longer than the intended holds.

## Known limits
- The fingerprint pattern is one texture shared by all objects, and sphere poles stretch it a little.
- The stop-motion hold is 12 fps for every object; there is no per-object frame rate.
- One buddy design; a new character means building it from lumps (about 25 lines).
- The cut-open kernel is a half mesh with a flat face; it is not a physical simulation of the shell breaking.
