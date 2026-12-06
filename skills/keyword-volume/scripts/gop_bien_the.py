#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gộp biến thể không dấu / sai dấu của từ khoá tiếng Việt để KHÔNG cộng trùng lượt tìm, rồi phân nhóm theo ý định.

Vấn đề: Keyword Planner trả "bàn học gỗ", "ban hoc go", "bàn học gổ" thành nhiều dòng. Có dòng Google đã gộp
(cùng một con số), có dòng báo số riêng (lượt tìm thật, cộng được). Cộng hết mọi dòng thì đếm trùng các dòng cùng số.

Luật gộp:
  1. Khoá nhóm = từ khoá bỏ dấu (NFD bỏ dấu, đ -> d), chữ thường, gộp khoảng trắng.
  2. Lượt tìm của nhóm = tổng các số KHÁC NHAU trong nhóm (cùng số = Google đã gộp, chỉ tính một lần).
  3. Dòng đại diện = cách viết có dấu nhiều nhất (hoà thì chọn dòng có lượt tìm cao hơn).
     Cột nhieu_dang_co_dau = 1 khi nhóm có từ 2 cách viết CÓ DẤU khác nhau: có thể là gõ sai dấu (gỗ / gổ, gộp đúng)
     nhưng cũng có thể là hai từ thật sự khác nhau chỉ trùng khi bỏ dấu (kệ / kế). Nhóm này cần mắt người xem lại.
  4. Ý định phân loại bằng quy tắc (--y-dinh) trên bản CÓ DẤU, không trên bản bỏ dấu
     (bỏ dấu thì "kệ" và "kế" trùng nhau, "thiết kế phòng ngủ" lọt thành món đồ).

Vào: CSV/TSV, hoặc tệp tải từ Keyword Planner (UTF-16, phân cách TAB, có vài dòng rác trước dòng tiêu đề).
Ra:  CSV theo nhóm (và CSV chi tiết từng dòng nếu có --chi-tiet).

    python gop_bien_the.py tu-khoa.csv --ra nhom.csv [--y-dinh y-dinh.json] [--chi-tiet chi-tiet.csv]
    python gop_bien_the.py "Keyword Stats 2026-01-01.csv" --ra nhom.csv
