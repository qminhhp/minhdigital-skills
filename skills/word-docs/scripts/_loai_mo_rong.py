# -*- coding: utf-8 -*-
"""Danh mục 10 loại văn bản thêm, trường bắt buộc của từng loại, kiểm dữ liệu và kiểm thể thức.

Mỗi loại khai báo: tên, danh sách trường (tên, kiểu, bắt buộc), dấu hiệu thể thức phải có trong file Word.
Kiểu trường:
  s      chữ (không được để trống)
  so     phải có khóa, được để "" (số văn bản chưa có)
  d      ngày hợp lệ: 2026-11-05 hoặc 05/11/2026
  ds     danh sách chữ, không rỗng
  tien   chữ có chứa số tiền (có chữ số)
  db     danh sách diễn biến: chữ hoặc {"nguoi": "...", "noi_dung": "..."}
  ("o", [trường...])   một khối có các trường con
  ("lo", [trường...])  danh sách khối, mỗi khối có các trường con
"""
import sys
sys.dont_write_bytecode = True

import re
import sys
import datetime
import unicodedata

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

QUOC_HIEU = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"
TIEU_NGU = "Độc lập - Tự do - Hạnh phúc"


class LoiDuLieu(Exception):
    """Dữ liệu thiếu/sai. args[0] là danh sách thông báo, mỗi thông báo nêu rõ tên trường."""


def F(k, kind="s", bb=True):
    return (k, kind, bb)


def O(*f):
    return ("o", list(f))


def LO(*f):
    return ("lo", list(f))


DAU = [F("co_quan_chu_quan", "s", False), F("co_quan"), F("so", "so"), F("ky_hieu"), F("dia_danh"), F("ngay", "d")]
KY_NN = [F("noi_nhan", "ds"), F("quyen_han", "s", False), F("chuc_vu_ky"), F("nguoi_ky")]
KINH_GUI_DS = F("kinh_gui", "ds")

DAU_HIEU_CHUNG = [(QUOC_HIEU, "quốc hiệu"), (TIEU_NGU, "tiêu ngữ")]

