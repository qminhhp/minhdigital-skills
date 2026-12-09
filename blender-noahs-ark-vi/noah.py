"""
noah.py - "Noah's Ark" (Genesis 6-9), a six-shot animated storybook film.

Everything is built from an empty scene with code only (procedural geometry and
procedural materials, no external files, no add-ons) and rendered with EEVEE.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P noah.py

Environment variables
    SHOT     1..6                      (default 1)
    FRAMES   "1,144,288", "1-48", "all" (default all)
    RES_PCT  resolution percentage     (default 100)
    ASPECT   "16:9" (1920x1080, default) or "9:16" (1080x1920)
    OUT      output folder for PNG frames (default ./renders/shot<N>)

Shots (24 fps)
    1 (12 s) ark on a grassy hill at dusk, storm gathering, slow dolly-in
    2 (12 s) storm begins: rain, lightning in the clouds, water rising
    3 (13 s) the ark alone on a huge stormy ocean, low tracking camera
    4 (11 s) calm after the flood: mist, peaks, the ark resting on Ararat
    5 (12 s) the dove leaves a window, returns with an olive leaf
    6 (15 s) rainbow above the ark, golden light, camera rising
"""

import bpy
import bmesh
import math
import os
import time

import numpy as np
from mathutils import Vector, Quaternion, Matrix, noise as mnoise
from mathutils.bvhtree import BVHTree

T_START = time.time()


# =============================================================================
# Settings from the environment
# =============================================================================
def env(name, default):
    v = os.environ.get(name)
    return default if v is None or v.strip() == "" else v.strip()


SHOT = int(env("SHOT", "1"))
if SHOT < 1 or SHOT > 6:
    raise SystemExit("SHOT must be 1..6")
RES_PCT = max(1, int(float(env("RES_PCT", "100"))))
ASPECT = env("ASPECT", "16:9").replace(" ", "")
VERTICAL = ASPECT == "9:16"
OUT = os.path.abspath(env("OUT", os.path.join(os.getcwd(), "renders", "shot%d" % SHOT)))
FPS = 24
DURATION = {1: 12, 2: 12, 3: 13, 4: 11, 5: 12, 6: 15}[SHOT]
NF = DURATION * FPS


def parse_frames(s):
    if s.lower() == "all":
        return list(range(1, NF + 1))
    out = []
    for tok in s.replace(" ", "").split(","):
        if not tok:
            continue
        if "-" in tok[1:]:
            a, b = tok.split("-", 1)
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(tok))
    bad = [f for f in out if f < 1 or f > NF]
    if bad:
        print("WARNING: frames outside 1..%d ignored: %s" % (NF, bad))
    return [f for f in out if 1 <= f <= NF]


FRAMES = parse_frames(env("FRAMES", "all"))

# =============================================================================
# Fresh, empty scene
# =============================================================================
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COLL = scene.collection


# =============================================================================
# Small math helpers
# =============================================================================
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def ease(t):
    t = clamp(t)
    return t * t * t * (t * (6.0 * t - 15.0) + 10.0)


def nrm(*v):
    return Vector(v).normalized()


def sset(obj, attr, val):
    try:
        setattr(obj, attr, val)
        return True
    except Exception as e:
        print("  (skipped %s.%s: %s)" % (type(obj).__name__, attr, str(e)[:80]))
        return False


class Keys:
    """Hermite spline through (frame, value) keys.

    Zero velocity at the first and last key, so every move eases in and out;
    interior keys are passed smoothly (Catmull-Rom tangents)."""

    def __init__(self, keys):
        self.k = sorted([(float(f), Vector(v) if hasattr(v, "__len__") else float(v)) for f, v in keys],
                        key=lambda k: k[0])

    def _tan(self, j):
        k = self.k
        if j == 0 or j == len(k) - 1:
            return k[j][1] * 0.0
        return (k[j + 1][1] - k[j - 1][1]) / (k[j + 1][0] - k[j - 1][0])

    def __call__(self, f):
        k = self.k
        if f <= k[0][0]:
            return k[0][1] * 1.0
        if f >= k[-1][0]:
            return k[-1][1] * 1.0
        i = 0
        while k[i + 1][0] < f:
            i += 1
        t0, p0 = k[i]
        t1, p1 = k[i + 1]
        h = t1 - t0
        s = (f - t0) / h
        m0, m1 = self._tan(i), self._tan(i + 1)
        h00 = 2 * s ** 3 - 3 * s ** 2 + 1
        h10 = s ** 3 - 2 * s ** 2 + s
        h01 = -2 * s ** 3 + 3 * s ** 2
        h11 = s ** 3 - s ** 2
        return p0 * h00 + m0 * (h10 * h) + p1 * h01 + m1 * (h11 * h)


def fbm(x, y, z=0.0, octaves=5):
    return mnoise.fractal(Vector((x, y, z)), 0.5, 2.0, octaves, noise_basis='PERLIN_ORIGINAL')


def ridged(x, y, octaves=6):
    return mnoise.ridged_multi_fractal(Vector((x, y, 0.0)), 0.9, 2.1, octaves, 1.0, 2.0,
                                       noise_basis='PERLIN_ORIGINAL')


# =============================================================================
# Node-building helper
# =============================================================================
def _sock(coll, key):
    if isinstance(key, int):
        return coll[key]
    for s in coll:
        if s.identifier == key:
            return s
    for s in coll:
        if s.name == key:
            return s
    raise KeyError(key)


