# -*- coding: utf-8 -*-
"""P2: báo cáo lặp, một lệnh. Lưu cấu hình vào tệp JSON, chạy lại bằng một lệnh, đặt lịch chạy định kỳ.

  python scripts/bao_cao_lap.py luu cau-hinh.json --kieu mau --mau doanh-so --thu-muc du-lieu --ten doanh-so-tuan
  python scripts/bao_cao_lap.py chay cau-hinh.json
  python scripts/bao_cao_lap.py dat-lich cau-hinh.json --tan-suat hang-tuan --thu t2 --gio 08:00            (chỉ IN việc sẽ làm)
  python scripts/bao_cao_lap.py dat-lich cau-hinh.json --tan-suat hang-tuan --thu t2 --gio 08:00 --xac-nhan  (tạo lịch thật)
  python scripts/bao_cao_lap.py ds-lich
  python scripts/bao_cao_lap.py go-lich --ten doanh-so-tuan --xac-nhan

Đường dẫn tương đối trong tệp cấu hình tính từ thư mục chứa tệp cấu hình, nên chạy từ đâu cũng ra cùng kết quả.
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
import subprocess
import tempfile
import time
import unicodedata
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
KIEU = ("tong-hop", "mau", "so-sanh")
TIEN_TO_MAC = "com.lamexcel."
TIEN_TO_WIN = "lam-excel-"
THU = {"t2": (1, "MON"), "t3": (2, "TUE"), "t4": (3, "WED"), "t5": (4, "THU"), "t6": (5, "FRI"), "t7": (6, "SAT"), "cn": (0, "SUN")}


def loi(msg, ma=2):
    print("LỖI: " + msg)
    sys.exit(ma)


def slug(s):
    s = unicodedata.normalize("NFD", str(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "bao-cao"


def moi_truong():
    e = dict(os.environ)
    e["PYTHONIOENCODING"] = "utf-8"
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def chay_lenh(cmd, han):
    """Chạy lệnh con, trả về (mã thoát, đầu ra gộp). Không treo quá 'han' giây."""
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=han, env=moi_truong())
    except subprocess.TimeoutExpired:
        return 124, f"Lệnh chạy quá {han} giây nên bị dừng."
    out = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
    return p.returncode, out


# ------------------------------------------------------------------ cấu hình
def doc_cau_hinh(path):
    p = Path(path)
    if not p.exists():
        loi(f"Không thấy tệp cấu hình {path}")
    try:
        with open(p, encoding="utf-8-sig") as f:
            cfg = json.load(f)
    except ValueError as e:
        loi(f"Tệp cấu hình {path} không phải JSON đúng: {e}")
    if cfg.get("kieu") not in KIEU:
        loi(f"Cấu hình cần \"kieu\" là một trong: {', '.join(KIEU)}")
    if not cfg.get("ten"):
        loi("Cấu hình cần \"ten\" (tên báo cáo).")
    if not cfg.get("nguon"):
        loi("Cấu hình cần \"nguon\": đường dẫn một tệp, hoặc {\"thu_muc\": \"...\"} để lấy tệp mới nhất trong thư mục.")
    if cfg["kieu"] == "mau" and not cfg.get("mau"):
        loi("Cấu hình kiểu \"mau\" cần \"mau\" (ví dụ \"doanh-so\").")
    if cfg["kieu"] == "so-sanh" and not cfg.get("nguon_truoc"):
        loi("Cấu hình kiểu \"so-sanh\" cần \"nguon_truoc\": đường dẫn kỳ trước, hoặc \"ke-truoc\" (tệp mới thứ hai trong cùng thư mục).")
    return cfg, p.resolve().parent


def duong_dan(base, s):
    p = Path(s)
    return p if p.is_absolute() else (base / p)


def khoa_tu_nhien(ten):
    """Khoá sắp tên tệp 'tự nhiên': số trong tên so như số, nên thang-9 đứng trước thang-10."""
    return [(0, int(x), "") if x.isdigit() else (1, 0, x.lower()) for x in re.findall(r"\d+|\D+", ten)]


def giay_sua(f):
    return int(f.stat().st_mtime)


def sap_tep(tep):
    """Mới nhất trước. 'Mới nhất' = giờ sửa tệp lớn nhất (tính đến giây). Bằng giờ sửa (cùng giây) thì tên tự nhiên lớn hơn đứng trước."""
    ds = sorted(tep, key=lambda f: khoa_tu_nhien(f.name), reverse=True)
    return sorted(ds, key=giay_sua, reverse=True)


def liet_ke_tep(base, spec):
    thu_muc = duong_dan(base, spec["thu_muc"])
    if not thu_muc.is_dir():
        loi(f"Không thấy thư mục nguồn {thu_muc}")
    mau = spec.get("mau_tep") or ["*.csv", "*.xlsx"]
    if isinstance(mau, str):
        mau = [mau]
    tep = set()
    for m in mau:
        for f in thu_muc.glob(m):
            if f.is_file() and not f.name.startswith(("~$", ".")):
                tep.add(f)
    ds = sap_tep(list(tep))
    if not ds:
        loi(f"Thư mục {thu_muc} chưa có tệp nào khớp {', '.join(mau)}")
    return ds, mau


def chon_nguon(base, spec, vi_tri=0):
    """Trả về (đường dẫn, lý do chọn)."""
    if isinstance(spec, str):
        p = duong_dan(base, spec)
        if not p.exists():
            loi(f"Không thấy tệp nguồn {p}")
        return p, "tệp cố định ghi trong cấu hình"
    if isinstance(spec, dict) and spec.get("thu_muc"):
        ds, mau = liet_ke_tep(base, spec)
        if vi_tri >= len(ds):
            loi(f"Thư mục {duong_dan(base, spec['thu_muc'])} chỉ có {len(ds)} tệp khớp {', '.join(mau)}, cần ít nhất {vi_tri + 1}.")
        f = ds[vi_tri]
        gio = datetime.datetime.fromtimestamp(f.stat().st_mtime).strftime("%d/%m/%Y %H:%M:%S")
        cung = [x for x in ds if giay_sua(x) == giay_sua(f)]
        ten_vt = "mới nhất" if vi_tri == 0 else f"mới thứ {vi_tri + 1}"
        ly = f"{ten_vt} theo giờ sửa ({gio}) trong {len(ds)} tệp khớp {', '.join(mau)}"
        if len(cung) > 1:
            ly += f"; {len(cung)} tệp cùng giờ sửa ({', '.join(x.name for x in cung[:5])}), xếp theo tên tự nhiên nên lấy {f.name}"
        if len(set(x.suffix.lower() for x in ds)) > 1 or len(ds) > 12:
            ly += ". CHÚ Ý: thư mục có nhiều loại tệp, nên đặt mau_tep hẹp hơn"
        return f, ly
    loi("\"nguon\" phải là đường dẫn tệp hoặc {\"thu_muc\": \"...\", \"mau_tep\": \"*.csv\"}")


def ten_ra(cfg, base):
    ra = cfg.get("ra") or {}
    thu_muc = duong_dan(base, ra.get("thu_muc") or "ket-qua")
    ten = re.sub(r'[\\/:*?"<>|]', "-", ra.get("ten_tep") or cfg["ten"]).strip() or "bao-cao"
    return thu_muc / f"{ten}-{datetime.date.today().isoformat()}.xlsx"


def them_tuy_chon(cmd, cfg, base):
    return cmd


def dung_lenh(cfg, base):
    """Dựng lệnh tạo báo cáo và lệnh kiểm. Trả về (lệnh tạo, hàm dựng lệnh kiểm theo tệp ra, danh sách nguồn, lý do chọn từng nguồn)."""
    py = sys.executable
    kieu = cfg["kieu"]
    out = ten_ra(cfg, base)
    out.parent.mkdir(parents=True, exist_ok=True)
    if kieu == "tong-hop":
        src, ly = chon_nguon(base, cfg["nguon"])
        sh = cfg.get("sheet")
        cmd = [py, str(SCRIPT_DIR / "tao_bang.py"), "--nguon", str(src), "--ra", str(out)]
        if sh:
            cmd += ["--sheet", sh]
        for t in cfg.get("tinh", []):
            cmd += ["--tinh", t]
        if cfg.get("nhom"):
            cmd += ["--nhom", cfg["nhom"] if isinstance(cfg["nhom"], str) else cfg["nhom"][0]]
        if cfg.get("gia_tri"):
            cmd += ["--gia-tri", cfg["gia_tri"] if isinstance(cfg["gia_tri"], str) else ",".join(cfg["gia_tri"])]
        cmd += ["--bieu-do", cfg.get("bieu_do", "cot")]
        if cfg.get("cot_tien"):
            cmd += ["--cot-tien", cfg["cot_tien"] if isinstance(cfg["cot_tien"], str) else ",".join(cfg["cot_tien"])]
        for ten, f in (cfg.get("bang_tra_cuu") or {}).items():
            cmd += ["--bang-tra-cuu", f"{ten}={duong_dan(base, f)}"]
        if cfg.get("tieu_de"):
            cmd += ["--tieu-de", cfg["tieu_de"]]

        def kiem(o):
            k = [py, str(SCRIPT_DIR / "kiem_tra.py"), o, "--nguon", str(src)]
            if cfg.get("bieu_do") == "khong":
                k.append("--khong-bieu-do")
            return k
        return cmd, kiem, [src], [f"{src.name}: {ly}"]
    if kieu == "mau":
        src, ly = chon_nguon(base, cfg["nguon"])
        phu_kq = [chon_nguon(base, f) for f in cfg.get("bang_phu", [])]
        phu = [x[0] for x in phu_kq]
        cmd = [py, str(SCRIPT_DIR / "tao_mau.py"), "--mau", cfg["mau"], "--nguon", str(src), "--ra", str(out)]
        if cfg.get("sheet"):
            cmd += ["--sheet", cfg["sheet"]]
        for k, v in (cfg.get("cot") or {}).items():
            cmd += ["--cot", f"{k}={v}"]
        for f in phu:
            cmd += ["--bang-phu", str(f)]
        for k, v in (cfg.get("cot_phu") or {}).items():
            cmd += ["--cot-phu", f"{k}={v}"]
        if cfg.get("ngay_chot"):
            cmd += ["--ngay-chot", cfg["ngay_chot"]]
        if cfg.get("tieu_de"):
            cmd += ["--tieu-de", cfg["tieu_de"]]

        def kiem(o):
            k = [py, str(SCRIPT_DIR / "kiem_bao_cao.py"), o, "--nguon", str(src)]
            for f in phu:
                k += ["--nguon", str(f)]
            return k
        return cmd, kiem, [src] + phu, [f"{src.name}: {ly}"] + [f"{x[0].name}: {x[1]}" for x in phu_kq]
    # so-sanh
    nay, ly_nay = chon_nguon(base, cfg["nguon"])
    truoc_spec = cfg["nguon_truoc"]
    if truoc_spec == "ke-truoc":
        if not (isinstance(cfg["nguon"], dict) and cfg["nguon"].get("thu_muc")):
            loi("\"nguon_truoc\": \"ke-truoc\" chỉ dùng khi \"nguon\" là một thư mục.")
        truoc, ly_truoc = chon_nguon(base, cfg["nguon"], 1)
    else:
        truoc, ly_truoc = chon_nguon(base, truoc_spec)
    nhan_t = cfg.get("nhan_truoc") or truoc.stem[:25]
    nhan_n = cfg.get("nhan_nay") or nay.stem[:25]
    if nhan_t.lower() == nhan_n.lower():
        nhan_t, nhan_n = "Kỳ trước", "Kỳ này"
    cmd = [py, str(SCRIPT_DIR / "so_hai_ky.py"), "--truoc", str(truoc), "--nay", str(nay), "--ra", str(out),
           "--nhan-truoc", nhan_t, "--nhan-nay", nhan_n]
    for t in cfg.get("tinh", []):
        cmd += ["--tinh", t]
    nhom = cfg.get("nhom") or []
    for g in ([nhom] if isinstance(nhom, str) else nhom):
        cmd += ["--nhom", g]
    if cfg.get("gia_tri"):
        cmd += ["--gia-tri", cfg["gia_tri"]]
    if cfg.get("bieu_do"):
        cmd += ["--bieu-do", cfg["bieu_do"]]
    if cfg.get("tang_la_xau"):
        cmd.append("--tang-la-xau")
    if cfg.get("tieu_de"):
        cmd += ["--tieu-de", cfg["tieu_de"]]
    if cfg.get("sheet"):
        cmd += ["--sheet-nay", cfg["sheet"], "--sheet-truoc", cfg["sheet"]]

    def kiem(o):
        return [py, str(SCRIPT_DIR / "kiem_bao_cao.py"), o, "--nguon", str(truoc), "--nguon", str(nay)]
    return cmd, kiem, [truoc, nay], [f"kỳ trước {truoc.name}: {ly_truoc}", f"kỳ này {nay.name}: {ly_nay}"]


def ghi_nhat_ky(cfg, base, cau_hinh_path, dong):
    duong = duong_dan(base, cfg.get("nhat_ky") or f"nhat-ky/{slug(cfg['ten'])}.csv")
    duong.parent.mkdir(parents=True, exist_ok=True)
    moi = not duong.exists()
    with open(duong, "a", encoding="utf-8-sig" if moi else "utf-8", newline="") as f:
        w = csv.writer(f)
        if moi:
            w.writerow(["thoi_gian", "cau_hinh", "kieu", "nguon", "ra", "ket_qua", "tinh_lai", "giay", "ghi_chu", "chon_nguon"])
        w.writerow(dong)
    return duong


def cmd_chay(a):
    cfg, base = doc_cau_hinh(a.cau_hinh)
    t0 = time.time()
    bat_dau = datetime.datetime.now().isoformat(timespec="seconds")
    nguon_ten, ra_ten, ket, tl, ghi_chu, chon = "", "", "LOI", "", "", ""
    ma_thoat = 2
    try:
        cmd, kiem, nguon, ly_chon = dung_lenh(cfg, base)
        nguon_ten = "; ".join(str(x) for x in nguon)
        chon = " | ".join(ly_chon)
        print(f"Báo cáo: {cfg['ten']} (kiểu {cfg['kieu']})")
        for x, ly in zip(nguon, ly_chon):
            print("Nguồn:", x)
            print("  Vì sao chọn tệp này:", ly.split(": ", 1)[-1])
        ma, out = chay_lenh(cmd, int(cfg.get("han_tao_giay", 300)))
        print(out.rstrip())
        m = re.search(r"^FILE RA:\s*(.+)$", out, re.M)
        if ma != 0 or not m:
            ghi_chu = ([ln for ln in out.splitlines() if ln.startswith("LỖI")] or ["tạo báo cáo thất bại"])[-1][:200]
            print("KET QUA: LOI - " + ghi_chu)
        else:
            ra = Path(m.group(1).strip())
            ra_ten = str(ra)
            print("--- Chạy máy kiểm ---")
            ma2, out2 = chay_lenh(kiem(str(ra)), int(cfg.get("han_kiem_giay", 600)))
            print(out2.rstrip())
            tl = "chua" if re.search(r"TINH LAI: CHUA|Chưa tính lại", out2) else "da"
            if ma2 == 0:
                ket, ma_thoat = "DAT", 0
                ghi_chu = f"tính lại: {'đã tính lại bằng LibreOffice' if tl == 'da' else 'CHƯA tính lại (không có LibreOffice)'}"
                print(f"KET QUA: DAT - {ra_ten}" + ("" if tl == "da" else " (chưa tính lại công thức)"))
            else:
                ket, ma_thoat = "KHONG DAT", 1
                ghi_chu = ([ln for ln in out2.splitlines() if ln.startswith("KET QUA")] or ["máy kiểm báo không đạt"])[-1][:200]
                print(f"KET QUA: KHONG DAT - {ra_ten}")
    except SystemExit as e:
        ghi_chu = "dừng sớm, xem dòng LỖI ở trên"
        ma_thoat = e.code if isinstance(e.code, int) else 2
    giay = round(time.time() - t0, 1)
    try:
        nk = ghi_nhat_ky(cfg, base, a.cau_hinh, [bat_dau, cfg["ten"], cfg["kieu"], nguon_ten, ra_ten, ket, tl, giay, ghi_chu, chon])
        print("Nhật ký:", nk)
    except OSError as e:
        print("CHÚ Ý: không ghi được nhật ký:", e)
    sys.exit(ma_thoat)


# ------------------------------------------------------------------ lưu cấu hình
def cmd_luu(a):
    cfg = {"ten": a.ten or slug(Path(a.cau_hinh).stem), "kieu": a.kieu}
    if a.thu_muc:
        cfg["nguon"] = {"thu_muc": a.thu_muc}
        if a.mau_tep:
            cfg["nguon"]["mau_tep"] = a.mau_tep
    elif a.nguon:
        cfg["nguon"] = a.nguon
    else:
        loi("Cần --nguon <tệp> hoặc --thu-muc <thư mục> (lấy tệp mới nhất).")
    if a.sheet:
        cfg["sheet"] = a.sheet
    if a.kieu == "mau":
        if not a.mau:
            loi("Kiểu mau cần --mau <tên mẫu>.")
        cfg["mau"] = a.mau
        if a.cot:
            cfg["cot"] = dict(x.split("=", 1) for x in a.cot)
        if a.bang_phu:
            cfg["bang_phu"] = a.bang_phu
        if a.cot_phu:
            cfg["cot_phu"] = dict(x.split("=", 1) for x in a.cot_phu)
        if a.ngay_chot:
            cfg["ngay_chot"] = a.ngay_chot
    else:
        if a.tinh:
            cfg["tinh"] = a.tinh
        if a.nhom:
            cfg["nhom"] = a.nhom if a.kieu == "so-sanh" else a.nhom[0]
        if a.gia_tri:
            cfg["gia_tri"] = a.gia_tri
        cfg["bieu_do"] = a.bieu_do
        if a.kieu == "tong-hop" and a.bang_tra_cuu:
            cfg["bang_tra_cuu"] = dict(x.split("=", 1) for x in a.bang_tra_cuu)
        if a.kieu == "so-sanh":
            cfg["nguon_truoc"] = a.nguon_truoc or "ke-truoc"
    if a.tieu_de:
        cfg["tieu_de"] = a.tieu_de
    cfg["ra"] = {"thu_muc": a.ra_thu_muc, "ten_tep": a.ra_ten or cfg["ten"]}
    cfg["nhat_ky"] = f"nhat-ky/{slug(cfg['ten'])}.csv"
    p = Path(a.cau_hinh)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Đã lưu cấu hình:", p.resolve())
    print("Chạy lại bất cứ lúc nào bằng:", f'python bao_cao_lap.py chay "{p}"')


# ------------------------------------------------------------------ đặt lịch
def phan_tich_gio(s):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", s or "")
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        loi("Giờ phải dạng HH:MM, ví dụ 08:00 hoặc 17:30.")
    return int(m.group(1)), int(m.group(2))


def mo_ta_lich(a, h, m):
    if a.tan_suat == "hang-ngay":
        return f"hằng ngày lúc {h:02d}:{m:02d}"
    if a.tan_suat == "hang-tuan":
        return f"hằng tuần vào {a.thu.upper()} lúc {h:02d}:{m:02d}"
    return f"hằng tháng vào ngày {a.ngay} lúc {h:02d}:{m:02d}"


def kiem_lich_args(a):
    if a.tan_suat == "hang-tuan" and a.thu not in THU:
        loi("Hằng tuần cần --thu một trong: " + ", ".join(THU))
    if a.tan_suat == "hang-thang" and not (1 <= a.ngay <= 28):
        loi("Hằng tháng cần --ngay từ 1 đến 28 (tránh tháng ngắn).")


def duong_la_mac():
    return Path.home() / "Library" / "LaunchAgents"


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


def trong_thu_muc_tam(p):
    rp = str(Path(p).resolve())
    return any(rp == t or rp.startswith(t.rstrip(os.sep) + os.sep) for t in thu_muc_tam())


def in_thong_tin_lich(a, cfg, cfg_path, base):
    """Cảnh báo thư mục tạm, trình Python, đường dẫn LibreOffice và điều kiện máy, in ở cả bản xem trước."""
    nho = {"tệp cấu hình": cfg_path, "thư mục nhật ký": base / "nhat-ky", "nơi ra báo cáo": ten_ra(cfg, base).parent}
    tam = [f"{k} ({v})" for k, v in nho.items() if trong_thu_muc_tam(v)]
    if tam:
        print("  CẢNH BÁO: " + "; ".join(tam) + " nằm trong thư mục tạm của hệ điều hành. Lịch có thể không chạy "
              "(Mac: launchd không tin thư mục tạm; thư mục tạm còn bị hệ điều hành tự dọn). Hãy chuyển sang thư mục thường "
              "(ví dụ Documents) rồi đặt lịch lại.")
    print(f"  Trình Python lịch sẽ dùng: {sys.executable}")
    so = duong_soffice(a)
    if so:
        print(f"  LibreOffice: có ghi đường dẫn vào lịch: {so}")
    else:
        import mo_rong_chung
        mac_dinh = mo_rong_chung.tim_soffice()
        if mac_dinh:
            print(f"  LibreOffice: không ghi đường dẫn vào lịch; lần chạy theo lịch sẽ tự tìm ở chỗ mặc định (máy này thấy: {mac_dinh}). "
                  "Cài ở chỗ lạ thì đặt biến SOFFICE hoặc thêm --soffice rồi đặt lại.")
        else:
            print("  LibreOffice: không ghi đường dẫn và máy này không thấy LibreOffice: lần chạy theo lịch sẽ không tính lại công thức "
                  "(báo cáo vẫn ra, máy kiểm ghi \"chưa tính lại\").")
    print("  Nhắc: máy phải bật và đã đăng nhập vào giờ đó thì lịch mới chạy.")


def duong_soffice(a):
    """Đường dẫn soffice cần nhớ cho lần chạy do lịch kích (hệ điều hành không chuyển biến môi trường của phiên gõ lệnh)."""
    p = getattr(a, "soffice", None) or os.environ.get("SOFFICE")
    if p and not os.path.exists(p):
        loi(f"Đường dẫn soffice không có thật: {p}")
    return p


def plist_mac(a, cfg_path, base, slug_ten):
    h, m = phan_tich_gio(a.gio)
    if a.tan_suat == "hang-ngay":
        lich = {"Hour": h, "Minute": m}
    elif a.tan_suat == "hang-tuan":
        lich = {"Weekday": THU[a.thu][0], "Hour": h, "Minute": m}
    else:
        lich = {"Day": a.ngay, "Hour": h, "Minute": m}
    nk = base / "nhat-ky"
    env = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"}
    if duong_soffice(a):
        env["SOFFICE"] = duong_soffice(a)
    return {
        "Label": TIEN_TO_MAC + slug_ten,
        "ProgramArguments": [sys.executable, str(SCRIPT_DIR / "bao_cao_lap.py"), "chay", str(cfg_path)],
        "StartCalendarInterval": lich,
        "WorkingDirectory": str(base),
        "StandardOutPath": str(nk / f"lich-{slug_ten}.log"),
        "StandardErrorPath": str(nk / f"lich-{slug_ten}.log"),
        "EnvironmentVariables": env,
        "RunAtLoad": False,
    }


def lenh_win_tao(a, cfg_path, base, slug_ten):
    h, m = phan_tich_gio(a.gio)
    nk = base / "nhat-ky"
    cmd_file = nk / f"chay-{slug_ten}.cmd"
    so = duong_soffice(a)
    noi_dung = ("@echo off\r\nchcp 65001 >nul\r\nset PYTHONIOENCODING=utf-8\r\nset PYTHONDONTWRITEBYTECODE=1\r\n"
                + (f'set "SOFFICE={so}"\r\n' if so else "")
                + f'"{sys.executable}" "{SCRIPT_DIR / "bao_cao_lap.py"}" chay "{cfg_path}" >> "{nk / ("lich-" + slug_ten + ".log")}" 2>&1\r\n')
    tr = f'"{cmd_file}"'
    if len(tr) > 250:
        loi(f"Đường dẫn tệp chạy dài {len(tr)} ký tự, schtasks chỉ nhận tối đa 261. Chép thư mục cấu hình về chỗ ngắn hơn (ví dụ C:\\bao-cao).")
    tn = TIEN_TO_WIN + slug_ten
    cmd = ["schtasks", "/Create", "/TN", tn, "/TR", tr]
    if a.tan_suat == "hang-ngay":
        cmd += ["/SC", "DAILY"]
    elif a.tan_suat == "hang-tuan":
        cmd += ["/SC", "WEEKLY", "/D", THU[a.thu][1]]
    else:
        cmd += ["/SC", "MONTHLY", "/D", str(a.ngay)]
    cmd += ["/ST", f"{h:02d}:{m:02d}"]
    return tn, cmd, cmd_file, noi_dung


def mac_launchctl(*args):
    p = subprocess.run(["launchctl", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def cmd_dat_lich(a):
    cfg, base = doc_cau_hinh(a.cau_hinh)
    cfg_path = Path(a.cau_hinh).resolve()
    kiem_lich_args(a)
    ten = slug(a.ten or cfg["ten"])
    h, m = phan_tich_gio(a.gio)
    mo_ta = mo_ta_lich(a, h, m)
    if sys.platform == "darwin":
        label = TIEN_TO_MAC + ten
        plist_path = duong_la_mac() / f"{label}.plist"
        pl = plist_mac(a, cfg_path, base, ten)
        print(f"Việc sẽ làm trên Mac (launchd): chạy báo cáo '{cfg['ten']}' {mo_ta}.")
        print(f"  Nhãn lịch: {label}")
        print(f"  Tệp lịch sẽ ghi: {plist_path}")
        print(f"  Nhật ký chạy: {pl['StandardOutPath']}")
        in_thong_tin_lich(a, cfg, cfg_path, base)
        print("  Nội dung tệp lịch:")
        print("    " + plistlib.dumps(pl).decode("utf-8").replace("\n", "\n    ").rstrip())
        print(f"  Rồi nạp bằng: launchctl bootstrap gui/{os.getuid()} {plist_path}")
        if not a.xac_nhan:
            print("CHƯA TẠO GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để tạo lịch thật.")
            return
        if plist_path.exists():
            loi(f"Lịch '{ten}' đã có ({plist_path}). Gỡ trước bằng: go-lich --ten {ten} --xac-nhan")
        (base / "nhat-ky").mkdir(parents=True, exist_ok=True)
        plist_path.parent.mkdir(parents=True, exist_ok=True)
        with open(plist_path, "wb") as f:
            plistlib.dump(pl, f)
        ma, out = mac_launchctl("bootstrap", f"gui/{os.getuid()}", str(plist_path))
        if ma != 0:
            plist_path.unlink(missing_ok=True)
            loi(f"launchctl không nạp được lịch: {out.strip()}")
        ma, _ = mac_launchctl("print", f"gui/{os.getuid()}/{label}")
        print(f"ĐÃ TẠO lịch {label} ({mo_ta}); launchd báo {'đã nạp' if ma == 0 else 'CHƯA thấy nạp'}.")
        return
    if os.name == "nt":
        tn, cmd, cmd_file, noi_dung = lenh_win_tao(a, cfg_path, base, ten)
        print(f"Việc sẽ làm trên Windows (Task Scheduler): chạy báo cáo '{cfg['ten']}' {mo_ta}.")
        print(f"  Tên tác vụ: {tn}")
        print(f"  Tệp lệnh sẽ ghi: {cmd_file}")
        in_thong_tin_lich(a, cfg, cfg_path, base)
        print("  Nội dung tệp lệnh:")
        print("    " + noi_dung.replace("\r\n", "\n    ").rstrip())
        print("  Lệnh tạo tác vụ: " + subprocess.list2cmdline(cmd))
        if not a.xac_nhan:
            print("CHƯA TẠO GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để tạo lịch thật.")
            return
        ma, _ = win_schtasks("/Query", "/TN", tn)
        if ma == 0:
            loi(f"Tác vụ '{tn}' đã có. Gỡ trước bằng: go-lich --ten {ten} --xac-nhan")
        cmd_file.parent.mkdir(parents=True, exist_ok=True)
        with open(cmd_file, "w", encoding="utf-8", newline="") as f:
            f.write(noi_dung)
        ma, out = win_schtasks(*cmd[1:])
        if ma != 0:
            cmd_file.unlink(missing_ok=True)
            loi(f"schtasks không tạo được tác vụ: {out.strip()}")
        print(f"ĐÃ TẠO tác vụ {tn} ({mo_ta}). {out.strip()}")
        return
    loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")


def win_schtasks(*args):
    p = subprocess.run(["schtasks", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def cmd_go_lich(a):
    ten = slug(a.ten)
    if sys.platform == "darwin":
        label = TIEN_TO_MAC + ten
        plist_path = duong_la_mac() / f"{label}.plist"
        da_nap = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
        print(f"Việc sẽ làm trên Mac: gỡ lịch {label} (đang nạp: {'có' if da_nap else 'không'}; tệp lịch: {'có' if plist_path.exists() else 'không có'}).")
        if not da_nap and not plist_path.exists():
            print("Không có lịch nào tên này, không cần gỡ.")
            return
        if not a.xac_nhan:
            print("CHƯA GỠ GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để gỡ thật.")
            return
        if da_nap:
            mac_launchctl("bootout", f"gui/{os.getuid()}/{label}")
        plist_path.unlink(missing_ok=True)
        con_nap = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
        if con_nap or plist_path.exists():
            loi(f"Chưa gỡ sạch lịch {label} (còn nạp: {con_nap}, còn tệp: {plist_path.exists()}).", 1)
        print(f"ĐÃ GỠ lịch {label}: không còn nạp, không còn tệp lịch.")
        return
    if os.name == "nt":
        tn = TIEN_TO_WIN + ten
        co = win_schtasks("/Query", "/TN", tn)[0] == 0
        print(f"Việc sẽ làm trên Windows: xoá tác vụ {tn} (đang có: {'có' if co else 'không'}).")
        if not co:
            print("Không có lịch nào tên này (không có tác vụ trong Task Scheduler), không cần gỡ.")
            return
        if not a.xac_nhan:
            print("CHƯA GỠ GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để gỡ thật.")
            return
        ma, out = win_schtasks("/Delete", "/TN", tn, "/F")
        con = win_schtasks("/Query", "/TN", tn)[0] == 0
        if ma != 0 or con:
            loi(f"Chưa gỡ sạch tác vụ {tn}: {out.strip()}", 1)
        print(f"ĐÃ GỠ tác vụ {tn}: không còn trong Task Scheduler.")
        return
    loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")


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
            nap = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
            pa = pl.get("ProgramArguments") or []
            print(f"LICH: {label[len(TIEN_TO_MAC):]} | nạp: {'có' if nap else 'không'} | lịch: {pl.get('StartCalendarInterval')} | cấu hình: {pa[-1] if pa else '?'}")
            dem += 1
    elif os.name == "nt":
        ma, out = win_schtasks("/Query", "/FO", "CSV", "/NH")
        for row in csv.reader(out.splitlines()):
            if row and row[0].lstrip("\\").lower().startswith(TIEN_TO_WIN):
                print(f"LICH: {row[0].lstrip(chr(92))[len(TIEN_TO_WIN):]} | lần chạy tới: {row[1] if len(row) > 1 else '?'} | trạng thái: {row[2] if len(row) > 2 else '?'}")
                dem += 1
    else:
        loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")
    if dem == 0:
        print("Không có lịch excel-workbooks nào.")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Báo cáo lặp: lưu cấu hình, chạy một lệnh, đặt lịch")
    sp = ap.add_subparsers(dest="lenh", required=True)

    p = sp.add_parser("luu", help="tạo tệp cấu hình JSON")
    p.add_argument("cau_hinh")
    p.add_argument("--ten")
    p.add_argument("--kieu", choices=KIEU, required=True)
    p.add_argument("--nguon")
    p.add_argument("--thu-muc", help="lấy tệp mới nhất trong thư mục này")
    p.add_argument("--mau-tep", help="mẫu tên tệp trong thư mục, ví dụ *.csv")
    p.add_argument("--sheet")
    p.add_argument("--mau")
    p.add_argument("--cot", action="append")
    p.add_argument("--bang-phu", action="append")
    p.add_argument("--cot-phu", action="append")
    p.add_argument("--ngay-chot")
    p.add_argument("--tinh", action="append")
    p.add_argument("--nhom", action="append")
    p.add_argument("--gia-tri")
    p.add_argument("--bieu-do", default="cot", choices=["cot", "tron", "duong", "khong"])
    p.add_argument("--bang-tra-cuu", action="append")
    p.add_argument("--nguon-truoc", help="kiểu so-sanh: tệp kỳ trước, hoặc ke-truoc")
    p.add_argument("--tieu-de")
    p.add_argument("--ra-thu-muc", default="ket-qua")
    p.add_argument("--ra-ten")
    p.set_defaults(ham=cmd_luu)

    p = sp.add_parser("chay", help="chạy báo cáo từ tệp cấu hình (tạo, kiểm, ghi nhật ký)")
    p.add_argument("cau_hinh")
    p.set_defaults(ham=cmd_chay)

    p = sp.add_parser("dat-lich", help="đặt lịch chạy định kỳ (mặc định chỉ in)")
    p.add_argument("cau_hinh")
    p.add_argument("--ten", help="tên lịch (mặc định tên trong cấu hình)")
    p.add_argument("--tan-suat", choices=["hang-ngay", "hang-tuan", "hang-thang"], required=True)
    p.add_argument("--gio", default="08:00", help="HH:MM")
    p.add_argument("--thu", default="t2", help="hằng tuần: t2..t7 hoặc cn")
    p.add_argument("--ngay", type=int, default=1, help="hằng tháng: ngày 1..28")
    p.add_argument("--soffice", help="đường dẫn soffice để lần chạy do lịch kích cũng tính lại được công thức (mặc định lấy từ biến SOFFICE nếu có)")
    p.add_argument("--xac-nhan", action="store_true", help="tạo lịch thật")
    p.set_defaults(ham=cmd_dat_lich)

    p = sp.add_parser("go-lich", help="gỡ lịch (mặc định chỉ in)")
    p.add_argument("--ten", required=True)
    p.add_argument("--xac-nhan", action="store_true")
    p.set_defaults(ham=cmd_go_lich)

    p = sp.add_parser("ds-lich", help="liệt kê các lịch excel-workbooks")
    p.set_defaults(ham=cmd_ds_lich)

    a = ap.parse_args(argv)
    a.ham(a)


if __name__ == "__main__":
    main()
