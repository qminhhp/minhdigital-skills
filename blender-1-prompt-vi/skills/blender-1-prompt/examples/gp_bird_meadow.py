# -*- coding: utf-8 -*-
"""2D Grease Pencil animation for Blender 5.x (Grease Pencil v3): a round orange bird on a log in a flower meadow.

The scene is built entirely by code (ellipses, curves, blades of grass): 7 Grease Pencil objects, 17 layers,
hand-drawn wobble (Noise / Thickness / Tint modifiers), Glow / Rim / Blur shader effects, blinking, breathing,
one hop, swaying grass, falling petals and a drifting perspective camera. 120 frames at 24 fps (5 seconds).

Normal use: let blender_run.py render it (it adds -o / -s / -e / -a after the script):

  python .claude/skills/blender-1-prompt/tools/blender_run.py --still 1 --out ra/khung/draft_#### \
      .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect land --pct 50
  python .../blender_run.py --frames 1-60 --out ra/khung/land/canh_#### .../gp_bird_meadow.py -- --aspect land

Script options (after the "--"):
  --aspect land|port   1920x1080 or 1080x1920 (vertical camera: framing is re-composed, nothing is cropped)
  --pct N              resolution percentage (50 = quick draft)
  --samples N          EEVEE samples per pixel (default 16; 32 is nicer)
  --nofx               switch the shader effects off     --nomod   switch the modifiers off
  --n N                number of frames in the animation (default 120)

Standalone use (without blender_run.py) is also possible; the script then renders by itself:
  blender -b --factory-startup --python gp_bird_meadow.py -- --frames 1-60 --out ra/khung/gp_land_####
  --frames A-B   render that range   --only 1,30,60   render single frames   --out PATTERN   (#### = frame number)
"""
import bpy, math, sys, os, time, random

# ---------------------------------------------------------------- command line (after "--")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    if name in argv:
        return argv[argv.index(name) + 1]
    return default

ASPECT = arg("--aspect", "land")            # land | port
PCT = int(arg("--pct", "50"))
NFR = int(arg("--n", "120"))                # number of frames (24 fps)
FR_RANGE = arg("--frames", None)            # only for standalone use
ONLY = arg("--only", None)                  # only for standalone use
OUT = arg("--out", "ra/khung/gp_%s_####" % ASPECT)
SAMPLES = int(arg("--samples", "16"))
NOFX = "--nofx" in argv
NOMOD = "--nomod" in argv
FPS = 24

random.seed(7)
TAU = math.tau

# ---------------------------------------------------------------- 2D geometry helpers (x, z)
def lerp(a, b, t):
    return a + (b - a) * t

def catmull(pts, closed, per=8):
    n = len(pts)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[0]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[-1]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            z = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, z))
    if not closed:
        out.append(pts[-1])
    return out

def ellipse(cx, cz, rx, rz, n=36, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = TAU * i / n
        x, z = rx * math.cos(a), rz * math.sin(a)
        pts.append((cx + x * c - z * s, cz + x * s + z * c))
    return pts

def blade(x0, zb, h, w, lean, n=7):
    """A pointed blade (grass, petal): base width w, height h, leaning by `lean` (quadratic curve)."""
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        cx = x0 + lean * t * t
        cz = zb + h * t
        hw = 0.5 * w * (1 - t) ** 0.85
        left.append((cx - hw, cz))
        right.append((cx + hw, cz))
    return left + right[::-1]

def petals(cx, cz, r, n=5, rot=0.0):
    out = []
    for i in range(n):
        a = rot + TAU * i / n
        px, pz = cx + math.cos(a) * r * 0.62, cz + math.sin(a) * r * 0.62
        out.append(ellipse(px, pz, r * 0.62, r * 0.42, 14, a))
    return out

def xf_pts(pts, fn):
    return [fn(x, z) for (x, z) in pts]

def rot_about(pts, cx, cz, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (z - cz) * s, cz + (x - cx) * s + (z - cz) * c) for (x, z) in pts]

# ---------------------------------------------------------------- shapes and materials
class Shape:
    def __init__(self, pts, mat, cyclic=True, rad=0.012, y=0.0):
        self.pts, self.mat, self.cyclic, self.rad, self.y = pts, mat, cyclic, rad, y

NB = 24
FILLMATS = set()
FILLCNT = [0]
MATS = {}       # name -> material
MAT_ORDER = []  # creation order

def rgba(c, a=1.0):
    return (c[0], c[1], c[2], a)

def srgb2lin(c):
    f = lambda v: (v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]))

def mk_mat(name, fill=None, stroke=None, fill_a=1.0):
    m = bpy.data.materials.new(name)
    bpy.data.materials.create_gpencil_data(m)
    g = m.grease_pencil
    if stroke is not None:
        g.show_stroke = True
        g.color = rgba(srgb2lin(stroke))
    else:
        g.show_stroke = False
    if fill is not None:
        g.show_fill = True
        g.fill_color = rgba(srgb2lin(fill), fill_a)
        FILLMATS.add(name)
    else:
        g.show_fill = False
    MATS[name] = m
    MAT_ORDER.append(name)
    return m

