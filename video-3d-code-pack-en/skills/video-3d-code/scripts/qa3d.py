# -*- coding: utf-8 -*-
"""qa3d.py - hai kiểm MỚI cho video 3D, đo trên chính các khung vừa vẽ (trước khi ghép MP4). / Two NEW 3D checks, measured on the frames just drawn.
  1) mặt nhân vật hướng về máy trong 3 giây đầu (cosin hướng mặt - hướng tới camera >= 0,5 ở phần lớn mốc)
  2) vùng cháy sáng trắng (>= 250 ở cả ba kênh) trong hộp đầu nhân vật và trên cả khung; khung trống (gần như một màu)
Trả danh sách lỗi theo giây. / Returns a list of issues by second.
"""
import numpy as np
from PIL import Image

import chung
from chung import _


def soat(tam, thong, fps=30):
    loi, mau = [], []
    n_mat, n_ok = 0, 0
    for r in thong:
        t = r["t"]
        i = int(round(t * fps))
        f = tam / ("f%05d.jpg" % i)
        if not f.exists():
            continue
        a = np.asarray(Image.open(f).convert("RGB"))
        h, w = a.shape[:2]
        trang = (a.min(axis=2) >= 250)
        tong_trang = float(trang.mean())
        sd = float(a.std())
        dau_trang = None
        if r.get("hop_dau"):
            x0, y0, x1, y1 = r["hop_dau"][0]
            x0, x1 = int(max(0, x0)), int(min(w, x1)); y0, y1 = int(max(0, y0)), int(min(h, y1))
            if x1 > x0 and y1 > y0:
                dau_trang = float(trang[y0:y1, x0:x1].mean())
        mat = r["mat"][0] if r.get("mat") else None
        mau.append({"t": t, "trang_ca_khung": round(tong_trang, 4), "trang_trong_dau": None if dau_trang is None else round(dau_trang, 4), "mat_huong_may": None if mat is None else round(mat, 2), "do_lech_chuan": round(sd, 1), "cao_nhan_vat": [round(c, 2) for c in r.get("cao_nv", [])], "chuyen_canh": round(r.get("dip") or 0, 2)})
        if tong_trang > 0.02:
            loi.append({"giay": t, "loai": "chay_sang", "noi_dung": _("Vùng cháy sáng trắng chiếm %.1f%% khung.", "Blown-out white covers %.1f%% of the frame.") % (tong_trang * 100)})
        if dau_trang is not None and dau_trang > 0.12:
            loi.append({"giay": t, "loai": "chay_sang_mat", "noi_dung": _("Mặt/đầu nhân vật cháy sáng trắng %.0f%% diện tích đầu.", "Character head blown out %.0f%% of its area.") % (dau_trang * 100)})
        if sd < 6 and (r.get("dip") or 0) < 0.5:        # khung tối cố ý của chuyển cảnh không phải lỗi
            loi.append({"giay": t, "loai": "khung_trong", "noi_dung": _("Khung gần như một màu (độ lệch chuẩn %.1f).", "Frame is nearly one colour (std %.1f).") % sd})
        if t <= 3.0 and mat is not None:
            n_mat += 1
            n_ok += 1 if mat >= 0.5 else 0
    if n_mat and n_ok < max(1, int(0.5 * n_mat + 0.5)):
        loi.append({"giay": 0, "loai": "mat_khong_huong_may", "noi_dung": _("Chỉ %d/%d mốc trong 3 giây đầu có mặt nhân vật hướng về máy (cần nhìn thấy mặt để giữ người xem).", "Only %d/%d samples in the first 3 s show the character facing the camera (the face must be visible to keep viewers).") % (n_ok, n_mat)})
    kq = {"mat_huong_may_3s": "%d/%d" % (n_ok, n_mat), "loi": loi, "mau": mau}
    print("  " + _("Soát 3D: mặt hướng máy 3 giây đầu %d/%d mốc; %d lỗi (cháy sáng/khung trống).", "3D check: face toward camera in first 3 s %d/%d samples; %d issue(s) (blown out / blank).") % (n_ok, n_mat, len(loi)))
    for e in loi[:6]:
        print("    - %ss %s: %s" % (e["giay"], e["loai"], e["noi_dung"]))
    return kq
