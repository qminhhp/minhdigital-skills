# -*- coding: utf-8 -*-
"""Chữ đọc mở rộng: bảng sửa từ mở rộng (nhiều bảng, JSON/CSV/TXT, ba kiểu khớp), quy tắc đọc ngày, giờ,
tiền, số điện thoại, đơn vị, viết tắt chữ hoa; soát bảng. Không cần model giọng, chỉ cần numpy
(vì dùng lại hàm đổi số thành chữ trong tao_giong.py cùng thư mục).
"""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import csv
import json
import re
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tao_giong as L  # phần cơ bản

THU_MUC_MAU = Path(__file__).resolve().parent.parent / "mau"
KIEU = ("tu", "chinh-xac", "mau")
QUY_TAC_TAT_CA = ("ngay", "gio", "tien", "sdt", "don-vi", "so-lon", "viet-tat")
QUY_TAC_MAC_DINH = ("ngay", "gio", "tien", "sdt", "don-vi", "so-lon")
PUA0 = 0xE000


def khoa(s):
    """Chuẩn tên cột/khoá: bỏ dấu, chữ thường, ký tự lạ thành _."""
    s = unicodedata.normalize("NFD", str(s).strip().lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


BI_DANH = {
    "viet": {"viet", "chu_viet", "tu", "goc", "tu_goc", "chu_goc"},
    "doc": {"doc", "chu_doc", "thay", "doc_la", "cach_doc", "thay_bang"},
    "kieu": {"kieu", "loai", "kieu_khop"},
    "hoa": {"phan_biet_hoa_thuong", "hoa_thuong", "phan_biet_hoa"},
    "ghi": {"ghi_chu", "ghichu", "note", "chu_thich"},
}


def _ten_truong(k, cot=None):
    kk = khoa(k)
    if cot:
        for truong, ten_cot in cot.items():
            if khoa(ten_cot) == kk:
                return truong
    for truong, ds in BI_DANH.items():
        if kk in ds:
            return truong
    return None


def _la_dung(v):
    return str(v).strip().lower() in ("1", "true", "x", "co", "có", "yes", "y", "dung", "đúng")


def _kieu(v):
    k = khoa(v).replace("_", "-") if str(v).strip() else "tu"
    k = {"chinh-xac": "chinh-xac", "chinhxac": "chinh-xac", "mau": "mau", "regex": "mau", "tu": "tu", "": "tu"}.get(k, k)
    return k if k in KIEU else None


class Bang:
    def __init__(self, duong):
        self.duong = str(duong)
        self.ten = Path(duong).name
        self.muc = []       # danh sách mục
        self.loi = []
        self.canh_bao = []

    def them(self, viet, doc, kieu, hoa, ghi, vi_tri):
        viet, doc = str(viet).strip(), str(doc).strip()
        if not viet:
            self.loi.append("%s: chữ viết trống" % vi_tri)
            return
        if not doc:
            self.loi.append("%s: \"%s\" chưa có chữ đọc (ô trống)" % (vi_tri, viet))
            return
        k = _kieu(kieu)
        if k is None:
            self.loi.append("%s: kiểu khớp lạ \"%s\" (chỉ nhận: tu, chinh-xac, mau)" % (vi_tri, kieu))
            return
        flags = 0 if hoa else re.I
        try:
            if k == "mau":
                pat = re.compile(viet, flags)
                if pat.search(""):
                    self.loi.append("%s: mẫu \"%s\" khớp cả chuỗi rỗng, sẽ chèn chữ khắp nơi" % (vi_tri, viet))
                    return
                pat.sub(doc, "x")           # thử đúng cú pháp chữ thay thế
            elif k == "chinh-xac":
                pat = re.compile(re.escape(viet), flags)
            else:
                pat = re.compile(r"(?<![\w-])" + re.escape(viet) + r"(?![\w-])", flags)
        except (re.error, IndexError) as e:
            self.loi.append("%s: mẫu \"%s\" sai cú pháp (%s)" % (vi_tri, viet, e))
            return
        self.muc.append(dict(viet=viet, doc=doc, kieu=k, hoa=bool(hoa), ghi=str(ghi or ""), re=pat, vi_tri=vi_tri, dem=0))


def _doc_json(b, duong, cot):
    try:
        du = json.loads(Path(duong).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        b.loi.append("%s: không đọc được JSON (%s)" % (b.ten, e))
        return
    if isinstance(du, dict):
        if isinstance(du.get("muc"), list):
            du = du["muc"]
        elif isinstance(du.get("bang"), list):
            du = du["bang"]
        else:
            du = [[k, v] for k, v in du.items()]
    if not isinstance(du, list):
        b.loi.append("%s: JSON phải là danh sách các mục" % b.ten)
        return
    for n, m in enumerate(du, 1):
        vt = "%s mục %d" % (b.ten, n)
        if isinstance(m, (list, tuple)):
            if len(m) < 2:
                b.loi.append("%s: mục thiếu chữ đọc" % vt)
                continue
            b.them(m[0], m[1], m[2] if len(m) > 2 else "tu", False, "", vt)
        elif isinstance(m, dict):
            d, la = {}, []
            for k, v in m.items():
                t = _ten_truong(k, cot)
                if t is None:
                    la.append(str(k))
                else:
                    d[t] = v
            if la:
                b.loi.append("%s: khoá lạ %s (dùng: viet, doc, kieu, phan_biet_hoa_thuong, ghi_chu)" % (vt, ", ".join(la)))
                continue
            b.them(d.get("viet", ""), d.get("doc", ""), d.get("kieu", "tu"), _la_dung(d.get("hoa", False)), d.get("ghi", ""), vt)
        else:
            b.loi.append("%s: mục phải là cặp [chữ viết, chữ đọc] hoặc đối tượng" % vt)


def _doc_csv(b, duong, cot, bo_qua):
    try:
        raw = Path(duong).read_text(encoding="utf-8-sig")
    except OSError as e:
        b.loi.append("%s: không đọc được (%s)" % (b.ten, e))
        return
    dong = raw.splitlines()
    if not dong:
        b.loi.append("%s: tệp trống" % b.ten)
        return
    dau = max((",", ";", "\t"), key=lambda c: dong[0].count(c))
    rd = csv.reader(dong, delimiter=dau)
    tieu_de = next(rd)
    anh_xa, la = {}, []
    for i, t in enumerate(tieu_de):
        tr = _ten_truong(t, cot)
        if tr:
            anh_xa[i] = tr
        elif khoa(t) not in {khoa(x) for x in bo_qua}:
            la.append(t)
    if la:
        b.loi.append("%s: cột lạ: %s. Nối với cột của skill bằng --cot viet=TênCột,doc=TênCột "
                     "hoặc bỏ qua bằng --bo-qua-cot TênCột" % (b.ten, ", ".join('"%s"' % x for x in la)))
        return
    if "viet" not in anh_xa.values() or "doc" not in anh_xa.values():
        b.loi.append("%s: thiếu cột chữ viết hoặc chữ đọc (tiêu đề tìm thấy: %s)" % (b.ten, ", ".join(tieu_de)))
        return
    for n, hang in enumerate(rd, 2):
        if not any(c.strip() for c in hang):
            continue
        d = {anh_xa[i]: v for i, v in enumerate(hang) if i in anh_xa}
        b.them(d.get("viet", ""), d.get("doc", ""), d.get("kieu", "tu"), _la_dung(d.get("hoa", False)), d.get("ghi", ""),
               "%s dòng %d" % (b.ten, n))


def _doc_txt(b, duong):
    try:
        raw = Path(duong).read_text(encoding="utf-8-sig")
    except OSError as e:
        b.loi.append("%s: không đọc được (%s)" % (b.ten, e))
        return
    for n, d in enumerate(raw.splitlines(), 1):
        if not d.strip() or d.lstrip().startswith("#"):
            continue
        kieu, hoa, thuoc = "tu", False, d
        m = re.match(r"^\s*((?:mau|chinh-xac|tu|hoa)(?:\s*,\s*(?:mau|chinh-xac|tu|hoa))*)\s*:\s*(.*)$", d)
        if m:
            for t in re.split(r"\s*,\s*", m.group(1)):
                if t == "hoa":
                    hoa = True
                else:
                    kieu = t
            thuoc = m.group(2)
        cat = re.split(r"\s*(?:=>|->)\s*|\t", thuoc, maxsplit=1)
        vt = "%s dòng %d" % (b.ten, n)
        if len(cat) < 2:
            b.loi.append("%s: thiếu dấu => giữa chữ viết và chữ đọc" % vt)
            continue
        b.them(cat[0], cat[1], kieu, hoa, "", vt)


def nap_bang(cac_duong, cot=None, bo_qua=(), bang_mau=()):
    """Nạp nhiều bảng theo thứ tự (bảng đứng trước thắng). Trả danh sách Bang (mỗi bảng có .muc, .loi, .canh_bao)."""
    ds = [Path(p) for p in cac_duong] + [THU_MUC_MAU / ("bang-%s.json" % t) for t in bang_mau]
    kq = []
    for p in ds:
        b = Bang(p)
        if not p.is_file():
            b.loi.append("%s: không thấy tệp" % p)
        else:
            e = p.suffix.lower()
            if e == ".json":
                _doc_json(b, p, cot or {})
            elif e in (".csv", ".tsv"):
                _doc_csv(b, p, cot or {}, bo_qua)
            elif e == ".txt":
                _doc_txt(b, p)
            else:
                b.loi.append("%s: đuôi tệp lạ (nhận .json, .csv, .txt)" % p.name)
        kq.append(b)
    return kq


def soat_bang(cac_bang):
    """Trả (loi, canh_bao, so_muc). Lỗi: tệp hỏng, ô trống, mẫu sai, cùng bảng có hai chữ đọc khác nhau cho một chữ viết."""
    loi, cb, so = [], [], 0
    thay = {}
    tat_ca = []
    for bi, b in enumerate(cac_bang):
        loi += b.loi
        cb += b.canh_bao
        trong = {}
        for m in b.muc:
            so += 1
            kh = (m["kieu"], m["viet"] if m["hoa"] else m["viet"].lower())
            if kh in trong:
                if trong[kh]["doc"] != m["doc"]:
                    loi.append("%s: \"%s\" có hai chữ đọc khác nhau (%s và %s)" % (m["vi_tri"], m["viet"], trong[kh]["doc"], m["doc"]))
                else:
                    cb.append("%s: \"%s\" bị lặp, bỏ bớt một mục" % (m["vi_tri"], m["viet"]))
            else:
                trong[kh] = m
            if kh in thay and thay[kh][0] != bi:
                cb.append("%s: \"%s\" đã có ở bảng đứng trước (%s), mục này không bao giờ được dùng" % (m["vi_tri"], m["viet"], thay[kh][1]))
            thay.setdefault(kh, (bi, m["vi_tri"]))
            if m["kieu"] != "mau" and m["doc"].lower() == m["viet"].lower():
                cb.append("%s: \"%s\" đọc y như viết, mục không có tác dụng" % (m["vi_tri"], m["viet"]))
            if re.search(r"\d", m["doc"]) and m["kieu"] != "mau":
                cb.append("%s: chữ đọc của \"%s\" còn chữ số, máy sẽ tự đổi số thành chữ" % (m["vi_tri"], m["viet"]))
            if m["kieu"] == "tu" and len(m["viet"]) == 1:
                cb.append("%s: \"%s\" chỉ một ký tự, dễ khớp nhầm" % (m["vi_tri"], m["viet"]))
            tat_ca.append((bi, m))
    for bi, m in tat_ca:      # mục ở bảng sau bị mục ngắn hơn ở bảng trước lấn
        if m["kieu"] != "tu":
            continue
        for bj, n in tat_ca:
            if bj < bi and n["kieu"] == "tu" and n["viet"].lower() != m["viet"].lower() and \
                    re.search(r"(?<![\w-])" + re.escape(n["viet"]) + r"(?![\w-])", m["viet"], re.I):
                cb.append("%s: \"%s\" chứa \"%s\" của bảng đứng trước (%s), phần này sẽ bị đổi trước" %
                          (m["vi_tri"], m["viet"], n["viet"], n["vi_tri"]))
                break
    return loi, cb, so


# ---------------------------------------------------------------- áp bảng
def _giu(giu, txt):
    if len(giu) >= 0x1800:
        raise ValueError("quá nhiều chỗ thay trong một câu")
    giu.append(txt)
    return chr(PUA0 + len(giu) - 1)


def _tra_giu(s, giu):
    return re.sub("[-]", lambda m: giu[ord(m.group(0)) - PUA0], s)


def thu_tu_muc(cac_bang):
    ds = []
    for b in cac_bang:
        lit = sorted([m for m in b.muc if m["kieu"] != "mau"], key=lambda m: -len(m["viet"]))
        ds += lit + [m for m in b.muc if m["kieu"] == "mau"]
    return ds


def ap_bang(s, cac_bang, giu):
    for m in thu_tu_muc(cac_bang):
        if m["kieu"] == "mau":
            s, n = m["re"].subn(lambda mm, m=m: _giu(giu, mm.expand(m["doc"])), s)
        else:
            s, n = m["re"].subn(lambda mm, d=m["doc"]: _giu(giu, d), s)
        m["dem"] += n
    return s


# ---------------------------------------------------------------- quy tắc đọc
NUM = r"(\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)"
NUM_TIEN = r"(\d{1,3}(?:[. ]\d{3})+|\d+(?:[.,]\d+)?)"     # tiền chấp nhận cả "20 000"
CHU_CAI = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                   "a bê xê đê e ép giê hát i gi ca e-lờ em en o pê quy e-rờ ét tê u vê vê-kép ích i dét".split()))
DON_VI = {
    "km": "ki lô mét", "m2": "mét vuông", "m²": "mét vuông", "m": "mét", "cm": "xăng ti mét", "mm": "mi li mét",
    "kg": "ki lô gam", "g": "gam", "mg": "mi li gam", "ml": "mi li lít", "l": "lít",
    "gb": "ghi ga bai", "mb": "mê ga bai", "kb": "ki lô bai", "tb": "tê ra bai",
    "ghz": "ghi ga héc", "mhz": "mê ga héc", "hz": "héc", "kw": "ki lô oát", "w": "oát", "v": "vôn",
    "°c": "độ xê", "°f": "độ ép",
}
_RE_DV = re.compile(r"(?<![\w.,])" + NUM + r"\s*(" + "|".join(re.escape(k) for k in sorted(DON_VI, key=lambda k: -len(k))) + r")(?![\w²])", re.I)


