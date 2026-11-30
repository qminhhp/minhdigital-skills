# -*- coding: utf-8 -*-
"""Đồ dùng chung của báo cáo tuần, so hai kỳ và tiêu đề: đọc CSV Search Console có ánh xạ tên cột, tìm các lần kéo dữ liệu theo ngày,
khoá tệp và ghi tệp qua tệp tạm, che khoá/token, định dạng số kiểu Việt. Chỉ dùng thư viện chuẩn."""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import contextlib
import csv
import datetime
import io
import os
import re
import time
import unicodedata
from pathlib import Path

THU_MUC_CAU_HINH = Path(os.environ.get("GSC_CONFIG_DIR") or Path.home() / ".minhdigital-gsc")


class LoiCot(Exception):
    """Tệp CSV có cột lạ, thiếu cột hoặc hai cột cùng khớp một vai. Thông báo đã viết sẵn cho người dùng."""


# ------------------------------------------------------------------ chữ
def bo_dau(s):
    s = unicodedata.normalize("NFD", str(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")
    return s.lower()


def chuan_ten_cot(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", bo_dau(s))).strip()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", bo_dau(s)).strip("-") or "site"


def nfc(s):
    return unicodedata.normalize("NFC", str(s))


# ------------------------------------------------------------------ cột
# Tên cột chuẩn là tên do gsc.py ghi ra (và do Search Console xuất ra bằng giao diện tiếng Anh). Phần còn lại là tên
# quen gặp khi xuất tay (tiếng Anh hoặc tiếng Việt). Tên khác thì dùng --cot "<tên chuẩn>=<tên cột trong tệp>".
ALIAS = {
    "query": ["query", "queries", "top queries", "truy van", "truy van hang dau", "tu khoa", "tu khoa hang dau", "search query"],
    "page": ["page", "pages", "top pages", "trang", "cac trang hang dau", "trang hang dau", "url", "landing page"],
    "clicks": ["clicks", "click", "luot nhap", "so luot nhap", "so lan nhap", "luot click", "so luot click", "so lan click", "nhap chuot"],
    "impressions": ["impressions", "impression", "luot hien thi", "so luot hien thi", "so lan hien thi", "hien thi", "luot xem tim kiem"],
    "ctr": ["ctr", "ty le nhap", "ty le nhap ctr", "ty le click", "ty le nhap chuot", "ty le nhap chuot ctr", "click through rate"],
    "position": ["position", "avg position", "average position", "vi tri", "vi tri trung binh", "thu hang", "avg pos"],
    "thang": ["thang", "month", "thang nam"],
}
CHUAN = list(ALIAS)
ALIAS_CHUAN = {k: {chuan_ten_cot(x) for x in v} for k, v in ALIAS.items()}

# tệp nào bắt buộc cột nào (ctr không bắt buộc: thiếu thì tự tính từ click / hiển thị)
CAN_COT = {
    "truy-van-trang": ["query", "page", "clicks", "impressions", "position"],
    "truy-van": ["query", "clicks", "impressions", "position"],
    "trang": ["page", "clicks", "impressions", "position"],
    "thang": ["thang", "clicks", "impressions", "position"],
}
TEP = {"truy-van-trang-90.csv": "truy-van-trang", "truy-van-90.csv": "truy-van", "trang-90.csv": "trang",
       "trang-ky-nay.csv": "trang", "trang-ky-truoc.csv": "trang", "theo-thang.csv": "thang"}


def phan_tich_anh_xa(ds):
    """['clicks=Số lần nhấp', ...] -> {'clicks': 'Số lần nhấp'}. Tên chuẩn sai thì dừng và liệt kê tên đúng."""
    kq = {}
    for x in ds or []:
        if "=" not in x:
            raise LoiCot(f"--cot phải có dạng <tên chuẩn>=<tên cột trong tệp>, nhận được: {x}")
        k, v = x.split("=", 1)
        k, v = k.strip(), v.strip()
        if k not in CHUAN:
            raise LoiCot(f"--cot: tên chuẩn '{k}' không có. Tên chuẩn: {', '.join(CHUAN)}")
        kq[k] = v
    return kq


def _doc_chu(duong):
    raw = Path(duong).read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def _dau_phan_cach(dong_dau):
    dem = {d: dong_dau.count(d) for d in (",", ";", "\t")}
    d = max(dem, key=lambda k: dem[k])
    return d if dem[d] else ","


def _so_nguyen(s):
    t = str(s).strip().replace(" ", "").replace(" ", "")
    if t in ("", "-", "--"):
        raise ValueError("trống")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):
        t = re.sub(r"[.,]", "", t)
    return int(round(float(t.replace(",", "."))))


def _so_thuc(s):
    t = str(s).strip().replace(" ", "").replace(" ", "").replace("%", "")
    if t in ("", "-", "--"):
        raise ValueError("trống")
    if "," in t and "." in t:
        t = t.replace(",", "") if t.rfind(".") > t.rfind(",") else t.replace(".", "").replace(",", ".")
    elif "," in t:
        t = t.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+", t) else t.replace(",", ".")
    return float(t)


def doi_chieu_ctr(hang, ten):
    """Đối chiếu cột ctr với click / hiển thị (ctr phải là PHẦN TRĂM). Dòng lệch thì tính lại ctr từ click và hiển thị, sửa tại chỗ,
    và trả list cảnh báo nêu rõ (không lặng lẽ dùng số sai). Làm tròn của Search Console (đến 1 chữ số thập phân) không bị coi là lệch."""
    lech = []
    for r in hang:
        if r["impressions"] > 0:
            dung = 100.0 * r["clicks"] / r["impressions"]
            if abs(r["ctr"] - dung) > 0.1 + 0.02 * dung:
                lech.append((r, dung, r["ctr"]))
    if not lech:
        return []
    r0, d0, c0 = lech[0]
    for r, dung, _ in lech:
        r["ctr"] = dung
    return [f"{ten}: cột ctr lệch click/hiển thị ở {len(lech)}/{len(hang)} dòng (ví dụ dòng {r0.get('_dong', '?')}: ctr ghi {c0:g}, "
            f"nhưng click/hiển thị cho {d0:.2f}%). ctr phải là PHẦN TRĂM (2,5 nghĩa là 2,5%), không phải phân số (0,025). "
            "Máy đã tính lại ctr từ click và hiển thị cho các dòng lệch; hãy kiểm lại tệp nguồn."]


def doc_bang(duong, kieu, anh_xa=None, bo_qua_cot=(), toi_da_dong_hong=0.2):
    """Đọc một CSV Search Console, trả (hàng, cảnh_báo). hàng: list dict có khoá chuẩn (query/page/thang, clicks, impressions,
    ctr là phần trăm, position) và _dong. Cột lạ, thiếu cột, hai cột cùng một vai thì ném LoiCot (không lặng lẽ bỏ qua)."""
    p = Path(duong)
    text = _doc_chu(p)
    if not text.strip():
        return [], [f"{p.name}: tệp rỗng"]
    dong_dau = text.splitlines()[0]
    r = csv.reader(io.StringIO(text), delimiter=_dau_phan_cach(dong_dau))
    tieu_de = next(r)
    anh_xa = anh_xa or {}
    nguoc = {chuan_ten_cot(v): k for k, v in anh_xa.items()}
    bo_qua = {chuan_ten_cot(x) for x in bo_qua_cot}
    cot_cua, la, trung = {}, [], {}
    for i, h in enumerate(tieu_de):
        n = chuan_ten_cot(h)
        if n in nguoc:
            ten = nguoc[n]
        elif n in bo_qua:
            continue
        else:
            ten = next((k for k in CHUAN if n in ALIAS_CHUAN[k] and k not in anh_xa), None)
        if ten is None:
            la.append(h)
            continue
        if ten in cot_cua:
            trung.setdefault(ten, [tieu_de[cot_cua[ten]]]).append(h)
            continue
        cot_cua[ten] = i
    if trung:
        k, v = next(iter(trung.items()))
        raise LoiCot(f"{p.name}: hai cột cùng khớp '{k}': " + ", ".join(f"'{x}'" for x in v) +
                     f". Chọn một cột bằng --cot \"{k}=<tên cột>\" và bỏ cột kia bằng --bo-qua-cot \"<tên cột>\".")
    if la:
        raise LoiCot(f"{p.name}: có cột lạ chưa biết là gì: " + ", ".join(f"'{x}'" for x in la) +
                     f". Máy không đoán. Nếu cột đó là một trong {', '.join(CHUAN)} thì thêm --cot \"<tên chuẩn>=<tên cột>\"; "
                     "nếu không dùng thì thêm --bo-qua-cot \"<tên cột>\" để bỏ qua có chủ ý.")
    can = CAN_COT[kieu]
    thieu = [c for c in can if c not in cot_cua]
    if thieu:
        raise LoiCot(f"{p.name}: thiếu cột {', '.join(thieu)} (tệp có: {', '.join(repr(x) for x in tieu_de)}). "
                     "Nếu cột đó có nhưng tên khác thì thêm --cot \"<tên chuẩn>=<tên cột>\".")
    hang, hong = [], []
    for so, row in enumerate(r, 2):
        if not any(c.strip() for c in row):
            continue
        try:
            d = {"_dong": so}
            for k in ("query", "page", "thang"):
                if k in cot_cua:
                    d[k] = nfc(row[cot_cua[k]].strip())
                    if not d[k]:
                        raise ValueError("trống")
            d["clicks"] = _so_nguyen(row[cot_cua["clicks"]])
            d["impressions"] = _so_nguyen(row[cot_cua["impressions"]])
            d["position"] = _so_thuc(row[cot_cua["position"]])
            d["ctr"] = _so_thuc(row[cot_cua["ctr"]]) if "ctr" in cot_cua else (100.0 * d["clicks"] / d["impressions"] if d["impressions"] else 0.0)
            hang.append(d)
        except (ValueError, IndexError):
            hong.append(so)
    canh_bao = []
    tong = len(hang) + len(hong)
    if hong:
        if tong and len(hong) / tong > toi_da_dong_hong:
            raise LoiCot(f"{p.name}: {len(hong)}/{tong} dòng không đọc được (ví dụ dòng {', '.join(map(str, hong[:5]))}). Kiểm tra định dạng số.")
        canh_bao.append(f"{p.name}: bỏ {len(hong)} dòng không đọc được (dòng {', '.join(map(str, hong[:5]))}{'...' if len(hong) > 5 else ''})")
    if "ctr" in cot_cua:
        canh_bao.extend(doi_chieu_ctr(hang, p.name))
    return hang, canh_bao


# ------------------------------------------------------------------ ngày
def ngay(s):
    return datetime.date.fromisoformat(s)


def hom_nay(tuy_chon=None):
    return ngay(tuy_chon) if tuy_chon else datetime.date.today()


def dmy(d):
    return d.strftime("%d/%m/%Y")


def chu_nhat_dau_tuan(d):
    """Tuần bắt đầu từ Chủ Nhật."""
    return d - datetime.timedelta(days=(d.weekday() + 1) % 7)


# ------------------------------------------------------------------ số kiểu Việt
def so(n, le=0):
    if n is None:
        return "-"
    s = f"{abs(n):,.{le}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return ("-" if n < 0 and float(s.replace(".", "").replace(",", ".")) != 0 else "") + s


def pct_doi(moi, cu):
    """% thay đổi, chuỗi có dấu. cu = 0 thì 'mới'."""
    if cu in (0, None):
        return "mới" if moi else "0%"
    v = 100.0 * (moi - cu) / cu
    return ("+" if v > 0 else "") + so(v, 1) + "%"


# ------------------------------------------------------------------ các lần kéo dữ liệu theo ngày
RE_NGAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TEP_90 = list(TEP)


def _co_csv(thu_muc, ds):
    return any((thu_muc / t).is_file() for t in ds)


def tim_ban_chup(goc, loai="90"):
    """Các lần kéo dữ liệu của một site, cũ trước, mới sau. Mỗi phần tử: dict(ngay, thu_muc, theo_gio_sua).
    Quy ước: thư mục con tên YYYY-MM-DD, đó là NGÀY KẾT THÚC của dữ liệu. loai '90': <goc>/90-ngay/<ngày>/ (hoặc <goc>/<ngày>/,
    hoặc các tệp CSV nằm thẳng trong <goc>, lúc đó ngày lấy theo giờ sửa tệp). loai '7': <goc>/7-ngay/<ngày>/."""
    goc = Path(goc)
    if not goc.is_dir():
        return []
    ds_goc = [goc / ("90-ngay" if loai == "90" else "7-ngay")] + ([goc] if loai == "90" else [])
    for g in ds_goc:
        if not g.is_dir():
            continue
        kq = []
        for c in sorted(g.iterdir()):
            if c.is_dir() and RE_NGAY.match(c.name) and _co_csv(c, TEP_90):
                try:
                    kq.append({"ngay": ngay(c.name), "thu_muc": c, "theo_gio_sua": False})
                except ValueError:
                    pass
        if kq:
            return sorted(kq, key=lambda x: x["ngay"])
    if loai == "90" and _co_csv(goc, TEP_90):
        m = max((goc / t).stat().st_mtime for t in TEP_90 if (goc / t).is_file())
        return [{"ngay": datetime.date.fromtimestamp(m), "thu_muc": goc, "theo_gio_sua": True}]
    return []


# ------------------------------------------------------------------ khoá tệp và ghi nguyên tử
@contextlib.contextmanager
def khoa_tep(duong, han=90, tuoi_het=180):
    """Khoá theo tệp <duong>.khoa (tạo bằng O_EXCL). Khoá cũ hơn 'tuoi_het' giây coi là của tiến trình đã chết."""
    khoa = Path(str(duong) + ".khoa")
    khoa.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    while True:
        try:
            fd = os.open(str(khoa), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - khoa.stat().st_mtime > tuoi_het:
                    khoa.unlink()
                    continue
            except OSError:
                pass
            if time.time() - t0 > han:
                raise TimeoutError(f"Chờ quá {han} giây mà tệp {Path(duong).name} vẫn bị lệnh khác giữ ({khoa.name}). "
                                   "Nếu chắc không còn lệnh nào đang chạy thì xoá tệp .khoa đó rồi chạy lại.")
            time.sleep(0.05)
    try:
        yield
    finally:
        try:
            khoa.unlink()
        except OSError:
            pass


def ghi_nguyen_tu(duong, noi_dung, ma_hoa="utf-8"):
    """Ghi vào tệp tạm cùng thư mục rồi đổi tên đè lên tệp thật: người đọc không bao giờ thấy tệp ghi dở."""
    p = Path(duong)
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(f"{p.name}.tam{os.getpid()}")
    with open(tam, "w", encoding=ma_hoa, newline="") as f:
        f.write(noi_dung)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    for lan in range(10):
        try:
            os.replace(tam, p)
            return
        except PermissionError:   # Windows: người khác đang mở tệp đích
            time.sleep(0.1 * (lan + 1))
    os.replace(tam, p)


def csv_thanh_chuoi(cot, hang):
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=cot, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(hang)
    return b.getvalue()


def ghi_csv(duong, cot, hang):
    ghi_nguyen_tu(duong, csv_thanh_chuoi(cot, hang), "utf-8-sig")


def doc_csv_tho(duong):
    """Đọc CSV của chính skill này (có BOM). Trả (cột, hàng)."""
    with open(duong, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        hang = list(r)
        return list(r.fieldnames or []), hang


# ------------------------------------------------------------------ bí mật
RE_TOKEN_BOT = re.compile(r"bot\d{3,}:[A-Za-z0-9_-]{8,}")


def che_bi_mat(s, bi_mat=()):
    """Che mọi giá trị bí mật đã biết và mọi chuỗi giống token bot Telegram trong văn bản trước khi in/ghi."""
    s = str(s)
    for b in sorted({x for x in bi_mat if x and len(x) >= 6}, key=len, reverse=True):
        s = s.replace(b, "***")
    return RE_TOKEN_BOT.sub("bot***", s)


def python_dang_chay():
    return sys.executable or "python"


def q(x):
    """Một tham số trong lệnh in cho người dùng: có nháy kép khi là đường dẫn hoặc có dấu cách."""
    x = str(x)
    return x if re.fullmatch(r"--[A-Za-z0-9-]+|[A-Za-z0-9_.:-]+", x) and os.sep not in x and "/" not in x else '"' + x + '"'


def lenh_in(*phan):
    return " ".join(q(x) for x in phan)
