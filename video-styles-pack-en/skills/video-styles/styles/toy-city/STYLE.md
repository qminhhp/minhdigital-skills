# toy-city

A miniature toy town seen from high above with a tilt-shift look: the top and bottom of the picture are blurred, a sharp band stays in the middle,
pastel daylight, rounded toy blocks, round trees, little cars that drive along lanes, painted road arrows, and clean white info pins with arrows.
Tóm tắt (VI): thành phố đồ chơi thu nhỏ nhìn từ trên cao kiểu tilt-shift (mờ trên dưới, giữa nét), màu pastel ban ngày, nhà khối bo tròn, cây tròn, xe nhỏ chạy theo làn, mũi tên sơn trên đường, nhãn trắng gọn có mũi tên chỉ hạ tầng.

Sample: `canh.js` + `kich-ban.json` = "How does a roundabout keep traffic moving?" (6 scenes, about 40 s). Preview: `mau/sheet.png`.

## Look
- Palette (hex): grass `#bfe7a4`, asphalt `#c5cbd9`, pavement `#f6ecda`, river `#93d4f2`, lane dashes `#fff3b0`, paint white `#ffffff`, ink `#243a5c`;
  walls `#ffe3d6 #dff1ff #fff4c2 #e2f6d8 #f1e1ff #ffe9f0`; roofs `#ff9a8a #ffc861 #7fd6c2 #9bb8ff #c9a6f2`; cars `#ff8a7a #6ec1ff #ffd35a #7fdcb0 #b79bff #ffffff #ff9ec7`.
- Shapes: rounded blocks (`rbox`), box buildings with a window texture and a flat roof or a small pyramid, round trees (low-poly spheres on a stub),
  a pink blossom tree on the roundabout island, gatehouses at the ends of roads. Cars are two rounded boxes plus four wheels.
- Camera: a long lens (20 degree field of view) far away and high (elevation 40-58 degrees): flat, map-like, with strong depth of field.
- Tilt-shift: the scene is drawn to a render target, then a 40-tap disc blur whose radius grows with the distance from a horizontal sharp band
  (`qMat.uniforms.focusY/band/maxR`); a mild saturation boost finishes the miniature grade. Labels are drawn after the blur, so they stay sharp.
- Light: bright, soft sun from the upper left with soft shadows, a sky-and-grass hemisphere light, neutral tone mapping. Never dark.

## Motion & camera
- Slow orbit or push-in on one place (`camOrbit(x, y, distance, elevation, azimuth)`); a sweep between two places in one scene takes about 1 s (ease in-out).
- Cars are the motion: they come from a small traffic simulation built once in `khoiTao` (see "Traffic" below); every car position is a function of `t`.
- Water ripples scroll with `t`; signal lamps change with `t`; conflict dots pulse; nothing else moves, so the town stays calm.

## Traffic (the part to keep checked)
- `simulate(spawns, t0, t1)` (between the `<SIM>` markers, no THREE inside) runs the whole video once at 30 Hz: lanes on the right, a counter-clockwise ring,
  yield lines, signals, and car-following. `planTraffic()` lists who spawns where and when; scene 2 is choreographed (car B passes, car A waits, then goes).
- Cars start and end under a gatehouse (they vanish where nobody can see). Pool of 56 car meshes.
- Overlap check (always run it after changing the plan or the lane geometry; also for the Vietnamese cut, whose scene times differ):
  `node styles/toy-city/sim-test.js canh.js 5.12,6,8,6.92,7.64,6.7` (scene durations from `tam/kb.json`) runs the same `pickTraffic()` the scene runs and prints the chosen seed,
  overlap frames between oriented car boxes (margins 0 / 0.15 / 0.3 m), the empty-ring share per scene and every roundabout wait longer than 3 s.
  `khoiTao` also runs this self-check: it tries seeds a, b, c... and keeps the first plan with 0 overlaps at a 0.15 m margin and a busy ring in every scene.
  The shipped sample reports 0 overlaps at 30 Hz in both language cuts (EN seed b, VI seed a at the time of writing).

## Captions
- Machine subtitles `label` (white card, teal bar). In-picture pins (`pin()`): white rounded card with a colour bar, 46 px BeVietnamPro 800, an arrow to the point
  and a pulsing ring. All words come from the scene's `labels`.
- Hook title: engine `big_text` for the first 2.3 s. Light cut dip (`transitionColor`).

## Music & sound
- Music `cheerful`. Effects: engine automatic.

## Story formula
- Hook in the first 2 s: the whole town and the question ("NO RED LIGHT?").
- 6 scenes, 5-8 s each: overview, the rule, the comparison (two places), the physics of the curve, the contrast, the payoff with three tags.
- One piece of infrastructure per scene; every claim must be checkable (here: 32 conflict points at a four-way crossroads vs 8 at a single-lane roundabout).

## 5 bright sample topics
1. How does a roundabout keep traffic moving? (the sample)
2. How does a drawbridge let boats and cars share one river?
3. How do traffic lights know when to change? (timers and sensors)
4. How does a train station platform keep passengers safe? (yellow line, gap, one door at a time)
5. How does a bike lane keep bikes and cars apart? (paint, kerb, a separate light phase)

## How to adapt canh.js
1. Copy `styles/toy-city/canh.js` into the project; keep the SHARED HELPERS and the tilt-shift pass unchanged.
2. Replace `buildDistrict()` with your infrastructure (roads, signs, signals). Keep one flat slab per marking, and keep everything below y = 0.1 so it cannot hide cars.
3. Change `mkPath()` and `planTraffic()` for your lanes and who drives where; then run the sim check. Paths need a hold line (`sHold`) where cars may wait.
4. Write one `SHOTS` entry per scene; name it in `kich-ban.json` (`"shot"`). Use `camOrbit()` and `pin()`; every pin text comes from `labels`.
5. Framing (vertical is narrow, about 14-18 m of ground across at the subject): keep pins between y 340 and 1255 px (clamped); the subtitle sits at y 1310-1600.
6. Run `--try` with two times per scene (one before and one after the main event), read the sheet, then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: a blurry-edged miniature town with a sharp middle, pastel greens and roofs, small coloured cars on grey roads.
- Cars never overlap, never cross a stopped car, and stay in their lanes; the waiting car waits at the line, not on the ring.
- No label over the subject or over the subtitle; no pin text cut by the frame edge.
- The blur does not make the focus band empty: the sharp middle contains the roundabout or crossroads.
- `qa.py`: no blown-out white (road paint stays below 250), no empty frame, no jerk peaks away from cuts.

## Known limits
- The tilt-shift blur is one pass by screen height, not depth-based: tall buildings near the top blur like the ground.
- Cars are simple rounded boxes; they do not use indicators and the simulation has no lane changes.
- The simulation is a small rule set (yield window, signals, follow-the-leader); heavy random traffic can queue for several seconds, so the plan is sparse and checked.
- The crossroads conflict dots are drawn at plausible places (16 crossing, 8 merging, 8 splitting); the roundabout's 8 dots sit exactly at the 4 entries and 4 exits.
