# -*- coding: utf-8 -*-
"""Kiểm tra tất định cả thư mục báo giá hàng loạt. Dòng cuối: 'KET QUA: DAT' hoặc 'KET QUA: KHONG DAT - lý do'.

  python scripts/kiem_tra.py ket-qua/bao-gia --khach khach.csv --hang hang.csv
(dùng đúng các tùy chọn --khoa --cot-ten --vat như lúc tạo)
Phần tính tiền ở đây viết lại độc lập: cộng bằng số nguyên, và đọc ngược số tiền bằng chữ về số để so với tổng.
"""
import argparse
import os
import re
import sys
sys.dont_write_bytecode = True
import unicodedata
from fractions import Fraction

import _chung
from _chung import MAU_CHO_DIEN, chuan_hoa_khoa, toan_van

from docx import Document

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LOI, CANH_BAO = [], []


def dat(m):
    print("[ĐẠT] " + m)


def hong(m):
    print("[LỖI] " + m)
    LOI.append(m)


def cb(m):
    print("[CHÚ Ý] " + m)
    CANH_BAO.append(m)


def chuan_cach(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s or "")).strip()


# ---- đọc số tiền bằng chữ về số (cách làm khác hẳn lúc tạo)
DIGIT = {"không": 0, "một": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "lăm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9}


def chu_ra_so(text):
    t = text.lower().replace("đồng chẵn", "").replace("đồng", "").replace(".", " ")
    toks = t.split()
    ket = 0
    cur = 0
    last = 0
    for w in toks:
        if w in DIGIT:
            last = DIGIT[w]
            cur += last
        elif w == "mươi":
            cur += last * 9  # chữ số vừa cộng thành hàng chục: d -> 10d
            last = 0
        elif w == "mười":
            cur += 10
            last = 0
        elif w == "trăm":
            cur += last * 99  # d -> 100d
            last = 0
        elif w in ("lẻ", "linh"):
            last = 0
        elif w in ("nghìn", "ngàn"):
            ket += cur * 1000
            cur = 0
            last = 0
        elif w == "triệu":
            ket += cur * 10 ** 6
            cur = 0
            last = 0
        elif w == "tỷ":
            ket += cur * 10 ** 9
            cur = 0
            last = 0
        else:
            return None
    return ket + cur


def vn(n):
    return f"{n:,}".replace(",", ".")


def phan_tich_so(v):
    s = re.sub(r"(?i)\s*(vnđ|vnd|đồng|đ|₫)\s*$", "", str(v).strip()).replace(" ", "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s or "." in s:
        sep = "," if "," in s else "."
        p = s.split(sep)
        if len(p) > 2 or (len(p[1]) == 3 and p[0] not in ("0", "") and len(p[0]) <= 3):
            s = "".join(p)
        elif sep == ",":
            s = p[0] + "." + p[1]
    return Fraction(s)


def lam_tron(f):
    return int((f * 2 + 1) // 2) if f >= 0 else -int((-f * 2 + 1) // 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("thu_muc", help="thư mục chứa các file báo giá")
    ap.add_argument("--khach", required=True)
    ap.add_argument("--hang")
    ap.add_argument("--khoa")
    ap.add_argument("--cot-ten", default="ten_khach")
    ap.add_argument("--vat", default="10")
    ap.add_argument("--mau-ten", default="Báo giá - {ten}")
    ap.add_argument("--cam", help="các chuỗi cấm xuất hiện (ví dụ tên khách cũ trong file mẫu), cách nhau dấu ;")
    ap.add_argument("--sheet-khach")
    ap.add_argument("--sheet-hang")
    a = ap.parse_args()
    from tao_bao_gia import doc_bang, ten_file_an_toan
    print("Kiểm tra thư mục:", a.thu_muc)
    if not os.path.isdir(a.thu_muc):
        hong("Không thấy thư mục kết quả")
        print("KET QUA: KHONG DAT - không thấy thư mục")
        sys.exit(1)
    tk, kh = doc_bang(a.khach, a.sheet_khach)
    cot = chuan_hoa_khoa(a.cot_ten)
    ten_ds = [d[cot] for _, d in kh]
    # ---- hàng của từng khách, đọc độc lập
    hang_khach = {}
    if a.hang:
        th, hg = doc_bang(a.hang, a.sheet_hang)
        khoa = chuan_hoa_khoa(a.khoa) if a.khoa else cot
        for _, h in hg:
            hang_khach.setdefault(chuan_cach(h[khoa]).lower(), []).append(h)
    else:
        khoa = cot
        for _, d in kh:
            hang_khach.setdefault(chuan_cach(d[khoa]).lower(), []).append(d)
    # ---- file có mặt
    files = sorted(f for f in os.listdir(a.thu_muc) if f.lower().endswith(".docx") and not f.startswith("~$"))
    if len(files) == len(kh):
        dat(f"Số file báo giá = số khách = {len(kh)}")
    else:
        hong(f"Có {len(files)} file báo giá nhưng danh sách có {len(kh)} khách")
    # ---- tên file Windows
    xau = [f for f in files if re.search(r'[\\/:*?"<>|\x00-\x1f]', f) or f.endswith((".", " ")) or len(f) > 150]
    (hong if xau else dat)("Tên file hợp lệ trên Windows" if not xau else "Tên file có ký tự cấm trên Windows: " + ", ".join(xau[:3]))
    # ---- ghép file với khách theo tên dự kiến
    du_kien = {}
    dung = set()
    for (dong, d), ten in zip(kh, ten_ds):
        base = ten_file_an_toan(a.mau_ten.replace("{ten}", ten))
        f = base + ".docx"
        i = 2
        while f.lower() in dung:
            f = f"{base} ({i}).docx"
            i += 1
        dung.add(f.lower())
        du_kien[dong] = f
    thieu_file = [f for f in du_kien.values() if f not in files]
    thua_file = [f for f in files if f not in du_kien.values()]
    if thieu_file:
        hong("Thiếu file cho khách: " + "; ".join(thieu_file[:3]))
    if thua_file:
        hong("Có file thừa/không đúng tên khách: " + "; ".join(thua_file[:3]))
    if not thieu_file and not thua_file:
        dat("Mỗi khách đúng một file, tên file có tên khách")
    cam = [x.strip() for x in (a.cam or "").split(";") if x.strip()]
    vat = Fraction(str(a.vat))
    n_tien_ok = n_chu_ok = n_ten_ok = n_sach = n_hang_ok = 0
    n_khach_chua = 0
    tong_loi_khac = 0
    for (dong, d), ten in zip(kh, ten_ds):
        f = du_kien[dong]
        duong = os.path.join(a.thu_muc, f)
        if not os.path.exists(duong):
            continue
        try:
            doc = Document(duong)
        except Exception as e:  # noqa: BLE001
            hong(f"Không mở được {f}: {e}")
            continue
        van = chuan_cach(toan_van(doc))
        loi_f = []
        # còn chỗ điền
        if "{{" in van or "}}" in van or MAU_CHO_DIEN.search(van):
            loi_f.append("còn chỗ điền {{...}}")
        else:
            n_sach += 1
        # có tên khách
        if chuan_cach(ten) in van:
            n_ten_ok += 1
        else:
            loi_f.append("không có tên khách")
        # không có tên khách khác
        lan = []
        for t2 in ten_ds:
            if t2 == ten:
                continue
            c2 = chuan_cach(t2)
            if c2 in chuan_cach(ten) or chuan_cach(ten) in c2:
                # một tên là đoạn của tên kia (ví dụ ABC và ABC Miền Bắc): đếm lần xuất hiện cho chắc
                if c2 in chuan_cach(ten):
                    continue
                if van.count(c2) > 0:
                    loi_f.append(f"có tên khách khác '{c2[:30]}'")
                continue
            if c2 in van:
                lan.append(c2[:30])
        if lan:
            loi_f.append("lẫn tên khách khác: " + ", ".join(lan[:2]))
        for x in cam:
            if x in van:
                loi_f.append(f"còn chuỗi cấm '{x}'")
        # tiền: tính lại độc lập
        items = hang_khach.get(chuan_cach(d[khoa]).lower(), [])
        if not items:
            loi_f.append("khách không có hàng trong dữ liệu")
        else:
            tong = 0
            tt_dong = []
            for h in items:
                tt = lam_tron(phan_tich_so(h["so_luong"]) * phan_tich_so(h["don_gia"]))
                tt_dong.append(tt)
                tong += tt
            tien_vat = lam_tron(Fraction(tong) * vat / 100)
            tc = tong + tien_vat
            sai = [vn(x) for x in (tong, tien_vat, tc) if vn(x) not in van]
            if sai:
                loi_f.append("số tiền không khớp phép tính lại, thiếu: " + ", ".join(sai))
            else:
                n_tien_ok += 1
            # từng dòng hàng
            thieu_hang = [h["ten_hang"] for h, tt in zip(items, tt_dong) if chuan_cach(h["ten_hang"]) not in van or vn(tt) not in van]
            if thieu_hang:
                loi_f.append("thiếu dòng hàng/thành tiền: " + "; ".join(x[:25] for x in thieu_hang[:2]))
            else:
                n_hang_ok += 1
            # bằng chữ: đọc ngược về số
            m = re.search(r"Bằng chữ:\s*(.+?\.)", van)
            if not m:
                loi_f.append("không thấy dòng 'Bằng chữ'")
            else:
                so = chu_ra_so(m.group(1))
                if so != tc:
                    loi_f.append(f"số tiền bằng chữ đọc ra {so} nhưng tổng là {tc}")
                else:
                    n_chu_ok += 1
        if loi_f:
            tong_loi_khac += 1
            hong(f"{f}: " + "; ".join(loi_f))
    N = len(kh)
    if n_sach == N:
        dat(f"{N}/{N} file không còn chỗ điền {{{{...}}}}")
    if n_ten_ok == N:
        dat(f"{N}/{N} file có đúng tên khách của mình")
    if tong_loi_khac == 0 and not thieu_file and not thua_file:
        dat(f"Không file nào lẫn tên khách khác hoặc chuỗi cấm ({len(cam)} chuỗi cấm riêng)")
        dat(f"{n_tien_ok}/{N} file có tổng tiền, VAT, tổng cộng khớp phép tính lại")
        dat(f"{n_hang_ok}/{N} file đủ các dòng hàng và thành tiền")
        dat(f"{n_chu_ok}/{N} file có số tiền bằng chữ đọc ngược về đúng tổng cộng")
    if os.path.exists(os.path.join(a.thu_muc, "bang-doi-chieu.csv")):
        dat("Có bang-doi-chieu.csv để người dùng đối chiếu")
    else:
        cb("Không thấy bang-doi-chieu.csv")
    if LOI:
        print(f"KET QUA: KHONG DAT - {len(LOI)} lỗi: " + " | ".join(l[:100] for l in LOI[:3]))
        sys.exit(1)
    print("KET QUA: DAT" + (f" - còn {len(CANH_BAO)} chú ý" if CANH_BAO else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
