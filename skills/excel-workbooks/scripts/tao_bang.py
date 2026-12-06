# -*- coding: utf-8 -*-
"""Biến danh sách thô (CSV hoặc Excel) thành sổ Excel có công thức thật, sheet tổng hợp và biểu đồ thật.

Ví dụ:
  python scripts/tao_bang.py --nguon don-hang.csv --ra ket-qua/bao-cao.xlsx \
      --tinh "Thành tiền=[Số lượng]*[Đơn giá]" --nhom "Khu vực" --gia-tri "Thành tiền" --bieu-do cot

Kết quả có 3 sheet trở lên: Tổng hợp, Bảng tính (có công thức), Dữ liệu gốc (giữ nguyên, không sửa).
"""
import argparse
import csv
import datetime
import io
import os
import re
import sys
import unicodedata

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import Alignment, Border, PatternFill, Side
from openpyxl.styles import Font as _Font
from openpyxl.utils import get_column_letter

TEN_GOC = "Dữ liệu gốc"
TEN_TINH = "Bảng tính"
TEN_TH = "Tổng hợp"


def Font(**kw):  # noqa: N802  luôn dùng Calibri để hiển thị tiếng Việt đẹp, giống nhau giữa các máy
    kw.setdefault("name", "Calibri")
    return _Font(**kw)


FMT_TIEN = '#,##0'
FMT_NGAY = 'dd/mm/yyyy'
FMT_SO = '#,##0.##'
MAU_TD = "1F3864"
TU_TIEN = ("giá", "gia", "tiền", "tien", "lương", "luong", "doanh thu", "chi phí", "chi phi", "thành tiền",
           "vnd", "thanh toán", "thanh toan", "phí", "thưởng", "thuong", "lãi", "lợi nhuận", "loi nhuan", "công nợ")


TU_CHU = ("tên", "ten ", "mã", "loại", "nhóm", "ghi chú", "trạng thái", "xếp loại", "khu vực", "địa chỉ", "mô tả")


def loi(msg):
    print("LỖI: " + msg)
    sys.exit(2)


