#!/usr/bin/env python3
"""Soi clip quay thô trước khi dựng: clip nào hỏng thì loại.

Chạy được trên Mac và Windows. Cần: Python 3.10+, ffmpeg + ffprobe trong PATH, Pillow, numpy.

    python3 soi_clip.py <thư mục clip | file clip> [--ra soi-ket-qua] [--de-quy] [--moi 2]

Máy đo (không cần AI, chạy cục bộ): mờ, rung, tối, cháy sáng, che ống kính (hình gần như một màu),
quá ngắn, không có tiếng, chiều xoay ghi trong file. Ra thư mục --ra:
  soi.json          kết quả từng clip (cờ lỗi, đoạn nghi hỏng theo giây, số đo)
  soi.txt           bảng tóm tắt GIỮ / XEM LẠI / LOẠI
  luoi-<clip>.jpg   ảnh lưới, mỗi ô một khung cách nhau --moi giây, có nhãn mm:ss, viền ĐỎ là khung máy nghi hỏng
Máy KHÔNG biết hình có đẹp hay đúng ý không và không đọc chắc được clip xoay đúng chiều chưa:
mở ảnh lưới ra nhìn (hoặc đưa cho AI đọc ảnh) rồi mới quyết.
"""
import argparse
import json
import re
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
try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Thiếu thư viện. Cài: pip install pillow numpy (Mac: pip3).")

DUOI = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".mts", ".m2ts", ".webm", ".mpg", ".3gp"}

# Ngưỡng mặc định, chỉnh bằng tham số dòng lệnh khi cần
NGUONG = {
    "toi": 40.0,        # độ sáng trung bình (0-255) dưới mức này là khung tối
    "chay": 0.12,       # tỉ lệ điểm ảnh trắng cháy (>=250) trên khung từ mức này là cháy
    "mot_mau": 11.0,    # độ lệch chuẩn độ sáng dưới mức này: hình gần như một màu (che ống kính, tay, vải)
    "net": 60.0,        # phương sai Laplace dưới mức này là mờ (đo ở khung 320 điểm ngang)
    "rung": 6.0,        # độ xóc trung bình (điểm ảnh ở khung 320) trên mức này là rung
    "ngan": 1.5,        # giây, ngắn hơn là quá ngắn
    "tieng_cam": -60.0, # dB trung bình dưới mức này là không có tiếng
    "ty_le": 0.30,      # tỉ lệ khung lỗi để kết luận cả clip có lỗi đó (riêng tối: 0,5)
}
RONG = 320


def chay(lenh, han=900):
    try:
        return subprocess.run(lenh, capture_output=True, text=True, timeout=han,
                              encoding="utf-8", errors="replace")
    except FileNotFoundError:
        sys.exit("Không tìm thấy ffmpeg/ffprobe. Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh.")
    except subprocess.TimeoutExpired:
        return None


def do_file(f):
    r = chay(["ffprobe", "-v", "error", "-show_entries",
              "stream=codec_type,width,height,r_frame_rate:stream_tags=rotate:stream_side_data=rotation:format=duration",
              "-of", "json", str(f)], 60)
    try:
        j = json.loads(r.stdout)
        v = next(s for s in j["streams"] if s.get("codec_type") == "video")
        xoay = 0
        for sd in v.get("side_data_list", []):
            if "rotation" in sd:
                xoay = int(float(sd["rotation"]))
        if not xoay and "rotate" in v.get("tags", {}):
            xoay = int(v["tags"]["rotate"])
        w, h = int(v["width"]), int(v["height"])
        if abs(xoay) % 180 == 90:
            w, h = h, w
        return {"dai": float(j["format"]["duration"]), "rong": w, "cao": h, "xoay": xoay,
                "co_audio": any(s.get("codec_type") == "audio" for s in j["streams"])}
    except (StopIteration, KeyError, ValueError, TypeError):
        return None


def am_luong(f, toi_da=30):
    r = chay(["ffmpeg", "-hide_banner", "-nostats", "-t", str(toi_da), "-i", str(f), "-vn",
              "-af", "volumedetect", "-f", "null", "-"], 120)
    m = re.search(r"mean_volume:\s*(-?\d+\.?\d*) dB", r.stderr) if r else None
    return float(m.group(1)) if m else -99.0


def lay_khung(f, dai, fps, thu):
    """Một ffmpeg trích các khung thu nhỏ ra thư mục tạm."""
    r = chay(["ffmpeg", "-hide_banner", "-v", "error", "-t", "%.2f" % dai, "-i", str(f), "-an",
              "-vf", "fps=%g,scale=%d:-2,format=yuv420p" % (fps, RONG), "-pix_fmt", "yuvj420p", "-q:v", "3",
              str(thu / "%05d.jpg")], 900)
    if r is None:
        sys.exit("ffmpeg chạy quá hạn khi trích khung %s" % f)
    return sorted(thu.glob("*.jpg"))


