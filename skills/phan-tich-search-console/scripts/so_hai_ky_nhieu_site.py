#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P2: so hai kỳ cho nhiều site cùng lúc. Mỗi site một dòng tổng và các thay đổi lớn. Site thiếu dữ liệu một kỳ thì nói rõ, không bỏ.

  python so_hai_ky_nhieu_site.py chay cau-hinh.json [--kieu 28-ngay|thang] [--ra so-sanh]

Dùng chung tệp cấu hình với bao_cao_tuan.py (danh sách "cac_site").
  --kieu 28-ngay (mặc định): 28 ngày gần nhất so với 28 ngày liền trước, theo lần kéo mới nhất (trang-ky-nay.csv và trang-ky-truoc.csv).
  --kieu thang: hai tháng nguyên vẹn gần nhất trong theo-thang.csv (tháng cuối chưa đủ ngày thì bỏ).
Mã thoát: 0 khi mọi site đều có dữ liệu để so (thiếu kỳ chỉ là cảnh báo); 1 khi có site lỗi hoặc không có dữ liệu; 2 lỗi cấu hình.
"""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import calendar
import datetime
import json
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import mo_rong_chung as P  # noqa: E402
import gsc_so as S  # noqa: E402

KY = 28


def lenh(*phan):
    return P.lenh_in(P.python_dang_chay(), SCRIPT_DIR / "so_hai_ky_nhieu_site.py", *phan)


def doc_cau_hinh(path):
    p = Path(path)
    if not p.exists():
        print(f"LỖI: Không thấy tệp cấu hình {path}")
        sys.exit(2)
    try:
        cfg = json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        print(f"LỖI: Tệp cấu hình {path} không phải JSON đúng: {e}")
        sys.exit(2)
    if not isinstance(cfg.get("cac_site"), list) or not cfg["cac_site"]:
        print("LỖI: Cấu hình cần \"cac_site\": danh sách site, mỗi site có \"ten\" và \"du_lieu\".")
        sys.exit(2)
    for i, s in enumerate(cfg["cac_site"], 1):
        if not s.get("ten") or not s.get("du_lieu"):
            print(f"LỖI: Site thứ {i} trong cấu hình thiếu \"ten\" hoặc \"du_lieu\".")
            sys.exit(2)
    return cfg, p.resolve().parent


def ngay_cuoi_thang(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return datetime.date(y, m, calendar.monthrange(y, m)[1])


def so_ky_28(goc, anh_xa, bo_qua):
    """Trả dict kết quả cho một site theo kiểu 28 ngày."""
    t = S.tom_site(goc, anh_xa, bo_qua, toi_da_xu_huong=1)
    kq = {"ghi_chu": list(t.get("canh_bao", []))}
    if not t["co_du_lieu"]:
        kq["trang_thai"] = "KHÔNG CÓ DỮ LIỆU"
        kq["ly_do"] = f"không thấy lần kéo dữ liệu nào trong \"{goc}\""
        return kq
    ban = t["ban"]
    d = ban["ngay"]
    kq["ngay_keo"] = t.get("ngay_keo", [])
    kq["den_ngay"] = d
    kq["ky_nay"] = f"{P.dmy(d - datetime.timedelta(days=KY - 1))} đến {P.dmy(d)}"
    kq["ky_truoc"] = f"{P.dmy(d - datetime.timedelta(days=2 * KY - 1))} đến {P.dmy(d - datetime.timedelta(days=KY))}"
    if ban["theo_gio_sua"]:
        kq["ghi_chu"].append("ngày dữ liệu lấy theo giờ sửa tệp, khoảng ngày ghi ở trên chỉ là ước chừng")
    nay, truoc = t.get("nay"), t.get("truoc")
    co_nay, co_truoc = bool(nay), bool(truoc)
    if not co_nay or not co_truoc:
        kq["trang_thai"] = "THIẾU DỮ LIỆU"
        thieu = [x for x in t["thieu"] if x.startswith("kỳ")]
        kq["ly_do"] = "thiếu " + " và ".join(thieu) + ", nên không so được hai kỳ"
        if co_nay:
            kq["t_nay"] = t["t_nay"]
        if co_truoc:
            kq["t_truoc"] = S.tong(truoc)
        return kq
    kq.update(trang_thai="ĐỦ", t_nay=t["t_nay"], t_truoc=t["t_truoc"], tang=t["tang"], giam=t["giam"], doi_trang=t["doi_trang"])
    return kq


def so_ky_thang(goc, anh_xa, bo_qua):
    bans = P.tim_ban_chup(goc, "90")
    kq = {"ghi_chu": []}
    if not bans:
        kq["trang_thai"] = "KHÔNG CÓ DỮ LIỆU"
        kq["ly_do"] = f"không thấy lần kéo dữ liệu nào trong \"{goc}\""
        return kq
    ban = bans[-1]
    kq["ngay_keo"] = [] if ban["theo_gio_sua"] else [x["ngay"] for x in bans]
    kq["den_ngay"] = ban["ngay"]
    p = ban["thu_muc"] / "theo-thang.csv"
    if not p.is_file():
        kq["trang_thai"] = "THIẾU DỮ LIỆU"
        kq["ly_do"] = "thiếu theo-thang.csv trong lần kéo mới nhất, nên không so được hai tháng"
        return kq
    rows, cb = P.doc_bang(p, "thang", anh_xa, bo_qua)
    kq["ghi_chu"] += cb
    rows = sorted(rows, key=lambda r: r["thang"])
    if rows and ngay_cuoi_thang(rows[-1]["thang"]) > ban["ngay"]:
        kq["ghi_chu"].append(f"tháng {rows[-1]['thang']} chưa đủ ngày (dữ liệu đến {P.dmy(ban['ngay'])}) nên bỏ khỏi phép so")
        rows = rows[:-1]
    if len(rows) < 2:
        kq["trang_thai"] = "THIẾU DỮ LIỆU"
        kq["ly_do"] = f"chỉ có {len(rows)} tháng nguyên vẹn, cần hai tháng để so"
        return kq
    nay, truoc = rows[-1], rows[-2]
    kq["ky_nay"], kq["ky_truoc"] = nay["thang"], truoc["thang"]
    kq["t_nay"], kq["t_truoc"] = S.tong([nay]), S.tong([truoc])
    kq["trang_thai"] = "ĐỦ"
    kq["tang"], kq["giam"], kq["doi_trang"] = [], [], []
    kq["ghi_chu"].append("kiểu tháng chỉ có số tổng, không có chi tiết theo trang")
    return kq


CSV_COT = ["site", "trang_thai", "ky_truoc", "ky_nay", "click_truoc", "click_nay", "doi_click_pct", "hien_thi_truoc", "hien_thi_nay",
           "ctr_truoc", "ctr_nay", "vi_tri_truoc", "vi_tri_nay", "so_trang_tang_lon", "so_trang_giam_lon", "ghi_chu"]


def hang_csv(ten, k):
    r = {"site": ten, "trang_thai": k["trang_thai"], "ky_truoc": k.get("ky_truoc", ""), "ky_nay": k.get("ky_nay", ""),
         "ghi_chu": "; ".join(([k["ly_do"]] if k.get("ly_do") else []) + ["THIẾU DỮ LIỆU: " + x for x in k.get("thieu_lan_keo", [])] + k.get("ghi_chu", []))}
    if k.get("t_nay"):
        n = k["t_nay"]
        r.update(click_nay=n["click"], hien_thi_nay=n["hien_thi"], ctr_nay=round(n["ctr"], 2), vi_tri_nay=round(n["vi_tri"], 1))
    if k.get("t_truoc"):
        t = k["t_truoc"]
        r.update(click_truoc=t["click"], hien_thi_truoc=t["hien_thi"], ctr_truoc=round(t["ctr"], 2), vi_tri_truoc=round(t["vi_tri"], 1))
        if k.get("t_nay") and t["click"]:
            r["doi_click_pct"] = round(100.0 * (k["t_nay"]["click"] - t["click"]) / t["click"], 1)
    if k["trang_thai"] == "ĐỦ":
        r["so_trang_tang_lon"], r["so_trang_giam_lon"] = len(k["tang"]), len(k["giam"])
    return r


def cmd_chay(a):
    cfg, base = doc_cau_hinh(a.cau_hinh)
    hom = P.hom_nay(a.hom_nay)
    ra = Path(a.ra) if a.ra else (base / ((cfg.get("ra") or {}).get("thu_muc") or "ket-qua"))
    ra.mkdir(parents=True, exist_ok=True)
    cot_chung, bo_qua_chung = cfg.get("cot") or {}, cfg.get("bo_qua_cot") or []
    kq = []
    for s in cfg["cac_site"]:
        goc = Path(s["du_lieu"])
        goc = goc if goc.is_absolute() else base / goc
        try:
            anh_xa = dict(cot_chung, **(s.get("cot") or {}))
            P.phan_tich_anh_xa([f"{k}={v}" for k, v in anh_xa.items()])
            bq = list(bo_qua_chung) + list(s.get("bo_qua_cot") or [])
            k = so_ky_28(goc, anh_xa, bq) if a.kieu == "28-ngay" else so_ky_thang(goc, anh_xa, bq)
        except P.LoiCot as e:
            k = {"trang_thai": "LỖI CỘT", "ly_do": str(e), "ghi_chu": []}
        except Exception as e:  # noqa: BLE001
            k = {"trang_thai": "LỖI", "ly_do": f"{type(e).__name__}: {P.che_bi_mat(str(e))[:200]}", "ghi_chu": []}
        kq.append((s["ten"], k))
    gap = S.ghi_thieu_lan_keo([{"ten": t, "ngay_keo": k.get("ngay_keo"), "loi": k["trang_thai"] in ("LỖI CỘT", "LỖI")} for t, k in kq])
    for t, k in kq:
        k["thieu_lan_keo"] = gap.get(t, [])

    ten_kieu = "28-ngay" if a.kieu == "28-ngay" else "thang"
    md_p = ra / f"so-hai-ky-{ten_kieu}-{hom.isoformat()}.md"
    csv_p = ra / f"so-hai-ky-{ten_kieu}-{hom.isoformat()}.csv"
    lon_p = ra / f"thay-doi-lon-{ten_kieu}-{hom.isoformat()}.csv"
    P.ghi_csv(csv_p, CSV_COT, [hang_csv(t, k) for t, k in kq])
    lon = []
    for t, k in kq:
        for huong, ds in (("tăng", k.get("tang", [])), ("giảm", k.get("giam", []))):
            for d in ds:
                lon.append({"site": t, "trang": d["trang"], "click_truoc": d["click_truoc"], "click_nay": d["click_nay"], "doi": d["doi"],
                            "doi_pct": "" if d["doi_pct"] is None else round(d["doi_pct"], 1), "huong": huong, "ghi_chu": d["loai"]})
    P.ghi_csv(lon_p, ["site", "trang", "click_truoc", "click_nay", "doi", "doi_pct", "huong", "ghi_chu"], lon)

    md = [f"# So hai kỳ nhiều site ({'28 ngày với 28 ngày trước' if a.kieu == '28-ngay' else 'tháng với tháng trước'})", "",
          f"Chạy ngày {P.dmy(hom)}. {len(kq)} site.", "",
          "| Site | Trạng thái | Click trước | Click nay | Đổi | CTR trước | CTR nay | Vị trí trước | Vị trí nay |", "|---|---|---|---|---|---|---|---|---|"]
    for t, k in kq:
        n, tr = k.get("t_nay"), k.get("t_truoc")
        ok = k["trang_thai"] == "ĐỦ"
        md.append(f"| {t} | {k['trang_thai']} | {P.so(tr['click']) if tr else '-'} | {P.so(n['click']) if n else '-'} | "
                  f"{P.pct_doi(n['click'], tr['click']) if ok else '-'} | {P.so(tr['ctr'], 2) + '%' if tr else '-'} | {P.so(n['ctr'], 2) + '%' if n else '-'} | "
                  f"{P.so(tr['vi_tri'], 1) if tr else '-'} | {P.so(n['vi_tri'], 1) if n else '-'} |")
    md.append("")
    for t, k in kq:
        md.append(f"## {t}")
        md.append("")
        if k.get("ky_nay"):
            md.append(f"Kỳ này: {k['ky_nay']}. Kỳ trước: {k.get('ky_truoc', '')}.")
        if k["trang_thai"] != "ĐỦ":
            md.append(f"**{k['trang_thai']}:** {k.get('ly_do', '')}")
        for d in k.get("giam", [])[:5]:
            md.append(f"- Giảm: {S.duong_ngan(d['trang'], 60)}, {d['click_truoc']} xuống {d['click_nay']} click ({d['doi']:+d})")
        for d in k.get("tang", [])[:5]:
            md.append(f"- Tăng: {S.duong_ngan(d['trang'], 60)}, {d['click_truoc']} lên {d['click_nay']} click ({d['doi']:+d})" + (f" [trang {d['loai']}]" if d["loai"] else ""))
        for g in k.get("thieu_lan_keo", []):
            md.append(f"**THIẾU DỮ LIỆU:** {g}")
        for g in k.get("ghi_chu", []):
            md.append(f"- Ghi chú: {g}")
        md.append("")
    md.append(f"Thay đổi lớn: trang đổi từ {S.MUC_DOI_LON_CLICK} click trở lên và từ {S.MUC_DOI_LON_PCT:g}% trở lên (trang mới hoặc mất hẳn tính theo số click). "
              "Chi tiết: tệp thay-doi-lon-*.csv.")
    P.ghi_nguyen_tu(md_p, "\n".join(md) + "\n")

    print(f"So hai kỳ ({ten_kieu}) cho {len(kq)} site. Đã ghi:")
    for p in (md_p, csv_p, lon_p):
        print("  " + str(p))
    print("")
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    for t, k in kq:
        if k["trang_thai"] == "ĐỦ":
            n, tr = k["t_nay"], k["t_truoc"]
            print(f"- {t}: click {P.so(tr['click'])} sang {P.so(n['click'])} ({P.pct_doi(n['click'], tr['click'])}), hiển thị {P.so(tr['hien_thi'])} sang {P.so(n['hien_thi'])}, "
                  f"CTR {P.so(tr['ctr'], 2)}% sang {P.so(n['ctr'], 2)}%, vị trí {P.so(tr['vi_tri'], 1)} sang {P.so(n['vi_tri'], 1)}; "
                  f"{len(k['giam'])} trang giảm lớn, {len(k['tang'])} trang tăng lớn (kỳ trước {k['ky_truoc']}; kỳ này {k['ky_nay']})")
            for d in k["giam"][:2]:
                print(f"    giảm: {S.duong_ngan(d['trang'], 50)} {d['click_truoc']} sang {d['click_nay']} click")
            for d in k["tang"][:2]:
                print(f"    tăng: {S.duong_ngan(d['trang'], 50)} {d['click_truoc']} sang {d['click_nay']} click")
        else:
            print(f"- {t}: {k['trang_thai']}. {k.get('ly_do', '')}")
        for g in k.get("thieu_lan_keo", []):
            print("  THIẾU DỮ LIỆU: " + g)
        for g in k.get("ghi_chu", []):
            if "cột ctr lệch" in g:
                print("  CẢNH BÁO: " + g)
    print("Chưa xác nhận: số liệu là số Search Console đã kéo về; 'thay đổi lớn' theo ngưỡng cố định ghi trong báo cáo; chưa tìm nguyên nhân.")
    print("=== HẾT KHỐI ===")
    co_loi = [t for t, k in kq if k["trang_thai"] in ("KHÔNG CÓ DỮ LIỆU", "LỖI CỘT", "LỖI")]
    thieu = [t for t, k in kq if k["trang_thai"] == "THIẾU DỮ LIỆU" or k.get("thieu_lan_keo")]
    if co_loi:
        print("Bước tiếp: báo người dùng các site lỗi ở trên và hỏi cách xử lý (thiếu thư mục dữ liệu, cột lạ); xem cột bằng: "
              + P.lenh_in(P.python_dang_chay(), SCRIPT_DIR / "bao_cao_tuan.py", "xem-cot", "<thư mục site>") + ". Không tự sửa tệp của người dùng.")
        sys.exit(1)
    if thieu:
        print("Bước tiếp: hỏi người dùng có muốn kéo hoặc xuất bổ sung dữ liệu cho: " + ", ".join(thieu) + " không. Chưa có thì các site còn lại vẫn so được như trên.")
    else:
        print("Bước tiếp: hỏi người dùng có muốn gửi bản tóm tắt qua Telegram hằng tuần không: " + P.lenh_in(P.python_dang_chay(), SCRIPT_DIR / "bao_cao_tuan.py", "chay", Path(a.cau_hinh).resolve(), "--khong-gui"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="So hai kỳ cho nhiều site")
    sp = ap.add_subparsers(dest="lenh", required=True)
    p = sp.add_parser("chay")
    p.add_argument("cau_hinh")
    p.add_argument("--kieu", choices=["28-ngay", "thang"], default="28-ngay")
    p.add_argument("--ra", help="thư mục ghi kết quả (mặc định: theo cấu hình)")
    p.add_argument("--hom-nay", help="ngày chạy YYYY-MM-DD (mặc định hôm nay)")
    p.set_defaults(ham=cmd_chay)
    a = ap.parse_args(argv)
    a.ham(a)


if __name__ == "__main__":
    main()
