# -*- coding: utf-8 -*-
"""Báo giá hàng loạt: 6 mẫu theo ngành, chiết khấu bậc thang, VAT từng dòng, PDF, thư nháp .eml, chạy lại chỉ khách lỗi hoặc mới.

  python scripts/bao_gia_mo_rong.py --cac-mau
  python scripts/bao_gia_mo_rong.py --mau ban-hang --khach khach.csv --hang hang.csv --ban nguoi-ban.json --xem-cot
  python scripts/bao_gia_mo_rong.py --mau ban-hang --khach khach.csv --hang hang.csv --ban nguoi-ban.json --ra ket-qua/bao-gia [--pdf] [--eml]

Mọi phép tính tiền do mã làm bằng số nguyên và Decimal (quy tắc làm tròn ở đầu tệp _mo_rong_chung.py).
Chương trình KHÔNG gửi thư: .eml chỉ là thư nháp có X-Unsent: 1.
Mã thoát: 0 xong; 1 có khách lỗi; 2 lỗi tệp hoặc tham số (chưa làm gì); 3 đã làm Word nhưng thiếu LibreOffice để xuất PDF.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import copy
import csv
import datetime
import json
import os
import re
import shutil
import types
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document
from docx.oxml.ns import qn

import _chung
import _mo_rong_chung as PC
import _mo_rong_eml
import _mo_rong_mau
import _mo_rong_pdf
from _chung import MAU_CHO_DIEN, moi_doan, thay_cho_dien, thay_trong_phan_tu, tim_cho_dien, van_ban_doan
from _mo_rong_chung import LoiKhach, LoiTep, chuan_khoa, khoa_so_sanh, vn_so, vn_tien
from tao_bao_gia import so_tien_bang_chu, ten_file_an_toan

GOC = Path(__file__).resolve().parent.parent
PHIEN_BAN_SO = 1
CORE_DONG = {"ten_hang", "so_luong", "don_gia", "thanh_tien"}
COMPUTED = {"so_bao_gia", "ngay", "han_hieu_luc", "stt_khach", "stt", "thanh_tien", "tong_tien_hang", "chiet_khau_ty_le",
            "chiet_khau_tien", "chiet_khau_ghi_chu", "tien_hang_sau_ck", "chi_tiet_thue", "tong_thue", "tien_vat", "ty_le_vat",
            "tong_cong", "bang_chu", "tam_ung_ty_le", "tam_ung_tien", "con_lai_tien", "gia_moi_nguoi", "thue_suat"}
TEN_BAN = ("ten", "dia_chi", "dien_thoai", "email", "ma_so_thue", "tai_khoan", "nguoi_lap")
NHAN_CACH_TINH = {"dau_nguoi": "Theo đầu người", "tron_goi": "Trọn gói"}


def py():
    return '"' + sys.executable + '"'


def q(p):
    return '"' + str(p) + '"'


# ---------------------------------------------------------------- phân tích mẫu
def khoa_mau(raw):
    r = raw.strip()
    if ":" in r:
        a, b = r.split(":", 1)
        return a.strip().lower() + ":" + chuan_khoa(b)
    return chuan_khoa(r)


def la_tinh_san(k, nhoms=()):
    return k in COMPUTED or k.startswith("ban_") or ":" in k or (k.startswith("tong_") and k[5:] in nhoms)


def dong_mau_cua(doc):
    """Các hàng mẫu (w:tr) của bảng hàng: hàng có {{nhom:...}} hoặc có chỗ điền cốt lõi (ten_hang, so_luong, don_gia, thanh_tien).
    Trả list (tr, nhóm, tập khoá chuẩn hoá)."""
    out = []
    for tr in doc.element.body.iter(qn("w:tr")):
        ks = {khoa_mau(k) for p in tr.iter(qn("w:p")) for k in MAU_CHO_DIEN.findall(van_ban_doan(p))}
        tags = sorted(k for k in ks if k.startswith("nhom:"))
        if tags or (ks & CORE_DONG):
            out.append((tr, tags[0][5:] if tags else "chung", ks - set(tags)))
    # bỏ hàng bọc ngoài hàng khác
    goc = [t for t, _, _ in out]
    return [(t, g, k) for t, g, k in out if not any(a in goc for a in t.iterancestors(qn("w:tr")))]


class Mau:
    def __init__(self, duong):
        self.duong = Path(duong)
        try:
            self.doc = Document(str(duong))
        except Exception as e:  # noqa: BLE001
            raise LoiTep(f"không mở được file mẫu {duong}: {e}")
        self.sha = PC.bam_tep(duong)
        dm = dong_mau_cua(self.doc)
        self.nhom = []
        for _, g, _ in dm:
            if g not in self.nhom:
                self.nhom.append(g)
        trong_hang = {p for tr, _, _ in dm for p in tr.iter(qn("w:p"))}
        ngoai, tronghang = set(), set()
        for p in moi_doan(self.doc):
            ks = {khoa_mau(k) for k in MAU_CHO_DIEN.findall(van_ban_doan(p))}
            (tronghang if p in trong_hang else ngoai).update(ks)
        self.khach_keys = {k for k in ngoai if not la_tinh_san(k, self.nhom)}
        self.cong_nhom = {k for k in (ngoai | tronghang) if k.startswith("tong_") and k[5:] in self.nhom}
        self.dong_keys = {}
        for _, g, ks in dm:
            self.dong_keys.setdefault(g, set()).update(k for k in ks if not la_tinh_san(k, self.nhom) and k not in ngoai)
        self.tat_ca = ngoai | tronghang
        self.dong_tat_ca = set().union(*self.dong_keys.values()) if self.dong_keys else set()
        self.co_gia_moi_nguoi = "gia_moi_nguoi" in self.tat_ca
        self.dong_co_thue = any("thue_suat" in ks for _, _, ks in dm)
        if not dm:
            raise LoiTep(f"file mẫu {duong} không có hàng mẫu nào cho bảng hàng. Cần một hàng của bảng chứa {{{{nhom:chung}}}} "
                         "và các chỗ điền {{ten_hang}}, {{so_luong}}, {{don_gia}}, {{thanh_tien}}.")


def tim_mau(ten):
    if ten in _mo_rong_mau.MAU:
        p = GOC / "mau" / f"{ten}.docx"
        if not p.is_file():
            raise LoiTep(f"thiếu mẫu {p}. Tạo lại bằng: {py()} {q(GOC / 'scripts' / 'tao_mau_nganh.py')} --ra {q(GOC / 'mau')}")
        return p
    p = Path(ten)
    if not p.is_file():
        raise LoiTep(f"không thấy mẫu '{ten}'. Dùng tên ngành ({', '.join(_mo_rong_mau.MAU)}) hoặc đường dẫn tới file .docx. "
                     f"Xem danh sách: {py()} {q(GOC / 'scripts' / 'bao_gia_mo_rong.py')} --cac-mau")
    return p


# ---------------------------------------------------------------- nạp cấu hình và dữ liệu (dùng chung với bộ kiểm)
def nap(a):
    c = types.SimpleNamespace()
    c.a = a
    c.mau = Mau(tim_mau(a.mau))
    c.mau_duong = c.mau.duong
    # người bán
    c.ban = {}
    if a.ban:
        if not Path(a.ban).is_file():
            raise LoiTep(f"không thấy file người bán {a.ban}")
        try:
            raw = json.loads(Path(a.ban).read_text(encoding="utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            raise LoiTep(f"file người bán {a.ban} không phải JSON hợp lệ: {e}")
        c.ban = {("ban_" + chuan_khoa(k)): str(v).strip() for k, v in raw.items()}
    thieu = sorted(k for k in c.mau.tat_ca if k.startswith("ban_") and not c.ban.get(k))
    if thieu:
        raise LoiTep("mẫu cần thông tin người bán chưa có: " + ", ".join("{{" + k + "}}" for k in thieu)
                     + f". Khai trong file JSON (xem vi-du/nguoi-ban.json, các khoá: {', '.join(TEN_BAN)}) rồi chạy lại với --ban nguoi-ban.json.")
    # tham số tính
    c.vat_mac_dinh = PC.doi_thue_mac_dinh(a.vat)
    if c.vat_mac_dinh is None:
        raise LoiTep("--vat không được để trống")
    try:
        c.tam_ung = PC.doc_phan_tram(a.tam_ung, "--tam-ung")
        c.han = int(a.han_hieu_luc)
        if c.han < 0:
            raise ValueError
    except LoiKhach as e:
        raise LoiTep(str(e))
    except ValueError:
        raise LoiTep("--han-hieu-luc phải là số ngày nguyên, không âm")
    c.theo, c.kieu = a.ck_theo, a.ck_kieu
    if c.kieu == "luy-tien" and c.theo == "so-luong":
        raise LoiTep("--ck-kieu luy-tien chỉ dùng được với --ck-theo tong-tien (cộng dồn theo tiền); chiết khấu theo số lượng dùng ca-don.")
    c.bac = None
    if a.bac_ck:
        tb, rows = PC.doc_bang(a.bac_ck)
        hop = {"tu", "phan_tram"}
        al = {chuan_khoa(x): "tu" for x in ("tu muc", "tu", "tren", "moc", "nguong", "tu tien", "tu so luong", "tong tien tu")}
        al.update({chuan_khoa(x): "phan_tram" for x in ("phan tram", "ty le", "ck", "chiet khau", "ptram", "ty le ck", "% ck", "ck %")})
        mp = {}
        for g in tb:
            k = chuan_khoa(g)
            t = k if k in hop else al.get(k)
            if t is None or t in mp.values():
                raise LoiTep(f"bảng bậc chiết khấu có cột '{g}' chưa hiểu hoặc trùng. Bảng chỉ cần 2 cột: 'tu' (từ mức) và 'phan_tram'.")
            mp[g] = t
        if set(mp.values()) != hop:
            raise LoiTep("bảng bậc chiết khấu cần đủ 2 cột: 'tu' (từ mức) và 'phan_tram'.")
        c.bac = PC.doc_bac([{mp[g]: v for g, v in r.items()} for _, r in rows], c.theo)
    # thư nháp
    c.thu_mau = None
    c.tieu_de = a.tieu_de or _mo_rong_eml.TIEU_DE_MAC_DINH
    if a.eml:
        if a.thu_mau:
            if not Path(a.thu_mau).is_file():
                raise LoiTep(f"không thấy file lời thư {a.thu_mau}")
            c.thu_mau = Path(a.thu_mau).read_text(encoding="utf-8-sig")
        else:
            c.thu_mau = _mo_rong_eml.THU_MAC_DINH
    # ---- cột
    anh_xa = PC.doc_anh_xa(a.anh_xa)
    bo = {chuan_khoa(x) for x in (a.bo_cot or [])}
    cot_khoa = chuan_khoa(a.cot_khoa) if a.cot_khoa else None
    c.cot_khoa = cot_khoa
    dong_keys = c.mau.dong_tat_ca
    hop_dong = set(PC.TRUONG_DONG_CHUNG) | dong_keys
    hop_khach = set(PC.TRUONG_KHACH_CHUNG) | set(c.mau.khach_keys)
    if not a.hang:
        hop_khach |= hop_dong
    tk, kh_rows = PC.doc_bang(a.khach, a.sheet_khach)
    ban_do_k, la_k, trung_k = PC.giai_cot(tk, hop_khach, anh_xa, bo, cot_khoa)
    c.tk, c.ban_do_k = tk, ban_do_k
    ban_do_h = la_h = trung_h = None
    th, hg_rows = None, None
    if a.hang:
        th, hg_rows = PC.doc_bang(a.hang, a.sheet_hang)
        ban_do_h, la_h, trung_h = PC.giai_cot(th, hop_dong, anh_xa, bo, cot_khoa)
    c.th, c.ban_do_h = th, ban_do_h
    van = []
    cach_sua = ('đổi tên cột trong file, hoặc báo máy cột đó là trường nào bằng --anh-xa "Tên cột của bạn=ten_truong", '
                'hoặc bỏ cột đó bằng --bo-cot "Tên cột của bạn"')
    for ten_tep, la in (("file khách", la_k), ("file hàng", la_h or [])):
        if la:
            van.append(f"{ten_tep} có cột chưa hiểu: " + ", ".join(f"'{x}'" for x in la))
    for ten_tep, trung in (("file khách", trung_k), ("file hàng", trung_h or {})):
        for t, gs in trung.items():
            van.append(f"{ten_tep}: các cột " + " và ".join(f"'{g}'" for g in gs) + f" đều là '{t}'; giữ một cột, bỏ cột kia bằng --bo-cot")
    kc = {t for t in ban_do_k.values() if t}
    hc = {t for t in (ban_do_h.values() if ban_do_h else ban_do_k.values()) if t}
    # trường bắt buộc
    can_khach = {"ten_khach"} | set(c.mau.khach_keys)
    if cot_khoa:
        can_khach.add("__khoa")
    if c.mau.co_gia_moi_nguoi or "cach_tinh" in hc:
        can_khach.add("so_nguoi")
    if a.eml:
        can_khach.add("email")
        for ch in (c.tieu_de, c.thu_mau):
            for k in MAU_CHO_DIEN.findall(ch):
                nk = khoa_mau(k)
                if nk in COMPUTED or nk.startswith(("ban_", "tong_")):
                    continue
                can_khach.add(nk)
    can_hang = {"don_gia"} | set(dong_keys)
    if "cach_tinh" in hc:
        can_hang.discard("so_luong")
    else:
        can_hang.add("so_luong")
    if a.hang:
        can_hang.add("__khoa" if cot_khoa else "ten_khach")
    if c.mau.nhom != ["chung"]:
        can_hang.add("nhom")
    for ten_tep, can, co in (("file khách", can_khach, kc), ("file hàng" if a.hang else "file khách (đã gồm cả hàng)", can_hang, hc)):
        thieu_c = sorted(can - co)
        if thieu_c:
            van.append(f"{ten_tep} thiếu cột: " + ", ".join(f"'{x}'" for x in thieu_c)
                       + " (đặt đúng tên này hoặc báo bằng --anh-xa)")
    if van:
        c.van = van
        c.cach_sua = cach_sua
        if not getattr(a, "xem_cot", False):
            raise LoiTep("; ".join(van) + ". Cách xử lý: " + cach_sua + f". Xem trước: thêm --xem-cot.")
    else:
        c.van = []
        c.cach_sua = ""
    # cột hợp lệ nhưng mẫu không dùng
    dung = (can_khach | can_hang | {"so_luong", "don_gia", "thue_suat", "nhom", "cach_tinh", "ten_khach", "__khoa"})
    if not a.eml:
        dung.add("email")  # cột email chỉ cần khi làm thư nháp, không báo là "không dùng"
    c.khong_dung = sorted({g for g, t in ban_do_k.items() if t and t not in dung} |
                          {g for g, t in (ban_do_h or {}).items() if t and t not in dung})
    # khách và hàng
    c.khach = []
    c.mo_coi = []
    def canon(d, ban_do):
        return {t: v for g, v in d.items() for t in [ban_do.get(g)] if t}
    thay = {}
    ten_ds = {}
    for dong, d in kh_rows:
        row = canon(d, ban_do_k)
        khoa = row.get("__khoa") if cot_khoa else row.get("ten_khach", "")
        ent = {"dong": dong, "row": row, "lines": [], "loi": [], "khoa": khoa_so_sanh(khoa or ""), "khoa_goc": khoa}
        if not ent["khoa"]:
            ent["loi"].append("tên khách (hoặc cột khoá) đang trống")
        elif ent["khoa"] in thay:
            ent["loi"].append(f"trùng khoá với khách ở dòng {thay[ent['khoa']]}; nếu là hai báo giá khác nhau của một khách, thêm cột khoá riêng bằng --cot-khoa")
        else:
            thay[ent["khoa"]] = dong
            ten_ds[ent["khoa"]] = ent
        c.khach.append(ent)
    if a.hang:
        for dong, d in hg_rows:
            row = canon(d, ban_do_h)
            k = khoa_so_sanh(row.get("__khoa") if cot_khoa else row.get("ten_khach", ""))
            if k in ten_ds:
                ten_ds[k]["lines"].append((dong, row))
            else:
                c.mo_coi.append((dong, row.get("ten_khach") or row.get("__khoa") or "(trống)"))
    else:
        for ent in c.khach:
            ent["lines"] = [(ent["dong"], ent["row"])]
    c.vat_khoa = None
    c.bam_chung = {"mau": c.mau.sha, "vat": str(c.vat_mac_dinh), "ban": c.ban,
                   "bac": [[str(t), str(p)] for t, p in (c.bac or [])], "theo": c.theo, "kieu": c.kieu,
                   "tam_ung": str(c.tam_ung), "han": c.han, "tien_to": a.tien_to_so, "mau_ten": a.mau_ten}
    return c


# ---------------------------------------------------------------- tính cho một khách
def nhan_cach_tinh(v):
    k = chuan_khoa(v)
    if k in ("dau_nguoi", "theo_dau_nguoi", "nguoi", "moi_nguoi", "dau_nguoi_"):
        return "dau_nguoi"
    if k in ("tron_goi", "goi", "tron", "tron_goi_"):
        return "tron_goi"
    raise LoiKhach(f"cách tính '{v}' không hiểu; chỉ nhận 'đầu người' hoặc 'trọn gói'")


def dung_khach(c, ent, ngay):
    """Đọc dữ liệu của một khách, kiểm, tính tiền. Trả (giá trị chỗ điền, bảng hàng theo nhóm, kết quả tính). Lỗi thì LoiKhach."""
    loi = list(ent["loi"])
    row = ent["row"]
    khach_vals = {}
    for k in sorted(set(c.mau.khach_keys) | {"ten_khach"}):
        v = row.get(k, "")
        if k.startswith("ngay_") and v != "":
            try:
                v = PC.doc_ngay(v, k)
            except LoiKhach as e:
                loi.append(f"dòng {ent['dong']} (file khách): {e}")
        if v == "" and k in (set(c.mau.khach_keys) | {"ten_khach"}):
            loi.append(f"dòng {ent['dong']} (file khách): ô '{k}' đang trống mà mẫu cần. Điền giá trị (hoặc dấu -) rồi chạy lại")
        khach_vals[k] = v
    so_nguoi = None
    if "so_nguoi" in row and row["so_nguoi"] != "":
        try:
            so_nguoi = PC.doc_so(row["so_nguoi"], "so_nguoi")
            if so_nguoi <= 0 or so_nguoi != so_nguoi.to_integral_value():
                raise LoiKhach(f"cột 'so_nguoi' có giá trị '{row['so_nguoi']}', cần số nguyên dương")
        except LoiKhach as e:
            loi.append(f"dòng {ent['dong']} (file khách): {e}")
            so_nguoi = None
    elif c.mau.co_gia_moi_nguoi or any("cach_tinh" in d for _, d in ent["lines"]):
        loi.append(f"dòng {ent['dong']} (file khách): thiếu 'so_nguoi' (số người) mà mẫu hoặc cách tính theo đầu người cần")
    nhoms = c.mau.nhom
    co_nhom = nhoms != ["chung"]
    if not ent["lines"]:
        loi.append("không có dòng hàng nào trong file hàng")
    dong_hang = []  # dict: nhom, hien thị, so_luong, don_gia, thue
    for dong, d in ent["lines"]:
        ten = f"dòng {dong} (file hàng)"
        try:
            g = "chung"
            nh = d.get("nhom", "")
            if co_nhom:
                g = chuan_khoa(nh)
                if g not in nhoms:
                    raise LoiKhach(f"nhóm '{nh}' không có trong mẫu; nhóm của mẫu: {', '.join(nhoms)}")
            elif nh != "":
                raise LoiKhach(f"có nhóm '{nh}' nhưng mẫu này không chia nhóm. Bỏ cột nhóm hoặc dùng mẫu có nhiều bảng (ví dụ thi-cong)")
            kiem_gia_tri = []
            for k in sorted(c.mau.dong_keys.get(g, set())):
                if k in ("so_luong",) and "cach_tinh" in d:
                    continue
                if d.get(k, "") == "":
                    kiem_gia_tri.append(k)
            if kiem_gia_tri:
                raise LoiKhach("ô " + ", ".join(f"'{k}'" for k in kiem_gia_tri) + " đang trống mà mẫu cần")
            cach = None
            if "cach_tinh" in d:
                cach = nhan_cach_tinh(d["cach_tinh"])
            if cach == "dau_nguoi":
                if so_nguoi is None:
                    raise LoiKhach("tính theo đầu người nhưng khách chưa có số người hợp lệ")
                sl = so_nguoi
                if d.get("so_luong", "") != "" and PC.doc_so(d["so_luong"], "so_luong") != sl:
                    raise LoiKhach(f"tính theo đầu người nên số lượng phải bằng số người ({vn_so(sl)}), file ghi '{d['so_luong']}'. Để trống ô số lượng")
            elif cach == "tron_goi" and d.get("so_luong", "") == "":
                sl = Decimal(1)
            else:
                sl = PC.doc_so(d.get("so_luong", ""), "so_luong")
            dg = PC.doc_so(d.get("don_gia", ""), "don_gia")
            if sl < 0 or dg < 0:
                raise LoiKhach("số lượng và đơn giá không được âm")
            thue = PC.doc_thue(d.get("thue_suat", ""), c.vat_mac_dinh)
            dong_hang.append({"nhom": g, "so_luong": sl, "don_gia": dg, "thue": thue, "raw": d, "cach": cach})
        except LoiKhach as e:
            loi.append(f"{ten}: {e}")
    if loi:
        raise LoiKhach("; ".join(loi))
    tinh = PC.tinh_bao_gia(dong_hang, c.bac, c.theo, c.kieu, c.tam_ung)
    # giá trị chỗ điền ở cấp khách
    gv = dict(khach_vals)
    for k, v in row.items():
        gv.setdefault(k, v)
    gv.update(c.ban)
    gv["tong_tien_hang"] = vn_tien(tinh["tong_hang"])
    gv["chiet_khau_ty_le"] = vn_so(tinh["ck_ty_le"])
    gv["chiet_khau_tien"] = vn_tien(tinh["ck_tien"])
    gv["chiet_khau_ghi_chu"] = tinh["ck_ghi_chu"]
    gv["tien_hang_sau_ck"] = vn_tien(tinh["sau_ck"])
    gv["tong_thue"] = gv["tien_vat"] = vn_tien(tinh["tong_thue"])
    muc = [t[0] for t in tinh["thue"]]
    gv["ty_le_vat"] = "/".join(("KCT" if m == "KCT" else str(m)) for m in muc)
    gv["chi_tiet_thue"] = "\n".join(f"Thuế suất {PC.nhan_thue(m)}: tiền hàng {vn_tien(co)}, thuế {vn_tien(t)}" for m, co, t in tinh["thue"])
    gv["tong_cong"] = vn_tien(tinh["tong_cong"])
    gv["bang_chu"] = so_tien_bang_chu(tinh["tong_cong"])
    gv["tam_ung_ty_le"] = vn_so(c.tam_ung)
    gv["tam_ung_tien"] = vn_tien(tinh["tam_ung"])
    gv["con_lai_tien"] = vn_tien(tinh["con_lai"])
    if so_nguoi:
        gv["gia_moi_nguoi"] = vn_tien(PC.lam_tron(Decimal(tinh["tong_cong"]) / so_nguoi))
    for g in nhoms:
        gv["tong_" + g] = vn_tien(sum(t for t, d in zip(tinh["thanh_tien"], dong_hang) if d["nhom"] == g))
    gv["ngay"] = ngay
    gv["han_hieu_luc"] = PC.cong_ngay(ngay, c.han)
    # bảng hàng hiển thị theo nhóm
    bang = {g: [] for g in nhoms}
    dem = {g: 0 for g in nhoms}
    for d, tt in zip(dong_hang, tinh["thanh_tien"]):
        g = d["nhom"]
        dem[g] += 1
        hien = {k: v for k, v in d["raw"].items() if isinstance(v, str)}
        hien.update({"stt": str(dem[g]), "so_luong": vn_so(d["so_luong"]), "don_gia": vn_tien(int(d["don_gia"])) if d["don_gia"] == d["don_gia"].to_integral_value() else vn_so(d["don_gia"]),
                     "thue_suat": PC.nhan_thue(d["thue"]), "thanh_tien": vn_tien(tt)})
        if d["cach"]:
            hien["cach_tinh"] = NHAN_CACH_TINH[d["cach"]]
        bang[g].append({chuan_khoa(k): v for k, v in hien.items()})
    return gv, bang, tinh


# ---------------------------------------------------------------- lập file Word
def lap_docx(c, gv, bang, tinh, duong_ra, so_bao_gia, stt_khach):
    doc = Document(str(c.mau.duong))
    gv = dict(gv)
    gv["so_bao_gia"] = so_bao_gia
    gv["stt_khach"] = str(stt_khach)
    gv_chuan = {chuan_khoa(k): v for k, v in gv.items()}
    # 1) hàng/đoạn chỉ có khi có chiết khấu
    for p in list(moi_doan(doc)):
        if "{{" in van_ban_doan(p) and any(khoa_mau(k) == "co:chiet_khau" for k in MAU_CHO_DIEN.findall(van_ban_doan(p))):
            if tinh["ck_tien"] == 0:
                tr = next(iter(p.iterancestors(qn("w:tr"))), None)
                muc = tr if tr is not None else p
                if muc.getparent() is not None:
                    muc.getparent().remove(muc)
    # 2) nhân hàng mẫu
    for tr, g, _ in dong_mau_cua(doc):
        cha = tr.getparent()
        moc = tr
        for hien in bang.get(g, []):
            ban = copy.deepcopy(tr)

            def tra_h(khoa, hien=hien):
                nk = khoa_mau(khoa)
                if nk.startswith(("nhom:", "co:")):
                    return ""
                if nk in hien:
                    return hien[nk]
                return gv_chuan.get(nk)
            thay_trong_phan_tu(ban, tra_h)
            moc.addnext(ban)
            moc = ban
        cha.remove(tr)

    def tra(khoa):
        nk = khoa_mau(khoa)
        if nk.startswith(("nhom:", "co:")):
            return ""
        return gv_chuan.get(nk)
    thay_cho_dien(doc, tra)
    con = tim_cho_dien(doc)
    if con:
        raise LoiKhach("còn chỗ điền chưa thay được: " + ", ".join(sorted("{{" + k + "}}" for k in con)))
    doc.core_properties.title = Path(duong_ra).stem
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    tam = Path(duong_ra).with_name("~tam-" + Path(duong_ra).name)
    doc.save(str(tam))
    os.replace(str(tam), str(duong_ra))


# ---------------------------------------------------------------- sổ trạng thái
def doc_so_tt(p):
    if not p.is_file():
        return {"phien_ban": PHIEN_BAN_SO, "so_tiep_theo": 1, "khach": {}}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        raise LoiTep(f"sổ trạng thái {p} hỏng ({e}). Đổi tên hoặc xoá tệp đó rồi chạy lại (máy sẽ làm lại tất cả khách).")


def ghi_so_tt(p, so):
    tam = p.with_name(p.name + ".tam")
    tam.write_text(json.dumps(so, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(str(tam), str(p))


def dien_chu(mau, gv):
    def tra(m):
        k = khoa_mau(m.group(1))
        v = gv.get(k)
        if v is None:
            raise LoiKhach(f"lời thư/tiêu đề cần '{{{{{k}}}}}' mà khách này không có")
        if str(v).strip() == "":
            raise LoiKhach(f"lời thư/tiêu đề cần '{{{{{k}}}}}' mà khách này để trống")
        return str(v)
    return MAU_CHO_DIEN.sub(tra, mau)


def xoa_cu(thu_muc_ra, st):
    for k in ("docx", "pdf", "eml"):
        f = st.get(k)
        if f:
            for rel in (f, ):
                p = thu_muc_ra / rel
                if p.is_file():
                    p.unlink()
        st[k] = None


# ---------------------------------------------------------------- việc chính
def key_cua(ent):
    key = ent["khoa"] or f"dong-{ent['dong']}"
    if ent["loi"] and ent["khoa"] and any(x.startswith("trùng khoá") for x in ent["loi"]):
        key = f"{ent['khoa']}#dong{ent['dong']}"
    return key


def bam_cua(c, ent):
    """Dấu vân tay dữ liệu để biết khách đổi chưa. Chỉ tính các cột khách mà mẫu Word dùng (đổi cột email, địa chỉ... không dùng thì không làm lại Word)."""
    dung = set(c.mau.khach_keys) | {"ten_khach", "so_nguoi", "__khoa"}
    row = {k: v for k, v in ent["row"].items() if k in dung}
    return PC.bam_json({"khach": row, "dong": [d for _, d in ent["lines"]], "cfg": c.bam_chung})


def chay(a):
    c = nap(a)
    ra = Path(a.ra).resolve()
    if a.xem_cot:
        return xem_cot(c)
    ra.mkdir(parents=True, exist_ok=True)
    f_so = ra / "so-trang-thai.json"
    so = doc_so_tt(f_so)
    so.setdefault("khach", {})
    so.setdefault("so_tiep_theo", 1)
    hom_nay = datetime.date.today().strftime("%d/%m/%Y")
    if a.ngay:
        try:
            ngay_chay = PC.doc_ngay(a.ngay, "--ngay")
        except LoiKhach as e:
            raise LoiTep(str(e))
    else:
        ngay_chay = hom_nay
        print(f"Ngày báo giá: khách làm mới dùng hôm nay {hom_nay} (đổi bằng --ngay); khách đã xong giữ ngày cũ.")
    want_pdf, want_eml = a.pdf, a.eml
    soffice = None
    if want_pdf:
        soffice = _mo_rong_pdf.tim_soffice(a.soffice)
        if not soffice:
            print(_mo_rong_pdf.LOI_THIEU_LO)
    moi_cfg = args_luu(a)
    khac = so_sanh_tuy_chon(so.get("cau_hinh"), moi_cfg)
    if khac:
        print("TUỲ CHỌN KHÁC LẦN CHẠY TRƯỚC (máy làm theo lần này; nếu không cố ý thì chạy lại bằng --nhu-lan-truoc):")
        for x in khac:
            print("  " + x)
    so["cau_hinh"] = moi_cfg
    ghi_so_tt(f_so, so)
    print(f"Mẫu: {c.mau.duong.name} | nhóm bảng: {', '.join(c.mau.nhom)} | VAT mặc định: {PC.nhan_thue(c.vat_mac_dinh)}"
          + (f" | chiết khấu: {len(c.bac)} bậc theo {c.theo}, kiểu {c.kieu}" if c.bac else " | không chiết khấu"))
    for g in c.khong_dung:
        print(f"CHÚ Ý: cột '{g}' hợp lệ nhưng mẫu này không dùng nên không in vào báo giá (muốn bỏ hẳn cột: --bo-cot \"{g}\").")
    ds_run = []  # kết quả mỗi khách trong lần chạy
    dung_ten = {(st.get("docx") or "").lower() for st in so["khach"].values()}
    cho_pdf, cho_eml = [], []
    for stt, ent in enumerate(c.khach, start=1):
        kq = {"ent": ent, "stt": stt, "loi": [], "ghi_chu": [], "hanh_dong": "", "khoa": ent["khoa"]}
        ds_run.append(kq)
        key = key_cua(ent)
        st = so["khach"].get(key)
        bam = bam_cua(c, ent)
        kq["key"] = key
        moi = st is None
        if moi:
            st = {"so_bao_gia_so": so["so_tiep_theo"], "docx": None, "pdf": None, "eml": None, "bam": None, "eml_bam": None,
                  "ngay": None, "loi": [], "so": {}}
            so["so_tiep_theo"] += 1
            so["khach"][key] = st
        so_bg = f"{a.tien_to_so}{st['so_bao_gia_so']:03d}"
        doi = (st.get("bam") != bam)
        lan_truoc_loi = bool(st.get("loi")) and not moi
        ten_kh = ent["row"].get("ten_khach") or ent["khoa_goc"] or f"(dòng {ent['dong']})"
        kq["ten"] = ten_kh
        try:
            gv, bang, tinh = dung_khach(c, ent, ngay_chay)
        except LoiKhach as e:
            if st.get("bam") != bam:
                xoa_cu(ra, st)
            st.update({"bam": bam, "loi": [str(e)], "so": {}, "ngay": st.get("ngay"), "ten": ten_kh})
            kq["loi"] = [str(e)]
            kq["hanh_dong"] = "LỖI"
            print(f"[LỖI] {ten_kh} (dòng {ent['dong']} file khách): {e}")
            ghi_so_tt(f_so, so)
            continue
        st["ten"] = ten_kh
        # tên file
        if not st.get("docx"):
            base = ten_file_an_toan(a.mau_ten.replace("{ten}", ten_kh))
            ten_file = base + ".docx"
            i = 2
            while ten_file.lower() in dung_ten:
                ten_file = f"{base} ({i}).docx"
                i += 1
            dung_ten.add(ten_file.lower())
            st["docx"] = ten_file
        f_docx = ra / st["docx"]
        doi_ngay = bool(a.ngay) and not moi and bool(st.get("ngay")) and st["ngay"] != ngay_chay
        can_docx = a.lam_lai_tat_ca or doi or doi_ngay or not f_docx.is_file()
        if can_docx:
            ngay_dung = ngay_chay if (doi or doi_ngay or a.lam_lai_tat_ca or moi or not st.get("ngay")) else st["ngay"]
            gv["ngay"] = ngay_dung
            gv["han_hieu_luc"] = PC.cong_ngay(ngay_dung, c.han)
            try:
                lap_docx(c, gv, bang, tinh, f_docx, so_bg, stt)
            except LoiKhach as e:
                st.update({"bam": bam, "loi": [str(e)], "so": {}})
                kq["loi"] = [str(e)]
                kq["hanh_dong"] = "LỖI"
                print(f"[LỖI] {ten_kh}: {e}")
                ghi_so_tt(f_so, so)
                continue
            st["ngay"] = ngay_dung
            if moi:
                kq["hanh_dong"] = "MỚI"
            elif doi:
                kq["hanh_dong"] = "LÀM LẠI (dữ liệu đổi)"
            elif doi_ngay:
                kq["hanh_dong"] = "LÀM LẠI (ngày báo giá đổi)"
            elif a.lam_lai_tat_ca:
                kq["hanh_dong"] = "LÀM LẠI (ép --lam-lai-tat-ca)"
            else:
                kq["hanh_dong"] = "LÀM LẠI (thiếu file Word)"
            if lan_truoc_loi:
                kq["hanh_dong"] = "LÀM LẠI (lần trước lỗi" + (", dữ liệu đã đổi)" if doi else ")")
            st["pdf"] = None
            if st.get("eml"):
                st["eml_bam"] = None
        else:
            kq["hanh_dong"] = "BỎ QUA (đã xong, dữ liệu không đổi)"
            gv["ngay"] = st["ngay"]
            gv["han_hieu_luc"] = PC.cong_ngay(st["ngay"], c.han)
        st["bam"] = bam
        st["loi"] = []
        st["so_bao_gia"] = so_bg
        st["so"] = {"tong_hang": tinh["tong_hang"], "chiet_khau": tinh["ck_tien"], "thue": tinh["tong_thue"], "tong_cong": tinh["tong_cong"],
                    "bang_chu": gv["bang_chu"]}
        kq["gv"] = gv
        kq["can_docx"] = can_docx
        # PDF cần làm?
        if want_pdf:
            f_pdf = ra / "pdf" / (Path(st["docx"]).stem + ".pdf")
            if can_docx or not (st.get("pdf") and f_pdf.is_file()):
                cho_pdf.append((key, f_docx))
        if want_eml:
            cho_eml.append(key)
        kq["tong_cong"] = vn_tien(tinh["tong_cong"])
        ghi_so_tt(f_so, so)
    # ---- PDF
    thieu_lo = False
    ds_theo_key = {k["key"]: k for k in ds_run if "key" in k}
    if want_pdf and cho_pdf:
        if not soffice:
            thieu_lo = True
            for key, _ in cho_pdf:
                ds_theo_key[key]["ghi_chu"].append("chưa có PDF: máy chưa có LibreOffice")
        else:
            print(f"Xuất PDF {len(cho_pdf)} file bằng LibreOffice ({soffice}), không cửa sổ, có hạn giờ ...")
            kq_pdf = _mo_rong_pdf.xuat_pdf(soffice, [f for _, f in cho_pdf], ra / "pdf")
            for key, f in cho_pdf:
                ok, gc = kq_pdf.get(str(f), (False, "không rõ"))
                st = so["khach"][key]
                if ok:
                    st["pdf"] = "pdf/" + Path(st["docx"]).stem + ".pdf"
                    ds_theo_key[key]["ghi_chu"].append(f"PDF {gc}")
                    ds_theo_key[key].setdefault("them", []).append("PDF")
                else:
                    st["loi"] = st.get("loi", []) + [f"PDF lỗi: {gc}"]
                    ds_theo_key[key]["loi"].append(f"PDF lỗi: {gc}")
                    print(f"[LỖI] {st['ten']}: PDF lỗi: {gc}")
            ghi_so_tt(f_so, so)
    # ---- thư nháp
    thieu_email = []
    if want_eml:
        for kq in ds_run:
            key = kq.get("key")
            if key not in cho_eml or kq["loi"] and kq["hanh_dong"] == "LỖI":
                continue
            st = so["khach"][key]
            gv = kq["gv"]
            f_docx = ra / st["docx"]
            f_pdf = (ra / st["pdf"]) if st.get("pdf") and (ra / st["pdf"]).is_file() else None
            if not (kq["ent"]["row"].get("email", "") or "").strip():
                # thiếu email chỉ là cảnh báo của riêng thư nháp, không phải lỗi của khách
                if st.get("eml"):
                    cu = ra / st["eml"]
                    if cu.is_file():
                        cu.unlink()
                    st["eml"] = st["eml_bam"] = None
                kq["ghi_chu"].append("chưa có thư nháp: thiếu email")
                kq.setdefault("canh_bao", []).append("thiếu email")
                thieu_email.append(kq["ten"])
                continue
            try:
                den = _mo_rong_eml.tach_nguoi_nhan(kq["ent"]["row"].get("email", ""))
                loai_dk = a.dinh_kem
                if loai_dk == "tu-dong":
                    dk = [f_pdf] if f_pdf else [f_docx]
                elif loai_dk == "docx":
                    dk = [f_docx]
                elif loai_dk == "pdf":
                    if not f_pdf:
                        raise ValueError("--dinh-kem pdf nhưng chưa có PDF; chạy thêm --pdf (cần LibreOffice)")
                    dk = [f_pdf]
                else:
                    if not f_pdf:
                        raise ValueError("--dinh-kem ca-hai nhưng chưa có PDF; chạy thêm --pdf (cần LibreOffice)")
                    dk = [f_docx, f_pdf]
                tu_gui = nguoi_gui(c, a)
                eml_bam = PC.bam_json({"bam": st["bam"], "thu": c.thu_mau, "tieu_de": c.tieu_de, "tu": tu_gui, "dk": [Path(x).name for x in dk],
                                       "ngay": st["ngay"], "den": den, "khach": kq["ent"]["row"]})
                f_eml = ra / "eml" / (Path(st["docx"]).stem + ".eml")
                if st.get("eml") and st.get("eml_bam") == eml_bam and f_eml.is_file() and not a.lam_lai_tat_ca:
                    continue
                gv2 = {chuan_khoa(k): v for k, v in gv.items()}
                gv2["so_bao_gia"] = st["so_bao_gia"]
                gv2.update({chuan_khoa(k): v for k, v in kq["ent"]["row"].items()})
                noi_dung = dien_chu(c.thu_mau, gv2)
                tieu = dien_chu(c.tieu_de, gv2)
                data = _mo_rong_eml.tao_eml(den, tieu, noi_dung, dk, tu_gui)
                f_eml.parent.mkdir(parents=True, exist_ok=True)
                f_eml.write_bytes(data)
                st["eml"] = "eml/" + f_eml.name
                st["eml_bam"] = eml_bam
                kq["ghi_chu"].append("thư nháp .eml")
                kq.setdefault("them", []).append("thư nháp")
            except (ValueError, LoiKhach) as e:
                st["loi"] = st.get("loi", []) + [f"thư nháp lỗi: {e}"]
                kq["loi"].append(f"thư nháp lỗi: {e}")
                print(f"[LỖI] {st['ten']}: thư nháp lỗi: {e}. Word đã tạo xong; sửa dữ liệu rồi chạy lại đúng lệnh cũ, máy chỉ làm bù phần lỗi.")
        ghi_so_tt(f_so, so)
    # ---- nhãn việc đã làm (chỉ ghi "làm lại" khi thật sự ghi lại file Word) và dòng từng khách
    for kq in ds_run:
        if kq.get("them") and kq["hanh_dong"].startswith("BỎ QUA"):
            kq["hanh_dong"] = "BỔ SUNG (" + ", ".join(kq["them"]) + ")"
        if kq["hanh_dong"] != "LỖI" and "gv" in kq:
            st = so["khach"][kq["key"]]
            print(f"[{kq['hanh_dong']}] {kq['ten']} -> {st['docx']}  (tổng cộng {kq['tong_cong']})"
                  + (f"  [{'; '.join(kq['ghi_chu'])}]" if kq["ghi_chu"] and not kq["hanh_dong"].startswith("BỎ QUA") else ""))
    # ---- bảng đối chiếu
    ghi_bang_doi_chieu(ra, c, so, ds_run, hom_nay)
    n_loi = sum(1 for k in ds_run if k["loi"]) + len(c.mo_coi)
    dem = {}
    for k in ds_run:
        h = k["hanh_dong"].split(" (")[0]
        dem[h] = dem.get(h, 0) + 1
    print("Tổng: " + ", ".join(f"{v} {k}" for k, v in dem.items()) + (f"; {len(c.mo_coi)} dòng hàng không thuộc khách nào" if c.mo_coi else ""))
    for dong, ten in c.mo_coi:
        print(f"[LỖI] dòng {dong} file hàng thuộc khách '{ten}' không có trong danh sách khách (kiểm lại tên khách hoặc thêm khách vào file khách)")
    kiem = f"{py()} {q(GOC / 'scripts' / 'kiem_tra_mo_rong.py')} {q(ra)}"
    print("THU MUC RA:", ra)
    print("Bảng đối chiếu: bang-doi-chieu.csv (mở bằng Excel); sổ trạng thái: so-trang-thai.json (đừng xoá nếu muốn chạy lại chỉ khách lỗi hoặc mới).")
    if thieu_email:
        print(f"CẢNH BÁO: {len(thieu_email)} khách chưa có thư nháp vì thiếu email (báo giá Word/PDF của họ vẫn đúng): " + "; ".join(thieu_email)
              + ". Điền email vào file khách rồi chạy lại: máy chỉ làm bù thư nháp cho các khách này.")
    if n_loi:
        print(f"CÓ {n_loi} MỤC LỖI. Sửa dữ liệu rồi chạy lại đúng lệnh cũ: máy bỏ qua khách đã xong và chỉ làm lại khách lỗi, khách mới, khách đổi dữ liệu.")
    if thieu_lo:
        print("CHƯA XONG phần PDF (thiếu LibreOffice), xem hướng dẫn cài ở trên.")
    print("Việc tiếp theo, chưa được báo xong khi chưa chạy lệnh kiểm này:")
    print("  " + kiem)
    print("Lệnh chạy lại (đủ mọi tuỳ chọn của lần này): " + lenh_chay_lai(a))
    print("Cách ngắn: " + f"{py()} {q(GOC / 'scripts' / 'bao_gia_mo_rong.py')} --nhu-lan-truoc --ra {q(ra)}")
    print("NHẮC: điều khoản trong mẫu (giao hàng, thanh toán, bảo hành, hiệu lực...) là mẫu tham khảo do skill viết sẵn, không phải của bạn. "
          "Đọc lại và sửa cho đúng công ty trước khi gửi khách (xem: --xem-dieu-khoan).")
    if n_loi:
        return 1
    if thieu_lo:
        return 3
    return 0


def nguoi_gui(c, a):
    """Địa chỉ From của thư nháp: --tu nếu có; không thì email bên bán kèm tên công ty; không có cả hai thì không ghi From."""
    if a.tu:
        return a.tu
    em = (c.ban.get("ban_email") or "").strip()
    if not em:
        return None
    ten = (c.ban.get("ban_ten") or "").strip()
    return f"{ten} <{em}>" if ten else em


KHONG_LUU = ("nhu_lan_truoc", "xem_cot", "cac_mau", "xem_dieu_khoan")


def ten_tuy_chon(ap, dest):
    for act in ap._actions:
        if act.dest == dest and act.option_strings:
            return act.option_strings[0]
    return "--" + dest.replace("_", "-")


def so_sanh_tuy_chon(cu, moi):
    """Liệt kê chỗ khác giữa tuỳ chọn lần trước (trong sổ) và lần này."""
    if not cu:
        return []
    ap = lam_parser()
    kq = []
    for k in sorted(set(cu) | set(moi)):
        if k in KHONG_LUU or k == "ra":
            continue
        a, b = cu.get(k), moi.get(k)
        if a != b:
            def hien(v):
                return "(không ghi)" if v in (None, False, []) else ("bật" if v is True else str(v))
            kq.append(f"{ten_tuy_chon(ap, k)}: lần trước {hien(a)}, lần này {hien(b)}")
    return kq


def lenh_chay_lai(a):
    """Lệnh đầy đủ (đường dẫn tuyệt đối, nháy kép) để chạy lại y hệt lần này."""
    ap = lam_parser()
    d = args_luu(a)
    parts = [py(), q(GOC / "scripts" / "bao_gia_mo_rong.py")]
    for act in ap._actions:
        if not act.option_strings or act.dest in KHONG_LUU or act.dest == "help":
            continue
        v = d.get(act.dest)
        if act.dest not in ("mau", "ra") and (v is None or v == act.default):
            continue
        if act.dest == "mau" and v is None:
            continue
        flag = act.option_strings[0]
        if isinstance(act, argparse._StoreTrueAction):
            if v:
                parts.append(flag)
        elif isinstance(v, list):
            for x in v:
                parts += [flag, q(x)]
        else:
            parts += [flag, q(v)]
    return " ".join(parts)


def nap_lan_truoc(a, ap, argv):
    """--nhu-lan-truoc: lấy tuỳ chọn đã lưu trong sổ của thư mục --ra; tuỳ chọn gõ thêm lần này ghi đè (và sẽ được in là khác lần trước)."""
    if not any(x == "--ra" or x.startswith("--ra=") for x in argv):
        raise LoiTep("--nhu-lan-truoc cần kèm --ra <thư mục kết quả của lần chạy trước>")
    f = Path(a.ra) / "so-trang-thai.json"
    so = doc_so_tt(f)
    cu = so.get("cau_hinh")
    if not f.is_file() or not cu:
        raise LoiTep(f"không có tuỳ chọn đã lưu trong {f}: thư mục này chưa chạy lần nào. Chạy đủ tuỳ chọn một lần, các lần sau dùng --nhu-lan-truoc.")
    gop = {act.dest: act.default for act in ap._actions if act.option_strings and act.dest != "help"}
    gop.update({k: v for k, v in cu.items() if k not in KHONG_LUU})
    for act in ap._actions:
        if act.option_strings and act.dest not in KHONG_LUU and act.dest not in ("ra", "help") and getattr(a, act.dest) != act.default:
            gop[act.dest] = getattr(a, act.dest)
    gop["ra"] = a.ra
    for k in KHONG_LUU:
        gop[k] = False
    return argparse.Namespace(**gop)


def dieu_khoan(mau):
    """Chữ của mục điều khoản/điều kiện trong mẫu (các đoạn sau tiêu đề bắt đầu bằng 'Điều ')."""
    kq, bat = [], False
    for el in mau.doc.element.body:
        if el.tag != qn("w:p"):
            if bat:
                break
            continue
        tx = van_ban_doan(el).strip()
        if not bat:
            if tx.startswith("Điều "):
                bat = True
                kq.append(tx)
            continue
        if tx:
            kq.append(tx)
    return kq


def args_luu(a):
    d = {k: v for k, v in vars(a).items() if k not in KHONG_LUU}
    for k in ("khach", "hang", "bac_ck", "ban", "thu_mau", "soffice", "ra"):
        if d.get(k):
            d[k] = str(Path(d[k]).resolve())
    if d.get("mau") and d["mau"] not in _mo_rong_mau.MAU:
        d["mau"] = str(Path(d["mau"]).resolve())
    return d


def ghi_bang_doi_chieu(ra, c, so, ds_run, hom_nay):
    cac_cot = ["stt", "so_bao_gia", "ten_khach", "trang_thai", "hanh_dong", "ghi_chu", "tep_word", "tep_pdf", "tep_eml",
               "tong_tien_hang", "chiet_khau", "tien_thue", "tong_cong", "bang_chu"]
    with open(ra / "bang-doi-chieu.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cac_cot)
        da = set()
        for k in ds_run:
            key = k.get("key")
            st = so["khach"].get(key, {}) if key else {}
            da.add(key)
            loi = k["loi"]
            sv = st.get("so", {})
            w.writerow([k["stt"], st.get("so_bao_gia", ""), k.get("ten", ""), "LỖI" if loi else "XONG", k["hanh_dong"],
                        " | ".join(loi + k["ghi_chu"]), "" if loi and not st.get("docx") else (st.get("docx") or ""),
                        st.get("pdf") or "", st.get("eml") or "", sv.get("tong_hang", ""), sv.get("chiet_khau", ""), sv.get("thue", ""),
                        sv.get("tong_cong", ""), sv.get("bang_chu", "")])
        for dong, ten in c.mo_coi:
            w.writerow(["", "", ten, "LỖI", "LỖI", f"dòng {dong} file hàng thuộc khách không có trong danh sách khách", "", "", "", "", "", "", "", ""])
        for key, st in so["khach"].items():
            if key not in da:
                w.writerow(["", st.get("so_bao_gia", ""), st.get("ten", key), "KHÔNG CÒN TRONG DANH SÁCH", "GIỮ NGUYÊN",
                            "khách này không còn trong file khách lần này; file cũ giữ nguyên", st.get("docx") or "", st.get("pdf") or "",
                            st.get("eml") or "", "", "", "", "", ""])


def xem_cot(c):
    print("MẪU:", c.mau.duong.name, "| nhóm bảng hàng:", ", ".join(c.mau.nhom))
    print("FILE KHÁCH: máy hiểu từng cột như sau")
    for g in c.tk:
        t = c.ban_do_k.get(g)
        print(f"  '{g}' -> " + (t if t else ("(bỏ, do --bo-cot)" if chuan_khoa(g) in {chuan_khoa(x) for x in (c.a.bo_cot or [])} else "CHƯA HIỂU")))
    if c.th:
        print("FILE HÀNG: máy hiểu từng cột như sau")
        for g in c.th:
            t = c.ban_do_h.get(g)
            print(f"  '{g}' -> " + (t if t else ("(bỏ, do --bo-cot)" if chuan_khoa(g) in {chuan_khoa(x) for x in (c.a.bo_cot or [])} else "CHƯA HIỂU")))
    for g in c.khong_dung:
        print(f"CHÚ Ý: cột '{g}' hợp lệ nhưng mẫu này không dùng.")
    if c.van:
        print("CHƯA CHẠY ĐƯỢC:")
        for v in c.van:
            print("  - " + v)
        print("Cách xử lý: " + c.cach_sua)
        return 2
    print("Mọi cột đã hiểu, mọi thông tin mẫu cần đều có. Việc tiếp theo: chạy lại đúng lệnh này, bỏ --xem-cot và thêm --ra <thư mục kết quả>.")
    return 0


def cac_mau():
    print("6 mẫu theo ngành (thư mục mau/ của skill). Dùng --mau <tên>:")
    for k, v in _mo_rong_mau.MAU.items():
        p = GOC / "mau" / f"{k}.docx"
        print(f"\n{k}: {v['ten']}\n  {v['mo_ta']}")
        if p.is_file():
            m = Mau(p)
            print("  cột khách cần:", ", ".join(sorted(m.khach_keys)))
            for g in m.nhom:
                print(f"  cột hàng cần (nhóm {g}):", ", ".join(sorted(m.dong_keys.get(g, set()) | {"so_luong", "don_gia"})))
        else:
            print("  (chưa có tệp mẫu; tạo bằng tao_mau_nganh.py)")
    print("\nViệc tiếp theo: xem cột máy hiểu từ dữ liệu của bạn bằng đúng lệnh làm báo giá có thêm --xem-cot.")


_AP = []


def lam_parser():
    if _AP:
        return _AP[0]
    ap = argparse.ArgumentParser(description="Báo giá hàng loạt")
    ap.add_argument("--cac-mau", action="store_true", help="liệt kê 6 mẫu theo ngành")
    ap.add_argument("--mau", help="tên ngành (ban-hang, dich-vu, thi-cong, in-an, phan-mem, su-kien) hoặc đường dẫn file .docx")
    ap.add_argument("--khach", help="danh sách khách .csv/.xlsx")
    ap.add_argument("--hang", help="danh sách hàng .csv/.xlsx; không có thì mỗi dòng của file khách là một dòng hàng")
    ap.add_argument("--ban", help="file JSON thông tin bên bán (xem vi-du/nguoi-ban.json)")
    ap.add_argument("--ra", default="ket-qua/bao-gia", help="thư mục kết quả (chạy lại cùng thư mục để chỉ làm khách lỗi hoặc mới)")
    ap.add_argument("--vat", default="10", help="thuế mặc định khi dòng hàng không ghi: 0, 5, 8, 10 hoặc KCT")
    ap.add_argument("--ngay", help="ngày báo giá dd/mm/yyyy (mặc định hôm nay)")
    ap.add_argument("--han-hieu-luc", default="15", help="số ngày hiệu lực kể từ ngày báo giá (mặc định 15)")
    ap.add_argument("--tien-to-so", default="BG-", help="tiền tố số báo giá (mặc định BG-)")
    ap.add_argument("--mau-ten", default="Báo giá - {ten}", help="kiểu tên file, {ten} là tên khách")
    ap.add_argument("--cot-khoa", help="cột dùng làm khoá khách (mặc định là tên khách); dùng khi tên khách có thể đổi")
    ap.add_argument("--sheet-khach")
    ap.add_argument("--sheet-hang")
    ap.add_argument("--anh-xa", action="append", metavar='"CỘT=truong"', help="báo máy cột của bạn là trường nào; dùng nhiều lần")
    ap.add_argument("--bo-cot", action="append", metavar='"CỘT"', help="cột cố ý không dùng; dùng nhiều lần")
    ap.add_argument("--bac-ck", help="bảng bậc chiết khấu .csv/.xlsx, hai cột: tu, phan_tram")
    ap.add_argument("--ck-theo", choices=["tong-tien", "so-luong"], default="tong-tien")
    ap.add_argument("--ck-kieu", choices=["ca-don", "luy-tien"], default="ca-don")
    ap.add_argument("--tam-ung", default="30", help="tỷ lệ tạm ứng phần trăm cho mẫu có mục tạm ứng (mặc định 30)")
    ap.add_argument("--pdf", action="store_true", help="xuất PDF cùng lúc bằng LibreOffice")
    ap.add_argument("--soffice", help="đường dẫn soffice nếu máy để ở chỗ lạ")
    ap.add_argument("--eml", action="store_true", help="tạo thư nháp .eml cho mỗi khách (không gửi)")
    ap.add_argument("--thu-mau", help="file chữ lời thư, có thể dùng {{ten_khach}}, {{nguoi_lien_he}}, {{so_bao_gia}}, {{tong_cong}}...")
    ap.add_argument("--tieu-de", help="tiêu đề thư, mặc định: Báo giá {{so_bao_gia}} - {{ten_khach}}")
    ap.add_argument("--tu", help="địa chỉ người gửi ghi vào thư nháp (không bắt buộc)")
    ap.add_argument("--dinh-kem", choices=["tu-dong", "docx", "pdf", "ca-hai"], default="tu-dong",
                    help="tệp đính kèm: tu-dong là PDF nếu đã có, không thì Word")
    ap.add_argument("--lam-lai-tat-ca", action="store_true", help="bỏ qua sổ trạng thái, làm lại mọi khách")
    ap.add_argument("--xem-cot", action="store_true", help="chỉ cho xem máy hiểu từng cột thế nào rồi dừng")
    ap.add_argument("--nhu-lan-truoc", action="store_true", help="nạp lại đúng các tuỳ chọn và đường dẫn tệp của lần chạy trước trong thư mục --ra (chỉ cần kèm --ra)")
    ap.add_argument("--xem-dieu-khoan", action="store_true", help="in các điều khoản có sẵn trong mẫu (kèm --mau) rồi dừng")
    _AP.append(ap)
    return ap


def main(argv=None):
    ap = lam_parser()
    a = ap.parse_args(argv)
    try:
        if a.cac_mau:
            cac_mau()
            return 0
        if a.xem_dieu_khoan:
            if not a.mau:
                raise LoiTep("--xem-dieu-khoan cần kèm --mau")
            m = Mau(tim_mau(a.mau))
            print(f"ĐIỀU KHOẢN CÓ SẴN TRONG MẪU {m.duong.name} (chỗ {{{{...}}}} máy tự điền; đây là mẫu tham khảo do skill viết):")
            for x in dieu_khoan(m) or ["(mẫu này không có mục điều khoản/điều kiện)"]:
                print("  " + x)
            print("Muốn đổi: chép mẫu ra thư mục làm việc, sửa bằng Word, rồi chạy với --mau <đường dẫn bản chép> (đừng sửa tệp trong thư mục skill).")
            print("Chép mẫu: " + (f"{py()} -c \"import shutil,sys; shutil.copy(sys.argv[1], sys.argv[2])\" {q(m.duong)} {q('mau-cua-toi.docx')}"))
            return 0
        if a.nhu_lan_truoc:
            a = nap_lan_truoc(a, ap, argv if argv is not None else sys.argv[1:])
        if not a.mau or not a.khach:
            raise LoiTep("thiếu --mau hoặc --khach. Xem các mẫu: " + f"{py()} {q(GOC / 'scripts' / 'bao_gia_mo_rong.py')} --cac-mau")
        return chay(a)
    except LoiTep as e:
        print("LỖI: " + str(e))
        return 2


if __name__ == "__main__":
    sys.exit(main())
