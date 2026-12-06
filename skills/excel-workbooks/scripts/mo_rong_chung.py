# -*- coding: utf-8 -*-
"""Đồ dùng chung cho các lệnh mở rộng của excel-workbooks (so sánh hai kỳ, mẫu báo cáo, báo cáo lặp, máy kiểm).

Phần đọc nguồn, nhận dạng kiểu cột, dịch công thức [Tên cột] dùng lại từ tao_bang.py (giữ nguyên).
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import datetime
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tao_bang as TB  # noqa: E402  chỉ import tao_bang, không sửa
from tao_bang import (FMT_NGAY, FMT_SO, FMT_TIEN, MAU_TD, Font, dich_cong_thuc,  # noqa: E402,F401
                      do_rong_cot, in_ra_trang, khoa, lam_dep_tieu_de, nhan_dang_cot, parse_ngay,
                      parse_so, ra_an_toan, ten_sheet_trich)
from openpyxl import load_workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, PatternFill, Side  # noqa: E402,F401
from openpyxl.utils import get_column_letter  # noqa: E402

FMT_THANG = "mm/yyyy"
FMT_PCT = "0.0%"
TIEN_TO_CAU_HINH = "LAMEXCEL:"


def loi(msg):
    TB.loi(msg)


# ------------------------------------------------------------------ đọc nguồn
def doc_bang(path, sheet=None):
    """Trả về (tiêu đề, dữ liệu, toàn bộ dòng thô). Dòng đầu là tên cột."""
    rows = TB.doc_nguon(str(path), sheet)
    tieu = [str(c).strip() if c is not None else "" for c in rows[0]]
    if any(t == "" for t in tieu):
        loi(f"File {Path(path).name}: dòng tiêu đề có ô trống. Hãy ghi tên cho mọi cột ở dòng đầu.")
    if len(set(khoa(t) for t in tieu)) != len(tieu):
        loi(f"File {Path(path).name}: dòng tiêu đề có hai cột trùng tên.")
    nc = len(tieu)
    data = [(list(r) + [None] * (nc - len(r)))[:nc] for r in rows[1:]]
    return tieu, data, rows


def trong(v):
    return v is None or str(v).strip() == ""


def gia_tri_kieu(v, kieu):
    """Giá trị đã đổi kiểu để ghi vào ô (giống tao_bang.py)."""
    if trong(v):
        return None
    if kieu == "ngay":
        d = parse_ngay(v)
        return d if d else v
    if kieu in ("so", "tien"):
        p = parse_so(v)
        if not p:
            return v
        x = p[0]
        if x == int(x) and not p[1]:
            return int(x)
        return x
    return str(v).strip() if not isinstance(v, (int, float)) else v


def ten_sheet_an_toan(ten, da_co=()):
    s = re.sub(r"[\[\]:*?/\\]", " ", str(ten)).strip().strip("'").strip()
    s = re.sub(r"\s+", " ", s) or "Sheet"
    s = s[:31]
    goc, i = s, 2
    thap = {d.lower() for d in da_co}
    while s.lower() in thap:
        hau = f" {i}"
        s = goc[:31 - len(hau)] + hau
        i += 1
    return s


def ten_tep_an_toan(ten):
    s = re.sub(r'[\\/:*?"<>|]', "-", str(ten)).strip().strip(".")
    return s or "bao-cao"


def ghi_goc(ws, rows, nc):
    for r in rows:
        ws.append([c for c in r])
    lam_dep_tieu_de(ws, nc)
    ws.freeze_panes = "A2"
    do_rong_cot(ws, nc)


def phan_tich_ngay_chot(s):
    if not s:
        return datetime.datetime.combine(datetime.date.today(), datetime.time())
    d = parse_ngay(s)
    if not d:
        loi(f"Ngày '{s}' không đọc được. Gõ dạng 31/10/2026 hoặc 2026-10-31.")
    return d


# ------------------------------------------------------------------ bảng tính có kiểu + công thức
class BangTinh:
    """Sheet dữ liệu đã đổi kiểu, có thể thêm cột công thức. Dòng 1 là tiêu đề, dữ liệu từ dòng 2."""

    def __init__(self, ws, tieu, kieu, data):
        self.ws = ws
        self.cot_ten = list(tieu)
        self.cot_kieu = list(kieu)
        self.n = len(data)
        self.cuoi = self.n + 1
        self.cong_thuc = {}   # chỉ số cột (0..) -> chuỗi dạng [..]
        self.cong_thuc_fn = set()
        self.dinh_dang = {}   # chỉ số cột -> mã định dạng riêng
        self.data = data
        for j, t in enumerate(self.cot_ten):
            ws.cell(row=1, column=j + 1, value=t)
        for i, r in enumerate(data):
            for j in range(len(tieu)):
                ws.cell(row=i + 2, column=j + 1, value=gia_tri_kieu(r[j], self.cot_kieu[j]))
        self._map()

    def _map(self):
        self.cot_map = {khoa(t): (j + 1, t) for j, t in enumerate(self.cot_ten)}

    def _chon_cot(self, ten, kieu):
        k = khoa(ten)
        if k in self.cot_map:
            return self.cot_map[k][0] - 1
        self.cot_ten.append(ten)
        self.cot_kieu.append(kieu)
        self.ws.cell(row=1, column=len(self.cot_ten), value=ten)
        self._map()
        return len(self.cot_ten) - 1

    def them_chuoi(self, ten, bieu_thuc, kieu=None):
        """Cột công thức viết theo kiểu [Tên cột]: [Số lượng]*[Đơn giá]."""
        bt = bieu_thuc.strip().lstrip("=")
        if kieu is None:
            kieu = "tien" if any(w in khoa(ten) for w in TB.TU_TIEN) else "so"
        j = self._chon_cot(ten, kieu)
        self.cot_kieu[j] = kieu
        self.cong_thuc[j] = bt
        for i in range(self.n):
            hang = i + 2
            self.ws.cell(row=hang, column=j + 1, value="=" + dich_cong_thuc(bt, self.cot_map, hang))
        return j

    def them_cot(self, ten, kieu, fn, dinh_dang=None):
        """Cột công thức do mã dựng: fn(hang) trả về công thức không có dấu '='."""
        j = self._chon_cot(ten, kieu)
        self.cot_kieu[j] = kieu
        self.cong_thuc_fn.add(j)
        if dinh_dang:
            self.dinh_dang[j] = dinh_dang
        for i in range(self.n):
            hang = i + 2
            self.ws.cell(row=hang, column=j + 1, value="=" + fn(hang))
        return j

    def L(self, ten):
        k = khoa(ten)
        if k not in self.cot_map:
            raise KeyError(ten)
        return get_column_letter(self.cot_map[k][0])

    def rng(self, ten, kem_sheet=True):
        L = self.L(ten)
        r = f"${L}$2:${L}${self.cuoi}"
        return f"{ten_sheet_trich(self.ws.title)}!{r}" if kem_sheet else r

    def hoan_tat(self):
        ws = self.ws
        nct = len(self.cot_ten)
        for j in range(nct):
            kieu = self.cot_kieu[j]
            fm = self.dinh_dang.get(j)
            for hang in range(2, self.cuoi + 1):
                cell = ws.cell(row=hang, column=j + 1)
                if fm:
                    cell.number_format = fm
                elif kieu == "tien":
                    cell.number_format = FMT_TIEN
                elif kieu == "so":
                    cell.number_format = FMT_SO
                elif kieu == "ngay":
                    cell.number_format = FMT_NGAY
                if kieu == "ngay":
                    cell.alignment = Alignment(horizontal="center")
                elif kieu in ("so", "tien"):
                    cell.alignment = Alignment(horizontal="right")
        lam_dep_tieu_de(ws, nct)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(nct)}{self.cuoi}"
        do_rong_cot(ws, nct)
        for j in set(self.cong_thuc) | self.cong_thuc_fn:
            if self.cot_kieu[j] == "chu":
                ws.column_dimensions[get_column_letter(j + 1)].width = 24
        in_ra_trang(ws, nct)

    def gia_tri_cot(self, ten):
        """Giá trị Python của cột (tính cột công thức dạng chuỗi bằng bộ tính riêng). None nếu không tính được."""
        k = khoa(ten)
        if k not in self.cot_map:
            return None
        j = self.cot_map[k][0] - 1
        if j in self.cong_thuc:
            kq = []
            for i in range(self.n):
                dong = {}
                for jj, t in enumerate(self.cot_ten):
                    if jj in self.cong_thuc:
                        continue
                    if jj < len(self.data[i]):
                        dong[khoa(t)] = gia_tri_kieu(self.data[i][jj], self.cot_kieu[jj])
                try:
                    kq.append(tinh_bieu_thuc(self.cong_thuc[j], dong))
                except Exception:
                    return None
            return kq
        if j in self.cong_thuc_fn or j >= len(self.data[0]):
            return None
        return [gia_tri_kieu(r[j], self.cot_kieu[j]) for r in self.data]


# ------------------------------------------------------------------ bộ tính công thức Excel (tập con) bằng Python
class LoiTinh(Exception):
    pass


_TOKEN = re.compile(r'\s*(\[[^\]]+\]|"[^"]*"|\d+\.?\d*(?:[eE][+-]?\d+)?|<>|<=|>=|[A-Za-z_][A-Za-z0-9_.]*|[-+*/^&=<>(),%])')


def _tach(bt):
    toks, pos = [], 0
    bt = bt.strip()
    while pos < len(bt):
        m = _TOKEN.match(bt, pos)
        if not m:
            raise LoiTinh(f"Không đọc được công thức tại: {bt[pos:pos + 15]}")
        toks.append(m.group(1))
        pos = m.end()
    return toks


def _so(x):
    if x is None:
        return 0.0
    if isinstance(x, bool):
        return float(x)
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, datetime.datetime):
        return (x - datetime.datetime(1899, 12, 30)).total_seconds() / 86400.0
    raise LoiTinh("#VALUE!")


class _PhanTich:
    def __init__(self, toks, dong):
        self.t, self.i, self.dong = toks, 0, dong

    def nhin(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def lay(self):
        x = self.nhin()
        self.i += 1
        return x

    def chay(self):
        v = self.cmp()
        if self.nhin() is not None:
            raise LoiTinh("Công thức thừa ký tự: " + str(self.nhin()))
        return v

    def cmp(self):
        a = self.cat()
        while self.nhin() in ("=", "<>", "<", ">", "<=", ">="):
            op = self.lay()
            b = self.cat()
            if isinstance(a, str) or isinstance(b, str):
                x, y = ("" if a is None else str(a)).lower(), ("" if b is None else str(b)).lower()
            else:
                x, y = _so(a), _so(b)
            a = {"=": x == y, "<>": x != y, "<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]
        return a

    def cat(self):
        a = self.cong()
        while self.nhin() == "&":
            self.lay()
            b = self.cong()
            a = ("" if a is None else str(a)) + ("" if b is None else str(b))
        return a

    def cong(self):
        a = self.nhan()
        while self.nhin() in ("+", "-"):
            op = self.lay()
            b = self.nhan()
            a = _so(a) + _so(b) if op == "+" else _so(a) - _so(b)
        return a

    def nhan(self):
        a = self.mu()
        while self.nhin() in ("*", "/"):
            op = self.lay()
            b = self.mu()
            if op == "*":
                a = _so(a) * _so(b)
            else:
                if _so(b) == 0:
                    raise ZeroDivisionError("#DIV/0!")
                a = _so(a) / _so(b)
        return a

    def mu(self):
        a = self.don()
        while self.nhin() == "^":
            self.lay()
            a = _so(a) ** _so(self.don())
        return a

    def don(self):
        if self.nhin() == "-":
            self.lay()
            return -_so(self.don())
        if self.nhin() == "+":
            self.lay()
            return self.don()
        a = self.nguyen()
        while self.nhin() == "%":
            self.lay()
            a = _so(a) / 100.0
        return a

    def nguyen(self):
        t = self.lay()
        if t is None:
            raise LoiTinh("Công thức bị cụt")
        if t == "(":
            v = self.cmp()
            if self.lay() != ")":
                raise LoiTinh("Thiếu ngoặc đóng")
            return v
        if t.startswith("["):
            k = khoa(t[1:-1])
            if k not in self.dong:
                raise LoiTinh(f"Không có cột {t}")
            return self.dong[k]
        if t.startswith('"'):
            return t[1:-1]
        if re.fullmatch(r"\d.*", t):
            return float(t)
        up = t.upper()
        if up in ("TRUE", "FALSE"):
            return up == "TRUE"
        if self.nhin() != "(":
            raise LoiTinh(f"Không hiểu '{t}'")
        self.lay()
        return self.ham(up)

    def doi_so(self, lazy_idx=()):
        """Đọc danh sách đối số; trả về danh sách hàm gọi lại để tính lười (cho IF, IFERROR)."""
        args = []
        if self.nhin() == ")":
            self.lay()
            return args
        while True:
            vt = self.i
            self.bo_qua_bieu_thuc()
            args.append((vt, self.i))
            x = self.lay()
            if x == ")":
                return args
            if x != ",":
                raise LoiTinh("Thiếu dấu phẩy hoặc ngoặc")

    def bo_qua_bieu_thuc(self):
        sau = 0
        while self.i < len(self.t):
            x = self.t[self.i]
            if x == "(":
                sau += 1
            elif x == ")":
                if sau == 0:
                    return
                sau -= 1
            elif x == "," and sau == 0:
                return
            self.i += 1

    def tinh_doan(self, a, b):
        p = _PhanTich(self.t[a:b], self.dong)
        return p.chay()

    def ham(self, ten):
        args = self.doi_so()
        ev = lambda k: self.tinh_doan(*args[k])  # noqa: E731
        if ten == "IF":
            return ev(1) if ev(0) else (ev(2) if len(args) > 2 else False)
        if ten == "IFERROR":
            try:
                return ev(0)
            except (ZeroDivisionError, LoiTinh):
                return ev(1)
        gt = [ev(k) for k in range(len(args))]
        if ten == "AND":
            return all(bool(x) for x in gt)
        if ten == "OR":
            return any(bool(x) for x in gt)
        if ten == "NOT":
            return not gt[0]
        if ten == "MAX":
            return max(_so(x) for x in gt)
        if ten == "MIN":
            return min(_so(x) for x in gt)
        if ten == "ABS":
            return abs(_so(gt[0]))
        if ten == "SUM":
            return sum(_so(x) for x in gt)
        if ten == "AVERAGE":
            return sum(_so(x) for x in gt) / len(gt)
        if ten == "ROUND":
            n = int(_so(gt[1])) if len(gt) > 1 else 0
            x = _so(gt[0])
            q = 10 ** n
            return (int(abs(x) * q + 0.5 + 1e-9) / q) * (1 if x >= 0 else -1)
        if ten == "INT":
            import math
            return float(math.floor(_so(gt[0])))
        raise LoiTinh(f"Hàm {ten} chưa hỗ trợ trong bộ tính lại bằng Python")


def tinh_bieu_thuc(bt, dong):
    """Tính một biểu thức dạng [Cột]... cho một dòng. dong: {khóa cột chuẩn hoá: giá trị}."""
    bt = bt.strip().lstrip("=")
    return _PhanTich(_tach(bt), dong).chay()


# ------------------------------------------------------------------ công thức gộp nhóm an toàn
def an_toan_sumif(nhan):
    """Nhãn có ký tự đặc biệt của SUMIF (* ? ~ = < >) hoặc giống số/ngày thì phải dùng SUMPRODUCT."""
    s = str(nhan)
    if s[:1] in "=<>" or any(c in s for c in "*?~"):
        return False
    return not re.fullmatch(r"[\d\s\-/.,:%]+", s)


def f_sumifs(v, conds):
    """conds: [(vùng, ô tiêu chí, nhãn hoặc None)]; trả về công thức SUMIF/SUMIFS (hoặc SUMPRODUCT nếu nhãn lạ)."""
    if all(n is None or an_toan_sumif(n) for _, _, n in conds):
        if len(conds) == 1:
            return f"SUMIF({conds[0][0]},{conds[0][1]},{v})"
        return "SUMIFS(" + v + "," + ",".join(f"{r},{o}" for r, o, _ in conds) + ")"
    cond = "*".join(f"({r}={o})" for r, o, _ in conds)
    return f"SUMPRODUCT(--({cond}),{v})"


def f_countifs(conds):
    if all(n is None or an_toan_sumif(n) for _, _, n in conds):
        if len(conds) == 1:
            return f"COUNTIF({conds[0][0]},{conds[0][1]})"
        return "COUNTIFS(" + ",".join(f"{r},{o}" for r, o, _ in conds) + ")"
    cond = "*".join(f"({r}={o})" for r, o, _ in conds)
    return f"SUMPRODUCT(--({cond}))"


# ------------------------------------------------------------------ LibreOffice
def tim_soffice(chi_dinh=None):
    for p in (chi_dinh, os.environ.get("SOFFICE")):
        if p and os.path.exists(p):
            return p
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


def tinh_lai(duong_dan, han=240, soffice=None):
    """Mở file bằng LibreOffice không cửa sổ, tính lại, trả về (workbook giá trị, lý do). Không có thì (None, lý do)."""
    so = tim_soffice(soffice)
    if not so:
        return None, "không có LibreOffice (đặt biến môi trường SOFFICE nếu cài ở chỗ lạ)"
    tmp = tempfile.mkdtemp(prefix="lamexcel_tl_")
    try:
        prof = Path(tmp, "prof").as_uri()
        out = Path(tmp, "out")
        out.mkdir()
        cmd = [so, f"-env:UserInstallation={prof}", "--headless", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
               "--outdir", str(out), os.path.abspath(duong_dan)]
        try:
            subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=han)
        except subprocess.TimeoutExpired:
            return None, f"LibreOffice chạy quá {han} giây"
        kq = list(out.glob("*.xlsx"))
        if not kq:
            return None, "LibreOffice không xuất được file"
        wb = load_workbook(str(kq[0]), data_only=True)
        return wb, "ok"
    except Exception as e:  # noqa: BLE001
        return None, f"lỗi khi chạy LibreOffice: {e}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ cấu hình ghi trong sổ
def luu_cau_hinh(wb, d):
    wb.properties.description = TIEN_TO_CAU_HINH + json.dumps(d, ensure_ascii=False)


def doc_cau_hinh(path):
    wb = load_workbook(path)
    mo_ta = wb.properties.description or ""
    if not mo_ta.startswith(TIEN_TO_CAU_HINH):
        return None
    try:
        return json.loads(mo_ta[len(TIEN_TO_CAU_HINH):])
    except ValueError:
        return None


def nhom_khoa(v):
    """Khoá gộp nhóm giống cách Excel so sánh chữ (không phân biệt hoa thường)."""
    if isinstance(v, datetime.datetime):
        return v.date().isoformat()
    return str(v).strip().lower() if not trong(v) else ""
