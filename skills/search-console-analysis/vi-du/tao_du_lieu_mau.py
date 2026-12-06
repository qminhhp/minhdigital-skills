#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tạo dữ liệu Search Console GIẢ cho website giả example.com (hạt giống cố định, không có dữ liệu thật).
Có đủ các tệp mà `gsc.py keo` tạo ra, để thử `phan_tich.py` mà không cần đăng nhập Google.

    python tao_du_lieu_mau.py [thu-muc-ra]      (mặc định: du-lieu-mau cạnh tệp này)
"""
import csv
import math
import random
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from pathlib import Path

random.seed(2026)
RA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "du-lieu-mau"
RA.mkdir(parents=True, exist_ok=True)
GOC = "https://example.com"

# chủ đề giả: cửa hàng cây cảnh và chậu
SP = ["chậu cây để bàn", "cây lưỡi hổ", "cây kim tiền", "sen đá", "xương rồng mini", "chậu xi măng", "giỏ treo cây", "đất trồng sen đá"]
KIEU = ["", "giá", "mua", "cách chăm sóc", "hợp mệnh gì", "đẹp", "loại nào tốt", "để ở đâu", "bao lâu tưới một lần", "là gì"]
DUOI = {"": 0.18, "giá": 0.10, "mua": 0.12, "cách chăm sóc": 0.15, "hợp mệnh gì": 0.05, "đẹp": 0.1, "loại nào tốt": 0.1,
        "để ở đâu": 0.08, "bao lâu tưới một lần": 0.07, "là gì": 0.05}
TRANG = [f"{GOC}/{s}/" for s in ["", "chau-cay-de-ban", "cay-luoi-ho", "cay-kim-tien", "sen-da", "xuong-rong-mini", "chau-xi-mang",
                                 "gio-treo-cay", "dat-trong-sen-da", "huong-dan-cham-soc-cay", "cay-hop-menh", "bai-viet/meo-tuoi-cay",
                                 "bai-viet/chon-chau-cay", "lien-he", "gioi-thieu"]]
TRANG_CHINH = {"chậu cây để bàn": 1, "cây lưỡi hổ": 2, "cây kim tiền": 3, "sen đá": 4, "xương rồng mini": 5, "chậu xi măng": 6,
               "giỏ treo cây": 7, "đất trồng sen đá": 8}


def ctr_theo_vi_tri(p):
    return max(0.004, 0.32 * math.exp(-0.42 * (p - 1)) + 0.012)


rows = []     # (query, page, clicks, impressions, position)
for sp in SP:
    for kieu in KIEU:
        q = f"{sp} {kieu}".strip()
        goc = random.lognormvariate(5.2, 1.1) * (2.2 if kieu == "" else 1) * (1 + DUOI[kieu] * 3)
        vt = min(45, max(1.2, random.lognormvariate(1.9, 0.7)))
        trang = TRANG[TRANG_CHINH[sp]] if kieu in ("", "giá", "mua") else random.choice(TRANG[9:13] + [TRANG[TRANG_CHINH[sp]]])
        hien_thi = int(goc)
        ctr = ctr_theo_vi_tri(vt) * random.uniform(0.7, 1.25)
        click = int(round(hien_thi * ctr))
        if kieu == "giá" and sp in ("chậu cây để bàn", "cây kim tiền"):       # vị trí tốt nhưng CTR thấp: cần sửa tiêu đề
            vt, click = random.uniform(4.5, 8), int(hien_thi * 0.008)
        rows.append([q, trang, click, hien_thi, round(vt, 1)])
        # hai trang cùng tranh một từ khoá
        if kieu in ("hợp mệnh gì", "loại nào tốt") and sp in ("cây kim tiền", "sen đá", "cây lưỡi hổ"):
            trang2 = TRANG[10] if kieu == "hợp mệnh gì" else TRANG[12]
            if trang2 != trang:
                h2 = int(hien_thi * random.uniform(0.5, 0.9))
                rows.append([q, trang2, int(h2 * 0.02), h2, round(vt + random.uniform(2, 6), 1)])

# thêm đuôi dài ít hiển thị
for _ in range(120):
    sp = random.choice(SP)
    q = f"{sp} {random.choice(['cho văn phòng', 'giá rẻ', 'ở hà nội', 'nhỏ xinh', 'làm quà tặng', 'trong phòng ngủ', 'dễ sống'])}"
    h = int(random.lognormvariate(3.2, 0.9))
    vt = round(random.uniform(5, 40), 1)
    rows.append([q, TRANG[TRANG_CHINH[sp]], int(h * ctr_theo_vi_tri(vt) * random.uniform(0.5, 1.3)), h, vt])

with open(RA / "truy-van-trang-90.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["query", "page", "clicks", "impressions", "ctr", "position"])
    for q, p, c, h, v in rows:
        w.writerow([q, p, c, h, round(100 * c / h, 2) if h else 0, v])

# theo từ khoá
tq = {}
for q, p, c, h, v in rows:
    d = tq.setdefault(q, [0, 0, 0.0])
    d[0] += c
    d[1] += h
    d[2] += v * h
with open(RA / "truy-van-90.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["query", "clicks", "impressions", "ctr", "position"])
    for q, (c, h, ph) in tq.items():
        w.writerow([q, c, h, round(100 * c / h, 2), round(ph / h, 1)])

# theo trang: có thêm click từ từ khoá ẩn (Search Console giấu từ khoá hiếm)
tp = {}
for q, p, c, h, v in rows:
    d = tp.setdefault(p, [0, 0, 0.0])
    d[0] += c
    d[1] += h
    d[2] += v * h
for p in TRANG:
    tp.setdefault(p, [0, 0, 0.0])
tong_click_tv = sum(r[2] for r in rows)
an = int(tong_click_tv * 0.12)       # 12 phần trăm click đến từ truy vấn ẩn
with open(RA / "trang-90.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["page", "clicks", "impressions", "ctr", "position"])
    for p, (c, h, ph) in tp.items():
        c2 = c + int(an * (c / max(tong_click_tv, 1)))
        h2 = max(h, 1)
        w.writerow([p, c2, h2, round(100 * c2 / h2, 2), round(ph / h2, 1) if h else 0])

# hai kỳ 28 ngày
with open(RA / "trang-ky-nay.csv", "w", encoding="utf-8-sig", newline="") as fa, \
        open(RA / "trang-ky-truoc.csv", "w", encoding="utf-8-sig", newline="") as fb:
    wa, wb = csv.writer(fa), csv.writer(fb)
    wa.writerow(["page", "clicks", "impressions", "ctr", "position"])
    wb.writerow(["page", "clicks", "impressions", "ctr", "position"])
    for i, (p, (c, h, ph)) in enumerate(tp.items()):
        nay = max(0, int(c * 28 / 90 * random.uniform(0.9, 1.1)))
        truoc = int(nay * random.uniform(0.85, 1.15))
        if i in (2, 5):                 # hai trang tụt mạnh
            truoc = int(nay * random.uniform(2.0, 2.6)) + 12
        hien = max(h, 1)
        vt = round(ph / hien, 1) if h else 20.0
        wa.writerow([p, nay, int(hien * 28 / 90), round(100 * nay / max(hien * 28 / 90, 1), 2), vt + (3.5 if i in (2, 5) else 0)])
        wb.writerow([p, truoc, int(hien * 28 / 90), round(100 * truoc / max(hien * 28 / 90, 1), 2), vt])

# 16 tháng, tăng dần có mùa
with open(RA / "theo-thang.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["thang", "clicks", "impressions", "ctr", "position"])
    y, m = 2025, 7
    base = 380
    for i in range(16):
        c = int(base * (1 + 0.045 * i) * random.uniform(0.9, 1.1))
        h = int(c / random.uniform(0.022, 0.03))
        w.writerow([f"{y}-{m:02d}", c, h, round(100 * c / h, 2), round(random.uniform(15, 19) - i * 0.15, 1)])
        m += 1
        if m > 12:
            y, m = y + 1, 1
print("Đã tạo dữ liệu mẫu tại", RA)
