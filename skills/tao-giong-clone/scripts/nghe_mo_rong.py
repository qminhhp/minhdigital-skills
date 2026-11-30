# -*- coding: utf-8 -*-
"""Nghe lại: bắt câu lệch bằng số đo tín hiệu (không cần model) và bằng so chữ nghe được với chữ gốc
(chữ nghe được do bộ nghe chữ của tao_giong.py cung cấp). Chỉ ra từ lệch, từ nghi, đề xuất mục cho bảng sửa từ.
"""
import sys
sys.dont_write_bytecode = True

import difflib
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import tao_giong as L

NGUONG_NHANH = 0.11      # giây mỗi âm tiết, nhanh hơn là nghi nuốt chữ
NGUONG_CHAM = 0.55       # chậm hơn là nghi kéo dài hoặc ngắt giữa chừng
LANG_GIUA = 0.9          # lặng liên tục quá số giây này giữa hai đoạn nói
LECH_NHIP = (0.6, 1.7)   # tỷ lệ so với nhịp trung vị của cả lô
LECH_DB = 6.0
NANG = {"cam", "nhanh", "cham", "lang-giua", "vo-tieng", "lech-nhip"}   # các mã làm câu bị coi là lệch
MA_TEN = {
    "cam": "gần như câm", "nhanh": "đọc quá nhanh, nghi nuốt chữ", "cham": "đọc quá chậm hoặc kéo dài",
    "lang-giua": "lặng giữa câu", "vo-tieng": "vỡ tiếng", "lech-nhip": "nhịp lệch so với các câu khác",
    "to-nho": "to nhỏ lệch so với các câu khác (chỉ lưu ý)",
}


def so_am_tiet(doc):
    return len(re.findall(r"[^\W_]+", doc))


def do_tin_hieu(x, sr, doc):
    """Số đo của một câu. Trả dict: dai, noi_s (từ tiếng đầu đến tiếng cuối), nhip (giây/âm tiết), muc_db, lang_max, vo."""
    khung = max(1, int(sr * 0.01))
    n = len(x) // khung
    kq = dict(dai=round(len(x) / sr, 2), noi_s=0.0, nhip=None, muc_db=None, lang_max=0.0, vo=0.0, ty_le_noi=0.0,
              am_tiet=so_am_tiet(doc))
    if n < 3:
        return kq
    rms = np.sqrt((x[:n * khung].reshape(n, khung) ** 2).mean(axis=1))
    db = 20 * np.log10(rms + 1e-7)
    co = (db > np.percentile(db, 95) - 35) & (db > -60)      # sàn -60 dBFS: tệp gần như im lặng không bị coi là có tiếng
    on = np.where(co)[0]
    if len(on) == 0:
        return kq
    kq["noi_s"] = round((on[-1] - on[0] + 1) * 0.01, 2)
    kq["ty_le_noi"] = round(float(co.sum()) / n, 3)
    if kq["am_tiet"]:
        kq["nhip"] = round(kq["noi_s"] / kq["am_tiet"], 3)
    kq["muc_db"] = round(float(20 * np.log10(np.sqrt((rms[co] ** 2).mean()) + 1e-7)), 1)
    dai, lang_max, lang_tai = 0, 0, 0
    for k, c in enumerate(co[on[0]:on[-1] + 1]):        # chuỗi khung lặng dài nhất nằm giữa hai tiếng
        dai = 0 if c else dai + 1
        if dai > lang_max:
            lang_max, lang_tai = dai, on[0] + k - dai + 1
    kq["lang_max"] = round(lang_max * 0.01, 2)
    kq["lang_tai_s"] = round(lang_tai * 0.01, 2)
    kq["vo"] = round(float((np.abs(x) >= 0.999).mean()), 5)
    return kq


def ket_luan_tin_hieu(do, trung_vi_nhip, trung_vi_db, so_cau):
    """Danh sách (mã, mô tả) cho một câu. trung_vi_*: số của cả lô (None nếu lô quá ít câu)."""
    ds = []
    if do["noi_s"] < 0.3 or do["ty_le_noi"] < 0.2:
        ds.append(("cam", "%s (tiếng nói %.1f giây)" % (MA_TEN["cam"], do["noi_s"])))
        return ds
    if do["nhip"] is not None and do["am_tiet"] >= 2:
        if do["nhip"] < NGUONG_NHANH:
            ds.append(("nhanh", "%s: %.2f giây mỗi âm tiết" % (MA_TEN["nhanh"], do["nhip"])))
        elif do["nhip"] > NGUONG_CHAM:
            ds.append(("cham", "%s: %.2f giây mỗi âm tiết" % (MA_TEN["cham"], do["nhip"])))
        elif trung_vi_nhip and do["am_tiet"] >= 4:
            t = do["nhip"] / trung_vi_nhip
            if t < LECH_NHIP[0] or t > LECH_NHIP[1]:
                ds.append(("lech-nhip", "%s: %.2f giây mỗi âm tiết, trung vị %.2f" % (MA_TEN["lech-nhip"], do["nhip"], trung_vi_nhip)))
    if do["lang_max"] > LANG_GIUA:
        ds.append(("lang-giua", "%s: %.1f giây, bắt đầu ở giây %.1f của câu" % (MA_TEN["lang-giua"], do["lang_max"], do.get("lang_tai_s", 0))))
    if do["vo"] > 0.0005:
        ds.append(("vo-tieng", "%s: %.2f%% mẫu chạm trần" % (MA_TEN["vo-tieng"], do["vo"] * 100)))
    if trung_vi_db is not None and so_cau >= 3 and do["muc_db"] is not None and abs(do["muc_db"] - trung_vi_db) > LECH_DB:
        ds.append(("to-nho", "%s: %+.1f dB" % (MA_TEN["to-nho"], do["muc_db"] - trung_vi_db)))
    return ds