LOAI = {
    "bien-ban-hop": dict(
        ten="Biên bản họp",
        truong=DAU + [
            F("chu_de"), F("ngay_hop", "d"), F("gio_bat_dau"), F("gio_ket_thuc"), F("dia_diem"),
            F("chu_toa", "o"), F("thu_ky", "o"),
            F("thanh_phan", "lo"), F("vang_mat", "ds", False),
            F("dien_bien", "db"), F("ket_luan", "ds"), F("cong_viec", "lo", False)],
        dau_hieu=DAU_HIEU_CHUNG + [("BIÊN BẢN HỌP", "tên văn bản"), ("Số:", "số, ký hiệu"), ("Thời gian", "thời gian họp"),
                                   ("Địa điểm", "địa điểm"), ("Chủ tọa", "chủ tọa"), ("Thư ký", "thư ký"),
                                   ("Thành phần tham dự", "thành phần dự"), ("Diễn biến", "diễn biến"),
                                   ("Kết luận", "kết luận")]),
    "quyet-dinh": dict(
        ten="Quyết định",
        truong=DAU + [F("trich_yeu"), F("tham_quyen"), F("can_cu", "ds"), F("cac_dieu", "ds")] + KY_NN,
        dau_hieu=DAU_HIEU_CHUNG + [("QUYẾT ĐỊNH", "tên văn bản"), ("Số:", "số, ký hiệu"), ("Căn cứ", "căn cứ"),
                                   ("Nơi nhận", "nơi nhận")]),
    "don": dict(
        ten="Đơn",
        truong=[F("ten_don"), F("dia_danh"), F("ngay", "d"), F("kinh_gui", "ds"),
                F("nguoi_lam_don", "o"), F("chi_tiet", "lo", False), F("noi_dung", "ds"), F("xac_nhan", "o", False)],
        dau_hieu=DAU_HIEU_CHUNG + [("Kính gửi", "người nhận đơn"), ("Họ và tên", "người làm đơn"),
                                   ("NGƯỜI LÀM ĐƠN", "chữ ký người làm đơn")]),
    "thu-moi": dict(
        ten="Thư mời",
        truong=DAU + [F("kinh_gui"), F("ten_su_kien"), F("ngay_to_chuc", "d"), F("gio"), F("dia_diem"),
                      F("noi_dung", "ds", False), F("chuong_trinh", "lo", False), F("han_xac_nhan", "d", False),
                      F("lien_he", "o", False), F("noi_nhan", "ds", False), F("quyen_han", "s", False),
                      F("chuc_vu_ky"), F("nguoi_ky")],
        dau_hieu=DAU_HIEU_CHUNG + [("THƯ MỜI", "tên văn bản"), ("Số:", "số, ký hiệu"), ("Kính gửi", "người được mời"),
                                   ("Thời gian", "thời gian"), ("Địa điểm", "địa điểm"),
                                   ("Trân trọng kính mời", "câu mời")]),
    "bao-cao-tuan": dict(
        ten="Báo cáo tuần",
        truong=DAU + [F("tuan"), F("tu_ngay", "d"), F("den_ngay", "d"), F("kinh_gui", "ds"),
                      F("cong_viec", "lo"), F("kho_khan", "ds", False), F("de_xuat", "ds", False),
                      F("ke_hoach_tuan_toi", "ds")] + KY_NN,
        dau_hieu=DAU_HIEU_CHUNG + [("BÁO CÁO TUẦN", "tên văn bản"), ("Số:", "số, ký hiệu"), ("Kính gửi", "nơi nhận báo cáo"),
                                   ("Kết quả công việc", "bảng kết quả"), ("Kế hoạch tuần tới", "kế hoạch tuần tới"),
                                   ("Nơi nhận", "nơi nhận")]),
    "bao-cao-thang": dict(
        ten="Báo cáo tháng",
        truong=DAU + [F("thang"), F("nam"), F("kinh_gui", "ds"), F("tinh_hinh_chung", "ds"), F("chi_tieu", "lo"),
                      F("nguyen_nhan", "ds", False), F("ke_hoach_thang_sau", "ds"), F("kien_nghi", "ds", False)] + KY_NN,
        dau_hieu=DAU_HIEU_CHUNG + [("BÁO CÁO THÁNG", "tên văn bản"), ("Số:", "số, ký hiệu"), ("Kính gửi", "nơi nhận báo cáo"),
                                   ("Tình hình chung", "tình hình chung"), ("Chỉ tiêu", "bảng chỉ tiêu"),
                                   ("Kế hoạch tháng sau", "kế hoạch tháng sau"), ("Nơi nhận", "nơi nhận")]),
    "giay-de-nghi-thanh-toan": dict(
        ten="Giấy đề nghị thanh toán",
        truong=[F("co_quan_chu_quan", "s", False), F("co_quan"), F("so", "s", False), F("ky_hieu", "s", False),
                F("dia_danh"), F("ngay", "d"), F("kinh_gui"),
                F("nguoi_de_nghi", "o"), F("ly_do"), F("khoan_muc", "lo"), F("tong_tien", "tien"),
                F("so_tien_bang_chu"), F("hinh_thuc"), F("thong_tin_nhan", "o", False),
                F("chung_tu_kem", "s", False), F("truong_bo_phan", "s", False), F("ke_toan_truong", "s", False),
                F("giam_doc", "s", False)],
        dau_hieu=DAU_HIEU_CHUNG + [("GIẤY ĐỀ NGHỊ THANH TOÁN", "tên văn bản"), ("Kính gửi", "người duyệt"),
                                   ("Tổng cộng", "dòng tổng"), ("Bằng chữ", "số tiền bằng chữ"),
                                   ("Hình thức thanh toán", "hình thức thanh toán"), ("NGƯỜI ĐỀ NGHỊ", "chữ ký người đề nghị"),
                                   ("KẾ TOÁN TRƯỞNG", "chữ ký kế toán trưởng"), ("GIÁM ĐỐC", "chữ ký giám đốc")]),
    "bien-ban-ban-giao": dict(
        ten="Biên bản bàn giao",
        truong=DAU + [F("noi_dung_ban_giao"), F("ngay_ban_giao", "d"), F("dia_diem"),
                      F("ben_giao", "o"), F("ben_nhan", "o"), F("danh_muc", "lo"),
                      F("ghi_chu", "ds", False), F("nguoi_chung_kien", "o", False)],
        dau_hieu=DAU_HIEU_CHUNG + [("BIÊN BẢN BÀN GIAO", "tên văn bản"), ("Số:", "số, ký hiệu"), ("Bên giao", "bên giao"),
                                   ("Bên nhận", "bên nhận"), ("Danh mục bàn giao", "danh mục bàn giao"),
                                   ("ĐẠI DIỆN BÊN GIAO", "chữ ký bên giao"), ("ĐẠI DIỆN BÊN NHẬN", "chữ ký bên nhận")]),
    "ke-hoach": dict(
        ten="Kế hoạch công việc",
        truong=DAU + [F("trich_yeu"), F("can_cu", "ds", False), F("muc_tieu", "ds"), F("hang_muc", "lo"),
                      F("kinh_phi", "s", False), F("to_chuc_thuc_hien", "ds", False)] + KY_NN,
        dau_hieu=DAU_HIEU_CHUNG + [("KẾ HOẠCH", "tên văn bản"), ("Số:", "số, ký hiệu"), ("Mục tiêu", "mục tiêu"),
                                   ("Nội dung và tiến độ", "bảng tiến độ"), ("Nơi nhận", "nơi nhận")]),
    "giay-xac-nhan": dict(
        ten="Giấy xác nhận",
        truong=DAU + [F("ho_ten"), F("thong_tin", "lo"), F("noi_dung", "ds"), F("muc_dich"),
                      F("han_gia_tri", "d", False), F("noi_nhan", "ds", False), F("quyen_han", "s", False),
                      F("chuc_vu_ky"), F("nguoi_ky")],
        dau_hieu=DAU_HIEU_CHUNG + [("GIẤY XÁC NHẬN", "tên văn bản"), ("Số:", "số, ký hiệu"), ("xác nhận", "câu xác nhận"),
                                   ("Họ và tên", "người được xác nhận"), ("được cấp để", "mục đích cấp giấy")]),
}

