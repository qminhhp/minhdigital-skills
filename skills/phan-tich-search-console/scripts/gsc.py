#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kéo dữ liệu Google Search Console của CHÍNH BẠN bằng API chính thức (OAuth do bạn tự tạo). CHỈ ĐỌC.

Lệnh:
  dang-nhap   đăng nhập một lần bằng tệp client_secret.json của bạn, lưu token vào thư mục cá nhân
  liet-ke     liệt kê các website (property) bạn có quyền trong Search Console
  keo         kéo dữ liệu về các tệp CSV trong một thư mục (16 tháng theo tháng, 90 ngày theo từ khoá và trang, 2 kỳ 28 ngày)

    python gsc.py dang-nhap --client-secret client_secret.json
    python gsc.py liet-ke
    python gsc.py keo --site sc-domain:example.com --ra du-lieu

Token lưu ở ~/.minhdigital-gsc/token.json (đổi bằng biến GSC_CONFIG_DIR). Phạm vi quyền: chỉ đọc (webmasters.readonly).
KHÔNG đưa client_secret.json và token.json lên GitHub.
Cần: Python 3.10+, pip install google-api-python-client google-auth-oauthlib
"""
import argparse
import csv
import datetime
import os
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import time
from collections import defaultdict
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
THU_MUC_CAU_HINH = Path(os.environ.get("GSC_CONFIG_DIR") or Path.home() / ".minhdigital-gsc")
TOKEN = THU_MUC_CAU_HINH / "token.json"
DO_TRE_NGAY = 3          # Search Console chậm vài ngày; bỏ vài ngày cuối cho số ổn định
TRANG_API = 25000        # số dòng tối đa mỗi lần gọi


# ---------------------------------------------------------------- đăng nhập

def cmd_dang_nhap(a):
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        sys.exit("Thiếu thư viện. Cài bằng: pip install google-api-python-client google-auth-oauthlib")
    cs = Path(a.client_secret)
    if not cs.exists():
        sys.exit(f"Không thấy {cs}. Xem SKILL.md, mục 'Tạo OAuth client' để tải client_secret.json.")
    flow = InstalledAppFlow.from_client_secrets_file(str(cs), SCOPES)
    cred = flow.run_local_server(port=0, open_browser=not a.khong_mo_trinh_duyet,
                                 prompt="consent", authorization_prompt_message="Mở địa chỉ này để đăng nhập: {url}")
    THU_MUC_CAU_HINH.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(cred.to_json(), encoding="utf-8")
    try:
        os.chmod(TOKEN, 0o600)          # Windows bỏ qua
    except OSError:
        pass
    print(f"Đã lưu token tại {TOKEN}. Thử: python gsc.py liet-ke")


def dich_vu():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError:
        sys.exit("Thiếu thư viện. Cài bằng: pip install google-api-python-client google-auth-oauthlib")
    if not TOKEN.exists():
        sys.exit("Chưa đăng nhập. Chạy: python gsc.py dang-nhap --client-secret client_secret.json")
    cred = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not cred.valid:
        if cred.refresh_token:
            try:
                cred.refresh(Request())
            except Exception as e:
                sys.exit("Làm mới token thất bại (token hết hạn hoặc bị thu hồi). Đăng nhập lại bằng lệnh dang-nhap. "
                         f"Chi tiết: {type(e).__name__}")
            TOKEN.write_text(cred.to_json(), encoding="utf-8")
        else:
            sys.exit("Token không dùng được. Đăng nhập lại bằng lệnh dang-nhap.")
    return build("searchconsole", "v1", credentials=cred, cache_discovery=False)


def cmd_liet_ke(a):
    sv = dich_vu()
    for s in sv.sites().list().execute().get("siteEntry", []):
        print(f"{s['siteUrl']}\t{s['permissionLevel']}")


# ---------------------------------------------------------------- kéo dữ liệu

def lay_het(sv, site, body, toi_da=200000, nghi=0.3):
    """Gọi searchanalytics.query có phân trang, trả list dòng thô. Không đổi body gốc."""
    ra = []
    for bat_dau in range(0, toi_da, TRANG_API):
        b = dict(body, rowLimit=TRANG_API, startRow=bat_dau)
        rows = sv.searchanalytics().query(siteUrl=site, body=b).execute().get("rows", [])
        ra += rows
        if len(rows) < TRANG_API:
            break
        time.sleep(nghi)
    return ra[:toi_da]


def ghi_bang(duong, cot_chieu, rows):
    """Ghi CSV: các cột chiều, clicks, impressions, ctr (phần trăm), position."""
    with open(duong, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(list(cot_chieu) + ["clicks", "impressions", "ctr", "position"])
        for r in rows:
            w.writerow(list(r["keys"]) + [int(r.get("clicks", 0)), int(r.get("impressions", 0)),
                                          round(r.get("ctr", 0) * 100, 2), round(r.get("position", 0), 1)])
    return len(rows)


def gop_thang(rows):
    """rows theo ngày -> list dict theo tháng (vị trí là trung bình có trọng số hiển thị)."""
    t = defaultdict(lambda: [0, 0, 0.0])
    for r in rows:
        k = r["keys"][0][:7]
        t[k][0] += r.get("clicks", 0)
        t[k][1] += r.get("impressions", 0)
        t[k][2] += r.get("position", 0) * r.get("impressions", 0)
    return [{"thang": k, "clicks": int(c), "impressions": int(i), "ctr": round(100 * c / i, 2) if i else 0,
             "position": round(p / i, 1) if i else 0} for k, (c, i, p) in sorted(t.items())]


def cmd_keo(a, sv=None):
    sv = sv or dich_vu()
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    homnay = datetime.date.today()
    cuoi = homnay - datetime.timedelta(days=DO_TRE_NGAY)
    chung = {"type": a.loai, "dataState": "all" if a.du_lieu_moi else "final"}

    def khoang(so_ngay, lui=0):
        c = cuoi - datetime.timedelta(days=lui)
        return str(c - datetime.timedelta(days=so_ngay - 1)), str(c)

    def keo(ten, chieu, so_ngay, lui=0, toi_da=200000):
        s, e = khoang(so_ngay, lui)
        rows = lay_het(sv, a.site, dict(chung, startDate=s, endDate=e, dimensions=chieu), toi_da)
        n = ghi_bang(ra / ten, chieu, rows)
        print(f"  {ten}: {n} dòng ({s} đến {e})", flush=True)
        return rows

    print(f"Kéo dữ liệu {a.site} (loại {a.loai}), kết thúc ngày {cuoi}")
    # tối đa 16 tháng theo ngày rồi gộp thành tháng
    s16 = cuoi - datetime.timedelta(days=int(a.thang * 30))
    rows = lay_het(sv, a.site, dict(chung, startDate=str(s16), endDate=str(cuoi), dimensions=["date"]))
    th = gop_thang(rows)
    with open(ra / "theo-thang.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["thang", "clicks", "impressions", "ctr", "position"])
        w.writeheader()
        w.writerows(th)
    print(f"  theo-thang.csv: {len(th)} tháng")
    keo("truy-van-trang-90.csv", ["query", "page"], a.ngay, toi_da=a.toi_da_dong)
    keo("truy-van-90.csv", ["query"], a.ngay)
    keo("trang-90.csv", ["page"], a.ngay)
    keo("trang-ky-nay.csv", ["page"], 28)
    keo("trang-ky-truoc.csv", ["page"], 28, lui=28)
    print(f"Xong. Phân tích: python phan_tich.py --thu-muc {ra}")


def main():
    ap = argparse.ArgumentParser(description="Kéo dữ liệu Google Search Console của chính bạn (chỉ đọc)")
    sub = ap.add_subparsers(dest="lenh", required=True)
    p = sub.add_parser("dang-nhap", help="đăng nhập OAuth một lần")
    p.add_argument("--client-secret", required=True, help="tệp client_secret.json tải từ Google Cloud Console")
    p.add_argument("--khong-mo-trinh-duyet", action="store_true", help="chỉ in địa chỉ đăng nhập, bạn tự mở")
    p.set_defaults(f=cmd_dang_nhap)
    p = sub.add_parser("liet-ke", help="liệt kê website bạn có quyền")
    p.set_defaults(f=cmd_liet_ke)
    p = sub.add_parser("keo", help="kéo dữ liệu về CSV")
    p.add_argument("--site", required=True, help="sc-domain:example.com hoặc https://example.com/ (đúng như lệnh liet-ke)")
    p.add_argument("--ra", default="du-lieu-gsc", help="thư mục ghi CSV")
    p.add_argument("--thang", type=int, default=16, help="số tháng cho bảng theo tháng (tối đa 16)")
    p.add_argument("--ngay", type=int, default=90, help="số ngày cho bảng từ khoá và trang (mặc định 90)")
    p.add_argument("--loai", choices=["web", "image", "video", "news", "discover", "googleNews"], default="web")
    p.add_argument("--toi-da-dong", type=int, default=100000, help="tối đa dòng cho bảng từ khoá x trang")
    p.add_argument("--du-lieu-moi", action="store_true", help="gồm cả dữ liệu mới chưa ổn định (mặc định chỉ dữ liệu đã chốt)")
    p.set_defaults(f=cmd_keo)
    a = ap.parse_args()
    if getattr(a, "thang", 16) > 16:
        sys.exit("Search Console chỉ giữ tối đa 16 tháng.")
    a.f(a)


if __name__ == "__main__":
    main()
