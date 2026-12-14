# -*- coding: utf-8 -*-
"""Kiểm schema phan-tich/<clip>.json do mô hình viết, rồi gộp thành ban-text-source.md và thêm cột vào so-source.csv.

    python gop.py kiem [<tên-clip> ...]     chỉ kiểm, in lỗi cụ thể để sửa (mặc định mọi file phan-tich/*.json)
    python gop.py gop                       kiểm rồi gộp (từ chối nếu còn lỗi)
"""
import argparse
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, doc_json
import quet_so

GOC = ["sau-lung", "ben-hong", "phia-truoc", "tren-cao", "goc-thap", "can-chan", "canh-rong", "tu-quay"]
DONG = ["chay", "di-bo", "dung-im", "canh-tinh"]
SANG = ["toi", "vua", "sang"]
LY_DO = ["mo", "rung", "cam-dien-thoai", "dung-im-gio-tay", "chan-dat", "bien-so", "so-dien-thoai", "tay-che-may",
         "ao-rong", "toi", "nguoi-la-sat-may", "khac"]
DOAN_TOI_DA = 20.0
LECH = 0.8


def kiem_clip(ten, du_an):
    """Trả (danh_sách_lỗi, danh_sách_cảnh_báo)."""
    loi, bao = [], []
    f = du_an / "phan-tich" / (ten + ".json")
    try:
        j = doc_json(f)
    except Loi as e:
        return [str(e)], []
    do_f = du_an / "phan-tich" / (ten + ".do.json")
    luoi_f = du_an / "phan-tich" / "luoi" / ten / "muc-luc.json"
    if not do_f.exists() or not luoi_f.exists():
        return ["Chưa có lưới/số đo của clip này. Chạy: python luoi.py %s rồi XEM từng ảnh lưới." % ten], []
    do = doc_json(do_f)
    ml = doc_json(luoi_f)
    dai = float(do["thoi_luong"])
    if j.get("clip") != ten:
        loi.append("Trường clip phải là \"%s\" (đang là %r)." % (ten, j.get("clip")))
    if j.get("so_anh_luoi_da_xem") != ml["so_anh"]:
        loi.append("so_anh_luoi_da_xem phải bằng %d (số ảnh lưới thật của clip; đang là %r). Hãy MỞ XEM hết các ảnh trong phan-tich/luoi/%s rồi điền đúng số." % (ml["so_anh"], j.get("so_anh_luoi_da_xem"), ten))
    ds = j.get("doan")
    if not isinstance(ds, list) or not ds:
        loi.append("Thiếu mảng doan (danh sách đoạn giây).")
        return loi, bao
    ds = sorted([d for d in ds if isinstance(d, dict)], key=lambda d: d.get("tu", 0) if isinstance(d.get("tu"), (int, float)) else 0)
    cur = 0.0
    for i, d in enumerate(ds, 1):
        ma = "doan %d" % i
        for k in ("tu", "den"):
            if not isinstance(d.get(k), (int, float)) or isinstance(d.get(k), bool):
                loi.append("%s: %s phải là số giây." % (ma, k))
        if any("%s: %s phải" % (ma, k) in x for x in loi for k in ("tu", "den")):
            continue
        ma = "doan %d (%.1f–%.1fs)" % (i, d["tu"], d["den"])
        if d["den"] <= d["tu"]:
            loi.append("%s: den phải lớn hơn tu." % ma)
            continue
        if d["den"] - d["tu"] > DOAN_TOI_DA:
            loi.append("%s dài hơn %d giây: chia nhỏ theo chỗ cảnh/chuyển động đổi." % (ma, DOAN_TOI_DA))
        if d["tu"] > cur + LECH:
            loi.append("%s: hở từ %.1fs đến %.1fs, chưa mô tả. Các đoạn phải phủ kín clip." % (ma, cur, d["tu"]))
        if d["tu"] < cur - LECH:
            loi.append("%s: chồng lên đoạn trước (đoạn trước kết thúc ở %.1fs)." % (ma, cur))
        cur = max(cur, d["den"])
        if not isinstance(d.get("canh"), str) or not (8 <= len(d["canh"]) <= 200):
            loi.append("%s: canh phải là câu mô tả 8–200 ký tự (cảnh gì, ở đâu, ánh sáng)." % ma)
        if d.get("goc_may") not in GOC:
            loi.append("%s: goc_may phải là một trong %s (đang là %r)." % (ma, GOC, d.get("goc_may")))
        if d.get("chuyen_dong") not in DONG:
            loi.append("%s: chuyen_dong phải là một trong %s (đang là %r)." % (ma, DONG, d.get("chuyen_dong")))
        if d.get("do_sang") not in SANG:
            loi.append("%s: do_sang phải là một trong %s (đang là %r)." % (ma, SANG, d.get("do_sang")))
        for k in ("co_nguoi", "co_mat", "dung_duoc", "cu_chi_tay"):
            if not isinstance(d.get(k), bool):
                loi.append("%s: %s phải là true hoặc false%s." % (ma, k, " (cu_chi_tay: true nếu trong đoạn người giơ tay, vẫy tay, chỉ tay, dang tay; xem lại ảnh lưới từng ô)" if k == "cu_chi_tay" else ""))
        ly = d.get("ly_do_loai")
        if not isinstance(ly, list) or any(x not in LY_DO for x in ly):
            loi.append("%s: ly_do_loai phải là danh sách gồm các giá trị trong %s (đoạn dùng được thì để [])." % (ma, LY_DO))
            continue
        if d.get("dung_duoc") is True and ly:
            loi.append("%s: dung_duoc=true nhưng ly_do_loai không rỗng %s. Hoặc đổi dung_duoc=false, hoặc bỏ lý do." % (ma, ly))
        if d.get("dung_duoc") is False and not ly:
            loi.append("%s: dung_duoc=false thì phải ghi ly_do_loai (ít nhất 1 lý do trong danh sách)." % ma)
        if "khac" in ly and len(str(d.get("ghi_chu", ""))) < 5:
            loi.append("%s: ly do 'khac' phải kèm ghi_chu ≥ 5 ký tự." % ma)
        if d.get("co_mat") is True and d.get("co_nguoi") is False:
            loi.append("%s: co_mat=true mà co_nguoi=false (vô lý)." % ma)
        # đối chiếu số đo máy
        gs = [g for g in do["giay"] if d["tu"] - 0.5 <= g["t"] < d["den"]]
        if gs:
            sang = sum(g["sang"] for g in gs) / len(gs)
            if d.get("do_sang") == "sang" and sang < 60:
                loi.append("%s: bạn ghi do_sang=sang nhưng máy đo độ sáng trung bình chỉ %.0f/255 (tối). Xem lại ảnh lưới giây %d–%d." % (ma, sang, d["tu"], d["den"]))
            if d.get("do_sang") == "toi" and sang > 140:
                loi.append("%s: bạn ghi do_sang=toi nhưng máy đo độ sáng %.0f/255 (rất sáng). Xem lại ảnh lưới." % (ma, sang))
            if d.get("co_mat") is True and sum(g["so_mat"] for g in gs) == 0:
                bao.append("%s: ghi co_mat=true nhưng máy không dò thấy mặt (máy hay sót, chỉ nhắc xem lại)." % ma)
            if d.get("dung_duoc") is True and "mo" not in ly:
                net = sum(g["net"] for g in gs) / len(gs)
                if net < 8:
                    bao.append("%s: dung_duoc=true nhưng độ nét đo được rất thấp (%.1f). Xem lại có mờ không." % (ma, net))
    if cur < dai - 1.0:
        loi.append("Các đoạn mới phủ tới %.1fs nhưng clip dài %.1fs: mô tả nốt phần còn lại." % (cur, dai))
    if cur > dai + 1.0:
        loi.append("Đoạn cuối kết thúc ở %.1fs vượt độ dài clip %.1fs." % (cur, dai))
    loi_f = du_an / "phan-tich" / (ten + ".loi.json")
    if loi_f.exists():
        lj = doc_json(loi_f)
        if lj.get("co_loi_noi") and not any(d.get("goc_may") == "tu-quay" or d.get("co_mat") for d in ds if isinstance(d, dict)):
            bao.append("Clip có lời nói thật nhưng không đoạn nào ghi co_mat/tu-quay: kiểm lại.")
    return loi, bao