def _so(n):
    """Số viết (có thể có dấu chấm nghìn hoặc phẩy thập phân) -> chữ. Số nguyên lớn đọc như số, không đọc từng chữ số."""
    n = n.replace(" ", ".")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", n):
        return L.doc_so(int(n.replace(".", "")))
    if re.fullmatch(r"\d+", n):
        return L.doc_so(int(n))
    return L.so_thanh_chu(n)


def _thang(m):
    return "tư" if m == 4 else L.doc_so(m)


def _qt_ngay(s):
    dem = [0]

    def day_du(m):
        d, th, nam = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if not (1 <= d <= 31 and 1 <= th <= 12):
            return m.group(0)
        dem[0] += 1
        return "ngày %s tháng %s năm %s" % (L.doc_so(d), _thang(th), L.doc_so(nam))

    def ngay_thang(m):
        d, th = int(m.group(1)), int(m.group(2))
        if not (1 <= d <= 31 and 1 <= th <= 12):
            return m.group(0)
        dem[0] += 1
        return "ngày %s tháng %s" % (L.doc_so(d), _thang(th))

    def thang_nam(m):
        th = int(m.group(1))
        if not 1 <= th <= 12:
            return m.group(0)
        dem[0] += 1
        return "tháng %s năm %s" % (_thang(th), L.doc_so(int(m.group(2))))
    s = re.sub(r"(?<![\d/.-])(?:ngày\s+)?(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?![\d/-])", day_du, s, flags=re.I)
    s = re.sub(r"(?<![\w])ngày\s+(\d{1,2})[/-](\d{1,2})(?![\d/-])", ngay_thang, s, flags=re.I)
    s = re.sub(r"(?<![\w])tháng\s+(\d{1,2})[/-](\d{4})(?![\d/-])", thang_nam, s, flags=re.I)
    return s, dem[0]


