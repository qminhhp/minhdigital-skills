# blocky-world

A bright daytime world built from cubes: boxy characters with painted faces and hard hats, voxel trees and houses, soft shadows,
a game-style flying camera and chunky "quest" signs. Friendly "story time" explainer for everyday science.
Tóm tắt (VI): thế giới khối voxel ban ngày: nhân vật đầu hộp thân hộp mặt vẽ vui, nhà cây đất bằng khối, bóng đổ mềm, máy quay bay kiểu trò chơi, nhãn chunky, kể chuyện "story time".

Sample: `canh.js` + `kich-ban.json` = "Why do we build houses with triangle roofs?" (6 scenes, ~45 s). Preview: `mau/` grids.
Original look only: generic cubes, no character, logo, texture pack or music from any branded game.

## Look
- Palette (hex): sky `#4aa8f2` to `#d4f0ff`, grass `#6cc24a`, dirt `#9a6a3a`, sand `#f1dc8c`, planks `#dba867`, walls `#fbeed0`,
  roofs `#e5533d` / `#3d86e0` / `#43b05a` / `#8e5bd6`, glass `#9ee0ff`, water `#38a6f0`, leaves `#46a83a` / `#63c24d`,
  sun `#ffd84a`, ink `#1a2a4a`, UI yellow `#ffcf33`. Saturated but never neon; the whole picture stays bright.
- Shapes: only cubes and boxes (terrain is instanced cubes, trees are a log + 3 leaf cubes, houses are boxes + two tiled slabs).
  One accent that is not a cube: the roof slabs and the gable triangle.
- Pixel textures: 16x16 canvas textures made in `khoiTao` (seeded speckle, plank lines, bricks, roof tiles), nearest filtering up close,
  mip-mapped far away. Every grass block gets a tiny random tint so the ground never looks flat.
- Characters (`makeKid`): chunky head cube with a painted face (square eyes with a shine, cheeks, a smile), small box body,
  box arms and legs from pivots, a coloured hard hat. Shirts and hats differ per character; nobody looks like a game mascot.
- Light: bright day, hemisphere + one warm sun, soft PCF shadows (the shadow box follows the shot's focus point), light fog to the horizon.
- Voxel glyphs (`voxelGlyph`): a golden "?" in the hook, a red arrow, a pink heart, all built from small cubes.

## Motion & camera
- Game-style flight (`flight()`): a smooth curve through 3 keys (position + look-at), slow at both ends, never a whip or shake.
- Characters wave, jump for joy, look at the camera (`yawTo`). Water drops, wind streaks and flow cubes are pure functions of `t`.
- Props animate with the words (`cue(api, 'word', fallback)` uses `api.wordTime`): signs pop up, the water pool rises, the frame leans.
- Cuts: quick black dip (engine default).

## Captions
- Machine subtitles, look `pop`: white words, the spoken word yellow and a little bigger, thick dark outline, `*keyword*` stays yellow.
- In-picture signs (`sign()`): white card, thick ink outline, hard drop shadow, pointer tail to the 3D point; text from the scene's `labels`.
- Quest chip (`chip()`): yellow pill top-left ("REASON 1: RAIN"), text from the scene's `chip`.
- Hook title: engine `big_text` in the first 2.4 s.

## Music & sound
- Music `playful`. Effects: engine automatic (whoosh at cuts, pop on the hook title).

## Story formula
- Hook in the first 2 s: a big question + a voxel "?" floating over the subject + a character waving.
- 6 scenes, 5-8 s each: hook, reason 1, reason 2, reason 3, bonus (compare places), payoff (friends jump for joy, heart, rainbow).
- One idea per scene, each shown as something the viewer can watch happen (rain test, wind test, load flow), not a diagram.

## 5 bright sample topics
1. Why do we build houses with triangle roofs? (the sample)
2. Why does a bridge have triangles in its frame?
3. Why are bricks laid in an overlapping pattern?
4. Why do windmill blades turn when the wind blows?
5. Why does a boat made of heavy steel float?

## How to adapt canh.js
1. Copy `styles/blocky-world/canh.js`; keep the SHARED HELPERS (`pix`, `blk`, `makeKid`, `pose`, `makeCloud`, `voxelGlyph`, `flight`, `sign`, `chip`, `cue`).
2. Keep the terrain, trees, sky, sun, kids and `reset()`. Replace the SET PIECES (`makeHouse`, `makeFrame`, trusses, rain, desert) with your props.
   Build every mesh once in `khoiTao`; `reset()` hides or parks everything, then the shot shows what it needs.
3. One entry in `SHOTS` per scene (`shotName(tc, api)`); name it in `kich-ban.json` (`"shot"`). Add `focus(x, z)` so the sun shadow follows.
4. Framing (vertical is narrow: about 4.3 m wide at 10 m away): subject centred, camera 9-12 m away, a character about 5-6 m away.
   Keep subjects above the subtitle band (below y 1300 px).
5. Keep camera lanes free of trees and hills (the tree placer skips z > 3.5; hills only start at z < -10).
6. Put all words in the picture into the scene's `labels` / `chip`, so a translation only edits the JSON.
7. Run `--try` with two times per scene, read the sheet, fix, then render. Export `hop(t, api)` (done) so `qa.py` can flag cut-off subjects.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: cube world + sky blue + red-roof house + chunky signs must be obvious.
- Characters inside the frame (head and hands), feet on the ground, arms not through the head or props.
- Water drops stay on the roof surface (no drop inside the slab), the pool stays inside the rim, the frame beams do not pass through each other.
- Flow cubes ride in front of the beams and walls (not inside them); trusses sit on the walls.
- Signs inside the frame, not covering the main prop; they fade when the camera has left their prop.
- No tree or hill block in front of the camera; no black or empty frame; Vietnamese marks complete (labels are drawn by the engine font).

## Known limits
- Blocky characters only: no faces turning in depth, no sitting, no walking on slopes.
- Instanced terrain (about 2700 cells) is cheap but flat-coloured; far hills are low and plain.
- Roof slabs and the gable are smooth shapes among cubes; trusses are simple boxes, not real joinery.
- The pool is a flat sheet that rises; drops are boxes, not fluid.
- Measured on one Mac (M1 Max, low priority): see the score file and `do-luong.md`.
