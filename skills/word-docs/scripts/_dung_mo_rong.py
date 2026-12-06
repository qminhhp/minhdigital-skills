# -*- coding: utf-8 -*-
"""Dựng file Word cho 10 loại văn bản mở rộng (dùng các hàm định dạng của tao_van_ban.py)."""
import sys
sys.dont_write_bytecode = True

import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.shared import Cm, Pt

import tao_van_ban as T
from _loai_mo_rong import LOAI, QUOC_HIEU, TIEU_NGU, doc_ngay


# Kiểu ngày trong thân văn bản (dòng địa danh, ngày ở đầu luôn theo thể thức "ngày .. tháng .. năm ...").
# Mỗi loại dùng MỘT kiểu cho mọi trường ngày: "dai" = ngày 05 tháng 11 năm 2026 (loại viết thành câu),
# "ngan" = 05/11/2026 (loại có bảng ngày). Đầu vào nhận cả 2026-11-05 lẫn 05/11/2026.
KIEU_NGAY = {"thu-moi": "dai", "giay-xac-nhan": "dai", "bien-ban-ban-giao": "dai", "don": "dai",
             "bien-ban-hop": "ngan", "bao-cao-tuan": "ngan", "ke-hoach": "ngan", "quyet-dinh": "dai",
             "bao-cao-thang": "ngan", "giay-de-nghi-thanh-toan": "dai"}


def ngay_dai(s):
    d, m, y = doc_ngay(s)
    return T.ngay_chu(d, m, y)


def ngay_ngan(s):
    d, m, y = doc_ngay(s)
    return f"{d:02d}/{m:02d}/{y}"


class Ctx:
    def __init__(self, spec, loai, co_so_muc=False):
        self.spec = spec
        self.loai = loai
        self.doc = Document()
        self.sec = T.thiet_lap_trang(self.doc, True)
        T.thiet_lap_style(self.doc, 14)
        self.ds = T.DanhSo(self.doc)
        if co_so_muc:
            self.ds.dau_muc()
        self.rong = int((self.sec.page_width - self.sec.left_margin - self.sec.right_margin) / 635)
        self.nd = T.NoiDung(self.doc, self.ds, 14, self.rong, False, 12, co_so_muc)

    def txt(self, k):
        return str(self.spec.get(k, "")).strip()

    def dong(self, text, size=14, bold=None, italic=None, align=None, sa=6, sb=0, keep=False, indent=None):
        p = self.doc.add_paragraph()
        if align == "giua":
            p.alignment = AL.CENTER
        elif align == "phai":
            p.alignment = AL.RIGHT
        p.paragraph_format.space_after = Pt(sa)
        p.paragraph_format.space_before = Pt(sb)
        if keep:
            p.paragraph_format.keep_with_next = True
        if indent is not None:
            p.paragraph_format.left_indent = Cm(indent)
        T.them_chu(p, text, size, bold, italic)
        return p

    def nhan_gia_tri(self, nhan, gia_tri, sa=3):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(sa)
        p.paragraph_format.left_indent = Cm(1.0)  # thụt đều: dòng sau thẳng hàng với dòng đầu
        p.paragraph_format.first_line_indent = Cm(0)
        T.them_chu(p, f"{nhan}: ", 14, True)
        T.them_chu(p, str(gia_tri), 14)
        return p

    def nhan(self, text):
        """Nhãn mục (chữ đậm, không đánh số tay)."""
        return self.dong(text, 14, True, sa=3, sb=6, keep=True)


