# -*- coding: utf-8 -*-
"""2.5D parallax scene in Blender 5.x: flat picture layers placed at different depths, one camera that glides in 5 seconds.

First make the layers (outside Blender):   .blender-ai/venv/bin/python <this folder>/split_layers.py
Then render with blender_run.py (it adds -o / -s / -e / -a after the script), from the project folder:

  python .claude/skills/blender-1-prompt/tools/blender_run.py --still 1 --out ra/khung/draft_#### \\
      .claude/skills/blender-1-prompt/examples/parallax_from_painting/scene.py -- --aspect land --pct 50
  python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 1-60 --out ra/khung/land/canh_#### <same scene.py> -- --aspect land

Script options (after the "--"):
  --aspect land|port   1920x1080, or 1080x1920 with the same vertical field of view (a centre strip of the landscape picture)
  --pct N              resolution percentage (50 = draft)
  --layers DIR         where split_layers.py wrote the layer PNGs (default work/parallax_layers)
  --dolly 2.0 --dx 0.6 camera moves 2.0 units forward and 0.6 to the right over the 120 frames
  --samples N          EEVEE samples (default 32)
  --noeffect           skip Defocus + Glare
  --save FILE.blend    also save the scene so you can open it in the Blender window

How it works (Blender 5.x):
  * every layer is a mesh whose vertices sit on rays through the ORIGINAL camera, at the layer's depth; its UVs are the projection
    from that original camera, so at frame 1 the layers add up to exactly the painting (camera mapping);
  * Emission shader mixed with Transparent by the picture's alpha (no lighting needed), view transform Standard keeps the painting's colours;
  * the ground layer is a grid whose depth follows a flat sloping floor (nearer toward the bottom of the picture);
  * compositor: Defocus (blurs the nearest flowers) then Glare "Bloom". In Blender 5.x the compositor is a node GROUP assigned to
    scene.compositing_node_group, Glare settings are input sockets, and Defocus needs df.scene = scene - all done below.
"""
import bpy, sys, os, math, argparse
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ap = argparse.ArgumentParser()
ap.add_argument("--aspect", default="land", choices=["land", "port"])
ap.add_argument("--pct", type=int, default=100)
ap.add_argument("--layers", default="work/parallax_layers")
ap.add_argument("--dolly", type=float, default=2.0)
ap.add_argument("--dx", type=float, default=0.6)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--noeffect", action="store_true")
ap.add_argument("--save", default="")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

IMG = os.path.abspath(a.layers)
for need in ("layer-sky.png", "layer-far.png", "layer-mid.png", "layer-ground.png", "layer-right.png", "layer-flowers.png"):
    if not os.path.isfile(os.path.join(IMG, need)):
        raise SystemExit("Missing %s in %s - run split_layers.py first (or pass --layers DIR)." % (need, IMG))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_percentage = a.pct
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, 120
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "Standard"          # keeps the painting's colours (AgX would wash them out)
sc.eevee.taa_render_samples = a.samples

# ---- camera (looks along +Y, up is +Z). While building, the frame is the ORIGINAL 16:9 picture so the UV projection is exact.
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 30
cam_d.sensor_width = 36
cam_d.sensor_fit = "HORIZONTAL"
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam.rotation_euler = (math.pi / 2, 0, 0)
cam.location = (0, 0, 0)
sc.frame_set(1)
HF = 2 * math.atan(18 / 30)                 # horizontal field of view
TANH = math.tan(HF / 2)
ASP = 1920 / 1080


def unproject(u, v, d):
    """World point on the ray through picture position (u, v) of the original frame, at depth d."""
    return Vector(((u - 0.5) * 2 * TANH * d, d, (v - 0.5) * 2 * TANH / ASP * d))


def make_mat(name, path, alpha=True):
    m = bpy.data.materials.new(name)            # Blender 5.x: new materials already have a node tree (Material.use_nodes is deprecated)
    m.surface_render_method = "DITHERED"
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    tex.image.alpha_mode = "STRAIGHT"
    tex.extension = "EXTEND"                    # edge pixels stretch outward, so the camera never shows a hard edge
    tex.interpolation = "Linear"
    em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if alpha:
        nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    else:
        mix.inputs["Fac"].default_value = 1.0   # fully opaque (the sky)
    return m


