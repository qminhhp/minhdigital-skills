#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tạo dữ liệu Search Console GIẢ HOÀN TOÀN cho 3 website giả (tên miền .example), nhiều tuần, đúng dạng tệp mà
`gsc.py keo` ghi ra. Hạt giống cố định. Không có số liệu thật nào.

    python tao_du_lieu_nhieu_site.py [thu-muc-ra]      (mặc định: nhieu-site cạnh tệp này)

Ra, cho mỗi site:  <site>/90-ngay/<ngày kết thúc>/ gồm 6 tệp CSV (cách `gsc.py keo` ghi), 6 lần kéo cách nhau 7 ngày;
                   <site>/7-ngay/<ngày kết thúc>/truy-van-trang-90.csv  (kéo bằng `gsc.py keo --ngay 7`), 4 tuần sau ngày đổi tiêu đề.
Cùng với cau-hinh.json (cấu hình báo cáo tuần cho 3 site) và xuat-tay/ (CSV xuất tay từ giao diện, tiếng Anh và tiếng Việt).

Kịch bản cài sẵn trong mỗi site (để bộ kiểm có đáp án): ngày đổi tiêu đề giả định là 11/10/2026.
  trang A: vị trí tốt, CTR thấp, đổi tiêu đề xong CTR tăng rõ.   trang B: như A nhưng CTR không đổi.
  trang C: như A nhưng quá ít hiển thị.   trang D: lượng click tụt mạnh từ 18/10.   trang E: click tăng mạnh từ 18/10.
