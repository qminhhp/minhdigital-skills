# Examples

Run every command from the PROJECT folder (the one that contains `.blender-ai`). The commands are written for Mac; on Windows use `.blender-ai\venv\Scripts\python.exe` instead of `.blender-ai/venv/bin/python` and backslashes in paths.
For Antigravity / Codex the skill copy is `.agents/skills/blender-1-prompt` (identical). Landscape frames go to `ra/khung/land/`, vertical frames to `ra/khung/port/`. Each command is one line.

## 1. `gp_bird_meadow.py`: 2D Grease Pencil (a round bird on a log in a flower meadow, 5 seconds)

```
# a quick look at frames 1, 60 and 120 at half size, then a grid picture to open
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --still 1,60,120 --out ra/khung/draft/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect land --pct 50
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/contact_sheet.py ra/khung/draft --every 1 -o ra/draft.png

# the real render, two pieces of 60 frames (1920x1080)
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 1-60   --out ra/khung/land/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect land --pct 100
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 61-120 --out ra/khung/land/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect land --pct 100

# the vertical version with its own camera (1080x1920), then both MP4 files
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 1-60   --out ra/khung/port/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect port --pct 100
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 61-120 --out ra/khung/port/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect port --pct 100
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/encode.py --land ra/khung/land --port ra/khung/port --fps 24 --out ra/bird.mp4
```
Script options after `--`: `--aspect land|port`, `--pct N`, `--samples N` (16 default), `--nofx` (no shader effects), `--nomod` (no modifiers), `--n N` (number of frames).
Measured on an Apple M1 Max, at 1920x1080, EEVEE, 16 samples: about 0.45 s per frame (plus about 11 s to build the scene) when the computer is idle; 1.1 s per frame (plus 46 s to build) while the computer was very busy with other work (load average 55 to 78). 120 frames = two commands of 60 frames.

## 2. `parallax_from_painting/`: 2.5D camera move out of one painting (5 seconds)

```
# 1) cut the sample painting into layers (plain Python, no Blender): writes work/parallax_layers/layer-*.png and mask_sky.png
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/examples/parallax_from_painting/split_layers.py

# 2) quick look, then the real render in two pieces
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --still 1,60,120 --out ra/khung/draft/canh_#### .claude/skills/blender-1-prompt/examples/parallax_from_painting/scene.py -- --aspect land --pct 50
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/contact_sheet.py ra/khung/draft --every 1 -o ra/draft.png
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 1-60   --out ra/khung/land/canh_#### .claude/skills/blender-1-prompt/examples/parallax_from_painting/scene.py -- --aspect land
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 61-120 --out ra/khung/land/canh_#### .claude/skills/blender-1-prompt/examples/parallax_from_painting/scene.py -- --aspect land

# 3) MP4: landscape plus a vertical strip cropped from the middle
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/encode.py --land ra/khung/land --crop-port --fps 24 --out ra/parallax.mp4
```
Scene options after `--`: `--aspect land|port`, `--pct N`, `--layers DIR`, `--dolly 2.0`, `--dx 0.6`, `--samples 32`, `--noeffect`, `--save FILE.blend`.
Measured on an Apple M1 Max, at 1920x1080, EEVEE, 32 samples, Defocus + Glare: about 0.8 s per frame when the computer is idle; 3.1 s per frame while the computer was very busy (load average 55 to 78). Building the scene takes about 2 seconds; splitting the layers takes a few seconds.

**Note on the layer polygons.** The polygons in `split_layers.py` (mountain ridge, hills, road, right-hand wall and tree) and the horizon line `V_H` in `scene.py` were made for the sample painting `assets/painting.jpg`.
For a different painting, the AI must LOOK at the picture (and at `mask_sky.png`) and rewrite those polygons and the sky rule. The edges of the layers are the part that needs eyes.
The sample pictures are small demo images for trying the example only.
