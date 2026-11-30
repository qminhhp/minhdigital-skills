# -*- coding: utf-8 -*-
"""Đọc hợp đồng từ .docx, .pdf có lớp chữ, hoặc .txt/.md (kể cả bản chép từ ảnh quét) và đưa về một dạng chung.

  python scripts/doc_tep.py hop-dong.pdf --ra ket-qua

Với PDF: trích chữ từng trang, báo trang nào KHÔNG có lớp chữ (PDF ảnh quét). Nếu có trang không có chữ,
lệnh dừng (mã thoát 3) và in lệnh chuẩn bị ảnh để trợ lý AI đọc và chép lại. Máy không đọc chữ trong ảnh.
Mã thoát: 0 đọc được hết, 2 sai đầu vào hoặc thiếu thư viện, 3 có trang không có lớp chữ.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import re
from pathlib import Path

import _mo_rong_chung as C

DUOI_ANH = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp")
RE_DIEU = re.compile(r"^\s*(ĐIỀU|Điều|ĐIÊU)\s+[\dIVXLC]+\b")
RE_PHU_LUC = re.compile(r"^\s*(PHỤ LỤC|Phụ lục|CHƯƠNG|Chương|MỤC|Mục|PHẦN|Phần)\s+[\dIVXLC]+\b")
RE_VIET_HOA = re.compile(r"^\s*(\d+|[IVXLC]+)[.)]\s+[A-ZÀ-Ỵ][A-ZÀ-Ỵ0-9\s,/&()-]{3,70}$")
RE_DAU_MUC = re.compile(r"^\s*(\d+(\.\d+)*[.)]|[a-zđ][.)]|[-•+*])\s+")
RE_SO_TRANG = re.compile(r"^\s*(trang\s*)?\d{1,3}(\s*/\s*\d{1,3})?\s*$|^\s*-\s*\d{1,3}\s*-\s*$", re.I)
RE_NHAN_GHI_CHU = re.compile(r"^\s*\[(?!\s*(?:không rõ|\?|CHƯA CHÉP))[^\]]*\]\s*$", re.I)
KET_CAU = ".!?;:)”\""
TU_PHO_BIEN = ("của", "và", "bên", "hợp đồng", "điều", "được", "có", "các", "thanh toán")


class LoiDocTep(Exception):
    def __init__(self, msg, ma=2, trang_thieu=None):
        super().__init__(msg)
        self.ma = ma
        self.trang_thieu = trang_thieu or []


def la_tieu_de(t):
    t = t.strip()
    if not t or len(t) > 120 or len(t.split()) > 16 or t.endswith((",", ";")):
        return False
    return bool(RE_DIEU.match(t) or RE_PHU_LUC.match(t) or RE_VIET_HOA.match(t))


def gan_ngu_canh(khoi):
    ctx = "Phần đầu hợp đồng"
    for b in khoi:
        if la_tieu_de(b["text"]):
            ctx = b["text"][:90]
            b["la_tieu_de"] = True
        else:
            b["la_tieu_de"] = False
        b["ngu_canh"] = ctx
    return khoi


def _chuan(s):
    s = C.nfc(s).replace("\u00a0", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", s).strip()


def _hang_bang(text):
    """Dòng có dấu | là hàng bảng: bỏ ô trống để khớp với hàng bảng đọc từ Word."""
    if "|" not in text:
        return text
    return " | ".join(c.strip() for c in text.split("|") if c.strip())


# ---------------------------------------------------------------- lớp chữ của PDF
def danh_gia_lop_chu(text):
    """Trả (ket_luan, ly_do): 'tot' | 'trong' | 'hong'. 'hong' là có chữ nhưng không đọc được (font cũ, chữ rác)."""
    t = C.nfc(text or "")
    chu = [c for c in t if not c.isspace()]
    if len(chu) < 20:
        return "trong", "không có chữ"
    la = sum(1 for c in chu if c in "\ufffd" or 0xE000 <= ord(c) <= 0xF8FF)
    if la / len(chu) > 0.03:
        return "hong", f"{la} ký tự rác trên {len(chu)} ký tự (thường do font cũ)"
    if len(chu) > 300:
        thap = C.chuan_dau(t)
        if not any(w in thap for w in TU_PHO_BIEN):
            return "hong", "không thấy từ tiếng Việt thông dụng nào (lớp chữ có thể bị mã hóa sai)"
    return "tot", ""


def trich_trang_pdf(path):
    """Trả list theo trang: {"text": toàn chữ của trang, "hang": [dòng có vị trí]}. Dòng: {text, l, r, b, t, bang}."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        raise LoiDocTep("Thiếu thư viện pypdfium2. Cài bằng: pip install pypdfium2 pillow (Mac nếu báo externally-managed-environment thì "
                        "dùng ~/skill-venv, xem mục Cài đặt trong SKILL.md).", 2)
    try:
        pdf = pdfium.PdfDocument(str(path))
    except Exception as e:  # noqa: BLE001
        raise LoiDocTep(f"Không mở được PDF {path}: {e}. Nếu PDF có mật khẩu thì mở khóa rồi lưu bản mới.", 2)
    ds = []
    try:
        for i in range(len(pdf)):
            page = pdf[i]
            tp = page.get_textpage()
            full = C.nfc(tp.get_text_range() or "")
            cao = page.get_size()[1]
            muc = []
            try:
                for k in range(tp.count_rects()):
                    l, b, r, t = tp.get_rect(k)
                    tx = _chuan(tp.get_text_bounded(l, b, r, t) or "")
                    if tx:
                        muc.append({"text": tx, "l": l, "r": r, "b": b, "t": t, "cao_trang": cao})
            except Exception:
                muc = []
            ds.append({"text": full, "hang": _ghep_hang(muc)})
    finally:
        try:
            pdf.close()
        except Exception:
            pass
    return ds


