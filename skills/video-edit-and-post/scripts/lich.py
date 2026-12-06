# -*- coding: utf-8 -*-
"""Lịch đăng video 7 ngày. Lập bảng lịch, kiểm trước khi hẹn, người dùng duyệt, đến giờ máy gọi dang.py đăng.

  python lich.py tao-bang --video-thu-muc video --nen-tang youtube,facebook --bat-dau ngay-mai --thong-tin thong-tin.csv --ra lich-dang.csv
  python lich.py kiem lich-dang.csv                    (kiểm từng dòng: tệp, 9:16, độ dài, dung lượng, chữ, giờ, nhạc, nhãn AI, trùng)
  python lich.py xem lich-dang.csv                     (lịch theo ngày, để người dùng xem)
  python lich.py duyet lich-dang.csv --xac-nhan        (ghi dấu đã duyệt; chỉ làm sau khi người dùng nói "duyệt lịch")
  python lich.py chay-toi-han lich-dang.csv            (đăng các bài đến giờ; thêm --chay-kho để KHÔNG đăng, KHÔNG mở trình duyệt)
  python lich.py dat-lich-he-thong lich-dang.csv       (xem trước lịch của hệ điều hành; thêm --xac-nhan để tạo)
  python lich.py ds-lich | go-lich --ten T --xac-nhan | bao-cao lich-dang.csv | danh-dau lich-dang.csv <mã> da-dang|chua-dang|bo-qua

Chế độ chạy khô --chay-kho: không mở trình duyệt, không gọi dang.py, không đổi trạng thái; chỉ in và ghi nhật ký lệnh SẼ chạy.
Khác với --thu của dang.py (cái đó VẪN mở trình duyệt thật).
Mã thoát: 0 ổn, 1 có lỗi cần xử lý, 2 dùng sai lệnh hoặc bảng sai cấu trúc, 3 chưa duyệt hoặc bảng đã đổi sau khi duyệt.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import csv
import datetime
import json
import os
import plistlib
import re
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import lich_chung as L

SCRIPT = Path(__file__).resolve()
SCRIPT_DIR = SCRIPT.parent
TIEN_TO_MAC = "com.dungdangvideo."
TIEN_TO_WIN = "dung-dang-video-"
BANG_PHIEN_BAN = "video-edit-and-post v1"


def loi(msg, ma=2):
    print("LỖI: " + msg)
    sys.exit(ma)


def py_lenh(*phan):
    return " ".join('"%s"' % x if (" " in x or x == "") else x for x in [str(p) for p in phan])


def lenh_buoc_tiep(lenh, bang, *them):
    return py_lenh(sys.executable, SCRIPT, lenh, Path(bang).resolve(), *them)


CHU_KHO = "CHẠY KHÔ (chạy thử, không đăng gì)"
LECH_NEN_TANG = 20          # phút Facebook, Zalo lùi sau YouTube cùng ngày: máy đăng từng bài một


def bay_gio_cua(a):
    s = getattr(a, "gia_dinh_luc", None) or getattr(a, "bay_gio", None)
    if not s:
        return datetime.datetime.now().replace(microsecond=0)
    g = L.phan_tich_gio(s)
    if not g:
        loi("Giờ giả định phải dạng 2026-11-17 08:00 hoặc 17/11/2026 08:00")
    return g


def parse_cot(a):
    anh = {}
    for x in (getattr(a, "cot", None) or []):
        if "=" not in x:
            loi("--cot phải dạng \"Tên cột của bạn=tên_cột_skill\", ví dụ --cot \"Tựa=tieu_de\"")
        k, v = x.split("=", 1)
        anh[k.strip()] = v.strip()
    return anh


def nap_bang(a, can_gio_han=True):
    anh = parse_cot(a)
    try:
        rows, goc = L.doc_bang(a.bang, anh, getattr(a, "bo_qua_cot", None) or [])
        gh = L.doc_gioi_han(getattr(a, "gioi_han", None))
    except L.LoiBang as e:
        loi(str(e))
    L.chuan_hoa(rows)
    ch = gh["chung"]
    for ten, tham in (("so_ngay", "so_ngay_toi_da"), ("khoang_cach", "khoang_cach_phut"), ("toi_da_moi_ngay", "toi_da_moi_ngay_moi_nen_tang")):
        v = getattr(a, ten, None)
        if v is not None:
            ch[tham] = v
    return rows, goc, gh


def gio_ngan(d):
    return d["_gio"].strftime("%d/%m %H:%M") if d["_gio"] else "?"


def in_ket_qua_kiem(rows, bang, bay_gio):
    sai = [d for d in rows if d["_loi"]]
    cb = sum(len(d["_canh"]) for d in rows)
    for d in rows:
        nen = L.NEN_TEN.get(d["_nen"], d["nen_tang"] or "?")
        tt = "ĐẠT" if not d["_loi"] else "LỖI"
        print("Dòng %d [mã %s] %s, %s, %s: %s" % (d["_stt"], d["_ma"], nen, gio_ngan(d), Path(d["video"]).name if d["video"] else "(chưa ghi tệp)", tt))
        for x in d["_loi"]:
            print("   - LỖI: " + x)
        for x in d["_canh"]:
            print("   - cảnh báo: " + x)
    dem = {}
    for d in rows:
        if d["_nen"]:
            dem[d["_nen"]] = dem.get(d["_nen"], 0) + 1
    gios = [d["_gio"] for d in rows if d["_gio"]]
    khoang = "%s đến %s" % (min(gios).strftime("%d/%m/%Y %H:%M"), max(gios).strftime("%d/%m/%Y %H:%M")) if gios else "chưa có giờ hợp lệ"
    ok = not sai
    print("KET QUA: %s" % ("DAT" if ok else "KHONG DAT"))
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    print("Bảng lịch: %s" % Path(bang).name)
    print("Số dòng: %d (%s). Khoảng giờ: %s." % (len(rows), ", ".join("%s %d" % (L.NEN_TEN[k], v) for k, v in sorted(dem.items())) or "chưa rõ nền tảng", khoang))
    print("Dòng đạt: %d. Dòng có lỗi: %d. Cảnh báo: %d." % (len(rows) - len(sai), len(sai), cb))
    if sai:
        print("Cần sửa trước khi hẹn:")
        nhom = []
        for d in sai:
            ten = Path(d["video"]).name if d["video"] else "(chưa ghi tệp)"
            ly = "; ".join(x.rstrip(".")[:90] for x in d["_loi"][:2]) + (" (và %d lỗi nữa)" % (len(d["_loi"]) - 2) if len(d["_loi"]) > 2 else "")
            if nhom and nhom[-1][1] == ten and nhom[-1][2] == ly:
                nhom[-1][0].append(d["_stt"])
            else:
                nhom.append([[d["_stt"]], ten, ly])
        for stts, ten, ly in nhom:
            print("- dòng %s: %s - %s" % (", ".join(str(x) for x in stts), ten, ly))
    print("=== HẾT KHỐI ===")
    if ok:
        print("Bước tiếp: cho người dùng xem lịch: " + lenh_buoc_tiep("xem", bang))
    else:
        print("Bước tiếp: sửa bảng rồi kiểm lại: " + lenh_buoc_tiep("kiem", bang))
    return ok


def cmd_kiem(a):
    rows, goc, gh = nap_bang(a)
    bay_gio = bay_gio_cua(a)
    ld = L.thu_muc_lich(a.bang)
    L.kiem_bang(rows, goc, gh, bay_gio, ld, lich_su=L.doc_lich_su(), bang=a.bang)
    ok = in_ket_qua_kiem(rows, a.bang, bay_gio)
    sys.exit(0 if ok else 1)


def ngay_trong(co, ngay0, ngay1):
    """Các ngày từ ngay0 đến ngay1 không có bài nào."""
    co_ngay = {d["_gio"].date() for d in co}
    ra, n = [], ngay0
    while n <= ngay1:
        if n not in co_ngay:
            ra.append(n)
        n += datetime.timedelta(days=1)
    return ra


def in_ngay_trong(ds):
    return ", ".join("%s (%s)" % (n.strftime("%d/%m"), L.THU[n.weekday()]) for n in ds)


def cmd_xem(a):
    rows, goc, gh = nap_bang(a)
    ld = L.thu_muc_lich(a.bang)
    tt = L.doc_trang_thai(ld)
    co = sorted([d for d in rows if d["_gio"]], key=lambda d: d["_gio"])
    if not co:
        loi("Bảng chưa có giờ hợp lệ nào.")
    ngay0, ngay1 = co[0]["_gio"].date(), co[-1]["_gio"].date()
    print("LỊCH ĐĂNG TỪ %s ĐẾN %s (%d bài). Bảng: %s" % (ngay0.strftime("%d/%m/%Y"), ngay1.strftime("%d/%m/%Y"), len(rows), Path(a.bang).name))
    ngay = ngay0
    while ngay <= ngay1:
        trong = [d for d in co if d["_gio"].date() == ngay]
        print("%s %s" % (L.THU[ngay.weekday()], ngay.strftime("%d/%m/%Y")))
        if not trong:
            print("  (không đăng)")
        for d in trong:
            nen = L.NEN_TEN.get(d["_nen"], "?")
            che = " (Công khai)" if d["_nen"] == "youtube" and d["_che_do"] == "cong-khai" else (" (Riêng tư)" if d["_nen"] == "youtube" else "")
            noi = (" -> " + d["trang"]) if d["_nen"] == "facebook" and d["trang"] else ((" -> " + d["nhom"]) if d["_nen"] == "zalo" and d["nhom"] else "")
            st = tt.get(d["_ma"], {}).get("trang_thai", "")
            print("  %s  %s%s%s | %s | \"%s\" [mã %s]%s%s" % (d["_gio"].strftime("%H:%M"), nen, che, noi, Path(d["video"]).name, d["tieu_de"][:60], d["_ma"],
                                                          "  (nhãn AI: đăng tay)" if d["_ai"] == "co" else "", ("  <" + st + ">") if st else ""))
        ngay += datetime.timedelta(days=1)
    chua = [d for d in rows if d["_gio"] is None]
    if chua:
        print("Dòng chưa có giờ hợp lệ: %s" % ", ".join(str(d["_stt"]) for d in chua))
    print("(Mã trong ngoặc vuông chỉ dùng cho lệnh danh-dau và sua; không cần nhớ.)")
    # khối dán cho người dùng
    gio_nen = {}
    for d in co:
        if d["_nen"]:
            gio_nen.setdefault(d["_nen"], set()).add(d["_gio"].strftime("%H:%M"))
    cach = None
    theo_video = {}
    for d in co:
        theo_video.setdefault(L.nfc(d["video"]).lower(), []).append(d)
    for ds in theo_video.values():
        for x in ds:
            for y in ds:
                if x is not y and x["_nen"] != y["_nen"] and x["_gio"].date() == y["_gio"].date():
                    m = int(abs((x["_gio"] - y["_gio"]).total_seconds()) // 60)
                    cach = m if cach is None else min(cach, m)
    trong_ngay = ngay_trong(co, ngay0, ngay1)
    yt = [d for d in co if d["_nen"] == "youtube"]
    cong = sum(1 for d in yt if d["_che_do"] == "cong-khai")
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    print("Lịch %s: %d bài, %d video, từ %s đến %s." % (Path(a.bang).name, len(rows), len(theo_video), ngay0.strftime("%d/%m/%Y"), ngay1.strftime("%d/%m/%Y")))
    print("Giờ đăng: " + "; ".join("%s lúc %s" % (L.NEN_TEN[k], ", ".join(sorted(v))) for k, v in sorted(gio_nen.items(), key=lambda kv: list(L.NEN_TEN).index(kv[0]))) + ".")
    if cach:
        print("Cùng một video ở hai nền tảng thì nền tảng sau lùi %d phút so với YouTube, vì máy đăng từng bài một." % cach)
    if trong_ngay:
        print("Ngày không có bài: %s." % in_ngay_trong(trong_ngay))
    if yt:
        print("YouTube: %d bài Riêng tư%s (chỉ Công khai khi bảng ghi cong-khai)." % (len(yt) - cong, (", %d bài Công khai" % cong) if cong else ""))
    print("Đến giờ máy sẽ ĐĂNG THẬT, nhưng chỉ sau khi bạn nói \"duyệt lịch\" và máy đặt lịch đăng thật. Chưa duyệt, chưa đặt lịch thì không đăng gì.")
    print("Trạng thái duyệt hiện tại: %s." % ("ĐÃ DUYỆT" if (L.doc_json(ld / "duyet.json", {}) or {}).get("ma_bang") == L.ma_bang(rows) else "CHƯA DUYỆT"))
    print("=== HẾT KHỐI ===")
    print("Bước tiếp: khi người dùng đã xem video và nói \"duyệt lịch\": " + lenh_buoc_tiep("duyet", a.bang, "--xac-nhan"))


def cmd_duyet(a):
    rows, goc, gh = nap_bang(a)
    bay_gio = bay_gio_cua(a)
    ld = L.thu_muc_lich(a.bang)
    L.kiem_bang(rows, goc, gh, bay_gio, ld, lich_su=L.doc_lich_su(), bang=a.bang)
    sai = [d for d in rows if d["_loi"]]
    if sai:
        in_ket_qua_kiem(rows, a.bang, bay_gio)
        print("KHÔNG DUYỆT: bảng còn lỗi. Sửa xong chạy lại.")
        sys.exit(1)
    if not a.xac_nhan:
        print("Bảng qua kiểm (%d dòng). CHƯA GHI GÌ: thêm --xac-nhan, và CHỈ làm khi người dùng đã xem video và nói rõ \"duyệt lịch\"." % len(rows))
        print("Lệnh: " + lenh_buoc_tiep("duyet", a.bang, "--xac-nhan"))
        return
    ds = {}
    for d in rows:
        ds[d["video"]] = d["_sha"]
    L.ghi_json(ld / "duyet.json", {"duyet_luc": datetime.datetime.now().isoformat(timespec="seconds"), "ma_bang": L.ma_bang(rows), "so_dong": len(rows),
                                   "video_sha256": ds, "cong_cu": BANG_PHIEN_BAN})
    print("ĐÃ DUYỆT bảng %s: %d dòng. Sửa bất cứ ô nào hoặc thay tệp video sau này thì phải duyệt lại." % (Path(a.bang).name, len(rows)))
    print("Bước tiếp: xem trước lịch của hệ điều hành: " + lenh_buoc_tiep("dat-lich-he-thong", a.bang))


# ------------------------------------------------------------------ tạo bảng 7 ngày
def khoa_video(s):
    return L.nfc(Path(str(s)).name).lower()


def doc_thong_tin(p, anh_xa=None, bo_qua=()):
    if not p:
        return {}
    try:
        t = L.doc_csv_tho(p, anh_xa, bo_qua, bat_buoc=["video"], ten="tệp --thong-tin")
    except L.LoiBang as e:
        loi(str(e))
    ra = {}
    for r in t["rows"]:
        d = {c: (L.nfc(r[i]) if len(r) > i else "") for i, c in t["ban_do"].items()}
        ai = L.chuan_co_khong(d.get("nhan_ai", ""))
        if ai:
            d["nhan_ai"] = ai
        if L.chuan_co_khong(d.get("ten_nhac", "")) == "khong":
            d["ten_nhac"] = "khong"
        ra[khoa_video(d["video"])] = d
    return ra


def xep_cho(n, so_ngay, moi_ngay, xep):
    """Cho n bài của MỘT nền tảng: trả danh sách (thứ tự ngày, thứ tự trong ngày). Xếp được tối đa so_ngay x moi_ngay bài."""
    m = min(n, so_ngay * moi_ngay)
    ra, dem = [], {}
    for j in range(m):
        ngay = (j // moi_ngay) if xep == "lien-ngay" else (j * so_ngay) // m
        k = dem.get(ngay, 0)
        dem[ngay] = k + 1
        ra.append((ngay, k))
    return ra


def gio_xep(d0, ngay, k, khung, i_nen):
    h, mi = khung[k % len(khung)]
    return datetime.datetime.combine(d0 + datetime.timedelta(days=ngay), datetime.time(h, mi)) + datetime.timedelta(minutes=LECH_NEN_TANG * i_nen)


def doc_khung(s):
    khung = []
    for x in s.split(","):
        m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*", x)
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            loi("--khung-gio phải dạng 08:00,12:30,19:30")
        khung.append((int(m.group(1)), int(m.group(2))))
    return khung


def lai_ngay(chuoi):
    if chuoi == "ngay-mai":
        return datetime.date.today() + datetime.timedelta(days=1)
    if chuoi == "hom-nay":
        return datetime.date.today()
    try:
        return datetime.datetime.strptime(chuoi, "%Y-%m-%d").date()
    except ValueError:
        loi("--bat-dau là ngay-mai, hom-nay hoặc 2026-11-17.")


def bao_ngay_trong(ngay_co, d0, so_ngay, xep, n_video, moi_ngay):
    """Dòng chữ nói ngày nào trống và vì sao (rỗng nếu không có ngày trống)."""
    tat = [d0 + datetime.timedelta(days=i) for i in range(so_ngay)]
    trong = [n for n in tat if n not in ngay_co]
    if not trong:
        return ""
    ly = ("xếp RẢI ĐỀU %d video trong %d ngày nên có ngày trống; muốn mỗi ngày một video thì dùng --xep lien-ngay" % (n_video, so_ngay)) if xep == "rai-deu" else \
         ("xếp LIỀN NGÀY từ %s, hết video sau ngày %s (%d video, mỗi ngày %d bài) nên các ngày sau trống" % (d0.strftime("%d/%m"), max(ngay_co).strftime("%d/%m"), n_video, moi_ngay))
    return "NGÀY TRỐNG (không có bài): %s. Lý do: %s." % (in_ngay_trong(trong), ly)


def cmd_tao_bang(a):
    ds = []
    for v in (a.video or []):
        ds.append(Path(v))
    if a.video_thu_muc:
        tm = Path(a.video_thu_muc)
        if not tm.is_dir():
            loi("Không thấy thư mục video: %s" % tm)
        ds += sorted([p for p in tm.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".mov", ".m4v") and not p.name.startswith(".")],
                     key=lambda p: [(0, int(x), "") if x.isdigit() else (1, 0, x.lower()) for x in re.findall(r"\d+|\D+", p.name)])
    ds = list(dict.fromkeys(ds))
    bo = {khoa_video(x) for x in (a.bo or [])}
    if bo:
        con = [p for p in ds if khoa_video(p) not in bo and L.nfc(p.stem).lower() not in bo]
        print("Bỏ khỏi lịch theo --bo: %s" % (", ".join(p.name for p in ds if p not in con) or "(không video nào khớp)"))
        ds = con
    if not ds:
        loi("Chưa có video nào. Dùng --video-thu-muc <thư mục> hoặc --video <tệp>.")
    nens = []
    for x in a.nen_tang.split(","):
        n = L.chuan_nen(x)
        if not n:
            loi("Nền tảng '%s' không hiểu. Dùng youtube, facebook, zalo (cách nhau dấu phẩy)." % x)
        if n not in nens:
            nens.append(n)
    gh = L.doc_gioi_han(a.gioi_han)
    toi_da = int(gh["chung"]["so_ngay_toi_da"])
    if not (1 <= a.so_ngay <= toi_da):
        loi("--so-ngay phải từ 1 đến %d (lịch tối đa %d ngày)." % (toi_da, toi_da))
    d0 = lai_ngay(a.bat_dau)
    khung = doc_khung(a.khung_gio)
    if len(khung) < a.moi_ngay:
        loi("--moi-ngay %d nhưng chỉ có %d khung giờ. Thêm khung giờ vào --khung-gio." % (a.moi_ngay, len(khung)))
    info = doc_thong_tin(a.thong_tin, parse_cot(a), a.bo_qua_cot or [])
    thieu_tin = [p.name for p in ds if khoa_video(p) not in info]
    ra = Path(a.ra)
    if ra.exists() and not a.ghi_de:
        loi("Đã có %s. Đổi tên bằng --ra hoặc thêm --ghi-de." % ra)
    rows, chua_xep, ngay_co = [], [], set()
    for i, nen in enumerate(nens):
        slots = xep_cho(len(ds), a.so_ngay, a.moi_ngay, a.xep)
        chua_xep = ds[len(slots):]
        for p, (ngay, k) in zip(ds, slots):
            g = gio_xep(d0, ngay, k, khung, i)
            ngay_co.add(g.date() if i == 0 else (g - datetime.timedelta(minutes=LECH_NEN_TANG * i)).date())
            t = info.get(khoa_video(p), {})
            try:
                rel = os.path.relpath(str(p.resolve()), str(ra.resolve().parent))
            except ValueError:
                rel = str(p.resolve())
            if rel.startswith(".."):
                rel = str(p.resolve())      # tệp nằm ngoài thư mục bảng: ghi đường dẫn đầy đủ cho chắc
            rows.append({"video": rel.replace("\\", "/"), "nen_tang": nen, "gio_dang": g.strftime("%Y-%m-%d %H:%M"), "tieu_de": t.get("tieu_de", ""),
                         "mo_ta": t.get("mo_ta", ""), "trang": a.trang if nen == "facebook" else "", "nhom": a.nhom if nen == "zalo" else "",
                         "che_do": "", "ten_nhac": t.get("ten_nhac", ""), "nguon_nhac": t.get("nguon_nhac", ""), "nhan_ai": t.get("nhan_ai", "")})
    rows.sort(key=lambda r: r["gio_dang"])
    ra.parent.mkdir(parents=True, exist_ok=True)
    with open(ra, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=L.CAC_COT)
        w.writeheader()
        w.writerows(rows)
    L.ghi_json(L.thu_muc_lich(ra) / "xep.json", {"bat_dau": d0.isoformat(), "khung_gio": a.khung_gio, "so_ngay": a.so_ngay, "moi_ngay": a.moi_ngay, "xep": a.xep})
    print("ĐÃ TẠO bảng lịch %d ngày: %s (%d dòng, %d video, nền tảng: %s, cách xếp: %s)" % (
        a.so_ngay, ra.resolve(), len(rows), len(ds), ", ".join(L.NEN_TEN[n] for n in nens), "liền ngày" if a.xep == "lien-ngay" else "rải đều"))
    mau = rows[0]["gio_dang"][11:]
    gio_nen = []
    for i, nen in enumerate(nens):
        hs = sorted({r["gio_dang"][11:] for r in rows if r["nen_tang"] == nen})
        gio_nen.append("%s %s" % (L.NEN_TEN[nen], ", ".join(hs)))
    print("Giờ đăng: " + "; ".join(gio_nen) + ("." if len(nens) < 2 else ". Nền tảng sau lùi %d phút so với YouTube vì máy đăng từng bài một." % LECH_NEN_TANG))
    bt = bao_ngay_trong(ngay_co, d0, a.so_ngay, a.xep, len(ds), a.moi_ngay)
    if bt:
        print(bt)
    if chua_xep:
        print("CHƯA XẾP ĐƯỢC %d video (hết chỗ: %d ngày x %d bài mỗi ngày): %s" % (len(chua_xep), a.so_ngay, a.moi_ngay, ", ".join(p.name for p in chua_xep)))
    if thieu_tin:
        print("Tiêu đề, mô tả, nhạc, nhãn AI của %d video chưa có trong --thong-tin (để trống, máy không tự bịa): %s" % (len(thieu_tin), ", ".join(thieu_tin)))
    print("Mở bảng bằng Excel hoặc Notepad để điền tiếp và sửa giờ; lưu lại dạng CSV UTF-8. Hoặc dùng lệnh sua, bo-video, xep-lai (không cần sửa tay).")
    print("Bước tiếp: kiểm bảng: " + lenh_buoc_tiep("kiem", ra))


# ------------------------------------------------------------------ sửa bảng: bo-video, xep-lai, sua
def nap_tho(a):
    anh = parse_cot(a)
    try:
        t = L.doc_csv_tho(a.bang, anh, getattr(a, "bo_qua_cot", None) or [])
        rows, goc = L.doc_bang(a.bang, anh, getattr(a, "bo_qua_cot", None) or [])
    except L.LoiBang as e:
        loi(str(e))
    L.chuan_hoa(rows)
    return t, rows


def chon_dong(rows, khoa):
    k = L.nfc(khoa).lower()
    khop = [d for d in rows if d["_ma"].lower() == k or khoa_video(d["video"]) == k or L.nfc(Path(d["video"]).stem).lower() == k]
    if not khop:
        loi("Không có video hoặc mã nào khớp \"%s\". Các video trong bảng: %s" % (khoa, ", ".join(sorted({Path(d["video"]).name for d in rows}))))
    return khop


def sau_khi_sua(a, ld, dong_thong_bao):
    print(dong_thong_bao)
    dj = Path(ld) / "duyet.json"
    if dj.exists():
        dj.unlink()
        print("BẢNG ĐÃ ĐỔI nên đã xoá dấu duyệt cũ: PHẢI DUYỆT LẠI trước khi lịch thật đăng được.")
    else:
        print("Bảng chưa duyệt (chưa có dấu duyệt cũ để xoá).")


def tinh_xep_lai(rows, a, ld):
    """Tính giờ mới cho từng dòng theo cách xếp đã lưu (xep.json) hoặc theo tham số. Trả {stt: datetime}."""
    luu = L.doc_json(Path(ld) / "xep.json", {}) or {}
    bat_dau = a.bat_dau or luu.get("bat_dau")
    khung_s = a.khung_gio or luu.get("khung_gio")
    so_ngay = a.so_ngay_xep or luu.get("so_ngay")
    moi_ngay = a.moi_ngay or luu.get("moi_ngay") or 1
    xep = a.xep or luu.get("xep") or "rai-deu"
    thieu = [n for n, v in (("--bat-dau", bat_dau), ("--khung-gio", khung_s), ("--so-ngay", so_ngay)) if not v]
    if thieu:
        loi("Chưa có cách xếp đã lưu của bảng này, cần thêm: %s" % ", ".join(thieu))
    d0 = lai_ngay(bat_dau)
    if d0 < datetime.date.today():
        loi("Ngày bắt đầu %s đã qua. Thêm --bat-dau ngay-mai (hoặc một ngày khác)." % d0.strftime("%d/%m/%Y"))
    khung = doc_khung(khung_s)
    if len(khung) < moi_ngay:
        loi("Mỗi ngày %d bài nhưng chỉ có %d khung giờ." % (moi_ngay, len(khung)))
    cac_nen = [n for n in L.NEN_TEN if any(d["_nen"] == n for d in rows)]
    moi = {}
    for i, nen in enumerate(cac_nen):
        ds = sorted([d for d in rows if d["_nen"] == nen], key=lambda d: (d["_gio"] or datetime.datetime.max, d["_stt"]))
        slots = xep_cho(len(ds), int(so_ngay), int(moi_ngay), xep)
        if len(slots) < len(ds):
            loi("Không xếp hết: %s có %d bài nhưng %d ngày x %d bài mỗi ngày chỉ đủ %d. Bỏ bớt video hoặc tăng --so-ngay/--moi-ngay." % (
                L.NEN_TEN[nen], len(ds), int(so_ngay), int(moi_ngay), len(slots)))
        for d, (ngay, k) in zip(ds, slots):
            moi[d["_stt"]] = gio_xep(d0, ngay, k, khung, i)
    sai = [d for d in rows if d["_stt"] not in moi]
    if sai:
        loi("Có dòng không có nền tảng hợp lệ (dòng %s): sửa bảng trước." % ", ".join(str(d["_stt"]) for d in sai))
    return moi, d0, int(so_ngay), xep, int(moi_ngay)


def ghi_gio_moi(a, t, rows, moi):
    ci = {c: i for i, c in t["ban_do"].items()}["gio_dang"]
    for stt, g in moi.items():
        while len(t["rows"][stt - 1]) <= ci:
            t["rows"][stt - 1].append("")
        t["rows"][stt - 1][ci] = g.strftime("%Y-%m-%d %H:%M")
    L.ghi_csv_tho(a.bang, t, t["rows"])


def cmd_xep_lai(a):
    t, rows = nap_tho(a)
    ld = L.thu_muc_lich(a.bang)
    tt = L.doc_trang_thai(ld)
    da = [d for d in rows if tt.get(d["_ma"], {}).get("trang_thai") == "da-dang"]
    if da:
        loi("Đã có %d bài đăng rồi (%s). Xếp lại sẽ làm lệch lịch sử; chỉ xếp lại bảng chưa đăng bài nào." % (len(da), ", ".join(Path(d["video"]).name for d in da[:3])))
    moi, d0, so_ngay, xep, moi_ngay = tinh_xep_lai(rows, a, ld)
    print("XẾP LẠI %d dòng theo ngày bắt đầu %s, khung giờ %s, %s:" % (len(rows), d0.strftime("%d/%m/%Y"), a.khung_gio or (L.doc_json(ld / "xep.json", {}) or {}).get("khung_gio"), "liền ngày" if xep == "lien-ngay" else "rải đều"))
    for d in sorted(rows, key=lambda x: moi[x["_stt"]]):
        print("  dòng %d: %s %s: %s -> %s" % (d["_stt"], L.NEN_TEN[d["_nen"]], Path(d["video"]).name, gio_ngan(d), moi[d["_stt"]].strftime("%d/%m %H:%M")))
    ngay_co = {(moi[d["_stt"]] - datetime.timedelta(minutes=LECH_NEN_TANG * [n for n in L.NEN_TEN if any(x["_nen"] == n for x in rows)].index(d["_nen"]))).date() for d in rows}
    n_video = len({khoa_video(d["video"]) for d in rows})
    bt = bao_ngay_trong(ngay_co, d0, so_ngay, xep, n_video, moi_ngay)
    if bt:
        print(bt)
    if not a.xac_nhan:
        print("CHƯA GHI GÌ (xem trước). Thêm --xac-nhan để ghi giờ mới vào bảng.")
        return
    ghi_gio_moi(a, t, rows, moi)
    sau_khi_sua(a, ld, "ĐÃ XẾP LẠI giờ của %d dòng trong %s." % (len(rows), Path(a.bang).name))
    print("Bước tiếp: kiểm bảng: " + lenh_buoc_tiep("kiem", a.bang))


def cmd_bo_video(a):
    t, rows = nap_tho(a)
    ld = L.thu_muc_lich(a.bang)
    khop = chon_dong(rows, a.video)
    stt_bo = {d["_stt"] for d in khop}
    if len(stt_bo) >= len(rows):
        loi("Bỏ hết thì không còn dòng nào. Dùng tao-bang để lập bảng mới.")
    print("SẼ BỎ %d dòng khỏi bảng:" % len(khop))
    for d in khop:
        print("  dòng %d: %s %s lúc %s" % (d["_stt"], L.NEN_TEN.get(d["_nen"], "?"), Path(d["video"]).name, gio_ngan(d)))
    con = [d for d in rows if d["_stt"] not in stt_bo]
    if a.xep_lai:
        moi, d0, so_ngay, xep, moi_ngay = tinh_xep_lai(con, a, ld)
        print("Sau đó XẾP LẠI %d dòng còn lại theo cách xếp đã lưu (%s, ngày bắt đầu %s):" % (len(con), "liền ngày" if xep == "lien-ngay" else "rải đều", d0.strftime("%d/%m/%Y")))
        for d in sorted(con, key=lambda x: moi[x["_stt"]]):
            print("  %s %s: %s -> %s" % (L.NEN_TEN[d["_nen"]], Path(d["video"]).name, gio_ngan(d), moi[d["_stt"]].strftime("%d/%m %H:%M")))
    else:
        print("Các dòng còn lại giữ nguyên giờ nên lịch có thể hở ngày. Muốn xếp lại cho liền: thêm --xep-lai (hoặc chạy xep-lai sau).")
    if not a.xac_nhan:
        print("CHƯA GHI GÌ (xem trước). Thêm --xac-nhan để ghi vào bảng.")
        return
    L.ghi_csv_tho(a.bang, t, [r for i, r in enumerate(t["rows"], 1) if i not in stt_bo])
    if a.xep_lai:
        t2, rows2 = nap_tho(a)
        moi2, *_ = tinh_xep_lai(rows2, a, ld)
        ghi_gio_moi(a, t2, rows2, moi2)
    sau_khi_sua(a, ld, "ĐÃ BỎ %d dòng (%s)%s." % (len(khop), ", ".join(sorted({Path(d["video"]).name for d in khop})), " và xếp lại các dòng còn lại" if a.xep_lai else ""))
    print("Bước tiếp: kiểm bảng: " + lenh_buoc_tiep("kiem", a.bang))


TEN_O = {"tieu_de": "tiêu đề", "mo_ta": "mô tả", "ten_nhac": "tên nhạc", "nguon_nhac": "nguồn nhạc", "nhan_ai": "nhãn AI"}


def cmd_sua(a):
    t, rows = nap_tho(a)
    ld = L.thu_muc_lich(a.bang)
    khop = chon_dong(rows, a.video)
    doi = {}
    for tham, cot in (("tieu_de", "tieu_de"), ("mo_ta", "mo_ta"), ("ten_nhac", "ten_nhac"), ("nguon_nhac", "nguon_nhac"), ("nhan_ai", "nhan_ai")):
        v = getattr(a, tham)
        if v is not None:
            doi[cot] = v
    if not doi:
        loi("Chưa nói sửa gì. Dùng --tieu-de, --mo-ta, --ten-nhac, --nguon-nhac hoặc --nhan-ai.")
    ci = {c: i for i, c in t["ban_do"].items()}
    print("SẼ SỬA %d dòng (mọi nền tảng của video đó):" % len(khop))
    for d in khop:
        for cot, v in doi.items():
            print("  dòng %d (%s %s): %s: \"%s\" -> \"%s\"" % (d["_stt"], L.NEN_TEN.get(d["_nen"], "?"), Path(d["video"]).name, TEN_O.get(cot, cot), d[cot], v))
    if not a.xac_nhan:
        print("CHƯA GHI GÌ (xem trước). Thêm --xac-nhan để ghi vào bảng.")
        return
    for d in khop:
        for cot, v in doi.items():
            r = t["rows"][d["_stt"] - 1]
            while len(r) <= ci[cot]:
                r.append("")
            r[ci[cot]] = v
    L.ghi_csv_tho(a.bang, t, t["rows"])
    sau_khi_sua(a, ld, "ĐÃ SỬA %d dòng trong %s." % (len(khop), Path(a.bang).name))
    print("Bước tiếp: kiểm bảng: " + lenh_buoc_tiep("kiem", a.bang))


# ------------------------------------------------------------------ chạy tới giờ
def lenh_dang(d, goc):
    dang = os.environ.get("DDV_LENH_DANG_GIA") or str(SCRIPT_DIR / "dang.py")
    cmd = [sys.executable, dang, d["_nen"], str(L.duong_video(goc, d["video"]).resolve()), "--tieu-de", d["tieu_de"], "--mo-ta", d["mo_ta"]]
    if d["_nen"] == "youtube" and d["_che_do"] == "cong-khai":
        cmd.append("--cong-khai")
    if d["_nen"] == "facebook":
        cmd += ["--trang", d["trang"]]
    if d["_nen"] == "zalo":
        cmd += ["--nhom", d["nhom"]]
    return cmd


def chay_dang(cmd, han):
    """Chạy lệnh đăng, tối đa `han` giây. Quá hạn thì dừng cả cây tiến trình do chính ta mở. Trả (mã, đầu ra)."""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    kw = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT, "env": env}
    if os.name == "nt":
        kw["creationflags"] = 0x00000200   # CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    p = subprocess.Popen(cmd, **kw)
    try:
        out, _ = p.communicate(timeout=han)
        return p.returncode, (out or b"").decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=60)
        else:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
        try:
            out, _ = p.communicate(timeout=30)
        except Exception:
            out = b""
        return 124, (out or b"").decode("utf-8", "replace")


def doc_duyet(ld, rows, bang, kho=False):
    """Trả (dấu duyệt, ghi chú). Đăng thật mà chưa duyệt hoặc bảng đã đổi thì thoát mã 3. Chạy khô thì chạy tiếp (không đăng gì) và ghi chú rõ."""
    dj = L.doc_json(Path(ld) / "duyet.json", None)
    if not dj:
        if kho:
            return None, "bảng chưa duyệt: nếu là lịch thật thì máy sẽ KHÔNG đăng bài nào"
        print("CHƯA DUYỆT: bảng này chưa được người dùng duyệt nên máy không đăng gì. Sau khi người dùng xem video, xem lịch và nói \"duyệt lịch\": " + lenh_buoc_tiep("duyet", bang, "--xac-nhan"))
        sys.exit(3)
    if dj.get("ma_bang") != L.ma_bang(rows):
        if kho:
            return None, "bảng đã đổi sau khi duyệt: nếu là lịch thật thì máy sẽ KHÔNG đăng bài nào cho tới khi duyệt lại"
        print("BẢNG ĐÃ ĐỔI SAU KHI DUYỆT: nội dung bảng khác lúc duyệt nên máy không đăng gì. Xem lại (" + lenh_buoc_tiep("xem", bang) + ") rồi duyệt lại.")
        sys.exit(3)
    return dj, ""


TIEU_KHO = ["thoi_gian", "ma", "nen_tang", "gio_dang", "video", "lenh_se_chay", "ghi_chu"]


def cmd_chay(a):
    rows, goc, gh = nap_bang(a)
    ld = L.thu_muc_lich(a.bang)
    kho = a.chay_kho or os.environ.get("DUNG_DANG_VIDEO_CHI_KHO") == "1"
    if getattr(a, "bay_gio", None) and not kho and not os.environ.get("DDV_LENH_DANG_GIA"):
        loi("--bay-gio không dùng được khi đăng thật. Giả định giờ chỉ có ở --gia-dinh-luc cùng --chay-kho.")
    if a.gia_dinh_luc and not kho:
        loi("--gia-dinh-luc chỉ dùng được cùng --chay-kho (giả định giờ để xem máy sẽ gọi lệnh gì, không đăng). Đăng thật luôn theo giờ thật của máy.")
    dj, ghi_duyet = doc_duyet(ld, rows, a.bang, kho)
    now = bay_gio_cua(a)
    han_tre = datetime.timedelta(minutes=int(a.tre_toi_da if a.tre_toi_da is not None else gh["chung"].get("tre_toi_da_phut", 180)))
    khoa = L.Khoa(ld)
    if not khoa.lay():
        print("ĐANG CÓ LẦN CHẠY KHÁC (%s): lần này không làm gì." % khoa.dang_giu)
        return
    kq = {"da-dang": 0, "chua-dang-nhap": 0, "loi": 0, "tre": 0, "tay": 0, "doi-tep": 0, "khong-qua-kiem": 0, "kho": 0, "chua-den": 0}
    try:
        tt = L.doc_trang_thai(ld)
        den = []
        chua_den = []
        for d in sorted(rows, key=lambda x: x["_gio"] or datetime.datetime.max):
            st = tt.get(d["_ma"], {})
            ts = st.get("trang_thai", "")
            if ts in L.TRANG_THAI_XONG:
                continue
            if d["_gio"] is None or d["_gio"] > now:
                chua_den.append(d)
                continue
            if ts == "chua-dang-nhap":
                try:
                    cu = datetime.datetime.fromisoformat(st.get("luc", ""))
                except ValueError:
                    cu = datetime.datetime.min
                if now - cu < datetime.timedelta(minutes=60):
                    continue
            den.append(d)
        print("[%s] Lịch %s: %d bài đến giờ, %d bài chưa đến giờ.%s" % (now.strftime("%H:%M:%S"), Path(a.bang).name, len(den), len(chua_den),
                                                                       ("  (" + CHU_KHO + (", giả định bây giờ là %s" % now.strftime("%d/%m/%Y %H:%M") if a.gia_dinh_luc else "") + ")") if kho else ""))
        if kho and ghi_duyet:
            print("  LƯU Ý: %s." % ghi_duyet)
        for d in den:
            nen = L.NEN_TEN[d["_nen"]]
            ten = Path(d["video"]).name
            muon = now - d["_gio"]
            if muon > han_tre:
                print("  [%s] %s %s: TRỄ QUÁ HẠN (%d phút, tối đa %d). Không đăng. Dời giờ rồi duyệt lại, hoặc đăng tay." % (d["_ma"], nen, ten, muon.total_seconds() // 60, han_tre.total_seconds() // 60))
                if kho:
                    L.ghi_nhat_ky(ld / "nhat-ky-kho.csv", TIEU_KHO, [now.isoformat(timespec="seconds"), d["_ma"], d["_nen"], d["_gio"].strftime("%Y-%m-%d %H:%M"), ten, "",
                                                                     "tre-qua-han: máy sẽ KHÔNG đăng (trễ %d phút)" % (muon.total_seconds() // 60)])
                if not kho:
                    L.dat_trang_thai(ld, d["_ma"], "tre-qua-han", "trễ %d phút" % (muon.total_seconds() // 60), luc=now)
                    L.ghi_nhat_ky(ld / "nhat-ky.csv", ["thoi_gian", "ma", "nen_tang", "video", "ket_qua", "ma_thoat", "giay", "ghi_chu"],
                                  [now.isoformat(timespec="seconds"), d["_ma"], d["_nen"], ten, "tre-qua-han", "", 0, "trễ %d phút" % (muon.total_seconds() // 60)])
                kq["tre"] += 1
                continue
            p = L.duong_video(goc, d["video"])
            sha_duyet = (dj or {}).get("video_sha256", {}).get(d["video"])
            sha_nay = L.sha256_tep(p) if p.is_file() else None
            if dj is not None and (sha_nay is None or sha_nay != sha_duyet):
                print("  [%s] %s %s: TỆP VIDEO ĐÃ ĐỔI hoặc mất sau khi duyệt. Không đăng. Duyệt lại bảng." % (d["_ma"], nen, ten))
                kq["doi-tep"] += 1
                continue
            loi_d, _ = L.kiem_dong(d, goc, gh, {})
            if loi_d:
                print("  [%s] %s %s: KHÔNG QUA KIỂM lúc đến giờ: %s" % (d["_ma"], nen, ten, loi_d[0]))
                if kho:
                    L.ghi_nhat_ky(ld / "nhat-ky-kho.csv", TIEU_KHO, [now.isoformat(timespec="seconds"), d["_ma"], d["_nen"], d["_gio"].strftime("%Y-%m-%d %H:%M"), ten, "",
                                                                     "khong-qua-kiem: " + loi_d[0][:120]])
                if not kho:
                    L.dat_trang_thai(ld, d["_ma"], "khong-qua-kiem", loi_d[0], luc=now)
                kq["khong-qua-kiem"] += 1
                continue
            if d["_ai"] == "co":
                print("  [%s] %s %s: có nhãn AI, máy không bật được nhãn nên KHÔNG tự đăng. Đăng tay rồi đánh dấu: %s" % (d["_ma"], nen, ten, lenh_buoc_tiep("danh-dau", a.bang, d["_ma"], "da-dang")))
                if kho:
                    L.ghi_nhat_ky(ld / "nhat-ky-kho.csv", TIEU_KHO, [now.isoformat(timespec="seconds"), d["_ma"], d["_nen"], d["_gio"].strftime("%Y-%m-%d %H:%M"), ten, "",
                                                                     "cho-tay: có nhãn AI, máy KHÔNG tự đăng"])
                if not kho:
                    L.dat_trang_thai(ld, d["_ma"], "cho-tay", "nhãn AI: đăng tay", luc=now)
                kq["tay"] += 1
                continue
            cmd = lenh_dang(d, goc)
            if kho:
                print("  [%s] %s %s: ĐẾN GIỜ. Máy SẼ chạy (chạy thử nên không chạy): %s" % (d["_ma"], nen, ten, py_lenh(*cmd[:4], "...")))
                L.ghi_nhat_ky(ld / "nhat-ky-kho.csv", TIEU_KHO,
                              [now.isoformat(timespec="seconds"), d["_ma"], d["_nen"], d["_gio"].strftime("%Y-%m-%d %H:%M"), ten, py_lenh(*cmd[:4], "..."),
                               "den-gio" + ("; " + ghi_duyet if ghi_duyet else "")])
                kq["kho"] += 1
                continue
            print("  [%s] %s %s: ĐANG ĐĂNG ..." % (d["_ma"], nen, ten), flush=True)
            t0 = time.time()
            ma, out = chay_dang(cmd, int(a.han_moi_bai))
            giay = round(time.time() - t0, 1)
            tom = " | ".join(x.strip() for x in out.strip().splitlines()[-3:])[:300]
            ghi = [now.isoformat(timespec="seconds"), d["_ma"], d["_nen"], ten]
            tieu = ["thoi_gian", "ma", "nen_tang", "video", "ket_qua", "ma_thoat", "giay", "ghi_chu"]
            if ma == 0 and re.search(r"^XONG", out, re.M):
                L.dat_trang_thai(ld, d["_ma"], "da-dang", tom, luc=now, sha256=sha_nay, nen=d["_nen"])
                L.ghi_lich_su(d["_nen"], sha_nay, ten, d["_ma"], a.bang)
                L.ghi_nhat_ky(ld / "nhat-ky.csv", tieu, ghi + ["da-dang", ma, giay, tom])
                print("    XONG sau %s giây. %s" % (giay, tom))
                kq["da-dang"] += 1
            elif ma == 2:
                L.dat_trang_thai(ld, d["_ma"], "chua-dang-nhap", tom, luc=now)
                L.ghi_nhat_ky(ld / "nhat-ky.csv", tieu, ghi + ["chua-dang-nhap", ma, giay, tom])
                print("    CHƯA ĐĂNG NHẬP %s. Không đăng gì. Máy thử lại sau 60 phút nếu còn trong hạn trễ. Người dùng cần tự đăng nhập (xem SKILL.md mục 6)." % nen)
                kq["chua-dang-nhap"] += 1
            else:
                ly = "quá %d giây, đã dừng" % int(a.han_moi_bai) if ma == 124 else ("mã thoát 0 nhưng không thấy dòng XONG" if ma == 0 else "mã thoát %s" % ma)
                L.dat_trang_thai(ld, d["_ma"], "loi-can-kiem", ly + ": " + tom, luc=now)
                L.ghi_nhat_ky(ld / "nhat-ky.csv", tieu, ghi + ["loi-can-kiem", ma, giay, ly + ": " + tom])
                print("    LỖI (%s). Bài CÓ THỂ đã lên một phần: kiểm tay trên nền tảng trước khi làm gì tiếp, KHÔNG tự chạy lại. Kiểm xong, nếu chưa lên: %s ; nếu đã lên: %s" % (ly, lenh_buoc_tiep("danh-dau", a.bang, d["_ma"], "chua-dang"), lenh_buoc_tiep("danh-dau", a.bang, d["_ma"], "da-dang")))
                kq["loi"] += 1
        if kho:
            for d in chua_den:
                if d["_gio"] is None:
                    continue
                cmd = lenh_dang(d, goc)
                print("  [%s] %s %s: CHƯA ĐẾN GIỜ, máy sẽ chạy lúc %s (chạy thử nên không chạy): %s" % (
                    d["_ma"], L.NEN_TEN[d["_nen"]], Path(d["video"]).name, d["_gio"].strftime("%d/%m %H:%M"), py_lenh(*cmd[:4], "...")))
                L.ghi_nhat_ky(ld / "nhat-ky-kho.csv", TIEU_KHO, [now.isoformat(timespec="seconds"), d["_ma"], d["_nen"], d["_gio"].strftime("%Y-%m-%d %H:%M"),
                                                                  Path(d["video"]).name, py_lenh(*cmd[:4], "..."), "chua-den-gio" + ("; " + ghi_duyet if ghi_duyet else "")])
                kq["chua-den"] += 1
        if kho:
            L.ghi_nhat_ky(ld / "nhat-ky-kho.csv", TIEU_KHO,
                          [now.isoformat(timespec="seconds"), "-", "-", "-", "-", "CHAY KHO: %d bai den gio, %d bai chua den gio, khong dang" % (len(den), len(chua_den)),
                           ghi_duyet or "bang da duyet"])
    finally:
        khoa.tra()
    if kho:
        print("Nhật ký chạy thử: %s (CHỈ kết luận điều ghi trong nhật ký này; nhật ký trống nghĩa là chưa chứng minh được gì)." % (ld / "nhat-ky-kho.csv"))
    print("Xem trạng thái từng bài: " + lenh_buoc_tiep("bao-cao", a.bang))
    print("TOM TAT: đã đăng %d, chưa đăng nhập %d, lỗi %d, trễ quá hạn %d, chờ đăng tay %d, tệp đổi %d, không qua kiểm %d%s." % (
        kq["da-dang"], kq["chua-dang-nhap"], kq["loi"], kq["tre"], kq["tay"], kq["doi-tep"], kq["khong-qua-kiem"],
        (", chạy thử ghi nhận %d bài đến giờ và %d bài chưa đến giờ (đọc nhat-ky-kho.csv)" % (kq["kho"], kq["chua-den"])) if kho else ""))
    sys.exit(1 if (kq["loi"] or kq["chua-dang-nhap"] or kq["doi-tep"] or kq["khong-qua-kiem"]) else 0)


# ------------------------------------------------------------------ báo cáo, đánh dấu
def cmd_bao_cao(a):
    rows, goc, gh = nap_bang(a)
    ld = L.thu_muc_lich(a.bang)
    tt = L.doc_trang_thai(ld)
    dem = {}
    print("BÁO CÁO LỊCH %s" % Path(a.bang).name)
    for d in sorted(rows, key=lambda x: x["_gio"] or datetime.datetime.max):
        st = tt.get(d["_ma"], {})
        ts = st.get("trang_thai") or "chờ"
        dem[ts] = dem.get(ts, 0) + 1
        print("  [%s] %s %s %s: %s%s" % (d["_ma"], gio_ngan(d), L.NEN_TEN.get(d["_nen"], "?"), Path(d["video"]).name, ts, (" (" + st["ghi_chu"][:80] + ")") if st.get("ghi_chu") else ""))
    print("TỔNG: " + ", ".join("%s %d" % (k, v) for k, v in sorted(dem.items())))
    tay = [d for d in rows if tt.get(d["_ma"], {}).get("trang_thai") in ("loi-can-kiem", "cho-tay", "tre-qua-han", "khong-qua-kiem")]
    if tay:
        print("CẦN NGƯỜI XỬ LÝ: " + ", ".join("%s (%s)" % (d["_ma"], tt[d["_ma"]]["trang_thai"]) for d in tay))
    if all(tt.get(d["_ma"], {}).get("trang_thai") in L.TRANG_THAI_XONG for d in rows):
        print("Lịch đã hết việc. Xem các lịch của hệ điều hành: " + py_lenh(sys.executable, SCRIPT, "ds-lich") + " ; gỡ lịch: " + py_lenh(sys.executable, SCRIPT, "go-lich", "--ten", "<tên lịch>", "--xac-nhan"))


def cmd_danh_dau(a):
    rows, goc, gh = nap_bang(a)
    ld = L.thu_muc_lich(a.bang)
    khop = [d for d in rows if d["_ma"] == a.ma]
    if not khop:
        loi("Không có dòng nào mã %s trong bảng." % a.ma)
    d = khop[0]
    if a.trang_thai == "chua-dang":
        tt = L.doc_trang_thai(ld)
        tt.pop(a.ma, None)
        L.ghi_json(ld / "trang-thai.json", tt)
        print("Đã xoá trạng thái dòng %s: máy sẽ coi như chưa đăng và đăng lại ở lần chạy tới nếu còn trong hạn trễ." % a.ma)
        return
    L.dat_trang_thai(ld, a.ma, a.trang_thai, "người dùng đánh dấu", sha256=d.get("_sha") or "", nen=d["_nen"])
    if a.trang_thai == "da-dang" and d.get("_sha"):
        L.ghi_lich_su(d["_nen"], d["_sha"], Path(d["video"]).name, a.ma, a.bang)
    print("Đã đánh dấu dòng %s là %s." % (a.ma, a.trang_thai))


# ------------------------------------------------------------------ lịch hệ điều hành
def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", L.chuan_ten(s).replace("_", "-")).strip("-") or "lich"


def duong_la_mac():
    return Path.home() / "Library" / "LaunchAgents"


def mac_launchctl(*args):
    p = subprocess.run(["launchctl", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def win_schtasks(*args):
    p = subprocess.run(["schtasks", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def thu_muc_tam():
    ds = ["/tmp", "/private/tmp", "/var/folders", "/private/var/folders", tempfile.gettempdir()]
    ds += [os.environ[k] for k in ("TMPDIR", "TMP", "TEMP") if os.environ.get(k)]
    ket = []
    for d in ds:
        try:
            r = str(Path(d).resolve())
        except OSError:
            continue
        if r not in ket:
            ket.append(r)
    return ket


def trong_tam(p):
    rp = str(Path(p).resolve())
    return any(rp == t or rp.startswith(t.rstrip(os.sep) + os.sep) for t in thu_muc_tam())


def moi_truong_lich():
    e = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    if os.environ.get("DUNG_DANG_VIDEO_HOME"):
        e["DUNG_DANG_VIDEO_HOME"] = os.environ["DUNG_DANG_VIDEO_HOME"]
    if os.environ.get("FFPROBE"):
        e["FFPROBE"] = os.environ["FFPROBE"]
    return e


def cmd_dat_lich(a):
    rows, goc, gh = nap_bang(a)
    bang = Path(a.bang).resolve()
    ld = L.thu_muc_lich(a.bang)
    ten = slug(a.ten or bang.stem)
    kho = a.chay_kho
    moi = int(a.moi_phut)
    if not (1 <= moi <= 1439):
        loi("--moi-phut phải từ 1 đến 1439.")
    duyet = L.doc_json(ld / "duyet.json", None)
    da_duyet = bool(duyet) and duyet.get("ma_bang") == L.ma_bang(rows)
    hanh = [str(SCRIPT), "chay-toi-han", str(bang)] + (["--chay-kho"] if kho else [])
    if sys.platform == "darwin":
        label = TIEN_TO_MAC + ten
        plist_path = duong_la_mac() / (label + ".plist")
        env = dict(moi_truong_lich())
        env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
        pl = {"Label": label, "ProgramArguments": [sys.executable] + hanh, "StartInterval": moi * 60, "WorkingDirectory": str(bang.parent),
              "StandardOutPath": str(ld / "chay-he-thong.log"), "StandardErrorPath": str(ld / "chay-he-thong.log"), "EnvironmentVariables": env, "RunAtLoad": False}
        print("Việc sẽ làm trên Mac (launchd): cứ %d phút chạy một lần lệnh chay-toi-han cho bảng %s.%s" % (moi, bang.name, ("  Chế độ: " + CHU_KHO + ".") if kho else ""))
        print("  Nhãn lịch: %s" % label)
        print("  Tệp lịch sẽ ghi: %s" % plist_path)
        print("  Nhật ký chạy: %s" % pl["StandardOutPath"])
    elif os.name == "nt":
        tn = TIEN_TO_WIN + ten
        cmd_file = ld / ("chay-%s.cmd" % ten)
        log = ld / "chay-he-thong.log"
        dong = ["@echo off", "chcp 65001 >nul"] + ["set \"%s=%s\"" % (k, v) for k, v in moi_truong_lich().items()]
        dong.append('"%s" "%s" chay-toi-han "%s"%s >> "%s" 2>&1' % (sys.executable, SCRIPT, bang, " --chay-kho" if kho else "", log))
        noi_dung = "\r\n".join(dong) + "\r\n"
        tr = '"%s"' % cmd_file
        if len(tr) > 250:
            loi("Đường dẫn tệp chạy dài %d ký tự, schtasks chỉ nhận tối đa 261. Chép thư mục bảng lịch về chỗ ngắn hơn (ví dụ C:\\lich)." % len(tr))
        cmd = ["schtasks", "/Create", "/TN", tn, "/TR", tr, "/SC", "MINUTE", "/MO", str(moi)]
        print("Việc sẽ làm trên Windows (Task Scheduler): cứ %d phút chạy một lần lệnh chay-toi-han cho bảng %s.%s" % (moi, bang.name, ("  Chế độ: " + CHU_KHO + ".") if kho else ""))
        print("  Tên tác vụ: %s" % tn)
        print("  Tệp lệnh sẽ ghi: %s" % cmd_file)
    else:
        loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")
    print("  Trình Python lịch sẽ dùng: %s" % sys.executable)
    if da_duyet:
        print("  Bảng lịch: ĐÃ DUYỆT (khớp nội dung lúc duyệt).")
    elif kho:
        print("  Bảng lịch: chưa duyệt (hoặc đã đổi sau khi duyệt). Không sao với lịch chạy thử này vì nó không đăng gì; lịch ĐĂNG THẬT chỉ tạo được sau khi duyệt.")
    else:
        print("  Bảng lịch: CHƯA DUYỆT (hoặc đã đổi sau khi duyệt). Lịch ĐĂNG THẬT chưa tạo được cho tới khi người dùng xem và nói \"duyệt lịch\".")
    tam = [str(x) for x in (bang, ld) if trong_tam(x)]
    if tam:
        print("  CẢNH BÁO: %s nằm trong thư mục tạm của hệ điều hành. Lịch có thể không chạy (Mac: launchd không tin thư mục tạm; thư mục tạm còn bị tự dọn). "
              "Chuyển sang thư mục thường (ví dụ Documents) rồi đặt lại." % "; ".join(tam))
    if not kho:
        print("  LƯU Ý: đây là lịch ĐĂNG THẬT. Đến giờ máy sẽ mở trình duyệt CÓ CỬA SỔ và đăng bằng hồ sơ đăng nhập đã lưu. Máy phải bật và đã đăng nhập vào giờ đó.")
        print("  Bài lỗi hoặc đăng dở KHÔNG tự chạy lại (để khỏi đăng trùng); đọc bao-cao rồi xử lý tay.")
    else:
        print("  Lịch chạy thử này chỉ ghi nhật ký %s (cả bài đến giờ lẫn bài chưa đến giờ), không đăng, không mở trình duyệt." % (ld / "nhat-ky-kho.csv"))
    if not a.xac_nhan:
        print("CHƯA TẠO GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để tạo lịch.")
        return
    if not kho and not da_duyet:
        print("KHÔNG TẠO LỊCH THẬT (lịch đăng): bảng chưa được duyệt (hoặc đã đổi sau khi duyệt). Duyệt trước: " + lenh_buoc_tiep("duyet", bang, "--xac-nhan"))
        sys.exit(3)
    (ld).mkdir(parents=True, exist_ok=True)
    if sys.platform == "darwin":
        if plist_path.exists():
            loi("Lịch '%s' đã có (%s). Gỡ trước bằng: %s" % (ten, plist_path, py_lenh(sys.executable, SCRIPT, "go-lich", "--ten", ten, "--xac-nhan")))
        plist_path.parent.mkdir(parents=True, exist_ok=True)
        with open(plist_path, "wb") as f:
            plistlib.dump(pl, f)
        ma, out = mac_launchctl("bootstrap", "gui/%d" % os.getuid(), str(plist_path))
        if ma != 0:
            plist_path.unlink(missing_ok=True)
            loi("launchctl không nạp được lịch: %s" % out.strip(), 1)
        ma, _ = mac_launchctl("print", "gui/%d/%s" % (os.getuid(), label))
        print("ĐÃ TẠO lịch %s (cứ %d phút); launchd báo %s." % (label, moi, "đã nạp" if ma == 0 else "CHƯA thấy nạp"))
    else:
        ma, _ = win_schtasks("/Query", "/TN", tn)
        if ma == 0:
            loi("Tác vụ '%s' đã có. Gỡ trước bằng: %s" % (tn, py_lenh(sys.executable, SCRIPT, "go-lich", "--ten", ten, "--xac-nhan")))
        with open(cmd_file, "w", encoding="utf-8", newline="") as f:
            f.write(noi_dung)
        ma, out = win_schtasks(*cmd[1:])
        if ma != 0:
            cmd_file.unlink(missing_ok=True)
            loi("schtasks không tạo được tác vụ: %s" % out.strip(), 1)
        print("ĐÃ TẠO tác vụ %s (cứ %d phút). %s" % (tn, moi, out.strip()))
    print("Xem lịch: " + py_lenh(sys.executable, SCRIPT, "ds-lich"))
    print("Theo dõi: " + lenh_buoc_tiep("bao-cao", bang))
    print("Gỡ khi hết việc: " + py_lenh(sys.executable, SCRIPT, "go-lich", "--ten", ten, "--xac-nhan"))


def cmd_ds_lich(a):
    dem = 0
    if sys.platform == "darwin":
        for p in sorted(duong_la_mac().glob(TIEN_TO_MAC + "*.plist")):
            try:
                with open(p, "rb") as f:
                    pl = plistlib.load(f)
            except Exception:  # noqa: BLE001
                pl = {}
            label = pl.get("Label") or p.stem
            nap = mac_launchctl("print", "gui/%d/%s" % (os.getuid(), label))[0] == 0
            pa = pl.get("ProgramArguments") or []
            print("LICH: %s | nạp: %s | cứ %s giây | bảng: %s | %s" % (label[len(TIEN_TO_MAC):], "có" if nap else "không", pl.get("StartInterval"),
                                                                       pa[3] if len(pa) > 3 else "?", CHU_KHO if "--chay-kho" in pa else "ĐĂNG THẬT"))
            dem += 1
    elif os.name == "nt":
        ma, out = win_schtasks("/Query", "/FO", "CSV", "/NH")
        for row in csv.reader(out.splitlines()):
            if row and row[0].lstrip("\\").lower().startswith(TIEN_TO_WIN):
                print("LICH: %s | lần chạy tới: %s | trạng thái: %s" % (row[0].lstrip("\\")[len(TIEN_TO_WIN):], row[1] if len(row) > 1 else "?", row[2] if len(row) > 2 else "?"))
                dem += 1
    else:
        loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")
    if dem == 0:
        print("Không có lịch video-edit-and-post nào.")


def tep_lenh_cua_tac_vu(tn):
    """Đường dẫn tệp .cmd mà tác vụ Windows gọi (đọc từ XML của tác vụ, không phụ thuộc ngôn ngữ máy). Trả Path hoặc None."""
    ma, out = win_schtasks("/Query", "/TN", tn, "/XML")
    if ma != 0:
        return None
    m = re.search(r"<Command>(.*?)</Command>", out, re.S)
    if not m:
        return None
    p = Path(m.group(1).strip().strip('"'))
    return p if p.name.lower().startswith("chay-") and p.suffix.lower() == ".cmd" else None


def cmd_go_lich(a):
    ten = slug(a.ten)
    if sys.platform == "darwin":
        label = TIEN_TO_MAC + ten
        plist_path = duong_la_mac() / (label + ".plist")
        da_nap = mac_launchctl("print", "gui/%d/%s" % (os.getuid(), label))[0] == 0
        print("Việc sẽ làm trên Mac: gỡ lịch %s (đang nạp: %s; tệp lịch: %s)." % (label, "có" if da_nap else "không", "có" if plist_path.exists() else "không có"))
        if not da_nap and not plist_path.exists():
            print("Không có lịch nào tên này, không cần gỡ.")
            return
        if not a.xac_nhan:
            print("CHƯA GỠ GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để gỡ thật.")
            return
        da_xoa = []
        if da_nap:
            mac_launchctl("bootout", "gui/%d/%s" % (os.getuid(), label))
            da_xoa.append("đã dừng và bỏ nạp %s khỏi launchd" % label)
        if plist_path.exists():
            plist_path.unlink()
            da_xoa.append("đã xoá tệp lịch %s" % plist_path)
        con = mac_launchctl("print", "gui/%d/%s" % (os.getuid(), label))[0] == 0
        if con or plist_path.exists():
            loi("Chưa gỡ sạch lịch %s (còn nạp: %s, còn tệp: %s)." % (label, con, plist_path.exists()), 1)
        print("ĐÃ GỠ lịch %s: %s. Không còn nạp, không còn tệp lịch. (Giữ lại nhật ký trong thư mục .lich của bảng.)" % (label, "; ".join(da_xoa)))
        return
    if os.name == "nt":
        tn = TIEN_TO_WIN + ten
        co = win_schtasks("/Query", "/TN", tn)[0] == 0
        cmd_file = tep_lenh_cua_tac_vu(tn) if co else None
        print("Việc sẽ làm trên Windows: xoá tác vụ %s (đang có: %s)%s." % (tn, "có" if co else "không", ("; xoá luôn tệp lệnh %s" % cmd_file) if cmd_file else ""))
        if not co:
            print("Không có lịch nào tên này (không có tác vụ trong Task Scheduler), không cần gỡ.")
            return
        if not a.xac_nhan:
            print("CHƯA GỠ GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để gỡ thật.")
            return
        ma, out = win_schtasks("/Delete", "/TN", tn, "/F")
        con = win_schtasks("/Query", "/TN", tn)[0] == 0
        if ma != 0 or con:
            loi("Chưa gỡ sạch tác vụ %s: %s" % (tn, out.strip()), 1)
        da_xoa = ["đã xoá tác vụ %s khỏi Task Scheduler" % tn]
        if cmd_file is not None:
            if cmd_file.exists():
                cmd_file.unlink()
            if cmd_file.exists():
                loi("Đã xoá tác vụ nhưng chưa xoá được tệp lệnh %s." % cmd_file, 1)
            da_xoa.append("đã xoá tệp lệnh %s" % cmd_file)
        else:
            da_xoa.append("không xác định được tệp lệnh .cmd của tác vụ để xoá (kiểm thư mục .lich cạnh bảng)")
        print("ĐÃ GỠ tác vụ %s: %s. Không còn trong Task Scheduler. (Giữ lại nhật ký trong thư mục .lich của bảng.)" % (tn, "; ".join(da_xoa)))
        return
    loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lịch đăng video 7 ngày")
    sp = ap.add_subparsers(dest="lenh", required=True)

    def them_co_ban(p):
        p.add_argument("bang", help="bảng lịch .csv")
        p.add_argument("--cot", action="append", help="ánh xạ cột lạ: \"Tên cột của bạn=tên_cột_skill\"")
        p.add_argument("--bo-qua-cot", action="append", help="cột cố ý không dùng")

    def them_bang(p, gio=True):
        p.add_argument("bang", help="bảng lịch .csv")
        p.add_argument("--cot", action="append", help="ánh xạ cột lạ: \"Tên cột của bạn=tên_cột_skill\"")
        p.add_argument("--bo-qua-cot", action="append", help="cột cố ý không dùng")
        p.add_argument("--gioi-han", help="tệp JSON ghi đè mức giới hạn từng nền tảng")
        p.add_argument("--so-ngay", type=int, help="số ngày tối đa của lịch (mặc định 7)")
        p.add_argument("--khoang-cach", type=int, help="phút tối thiểu giữa hai bài (mặc định 15)")
        p.add_argument("--toi-da-moi-ngay", type=int, help="số bài tối đa mỗi ngày mỗi nền tảng (mặc định 3)")
        p.add_argument("--bay-gio", help="giả định giờ hiện tại, dạng 2026-11-17 08:00 (để thử)")

    p = sp.add_parser("tao-bang", help="lập bảng lịch nhiều ngày từ một thư mục video")
    p.add_argument("--video-thu-muc")
    p.add_argument("--video", action="append")
    p.add_argument("--nen-tang", required=True, help="youtube,facebook,zalo (cách nhau dấu phẩy)")
    p.add_argument("--bat-dau", default="ngay-mai", help="ngay-mai (mặc định), hom-nay hoặc 2026-11-17")
    p.add_argument("--so-ngay", type=int, default=7)
    p.add_argument("--moi-ngay", type=int, default=1, help="số bài tối đa mỗi ngày mỗi nền tảng")
    p.add_argument("--khung-gio", default="08:00,12:30,19:30")
    p.add_argument("--xep", choices=["rai-deu", "lien-ngay"], default="rai-deu",
                   help="rai-deu (mặc định): rải đều ra cả khoảng ngày, có thể có ngày trống; lien-ngay: mỗi ngày một video, liền từ ngày bắt đầu")
    p.add_argument("--bo", action="append", help="tên video không đưa vào lịch (dùng được nhiều lần)")
    p.add_argument("--cot", action="append", help="ánh xạ cột lạ của tệp --thong-tin: \"Tên cột của bạn=tên_cột_skill\"")
    p.add_argument("--bo-qua-cot", action="append", help="cột của tệp --thong-tin cố ý không dùng")
    p.add_argument("--thong-tin", help="CSV có cột video, tieu_de, mo_ta, ten_nhac, nguon_nhac, nhan_ai (tên cột khác thì dùng --cot; tệp gốc không bị sửa)")
    p.add_argument("--trang", default="", help="tên Trang/nick Facebook")
    p.add_argument("--nhom", default="", help="tên nhóm/người nhận Zalo")
    p.add_argument("--gioi-han")
    p.add_argument("--ra", default="lich-dang.csv")
    p.add_argument("--ghi-de", action="store_true")
    p.set_defaults(ham=cmd_tao_bang)

    p = sp.add_parser("kiem", help="kiểm bảng trước khi hẹn")
    them_bang(p)
    p.set_defaults(ham=cmd_kiem)

    p = sp.add_parser("xem", help="in lịch theo ngày")
    them_bang(p)
    p.set_defaults(ham=cmd_xem)

    p = sp.add_parser("duyet", help="ghi dấu người dùng đã duyệt bảng")
    them_bang(p)
    p.add_argument("--xac-nhan", action="store_true")
    p.set_defaults(ham=cmd_duyet)

    p = sp.add_parser("chay-toi-han", help="đăng các bài đến giờ (lịch của hệ điều hành gọi lệnh này)")
    them_bang(p)
    p.add_argument("--chay-kho", action="store_true", help="chạy thử: KHÔNG đăng, KHÔNG mở trình duyệt, chỉ ghi nhật ký lệnh sẽ chạy (chạy được cả khi bảng chưa duyệt)")
    p.add_argument("--gia-dinh-luc", help="chỉ dùng cùng --chay-kho: giả định giờ hiện tại, ví dụ \"18/11/2026 19:35\", để xem máy sẽ gọi lệnh gì")
    p.add_argument("--tre-toi-da", type=int, help="trễ tối đa (phút) so với giờ hẹn; quá thì không đăng (mặc định 180)")
    p.add_argument("--han-moi-bai", type=int, default=3600, help="giây tối đa cho mỗi bài (mặc định 3600)")
    p.set_defaults(ham=cmd_chay)

    p = sp.add_parser("bao-cao", help="trạng thái từng bài")
    them_bang(p)
    p.set_defaults(ham=cmd_bao_cao)

    p = sp.add_parser("danh-dau", help="người dùng đánh dấu kết quả sau khi kiểm tay")
    them_bang(p)
    p.add_argument("ma")
    p.add_argument("trang_thai", choices=["da-dang", "chua-dang", "bo-qua"])
    p.set_defaults(ham=cmd_danh_dau)

    p = sp.add_parser("bo-video", help="bỏ một video khỏi bảng (mặc định chỉ in)")
    them_co_ban(p)
    p.add_argument("video", help="tên tệp video (hoặc mã dòng)")
    p.add_argument("--xep-lai", action="store_true", help="xếp lại các video còn lại theo cách xếp đã lưu để lịch không hở")
    p.add_argument("--bat-dau"); p.add_argument("--khung-gio"); p.add_argument("--so-ngay", dest="so_ngay_xep", type=int); p.add_argument("--moi-ngay", type=int)
    p.add_argument("--xep", choices=["rai-deu", "lien-ngay"])
    p.add_argument("--xac-nhan", action="store_true")
    p.set_defaults(ham=cmd_bo_video)

    p = sp.add_parser("xep-lai", help="xếp lại giờ mọi dòng theo cách xếp đã lưu (mặc định chỉ in)")
    them_co_ban(p)
    p.add_argument("--bat-dau"); p.add_argument("--khung-gio"); p.add_argument("--so-ngay", dest="so_ngay_xep", type=int); p.add_argument("--moi-ngay", type=int)
    p.add_argument("--xep", choices=["rai-deu", "lien-ngay"])
    p.add_argument("--xac-nhan", action="store_true")
    p.set_defaults(ham=cmd_xep_lai)

    p = sp.add_parser("sua", help="sửa tiêu đề, mô tả, nhạc, nhãn AI của một video (mọi nền tảng của video đó)")
    them_co_ban(p)
    p.add_argument("video", help="tên tệp video (hoặc mã dòng)")
    p.add_argument("--tieu-de"); p.add_argument("--mo-ta"); p.add_argument("--ten-nhac"); p.add_argument("--nguon-nhac"); p.add_argument("--nhan-ai")
    p.add_argument("--xac-nhan", action="store_true")
    p.set_defaults(ham=cmd_sua)

    p = sp.add_parser("dat-lich-he-thong", help="đặt lịch của hệ điều hành gọi chay-toi-han (mặc định chỉ in)")
    them_bang(p)
    p.add_argument("--ten")
    p.add_argument("--moi-phut", type=int, default=10, help="cứ bao nhiêu phút kiểm một lần (mặc định 10)")
    p.add_argument("--chay-kho", action="store_true", help="lịch chỉ gọi chế độ chạy khô, không đăng gì")
    p.add_argument("--xac-nhan", action="store_true")
    p.set_defaults(ham=cmd_dat_lich)

    p = sp.add_parser("ds-lich", help="liệt kê lịch video-edit-and-post của hệ điều hành")
    p.set_defaults(ham=cmd_ds_lich)

    p = sp.add_parser("go-lich", help="gỡ lịch (mặc định chỉ in)")
    p.add_argument("--ten", required=True)
    p.add_argument("--xac-nhan", action="store_true")
    p.set_defaults(ham=cmd_go_lich)

    a = ap.parse_args(argv)
    a.ham(a)


if __name__ == "__main__":
    main()
