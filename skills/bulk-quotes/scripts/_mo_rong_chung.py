# -*- coding: utf-8 -*-
"""Phần dùng chung của bao_gia_mo_rong.py: đọc số, tên cột và tên gọi khác, tính tiền (số nguyên và Decimal, không float).

QUY TẮC LÀM TRÒN (một nơi duy nhất, bộ kiểm tính lại độc lập theo đúng các dòng này):
  1) Thành tiền mỗi dòng = số lượng x đơn giá, làm tròn đến 1 đồng, nửa đồng làm tròn LÊN.
  2) Chiết khấu = tỷ lệ của bậc x tiền hàng (hoặc cộng dồn theo bậc), làm tròn đến 1 đồng, nửa đồng làm tròn lên.
  3) Chiết khấu chia vào từng dòng theo tỷ lệ thành tiền; số đồng lẻ còn dư chia theo "phần dư lớn nhất",
     bằng nhau thì dòng đứng trước được trước. Tổng các phần chia luôn đúng bằng chiết khấu.
  4) Thuế GTGT tính theo từng mức thuế: (tổng tiền hàng sau chiết khấu của các dòng cùng mức) x mức thuế,
     làm tròn đến 1 đồng, nửa đồng làm tròn lên. Mức KCT (không chịu thuế) và 0% đều ra thuế 0.
  5) Tổng cộng = tiền hàng sau chiết khấu + tổng thuế các mức.
  6) Tạm ứng = tổng cộng x tỷ lệ, làm tròn đến 1 đồng, nửa đồng làm tròn lên; còn lại = tổng cộng - tạm ứng.
"""
import sys
sys.dont_write_bytecode = True

import csv
import datetime
import hashlib
import io
import json
import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

MUC_THUE = ("KCT", 0, 5, 8, 10)  # mức cho phép; luật đổi thì sửa ở đây


class LoiTep(Exception):
    """Lỗi cấp tệp hoặc tham số: dừng cả lần chạy (mã thoát 2)."""


class LoiKhach(Exception):
    """Lỗi của một khách: khách đó báo lỗi, các khách khác vẫn làm tiếp."""


# ---------------------------------------------------------------- chữ
def bo_dau(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def chuan_khoa(s):
    """'Tên khách' -> 'ten_khach'."""
    s = bo_dau(s).lower().strip()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def khoa_so_sanh(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s or ""))).strip().lower()