class NT:
    def __init__(self, tree):
        self.tree = tree
        self.nodes = tree.nodes
        self.links = tree.links
        self._tc = self._geo = self._cam = None

    def new(self, typ, **kw):
        n = self.nodes.new(typ)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.links.new(v, sock)
            return
        if isinstance(v, bpy.types.Node):
            self.links.new(v.outputs[0], sock)
            return
        if sock.type == 'RGBA':
            v = tuple(v) if hasattr(v, "__len__") else (v, v, v)
            if len(v) == 3:
                v = v + (1.0,)
        elif sock.type == 'VECTOR':
            v = tuple(v) if hasattr(v, "__len__") else (v, v, v)
        sock.default_value = v

    def node(self, typ, inputs=None, **kw):
        n = self.new(typ, **kw)
        for k, v in (inputs or {}).items():
            self.put(_sock(n.inputs, k), v)
        return n

    # --- math --------------------------------------------------------------
    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if c is not None:
            self.put(n.inputs[2], c)
        return n.outputs[0]

    def add(self, a, b): return self.math('ADD', a, b)
    def sub(self, a, b): return self.math('SUBTRACT', a, b)
    def mul(self, a, b): return self.math('MULTIPLY', a, b)
    def div(self, a, b): return self.math('DIVIDE', a, b)
    def pow(self, a, b): return self.math('POWER', a, b)
    def mx(self, a, b): return self.math('MAXIMUM', a, b)
    def mn(self, a, b): return self.math('MINIMUM', a, b)

    def vmath(self, op, a, b=None, scale=None):
        n = self.new('ShaderNodeVectorMath', operation=op)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(_sock(n.inputs, 'Scale'), scale)
        return n

    def vec(self, op, a, b=None, scale=None):
        return self.vmath(op, a, b, scale).outputs['Vector']

    def dot(self, a, b):
        return self.vmath('DOT_PRODUCT', a, b).outputs['Value']

    def sep(self, v):
        n = self.new('ShaderNodeSeparateXYZ')
        self.put(n.inputs[0], v)
        return n.outputs['X'], n.outputs['Y'], n.outputs['Z']

    def comb(self, x, y, z, name=None):
        n = self.new('ShaderNodeCombineXYZ')
        if name:
            n.name = name
        self.put(n.inputs[0], x)
        self.put(n.inputs[1], y)
        self.put(n.inputs[2], z)
        return n.outputs[0]

    def mrange(self, v, a, b, c=0.0, d=1.0, interp='LINEAR', clamp=True):
        n = self.new('ShaderNodeMapRange', interpolation_type=interp, clamp=clamp)
        self.put(_sock(n.inputs, 'Value'), v)
        self.put(_sock(n.inputs, 'From Min'), a)
        self.put(_sock(n.inputs, 'From Max'), b)
        self.put(_sock(n.inputs, 'To Min'), c)
        self.put(_sock(n.inputs, 'To Max'), d)
        return n.outputs[0]

    def sstep(self, v, a, b):
        return self.mrange(v, a, b, interp='SMOOTHSTEP')

    # --- textures -----------------------------------------------------------
    def noise(self, vec, scale=1.0, detail=2.0, rough=0.5, dist=0.0, dims='3D', w=None, lac=2.0):
        n = self.new('ShaderNodeTexNoise', noise_dimensions=dims)
        self.put(n.inputs['Vector'], vec)
        self.put(n.inputs['Scale'], scale)
        self.put(n.inputs['Detail'], detail)
        self.put(n.inputs['Roughness'], rough)
        self.put(n.inputs['Lacunarity'], lac)
        self.put(n.inputs['Distortion'], dist)
        if w is not None:
            self.put(n.inputs['W'], w)
        return n

    def wave(self, vec, scale=1.0, dist=0.0, detail=2.0, dscale=1.0, drough=0.5, wtype='BANDS',
             direction='X', profile='SIN'):
        n = self.new('ShaderNodeTexWave', wave_type=wtype, wave_profile=profile)
        if wtype == 'BANDS':
            n.bands_direction = direction
        else:
            n.rings_direction = 'SPHERICAL'
        self.put(n.inputs['Vector'], vec)
        self.put(n.inputs['Scale'], scale)
        self.put(n.inputs['Distortion'], dist)
        self.put(n.inputs['Detail'], detail)
        self.put(n.inputs['Detail Scale'], dscale)
        self.put(n.inputs['Detail Roughness'], drough)
        return n

    def white(self, vec):
        n = self.new('ShaderNodeTexWhiteNoise', noise_dimensions='3D')
        self.put(n.inputs['Vector'], vec)
        return n

    def voronoi(self, vec, scale=1.0, feature='F1', rand=1.0):
        n = self.new('ShaderNodeTexVoronoi', feature=feature)
        self.put(n.inputs['Vector'], vec)
        self.put(n.inputs['Scale'], scale)
        self.put(n.inputs['Randomness'], rand)
        return n

    def ramp(self, fac, stops, interp='LINEAR'):
        n = self.new('ShaderNodeValToRGB')
        self.put(n.inputs[0], fac)
        cr = n.color_ramp
        cr.interpolation = interp
        for i, (pos, col) in enumerate(stops):
            col = tuple(col) + ((1.0,) if len(col) == 3 else ())
            if i < 2:
                e = cr.elements[i]
                e.position = pos
            else:
                e = cr.elements.new(pos)
            e.color = col
        return n.outputs['Color']

    def mix(self, fac, a, b, blend='MIX'):
        n = self.new('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        self.put(_sock(n.inputs, 'Factor_Float'), fac)
        self.put(_sock(n.inputs, 'A_Color'), a)
        self.put(_sock(n.inputs, 'B_Color'), b)
        return _sock(n.outputs, 'Result_Color')

    def cmul(self, a, b):
        return self.mix(1.0, a, b, 'MULTIPLY')

    def cadd(self, a, b):
        return self.mix(1.0, a, b, 'ADD')

    def mixf(self, fac, a, b):
        n = self.new('ShaderNodeMix', data_type='FLOAT')
        self.put(_sock(n.inputs, 'Factor_Float'), fac)
        self.put(_sock(n.inputs, 'A_Float'), a)
        self.put(_sock(n.inputs, 'B_Float'), b)
        return _sock(n.outputs, 'Result_Float')

    def rgb(self, col, name=None):
        n = self.new('ShaderNodeRGB')
        if name:
            n.name = name
        n.outputs[0].default_value = tuple(col) + ((1.0,) if len(col) == 3 else ())
        return n.outputs[0]

    def value(self, v, name=None):
        n = self.new('ShaderNodeValue')
        if name:
            n.name = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def tc(self):
        if self._tc is None:
            self._tc = self.new('ShaderNodeTexCoord')
        return self._tc

    def geo(self):
        if self._geo is None:
            self._geo = self.new('ShaderNodeNewGeometry')
        return self._geo

    def bump(self, height, strength=0.3, dist=0.05, normal=None):
        n = self.new('ShaderNodeBump')
        self.put(n.inputs['Height'], height)
        self.put(n.inputs['Strength'], strength)
        self.put(n.inputs['Distance'], dist)
        if normal is not None:
            self.put(n.inputs['Normal'], normal)
        return n.outputs['Normal']

    def bsdf(self, **kw):
        n = self.new('ShaderNodeBsdfPrincipled')
        for k, v in kw.items():
            self.put(_sock(n.inputs, k.replace("_", " ")), v)
        return n.outputs[0]

    def emission(self, col, strength=1.0):
        n = self.new('ShaderNodeEmission')
        self.put(n.inputs['Color'], col)
        self.put(n.inputs['Strength'], strength)
        return n.outputs[0]

    def mixshader(self, fac, a, b):
        n = self.new('ShaderNodeMixShader')
        self.put(n.inputs[0], fac)
        self.put(n.inputs[1], a)
        self.put(n.inputs[2], b)
        return n.outputs[0]

    def transparent(self):
        return self.new('ShaderNodeBsdfTransparent').outputs[0]


# =============================================================================
# Shot look parameters (all colours linear)
# =============================================================================
LOOK = {
    1: dict(sun_dir=nrm(-0.76, -0.44, 0.18), sun_col=(1.0, 0.54, 0.17), sun_str=10.8, sun_angle=2.0,
            sky_glow_dir=nrm(-0.84, 0.52, 0.08), break_amt=0.52, glow_pow=9.0,
            horizon=(0.030, 0.036, 0.058), zenith=(0.006, 0.011, 0.028), glow=(3.4, 1.15, 0.22),
            fog_sun=(0.35, 0.14, 0.04), fog_start=95.0, fog_density=0.0012, fog_h0=-8.0, fog_H=26.0,
            cloud_dark=(0.008, 0.011, 0.022), cloud_lit=(0.042, 0.052, 0.078), cloud_sun=(3.2, 0.95, 0.18),
            cover=0.78, cloud_scale=0.52, cloud_opacity=0.97, flash_col=(1.4, 1.5, 2.0),
            exposure=0.18, haze=0.00035, haze_col=(1.0, 0.78, 0.50), vol_end=220.0,
            gmist=0.62, gmist_d0=45.0, gmist_d1=150.0, gmist_z0=-6.5, gmist_H=3.8,
            gmist_col=(0.068, 0.056, 0.052), gmist_sun=0.95,
            rim_col=(1.0, 0.66, 0.30), rim_str=3.4, rim_dir=nrm(0.55, 0.74, 0.38)),
    2: dict(sun_dir=nrm(-0.45, -0.55, 0.65), sun_col=(0.56, 0.66, 0.84), sun_str=2.3, sun_angle=4.5,
            horizon=(0.038, 0.048, 0.065), zenith=(0.009, 0.013, 0.023), glow=(0.0, 0.0, 0.0),
            fog_sun=(0.0, 0.0, 0.0), fog_start=75.0, fog_density=0.0024, fog_h0=-10.0, fog_H=28.0,
            cloud_dark=(0.011, 0.015, 0.024), cloud_lit=(0.054, 0.064, 0.084), cloud_sun=(0, 0, 0),
            cover=0.92, cloud_scale=0.66, cloud_opacity=1.0, flash_col=(1.6, 1.9, 2.8),
            exposure=0.26, haze=0.0004, haze_col=(0.68, 0.76, 0.88), vol_end=180.0,
            gmist=0.48, gmist_d0=42.0, gmist_d1=145.0, gmist_z0=-2.5, gmist_H=4.8,
            gmist_col=(0.036, 0.044, 0.056), gmist_sun=0.0,
            rim_col=(0.58, 0.70, 0.92), rim_str=1.15, rim_dir=nrm(-0.55, 0.70, 0.46)),
    3: dict(sun_dir=nrm(-0.52, -0.60, 0.45), sun_col=(0.72, 0.82, 0.96), sun_str=3.0, sun_angle=4.0,
            horizon=(0.044, 0.060, 0.082), zenith=(0.010, 0.015, 0.026), glow=(0.28, 0.34, 0.44),
            fog_sun=(0.07, 0.09, 0.12), fog_start=80.0, fog_density=0.0020, fog_h0=0.0, fog_H=35.0,
            cloud_dark=(0.011, 0.016, 0.026), cloud_lit=(0.068, 0.082, 0.105), cloud_sun=(0.15, 0.19, 0.25),
            cover=0.88, cloud_scale=0.65, cloud_opacity=1.0, flash_col=(1.6, 1.9, 2.8),
            exposure=0.20, haze=0.00038, haze_col=(0.72, 0.80, 0.90), vol_end=180.0,
            rim_col=(0.62, 0.72, 0.92), rim_str=1.4),
    4: dict(sun_dir=nrm(-0.76, -0.46, 0.28), sun_col=(1.0, 0.83, 0.60), sun_str=5.8, sun_angle=1.5,
            horizon=(0.24, 0.31, 0.40), zenith=(0.042, 0.118, 0.295), glow=(0.85, 0.56, 0.28),
            fog_sun=(0.28, 0.19, 0.10), fog_start=115.0, fog_density=0.0014, fog_h0=0.0, fog_H=20.0,
            cloud_dark=(0.16, 0.20, 0.27), cloud_lit=(0.86, 0.82, 0.76), cloud_sun=(0.65, 0.44, 0.20),
            cover=0.46, cloud_scale=0.46, cloud_opacity=0.88, flash_col=(0, 0, 0),
            exposure=0.0, haze=0.0, haze_col=(1, 1, 1), vol_end=240.0, mist=0.022, mist_H=0.72, mist_top=3.0,
            rim_col=(1.0, 0.86, 0.66), rim_str=1.6),
    5: dict(sun_dir=nrm(-0.65, -0.58, 0.42), sun_col=(1.0, 0.88, 0.70), sun_str=5.6, sun_angle=1.8,
            horizon=(0.26, 0.35, 0.46), zenith=(0.042, 0.140, 0.370), glow=(0.60, 0.44, 0.26),
            fog_sun=(0.22, 0.16, 0.09), fog_start=105.0, fog_density=0.0013, fog_h0=0.0, fog_H=18.0,
            cloud_dark=(0.20, 0.25, 0.34), cloud_lit=(0.95, 0.90, 0.84), cloud_sun=(0.55, 0.38, 0.20),
            cover=0.42, cloud_scale=0.46, cloud_opacity=0.85, flash_col=(0, 0, 0),
            exposure=0.0, haze=0.0, haze_col=(1, 1, 1), vol_end=200.0, mist=0.006, mist_H=0.65, mist_top=2.5,
            rim_col=(1.0, 0.90, 0.76), rim_str=1.2),
    6: dict(sun_dir=nrm(-0.74, -0.54, 0.22), sun_col=(1.0, 0.62, 0.22), sun_str=8.2, sun_angle=1.3,
            horizon=(0.22, 0.32, 0.46), zenith=(0.022, 0.105, 0.420), glow=(1.10, 0.62, 0.20),
            fog_sun=(0.32, 0.18, 0.06), fog_start=130.0, fog_density=0.0010, fog_h0=0.0, fog_H=22.0,
            cloud_dark=(0.11, 0.16, 0.28), cloud_lit=(1.45, 1.02, 0.56), cloud_sun=(1.25, 0.68, 0.22),
            cover=0.56, cloud_scale=0.42, cloud_opacity=0.92, flash_col=(0, 0, 0),
            exposure=0.0, haze=0.00055, haze_col=(1.0, 0.80, 0.48), vol_end=220.0, mist=0.0,
            rainbow=True, rim_col=(1.0, 0.72, 0.38), rim_str=2.0),
}[SHOT]

# =============================================================================
# Render settings
# =============================================================================
r = scene.render
r.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in
                                                   r.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
r.resolution_x, r.resolution_y = (1080, 1920) if VERTICAL else (1920, 1080)
r.resolution_percentage = RES_PCT
r.fps = FPS
r.film_transparent = False
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
sset(r, 'use_compositing', False)
sset(r, 'use_sequencer', False)
scene.frame_start, scene.frame_end = 1, NF

vs = scene.view_settings
vs.view_transform = 'AgX'
for lk in ('AgX - Medium High Contrast', 'AgX - Base Contrast', 'None'):
    if sset(vs, 'look', lk):
        break
vs.exposure = LOOK['exposure']
vs.gamma = 1.0

ee = scene.eevee
sset(ee, 'taa_render_samples', 48)
sset(ee, 'use_raytracing', True)
sset(ee, 'ray_tracing_method', 'SCREEN')
try:
    sset(ee.ray_tracing_options, 'resolution_scale', '2')
    sset(ee.ray_tracing_options, 'trace_max_roughness', 0.45)
except Exception:
    pass
sset(ee, 'use_fast_gi', True)
sset(ee, 'fast_gi_method', 'GLOBAL_ILLUMINATION')
sset(ee, 'fast_gi_distance', 6.0)
sset(ee, 'use_shadows', True)
sset(ee, 'shadow_pool_size', '512')
sset(ee, 'shadow_ray_count', 2)
sset(ee, 'shadow_step_count', 6)
sset(ee, 'volumetric_tile_size', '8')
sset(ee, 'volumetric_samples', 48)
sset(ee, 'volumetric_sample_distribution', 0.85)
sset(ee, 'volumetric_start', 1.0)
sset(ee, 'volumetric_end', LOOK['vol_end'])
sset(ee, 'use_volumetric_shadows', True)
sset(ee, 'volumetric_shadow_samples', 8)
sset(ee, 'volumetric_light_clamp', 0.0)
sset(ee, 'clamp_surface_indirect', 10.0)


# =============================================================================
# Scene helpers
# =============================================================================
def link(ob):
    COLL.objects.link(ob)
    return ob


def new_mat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, NT(m.node_tree)


class MB:
    """Collects boxes / cylinders / custom polygons into a single mesh."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add(self, verts, faces, mat=0):
        o = len(self.v)
        self.v += [tuple(p) for p in verts]
        self.f += [[i + o for i in f] for f in faces]
        self.m += [mat] * len(faces)

    def box(self, c, s, mat=0, rot=None):
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        R = rot.to_matrix() if rot is not None else Matrix.Identity(3)
        pts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
               (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        verts = [Vector(c) + R @ Vector(p) for p in pts]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(verts, faces, mat)

    def cyl(self, p0, p1, r0, r1=None, seg=12, mat=0):
        r1 = r0 if r1 is None else r1
        p0, p1 = Vector(p0), Vector(p1)
        ax = (p1 - p0).normalized()
        q = ax.to_track_quat('Z', 'Y')
        verts = []
        for (p, rr) in ((p0, r0), (p1, r1)):
            for i in range(seg):
                a = 2 * math.pi * i / seg
                verts.append(p + q @ Vector((math.cos(a) * rr, math.sin(a) * rr, 0)))
        faces = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
        faces.append(tuple(reversed(range(seg))))
        faces.append(tuple(range(seg, 2 * seg)))
        self.add(verts, faces, mat)

    def build(self, name, mats, smooth=False, sharp=None, recalc=True, parent=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.validate()
        if recalc:
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me)
            bm.free()
        for m in mats:
            me.materials.append(m)
        if len(self.m) == len(me.polygons):
            me.polygons.foreach_set("material_index", self.m)
        if smooth:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            if sharp is not None:
                me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = link(bpy.data.objects.new(name, me))
        if parent is not None:
            ob.parent = parent
        return ob


def obj_from_bm(name, bm, mats, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = link(bpy.data.objects.new(name, me))
    if parent is not None:
        ob.parent = parent
    return ob


def aim(ob, direction):
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector(direction).normalized().to_track_quat('-Z', 'Y')


def add_sun(name, S, color, strength, angle_deg=2.0, shadow=True, vol_factor=1.0):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = strength
    ld.color = color
    ld.angle = math.radians(angle_deg)
    ld.use_shadow = shadow
    sset(ld, 'volume_factor', vol_factor)
    ob = link(bpy.data.objects.new(name, ld))
    aim(ob, -Vector(S))
    return ob


# =============================================================================
# Atmosphere: distant-only aerial perspective (foreground stays crisp)
# =============================================================================
def build_fog_group(P):
    g = bpy.data.node_groups.new("Atmosphere", 'ShaderNodeTree')
    g.interface.new_socket("Shader", in_out='INPUT', socket_type='NodeSocketShader')
    g.interface.new_socket("Shader", in_out='OUTPUT', socket_type='NodeSocketShader')
    nt = NT(g)
    gi = nt.new('NodeGroupInput')
    go = nt.new('NodeGroupOutput')
    cam = nt.new('ShaderNodeCameraData')
    geo = nt.geo()
    dens = nt.value(P['fog_density'], 'fog_density')
    flash = nt.value(0.0, 'flash')
    _, _, z = nt.sep(geo.outputs['Position'])
    hz = nt.math('EXPONENT', nt.mul(nt.mx(nt.sub(z, P['fog_h0']), 0.0), -1.0 / P['fog_H']))
    dist = nt.mx(nt.sub(cam.outputs['View Distance'], P.get('fog_start', 80.0)), 0.0)
    f = nt.mn(nt.sub(1.0, nt.math('EXPONENT', nt.mul(nt.mul(dist, dens), nt.mul(hz, -1.0)))), 0.78)
    D = nt.vec('NORMALIZE', nt.vec('SCALE', geo.outputs['Incoming'], scale=-1.0))
    S = nt.comb(*P.get('sky_glow_dir', P['sun_dir']))
    sd = nt.mx(nt.dot(D, S), 0.0)
    glow = nt.mul(nt.pow(sd, 6.0), 0.45)
    col = nt.cadd(nt.rgb(P['horizon'], 'horizon'), nt.cmul(nt.rgb(P['fog_sun']), glow))
    col = nt.cadd(col, nt.cmul(nt.rgb(P['flash_col']), nt.mul(flash, 0.02)))
    em = nt.emission(col, 1.0)
    shader = nt.mixshader(f, gi.outputs[0], em)
    if P.get('gmist'):
        # Light ground mist pooling in the distant valleys (cheap, surface-based, slowly drifting)
        Pw = geo.outputs['Position']
        md = nt.sstep(cam.outputs['View Distance'], P['gmist_d0'], P['gmist_d1'])
        mh = nt.math('EXPONENT', nt.mul(nt.mx(nt.sub(z, P['gmist_z0']), 0.0), -1.0 / P['gmist_H']))
        mp = nt.new('ShaderNodeMapping')
        mp.name = 'mist_map'
        nt.put(mp.inputs['Vector'], nt.vec('MULTIPLY', Pw, (1.0, 1.0, 0.25)))
        mn = nt.noise(mp.outputs[0], 0.016, 3.0, 0.55).outputs['Fac']
        mist = nt.mn(nt.mul(nt.mul(md, mh), nt.mul(nt.mrange(mn, 0.30, 0.72, 0.25, 1.30), P['gmist'])), 0.82)
        mcol = nt.cadd(nt.rgb(P['gmist_col']), nt.cmul(nt.rgb(P['fog_sun']), nt.mul(nt.pow(sd, 4.0), P['gmist_sun'])))
        shader = nt.mixshader(mist, shader, nt.emission(mcol, 1.0))
    nt.put(go.inputs[0], shader)
    return g


FOG = build_fog_group(LOOK)


def finish(m, nt, shader, fog=True, volume=None, displacement=None, max_disp=0.15):
    out = nt.new('ShaderNodeOutputMaterial')
    if shader is not None:
        if fog:
            g = nt.new('ShaderNodeGroup')
            g.node_tree = FOG
            nt.put(g.inputs[0], shader)
            shader = g.outputs[0]
        nt.put(out.inputs['Surface'], shader)
    if volume is not None:
        nt.put(out.inputs['Volume'], volume)
    if displacement is not None:
        # GPU vertex displacement (wind sway) - no per-frame geometry rebuild on the CPU
        vd = nt.new('ShaderNodeVectorDisplacement')
        vd.space = 'WORLD'
        nt.put(vd.inputs['Vector'], displacement)
        nt.put(vd.inputs['Midlevel'], 0.0)
        nt.put(vd.inputs['Scale'], 1.0)
        nt.put(out.inputs['Displacement'], vd.outputs[0])
        sset(m, 'displacement_method', 'DISPLACEMENT')
        sset(m, 'max_vertex_displacement', max_disp)
    return m


# =============================================================================
# Sky: gradient, sun glow, procedural storm/sunlit clouds, lightning, rainbow
# =============================================================================
W = {}


def build_world(P):
    w = bpy.data.worlds.new("Sky")
    scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    sset(w, 'sun_threshold', 1000.0)
    nt = NT(w.node_tree)
    nt.nodes.clear()
    tc = nt.new('ShaderNodeTexCoord')
    D = nt.vec('NORMALIZE', tc.outputs['Generated'])
    dx, dy, dz = nt.sep(D)
    Gdir = P.get('sky_glow_dir', P['sun_dir'])
    S = nt.comb(*Gdir)
    sd = nt.mx(nt.dot(D, S), 0.0)
    flash = nt.value(0.0, 'flash')
    F = nt.comb(0.0, 1.0, 0.3, name='flash_dir')
    hor = nt.rgb(P['horizon'], 'horizon')
    fogc = nt.cadd(hor, nt.cmul(nt.rgb(P['fog_sun']), nt.mul(nt.pow(sd, 6.0), 0.55)))
    gz = nt.sstep(dz, 0.0, 0.55)
    sky = nt.mix(gz, fogc, nt.rgb(P['zenith'], 'zenith'))
    glow = nt.add(nt.mul(nt.pow(sd, 5.0), 0.42), nt.mul(nt.pow(sd, 36.0), 1.35))
    sky = nt.cadd(sky, nt.cmul(nt.rgb(P['glow']), glow))

    # --- clouds projected on a ceiling -----------------------------------
    h = nt.mx(nt.add(dz, 0.06), 0.025)
    uv = nt.comb(nt.div(dx, h), nt.div(dy, h), 0.0)
    mp = nt.new('ShaderNodeMapping')
    mp.name = 'cloud_map'
    nt.put(mp.inputs['Vector'], uv)
    sc = P['cloud_scale']
    nt.put(mp.inputs['Scale'], (sc, sc, 1.0))
    sxy = Vector((Gdir.x, Gdir.y, 0.0))
    sxy = sxy.normalized() * 0.065 if sxy.length > 1e-4 else Vector((0.0, 0.0, 0.0))
    n1 = nt.noise(mp.outputs[0], 1.0, 7.0, 0.58, 0.28).outputs['Fac']
    n2 = nt.noise(nt.vec('ADD', mp.outputs[0], tuple(sxy)), 1.0, 7.0, 0.58, 0.28).outputs['Fac']
    big = nt.noise(mp.outputs[0], 0.22, 2.0, 0.5).outputs['Fac']
    cover = nt.value(P['cover'], 'cover')
    covl = nt.add(cover, nt.mul(nt.sub(big, 0.5), 0.48))
    if P.get('break_amt'):
        covl = nt.sub(covl, nt.mul(nt.pow(sd, 7.0), P['break_amt']))
    lo = nt.sub(0.86, covl)
    hi = nt.add(lo, 0.20)
    cov = nt.mrange(n1, lo, hi, interp='SMOOTHSTEP')
    core = nt.mrange(n1, hi, nt.add(hi, 0.22))
    lit = nt.math('ADD', nt.mul(nt.sub(n1, n2), 7.5), 0.48, clamp=True)
    ccol = nt.mix(lit, nt.rgb(P['cloud_dark'], 'cloud_dark'), nt.rgb(P['cloud_lit'], 'cloud_lit'))
    ccol = nt.cmul(ccol, nt.sub(1.0, nt.mul(core, 0.52)))
    gpow = P.get('glow_pow', 3.5)
    ccol = nt.cadd(ccol, nt.cmul(nt.rgb(P['cloud_sun']), nt.mul(nt.pow(sd, gpow), nt.add(lit, 0.16))))
    # Tight, fractured sheet-lightning inside the dark storm clouds only (never washes out the sky)
    fdot = nt.mx(nt.dot(D, F), 0.0)
    fl_wide = nt.mul(nt.pow(fdot, 45.0), 0.55)
    fl_core = nt.mul(nt.pow(fdot, 160.0), 1.9)
    fl_pat = nt.mul(nt.add(fl_wide, fl_core), nt.sstep(n1, 0.42, 0.74))
    fl = nt.mul(nt.mul(flash, fl_pat), nt.sstep(cov, 0.25, 0.80))
    ccol = nt.cadd(ccol, nt.cmul(nt.rgb(P['flash_col']), fl))
    hf = nt.sstep(dz, 0.01, 0.14)
    a = nt.mul(nt.mul(cov, hf), P['cloud_opacity'])
    sky = nt.mix(a, sky, ccol)

    # --- rainbow ------------------------------------------------------------
    if P.get('rainbow'):
        hz_ = Vector((0.04, 1.0, 0.0)).normalized()
        el = math.radians(-16.0)
        RB = Vector((hz_.x * math.cos(el), hz_.y * math.cos(el), math.sin(el)))
        ang = nt.math('ARCCOSINE', nt.dot(D, nt.comb(*RB)))
        t = nt.mrange(ang, math.radians(38.2), math.radians(41.6))
        spec = nt.ramp(t, [(0.0, (0.35, 0.05, 0.78)), (0.20, (0.10, 0.22, 1.0)), (0.42, (0.08, 0.88, 0.32)),
                           (0.62, (1.0, 0.88, 0.08)), (0.80, (1.0, 0.42, 0.04)), (1.0, (0.92, 0.06, 0.04))])
        prof = nt.math('SINE', nt.mul(t, math.pi))
        rbs = nt.value(0.0, 'rainbow')
        k = nt.mul(nt.mul(prof, rbs), nt.sstep(dz, 0.0, 0.07))
        t2 = nt.mrange(ang, math.radians(47.8), math.radians(51.2))
        spec2 = nt.ramp(t2, [(0.0, (0.90, 0.06, 0.04)), (0.30, (1.0, 0.68, 0.08)), (0.55, (0.08, 0.88, 0.32)),
                             (1.0, (0.28, 0.12, 0.90))])
        k2 = nt.mul(nt.mul(nt.math('SINE', nt.mul(t2, math.pi)), rbs), nt.mul(nt.sstep(dz, 0.0, 0.07), 0.25))
        sky = nt.cadd(sky, nt.cmul(spec, k))
        sky = nt.cadd(sky, nt.cmul(spec2, k2))
    hz = nt.sstep(dz, -0.02, 0.045)
    final = nt.mix(hz, fogc, sky)
    bg = nt.new('ShaderNodeBackground')
    nt.put(bg.inputs['Color'], final)
    nt.put(bg.inputs['Strength'], 1.0)
    out = nt.new('ShaderNodeOutputWorld')
    nt.put(out.inputs['Surface'], bg.outputs[0])
    for k in ('flash', 'flash_dir', 'cover', 'cloud_map', 'rainbow'):
        if k in nt.nodes:
            W[k] = nt.nodes[k]
    return w


build_world(LOOK)
SUN = add_sun("Sun", LOOK['sun_dir'], LOOK['sun_col'], LOOK['sun_str'], LOOK['sun_angle'])
RIM = None
if LOOK.get('rim_str'):
    _rdir = LOOK.get('rim_dir', nrm(-0.35, 0.86, 0.34) if SHOT in (1, 4, 5, 6) else nrm(-0.50, 0.72, 0.48))
    RIM = add_sun("RimLight", _rdir, LOOK['rim_col'], LOOK['rim_str'], angle_deg=6.0, shadow=False, vol_factor=0.0)


# =============================================================================
# Materials
# =============================================================================
def mat_wood(name, row_axis, along_axis, row_w, plank_len, colA, colB, rough=0.62, seam_w=0.012,
             tar_z=None, wet=0.0, dirt=0.45, bump=0.38, var=0.35, ao=0.0, grey=0.0, streak=0.0, moss=0.0):
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    rr = nt.div(nt.dot(P, row_axis), row_w)
    ss = nt.div(nt.dot(P, along_axis), plank_len)
    i = nt.math('FLOOR', rr)
    fr = nt.sub(rr, i)
    stag = nt.white(nt.comb(i, 3.7, 1.3)).outputs['Value']
    s2 = nt.add(ss, stag)
    j = nt.math('FLOOR', s2)
    fs = nt.sub(s2, j)
    pr = nt.white(nt.comb(i, j, 5.1)).outputs['Color']
    prx, pry, prz = nt.sep(pr)
    er = nt.mn(fr, nt.sub(1.0, fr))
    es = nt.mn(fs, nt.sub(1.0, fs))
    mr = nt.sstep(er, 0.0, seam_w / row_w)
    ms = nt.sstep(es, 0.0, seam_w * 1.5 / plank_len)
    seam = nt.mul(mr, ms)
    scl = tuple(0.3 if a else 8.0 for a in along_axis)
    gp = nt.vec('ADD', nt.vec('MULTIPLY', P, scl), nt.vec('SCALE', pr, scale=17.0))
    g1 = nt.noise(gp, 1.2, 5.0, 0.62, 0.4).outputs['Fac']
    w1 = nt.wave(gp, 2.0, 7.0, 3.0, 1.5, 0.6, wtype='RINGS').outputs['Fac']
    grain = nt.add(nt.mul(g1, 0.55), nt.mul(w1, 0.45))
    base = nt.mix(nt.sstep(grain, 0.25, 0.8), colA, colB)
    base = nt.cmul(base, nt.mrange(prx, 0.0, 1.0, 1.0 - var, 1.0 + var * 0.6))
    base = nt.mix(nt.mul(pry, 0.25), base, (colB[0] * 0.8, colB[1] * 0.75, colB[2] * 0.7))
    dn = nt.noise(P, 0.45, 4.0, 0.6).outputs['Fac']
    st = nt.noise(nt.vec('MULTIPLY', P, (2.5, 2.5, 0.18)), 1.5, 3.0, 0.5).outputs['Fac']
    dtot = nt.mx(nt.sstep(dn, 0.45, 0.75), nt.mul(nt.sstep(st, 0.5, 0.8), 0.7))
    base = nt.mix(nt.mul(dtot, dirt), base, (0.045, 0.04, 0.035))
    base = nt.cmul(base, nt.mrange(seam, 0.0, 1.0, 0.16, 1.0))
    rough_s = nt.add(rough, nt.mul(nt.sub(grain, 0.5), 0.15))
    height = nt.add(nt.mul(seam, 0.7), nt.add(nt.mul(grain, 0.2), nt.mul(prz, 0.12)))
    normal = nt.bump(height, bump, 0.02)
    if tar_z is not None:
        _, _, z = nt.sep(P)
        tn = nt.noise(P, 1.5, 3.0, 0.5).outputs['Fac']
        edge = nt.add(tar_z, nt.mul(nt.sub(tn, 0.5), 0.22))
        tm = nt.sub(1.0, nt.mrange(z, nt.sub(edge, 0.03), nt.add(edge, 0.03), interp='SMOOTHSTEP'))
        tarcol = nt.mix(grain, (0.010, 0.008, 0.007), (0.030, 0.024, 0.018))
        base = nt.mix(tm, base, tarcol)
        rough_s = nt.mixf(tm, rough_s, 0.28)
    if grey:
        # sun-bleached silver-grey weathering on some boards
        gq = nt.noise(P, 0.9, 3.0, 0.5).outputs['Fac']
        base = nt.mix(nt.mul(nt.add(nt.mul(nt.sstep(gq, 0.35, 0.8), 0.6), nt.mul(prx, 0.4)), grey), base,
                      (0.15, 0.14, 0.125))
    if streak:
        # vertical rain / grime run-off streaks
        stv = nt.noise(nt.vec('MULTIPLY', P, (3.4, 3.4, 0.2)), 2.2, 4.0, 0.6).outputs['Fac']
        base = nt.cmul(base, nt.mrange(nt.sstep(stv, 0.50, 0.80), 0.0, 1.0, 1.0, 1.0 - streak))
    if moss:
        _, _, mnz = nt.sep(nt.geo().outputs['Normal'])
        mq = nt.noise(P, 1.4, 4.0, 0.6).outputs['Fac']
        mm = nt.mul(nt.mul(nt.sstep(mq, 0.52, 0.68), nt.sstep(mnz, 0.2, 0.8)), moss)
        base = nt.mix(mm, base, (0.030, 0.046, 0.014))
        rough_s = nt.mixf(mm, rough_s, 0.9)
    if ao:
        aon = nt.new('ShaderNodeAmbientOcclusion')
        nt.put(aon.inputs['Distance'], ao)
        base = nt.cmul(base, nt.mrange(aon.outputs['AO'], 0.0, 1.0, 0.48, 1.0))
    if wet > 0:
        rough_s = nt.mul(rough_s, 1.0 - 0.62 * wet)
        base = nt.cmul(base, 1.0 - 0.30 * wet)
    b = nt.bsdf(Base_Color=base, Roughness=rough_s, Normal=normal, Specular_IOR_Level=0.48)
    return finish(m, nt, b)


def mat_simple(name, col, rough=0.6, fog=True, emission=None, estr=0.0, sss=0.0, sheen=0.0):
    m, nt = new_mat(name)
    kw = dict(Base_Color=col, Roughness=rough)
    if emission is not None:
        kw.update(Emission_Color=emission, Emission_Strength=estr)
    if sss:
        kw.update(Subsurface_Weight=sss, Subsurface_Radius=(0.1, 0.1, 0.1), Subsurface_Scale=0.04)
    if sheen:
        kw.update(Sheen_Weight=sheen)
    return finish(m, nt, nt.bsdf(**kw), fog=fog)


def mat_feather(name):
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    barbs = nt.noise(nt.vec('MULTIPLY', P, (45.0, 12.0, 12.0)), 1.0, 4.0, 0.55).outputs['Fac']
    soft = nt.noise(P, 8.0, 3.0, 0.5).outputs['Fac']
    col = nt.mix(soft, (0.76, 0.77, 0.78), (0.94, 0.93, 0.90))
    b = nt.bsdf(Base_Color=col, Roughness=nt.mrange(barbs, 0.0, 1.0, 0.42, 0.62),
                Normal=nt.bump(barbs, 0.12, 0.004), Subsurface_Weight=0.18,
                Subsurface_Radius=(0.15, 0.12, 0.10), Subsurface_Scale=0.02,
                Sheen_Weight=0.55, Sheen_Roughness=0.45, Specular_IOR_Level=0.35)
    return finish(m, nt, b)


def mat_olive_leaf(name):
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    vein = nt.noise(nt.vec('MULTIPLY', P, (30.0, 80.0, 30.0)), 1.0, 3.0, 0.5).outputs['Fac']
    col = nt.mix(vein, (0.045, 0.175, 0.025), (0.12, 0.30, 0.055))
    b = nt.bsdf(Base_Color=col, Roughness=0.34, Normal=nt.bump(vein, 0.15, 0.003),
                Subsurface_Weight=0.28, Subsurface_Radius=(0.1, 0.25, 0.05), Subsurface_Scale=0.015,
                Specular_IOR_Level=0.45)
    return finish(m, nt, b)


def mat_grass(name, wet=0.0):
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    _, _, nz = nt.sep(nt.geo().outputs['Normal'])
    n1 = nt.noise(P, 0.028, 4.0, 0.5).outputs['Fac']
    n2 = nt.noise(P, 0.38, 6.0, 0.6).outputs['Fac']
    n3 = nt.noise(P, 3.8, 3.0, 0.5).outputs['Fac']
    col = nt.ramp(nt.add(nt.mul(n1, 0.6), nt.mul(n2, 0.4)),
                  [(0.28, (0.016, 0.052, 0.012)), (0.48, (0.036, 0.092, 0.018)),
                   (0.68, (0.068, 0.122, 0.026)), (0.86, (0.100, 0.135, 0.036))])
    col = nt.cmul(col, nt.mrange(n3, 0.0, 1.0, 0.68, 1.25))
    flat = nt.sstep(nz, 0.72, 0.90)
    soil = nt.mix(n2, (0.055, 0.040, 0.026), (0.11, 0.082, 0.052))
    col = nt.mix(nt.sub(1.0, flat), col, soil)
    if wet:
        col = nt.cmul(col, 0.72)
    height = nt.add(nt.mul(n3, 0.6), nt.mul(n2, 0.4))
    b = nt.bsdf(Base_Color=col, Roughness=0.84 - 0.45 * wet, Normal=nt.bump(height, 0.48, 0.06),
                Specular_IOR_Level=0.3, Sheen_Weight=0.55, Sheen_Tint=(0.45, 0.65, 0.30))
    return finish(m, nt, b)


def mat_rock(name, snow_z=None, wet_z=None, moss=0.45, wet_fresh=False):
    """Domain-warped multi-scale alpine rock with craggy bump, scree/moss, and peak snow (no stripes or Voronoi grid)."""
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    _, _, nz = nt.sep(nt.geo().outputs['Normal'])
    _, _, z = nt.sep(P)
    warp = nt.noise(P, 0.04, 3.0, 0.5).outputs['Color']
    Pw = nt.vec('ADD', P, nt.vec('SCALE', nt.vec('SUBTRACT', warp, (0.5, 0.5, 0.5)), scale=9.0))
    big = nt.noise(Pw, 0.018, 6.0, 0.58, 0.25).outputs['Fac']
    med = nt.noise(Pw, 0.11, 8.0, 0.66, 0.20).outputs['Fac']
    fine = nt.noise(P, 0.85, 6.0, 0.68, 0.15).outputs['Fac']
    grit = nt.noise(P, 3.2, 4.0, 0.65).outputs['Fac']
    rock_fac = nt.add(nt.mul(med, 0.58), nt.mul(big, 0.42))
    if wet_fresh:
        # Wet dark slate/basalt on the lower & mid slopes (water just receded) transitioning to alpine granite higher up
        dark_rc = nt.ramp(rock_fac,
                          [(0.24, (0.018, 0.020, 0.024)), (0.48, (0.044, 0.048, 0.054)),
                           (0.70, (0.088, 0.092, 0.096)), (0.88, (0.145, 0.142, 0.138))])
        high_rc = nt.ramp(rock_fac,
                          [(0.24, (0.045, 0.045, 0.048)), (0.48, (0.110, 0.105, 0.100)),
                           (0.70, (0.195, 0.182, 0.168)), (0.88, (0.280, 0.262, 0.242))])
        hi_m = nt.sstep(z, 20.0, 42.0)
        rc = nt.mix(hi_m, dark_rc, high_rc)
    else:
        rc = nt.ramp(rock_fac,
                     [(0.24, (0.048, 0.046, 0.046)), (0.46, (0.120, 0.112, 0.104)),
                      (0.66, (0.220, 0.198, 0.178)), (0.86, (0.315, 0.288, 0.260))])
    rc = nt.cmul(rc, nt.mrange(fine, 0.0, 1.0, 0.68, 1.24))
    rc = nt.cmul(rc, nt.mrange(grit, 0.0, 1.0, 0.85, 1.15))
    steep = nt.sub(1.0, nt.sstep(nz, 0.48, 0.82))
    rc = nt.mix(nt.mul(steep, 0.50), rc, (0.045, 0.048, 0.055) if wet_fresh else (0.068, 0.072, 0.080))
    if wet_fresh:
        # Patches of fresh green grass sprouting across the wet dark rock near and around the ark
        gp1 = nt.noise(Pw, 0.055, 5.0, 0.62, 0.20).outputs['Fac']
        gp2 = nt.noise(P, 0.35, 5.0, 0.60).outputs['Fac']
        g_zone = nt.sub(1.0, nt.sstep(z, 11.0, 26.0))
        g_shore = nt.sstep(z, 0.6, 2.2)
        g_clump = nt.sstep(nt.add(nt.mul(gp1, 0.68), nt.mul(gp2, 0.32)), 0.45, 0.64)
        g_mask = nt.mul(nt.mul(nt.sstep(nz, 0.55, 0.84), g_clump), nt.mul(g_zone, g_shore))
        grass_col = nt.mix(fine, (0.022, 0.088, 0.015), (0.072, 0.165, 0.030))
        grass_col = nt.cmul(grass_col, nt.mrange(grit, 0.0, 1.0, 0.72, 1.22))
        col = nt.mix(g_mask, rc, grass_col)
        # Wet rock has damp glossy variation; grass patches stay soft matte
        wet_zone = nt.sub(1.0, nt.sstep(z, 14.0, 32.0))
        damp_r = nt.mrange(nt.add(nt.mul(med, 0.6), nt.mul(fine, 0.4)), 0.25, 0.75, 0.24, 0.54)
        rock_r = nt.mixf(wet_zone, 0.84, damp_r)
        rough = nt.mixf(g_mask, rock_r, 0.78)
    else:
        low_zone = nt.sub(1.0, nt.sstep(z, 14.0, 32.0))
        flat = nt.mul(nt.mul(nt.sstep(nz, 0.72, 0.92), nt.sstep(big, 0.36, 0.64)), nt.mul(low_zone, moss))
        veg = nt.mix(fine, (0.032, 0.056, 0.020), (0.078, 0.095, 0.038))
        col = nt.mix(flat, rc, veg)
        rough = 0.86
    if snow_z is not None:
        zz = nt.add(z, nt.add(nt.mul(nt.sub(big, 0.5), 24.0), nt.mul(nt.sub(med, 0.5), 11.0)))
        sm = nt.mul(nt.sstep(zz, snow_z - 5.0, snow_z + 6.0), nt.sstep(nz, 0.30, 0.62))
        col = nt.mix(sm, col, (0.82, 0.85, 0.90))
        rough = nt.mixf(sm, rough, 0.44)
    if wet_z is not None:
        zz = nt.add(z, nt.mul(nt.sub(fine, 0.5), 0.9))
        wm = nt.sub(1.0, nt.sstep(zz, wet_z - 0.25, wet_z + 1.2))
        col = nt.cmul(col, nt.mrange(wm, 0.0, 1.0, 1.0, 0.48))
        rough = nt.mixf(wm, rough, 0.34 if wet_fresh else 0.48)
    aon = nt.new('ShaderNodeAmbientOcclusion')
    nt.put(aon.inputs['Distance'], 1.2)
    col = nt.cmul(col, nt.mrange(aon.outputs['AO'], 0.0, 1.0, 0.45, 1.0))
    height = nt.add(nt.add(nt.mul(med, 0.45), nt.mul(fine, 0.35)), nt.mul(grit, 0.20))
    b = nt.bsdf(Base_Color=col, Roughness=rough, Normal=nt.bump(height, 0.95 if wet_fresh else 0.85, 0.45),
                Specular_IOR_Level=0.42 if wet_fresh else 0.30)
    return finish(m, nt, b)


WATER_T = []   # (node, speed) to animate ripple time
OCEAN_NODES = {}


def mat_water(name, col, rough=0.04, rscale=0.5, rstr=0.06, speed=0.4, rain=0.0):
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    wv = nt.value(0.0, 'time')
    WATER_T.append((nt.nodes['time'], speed))
    n1 = nt.noise(nt.vec('MULTIPLY', P, (1.0, 1.0, 0.0)), rscale, 3.0, 0.5, dims='4D', w=wv).outputs['Fac']
    n2 = nt.noise(nt.vec('MULTIPLY', P, (1.0, 1.0, 0.0)), rscale * 0.14, 2.0, 0.5, dims='4D', w=wv).outputs['Fac']
    h = nt.add(nt.mul(n1, 0.5), nt.mul(n2, 0.5))
    if rain:
        n3 = nt.noise(nt.vec('MULTIPLY', P, (1.0, 1.0, 0.0)), 8.5, 2.0, 0.5, dims='4D',
                      w=nt.mul(wv, 6.0)).outputs['Fac']
        h = nt.add(h, nt.mul(n3, rain))
    b = nt.bsdf(Base_Color=col, Roughness=rough, IOR=1.33, Normal=nt.bump(h, rstr, 0.28),
                Specular_IOR_Level=0.55)
    return finish(m, nt, b)


def mat_ocean(name):
    """Stormy deep rolling sea: thin frothy white lines only on sharp wave crests and in the ark's wake."""
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    Pw = nt.geo().outputs['Position']
    wx, wy, z = nt.sep(Pw)
    at = nt.new('ShaderNodeAttribute', attribute_name='foam')
    wv = nt.value(0.0, 'time')
    WATER_T.append((nt.nodes['time'], 0.65))
    ark_pos = nt.comb(0.0, 0.0, 0.0, name='ark_pos')
    OCEAN_NODES['ark_pos'] = nt.nodes['ark_pos']
    ax, ay, _ = nt.sep(ark_pos)

    # Fine turbulent frothy lace noise (no large marble patches)
    lace_hi = nt.noise(Pw, 2.4, 5.0, 0.68, dims='4D', w=wv).outputs['Fac']
    lace_mid = nt.noise(Pw, 0.9, 4.0, 0.62, dims='4D', w=nt.mul(wv, 0.6)).outputs['Fac']
    lace = nt.sstep(nt.add(nt.mul(lace_hi, 0.65), nt.mul(lace_mid, 0.35)), 0.44, 0.72)

    # 1. Thin white foam lines strictly on the highest breaking wave crests
    at_sharp = nt.sstep(at.outputs['Fac'], 0.34, 0.78)
    crest_band = nt.sstep(z, 1.45, 3.15)
    crest_tip = nt.sstep(z, 2.25, 3.65)
    crest_foam = nt.mul(nt.mx(nt.mul(at_sharp, crest_band), nt.mul(crest_tip, 0.75)), lace)

    # 2. Churning foam collar along the ark's waterline + thin trailing V-wake behind the stern
    dx = nt.sub(wx, ax)
    dy = nt.math('ABSOLUTE', nt.sub(wy, ay))
    # Waterline collar right around the 30m hull
    along_hull = nt.mul(nt.sstep(dx, -16.5, -13.5), nt.sub(1.0, nt.sstep(dx, 13.5, 16.5)))
    side_ring = nt.mul(nt.sstep(dy, 1.6, 2.4), nt.sub(1.0, nt.sstep(dy, 2.9, 5.4)))
    hull_foam = nt.mul(nt.mul(along_hull, side_ring), nt.sstep(lace_hi, 0.32, 0.66))
    # Trailing V-wake behind the stern (dx < -12)
    back = nt.mx(nt.sub(-12.0, dx), 0.0)
    wake_len = nt.mul(nt.sstep(back, 0.0, 3.0), nt.sub(1.0, nt.sstep(back, 8.0, 46.0)))
    wake_r = nt.add(2.3, nt.mul(back, 0.16))
    wake_edge = nt.sub(1.0, nt.sstep(nt.math('ABSOLUTE', nt.sub(dy, wake_r)), 0.0, 2.4))
    wake_core = nt.mul(nt.sub(1.0, nt.sstep(dy, 0.0, wake_r)), 0.42)
    wake_foam = nt.mul(nt.mul(wake_len, nt.mx(wake_edge, wake_core)), nt.sstep(lace_hi, 0.38, 0.70))

    foam = nt.mn(nt.mx(crest_foam, nt.mx(hull_foam, wake_foam)), 1.0)
    crest_col = nt.sstep(z, 0.3, 3.0)
    base = nt.mix(crest_col, (0.002, 0.011, 0.018), (0.012, 0.048, 0.052))
    col = nt.mix(foam, base, (0.76, 0.80, 0.84))
    d = nt.noise(nt.vec('MULTIPLY', P, (1.0, 1.0, 0.0)), 1.8, 4.0, 0.6, dims='4D', w=nt.mul(wv, 2.0)).outputs['Fac']
    b = nt.bsdf(Base_Color=col, Roughness=nt.mixf(foam, 0.06, 0.62), IOR=1.33,
                Normal=nt.bump(nt.add(d, nt.mul(foam, 0.45)), 0.30, 0.24), Specular_IOR_Level=0.58)
    return finish(m, nt, b)


def mat_foliage(name, c1, c2):
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    oi = nt.new('ShaderNodeObjectInfo')
    n = nt.noise(P, 2.5, 5.0, 0.6).outputs['Fac']
    v = nt.voronoi(P, 6.0).outputs['Distance']
    col = nt.mix(nt.add(nt.mul(n, 0.7), nt.mul(oi.outputs['Random'], 0.5)), c1, c2)
    col = nt.cmul(col, nt.mrange(v, 0.0, 0.6, 0.58, 1.08))
    b = nt.bsdf(Base_Color=col, Roughness=0.76, Normal=nt.bump(nt.add(n, v), 0.6, 0.1),
                Subsurface_Weight=0.08, Specular_IOR_Level=0.28)
    return finish(m, nt, b)


# -----------------------------------------------------------------------------
# Vegetation: wind sway (GPU vertex displacement driven by one 'time' value)
# -----------------------------------------------------------------------------
WIND = {}


def build_wind_group(wdir, base, amp, flutter, speed):
    """Returns a shader group that outputs a world-space displacement for a blade vertex.

    Uses the attributes written by the Geometry Nodes scatter: root (instance origin), bh (instance
    height), rnd (per instance) and hfrac (0 at the root, 1 at the tip of each blade)."""
    g = bpy.data.node_groups.new("Wind", 'ShaderNodeTree')
    g.interface.new_socket("Displacement", in_out='OUTPUT', socket_type='NodeSocketVector')
    nt = NT(g)
    go = nt.new('NodeGroupOutput')
    t = nt.value(0.0, 'time')
    WIND['time'] = nt.nodes['time']
    root = nt.new('ShaderNodeAttribute', attribute_name='root').outputs['Vector']
    hf = nt.new('ShaderNodeAttribute', attribute_name='hfrac').outputs['Fac']
    bh = nt.new('ShaderNodeAttribute', attribute_name='bh').outputs['Fac']
    rnd = nt.new('ShaderNodeAttribute', attribute_name='rnd').outputs['Fac']
    w = Vector((wdir[0], wdir[1], 0.0)).normalized()
    rx, ry, _ = nt.sep(root)
    along = nt.add(nt.mul(rx, w.x), nt.mul(ry, w.y))
    gs = 0.055 * speed
    gv = nt.comb(nt.sub(nt.mul(rx, 0.055), nt.mul(t, w.x * gs)), nt.sub(nt.mul(ry, 0.055), nt.mul(t, w.y * gs)), 0.0)
    gust = nt.sstep(nt.noise(gv, 1.0, 2.0, 0.5).outputs['Fac'], 0.32, 0.74)
    wave = nt.math('SINE', nt.add(nt.sub(nt.mul(along, 0.9), nt.mul(t, 1.7 * speed)), nt.mul(rnd, 1.6)))
    flick = nt.math('SINE', nt.add(nt.add(nt.mul(t, 6.5 * speed), nt.mul(rnd, 6.283)), nt.mul(along, 2.3)))
    sway = nt.add(nt.add(base, nt.mul(nt.mul(gust, amp), nt.add(0.62, nt.mul(wave, 0.38)))), nt.mul(flick, flutter))
    k = nt.mul(bh, nt.pow(hf, 1.8))
    d = nt.mul(sway, k)
    nt.put(go.inputs[0], nt.comb(nt.mul(d, w.x), nt.mul(d, w.y), nt.mul(nt.mul(nt.mul(sway, sway), k), -0.45)))
    return g


def wind_disp(nt):
    if 'group' not in WIND:
        return None
    n = nt.new('ShaderNodeGroup')
    n.node_tree = WIND['group']
    return n.outputs[0]


def mat_grass_blade(name, wet=0.0):
    m, nt = new_mat(name)
    hf = nt.new('ShaderNodeAttribute', attribute_name='hfrac').outputs['Fac']
    bv = nt.new('ShaderNodeAttribute', attribute_name='bv').outputs['Fac']
    rnd = nt.new('ShaderNodeAttribute', attribute_name='rnd', attribute_type='INSTANCER').outputs['Fac']
    root = nt.new('ShaderNodeAttribute', attribute_name='root', attribute_type='INSTANCER').outputs['Vector']
    patch = nt.noise(root, 0.048, 3.0, 0.5).outputs['Fac']
    patch2 = nt.noise(root, 0.22, 2.0, 0.5).outputs['Fac']
    sel = nt.add(nt.add(nt.mul(bv, 0.46), nt.mul(rnd, 0.30)), nt.mul(nt.sub(patch, 0.5), 0.78))
    # Rich sunlit meadow greens (forest -> fresh grass -> warm olive -> golden-green)
    col = nt.ramp(sel, [(0.12, (0.016, 0.068, 0.011)), (0.38, (0.044, 0.122, 0.018)),
                        (0.68, (0.088, 0.155, 0.024)), (0.92, (0.145, 0.170, 0.034))])
    # Subtle dry yellow-gold tips that catch the low golden sunlight
    dry = nt.sstep(nt.add(nt.mul(patch2, 0.40), nt.mul(bv, 0.60)), 0.78, 0.96)
    straw = nt.mix(bv, (0.28, 0.22, 0.055), (0.40, 0.31, 0.085))
    col = nt.mix(nt.mul(dry, 0.68), col, straw)
    tip = nt.pow(nt.sstep(hf, nt.sub(0.72, nt.mul(patch2, 0.14)), 1.0), 1.4)
    col = nt.mix(nt.mul(tip, 0.72), col, straw)
    # Canopy occlusion: darker roots, bright sunlit tips
    col = nt.cmul(col, nt.mrange(hf, 0.0, 0.65, 0.28, 1.15))
    if wet:
        col = nt.cmul(col, 0.68)
    gN = nt.geo().outputs['Normal']
    N = nt.vec('NORMALIZE', nt.vec('ADD', nt.vec('SCALE', gN, scale=0.68), (0.0, 0.0, 0.55)))
    b = nt.bsdf(Base_Color=col, Roughness=0.34 if wet else 0.52, Normal=N,
                Specular_IOR_Level=0.52 if wet else 0.34)
    tr = nt.new('ShaderNodeBsdfTranslucent')
    nt.put(tr.inputs['Color'], nt.cmul(col, (1.30, 1.50, 0.58)))
    nt.put(tr.inputs['Normal'], N)
    sh = nt.mixshader(0.18 if wet else 0.38, b, tr.outputs[0])
    return finish(m, nt, sh)


def mat_flower(name, wet=0.0):
    m, nt = new_mat(name)
    part = nt.new('ShaderNodeAttribute', attribute_name='part').outputs['Fac']
    fc = nt.new('ShaderNodeAttribute', attribute_name='fc').outputs['Fac']
    rnd = nt.new('ShaderNodeAttribute', attribute_name='rnd', attribute_type='INSTANCER').outputs['Fac']
    # Clearly visible wildflowers: white daisies (0,1), bright golden-yellow (2,3), soft purple (4)
    pet = nt.ramp(nt.div(nt.add(fc, 0.5), 5.0), [(0.0, (0.94, 0.92, 0.84)), (0.4, (0.94, 0.92, 0.84)),
                                                (0.4001, (0.98, 0.72, 0.06)), (0.8, (0.98, 0.72, 0.06)),
                                                (0.8001, (0.52, 0.28, 0.82)), (1.0, (0.52, 0.28, 0.82))],
                  interp='CONSTANT')
    pet = nt.cmul(pet, nt.mrange(rnd, 0.0, 1.0, 0.85, 1.15))
    stem = (0.036, 0.088, 0.016)
    centre = (0.78, 0.52, 0.04)
    col = nt.mix(nt.sstep(part, 0.3, 0.7), stem, pet)
    col = nt.mix(nt.sstep(part, 1.3, 1.7), col, centre)
    if wet:
        col = nt.cmul(col, 0.74)
    b = nt.bsdf(Base_Color=col, Roughness=0.26 if wet else 0.45, Specular_IOR_Level=0.45 if wet else 0.35,
                Subsurface_Weight=0.25, Subsurface_Radius=(0.12, 0.08, 0.05), Subsurface_Scale=0.015)
    return finish(m, nt, b)


def mat_leaf(name, c1, c2, c3, wet=0.0):
    m, nt = new_mat(name)
    rnd = nt.new('ShaderNodeAttribute', attribute_name='rnd').outputs['Fac']
    hf = nt.new('ShaderNodeAttribute', attribute_name='hfrac').outputs['Fac']
    col = nt.ramp(rnd, [(0.0, c1), (0.55, c2), (1.0, c3)])
    aon = nt.new('ShaderNodeAmbientOcclusion')
    nt.put(aon.inputs['Distance'], 0.35)
    col = nt.cmul(col, nt.mrange(aon.outputs['AO'], 0.0, 1.0, 0.28, 1.0))
    col = nt.cmul(col, nt.mrange(hf, 0.0, 1.0, 0.45, 1.12))
    if wet:
        col = nt.cmul(col, 0.65)
    b = nt.bsdf(Base_Color=col, Roughness=0.20 if wet else 0.54, Specular_IOR_Level=0.60 if wet else 0.32)
    tr = nt.new('ShaderNodeBsdfTranslucent')
    nt.put(tr.inputs['Color'], nt.cmul(col, (1.1, 1.3, 0.6)))
    return finish(m, nt, nt.mixshader(0.22, b, tr.outputs[0]))


def mat_meadow(name, wet=0.0):
    """Ground under the blades (dark thatch) blending to a cheaper grass texture in the distance,
    trampled earth and wood chips around the building site."""
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    _, _, nz = nt.sep(nt.geo().outputs['Normal'])
    gnear = nt.new('ShaderNodeAttribute', attribute_name='gnear').outputs['Fac']
    dirt = nt.new('ShaderNodeAttribute', attribute_name='dirt').outputs['Fac']
    n1 = nt.noise(P, 0.028, 4.0, 0.5).outputs['Fac']
    n2 = nt.noise(P, 0.38, 6.0, 0.6).outputs['Fac']
    n3 = nt.noise(P, 3.8, 3.0, 0.5).outputs['Fac']
    fine = nt.noise(nt.vec('MULTIPLY', P, (1.0, 1.0, 3.0)), 11.0, 2.0, 0.6).outputs['Fac']
    far = nt.ramp(nt.add(nt.mul(n1, 0.6), nt.mul(n2, 0.4)),
                  [(0.26, (0.022, 0.056, 0.012)), (0.46, (0.046, 0.095, 0.019)),
                   (0.66, (0.082, 0.122, 0.026)), (0.86, (0.140, 0.140, 0.042))])
    far = nt.cmul(far, nt.mrange(n3, 0.0, 1.0, 0.72, 1.22))
    far = nt.cmul(far, nt.mrange(fine, 0.2, 0.8, 0.78, 1.18))
    under = nt.mix(n3, (0.016, 0.042, 0.009), (0.044, 0.078, 0.018))
    col = nt.mix(gnear, far, under)
    flat = nt.sstep(nz, 0.72, 0.90)
    soil = nt.mix(n2, (0.075, 0.054, 0.034), (0.14, 0.105, 0.065))
    col = nt.mix(nt.sub(1.0, flat), col, soil)
    # Warm sunlit worn dirt path & construction yard earth
    earth = nt.mix(n3, (0.115, 0.082, 0.048), (0.215, 0.158, 0.092))
    chips = nt.sstep(nt.noise(P, 16.0, 2.0, 0.5).outputs['Fac'], 0.66, 0.72)
    earth = nt.mix(nt.mul(chips, nt.sstep(dirt, 0.4, 0.9)), earth, (0.34, 0.24, 0.13))
    tuft = nt.sstep(nt.add(nt.mul(n3, 0.6), nt.mul(fine, 0.4)), 0.30, 0.62)
    dm = nt.mul(dirt, nt.mrange(tuft, 0.0, 1.0, 1.0, 0.72))
    col = nt.mix(dm, col, earth)
    rough = 0.88
    if wet:
        col = nt.cmul(col, 0.65)
        rough = nt.mixf(nt.mul(dm, nt.sstep(n2, 0.45, 0.62)), 0.84, 0.42)
    aon = nt.new('ShaderNodeAmbientOcclusion')
    nt.put(aon.inputs['Distance'], 1.4)
    col = nt.cmul(col, nt.mrange(aon.outputs['AO'], 0.0, 1.0, 0.42, 1.0))
    height = nt.add(nt.mul(n3, 0.5), nt.add(nt.mul(n2, 0.3), nt.mul(fine, 0.2)))
    b = nt.bsdf(Base_Color=col, Roughness=rough, Normal=nt.bump(height, 0.5, 0.06),
                Specular_IOR_Level=0.22 if wet else 0.26)
    return finish(m, nt, b)


def mat_hull(name, wet=0.0):
    """Clinker hull planks: grain, butt joints, trenails, caulked seams, pitch (bitumen) on the lower
    hull, rain/grime streaks, moss, tide marks and mud splash near the keel, ambient occlusion."""
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    x, y, z = nt.sep(P)
    ka = nt.new('ShaderNodeAttribute', attribute_name='strake').outputs['Fac']
    sfa = nt.new('ShaderNodeAttribute', attribute_name='sfrac').outputs['Fac']
    k = nt.math('FLOOR', nt.add(ka, 0.5))
    PL = 2.3
    stag = nt.white(nt.comb(k, 3.7, 1.3)).outputs['Value']
    s2 = nt.add(nt.div(x, PL), stag)
    j = nt.math('FLOOR', s2)
    fs = nt.sub(s2, j)
    pr = nt.white(nt.comb(k, j, 5.1)).outputs['Color']
    prx, pry, prz = nt.sep(pr)
    butt = nt.sstep(nt.mn(fs, nt.sub(1.0, fs)), 0.0, 0.012 / PL)
    gp = nt.vec('ADD', nt.vec('MULTIPLY', P, (0.32, 10.0, 10.0)), nt.vec('SCALE', pr, scale=23.0))
    g1 = nt.noise(gp, 2.0, 6.0, 0.62, 0.6).outputs['Fac']
    g2 = nt.noise(nt.vec('MULTIPLY', P, (1.0, 46.0, 46.0)), 1.0, 3.0, 0.55).outputs['Fac']
    grain = nt.add(nt.mul(g1, 0.72), nt.mul(g2, 0.28))
    base = nt.mix(nt.sstep(grain, 0.28, 0.76), (0.165, 0.096, 0.044), (0.415, 0.262, 0.125))
    base = nt.cmul(base, nt.mrange(prx, 0.0, 1.0, 0.72, 1.22))
    base = nt.mix(nt.mul(nt.sstep(pry, 0.55, 1.0), 0.28), base, (0.20, 0.175, 0.140))
    base = nt.cmul(base, nt.mrange(sfa, 0.0, 0.14, 0.54, 1.0))
    base = nt.cmul(base, nt.mrange(butt, 0.0, 1.0, 0.26, 1.0))
    # trenails (wooden pegs) on every frame line
    tx = nt.mul(nt.sub(nt.math('FRACT', nt.div(nt.add(x, 0.375), 0.75)), 0.5), 0.75)
    tz = nt.mul(nt.sub(sfa, 0.5), 0.096)
    td = nt.math('SQRT', nt.add(nt.mul(tx, tx), nt.mul(tz, tz)))
    peg = nt.sub(1.0, nt.sstep(td, 0.007, 0.012))
    base = nt.mix(nt.mul(peg, 0.75), base, (0.065, 0.040, 0.020))
    # rain / grime streaks running down, stronger toward the bottom
    stv = nt.noise(nt.vec('MULTIPLY', P, (3.0, 3.0, 0.15)), 2.0, 5.0, 0.62).outputs['Fac']
    st = nt.mul(nt.sstep(stv, 0.52, 0.82), nt.mrange(z, 0.5, 2.1, 0.42, 0.18))
    base = nt.cmul(base, nt.sub(1.0, st))
    rough = nt.add(0.70, nt.mul(nt.sub(grain, 0.5), 0.16))
    spec = 0.42
    # pitch (bitumen): dark glossy, irregular hand-brushed upper edge with smears
    pn = nt.noise(nt.vec('MULTIPLY', P, (0.55, 0.55, 0.55)), 1.0, 4.0, 0.6).outputs['Fac']
    pn2 = nt.noise(nt.vec('MULTIPLY', P, (5.0, 5.0, 1.0)), 1.0, 3.0, 0.55).outputs['Fac']
    edge_z = nt.add(0.80, nt.add(nt.mul(nt.sub(pn, 0.5), 0.34), nt.mul(nt.sub(pn2, 0.5), 0.14)))
    pm = nt.sub(1.0, nt.mrange(z, nt.sub(edge_z, 0.012), nt.add(edge_z, 0.012), interp='SMOOTHSTEP'))
    smear = nt.mul(nt.sub(1.0, nt.mrange(z, edge_z, nt.add(edge_z, 0.22))), nt.sstep(pn2, 0.58, 0.72))
    pm = nt.mx(pm, nt.mul(smear, 0.85))
    pitch = nt.mix(nt.sstep(pn2, 0.3, 0.8), (0.007, 0.0055, 0.004), (0.030, 0.019, 0.010))
    base = nt.mix(pm, base, pitch)
    rough = nt.mixf(pm, rough, nt.add(0.14, nt.mul(pn2, 0.16)))
    # moss, tide-mark stains and mud splash near the keel
    low = nt.sub(1.0, nt.sstep(z, 0.05, 0.55))
    mq = nt.noise(P, 2.2, 4.0, 0.62).outputs['Fac']
    moss = nt.mul(low, nt.sstep(nt.add(mq, nt.mul(nt.sub(low, 0.5), 0.35)), 0.50, 0.64))
    base = nt.mix(nt.mul(moss, 0.9), base, nt.mix(mq, (0.020, 0.034, 0.010), (0.045, 0.060, 0.018)))
    rough = nt.mixf(moss, rough, 0.88)
    tq = nt.noise(nt.vec('MULTIPLY', P, (1.2, 1.2, 9.0)), 1.0, 3.0, 0.5).outputs['Fac']
    tide = nt.mul(nt.sub(1.0, nt.sstep(nt.math('ABSOLUTE', nt.sub(z, nt.add(0.36, nt.mul(nt.sub(pn, 0.5), 0.12)))),
                                      0.0, 0.07)), nt.sstep(tq, 0.42, 0.62))
    base = nt.mix(nt.mul(tide, 0.55), base, (0.105, 0.098, 0.085))
    rough = nt.mixf(nt.mul(tide, 0.6), rough, 0.8)
    mud = nt.mul(nt.sub(1.0, nt.sstep(z, 0.04, 0.22)), nt.sstep(pn2, 0.35, 0.6))
    base = nt.mix(nt.mul(mud, 0.8), base, (0.050, 0.036, 0.024))
    rough = nt.mixf(mud, rough, 0.9)
    aon = nt.new('ShaderNodeAmbientOcclusion')
    nt.put(aon.inputs['Distance'], 0.3)
    base = nt.cmul(base, nt.mrange(aon.outputs['AO'], 0.0, 1.0, 0.48, 1.0))
    if wet:
        rough = nt.mul(rough, 1.0 - 0.6 * wet)
        base = nt.cmul(base, 1.0 - 0.32 * wet)
    height = nt.add(nt.mul(butt, 0.5), nt.add(nt.mul(grain, 0.22), nt.mul(peg, -0.25)))
    height = nt.add(height, nt.mul(nt.mul(pm, pn2), 0.25))
    b = nt.bsdf(Base_Color=base, Roughness=rough, Normal=nt.bump(height, 0.34, 0.02), Specular_IOR_Level=spec)
    return finish(m, nt, b)


def mat_roof(name, wet=0.0):
    """Hand-split wooden shingles: per-shingle colour, gaps, weathering, moss on the butts, lichen."""
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    x, y, z = nt.sep(P)
    ca = nt.new('ShaderNodeAttribute', attribute_name='course').outputs['Fac']
    sfa = nt.new('ShaderNodeAttribute', attribute_name='sfrac').outputs['Fac']
    c = nt.math('FLOOR', nt.add(ca, 0.5))
    SW = 0.26
    stag = nt.white(nt.comb(c, 1.7, 9.2)).outputs['Value']
    s2 = nt.add(nt.div(nt.add(x, nt.mul(nt.white(nt.comb(c, 4.4, 0.3)).outputs['Value'], 0.4)), SW), stag)
    j = nt.math('FLOOR', s2)
    fs = nt.sub(s2, j)
    pr = nt.white(nt.comb(c, j, 2.2)).outputs['Color']
    prx, pry, prz = nt.sep(pr)
    gap = nt.sstep(nt.mn(fs, nt.sub(1.0, fs)), 0.0, 0.05)
    grain = nt.noise(nt.vec('ADD', nt.vec('MULTIPLY', P, (14.0, 0.6, 14.0)), nt.vec('SCALE', pr, scale=11.0)),
                     2.0, 5.0, 0.6).outputs['Fac']
    base = nt.mix(nt.sstep(grain, 0.3, 0.75), (0.095, 0.068, 0.042), (0.245, 0.175, 0.105))
    base = nt.cmul(base, nt.mrange(prx, 0.0, 1.0, 0.68, 1.25))
    base = nt.mix(nt.mul(pry, 0.45), base, (0.185, 0.168, 0.142))
    base = nt.cmul(base, nt.mrange(gap, 0.0, 1.0, 0.20, 1.0))
    base = nt.cmul(base, nt.mrange(sfa, 0.0, 1.0, 0.60, 1.0))
    mq = nt.noise(P, 1.1, 4.0, 0.6).outputs['Fac']
    moss = nt.mul(nt.sstep(nt.add(mq, nt.mul(sfa, 0.25)), 0.58, 0.74), nt.mrange(prz, 0.0, 1.0, 0.4, 1.0))
    base = nt.mix(moss, base, nt.mix(mq, (0.025, 0.042, 0.012), (0.060, 0.075, 0.024)))
    lich = nt.sub(1.0, nt.sstep(nt.voronoi(P, 9.0).outputs['Distance'], 0.05, 0.12))
    lich = nt.mul(lich, nt.sstep(nt.noise(P, 0.7, 2.0).outputs['Fac'], 0.5, 0.65))
    base = nt.mix(nt.mul(lich, 0.65), base, (0.26, 0.24, 0.18))
    aon = nt.new('ShaderNodeAmbientOcclusion')
    nt.put(aon.inputs['Distance'], 0.25)
    base = nt.cmul(base, nt.mrange(aon.outputs['AO'], 0.0, 1.0, 0.48, 1.0))
    rough = nt.mixf(moss, 0.74, 0.9)
    if wet:
        rough = nt.mul(rough, 1.0 - 0.6 * wet)
        base = nt.cmul(base, 1.0 - 0.32 * wet)
    height = nt.add(nt.mul(gap, 0.6), nt.mul(grain, 0.3))
    b = nt.bsdf(Base_Color=base, Roughness=rough, Normal=nt.bump(height, 0.4, 0.02), Specular_IOR_Level=0.4)
    return finish(m, nt, b)


def mat_pole(name, colA=(0.11, 0.075, 0.042), colB=(0.26, 0.19, 0.11)):
    """Rough, freshly cut timber (scaffold poles, ramp): grain + bark remnants."""
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    n1 = nt.noise(nt.vec('MULTIPLY', P, (6.0, 6.0, 6.0)), 1.5, 5.0, 0.6, 0.8).outputs['Fac']
    n2 = nt.noise(P, 0.9, 3.0, 0.5).outputs['Fac']
    col = nt.mix(nt.sstep(n1, 0.3, 0.75), colA, colB)
    bark = nt.sstep(nt.noise(P, 4.0, 3.0, 0.6).outputs['Fac'], 0.6, 0.7)
    col = nt.mix(bark, col, (0.045, 0.034, 0.024))
    col = nt.cmul(col, nt.mrange(n2, 0.0, 1.0, 0.72, 1.15))
    aon = nt.new('ShaderNodeAmbientOcclusion')
    nt.put(aon.inputs['Distance'], 0.2)
    col = nt.cmul(col, nt.mrange(aon.outputs['AO'], 0.0, 1.0, 0.4, 1.0))
    b = nt.bsdf(Base_Color=col, Roughness=0.8, Normal=nt.bump(n1, 0.3, 0.02), Specular_IOR_Level=0.3)
    return finish(m, nt, b)


def mat_log(name, wet=0.0):
    """Bark on the log sides (material 0) and end grain with growth rings (material 1, needs the
    'lc' cap-centre and 'lr' radius attributes)."""
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    pos = nt.geo().outputs['Position']
    lc = nt.new('ShaderNodeAttribute', attribute_name='lc').outputs['Vector']
    lr = nt.new('ShaderNodeAttribute', attribute_name='lr').outputs['Fac']
    cap = nt.new('ShaderNodeAttribute', attribute_name='cap').outputs['Fac']
    d = nt.div(nt.vmath('LENGTH', nt.vec('SUBTRACT', pos, lc)).outputs['Value'], nt.mx(lr, 0.01))
    wob = nt.noise(pos, 6.0, 2.0, 0.5).outputs['Fac']
    rings = nt.math('SINE', nt.add(nt.mul(d, 70.0), nt.mul(wob, 5.0)))
    endc = nt.mix(nt.mul(nt.add(rings, 1.0), 0.5), (0.16, 0.105, 0.055), (0.28, 0.19, 0.105))
    endc = nt.mix(nt.sstep(d, 0.86, 0.94), endc, (0.045, 0.032, 0.020))
    crack = nt.sub(1.0, nt.sstep(nt.voronoi(pos, 18.0, 'DISTANCE_TO_EDGE').outputs['Distance'], 0.0, 0.03))
    endc = nt.cmul(endc, nt.sub(1.0, nt.mul(nt.mul(crack, 0.6), nt.sstep(d, 0.2, 0.8))))
    bn = nt.noise(nt.vec('MULTIPLY', P, (9.0, 9.0, 9.0)), 2.0, 6.0, 0.7, 0.6).outputs['Fac']
    barkc = nt.mix(nt.sstep(bn, 0.35, 0.7), (0.024, 0.018, 0.013), (0.085, 0.064, 0.044))
    col = nt.mix(cap, barkc, endc)
    aon = nt.new('ShaderNodeAmbientOcclusion')
    nt.put(aon.inputs['Distance'], 0.25)
    col = nt.cmul(col, nt.mrange(aon.outputs['AO'], 0.0, 1.0, 0.3, 1.0))
    if wet:
        col = nt.cmul(col, 0.55)
    b = nt.bsdf(Base_Color=col, Roughness=0.45 if wet else 0.85,
                Normal=nt.bump(nt.mixf(cap, bn, nt.mul(rings, 0.2)), 0.5, 0.02), Specular_IOR_Level=0.3)
    return finish(m, nt, b)


def mat_hide(name, colA, colB, spots=None, scale=12.0):
    """Animal hide: two-tone noise, optional giraffe-style patches."""
    m, nt = new_mat(name)
    P = nt.tc().outputs['Object']
    n = nt.noise(P, scale, 3.0, 0.5).outputs['Fac']
    col = nt.mix(nt.sstep(n, 0.3, 0.7), colA, colB)
    if spots is not None:
        v = nt.voronoi(P, 22.0, 'DISTANCE_TO_EDGE').outputs['Distance']
        col = nt.mix(nt.sstep(v, 0.02, 0.06), spots, col)
    b = nt.bsdf(Base_Color=col, Roughness=0.8, Specular_IOR_Level=0.3, Sheen_Weight=0.3)
    return finish(m, nt, b)


def mat_volume(name, density, color=(1, 1, 1), aniso=0.4, mist_H=None, z0=0.0, noise_amt=0.0, nscale=0.04):
    m, nt = new_mat(name)
    dens = nt.value(density, 'density')
    d = dens
    if mist_H is not None or noise_amt:
        P = nt.tc().outputs['Object']
        if mist_H is not None:
            _, _, z = nt.sep(P)
            d = nt.mul(d, nt.math('EXPONENT', nt.mul(nt.mx(nt.sub(z, z0), 0.0), -1.0 / mist_H)))
        if noise_amt:
            mp = nt.new('ShaderNodeMapping')
            mp.name = 'vol_map'
            nt.put(mp.inputs['Vector'], P)
            n = nt.noise(mp.outputs[0], nscale, 4.0, 0.55).outputs['Fac']
            d = nt.mul(d, nt.mrange(n, 0.34, 0.72, max(0.0, 1.0 - noise_amt), 1.0 + noise_amt))
    v = nt.new('ShaderNodeVolumePrincipled')
    nt.put(v.inputs['Color'], color)
    nt.put(v.inputs['Density'], d)
    nt.put(v.inputs['Anisotropy'], aniso)
    return finish(m, nt, None, volume=v.outputs[0])


def add_volume_box(name, lo, hi, mat):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    mb = MB()
    mb.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
    ob = mb.build(name, [mat])
    ob.visible_shadow = False
    return ob


# =============================================================================
# The ark (local space: X = length, Y = width, Z = up, origin under the keel)
# =============================================================================
L, BW, HH = 30.0, 5.0, 2.0          # 300 : 50 : 30 cubits  (hull + cabin + roof ~ 3.55)
CAB_Y, CAB_Z0, CAB_Z1 = 1.9, 1.95, 2.85
ROOF_Y, RIDGE_Z = 2.52, 3.56
WIN_XS = [-11.2 + 1.6 * k for k in range(15)]
WIN_Z, WIN_W, WIN_H = 2.43, 0.42, 0.32
WET = {2: 0.75, 3: 0.95}.get(SHOT, 0.0)


def hull_profile(x):
    t = abs(x) / (L / 2)
    zb = 1.5 * ((t - 0.70) / 0.30) ** 2 if t > 0.70 else 0.0
    zd = HH + 0.55 * ((t - 0.6) / 0.4) ** 2 if t > 0.6 else HH
    hw = BW / 2 * (1 - 0.72 * ((t - 0.70) / 0.30) ** 2) if t > 0.70 else BW / 2
    return zb, zd, hw


def hull_side_pt(x, u):
    """Point (y, z) on the +Y side profile from bilge start (u=0) to deck edge (u=1)."""
    zb, zd, hw = hull_profile(x)
    r = min(0.55, (zd - zb) * 0.4, hw * 0.6)
    if u <= 0.32:
        t = u / 0.32
        a = -math.pi / 2 + t * (math.pi / 2)
        return hw - r + r * math.cos(a), zb + r + r * math.sin(a)
    s = (u - 0.32) / 0.68
    return hw * (1.0 + 0.04 * s), zb + r + s * (zd - zb - r)


def side_y(x, z):
    zb, zd, hw = hull_profile(x)
    r = min(0.55, (zd - zb) * 0.4, hw * 0.6)
    if z < zb + r and r > 1e-4:
        sin_a = clamp((z - zb - r) / r, -1.0, 0.0)
        return hw - r + r * math.sqrt(max(0.0, 1.0 - sin_a * sin_a))
    s = clamp((z - zb - r) / max(zd - zb - r, 1e-3))
    return hw * (1 + 0.04 * s)


def _sweep_rail(pts, hw, hh, mat_idx=0):
    """Sweep a rectangular timber band along closed or open 3D curve pts (open if closed=False)."""
    mb = MB()
    m_ = len(pts)
    vv = []
    for i, p in enumerate(pts):
        tng = pts[(i + 1) % m_] - pts[i - 1]
        tng.z = 0
        if tng.length < 1e-5:
            tng = Vector((1, 0, 0))
        tng.normalize()
        side = tng.cross(Vector((0, 0, 1))).normalized()
        for (a, b) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vv.append(p + side * (a * hw) + Vector((0, 0, b * hh)))
    ff = []
    for i in range(m_):
        i2 = (i + 1) % m_
        for k in range(4):
            k2 = (k + 1) % 4
            ff.append((i * 4 + k, i * 4 + k2, i2 * 4 + k2, i2 * 4 + k))
    mb.add(vv, ff, mat_idx)
    return mb


def build_ark(door_open=False):
    root = link(bpy.data.objects.new("Ark", None))
    m_hull = mat_hull("HullWood", wet=WET)
    m_deck = mat_wood("DeckWood", (0, 1, 0), (1, 0, 0), 0.16, 2.6, (0.18, 0.12, 0.062), (0.36, 0.25, 0.135),
                      rough=0.70, wet=WET, dirt=0.38, ao=0.35, grey=0.22, streak=0.18)
    m_cab = mat_wood("CabinWood", (0, 0, 1), (1, 0, 0), 0.14, 2.2, (0.18, 0.115, 0.056), (0.40, 0.265, 0.138),
                     rough=0.68, seam_w=0.011, wet=WET, dirt=0.32, bump=0.45, ao=0.35, grey=0.18, streak=0.22)
    m_roof = mat_roof("RoofWood", wet=WET)
    m_beam = mat_wood("BeamWood", (0, 0, 1), (1, 0, 0), 0.45, 5.0, (0.095, 0.060, 0.030), (0.22, 0.145, 0.075),
                      rough=0.72, wet=WET, dirt=0.48, bump=0.45, seam_w=0.005, ao=0.35, grey=0.20, streak=0.22,
                      moss=0.20)
    m_door = mat_wood("DoorWood", (1, 0, 0), (0, 0, 1), 0.18, 1.8, (0.14, 0.088, 0.045), (0.31, 0.205, 0.105),
                      rough=0.70, wet=WET, dirt=0.34, bump=0.45, ao=0.35, grey=0.16, streak=0.22)
    m_iron = mat_simple("Iron", (0.018, 0.018, 0.020), rough=0.48)
    m_dark = mat_simple("WindowDark", (0.006, 0.005, 0.004), rough=0.95)

    # --- 1. Physical clinker-planked hull (22 overlapping strakes per side) ---
    N = 91
    N_STR = 22
    xs = [-L / 2 + L * i / (N - 1) for i in range(N)]
    verts, faces, mats = [], [], []
    strake_v, sfrac_v = [], []

    def add_v(co, st, sf):
        verts.append(co)
        strake_v.append(float(st))
        sfrac_v.append(float(sf))
        return len(verts) - 1

    # Inner dark backing shell / keel bottom & flat deck so zero light leaks through seams
    for i, x in enumerate(xs):
        zb, zd, hw = hull_profile(x)
        yb0, zb0 = hull_side_pt(x, 0.0)
        yt, zt = hull_side_pt(x, 1.0)
        # Bottom keel flat & top deck across width
        if i == 0:
            bot_ring = []
            top_ring = []
        bot_ring.append((add_v((x, -yb0, zb0), 0, 0.0), add_v((x, 0.0, zb), 0, 0.0), add_v((x, yb0, zb0), 0, 0.0)))
        top_ring.append((add_v((x, -yt, zt), N_STR - 1, 1.0), add_v((x, 0.0, zd + 0.04), N_STR - 1, 1.0),
                         add_v((x, yt, zt), N_STR - 1, 1.0)))
    for i in range(N - 1):
        b0, b1 = bot_ring[i], bot_ring[i + 1]
        t0, t1 = top_ring[i], top_ring[i + 1]
        # Bottom faces (normal down)
        faces.append((b0[0], b1[0], b1[1], b0[1])); mats.append(0)
        faces.append((b0[1], b1[1], b1[2], b0[2])); mats.append(0)
        # Deck faces (normal up)
        faces.append((t0[0], t0[1], t1[1], t1[0])); mats.append(1)
        faces.append((t0[1], t0[2], t1[2], t1[1])); mats.append(1)

    # 22 stepped overlapping horizontal strakes on both sides (port & starboard)
    for sgn in (-1, 1):
        for k in range(N_STR):
            u0 = k / N_STR
            u1 = (k + 1) / N_STR
            # Outward clinker lap step at the bottom edge of each strake (1.8-2.4 cm real step)
            lap = 0.022 if k > 0 else 0.0
            row_in, row_bot, row_top = [], [], []
            for x in xs:
                y0, z0 = hull_side_pt(x, u0)
                y1, z1 = hull_side_pt(x, u1)
                # Slightly hand-hewn subtle longitudinal waviness
                wob = 0.004 * math.sin(x * 0.55 + k * 1.7)
                v_in = add_v((x, sgn * max(0.0, y0 - 0.004), z0), k, 0.0)
                v_bot = add_v((x, sgn * (y0 + lap + wob), z0), k, 0.05)
                v_top = add_v((x, sgn * (y1 + wob * 0.5), z1), k, 1.0)
                row_in.append(v_in)
                row_bot.append(v_bot)
                row_top.append(v_top)
            for i in range(N - 1):
                if sgn > 0:
                    if k > 0:
                        faces.append((row_in[i], row_bot[i], row_bot[i + 1], row_in[i + 1])); mats.append(0)
                    faces.append((row_bot[i], row_top[i], row_top[i + 1], row_bot[i + 1])); mats.append(0)
                else:
                    if k > 0:
                        faces.append((row_in[i], row_in[i + 1], row_bot[i + 1], row_bot[i])); mats.append(0)
                    faces.append((row_bot[i], row_bot[i + 1], row_top[i + 1], row_top[i])); mats.append(0)

    # Solid stem / stern end caps
    for end_i, x in ((0, xs[0]), (N - 1, xs[-1])):
        zb, zd, _ = hull_profile(x)
        cap_r = []
        for sgn, rng_u in ((1, np.linspace(0.0, 1.0, 10)), (-1, np.linspace(1.0, 0.0, 10))):
            for u in rng_u:
                yy, zz = hull_side_pt(x, float(u))
                cap_r.append(add_v((x, sgn * yy, zz), int(u * (N_STR - 1)), 0.5))
        if end_i == 0:
            faces.append(tuple(reversed(cap_r)))
        else:
            faces.append(tuple(cap_r))
        mats.append(0)

    me = bpy.data.meshes.new("Hull")
    me.from_pydata(verts, [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m_hull)
    me.materials.append(m_deck)
    if len(mats) == len(me.polygons):
        me.polygons.foreach_set("material_index", mats)
    # Sharp shading across clinker steps so every plank seam catches sunlight & shadow cleanly
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(28))
    sa_st = me.attributes.new("strake", 'FLOAT', 'POINT')
    sa_st.data.foreach_set("value", strake_v)
    sa_sf = me.attributes.new("sfrac", 'FLOAT', 'POINT')
    sa_sf.data.foreach_set("value", sfrac_v)
    hull_ob = link(bpy.data.objects.new("Hull", me))
    hull_ob.parent = root

    # --- 2. Upper 3rd-deck cabin with recessed row of windows under roof ---
    mb = MB()
    mb.box((0, 0, (CAB_Z0 + CAB_Z1) / 2), (25.0, 2 * CAB_Y, CAB_Z1 - CAB_Z0))
    cabin = mb.build("Cabin", [m_cab], parent=root)
    mb = MB()
    for x in WIN_XS:
        for sgn in (-1, 1):
            mb.box((x, sgn * (CAB_Y - 0.08), WIN_Z), (WIN_W, 0.85, WIN_H))
    cutter = mb.build("WindowCutter", [m_dark], parent=root)
    cutter.hide_render = True
    cutter.display_type = 'WIRE'
    bo = cabin.modifiers.new("Windows", 'BOOLEAN')
    bo.operation = 'DIFFERENCE'
    bo.object = cutter
    sset(bo, 'solver', 'EXACT')
    sset(bo, 'material_mode', 'TRANSFER')
    dg = bpy.context.evaluated_depsgraph_get()
    newme = bpy.data.meshes.new_from_object(cabin.evaluated_get(dg))
    cabin.modifiers.clear()
    cabin.data = newme
    bpy.data.objects.remove(cutter)

    # --- 3. Thick shingled roof with real overhang, stepped courses & fascia ---
    slope = math.atan2(RIDGE_Z - CAB_Z1, ROOF_Y)
    run = math.hypot(ROOF_Y, RIDGE_Z - CAB_Z1)
    roof_len = 26.8
    # Structural roof slab (0.14m thick) + fascia eaves boards (m_beam)
    mb = MB()
    for sgn in (-1, 1):
        c = Vector((0, sgn * ROOF_Y / 2, (CAB_Z1 + RIDGE_Z) / 2 + 0.02))
        mb.box(c, (roof_len, run + 0.14, 0.14), rot=Quaternion((1, 0, 0), -sgn * slope))
        # Thick eaves fascia board along bottom edge of roof overhang
        mb.box((0, sgn * (ROOF_Y + 0.04), CAB_Z1 - 0.01), (roof_len + 0.08, 0.08, 0.16))
        # Exposed rafter tails every 0.80m under the generous overhang
        for rx in np.linspace(-13.1, 13.1, 34):
            mb.box((float(rx), sgn * (CAB_Y + 0.30), CAB_Z1 + 0.03), (0.075, 0.68, 0.095),
                   rot=Quaternion((1, 0, 0), -sgn * slope))
    # Heavy gable bargeboards and triangular gable trusses at both ends
    for sx in (-13.32, 13.32):
        for sgn in (-1, 1):
            c = Vector((sx, sgn * ROOF_Y / 2, (CAB_Z1 + RIDGE_Z) / 2 + 0.02))
            mb.box(c, (0.11, run + 0.20, 0.20), rot=Quaternion((1, 0, 0), -sgn * slope))
        # Gable king-post and tie beam
        mb.box((sx * 0.94, 0.0, CAB_Z1 + 0.02), (0.14, 2 * CAB_Y + 0.2, 0.14))
        mb.box((sx * 0.94, 0.0, (CAB_Z1 + RIDGE_Z) / 2), (0.14, 0.14, RIDGE_Z - CAB_Z1))
    mb.build("RoofStructure", [m_beam], parent=root)

    # Physical 14 overlapping shingle courses per roof slope (with 'course' & 'sfrac' attributes)
    N_CRS = 14
    rverts, rfaces, r_crs, r_sf = [], [], [], []
    rx0, rx1 = -roof_len / 2 - 0.04, roof_len / 2 + 0.04
    nx_sh = 28
    rxs = np.linspace(rx0, rx1, nx_sh)
    for sgn in (-1, 1):
        # Unit tangent up the slope & outward normal
        up_s = Vector((0.0, -sgn * ROOF_Y, RIDGE_Z - CAB_Z1)).normalized()
        nrm_s = Vector((0.0, sgn * (RIDGE_Z - CAB_Z1), ROOF_Y)).normalized()
        eave = Vector((0.0, sgn * (ROOF_Y + 0.04), CAB_Z1 + 0.02)) + nrm_s * 0.075
        for c_i in range(N_CRS):
            t0 = c_i / N_CRS
            t1 = (c_i + 1) / N_CRS
            p_bot = eave + up_s * (t0 * (run + 0.08)) + nrm_s * 0.028
            p_in = eave + up_s * (t0 * (run + 0.08))
            p_top = eave + up_s * (t1 * (run + 0.08)) + nrm_s * 0.004
            ri_row, rb_row, rt_row = [], [], []
            for xv in rxs:
                # Subtle hand-split organic sag along roof length
                sag = -0.008 * math.sin(float(xv) * 0.42 + c_i * 0.9)
                for lst, pt, sf in ((ri_row, p_in, 0.0), (rb_row, p_bot, 0.06), (rt_row, p_top, 1.0)):
                    rverts.append((float(xv), pt.y, pt.z + sag))
                    r_crs.append(float(c_i))
                    r_sf.append(sf)
                    lst.append(len(rverts) - 1)
            for ix in range(nx_sh - 1):
                if sgn > 0:
                    rfaces.append((ri_row[ix], rb_row[ix], rb_row[ix + 1], ri_row[ix + 1]))
                    rfaces.append((rb_row[ix], rt_row[ix], rt_row[ix + 1], rb_row[ix + 1]))
                else:
                    rfaces.append((ri_row[ix], ri_row[ix + 1], rb_row[ix + 1], rb_row[ix]))
                    rfaces.append((rb_row[ix], rb_row[ix + 1], rt_row[ix + 1], rt_row[ix]))
    rme = bpy.data.meshes.new("RoofShingles")
    rme.from_pydata(rverts, [], rfaces)
    rme.validate()
    rme.materials.append(m_roof)
    rme.polygons.foreach_set("use_smooth", [False] * len(rme.polygons))
    ra_c = rme.attributes.new("course", 'FLOAT', 'POINT')
    ra_c.data.foreach_set("value", r_crs)
    ra_s = rme.attributes.new("sfrac", 'FLOAT', 'POINT')
    ra_s.data.foreach_set("value", r_sf)
    rob = link(bpy.data.objects.new("RoofShingles", rme))
    rob.parent = root

    # Gables closing both cabin ends
    mb = MB()
    for sx in (-12.5, 12.5):
        th = 0.12
        pts = []
        for dx in (-th / 2, th / 2):
            pts += [(sx + dx, -CAB_Y, CAB_Z1), (sx + dx, CAB_Y, CAB_Z1),
                    (sx + dx, 0.0, RIDGE_Z - 0.02)]
        mb.add(pts, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], 0)
    mb.build("Gables", [m_cab], parent=root)

    # --- 4. Heavy beams, stem/stern posts, 3-deck beam tenons, window frames & corbels ---
    mb = MB()
    # Heavy ridge cap beam
    mb.box((0, 0, RIDGE_Z + 0.11), (roof_len + 0.25, 0.24, 0.20))
    mb.box((0, 0, RIDGE_Z + 0.21), (roof_len + 0.32, 0.30, 0.06))

    # Window frames, exact Shot 5 sill (z_top = 2.265, y = -1.97), pilasters, mullions & corbels
    for x in WIN_XS:
        for sgn in (-1, 1):
            y = sgn * (CAB_Y + 0.03)
            mb.box((x, y, WIN_Z + WIN_H / 2 + 0.035), (WIN_W + 0.18, 0.08, 0.075))
            mb.box((x - WIN_W / 2 - 0.035, y, WIN_Z), (0.07, 0.08, WIN_H + 0.10))
            mb.box((x + WIN_W / 2 + 0.035, y, WIN_Z), (0.07, 0.08, WIN_H + 0.10))
            # Preserve exact sill top z=2.265 at y=-(CAB_Y+0.07)=-1.97 for Shot 5 dove!
            mb.box((x, sgn * (CAB_Y + 0.07), WIN_Z - WIN_H / 2 - 0.03), (WIN_W + 0.24, 0.15, 0.05))
            # Subtle vertical wooden window mullion inside non-center windows (leave x=0 open for dove!)
            if abs(x) > 0.1:
                mb.box((x, sgn * (CAB_Y - 0.03), WIN_Z), (0.035, 0.035, WIN_H))
        # Structural timber pilasters & eaves corbels between window bays
        px = x + 0.8
        if px < 12.2:
            for sgn in (-1, 1):
                mb.box((px, sgn * (CAB_Y + 0.025), (CAB_Z0 + CAB_Z1) / 2), (0.11, 0.09, CAB_Z1 - CAB_Z0 + 0.02))
                mb.box((px, sgn * (CAB_Y + 0.14), CAB_Z1 - 0.12), (0.09, 0.24, 0.14),
                       rot=Quaternion((1, 0, 0), sgn * math.radians(-26)))
    # Horizontal cabin stringer beams (sill band + frieze band under eaves)
    for sgn in (-1, 1):
        mb.box((0, sgn * (CAB_Y + 0.02), CAB_Z0 + 0.08), (25.15, 0.08, 0.12))
        mb.box((0, sgn * (CAB_Y + 0.025), CAB_Z1 - 0.04), (25.15, 0.09, 0.10))
    # Corner posts
    for x in (-12.45, 12.45):
        for sgn in (-1, 1):
            mb.box((x, sgn * (CAB_Y - 0.01), (CAB_Z0 + CAB_Z1) / 2), (0.18, 0.18, CAB_Z1 - CAB_Z0 + 0.04))

    # Slender external hull fenders/skids (not chunky toy blocks!) + protruding 3-deck beam ends
    for x in [-10.5 + 1.5 * k for k in range(15)]:
        if -7.7 < x < -4.7:
            continue
        for sgn in (-1, 1):
            z0, z1 = 0.42, HH - 0.08
            y = sgn * (side_y(x, (z0 + z1) / 2) + 0.028)
            mb.box((x, y, (z0 + z1) / 2), (0.085, 0.048, z1 - z0))
    # Protruding square deck-beam ends along lower (z=0.72) & middle (z=1.38) deck wales for real scale
    for x in np.linspace(-11.0, 11.0, 23):
        xf = float(x)
        if -7.7 < xf < -4.7:
            continue
        for zd_b in (0.72, 1.38):
            for sgn in (-1, 1):
                yb = side_y(xf, zd_b) + 0.055
                mb.box((xf, sgn * yb, zd_b), (0.075, 0.075, 0.075))

    # Heavy curved laminated Stempost (bow +X) & Sternpost (-X) + keel timber
    for sx in (-1, 1):
        for k in range(8):
            t0 = k / 8.0
            t1 = (k + 1) / 8.0
            x0 = sx * lerp(10.6, 15.15, t0)
            x1 = sx * lerp(10.6, 15.15, t1)
            zb0, zd0, _ = hull_profile(clamp(x0, -L / 2, L / 2))
            zb1, zd1, _ = hull_profile(clamp(x1, -L / 2, L / 2))
            p0 = Vector((x0, 0.0, zb0 - 0.05))
            p1 = Vector((x1, 0.0, zb1 - 0.05))
            mid = (p0 + p1) * 0.5
            seg_l = (p1 - p0).length + 0.06
            ang = math.atan2(p1.z - p0.z, abs(p1.x - p0.x))
            mb.box(mid, (seg_l, 0.24, 0.22), rot=Quaternion((0, 1, 0), -sx * ang))
        # Upright monumental prow/stern horn timber rising slightly above the gunwale
        _, zd_end, _ = hull_profile(sx * (L / 2 - 0.05))
        mb.box((sx * (L / 2 + 0.06), 0.0, zd_end - 0.25), (0.28, 0.24, 1.25),
               rot=Quaternion((0, 1, 0), sx * math.radians(14)))
    # Exposed foredeck & poopdeck rail stanchions
    for sx in (-1, 1):
        for xf in (sx * 13.0, sx * 13.8, sx * 14.5):
            _, zd, _ = hull_profile(xf)
            for sgn in (-1, 1):
                yy = side_y(xf, zd) - 0.06
                mb.box((xf, sgn * yy, zd + 0.16), (0.065, 0.065, 0.34))
    mb.build("Beams", [m_beam], parent=root)

    # --- 5. Three heavy horizontal hull wales (marking the 3 decks!) ---
    mb_wales = MB()
    for (z_rel, hw_w, hh_w, x_lim) in ((0.72, 0.045, 0.065, 11.8), (1.38, 0.045, 0.065, 13.4)):
        for sgn in (-1, 1):
            n_w = 50
            wpts = []
            for i in range(n_w):
                x = -x_lim + 2 * x_lim * i / (n_w - 1)
                zb, zd, _ = hull_profile(x)
                zw = max(zb + 0.25, z_rel + max(0.0, zd - HH) * 0.55)
                wpts.append(Vector((x, sgn * (side_y(x, zw) + 0.032), zw)))
            for i in range(n_w - 1):
                p0, p1 = wpts[i], wpts[i + 1]
                mid = (p0 + p1) * 0.5
                if sgn < 0 and -7.6 < mid.x < -4.8 and z_rel > 0.7:
                    continue
                d = p1 - p0
                q = d.normalized().to_track_quat('X', 'Z')
                mb_wales.box(mid, (d.length + 0.04, hw_w * 2, hh_w * 2), rot=q)
    mb_wales.build("Wales", [m_beam], parent=root)

    # Continuous deck-edge rub rail all the way around
    pts = []
    n = 90
    for i in range(n):
        x = -L / 2 + 0.05 + (L - 0.1) * i / (n - 1)
        _, zd, _ = hull_profile(x)
        pts.append(Vector((x, -(side_y(x, zd) + 0.055), zd - 0.08)))
    pts += [Vector((p.x, -p.y, p.z)) for p in reversed(pts)]
    _sweep_rail(pts, 0.06, 0.08).build("Rail", [m_beam], smooth=True, sharp=50, parent=root)

    # --- 6. Massive side door (on the -Y side; open in Shot 1, shut tight in Shots 2-6) ---
    mb = MB()
    dx0, dz0, dz1, dw = -6.2, 0.78, 1.92, 2.4
    dh = dz1 - dz0
    ydoor = -(side_y(dx0, (dz0 + dz1) / 2) + 0.035)
    # Dark interior doorway backing cavity
    mb.box((dx0, ydoor + 0.04, (dz0 + dz1) / 2), (dw - 0.04, 0.10, dh - 0.02), 3)
    # Heavy doorframe: lintel, sill, side jambs, corbels
    mb.box((dx0, ydoor - 0.04, dz1 + 0.08), (dw + 0.42, 0.16, 0.16), 1)
    mb.box((dx0, ydoor - 0.04, dz0 - 0.06), (dw + 0.38, 0.18, 0.12), 1)
    for sx in (-1, 1):
        mb.box((dx0 + sx * (dw / 2 + 0.09), ydoor - 0.04, (dz0 + dz1) / 2), (0.18, 0.16, dh + 0.28), 1)
        # Double heavy planked door leaves
        lw = dw / 2 - 0.02
        hinge = Vector((dx0 + sx * (dw / 2), ydoor - 0.02, (dz0 + dz1) / 2))
        if door_open:
            ang = sx * math.radians(-118)
        else:
            ang = 0.0
        q_leaf = Quaternion((0, 0, 1), ang)
        lc = hinge + q_leaf @ Vector((-sx * lw / 2, 0.0, 0.0))
        mb.box(lc, (lw, 0.07, dh - 0.04), 0, rot=q_leaf)
        # Horizontal & diagonal timber bracing + dark iron strap hinges on each leaf
        for bz in (-dh * 0.34, 0.0, dh * 0.34):
            bc = hinge + q_leaf @ Vector((-sx * lw / 2, -0.045, bz))
            mb.box(bc, (lw - 0.08, 0.035, 0.075), 1, rot=q_leaf)
        for hz in (-dh * 0.30, dh * 0.30):
            hc = hinge + q_leaf @ Vector((-sx * lw * 0.36, -0.065, hz))
            mb.box(hc, (lw * 0.72, 0.018, 0.045), 2, rot=q_leaf)
    mb.build("Door", [m_door, m_beam, m_iron, m_dark], parent=root)
    return root


