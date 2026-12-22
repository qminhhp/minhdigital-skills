# -*- coding: utf-8 -*-
"""Split one painting into transparent PNG layers (sky / far / mid / ground / right / flowers) for the 2.5D scene.

Run it with the PROJECT's Python (not inside Blender), from the project folder:

  .blender-ai/venv/bin/python .claude/skills/blender-1-prompt/examples/parallax_from_painting/split_layers.py \\
      [--assets DIR] [--out work/parallax_layers]

Inputs (in --assets, default: the assets/ folder next to this script):
  painting.jpg            the whole painting (16:9)
  sky.jpg                 a second picture of ONLY the sky and far mountains (used as the sky layer)
  flowers_greenscreen.jpg close-up flowers on a flat #00FF00 background (chroma-keyed into the front layer)
Outputs (in --out): layer-sky.png, layer-far.png, layer-mid.png, layer-ground.png, layer-right.png, layer-flowers.png, mask_sky.png

IMPORTANT: the polygons below (mountain ridge, hills, road, right-hand wall and tree) were drawn by eye for THIS sample painting
(1672x941 pixels). For another painting, LOOK at the picture (and at the mask_sky.png this script writes) and change the polygons
and the colour rule for the sky first. Layer edges are the part a human or an AI has to judge by looking.
"""
import argparse
import os
import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
    from PIL import Image
except ImportError:
    sys.exit("numpy / Pillow / opencv are missing. Run this with the project's Python: .blender-ai/venv/bin/python (Windows: .blender-ai\\venv\\Scripts\\python.exe)")

ap = argparse.ArgumentParser()
ap.add_argument("--assets", default=str(Path(__file__).resolve().parent / "assets"))
ap.add_argument("--out", default="work/parallax_layers")
a = ap.parse_args()
A = Path(a.assets)
OUT = Path(a.out)
OUT.mkdir(parents=True, exist_ok=True)

img = np.array(Image.open(A / "painting.jpg").convert("RGB")).astype(np.float32)
H, W = img.shape[:2]
r, g, b = img[..., 0], img[..., 1], img[..., 2]
mx = img.max(2)

# ---- sky mask = (left: above a mountain ridge drawn by eye) | (right: colour rule that rejects green leaves, brown branches, red roofs)
ridge = [(0, 380), (120, 370), (220, 366), (340, 350), (430, 336), (490, 333), (580, 360), (660, 372), (780, 372), (860, 368), (900, 364), (960, 340), (1000, 322)]
left = np.zeros((H, W), np.uint8)
cv2.fillPoly(left, [np.array([(0, 0), (1000, 0)] + ridge[::-1] + [(0, 380)], np.int32)], 1)
right_rule = ((b >= r - 3) & (b >= g - 8) & (mx > 140)).astype(np.uint8)
rr = np.zeros((H, W), np.uint8)
rr[:430, 1000:] = right_rule[:430, 1000:]
comb = (left | rr).astype(np.uint8)
n, lab = cv2.connectedComponents(comb, connectivity=4)
keep = (set(np.unique(lab[left > 0])) | set(np.unique(lab[0:3, :]))) - {0}      # keep only blobs that touch the left sky or the top edge
rr = np.isin(lab, list(keep)).astype(np.uint8)
sky = (left | rr).astype(np.uint8)
sky = cv2.morphologyEx(sky, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
# fill small islands of "not sky" inside the sky (cloud fragments the colour rule missed)
inv = (1 - sky).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
for k in range(1, n):
    if st[k, cv2.CC_STAT_AREA] < 2500:
        sky[lab == k] = 1
nonsky = 1 - sky
cv2.imwrite(str(OUT / "mask_sky.png"), (sky * 255).astype(np.uint8))   # LOOK at this when you change the painting


def poly_mask(pts, feather=6):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    m = cv2.GaussianBlur(m, (0, 0), feather)
    return m.astype(np.float32) / 255


def save_layer(name, alpha):
    al = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    rgba = np.dstack([img.astype(np.uint8), al])
    Image.fromarray(rgba, "RGBA").save(OUT / ("layer-%s.png" % name))


ns = cv2.GaussianBlur(nonsky.astype(np.float32), (0, 0), 1.5)
# 1) sky: the separate sky picture, untouched
Image.open(A / "sky.jpg").convert("RGB").save(OUT / "layer-sky.png")
# 2) FAR: everything that is not sky (it also fills the holes when a nearer layer moves)
save_layer("far", ns)
# 3) MID: wooded hills and the village
mid = poly_mask([(0, 540), (250, 520), (400, 470), (700, 440), (900, 390), (1000, 330), (1200, 250), (1330, 260), (1330, 570), (1180, 575), (900, 545), (600, 615), (300, 655), (0, 705)], 8)
save_layer("mid", ns * mid)
# 4) GROUND: the road and the grass bank on the left (becomes a sloping floor, depth shrinks toward the camera)
gnd = poly_mask([(0, 690), (500, 622), (900, 548), (1150, 552), (1250, 640), (1400, 800), (1500, 941), (0, 941)], 8)
save_layer("ground", ns * gnd)
# 5) RIGHT: stone wall, house and the big near tree
right = poly_mask([(860, 0), (1672, 0), (1672, 941), (1495, 941), (1380, 770), (1185, 565), (1205, 485), (1265, 400), (1215, 330), (1100, 205), (950, 135), (870, 45)], 8)
save_layer("right", ns * right)
# 6) FLOWERS: chroma key on #00FF00 (distance to pure green; far = transparent, dark grass green is kept)
f = np.array(Image.open(A / "flowers_greenscreen.jpg").convert("RGB")).astype(np.float32)
d = np.sqrt((f[..., 0] - 0) ** 2 + (f[..., 1] - 255) ** 2 + (f[..., 2] - 0) ** 2)
al = np.clip((d - 70) / (150 - 70), 0, 1)
spill = al < 1                                   # despill: pull the green channel down near the edge
fg = f.copy()
fg[..., 1] = np.where(spill, np.minimum(f[..., 1], np.maximum(f[..., 0], f[..., 2]) * 1.05 + 10), f[..., 1])
rgba = np.dstack([fg.astype(np.uint8), (al * 255).astype(np.uint8)])
Image.fromarray(rgba, "RGBA").save(OUT / "layer-flowers.png")
print("layers written to %s (sky covers %.0f%% of the painting)" % (OUT, 100 * sky.mean()))