def _ghep_hang(muc):
    """Gộp các mảnh chữ cùng một hàng ngang (ô của bảng) thành một dòng, ô cách nhau bằng ' | '."""
    hang = []
    for m in muc:
        if hang:
            h = hang[-1]
            tam = (m["b"] + m["t"]) / 2
            if h["b"] <= tam <= h["t"] and m["l"] > h["r"] - 1:
                h["cac"].append(m["text"])
                h["r"] = max(h["r"], m["r"])
                h["b"], h["t"] = min(h["b"], m["b"]), max(h["t"], m["t"])
                continue
        hang.append({"cac": [m["text"]], "l": m["l"], "r": m["r"], "b": m["b"], "t": m["t"], "cao_trang": m["cao_trang"]})
    for h in hang:
        h["bang"] = len(h["cac"]) > 1
        h["text"] = " | ".join(x.strip() for x in h["cac"] if x.strip())
    return hang


def gop_doan_hinh_hoc(cac_trang):
    """Dựng đoạn văn từ vị trí dòng: khoảng cách dọc, dòng ngắn, đầu mục. Trả list chuỗi, hoặc None nếu PDF không có vị trí."""
    dong = []
    for p, tr in enumerate(cac_trang):
        for h in tr["hang"]:
            if RE_SO_TRANG.match(h["text"]) and (h["b"] < 0.1 * h["cao_trang"] or h["t"] > 0.9 * h["cao_trang"]):
                continue  # số trang ở chân hoặc đầu trang
            dong.append(dict(h, trang=p))
    if not dong:
        return None
    thuong = [h for h in dong if not h["bang"]]
    if not thuong:
        return [h["text"] for h in dong]
    le_phai = max(h["r"] for h in thuong)
    le_trai = min(h["l"] for h in thuong)
    ngang = max(1.0, le_phai - le_trai)
    doan, cur = [], []
    truoc = None
    for h in dong:
        moi = False
        if truoc is None:
            moi = False
        elif h["bang"] or truoc["bang"]:
            moi = True
        elif la_tieu_de(h["text"]) or la_tieu_de(truoc["text"]) or RE_DAU_MUC.match(h["text"]):
            moi = True
        else:
            cao = max(truoc["t"] - truoc["b"], h["t"] - h["b"], 1.0)
            if h["trang"] == truoc["trang"] and (truoc["b"] - h["t"]) > 0.45 * cao:
                moi = True
            elif truoc["r"] < le_phai - 0.15 * ngang:
                moi = True
        if moi and cur:
            doan.append(" ".join(cur))
            cur = []
        cur.append(h["text"])
        truoc = h
    if cur:
        doan.append(" ".join(cur))
    return doan


