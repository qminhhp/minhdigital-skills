# -*- coding: utf-8 -*-
"""Phép tính chung của báo cáo tuần và so hai kỳ: tổng một kỳ, so hai kỳ theo trang, tóm một site từ lần kéo mới nhất. Chỉ dùng thư viện chuẩn."""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import datetime
from pathlib import Path

import mo_rong_chung as P
import phan_tich as L   # phần phân tích một site: gop_tu_khoa, do_ctr_cua_web, tim_co_hoi, tim_trang_tut dùng nguyên

MUC_DOI_LON_CLICK = 10      # trang đổi từ chừng này click trở lên mới coi là thay đổi lớn
MUC_DOI_LON_PCT = 30.0      # và đổi từ chừng này phần trăm trở lên
KY_NGAY = 28
CUA_SO_NGAY = 28            # chỉ báo khoảng trống trong chừng này ngày tính lùi từ lần kéo mới nhất của cả cấu hình (khoảng 5 tuần liền nhau)
KHOANG_TRONG_NGAY = 10      # hai lần kéo liên tiếp cách nhau quá chừng này ngày thì coi là mất ít nhất một tuần
DUNG_SAI_NGAY = 3           # hai lần kéo lệch nhau không quá chừng này ngày thì coi là cùng một tuần


def gop_ngay(ds):
    """Sắp xếp và bỏ ngày nằm sát ngày trước đó (cùng một tuần)."""
    ra = []
    for d in sorted(ds):
        if not ra or (d - ra[-1]).days > DUNG_SAI_NGAY:
            ra.append(d)
    return ra


def co_gan(d, ds):
    return any(abs((d - x).days) <= DUNG_SAI_NGAY for x in ds)


def lan_keo_thieu(ngay_keo, tham_chieu, tu_ngay):
    """Các ngày kết thúc tuần (từ tu_ngay trở đi) mà site không có lần kéo. Hai luật:
    1) hai lần kéo liên tiếp của site cách nhau quá KHOANG_TRONG_NGAY ngày: mỗi bước 7 ngày ở giữa là một tuần mất;
    2) tham_chieu (ngày kéo mà nhiều site khác có) không có lần kéo nào của site này trong vòng DUNG_SAI_NGAY ngày
       (chỉ xét sau lần kéo đầu tiên của site, để site mới thêm vào không bị đòi dữ liệu cũ)."""
    ngay_keo = sorted(ngay_keo or [])
    if not ngay_keo:
        return []
    ra = [d for d in (tham_chieu or []) if d >= tu_ngay and d > ngay_keo[0] and not co_gan(d, ngay_keo)]
    for a, b in zip(ngay_keo, ngay_keo[1:]):
        if (b - a).days > KHOANG_TRONG_NGAY:
            d = a + datetime.timedelta(days=7)
            while (b - d).days > DUNG_SAI_NGAY:
                if d >= tu_ngay and not co_gan(d, ra):
                    ra.append(d)
                d += datetime.timedelta(days=7)
    return gop_ngay(ra)


def ghi_thieu_lan_keo(cac):
    """cac: list dict có 'ten' và 'ngay_keo' (mọi ngày kéo của site). Đặt cho mỗi dict 'lan_keo_thieu' (list ngày) và trả
    {tên site: [câu 'không có lần kéo tuần kết thúc ...']}. Một ngày kéo được coi là 'tuần phải có' khi có ít nhất một nửa số site khác (làm tròn lên) có lần kéo ở ngày đó."""
    ds = [c for c in cac if c.get("ngay_keo") and not c.get("loi")]
    moc = max((max(c["ngay_keo"]) for c in ds), default=None)
    tu = moc - datetime.timedelta(days=CUA_SO_NGAY) if moc else None
    for c in cac:
        c["lan_keo_thieu"] = []
        if c not in ds:
            continue
        khac = [x["ngay_keo"] for x in ds if x is not c]
        can_it = (len(khac) + 1) // 2
        ung_vien = gop_ngay(d for v in khac for d in v if d >= tu)
        tc = [d for d in ung_vien if sum(1 for v in khac if co_gan(d, v)) >= can_it]
        c["lan_keo_thieu"] = lan_keo_thieu(c["ngay_keo"], tc, tu)
    return {c["ten"]: [cau_thieu_lan_keo(c["ten"], d) for d in c["lan_keo_thieu"]] for c in cac}


