#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3: gợi ý viết lại tiêu đề trang và bảng theo dõi 4 tuần.

Máy làm: chọn trang đáng viết lại theo số liệu, lấy tiêu đề hiện tại, kiểm độ dài và việc có từ khoá, lập và cập nhật bảng theo dõi.
Trợ lý AI làm: viết tiêu đề mới (máy KHÔNG tự viết câu chữ).

  python tieu_de.py chon <thư mục lần kéo hoặc thư mục site> --ra de-xuat
  python tieu_de.py lay-tieu-de de-xuat/de-xuat-tieu-de.csv
  python tieu_de.py kiem de-xuat/de-xuat-tieu-de.csv
  python tieu_de.py bat-dau theo-doi-tieu-de.csv --tu de-xuat/de-xuat-tieu-de.csv --ngay-doi 2026-10-11 --tat-ca
  python tieu_de.py cap-nhat theo-doi-tieu-de.csv --thu-muc-tuan du-lieu/<site>
Mã thoát: 0 đạt; 1 có dòng không đạt hoặc lệnh dừng vì điều kiện chưa đủ; 2 lỗi cách dùng hoặc cột.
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
import html
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import mo_rong_chung as P  # noqa: E402
import phan_tich as L  # noqa: E402
import muc_ctr as M  # noqa: E402
import loi_hua as H  # noqa: E402

COT_DX = ["stt", "trang", "tu_khoa_chinh", "tu_khoa_phu", "cac_truy_van", "vi_tri", "hien_thi", "click", "ctr_pct", "ctr_muc_tieu_pct",
          "them_click_uoc_tinh", "so_ngay_du_lieu", "den_ngay", "tieu_de_cu", "tieu_de_moi", "nguoi_viet", "ghi_chu"]
SO_TUAN = 4
COT_TD = (["trang", "tu_khoa", "tieu_de_cu", "tieu_de_moi", "nguoi_viet", "ngay_doi", "truoc_so_ngay", "truoc_den_ngay",
           "truoc_hien_thi", "truoc_click", "truoc_ctr_pct", "truoc_vi_tri"]
          + [f"t{k}_{c}" for k in range(1, SO_TUAN + 1) for c in ("den_ngay", "hien_thi", "click", "ctr_pct", "vi_tri")]
          + ["so_tuan_co_du_lieu", "ket_luan_ma", "ket_luan", "cap_nhat_luc"])
TUAN_LECH_TOI_DA = 2          # tệp tuần k được nhận nếu ngày kết thúc lệch 0..2 ngày sau mốc (ngày đổi + 7k)
HIEN_THI_TOI_THIEU = 200      # mỗi bên (trước, sau) cần ít nhất chừng này lượt hiển thị mới kết luận
Z_NGUONG = 1.96               # khoảng 95%
VT_DOI_DANG_KE = 1.5          # vị trí đổi hơn chừng này bậc thì CTR đổi có thể do vị trí


def loi(msg, ma=2):
    print("LỖI: " + msg)
    sys.exit(ma)


def lenh(*phan):
    return P.lenh_in(P.python_dang_chay(), SCRIPT_DIR / "tieu_de.py", *phan)


def so_hoac_rong(x, le=2):
    return "" if x in (None, "") else round(float(x), le)


# ------------------------------------------------------------------ chọn trang
def tim_lan_keo(duong_dan):
    p = Path(duong_dan)
    if not p.is_dir():
        loi(f"Không thấy thư mục {p}")
    if (p / "truy-van-trang-90.csv").is_file():
        if P.RE_NGAY.match(p.name):
            return p, P.ngay(p.name), False
        return p, datetime.date.fromtimestamp((p / "truy-van-trang-90.csv").stat().st_mtime), True
    bans = P.tim_ban_chup(p, "90")
    bans = [b for b in bans if (b["thu_muc"] / "truy-van-trang-90.csv").is_file()]
    if not bans:
        loi(f"Không thấy truy-van-trang-90.csv trong {p} (cần cả cặp từ khoá x trang; gsc.py keo tạo ra tệp này).")
    b = bans[-1]
    return b["thu_muc"], b["ngay"], b["theo_gio_sua"]


def chon_trang(rows, hien_thi_min, vi_tri_den, ty_le_ctr, top, muc):
    """Chọn trang vị trí tốt mà CTR thấp. Mỗi dòng được so với CTR kỳ vọng ĐÚNG vị trí trung bình của nó (muc: xem muc_ctr.py), không gộp nhóm."""
    theo_trang, truy_van = {}, {}
    for r in rows:
        truy_van.setdefault(r["page"], []).append((r["impressions"], r["query"]))
        if r["impressions"] < hien_thi_min or r["position"] > vi_tri_den:
            continue
        muc_tieu = M.muc_tieu(r["position"], muc)
        if r["ctr"] >= ty_le_ctr * muc_tieu:
            continue
        gain = r["impressions"] * max(muc_tieu - r["ctr"], 0) / 100.0
        theo_trang.setdefault(r["page"], []).append((gain, r, muc_tieu))
    kq = []
    for page, ds in theo_trang.items():
        ds.sort(key=lambda x: -x[0])
        tong = sum(x[0] for x in ds)
        if tong < 1:
            continue
        g, r, muc_tieu = ds[0]
        tv = sorted(truy_van[page], key=lambda x: (-x[0], x[1]))
        kq.append({"trang": page, "tu_khoa_chinh": r["query"], "tu_khoa_phu": " ; ".join(x[1]["query"] for x in ds[1:3]),
                   "cac_truy_van": " ; ".join(q for _, q in tv[:15]),
                   "vi_tri": round(r["position"], 1), "hien_thi": r["impressions"], "click": r["clicks"], "ctr_pct": round(r["ctr"], 2),
                   "ctr_muc_tieu_pct": round(muc_tieu, 2), "them_click_uoc_tinh": round(tong)})
    kq.sort(key=lambda x: -x["them_click_uoc_tinh"])
    return kq[:top]


