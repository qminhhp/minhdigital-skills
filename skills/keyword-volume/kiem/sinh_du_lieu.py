#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sinh dữ liệu GIẢ cho bộ kiểm: danh sách từ khoá (kể cả cách gõ không dấu, sai dấu), số lượt tìm "thật" biết trước
và đáp án đúng để so. Mọi số do mã tự bịa bằng bộ sinh số ngẫu nhiên có hạt giống cố định, không lấy từ đâu cả.

Cũng dựng tệp xuất giả theo dạng đã biết của Keyword Planner (UTF-16 + TAB, tiêu đề tiếng Anh hoặc tiếng Việt, hai dòng rác ở đầu).
Dạng này dựng theo mô tả đã có trong tài liệu của skill, CHƯA đối chiếu với tệp tải thật."""
import sys
sys.dont_write_bytecode = True
import random
import re
import unicodedata

DANH_TU = ["bàn học", "ghế xoay", "kệ sách", "tủ quần áo", "giường ngủ", "đèn bàn", "thảm trải sàn", "rèm cửa", "bàn ăn", "ghế sofa",
           "tủ giày", "kệ tivi", "gương soi", "đồng hồ treo tường", "hộp đựng đồ", "giá treo quần áo", "bàn trang điểm", "tủ bếp",
           "chậu cây", "gối ôm", "nệm cao su", "chăn ga", "tranh treo tường", "bàn làm việc", "ghế ăn", "tủ lạnh mini", "máy hút bụi",
           "quạt trần", "đèn trần", "khóa cửa"]
BO_SUNG = ["gỗ", "giá rẻ", "cho bé", "tốt nhất", "là gì", "cách chọn", "so sánh", "review", "đánh giá", "ở đâu", "bao nhiêu tiền",
           "hướng dẫn lắp", "thiết kế", "hiện đại", "cỡ nhỏ", "cỡ lớn", "màu trắng", "màu đen", "chống ẩm", "tại hà nội",
           "tại hồ chí minh", "có nên mua", "báo giá", "khuyến mãi", "loại nào tốt", "cách làm", "tại sao", "top 10", "bền",
           "gấp gọn", "đa năng", "phong cách bắc âu", "cho phòng ngủ", "cho phòng khách", "cho văn phòng", "kích thước",
           "cách vệ sinh", "bảo hành", "đặt hàng", "xuất xứ"]
TIEN_TO = ["", "giá ", "mua "]
SO_MAU = [10, 20, 30, 40, 50, 70, 90, 110, 140, 170, 210, 260, 320, 390, 480, 590, 720, 880, 1000, 1300, 1600, 1900, 2400, 2900,
          3600, 4400, 5400, 6600, 8100, 9900, 12100, 14800, 18100, 22200, 27100, 33100]
DOI_DAU = {"ỗ": "ổ", "ế": "ề", "ạ": "ả", "ọ": "ỏ", "ũ": "ủ", "ị": "ỉ", "ả": "ạ", "ỏ": "ọ"}
THANG = [(2025, "NOVEMBER", "Nov"), (2025, "DECEMBER", "Dec")] + [(2026, m, a) for m, a in
        [("JANUARY", "Jan"), ("FEBRUARY", "Feb"), ("MARCH", "Mar"), ("APRIL", "Apr"), ("MAY", "May"), ("JUNE", "Jun"),
         ("JULY", "Jul"), ("AUGUST", "Aug"), ("SEPTEMBER", "Sep"), ("OCTOBER", "Oct")]]


def bo_dau(s):
    s = unicodedata.normalize("NFD", s.replace("Đ", "D").replace("đ", "d"))
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn").strip()).lower()


class DuLieu:
    """ds_vao: thứ tự từ khoá gửi đi. vol: {từ khoá: lượt tìm thật}. bo_qua: từ khoá máy chủ không trả (không có số liệu).
    nhom: {khoá bỏ dấu: (tổng đúng, số cách gõ)}. cung_so: {biến thể: gốc} là các biến thể có CÙNG SỐ với gốc (Google gộp)."""

    def __init__(self):
        self.ds_vao, self.vol, self.bo_qua, self.nhom, self.cung_so, self.nguoc = [], {}, set(), {}, {}, {}

    @property
    def so_nhom(self):
        return len(self.nhom)

    @property
    def tong_khu_trung(self):
        return sum(t for t, _ in self.nhom.values())


def sinh(n_tong=5000, seed=20261116):
    rng = random.Random(seed)
    n_goc, n_kd = round(n_tong * 0.72), round(n_tong * 0.20)
    n_sai = n_tong - n_goc - n_kd
    to_hop = [f"{p}{d} {b}" for p in TIEN_TO for d in DANH_TU for b in BO_SUNG]
    assert n_goc <= len(to_hop), "n_tong quá lớn so với kho từ"
    rng.shuffle(to_hop)
    goc = to_hop[:n_goc]
    d = DuLieu()
    nhom_so = {}                    # khoá -> list các số riêng
    for g in goc:
        d.vol[g] = rng.choice(SO_MAU)
    zero = rng.sample(goc, max(2, n_goc // 36))                   # khoảng 2,8% từ gốc không có lượt tìm
    for g in zero:
        d.vol[g] = 0
    d.bo_qua = set(zero[: len(zero) // 2])                        # một nửa số đó máy chủ không trả luôn
    co_so = [g for g in goc if d.vol[g] > 0]
    ds_nd = rng.sample(co_so, n_kd)
    ds_sai_ung = [g for g in co_so if any(c in g for c in DOI_DAU) and bo_dau(g) != g]
    ds_sai = rng.sample(ds_sai_ung, min(n_sai, len(ds_sai_ung)))
    bien = []
    for i, g in enumerate(ds_nd):
        v = bo_dau(g)
        if v in d.vol or v == g:
            continue
        if i % 2 == 0:
            d.vol[v] = d.vol[g]                                    # cùng số: Google đã gộp
            d.cung_so[v] = g
            d.nguoc.setdefault(g, []).append(v)
        else:
            d.vol[v] = rng.choice([x for x in SO_MAU if x != d.vol[g]])   # số riêng
        bien.append(v)
    for g in ds_sai:
        v = g
        for c, thay in DOI_DAU.items():
            if c in g:
                v = g.replace(c, thay, 1)
                break
        if v in d.vol or v == g:
            continue
        trung = {d.vol[x] for x in (g, bo_dau(g)) if x in d.vol}
        d.vol[v] = rng.choice([x for x in SO_MAU if x not in trung])
        bien.append(v)
    ds = goc + bien
    rng.shuffle(ds)                                                # biến thể và gốc rơi vào lô khác nhau
    d.ds_vao = ds
    for t in ds:
        nhom_so.setdefault(bo_dau(t), []).append(d.vol[t])
    for k, so in nhom_so.items():
        d.nhom[k] = (sum({x for x in so if x > 0}), len(so))
    return d


def tra_so_lieu(ds_lo, d):
    """Giả Keyword Planner cho một lô: bỏ từ máy chủ không trả, gộp biến thể cùng số trong CÙNG lô.
    Trả list (từ trả về, lượt tìm, [biến thể đã gộp])."""
    co = set(ds_lo)
    ra = []
    for t in ds_lo:
        if t in d.bo_qua:
            continue
        if t in d.cung_so and d.cung_so[t] in co:
            continue                                               # dòng này đã gộp vào dòng gốc trong cùng lô
        gop = [v for v in d.nguoc.get(t, []) if v in co]
        ra.append((t, d.vol[t], gop))
    return ra


def so_thang(vol, t):
    h = sum(map(ord, t))
    return [max(0, round(vol * (0.7 + 0.6 * ((i * 7 + h) % 10) / 10))) for i in range(len(THANG))]


# ---------------------------------------------------------------- tệp xuất giả của Keyword Planner
def xuat_kp(ds_lo, d, kieu):
    """Trả bytes của tệp CSV giả. kieu: 'en-utf16', 'vi-utf16', 'vi-utf8-phay', 'en-utf8-phay-trich-dan'."""
    ra = tra_so_lieu(ds_lo, d)
    vi = kieu.startswith("vi")
    dau = "\t" if "utf16" in kieu else ","
    tieu = (["Từ khóa", "Đơn vị tiền tệ", "Số lượt tìm kiếm trung bình hàng tháng", "Thay đổi trong ba tháng",
             "Thay đổi so với cùng kỳ năm trước", "Mức độ cạnh tranh", "Giá thầu hàng đầu của trang (phạm vi thấp)",
             "Giá thầu hàng đầu của trang (phạm vi cao)"] if vi else
            ["Keyword", "Currency", "Avg. monthly searches", "Three month change", "YoY change", "Competition",
             "Top of page bid (low range)", "Top of page bid (high range)"])
    tieu += [("Tìm kiếm: " if vi else "Searches: ") + f"{a} {y}" for y, _, a in THANG]
    dong = []
    if vi:
        dong += ["Thống kê từ khóa 2026-11-16 lúc 10_00_00", "Tháng 11 năm 2025 - tháng 10 năm 2026"]
    else:
        dong += ["Keyword Stats 2026-11-16 at 10_00_00", "November 2025 - October 2026"]
    dong_du_lieu = []
    for t, vol, _ in ra:
        so = f"{vol:,}" if "trich-dan" in kieu else str(vol)
        canh = ("Thấp", "Trung bình", "Cao")[vol % 3] if vi else ("Low", "Medium", "High")[vol % 3]
        dong_du_lieu.append([t, "VND", so, "0%", "0%", canh, "1000", "5000"] + [str(x) for x in so_thang(vol, t)])
    if dau == "\t":
        van = "\r\n".join(["\t".join([x]) for x in dong] + ["\t".join(tieu)] + ["\t".join(r) for r in dong_du_lieu]) + "\r\n"
        return b"\xff\xfe" + van.encode("utf-16-le")
    import csv
    import io
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\r\n", quoting=csv.QUOTE_ALL if "trich-dan" in kieu else csv.QUOTE_MINIMAL)
    for x in dong:
        w.writerow([x])
    w.writerow(tieu)
    w.writerows(dong_du_lieu)
    return (b"\xef\xbb\xbf" if vi else b"") + b.getvalue().encode("utf-8")
