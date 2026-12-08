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
    1: dict(sun_dir=nrm(-0.82, -0.34, 0.17), sun_col=(1.0, 0.50, 0.14), sun_str=8.2, sun_angle=1.2,
            sky_glow_dir=nrm(-0.84, 0.52, 0.08), break_amt=0.52, glow_pow=9.0,
            horizon=(0.030, 0.036, 0.058), zenith=(0.006, 0.011, 0.028), glow=(3.4, 1.15, 0.22),
            fog_sun=(0.35, 0.14, 0.04), fog_start=95.0, fog_density=0.0012, fog_h0=-8.0, fog_H=26.0,
            cloud_dark=(0.008, 0.011, 0.022), cloud_lit=(0.042, 0.052, 0.078), cloud_sun=(3.2, 0.95, 0.18),
            cover=0.78, cloud_scale=0.52, cloud_opacity=0.97, flash_col=(1.4, 1.5, 2.0),
            exposure=0.0, haze=0.00035, haze_col=(1.0, 0.78, 0.50), vol_end=220.0),
    2: dict(sun_dir=nrm(-0.45, -0.55, 0.65), sun_col=(0.56, 0.66, 0.84), sun_str=1.9, sun_angle=4.5,
            horizon=(0.038, 0.048, 0.065), zenith=(0.009, 0.013, 0.023), glow=(0.0, 0.0, 0.0),
            fog_sun=(0.0, 0.0, 0.0), fog_start=75.0, fog_density=0.0024, fog_h0=-10.0, fog_H=28.0,
            cloud_dark=(0.011, 0.015, 0.024), cloud_lit=(0.054, 0.064, 0.084), cloud_sun=(0, 0, 0),
            cover=0.92, cloud_scale=0.66, cloud_opacity=1.0, flash_col=(1.6, 1.9, 2.8),
            exposure=0.22, haze=0.0004, haze_col=(0.68, 0.76, 0.88), vol_end=180.0),
    3: dict(sun_dir=nrm(-0.52, -0.60, 0.45), sun_col=(0.72, 0.82, 0.96), sun_str=3.0, sun_angle=4.0,
            horizon=(0.044, 0.060, 0.082), zenith=(0.010, 0.015, 0.026), glow=(0.28, 0.34, 0.44),
            fog_sun=(0.07, 0.09, 0.12), fog_start=80.0, fog_density=0.0020, fog_h0=0.0, fog_H=35.0,
            cloud_dark=(0.011, 0.016, 0.026), cloud_lit=(0.068, 0.082, 0.105), cloud_sun=(0.15, 0.19, 0.25),
            cover=0.88, cloud_scale=0.65, cloud_opacity=1.0, flash_col=(1.6, 1.9, 2.8),
            exposure=0.20, haze=0.00038, haze_col=(0.72, 0.80, 0.90), vol_end=180.0),
    4: dict(sun_dir=nrm(-0.76, -0.46, 0.28), sun_col=(1.0, 0.83, 0.60), sun_str=5.8, sun_angle=1.5,
            horizon=(0.24, 0.31, 0.40), zenith=(0.042, 0.118, 0.295), glow=(0.85, 0.56, 0.28),
            fog_sun=(0.28, 0.19, 0.10), fog_start=115.0, fog_density=0.0014, fog_h0=0.0, fog_H=20.0,
            cloud_dark=(0.16, 0.20, 0.27), cloud_lit=(0.86, 0.82, 0.76), cloud_sun=(0.65, 0.44, 0.20),
            cover=0.46, cloud_scale=0.46, cloud_opacity=0.88, flash_col=(0, 0, 0),
            exposure=0.0, haze=0.0, haze_col=(1, 1, 1), vol_end=240.0, mist=0.022, mist_H=0.72, mist_top=3.0),
    5: dict(sun_dir=nrm(-0.65, -0.58, 0.42), sun_col=(1.0, 0.88, 0.70), sun_str=5.6, sun_angle=1.8,
            horizon=(0.26, 0.35, 0.46), zenith=(0.042, 0.140, 0.370), glow=(0.60, 0.44, 0.26),
            fog_sun=(0.22, 0.16, 0.09), fog_start=105.0, fog_density=0.0013, fog_h0=0.0, fog_H=18.0,
            cloud_dark=(0.20, 0.25, 0.34), cloud_lit=(0.95, 0.90, 0.84), cloud_sun=(0.55, 0.38, 0.20),
            cover=0.42, cloud_scale=0.46, cloud_opacity=0.85, flash_col=(0, 0, 0),
            exposure=0.0, haze=0.0, haze_col=(1, 1, 1), vol_end=200.0, mist=0.006, mist_H=0.65, mist_top=2.5),
    6: dict(sun_dir=nrm(-0.74, -0.54, 0.22), sun_col=(1.0, 0.62, 0.22), sun_str=8.2, sun_angle=1.3,
            horizon=(0.22, 0.32, 0.46), zenith=(0.022, 0.105, 0.420), glow=(1.10, 0.62, 0.20),
            fog_sun=(0.32, 0.18, 0.06), fog_start=130.0, fog_density=0.0010, fog_h0=0.0, fog_H=22.0,
            cloud_dark=(0.11, 0.16, 0.28), cloud_lit=(1.45, 1.02, 0.56), cloud_sun=(1.25, 0.68, 0.22),
            cover=0.56, cloud_scale=0.42, cloud_opacity=0.92, flash_col=(0, 0, 0),
            exposure=0.0, haze=0.00055, haze_col=(1.0, 0.80, 0.48), vol_end=220.0, mist=0.0,
            rainbow=True),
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
    nt.put(go.inputs[0], nt.mixshader(f, gi.outputs[0], em))
    return g