INK = (0.27, 0.13, 0.10)
def build_materials():
    # background
    for i in range(NB):
        t = i / (NB - 1.0)
        mk_mat("sky%d" % i, fill=(lerp(0.42, 0.90, t), lerp(0.72, 0.97, t), lerp(0.98, 1.0, t)))
    mk_mat("sun", fill=(1.0, 0.93, 0.45))
    mk_mat("cloud", fill=(1.0, 1.0, 1.0))
    mk_mat("hill1", fill=(0.62, 0.85, 0.58))
    mk_mat("hill2", fill=(0.45, 0.78, 0.45))
    mk_mat("grass_back1", fill=(0.52, 0.80, 0.34))
    mk_mat("grass_back2", fill=(0.38, 0.72, 0.30))
    mk_mat("grass_back3", fill=(0.65, 0.86, 0.38))
    mk_mat("grass_front1", fill=(0.25, 0.62, 0.25))
    mk_mat("grass_front2", fill=(0.33, 0.70, 0.27))
    mk_mat("grass_front3", fill=(0.20, 0.55, 0.30))
    mk_mat("petal_white", fill=(1.0, 1.0, 0.97))
    mk_mat("petal_yellow", fill=(1.0, 0.85, 0.2))
    mk_mat("petal_pink", fill=(1.0, 0.62, 0.72))
    mk_mat("pollen", fill=(1.0, 0.78, 0.15))
    mk_mat("stem", fill=(0.30, 0.62, 0.26))
    # wood (with outline)
    mk_mat("wood", fill=(0.74, 0.50, 0.30), stroke=INK)
    mk_mat("wood_dark", fill=(0.60, 0.38, 0.22), stroke=INK)
    mk_mat("wood_ring", fill=(0.95, 0.80, 0.55), stroke=INK)
    mk_mat("moss", fill=(0.45, 0.78, 0.30), stroke=INK)
    mk_mat("leaf", fill=(0.35, 0.72, 0.28), stroke=INK)
    mk_mat("flower_pink", fill=(1.0, 0.66, 0.75), stroke=INK)
    mk_mat("flower_white", fill=(1.0, 1.0, 0.96), stroke=INK)
    mk_mat("flower_center", fill=(1.0, 0.80, 0.15), stroke=INK)
    mk_mat("bark_line", stroke=(0.45, 0.26, 0.15))
    # bird
    mk_mat("bird", fill=(1.0, 0.60, 0.22), stroke=INK)
    mk_mat("belly", fill=(1.0, 0.92, 0.72), stroke=None)
    mk_mat("wing", fill=(0.97, 0.46, 0.16), stroke=INK)
    mk_mat("head_tuft", fill=(0.92, 0.40, 0.14), stroke=INK)
    mk_mat("beak", fill=(1.0, 0.82, 0.18), stroke=INK)
    mk_mat("foot", fill=(0.98, 0.70, 0.28), stroke=INK)
    mk_mat("cheek", fill=(1.0, 0.45, 0.55), stroke=None, fill_a=0.75)
    mk_mat("eye", fill=INK, stroke=INK)
    mk_mat("eye_shine", fill=(1.0, 1.0, 1.0))
    mk_mat("eye_closed", stroke=INK)
    mk_mat("ink_line", stroke=INK)

def mat_index(gp, name):
    for i, m in enumerate(gp.materials):
        if m.name == name:
            return i
    gp.materials.append(MATS[name])
    return len(gp.materials) - 1

def write_drawing(gp, drawing, shapes, depth_scale=1.0):
    """Write all shapes into one drawing."""
    sizes = [len(s.pts) for s in shapes]
    if not sizes:
        return
    drawing.add_strokes(sizes)
    base = len(drawing.strokes) - len(shapes)
    for k, sh in enumerate(shapes):
        st = drawing.strokes[base + k]
        st.material_index = mat_index(gp, sh.mat)
        st.cyclic = sh.cyclic
        st.fill_opacity = 1.0
        if sh.mat in FILLMATS:
            FILLCNT[0] += 1
            st.fill_id = FILLCNT[0]   # Blender 5.x: a stroke is only FILLED when fill_id > 0 (silent failure otherwise)
        for p, (x, z) in zip(st.points, sh.pts):
            p.position = (x, sh.y, z)
            p.radius = sh.rad
            p.opacity = 1.0
    drawing.tag_positions_changed()

def new_gp_object(name, y, collection):
    gp = bpy.data.grease_pencils.new(name)
    ob = bpy.data.objects.new(name, gp)
    ob.location = (0.0, y, 0.0)
    collection.objects.link(ob)
    return ob, gp