def _add_log(verts, faces, lcs, lrs, caps, p0, p1, r0, r1=None, seg=10):
    """Append one cut log cylinder with cap-centre ('lc'), radius ('lr') and 'cap' attributes."""
    r1 = r0 if r1 is None else r1
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0).normalized()
    q = ax.to_track_quat('Z', 'Y')
    o = len(verts)
    for (p, rr) in ((p0, r0), (p1, r1)):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append(tuple(p + q @ Vector((math.cos(a) * rr, math.sin(a) * rr, 0))))
            lcs.append(tuple(p))
            lrs.append(float(rr))
            caps.append(0.0)
    for i in range(seg):
        i2 = (i + 1) % seg
        faces.append((o + i, o + i2, o + seg + i2, o + seg + i))
    # Separate cap vertices so end-grain (cap=1.0) has a crisp edge with the bark (cap=0.0)
    for end_idx, (p, rr) in enumerate(((p0, r0), (p1, r1))):
        co = len(verts)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append(tuple(p + q @ Vector((math.cos(a) * rr, math.sin(a) * rr, 0))))
            lcs.append(tuple(p))
            lrs.append(float(rr))
            caps.append(1.0)
        cap_f = tuple(range(co, co + seg))
        faces.append(tuple(reversed(cap_f)) if end_idx == 0 else cap_f)


