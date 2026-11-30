#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phân tích dữ liệu Search Console đã kéo về CSV (bằng gsc.py, hoặc tự xuất): tìm cơ hội nhanh, trang tụt hạng,
từ khoá bị hai trang tranh nhau và ước trần traffic. Chạy offline, chỉ dùng thư viện chuẩn.

    python phan_tich.py --thu-muc du-lieu-gsc [--top 10] [--ra bao-cao]

Tệp đọc từ --thu-muc (cột: query, page, clicks, impressions, ctr, position; ctr là phần trăm):
  truy-van-trang-90.csv   từ khoá x trang, 90 ngày     (bắt buộc)
  trang-90.csv            theo trang, 90 ngày          (để tính hệ số bù từ khoá ẩn)
  truy-van-90.csv         theo từ khoá, 90 ngày        (để tính hệ số bù từ khoá ẩn)
  trang-ky-nay.csv, trang-ky-truoc.csv   hai kỳ 28 ngày liền nhau (để tìm trang tụt)
  theo-thang.csv          theo tháng, tối đa 16 tháng  (để xem xu hướng)
Thiếu tệp nào thì bỏ mục tương ứng, không báo lỗi.

Ra (trong --ra): bao-cao.md, co-hoi-nhanh.csv, sua-tieu-de.csv, trang-tut.csv, tranh-nhau-tu-khoa.csv
"""
import argparse
import csv
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from collections import defaultdict
from pathlib import Path

try:    # đối chiếu cột ctr với click / hiển thị
    from mo_rong_chung import doi_chieu_ctr
except ImportError:
    doi_chieu_ctr = None

# Giả định mặc định khi web chưa đủ dữ liệu để tự đo (CTR theo nhóm vị trí, đơn vị phần trăm). Chỉ là điểm xuất phát.
CTR_MAC_DINH = {"1-3": 18.0, "4-5": 6.0, "6-10": 2.5, "11-20": 0.8}
NHOM_VI_TRI = [("1-3", 0, 3.49), ("4-5", 3.5, 5.49), ("6-10", 5.5, 10.49), ("11-20", 10.5, 20.49)]


def doc_csv(duong):
    p = Path(duong)
    if not p.exists():
        return None
    with open(p, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        hang = []
        for so_dong, row in enumerate(r, 2):
            try:
                d = {k: row[k] for k in row}
                d["_dong"] = so_dong
                for k in ("clicks", "impressions"):
                    d[k] = int(float(row.get(k) or 0))
                for k in ("ctr", "position"):
                    d[k] = float(row.get(k) or 0)
                hang.append(d)
            except (ValueError, TypeError):
                continue
        if doi_chieu_ctr and "ctr" in (r.fieldnames or []):
            for c in doi_chieu_ctr(hang, p.name):
                print("CẢNH BÁO: " + c, file=sys.stderr)
    return hang


def nhom_vi_tri(p):
    for ten, lo, hi in NHOM_VI_TRI:
        if lo <= p <= hi:
            return ten
    return None


def gop_tu_khoa(rows):
    """Gộp theo từ khoá (cộng các trang). Vị trí = trung bình có trọng số hiển thị.
    Trả dict query -> {clicks, impressions, position, trang: {page: (clicks, impressions, position)}}"""
    tk = {}
    for r in rows:
        d = tk.setdefault(r["query"], {"clicks": 0, "impressions": 0, "ph": 0.0, "trang": {}})
        d["clicks"] += r["clicks"]
        d["impressions"] += r["impressions"]
        d["ph"] += r["position"] * r["impressions"]
        d["trang"][r["page"]] = (r["clicks"], r["impressions"], r["position"])
    for d in tk.values():
        d["position"] = d["ph"] / d["impressions"] if d["impressions"] else 0
        d["ctr"] = 100 * d["clicks"] / d["impressions"] if d["impressions"] else 0
        d["trang_chinh"] = max(d["trang"].items(), key=lambda x: x[1][1])[0]
    return tk


def do_ctr_cua_web(tk, toi_thieu_tu=30, toi_thieu_hien_thi=1000):
    """CTR thật theo nhóm vị trí của chính website. Trả (dict, dict nguồn: 'đo' hoặc 'giả định')."""
    tong = defaultdict(lambda: [0, 0, 0])
    for d in tk.values():
        n = nhom_vi_tri(d["position"])
        if n:
            tong[n][0] += d["clicks"]
            tong[n][1] += d["impressions"]
            tong[n][2] += 1
    ctr, nguon = {}, {}
    for ten, _, _ in NHOM_VI_TRI:
        c, h, so = tong[ten]
        if so >= toi_thieu_tu and h >= toi_thieu_hien_thi:
            ctr[ten], nguon[ten] = 100 * c / h, f"đo trên {so} từ khoá"
        else:
            ctr[ten], nguon[ten] = CTR_MAC_DINH[ten], "giả định mặc định (chưa đủ dữ liệu để đo)"
    return ctr, nguon


def tim_co_hoi(tk, ctr_top3, hien_thi_min, vt_tu, vt_den):
    ra = []
    for q, d in tk.items():
        if d["impressions"] >= hien_thi_min and vt_tu <= d["position"] <= vt_den:
            tang = d["impressions"] * max(ctr_top3 - d["ctr"], 0) / 100
            ra.append({"tu_khoa": q, "trang": d["trang_chinh"], "vi_tri": round(d["position"], 1), "hien_thi": d["impressions"],
                       "click": d["clicks"], "ctr_%": round(d["ctr"], 2), "them_click_neu_len_top3_moi_90_ngay": round(tang)})
    ra.sort(key=lambda x: -x["them_click_neu_len_top3_moi_90_ngay"])
    return ra


def tim_sua_tieu_de(rows, hien_thi_min, ctr_toi_da, ctr_theo_nhom):
    ra = []
    for r in rows:
        if r["impressions"] >= hien_thi_min and r["position"] <= 10.49 and r["ctr"] < ctr_toi_da:
            n = nhom_vi_tri(r["position"]) or "6-10"
            muc_tieu = ctr_theo_nhom.get(n, 0)
            tang = r["impressions"] * max(muc_tieu - r["ctr"], 0) / 100
            ra.append({"tu_khoa": r["query"], "trang": r["page"], "vi_tri": round(r["position"], 1), "hien_thi": r["impressions"],
                       "click": r["clicks"], "ctr_%": round(r["ctr"], 2), "ctr_trung_binh_nhom_vi_tri_%": round(muc_tieu, 2),
                       "them_click_neu_dat_ctr_nhom": round(tang)})
    ra.sort(key=lambda x: -x["them_click_neu_dat_ctr_nhom"])
    return ra


def tim_tranh_nhau(tk, ty_le_toi_thieu=0.15, hien_thi_toi_thieu=20):
    ra = []
    for q, d in tk.items():
        quan_trong = [(p, v) for p, v in d["trang"].items()
                      if v[1] >= max(hien_thi_toi_thieu, ty_le_toi_thieu * d["impressions"])]
        if len(quan_trong) >= 2 and d["impressions"] >= 100:
            quan_trong.sort(key=lambda x: -x[1][1])
            ra.append({"tu_khoa": q, "hien_thi": d["impressions"], "so_trang_tranh": len(quan_trong),
                       "cac_trang": " ; ".join(f"{p} (vị trí {v[2]:.1f}, hiển thị {v[1]}, click {v[0]})" for p, v in quan_trong)})
    ra.sort(key=lambda x: -x["hien_thi"])
    return ra


def tim_trang_tut(nay, truoc, giam_pct, click_truoc_min):
    t = {r["page"]: r for r in truoc}
    ra = []
    for r in nay:
        b = t.get(r["page"])
        if not b or b["clicks"] < click_truoc_min:
            continue
        giam = 100 * (b["clicks"] - r["clicks"]) / b["clicks"]
        if giam >= giam_pct:
            ra.append({"trang": r["page"], "click_ky_truoc": b["clicks"], "click_ky_nay": r["clicks"],
                       "giam_%": round(giam, 1), "vi_tri_truoc": round(b["position"], 1), "vi_tri_nay": round(r["position"], 1),
                       "doi_vi_tri": round(r["position"] - b["position"], 1)})
    ra.sort(key=lambda x: -(x["click_ky_truoc"] - x["click_ky_nay"]))
    return ra


def ghi_csv(duong, hang):
    if not hang:
        return
    with open(duong, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(hang[0].keys()))
        w.writeheader()
        w.writerows(hang)


def bang_md(hang, cot, nhan, toi_da):
    if not hang:
        return "_Không có dòng nào._\n"
    dong = ["| " + " | ".join(nhan) + " |", "|" + "|".join("---" for _ in nhan) + "|"]
    for h in hang[:toi_da]:
        dong.append("| " + " | ".join(str(h[c]).replace("|", "/") for c in cot) + " |")
    return "\n".join(dong) + "\n"


def ngan(url, n=48):
    d = url.replace("https://", "").replace("http://", "")
    return d if len(d) <= n else d[:n - 1] + "…"


def main():
    ap = argparse.ArgumentParser(description="Phân tích dữ liệu Search Console đã kéo về CSV")
    ap.add_argument("--thu-muc", required=True, help="thư mục chứa các CSV (kết quả của gsc.py keo)")
    ap.add_argument("--ra", default="bao-cao", help="thư mục ghi báo cáo")
    ap.add_argument("--top", type=int, default=10, help="số dòng hiện trong bảng của báo cáo (mặc định 10)")
    ap.add_argument("--hien-thi-toi-thieu", type=int, default=100, help="bỏ từ khoá hiển thị ít hơn mức này trong 90 ngày")
    ap.add_argument("--vi-tri-tu", type=float, default=4, help="cơ hội nhanh: vị trí từ")
    ap.add_argument("--vi-tri-den", type=float, default=20, help="cơ hội nhanh: vị trí đến")
    ap.add_argument("--ctr-thap", type=float, default=2.0, help="CTR (phần trăm) dưới mức này ở vị trí top 10 thì nên sửa tiêu đề")
    ap.add_argument("--giam-toi-thieu", type=float, default=30, help="trang tụt hạng: giảm click tối thiểu (phần trăm)")
    ap.add_argument("--click-truoc-toi-thieu", type=int, default=10, help="trang tụt hạng: click kỳ trước tối thiểu")
    ap.add_argument("--ty-le", default="0.06,0.15,0.30",
                    help="tỉ lệ đạt được so với trần, ba kịch bản thận trọng,vừa,tích cực (giả định, chỉnh theo kinh nghiệm của bạn)")
    a = ap.parse_args()

    d = Path(a.thu_muc)
    rows = doc_csv(d / "truy-van-trang-90.csv")
    if not rows:
        sys.exit(f"Không thấy hoặc rỗng: {d / 'truy-van-trang-90.csv'}")
    try:
        ty_le = [float(x) for x in a.ty_le.split(",")]
        assert len(ty_le) == 3
    except (ValueError, AssertionError):
        sys.exit("--ty-le phải gồm 3 số cách nhau bằng dấu phẩy, ví dụ 0.06,0.15,0.30")

    tk = gop_tu_khoa(rows)
    ctr, nguon_ctr = do_ctr_cua_web(tk)
    co_hoi = tim_co_hoi(tk, ctr["1-3"], a.hien_thi_toi_thieu, a.vi_tri_tu, a.vi_tri_den)
    sua = tim_sua_tieu_de(rows, a.hien_thi_toi_thieu, a.ctr_thap, ctr)
    tranh = tim_tranh_nhau(tk)
    nay, truoc = doc_csv(d / "trang-ky-nay.csv"), doc_csv(d / "trang-ky-truoc.csv")
    tut = tim_trang_tut(nay, truoc, a.giam_toi_thieu, a.click_truoc_toi_thieu) if nay and truoc else []
    thang = doc_csv(d / "theo-thang.csv")
    trang90, tv90 = doc_csv(d / "trang-90.csv"), doc_csv(d / "truy-van-90.csv")

    # hệ số bù từ khoá ẩn: Search Console giấu từ khoá hiếm nên tổng click theo trang luôn lớn hơn theo từ khoá
    he_so = 1.0
    if trang90 and tv90:
        ct, cq = sum(r["clicks"] for r in trang90), sum(r["clicks"] for r in tv90)
        if cq > 0:
            he_so = max(ct / cq, 1.0)
    click_hien_tai = sum(r["clicks"] for r in trang90) if trang90 else sum(r["clicks"] for r in rows)
    tang_tong = sum(x["them_click_neu_len_top3_moi_90_ngay"] for x in co_hoi) * he_so

    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    ghi_csv(ra / "co-hoi-nhanh.csv", co_hoi)
    ghi_csv(ra / "sua-tieu-de.csv", sua)
    ghi_csv(ra / "trang-tut.csv", tut)
    ghi_csv(ra / "tranh-nhau-tu-khoa.csv", tranh)

    md = ["# Báo cáo Search Console\n",
          f"Nguồn: `{a.thu_muc}` · {len(tk)} từ khoá, {len({r['page'] for r in rows})} trang trong 90 ngày.\n"]
    if thang:
        md.append("## Xu hướng theo tháng\n")
        gan = thang[-6:]
        dong = ["| Tháng | Click | Hiển thị | CTR % | Vị trí TB |", "|---|---|---|---|---|"]
        for t in gan:
            dong.append(f"| {t['thang']} | {t['clicks']:,} | {t['impressions']:,} | {t['ctr']} | {t['position']} |")
        md.append("\n".join(dong) + "\n")
        if len(thang) >= 3:
            md.append(f"_Tháng đầu và tháng cuối có thể chưa đủ ngày; so sánh các tháng nguyên vẹn với nhau. "
                      f"Tổng {len(thang)} tháng dữ liệu._\n")
    md.append("## CTR thật của website theo nhóm vị trí\n")
    md.append("| Nhóm vị trí | CTR % | Nguồn |\n|---|---|---|\n" +
              "\n".join(f"| {k} | {ctr[k]:.2f} | {nguon_ctr[k]} |" for k in ctr) + "\n")
    md.append("_Dùng CTR đo trên chính website làm mốc, không dùng bảng CTR chung của người khác. "
              "Dòng \"giả định mặc định\" nghĩa là web chưa đủ dữ liệu, con số chỉ là điểm xuất phát._\n")

    md.append(f"## {a.top} cơ hội nhanh nhất (vị trí {a.vi_tri_tu:g} đến {a.vi_tri_den:g}, hiển thị từ {a.hien_thi_toi_thieu})\n")
    md.append("Sắp theo số click có thể thêm nếu từ khoá lên top 3 (hiển thị x chênh lệch CTR so với CTR top 3 của chính web).\n")
    md.append(bang_md([dict(x, trang=ngan(x["trang"])) for x in co_hoi],
                      ["tu_khoa", "trang", "vi_tri", "hien_thi", "click", "ctr_%", "them_click_neu_len_top3_moi_90_ngay"],
                      ["Từ khoá", "Trang", "Vị trí", "Hiển thị", "Click", "CTR %", "Thêm click / 90 ngày"], a.top))
    md.append(f"Tổng {len(co_hoi)} cơ hội. Danh sách đầy đủ: `co-hoi-nhanh.csv`.\n")

    md.append("## Vị trí tốt nhưng ít người bấm: nên sửa tiêu đề và mô tả\n")
    md.append(f"Từ khoá ở top 10, CTR dưới {a.ctr_thap:g}%.\n")
    md.append(bang_md([dict(x, trang=ngan(x["trang"])) for x in sua],
                      ["tu_khoa", "trang", "vi_tri", "hien_thi", "click", "ctr_%", "them_click_neu_dat_ctr_nhom"],
                      ["Từ khoá", "Trang", "Vị trí", "Hiển thị", "Click", "CTR %", "Thêm click nếu đạt CTR nhóm"], a.top))

    md.append("## Trang tụt hạng (so hai kỳ 28 ngày liền nhau)\n")
    if tut:
        md.append(bang_md([dict(x, trang=ngan(x["trang"])) for x in tut],
                          ["trang", "click_ky_truoc", "click_ky_nay", "giam_%", "vi_tri_truoc", "vi_tri_nay"],
                          ["Trang", "Click kỳ trước", "Click kỳ này", "Giảm %", "Vị trí trước", "Vị trí nay"], a.top))
    else:
        md.append("_Không có trang nào giảm từ " + f"{a.giam_toi_thieu:g}% trở lên (hoặc thiếu tệp hai kỳ)._\n")

    md.append("## Hai trang cùng tranh một từ khoá\n")
    md.append("Cả hai trang đều hiển thị đáng kể cho cùng từ khoá: chọn một trang gánh, trang kia đổi từ khoá hoặc gộp "
              "(chỉ gộp khi trang kia kém hơn rõ rệt; xem bước kiểm bằng mắt trong SKILL.md).\n")
    md.append(bang_md(tranh, ["tu_khoa", "hien_thi", "so_trang_tranh", "cac_trang"],
                      ["Từ khoá", "Hiển thị", "Số trang", "Các trang"], a.top))

    md.append("## Ước trần traffic (90 ngày)\n")
    md.append(f"- Click hiện tại (90 ngày, theo trang): **{click_hien_tai:,}**\n"
              f"- Hệ số bù từ khoá ẩn (tổng click theo trang / tổng click theo từ khoá): **{he_so:.2f}**\n"
              f"- Click có thể thêm nếu mọi cơ hội ở trên lên top 3 (trần lý thuyết, đã nhân hệ số bù): **{tang_tong:,.0f}**\n")
    md.append("| Kịch bản | Tỉ lệ đạt trần | Click thêm / 90 ngày | Click thêm / tháng |\n|---|---|---|---|")
    for ten, t in zip(("Thận trọng", "Vừa", "Tích cực"), ty_le):
        md.append(f"| {ten} | {t * 100:.0f}% | {tang_tong * t:,.0f} | {tang_tong * t / 3:,.0f} |")
    md.append("\n_Tỉ lệ đạt trần (6, 15, 30 phần trăm) là giả định xuất phát, chỉnh bằng `--ty-le` theo kinh nghiệm thật của bạn "
              "(web mới, ít liên kết ngoài thì hạ thấp). Trần thật còn tuỳ lượt tìm của từ khoá và đối thủ; đây là ước lượng, không phải cam kết. "
              "Kết quả thường đến chậm vài tuần đến vài tháng sau khi sửa trang._\n")

    (ra / "bao-cao.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nĐã ghi vào {ra}/: bao-cao.md, co-hoi-nhanh.csv, sua-tieu-de.csv, trang-tut.csv, tranh-nhau-tu-khoa.csv")


if __name__ == "__main__":
    main()
