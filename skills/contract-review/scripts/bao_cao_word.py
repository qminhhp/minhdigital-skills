# -*- coding: utf-8 -*-
"""Báo cáo soát hợp đồng bằng Word: ô mức rủi ro tô màu (đỏ, vàng, xanh, xám), bảng so sánh ba bản, danh sách câu hỏi
mang đi hỏi người có chuyên môn.

  python scripts/bao_cao_word.py --checklist ket-qua/checklist-dich-vu.json --danh-gia ket-qua/danh-gia.json \
      --so-sanh-3 ket-qua/so-sanh-3-ban.json --ra ket-qua/bao-cao-soat-hop-dong.docx

danh-gia.json do trợ lý AI điền sau khi ĐỌC hợp đồng (xem danh-gia-mau-<loai>.json). Máy không tự đánh giá mức rủi ro.
Thiếu mục, mức không hợp lệ, mức Cao mà không có đề xuất, hay có viện dẫn số điều, số luật trong phần AI viết thì lệnh dừng
và nói rõ cần sửa gì (mã thoát 2).
"""
import sys
sys.dont_write_bytecode = True

import argparse
import re
from pathlib import Path

import _mo_rong_chung as C
import so_sanh as CB  # dùng lại cách định dạng chữ của báo cáo so sánh hai bản
import so_sanh_3_ban as S3
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor

MAU_QUA_LAI = "E6D9F2"
MAU_THAY_DOI = "EAF0F7"
MAU_LUU_Y = "FFF4CC"
MAU_TIEU_DE_BANG = "D9D9D9"
THU_TU_MUC = {m: i for i, m in enumerate(C.MUC)}

TIEU_DE = {
    "tom_tat": "Tóm tắt",
    "bang": "Bảng rủi ro theo từng điểm",
    "dieu_sua": "Rủi ro theo từng điều khách sửa",
    "so_sanh": "So sánh ba bản theo từng điều khoản",
    "hoi": "Câu hỏi mang đi hỏi người có chuyên môn",
    "hoi_them": "Câu hỏi thêm nếu cần",
    "tiep": "Việc cần làm tiếp",
    "khong_ap_dung": "Điểm không áp dụng cho hợp đồng này",
    "chua_kiem": "Phần chưa được kiểm",
}
LUU_Y_KHONG_THAY = ("Đây là bản đọc nhanh do chương trình và trợ lý AI hỗ trợ, không phải tư vấn pháp lý và không thay luật sư. "
                    "Hợp đồng giá trị lớn, có tranh chấp hoặc có điều khoản bất thường thì đưa người có chuyên môn xem trước khi ký.")
RE_VIEN_DAN = re.compile(r"\d+/\d{4}/[A-ZĐ0-9-]+|(Bộ luật|Luật|Nghị định|Thông tư|Nghị quyết)[^.\n]{0,70}\bĐiều\s+\d+|\bĐiều\s+\d+[^.\n]{0,40}(Bộ luật|Luật|Nghị định|Thông tư|Nghị quyết)")


def loi(msg_ds):
    print("LỖI: báo cáo chưa làm được, cần sửa danh-gia.json:")
    for m in msg_ds:
        print("  - " + m)
    print("Sửa xong chạy lại đúng lệnh này.")
    sys.exit(2)


# ---------------------------------------------------------------- hàm định dạng Word
def dxa(cm):
    return int(cm * 567)


def to_mau(cell, hex_):
    tcpr = cell._tc.get_or_add_tcPr()
    for e in tcpr.findall(qn("w:shd")):
        tcpr.remove(e)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_)
    tcpr.append(shd)


def chay(p, text, size=10, bold=None, italic=None, mau=None, gach=None, gach_chan=None):
    r = p.add_run(text)
    CB.font_run(r, size, bold, italic, mau, gach, gach_chan)
    return r


def bang_co_dinh(doc, so_hang, rong_cm):
    """Bảng có viền, cột cố định đúng bề rộng (không tràn lề), hàng đầu lặp lại ở mỗi trang."""
    rong = [dxa(x) for x in rong_cm]
    tb = doc.add_table(rows=so_hang, cols=len(rong))
    tb.alignment = WD_TABLE_ALIGNMENT.LEFT
    tb.autofit = False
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
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(sum(rong)))
    w.set(qn("w:type"), "dxa")
    tblpr.append(w)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblpr.append(lay)
    for gc, d in zip(tb._tbl.tblGrid.findall(qn("w:gridCol")), rong):
        gc.set(qn("w:w"), str(d))
    for row in tb.rows:
        for c, d in zip(row.cells, rong):
            c.width = Emu(d * 635)
    tb.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    return tb


