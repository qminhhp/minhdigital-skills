# -*- coding: utf-8 -*-
"""Quét thư mục clip, đặt tên chuẩn theo ngày giờ quay, ghi so-source.csv, tạo bản xem nhẹ 540p (tuỳ chọn).

    python quet.py <thư-mục-clip> [--du-an <thư-mục-dự-án>] [--chay-kho] [--xem-nhe] [--de-quy]
    python quet.py <thư-mục-clip> --che-do doi-ten --dong-y     (chỉ khi thư mục clip chính là <dự-án>/source)

Mặc định CHÉP clip sang <dự-án>/source/ với tên mới; KHÔNG đổi tên, KHÔNG xoá file gốc.
--chay-kho: chỉ in kế hoạch, không ghi gì.
"""
import argparse
import csv
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, ffmpeg, thong_so, VIDEO_EXT

COT = ["ten", "ten_goc", "ngay_quay", "gio_quay", "nguon_ngay", "thoi_luong_giay", "do_phan_giai", "fps", "codec",
       "co_am_thanh", "am_luong_db", "co_tieng_noi", "md5", "dung_luong_mb", "duong_dan_goc", "trang_thai_drive", "xem_nhe"]


def doc_so(f):
    if not f.exists():
        return [], list(COT)
    with open(f, encoding="utf-8-sig", newline="") as fh:
        r = csv.DictReader(fh)
        rows = list(r)
        cot = list(r.fieldnames or COT)
    for c in COT:
        if c not in cot:
            cot.append(c)
    return rows, cot


def ghi_so(f, rows, cot):
    tam = f.with_suffix(".csv.tam")
    with open(tam, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cot, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cot})
    tam.replace(f)


def gio_quay(ts, file):
    """Giờ quay theo múi giờ máy: creation_time (UTC) trong file; không có thì mẫu ngày giờ trong tên file; không có nữa thì giờ sửa file (ghi rõ nguồn)."""
    if ts:
        try:
            d = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            return d.astimezone(), "creation_time"
        except Exception:
            pass
    m = re.search(r"(20\d{2})[-_]?([01]\d)[-_]?([0-3]\d)[-_ T]?([0-2]\d)[-_]?([0-5]\d)[-_]?([0-5]\d)", file.stem)
    if m:
        try:
            return dt.datetime(*[int(x) for x in m.groups()]), "ten-file"
        except ValueError:
            pass
    return dt.datetime.fromtimestamp(file.stat().st_mtime), "gio-sua-file"


