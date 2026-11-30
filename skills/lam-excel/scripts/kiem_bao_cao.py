# -*- coding: utf-8 -*-
"""Máy kiểm cho sổ do so_hai_ky.py và tao_mau.py tạo ra (P1, P3). Dòng cuối: 'KET QUA: DAT' hoặc 'KET QUA: KHONG DAT - lý do'.

  python scripts/kiem_bao_cao.py ket-qua/so-sanh.xlsx --nguon don-hang-thang-9.csv --nguon don-hang-thang-10.csv
  python scripts/kiem_bao_cao.py ket-qua/doanh-so.xlsx --nguon don-hang.csv
  (mẫu có bảng phụ: thêm --nguon thứ hai là file bảng phụ)

Kiểm tĩnh: có đủ sheet, không số ghi cứng ở sheet tổng hợp, cột tính là công thức, sheet gốc khớp file nguồn, có biểu đồ thật.
Có LibreOffice thì tính lại toàn bộ công thức, bắt ô lỗi, rồi đối chiếu từng ô tổng hợp với số Python tự tính lại từ file nguồn.
Không có LibreOffice thì ghi rõ 'TINH LAI: CHUA TINH' và KHÔNG được coi là đã đối chiếu số.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import datetime
import os
import re
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kiem_mau as K  # noqa: E402
import mo_rong_chung as P  # noqa: E402
from mo_rong_chung import khoa, nhom_khoa  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

TEN_LOI = ("#REF!", "#DIV/0!", "#NAME?", "#VALUE!", "#N/A", "#NULL!", "#NUM!", "#SPILL!", "####")
LOI, CANH_BAO = [], []


def dat(m):
    print("[ĐẠT] " + m)


def hong(m):
    print("[LỖI] " + m)
    LOI.append(m)


def cb(m):
    print("[CHÚ Ý] " + m)
    CANH_BAO.append(m)


def la_so(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def khoa_nhan(v):
    if isinstance(v, datetime.datetime):
        return v.date().isoformat()
    if isinstance(v, datetime.date):
        return v.isoformat()
    return nhom_khoa(v)


def serial_sang_ngay(x):
    return datetime.datetime(1899, 12, 30) + datetime.timedelta(days=float(x))


def khop(a, e):
    """So một ô trong sổ (a) với giá trị mong đợi (e)."""
    if e is None:
        return True
    if isinstance(e, (datetime.datetime, datetime.date)):
        if la_so(a):
            a = serial_sang_ngay(a)
        if isinstance(a, datetime.datetime):
            ed = e if isinstance(e, datetime.datetime) else datetime.datetime(e.year, e.month, e.day)
            return abs((a - ed).total_seconds()) < 1
        return False
    if isinstance(e, str):
        if e == "":
            return a is None or a == ""
        if la_so(a):
            a = str(int(a)) if float(a).is_integer() else str(a)
        return str(a).strip().lower() == e.strip().lower()
    if la_so(e):
        if not la_so(a):
            return False
        return abs(a - e) <= 1e-6 * max(1.0, abs(e))
    return a == e


def tom_tat(x):
    return x.isoformat()[:10] if isinstance(x, (datetime.datetime, datetime.date)) else (round(x, 4) if isinstance(x, float) else x)


# ------------------------------------------------------------------ kiểm tĩnh
def kiem_tinh(wb, cfg, duong_dan):
    ten = wb.sheetnames
    can = cfg["sheet_tong_hop"] + cfg["sheet"] + cfg["goc"]
    thieu = [s for s in can if s not in ten]
    if thieu:
        hong("Thiếu sheet: " + ", ".join(thieu))
        return
    dat(f"Có đủ các sheet: {', '.join(ten)}")
    tong_ct, theo_sheet = 0, {}
    for ws in wb.worksheets:
        d = 0
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if isinstance(v, str) and v.startswith("="):
                    d += 1
                    if any(e in v for e in TEN_LOI):
                        hong(f"{ws.title}!{c.coordinate} có công thức chứa lỗi: {v[:50]}")
                    if v.count("(") != v.count(")"):
                        hong(f"{ws.title}!{c.coordinate} thiếu hoặc thừa ngoặc: {v[:60]}")
                    for m in re.finditer(r"'([^']+)'!", v):
                        if m.group(1) not in ten:
                            hong(f"{ws.title}!{c.coordinate} tham chiếu sheet không có: {m.group(1)}")
                elif isinstance(v, str) and v.strip() in TEN_LOI:
                    hong(f"Ô {ws.title}!{c.coordinate} đang là lỗi {v}")
        theo_sheet[ws.title] = d
        tong_ct += d
    print("Số công thức theo sheet:", ", ".join(f"{k}={v}" for k, v in theo_sheet.items()))
    if tong_ct >= 5:
        dat(f"Có {tong_ct} công thức Excel thật")
    else:
        hong(f"Chỉ có {tong_ct} công thức, có vẻ số bị ghi cứng")
    for s in cfg["sheet_tong_hop"]:
        ws = wb[s]
        cung = [c.coordinate for row in ws.iter_rows() for c in row if la_so(c.value)]
        if cung:
            hong(f"Sheet '{s}' có số ghi cứng, phải là công thức: {', '.join(cung[:6])}")
        else:
            dat(f"Sheet '{s}' không có số ghi cứng")
        if theo_sheet.get(s, 0) == 0:
            hong(f"Sheet '{s}' không có công thức nào")
    # cột tính phải là công thức
    ten_tinh = cfg.get("cot_cong_thuc")
    if cfg["loai"] == "so-hai-ky":
        ten_tinh = [yc.split("=", 1)[0].strip() for yc in cfg.get("tinh", [])]
    for s in cfg["sheet"]:
        ws = wb[s]
        tieu = {khoa(str(c.value)): j for j, c in enumerate(ws[1], start=1) if c.value}
        xau = []
        for t in ten_tinh or []:
            j = tieu.get(khoa(t))
            if j is None:
                hong(f"Sheet '{s}' không thấy cột tính '{t}'")
                continue
            ng = [ws.cell(row=r, column=j).value for r in range(2, ws.max_row + 1)]
            if any(not (isinstance(v, str) and v.startswith("=")) for v in ng):
                xau.append(t)
        if xau:
            hong(f"Sheet '{s}': cột tính không phải công thức ở mọi dòng: " + ", ".join(xau))
        elif ten_tinh:
            dat(f"Sheet '{s}': các cột tính ({', '.join(ten_tinh)}) đều là công thức")
        if ws.freeze_panes and ws.freeze_panes.endswith("2"):
            dat(f"Đã cố định dòng đầu ở '{s}'")
        else:
            hong(f"Chưa cố định dòng đầu ở '{s}'")
    # biểu đồ
    try:
        with zipfile.ZipFile(duong_dan) as z:
            ok = [n for n in z.namelist() if re.match(r"xl/charts/chart\d+\.xml", n)
                  and re.search(r"<(c:)?ser>", z.read(n).decode("utf-8", "ignore")) and re.search(r"<(c:)?f>", z.read(n).decode("utf-8", "ignore"))]
    except Exception:
        ok = []
    can_bd = len(cfg["bang"]) if cfg["loai"] == "so-hai-ky" and cfg.get("co_bieu_do") else (cfg.get("so_bieu_do", 0) if cfg["loai"] == "mau" else 0)
    if can_bd == 0:
        print("(Không yêu cầu biểu đồ)")
    elif len(ok) >= can_bd:
        dat(f"Có {len(ok)} biểu đồ thật của Excel, liên kết với ô dữ liệu")
    else:
        hong(f"Cần {can_bd} biểu đồ thật, chỉ thấy {len(ok)}")


def kiem_goc(wb, cfg, nguon, sheets):
    """Sheet gốc phải khớp từng ô với file nguồn."""
    for s, p, sh in zip(cfg["goc"], nguon, sheets):
        from tao_bang import doc_nguon
        try:
            src = doc_nguon(p, sh)
        except SystemExit:
            hong(f"Không đọc được file nguồn {os.path.basename(p)} để đối chiếu sheet '{s}'")
            continue
        wg = wb[s]
        khac = 0
        for i, r in enumerate(src, start=1):
            for j, v in enumerate(r, start=1):
                o = wg.cell(row=i, column=j).value
                if o is None and (v is None or str(v).strip() == ""):
                    continue
                if str(o).strip() != str(v).strip():
                    khac += 1
        if wg.max_row != len(src):
            hong(f"Sheet '{s}' có {wg.max_row} dòng, file nguồn có {len(src)} dòng")
        elif khac:
            hong(f"Sheet '{s}' khác file nguồn ở {khac} ô (dữ liệu gốc bị sửa)")
        else:
            dat(f"Sheet '{s}' khớp 100% file nguồn ({len(src)} dòng)")
    if cfg["loai"] == "so-hai-ky":
        for s, p, sh in zip(cfg["sheet"], nguon, sheets):
            src = P.doc_bang(p, sh)[1]
            if wb[s].max_row - 1 != len(src):
                hong(f"Sheet '{s}' có {wb[s].max_row - 1} dòng dữ liệu, file nguồn có {len(src)} dòng")
    elif cfg["loai"] == "mau":
        src = P.doc_bang(nguon[0], sheets[0])[1]
        if wb[cfg["sheet"][0]].max_row - 1 != len(src):
            hong(f"Sheet '{cfg['sheet'][0]}' có {wb[cfg['sheet'][0]].max_row - 1} dòng dữ liệu, file nguồn có {len(src)} dòng")


# ------------------------------------------------------------------ đối chiếu số
class DoiChieu:
    def __init__(self):
        self.o = 0
        self.sai = []

    def so(self, ten, a, e):
        self.o += 1
        if not khop(a, e):
            self.sai.append(f"{ten}: sổ ra {tom_tat(a)!r}, Python tính ra {tom_tat(e)!r}")


def so_bang_khoa(ws, info, exp, dc, ten):
    cols = info["cot"]
    first, last = info["first"], info["last"]
    seen = {}
    for r in range(first, last + 1):
        lab = ws.cell(row=r, column=1).value
        k = khoa_nhan(lab)
        if k in seen:
            dc.sai.append(f"{ten}: nhãn '{lab}' xuất hiện hai lần")
        seen[k] = r
    thieu = [k for k in exp["hang"] if k not in seen]
    thua = [k for k in seen if k not in exp["hang"]]
    if thieu:
        dc.sai.append(f"{ten}: thiếu nhóm {thieu[:4]}")
    if thua:
        dc.sai.append(f"{ten}: có nhóm thừa {thua[:4]}")
    if exp.get("thu_tu") is not None:
        theo_so = [khoa_nhan(ws.cell(row=r, column=1).value) for r in range(first, last + 1)]
        if theo_so != exp["thu_tu"]:
            dc.sai.append(f"{ten}: thứ tự nhóm không đúng (kỳ vọng giảm dần)")
    for k, e in exp["hang"].items():
        if k not in seen:
            continue
        r = seen[k]
        for j, ev in enumerate(e):
            dc.so(f"{ten} [{k}] cột '{cols[j]}'", ws.cell(row=r, column=2 + j).value, ev)
    if info.get("tong") and exp.get("tong") is not None:
        r = info["tong"]
        for j, ev in enumerate(exp["tong"]):
            dc.so(f"{ten} [Tổng cộng] cột '{cols[j]}'", ws.cell(row=r, column=2 + j).value, ev)
    if info.get("chk"):
        r = info["chk"]
        for c in range(2, 2 + len(cols)):
            v = ws.cell(row=r, column=c).value
            if la_so(v):
                dc.so(f"{ten} [dòng đối chiếu] cột {c}", v, 0)


def so_bang_kpi(ws, info, exp, dc, ten):
    for r in range(info["first"], info["last"] + 1):
        lab = ws.cell(row=r, column=1).value
        if lab not in exp["muc"]:
            dc.sai.append(f"{ten}: chỉ tiêu '{lab}' không có trong bản tự tính")
            continue
        dc.so(f"{ten} [{lab}]", ws.cell(row=r, column=2).value, exp["muc"][lab])
    cho = [m for m in exp["muc"] if m not in [ws.cell(row=r, column=1).value for r in range(info["first"], info["last"] + 1)]]
    if cho:
        dc.sai.append(f"{ten}: thiếu chỉ tiêu {cho}")


def so_bang_ds(ws, info, exp, dc, ten):
    rows = list(range(info["first"], info["last"] + 1))
    if len(rows) != len(exp["hang"]):
        dc.sai.append(f"{ten}: có {len(rows)} dòng, kỳ vọng {len(exp['hang'])}")
    for r, e in zip(rows, exp["hang"]):
        for j, ev in enumerate(e):
            dc.so(f"{ten} dòng {r - info['first'] + 1} cột '{info['cot'][j]}'", ws.cell(row=r, column=2 + j).value, ev)


def doi_chieu_mau(wr, cfg, nguon, sheets):
    exp = K.ref_mau(cfg, nguon, sheets)
    dc = DoiChieu()
    ws = wr[cfg["sheet_tong_hop"][0]]
    for key, info in cfg["bang"].items():
        if key not in exp:
            dc.sai.append(f"Bảng '{key}' chưa có bản tự tính")
            continue
        if info["kieu"] == "kpi":
            so_bang_kpi(ws, info, exp[key], dc, key)
        elif info["kieu"] == "ds":
            so_bang_ds(ws, info, exp[key], dc, key)
        else:
            so_bang_khoa(ws, info, exp[key], dc, key)
    return dc


def doi_chieu_hai_ky(wr, cfg, nguon, sheets):
    exp = K.ref_so_hai_ky(cfg, nguon, sheets)
    dc = DoiChieu()
    ws = wr[cfg["sheet_tong_hop"][0]]
    tq = cfg["tong_quan"]
    for i, e in enumerate(exp["tong_quan"]):
        r = tq["first"] + i
        b, c = e
        d = c - b
        pct = (0 if c == 0 else "n/a") if b == 0 else d / abs(b)
        for col, ev in zip((2, 3, 4, 5), (b, c, d, pct)):
            dc.so(f"Tổng quan dòng {i + 1} cột {col}", ws.cell(row=r, column=col).value, ev)
    cot7 = ["trước", "này", "chênh lệch", "% thay đổi", "trạng thái", "số dòng trước", "số dòng này"]
    for blk in cfg["bang"]:
        g = blk["nhom"]
        e = exp["nhom"][next(k for k in exp["nhom"] if khoa(k) == khoa(g))]
        info = {"cot": cot7, "first": blk["first"], "last": blk["last"], "tong": blk["tong"], "chk": blk["chk"]}
        so_bang_khoa(ws, info, {"hang": e["hang"], "tong": e["tong"]}, dc, f"Nhóm '{g}'")
    return dc


# ------------------------------------------------------------------ chính
def kiem(file, nguon, bo_qua_tinh_lai=False, soffice=None, han=240):
    """Trả về (kết quả 'DAT'/'KHONG DAT', tình trạng tính lại). In từng dòng ra màn hình."""
    LOI.clear()
    CANH_BAO.clear()
    print("Kiểm tra:", file)
    try:
        wb = load_workbook(file)
    except Exception as e:  # noqa: BLE001
        hong(f"Không mở được file Excel: {e}")
        print("TINH LAI: CHUA TINH - không mở được file")
        print("KET QUA: KHONG DAT - không mở được file")
        return "KHONG DAT", "chua"
    cfg = P.doc_cau_hinh(file)
    if not cfg:
        hong("File không có cấu hình của lệnh mở rộng (không phải do so_hai_ky.py hoặc tao_mau.py tạo). Dùng kiem_tra.py.")
        print("TINH LAI: CHUA TINH - thiếu cấu hình")
        print("KET QUA: KHONG DAT - file không do lệnh mở rộng tạo")
        return "KHONG DAT", "chua"
    sheets = cfg.get("sheet_nguon") or [None] * len(cfg["nguon"])
    if len(nguon) != len(cfg["nguon"]):
        print(f"LỖI: cần đúng {len(cfg['nguon'])} --nguon theo thứ tự: " + ", ".join(cfg["nguon"]))
        print("KET QUA: KHONG DAT - thiếu --nguon")
        return "KHONG DAT", "chua"
    print("Loại:", cfg["loai"] + (f" / mẫu {cfg['mau']}" if cfg.get("mau") else ""))
    kiem_tinh(wb, cfg, file)
    kiem_goc(wb, cfg, nguon, sheets)
    tl = "chua"
    if bo_qua_tinh_lai:
        print("TINH LAI: CHUA TINH - bị bỏ qua theo yêu cầu (--bo-qua-tinh-lai)")
    elif LOI:
        print("TINH LAI: CHUA TINH - còn lỗi tĩnh, sửa xong sẽ tính lại")
    else:
        wr, ly = P.tinh_lai(file, han=han, soffice=soffice)
        if wr is None:
            cb(f"Chưa tính lại giá trị công thức được: {ly}. Mở bằng Excel để tự tính; kiểm tĩnh ở trên đã xong, số liệu CHƯA được đối chiếu.")
            print("TINH LAI: CHUA TINH - " + ly)
        else:
            tl = "da"
            loi_o = []
            for ws in wr.worksheets:
                for row in ws.iter_rows():
                    for c in row:
                        if isinstance(c.value, str) and c.value.strip() in TEN_LOI:
                            loi_o.append(f"{ws.title}!{c.coordinate}={c.value}")
            if loi_o:
                hong(f"Sau khi tính lại có {len(loi_o)} ô lỗi: " + ", ".join(loi_o[:6]))
            else:
                dat("Tính lại toàn bộ công thức: không có ô lỗi")
            try:
                dc = doi_chieu_hai_ky(wr, cfg, nguon, sheets) if cfg["loai"] == "so-hai-ky" else doi_chieu_mau(wr, cfg, nguon, sheets)
            except Exception as e:  # noqa: BLE001
                hong(f"Không tự tính lại được số liệu từ file nguồn: {type(e).__name__}: {e}")
                dc = None
            if dc is not None:
                if dc.sai:
                    hong(f"Có {len(dc.sai)} ô lệch với số Python tự tính lại: " + " | ".join(dc.sai[:4]))
                    for x in dc.sai[:12]:
                        print("   - " + x)
                else:
                    dat(f"Đã tự tính lại độc lập bằng Python từ file nguồn và đối chiếu {dc.o} ô, khớp hết")
            print("TINH LAI: DA TINH (LibreOffice)")
    if LOI:
        print(f"KET QUA: KHONG DAT - {len(LOI)} lỗi: " + " | ".join(x[:90] for x in LOI[:4]))
        return "KHONG DAT", tl
    print("KET QUA: DAT" + (f" - còn {len(CANH_BAO)} chú ý, xem ở trên" if CANH_BAO else ""))
    return "DAT", tl


def main(argv=None):
    ap = argparse.ArgumentParser(description="Kiểm tra sổ Excel do so_hai_ky.py hoặc tao_mau.py tạo")
    ap.add_argument("file")
    ap.add_argument("--nguon", action="append", default=[], help="file nguồn theo thứ tự (kỳ trước, kỳ này; hoặc dữ liệu, bảng phụ)")
    ap.add_argument("--bo-qua-tinh-lai", action="store_true")
    ap.add_argument("--soffice", help="đường dẫn soffice nếu cài ở chỗ lạ (hoặc đặt biến môi trường SOFFICE)")
    ap.add_argument("--han", type=int, default=240, help="giây tối đa cho LibreOffice")
    a = ap.parse_args(argv)
    kq, _ = kiem(a.file, a.nguon, a.bo_qua_tinh_lai, a.soffice, a.han)
    sys.exit(0 if kq == "DAT" else 1)


if __name__ == "__main__":
    main()
