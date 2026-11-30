#!/usr/bin/env python3
"""Chỉnh màu video bằng ffmpeg, 4 kiểu có sẵn. Không bao giờ ghi đè file gốc.

Chạy được trên Mac và Windows. Cần: Python 3.10+, ffmpeg + ffprobe trong PATH.

    python3 chinh_mau.py xem  video.mp4 [--kieu dienanh]          ảnh gốc | đã chỉnh để nhìn
    python3 chinh_mau.py thu  video.mp4 [--kieu ...] [--tu 10] [--dai 8]   đoạn ngắn, trái gốc | phải đã chỉnh
    python3 chinh_mau.py chay video.mp4 [--kieu ...]              chỉnh cả video
    python3 chinh_mau.py lut  [--kieu ...]                        xuất file .cube (chỉ phần màu)

Kiểu: nhe | dienanh (mặc định) | manh | sang
Vặn tay thêm (ghi đè kiểu): --lift --nen --bong --tp --am --dam --ruc --hat --net --crf
Kết quả ghi vào thư mục --ra (mặc định: thư mục "chinh-mau-ket-qua" cạnh video).
"""
import argparse
import struct
import subprocess
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import tempfile
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")

# lift: sức đẩy sáng cảnh tối (0 tắt, 1 tối đa)   nen: nâng vùng đen (0 đen đặc, 0.06 mờ sương)
# bong: mở bóng, kéo mặt người trong cảnh tối lên  tp: tương phản   am: độ ám xanh/vàng điện ảnh
# dam: độ đậm màu   ruc: độ rực (chỉ đẩy màu nhạt, giữ màu da)   hat: hạt phim   net: độ nét
KIEU = {
    "nhe":     dict(lift=0.35, nen=0.020, bong=0.10, tp=1.02, am=0.5, dam=1.03, ruc=0.12, hat=0, net=0.25),
    "dienanh": dict(lift=0.60, nen=0.035, bong=0.18, tp=1.03, am=1.0, dam=1.06, ruc=0.20, hat=1, net=0.35),
    "manh":    dict(lift=0.70, nen=0.045, bong=0.16, tp=1.10, am=1.5, dam=1.12, ruc=0.28, hat=3, net=0.45),
    "sang":    dict(lift=0.85, nen=0.030, bong=0.28, tp=0.98, am=0.7, dam=1.05, ruc=0.18, hat=2, net=0.30),
}


def chay_ffmpeg(args, gioi_han=3600):
    """Mỗi lần đúng một ffmpeg, chạy tuần tự."""
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", *args],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=gioi_han)
    except FileNotFoundError:
        sys.exit("Không tìm thấy ffmpeg. Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh.")
    if r.returncode != 0:
        sys.exit("ffmpeg lỗi:\n" + "\n".join(r.stderr.strip().splitlines()[-8:]))


