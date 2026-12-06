# -*- coding: utf-8 -*-
"""P1: so sánh hai kỳ (ví dụ đơn hàng tháng 9 và tháng 10) thành MỘT sổ Excel.

Ví dụ:
  python scripts/so_hai_ky.py --truoc don-hang-thang-9.csv --nay don-hang-thang-10.csv \
      --tinh "Thành tiền=[Số lượng]*[Đơn giá]" --nhom "Khu vực" --nhom "Tên hàng" --gia-tri "Thành tiền" \
      --nhan-truoc "Tháng 9" --nhan-nay "Tháng 10" --ra ket-qua/so-sanh.xlsx

Sổ ra có: sheet 'So sánh' (giá trị kỳ trước, kỳ này, chênh lệch, % thay đổi, trạng thái, tất cả là công thức
trỏ về sheet dữ liệu), sheet dữ liệu đã đổi kiểu của từng kỳ, sheet dữ liệu gốc của từng kỳ (giữ nguyên).
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import os
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_rong_chung as P  # noqa: E402
from mo_rong_chung import (FMT_PCT, FMT_TIEN, Font, khoa, loi, nhan_dang_cot, ten_sheet_an_toan,  # noqa: E402
                       ten_sheet_trich, trong)
from openpyxl import Workbook  # noqa: E402
from openpyxl.chart import BarChart, Reference  # noqa: E402
from openpyxl.formatting.rule import FormulaRule  # noqa: E402
from openpyxl.styles import Alignment, Border, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

TEN_SS = "So sánh"
TOI_DA_NHOM = 40


def cong_thuc_tong(rng_nhom, o_nhan, rng_gt, nhan):
    return P.f_sumifs(rng_gt, [(rng_nhom, o_nhan, nhan)])


def cong_thuc_dem(rng_nhom, o_nhan, nhan):
    return P.f_countifs([(rng_nhom, o_nhan, nhan)])


def cong_thuc_pct(b, c, d):
    return f'IF({b}=0,IF({c}=0,0,"n/a"),{d}/ABS({b}))'


def cong_thuc_trang_thai(d, g, h):
    return (f'IF(AND({g}=0,{h}=0),"",IF({g}=0,"Mới xuất hiện",IF({h}=0,"Biến mất",'
            f'IF(ROUND({d},2)>0,"Tăng",IF(ROUND({d},2)<0,"Giảm","Không đổi")))))')


def main(argv=None):
    ap = argparse.ArgumentParser(description="So sánh hai kỳ thành một sổ Excel có công thức thật")
    ap.add_argument("--truoc", required=True, help="file kỳ trước (.csv hoặc .xlsx)")
    ap.add_argument("--nay", required=True, help="file kỳ này, cùng cấu trúc cột với kỳ trước")
    ap.add_argument("--sheet-truoc", help="tên sheet nếu kỳ trước là .xlsx (mặc định sheet đầu)")
    ap.add_argument("--sheet-nay", help="tên sheet nếu kỳ này là .xlsx (mặc định sheet đầu)")
    ap.add_argument("--ra", default="ket-qua/so-sanh.xlsx")
    ap.add_argument("--tinh", action="append", default=[],
                    help='cột công thức, áp cho cả hai kỳ: "Thành tiền=[Số lượng]*[Đơn giá]" (lặp được)')
    ap.add_argument("--nhom", action="append", default=[], help="cột gộp nhóm (lặp được, mỗi cột một bảng so sánh)")
    ap.add_argument("--gia-tri", help="cột số để cộng (mặc định cột tiền cuối cùng)")
    ap.add_argument("--nhan-truoc", default="Kỳ trước", help="tên gọi kỳ trước, ví dụ 'Tháng 9'")
    ap.add_argument("--nhan-nay", default="Kỳ này", help="tên gọi kỳ này, ví dụ 'Tháng 10'")
    ap.add_argument("--bieu-do", default="cot", choices=["cot", "khong"])
    ap.add_argument("--tang-la-xau", action="store_true", help="đảo màu: tăng tô đỏ, giảm tô xanh (dùng cho chi phí)")
    ap.add_argument("--tieu-de", default="So sánh hai kỳ")
    a = ap.parse_args(argv)

    if khoa(a.nhan_truoc) == khoa(a.nhan_nay):
        loi("Tên hai kỳ phải khác nhau (--nhan-truoc, --nhan-nay).")
    t1, d1, raw1 = P.doc_bang(a.truoc, a.sheet_truoc)
    t2, d2, raw2 = P.doc_bang(a.nay, a.sheet_nay)
    k1, k2 = [khoa(t) for t in t1], [khoa(t) for t in t2]
    if set(k1) != set(k2):
        thieu = [t for t in t1 if khoa(t) not in k2]
        thua = [t for t in t2 if khoa(t) not in k1]
        loi("Hai file không cùng cấu trúc cột. "
            + (f"Kỳ này thiếu cột: {', '.join(thieu)}. " if thieu else "")
            + (f"Kỳ này thừa cột: {', '.join(thua)}. " if thua else "")
            + "Hãy đưa hai file về cùng tên cột rồi chạy lại.")
    idx = [k2.index(k) for k in k1]
    d2 = [[r[i] for i in idx] for r in d2]
    nc = len(t1)
    if not d1 or not d2:
        loi("Mỗi kỳ cần ít nhất một dòng dữ liệu.")

    kieu = [nhan_dang_cot(t1[j], [r[j] for r in d1 + d2]) for j in range(nc)]

    # cột nhóm: chọn trước để điền "(Trống)" cho ô trống
    nhom_ds = list(a.nhom)
    if not nhom_ds:
        for j in range(nc):
            if kieu[j] == "chu":
                dist = set(str(r[j]).strip().lower() for r in d1 + d2 if not trong(r[j]))
                if 2 <= len(dist) <= 15 and len(dist) < len(d1) + len(d2):
                    nhom_ds = [t1[j]]
                    print("Tự chọn cột nhóm:", t1[j], "(đổi bằng --nhom)")
                    break
    if not nhom_ds:
        loi("Chưa biết gộp theo cột nào. Dùng --nhom \"Tên cột\" (cột chữ như Khu vực, Sản phẩm).")
    for g in nhom_ds:
        if khoa(g) not in k1:
            loi(f"--nhom nhắc cột '{g}' không có. Cột hiện có: " + ", ".join(t1))
        j = k1.index(khoa(g))
        if kieu[j] != "chu":
            loi(f"Cột nhóm '{g}' không phải cột chữ (đang nhận là {kieu[j]}). Chọn cột chữ như Khu vực, Sản phẩm.")
        for dd in (d1, d2):
            for r in dd:
                if trong(r[j]):
                    r[j] = "(Trống)"

    wb = Workbook()
    ws_ss = wb.active
    ws_ss.title = TEN_SS
    ten_truoc = ten_sheet_an_toan(a.nhan_truoc, [TEN_SS])
    ten_nay = ten_sheet_an_toan(a.nhan_nay, [TEN_SS, ten_truoc])
    ws_t1 = wb.create_sheet(ten_truoc)
    ws_t2 = wb.create_sheet(ten_nay)
    ten_g1 = ten_sheet_an_toan("Gốc " + a.nhan_truoc[:26], [TEN_SS, ten_truoc, ten_nay])
    ten_g2 = ten_sheet_an_toan("Gốc " + a.nhan_nay[:26], [TEN_SS, ten_truoc, ten_nay, ten_g1])
    ws_g1 = wb.create_sheet(ten_g1)
    ws_g2 = wb.create_sheet(ten_g2)

    P.ghi_goc(ws_g1, raw1, nc)
    P.ghi_goc(ws_g2, raw2, nc)
    b1 = P.BangTinh(ws_t1, t1, kieu, d1)
    b2 = P.BangTinh(ws_t2, t1, kieu, d2)
    for yc in a.tinh:
        if "=" not in yc:
            loi(f'Cột công thức phải có dạng "Tên cột=công thức", nhận được: {yc}')
        ten, bt = yc.split("=", 1)
        if khoa(ten) in k1 and kieu[k1.index(khoa(ten))] == "chu":
            loi(f"Cột '{ten.strip()}' là cột chữ, không thay bằng công thức được.")
        for b in (b1, b2):
            b.them_chuoi(ten.strip(), bt)
    b1.hoan_tat()
    b2.hoan_tat()

    # cột giá trị
    if a.gia_tri:
        if khoa(a.gia_tri) not in b1.cot_map:
            loi(f"--gia-tri nhắc cột '{a.gia_tri}' không có. Cột hiện có: " + ", ".join(b1.cot_ten))
        gt = b1.cot_ten[b1.cot_map[khoa(a.gia_tri)][0] - 1]
    else:
        tien = [t for t, k in zip(b1.cot_ten, b1.cot_kieu) if k == "tien"]
        so = [t for t, k in zip(b1.cot_ten, b1.cot_kieu) if k == "so"]
        gt = (tien or so or [None])[-1]
        if not gt:
            loi("Không thấy cột số để cộng. Dùng --gia-tri \"Tên cột\" hoặc thêm --tinh.")
        print("Tự chọn cột cộng tổng:", gt, "(đổi bằng --gia-tri)")
    kieu_gt = b1.cot_kieu[b1.cot_map[khoa(gt)][0] - 1]
    if kieu_gt not in ("so", "tien"):
        loi(f"Cột giá trị '{gt}' không phải cột số (đang nhận là {kieu_gt}).")
    fm_gt = FMT_TIEN if kieu_gt == "tien" else "#,##0.##"
    v1, v2 = b1.rng(gt), b2.rng(gt)

    # giá trị Python chỉ để SẮP THỨ TỰ nhóm (số trong sổ vẫn là công thức)
    val1, val2 = b1.gia_tri_cot(gt), b2.gia_tri_cot(gt)

    ws = ws_ss
    ws.sheet_view.showGridLines = False
    ws["A1"] = a.tieu_de
    ws["A1"].font = Font(bold=True, size=16, color=P.MAU_TD)
    ws["A2"] = (f"So sánh {a.nhan_nay} với {a.nhan_truoc}. Mọi số là công thức trỏ về sheet "
                f"'{ten_truoc}' và '{ten_nay}'; sửa dữ liệu ở hai sheet đó thì bảng này tự tính lại.")
    ws["A2"].font = Font(italic=True, color="595959")
    xanh = dict(fill=PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"), font=Font(color="006100"))
    do = dict(fill=PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid"), font=Font(color="9C0006"))
    mau_tang, mau_giam = (do, xanh) if a.tang_la_xau else (xanh, do)
    mau_moi = dict(fill=PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid"), font=Font(color="1F4E78"))
    mau_mat = dict(fill=PatternFill(start_color="FFE699", end_color="FFE699", fill_type="solid"), font=Font(color="7F6000"))
    thin = Side(style="thin", color="BFBFBF")
    vien = Border(top=thin, bottom=thin, left=thin, right=thin)
    tren = Border(top=Side(style="medium"))

    def tieu_de_bang(hang, ten_nhom, so_cot=8):
        cac = [ten_nhom, a.nhan_truoc, a.nhan_nay, "Chênh lệch", "% thay đổi", "Trạng thái",
               f"Số dòng {a.nhan_truoc}", f"Số dòng {a.nhan_nay}"][:so_cot]
        for c, t in enumerate(cac, start=1):
            ws.cell(row=hang, column=c, value=t)
        P.lam_dep_tieu_de(ws, so_cot, hang)

    def ghi_so(r, b_f, c_f, fm, nhan=None, dem=None, dam=False):
        """Ghi một dòng B..F (+G,H nếu có) với chênh lệch, %, trạng thái."""
        ws.cell(row=r, column=2, value="=" + b_f).number_format = fm
        ws.cell(row=r, column=3, value="=" + c_f).number_format = fm
        ws.cell(row=r, column=4, value=f"=C{r}-B{r}").number_format = fm
        e = ws.cell(row=r, column=5, value="=" + cong_thuc_pct(f"B{r}", f"C{r}", f"D{r}"))
        e.number_format = FMT_PCT
        e.alignment = Alignment(horizontal="right")
        if dem:
            ws.cell(row=r, column=7, value="=" + dem[0]).number_format = "0"
            ws.cell(row=r, column=8, value="=" + dem[1]).number_format = "0"
            ws.cell(row=r, column=6, value="=" + cong_thuc_trang_thai(f"D{r}", f"G{r}", f"H{r}"))
        for c in range(2, 9):
            ws.cell(row=r, column=c).border = vien
            if dam:
                ws.cell(row=r, column=c).font = Font(bold=True)

    def to_mau(r1, r2):
        """Tô màu theo dấu chênh lệch + trạng thái mới/biến mất."""
        rg_d = f"D{r1}:F{r2}"
        ws.conditional_formatting.add(f"F{r1}:F{r2}", FormulaRule(formula=[f'$F{r1}="Mới xuất hiện"'], stopIfTrue=True, **mau_moi))
        ws.conditional_formatting.add(f"F{r1}:F{r2}", FormulaRule(formula=[f'$F{r1}="Biến mất"'], stopIfTrue=True, **mau_mat))
        ws.conditional_formatting.add(rg_d, FormulaRule(formula=[f"$D{r1}>0"], **mau_tang))
        ws.conditional_formatting.add(rg_d, FormulaRule(formula=[f"$D{r1}<0"], **mau_giam))

    cac_bang = []
    # ---- tổng quan
    r0 = 4
    ws.cell(row=r0, column=1, value="Tổng quan").font = Font(bold=True, size=12, color=P.MAU_TD)
    tieu_de_bang(r0 + 1, "Chỉ tiêu", 5)
    rt, rs, rtb = r0 + 2, r0 + 3, r0 + 4
    ws.cell(row=rt, column=1, value=f"Tổng {gt}")
    ghi_so(rt, f"SUM({v1})", f"SUM({v2})", fm_gt)
    ws.cell(row=rs, column=1, value="Số dòng dữ liệu")
    ghi_so(rs, f"ROWS({v1})", f"ROWS({v2})", "0")
    ws.cell(row=rtb, column=1, value="Trung bình mỗi dòng")
    ghi_so(rtb, f"IF(B{rs}=0,0,B{rt}/B{rs})", f"IF(C{rs}=0,0,C{rt}/C{rs})", fm_gt)
    to_mau(rt, rtb)
    tong_quan = {"hdr": r0 + 1, "first": rt, "last": rtb}
    r_tiep = rtb + 2

    # ---- từng bảng theo nhóm
    for g in nhom_ds:
        gj = k1.index(khoa(g))
        gten = b1.cot_ten[gj]
        g1, g2 = b1.rng(gten), b2.rng(gten)
        nhan_hien, thu_tu = {}, []
        sum1, sum2 = {}, {}
        for src, val, sm in ((d1, val1, sum1), (d2, val2, sum2)):
            for i, r in enumerate(src):
                v = str(r[gj]).strip()
                kk = v.lower()
                if kk not in nhan_hien:
                    nhan_hien[kk] = v
                    thu_tu.append(kk)
                if val is not None and isinstance(val[i], (int, float)):
                    sm[kk] = sm.get(kk, 0.0) + val[i]
        if len(thu_tu) > TOI_DA_NHOM:
            loi(f"Cột nhóm '{gten}' có {len(thu_tu)} giá trị khác nhau, quá nhiều để so sánh (tối đa {TOI_DA_NHOM}). Chọn cột khác bằng --nhom.")
        if val1 is not None and val2 is not None:
            thu_tu.sort(key=lambda kk: (-sum2.get(kk, 0.0), -sum1.get(kk, 0.0), kk))
        nn = len(thu_tu)
        hang_tieu = r_tiep
        ws.cell(row=hang_tieu, column=1, value=f"So sánh theo {gten}").font = Font(bold=True, size=12, color=P.MAU_TD)
        hdr = hang_tieu + 1
        tieu_de_bang(hdr, gten)
        r1 = hdr + 1
        r2 = r1 + nn - 1
        for i, kk in enumerate(thu_tu):
            r = r1 + i
            nhan = nhan_hien[kk]
            ws.cell(row=r, column=1, value=nhan).border = vien
            o = f"$A{r}"
            ghi_so(r, cong_thuc_tong(g1, o, v1, nhan), cong_thuc_tong(g2, o, v2, nhan), fm_gt,
                   dem=(cong_thuc_dem(g1, o, nhan), cong_thuc_dem(g2, o, nhan)))
        rtong = r2 + 1
        ws.cell(row=rtong, column=1, value="Tổng cộng").font = Font(bold=True)
        ghi_so(rtong, f"SUM(B{r1}:B{r2})", f"SUM(C{r1}:C{r2})", fm_gt, dam=True,
               dem=(f"SUM(G{r1}:G{r2})", f"SUM(H{r1}:H{r2})"))
        for c in range(1, 9):
            ws.cell(row=rtong, column=c).border = tren
        rchk = rtong + 1
        ws.cell(row=rchk, column=1, value="Đối chiếu với tổng sheet dữ liệu (phải bằng 0)").font = Font(italic=True, color="595959")
        ws.cell(row=rchk, column=2, value=f"=B{rtong}-SUM({v1})").number_format = fm_gt
        ws.cell(row=rchk, column=3, value=f"=C{rtong}-SUM({v2})").number_format = fm_gt
        ws.cell(row=rchk, column=7, value=f"=G{rtong}-ROWS({v1})").number_format = "0"
        ws.cell(row=rchk, column=8, value=f"=H{rtong}-ROWS({v2})").number_format = "0"
        for c in (2, 3, 7, 8):
            ws.cell(row=rchk, column=c).font = Font(italic=True, color="595959")
        to_mau(r1, rtong)
        cac_bang.append({"nhom": gten, "hdr": hdr, "first": r1, "last": r2, "tong": rtong, "chk": rchk, "n": nn})
        # biểu đồ hai kỳ cạnh nhau
        if a.bieu_do == "cot":
            ch = BarChart()
            ch.type = "col"
            ch.grouping = "clustered"
            ch.title = f"{gt} theo {gten}: {a.nhan_truoc} và {a.nhan_nay}"
            ch.add_data(Reference(ws, min_col=2, max_col=3, min_row=hdr, max_row=r2), titles_from_data=True)
            ch.set_categories(Reference(ws, min_col=1, min_row=r1, max_row=r2))
            ch.x_axis.delete = False
            ch.y_axis.delete = False
            ch.y_axis.number_format = "#,##0"
            ch.y_axis.title = gt
            ch.x_axis.title = gten
            ch.legend.position = "b"
            for s, mau in zip(ch.series, ("9DB7D5", "1F3864")):
                s.graphicalProperties.solidFill = mau
            ch.height, ch.width = 8.5, 19
            ws.add_chart(ch, f"J{hdr}")
        r_tiep = max(rchk + 2, hdr + 19 if a.bieu_do == "cot" else 0)

    ws.cell(row=r_tiep, column=1,
            value="n/a: kỳ trước bằng 0 nên không tính được phần trăm. % thay đổi = chênh lệch / |giá trị kỳ trước|.").font = Font(italic=True, color="595959")
    ws.cell(row=r_tiep + 1, column=1,
            value="Trạng thái: 'Mới xuất hiện' = nhóm chỉ có ở kỳ này; 'Biến mất' = nhóm chỉ có ở kỳ trước.").font = Font(italic=True, color="595959")
    for col, w in zip("ABCDEFGH", (34, 16, 16, 16, 13, 17, 15, 15)):
        ws.column_dimensions[col].width = w
    P.in_ra_trang(ws, 8, 0)
    ws.print_title_rows = None
    wb.active = 0

    P.luu_cau_hinh(wb, {
        "loai": "so-hai-ky", "phien_ban": 1, "sheet_tong_hop": [TEN_SS], "nhan": [a.nhan_truoc, a.nhan_nay],
        "sheet": [ten_truoc, ten_nay], "goc": [ten_g1, ten_g2], "nhom": [b["nhom"] for b in cac_bang],
        "gia_tri": gt, "tinh": list(a.tinh), "tang_la_xau": a.tang_la_xau, "co_bieu_do": a.bieu_do == "cot",
        "nguon": [os.path.basename(a.truoc), os.path.basename(a.nay)], "sheet_nguon": [a.sheet_truoc, a.sheet_nay], "bang": cac_bang, "tong_quan": tong_quan,
    })
    out_dir = os.path.dirname(os.path.abspath(a.ra))
    os.makedirs(out_dir, exist_ok=True)
    out = P.ra_an_toan(a.ra)
    wb.properties.creator = ""
    wb.save(out)
    dem = sum(1 for sh in wb.worksheets for row in sh.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
    print(f"Đã so sánh {len(d2)} dòng ({a.nhan_nay}) với {len(d1)} dòng ({a.nhan_truoc}); {len(cac_bang)} bảng theo nhóm; {dem} công thức.")
    print("Các sheet:", ", ".join(wb.sheetnames))
    print("FILE RA:", out)
    print("Việc tiếp theo: chạy scripts/kiem_bao_cao.py trên file này với --nguon kỳ trước --nguon kỳ này, chưa được báo xong khi chưa chạy.")


if __name__ == "__main__":
    main()