def bo_dau(s):
    s = unicodedata.normalize("NFD", str(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").lower().strip()


def khoa(s):
    return re.sub(r"\s+", " ", bo_dau(s))


# ------------------------------------------------------------ đọc nguồn
def doc_csv(path):
    raw = open(path, "rb").read()
    text = None
    for enc in ("utf-8-sig", "utf-16", "cp1258", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except Exception:
            continue
    if text is None:
        loi("Không đọc được bảng mã của file CSV. Hãy lưu lại ở dạng UTF-8.")
    dong1 = text.split("\n", 1)[0]
    delim = max([",", ";", "\t", "|"], key=lambda d: dong1.count(d))
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    rows = [r for r in rows if any(c.strip() for c in r)]
    return rows


def doc_xlsx(path, sheet=None):
    wb = load_workbook(path, data_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    rows = []
    for r in ws.iter_rows(values_only=True):
        if r is None or all(c is None or str(c).strip() == "" for c in r):
            continue
        rows.append(list(r))
    return rows


def doc_nguon(path, sheet=None):
    if not os.path.exists(path):
        loi(f"Không thấy file nguồn {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext in (".csv", ".txt", ".tsv"):
        rows = doc_csv(path)
    elif ext in (".xlsx", ".xlsm"):
        rows = doc_xlsx(path, sheet)
    else:
        loi("Chỉ nhận file .csv hoặc .xlsx")
    if len(rows) < 2:
        loi("File nguồn cần có dòng tiêu đề và ít nhất một dòng dữ liệu")
    return rows


# ------------------------------------------------------------ nhận dạng kiểu
def parse_so(v):
    """Trả về (số, là_phần_trăm) hoặc None nếu không phải số."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v), False
    s = str(v).strip()
    if not s:
        return None
    pct = s.endswith("%")
    s = s.rstrip("%").strip()
    s = re.sub(r"(?i)\s*(vnđ|vnd|đồng|đ|₫)\s*$", "", s).strip()
    if not re.fullmatch(r"[-+]?[\d.,\s]+", s) or not any(c.isdigit() for c in s):
        return None
    s = s.replace(" ", "")
    neg = s.startswith("-")
    s = s.lstrip("+-")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s or "." in s:
        sep = "," if "," in s else "."
        parts = s.split(sep)
        if len(parts) > 2:
            s = "".join(parts)
        else:
            if len(parts[1]) == 3 and parts[0] not in ("0", "") and len(parts[0]) <= 3:
                s = "".join(parts)
            elif sep == ",":
                s = parts[0] + "." + parts[1]
    try:
        x = float(s)
    except ValueError:
        return None
    x = -x if neg else x
    return (x / 100.0, True) if pct else (x, False)


def parse_ngay(v):
    if isinstance(v, datetime.datetime):
        return v
    if isinstance(v, datetime.date):
        return datetime.datetime(v.year, v.month, v.day)
    s = str(v).strip()
    m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})", s)
    try:
        if m:
            return datetime.datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?", s)
        if m:
            return datetime.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    return None


def nhan_dang_cot(ten, vals):
    co = [v for v in vals if v is not None and str(v).strip() != ""]
    if not co:
        return "chu"
    n = len(co)
    if sum(1 for v in co if parse_ngay(v)) >= 0.9 * n:
        return "ngay"
    if sum(1 for v in co if parse_so(v)) >= 0.9 * n:
        # mã dạng 0123 giữ dạng chữ
        if any(re.fullmatch(r"0\d+", str(v).strip()) for v in co):
            return "chu"
        if any(w in khoa(ten) for w in TU_TIEN):
            return "tien"
        return "so"
    return "chu"


# ------------------------------------------------------------ công thức
def dich_cong_thuc(biểu, cot_map, hang):
    """Đổi [Tên cột] thành ô cùng dòng, ví dụ [Số lượng] -> D5."""
    def thay(m):
        k = khoa(m.group(1))
        if k not in cot_map:
            loi(f"Công thức nhắc cột '{m.group(1)}' mà bảng không có. Các cột hiện có: "
                + ", ".join(sorted(set(v[1] for v in cot_map.values()))))
        return f"{get_column_letter(cot_map[k][0])}{hang}"
    return re.sub(r"\[([^\]]+)\]", thay, biểu)


def ten_sheet_trich(ten):
    return "'" + ten.replace("'", "''") + "'"


def lam_dep_tieu_de(ws, so_cot, hang=1):
    thin = Side(style="thin", color="BFBFBF")
    for c in range(1, so_cot + 1):
        cell = ws.cell(row=hang, column=c)
        cell.font = Font(bold=True, color="FFFFFF", name="Calibri", size=11)
        cell.fill = PatternFill("solid", fgColor=MAU_TD)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(top=thin, bottom=thin, left=thin, right=thin)
    ws.row_dimensions[hang].height = 30


def do_rong_cot(ws, so_cot, toi_da_dong=300):
    for c in range(1, so_cot + 1):
        m = 8
        for r in range(1, min(ws.max_row, toi_da_dong) + 1):
            v = ws.cell(row=r, column=c).value
            if v is None:
                continue
            s = str(v)
            if s.startswith("="):
                s = "0" * 13
            if isinstance(v, (datetime.date, datetime.datetime)):
                s = "00/00/0000"
            m = max(m, min(len(s), 45))
        ws.column_dimensions[get_column_letter(c)].width = m + 3


def in_ra_trang(ws, so_cot, fit_dai=0):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = fit_dai
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"


# ------------------------------------------------------------ chính
def ra_an_toan(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 2
    while os.path.exists(f"{base}_{i}{ext}"):
        i += 1
    return f"{base}_{i}{ext}"


def main():
    ap = argparse.ArgumentParser(description="Tạo sổ Excel có công thức thật")
    ap.add_argument("--nguon", required=True, help="file .csv hoặc .xlsx dữ liệu thô")
    ap.add_argument("--sheet", help="tên sheet nếu nguồn là .xlsx (mặc định sheet đầu)")
    ap.add_argument("--ra", default="ket-qua/bang.xlsx")
    ap.add_argument("--tinh", action="append", default=[],
                    help='cột công thức: "Thành tiền=[Số lượng]*[Đơn giá]" (lặp được). Tên cột đã có thì thay bằng công thức.')
    ap.add_argument("--nhom", help="cột dùng để gộp nhóm ở sheet Tổng hợp")
    ap.add_argument("--gia-tri", help="các cột cộng tổng theo nhóm, cách nhau dấu phẩy")
    ap.add_argument("--bieu-do", default="cot", choices=["cot", "tron", "duong", "khong"])
    ap.add_argument("--cot-tien", help="các cột là tiền, cách nhau dấu phẩy (mặc định tự nhận theo tên)")
    ap.add_argument("--bang-tra-cuu", action="append", default=[],
                    help='thêm sheet tra cứu cho VLOOKUP: "Bảng giá=bang-gia.csv" (lặp được)')
    ap.add_argument("--tieu-de", default="Báo cáo tổng hợp")
    a = ap.parse_args()

    rows = doc_nguon(a.nguon, a.sheet)
    tieu = [str(c).strip() if c is not None else "" for c in rows[0]]
    if any(t == "" for t in tieu):
        loi("Dòng tiêu đề có ô trống. Hãy ghi tên cho mọi cột ở dòng đầu.")
    if len(set(khoa(t) for t in tieu)) != len(tieu):
        loi("Dòng tiêu đề có hai cột trùng tên.")
    nc = len(tieu)
    data = [list(r) + [None] * (nc - len(r)) for r in rows[1:]]
    data = [r[:nc] for r in data]
    n = len(data)

    kieu = [nhan_dang_cot(tieu[j], [r[j] for r in data]) for j in range(nc)]
    if a.cot_tien:
        for t in a.cot_tien.split(","):
            k = khoa(t)
            for j in range(nc):
                if khoa(tieu[j]) == k:
                    kieu[j] = "tien"

    wb = Workbook()
    ws_th = wb.active
    ws_th.title = TEN_TH
    ws_t = wb.create_sheet(TEN_TINH)
    ws_g = wb.create_sheet(TEN_GOC)

    # ---- Dữ liệu gốc: giữ nguyên từng ô như trong file nguồn
    for r in rows:
        ws_g.append([c for c in r])
    lam_dep_tieu_de(ws_g, nc)
    ws_g.freeze_panes = "A2"
    do_rong_cot(ws_g, nc)

    # ---- Bảng tính: kiểu thật + công thức
    cot_ten = list(tieu)
    cot_kieu = list(kieu)
    cong_thuc = {}  # chỉ số cột -> chuỗi công thức dạng [..]
    for yc in a.tinh:
        if "=" not in yc:
            loi(f'Cột công thức phải có dạng "Tên cột=công thức", nhận được: {yc}')
        ten, bt = yc.split("=", 1)
        ten = ten.strip()
        bt = bt.strip().lstrip("=")
        k = khoa(ten)
        idx = next((j for j, t in enumerate(cot_ten) if khoa(t) == k), None)
        if idx is None:
            cot_ten.append(ten)
            if any(w in ten.lower() for w in TU_CHU) and not any(w in khoa(ten) for w in TU_TIEN):
                cot_kieu.append("chu")
            else:
                cot_kieu.append("tien" if any(w in khoa(ten) for w in TU_TIEN) else "so")
            idx = len(cot_ten) - 1
        else:
            if cot_kieu[idx] == "chu" or (any(w in ten.lower() for w in TU_CHU) and not any(w in khoa(ten) for w in TU_TIEN)):
                cot_kieu[idx] = "chu"
            else:
                cot_kieu[idx] = "tien" if any(w in khoa(ten) for w in TU_TIEN) or cot_kieu[idx] == "tien" else "so"
        cong_thuc[idx] = bt
    nct = len(cot_ten)

    # sheet tra cứu
    for yc in a.bang_tra_cuu:
        if "=" not in yc:
            loi('--bang-tra-cuu phải có dạng "Tên sheet=file.csv"')
        ten, f = yc.split("=", 1)
        rr = doc_nguon(f.strip())
        wsx = wb.create_sheet(ten.strip()[:31])
        for r in rr:
            row = []
            for c in r:
                p = parse_so(c)
                row.append(p[0] if p and not p[1] and not re.fullmatch(r"0\d+", str(c).strip()) else c)
            wsx.append(row)
        lam_dep_tieu_de(wsx, len(rr[0]))
        wsx.freeze_panes = "A2"
        do_rong_cot(wsx, len(rr[0]))
        for r in range(2, wsx.max_row + 1):
            for c in range(1, wsx.max_column + 1):
                if isinstance(wsx.cell(r, c).value, float):
                    wsx.cell(r, c).number_format = FMT_TIEN

    cot_map = {khoa(t): (j + 1, t) for j, t in enumerate(cot_ten)}
    for j, t in enumerate(cot_ten):
        ws_t.cell(row=1, column=j + 1, value=t)
    for i, r in enumerate(data):
        hang = i + 2
        for j in range(nct):
            cell = ws_t.cell(row=hang, column=j + 1)
            if j in cong_thuc:
                cell.value = "=" + dich_cong_thuc(cong_thuc[j], cot_map, hang)
            else:
                v = r[j] if j < nc else None
                if v is None or str(v).strip() == "":
                    cell.value = None
                elif cot_kieu[j] == "ngay":
                    d = parse_ngay(v)
                    cell.value = d if d else v
                elif cot_kieu[j] in ("so", "tien"):
                    p = parse_so(v)
                    cell.value = p[0] if p else v
                    if p and p[0] == int(p[0]) and not p[1]:
                        cell.value = int(p[0])
                else:
                    cell.value = str(v).strip() if not isinstance(v, (int, float)) else v
            if cot_kieu[j] == "tien":
                cell.number_format = FMT_TIEN
            elif cot_kieu[j] == "so":
                cell.number_format = FMT_SO
            elif cot_kieu[j] == "ngay":
                cell.number_format = FMT_NGAY
                cell.alignment = Alignment(horizontal="center")
            if cot_kieu[j] in ("so", "tien"):
                cell.alignment = Alignment(horizontal="right")
    lam_dep_tieu_de(ws_t, nct)
    ws_t.freeze_panes = "A2"
    cuoi = n + 1
    ws_t.auto_filter.ref = f"A1:{get_column_letter(nct)}{cuoi}"

    # cột chọn để cộng tổng
    if a.gia_tri:
        gt = []
        for t in a.gia_tri.split(","):
            k = khoa(t)
            if k not in cot_map:
                loi(f"--gia-tri nhắc cột '{t}' không có. Cột hiện có: " + ", ".join(cot_ten))
            gt.append(cot_map[k][0])
    else:
        tien = [j + 1 for j, k in enumerate(cot_kieu) if k == "tien"]
        so = [j + 1 for j, k in enumerate(cot_kieu) if k == "so"]
        gt = tien[-1:] if tien else so[-1:]
        if gt:
            print("Tự chọn cột cộng tổng:", cot_ten[gt[0] - 1], "(đổi bằng --gia-tri)")
    # hàng Tổng cộng ở Bảng tính
    hang_tong = cuoi + 1
    ws_t.cell(row=hang_tong, column=1, value="Tổng cộng").font = Font(bold=True)
    tong_cols = sorted(set(gt + [j + 1 for j in cong_thuc if cot_kieu[j] in ("so", "tien")]))
    for c in tong_cols:
        L = get_column_letter(c)
        cell = ws_t.cell(row=hang_tong, column=c, value=f"=SUM({L}2:{L}{cuoi})")
        cell.font = Font(bold=True)
        cell.number_format = FMT_TIEN
        cell.border = Border(top=Side(style="medium"))
    do_rong_cot(ws_t, nct)
    for j in cong_thuc:
        if cot_kieu[j] == "chu":
            ws_t.column_dimensions[get_column_letter(j + 1)].width = 30
    in_ra_trang(ws_t, nct)

    # ---- Tổng hợp
    if a.nhom:
        k = khoa(a.nhom)
        if k not in cot_map:
            loi(f"--nhom nhắc cột '{a.nhom}' không có. Cột hiện có: " + ", ".join(cot_ten))
        gcol = cot_map[k][0]
    else:
        gcol = None
        for j, t in enumerate(cot_ten):
            if cot_kieu[j] == "chu" and j not in cong_thuc:
                dist = set(str(r[j]).strip() for r in data if r[j] not in (None, ""))
                if 2 <= len(dist) <= 15 and len(dist) < n:
                    gcol = j + 1
                    break
        if gcol:
            print("Tự chọn cột nhóm:", cot_ten[gcol - 1], "(đổi bằng --nhom)")
    ws_th["A1"] = a.tieu_de
    ws_th["A1"].font = Font(bold=True, size=16, color=MAU_TD)
    ws_th["A2"] = f"Tổng hợp từ sheet '{TEN_TINH}', cập nhật tự động theo công thức."
    ws_th["A2"].font = Font(italic=True, color="595959")
    rt = ten_sheet_trich(TEN_TINH)
    hang0 = 4
    chart_ref = None
    if gcol and gt:
        # danh sách nhóm theo thứ tự xuất hiện (là nhãn, không phải số)
        j = gcol - 1
        if j in cong_thuc:
            loi("Cột nhóm không được là cột công thức.")
        nhom_ds = []
        for r in data:
            v = str(r[j]).strip() if r[j] not in (None, "") else ""
            if v and v not in nhom_ds:
                nhom_ds.append(v)
        if len(nhom_ds) > 40:
            loi(f"Cột nhóm '{cot_ten[j]}' có {len(nhom_ds)} giá trị khác nhau, quá nhiều để gộp. Chọn cột khác bằng --nhom.")
        tieu_th = [cot_ten[gcol - 1]]
        for c in gt:
            tieu_th.append(f"Tổng {cot_ten[c - 1]}")
        tieu_th.append("Số dòng")
        tieu_th.append(f"Tỷ trọng {cot_ten[gt[0] - 1]}")
        for c, t in enumerate(tieu_th, start=1):
            ws_th.cell(row=hang0, column=c, value=t)
        lam_dep_tieu_de(ws_th, len(tieu_th), hang0)
        Lg = get_column_letter(gcol)
        rg = f"{rt}!${Lg}$2:${Lg}${cuoi}"
        r1 = hang0 + 1
        for i, ten in enumerate(nhom_ds):
            r = r1 + i
            ws_th.cell(row=r, column=1, value=ten)
            for k2, c in enumerate(gt, start=2):
                Lc = get_column_letter(c)
                cell = ws_th.cell(row=r, column=k2, value=f"=SUMIF({rg},$A{r},{rt}!${Lc}$2:${Lc}${cuoi})")
                cell.number_format = FMT_TIEN
            ncnt = len(gt) + 2
            ws_th.cell(row=r, column=ncnt, value=f"=COUNTIF({rg},$A{r})").number_format = "0"
            col_tt = get_column_letter(2)
            ws_th.cell(row=r, column=ncnt + 1,
                       value=f"=IF({col_tt}${r1 + len(nhom_ds)}=0,0,{col_tt}{r}/{col_tt}${r1 + len(nhom_ds)})").number_format = "0.0%"
        rtong = r1 + len(nhom_ds)
        ws_th.cell(row=rtong, column=1, value="Tổng cộng").font = Font(bold=True)
        for c in range(2, len(gt) + 3):
            L = get_column_letter(c)
            cell = ws_th.cell(row=rtong, column=c, value=f"=SUM({L}{r1}:{L}{rtong - 1})")
            cell.font = Font(bold=True)
            cell.number_format = FMT_TIEN if c <= len(gt) + 1 else "0"
            cell.border = Border(top=Side(style="medium"))
        cc = len(gt) + 3
        cell = ws_th.cell(row=rtong, column=cc, value=f"=SUM({get_column_letter(cc)}{r1}:{get_column_letter(cc)}{rtong - 1})")
        cell.number_format = "0.0%"
        cell.font = Font(bold=True)
        cell.border = Border(top=Side(style="medium"))
        # kiểm khớp và thống kê nhanh
        Lc0 = get_column_letter(gt[0])
        rr = rtong + 2
        ws_th.cell(row=rr, column=1, value="Thống kê nhanh: " + cot_ten[gt[0] - 1]).font = Font(bold=True)
        thong_ke = [("Tổng", f"=SUM({rt}!{Lc0}2:{Lc0}{cuoi})"), ("Trung bình mỗi dòng", f"=AVERAGE({rt}!{Lc0}2:{Lc0}{cuoi})"),
                    ("Lớn nhất", f"=MAX({rt}!{Lc0}2:{Lc0}{cuoi})"), ("Nhỏ nhất", f"=MIN({rt}!{Lc0}2:{Lc0}{cuoi})"),
                    ("Chênh lệch giữa tổng nhóm và tổng sheet (phải bằng 0)", f"=B{rtong}-SUM({rt}!{Lc0}2:{Lc0}{cuoi})")]
        for i, (nhan, fm) in enumerate(thong_ke, start=1):
            ws_th.cell(row=rr + i, column=1, value=nhan)
            cell = ws_th.cell(row=rr + i, column=2, value=fm)
            cell.number_format = FMT_TIEN
        do_rong_cot(ws_th, len(tieu_th))
        ws_th.column_dimensions["A"].width = max(ws_th.column_dimensions["A"].width or 10, 28)
        chart_ref = (hang0, r1, rtong - 1, len(nhom_ds), rr + len(thong_ke) + 2)
    else:
        # không có cột nhóm: chỉ tổng các cột số
        ws_th.cell(row=hang0, column=1, value="Chỉ tiêu")
        ws_th.cell(row=hang0, column=2, value="Giá trị")
        lam_dep_tieu_de(ws_th, 2, hang0)
        r = hang0 + 1
        for c in tong_cols or gt:
            L = get_column_letter(c)
            ws_th.cell(row=r, column=1, value=f"Tổng {cot_ten[c - 1]}")
            ws_th.cell(row=r, column=2, value=f"=SUM({rt}!{L}2:{L}{cuoi})").number_format = FMT_TIEN
            r += 1
        ws_th.cell(row=r, column=1, value="Số dòng dữ liệu")
        ws_th.cell(row=r, column=2, value=f"=COUNTA({rt}!A2:A{cuoi})")
        do_rong_cot(ws_th, 2)
        ws_th.column_dimensions["A"].width = 34
        print("CHÚ Ý: không có cột nhóm nên không vẽ biểu đồ. Dùng --nhom nếu muốn gộp theo nhóm.")

    # ---- biểu đồ thật
    if chart_ref and a.bieu_do != "khong":
        hang_th, r1, r2, nn, vi_tri = chart_ref
        if a.bieu_do == "cot":
            ch = BarChart()
            ch.type = "col"
        elif a.bieu_do == "duong":
            ch = LineChart()
        else:
            ch = PieChart()
        ch.title = f"{cot_ten[gt[0] - 1]} theo {cot_ten[gcol - 1]}"
        data_ref = Reference(ws_th, min_col=2, max_col=1 + len(gt) if a.bieu_do != "tron" else 2, min_row=hang_th, max_row=r2)
        cats = Reference(ws_th, min_col=1, min_row=r1, max_row=r2)
        ch.add_data(data_ref, titles_from_data=True)
        ch.set_categories(cats)
        if a.bieu_do != "tron":
            ch.y_axis.title = cot_ten[gt[0] - 1]
            ch.x_axis.title = cot_ten[gcol - 1]
            ch.y_axis.number_format = '#,##0'
            ch.x_axis.delete = False
            ch.y_axis.delete = False
            if len(gt) == 1:
                ch.legend = None
            else:
                ch.legend.position = "b"
        else:
            ch.dataLabels = DataLabelList()
            ch.dataLabels.showPercent = True
            ch.dataLabels.showVal = False
            ch.dataLabels.showCatName = False
            ch.dataLabels.showSerName = False
            ch.dataLabels.showLeaderLines = False
        ch.height = 9
        ch.width = 18
        ws_th.add_chart(ch, f"A{vi_tri}")
    ws_th.sheet_view.showGridLines = False
    in_ra_trang(ws_th, 6, 1)
    ws_th.print_title_rows = None
    ws_th.page_setup.orientation = "portrait"
    wb.active = 0

    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    out = ra_an_toan(a.ra)
    wb.properties.creator = ""
    wb.save(out)
    nct_dem = sum(1 for row in ws_t.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
    nth_dem = sum(1 for row in ws_th.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
    print(f"Đã tạo {n} dòng dữ liệu; công thức ở '{TEN_TINH}': {nct_dem}, ở '{TEN_TH}': {nth_dem}.")
    print("Các sheet:", ", ".join(wb.sheetnames))
    print("FILE RA:", out)
    print("Việc tiếp theo: chạy scripts/kiem_tra.py trên file này, chưa được báo xong khi chưa chạy.")


if __name__ == "__main__":
    main()
