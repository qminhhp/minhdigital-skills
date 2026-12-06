# -*- coding: utf-8 -*-
"""Bộ kiểm tự chạy của excel-workbooks. Một lệnh, không tham số bắt buộc:

  python kiem/kiem.py            (Mac: python3 kiem/kiem.py)
  python kiem/kiem.py --json kq.json
  python kiem/kiem.py --lich-that   (tạo lịch THẬT trên máy này rồi gỡ ngay; mặc định không tạo)

Mỗi tính năng in một dòng: ĐẠT / CHƯA ĐẠT / BỎ QUA. Mã thoát 0 khi không có CHƯA ĐẠT.
Mã P1..P3: so hai kỳ, báo cáo lặp, tám mẫu. Mã L1..L2: phần cơ bản (tao_bang.py, kiem_tra.py). Mã H1: chạy xong không để lại __pycache__.
Các mã có chữ T cần LibreOffice (tính lại công thức); không có thì BỎ QUA, không bao giờ in ĐẠT.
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
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SC = GOC / "scripts"
VD = GOC / "vi-du"
sys.path.insert(0, str(SC))
import mo_rong_chung as P  # noqa: E402

HE = "Windows" if os.name == "nt" else ("Mac" if sys.platform == "darwin" else sys.platform)
MAU = ["doanh-so", "cong-no", "ton-kho", "chi-phi", "thu-chi-thang", "don-hang-khach", "nhan-vien-chi-tieu", "lai-gop"]
CHI_TIET = []


class Hong(Exception):
    pass


class BoQua(Exception):
    pass


def chay(args, han=300, cwd=None):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        p = subprocess.run([sys.executable, "-B", *[str(x) for x in args]], stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=han, env=env, cwd=cwd)
    except subprocess.TimeoutExpired:
        raise Hong(f"lệnh chạy quá {han} giây: {' '.join(str(x) for x in args)[:80]}")
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def can(dk, msg):
    if not dk:
        raise Hong(msg)


def ra_tu(out):
    m = re.search(r"^FILE RA:\s*(.+)$", out, re.M)
    can(m, "không thấy dòng FILE RA: trong kết quả lệnh. Đầu ra: " + out[-300:])
    return Path(m.group(1).strip())


def co_soffice():
    return P.tim_soffice() is not None


def tao_hai_ky(thu, **kw):
    ra = thu / "ss.xlsx"
    rc, out = chay([SC / "so_hai_ky.py", "--truoc", VD / "don-hang-thang-9.csv", "--nay", VD / "don-hang-thang-10.csv", "--ra", ra,
                    "--tinh", "Thành tiền=[Số lượng]*[Đơn giá]", "--nhom", "Khu vực", "--nhom", "Tên hàng", "--gia-tri", "Thành tiền",
                    "--nhan-truoc", "Tháng 9", "--nhan-nay", "Tháng 10", "--tieu-de", "So sánh đơn hàng"])
    can(rc == 0, "so_hai_ky.py báo lỗi: " + out[-300:])
    return ra_tu(out)


def tao_mau(thu, ten, extra=(), nguon=None, ra=None):
    ra = ra or (thu / f"{ten}.xlsx")
    cmd = [SC / "tao_mau.py", "--mau", ten, "--nguon", nguon or (VD / f"{ten}.csv"), "--ra", ra, "--ngay-chot", "31/10/2026", *extra]
    if ten == "nhan-vien-chi-tieu":
        cmd += ["--bang-phu", VD / "chi-tieu-nhan-vien.csv"]
    return chay(cmd)


def kiem_mau(file, ten, tinh_lai):
    nguon = [VD / f"{ten}.csv"] + ([VD / "chi-tieu-nhan-vien.csv"] if ten == "nhan-vien-chi-tieu" else [])
    cmd = [SC / "kiem_bao_cao.py", file] + [x for n in nguon for x in ("--nguon", n)]
    if not tinh_lai:
        cmd.append("--bo-qua-tinh-lai")
    return chay(cmd, han=420)


def sua_zip(nguon, dich, ten_trong, ham):
    with zipfile.ZipFile(nguon) as zi, zipfile.ZipFile(dich, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            d = zi.read(it.filename)
            if it.filename == ten_trong:
                d = ham(d.decode("utf-8")).encode("utf-8")
            zo.writestr(it, d)


# ------------------------------------------------------------------ các phép kiểm
def t_p1(thu):
    ra = tao_hai_ky(thu)
    rc, out = chay([SC / "kiem_bao_cao.py", ra, "--nguon", VD / "don-hang-thang-9.csv", "--nguon", VD / "don-hang-thang-10.csv", "--bo-qua-tinh-lai"])
    can(rc == 0 and "KET QUA: DAT" in out, "máy kiểm tĩnh báo không đạt: " + out[-400:])
    from openpyxl import load_workbook
    wb = load_workbook(ra)
    can(wb.sheetnames == ["So sánh", "Tháng 9", "Tháng 10", "Gốc Tháng 9", "Gốc Tháng 10"], f"danh sách sheet lạ: {wb.sheetnames}")
    ws = wb["So sánh"]
    hang = {str(ws.cell(row=r, column=1).value): r for r in range(1, ws.max_row + 1)}
    can("Cần Thơ" in hang and "Huế" in hang, "thiếu nhóm chỉ có ở một kỳ (Cần Thơ, Huế)")
    b = ws.cell(row=hang["Hà Nội"], column=2).value
    can(isinstance(b, str) and b.startswith("=SUMIF(") and "'Tháng 9'!" in b, f"ô kỳ trước không phải công thức trỏ về sheet dữ liệu: {b}")
    c = ws.cell(row=hang["Hà Nội"], column=3).value
    can("'Tháng 10'!" in c, "ô kỳ này không trỏ về sheet kỳ này")
    f = ws.cell(row=hang["Cần Thơ"], column=6).value
    can("Mới xuất hiện" in f and "Biến mất" in f, "công thức trạng thái thiếu nhóm mới hoặc biến mất")
    e = ws.cell(row=hang["Hà Nội"], column=5).value
    can("IF(" in e and "=0" in e, "phần trăm thay đổi không xử lý chia cho 0")
    can(len(ws.conditional_formatting) >= 1, "không có tô màu tăng giảm")
    with zipfile.ZipFile(ra) as z:
        nb = len([n for n in z.namelist() if re.match(r"xl/charts/chart\d+\.xml", n)])
    can(nb == 2, f"cần 2 biểu đồ (theo khu vực, theo sản phẩm), có {nb}")
    return f"{ws.max_row} dòng ở sheet So sánh, 2 biểu đồ, 5 sheet"


def t_p1t(thu):
    if not co_soffice():
        raise BoQua("thiếu LibreOffice")
    ra = tao_hai_ky(thu)
    rc, out = chay([SC / "kiem_bao_cao.py", ra, "--nguon", VD / "don-hang-thang-9.csv", "--nguon", VD / "don-hang-thang-10.csv"], han=420)
    can(rc == 0 and "TINH LAI: DA TINH" in out, "tính lại và đối chiếu không đạt: " + out[-500:])
    m = re.search(r"đối chiếu (\d+) ô", out)
    wr, ly = P.tinh_lai(ra)
    can(wr is not None, "không tính lại được: " + ly)
    ws = wr["So sánh"]
    hang = {str(ws.cell(row=r, column=1).value): r for r in range(1, ws.max_row + 1)}
    can(ws.cell(row=hang["Cần Thơ"], column=6).value == "Mới xuất hiện", "Cần Thơ phải là Mới xuất hiện")
    can(ws.cell(row=hang["Huế"], column=6).value == "Biến mất", "Huế phải là Biến mất")
    can(ws.cell(row=hang["Bắc Ninh"], column=5).value == "n/a", "Bắc Ninh (kỳ trước bằng 0) phải ra n/a, không lỗi chia cho 0")
    can(ws.cell(row=hang["Hà Nội"], column=6).value == "Giảm", "Hà Nội phải là Giảm")
    return f"đối chiếu {m.group(1) if m else '?'} ô khớp số Python"


def t_p1e(thu):
    # (a) hai file khác cấu trúc
    sai = thu / "sai.csv"
    with open(VD / "don-hang-thang-10.csv", encoding="utf-8-sig") as f:
        txt = f.read().replace("Khu vực", "Vùng", 1)
    with open(sai, "w", encoding="utf-8-sig", newline="") as f:
        f.write(txt)
    rc, out = chay([SC / "so_hai_ky.py", "--truoc", VD / "don-hang-thang-9.csv", "--nay", sai, "--ra", thu / "x.xlsx", "--nhom", "Tên hàng"])
    can(rc == 2 and "không cùng cấu trúc" in out and "Khu vực" in out, "hai file khác cột mà không báo lỗi rõ: " + out[-250:])
    # (b) số ghi cứng trong sheet so sánh
    ra = tao_hai_ky(thu)
    bad = thu / "hongcung.xlsx"

    def ham(x):
        return re.sub(r'<c r="B(\d+)"([^>]*)><f>.*?</f>(?:<v\s*/>|<v>.*?</v>)?</c>',
                      lambda m: f'<c r="B{m.group(1)}"{re.sub(chr(32) + "t=" + chr(34) + "[^" + chr(34) + "]*" + chr(34), "", m.group(2))}><v>12345</v></c>', x, count=1)
    sua_zip(ra, bad, "xl/worksheets/sheet1.xml", ham)
    rc, out = chay([SC / "kiem_bao_cao.py", bad, "--nguon", VD / "don-hang-thang-9.csv", "--nguon", VD / "don-hang-thang-10.csv", "--bo-qua-tinh-lai"])
    can(rc == 1 and "số ghi cứng" in out, "số ghi cứng trong sheet so sánh không bị bắt: " + out[-250:])
    # (c) sheet gốc bị sửa
    bad2 = thu / "gocsua.xlsx"
    sua_zip(ra, bad2, "xl/worksheets/sheet5.xml", lambda x: re.sub(r'(<c r="B2"[^>]*><is><t>)', r"\1X", x, count=1))
    rc, out = chay([SC / "kiem_bao_cao.py", bad2, "--nguon", VD / "don-hang-thang-9.csv", "--nguon", VD / "don-hang-thang-10.csv", "--bo-qua-tinh-lai"])
    can(rc == 1, "sửa dữ liệu gốc mà máy kiểm vẫn cho qua: " + out[-250:])
    return "bắt được: hai file khác cột, số ghi cứng, dữ liệu gốc bị sửa"


def t_p2(thu):
    w = thu / "p2"
    (w / "du-lieu").mkdir(parents=True)
    cu = w / "du-lieu" / "doanh-so-cu.csv"
    moi = w / "du-lieu" / "doanh-so-moi.csv"
    shutil.copy(VD / "lai-gop.csv", cu)   # tệp cũ cố tình sai cột: nếu máy chọn nhầm tệp cũ thì báo lỗi
    shutil.copy(VD / "doanh-so.csv", moi)
    t = time.time()
    os.utime(cu, (t - 3600, t - 3600))
    os.utime(moi, (t, t))
    cfg = w / "bao-cao-tuan.json"
    rc, out = chay([SC / "bao_cao_lap.py", "luu", cfg, "--kieu", "mau", "--mau", "doanh-so", "--thu-muc", "du-lieu", "--mau-tep", "doanh-so-*.csv", "--ten", "doanh-so-tuan"])
    can(rc == 0 and cfg.exists(), "lệnh luu không tạo được cấu hình: " + out[-200:])
    hom_nay = datetime.date.today().isoformat()
    cd = w / "chay-tu-noi-khac"
    cd.mkdir()
    rc, out = chay([SC / "bao_cao_lap.py", "chay", cfg], han=600, cwd=cd)
    can(rc == 0 and "KET QUA: DAT" in out, "chạy lần 1 không đạt: " + out[-500:])
    f1 = w / "ket-qua" / f"doanh-so-tuan-{hom_nay}.xlsx"
    can(f1.exists(), f"không thấy file có ngày {f1.name}")
    can(not any(cd.iterdir()), "chạy từ thư mục khác làm ghi tệp vào thư mục đang đứng")
    rc, out = chay([SC / "bao_cao_lap.py", "chay", cfg], han=600)
    can(rc == 0, "chạy lần 2 không đạt: " + out[-300:])
    can((w / "ket-qua" / f"doanh-so-tuan-{hom_nay}_2.xlsx").exists(), "chạy lần 2 trong ngày phải ra file mới, không đè file cũ")
    nk = w / "nhat-ky" / "doanh-so-tuan.csv"
    with open(nk, encoding="utf-8-sig", newline="") as f:
        dong = list(csv.DictReader(f))
    can(len(dong) == 2 and all(d["ket_qua"] == "DAT" for d in dong), f"nhật ký phải có 2 dòng ĐẠT, có {dong}")
    can("doanh-so-moi.csv" in dong[0]["nguon"], "chạy không chọn tệp mới nhất trong thư mục")
    can("mới nhất theo giờ sửa" in dong[0]["chon_nguon"], "nhật ký không ghi vì sao chọn tệp: " + dong[0]["chon_nguon"])
    can("Vì sao chọn tệp này" in out, "lệnh chay không in lý do chọn tệp")
    tl = dong[0]["tinh_lai"]
    # nguồn lỗi: ghi nhật ký LOI, mã thoát 2
    bad = w / "hong.json"
    with open(bad, "w", encoding="utf-8") as f:
        json.dump({"ten": "hong", "kieu": "mau", "mau": "doanh-so", "nguon": "khong-co.csv"}, f)
    rc, out = chay([SC / "bao_cao_lap.py", "chay", bad])
    can(rc == 2 and "LỖI" in out, "nguồn không tồn tại phải báo lỗi mã 2: " + out[-200:])
    with open(w / "nhat-ky" / "hong.csv", encoding="utf-8-sig", newline="") as f:
        can(list(csv.DictReader(f))[-1]["ket_qua"] == "LOI", "nhật ký không ghi lần chạy lỗi")
    # kiểu so-sanh (kỳ mới nhất và kỳ kế trước trong thư mục) và kiểu tong-hop (phần cơ bản)
    (w / "ky").mkdir()
    shutil.copy(VD / "don-hang-thang-9.csv", w / "ky" / "don-hang-thang-9.csv")
    shutil.copy(VD / "don-hang-thang-10.csv", w / "ky" / "don-hang-thang-10.csv")
    t = time.time()
    os.utime(w / "ky" / "don-hang-thang-9.csv", (t - 3600, t - 3600))
    c2 = w / "so-sanh.json"
    rc, out = chay([SC / "bao_cao_lap.py", "luu", c2, "--kieu", "so-sanh", "--thu-muc", "ky", "--mau-tep", "don-hang-*.csv", "--tinh", "Thành tiền=[Số lượng]*[Đơn giá]",
                    "--nhom", "Khu vực", "--gia-tri", "Thành tiền", "--ten", "so-sanh-thang"])
    can(rc == 0, "luu so-sanh lỗi: " + out[-200:])
    rc, out = chay([SC / "bao_cao_lap.py", "chay", c2], han=600)
    can(rc == 0 and "KET QUA: DAT" in out, "chạy so-sanh không đạt: " + out[-400:])
    c3 = w / "tong-hop.json"
    rc, out = chay([SC / "bao_cao_lap.py", "luu", c3, "--kieu", "tong-hop", "--nguon", str(VD / "don-hang-thang-10.csv"), "--tinh", "Thành tiền=[Số lượng]*[Đơn giá]",
                    "--nhom", "Khu vực", "--gia-tri", "Thành tiền", "--ten", "tong-hop-co-ban"])
    rc, out = chay([SC / "bao_cao_lap.py", "chay", c3], han=600)
    can(rc == 0 and "KET QUA: DAT" in out, "chạy tong-hop (cơ bản) không đạt: " + out[-400:])
    return f"chạy 5 lần qua 3 kiểu, tên file có ngày, nhật ký đủ; tính lại: {tl}"


def t_p2c(thu):
    import bao_cao_lap as B
    d = thu / "chon"
    d.mkdir()

    def tao(ten, giay):
        f = d / ten
        f.write_text("a,b\n1,2\n", encoding="utf-8")
        os.utime(f, (giay, giay))
        return f
    t = 1_800_000_000
    for n in ("ban-hang-thang-9.csv", "ban-hang-thang-10.csv", "ban-hang-thang-11.csv"):
        tao(n, t)                       # cùng giờ sửa
    tao("ghi-chu.csv", t - 5000)
    tao("~$ban-hang-thang-12.csv", t + 9999)   # tệp khoá của Excel, phải bị bỏ
    spec = {"thu_muc": str(d), "mau_tep": "ban-hang-thang-*.csv"}
    f, ly = B.chon_nguon(Path("."), spec)
    can(f.name == "ban-hang-thang-11.csv", f"cùng giờ sửa: phải lấy thang-11 (tên tự nhiên), lấy {f.name}")
    can("cùng giờ sửa" in ly and "tự nhiên" in ly, "lý do không nói rõ quy tắc hoà theo tên: " + ly)
    f, _ = B.chon_nguon(Path("."), spec, 1)
    can(f.name == "ban-hang-thang-10.csv", f"tệp mới thứ hai phải là thang-10 (không phải thang-9), lấy {f.name}")
    d2 = thu / "chon2"
    d2.mkdir()
    for n in ("ban-hang-thang-9.csv", "ban-hang-thang-10.csv"):
        g = d2 / n
        g.write_text("a\n1\n", encoding="utf-8")
        os.utime(g, (t, t))
    f, _ = B.chon_nguon(Path("."), {"thu_muc": str(d2), "mau_tep": "ban-hang-thang-*.csv"})
    can(f.name == "ban-hang-thang-10.csv", f"thang-10 phải đứng sau thang-9 (không theo thứ tự chữ), lấy {f.name}")
    os.utime(d2 / "ban-hang-thang-9.csv", (t + 100, t + 100))
    f, ly = B.chon_nguon(Path("."), {"thu_muc": str(d2), "mau_tep": "ban-hang-thang-*.csv"})
    can(f.name == "ban-hang-thang-9.csv" and "mới nhất theo giờ sửa" in ly, "giờ sửa khác nhau thì tệp sửa sau cùng thắng, bất kể tên")
    f, ly = B.chon_nguon(Path("."), {"thu_muc": str(d), "mau_tep": "*.csv"})
    can(f.name == "ban-hang-thang-11.csv", "mẫu *.csv bỏ sót hoặc nhận nhầm tệp khoá ~$")
    return "cùng giờ sửa theo tên tự nhiên (thang-9, 10, 11), giờ sửa khác nhau, tệp mới thứ hai, bỏ tệp ~$, mẫu tệp hẹp"


def ds_lich():
    rc, out = chay([SC / "bao_cao_lap.py", "ds-lich"])
    can(rc == 0, "ds-lich lỗi: " + out[-200:])
    return out


def t_p2d(thu):
    w = thu / "p2d"
    (w / "du-lieu").mkdir(parents=True)
    shutil.copy(VD / "doanh-so.csv", w / "du-lieu" / "doanh-so.csv")
    cfg = w / "cfg.json"
    rc, out = chay([SC / "bao_cao_lap.py", "luu", cfg, "--kieu", "mau", "--mau", "doanh-so", "--nguon", "du-lieu/doanh-so.csv", "--ten", "thu-xem-truoc"])
    can(rc == 0, out[-200:])
    truoc = ds_lich()
    for tan, extra in (("hang-ngay", []), ("hang-tuan", ["--thu", "cn"]), ("hang-thang", ["--ngay", "15"])):
        rc, out = chay([SC / "bao_cao_lap.py", "dat-lich", cfg, "--tan-suat", tan, "--gio", "07:45", *extra])
        can(rc == 0 and "CHƯA TẠO GÌ" in out and "thu-xem-truoc" in out, f"xem trước {tan} không đúng: " + out[-300:])
        can("CẢNH BÁO" in out and "thư mục tạm" in out, "cấu hình nằm trong thư mục tạm mà bản xem trước không cảnh báo")
        can("Trình Python lịch sẽ dùng" in out and sys.executable in out and "LibreOffice:" in out and "đã đăng nhập" in out,
            "bản xem trước thiếu thông tin trình Python, LibreOffice hoặc nhắc đăng nhập")
    can(ds_lich() == truoc and "thu-xem-truoc" not in truoc, "chế độ xem trước đã tạo lịch thật")
    rc, out = chay([SC / "bao_cao_lap.py", "dat-lich", cfg, "--tan-suat", "hang-ngay", "--gio", "25:99"])
    can(rc == 2 and "HH:MM" in out, "giờ sai phải báo lỗi: " + out[-200:])
    rc, out = chay([SC / "bao_cao_lap.py", "go-lich", "--ten", "thu-xem-truoc"])
    can(rc == 0 and "Không có lịch nào" in out, "gỡ lịch không có phải báo không có gì: " + out[-200:])
    return "xem trước ngày/tuần/tháng không tạo gì, giờ sai bị chặn"


def t_p2l(thu, thu_muc_thu):
    ten = f"thu-{os.getpid()}"
    w = Path(thu_muc_thu) if thu_muc_thu else Path.home() / f"lamexcel-thu-{os.getpid()}"
    w = w / f"lich-{os.getpid()}"
    (w / "du-lieu").mkdir(parents=True)
    shutil.copy(VD / "doanh-so.csv", w / "du-lieu" / "doanh-so.csv")
    cfg = w / "cfg.json"
    mac = sys.platform == "darwin"
    label = ("com.lamexcel." if mac else "lam-excel-") + ten
    nhat = []
    try:
        rc, out = chay([SC / "bao_cao_lap.py", "luu", cfg, "--kieu", "mau", "--mau", "doanh-so", "--nguon", "du-lieu/doanh-so.csv", "--ten", ten])
        can(rc == 0, out[-200:])
        rc, out = chay([SC / "bao_cao_lap.py", "dat-lich", cfg, "--tan-suat", "hang-ngay", "--gio", "03:33", "--xac-nhan"])
        can(rc == 0 and "ĐÃ TẠO" in out, "tạo lịch thật không được: " + out[-400:])
        can("CẢNH BÁO" not in out, "thư mục thử lịch bị coi là thư mục tạm: " + out[-300:])
        nhat.append("tạo: " + [ln for ln in out.splitlines() if "ĐÃ TẠO" in ln][0])
        ds = ds_lich()
        can(ten in ds, "ds-lich không liệt kê lịch vừa tạo: " + ds)
        nhat.append("liệt kê khi đang có lịch: " + ds.strip().replace("\n", " // ")[:300])
        if mac:
            r = subprocess.run(["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/{label}"], capture_output=True, timeout=60)
            can(r.returncode == 0, "launchctl kickstart lỗi: " + (r.stderr or b"").decode("utf-8", "replace"))
        else:
            r = subprocess.run(["schtasks", "/Run", "/TN", label], capture_output=True, timeout=60)
            can(r.returncode == 0, "schtasks /Run lỗi: " + (r.stdout + r.stderr).decode("utf-8", "replace"))
        nk = w / "nhat-ky" / f"{ten}.csv"
        han = time.time() + 420
        while time.time() < han and not nk.exists():
            time.sleep(3)
        can(nk.exists(), "đã kích chạy nhưng sau 7 phút chưa có nhật ký (lịch không chạy hoặc chạy lỗi). Log: "
            + (Path(w / "nhat-ky" / f"lich-{ten}.log").read_text(encoding="utf-8", errors="replace")[-300:] if (w / "nhat-ky" / f"lich-{ten}.log").exists() else "không có"))
        with open(nk, encoding="utf-8-sig", newline="") as f:
            dong = list(csv.DictReader(f))
        can(dong and dong[-1]["ket_qua"] == "DAT", f"lần chạy do lịch kích không đạt: {dong[-1:] }")
        ra = Path(dong[-1]["ra"])
        can(ra.exists(), "file báo cáo do lịch sinh ra không có")
        if co_soffice():
            can(dong[-1]["tinh_lai"] == "da", "máy có LibreOffice nhưng lần chạy do lịch kích ghi 'chưa tính lại' (lịch không nhớ đường dẫn soffice)")
        rc, out = chay([SC / "kiem_bao_cao.py", ra, "--nguon", VD / "doanh-so.csv", "--bo-qua-tinh-lai"])
        can(rc == 0, "file do lịch sinh ra không qua kiểm: " + out[-300:])
        nhat.append(f"lịch kích chạy ngay: ra {ra.name}, nhật ký ghi {dong[-1]['ket_qua']}, tính lại: {dong[-1]['tinh_lai']}, qua kiểm tĩnh")
    finally:
        rc, out = chay([SC / "bao_cao_lap.py", "go-lich", "--ten", ten, "--xac-nhan"])
        nhat.append("gỡ: " + out.strip().replace("\n", " // ")[:300])
        sau = ds_lich() if True else ""
        nhat.append("LIỆT KÊ SAU KHI GỠ: " + sau.strip().replace("\n", " // "))
        con = ten in sau
        if mac:
            con = con or (Path.home() / "Library" / "LaunchAgents" / f"{label}.plist").exists() or \
                subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{label}"], capture_output=True).returncode == 0
        else:
            con = con or subprocess.run(["schtasks", "/Query", "/TN", label], capture_output=True).returncode == 0
        shutil.rmtree(w.parent if not thu_muc_thu else w, ignore_errors=True)
        CHI_TIET.append(("P2L", nhat))
        if con:
            raise Hong("CHƯA GỠ SẠCH lịch thử " + label + " — phải gỡ tay: " + " | ".join(nhat[-2:]))
    return "tạo, kích chạy ngay, ra file qua kiểm, gỡ sạch (liệt kê sau khi gỡ không còn)"


def t_p3(thu):
    chu_ky = {}
    for ten in MAU:
        ra = thu / f"{ten}.xlsx"
        rc, out = tao_mau(thu, ten)
        can(rc == 0, f"mẫu {ten}: tạo lỗi: " + out[-300:])
        rc, out = kiem_mau(ra, ten, False)
        can(rc == 0 and "KET QUA: DAT" in out, f"mẫu {ten}: máy kiểm tĩnh không đạt: " + out[-400:])
        from openpyxl import load_workbook
        wb = load_workbook(ra)
        ws = wb["Tổng hợp"]
        ct = [str(c.value) for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")]
        can(len(ct) >= 30, f"mẫu {ten}: quá ít công thức tổng hợp ({len(ct)})")
        ham = frozenset(re.findall(r"([A-Z]+)\(", " ".join(ct + [str(c.value) for row in wb["Bảng tính"].iter_rows() for c in row
                                                                if isinstance(c.value, str) and c.value.startswith("=")])))
        cfg = P.doc_cau_hinh(ra)
        can(len(cfg["bang"]) >= 2, f"mẫu {ten}: ít bảng")
        bo_tieu = frozenset(tuple(v["cot"]) for v in cfg["bang"].values() if v["kieu"] != "kpi")
        chu_ky[ten] = (ham, bo_tieu, len(ws.conditional_formatting) + len(wb["Bảng tính"].conditional_formatting))
    ten_list = list(chu_ky)
    for i in range(len(ten_list)):
        for j in range(i + 1, len(ten_list)):
            (h1, t1, _c1), (h2, t2, _c2) = chu_ky[ten_list[i]], chu_ky[ten_list[j]]
            can(len(h1 ^ h2) >= 2, f"mẫu {ten_list[i]} và {ten_list[j]} dùng gần như cùng bộ hàm Excel (khác nhau {sorted(h1 ^ h2)})")
            can(not (t1 & t2), f"mẫu {ten_list[i]} và {ten_list[j]} có chung bố cục bảng")
    # thiếu cột -> báo rõ tên cột
    with open(VD / "cong-no.csv", encoding="utf-8-sig") as f:
        txt = f.read()
    sai = thu / "cong-no-thieu.csv"
    with open(sai, "w", encoding="utf-8-sig", newline="") as f:
        f.write(txt.replace("Hạn thanh toán", "Ngày trả", 1))
    rc, out = tao_mau(thu, "cong-no", nguon=sai, ra=thu / "x1.xlsx")
    can(rc == 2 and "Thiếu cột" in out and "'Hạn thanh toán'" in out and "--cot" in out, "thiếu cột mà không báo rõ tên cột: " + out[-300:])
    # ánh xạ cột chạy được
    rc, out = tao_mau(thu, "cong-no", extra=["--cot", "Hạn thanh toán=Ngày trả"], nguon=sai, ra=thu / "x2.xlsx")
    can(rc == 0, "ánh xạ cột --cot không chạy: " + out[-300:])
    rc, out = chay([SC / "kiem_bao_cao.py", thu / "x2.xlsx", "--nguon", sai, "--bo-qua-tinh-lai"])
    can(rc == 0, "sổ dựng bằng ánh xạ cột không qua kiểm: " + out[-300:])
    # dữ liệu sai kiểu bị chặn
    with open(VD / "doanh-so.csv", encoding="utf-8-sig", newline="") as f:
        bang = list(csv.reader(f))
    bang[3][3] = "mười hai"
    ban = thu / "doanh-so-ban.csv"
    with open(ban, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(bang)
    rc, out = tao_mau(thu, "doanh-so", nguon=ban, ra=thu / "x3.xlsx")
    can(rc == 2 and "không phải số" in out, "dữ liệu 'mười hai' không bị chặn: " + out[-300:])
    # tên cột viết tắt của kế toán tự nhận; xem trước bằng --xem-cot
    with open(VD / "cong-no.csv", encoding="utf-8-sig", newline="") as f:
        bang_cn = list(csv.reader(f))
    bang_cn[0] = ["Tên khách", "Số HĐ", "Ngày HĐ", "Hạn TT", "Số tiền", "Đã thu"]
    viet = thu / "cong-no-viet-tat.csv"
    with open(viet, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(bang_cn)
    rc, out = chay([SC / "tao_mau.py", "--mau", "cong-no", "--xem-cot", "--nguon", viet])
    can(rc == 0 and "Đủ cột" in out and "'Hạn TT'" in out and "'Số HĐ'" in out, "--xem-cot không nhận tên viết tắt: " + out[-400:])
    rc, out = tao_mau(thu, "cong-no", nguon=viet, ra=thu / "x4.xlsx")
    can(rc == 0, "tên cột viết tắt (Số HĐ, Ngày HĐ, Hạn TT, Số tiền) không tự nhận: " + out[-300:])
    rc, out = chay([SC / "kiem_bao_cao.py", thu / "x4.xlsx", "--nguon", viet, "--bo-qua-tinh-lai"])
    can(rc == 0, "sổ dựng từ cột viết tắt không qua kiểm: " + out[-300:])
    # hai cột cùng khớp một vai: dừng và hỏi, không nhận bừa
    bang_hai = [r + [r[4]] if i else r + ["Thành tiền"] for i, r in enumerate(bang_cn)]
    hai = thu / "cong-no-hai-cot.csv"
    with open(hai, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(bang_hai)
    rc, out = tao_mau(thu, "cong-no", nguon=hai, ra=thu / "x5.xlsx")
    can(rc == 2 and "không đoán" in out and "'Số tiền'" in out and "'Thành tiền'" in out, "hai cột cùng khớp một vai mà không dừng hỏi: " + out[-300:])
    rc, out = chay([SC / "tao_mau.py", "--mau", "cong-no", "--xem-cot", "--nguon", hai])
    can(rc == 1 and "CẦN CHỌN" in out and "--cot" in out, "--xem-cot không báo cột cần chọn: " + out[-300:])
    rc, out = tao_mau(thu, "cong-no", extra=["--cot", "Giá trị hoá đơn=Thành tiền"], nguon=hai, ra=thu / "x6.xlsx")
    can(rc == 0, "chỉ định --cot khi có hai cột khớp phải chạy được: " + out[-300:])
    rc, out = chay([SC / "tao_mau.py", "--mau", "cong-no", "--xem-cot", "--nguon", sai])
    can(rc == 1 and "THIẾU" in out and '--cot "Hạn thanh toán=' in out, "--xem-cot không in mẫu --cot cho cột thiếu: " + out[-300:])
    rc, out = chay([SC / "tao_mau.py", "--danh-sach"])
    can(rc == 0 and all(m in out for m in MAU), "--danh-sach thiếu mẫu")
    rc, out = chay([SC / "tao_mau.py", "--mau", "khong-co", "--nguon", VD / "doanh-so.csv"])
    can(rc == 2 and "Các mẫu hiện có" in out, "tên mẫu sai phải báo danh sách mẫu")
    return "8 mẫu đều qua kiểm tĩnh, khác nhau về công thức; báo thiếu cột, ánh xạ cột, chặn dữ liệu sai kiểu"


def t_p3t(thu):
    if not co_soffice():
        raise BoQua("thiếu LibreOffice")
    tong_o = 0
    for ten in MAU:
        ra = thu / f"{ten}.xlsx"
        if not ra.exists():
            rc, out = tao_mau(thu, ten)
            can(rc == 0, f"mẫu {ten}: tạo lỗi: " + out[-300:])
        rc, out = kiem_mau(ra, ten, True)
        can(rc == 0 and "TINH LAI: DA TINH" in out and "KET QUA: DAT" in out, f"mẫu {ten}: tính lại và đối chiếu không đạt: " + out[-600:])
        m = re.search(r"đối chiếu (\d+) ô", out)
        can(m, f"mẫu {ten}: không thấy số ô đã đối chiếu")
        tong_o += int(m.group(1))
    # bắt lỗi: sửa công thức làm số lệch thì phải bị bắt
    ra = thu / "doanh-so.xlsx"
    bad = thu / "doanh-so-lech.xlsx"
    sua_zip(ra, bad, "xl/worksheets/sheet1.xml", lambda x: x.replace("AVERAGE(", "MAX(", 1))
    rc, out = chay([SC / "kiem_bao_cao.py", bad, "--nguon", VD / "doanh-so.csv"], han=420)
    can(rc == 1 and "lệch với số Python" in out, "công thức sai (AVERAGE thành MAX) không bị bắt: " + out[-400:])
    return f"8 mẫu tính lại bằng LibreOffice, đối chiếu {tong_o} ô khớp Python; công thức sai bị bắt"


def t_l1(thu):
    ra = thu / "co-ban1.xlsx"
    rc, out = chay([SC / "tao_bang.py", "--nguon", VD / "don-hang-thang-10.csv", "--ra", ra, "--tinh", "Thành tiền=[Số lượng]*[Đơn giá]", "--nhom", "Khu vực",
                    "--gia-tri", "Thành tiền", "--bieu-do", "cot", "--tieu-de", "Doanh số"])
    can(rc == 0, "tao_bang.py (cơ bản) lỗi: " + out[-300:])
    rc, out = chay([SC / "kiem_tra.py", ra_tu(out), "--nguon", VD / "don-hang-thang-10.csv"], han=420)
    can(rc == 0 and "KET QUA: DAT" in out, "kiem_tra.py (cơ bản) không đạt: " + out[-400:])
    return "tạo và kiểm bằng lệnh cơ bản"


def t_l2(thu):
    ra = thu / "co-ban2.xlsx"
    src = VD / "don-hang-thang-10.csv"
    rc, out = chay([SC / "tao_bang.py", "--nguon", src, "--ra", ra, "--bang-tra-cuu", f"Bảng giá={VD / 'bang-gia.csv'}",
                    "--tinh", "Đơn giá=VLOOKUP([Mã SP],'Bảng giá'!A:C,3,FALSE)", "--tinh", "Thành tiền=[Số lượng]*[Đơn giá]", "--nhom", "Nhân viên", "--gia-tri", "Thành tiền",
                    "--bieu-do", "tron"])
    can(rc == 0, "tao_bang.py (tra bảng giá) lỗi: " + out[-300:])
    rc, out = chay([SC / "kiem_tra.py", ra_tu(out), "--nguon", src], han=420)
    can(rc == 0 and "KET QUA: DAT" in out, "kiem_tra.py (tra bảng giá) không đạt: " + out[-400:])
    return "tra bảng giá VLOOKUP, biểu đồ tròn, qua kiểm cơ bản"


def t_h1(thu):
    thua = [str(p.relative_to(GOC)) for p in GOC.rglob("__pycache__")]
    can(not thua, "chạy bộ kiểm làm sinh __pycache__ trong thư mục skill: " + ", ".join(thua[:4]))
    return "chạy xong không có __pycache__ trong thư mục skill"


CAC = [("P1", "So hai kỳ: tạo sổ, công thức trỏ về sheet dữ liệu, nhóm mới/biến mất, chia 0, tô màu, biểu đồ", t_p1, False),
       ("P1T", "So hai kỳ: tính lại bằng LibreOffice và đối chiếu số Python", t_p1t, False),
       ("P1E", "So hai kỳ: máy kiểm bắt lỗi (khác cột, số ghi cứng, gốc bị sửa)", t_p1e, False),
       ("P2", "Báo cáo lặp: lưu cấu hình, chạy một lệnh, tên file có ngày, kiểm, nhật ký", t_p2, False),
       ("P2C", "Chọn tệp nguồn mới nhất: giờ sửa, hoà thì theo tên tự nhiên, in lý do", t_p2c, False),
       ("P2D", "Đặt lịch: bản xem trước không tạo gì, cảnh báo thư mục tạm, nêu trình Python và LibreOffice", t_p2d, False),
       ("P2L", "Đặt lịch thật: tạo, kích chạy ngay, kiểm, gỡ sạch", None, True),
       ("P3", "Tám mẫu báo cáo: tạo, kiểm tĩnh, báo thiếu cột, ánh xạ cột", t_p3, False),
       ("P3T", "Tám mẫu báo cáo: tính lại bằng LibreOffice và đối chiếu số Python", t_p3t, False),
       ("L1", "Cơ bản: tạo bảng, nhóm, biểu đồ cột, qua kiểm", t_l1, False),
       ("L2", "Cơ bản: tra bảng giá VLOOKUP, biểu đồ tròn, qua kiểm", t_l2, False),
       ("H1", "Sạch: chạy mọi phép trên không để lại __pycache__ trong thư mục skill", t_h1, False)]


def main():
    ap = argparse.ArgumentParser(description="Bộ kiểm excel-workbooks")
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--lich-that", action="store_true", help="thử đặt lịch thật (tạo, kích chạy, gỡ) trên máy này")
    ap.add_argument("--thu-muc-thu", help="thư mục cha để đặt cấu hình và nhật ký của lịch thử (mặc định: thư mục nhà)")
    ap.add_argument("--chi-tiet", action="store_true", help="in thêm chi tiết của phép thử lịch")
    a = ap.parse_args()
    thu = Path(tempfile.mkdtemp(prefix="lamexcel_kiem_"))
    kq = []
    for ma, ten, ham, can_co in CAC:
        t0 = time.time()
        try:
            if ma == "P2L":
                if not a.lich_that:
                    raise BoQua("thiếu cờ --lich-that (bộ kiểm không tự tạo lịch thật trên máy bạn)")
                ly = t_p2l(thu, a.thu_muc_thu)
            else:
                ly = ham(thu)
            ket = "ĐẠT"
        except BoQua as e:
            ket, ly = "BỎ QUA", str(e)
        except Hong as e:
            ket, ly = "CHƯA ĐẠT", str(e)[:400]
        except Exception as e:  # noqa: BLE001
            ket, ly = "CHƯA ĐẠT", f"{type(e).__name__}: {e}"[:400]
        nhan = {"ĐẠT": "ĐẠT       ", "CHƯA ĐẠT": "CHƯA ĐẠT  ", "BỎ QUA": "BỎ QUA    "}[ket]
        dong = f"{nhan}{ma} {ten}" + (f": {ly}" if ly else "")
        print(dong)
        kq.append({"ma": ma, "ten": ten, "ket_qua": ket, "ly_do": ly, "he_dieu_hanh": HE, "giay": round(time.time() - t0, 1)})
    d = sum(1 for k in kq if k["ket_qua"] == "ĐẠT")
    h = sum(1 for k in kq if k["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for k in kq if k["ket_qua"] == "BỎ QUA")
    print(f"KẾT QUẢ: {d} ĐẠT, {h} CHƯA ĐẠT, {b} BỎ QUA")
    if a.chi_tiet:
        for ma, ds in CHI_TIET:
            for x in ds:
                print(f"  [{ma}] {x}")
    if a.json:
        for k in kq:
            for ma, ds in CHI_TIET:
                if k["ma"] == ma:
                    k["chi_tiet"] = ds
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False, indent=1)
    if a.giu:
        print("Giữ thư mục tạm:", thu)
    else:
        shutil.rmtree(thu, ignore_errors=True)
    sys.exit(0 if h == 0 else 1)


if __name__ == "__main__":
    main()