def _bo_so_trang(dong):
    d = list(dong)
    while d and not d[0].strip():
        d.pop(0)
    while d and not d[-1].strip():
        d.pop()
    for _ in range(2):
        if d and RE_SO_TRANG.match(d[0]):
            d.pop(0)
        if d and RE_SO_TRANG.match(d[-1]):
            d.pop()
    return d


def gop_dong(dong):
    """Từ các dòng đã xuống dòng cứng (PDF, bản chép) dựng lại đoạn văn.
    Dòng trống luôn ngắt đoạn. Dòng mở đầu bằng 'Điều N', '1.1.', 'a)', '-' bắt đầu đoạn mới.
    Dòng trước kết thúc bằng dấu chấm câu và ngắn hơn dòng đầy chữ thì dòng sau cũng bắt đầu đoạn mới."""
    co_dong_trong = sum(1 for x in dong if not x.strip()) >= 3
    doai = [len(x.strip()) for x in dong if x.strip()]
    rong = max(doai) if doai else 0
    doan, cur = [], []

    def xa():
        if cur:
            doan.append(" ".join(cur))
            cur.clear()

    for x in dong:
        s = x.strip()
        if not s:
            xa()
            continue
        if cur:
            truoc = cur[-1]
            moi = bool(la_tieu_de(s) or RE_DAU_MUC.match(s) or la_tieu_de(truoc) or "|" in s or "|" in truoc)
            if not moi and not co_dong_trong and truoc.endswith(tuple(KET_CAU)) and len(truoc) < 0.9 * rong:
                moi = True
            if moi:
                xa()
        cur.append(s)
    xa()
    return doan


def khoi_tu_doan(doan):
    khoi = []
    for d in doan:
        t = _hang_bang(_chuan(d))
        if t:
            khoi.append({"text": t, "la_bang": "|" in t})
    return gan_ngu_canh(khoi)


# ---------------------------------------------------------------- đọc theo loại tệp
def doc_docx(path):
    try:
        from docx import Document
        Document(str(path))
    except ImportError:
        raise LoiDocTep("Thiếu thư viện python-docx. Cài bằng: pip install python-docx", 2)
    except Exception as e:  # noqa: BLE001
        raise LoiDocTep(f"Không mở được {path}: {e}. File .doc cũ thì mở bằng Word và Lưu thành .docx.", 2)
    import so_sanh as CB
    khoi_co_ban, info = CB.doc_hop_dong(str(path))
    khoi = []
    for b in khoi_co_ban:
        if b["kieu"] == "p":
            khoi.append({"text": b["text"], "la_bang": False, "nhan_so": b.get("nhan_so", "")})
        else:
            for r in b["rows"]:
                t = " | ".join(c for c in r if c)
                if t:
                    khoi.append({"text": t, "la_bang": True})
    return gan_ngu_canh(khoi), info


def doc_txt(path):
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = raw.decode("utf-16")
        except UnicodeError:
            raise LoiDocTep(f"{path} không phải UTF-8. Mở bằng Notepad, chọn Lưu thành, mã hóa UTF-8.", 2)
    dong = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    dong = [d for d in dong if not re.match(r"^\s*===\s*TRANG\s+\d+\s*===\s*$", d, re.I)]
    # dòng nhận xét của trợ lý nằm trong ngoặc vuông (ví dụ [không thấy chữ ký trong ảnh]) không phải chữ của hợp đồng: bỏ khi so và khi soát.
    # Nhãn hợp lệ [không rõ], [CHƯA CHÉP] được giữ.
    dong = [d for d in dong if not RE_NHAN_GHI_CHU.match(d)]
    return khoi_tu_doan(gop_dong(dong)), {"theo_doi_chen": 0, "theo_doi_xoa": 0, "so_chu_thich": 0, "chu_thich": []}