"""
import argparse
import csv
import io
import json
import re
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import unicodedata
from pathlib import Path

TEN_COT_TU = ("tu_khoa", "keyword", "từ khóa", "từ khoá", "tu khoa")
TEN_COT_LUOT = ("avg_thang", "luot_tim", "luot_tim_thang", "avg. monthly searches", "số lượt tìm kiếm trung bình hàng tháng",
                "so luot tim kiem trung binh hang thang", "search volume")


def bo_dau(s):
    s = unicodedata.normalize("NFD", s.replace("Đ", "D").replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.strip()).lower()


def so_dau(s):
    """Số ký tự có dấu trong chuỗi (dùng để chọn cách viết có dấu làm đại diện)."""
    return sum(1 for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) == "Mn")


def doc_van_ban(duong_dan):
    raw = Path(duong_dan).read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("utf-16")


def so_luot(v):
    """Đọc lượt tìm. Trả (số hoặc None, là_khoảng). Khoảng như '1K - 10K' = tài khoản không đủ chi tiêu, không dùng được."""
    v = (v or "").strip().replace(" ", " ")
    if not v:
        return 0, False
    if re.search(r"\d\s*[KkMm]?\s*[–\-—]\s*\d", v) and not re.fullmatch(r"\d[\d.,]*", v):
        return None, True
    d = re.sub(r"[^\d]", "", v)
    return (int(d) if d else 0), False


def doc_bang(duong_dan, cot_tu=None, cot_luot=None):
    """Trả list (từ khoá, lượt tìm hoặc None, là_khoảng)."""
    van_ban = doc_van_ban(duong_dan)
    dong = van_ban.splitlines()
    # tìm dòng tiêu đề: dòng đầu tiên chứa tên cột từ khoá
    chi_so = None
    for i, d in enumerate(dong):
        cac = [c.strip().strip('"').lower() for c in re.split(r"\t|,", d)]
        if (cot_tu and cot_tu.lower() in cac) or any(t in cac for t in TEN_COT_TU):
            chi_so = i
            break
    if chi_so is None:
        sys.exit("Không tìm thấy dòng tiêu đề có cột từ khoá. Dùng --cot-tu <tên cột>.")
    tieu_de = dong[chi_so]
    dau = "\t" if tieu_de.count("\t") >= tieu_de.count(",") else ","
    r = csv.DictReader(io.StringIO("\n".join(dong[chi_so:])), delimiter=dau)
    ten_cot = {c.strip().lower(): c for c in r.fieldnames or []}
    ct = ten_cot.get((cot_tu or "").lower()) or next((ten_cot[t] for t in TEN_COT_TU if t in ten_cot), None)
    cl = ten_cot.get((cot_luot or "").lower()) or next((ten_cot[t] for t in TEN_COT_LUOT if t in ten_cot), None)
    if not ct or not cl:
        sys.exit(f"Không xác định được cột từ khoá / lượt tìm. Các cột có: {r.fieldnames}. Dùng --cot-tu và --cot-luot.")
    ra = []
    for row in r:
        tu = (row.get(ct) or "").strip()
        if tu:
            luot, khoang = so_luot(row.get(cl))
            ra.append((tu, luot, khoang))
    return ra


def tai_y_dinh(duong_dan):
    """JSON {"nhãn": ["mẫu regex", ...]}. Khớp đầu tiên theo thứ tự trong tệp thì thắng."""
    if not duong_dan:
        return []
    d = json.loads(Path(duong_dan).read_text(encoding="utf-8-sig"))
    return [(nhan, [re.compile(m, re.I) for m in mau]) for nhan, mau in d.items()]


def y_dinh_cua(tu, quy_tac):
    for nhan, mau in quy_tac:
        if any(m.search(tu) for m in mau):
            return nhan
    return "khac" if quy_tac else ""


def gop(bang, quy_tac=None):
    """Trả (list nhóm, list dòng chi tiết, thống kê)."""
    nhom = {}
    for tu, luot, khoang in bang:
        k = bo_dau(tu)
        nhom.setdefault(k, []).append((tu, luot, khoang))
    ra, chi_tiet = [], []
    tong_tho = tong_khu_trung = so_khoang = 0
    for i, (k, ds) in enumerate(sorted(nhom.items(), key=lambda kv: kv[0]), 1):
        co_so = [l for _, l, _ in ds if l is not None]
        so_khoang += sum(1 for _, _, kh in ds if kh)
        so_rieng = sorted(set(co_so), reverse=True)
        tong = sum(so_rieng)
        dai_dien = max(ds, key=lambda x: (so_dau(x[0]), x[1] or 0))[0]
        trung = len(co_so) - len(set(co_so))
        tong_tho += sum(co_so)
        tong_khu_trung += tong
        ra.append({"nhom": i, "dai_dien": dai_dien, "luot_tim_khu_trung": tong, "so_bien_the": len(ds),
                   "so_dong_trung_so": trung, "cac_bien_the": " | ".join(t for t, _, _ in ds),
                   "cac_so": " | ".join("khoảng" if kh else str(l) for _, l, kh in ds),
                   "nhieu_dang_co_dau": 1 if len({re.sub(r"\s+", " ", t.lower()) for t, _, _ in ds if so_dau(t) > 0}) >= 2 else 0,
                   "y_dinh": y_dinh_cua(dai_dien, quy_tac or [])})
        da_tinh = set()
        for tu, luot, khoang in ds:
            tinh = 0
            if luot is not None and luot not in da_tinh and luot > 0:
                tinh = 1
                da_tinh.add(luot)
            chi_tiet.append({"nhom": i, "tu_khoa": tu, "luot_tim": "khoảng" if khoang else luot, "tinh_1_lan": tinh})
    ra.sort(key=lambda x: -x["luot_tim_khu_trung"])
    return ra, chi_tiet, {"so_dong": len(bang), "so_nhom": len(ra), "tong_cong_het": tong_tho,
                          "tong_khu_trung": tong_khu_trung, "so_khoang": so_khoang}


def ghi_csv(duong_dan, hang):
    if not hang:
        return
    with open(duong_dan, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(hang[0].keys()))
        w.writeheader()
        w.writerows(hang)


def main():
    ap = argparse.ArgumentParser(description="Gộp biến thể không dấu / sai dấu, tránh cộng trùng lượt tìm")
    ap.add_argument("vao", help="CSV/TSV hoặc tệp tải từ Keyword Planner")
    ap.add_argument("--ra", default="nhom-tu-khoa.csv", help="CSV theo nhóm")
    ap.add_argument("--chi-tiet", help="CSV từng dòng (nhóm, từ khoá, lượt tìm, tính một lần hay không)")
    ap.add_argument("--y-dinh", help="JSON quy tắc ý định, ví dụ vi-du/y-dinh.json")
    ap.add_argument("--cot-tu", help="tên cột từ khoá (nếu không tự nhận ra)")
    ap.add_argument("--cot-luot", help="tên cột lượt tìm trung bình tháng (nếu không tự nhận ra)")
    a = ap.parse_args()

    bang = doc_bang(a.vao, a.cot_tu, a.cot_luot)
    if not bang:
        sys.exit("Không đọc được dòng dữ liệu nào.")
    nhom, chi_tiet, tk = gop(bang, tai_y_dinh(a.y_dinh))
    ghi_csv(a.ra, nhom)
    if a.chi_tiet:
        ghi_csv(a.chi_tiet, chi_tiet)
    print(f"{tk['so_dong']} dòng -> {tk['so_nhom']} nhóm.")
    print(f"Cộng hết mọi dòng (SAI, đếm trùng): {tk['tong_cong_het']:,}. Sau khi gộp (đúng): {tk['tong_khu_trung']:,}.")
    if tk["tong_cong_het"]:
        print(f"Chênh {tk['tong_cong_het'] - tk['tong_khu_trung']:,} ({100 * (tk['tong_cong_het'] - tk['tong_khu_trung']) / tk['tong_cong_het']:.1f}%).")
    if tk["so_khoang"]:
        print(f"CẢNH BÁO: {tk['so_khoang']} dòng chỉ có khoảng (ví dụ 1K-10K), bị bỏ khỏi tổng. "
              f"Tài khoản Google Ads cần có chi tiêu để Keyword Planner trả số cụ thể.")
    if a.y_dinh:
        theo = {}
        for n in nhom:
            theo[n["y_dinh"]] = theo.get(n["y_dinh"], 0) + n["luot_tim_khu_trung"]
        print("Theo ý định:", ", ".join(f"{k}: {v:,}" for k, v in sorted(theo.items(), key=lambda kv: -kv[1])))
    print("Ghi", a.ra)


if __name__ == "__main__":
    main()
