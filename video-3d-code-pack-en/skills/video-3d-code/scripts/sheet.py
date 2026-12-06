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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4")
    ap.add_argument("--ra", "--out", dest="ra", default="")
    ap.add_argument("--moi", "--every", dest="moi", type=float, default=2.0, help=_("một khung mỗi N giây", "one frame every N seconds"))
    ap.add_argument("--tu", "--from", dest="tu", type=float, default=0.0)
    ap.add_argument("--den", "--to", dest="den", type=float, default=0.0)
    ap.add_argument("--cot", "--cols", dest="cot", type=int, default=0, help=_("số cột (mặc định 6 cho video dọc, 4 cho video ngang)", "columns (default 6 for vertical, 4 for landscape)"))
    ap.add_argument("--rong", "--width", dest="rong", type=int, default=0, help=_("bề rộng mỗi ô (mặc định 270 dọc, 400 ngang)", "cell width (default 270 vertical, 400 landscape)"))
    x = ap.parse_args()
    from PIL import Image, ImageDraw
    src = Path(x.mp4)
    if not src.exists():
        raise Loi(_("Không có tệp %s", "No file %s") % src)
    ra = Path(x.ra) if x.ra else src.with_name("luoi-" + src.stem + ".png")
    tmp = Path(tempfile.mkdtemp(prefix="hh-luoi-"))
    try:
        with chung.buoc(_("Cắt khung (1 ffmpeg)", "Extract frames (1 ffmpeg)")):
            ss = ["-ss", x.tu] if x.tu else []
            to = ["-t", x.den - x.tu] if x.den else []
            import qa
            ttin = qa.thong_tin(src)
            ngang = ttin["w"] > ttin["h"]
            x.rong = x.rong or (400 if ngang else 270)
            x.cot = x.cot or (4 if ngang else 6)
            h = int(round(x.rong * (9 / 16 if ngang else 16 / 9) / 2)) * 2
            fps = ttin["fps"] or 30.0                      # chọn ĐÚNG khung số n (không dùng bộ lọc fps: nó lệch nhãn thời gian ~1 s)
            buoc_khung = max(1, int(round(x.moi * fps)))
            chung.ffmpeg(ss + ["-i", src] + to + ["-vf", "select='not(mod(n\\,%d))',scale=%d:%d" % (buoc_khung, x.rong, h), "-fps_mode", "passthrough", "-q:v", "3", tmp / "k%04d.jpg"], han=300)
        fs = sorted(tmp.glob("k*.jpg"))
        if not fs:
            raise Loi(_("Không cắt được khung nào.", "No frame extracted."))
        W, H = x.rong, h
        hang = (len(fs) + x.cot - 1) // x.cot
        im = Image.new("RGB", (x.cot * W, hang * H), (20, 20, 20))
        for i, f in enumerate(fs):
            a = Image.open(f).convert("RGB")
            d = ImageDraw.Draw(a)
            tg = x.tu + i * x.moi
            d.rectangle([0, 0, 52, 18], fill=(0, 0, 0)); d.text((4, 3), "%.1fs" % tg, fill=(255, 255, 0))
            im.paste(a, ((i % x.cot) * W, (i // x.cot) * H))
        ra.parent.mkdir(parents=True, exist_ok=True)
        im.save(ra)
        print("%s %dx%d, %d %s" % (ra, im.size[0], im.size[1], len(fs), _("khung", "frames")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    chung.run(main)
