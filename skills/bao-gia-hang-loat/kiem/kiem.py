# -*- coding: utf-8 -*-
"""Bộ kiểm của skill bao-gia-hang-loat. Chạy: python kiem/kiem.py   (Mac: python3)

Chạy THẬT từng tính năng trên dữ liệu trong vi-du/, ghi kết quả ra thư mục tạm, rồi mở kết quả ra kiểm nội dung.
Tùy chọn: --json <tệp> ghi kết quả từng mã; --giu giữ thư mục tạm; --soffice <đường dẫn> chỉ đường LibreOffice.
"""
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.dont_write_bytecode = True

import argparse
import csv
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
from email import policy
from email.parser import BytesParser
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SCRIPTS = GOC / "scripts"
VIDU = GOC / "vi-du"
MAU = GOC / "mau"
sys.path.insert(0, str(SCRIPTS))

from docx import Document  # noqa: E402

import _chung  # noqa: E402
import _mo_rong_chung as PC  # noqa: E402
import _mo_rong_pdf  # noqa: E402
from decimal import Decimal  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402

ENV = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
ENV["PYTHONIOENCODING"] = "utf-8"  # cố ý KHÔNG đặt -B và PYTHONDONTWRITEBYTECODE cho tiến trình con: mã phải tự không sinh __pycache__ (L3)
HE = {"win32": "Windows", "darwin": "Mac"}.get(sys.platform, platform.system())
TMP = None
ARGS = None
SOFFICE = None
BAN = str(VIDU / "nguoi-ban.json")
THU_MAU = str(VIDU / "thu-mau.txt")


class BoQua(Exception):
    pass


def lenh(script, *args, timeout=300):
    cmd = [sys.executable, str(SCRIPTS / script)] + [str(a) for a in args]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=ENV)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def bg(*args, timeout=300):
    return lenh("bao_gia_mo_rong.py", *args, timeout=timeout)


def kiem(ra):
    return lenh("kiem_tra_mo_rong.py", ra)


def cuoi(out):
    d = [x for x in out.strip().splitlines() if x.strip()]
    return d[-1] if d else ""


def can(dk, msg):
    if not dk:
        raise AssertionError(msg)


def chu(path):
    return _chung.toan_van(Document(str(path)))


def doc_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csv_hang(rows):
    return {r["ten_khach"]: r for r in rows}


def ban_hang(ra, *them, khach=None, hang=None, ngay="16/11/2026", mau="ban-hang"):
    return bg("--mau", mau, "--khach", khach or VIDU / mau / "khach.csv", "--hang", hang or VIDU / mau / "hang.csv",
              "--ban", BAN, "--ngay", ngay, "--ra", ra, *them)


def ghi_csv(path, tieu, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(tieu)
        w.writerows(rows)


def doc_bang_thang(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        r = list(csv.reader(f))
    return r[0], r[1:]


def khoa_thoi_gian(ds):
    return {Path(x).name: os.stat(x).st_mtime_ns for x in ds}


def cm_bang(doc):
    """Bề rộng vùng chữ (cm) và, với từng bảng: (tổng cột lưới, các tổng bề rộng ô theo hàng, căn lề)."""
    sec = doc.sections[0]
    vung = (sec.page_width - sec.left_margin - sec.right_margin) / 360000
    kq = []
    for t in doc.tables:
        lt = sum(int(g.get(_chung.qn("w:w"))) for g in t._tbl.tblGrid.findall(_chung.qn("w:gridCol"))) / 567
        hang = [sum(tc.width for tc in r._tr.tc_lst) / 360000 for r in t.rows]
        kq.append((lt, hang, t.alignment))
    return vung, kq


def kiem_bo_cuc(f, nhan):
    """Mọi bảng cùng lề (căn giữa) và cùng bề rộng bằng vùng chữ; khối ký không ngắt được và kéo theo dòng cuối."""
    d = Document(str(f))
    vung, bang = cm_bang(d)
    can(abs(vung - 17.0) < 0.05, f"{nhan}: vùng chữ {vung:.2f} cm, cần 17")
    for i, (lt, hang, can_le) in enumerate(bang):
        can(abs(lt - vung) < 0.05, f"{nhan}: bảng {i + 1} có tổng cột {lt:.2f} cm, vùng chữ {vung:.2f} cm")
        can(all(abs(h - vung) < 0.05 for h in hang), f"{nhan}: bảng {i + 1} có hàng rộng {[round(h, 2) for h in hang]} cm, cần {vung:.2f}")
        can(can_le == WD_TABLE_ALIGNMENT.CENTER, f"{nhan}: bảng {i + 1} không căn giữa (lệch lề so với bảng khác)")
    ky = d.tables[-1]
    can("ĐẠI DIỆN" in ky.rows[0].cells[0].text and len(ky.rows) == 1, f"{nhan}: bảng cuối phải là khối ký một hàng")
    trpr = ky.rows[0]._tr.trPr
    can(trpr is not None and trpr.find(_chung.qn("w:cantSplit")) is not None, f"{nhan}: hàng ký không có cantSplit (cho phép ngắt giữa khối ký)")
    for c in ky.rows[0].cells:
        can(all(p.paragraph_format.keep_with_next for p in c.paragraphs), f"{nhan}: đoạn trong khối ký thiếu keep_with_next")
    body = list(d.element.body)
    i = body.index(ky._tbl)
    from docx.text.paragraph import Paragraph
    sp = Paragraph(body[i - 1], d)
    ghi = Paragraph(body[i - 2], d)
    can(sp.paragraph_format.keep_with_next and ghi.paragraph_format.keep_with_next and ghi.text.strip(), f"{nhan}: đoạn trống và dòng điều kiện cuối chưa giữ với khối ký")
    return ghi.text.strip()


def pdf_trang(p):
    """Chữ từng trang PDF. Dùng pdftotext nếu có, không thì pypdf; không có cả hai thì trả None."""
    import unicodedata
    ex = shutil.which("pdftotext")
    if ex:
        r = subprocess.run([ex, "-enc", "UTF-8", str(p), "-"], capture_output=True, timeout=60)
        tx = r.stdout.decode("utf-8", "replace")
        ds = tx.split("\f")
        if ds and not ds[-1].strip():
            ds = ds[:-1]
        return [re.sub(r"\s+", " ", unicodedata.normalize("NFC", x)) for x in ds]
    try:
        from pypdf import PdfReader
    except Exception:
        return None
    return [re.sub(r"\s+", " ", unicodedata.normalize("NFC", pg.extract_text() or "")) for pg in PdfReader(str(p)).pages]


def kiem_khoi_ky_trong_pdf(pdf, cau_cuoi, nhan):
    tr = pdf_trang(pdf)
    can(tr is not None, "thiếu pdftotext và pypdf")
    vt = [i for i, t in enumerate(tr) if "XÁC NHẬN CỦA KHÁCH HÀNG" in t]
    can(len(vt) == 1, f"{nhan}: 'XÁC NHẬN CỦA KHÁCH HÀNG' nằm ở {len(vt)} trang")
    t = tr[vt[0]]
    can("ĐẠI DIỆN" in t, f"{nhan}: dòng ĐẠI DIỆN không cùng trang với XÁC NHẬN")
    sau = t[t.index("ĐẠI DIỆN"):]
    can("Nguyễn Văn Mẫu" in sau, f"{nhan}: tên người ký bên bán không cùng trang với dòng ĐẠI DIỆN (trang {vt[0] + 1}/{len(tr)})")
    can(sau.index("Nguyễn Văn Mẫu") > sau.index("XÁC NHẬN") - 200 and re.search(r"XÁC NHẬN CỦA KHÁCH HÀNG.*\S", sau), f"{nhan}: thiếu tên bên khách sau XÁC NHẬN")
    can(vt[0] == len(tr) - 1, f"{nhan}: khối ký không nằm ở trang cuối")
    k = re.sub(r"\s+", " ", cau_cuoi)[:40]
    can(k in t, f"{nhan}: dòng điều kiện cuối '{k}' không đi cùng khối ký (trang {vt[0] + 1}/{len(tr)})")
    return len(tr)


# ---------------------------------------------------------------- L1, L2: phần cơ bản (một mẫu, một mức VAT)
def test_l1():
    ra = TMP / "l1" / "bao-gia"
    code, out = lenh("tao_bao_gia.py", "--mau", VIDU / "mau-bao-gia.docx", "--khach", VIDU / "khach.csv", "--hang", VIDU / "hang.csv",
                     "--vat", "10", "--ngay", "16/11/2026", "--ra", ra)
    can(code == 0, "tao_bao_gia.py (cơ bản) lỗi: " + cuoi(out))
    code, out = lenh("kiem_tra.py", ra, "--khach", VIDU / "khach.csv", "--hang", VIDU / "hang.csv", "--vat", "10")
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra.py (cơ bản) không đạt: " + cuoi(out))
    t = chu(ra / "Báo giá - Công ty Ví Dụ A.docx")
    can("13.530.000" in t and "Mười ba triệu năm trăm ba mươi nghìn đồng chẵn" in t, "báo giá cơ bản sai số tiền")


def test_l2():
    ra = TMP / "l2" / "mo-rong"
    code, out = bg("--mau", VIDU / "mau-bao-gia.docx", "--khach", VIDU / "khach.csv", "--hang", VIDU / "hang.csv", "--vat", "10",
                   "--ngay", "16/11/2026", "--ra", ra)
    can(code == 0, "bao_gia_mo_rong.py với mẫu và dữ liệu cơ bản lỗi: " + cuoi(out))
    code, out = kiem(ra)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong không đạt trên mẫu cơ bản: " + cuoi(out))
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    tong = {r[h.index("ten_khach")]: r[h.index("tong_cong")] for r in rows}
    can(tong == {"Công ty Ví Dụ A": "13530000", "Cửa hàng Thử B": "3520000"}, f"số khác loại cơ bản: {tong}")


# ---------------------------------------------------------------- P1: 6 mẫu theo ngành
DAC_TRUNG = {
    "ban-hang": ["Điều kiện bán hàng", "Địa chỉ:", "Tên hàng"],
    "dich-vu": ["Phạm vi công việc", "Hình thức", "SL (giờ/gói)"],
    "thi-cong": ["A. VẬT TƯ", "B. NHÂN CÔNG", "Cộng A. Vật tư", "Cộng B. Nhân công", "Tạm ứng khi xác nhận", "Địa điểm thi công"],
    "in-an": ["Quy cách", "Ngày giao hàng dự kiến", "Tạm ứng khi xác nhận", "Điều kiện in ấn"],
    "phan-mem": ["Mã HM", "Người-ngày", "Mô tả phạm vi", "Dự án:", "Đợt 1 thanh toán khi"],
    "su-kien": ["Cách tính", "Bình quân mỗi người", "Số người dự kiến", "Theo đầu người", "Trọn gói"],
}


def tieu_de_bang(doc):
    return tuple(tuple(c.text.strip() for c in t.rows[0].cells) for t in doc.tables if len(t.columns) >= 6)


def test_p1():
    sys.path.insert(0, str(SCRIPTS))
    import _mo_rong_mau
    can(list(_mo_rong_mau.MAU) == ["ban-hang", "dich-vu", "thi-cong", "in-an", "phan-mem", "su-kien"], "không đúng 6 mẫu")
    # mẫu sinh bằng mã giống mẫu kèm sẵn
    moi = TMP / "p1" / "mau-moi"
    code, out = lenh("tao_mau_nganh.py", "--ra", moi)
    can(code == 0, "tao_mau_nganh.py lỗi: " + cuoi(out))
    sys.path.insert(0, str(SCRIPTS))
    import bao_gia_mo_rong as BG
    for k in _mo_rong_mau.MAU:
        can((MAU / f"{k}.docx").is_file() and (moi / f"{k}.docx").is_file(), f"thiếu tệp mẫu {k}")
        a, b = BG.Mau(MAU / f"{k}.docx"), BG.Mau(moi / f"{k}.docx")
        can(a.tat_ca == b.tat_ca and a.nhom == b.nhom, f"mẫu kèm sẵn {k} không khớp mẫu mã sinh ra")
    code, out = bg("--cac-mau")
    can(code == 0 and all(k in out for k in _mo_rong_mau.MAU), "--cac-mau không liệt kê đủ 6 mẫu")
    tieu = {}
    for m in _mo_rong_mau.MAU:
        ra = TMP / "p1" / m
        them = ["--bac-ck", VIDU / "bac-theo-tien.csv"] if m == "ban-hang" else []
        code, out = ban_hang(ra, *them, mau=m)
        can(code == 0, f"{m}: tạo lỗi: {cuoi(out)}")
        code, out = kiem(ra)
        can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), f"{m}: kiem_tra_mo_rong: {[x for x in out.splitlines() if 'LỖI' in x][:2]}")
        files = sorted(ra.glob("*.docx"))
        can(len(files) == 2 or (m == "ban-hang" and len(files) == 3), f"{m}: số file Word {len(files)}")
        d = Document(str(files[0]))
        t = chu(files[0])
        for x in DAC_TRUNG[m]:
            can(x in t, f"{m}: file Word thiếu mục '{x}'")
        tieu[m] = tieu_de_bang(d)
        kiem_bo_cuc(MAU / f"{m}.docx", f"mẫu {m}")
        kiem_bo_cuc(files[0], f"file ra {m}")
        can("{{" not in t, f"{m}: còn chỗ điền")
    can(len(set(tieu.values())) == 6, "có hai mẫu cùng cột bảng hàng")
    can(len(tieu["thi-cong"]) == 2 and all(len(v) == 1 for k, v in tieu.items() if k != "thi-cong"), "thi-cong phải có 2 bảng hàng, mẫu khác 1 bảng")
    ta = chu(next((TMP / "p1" / "in-an").glob("*Mây Trắng.docx")))
    tb = chu(next((TMP / "p1" / "in-an").glob("*Gió Mới.docx")))
    can("Ngày giao hàng dự kiến: 05/12/2026" in ta and "2026-12-05" not in ta and "Ngày giao hàng dự kiến: 08/12/2026" in tb, "ngày ở cột ngày_giao phải về một kiểu dd/mm/yyyy")
    ra = TMP / "p1" / "tc-50"
    code, out = ban_hang(ra, "--tam-ung", "50", mau="thi-cong")
    can(code == 0, "--tam-ung 50 lỗi: " + cuoi(out))
    code, out = kiem(ra)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong với --tam-ung 50: " + cuoi(out))
    can("(50% tổng cộng)" in chu(next(ra.glob("*Thử Nghiệm.docx"))), "tạm ứng 50% không hiện trong file")
    # sự kiện: mục theo đầu người tự nhân với số người
    t = chu(next((TMP / "p1" / "su-kien").glob("*Ánh Dương.docx")))
    can("28.000.000" in t, "su-kien: 80 người x 350.000 = 28.000.000 không có trong file")  # tiệc buffet
    can("Tổng cộng thanh toán" in t and "74.594.000" in t, "su-kien: tổng cộng sai")
    can("Ngày tổ chức: 26/12/2026" in t and "Số người dự kiến: 80" in t, "su-kien: ngày hoặc số người sai")