def make_layer(name, png, depth_fn, dmean, u0=-0.15, u1=1.15, v0=-0.15, v1=1.15, nx=40, ny=40, alpha=True, dv=0.0):
    """A grid mesh whose vertices sit at depth_fn(u, v); UV = projection from the original camera at frame 1."""
    verts, faces, uvs = [], [], []
    origin = Vector((0, dmean, 0))
    for j in range(ny + 1):
        for i in range(nx + 1):
            u = u0 + (u1 - u0) * i / nx
            v = v0 + (v1 - v0) * j / ny
            p = unproject(u, v, depth_fn(u, v))
            co = world_to_camera_view(sc, cam, p)       # (x, y) = the UV this vertex has in the original picture
            if dv:
                p = unproject(u, v + dv, depth_fn(u, v))    # lower the whole layer (UV stays)
            verts.append(p - origin)
            uvs.append((co.x, co.y))
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i
            faces.append((k, k + 1, k + nx + 2, k + nx + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    uvl = me.uv_layers.new(name="UV")
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    ob = bpy.data.objects.new(name, me)
    ob.location = origin
    sc.collection.objects.link(ob)
    ob.data.materials.append(make_mat(name, os.path.join(IMG, png), alpha))
    return ob


V_H = 1 - 520 / 941            # horizon line (v) of the ground in THIS painting; change it for another picture


def ground_depth(u, v):
    D0 = 8.0
    return min(120.0, D0 * V_H / max(V_H - v, 1e-3))      # a flat floor seen in perspective


# depths in Blender units: sky 250, far 110, mid 45, ground 8..120, right-hand tree 14, flowers 5
layers = []
layers.append(make_layer("sky", "layer-sky.png", lambda u, v: 250.0, 250.0, -0.2, 1.2, -0.2, 1.2, 2, 2, alpha=False))
layers.append(make_layer("far", "layer-far.png", lambda u, v: 110.0, 110.0, nx=2, ny=2))
layers.append(make_layer("mid", "layer-mid.png", lambda u, v: 45.0, 45.0, nx=2, ny=2))
layers.append(make_layer("ground", "layer-ground.png", ground_depth, 25.0, v0=-0.5, v1=1 - 540 / 941, nx=48, ny=64))
layers.append(make_layer("right", "layer-right.png", lambda u, v: 14.0, 14.0, nx=2, ny=2))
layers.append(make_layer("flowers", "layer-flowers.png", lambda u, v: 5.0, 5.0, nx=2, ny=2, dv=-0.12))

# ---- camera move: dolly in + slide right + a little turn, 5 s (120 frames)
cam.location = (0, 0, 0)
cam.rotation_euler = (math.pi / 2, 0, 0)
cam.keyframe_insert("location", frame=1)
cam.keyframe_insert("rotation_euler", frame=1)
cam.location = (a.dx, a.dolly, 0.0)
cam.rotation_euler = (math.pi / 2, 0, math.radians(-1.6))
cam.keyframe_insert("location", frame=120)
cam.keyframe_insert("rotation_euler", frame=120)
# clouds drift: the sky layer slides sideways
sk = layers[0]
sk.location = (0, 250, 0)
sk.keyframe_insert("location", frame=1)
sk.location = (8, 250, 0)
sk.keyframe_insert("location", frame=120)

# ---- post: Defocus (nearest flowers) + Glare Bloom. Blender 5.x API: a node GROUP assigned to scene.compositing_node_group.
if not a.noeffect:
    sc.view_layers[0].use_pass_z = True
    try:
        ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
        sc.compositing_node_group = ng
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        gl.inputs["Type"].default_value = "Bloom"        # settings are input sockets now, not node attributes
        gl.inputs["Threshold"].default_value = 0.85
        gl.inputs["Strength"].default_value = 0.35
        gl.inputs["Size"].default_value = 0.6
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        go = ng.nodes.new("NodeGroupOutput")
        df = ng.nodes.new("CompositorNodeDefocus")
        df.use_zbuffer = True
        df.scene = sc                                    # without this Defocus silently does nothing
        df.f_stop = 1.2                                  # low f-stop = visible blur (6 looked sharp)
        df.blur_max = 16
        ng.links.new(rl.outputs["Image"], df.inputs["Image"])
        ng.links.new(rl.outputs["Depth"], df.inputs["Z"])
        ng.links.new(df.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], go.inputs[0])
    except Exception as e:
        print("COMPOSITOR-ERROR", repr(e))

if a.aspect == "port":          # keep the landscape's vertical field of view, cut a 9:16 strip from the middle
    cam_d.sensor_fit = "VERTICAL"
    cam_d.sensor_height = 20.25
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
else:
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
print("scene built: %d layers, aspect %s, %d%%" % (len(layers), a.aspect, a.pct))