def _build_animal(kind, mat, scale=1.0):
    """Organic sculpted animal silhouette mesh (rounded ellipsoid torso/head, tapered limbs/neck/trunk)."""
    bm = bmesh.new()
    s = scale

    def ellip(center, radii, rot=None, subdiv=2):
        M = Matrix.Translation(Vector(center) * s)
        if rot is not None:
            M = M @ rot.to_matrix().to_4x4()
        M = M @ Matrix.Diagonal((radii[0] * s, radii[1] * s, radii[2] * s, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0, matrix=M)

    def limb(p0, p1, r0, r1=None, seg=7):
        r1 = r0 if r1 is None else r1
        a, b = Vector(p0) * s, Vector(p1) * s
        d = b - a
        ln = d.length
        if ln < 1e-5:
            return
        q = d.normalized().to_track_quat('Z', 'Y')
        M = Matrix.Translation((a + b) * 0.5) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0 * s, radius2=r1 * s, depth=ln, matrix=M)

    if kind == 'elephant':
        # Rounded heavy torso + sloping rump + domed skull + broad ears + curved segmented trunk + pillar legs
        ellip((0.0, 0.0, 0.44), (0.38, 0.21, 0.22))
        ellip((-0.18, 0.0, 0.40), (0.20, 0.18, 0.18), subdiv=1)
        ellip((0.20, 0.0, 0.47), (0.18, 0.17, 0.18), subdiv=1)
        ellip((0.37, 0.0, 0.50), (0.16, 0.14, 0.16))
        for sy in (-1, 1):
            ellip((0.31, sy * 0.15, 0.52), (0.04, 0.10, 0.14),
                  rot=Quaternion((0, 0, 1), sy * 0.42), subdiv=1)
            # Subtle pale ivory tusks
            limb((0.46, sy * 0.05, 0.42), (0.58, sy * 0.06, 0.36), 0.018, 0.006, seg=5)
        limb((0.46, 0.0, 0.46), (0.54, 0.0, 0.28), 0.064, 0.044, seg=7)
        limb((0.54, 0.0, 0.28), (0.52, 0.0, 0.12), 0.044, 0.026, seg=6)
        limb((0.52, 0.0, 0.12), (0.56, 0.0, 0.09), 0.026, 0.018, seg=5)
        for lx in (-0.21, 0.20):
            for ly in (-0.11, 0.11):
                limb((lx, ly, 0.0), (lx, ly, 0.34), 0.056, 0.066, seg=7)
        limb((-0.34, 0.0, 0.42), (-0.42, 0.0, 0.22), 0.016, 0.010, seg=5)
    elif kind == 'giraffe':
        # Sloping compact rounded torso, graceful long tapered neck, small delicate head + ears, slender legs
        ellip((0.0, 0.0, 0.53), (0.26, 0.11, 0.13), rot=Quaternion((0, 1, 0), -0.22))
        ellip((0.14, 0.0, 0.58), (0.12, 0.09, 0.11), subdiv=1)
        limb((0.16, 0.0, 0.58), (0.35, 0.0, 1.13), 0.072, 0.036, seg=7)
        ellip((0.41, 0.0, 1.14), (0.10, 0.042, 0.048), rot=Quaternion((0, 1, 0), 0.28), subdiv=1)
        for sy in (-1, 1):
            limb((0.36, sy * 0.025, 1.17), (0.34, sy * 0.035, 1.24), 0.010, 0.007, seg=4)
        for lx in (-0.16, 0.15):
            for ly in (-0.062, 0.062):
                limb((lx, ly, 0.0), (lx, ly, 0.47), 0.020, 0.032, seg=6)
        limb((-0.23, 0.0, 0.48), (-0.29, 0.0, 0.26), 0.012, 0.008, seg=4)
    else:
        # Camel: rounded torso, arched smooth hump, graceful low-sweeping S-neck, small head, long legs
        ellip((0.0, 0.0, 0.36), (0.26, 0.11, 0.12))
        ellip((0.02, 0.0, 0.49), (0.14, 0.085, 0.105))
        limb((0.20, 0.0, 0.36), (0.34, 0.0, 0.31), 0.056, 0.044, seg=7)
        limb((0.34, 0.0, 0.31), (0.41, 0.0, 0.55), 0.044, 0.032, seg=7)
        ellip((0.46, 0.0, 0.56), (0.085, 0.040, 0.042), rot=Quaternion((0, 1, 0), 0.12), subdiv=1)
        for lx in (-0.16, 0.16):
            for ly in (-0.065, 0.065):
                limb((lx, ly, 0.0), (lx, ly, 0.30), 0.020, 0.028, seg=6)
        limb((-0.24, 0.0, 0.35), (-0.30, 0.0, 0.20), 0.012, 0.008, seg=4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm("Animal_" + kind, bm, [mat], smooth=True)


def build_ark_props(ark_z=-0.08, with_ramp=True, with_animals=True, wet=0.0):
    """Monumental scale props beside the Ark: 3-tier scaffolding, boarding ramp, cut log piles, walking animals."""
    m_pole = mat_pole("ScaffoldPole", (0.14, 0.095, 0.052), (0.31, 0.225, 0.125))
    m_plank = mat_wood("RampPlank", (1, 0, 0), (0, 1, 0), 0.14, 2.0, (0.16, 0.11, 0.058), (0.35, 0.245, 0.135),
                       rough=0.72, wet=wet, dirt=0.38, ao=0.35, grey=0.18)
    m_log = mat_log("CutLogs", wet=wet)

    # --- 1. Multi-tier wooden scaffolding along the bow/right half of the -Y side ---
    mb = MB()
    sc_xs = [1.0 + 1.85 * k for k in range(7)]    # x = 1.0 .. 12.1
    tiers = [ark_z + 0.90, ark_z + 1.72, ark_z + 2.52]
    y_in_base, y_out_base = -2.72, -3.55
    for idx, x in enumerate(sc_xs):
        y_hull = -side_y(x, 1.4)
        yi = min(y_in_base, y_hull - 0.18)
        yo = yi - 0.82
        z0_i = hill_height(x, yi) - 0.25
        z0_o = hill_height(x, yo) - 0.25
        ztop = tiers[-1] + (0.65 if idx < 6 else 0.15)
        mb.cyl((x, yi, z0_i), (x, yi, ztop), 0.036, 0.028, seg=7)
        mb.cyl((x, yo, z0_o), (x, yo, ztop), 0.036, 0.028, seg=7)
        # Putlogs (cross-ties into hull) on each tier
        for tz in tiers:
            mb.cyl((x, y_hull + 0.08, tz), (x, yo - 0.14, tz), 0.028, 0.026, seg=6)
    # Horizontal ledgers, catwalk planks, waist-high safety rails & diagonal X-bracing
    for i in range(len(sc_xs) - 1):
        x0, x1 = sc_xs[i], sc_xs[i + 1]
        y0i = min(y_in_base, -side_y(x0, 1.4) - 0.18)
        y1i = min(y_in_base, -side_y(x1, 1.4) - 0.18)
        y0o, y1o = y0i - 0.82, y1i - 0.82
        for ti, tz in enumerate(tiers):
            if i == len(sc_xs) - 2 and ti == 2:
                continue
            mb.cyl((x0, y0i, tz - 0.03), (x1, y1i, tz - 0.03), 0.028, seg=6)
            mb.cyl((x0, y0o, tz - 0.03), (x1, y1o, tz - 0.03), 0.028, seg=6)
            # Waist-high outer safety rail (+0.32m above walkway -> instant human-scale cue!)
            mb.cyl((x0, y0o, tz + 0.34), (x1, y1o, tz + 0.34), 0.022, seg=6)
            # Catwalk planks (3 slightly uneven rough boards)
            for p_k in range(3):
                py = lerp(y0i - 0.16, y0o + 0.14, p_k / 2.0)
                xm = 0.5 * (x0 + x1)
                mb.box((xm, py, tz + 0.02), (x1 - x0 + 0.18, 0.20, 0.035), 1)
            # Diagonal X-bracing on outer face every other bay
            if (i + ti) % 2 == 0:
                z_lo = hill_height(x0, y0o) + 0.05 if ti == 0 else tiers[ti - 1]
                mb.cyl((x0, y0o - 0.03, z_lo), (x1, y1o - 0.03, tz), 0.022, seg=5)
                mb.cyl((x1, y1o - 0.03, z_lo), (x0, y0o - 0.03, tz), 0.022, seg=5)
    # Angled wooden ladders on the scaffolding (ground -> tier 1 -> tier 2 -> tier 3)
    for (lx, ly_b, ly_t, lz0, lz1) in (
        (2.1, -4.35, -3.55, hill_height(2.1, -4.35) - 0.05, tiers[0] + 0.25),
        (5.6, -3.55, -3.45, tiers[0], tiers[1] + 0.25),
        (9.2, -3.55, -3.45, tiers[1], tiers[2] + 0.25),
    ):
        for sx in (-0.12, 0.12):
            mb.cyl((lx + sx, ly_b, lz0), (lx + sx, ly_t, lz1), 0.020, seg=5)
        n_rungs = max(4, int((lz1 - lz0) / 0.16))
        for ri in range(1, n_rungs):
            rt = ri / n_rungs
            mb.cyl((lx - 0.12, lerp(ly_b, ly_t, rt), lerp(lz0, lz1, rt)),
                   (lx + 0.12, lerp(ly_b, ly_t, rt), lerp(lz0, lz1, rt)), 0.014, seg=5)
    # Simple A-frame hoist boom at the top of the scaffolding
    mb.cyl((6.5, -3.1, tiers[2]), (6.5, -4.2, tiers[2] + 1.05), 0.032, 0.024, seg=6)
    mb.cyl((6.5, -4.2, tiers[2] + 1.05), (6.5, -4.2, tiers[0] + 0.3), 0.012, seg=5)
    mb.build("Scaffolding", [m_pole, m_plank], smooth=True, sharp=42)

    # --- 2. Long timber boarding ramp to the side door (Shot 1) ---
    ramp_fn = None
    if with_ramp:
        p_top = Vector((-6.2, -2.52, ark_z + 0.76))
        p_bot = Vector((-7.6, -12.6, hill_height(-7.6, -12.6) - 0.04))
        rdir = (p_top - p_bot)
        rlen = rdir.length
        r_fwd = rdir.normalized()
        r_side = r_fwd.cross(Vector((0, 0, 1))).normalized()
        r_up = r_side.cross(r_fwd).normalized()
        q_ramp = Matrix((r_side, r_fwd, r_up)).transposed().to_quaternion()
        rw = 2.05

        def ramp_pos(t):
            return p_bot.lerp(p_top, clamp(t))

        ramp_fn = ramp_pos
        mb = MB()
        # 3 heavy longitudinal stringer beams
        for sy in (-rw * 0.44, 0.0, rw * 0.44):
            c = 0.5 * (p_bot + p_top) + r_side * sy - r_up * 0.07
            mb.box(c, (0.14, rlen, 0.16), 0, rot=q_ramp)
        # Cross-decking planks with small gaps + traction cleats
        n_pl = 46
        for i in range(n_pl):
            t = (i + 0.5) / n_pl
            c = ramp_pos(t) + r_up * 0.02
            mb.box(c, (rw, rlen / n_pl * 0.88, 0.045), 1, rot=q_ramp)
            if i % 3 == 0:
                mb.box(c + r_up * 0.032, (rw - 0.16, 0.04, 0.025), 0, rot=q_ramp)
        # Vertical trestle bents supporting the ramp down into the hill
        for t in (0.22, 0.44, 0.66, 0.86):
            cp = ramp_pos(t)
            for sx in (-rw * 0.44, rw * 0.44):
                pt = cp + r_side * sx
                gz = hill_height(pt.x, pt.y) - 0.25
                if pt.z - gz > 0.12:
                    mb.cyl((pt.x, pt.y, gz), (pt.x, pt.y, pt.z - 0.06), 0.065, 0.055, seg=7)
            pl_l = cp - r_side * (rw * 0.44)
            pl_r = cp + r_side * (rw * 0.44)
            gzm = min(hill_height(pl_l.x, pl_l.y), hill_height(pl_r.x, pl_r.y)) + 0.15
            if cp.z - gzm > 0.35:
                mb.cyl((pl_l.x, pl_l.y, gzm), (pl_r.x, pl_r.y, cp.z - 0.15), 0.035, seg=6)
                mb.cyl((pl_r.x, pl_r.y, gzm), (pl_l.x, pl_l.y, cp.z - 0.15), 0.035, seg=6)
        # Waist-high timber handrails along both sides of the ramp (instant human/animal scale!)
        rh = 0.36
        for sx in (-rw * 0.48, rw * 0.48):
            for t in np.linspace(0.03, 0.97, 9):
                pb = ramp_pos(float(t)) + r_side * sx
                mb.cyl(pb, pb + Vector((0, 0, rh + 0.04)), 0.028, seg=6)
            for hz in (rh * 0.52, rh):
                mb.cyl(p_bot + r_side * sx + Vector((0, 0, hz)),
                       p_top + r_side * sx + Vector((0, 0, hz)), 0.026, seg=6)
        mb.build("Ramp", [m_pole, m_plank], smooth=True, sharp=42)

    # --- 3. Realistic piles of cut logs (with bark + end-grain rings) ---
    lverts, lfaces, lcs, lrs, caps = [], [], [], [], []
    rng = np.random.default_rng(77)
    piles = [
        # (center_x, center_y, yaw_rad, rows_tuple, base_radius, length)
        (-16.0, -5.8, 0.14, (5, 4, 3, 2), 0.095, 2.4),
        (-12.2, -7.8, -0.35, (4, 3, 2), 0.085, 2.0),
        (13.2, -6.2, -0.22, (5, 4, 3), 0.090, 2.3),
    ]
    for (px, py, yaw, rows, r_base, l_len) in piles:
        ca, sa = math.cos(yaw), math.sin(yaw)
        ax_d = Vector((ca, sa, 0.0))
        sd_d = Vector((-sa, ca, 0.0))
        gz = hill_height(px, py)
        for ri, cnt in enumerate(rows):
            for i in range(cnt):
                r_ = r_base * float(rng.uniform(0.84, 1.16))
                ll = l_len * float(rng.uniform(0.85, 1.12))
                off_s = (i - (cnt - 1) / 2.0) * (r_base * 2.10) + float(rng.uniform(-0.02, 0.02))
                off_a = float(rng.uniform(-0.18, 0.18))
                cxy = Vector((px, py, 0.0)) + sd_d * off_s + ax_d * off_a
                z_c = hill_height(cxy.x, cxy.y) + r_base * 0.9 + ri * (r_base * 1.72)
                p0 = Vector((cxy.x, cxy.y, z_c)) - ax_d * (ll * 0.5)
                p1 = Vector((cxy.x, cxy.y, z_c)) + ax_d * (ll * 0.5)
                _add_log(lverts, lfaces, lcs, lrs, caps, p0, p1, r_, r_ * 0.94, seg=9)
    lme = bpy.data.meshes.new("CutLogs")
    lme.from_pydata(lverts, [], lfaces)
    lme.validate()
    bm = bmesh.new()
    bm.from_mesh(lme)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(lme)
    bm.free()
    lme.materials.append(m_log)
    lme.polygons.foreach_set("use_smooth", [True] * len(lme.polygons))
    lme.set_sharp_from_angle(angle=math.radians(40))
    al_c = lme.attributes.new("lc", 'FLOAT_VECTOR', 'POINT')
    al_c.data.foreach_set("vector", [c for p in lcs for c in p])
    al_r = lme.attributes.new("lr", 'FLOAT', 'POINT')
    al_r.data.foreach_set("value", lrs)
    al_cap = lme.attributes.new("cap", 'FLOAT', 'POINT')
    al_cap.data.foreach_set("value", caps)
    link(bpy.data.objects.new("CutLogs", lme))

    # --- 4. Small readable animal pairs walking up the worn dirt path toward the ramp (Shot 1) ---
    animals = []
    if with_animals and ramp_fn is not None:
        m_ele = mat_hide("ElephantHide", (0.13, 0.12, 0.11), (0.24, 0.22, 0.20), scale=9.0)
        m_gir = mat_hide("GiraffeHide", (0.42, 0.26, 0.080), (0.60, 0.42, 0.14), spots=(0.095, 0.048, 0.016), scale=14.0)
        m_cam = mat_hide("CamelHide", (0.30, 0.21, 0.11), (0.48, 0.35, 0.18), scale=12.0)

        # Worn dirt path curving smoothly from foreground-left right to the ramp foot and up to the door
        path_pts = [
            Vector((-15.0, -25.0, 0.0)),
            Vector((-11.2, -19.2, 0.0)),
            Vector((-8.8, -15.4, 0.0)),
            Vector((-7.6, -12.6, 0.0)),   # s = 0.60 -> ramp foot
            Vector((-6.2, -2.52, 0.0)),   # s = 1.00 -> ramp top (door)
        ]

        def sample_path(s, lat=0.0):
            s = clamp(s, 0.0, 0.96)
            if s >= 0.60:
                rt = (s - 0.60) / 0.40
                p0 = ramp_fn(rt)
                p1 = ramp_fn(min(1.0, rt + 0.02))
                fwd = (p1 - p0).normalized()
                side = fwd.cross(Vector((0, 0, 1))).normalized()
                pos = p0 + side * lat + Vector((0, 0, 0.03))
                return pos, fwd
            u = (s / 0.60) * 3.0
            i = min(2, int(u))
            f = u - i
            p0 = path_pts[i].lerp(path_pts[i + 1], f)
            fwd = (path_pts[i + 1] - path_pts[i]).normalized()
            side = fwd.cross(Vector((0, 0, 1))).normalized()
            pos = p0 + side * lat
            pos.z = hill_height(pos.x, pos.y)
            p_ahead = pos + fwd * 0.4
            p_ahead.z = hill_height(p_ahead.x, p_ahead.y)
            return pos, (p_ahead - pos).normalized()

        # Three clearly readable pairs right near the bottom of the ramp in the last 4 seconds (frames 192-288)
        specs = [
            # (kind, mat, scale, s_start, s_speed, lat_offset, phase)
            ('camel',    m_cam, 1.10, 0.56, 0.22, -0.44, 0.0),
            ('camel',    m_cam, 1.02, 0.52, 0.22,  0.44, 1.9),
            ('elephant', m_ele, 1.20, 0.36, 0.22, -0.56, 0.6),
            ('elephant', m_ele, 1.10, 0.31, 0.22,  0.52, 2.7),
            ('giraffe',  m_gir, 1.16, 0.16, 0.22, -0.48, 1.2),
            ('giraffe',  m_gir, 1.08, 0.11, 0.22,  0.46, 3.8),
        ]
        for (kind, mat, sc, s0, spd, lat, ph) in specs:
            ob = _build_animal(kind, mat, scale=sc)
            animals.append((ob, s0, spd, lat, ph, sample_path))

    def update_animals(frame):
        t = (frame - 1) / max(NF - 1, 1)
        for (ob, s0, spd, lat, ph, fn) in animals:
            pos, fwd = fn(s0 + spd * t, lat)
            bob = 0.015 * abs(math.sin(frame * 0.28 + ph))
            ob.location = (pos.x, pos.y, pos.z + bob)
            ob.rotation_mode = 'QUATERNION'
            q = fwd.to_track_quat('X', 'Z')
            sway = 0.03 * math.sin(frame * 0.28 + ph)
            ob.rotation_quaternion = q @ Quaternion((1, 0, 0), sway)

    return update_animals


# =============================================================================
# Terrain helpers
# =============================================================================
def make_terrain(name, half, n, hfn, mat, a=0.08):
    u = np.linspace(-1.0, 1.0, n)
    xs = half * (a * u + (1 - a) * u ** 3)
    verts = []
    for y in xs:
        for x in xs:
            verts.append((float(x), float(y), hfn(float(x), float(y))))
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
             for j in range(n - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return link(bpy.data.objects.new(name, me))


def blob_mesh(bm, center, radius, scale=(1, 1, 1), subdiv=3, amp=0.25, freq=1.2, seed=0.0, mat=0):
    before = set(bm.faces)
    M = Matrix.Translation(center) @ Matrix.Diagonal(Vector(scale)).to_4x4()
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius, matrix=M)
    vs = res['verts']
    c = Vector(center)
    for v in vs:
        d = v.co - c
        nn = mnoise.noise(Vector((v.co.x * freq + seed, v.co.y * freq, v.co.z * freq)))
        v.co = c + d * (1.0 + amp * nn)
    for f in set(bm.faces) - before:
        f.material_index = mat


def build_tree_variants():
    m_trunk = mat_wood("Bark", (1, 0, 0), (0, 0, 1), 0.05, 0.4, (0.045, 0.032, 0.022), (0.11, 0.075, 0.048),
                       bump=0.6, seam_w=0.006)
    m_leaf1 = mat_foliage("Cypress", (0.012, 0.032, 0.010), (0.032, 0.068, 0.018))
    m_leaf2 = mat_foliage("Broadleaf", (0.022, 0.052, 0.012), (0.068, 0.105, 0.024))
    variants = []
    for vi in range(4):
        bm = bmesh.new()
        cyp = vi < 2
        th = 1.2 if cyp else 1.8
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.16, radius2=0.09, depth=th + 0.6,
                              matrix=Matrix.Translation((0, 0, (th + 0.6) / 2 - 0.6)))
        if cyp:
            hh = 4.6 + vi * 1.2
            for k, (rz, rr, hz) in enumerate([(0.25, 0.95, 1.2), (0.52, 0.80, 1.3), (0.78, 0.52, 1.2),
                                              (0.95, 0.25, 0.7)]):
                blob_mesh(bm, (0, 0, th + hh * rz), 1.0, (rr, rr, hz), 2, 0.22, 1.8, vi * 3.1 + k, 1)
        else:
            for k, (ox, oy, oz, rr) in enumerate([(0, 0, 3.1, 1.55), (0.95, 0.45, 2.55, 1.15),
                                                  (-0.85, -0.5, 2.65, 1.2), (0.15, -0.35, 3.85, 1.05),
                                                  (-0.4, 0.75, 3.25, 1.0)]):
                blob_mesh(bm, (ox, oy, oz + vi * 0.15), rr, (1.05, 1.0, 0.82), 2, 0.30, 1.6, vi * 5.0 + k, 1)
        me = bpy.data.meshes.new("TreeV%d" % vi)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m_trunk)
        me.materials.append(m_leaf1 if cyp else m_leaf2)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        variants.append(me)
    return variants