# ---------------------------------------------------------------- P2: chiết khấu bậc thang
def cac_ck(ra):
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    return {r[h.index("ten_khach")]: (int(r[h.index("chiet_khau")]), int(r[h.index("tong_cong")])) for r in rows}


def test_p2():
    ten = ["Công ty CP Thực phẩm Bình An", "Cửa hàng Tạp hoá Thử B", "Công ty TNHH Nội thất Hoa Mai"]
    ca = [
        ("tong-tien", "ca-don", VIDU / "bac-theo-tien.csv", [1048800, 0, 11144000]),
        ("tong-tien", "luy-tien", VIDU / "bac-theo-tien.csv", [448800, 0, 6544000]),
        ("so-luong", "ca-don", VIDU / "bac-theo-so-luong.csv", [1748000, 85120, 2786000]),
    ]
    for theo, kieu, bac, mong in ca:
        ra = TMP / "p2" / f"{theo}-{kieu}"
        code, out = ban_hang(ra, "--bac-ck", bac, "--ck-theo", theo, "--ck-kieu", kieu)
        can(code == 0, f"{theo}/{kieu}: tạo lỗi: {cuoi(out)}")
        got = cac_ck(ra)
        can([got[t][0] for t in ten] == mong, f"{theo}/{kieu}: chiết khấu {[got[t][0] for t in ten]}, cần {mong} (tính tay)")
        code, out = kiem(ra)
        can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), f"{theo}/{kieu}: kiem_tra_mo_rong: {cuoi(out)}")
        for t, m in zip(ten, mong):
            tx = chu(ra / f"Báo giá - {t}.docx")
            can(("Trừ chiết khấu" in tx) == (m > 0), f"{theo}/{kieu}: {t}: dòng chiết khấu hiện sai (chiết khấu {m})")
    # bảng bậc không có dòng 0,0: dưới bậc thấp nhất là 0%
    bac0 = TMP / "p2" / "bac-khong-co-0.csv"
    ghi_csv(bac0, ["tu", "phan_tram"], [["20000000", "3"], ["50000000", "5"], ["100000000", "8"]])
    for kieu, mong in (("ca-don", [1048800, 0, 11144000]), ("luy-tien", [448800, 0, 6544000])):
        ra = TMP / "p2" / f"khong0-{kieu}"
        code, out = ban_hang(ra, "--bac-ck", bac0, "--ck-kieu", kieu)
        can(code == 0, f"bậc không có dòng 0,0 ({kieu}): {cuoi(out)}")
        got = cac_ck(ra)
        can([got[t][0] for t in ten] == mong, f"bậc không có dòng 0,0 ({kieu}): chiết khấu {[got[t][0] for t in ten]}, cần {mong}")
        code, out = kiem(ra)
        can(code == 0, f"kiem_tra_mo_rong (bậc không có 0,0, {kieu}): {cuoi(out)}")
    # đổi bậc thì ra số khác
    can(cac_ck(TMP / "p2" / "tong-tien-ca-don") != cac_ck(TMP / "p2" / "tong-tien-luy-tien"), "hai kiểu chiết khấu ra cùng số")
    # không bảng bậc thì không chiết khấu
    ra = TMP / "p2" / "khong"
    code, out = ban_hang(ra)
    can(code == 0 and all(v[0] == 0 for v in cac_ck(ra).values()), "không có bảng bậc mà vẫn chiết khấu")
    # tính tay: phân bổ phần dư, nửa đồng làm tròn lên
    r = PC.tinh_bao_gia([{"so_luong": Decimal(1), "don_gia": Decimal(10), "thue": 0}], [(Decimal(0), Decimal(5))], "tong-tien", "ca-don")
    can(r["ck_tien"] == 1, f"chiết khấu 5% của 10 đồng (0,5) phải làm tròn lên 1: {r['ck_tien']}")
    can(PC.chia_phan_bo(100, [1, 1, 1]) == [34, 33, 33] and PC.chia_phan_bo(10, [7, 7, 6]) == [4, 3, 3], "chia chiết khấu cho dòng sai quy tắc phần dư lớn nhất")
    r = PC.tinh_bao_gia([{"so_luong": Decimal(1), "don_gia": Decimal(1000), "thue": 10}, {"so_luong": Decimal(1), "don_gia": Decimal(2000), "thue": 5}],
                        [(Decimal(0), Decimal(10))], "tong-tien", "ca-don")
    can(r["ck_dong"] == [100, 200] and r["tong_cong"] == 900 + 90 + 1800 + 90, f"chiết khấu chia vào dòng và thuế sau chiết khấu sai: {r}")
    # lỗi tham số
    code, out = ban_hang(TMP / "p2" / "loi1", "--bac-ck", VIDU / "bac-theo-so-luong.csv", "--ck-theo", "so-luong", "--ck-kieu", "luy-tien")
    can(code == 2 and "luy-tien" in out and not (TMP / "p2" / "loi1").exists(), "luy-tien với so-luong phải báo lỗi và chưa tạo gì")
    bac_xau = TMP / "p2" / "bac-xau.csv"
    ghi_csv(bac_xau, ["tu", "phan_tram"], [["0", "0"], ["100", "5"], ["100", "7"]])
    code, out = ban_hang(TMP / "p2" / "loi2", "--bac-ck", bac_xau)
    can(code == 2 and "cùng mức" in out, "bảng bậc trùng mức phải báo lỗi: " + cuoi(out))
    ghi_csv(bac_xau, ["tu", "phan_tram"], [["0", "0"], ["100", "150"]])
    code, out = ban_hang(TMP / "p2" / "loi3", "--bac-ck", bac_xau)
    can(code == 2 and "0 đến 100" in out, "phần trăm 150 phải báo lỗi: " + cuoi(out))