def cau_thieu_lan_keo(ten, d):
    return f"{ten} không có lần kéo tuần kết thúc {P.dmy(d)}"


def tong(rows):
    c = sum(r["clicks"] for r in rows)
    h = sum(r["impressions"] for r in rows)
    vt = sum(r["position"] * r["impressions"] for r in rows) / h if h else 0.0
    return {"click": c, "hien_thi": h, "ctr": 100.0 * c / h if h else 0.0, "vi_tri": vt, "so_dong": len(rows)}


def so_trang(nay, truoc):
    """So từng trang giữa hai kỳ. Trả list dict: trang, click_nay, click_truoc, doi, doi_pct (None nếu kỳ trước 0), vi_tri_nay, vi_tri_truoc, loai (moi/mat/'')."""
    a = {r["page"]: r for r in nay}
    b = {r["page"]: r for r in truoc}
    kq = []
    for t in set(a) | set(b):
        x, y = a.get(t), b.get(t)
        cn, ct = (x["clicks"] if x else 0), (y["clicks"] if y else 0)
        kq.append({"trang": t, "click_nay": cn, "click_truoc": ct, "doi": cn - ct,
                   "doi_pct": (100.0 * (cn - ct) / ct) if ct else None,
                   "vi_tri_nay": x["position"] if x else None, "vi_tri_truoc": y["position"] if y else None,
                   "loai": "mới" if (x and not y) else ("mất" if (y and not x) else "")})
    return kq


def thay_doi_lon(ds, muc_click=MUC_DOI_LON_CLICK, muc_pct=MUC_DOI_LON_PCT):
    """Chọn trang đổi lớn: |đổi click| >= muc_click và (đổi >= muc_pct % hoặc trang mới/mất). Trả (tăng, giảm), mỗi list xếp theo mức đổi."""
    lon = [d for d in ds if abs(d["doi"]) >= muc_click and (d["doi_pct"] is None or abs(d["doi_pct"]) >= muc_pct)]
    return (sorted([d for d in lon if d["doi"] > 0], key=lambda d: -d["doi"]),
            sorted([d for d in lon if d["doi"] < 0], key=lambda d: d["doi"]))


def duong_ngan(url, n=40):
    d = url.replace("https://", "").replace("http://", "")
    d = d.split("/", 1)[1] if "/" in d else ""
    d = "/" + d
    return d if len(d) <= n else d[:n - 1] + "…"


def doc_ky(ban, ten, kieu, anh_xa, bo_qua_cot, canh_bao):
    """Đọc một tệp của lần kéo. Không có tệp thì trả None (không phải lỗi: người gọi nói rõ là thiếu)."""
    p = ban["thu_muc"] / ten
    if not p.is_file():
        return None
    rows, cb = P.doc_bang(p, kieu, anh_xa, bo_qua_cot)
    canh_bao.extend(cb)
    return rows


def khoang_28(d):
    """Hai kỳ 28 ngày của một lần kéo kết thúc ngày d: (kỳ này từ, đến, kỳ trước từ, đến)."""
    k = datetime.timedelta(days=KY_NGAY)
    return d - k + datetime.timedelta(days=1), d, d - 2 * k + datetime.timedelta(days=1), d - k


def tom_7_ngay(goc, anh_xa, bo_qua_cot, canh_bao):
    """So 7 ngày với 7 ngày liền trước, CHỈ khi có đúng hai lần kéo 7 ngày cách nhau đúng 7 ngày (hai tuần liền nhau).
    Số tính bằng tổng các dòng từ khoá x trang nên thấp hơn tổng thật (Search Console giấu từ khoá hiếm); hai tuần cùng thiếu kiểu đó, tỉ lệ đổi vẫn so được.
    Không đủ điều kiện thì trả None, không đoán."""
    bans = [b for b in P.tim_ban_chup(goc, "7") if (b["thu_muc"] / "truy-van-trang-90.csv").is_file() and not b["theo_gio_sua"]]
    if len(bans) < 2:
        return None
    moi = bans[-1]
    cu = next((b for b in bans if (moi["ngay"] - b["ngay"]).days == 7), None)
    if cu is None:
        return None
    nay = doc_ky(moi, "truy-van-trang-90.csv", "truy-van-trang", anh_xa, bo_qua_cot, canh_bao)
    truoc = doc_ky(cu, "truy-van-trang-90.csv", "truy-van-trang", anh_xa, bo_qua_cot, canh_bao)
    if not nay or not truoc:
        return None
    tn, tt = tong(nay), tong(truoc)
    if not (tn["click"] + tn["hien_thi"]) or not (tt["click"] + tt["hien_thi"]):
        return None
    return {"den_ngay": moi["ngay"], "den_ngay_truoc": cu["ngay"], "nay": tn, "truoc": tt}


