# -*- coding: utf-8 -*-
"""Dò LỜI HỨA trong tiêu đề mới theo danh sách cụm (loi-hua.json). Chỉ so khớp chữ, KHÔNG hiểu nội dung trang.
Một cụm bị báo khi tiêu đề mới có mà tiêu đề cũ và các truy vấn của trang không có. Chỉ dùng thư viện chuẩn."""
import sys
sys.dont_write_bytecode = True

import json
import re
from pathlib import Path

import mo_rong_chung as P

SCRIPT_DIR = Path(__file__).resolve().parent
TEP_MAC_DINH = SCRIPT_DIR.parent / "loi-hua.json"
RE_TU = re.compile(r"\d+(?:[.,/]\d+)*%?\w*|\w+", re.UNICODE)
DUNG_SAN = ["giao hàng", "giao tận nơi", "giao tận nhà", "giao nhanh", "giao trong ngày", "miễn phí", "khuyến mãi", "giảm giá", "giá rẻ", "giá tốt", "bảo hành",
            "trả góp", "trong ngày", "24/7", "số 1", "tốt nhất", "chính hãng", "đặc sản"]


KHONG_PHAI_NOI = {"nha", "sao", "cho", "day", "do", "gia", "noi", "vi"}     # tại nhà, tại sao, tại chỗ, tại đây, tại đó, tại gia, tại nơi, tại vì


class LoiDanhSach(Exception):
    pass


def doc_danh_sach(duong=None):
    p = Path(duong) if duong else TEP_MAC_DINH
    if not p.is_file():
        if duong:
            raise LoiDanhSach(f"Không thấy tệp danh sách lời hứa {p}")
        return {"cum": list(DUNG_SAN), "so_cu_the": True, "dia_diem": True}
    try:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise LoiDanhSach(f"{p.name} không phải JSON đúng: {e}")
    if not isinstance(d.get("cum"), list) or not all(isinstance(x, str) for x in d["cum"]):
        raise LoiDanhSach(f"{p.name} thiếu mục \"cum\": danh sách chữ")
    return {"cum": d["cum"], "so_cu_the": bool(d.get("so_cu_the", True)), "dia_diem": bool(d.get("dia_diem", True))}


def tach(s):
    """Trả list (chữ gốc, chữ đã chuẩn hoá bỏ dấu)."""
    return [(m.group(0), P.bo_dau(m.group(0))) for m in RE_TU.finditer(P.nfc(s or ""))]


def co_day(chuoi, mau):
    n = len(mau)
    return n > 0 and any(chuoi[i:i + n] == mau for i in range(len(chuoi) - n + 1))


def _hua(m, tn, nguon, ds):
    """Các cụm lời hứa của tiêu đề mới (m, tn) mà KHÔNG có trong các nguồn đã cho (mỗi nguồn là list từ đã bỏ dấu)."""
    co_tu = {t for v in nguon for t in v}
    dung = []                                  # (đầu, cuối, nhãn)
    for c in ds["cum"]:
        mau = [x[1] for x in tach(c)]
        if not mau or any(co_day(v, mau) for v in nguon):
            continue
        for i in range(len(tn) - len(mau) + 1):
            if tn[i:i + len(mau)] == mau:
                dung.append((i, i + len(mau), " ".join(x[0] for x in m[i:i + len(mau)])))
    if ds.get("so_cu_the"):
        for i, t in enumerate(tn):
            if any(ch.isdigit() for ch in t) and t not in co_tu and not re.fullmatch(r"(19|20)\d\d", t):
                # kèm chữ đứng ngay sau con số cho dễ đọc ("2 Giờ", "12 tháng")
                j = i + 2 if i + 1 < len(tn) and not any(ch.isdigit() for ch in tn[i + 1]) else i + 1
                dung.append((i, j, " ".join(x[0] for x in m[i:j])))
    if ds.get("dia_diem"):
        for i, t in enumerate(tn):
            if t == "tai" and i + 1 < len(tn) and tn[i + 1] not in KHONG_PHAI_NOI:
                # Chỉ coi là nơi chốn khi ngay sau "tại" là TÊN RIÊNG viết hoa hoặc số nhà ("tại Đà Lạt", "tại 12 Lê Lợi");
                # "tại nhà", "tại sao", "tại chỗ" (kể cả khi tiêu đề viết hoa từng chữ) thì không bắt: tiêu đề hướng dẫn hay có "tại nhà".
                j = i + 1
                while j < len(tn) and j < i + 4 and (m[j][0][:1].isupper() or m[j][0][:1].isdigit()):
                    j += 1
                if j > i + 1 and any(tn[k] not in co_tu for k in range(i + 1, j)):
                    dung.append((i, j, " ".join(x[0] for x in m[i:j])))
    dung.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    giu, het = [], -1
    for d in dung:
        if d[1] <= het:                        # nằm gọn trong cụm dài hơn đã lấy
            continue
        giu.append(d)
        het = max(het, d[1])
    hua, thay = [], set()
    for _, _, nhan in giu:
        if nhan.lower() not in thay:
            thay.add(nhan.lower())
            hua.append(nhan)
    return hua


def tim(moi, cu, truy_van, ds):
    """Trả {'hua': [...], 'theo_truy_van': [...], 'cum_moi': [...]} (chữ hiển thị).
    hua: cụm trong danh sách (hoặc con số cụ thể, hoặc 'tại <Tên Riêng viết hoa hay số nhà>') có trong tiêu đề mới mà không có trong tiêu đề cũ lẫn truy vấn.
    theo_truy_van: lời hứa có trong truy vấn người tìm nhưng tiêu đề cũ không có (hoặc chưa có tiêu đề cũ): người ta có tìm, máy không biết trang có đáp ứng không.
    cum_moi: mọi đoạn liên tiếp của tiêu đề mới gồm toàn từ không xuất hiện trong tiêu đề cũ và truy vấn."""
    m = tach(moi)
    tn = [x[1] for x in m]
    n_cu = [[x[1] for x in tach(cu)]]
    nguon = n_cu + [[x[1] for x in tach(q)] for q in truy_van if (q or "").strip()]
    co_tu = {t for v in nguon for t in v}
    hua = _hua(m, tn, nguon, ds)
    da = {x.lower() for x in hua}
    theo_truy_van = [x for x in _hua(m, tn, n_cu, ds) if x.lower() not in da and not any(x.lower() in y or y in x.lower() for y in da)]
    moi_ds, cur = [], []
    for w, t in m:
        if t not in co_tu:
            cur.append(w)
        elif cur:
            moi_ds.append(" ".join(cur))
            cur = []
    if cur:
        moi_ds.append(" ".join(cur))
    return {"hua": hua, "theo_truy_van": theo_truy_van, "cum_moi": moi_ds}