# ---------------------------------------------------------------- P3: VAT từng dòng, tiền do mã tính, máy kiểm tự tính lại
def test_p3():
    ra = TMP / "p3" / "vat"
    code, out = ban_hang(ra)
    can(code == 0, "tạo lỗi: " + cuoi(out))
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    d = {r[h.index("ten_khach")]: r for r in rows}
    # số tính tay: 5% 22.200.000=1.110.000; 8% 9.600.000=768.000; 10% 2.160.000=216.000; KCT 1.000.000
    c1 = d["Công ty CP Thực phẩm Bình An"]
    can(c1[h.index("tien_thue")] == "2094000" and c1[h.index("tong_cong")] == "37054000", f"C1 thuế/tổng sai: {c1[h.index('tien_thue')]}, {c1[h.index('tong_cong')]}")
    c3 = d["Công ty TNHH Nội thất Hoa Mai"]
    can(c3[h.index("tien_thue")] == "12855000" and c3[h.index("tong_cong")] == "152155000", "C3 thuế/tổng sai")
    t = chu(ra / "Báo giá - Công ty CP Thực phẩm Bình An.docx")
    for x in ("Thuế suất KCT: tiền hàng 1.000.000, thuế 0", "Thuế suất 5%: tiền hàng 22.200.000, thuế 1.110.000",
              "Thuế suất 8%: tiền hàng 9.600.000, thuế 768.000", "Thuế suất 10%: tiền hàng 2.160.000, thuế 216.000"):
        can(x in t, f"thiếu dòng chi tiết thuế: {x}")
    t3 = chu(ra / "Báo giá - Công ty TNHH Nội thất Hoa Mai.docx")
    can("Thuế suất 0%: tiền hàng 1.500.000, thuế 0" in t3, "mức 0% phải hiện riêng, khác KCT")
    can("Ba mươi bảy triệu không trăm năm mươi tư nghìn đồng chẵn" in t, "bằng chữ C1 sai")
    code, out = kiem(ra)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong: " + cuoi(out))
    # nửa đồng làm tròn lên, VAT theo từng mức
    r = PC.tinh_bao_gia([{"so_luong": Decimal(1), "don_gia": Decimal(10), "thue": 5}])
    can(r["tong_thue"] == 1 and r["tong_cong"] == 11, f"5% của 10 đồng (0,5) phải làm tròn lên 1: {r['tong_thue']}")
    r = PC.tinh_bao_gia([{"so_luong": Decimal("2.5"), "don_gia": Decimal("101"), "thue": 8}])
    can(r["thanh_tien"] == [253] and r["tong_thue"] == 20 and r["tong_cong"] == 273, f"2,5 x 101 = 252,5 -> 253; 8% = 20: {r}")
    r = PC.tinh_bao_gia([{"so_luong": Decimal(1), "don_gia": Decimal(1000), "thue": "KCT"}, {"so_luong": Decimal(1), "don_gia": Decimal(1000), "thue": 0}])
    can(r["tong_thue"] == 0 and [x[0] for x in r["thue"]] == ["KCT", 0], "KCT và 0% phải là hai mức riêng, thuế 0")
    # không dùng float trong phần tính tiền
    for f in ("_mo_rong_chung.py", "bao_gia_mo_rong.py"):
        can("float(" not in (SCRIPTS / f).read_text(encoding="utf-8"), f"{f} có dùng float(")
    # thuế mặc định --vat khi dòng không ghi thuế (dữ liệu cơ bản không có cột thuế)
    ra8 = TMP / "p3" / "mac-dinh"
    code, out = bg("--mau", VIDU / "mau-bao-gia.docx", "--khach", VIDU / "khach.csv", "--hang", VIDU / "hang.csv",
                   "--ngay", "16/11/2026", "--ra", ra8, "--vat", "8")
    can(code == 0, "--vat 8 lỗi: " + cuoi(out))
    h8, r8 = doc_bang_thang(ra8 / "bang-doi-chieu.csv")
    t8 = {r[h8.index("ten_khach")]: r[h8.index("tong_cong")] for r in r8}
    # 12.300.000 x 1,08 = 13.284.000; 3.200.000 x 1,08 = 3.456.000
    can(t8 == {"Công ty Ví Dụ A": "13284000", "Cửa hàng Thử B": "3456000"}, f"--vat 8 ra số sai: {t8}")
    code, out = kiem(ra8)
    can(code == 0, "kiem_tra_mo_rong với --vat 8: " + cuoi(out))
    code, out = bg("--mau", VIDU / "mau-bao-gia.docx", "--khach", VIDU / "khach.csv", "--hang", VIDU / "hang.csv", "--ngay", "16/11/2026",
                   "--ra", TMP / "p3" / "vat-xau", "--vat", "7")
    can(code == 2 and "--vat" in out, "--vat 7 phải báo lỗi: " + cuoi(out))
    # bắt lỗi: sửa trộm số trong file Word thì máy kiểm phải báo
    for ten, tim, thay in (("tong", "37.054.000", "37.054.100"), ("bang-chu", "Ba mươi bảy triệu", "Ba mươi tám triệu"),
                           ("thue", "Thuế suất 8%: tiền hàng 9.600.000, thuế 768.000", "Thuế suất 8%: tiền hàng 9.600.000, thuế 760.000")):
        sai = TMP / "p3" / f"sai-{ten}"
        shutil.copytree(ra, sai)
        f = sai / "Báo giá - Công ty CP Thực phẩm Bình An.docx"
        dd = Document(str(f))
        n = 0
        for p in _chung.moi_doan(dd):
            for tt in p.iter(_chung.qn("w:t")):
                if tt.text and tim in tt.text:
                    tt.text = tt.text.replace(tim, thay)
                    n += 1
        if n == 0:
            # chữ bị tách nhiều đoạn: ghép lại ở cấp đoạn
            for p in _chung.moi_doan(dd):
                ts = list(p.iter(_chung.qn("w:t")))
                if ts and tim in "".join(x.text or "" for x in ts):
                    ts[0].text = "".join(x.text or "" for x in ts).replace(tim, thay)
                    for x in ts[1:]:
                        x.text = ""
                    n += 1
        can(n > 0, f"phép thử phụ: không tìm thấy '{tim}' để sửa")
        dd.save(str(f))
        code, out = kiem(sai)
        can(code == 1 and "KET QUA: KHONG DAT" in out, f"sửa trộm '{ten}' mà máy kiểm vẫn cho đạt: {cuoi(out)}")


# ---------------------------------------------------------------- P4: PDF
def test_p4():
    # không có LibreOffice: nói rõ, Word vẫn ra, mã thoát 3 (chạy được cả khi máy không có LibreOffice)
    ra = TMP / "p4" / "khong-lo"
    code, out = ban_hang(ra, "--pdf", "--soffice", str(TMP / "p4" / "khong-co-soffice"))
    can(code == 3 and "CHƯA CÓ LIBREOFFICE" in out, f"thiếu LibreOffice phải báo rõ và mã thoát 3: mã {code}: {cuoi(out)}")
    can(len(list(ra.glob("*.docx"))) == 3 and not list(ra.glob("pdf/*.pdf")), "thiếu LibreOffice mà file Word không ra hoặc có PDF giả")
    if not SOFFICE:
        raise BoQua("thiếu LibreOffice (đã kiểm phần báo thiếu; phần xuất PDF cần LibreOffice)")
    mt = khoa_thoi_gian(ra.glob("*.docx"))
    # có LibreOffice: chỉ làm bù PDF, không làm lại Word
    code, out = ban_hang(ra, "--pdf", "--soffice", SOFFICE)
    can(code == 0, f"xuất PDF lỗi: {cuoi(out)} | {out[-300:]}")
    can(khoa_thoi_gian(ra.glob("*.docx")) == mt, "làm bù PDF mà file Word bị làm lại")
    pdfs = sorted(ra.glob("pdf/*.pdf"))
    can(len(pdfs) == 3, f"cần 3 PDF, có {len(pdfs)}")
    for p in pdfs:
        ok, n, ly = _mo_rong_pdf.kiem_pdf(p)
        can(ok and n >= 1, f"{p.name}: {ly}")
        can((ra / (p.stem + ".docx")).is_file(), f"{p.name}: không có file Word cùng tên")
    code, out = kiem(ra)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong: " + cuoi(out))
    can("PDF" in out, "máy kiểm không nhắc PDF")
    # tên có dấu và dấu cách đã đi qua: tên file PDF có dấu
    can(any("Thực phẩm" in p.name for p in pdfs), "tên file PDF mất dấu")