def build_rocks(points, mat, seed=0, angular=False):
    bm = bmesh.new()
    for i, (x, y, z, s) in enumerate(points):
        if angular:
            blob_mesh(bm, (x, y, z), s, (1.6, 1.1, 0.55), 2, 0.62, 1.35 / max(s, 0.2), seed + i * 1.7, 0)
        else:
            blob_mesh(bm, (x, y, z), s, (1.3, 1.0, 0.7), 2, 0.4, 0.9 / max(s, 0.2), seed + i * 1.7, 0)
    return obj_from_bm("Rocks", bm, [mat], smooth=not angular)


# =============================================================================
# Rain: fine translucent streaks near the camera (mesh rebuilt each frame)
# =============================================================================
class Rain:
    def __init__(self, name, count, dmin, dmax, length, hw, speed, opacity, seed, wind=(0.14, 0.05)):
        rng = np.random.default_rng(seed)
        self.n = count
        self.d = rng.uniform(dmin, dmax, count)
        self.u = rng.uniform(-1, 1, count)
        self.v0 = rng.uniform(-1, 1, count)
        self.len = length * rng.uniform(0.65, 1.30, count) * np.sqrt(self.d / dmin)
        self.hw = hw
        self.speed = speed * rng.uniform(0.85, 1.15, count)
        self.dir = np.array(Vector((wind[0], wind[1], -1.0)).normalized())
        m, nt = new_mat(name + "Mat")
        sset(m, 'surface_render_method', 'BLENDED')
        uv = nt.new('ShaderNodeUVMap')
        uu, vv, _ = nt.sep(uv.outputs[0])
        prof = nt.mul(nt.pow(nt.math('SINE', nt.mul(vv, math.pi)), 1.4),
                      nt.math('SINE', nt.mul(uu, math.pi)))
        self.op = nt.value(opacity, 'opacity')
        self.br = nt.value(1.0, 'bright')
        a = nt.mul(prof, self.op)
        em = nt.emission((0.62, 0.68, 0.78), nt.mul(self.br, 0.22))
        finish(m, nt, nt.mixshader(a, nt.transparent(), em), fog=False)
        self.opnode, self.brnode = nt.nodes['opacity'], nt.nodes['bright']
        me = bpy.data.meshes.new(name)
        verts = np.zeros((count * 4, 3), np.float32)
        faces = [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(count)]
        me.from_pydata(verts.tolist(), [], faces)
        uvl = me.uv_layers.new(name="UVMap")
        uvs = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32), (count, 1))
        uvl.data.foreach_set("uv", uvs.ravel())
        me.materials.append(m)
        self.me = me
        self.ob = link(bpy.data.objects.new(name, me))
        self.ob.visible_shadow = False
        sset(self.ob, 'visible_diffuse', False)
        sset(self.ob, 'visible_glossy', False)

    def update(self, cam, frame, bright=1.0):
        mw = cam.matrix_world
        R = np.array(mw.to_3x3())
        loc = np.array(mw.translation)
        hf = math.tan(cam_hfov() / 2) * 1.15
        vf = math.tan(cam_vfov() / 2) * 1.25
        t = frame / FPS
        d = self.d
        x = self.u * d * hf
        span = 2 * vf * d
        y = np.mod(self.v0 * vf * d - self.speed * t + vf * d, span) - vf * d
        local = np.stack([x, y, -d], axis=1)
        c = local @ R.T + loc
        view = c - loc
        view /= np.linalg.norm(view, axis=1)[:, None]
        side = np.cross(self.dir[None, :], view)
        side /= np.linalg.norm(side, axis=1)[:, None]
        side *= (self.hw * d)[:, None]
        half = self.dir[None, :] * (self.len / 2)[:, None]
        p0, p1 = c + half, c - half
        verts = np.stack([p0 - side, p0 + side, p1 + side, p1 - side], axis=1).reshape(-1, 3)
        self.me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
        self.me.update()
        self.brnode.outputs[0].default_value = bright


