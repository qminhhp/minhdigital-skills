# -*- coding: utf-8 -*-
"""Hàm dùng chung cho các script Word (đọc chữ, thay chỗ điền {{...}} kể cả khi Word tách thành nhiều run)."""
import sys
sys.dont_write_bytecode = True

import re
import sys
import unicodedata

from docx.oxml.ns import qn

try:  # in tiếng Việt đúng trên Windows lẫn Mac
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
MAU_CHO_DIEN = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


def bo_dau(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def chuan_hoa_khoa(s):
    """'Tên khách' -> 'ten_khach'. Dùng để ghép tên cột với tên chỗ điền."""
    s = bo_dau(s).lower().strip()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_")


def _doan_gan_nhat(el):
    p = el.getparent()
    while p is not None and p.tag != qn("w:p"):
        p = p.getparent()
    return p


def _cac_t_cua_doan(p):
    return [t for t in p.iter(qn("w:t")) if _doan_gan_nhat(t) is p]


def van_ban_doan(p):
    """Chữ của một đoạn (phần tử w:p), gồm cả tab và xuống dòng."""
    out = []
    for el in p.iter():
        if el.tag == qn("w:t") and _doan_gan_nhat(el) is p:
            out.append(el.text or "")
        elif el.tag == qn("w:tab") and _doan_gan_nhat(el) is p and el.getparent().tag == qn("w:r"):
            out.append("\t")
        elif el.tag in (qn("w:br"), qn("w:cr")) and _doan_gan_nhat(el) is p:
            out.append("\n")
    return "".join(out)


def cac_goc_xml(doc):
    """Thân văn bản + đầu trang + chân trang của mọi section."""
    goc = [doc.element.body]
    thay = set()
    for sec in doc.sections:
        for hf in (sec.header, sec.footer, sec.first_page_header, sec.first_page_footer,
                   sec.even_page_header, sec.even_page_footer):
            try:
                if hf is not None and not hf.is_linked_to_previous:
                    el = hf._element
                    if id(el) not in thay:
                        thay.add(id(el))
                        goc.append(el)
            except Exception:
                pass
    return goc


def moi_doan(doc):
    for g in cac_goc_xml(doc):
        for p in g.iter(qn("w:p")):
            yield p


def toan_van(doc):
    """Toàn bộ chữ trong file (thân, bảng, hộp chữ, đầu/chân trang)."""
    return "\n".join(van_ban_doan(p) for p in moi_doan(doc))


def tim_cho_dien(doc):
    """Trả về tập các khóa {{...}} còn trong file."""
    ks = set()
    for p in moi_doan(doc):
        for m in MAU_CHO_DIEN.finditer(van_ban_doan(p)):
            ks.add(m.group(1).strip())
    return ks


def _thay_trong_doan(p, tra_gia_tri):
    ts = _cac_t_cua_doan(p)
    full = "".join(t.text or "" for t in ts)
    if "{{" not in full:
        return 0
    kq = list(MAU_CHO_DIEN.finditer(full))
    if not kq:
        return 0
    bien = []
    pos = 0
    for t in ts:
        n = len(t.text or "")
        bien.append((pos, pos + n))
        pos += n
    texts = [t.text or "" for t in ts]
    da_thay = 0
    for m in reversed(kq):
        val = tra_gia_tri(m.group(1).strip())
        if val is None:
            continue
        val = str(val)
        s, e = m.span()
        dau = True
        for i, (a, b) in enumerate(bien):
            if b <= s or a >= e:
                continue
            ls, le = max(s, a) - a, min(e, b) - a
            if dau:
                texts[i] = texts[i][:ls] + val + texts[i][le:]
                dau = False
            else:
                texts[i] = texts[i][:ls] + texts[i][le:]
        da_thay += 1
    for t, new in zip(ts, texts):
        if (t.text or "") == new:
            continue
        t.set(XML_SPACE, "preserve")
        if "\n" in new:
            parts = new.split("\n")
            t.text = parts[0]
            prev = t
            from docx.oxml import OxmlElement
            for part in parts[1:]:
                br = OxmlElement("w:br")
                prev.addnext(br)
                nt = OxmlElement("w:t")
                nt.set(XML_SPACE, "preserve")
                nt.text = part
                br.addnext(nt)
                prev = nt
        else:
            t.text = new
    return da_thay


def thay_cho_dien(doc, tra_gia_tri, goc=None):
    """Thay mọi {{khoa}} bằng tra_gia_tri(khoa). Trả None nếu không biết khoa đó thì để nguyên.
    Xử lý cả khi {{ten_khach}} bị Word cắt thành nhiều đoạn chữ."""
    tong = 0
    if goc is None:
        goc = cac_goc_xml(doc)
    for g in goc:
        for p in g.iter(qn("w:p")):
            tong += _thay_trong_doan(p, tra_gia_tri)
    return tong


def thay_trong_phan_tu(phan_tu, tra_gia_tri):
    tong = 0
    for p in phan_tu.iter(qn("w:p")):
        tong += _thay_trong_doan(p, tra_gia_tri)
    return tong
