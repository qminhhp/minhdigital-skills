#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đồ dùng chung của `kwp_lo.py`, `lo_thu_cong.py` và `ke_hoach_bai.py`: khoá tệp, ghi tệp nguyên tử, đọc danh sách từ khoá, đo bộ nhớ, in lệnh bước tiếp.
Chỉ dùng thư viện chuẩn. Không chạy trực tiếp."""
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import csv
import hashlib
import json
import os
import re
import time
from pathlib import Path

GOC_SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gop_bien_the as GOP  # noqa: E402  (gộp biến thể)

Y_DINH_MAC_DINH = GOC_SKILL / "vi-du" / "y-dinh.json"
bo_dau = GOP.bo_dau


# ---------------------------------------------------------------- định dạng in
def so(n):
    """12345 -> '12.345' (dấu chấm ngăn nghìn kiểu Việt)."""
    return f"{int(n):,}".replace(",", ".")


def phan_tram(a, b):
    return f"{100.0 * a / b:.1f}%".replace(".", ",") if b else "0%"


def chuan_tu(t):
    return re.sub(r"\s+", " ", str(t).strip())


def khoa_chuan(t):
    """Khoá so khớp chữ thường, gộp khoảng trắng (không bỏ dấu)."""
    return chuan_tu(t).lower()


def q(s):
    return '"' + str(s).replace('"', "'") + '"'


def py_lenh():
    return "python" if sys.platform == "win32" else "python3"


def ghep_lenh(script, args):
    """Chuỗi lệnh đầy đủ, đường dẫn tuyệt đối trong nháy kép. Tuỳ chọn --xyz và số để trần."""
    ra = [py_lenh(), "-B", q(Path(script).resolve())]
    for a in args:
        a = str(a)
        if re.fullmatch(r"--?[A-Za-z0-9-]+|\d+(\.\d+)?|[a-z][a-z-]*", a):
            ra.append(a)
        else:
            ra.append(q(a))
    return " ".join(ra)


def duong_tuyet(p):
    return str(Path(p).expanduser().resolve())


# ---------------------------------------------------------------- tệp: ghi nguyên tử, khoá
def ghi_nguyen_tu(duong, noi_dung, ma="utf-8"):
    """Ghi qua tệp tạm rồi đổi tên: người đọc chỉ thấy bản cũ hoặc bản mới đầy đủ."""
    duong = Path(duong)
    duong.parent.mkdir(parents=True, exist_ok=True)
    tam = duong.with_name(f"{duong.name}.tam-{os.getpid()}")
    data = noi_dung if isinstance(noi_dung, bytes) else noi_dung.encode(ma)
    with open(tam, "wb") as f:
        f.write(data)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    for lan in range(40):
        try:
            os.replace(tam, duong)
            return
        except PermissionError:      # Windows: tệp đang được tiến trình khác mở đọc
            time.sleep(0.05)
    os.replace(tam, duong)


def doc_json(duong, mac_dinh=None):
    duong = Path(duong)
    for lan in range(40):
        try:
            return json.loads(duong.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            return mac_dinh
        except PermissionError:
            time.sleep(0.05)
        except ValueError:
            time.sleep(0.05)
    return json.loads(duong.read_text(encoding="utf-8-sig"))


def ghi_json(duong, d):
    ghi_nguyen_tu(duong, json.dumps(d, ensure_ascii=False, indent=1))


def ghi_csv_utf8(duong, cot, hang):
    """CSV cho Excel: UTF-8 có BOM, ghi nguyên tử."""
    import io
    b = io.StringIO(newline="")
    w = csv.DictWriter(b, fieldnames=cot, extrasaction="ignore", lineterminator="\r\n")
    w.writeheader()
    w.writerows(hang)
    ghi_nguyen_tu(duong, b.getvalue(), ma="utf-8-sig")


def tien_trinh_song(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid == os.getpid():
        return True
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        h = k.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.get_last_error() == 5  # từ chối truy cập = còn sống nhưng của người dùng khác
        try:
            ma = wintypes.DWORD()
            if not k.GetExitCodeProcess(h, ctypes.byref(ma)):
                return True
            return ma.value == 259               # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


class KhoaBan(Exception):
    pass


class KhoaTep:
    """Khoá bằng tệp `<tên>.khoa` tạo kiểu O_EXCL. Tiến trình giữ khoá đã chết (hoặc khoá quá cũ) thì tiếp quản.
    cho: số giây chờ khoá trước khi báo bận (0 = báo bận ngay)."""

    def __init__(self, duong, cho=0.0, het_han=6 * 3600):
        self.duong = Path(str(duong) + ".khoa")
        self.cho, self.het_han = cho, het_han
        self.dau = f"{os.getpid()}-{time.time()}"
        self.giu = False

    def _cu(self):
        try:
            d = json.loads(self.duong.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None, True       # đọc không được = vừa bị xoá hoặc đang ghi dở: coi là chưa cũ
        cu = (not tien_trinh_song(d.get("pid"))) or (time.time() - float(d.get("luc", 0)) > self.het_han)
        return d, cu

    def __enter__(self):
        han = time.time() + self.cho
        self.duong.parent.mkdir(parents=True, exist_ok=True)
        while True:
            try:
                fd = os.open(str(self.duong), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump({"pid": os.getpid(), "luc": time.time(), "dau": self.dau}, f)
                self.giu = True
                return self
            except FileExistsError:
                d, cu = self._cu()
                if d is not None and cu:
                    try:       # tiếp quản khoá của tiến trình đã chết, chỉ khi nội dung vẫn là khoá cũ đó
                        d2 = json.loads(self.duong.read_text(encoding="utf-8"))
                        if d2.get("dau") == d.get("dau"):
                            os.remove(self.duong)
                    except (OSError, ValueError):
                        pass
                    continue
                if time.time() >= han:
                    raise KhoaBan(f"đang có lệnh khác giữ khoá {self.duong.name}")
                time.sleep(0.05)

    def __exit__(self, *a):
        if self.giu:
            try:
                d = json.loads(self.duong.read_text(encoding="utf-8"))
                if d.get("dau") == self.dau:
                    os.remove(self.duong)
            except (OSError, ValueError):
                pass
            self.giu = False
        return False


def sua_so_tien_do(duong, ham, cho=60):
    """Đọc sổ, sửa bằng ham(sổ), ghi lại: tất cả trong khoá ngắn."""
    with KhoaTep(Path(duong).with_name(Path(duong).name + ".ghi"), cho=cho):
        d = doc_json(duong, {})
        ham(d)
        ghi_json(duong, d)
        return d


# ---------------------------------------------------------------- bộ nhớ
def bo_nho_dinh_mb():
    """Bộ nhớ đỉnh của chính tiến trình này (MB), hoặc None nếu không đo được."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
            k = ctypes.WinDLL("kernel32")
            p = ctypes.WinDLL("psapi")
            k.GetCurrentProcess.restype = wintypes.HANDLE
            p.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
            m = PMC()
            m.cb = ctypes.sizeof(m)
            if p.GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(m), m.cb):
                return round(m.PeakWorkingSetSize / 1048576, 1)
            return None
        import resource
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round((r if sys.platform == "darwin" else r * 1024) / 1048576, 1)
    except Exception:
        return None