def cmd_chon(a):
    try:
        anh_xa = P.phan_tich_anh_xa(a.cot)
        thu_muc, den_ngay, theo_gio = tim_lan_keo(a.thu_muc)
        rows, cb = P.doc_bang(thu_muc / "truy-van-trang-90.csv", "truy-van-trang", anh_xa, a.bo_qua_cot)
    except P.LoiCot as e:
        loi(str(e))
    if not rows:
        loi("truy-van-trang-90.csv rỗng.")
    try:
        cfg_muc, ghi_muc = M.doc_muc(a.muc_ctr)
    except M.LoiMuc as e:
        loi(str(e))
    muc = M.dung_muc(rows, cfg_muc)
    ds = chon_trang(rows, a.hien_thi_toi_thieu, a.vi_tri_den, a.ty_le_ctr, a.top, muc)
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    out = ra / "de-xuat-tieu-de.csv"
    if out.exists() and not a.ghi_de:
        print(f"Đã có {out}: không ghi đè (có thể chứa tiêu đề mới đã viết). Muốn chọn lại từ đầu thì thêm --ghi-de.")
        print("Bước tiếp: " + lenh("kiem", out.resolve()))
        return
    so_ngay = 90
    hang = [dict(x, stt=i, so_ngay_du_lieu=so_ngay, den_ngay=den_ngay.isoformat(), tieu_de_cu="", tieu_de_moi="", nguoi_viet="trợ lý AI",
                 ghi_chu="") for i, x in enumerate(ds, 1)]
    with P.khoa_tep(out):
        P.ghi_csv(out, COT_DX, hang)
    print(f"Lần kéo dùng: {thu_muc} (dữ liệu {so_ngay} ngày, đến {P.dmy(den_ngay)}{', ngày theo giờ sửa tệp' if theo_gio else ''}).")
    ngay_cau = cfg_muc["do_tren_site"]
    print("CTR kỳ vọng theo từng vị trí (trang ở vị trí lẻ so với điểm nội suy giữa hai mốc liền nhau): " +
          " | ".join(f"{k}: {P.so(muc[k]['ctr'], 2)}% ({muc[k]['nguon']})" for k in M.KHOA))
    do = [k for k in M.KHOA[:10] if muc[k]["nguon"] == "đo"]
    chua = [f"{k} ({muc[k]['so_dong']} dòng, {P.so(muc[k]['hien_thi'])} hiển thị)" for k in M.KHOA[:10] if muc[k]["nguon"] != "đo"]
    print("Mốc 'ước lệ' là bảng trong ctr-ky-vong.json (" + ghi_muc + "), để xếp thứ tự, KHÔNG phải số của Google; sửa được. "
          + (f"Vị trí dùng số đo của chính site: {', '.join(do)}. " if do else "Chưa vị trí nào đủ số liệu riêng của site để đo. ")
          + (f"Vị trí dùng mốc ước lệ vì chưa đủ (cần từ {ngay_cau['toi_thieu_dong']} dòng từ khoá x trang và {P.so(ngay_cau['toi_thieu_hien_thi'])} hiển thị ở vị trí đó, hiện có): {'; '.join(chua)}." if chua else ""))
    print(f"Luật chọn: vị trí <= {a.vi_tri_den:g}, hiển thị >= {a.hien_thi_toi_thieu}, CTR dưới {a.ty_le_ctr * 100:.0f}% CTR kỳ vọng của đúng vị trí đó; "
          f"gộp theo trang, xếp theo số click có thể thêm; lấy {a.top} trang đầu.")
    for c in cb:
        print("CẢNH BÁO:", c)
    print("")
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    for c in cb:
        print("CẢNH BÁO DỮ LIỆU: " + c)
    print(f"Máy chọn {len(hang)} trang đáng viết lại tiêu đề (trên {len({r['page'] for r in rows})} trang có dữ liệu 90 ngày đến {P.dmy(den_ngay)}):")
    for x in hang:
        print(f"{x['stt']}) {x['trang']} | từ khoá chính \"{x['tu_khoa_chinh']}\" | vị trí {P.so(x['vi_tri'], 1)}, hiển thị {P.so(x['hien_thi'])}, "
              f"click {P.so(x['click'])}, CTR {P.so(x['ctr_pct'], 2)}% (mục tiêu {P.so(x['ctr_muc_tieu_pct'], 2)}% ở vị trí {P.so(x['vi_tri'], 1)}), thêm khoảng {P.so(x['them_click_uoc_tinh'])} click/90 ngày")
    print("Chưa xác nhận: \"thêm click\" là ước lượng nếu CTR đạt mốc kỳ vọng của đúng vị trí đó (mốc ước lệ hoặc số đo của site), không phải dự báo; máy chưa biết tiêu đề hiện tại của các trang này.")
    print("=== HẾT KHỐI ===")
    if not hang:
        print("Không có trang nào thoả luật chọn. Bước tiếp: báo người dùng; hỏi có muốn nới ngưỡng (--hien-thi-toi-thieu, --ty-le-ctr) không.")
        return
    print(f"Đã ghi: {out}")
    print("Bước tiếp: " + lenh("lay-tieu-de", out.resolve()) + "   (lấy tiêu đề hiện tại; trang nào lấy không được thì VẪN viết tiêu đề mới và chạy kiem, hỏi người dùng tiêu đề cũ ở lượt hỏi cuối; CẤM tự điền tiêu đề cũ giả định)")


# ------------------------------------------------------------------ lấy tiêu đề hiện tại
RE_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


