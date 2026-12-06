# -*- coding: utf-8 -*-
"""Soát khớp văn bản Word với ghi chú gốc của người dùng.

Trích mọi con số (gồm số tiền có dấu chấm phân cách, phần trăm), ngày tháng và tên riêng trong file Word,
rồi báo cái nào KHÔNG có trong ghi chú gốc (nghi do AI thêm vào hoặc gõ sai), kèm đoạn văn chứa nó.

  python scripts/soat_ghi_chu.py ket-qua/van-ban.docx ghi-chu-goc.txt
  python scripts/soat_ghi_chu.py ket-qua/van-ban.docx ghi-chu-goc.md --ra ket-qua/soat.txt --cho-phep "Hà Nội"
  python scripts/soat_ghi_chu.py ket-qua/thu-moi.docx thong-tin.txt --nguon-them khach.csv   (văn bản làm từ ghi chú cộng danh sách)

Dòng cuối luôn là 'KET QUA: DAT' hoặc 'KET QUA: KHONG DAT'.
Giới hạn: xem phần "Giới hạn" in cuối báo cáo.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import csv
import io
import json
import re
import sys
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

import _loai_mo_rong as LP  # noqa: E402
from _chung import van_ban_doan  # noqa: E402

# ---------------------------------------------------------------- chuẩn hóa chữ
def bo_dau(s):
    return LP.bo_dau_thuong(s)


def chuan_ten(s):
    """Hạ chữ thường, GIỮ dấu tiếng Việt (để bắt lỗi gõ sai dấu như Hưng/Hùng), chữ và số cách nhau một khoảng trắng."""
    s = unicodedata.normalize("NFC", str(s or "")).lower()
    return re.sub(r"[^\w]+|_+", " ", s).strip()


def chuan_chu(s):
    """Hạ chữ thường, bỏ dấu, chỉ giữ chữ và số cách nhau một khoảng trắng."""
    return re.sub(r"[^a-z0-9]+", " ", bo_dau(s)).strip()


# ---------------------------------------------------------------- ngày
RE_ISO = re.compile(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)")
RE_DMY = re.compile(r"(?<!\d)(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(\d{4})(?!\d)")
RE_NGAY_CHU = re.compile(r"ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})(?:\s+năm\s+(\d{4}))?", re.I)
RE_THANG_NAM = re.compile(r"tháng\s+(\d{1,2})\s+năm\s+(\d{4})", re.I)
RE_DM = re.compile(r"(?<![\d/.\-])(\d{1,2})\s*/\s*(\d{1,2})(?![\d/])")


def trich_ngay(text):
    """Trả (danh sách (kiểu, giá trị, chuỗi gốc), chữ đã che ngày). kiểu: full (d,m,y), dm (d,m), my (m,y)."""
    kq = []
    work = text

    def che(m):
        nonlocal work
        work = work[:m.start()] + " " * (m.end() - m.start()) + work[m.end():]

    for m in list(RE_ISO.finditer(work)):
        kq.append(("full", (int(m.group(3)), int(m.group(2)), int(m.group(1))), m.group(0)))
        che(m)
    for m in list(RE_DMY.finditer(work)):
        kq.append(("full", (int(m.group(1)), int(m.group(2)), int(m.group(3))), m.group(0)))
        che(m)
    for m in list(RE_NGAY_CHU.finditer(work)):
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        kq.append(("full", (d, mo, int(y)), m.group(0)) if y else ("dm", (d, mo), m.group(0)))
        che(m)
    for m in list(RE_THANG_NAM.finditer(work)):
        kq.append(("my", (int(m.group(1)), int(m.group(2))), m.group(0)))
        che(m)
    for m in list(RE_DM.finditer(work)):
        d, mo = int(m.group(1)), int(m.group(2))
        if 1 <= d <= 31 and 1 <= mo <= 12:
            kq.append(("dm", (d, mo), m.group(0)))
            che(m)
    return kq, work


def tap_ngay_ghi_chu(ds):
    full = {v for k, v, _ in ds if k == "full"}
    dm_goc = {v for k, v, _ in ds if k == "dm"}
    dm_all = dm_goc | {(d, m) for d, m, _ in full}
    my_all = {v for k, v, _ in ds if k == "my"} | {(m, y) for _, m, y in full}
    return full, dm_goc, dm_all, my_all


def nam_trong_ghi_chu(tap):
    full, _, _, my_all = tap
    return {y for _, _, y in full} | {y for _, y in my_all}


def ngay_trong_ghi_chu(kieu, v, tap):
    full, dm_goc, dm_all, my_all = tap
    if kieu == "full":
        return v in full or (v[0], v[1]) in dm_goc
    if kieu == "dm":
        return v in dm_all
    return v in my_all


def hien_ngay(kieu, v):
    if kieu == "full":
        return f"ngày {v[0]:02d}/{v[1]:02d}/{v[2]}"
    if kieu == "dm":
        return f"ngày {v[0]:02d}/{v[1]:02d}"
    return f"tháng {v[0]:02d}/{v[1]}"


# ---------------------------------------------------------------- số
RE_DIEN_THOAI = re.compile(r"(?<![\d.,])(0\d{2,3}[ .\-]?\d{3}[ .\-]?\d{3,4})(?![\d])")
RE_SO = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)*)")
RE_DON_VI = re.compile(r"\s*(triệu|tr|tỷ|tỉ|nghìn|ngàn|nghin|k)\b", re.I)
HE_SO = {"triệu": Decimal(10) ** 6, "tr": Decimal(10) ** 6, "tỷ": Decimal(10) ** 9, "tỉ": Decimal(10) ** 9,
         "nghìn": Decimal(1000), "ngàn": Decimal(1000), "nghin": Decimal(1000), "k": Decimal(1000)}


def _chuoi_so(d):
    d = d.normalize()
    s = format(d, "f")
    return s


def chuan_so(tok):
    """'1.250.000' -> '1250000'; '41,9' -> '41.9'; '07' -> '7'. Không hiểu thì None."""
    t = tok.strip()
    if re.fullmatch(r"\d+", t):
        return _chuoi_so(Decimal(t))
    if "." in t and "," in t:
        dec = t[max(t.rfind("."), t.rfind(","))]
        khac = "," if dec == "." else "."
        t = t.replace(khac, "")
        t = t.replace(dec, ".")
    elif re.fullmatch(r"[1-9]\d{0,2}([.,]\d{3})+", t):
        t = re.sub(r"[.,]", "", t)
    elif re.fullmatch(r"\d+[.,]\d+", t):
        t = t.replace(",", ".")
    try:
        return _chuoi_so(Decimal(t))
    except InvalidOperation:
        return None


def trich_so(text):
    """Trả danh sách (giá trị chuẩn hóa, chuỗi gốc, [giá trị khi nhân đơn vị triệu/tỷ/...])."""
    kq = []
    work = text
    for m in list(RE_DIEN_THOAI.finditer(work)):
        ds = re.sub(r"\D", "", m.group(1))
        kq.append((_chuoi_so(Decimal(ds)), m.group(1), []))
        work = work[:m.start()] + " " * (m.end() - m.start()) + work[m.end():]
    for m in RE_SO.finditer(work):
        v = chuan_so(m.group(1))
        if v is None:
            continue
        mo_rong = []
        du = RE_DON_VI.match(work, m.end())
        if du:
            try:
                mo_rong.append(_chuoi_so(Decimal(v) * HE_SO[du.group(1).lower()]))
            except InvalidOperation:
                pass
        kq.append((v, m.group(1) + (du.group(0) if du else ""), mo_rong))
    return kq


# ---------------------------------------------------------------- tên riêng
LA_MA = re.compile(r"^[IVXLC]{1,4}$")
TU_DAU = {"ong", "ba", "anh", "chi", "co", "chu", "em", "thay", "ngai", "dong", "chi", "quy", "kinh", "tai", "theo",
          "voi", "ve", "cho", "cua", "do", "de", "khi", "neu", "sau", "truoc", "tu", "den", "cac", "nhung", "moi",
          "nhu", "va", "hoac", "trong", "can", "cu", "giao", "thong", "xet", "hien", "nay", "toi", "chung", "ban",
          "phong", "cong", "ty", "so", "gui", "dai", "dien", "nguoi", "chu"}
TAT_CA_HOA_BO = {"TNHH", "VND", "VNĐ", "STT", "GTGT", "ĐVT", "TMCP"}


def tu_dung_san():
    """Từ nằm trong chữ cố định do skill tự sinh (tên văn bản, nhãn chữ ký...), không coi là tên riêng."""
    tu = set()
    cum = [LP.QUOC_HIEU, LP.TIEU_NGU, "Kính gửi", "Nơi nhận", "Ký, ghi rõ họ tên", "Ký, ghi rõ họ tên, đóng dấu",
           "Tổng cộng", "Công ty", "Trân trọng", "Phòng"]
    for v in LP.LOAI.values():
        cum += [c for c, _ in v["dau_hieu"]]
        cum.append(v["ten"])
    cum += ["BÁO CÁO", "TỜ TRÌNH", "THÔNG BÁO", "CÔNG VĂN", "ĐẠI DIỆN", "NGƯỜI CHỨNG KIẾN", "TRƯỞNG BỘ PHẬN",
            "KẾ TOÁN TRƯỞNG", "GIÁM ĐỐC", "THƯ KÝ", "CHỦ TỌA"]
    for c in cum:
        tu |= set(chuan_chu(c).split())
    return tu


DUNG_SAN = tu_dung_san()


def cac_cum_ten(text):
    """Các cụm viết hoa liên tiếp (>= 2 từ) và từ viết tắt viết hoa dài >= 3 chữ. Trả [(cụm, [từ])]."""
    tu = list(re.finditer(r"[^\W\d_]+", text))

    def hoa(m):
        w = m.group(0)
        return w[0].isupper() and not LA_MA.match(w)
    cum = []
    hien = []
    prev = None
    for m in tu:
        if hoa(m) and prev is not None and hien and text[prev.end():m.start()].strip("  ") == "" \
                and "\n" not in text[prev.end():m.start()]:
            hien.append(m)
        elif hoa(m):
            if hien:
                cum.append(hien)
            hien = [m]
        else:
            if hien:
                cum.append(hien)
            hien = []
        prev = m
    if hien:
        cum.append(hien)
    kq = []
    for c in cum:
        ws = [m.group(0) for m in c]
        if len(ws) >= 2:
            kq.append((" ".join(ws), ws))
        elif len(ws[0]) >= 3 and ws[0].isupper() and ws[0] not in TAT_CA_HOA_BO:
            kq.append((ws[0], ws))
    return kq


def ten_co_trong_ghi_chu(ws, gc_dau, gc_khong_dau):
    """Trả 'co' | 'khong' | 'chi_khi_bo_dau'.
    Thử cả cụm, rồi bỏ 1-2 từ đầu là chức danh/từ nối (Ông, Bà, Tại...). Cụm chỉ còn 1 từ thì không kiểm."""
    kd = [chuan_chu(w) for w in ws]
    if kd and all(c in DUNG_SAN for c in kd):
        return "co"
    chi_bo_dau = False
    for bo in range(0, min(2, len(ws) - 1) + 1):
        if bo > 0 and kd[bo - 1] not in TU_DAU:
            break
        if len(ws) - bo < 2 and bo > 0:
            return "co"  # chỉ còn một từ sau khi bỏ chức danh: không đủ cơ sở báo
        if " " + " ".join(chuan_ten(w) for w in ws[bo:]) + " " in gc_dau:
            return "co"
        if " " + " ".join(kd[bo:]) + " " in gc_khong_dau:
            chi_bo_dau = True
    return "chi_khi_bo_dau" if chi_bo_dau else "khong"


# ---------------------------------------------------------------- đọc file
def doc_ghi_chu(path):
    """Đọc một tệp nguồn thành văn bản. .csv: mỗi ô một dòng; .json: mọi chữ và số trong giá trị (bỏ tên khóa)."""
    raw = Path(path).read_bytes()
    text = None
    for enc in ("utf-8-sig", "utf-16"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeError:
            continue
    if text is None:
        text = raw.decode("cp1252", errors="replace")
    suf = Path(path).suffix.lower()
    try:
        if suf == ".csv":
            dong1 = text.splitlines()[0] if text.strip() else ""
            delim = max((",", ";", "\t"), key=lambda d: dong1.count(d))
            return "\n".join(c for r in csv.reader(io.StringIO(text), delimiter=delim) for c in r if c.strip())
        if suf == ".json":
            out = []

            def di(v):
                if isinstance(v, dict):
                    for x in v.values():
                        di(x)
                elif isinstance(v, list):
                    for x in v:
                        di(x)
                elif v is not None:
                    out.append(str(v))
            di(json.loads(text))
            return "\n".join(out)
    except Exception:
        pass  # đọc không được theo định dạng thì dùng nguyên văn bản
    return text


def doan_van(doc):
    """[(chữ, là đầu mục?, bỏ số?)]: mọi đoạn thân văn bản kể cả trong bảng (không gồm đầu/chân trang)."""
    bo_so = set()
    for t in doc.tables:
        if not t.rows:
            continue
        for ci, c in enumerate(t.rows[0].cells):
            if chuan_chu(c.text) in ("stt", "tt", "so tt"):
                for r in t.rows[1:]:
                    try:
                        for p in r.cells[ci]._tc.iter(qn("w:p")):
                            bo_so.add(p)
                    except IndexError:
                        pass
    out = []
    for p in doc.element.body.iter(qn("w:p")):
        txt = van_ban_doan(p)
        if not txt.strip():
            continue
        st = p.xpath("./w:pPr/w:pStyle/@w:val")
        dau_muc = bool(st) and (st[0].lower().startswith(("heading", "title", "tiêu")) or st[0].lower() == "title")
        out.append((txt, dau_muc, p in bo_so))
    return out


def trich_doan(txt, ngan=230):
    t = re.sub(r"\s+", " ", txt).strip()
    return t if len(t) <= ngan else t[:ngan] + " (cắt bớt)"


# ---------------------------------------------------------------- chính
def so_khop(doc_path, ghi_chu_paths, cho_phep=()):
    doc = Document(str(doc_path))
    if isinstance(ghi_chu_paths, (str, Path)):
        ghi_chu_paths = [ghi_chu_paths]
    ghi_chu = "\n".join(doc_ghi_chu(p) for p in ghi_chu_paths) + "\n" + "\n".join(cho_phep)
    # --- ghi chú gốc
    ngay_gc, che = trich_ngay(ghi_chu)
    tap_ngay = tap_ngay_ghi_chu(ngay_gc)
    so_gc = set()
    for v, _, mo in trich_so(che):
        so_gc.add(v)
        so_gc.update(mo)
    nam_gc = nam_trong_ghi_chu(tap_ngay)
    gc_khong_dau = " " + chuan_chu(ghi_chu) + " "
    gc_dau = " " + chuan_ten(ghi_chu) + " "
    # --- văn bản
    loi = {"so": {}, "ngay": {}, "ten": {}}
    dem = {"so": 0, "ngay": 0, "ten": 0}
    thong_ke_so = set()
    for txt, la_dau_muc, bo_so in doan_van(doc):
        ngay_vb, che_vb = trich_ngay(txt)
        for kieu, v, goc in ngay_vb:
            dem["ngay"] += 1
            if not ngay_trong_ghi_chu(kieu, v, tap_ngay):
                loi["ngay"].setdefault((kieu, v), {"hien": hien_ngay(kieu, v), "goc": goc, "doan": []})["doan"].append(txt)
        if not bo_so:
            for v, goc, mo in trich_so(che_vb):
                thong_ke_so.add(v)
                dem["so"] += 1
                la_nam_co = v.isdigit() and 1990 <= int(v) <= 2100 and int(v) in nam_gc
                if v not in so_gc and not any(x in so_gc for x in mo) and not la_nam_co:
                    loi["so"].setdefault(v, {"hien": goc, "goc": goc, "doan": []})["doan"].append(txt)
        if not la_dau_muc:
            for cum, ws in cac_cum_ten(txt):
                dem["ten"] += 1
                kq_ten = ten_co_trong_ghi_chu(ws, gc_dau, gc_khong_dau)
                if kq_ten != "co":
                    hien = cum + (" (ghi chú có cụm này nhưng khác dấu, nghi gõ sai dấu)" if kq_ten == "chi_khi_bo_dau" else "")
                    loi["ten"].setdefault(chuan_ten(cum), {"hien": hien, "goc": cum, "doan": []})["doan"].append(txt)
    return loi, dem, (len(so_gc), len(ngay_gc))


def viet_bao_cao(doc_path, ghi_chu_path, loi, dem, gc_dem):
    d = []
    d.append(f"Soát khớp văn bản với ghi chú gốc")
    d.append(f"  Văn bản : {doc_path}")
    for i, g in enumerate(ghi_chu_path if isinstance(ghi_chu_path, list) else [ghi_chu_path]):
        d.append(("  Ghi chú : " if i == 0 else "  Nguồn thêm: ") + str(g))
    d.append(f"  Ghi chú gốc có {gc_dem[0]} giá trị số và {gc_dem[1]} ngày trích được.")
    d.append(f"  Văn bản có {dem['so']} số, {dem['ngay']} ngày, {dem['ten']} cụm tên riêng đã đem so.")
    tong = 0
    nhan = {"so": "SỐ (kể cả số tiền, phần trăm)", "ngay": "NGÀY THÁNG", "ten": "TÊN RIÊNG (cụm viết hoa)"}
    for k in ("so", "ngay", "ten"):
        muc = loi[k]
        d.append("")
        d.append(f"-- {nhan[k]} không có trong ghi chú gốc: {len(muc)} --")
        for i, (khoa, v) in enumerate(muc.items(), start=1):
            tong += 1
            chuan = f"  (chuẩn hóa: {khoa})" if k == "so" and khoa != v["goc"] else ""
            d.append(f"{i}. {v['hien']}{chuan}  [xuất hiện {len(v['doan'])} lần]")
            for dd in v["doan"][:2]:
                d.append(f"     Đoạn: \"{trich_doan(dd)}\"")
    d.append("")
    d.append("Giới hạn: máy chỉ so được thứ trích được. Số viết bằng chữ (\"mười hai\") không trích được nên có thể báo thừa;")
    d.append("tên riêng nhận theo chữ viết hoa nên có thể sót (tên một từ, tên viết thường) hoặc báo thừa (tiêu đề, từ viết hoa đầu câu).")
    d.append("Phân số như 6/6 bị đọc thành ngày 06/06; số viết bằng chữ và ngày viết bằng chữ hoàn toàn (\"mồng năm tháng mười một\") không đọc được.")
    d.append("Máy không biết ý nghĩa: số và tên có trong ghi chú nhưng đặt sai chỗ thì vẫn lọt. Người ký vẫn phải đọc lại.")
    d.append("Mục nào báo thừa mà đúng ý bạn: thêm vào ghi chú, hoặc dùng --cho-phep \"cụm chữ\".")
    ket = "KET QUA: DAT" if tong == 0 else f"KET QUA: KHONG DAT - {tong} mục không có trong ghi chú gốc"
    return "\n".join(d), ket, tong


def main():
    ap = argparse.ArgumentParser(description="Soát khớp file Word với ghi chú gốc (số, ngày, tên riêng)")
    ap.add_argument("docx", help="file Word đã tạo")
    ap.add_argument("ghi_chu", nargs="+", help="ghi chú gốc .txt/.md; có thể ghi nhiều tệp nguồn (.csv, .json đọc như văn bản)")
    ap.add_argument("--nguon-them", nargs="*", default=[], help="tệp nguồn thêm (ví dụ danh sách khách .csv)")
    ap.add_argument("--ra", help="tệp báo cáo (mặc định: <file Word>.soat.txt cạnh file Word)")
    ap.add_argument("--cho-phep", nargs="*", default=[], help="cụm chữ/số coi như có trong ghi chú (ví dụ tên cơ quan)")
    a = ap.parse_args()
    nguon = list(a.ghi_chu) + list(a.nguon_them)
    for p in [a.docx] + nguon:
        if not Path(p).exists():
            print(f"LỖI: không thấy {p}")
            print("KET QUA: KHONG DAT - thiếu tệp")
            sys.exit(2)
    try:
        loi, dem, gc_dem = so_khop(a.docx, nguon, a.cho_phep)
    except Exception as e:  # noqa: BLE001
        print(f"LỖI: không soát được: {e}")
        print("KET QUA: KHONG DAT - không mở được tệp")
        sys.exit(2)
    bao_cao, ket, tong = viet_bao_cao(a.docx, nguon, loi, dem, gc_dem)
    ra = Path(a.ra) if a.ra else Path(a.docx).with_suffix(".soat.txt")
    ra.parent.mkdir(parents=True, exist_ok=True)
    ra.write_text(bao_cao + "\n\n" + ket + "\n", encoding="utf-8")
    print(bao_cao)
    print(f"(Báo cáo đã ghi ở {ra})")
    print(ket)
    sys.exit(1 if tong else 0)


if __name__ == "__main__":
    main()