# ---------------------------------------------------------------- danh sách từ khoá vào
def doc_danh_sach_tu(duong, cot=None):
    """Đọc .txt (mỗi dòng một từ) hoặc .csv (cần --cot nếu nhiều cột). Bỏ dòng trống, gộp khoảng trắng,
    bỏ trùng (không phân biệt hoa thường). Giữ thứ tự gốc. Các cách gõ không dấu và có dấu là hai từ khác nhau."""
    p = Path(duong)
    if not p.is_file():
        sys.exit(f"Không thấy tệp từ khoá: {p}")
    van_ban = GOP.doc_van_ban(p)
    if p.suffix.lower() == ".csv":
        import io
        r = csv.reader(io.StringIO(van_ban), delimiter="\t" if van_ban.count("\t") > van_ban.count(",") else ",")
        bang = [row for row in r if any(c.strip() for c in row)]
        if not bang:
            sys.exit(f"Tệp {p.name} trống.")
        tieu_de = [c.strip() for c in bang[0]]
        if cot:
            ten = {c.lower(): i for i, c in enumerate(tieu_de)}
            if cot.lower() not in ten:
                sys.exit(f"Không thấy cột '{cot}' trong {p.name}. Các cột có: {tieu_de}")
            vt = ten[cot.lower()]
            tho = [row[vt] for row in bang[1:] if len(row) > vt]
        elif len(tieu_de) == 1:
            tho = [row[0] for row in bang[1:]]
        else:
            sys.exit(f"Tệp {p.name} có nhiều cột {tieu_de}. Dùng --cot <tên cột từ khoá>.")
    else:
        tho = van_ban.splitlines()
    thay, ra = set(), []
    for t in tho:
        t = chuan_tu(t)
        k = t.lower()
        if t and k not in thay:
            thay.add(k)
            ra.append(t)
    if not ra:
        sys.exit(f"Tệp {p.name} không có từ khoá nào.")
    return ra