def do_tieng_noi(f, tam):
    """Đo âm lượng + dò tiếng nói thô trong dải 300–3400 Hz (lọc gió/ồn thấp). Trả (có_âm, mean_dB, kết_luận).
    Kết luận 'co' / 'khong' / 'nghi' chỉ là gợi ý: bước footage-analysis mới chốt bằng bóc lời."""
    import numpy as np
    chung.can_thu_vien("numpy")
    wav = tam / "do-am.wav"
    try:
        ffmpeg(["-i", str(f), "-vn", "-ac", "1", "-ar", "16000", "-af", "highpass=f=300,lowpass=f=3400", "-t", "600", str(wav)], han=300)
    except Loi:
        return False, None, "khong"
    import wave
    with wave.open(str(wav), "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768
    wav.unlink(missing_ok=True)
    if len(x) < 16000:
        return True, None, "khong"
    n = 320  # 20 ms
    k = len(x) // n
    rms = np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    mean_db = float(20 * np.log10(np.sqrt((x ** 2).mean() + 1e-12)))
    tich_cuc = db > -42
    ti_le = float(tich_cuc.mean())
    muc = float(np.percentile(db, 90))
    if ti_le >= 0.30 and muc > -30:
        kl = "co"
    elif ti_le < 0.08 or muc < -38:
        kl = "khong"
    else:
        kl = "nghi"
    return True, round(mean_db, 1), kl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("thu_muc")
    ap.add_argument("--du-an")
    ap.add_argument("--che-do", choices=["chep", "doi-ten"], default="chep")
    ap.add_argument("--dong-y", action="store_true", help="bắt buộc khi --che-do doi-ten (người dùng đã đồng ý)")
    ap.add_argument("--xem-nhe", action="store_true")
    ap.add_argument("--de-quy", action="store_true")
    ap.add_argument("--chay-kho", action="store_true")
    a = ap.parse_args()
    nguon = Path(a.thu_muc).expanduser().resolve()
    if not nguon.is_dir():
        raise Loi("Không thấy thư mục clip: %s" % nguon)
    du_an = chung.du_an_tu_dong(a.du_an)
    dich = du_an / "source"
    if a.che_do == "doi-ten":
        if nguon != dich.resolve():
            raise Loi("--che-do doi-ten chỉ dùng khi thư mục clip chính là %s. Dùng chế độ chép mặc định." % dich)
        if not a.dong_y and not a.chay_kho:
            raise Loi("Đổi tên file gốc cần người dùng đồng ý. HỎI người dùng, nếu họ đồng ý thì chạy lại kèm --dong-y.")
    glob = nguon.rglob("*") if a.de_quy else nguon.glob("*")
    files = sorted(p for p in glob if p.is_file() and p.suffix.lower() in VIDEO_EXT and not p.name.startswith("."))
    if a.de_quy:
        files = [p for p in files if dich.resolve() not in p.resolve().parents or nguon == dich.resolve()]
    if not files:
        raise Loi("Không thấy clip video nào (%s) trong %s" % (", ".join(sorted(VIDEO_EXT)), nguon))
    f_so = du_an / "so-source.csv"
    rows, cot = doc_so(f_so)
    da_co_md5 = {r.get("md5"): r for r in rows if r.get("md5")}
    ten_dung = {r["ten"] for r in rows}
    tam = du_an / "tam"
    tam.mkdir(exist_ok=True)
    moi = bo = 0
    print("Quét %d clip trong %s%s" % (len(files), nguon, "  [CHẠY KHÔ: không ghi gì]" if a.chay_kho else ""))
    for f in files:
        try:
            ts = thong_so(f)
        except Loi as e:
            print("  BỎ QUA %s: %s" % (f.name, e))
            bo += 1
            continue
        if not ts["dai"] or not ts["w"]:
            print("  BỎ QUA %s: không đọc được hình/thời lượng" % f.name)
            bo += 1
            continue
        d, nguon_ngay = gio_quay(ts["tao_luc"], f)
        goc = d.strftime("%Y-%m-%d_%H%M%S")
        ten, i = goc, 1
        md5 = chung.md5_file(f) if not a.chay_kho else ""
        if md5 and md5 in da_co_md5:
            print("  ĐÃ CÓ trong sổ (trùng md5): %s = %s" % (f.name, da_co_md5[md5]["ten"]))
            continue
        # đã đổi tên từ lần trước (doi-ten)? tên file chính là tên chuẩn thì giữ
        if f.stem in ten_dung and a.che_do == "doi-ten":
            continue
        while ten in ten_dung or (dich / (ten + f.suffix.lower())).exists():
            i += 1
            ten = "%s_%d" % (goc, i)
        ten_dung.add(ten)
        co_am, db, tn = (False, None, "khong")
        if ts["co_am"] and not a.chay_kho:
            co_am, db, tn = do_tieng_noi(f, tam)
        elif ts["co_am"]:
            co_am, tn = True, "(chạy khô: chưa đo)"
        print("  %s -> %s  %.1fs %dx%d %.2ffps tiếng=%s (%s)" % (f.name, ten, ts["dai"], ts["w"], ts["h"], ts["fps"], tn if co_am else "khong-co-am-thanh", nguon_ngay))
        if a.chay_kho:
            moi += 1
            continue
        dst = dich / (ten + f.suffix.lower())
        if a.che_do == "chep":
            dich.mkdir(exist_ok=True)
            shutil.copy2(f, dst)
            if dst.stat().st_size != f.stat().st_size:
                dst.unlink(missing_ok=True)
                raise Loi("Chép %s lỗi (kích thước lệch). Kiểm chỗ trống ổ đĩa." % f.name)
        else:
            f.rename(dst)
        nhe = ""
        if a.xem_nhe:
            (du_an / "xem-nhe").mkdir(exist_ok=True)
            ra = du_an / "xem-nhe" / (ten + ".mp4")
            ca = ["-vf", "scale='if(gt(iw,ih),-2,540)':'if(gt(iw,ih),540,-2)'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30",
                  "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(ra)]
            try:       # giải mã bằng phần cứng khi máy có (clip 4K: 135 s xuống 23 s); không có thì tự rơi về phần mềm
                ffmpeg(["-hwaccel", "auto", "-i", str(dst)] + ca, han=1800)
            except Exception:
                ffmpeg(["-i", str(dst)] + ca, han=1800)
            nhe = "xem-nhe/%s.mp4" % ten
        rows.append({"ten": ten, "ten_goc": f.name, "ngay_quay": d.strftime("%Y-%m-%d"), "gio_quay": d.strftime("%H:%M:%S"),
                     "nguon_ngay": nguon_ngay, "thoi_luong_giay": round(ts["dai"], 1), "do_phan_giai": "%dx%d" % (ts["w"], ts["h"]),
                     "fps": ts["fps"], "codec": ts["codec"], "co_am_thanh": "co" if co_am else "khong",
                     "am_luong_db": "" if db is None else db, "co_tieng_noi": tn if co_am else "khong", "md5": md5,
                     "dung_luong_mb": round(ts["kich_thuoc"] / 1e6, 1), "duong_dan_goc": str(f), "trang_thai_drive": "chua-day", "xem_nhe": nhe})
        ghi_so(f_so, rows, cot)      # ghi ngay sau mỗi clip: tắt giữa chừng không mất sổ
        moi += 1
    if a.chay_kho:
        print("CHẠY KHÔ XONG: sẽ có %d clip mới, %d bỏ qua. CHƯA ghi gì (không chép, không ghi sổ). Chạy lại bỏ --chay-kho để làm thật." % (moi, bo))
        return
    print("XONG: %d clip mới, %d bỏ qua. Sổ: %s" % (moi, bo, f_so))
    if any(r.get("nguon_ngay") == "gio-sua-file" for r in rows):
        print("LƯU Ý: có clip không có creation_time trong file nên tên theo giờ sửa file (cột nguon_ngay = gio-sua-file). Ngày đó có thể không phải ngày quay thật: hỏi người dùng nếu cần đúng.")
    print("BƯỚC TIẾP: footage-analysis (boc-loi.py, luoi.py), hoặc đẩy Drive: python drive.py huong-dan")


if __name__ == "__main__":
    chung.bat_loi(main)
