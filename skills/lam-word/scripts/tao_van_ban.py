# -*- coding: utf-8 -*-
"""Tạo file Word (.docx) từ bản mô tả nội dung JSON.

Hai cách chạy:
  1) Mẫu dựng sẵn (thể thức văn bản hành chính, Times New Roman):
       python scripts/tao_van_ban.py --noi-dung noi-dung.json --ra ket-qua/cong-van.docx
  2) Đi từ file mẫu của người dùng (giữ nguyên style, đầu trang, logo):
       python scripts/tao_van_ban.py --noi-dung noi-dung.json --mau-file mau.docx --ra ket-qua/ban-moi.docx

File mẫu của người dùng: chỗ đặt nội dung chính ghi {{NOI_DUNG}} (một mình một đoạn);
các chỗ điền khác ghi {{ten_truong}} và khai trong mục "truong" của JSON.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import copy
import datetime
import json
import os
import re
import sys

import _chung  # noqa: F401  (đặt UTF-8 cho màn hình)
from _chung import chuan_hoa_khoa, thay_cho_dien

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Mm, Pt

FONT = "Times New Roman"
LOAI_VAN_BAN = {
    "cong-van": None,
    "to-trinh": "TỜ TRÌNH",
    "bao-cao": "BÁO CÁO",
    "thong-bao": "THÔNG BÁO",
    "bao-cao-tu-do": None,
}


# ---------------------------------------------------------------- tiện ích định dạng
def loi(msg):
    print("LỖI: " + msg)
    sys.exit(2)


def dat_font_run(run, size=None, bold=None, italic=None, underline=None, ten=None):
    ten = ten or FONT
    run.font.name = ten
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), ten)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if underline is not None:
        run.font.underline = underline


def dat_font_style(style, size=None, bold=None, italic=None, ten=None):
    ten = ten or FONT
    style.font.name = ten
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), ten)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]
    if size:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    from docx.shared import RGBColor
    style.font.color.rgb = RGBColor(0, 0, 0)


def them_chu(p, text, size=None, bold=None, italic=None, underline=None):
    """Thêm chữ vào đoạn; hỗ trợ **đậm** trong chuỗi."""
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = p.add_run(part[2:-2])
            dat_font_run(r, size, True, italic, underline)
        else:
            r = p.add_run(part)
            dat_font_run(r, size, bold, italic, underline)
    return p


def vien_duoi(p, trai_cm=0.0, phai_cm=0.0, sz=6):
    ppr = p._p.get_or_add_pPr()
    pb = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), str(sz))
    b.set(qn("w:space"), "1")
    b.set(qn("w:color"), "000000")
    pb.append(b)
    ppr.append(pb)
    p.paragraph_format.left_indent = Cm(trai_cm)
    p.paragraph_format.right_indent = Cm(phai_cm)


def khong_vien_bang(table):
    tblpr = table._tbl.tblPr
    bd = OxmlElement("w:tblBorders")
    for ten in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + ten)
        e.set(qn("w:val"), "nil")
        bd.append(e)
    tblpr.append(bd)


def co_vien_bang(table):
    tblpr = table._tbl.tblPr
    bd = OxmlElement("w:tblBorders")
    for ten in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + ten)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
        bd.append(e)
    tblpr.append(bd)


def co_dinh_bang(table, tong_dxa, rong_dxa):
    """Bảng chiều rộng cố định, tổng không vượt vùng chữ -> không tràn trang."""
    table.autofit = False
    tblpr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout", "w:tblInd"):
        for e in tblpr.findall(qn(tag)):
            tblpr.remove(e)
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(int(sum(rong_dxa))))
    w.set(qn("w:type"), "dxa")
    tblpr.append(w)
    ind = OxmlElement("w:tblInd")
    ind.set(qn("w:w"), "0")
    ind.set(qn("w:type"), "dxa")
    tblpr.append(ind)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblpr.append(lay)
    grid = table._tbl.tblGrid
    for gc, d in zip(grid.findall(qn("w:gridCol")), rong_dxa):
        gc.set(qn("w:w"), str(int(d)))
    for row in table.rows:
        for c, d in zip(row.cells, rong_dxa):
            c.width = Emu(int(d) * 635)


def khong_cat_hang(row, tieu_de=False):
    trpr = row._tr.get_or_add_trPr()
    cs = OxmlElement("w:cantSplit")
    trpr.append(cs)
    if tieu_de:
        h = OxmlElement("w:tblHeader")
        trpr.append(h)


def to_nen_o(cell, mau="D9D9D9"):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), mau)
    tcpr.append(shd)


def la_so(s):
    return bool(re.fullmatch(r"[\s\-+]?[\d.,]+\s*(%|đ|đồng|VND|₫)?", s.strip())) and any(c.isdigit() for c in s)


# ---------------------------------------------------------------- đánh số thật (numbering.xml)
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


class DanhSo:
    """Tạo danh sách đầu mục (I. / 1. / a)), gạch đầu dòng, danh sách số bằng numbering.xml thật."""

    def __init__(self, doc):
        self.doc = doc
        self.numbering = doc.part.numbering_part.element
        ids = [int(x.get(qn("w:abstractNumId"))) for x in self.numbering.findall(qn("w:abstractNum"))]
        nids = [int(x.get(qn("w:numId"))) for x in self.numbering.findall(qn("w:num"))]
        self.next_abs = max(ids + [100]) + 1
        self.next_num = max(nids + [100]) + 1
        self.hd_num = None
        self.gach_num = None
        self.so_abs = None

    def _them_abstract(self, xml):
        el = OxmlElement("w:abstractNum")
        from lxml import etree
        frag = etree.fromstring(xml)
        for k, v in frag.attrib.items():
            el.set(k, v)
        for child in frag:
            el.append(child)
        first_num = self.numbering.find(qn("w:num"))
        if first_num is not None:
            first_num.addprevious(el)
        else:
            self.numbering.append(el)

    def _them_num(self, abs_id, bat_dau=None):
        n = OxmlElement("w:num")
        nid = self.next_num
        self.next_num += 1
        n.set(qn("w:numId"), str(nid))
        a = OxmlElement("w:abstractNumId")
        a.set(qn("w:val"), str(abs_id))
        n.append(a)
        if bat_dau is not None:
            ov = OxmlElement("w:lvlOverride")
            ov.set(qn("w:ilvl"), "0")
            so = OxmlElement("w:startOverride")
            so.set(qn("w:val"), str(bat_dau))
            ov.append(so)
            n.append(ov)
        self.numbering.append(n)
        return nid

    def dau_muc(self, gan_vao_style=True):
        """Đánh số đầu mục I. / 1. / a) gắn vào Heading 1-3. Trả về numId."""
        if self.hd_num:
            return self.hd_num
        aid = self.next_abs
        self.next_abs += 1
        lvls = ""
        cfg = [("upperRoman", "%1.", "Heading1", 567), ("decimal", "%2.", "Heading2", 567),
               ("lowerLetter", "%3)", "Heading3", 567)]
        for i, (fmt, txt, st, ind) in enumerate(cfg):
            lvls += (f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/>'
                     f'<w:pStyle w:val="{st}"/><w:lvlText w:val="{txt}"/><w:lvlJc w:val="left"/>'
                     f'<w:pPr><w:ind w:left="{ind}" w:hanging="{ind}"/></w:pPr></w:lvl>')
        xml = (f'<w:abstractNum xmlns:w="{W_NS}" w:abstractNumId="{aid}">'
               f'<w:multiLevelType w:val="multilevel"/>{lvls}</w:abstractNum>')
        self._them_abstract(xml)
        self.hd_num = self._them_num(aid)
        if gan_vao_style:
            for i, ten in enumerate(("Heading 1", "Heading 2", "Heading 3")):
                try:
                    st = self.doc.styles[ten]
                except KeyError:
                    continue
                ppr = st.element.get_or_add_pPr()
                for e in ppr.findall(qn("w:numPr")):
                    ppr.remove(e)
                np_ = OxmlElement("w:numPr")
                il = OxmlElement("w:ilvl")
                il.set(qn("w:val"), str(i))
                ni = OxmlElement("w:numId")
                ni.set(qn("w:val"), str(self.hd_num))
                np_.append(il)
                np_.append(ni)
                ppr.append(np_)
        return self.hd_num

    def gach_dau_dong(self):
        if self.gach_num:
            return self.gach_num
        aid = self.next_abs
        self.next_abs += 1
        xml = (f'<w:abstractNum xmlns:w="{W_NS}" w:abstractNumId="{aid}"><w:multiLevelType w:val="hybridMultilevel"/>'
               f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="-"/>'
               f'<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="851" w:hanging="284"/></w:pPr>'
               f'<w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}"/></w:rPr></w:lvl></w:abstractNum>')
        self._them_abstract(xml)
        self.gach_num = self._them_num(aid)
        return self.gach_num

    def danh_sach_so(self):
        """Mỗi danh sách số là một num mới, đếm lại từ 1."""
        if self.so_abs is None:
            aid = self.next_abs
            self.next_abs += 1
            xml = (f'<w:abstractNum xmlns:w="{W_NS}" w:abstractNumId="{aid}"><w:multiLevelType w:val="hybridMultilevel"/>'
                   f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/>'
                   f'<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="851" w:hanging="284"/></w:pPr></w:lvl></w:abstractNum>')
            self._them_abstract(xml)
            self.so_abs = aid
        return self._them_num(self.so_abs, bat_dau=1)


def gan_so(p, num_id, ilvl=0):
    ppr = p._p.get_or_add_pPr()
    for e in ppr.findall(qn("w:numPr")):
        ppr.remove(e)
    np_ = OxmlElement("w:numPr")
    il = OxmlElement("w:ilvl")
    il.set(qn("w:val"), str(ilvl))
    ni = OxmlElement("w:numId")
    ni.set(qn("w:val"), str(num_id))
    np_.append(il)
    np_.append(ni)
    ppr.append(np_)


# ---------------------------------------------------------------- trường (page, toc)
def them_truong(run_parent_p, lenh, hien_thi="1"):
    p = run_parent_p
    r1 = p.add_run()
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    r1._r.append(f1)
    r2 = p.add_run()
    it = OxmlElement("w:instrText")
    it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    it.text = f" {lenh} "
    r2._r.append(it)
    r3 = p.add_run()
    f3 = OxmlElement("w:fldChar")
    f3.set(qn("w:fldCharType"), "separate")
    r3._r.append(f3)
    r4 = p.add_run(hien_thi)
    r5 = p.add_run()
    f5 = OxmlElement("w:fldChar")
    f5.set(qn("w:fldCharType"), "end")
    r5._r.append(f5)
    for r in (r4,):
        dat_font_run(r, 13)
    return p


def chen_muc_luc(doc, tieu_de_muc, dau_muc_list, truoc_el):
    """Chèn mục lục thật (trường TOC) kèm danh sách chữ sẵn để xem ngay; Word sẽ cập nhật số trang khi mở."""
    ps = []
    p0 = doc.add_paragraph()
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    them_chu(p0, "MỤC LỤC", 14, True)
    ps.append(p0)
    n = len(dau_muc_list)
    for i, (cap, nhan, text) in enumerate(dau_muc_list):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8 * (cap - 1))
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(2)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if i == 0:
            r = p.add_run()
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), "begin")
            f.set(qn("w:dirty"), "true")
            r._r.append(f)
            r = p.add_run()
            it = OxmlElement("w:instrText")
            it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            it.text = ' TOC \\o "1-3" \\h \\z \\u '
            r._r.append(it)
            r = p.add_run()
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), "separate")
            r._r.append(f)
        r = p.add_run((nhan + " " if nhan else "") + text)
        dat_font_run(r, 13)
        if i == n - 1:
            r = p.add_run()
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), "end")
            r._r.append(f)
        ps.append(p)
    # ngắt trang sau mục lục
    pb = doc.add_paragraph()
    pb.add_run().add_break(WD_BREAK.PAGE)
    ps.append(pb)
    # bật cập nhật trường khi mở
    st = doc.settings.element
    if st.find(qn("w:updateFields")) is None:
        u = OxmlElement("w:updateFields")
        u.set(qn("w:val"), "true")
        st.append(u)
    if truoc_el is not None:
        for p in ps:
            truoc_el.addprevious(p._p)
    return ps


# ---------------------------------------------------------------- dựng khối nội dung
class NoiDung:
    def __init__(self, doc, danh_so, co_chu, rong_dxa, dung_style_mau=False, co_chu_bang=12, co_so=False):
        self.doc = doc
        self.ds = danh_so
        self.co_so = co_so
        self.co_chu = co_chu
        self.rong = rong_dxa
        self.mau = dung_style_mau  # True: dùng style của file mẫu, không ép font
        self.co_bang = co_chu_bang
        self.dau_muc = []  # (cap, nhan, text) để làm mục lục tĩnh
        self._dem = [0, 0, 0]

    def _nhan(self, cap):
        self._dem[cap - 1] += 1
        for i in range(cap, 3):
            self._dem[i] = 0
        if cap == 1:
            return _la_ma(self._dem[0]) + "."
        if cap == 2:
            return f"{self._dem[1]}."
        return f"{chr(96 + self._dem[2])})"

    def tieu_de(self, cap, text):
        cap = max(1, min(3, int(cap)))
        ten = f"Heading {cap}"
        try:
            self.doc.styles[ten]
        except KeyError:
            ten = None
        p = self.doc.add_paragraph(style=ten) if ten else self.doc.add_paragraph()
        if ten is None:
            them_chu(p, text, self.co_chu, True)
            p.paragraph_format.keep_with_next = True
        else:
            p.add_run(text)
        self.dau_muc.append((cap, self._nhan(cap) if self.co_so else "", text))
        return p

    def doan(self, text):
        p = self.doc.add_paragraph()
        if self.mau:
            them_chu(p, text)
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Cm(1.0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.25
            them_chu(p, text, self.co_chu)
        return p

    def danh_sach(self, muc, kieu):
        num = self.ds.gach_dau_dong() if kieu == "gach" else self.ds.danh_sach_so()
        out = []
        for m in muc:
            p = self.doc.add_paragraph()
            gan_so(p, num)
            if not self.mau:
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.line_spacing = 1.25
                them_chu(p, str(m), self.co_chu)
            else:
                them_chu(p, str(m))
            out.append(p)
        return out

    def bang(self, cot, hang, rong=None, chu_thich=None):
        n = len(cot)
        for h in hang:
            if len(h) != n:
                loi(f"Một dòng của bảng có {len(h)} ô nhưng bảng có {n} cột: {h}")
        tong = self.rong
        if rong:
            if len(rong) != n:
                loi("Số phần tử trong 'rong' phải bằng số cột")
            s = float(sum(rong))
            ds = [int(tong * x / s) for x in rong]
        else:
            do_dai = []
            for j in range(n):
                m = max([len(str(cot[j]))] + [len(str(h[j])) for h in hang])
                do_dai.append(min(max(m, 6), 40))
            s = float(sum(do_dai))
            ds = [max(int(tong * x / s), 700) for x in do_dai]
            du = sum(ds) - tong
            if du > 0:  # co lại cột to nhất
                k = ds.index(max(ds))
                ds[k] -= du
        table = self.doc.add_table(rows=1 + len(hang), cols=n)
        table.alignment = WD_TABLE_ALIGNMENT.LEFT
        co_vien_bang(table)
        co_dinh_bang(table, tong, ds)
        for j, ten in enumerate(cot):
            c = table.rows[0].cells[j]
            c.paragraphs[0].text = ""
            pp = c.paragraphs[0]
            pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pp.paragraph_format.space_before = Pt(3)
            pp.paragraph_format.space_after = Pt(3)
            them_chu(pp, str(ten), self.co_bang, True)
            to_nen_o(c)
        khong_cat_hang(table.rows[0], tieu_de=True)
        for i, h in enumerate(hang, start=1):
            khong_cat_hang(table.rows[i])
            for j, v in enumerate(h):
                c = table.rows[i].cells[j]
                pp = c.paragraphs[0]
                pp.paragraph_format.first_line_indent = Cm(0)
                pp.paragraph_format.space_before = Pt(2)
                pp.paragraph_format.space_after = Pt(2)
                pp.alignment = WD_ALIGN_PARAGRAPH.RIGHT if la_so(str(v)) else WD_ALIGN_PARAGRAPH.LEFT
                them_chu(pp, str(v), self.co_bang)
        # khoảng trắng sau bảng
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)
        return table

    def ngat_trang(self):
        p = self.doc.add_paragraph()
        p.add_run().add_break(WD_BREAK.PAGE)

    def render(self, blocks):
        for b in blocks:
            if isinstance(b, str):
                self.doan(b)
                continue
            loai = b.get("loai", "doan")
            if loai == "tieu-de":
                self.tieu_de(b.get("cap", 1), b["text"])
            elif loai == "doan":
                self.doan(b["text"])
            elif loai in ("gach", "so"):
                self.danh_sach(b["muc"], loai)
            elif loai == "bang":
                self.bang(b["cot"], b["hang"], b.get("rong"))
            elif loai == "ngat-trang":
                self.ngat_trang()
            else:
                loi(f"Loại khối không hợp lệ: {loai} (dùng: tieu-de, doan, gach, so, bang, ngat-trang)")


def _la_ma(n):
    vals = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


# ---------------------------------------------------------------- ngày tháng
def doc_ngay(s):
    s = str(s).strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return int(m.group(3)), int(m.group(2)), int(m.group(1))
    m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})", s)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))
    loi(f"Không hiểu ngày '{s}'. Hãy ghi dạng 2026-11-05 hoặc 05/11/2026.")


def ngay_chu(d, m, y):
    datetime.date(y, m, d)  # kiểm ngày hợp lệ
    ds = f"{d:02d}" if d < 10 else str(d)
    ms = f"{m:02d}" if m < 3 else str(m)
    return f"ngày {ds} tháng {ms} năm {y}"


# ---------------------------------------------------------------- mẫu hành chính
def thiet_lap_trang(doc, hanh_chinh=True):
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(20)
    sec.bottom_margin = Mm(20)
    sec.left_margin = Mm(30) if hanh_chinh else Mm(25)
    sec.right_margin = Mm(15) if hanh_chinh else Mm(20)
    sec.header_distance = Mm(10)
    sec.footer_distance = Mm(10)
    return sec


def thiet_lap_style(doc, co_chu):
    n = doc.styles["Normal"]
    dat_font_style(n, co_chu)
    n.paragraph_format.space_after = Pt(0)
    n.paragraph_format.space_before = Pt(0)
    n.paragraph_format.line_spacing = 1.0
    rpr = n.element.get_or_add_rPr()
    lang = rpr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rpr.append(lang)
    lang.set(qn("w:val"), "vi-VN")
    lang.set(qn("w:eastAsia"), "vi-VN")
    for i, ten in enumerate(("Heading 1", "Heading 2", "Heading 3"), start=1):
        st = doc.styles[ten]
        dat_font_style(st, co_chu, True, i == 3)
        st.paragraph_format.space_before = Pt(10 if i == 1 else 6)
        st.paragraph_format.space_after = Pt(4)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.line_spacing = 1.15
    try:
        t = doc.styles["Title"]
        dat_font_style(t, 18, True)
    except KeyError:
        pass


def so_trang_dau_trang(doc, sec, o_dau):
    """Số trang: giữa đầu trang từ trang 2 (hành chính), hoặc giữa chân trang."""
    if o_dau:
        sec.different_first_page_header_footer = True
        h = sec.header
        h.is_linked_to_previous = False
        p = h.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        them_truong(p, "PAGE")
    else:
        f = sec.footer
        f.is_linked_to_previous = False
        p = f.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        them_truong(p, "PAGE")


def dung_the_the(doc, spec, nd, ds, loai):
    sec = doc.sections[0]
    text_dxa = int((sec.page_width - sec.left_margin - sec.right_margin) / 635)
    hc = loai != "bao-cao-tu-do"
    # ---- đầu văn bản
    if hc:
        for k in ("co_quan", "dia_danh", "ngay", "trich_yeu"):
            if not str(spec.get(k, "")).strip():
                loi(f"Thiếu '{k}' trong JSON. Hãy hỏi người dùng, không tự bịa.")
        if "so" not in spec:
            loi("Thiếu 'so' (số văn bản). Hỏi người dùng; nếu chưa có số thì ghi \"so\": \"\" để chừa trống.")
        if not str(spec.get("ky_hieu", "")).strip():
            loi("Thiếu 'ky_hieu' (ví dụ CV-ABC). Hỏi người dùng.")
        tb = doc.add_table(rows=2, cols=2)
        khong_vien_bang(tb)
        co_dinh_bang(tb, text_dxa, [int(text_dxa * 0.38), text_dxa - int(text_dxa * 0.38)])
        L1, R1, L2, R2 = tb.rows[0].cells[0], tb.rows[0].cells[1], tb.rows[1].cells[0], tb.rows[1].cells[1]

        # trái trên
        pl = L1.paragraphs[0]
        pl.alignment = WD_ALIGN_PARAGRAPH.CENTER
        first_line = True
        if spec.get("co_quan_chu_quan"):
            them_chu(pl, spec["co_quan_chu_quan"].upper(), 12)
            first_line = False
        p2 = pl if first_line else L1.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        them_chu(p2, spec["co_quan"].upper(), 12, True)
        p3 = L1.add_paragraph()
        p3.paragraph_format.space_after = Pt(0)
        vien_duoi(p3, 1.2, 1.2)
        r = p3.add_run("")
        dat_font_run(r, 2)
        # phải trên
        pr = R1.paragraphs[0]
        pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        them_chu(pr, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", 12, True)
        pr2 = R1.add_paragraph()
        pr2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pr2.paragraph_format.space_after = Pt(0)
        them_chu(pr2, "Độc lập - Tự do - Hạnh phúc", 14, True)
        pr3 = R1.add_paragraph()
        pr3.paragraph_format.space_after = Pt(0)
        vien_duoi(pr3, 3.2, 3.2)
        dat_font_run(pr3.add_run(""), 2)
        # trái dưới: số, ký hiệu, V/v
        so = str(spec.get("so", "")).strip()
        pa = L2.paragraphs[0]
        pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pa.paragraph_format.space_before = Pt(4)
        them_chu(pa, f"Số: {so}/{spec['ky_hieu']}" if so else f"Số:      /{spec['ky_hieu']}", 13)
        if loai == "cong-van":
            pb = L2.add_paragraph()
            pb.alignment = WD_ALIGN_PARAGRAPH.CENTER
            ty = spec["trich_yeu"].strip()
            if not ty.lower().startswith("v/v"):
                ty = "V/v " + ty[0].lower() + ty[1:] if ty else ty
            them_chu(pb, ty, 12)
        # phải dưới: địa danh, ngày
        d, m, y = doc_ngay(spec["ngay"])
        pd_ = R2.paragraphs[0]
        pd_.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pd_.paragraph_format.space_before = Pt(4)
        them_chu(pd_, f"{spec['dia_danh']}, {ngay_chu(d, m, y)}", 14, False, True)
        for row in tb.rows:
            khong_cat_hang(row)
        # tiêu đề loại văn bản
        if loai != "cong-van":
            tl = doc.add_paragraph()
            tl.alignment = WD_ALIGN_PARAGRAPH.CENTER
            tl.paragraph_format.space_before = Pt(12)
            tl.paragraph_format.space_after = Pt(0)
            tl.paragraph_format.keep_with_next = True
            them_chu(tl, LOAI_VAN_BAN[loai], 14, True)
            ty = doc.add_paragraph()
            ty.alignment = WD_ALIGN_PARAGRAPH.CENTER
            ty.paragraph_format.space_after = Pt(2)
            ty.paragraph_format.keep_with_next = True
            t = spec["trich_yeu"].strip()
            if t.lower().startswith("v/v"):
                t = t[3:].strip()
            them_chu(ty, t, 14, True)
            ln = doc.add_paragraph()
            ln.paragraph_format.space_after = Pt(8)
            vien_duoi(ln, 6.5, 6.5)
            dat_font_run(ln.add_run(""), 2)
        else:
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(6)
        kg = spec.get("kinh_gui")
        if kg:
            if isinstance(kg, str):
                kg = [kg]
            if len(kg) == 1:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(8)
                them_chu(p, "Kính gửi: " + kg[0], 14, True)
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(2)
                them_chu(p, "Kính gửi:", 14, True)
                for i, k in enumerate(kg):
                    q = doc.add_paragraph()
                    q.paragraph_format.left_indent = Cm(5)
                    q.paragraph_format.space_after = Pt(2 if i < len(kg) - 1 else 8)
                    them_chu(q, "- " + k, 14)
    else:
        # báo cáo tự do: trang đầu có tên
        for k in ("trich_yeu",):
            if not str(spec.get(k, "")).strip():
                loi("Thiếu 'trich_yeu' (tên báo cáo).")
        t = doc.add_paragraph()
        t.alignment = WD_ALIGN_PARAGRAPH.CENTER
        t.paragraph_format.space_before = Pt(6)
        t.paragraph_format.space_after = Pt(4)
        them_chu(t, spec["trich_yeu"].upper(), 18, True)
        sub = []
        if spec.get("co_quan"):
            sub.append(spec["co_quan"])
        if spec.get("ngay"):
            d, m, y = doc_ngay(spec["ngay"])
            sub.append(f"{spec.get('dia_danh', '') + ', ' if spec.get('dia_danh') else ''}{ngay_chu(d, m, y)}")
        for s in sub:
            q = doc.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            q.paragraph_format.space_after = Pt(2)
            them_chu(q, s, 13, False, True)
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # ---- mục lục (chèn sau khi biết các đầu mục): để chỗ đánh dấu
    marker = doc.add_paragraph()
    marker.paragraph_format.space_after = Pt(0)
    muc_luc_marker = marker._p

    # ---- nội dung
    nd.render(spec.get("noi_dung", []))

    # ---- nơi nhận + chữ ký
    if hc:
        nn = spec.get("noi_nhan") or []
        if not nn:
            loi("Thiếu 'noi_nhan' (danh sách nơi nhận, ví dụ [\"Như trên;\", \"Lưu: VT.\"]).")
        for k in ("chuc_vu_ky",):
            if not str(spec.get(k, "")).strip():
                loi(f"Thiếu '{k}'. Hỏi người dùng.")
        # giữ 2 đoạn cuối đi cùng khối chữ ký
        for p in doc.paragraphs[-2:]:
            p.paragraph_format.keep_with_next = True
        tb = doc.add_table(rows=1, cols=2)
        khong_vien_bang(tb)
        co_dinh_bang(tb, text_dxa, [int(text_dxa * 0.5), text_dxa - int(text_dxa * 0.5)])
        khong_cat_hang(tb.rows[0])
        cl, cr = tb.rows[0].cells
        p = cl.paragraphs[0]
        p.paragraph_format.space_before = Pt(10)
        them_chu(p, "Nơi nhận:", 12, True, True)
        for x in nn:
            q = cl.add_paragraph()
            q.paragraph_format.space_after = Pt(0)
            q.paragraph_format.left_indent = Cm(0)
            txt = str(x)
            if not txt.startswith("-"):
                txt = "- " + txt
            them_chu(q, txt, 11)
        p = cr.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(0)
        dong1 = []
        if spec.get("quyen_han"):
            dong1.append(spec["quyen_han"].upper())
        dong1.append(spec["chuc_vu_ky"].upper())
        them_chu(p, dong1[0], 14, True)
        for extra in dong1[1:]:
            q = cr.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            q.paragraph_format.space_after = Pt(0)
            them_chu(q, extra, 14, True)
        q = cr.add_paragraph()
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        q.paragraph_format.space_before = Pt(64)
        them_chu(q, spec.get("nguoi_ky", ""), 14, True)
    return muc_luc_marker


def sinh_van_ban_dung_san(spec, loai):
    doc = Document()
    hc = loai != "bao-cao-tu-do"
    co_chu = float(spec.get("co_chu", 14 if hc else 13))
    sec = thiet_lap_trang(doc, hc)
    thiet_lap_style(doc, co_chu)
    ds = DanhSo(doc)
    co_dau_muc = any(isinstance(b, dict) and b.get("loai") == "tieu-de" for b in spec.get("noi_dung", []))
    dung_so = spec.get("danh_so_dau_muc", True) and co_dau_muc
    if dung_so:
        ds.dau_muc()
    text_dxa = int((sec.page_width - sec.left_margin - sec.right_margin) / 635)
    nd = NoiDung(doc, ds, co_chu, text_dxa, False, 12 if hc else 11, dung_so)
    marker = dung_the_the(doc, spec, nd, ds, loai)
    if spec.get("muc_luc"):
        if not nd.dau_muc:
            loi("Muốn có mục lục thì nội dung phải có ít nhất một khối loai=\"tieu-de\".")
        chen_muc_luc(doc, "MỤC LỤC", nd.dau_muc, marker)
    marker.getparent().remove(marker)
    so_trang_dau_trang(doc, sec, hc)
    # tài liệu thuộc tính
    doc.core_properties.title = spec.get("trich_yeu", "")[:200]
    doc.core_properties.author = ""
    return doc


# ---------------------------------------------------------------- từ file mẫu của người dùng
def sinh_tu_file_mau(spec, mau_path):
    global FONT
    doc = Document(mau_path)
    ten_font = doc.styles["Normal"].font.name  # theo đúng font của file mẫu, không ép Times New Roman
    if ten_font:
        FONT = ten_font
    sec = doc.sections[-1]
    text_dxa = int((sec.page_width - sec.left_margin - sec.right_margin) / 635)
    ds = DanhSo(doc)
    nd = NoiDung(doc, ds, None, text_dxa, True, 11, False)
    # tìm đoạn đánh dấu
    marker = None
    for p in doc.paragraphs:
        if re.fullmatch(r"\s*\{\{\s*noi[_ ]?dung\s*\}\}\s*", p.text, flags=re.I):
            marker = p
            break
    if marker is None:
        # đoạn đánh dấu có thể bị tách run: thử so khớp theo toàn văn đoạn
        for p in doc.paragraphs:
            if chuan_hoa_khoa(p.text) == "noi_dung" and "{{" in p.text:
                marker = p
                break
    truoc = len(doc.element.body)
    # thân văn bản ngay trước sectPr
    nd.render(spec.get("noi_dung", []))
    body = doc.element.body
    children = list(body)
    co_sect = children[-1].tag == qn("w:sectPr")
    phan_moi = [e for e in children[truoc - (1 if co_sect else 0):] if e.tag != qn("w:sectPr")]
    if marker is not None:
        for e in phan_moi:
            marker._p.addprevious(e)
        marker._p.getparent().remove(marker._p)
        vi_tri = "đã chèn vào chỗ {{NOI_DUNG}} của file mẫu"
    else:
        vi_tri = "file mẫu không có {{NOI_DUNG}} nên nội dung được thêm vào cuối file"
    truong = {chuan_hoa_khoa(k): v for k, v in (spec.get("truong") or {}).items()}

    def tra(khoa):
        k = chuan_hoa_khoa(khoa)
        if k in truong:
            return truong[k]
        return None

    thay_cho_dien(doc, tra)
    return doc, vi_tri


# ---------------------------------------------------------------- chính
def ra_an_toan(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 2
    while os.path.exists(f"{base}_{i}{ext}"):
        i += 1
    return f"{base}_{i}{ext}"


def main():
    ap = argparse.ArgumentParser(description="Tạo file Word từ JSON nội dung")
    ap.add_argument("--noi-dung", help="file JSON mô tả nội dung")
    ap.add_argument("--ra", default="ket-qua/van-ban.docx", help="file Word kết quả")
    ap.add_argument("--mau-file", help="file .docx mẫu của người dùng (giữ nguyên style, đầu trang, logo)")
    ap.add_argument("--cac-loai", nargs="?", const="", metavar="LOAI",
                    help="liệt kê các loại văn bản, hoặc trường của một loại: --cac-loai thu-moi")
    a = ap.parse_args()
    import _loai_mo_rong as LP
    if a.cac_loai is not None:
        if a.cac_loai:
            print(LP.mo_ta(a.cac_loai))
        else:
            print("Loại cơ bản: " + ", ".join(LOAI_VAN_BAN))
            print("Loại thêm (gõ --cac-loai <tên> để xem trường):")
            print(LP.mo_ta())
        return
    if not a.noi_dung:
        ap.error("the following arguments are required: --noi-dung")
    try:
        with open(a.noi_dung, "r", encoding="utf-8-sig") as f:
            spec = json.load(f)
    except Exception as e:  # noqa: BLE001
        loi(f"Không đọc được {a.noi_dung}: {e}")
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    out = ra_an_toan(a.ra)
    if a.mau_file:
        if not os.path.exists(a.mau_file):
            loi(f"Không thấy file mẫu {a.mau_file}")
        doc, vt = sinh_tu_file_mau(spec, a.mau_file)
        print("Chế độ: theo file mẫu của người dùng,", vt)
    else:
        loai = spec.get("mau") or spec.get("loai") or "cong-van"
        if loai in LP.LOAI:
            try:
                doc = LP.sinh(spec, loai)
            except LP.LoiDuLieu as e:
                print(f"LỖI: dữ liệu chưa đủ hoặc sai cho loại '{loai}' ({LP.LOAI[loai]['ten']}). Hỏi người dùng, không tự bịa:")
                for m in e.args[0]:
                    print("  - " + m)
                sys.exit(2)
            print("Chế độ: mẫu dựng sẵn,", loai)
        else:
            if loai not in LOAI_VAN_BAN:
                loi(f"'mau' phải là một trong: {', '.join(list(LOAI_VAN_BAN) + list(LP.LOAI))}")
            doc = sinh_van_ban_dung_san(spec, loai)
            print("Chế độ: mẫu dựng sẵn,", loai)
    doc.core_properties.last_modified_by = ""
    doc.save(out)
    print("FILE RA:", out)
    print("Việc tiếp theo: chạy scripts/kiem_tra.py trên file này, chưa được báo xong khi chưa chạy.")


if __name__ == "__main__":
    main()
