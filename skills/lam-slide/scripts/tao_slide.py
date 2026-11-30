# -*- coding: utf-8 -*-
"""Tạo bộ slide .pptx từ dàn ý viết bằng Markdown đơn giản.

  python scripts/tao_slide.py --dan-y dan-y.md --ra ket-qua/bai-trinh-bay.pptx
  python scripts/tao_slide.py --dan-y dan-y.md --mau mau.pptx --ra ket-qua/bai-trinh-bay.pptx

Cú pháp dàn ý (mỗi slide cách nhau bằng một dòng chỉ có ---):
  # Tiêu đề slide            (slide đầu tiên là slide tựa đề)
  ## Phụ đề                  (chỉ dùng ở slide tựa đề)
  - ý chính                  (gạch đầu dòng; thụt 2 ký tự để làm ý con)
  @cot                       (dòng này tách slide thành hai cột)
  | A | B |                  (bảng: mỗi dòng một hàng, dòng đầu là tiêu đề cột)
  ![](hinh.png)              (chèn ảnh, đường dẫn tính từ file dàn ý)
  > ghi chú người nói        (đưa vào Notes, mỗi slide nên có)
  @ket                       (slide kết thúc: tựa đề + lời cảm ơn)
  @chuong                    (slide đề mục phân chương)
"""
import argparse
import copy
import math
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

FONT = "Calibri"
NAVY = RGBColor(0x1F, 0x38, 0x64)
TEAL = RGBColor(0x2E, 0x75, 0xB6)
XAM = RGBColor(0x33, 0x33, 0x33)
SANG = RGBColor(0xDD, 0xE6, 0xF3)
TRANG = RGBColor(0xFF, 0xFF, 0xFF)

TOI_DA_Y = 7           # số gạch đầu dòng tối đa mỗi slide (kể cả ý con)
TOI_DA_TU = 80         # số từ tối đa mỗi slide (tiêu đề + nội dung)
TOI_DA_TU_Y = 28       # số từ tối đa mỗi gạch
TOI_DA_HANG = 8
TOI_DA_COT = 6


def loi(msg):
    print("LỖI: " + msg)
    sys.exit(2)


# ------------------------------------------------------------------ ước lượng chữ có vừa khung không
def so_dong(text, co_chu, rong_inch, dam=False):
    he_so = 0.54 if dam else 0.50
    ky_tu_moi_dong = max(4, int((rong_inch * 72.0) / (co_chu * he_so)))
    n = 0
    for dong in str(text).split("\n"):
        tu = dong.split()
        if not tu:
            n += 1
            continue
        cur = 0
        d = 1
        for t in tu:
            L = len(t)
            if cur == 0:
                cur = L
            elif cur + 1 + L <= ky_tu_moi_dong:
                cur += 1 + L
            else:
                d += 1
                cur = L
            while cur > ky_tu_moi_dong:  # từ dài hơn một dòng
                d += 1
                cur -= ky_tu_moi_dong
        n += d
    return n


def chieu_cao_uoc(paras, co_chu, rong_inch, dam=False):
    """paras: list (muc, text). Trả về chiều cao ước lượng (inch)."""
    tong = 0.0
    for muc, t in paras:
        r = rong_inch - 0.42 * (muc + 1)
        sz = co_chu if muc == 0 else max(co_chu - 2, 12)
        tong += so_dong(t, sz, max(r, 1.0), dam) * sz * 1.2 + (10 if muc == 0 else 4)
    return tong / 72.0


