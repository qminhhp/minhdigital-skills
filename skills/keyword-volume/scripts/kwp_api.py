#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lấy lượt tìm kiếm theo tháng của từ khoá từ Google Keyword Planner qua Google Ads API (CHỈ ĐỌC).

Không tạo chiến dịch, không sửa gì, không tiêu tiền: chỉ gọi
  - KeywordPlanIdeaService.generate_keyword_historical_metrics  (lệnh `do`: lượt tìm của từ có sẵn)
  - KeywordPlanIdeaService.generate_keyword_ideas               (lệnh `y-tuong`: gợi ý từ mới từ hạt giống)

Cần tài khoản Google Ads CÓ CHI TIÊU thì mới nhận số cụ thể; tài khoản không chi tiêu thường chỉ nhận khoảng làm tròn.

Cấu hình: tệp google-ads.yaml chuẩn của thư viện google-ads (developer token, OAuth, refresh token...).
  --cau-hinh <tệp>  hoặc biến môi trường GOOGLE_ADS_CONFIGURATION_FILE (mặc định tìm ~/google-ads.yaml)
  --khach-hang <số> hoặc biến môi trường GOOGLE_ADS_CUSTOMER_ID (10 chữ số, không dấu gạch)
Thị trường mặc định: Việt Nam (2704) + tiếng Việt (1040). Mỹ + tiếng Anh: --vung 2840 --ngon-ngu 1000.

    python kwp_api.py do tu-khoa.txt --ra luot-tim.csv --gop nhom.csv
    python kwp_api.py y-tuong "bàn học gỗ" "ghế công thái học" --ra y-tuong.csv