# ---------------------------------------------------------------- các khối dùng chung
def dau_2x2(c, co_so=True):
    s, doc = c.spec, c.doc
    tb = doc.add_table(rows=2, cols=2)
    T.khong_vien_bang(tb)
    T.co_dinh_bang(tb, c.rong, [int(c.rong * 0.38), c.rong - int(c.rong * 0.38)])
    L1, R1, L2, R2 = tb.rows[0].cells[0], tb.rows[0].cells[1], tb.rows[1].cells[0], tb.rows[1].cells[1]
    pl = L1.paragraphs[0]
    pl.alignment = AL.CENTER
    dau = True
    if c.txt("co_quan_chu_quan"):
        T.them_chu(pl, c.txt("co_quan_chu_quan").upper(), 12)
        dau = False
    p2 = pl if dau else L1.add_paragraph()
    p2.alignment = AL.CENTER
    T.them_chu(p2, c.txt("co_quan").upper(), 12, True)
    p3 = L1.add_paragraph()
    p3.paragraph_format.space_after = Pt(0)
    T.vien_duoi(p3, 1.2, 1.2)
    T.dat_font_run(p3.add_run(""), 2)
    pr = R1.paragraphs[0]
    pr.alignment = AL.CENTER
    T.them_chu(pr, QUOC_HIEU, 12, True)
    pr2 = R1.add_paragraph()
    pr2.alignment = AL.CENTER
    pr2.paragraph_format.space_after = Pt(0)
    T.them_chu(pr2, TIEU_NGU, 14, True)
    pr3 = R1.add_paragraph()
    pr3.paragraph_format.space_after = Pt(0)
    T.vien_duoi(pr3, 3.2, 3.2)
    T.dat_font_run(pr3.add_run(""), 2)
    if co_so and c.txt("ky_hieu"):
        so = c.txt("so")
        pa = L2.paragraphs[0]
        pa.alignment = AL.CENTER
        pa.paragraph_format.space_before = Pt(4)
        T.them_chu(pa, f"Số: {so}/{c.txt('ky_hieu')}" if so else f"Số:      /{c.txt('ky_hieu')}", 13)
    pd_ = R2.paragraphs[0]
    pd_.alignment = AL.CENTER
    pd_.paragraph_format.space_before = Pt(4)
    T.them_chu(pd_, f"{c.txt('dia_danh')}, {ngay_dai(s['ngay'])}", 14, False, True)
    for row in tb.rows:
        T.khong_cat_hang(row)


def tieu_de_vb(c, ten, phu=None):
    c.dong(ten, 14, True, align="giua", sa=0, sb=12, keep=True)
    if phu:
        c.dong(phu, 14, True, align="giua", sa=2, keep=True)
    ln = c.doc.add_paragraph()
    ln.paragraph_format.space_after = Pt(8)
    T.vien_duoi(ln, 6.5, 6.5)
    T.dat_font_run(ln.add_run(""), 2)


def kinh_gui(c, kg):
    if isinstance(kg, str):
        kg = [kg]
    if len(kg) == 1:
        c.dong("Kính gửi: " + str(kg[0]), 14, True, align="giua", sa=8)
        return
    c.dong("Kính gửi:", 14, True, align="giua", sa=2)
    for i, k in enumerate(kg):
        c.dong("- " + str(k), 14, sa=2 if i < len(kg) - 1 else 8, indent=5)