# =============================================================================
# Camera
# =============================================================================
cam_data = bpy.data.cameras.new("Camera")
cam_data.sensor_fit = 'HORIZONTAL'
cam_data.sensor_width = 36.0
cam_data.clip_start = 0.05
cam_data.clip_end = 6000.0
CAM = link(bpy.data.objects.new("Camera", cam_data))
scene.camera = CAM


def cam_hfov():
    return 2 * math.atan(cam_data.sensor_width / 2 / cam_data.lens)


def cam_vfov():
    return 2 * math.atan(math.tan(cam_hfov() / 2) * r.resolution_y / r.resolution_x)


def set_cam(pos, target, lens, roll=0.0, vlens=0.88):
    pos, target = Vector(pos), Vector(target)
    CAM.location = pos
    q = (target - pos).normalized().to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    CAM.rotation_mode = 'QUATERNION'
    CAM.rotation_quaternion = q
    cam_data.lens = lens * (vlens if VERTICAL else 1.0)


# =============================================================================
# Lightning (brief, localized inside the clouds - never blows out the frame)
# =============================================================================
FLASH_PATTERN = [0.0, 0.95, 0.22, 0.55, 0.10, 0.0]
FLASH_LAMP = None


def lightning(frame, strikes):
    best, d = 0.0, Vector((0, 1, 0.3))
    for (s, k, dirv) in strikes:
        i = frame - s
        if 0 <= i < len(FLASH_PATTERN) and FLASH_PATTERN[i] * k > best:
            best, d = FLASH_PATTERN[i] * k, Vector(dirv).normalized()
    return best, d


def apply_flash(v, d, lamp_strength=1.5, lamp_dir=None):
    W['flash'].outputs[0].default_value = v * 1.5
    fd = W['flash_dir']
    fd.inputs[0].default_value, fd.inputs[1].default_value, fd.inputs[2].default_value = d.x, d.y, d.z
    FOG.nodes['flash'].outputs[0].default_value = v * 0.2
    if FLASH_LAMP is not None:
        FLASH_LAMP.data.energy = v * lamp_strength
        aim(FLASH_LAMP, -(lamp_dir if lamp_dir is not None else d))


def clouds(frame, vel, cover=None):
    mp = W['cloud_map']
    mp.inputs['Location'].default_value = (vel[0] * frame, vel[1] * frame, 0.0)
    if cover is not None:
        W['cover'].outputs[0].default_value = cover


def water_time(frame):
    for node, sp in WATER_T:
        node.outputs[0].default_value = frame / FPS * sp


def mist_drift(frame, vel=(0.06, 0.03)):
    mp = FOG.nodes.get('mist_map')
    if mp is not None:
        mp.inputs['Location'].default_value = (vel[0] * frame, vel[1] * frame, 0.0)


# =============================================================================
# Environments
# =============================================================================
def hill_height(x, y):
    d = math.sqrt((x / 1.7) ** 2 + y * y)
    h = -10.0 + 10.8 * math.exp(-(d / 40.0) ** 2)
    h += 1.6 * fbm(x * 0.012, y * 0.012, 0.0, 4) + 0.35 * fbm(x * 0.07, y * 0.07, 3.3, 3)
    rr = math.hypot(x, y)
    if rr > 140:
        h += smoothstep(140, 420, rr) * (8.0 + 30.0 * max(0.0, ridged(x * 0.004, y * 0.004) - 0.4))
    e = math.sqrt((x / 18.5) ** 2 + (y / 6.5) ** 2)
    m = 1.0 - smoothstep(0.9, 1.7, e)
    return lerp(h, 0.04 * fbm(x * 0.3, y * 0.3, 1.0, 2), m)


def _build_grass_clumps(mat, wet=False):
    """Build 4 fine-bladed arching grass tuft prototypes with 'hfrac' and 'bv' attributes."""
    protos = []
    specs = [
        # (seed, n_blades, h_min, h_max, bw, spread, arch)
        (101, 22, 0.20, 0.42, 0.017, 0.24, 0.26),
        (202, 22, 0.26, 0.50, 0.018, 0.26, 0.30),
        (303, 18, 0.36, 0.62, 0.016, 0.22, 0.38),
        (404, 24, 0.14, 0.28, 0.019, 0.27, 0.22),
    ]
    wdir = Vector((0.86, 0.50)).normalized()
    for vi, (sd, nb, h0, h1, bw_base, spr, arch_base) in enumerate(specs):
        rng = np.random.default_rng(sd)
        bm = bmesh.new()
        hfracs, bvs = [], []
        spr_use = spr * (1.28 if wet else 1.05)
        for bi in range(nb):
            ang = float(rng.uniform(0.0, 2.0 * math.pi))
            rad = float(rng.uniform(0.0, spr_use))
            ox, oy = math.cos(ang) * rad, math.sin(ang) * rad
            h = float(rng.uniform(h0, h1))
            bw = bw_base * float(rng.uniform(0.75, 1.25))
            lean = arch_base * float(rng.uniform(0.65, 1.45))
            bv_val = float(rng.random())
            ca, sa = math.cos(ang), math.sin(ang)
            sx, sy = -sa, ca
            prev = None
            for s in range(4):
                t = s / 3.0
                z = h * (t - (0.24 if wet else 0.14) * t * t) - 0.03
                d = lean * h * t * t
                cx = ox + ca * d + (wdir.x * 0.28 * h * t * t if wet else 0.0)
                cy = oy + sa * d + (wdir.y * 0.28 * h * t * t if wet else 0.0)
                w_ = bw * (1.0 - 0.85 * t)
                if s < 3:
                    v0 = bm.verts.new((cx - sx * w_, cy - sy * w_, z))
                    v1 = bm.verts.new((cx + sx * w_, cy + sy * w_, z))
                    hfracs += [t, t]
                    bvs += [bv_val, bv_val]
                    if prev is not None:
                        bm.faces.new((prev[0], prev[1], v1, v0))
                    prev = (v0, v1)
                else:
                    vt = bm.verts.new((cx, cy, z))
                    hfracs.append(1.0)
                    bvs.append(bv_val)
                    bm.faces.new((prev[0], prev[1], vt))
        me = bpy.data.meshes.new("GrassClump%d" % vi)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        a_hf = me.attributes.new("hfrac", 'FLOAT', 'POINT')
        a_hf.data.foreach_set("value", hfracs)
        a_bv = me.attributes.new("bv", 'FLOAT', 'POINT')
        a_bv.data.foreach_set("value", bvs)
        ob = link(bpy.data.objects.new("GrassClump%d" % vi, me))
        ob.hide_render = True
        ob.hide_viewport = True
        protos.append(ob)
    return protos


def _build_flower_clumps(mat, wet=False):
    """Build 5 wildflower clump prototypes (white daisies, golden-yellow blooms, soft purple)."""
    protos = []
    wdir = Vector((0.86, 0.50)).normalized()
    # fc_idx: 0,1 = white daisy; 2,3 = bright golden yellow; 4 = soft purple
    for vi, fc_idx in enumerate((0, 1, 2, 3, 4)):
        rng = np.random.default_rng(510 + vi * 37)
        bm = bmesh.new()
        parts, fcs, hfs = [], [], []
        n_stems = 6 if fc_idx != 4 else 5
        for si in range(n_stems):
            ang = float(rng.uniform(0.0, 2.0 * math.pi))
            rad = float(rng.uniform(0.04, 0.28))
            ox, oy = math.cos(ang) * rad, math.sin(ang) * rad
            h = float(rng.uniform(0.36, 0.62))
            lean = float(rng.uniform(0.10, 0.24))
            ca, sa = math.cos(ang), math.sin(ang)
            sx, sy = -sa, ca
            prev = None
            tip = Vector((ox, oy, h))
            for s in range(3):
                t = s / 2.0
                z = h * (t - (0.20 if wet else 0.08) * t * t) - 0.02
                d = lean * h * t * t
                cx = ox + ca * d + (wdir.x * 0.25 * h * t * t if wet else 0.0)
                cy = oy + sa * d + (wdir.y * 0.25 * h * t * t if wet else 0.0)
                w_ = 0.009 * (1.0 - 0.35 * t)
                v0 = bm.verts.new((cx - sx * w_, cy - sy * w_, z))
                v1 = bm.verts.new((cx + sx * w_, cy + sy * w_, z))
                parts += [0.0, 0.0]
                fcs += [float(fc_idx), float(fc_idx)]
                hfs += [t, t]
                if prev is not None:
                    bm.faces.new((prev[0], prev[1], v1, v0))
                prev = (v0, v1)
                tip = Vector((cx, cy, z))
            # Crisp visible open blossom (6 petals tilted slightly toward sky/camera)
            n_pet = 6
            prad = float(rng.uniform(0.085, 0.130))
            vc = bm.verts.new(tip + Vector((0, 0, 0.015)))
            parts.append(2.0); fcs.append(float(fc_idx)); hfs.append(1.0)
            for pi in range(n_pet):
                pa0 = 2.0 * math.pi * pi / n_pet
                pa1 = pa0 + 0.62 * (2.0 * math.pi / n_pet)
                p_mid = 0.5 * (pa0 + pa1)
                v_a = bm.verts.new(tip + Vector((math.cos(pa0) * prad * 0.45, math.sin(pa0) * prad * 0.45, 0.010)))
                v_b = bm.verts.new(tip + Vector((math.cos(p_mid) * prad, math.sin(p_mid) * prad, 0.028)))
                v_c = bm.verts.new(tip + Vector((math.cos(pa1) * prad * 0.45, math.sin(pa1) * prad * 0.45, 0.010)))
                parts += [1.0, 1.0, 1.0]
                fcs += [float(fc_idx)] * 3
                hfs += [1.0, 1.0, 1.0]
                bm.faces.new((vc, v_a, v_b, v_c))
        me = bpy.data.meshes.new("FlowerClump%d" % vi)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
        for aname, vals in (("part", parts), ("fc", fcs), ("hfrac", hfs)):
            a = me.attributes.new(aname, 'FLOAT', 'POINT')
            a.data.foreach_set("value", vals)
        ob = link(bpy.data.objects.new("FlowerClump%d" % vi, me))
        ob.hide_render = True
        ob.hide_viewport = True
        protos.append(ob)
    return protos


def _make_gn_scatter(name, surf_obj, protos, density, seed, sc_min, sc_max,
                     wind_base, wind_amp, wind_speed, patch_scale=None, wdir=(0.86, 0.50)):
    """Attach a Geometry Nodes scatter + animated travelling wind sway modifier to surf_obj."""
    gn = bpy.data.node_groups.new(name + "_GN", 'GeometryNodeTree')
    gn.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    gn.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = gn.nodes.new('NodeGroupInput')
    go = gn.nodes.new('NodeGroupOutput')

    # Join prototype geometries as an instance list for Pick Instance
    jg = gn.nodes.new('GeometryNodeJoinGeometry')
    for po in protos:
        oi = gn.nodes.new('GeometryNodeObjectInfo')
        oi.inputs['Object'].default_value = po
        g2i = gn.nodes.new('GeometryNodeGeometryToInstance')
        gn.links.new(oi.outputs['Geometry'], g2i.inputs['Geometry'])
        gn.links.new(g2i.outputs['Instances'], jg.inputs['Geometry'])

    # Read vertex attributes 'gweight' and 'hscale'
    gw = gn.nodes.new('GeometryNodeInputNamedAttribute')
    gw.data_type = 'FLOAT'
    gw.inputs['Name'].default_value = 'gweight'
    hs = gn.nodes.new('GeometryNodeInputNamedAttribute')
    hs.data_type = 'FLOAT'
    hs.inputs['Name'].default_value = 'hscale'

    dfac_sock = gw.outputs['Attribute']
    ppos = gn.nodes.new('GeometryNodeInputPosition')
    if patch_scale is not None:
        # Patchy natural drifts for wildflowers
        pn = gn.nodes.new('ShaderNodeTexNoise')
        pn.inputs['Scale'].default_value = patch_scale
        pn.inputs['Detail'].default_value = 3.0
        pmr = gn.nodes.new('ShaderNodeMapRange')
        pmr.interpolation_type = 'SMOOTHSTEP'
        pmr.inputs['From Min'].default_value = 0.45
        pmr.inputs['From Max'].default_value = 0.70
        pmul = gn.nodes.new('ShaderNodeMath')
        pmul.operation = 'MULTIPLY'
        gn.links.new(ppos.outputs['Position'], pn.inputs['Vector'])
        gn.links.new(pn.outputs['Fac'], pmr.inputs['Value'])
        gn.links.new(gw.outputs['Attribute'], pmul.inputs[0])
        gn.links.new(pmr.outputs['Result'], pmul.inputs[1])
        dfac_sock = pmul.outputs[0]
    else:
        # Natural meadow clumping: dense tufts & shorter/sparser patches (never one even carpet!)
        cn = gn.nodes.new('ShaderNodeTexNoise')
        cn.inputs['Scale'].default_value = 0.14
        cn.inputs['Detail'].default_value = 3.0
        cmr = gn.nodes.new('ShaderNodeMapRange')
        cmr.interpolation_type = 'SMOOTHSTEP'
        cmr.inputs['From Min'].default_value = 0.25
        cmr.inputs['From Max'].default_value = 0.72
        cmr.inputs['To Min'].default_value = 0.35
        cmr.inputs['To Max'].default_value = 1.45
        cmul = gn.nodes.new('ShaderNodeMath')
        cmul.operation = 'MULTIPLY'
        gn.links.new(ppos.outputs['Position'], cn.inputs['Vector'])
        gn.links.new(cn.outputs['Fac'], cmr.inputs['Value'])
        gn.links.new(gw.outputs['Attribute'], cmul.inputs[0])
        gn.links.new(cmr.outputs['Result'], cmul.inputs[1])
        dfac_sock = cmul.outputs[0]

    d_mul = gn.nodes.new('ShaderNodeMath')
    d_mul.operation = 'MULTIPLY'
    d_mul.inputs[0].default_value = density
    gn.links.new(dfac_sock, d_mul.inputs[1])

    dist = gn.nodes.new('GeometryNodeDistributePointsOnFaces')
    dist.distribute_method = 'RANDOM'
    dist.inputs['Seed'].default_value = seed
    gn.links.new(gi.outputs[0], dist.inputs['Mesh'])
    gn.links.new(d_mul.outputs[0], dist.inputs['Density'])

    # Random Z rotation + random prototype index + patchy clumped height variation
    rz = gn.nodes.new('FunctionNodeRandomValue')
    rz.data_type = 'FLOAT'
    rz.inputs['Min'].default_value = 0.0
    rz.inputs['Max'].default_value = 2.0 * math.pi
    rz.inputs['Seed'].default_value = seed + 1
    c_eu = gn.nodes.new('ShaderNodeCombineXYZ')
    gn.links.new(rz.outputs['Value'], c_eu.inputs['Z'])
    e2r = gn.nodes.new('FunctionNodeEulerToRotation')
    gn.links.new(c_eu.outputs[0], e2r.inputs['Euler'])

    r_idx = gn.nodes.new('FunctionNodeRandomValue')
    r_idx.data_type = 'INT'
    r_idx.inputs['Min'].default_value = 0
    r_idx.inputs['Max'].default_value = len(protos) - 1
    r_idx.inputs['Seed'].default_value = seed + 2

    r_sc = gn.nodes.new('FunctionNodeRandomValue')
    r_sc.data_type = 'FLOAT'
    r_sc.inputs['Min'].default_value = sc_min
    r_sc.inputs['Max'].default_value = sc_max
    r_sc.inputs['Seed'].default_value = seed + 3
    sc_mul = gn.nodes.new('ShaderNodeMath')
    sc_mul.operation = 'MULTIPLY'
    gn.links.new(r_sc.outputs['Value'], sc_mul.inputs[0])
    gn.links.new(hs.outputs['Attribute'], sc_mul.inputs[1])

    # Spatial patch height variation so tall lush tufts contrast with shorter meadow patches
    hn = gn.nodes.new('ShaderNodeTexNoise')
    hn.inputs['Scale'].default_value = 0.095
    hn.inputs['Detail'].default_value = 3.0
    gn.links.new(ppos.outputs['Position'], hn.inputs['Vector'])
    hmr = gn.nodes.new('ShaderNodeMapRange')
    hmr.interpolation_type = 'SMOOTHSTEP'
    hmr.inputs['From Min'].default_value = 0.28
    hmr.inputs['From Max'].default_value = 0.74
    hmr.inputs['To Min'].default_value = 0.45 if patch_scale is None else 0.75
    hmr.inputs['To Max'].default_value = 1.42 if patch_scale is None else 1.25
    gn.links.new(hn.outputs['Fac'], hmr.inputs['Value'])
    sc_z = gn.nodes.new('ShaderNodeMath')
    sc_z.operation = 'MULTIPLY'
    gn.links.new(sc_mul.outputs[0], sc_z.inputs[0])
    gn.links.new(hmr.outputs['Result'], sc_z.inputs[1])

    c_sc = gn.nodes.new('ShaderNodeCombineXYZ')
    gn.links.new(sc_mul.outputs[0], c_sc.inputs['X'])
    gn.links.new(sc_mul.outputs[0], c_sc.inputs['Y'])
    gn.links.new(sc_z.outputs[0], c_sc.inputs['Z'])

    iop = gn.nodes.new('GeometryNodeInstanceOnPoints')
    iop.inputs['Pick Instance'].default_value = True
    gn.links.new(dist.outputs['Points'], iop.inputs['Points'])
    gn.links.new(jg.outputs['Geometry'], iop.inputs['Instance'])
    gn.links.new(r_idx.outputs['Value'], iop.inputs['Instance Index'])
    gn.links.new(e2r.outputs['Rotation'], iop.inputs['Rotation'])
    gn.links.new(c_sc.outputs[0], iop.inputs['Scale'])

    # Store INSTANCER attributes 'rnd' and 'root' so shaders shade patches & per-clump color
    r_col = gn.nodes.new('FunctionNodeRandomValue')
    r_col.data_type = 'FLOAT'
    r_col.inputs['Seed'].default_value = seed + 4
    sa_rnd = gn.nodes.new('GeometryNodeStoreNamedAttribute')
    sa_rnd.data_type = 'FLOAT'
    sa_rnd.domain = 'INSTANCE'
    sa_rnd.inputs['Name'].default_value = 'rnd'
    gn.links.new(iop.outputs['Instances'], sa_rnd.inputs['Geometry'])
    gn.links.new(r_col.outputs['Value'], sa_rnd.inputs['Value'])

    ipos = gn.nodes.new('GeometryNodeInputPosition')
    sa_root = gn.nodes.new('GeometryNodeStoreNamedAttribute')
    sa_root.data_type = 'FLOAT_VECTOR'
    sa_root.domain = 'INSTANCE'
    sa_root.inputs['Name'].default_value = 'root'
    gn.links.new(sa_rnd.outputs['Geometry'], sa_root.inputs['Geometry'])
    gn.links.new(ipos.outputs['Position'], sa_root.inputs['Value'])

    # Animated travelling wind gusts via RotateInstances pivoted at each clump's root!
    wd = Vector((wdir[0], wdir[1], 0.0)).normalized()
    w_axis = (-wd.y, wd.x, 0.0)
    stime = gn.nodes.new('GeometryNodeInputSceneTime')
    # Slow rolling gust wave
    v_sc1 = gn.nodes.new('ShaderNodeVectorMath'); v_sc1.operation = 'SCALE'
    v_sc1.inputs['Vector'].default_value = (-wd.x * 2.8 * wind_speed, -wd.y * 2.8 * wind_speed, 0.0)
    gn.links.new(stime.outputs['Seconds'], v_sc1.inputs['Scale'])
    v_add1 = gn.nodes.new('ShaderNodeVectorMath'); v_add1.operation = 'ADD'
    gn.links.new(ipos.outputs['Position'], v_add1.inputs[0])
    gn.links.new(v_sc1.outputs['Vector'], v_add1.inputs[1])
    n_gust = gn.nodes.new('ShaderNodeTexNoise')
    n_gust.inputs['Scale'].default_value = 0.075
    n_gust.inputs['Detail'].default_value = 2.0
    gn.links.new(v_add1.outputs['Vector'], n_gust.inputs['Vector'])

    # Faster fine flutter wave
    v_sc2 = gn.nodes.new('ShaderNodeVectorMath'); v_sc2.operation = 'SCALE'
    v_sc2.inputs['Vector'].default_value = (-wd.x * 5.6 * wind_speed, -wd.y * 5.6 * wind_speed, 0.0)
    gn.links.new(stime.outputs['Seconds'], v_sc2.inputs['Scale'])
    v_add2 = gn.nodes.new('ShaderNodeVectorMath'); v_add2.operation = 'ADD'
    gn.links.new(ipos.outputs['Position'], v_add2.inputs[0])
    gn.links.new(v_sc2.outputs['Vector'], v_add2.inputs[1])
    n_flut = gn.nodes.new('ShaderNodeTexNoise')
    n_flut.inputs['Scale'].default_value = 0.28
    n_flut.inputs['Detail'].default_value = 1.0
    gn.links.new(v_add2.outputs['Vector'], n_flut.inputs['Vector'])

    # Combine gust (75%) + flutter (25%) -> bend angle
    m1 = gn.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
    m1.inputs[1].default_value = 0.75
    gn.links.new(n_gust.outputs['Fac'], m1.inputs[0])
    m2 = gn.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'
    m2.inputs[1].default_value = 0.25
    gn.links.new(n_flut.outputs['Fac'], m2.inputs[0])
    madd = gn.nodes.new('ShaderNodeMath'); madd.operation = 'ADD'
    gn.links.new(m1.outputs[0], madd.inputs[0])
    gn.links.new(m2.outputs[0], madd.inputs[1])

    ang_mr = gn.nodes.new('ShaderNodeMapRange')
    ang_mr.interpolation_type = 'SMOOTHSTEP'
    ang_mr.inputs['From Min'].default_value = 0.28
    ang_mr.inputs['From Max'].default_value = 0.76
    ang_mr.inputs['To Min'].default_value = wind_base
    ang_mr.inputs['To Max'].default_value = wind_base + wind_amp
    gn.links.new(madd.outputs[0], ang_mr.inputs['Value'])

    ax2r = gn.nodes.new('FunctionNodeAxisAngleToRotation')
    ax2r.inputs['Axis'].default_value = w_axis
    gn.links.new(ang_mr.outputs['Result'], ax2r.inputs['Angle'])

    rot_i = gn.nodes.new('GeometryNodeRotateInstances')
    rot_i.inputs['Local Space'].default_value = False
    gn.links.new(sa_root.outputs['Geometry'], rot_i.inputs['Instances'])
    gn.links.new(ax2r.outputs['Rotation'], rot_i.inputs['Rotation'])
    gn.links.new(ipos.outputs['Position'], rot_i.inputs['Pivot Point'])

    gn.links.new(rot_i.outputs['Instances'], go.inputs[0])
    md = surf_obj.modifiers.new(name, 'NODES')
    md.node_group = gn
    return surf_obj