def layer_static(gp, lname, shapes):
    ly = gp.layers.new(lname)
    ly.use_lights = False
    fr = ly.frames.new(1)
    write_drawing(gp, fr.drawing, shapes)
    return ly

def layer_anim(gp, lname, fn, step=1, n=NFR):
    """fn(f) -> list[Shape]; makes a new drawing every `step` frames."""
    ly = gp.layers.new(lname)
    ly.use_lights = False
    for f in range(0, n, step):
        fr = ly.frames.new(f + 1)
        write_drawing(gp, fr.drawing, fn(f))
    return ly

# ---------------------------------------------------------------- background: sky, hills, clouds
def sky_shapes():
    shapes = []
    # horizontal bands stacked top to bottom; a blur shader effect smooths them into a colour gradient
    for i in range(NB):
        z1 = 16.0 if i == 0 else 7.2 - (i - 1) * 0.36
        shapes.append(Shape([(-22, -12), (22, -12), (22, z1), (-22, z1)], "sky%d" % i, True, 0.0))
    # sun
    sx_, sz_ = (-4.6, 5.2) if ASPECT == "land" else (-2.1, 5.6)
    shapes.append(Shape(ellipse(sx_, sz_, 0.9, 0.9, 40), "sun", True, 0.0))
    return shapes

def cloud(cx, cz, s):
    out = []
    for (dx, dz, r) in [(-0.9, 0, 0.55), (-0.3, 0.3, 0.75), (0.45, 0.15, 0.7), (1.0, -0.05, 0.5), (0.1, -0.1, 0.8)]:
        out.append(Shape(ellipse(cx + dx * s, cz + dz * s, r * s, r * s * 0.8, 28), "cloud", True, 0.0))
    return out

def hills_shapes():
    s = []
    def hill(pts_ctrl, mat):
        pts = catmull(pts_ctrl, False, 10)
        pts = pts + [(pts[-1][0], -9), (pts[0][0], -9)]
        s.append(Shape(pts, mat, True, 0.0))
    hill([(-14, 1.4), (-9, 2.3), (-4, 1.5), (1, 1.9), (6, 2.7), (11, 1.7), (14, 1.9)], "hill1")
    hill([(-14, 0.7), (-8, 0.9), (-3, 1.6), (3, 0.9), (8, 0.6), (14, 1.3)], "hill2")
    return s

# ---------------------------------------------------------------- swaying meadow (animation)
def meadow_blades(count, x_range, zb, hmin, hmax, wmin, wmax, mats, seed, amp):
    rnd = random.Random(seed)
    items = []
    for i in range(count):
        x0 = rnd.uniform(*x_range)
        h = rnd.uniform(hmin, hmax)
        w = rnd.uniform(wmin, wmax)
        mat = rnd.choice(mats)
        lean0 = rnd.uniform(-0.1, 0.1)
        phase = rnd.uniform(0, TAU) * 0.25 + (x0 * 0.35)   # a wave travelling sideways
        items.append((x0, h, w, mat, lean0, phase, h * amp))
    items.sort(key=lambda it: it[1])
    return items