def _qt_gio(s):
    dem = [0]

    def hm(m):
        g, p = int(m.group(1)), int(m.group(2))
        if g > 24 or p > 59:
            return m.group(0)
        dem[0] += 1
        kq = "%s giờ" % L.doc_so(g)
        if p:
            kq += " lẻ %s phút" % L.doc_so(p) if p < 10 else " %s phút" % L.doc_so(p)
        return kq

    def hh(m):
        g = int(m.group(1))
        if g > 24:
            return m.group(0)
        dem[0] += 1
        return "%s giờ" % L.doc_so(g)
    s = re.sub(r"(?<![\d:.,])(\d{1,2})[hH:](\d{2})(?![\d])", hm, s)
    s = re.sub(r"(?<![\d:.,])(\d{1,2})[hH](?![\w])", hh, s)
    return s, dem[0]


def _qt_tien(s):
    dem = [0]

    def them(chuoi):
        dem[0] += 1
        return chuoi
    s = re.sub(NUM + r"\s*k(?![\w])", lambda m: them("%s nghìn" % _so(m.group(1))), s, flags=re.I)
    s = re.sub(NUM + r"\s*tr(?![\w])", lambda m: them("%s triệu" % _so(m.group(1))), s, flags=re.I)
    s = re.sub(NUM_TIEN + r"\s*(?:đ|₫|vnđ|vnd|đồng)(?![\w])", lambda m: them("%s đồng" % _so(m.group(1))), s, flags=re.I)
    s = re.sub(NUM_TIEN + r"\s*(?:usd|\$)", lambda m: them("%s đô la Mỹ" % _so(m.group(1))), s, flags=re.I)
    s = re.sub(r"\$\s*" + NUM, lambda m: them("%s đô la Mỹ" % _so(m.group(1))), s)
    return s, dem[0]


