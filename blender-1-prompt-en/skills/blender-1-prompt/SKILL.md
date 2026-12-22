---
name: blender-1-prompt
description: Make 2D Grease Pencil animation, 2.5D parallax scenes from a painting, or any other Blender 5.3 job by script, in a project folder where the blender-1-prompt pack is installed (private Blender 5.3.1, Python and ffmpeg in .blender-ai). Use it whenever the user asks for an animation or video made with Blender, or for a Blender scene, render or MP4 from a short description.
---

# blender-1-prompt: Blender 5.3.1 driven by scripts, safely

You make animations by writing Python for Blender, rendering in the background, LOOKING at the pictures, fixing, and encoding an MP4.
Everything lives in this project folder. The user is probably a beginner: tell them in plain words what you are doing and why.

## A. Paths (read them, do not guess)

- `.blender-ai/env.json` holds the absolute paths: `blender`, `python`, `ffmpeg`, `ffprobe`. The tools read it for you.
- Run every command from the PROJECT folder (the one that contains `.blender-ai`).
- Python for every tool of this skill: `.blender-ai/venv/bin/python` (Windows: `.blender-ai\venv\Scripts\python.exe`). Below it is written `PY`.
- Tools: `T=.claude/skills/blender-1-prompt/tools` (Antigravity / Codex copy: `.agents/skills/blender-1-prompt/tools`).
  - `PY $T/blender_run.py` runs Blender in the background (the only way you start Blender).
  - `PY $T/contact_sheet.py` makes a grid picture of frames so you can look at them.
  - `PY $T/encode.py` turns frames into MP4 (landscape and vertical) with one ffmpeg.
  - `PY $T/probe_api.py` asks the real Blender what an enum, a node or a property is called.
  - `PY $T/smoke_test.py` renders one test picture to `ra/smoke_test.png`.
- Your scene scripts go in `work/` (make it), frames in `ra/khung/...`, videos in `ra/`.

## B. The seven rules for Blender 5.x (every one of them cost real time when it was broken)

1. **Background, one Blender at a time, through blender_run.py.** Never start `blender` yourself. `blender_run.py` takes a computer-wide lock (a second call waits),
   sets a hard time limit (`--timeout`, default 900 s, then it kills Blender), lowers the priority, runs from the project folder, and refuses more than 60 frames per command.
   `PY $T/blender_run.py --frames 1-60 --out ra/khung/land/canh_#### work/scene.py -- --aspect land` (everything after `--` goes to your script).
   Never open the Blender window, never run two renders in parallel.
2. **Probe the API before you write code that depends on a name.** Enum values, node socket names and properties changed between versions, and old tutorials are wrong.
   `PY $T/probe_api.py enum bpy.types.ShaderFxGlow.blend_mode` / `node CompositorNodeGlare` / `modifier GREASE_PENCIL_TINT` / `fx FX_RIM` / `engines` (a few seconds, no render).
   The render engine id in 5.3 is `'BLENDER_EEVEE'` (the old `BLENDER_EEVEE_NEXT` does not exist any more). Use EEVEE for 2D and 2.5D: about 0.5 to 1 s per frame; Cycles was 3 s per frame.
3. **A Grease Pencil stroke is only FILLED when `stroke.fill_id > 0`.** Strokes made with `add_strokes` have `fill_id = 0`: the fill colour silently disappears (no error; it cost 9 minutes to find).
   `material.grease_pencil.show_fill` and `show_stroke` do nothing useful any more (and print a deprecation warning): do not rely on them. For a fill WITHOUT an outline give the points `radius = 0.0`.
4. **`layer.use_lights = False` on every Grease Pencil layer.** The default is True: with no lights in the scene the picture is dark grey.
5. **Colours: convert sRGB to linear yourself, and use the `Standard` view transform.** Material colours are linear numbers; a colour you picked in sRGB (a hex code, a painting) looks too dark and saturated if you forget.
   `scene.view_settings.view_transform = 'Standard'` keeps painted colours as they are (the default AgX washes them out).
6. **After every change render a few frames, make a contact sheet and LOOK at it before you say anything works.** Defocus, glow, rim light, fills and masks can be wrong without any error.
   Defocus that does nothing, a fill that vanished, a mask with holes: you only see them in the picture. Read the grid image (open it) and describe what you see: what is good, what is wrong.
7. **At most 60 frames per render command, then ONE ffmpeg.** Render in pieces (`--frames 1-60`, then `--frames 61-120`), then `encode.py` (one ffmpeg process; never pipe two ffmpegs together).

### Code that works in Blender 5.3.1 (copy these patterns)