# ---------------------------------------------------------------- P5: thư nháp .eml
def doc_eml(f):
    with open(f, "rb") as fh:
        return BytesParser(policy=policy.default).parse(fh)


def test_p5():
    for f in ("_mo_rong_chung.py", "_mo_rong_eml.py", "bao_gia_mo_rong.py", "kiem_tra_mo_rong.py", "_mo_rong_pdf.py"):
        tx = (SCRIPTS / f).read_text(encoding="utf-8")
        can(not re.search(r"^\s*(import|from)\s+(smtplib|socket|urllib|http|ssl|requests|imaplib|poplib)", tx, re.M), f"{f} có mã mạng/gửi thư")
        can("smtplib" not in tx.replace("không dùng giao thức gửi nào", ""), f"{f} nhắc smtplib")
    ra = TMP / "p5" / "eml"
    code, out = ban_hang(ra, "--eml", "--thu-mau", THU_MAU, "--tu", "kinhdoanh@example.com")
    can(code == 0, "tạo thư nháp lỗi: " + cuoi(out))
    emls = sorted((ra / "eml").glob("*.eml"))
    can(len(emls) == 3, f"cần 3 thư nháp, có {len(emls)}")
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    kh = {r[h.index("ten_khach")]: r for r in rows}
    mail = {"Công ty CP Thực phẩm Bình An": ("binhan@example.com", "Bà Lê Thị Mẫu"), "Cửa hàng Tạp hoá Thử B": ("thub@example.com", "Ông Trần Văn Thử"),
            "Công ty TNHH Nội thất Hoa Mai": ("hoamai@example.com", "Bà Phạm Thị Hoa")}
    for ten, (den, nguoi) in mail.items():
        r = kh[ten]
        f = ra / r[h.index("tep_eml")]
        m = doc_eml(f)
        can([a.addr_spec for a in m["To"].addresses] == [den], f"{ten}: người nhận {m['To']}")
        tieu = str(m["Subject"])
        can(tieu == f"Báo giá {r[h.index('so_bao_gia')]} - {ten}", f"{ten}: tiêu đề '{tieu}'")
        can("Báo giá" in tieu, "tiêu đề mất dấu")
        can(str(m["X-Unsent"]) == "1", f"{ten}: thiếu X-Unsent: 1")
        can("kinhdoanh@example.com" in str(m["From"]), f"{ten}: thiếu From khi khai --tu")
        nd = m.get_body(preferencelist=("plain",)).get_content()
        can(nigh(nguoi, nd) and "Cảm ơn" in nd and f"{int(r[h.index('tong_cong')]):,}".replace(",", ".") in nd, f"{ten}: lời thư sai")
        can("{{" not in nd, f"{ten}: lời thư còn chỗ điền")
        att = list(m.iter_attachments())
        can(len(att) == 1 and att[0].get_filename() == f"Báo giá - {ten}.docx", f"{ten}: đính kèm {[a.get_filename() for a in att]}")
        # đính kèm mở được và đúng nội dung
        tam = TMP / "p5" / "dinh-kem.docx"
        tam.write_bytes(att[0].get_payload(decode=True))
        can(f"{int(r[h.index('tong_cong')]):,}".replace(",", ".") in chu(tam), f"{ten}: file Word đính kèm sai số tiền")
        can(r[h.index("tep_eml")].endswith(".eml"), "bảng đối chiếu thiếu tên thư nháp")
    # tệp .eml là thư nháp thật: dòng thô
    raw = emls[0].read_bytes()
    can(b"X-Unsent: 1" in raw and raw.count(b"\r\n") > 5, "thư nháp không có X-Unsent: 1 hoặc không xuống dòng kiểu thư")
    code, out = kiem(ra)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT") and "3 thư nháp" in out, "kiem_tra_mo_rong: " + cuoi(out))
    # chạy lại không đổi thì không làm lại thư
    mt = khoa_thoi_gian(ra.glob("eml/*.eml"))
    code, out = ban_hang(ra, "--eml", "--thu-mau", THU_MAU, "--tu", "kinhdoanh@example.com")
    can(code == 0 and khoa_thoi_gian(ra.glob("eml/*.eml")) == mt, "chạy lại không đổi mà thư nháp bị làm lại")
    ra4 = TMP / "p5" / "tieu-de"
    code, out = ban_hang(ra4, "--eml", "--tieu-de", "Gửi {{ten_khach}}: báo giá {{so_bao_gia}} ngày {{ngay}}", "--dinh-kem", "docx")
    can(code == 0, "--tieu-de lỗi: " + cuoi(out))
    m = doc_eml(next((ra4 / "eml").glob("*Bình An.eml")))
    can(str(m["Subject"]) == "Gửi Công ty CP Thực phẩm Bình An: báo giá BG-001 ngày 16/11/2026", f"tiêu đề tùy ý sai: {m['Subject']}")
    can("{{" not in m.get_body(preferencelist=("plain",)).get_content(), "lời thư mặc định còn chỗ điền")
    # From: không khai --tu thì lấy email và tên công ty bên bán; bên bán không có email thì không ghi From
    ra7 = TMP / "p5" / "from"
    code, out = ban_hang(ra7, "--eml")
    can(code == 0, "thư nháp không --tu lỗi: " + cuoi(out))
    for f in (ra7 / "eml").glob("*.eml"):
        m = doc_eml(f)
        ad = m["From"].addresses[0] if m["From"] else None
        can(ad is not None and ad.addr_spec == "kinhdoanh@example.com" and ad.display_name == "Công ty TNHH Giải pháp Sao Mai", f"{f.name}: From sai: {m['From']}")
    code, out = kiem(ra7)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong (From): " + cuoi(out))
    kl = TMP / "p5" / "khach-co-ban.csv"
    ghi_csv(kl, ["ten_khach", "nguoi_lien_he", "email"], [["Công ty Ví Dụ A", "Bà Nguyễn Thị Mẫu", "a@example.com"], ["Cửa hàng Thử B", "Ông Trần Văn Thử", "b@example.com"]])
    thu_don = TMP / "p5" / "thu-don.txt"
    thu_don.write_text("Kính gửi {{nguoi_lien_he}}, xin gửi báo giá {{so_bao_gia}}, tổng cộng {{tong_cong}} đồng.\n", encoding="utf-8")
    ra8 = TMP / "p5" / "khong-from"
    code, out = bg("--mau", VIDU / "mau-bao-gia.docx", "--khach", kl, "--hang", VIDU / "hang.csv", "--ngay", "16/11/2026", "--ra", ra8, "--eml", "--thu-mau", thu_don)
    can(code == 0, "thư nháp không có bên bán lỗi: " + cuoi(out))
    can(all(not doc_eml(f)["From"] for f in (ra8 / "eml").glob("*.eml")) and len(list((ra8 / "eml").glob("*.eml"))) == 2, "bên bán không có email thì thư không được có From")
    code, out = kiem(ra8)
    can(code == 0, "kiem_tra_mo_rong (không From): " + cuoi(out))
    # đính kèm PDF (cần LibreOffice)
    if SOFFICE:
        ra2 = TMP / "p5" / "eml-pdf"
        code, out = ban_hang(ra2, "--eml", "--pdf", "--soffice", SOFFICE, "--dinh-kem", "ca-hai")
        can(code == 0, "eml + pdf lỗi: " + cuoi(out))
        for f in (ra2 / "eml").glob("*.eml"):
            att = list(doc_eml(f).iter_attachments())
            ten_dk = sorted(a.get_filename() for a in att)
            can(len(att) == 2 and ten_dk[0].endswith(".docx") and ten_dk[1].endswith(".pdf"), f"{f.name}: đính kèm {ten_dk}")
            pdf = [a for a in att if a.get_filename().endswith(".pdf")][0].get_payload(decode=True)
            can(pdf.startswith(b"%PDF"), "PDF đính kèm không phải PDF")
        code, out = kiem(ra2)
        can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong (eml+pdf): " + cuoi(out))
    # đính kèm riêng PDF mà chưa có PDF thì báo, Word vẫn ra
    ra3 = TMP / "p5" / "eml-pdf-thieu"
    code, out = ban_hang(ra3, "--eml", "--dinh-kem", "pdf")
    can(code == 1 and "chưa có PDF" in out and len(list(ra3.glob("*.docx"))) == 3 and not list(ra3.glob("eml/*.eml")), "đính kèm pdf khi chưa có PDF phải báo lỗi rõ, Word vẫn ra")


def nigh(a, b):
    return a in b


