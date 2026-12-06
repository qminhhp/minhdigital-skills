# -*- coding: utf-8 -*-
"""sheet.py - lưới ảnh từ MP4 để AI/bạn TỰ XEM (mặc định 1 khung / 2 giây). / Contact sheet from an MP4 for the AI/you to LOOK at.

  python sheet.py xuat/video.mp4 --ra xuat/luoi.png                 # 1 khung mỗi 2 giây, 6 cột
  python sheet.py xuat/video.mp4 --ra luoi-hook.png --moi 0.5 --den 6   # soi kỹ 6 giây đầu (2 khung/giây)
"""
import argparse
import shutil
import tempfile
from pathlib import Path

import chung
from chung import _, Loi


# Nhãn thời gian vẽ bằng phông điểm ảnh 3x5 tự có (không dùng PIL.ImageDraw/ImageFont để khỏi phụ thuộc FreeType).
_F = {"0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111", "4": "101101111001001",
      "5": "111100111001111", "6": "111100111101111", "7": "111001001001001", "8": "111101111101111", "9": "111101111001111",
      ".": "000000000000010", "s": "011100110001110", ":": "000010000010000", "-": "000000111000000"}


def ve_nhan(im, x, y, text, k=3, fg=(255, 255, 0), bg=(0, 0, 0)):
    w = len(text) * 4 * k + k
    for yy in range(y, y + 5 * k + 2 * k):
        for xx in range(x, x + w):
            if 0 <= xx < im.size[0] and 0 <= yy < im.size[1]:
                im.putpixel((xx, yy), bg)
    for i, ch in enumerate(text):
        g = _F.get(ch)
        if not g:
            continue
        for r in range(5):
            for c in range(3):
                if g[r * 3 + c] == "1":
                    for dy in range(k):
                        for dx in range(k):
                            xx, yy = x + k // 2 + (i * 4 + c) * k + dx, y + k + r * k + dy
                            if 0 <= xx < im.size[0] and 0 <= yy < im.size[1]:
                                im.putpixel((xx, yy), fg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4", nargs="?", default="")
    ap.add_argument("--ra", "--out", dest="ra", default="")
    ap.add_argument("--moi", "--every", dest="moi", type=float, default=2.0, help=_("một khung mỗi N giây", "one frame every N seconds"))
    ap.add_argument("--tu", "--from", dest="tu", type=float, default=0.0)
    ap.add_argument("--den", "--to", dest="den", type=float, default=0.0)
    ap.add_argument("--cot", "--cols", dest="cot", type=int, default=6)
    ap.add_argument("--rong", "--width", dest="rong", type=int, default=270)
    ap.add_argument("--thu-dir", dest="thu_dir", default="", help=_("(dùng bởi render.py) ghép các thu_*.png trong thư mục này", "(used by render.py) tile the thu_*.png images of this folder"))
    x = ap.parse_args()
    from PIL import Image
    if x.thu_dir:
        fs = sorted(Path(x.thu_dir).glob("thu_*.png"))
        if not fs:
            raise Loi(_("Không có ảnh thu_*.png", "No thu_*.png images"))
        cot = min(5, len(fs)); W, H = 360, 640
        im = Image.new("RGB", (cot * W, ((len(fs) + cot - 1) // cot) * H), (20, 20, 20))
        for i, f in enumerate(fs):
            a = Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS)
            ve_nhan(a, 2, 2, f.stem.replace("thu_", "").lstrip("0").rstrip("0").rstrip(".") + "s")
            im.paste(a, ((i % cot) * W, (i // cot) * H))
        im.save(x.ra or (Path(x.thu_dir) / "preview-sheet.png"))
        return 0
    src = Path(x.mp4)
    if not x.mp4 or not src.exists():
        raise Loi(_("Không có tệp %s", "No file %s") % src)
    ra = Path(x.ra) if x.ra else src.with_name("luoi-" + src.stem + ".png")
    tmp = Path(tempfile.mkdtemp(prefix="nq-luoi-"))
    try:
        with chung.buoc(_("Cắt khung (1 ffmpeg)", "Extract frames (1 ffmpeg)")):
            ss = ["-ss", x.tu] if x.tu else []
            to = ["-t", x.den - x.tu] if x.den else []
            h = int(round(x.rong * 16 / 9 / 2)) * 2
            chung.ffmpeg(ss + ["-i", src] + to + ["-vf", "select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,%s)',scale=%d:%d" % (x.moi, x.rong, h), "-fps_mode", "vfr", "-q:v", "3", tmp / "k%04d.jpg"], han=300)
        fs = sorted(tmp.glob("k*.jpg"))
        if not fs:
            raise Loi(_("Không cắt được khung nào.", "No frame extracted."))
        W, H = x.rong, int(round(x.rong * 16 / 9 / 2)) * 2
        hang = (len(fs) + x.cot - 1) // x.cot
        im = Image.new("RGB", (x.cot * W, hang * H), (20, 20, 20))
        for i, f in enumerate(fs):
            a = Image.open(f).convert("RGB")
            tg = x.tu + i * x.moi
            ve_nhan(a, 2, 2, ("%.1f" % tg).rstrip("0").rstrip(".") + "s")
            im.paste(a, ((i % x.cot) * W, (i // x.cot) * H))
        ra.parent.mkdir(parents=True, exist_ok=True)
        im.save(ra)
        print("%s %dx%d, %d %s" % (ra, im.size[0], im.size[1], len(fs), _("khung", "frames")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    chung.run(main)