def thoi_luong(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return float(r.stdout.strip())
    except ValueError:
        sys.exit("Không đọc được thời lượng: %s" % f)


def tham_so(a):
    p = dict(KIEU[a.kieu])
    for k in p:
        v = getattr(a, k)
        if v is not None:
            p[k] = v
    return p


def bo_loc_mau(p):
    """Phần MÀU thuần, đưa được vào LUT."""
    n, b = p["nen"], p["bong"]
    diem = [(0.0, n), (0.15, n + b), (0.35, 0.35 + b * 0.28), (0.50, 0.545), (0.85, 0.888), (1.0, 0.99)]
    cong = " ".join("%.3f/%.3f" % d for d in diem)
    g = dict(rs=-0.030, gs=-0.008, bs=0.060, rm=0.020, gm=0.000, bm=-0.012,
             rh=0.050, gh=0.012, bh=-0.040)
    cb = ":".join("%s=%.4f" % (k, v * p["am"]) for k, v in g.items())
    return ("curves=master='%s',colorbalance=%s,vibrance=intensity=%s,"
            "eq=saturation=%s:contrast=%s:gamma=1.02" % (cong, cb, p["ruc"], p["dam"], p["tp"]))


def bo_loc_day_du(p):
    """Thêm phần tự đẩy sáng cảnh tối (không nhét được vào LUT) + nét + hạt."""
    s = ("format=gbrp,normalize=blackpt=black:whitept=white:smoothing=120:independence=0:strength=%s,%s,"
         "unsharp=3:3:%s:3:3:0.0" % (p["lift"], bo_loc_mau(p), p["net"]))
    if int(p["hat"]) != 0:
        s += ",noise=alls=%s:allf=t+u" % int(p["hat"])
    return s + ",format=yuv420p"


def thu_muc_ra(a, goc):
    d = Path(a.ra) if a.ra else goc.resolve().parent / "chinh-mau-ket-qua"
    d.mkdir(parents=True, exist_ok=True)
    return d


def lenh_xem(a, p):
    goc = Path(a.video)
    ra = thu_muc_ra(a, goc)
    dai = thoi_luong(goc)
    moc = [round(dai * k / 7, 2) for k in range(1, 7)] if not a.moc else [float(x) for x in a.moc.split(",")]
    loc = bo_loc_day_du(p)
    for t in moc:
        chay_ffmpeg(["-ss", str(t), "-i", str(goc), "-frames:v", "1", "-vf", "scale=900:-2",
                     "-y", str(ra / ("%ss-goc.jpg" % t))])
        chay_ffmpeg(["-ss", str(t), "-i", str(goc), "-frames:v", "1", "-vf", loc + ",scale=900:-2",
                     "-y", str(ra / ("%ss-%s.jpg" % (t, a.kieu)))])
    print("Xong. Ảnh ở:", ra)


def lenh_thu(a, p):
    goc = Path(a.video)
    ra = thu_muc_ra(a, goc)
    loc = bo_loc_day_du(p)
    f = ra / ("thu-%s-%ss.mp4" % (a.kieu, a.tu))
    chay_ffmpeg(["-ss", str(a.tu), "-t", str(a.dai), "-i", str(goc), "-filter_complex",
                 "[0:v]split=2[a][b];[a]%s[sau];[b]scale=iw:ih[truoc];[truoc][sau]hstack=2,scale=1920:-2" % loc,
                 "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-an", "-y", str(f)])
    print("Xong:", f, "(trái gốc | phải đã chỉnh)")


def lenh_chay(a, p):
    goc = Path(a.video)
    ra = thu_muc_ra(a, goc)
    f = ra / ("%s-%s.mp4" % (goc.stem, a.kieu))
    if f.resolve() == goc.resolve():
        sys.exit("File kết quả trùng file gốc, dừng.")
    chay_ffmpeg(["-i", str(goc), "-vf", bo_loc_day_du(p), "-c:v", "libx264", "-crf", str(a.crf),
                 "-preset", "medium", "-pix_fmt", "yuv420p", "-profile:v", "high",
                 "-c:a", "copy", "-movflags", "+faststart", "-y", str(f)])
    print("Xong:", f, "(file gốc vẫn nguyên)")


def lenh_lut(a, p):
    ra = Path(a.ra) if a.ra else Path.cwd()
    ra.mkdir(parents=True, exist_ok=True)
    cap = 36
    with tempfile.TemporaryDirectory() as td:
        raw = Path(td) / "hald.raw"
        chay_ffmpeg(["-f", "lavfi", "-i", "haldclutsrc=6", "-vf", "format=rgb48le," + bo_loc_mau(p),
                     "-frames:v", "1", "-pix_fmt", "rgb48le", "-f", "rawvideo", "-y", str(raw)])
        du_lieu = raw.read_bytes()
    n = cap ** 3
    px = struct.unpack("<%dH" % (n * 3), du_lieu[:n * 6])
    f = ra / ("mau-%s.cube" % a.kieu)
    with open(f, "w", newline="\n", encoding="utf-8") as o:
        o.write('TITLE "%s"\nLUT_3D_SIZE %d\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n' % (a.kieu, cap))
        for i in range(n):
            o.write("%.6f %.6f %.6f\n" % (px[i * 3] / 65535, px[i * 3 + 1] / 65535, px[i * 3 + 2] / 65535))
    print("Xong:", f)
    print("LUT chỉ mang phần màu; phần tự đẩy sáng cảnh tối (lift) phải làm bằng lệnh chay/thu.")


def main():
    ap = argparse.ArgumentParser(description="Chỉnh màu video bằng ffmpeg, không đụng file gốc.")
    ap.add_argument("lenh", choices=["xem", "thu", "chay", "lut"])
    ap.add_argument("video", nargs="?", help="file video (không cần với lệnh lut)")
    ap.add_argument("--kieu", default="dienanh", choices=list(KIEU))
    ap.add_argument("--ra", help="thư mục ghi kết quả")
    ap.add_argument("--moc", help="xem: các mốc giây, ví dụ 5,20,40")
    ap.add_argument("--tu", type=float, default=0, help="thu: bắt đầu từ giây")
    ap.add_argument("--dai", type=float, default=8, help="thu: dài bao nhiêu giây")
    ap.add_argument("--crf", type=int, default=19, help="chay: 17 nét nhất/file to, 21 nhẹ hơn")
    for k, v in KIEU["dienanh"].items():
        ap.add_argument("--" + k, type=float, default=None)
    a = ap.parse_args()
    if a.lenh != "lut":
        if not a.video or not Path(a.video).is_file():
            sys.exit("Cần đường dẫn file video có thật.")
    p = tham_so(a)
    print("kiểu=%s %s" % (a.kieu, " ".join("%s=%s" % kv for kv in p.items())))
    {"xem": lenh_xem, "thu": lenh_thu, "chay": lenh_chay, "lut": lenh_lut}[a.lenh](a, p)


if __name__ == "__main__":
    main()