def laplace_var(a):
    lap = -4 * a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
    return float(lap.var())


def dich_chuyen(a, b):
    """Độ dịch (dx, dy) của khung b so với a, bằng tương quan pha."""
    A, B = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    R = A * np.conj(B)
    R /= np.maximum(np.abs(R), 1e-9)
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    h, w = r.shape
    return (x if x < w // 2 else x - w), (y if y < h // 2 else y - h)


def soi_mot(f, ngu, moi, ra):
    tt = do_file(f)
    if not tt:
        return {"clip": f.name, "loi_doc": True, "ket_luan": "LOẠI", "co": ["không đọc được file"], "doan_nghi_hong": []}
    dai = min(tt["dai"], 180.0)
    fps = 4.0 if dai > 60 else 6.0
    with tempfile.TemporaryDirectory(prefix="soi-clip-") as td:
        anh = lay_khung(f, dai, fps, Path(td))
        if not anh:
            return {"clip": f.name, "dai": round(tt["dai"], 2), "ket_luan": "LOẠI",
                    "co": ["không trích được khung hình"], "doan_nghi_hong": []}
        xam = [np.asarray(Image.open(p).convert("L"), dtype=np.float32) for p in anh]
        mau = [Image.open(p).convert("RGB").copy() for p in anh]
    n = len(xam)
    sang = [float(a.mean()) for a in xam]
    lech = [float(a.std()) for a in xam]
    chay_sang = [float((a >= 250).mean()) for a in xam]
    net = [laplace_var(a) for a in xam]
    khung_loi = []
    for i in range(n):
        ly = []
        if sang[i] < ngu["toi"]:
            ly.append("tối")
        if chay_sang[i] >= ngu["chay"]:
            ly.append("cháy sáng")
        if lech[i] < ngu["mot_mau"] and sang[i] >= ngu["toi"]:
            ly.append("một màu/che ống kính")
        if net[i] < ngu["net"] and lech[i] >= ngu["mot_mau"]:
            ly.append("mờ")
        khung_loi.append(ly)
    # rung: độ xóc của chuyển động giữa các khung liên tiếp (quay lia đều không bị tính là xóc)
    dich = [dich_chuyen(xam[i - 1], xam[i]) for i in range(1, n)] if n >= 3 else []
    rung_do = None
    if len(dich) >= 2:
        gia_toc = [abs(dich[i][0] - dich[i - 1][0]) + abs(dich[i][1] - dich[i - 1][1]) for i in range(1, len(dich))]
        rung_do = float(np.mean(gia_toc)) if gia_toc else 0.0
    ty = lambda ten: sum(ten in ly for ly in khung_loi) / n
    co = []
    if tt["dai"] < ngu["ngan"]:
        co.append("quá ngắn")
    if ty("tối") >= 0.5:
        co.append("tối")
    if ty("cháy sáng") >= ngu["ty_le"]:
        co.append("cháy sáng")
    if ty("một màu/che ống kính") >= ngu["ty_le"]:
        co.append("một màu/che ống kính")
    if ty("mờ") >= 0.5:
        co.append("mờ")
    if rung_do is not None and rung_do > ngu["rung"]:
        co.append("rung")
    am = am_luong(f) if tt["co_audio"] else -99.0
    co_tieng = am > ngu["tieng_cam"]
    if not co_tieng:
        co.append("không có tiếng")
    ghi_chu = []
    if tt["xoay"]:
        ghi_chu.append("file ghi xoay %d độ (ffmpeg tự xoay khi nén lại); xem ảnh lưới để chắc đúng chiều" % tt["xoay"])
    if tt["rong"] > tt["cao"]:
        ghi_chu.append("clip ngang %dx%d" % (tt["rong"], tt["cao"]))
    nang = {"quá ngắn", "tối", "một màu/che ống kính", "mờ"}
    nhe = {"cháy sáng", "rung"}
    # đoạn nghi hỏng theo giây (gộp khung liền nhau cùng lý do, bỏ đoạn dưới 1 giây)
    doan = []
    for i, ly in enumerate(khung_loi):
        for l in ly:
            t0, t1 = i / fps, (i + 1) / fps
            if doan and doan[-1][2] == l and t0 - doan[-1][1] < 0.01:
                doan[-1][1] = t1
            else:
                doan.append([t0, t1, l])
    doan = [[round(a, 1), round(b, 1), l] for a, b, l in doan if b - a >= 1.0]
    if any(c in nang for c in co):
        kl = "LOẠI"
    elif any(c in nhe for c in co) or doan:
        kl = "XEM LẠI"
    else:
        kl = "GIỮ"
    # ảnh lưới
    buoc = max(1, int(round(moi * fps)))
    chon = list(range(0, n, buoc))[:48]
    cw = 160
    ch = max(60, int(cw * mau[0].height / mau[0].width))
    cot = 8
    hang = (len(chon) + cot - 1) // cot
    luoi = Image.new("RGB", (cot * cw, hang * ch), (20, 20, 20))
    dr = ImageDraw.Draw(luoi)
    try:
        ft = ImageFont.load_default(size=14)
    except TypeError:
        ft = ImageFont.load_default()
    for k, i in enumerate(chon):
        x, y = (k % cot) * cw, (k // cot) * ch
        luoi.paste(mau[i].resize((cw, ch)), (x, y))
        t = i / fps
        nhan = "%02d:%02d" % (int(t) // 60, int(t) % 60)
        dr.rectangle([x, y, x + 46, y + 17], fill=(0, 0, 0))
        dr.text((x + 3, y + 1), nhan, font=ft, fill=(255, 255, 255))
        if khung_loi[i]:
            dr.rectangle([x, y, x + cw - 1, y + ch - 1], outline=(255, 0, 0), width=3)
    ra.mkdir(parents=True, exist_ok=True)
    ten_luoi = "luoi-%s.jpg" % f.stem
    luoi.save(ra / ten_luoi, quality=85)
    return {"clip": f.name, "dai": round(tt["dai"], 2), "khung": "%dx%d" % (tt["rong"], tt["cao"]), "xoay_ghi_trong_file": tt["xoay"],
            "co_tieng": co_tieng, "am_luong_db": am if am > -99 else None,
            "so_do": {"sang_tb": round(sum(sang) / n, 1), "net_trung_vi": round(float(np.median(net)), 1),
                      "rung": None if rung_do is None else round(rung_do, 2),
                      "ty_le_khung_toi": round(ty("tối"), 2), "ty_le_khung_chay": round(ty("cháy sáng"), 2),
                      "ty_le_khung_mot_mau": round(ty("một màu/che ống kính"), 2), "ty_le_khung_mo": round(ty("mờ"), 2)},
            "co": co, "ghi_chu": ghi_chu, "doan_nghi_hong": doan, "anh_luoi": ten_luoi, "ket_luan": kl}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nguon", help="thư mục clip hoặc một file clip")
    ap.add_argument("--ra", default="soi-ket-qua", help="thư mục ghi kết quả (mặc định: soi-ket-qua)")
    ap.add_argument("--de-quy", action="store_true", help="đi cả thư mục con")
    ap.add_argument("--moi", type=float, default=2.0, help="ảnh lưới: một ô mỗi bao nhiêu giây (mặc định 2)")
    for k, v in NGUONG.items():
        ap.add_argument("--nguong-" + k.replace("_", "-"), type=float, default=v)
    a = ap.parse_args()
    ngu = {k: getattr(a, "nguong_" + k) for k in NGUONG}
    p = Path(a.nguon)
    if p.is_dir():
        ds = sorted((p.rglob("*") if a.de_quy else p.iterdir()), key=lambda x: x.name.lower())
        ds = [x for x in ds if x.is_file() and x.suffix.lower() in DUOI and not x.name.startswith(".")]
    elif p.is_file():
        ds = [p]
    else:
        sys.exit("Không thấy: %s" % p)
    if not ds:
        sys.exit("Không có clip nào (đuôi: %s)." % " ".join(sorted(DUOI)))
    ra = Path(a.ra)
    kq = []
    for i, f in enumerate(ds, 1):
        print("[%d/%d] %s" % (i, len(ds), f.name), flush=True)
        kq.append(soi_mot(f, ngu, a.moi, ra))
    ra.mkdir(parents=True, exist_ok=True)
    (ra / "soi.json").write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")
    dong = []
    for o in kq:
        dong.append("%-8s %-40s %6ss  %s" % (o["ket_luan"], o["clip"][:40], o.get("dai", "?"), ", ".join(o["co"]) or "-"))
        for t0, t1, ly in o.get("doan_nghi_hong", [])[:6]:
            dong.append("           giây %s-%s: %s" % (t0, t1, ly))
        for g in o.get("ghi_chu", []):
            dong.append("           ghi chú: %s" % g)
    dem = {k: sum(o["ket_luan"] == k for o in kq) for k in ("GIỮ", "XEM LẠI", "LOẠI")}
    dong.append("\nTổng %d clip: GIỮ %d, XEM LẠI %d, LOẠI %d. Mở ảnh lưới (viền đỏ = khung nghi hỏng) để chốt." % (
        len(kq), dem["GIỮ"], dem["XEM LẠI"], dem["LOẠI"]))
    txt = "\n".join(dong)
    (ra / "soi.txt").write_text(txt + "\n", encoding="utf-8")
    print(txt)
    print("Kết quả ở:", ra.resolve())


if __name__ == "__main__":
    main()