def dau_hang(tb, tieu_de):
    for j, h in enumerate(tieu_de):
        c = tb.rows[0].cells[j]
        chay(c.paragraphs[0], h, 10, True)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        to_mau(c, MAU_TIEU_DE_BANG)


def khong_cat_hang(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def tao_doc():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2)
    sec.top_margin = sec.bottom_margin = Cm(2)
    n = doc.styles["Normal"]
    n.font.name = "Times New Roman"
    n.font.size = Pt(11)
    n.paragraph_format.space_after = Pt(4)
    for ten, sz in (("Heading 1", 18), ("Heading 2", 14)):
        st = doc.styles[ten]
        st.font.name = "Times New Roman"
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(k), "Times New Roman")
        for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(k)) is not None:
                del rf.attrib[qn(k)]
        st.paragraph_format.keep_with_next = True
    so_trang_chan(sec)
    return doc


def so_trang_chan(sec):
    f = sec.footer.paragraphs[0]
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for typ, txt in (("begin", None), ("instr", " PAGE "), ("end", None)):
        r = f.add_run()
        if typ == "instr":
            it = OxmlElement("w:instrText")
            it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            it.text = txt
            r._r.append(it)
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), typ)
            r._r.append(fc)


def doi_huong(doc, ngang):
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    if ngang:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21)
        sec.left_margin = sec.right_margin = Cm(2)
    else:
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2)
    sec.top_margin = sec.bottom_margin = Cm(2)
    return sec


def khung_luu_y(doc, text, rong_cm=17.0):
    tb = bang_co_dinh(doc, 1, [rong_cm])
    c = tb.rows[0].cells[0]
    to_mau(c, MAU_LUU_Y)
    chay(c.paragraphs[0], text, 10.5, italic=True)
    doc.add_paragraph()


# ---------------------------------------------------------------- phần so sánh ba bản
def ghi_o_phien_ban(cell, r, k):
    """Ghi chữ của đoạn r ở bản k (0 gốc, 1 lần 1, 2 lần 2) vào ô; chỗ bỏ gạch đỏ, chỗ thêm gạch xanh."""
    van = (r["ban_goc"], r["lan_1"], r["lan_2"])[k]
    p = cell.paragraphs[0]
    if van is None:
        truoc = None if k == 0 else (r["ban_goc"], r["lan_1"])[k - 1]
        chay(p, "(bỏ)" if truoc is not None else "(không có)", 9.5, italic=True)
        return
    if k == 0:
        chay(p, van, 9.5)
        return
    chi_tiet = r["chi_tiet_goc_lan_1"] if k == 1 else r["chi_tiet_lan_1_lan_2"]
    truoc = r["ban_goc"] if k == 1 else r["lan_1"]
    if chi_tiet:
        for loai, t in chi_tiet:
            if loai == "giu":
                chay(p, t, 9.5)
            elif loai == "bo":
                chay(p, t, 9.5, mau=RGBColor(0xC0, 0, 0), gach=True)
            else:
                chay(p, t, 9.5, mau=RGBColor(0, 0x80, 0), gach_chan=True)
    elif truoc is None:   # đoạn mới thêm vào
        chay(p, van, 9.5, mau=RGBColor(0, 0x80, 0), gach_chan=True)
    else:
        chay(p, van, 9.5)


def dong_hien_muc(kq, m):
    hs = {r["id"]: r for r in kq["hang"]}
    return [hs[i] for i in m["hang"] if hs[i]["thay_doi"] or hs[i].get("la_tieu_de")]


