# -*- coding: utf-8 -*-
"""Sáu mẫu báo giá Word theo ngành, tạo bằng mã (python-docx). Mỗi mẫu có cột và mục khác nhau.

Quy ước chỗ điền trong mẫu (người dùng sửa mẫu trong Word thoải mái, chỉ giữ nguyên các {{...}}):
  {{ten_truong}}      điền theo cột của khách hoặc giá trị máy tính sẵn
  {{nhom:ten}}        đặt trong MỘT hàng của bảng: hàng đó là hàng mẫu, máy nhân ra cho từng dòng hàng thuộc nhóm `ten`
  {{co:chiet_khau}}   đặt đầu một hàng hoặc một đoạn: chỉ giữ lại khi khách có chiết khấu
"""
import sys
sys.dont_write_bytecode = True

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PHONG = "Times New Roman"
L, C, R = WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT


# ---------------------------------------------------------------- đồ nghề nhỏ
def _phong(run, co=None, dam=None, nghieng=None, mau=None):
    run.font.name = PHONG
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(k), PHONG)
    if co:
        run.font.size = Pt(co)
    if dam is not None:
        run.bold = dam
    if nghieng is not None:
        run.italic = nghieng
    if mau:
        run.font.color.rgb = RGBColor.from_string(mau)


def _doan(doc_or_cell, text="", co=10.5, dam=False, can=L, nghieng=False, mau=None, truoc=0, sau=2, dau=False):
    p = doc_or_cell.paragraphs[0] if dau else doc_or_cell.add_paragraph()
    p.alignment = can
    p.paragraph_format.space_before = Pt(truoc)
    p.paragraph_format.space_after = Pt(sau)
    if text != "":
        _phong(p.add_run(text), co=co, dam=dam, nghieng=nghieng, mau=mau)
    else:  # đoạn trống chỉ để cách quãng: cho thấp lại
        p.paragraph_format.line_spacing = Pt(6)
    return p


def _o(cell, text, co=10, dam=False, can=L, mau=None, nghieng=False):
    for p in cell.paragraphs[1:]:
        p._element.getparent().remove(p._element)
    p = cell.paragraphs[0]
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    p.alignment = can
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    dong = text.split("\n")
    for i, d in enumerate(dong):
        r = p.add_run(d)
        _phong(r, co=co, dam=dam, mau=mau, nghieng=nghieng)
        if i < len(dong) - 1:
            r.add_break()


def _to_mau(cell, hex6):
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex6)
    tcpr.append(shd)


def _rong(table, cac_cm):
    """Đặt bề rộng cột. Ô gộp lấy tổng bề rộng các cột nó phủ. Mọi bảng trong một mẫu cùng tổng bề rộng 17 cm (bằng vùng chữ), căn giữa."""
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row in table.rows:
        i = 0
        for tc in row._tr.tc_lst:
            span = tc.grid_span
            tc.width = Cm(sum(cac_cm[i:i + span]))
            i += span
    grid = table._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), cac_cm):
        gc.set(qn("w:w"), str(int(round(w * 567))))


def _khong_vien(table):
    tblpr = table._tbl.tblPr
    vien = OxmlElement("w:tblBorders")
    for k in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + k)
        e.set(qn("w:val"), "nil")
        vien.append(e)
    tblpr.append(vien)


def _khoi_tao():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2)
    sec.top_margin, sec.bottom_margin = Cm(1.5), Cm(1.5)
    st = doc.styles["Normal"]
    st.font.name = PHONG
    st.font.size = Pt(10.5)
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(k), PHONG)
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    return doc


