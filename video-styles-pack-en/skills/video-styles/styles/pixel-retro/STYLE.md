# pixel-retro

A bright 8-bit / 16-bit game world drawn on a tiny 180 x 320 canvas and blown up 6x with hard pixel edges: 16 colours, a hero sprite with 2-4 animation frames,
a parallax scrolling meadow, chunky game-menu windows and a 5x7 pixel font for every word in the picture.
Tóm tắt (VI): thế giới game 8/16-bit sáng vẽ ở độ phân giải thấp rồi phóng 6 lần không làm mờ, bảng 16 màu, nhân vật sprite nhiều khung, nền cuộn thị sai, cửa sổ menu game và chữ pixel.

Sample: `canh.js` + `kich-ban.json` = "Why do cats land on their feet?" (6 scenes, ~38 s). Preview: `mau/`.

## Look
- Palette (exactly 16, hex): ink `#2d1b3d`, cream `#fff7e6`, sky `#7fd0ff`, sky light `#c4ecff`, grass `#a6f27a #4fcf5a #2c9a55`, dirt `#e8a96a #c98450 #9a5f3a`,
  orange `#ff9f43`, dark orange `#e0702a`, yellow `#ffe14d`, pink `#ff5f8a`, blue `#3b82f6`, purple `#9b6bff`. Every draw call uses a palette index: no other colour exists.
- Resolution: everything is drawn at 180 x 320 with whole-pixel moves, then `drawImage` at 1080 x 1920 with smoothing OFF (nearest neighbour). Never draw at full size.
- Shapes: sprites are built from pixel ellipses, rectangles and lines on a small grid, then a 1-pixel ink outline is added automatically (`gOutline`).
  Sky has an ordered-dither band (Bayer 4x4) between the two blues; shadows and ghosts are dithered, never alpha-blended.
- World: sky, blinking sun, drifting clouds, two hill layers, trees, grass strip, dirt with strata. Every layer is a small canvas built once and scrolled with wrap-around.
- Light: flat, none. Depth comes from layer order and 1-pixel highlights.

## Motion & camera
- Hero frames: stand (2), walk (4), happy (2), air, tuck, land (squash), pre-jump. Frames step at 3-10 fps (hold each), never smooth interpolation.
- A flip is a nearest-neighbour rotation of the sprite grid; a body twist squashes the front or back half vertically (never thinner than 45 %), so nothing goes edge-on.
- Camera: no zoom. The world scrolls slowly (2-3 px/s) in 3 parallax speeds (0.18 / 0.45 / 1.0); in the payoff scene it runs at 46 px/s.
- Cuts: pixel mosaic wipe (12 x 12 px tiles sweeping diagonally, 0.4 s each way, never covers more than 96 %).

## Captions
- Machine subtitles, look `pop` (yellow word being said, dark outline) over the calm dirt band (y 1310-1600 px).
- In-picture text: the 5x7 bitmap font (`text()`), scale 1 = 42 px caps on the 1080 frame, with Vietnamese marks (acute, grave, hook, tilde, circumflex, breve, horn, dot below, d-stroke).
  Chips (`chip()`) are white game windows; titles are yellow with an ink outline and shadow. All words come from the scene's `labels`.
- No engine `big_text`: the hook title is drawn by `canh.js` for the first 3.6 s.

## Music & sound
- Music `playful` (chip-tune feel). Effects: engine automatic (whoosh at cuts).

## Story formula
- Hook in the first 2 s: the question as big pixel letters while the hero does the thing (here: a somersault off a wall onto hay).
- 5-7 scenes, 5-7 s each: window with a zoomed-in part (inner ear), a step-by-step action with dithered ghost frames and numbered chips,
  an X-ray window, a repeated cycle (landing with spring coils), and a payoff scene (coins, banner "LEVEL CLEAR!", confetti).
- One idea per scene; the labels name the thing on screen (1-3 words).

## 5 bright sample topics
1. Why do cats land on their feet? (the sample)
2. Why does a yawn make you want to yawn too?
3. How does a bee find its way back to the hive?
4. Why do we get goosebumps when we are cold?
5. How does a seed know which way is up?

## How to adapt canh.js
1. Copy `styles/pixel-retro/canh.js` and keep the SHARED HELPERS (palette, `R/P/ell/lineTh/dith`, bitmap font `text()`, sprite grid `grid/gEll/gRect/gTri/gLine/gOutline/blit`, `buildWorld/world`, `panel/chip/arrow/spark/coin/heart/puff`, `wipe`).
2. Replace `mkCat()`/`buildSprites()` with your hero (grid about 40 x 30, feet on the last row; give it 2-4 frames per move). Keep the outline pass.
3. Write one entry in `SHOTS` per scene; name it in `kich-ban.json` (`"shot"`). Positions are low-res pixels (x 0-179, y 0-319); ground line `GY = 200`;
   keep story objects between y 40 and 205 (subtitle band is y 218-268). Use `api.wordTime('word')` or fractions of `api.dur` for timing.
4. Put every word in `labels` (JSON). `text()` wraps with `{ wrap: 160 }` and shrinks nothing: shorten long words or use scale 1.
5. Preview: take `--try` frames at the middle of each action and look at the cat at full size.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: crisp square pixels, 16 flat colours, a sprite on a scrolling meadow and a chunky window must be obvious.
- No blurred edges anywhere (a blurred pixel means something was drawn at full size or with smoothing on).
- Sprites never cut by the frame edge; chips and titles do not overlap the hero or each other; Vietnamese marks are not clipped by the border.
- No pure white (`qa.py` blown-out check: cream `#fff7e6` is used instead).
- `qa.py`: 0 jerk peaks away from cuts, loudness -14 LUFS.

## Known limits
- The bitmap font has only capitals; long labels must stay under about 24 characters per line at scale 1.
- Rotated sprites show a little stair-step noise (nearest neighbour); that is part of the look.
- Only one hero style (side view, facing right; flipping is supported). Machine subtitles stay smooth type, not pixel font.
- 16 colours means no gradients: soft light must be faked with dither.