def _build_bush_variants(wet=0.0):
    """Build 3 woody low-bush variants with branching twigs and crisp leafy clusters (not smooth spheres!)."""
    m_twig = mat_pole("BushTwig", (0.045, 0.032, 0.020), (0.095, 0.068, 0.042))
    m_lf = mat_leaf("BushLeaf", (0.022, 0.062, 0.014), (0.055, 0.105, 0.022), (0.115, 0.132, 0.032), wet=wet)
    variants = []
    for vi in range(3):
        rng = np.random.default_rng(810 + vi * 53)
        bm = bmesh.new()
        # Gnarled woody stems radiating from base
        branches = []
        for bi in range(8 + vi * 2):
            ang = float(rng.uniform(0, 2 * math.pi))
            elev = float(rng.uniform(0.35, 1.15))
            blen = float(rng.uniform(0.55, 1.05))
            p0 = Vector((0, 0, -0.08))
            p1 = Vector((math.cos(ang) * blen * math.cos(elev),
                         math.sin(ang) * blen * math.cos(elev),
                         blen * math.sin(elev)))
            branches.append((p0, p1))
            # Twig cylinder
            ax = (p1 - p0).normalized()
            q = ax.to_track_quat('Z', 'Y')
            r0, r1 = 0.028, 0.012
            ring0 = [bm.verts.new(p0 + q @ Vector((math.cos(2 * math.pi * k / 5) * r0,
                                                   math.sin(2 * math.pi * k / 5) * r0, 0))) for k in range(5)]
            ring1 = [bm.verts.new(p1 + q @ Vector((math.cos(2 * math.pi * k / 5) * r1,
                                                   math.sin(2 * math.pi * k / 5) * r1, 0))) for k in range(5)]
            for k in range(5):
                f = bm.faces.new((ring0[k], ring0[(k + 1) % 5], ring1[(k + 1) % 5], ring1[k]))
                f.material_index = 0
        # Leafy sprig cards clustered densely around branch midpoints and tips
        max_z = 0.1
        for (p0, p1) in branches:
            for t in (0.45, 0.72, 0.96):
                c0 = p0.lerp(p1, t)
                for _ in range(9):
                    off = Vector((float(rng.uniform(-0.24, 0.24)),
                                  float(rng.uniform(-0.24, 0.24)),
                                  float(rng.uniform(-0.14, 0.18))))
                    c = c0 + off
                    max_z = max(max_z, c.z + 0.12)
                    q = Quaternion((float(rng.uniform(-1, 1)), float(rng.uniform(-1, 1)),
                                    float(rng.uniform(-1, 1))), float(rng.uniform(0, 6.28))).normalized()
                    lw = float(rng.uniform(0.08, 0.16))
                    ll = float(rng.uniform(0.14, 0.26))
                    pts = [c + q @ Vector((0, -lw * 0.4, 0)),
                           c + q @ Vector((ll * 0.45, -lw, 0.02)),
                           c + q @ Vector((ll, 0, 0)),
                           c + q @ Vector((ll * 0.45, lw, 0.02))]
                    vs = [bm.verts.new(p) for p in pts]
                    f = bm.faces.new(vs)
                    f.material_index = 1
        me = bpy.data.meshes.new("BushV%d" % vi)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m_twig)
        me.materials.append(m_lf)
        me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
        # Per-vertex rnd and hfrac for mat_leaf
        nv = len(me.vertices)
        vrnd = np.random.default_rng(900 + vi).uniform(0.0, 1.0, nv).astype(np.float32)
        vhf = np.array([clamp(v.co.z / max(max_z, 0.2)) for v in me.vertices], dtype=np.float32)
        ar = me.attributes.new("rnd", 'FLOAT', 'POINT'); ar.data.foreach_set("value", vrnd)
        ah = me.attributes.new("hfrac", 'FLOAT', 'POINT'); ah.data.foreach_set("value", vhf)
        variants.append(me)
    return variants


def build_hill_env(flooding=False):
    wet = 0.72 if flooding else 0.0
    meadow = mat_meadow("Grass", wet=wet)
    terr = make_terrain("Hill", 900.0, 300, hill_height, meadow, a=0.07)

    # Compute vertex attributes 'gnear', 'dirt', 'gweight', 'hscale' on Hill
    tme = terr.data
    n_v = len(tme.vertices)
    cos = np.empty(n_v * 3, np.float32)
    tme.vertices.foreach_get("co", cos)
    cos = cos.reshape(-1, 3)
    vx, vy, vz = cos[:, 0], cos[:, 1], cos[:, 2]

    # Real 3D grass covers the entire camera-visible hillside & foreground; textured meadow further away
    nx_m = np.clip(1.0 - np.maximum(0.0, np.abs(vx - 4.0) - 34.0) / 16.0, 0.0, 1.0)
    ny_m = np.clip(1.0 - np.maximum(0.0, np.maximum(-64.0 - vy, vy - 14.0)) / 14.0, 0.0, 1.0)
    nz_m = np.clip((vz - (-9.5)) / 1.8, 0.0, 1.0)
    gnear = (nx_m * ny_m * nz_m).astype(np.float32)

    # Worn dirt yard around ark keel, scaffold, and curved dirt path leading cleanly to the ramp
    e_ark = np.sqrt((vx / 16.8) ** 2 + (vy / 4.2) ** 2)
    d_ark = np.clip(1.0 - (e_ark - 0.85) / 0.45, 0.0, 1.0)
    d_scaf = np.clip(1.0 - np.maximum(np.maximum(0.0, np.abs(vx - 6.5) - 6.2) / 2.2,
                                      np.maximum(0.0, np.abs(vy + 4.0) - 2.0) / 1.8), 0.0, 1.0) * 0.85
    # Piecewise-curved worn dirt path matching the animals' path up to the ramp foot (-7.6, -12.6)
    segs = [((-6.2, -2.5), (-7.6, -12.6)), ((-7.6, -12.6), (-8.8, -15.4)),
            ((-8.8, -15.4), (-11.2, -19.2)), ((-11.2, -19.2), (-15.0, -25.0)),
            ((-15.0, -25.0), (-20.0, -32.0))]
    dist_p = np.full_like(vx, 999.0)
    for (ax, ay), (bx, by) in segs:
        dx_, dy_ = bx - ax, by - ay
        tt = np.clip(((vx - ax) * dx_ + (vy - ay) * dy_) / (dx_ * dx_ + dy_ * dy_), 0.0, 1.0)
        dist_p = np.minimum(dist_p, np.hypot(vx - (ax + tt * dx_), vy - (ay + tt * dy_)))
    d_path = np.clip(1.0 - (dist_p - 1.65) / 1.45, 0.0, 1.0) * (1.0 if not flooding else 0.55)
    dirt = np.clip(np.maximum(d_ark, np.maximum(d_scaf, d_path)), 0.0, 1.0).astype(np.float32)

    # Dense fine grass in foreground/midground, fewer blades further away (blends into textured hill)
    cam_d = np.hypot(vx - 16.0, vy + 46.0)
    dist_fade = np.clip(1.35 - 0.80 * np.clip((cam_d - 22.0) / 42.0, 0.0, 1.0), 0.45 if not flooding else 0.72, 1.35)
    gweight = (gnear * np.clip(1.0 - 1.15 * dirt, 0.0, 1.0) * dist_fade).astype(np.float32)
    # Shorter fine grass right near the ark/crest; taller clumped meadow in foreground
    d_to_ark = np.sqrt((vx / 21.0) ** 2 + (vy / 11.0) ** 2)
    hmin = 0.62 if flooding else 0.46
    hscale = np.clip(hmin + (1.16 - hmin) * np.clip((d_to_ark - 0.95) / 1.15, 0.0, 1.0), hmin, 1.16).astype(np.float32)

    for aname, arr in (("gnear", gnear), ("dirt", dirt)):
        a = tme.attributes.new(aname, 'FLOAT', 'POINT')
        a.data.foreach_set("value", arr)

    # Extract lightweight sub-mesh of Hill where gnear > 0.02 for fast Geometry Nodes grass & wildflower scatter
    keep_v = gnear > 0.01
    v_map = {}
    s_verts, s_gw, s_hs = [], [], []
    s_faces = []
    for poly in tme.polygons:
        vs = list(poly.vertices)
        if any(keep_v[i] for i in vs):
            nf = []
            for i in vs:
                if i not in v_map:
                    v_map[i] = len(s_verts)
                    s_verts.append((float(vx[i]), float(vy[i]), float(vz[i])))
                    s_gw.append(float(gweight[i]))
                    s_hs.append(float(hscale[i]))
                nf.append(v_map[i])
            s_faces.append(nf)

    def make_scatter_surface(sname):
        sme = bpy.data.meshes.new(sname)
        sme.from_pydata(s_verts, [], s_faces)
        ag = sme.attributes.new("gweight", 'FLOAT', 'POINT'); ag.data.foreach_set("value", s_gw)
        ah = sme.attributes.new("hscale", 'FLOAT', 'POINT'); ah.data.foreach_set("value", s_hs)
        return link(bpy.data.objects.new(sname, sme))

    # --- Geometry Nodes Real Grass (fine blades, natural clumps, animated wind waves) ---
    m_blade = mat_grass_blade("GrassBlade", wet=wet)
    g_protos = _build_grass_clumps(m_blade, wet=flooding)
    g_surf = make_scatter_surface("GrassField")
    if flooding:
        _make_gn_scatter("GrassScatter", g_surf, g_protos, density=6.4, seed=17, sc_min=0.80, sc_max=1.26,
                         wind_base=0.42, wind_amp=0.48, wind_speed=2.4)
    else:
        _make_gn_scatter("GrassScatter", g_surf, g_protos, density=6.0, seed=17, sc_min=0.76, sc_max=1.24,
                         wind_base=0.05, wind_amp=0.24, wind_speed=1.0)

    # --- Geometry Nodes Wildflowers (clearly visible white, golden-yellow, soft purple drifts) ---
    m_flw = mat_flower("Wildflower", wet=wet)
    f_protos = _build_flower_clumps(m_flw, wet=flooding)
    f_surf = make_scatter_surface("FlowerField")
    if flooding:
        _make_gn_scatter("FlowerScatter", f_surf, f_protos, density=0.65, seed=43, sc_min=0.78, sc_max=1.25,
                         wind_base=0.46, wind_amp=0.50, wind_speed=2.4, patch_scale=0.13)
    else:
        _make_gn_scatter("FlowerScatter", f_surf, f_protos, density=1.35, seed=43, sc_min=0.88, sc_max=1.38,
                         wind_base=0.06, wind_amp=0.26, wind_speed=1.0, patch_scale=0.13)

    # --- Trees on the sides (restoring the framing cypress & broadleaf trees + long soft shadows) ---
    variants = build_tree_variants()
    rng = np.random.default_rng(11)
    corridors = [((24, -64), (0, 0)), ((13, -38), (0, 0)), ((30, -52), (0, 0)), ((19, -45), (0, 0))]

    def near_corridor(px, py, pad=10.0):
        for (a, b) in corridors:
            ax, ay = a
            bx, by = b
            t = clamp(((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2))
            if math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay))) < pad:
                return True
        return False

    placed = 0
    tries = 0
    while placed < 170 and tries < 4000:
        tries += 1
        rr = 28 + 220 * rng.random() ** 1.6
        a = rng.random() * 2 * math.pi
        x, y = rr * math.cos(a), rr * math.sin(a)
        if (x / 23) ** 2 + (y / 10) ** 2 < 1.0 or near_corridor(x, y):
            continue
        z = hill_height(x, y)
        vi = int(rng.integers(0, 4))
        ob = link(bpy.data.objects.new("Tree", variants[vi]))
        # Full lush framing trees on the left & right flanks; slightly restrained right beside the ark
        s = (0.76 + 0.44 * rng.random()) * lerp(0.78, 1.08, smoothstep(28.0, 48.0, rr))
        ob.location = (x, y, z - 0.4)
        ob.scale = (s, s, s * (0.9 + 0.28 * rng.random()))
        ob.rotation_euler = (0, 0, rng.random() * 6.28)
        placed += 1

    # --- Craggy foreground & midground rock outcrops (clusters, not lonely smooth blobs!) ---
    rock_mat = mat_rock("Stone", moss=0.80, wet_fresh=flooding)
    pts = []
    # Curated foreground/midground outcrop clusters visible in Shots 1 & 2 (clear of ark & animal path)
    fg_outcrops = [
        (17.5, -24.5, 1.35),   # right midground outcrop
        (20.5, -31.0, 1.25),   # closer right foreground boulder cluster
        (6.0,  -28.5, 1.05),   # central-left foreground rock cluster
        (-2.5, -25.0, 1.15),   # left-mid foreground outcrop
        (13.5, -17.0, 0.95),   # right mid-slope rock
        (-13.5, -13.5, 0.95),  # left slope near trail edge
        (24.0, -19.5, 1.45),   # far right flank
        (11.5, -36.0, 1.20),   # close foreground center-right
        (2.5,  -37.5, 1.15),   # close foreground left
    ]
    for (ox, oy, os_) in fg_outcrops:
        oz = hill_height(ox, oy)
        pts.append((ox, oy, oz - 0.18 * os_, os_))
        for k in range(3):
            ka = float(rng.uniform(0, 6.28))
            kd = os_ * float(rng.uniform(0.85, 1.85))
            ks = os_ * float(rng.uniform(0.35, 0.65))
            rx, ry = ox + math.cos(ka) * kd, oy + math.sin(ka) * kd
            pts.append((rx, ry, hill_height(rx, ry) - 0.22 * ks, ks))
    for i in range(18):
        rr = 22 + 38 * rng.random()
        a = rng.random() * 2 * math.pi
        x, y = rr * math.cos(a), rr * math.sin(a)
        if near_corridor(x, y, 7.0) or (x / 20) ** 2 + (y / 8) ** 2 < 1.0:
            continue
        s = 0.38 + 0.85 * rng.random() ** 2
        pts.append((x, y, hill_height(x, y) - 0.24 * s, s))
    build_rocks(pts, rock_mat, 3, angular=True)

    # --- Low woody bushes in foreground & around rock outcrops for rich ground depth ---
    bush_vars = _build_bush_variants(wet=wet)
    bush_spots = [
        # Nestled right beside the foreground outcrops & framing edges of Shots 1 & 2
        (19.0, -25.2, 1.55), (16.0, -23.6, 1.15), (22.0, -30.5, 1.65), (19.4, -32.8, 1.20),
        (7.4,  -29.4, 1.35), (4.6,  -27.8, 1.05), (-4.0, -25.8, 1.45), (-1.2, -24.4, 1.10),
        (12.6, -35.2, 1.30), (16.0, -36.5, 1.45), (1.2,  -36.0, 1.35), (-7.2, -29.5, 1.50),
        (14.8, -17.6, 1.15), (23.2, -20.4, 1.60), (-14.8, -14.2, 1.25), (-18.5, -16.8, 1.45),
        (19.5, -13.8, 1.20), (26.0, -26.5, 1.60), (-9.2, -22.5, 1.15), (9.5,  -22.0, 1.05),
        (24.0, -37.5, 1.55), (8.2,  -41.0, 1.35), (14.8, -42.5, 1.25), (3.4,  -39.2, 1.40),
    ]
    for bi, (bx, by, bs) in enumerate(bush_spots):
        ob = link(bpy.data.objects.new("Bush%d" % bi, bush_vars[bi % len(bush_vars)]))
        ob.location = (bx, by, hill_height(bx, by) - 0.05)
        ob.scale = (bs, bs * float(rng.uniform(0.85, 1.18)), bs * float(rng.uniform(0.75, 1.10)))
        ob.rotation_euler = (0.0, 0.0, float(rng.uniform(0, 6.28)))
    return terr


def ararat_height(x, y):
    # Main snow-capped Ararat massif behind the ark (+Y) with broad alpine ridges
    d = math.hypot((x - 16) / 1.15, y - 165)
    h = -9.0 + 82.0 * math.exp(-(d / 90.0) ** 1.45)
    # Secondary shoulder peaks flanking Ararat (clearly rising out of the water!)
    d2 = math.hypot((x + 120) / 1.05, y - 150)
    h += 50.0 * math.exp(-(d2 / 55.0) ** 1.45)
    d3 = math.hypot((x - 155) / 1.10, y - 185)
    h += 48.0 * math.exp(-(d3 / 58.0) ** 1.45)
    # Rocky foreground slope the ark rests on
    ds = math.hypot(x / 2.2, y - 20)
    h += 12.0 * math.exp(-(ds / 27.0) ** 1.8)
    # Distant peaks rising out of the floodwater on the +Y side
    for (cx, cy, H, R) in ((-220, 250, 48, 48), (225, 290, 56, 60), (260, 120, 36, 40), (-290, 85, 30, 38),
                           (125, 60, 26, 28), (-145, 55, 22, 26)):
        h += H * math.exp(-(math.hypot(x - cx, y - cy) / R) ** 1.55)
    # Craggy alpine ridges + rocky outcrops on the slope behind the ark
    up = max(h, 0.0)
    r_big = ridged(x * 0.012, y * 0.012, 5) - 0.55
    r_med = ridged(x * 0.036, y * 0.036, 4) - 0.55
    h += min(up * 0.24, 15.0) * r_big + min(up * 0.11, 5.0) * r_med
    h += 2.2 * fbm(x * 0.008, y * 0.008, 2.0, 3) + 0.85 * fbm(x * 0.065, y * 0.065, 7.0, 4)
    # Gentle rocky landing bench at (0, 0, ARARAT_Z) for the ark (crisp outside the keel pad)
    e = math.sqrt((x / 17.5) ** 2 + ((y + 0.5) / 6.2) ** 2)
    m = 1.0 - smoothstep(0.95, 1.65, e)
    return lerp(h, ARARAT_Z + 0.06 * fbm(x * 0.35, y * 0.35, 5.0, 2), m)


ARARAT_Z = 3.0


def build_shot5_distant_mountains(mat):
    """High-resolution irregular craggy mountain ridge rising out of the water across from the ark (Shot 5)."""
    nx, ny = 150, 110
    xs = np.linspace(-230.0, 110.0, nx)
    ys = np.linspace(-330.0, -135.0, ny)

    def hfn(x, y):
        # Asymmetric irregular alpine ridge with multiple craggy peaks & saddles (never a cone!)
        h = -10.0
        # Main jagged peak massif (elongated diagonally along a rocky spine)
        u1 = (x + 88.0) * 0.85 + (y + 225.0) * 0.52
        v1 = -(x + 88.0) * 0.52 + (y + 225.0) * 0.85
        h += 54.0 * math.exp(-((u1 / 52.0) ** 2 + (v1 / 28.0) ** 2) ** 0.78)
        # Jagged lower shoulder peak to the right
        u2 = (x + 12.0) * 0.90 - (y + 245.0) * 0.43
        v2 = (x + 12.0) * 0.43 + (y + 245.0) * 0.90
        h += 38.0 * math.exp(-((u2 / 46.0) ** 2 + (v2 / 26.0) ** 2) ** 0.80)
        # Far left rocky crag rising from the water
        u3 = (x + 158.0) * 0.78 - (y + 210.0) * 0.62
        v3 = (x + 158.0) * 0.62 + (y + 210.0) * 0.78
        h += 34.0 * math.exp(-((u3 / 40.0) ** 2 + (v3 / 24.0) ** 2) ** 0.80)
        # Foreground rocky promontory spur
        h += 18.0 * math.exp(-(((x + 52.0) / 36.0) ** 2 + ((y + 185.0) / 22.0) ** 2) ** 0.85)
        up = max(h, 0.0)
        # Strong multi-scale ridged rocky erosion just like Mount Ararat in Shot 4
        r1 = ridged(x * 0.016 + 4.2, y * 0.016 - 1.7, 5) - 0.52
        r2 = ridged(x * 0.045 - 2.1, y * 0.045 + 3.4, 4) - 0.52
        h += min(up * 0.34, 16.0) * r1 + min(up * 0.14, 5.5) * r2
        h += 3.0 * fbm(x * 0.022, y * 0.022, 1.5, 4)
        # Smooth sink below water around the outer boundary of this patch
        bx = min(smoothstep(-230.0, -195.0, x), 1.0 - smoothstep(75.0, 110.0, x))
        by = min(smoothstep(-330.0, -295.0, y), 1.0 - smoothstep(-165.0, -135.0, y))
        return lerp(-6.0, h, bx * by)

    verts = [(float(x), float(y), hfn(float(x), float(y))) for y in ys for x in xs]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
             for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("DistantPeaks")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return link(bpy.data.objects.new("DistantPeaks", me))