def _dau_trang(doc, tieu_de, mau, phu=None):
    t = doc.add_table(rows=1, cols=2)
    _khong_vien(t)
    _rong(t, [10.2, 6.8])
    a, b = t.rows[0].cells
    _o(a, "{{ban_ten}}", co=12, dam=True, mau=mau)
    for d in ("{{ban_dia_chi}}", "Điện thoại: {{ban_dien_thoai}}  |  Email: {{ban_email}}", "Mã số thuế: {{ban_ma_so_thue}}"):
        p = a.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        _phong(p.add_run(d), co=9.5)
    _o(b, "Số: {{so_bao_gia}}", co=10.5, dam=True, can=R)
    for d in ("Ngày {{ngay}}", "Có hiệu lực đến: {{han_hieu_luc}}"):
        p = b.add_paragraph()
        p.alignment = R
        p.paragraph_format.space_after = Pt(0)
        _phong(p.add_run(d), co=10)
    _doan(doc, tieu_de, co=17, dam=True, can=C, mau=mau, truoc=10, sau=2)
    if phu:
        _doan(doc, phu, co=10.5, nghieng=True, can=C, sau=8)
    else:
        doc.paragraphs[-1].paragraph_format.space_after = Pt(10)
    # chân trang
    f = doc.sections[0].footer
    f.is_linked_to_previous = False
    p = f.paragraphs[0]
    p.alignment = C
    _phong(p.add_run("Báo giá {{so_bao_gia}}  |  {{ban_ten}}  |  {{ban_dien_thoai}}"), co=8.5, mau="777777")


def _dong_thong_tin(doc, cac_dong):
    for d in cac_dong:
        _doan(doc, d, co=10.5, sau=1)
    _doan(doc, "", sau=2)


def _bang_hang(doc, cot, nhom, mau, tieu_muc=None):
    """cot: list (tiêu đề cột, rộng cm, căn, chỗ điền). Chỗ điền ở cột đầu được gắn thêm {{nhom:...}}."""
    if tieu_muc:
        _doan(doc, tieu_muc, co=11, dam=True, mau=mau, truoc=6, sau=3)
    t = doc.add_table(rows=2, cols=len(cot))
    t.style = "Table Grid"
    for i, (tc, w, can, cd) in enumerate(cot):
        _o(t.rows[0].cells[i], tc, co=10, dam=True, can=C, mau="FFFFFF")
        _to_mau(t.rows[0].cells[i], mau)
        gan = cd + ("{{nhom:%s}}" % nhom if i == 0 else "")
        _o(t.rows[1].cells[i], gan, co=10, can=can)
    _rong(t, [c[1] for c in cot])
    return t


def _them_dong_cong(table, chu, cho_dien, so_cot):
    row = table.add_row()
    gop = row.cells[0].merge(row.cells[so_cot - 2])
    _o(gop, chu, co=10, dam=True, can=R)
    _o(row.cells[so_cot - 1], cho_dien, co=10, dam=True, can=R)
    return row


def _tong_ket(doc, mau, co_tam_ung=False, co_moi_nguoi=False):
    _doan(doc, "", sau=2)
    dong = [
        ("Cộng tiền hàng", "{{tong_tien_hang}}", False),
        ("{{co:chiet_khau}}Trừ chiết khấu ({{chiet_khau_ghi_chu}}, {{chiet_khau_ty_le}}%)", "{{chiet_khau_tien}}", False),
        ("{{co:chiet_khau}}Tiền hàng sau chiết khấu", "{{tien_hang_sau_ck}}", False),
        ("Thuế GTGT", "{{tong_thue}}", False),
        ("Tổng cộng thanh toán", "{{tong_cong}}", True),
    ]
    t = doc.add_table(rows=len(dong), cols=2)
    t.style = "Table Grid"
    for i, (a, b, dam) in enumerate(dong):
        _o(t.rows[i].cells[0], a, co=10.5, dam=dam, can=R)
        _o(t.rows[i].cells[1], b, co=10.5, dam=dam, can=R)
        if dam:
            _to_mau(t.rows[i].cells[0], "F2F2F2")
            _to_mau(t.rows[i].cells[1], "F2F2F2")
    _rong(t, [12.2, 4.8])
    _doan(doc, "Chi tiết thuế GTGT theo từng mức:", co=9.5, dam=True, truoc=4, sau=0)
    _doan(doc, "{{chi_tiet_thue}}", co=9.5, sau=3)
    _doan(doc, "Bằng chữ: {{bang_chu}}", co=10.5, dam=True, sau=4)
    if co_tam_ung:
        t2 = doc.add_table(rows=2, cols=2)
        t2.style = "Table Grid"
        _o(t2.rows[0].cells[0], "Tạm ứng khi xác nhận báo giá ({{tam_ung_ty_le}}% tổng cộng)", co=10.5, can=R)
        _o(t2.rows[0].cells[1], "{{tam_ung_tien}}", co=10.5, can=R)
        _o(t2.rows[1].cells[0], "Còn lại thanh toán khi nghiệm thu, bàn giao", co=10.5, can=R)
        _o(t2.rows[1].cells[1], "{{con_lai_tien}}", co=10.5, can=R)
        _rong(t2, [12.2, 4.8])
        _doan(doc, "", sau=2)
    if co_moi_nguoi:
        _doan(doc, "Bình quân mỗi người tham dự: {{gia_moi_nguoi}} đồng (đã gồm thuế GTGT).", co=10.5, nghieng=True, sau=4)