def them_so_sanh_3(doc, kq):
    ten = kq["phien_ban"]
    dv = kq.get("don_vi", "đoạn")
    doc.add_heading(TIEU_DE["so_sanh"], level=2)
    p = doc.add_paragraph()
    chay(p, f"Bản gốc (mình gửi): {ten[0]}. Khách sửa lần 1: {ten[1]}. Khách sửa lần 2: {ten[2]}.", 10.5)
    p = doc.add_paragraph()
    chay(p, f"{kq['cau_tong_quat']} Chỗ khách sửa rồi sửa lại: {kq['tong_qua_lai']} {dv} (ô tô tím).", 10.5, True)
    if kq.get("che_do") == "dieu":
        p = doc.add_paragraph()
        chay(p, f"Mỗi điều là một dòng của bảng, tiêu đề điều và các đoạn của điều nằm chung để đọc liền mạch ba bản. "
                f"Trong các điều có đổi, {kq['tong_doan_thay_doi']} trên {kq['tong_hang']} đoạn có đổi.", 10)
    p = doc.add_paragraph()
    chay(p, "Chữ ", 9.5, True)
    chay(p, "bị bỏ", 9.5, mau=RGBColor(0xC0, 0, 0), gach=True)
    chay(p, " và ", 9.5)
    chay(p, "thêm vào", 9.5, mau=RGBColor(0, 0x80, 0), gach_chan=True)
    chay(p, ": cột Lần 1 so với bản gốc, cột Lần 2 so với Lần 1.", 9.5)
    doi = [m for m in kq["muc"] if m["thay_doi"]]
    if not doi:
        doc.add_paragraph("Ba bản giống hệt nhau về chữ.")
        return
    dong_cua = [dong_hien_muc(kq, m) for m in doi]
    tong_dong = sum(len(d) for d in dong_cua)
    tb = bang_co_dinh(doc, 1 + tong_dong, [1.9, 2.8, 5.9, 5.9, 5.9, 3.3])
    dau_hang(tb, ["Điều", "Nội dung điều", "Bản gốc", "Lần 1", "Lần 2", "Diễn biến"])
    vi_tri = 1
    for m, dong in zip(doi, dong_cua):
        dau = tb.rows[vi_tri]
        for k, r in enumerate(dong):
            row = tb.rows[vi_tri + k]
            khong_cat_hang(row)
            for v in (0, 1, 2):
                ghi_o_phien_ban(row.cells[2 + v], r, v)
        c = dau.cells
        chay(c[0].paragraphs[0], m["nhan_ngan"], 9.5, True)
        chay(c[1].paragraphs[0], m["tieu_de_ngan"] or m["dieu"], 9)
        chay(c[5].paragraphs[0], m["nhan"], 9, True)
        ko_doi = m["so_doan"] - sum(1 for r in dong if not r.get("la_tieu_de")) - sum(1 for r in dong if r.get("la_tieu_de"))
        if ko_doi > 0:
            chay(c[5].add_paragraph(), f"(còn {ko_doi} đoạn khác trong điều không đổi)", 8.5, italic=True)
        if len(dong) > 1:   # gộp ô Số, Điều khoản, Diễn biến theo chiều dọc để cả điều là một khối
            for col in (0, 1, 5):
                a = tb.rows[vi_tri].cells[col]
                b = tb.rows[vi_tri + len(dong) - 1].cells[col]
                a.merge(b)
        to_mau(tb.rows[vi_tri].cells[5], MAU_QUA_LAI if m["qua_lai"] else MAU_THAY_DOI)
        for k in range(len(dong) - 1):   # giữ cả điều trên một trang: các dòng trừ dòng cuối dính với dòng sau
            for cell in tb.rows[vi_tri + k].cells:
                for par in cell.paragraphs:
                    par.paragraph_format.keep_with_next = True
        vi_tri += len(dong)


def ghi_so_sanh_rieng(kq, path):
    doc = tao_doc()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(29.7), Cm(21)
    doc.add_heading("So sánh ba bản hợp đồng", level=1)
    khung_luu_y(doc, "So sánh tự động bằng chương trình, không phải tư vấn pháp lý và không thay luật sư.", 25.7)
    them_so_sanh_3(doc, kq)
    doc.core_properties.author = ""
    doc.save(str(path))


# ---------------------------------------------------------------- kiểm danh-gia.json
def la_khong_ap_dung(d):
    return bool(d) and d.get("khong_ap_dung") is True


