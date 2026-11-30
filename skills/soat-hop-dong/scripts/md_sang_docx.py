# -*- coding: utf-8 -*-
"""Đổi báo cáo Markdown (.md) thành file Word (.docx) có đầu mục thật, danh sách thật và bảng không tràn.

  python scripts/md_sang_docx.py ket-qua/bao-cao-rui-ro.md ket-qua/bao-cao-rui-ro.docx
"""
import re
import sys

import _chung  # noqa: F401
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor


def font(r, size=None, bold=None, italic=None):
    r.font.name = "Times New Roman"
    rpr = r._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), "Times New Roman")
    if size:
        r.font.size = Pt(size)
    if bold is not None:
        r.font.bold = bold
    if italic is not None:
        r.font.italic = italic


def them_chu(p, text, size=12, italic=None):
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            font(p.add_run(part[2:-2]), size, True, italic)
        else:
            font(p.add_run(part), size, None, italic)


def main():
    if len(sys.argv) < 3:
        print("Cách dùng: python scripts/md_sang_docx.py vao.md ra.docx")
        sys.exit(2)
    src, out = sys.argv[1], sys.argv[2]
    lines = open(src, encoding="utf-8-sig").read().split("\n")
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2)
    n = doc.styles["Normal"]
    n.font.name = "Times New Roman"
    n.font.size = Pt(12)
    n.paragraph_format.space_after = Pt(4)
    for ten, sz in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        st = doc.styles[ten]
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), "Times New Roman")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(a)) is not None:
                del rf.attrib[qn(a)]
        st.paragraph_format.keep_with_next = True
    i = 0
    while i < len(lines):
        l = lines[i].rstrip()
        if not l.strip():
            i += 1
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", l)
        if m:
            doc.add_heading(m.group(2).strip(), level=len(m.group(1)))
        elif l.lstrip().startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            them_chu(p, l.lstrip().lstrip(">").strip(), 12, True)
        elif re.match(r"^\s*[-*]\s+", l):
            p = doc.add_paragraph(style="List Bullet")
            them_chu(p, re.sub(r"^\s*[-*]\s+", "", l))
        elif l.strip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            nc = max(len(r) for r in rows)
            tb = doc.add_table(rows=len(rows), cols=nc)
            tb.autofit = False
            total = int(Cm(16.6) / 635)
            w = total // nc
            tblpr = tb._tbl.tblPr
            bd = OxmlElement("w:tblBorders")
            for t in ("top", "left", "bottom", "right", "insideH", "insideV"):
                e = OxmlElement("w:" + t)
                e.set(qn("w:val"), "single")
                e.set(qn("w:sz"), "4")
                e.set(qn("w:space"), "0")
                e.set(qn("w:color"), "808080")
                bd.append(e)
            tblpr.append(bd)
            for e in tblpr.findall(qn("w:tblW")):
                tblpr.remove(e)
            tw = OxmlElement("w:tblW")
            tw.set(qn("w:w"), str(w * nc))
            tw.set(qn("w:type"), "dxa")
            tblpr.append(tw)
            lay = OxmlElement("w:tblLayout")
            lay.set(qn("w:type"), "fixed")
            tblpr.append(lay)
            for gc in tb._tbl.tblGrid.findall(qn("w:gridCol")):
                gc.set(qn("w:w"), str(w))
            for ri, r in enumerate(rows):
                tb.rows[ri]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
                if ri == 0:
                    tb.rows[ri]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
                for ci in range(nc):
                    c = tb.rows[ri].cells[ci]
                    c.width = Emu(w * 635)
                    them_chu(c.paragraphs[0], r[ci] if ci < len(r) else "", 11)
                    if ri == 0:
                        for run in c.paragraphs[0].runs:
                            run.font.bold = True
            doc.add_paragraph()
            continue
        else:
            p = doc.add_paragraph()
            them_chu(p, l.strip())
        i += 1
    doc.core_properties.author = ""
    doc.save(out)
    print("FILE RA:", out)


if __name__ == "__main__":
    main()