Chưa thử thật với Google Ads API (cần developer token và tài khoản có chi tiêu); phần xử lý số liệu đã thử bằng dữ liệu giả.
"""
import argparse
import csv
import os
import random
import re
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import time
import unicodedata
from pathlib import Path

LO_TOI_DA = 1000          # số từ mỗi lần gọi `do`
HAT_TOI_DA = 20           # số hạt giống mỗi lần gọi `y-tuong`
SO_LAN_THU_LAI = 5


def che_id(s):
    """Che mọi dãy số dài (mã tài khoản...) trước khi in."""
    return re.sub(r"\d{6,}", "<id>", str(s))


def doc_tu_khoa(duong_dan, cot=None):
    p = Path(duong_dan)
    if not p.exists():
        sys.exit(f"Không thấy tệp: {p}")
    if p.suffix.lower() == ".csv":
        if not cot:
            sys.exit("Đầu vào .csv cần --cot <tên cột từ khoá>")
        with open(p, encoding="utf-8-sig", newline="") as f:
            r = csv.DictReader(f)
            if cot not in (r.fieldnames or []):
                sys.exit(f"Không thấy cột '{cot}'. Các cột có: {r.fieldnames}")
            tho = [(row.get(cot) or "").strip() for row in r]
    else:
        tho = [d.strip() for d in p.read_text(encoding="utf-8-sig").splitlines()]
    thay, ra = set(), []
    for t in tho:
        t = re.sub(r"\s+", " ", t)
        if t and t.lower() not in thay:
            thay.add(t.lower())
            ra.append(t)
    return ra


def tao_client(cau_hinh):
    try:
        from google.ads.googleads.client import GoogleAdsClient
    except ImportError:
        sys.exit("Thiếu thư viện. Cài bằng: pip install google-ads")
    duong = cau_hinh or os.environ.get("GOOGLE_ADS_CONFIGURATION_FILE") or str(Path.home() / "google-ads.yaml")
    if not Path(duong).exists():
        sys.exit(f"Không thấy tệp cấu hình {duong}. Xem hướng dẫn tạo google-ads.yaml trong SKILL.md.")
    return GoogleAdsClient.load_from_storage(duong)


def rut_metrics(m):
    """Từ keyword_metrics của API ra dict phẳng. m có thể là None (từ không có số liệu)."""
    if not m:
        return {"luot_tim_thang": 0, "canh_tranh": "", "cpc_thap": 0, "cpc_cao": 0, "thang": {}}
    thang = {}
    for x in m.monthly_search_volumes:
        so_thang = int(x.month) - 1        # enum MonthOfYear: JANUARY = 2 ... DECEMBER = 13
        if 1 <= so_thang <= 12:
            thang[f"{x.year}-{so_thang:02d}"] = int(x.monthly_searches or 0)
    return {"luot_tim_thang": int(m.avg_monthly_searches or 0),
            "canh_tranh": str(getattr(m.competition, "name", m.competition) or ""),
            "cpc_thap": round((m.low_top_of_page_bid_micros or 0) / 1e6, 2),
            "cpc_cao": round((m.high_top_of_page_bid_micros or 0) / 1e6, 2), "thang": thang}


def goi_co_lui(ham):
    """Gọi ham() với chờ lùi dần khi gặp giới hạn hạn mức. Trả kết quả hoặc None."""
    for lan in range(SO_LAN_THU_LAI):
        try:
            return ham()
        except Exception as e:
            msg = str(e).upper()
            if "RESOURCE_EXHAUSTED" in msg or "QUOTA" in msg or "RATE" in msg:
                cho = 2 ** lan + random.uniform(0, 1)
                print(f"Chạm giới hạn hạn mức, chờ {cho:.1f}s (lần {lan + 1}/{SO_LAN_THU_LAI})", file=sys.stderr)
                time.sleep(cho)
                continue
            print("Lỗi API: " + che_id(str(e))[:300], file=sys.stderr)
            return None
    return None


def cmd_do(a):
    tu = doc_tu_khoa(a.vao, a.cot)
    if not tu:
        sys.exit("Không có từ khoá nào.")
    khach = re.sub(r"\D", "", a.khach_hang or os.environ.get("GOOGLE_ADS_CUSTOMER_ID", ""))
    if not khach:
        sys.exit("Thiếu mã tài khoản: dùng --khach-hang hoặc biến GOOGLE_ADS_CUSTOMER_ID.")
    client = tao_client(a.cau_hinh)
    svc = client.get_service("KeywordPlanIdeaService")
    hang, loi = [], []
    for i in range(0, len(tu), LO_TOI_DA):
        lo = tu[i:i + LO_TOI_DA]
        req = client.get_type("GenerateKeywordHistoricalMetricsRequest")
        req.customer_id = khach
        req.keywords.extend(lo)
        req.language = f"languageConstants/{a.ngon_ngu}"
        req.geo_target_constants.append(f"geoTargetConstants/{a.vung}")
        req.keyword_plan_network = client.enums.KeywordPlanNetworkEnum.GOOGLE_SEARCH
        kq = goi_co_lui(lambda: list(svc.generate_keyword_historical_metrics(request=req).results))
        if kq is None:
            loi += lo
        else:
            thay = set()
            for r in kq:
                d = rut_metrics(r.keyword_metrics)
                d["tu_khoa"] = r.text
                d["bien_the_google"] = " | ".join(r.close_variants)
                hang.append(d)
                thay.add(r.text.lower())
                thay.update(v.lower() for v in r.close_variants)
            for t in lo:                      # từ Google không trả riêng: coi là 0 lượt, ghi rõ để khỏi mất dòng
                if t.lower() not in thay:
                    hang.append({"tu_khoa": t, "luot_tim_thang": 0, "canh_tranh": "", "cpc_thap": 0, "cpc_cao": 0,
                                 "thang": {}, "bien_the_google": ""})
        print(f"  đã đo {min(i + LO_TOI_DA, len(tu))}/{len(tu)} từ", file=sys.stderr)
        if i + LO_TOI_DA < len(tu):
            time.sleep(random.uniform(1, 2))
    ghi_csv(a.ra, hang)
    print(f"Ghi {a.ra}: {len(hang)} dòng; không đo được {len(loi)} từ.")
    if a.gop:
        from gop_bien_the import doc_bang, gop, ghi_csv as ghi_nhom, tai_y_dinh
        nhom, _, tk = gop(doc_bang(a.ra, "tu_khoa", "luot_tim_thang"), tai_y_dinh(a.y_dinh))
        ghi_nhom(a.gop, nhom)
        print(f"Gộp biến thể: {tk['so_dong']} dòng -> {tk['so_nhom']} nhóm; tổng khử trùng {tk['tong_khu_trung']:,} "
              f"(cộng hết sẽ là {tk['tong_cong_het']:,}, sai). Ghi {a.gop}")


def cmd_y_tuong(a):
    khach = re.sub(r"\D", "", a.khach_hang or os.environ.get("GOOGLE_ADS_CUSTOMER_ID", ""))
    if not khach:
        sys.exit("Thiếu mã tài khoản: dùng --khach-hang hoặc biến GOOGLE_ADS_CUSTOMER_ID.")
    hat = doc_tu_khoa(a.hat[0], a.cot) if len(a.hat) == 1 and Path(a.hat[0]).exists() else a.hat
    client = tao_client(a.cau_hinh)
    svc = client.get_service("KeywordPlanIdeaService")
    gop_theo_khoa, loi = {}, 0
    for i in range(0, len(hat), HAT_TOI_DA):
        req = client.get_type("GenerateKeywordIdeasRequest")
        req.customer_id = khach
        req.language = f"languageConstants/{a.ngon_ngu}"
        req.geo_target_constants.append(f"geoTargetConstants/{a.vung}")
        req.include_adult_keywords = False
        req.keyword_plan_network = client.enums.KeywordPlanNetworkEnum.GOOGLE_SEARCH
        req.keyword_seed.keywords.extend(hat[i:i + HAT_TOI_DA])
        kq = goi_co_lui(lambda: list(svc.generate_keyword_ideas(request=req)))
        if kq is None:
            loi += 1
            continue
        for r in kq:
            m = r.keyword_idea_metrics
            luot = int(m.avg_monthly_searches or 0) if m else 0
            gop_theo_khoa.setdefault(bo_dau(r.text), []).append((r.text, luot))
    # gợi ý hay trả cả biến thể không dấu: chỉ giữ một dòng cho mỗi khoá bỏ dấu (dòng nhiều lượt nhất)
    hang = [max(v, key=lambda x: x[1]) for v in gop_theo_khoa.values()]
    hang.sort(key=lambda x: -x[1])
    with open(a.ra, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tu_khoa", "luot_tim_thang"])
        w.writerows(hang)
    print(f"Ghi {a.ra}: {len(hang)} ý tưởng; lô lỗi {loi}.")


def bo_dau(s):
    s = unicodedata.normalize("NFD", s.replace("Đ", "D").replace("đ", "d"))
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn").strip()).lower()


def ghi_csv(duong, hang):
    cot_thang = sorted({t for h in hang for t in h["thang"]})
    with open(duong, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tu_khoa", "luot_tim_thang", "canh_tranh", "cpc_thap", "cpc_cao"] + cot_thang + ["bien_the_google"])
        for h in hang:
            w.writerow([h["tu_khoa"], h["luot_tim_thang"], h["canh_tranh"], h["cpc_thap"], h["cpc_cao"]]
                       + [h["thang"].get(t, "") for t in cot_thang] + [h["bien_the_google"]])


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))      # để import gop_bien_the
    ap = argparse.ArgumentParser(description="Lấy lượt tìm Keyword Planner qua Google Ads API (chỉ đọc)")
    sub = ap.add_subparsers(dest="lenh", required=True)

    def chung(p):
        p.add_argument("--cau-hinh", help="đường dẫn google-ads.yaml")
        p.add_argument("--khach-hang", help="mã tài khoản Google Ads (hoặc biến GOOGLE_ADS_CUSTOMER_ID)")
        p.add_argument("--vung", default="2704", help="mã vùng địa lý (mặc định 2704 = Việt Nam)")
        p.add_argument("--ngon-ngu", default="1040", help="mã ngôn ngữ (mặc định 1040 = tiếng Việt)")
        p.add_argument("--cot", help="tên cột từ khoá khi đầu vào là CSV")

    p = sub.add_parser("do", help="đo lượt tìm của danh sách từ khoá")
    p.add_argument("vao", help="tệp .txt (mỗi dòng một từ) hoặc .csv (kèm --cot)")
    chung(p)
    p.add_argument("--ra", default="luot-tim.csv", help="CSV kết quả")
    p.add_argument("--gop", help="ghi thêm CSV theo nhóm sau khi gộp biến thể không dấu")
    p.add_argument("--y-dinh", help="JSON quy tắc ý định (dùng với --gop)")
    p.set_defaults(f=cmd_do)
    p = sub.add_parser("y-tuong", help="gợi ý từ khoá mới từ hạt giống")
    p.add_argument("hat", nargs="+", help="các từ hạt giống, hoặc một tệp .txt")
    chung(p)
    p.add_argument("--ra", default="y-tuong.csv")
    p.set_defaults(f=cmd_y_tuong)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
