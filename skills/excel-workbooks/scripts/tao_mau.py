# -*- coding: utf-8 -*-
"""P3: tám mẫu báo cáo dựng sẵn, gọi bằng tên.

  python scripts/tao_mau.py --danh-sach
  python scripts/tao_mau.py --mau doanh-so --nguon vi-du/doanh-so.csv --ra ket-qua/doanh-so.xlsx
  python scripts/tao_mau.py --mau cong-no --nguon cong-no.csv --cot "Hạn thanh toán=Ngày đến hạn" --ngay-chot 31/10/2026

Mỗi mẫu có cột dữ liệu cần có (thiếu cột thì báo rõ tên cột), các cột tính, bảng tổng hợp và biểu đồ.
Mọi số tổng hợp là công thức Excel thật. Tên cột của bạn khác thì ánh xạ bằng --cot "Tên chuẩn=Tên trong file".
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
import json
import os
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_rong_chung as P  # noqa: E402
from mo_rong_chung import (FMT_NGAY, FMT_PCT, FMT_THANG, FMT_TIEN, Font, f_countifs, f_sumifs, khoa,  # noqa: E402
                       loi, nhom_khoa, parse_ngay, parse_so, ten_sheet_trich, trong)
from openpyxl import Workbook  # noqa: E402
from openpyxl.chart import BarChart, LineChart, PieChart, Reference  # noqa: E402
from openpyxl.chart.label import DataLabelList  # noqa: E402
from openpyxl.formatting.rule import FormulaRule  # noqa: E402
from openpyxl.styles import Alignment, Border, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

MAU_DIR = Path(__file__).resolve().parent.parent / "mau"
TEN_TH, TEN_BT, TEN_GOC, TEN_TS = "Tổng hợp", "Bảng tính", "Dữ liệu gốc", "Tham số"
TOI_DA_NHOM = 40
THIN = Side(style="thin", color="BFBFBF")
VIEN = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
TREN = Border(top=Side(style="medium"))
XANH = dict(fill=PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"), font=Font(color="006100"))
DO = dict(fill=PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid"), font=Font(color="9C0006"))
VANG = dict(fill=PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid"), font=Font(color="9C5700"))


# ------------------------------------------------------------------ mẫu
def nap_mau(ten):
    p = MAU_DIR / f"{ten}.json"
    if not p.exists():
        loi(f"Không có mẫu '{ten}'. Các mẫu hiện có: " + ", ".join(sorted(x.stem for x in MAU_DIR.glob("*.json"))))
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def ds_mau():
    return [nap_mau(p.stem) for p in sorted(MAU_DIR.glob("*.json"))]


def in_danh_sach():
    for m in ds_mau():
        print(f"- {m['ten']}: {m['tieu_de']}")
        print(f"    {m['mo_ta']}")
        print("    Cột cần có: " + "; ".join(f"{c['ten']} ({c['mo_ta']})" for c in m["cot"]))
        for bp in m.get("bang_phu", []):
            print(f"    Bảng phụ '{bp['ten_sheet']}' (--bang-phu): " + "; ".join(f"{c['ten']} ({c['mo_ta']})" for c in bp["cot"]))
        print("    Cột tính: " + "; ".join(m.get("cot_tinh", [])))
        print("    Bảng: " + "; ".join(m["bang_tong_hop"]) + " | Biểu đồ: " + "; ".join(m["bieu_do"]))
        print(f"    Ví dụ: vi-du/{m['vi_du']}")


def khoa_gon(s):
    """Khoá so tên cột: bỏ dấu, hạ chữ thường, bỏ dấu chấm, gạch, ngoặc (SL., S.L, Số_HĐ đều về cùng dạng)."""
    return re.sub(r"[^a-z0-9]+", " ", khoa(s)).strip()


def phan_giai_cot(tieu, cot_mau, cot_arg):
    """Với mỗi cột mẫu cần: trạng thái 'chi-dinh' (--cot), 'dung-ten', 'ten-khac', 'nhieu' (hai cột cùng khớp một vai) hoặc 'thieu'."""
    kg = {}
    for t in tieu:
        kg.setdefault(khoa_gon(t), t)
    kq = []
    for c in cot_mau:
        k = khoa(c["ten"])
        r = {"c": c, "tt": "thieu", "cot": None, "ung_vien": []}
        if k in cot_arg:
            u = cot_arg[k]
            dung = next((t for t in tieu if khoa_gon(t) == khoa_gon(u)), None)
            r.update(tt="chi-dinh" if dung else "chi-dinh-sai", cot=dung or u)
        elif khoa_gon(c["ten"]) in kg:
            r.update(tt="dung-ten", cot=kg[khoa_gon(c["ten"])])
        else:
            ung = []
            for sn in c.get("dong_nghia", []):
                h = kg.get(khoa_gon(sn))
                if h and h not in ung:
                    ung.append(h)
            if len(ung) == 1:
                r.update(tt="ten-khac", cot=ung[0])
            elif len(ung) > 1:
                r.update(tt="nhieu", ung_vien=ung)
        kq.append(r)
    # một cột của file bị hai vai cùng nhận
    dung_cho = {}
    for r in kq:
        if r["cot"] and r["tt"] in ("dung-ten", "ten-khac", "chi-dinh"):
            dung_cho.setdefault(khoa_gon(r["cot"]), []).append(r)
    for rs in dung_cho.values():
        if len(rs) > 1:
            for r in rs:
                if r["tt"] == "ten-khac":
                    r["tt"] = "nhieu"
                    r["ung_vien"] = [r["cot"]]
                    r["trung"] = [x["c"]["ten"] for x in rs if x is not r]
    return kq


def anh_xa_cot(tieu, cot_mau, cot_arg, ten_file, ten_mau, co_dan_lenh="--cot"):
    kq = phan_giai_cot(tieu, cot_mau, cot_arg)
    for r in kq:
        if r["tt"] == "chi-dinh-sai":
            loi(f"{co_dan_lenh} nhắc cột '{r['cot']}' mà file {ten_file} không có. Cột hiện có: " + ", ".join(tieu))
    nhieu = [r for r in kq if r["tt"] == "nhieu"]
    if nhieu:
        loi(f"Mẫu '{ten_mau}', file {ten_file}: có cột khớp nhiều vai nên tôi không đoán. "
            + "; ".join(f"vai '{r['c']['ten']}' có thể là {' hoặc '.join(repr(x) for x in r['ung_vien'])}"
                        + (f" (cột này cũng khớp vai {', '.join(repr(x) for x in r['trung'])})" if r.get("trung") else "") for r in nhieu)
            + ". Chọn bằng " + " ".join(f'{co_dan_lenh} "{r["c"]["ten"]}=<tên cột đúng>"' for r in nhieu) + ".")
    thieu = [r["c"] for r in kq if r["tt"] == "thieu"]
    if thieu:
        loi(f"Thiếu cột cho mẫu '{ten_mau}' trong file {ten_file}: "
            + "; ".join(f"'{c['ten']}' ({c['mo_ta']})" for c in thieu)
            + ". File có các cột: " + ", ".join(tieu)
            + ". Nếu file đặt tên khác, thêm " + " ".join(f'{co_dan_lenh} "{c["ten"]}=<tên cột trong file>"' for c in thieu) + ".")
    return {r["c"]["ten"]: r["cot"] for r in kq}


def loi_gia_tri(tieu, data, cot_mau, hd):
    loi_ds = []
    for c in cot_mau:
        j = tieu.index(hd[c["ten"]])
        for i, r in enumerate(data):
            v = r[j]
            if c["kieu"] == "ngay":
                if trong(v) or not parse_ngay(v):
                    loi_ds.append(f"dòng {i + 2} cột '{hd[c['ten']]}': '{'' if v is None else v}' không phải ngày (dạng 31/10/2026)")
            elif c["kieu"] in ("so", "tien"):
                if not trong(v):
                    p = parse_so(v)
                    if not p or p[1]:
                        loi_ds.append(f"dòng {i + 2} cột '{hd[c['ten']]}': '{v}' không phải số")
    return loi_ds


def kiem_gia_tri(tieu, data, cot_mau, hd, ten_file):
    loi_ds = loi_gia_tri(tieu, data, cot_mau, hd)
    if loi_ds:
        loi(f"File {ten_file} có {len(loi_ds)} ô không đúng kiểu. Sửa trong file rồi chạy lại. " + " | ".join(loi_ds[:5])
            + (" | ..." if len(loi_ds) > 5 else ""))


def xem_cot(a, mau):
    """Bước đầu khi dùng mẫu: in cột mẫu cần, cột file có, cột đã tự nhận, cột còn thiếu (kèm mẫu --cot)."""
    cot_arg = {}
    for yc in a.cot:
        if "=" in yc:
            k, v = yc.split("=", 1)
            cot_arg[khoa(k)] = v.strip()
    ton_tai = []
    cot_phu_arg = {}
    for yc in a.cot_phu:
        if "=" in yc:
            k, v = yc.split("=", 1)
            cot_phu_arg[khoa(k)] = v.strip()
    bang = [("dữ liệu", a.nguon, a.sheet, mau["cot"], cot_arg, "--cot")]
    for bp, f in zip(mau.get("bang_phu", []), a.bang_phu):
        bang.append((f"bảng phụ '{bp['ten_sheet']}'", f, None, bp["cot"], {**cot_arg, **cot_phu_arg}, "--cot-phu"))
    for bp in mau.get("bang_phu", [])[len(a.bang_phu):]:
        print(f"CHƯA CÓ bảng phụ '{bp['ten_sheet']}': thêm --bang-phu <tệp> (cột cần: " + "; ".join(f"{c['ten']} ({c['mo_ta']})" for c in bp["cot"]) + ")")
        ton_tai.append(1)
    print(f"Mẫu '{mau['ten']}': {mau['tieu_de']}")
    for ten_b, f, sh, cot_mau, ca, co in bang:
        tieu, data, _ = P.doc_bang(f, sh)
        print(f"\n== {ten_b}: {os.path.basename(f)} ({len(data)} dòng)")
        print("Tệp có các cột: " + ", ".join(tieu))
        kq = phan_giai_cot(tieu, cot_mau, ca)
        dung = set()
        goi_y = []
        for r in kq:
            c = r["c"]
            nhan = f"{c['ten']} ({c['mo_ta']}, kiểu {dict(chu='chữ', ngay='ngày', so='số', tien='tiền')[c['kieu']]})"
            if r["tt"] == "dung-ten":
                print(f"  ĐÃ NHẬN  {nhan}: cột '{r['cot']}' (trùng tên)")
            elif r["tt"] == "ten-khac":
                print(f"  ĐÃ NHẬN  {nhan}: cột '{r['cot']}' (tên gọi khác, tự nhận)")
            elif r["tt"] == "chi-dinh":
                print(f"  ĐÃ NHẬN  {nhan}: cột '{r['cot']}' (do {co} chỉ định)")
            elif r["tt"] == "chi-dinh-sai":
                print(f"  SAI      {nhan}: {co} chỉ định '{r['cot']}' nhưng tệp không có cột đó")
                ton_tai.append(1)
            elif r["tt"] == "nhieu":
                print(f"  CẦN CHỌN {nhan}: có thể là {', '.join(repr(x) for x in r['ung_vien'])}"
                      + (f" (cột này cũng khớp vai {', '.join(repr(x) for x in r['trung'])})" if r.get("trung") else " (nhiều cột cùng khớp vai này)"))
                goi_y.append(f'{co} "{c["ten"]}=<{" hoặc ".join(r["ung_vien"])}>"')
                ton_tai.append(1)
            else:
                print(f"  THIẾU    {nhan}")
                goi_y.append(f'{co} "{c["ten"]}=<tên cột trong tệp>"')
                ton_tai.append(1)
            if r["cot"] and r["tt"] in ("dung-ten", "ten-khac", "chi-dinh"):
                dung.add(r["cot"])
        con = [t for t in tieu if t not in dung]
        print("Cột của tệp chưa dùng: " + (", ".join(con) if con else "(không còn)"))
        if goi_y:
            print("Thêm vào lệnh: " + " ".join(goi_y))
        elif all(r["tt"] in ("dung-ten", "ten-khac", "chi-dinh") for r in kq):
            hd = {r["c"]["ten"]: r["cot"] for r in kq}
            xau = loi_gia_tri(tieu, data, cot_mau, hd)
            if xau:
                print(f"Có {len(xau)} ô sai kiểu, lệnh tạo sẽ dừng: " + " | ".join(xau[:3]))
                ton_tai.append(1)
            else:
                print("Giá trị các cột đúng kiểu.")
    print("\n" + ("CÒN việc phải xử lý trước khi tạo báo cáo." if ton_tai else "Đủ cột, có thể tạo báo cáo."))
    sys.exit(1 if ton_tai else 0)


# ------------------------------------------------------------------ ngữ cảnh dựng báo cáo
class Ctx:
    def __init__(self, a, mau):
        self.a, self.mau = a, mau
        self.cot_arg = {}
        for yc in a.cot:
            if "=" not in yc:
                loi(f'--cot phải có dạng "Tên chuẩn=Tên trong file", nhận được: {yc}')
            k, v = yc.split("=", 1)
            self.cot_arg[khoa(k)] = v.strip()
        tieu, data, raw = P.doc_bang(a.nguon, a.sheet)
        if not data:
            loi("File nguồn cần ít nhất một dòng dữ liệu.")
        self.hd = anh_xa_cot(tieu, mau["cot"], self.cot_arg, os.path.basename(a.nguon), mau["ten"])
        kiem_gia_tri(tieu, data, mau["cot"], self.hd, os.path.basename(a.nguon))
        kieu = []
        dung_ten = {self.hd[c["ten"]]: c["kieu"] for c in mau["cot"]}
        for j, t in enumerate(tieu):
            kieu.append(dung_ten.get(t) or P.nhan_dang_cot(t, [r[j] for r in data]))
        for c in mau["cot"]:
            if c["kieu"] == "chu":
                j = tieu.index(self.hd[c["ten"]])
                for r in data:
                    if trong(r[j]):
                        r[j] = "(Trống)"
        self.tieu, self.data, self.raw = tieu, data, raw
        self.wb = Workbook()
        self.th = self.wb.active
        self.th.title = TEN_TH
        self.ws_bt = self.wb.create_sheet(TEN_BT)
        self.ws_g = self.wb.create_sheet(TEN_GOC)
        P.ghi_goc(self.ws_g, raw, len(tieu))
        self.bt = P.BangTinh(self.ws_bt, tieu, kieu, data)
        self.ws_ts = None
        self.tham_so_cfg = {}
        self.bang_reg = {}
        self.cot_cong_thuc = []
        self.so_bieu_do = 0
        self.r = 4
        self.phu = {}
        self.cfg_phu = []
        self.th.sheet_view.showGridLines = False
        for bp, f in zip(mau.get("bang_phu", []), a.bang_phu):
            self.doc_phu(bp, f)
        if len(a.bang_phu) < len(mau.get("bang_phu", [])):
            bp = mau["bang_phu"][len(a.bang_phu)]
            loi(f"Mẫu '{mau['ten']}' cần thêm bảng phụ '{bp['ten_sheet']}': " + "; ".join(f"{c['ten']} ({c['mo_ta']})" for c in bp["cot"])
                + ". Thêm --bang-phu <file.csv> (xem vi-du/).")
        self.thu_tu_goc = [os.path.basename(a.nguon)]

    # ---- bảng phụ (ví dụ chỉ tiêu)
    def doc_phu(self, bp, f):
        cot_arg = {}
        for yc in self.a.cot_phu:
            if "=" in yc:
                k, v = yc.split("=", 1)
                cot_arg[khoa(k)] = v.strip()
        t, d, raw = P.doc_bang(f)
        hd = anh_xa_cot(t, bp["cot"], {**self.cot_arg, **cot_arg}, os.path.basename(f), self.mau["ten"], "--cot-phu")
        kiem_gia_tri(t, d, bp["cot"], hd, os.path.basename(f))
        for c in bp["cot"]:
            if c["kieu"] == "chu":
                j = t.index(hd[c["ten"]])
                for r in d:
                    if trong(r[j]):
                        r[j] = "(Trống)"
        dung_ten = {hd[c["ten"]]: c["kieu"] for c in bp["cot"]}
        kieu = [dung_ten.get(x) or P.nhan_dang_cot(x, [r[j] for r in d]) for j, x in enumerate(t)]
        khoa_ten = hd[bp["cot"][0]["ten"]]
        jk = t.index(khoa_ten)
        thay = set()
        for r in d:
            k = nhom_khoa(r[jk])
            if k in thay:
                loi(f"Bảng phụ '{bp['ten_sheet']}' có '{r[jk]}' hai lần. Mỗi dòng phải là một người khác nhau.")
            thay.add(k)
        ws = self.wb.create_sheet(bp["ten_sheet"])
        b = P.BangTinh(ws, t, kieu, d)
        b.hoan_tat()
        self.phu[bp["ten_sheet"]] = {"bt": b, "hd": hd, "data": d, "tieu": t, "kieu": kieu, "mau": bp}
        self.cfg_phu.append({"ten_sheet": bp["ten_sheet"], "nguon": os.path.basename(f), "anh_xa": hd})

    def phu_rng(self, sheet, canon):
        p = self.phu[sheet]
        return p["bt"].rng(p["hd"][canon])

    # ---- truy cập cột
    def L(self, canon):
        return self.bt.L(self.hd.get(canon, canon))

    def ref(self, canon, r):
        return f"{self.L(canon)}{r}"

    def rng(self, canon):
        return self.bt.rng(self.hd.get(canon, canon))

    def rng_cuc_bo(self, canon):
        return self.bt.rng(self.hd.get(canon, canon), kem_sheet=False)

    def py(self, canon):
        j = self.tieu.index(self.hd[canon])
        return [P.gia_tri_kieu(r[j], self.bt.cot_kieu[j]) for r in self.data]

    def nhom_py(self, canon, gia_tri=None):
        """Danh sách (khoá, nhãn hiển thị) của cột chữ, sắp theo tổng giá trị giảm dần nếu có gia_tri."""
        v = self.py(canon)
        nhan, thu_tu, tong = {}, [], {}
        for i, x in enumerate(v):
            k = nhom_khoa(x)
            if k not in nhan:
                nhan[k] = str(x).strip()
                thu_tu.append(k)
            if gia_tri is not None:
                tong[k] = tong.get(k, 0.0) + (gia_tri[i] or 0)
        if len(thu_tu) > TOI_DA_NHOM:
            loi(f"Cột '{self.hd[canon]}' có {len(thu_tu)} giá trị khác nhau, quá nhiều để gộp (tối đa {TOI_DA_NHOM}).")
        if gia_tri is not None:
            thu_tu.sort(key=lambda k: (-tong[k], k))
        return [(k, nhan[k]) for k in thu_tu], tong

    def them_tinh(self, ten, kieu, fn, dinh_dang=None):
        self.bt.them_cot(ten, kieu, fn, dinh_dang)
        self.cot_cong_thuc.append(ten)

    # ---- sheet tham số
    def tham_so(self, dong):
        """dong: [(nhãn, giá trị, định dạng, ghi chú)] -> danh sách ô tuyệt đối trỏ tới giá trị."""
        if self.ws_ts is None:
            self.ws_ts = self.wb.create_sheet(TEN_TS)
            self.ws_ts.append(["Tham số", "Giá trị", "Ghi chú"])
            P.lam_dep_tieu_de(self.ws_ts, 3)
        refs = []
        for nhan, gt, fm, gc in dong:
            self.ws_ts.append([nhan, gt, gc])
            r = self.ws_ts.max_row
            self.ws_ts.cell(row=r, column=2).number_format = fm
            self.ws_ts.cell(row=r, column=2).fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
            refs.append(f"{ten_sheet_trich(TEN_TS)}!$B${r}")
            self.tham_so_cfg[nhan] = gt.isoformat() if isinstance(gt, datetime.datetime) else gt
        for col, w in zip("ABC", (34, 16, 70)):
            self.ws_ts.column_dimensions[col].width = w
        return refs

    # ---- trang tổng hợp
    def dau_trang(self, ghi_chu=None):
        th = self.th
        th["A1"] = self.a.tieu_de or self.mau["tieu_de"]
        th["A1"].font = Font(bold=True, size=16, color=P.MAU_TD)
        th["A2"] = ghi_chu or (f"Mẫu '{self.mau['ten']}'. Mọi số là công thức trỏ về sheet '{TEN_BT}'; sửa dữ liệu thì bảng tự tính lại.")
        th["A2"].font = Font(italic=True, color="595959")

    def tieu_phan(self, r, text):
        c = self.th.cell(row=r, column=1, value=text)
        c.font = Font(bold=True, size=12, color=P.MAU_TD)

    def giu_cho_kpi(self, so_muc):
        r0 = self.r
        self.r = r0 + so_muc + 3
        return r0

    def kpi(self, r0, key, tieu, muc):
        """muc: [(nhãn, công thức hoặc ô, định dạng)]"""
        th = self.th
        self.tieu_phan(r0, tieu)
        hdr = r0 + 1
        th.cell(row=hdr, column=1, value="Chỉ tiêu")
        th.cell(row=hdr, column=2, value="Giá trị")
        P.lam_dep_tieu_de(th, 2, hdr)
        for i, (nhan, f, fm) in enumerate(muc):
            r = hdr + 1 + i
            th.cell(row=r, column=1, value=nhan).border = VIEN
            c = th.cell(row=r, column=2, value=f)
            if fm:
                c.number_format = fm
            c.border = VIEN
            c.alignment = Alignment(horizontal="right")
        self.bang_reg[key] = {"kieu": "kpi", "sheet": TEN_TH, "hdr": hdr, "first": hdr + 1, "last": hdr + len(muc), "tong": None,
                              "nhan_cot": "Chỉ tiêu", "cot": ["Giá trị"]}

    def bang(self, key, tieu, headers, nhan_ds, hang_fn, fmts, tong=None, nhan_fmt=None, kieu="khoa"):
        """Bảng nhóm: cột A là nhãn (chữ, ngày hoặc công thức có {hdr},{r},{prev}); các cột sau là công thức."""
        th = self.th
        r0 = self.r
        self.tieu_phan(r0, tieu)
        hdr = r0 + 1
        for cidx, h in enumerate(headers, start=1):
            th.cell(row=hdr, column=cidx, value=h)
        P.lam_dep_tieu_de(th, len(headers), hdr)
        first = hdr + 1
        n = len(nhan_ds)
        last = first + n - 1
        tong_row = last + 1 if tong else None
        for i, nhan in enumerate(nhan_ds):
            r = first + i
            if isinstance(nhan, str) and nhan.startswith("="):
                nhan = nhan.replace("{hdr}", str(hdr)).replace("{r}", str(r)).replace("{prev}", str(r - 1))
            ca = th.cell(row=r, column=1, value=nhan)
            ca.border = VIEN
            if nhan_fmt:
                ca.number_format = nhan_fmt
                ca.alignment = Alignment(horizontal="left")
            vals = hang_fn(r, i, nhan, first, last, tong_row)
            for k, f in enumerate(vals):
                c = th.cell(row=r, column=2 + k, value=f)
                c.border = VIEN
                if fmts[k]:
                    c.number_format = fmts[k]
                c.alignment = Alignment(horizontal="right")
        if tong:
            th.cell(row=tong_row, column=1, value="Tổng cộng").font = Font(bold=True)
            th.cell(row=tong_row, column=1).border = TREN
            for k, f in enumerate(tong(first, last, tong_row)):
                c = th.cell(row=tong_row, column=2 + k, value=f)
                c.font = Font(bold=True)
                c.border = TREN
                c.alignment = Alignment(horizontal="right")
                if fmts[k]:
                    c.number_format = fmts[k]
        self.bang_reg[key] = {"kieu": kieu, "sheet": TEN_TH, "hdr": hdr, "first": first, "last": last, "tong": tong_row,
                              "nhan_cot": headers[0], "cot": list(headers[1:])}
        self.r = (tong_row or last) + 2
        return self.bang_reg[key]

    def dong_doi_chieu(self, info, nhan, cac_cot):
        """Dòng đối chiếu (phải bằng 0): cac_cot = {số cột: công thức}."""
        r = (info["tong"] or info["last"]) + 1
        c = self.th.cell(row=r, column=1, value=nhan)
        c.font = Font(italic=True, color="595959")
        for col, f in cac_cot.items():
            x = self.th.cell(row=r, column=col, value=f)
            x.font = Font(italic=True, color="595959")
            x.number_format = FMT_TIEN
        self.r = r + 2
        info["chk"] = r

    def to_cf(self, rng, tuong_ung):
        for cong_thuc, mau in tuong_ung:
            self.th.conditional_formatting.add(rng, FormulaRule(formula=[cong_thuc], **mau))

    # ---- biểu đồ
    def _hoan_tat_bd(self, ch, tieu, x=None, y=None, vi_tri=None, cao=8.5, rong=19):
        ch.title = tieu
        ch.height, ch.width = cao, rong
        if hasattr(ch, "x_axis") and not isinstance(ch, PieChart):
            ch.x_axis.delete = False
            ch.y_axis.delete = False
            if x:
                ch.x_axis.title = x
            if y:
                ch.y_axis.title = y
            ch.y_axis.number_format = "#,##0"
        self.th.add_chart(ch, vi_tri)
        self.so_bieu_do += 1

    def bd_cot(self, info, cot, tieu, vi_tri, x=None, y=None, chong=False, ngang=False, toi_da=None, mau=None, cao=8.5, rong=19):
        ws = self.th
        hdr, first, last = info["hdr"], info["first"], info["last"]
        if toi_da:
            last = min(last, first + toi_da - 1)
        ch = BarChart()
        ch.type = "bar" if ngang else "col"
        ch.grouping = "stacked" if chong else "clustered"
        if chong:
            ch.overlap = 100
        for c in cot:
            ch.add_data(Reference(ws, min_col=c, min_row=hdr, max_row=last), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=first, max_row=last))
        if ngang:
            ch.x_axis.scaling.orientation = "maxMin"
        if mau:
            for s_, m in zip(ch.series, mau):
                s_.graphicalProperties.solidFill = m
        if len(cot) == 1:
            ch.legend = None
        else:
            ch.legend.position = "b"
        self._hoan_tat_bd(ch, tieu, x, y, vi_tri, cao, rong)
        return ch

    def bd_tron(self, info, cot, tieu, vi_tri):
        ch = PieChart()
        ch.add_data(Reference(self.th, min_col=cot, min_row=info["hdr"], max_row=info["last"]), titles_from_data=True)
        ch.set_categories(Reference(self.th, min_col=1, min_row=info["first"], max_row=info["last"]))
        ch.dataLabels = DataLabelList()
        ch.dataLabels.showPercent = True
        ch.dataLabels.showVal = False
        ch.dataLabels.showCatName = False
        ch.dataLabels.showSerName = False
        ch.dataLabels.showLeaderLines = False
        self._hoan_tat_bd(ch, tieu, vi_tri=vi_tri, cao=8.5, rong=14)

    def bd_ket_hop(self, info, cot_cot, cot_duong, tieu, vi_tri, x=None, y=None, y2=None, pct2=False, mau=None):
        bar = BarChart()
        bar.type = "col"
        bar.grouping = "clustered"
        for c in cot_cot:
            bar.add_data(Reference(self.th, min_col=c, min_row=info["hdr"], max_row=info["last"]), titles_from_data=True)
        bar.set_categories(Reference(self.th, min_col=1, min_row=info["first"], max_row=info["last"]))
        if mau:
            for s, m in zip(bar.series, mau):
                s.graphicalProperties.solidFill = m
        line = LineChart()
        for c in cot_duong:
            line.add_data(Reference(self.th, min_col=c, min_row=info["hdr"], max_row=info["last"]), titles_from_data=True)
        line.y_axis.axId = 200
        line.y_axis.crosses = "max"
        line.y_axis.delete = False
        line.y_axis.number_format = "0%" if pct2 else "#,##0"
        if y2:
            line.y_axis.title = y2
        bar.legend.position = "b"
        bar += line
        self._hoan_tat_bd(bar, tieu, x, y, vi_tri)


# ------------------------------------------------------------------ các mẫu
def thang_dau(d):
    return datetime.datetime(d.year, d.month, 1)


def danh_sach_thang(ngay_ds):
    d0, d1 = min(ngay_ds), max(ngay_ds)
    kq, y, m = [], d0.year, d0.month
    while (y, m) <= (d1.year, d1.month):
        kq.append(datetime.datetime(y, m, 1))
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return kq


def to_so(x):
    return x if isinstance(x, (int, float)) else 0


def mau_doanh_so(c):
    sl, dg = c.py("Số lượng"), c.py("Đơn giá")
    tt_py = [to_so(x) * to_so(y) for x, y in zip(sl, dg)]
    c.them_tinh("Thành tiền", "tien", lambda r: f"{c.ref('Số lượng', r)}*{c.ref('Đơn giá', r)}")
    c.bt.hoan_tat()
    TT, KV, SP, SL, NG = c.rng("Thành tiền"), c.rng("Khu vực"), c.rng("Sản phẩm"), c.rng("Số lượng"), c.rng("Ngày")
    c.dau_trang()
    r_kpi = c.giu_cho_kpi(6)
    kv, _ = c.nhom_py("Khu vực", tt_py)
    sp, _ = c.nhom_py("Sản phẩm", tt_py)
    ib = c.bang("theo_khu_vuc", "Doanh số theo khu vực", ["Khu vực", "Doanh số", "Số dòng", "Trung bình mỗi dòng", "Tỷ trọng"],
                [n for _, n in kv],
                lambda r, i, n, f, l, t: [f"={f_sumifs(TT, [(KV, f'$A{r}', n)])}", f"={f_countifs([(KV, f'$A{r}', n)])}",
                                          f"=IF(C{r}=0,0,B{r}/C{r})", f"=IF(B${t}=0,0,B{r}/B${t})"],
                [FMT_TIEN, "0", FMT_TIEN, FMT_PCT],
                tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=IF(C{t}=0,0,B{t}/C{t})", f"=SUM(E{f}:E{l})"])
    c.dong_doi_chieu(ib, "Đối chiếu với tổng ở Bảng tính (phải bằng 0)", {2: f"=B{ib['tong']}-SUM({TT})", 3: f"=C{ib['tong']}-COUNT({TT})"})
    ib2 = c.bang("theo_san_pham", "Doanh số theo sản phẩm", ["Sản phẩm", "Số lượng", "Doanh số", "Tỷ trọng"], [n for _, n in sp],
                 lambda r, i, n, f, l, t: [f"={f_sumifs(SL, [(SP, f'$A{r}', n)])}", f"={f_sumifs(TT, [(SP, f'$A{r}', n)])}", f"=IF(C${t}=0,0,C{r}/C${t})"],
                 ["#,##0.##", FMT_TIEN, FMT_PCT],
                 tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=SUM(D{f}:D{l})"])
    c.dong_doi_chieu(ib2, "Đối chiếu với tổng ở Bảng tính (phải bằng 0)", {3: f"=C{ib2['tong']}-SUM({TT})"})
    c.kpi(r_kpi, "kpi", "Chỉ tiêu chính", [
        ("Tổng doanh số", f"=SUM({TT})", FMT_TIEN), ("Số dòng bán", f"=COUNT({TT})", "0"),
        ("Giá trị trung bình mỗi dòng", f"=AVERAGE({TT})", FMT_TIEN), ("Dòng lớn nhất", f"=MAX({TT})", FMT_TIEN),
        ("Từ ngày", f"=MIN({NG})", FMT_NGAY), ("Đến ngày", f"=MAX({NG})", FMT_NGAY)])
    c.bd_cot(ib2, [3], "Doanh số theo sản phẩm", "G4", x="Sản phẩm", y="Doanh số", mau=["1F3864"])
    c.bd_tron(ib, 2, "Tỷ trọng doanh số theo khu vực", "G23")


def mau_cong_no(c):
    c.dau_trang()
    (NC,) = c.tham_so([("Ngày chốt công nợ", c.ngay_chot, FMT_NGAY, "Số ngày quá hạn tính đến ngày này. Sửa ô này để đổi ngày chốt, mọi số tự tính lại.")])
    c.them_tinh("Còn nợ", "tien", lambda r: f"{c.ref('Giá trị hoá đơn', r)}-{c.ref('Đã thanh toán', r)}")
    c.them_tinh("Số ngày quá hạn", "so", lambda r: f"IF({c.ref('Còn nợ', r)}<=0,0,MAX(0,{NC}-{c.ref('Hạn thanh toán', r)}))", "0")
    c.them_tinh("Nhóm tuổi nợ", "chu", lambda r: (
        f'IF({c.ref("Còn nợ", r)}<=0,"Đã thanh toán",IF({c.ref("Số ngày quá hạn", r)}=0,"Chưa quá hạn",'
        f'IF({c.ref("Số ngày quá hạn", r)}<=30,"1-30 ngày",IF({c.ref("Số ngày quá hạn", r)}<=60,"31-60 ngày",'
        f'IF({c.ref("Số ngày quá hạn", r)}<=90,"61-90 ngày","Trên 90 ngày")))))'))
    c.bt.hoan_tat()
    KH, CN, QH, NT = c.rng("Khách hàng"), c.rng("Còn nợ"), c.rng("Số ngày quá hạn"), c.rng("Nhóm tuổi nợ")
    GT, DA = c.rng("Giá trị hoá đơn"), c.rng("Đã thanh toán")
    gt, da, han = c.py("Giá trị hoá đơn"), c.py("Đã thanh toán"), c.py("Hạn thanh toán")
    con = [to_so(x) - to_so(y) for x, y in zip(gt, da)]
    duong = [x if x > 0 else 0 for x in con]
    kh, tong = c.nhom_py("Khách hàng", duong)
    kh = [(k, n) for k, n in kh if tong.get(k, 0) > 0]
    r_kpi = c.giu_cho_kpi(8)
    nhom_tuoi = ["Chưa quá hạn", "1-30 ngày", "31-60 ngày", "61-90 ngày", "Trên 90 ngày"]
    ib = c.bang("tuoi_no", "Công nợ theo khách hàng và nhóm tuổi nợ", ["Khách hàng"] + nhom_tuoi + ["Tổng còn nợ", "Tỷ lệ quá hạn"],
                [n for _, n in kh],
                lambda r, i, n, f, l, t: [f"={f_sumifs(CN, [(KH, f'$A{r}', n), (NT, f'{get_column_letter(2 + k)}${f - 1}', None)])}" for k in range(5)]
                + [f"=SUM(B{r}:F{r})", f"=IF(G{r}=0,0,SUM(C{r}:F{r})/G{r})"],
                [FMT_TIEN] * 6 + [FMT_PCT],
                tong=lambda f, l, t: [f"=SUM({get_column_letter(2 + k)}{f}:{get_column_letter(2 + k)}{l})" for k in range(6)] + [f"=IF(G{t}=0,0,SUM(C{t}:F{t})/G{t})"])
    c.dong_doi_chieu(ib, "Đối chiếu với tổng còn nợ ở Bảng tính (phải bằng 0)", {7: f'=G{ib["tong"]}-SUMIF({CN},">0")'})
    c.kpi(r_kpi, "kpi", "Chỉ tiêu chính", [
        ("Ngày chốt", f"={NC}", FMT_NGAY), ("Tổng giá trị hoá đơn", f"=SUM({GT})", FMT_TIEN), ("Đã thanh toán", f"=SUM({DA})", FMT_TIEN),
        ("Tổng còn nợ", f'=SUMIF({CN},">0")', FMT_TIEN), ("Nợ quá hạn", f'=SUMIF({QH},">0",{CN})', FMT_TIEN),
        ("Tỷ lệ nợ quá hạn", f'=IF(B{r_kpi + 5}=0,0,B{r_kpi + 6}/B{r_kpi + 5})', FMT_PCT),
        ("Số hoá đơn còn nợ", f'=COUNTIF({CN},">0")', "0"), ("Số hoá đơn quá hạn trên 90 ngày", f'=COUNTIF({QH},">90")', "0")])
    c.bd_cot(ib, [2, 3, 4, 5, 6], "Tuổi nợ theo khách hàng", "J4", x="Khách hàng", y="Còn nợ", chong=True,
             mau=["A9D18E", "FFE699", "F4B183", "E06666", "7F0000"], cao=9, rong=22)


def mau_ton_kho(c):
    c.dau_trang()
    ton, mn, gv = c.py("Tồn hiện tại"), c.py("Mức tối thiểu"), c.py("Giá vốn")
    c.them_tinh("Giá trị tồn", "tien", lambda r: f"{c.ref('Tồn hiện tại', r)}*{c.ref('Giá vốn', r)}")
    c.them_tinh("Cần nhập thêm", "so", lambda r: f"MAX(0,{c.ref('Mức tối thiểu', r)}-{c.ref('Tồn hiện tại', r)})")
    c.them_tinh("Cảnh báo", "chu", lambda r: (f'IF(AND({c.ref("Tồn hiện tại", r)}<=0,{c.ref("Mức tối thiểu", r)}>0),"Hết hàng",'
                                               f'IF({c.ref("Tồn hiện tại", r)}<{c.ref("Mức tối thiểu", r)},"Dưới mức tối thiểu","Đủ hàng"))'))
    c.them_tinh("Thứ tự cảnh báo", "so", lambda r: f'IF({c.ref("Cảnh báo", r)}="Đủ hàng","",COUNTIF(${c.L("Cảnh báo")}$2:{c.ref("Cảnh báo", r)},"<>Đủ hàng"))', "0")
    c.bt.hoan_tat()
    # tô màu cảnh báo ở Bảng tính
    L = c.L("Cảnh báo")
    rg = f"{L}2:{L}{c.bt.cuoi}"
    for cond, mau in ((f'${L}2="Hết hàng"', DO), (f'${L}2="Dưới mức tối thiểu"', VANG), (f'${L}2="Đủ hàng"', XANH)):
        c.ws_bt.conditional_formatting.add(rg, FormulaRule(formula=[cond], **mau))
    MA, TEN, NH, TON, MN, GV = (c.rng(x) for x in ("Mã hàng", "Tên hàng", "Nhóm hàng", "Tồn hiện tại", "Mức tối thiểu", "Giá vốn"))
    GTT, CAN, CB, TT = c.rng("Giá trị tồn"), c.rng("Cần nhập thêm"), c.rng("Cảnh báo"), c.rng("Thứ tự cảnh báo")
    gtt = [to_so(a) * to_so(b) for a, b in zip(ton, gv)]
    nhom, _ = c.nhom_py("Nhóm hàng", gtt)
    r_kpi = c.giu_cho_kpi(5)
    ib = c.bang("theo_nhom", "Tồn kho theo nhóm hàng", ["Nhóm hàng", "Số mã", "Giá trị tồn", "Số mã cần nhập", "Tỷ lệ cảnh báo"], [n for _, n in nhom],
                lambda r, i, n, f, l, t: [
                    f"={f_countifs([(NH, f'$A{r}', n)])}", f"={f_sumifs(GTT, [(NH, f'$A{r}', n)])}",
                    (f'=COUNTIFS({NH},$A{r},{CB},"<>Đủ hàng")' if P.an_toan_sumif(n) else f'=SUMPRODUCT(--({NH}=$A{r}),--({CB}<>"Đủ hàng"))'),
                    f"=IF(B{r}=0,0,D{r}/B{r})"],
                ["0", FMT_TIEN, "0", FMT_PCT],
                tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=SUM(D{f}:D{l})", f"=IF(B{t}=0,0,D{t}/B{t})"])
    c.dong_doi_chieu(ib, "Đối chiếu với Bảng tính (phải bằng 0)", {2: f"=B{ib['tong']}-COUNTA({MA})", 3: f"=C{ib['tong']}-SUM({GTT})"})
    # danh sách cần nhập
    so_dong = max(5, min(c.bt.n, 30))
    c.so_dong_ds = so_dong

    def hang_ds(r, i, nhan, f, l, t):
        kq = []
        for rg_ket in (MA, TEN, TON, MN, CAN, CB):
            kq.append(f'=IFERROR(INDEX({rg_ket},MATCH($A{r},{TT},0)),"")')
        return kq
    ds = c.bang("ds_nhap", "Danh sách mã cần nhập thêm (tự cập nhật)", ["STT", "Mã hàng", "Tên hàng", "Tồn hiện tại", "Mức tối thiểu", "Cần nhập thêm", "Tình trạng"],
                ["=ROW()-ROW($A${hdr})"] * so_dong, hang_ds, [None, None, "#,##0.##", "#,##0.##", "#,##0.##", None], kieu="ds")
    ngoai = c.th.cell(row=ds["last"] + 1, column=1, value=f"Hiển thị tối đa {so_dong} mã; số mã cần nhập hiện có xem ở bảng chỉ tiêu chính.")
    ngoai.font = Font(italic=True, color="595959")
    rg_ds = f"A{ds['first']}:G{ds['last']}"
    c.th.conditional_formatting.add(rg_ds, FormulaRule(formula=[f'$G{ds["first"]}="Hết hàng"'], **DO))
    c.th.conditional_formatting.add(rg_ds, FormulaRule(formula=[f'$G{ds["first"]}="Dưới mức tối thiểu"'], **VANG))
    c.kpi(r_kpi, "kpi", "Chỉ tiêu chính", [
        ("Tổng số mã hàng", f"=COUNTA({MA})", "0"), ("Tổng giá trị tồn", f"=SUM({GTT})", FMT_TIEN),
        ("Số mã dưới mức tối thiểu", f'=COUNTIF({CB},"Dưới mức tối thiểu")', "0"), ("Số mã hết hàng", f'=COUNTIF({CB},"Hết hàng")', "0"),
        ("Giá trị cần nhập bù (theo giá vốn)", f"=SUMPRODUCT({CAN},{GV})", FMT_TIEN)])
    _bd_ton_kho(c)


def _bd_ton_kho(c):
    """Cột đôi lấy thẳng từ Bảng tính: tồn hiện tại so với mức tối thiểu (tối đa 40 mã đầu)."""
    ws = c.ws_bt
    from openpyxl.utils import column_index_from_string as ci
    last = min(c.bt.cuoi, 41)
    ch = BarChart()
    ch.type = "col"
    ch.grouping = "clustered"
    for canon in ("Tồn hiện tại", "Mức tối thiểu"):
        col = ci(c.L(canon))
        ch.add_data(Reference(ws, min_col=col, min_row=1, max_row=last), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=ci(c.L("Mã hàng")), min_row=2, max_row=last))
    for s, m in zip(ch.series, ("1F3864", "E06666")):
        s.graphicalProperties.solidFill = m
    ch.legend.position = "b"
    c._hoan_tat_bd(ch, "Tồn hiện tại và mức tối thiểu theo mã hàng", "Mã hàng", "Số lượng", "J4", 9, 26)


def mau_chi_phi(c):
    c.dau_trang()
    st = [to_so(x) for x in c.py("Số tiền")]
    ng = c.py("Ngày")
    c.them_tinh("Tháng", "ngay", lambda r: f"DATE(YEAR({c.ref('Ngày', r)}),MONTH({c.ref('Ngày', r)}),1)", FMT_THANG)
    c.bt.hoan_tat()
    ST, HM, BP, TH = c.rng("Số tiền"), c.rng("Hạng mục"), c.rng("Bộ phận"), c.rng("Tháng")
    hm, _ = c.nhom_py("Hạng mục", st)
    bp, _ = c.nhom_py("Bộ phận", st)
    r_kpi = c.giu_cho_kpi(5)
    ib = c.bang("theo_hang_muc", "Chi phí theo hạng mục (Pareto)", ["Hạng mục", "Tổng chi", "Tỷ trọng", "Lũy kế tỷ trọng", "Nhóm ABC"], [n for _, n in hm],
                lambda r, i, n, f, l, t: [f"={f_sumifs(ST, [(HM, f'$A{r}', n)])}", f"=IF(B${t}=0,0,B{r}/B${t})", f"=SUM(C${f}:C{r})",
                                          f'=IF(ROUND(D{r}-C{r},6)<0.8,"A",IF(ROUND(D{r}-C{r},6)<0.95,"B","C"))'],
                [FMT_TIEN, FMT_PCT, FMT_PCT, None],
                tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", None, None])
    c.dong_doi_chieu(ib, "Đối chiếu với tổng ở Bảng tính (phải bằng 0)", {2: f"=B{ib['tong']}-SUM({ST})"})
    ib2 = c.bang("theo_bo_phan", "Chi phí theo bộ phận", ["Bộ phận", "Tổng chi", "Tỷ trọng", "Số khoản chi"], [n for _, n in bp],
                 lambda r, i, n, f, l, t: [f"={f_sumifs(ST, [(BP, f'$A{r}', n)])}", f"=IF(B${t}=0,0,B{r}/B${t})", f"={f_countifs([(BP, f'$A{r}', n)])}"],
                 [FMT_TIEN, FMT_PCT, "0"], tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=SUM(D{f}:D{l})"])
    c.dong_doi_chieu(ib2, "Đối chiếu với tổng ở Bảng tính (phải bằng 0)", {2: f"=B{ib2['tong']}-SUM({ST})", 4: f"=D{ib2['tong']}-ROWS({ST})"})
    thang = danh_sach_thang(ng)
    ib3 = c.bang("theo_thang", "Chi phí theo tháng", ["Tháng", "Tổng chi", "Số khoản chi"],
                 [f"=MIN({TH})"] + ["=EDATE(A{prev},1)"] * (len(thang) - 1),
                 lambda r, i, n, f, l, t: [f"=SUMIF({TH},$A{r},{ST})", f"=COUNTIF({TH},$A{r})"], [FMT_TIEN, "0"],
                 tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})"], nhan_fmt=FMT_THANG, kieu="thang")
    c.dong_doi_chieu(ib3, "Đối chiếu với tổng ở Bảng tính (phải bằng 0)", {2: f"=B{ib3['tong']}-SUM({ST})"})
    c.kpi(r_kpi, "kpi", "Chỉ tiêu chính", [
        ("Tổng chi phí", f"=SUM({ST})", FMT_TIEN), ("Số khoản chi", f"=COUNT({ST})", "0"), ("Khoản chi lớn nhất", f"=MAX({ST})", FMT_TIEN),
        ("Hạng mục của khoản chi lớn nhất", f"=INDEX({HM},MATCH(MAX({ST}),{ST},0))", None), ("Chi trung bình mỗi khoản", f"=AVERAGE({ST})", FMT_TIEN)])
    c.bd_ket_hop(ib, [2], [4], "Pareto chi phí theo hạng mục", "H4", x="Hạng mục", y="Tổng chi", y2="Lũy kế", pct2=True, mau=["1F3864"])
    c.bd_tron(ib2, 2, "Tỷ trọng chi phí theo bộ phận", "H23")


def mau_thu_chi(c):
    c.dau_trang()
    ng, ld, st = c.py("Ngày"), c.py("Loại"), [to_so(x) for x in c.py("Số tiền")]
    for x in ld:
        if str(x).strip().lower() not in ("thu", "chi"):
            loi(f"Cột Loại ('{c.hd['Loại']}') chỉ được ghi Thu hoặc Chi, đang có '{x}'. Sửa trong file rồi chạy lại.")
    c.them_tinh("Tháng", "ngay", lambda r: f"DATE(YEAR({c.ref('Ngày', r)}),MONTH({c.ref('Ngày', r)}),1)", FMT_THANG)
    c.them_tinh("Thu", "tien", lambda r: f'IF({c.ref("Loại", r)}="Thu",{c.ref("Số tiền", r)},0)')
    c.them_tinh("Chi", "tien", lambda r: f'IF({c.ref("Loại", r)}="Chi",{c.ref("Số tiền", r)},0)')
    c.bt.hoan_tat()
    HM, TH, THU, CHI = c.rng("Hạng mục"), c.rng("Tháng"), c.rng("Thu"), c.rng("Chi")
    thang = danh_sach_thang(ng)
    r_kpi = c.giu_cho_kpi(5)
    ib = c.bang("theo_thang", "Thu chi theo tháng", ["Tháng", "Thu", "Chi", "Chênh lệch", "Số dư lũy kế", "Chi/Thu"],
                [f"=MIN({TH})"] + ["=EDATE(A{prev},1)"] * (len(thang) - 1),
                lambda r, i, n, f, l, t: [f"=SUMIF({TH},$A{r},{THU})", f"=SUMIF({TH},$A{r},{CHI})", f"=B{r}-C{r}",
                                          (f"=D{r}" if i == 0 else f"=E{r - 1}+D{r}"), f"=IF(B{r}=0,0,C{r}/B{r})"],
                [FMT_TIEN, FMT_TIEN, FMT_TIEN, FMT_TIEN, FMT_PCT],
                tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=SUM(D{f}:D{l})", f"=E{l}", f"=IF(B{t}=0,0,C{t}/B{t})"],
                nhan_fmt=FMT_THANG, kieu="thang")
    c.dong_doi_chieu(ib, "Đối chiếu với tổng ở Bảng tính (phải bằng 0)", {2: f"=B{ib['tong']}-SUM({THU})", 3: f"=C{ib['tong']}-SUM({CHI})"})
    tong_hm = {}
    for x, a_ in zip(c.py("Hạng mục"), st):
        tong_hm[nhom_khoa(x)] = tong_hm.get(nhom_khoa(x), 0) + a_
    hm, _ = c.nhom_py("Hạng mục", [tong_hm[nhom_khoa(x)] for x in c.py("Hạng mục")])
    ib2 = c.bang("theo_hang_muc", "Thu chi theo hạng mục", ["Hạng mục", "Thu", "Chi", "Chênh lệch"], [n for _, n in hm],
                 lambda r, i, n, f, l, t: [f"={f_sumifs(THU, [(HM, f'$A{r}', n)])}", f"={f_sumifs(CHI, [(HM, f'$A{r}', n)])}", f"=B{r}-C{r}"],
                 [FMT_TIEN] * 3, tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=SUM(D{f}:D{l})"])
    c.dong_doi_chieu(ib2, "Đối chiếu với tổng ở Bảng tính (phải bằng 0)", {2: f"=B{ib2['tong']}-SUM({THU})", 3: f"=C{ib2['tong']}-SUM({CHI})"})
    f1, l1 = ib["first"], ib["last"]
    c.kpi(r_kpi, "kpi", "Chỉ tiêu chính", [
        ("Tổng thu", f"=SUM({THU})", FMT_TIEN), ("Tổng chi", f"=SUM({CHI})", FMT_TIEN), ("Lãi hoặc lỗ ròng (thu trừ chi)", f"=B{r_kpi + 2}-B{r_kpi + 3}", FMT_TIEN),
        ("Tháng chi nhiều nhất", f"=INDEX(A{f1}:A{l1},MATCH(MAX(C{f1}:C{l1}),C{f1}:C{l1},0))", FMT_THANG),
        ("Tháng thu nhiều nhất", f"=INDEX(A{f1}:A{l1},MATCH(MAX(B{f1}:B{l1}),B{f1}:B{l1},0))", FMT_THANG)])
    c.bd_ket_hop(ib, [2, 3], [5], "Thu, chi từng tháng và số dư lũy kế", "I4", x="Tháng", y="Thu, chi", y2="Số dư lũy kế", mau=["70AD47", "E06666"])


def mau_don_hang_khach(c):
    c.dau_trang()
    gt, ng = [to_so(x) for x in c.py("Giá trị đơn")], c.py("Ngày đặt")
    GTloc = c.rng_cuc_bo("Giá trị đơn")
    c.them_tinh("Tháng đặt", "ngay", lambda r: f"DATE(YEAR({c.ref('Ngày đặt', r)}),MONTH({c.ref('Ngày đặt', r)}),1)", FMT_THANG)
    c.them_tinh("Chênh so với trung bình đơn", "tien", lambda r: f"{c.ref('Giá trị đơn', r)}-AVERAGE({GTloc})")
    c.them_tinh("Cỡ đơn", "chu", lambda r: (f'IF({c.ref("Giá trị đơn", r)}>=1.5*AVERAGE({GTloc}),"Lớn",'
                                            f'IF({c.ref("Giá trị đơn", r)}>=0.5*AVERAGE({GTloc}),"Vừa","Nhỏ"))'))
    c.bt.hoan_tat()
    MA, KH, NG, GT, CO = c.rng("Mã đơn"), c.rng("Khách hàng"), c.rng("Ngày đặt"), c.rng("Giá trị đơn"), c.rng("Cỡ đơn")
    kh, _ = c.nhom_py("Khách hàng", gt)
    r_kpi = c.giu_cho_kpi(5)
    tieu = ["Khách hàng", "Số đơn", "Tổng giá trị", "Giá trị TB mỗi đơn", "Đơn lớn nhất", "Đơn gần nhất", "Tỷ trọng", "Xếp hạng", "Lũy kế tỷ trọng", "Phân hạng", "Số đơn lớn"]
    ib = c.bang("theo_khach", "Đơn hàng theo khách", tieu, [n for _, n in kh],
                lambda r, i, n, f, l, t: [
                    f"={f_countifs([(KH, f'$A{r}', n)])}", f"={f_sumifs(GT, [(KH, f'$A{r}', n)])}", f"=IF(B{r}=0,0,C{r}/B{r})",
                    f"=SUMPRODUCT(MAX(({KH}=$A{r})*{GT}))", f"=SUMPRODUCT(MAX(({KH}=$A{r})*{NG}))", f"=IF(C${t}=0,0,C{r}/C${t})",
                    f"=RANK(C{r},C${f}:C${l})", f"=IF(C${t}=0,0,SUMPRODUCT(--(C${f}:C${l}>=C{r}),C${f}:C${l})/C${t})",
                    f'=IF(ROUND(I{r},6)<=0.8,"A",IF(ROUND(I{r},6)<=0.95,"B","C"))',
                    f"={f_countifs([(KH, f'$A{r}', n), (CO, chr(34) + 'Lớn' + chr(34), None)])}"],
                ["0", FMT_TIEN, FMT_TIEN, FMT_TIEN, FMT_NGAY, FMT_PCT, "0", FMT_PCT, None, "0"],
                tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=IF(B{t}=0,0,C{t}/B{t})", f"=MAX(E{f}:E{l})", f"=MAX(F{f}:F{l})",
                                      f"=SUM(G{f}:G{l})", None, None, None, f"=SUM(K{f}:K{l})"])
    for r in range(ib["first"], ib["last"] + 1):
        c.th.cell(row=r, column=1).alignment = Alignment(horizontal="left")
    c.dong_doi_chieu(ib, "Đối chiếu với Bảng tính (phải bằng 0)", {2: f"=B{ib['tong']}-COUNTA({MA})", 3: f"=C{ib['tong']}-SUM({GT})"})
    c.kpi(r_kpi, "kpi", "Chỉ tiêu chính", [
        ("Số đơn hàng", f"=COUNTA({MA})", "0"), ("Số khách hàng", f"=SUMPRODUCT(1/COUNTIF({KH},{KH}))", "0"),
        ("Tổng giá trị", f"=SUM({GT})", FMT_TIEN), ("Giá trị trung bình mỗi đơn", f"=AVERAGE({GT})", FMT_TIEN), ("Đơn lớn nhất", f"=MAX({GT})", FMT_TIEN)])
    c.bd_cot(ib, [3], "10 khách có tổng giá trị lớn nhất", "M4", x="Khách hàng", y="Tổng giá trị", ngang=True, toi_da=10, mau=["1F3864"], cao=9, rong=20)


def mau_nhan_vien_chi_tieu(c):
    c.dau_trang()
    ds, nv = c.py("Doanh số"), c.py("Nhân viên")
    ph = c.phu["Chỉ tiêu"]
    NVP, CTP = c.phu_rng("Chỉ tiêu", "Nhân viên"), c.phu_rng("Chỉ tiêu", "Chỉ tiêu")
    NGUONG_DAT, NGUONG_GAN = c.tham_so([
        ("Ngưỡng đạt chỉ tiêu", 1, "0%", "Từ mức này trở lên là Đạt (1 = 100%)."),
        ("Ngưỡng gần đạt", 0.8, "0%", "Từ mức này đến dưới ngưỡng đạt là Gần đạt (0,8 = 80%).")])
    c.them_tinh("Tháng", "ngay", lambda r: f"DATE(YEAR({c.ref('Ngày', r)}),MONTH({c.ref('Ngày', r)}),1)", FMT_THANG)
    c.them_tinh("Chỉ tiêu NV", "tien", lambda r: f"IFERROR(INDEX({CTP},MATCH({c.ref('Nhân viên', r)},{NVP},0)),0)")
    c.them_tinh("Lũy kế NV", "tien", lambda r: f"SUMIF(${c.L('Nhân viên')}$2:{c.ref('Nhân viên', r)},{c.ref('Nhân viên', r)},${c.L('Doanh số')}$2:{c.ref('Doanh số', r)})")
    c.bt.hoan_tat()
    NV, DS = c.rng("Nhân viên"), c.rng("Doanh số")
    # danh sách nhân viên: có doanh số hoặc có chỉ tiêu; sắp theo doanh số giảm dần
    pj = ph["tieu"].index(ph["hd"]["Nhân viên"])
    tong_ds, nhan, thu_tu = {}, {}, []
    for x, v in zip(nv, ds):
        k = nhom_khoa(x)
        if k not in nhan:
            nhan[k] = str(x).strip()
            thu_tu.append(k)
        tong_ds[k] = tong_ds.get(k, 0) + to_so(v)
    for r in ph["data"]:
        k = nhom_khoa(r[pj])
        if k not in nhan:
            nhan[k] = str(r[pj]).strip()
            thu_tu.append(k)
    thu_tu.sort(key=lambda k: (-tong_ds.get(k, 0), k))
    r_kpi = c.giu_cho_kpi(5)
    ib = c.bang("theo_nhan_vien", "Doanh số từng nhân viên so với chỉ tiêu", ["Nhân viên", "Doanh số", "Chỉ tiêu", "% đạt", "Còn thiếu", "Xếp loại", "Xếp hạng"],
                [nhan[k] for k in thu_tu],
                lambda r, i, n, f, l, t: [
                    f"={f_sumifs(DS, [(NV, f'$A{r}', n)])}", f"=IFERROR(INDEX({CTP},MATCH($A{r},{NVP},0)),0)", f"=IF(C{r}=0,0,B{r}/C{r})",
                    f"=MAX(0,C{r}-B{r})", f'=IF(C{r}=0,"Chưa có chỉ tiêu",IF(D{r}>={NGUONG_DAT},"Đạt",IF(D{r}>={NGUONG_GAN},"Gần đạt","Chưa đạt")))',
                    f"=RANK(D{r},D${f}:D${l})"],
                [FMT_TIEN, FMT_TIEN, FMT_PCT, FMT_TIEN, None, "0"],
                tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=IF(C{t}=0,0,B{t}/C{t})", f"=SUM(E{f}:E{l})", None, None])
    c.dong_doi_chieu(ib, "Đối chiếu doanh số với Bảng tính (phải bằng 0)", {2: f"=B{ib['tong']}-SUM({DS})"})
    f, l = ib["first"], ib["last"]
    c.th.conditional_formatting.add(f"F{f}:F{l}", FormulaRule(formula=[f'$F{f}="Đạt"'], **XANH))
    c.th.conditional_formatting.add(f"F{f}:F{l}", FormulaRule(formula=[f'$F{f}="Gần đạt"'], **VANG))
    c.th.conditional_formatting.add(f"F{f}:F{l}", FormulaRule(formula=[f'$F{f}="Chưa đạt"'], **DO))
    c.kpi(r_kpi, "kpi", "Chỉ tiêu chính", [
        ("Tổng doanh số", f"=SUM({DS})", FMT_TIEN), ("Tổng chỉ tiêu", f"=SUM({CTP})", FMT_TIEN),
        ("% đạt chung", f"=IF(B{r_kpi + 3}=0,0,B{r_kpi + 2}/B{r_kpi + 3})", FMT_PCT),
        ("Số nhân viên đạt chỉ tiêu", f'=COUNTIF(F{f}:F{l},"Đạt")', "0"), ("Số nhân viên chưa đạt", f'=COUNTIF(F{f}:F{l},"Chưa đạt")', "0")])
    c.bd_cot(ib, [2, 3], "Doanh số so với chỉ tiêu", "J4", x="Nhân viên", y="Số tiền", mau=["1F3864", "BFBFBF"])


def mau_lai_gop(c):
    c.dau_trang()
    sl, gb, gv = (c.py(x) for x in ("Số lượng bán", "Giá bán", "Giá vốn"))
    lai_py = [to_so(a) * (to_so(b) - to_so(d)) for a, b, d in zip(sl, gb, gv)]
    THAP, TOT = c.tham_so([("Ngưỡng biên thấp", 0.15, "0%", "Biên lãi gộp dưới mức này bị đánh giá là Biên thấp."),
                           ("Ngưỡng biên tốt", 0.3, "0%", "Biên lãi gộp từ mức này trở lên là Biên tốt.")])
    c.them_tinh("Doanh thu", "tien", lambda r: f"{c.ref('Số lượng bán', r)}*{c.ref('Giá bán', r)}")
    c.them_tinh("Giá vốn hàng bán", "tien", lambda r: f"{c.ref('Số lượng bán', r)}*{c.ref('Giá vốn', r)}")
    c.them_tinh("Lãi gộp", "tien", lambda r: f"{c.ref('Doanh thu', r)}-{c.ref('Giá vốn hàng bán', r)}")
    c.them_tinh("Biên lãi gộp", "so", lambda r: f"IF({c.ref('Doanh thu', r)}=0,0,{c.ref('Lãi gộp', r)}/{c.ref('Doanh thu', r)})", "0.0%")
    c.bt.hoan_tat()
    SP, SL, DT, GVHB, LG = (c.rng(x) for x in ("Sản phẩm", "Số lượng bán", "Doanh thu", "Giá vốn hàng bán", "Lãi gộp"))
    sp, _ = c.nhom_py("Sản phẩm", lai_py)
    r_kpi = c.giu_cho_kpi(6)
    ib = c.bang("theo_san_pham", "Lãi gộp theo sản phẩm", ["Sản phẩm", "Số lượng", "Doanh thu", "Giá vốn hàng bán", "Lãi gộp", "Biên lãi gộp", "Tỷ trọng lãi gộp", "Đánh giá"],
                [n for _, n in sp],
                lambda r, i, n, f, l, t: [
                    f"={f_sumifs(SL, [(SP, f'$A{r}', n)])}", f"={f_sumifs(DT, [(SP, f'$A{r}', n)])}", f"={f_sumifs(GVHB, [(SP, f'$A{r}', n)])}",
                    f"=C{r}-D{r}", f"=IF(C{r}=0,0,E{r}/C{r})", f"=IF(E${t}=0,0,E{r}/E${t})",
                    f'=IF(F{r}<{THAP},"Biên thấp",IF(F{r}>={TOT},"Biên tốt","Trung bình"))'],
                ["#,##0.##", FMT_TIEN, FMT_TIEN, FMT_TIEN, FMT_PCT, FMT_PCT, None],
                tong=lambda f, l, t: [f"=SUM(B{f}:B{l})", f"=SUM(C{f}:C{l})", f"=SUM(D{f}:D{l})", f"=SUM(E{f}:E{l})", f"=IF(C{t}=0,0,E{t}/C{t})", f"=SUM(G{f}:G{l})", None])
    c.dong_doi_chieu(ib, "Đối chiếu với Bảng tính (phải bằng 0)", {3: f"=C{ib['tong']}-SUM({DT})", 4: f"=D{ib['tong']}-SUM({GVHB})", 5: f"=E{ib['tong']}-SUM({LG})"})
    f, l = ib["first"], ib["last"]
    c.th.conditional_formatting.add(f"H{f}:H{l}", FormulaRule(formula=[f'$H{f}="Biên thấp"'], **DO))
    c.th.conditional_formatting.add(f"H{f}:H{l}", FormulaRule(formula=[f'$H{f}="Biên tốt"'], **XANH))
    c.kpi(r_kpi, "kpi", "Chỉ tiêu chính", [
        ("Tổng doanh thu", f"=SUM({DT})", FMT_TIEN), ("Tổng giá vốn hàng bán", f"=SUM({GVHB})", FMT_TIEN), ("Tổng lãi gộp", f"=SUM({LG})", FMT_TIEN),
        ("Biên lãi gộp chung", f"=IF(B{r_kpi + 2}=0,0,B{r_kpi + 4}/B{r_kpi + 2})", FMT_PCT),
        ("Sản phẩm lãi gộp cao nhất", f"=INDEX(A{f}:A{l},MATCH(MAX(E{f}:E{l}),E{f}:E{l},0))", None),
        ("Số sản phẩm biên thấp", f'=COUNTIF(H{f}:H{l},"Biên thấp")', "0")])
    c.bd_cot(ib, [4, 5], "Giá vốn hàng bán và lãi gộp theo sản phẩm (cộng lại là doanh thu)", "K4", x="Sản phẩm", y="Số tiền", chong=True, mau=["BFBFBF", "70AD47"], cao=9, rong=22)


MAU_HAM = {"doanh-so": mau_doanh_so, "cong-no": mau_cong_no, "ton-kho": mau_ton_kho, "chi-phi": mau_chi_phi, "thu-chi-thang": mau_thu_chi,
           "don-hang-khach": mau_don_hang_khach, "nhan-vien-chi-tieu": mau_nhan_vien_chi_tieu, "lai-gop": mau_lai_gop}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tạo báo cáo Excel theo mẫu dựng sẵn")
    ap.add_argument("--danh-sach", action="store_true", help="in danh sách mẫu và cột cần có")
    ap.add_argument("--xem-cot", action="store_true", help="xem trước: mẫu cần cột nào, tệp có cột nào, cột nào tự nhận, cột nào thiếu (không tạo sổ)")
    ap.add_argument("--mau", help="tên mẫu: " + ", ".join(sorted(MAU_HAM)))
    ap.add_argument("--nguon", help="file .csv hoặc .xlsx dữ liệu")
    ap.add_argument("--sheet", help="tên sheet nếu nguồn là .xlsx")
    ap.add_argument("--ra", default="ket-qua/bao-cao-mau.xlsx")
    ap.add_argument("--cot", action="append", default=[], help='ánh xạ cột: "Tên chuẩn=Tên cột trong file" (lặp được)')
    ap.add_argument("--bang-phu", action="append", default=[], help="file bảng phụ (mẫu nhan-vien-chi-tieu cần bảng chỉ tiêu)")
    ap.add_argument("--cot-phu", action="append", default=[], help='ánh xạ cột của bảng phụ: "Tên chuẩn=Tên trong file"')
    ap.add_argument("--ngay-chot", help="ngày chốt (mẫu cong-no), mặc định hôm nay; dạng 31/10/2026 hoặc 2026-10-31")
    ap.add_argument("--tieu-de")
    a = ap.parse_args(argv)
    if a.danh_sach:
        in_danh_sach()
        return
    if not a.mau or not a.nguon:
        loi("Cần --mau <tên> và --nguon <file>. Xem danh sách bằng --danh-sach.")
    mau = nap_mau(a.mau)
    if a.mau not in MAU_HAM:
        loi(f"Mẫu '{a.mau}' chưa có mã dựng.")
    if a.xem_cot:
        xem_cot(a, mau)
        return
    c = Ctx(a, mau)
    c.ngay_chot = P.phan_tich_ngay_chot(a.ngay_chot)
    MAU_HAM[a.mau](c)
    c.th.column_dimensions["A"].width = 38
    for i in range(2, 12):
        c.th.column_dimensions[get_column_letter(i)].width = 18
    P.in_ra_trang(c.th, 8, 0)
    c.th.print_title_rows = None
    c.wb.active = 0
    anh_xa_phu = c.cfg_phu
    P.luu_cau_hinh(c.wb, {
        "loai": "mau", "phien_ban": 1, "mau": a.mau, "sheet_tong_hop": [TEN_TH], "sheet": [TEN_BT], "goc": [TEN_GOC],
        "anh_xa": c.hd, "phu": anh_xa_phu, "ngay_chot": c.ngay_chot.isoformat() if mau.get("co_ngay_chot") else None,
        "tham_so": c.tham_so_cfg, "bang": c.bang_reg, "cot_cong_thuc": c.cot_cong_thuc, "so_bieu_do": c.so_bieu_do,
        "nguon": [os.path.basename(a.nguon)] + [os.path.basename(f) for f in a.bang_phu], "sheet_nguon": [a.sheet] + [None] * len(a.bang_phu),
        "so_dong_ds": getattr(c, "so_dong_ds", None)})
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    out = P.ra_an_toan(a.ra)
    c.wb.properties.creator = ""
    c.wb.save(out)
    dem = sum(1 for sh in c.wb.worksheets for row in sh.iter_rows() for x in row if isinstance(x.value, str) and x.value.startswith("="))
    print(f"Mẫu {a.mau}: {c.bt.n} dòng dữ liệu, {len(c.bang_reg)} bảng tổng hợp, {c.so_bieu_do} biểu đồ, {dem} công thức.")
    print("Các sheet:", ", ".join(c.wb.sheetnames))
    print("FILE RA:", out)
    print("Việc tiếp theo: chạy scripts/kiem_bao_cao.py trên file này với --nguon file dữ liệu, chưa được báo xong khi chưa chạy.")


if __name__ == "__main__":
    main()
