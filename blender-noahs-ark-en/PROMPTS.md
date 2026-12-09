# The prompts (pasted in Antigravity on 8 and 9 Dec 2026)
Paste them in this order, in the same conversation. Change the Blender path if yours is different (Windows: the folder where blender.exe is).

## Prompt 1: Check Blender and render one test image (Step 3)

```text
I'm new to Blender. Blender is installed at /Applications/Blender.app. Run it in background mode (no window) and tell me its version. Then render one small test image of the default scene with the EEVEE engine at 640x360 into a folder named test in this project, and tell me how many seconds the render took. Work only inside this project folder.
```

## Prompt 2: The main prompt: noah.py builds all 6 shots (Step 4)

```text
Make a beautiful, cinematic 3D short film in Blender about Noah's Ark (Genesis chapters 6 to 9). Write ONE standalone Python script, noah.py, that builds everything from an empty Blender scene using code only (no downloaded models, textures, HDRIs or add-ons) and renders with:
/Applications/Blender.app/Contents/MacOS/Blender -b -P noah.py

Look: an epic but calm animated Bible storybook film. Soft volumetric light, atmospheric haze, rich materials, smooth slow camera moves. No text inside the 3D scene. Do not show God in any form. No people, or only tiny far-away silhouettes with no faces.

Six shots, 24 frames per second:
1. (12 s) The finished wooden ark on a grassy hill at dusk. Dark storm clouds gather, warm last sunlight on the hull. Slow dolly-in.
2. (12 s) The storm begins: heavy rain, lightning flashing inside the clouds, water rising over the land around the ark.
3. (13 s) The ark alone on a huge stormy ocean: big rolling waves, rain, camera low near the water, slowly tracking alongside.
4. (11 s) Calm after the flood: mist over still water, mountain peaks rising out of the water, the ark resting on a mountain slope (Ararat).
5. (12 s) A white dove flies out of a window of the ark and away over the water; then, closer, the dove flies back with a fresh green olive leaf in its beak.
6. (15 s) A rainbow across the clouds above the ark on the mountain, golden sunlight breaking through, camera slowly rising.

The ark: a long wooden hull, almost box-shaped but with a gently curved bow and stern, visible horizontal planks, dark pitch (tar) on the lower hull, a long cabin with a roof on top, one row of small windows and a big side door. Length to width to height about 300:50:30.

Technique: EEVEE, AgX view transform, Ocean modifier for the sea, procedural materials (noise and wave textures) for wood planks, rock, grass and clouds, world volume or volume boxes for haze and light shafts, rain as thin moving streaks near the camera, lightning as short flashes. Every camera move eases in and out, no jumps.

The script must read these environment variables: SHOT (1 to 6), FRAMES (for example "1,144,288", or "all"), RES_PCT (default 100), ASPECT ("16:9" = 1920x1080, default, or "9:16" = 1080x1920; in 9:16 reframe the camera so the main subject stays in the frame), OUT (folder for PNG frames). Print how many seconds each frame took.

Then test it: for each shot render 3 frames (start, middle, end) at RES_PCT=50 and put them into one contact-sheet image with labels (shot and frame). ffmpeg is at /opt/homebrew/bin/ffmpeg. Look at the contact sheet carefully yourself and fix anything that looks wrong or ugly (black frames, floating objects, ark too small or cut off, flat grey lighting, blown-out white areas, broken shapes) before you show it to me. Tell me the seconds per frame. Work only inside this project folder.
```

## Prompt 3: Fix round 1 (after switching model) (Step 5)

```text
The previous model ran out of quota before it could check its work, so I switched models. The test render has finished: 18 frames are in test/frames and the logs are in test/logs. Keep noah.py and fix it. First make the contact sheet (tools/contact_sheet.py) and look at it.

Here is what I see, please fix all of it:
1. Everything is too hazy and low in contrast. Shots 1, 4 and 6 look washed out (brown or beige fog over the whole picture). Use much less fog, keep it only in the distance, and give each shot a clear light direction with real shadows.
2. Shot 1: the sky should be dark storm clouds with a warm, low golden sun breaking through on one side and lighting the ark. The ark is too small in the frame; it should fill about half the width by the end of the dolly-in.
3. Shots 2 and 3: the lightning flash turns the whole middle frame milky white. Keep flashes short and only inside the clouds, never blow out the picture. The rain streaks are too thick and too bright; make them thinner and more transparent.
4. Shot 3 end: the ark looks like a flat slab sinking in the water. Show it riding the waves, with the hull clearly above the water line and the camera a bit higher.
5. Shots 4 and 6: the mountain has strange horizontal stripes like terraces. Make it look like real rock with snow on the peak. The ark is tiny; bring the camera closer so the ark is clearly the subject.
6. Shot 5: in the middle frame the dove is not visible at all. Keep the dove big enough to see in every frame. In the close shot the dove looks like a round toy; give it a real dove shape: a smaller head, a beak, a long body, a tail and wings with feathers.
7. Shot 6: make the light warm and golden (late afternoon sun), with blue sky showing between the clouds, and keep the rainbow.

After fixing, render the same 18 test frames again at RES_PCT=50, make a new contact sheet, look at it, and fix anything still wrong before you show me. Tell me the seconds per frame.
```