def tom_site(goc, anh_xa=None, bo_qua_cot=(), toi_da_xu_huong=5):
    """Tóm một site từ các lần kéo '90'. Trả dict. Thiếu thứ gì thì ghi vào 'thieu', không bỏ lặng lẽ.
    Ném LoiCot nếu tệp có cột lạ."""
    bans = P.tim_ban_chup(goc, "90")
    kq = {"goc": str(goc), "co_du_lieu": bool(bans), "thieu": [], "canh_bao": [], "xu_huong": []}
    if not bans:
        return kq
    ban = bans[-1]
    kq["ban"] = ban
    kq["so_lan_keo"] = len(bans)
    kq["ngay_keo"] = [] if ban["theo_gio_sua"] else [b["ngay"] for b in bans]
    nay = doc_ky(ban, "trang-ky-nay.csv", "trang", anh_xa, bo_qua_cot, kq["canh_bao"])
    truoc = doc_ky(ban, "trang-ky-truoc.csv", "trang", anh_xa, bo_qua_cot, kq["canh_bao"])
    for nhan, d in (("kỳ này (trang-ky-nay.csv)", nay), ("kỳ trước (trang-ky-truoc.csv)", truoc)):
        if d is None:
            kq["thieu"].append(nhan + ": không có tệp")
        elif not d:
            kq["thieu"].append(nhan + ": tệp rỗng")
        elif sum(r["impressions"] + r["clicks"] for r in d) == 0:
            kq["thieu"].append(nhan + ": toàn số 0")
    if kq["thieu"]:
        if nay is not None and not (sum(r["impressions"] + r["clicks"] for r in nay) if nay else 0):
            nay = None
        if truoc is not None and not (sum(r["impressions"] + r["clicks"] for r in truoc) if truoc else 0):
            truoc = None
    kq["nay"], kq["truoc"] = nay, truoc
    if nay and truoc:
        kq["t_nay"], kq["t_truoc"] = tong(nay), tong(truoc)
        kq["doi_trang"] = so_trang(nay, truoc)
        kq["tang"], kq["giam"] = thay_doi_lon(kq["doi_trang"])
    elif nay:
        kq["t_nay"] = tong(nay)
    # xu hướng: click 28 ngày ở các lần kéo gần nhất
    for b in bans[-toi_da_xu_huong:]:
        try:
            r = doc_ky(b, "trang-ky-nay.csv", "trang", anh_xa, bo_qua_cot, [])
        except P.LoiCot:
            r = None
        if r:
            kq["xu_huong"].append((b["ngay"], tong(r)["click"]))
    try:
        kq["bay_ngay"] = tom_7_ngay(goc, anh_xa, bo_qua_cot, kq["canh_bao"])
    except P.LoiCot:
        kq["bay_ngay"] = None
    # cơ hội nhanh (cần từ khoá x trang)
    tvt = doc_ky(ban, "truy-van-trang-90.csv", "truy-van-trang", anh_xa, bo_qua_cot, kq["canh_bao"])
    if tvt:
        tk = L.gop_tu_khoa(tvt)
        ctr, nguon = L.do_ctr_cua_web(tk)
        kq["co_hoi"] = L.tim_co_hoi(tk, ctr["1-3"], 100, 4, 20)
    else:
        kq["thieu"].append("từ khoá x trang (truy-van-trang-90.csv): không tìm cơ hội nhanh được")
    kq["canh_bao"] = list(dict.fromkeys(kq["canh_bao"]))
    return kq