def _chu_so(chuoi):
    return " ".join(L.CS[int(c)] for c in chuoi if c.isdigit())


def _qt_sdt(s):
    dem = [0]

    def dt(m):
        so = re.sub(r"\D", "", m.group(1))
        if len(so) not in (10, 11) or not so.startswith("0"):
            return m.group(0)
        dem[0] += 1
        return "%s, %s, %s" % (_chu_so(so[:4]), _chu_so(so[4:7]), _chu_so(so[7:]))

    def dd(m):
        dem[0] += 1
        return "%s, %s" % (_chu_so(m.group(1)), _chu_so(m.group(2)))
    s = re.sub(r"(?<![\d.,/-])(0\d(?:[ .\-]?\d){8,9})(?!\d)", dt, s)
    s = re.sub(r"(?<![\d.,/-])(1[89]00)[ .]?(\d{4})(?!\d)", dd, s)
    return s, dem[0]


def _qt_don_vi(s):
    dem = [0]

    def dv(m):
        dem[0] += 1
        return "%s %s" % (_so(m.group(1)), DON_VI[m.group(2).lower()])
    return _RE_DV.sub(dv, s), dem[0]


def _qt_so_lon(s):
    dem = [0]

    def so(m):
        dem[0] += 1
        return L.doc_so(int(m.group(0).replace(".", "")))
    return re.sub(r"(?<![\d.,])\d{1,3}(?:\.\d{3})+(?![\d.,])", so, s), dem[0]