def dau_vet_danh_sach(ds, *them):
    h = hashlib.sha256()
    for t in ds:
        h.update(t.encode("utf-8"))
        h.update(b"\n")
    for x in them:
        h.update(str(x).encode("utf-8"))
        h.update(b"|")
    return h.hexdigest()[:24]


def cat_lo(ds, co_lo):
    """Chia danh sách thành các lô liên tiếp, đúng thứ tự gốc. Trả list các list."""
    return [ds[i:i + co_lo] for i in range(0, len(ds), co_lo)]


# ---------------------------------------------------------------- gộp biến thể và ghi kết quả
COT_LUOT_TIM = ["tu_khoa", "luot_tim_thang", "canh_tranh", "cpc_thap", "cpc_cao"]


def ghi_luot_tim(duong, hang):
    """hang: list dict {tu_khoa, luot (int hoặc chuỗi khoảng), canh_tranh, cpc_thap, cpc_cao, thang{}, bien_the_google, ghi_chu}.
    Ghi CSV cùng dạng với kwp_api.py để gop_bien_the.py đọc được."""
    cot_thang = sorted({t for h in hang for t in (h.get("thang") or {})})
    cot = COT_LUOT_TIM + cot_thang + ["bien_the_google", "ghi_chu"]
    ra = []
    for h in hang:
        d = {"tu_khoa": h["tu_khoa"], "luot_tim_thang": h["luot"], "canh_tranh": h.get("canh_tranh", ""),
             "cpc_thap": h.get("cpc_thap", ""), "cpc_cao": h.get("cpc_cao", ""),
             "bien_the_google": h.get("bien_the_google", ""), "ghi_chu": h.get("ghi_chu", "")}
        for t in cot_thang:
            d[t] = (h.get("thang") or {}).get(t, "")
        ra.append(d)
    ghi_csv_utf8(duong, cot, ra)


def gop_va_ghi(hang, thu_muc, y_dinh=None):
    """Gộp biến thể trên TOÀN BỘ dòng bằng luật của gop_bien_the.gop, ghi luot-tim.csv, nhom.csv, chi-tiet.csv.
    hang: như ghi_luot_tim. Trả (nhom, chi_tiet, thong_ke, ten_y_dinh)."""
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    ghi_luot_tim(thu_muc / "luot-tim.csv", hang)
    bang = []
    for h in hang:
        if isinstance(h["luot"], int):
            bang.append((h["tu_khoa"], h["luot"], False))
        else:
            luot, khoang = GOP.so_luot(str(h["luot"]))
            bang.append((h["tu_khoa"], luot, khoang))
    y = Path(y_dinh) if y_dinh else Y_DINH_MAC_DINH
    nhom, chi_tiet, tk = GOP.gop(bang, GOP.tai_y_dinh(str(y)))
    if nhom:
        ghi_csv_utf8(thu_muc / "nhom.csv", list(nhom[0].keys()), nhom)
        ghi_csv_utf8(thu_muc / "chi-tiet.csv", list(chi_tiet[0].keys()), chi_tiet)
    return nhom, chi_tiet, tk, str(y)


CAU_NHIEU_DAU = ("nhóm có từ 2 cách viết có dấu khác nhau: thường là gõ sai dấu của cùng một từ, "
                 "đôi khi là hai từ khác nghĩa bị gộp; hãy xem lại các nhóm này trước khi viết bài")


def dong_nhieu_dau(so_nhom):
    """Dòng cho khối DÁN: số nhóm có cột nhieu_dang_co_dau = 1 kèm câu chuẩn. Trả None khi không có nhóm nào."""
    if not so_nhom:
        return None
    return f"Cần xem lại: {so(so_nhom)} {CAU_NHIEU_DAU}."


def theo_y_dinh(nhom):
    d = {}
    for n in nhom:
        d[n["y_dinh"]] = d.get(n["y_dinh"], 0) + n["luot_tim_khu_trung"]
    return dict(sorted(d.items(), key=lambda kv: -kv[1]))


def in_khoi(tieu_de, dong):
    print()
    print("=" * 8 + " " + tieu_de + " " + "=" * 8)
    for d in dong:
        print(d)
    print("=" * 8 + " HẾT KHỐI " + "=" * 8)
