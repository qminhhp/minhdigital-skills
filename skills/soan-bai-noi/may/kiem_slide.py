# -*- coding: utf-8 -*-
"""Máy kiểm slide ảnh (P1):
  - đủ số ảnh: mỗi slide trong kịch bản có đúng một ảnh PNG
  - đúng kích thước 1920x1080
  - chữ không tràn: đo lại bằng Pillow (phông + cỡ ghi trong bo-cuc.json) và đo điểm ảnh thật ở slide nền trơn
  - mọi slide được bật trong lời dẫn ({s:khoá}) đều có ảnh
  - cảnh báo: slide quá 7 từ, tệp slide cũ còn sót

  python3 kiem_slide.py bai-noi/noidung.py bai-noi/slide
Mã thoát: 0 đạt, 2 có lỗi."""
import sys
sys.dont_write_bytecode = True
import json
import re
from pathlib import Path

import ban_mo_rong as bp


def kiem(noidung, thu_muc):
    """Trả về (lỗi, cảnh báo, đạt) là ba danh sách chuỗi."""
    from PIL import Image, ImageChops, ImageDraw, ImageFont
    loi, cb, ok = [], [], []
    m = bp.nap(noidung)
    d = Path(thu_muc)
    ds = bp.danh_sach_slide(m)
    if not (d / "bo-cuc.json").exists():
        return ["Thiếu bo-cuc.json trong %s. Tạo slide trước: %s" % (d, bp.lenh_python("tao_slide_anh.py", Path(noidung)))], cb, ok
    bc = json.loads((d / "bo-cuc.json").read_text(encoding="utf-8-sig"))
    theo_khoa = {x["khoa"]: x for x in bc["slide"]}
    mong = [("%02d-%s.png" % (x["stt"], bp.ten_an_toan(x["khoa"]))) for x in ds]

    # 1. đủ số ảnh
    thieu = [t for t in mong if not (d / t).exists()]
    if thieu:
        loi.append("Thiếu %d ảnh: %s" % (len(thieu), ", ".join(thieu[:8])))
    else:
        ok.append("Đủ ảnh: %d slide trong kịch bản, %d ảnh." % (len(ds), len(mong)))
    khoa_trung = len(ds) - len({x["khoa"] for x in ds})
    if khoa_trung:
        loi.append("Có %d khoá slide bị trùng trong kịch bản." % khoa_trung)
    thua = sorted(p.name for p in d.glob("*.png") if re.match(r"^\d{2,3}-", p.name) and p.name not in set(mong))
    if thua:
        cb.append("Có %d ảnh cũ không còn trong kịch bản (có thể xoá): %s" % (len(thua), ", ".join(thua[:6])))

    # 2. kích thước
    sai_kt = []
    for t in mong:
        p = d / t
        if p.exists():
            with Image.open(p) as im:
                if im.size != (bp.W, bp.H):
                    sai_kt.append("%s %dx%d" % (t, im.size[0], im.size[1]))
    if sai_kt:
        loi.append("Sai kích thước (cần %dx%d): %s" % (bp.W, bp.H, "; ".join(sai_kt[:6])))
    elif not thieu:
        ok.append("Mọi ảnh đúng %dx%d." % (bp.W, bp.H))

    # 3. chữ không tràn
    x0, y0, x1, y1 = bc.get("le_an_toan", list(bp.LE_AN_TOAN))
    tran = []
    lech = []
    for x in ds:
        b = theo_khoa.get(x["khoa"])
        t = "%02d-%s.png" % (x["stt"], bp.ten_an_toan(x["khoa"]))
        if b is None or not (d / t).exists():
            continue
        # 3a. đo lại bằng Pillow
        try:
            f = ImageFont.truetype(bc["font"], b["co_chu"])
        except Exception:
            f = None
            cb.append("Không mở lại được phông %s để đo lại slide %s." % (bc.get("font"), x["khoa"]))
        if f is not None:
            tmp = ImageDraw.Draw(Image.new("RGB", (8, 8)))
            n = len(b["dong"])
            ux0 = uy0 = 10 ** 6
            ux1 = uy1 = -10 ** 6
            cx = (bp.HOP_CHU[0] + bp.HOP_CHU[2]) / 2
            cy = (bp.HOP_CHU[1] + bp.HOP_CHU[3]) / 2
            for i, dong in enumerate(b["dong"]):
                yc = cy + (i - (n - 1) / 2) * b["cao_dong"]
                kw = dict(font=f, anchor="mm")
                if b.get("stroke"):
                    kw.update(stroke_width=b["stroke"])
                bb = tmp.textbbox((cx, yc), dong, **kw)
                ux0, uy0, ux1, uy1 = min(ux0, bb[0]), min(uy0, bb[1]), max(ux1, bb[2]), max(uy1, bb[3])
            if n and (ux0 < x0 or uy0 < y0 or ux1 > x1 or uy1 > y1):
                tran.append("%s (chữ %d..%d x %d..%d, vùng an toàn %d..%d x %d..%d)" % (x["khoa"], ux0, ux1, uy0, uy1, x0, x1, y0, y1))
        # 3b. đo điểm ảnh thật ở slide nền trơn
        nen = b.get("nen_rgb")
        if nen and b["dong"]:
            with Image.open(d / t) as im:
                im = im.convert("RGB")
                diff = ImageChops.difference(im, Image.new("RGB", im.size, tuple(nen))).convert("L").point(lambda v: 255 if v > 24 else 0)
                bb = diff.getbbox()
            if bb is None:
                loi.append("Slide %s không thấy chữ nào trên ảnh." % x["khoa"])
            else:
                if bb[0] < x0 or bb[1] < y0 or bb[2] > x1 or bb[3] > y1:
                    tran.append("%s (điểm ảnh chữ %d..%d x %d..%d vượt vùng an toàn)" % (x["khoa"], bb[0], bb[2], bb[1], bb[3]))
                dl = max(abs(bb[0] - b["bbox"][0]), abs(bb[1] - b["bbox"][1]), abs(bb[2] - b["bbox"][2]), abs(bb[3] - b["bbox"][3]))
                if dl > 24:   # khoảng cách lề chữ (side bearing) làm số đo rộng hơn mực thật vài điểm ảnh
                    lech.append("%s (lệch %dpx)" % (x["khoa"], dl))
        if not b.get("vua_hop", True):
            tran.append("%s (chữ chưa vừa hộp dù đã nhỏ hết cỡ)" % x["khoa"])
    if tran:
        loi.append("Chữ tràn khung ở %d slide: %s" % (len(tran), "; ".join(tran[:5])))
    else:
        ok.append("Chữ nằm trọn vùng an toàn ở cả %d slide (đo bằng Pillow và bằng điểm ảnh)." % len(ds))
    if lech:
        loi.append("Chữ vẽ ra lệch so với số đo: " + "; ".join(lech[:5]))

    # 3c. ngắt dòng: không dòng nào bắt đầu hoặc kết thúc bằng dấu ngăn; các dòng không quá lệch nhau
    dau_ngan = "·•|–—-+/→,"
    xau_dong = []
    lech_dong = []
    for x in ds:
        b = theo_khoa.get(x["khoa"])
        if not b:
            continue
        dong = [t.strip() for t in b.get("dong", [])]
        for t in dong:
            if t and (t[0] in dau_ngan or t[-1] in dau_ngan):
                xau_dong.append("%s (\"%s\")" % (x["khoa"], t))
        if len(dong) >= 2:
            ngan, dai_ = min(len(t) for t in dong), max(len(t) for t in dong)
            if ngan < 0.2 * dai_:
                lech_dong.append("%s (%s)" % (x["khoa"], " / ".join(dong)))
    if xau_dong:
        loi.append("Dòng bắt đầu hoặc kết thúc bằng dấu ngăn (· - – / | ,): " + "; ".join(xau_dong[:5]))
    else:
        ok.append("Ngắt dòng: không dòng nào bắt đầu hoặc kết thúc bằng dấu ngăn.")
    if lech_dong:
        cb.append("Các dòng chữ chênh nhau nhiều: " + "; ".join(lech_dong[:4]))
    # 3d. có dấu kết câu (. ? ! :) ở giữa chữ mà dòng lại ngắt ở chỗ khác: cảnh báo (chữ có thể ngắt xấu giữa cụm)
    ngat_giua = []
    for x in ds:
        b = theo_khoa.get(x["khoa"])
        if not b or len(b.get("dong", [])) < 2:
            continue
        tu = x["chu"].split()
        if not any(t[-1] in ".?!:…" for t in tu[:-1] if t):
            continue
        for k in range(len(b["dong"]) - 1):
            cuoi = b["dong"][k].split()
            if cuoi and cuoi[-1][-1] not in ".?!:…":
                ngat_giua.append("%s (%s)" % (x["khoa"], " / ".join(t.strip() for t in b["dong"])))
                break
    if ngat_giua:
        cb.append("Có dấu kết câu ở giữa nhưng dòng ngắt ở chỗ khác (nên sửa chữ slide): " + "; ".join(ngat_giua[:4]))

    # 4. slide bật trong lời dẫn đều có ảnh
    bat = set(bp.slide_duoc_bat(m))
    co_anh = {x["khoa"] for x in ds if (d / ("%02d-%s.png" % (x["stt"], bp.ten_an_toan(x["khoa"])))).exists()}
    chua = sorted(bat - co_anh)
    if chua:
        loi.append("Slide được bật trong lời dẫn nhưng không có ảnh: " + ", ".join(chua))
    else:
        ok.append("Mọi slide được bật trong lời dẫn (%d) đều có ảnh." % len(bat))

    # 5. cảnh báo
    dai = ["%s (%d từ)" % (x["khoa"], bp.so_tu(x["chu"])) for x in ds if bp.so_tu(x["chu"]) > bp.MAX_TU_SLIDE]
    if dai:
        cb.append("Chữ slide quá %d từ: %s" % (bp.MAX_TU_SLIDE, "; ".join(dai)))
    return loi, cb, ok


def in_ket_qua(loi, cb, ok):
    for t in ok:
        print("ĐẠT  ", t)
    for t in cb:
        print("XEM  ", t)
    for t in loi:
        print("SỬA  ", t)
    print("Kết quả kiểm slide: %s (%d lỗi, %d cảnh báo)" % ("CHƯA ĐẠT" if loi else "ĐẠT", len(loi), len(cb)))


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    try:
        loi, cb, ok = kiem(sys.argv[1], sys.argv[2])
    except ImportError:
        print("LỖI: thiếu Pillow. Cài vào đúng Python đang chạy: " + bp.lenh_pip("pillow"))
        sys.exit(3)
    except bp.LoiPro as e:
        print("LỖI:", e)
        sys.exit(1)
    in_ket_qua(loi, cb, ok)
    sys.exit(2 if loi else 0)


if __name__ == "__main__":
    main()