def sway_fn(items, zb, period=48, rad=0.0, extra=None):
    """Two key poses A (leaning left) and B (leaning right); the frames between them are blended by code
    with an eased factor u (sine) - the code equivalent of Interpolate Sequence."""
    poseA, poseB = [], []
    for (x0, h, w, mat, lean0, phase, L) in items:
        poseA.append(blade(x0, zb, h, w, lean0 - L))
        poseB.append(blade(x0, zb, h, w, lean0 + L))
    def fn(f):
        out = []
        for i, (x0, h, w, mat, lean0, phase, L) in enumerate(items):
            u = 0.5 - 0.5 * math.cos(TAU * f / period + phase)   # 0..1 ease in/out
            pts = [(lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for a, b in zip(poseA[i], poseB[i])]
            out.append(Shape(pts, mat, True, rad))
        return out
    return fn

def flower_stems(specs, zb, period=48):
    """Flowers on curved stems, swaying with the same two-pose blend."""
    def pose(sp, lean):
        x0, h, rr, pm, cm = sp
        stem = []
        n = 8
        for i in range(n + 1):
            t = i / n
            stem.append((x0 + lean * t * t, zb + h * t))
        tx, tz = stem[-1]
        ang = lean * 0.35
        parts = []
        # stem: a thin strip
        stem_poly = [(x - 0.018, z) for x, z in stem] + [(x + 0.018, z) for x, z in stem[::-1]]
        parts.append(Shape(stem_poly, "stem", True, 0.0))
        # leaf
        mx, mz = stem[3]
        leaf = [(mx, mz), (mx + 0.28, mz + 0.14), (mx + 0.46, mz + 0.06), (mx + 0.26, mz - 0.04)]
        parts.append(Shape(catmull(leaf, True, 6), "grass_front2", True, 0.0))
        for pts in petals(tx, tz, rr, 6, ang):
            parts.append(Shape(pts, pm, True, 0.0))
        parts.append(Shape(ellipse(tx, tz, rr * 0.3, rr * 0.3, 16), cm, True, 0.0))
        return parts
    def fn(f):
        out = []
        for k, sp in enumerate(specs):
            amp = sp[1] * 0.16
            ph = sp[0] * 0.4
            u = 0.5 - 0.5 * math.cos(TAU * f / period + ph)
            A = pose(sp, -amp)
            B = pose(sp, +amp)
            for a, b in zip(A, B):
                pts = [(lerp(p[0], q[0], u), lerp(p[1], q[1], u)) for p, q in zip(a.pts, b.pts)]
                out.append(Shape(pts, a.mat, True, 0.0))
        return out
    return fn

# ---------------------------------------------------------------- log and the flowers on it
def log_shapes():
    s = []
    top = [(-3.0, -0.02), (-2.0, 0.07), (-0.8, 0.03), (0.6, 0.08), (2.0, 0.02), (3.6, 0.06), (6.0, 0.0)]
    bottom = [(6.0, -0.62), (3.0, -0.60), (0.5, -0.66), (-1.8, -0.62), (-3.0, -0.58)]
    # trunk
    body = catmull([(-3.0, -0.3)] + top[0:1], False, 4)[:-1]
    top_s = catmull(top, False, 8)
    bot_s = catmull(bottom, False, 8)
    cap_l = [(-3.0 - 0.22 * math.sin(math.pi * i / 10), -0.02 - 0.60 * i / 10) for i in range(1, 10)]
    s.append(Shape(top_s + bot_s + cap_l[::-1][::-1], "wood", True, 0.016))
    # dark grain on the lower half
    shade = [(x, z) for x, z in catmull([(-2.8, -0.38), (-1, -0.34), (1, -0.40), (3, -0.34), (5.5, -0.38)], False, 8)]
    shade += [(x, z - 0.2) for x, z in shade[::-1]]
    s.append(Shape(shade, "wood_dark", True, 0.0))
    # growth rings on the left end of the log
    s.append(Shape(ellipse(-3.0, -0.31, 0.26, 0.31, 28), "wood_ring", True, 0.015))
    s.append(Shape(ellipse(-3.0, -0.31, 0.16, 0.20, 24), "wood_ring", True, 0.009))
    s.append(Shape(ellipse(-3.0, -0.31, 0.07, 0.09, 16), "wood_ring", True, 0.008))
    # bark lines
    rnd = random.Random(3)
    for i in range(11):
        x = rnd.uniform(-2.5, 5.3)
        z = rnd.uniform(-0.5, -0.1)
        L = rnd.uniform(0.3, 0.7)
        s.append(Shape([(x, z), (x + L * 0.5, z + 0.04), (x + L, z)], "bark_line", False, 0.009))
    # moss
    for (cx, w) in [(-1.5, 0.9), (2.6, 1.3), (4.4, 0.8)]:
        pts = [(cx - w / 2, 0.0), (cx - w * 0.3, 0.17), (cx, 0.22), (cx + w * 0.3, 0.16), (cx + w / 2, 0.0), (cx, -0.08)]
        s.append(Shape(catmull(pts, True, 6), "moss", True, 0.012))
    return s

def flower_log(cx, cz, r, mat, rot=0.0):
    s = []
    stem = [(cx, cz - 0.02), (cx + 0.03, cz + 0.12)]
    s.append(Shape(blade(cx - 0.02, cz - 0.02, 0.25, 0.1, 0.05), "leaf", True, 0.008))
    for pts in petals(cx, cz + 0.28, r, 5, rot):
        s.append(Shape(pts, mat, True, 0.011))
    s.append(Shape(ellipse(cx, cz + 0.28, r * 0.28, r * 0.28, 16), "flower_center", True, 0.009))
    return s

def log_flowers():
    s = []
    s += [Shape(catmull(blade(-1.75, 0.08, 0.5, 0.2, -0.25), True, 2), "leaf", True, 0.01)]
    s += [Shape(catmull(blade(-1.2, 0.07, 0.42, 0.18, 0.3), True, 2), "leaf", True, 0.01)]
    s += flower_log(-1.55, 0.05, 0.19, "flower_pink", 0.2)
    s += flower_log(-0.5, 0.05, 0.14, "flower_white", 0.6)
    s += [Shape(catmull(blade(2.1, 0.05, 0.5, 0.2, -0.3), True, 2), "leaf", True, 0.01)]
    s += [Shape(catmull(blade(2.75, 0.05, 0.45, 0.2, 0.3), True, 2), "leaf", True, 0.01)]
    s += flower_log(2.35, 0.05, 0.22, "flower_white", 0.0)
    s += flower_log(3.1, 0.05, 0.17, "flower_pink", 0.4)
    s += flower_log(3.8, 0.04, 0.2, "flower_white", 1.0)
    return s

# ---------------------------------------------------------------- the bird
BASE_Z = 0.15          # feet touch the top of the log
def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def hop_curve(f):
    """(dz, sx, sz) of the hop around frames 58-90: anticipation -> jump -> landing -> damped wobble."""
    if f < 58:
        return 0.0, 1.0, 1.0
    if f < 63:   # anticipation (squash)
        t = smoothstep(58, 63, f)
        return 0.0, 1 + 0.06 * t, 1 - 0.10 * t
    if f < 78:   # in the air: a parabola
        t = (f - 63) / 15.0
        dz = 0.55 * 4 * t * (1 - t)
        st = 1 + 0.08 * math.sin(math.pi * t)
        return dz, 1 - 0.04 * math.sin(math.pi * t), st
    # landing, damped wobble
    t = f - 78
    k = math.exp(-t / 3.5) * math.cos(t * 0.95)
    return 0.0, 1 + 0.06 * k, 1 - 0.10 * k

def body_pose(f):
    s = math.sin(TAU * f / 48.0)
    sx, sz = 1 - 0.018 * s, 1 + 0.032 * s
    dz, hx, hz = hop_curve(f)
    return dz, sx * hx, sz * hz

def blink_amount(f):
    # open = 1 ... closed = 0; blinks at frames 30-36 and 96-101
    for start in (30, 96):
        if start <= f < start + 7:
            seq = [1.0, 0.6, 0.12, 0.0, 0.15, 0.6, 1.0]
            return seq[f - start]
    return 1.0

def bird_P(f):
    dz, sx, sz = body_pose(f)
    def P(x, z):
        return (x * sx, BASE_Z + (z - BASE_Z) * sz + dz)
    return P, dz

def bird_feet(f):
    P, dz = bird_P(f)
    out = []
    for sgn in (-1, 1):
        x = sgn * 0.36
        # foot: the leg plus 3 toes
        leg = [(x - 0.04, 0.75), (x + 0.04, 0.75), (x + 0.04, BASE_Z + 0.08), (x - 0.04, BASE_Z + 0.08)]
        leg = [(a, b + dz * 0.85) for a, b in leg]
        out.append(Shape(leg, "foot", True, 0.012))
        for ang in (-0.55, 0.0, 0.55):
            tx = x + math.sin(ang) * 0.23
            tz = BASE_Z + 0.01
            toe = [(x - 0.04, BASE_Z + 0.06 + dz * 0.85), (tx - 0.03, tz - 0.1 + 0.15 * (1 - abs(math.sin(ang))) + dz * 0.85),
                   (tx + 0.03, tz - 0.1 + 0.15 * (1 - abs(math.sin(ang))) + dz * 0.85), (x + 0.04, BASE_Z + 0.06 + dz * 0.85)]
            out.append(Shape(toe, "foot", True, 0.010))
    return out

def bird_tuft(f):
    P, dz = bird_P(f)
    lag = f - 4
    ang = 0.16 * math.sin(TAU * lag / 48.0)
    # springiness: the head tuft leans against the up/down movement
    vel = (bird_P(f)[1] - bird_P(f - 2)[1])
    ang += -vel * 1.6
    out = []
    for (x0, h, lean) in [(-0.17, 0.46, -0.20), (0.0, 0.58, 0.03), (0.17, 0.44, 0.22)]:
        bx, bz = P(x0 * 0.9, 1.93)
        pts = blade(bx, bz - 0.06, h, 0.17, lean + ang * h * 1.4)
        out.append(Shape(catmull(pts, True, 3), "head_tuft", True, 0.013))
    return out

def bird_body(f):
    P, dz = bird_P(f)
    out = []
    body = xf_pts(ellipse(0, 1.07, 1.06, 0.98, 56), P)
    out.append(Shape(body, "bird", True, 0.020))
    belly = xf_pts(ellipse(0, 0.85, 0.66, 0.60, 44), P)
    out.append(Shape(belly, "belly", True, 0.0))
    # a few chest feather strokes
    for (x, z) in [(-0.25, 0.7), (0.0, 0.55), (0.28, 0.72)]:
        pts = xf_pts([(x - 0.08, z + 0.04), (x, z - 0.05), (x + 0.08, z + 0.04)], P)
        out.append(Shape(catmull(pts, False, 5), "ink_line", False, 0.007))
    return out

def bird_wings(f):
    P, dz = bird_P(f)
    out = []
    flap = 0.07 * math.sin(TAU * f / 48.0 + 0.6)
    if 62 <= f < 80:
        t = (f - 62) / 18.0
        flap = 0.75 * math.sin(math.pi * t)
    for sgn in (-1, 1):
        base = [(0.0, 0.30), (-0.17, 0.08), (-0.22, -0.26), (-0.08, -0.46), (0.07, -0.20), (0.11, 0.14)]
        sh = (sgn * 0.78, 1.0)
        # mirror for the other side
        pts = [(sh[0] - sgn * bx, sh[1] + bz) for (bx, bz) in base]
        pts = rot_about(pts, sh[0], sh[1] + 0.3, sgn * flap)
        out.append(Shape(catmull(xf_pts(pts, P), True, 6), "wing", True, 0.016))
        # wing feather line
        l1 = [(sh[0] - sgn * 0.02, sh[1] - 0.05), (sh[0] - sgn * 0.12, sh[1] - 0.32)]
        l1 = rot_about(l1, sh[0], sh[1] + 0.3, sgn * flap)
        out.append(Shape(xf_pts(l1, P), "ink_line", False, 0.007))
    return out

def bird_face(f):
    P, dz = bird_P(f)
    out = []
    for sgn in (-1, 1):
        out.append(Shape(xf_pts(ellipse(sgn * 0.68, 1.08, 0.15, 0.10, 20), P), "cheek", True, 0.0))
    beak = [(-0.12, 1.20), (0.0, 1.25), (0.12, 1.20), (0.0, 1.03)]
    out.append(Shape(catmull(xf_pts(beak, P), True, 6), "beak", True, 0.014))
    out.append(Shape(xf_pts([(-0.08, 1.17), (0.0, 1.14), (0.08, 1.17)], P), "ink_line", False, 0.006))
    return out

def bird_eyes(f):
    P, dz = bird_P(f)
    b = blink_amount(f)
    out = []
    # gaze: glides slightly to the right during frames 40-58, then back
    gaze = 0.05 * (smoothstep(38, 44, f) - smoothstep(56, 62, f))
    for sgn in (-1, 1):
        cx, cz = sgn * 0.38, 1.38
        if b < 0.2:
            arc = [(cx - 0.14, cz - 0.02), (cx, cz + 0.07), (cx + 0.14, cz - 0.02)]
            out.append(Shape(catmull(xf_pts(arc, P), False, 8), "eye_closed", False, 0.014))
        else:
            rz = 0.17 * b + 0.015
            out.append(Shape(xf_pts(ellipse(cx, cz, 0.125, rz, 24), P), "eye", True, 0.006))
            if b > 0.55:
                out.append(Shape(xf_pts(ellipse(cx + 0.04 + gaze, cz + 0.07 * b, 0.045, 0.045, 14), P), "eye_shine", True, 0.0))
                out.append(Shape(xf_pts(ellipse(cx - 0.04 + gaze, cz - 0.05 * b, 0.022, 0.022, 10), P), "eye_shine", True, 0.0))
    return out

# ---------------------------------------------------------------- scene
def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)      # start from an empty file (no default cube, camera or light)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, NFR
    sc.render.fps = FPS
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = SAMPLES
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.display_settings.display_device = 'sRGB'
    if ASPECT == "port":
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    else:
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.render.resolution_percentage = PCT
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    w = bpy.data.worlds.new("world")        # Blender 5.x: a new world already has nodes, so world.color would be ignored
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (srgb2lin((0.5, 0.78, 0.98)) + (1.0,))
    sc.world = w
    return sc

