# -*- coding: utf-8 -*-
"""Tạo hàng loạt báo giá Word: mỗi khách một file, từ danh sách khách (Excel/CSV) và một file Word mẫu có chỗ điền {{...}}.

  python scripts/tao_bao_gia.py --mau mau-bao-gia.docx --khach khach.csv --hang hang.csv --ra ket-qua/bao-gia

Mọi phép tính (thành tiền, VAT, tổng, số tiền bằng chữ) do code làm, không do AI tính.
Chạy với --soi-mau để chỉ liệt kê các chỗ điền trong file mẫu.
"""
import argparse
import copy
import csv
import datetime
import io
import os
import re
import sys
sys.dont_write_bytecode = True
import unicodedata
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

import _chung
from _chung import MAU_CHO_DIEN, chuan_hoa_khoa, tim_cho_dien, thay_cho_dien, thay_trong_phan_tu, van_ban_doan

from docx import Document
from docx.oxml.ns import qn

KHOA_HANG = ["stt", "ten_hang", "dvt", "so_luong", "don_gia", "thanh_tien"]
KHOA_TINH = ["tong_tien_hang", "ty_le_vat", "tien_vat", "tong_cong", "bang_chu", "ngay", "so_bao_gia", "stt_khach"]


def loi(msg):
    print("LỖI: " + msg)
    sys.exit(2)


# ------------------------------------------------------------------ số tiền bằng chữ
CHU_SO = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _doc_3(n, day_du):
    """Đọc số từ 0 đến 999. day_du=True nghĩa là phải đọc cả 'không trăm' khi có số đứng trước."""
    tram, chuc, dv = n // 100, (n // 10) % 10, n % 10
    out = []
    if tram > 0 or day_du:
        out.append(CHU_SO[tram] + " trăm")
    if chuc > 1:
        out.append(CHU_SO[chuc] + " mươi")
    elif chuc == 1:
        out.append("mười")
    elif (tram > 0 or day_du) and dv > 0:
        out.append("lẻ")
    if dv > 0:
        if chuc > 1 and dv == 1:
            out.append("mốt")
        elif chuc >= 1 and dv == 5:
            out.append("lăm")
        elif chuc > 1 and dv == 4:
            out.append("tư")
        else:
            out.append(CHU_SO[dv])
    return " ".join(out)


def so_thanh_chu(n):
    n = int(n)
    if n < 0:
        return "âm " + so_thanh_chu(-n)
    if n == 0:
        return "không"
    if n >= 10 ** 15:
        loi("Số tiền quá lớn để đọc bằng chữ")
    don_vi = ["", " nghìn", " triệu", " tỷ", " nghìn tỷ"]
    nhom = []
    while n > 0:
        nhom.append(n % 1000)
        n //= 1000
    out = []
    for i in range(len(nhom) - 1, -1, -1):
        g = nhom[i]
        if g == 0:
            continue
        day_du = i < len(nhom) - 1  # không phải nhóm đầu thì đọc đủ trăm
        out.append(_doc_3(g, day_du).strip() + don_vi[i])
    return " ".join(out)


def so_tien_bang_chu(n):
    """1.250.000 -> 'Một triệu hai trăm năm mươi nghìn đồng chẵn.'"""
    s = so_thanh_chu(n) + " đồng chẵn."
    return s[0].upper() + s[1:]


# ------------------------------------------------------------------ định dạng số kiểu Việt Nam
def lam_tron(x):
    return x.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def vn_tien(x):
    n = int(lam_tron(Decimal(x)))
    s = f"{abs(n):,}".replace(",", ".")
    return ("-" if n < 0 else "") + s


def vn_so(x):
    x = Decimal(x)
    if x == x.to_integral_value():
        return vn_tien(x)
    s = format(x.normalize(), "f")
    ph = s.split(".")
    return f"{int(ph[0]):,}".replace(",", ".") + "," + ph[1]