FOG = build_fog_group(LOOK)


def finish(m, nt, shader, fog=True, volume=None):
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


# =============================================================================
# Materials
# =============================================================================
def mat_wood(name, row_axis, along_axis, row_w, plank_len, colA, colB, rough=0.62, seam_w=0.012,
             tar_z=None, wet=0.0, dirt=0.45, bump=0.38, var=0.35):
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
L, BW, HH = 30.0, 5.0, 2.0          # 300 : 50 : 30 cubits  (hull + cabin = 3.4)
CAB_Y, CAB_Z0, CAB_Z1 = 1.9, 1.95, 2.85
ROOF_Y, RIDGE_Z = 2.3, 3.45
WIN_XS = [-11.2 + 1.6 * k for k in range(15)]
WIN_Z, WIN_W, WIN_H = 2.43, 0.42, 0.32
WET = {2: 0.75, 3: 0.95}.get(SHOT, 0.0)


def hull_profile(x):
    t = abs(x) / (L / 2)
    zb = 1.5 * ((t - 0.70) / 0.30) ** 2 if t > 0.70 else 0.0
    zd = HH + 0.55 * ((t - 0.6) / 0.4) ** 2 if t > 0.6 else HH
    hw = BW / 2 * (1 - 0.72 * ((t - 0.70) / 0.30) ** 2) if t > 0.70 else BW / 2
    return zb, zd, hw


def hull_ring(x):
    zb, zd, hw = hull_profile(x)
    r = min(0.55, (zd - zb) * 0.4, hw * 0.6)
    port = [(hw - r, zb)]
    for k in range(1, 6):
        a = -math.pi / 2 + k * (math.pi / 2) / 5
        port.append((hw - r + r * math.cos(a), zb + r + r * math.sin(a)))
    for s in (0.33, 0.66, 1.0):
        port.append((hw * (1 + 0.04 * s), zb + r + s * (zd - zb - r)))
    ring = [(0.0, zb)] + port + [(0.0, zd)] + [(-y, z) for (y, z) in reversed(port)]
    return ring, zb, zd, hw


def side_y(x, z):
    zb, zd, hw = hull_profile(x)
    r = min(0.55, (zd - zb) * 0.4, hw * 0.6)
    s = clamp((z - zb - r) / max(zd - zb - r, 1e-3))
    return hw * (1 + 0.04 * s)


