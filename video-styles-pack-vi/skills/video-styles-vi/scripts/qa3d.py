# -*- coding: utf-8 -*-
"""qa3d.py - các kiểm riêng cho video 3D, đo trên chính các khung vừa vẽ (trước khi ghép MP4). / 3D-only checks, measured on the frames just drawn.
  1) mặt nhân vật hướng về máy trong 3 giây đầu (cosin hướng mặt - hướng tới camera >= 0,5 ở phần lớn mốc)
  2) vùng cháy sáng trắng (>= 250 ở cả ba kênh) trong hộp đầu nhân vật và trên cả khung; khung trống (gần như một màu)
  3) (bản 1.1) nhân vật chạm/bị cắt mép khung: hộp bao cả người (px) vượt ra ngoài khung quá 3% bề ngang/bề cao (chân ở mép dưới cho phép tới 15%)
  4) (bản 1.1) phụ đề đè lên nhân vật: khung chữ nhật của phụ đề đang hiện chồng lên hơn 10% hộp bao người hoặc hơn 5% hộp đầu
Trả danh sách lỗi theo giây. / Returns a list of issues by second.
"""
import numpy as np
from PIL import Image

import chung
from chung import _


CAT_MEP = 0.03       # phần hộp người vượt ra ngoài khung (theo bề ngang/bề cao) coi là bị cắt
CAT_MEP_DUOI = 0.15  # mép dưới: ảnh cận cố ý cắt chân nên cho rộng hơn
CAT_KEO_DAI = 1.5    # giây: cắt mép ngắn hơn thế coi là đang đi vào/ra khung
CHAN_BO = 0.35       # phần dưới của hộp người coi là chân, không tính vào chỗ phụ đề đè
DE_THAN = 0.10       # phụ đề phủ quá phần này của đầu + thân + tay
DE_DAU = 0.05        # ...hoặc quá phần này của hộp đầu


