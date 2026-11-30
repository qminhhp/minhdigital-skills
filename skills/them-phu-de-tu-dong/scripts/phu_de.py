#!/usr/bin/env python3
"""Thêm phụ đề tiếng Việt cho video: chia dòng đúng nhịp, in thẳng vào hình, hoặc xuất .srt.

Chạy được trên Mac và Windows. Cần: Python 3.10+, ffmpeg + ffprobe trong PATH, Pillow (chỉ lệnh ghi và font).
Không cần ffmpeg có bộ lọc drawtext/subtitles: chữ được vẽ bằng Pillow thành ảnh PNG rồi chồng lên.

    python3 phu_de.py srt  loi.srt -o loi-chia.srt [--max-ky-tu 30] [--max-dong 2]
    python3 phu_de.py ghi  video.mp4 loi.srt [-o video-phu-de.mp4] [--font f.ttf] [--co 0.056] [--vi-tri 0.70]
    python3 phu_de.py font [--font f.ttf] [--tai-font]      kiểm font có đủ dấu tiếng Việt, vẽ font-thu.png

Đầu vào lời: file .srt hoặc .json (danh sách {"bat_dau": giây, "ket_thuc": giây, "chu": "..."}).
"""
import argparse
import json
import os
import re
import subprocess
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import tempfile
import urllib.request
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")

CHU_THU = "ẩượựẫỗằơữịếồĐăâêôưđáàảãạỜỞẶỄ"
THU_MUC_FONT = Path.home() / ".minhdigital-fonts"
FONT_TAI = ("https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Bold.ttf",
            "BeVietnamPro-Bold.ttf")