## Prompt 4: Fix round 2 (Step 6)

```text
Much better, the mountain and the light work now. Round two, fix only these and keep everything else the same:
1. Shot 5 close-up: the bird looks like a goose or a heron (long neck, long thin beak). A dove has a short neck, a small round head, a short beak, a plump round chest and a medium tail. The wings still look like combs with spikes: make soft rounded feathers that overlap, folded close to the body while it sits.
2. Shot 3: the white foam on the sea looks like marble or snow lying on the water. Keep foam only as thin white lines on the crests of the waves and in the wake of the ark, and make the waves bigger and rolling, so it feels like a storm at sea.
3. Shot 5 middle: the single mountain is a perfect cone. Give it an irregular rocky shape like the mountain in shot 4.
4. Shot 6: the ground near the ark looks like desert sand with pebbles. Make it wet dark rock with patches of fresh green grass, as if the water just left.

Render the same 18 test frames at RES_PCT=50 again, make the contact sheet, look at it and tell me the seconds per frame.
```

## Prompt 5: Vertical 9:16 version (Step 7)

```text
Now the vertical version for Shorts and TikTok. Render the same 3 test frames of every shot with ASPECT=9:16 at RES_PCT=50 and make one contact sheet. Check that the main subject of each shot (the ark, the dove, the rainbow) stays inside the frame and out of the bottom 20% of the picture, where subtitles will go. Fix the 9:16 cameras if needed, without changing the 16:9 version. Tell me the seconds per frame.
```

## Prompt 6: Edit the film in Blender's Video Sequence Editor (Step 10)

```text
Now put the film together. The full renders are in renders/16x9/shot1.mp4 to shot6.mp4 (24 fps). The narration is in voice/en/01.wav to 07.wav, one file per line, and the subtitle text is in voice/en/lines.txt (line N goes with file N). The music is music/peaceful-desolation.mp3, "Peaceful Desolation" by Kevin MacLeod (incompetech.com), licence CC BY 4.0. Fonts are in the fonts folder.

Write assemble.py that uses Blender's Video Sequence Editor (run it with Blender -b -P assemble.py) to make film-en.mp4, 1920x1080, 24 fps:
- A 4-second title over the start of shot 1: "Noah's Ark", with a small line "Genesis 6–9" under it, fading in and out.
- The six shots in order, with 1-second cross-dissolves.
- Narration line N starts 1 second after shot N begins (lines 1 to 6). If the line before is still playing, start 0.8 seconds after it ends instead. Never cut a voice line.
- Subtitles burned in at the bottom for each line, at most 2 lines on screen, white text on a soft dark box.
- Music under everything, about 18 dB below the voice, fade in 2 s, fade out 3 s at the very end.
- A 6-second end card on black with line 7 of the narration: "Genesis 6–9", "Music: Peaceful Desolation, Kevin MacLeod (incompetech.com), CC BY 4.0", "Made with Blender + AI".
- Then use ffmpeg (/opt/homebrew/bin/ffmpeg) only to set the loudness to -14 LUFS with true peak at or below -1.5 dBTP (two-pass loudnorm), copying the video stream.

Do the same in Vietnamese: voice/vi/ and voice/vi/lines.txt, title "Nôê và con tàu" with "Sáng Thế Ký 6–9", end card "Sáng Thế Ký 6–9", "Nhạc: Peaceful Desolation, Kevin MacLeod (incompetech.com), CC BY 4.0", "Làm bằng Blender + AI", output film-vi.mp4.

Check both files yourself: length, a contact sheet of 12 frames each, and the measured loudness and true peak.
```

## Prompt 7: Edit the vertical films (Step 10)

```text
Now the vertical versions. The full vertical renders are in renders/9x16/shot1.mp4 to shot6.mp4 (1080x1920). Use assemble.py the same way to make film-en-vertical.mp4 and film-vi-vertical.mp4 at 1080x1920, with the same voice, music, title and end card, and keep the subtitles and titles above the bottom 20% of the picture. Check both files: length, a 12-frame contact sheet, loudness and true peak.
```