def lay_mot_tieu_de(url, han):
    pr = urllib.parse.urlparse(url)
    if pr.scheme not in ("http", "https"):
        raise ValueError("chỉ nhận địa chỉ http hoặc https")
    req = urllib.request.Request(url, headers={"User-Agent": "phan-tich-search-console/1 (kiem tieu de trang cua chinh ban)", "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=han) as r:
        raw = r.read(600000)
        cs = r.headers.get_content_charset() or "utf-8"
    txt = raw.decode(cs, "replace")
    m = RE_TITLE.search(txt)
    if not m:
        raise ValueError("trang không có thẻ title")
    return re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()[:300]


def cmd_lay_tieu_de(a):
    thay = []
    for x in a.thay_goc or []:
        if "=" not in x:
            loi("--thay-goc phải dạng <đầu địa chỉ cũ>=<đầu địa chỉ mới>")
        thay.append(tuple(x.split("=", 1)))
    f = Path(a.tep)
    if not f.is_file():
        loi(f"Không thấy {f}")
    n_ok, n_loi, ds_loi = 0, 0, []
    with P.khoa_tep(f):
        cot, hang = P.doc_csv_tho(f)
        can = [r for r in hang if not (r.get("tieu_de_cu") or "").strip()][: a.toi_da]
        for r in can:
            url = r["trang"]
            for cu, moi in thay:
                if url.startswith(cu):
                    url = moi + url[len(cu):]
            try:
                r["tieu_de_cu"] = lay_mot_tieu_de(url, a.han)
                n_ok += 1
            except Exception as e:  # noqa: BLE001
                ma = e.code if isinstance(e, urllib.error.HTTPError) else None
                ly = f"HTTP {ma}" if ma else (str(e)[:60] if isinstance(e, ValueError) else type(e).__name__)
                r["ghi_chu"] = (r.get("ghi_chu") or "") + f" [không lấy được tiêu đề cũ: {ly}]"
                n_loi += 1
                ds_loi.append(f"{r['stt']}) {r['trang']}: {ly}")
            time.sleep(a.nghi)
        P.ghi_csv(f, cot, hang)
    con_thieu = sum(1 for r in hang if not (r.get("tieu_de_cu") or "").strip())
    print(f"Lấy tiêu đề hiện tại: được {n_ok}, không được {n_loi}, còn thiếu {con_thieu}/{len(hang)} dòng. (Chỉ đọc thẻ title trong HTML; tiêu đề do JavaScript tạo thì không thấy.)")
    for x in ds_loi:
        print("  KHÔNG LẤY ĐƯỢC " + x)
    if con_thieu:
        print("Bước tiếp: ĐỪNG dừng để hỏi. VẪN viết cột tieu_de_moi cho mọi dòng và chạy: " + lenh("kiem", f.resolve())
              + " (máy sẽ ghi 'chưa kiểm khác tiêu đề cũ' cho dòng thiếu). Sau khi có kết quả kiem, hỏi người dùng tiêu đề hiện tại của các dòng còn thiếu trong cùng một lượt hỏi cuối "
              "(hoặc bảo họ dán vào cột tieu_de_cu). CẤM tự điền tiêu đề cũ giả định hay đoán.")
    else:
        print("Bước tiếp: trợ lý AI viết cột tieu_de_moi cho từng dòng theo luật ở SKILL.md (có từ khoá chính, từ 20 đến 60 ký tự), rồi chạy: " + lenh("kiem", f.resolve()))


# ------------------------------------------------------------------ kiểm tiêu đề mới
def chua_cum(tieu_de, tu_khoa):
    """'cum' nếu cụm từ khoá có liền nhau trong tiêu đề (bỏ dấu, không phân biệt hoa thường), 'roi' nếu đủ từ nhưng khác thứ tự hoặc bị tách, 'thieu' nếu thiếu từ."""
    t, k = P.chuan_ten_cot(tieu_de).split(), P.chuan_ten_cot(tu_khoa).split()
    if not k:
        return "thieu"
    for i in range(len(t) - len(k) + 1):
        if t[i:i + len(k)] == k:
            return "cum"
    return "roi" if all(x in t for x in k) else "thieu"


GHI_CHUA_CO_CU = "chưa kiểm khác tiêu đề cũ (chưa có tiêu đề cũ: chạy lay-tieu-de hoặc hỏi người dùng)"


def thieu_cu(r):
    """Dòng đã có tiêu đề mới nhưng chưa có tiêu đề cũ: không kiểm được 'khác tiêu đề cũ'."""
    return bool((r.get("tieu_de_moi") or "").strip()) and not (r.get("tieu_de_cu") or "").strip()


def danh_gia(hang, thap, cao):
    """Trả list (hàng, trạng thái, mã) mã ∈ dat, dat_luu_y, sua, chua_co. Không đổi dữ liệu."""
    kq = []
    thay = {}
    for r in hang:
        moi = (r.get("tieu_de_moi") or "").strip()
        if moi:
            thay.setdefault(P.chuan_ten_cot(moi), []).append(r.get("stt", "?"))
    for r in hang:
        moi = P.nfc((r.get("tieu_de_moi") or "").strip())
        if not moi:
            kq.append((r, "CHƯA CÓ tiêu đề mới (chờ trợ lý AI viết)", "chua_co"))
            continue
        loi_ = []
        n = len(moi)
        if n > cao:
            loi_.append(f"quá dài ({n} ký tự, tối đa {cao})")
        if n < thap:
            loi_.append(f"quá ngắn ({n} ký tự, tối thiểu {thap})")
        c = chua_cum(moi, r.get("tu_khoa_chinh", ""))
        if c == "thieu":
            loi_.append(f"thiếu từ khoá chính \"{r.get('tu_khoa_chinh', '')}\"")
        cu = (r.get("tieu_de_cu") or "").strip()
        if cu and P.chuan_ten_cot(cu) == P.chuan_ten_cot(moi):
            loi_.append("giống tiêu đề cũ")
        trung = [x for x in thay[P.chuan_ten_cot(moi)] if x != r.get("stt", "?")]
        if trung:
            loi_.append("trùng tiêu đề mới của dòng " + ", ".join(str(x) for x in trung))
        if loi_:
            kq.append((r, "CẦN SỬA: " + "; ".join(loi_), "sua"))
        elif c == "roi":
            kq.append((r, f"ĐẠT, lưu ý: từ khoá \"{r['tu_khoa_chinh']}\" có đủ từ nhưng không liền cụm ({n} ký tự)"
                       + ("; " + GHI_CHUA_CO_CU if not cu else ""), "dat_luu_y"))
        else:
            kq.append((r, f"ĐẠT ({n} ký tự, có đủ cụm từ khoá)" + ("; " + GHI_CHUA_CO_CU if not cu else ""), "dat"))
    return kq


def doc_de_xuat(duong):
    f = Path(duong)
    if not f.is_file():
        loi(f"Không thấy {f}")
    cot, hang = P.doc_csv_tho(f)
    thieu = [c for c in ("stt", "trang", "tu_khoa_chinh", "tieu_de_cu", "tieu_de_moi") if c not in cot]
    if thieu:
        loi(f"{f.name} thiếu cột {', '.join(thieu)} (tệp phải do lệnh chon tạo ra).")
    return cot, hang


def lay_loi_hua(r, ds):
    """Danh sách lời hứa (rỗng nếu chưa có tiêu đề mới) và cụm mới của một dòng đề xuất."""
    moi = (r.get("tieu_de_moi") or "").strip()
    if not moi:
        return {"hua": [], "theo_truy_van": [], "cum_moi": []}
    tv = [x.strip() for x in (r.get("cac_truy_van") or "").split(";")] + [r.get("tu_khoa_chinh", "")] + [x.strip() for x in (r.get("tu_khoa_phu") or "").split(";")]
    return H.tim(moi, r.get("tieu_de_cu") or "", [x for x in tv if x], ds)


def cmd_kiem(a):
    try:
        ds_hua = H.doc_danh_sach(a.loi_hua)
    except H.LoiDanhSach as e:
        loi(str(e))
    _, hang = doc_de_xuat(a.tep)
    kq = danh_gia(hang, a.dai_toi_thieu, a.dai_toi_da)
    dem = {m: sum(1 for x in kq if x[2] == m) for m in ("dat", "dat_luu_y", "sua", "chua_co")}
    xn = tq = 0
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    print(f"Kiểm {len(hang)} tiêu đề mới (độ dài {a.dai_toi_thieu} đến {a.dai_toi_da} ký tự, có từ khoá chính, khác tiêu đề cũ nếu đã có tiêu đề cũ, không trùng nhau):")
    for r, tt, m in kq:
        moi = (r.get("tieu_de_moi") or "").strip()
        print(f"{r['stt']}) {r['trang']}")
        print(f"   cũ: {r.get('tieu_de_cu') or '(chưa có, chưa kiểm khác tiêu đề cũ)'}")
        print(f"   mới: {moi or '(chưa viết)'}  [do {r.get('nguoi_viet') or 'không ghi'} viết]")
        lh = lay_loi_hua(r, ds_hua)
        xn += bool(lh["hua"])
        print(f"   kết quả: {tt}" + (f"; CẦN NGƯỜI DÙNG XÁC NHẬN: tiêu đề hứa {', '.join(chr(39) + x + chr(39) for x in lh['hua'])}, "
                                    "máy không thấy trong tiêu đề cũ hay truy vấn; chỉ dùng nếu trang thật có điều này" if lh["hua"] else ""))
        if lh["theo_truy_van"]:
            tq += 1
            print(f"   lời hứa lấy theo truy vấn: {', '.join(chr(39) + x + chr(39) for x in lh['theo_truy_van'])} (người tìm có gõ, "
                  + ("tiêu đề cũ không có" if (r.get("tieu_de_cu") or "").strip() else "chưa có tiêu đề cũ để so")
                  + "; máy không biết trang có đáp ứng không, người dùng tự xem)")
        if lh["cum_moi"]:
            print(f"   cụm mới (không có trong tiêu đề cũ và truy vấn của trang): {'; '.join(lh['cum_moi'][:6])}")
    khong_kiem = sum(1 for r in hang if thieu_cu(r))
    print(f"TỔNG: {dem['dat'] + dem['dat_luu_y']} đạt, {dem['sua']} cần sửa, {dem['chua_co']} chưa có tiêu đề mới"
          + (f"; {khong_kiem} trang chưa kiểm được 'khác tiêu đề cũ' vì chưa có tiêu đề cũ" if khong_kiem else "")
          + (f"; {xn} tiêu đề CẦN NGƯỜI DÙNG XÁC NHẬN lời hứa" if xn else "")
          + (f"; {tq} tiêu đề có lời hứa lấy theo truy vấn (người dùng tự xem trang có đáp ứng không)" if tq else ""))
    if xn or tq:
        print("Lời hứa chỉ được dò theo danh sách cụm trong loi-hua.json (sửa được), không phải hiểu nội dung trang: danh sách trên có thể thiếu, và cụm báo có thể vô hại.")
    print("Chưa xác nhận: máy chỉ kiểm độ dài và từ khoá; tiêu đề hay hay không, đúng giọng thương hiệu hay không là do người dùng quyết. Google có thể tự đổi tiêu đề hiển thị.")
    print("=== HẾT KHỐI ===")
    if dem["sua"] or dem["chua_co"]:
        print("Bước tiếp: trợ lý AI sửa hoặc viết các dòng chưa đạt (cột tieu_de_moi trong " + str(Path(a.tep).resolve()) + "), rồi chạy lại: " + lenh("kiem", Path(a.tep).resolve()))
        sys.exit(1)
    if khong_kiem:
        print(f"Chú ý: {khong_kiem} trang chưa có tiêu đề cũ nên chưa kiểm được 'khác tiêu đề cũ'. Chạy " + lenh("lay-tieu-de", Path(a.tep).resolve()) + " hoặc hỏi người dùng tiêu đề hiện tại rồi điền cột tieu_de_cu, sau đó kiểm lại.")
    if xn:
        print(f"Chú ý: {xn} tiêu đề có lời hứa (giao hàng, giá, con số...) mà máy không thấy trong tiêu đề cũ hay truy vấn. Chuyển NGUYÊN danh sách các dòng 'CẦN NGƯỜI DÙNG XÁC NHẬN' cho người dùng; "
              "không tự coi là đạt, không tự giữ hay bỏ lời hứa thay họ.")
    if tq:
        print(f"Chú ý: {tq} tiêu đề có lời hứa lấy theo truy vấn người tìm (dòng 'lời hứa lấy theo truy vấn'). Người tìm có gõ không có nghĩa là trang đáp ứng: "
              "chuyển NGUYÊN các dòng này cho người dùng tự xem, không tự coi là trang có điều đó.")
    print("Bước tiếp: đưa bảng trên cho người dùng duyệt. Người dùng tự đổi tiêu đề trên website của họ (máy không sửa website). "
          "Đổi xong, HỎI ngày đã đổi rồi chạy: " + lenh("bat-dau", "theo-doi-tieu-de.csv", "--tu", Path(a.tep).resolve(), "--ngay-doi", "<YYYY-MM-DD người dùng cho biết>", "--tat-ca"))


# ------------------------------------------------------------------ bảng theo dõi
def ket_luan_hang(r, hien_toi_thieu):
    """Trả (mã, câu). Chỉ kết luận khi đủ 4 tuần và đủ hiển thị ở cả hai bên; ngược lại nói rõ chưa đủ dữ liệu."""
    n = int(r.get("so_tuan_co_du_lieu") or 0)
    c0, h0 = int(r["truoc_click"]), int(r["truoc_hien_thi"])
    cs = [int(r[f"t{k}_click"]) for k in range(1, SO_TUAN + 1) if r.get(f"t{k}_den_ngay")]
    hs = [int(r[f"t{k}_hien_thi"]) for k in range(1, SO_TUAN + 1) if r.get(f"t{k}_den_ngay")]
    c1, h1 = sum(cs), sum(hs)
    if n == 0:
        return "chua_du", "chưa đủ dữ liệu: chưa có tệp 7 ngày nào sau ngày đổi"
    ctr0 = 100.0 * c0 / h0 if h0 else 0.0
    ctr1 = 100.0 * c1 / h1 if h1 else 0.0
    if n < SO_TUAN:
        return "chua_du", (f"chưa đủ dữ liệu: mới có {n}/{SO_TUAN} tuần, chưa kết luận "
                           f"(số tạm: CTR trước {P.so(ctr0, 2)}% trên {P.so(h0)} lượt hiển thị, sau {P.so(ctr1, 2)}% trên {P.so(h1)})")
    if h0 < hien_toi_thieu or h1 < hien_toi_thieu:
        return "chua_du", (f"chưa đủ dữ liệu: lượt hiển thị quá ít (trước {P.so(h0)}, sau {P.so(h1)}; mỗi bên cần ít nhất {hien_toi_thieu}) "
                           f"nên không kết luận được; số thô CTR {P.so(ctr0, 2)}% lên {P.so(ctr1, 2)}%")
    p = (c0 + c1) / (h0 + h1)
    se = math.sqrt(p * (1 - p) * (1 / h0 + 1 / h1)) if 0 < p < 1 else 0.0
    z = (c1 / h1 - c0 / h0) / se if se else 0.0
    vt0 = float(r["truoc_vi_tri"] or 0)
    ps = sum(float(r[f"t{k}_vi_tri"] or 0) * int(r[f"t{k}_hien_thi"]) for k in range(1, SO_TUAN + 1) if r.get(f"t{k}_den_ngay"))
    vt1 = ps / h1 if h1 else 0.0
    nhan_vt = f" Vị trí {P.so(vt0, 1)} sang {P.so(vt1, 1)}."
    luu = ""
    if abs(vt1 - vt0) >= VT_DOI_DANG_KE:
        luu = " Vị trí đổi nhiều nên CTR đổi có thể do vị trí, chưa chắc do tiêu đề."
    if abs(z) >= Z_NGUONG:
        ma = "tang" if z > 0 else "giam"
        return ma, (f"CTR {'tăng' if z > 0 else 'giảm'} rõ: {P.so(ctr0, 2)}% sang {P.so(ctr1, 2)}% (z={'+' if z > 0 else ''}{P.so(z, 1)}).{nhan_vt}{luu} "
                    "Chưa loại được yếu tố khác (mùa vụ, Google đổi tiêu đề hiển thị).")
    return "khong_ro", f"chưa thấy khác biệt rõ: CTR {P.so(ctr0, 2)}% sang {P.so(ctr1, 2)}% (z={P.so(z, 1)}).{nhan_vt}{luu}"


def tom_tat_theo_doi(duong):
    """Một dòng chữ tóm bảng theo dõi, dùng trong báo cáo tuần. Bảng không đọc được thì trả None."""
    try:
        _, hang = P.doc_csv_tho(duong)
    except Exception:  # noqa: BLE001
        return None
    if not hang:
        return None
    dem = {}
    for r in hang:
        dem[r.get("ket_luan_ma") or "chua_du"] = dem.get(r.get("ket_luan_ma") or "chua_du", 0) + 1
    tuan = max(int(r.get("so_tuan_co_du_lieu") or 0) for r in hang)
    ten = {"tang": "CTR tăng rõ", "giam": "CTR giảm rõ", "khong_ro": "chưa thấy khác biệt rõ", "chua_du": "chưa đủ dữ liệu"}
    return (f"{len(hang)} trang đã đổi tiêu đề, tuần có dữ liệu nhiều nhất {tuan}/{SO_TUAN}: " +
            ", ".join(f"{dem[k]} {ten[k]}" for k in ("tang", "giam", "khong_ro", "chua_du") if dem.get(k)))


def md_theo_doi(hang, hom):
    md = ["# Bảng theo dõi tiêu đề (4 tuần)", "", f"Cập nhật {P.dmy(hom)}. Số liệu trước tính trên 90 ngày; từng tuần sau tính trên 7 ngày liền sau ngày đổi.", ""]
    for i, r in enumerate(hang, 1):
        md.append(f"## {i}. {r['trang']}")
        md.append("")
        md.append(f"- Từ khoá: {r['tu_khoa']}")
        md.append(f"- Tiêu đề cũ: {r['tieu_de_cu'] or '(chưa ghi)'}")
        md.append(f"- Tiêu đề mới: {r['tieu_de_moi']} (do {r['nguoi_viet']} viết), đổi ngày {P.dmy(P.ngay(r['ngay_doi']))}")
        md.append("")
        md += ["| Kỳ | Đến ngày | Hiển thị | Click | CTR % | Vị trí |", "|---|---|---|---|---|---|",
               f"| Trước ({r['truoc_so_ngay']} ngày) | {P.dmy(P.ngay(r['truoc_den_ngay']))} | {r['truoc_hien_thi']} | {r['truoc_click']} | {r['truoc_ctr_pct']} | {r['truoc_vi_tri']} |"]
        for k in range(1, SO_TUAN + 1):
            if r.get(f"t{k}_den_ngay"):
                md.append(f"| Tuần {k} | {P.dmy(P.ngay(r[f't{k}_den_ngay']))} | {r[f't{k}_hien_thi']} | {r[f't{k}_click']} | {r[f't{k}_ctr_pct']} | {r[f't{k}_vi_tri']} |")
            else:
                md.append(f"| Tuần {k} | chưa có tệp | | | | |")
        md += ["", f"**Kết luận:** {r['ket_luan']}", ""]
    return "\n".join(md) + "\n"


def ghi_bang_theo_doi(f, hang, hom):
    P.ghi_csv(f, COT_TD, hang)
    P.ghi_nguyen_tu(f.with_suffix(".md"), md_theo_doi(hang, hom))


def cmd_bat_dau(a):
    hom = P.hom_nay(a.hom_nay)
    if bool(a.tat_ca) == bool(a.trang):
        loi("Chọn đúng một trong hai: --tat-ca (mọi dòng trong đề xuất đã đổi) hoặc --trang <địa chỉ> (lặp lại cho từng trang đã đổi). "
            "Hỏi người dùng trang nào đã thật sự đổi tiêu đề; không đoán.")
    try:
        ngay_doi = P.ngay(a.ngay_doi)
    except ValueError:
        loi("--ngay-doi phải dạng YYYY-MM-DD (ngày người dùng đã đổi tiêu đề thật).")
    if ngay_doi > hom:
        loi(f"Ngày đổi {P.dmy(ngay_doi)} nằm sau ngày hôm nay {P.dmy(hom)}. Chỉ bắt đầu theo dõi sau khi đã đổi tiêu đề thật.")
    _, dx = doc_de_xuat(a.tu)
    if a.trang:
        co = {r["trang"] for r in dx}
        la = [t for t in a.trang if t not in co]
        if la:
            loi("Trang không có trong đề xuất: " + ", ".join(la))
        chon = [r for r in dx if r["trang"] in set(a.trang)]
    else:
        chon = dx
    kq = danh_gia(chon, a.dai_toi_thieu, a.dai_toi_da)
    xau = [(r, tt) for r, tt, m in kq if m in ("sua", "chua_co")]
    if xau:
        print("DỪNG: còn dòng chưa đạt, không bắt đầu theo dõi tiêu đề chưa kiểm:")
        for r, tt in xau:
            print(f"  {r['stt']}) {r['trang']}: {tt}")
        print("Bước tiếp: trợ lý AI sửa các dòng trên trong " + str(Path(a.tu).resolve()) + ", chạy " + lenh("kiem", Path(a.tu).resolve()) + " cho đạt, rồi chạy lại lệnh bat-dau.")
        sys.exit(1)
    muon = [r for r in chon if P.ngay(r["den_ngay"]) >= ngay_doi]
    if muon:
        print("DỪNG: số liệu 'trước' của các dòng này kết thúc sau ngày đổi, đã lẫn số liệu sau khi đổi:")
        for r in muon:
            print(f"  {r['stt']}) {r['trang']}: số liệu đến {P.dmy(P.ngay(r['den_ngay']))}, ngày đổi {P.dmy(ngay_doi)}")
        print("Bước tiếp: hỏi lại người dùng ngày đổi thật; hoặc chọn lại trang bằng lần kéo kết thúc trước ngày đổi (lệnh chon với --ghi-de).")
        sys.exit(1)
    f = Path(a.bang)
    them = 0
    with P.khoa_tep(f):
        if f.is_file():
            cot, cu = P.doc_csv_tho(f)
            thieu = [c for c in ("trang", "tu_khoa", "ngay_doi") if c not in cot]
            if thieu:
                loi(f"{f.name} không phải bảng theo dõi do máy tạo (thiếu cột {', '.join(thieu)}).")
        else:
            cu = []
        co = {(r["trang"], r["tu_khoa"], r["ngay_doi"]) for r in cu}
        for r in chon:
            k = (r["trang"], r["tu_khoa_chinh"], ngay_doi.isoformat())
            if k in co:
                continue
            d = {c: "" for c in COT_TD}
            d.update(trang=r["trang"], tu_khoa=r["tu_khoa_chinh"], tieu_de_cu=r.get("tieu_de_cu", ""), tieu_de_moi=r["tieu_de_moi"].strip(),
                     nguoi_viet=r.get("nguoi_viet") or "không ghi", ngay_doi=ngay_doi.isoformat(), truoc_so_ngay=r.get("so_ngay_du_lieu", "90"),
                     truoc_den_ngay=r["den_ngay"], truoc_hien_thi=r["hien_thi"], truoc_click=r["click"], truoc_ctr_pct=r["ctr_pct"], truoc_vi_tri=r["vi_tri"],
                     so_tuan_co_du_lieu=0, ket_luan_ma="chua_du", cap_nhat_luc=datetime.datetime.now().isoformat(timespec="seconds"))
            d["ket_luan"] = ket_luan_hang(d, HIEN_THI_TOI_THIEU)[1]
            cu.append(d)
            them += 1
        ghi_bang_theo_doi(f, cu, hom)
    print(f"Bảng theo dõi {f.resolve()}: thêm {them} dòng (đã có sẵn {len(cu) - them}). Ngày đổi {P.dmy(ngay_doi)}; tuần 1 đến tuần {SO_TUAN} kết thúc "
          + ", ".join(P.dmy(ngay_doi + datetime.timedelta(days=7 * k)) for k in range(1, SO_TUAN + 1)) + ".")
    print("Bước tiếp: mỗi tuần, kéo dữ liệu 7 ngày về thư mục <thư mục site>/7-ngay/<ngày kết thúc YYYY-MM-DD> (gsc.py keo --ngay 7 --ra <thư mục đó>, hoặc để báo cáo tuần tự kéo khi đã đặt keo_truoc), rồi chạy: "
          + lenh("cap-nhat", f.resolve(), "--thu-muc-tuan", "<thư mục site>"))


def ban_chup_tuan(thu_muc):
    p = Path(thu_muc)
    if not p.is_dir():
        loi(f"Không thấy thư mục {p}")
    bans = P.tim_ban_chup(p, "7")
    if bans:
        return bans
    kq = []
    for c in sorted(p.iterdir()):
        if c.is_dir() and P.RE_NGAY.match(c.name) and (c / "truy-van-trang-90.csv").is_file():
            kq.append({"ngay": P.ngay(c.name), "thu_muc": c, "theo_gio_sua": False})
    return kq


def chon_tuan(bans, ngay_doi, k):
    moc = ngay_doi + datetime.timedelta(days=7 * k)
    ung = [b for b in bans if 0 <= (b["ngay"] - moc).days <= TUAN_LECH_TOI_DA]
    return min(ung, key=lambda b: (b["ngay"] - moc).days) if ung else None


def cmd_cap_nhat(a):
    hom = P.hom_nay(a.hom_nay)
    f = Path(a.bang)
    if not f.is_file():
        loi(f"Không thấy {f}. Tạo bảng bằng lệnh bat-dau trước.")
    try:
        anh_xa = P.phan_tich_anh_xa(a.cot)
    except P.LoiCot as e:
        loi(str(e))
    bans = ban_chup_tuan(a.thu_muc_tuan)
    if not bans:
        print(f"Chưa thấy lần kéo 7 ngày nào trong {a.thu_muc_tuan} (cần thư mục 7-ngay/<ngày kết thúc>/truy-van-trang-90.csv). Bảng chưa được cập nhật.")
    cache = {}
    cb_tong = []

    def doc_tuan(b):
        key = str(b["thu_muc"])
        if key not in cache:
            rows, cb = P.doc_bang(b["thu_muc"] / "truy-van-trang-90.csv", "truy-van-trang", anh_xa, a.bo_qua_cot)
            cache[key] = {(r["query"].lower(), r["page"]): r for r in rows}
            cb_tong.extend(cb)
        return cache[key]
    try:
        with P.khoa_tep(f):
            cot, hang = P.doc_csv_tho(f)
            for c in COT_TD:
                if c not in cot:
                    loi(f"{f.name} không phải bảng theo dõi do máy tạo (thiếu cột {c}).")
            for r in hang:
                nd = P.ngay(r["ngay_doi"])
                dem = 0
                for k in range(1, SO_TUAN + 1):
                    b = chon_tuan(bans, nd, k)
                    if b is None:
                        for c in ("den_ngay", "hien_thi", "click", "ctr_pct", "vi_tri"):
                            r[f"t{k}_{c}"] = ""
                        continue
                    x = doc_tuan(b).get((r["tu_khoa"].lower(), r["trang"]))
                    r[f"t{k}_den_ngay"] = b["ngay"].isoformat()
                    r[f"t{k}_hien_thi"] = x["impressions"] if x else 0
                    r[f"t{k}_click"] = x["clicks"] if x else 0
                    r[f"t{k}_ctr_pct"] = round(x["ctr"], 2) if x else 0
                    r[f"t{k}_vi_tri"] = round(x["position"], 1) if x else ""
                    dem += 1
                r["so_tuan_co_du_lieu"] = dem
                r["ket_luan_ma"], r["ket_luan"] = ket_luan_hang(r, a.toi_thieu_hien_thi)
                r["cap_nhat_luc"] = datetime.datetime.now().isoformat(timespec="seconds")
            ghi_bang_theo_doi(f, hang, hom)
    except P.LoiCot as e:
        loi(str(e))
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    print(f"Bảng theo dõi tiêu đề: {len(hang)} trang. Số liệu trước tính trên 90 ngày, mỗi tuần sau tính trên 7 ngày.")
    for i, r in enumerate(hang, 1):
        print(f"{i}) {r['trang']} | từ khoá \"{r['tu_khoa']}\" | đổi ngày {P.dmy(P.ngay(r['ngay_doi']))}")
        print(f"   cũ: {r['tieu_de_cu'] or '(chưa ghi)'}")
        print(f"   mới (do {r['nguoi_viet']} viết): {r['tieu_de_moi']}")
        print(f"   trước: hiển thị {r['truoc_hien_thi']}, click {r['truoc_click']}, CTR {P.so(float(r['truoc_ctr_pct']), 2)}%, vị trí {P.so(float(r['truoc_vi_tri']), 1)}")
        for k in range(1, SO_TUAN + 1):
            if r[f"t{k}_den_ngay"]:
                print(f"   tuần {k} (đến {P.dmy(P.ngay(r[f't{k}_den_ngay']))}): hiển thị {r[f't{k}_hien_thi']}, click {r[f't{k}_click']}, CTR {P.so(float(r[f't{k}_ctr_pct']), 2)}%, vị trí {P.so(float(r[f't{k}_vi_tri']), 1) if r[f't{k}_vi_tri'] != '' else '-'}")
            else:
                print(f"   tuần {k}: chưa có tệp 7 ngày")
        print(f"   KẾT LUẬN: {r['ket_luan']}")
    for c in cb_tong:
        print("Chú ý:", c)
    print("Chưa xác nhận: kết luận chỉ là so CTR trước và sau trên số liệu Search Console, không chứng minh nguyên nhân (mùa vụ, đối thủ, Google đổi tiêu đề hiển thị đều có thể làm CTR đổi).")
    print("=== HẾT KHỐI ===")
    print(f"Đã ghi: {f.resolve()} và {f.resolve().with_suffix('.md')}")
    chua = [r for r in hang if r["ket_luan_ma"] == "chua_du"]
    if chua:
        print("Bước tiếp: còn " + str(len(chua)) + " trang chưa đủ dữ liệu; sau khi kéo thêm tuần mới vào thư mục 7-ngay, chạy lại đúng lệnh cap-nhat này (máy chỉ tính phần còn thiếu).")
    else:
        print("Bước tiếp: đưa kết luận cho người dùng và hỏi họ có muốn viết lại tiêu đề các trang khác không (lệnh chon).")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gợi ý viết lại tiêu đề và bảng theo dõi 4 tuần")
    sp = ap.add_subparsers(dest="lenh", required=True)

    p = sp.add_parser("chon", help="chọn trang đáng viết lại tiêu đề theo số liệu")
    p.add_argument("thu_muc", help="thư mục một lần kéo (có truy-van-trang-90.csv) hoặc thư mục của site")
    p.add_argument("--ra", default="de-xuat")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--hien-thi-toi-thieu", type=int, default=100)
    p.add_argument("--vi-tri-den", type=float, default=10.49)
    p.add_argument("--ty-le-ctr", type=float, default=0.6, help="chọn khi CTR dưới tỉ lệ này của CTR kỳ vọng của đúng vị trí đó")
    p.add_argument("--muc-ctr", help="tệp JSON mốc CTR theo vị trí (mặc định ctr-ky-vong.json trong thư mục skill)")
    p.add_argument("--cot", action="append")
    p.add_argument("--bo-qua-cot", action="append", default=[])
    p.add_argument("--ghi-de", action="store_true")
    p.set_defaults(ham=cmd_chon)

    p = sp.add_parser("lay-tieu-de", help="đọc thẻ title hiện tại của các trang đã chọn")
    p.add_argument("tep")
    p.add_argument("--thay-goc", action="append", help="<đầu địa chỉ>=<đầu địa chỉ khác> (dùng khi thử trên máy chủ giả)")
    p.add_argument("--han", type=int, default=15)
    p.add_argument("--nghi", type=float, default=1.0, help="giây nghỉ giữa hai lần tải")
    p.add_argument("--toi-da", type=int, default=50)
    p.set_defaults(ham=cmd_lay_tieu_de)

    p = sp.add_parser("kiem", help="kiểm độ dài, từ khoá và dò lời hứa của tiêu đề mới")
    p.add_argument("tep")
    p.add_argument("--dai-toi-thieu", type=int, default=20)
    p.add_argument("--dai-toi-da", type=int, default=60)
    p.add_argument("--loi-hua", help="tệp JSON danh sách cụm lời hứa (mặc định loi-hua.json trong thư mục skill)")
    p.set_defaults(ham=cmd_kiem)

    p = sp.add_parser("bat-dau", help="đưa các trang đã đổi tiêu đề vào bảng theo dõi")
    p.add_argument("bang", help="tệp bảng theo dõi (tạo mới nếu chưa có)")
    p.add_argument("--tu", required=True, help="tệp đề xuất (de-xuat-tieu-de.csv)")
    p.add_argument("--ngay-doi", required=True, help="YYYY-MM-DD, ngày người dùng đã đổi tiêu đề thật")
    p.add_argument("--tat-ca", action="store_true")
    p.add_argument("--trang", action="append")
    p.add_argument("--hom-nay")
    p.add_argument("--dai-toi-thieu", type=int, default=20)
    p.add_argument("--dai-toi-da", type=int, default=60)
    p.set_defaults(ham=cmd_bat_dau)

    p = sp.add_parser("cap-nhat", help="cập nhật bảng theo dõi bằng các lần kéo 7 ngày mới")
    p.add_argument("bang")
    p.add_argument("--thu-muc-tuan", required=True, help="thư mục của site (có 7-ngay/<ngày>/) hoặc chính thư mục 7-ngay")
    p.add_argument("--toi-thieu-hien-thi", type=int, default=HIEN_THI_TOI_THIEU)
    p.add_argument("--cot", action="append")
    p.add_argument("--bo-qua-cot", action="append", default=[])
    p.add_argument("--hom-nay")
    p.set_defaults(ham=cmd_cap_nhat)

    a = ap.parse_args(argv)
    a.ham(a)


if __name__ == "__main__":
    main()