def kiem_danh_gia(cl, dg, ss=None):
    loi_ds = []
    muc = dg.get("muc") or {}
    ma_cl = [m["ma"] for m in cl["muc"]]
    trang_thai = {m["ma"]: m["trang_thai"] for m in cl["muc"]}
    thieu = [m for m in ma_cl if m not in muc]
    if thieu:
        loi_ds.append(f"thiếu {len(thieu)} mục chưa đánh giá: " + ", ".join(thieu[:6]) + ("..." if len(thieu) > 6 else ""))
    la = [m for m in muc if m not in ma_cl]
    if la:
        loi_ds.append("mã mục không có trong checklist: " + ", ".join(la[:6]))
    for m in ma_cl:
        d = muc.get(m)
        if not d:
            continue
        if la_khong_ap_dung(d):
            if len(str(d.get("ly_do", "")).split()) < 3:
                loi_ds.append(f"{m}: đánh dấu không áp dụng thì phải có ly_do (vài chữ, ví dụ vì sao điểm này không hợp loại hợp đồng)")
            if trang_thai.get(m) == "co-dau-hieu-xau":
                loi_ds.append(f"{m}: máy thấy dấu hiệu bất lợi ở điểm này nên không được đánh dấu không áp dụng; đọc lại rồi chấm mức")
            if RE_VIEN_DAN.search(str(d.get("ly_do", ""))):
                loi_ds.append(f"{m}: ly_do có viện dẫn số điều hoặc số luật")
            continue
        if d.get("muc") not in C.MUC:
            loi_ds.append(f"{m}: mức '{d.get('muc')}' không hợp lệ, chỉ nhận " + ", ".join(C.MUC) + ' (hoặc {"khong_ap_dung": true, "ly_do": "..."})')
            continue
        if not str(d.get("hop_dong_ghi", "")).strip():
            loi_ds.append(f"{m}: thiếu hop_dong_ghi (hợp đồng ghi gì, hoặc 'không thấy')")
        if d["muc"] == "Cao" and len(str(d.get("de_xuat", "")).split()) < 3:
            loi_ds.append(f"{m}: mức Cao nhưng chưa có đề xuất cụ thể")
        if d["muc"] == "Cao" and not d.get("giu_cau_mau") and not any(str(x).strip() for x in (d.get("cau_hoi") or [])):
            loi_ds.append(f"{m}: mức Cao nhưng chưa có câu hỏi riêng (cau_hoi) và chưa chọn giữ câu mẫu của checklist (\"giu_cau_mau\": true)")
        for k in ("vi_sao", "de_xuat"):
            if RE_VIEN_DAN.search(str(d.get(k, ""))):
                loi_ds.append(f"{m}: phần '{k}' có viện dẫn số điều hoặc số luật. Bỏ đi, chuyển thành câu hỏi cho người có chuyên môn")
        for q in d.get("cau_hoi", []) or []:
            if RE_VIEN_DAN.search(str(q)):
                loi_ds.append(f"{m}: câu hỏi có viện dẫn số điều hoặc số luật")
    # đánh giá từng điều khách sửa
    dieu = dg.get("dieu") or {}
    if ss is None:
        if dieu:
            loi_ds.append("danh-gia.json có mục dieu nhưng chạy không có --so-sanh-3; thêm --so-sanh-3 hoặc bỏ mục dieu")
    else:
        can = {m["khoa"]: m for m in ss["muc"] if m["thay_doi"]}
        thieu_d = [f"{m['nhan_ngan']} (khóa \"{k}\", {m['dieu'][:40]})" for k, m in can.items() if k not in dieu]
        if thieu_d:
            loi_ds.append(f"chưa đánh giá {len(thieu_d)} điều khách đã sửa: " + "; ".join(thieu_d[:5]) + ("..." if len(thieu_d) > 5 else "") +
                          ". Thêm vào mục dieu của danh-gia.json (muc, nhan_xet, de_xuat, cau_hoi)")
        for k in dieu:
            if k not in can:
                loi_ds.append(f"dieu '{k}': không có điều nào đổi mang khóa {k} trong so-sanh-3-ban.json (khóa hợp lệ: " + ", ".join(can) + ")")
        for k, d in dieu.items():
            if k not in can:
                continue
            ten = f"dieu {can[k]['nhan_ngan']} (khóa \"{k}\")"
            if d.get("muc") not in ("Cao", "Trung bình", "Thấp"):
                loi_ds.append(f"{ten}: mức '{d.get('muc')}' không hợp lệ, chỉ nhận Cao, Trung bình, Thấp (mức rủi ro cho bên mình)")
                continue
            if len(str(d.get("nhan_xet", "")).split()) < 3:
                loi_ds.append(f"{ten}: thiếu nhan_xet (khách đổi gì và ảnh hưởng gì tới bên mình)")
            if d["muc"] == "Cao" and len(str(d.get("de_xuat", "")).split()) < 3:
                loi_ds.append(f"{ten}: mức Cao nhưng chưa có đề xuất cụ thể")
            if d["muc"] in ("Cao", "Trung bình"):   # điều khách sửa mức Cao hoặc Trung bình bắt buộc có câu hỏi riêng nêu số điều và số liệu
                qs = [str(x) for x in (d.get("cau_hoi") or []) if str(x).strip()]
                co_so = any(can[k]["so"][v] for v in ("ban_goc", "lan_1", "lan_2"))
                if not qs:
                    loi_ds.append(f"{ten}: mức {d['muc']} nhưng chưa có câu hỏi riêng (cau_hoi). Viết ít nhất một câu nêu số điều và số liệu")
                else:
                    if k.isdigit() and not any(f"Điều {k}" in q for q in qs):
                        loi_ds.append(f"{ten}: câu hỏi riêng phải nêu rõ số điều (ví dụ 'Điều {k} ...')")
                    if co_so and not any(re.search(r"\d", re.sub(r"Điều\s+\d+", "", q)) for q in qs):
                        loi_ds.append(f"{ten}: câu hỏi riêng phải nêu số liệu (điều này có số liệu thay đổi qua các bản)")
            for ma in d.get("diem_checklist") or []:
                if ma not in ma_cl:
                    loi_ds.append(f"{ten}: diem_checklist có mã '{ma}' không có trong checklist")
            for t in [d.get("nhan_xet", ""), d.get("de_xuat", "")] + list(d.get("cau_hoi") or []):
                if RE_VIEN_DAN.search(str(t)):
                    loi_ds.append(f"{ten}: có viện dẫn số điều hoặc số luật")
                    break
    if dg.get("ngay_soat"):
        try:
            C.dinh_dang_ngay(dg["ngay_soat"])
        except ValueError as e:
            loi_ds.append("ngay_soat: " + str(e))
    ts = dg.get("tom_tat") or []
    if not ts or not any(str(x).strip() for x in ts):
        loi_ds.append("chưa có tom_tat (3 đến 5 dòng)")
    for x in ts:
        if RE_VIEN_DAN.search(str(x)):
            loi_ds.append("tom_tat có viện dẫn số điều hoặc số luật")
    for q in dg.get("cau_hoi_them", []) or []:
        if RE_VIEN_DAN.search(str(q.get("cau_hoi", q) if isinstance(q, dict) else q)):
            loi_ds.append("cau_hoi_them có viện dẫn số điều hoặc số luật")
    tat = json_text(dg)
    if re.search(r"<<|>>|\bTODO\b|\[điền", tat, re.I):
        loi_ds.append("còn chỗ giữ chỗ chưa điền (<<...>>, TODO)")
    return loi_ds