def bang_thong_tin(c, cap):
    """Bảng 2 cột không viền: nhãn đậm | giá trị."""
    tb = c.doc.add_table(rows=len(cap), cols=2)
    T.khong_vien_bang(tb)
    T.co_dinh_bang(tb, c.rong, [int(c.rong * 0.28), c.rong - int(c.rong * 0.28)])
    for i, (nhan, gt) in enumerate(cap):
        a, b = tb.rows[i].cells
        pa, pb = a.paragraphs[0], b.paragraphs[0]
        for p in (pa, pb):
            p.paragraph_format.space_after = Pt(3)
        T.them_chu(pa, str(nhan), 14, True)
        T.them_chu(pb, str(gt), 14)
        T.khong_cat_hang(tb.rows[i], tieu_de=(i == 0 and len(cap) > 3))
    sp = c.doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def bang_ky(c, cot):
    """Hàng chữ ký nhiều cột. cot: [(các dòng tiêu đề, họ tên, ghi chú dưới tiêu đề)].
    Bảng 3 hàng: tiêu đề / ghi chú ký / họ tên. Họ tên của mọi cột nằm chung một hàng nên luôn thẳng hàng,
    dù tiêu đề các cột dài ngắn khác nhau."""
    for p in c.doc.paragraphs[-2:]:
        p.paragraph_format.keep_with_next = True
    n = len(cot)
    tb = c.doc.add_table(rows=3, cols=n)
    T.khong_vien_bang(tb)
    w = [c.rong // n] * n
    w[-1] = c.rong - sum(w[:-1])
    T.co_dinh_bang(tb, c.rong, w)
    for row in tb.rows:
        T.khong_cat_hang(row)
    co = 14 if n <= 2 else (13 if n == 3 else 12)
    for i, (dong, ten, gc) in enumerate(cot):
        c0, c1, c2 = tb.rows[0].cells[i], tb.rows[1].cells[i], tb.rows[2].cells[i]
        for k, line in enumerate(dong):
            p = c0.paragraphs[0] if k == 0 else c0.add_paragraph()
            p.alignment = AL.CENTER
            p.paragraph_format.space_after = Pt(0)
            if k == 0:
                p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.keep_with_next = True
            T.them_chu(p, line, co, True)
        q = c1.paragraphs[0]
        q.alignment = AL.CENTER
        q.paragraph_format.space_after = Pt(0)
        q.paragraph_format.keep_with_next = True
        if gc:
            T.them_chu(q, gc, 12, False, True)
        r = c2.paragraphs[0]
        r.alignment = AL.CENTER
        r.paragraph_format.space_before = Pt(56)
        r.paragraph_format.space_after = Pt(0)
        T.them_chu(r, ten or "", co, True)


def noi_nhan_chu_ky(c, ghi_chu_ky=None):
    """Nơi nhận bên trái, chức vụ + chữ ký bên phải (giống các loại cơ bản). Nơi nhận có thể để trống."""
    s = c.spec
    for p in c.doc.paragraphs[-2:]:
        p.paragraph_format.keep_with_next = True
    tb = c.doc.add_table(rows=1, cols=2)
    T.khong_vien_bang(tb)
    T.co_dinh_bang(tb, c.rong, [int(c.rong * 0.5), c.rong - int(c.rong * 0.5)])
    T.khong_cat_hang(tb.rows[0])
    cl, cr = tb.rows[0].cells
    nn = s.get("noi_nhan") or []
    if nn:
        p = cl.paragraphs[0]
        p.paragraph_format.space_before = Pt(10)
        T.them_chu(p, "Nơi nhận:", 12, True, True)
        for x in nn:
            q = cl.add_paragraph()
            q.paragraph_format.space_after = Pt(0)
            t = str(x)
            T.them_chu(q, t if t.startswith("-") else "- " + t, 11)
    p = cr.paragraphs[0]
    p.alignment = AL.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(0)
    dong1 = []
    if s.get("quyen_han"):
        dong1.append(str(s["quyen_han"]).upper())
    dong1.append(str(s["chuc_vu_ky"]).upper())
    T.them_chu(p, dong1[0], 14, True)
    for e in dong1[1:]:
        q = cr.add_paragraph()
        q.alignment = AL.CENTER
        q.paragraph_format.space_after = Pt(0)
        T.them_chu(q, e, 14, True)
    if ghi_chu_ky:
        q = cr.add_paragraph()
        q.alignment = AL.CENTER
        q.paragraph_format.space_after = Pt(0)
        T.them_chu(q, ghi_chu_ky, 12, False, True)
    q = cr.add_paragraph()
    q.alignment = AL.CENTER
    q.paragraph_format.space_before = Pt(56)
    T.them_chu(q, str(s["nguoi_ky"]), 14, True)


def danh_so_dieu(c):
    """Danh sách tự đánh số 'Điều 1.', 'Điều 2.' bằng numbering.xml thật."""
    ds = c.ds
    aid = ds.next_abs
    ds.next_abs += 1
    xml = (f'<w:abstractNum xmlns:w="{T.W_NS}" w:abstractNumId="{aid}"><w:multiLevelType w:val="singleLevel"/>'
           f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:suff w:val="space"/>'
           f'<w:lvlText w:val="Điều %1."/><w:lvlJc w:val="left"/>'
           f'<w:pPr><w:ind w:left="0" w:firstLine="567"/></w:pPr>'
           f'<w:rPr><w:rFonts w:ascii="{T.FONT}" w:hAnsi="{T.FONT}" w:cs="{T.FONT}"/><w:b/></w:rPr></w:lvl></w:abstractNum>')
    ds._them_abstract(xml)
    return ds._them_num(aid, bat_dau=1)


def rong_stt(rong, toi_thieu=0.10):
    """Cột STT (cột đầu) rộng ít nhất 10% bề ngang bảng (khoảng 900 đơn vị dxa) để chữ STT không bị gãy."""
    s = float(sum(rong))
    r = list(rong)
    thieu = toi_thieu * s - r[0]
    if thieu > 0:
        k = max(range(1, len(r)), key=lambda i: r[i])
        r[k] -= thieu
        r[0] += thieu
    return r


def stt_bang(c, cot, hang, rong):
    """Bảng có cột STT tự đánh 1, 2, 3."""
    return c.nd.bang(["STT"] + list(cot), [[str(i)] + [str(x) for x in h] for i, h in enumerate(hang, start=1)],
                     rong=rong_stt(rong))


# ---------------------------------------------------------------- từng loại
def dung_bien_ban_hop(c):
    s = c.spec
    dau_2x2(c)
    tieu_de_vb(c, "BIÊN BẢN HỌP", c.txt("chu_de"))
    c.nhan_gia_tri("Thời gian", f"bắt đầu lúc {c.txt('gio_bat_dau')}, ngày {ngay_ngan(s['ngay_hop'])}")
    c.nhan_gia_tri("Địa điểm", c.txt("dia_diem"))
    ct, tk = s["chu_toa"], s["thu_ky"]
    c.nhan_gia_tri("Chủ tọa", f"{ct['ten']} - {ct['chuc_vu']}")
    c.nhan_gia_tri("Thư ký", f"{tk['ten']} - {tk['chuc_vu']}")
    c.nhan("Thành phần tham dự:")
    co_dv = any(x.get("don_vi") for x in s["thanh_phan"])
    if co_dv:
        stt_bang(c, ["Họ và tên", "Chức vụ", "Đơn vị"],
                 [[x["ten"], x["chuc_vu"], x.get("don_vi", "")] for x in s["thanh_phan"]], [8, 30, 30, 32])
    else:
        stt_bang(c, ["Họ và tên", "Chức vụ"], [[x["ten"], x["chuc_vu"]] for x in s["thanh_phan"]], [8, 46, 46])
    if s.get("vang_mat"):
        c.nhan_gia_tri("Vắng mặt", "; ".join(str(x) for x in s["vang_mat"]))
    c.nhan("Diễn biến cuộc họp:")
    muc = []
    for x in s["dien_bien"]:
        muc.append(f"**{x['nguoi']}:** {x['noi_dung']}" if isinstance(x, dict) and x.get("nguoi")
                   else (x["noi_dung"] if isinstance(x, dict) else str(x)))
    c.nd.danh_sach(muc, "so")
    c.nhan("Kết luận:")
    c.nd.danh_sach([str(x) for x in s["ket_luan"]], "so")
    if s.get("cong_viec"):
        c.nhan("Phân công công việc:")
        stt_bang(c, ["Công việc", "Người phụ trách", "Hạn hoàn thành"],
                 [[x["viec"], x["nguoi_phu_trach"], ngay_ngan(x["han"])] for x in s["cong_viec"]], [8, 46, 26, 20])
    c.dong(f"Cuộc họp kết thúc vào lúc {c.txt('gio_ket_thuc')} cùng ngày.", 14, sa=6, sb=4)
    bang_ky(c, [(["THƯ KÝ"], tk["ten"], "(Ký, ghi rõ họ tên)"), (["CHỦ TỌA"], ct["ten"], "(Ký, ghi rõ họ tên)")])


def dung_quyet_dinh(c):
    s = c.spec
    dau_2x2(c)
    tieu_de_vb(c, "QUYẾT ĐỊNH", c.txt("trich_yeu"))
    c.dong(c.txt("tham_quyen").upper(), 14, True, align="giua", sa=6)
    for x in s["can_cu"]:
        c.dong(str(x), 14, italic=True, sa=3, indent=0).paragraph_format.first_line_indent = Cm(1.0)
    c.dong("QUYẾT ĐỊNH:", 14, True, align="giua", sa=6, sb=8, keep=True)
    num = danh_so_dieu(c)
    for x in s["cac_dieu"]:
        p = c.doc.add_paragraph()
        T.gan_so(p, num)
        p.alignment = AL.JUSTIFY
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.25
        T.them_chu(p, str(x), 14)
    noi_nhan_chu_ky(c)


def dung_don(c):
    s = c.spec
    c.dong(QUOC_HIEU, 13, True, align="giua", sa=0)
    c.dong(TIEU_NGU, 14, True, align="giua", sa=0)
    ln = c.doc.add_paragraph()
    ln.paragraph_format.space_after = Pt(14)
    T.vien_duoi(ln, 5.5, 5.5)
    T.dat_font_run(ln.add_run(""), 2)
    c.dong(c.txt("ten_don").upper(), 16, True, align="giua", sa=12, keep=True)
    kinh_gui(c, s["kinh_gui"])
    n = s["nguoi_lam_don"]
    c.nhan_gia_tri("Họ và tên", n["ho_ten"])
    c.nhan_gia_tri("Chức vụ", n["chuc_vu"])
    c.nhan_gia_tri("Bộ phận", n["bo_phan"])
    for x in s.get("chi_tiet") or []:
        c.nhan_gia_tri(x["nhan"], x["gia_tri"])
    c.dong("", 6, sa=2)
    for x in s["noi_dung"]:
        c.nd.doan(str(x))
    c.dong(f"{c.txt('dia_danh')}, {ngay_dai(s['ngay'])}", 14, italic=True, align="phai", sa=4, sb=10, keep=True)
    cot = []
    xn = s.get("xac_nhan")
    if xn:
        cot.append(([f"Ý KIẾN CỦA {str(xn['chuc_vu']).upper()}"], xn.get("ten", ""), "(Ký, ghi rõ họ tên)"))
    cot.append((["NGƯỜI LÀM ĐƠN"], n["ho_ten"], "(Ký, ghi rõ họ tên)"))
    bang_ky(c, cot)


def dung_thu_moi(c):
    s = c.spec
    dau_2x2(c)
    tieu_de_vb(c, "THƯ MỜI")
    kinh_gui(c, c.txt("kinh_gui"))
    for x in s.get("noi_dung") or []:
        c.nd.doan(str(x))
    cap = [("Nội dung", c.txt("ten_su_kien")),
           ("Thời gian", f"{c.txt('gio')}, {ngay_dai(s['ngay_to_chuc'])}"),
           ("Địa điểm", c.txt("dia_diem"))]
    if s.get("han_xac_nhan"):
        cap.append(("Hạn xác nhận", ngay_dai(s["han_xac_nhan"])))
    if s.get("lien_he"):
        lh = s["lien_he"]
        cap.append(("Liên hệ", f"{lh['ten']}, điện thoại {lh['dien_thoai']}" + (f", email {lh['email']}" if lh.get("email") else "")))
    bang_thong_tin(c, cap)
    if s.get("chuong_trinh"):
        c.nhan("Chương trình:")
        c.nd.bang(["Thời gian", "Nội dung"], [[x["gio"], x["noi_dung"]] for x in s["chuong_trinh"]], [25, 75])
    c.dong("Trân trọng kính mời.", 14, sa=6, sb=4, indent=0).paragraph_format.first_line_indent = Cm(1.0)
    noi_nhan_chu_ky(c)


def dung_bao_cao_tuan(c):
    s = c.spec
    dau_2x2(c)
    tieu_de_vb(c, "BÁO CÁO TUẦN", f"Tuần {c.txt('tuan')} (từ {ngay_ngan(s['tu_ngay'])} đến {ngay_ngan(s['den_ngay'])})")
    kinh_gui(c, s["kinh_gui"])
    c.nhan("Kết quả công việc trong tuần:")
    stt_bang(c, ["Công việc", "Người phụ trách", "Tiến độ, kết quả"],
             [[x["viec"], x["nguoi"], x["tien_do"]] for x in s["cong_viec"]], [7, 40, 20, 33])
    if s.get("kho_khan"):
        c.nhan("Khó khăn, vướng mắc:")
        c.nd.danh_sach([str(x) for x in s["kho_khan"]], "gach")
    if s.get("de_xuat"):
        c.nhan("Đề xuất, kiến nghị:")
        c.nd.danh_sach([str(x) for x in s["de_xuat"]], "gach")
    c.nhan("Kế hoạch tuần tới:")
    c.nd.danh_sach([str(x) for x in s["ke_hoach_tuan_toi"]], "so")
    noi_nhan_chu_ky(c)


def dung_bao_cao_thang(c):
    s = c.spec
    dau_2x2(c)
    tieu_de_vb(c, "BÁO CÁO THÁNG", f"Tháng {c.txt('thang')} năm {c.txt('nam')}")
    kinh_gui(c, s["kinh_gui"])
    c.nhan("Tình hình chung:")
    for x in s["tinh_hinh_chung"]:
        c.nd.doan(str(x))
    c.nhan("Kết quả theo chỉ tiêu:")
    co_ty_le = any(x.get("ty_le") for x in s["chi_tieu"])
    if co_ty_le:
        c.nd.bang(["Chỉ tiêu", "Kế hoạch", "Thực hiện", "Đạt"],
                  [[x["chi_tieu"], x["ke_hoach"], x["thuc_hien"], x.get("ty_le", "")] for x in s["chi_tieu"]],
                  [40, 20, 20, 20])
    else:
        c.nd.bang(["Chỉ tiêu", "Kế hoạch", "Thực hiện"],
                  [[x["chi_tieu"], x["ke_hoach"], x["thuc_hien"]] for x in s["chi_tieu"]], [50, 25, 25])
    if s.get("nguyen_nhan"):
        c.nhan("Nguyên nhân tồn tại:")
        c.nd.danh_sach([str(x) for x in s["nguyen_nhan"]], "gach")
    c.nhan("Kế hoạch tháng sau:")
    c.nd.danh_sach([str(x) for x in s["ke_hoach_thang_sau"]], "so")
    if s.get("kien_nghi"):
        c.nhan("Kiến nghị:")
        c.nd.danh_sach([str(x) for x in s["kien_nghi"]], "gach")
    noi_nhan_chu_ky(c)


def dung_thanh_toan(c):
    s = c.spec
    dau_2x2(c, co_so=bool(c.txt("ky_hieu")))
    tieu_de_vb(c, "GIẤY ĐỀ NGHỊ THANH TOÁN")
    kinh_gui(c, c.txt("kinh_gui"))
    n = s["nguoi_de_nghi"]
    c.nhan_gia_tri("Người đề nghị", n["ho_ten"] + (f" - {n['chuc_vu']}" if n.get("chuc_vu") else ""))
    c.nhan_gia_tri("Bộ phận", n["bo_phan"])
    c.nhan_gia_tri("Lý do thanh toán", c.txt("ly_do"))
    c.nhan("Chi tiết các khoản:")
    hang = [[i, x["noi_dung"], x["so_tien"]] for i, x in enumerate(s["khoan_muc"], start=1)]
    hang.append(["", "Tổng cộng", c.txt("tong_tien")])
    c.nd.bang(["STT", "Nội dung", "Số tiền (đồng)"], [[str(a), str(b), str(d)] for a, b, d in hang],
              rong_stt([8, 62, 30]))
    c.nhan_gia_tri("Bằng chữ", c.txt("so_tien_bang_chu"))
    c.nhan_gia_tri("Hình thức thanh toán", c.txt("hinh_thuc"))
    tt = s.get("thong_tin_nhan")
    if tt:
        c.nhan_gia_tri("Chủ tài khoản", tt["chu_tai_khoan"])
        c.nhan_gia_tri("Số tài khoản", tt["so_tai_khoan"])
        c.nhan_gia_tri("Ngân hàng", tt["ngan_hang"])
    if s.get("chung_tu_kem"):
        c.nhan_gia_tri("Chứng từ kèm theo", c.txt("chung_tu_kem"))
    bang_ky(c, [(["NGƯỜI ĐỀ NGHỊ"], n["ho_ten"], None),
                (["TRƯỞNG BỘ PHẬN"], c.txt("truong_bo_phan"), None),
                (["KẾ TOÁN TRƯỞNG"], c.txt("ke_toan_truong"), None),
                (["GIÁM ĐỐC"], c.txt("giam_doc"), None)])


def _ben(c, nhan, b):
    c.nhan_gia_tri(nhan, b["don_vi"])
    c.nhan_gia_tri("Đại diện", f"{b['dai_dien']} - {b['chuc_vu']}", sa=6)


def dung_ban_giao(c):
    s = c.spec
    dau_2x2(c)
    tieu_de_vb(c, "BIÊN BẢN BÀN GIAO", c.txt("noi_dung_ban_giao"))
    c.nhan_gia_tri("Thời gian", ngay_dai(s["ngay_ban_giao"]))
    c.nhan_gia_tri("Địa điểm", c.txt("dia_diem"), sa=6)
    _ben(c, "Bên giao (Bên A)", s["ben_giao"])
    _ben(c, "Bên nhận (Bên B)", s["ben_nhan"])
    c.nhan("Danh mục bàn giao:")
    stt_bang(c, ["Tên tài sản, hồ sơ", "ĐVT", "Số lượng", "Tình trạng"],
             [[x["ten"], x["don_vi_tinh"], x["so_luong"], x["tinh_trang"]] for x in s["danh_muc"]], [7, 38, 12, 15, 28])
    if s.get("ghi_chu"):
        c.nhan("Ghi chú:")
        c.nd.danh_sach([str(x) for x in s["ghi_chu"]], "gach")
    cot = [(["ĐẠI DIỆN BÊN GIAO"], s["ben_giao"]["dai_dien"], "(Ký, ghi rõ họ tên)"),
           (["ĐẠI DIỆN BÊN NHẬN"], s["ben_nhan"]["dai_dien"], "(Ký, ghi rõ họ tên)")]
    if s.get("nguoi_chung_kien"):
        cot.append((["NGƯỜI CHỨNG KIẾN"], s["nguoi_chung_kien"]["ten"], f"({s['nguoi_chung_kien']['chuc_vu']})"))
    bang_ky(c, cot)


def dung_ke_hoach(c):
    s = c.spec
    dau_2x2(c)
    tieu_de_vb(c, "KẾ HOẠCH", c.txt("trich_yeu"))
    for x in s.get("can_cu") or []:
        c.dong(str(x), 14, italic=True, sa=3).paragraph_format.first_line_indent = Cm(1.0)
    c.nd.tieu_de(1, "Mục tiêu")
    c.nd.danh_sach([str(x) for x in s["muc_tieu"]], "gach")
    c.nd.tieu_de(1, "Nội dung và tiến độ thực hiện")
    stt_bang(c, ["Công việc", "Phụ trách", "Bắt đầu", "Kết thúc"],
             [[x["cong_viec"], x["nguoi_phu_trach"], ngay_ngan(x["bat_dau"]), ngay_ngan(x["ket_thuc"])]
              for x in s["hang_muc"]], [7, 40, 21, 16, 16])
    if s.get("kinh_phi"):
        c.nd.tieu_de(1, "Kinh phí")
        c.nd.doan(c.txt("kinh_phi"))
    if s.get("to_chuc_thuc_hien"):
        c.nd.tieu_de(1, "Tổ chức thực hiện")
        c.nd.danh_sach([str(x) for x in s["to_chuc_thuc_hien"]], "so")
    noi_nhan_chu_ky(c)


def dung_xac_nhan(c):
    s = c.spec
    dau_2x2(c)
    tieu_de_vb(c, "GIẤY XÁC NHẬN")
    c.dong(f"{c.txt('co_quan')} xác nhận:", 14, True, sa=6, keep=True).paragraph_format.first_line_indent = Cm(1.0)
    bang_thong_tin(c, [("Họ và tên", c.txt("ho_ten"))] + [(x["nhan"], x["gia_tri"]) for x in s["thong_tin"]])
    for x in s["noi_dung"]:
        c.nd.doan(str(x))
    c.nd.doan(f"Giấy xác nhận này được cấp để {c.txt('muc_dich')}.")
    if s.get("han_gia_tri"):
        c.nd.doan(f"Giấy xác nhận có giá trị đến hết {ngay_dai(s['han_gia_tri'])}.")
    noi_nhan_chu_ky(c, "(Ký, ghi rõ họ tên, đóng dấu)")


DUNG = {
    "bien-ban-hop": dung_bien_ban_hop, "quyet-dinh": dung_quyet_dinh, "don": dung_don, "thu-moi": dung_thu_moi,
    "bao-cao-tuan": dung_bao_cao_tuan, "bao-cao-thang": dung_bao_cao_thang,
    "giay-de-nghi-thanh-toan": dung_thanh_toan, "bien-ban-ban-giao": dung_ban_giao,
    "ke-hoach": dung_ke_hoach, "giay-xac-nhan": dung_xac_nhan,
}


def dung(spec, loai):
    c = Ctx(spec, loai, co_so_muc=(loai == "ke-hoach"))
    DUNG[loai](c)
    T.so_trang_dau_trang(c.doc, c.sec, True)
    c.doc.core_properties.title = (spec.get("trich_yeu") or spec.get("ten_don") or spec.get("chu_de")
                                   or LOAI[loai]["ten"])[:200]
    c.doc.core_properties.subject = "word-docs:" + loai
    c.doc.core_properties.author = ""
    return c.doc