def danh_sach(du_an, chon):
    if chon:
        return chon
    return sorted(p.name[:-5] for p in (du_an / "phan-tich").glob("*.json") if not p.name.startswith(".") and not p.name.endswith((".loi.json", ".do.json")))


def gop(du_an, ds):
    rows = quet_so.doc(du_an)
    theo = {r["ten"]: r for r in rows}
    md = ["# Bản text của source", "", "Sinh tự động từ phan-tich/*.json. Mỗi dòng là một đoạn giây đã được xem bằng mắt. Dùng bảng này để chọn cảnh khi dựng, không cần mở lại video.", ""]
    for ten in ds:
        j = doc_json(du_an / "phan-tich" / (ten + ".json"))
        r = theo.get(ten, {})
        tot = sum(d["den"] - d["tu"] for d in j["doan"] if d["dung_duoc"])
        bi = sum(d["den"] - d["tu"] for d in j["doan"] if not d["dung_duoc"])
        md.append("## %s" % ten)
        md.append("")
        md.append("Ngày quay %s %s · dài %ss · %s · %s fps · tiếng nói (sổ): %s · dùng được %.0fs, bị loại %.0fs" % (
            r.get("ngay_quay", "?"), r.get("gio_quay", ""), r.get("thoi_luong_giay", j.get("thoi_luong_giay", "")), r.get("do_phan_giai", "?"), r.get("fps", "?"), r.get("co_tieng_noi", "?"), tot, bi))
        md.append("")
        md.append("| Giây | Cảnh | Góc máy | Chuyển động | Mặt | Sáng | Dùng được | Lý do loại | Tay |")
        md.append("|---|---|---|---|---|---|---|---|---|")
        for d in sorted(j["doan"], key=lambda x: x["tu"]):
            md.append("| %.1f–%.1f | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                d["tu"], d["den"], d["canh"].replace("|", "/"), d["goc_may"], d["chuyen_dong"], "có" if d["co_mat"] else "không",
                d["do_sang"], "CÓ" if d["dung_duoc"] else "không", ", ".join(d["ly_do_loai"]) or "", "GIƠ/VẪY TAY: tránh" if d.get("cu_chi_tay") else ""))
        lf = du_an / "phan-tich" / (ten + ".loi.json")
        so_ky_tu = 0
        if lf.exists():
            lj = doc_json(lf)
            ok = [c for c in lj["cau"] if not c["nghi_bia"]]
            so_ky_tu = sum(len(c["chu"]) for c in ok)
            if ok:
                md.append("")
                md.append("Lời nói (câu bịa đã loại; từ nghi sai đánh dấu [?]):")
                md.append("")
                for c in ok:
                    chu = c["chu"]
                    for t in c["tu_nghi_van"]:
                        chu = chu.replace(t, t + "[?]", 1)
                    md.append("- `%s` %.1f–%.1fs: %s" % (c["id"], c["tu"], c["den"], chu))
            if lj["so_cau_nghi_bia"]:
                md.append("")
                md.append("Đã loại %d câu nghi bịa: %s" % (lj["so_cau_nghi_bia"], "; ".join("%.0f-%.0fs" % (c["tu"], c["den"]) for c in lj["cau"] if c["nghi_bia"])))
        md.append("")
        if ten in theo:
            gc = {}
            for d in j["doan"]:
                gc[d["goc_may"]] = gc.get(d["goc_may"], 0) + d["den"] - d["tu"]
            theo[ten].update({"da_phan_tich": "co", "so_doan": len(j["doan"]), "giay_dung_duoc": round(tot, 1), "giay_bi_loai": round(bi, 1),
                              "goc_may_chinh": max(gc, key=gc.get), "loi_noi_ky_tu": so_ky_tu})
    (du_an / "ban-text-source.md").write_text("\n".join(md), encoding="utf-8")
    if rows:
        quet_so.ghi(du_an, rows, ["da_phan_tich", "so_doan", "giay_dung_duoc", "giay_bi_loai", "goc_may_chinh", "loi_noi_ky_tu"])
    print("Đã ghi ban-text-source.md (%d clip) và thêm cột vào so-source.csv." % len(ds))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lenh", choices=["kiem", "gop"])
    ap.add_argument("clips", nargs="*")
    ap.add_argument("--du-an")
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    ds = danh_sach(du_an, a.clips)
    if not ds:
        raise Loi("Chưa có phan-tich/<clip>.json nào để kiểm.")
    co_loi = False
    for ten in ds:
        loi, bao = kiem_clip(ten, du_an)
        if loi:
            co_loi = True
            print("SAI %s (%d lỗi): sửa phan-tich/%s.json" % (ten, len(loi), ten))
            for i, l in enumerate(loi, 1):
                print("  %d. %s" % (i, l))
        else:
            print("ĐÚNG %s" % ten)
        for b in bao:
            print("  chú ý: %s" % b)
    if co_loi:
        raise Loi("Còn lỗi ở phan-tich. Sửa theo từng dòng rồi chạy lại, không tự đổi script.")
    if a.lenh == "gop":
        gop(du_an, ds)


if __name__ == "__main__":
    chung.bat_loi(main)