"""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import csv
import datetime as dt
import json
import math
import random
import unicodedata
from pathlib import Path

RA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "nhieu-site"
BAT_DAU = dt.date(2025, 7, 1)
CUOI = dt.date(2026, 11, 8)
NGAY_DOI = dt.date(2026, 10, 11)
KEO_90 = [dt.date(2026, 10, 4), dt.date(2026, 10, 11), dt.date(2026, 10, 18), dt.date(2026, 10, 25), dt.date(2026, 11, 1), dt.date(2026, 11, 8)]
KEO_7 = [NGAY_DOI + dt.timedelta(days=7 * k) for k in (1, 2, 3, 4)]

SITES = [
    {"slug": "la-xanh", "ten": "Cửa hàng cây Lá Xanh", "site": "sc-domain:la-xanh.example", "goc": "https://la-xanh.example", "seed": 11,
     "heads": ["chậu cây để bàn", "cây lưỡi hổ", "cây kim tiền", "sen đá", "xương rồng mini", "giỏ treo cây"]},
    {"slug": "hat-nau", "ten": "Quán cà phê Hạt Nâu", "site": "https://hat-nau.example/", "goc": "https://hat-nau.example", "seed": 22,
     "heads": ["cà phê rang xay", "máy pha cà phê", "cà phê hạt arabica", "phin pha cà phê", "cà phê cold brew", "bình giữ nhiệt"]},
    {"slug": "goc-pho", "ten": "Studio ảnh Góc Phố", "site": "sc-domain:goc-pho.example", "goc": "https://goc-pho.example", "seed": 33,
     "heads": ["chụp ảnh gia đình", "chụp ảnh cưới", "chụp ảnh sản phẩm", "ảnh thẻ lấy ngay", "chụp ảnh kỷ yếu", "thuê studio chụp ảnh"]},
]


def ctr_vi_tri(p):
    return max(0.004, 0.30 * math.exp(-0.40 * (p - 1)) + 0.010)


def ngay_range(a, b):
    d = a
    while d <= b:
        yield d
        d += dt.timedelta(days=1)


class Cap:
    """Một cặp (từ khoá, trang) và số liệu mô phỏng theo ngày."""

    def __init__(self, q, trang, vt, hien_ngay, ctr_cu, ctr_moi=None, he_so=None):
        self.q, self.trang, self.vt, self.hien_ngay = q, trang, vt, hien_ngay
        self.ctr_cu, self.ctr_moi, self.he_so = ctr_cu, ctr_moi, he_so
        self.h, self.c, self.p = {}, {}, {}

    def mo_phong(self, rng):
        for d in ngay_range(BAT_DAU, CUOI):
            xu_huong = 1 + 0.0008 * (d - BAT_DAU).days
            f = self.he_so(d) if self.he_so else 1.0
            h = max(0.0, self.hien_ngay * xu_huong * f * (0.75 + 0.5 * rng.random()))
            ctr = self.ctr_cu if (self.ctr_moi is None or d <= NGAY_DOI) else self.ctr_moi
            ctr = ctr * (0.9 + 0.2 * rng.random()) * (f ** 0.15 if f != 1.0 else 1.0)
            hi = int(h + rng.random())
            self.h[d] = hi
            self.c[d] = int(hi * ctr + rng.random())
            self.p[d] = self.vt + rng.uniform(-0.5, 0.5)

    def tong(self, a, b):
        h = sum(self.h[d] for d in ngay_range(max(a, BAT_DAU), min(b, CUOI)))
        c = sum(self.c[d] for d in ngay_range(max(a, BAT_DAU), min(b, CUOI)))
        pw = sum(self.p[d] * self.h[d] for d in ngay_range(max(a, BAT_DAU), min(b, CUOI)))
        return h, c, (pw / h if h else 0.0)


def tao_site(S, rng):
    g = S["goc"]
    heads = S["heads"]
    def kd(s):
        s = unicodedata.normalize("NFD", s)
        return "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")
    trang = [f"{g}/{kd(h).replace(' ', '-')}/" for h in heads]
    caps = []
    tut = lambda d: 0.25 if d >= dt.date(2026, 10, 18) else 1.0         # trang D
    tang = lambda d: 2.0 if d >= dt.date(2026, 10, 18) else 1.0         # trang E
    for i, h in enumerate(heads):
        he_so = tut if i == 3 else (tang if i == 4 else None)
        caps.append(Cap(h, trang[i], rng.uniform(1.6, 3.8), rng.uniform(25, 60), None, None, he_so))
        caps[-1].ctr_cu = ctr_vi_tri(caps[-1].vt) * 1.1
        if i == 0:       # A
            caps.append(Cap(h + " giá", trang[i], 5.5, 45, 0.008, 0.026))
        elif i == 1:     # B
            caps.append(Cap(h + " giá", trang[i], 7.0, 38, 0.009, 0.009))
        elif i == 2:     # C
            caps.append(Cap(h + " giá", trang[i], 6.0, 3.5, 0.008, 0.020))
        else:
            vt = rng.uniform(4, 9)
            caps.append(Cap(h + " giá", trang[i], vt, rng.uniform(10, 30), ctr_vi_tri(vt), None, he_so))
        vt = rng.uniform(8, 18)
        caps.append(Cap(h + " cách chọn", trang[i], vt, rng.uniform(8, 20), ctr_vi_tri(vt), None, he_so))
    duoi = ["cho văn phòng", "giá rẻ", "ở hà nội", "nhỏ xinh", "làm quà tặng", "dễ dùng", "bền đẹp", "loại tốt", "mới nhất", "chính hãng", "tại nhà", "uy tín"]
    for k, d in enumerate(duoi):
        i = k % len(heads)
        vt = rng.uniform(10, 35)
        caps.append(Cap(f"{heads[i]} {d}", trang[i], vt, rng.uniform(1, 5), ctr_vi_tri(vt), None,
                        tut if i == 3 else (tang if i == 4 else None)))
    for c in caps:
        c.mo_phong(rng)
    return caps, trang


def hang_cap(caps, a, b, bo_trong=True):
    kq = []
    for c in caps:
        h, cl, vt = c.tong(a, b)
        if h or not bo_trong:
            kq.append((c.q, c.trang, cl, h, vt))
    return kq


def ghi(duong, tieu_de, hang):
    duong.parent.mkdir(parents=True, exist_ok=True)
    with open(duong, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(tieu_de)
        w.writerows(hang)


def dong(c, h, vt):
    return [c, h, round(100 * c / h, 2) if h else 0, round(vt, 1)]


def ghi_90(S, caps, d):
    th = RA / S["slug"] / "90-ngay" / d.isoformat()
    a90 = d - dt.timedelta(days=89)
    tv = hang_cap(caps, a90, d)
    ghi(th / "truy-van-trang-90.csv", ["query", "page", "clicks", "impressions", "ctr", "position"],
        [[q, p] + dong(c, h, vt) for q, p, c, h, vt in tv])
    q_tong = {}
    for q, p, c, h, vt in tv:
        x = q_tong.setdefault(q, [0, 0, 0.0])
        x[0] += c
        x[1] += h
        x[2] += vt * h
    ghi(th / "truy-van-90.csv", ["query", "clicks", "impressions", "ctr", "position"],
        [[q] + dong(c, h, pw / h) for q, (c, h, pw) in q_tong.items()])

    def theo_trang(a, b):
        t = {}
        for q, p, c, h, vt in hang_cap(caps, a, b):
            x = t.setdefault(p, [0, 0, 0.0])
            x[0] += c
            x[1] += h
            x[2] += vt * h
        return [[p] + dong(int(c * 1.12), h, pw / h) for p, (c, h, pw) in t.items()]   # 12% click đến từ truy vấn ẩn
    ghi(th / "trang-90.csv", ["page", "clicks", "impressions", "ctr", "position"], theo_trang(a90, d))
    ghi(th / "trang-ky-nay.csv", ["page", "clicks", "impressions", "ctr", "position"], theo_trang(d - dt.timedelta(days=27), d))
    ghi(th / "trang-ky-truoc.csv", ["page", "clicks", "impressions", "ctr", "position"],
        theo_trang(d - dt.timedelta(days=55), d - dt.timedelta(days=28)))
    thang = {}
    for c in caps:
        for dd in ngay_range(BAT_DAU, d):
            k = dd.strftime("%Y-%m")
            x = thang.setdefault(k, [0, 0, 0.0])
            x[0] += c.c[dd]
            x[1] += c.h[dd]
            x[2] += c.p[dd] * c.h[dd]
    ks = sorted(thang)[-16:]
    ghi(th / "theo-thang.csv", ["thang", "clicks", "impressions", "ctr", "position"],
        [[k] + dong(thang[k][0], thang[k][1], thang[k][2] / thang[k][1]) for k in ks])


def ghi_7(S, caps, d):
    th = RA / S["slug"] / "7-ngay" / d.isoformat()
    tv = hang_cap(caps, d - dt.timedelta(days=6), d)
    ghi(th / "truy-van-trang-90.csv", ["query", "page", "clicks", "impressions", "ctr", "position"],
        [[q, p] + dong(c, h, vt) for q, p, c, h, vt in tv])


def tien_pct(x, le=1, dau=","):
    return f"{x:.{le}f}".replace(".", dau)


def xuat_tay(S, caps):
    (RA / "xuat-tay" / "en").mkdir(parents=True, exist_ok=True)
    (RA / "xuat-tay" / "vi").mkdir(parents=True, exist_ok=True)
    d = KEO_90[-1]
    cac = {"nay": (d - dt.timedelta(days=27), d), "truoc": (d - dt.timedelta(days=55), d - dt.timedelta(days=28))}
    for ky, (a, b) in cac.items():
        t = {}
        for q, p, c, h, vt in hang_cap(caps, a, b):
            x = t.setdefault(p, [0, 0, 0.0])
            x[0] += c
            x[1] += h
            x[2] += vt * h
        ten = f"trang-ky-{ky}.csv"
        with open(RA / "xuat-tay" / "en" / ten, "w", encoding="utf-8-sig", newline="") as f:     # giao diện tiếng Anh, dấu phẩy
            w = csv.writer(f)
            w.writerow(["Top pages", "Clicks", "Impressions", "CTR", "Position"])
            for p, (c, h, pw) in t.items():
                w.writerow([p, c, h, tien_pct(100 * c / h, 1, ".") + "%", tien_pct(pw / h, 1, ".")])
        with open(RA / "xuat-tay" / "vi" / ten, "w", encoding="utf-8-sig", newline="") as f:     # giao diện tiếng Việt, dấu chấm phẩy
            w = csv.writer(f, delimiter=";")
            w.writerow(["Các trang hàng đầu", "Số lượt nhấp", "Số lượt hiển thị", "Tỷ lệ nhấp (CTR)", "Vị trí"])
            for p, (c, h, pw) in t.items():
                hh = f"{h:,}".replace(",", ".")
                w.writerow([p, c, hh, tien_pct(100 * c / h, 1, ",") + "%", tien_pct(pw / h, 1, ",")])


def main():
    cac_site = []
    for S in SITES:
        rng = random.Random(S["seed"])
        caps, trang = tao_site(S, rng)
        for d in KEO_90:
            ghi_90(S, caps, d)
        for d in KEO_7:
            ghi_7(S, caps, d)
        if S["slug"] == "la-xanh":
            xuat_tay(S, caps)
        cac_site.append({"ten": S["ten"], "site": S["site"], "du_lieu": S["slug"], "theo_doi": f"theo-doi/{S['slug']}.csv"})
    cau_hinh = {"ten": "bao-cao-tuan", "cac_site": cac_site, "ra": {"thu_muc": "ket-qua"},
                "telegram": {"gui": True}, "keo_truoc": False}
    with open(RA / "cau-hinh.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(cau_hinh, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Đã tạo dữ liệu mẫu (giả) tại", RA)


if __name__ == "__main__":
    main()