def doc_pdf(path, cho_phep_thieu=False):
    ds = trich_trang_pdf(path)
    if not ds:
        raise LoiDocTep(f"PDF {path} không có trang nào.", 2)
    thieu, hong = [], []
    for i, tr in enumerate(ds, start=1):
        kl, ly = danh_gia_lop_chu(tr["text"])
        if kl == "trong":
            thieu.append(i)
        elif kl == "hong":
            hong.append((i, ly))
    if (thieu or hong) and not cho_phep_thieu:
        loai = sorted(set(thieu + [p for p, _ in hong]))
        raise LoiDocTep(f"PDF {Path(path).name}: trang {', '.join(map(str, loai))} không có lớp chữ dùng được "
                        + ("(" + "; ".join(f"trang {p}: {l}" for p, l in hong) + ")" if hong else "(PDF ảnh quét)"), 3, loai)
    doan = gop_doan_hinh_hoc(ds)
    if doan is None:  # không lấy được vị trí: dùng dòng chữ thô
        dong = []
        for tr in ds:
            dong += _bo_so_trang(tr["text"].replace("\r\n", "\n").replace("\r", "\n").split("\n"))
        doan = gop_dong([d for d in dong if d.strip()])
    info = {"theo_doi_chen": 0, "theo_doi_xoa": 0, "so_chu_thich": 0, "chu_thich": [], "so_trang": len(ds)}
    return khoi_tu_doan(doan), info


def doc_van_ban(path):
    """Trả (khoi, thong_tin). khoi: list {text, la_bang, ngu_canh, la_tieu_de}. Ném LoiDocTep khi không đọc được."""
    p = Path(path)
    if not p.exists():
        raise LoiDocTep(f"Không thấy tệp {path}. Kiểm lại đường dẫn (có dấu cách thì đặt trong nháy kép).", 2)
    duoi = p.suffix.lower()
    if duoi == ".docx":
        return doc_docx(p)
    if duoi == ".pdf":
        return doc_pdf(p)
    if duoi in (".txt", ".md"):
        return doc_txt(p)
    if duoi in DUOI_ANH:
        raise LoiDocTep(f"{p.name} là ảnh. Máy không đọc chữ trong ảnh. Chạy bước chuẩn bị ảnh để trợ lý AI đọc và chép lại:\n  "
                        + C.lenh("chuan_bi_anh_quet.py", str(p), "--ra", "ket-qua"), 3)
    if duoi == ".doc":
        raise LoiDocTep(f"{p.name} là file .doc cũ. Mở bằng Word và Lưu thành .docx rồi chạy lại.", 2)
    raise LoiDocTep(f"Không đọc được loại tệp '{duoi}'. Nhận .docx, .pdf (có lớp chữ), .txt, .md.", 2)


def main():
    ap = argparse.ArgumentParser(description="Đọc hợp đồng từ .docx, .pdf có lớp chữ, .txt")
    ap.add_argument("tep")
    ap.add_argument("--ra", default="ket-qua", help="thư mục ghi bản chữ (.txt) đã đọc ra")
    a = ap.parse_args()
    try:
        khoi, info = doc_van_ban(a.tep)
    except LoiDocTep as e:
        print("LỖI: " + str(e))
        if e.ma == 3:
            if e.trang_thieu:
                print("Việc cần làm: đây là PDF ảnh quét (hoặc có trang ảnh). Máy không đọc chữ trong ảnh; trợ lý AI sẽ đọc từng trang rồi chép lại.")
                C.in_buoc_tiep(C.lenh("chuan_bi_anh_quet.py", a.tep, "--ra", a.ra, "--trang", ",".join(map(str, e.trang_thieu))))
        sys.exit(e.ma)
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    out = ra / (re.sub(r"[\\/:*?\"<>|]", "_", Path(a.tep).stem) + ".doc-ra.txt")
    out.write_text("\n\n".join(b["text"] for b in khoi) + "\n", encoding="utf-8")
    dieu = sum(1 for b in khoi if b["la_tieu_de"])
    print(f"Đọc được {len(khoi)} đoạn ({dieu} đầu mục Điều/Phụ lục) từ {Path(a.tep).name}"
          + (f", {info['so_trang']} trang, có lớp chữ" if "so_trang" in info else ""))
    print("FILE RA:", out)
    print(f"Tệp vừa đọc: {Path(a.tep).resolve()}. Nếu đây là bản mới nhất của hợp đồng thì điền các chỗ <...> bằng tệp tương ứng của bạn.")
    C.in_buoc_tiep(C.lenh("so_sanh_3_ban.py", "--v0", "<bản mình gửi>", "--v1", "<bản khách sửa lần 1>", "--v2", a.tep, "--ra", a.ra),
                   "(so hai bản thì bỏ --v2 và đặt --v1 là tệp thứ hai)")


if __name__ == "__main__":
    main()