class FXN:
    def __init__(self, ob): self.ob = ob
    def new(self, name, typ):
        fx = self.ob.shader_effects.new(name, typ)
        if NOFX:
            fx.show_render = False
        return fx

def add_mods(ob, noise=0.012, step=2, seed=1, tint=None, thick=None):
    if NOMOD:
        return
    if noise:
        m = ob.modifiers.new("Wobble", 'GREASE_PENCIL_NOISE')
        m.factor = noise
        m.factor_strength = 0.0
        m.factor_thickness = 0.0
        m.noise_scale = 2.5
        m.step = step
        m.seed = seed
    if thick:
        t = ob.modifiers.new("Thicker", 'GREASE_PENCIL_THICKNESS')
        t.thickness_factor = thick
    if tint:
        t = ob.modifiers.new("Warm", 'GREASE_PENCIL_TINT')
        t.color = tint[0]
        t.factor = tint[1]

INTERP = {}

def run_interpolate():
    ob, gp, ly, keys = INTERP["layer"]
    ok = 0
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    gp.layers.active = ly
    bpy.ops.object.mode_set(mode='EDIT')
    for k in keys[:-1]:
        bpy.context.scene.frame_set(k)
        r = bpy.ops.grease_pencil.interpolate_sequence(step=1)
        ok += ('FINISHED' in r)
    bpy.ops.object.mode_set(mode='OBJECT')
    print('INTERP segments', ok, 'of', len(keys) - 1, 'frames in layer', len(ly.frames), flush=True)