def _giao(a, b):
    """Diện tích giao của hai hộp [x0, y0, x1, y1]."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return max(0.0, w) * max(0.0, h)


def _dien_tich(a):
    return max(1.0, (a[2] - a[0]) * (a[3] - a[1]))


def soat(tam, thong, fps=30):
    loi, mau = [], []
    n_mat, n_ok = 0, 0
    n_cat, n_de = 0, 0
    cat_ung = []          # (nhân vật, số thứ tự mốc, giây, lỗi): chỉ giữ khi cắt kéo dài, xem bên dưới
    nmoc = -1
    for r in thong:
        nmoc += 1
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
        mau.append({"t": t, "trang_ca_khung": round(tong_trang, 4), "trang_trong_dau": None if dau_trang is None else round(dau_trang, 4), "mat_huong_may": None if mat is None else round(mat, 2), "do_lech_chuan": round(sd, 1), "cao_nhan_vat": [round(c, 2) for c in r.get("cao_nv", [])], "hop_nguoi_px": [[round(v) for v in b] for b in (r.get("hop_nv") or [])], "chuyen_canh": round(r.get("dip") or 0, 2)})
        if tong_trang > 0.02:
            loi.append({"giay": t, "loai": "chay_sang", "noi_dung": _("Vùng cháy sáng trắng chiếm %.1f%% khung.", "Blown-out white covers %.1f%% of the frame.") % (tong_trang * 100)})
        if dau_trang is not None and dau_trang > 0.12:
            loi.append({"giay": t, "loai": "chay_sang_mat", "noi_dung": _("Mặt/đầu nhân vật cháy sáng trắng %.0f%% diện tích đầu.", "Character head blown out %.0f%% of its area.") % (dau_trang * 100)})
        if sd < 6 and (r.get("dip") or 0) < 0.5:        # khung tối cố ý của chuyển cảnh không phải lỗi
            loi.append({"giay": t, "loai": "khung_trong", "noi_dung": _("Khung gần như một màu (độ lệch chuẩn %.1f).", "Frame is nearly one colour (std %.1f).") % sd})
        toi = (r.get("dip") or 0) >= 0.5                  # khung tối cố ý của chuyển cảnh: không soát hình học
        kw, kh = (r.get("khung") or [w, h])[:2]
        for k, bx in enumerate(r.get("hop_nv") or []):
            if toi:
                break
            bw_, bh_ = max(1.0, bx[2] - bx[0]), max(1.0, bx[3] - bx[1])
            tx, ty = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            if not (0.0 <= tx <= kw and 0.0 <= ty <= kh):     # tâm người nằm ngoài khung: đang đi vào/ra (hoặc không nằm trong cảnh quay), không phải bị cắt
                continue
            cat = {"trai": max(0.0, -bx[0]) / bw_, "phai": max(0.0, bx[2] - kw) / bw_, "tren": max(0.0, -bx[1]) / bh_, "duoi": max(0.0, bx[3] - kh) / bh_}
            xau = [c for c, v in cat.items() if v > (CAT_MEP_DUOI if c == "duoi" else CAT_MEP)]
            if mau:
                mau[-1].setdefault("cat_mep", []).append({c: round(v, 3) for c, v in cat.items()})
            if xau:
                ten = {"trai": _("trái", "left"), "phai": _("phải", "right"), "tren": _("trên", "top"), "duoi": _("dưới", "bottom")}
                cat_ung.append((k, nmoc, t, {"giay": t, "loai": "nhan_vat_cat_mep", "noi_dung": _("Nhân vật %d bị cắt ở mép %s khung (%s). Nếu không cố ý (đi vào/ra khung, ảnh cận) thì lùi máy hoặc dời nhân vật vào trong.",
                                                                              "Character %d is cut off at the %s edge of the frame (%s). If it is not on purpose (walking in/out, a close-up) move the camera back or the character inward.") % (
                    k + 1, "/".join(ten[c] for c in xau), ", ".join("%s %.0f%%" % (ten[c], cat[c] * 100) for c in xau))}))
            sp = r.get("hop_phude")
            if sp:
                than = [bx[0], bx[1], bx[2], bx[1] + (1.0 - CHAN_BO) * (bx[3] - bx[1])]    # đầu + thân + tay: phụ đề che chân thì không tính (cảnh toàn thường đặt phụ đề ngang chân)
                ov = _giao(than, sp) / _dien_tich(than)
                hd = ((r.get("hop_dau_chat") or r.get("hop_dau") or [None] * (k + 1)))[k]
                ovh = (_giao(hd, sp) / _dien_tich(hd)) if hd else 0.0
                if mau:
                    mau[-1].setdefault("phu_de_de", []).append({"than": round(ov, 3), "dau": round(ovh, 3)})
                if ov > DE_THAN or ovh > DE_DAU:
                    n_de += 1
                    loi.append({"giay": t, "loai": "phu_de_de_nhan_vat", "noi_dung": _("Phụ đề phủ %.0f%% thân và %.0f%% đầu nhân vật %d (cho phép tới %.0f%% và %.0f%%). Đổi vị trí đứng/máy quay hoặc rút ngắn cụm chữ.",
                                                                                    "The subtitle covers %.0f%% of the body and %.0f%% of the head of character %d (allowed up to %.0f%% and %.0f%%). Change where it stands or the camera, or shorten the phrase.") % (
                        ov * 100, ovh * 100, k + 1, DE_THAN * 100, DE_DAU * 100)})
        if t <= 3.0 and mat is not None:
            n_mat += 1
            n_ok += 1 if mat >= 0.5 else 0
    # nhân vật đi vào/ra khung chỉ bị cắt thoáng qua; cắt thật thì kéo dài: giữ nhóm mốc liền nhau của cùng một nhân vật kéo dài từ CAT_KEO_DAI giây trở lên
    nhom = {}
    for k, nm, tg, e in cat_ung:
        g = nhom.setdefault(k, [])
        if g and nm - g[-1][-1][0] == 1:
            g[-1].append((nm, tg, e))
        else:
            g.append([(nm, tg, e)])
    for k, gs in nhom.items():
        for g in gs:
            if g[-1][1] - g[0][1] >= CAT_KEO_DAI:
                for nm, tg, e in g:
                    n_cat += 1
                    loi.append(e)
    loi.sort(key=lambda e: e["giay"])
    if n_mat and n_ok < max(1, int(0.5 * n_mat + 0.5)):
        loi.append({"giay": 0, "loai": "mat_khong_huong_may", "noi_dung": _("Chỉ %d/%d mốc trong 3 giây đầu có mặt nhân vật hướng về máy (cần nhìn thấy mặt để giữ người xem).", "Only %d/%d samples in the first 3 s show the character facing the camera (the face must be visible to keep viewers).") % (n_ok, n_mat)})
    kq = {"mat_huong_may_3s": "%d/%d" % (n_ok, n_mat), "so_moc_cat_mep": n_cat, "so_moc_phu_de_de": n_de, "loi": loi, "mau": mau}
    print("  " + _("Soát 3D: mặt hướng máy 3 giây đầu %d/%d mốc; %d lỗi (cháy sáng/khung trống/nhân vật cắt mép: %d mốc/phụ đề đè nhân vật: %d mốc).",
                   "3D check: face toward camera in first 3 s %d/%d samples; %d issue(s) (blown out / blank / character cut at the edge: %d samples / subtitle over the character: %d samples).") % (n_ok, n_mat, len(loi), n_cat, n_de))
    for e in loi[:6]:
        print("    - %ss %s: %s" % (e["giay"], e["loai"], e["noi_dung"]))
    return kq