def build_ark():
    root = link(bpy.data.objects.new("Ark", None))
    m_hull = mat_wood("HullWood", (0, 0, 1), (1, 0, 0), 0.2, 3.6, (0.20, 0.11, 0.05), (0.42, 0.26, 0.12),
                      tar_z=0.72, wet=WET, dirt=0.45)
    m_deck = mat_wood("DeckWood", (0, 1, 0), (1, 0, 0), 0.22, 3.0, (0.22, 0.14, 0.07), (0.40, 0.27, 0.14),
                      wet=WET, dirt=0.35)
    m_cab = mat_wood("CabinWood", (1, 0, 0), (0, 0, 1), 0.24, 1.6, (0.24, 0.15, 0.08), (0.46, 0.31, 0.17),
                     wet=WET, dirt=0.35)
    m_roof = mat_wood("RoofWood", (0, 0, 1), (1, 0, 0), 0.16, 0.55, (0.13, 0.09, 0.06), (0.30, 0.22, 0.14),
                      wet=WET, dirt=0.55, bump=0.5, seam_w=0.016)
    m_beam = mat_wood("BeamWood", (0, 0, 1), (1, 0, 0), 0.5, 6.0, (0.12, 0.070, 0.036), (0.25, 0.15, 0.075),
                      wet=WET, dirt=0.55, seam_w=0.004)
    m_door = mat_wood("DoorWood", (1, 0, 0), (0, 0, 1), 0.26, 2.0, (0.18, 0.11, 0.06), (0.35, 0.22, 0.12),
                      wet=WET, dirt=0.3)
    m_dark = mat_simple("WindowDark", (0.010, 0.008, 0.006), rough=0.9)

    # --- hull (lofted rings) ----------------------------------------------
    N = 121
    xs = [-L / 2 + L * i / (N - 1) for i in range(N)]
    verts, faces, mats = [], [], []
    M = None
    for x in xs:
        ring, zb, zd, hw = hull_ring(x)
        M = len(ring)
        verts += [(x, y, z) for (y, z) in ring]
    ring0, _, _, _ = hull_ring(0.0)
    top_i = ring0.index((0.0, HH))
    deck_k = {top_i - 1, top_i}
    for i in range(N - 1):
        for k in range(M):
            k2 = (k + 1) % M
            a, b = i * M + k, i * M + k2
            faces.append((a, b, b + M, a + M))
            mats.append(1 if k in deck_k else 0)
    faces.append(tuple(range(M)))
    mats.append(0)
    faces.append(tuple((N - 1) * M + k for k in range(M)))
    mats.append(0)
    mb = MB()
    mb.v, mb.f, mb.m = verts, [list(f) for f in faces], mats
    mb.build("Hull", [m_hull, m_deck], smooth=True, sharp=35, parent=root)

    # --- cabin with recessed windows -------------------------------------
    mb = MB()
    mb.box((0, 0, (CAB_Z0 + CAB_Z1) / 2), (25.0, 2 * CAB_Y, CAB_Z1 - CAB_Z0))
    cabin = mb.build("Cabin", [m_cab], parent=root)
    mb = MB()
    for x in WIN_XS:
        for sgn in (-1, 1):
            mb.box((x, sgn * (CAB_Y - 0.075), WIN_Z), (WIN_W, 0.75, WIN_H))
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

    # --- roof, gables, ridge, window frames, ribs, rails, door -----------
    slope = math.atan2(RIDGE_Z - CAB_Z1, ROOF_Y)
    run = math.hypot(ROOF_Y, RIDGE_Z - CAB_Z1)
    mb = MB()
    for sgn in (-1, 1):
        c = Vector((0, sgn * ROOF_Y / 2, (CAB_Z1 + RIDGE_Z) / 2 + 0.04))
        mb.box(c, (26.2, run + 0.08, 0.08), rot=Quaternion((1, 0, 0), sgn * slope))
    mb.build("Roof", [m_roof], parent=root)

    mb = MB()
    for sx in (-12.5, 12.5):
        th = 0.08
        pts = []
        for dx in (-th / 2, th / 2):
            pts += [(sx + dx, -CAB_Y, CAB_Z1), (sx + dx, CAB_Y, CAB_Z1),
                    (sx + dx, 0.0, RIDGE_Z - 0.02)]
        mb.add(pts, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], 0)
    mb.build("Gables", [m_cab], parent=root)

    mb = MB()
    mb.box((0, 0, RIDGE_Z + 0.06), (26.4, 0.2, 0.16))
    for x in WIN_XS:
        for sgn in (-1, 1):
            y = sgn * (CAB_Y + 0.03)
            mb.box((x, y, WIN_Z + WIN_H / 2 + 0.035), (WIN_W + 0.16, 0.07, 0.07))
            mb.box((x - WIN_W / 2 - 0.035, y, WIN_Z), (0.07, 0.07, WIN_H + 0.1))
            mb.box((x + WIN_W / 2 + 0.035, y, WIN_Z), (0.07, 0.07, WIN_H + 0.1))
            mb.box((x, sgn * (CAB_Y + 0.07), WIN_Z - WIN_H / 2 - 0.03), (WIN_W + 0.22, 0.15, 0.05))
    for x in (-12.45, 12.45):
        for sgn in (-1, 1):
            mb.box((x, sgn * (CAB_Y - 0.02), (CAB_Z0 + CAB_Z1) / 2), (0.14, 0.14, CAB_Z1 - CAB_Z0 + 0.02))
    for x in [-10.5 + 1.5 * k for k in range(15)]:
        if -7.9 < x < -4.4:
            continue
        for sgn in (-1, 1):
            z0, z1 = 0.35, HH - 0.12
            y = sgn * (side_y(x, (z0 + z1) / 2) + 0.03)
            mb.box((x, y, (z0 + z1) / 2), (0.16, 0.08, z1 - z0))
    for sgn in (-1, 1):
        y = sgn * (side_y(0, 1.05) + 0.045)
        mb.box((0, y, 1.05), (21.5, 0.09, 0.11))
    mb.build("Beams", [m_beam], parent=root)

    # deck-edge rub rail all the way around
    pts = []
    n = 90
    for i in range(n):
        x = -L / 2 + 0.05 + (L - 0.1) * i / (n - 1)
        _, zd, _ = hull_profile(x)
        pts.append(Vector((x, -(side_y(x, zd) + 0.06), zd - 0.09)))
    pts += [Vector((p.x, -p.y, p.z)) for p in reversed(pts)]
    mb = MB()
    m_ = len(pts)
    vv = []
    for i, p in enumerate(pts):
        tng = (pts[(i + 1) % m_] - pts[i - 1])
        tng.z = 0
        tng.normalize()
        side = tng.cross(Vector((0, 0, 1))).normalized()
        for (a, b) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vv.append(p + side * (a * 0.055) + Vector((0, 0, b * 0.07)))
    ff = []
    for i in range(m_):
        i2 = (i + 1) % m_
        for k in range(4):
            k2 = (k + 1) % 4
            ff.append((i * 4 + k, i * 4 + k2, i2 * 4 + k2, i2 * 4 + k))
    mb.add(vv, ff)
    mb.build("Rail", [m_beam], smooth=True, sharp=50, parent=root)

    # big side door (on the -Y side)
    mb = MB()
    dx0, dz0, dz1, dw = -6.2, 0.78, 1.92, 2.6
    ydoor = -(side_y(dx0, (dz0 + dz1) / 2) + 0.03)
    mb.box((dx0, ydoor, (dz0 + dz1) / 2), (dw, 0.06, dz1 - dz0), 0)
    for z in (dz0 + 0.2, (dz0 + dz1) / 2, dz1 - 0.2):
        mb.box((dx0, ydoor - 0.04, z), (dw - 0.2, 0.03, 0.09), 1)
    mb.box((dx0, ydoor - 0.03, dz1 + 0.07), (dw + 0.3, 0.12, 0.14), 1)
    mb.box((dx0, ydoor - 0.03, dz0 - 0.06), (dw + 0.3, 0.12, 0.12), 1)
    for sx in (-1, 1):
        mb.box((dx0 + sx * (dw / 2 + 0.08), ydoor - 0.03, (dz0 + dz1) / 2), (0.16, 0.12, dz1 - dz0 + 0.3), 1)
    mb.build("Door", [m_door, m_beam], parent=root)
    return root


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


