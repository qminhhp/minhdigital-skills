# -*- coding: utf-8 -*-
"""Kiểm tra tất định file slide .pptx. Dòng cuối: 'KET QUA: DAT' hoặc 'KET QUA: KHONG DAT - lý do'.

  python scripts/kiem_tra.py ket-qua/bai-trinh-bay.pptx --dan-y dan-y.md
"""
import argparse
import os
import re
import sys
import zipfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pptx import Presentation  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE_TYPE  # noqa: E402

from tao_slide import chieu_cao_uoc, doc_dan_y, lay_co_ke_thua  # noqa: E402

LOI, CANH_BAO = [], []
FONT_TIENG_VIET = {"arial", "calibri", "cambria", "times new roman", "segoe ui", "tahoma", "verdana", "roboto",
                   "open sans", "be vietnam pro", "montserrat", "source sans pro", "noto sans", "georgia",
                   "trebuchet ms", "candara", "corbel", "aptos", "consolas", "calibri light", "arial narrow",
                   "century gothic", "garamond", "book antiqua", "palatino linotype", "lato", "carlito", "liberation sans",
                   "ibm plex sans", "segoe ui light", "segoe ui semibold", "franklin gothic book", "gill sans mt",
                   "tw cen mt", "bahnschrift", "sitka text", "cambria math", "constantia", "rockwell", "ubuntu"}


def dat(m):
    print("[ĐẠT] " + m)


def hong(m):
    print("[LỖI] " + m)
    LOI.append(m)


def cb(m):
    print("[CHÚ Ý] " + m)
    CANH_BAO.append(m)


def inch(x):
    return (x or 0) / 914400.0