def _qt_viet_tat(s):
    dem = [0]

    def vt(m):
        dem[0] += 1
        return " ".join(CHU_CAI[c].replace("-", " ") for c in m.group(1))
    return re.sub(r"(?<![\w])([A-Z]{2,5})(?![\w])", vt, s), dem[0]


QUY_TAC = {"ngay": _qt_ngay, "gio": _qt_gio, "tien": _qt_tien, "sdt": _qt_sdt, "don-vi": _qt_don_vi, "so-lon": _qt_so_lon,
           "viet-tat": _qt_viet_tat}


def chon_quy_tac(chuoi):
    """'mac-dinh', 'tat-ca', 'khong' hoặc danh sách ngăn cách bằng dấu phẩy."""
    ten = []
    for t in re.split(r"\s*,\s*", (chuoi or "mac-dinh").strip()):
        if t == "mac-dinh":
            ten += list(QUY_TAC_MAC_DINH)
        elif t == "tat-ca":
            ten += list(QUY_TAC_TAT_CA)
        elif t in ("khong", ""):
            pass
        elif t in QUY_TAC:
            ten.append(t)
        else:
            raise ValueError("quy tắc lạ \"%s\" (nhận: %s, mac-dinh, tat-ca, khong)" % (t, ", ".join(QUY_TAC)))
    return [t for t in QUY_TAC if t in ten]


def chu_doc_mo_rong(cau, cac_bang, quy_tac, dem=None):
    """Câu viết -> chữ máy sẽ đọc. Thứ tự: bảng (kết quả được giữ nguyên) -> quy tắc -> đổi số thành chữ cơ bản."""
    dem = {} if dem is None else dem
    giu = []
    s = ap_bang(cau, cac_bang, giu)
    for t in quy_tac:
        s, n = QUY_TAC[t](s)
        if n:
            dem[t] = dem.get(t, 0) + n
    s = _tra_giu(s, giu)
    return L.chu_doc(s, [])


def gom_dem(cac_bang):
    return {"%s: %s" % (b.ten, m["viet"]): m["dem"] for b in cac_bang for m in b.muc if m["dem"]}