def apply_flash(v, d, lamp_strength=1.5):
    W['flash'].outputs[0].default_value = v * 1.5
    fd = W['flash_dir']
    fd.inputs[0].default_value, fd.inputs[1].default_value, fd.inputs[2].default_value = d.x, d.y, d.z
    FOG.nodes['flash'].outputs[0].default_value = v * 0.2
    if FLASH_LAMP is not None:
        FLASH_LAMP.data.energy = v * lamp_strength
        aim(FLASH_LAMP, -d)


def clouds(frame, vel, cover=None):
    mp = W['cloud_map']
    mp.inputs['Location'].default_value = (vel[0] * frame, vel[1] * frame, 0.0)
    if cover is not None:
        W['cover'].outputs[0].default_value = cover


def water_time(frame):
    for node, sp in WATER_T:
        node.outputs[0].default_value = frame / FPS * sp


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


def build_hill_env(flooding=False):
    grass = mat_grass("Grass", wet=0.65 if flooding else 0.0)
    terr = make_terrain("Hill", 900.0, 300, hill_height, grass, a=0.07)
    variants = build_tree_variants()
    rng = np.random.default_rng(11)
    corridors = [((24, -64), (0, 0)), ((13, -38), (0, 0)), ((30, -52), (0, 0)), ((19, -45), (0, 0))]

    def near_corridor(px, py):
        for (a, b) in corridors:
            ax, ay = a
            bx, by = b
            t = clamp(((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2))
            if math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay))) < 10.0:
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
        s = 0.8 + 0.5 * rng.random()
        ob.location = (x, y, z - 0.4)
        ob.scale = (s, s, s * (0.9 + 0.3 * rng.random()))
        ob.rotation_euler = (0, 0, rng.random() * 6.28)
        placed += 1
    rock_mat = mat_rock("Stone", moss=0.75)
    pts = []
    for i in range(26):
        rr = 17 + 40 * rng.random()
        a = rng.random() * 2 * math.pi
        x, y = rr * math.cos(a), rr * math.sin(a)
        if near_corridor(x, y) or (x / 18) ** 2 + (y / 6) ** 2 < 1.0:
            continue
        s = 0.3 + 0.9 * rng.random() ** 2
        pts.append((x, y, hill_height(x, y) - 0.25 * s, s))
    build_rocks(pts, rock_mat, 3)
    # leftover timber pile off to one side of the ark: the work is finished
    logm = mat_wood("Logs", (0, 0, 1), (1, 0, 0), 0.07, 2.0, (0.16, 0.10, 0.06), (0.32, 0.22, 0.12), bump=0.5)
    mb = MB()
    base = Vector((-16.5, -5.8, hill_height(-16.5, -5.8)))
    k = 0
    for row, cnt in enumerate((4, 3, 2)):
        for i in range(cnt):
            y = base.y + (i - (cnt - 1) / 2) * 0.42
            z = base.z + 0.18 + row * 0.36
            mb.cyl((base.x - 2.0, y, z), (base.x + 2.0 + 0.2 * ((k % 3) - 1), y, z), 0.19, seg=10)
            k += 1
    mb.build("Timber", [logm], smooth=True, sharp=40)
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
    ark = build_ark()
    ark.location = (0, 0, -0.08)
    # Slow dolly-in from wide dusk vista to heroic framing (~55% width by end)
    cpos = Keys([(1, (26.0, -68.0, 4.8)), (NF, (16.5, -46.0, 3.4))])
    ctar = Keys([(1, (-1.0, 0.0, 2.6)), (NF, (-1.0, 0.0, 2.2))])
    cover = Keys([(1, 0.72), (NF, 0.88)])
    sun = Keys([(1, LOOK['sun_str']), (NF, LOOK['sun_str'] * 0.78)])

    def update(f):
        set_cam(cpos(f), ctar(f), 38.0, vlens=1.15)
        clouds(f, (0.0025, 0.0055), cover(f))
        SUN.data.energy = sun(f)
    return update


def shot2():
    global FLASH_LAMP
    build_hill_env(True)
    build_haze()
    ark = build_ark()
    ark.location = (0, 0, -0.08)
    wmat = mat_water("FloodWater", (0.018, 0.024, 0.030), rough=0.07, rscale=0.6, rstr=0.10, speed=0.8, rain=0.55)
    mb = MB()
    mb.add([(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)], [(0, 1, 2, 3)])
    water = mb.build("Flood", [wmat], recalc=False)
    # Cloud lightning lamp: brief, subtle cool glint without washing out the scene
    FLASH_LAMP = add_sun("Lightning", (0, 0.4, 1), (0.68, 0.80, 1.0), 0.0, 5.0, shadow=False, vol_factor=0.04)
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
        v, d = lightning(f, strikes)
        apply_flash(v, d, 0.75)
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
        (175, (wx - 0.8, -10.8, 4.85)),
        (205, (wx + 0.5, -8.2, 4.05)),
        (235, (wx + 0.6, -5.2, 3.20)),
        (262, (wx + 0.25, -3.0, 2.60)),
        (278, (wx + 0.04, -2.12, 2.36)),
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