def co_chu_thuc(shape):
    """Cỡ chữ đang dùng: lấy run lớn nhất có đặt cỡ, không thì cỡ kế thừa."""
    ds = []
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            if r.font.size:
                ds.append(r.font.size.pt)
    if ds:
        return max(ds)
    try:
        return lay_co_ke_thua(shape) if shape.is_placeholder else 18.0
    except Exception:
        return 18.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--dan-y", help="dàn ý .md đã dùng, để đối chiếu số slide và tiêu đề")
    ap.add_argument("--toi-da-tu", type=int, default=90, help="số từ tối đa mỗi slide (mặc định 90)")
    ap.add_argument("--khong-can-ghi-chu", action="store_true")
    a = ap.parse_args()
    print("Kiểm tra:", a.file)
    try:
        prs = Presentation(a.file)
    except Exception as e:  # noqa: BLE001
        hong(f"Không mở được file slide: {e}")
        print("KET QUA: KHONG DAT - không mở được file")
        sys.exit(1)
    SW, SH = inch(prs.slide_width), inch(prs.slide_height)
    n = len(prs.slides)
    print(f"Số slide: {n}, khổ {SW:.2f} x {SH:.2f} inch")
    if n == 0:
        hong("File không có slide nào")
    gan = 0
    thieu_ghi_chu = []
    for i, sl in enumerate(prs.slides, start=1):
        tu = 0
        ten = sl.shapes.title.text_frame.text.strip() if sl.shapes.title is not None and sl.shapes.title.has_text_frame else ""
        for sh in sl.shapes:
            nhan = f"Slide {i}" + (f" '{ten[:25]}'" if ten else "")
            # ---- khung trống
            if sh.is_placeholder:
                tyn = str(sh.placeholder_format.type)
                if any(k in tyn for k in ("SLIDE_NUMBER", "DATE", "FOOTER")):
                    continue
                if sh.has_text_frame:
                    if not sh.text_frame.text.strip():
                        hong(f"{nhan}: còn khung chữ trống ({tyn.split('.')[-1].split(' ')[0]})")
                elif not (hasattr(sh, "image") or getattr(sh, "has_table", False) or getattr(sh, "has_chart", False)):
                    hong(f"{nhan}: còn khung trống chưa điền ({tyn.split('.')[-1].split(' ')[0]})")
            # ---- nằm trong trang
            if sh.left is not None and sh.width is not None:
                if inch(sh.left) < -0.01 or inch(sh.top) < -0.01 or inch(sh.left + sh.width) > SW * 1.005 or inch(sh.top + sh.height) > SH * 1.005:
                    hong(f"{nhan}: '{sh.name}' nằm ra ngoài trang")
            # ---- chữ
            if sh.has_text_frame:
                txt = sh.text_frame.text
                if re.search(r"click to|nhấp để|bấm để|lorem|ipsum|\{\{|\bxxx\b|\btodo\b", txt, flags=re.I):
                    hong(f"{nhan}: còn chữ giữ chỗ: '{txt[:40]}'")
                if re.search(r"\.{3,}|…", txt) and len(txt.strip()) <= 6:
                    hong(f"{nhan}: có dấu ... giữ chỗ")
                w = len(re.findall(r"\w+", txt))
                if not (sh.is_placeholder and "TITLE" in str(sh.placeholder_format.type)):
                    tu += w
                else:
                    tu += w
                if sh.text_frame.text.strip():
                    paras = []
                    for p in sh.text_frame.paragraphs:
                        if p.text.strip():
                            paras.append((min(p.level, 1), p.text))
                    sz = co_chu_thuc(sh)
                    la_tieu = sh.is_placeholder and "TITLE" in str(sh.placeholder_format.type)
                    wi = max(inch(sh.width) - 0.2, 0.5)
                    hi = max(inch(sh.height) - 0.1, 0.3)
                    if sh.is_placeholder and not la_tieu:
                        est = chieu_cao_uoc(paras, sz, wi)
                    else:
                        est = chieu_cao_uoc([(0, t) for _, t in paras], sz, wi, la_tieu)
                        est -= 0  # tiêu đề và hộp chữ thường không có thụt lề lớn
                    if est > hi * 1.08:
                        hong(f"{nhan}: chữ có thể tràn khung '{sh.name}' (ước lượng {est:.1f} inch, khung {hi:.1f} inch, cỡ {sz:.0f}pt)")
                    npara = sum(1 for p in sh.text_frame.paragraphs if p.text.strip())
                    if not la_tieu and npara > 9:
                        hong(f"{nhan}: {npara} dòng trong một khung, quá nhiều")
            if sh.has_text_frame is False and getattr(sh, "has_table", False) and sh.has_table:
                tb = sh.table
                cao = 0.0
                for r in tb.rows:
                    mx = 0
                    for j, c in enumerate(r.cells):
                        t = c.text_frame.text
                        tu += len(re.findall(r"\w+", t))
                        sz = 18.0
                        for p in c.text_frame.paragraphs:
                            for rr in p.runs:
                                if rr.font.size:
                                    sz = rr.font.size.pt
                        w_in = inch(tb.columns[j].width) - 0.2
                        from tao_slide import so_dong
                        mx = max(mx, so_dong(t, sz, max(w_in, 0.4)) * sz * 1.2 / 72.0 + 0.2)
                    cao += max(mx, inch(r.height))
                if inch(sh.top) + cao > SH + 0.05:
                    hong(f"{nhan}: bảng sẽ dài quá trang (ước lượng cao {cao:.1f} inch)")
                for j in range(len(tb.columns)):
                    pass
        if tu > a.toi_da_tu:
            hong(f"Slide {i} '{ten[:25]}' có {tu} từ (tối đa {a.toi_da_tu}), quá nhiều chữ")
        if sl.has_notes_slide and sl.notes_slide.notes_text_frame.text.strip():
            gan += 1
            if len(sl.notes_slide.notes_text_frame.text.strip()) < 10:
                cb(f"Slide {i}: ghi chú quá ngắn")
        else:
            thieu_ghi_chu.append(i)
        if i > 1 and not ten:
            cb(f"Slide {i} không có tiêu đề")
    if n:
        if a.khong_can_ghi_chu:
            print("(Không yêu cầu ghi chú người nói)")
        elif thieu_ghi_chu:
            hong(f"{len(thieu_ghi_chu)} slide chưa có ghi chú người nói: " + ", ".join(map(str, thieu_ghi_chu[:12])))
        else:
            dat(f"Mọi slide ({gan}) đều có ghi chú người nói")
    if not any("còn khung" in l for l in LOI):
        dat("Không còn khung chữ/ảnh trống hay chữ giữ chỗ (Click to add..., Lorem...)" if not any("giữ chỗ" in l for l in LOI) else "Không còn khung trống")
    if not any("ngoài trang" in l for l in LOI):
        dat("Mọi hình, khung chữ nằm trong trang")
    if not any("tràn" in l for l in LOI):
        dat("Ước lượng chữ không tràn khung")
    if not any("quá nhiều chữ" in l for l in LOI):
        dat(f"Mỗi slide không quá {a.toi_da_tu} từ")
    # ---- font
    fonts = set()
    try:
        with zipfile.ZipFile(a.file) as z:
            for nme in z.namelist():
                if re.match(r"ppt/(slides/slide\d+|theme/theme\d+)\.xml", nme):
                    x = z.read(nme).decode("utf-8", "ignore")
                    for m in re.finditer(r'<a:latin typeface="([^"]+)"', x):
                        t = m.group(1)
                        if not t.startswith("+"):
                            fonts.add(t)
    except Exception:
        pass
    la = [f for f in fonts if f.lower() not in FONT_TIENG_VIET]
    if la:
        cb("Font chưa chắc hỗ trợ tiếng Việt, hãy xem lại chữ có dấu trên slide: " + ", ".join(sorted(la)[:5]))
    else:
        dat("Font đều hỗ trợ tiếng Việt: " + (", ".join(sorted(fonts)[:4]) or "(theo mẫu)"))
    # ---- đối chiếu dàn ý
    if a.dan_y:
        ds = doc_dan_y(a.dan_y)
        if len(ds) != n:
            hong(f"Dàn ý có {len(ds)} slide nhưng file có {n} slide")
        else:
            dat(f"Số slide khớp dàn ý ({n})")
        thieu = []
        for i, (d, sl) in enumerate(zip(ds, prs.slides), start=1):
            toan = " ".join(sh.text_frame.text for sh in sl.shapes if sh.has_text_frame)
            for sh in sl.shapes:
                if getattr(sh, "has_table", False) and sh.has_table:
                    toan += " " + " ".join(c.text_frame.text for r in sh.table.rows for c in r.cells)
            toan_c = re.sub(r"\s+", " ", toan)
            need = [d["tieu_de"] or ""] + [t for c in d["cot"] for _, t in c] + [x for r in d["bang"] for x in r]
            for t in need:
                t2 = re.sub(r"\s+", " ", t.replace("**", "")).strip()
                if t2 and t2 not in toan_c:
                    thieu.append(f"slide {i}: {t2[:40]}")
        if thieu:
            hong(f"Thiếu {len(thieu)} chỗ so với dàn ý (bị ăn bớt?): " + " || ".join(thieu[:5]))
        else:
            dat("Mọi tiêu đề, ý, ô bảng trong dàn ý đều có trên slide")
    if LOI:
        print(f"KET QUA: KHONG DAT - {len(LOI)} lỗi: " + " | ".join(l[:90] for l in LOI[:4]))
        sys.exit(1)
    print("KET QUA: DAT" + (f" - còn {len(CANH_BAO)} chú ý, xem ở trên" if CANH_BAO else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
