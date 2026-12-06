# -*- coding: utf-8 -*-
"""Kiểm tra tất định file Word đầu ra. Dòng cuối luôn là 'KET QUA: DAT' hoặc 'KET QUA: KHONG DAT - lý do'.

File tạo bằng 10 loại văn bản mở rộng được tự nhận diện (qua thuộc tính file) và kiểm đúng thể thức của loại đó.

Cách dùng:
  python scripts/kiem_tra.py ket-qua/cong-van.docx
  python scripts/kiem_tra.py ket-qua/bao-cao.docx --spec noi-dung.json --can-muc-luc
"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import re
import sys

import _chung
import _loai_mo_rong
from _chung import MAU_CHO_DIEN, toan_van, van_ban_doan

from docx import Document
from docx.oxml.ns import qn

LOI = []
CANH_BAO = []


def dat(msg):
    print("[ĐẠT] " + msg)


def hong(msg):
    print("[LỖI] " + msg)
    LOI.append(msg)


def canh_bao(msg):
    print("[CHÚ Ý] " + msg)
    CANH_BAO.append(msg)


def chuan(s):
    return re.sub(r"\s+", " ", (s or "").replace("**", "")).strip()


def kiem_cho_trong(doc, cho_phep_cham):
    van = toan_van(doc)
    ks = MAU_CHO_DIEN.findall(van)
    if "{{" in van or "}}" in van:
        hong(f"Còn chỗ điền {{{{...}}}} chưa thay: {sorted(set(k.strip() for k in ks))[:8] or 'ngoặc kép lẻ'}")
    else:
        dat("Không còn chỗ điền {{...}}")
    xau = []
    for pat, ten in ((r"lorem|ipsum", "Lorem ipsum"), (r"\[\s*(điền|nhập|ghi)[^\]]*\]", "[điền ...]"),
                     (r"<<[^>]*>>", "<<...>>"), (r"\bXXX+\b", "XXX"), (r"\bTODO\b", "TODO"),
                     (r"nội dung ở đây|nội dung mẫu|ghi chú: điền", "câu mẫu")):
        if re.search(pat, van, flags=re.I):
            xau.append(ten)
    if not cho_phep_cham and re.search(r"\.{3,}|…", van):
        xau.append("dấu chấm lửng/chỗ trống ... chưa điền")
    if xau:
        hong("Còn chữ giữ chỗ: " + "; ".join(xau))
    else:
        dat("Không còn chữ giữ chỗ (Lorem, [điền...], ...)")


def toa_do_trang(doc):
    s = doc.sections[0]
    return (s.page_width - s.left_margin - s.right_margin) / 635.0


def kiem_bang(doc):
    rong_chu = toa_do_trang(doc)
    bangs = doc.tables
    if not bangs:
        dat("Không có bảng (không cần kiểm tràn)")
        return
    xau = 0
    for i, t in enumerate(bangs, start=1):
        tbl = t._tbl
        grid = tbl.tblGrid
        cols = [int(g.get(qn("w:w"), "0")) for g in grid.findall(qn("w:gridCol"))] if grid is not None else []
        tong = sum(cols)
        tblpr = tbl.tblPr
        tw = tblpr.find(qn("w:tblW")) if tblpr is not None else None
        if tw is not None and tw.get(qn("w:type")) == "dxa" and int(tw.get(qn("w:w"), "0")) > rong_chu + 30:
            hong(f"Bảng {i} rộng {tw.get(qn('w:w'))} > vùng chữ {int(rong_chu)} (tràn lề)")
            xau += 1
        elif tong > rong_chu + 30:
            hong(f"Bảng {i}: tổng chiều rộng cột {tong} > vùng chữ {int(rong_chu)} (tràn lề)")
            xau += 1
        if len(t.rows) > 3 and not t.rows[0]._tr.xpath("./w:trPr/w:tblHeader") and \
                tblpr.find(qn("w:tblBorders")) is not None:
            canh_bao(f"Bảng {i} dài {len(t.rows)} dòng nhưng dòng đầu chưa đặt lặp lại ở mỗi trang")
        for r in t.rows:
            if not r._tr.xpath("./w:trPr/w:cantSplit") and len(t.rows) > 3:
                canh_bao(f"Bảng {i} có dòng có thể bị cắt ngang giữa hai trang")
                break
    if xau == 0:
        dat(f"{len(bangs)} bảng đều nằm trong vùng chữ, không tràn")
    # ảnh
    for sh in doc.inline_shapes:
        if sh.width / 635.0 > rong_chu + 30:
            hong("Có ảnh rộng hơn vùng chữ")
            return


def co_numpr(p):
    if p._p.xpath("./w:pPr/w:numPr"):
        return True
    st = p.style
    while st is not None:
        if st.element.xpath("./w:pPr/w:numPr"):
            return True
        st = st.base_style
    return False


def kiem_dau_muc(doc):
    ps = [p for p in doc.paragraphs if p.text.strip()]
    heads = [p for p in ps if (p.style.name or "").lower().startswith(("heading", "tiêu đề", "title"))]
    go_tay = []
    gach_tay = []
    so_tay_trong_dau_muc = []
    sau_kinh_gui = False
    for p in ps:
        t = p.text.strip()
        ten_style = (p.style.name or "").lower()
        la_head = ten_style.startswith(("heading", "tiêu đề", "title"))
        if t.lower().startswith("kính gửi"):
            sau_kinh_gui = True
            continue
        if sau_kinh_gui and t.startswith("-"):
            continue
        sau_kinh_gui = False
        if not la_head and len(t) < 90 and re.match(r"^(\d+(\.\d+)*[.)]|[IVXLC]+[.)]|[a-zđ]\)|Chương\s+\d+|Điều\s+\d+)\s", t) \
                and p.runs and all(r.bold for r in p.runs if r.text.strip()):
            if not co_numpr(p):
                go_tay.append(t[:50])
        if not la_head and re.match(r"^[-•*+–]\s+\S", t) and not co_numpr(p):
            gach_tay.append(t[:50])
        if la_head and re.match(r"^(\d+(\.\d+)*[.)]|[IVXLC]+[.)]|[a-zđ]\))\s", t) and co_numpr(p):
            so_tay_trong_dau_muc.append(t[:50])
    if go_tay:
        hong("Đầu mục gõ số bằng tay (phải dùng style Heading): " + " | ".join(go_tay[:4]))
    else:
        dat("Không thấy đầu mục gõ số tay")
    if gach_tay:
        hong("Gạch đầu dòng gõ tay (phải dùng danh sách thật): " + " | ".join(gach_tay[:4]))
    else:
        dat("Không thấy gạch đầu dòng gõ tay")
    if so_tay_trong_dau_muc:
        hong("Đầu mục đã tự đánh số mà còn gõ thêm số tay (bị số đôi): " + " | ".join(so_tay_trong_dau_muc[:4]))
    return heads


def kiem_hanh_chinh(doc, van):
    if "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM" not in van.upper():
        print("(Không phải văn bản hành chính theo mẫu: bỏ qua kiểm thể thức)")
        return
    print("-- Kiểm thể thức văn bản hành chính --")
    for chuoi, ten in (("Độc lập - Tự do - Hạnh phúc", "tiêu ngữ"), ("Số:", "số, ký hiệu"), ("Nơi nhận", "nơi nhận")):
        (dat if chuoi.lower() in van.lower() else hong)(("Có " if chuoi.lower() in van.lower() else "Thiếu ") + ten)
    if re.search(r"ngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4}", van):
        dat("Có dòng địa danh, ngày tháng năm")
    else:
        hong("Thiếu dòng 'ngày .. tháng .. năm ....'")
    kiem_trang_font(doc)


def kiem_trang_font(doc):
    sec = doc.sections[0]
    mm = lambda x: x / 36000.0  # noqa: E731
    kq = []
    if not (209 <= mm(sec.page_width) <= 211 and 296 <= mm(sec.page_height) <= 298):
        kq.append("không phải khổ A4")
    if not (19 <= mm(sec.top_margin) <= 26 and 19 <= mm(sec.bottom_margin) <= 26):
        kq.append(f"lề trên/dưới {mm(sec.top_margin):.0f}/{mm(sec.bottom_margin):.0f} mm (cần 20-25)")
    if not (29 <= mm(sec.left_margin) <= 36):
        kq.append(f"lề trái {mm(sec.left_margin):.0f} mm (cần 30-35)")
    if not (14 <= mm(sec.right_margin) <= 21):
        kq.append(f"lề phải {mm(sec.right_margin):.0f} mm (cần 15-20)")
    (hong if kq else dat)("Lề trang: " + ("; ".join(kq) if kq else "đúng thể thức (A4, trên/dưới 20-25, trái 30-35, phải 15-20 mm)"))
    fonts = set()
    for r in doc.element.body.iter(qn("w:rFonts")):
        v = r.get(qn("w:ascii"))
        if v:
            fonts.add(v)
    normal = doc.styles["Normal"].font.name
    khac = {f for f in fonts if f != "Times New Roman"}
    if normal != "Times New Roman" or khac:
        hong(f"Font phải là Times New Roman (Normal={normal}, font khác trong bài: {sorted(khac)[:3]})")
    else:
        dat("Font Times New Roman")
    # số trang
    co_so_trang = False
    for s in doc.sections:
        for hf in (s.header, s.footer):
            if "PAGE" in hf._element.xml:
                co_so_trang = True
    (dat if co_so_trang else canh_bao)("Có số trang tự động" if co_so_trang else "Chưa thấy số trang tự động")


def kiem_spec(doc, spec_path, van, heads):
    with open(spec_path, "r", encoding="utf-8-sig") as f:
        spec = json.load(f)
    van_c = chuan(van)
    thieu = []

    def xem(txt, nhan):
        if txt and chuan(str(txt)) not in van_c:
            thieu.append(f"{nhan}: {chuan(str(txt))[:60]}")

    for k in ("co_quan", "co_quan_chu_quan"):
        if spec.get(k):
            if chuan(spec[k]).upper() not in van_c.upper():
                thieu.append(f"{k}: {spec[k][:40]}")
    for k in ("nguoi_ky", "chuc_vu_ky"):
        if spec.get(k) and chuan(spec[k]).upper() not in van_c.upper():
            thieu.append(f"{k}: {spec[k][:40]}")
    tr = spec.get("trich_yeu", "")
    if tr:
        t = re.sub(r"^v/v\s*", "", chuan(tr), flags=re.I)
        if t.lower() not in van_c.lower() and t[1:].lower() not in van_c.lower():
            thieu.append("trich_yeu: " + t[:50])
    n_head = 0
    for b in spec.get("noi_dung", []):
        if isinstance(b, str):
            xem(b, "đoạn")
            continue
        l = b.get("loai", "doan")
        if l == "tieu-de":
            n_head += 1
            xem(b["text"], "đầu mục")
        elif l == "doan":
            xem(b["text"], "đoạn")
        elif l in ("gach", "so"):
            for m in b["muc"]:
                xem(m, "mục")
        elif l == "bang":
            for c in b["cot"]:
                xem(c, "cột")
            for h in b["hang"]:
                for v in h:
                    xem(v, "ô bảng")
    for n in spec.get("noi_nhan", []):
        xem(str(n).lstrip("- ").rstrip(";.,"), "nơi nhận")
    if thieu:
        hong(f"Thiếu {len(thieu)} chỗ so với nội dung yêu cầu (bị ăn bớt?): " + " || ".join(thieu[:6]))
    else:
        dat("Mọi đoạn, mục, ô bảng trong JSON đều có mặt trong file Word")
    if len(heads) < n_head:
        hong(f"Cần {n_head} đầu mục dùng style Heading nhưng chỉ có {len(heads)}")
    else:
        dat(f"Đầu mục dùng style thật: {len(heads)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--spec", help="JSON nội dung đã dùng để tạo (để đối chiếu không ăn bớt)")
    ap.add_argument("--can-muc-luc", action="store_true", help="bắt buộc có mục lục thật")
    ap.add_argument("--cho-phep-cham", action="store_true", help="cho phép dấu ... / … trong văn bản")
    ap.add_argument("--toi-thieu-tu", type=int, default=40, help="số từ tối thiểu (mặc định 40)")
    a = ap.parse_args()
    try:
        doc = Document(a.file)
    except Exception as e:  # noqa: BLE001
        hong(f"Không mở được file Word: {e}")
        print("KET QUA: KHONG DAT - không mở được file")
        sys.exit(1)
    print(f"Kiểm tra: {a.file}")
    van = toan_van(doc)
    tu = len(re.findall(r"\w+", van))
    (dat if tu >= a.toi_thieu_tu else hong)(f"Số từ: {tu} (tối thiểu {a.toi_thieu_tu})")
    kiem_cho_trong(doc, a.cho_phep_cham)
    heads = kiem_dau_muc(doc)
    kiem_bang(doc)
    loai_mo_rong = _loai_mo_rong.doc_loai(doc)
    if loai_mo_rong:
        _loai_mo_rong.kiem_the_thuc(doc, van, loai_mo_rong, dat, hong)
        kiem_trang_font(doc)
    else:
        kiem_hanh_chinh(doc, van)
    xml = doc.element.xml
    co_toc = "TOC \\o" in xml or "TOC \\\\o" in xml or re.search(r"instrText[^>]*>\s*TOC", xml) is not None
    if a.can_muc_luc:
        (dat if co_toc else hong)("Có mục lục thật (trường TOC)" if co_toc else "Thiếu mục lục thật (trường TOC)")
    elif len(heads) >= 8 and not co_toc:
        canh_bao("Bài có từ 8 đầu mục trở lên nhưng chưa có mục lục")
    if a.spec and loai_mo_rong:
        with open(a.spec, "r", encoding="utf-8-sig") as f:
            _loai_mo_rong.kiem_spec_mo_rong(json.load(f), van, loai_mo_rong, dat, hong)
    elif a.spec:
        kiem_spec(doc, a.spec, van, heads)
    print("Gợi ý khi mở bằng Word: nếu Word hỏi cập nhật trường (mục lục), bấm Có để có số trang.")
    if LOI:
        print(f"KET QUA: KHONG DAT - {len(LOI)} lỗi: " + " | ".join(l[:90] for l in LOI[:4]))
        sys.exit(1)
    print("KET QUA: DAT" + (f" - còn {len(CANH_BAO)} chú ý, xem ở trên" if CANH_BAO else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