def build_ararat_env():
    fresh = (SHOT == 6)
    rock = mat_rock("MountainRock", snow_z=45.0, wet_z=1.3, moss=0.45, wet_fresh=fresh)
    terr = make_terrain("Ararat", 1400.0, 320, ararat_height, rock, a=0.06)
    if SHOT == 5:
        build_shot5_distant_mountains(rock)
    wmat = mat_water("CalmWater", (0.008, 0.025, 0.040), rough=0.035, rscale=0.35, rstr=0.045, speed=0.28)
    mb = MB()
    mb.add([(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], [(0, 1, 2, 3)])
    water = mb.build("Water", [wmat], recalc=False)
    rng = np.random.default_rng(5)
    pts = []
    for i in range(42 if fresh else 55):
        x = rng.uniform(-45, 45)
        y = rng.uniform(-12, 38)
        if (x / 17.5) ** 2 + ((y + 0.5) / 5.2) ** 2 < 1.0 or (abs(x) < 15 and -11 < y < 0):
            continue
        z = ararat_height(x, y)
        if z < 0.25:
            continue
        s = (0.55 + 1.65 * rng.random() ** 2) if fresh else (0.35 + 1.45 * rng.random() ** 2)
        pts.append((x, y, z - (0.48 if fresh else 0.35) * s, s))
    build_rocks(pts, rock, 9, angular=fresh)
    if LOOK.get('mist'):
        vm = mat_volume("Mist", LOOK['mist'], (0.90, 0.94, 1.0), 0.35,
                        mist_H=LOOK.get('mist_H', 0.72), z0=-0.1, noise_amt=0.95, nscale=0.024)
        add_volume_box("MistVolume", (-280, -260, -0.3), (280, 280, LOOK.get('mist_top', 3.0)), vm)
    return terr, water


def build_haze():
    if LOOK.get('haze'):
        vm = mat_volume("Haze", LOOK['haze'], LOOK['haze_col'], 0.55)
        add_volume_box("HazeVolume", (-220, -220, -15), (220, 240, 75), vm)


# =============================================================================
# The dove: sculpted slender body, arched neck, small head, beak, feathered wings & tail
# =============================================================================
def _loft_rings(bm, rings, mat=0, cap_start=True, cap_end=True):
    """Loft a list of (center_vec, rx_vec, ry_vec, a, b) or explicit vertex rings."""
    rv = [[bm.verts.new(p) for p in ring] for ring in rings]
    m = len(rv[0])
    for i in range(len(rv) - 1):
        for k in range(m):
            k2 = (k + 1) % m
            f = bm.faces.new((rv[i][k], rv[i][k2], rv[i + 1][k2], rv[i + 1][k]))
            f.material_index = mat
    if cap_start:
        c0 = sum((v.co for v in rv[0]), Vector()) / m
        vc = bm.verts.new(c0)
        for k in range(m):
            f = bm.faces.new((rv[0][(k + 1) % m], rv[0][k], vc))
            f.material_index = mat
    if cap_end:
        c1 = sum((v.co for v in rv[-1]), Vector()) / m
        vc = bm.verts.new(c1)
        for k in range(m):
            f = bm.faces.new((rv[-1][k], rv[-1][(k + 1) % m], vc))
            f.material_index = mat


def _feather_blade(bm, p0, dir_v, side_v, up_v, length, width, arch=0.004, thick=0.0020, mat=0):
    """Build a soft, plump, rounded-tip overlapping feather (never spiky)."""
    steps = 9
    rings = []
    for i in range(steps):
        s = i / (steps - 1)
        # Soft full oval paddle shape with a smooth rounded tip (sqrt semicircle at tip!)
        if s < 0.72:
            w = width * (0.62 + 0.38 * math.sin(math.pi * 0.5 * (s / 0.72)))
        else:
            u = (s - 0.72) / 0.28
            w = width * math.sqrt(max(0.01, 1.0 - u * u))
        t = thick * (0.45 + 0.55 * (1.0 - s * 0.85))
        c = p0 + dir_v * (s * length) + up_v * (arch * math.sin(math.pi * s))
        rings.append([
            c - side_v * w,
            c - side_v * (w * 0.5) + up_v * t,
            c + side_v * (w * 0.5) + up_v * t,
            c + side_v * w,
            c + side_v * (w * 0.5) - up_v * (t * 0.85),
            c - side_v * (w * 0.5) - up_v * (t * 0.85),
        ])
    _loft_rings(bm, rings, mat=mat, cap_start=True, cap_end=True)


def build_dove():
    """Authentic white dove: plump round chest, short neck, small round head, short beak, soft overlapping wings."""
    root = link(bpy.data.objects.new("Dove", None))
    m_f = mat_feather("Feather")
    m_b = mat_simple("Beak", (0.30, 0.23, 0.21), rough=0.32)
    m_e = mat_simple("Eye", (0.008, 0.008, 0.010), rough=0.08)
    m_l = mat_olive_leaf("OliveLeaf")
    m_t = mat_simple("Twig", (0.11, 0.075, 0.042), rough=0.78)
    m_foot = mat_simple("Foot", (0.46, 0.24, 0.22), rough=0.52)

    # --- Plump dove body + very short tucked neck + small round head ---
    # Profile slices: (x, z_center, ry_halfwidth, rz_up, rz_down)
    slices = [
        (-0.108,  0.004, 0.010, 0.008, 0.008),   # tail base
        (-0.082,  0.006, 0.025, 0.018, 0.016),   # rump
        (-0.045,  0.008, 0.042, 0.032, 0.032),   # rear torso
        ( 0.000,  0.008, 0.052, 0.038, 0.044),   # full mid body
        ( 0.042,  0.012, 0.053, 0.038, 0.047),   # plump round dove chest!
        ( 0.072,  0.026, 0.042, 0.031, 0.038),   # upper chest curve
        ( 0.088,  0.046, 0.029, 0.025, 0.026),   # very short tucked neck
        ( 0.095,  0.062, 0.024, 0.022, 0.021),   # head base
        ( 0.102,  0.074, 0.022, 0.022, 0.020),   # round dove back-head
        ( 0.110,  0.077, 0.021, 0.021, 0.019),   # small round crown
        ( 0.118,  0.075, 0.018, 0.017, 0.016),   # gentle forehead
        ( 0.124,  0.072, 0.012, 0.011, 0.010),   # face taper
        ( 0.128,  0.070, 0.007, 0.006, 0.006),   # beak base
    ]
    seg = 22
    rings = []
    for (x, zc, ry, rzu, rzd) in slices:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ca, sa = math.cos(a), math.sin(a)
            rz = rzu if sa >= 0 else rzd
            ring.append(Vector((x, ry * ca, zc + rz * sa)))
        rings.append(ring)
    bm = bmesh.new()
    _loft_rings(bm, rings, mat=0, cap_start=True, cap_end=True)

    # --- Short delicate dove beak (1.6 cm long, subtle soft taper) ---
    beak_slices = [
        (0.125, 0.0702, 0.0062, 0.0052, 0.0042),
        (0.132, 0.0695, 0.0044, 0.0038, 0.0030),
        (0.138, 0.0680, 0.0024, 0.0022, 0.0016),
        (0.143, 0.0662, 0.0008, 0.0009, 0.0006),
    ]
    brings = []
    for (x, zc, ry, rzu, rzd) in beak_slices:
        ring = []
        for k in range(10):
            a = 2 * math.pi * k / 10
            ca, sa = math.cos(a), math.sin(a)
            ring.append(Vector((x, ry * ca, zc + (rzu if sa >= 0 else rzd) * sa)))
        brings.append(ring)
    _loft_rings(bm, brings, mat=1, cap_start=True, cap_end=True)

    # --- Small glossy dark eyes on sides of the small round head ---
    for sgn in (-1, 1):
        before = set(bm.faces)
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.0044,
                                  matrix=Matrix.Translation((0.114, sgn * 0.0172, 0.076)))
        for f in set(bm.faces) - before:
            f.material_index = 2

    # --- Medium cohesive dove tail (7 broad, soft-rounded overlapping feathers) ---
    for i in range(7):
        u = (i - 3) / 3.0
        ang = u * 0.18
        ln = 0.125 * (1.0 - 0.08 * abs(u))
        dir_v = Vector((-math.cos(ang), math.sin(ang), -0.09)).normalized()
        up_v = Vector((0.0, 0.0, 1.0))
        side_v = dir_v.cross(up_v).normalized()
        p0 = Vector((-0.084, u * 0.013, 0.006 + (3 - abs(i - 3)) * 0.0012))
        _feather_blade(bm, p0, dir_v, side_v, up_v, ln, 0.0175, arch=0.004, thick=0.0018, mat=0)

    # --- Delicate legs & splayed toes resting cleanly on the perch (z = -0.054) ---
    for sgn in (-1, 1):
        before = set(bm.faces)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0029, radius2=0.0021, depth=0.032,
                              matrix=Matrix.Translation((0.012, sgn * 0.017, -0.038)) @ Matrix.Rotation(math.radians(-8), 4, 'Y'))
        for ang, ln in ((0.0, 0.022), (0.45, 0.018), (-0.45, 0.018)):
            bmesh.ops.create_cone(
                bm, cap_ends=True, segments=5, radius1=0.0017, radius2=0.0010, depth=ln,
                matrix=Matrix.Translation((0.015 + 0.5 * ln * math.cos(ang),
                                           sgn * 0.017 + 0.5 * ln * math.sin(ang), -0.053))
                @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'Y'))
        for f in set(bm.faces) - before:
            f.material_index = 3

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj_from_bm("DoveBody", bm, [m_f, m_b, m_e, m_foot], parent=root)

    # --- Soft rounded overlapping dove wings (ZERO comb/spikes, folds smoothly along flanks!) ---
    wings = []
    for sgn in (1, -1):
        bm = bmesh.new()
        # Smooth, plump, convex inner wing covert shell (rounded top & bottom for smooth folded silhouette!)
        w_slices = [
            (0.000,  0.048, -0.068,  0.014, -0.011),
            (0.055,  0.055, -0.088,  0.016, -0.012),
            (0.120,  0.052, -0.094,  0.014, -0.010),
            (0.185,  0.038, -0.082,  0.010, -0.007),
            (0.245,  0.018, -0.058,  0.006, -0.004),
            (0.290, -0.002, -0.032,  0.003, -0.002),
        ]
        wrings = []
        for (yy, xf, xb, zu, zd) in w_slices:
            xc = 0.5 * (xf + xb)
            hx = 0.5 * (xf - xb)
            y = sgn * yy
            ring = []
            for k in range(14):
                a = 2 * math.pi * k / 14
                ca, sa = math.cos(a), math.sin(a)
                zz = zu * sa if sa >= 0 else -zd * sa
                ring.append(Vector((xc + hx * ca, y, zz + 0.008 * math.sin(math.pi * yy / 0.30))))
            wrings.append(ring)
        _loft_rings(bm, wrings, mat=0, cap_start=True, cap_end=True)

        # 12 broad, soft rounded overlapping feathers forming ONE continuous graceful dove wing contour
        for fi in range(12):
            t = fi / 11.0
            y_base = sgn * lerp(0.020, 0.235, t)
            x_base = lerp(-0.048, -0.005, t)
            z_base = 0.006 * math.sin(math.pi * lerp(0.020, 0.235, t) / 0.30) - 0.0007 * fi
            # Gentle unified sweep so every rounded feather overlaps its neighbor seamlessly (no comb gaps!)
            sweep = lerp(-1.28, -0.26, t ** 1.2)
            dir_v = Vector((math.sin(sweep), sgn * math.cos(sweep), lerp(-0.015, 0.025, t))).normalized()
            up_v = Vector((0.0, 0.0, 1.0))
            side_v = dir_v.cross(up_v).normalized()
            flen = lerp(0.072, 0.118, math.sin(math.pi * (0.28 + 0.62 * t)))
            fwid = lerp(0.029, 0.020, t)
            _feather_blade(bm, Vector((x_base, y_base, z_base)), dir_v, side_v, up_v,
                           flen, fwid, arch=0.004, thick=0.0024, mat=0)

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        w = obj_from_bm("Wing%s" % ("L" if sgn > 0 else "R"), bm, [m_f], parent=root)
        w.location = (0.018, sgn * 0.038, 0.026)
        w.rotation_mode = 'QUATERNION'
        wings.append(w)

    # --- Fresh green olive sprig (twig + 3 lanceolate olive leaves) held in the short beak ---
    sprig = link(bpy.data.objects.new("OliveSprig", None))
    sprig.parent = root
    sprig.location = (0.139, 0.0, 0.067)
    sprig.rotation_euler = (math.radians(15), math.radians(16), math.radians(-16))

    mb = MB()
    mb.cyl((-0.010, -0.006, 0.002), (0.042, 0.026, -0.009), 0.0019, 0.0013, seg=6)
    mb.cyl((0.014, 0.007, -0.002), (0.030, -0.014, 0.004), 0.0013, 0.0009, seg=6)
    twig = mb.build("Twig", [m_t], parent=sprig)

    bm = bmesh.new()
    leaf_specs = [
        (Vector((0.038, 0.024, -0.008)), Vector((0.75, 0.60, -0.22)), 0.064, 0.013),
        (Vector((0.024, -0.010, 0.003)), Vector((0.45, -0.82, 0.25)), 0.055, 0.0115),
        (Vector((0.016, 0.011, -0.002)), Vector((0.18, 0.85, 0.42)),  0.048, 0.0105),
    ]
    for (p0, dv, ln, wd) in leaf_specs:
        d = dv.normalized()
        u = Vector((0.0, 0.0, 1.0))
        s = d.cross(u)
        if s.length < 1e-4:
            s = Vector((1.0, 0.0, 0.0))
        s.normalize()
        u = s.cross(d).normalized()
        _feather_blade(bm, p0, d, s, u, ln, wd, arch=0.006, thick=0.0012, mat=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    leaves = obj_from_bm("Leaves", bm, [m_l], smooth=True, parent=sprig)

    root.scale = (1.15, 1.15, 1.15)
    return root, wings, (leaves, twig)


def _folded_wing_quat(sgn):
    """Right-handed folded wing frame: smooth leading edge (+X) rests UP along the back, soft rounded feathers tuck close along the flank."""
    span_target = Vector((-0.96, sgn * 0.08, -0.18)).normalized()
    lead_hint = Vector((0.16, sgn * 0.26, 0.95)).normalized()
    y_ax = span_target * sgn
    # Orthogonalize leading edge (+X) against span axis so smooth front edge sits UP along the dove's shoulder/back
    x_ax = (lead_hint - y_ax * lead_hint.dot(y_ax)).normalized()
    z_ax = x_ax.cross(y_ax).normalized()
    M = Matrix((x_ax, y_ax, z_ax)).transposed()
    return M.to_quaternion()


_Q_FOLD_L = _folded_wing_quat(1)
_Q_FOLD_R = _folded_wing_quat(-1)


def pose_dove(root, wings, pos, fwd, bank, flap, fold):
    q = Vector(fwd).normalized().to_track_quat('X', 'Z')
    q = q @ Quaternion((1, 0, 0), bank)
    root.location = pos
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = q
    wl, wr = wings
    # Flying (fold=0): full-span soft rounded wings flap smoothly around X.
    # Perched (fold=1): wings retract and hug closely against the plump upper flanks cleanly above the legs!
    wl.location = (lerp(0.018, 0.026, fold), lerp(0.038, 0.033, fold), lerp(0.026, 0.041, fold))
    wr.location = (lerp(0.018, 0.026, fold), -lerp(0.038, 0.033, fold), lerp(0.026, 0.041, fold))
    wl.scale = (lerp(1.0, 0.42, fold), lerp(1.0, 0.48, fold), lerp(1.0, 0.78, fold))
    wr.scale = (lerp(1.0, 0.42, fold), lerp(1.0, 0.48, fold), lerp(1.0, 0.78, fold))
    wl.rotation_mode = 'QUATERNION'
    wr.rotation_mode = 'QUATERNION'
    wl.rotation_quaternion = Quaternion((1, 0, 0), flap).slerp(_Q_FOLD_L, fold)
    wr.rotation_quaternion = Quaternion((1, 0, 0), -flap).slerp(_Q_FOLD_R, fold)


# =============================================================================
# Shot builders - each returns update(frame)
# =============================================================================
def shot1():
    build_hill_env(False)
    build_haze()
    ark = build_ark(door_open=True)
    ark.location = (0, 0, -0.08)
    update_animals = build_ark_props(-0.08, with_ramp=True, with_animals=True, wet=0.0)
    # Slow dolly-in from wide dusk vista to heroic framing (~55% width by end)
    cpos = Keys([(1, (26.0, -68.0, 4.8)), (NF, (16.5, -46.0, 3.4))])
    ctar = Keys([(1, (-1.0, 0.0, 2.6)), (NF, (-1.0, 0.0, 2.2))])
    cover = Keys([(1, 0.72), (NF, 0.88)])
    sun = Keys([(1, LOOK['sun_str']), (NF, LOOK['sun_str'] * 0.86)])

    def update(f):
        set_cam(cpos(f), ctar(f), 38.0, vlens=1.15)
        clouds(f, (0.0025, 0.0055), cover(f))
        mist_drift(f, (0.05, 0.02))
        SUN.data.energy = sun(f)
        update_animals(f)
    return update


def shot2():
    global FLASH_LAMP
    build_hill_env(True)
    build_haze()
    ark = build_ark(door_open=False)
    ark.location = (0, 0, -0.08)
    build_ark_props(-0.08, with_ramp=False, with_animals=False, wet=0.75)
    wmat = mat_water("FloodWater", (0.018, 0.024, 0.030), rough=0.07, rscale=0.6, rstr=0.10, speed=0.8, rain=0.55)
    mb = MB()
    mb.add([(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], [(0, 1, 2, 3)])
    water = mb.build("Flood", [wmat], recalc=False)
    # Cloud lightning lamp: briefly illuminates the wet grass, hull planks & scaffolding during flashes
    FLASH_LAMP = add_sun("Lightning", (0, 0.4, 1), (0.64, 0.78, 1.0), 0.0, 8.0, shadow=False, vol_factor=0.02)
    rain_n = Rain("RainNear", 1600, 2.5, 16.0, 0.44, 0.00038, 28.0, 0.24, 1)
    rain_f = Rain("RainFar", 2200, 16.0, 68.0, 1.05, 0.00032, 32.0, 0.13, 2)
    level = Keys([(1, -6.8), (144, -2.6), (NF, -0.35)])
    cpos = Keys([(1, (26.0, -48.0, 6.2)), (NF, (17.0, -39.0, 4.4))])
    ctar = Keys([(1, (0.0, 0.0, 1.6)), (NF, (-1.0, 0.0, 1.2))])
    strikes = [(14, 0.9, (-0.35, 1, 0.34)), (70, 0.7, (0.45, 1, 0.30)), (143, 1.0, (-0.18, 1, 0.30)),
               (190, 0.65, (0.55, 1, 0.28)), (231, 0.95, (-0.45, 1, 0.32)), (270, 0.8, (0.20, 1, 0.38))]

    def update(f):
        set_cam(cpos(f), ctar(f), 32.0, vlens=1.08)
        water.location.z = level(f)
        clouds(f, (0.006, 0.012), 0.92)
        mist_drift(f, (0.14, 0.06))
        v, d = lightning(f, strikes)
        apply_flash(v, d, 3.0, lamp_dir=nrm(-0.32, -0.58, 0.75))
        water_time(f)
        rain_n.update(CAM, f, 1.0 + 0.45 * v)
        rain_f.update(CAM, f, 1.0 + 0.45 * v)
    return update


def shot3():
    global FLASH_LAMP
    build_haze()
    ark = build_ark()
    ocean_mat = mat_ocean("Ocean")
    me = bpy.data.meshes.new("OceanBase")
    ocean = link(bpy.data.objects.new("Ocean", me))
    me.materials.append(ocean_mat)
    md = ocean.modifiers.new("Ocean", 'OCEAN')
    md.geometry_mode = 'GENERATE'
    md.resolution = 20
    md.viewport_resolution = 20
    md.spatial_size = 220
    md.size = 1.0
    md.repeat_x = 2
    md.repeat_y = 2
    md.wave_scale = 3.8
    md.choppiness = 1.35
    md.wind_velocity = 28.0
    md.wave_alignment = 0.65
    md.wave_direction = 0.35
    md.damping = 0.45
    md.depth = 200.0
    md.random_seed = 7
    md.use_normals = True
    md.use_foam = True
    md.foam_coverage = 0.14
    md.foam_layer_name = "foam"
    md.time = 1.0
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ocean.evaluated_get(dg)
    m = ev.to_mesh()
    co = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3)
    cx, cy = (co[:, 0].min() + co[:, 0].max()) / 2, (co[:, 1].min() + co[:, 1].max()) / 2
    ocean.location = (-cx, -cy - 40.0, 0.0)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    mb = MB()
    mb.add([(-3000, -3000, -0.15), (3000, -3000, -0.15), (3000, 3000, -0.15), (-3000, 3000, -0.15)], [(0, 1, 2, 3)])
    mb.build("FarSea", [ocean_mat], recalc=False)
    FLASH_LAMP = add_sun("Lightning", (0, 0.4, 1), (0.68, 0.80, 1.0), 0.0, 5.0, shadow=False, vol_factor=0.04)
    rain_n = Rain("RainNear", 1600, 2.5, 16.0, 0.44, 0.00038, 28.0, 0.22, 1, wind=(0.24, 0.08))
    rain_f = Rain("RainFar", 2200, 16.0, 68.0, 1.05, 0.00032, 32.0, 0.12, 2, wind=(0.24, 0.08))
    strikes = [(30, 0.9, (0.35, 1, 0.30)), (100, 0.65, (-0.42, 1, 0.34)), (155, 1.0, (0.12, 1, 0.28)),
               (215, 0.7, (0.50, 1, 0.30)), (276, 0.95, (-0.28, 1, 0.34))]
    cxk = Keys([(1, -24.0), (NF, 14.0)])
    cyk = Keys([(1, -34.0), (NF, -31.5)])

    def heights(pts):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ocean.evaluated_get(dg)
        m = ev.to_mesh()
        c = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", c)
        ev.to_mesh_clear()
        c = c.reshape(-1, 3)
        c[:, 0] += ocean.location.x
        c[:, 1] += ocean.location.y
        out = []
        for (x, y, rr) in pts:
            msk = (c[:, 0] - x) ** 2 + (c[:, 1] - y) ** 2 < rr * rr
            out.append(float(c[msk, 2].mean()) if msk.any() else 0.0)
        return out

    def update(f):
        t = f / FPS
        md.time = 1.0 + t * 0.85
        bpy.context.view_layer.update()
        ax = -5.0 + 10.0 * (f - 1) / (NF - 1)
        camx = ax + cxk(f)
        camy = cyk(f)
        hc, hb, hs, hp, hst, hcam, hfront = heights([
            (ax, 0, 7.0), (ax + 11, 0, 4.5), (ax - 11, 0, 4.5),
            (ax, 3.0, 3.5), (ax, -3.0, 3.5), (camx, camy, 5.0), (ax, -6.5, 6.0)
        ])
        hull_z = max(hc, 0.5 * (hb + hs), hfront * 0.55) - 0.45
        ark.location = (ax, 0.0, hull_z)
        ark.rotation_mode = 'XYZ'
        ark.rotation_euler = (math.atan2(hp - hst, 6.0) * 0.72, -math.atan2(hb - hs, 22.0) * 0.90, 0.04)
        if 'ark_pos' in OCEAN_NODES:
            ap = OCEAN_NODES['ark_pos']
            ap.inputs[0].default_value = ax
            ap.inputs[1].default_value = 0.0
            ap.inputs[2].default_value = hull_z
        camz = max(5.2, hcam + 3.2)
        set_cam((camx, camy, camz), (ax, 0.0, hull_z + 1.85), 31.0, vlens=1.05)
        clouds(f, (0.008, 0.014), 0.88)
        v, d = lightning(f, strikes)
        apply_flash(v, d, 0.75)
        water_time(f)
        rain_n.update(CAM, f, 1.0 + 0.45 * v)
        rain_f.update(CAM, f, 1.0 + 0.45 * v)
    return update


def ark_on_ararat():
    ark = build_ark()
    ark.location = (0, 0, ARARAT_Z - 0.12)
    ark.rotation_euler = (math.radians(0.8), math.radians(-0.6), 0.0)
    return ark


def shot4():
    build_ararat_env()
    ark_on_ararat()
    # Ark prominent on Ararat's rocky slope, low morning mist over still water below, multiple peaks rising behind
    cpos = Keys([(1, (-30.0, -45.0, 4.6)), (NF, (-15.0, -39.0, 5.4))])
    ctar = Keys([(1, (4.0, 6.0, 5.5)), (NF, (3.0, 6.0, 5.8))])

    def update(f):
        set_cam(cpos(f), ctar(f), 34.0, vlens=1.02)
        clouds(f, (0.0015, 0.003), None)
        water_time(f)
        for ob in bpy.data.objects:
            if ob.name == "MistVolume":
                mpn = ob.active_material.node_tree.nodes.get('vol_map')
                if mpn:
                    mpn.inputs['Location'].default_value = (-0.08 * f, 0.02 * f, 0.0)
    return update


def shot5():
    build_ararat_env()
    ark = ark_on_ararat()
    dove, wings, leafparts = build_dove()
    bpy.context.view_layer.update()
    AM = ark.matrix_world.copy()
    wx = 0.0
    # Perched solidly ON the wooden sill (sill top is z=2.265; dove toes sit at local -0.054*1.15 = -0.062 -> z=2.326)
    dkeys = Keys([
        (1,   (wx, -1.97, 2.326)),
        (16,  (wx, -2.01, 2.330)),
        (32,  (wx - 0.3, -3.4, 2.80)),
        (60,  (wx - 1.5, -6.5, 3.65)),
        (95,  (wx - 2.9, -9.8, 4.55)),
        (130, (wx - 3.6, -11.4, 5.10)),
        (152, (wx - 2.6, -11.8, 5.20)),
        (175, (wx - 1.6, -10.8, 4.85)),
        (205, (wx - 1.5, -8.3, 4.05)),
        (235, (wx - 1.45, -5.6, 3.22)),
        (252, (wx - 1.15, -3.9, 2.75)),
        (268, (wx - 0.52, -2.75, 2.48)),
        (278, (wx - 0.08, -2.14, 2.36)),
        (NF,  (wx, -1.99, 2.326)),
    ])

    def dpos(f):
        return AM @ dkeys(clamp(f, 1, NF))

    cpos = Keys([
        (1,   (1.90, -4.00, 2.68)),
        (144, (0.60, -7.20, 4.55)),
        (240, (0.95, -4.00, 2.80)),
        (NF,  (0.24, -3.02, 2.52)),
    ])
    lens = Keys([(1, 42.0), (144, 58.0), (240, 48.0), (NF, 56.0)])
    vlens_k = Keys([(1, 1.05), (144, 1.45), (240, 1.10), (NF, 0.96)])
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = dove
    cam_data.dof.aperture_fstop = 5.6
    out_head = (AM.to_3x3() @ Vector((0.35, -0.94, 0.0))).normalized()
    # Classic 3/4 side profile facing right-front so head, beak, olive sprig, sleek body, folded wing & tail all read!
    end_head = (AM.to_3x3() @ Vector((0.92, -0.39, 0.0))).normalized()

    def target(f):
        acc, wsum = Vector((0, 0, 0)), 0.0
        for k in range(-18, 19, 2):
            w = math.exp(-(k / 9.0) ** 2)
            acc += dpos(f + k) * w
            wsum += w
        return acc / wsum

    def update(f):
        p = dpos(f)
        vel = (dpos(f + 0.5) - dpos(f - 0.5)) * FPS
        acc = (dpos(f + 1) - 2 * p + dpos(f - 1)) * FPS * FPS
        sp = vel.length
        if f < 20:
            fwd = out_head
        elif sp > 0.35:
            fwd = vel.normalized()
        else:
            fwd = end_head
        if f >= 270:
            fwd = fwd.lerp(end_head, ease((f - 270) / 14.0)).normalized()
        lat = acc - fwd * acc.dot(fwd)
        side = Vector((0, 0, 1)).cross(fwd).normalized()
        bank = clamp(-lat.dot(side) / 18.0, -0.65, 0.65) if (24 < f < 272 and sp > 0.8) else 0.0
        t = f / FPS
        if f < 16:
            amp, fold = 0.0, 1.0
        elif f < 25:
            amp, fold = 0.9, 1.0 - ease((f - 16) / 9.0)
        elif f > 279:
            amp, fold = 0.0, ease((f - 279) / 7.0)
        else:
            glide = 0.35 if (125 < f < 158) else 1.0
            amp, fold = 0.88 * glide, 0.0
        if 266 <= f <= 280:
            amp = 0.95
        flap = amp * 0.72 * math.sin(2 * math.pi * 4.2 * t) + (0.28 if 266 <= f <= 280 else 0.14)
        pose_dove(dove, wings, p, fwd, bank, flap, fold)
        for o in leafparts:
            o.hide_render = f < 165
        cp = AM @ cpos(f)
        blend = smoothstep(258, 288, f)
        tgt = target(f).lerp(AM @ Vector((0.04, -1.99, 2.365)), blend)
        set_cam(cp, tgt, lens(f), vlens=vlens_k(f))
        cam_data.dof.aperture_fstop = lerp(8.0, 4.8, smoothstep(225, 288, f))
        clouds(f, (0.0015, 0.003), None)
        water_time(f)
    return update


def shot6():
    build_ararat_env()
    build_haze()
    ark_on_ararat()
    # Patchy high cloud shadow occluder for subtle golden light shafts
    m, nt = new_mat("CloudShadow")
    sset(m, 'surface_render_method', 'DITHERED')
    sset(m, 'use_transparent_shadow', True)
    P = nt.tc().outputs['Object']
    n = nt.noise(nt.vec('MULTIPLY', P, (1.0, 1.0, 0.0)), 0.014, 3.0, 0.55).outputs['Fac']
    S = LOOK['sun_dir']
    hole = Vector((0, 0, 5)) + S * ((52.0 - 5.0) / S.z)
    dd = nt.vmath('LENGTH', nt.vec('SUBTRACT', nt.vec('MULTIPLY', P, (1, 1, 0)), (hole.x, hole.y, 0))).outputs['Value']
    keep = nt.mul(nt.sstep(n, 0.52, 0.62), nt.sstep(dd, 22.0, 48.0))
    finish(m, nt, nt.mixshader(keep, nt.transparent(), nt.bsdf(Base_Color=(0.5, 0.5, 0.5))), fog=False)
    mb = MB()
    mb.add([(-500, -500, 52), (500, -500, 52), (500, 500, 52), (-500, 500, 52)], [(0, 1, 2, 3)])
    occ = mb.build("CloudShadowPlane", [m], recalc=False)
    occ.visible_camera = False
    sset(occ, 'visible_diffuse', False)
    sset(occ, 'visible_glossy', False)
    sset(occ, 'visible_volume_scatter', False)
    # Ark prominent in foreground, camera slowly rising to reveal full rainbow across sunlit clouds & blue sky
    cpos = Keys([(1, (-16.0, -35.0, 3.8)), (NF, (-8.0, -40.0, 13.5))])
    ctar = Keys([(1, (0.0, 0.0, 5.2)), (NF, (0.0, 14.0, 16.5))])
    lens = Keys([(1, 30.0), (NF, 23.0)])
    cover = Keys([(1, 0.60), (NF, 0.48)])
    sun = Keys([(1, 5.6), (160, 8.2), (NF, 8.8)])
    rb = Keys([(1, 0.14), (140, 0.85), (NF, 0.92)])

    def update(f):
        set_cam(cpos(f), ctar(f), lens(f), vlens=1.02)
        clouds(f, (0.002, 0.004), cover(f))
        SUN.data.energy = sun(f)
        W['rainbow'].outputs[0].default_value = rb(f)
        water_time(f)
    return update


# =============================================================================
# Build and render
# =============================================================================
print("Building shot %d (%s, %d%%) ..." % (SHOT, "9:16" if VERTICAL else "16:9", RES_PCT))
UPDATE = {1: shot1, 2: shot2, 3: shot3, 4: shot4, 5: shot5, 6: shot6}[SHOT]()
BUILD_S = time.time() - T_START
print("Scene built in %.1f s" % BUILD_S)

os.makedirs(OUT, exist_ok=True)
times = []
for f in FRAMES:
    t0 = time.time()
    scene.frame_set(f)
    UPDATE(f)
    r.filepath = os.path.join(OUT, "shot%d_%04d.png" % (SHOT, f))
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    times.append(dt)
    print("SHOT %d FRAME %d: %.2f s  -> %s" % (SHOT, f, dt, r.filepath), flush=True)
if times:
    print("SHOT %d: %d frames, average %.2f s per frame (first frame includes shader compile), "
          "build %.1f s, total %.1f s" % (SHOT, len(times), sum(times) / len(times), BUILD_S,
                                          time.time() - T_START))