def bam_json(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def bam_tep(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- số và định dạng (một kiểu: 1.234.567 và dd/mm/yyyy)
def lam_tron(x):
    return int(Decimal(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def vn_tien(n):
    n = int(n)
    return ("-" if n < 0 else "") + f"{abs(n):,}".replace(",", ".")


def vn_so(x):
    x = Decimal(x)
    if x == x.to_integral_value():
        return vn_tien(int(x))
    ph = format(x.normalize(), "f").split(".")
    return f"{int(ph[0]):,}".replace(",", ".") + "," + ph[1]


def doc_so(v, ten_cot):
    """Đọc số kiểu Việt hoặc kiểu Anh ('1.250.000', '1,250,000', '1,5', '1850000 đ'). Sai thì LoiKhach."""
    s = str(v).strip()
    if s == "":
        raise LoiKhach(f"cột '{ten_cot}' đang trống, cần có số")
    s2 = re.sub(r"(?i)\s*(vnđ|vnd|đồng|đ|₫)\s*$", "", s).strip()
    if not re.fullmatch(r"[-+]?[\d.,\s]+", s2) or not any(c.isdigit() for c in s2):
        raise LoiKhach(f"cột '{ten_cot}' có giá trị '{s}' không phải số")
    s2 = s2.replace(" ", "")
    if "," in s2 and "." in s2:
        s2 = s2.replace(".", "").replace(",", ".") if s2.rfind(",") > s2.rfind(".") else s2.replace(",", "")
    elif "," in s2 or "." in s2:
        sep = "," if "," in s2 else "."
        parts = s2.split(sep)
        if len(parts) > 2:
            s2 = "".join(parts)
        elif len(parts[1]) == 3 and parts[0] not in ("0", "", "-") and len(parts[0].lstrip("+-")) <= 3:
            s2 = "".join(parts)
        elif sep == ",":
            s2 = parts[0] + "." + parts[1]
    try:
        return Decimal(s2)
    except InvalidOperation:
        raise LoiKhach(f"cột '{ten_cot}' có giá trị '{s}' không phải số")


def doc_phan_tram(v, ten_cot):
    s = re.sub(r"\s*%\s*$", "", str(v).strip())
    x = doc_so(s, ten_cot)
    if x < 0 or x > 100:
        raise LoiKhach(f"cột '{ten_cot}' có giá trị '{v}', cần từ 0 đến 100")
    return x


def doc_ngay(v, ten_cot="ngày"):
    """Nhận dd/mm/yyyy, d-m-yyyy, yyyy-mm-dd. Trả 'dd/mm/yyyy'. Không hiểu thì LoiKhach."""
    s = str(v).strip()
    m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})", s)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?", s)
        if not m:
            raise LoiKhach(f"cột '{ten_cot}' có giá trị '{s}' không phải ngày (dùng dd/mm/yyyy)")
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        return datetime.date(y, mo, d).strftime("%d/%m/%Y")
    except ValueError:
        raise LoiKhach(f"cột '{ten_cot}' có giá trị '{s}' là ngày không có thật")


def cong_ngay(ngay_dd, so_ngay):
    d = datetime.datetime.strptime(ngay_dd, "%d/%m/%Y").date()
    return (d + datetime.timedelta(days=int(so_ngay))).strftime("%d/%m/%Y")


def doc_thue(v, mac_dinh):
    """Trả 'KCT' hoặc số nguyên 0/5/8/10. Ô trống thì dùng mặc định."""
    s = str(v).strip()
    if s == "":
        return mac_dinh
    k = chuan_khoa(s)
    if k in ("kct", "khong_chiu_thue", "khong_chiu", "k_c_t", "kct_"):
        return "KCT"
    s2 = re.sub(r"\s*%\s*$", "", s)
    try:
        x = doc_so(s2, "thue_suat")
    except LoiKhach:
        raise LoiKhach(f"thuế suất '{s}' không hiểu; chỉ nhận 0, 5, 8, 10 (có thể kèm %) hoặc KCT (không chịu thuế)")
    if x != x.to_integral_value() or int(x) not in MUC_THUE:
        raise LoiKhach(f"thuế suất '{s}' không nằm trong các mức cho phép: 0%, 5%, 8%, 10%, KCT")
    return int(x)


def nhan_thue(t):
    return "KCT" if t == "KCT" else f"{t}%"


def thu_tu_thue(t):
    return -1 if t == "KCT" else t


def doi_thue_mac_dinh(s):
    try:
        return doc_thue(s, None)
    except LoiKhach as e:
        raise LoiTep("--vat: " + str(e))


# ---------------------------------------------------------------- chiết khấu bậc thang
def doc_bac(rows, theo):
    """rows: list dict {'tu':..., 'phan_tram':...} chữ gốc. Trả list (tu Decimal, pt Decimal) tăng dần."""
    if not rows:
        raise LoiTep("bảng bậc chiết khấu không có dòng nào")
    out = []
    try:
        for i, r in enumerate(rows, start=2):
            tu = doc_so(r["tu"], "tu")
            pt = doc_phan_tram(r["phan_tram"], "phan_tram")
            if tu < 0:
                raise LoiKhach("cột 'tu' không được âm")
            out.append((tu, pt))
    except LoiKhach as e:
        raise LoiTep(f"bảng bậc chiết khấu, dòng {i}: {e}")
    tus = [t for t, _ in out]
    if len(set(tus)) != len(tus):
        raise LoiTep("bảng bậc chiết khấu có hai bậc cùng mức 'tu'")
    out.sort(key=lambda x: x[0])
    return out


def chiet_khau(bac, theo, kieu, tong_hang, tong_sl):
    """Trả (số tiền chiết khấu nguyên, tỷ lệ hiển thị Decimal, ghi chú). bac=None thì không chiết khấu."""
    if not bac or tong_hang <= 0:
        return 0, Decimal(0), ""
    if theo == "so-luong":
        gia_tri = tong_sl
    else:
        gia_tri = Decimal(tong_hang)
    chon = None
    for tu, pt in bac:
        if gia_tri >= tu:
            chon = (tu, pt)
    if kieu == "luy-tien":
        tien = Decimal(0)
        for i, (tu, pt) in enumerate(bac):
            tran = bac[i + 1][0] if i + 1 < len(bac) else None
            if gia_tri <= tu:
                break
            phan = (min(gia_tri, tran) if tran is not None else gia_tri) - tu
            tien += phan * pt / Decimal(100)
        ck = lam_tron(tien)
        hien = (Decimal(ck) * 100 / Decimal(tong_hang)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return ck, hien.normalize() if hien != 0 else Decimal(0), "cộng dồn theo từng bậc tổng tiền hàng"
    if chon is None or chon[1] == 0:
        return 0, Decimal(0), ""
    ck = lam_tron(Decimal(tong_hang) * chon[1] / Decimal(100))
    if theo == "so-luong":
        ghi = f"đơn từ {vn_so(chon[0])} đơn vị hàng"
    else:
        ghi = f"đơn từ {vn_tien(int(chon[0]))} đồng"
    return ck, chon[1], ghi


def chia_phan_bo(tong, phan):
    """Chia số nguyên `tong` theo tỷ lệ list `phan` (số nguyên không âm); phần dư lớn nhất được trước, hoà thì dòng trước."""
    T = sum(phan)
    if tong == 0 or T == 0:
        return [0] * len(phan)
    co = [tong * p // T for p in phan]
    du = [tong * p % T for p in phan]
    con = tong - sum(co)
    thu_tu = sorted(range(len(phan)), key=lambda i: (-du[i], i))
    for i in thu_tu[:con]:
        co[i] += 1
    return co


def tinh_bao_gia(dong, bac=None, theo="tong-tien", kieu="ca-don", tam_ung=None):
    """dong: list dict có so_luong, don_gia (Decimal), thue ('KCT' hoặc số nguyên). Trả dict số đã tính, mọi tiền là int."""
    tt = [lam_tron(d["so_luong"] * d["don_gia"]) for d in dong]
    tong = sum(tt)
    tong_sl = sum((d["so_luong"] for d in dong), Decimal(0))
    ck, ck_ty, ck_ghi = chiet_khau(bac, theo, kieu, tong, tong_sl)
    pb = chia_phan_bo(ck, tt)
    sau = [t - c for t, c in zip(tt, pb)]
    theo_muc = {}
    for d, s in zip(dong, sau):
        theo_muc[d["thue"]] = theo_muc.get(d["thue"], 0) + s
    thue = []
    for m in sorted(theo_muc, key=thu_tu_thue):
        tien = 0 if m == "KCT" else lam_tron(Decimal(theo_muc[m]) * Decimal(m) / Decimal(100))
        thue.append((m, theo_muc[m], tien))
    tong_thue = sum(t[2] for t in thue)
    sau_ck = tong - ck
    tong_cong = sau_ck + tong_thue
    kq = {"thanh_tien": tt, "tong_hang": tong, "ck_tien": ck, "ck_ty_le": ck_ty, "ck_ghi_chu": ck_ghi, "ck_dong": pb,
          "sau_ck": sau_ck, "thue": thue, "tong_thue": tong_thue, "tong_cong": tong_cong}
    if tam_ung is not None:
        tu = lam_tron(Decimal(tong_cong) * Decimal(tam_ung) / Decimal(100))
        kq["tam_ung"] = tu
        kq["con_lai"] = tong_cong - tu
    return kq


# ---------------------------------------------------------------- tên cột và tên gọi khác
TEN_GOI = {
    "ten_khach": ["ten khach", "khach hang", "ten khach hang", "ten cong ty", "cong ty", "khach", "ten kh", "ten doi tac", "doi tac", "ben nhan"],
    "nguoi_lien_he": ["nguoi nhan", "nguoi lien he", "lien he", "nguoi dai dien", "nguoi nhan bao gia", "ten nguoi nhan", "contact", "nguoi lh", "a c"],
    "email": ["email", "e mail", "mail", "dia chi email", "email khach", "thu dien tu"],
    "dia_chi": ["dia chi", "dia chi khach", "dc"],
    "so_nguoi": ["so nguoi", "so khach", "so nguoi tham du", "sl nguoi", "so luong khach", "so nguoi du kien"],
    "ten_hang": ["ten hang", "hang hoa", "san pham", "mat hang", "ten san pham", "hang muc", "noi dung", "dich vu", "ten dich vu", "vat tu", "cong viec", "ten hang hoa", "ten hang muc"],
    "dvt": ["dvt", "don vi tinh", "don vi", "dv"],
    "so_luong": ["so luong", "sl", "luong", "khoi luong", "kl", "so gio", "so cong", "so ngay", "ngay cong", "nguoi ngay", "so ngay cong", "so luong gio"],
    "don_gia": ["don gia", "dg", "gia", "gia ban", "don gia vnd", "gia don vi", "don gia ngay", "don gia gio", "don gia cong"],
    "thue_suat": ["thue suat", "vat", "thue", "thue gtgt", "ty le vat", "vat %", "muc thue"],
    "nhom": ["nhom", "loai", "phan muc", "phan"],
    "cach_tinh": ["cach tinh", "hinh thuc tinh", "kieu tinh", "tinh theo"],
    "quy_cach": ["quy cach", "kich thuoc", "quy cach in"],
    "ma_hang_muc": ["ma hang muc", "ma hm", "ma"],
    "mo_ta": ["mo ta", "dien giai", "ghi chu hang muc"],
    "ten_du_an": ["ten du an", "du an"],
    "ten_su_kien": ["ten su kien", "su kien"],
    "ngay_to_chuc": ["ngay to chuc", "ngay dien ra"],
    "dia_diem": ["dia diem", "dia diem to chuc"],
    "ngay_giao": ["ngay giao", "han giao", "ngay giao du kien"],
    "dia_diem_thi_cong": ["dia diem thi cong", "cong trinh"],
    "thoi_gian_thi_cong": ["thoi gian thi cong", "thoi gian", "thoi han thi cong"],
    "pham_vi": ["pham vi", "pham vi cong viec"],
}
ALIAS = {}
for _c, _ds in TEN_GOI.items():
    for _d in _ds:
        ALIAS[chuan_khoa(_d)] = _c

TRUONG_KHACH_CHUNG = {"ten_khach", "nguoi_lien_he", "email", "dia_chi", "so_nguoi"}
TRUONG_DONG_CHUNG = {"ten_khach", "ten_hang", "dvt", "so_luong", "don_gia", "thue_suat", "nhom", "cach_tinh"}


def doc_anh_xa(ds):
    kq = {}
    for s in ds or []:
        if "=" not in s:
            raise LoiTep(f"--anh-xa '{s}' phải có dạng \"Tên cột của bạn=ten_truong\"")
        a, b = s.rsplit("=", 1)
        kq[chuan_khoa(a)] = chuan_khoa(b)
    return kq


def giai_cot(tieu_goc, hop_le, anh_xa, bo_cot, cot_khoa=None):
    """tieu_goc: tên cột như người dùng viết. hop_le: tập trường được phép. Trả (map goc->trường, chưa hiểu, trùng).
    Ưu tiên: --bo-cot, --anh-xa, cột khoá, trùng tên trường, tên gọi khác."""
    kq, la, dich = {}, [], {}
    for g in tieu_goc:
        k = chuan_khoa(g)
        if k in bo_cot:
            kq[g] = None
            continue
        if k in anh_xa:
            t = anh_xa[k]
        elif cot_khoa and k == cot_khoa:
            t = "__khoa"
        elif k in hop_le:
            t = k
        elif k in ALIAS and ALIAS[k] in hop_le:
            t = ALIAS[k]
        else:
            la.append(g)
            continue
        kq[g] = t
        dich.setdefault(t, []).append(g)
    trung = {t: gs for t, gs in dich.items() if len(gs) > 1}
    return kq, la, trung


# ---------------------------------------------------------------- đọc bảng
def doc_bang(path, sheet=None):
    """Trả (tiêu đề gốc, [(số dòng, {tiêu đề gốc: chữ})]). Lỗi cấp tệp thì LoiTep."""
    p = Path(path)
    if not p.is_file():
        raise LoiTep(f"không thấy tệp {path}")
    ext = p.suffix.lower()
    if ext in (".csv", ".txt", ".tsv"):
        raw = p.read_bytes()
        text = None
        for enc in ("utf-8-sig", "utf-16", "cp1258", "cp1252"):
            try:
                text = raw.decode(enc)
                break
            except Exception:
                continue
        if text is None:
            raise LoiTep(f"không đọc được bảng mã của {path}. Lưu lại dạng CSV UTF-8 rồi chạy lại.")
        d1 = text.split("\n", 1)[0]
        delim = max([",", ";", "\t", "|"], key=lambda d: d1.count(d))
        rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    elif ext in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook
        except ImportError:
            raise LoiTep("đọc .xlsx cần thư viện openpyxl. Cài: Mac python3 -m pip install openpyxl (hoặc ~/skill-venv/bin/pip), Windows python -m pip install openpyxl. Hoặc lưu bảng thành .csv.")
        wb = load_workbook(str(p), data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        rows = []
        for r in ws.iter_rows(values_only=True):
            if r is None or all(c is None or str(c).strip() == "" for c in r):
                continue
            rows.append(["" if c is None else (c.strftime("%d/%m/%Y") if hasattr(c, "strftime") else
                         (str(int(c)) if isinstance(c, float) and c == int(c) else str(c))) for c in r])
    else:
        raise LoiTep(f"{path}: chỉ nhận tệp .csv hoặc .xlsx")
    if len(rows) < 2:
        raise LoiTep(f"{path} cần có dòng tiêu đề và ít nhất một dòng dữ liệu")
    tieu = [c.strip() for c in rows[0]]
    if any(t == "" for t in tieu):
        raise LoiTep(f"{path}: dòng tiêu đề có ô trống")
    ks = [chuan_khoa(t) for t in tieu]
    if len(set(ks)) != len(ks):
        raise LoiTep(f"{path}: dòng tiêu đề có hai cột trùng tên (sau khi bỏ dấu và viết thường)")
    out = []
    for i, r in enumerate(rows[1:], start=2):
        r = list(r) + [""] * (len(tieu) - len(r))
        out.append((i, {t: str(v).strip() for t, v in zip(tieu, r)}))
    return tieu, out
