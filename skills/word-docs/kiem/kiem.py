# -*- coding: utf-8 -*-
"""Bộ kiểm của skill word-docs. Chạy: python kiem/kiem.py   (Mac: python3)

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
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SCRIPTS = GOC / "scripts"
VIDU = GOC / "vi-du"
sys.path.insert(0, str(SCRIPTS))

from docx import Document  # noqa: E402

import _chung  # noqa: E402
import _loai_mo_rong as LP  # noqa: E402

ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
HE = {"win32": "Windows", "darwin": "Mac"}.get(sys.platform, platform.system())
TMP = None
ARGS = None


class BoQua(Exception):
    pass


def chay(script, *args, timeout=180):
    lenh = [sys.executable, "-B", str(SCRIPTS / script)] + [str(a) for a in args]
    r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=ENV)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def cuoi(out):
    d = [x for x in out.strip().splitlines() if x.strip()]
    return d[-1] if d else ""


def chu(path):
    return _chung.toan_van(Document(str(path)))


def tao(ten_json, ra):
    code, out = chay("tao_van_ban.py", "--noi-dung", VIDU / ten_json, "--ra", ra)
    return code, out


def can(dk, msg):
    if not dk:
        raise AssertionError(msg)


# ---------------------------------------------------------------- L1, L2: hồi quy phần cơ bản
def test_l1():
    for ten, them in (("cong-van", []), ("to-trinh", []), ("bao-cao-dai", ["--can-muc-luc"])):
        ra = TMP / "l1" / f"{ten}.docx"
        code, out = tao(f"{ten}.json", ra)
        can(code == 0 and ra.exists(), f"{ten}: tạo lỗi: {cuoi(out)}")
        can(not (Document(str(ra)).core_properties.subject or ""), f"{ten}: file loại cơ bản bị gắn nhãn loại mở rộng")
        code, out = chay("kiem_tra.py", ra, "--spec", VIDU / f"{ten}.json", *them)
        can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), f"{ten}: kiem_tra: {cuoi(out)}")
        if ten == "cong-van":
            can("Nơi nhận" in chu(ra) and "CỘNG HÒA XÃ HỘI" in chu(ra), "công văn thiếu thể thức")


def test_l2():
    ra = TMP / "l2" / "dien-mau.docx"
    code, out = chay("tao_van_ban.py", "--noi-dung", VIDU / "dien-mau.json", "--mau-file", VIDU / "mau-cong-van.docx", "--ra", ra)
    can(code == 0 and ra.exists(), "điền mẫu lỗi: " + cuoi(out))
    code, out = chay("kiem_tra.py", ra, "--spec", VIDU / "dien-mau.json")
    can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), "kiem_tra mẫu: " + cuoi(out))
    t = chu(ra)
    can("{{" not in t and "Công ty TNHH Nội thất Sao Mai" in t and "Thông báo lịch làm việc cuối năm" in t, "nội dung điền mẫu sai")


# ---------------------------------------------------------------- P1: 10 loại
LOAI_CO = {
    "bien-ban-hop": ["BIÊN BẢN HỌP", "THƯ KÝ", "CHỦ TỌA", "Thành phần tham dự", "Kết luận", "Đỗ Minh Khoa"],
    "quyet-dinh": ["QUYẾT ĐỊNH", "Căn cứ", "Nơi nhận", "Bổ nhiệm ông Lê Quốc Hùng"],
    "don": ["ĐƠN XIN NGHỈ PHÉP", "NGƯỜI LÀM ĐƠN", "Kính gửi", "Thời gian nghỉ"],
    "thu-moi": ["THƯ MỜI", "Trân trọng kính mời", "Hội nghị đối tác cuối năm 2026", "ngày 20 tháng 11 năm 2026"],
    "bao-cao-tuan": ["BÁO CÁO TUẦN", "Tuần 45", "Kế hoạch tuần tới", "Tiến độ, kết quả"],
    "bao-cao-thang": ["BÁO CÁO THÁNG", "Tháng 10 năm 2026", "Kết quả theo chỉ tiêu", "102,5%"],
    "giay-de-nghi-thanh-toan": ["GIẤY ĐỀ NGHỊ THANH TOÁN", "41.750.000", "KẾ TOÁN TRƯỞNG", "Bằng chữ"],
    "bien-ban-ban-giao": ["BIÊN BẢN BÀN GIAO", "ĐẠI DIỆN BÊN GIAO", "ĐẠI DIỆN BÊN NHẬN", "NGƯỜI CHỨNG KIẾN"],
    "ke-hoach": ["KẾ HOẠCH", "Mục tiêu", "Nội dung và tiến độ thực hiện", "Kinh phí"],
    "giay-xac-nhan": ["GIẤY XÁC NHẬN", "được cấp để", "xác nhận:", "Ngày vào làm"],
}


def test_p1():
    test_p1_tao()
    test_p1_loi()


def test_p1_tao():
    can(len(LP.LOAI) == 10 and set(LP.LOAI) == set(LOAI_CO), "số loại khác 10")
    tieu = {}
    for loai in LP.LOAI:
        ra = TMP / "p1" / f"{loai}.docx"
        code, out = tao(f"{loai}.json", ra)
        can(code == 0 and ra.exists(), f"{loai}: tạo lỗi: {cuoi(out)}")
        code, out = chay("kiem_tra.py", ra, "--spec", VIDU / f"{loai}.json")
        can(code == 0 and cuoi(out).startswith("KET QUA: DAT"), f"{loai}: kiem_tra: {[x for x in out.splitlines() if 'LỖI' in x][:2]}")
        can("Kiểm thể thức: " + LP.LOAI[loai]["ten"] in out, f"{loai}: kiem_tra không nhận ra loại")
        d = Document(str(ra))
        t = _chung.toan_van(d)
        for c in LOAI_CO[loai]:
            can(c in t, f"{loai}: file Word không có '{c}'")
        tieu[loai] = (len(d.tables), len(d.paragraphs), t.count("\n"))
    can(len(set(tieu.values())) == 10, "có loại có bố cục giống hệt loại khác (số bảng/đoạn trùng)")
    # ngày hiển thị thống nhất một kiểu trong cùng văn bản; nhận đầu vào 2026-11-05 lẫn 05/11/2026
    import re as _re
    for loai in ("thu-moi", "giay-xac-nhan", "bien-ban-ban-giao"):
        t = chu(TMP / "p1" / f"{loai}.docx")
        can(not _re.search(r"\d{2}/\d{2}/\d{4}", t), f"{loai}: lẫn kiểu ngày 05/11/2026 trong văn bản kiểu 'ngày .. tháng .. năm'")
    for loai in ("bien-ban-hop", "bao-cao-tuan", "ke-hoach"):
        t = chu(TMP / "p1" / f"{loai}.docx")
        n = len(_re.findall(r"ngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4}", t))
        can(n == 1, f"{loai}: có {n} ngày kiểu dài, cần đúng 1 (dòng địa danh ở đầu), còn lại kiểu ngắn")
    sp = json.loads((VIDU / "thu-moi.json").read_text(encoding="utf-8"))
    for k in ("ngay", "ngay_to_chuc", "han_xac_nhan"):
        y, m, d = sp[k].split("-")
        sp[k] = f"{d}/{m}/{y}"
    jj = TMP / "p1" / "thu-moi-ngay-khac-kieu.json"
    jj.write_text(json.dumps(sp, ensure_ascii=False), encoding="utf-8")
    code, out = chay("tao_van_ban.py", "--noi-dung", jj, "--ra", TMP / "p1" / "tm2.docx")
    can(code == 0 and chu(TMP / "p1" / "tm2.docx") == chu(TMP / "p1" / "thu-moi.docx"), "ngày viết 05/11/2026 ra khác ngày viết 2026-11-05")
    # trình bày: cột STT đủ rộng ở mọi bảng của mọi loại; họ tên người ký của mọi cột nằm cùng một hàng
    from docx.oxml.ns import qn
    for loai in LP.LOAI:
        for t in Document(str(TMP / "p1" / f"{loai}.docx")).tables:
            if t.rows[0].cells[0].text.strip() == "STT":
                w = int(t._tbl.tblGrid.findall(qn("w:gridCol"))[0].get(qn("w:w")))
                can(w >= 800, f"{loai}: cột STT chỉ rộng {w} dxa")
    for loai in LP.CHU_KY_NHIEU_COT:
        t = Document(str(TMP / "p1" / f"{loai}.docx")).tables[-1]
        can(len(t.rows) == 3 and all(len(c.paragraphs) == 1 for c in t.rows[2].cells), f"{loai}: họ tên người ký không cùng một hàng")
    # kiểm đúng điểm riêng từng loại: Điều tự đánh số, chữ ký hai bên của biên bản, 4 chữ ký của giấy thanh toán
    qd = Document(str(TMP / "p1" / "quyet-dinh.docx")).part.numbering_part.element.xml
    can("Điều %1." in qd, "quyết định không có đánh số Điều thật")
    bb = Document(str(TMP / "p1" / "bien-ban-hop.docx"))
    can(len(bb.tables[-1].rows[0].cells) == 2, "biên bản họp: hàng chữ ký không có 2 cột (thư ký, chủ tọa)")
    tt = Document(str(TMP / "p1" / "giay-de-nghi-thanh-toan.docx"))
    can(len(tt.tables[-1].rows[0].cells) == 4, "giấy thanh toán: hàng chữ ký không có 4 cột")


def test_p1_loi():
    """Thiếu trường bắt buộc: báo lỗi rõ tên trường, không tự điền, không tạo file."""
    n = 0
    for loai in LP.LOAI:
        spec = json.loads((VIDU / f"{loai}.json").read_text(encoding="utf-8"))
        for k, kind, bb in LP._truong_day_du(loai):
            if not bb:
                continue
            s2 = {a: b for a, b in spec.items() if a != k}
            loi = LP.kiem_hop_le(s2, loai)
            can(any(k in m for m in loi), f"{loai}: bỏ '{k}' mà không báo tên trường: {loi[:1]}")
            n += 1
        # bỏ một trường con
        for k, kind, bb in LP._truong_day_du(loai):
            if isinstance(kind, tuple) and bb:
                sub = kind[1][0][0]
                s2 = json.loads(json.dumps(spec))
                tgt = s2[k] if kind[0] == "o" else s2[k][0]
                tgt.pop(sub, None)
                loi = LP.kiem_hop_le(s2, loai)
                can(any(f"{k}" in m and sub in m for m in loi), f"{loai}: bỏ '{k}.{sub}' không báo đúng tên: {loi[:1]}")
                n += 1
                break
    # dòng lệnh thật: một loại, bỏ trường, kiểm mã thoát 2, tên trường trong thông báo, không có file ra
    spec = json.loads((VIDU / "quyet-dinh.json").read_text(encoding="utf-8"))
    del spec["can_cu"]
    j = TMP / "p1loi" / "thieu.json"
    j.parent.mkdir(exist_ok=True)
    j.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    ra = TMP / "p1loi" / "khong-co.docx"
    code, out = chay("tao_van_ban.py", "--noi-dung", j, "--ra", ra)
    can(code == 2 and "can_cu" in out and not ra.exists(), f"lệnh thật không báo lỗi can_cu: code={code} {cuoi(out)}")
    # tổng tiền không khớp
    spec = json.loads((VIDU / "giay-de-nghi-thanh-toan.json").read_text(encoding="utf-8"))
    spec["tong_tien"] = "41.000.000"
    can(any("tong_tien" in m for m in LP.kiem_hop_le(spec, "giay-de-nghi-thanh-toan")), "tổng tiền sai mà không báo")
    # ngày sai
    spec = json.loads((VIDU / "thu-moi.json").read_text(encoding="utf-8"))
    spec["ngay_to_chuc"] = "2026-02-30"
    can(any("ngay_to_chuc" in m for m in LP.kiem_hop_le(spec, "thu-moi")), "ngày không có thật mà không báo")
    # máy kiểm bắt lỗi trình bày: cột STT quá hẹp, họ tên người ký lệch hàng
    from docx.oxml.ns import qn
    d = Document(str(TMP / "p1" / "bien-ban-ban-giao.docx"))
    stt = [t for t in d.tables if t.rows[0].cells[0].text.strip() == "STT"][0]
    stt._tbl.tblGrid.findall(qn("w:gridCol"))[0].set(qn("w:w"), "400")
    h1 = TMP / "p1loi" / "stt-hep.docx"
    d.save(str(h1))
    code, out = chay("kiem_tra.py", h1)
    can(code == 1 and "Cột STT quá hẹp" in out, f"kiem_tra không bắt cột STT hẹp: {cuoi(out)}")
    d = Document(str(TMP / "p1" / "giay-de-nghi-thanh-toan.docx"))
    d.tables[-1].rows[2].cells[1].add_paragraph("lệch")
    h2 = TMP / "p1loi" / "ky-lech.docx"
    d.save(str(h2))
    code, out = chay("kiem_tra.py", h2)
    can(code == 1 and "Chữ ký nhiều cột lệch hàng" in out, f"kiem_tra không bắt chữ ký lệch hàng: {cuoi(out)}")
    # máy kiểm bắt file thiếu thể thức: xóa chữ ký thư ký khỏi biên bản
    src = TMP / "p1" / "bien-ban-hop.docx"
    d = Document(str(src))
    sua = 0
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    for r in p.runs:
                        if "THƯ KÝ" in r.text or "Thư ký" in r.text:
                            r.text = r.text.replace("THƯ KÝ", "XXXX").replace("Thư ký", "Xxxx")
                            sua += 1
    for p in d.paragraphs:
        for r in p.runs:
            if "Thư ký" in r.text:
                r.text = r.text.replace("Thư ký", "Xxxx")
                sua += 1
    hong = TMP / "p1loi" / "bien-ban-thieu-thu-ky.docx"
    d.save(str(hong))
    code, out = chay("kiem_tra.py", hong)
    can(sua >= 2 and code == 1 and "Thiếu thư ký" in out and cuoi(out).startswith("KET QUA: KHONG DAT"),
        f"kiem_tra không bắt biên bản thiếu thư ký: {cuoi(out)}")
    return n


# ---------------------------------------------------------------- P2
def test_p2():
    ra = TMP / "p2" / "thu-moi"
    code, out = chay("dien_csv.py", VIDU / "doi-tac-thu-moi.csv", "--loai", "thu-moi", "--chung", VIDU / "thu-moi.json",
                     "--cot-ten", "ten_file", "--ra", ra)
    can(code == 1 and cuoi(out).startswith("KET QUA: KHONG DAT"), f"mã thoát/kết quả sai: {code} {cuoi(out)}")
    with open(ra / "doi-chieu.csv", "r", encoding="utf-8-sig", newline="") as f:
        dc = list(csv.DictReader(f))
    can(len(dc) == 8, f"bảng đối chiếu có {len(dc)} dòng, cần 8")
    loi = [r for r in dc if r["trang_thai"] == "LOI"]
    dat = [r for r in dc if r["trang_thai"] == "DAT"]
    can(len(loi) == 1 and len(dat) == 7, f"{len(dat)} đạt, {len(loi)} lỗi, cần 7 và 1")
    can(loi[0]["dong_csv"] == "6" and "kinh_gui" in loi[0]["ly_do"] and loi[0]["file_ra"] == "", f"dòng lỗi sai: {loi[0]}")
    files = sorted(p.name for p in ra.glob("*.docx"))
    can(len(files) == 7, f"có {len(files)} file .docx, cần 7")
    can(len({x.lower() for x in files}) == 7, "tên file trùng")
    for ten in files:
        can(not any(c in ten for c in '\\/:*?"<>|'), f"tên file có ký tự cấm: {ten}")
        can(ten.isascii(), f"tên file còn dấu dù chưa dùng --giu-dau: {ten}")
    can(any(x.endswith("-2.docx") for x in files), "tên trùng không được thêm -2")
    with open(VIDU / "doi-tac-thu-moi.csv", "r", encoding="utf-8-sig", newline="") as f:
        goc = list(csv.DictReader(f))
    for r in dat:
        row = goc[int(r["dong_csv"]) - 2]
        f = ra / r["file_ra"]
        can(f.exists(), f"bảng đối chiếu ghi file không có: {r['file_ra']}")
        t = chu(f)
        can(row["kinh_gui"] in t, f"dòng {r['dong_csv']}: không thấy người nhận '{row['kinh_gui']}'")
        can(f"Số: {row['so']}/TM-SM" in t, f"dòng {r['dong_csv']}: số văn bản sai")
        code, o2 = chay("kiem_tra.py", f)
        can(code == 0, f"{f.name} không qua kiem_tra.py: {cuoi(o2)}")

    # ---- kịch bản người dùng: CSV cột tên người thường (Tên công ty, Người nhận, Chức vụ)
    csvf = VIDU / "khach-moi-hop.csv"
    with open(csvf, "r", encoding="utf-8-sig", newline="") as f:
        khach = list(csv.DictReader(f))
    ra5 = TMP / "p2" / "khach"
    code, out = chay("dien_csv.py", csvf, "--loai", "thu-moi", "--chung", VIDU / "thu-moi-chung.json",
                     "--ghep", "kinh_gui={Người nhận} - {Chức vụ?} {Tên công ty}", "--cot-ten", "Tên công ty",
                     "--tien-to-ten", "Thư mời - ", "--ra", ra5)
    can(code == 1 and cuoi(out).startswith("KET QUA: KHONG DAT"), f"ca người dùng: mã thoát {code}: {cuoi(out)}")
    with open(ra5 / "doi-chieu.csv", "r", encoding="utf-8-sig", newline="") as f:
        dc5 = list(csv.DictReader(f))
    can([r["trang_thai"] for r in dc5] == ["DAT", "DAT", "DAT", "LOI", "DAT"], f"trạng thái các dòng: {[r['trang_thai'] for r in dc5]}")
    can("Người nhận" in dc5[3]["ly_do"] and dc5[3]["file_ra"] == "", f"dòng thiếu người nhận không nêu đúng cột: {dc5[3]}")
    can(len(list(ra5.glob("*.docx"))) == 4, "không đúng 4 file")
    can(dc5[3]["nhan_dien"] == "(thiếu Người nhận)", f"nhan_dien của dòng lỗi ghép phải là '(thiếu Người nhận)': {dc5[3]['nhan_dien']!r}")
    ten_nguoi = [k["Người nhận"] for k in khach if k["Người nhận"]]
    for r in dc5:
        if r["trang_thai"] != "DAT":
            continue
        k = khach[int(r["dong_csv"]) - 2]
        mong = f"{k['Người nhận']} - " + (k["Chức vụ"] + " " if k["Chức vụ"] else "") + k["Tên công ty"]
        t = chu(ra5 / r["file_ra"])
        can(mong in t, f"dòng {r['dong_csv']}: file không có '{mong}'")
        can(r["nhan_dien"] == mong, f"dòng {r['dong_csv']}: cột nhan_dien sai: {r['nhan_dien']}")
        can(not any(n in t for n in ten_nguoi if n != k["Người nhận"]), f"dòng {r['dong_csv']}: file có tên người nhận khác (gửi nhầm)")
        can(r["file_ra"].startswith("Thu-moi-") and not any(c in r["file_ra"] for c in ':/\\'), f"tên file lạ: {r['file_ra']}")
    nguon = {r["truong"]: r for r in csv.DictReader(open(ra5 / "truong-lay-tu-dau.csv", encoding="utf-8-sig", newline=""))}
    can(nguon["kinh_gui"]["nguon"] == "ghep" and nguon["co_quan"]["nguon"] == "chung" and nguon["co_quan"]["mot_gia_tri_cho_moi_dong"] == "CO",
        "bảng 'trường lấy từ đâu' sai")
    can("kinh_gui" in out and "ghép {Người nhận}" in out and "MỘT GIÁ TRỊ CHO MỌI DÒNG" in out, "bảng 'lấy từ đâu' không in ra màn hình")
    # cột lạ không khai: dừng, không ra file nào
    ra6 = TMP / "p2" / "cot-la"
    code, out = chay("dien_csv.py", csvf, "--loai", "thu-moi", "--chung", VIDU / "thu-moi-chung.json", "--cot-ten", "Tên công ty", "--ra", ra6)
    can(code == 2 and "DỪNG" in out and "'Người nhận'" in out and "'Chức vụ'" in out and "--anh-xa" in out and "--ghep" in out
        and "--bo-cot" in out, f"cột lạ không dừng đúng: {code} {cuoi(out)}")
    can(not list(ra6.rglob("*.docx")) and not (ra6 / "doi-chieu.csv").exists(), "cột lạ mà vẫn tạo file")
    # --chung có kinh_gui chung: bảng nêu rõ một giá trị cho mọi dòng
    ra7 = TMP / "p2" / "chung"
    code, out = chay("dien_csv.py", csvf, "--loai", "thu-moi", "--chung", VIDU / "thu-moi.json", "--bo-cot", "Người nhận;Chức vụ",
                     "--cot-ten", "Tên công ty", "--ra", ra7)
    can("MỘT GIÁ TRỊ CHO MỌI DÒNG" in out and "[CẢNH BÁO] 'kinh_gui'" in out, "không cảnh báo kinh_gui dùng chung")
    nguon = {r["truong"]: r for r in csv.DictReader(open(ra7 / "truong-lay-tu-dau.csv", encoding="utf-8-sig", newline=""))}
    can(nguon["kinh_gui"]["nguon"] == "chung" and nguon["kinh_gui"]["mot_gia_tri_cho_moi_dong"] == "CO", "bảng lấy từ đâu không nêu kinh_gui chung")
    # ánh xạ: không phân biệt hoa thường, dấu cách thừa, có dấu hay không dấu
    ra8 = TMP / "p2" / "anh-xa"
    code, out = chay("dien_csv.py", csvf, "--loai", "thu-moi", "--chung", VIDU / "thu-moi-chung.json", "--anh-xa", "NGUOI   nhan=kinh_gui",
                     "--bo-cot", "chuc vu", "--cot-ten", "ten CONG ty", "--ra", ra8)
    with open(ra8 / "doi-chieu.csv", "r", encoding="utf-8-sig", newline="") as f:
        dc8 = list(csv.DictReader(f))
    can(code == 1 and [r["trang_thai"] for r in dc8] == ["DAT", "DAT", "DAT", "LOI", "DAT"] and "kinh_gui" in dc8[3]["ly_do"],
        f"ánh xạ sai: {code} {[r['trang_thai'] for r in dc8]}")
    can(chu(ra8 / dc8[0]["file_ra"]).count("Ông Nguyễn Hữu Tài") >= 1, "ánh xạ không đưa người nhận vào file")
    # --ghep: thiếu cột bắt buộc thì lỗi dòng; cột không bắt buộc bỏ gọn phần nối
    import dien_csv as D
    ghep = D.phan_tich_ghep("{Người nhận} - {Chức vụ?} {Tên công ty}")
    can(D.ghep_dong(ghep, {"nguoi_nhan": "Ông A", "chuc_vu": "", "ten_cong_ty": "Công ty X"}, {}) == ("Ông A - Công ty X", []), "ghép bỏ cột không bắt buộc sai")
    can(D.ghep_dong(ghep, {"nguoi_nhan": "", "chuc_vu": "GĐ", "ten_cong_ty": "Công ty X"}, {"nguoi_nhan": "Người nhận"})[1] == ["Người nhận"], "ghép không nêu cột thiếu")
    can(D.ghep_dong(D.phan_tich_ghep("{A}, {B?}, {C}"), {"a": "x", "b": "", "c": "z"}, {}) == ("x, z", []), "ghép bỏ dấu phẩy đôi sai")
    can(D.ghep_dong(D.phan_tich_ghep("{A} - {B?}"), {"a": "x", "b": ""}, {}) == ("x", []), "ghép không bỏ dấu nối cuối")

    # nửa còn lại: file mẫu riêng + giữ dấu
    ra2 = TMP / "p2" / "mau"
    code, out = chay("dien_csv.py", VIDU / "dien-mau.csv", "--mau-file", VIDU / "mau-cong-van.docx", "--cot-ten", "ten_file",
                     "--giu-dau", "--ra", ra2)
    can(code == 1, f"điền mẫu: mã thoát {code}")
    with open(ra2 / "doi-chieu.csv", "r", encoding="utf-8-sig", newline="") as f:
        dc2 = list(csv.DictReader(f))
    can([r["trang_thai"] for r in dc2] == ["DAT", "DAT", "LOI"] and "nguoi_ky" in dc2[2]["ly_do"], f"đối chiếu mẫu sai: {dc2}")
    f1 = ra2 / dc2[0]["file_ra"]
    can(f1.exists() and not f1.name.isascii(), "--giu-dau không giữ dấu")
    t = chu(f1)
    can("{{" not in t and "Công ty TNHH Nội thất Sao Mai" in t and "Nguyễn Văn An" in t and "Chi nhánh" not in t, "nội dung điền mẫu sai")
    can("ngừng xuất hàng" not in t and "nghỉ Tết Dương lịch" in t, "đoạn nội dung của dòng 2 sai")


# ---------------------------------------------------------------- P3
def _docx_tu_chu(path, dong):
    d = Document()
    for x in dong:
        d.add_paragraph(x)
    d.save(str(path))


def test_p3():
    ghi_chu = VIDU / "ghi-chu-goc.txt"
    khop = TMP / "p3" / "khop.docx"
    sai = TMP / "p3" / "sai.docx"
    can(tao("bien-ban-hop.json", khop)[0] == 0 and tao("bien-ban-hop-sai.json", sai)[0] == 0, "không tạo được văn bản thử")
    code, out = chay("soat_ghi_chu.py", khop, ghi_chu)
    can(code == 0 and cuoi(out) == "KET QUA: DAT", f"văn bản khớp mà báo: {cuoi(out)}")
    code, out = chay("soat_ghi_chu.py", sai, ghi_chu, "--ra", TMP / "p3" / "bao-cao-sai.txt")
    can(code == 1 and cuoi(out).startswith("KET QUA: KHONG DAT"), f"văn bản sai mà không báo: {cuoi(out)}")
    for can_thay, mo_ta in (("54.000.000", "số tiền sai"), ("25/11/2026", "ngày sai"), ("Lê Quốc Hưng", "tên sai")):
        can(can_thay in out, f"không bắt được {mo_ta} ({can_thay})")
    can("Hoàn thành trước ngày 25/11/2026" in out and "kinh phí không quá 54.000.000" in out and "Giao ông Lê Quốc Hưng" in out,
        "báo cáo thiếu đoạn văn chứa lỗi")
    can(cuoi(out) == "KET QUA: KHONG DAT - 3 mục không có trong ghi chú gốc", "ngoài 3 lỗi cố ý còn báo thừa: " + cuoi(out))
    rp = (TMP / "p3" / "bao-cao-sai.txt").read_text(encoding="utf-8")
    can(rp.strip().splitlines()[-1].startswith("KET QUA: KHONG DAT"), "tệp báo cáo thiếu dòng cuối")
    # tên sai hẳn (không chỉ sai dấu) và số sai khác
    spec = json.loads((VIDU / "bien-ban-hop.json").read_text(encoding="utf-8"))
    spec["ket_luan"][2] = spec["ket_luan"][2].replace("Lê Quốc Hùng", "Trịnh Văn Hải")
    spec["dien_bien"][0]["noi_dung"] = spec["dien_bien"][0]["noi_dung"].replace("820.000.000", "802.000.000").replace("12%", "21%")
    j = TMP / "p3" / "sai2.json"
    j.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    d2 = TMP / "p3" / "sai2.docx"
    can(chay("tao_van_ban.py", "--noi-dung", j, "--ra", d2)[0] == 0, "không tạo sai2")
    code, out = chay("soat_ghi_chu.py", d2, ghi_chu)
    can(code == 1 and "Trịnh Văn Hải" in out and "802.000.000" in out and "21" in out, "không bắt tên/số sai hẳn")
    # văn bản làm từ ghi chú cộng danh sách khách: tên khách lấy từ CSV không bị báo thừa; số bịa vẫn bị bắt
    tin = VIDU / "thong-tin-thu-moi.txt"
    khach = VIDU / "khach-moi-hop.csv"
    sp = json.loads((VIDU / "thu-moi.json").read_text(encoding="utf-8"))
    sp["kinh_gui"] = "Ông Nguyễn Hữu Tài - Giám đốc Công ty CP Thực phẩm Bình An"
    ja = TMP / "p3" / "thu-moi-khach.json"
    ja.write_text(json.dumps(sp, ensure_ascii=False), encoding="utf-8")
    sp["gio"] = "18 giờ"
    jb = TMP / "p3" / "thu-moi-bia.json"
    jb.write_text(json.dumps(sp, ensure_ascii=False), encoding="utf-8")
    da, db = TMP / "p3" / "tmk.docx", TMP / "p3" / "tmk-bia.docx"
    can(chay("tao_van_ban.py", "--noi-dung", ja, "--ra", da)[0] == 0 and chay("tao_van_ban.py", "--noi-dung", jb, "--ra", db)[0] == 0, "không tạo thư mời thử")
    code, out = chay("soat_ghi_chu.py", da, tin)
    can(code == 1 and "Nguyễn Hữu Tài" in out, "thiếu nguồn khách mà không báo tên khách")
    for them in (["--nguon-them", khach], [khach]):
        code, out = chay("soat_ghi_chu.py", da, tin, *them)
        can(code == 0 and cuoi(out) == "KET QUA: DAT", f"có nguồn thêm mà vẫn báo thừa: {cuoi(out)}")
    code, out = chay("soat_ghi_chu.py", db, tin, "--nguon-them", khach)
    can(code == 1 and "1. 18" in out and "Nguyễn Hữu Tài" not in out, f"số bịa (18 giờ) không bị bắt đúng: {cuoi(out)}")
    # chuẩn hóa: các dạng viết khác nhau của cùng một giá trị phải khớp
    gc = TMP / "p3" / "gc-chuan-hoa.txt"
    gc.write_text("Báo giá của Công ty CP Máy tính Tân Phát: 17,5 tr mỗi máy, tổng 1.250.000 đồng tiền cọc, giảm 8%.\n"
                  "Hẹn giao ngày 5 tháng 11 năm 2026, sau đó 12-12-2026 và hạn cuối 28/10.\n", encoding="utf-8")
    d3 = TMP / "p3" / "chuan-hoa.docx"
    _docx_tu_chu(d3, ["Công ty CP Máy tính Tân Phát báo giá 17.500.000 đồng mỗi máy, tiền cọc 1250000 đồng, giảm 8,0%.",
                      "Giao ngày 05/11/2026, sau đó ngày 12 tháng 12 năm 2026 và hạn cuối ngày 28/10."])
    code, out = chay("soat_ghi_chu.py", d3, gc)
    can(code == 0 and cuoi(out) == "KET QUA: DAT", f"chuẩn hóa số/ngày sai, báo thừa: {out[-400:]}")
    d4 = TMP / "p3" / "chuan-hoa-sai.docx"
    _docx_tu_chu(d4, ["Công ty CP Máy tính Tân Phát báo giá 17.600.000 đồng mỗi máy, tiền cọc 1250000 đồng, giảm 8%.",
                      "Giao ngày 06-11-2026, sau đó ngày 12 tháng 12 năm 2026 và hạn cuối ngày 28/10."])
    code, out = chay("soat_ghi_chu.py", d4, gc)
    can(code == 1 and "17.600.000" in out and "06/11/2026" in out, "không bắt số/ngày lệch trong bản thử chuẩn hóa")


# ---------------------------------------------------------------- P4
def test_p4():
    import xuat_pdf as X
    so = X.tim_soffice(ARGS.soffice)
    if not so:
        raise BoQua("thiếu LibreOffice (soffice)")
    # báo rõ khi không có LibreOffice (không làm giả)
    code, out = chay("xuat_pdf.py", TMP / "p1" / "quyet-dinh.docx", "--soffice", TMP / "khong-co" / "soffice")
    can(code == 3 and "KHÔNG TÌM THẤY LIBREOFFICE" in out and "brew install" in out and "winget" in out, f"không báo cách cài: {code}")
    can(not list((TMP / "p1").glob("pdf")), "tạo PDF dù không có LibreOffice")
    # một file
    ra = TMP / "p4" / "mot"
    code, out = chay("xuat_pdf.py", TMP / "l1" / "bao-cao-dai.docx", "--ra", ra, "--soffice", so, timeout=400)
    can(code == 0 and cuoi(out) == "KET QUA: DAT", f"một file: {code} {cuoi(out)}")
    pdf = ra / "bao-cao-dai.pdf"
    ok, trang, ly = X.kiem_pdf(pdf)
    can(ok and pdf.read_bytes()[:4] == b"%PDF" and trang >= 2, f"PDF báo cáo dài: ok={ok} trang={trang} {ly}")
    # cả thư mục kết quả của P2
    thu_muc = TMP / "p2" / "thu-moi"
    ra2 = TMP / "p4" / "thu-muc"
    code, out = chay("xuat_pdf.py", thu_muc, "--ra", ra2, "--soffice", so, timeout=900)
    can(code == 0 and cuoi(out) == "KET QUA: DAT", f"thư mục: {code} {cuoi(out)}")
    docx = sorted(thu_muc.glob("*.docx"))
    pdfs = sorted(ra2.glob("*.pdf"))
    can(len(docx) == 7 and len(pdfs) == 7, f"{len(docx)} docx -> {len(pdfs)} pdf")
    for p in pdfs:
        ok, trang, ly = X.kiem_pdf(p)
        can(ok and trang >= 1, f"{p.name}: {ly}")
    # thư mục có tên tệp tiếng Việt có dấu và dấu cách (kết quả của dien_csv.py --giu-dau)
    thu_muc2 = TMP / "p4" / "ten-co-dau"
    code, out = chay("dien_csv.py", VIDU / "doi-tac-thu-moi.csv", "--loai", "thu-moi", "--chung", VIDU / "thu-moi.json",
                     "--cot-ten", "ten_file", "--giu-dau", "--ra", thu_muc2)
    docx2 = sorted(thu_muc2.glob("*.docx"))
    can(code == 1 and len(docx2) == 7 and all(not d.name.isascii() and " " in d.name for d in docx2),
        f"không tạo được tệp tên có dấu và dấu cách: {len(docx2)} tệp")
    ra3 = TMP / "p4" / "ra-co-dau"
    code, out = chay("xuat_pdf.py", thu_muc2, "--ra", ra3, "--soffice", so, timeout=900)
    pdfs3 = sorted(ra3.glob("*.pdf"))
    can(code == 0 and cuoi(out) == "KET QUA: DAT" and len(pdfs3) == 7, f"tên có dấu: {code} {cuoi(out)} ({len(pdfs3)} pdf)")
    can({d.stem for d in docx2} == {p.stem for p in pdfs3}, "tên PDF không khớp tên Word có dấu")
    for p in pdfs3:
        ok, trang, ly = X.kiem_pdf(p)
        can(ok, f"{p.name}: {ly}")
    # soffice hỏng: chạy được nhưng không ra PDF (dùng chính python làm 'soffice' giả, nó báo lỗi tham số)
    ra4 = TMP / "p4" / "hong"
    code, out = chay("xuat_pdf.py", TMP / "p1" / "quyet-dinh.docx", "--ra", ra4, "--soffice", sys.executable)
    can(code == 1 and "[LỖI]" in out and cuoi(out).startswith("KET QUA: KHONG DAT") and not list(ra4.glob("*.pdf")),
        f"soffice hỏng mà không báo lỗi: {code} {cuoi(out)}")
    # soffice treo: phải bị dừng đúng hạn
    if sys.platform == "win32":
        treo = TMP / "p4" / "treo.cmd"
        treo.write_text("@echo off\r\nping -n 60 127.0.0.1 > nul\r\n", encoding="ascii")
    else:
        treo = TMP / "p4" / "treo.sh"
        treo.write_text("#!/bin/sh\nsleep 60\n", encoding="ascii")
        treo.chmod(0o755)
    t0 = time.time()
    code, out = chay("xuat_pdf.py", TMP / "p1" / "quyet-dinh.docx", "--ra", TMP / "p4" / "treo", "--soffice", treo, "--han-giay", "3")
    can(code == 1 and "quá hạn" in out and time.time() - t0 < 40, f"soffice treo không bị dừng đúng hạn: {code} {time.time() - t0:.0f}s {cuoi(out)}")
    # kiểm PDF bắt được tệp hỏng
    h = TMP / "p4" / "hong.pdf"
    h.write_bytes(b"khong phai pdf")
    can(not X.kiem_pdf(h)[0], "kiem_pdf không bắt tệp giả")
    h2 = TMP / "p4" / "rong.pdf"
    h2.write_bytes(b"%PDF-1.4\n%%EOF\n")
    can(not X.kiem_pdf(h2)[0], "kiem_pdf không bắt PDF 0 trang")


def test_l3():
    thua = [str(p) for p in GOC.rglob("__pycache__")]
    can(not thua, f"có __pycache__ trong thư mục skill: {thua[:3]}")


TESTS = [
    ("L1", "Cơ bản: công văn, tờ trình, báo cáo dài vẫn tạo và qua kiểm", test_l1),
    ("L2", "Cơ bản: điền vào file Word mẫu riêng", test_l2),
    ("P1", "10 loại văn bản thêm: tạo được, qua kiểm thể thức, thiếu trường bắt buộc thì báo lỗi rõ tên", test_p1),
    ("P2", "Điền hàng loạt từ CSV (loại có sẵn và file mẫu riêng)", test_p2),
    ("P3", "Soát khớp với ghi chú gốc (số, ngày, tên riêng)", test_p3),
    ("P4", "Xuất PDF bằng LibreOffice", test_p4),
    ("L3", "Chạy xong không để __pycache__ trong thư mục skill", test_l3),
]


def main():
    global TMP, ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--soffice", help="đường dẫn soffice nếu máy để ở chỗ lạ")
    ARGS = ap.parse_args()
    TMP = Path(tempfile.mkdtemp(prefix="kiem-lamword-"))
    for ten in ("l1", "l2", "p1", "p1loi", "p2", "p3", "p4"):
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
            print(f"{dau}{ma} {ten}" + (f": {ly[:300]}" if ly else ""), flush=True)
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
