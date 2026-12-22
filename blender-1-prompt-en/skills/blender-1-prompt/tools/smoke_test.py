# -*- coding: utf-8 -*-
"""Smoke test: build a tiny scene (a few coloured shapes, one light, EEVEE, 1920x1080, Standard view transform),
render ONE frame through blender_run.py, save ra/smoke_test.png and report seconds per frame.

    python smoke_test.py

Exit code 0 when the picture exists and is not blank. Uses only the standard library + Pillow.
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _env  # noqa: E402

SCENE = r'''
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
sc.eevee.taa_render_samples = 16

def srgb2lin(c):
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(f(v) for v in c)

def mat(name, rgb):
    m = bpy.data.materials.new(name)          # new materials already have a node tree in Blender 5.x
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb2lin(rgb) + (1.0,)
    return m

def add(kind, loc, scale, rgb, **kw):
    getattr(bpy.ops.mesh, kind)(location=loc, **kw)
    ob = bpy.context.active_object
    ob.scale = scale
    ob.data.materials.append(mat(kind, rgb))
    return ob

add("primitive_plane_add", (0, 0, 0), (8, 8, 1), (0.45, 0.78, 0.38), size=2)
add("primitive_uv_sphere_add", (-1.6, 0, 1), (1, 1, 1), (0.95, 0.35, 0.30))
add("primitive_cube_add", (0.2, 0.3, 0.8), (0.8, 0.8, 0.8), (0.30, 0.55, 0.95), size=2)
add("primitive_cone_add", (1.9, -0.2, 0.9), (0.9, 0.9, 0.9), (0.98, 0.82, 0.25))

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4.0
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.location = (0, -11.5, 3.6)
cam.rotation_euler = (math.radians(76), 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam
w = bpy.data.worlds.new("w")                  # Blender 5.x: a new world already has nodes, so world.color is NOT used
w.node_tree.nodes["Background"].inputs["Color"].default_value = srgb2lin((0.55, 0.78, 0.98)) + (1.0,)
sc.world = w
sc.render.filepath = "SMOKE_OUT"
'''


def main():
    env, home = _env.find_env()
    proj = _env.project_dir(env, home)
    tmp = home / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    out_pat = tmp / "smoke" / "s_####"
    script = tmp / "smoke_scene.py"
    script.write_text(SCENE.replace("SMOKE_OUT", str(out_pat).replace("\\", "/")), encoding="utf-8")
    try:
        t0 = time.time()
        cmd = [sys.executable, str(Path(__file__).resolve().parent / "blender_run.py"), "--timeout", "300", "--still", "1", "--out", str(out_pat), str(script)]
        r = subprocess.run(cmd, cwd=str(proj))
        dt = time.time() - t0
        if r.returncode != 0:
            print("SMOKE TEST FAILED: Blender returned %s" % r.returncode)
            sys.exit(1)
        frame = tmp / "smoke" / "s_0001.png"
        if not frame.is_file():
            print("SMOKE TEST FAILED: no picture was written")
            sys.exit(1)
        dest = proj / "ra" / "smoke_test.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(frame, dest)
        try:
            from PIL import Image, ImageStat
            im = Image.open(dest).convert("RGB")
            sd = max(ImageStat.Stat(im).stddev)
            ok = sd > 8
            size = im.size
        except ImportError:
            ok = dest.stat().st_size > 20000
            size = ("?", "?")
            sd = -1
        if not ok:
            print("SMOKE TEST FAILED: the picture looks blank (stddev %.1f)" % sd)
            sys.exit(1)
        print("SMOKE TEST OK: %sx%s picture saved to %s" % (size[0], size[1], dest))
        print("s/frame: %.1f s for one frame including Blender start-up" % dt)
        print("Now open that picture and check that you see a green floor with a red ball, a blue cube and a yellow cone.")
    finally:
        shutil.rmtree(tmp / "smoke", ignore_errors=True)
        try:
            script.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    main()