FONT_UNG_VIEN = [
    # Windows
    r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arial.ttf",
    # Mac
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    # Linux
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


# ---------- đọc / ghi lời ----------
def _giay(m):
    h, mi, s = m.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(mi) * 60 + float(s)


def _srt_giay(x):
    x = max(0.0, x)
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def doc_loi(duong):
    p = Path(duong)
    if not p.is_file():
        sys.exit("Không thấy file lời: %s" % p)
    txt = p.read_text(encoding="utf-8-sig")
    ra = []
    if p.suffix.lower() == ".json":
        for o in json.loads(txt):
            ra.append((float(o["bat_dau"]), float(o["ket_thuc"]), str(o["chu"]).strip()))
    else:
        for kh in re.split(r"\n\s*\n", txt.replace("\r\n", "\n").strip()):
            d = kh.strip().splitlines()
            if len(d) >= 2:
                i = 1 if "-->" in d[1] else (0 if "-->" in d[0] else None)
                if i is None:
                    continue
                a, b = d[i].split("-->")
                ra.append((_giay(a), _giay(b.split()[0]), " ".join(x.strip() for x in d[i + 1:])))
    return [x for x in ra if x[2] and x[1] > x[0]]


def ghi_srt(cac, duong):
    Path(duong).write_text("".join("%d\n%s --> %s\n%s\n\n" % (i, _srt_giay(a), _srt_giay(b), t)
                                   for i, (a, b, t) in enumerate(cac, 1)), encoding="utf-8")


# ---------- chia dòng ----------
def chia_dong(tu, do_rong, gioi_han):
    """Chia danh sách từ thành các dòng không vượt giới hạn (tham lam)."""
    dong, hien = [], []
    for w in tu:
        thu = hien + [w]
        if hien and do_rong(" ".join(thu)) > gioi_han:
            dong.append(hien)
            hien = [w]
        else:
            hien = thu
    if hien:
        dong.append(hien)
    return dong


def chia_deu(tu, n):
    """Chia danh sách từ thành n khối có số ký tự gần bằng nhau."""
    tong = sum(len(w) + 1 for w in tu)
    khoi, hien, dem = [], [], 0
    for w in tu:
        hien.append(w)
        dem += len(w) + 1
        if len(khoi) < n - 1 and dem >= tong * (len(khoi) + 1) / n:
            khoi.append(hien)
            hien = []
    if hien:
        khoi.append(hien)
    return khoi


def can_bang(dong, do_rong, gioi_han):
    """Hai dòng: dời điểm ngắt cho đều, tránh dòng sau chỉ một từ lẻ loi."""
    if len(dong) != 2:
        return [" ".join(d) for d in dong]
    tu = dong[0] + dong[1]
    tot = None
    for i in range(1, len(tu)):
        a, b = " ".join(tu[:i]), " ".join(tu[i:])
        wa, wb = do_rong(a), do_rong(b)
        if wa <= gioi_han and wb <= gioi_han and (tot is None or max(wa, wb) < tot[0]):
            tot = (max(wa, wb), a, b)
    return [tot[1], tot[2]] if tot else [" ".join(d) for d in dong]


def chia_cau(cac, do_rong, gioi_han, max_dong):
    """Mỗi câu thành một hay nhiều phụ đề, mỗi phụ đề tối đa max_dong dòng; chia thời gian theo số chữ."""
    ra = []
    for a, b, t in cac:
        tu = t.split()
        dong = chia_dong(tu, do_rong, gioi_han)
        trang = [dong[i:i + max_dong] for i in range(0, len(dong), max_dong)]
        if len(trang) > 1:
            # dồn đều chữ cho các phụ đề, tránh phụ đề cuối chỉ có vài chữ
            khoi = chia_deu(tu, len(trang))
            moi = [chia_dong(k, do_rong, gioi_han) for k in khoi]
            if all(len(m) <= max_dong for m in moi):
                trang = moi
        n_chu = [sum(len(w) for d in tr for w in d) for tr in trang]
        tong = max(1, sum(n_chu))
        t0 = a
        for tr, n in zip(trang, n_chu):
            t1 = t0 + (b - a) * n / tong
            ra.append((t0, t1, "\n".join(can_bang(tr, do_rong, gioi_han))))
            t0 = t1
    return ra


# ---------- font ----------
def _anh_thieu(font):
    from PIL import Image, ImageDraw
    def hinh(ch):
        im = Image.new("L", (80, 80), 0)
        ImageDraw.Draw(im).text((5, 5), ch, font=font, fill=255)
        return im.tobytes()
    trong = hinh("\uFFFE")
    return [c for c in CHU_THU if hinh(c) == trong or not any(hinh(c))]


def font_du_dau(duong):
    from PIL import ImageFont
    try:
        return not _anh_thieu(ImageFont.truetype(str(duong), 48))
    except OSError:
        return False


def tim_font(font=None):
    ds = ([font] if font else []) + [str(THU_MUC_FONT / FONT_TAI[1])] + FONT_UNG_VIEN
    for p in ds:
        if p and Path(p).is_file() and font_du_dau(p):
            return str(p)
    sys.exit("Không tìm thấy font đủ dấu tiếng Việt.\n"
             "Cách 1: chạy `phu_de.py font --tai-font` để tải Be Vietnam Pro (font miễn phí, giấy phép OFL).\n"
             "Cách 2: truyền --font đường-dẫn-tới-file.ttf (font có dấu tiếng Việt).")


def tai_font():
    THU_MUC_FONT.mkdir(parents=True, exist_ok=True)
    dich = THU_MUC_FONT / FONT_TAI[1]
    print("Tải", FONT_TAI[0])
    with urllib.request.urlopen(FONT_TAI[0], timeout=60) as r:
        du_lieu = r.read()
    if len(du_lieu) < 10000:
        sys.exit("Tải font lỗi (file quá nhỏ).")
    dich.write_bytes(du_lieu)
    print("Đã lưu:", dich, "(Be Vietnam Pro, giấy phép SIL OFL 1.1)")


# ---------- ffmpeg ----------
def ffmpeg(args, cwd=None, han=3600):
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=han, cwd=cwd)
    except FileNotFoundError:
        sys.exit("Không tìm thấy ffmpeg. Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh.")
    if r.returncode:
        sys.exit("ffmpeg lỗi:\n" + "\n".join(r.stderr.strip().splitlines()[-8:]))


