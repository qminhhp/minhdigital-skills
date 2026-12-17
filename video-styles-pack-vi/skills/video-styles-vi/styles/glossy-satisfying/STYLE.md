# glossy-satisfying

Shiny PBR objects in a bright pastel studio with a soft mirror floor: macro close-ups, parts that slide into place, a clean slice,
curls and grains in slow motion, slim frosted tags. No x-ray: the "inside" is a product-style cross-section, not glass.
Tóm tắt (VI): vật thể 3D bóng PBR trong studio sáng, sàn phản chiếu nhẹ, cận cảnh macro, bộ phận trượt vào khớp, lát cắt gọn, vỏ bào và hạt quay chậm, nhãn mảnh mờ; khác xray-cutaway (không kính X-quang).

Sample: `canh.js` + `kich-ban.json` = "What happens inside a pencil sharpener?" (6 scenes, ~47 s). Preview: `mau/` grids.

## Look
- Palette (hex): studio `#d6eaff` to `#f6f1fb` (floor `#f6f1fb`), body `#10c4b0` (any saturated glossy colour), pedestal `#ffffff`,
  paint `#ffcf2e`, eraser `#ff8fa6`, wood `#f2cd96`, graphite `#4a4f5c`, steel `#cfd7e0`, cut face `#fff3d6`, ink `#26324d`, accent `#ff5d8f`.
- Material: `gloss()` = MeshPhysicalMaterial, roughness 0.14, clearcoat 1; `metal()` = metalness 1, roughness 0.2. Look comes from a
  soft-box reflection map built once (`makeEnv`: big white panels, a warm and a cool strip, two small colour accents). Keep the panels
  brighter than white (values above 1) or the highlights go flat.
- Floor: a mirror. `renderStudio()` draws the hero flipped under the floor, then the upright hero and a floor sheet (80 % near, 98 % far)
  on top. Everything that should reflect lives inside the `hero` group. Contact shadow: a `ShadowMaterial` plane.
- Cut: `cutMat()` clips a lathe body with a world plane and paints every face seen from inside flat cream, so a slice has a clean cut face
  without any capping geometry. Slot walls are closed with `capGeo()`.
- Light: bright, soft, from above-left + a cool rim light. Never dark or moody; no x-ray, no glow shaders.

## Motion & camera
- Macro dolly and slow orbit (`camAt`, ease in-out), 3-6 m from a 2-3 m object, elevated 15-25 degrees, mostly from the left-front so curls show in profile.
- Satisfying moves: parts glide in with a small overshoot (`ease.outBack`), a screw spins down, the near half of the body slides away,
  the pencil twists (it carries a printed "HB" so the rotation reads), a wedge-shaped curl pays out of the slot, grains hop once on the floor.
- Slow motion: piecewise time (x1, then 1/4, then 1/16, integrated so there is no jump); a pink badge says SLOW-MO 4x / 16x.
- Cuts: quick black dip (engine default).

## Captions
- Machine subtitles, look `classic`: translucent dark pill, white words, keywords yellow. Readable on the pale studio.
- In-picture tags (`tag()`): dot on the 3D point, thin leader line, small frosted pill with a pink dot; text from the scene's `labels`.
  Badge (`badge()`) top-left for slow-motion. Hook title: engine `big_text` for the first 2.4 s.

## Music & sound
- Music `calm` (or `cheerful`). Effects: engine automatic (whoosh at cuts, pop on the hook title).

## Story formula
- Hook in the first 2 s: the glossy object already doing its satisfying thing (a curl peeling) + a short title.
- 6 scenes, 6-8 s each: hook, three parts assemble, slice open, the action begins, slow-motion detail, payoff (what is left / one surprising fact).
- Every scene is one physical event the viewer can watch; labels name only the thing in view.

## 5 bright sample topics
1. What happens inside a pencil sharpener? (the sample)
2. How does a zipper lock its teeth together?
3. What is inside a ballpoint pen that makes it write?
4. How does a retractable pen click in and out?
5. How does a salt and pepper mill grind?

## How to adapt canh.js
1. Copy `styles/glossy-satisfying/canh.js`; keep the SHARED HELPERS (`gloss`, `metal`, `cutMat`, `makeStudio`, `makeEnv`, `renderStudio`, `camAt`, `tag`, `badge`, `cn`).
2. Replace the OBJECT part with yours. Put every mesh in `hero` (so it reflects). For a sliceable body use `profile()` + `makeBodyHalf()`
   (a lathe sector, any profile of (radius, axial) points drawn from the axis round the outside); two copies with planes `pA` (far half) and `pB` (near half).
3. Anything that touches must be computed, not eyeballed: put the contact maths in one function (here `Rb`, `xAt`, `pencilState`) and test
   the paths of moving things against the body in a small Node script before rendering (see "Soát" in the project notes).
4. One entry in `SHOTS` per scene; name it in `kich-ban.json` (`"shot"`). `cue` in the scene JSON lists the words that trigger tags and moves
   (each language names its own words). Time-warp with a `run` variable for slow motion.
5. Framing (vertical is narrow): a 2.3 m object needs the camera about 6 m away (fov 40); macro 3.5-4 m. Keep tags between y 330 and 1280 px.
6. Run `--try` with two times per scene, read the sheet, then render. Check every contact at 0.5 s steps.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: pale studio + glossy colour object with a visible reflection under it must be obvious.
- The pencil never enters the wall (its radius follows the bore), the curl never touches the body, grains never pass through the body or pedestal.
- The cut face is flat cream with no holes, the near half leaves the frame cleanly, no seam when the halves meet.
- Tags readable (at least 34 px), inside the frame, not over the subtitle; badge does not cover the object.
- `qa.py`: no jerk peaks away from cuts (slow motion has no jump), no blown-out white (the studio stays below 250).

## Known limits
- Pale studio colours sit close to white: `qa.py` may report a high white share; keep the floor and sky below 250.
- The reflection is a flipped copy faded by the floor sheet, not a true blurred mirror; tilted shots show the flip clearly.
- The cut face is flat cream, with no material layers; thin parts (the blade is a box plate) show no chamfer.
- The curl is a ruled strip along a spiral, not a simulated ribbon; it is checked against the body for one fixed set of parameters.
- Measured on one Mac (M1 Max, low priority) and on the remote farm: see the score file and `do-luong.md`.