def doc_decimal(v, ten_cot, dong):
    s = str(v).strip()
    if s == "":
        loi(f"Dòng {dong}: cột '{ten_cot}' đang trống, cần có số.")
    s2 = re.sub(r"(?i)\s*(vnđ|vnd|đồng|đ|₫)\s*$", "", s).strip()
    if not re.fullmatch(r"[-+]?[\d.,\s]+", s2) or not any(c.isdigit() for c in s2):
        loi(f"Dòng {dong}: cột '{ten_cot}' có giá trị '{s}' không phải số.")
    s2 = s2.replace(" ", "")
    if "," in s2 and "." in s2:
        if s2.rfind(",") > s2.rfind("."):
            s2 = s2.replace(".", "").replace(",", ".")
        else:
            s2 = s2.replace(",", "")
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
        loi(f"Dòng {dong}: cột '{ten_cot}' có giá trị '{s}' không phải số.")


# ------------------------------------------------------------------ đọc dữ liệu
def doc_bang(path, sheet=None):
    if not os.path.exists(path):
        loi(f"Không thấy file {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext in (".csv", ".txt", ".tsv"):
        raw = open(path, "rb").read()
        text = None
        for enc in ("utf-8-sig", "utf-16", "cp1258", "cp1252"):
            try:
                text = raw.decode(enc)
                break
            except Exception:
                continue
        if text is None:
            loi(f"Không đọc được bảng mã của {path}. Hãy lưu lại dạng CSV UTF-8.")
        d1 = text.split("\n", 1)[0]
        delim = max([",", ";", "\t", "|"], key=lambda d: d1.count(d))
        rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    elif ext in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        wb = load_workbook(path, data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        rows = []
        for r in ws.iter_rows(values_only=True):
            if r is None or all(c is None or str(c).strip() == "" for c in r):
                continue
            rows.append(["" if c is None else (c.strftime("%d/%m/%Y") if hasattr(c, "strftime") else
                         (str(int(c)) if isinstance(c, float) and c == int(c) else str(c))) for c in r])
    else:
        loi("Chỉ nhận file .csv hoặc .xlsx")
    if len(rows) < 2:
        loi(f"{path} cần có dòng tiêu đề và ít nhất một dòng dữ liệu")
    tieu = [chuan_hoa_khoa(c) for c in rows[0]]
    if any(t == "" for t in tieu):
        loi(f"{path}: dòng tiêu đề có ô trống")
    if len(set(tieu)) != len(tieu):
        loi(f"{path}: dòng tiêu đề có hai cột trùng tên (sau khi bỏ dấu và viết thường)")
    out = []
    for i, r in enumerate(rows[1:], start=2):
        r = list(r) + [""] * (len(tieu) - len(r))
        out.append((i, {t: str(v).strip() for t, v in zip(tieu, r)}))
    return tieu, out


# ------------------------------------------------------------------ tên file an toàn cho Windows
KY_TU_CAM = r'[\\/:*?"<>|\x00-\x1f]'
TEN_RIENG = {"con", "prn", "aux", "nul", *{f"com{i}" for i in range(1, 10)}, *{f"lpt{i}" for i in range(1, 10)}}


def ten_file_an_toan(s, toi_da=90):
    s = unicodedata.normalize("NFC", str(s))
    s = re.sub(r'["“”]', "", s)
    s = re.sub(KY_TU_CAM, "-", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"-{2,}", "-", s)
    s = s[:toi_da].rstrip(" .-")
    if not s or s.lower() in TEN_RIENG:
        s = "khach-" + s
    return s


# ------------------------------------------------------------------ tính toán
def tinh_khach(items, vat):
    """items: list dict có so_luong, don_gia (Decimal). Trả về dict các số đã tính."""
    dong = []
    tong = Decimal(0)
    for it in items:
        tt = lam_tron(it["so_luong"] * it["don_gia"])
        dong.append(tt)
        tong += tt
    tien_vat = lam_tron(tong * Decimal(vat) / Decimal(100))
    return {"thanh_tien": dong, "tong_tien_hang": tong, "tien_vat": tien_vat, "tong_cong": tong + tien_vat}


def chuan_bi(args):
    tk, kh = doc_bang(args.khach, args.sheet_khach)
    cot_ten = chuan_hoa_khoa(args.cot_ten)
    if cot_ten not in tk:
        loi(f"File khách không có cột '{args.cot_ten}' (các cột có: {', '.join(tk)}). Dùng --cot-ten để chỉ cột tên khách.")
    # kiểm tra tên khách
    ten_thay = {}
    for dong, d in kh:
        if not d[cot_ten]:
            loi(f"File khách dòng {dong}: tên khách đang trống.")
        k = re.sub(r"\s+", " ", d[cot_ten]).lower()
        if k in ten_thay and not args.cho_phep_trung_ten:
            loi(f"Tên khách '{d[cot_ten]}' xuất hiện ở dòng {ten_thay[k]} và dòng {dong}. Nếu đúng là hai báo giá khác nhau cho cùng một khách, thêm --cho-phep-trung-ten.")
        ten_thay[k] = dong
    khach = []
    if args.hang:
        th, hg = doc_bang(args.hang, args.sheet_hang)
        khoa = chuan_hoa_khoa(args.khoa) if args.khoa else cot_ten
        if khoa not in th:
            loi(f"File hàng không có cột '{khoa}' để nối với khách (các cột có: {', '.join(th)}).")
        if khoa not in tk:
            loi(f"File khách không có cột '{khoa}' để nối với hàng.")
        for c in ("ten_hang", "so_luong", "don_gia"):
            if c not in th:
                loi(f"File hàng cần có cột '{c}' (các cột có: {', '.join(th)}).")
        theo = {}
        for dong, d in hg:
            theo.setdefault(re.sub(r"\s+", " ", d[khoa]).lower(), []).append((dong, d))
        dung = set()
        for dong, d in kh:
            k = re.sub(r"\s+", " ", d[khoa]).lower()
            if k not in theo:
                loi(f"Khách '{d[cot_ten]}' (dòng {dong}) không có dòng hàng nào trong file hàng.")
            dung.add(k)
            items = []
            for ds, h in theo[k]:
                it = dict(h)
                it["so_luong"] = doc_decimal(h["so_luong"], "so_luong", ds)
                it["don_gia"] = doc_decimal(h["don_gia"], "don_gia", ds)
                items.append(it)
            khach.append((dong, d, items))
        thua = [k for k in theo if k not in dung]
        if thua:
            loi("File hàng có dòng của khách không nằm trong danh sách khách: " + "; ".join(thua[:5]))
    else:
        for c in ("ten_hang", "so_luong", "don_gia"):
            if c not in tk:
                loi(f"Không có file hàng riêng nên file khách cần có cột '{c}' (các cột có: {', '.join(tk)}).")
        for dong, d in kh:
            it = dict(d)
            it["so_luong"] = doc_decimal(d["so_luong"], "so_luong", dong)
            it["don_gia"] = doc_decimal(d["don_gia"], "don_gia", dong)
            khach.append((dong, d, [it]))
    return cot_ten, tk, khach


def dict_khach(d, items, tinh, stt, args, ngay):
    kq = dict(d)
    kq.update({
        "tong_tien_hang": vn_tien(tinh["tong_tien_hang"]),
        "ty_le_vat": vn_so(Decimal(args.vat)),
        "tien_vat": vn_tien(tinh["tien_vat"]),
        "tong_cong": vn_tien(tinh["tong_cong"]),
        "bang_chu": so_tien_bang_chu(tinh["tong_cong"]),
        "ngay": ngay,
        "so_bao_gia": f"{args.tien_to_so}{stt:03d}",
        "stt_khach": str(stt),
    })
    return kq


def dict_hang(it, stt, tt):
    kq = {k: v for k, v in it.items() if isinstance(v, str)}
    kq.update({"stt": str(stt), "so_luong": vn_so(it["so_luong"]), "don_gia": vn_tien(it["don_gia"]),
               "thanh_tien": vn_tien(tt)})
    return kq


def tim_dong_hang(doc, khoa_hang):
    """Các hàng (w:tr) của bảng có chứa chỗ điền cấp hàng hóa."""
    out = []
    for tr in doc.element.body.iter(qn("w:tr")):
        van = "".join(van_ban_doan(p) for p in tr.iter(qn("w:p")))
        ks = {chuan_hoa_khoa(k) for k in MAU_CHO_DIEN.findall(van)}
        if ks & khoa_hang:
            # bỏ qua hàng lồng bên trong hàng khác
            out.append(tr)
    # chỉ giữ hàng trong cùng, không lấy hàng cha của hàng khác
    return [t for t in out if not any(o is not t and t in list(o.iterancestors(qn("w:tr"))) for o in out)]


def ra_thu_muc_moi(path):
    if not os.path.exists(path) or not os.listdir(path):
        os.makedirs(path, exist_ok=True)
        return path
    i = 2
    while os.path.exists(f"{path}_{i}") and os.listdir(f"{path}_{i}"):
        i += 1
    os.makedirs(f"{path}_{i}", exist_ok=True)
    return f"{path}_{i}"


def main():
    ap = argparse.ArgumentParser(description="Tạo báo giá hàng loạt từ file mẫu Word")
    ap.add_argument("--mau", required=True, help="file Word mẫu có chỗ điền {{...}}")
    ap.add_argument("--khach", help="danh sách khách .csv/.xlsx")
    ap.add_argument("--hang", help="danh sách hàng .csv/.xlsx (nhiều dòng cho mỗi khách), nối với khách bằng --khoa")
    ap.add_argument("--khoa", help="cột nối khách với hàng (mặc định là cột tên khách)")
    ap.add_argument("--cot-ten", default="ten_khach", help="cột tên khách (mặc định ten_khach)")
    ap.add_argument("--sheet-khach")
    ap.add_argument("--sheet-hang")
    ap.add_argument("--vat", default="10", help="thuế VAT theo phần trăm (mặc định 10)")
    ap.add_argument("--ngay", help="ngày báo giá dd/mm/yyyy (mặc định hôm nay)")
    ap.add_argument("--tien-to-so", default="BG-", help="tiền tố số báo giá, chỉ dùng nếu mẫu có {{so_bao_gia}}")
    ap.add_argument("--mau-ten", default="Báo giá - {ten}", help="kiểu tên file, {ten} là tên khách")
    ap.add_argument("--ra", default="ket-qua/bao-gia", help="thư mục chứa kết quả")
    ap.add_argument("--cho-phep-trung-ten", action="store_true")
    ap.add_argument("--soi-mau", action="store_true", help="chỉ liệt kê chỗ điền trong file mẫu rồi dừng")
    a = ap.parse_args()

    if not os.path.exists(a.mau):
        loi(f"Không thấy file mẫu {a.mau}")
    mau = Document(a.mau)
    cho = sorted(tim_cho_dien(mau))
    if a.soi_mau:
        print(f"File mẫu có {len(cho)} chỗ điền khác nhau:")
        for k in cho:
            print("  {{" + k + "}}  ->", chuan_hoa_khoa(k))
        return
    if not a.khach:
        loi("Thiếu --khach")
    try:
        Decimal(a.vat)
    except InvalidOperation:
        loi("--vat phải là số, ví dụ 10 hoặc 8")
    if a.ngay:
        m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})", a.ngay.strip())
        if not m:
            loi("--ngay phải có dạng dd/mm/yyyy")
        ngay = datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).strftime("%d/%m/%Y")
    else:
        ngay = datetime.date.today().strftime("%d/%m/%Y")
        print("Ngày báo giá: dùng ngày hôm nay " + ngay + " (đổi bằng --ngay)")

    cot_ten, tk, khach = chuan_bi(a)
    # kiểm tra file mẫu có chỗ điền nào không có dữ liệu
    khoa_hang_file = set(KHOA_HANG)
    if a.hang:
        th, _ = doc_bang(a.hang, a.sheet_hang)
        khoa_hang_file |= set(th)
    biet_khach = set(tk) | set(KHOA_TINH)
    cho_chuan = {k: chuan_hoa_khoa(k) for k in cho}
    dong_hang = tim_dong_hang(mau, khoa_hang_file - set(tk) | {"ten_hang", "so_luong", "don_gia", "thanh_tien", "stt", "dvt"})
    co_bang_hang = len(dong_hang) > 0
    thieu = []
    for k, kc in cho_chuan.items():
        if kc in biet_khach or (kc in khoa_hang_file):
            continue
        thieu.append(k)
    if thieu:
        loi("File mẫu có chỗ điền chưa có dữ liệu: " + ", ".join("{{" + k + "}}" for k in thieu)
            + ". Hãy thêm cột tương ứng vào file khách/hàng, hoặc sửa tên chỗ điền trong mẫu.")
    if not co_bang_hang:
        nhieu = [d for _, d, it in khach if len(it) > 1]
        if nhieu:
            loi("Có khách nhiều dòng hàng nhưng file mẫu không có hàng bảng nào chứa {{ten_hang}}, {{so_luong}}, {{don_gia}}, {{thanh_tien}}. "
                "Mẫu cần một bảng với một hàng mẫu chứa các chỗ điền đó.")
    # chỗ điền rỗng
    for dong, d, items in khach:
        for kc in set(cho_chuan.values()):
            if kc in d and d[kc] == "":
                loi(f"Khách '{d[cot_ten]}' (dòng {dong}): ô '{kc}' đang trống mà mẫu cần. Điền giá trị (hoặc dấu -) rồi chạy lại.")

    out_dir = ra_thu_muc_moi(a.ra)
    da_dung = set()
    ds_csv = []
    n_loi = 0
    for stt, (dong, d, items) in enumerate(khach, start=1):
        tinh = tinh_khach(items, a.vat)
        dk = dict_khach(d, items, tinh, stt, a, ngay)
        dk_chuan = {chuan_hoa_khoa(k): v for k, v in dk.items()}
        doc = Document(a.mau)
        # 1) nhân các hàng bảng cho từng mặt hàng
        for tr in tim_dong_hang(doc, khoa_hang_file - set(tk) | {"ten_hang", "so_luong", "don_gia", "thanh_tien", "stt", "dvt"}):
            cha = tr.getparent()
            moc = tr
            for j, it in enumerate(items, start=1):
                ban = copy.deepcopy(tr)
                dh = {chuan_hoa_khoa(k): v for k, v in dict_hang(it, j, tinh["thanh_tien"][j - 1]).items()}

                def tra_h(khoa, dh=dh, dk_chuan=dk_chuan):
                    kc = chuan_hoa_khoa(khoa)
                    if kc in dh:
                        return dh[kc]
                    if kc in dk_chuan:
                        return dk_chuan[kc]
                    return None
                thay_trong_phan_tu(ban, tra_h)
                moc.addnext(ban)
                moc = ban
            cha.remove(tr)
        # 2) phần còn lại
        dh0 = {chuan_hoa_khoa(k): v for k, v in dict_hang(items[0], 1, tinh["thanh_tien"][0]).items()} if len(items) == 1 else {}
        dh0.pop("stt", None)

        def tra(khoa):
            kc = chuan_hoa_khoa(khoa)
            if kc in dh0:  # khách chỉ có một mặt hàng: dùng giá trị đã định dạng
                return dh0[kc]
            if kc in dk_chuan:
                return dk_chuan[kc]
            return None
        thay_cho_dien(doc, tra)
        con = tim_cho_dien(doc)
        if con:
            n_loi += 1
            print(f"CẢNH BÁO: khách '{d[cot_ten]}' còn chỗ điền chưa thay: {sorted(con)}")
        ten = a.mau_ten.replace("{ten}", d[cot_ten])
        base = ten_file_an_toan(ten)
        ten_file = base + ".docx"
        i = 2
        while ten_file.lower() in da_dung:
            ten_file = f"{base} ({i}).docx"
            i += 1
        da_dung.add(ten_file.lower())
        doc.core_properties.title = ten_file[:-5]
        doc.core_properties.last_modified_by = ""
        doc.save(os.path.join(out_dir, ten_file))
        ds_csv.append([stt, d[cot_ten], ten_file, len(items), int(tinh["tong_tien_hang"]), int(tinh["tien_vat"]),
                       int(tinh["tong_cong"]), so_tien_bang_chu(tinh["tong_cong"])])
    with open(os.path.join(out_dir, "bang-doi-chieu.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stt", "ten_khach", "ten_file", "so_dong_hang", "tong_tien_hang", "tien_vat", "tong_cong", "bang_chu"])
        w.writerows(ds_csv)
    print(f"Đã tạo {len(khach)} file báo giá (VAT {a.vat}%), ngày {ngay}.")
    print("THU MUC RA:", out_dir)
    print("Bảng đối chiếu: bang-doi-chieu.csv (mở bằng Excel).")
    print("Việc tiếp theo: chạy scripts/kiem_tra.py, chưa được báo xong khi chưa chạy.")
    if n_loi:
        sys.exit(1)


if __name__ == "__main__":
    main()
