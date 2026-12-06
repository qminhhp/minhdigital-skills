#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tách nền trắng của ảnh do AI vẽ thành PNG/WebP trong suốt, cắt sát, đệm vuông tuỳ chọn.

Chỉ xoá vùng trắng NỐI LIỀN với mép ảnh, nên mảng trắng bên trong hình (mắt, răng, chữ trắng) được giữ.

    python tach_nen.py <vao.jpg> <ra-khong-duoi> [--vuong] [--dem 0.06] [--rong 512,256] [--nguong 238]

Kết quả: <ra>.png (bản đủ cỡ) và <ra>-<rộng>.webp cho từng cỡ trong --rong.
Cần: Python 3.10+, Pillow, numpy, scipy.
"""
import argparse
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


def tach(duong_dan, nguong=238):
    """Trả ảnh RGBA đã tách nền và cắt sát."""
    im = Image.open(duong_dan).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    # "trắng" = cả ba kênh đều sáng và gần như không lệch màu
    trang = (a.min(axis=2) >= nguong) & (a.max(axis=2) - a.min(axis=2) <= 14)
    nhan, _ = ndimage.label(trang)
    # chỉ những mảng trắng chạm mép ảnh mới là nền
    mep = set(np.unique(np.concatenate([nhan[0], nhan[-1], nhan[:, 0], nhan[:, -1]]))) - {0}
    if not mep:
        raise SystemExit("Không thấy nền trắng chạm mép ảnh. Thử hạ --nguong (ví dụ 225) hoặc kiểm tra ảnh có nền trắng không.")
    nen = np.isin(nhan, list(mep))
    # viền khử răng cưa: điểm ảnh sát nền và gần trắng thì trong suốt một phần
    gan = ndimage.binary_dilation(nen, iterations=2) & ~nen
    do_sang = a.min(axis=2)
    alpha = np.where(nen, 0, 255).astype(np.float32)
    mem = np.clip((255 - do_sang[gan]) / (255 - 200), 0, 1) * 255
    alpha[gan] = np.minimum(alpha[gan], mem)
    rgba = np.dstack([np.asarray(im), alpha.astype(np.uint8)])
    out = Image.fromarray(rgba, "RGBA")
    khung = out.getbbox()
    if khung is None:
        raise SystemExit("Ảnh sau khi tách trống trơn (nền chiếm hết). Thử tăng --nguong.")
    return out.crop(khung)


def main():
    ap = argparse.ArgumentParser(description="Tách nền trắng ảnh AI thành PNG/WebP trong suốt")
    ap.add_argument("vao", help="ảnh đầu vào (jpg, png, webp...)")
    ap.add_argument("ra", help="đường dẫn ra, KHÔNG có đuôi (ví dụ ket-qua/logo)")
    ap.add_argument("--vuong", action="store_true", help="đệm thành hình vuông")
    ap.add_argument("--dem", type=float, default=0.06, help="lề quanh hình, tỉ lệ so với cạnh dài (mặc định 0.06)")
    ap.add_argument("--rong", default="", help="các cỡ WebP cần thêm, ví dụ 512,256")
    ap.add_argument("--nguong", type=int, default=238, help="ngưỡng 'trắng' 0-255 (mặc định 238)")
    o = ap.parse_args()

    ra = Path(o.ra)
    ra.parent.mkdir(parents=True, exist_ok=True)
    im = tach(o.vao, o.nguong)
    w, h = im.size
    if o.vuong:
        c = int(max(w, h) * (1 + 2 * o.dem))
        khung = Image.new("RGBA", (c, c), (0, 0, 0, 0))
        khung.paste(im, ((c - w) // 2, (c - h) // 2), im)
    else:
        d = int(max(w, h) * o.dem)
        khung = Image.new("RGBA", (w + 2 * d, h + 2 * d), (0, 0, 0, 0))
        khung.paste(im, (d, d), im)
    im = khung
    png = ra.with_name(ra.name + ".png")
    im.save(png, optimize=True)
    for r in [int(x) for x in o.rong.split(",") if x.strip()]:
        b = im.resize((r, round(im.height * r / im.width)), Image.LANCZOS)
        b.save(ra.with_name(f"{ra.name}-{r}.webp"), "WEBP", quality=88, method=6)
    print(png, im.size)


if __name__ == "__main__":
    sys.exit(main())
