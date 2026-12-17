# comic-listicle

A numbered list told as a roughly drawn comic, as if it was made in a very simple paint program: shaky hand-drawn outlines, flat colour fills that spill past the lines,
numbered frames (#1 #2 #3), loud banners, speech bubbles and simple happy faces.
Tóm tắt (VI): danh sách đánh số kể bằng truyện tranh vẽ thô kiểu phần mềm vẽ đơn giản: nét run tay, màu tô phẳng tràn viền, khung tranh "#1 #2 #3", băng rôn chữ đậm, bong bóng lời, mặt nhân vật đơn giản vui.

Sample: `canh.js` + `kich-ban.json` = "3 everyday things invented by happy accident" (5 scenes, ~40 s): microwave oven, sticky notes, potato chips (told "the popular story says"). Preview: `mau/`.

## Look
- Palette (hex), flat and saturated: ink `#14110f`, paper `#f6f2e4`, red `#e8312a`, yellow `#ffe21f`, blue `#2d6cdf`, green `#2dbb4e`, orange `#ff8f1f`, pink `#ff7fb0`, cyan `#4fd0ee`, skin `#ffd3a0`, brown `#7a4a21`.
  One bright page colour per scene (yellow, sky `#9fe0f5`, pink `#ffc1d9`, orange `#ffcd6b`, green `#a8e8a0`) with a halftone dot fade. Never dark.
- Line: ink outlines 6-12 px, drawn as straight segments with a fixed hand error per point plus a small re-draw wobble that changes 10 times a second (`shape()`, `line()`, `thick()`).
- Fill: flat, no gradients, no shading; the fill is deliberately drawn a few pixels OFF the outline so colour spills over one side and leaves a gap on the other (`shape(..., {spill})`).
- People (`guy()`): round head with two dot eyes, brows and a mouth that changes the mood (happy, wow, grin, grumpy), a trapezoid torso, outlined noodle arms and legs, tiny shoes. No existing meme faces.
- Page furniture: a yellow starburst number badge (`#1`), a skewed colour banner with a white sticker-lettered title, a yellow caption box in a panel corner, speech bubbles in Patrick Hand, "POP!" bursts.

## Motion & camera
- Panels pop in with an overshoot, the badge spins in, speech bubbles pop on the spoken word (`api.wordTime` through the scene's `sync` list); radar waves, popcorn, chips and the glue drip loop.
- People sway and wave; lines re-draw at 10 fps (jittery hand feel) while objects move smoothly.
- Cuts: a comic PAGE SLIDE (0.32 s, old page leaves left, new page comes in, a black edge line between). No black dip.
- No camera moves: the page is the stage. Every scene always has something looping, so nothing freezes for 2 s.

## Captions
- Machine subtitles, look `label`: light caption card with a teal bar and bold keywords in teal (looks like a comic caption box).
- In-picture words come from the scene's `labels`: badge, title banner, panel captions, bubbles, burst words (34-60 px, Patrick Hand in bubbles, Be Vietnam Pro Black elsewhere).

## Music & sound
- Music `cheerful`. Effects: engine automatic (whoosh at the page slide).

## Story formula
- Hook in the first 2 s: the list title on a red banner ("3 EVERYDAY THINGS INVENTED BY HAPPY ACCIDENT!") and three numbered frames with "?" already on screen at frame 0.
- One scene per list item (7-10 s): badge + title, panel A = the setup (caption box + a bubble), panel B = the payoff (a burst word + a bubble). Say "the popular story says" when the history is not certain.
- Recap scene: the same three frames now show their pictures, the host cheers with one bright takeaway bubble.

## 5 bright sample topics
1. 3 everyday things invented by happy accident (the sample)
2. 3 animals with surprising habits (otters hold hands, crows use tools, octopuses open jars)
3. 3 simple tricks to remember things (write it, say it, tell a friend)
4. 3 inventions that started as toys
5. 3 kitchen science facts (why onions make us cry, why bread rises, why popcorn pops)

## How to adapt canh.js
1. Copy `styles/comic-listicle/canh.js`; keep the SHARED HELPERS block (`shape`, `line`, `thick`, `txt`, `burst`, `banner`, `caption`, `bubble`, `panel`, `dots`).
2. Each list item is a shot built with `item(tc, api, L, S, cfg)`: set `bg`, `bg2`, `banner`, `fillA`, `fillB`, `seed` and write `A()` and `B()` that draw into a 940 x 360 panel (feet of people at y 315, floor band from y 305).
3. Make people with `guy({x, y, s, shirt, hair, mood, hat, glasses, armL, armR})`; props are small functions (`microwave`, `note`, `chip`, `radar`): copy one, change the shapes with `shape(points, fill, seed)`.
4. Every word in the picture comes from `labels` = `[badge, title, caption A, caption B, bubble A, bubble B, burst word]` (hook and recap have their own lists, see the comment above each shot); spoken trigger words go in `sync` (`[word for panel A, word for panel B]`).
5. Layout (1080 x 1920): badge and banner y 330-480, panels y 525-885 and 915-1275, subtitles y 1310-1600. Keep bubbles inside the panel (`bubble()` clamps them) and away from heads.
6. Add or remove items by adding a shot to `SHOTS` and to the scene list; keep the hook and recap shots first and last.
7. Run `--try` with two times per scene, read the sheet, fix, then render.

## QA checklist (what to look at in the 0.5 s sheet)
- At 160 px wide: flat bright page colour, yellow starburst number, thick black outlines, white comic panels with simple people must be obvious.
- Bubble tails point at the right speaker; no bubble or caption covers a face; nothing cut by a panel edge; badge and banner do not collide.
- Page-slide frames (first 0.32 s of every scene after the first) show two pages side by side with a black edge, no half-drawn frame.
- Fill spill is visible but small (not a smear over a face); text stays readable (>= 34 px).
- `qa.py`: 0 jerk peaks away from cuts, loudness -14 LUFS, no blown-out white (paper stays `#f6f2e4`, text white is `#f3efe3`).

## Known limits
- People cannot turn around, sit, or hold objects convincingly (hands just reach near props); one body type with colour and hat changes.
- Lines re-draw at 10 fps; this reads as "hand redrawn", but fast camera-like moves are not part of the style.
- Facts: the sample uses "the popular story says" for the microwave and the chips; check every date and name before you reuse a topic.
- Measured on one machine only: see the score file and `do-luong.md`.
