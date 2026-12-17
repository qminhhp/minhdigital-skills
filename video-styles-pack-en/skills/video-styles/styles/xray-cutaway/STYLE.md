# xray-cutaway

A mechanical object turns in a bright studio, then its shell becomes see-through x-ray glass: brass gears mesh and turn,
cyan energy flows through the parts, callout labels name each step, and the action slows down 4x then 16x.
Tóm tắt (VI): đồ vật cơ khí 3D bóc lớp kiểu X-quang trong studio sáng: vỏ kính trong, bánh răng đồng ăn khớp, dòng năng lượng xanh, nhãn chú thích, quay chậm 4x/16x.

Sample: `canh.js` + `kich-ban.json` = "What is inside a wind-up toy car?" (6 scenes, ~37 s). Preview: `mau/sheet.png`.

## Look
- Palette (hex): studio `#eef4fa` to `#d5e1ee`, floor `#e3eaf2` with a faint grid, turntable `#cdd8e4`;
  object shell `#e0352a` (any saturated colour), x-ray glass `#2b8fe6`, brass `#e3b04b` / `#c99a3c`, steel `#b4c0cc`,
  tyres `#2c313b`, energy cyan `#16c6ff`, text ink `#14283c`, label teal `#0b8796`.
- Shapes: clean product-like forms (extruded side profile with soft bevels), real gear teeth (`gearGeo`), spirals, axles.
- X-ray: a fresnel glass shader (`xrayMat`): clear in the middle, blue at grazing edges. Parts nearest the camera
  (near wheels) fade to ghosts so the inside stays visible.
- Material: physical/standard PBR with a soft studio reflection map (made once in `khoiTao`), metals stay shiny.
- Light: bright, soft, from above-front + a cool rim light; soft shadows on the floor. Never dark or moody.

## Motion & camera
- Product turntable for the hook, then a scan line sweeps across and swaps solid for glass (clipping planes).
- Close-ups slide in slowly (`camAt`, ease in-out). Gears always turn by the meshing maths (`mesh()`), so teeth
  interleave at every frame and never pass through each other.
- Slow motion is done on the angle (piecewise speed x1, x1/4, x1/16, integrated, so there is no jump); a badge says 4x/16x.
- Energy: small cyan dots with a soft halo follow a path through the parts.
- Cuts: quick black dip (engine default).

## Captions
- Machine subtitles, look `label`: off-white card with a teal bar, dark text, keywords teal. Clean and technical.
- In-picture callouts (`callout()`): dot on the part, teal leader line, card with 1-4 words; badge (`badge()`) in the
  top-left for "SLOW-MO 4x", step numbers, the final payoff. All words come from the scene's `labels`.
- Hook title: engine `big_text` for the first 2-2.5 s.

## Music & sound
- Music `cheerful` (or `calm`). Effects: engine automatic (whoosh at cuts, pop on the hook title).

## Story formula
- Hook in the first 2 s: the shiny closed object + a surprising question ("NO BATTERY?").
- 6 scenes, 5-7 s each: whole object, x-ray reveal, part 1 (store), part 2 (transfer), slow-motion detail, payoff.
- One part per scene, one label per idea, finish by closing the shell and showing the object working.

## 5 bright sample topics
1. What is inside a wind-up toy car? (the sample)
2. How does a bicycle's gears make hills easier?
3. What happens inside a mechanical kitchen timer when it ticks?
4. How does a hand-crank torch make light without batteries?
5. How does a music box play a tune from a metal comb?

## How to adapt canh.js
1. Copy `styles/xray-cutaway/canh.js` into the project; keep the SHARED HELPERS unchanged
   (`makeStudio`, `xrayMat`, `gearGeo`, `mesh`, `callout`, `badge`, `camAt`, `haloTexture`).
2. Replace `makeCar()` with your object: the shell as a `Shape` side profile extruded across the width
   (keep `K.shell` + `K.xray` sharing one geometry), then the inner parts. Keep every inner part at least 3 cm inside
   the shell profile; parts in different depth planes (z) may overlap on screen but must not touch in 3D.
3. Gears that touch: choose tooth counts N and one module M; put centres exactly (N1 + N2) * M / 2 apart and set
   angles only through `mesh(angle1, N1, N2, directionFrom1To2)` (see `setGears`). Never set a meshing gear's angle by hand.
4. Write one `SHOTS` entry per scene; name it in `kich-ban.json` (`"shot"`). Use `xrayMix(0..1)` for solid to glass,
   `scanAt(x)` for a scan line, `dotsFlow()` for energy, `callout()`/`badge()` for words from `labels`.
5. Framing (vertical is narrow): a 2.2 m object needs the camera about 5.5-6 m away; close-ups 1-3 m.
   Keep callouts between y 330 and 1280 px (the function clamps them).
6. Run `--try` with two times per scene, plus three times inside the slow-motion scene; read the sheet; then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: pale studio + red object, then blue glass with gold gears must be obvious.
- Teeth of touching gears interleave in every frame of the slow-motion scene (look at 0.5 s steps there).
- No inner part pokes out of the shell; the object is not cut by the frame (except when it drives away at the end).
- Callouts readable, inside the frame, not over the subtitle; badge does not cover the object.
- `qa.py`: 0 jerk peaks away from cuts (slow motion has no jumps), no blown-out white (studio stays below 250).

## Known limits
- Gear teeth are straight trapezoids, not true involute curves (they look right at video size, not for engineering).
- The glass is a shader trick, not real refraction; very close shots of the glass roof look like flat blue panels.
- One sample object; a new object means modelling it from shapes (about 60-120 lines).
- Measured on one Mac (M1 Max, low priority): see the score file and `do-luong.md`.