def do_video(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation:format=duration",
                        "-of", "json", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        j = json.loads(r.stdout)
        s = j["streams"][0]
        w, h = int(s["width"]), int(s["height"])
        for sd in s.get("side_data_list", []):
            if "rotation" in sd and abs(int(float(sd["rotation"]))) % 180 == 90:
                w, h = h, w
        return w, h, float(j["format"]["duration"])
    except (KeyError, IndexError, ValueError):
        sys.exit("Không đọc được thông tin video: %s" % f)


# ---------- lệnh ----------
def lenh_srt(a):
    cac = doc_loi(a.vao)
    ra = chia_cau(cac, len, a.max_ky_tu, a.max_dong)
    out = a.o or str(Path(a.vao).with_name(Path(a.vao).stem + "-chia.srt"))
    ghi_srt(ra, out)
    print("Xong: %d câu -> %d phụ đề. File: %s" % (len(cac), len(ra), out))


def lenh_ghi(a):
    from PIL import Image, ImageDraw, ImageFont
    video = Path(a.video)
    if not video.is_file():
        sys.exit("Không thấy video: %s" % video)
    W, H, dai = do_video(video)
    font_f = tim_font(a.font)
    co = max(12, int(W * a.co))
    f = ImageFont.truetype(font_f, co)
    do_rong = lambda s: f.getlength(s)
    gioi_han = W * a.rong
    cac = chia_cau(doc_loi(a.loi), do_rong, gioi_han, a.max_dong)
    if not cac:
        sys.exit("Không có câu nào để in.")
    out = Path(a.o) if a.o else video.with_name(video.stem + "-phu-de.mp4")
    if out.resolve() == video.resolve():
        sys.exit("File ra trùng file gốc, dừng.")
    dong_cao = int(co * 1.25)
    vien = max(2, co // 14)
    with tempfile.TemporaryDirectory(prefix="phu-de-") as td:
        td = Path(td)
        trong = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        trong.save(td / "vang.png")
        ds = []
        t_hien = 0.0
        for i, (t0, t1, chu) in enumerate(cac):
            dong = chu.split("\n")
            im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dr = ImageDraw.Draw(im)
            tong_cao = dong_cao * len(dong)
            y = int(H * a.vi_tri - tong_cao / 2)
            y = max(int(H * 0.05), min(y, int(H * 0.80) - tong_cao))   # giữ trong vùng an toàn
            for k, d in enumerate(dong):
                x = (W - f.getlength(d)) / 2
                dr.text((x, y + k * dong_cao), d, font=f, fill=(255, 255, 255, 255),
                        stroke_width=vien, stroke_fill=(0, 0, 0, 255))
            im.save(td / ("c%04d.png" % i))
            t0 = max(t0, t_hien)
            if t0 > t_hien + 0.001:
                ds.append(("vang.png", t0 - t_hien))
            t1 = min(max(t1, t0 + 0.2), dai)
            if t1 > t0:
                ds.append(("c%04d.png" % i, t1 - t0))
                t_hien = t1
        if dai > t_hien:
            ds.append(("vang.png", dai - t_hien))
        if not ds:
            sys.exit("Mốc thời gian lời nằm ngoài video.")
        with open(td / "ds.txt", "w", encoding="utf-8", newline="\n") as o:
            for ten, d in ds:
                o.write("file '%s'\nduration %.3f\n" % (ten, d))
            o.write("file '%s'\n" % ds[-1][0])
        # bước 1: một ffmpeg dựng lớp phụ đề trong suốt; bước 2: một ffmpeg chồng lên video (tuần tự, không nối ống)
        ffmpeg(["-f", "concat", "-safe", "0", "-i", "ds.txt", "-vf", "fps=15,format=argb",
                "-c:v", "qtrle", "-y", "lop.mov"], cwd=str(td))
        ffmpeg(["-i", str(video), "-i", str(td / "lop.mov"), "-filter_complex",
                "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]", "-map", "[v]", "-map", "0:a?",
                "-t", "%.3f" % dai, "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "copy",
                "-movflags", "+faststart", "-y", str(out)])
    print("Xong: %s (%d phụ đề, font %s)" % (out, len(cac), Path(font_f).name))


def lenh_font(a):
    from PIL import Image, ImageDraw, ImageFont
    if a.tai_font:
        tai_font()
    font_f = tim_font(a.font)
    f = ImageFont.truetype(font_f, 72)
    im = Image.new("RGB", (1400, 260), (30, 30, 30))
    dr = ImageDraw.Draw(im)
    dr.text((20, 20), "ƯỜỞẶ ỒỔỖỘ Ằ Ẳ Ẵ Đ đ ơ ư", font=f, fill=(255, 255, 255))
    dr.text((20, 140), "Xin chào, đây là phụ đề", font=f, fill=(255, 214, 0))
    im.save("font-thu.png")
    print("Font dùng được:", font_f, "\nĐã vẽ font-thu.png: mở ra xem có ô vuông hay mất dấu không.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="lenh", required=True)
    s = sp.add_parser("srt")
    s.add_argument("vao")
    s.add_argument("-o")
    s.add_argument("--max-ky-tu", type=int, default=30)
    s.add_argument("--max-dong", type=int, default=2)
    g = sp.add_parser("ghi")
    g.add_argument("video")
    g.add_argument("loi")
    g.add_argument("-o")
    g.add_argument("--font")
    g.add_argument("--co", type=float, default=0.056, help="cỡ chữ theo chiều ngang khung (mặc định 0,056)")
    g.add_argument("--rong", type=float, default=0.84, help="bề ngang tối đa của dòng chữ (mặc định 0,84)")
    g.add_argument("--vi-tri", type=float, default=0.70, help="tâm chữ theo chiều dọc, 0,70 = 70 phần trăm từ trên xuống")
    g.add_argument("--max-dong", type=int, default=2)
    t = sp.add_parser("font")
    t.add_argument("--font")
    t.add_argument("--tai-font", action="store_true")
    a = ap.parse_args()
    {"srt": lenh_srt, "ghi": lenh_ghi, "font": lenh_font}[a.lenh](a)


if __name__ == "__main__":
    main()