def _ghi_chu(doc, tieu, cac_dong, mau):
    _doan(doc, tieu, co=10.5, dam=True, mau=mau, truoc=6, sau=2)
    for d in cac_dong:
        p = _doan(doc, d, co=10, sau=1)
    p.paragraph_format.keep_with_next = True  # dòng cuối đi cùng khối ký: khối ký sang trang thì kéo theo dòng này


def _khong_tach_hang(row):
    trpr = row._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:cantSplit"))


def _ky_ten(doc):
    """Khối ký: một bảng một hàng không cho ngắt, dòng tiêu đề + khoảng ký + tên cùng một ô; đoạn trống phía trên giữ với bảng."""
    sp = _doan(doc, "", sau=6)
    sp.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=2)
    _khong_vien(t)
    _rong(t, [8.5, 8.5])
    _khong_tach_hang(t.rows[0])
    a, b = t.rows[0].cells
    _o(a, "ĐẠI DIỆN {{ban_ten}}", co=10.5, dam=True, can=C)
    _o(b, "XÁC NHẬN CỦA KHÁCH HÀNG", co=10.5, dam=True, can=C)
    for c, ten in ((a, "{{ban_nguoi_lap}}"), (b, "{{ten_khach}}")):
        p = c.add_paragraph()
        p.alignment = C
        p.paragraph_format.space_before = Pt(26)
        _phong(p.add_run(ten), co=10.5)
    for c in (a, b):
        for p in c.paragraphs:
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True


# ---------------------------------------------------------------- sáu mẫu
def mau_ban_hang():
    mau = "1F4E79"
    doc = _khoi_tao()
    _dau_trang(doc, "BÁO GIÁ HÀNG HOÁ", mau)
    _dong_thong_tin(doc, ["Kính gửi: {{nguoi_lien_he}} - {{ten_khach}}", "Địa chỉ: {{dia_chi}}",
                          "Chúng tôi xin gửi báo giá các mặt hàng sau:"])
    _bang_hang(doc, [("STT", 1.2, C, "{{stt}}"), ("Tên hàng", 5.7, L, "{{ten_hang}}"), ("ĐVT", 1.5, C, "{{dvt}}"),
                     ("SL", 1.5, R, "{{so_luong}}"), ("Đơn giá", 2.8, R, "{{don_gia}}"), ("Thuế", 1.4, C, "{{thue_suat}}"),
                     ("Thành tiền", 2.9, R, "{{thanh_tien}}")], "chung", mau)
    _tong_ket(doc, mau)
    _ghi_chu(doc, "Điều kiện bán hàng", [
        "1. Giá trên đã gồm vận chuyển trong nội thành; ngoài nội thành tính thêm theo thoả thuận.",
        "2. Thanh toán bằng chuyển khoản trong 7 ngày kể từ ngày nhận hàng.",
        "3. Bảo hành theo chính sách của nhà sản xuất; đổi hàng lỗi trong 7 ngày.",
        "4. Báo giá có hiệu lực đến {{han_hieu_luc}}.",
        "Thông tin chuyển khoản: {{ban_tai_khoan}}"], mau)
    _ky_ten(doc)
    return doc