# ---------------------------------------------------------------- P6: chạy lại chỉ khách lỗi hoặc mới
def test_p6():
    ra = TMP / "p6" / "ra"
    code, out = ban_hang(ra, "--eml", "--thu-mau", THU_MAU, khach=VIDU / "co-loi" / "khach.csv", hang=VIDU / "co-loi" / "hang.csv")
    can(code == 1, f"có dòng lỗi mà mã thoát {code}")
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    d = {r[h.index("ten_khach")]: r for r in rows}
    gc = h.index("ghi_chu")
    can(d["Cửa hàng Thử B"][h.index("trang_thai")] == "LỖI" and "'hai'" in d["Cửa hàng Thử B"][gc] and "dòng 4" in d["Cửa hàng Thử B"][gc], "khách B: lỗi phải nêu dòng và giá trị hai (số lượng viết bằng chữ)")
    can(d["Công ty TNHH Thử D"][h.index("trang_thai")] == "LỖI" and "'7'" in d["Công ty TNHH Thử D"][gc], "khách D: lỗi thuế 7")
    can(d["Công ty TNHH Thử E"][h.index("trang_thai")] == "LỖI" and "không có dòng hàng" in d["Công ty TNHH Thử E"][gc], "khách E: lỗi không có hàng")
    can(d["Công ty TNHH Thử F"][h.index("trang_thai")] == "XONG" and "chưa có thư nháp: thiếu email" in d["Công ty TNHH Thử F"][gc]
        and (ra / d["Công ty TNHH Thử F"][h.index("tep_word")]).is_file(), "khách F thiếu email: phải XONG kèm ghi chú chưa có thư nháp")
    can(d["Công ty Lạ Z"][h.index("trang_thai")] == "LỖI", "dòng hàng của khách lạ phải báo lỗi")
    for t in ("Công ty TNHH Thử A", "Công ty CP Thử C"):
        can(d[t][h.index("trang_thai")] == "XONG" and (ra / d[t][h.index("tep_word")]).is_file(), f"{t}: khách tốt phải ra file dù khách khác lỗi")
    can(not (ra / "Báo giá - Cửa hàng Thử B.docx").exists(), "khách lỗi mà vẫn có file Word")
    code, out = kiem(ra)
    can(code == 1 and "KET QUA: KHONG DAT" in out, "máy kiểm phải KHONG DAT khi còn khách lỗi: " + cuoi(out))
    a1 = khoa_thoi_gian([ra / "Báo giá - Công ty TNHH Thử A.docx", *(ra / "eml").glob("*Thử A.eml")])
    time.sleep(1.1)
    # lần 2: dữ liệu đã sửa
    code, out = ban_hang(ra, "--eml", "--thu-mau", THU_MAU, khach=VIDU / "co-loi-da-sua" / "khach.csv", hang=VIDU / "co-loi-da-sua" / "hang.csv")
    can(code == 0, f"sau khi sửa dữ liệu mà mã thoát {code}: {cuoi(out)}")
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    d = {r[h.index("ten_khach")]: r for r in rows}
    ha = h.index("hanh_dong")
    can(d["Công ty TNHH Thử A"][ha].startswith("BỎ QUA"), "khách A đã xong, dữ liệu không đổi phải bị bỏ qua: " + d["Công ty TNHH Thử A"][ha])
    can(khoa_thoi_gian([ra / "Báo giá - Công ty TNHH Thử A.docx", *(ra / "eml").glob("*Thử A.eml")]) == a1, "khách A bị làm lại dù không đổi")
    can("dữ liệu đổi" in d["Công ty CP Thử C"][ha] and "lần trước lỗi" not in d["Công ty CP Thử C"][ha], "khách C đổi số lượng phải 'LÀM LẠI (dữ liệu đổi)': " + d["Công ty CP Thử C"][ha])
    for t in ("Cửa hàng Thử B", "Công ty TNHH Thử D", "Công ty TNHH Thử E"):
        can("lần trước lỗi" in d[t][ha] and d[t][h.index("trang_thai")] == "XONG", f"{t}: khách lỗi đã sửa phải làm lại: {d[t][ha]}")
    can(d["Công ty TNHH Thử F"][ha] == "BỔ SUNG (thư nháp)" and d["Công ty TNHH Thử F"][h.index("trang_thai")] == "XONG",
        "khách F điền email: chỉ được làm bù thư nháp, không làm lại Word: " + d["Công ty TNHH Thử F"][ha])
    can(d["Công ty TNHH Thử G"][ha] == "MỚI", "khách G là khách mới")
    can(d["Công ty TNHH Thử A"][h.index("so_bao_gia")] == "BG-001" and d["Công ty TNHH Thử G"][h.index("so_bao_gia")] == "BG-007",
        "số báo giá phải ổn định: A giữ BG-001, G mới là BG-007")
    can(len(list((ra / "eml").glob("*.eml"))) == 7, "cần đủ 7 thư nháp sau khi sửa")
    code, out = kiem(ra)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong sau khi sửa: " + cuoi(out))
    # lần 3: không đổi gì thì không làm gì
    mt = khoa_thoi_gian([*ra.glob("*.docx"), *(ra / "eml").glob("*.eml")])
    time.sleep(1.1)
    code, out = ban_hang(ra, "--eml", "--thu-mau", THU_MAU, khach=VIDU / "co-loi-da-sua" / "khach.csv", hang=VIDU / "co-loi-da-sua" / "hang.csv")
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    can(code == 0 and all(r[h.index("hanh_dong")].startswith("BỎ QUA") for r in rows), "chạy lần 3 không đổi mà vẫn làm lại")
    can(khoa_thoi_gian([*ra.glob("*.docx"), *(ra / "eml").glob("*.eml")]) == mt, "chạy lần 3 không đổi mà file bị ghi lại")
    # đổi ngày báo giá thì làm lại và nói rõ
    code, out = ban_hang(ra, "--eml", "--thu-mau", THU_MAU, khach=VIDU / "co-loi-da-sua" / "khach.csv", hang=VIDU / "co-loi-da-sua" / "hang.csv", ngay="20/11/2026")
    can(code == 0 and "ngày báo giá đổi" in out and "20/11/2026" in chu(ra / "Báo giá - Công ty TNHH Thử A.docx"), "đổi --ngay phải làm lại và nói rõ")
    # khách đổi một giá: chỉ khách đó làm lại
    kh2 = TMP / "p6" / "hang-doi.csv"
    rows_h = list(csv.reader(open(VIDU / "co-loi-da-sua" / "hang.csv", encoding="utf-8-sig", newline="")))
    for r in rows_h:
        if r[0] == "Công ty TNHH Thử G":
            r[4] = "50000"
    ghi_csv(kh2, rows_h[0], rows_h[1:])
    code, out = ban_hang(ra, "--eml", "--thu-mau", THU_MAU, khach=VIDU / "co-loi-da-sua" / "khach.csv", hang=kh2, ngay="20/11/2026")
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    d = {r[h.index("ten_khach")]: r for r in rows}
    can(d["Công ty TNHH Thử G"][h.index("hanh_dong")] == "LÀM LẠI (dữ liệu đổi)" and sum(1 for r in rows if r[h.index("hanh_dong")].startswith("BỎ QUA")) == 6, "đổi giá G: chỉ G làm lại, 6 khách còn lại bỏ qua")
    can(d["Công ty TNHH Thử G"][h.index("tong_cong")] == "550000", "G: tổng mới phải là 550.000 (10 x 50.000 + 10%)")
    code, out = kiem(ra)
    can(code == 0, "kiem_tra_mo_rong sau khi đổi giá: " + cuoi(out))
    # khách bị bỏ khỏi danh sách: giữ file cũ, nói rõ
    k3 = TMP / "p6" / "khach-bot.csv"
    rr = list(csv.reader(open(VIDU / "co-loi-da-sua" / "khach.csv", encoding="utf-8-sig", newline="")))
    ghi_csv(k3, rr[0], [r for r in rr[1:] if r[0] != "Công ty TNHH Thử G"])
    h2 = TMP / "p6" / "hang-bot.csv"
    ghi_csv(h2, rows_h[0], [r for r in rows_h[1:] if r[0] != "Công ty TNHH Thử G"])
    code, out = ban_hang(ra, khach=k3, hang=h2, ngay="20/11/2026")
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    d = {r[h.index("ten_khach")]: r for r in rows}
    can(code == 0 and d["Công ty TNHH Thử G"][h.index("trang_thai")] == "KHÔNG CÒN TRONG DANH SÁCH" and (ra / "Báo giá - Công ty TNHH Thử G.docx").is_file(), "khách bị bỏ khỏi danh sách phải được ghi rõ và giữ file cũ")
    # ép làm lại tất cả
    code, out = ban_hang(ra, "--lam-lai-tat-ca", khach=k3, hang=h2, ngay="20/11/2026")
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    can(code == 0 and sum(1 for r in rows if r[h.index("hanh_dong")].startswith("LÀM LẠI (ép")) == 6, "--lam-lai-tat-ca phải làm lại cả 6 khách")