def trung_vi(v):
    v = sorted(x for x in v if x is not None)
    return v[len(v) // 2] if v else None


# ---------------------------------------------------------------- so chữ
def cham(doc, nghe, chuan_hoa=None):
    """Chấm một câu theo hai đường rồi lấy điểm cao hơn (cùng thước đo với tao_giong.py):
    (a) chữ máy nghe so thẳng với chữ máy đã đọc (`doc`);
    (b) chữ máy nghe được đưa về cùng dạng với chữ đọc bằng chính bảng sửa từ và quy tắc đọc (`chuan_hoa`),
        để "KP215", "3,5kg", "14h30" máy nghe ghi bằng chữ số hay viết tắt không bị tính là đọc sai.
    Trả (điểm, khớp_theo, chữ_dùng_để_so, điểm_so_thẳng_chữ_đọc); khớp_theo là "chu-doc" hoặc "chu-viet-goc"."""
    d1 = L.diem_khop(doc, nghe, [])
    if chuan_hoa is None:
        return d1, "chu-doc", nghe, d1
    nc = chuan_hoa(nghe)
    d2 = L.diem_khop(doc, nc, [])
    if d2 > d1:
        return d2, "chu-viet-goc", nc, d1
    return d1, "chu-doc", nghe, d1


def so_chu(doc, nghe, chuan_hoa=None):
    """Điểm khớp (đã chấm hai đường, xem cham), nơi khớp theo, danh sách chỗ lệch theo từ, điểm so thẳng chữ đọc."""
    diem, khop_theo, nghe_so, diem_doc = cham(doc, nghe, chuan_hoa)
    nghe = nghe_so
    a, b = L.tu_chuan(doc), L.tu_chuan(nghe)
    ra = re.findall(r"[^\W_]+", doc)
    rb = re.findall(r"[^\W_]+", nghe)
    hien_a = ra if len(ra) == len(a) else a
    hien_b = rb if len(rb) == len(b) else b
    lech = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        loai = {"delete": "thiếu", "insert": "thừa", "replace": "đổi"}[tag]
        lech.append(dict(loai=loai, goc=" ".join(hien_a[i1:i2]), nghe=" ".join(hien_b[j1:j2]), vi_tri=i1 + 1))
    return diem, khop_theo, lech, diem_doc


_VAN = re.compile(r"^(ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|[bcdghklmnpqrstvx])?[aeiouy]{1,3}(c|ch|m|n|ng|nh|p|t)?$")


def _bo_dau(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def tu_nghi(cau):
    """Từ trong câu viết mà máy hay đọc sai: số, viết tắt chữ hoa, từ nước ngoài, tên riêng giữa câu."""
    kq = []
    toks = re.findall(r"\S+", cau)
    for k, t in enumerate(toks):
        w = t.strip(".,;:!?()[]\"“”'‘’")
        if not w:
            continue
        chu = re.sub(r"[^A-Za-zÀ-ỹ]", "", w)
        if re.search(r"\d", w):
            kq.append((w, "số"))
        elif len(chu) >= 2 and chu.isupper():
            kq.append((w, "viết tắt"))
        elif re.search(r"[fjwzFJWZ]", w) or "-" in w and chu:
            kq.append((w, "từ nước ngoài"))
        elif w.isascii() and len(w) >= 4 and w.isalpha() and not _VAN.match(_bo_dau(w)):
            kq.append((w, "từ nước ngoài"))
        elif k > 0 and w[:1].isupper() and not re.search(r"[.!?]$", toks[k - 1]):
            kq.append((w, "tên riêng"))
    return kq


def ten_chu_cai(w):
    from chu_mo_rong import CHU_CAI
    return " ".join(CHU_CAI[c].replace("-", " ") for c in w.upper() if c in CHU_CAI)