```python
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)        # empty file: no default cube / camera / light
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'Standard'              # rule 5
sc.render.fps = 24

def srgb2lin(c):                                          # rule 5: (r, g, b) in 0..1 as you see them -> linear numbers
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]))

# --- Grease Pencil object, material, layer, drawing, strokes
gp = bpy.data.grease_pencils.new("bird")
ob = bpy.data.objects.new("bird", gp); sc.collection.objects.link(ob)
m = bpy.data.materials.new("orange")
bpy.data.materials.create_gpencil_data(m)
m.grease_pencil.fill_color = srgb2lin((1.0, 0.6, 0.22)) + (1.0,)    # RGBA = 4 numbers
m.grease_pencil.color = srgb2lin((0.27, 0.13, 0.10)) + (1.0,)       # outline colour
gp.materials.append(m)
layer = gp.layers.new("body")
layer.use_lights = False                                  # rule 4
drawing = layer.frames.new(1).drawing                     # a new drawing at frame 1 (animate by making more frames)
pts = [(1.0 * math.cos(a), 1.0 * math.sin(a)) for a in [i * math.tau / 40 for i in range(40)]]   # (x, z) in the picture plane
drawing.add_strokes([len(pts)])
st = drawing.strokes[-1]
st.material_index = 0; st.cyclic = True; st.fill_opacity = 1.0
st.fill_id = 1                                            # rule 3: > 0, use a new number per filled stroke
for p, (x, z) in zip(st.points, pts):
    p.position = (x, 0.0, z)                              # the Grease Pencil object is drawn in the X-Z plane, Y is depth
    p.radius = 0.012                                      # outline width; write it per point (drawing.attributes['radius'] does not exist yet)
    p.opacity = 1.0
drawing.tag_positions_changed()
```

Hand-drawn look and light effects (all four ran in background EEVEE):

```python
n = ob.modifiers.new("Wobble", 'GREASE_PENCIL_NOISE')   # lines jitter every `step` frames
n.factor = 0.02; n.factor_strength = 0.0; n.factor_thickness = 0.0; n.noise_scale = 2.5; n.step = 2; n.seed = 2
t = ob.modifiers.new("Warm", 'GREASE_PENCIL_TINT')
t.color = (1.0, 0.92, 0.7)          # the modifier colour is 3 numbers (RGB), the material fill_color is 4 (RGBA)
t.factor = 0.04
fx = ob.shader_effects.new("Glow", 'FX_GLOW')
fx.mode = 'LUMINANCE'; fx.threshold = 0.9; fx.glow_color = (1.0, 0.9, 0.6); fx.size = (14, 14); fx.opacity = 0.3
fx.blend_mode = 'ADD'               # allowed: REGULAR, ADD, SUBTRACT, MULTIPLY, DIVIDE ('SCREEN' raises TypeError)
rim = ob.shader_effects.new("Rim", 'FX_RIM'); rim.rim_color = (1.0, 0.85, 0.4); rim.mask_color = (0, 0, 0); rim.mode = 'ADD'; rim.offset = (-14, 14)
```

In-between frames from two key drawings (works in `-b`, but only with this exact order): the object must be active, `mode_set('EDIT')`, the layer active, `scene.frame_set(first_key_frame)`, then call it once per segment.

```python
bpy.context.view_layer.objects.active = ob; ob.select_set(True); gp.layers.active = layer
bpy.ops.object.mode_set(mode='EDIT')
for k in key_frames[:-1]:
    bpy.context.scene.frame_set(k)
    bpy.ops.grease_pencil.interpolate_sequence(step=1)
bpy.ops.object.mode_set(mode='OBJECT')
```

Compositor in 5.x (the old `scene.node_tree` and the Composite node are gone):

```python
sc.view_layers[0].use_pass_z = True
ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree"); sc.compositing_node_group = ng
rl = ng.nodes.new("CompositorNodeRLayers")
df = ng.nodes.new("CompositorNodeDefocus"); df.use_zbuffer = True
df.scene = sc                       # without this Defocus renders without any blur and without an error
df.f_stop = 1.2                     # a low f-stop = visible blur (f 6 looked sharp)
gl = ng.nodes.new("CompositorNodeGlare")
gl.inputs["Type"].default_value = "Bloom"; gl.inputs["Threshold"].default_value = 0.85; gl.inputs["Strength"].default_value = 0.35
ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
go = ng.nodes.new("NodeGroupOutput")
ng.links.new(rl.outputs["Image"], df.inputs["Image"]); ng.links.new(rl.outputs["Depth"], df.inputs["Z"])
ng.links.new(df.outputs["Image"], gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], go.inputs[0])
```

### Table of traps (all measured in Blender 5.3.1)