# ---------------------------------------------------------------- P7: cột tên tự nhiên, cột lạ thì dừng
def test_p7():
    kh, hg = VIDU / "ten-tu-nhien" / "khach.csv", VIDU / "ten-tu-nhien" / "hang.csv"
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", hg, "--ban", BAN, "--xem-cot")
    can(code == 0 and all(x in out for x in ("'SL' -> so_luong", "'ĐG' -> don_gia", "'Người nhận' -> nguoi_lien_he", "'VAT' -> thue_suat", "'Hàng hóa' -> ten_hang")), "--xem-cot không cho xem cột đã hiểu: " + out[:300])
    ra = TMP / "p7" / "tn"
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", hg, "--ban", BAN, "--ngay", "16/11/2026", "--ra", ra)
    can(code == 0, "chạy với tên cột tự nhiên lỗi: " + cuoi(out))
    h, rows = doc_bang_thang(ra / "bang-doi-chieu.csv")
    d = {r[h.index("ten_khach")]: r[h.index("tong_cong")] for r in rows}
    # tính tay: 11.550.000 (10%) + 531.250 (8%) + 1.800.000 (KCT) -> thuế 1.155.000 + 42.500 -> 15.078.750; D: 570.000 KCT + 1.060.000 (10%) -> 1.736.000
    can(d == {"Công ty TNHH Thương mại Hướng Dương": "15078750", "Cửa hàng Văn phòng phẩm Thử D": "1736000"}, f"số sai: {d}")
    code, out = kiem(ra)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong: " + cuoi(out))
    # cột lạ: dừng, chưa tạo gì, nói cách xử lý
    h2, r2 = doc_bang_thang(hg)
    la = TMP / "p7" / "hang-la.csv"
    ghi_csv(la, h2 + ["Mã nội bộ"], [r + ["X1"] for r in r2])
    ra2 = TMP / "p7" / "la"
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", la, "--ban", BAN, "--ra", ra2)
    can(code == 2 and "Mã nội bộ" in out and "--anh-xa" in out and "--bo-cot" in out and not ra2.exists(), "cột lạ phải dừng, nêu tên cột và cách xử lý, chưa tạo gì: " + out[:200])
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", la, "--ban", BAN, "--ra", ra2, "--ngay", "16/11/2026", "--bo-cot", "Mã nội bộ")
    can(code == 0, "--bo-cot không giúp qua cột lạ: " + cuoi(out))
    # báo máy cột đó là gì
    sl = TMP / "p7" / "hang-ten-khac.csv"
    ghi_csv(sl, [x if x != "SL" else "Số lượng đặt" for x in h2], r2)
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", sl, "--ban", BAN, "--ra", TMP / "p7" / "x1")
    can(code == 2 and "Số lượng đặt" in out, "tên cột lạ phải dừng")
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", sl, "--ban", BAN, "--ra", TMP / "p7" / "x2", "--ngay", "16/11/2026", "--anh-xa", "Số lượng đặt=so_luong")
    can(code == 0, "--anh-xa không giúp: " + cuoi(out))
    # thiếu cột: dừng và nói tên cột
    thieu = TMP / "p7" / "hang-thieu.csv"
    i = h2.index("ĐG")
    ghi_csv(thieu, [x for j, x in enumerate(h2) if j != i], [[x for j, x in enumerate(r) if j != i] for r in r2])
    ra3 = TMP / "p7" / "thieu"
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", thieu, "--ban", BAN, "--ra", ra3)
    can(code == 2 and "thiếu cột" in out and "don_gia" in out and not ra3.exists(), "thiếu cột đơn giá phải dừng và nêu rõ: " + out[:200])
    # hai cột cùng một trường
    trung = TMP / "p7" / "hang-trung.csv"
    ghi_csv(trung, h2 + ["Số lượng"], [r + ["1"] for r in r2])
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", trung, "--ban", BAN, "--ra", TMP / "p7" / "x3")
    can(code == 2 and "đều là 'so_luong'" in out, "hai cột cùng trường phải dừng: " + out[:200])
    # thiếu thông tin người bán
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", hg, "--ra", TMP / "p7" / "x4")
    can(code == 2 and "người bán" in out, "thiếu thông tin người bán phải dừng")
    # không có file hàng riêng: mỗi dòng file khách là một dòng hàng
    mot = TMP / "p7" / "mot-file.csv"
    ghi_csv(mot, ["Tên khách", "Người nhận", "Địa chỉ", "Hàng hóa", "ĐVT", "SL", "ĐG", "VAT"],
            [["Công ty TNHH Một Dòng", "Bà Hứa Thị Mẫu", "Số 1 đường Thử", "Bàn họp", "cái", "3", "2.100.000", "10%"],
             ["Cửa hàng Một Dòng 2", "Ông Sử Văn Thử", "Số 2 đường Thử", "Ghế họp", "cái", "10", "650.000", "KCT"]])
    ra5 = TMP / "p7" / "mot"
    code, out = bg("--mau", "ban-hang", "--khach", mot, "--ban", BAN, "--ra", ra5, "--ngay", "16/11/2026")
    can(code == 0, "không có file hàng riêng mà lỗi: " + cuoi(out))
    h5, r5 = doc_bang_thang(ra5 / "bang-doi-chieu.csv")
    can({r[h5.index("tong_cong")] for r in r5} == {"6930000", "6500000"}, "tổng một-file sai")
    code, out = kiem(ra5)
    can(code == 0, "kiem_tra_mo_rong (một file): " + cuoi(out))
    # cột khoá, tiền tố số, hạn hiệu lực, kiểu tên file
    kk = TMP / "p7" / "khach-khoa.csv"
    hh = TMP / "p7" / "hang-khoa.csv"
    ghi_csv(kk, ["Mã KH", "Tên khách", "Người nhận", "Địa chỉ"], [["KH01", "Công ty TNHH Khoá A", "Bà Lục Thị Mẫu", "Số 3 đường Thử"], ["KH02", "Công ty TNHH Khoá B", "Ông Mạc Văn Thử", "Số 4 đường Thử"]])
    ghi_csv(hh, ["Mã KH", "Hàng hóa", "ĐVT", "SL", "ĐG"], [["KH01", "Kệ tài liệu", "cái", "2", "1.000.000"], ["KH02", "Tủ locker", "cái", "1", "3.000.000"]])
    ra6 = TMP / "p7" / "khoa"
    tuy = ["--cot-khoa", "Mã KH", "--tien-to-so", "BGP-", "--han-hieu-luc", "30", "--mau-ten", "Báo giá số {ten}"]
    code, out = bg("--mau", "ban-hang", "--khach", kk, "--hang", hh, "--ban", BAN, "--ra", ra6, "--ngay", "16/11/2026", *tuy)
    can(code == 0, "--cot-khoa lỗi: " + cuoi(out))
    fa = ra6 / "Báo giá số Công ty TNHH Khoá A.docx"
    can(fa.is_file() and "BGP-001" in chu(fa) and "16/12/2026" in chu(fa), "tên file, tiền tố số báo giá hoặc hạn hiệu lực sai")
    ghi_csv(kk, ["Mã KH", "Tên khách", "Người nhận", "Địa chỉ"], [["KH01", "Công ty TNHH Khoá A Đổi Tên", "Bà Lục Thị Mẫu", "Số 3 đường Thử"], ["KH02", "Công ty TNHH Khoá B", "Ông Mạc Văn Thử", "Số 4 đường Thử"]])
    code, out = bg("--mau", "ban-hang", "--khach", kk, "--hang", hh, "--ban", BAN, "--ra", ra6, "--ngay", "16/11/2026", *tuy)
    h6, r6 = doc_bang_thang(ra6 / "bang-doi-chieu.csv")
    d6 = {r[h6.index("so_bao_gia")]: r for r in r6}
    can(code == 0 and sorted(d6) == ["BGP-001", "BGP-002"] and d6["BGP-001"][h6.index("hanh_dong")].startswith("LÀM LẠI (dữ liệu đổi)")
        and d6["BGP-002"][h6.index("hanh_dong")].startswith("BỎ QUA"), "đổi tên khách khi có cột khoá phải giữ số báo giá và làm lại đúng khách đó")
    code, out = kiem(ra6)
    can(code == 0, "kiem_tra_mo_rong (cột khoá): " + cuoi(out))
    # đọc .xlsx
    try:
        from openpyxl import Workbook
    except ImportError:
        raise BoQua("thiếu openpyxl nên chưa thử đọc .xlsx (phần còn lại của P7 đã đạt)")
    wb = Workbook()
    ws = wb.active
    for r in [h2] + r2:
        ws.append(r)
    wx = TMP / "p7" / "hang.xlsx"
    wb.save(str(wx))
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", wx, "--ban", BAN, "--ra", TMP / "p7" / "xl", "--ngay", "16/11/2026")
    can(code == 0, "đọc .xlsx lỗi: " + cuoi(out))
    code, out = kiem(TMP / "p7" / "xl")
    can(code == 0, "kiem_tra_mo_rong (xlsx): " + cuoi(out))


