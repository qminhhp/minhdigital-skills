# -*- coding: utf-8 -*-
"""Quét thư mục clip, đặt tên chuẩn theo ngày giờ quay, ghi so-source.csv, tạo bản xem nhẹ 540p (tuỳ chọn).

    python quet.py <thư-mục-clip> [--du-an <thư-mục-dự-án>] [--chay-kho] [--xem-nhe] [--de-quy]
    python quet.py <thư-mục-clip> --che-do doi-ten --dong-y     (chỉ khi thư mục clip chính là <dự-án>/source)

Mặc định CHÉP clip sang <dự-án>/source/ với tên mới; KHÔNG đổi tên, KHÔNG xoá file gốc.
--chay-kho: chỉ in kế hoạch, không ghi gì.
Chạy lại cùng lệnh: clip đã có trong sổ (trùng md5) bị bỏ qua; clip đã vào sổ mà chưa có bản xem nhẹ thì chỉ làm bản xem nhẹ.
Mã thoát 0 khi mọi clip xử lý được; 1 khi có clip lỗi thật (clip khác vẫn được làm xong).
"""
import sys
sys.dont_write_bytecode = True
import argparse
import csv
import datetime as dt
import re
import shutil
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, ffmpeg, thong_so, VIDEO_EXT

COT = ["ten", "ten_goc", "ngay_quay", "gio_quay", "nguon_ngay", "thoi_luong_giay", "do_phan_giai", "fps", "codec",
       "co_am_thanh", "am_luong_db", "co_tieng_noi", "md5", "dung_luong_mb", "duong_dan_goc", "trang_thai_drive", "xem_nhe"]