| You would write | What happens | Do this |
|---|---|---|
| `FX_GLOW.blend_mode = 'SCREEN'` | `TypeError: enum "SCREEN" not found in ('REGULAR','ADD','SUBTRACT','MULTIPLY','DIVIDE')` | `'ADD'`; probe enums first (rule 2) |
| Tint modifier `color = (r,g,b,a)` | `ValueError ... should contain 3 items, not 4` | modifier colours are RGB (3), material `fill_color` / `color` are RGBA (4) |
| `drawing.attributes['radius']` on a new stroke | `KeyError` (the attribute does not exist until written) | write `points[i].radius` |
| Stroke without `fill_id` | fill colour disappears, no error | `st.fill_id = n` with n > 0 (rule 3) |
| `material.use_nodes = True` / `World.use_nodes` | works, prints "expected to be removed in Blender 6.0" | new materials already have nodes; for the world just set `world.color` |
| `scene.node_tree`, Composite node | gone | node group + `compositing_node_group` (above); it also warns about Blender 6.0 |
| `glare.glare_type = 'BLOOM'` | `AttributeError` | `gl.inputs["Type"].default_value = "Bloom"`, `Threshold`, `Strength`, `Size` |
| Defocus node without `df.scene = sc` | no blur, no error | assign the scene, low f-stop (rule 6: compare before / after) |
| `interpolate_sequence` | `RuntimeError` or nothing | active object, EDIT mode, active layer, `frame_set` (above) |
| `layer.use_lights` left True | grey dark picture | set False on every layer (rule 4) |
| `show_fill`, `show_stroke` | no effect | rely on `fill_id`, radius 0.0, colours |
| `world.color = (...)` | ignored: a new world already has nodes, so the background stays dark grey | `world.node_tree.nodes["Background"].inputs["Color"].default_value = (r, g, b, 1)` (linear numbers) |
| `BLENDER_EEVEE_NEXT` | not an engine id here | `BLENDER_EEVEE` (probe `engines` to be sure) |

## C. Standard way of working (follow it, tell the user which step you are on)

1. **Understand the request.** Bright, friendly daytime content. Ask only if something blocks you; otherwise choose and say what you chose (size 1920x1080, 24 fps, 5 seconds = 120 frames unless asked).
2. **Choose the technique.** A drawn character or cartoon scene: 2D Grease Pencil (example `gp_bird_meadow.py`). A still painting that should become a camera move: 2.5D parallax (example `parallax_from_painting/`). 3D objects: ordinary meshes + EEVEE (see `smoke_test.py` for a minimal scene).
3. **Write the scene script** in `work/` by copying and editing the closest example. It must accept `--aspect land|port` (1920x1080 or 1080x1920 with its own camera framing) and `--pct N` (resolution percentage), set `scene.render.engine = 'BLENDER_EEVEE'`, the `Standard` view transform and the frame range 1..120.
   Do not write output paths in the script; `blender_run.py --out` sets them.
4. **Probe** anything you are not sure about (rule 2).
5. **Draft look:** `PY $T/blender_run.py --still 1,60,120 --out ra/khung/draft/canh_#### work/scene.py -- --aspect land --pct 50`
   then `PY $T/contact_sheet.py ra/khung/draft --every 1 -o ra/draft.png`, and OPEN `ra/draft.png`. Say what is wrong, fix, repeat until the picture is good. If the user asked to see frames first, show them these and wait for their answer.
6. **Real render in pieces of at most 60 frames:** `--frames 1-60 --out ra/khung/land/canh_####`, then `--frames 61-120` with the same `--out`. Use `--pct 100`.
7. **Vertical version** (for phone video): render again with the vertical camera (`--aspect port --out ra/khung/port/canh_####`; the framing is composed again, so it looks better) or crop afterwards with `encode.py --crop-port`.
8. **Encode:** `PY $T/encode.py --land ra/khung/land --port ra/khung/port --fps 24 --out ra/my-scene.mp4` (or `--crop-port`) gives `ra/my-scene.mp4` and `ra/my-scene-vertical.mp4`. Check them with the `ffprobe` printout, and look at a contact sheet of the finished frames.
9. **Report:** where the files are, how long it took, what you would still improve. Do not publish or upload anything.

## D. Examples (copy, then edit; they were run on Blender 5.3.1)

- `examples/gp_bird_meadow.py`: 2D Grease Pencil, a round bird on a log in a flower meadow (blinking, breathing, one hop, swaying grass, falling petals, drifting camera).
  Measured on an Apple M1 Max at 1920x1080, EEVEE, 16 samples: about 0.45 s per frame (plus about 11 s to build the scene) when the computer is idle; 1.1 s per frame (plus 46 s to build) while the computer was very busy with other work (load average 55 to 78). 120 frames = two commands of 60 frames.
- `examples/parallax_from_painting/`: 2.5D from one painting (`split_layers.py` then `scene.py`; sample images are in `assets/`). Measured on an Apple M1 Max at 1920x1080, EEVEE, 32 samples, Defocus + Glare: about 0.8 s per frame when the computer is idle; 3.1 s per frame while the computer was very busy (load average 55 to 78). Building the scene takes about 2 seconds; splitting the layers takes a few seconds.
  The layer polygons in `split_layers.py` are drawn for the sample painting only. For another painting: look at the picture and at `mask_sky.png`, and rewrite the polygons and the sky rule. The camera may move only a little (about 2 units forward, 0.6 sideways, 5 seconds), or layers show their edges.
- `examples/README.md` lists the exact commands.

## E. Safety (always)

- Read and write only inside this project folder. Never write to `~/.claude`, `~/.gemini`, `~/.codex`.
- No `sudo`, no `brew`, no `winget`, no `pip install` into the system Python, no global installs. If a Python library is missing use the project's venv: `PY -m pip install NAME`.
- One Blender at a time; always through `blender_run.py`. Never leave a Blender running.
- Do not publish, upload or send anything. Keep the content bright, friendly and daytime.
- If a render is much slower than the numbers above, stop and tell the user (another program may be using the graphics card) instead of waiting for the time limit.