def mau_dich_vu():
    mau = "1E7A6B"
    doc = _khoi_tao()
    _dau_trang(doc, "BÁO GIÁ DỊCH VỤ", mau, "Tính theo giờ làm việc hoặc theo gói trọn")
    _dong_thong_tin(doc, ["Kính gửi: {{nguoi_lien_he}} - {{ten_khach}}", "Phạm vi công việc: {{pham_vi}}"])
    _bang_hang(doc, [("STT", 1.2, C, "{{stt}}"), ("Hạng mục dịch vụ", 5.1, L, "{{ten_hang}}"), ("Hình thức", 2.2, C, "{{dvt}}"),
                     ("SL (giờ/gói)", 1.8, R, "{{so_luong}}"), ("Đơn giá", 2.6, R, "{{don_gia}}"), ("Thuế", 1.3, C, "{{thue_suat}}"),
                     ("Thành tiền", 2.8, R, "{{thanh_tien}}")], "chung", mau)
    _tong_ket(doc, mau)
    _ghi_chu(doc, "Điều khoản dịch vụ", [
        "1. Dịch vụ tính theo giờ: số giờ ghi trên là dự kiến, thanh toán theo số giờ thực tế có biên bản xác nhận.",
        "2. Dịch vụ tính theo gói: giá cố định cho phạm vi ghi trên; việc ngoài phạm vi sẽ báo giá riêng.",
        "3. Thanh toán cuối tháng theo bảng kê giờ làm; gói trả trọn khi hoàn thành.",
        "4. Báo giá có hiệu lực đến {{han_hieu_luc}}."], mau)
    _ky_ten(doc)
    return doc


def mau_thi_cong():
    mau = "8A5A00"
    doc = _khoi_tao()
    _dau_trang(doc, "BÁO GIÁ THI CÔNG, LẮP ĐẶT", mau, "Gồm vật tư và nhân công")
    _dong_thong_tin(doc, ["Kính gửi: {{nguoi_lien_he}} - {{ten_khach}}", "Địa điểm thi công: {{dia_diem_thi_cong}}",
                          "Thời gian thi công dự kiến: {{thoi_gian_thi_cong}}"])
    t1 = _bang_hang(doc, [("STT", 1.2, C, "{{stt}}"), ("Vật tư", 4.9, L, "{{ten_hang}}"), ("ĐVT", 1.5, C, "{{dvt}}"),
                          ("Khối lượng", 2.0, R, "{{so_luong}}"), ("Đơn giá", 2.7, R, "{{don_gia}}"), ("Thuế", 1.4, C, "{{thue_suat}}"),
                          ("Thành tiền", 3.3, R, "{{thanh_tien}}")], "vat_tu", mau, "A. VẬT TƯ")
    _them_dong_cong(t1, "Cộng A. Vật tư", "{{tong_vat_tu}}", 7)
    _rong(t1, [1.2, 4.9, 1.5, 2.0, 2.7, 1.4, 3.3])
    t2 = _bang_hang(doc, [("STT", 1.2, C, "{{stt}}"), ("Công việc", 6.4, L, "{{ten_hang}}"), ("Số công", 1.8, R, "{{so_luong}}"),
                          ("Đơn giá công", 2.9, R, "{{don_gia}}"), ("Thuế", 1.4, C, "{{thue_suat}}"), ("Thành tiền", 3.3, R, "{{thanh_tien}}")],
                    "nhan_cong", mau, "B. NHÂN CÔNG")
    _them_dong_cong(t2, "Cộng B. Nhân công", "{{tong_nhan_cong}}", 6)
    _rong(t2, [1.2, 6.4, 1.8, 2.9, 1.4, 3.3])
    _tong_ket(doc, mau, co_tam_ung=True)
    _ghi_chu(doc, "Điều kiện thi công", [
        "1. Vật tư đúng chủng loại ghi trên; đổi chủng loại phải có xác nhận hai bên và điều chỉnh giá.",
        "2. Chủ nhà bố trí mặt bằng, điện nước phục vụ thi công; chậm bàn giao mặt bằng thì lùi tiến độ tương ứng.",
        "3. Bảo hành thi công 12 tháng kể từ ngày nghiệm thu; vật tư theo bảo hành của nhà sản xuất.",
        "4. Báo giá có hiệu lực đến {{han_hieu_luc}}."], mau)
    _ky_ten(doc)
    return doc