def build():
    sc = setup_scene()
    build_materials()
    col = bpy.data.collections.new("wing")
    sc.collection.children.link(col)

    # ---- sky + clouds + sun (farthest)
    ob_sky, gp_sky = new_gp_object("sky", 12.0, col)
    layer_static(gp_sky, "sky", sky_shapes())
    cl = []
    cl += cloud(-1.5, 4.6, 1.2) + cloud(4.0, 5.6, 1.6) + cloud(8.5, 4.2, 1.0) + cloud(-8.0, 5.9, 1.4)
    layer_static(gp_sky, "cloud", cl)
    fx = FXN(ob_sky).new("Blur", 'FX_BLUR')
    fx.size = (26, 26)
    fx2 = FXN(ob_sky).new("Glow", 'FX_GLOW')
    fx2.mode = 'LUMINANCE'
    fx2.threshold = 0.82
    fx2.glow_color = (1.0, 0.95, 0.6)
    fx2.size = (30, 30)
    fx2.blend_mode = 'ADD'

    # ---- far hills (slightly blurred)
    ob_hill, gp_hill = new_gp_object("hills", 6.0, col)
    layer_static(gp_hill, "hills", hills_shapes())
    fxb = FXN(ob_hill).new("BlurHills", 'FX_BLUR')
    fxb.size = (5, 5)

    # ---- meadow behind the log (gentle sway, medium blur)
    ob_med, gp_med = new_gp_object("meadow_back", 2.0, col)
    items = meadow_blades(230, (-8.5, 8.5), -0.7, 0.9, 1.7, 0.16, 0.26, ["grass_back1", "grass_back2", "grass_back3"], 11, 0.07)
    layer_anim(gp_med, "grass_back", sway_fn(items, -0.7, 60), step=2)
    fl_back = [(-6.4, 1.3, 0.16, "petal_white", "petal_yellow"), (-3.2, 1.5, 0.15, "petal_yellow", "pollen"), (-1.0, 1.1, 0.14, "petal_white", "petal_yellow"),
               (1.9, 1.35, 0.16, "petal_pink", "petal_yellow"), (4.2, 1.5, 0.15, "petal_white", "petal_yellow"), (6.5, 1.2, 0.17, "petal_yellow", "pollen")]
    layer_anim(gp_med, "flowers_back", flower_stems([(a, b, c, d, e) for (a, b, c, d, e) in fl_back], -0.7, 60), step=2)
    fxm = FXN(ob_med).new("BlurBack", 'FX_BLUR')
    fxm.size = (4, 4)

    # ---- log + flowers on the log
    ob_log, gp_log = new_gp_object("wood", 0.0, col)
    layer_static(gp_log, "wood", log_shapes())
    layer_static(gp_log, "flowers_log", log_flowers())
    add_mods(ob_log, noise=0.018, step=3, seed=4)
    # small grass on the log: only key drawings A/B every 12 frames; Blender fills the in-between frames (Interpolate Sequence)
    def tuft_pose(lean):
        out = []
        for (x0, h) in [(0.15, 0.50), (0.30, 0.62), (0.45, 0.46), (3.2, 0.55), (3.38, 0.46), (3.55, 0.6)]:
            out.append(Shape(catmull(blade(x0, 0.03, h, 0.13, lean * h * 1.6), True, 2), "leaf", True, 0.009))
        return out
    ly_t = gp_log.layers.new("grass_interp")
    ly_t.use_lights = False
    keys = list(range(1, NFR + 2, 12))
    for i, kf in enumerate(keys):
        fr = ly_t.frames.new(kf)
        write_drawing(gp_log, fr.drawing, tuft_pose(-0.22 if i % 2 == 0 else 0.22))
    INTERP["layer"] = (ob_log, gp_log, ly_t, keys)

    # ---- the bird: many layers
    ob_b, gp_b = new_gp_object("bird", -0.3, col)
    layer_anim(gp_b, "head_tuft", bird_tuft)
    layer_anim(gp_b, "foot", bird_feet)
    layer_anim(gp_b, "body", bird_body)
    layer_anim(gp_b, "wing", bird_wings)
    layer_anim(gp_b, "face", bird_face)
    layer_anim(gp_b, "eyes", bird_eyes)
    add_mods(ob_b, noise=0.02, step=2, seed=2, tint=((1.0, 0.92, 0.7), 0.04), thick=1.12)
    rim = FXN(ob_b).new("RimLight", 'FX_RIM')
    rim.rim_color = (1.0, 0.85, 0.4)
    rim.mask_color = (0.0, 0.0, 0.0)
    rim.mode = 'ADD'
    rim.offset = (-14, 14)
    rim.blur = (3, 3)
    rim.samples = 4
    gl = FXN(ob_b).new("BirdGlow", 'FX_GLOW')
    gl.mode = 'LUMINANCE'
    gl.threshold = 0.92
    gl.glow_color = (1.0, 0.9, 0.6)
    gl.size = (14, 14)
    gl.opacity = 0.3
    gl.blend_mode = 'ADD'

    # ---- grass + flowers in front (blurred, strong parallax)
    ob_f, gp_f = new_gp_object("grass_front", -3.4, col)
    itf = meadow_blades(80, (-4.6, 4.6), -0.45, 0.35, 0.9, 0.2, 0.34, ["grass_front1", "grass_front2", "grass_front3"], 21, 0.12)
    # keep the middle low so it does not hide the bird: shorter blades when |x| < 1
    itf = [(x0, (h * 0.55 if abs(x0) < 0.9 else h), w, m, l0, ph, L) for (x0, h, w, m, l0, ph, L) in itf]
    layer_anim(gp_f, "grass_front", sway_fn(itf, -0.45, 48), step=2)
    fl_front = [(-2.0, 1.05, 0.20, "petal_white", "petal_yellow"), (-1.55, 0.8, 0.17, "petal_pink", "pollen"), (2.1, 1.1, 0.21, "petal_pink", "petal_yellow"), (2.6, 0.85, 0.17, "petal_white", "pollen")]
    layer_anim(gp_f, "flowers_front", flower_stems(fl_front, -0.45, 48), step=2)
    fxf = FXN(ob_f).new("BlurFront", 'FX_BLUR')
    fxf.size = (9, 9)

    # ---- falling petals (own object, between the bird and the front grass)
    ob_p, gp_p = new_gp_object("petals_falling", -1.6, col)
    rnd = random.Random(5)
    petal_specs = [(rnd.uniform(-3.4, 3.4), rnd.uniform(1.5, 4.0), rnd.uniform(0.7, 1.2), rnd.uniform(0, TAU), rnd.uniform(0.12, 0.2)) for _ in range(9)]
    def petal_fn(f):
        out = []
        for (x0, z0, v, ph, r) in petal_specs:
            tt = f / 24.0
            z = 4.6 - (((4.6 - z0) + v * tt) % 5.6)
            x = x0 + 0.35 * math.sin(tt * 2.2 + ph) + 0.1 * tt
            ang = ph + tt * 3.0
            sq = 0.55 + 0.45 * abs(math.cos(tt * 2.6 + ph))
            out.append(Shape(ellipse(x, z - 1.0, r, r * 0.55 * sq, 12, ang), "petal_pink", True, 0.0))
        return out
    layer_anim(gp_p, "petals_falling", petal_fn, step=2)

    # ---- camera: perspective, slow dolly
    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = 50
    cam = bpy.data.objects.new("cam", cam_d)
    col.objects.link(cam)
    sc.camera = cam
    cam.rotation_euler = (math.radians(90), 0, 0)
    zc = 1.4 if ASPECT == "land" else 1.7
    d0 = 10.0 if ASPECT == "land" else 8.8
    tx = 0.8 if ASPECT == "land" else 0.35
    cam.location = (-tx, -d0, zc)
    cam.keyframe_insert("location", frame=1)
    cam.location = (tx, -(d0 - 0.7), zc + 0.05)
    cam.keyframe_insert("location", frame=NFR)
    return sc