# ---------------------------------------------------------------- P8: khối ký trọn một trang trong PDF
def test_p8():
    if not SOFFICE:
        raise BoQua("thiếu LibreOffice nên chưa kiểm khối ký trên PDF (phần cấu trúc trong docx đã kiểm ở P1)")
    if not shutil.which("pdftotext") and not _co_pypdf():
        raise BoQua("thiếu pdftotext và pypdf nên chưa kiểm chữ theo trang PDF (phần cấu trúc trong docx đã kiểm ở P1)")
    # sáu mẫu với dữ liệu ví dụ
    for m in ("ban-hang", "dich-vu", "thi-cong", "in-an", "phan-mem", "su-kien"):
        ra = TMP / "p8" / m
        them = ["--bac-ck", VIDU / "bac-theo-tien.csv"] if m in ("ban-hang", "thi-cong") else []
        code, out = ban_hang(ra, "--pdf", "--soffice", SOFFICE, *them, mau=m)
        can(code == 0, f"{m}: tạo/xuất PDF lỗi: {cuoi(out)}")
        cau = kiem_bo_cuc(next(iter(sorted(ra.glob("*.docx")))), m)
        for pdf in sorted(ra.glob("pdf/*.pdf")):
            kiem_khoi_ky_trong_pdf(pdf, cau, f"{m}/{pdf.stem[-20:]}")
    # nhiều độ dài khác nhau để khối ký rơi vào mọi chỗ gần cuối trang
    k = TMP / "p8" / "khach-dai.csv"
    h = TMP / "p8" / "hang-dai.csv"
    ds = list(range(6, 40, 2))
    ghi_csv(k, ["ten_khach", "nguoi_lien_he", "email", "dia_chi"], [[f"Công ty Dài {n:02d}", "Bà Thử", f"d{n}@example.com", "Số 1 đường Thử"] for n in ds])
    ghi_csv(h, ["ten_khach", "ten_hang", "dvt", "so_luong", "don_gia", "thue_suat"],
            [[f"Công ty Dài {n:02d}", f"Mặt hàng số {i}", "cái", str(i), "10000", "10"] for n in ds for i in range(1, n + 1)])
    ra = TMP / "p8" / "dai"
    code, out = ban_hang(ra, "--pdf", "--soffice", SOFFICE, khach=k, hang=h)
    can(code == 0, "dữ liệu dài: " + cuoi(out))
    cau = kiem_bo_cuc(next(iter(sorted(ra.glob("*.docx")))), "ban-hang")
    so_trang = set()
    for pdf in sorted(ra.glob("pdf/*.pdf")):
        so_trang.add(kiem_khoi_ky_trong_pdf(pdf, cau, pdf.stem[-14:]))
    can(len(so_trang) >= 2, f"dữ liệu dài chưa tạo ra file nhiều trang (số trang {sorted(so_trang)}): phép thử không có tác dụng")


def _co_pypdf():
    try:
        import pypdf  # noqa: F401
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- P9: thiếu email chỉ là cảnh báo của thư nháp
def test_p9():
    rows = list(csv.reader(open(VIDU / "ban-hang" / "khach.csv", encoding="utf-8-sig", newline="")))
    tieu, ds = rows[0], rows[1:]
    ie = tieu.index("email")
    ten = "Cửa hàng Tạp hoá Thử B"
    k = TMP / "p9" / "khach.csv"
    ds2 = [list(r) for r in ds]
    for r in ds2:
        if r[0] == ten:
            r[ie] = ""
    ghi_csv(k, tieu, ds2)
    ra = TMP / "p9" / "ra"
    pdf = ["--pdf", "--soffice", SOFFICE] if SOFFICE else []
    code, out = ban_hang(ra, "--eml", *pdf, khach=k)
    can(code == 0, f"khách thiếu email mà mã thoát {code} (phải 0 vì chỉ là cảnh báo): {cuoi(out)}")
    can("CẢNH BÁO" in out and ten in out.split("CẢNH BÁO")[1] and "thiếu email" in out, "tóm tắt cuối phải nêu khách thiếu thư nháp vì thiếu email")
    h, rows_ = doc_bang_thang(ra / "bang-doi-chieu.csv")
    d = {r[h.index("ten_khach")]: r for r in rows_}
    can(d[ten][h.index("trang_thai")] == "XONG" and "chưa có thư nháp: thiếu email" in d[ten][h.index("ghi_chu")] and d[ten][h.index("tep_eml")] == "", "bảng đối chiếu: khách thiếu email phải XONG kèm ghi chú")
    can((ra / d[ten][h.index("tep_word")]).is_file() and (not SOFFICE or (ra / d[ten][h.index("tep_pdf")]).is_file()), "khách thiếu email vẫn phải có Word (và PDF)")
    can(len(list((ra / "eml").glob("*.eml"))) == 2, "chỉ 2 khách có email được có thư nháp")
    code, out = kiem(ra)
    can(code == 0 and "KET QUA: DAT - còn 1 cảnh báo" in out and ten in out, "máy kiểm phải DAT kèm cảnh báo và nêu tên khách: " + cuoi(out))
    # chạy lại không đổi: không làm gì, không in LÀM LẠI
    mt = khoa_thoi_gian([*ra.glob("*.docx"), *ra.glob("pdf/*.pdf"), *(ra / "eml").glob("*.eml")])
    time.sleep(1.1)
    code, out = ban_hang(ra, "--eml", *pdf, khach=k)
    can(code == 0 and "LÀM LẠI" not in out and "CẢNH BÁO" in out, "chạy lại không đổi: không được in LÀM LẠI, vẫn nhắc cảnh báo")
    can(khoa_thoi_gian([*ra.glob("*.docx"), *ra.glob("pdf/*.pdf"), *(ra / "eml").glob("*.eml")]) == mt, "chạy lại không đổi mà ghi lại file")
    # điền email: chỉ làm bù thư nháp
    ghi_csv(k, tieu, ds)
    code, out = ban_hang(ra, "--eml", *pdf, khach=k)
    h, rows_ = doc_bang_thang(ra / "bang-doi-chieu.csv")
    d = {r[h.index("ten_khach")]: r for r in rows_}
    can(code == 0 and "LÀM LẠI" not in out and d[ten][h.index("hanh_dong")] == "BỔ SUNG (thư nháp)", f"điền email xong: phải chỉ BỔ SUNG (thư nháp): {d[ten][h.index('hanh_dong')]}")
    mt2 = khoa_thoi_gian([*ra.glob("*.docx"), *ra.glob("pdf/*.pdf"), *(ra / "eml").glob("*.eml")])
    can({k_: v for k_, v in mt2.items() if k_ in mt and not k_.endswith(".eml")} == {k_: v for k_, v in mt.items() if not k_.endswith(".eml")}, "điền email xong mà Word/PDF bị ghi lại")
    can(len(list((ra / "eml").glob("*.eml"))) == 3 and "CẢNH BÁO" not in out, "điền email xong phải đủ 3 thư nháp, hết cảnh báo")
    code, out = kiem(ra)
    can(code == 0 and cuoi(out) == "KET QUA: DAT", "máy kiểm sau khi điền email phải DAT sạch: " + cuoi(out))
    # email sai định dạng vẫn là lỗi
    ds3 = [list(r) for r in ds]
    for r in ds3:
        if r[0] == ten:
            r[ie] = "khong-phai-email"
    ghi_csv(k, tieu, ds3)
    code, out = ban_hang(ra, "--eml", *pdf, khach=k)
    can(code == 1 and "sai định dạng" in out, "email sai định dạng vẫn phải là lỗi: " + cuoi(out))


# ---------------------------------------------------------------- P10: nhớ tuỳ chọn lần trước
def test_p10():
    ra = TMP / "p10" / "ra"
    kh, hg, bac = VIDU / "ban-hang" / "khach.csv", VIDU / "ban-hang" / "hang.csv", VIDU / "bac-theo-so-luong.csv"
    them = ["--bac-ck", bac, "--ck-theo", "so-luong", "--eml", "--thu-mau", THU_MAU]
    if SOFFICE:
        them += ["--pdf", "--soffice", SOFFICE]
    code, out = ban_hang(ra, *them)
    can(code == 0, "lần đầu lỗi: " + cuoi(out))
    ds = [x for x in out.splitlines() if x.startswith("Lệnh chạy lại")]
    can(len(ds) == 1, "thiếu dòng 'Lệnh chạy lại:'")
    cmd = ds[0].split(": ", 1)[1]
    for x in (f'"{Path(kh).resolve()}"', f'"{Path(hg).resolve()}"', f'"{Path(bac).resolve()}"', '--ngay "16/11/2026"', '--ck-theo "so-luong"', "--eml", '--mau "ban-hang"'):
        can(x in cmd, f"lệnh chạy lại thiếu {x}")
    if SOFFICE:
        can("--pdf" in cmd, "lệnh chạy lại thiếu --pdf")
    so = json.loads((ra / "so-trang-thai.json").read_text(encoding="utf-8"))["cau_hinh"]
    can(so["ngay"] == "16/11/2026" and so["pdf"] == bool(SOFFICE) and so["eml"] is True and so["ck_theo"] == "so-luong" and so["mau"] == "ban-hang"
        and Path(so["bac_ck"]).name == "bac-theo-so-luong.csv", f"sổ không lưu đủ tuỳ chọn: {so}")
    # chạy đúng lệnh đã in
    mt = khoa_thoi_gian([*ra.glob("*.docx"), *(ra / "eml").glob("*.eml")])
    time.sleep(1.1)
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env=ENV)
    can(r.returncode == 0 and "BỎ QUA" in r.stdout and "LÀM LẠI" not in r.stdout, "chạy đúng lệnh đã in phải bỏ qua mọi khách: " + (r.stdout or r.stderr)[-200:])
    # cờ --nhu-lan-truoc chỉ cần --ra
    code, out = bg("--nhu-lan-truoc", "--ra", ra)
    can(code == 0 and out.count("[BỎ QUA") == 3 and "LÀM LẠI" not in out and "TUỲ CHỌN KHÁC" not in out, "--nhu-lan-truoc phải nạp lại đúng và bỏ qua cả 3 khách: " + out[-300:])
    can(khoa_thoi_gian([*ra.glob("*.docx"), *(ra / "eml").glob("*.eml")]) == mt, "--nhu-lan-truoc mà file bị ghi lại")
    # quên --ngay (chạy kiểu cũ): in rõ khác chỗ nào, nhưng không làm lại ai
    code, out = bg("--mau", "ban-hang", "--khach", kh, "--hang", hg, "--ban", BAN, "--bac-ck", bac, "--ck-theo", "so-luong", "--ra", ra, "--eml", "--thu-mau", THU_MAU)
    can("TUỲ CHỌN KHÁC" in out and "--ngay" in out.split("TUỲ CHỌN KHÁC")[1].split("Mẫu:")[0], "chạy lại thiếu --ngay phải in khác chỗ nào: " + out[:400])
    # đổi một tuỳ chọn trên nền --nhu-lan-truoc: in khác, làm lại đúng việc
    code, out = bg("--nhu-lan-truoc", "--ra", ra, "--ngay", "20/11/2026")
    can(code == 0 and "TUỲ CHỌN KHÁC" in out and "--ngay: lần trước" in out and "lần này 20/11/2026" in out and "ngày báo giá đổi" in out, "đổi --ngay trên --nhu-lan-truoc phải in khác chỗ nào: " + out[:500])
    # thiếu --ra hoặc thư mục chưa chạy
    code, out = bg("--nhu-lan-truoc")
    can(code == 2 and "--ra" in out, "--nhu-lan-truoc không kèm --ra phải báo lỗi")
    code, out = bg("--nhu-lan-truoc", "--ra", TMP / "p10" / "chua-chay")
    can(code == 2 and "chưa chạy lần nào" in out, "--nhu-lan-truoc ở thư mục chưa chạy phải báo lỗi: " + cuoi(out))
    code, out = kiem(ra)
    can(code == 0, "kiem_tra_mo_rong sau --nhu-lan-truoc: " + cuoi(out))