# các trường con của khối (o / lo). Khai riêng để kiểm đủ tên trường con
CON = {
    ("bien-ban-hop", "chu_toa"): [F("ten"), F("chuc_vu")],
    ("bien-ban-hop", "thu_ky"): [F("ten"), F("chuc_vu")],
    ("bien-ban-hop", "thanh_phan"): [F("ten"), F("chuc_vu"), F("don_vi", "s", False)],
    ("bien-ban-hop", "cong_viec"): [F("viec"), F("nguoi_phu_trach"), F("han", "d")],
    ("don", "nguoi_lam_don"): [F("ho_ten"), F("chuc_vu"), F("bo_phan")],
    ("don", "chi_tiet"): [F("nhan"), F("gia_tri")],
    ("don", "xac_nhan"): [F("chuc_vu"), F("ten", "s", False)],
    ("thu-moi", "chuong_trinh"): [F("gio"), F("noi_dung")],
    ("thu-moi", "lien_he"): [F("ten"), F("dien_thoai"), F("email", "s", False)],
    ("bao-cao-tuan", "cong_viec"): [F("viec"), F("nguoi"), F("tien_do")],
    ("bao-cao-thang", "chi_tieu"): [F("chi_tieu"), F("ke_hoach"), F("thuc_hien"), F("ty_le", "s", False)],
    ("giay-de-nghi-thanh-toan", "nguoi_de_nghi"): [F("ho_ten"), F("bo_phan"), F("chuc_vu", "s", False)],
    ("giay-de-nghi-thanh-toan", "khoan_muc"): [F("noi_dung"), F("so_tien", "tien")],
    ("giay-de-nghi-thanh-toan", "thong_tin_nhan"): [F("chu_tai_khoan"), F("so_tai_khoan"), F("ngan_hang")],
    ("bien-ban-ban-giao", "ben_giao"): [F("don_vi"), F("dai_dien"), F("chuc_vu")],
    ("bien-ban-ban-giao", "ben_nhan"): [F("don_vi"), F("dai_dien"), F("chuc_vu")],
    ("bien-ban-ban-giao", "danh_muc"): [F("ten"), F("don_vi_tinh"), F("so_luong"), F("tinh_trang")],
    ("bien-ban-ban-giao", "nguoi_chung_kien"): [F("ten"), F("chuc_vu")],
    ("ke-hoach", "hang_muc"): [F("cong_viec"), F("nguoi_phu_trach"), F("bat_dau", "d"), F("ket_thuc", "d")],
    ("giay-xac-nhan", "thong_tin"): [F("nhan"), F("gia_tri")],
}


def _truong_day_du(loai):
    """Danh sách trường của loại, với kiểu o/lo đã gắn trường con."""
    out = []
    for k, kind, bb in LOAI[loai]["truong"]:
        if kind in ("o", "lo"):
            kind = (kind, CON[(loai, k)])
        out.append((k, kind, bb))
    return out


