# -*- coding: utf-8 -*-
"""Make one contact sheet (a grid of frames with the frame number on each) so you can LOOK at the result.

    python contact_sheet.py <frames folder | image files...> [--every 24] [--cols 3] [--width 1920] -o ra/grid.png

With a folder: takes every Nth image (positions 0, N, 2N, ...) and always the last one too.
With a list of files: uses them all, in the order given.
Needs Pillow (it is in the project's venv).
"""
import argparse
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow is missing. Run this with the project's Python: .blender-ai/venv/bin/python (Windows: .blender-ai\\venv\\Scripts\\python.exe)")

EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def label_of(p, idx):
    nums = re.findall(r"\d+", p.stem)
    return ("frame %d" % int(nums[-1])) if nums else ("#%d" % idx)


def load_font(size):
    for name in ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "Helvetica.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=size)   # Pillow 10.1 or newer
    except Exception:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", help="a folder of frames, or image files")
    ap.add_argument("--every", type=int, default=24, help="with a folder: take every Nth image (default 24)")
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--width", type=int, default=1920, help="total width of the sheet in pixels")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()

    files = []
    if len(a.inputs) == 1 and Path(a.inputs[0]).is_dir():
        allf = sorted(p for p in Path(a.inputs[0]).iterdir() if p.suffix.lower() in EXT)
        if not allf:
            sys.exit("No images in %s" % a.inputs[0])
        files = allf[::max(1, a.every)]
        if allf[-1] not in files:
            files.append(allf[-1])
    else:
        files = [Path(x) for x in a.inputs]
        for f in files:
            if not f.is_file():
                sys.exit("Not a file: %s" % f)
    cols = max(1, min(a.cols, len(files)))
    rows = (len(files) + cols - 1) // cols
    gap = 6
    cw = (a.width - gap * (cols + 1)) // cols
    ims = [Image.open(f).convert("RGB") for f in files]
    ch = max(int(im.height * cw / im.width) for im in ims)
    sheet = Image.new("RGB", (a.width, rows * (ch + gap) + gap), (24, 24, 28))
    fs = max(14, cw // 22)
    font = load_font(fs)
    for i, (f, im) in enumerate(zip(files, ims)):
        r, c = divmod(i, cols)
        t = im.resize((cw, int(im.height * cw / im.width)), Image.LANCZOS)
        x, y = gap + c * (cw + gap), gap + r * (ch + gap)
        sheet.paste(t, (x, y))
        d = ImageDraw.Draw(sheet)
        txt = label_of(f, i)
        d.rectangle([x, y, x + len(txt) * fs * 0.62 + 12, y + fs + 8], fill=(0, 0, 0))
        d.text((x + 6, y + 3), txt, fill=(255, 255, 255), font=font)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print("wrote %s  (%d images, %dx%d)" % (out, len(files), sheet.width, sheet.height))


if __name__ == "__main__":
    main()
