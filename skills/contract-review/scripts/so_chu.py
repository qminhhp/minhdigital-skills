# -*- coding: utf-8 -*-
"""Đọc số tiền viết bằng chữ tiếng Việt ra số, để so với số tiền viết bằng số trong cùng hợp đồng.

  doc_so_bang_chu("Năm mươi triệu đồng")  ->  50000000
  doc_so_bang_chu("một tỷ hai trăm triệu đồng chẵn") -> 1200000000
Không đọc được (chữ lạ, thiếu từ) thì trả None; không đoán.
"""
import sys
sys.dont_write_bytecode = True

import re

import _mo_rong_chung as C

DON = {"không": 0, "một": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "lăm": 5, "nhăm": 5,
       "sáu": 6, "bảy": 7, "bẩy": 7, "tám": 8, "chín": 9}
QUY = {"nghìn": 1000, "ngàn": 1000, "triệu": 10 ** 6, "tỷ": 10 ** 9, "tỉ": 10 ** 9}
BO_QUA = {"đồng", "chẵn", "việt", "nam", "vnđ", "vnd", "đ", "và", "bằng", "chữ"}
CHEN = {"linh", "lẻ", "lẽ"}


def doc_so_bang_chu(s):
    tu = [t for t in re.split(r"[\s,.;:()]+", C.chuan_dau(s or "")) if t]
    tu = [t for t in tu if t not in BO_QUA]
    if not tu:
        return None
    tong = 0
    nhom = 0          # giá trị trong nhóm hiện tại (dưới 1000)
    chu_so = None     # chữ số vừa đọc, chờ trăm/mươi
    da_co = False
    for t in tu:
        if t in DON:
            if chu_so is not None:      # hai chữ số liền nhau không có trăm hay mươi ở giữa: không hiểu, không đoán
                return None
            chu_so = DON[t]
            da_co = True
        elif t == "trăm":
            if chu_so is None:
                return None
            nhom += chu_so * 100
            chu_so = None
        elif t in ("mươi", "chục"):
            if chu_so is None:
                return None
            nhom += chu_so * 10
            chu_so = None
        elif t == "mười":
            if chu_so is not None:
                return None
            nhom += 10
            da_co = True
        elif t in CHEN:
            if chu_so is not None:
                return None
        elif t in QUY:
            nhom += chu_so or 0
            chu_so = None
            if nhom == 0:
                return None
            tong += nhom * QUY[t]
            nhom = 0
        else:
            return None
    nhom += chu_so or 0
    tong += nhom
    return tong if da_co else None


RE_TIEN_SO = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+|\d{4,})(?![\d])\s*(?:đồng|đ|vnđ|vnd)\b", re.I)
RE_NGOAC_CHU = re.compile(r"^[\s:,]*\(?\s*(?:bằng chữ\s*[:,]?\s*)?([^()\n]{3,160}?)\s*\)?\s*(?:[.;\n]|$)", re.I)


def so_tu_chuoi(s):
    return int(re.sub(r"[.,]", "", s))


def cap_so_va_chu(text):
    """Tìm các chỗ 'SỐ đồng (bằng chữ ...)'. Trả list (so, chuoi_chu, gia_tri_chu hoặc None, khop: True/False/None, vi_tri)."""
    kq = []
    for m in RE_TIEN_SO.finditer(text):
        sau = text[m.end(): m.end() + 200]
        m2 = re.match(r"\s*\(\s*(?:bằng chữ\s*[:,]?\s*)?([^()]{3,160}?)\s*\)", sau, re.I) or \
            re.match(r"\s*[,;]?\s*(?:bằng chữ|viết bằng chữ)\s*[:,]?\s*([^.;\n()]{3,160})", sau, re.I)
        if not m2:
            continue
        chu = m2.group(1).strip()
        if not re.search(r"[a-zà-ỹ]", chu, re.I):
            continue
        gt = doc_so_bang_chu(chu)
        so = so_tu_chuoi(m.group(1))
        kq.append({"so": so, "chu": chu, "gia_tri_chu": gt, "khop": (None if gt is None else gt == so), "vi_tri": m.start()})
    return kq
