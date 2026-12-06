# -*- coding: utf-8 -*-
"""Hàm dùng chung cho các script mở rộng của contract-review (so ba bản, báo cáo Word, checklist, đọc PDF và ảnh quét)."""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import datetime
import re
import unicodedata
from pathlib import Path

THU_MUC = Path(__file__).resolve().parent
GOC_SKILL = THU_MUC.parent

MUC = ("Cao", "Trung bình", "Thấp", "Không có điều khoản")
# màu nền ô mức rủi ro trong báo cáo Word (hex không có dấu #)
MAU_MUC = {"Cao": "F4B6B6", "Trung bình": "FFE08A", "Thấp": "BFE3B4", "Không có điều khoản": "D0D5DB"}
MA_MUC = {"cao": "Cao", "trung-binh": "Trung bình", "thap": "Thấp"}


def nfc(s):
    return unicodedata.normalize("NFC", s or "")


def bo_dau(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


_DOI_DAU = {"oá": "óa", "oà": "òa", "oả": "ỏa", "oã": "õa", "oạ": "ọa",
            "oé": "óe", "oè": "òe", "oẻ": "ỏe", "oẽ": "õe", "oẹ": "ọe",
            "uý": "úy", "uỳ": "ùy", "uỷ": "ủy", "uỹ": "ũy", "uỵ": "ụy"}
_RE_DAU = re.compile(r"(?<![qQ])(oá|oà|oả|oã|oạ|oé|oè|oẻ|oẽ|oẹ|uý|uỳ|uỷ|uỹ|uỵ)(?![^\W\d_])")
_RE_DAU_O = re.compile(r"(oá|oà|oả|oã|oạ|oé|oè|oẻ|oẽ|oẹ)(?![^\W\d_])")


def chuan_dau(s):
    """Viết thường và đưa dấu thanh về kiểu hiện đại (hóa, họa, thủy thay cho hoá, hoạ, thuỷ) để so khớp từ khóa không lệch vì cách gõ."""
    s = nfc(s).lower()
    s = _RE_DAU_O.sub(lambda m: _DOI_DAU[m.group(1)], s)
    return _RE_DAU.sub(lambda m: _DOI_DAU[m.group(1)], s)


def ngay_hom_nay():
    return datetime.date.today().strftime("%d/%m/%Y")


def dinh_dang_ngay(s):
    """Nhận 2026-11-05 hoặc 05/11/2026, trả về 05/11/2026. Sai thì ném ValueError."""
    s = (s or "").strip()
    for kieu in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.datetime.strptime(s, kieu).strftime("%d/%m/%Y")
        except ValueError:
            pass
    raise ValueError(f"ngày '{s}' không đúng dạng 05/11/2026 hoặc 2026-11-05")


def lenh(script, *tham_so):
    """Chuỗi lệnh chép dán được: đường dẫn đầy đủ, có nháy kép, dùng đúng trình Python đang chạy."""
    DUOI = (".docx", ".pdf", ".txt", ".json", ".md", ".csv", ".png", ".jpg")

    def q(x):
        return '"' + x + '"' if (x == "" or any(c in x for c in " /\\.:") or any(ord(c) > 127 for c in x)) else x

    out = [q(sys.executable), q(str(THU_MUC / script))]
    truoc = ""
    for a in tham_so:
        s = str(a)
        if s.startswith("--"):
            out.append(s)
        else:
            if truoc == "--ra" or s.lower().endswith(DUOI) or "/" in s or "\\" in s:
                try:
                    s = str(Path(s).resolve())
                except Exception:
                    pass
            out.append(q(s))
        truoc = s
    return " ".join(out)


def cau_tong_quat(kq):
    """Câu đếm số điều: điều có thay đổi và số điều của từng bản; phần đầu và phần chữ ký tính riêng."""
    n = kq["tong_dieu_thay_doi"]
    if kq["che_do"] != "dieu":
        return f"{n} đoạn có thay đổi trên {kq['tong_muc']} đoạn đối chiếu (hợp đồng không đánh số điều nên so theo đoạn)."
    sd = kq["so_dieu"]
    if kq.get("so_ban", 3) == 3:
        ct = f"{n} điều có thay đổi; bản gốc {sd[0]} điều, lần 1 {sd[1]} điều, lần 2 {sd[2]} điều."
    else:
        ct = f"{n} điều có thay đổi; bản 1 {sd[0]} điều, bản 2 {sd[1]} điều."
    kh = kq["phan_khac_thay_doi"]
    return ct + " Phần đầu hợp đồng và phần chữ ký tính riêng: " + ("có thay đổi ở " + "; ".join(kh) if kh else "không đổi") + "."


def in_buoc_tiep(*cac_lenh):
    for i, l in enumerate(cac_lenh):
        print(("BƯỚC TIẾP THEO: " if i == 0 else "                 ") + l)


def tong_van_ban(khoi):
    return "\n".join(b["text"] for b in khoi)


def doc_json(path):
    import json
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def ghi_json(path, obj):
    import json
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