def json_text(o):
    import json
    return json.dumps(o, ensure_ascii=False)


# ---------------------------------------------------------------- dựng báo cáo
def chuan_cau_hoi(q):
    return re.sub(r"[\W_]+", " ", C.chuan_dau(q)).strip()


def bo_trung(ds, da_co):
    """Bỏ câu trùng (so sau khi chuẩn hoá: chữ thường, bỏ dấu câu; giống từ 90% trở lên cũng coi là trùng).
    da_co là list câu đã chuẩn hoá của các phần trước, được cập nhật."""
    import difflib
    ra = []
    for q, diem, mu, nguoi in ds:
        k = chuan_cau_hoi(q)
        if not k:
            continue
        if any(k == x or difflib.SequenceMatcher(None, k, x, autojunk=False).ratio() >= 0.9 for x in da_co):
            continue
        da_co.append(k)
        ra.append((q, diem, mu, nguoi))
    return ra


def gom_nhom(ds):
    nhom = {}
    for q, diem, mu, nguoi in ds:
        nhom.setdefault(nguoi, []).append((q, diem, mu))
    thu_tu = ["luật sư", "kế toán hoặc tư vấn thuế", "tư vấn bảo hiểm"]
    return [(k, nhom[k]) for k in thu_tu + [x for x in nhom if x not in thu_tu] if k in nhom]


def cau_hoi_hai_phan(cl, dg, ss):
    """Trả (câu hỏi chính, câu hỏi thêm), mỗi phần là list (người cần hỏi, [(câu, điểm, mức)]).
    Chính: câu riêng do trợ lý viết cho điều khách sửa mức Cao hoặc Trung bình; câu riêng của điểm mức Cao hoặc Trung bình; câu mẫu của checklist
    chỉ khi trợ lý chọn giữ ("giu_cau_mau": true) cho điểm mức Cao hoặc Trung bình; câu trong cau_hoi_them.
    Thêm: mọi câu của điều hoặc điểm mức Thấp hay không có điều khoản, và câu mẫu của checklist mà trợ lý không chọn giữ.
    Điểm đánh dấu không áp dụng không sinh câu hỏi. Câu trùng chỉ giữ một."""
    muc = dg["muc"]
    chinh, them = [], []
    if ss:
        dieu = dg.get("dieu") or {}
        for m in ss["muc"]:
            d = dieu.get(m.get("khoa"))
            if not m["thay_doi"] or not d:
                continue
            dich = chinh if d["muc"] in ("Cao", "Trung bình") else them
            for q in d.get("cau_hoi") or []:
                if str(q).strip():
                    dich.append((str(q), "điều khách sửa: " + m["nhan_ngan"], d["muc"], d.get("ai_hoi") or "luật sư"))
    for m in cl["muc"]:
        d = muc[m["ma"]]
        if la_khong_ap_dung(d):
            continue
        own = [str(x) for x in (d.get("cau_hoi") or []) if str(x).strip()]
        mau = list(m["hoi"])
        quan_trong = d["muc"] in ("Cao", "Trung bình")
        for q in own:
            (chinh if quan_trong else them).append((q, m["nhom"], d["muc"], m["ai_hoi"]))
        for q in mau:
            (chinh if quan_trong and d.get("giu_cau_mau") else them).append((q, m["nhom"], d["muc"], m["ai_hoi"]))
    for q in dg.get("cau_hoi_them") or []:
        if isinstance(q, dict):
            chinh.append((q.get("cau_hoi", ""), q.get("lien_quan", ""), "", q.get("ai_hoi", "luật sư")))
        else:
            chinh.append((str(q), "", "", "luật sư"))
    da_co = []
    chinh = bo_trung(chinh, da_co)
    them = bo_trung(them, da_co)
    return gom_nhom(chinh), gom_nhom(them)


