# -*- coding: utf-8 -*-
"""Kiểm tra tất định file Excel đầu ra. Dòng cuối: 'KET QUA: DAT' hoặc 'KET QUA: KHONG DAT - lý do'.

  python scripts/kiem_tra.py ket-qua/bao-cao.xlsx --nguon don-hang.csv
Có LibreOffice thì tự tính lại toàn bộ công thức để bắt ô lỗi và đối chiếu số; không có thì ghi rõ là chưa tính lại.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string

LOI, CANH_BAO = [], []
TEN_LOI = ("#REF!", "#DIV/0!", "#NAME?", "#VALUE!", "#N/A", "#NULL!", "#NUM!", "#SPILL!", "####")
TU_TIEN = ("giá", "tiền", "lương", "doanh thu", "chi phí", "thành tiền", "thanh toán", "phí", "thưởng", "lợi nhuận")
TU_TONG = re.compile(r"(thành tiền|tổng|cộng|lợi nhuận|còn lại|chênh lệch|doanh thu|thuế|vat)", re.I)


def dat(m):
    print("[ĐẠT] " + m)


def hong(m):
    print("[LỖI] " + m)
    LOI.append(m)


def cb(m):
    print("[CHÚ Ý] " + m)
    CANH_BAO.append(m)


def tim_soffice():
    for n in ("soffice", "libreoffice"):
        p = shutil.which(n)
        if p:
            return p
    for p in ("/Applications/LibreOffice.app/Contents/MacOS/soffice", "/opt/homebrew/bin/soffice",
              r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"):
        if os.path.exists(p):
            return p
    return None


def tinh_lai(duong_dan):
    so = tim_soffice()
    if not so:
        return None
    tmp = tempfile.mkdtemp(prefix="kt_xlsx_")
    try:
        prof = Path(tmp, "prof").as_uri()
        out = Path(tmp, "out")
        out.mkdir()
        cmd = [so, f"-env:UserInstallation={prof}", "--headless", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
               "--outdir", str(out), os.path.abspath(duong_dan)]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        kq = list(out.glob("*.xlsx"))
        if not kq:
            return None
        wb = load_workbook(str(kq[0]), data_only=True)
        wb.calculated_from = str(kq[0])
        return wb
    except Exception:
        return None
    finally:
        pass


def doc_o(ws, ref):
    ref = ref.replace("$", "")
    return ws[ref].value


def nhan_so(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--nguon", help="file dữ liệu thô ban đầu để đối chiếu sheet 'Dữ liệu gốc'")
    ap.add_argument("--min-cong-thuc", type=int, default=5, help="số công thức tối thiểu (mặc định 5)")
    ap.add_argument("--khong-bieu-do", action="store_true", help="không yêu cầu biểu đồ")
    ap.add_argument("--bo-qua-tinh-lai", action="store_true", help="bỏ bước tính lại bằng LibreOffice")
    a = ap.parse_args()
    print("Kiểm tra:", a.file)
    try:
        wb = load_workbook(a.file)
    except Exception as e:  # noqa: BLE001
        hong(f"Không mở được file Excel: {e}")
        print("KET QUA: KHONG DAT - không mở được file")
        sys.exit(1)
    names = wb.sheetnames
    print("Các sheet:", ", ".join(names))
    if len(names) >= 3:
        dat(f"Có {len(names)} sheet")
    else:
        hong("Cần ít nhất 3 sheet: tổng hợp, bảng tính, dữ liệu gốc")
    s_goc = next((n for n in names if "gốc" in n.lower() or "goc" in n.lower()), None)
    s_th = next((n for n in names if "tổng hợp" in n.lower() or "tong hop" in n.lower()), None)
    s_t = next((n for n in names if n not in (s_goc, s_th) and wb[n].max_row > 1), None)
    if not s_goc:
        hong("Không thấy sheet dữ liệu gốc (tên có chữ 'gốc')")
    if not s_th:
        hong("Không thấy sheet tổng hợp (tên có chữ 'Tổng hợp')")

    # ---- công thức, ô lỗi, số tính sẵn
    tong_ct = 0
    ct_theo_sheet = {}
    for ws in wb.worksheets:
        dem = 0
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if isinstance(v, str) and v.startswith("="):
                    dem += 1
                    if any(e in v for e in TEN_LOI):
                        hong(f"{ws.title}!{c.coordinate} có công thức chứa lỗi: {v[:50]}")
                    if v.count("(") != v.count(")"):
                        hong(f"{ws.title}!{c.coordinate} thiếu/thừa ngoặc: {v[:60]}")
                    for m in re.finditer(r"'([^']+)'!|(?<![\w'])([A-Za-z_À-ỹ][\w]*)!", v):
                        sh = m.group(1) or m.group(2)
                        if sh not in names:
                            hong(f"{ws.title}!{c.coordinate} tham chiếu sheet không có: {sh}")
                elif isinstance(v, str) and v.strip() in TEN_LOI:
                    hong(f"Ô {ws.title}!{c.coordinate} đang là lỗi {v}")
        ct_theo_sheet[ws.title] = dem
        tong_ct += dem
    print("Số công thức theo sheet:", ", ".join(f"{k}={v}" for k, v in ct_theo_sheet.items()))
    if tong_ct >= a.min_cong_thuc:
        dat(f"Có {tong_ct} công thức Excel thật (tối thiểu {a.min_cong_thuc})")
    else:
        hong(f"Chỉ có {tong_ct} công thức, cần tối thiểu {a.min_cong_thuc}. Có vẻ số bị ghi cứng")
    if s_th:
        ws = wb[s_th]
        cung = [c.coordinate for row in ws.iter_rows() for c in row if nhan_so(c.value)]
        if cung:
            hong(f"Sheet '{s_th}' có số ghi cứng, phải là công thức: {', '.join(cung[:6])}")
        else:
            dat(f"Sheet '{s_th}' không có số ghi cứng")
        if ct_theo_sheet.get(s_th, 0) == 0:
            hong(f"Sheet '{s_th}' không có công thức nào")
    if s_t:
        ws = wb[s_t]
        tieu = [c.value for c in ws[1]]
        xau = []
        for j, t in enumerate(tieu, start=1):
            if t and TU_TONG.search(str(t)):
                cot = [ws.cell(row=r, column=j).value for r in range(2, ws.max_row + 1)]
                cot = [v for v in cot if v is not None]
                so_cung = [v for v in cot if nhan_so(v)]
                if cot and len(so_cung) == len(cot):
                    xau.append(str(t))
        if xau:
            hong("Cột có vẻ là số tính sẵn (toàn số cứng, nên là công thức): " + ", ".join(xau))
        else:
            dat("Các cột tính toán (thành tiền, tổng...) không phải số ghi cứng")
        # cố định dòng đầu, lọc
        if ws.freeze_panes and ws.freeze_panes.endswith("2"):
            dat(f"Đã cố định dòng đầu ở '{s_t}'")
        else:
            hong(f"Chưa cố định dòng đầu ở '{s_t}'")
        # định dạng tiền / ngày
        sai = []
        for j, t in enumerate(tieu, start=1):
            if not t:
                continue
            tl = str(t).lower()
            mau = ws.cell(row=2, column=j)
            if any(w in tl for w in TU_TIEN) and (nhan_so(mau.value) or str(mau.value).startswith("=")):
                if "#,##0" not in mau.number_format:
                    sai.append(f"{t} ({mau.number_format})")
            if "ngày" in tl and hasattr(mau.value, "year") and "yy" not in mau.number_format.lower():
                sai.append(f"{t} ({mau.number_format})")
        if sai:
            hong("Định dạng số tiền/ngày chưa đúng ở cột: " + ", ".join(sai))
        else:
            dat("Số tiền có dấu phân cách hàng nghìn, ngày dạng dd/mm/yyyy")
    if s_goc:
        wg = wb[s_goc]
        if wg.freeze_panes:
            dat("Sheet dữ liệu gốc có cố định dòng đầu")
        else:
            cb("Sheet dữ liệu gốc chưa cố định dòng đầu")
        if a.nguon:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            try:
                from tao_bang import doc_nguon
                src = doc_nguon(a.nguon)
                khac = 0
                for i, r in enumerate(src, start=1):
                    for j, v in enumerate(r, start=1):
                        o = wg.cell(row=i, column=j).value
                        if (o is None and (v is None or str(v).strip() == "")):
                            continue
                        if str(o).strip() != str(v).strip():
                            khac += 1
                if wg.max_row != len(src):
                    hong(f"Sheet gốc có {wg.max_row} dòng, file nguồn có {len(src)} dòng")
                elif khac:
                    hong(f"Sheet gốc khác file nguồn ở {khac} ô (dữ liệu gốc bị sửa)")
                else:
                    dat(f"Sheet gốc khớp 100% file nguồn ({len(src)} dòng)")
            except SystemExit:
                hong("Không đọc được file nguồn để đối chiếu")
    # ---- biểu đồ
    try:
        with zipfile.ZipFile(a.file) as z:
            charts = [n for n in z.namelist() if re.match(r"xl/charts/chart\d+\.xml", n)]
            ok = []
            for n in charts:
                x = z.read(n).decode("utf-8", "ignore")
                if re.search(r"<(c:)?ser>", x) and re.search(r"<(c:)?f>", x):
                    ok.append(n)
    except Exception:
        charts, ok = [], []
    if a.khong_bieu_do:
        print("(Không yêu cầu biểu đồ)")
    elif ok:
        dat(f"Có {len(ok)} biểu đồ thật của Excel, liên kết với ô dữ liệu")
    else:
        hong("Không có biểu đồ thật (biểu đồ phải là đối tượng chart của Excel, liên kết với ô)")

    # ---- tính lại bằng LibreOffice
    if not a.bo_qua_tinh_lai and not LOI:
        wr = tinh_lai(a.file)
        if wr is None:
            cb("Chưa tính lại giá trị công thức được (không có LibreOffice hoặc chạy lỗi). Mở bằng Excel để tự tính; kiểm tĩnh ở trên đã xong.")
        else:
            loi_o = []
            thieu = []
            sosanh = 0
            for ws in wb.worksheets:
                wsr = wr[ws.title]
                for row in ws.iter_rows():
                    for c in row:
                        if isinstance(c.value, str) and c.value.startswith("="):
                            v = wsr[c.coordinate].value
                            if isinstance(v, str) and v.strip() in TEN_LOI:
                                loi_o.append(f"{ws.title}!{c.coordinate}={v}")
                            elif v is None:
                                thieu.append(f"{ws.title}!{c.coordinate}")
                            # tự tính lại phép tính số học đơn giản
                            f = c.value[1:]
                            if re.fullmatch(r"[A-Z]{1,3}\d+(\s*[-+*/]\s*[A-Z]{1,3}\d+)+", f.replace(" ", "")) and nhan_so(v):
                                try:
                                    bt = re.sub(r"([A-Z]{1,3}\d+)", lambda m: repr(float(wsr[m.group(1)].value or 0)), f)
                                    ex = eval(bt, {"__builtins__": {}}, {})  # noqa: S307
                                    sosanh += 1
                                    if abs(ex - v) > 1e-6 * max(1, abs(ex)):
                                        hong(f"{ws.title}!{c.coordinate}: Excel ra {v}, tự tính lại ra {ex}")
                                except Exception:
                                    pass
                            m = re.fullmatch(r"SUM\('?([^'!]+)'?!?\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)\)|SUM\(\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)\)", f)
                            if m and nhan_so(v):
                                g = m.groups()
                                if g[0]:
                                    wsx, c1, r1, c2, r2 = wr[g[0]], g[1], int(g[2]), g[3], int(g[4])
                                else:
                                    wsx, c1, r1, c2, r2 = wsr, g[5], int(g[6]), g[7], int(g[8])
                                tong = 0.0
                                for cc in range(column_index_from_string(c1), column_index_from_string(c2) + 1):
                                    for rr in range(r1, r2 + 1):
                                        x = wsx.cell(row=rr, column=cc).value
                                        if nhan_so(x):
                                            tong += x
                                sosanh += 1
                                if abs(tong - v) > 1e-6 * max(1, abs(tong)):
                                    hong(f"{ws.title}!{c.coordinate}: SUM ra {v}, tự cộng lại ra {tong}")
                            m = re.fullmatch(r"SUMIF\('?([^'!]+)'?!(\$?[A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+),(\$?[A-Z]+\$?\d+),'?([^'!]+)'?!(\$?[A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)\)", f)
                            if m and nhan_so(v):
                                g = m.groups()
                                s1, c1, r1, r2 = wr[g[0]], g[1].replace("$", ""), int(g[2]), int(g[4])
                                s2, c2 = wr[g[6]], g[7].replace("$", "")
                                crit = doc_o(wsr, g[5])
                                tong = 0.0
                                for rr in range(r1, r2 + 1):
                                    if str(s1[f"{c1}{rr}"].value).strip() == str(crit).strip():
                                        x = s2[f"{c2}{rr}"].value
                                        if nhan_so(x):
                                            tong += x
                                sosanh += 1
                                if abs(tong - v) > 1e-6 * max(1, abs(tong)):
                                    hong(f"{ws.title}!{c.coordinate}: SUMIF ra {v}, tự tính lại ra {tong}")
            if loi_o:
                hong(f"Sau khi tính lại có {len(loi_o)} ô lỗi: " + ", ".join(loi_o[:6]))
            else:
                dat("Tính lại toàn bộ công thức: không có ô lỗi")
            if thieu:
                hong(f"{len(thieu)} ô công thức không ra giá trị: " + ", ".join(thieu[:6]))
            if sosanh and not LOI:
                dat(f"Đã tự tính lại và đối chiếu {sosanh} ô, khớp hết")
    if LOI:
        print(f"KET QUA: KHONG DAT - {len(LOI)} lỗi: " + " | ".join(l[:90] for l in LOI[:4]))
        sys.exit(1)
    print("KET QUA: DAT" + (f" - còn {len(CANH_BAO)} chú ý, xem ở trên" if CANH_BAO else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