# ---------------------------------------------------------------- ngày, số tiền
def doc_ngay(s):
    """Trả (ngày, tháng, năm) hoặc None nếu không hiểu/không hợp lệ."""
    s = str(s).strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})", s)
        if not m:
            return None
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        datetime.date(y, mo, d)
    except ValueError:
        return None
    return d, mo, y


def so_nguyen(s):
    """'12.500.000 đồng' -> 12500000; không có chữ số -> None."""
    ds = re.sub(r"\D", "", str(s))
    return int(ds) if ds else None


def bo_dau_thuong(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").lower()


# ---------------------------------------------------------------- kiểm dữ liệu
def _thieu(path, them=""):
    return f"Thiếu trường bắt buộc: {path}" + (f" {them}" if them else "")


def _kiem_gia_tri(obj, k, kind, bb, path, out):
    co = isinstance(obj, dict) and k in obj
    v = obj.get(k) if co else None
    if kind == "so":
        if not co or v is None:
            out.append(_thieu(path, '(nếu chưa có số thì ghi "so": "")'))
        return
    trong = (not co) or v is None or (isinstance(v, str) and not v.strip()) or \
        (isinstance(v, (list, dict)) and len(v) == 0)
    if trong:
        if bb:
            out.append(_thieu(path))
        return
    if kind == "s":
        if isinstance(v, (dict, list)):
            out.append(f"Sai kiểu trường {path}: cần là chữ")
    elif kind == "d":
        if doc_ngay(v) is None:
            out.append(f"Ngày không hợp lệ ở trường {path}: '{v}' (ghi 2026-11-05 hoặc 05/11/2026)")
    elif kind == "tien":
        if so_nguyen(v) is None:
            out.append(f"Trường {path} phải có chữ số (số tiền): '{v}'")
    elif kind in ("ds", "db"):
        if not isinstance(v, list):
            out.append(f"Sai kiểu trường {path}: cần là danh sách")
            return
        for i, x in enumerate(v):
            if kind == "db" and isinstance(x, dict):
                if not str(x.get("noi_dung", "")).strip():
                    out.append(_thieu(f"{path}[{i}].noi_dung"))
            elif isinstance(x, (dict, list)) or not str(x).strip():
                out.append(_thieu(f"{path}[{i}]"))
    elif isinstance(kind, tuple) and kind[0] == "o":
        if not isinstance(v, dict):
            out.append(f"Sai kiểu trường {path}: cần là khối {{...}}")
            return
        for k2, kd2, bb2 in kind[1]:
            _kiem_gia_tri(v, k2, kd2, bb2, f"{path}.{k2}", out)
    elif isinstance(kind, tuple) and kind[0] == "lo":
        if not isinstance(v, list):
            out.append(f"Sai kiểu trường {path}: cần là danh sách khối")
            return
        for i, x in enumerate(v):
            if not isinstance(x, dict):
                out.append(f"Sai kiểu trường {path}[{i}]: cần là khối {{...}}")
                continue
            for k2, kd2, bb2 in kind[1]:
                _kiem_gia_tri(x, k2, kd2, bb2, f"{path}[{i}].{k2}", out)


def kiem_hop_le(spec, loai):
    """Trả danh sách thông báo lỗi dữ liệu (rỗng nếu đủ)."""
    if loai not in LOAI:
        return [f"Loại '{loai}' không có. Các loại mở rộng: {', '.join(LOAI)}"]
    out = []
    for k, kind, bb in _truong_day_du(loai):
        _kiem_gia_tri(spec, k, kind, bb, k, out)
    if not out:
        out += _kiem_them(spec, loai)
    return out


def _kiem_them(spec, loai):
    out = []
    if loai == "giay-de-nghi-thanh-toan":
        tong = sum(so_nguyen(x["so_tien"]) for x in spec["khoan_muc"])
        if so_nguyen(spec["tong_tien"]) != tong:
            out.append(f"Trường tong_tien ({spec['tong_tien']}) không khớp tổng các khoản ({tong:,}). "
                       "Sửa tong_tien hoặc so_tien của các dòng trong khoan_muc.".replace(",", "."))
        if "chuyen khoan" in bo_dau_thuong(spec["hinh_thuc"]) and not spec.get("thong_tin_nhan"):
            out.append("Thiếu trường bắt buộc: thong_tin_nhan (hình thức chuyển khoản cần chủ tài khoản, số tài khoản, ngân hàng)")
    if loai == "bao-cao-tuan":
        if _so_sanh(spec["tu_ngay"], spec["den_ngay"]) > 0:
            out.append("Trường tu_ngay phải trước hoặc bằng den_ngay")
    if loai == "ke-hoach":
        for i, h in enumerate(spec["hang_muc"]):
            if _so_sanh(h["bat_dau"], h["ket_thuc"]) > 0:
                out.append(f"hang_muc[{i}].bat_dau phải trước hoặc bằng hang_muc[{i}].ket_thuc")
    return out


def _so_sanh(a, b):
    da, db = doc_ngay(a), doc_ngay(b)
    ka, kb = (da[2], da[1], da[0]), (db[2], db[1], db[0])
    return (ka > kb) - (ka < kb)


def sinh(spec, loai):
    """Tạo đối tượng Document cho một loại mở rộng. Dữ liệu sai thì ném LoiDuLieu."""
    loi = kiem_hop_le(spec, loai)
    if loi:
        raise LoiDuLieu(loi)
    import _dung_mo_rong
    return _dung_mo_rong.dung(spec, loai)


def mo_ta(loai=None):
    """Chữ liệt kê loại, hoặc trường bắt buộc/tùy chọn của một loại."""
    if loai is None:
        return "\n".join(f"  {k:<26} {v['ten']}" for k, v in LOAI.items())
    if loai not in LOAI:
        return f"Loại '{loai}' không có."
    dong = [f"{loai}: {LOAI[loai]['ten']}"]

    def ve(fields, thut):
        for k, kind, bb in fields:
            ten_kind = {"s": "chữ", "so": "số (được để \"\")", "d": "ngày", "ds": "danh sách chữ", "db": "danh sách diễn biến",
                        "tien": "số tiền"}.get(kind, "khối" if kind == "o" else "danh sách khối")
            dong.append(f"{thut}{k}  [{ten_kind}]  {'BẮT BUỘC' if bb else 'tùy chọn'}")
            if kind in ("o", "lo"):
                ve(CON[(loai, k)], thut + "    ")
    ve(LOAI[loai]["truong"], "  ")
    return "\n".join(dong)


# ---------------------------------------------------------------- nhận diện + kiểm thể thức file Word
CHU_KY_NHIEU_COT = {"bien-ban-hop", "don", "giay-de-nghi-thanh-toan", "bien-ban-ban-giao"}


def doc_loai(doc):
    """Loại mở rộng ghi trong thuộc tính file (subject); file loại cơ bản hoặc file khác thì trả None."""
    try:
        s = doc.core_properties.subject or ""
    except Exception:
        return None
    if s.startswith("word-docs:") and s[9:] in LOAI:
        return s[9:]
    return None


def kiem_the_thuc(doc, van, loai, dat, hong):
    """Kiểm dấu hiệu thể thức riêng của loại. dat/hong là hàm in kết quả của kiem_tra.py."""
    print(f"-- Kiểm thể thức: {LOAI[loai]['ten']} --")
    thap = van.lower()
    for chuoi, ten in LOAI[loai]["dau_hieu"]:
        if chuoi.lower() in thap:
            dat("Có " + ten)
        else:
            hong("Thiếu " + ten + f" (không thấy '{chuoi}')")
    if re.search(r"ngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4}", van):
        dat("Có dòng địa danh, ngày tháng năm")
    else:
        hong("Thiếu dòng 'ngày .. tháng .. năm ....'")
    # cột STT đủ rộng cho chữ "STT" (không gãy thành "ST" / "T")
    from docx.oxml.ns import qn
    xau = []
    for i, t in enumerate(doc.tables, start=1):
        if t.rows and t.rows[0].cells[0].text.strip().upper() == "STT":
            g = t._tbl.tblGrid.findall(qn("w:gridCol"))
            w = int(g[0].get(qn("w:w"), "0")) if g else 0
            if w < 800:
                xau.append(f"bảng {i} (cột STT rộng {w}, cần từ 800)")
    (hong if xau else dat)("Cột STT quá hẹp: " + "; ".join(xau) if xau else "Cột STT đủ rộng ở mọi bảng")
    # khối chữ ký nhiều cột: họ tên người ký của mọi cột nằm cùng một hàng của bảng
    if loai in CHU_KY_NHIEU_COT:
        t = doc.tables[-1]
        loi = []
        if len(t.rows) != 3 or len(t.rows[0].cells) < 2:
            loi.append("bảng chữ ký phải có 3 hàng (tiêu đề, ghi chú ký, họ tên) và từ 2 cột")
        else:
            for ci, c in enumerate(t.rows[2].cells, start=1):
                if len(c.paragraphs) != 1:
                    loi.append(f"cột {ci}: ô họ tên có {len(c.paragraphs)} đoạn")
        (hong if loi else dat)("Chữ ký nhiều cột lệch hàng: " + "; ".join(loi) if loi else
                               f"Họ tên người ký của {len(t.rows[2].cells)} cột nằm cùng một hàng")
    if loai == "quyet-dinh":
        xml = doc.part.numbering_part.element.xml
        ids = set()
        for a in re.finditer(r'<w:abstractNum [^>]*w:abstractNumId="(\d+)"(.*?)</w:abstractNum>', xml, flags=re.S):
            if 'w:lvlText w:val="Điều %1."' in a.group(2):
                ids.add(a.group(1))
        nums = set()
        for n in re.finditer(r'<w:num [^>]*w:numId="(\d+)"[^>]*>\s*<w:abstractNumId w:val="(\d+)"', xml):
            if n.group(2) in ids:
                nums.add(n.group(1))
        dem = 0
        for p in doc.paragraphs:
            nid = p._p.xpath("./w:pPr/w:numPr/w:numId/@w:val")
            if nid and nid[0] in nums:
                dem += 1
        (dat if dem else hong)(f"Có {dem} điều đánh số tự động (Điều 1, Điều 2...)" if dem else
                               "Chưa có điều nào đánh số 'Điều 1.' tự động")


def _lay_la(spec, loai):
    """Các giá trị chữ trong spec cần thấy trong file Word: [(đường dẫn, kiểu, giá trị)]."""
    out = []

    def di(v, kind, path):
        if v is None:
            return
        if kind in ("o", "lo") or (isinstance(kind, tuple)):
            sub = kind[1]
            if kind[0] == "o":
                for k2, kd2, _ in sub:
                    if isinstance(v, dict) and k2 in v:
                        di(v[k2], kd2, f"{path}.{k2}")
            else:
                for i, x in enumerate(v if isinstance(v, list) else []):
                    for k2, kd2, _ in sub:
                        if isinstance(x, dict) and k2 in x:
                            di(x[k2], kd2, f"{path}[{i}].{k2}")
        elif kind in ("ds", "db"):
            for i, x in enumerate(v if isinstance(v, list) else []):
                if isinstance(x, dict):
                    for kk in ("nguoi", "noi_dung"):
                        if x.get(kk):
                            out.append((f"{path}[{i}].{kk}", "s", x[kk]))
                else:
                    out.append((f"{path}[{i}]", "ds", x))
        elif kind == "so":
            if str(v).strip():
                out.append((path, "s", v))
        else:
            if str(v).strip():
                out.append((path, kind, v))

    for k, kind, bb in _truong_day_du(loai):
        if k in spec:
            di(spec[k], kind, k)
    return out


def kiem_spec_mo_rong(spec, van, loai, dat, hong):
    """Đối chiếu dữ liệu đã yêu cầu với file Word: trường bắt buộc đủ, mọi giá trị đều có mặt."""
    mau = spec.get("mau") or spec.get("loai")
    if mau != loai:
        hong(f"JSON ghi loại '{mau}' nhưng file Word là loại '{loai}'")
        return
    loi = kiem_hop_le(spec, loai)
    if loi:
        for m in loi[:6]:
            hong("Dữ liệu: " + m)
        return
    dat("JSON có đủ trường bắt buộc của loại này")

    def chuan(s):
        return re.sub(r"\s+", " ", str(s).replace("**", "")).strip().casefold()
    van_c = chuan(van)
    thieu = []
    for path, kind, v in _lay_la(spec, loai):
        if kind == "d":
            t = doc_ngay(v)
            d, m, y = t
            dang = [f"{d:02d}/{m:02d}/{y}", f"ngày {d:02d} tháng {m:02d} năm {y}", f"ngày {d} tháng {m} năm {y}"]
            if not any(x in van_c for x in dang):
                thieu.append(f"{path}: {v}")
        else:
            txt = str(v).strip()
            if kind == "ds":
                txt = txt.lstrip("- ").rstrip(";.,") if path.startswith("noi_nhan") else txt
            if chuan(txt) not in van_c:
                thieu.append(f"{path}: {chuan(txt)[:50]}")
    if thieu:
        hong(f"Thiếu {len(thieu)} giá trị so với dữ liệu yêu cầu (bị ăn bớt?): " + " || ".join(thieu[:6]))
    else:
        dat("Mọi giá trị trong JSON đều có mặt trong file Word")