## Round 3 (9 Dec 2026): grass and the ark

The film was already published when we did one more round, because the grass looked like a flat green carpet and the ark looked like a toy. Prompt 8 went to Claude Opus 5.5 in a new conversation; after 22 minutes it used the rest of the weekly Claude limit, half-way through. We switched to Gemini 4 Neon (High) and sent prompt 8b, then one more round, prompt 9. `noah.py` in this folder is the version after prompt 9.

## Prompt 8: Fix round 3, grass and the ark (Step 6b)

```text
This project has noah.py, which builds the 6 shots of a Noah's Ark film from code (run with /Applications/Blender.app/Contents/MacOS/Blender -b -P noah.py), and tools/contact_sheet.py for test sheets. Round three: the film works, but two things still look cheap. Keep everything else (camera moves, timing, sky, sea, dove, rainbow, the ASPECT/SHOT/FRAMES/RES_PCT/OUT variables) exactly the same.

1. The grass in shots 1 and 2 is a flat smooth green surface. Make real grass: use Geometry Nodes (or hair particles) to scatter thousands of grass blades on the hill near the camera, with real height, slightly different greens and dry yellow tips, and a gentle wind sway that moves over time. Further away, a cheaper grass texture is fine. Add wildflowers, a few rocks and low bushes in the foreground so the ground has depth. In shot 2 the grass should look wet and bend more in the storm wind.
2. The ark looks like a toy. Make it look huge and hand-built. Keep the Genesis 6:15 proportions (length 300, width 50, height 30 cubits) with 3 decks, the side door and a row of windows high up under the roof. Give the hull visible wooden planks with grain, plank edges and seams, dark shiny pitch (bitumen) on the lower hull, dirt streaks, and moss and water stains near the bottom. The roof needs real thickness and overhang. Add things for scale next to the ark in shot 1: wooden scaffolding along one side, a long ladder or ramp to the door, piles of cut logs, and a few small animals walking towards the ramp far away (simple shapes are fine, no people up close).
3. Light: add a rim light so the ark's outline separates from the sky, ambient occlusion, and a light ground mist in the distance for depth.
4. Shot 5 around 10.3 s: the dove flies so close to the camera that its belly and legs fill the frame for half a second. Move its path a little away from the camera so it never fills more than about half the frame.

Speed matters: the full render runs on a PC with a GTX 1660 SUPER, where it must stay under about 6 seconds per Full HD frame. Keep blade counts and volume settings reasonable, and print the seconds per frame.

Then render the same 18 test frames at RES_PCT=50, make the contact sheet, look at shots 1 and 2 closely yourself and fix anything that still looks fake before you show me. Tell me the seconds per frame.
```

## Prompt 8b: Finish after the quota ran out (Step 6b)

```text
The previous model ran out of quota after it changed noah.py (+417 lines) but before it finished or tested anything. I switched to you. Please finish my last message from where it stopped: read noah.py, check what of points 1 to 4 is already done, do the rest, make sure the script runs without errors, then render the same 18 test frames at RES_PCT=50, make the contact sheet, look closely at shots 1 and 2 and fix anything that still looks fake (flat grass, toy-like ark) before you show me. Keep the 16:9 and 9:16 cameras and timing the same. Tell me the seconds per frame.
```

## Prompt 9: Round 3b, light, finer grass, animals (Step 6b)

```text
Good progress: real blades, scaffolding, ramp and logs work. Round 3b, shots 1 and 2 only, keep everything else:
1. Shot 1 got too dark and muddy. Bring back the warm, low golden sunlight from the left that lights the ark's hull and the tips of the grass, like before, with long soft shadows. The ark should be the brightest, warmest thing in the frame.
2. The grass looks like one even carpet of wide leaves. Make blades thinner and finer, with clumps of different heights, some shorter patches, a worn dirt path leading to the ramp, and clearly visible wildflowers (white, yellow, a little purple) and a few low bushes and the trees from before on the sides. Fewer blades far away is fine.
3. I can't see any animals. Put two or three pairs walking up the dirt path near the bottom of the ramp, small but readable in the last 4 seconds of shot 1.
4. Shot 2: keep the storm, but let the lightning flashes briefly light the wet grass and the ark so we can see the new detail.
Render shots 1 and 2 test frames (1, 144, 288) at RES_PCT=50 plus frame 288 of shot 1 at RES_PCT=100, make a contact sheet, look at it and fix before showing me. Tell me the seconds per frame.
```

The recording also had one short line after prompt 3, because the recorder cancelled the first send by mistake:

```text
My last message was stopped by mistake. Please do everything in it now, from the start.
```