# đuôi tệp thường gặp trong thư mục quay mà KHÔNG phải clip: không cần báo
DUOI_BO_QUA_IM = {".txt", ".csv", ".json", ".md", ".xml", ".thm", ".lrv", ".ds_store", ".ini", ".db", ".srt", ".xmp", ".log"}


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
    Kết luận 'co' / 'khong' / 'nghi' chỉ là gợi ý: bước phan-tich-source mới chốt bằng bóc lời."""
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


def lam_xem_nhe(src, ra):
    ca = ["-vf", "scale='if(gt(iw,ih),-2,540)':'if(gt(iw,ih),540,-2)'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30",
          "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(ra)]
    try:       # giải mã bằng phần cứng khi máy có (clip 4K: 135 s xuống 23 s); không có thì tự rơi về phần mềm
        ffmpeg(["-hwaccel", "auto", "-i", str(src)] + ca, han=1800)
    except Exception:
        ffmpeg(["-i", str(src)] + ca, han=1800)


def khoi_tom_tat(rows):
    """Khối chữ để dán nguyên cho người dùng: mọi con số lấy từ sổ, không tính lại ở nơi khác."""
    def so(r, k):
        try:
            return float(r.get(k) or 0)
        except ValueError:
            return 0.0
    if not rows:
        return "Sổ chưa có clip nào."
    dai = max(rows, key=lambda r: so(r, "thoi_luong_giay"))
    ngan = min(rows, key=lambda r: so(r, "thoi_luong_giay"))
    fps_cao = [r["ten"] for r in rows if so(r, "fps") >= 100]
    return "\n".join([
        "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG:",
        "- Số clip trong sổ: %d" % len(rows),
        "- Tổng dung lượng: %.1f MB" % sum(so(r, "dung_luong_mb") for r in rows),
        "- Tổng thời lượng: %.0f giây" % sum(so(r, "thoi_luong_giay") for r in rows),
        "- Clip không có âm thanh: %d" % sum(1 for r in rows if r.get("co_am_thanh") == "khong"),
        "- Clip có tiếng nói (co): %d; nghi có tiếng nói (nghi): %d" % (sum(1 for r in rows if r.get("co_tieng_noi") == "co"), sum(1 for r in rows if r.get("co_tieng_noi") == "nghi")),
        "- Clip dài nhất: %s (%.1f giây); ngắn nhất: %s (%.1f giây)" % (dai["ten"], so(dai, "thoi_luong_giay"), ngan["ten"], so(ngan, "thoi_luong_giay")),
        "- Clip từ 100 khung/giây trở lên (dùng được cho quay chậm sâu): %s" % (", ".join(fps_cao) or "không có"),
        "- Clip đặt tên theo giờ sửa file (giờ có thể sai, cần hỏi người dùng): %d" % sum(1 for r in rows if r.get("nguon_ngay") == "gio-sua-file"),
        "HẾT KHỐI."])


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
    du_an = Path(a.du_an).expanduser().resolve() if (a.chay_kho and a.du_an) else chung.du_an_tu_dong(a.du_an)      # chạy khô: không tạo gì
    dich = du_an / "source"
    if a.che_do == "doi-ten":
        if nguon != dich.resolve():
            raise Loi("--che-do doi-ten chỉ dùng khi thư mục clip chính là %s. Dùng chế độ chép mặc định." % dich)
        if not a.dong_y and not a.chay_kho:
            raise Loi("Đổi tên file gốc cần người dùng đồng ý. HỎI người dùng, nếu họ đồng ý thì chạy lại kèm --dong-y.")
    glob = nguon.rglob("*") if a.de_quy else nguon.glob("*")
    tat_ca = sorted(p for p in glob if p.is_file() and not p.name.startswith("."))
    files = [p for p in tat_ca if p.suffix.lower() in VIDEO_EXT]
    la = [p for p in tat_ca if p.suffix.lower() not in VIDEO_EXT and p.suffix.lower() not in DUOI_BO_QUA_IM]
    if a.de_quy:
        files = [p for p in files if dich.resolve() not in p.resolve().parents or nguon == dich.resolve()]
    if not files:
        raise Loi("Không thấy clip video nào (%s) trong %s%s" % (", ".join(sorted(VIDEO_EXT)), nguon,
                                                                 (". Có %d tệp đuôi lạ, ví dụ: %s. Hỏi người dùng đó có phải clip không." % (len(la), ", ".join(p.name for p in la[:5]))) if la else ""))
    if la:
        print("CHÚ Ý: %d tệp có đuôi không nằm trong danh sách clip quen (%s) nên KHÔNG được quét: %s%s. "
              "Nếu đó là clip, hỏi người dùng rồi đổi đuôi hoặc chuyển sang mp4 trước." % (
                  len(la), ", ".join(sorted(VIDEO_EXT)), ", ".join(p.name for p in la[:8]), " ..." if len(la) > 8 else ""))
    f_so = du_an / "so-source.csv"
    rows, cot = doc_so(f_so)
    da_co_md5 = {r.get("md5"): r for r in rows if r.get("md5")}
    ten_dung = {r["ten"] for r in rows}
    tam = du_an / "tam"
    if not a.chay_kho:
        tam.mkdir(exist_ok=True)
    moi = bo = da_co = 0
    loi_clip = []
    print("Quét %d clip trong %s%s" % (len(files), nguon, "  [CHẠY KHÔ: không ghi gì]" if a.chay_kho else ""))
    for f in files:
        try:
            ts = thong_so(f)
        except Loi as e:
            print("  LỖI %s: %s" % (f.name, e))
            bo += 1
            loi_clip.append(f.name)
            continue
        if not ts["dai"] or not ts["w"]:
            print("  LỖI %s: không đọc được hình/thời lượng (tệp hỏng hoặc không phải video)" % f.name)
            bo += 1
            loi_clip.append(f.name)
            continue
        d, nguon_ngay = gio_quay(ts["tao_luc"], f)
        goc = d.strftime("%Y-%m-%d_%H%M%S")
        ten, i = goc, 1
        md5 = chung.md5_file(f)                      # chạy khô cũng dò trùng md5 (chỉ ĐỌC tệp, không ghi gì) để báo đúng số clip mới như chạy thật
        if md5 and md5 in da_co_md5:
            r_cu = da_co_md5[md5]
            print("  ĐÃ CÓ trong sổ (trùng md5): %s = %s%s" % (f.name, r_cu["ten"], "  [chạy khô: sẽ bị bỏ qua]" if a.chay_kho else ""))
            da_co += 1
            if a.chay_kho:
                continue
            if a.xem_nhe and not (du_an / "xem-nhe" / (r_cu["ten"] + ".mp4")).exists():
                src_cu = next(iter(sorted(dich.glob(r_cu["ten"] + ".*"))), None)
                if src_cu is not None:
                    try:
                        (du_an / "xem-nhe").mkdir(exist_ok=True)
                        lam_xem_nhe(src_cu, du_an / "xem-nhe" / (r_cu["ten"] + ".mp4"))
                        r_cu["xem_nhe"] = "xem-nhe/%s.mp4" % r_cu["ten"]
                        ghi_so(f_so, rows, cot)
                        print("    đã làm bản xem nhẹ còn thiếu cho %s" % r_cu["ten"])
                    except Exception as e:
                        print("  LỖI bản xem nhẹ của %s: %s" % (r_cu["ten"], e))
                        loi_clip.append(f.name)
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
            tam_chep = dst.with_name(dst.name + ".tam")
            shutil.copy2(f, tam_chep)
            if tam_chep.stat().st_size != f.stat().st_size:
                tam_chep.unlink(missing_ok=True)
                raise Loi("Chép %s lỗi (kích thước lệch). Kiểm chỗ trống ổ đĩa." % f.name)
            tam_chep.replace(dst)
        else:
            f.rename(dst)
        row = {"ten": ten, "ten_goc": f.name, "ngay_quay": d.strftime("%Y-%m-%d"), "gio_quay": d.strftime("%H:%M:%S"),
               "nguon_ngay": nguon_ngay, "thoi_luong_giay": round(ts["dai"], 1), "do_phan_giai": "%dx%d" % (ts["w"], ts["h"]),
               "fps": ts["fps"], "codec": ts["codec"], "co_am_thanh": "co" if co_am else "khong",
               "am_luong_db": "" if db is None else db, "co_tieng_noi": tn if co_am else "khong", "md5": md5,
               "dung_luong_mb": round(ts["kich_thuoc"] / 1e6, 1), "duong_dan_goc": str(f), "trang_thai_drive": "chua-day", "xem_nhe": ""}
        rows.append(row)
        ghi_so(f_so, rows, cot)      # ghi sổ NGAY khi clip đã vào source/: tắt giữa chừng thì chạy lại không tạo bản trùng
        if a.xem_nhe:
            try:
                (du_an / "xem-nhe").mkdir(exist_ok=True)
                lam_xem_nhe(dst, du_an / "xem-nhe" / (ten + ".mp4"))
                row["xem_nhe"] = "xem-nhe/%s.mp4" % ten
                ghi_so(f_so, rows, cot)
            except Exception as e:
                print("  LỖI bản xem nhẹ của %s: %s (clip vẫn nằm trong sổ; chạy lại lệnh này sẽ làm tiếp bản xem nhẹ)" % (ten, e))
                loi_clip.append(f.name)
        moi += 1
    dong_lai = chung.lenh("quet.py", nguon, "--du-an", du_an, *(["--xem-nhe"] if a.xem_nhe else []), *(["--de-quy"] if a.de_quy else []))
    if a.chay_kho:
        print("CHẠY KHÔ XONG: sẽ có %d clip mới, %d clip đã có trong sổ (bỏ qua, trùng md5), %d lỗi. CHƯA ghi gì (không chép, không ghi sổ)." % (moi, da_co, bo))
        print("BƯỚC TIẾP: nếu người dùng đồng ý với tên mới, chạy thật: %s" % chung.lenh("quet.py", nguon, "--du-an", du_an, "--xem-nhe", *(["--de-quy"] if a.de_quy else [])))
        if loi_clip:
            sys.exit(1)
        return
    print("XONG: %d clip mới, %d lỗi. Sổ: %s" % (moi, bo, f_so))
    if any(r.get("nguon_ngay") == "gio-sua-file" for r in rows):
        print("LƯU Ý: có clip không có creation_time trong file nên tên theo giờ sửa file (cột nguon_ngay = gio-sua-file). Ngày đó có thể không phải ngày quay thật: hỏi người dùng nếu cần đúng.")
    print(khoi_tom_tat(rows))
    print("Lệnh chạy lại (an toàn, chỉ làm phần chưa xong): %s" % dong_lai)
    print("BƯỚC TIẾP: skill phan-tich-source, lệnh xem tiến độ: %s" % chung.lenh("tien-do.py", "--du-an", du_an, skill="phan-tich-source"))
    print("Hoặc đẩy Drive (tuỳ chọn): %s" % chung.lenh("drive.py", "huong-dan"))
    if loi_clip:
        print("CÓ %d CLIP LỖI: %s. Các clip khác đã xong. Sửa hoặc bỏ clip lỗi rồi chạy lại lệnh trên." % (len(loi_clip), ", ".join(loi_clip)))
        sys.exit(1)


if __name__ == "__main__":
    chung.bat_loi(main)