def ghi_cau_hoi(doc, nhom_ds, n0):
    n = n0
    for nhom, qs in nhom_ds:
        p = doc.add_paragraph()
        chay(p, "Hỏi " + nhom, 11, True)
        p.paragraph_format.keep_with_next = True
        for q, diem, mu in qs:
            n += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.first_line_indent = Cm(-0.8)
            chay(p, f"{n}. ", 10.5, True)
            chay(p, q, 10.5)
            if diem and diem != "Chung":
                chay(p, f"  (về: {diem}" + (f"; mức {mu}" if mu else "") + ")", 9, italic=True)
    return n


def them_bang_dieu_sua(doc, dg, ss):
    doc.add_heading(TIEU_DE["dieu_sua"], level=2)
    p = doc.add_paragraph()
    chay(p, f"Mỗi điều khách đã sửa có một dòng, xếp theo số điều tăng dần, mức rủi ro tính cho bên mình ({dg.get('ben_minh') or 'chưa ghi'}), do trợ lý AI đánh giá sau khi đọc điều đó. "
            "Điều không thuộc điểm checklist nào vẫn nằm ở bảng này. Màu: đỏ là Cao, vàng là Trung bình, xanh là Thấp.", 10, italic=True)
    ds = [m for m in ss["muc"] if m["thay_doi"]]   # thứ tự trong hợp đồng = số điều tăng dần
    tb = bang_co_dinh(doc, 1 + len(ds), [1.9, 3.4, 2.1, 5.1, 4.5])
    dau_hang(tb, ["Điều", "Nội dung điều khách sửa", "Mức rủi ro", "Khách đổi gì, ảnh hưởng gì", "Đề xuất"])
    for i, m in enumerate(ds, start=1):
        d = dg["dieu"][m["khoa"]]
        row = tb.rows[i]
        khong_cat_hang(row)
        c = row.cells
        chay(c[0].paragraphs[0], m["nhan_ngan"], 9.5, True)
        chay(c[1].paragraphs[0], m["tieu_de_ngan"] or m["dieu"], 9.5)
        chay(c[1].add_paragraph(), m["nhan"], 8.5, italic=True)
        chay(c[2].paragraphs[0], d["muc"], 10, True)
        c[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        to_mau(c[2], C.MAU_MUC[d["muc"]])
        chay(c[3].paragraphs[0], str(d["nhan_xet"]).strip(), 9.5)
        if d.get("diem_checklist"):
            chay(c[3].add_paragraph(), "Liên quan điểm: " + ", ".join(d["diem_checklist"]), 8, italic=True)
        chay(c[4].paragraphs[0], (str(d.get("de_xuat") or "").strip() or "Không cần đề xuất riêng."), 9.5)
    doc.add_paragraph()


def dung_bao_cao(cl, dg, ss, path):
    doc = tao_doc()
    muc = dg["muc"]
    ap_dung = [m for m in cl["muc"] if not la_khong_ap_dung(muc[m["ma"]])]
    khong_ap = [m for m in cl["muc"] if la_khong_ap_dung(muc[m["ma"]])]
    doc.add_heading("Báo cáo soát hợp đồng", level=1)
    for nhan, gt in (("Loại hợp đồng", cl["ten_loai"]), ("Hợp đồng", cl["hop_dong"]), ("Bên của bạn", dg.get("ben_minh") or cl.get("ben_minh") or "(chưa ghi)"),
                     ("Ngày soát", C.dinh_dang_ngay(dg.get("ngay_soat") or cl["ngay"]))):
        p = doc.add_paragraph()
        chay(p, nhan + ": ", 11, True)
        chay(p, gt, 11)
    khung_luu_y(doc, LUU_Y_KHONG_THAY)

    # tóm tắt + bảng đếm mức
    doc.add_heading(TIEU_DE["tom_tat"], level=2)
    for t in dg["tom_tat"]:
        if str(t).strip():
            p = doc.add_paragraph(style="List Bullet")
            chay(p, str(t).strip(), 11)
    dem = {m: 0 for m in C.MUC}
    for m in ap_dung:
        dem[muc[m["ma"]]["muc"]] += 1
    tb = bang_co_dinh(doc, 2, [4.25] * 4)
    for j, m in enumerate(C.MUC):
        c0, c1 = tb.rows[0].cells[j], tb.rows[1].cells[j]
        chay(c0.paragraphs[0], m, 10.5, True)
        c0.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        to_mau(c0, C.MAU_MUC[m])
        chay(c1.paragraphs[0], str(dem[m]), 12, True)
        c1.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if khong_ap:
        p = doc.add_paragraph()
        chay(p, f"Bảng đếm tính {len(ap_dung)} điểm áp dụng; {len(khong_ap)} điểm không áp dụng được liệt kê ở cuối báo cáo.", 9.5, italic=True)
    else:
        doc.add_paragraph()

    # điều khách sửa -> điểm checklist do trợ lý chỉ định
    gan = {}
    for k, d in (dg.get("dieu") or {}).items():
        for ma in d.get("diem_checklist") or []:
            gan.setdefault(ma, []).append(k)
    nhan_dieu_ss = {m["khoa"]: m for m in (ss or {}).get("muc", [])}

    # bảng rủi ro
    doc.add_heading(TIEU_DE["bang"], level=2)
    p = doc.add_paragraph()
    chay(p, "Mức rủi ro do trợ lý AI đánh giá sau khi đọc hợp đồng. Màu: đỏ là Cao, vàng là Trung bình, xanh là Thấp, xám là Không có điều khoản.", 10, italic=True)
    muc_ds = sorted(ap_dung, key=lambda m: (THU_TU_MUC[muc[m["ma"]]["muc"]], cl["muc"].index(m)))
    tb = bang_co_dinh(doc, 1 + len(muc_ds), [1.1, 3.0, 2.1, 3.8, 3.7, 3.3])
    dau_hang(tb, ["STT", "Điểm cần xem", "Mức rủi ro", "Hợp đồng ghi gì", "Vì sao đáng lo", "Đề xuất"])
    for i, m in enumerate(muc_ds, start=1):
        d = muc[m["ma"]]
        row = tb.rows[i]
        khong_cat_hang(row)
        c = row.cells
        chay(c[0].paragraphs[0], str(i), 9.5)
        chay(c[1].paragraphs[0], m["nhom"], 9.5, True)
        chay(c[1].add_paragraph(), m["diem"], 9)
        chay(c[1].add_paragraph(), "(" + m["ma"] + ")", 7)
        chay(c[2].paragraphs[0], d["muc"], 10, True)
        c[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        to_mau(c[2], C.MAU_MUC[d["muc"]])
        chay(c[3].paragraphs[0], str(d["hop_dong_ghi"]).strip(), 9.5)
        for k in gan.get(m["ma"], []):
            mm = nhan_dieu_ss.get(k)
            if mm:
                chay(c[3].add_paragraph(), f"Qua ba bản, {mm['nhan_ngan']}: {mm['nhan']}", 8.5, italic=True)
        chay(c[4].paragraphs[0], (str(d.get("vi_sao") or "").strip() or m["vi_sao"]), 9.5)
        chay(c[5].paragraphs[0], (str(d.get("de_xuat") or "").strip() or "Chưa có đề xuất riêng."), 9.5)

    # từng điều khách sửa
    if ss:
        them_bang_dieu_sua(doc, dg, ss)

    # ba bản: trang ngang
    if ss and ss.get("so_ban", 3) == 3:
        doi_huong(doc, True)
        them_so_sanh_3(doc, ss)
        doi_huong(doc, False)
    else:
        doc.add_paragraph()

    # câu hỏi
    doc.add_heading(TIEU_DE["hoi"], level=2)
    p = doc.add_paragraph()
    chay(p, "Mang danh sách này đi hỏi người có chuyên môn trước khi ký. Gồm câu riêng cho các điều khách sửa mức Cao, Trung bình và câu của điểm mức Cao, Trung bình mà trợ lý chọn giữ; mỗi câu ghi rõ điểm nào và mức rủi ro.", 10.5, italic=True)
    chinh, them = cau_hoi_hai_phan(cl, dg, ss)
    n = ghi_cau_hoi(doc, chinh, 0)
    n_them = 0
    if them:
        doc.add_heading(TIEU_DE["hoi_them"], level=3)
        p = doc.add_paragraph()
        chay(p, "Câu của điều hoặc điểm mức Thấp hay không có điều khoản, và câu mẫu của checklist. Hỏi nếu còn thời gian hoặc nếu người có chuyên môn thấy cần.", 10, italic=True)
        n_them = ghi_cau_hoi(doc, them, n) - n

    # việc tiếp
    doc.add_heading(TIEU_DE["tiep"], level=2)
    cao = [m for m in ap_dung if muc[m["ma"]]["muc"] == "Cao"]
    dieu_cao = [k for k, d in (dg.get("dieu") or {}).items() if d["muc"] == "Cao"]
    tiep = list(dg.get("viec_tiep") or [])
    if not tiep:
        if dieu_cao:
            tiep.append(f"Gửi lại bên kia đề xuất cho {len(dieu_cao)} điều khách sửa ở mức Cao: " + "; ".join(m["nhan_ngan"] for m in (ss or {}).get("muc", []) if m["khoa"] in dieu_cao) + ".")
        if cao:
            tiep.append(f"Gửi lại bên kia đề xuất cho {len(cao)} điểm mức Cao trước: " + "; ".join(m["nhom"] for m in cao[:6]) + ".")
        tiep.append(f"Mang {n} câu hỏi ở trên cho người có chuyên môn, nhất là các điểm mức Cao.")
        if ss and ss["tong_qua_lai"]:
            tiep.append(f"Hỏi bên kia vì sao {ss['tong_qua_lai']} {ss.get('don_vi', 'chỗ')} bị sửa rồi sửa lại (ô tô tím trong bảng so sánh ba bản).")
    for t in tiep:
        chay(doc.add_paragraph(style="List Bullet"), str(t), 11)

    # điểm không áp dụng
    if khong_ap:
        doc.add_heading(TIEU_DE["khong_ap_dung"], level=2)
        p = doc.add_paragraph()
        chay(p, "Trợ lý AI đánh dấu các điểm sau không hợp với loại hợp đồng này nên không chấm mức và không sinh câu hỏi.", 10, italic=True)
        for m in khong_ap:
            p = doc.add_paragraph(style="List Bullet")
            chay(p, f"{m['nhom']} ({m['ma']}): ", 10.5, True)
            chay(p, str(muc[m["ma"]]["ly_do"]).strip(), 10.5)

    # phần chưa kiểm
    doc.add_heading(TIEU_DE["chua_kiem"], level=2)
    for t in ("Checklist trong báo cáo này viết từ thực hành thông thường, không viện dẫn số điều, số luật. Phần luật chưa được người có chuyên môn kiểm.",
              "Máy chỉ lọc bằng từ khóa và so chữ. Mức rủi ro và đề xuất do trợ lý AI viết sau khi đọc hợp đồng; người ký phải tự đọc lại toàn văn.",
              "Báo cáo không thay luật sư."):
        chay(doc.add_paragraph(style="List Bullet"), t, 11)
    doc.core_properties.author = ""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    return dem, n, n_them


def main():
    ap = argparse.ArgumentParser(description="Báo cáo soát hợp đồng bằng Word, tô màu theo mức rủi ro")
    ap.add_argument("--checklist", required=True, help="checklist-<loai>.json do checklist_hd.py tạo")
    ap.add_argument("--danh-gia", required=True, help="danh-gia.json do trợ lý AI điền")
    ap.add_argument("--so-sanh-3", help="so-sanh-3-ban.json (nếu có, báo cáo có thêm bảng so ba bản)")
    ap.add_argument("--ra", default="ket-qua/bao-cao-soat-hop-dong.docx")
    a = ap.parse_args()
    for t in (a.checklist, a.danh_gia):
        if not Path(t).is_file():
            print(f"LỖI: không thấy {t}.")
            if t == a.danh_gia:
                print("Chép danh-gia-mau-<loai>.json (cạnh checklist) thành danh-gia.json rồi điền đủ mọi mục.")
            else:
                print("Chạy checklist_hd.py trước.")
            sys.exit(2)
    cl = C.doc_json(a.checklist)
    dg = C.doc_json(a.danh_gia)
    ss = C.doc_json(a.so_sanh_3) if a.so_sanh_3 else None
    if a.so_sanh_3 and not Path(a.so_sanh_3).is_file():
        print(f"LỖI: không thấy {a.so_sanh_3}.")
        sys.exit(2)
    ds = kiem_danh_gia(cl, dg, ss)
    if ds:
        loi(ds)
    dem, n, n_them = dung_bao_cao(cl, dg, ss, a.ra)
    print("Đã tạo báo cáo:", a.ra)
    print("  Mức rủi ro: " + ", ".join(f"{m} {dem[m]}" for m in C.MUC) + f". Câu hỏi mang đi hỏi: {n}" + (f", câu hỏi thêm nếu cần: {n_them}" if n_them else "") + ".")
    if ss:
        print(f"  Điều khách sửa đã đánh giá: {len(dg.get('dieu') or {})}.")
    C.in_buoc_tiep(C.lenh("kiem_bao_cao_word.py", "--bao-cao", a.ra, "--checklist", a.checklist, "--danh-gia", a.danh_gia,
                          *(["--so-sanh-3", a.so_sanh_3] if a.so_sanh_3 else [])))


if __name__ == "__main__":
    main()
