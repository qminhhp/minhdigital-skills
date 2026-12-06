# -*- coding: utf-8 -*-
"""watermark.py - KIỂM hình mờ nhìn thấy ở bốn góc ảnh. Chỉ BÁO, KHÔNG xoá, KHÔNG che, KHÔNG cắt. / CHECK for a visible watermark in the four corners. REPORT ONLY: it never removes, covers or crops anything.

  python watermark.py anh/                    # mọi ảnh trong thư mục
  python watermark.py kich-ban.json           # ảnh của dự án (thư mục anh/ bên cạnh kịch bản)
  python watermark.py anh/a1.png anh/a2.png --goc tam/goc.jpg    # thêm một tờ ảnh bốn góc để bạn/AI TỰ NHÌN

Nhận được: ngôi sao 4 cánh trắng mờ của Google (Flow, Gemini ở Việt Nam), tìm bằng so khớp đường viền (đo 06/12/2026: 2 ảnh Google đạt 0,97-0,98; 11 ảnh sạch tối đa 0,83).
KHÔNG nhận được: hình mờ dạng chữ/logo khác (Sora, Veo, Kling...). Vì vậy luôn mở tờ ảnh bốn góc (--goc) và NHÌN bằng mắt.
Recognises: Google's translucent white four-point star (Flow, Gemini in Vietnam), found by contour matching (measured 2026-12-06: two Google images scored 0.97-0.98; eleven clean images at most 0.83).
Does NOT recognise: text/logo watermarks of other tools. Always open the corner sheet (--goc) and LOOK with your eyes.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

import chung
import prep
from chung import _, Loi

NGUONG_CO = 0.90      # điểm >= : có hình mờ sao
NGUONG_NGHI = 0.855   # điểm >= : nghi, hãy tự nhìn
TEN_GOC = {"TL": ("trên trái", "top left"), "TR": ("trên phải", "top right"), "BL": ("dưới trái", "bottom left"), "BR": ("dưới phải", "bottom right")}


def duong_vien(p=0.7, n=96):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    pts = np.stack([np.sign(c) * np.abs(c) ** (2 / p), np.sign(s) * np.abs(s) ** (2 / p)], 1)
    tg = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    nm = np.stack([tg[:, 1], -tg[:, 0]], 1)
    nm /= np.linalg.norm(nm, axis=1, keepdims=True) + 1e-9
    nm[(nm * pts).sum(1) < 0] *= -1
    return pts, nm


def bil(g, x, y):
    H, W = g.shape
    x = np.clip(x, 0, W - 1.001); y = np.clip(y, 0, H - 1.001)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    return g[y0, x0] * (1 - fx) * (1 - fy) + g[y0, x0 + 1] * fx * (1 - fy) + g[y0 + 1, x0] * (1 - fx) * fy + g[y0 + 1, x0 + 1] * fx * fy


def chuan_bi(path, W=540):
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("L")
    w, h = im.size
    s = W / w
    im = im.resize((W, max(8, int(h * s))), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    g = np.asarray(im).astype(float)
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = (g[:, 2:] - g[:, :-2]) / 2; gy[1:-1, :] = (g[2:, :] - g[:-2, :]) / 2
    return gx, gy


def diem_goc(gx, gy, goc, frac_w=0.30, frac_h=0.20, T=2.0, cos_t=0.8, stride=2):
    """Điểm 0..1 = tỉ lệ điểm trên đường viền ngôi sao có cạnh sáng-vào-trong rõ và đúng hướng. Trả (điểm, (x,y), R) trên ảnh đã thu về rộng 540."""
    H, W = gx.shape
    pts, nm = duong_vien()
    cw, ch = int(W * frac_w), int(H * frac_h)
    x0 = W - cw if goc[1] == "R" else 0
    y0 = H - ch if goc[0] == "B" else 0
    best = (0.0, None, 0)
    for fr in (0.04, 0.05, 0.06, 0.07, 0.08):
        R = int(W * fr / 2)
        xs = np.arange(x0 + R + 2, x0 + cw - R - 2, stride); ys = np.arange(y0 + R + 2, y0 + ch - R - 2, stride)
        if len(xs) == 0 or len(ys) == 0:
            continue
        cx, cy = np.meshgrid(xs, ys); cx = cx.ravel()[:, None]; cy = cy.ravel()[:, None]
        px = cx + R * pts[None, :, 0]; py = cy + R * pts[None, :, 1]
        al = np.zeros(px.shape)
        for off in (-1.5, 0.0, 1.5):
            sx = px + off * nm[None, :, 0]; sy = py + off * nm[None, :, 1]
            Gx, Gy = bil(gx, sx, sy), bil(gy, sx, sy)
            mag = np.sqrt(Gx ** 2 + Gy ** 2) + 1e-6
            c = -(Gx * nm[None, :, 0] + Gy * nm[None, :, 1]) / mag
            al = np.maximum(al, ((mag > T) & (c > cos_t)).astype(float))
        fr_ = al.mean(1)
        k = int(np.argmax(fr_))
        if fr_[k] > best[0]:
            best = (float(fr_[k]), (int(cx[k, 0]), int(cy[k, 0])), R)
    return best


def kiem_anh(path):
    """-> {goc: điểm}, kết luận ('co'|'nghi'|'khong'), góc tốt nhất."""
    gx, gy = chuan_bi(path)
    kq = {g: diem_goc(gx, gy, g)[0] for g in ("TL", "TR", "BL", "BR")}
    g, d = max(kq.items(), key=lambda kv: kv[1])
    return kq, ("co" if d >= NGUONG_CO else "nghi" if d >= NGUONG_NGHI else "khong"), g


def to_goc(files, out):
    """Một tờ ảnh: mỗi ảnh một hàng, bốn góc (mỗi góc cắt 22% rộng x 14% cao, phóng to) để NHÌN bằng mắt."""
    from PIL import Image, ImageDraw
    cw, chh = 260, 200
    im = Image.new("RGB", (4 * cw + 150, len(files) * chh), (24, 24, 24))
    d = ImageDraw.Draw(im)
    for r, f in enumerate(files):
        a = Image.open(f).convert("RGB")
        w, h = a.size
        bw, bh = int(w * 0.22), int(h * 0.14)
        crops = {"TL": (0, 0), "TR": (w - bw, 0), "BL": (0, h - bh), "BR": (w - bw, h - bh)}
        d.text((6, r * chh + 6), Path(f).name[:20], fill=(255, 255, 0))
        for k, g in enumerate(("TL", "TR", "BL", "BR")):
            x0, y0 = crops[g]
            c = a.crop((x0, y0, x0 + bw, y0 + bh)).resize((cw - 4, chh - 4), Image.LANCZOS)
            im.paste(c, (150 + k * cw, r * chh + 2))
            d.text((154 + k * cw, r * chh + 4), g, fill=(255, 255, 0))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=88)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nguon", nargs="+", help=_("thư mục ảnh, kich-ban.json hoặc các tệp ảnh", "image folder, scenario .json or image files"))
    ap.add_argument("--goc", "--corners", dest="goc", default="", help=_("ghi tờ ảnh bốn góc để tự nhìn", "write a four-corner sheet to look at"))
    x = ap.parse_args()
    files = []
    for s in x.nguon:
        p = Path(s)
        if p.is_dir():
            files += sorted([f for f in p.iterdir() if f.suffix.lower() in prep.EXT_ANH and ".lop." not in f.name.lower() and not f.name.startswith((".", "_"))], key=lambda f: chung.so_tu_nhien(f.name))
        elif p.suffix.lower() == ".json":
            files += prep.ds_anh(p.resolve().parent)
        elif p.exists():
            files.append(p)
        else:
            raise Loi(_("Không thấy %s", "Not found: %s") % s)
    if not files:
        raise Loi(_("Không có ảnh nào để kiểm.", "No images to check."))
    co = nghi = 0
    ket = []
    with chung.buoc(_("Kiểm hình mờ bốn góc", "Corner watermark check")):
        for f in files:
            try:
                kq, kl, g = kiem_anh(f)
            except Exception as e:
                print("  %s: %s" % (f.name, _("không đọc được ảnh (%s)", "cannot read the image (%s)") % e)); continue
            gt = TEN_GOC[g][0 if chung.LANG == "vi" else 1]
            if kl == "co":
                co += 1
                print(_("  CÓ HÌNH MỜ: %s (sao 4 cánh kiểu Google ở góc %s, điểm %.2f). Máy chỉ báo, không xoá.", "  WATERMARK: %s (Google-style four-point star at the %s corner, score %.2f). Reported only, not removed.") % (f.name, gt, kq[g]))
            elif kl == "nghi":
                nghi += 1
                print(_("  NGHI: %s (góc %s, điểm %.2f): hãy tự nhìn bốn góc.", "  MAYBE: %s (%s corner, score %.2f): look at the four corners yourself.") % (f.name, gt, kq[g]))
            else:
                print(_("  không thấy sao Google: %s (điểm cao nhất %.2f)", "  no Google star found: %s (highest score %.2f)") % (f.name, kq[g]))
            ket.append({"anh": f.name, "diem": {k: round(v, 2) for k, v in kq.items()}, "ket_luan": kl})
    if x.goc:
        print("  " + _("Tờ ảnh bốn góc để tự nhìn: ", "Four-corner sheet to look at: ") + str(to_goc(files, x.goc)))
    print(_("KẾT LUẬN: %d/%d ảnh có hình mờ sao Google, %d nghi. Máy KHÔNG nhận ra hình mờ dạng chữ/logo khác: hãy nhìn tờ ảnh bốn góc.",
            "RESULT: %d/%d images carry the Google star watermark, %d doubtful. The tool does NOT detect text/logo watermarks of other tools: look at the corner sheet.") % (co, len(ket), nghi))
    if co:
        print(_("Ảnh Google ở Việt Nam có hình mờ; muốn ảnh sạch, tạo bằng công cụ khác (ví dụ ChatGPT: đo 06/12/2026 không hình mờ). Đừng cố xoá hình mờ.", "Google images in Vietnam carry a watermark; for clean images use another tool (e.g. ChatGPT: no watermark measured 2026-12-06). Do not try to erase the watermark."))
    return 0


if __name__ == "__main__":
    chung.run(main)
