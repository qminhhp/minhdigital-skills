# -*- coding: utf-8 -*-
"""cutout.py - TÁCH LỚP nhân vật khỏi nền để render.py cho nhân vật nhún/thở theo giọng và nền lia chậm hơn (parallax 2 lớp). / Cut the character out of the background for a 2-layer parallax and voice-driven bobbing.

  python cutout.py anh/a3-nhan-vat-nen-xanh.png --che-do key          # ảnh nhân vật trên NỀN TRƠN MỘT MÀU (khoá màu, chỉ cần Pillow + numpy)
  python cutout.py anh/a3.png --che-do rembg                          # ảnh nền thật: cần rembg (pip), model tải riêng
Ra anh/<tên>.lop.png (RGBA). Ảnh nền của cảnh vẫn là anh/<tên>.png; render.py tự thấy tệp .lop.png đứng cạnh.

TÌNH TRẠNG THẬT (bản này): đường khoá màu đã chạy thử trên ảnh vẽ tổng hợp; CHƯA thử trên ảnh nhân vật thật do ChatGPT vẽ nền trơn; rembg CHƯA thử.
Real status (this version): the colour-key path was tested on a synthetic drawing; NOT yet tested on a real ChatGPT-drawn plain-background character; rembg NOT tested.
Cách dùng đường khoá màu: nhờ ChatGPT vẽ lại ĐÚNG nhân vật đó trên nền trơn một màu không có trong nhân vật (xanh lá #00B140 hoặc xanh dương), rồi tách. / Ask ChatGPT to redraw the same character on a plain colour not present in the character.
Máy KHÔNG đoán giấy phép model tách nền: bạn tự đọc điều khoản của model rembg bạn dùng. / The tool does not guess the licence of cut-out models: read the terms of the rembg model you use.
"""
import argparse
from pathlib import Path

import numpy as np

import chung
from chung import _, Loi


def khoa_mau(im, t0, t1, vien=0.04):
    from PIL import Image, ImageFilter
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    h, w, _c = a.shape
    b = max(2, int(min(h, w) * vien))
    bien = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    bg = np.median(bien, axis=0)
    sd = float(np.mean(np.std(bien, axis=0)))
    d = np.sqrt(((a - bg) ** 2).sum(axis=2))
    al = np.clip((d - t0) / max(1.0, (t1 - t0)), 0, 1)
    A = Image.fromarray((al * 255).astype(np.uint8))
    A = A.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.1))   # bỏ đốm nhỏ, làm mượt mép
    al = np.asarray(A).astype(np.float32) / 255.0
    # gỡ viền màu nền: c = (p - (1-a)*bg) / a
    aa = np.clip(al, 0.04, 1)[..., None]
    c = np.clip((a - (1 - aa) * bg) / aa, 0, 255)
    out = np.dstack([c, al * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), bg, sd


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("anh")
    ap.add_argument("--che-do", "--mode", dest="che_do", default="key", choices=["key", "rembg"])
    ap.add_argument("--ra", "--out", dest="ra", default="")
    ap.add_argument("--t0", type=float, default=22.0, help=_("khoá màu: khoảng cách màu coi là nền (mặc định 22)", "colour key: colour distance treated as background (default 22)"))
    ap.add_argument("--t1", type=float, default=70.0, help=_("khoá màu: khoảng cách coi là chắc chắn nhân vật (mặc định 70)", "colour key: distance treated as surely character (default 70)"))
    x = ap.parse_args()
    from PIL import Image
    src = Path(x.anh)
    if not src.exists():
        raise Loi(_("Không thấy %s", "Not found: %s") % src)
    ra = Path(x.ra) if x.ra else src.with_name(src.stem + ".lop.png")
    im = Image.open(src)
    if x.che_do == "rembg":
        try:
            from rembg import remove
        except Exception:
            raise Loi(_("Chưa cài rembg. Cài trong venv của skill: `python -m pip install rembg onnxruntime` (model tải vài chục MB lần đầu). Hoặc dùng --che-do key với ảnh nhân vật nền trơn. Bạn tự đọc điều khoản của model.",
                        "rembg is not installed. In the skill's venv: `python -m pip install rembg onnxruntime` (downloads a model of a few tens of MB the first time). Or use --mode key with a plain-background character image. Read the model's terms yourself."))
        out = remove(im.convert("RGB")).convert("RGBA")
        sd = 0.0
    else:
        out, bg, sd = khoa_mau(im, x.t0, x.t1)
        print(_("Màu nền đo được ở viền ảnh: RGB(%d,%d,%d), độ lệch %.1f", "Background colour measured at the border: RGB(%d,%d,%d), spread %.1f") % (bg[0], bg[1], bg[2], sd))
        if sd > 14:
            print(_("  CẢNH BÁO: nền KHÔNG trơn một màu (độ lệch %.1f): khoá màu sẽ tách xấu. Hãy tạo lại ảnh nền trơn hoặc dùng --che-do rembg.", "  WARNING: the background is NOT one plain colour (spread %.1f): colour keying will cut badly. Re-create the image on a plain colour or use --mode rembg.") % sd)
    al = np.asarray(out.split()[3]).astype(np.float32) / 255
    frac = float((al > 0.5).mean())
    ys, xs = np.where(al > 0.5)
    ra.parent.mkdir(parents=True, exist_ok=True)
    out.save(ra)
    print(_("Đã ghi %s: nhân vật chiếm %.0f%% khung.", "Wrote %s: the character covers %.0f%% of the frame.") % (ra, frac * 100))
    if frac < 0.03 or frac > 0.85:
        print(_("  CẢNH BÁO: tỉ lệ bất thường (%.0f%%): nhìn tệp trước khi dùng.", "  WARNING: unusual coverage (%.0f%%): look at the file before using it.") % (frac * 100))
    if len(xs):
        w, h = out.size
        print(_("Gợi ý cho kịch bản: \"chan\": [%.2f, %.2f] (điểm nhún/thở = chân nhân vật), \"tieu_diem\": [%.2f, %.2f]", "Hint for the scenario: \"chan\": [%.2f, %.2f] (bob/breathe pivot = the character's feet), \"focus\": [%.2f, %.2f]")
              % ((xs.min() + xs.max()) / 2 / w, ys.max() / h, (xs.min() + xs.max()) / 2 / w, ys.min() / h + 0.25 * (ys.max() - ys.min()) / h))
    print(_("Cách ghép: anh/<tên>.png là ảnh NỀN (cảnh đầy đủ, hoặc cảnh không có nhân vật), anh/<tên>.lop.png là lớp nhân vật CÙNG khung 9:16 đè lên. Nền lia chậm, nhân vật lia nhanh hơn một chút và nhún/thở theo giọng. Với rembg trên chính ảnh cảnh, nhân vật nhún đè đúng lên bản gốc của nó.",
            "How it combines: anh/<name>.png is the BACKGROUND plate (the full scene, or the scene without the character), anh/<name>.lop.png is the character layer in the SAME 9:16 frame drawn on top. The background pans slowly, the character pans a little faster and bobs/breathes with the voice. With rembg on the scene image itself, the bobbing character sits exactly on top of its original."))
    return 0


if __name__ == "__main__":
    chung.run(main)
