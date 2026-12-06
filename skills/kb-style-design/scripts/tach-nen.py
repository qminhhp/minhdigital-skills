#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tách nền trắng của ảnh AI vẽ (Grok/ChatGPT) thành PNG/WebP trong suốt, cắt sát, đệm vuông.
Chỉ xoá vùng trắng NỐI LIỀN với mép ảnh — mảng trắng bên trong nhân vật (mắt, răng) được giữ.
    python3 scripts/tach-nen.py <vao.jpg> <ra-khong-duoi> [--vuong] [--rong 512,256]
Cần: pip install pillow numpy scipy
→ <ra>.png (bản đủ) + <ra>-<rong>.webp cho từng cỡ.
"""
import argparse
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def tach(duong, nguong=238):
    im = Image.open(duong).convert("RGB"); a = np.asarray(im).astype(np.int16)
    trang = (a.min(axis=2) >= nguong) & (a.max(axis=2) - a.min(axis=2) <= 14)
    nhan, _ = ndimage.label(trang)
    mep = set(np.unique(np.concatenate([nhan[0], nhan[-1], nhan[:, 0], nhan[:, -1]]))) - {0}
    nen = np.isin(nhan, list(mep))
    # viền khử răng cưa: pixel sát nền và gần trắng thì trong suốt một phần
    gan = ndimage.binary_dilation(nen, iterations=2) & ~nen
    do_sang = a.min(axis=2)
    alpha = np.where(nen, 0, 255).astype(np.float32)
    mem = np.clip((255 - do_sang[gan]) / (255 - 200), 0, 1) * 255
    alpha[gan] = np.minimum(alpha[gan], mem)
    rgba = np.dstack([np.asarray(im), alpha.astype(np.uint8)])
    out = Image.fromarray(rgba, "RGBA")
    return out.crop(out.getbbox())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vao"); ap.add_argument("ra")
    ap.add_argument("--vuong", action="store_true", help="đệm thành hình vuông")
    ap.add_argument("--dem", type=float, default=0.06, help="lề quanh hình, tỉ lệ cạnh dài")
    ap.add_argument("--rong", default="", help="các cỡ WebP, vd 512,256")
    o = ap.parse_args()
    im = tach(o.vao); w, h = im.size
    if o.vuong:
        c = int(max(w, h) * (1 + 2 * o.dem)); nen = Image.new("RGBA", (c, c), (0, 0, 0, 0))
        nen.paste(im, ((c - w) // 2, (c - h) // 2), im); im = nen
    else:
        d = int(max(w, h) * o.dem); nen = Image.new("RGBA", (w + 2 * d, h + 2 * d), (0, 0, 0, 0))
        nen.paste(im, (d, d), im); im = nen
    im.save(o.ra + ".png", optimize=True)
    for r in [int(x) for x in o.rong.split(",") if x]:
        b = im.resize((r, round(im.height * r / im.width)), Image.LANCZOS)
        b.save(f"{o.ra}-{r}.webp", "WEBP", quality=88, method=6)
    print(o.ra, im.size)


if __name__ == "__main__":
    main()