def mau_in_an():
    mau = "6A2C91"
    doc = _khoi_tao()
    _dau_trang(doc, "BÁO GIÁ IN ẤN QUẢNG CÁO", mau)
    _dong_thong_tin(doc, ["Kính gửi: {{nguoi_lien_he}} - {{ten_khach}}", "Ngày giao hàng dự kiến: {{ngay_giao}}"])
    _bang_hang(doc, [("STT", 1.2, C, "{{stt}}"), ("Sản phẩm", 3.4, L, "{{ten_hang}}"), ("Quy cách (khổ, chất liệu, gia công)", 4.2, L, "{{quy_cach}}"),
                     ("SL", 1.8, R, "{{so_luong}}"), ("Đơn giá", 2.4, R, "{{don_gia}}"), ("Thuế", 1.2, C, "{{thue_suat}}"),
                     ("Thành tiền", 2.8, R, "{{thanh_tien}}")], "chung", mau)
    _tong_ket(doc, mau, co_tam_ung=True)
    _ghi_chu(doc, "Điều kiện in ấn", [
        "1. Khách cung cấp file thiết kế đã chốt (PDF hoặc AI, hệ màu CMYK); thiết kế thêm tính riêng.",
        "2. Duyệt bản in thử bằng văn bản hoặc tin nhắn trước khi in số lượng lớn.",
        "3. Số lượng giao có thể chênh lệch trong khoảng 5% theo thông lệ nghề in.",
        "4. Báo giá có hiệu lực đến {{han_hieu_luc}}; giá giấy biến động có thể điều chỉnh sau thời hạn này."], mau)
    _ky_ten(doc)
    return doc


def mau_phan_mem():
    mau = "2B3A55"
    doc = _khoi_tao()
    _dau_trang(doc, "BÁO GIÁ PHẦN MỀM, WEBSITE", mau, "Theo hạng mục, tính bằng người-ngày")
    _dong_thong_tin(doc, ["Kính gửi: {{nguoi_lien_he}} - {{ten_khach}}", "Dự án: {{ten_du_an}}"])
    _bang_hang(doc, [("Mã HM", 1.7, C, "{{ma_hang_muc}}"), ("Hạng mục", 3.4, L, "{{ten_hang}}"), ("Mô tả phạm vi", 3.5, L, "{{mo_ta}}"),
                     ("Người-ngày", 2.1, R, "{{so_luong}}"), ("Đơn giá/ngày", 2.4, R, "{{don_gia}}"), ("Thuế", 1.3, C, "{{thue_suat}}"),
                     ("Thành tiền", 2.6, R, "{{thanh_tien}}")], "chung", mau)
    _tong_ket(doc, mau, co_tam_ung=True)
    _ghi_chu(doc, "Điều khoản thực hiện", [
        "1. Phạm vi theo từng hạng mục ghi trên; yêu cầu phát sinh được báo bằng người-ngày theo đơn giá trong bảng.",
        "2. Đợt 1 thanh toán khi hai bên xác nhận báo giá; đợt 2 thanh toán khi nghiệm thu và bàn giao mã nguồn.",
        "3. Khách phản hồi trong 3 ngày làm việc ở mỗi giai đoạn duyệt; chậm phản hồi thì lùi tiến độ tương ứng.",
        "4. Sửa lỗi miễn phí trong 3 tháng sau bàn giao; báo giá có hiệu lực đến {{han_hieu_luc}}."], mau)
    _ky_ten(doc)
    return doc