def timing_handlers():
    state = {"t": time.time()}
    def post(scene, *a):
        now = time.time()
        print("RENDER_FRAME %d %.2fs" % (scene.frame_current, now - state["t"]), flush=True)
        state["t"] = now
    def pre(scene, *a):
        state["t"] = time.time()
    bpy.app.handlers.render_pre.append(pre)
    bpy.app.handlers.render_post.append(post)

def out_path(frame=None):
    """Absolute output path from --out; #### is replaced by the frame number when a frame is given."""
    p = os.path.abspath(OUT)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p.replace("####", "%04d" % frame) if frame is not None and "####" in p else p

def main():
    t0 = time.time()
    sc = build()
    t1 = time.time()
    run_interpolate()
    print("INTERP_SECONDS %.1f" % (time.time() - t1), flush=True)
    print("BUILD_SECONDS %.1f" % (time.time() - t0), flush=True)
    sc.render.filepath = out_path()
    if ONLY:                                    # standalone: render the listed frames
        timing_handlers()
        for f in [int(x) for x in ONLY.split(",")]:
            sc.frame_set(f)
            sc.render.filepath = out_path(f)
            bpy.ops.render.render(write_still=True)
    elif FR_RANGE:                              # standalone: render a range
        timing_handlers()
        a, b = [int(x) for x in FR_RANGE.split("-")]
        sc.frame_start, sc.frame_end = a, b
        bpy.ops.render.render(animation=True)
    else:
        print("scene built; blender_run.py renders it next", flush=True)
    print("TOTAL_SECONDS %.1f" % (time.time() - t0), flush=True)

main()