# ------------------------------------------------------------------ đọc dàn ý
def doc_dan_y(path):
    if not os.path.exists(path):
        loi(f"Không thấy file dàn ý {path}")
    text = open(path, "r", encoding="utf-8-sig").read()
    khoi = re.split(r"^\s*---+\s*$", text, flags=re.M)
    slides = []
    for b in khoi:
        dong = [l.rstrip() for l in b.strip("\n").split("\n")]
        if not any(l.strip() for l in dong):
            continue
        s = {"tieu_de": None, "phu_de": None, "cot": [[]], "bang": [], "ghi_chu": [], "hinh": None, "loai": None}
        for l in dong:
            t = l.strip()
            if not t:
                continue
            if t.startswith("## "):
                s["phu_de"] = t[3:].strip()
            elif t.startswith("# "):
                s["tieu_de"] = t[2:].strip()
            elif t.startswith(">"):
                s["ghi_chu"].append(t.lstrip(">").strip())
            elif t.startswith("@"):
                tag = t[1:].strip().lower()
                if tag == "cot":
                    s["cot"].append([])
                elif tag in ("tieu-de", "ket", "chuong"):
                    s["loai"] = tag
                else:
                    loi(f"Thẻ không hợp lệ: {t} (chỉ dùng @cot, @ket, @chuong, @tieu-de)")
            elif t.startswith("|"):
                cells = [c.strip() for c in t.strip().strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    continue
                s["bang"].append(cells)
            elif re.match(r"!\[[^\]]*\]\(([^)]+)\)", t):
                s["hinh"] = re.match(r"!\[[^\]]*\]\(([^)]+)\)", t).group(1).strip()
            elif re.match(r"^\s*[-*•]\s+", l):
                thut = len(l) - len(l.lstrip())
                muc = 1 if thut >= 2 else 0
                s["cot"][-1].append((muc, re.sub(r"^[-*•]\s+", "", t)))
            else:
                s["cot"][-1].append((0, t))
        slides.append(s)
    if not slides:
        loi("Dàn ý trống")
    return slides


def kieu_slide(s, i):
    if s["loai"]:
        return s["loai"]
    if i == 0:
        return "tieu-de"
    if s["bang"]:
        return "bang"
    if s["hinh"]:
        return "hinh"
    if len(s["cot"]) > 1:
        return "hai-cot"
    if any(s["cot"]):
        return "noi-dung"
    loi(f"Slide {i + 1} ('{s['tieu_de']}') không có nội dung. Thêm gạch đầu dòng, bảng, ảnh, hoặc đánh dấu @chuong.")


def dem_tu(s):
    return len(re.findall(r"\w+", " ".join([s["tieu_de"] or ""] + [t for c in s["cot"] for _, t in c]
                                           + [" ".join(r) for r in s["bang"]])))


def soat_dan_y(slides, cho_phep_thieu_ghi_chu):
    loi_ds = []
    for i, s in enumerate(slides):
        n = i + 1
        if not s["tieu_de"]:
            loi_ds.append(f"Slide {n} thiếu tiêu đề (dòng bắt đầu bằng '# ')")
            continue
        k = kieu_slide(s, i)
        s["kieu"] = k
        if k in ("tieu-de", "ket", "chuong"):
            continue
        tong_y = sum(len(c) for c in s["cot"])
        if tong_y > TOI_DA_Y * (2 if k == "hai-cot" else 1):
            loi_ds.append(f"Slide {n} '{s['tieu_de']}' có {tong_y} gạch đầu dòng (tối đa {TOI_DA_Y}). Tách làm hai slide, mỗi slide một ý.")
        if dem_tu(s) > TOI_DA_TU:
            loi_ds.append(f"Slide {n} '{s['tieu_de']}' có {dem_tu(s)} từ (tối đa {TOI_DA_TU}). Rút gọn hoặc tách slide.")
        for c in s["cot"]:
            for _, t in c:
                if len(t.split()) > TOI_DA_TU_Y:
                    loi_ds.append(f"Slide {n}: một gạch dài {len(t.split())} từ (tối đa {TOI_DA_TU_Y}): '{t[:40]}...'")
        if len(s["tieu_de"].split()) > 14:
            loi_ds.append(f"Slide {n}: tiêu đề quá dài (tối đa 14 từ)")
        if s["bang"]:
            if len(s["bang"]) - 1 > TOI_DA_HANG:
                loi_ds.append(f"Slide {n}: bảng có {len(s['bang']) - 1} hàng (tối đa {TOI_DA_HANG}). Tách bảng.")
            if max(len(r) for r in s["bang"]) > TOI_DA_COT:
                loi_ds.append(f"Slide {n}: bảng có quá {TOI_DA_COT} cột")
            if len(set(len(r) for r in s["bang"])) > 1:
                loi_ds.append(f"Slide {n}: các hàng của bảng có số ô khác nhau")
        if not s["ghi_chu"] and not cho_phep_thieu_ghi_chu:
            loi_ds.append(f"Slide {n} '{s['tieu_de']}' chưa có ghi chú người nói (dòng bắt đầu bằng '> ')")
    for s in slides:
        s.setdefault("kieu", None)
    if slides[0]["tieu_de"] and not slides[0].get("kieu"):
        slides[0]["kieu"] = "tieu-de"
    if loi_ds:
        print("Dàn ý chưa đạt, sửa các chỗ sau rồi chạy lại:")
        for l in loi_ds:
            print(" - " + l)
        sys.exit(2)


# ------------------------------------------------------------------ định dạng chữ
FONT_DUNG = [FONT]
MAC_DINH = "__mac_dinh__"


def them_run(p, text, co_chu=None, mau=None, dam=None, ten=MAC_DINH):
    if ten == MAC_DINH:
        ten = FONT_DUNG[0]
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    for part in parts:
        if not part:
            continue
        bold = dam
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            part = part[2:-2]
            bold = True
        r = p.add_run()
        r.text = part
        if ten:
            r.font.name = ten
        if co_chu:
            r.font.size = Pt(co_chu)
        if mau is not None:
            r.font.color.rgb = mau
        if bold is not None:
            r.font.bold = bold


def viet_doan(tf, paras, co_chu=None, mau=None, dam=None, ten=MAC_DINH, can=None, gian=False):
    tf.clear()
    tf.word_wrap = True
    for i, (muc, text) in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = muc
        if gian:
            p.space_after = Pt(10 if muc == 0 else 4)
        if can is not None:
            p.alignment = can
        sz = co_chu if (co_chu is None or muc == 0) else max(co_chu - 2, 12)
        them_run(p, text, sz, mau, dam, ten)


def tat_tu_dong_co(tf):
    bp = tf._txBody.find("{http://schemas.openxmlformats.org/drawingml/2006/main}bodyPr")
    if bp is not None:
        for ch in list(bp):
            if ch.tag.endswith("}normAutofit") or ch.tag.endswith("}spAutoFit") or ch.tag.endswith("}noAutofit"):
                bp.remove(ch)


def lay_co_ke_thua(shape):
    """Cỡ chữ cấp 1 (pt) mà khung kế thừa từ layout rồi master."""
    ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    ps = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    la_tieu = False
    try:
        la_tieu = "TITLE" in str(shape.placeholder_format.type)
    except Exception:
        pass
    cur = shape
    for _ in range(4):
        if cur is None:
            break
        for d in cur._element.iter(ns + "lvl1pPr"):
            dr = d.find(ns + "defRPr")
            if dr is not None and dr.get("sz"):
                return int(dr.get("sz")) / 100.0
        cur = getattr(cur, "_base_placeholder", None)
    try:
        master = shape.part.slide_layout.slide_master
        ts = master._element.find(".//" + ps + ("titleStyle" if la_tieu else "bodyStyle"))
        d = ts.find(ns + "lvl1pPr/" + ns + "defRPr")
        if d is not None and d.get("sz"):
            return int(d.get("sz")) / 100.0
    except Exception:
        pass
    return 32.0 if la_tieu else 24.0


# ------------------------------------------------------------------ chọn layout
def loai_ph(layout):
    from pptx.enum.shapes import PP_PLACEHOLDER as PH
    t = {"tieu": None, "phu": None, "than": []}
    for ph in layout.placeholders:
        ty = ph.placeholder_format.type
        if ty in (PH.TITLE, PH.CENTER_TITLE):
            t["tieu"] = ph
        elif ty == PH.SUBTITLE:
            t["phu"] = ph
        elif ty in (PH.BODY, PH.OBJECT):
            t["than"].append(ph)
    return t


def chon_layouts(prs):
    ds = [(l, loai_ph(l)) for l in prs.slide_layouts]
    ten = lambda l: (l.name or "").lower()  # noqa: E731
    kq = {}
    # tựa đề: có tiêu đề + phụ đề
    c = [l for l, t in ds if t["tieu"] is not None and t["phu"] is not None and not t["than"]]
    kq["tieu-de"] = c[0] if c else None
    # nội dung: tiêu đề + đúng 1 thân
    c = [l for l, t in ds if t["tieu"] is not None and len(t["than"]) == 1 and t["phu"] is None]
    pref = [l for l in c if "content" in ten(l) or "nội dung" in ten(l)]
    kq["noi-dung"] = (pref or c or [None])[0]
    c = [l for l, t in ds if t["tieu"] is not None and len(t["than"]) == 2 and t["phu"] is None]
    pref = [l for l in c if "two" in ten(l) or "hai" in ten(l)]
    kq["hai-cot"] = (pref or c or [None])[0]
    c = [l for l, t in ds if t["tieu"] is not None and not t["than"] and t["phu"] is None]
    pref = [l for l in c if "only" in ten(l) or "chỉ" in ten(l)]
    kq["chi-tieu-de"] = (pref or c or [None])[0]
    if kq["noi-dung"] is None:
        c = [l for l, t in ds if t["tieu"] is not None and len(t["than"]) >= 1]
        kq["noi-dung"] = c[0] if c else None
    if kq["noi-dung"] is None:
        loi("File mẫu .pptx không có layout nào có tiêu đề và khung nội dung. Hãy dùng file mẫu khác hoặc bỏ --mau.")
    if kq["tieu-de"] is None:
        c = [l for l, t in ds if t["tieu"] is not None and (t["phu"] is not None or len(t["than"]) <= 1)]
        kq["tieu-de"] = prs.slide_layouts[0]
    if kq["hai-cot"] is None:
        kq["hai-cot"] = kq["chi-tieu-de"] or kq["noi-dung"]
        kq["hai-cot-tu-ve"] = True
    if kq["chi-tieu-de"] is None:
        kq["chi-tieu-de"] = kq["noi-dung"]
    return kq


def xoa_ph_rong(slide):
    for ph in list(slide.placeholders):
        if ph.has_text_frame and not ph.text_frame.text.strip():
            ph._element.getparent().remove(ph._element)
        elif not ph.has_text_frame:
            # khung ảnh/bảng/biểu đồ trống
            ph._element.getparent().remove(ph._element)


# ------------------------------------------------------------------ dựng slide
def chon_co(paras, rong, cao, thu=(32, 30, 28, 26, 24, 22, 20, 18), toi_thieu=18):
    for sz in thu:
        if sz < toi_thieu:
            break
        if chieu_cao_uoc(paras, sz, rong) <= cao:
            return sz
    return None


def dat_vi_tri(shape, l, t, w, h):
    shape.left, shape.top, shape.width, shape.height = Inches(l), Inches(t), Inches(w), Inches(h)


def them_hinh_chu_nhat(slide, l, t, w, h, mau):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = mau
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def dat_nen(slide, mau):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = mau


def them_bang(slide, s, tu_ve, vung):
    l, t, w, h = vung
    hang = s["bang"]
    nc = len(hang[0])
    nr = len(hang)
    co = 24 if nr <= 5 else (22 if nr <= 6 else 20)
    # độ rộng cột theo độ dài chữ
    dl = [max(len(r[j]) for r in hang) for j in range(nc)]
    dl = [min(max(x, 6), 40) for x in dl]
    tong = float(sum(dl))
    rong_cot = [w * x / tong for x in dl]
    # chiều cao hàng ước lượng
    cao_hang = []
    for r in hang:
        m = max(so_dong(r[j], co, rong_cot[j] - 0.2, r is hang[0]) for j in range(nc))
        cao_hang.append(m * co * 1.2 / 72.0 + 0.2)
    if sum(cao_hang) > h:
        loi(f"Bảng ở slide '{s['tieu_de']}' quá dài để vừa slide. Rút bớt chữ trong ô hoặc tách bảng.")
    gf = slide.shapes.add_table(nr, nc, Inches(l), Inches(t), Inches(w), Inches(sum(cao_hang)))
    tb = gf.table
    for j in range(nc):
        tb.columns[j].width = Inches(rong_cot[j])
    for i, r in enumerate(hang):
        tb.rows[i].height = Inches(cao_hang[i])
        for j, v in enumerate(r):
            c = tb.cell(i, j)
            c.text = ""
            p = c.text_frame.paragraphs[0]
            c.text_frame.word_wrap = True
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            if i == 0:
                them_run(p, v, co, TRANG if tu_ve else None, True)
                if tu_ve:
                    c.fill.solid()
                    c.fill.fore_color.rgb = NAVY
                p.alignment = PP_ALIGN.CENTER
            else:
                them_run(p, v, co, XAM if tu_ve else None, None)
                if tu_ve:
                    c.fill.solid()
                    c.fill.fore_color.rgb = TRANG if i % 2 else RGBColor(0xF2, 0xF5, 0xFA)
                if re.fullmatch(r"[\s\-+]?[\d.,]+\s*(%|đ|đồng)?", v.strip()) and any(ch.isdigit() for ch in v):
                    p.alignment = PP_ALIGN.RIGHT
    return gf


def them_anh(slide, s, thu_muc, vung):
    p = os.path.join(thu_muc, s["hinh"])
    if not os.path.exists(p):
        loi(f"Slide '{s['tieu_de']}': không thấy ảnh {s['hinh']} (tính từ thư mục chứa file dàn ý)")
    from PIL import Image
    with Image.open(p) as im:
        iw, ih = im.size
    l, t, w, h = vung
    tl = min(w / iw, h / ih)
    ww, hh = iw * tl, ih * tl
    pic = slide.shapes.add_picture(p, Inches(l + (w - ww) / 2), Inches(t + (h - hh) / 2), Inches(ww), Inches(hh))
    return pic


def dung(slides, mau_path, thu_muc_dan_y, giu_slide_mau):
    tu_ve = mau_path is None
    FONT_DUNG[0] = FONT if tu_ve else None
    prs = Presentation(mau_path) if mau_path else Presentation()
    if tu_ve:
        k = 13.333 / 10.0
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        cu = []
        for nguon in [prs.slide_master] + list(prs.slide_layouts):
            for sh in nguon.shapes:
                try:
                    cu.append((sh, sh.left, sh.top, sh.width, sh.height))
                except Exception:
                    pass
        for sh, l, t, w, h in cu:  # co giãn cả 4 giá trị cùng lúc (đọc hết trước khi sửa)
            sh.left, sh.top, sh.width, sh.height = int(l * k), t, int(w * k), h
    elif not giu_slide_mau:
        ids = prs.slides._sldIdLst
        for sid in list(ids):
            prs.part.drop_rel(sid.rId)
            ids.remove(sid)
    L = chon_layouts(prs)
    SW = prs.slide_width / 914400.0
    SH = prs.slide_height / 914400.0
    thong_bao = []
    for i, s in enumerate(slides):
        k = s["kieu"]
        if k in ("tieu-de", "ket", "chuong"):
            lay = L["tieu-de"]
        elif k == "hai-cot":
            lay = L["hai-cot"]
        elif k in ("bang", "hinh"):
            lay = L["chi-tieu-de"]
        else:
            lay = L["noi-dung"]
        sl = prs.slides.add_slide(lay)
        tieu = sl.shapes.title
        if tieu is None:
            loi(f"Layout '{lay.name}' của mẫu không có khung tiêu đề")
        than = [ph for ph in sl.placeholders if ph.placeholder_format.type is not None
                and ph is not tieu and ph.has_text_frame and ph.placeholder_format.idx != 0]
        phu = None
        for ph in list(than):
            if ph.placeholder_format.type is not None and "SUBTITLE" in str(ph.placeholder_format.type):
                phu = ph
                than.remove(ph)
        # ---- vùng nội dung
        if tu_ve:
            if k in ("tieu-de", "ket", "chuong"):
                dat_nen(sl, NAVY)
                dat_vi_tri(tieu, 0.9, 2.2, SW - 1.8, 1.7)
                tieu.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
                tf = tieu.text_frame
                tf.word_wrap = True
                tat_tu_dong_co(tf)
                for sz in (44, 40, 36, 32, 28):
                    if chieu_cao_uoc([(0, s["tieu_de"])], sz, SW - 1.8, True) <= 1.7:
                        break
                viet_doan(tf, [(0, s["tieu_de"])], sz, TRANG, True, can=PP_ALIGN.LEFT)
                them_hinh_chu_nhat(sl, 0.9, 1.95, 1.2, 0.08, RGBColor(0xF4, 0xB1, 0x83))
                phu_text = s["phu_de"] or (" · ".join(t for _, t in s["cot"][0]) if k == "ket" else "")
                if phu is not None:
                    if phu_text:
                        dat_vi_tri(phu, 0.9, 4.1, SW - 1.8, 1.4)
                        tat_tu_dong_co(phu.text_frame)
                        viet_doan(phu.text_frame, [(0, phu_text)], 26, SANG, False, can=PP_ALIGN.LEFT)
                        phu.text_frame.vertical_anchor = MSO_ANCHOR.TOP
                    else:
                        phu._element.getparent().remove(phu._element)
            else:
                dat_vi_tri(tieu, 0.7, 0.4, SW - 1.4, 1.05)
                tf = tieu.text_frame
                tat_tu_dong_co(tf)
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                for sz in (34, 32, 30, 28, 26, 24):
                    if chieu_cao_uoc([(0, s["tieu_de"])], sz, SW - 1.4, True) <= 1.05:
                        break
                else:
                    sz = 24
                viet_doan(tf, [(0, s["tieu_de"])], sz, NAVY, True, can=PP_ALIGN.LEFT)
                them_hinh_chu_nhat(sl, 0.7, 1.5, SW - 1.4, 0.04, TEAL)
                them_hinh_chu_nhat(sl, 0.0, 0.5, 0.28, 0.85, TEAL)
        else:
            if tieu is not None:
                tieu.text_frame.text = s["tieu_de"]
                tf = tieu.text_frame
                ck = lay_co_ke_thua(tieu)
                # nếu quá dài so với khung thì giảm cỡ
                w_in = tieu.width / 914400.0
                h_in = tieu.height / 914400.0
                if chieu_cao_uoc([(0, s["tieu_de"])], ck, w_in, True) > h_in * 1.05:
                    for sz in (36, 32, 28, 26, 24, 20):
                        if sz < ck and chieu_cao_uoc([(0, s["tieu_de"])], sz, w_in, True) <= h_in:
                            for p in tf.paragraphs:
                                for r in p.runs:
                                    r.font.size = Pt(sz)
                            break
            if k in ("tieu-de", "ket", "chuong") and phu is not None:
                phu_text = s["phu_de"] or (" · ".join(t for _, t in s["cot"][0]) if k == "ket" else "")
                if phu_text:
                    phu.text_frame.text = phu_text
                else:
                    phu._element.getparent().remove(phu._element)
        # ---- thân
        if k in ("noi-dung",):
            paras = s["cot"][0]
            if than:
                b = than[0]
                if tu_ve:
                    vung = (0.7, 1.8, SW - 1.4, 5.0)
                    dat_vi_tri(b, *vung)
                    tat_tu_dong_co(b.text_frame)
                    sz = chon_co(paras, vung[2], vung[3])
                    if not sz:
                        loi(f"Slide {i + 1} '{s['tieu_de']}' quá nhiều chữ để vừa khung ở cỡ chữ tối thiểu 18. Rút gọn hoặc tách slide.")
                    viet_doan(b.text_frame, paras, sz, XAM, gian=True)
                    b.text_frame.vertical_anchor = MSO_ANCHOR.TOP
                else:
                    viet_doan(b.text_frame, paras)
                    w_in, h_in = b.width / 914400.0, b.height / 914400.0
                    ck = lay_co_ke_thua(b)
                    if chieu_cao_uoc(paras, ck, w_in) > h_in * 1.0:
                        sz = chon_co(paras, w_in, h_in, thu=(int(ck) - 2, int(ck) - 4, int(ck) - 6, 20, 18, 16), toi_thieu=16)
                        if not sz:
                            loi(f"Slide {i + 1} '{s['tieu_de']}' quá nhiều chữ so với khung của file mẫu. Rút gọn hoặc tách slide.")
                        viet_doan(b.text_frame, paras, sz)
        elif k == "hai-cot":
            cols = s["cot"][:2]
            if len(cols) < 2:
                cols.append([])
            khung = than[:2]
            if len(khung) == 2 and not L.get("hai-cot-tu-ve"):
                vungs = [(b.left / 914400.0, b.top / 914400.0, b.width / 914400.0, b.height / 914400.0) for b in khung]
                if tu_ve:
                    vungs = [(0.7, 1.8, (SW - 2.1) / 2, 5.0), (0.7 + (SW - 2.1) / 2 + 0.7, 1.8, (SW - 2.1) / 2, 5.0)]
                for b, c, v in zip(khung, cols, vungs):
                    if tu_ve:
                        dat_vi_tri(b, *v)
                        tat_tu_dong_co(b.text_frame)
                    sz = chon_co(c, v[2], v[3], thu=(30, 28, 26, 24, 22, 20, 18)) if tu_ve else None
                    if tu_ve and not sz:
                        loi(f"Slide {i + 1} '{s['tieu_de']}' quá nhiều chữ trong một cột. Rút gọn hoặc tách slide.")
                    viet_doan(b.text_frame, c, sz, XAM if tu_ve else None, gian=tu_ve)
                    if not tu_ve:
                        ck = lay_co_ke_thua(b)
                        if chieu_cao_uoc(c, ck, v[2]) > v[3]:
                            sz = chon_co(c, v[2], v[3], thu=(int(ck) - 2, int(ck) - 4, 20, 18, 16), toi_thieu=16)
                            if not sz:
                                loi(f"Slide {i + 1}: cột quá nhiều chữ so với khung của file mẫu")
                            viet_doan(b.text_frame, c, sz)
            else:
                # mẫu không có layout hai cột: tự đặt hai khung chữ
                x0 = 0.7
                wcol = (SW - 2.1) / 2
                for j, c in enumerate(cols):
                    tb = sl.shapes.add_textbox(Inches(x0 + j * (wcol + 0.7)), Inches(1.8), Inches(wcol), Inches(5.0))
                    sz = chon_co(c, wcol, 5.0, thu=(24, 22, 20, 18))
                    if not sz:
                        loi(f"Slide {i + 1}: một cột quá nhiều chữ")
                    paras = [(m, "• " + t if m == 0 else "– " + t) for m, t in c]
                    viet_doan(tb.text_frame, paras, sz, XAM if tu_ve else None)
        elif k == "bang":
            vung = (0.7, 1.8, SW - 1.4, SH - 2.7)
            them_bang(sl, s, tu_ve, vung)
        elif k == "hinh":
            vung = (0.7, 1.8, SW - 1.4, SH - 2.7)
            them_anh(sl, s, thu_muc_dan_y, vung)
        # slide có thêm chữ cạnh bảng/ảnh: thêm dưới tiêu đề
        if k in ("bang", "hinh") and any(s["cot"]):
            pass
        xoa_ph_rong(sl)
        if s["ghi_chu"]:
            sl.notes_slide.notes_text_frame.text = "\n".join(s["ghi_chu"])
    return prs, thong_bao


def ra_an_toan(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 2
    while os.path.exists(f"{base}_{i}{ext}"):
        i += 1
    return f"{base}_{i}{ext}"


def main():
    ap = argparse.ArgumentParser(description="Tạo slide .pptx từ dàn ý Markdown")
    ap.add_argument("--dan-y", required=True)
    ap.add_argument("--ra", default="ket-qua/bai-trinh-bay.pptx")
    ap.add_argument("--mau", help="file .pptx mẫu của người dùng (dùng layout và placeholder của mẫu)")
    ap.add_argument("--giu-slide-mau", action="store_true", help="giữ các slide có sẵn trong file mẫu")
    ap.add_argument("--cho-phep-thieu-ghi-chu", action="store_true")
    a = ap.parse_args()
    slides = doc_dan_y(a.dan_y)
    soat_dan_y(slides, a.cho_phep_thieu_ghi_chu)
    if a.mau and not os.path.exists(a.mau):
        loi(f"Không thấy file mẫu {a.mau}")
    prs, _ = dung(slides, a.mau, os.path.dirname(os.path.abspath(a.dan_y)), a.giu_slide_mau)
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    out = ra_an_toan(a.ra)
    prs.core_properties.last_modified_by = ""
    if not a.mau:
        prs.core_properties.author = ""
    prs.save(out)
    print(f"Đã tạo {len(slides)} slide ({'theo file mẫu' if a.mau else 'mẫu dựng sẵn'}).")
    print("FILE RA:", out)
    print("Việc tiếp theo: chạy scripts/kiem_tra.py trên file này, chưa được báo xong khi chưa chạy.")


if __name__ == "__main__":
    main()