def mau_su_kien():
    mau = "B03A2E"
    doc = _khoi_tao()
    _dau_trang(doc, "BÁO GIÁ TỔ CHỨC SỰ KIỆN", mau, "Hạng mục tính theo đầu người hoặc trọn gói")
    _dong_thong_tin(doc, ["Kính gửi: {{nguoi_lien_he}} - {{ten_khach}}", "Sự kiện: {{ten_su_kien}}",
                          "Ngày tổ chức: {{ngay_to_chuc}}  |  Địa điểm: {{dia_diem}}  |  Số người dự kiến: {{so_nguoi}}"])
    _bang_hang(doc, [("STT", 1.2, C, "{{stt}}"), ("Hạng mục", 4.5, L, "{{ten_hang}}"), ("Cách tính", 3.0, C, "{{cach_tinh}}"),
                     ("Đơn giá", 2.6, R, "{{don_gia}}"), ("SL", 1.5, R, "{{so_luong}}"), ("Thuế", 1.3, C, "{{thue_suat}}"),
                     ("Thành tiền", 2.9, R, "{{thanh_tien}}")], "chung", mau)
    _tong_ket(doc, mau, co_moi_nguoi=True)
    _ghi_chu(doc, "Điều kiện tổ chức", [
        "1. Hạng mục theo đầu người dùng số người dự kiến ở trên; chốt số người chính thức trước ngày tổ chức 3 ngày.",
        "2. Số người thay đổi quá 10% thì hai bên điều chỉnh các hạng mục tính theo đầu người.",
        "3. Hạng mục trọn gói không đổi theo số người.",
        "4. Báo giá có hiệu lực đến {{han_hieu_luc}}."], mau)
    _ky_ten(doc)
    return doc


MAU = {
    "ban-hang": {"ten": "Bán hàng hoá", "ham": mau_ban_hang, "nhom": [],
                 "mo_ta": "Bảng hàng có ĐVT, số lượng, đơn giá, thuế từng dòng; điều kiện giao hàng, thanh toán, bảo hành."},
    "dich-vu": {"ten": "Dịch vụ theo giờ hoặc theo gói", "ham": mau_dich_vu, "nhom": [],
                "mo_ta": "Mỗi dòng ghi hình thức giờ hoặc gói; khách có mục Phạm vi công việc."},
    "thi-cong": {"ten": "Thi công, lắp đặt (vật tư và nhân công)", "ham": mau_thi_cong, "nhom": ["vat_tu", "nhan_cong"],
                 "mo_ta": "Hai bảng riêng: A vật tư, B nhân công, có cộng từng phần; tạm ứng; địa điểm, thời gian thi công."},
    "in-an": {"ten": "In ấn quảng cáo", "ham": mau_in_an, "nhom": [],
              "mo_ta": "Cột quy cách (khổ, chất liệu, gia công); ngày giao dự kiến; tạm ứng."},
    "phan-mem": {"ten": "Phần mềm, website theo hạng mục", "ham": mau_phan_mem, "nhom": [],
                 "mo_ta": "Mã hạng mục, mô tả phạm vi, tính bằng người-ngày; thanh toán hai đợt."},
    "su-kien": {"ten": "Tổ chức sự kiện theo đầu người", "ham": mau_su_kien, "nhom": [],
                "mo_ta": "Hạng mục theo đầu người hoặc trọn gói (tự nhân với số người của khách); bình quân mỗi người."},
}


def tao_tat_ca(thu_muc):
    from pathlib import Path
    p = Path(thu_muc)
    p.mkdir(parents=True, exist_ok=True)
    ds = []
    for k, v in MAU.items():
        d = v["ham"]()
        f = p / f"{k}.docx"
        d.save(str(f))
        ds.append(f)
    return ds