# ---------------------------------------------------------------- P11: điều khoản của mẫu: xem, đổi bằng bản chép
def test_p11():
    code, out = bg("--xem-dieu-khoan", "--mau", "ban-hang")
    can(code == 0 and "Thanh toán bằng chuyển khoản trong 7 ngày kể từ ngày nhận hàng" in out and "Điều kiện bán hàng" in out, "--xem-dieu-khoan không in điều khoản của mẫu: " + out[:200])
    for m in ("dich-vu", "thi-cong", "in-an", "phan-mem", "su-kien"):
        code, out = bg("--xem-dieu-khoan", "--mau", m)
        can(code == 0 and "  1. " in out and "  4. " in out and "--mau" in out, f"{m}: --xem-dieu-khoan thiếu điều khoản")
    ban_chep = TMP / "p11" / "mau-cua-toi.docx"
    ban_chep.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(MAU / "ban-hang.docx", ban_chep)
    d = Document(str(ban_chep))
    n = 0
    for p in d.paragraphs:
        for run in p.runs:
            if "trong 7 ngày kể từ ngày nhận hàng" in run.text:
                run.text = run.text.replace("trong 7 ngày kể từ ngày nhận hàng", "trong 14 ngày kể từ ngày xuất hoá đơn")
                n += 1
    can(n == 1, "phép thử phụ: không tìm thấy điều khoản để sửa trong bản chép")
    d.save(str(ban_chep))
    mt_goc = os.stat(MAU / "ban-hang.docx").st_mtime_ns
    ra = TMP / "p11" / "ra"
    code, out = ban_hang(ra, mau=str(ban_chep), khach=VIDU / "ban-hang" / "khach.csv", hang=VIDU / "ban-hang" / "hang.csv")
    can(code == 0, "chạy bằng bản chép của mẫu lỗi: " + cuoi(out))
    can("NHẮC" in out and "điều khoản" in out.split("NHẮC")[1], "cuối lần chạy phải có dòng NHẮC về điều khoản")
    for f in ra.glob("*.docx"):
        t = chu(f)
        can("trong 14 ngày kể từ ngày xuất hoá đơn" in t and "trong 7 ngày kể từ ngày nhận hàng" not in t, f"{f.name}: điều khoản mới không có trong file ra")
    code, out = kiem(ra)
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra_mo_rong với mẫu đã sửa điều khoản: " + cuoi(out))
    can(os.stat(MAU / "ban-hang.docx").st_mtime_ns == mt_goc, "mẫu trong thư mục skill bị sửa")


# ---------------------------------------------------------------- L3: sạch
def test_l3():
    # ba tệp loại cơ bản (_chung.py, tao_bao_gia.py, kiem_tra.py) có đúng một dòng thêm: sys.dont_write_bytecode = True ngay sau import sys
    dong = "sys.dont_write_bytecode = True"
    thu_muc_goc = GOC.parent.parent / "skills" / "bao-gia-hang-loat" / "scripts"
    for f in ("_chung.py", "tao_bao_gia.py", "kiem_tra.py"):
        ds = (SCRIPTS / f).read_text(encoding="utf-8").split("\n")
        i = ds.index("import sys")
        can(ds[i + 1] == dong and ds.count(dong) == 1, f"{f}: thiếu dòng '{dong}' ngay sau import sys")
        # chỉ so khi có một thư mục bản gốc riêng; nếu đường dẫn trỏ về chính thư mục skill này thì bỏ qua phần so
        if thu_muc_goc.is_dir() and thu_muc_goc.resolve() != (GOC / "scripts").resolve():
            goc = (thu_muc_goc / f).read_text(encoding="utf-8").split("\n")
            can(ds[:i + 1] + ds[i + 2:] == goc, f"{f}: khác bản gốc ở chỗ ngoài dòng '{dong}'")
    bad = [str(p) for p in GOC.rglob("__pycache__")] + [str(p) for p in GOC.rglob("*.pyc")] + [str(p) for p in GOC.rglob(".DS_Store")]
    can(not bad, "có tệp rác trong thư mục skill: " + ", ".join(bad[:3]))
    tam = [str(p) for p in GOC.rglob("~tam-*")] + [str(p) for p in GOC.rglob("*.tam")]
    can(not tam, "có tệp tạm trong thư mục skill: " + ", ".join(tam[:3]))
    can(list(VIDU.glob("**/ket-qua*")) == [], "có thư mục kết quả trong vi-du")


TESTS = [
    ("L1", "Phần cơ bản chạy được (tạo báo giá, kiểm, bằng chữ)", test_l1),
    ("L2", "bao_gia_mo_rong.py cho cùng số với loại cơ bản khi dùng mẫu và dữ liệu cơ bản", test_l2),
    ("P1", "6 mẫu theo ngành khác nhau thật về cột và mục", test_p1),
    ("P2", "Chiết khấu bậc thang (theo tổng tiền hoặc số lượng, cả đơn hoặc cộng dồn)", test_p2),
    ("P3", "VAT từng dòng, tiền do mã tính, máy kiểm tính lại độc lập và bắt sửa trộm", test_p3),
    ("P4", "Xuất PDF cùng lúc bằng LibreOffice", test_p4),
    ("P5", "Thư nháp .eml mỗi khách (không gửi)", test_p5),
    ("P6", "Chạy lại chỉ khách lỗi hoặc mới (sổ trạng thái)", test_p6),
    ("P7", "Cột tên tự nhiên, cột lạ hoặc thiếu thì dừng, có lệnh xem trước cột", test_p7),
    ("P8", "Khối ký trọn một trang trong PDF, mọi bảng cùng lề và bề rộng", test_p8),
    ("P9", "Thiếu email chỉ là cảnh báo của thư nháp (khách vẫn XONG, máy kiểm DAT kèm cảnh báo, điền email thì chỉ làm bù thư)", test_p9),
    ("P10", "Nhớ tuỳ chọn lần trước: Lệnh chạy lại, --nhu-lan-truoc, in chỗ khác lần trước", test_p10),
    ("P11", "Xem và đổi điều khoản của mẫu bằng bản chép, dòng nhắc cuối lần chạy", test_p11),
    ("L3", "Chạy xong không để __pycache__ hay tệp tạm trong thư mục skill", test_l3),
]


def main():
    global TMP, ARGS, SOFFICE
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--soffice", help="đường dẫn soffice nếu máy để ở chỗ lạ")
    ARGS = ap.parse_args()
    SOFFICE = _mo_rong_pdf.tim_soffice(ARGS.soffice)
    TMP = Path(tempfile.mkdtemp(prefix="kiem-baogia-"))
    for ten in ("l1", "l2", "p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8", "p9", "p10", "p11"):
        (TMP / ten).mkdir()
    kq = []
    n = {"ĐẠT": 0, "CHƯA ĐẠT": 0, "BỎ QUA": 0}
    try:
        for ma, ten, fn in TESTS:
            t0 = time.time()
            try:
                fn()
                r, ly = "ĐẠT", ""
            except BoQua as e:
                r, ly = "BỎ QUA", str(e)
            except AssertionError as e:
                r, ly = "CHƯA ĐẠT", str(e)
            except Exception as e:  # noqa: BLE001
                r, ly = "CHƯA ĐẠT", f"{type(e).__name__}: {e}"
            n[r] += 1
            dau = {"ĐẠT": "ĐẠT       ", "CHƯA ĐẠT": "CHƯA ĐẠT  ", "BỎ QUA": "BỎ QUA   "}[r]
            print(f"{dau}{ma} {ten}" + (f": {ly[:400]}" if ly else ""), flush=True)
            kq.append({"ma": ma, "ten": ten, "ket_qua": r, "ly_do": ly, "he_dieu_hanh": HE, "giay": round(time.time() - t0, 1)})
    finally:
        if ARGS.giu:
            print("Giữ thư mục tạm:", TMP)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    print(f"KẾT QUẢ: {n['ĐẠT']} ĐẠT, {n['CHƯA ĐẠT']} CHƯA ĐẠT, {n['BỎ QUA']} BỎ QUA")
    if ARGS.json:
        Path(ARGS.json).write_text(json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8")
    sys.exit(1 if n["CHƯA ĐẠT"] else 0)


if __name__ == "__main__":
    main()
