#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Báo cáo so nhãn của máy với nhãn gán tay. Chỉ dùng thư viện chuẩn, không gọi mạng, không cần khoá.

Đầu vào:
  --may  tệp kết quả của lệnh thu hoặc chay (cột ma_dong, nhan, do_chac, can_doc_lai; nếu chạy hai bậc còn nhan_re, nhan_xin...)
  --tay  tệp CSV nhãn tay: cột ma_dong (số thứ tự dòng dữ liệu 1..N của tệp vào) và cột nhãn tay (mặc định nhan_tay,
         đổi bằng --cot-nhan-tay "tên cột"). Không có ma_dong thì ghép theo thứ tự dòng khi số dòng bằng nhau và nội dung
         (--cot) khớp từng dòng. Có thể bỏ --tay nếu nhãn tay đã nằm sẵn trong tệp kết quả (chay giữ nguyên các cột gốc)
Đầu ra (trong thư mục --ra, mặc định bao-cao):
  bao-cao.md          báo cáo đọc được
  tong-quat.csv       tỉ lệ trùng chung, cỡ mẫu, khoảng tin cậy
  nham-lan.csv        bảng nhầm lẫn nhãn tay (hàng) x nhãn máy (cột)
  tung-nhan.csv       độ đúng và độ phủ từng nhãn
  theo-do-chac.csv    tỉ lệ trùng tách theo mức chắc chắn máy tự báo
  hai-model.csv       (chỉ khi có hai model) so từng model với nhãn tay
  dong-lech.csv       các dòng lệch, xếp theo cặp nhãn hay nhầm nhất

Ví dụ:
  python bao_cao.py --may ket-qua-thu.csv --tay mau-thu-gan-tay.csv --cot binh_luan --ra bao-cao
"""
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill (đặt trước mọi import khác)
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import csv
import math
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

Z95 = 1.96
THU_TU_DO_CHAC = ["chac", "kha_chac", "luong_chung"]
TEN_DO_CHAC = {"chac": "chắc", "kha_chac": "khá chắc", "luong_chung": "lưng chừng"}


def wilson(k, n, z=Z95):
    """Khoảng tin cậy Wilson cho tỉ lệ k/n. Trả (thấp, cao); n = 0 thì (None, None)."""
    if n <= 0:
        return None, None
    p = k / n
    mau = 1 + z * z / n
    tam = (p + z * z / (2 * n)) / mau
    le = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / mau
    return max(0.0, tam - le), min(1.0, tam + le)


def pc(x, nd=1):
    return "n/a" if x is None else f"{100 * x:.{nd}f}%"


def doc_csv(p):
    p = Path(p)
    if not p.exists():
        sys.exit(f"Không thấy tệp: {p}")
    with open(p, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        hang = list(r)
        return (r.fieldnames or []), hang


def ghi_csv(duong, cot, hang):
    with open(duong, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot)
        w.writeheader()
        w.writerows(hang)


def nhan_xet_mau(n):
    if n < 30:
        return f"Mẫu rất nhỏ (n={n} dưới 30): số này chỉ là ước lượng thô, khoảng tin cậy rất rộng, đừng dựa vào nó để kết luận chắc."
    if n < 100:
        return f"Mẫu nhỏ (n={n} dưới 100): số này chỉ là ước lượng, khoảng tin cậy còn rộng."
    return f"Cỡ mẫu n={n}: đủ để ước lượng, vẫn nên đọc kèm khoảng tin cậy."


def bang_md(tieu_de, hang):
    d = ["| " + " | ".join(str(x) for x in tieu_de) + " |", "|" + "|".join("---" for _ in tieu_de) + "|"]
    for h in hang:
        d.append("| " + " | ".join(str(x) for x in h) + " |")
    return "\n".join(d)


def so_trung(cap):
    """cap: list[(tay, may)] -> (k trùng, n)."""
    return sum(1 for t, m in cap if t == m), len(cap)


def dong_tong(ten, k, n):
    lo, hi = wilson(k, n)
    return {"nhom": ten, "so_dong": n, "trung": k, "ti_le": "" if n == 0 else f"{k / n:.4f}",
            "tin_cay_thap": "" if lo is None else f"{lo:.4f}", "tin_cay_cao": "" if hi is None else f"{hi:.4f}"}


def chuan(t):
    """Chuẩn hoá để so tên cột và nhãn: gộp dấu cách thừa, không phân biệt hoa thường."""
    return " ".join(unicodedata.normalize("NFC", str(t)).split()).casefold()


def tim_cot(cols, ten):
    k = chuan(ten)
    for c in cols:
        if chuan(c) == k:
            return c
    return None


def nhan_hop_le(a, may_ds, cot_may):
    """Danh sách nhãn hợp lệ: theo --nhom nếu có, không thì các nhãn máy đã gán."""
    if a.nhom and Path(a.nhom).exists():
        ds = []
        for d in Path(a.nhom).read_text(encoding="utf-8-sig").splitlines():
            d = d.strip()
            if d and not d.startswith("#"):
                ds.append(d.partition(":")[0].strip())
        return ds, "theo tệp --nhom"
    ds = set()
    for c in ("nhan", "nhan_re", "nhan_xin"):
        if c in cot_may:
            ds |= {(h.get(c) or "").strip() for h in may_ds}
    ds.discard("")
    return sorted(ds), "không có --nhom nên coi nhãn hợp lệ là các nhãn máy đã gán"


def chay(a):
    cot_may, may_ds = doc_csv(a.may)
    for ten in ("ma_dong", "nhan"):
        if ten not in cot_may:
            sys.exit(f"Tệp {a.may} thiếu cột {ten} (đây có phải kết quả của lệnh thu/chay?). Các cột có: {cot_may}")
    may = {(h.get("ma_dong") or "").strip(): h for h in may_ds}
    if a.cot:
        c = tim_cot(cot_may, a.cot)
        if c is None:
            sys.exit(f"Tệp kết quả không có cột văn bản '{a.cot}'. Các cột có: {cot_may}")
        a.cot = c
    ten_cot_tay = a.cot_nhan_tay or "nhan_tay"
    ghi_chu_ghep = ""
    if a.tay:
        cot_tay, tay_ds = doc_csv(a.tay)
        c_nhan = tim_cot(cot_tay, ten_cot_tay)
        if c_nhan is None:
            sys.exit(f"Tệp {a.tay} thiếu cột nhãn tay '{ten_cot_tay}'. Các cột có: {cot_tay}. Chỉ tên cột bằng --cot-nhan-tay.")
        c_ma = tim_cot(cot_tay, "ma_dong")
        if c_ma:
            tay = {(h.get(c_ma) or "").strip(): (h.get(c_nhan) or "") for h in tay_ds}
        else:
            # không có ma_dong: ghép theo thứ tự dòng, chỉ khi chắc chắn đúng
            if len(tay_ds) == len(may_ds):
                cap_hang = list(zip(may_ds, tay_ds))
            elif a.cot and all((h.get("ma_dong") or "").strip().isdigit() and 1 <= int(h["ma_dong"]) <= len(tay_ds) for h in may_ds):
                cap_hang = [(h, tay_ds[int(h["ma_dong"]) - 1]) for h in may_ds]   # kết quả thử mẫu: ma_dong là số thứ tự dòng của tệp vào
            else:
                sys.exit(f"Tệp {a.tay} không có cột ma_dong và số dòng không khớp: tệp tay {len(tay_ds)} dòng, tệp kết quả {len(may_ds)} dòng. "
                         f"Không ghép bừa. Thêm cột ma_dong (số thứ tự dòng dữ liệu 1..N của tệp vào) vào tệp tay, "
                         f"hoặc đưa --cot để máy kiểm nội dung từng dòng khi ghép.")
            if a.cot:
                c_van = tim_cot(cot_tay, a.cot)
                if c_van is None:
                    sys.exit(f"Tệp {a.tay} không có cột văn bản '{a.cot}' nên không kiểm được việc ghép theo thứ tự dòng. Các cột có: {cot_tay}")
                lech = [(m.get("ma_dong"), (m.get(a.cot) or "").strip(), (t.get(c_van) or "").strip()) for m, t in cap_hang
                        if (m.get(a.cot) or "").strip() != (t.get(c_van) or "").strip()]
                if lech:
                    sys.exit(f"Ghép theo thứ tự dòng bị TỪ CHỐI: nội dung cột '{a.cot}' lệch ở {len(lech)} dòng, không ghép bừa. "
                             + "; ".join(f"dòng {m}: kết quả '{x[:40]}' khác tệp tay '{y[:40]}'" for m, x, y in lech[:8]))
                ghi_chu_ghep = f"Tệp tay không có ma_dong: đã ghép theo thứ tự dòng ({len(cap_hang)} dòng), nội dung cột '{a.cot}' khớp từng dòng."
            else:
                ghi_chu_ghep = (f"Tệp tay không có ma_dong: đã ghép theo thứ tự dòng ({len(cap_hang)} dòng, số dòng bằng nhau) "
                                f"nhưng CHƯA kiểm được nội dung từng dòng vì không có --cot.")
            tay = {(m.get("ma_dong") or "").strip(): (t.get(c_nhan) or "") for m, t in cap_hang}
    else:
        if not a.cot_nhan_tay:
            sys.exit("Cần --tay (tệp nhãn tay) hoặc --cot-nhan-tay (tên cột nhãn tay nằm sẵn trong tệp kết quả).")
        c_nhan = tim_cot(cot_may, a.cot_nhan_tay)
        if c_nhan is None:
            sys.exit(f"Tệp kết quả không có cột nhãn tay '{a.cot_nhan_tay}'. Các cột có: {cot_may}")
        if chuan(c_nhan) in ("nhan", "nhan_re", "nhan_xin", "do_chac", "can_doc_lai"):
            sys.exit(f"Cột '{c_nhan}' là cột của máy, không phải nhãn tay.")
        tay = {(h.get("ma_dong") or "").strip(): (h.get(c_nhan) or "") for h in may_ds}
    co_tay_tho = {i: t for i, t in tay.items() if t.strip()}
    if not co_tay_tho:
        sys.exit("Không có dòng nào có nhãn gán tay (cột nhãn tay còn trống?). Gán tay xong rồi chạy lại.")
    # nhãn tay phải thuộc danh sách nhãn: gõ sai, khác hoa thường, thừa dấu cách thì nêu rõ từng dòng, không tính vào so sánh
    hop_le, nguon_hop_le = nhan_hop_le(a, may_ds, cot_may)
    tra = {chuan(x): x for x in hop_le}
    sai_nhan = []
    for i, t in co_tay_tho.items():
        if t not in hop_le:
            sai_nhan.append((i, t, tra.get(chuan(t))))
    sai_ids = {i for i, _, _ in sai_nhan}
    co_tay = {i: t for i, t in co_tay_tho.items() if i not in sai_ids}
    if sai_nhan:
        print(f"NHÃN TAY KHÔNG THUỘC DANH SÁCH NHÃN ({nguon_hop_le}): {len(sai_nhan)} dòng, KHÔNG tính vào so sánh. Sửa nhãn tay rồi chạy lại:")
        for i, t, g in sai_nhan:
            noi = ((may.get(i) or {}).get(a.cot) or "")[:50] if a.cot else ""
            print(f"  dòng {i}: nhãn tay {t!r}" + (f" (gợi ý: {g})" if g else " (không giống nhãn nào)") + (f"; nội dung: {noi}" if noi else ""))
    if not co_tay:
        sys.exit("Không còn dòng nào có nhãn tay hợp lệ để so.")
    khong_thay = [i for i in co_tay if i not in may]
    chua_gan = [i for i in co_tay if i in may and not (may[i].get("nhan") or "").strip()]
    chung = [i for i in co_tay if i in may and (may[i].get("nhan") or "").strip()]
    if not chung:
        sys.exit("Không có dòng nào có cả nhãn máy và nhãn tay (máy chưa gán dòng nào trong số đã gán tay?).")
    cap = {i: (co_tay[i], may[i]["nhan"].strip()) for i in chung}
    k_tong, n = so_trung(list(cap.values()))

    # thứ tự nhãn
    nhan_ds = []
    if a.nhom and Path(a.nhom).exists():
        for d in Path(a.nhom).read_text(encoding="utf-8-sig").splitlines():
            d = d.strip()
            if d and not d.startswith("#"):
                nhan_ds.append(d.partition(":")[0].strip())
    for x in sorted({v for t, m in cap.values() for v in (t, m)}):
        if x not in nhan_ds:
            nhan_ds.append(x)

    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    md = ["# Báo cáo so nhãn máy với nhãn gán tay", ""]

    # 1. tổng quát
    lo, hi = wilson(k_tong, n)
    md += ["## 1. Tỉ lệ trùng chung", "",
           f"- Số dòng có nhãn gán tay: {len(co_tay_tho)}. Dùng để so: {n}. Bỏ vì máy chưa gán nhãn: {len(chua_gan)}"
           + (f". Không thấy trong tệp kết quả: {len(khong_thay)}" if khong_thay else "") + ".",
           f"- Trùng: {k_tong}/{n} = {pc(k_tong / n)}. Khoảng tin cậy 95% (Wilson): {pc(lo)} đến {pc(hi)}.",
           f"- {nhan_xet_mau(n)}"] + ([f"- {ghi_chu_ghep}"] if ghi_chu_ghep else []) + [""]
    if sai_nhan:
        md += ["### Nhãn tay không thuộc danh sách nhãn (không tính vào so sánh)", "", f"Danh sách nhãn hợp lệ: {nguon_hop_le}. Sửa nhãn tay rồi chạy lại.", "",
               "| mã dòng | nhãn tay đã nhập | gợi ý |", "|---|---|---|"]
        md += [f"| {i} | `{t}` | {g or 'không giống nhãn nào'} |" for i, t, g in sai_nhan]
        md.append("")
        ghi_csv(ra / "nhan-tay-khong-hop-le.csv", ["ma_dong", "nhan_tay_da_nhap", "goi_y"], [{"ma_dong": i, "nhan_tay_da_nhap": t, "goi_y": g or ""} for i, t, g in sai_nhan])
    tong_hang = [dong_tong("tat_ca", k_tong, n)]

    # 2. nhầm lẫn
    dem = Counter(cap.values())
    md += ["## 2. Bảng nhầm lẫn (hàng = nhãn gán tay, cột = nhãn máy)", ""]
    nl_hang = []
    for t in nhan_ds:
        h = {"nhan_tay": t}
        for m in nhan_ds:
            h[m] = dem.get((t, m), 0)
        h["tong"] = sum(dem.get((t, m), 0) for m in nhan_ds)
        nl_hang.append(h)
    md += [bang_md(["tay \\ máy"] + nhan_ds + ["tổng"], [[h["nhan_tay"]] + [h[m] for m in nhan_ds] + [h["tong"]] for h in nl_hang]), ""]
    ghi_csv(ra / "nham-lan.csv", ["nhan_tay"] + nhan_ds + ["tong"], nl_hang)

    # 3. từng nhãn
    md += ["## 3. Độ đúng và độ phủ từng nhãn", "",
           "Độ đúng = trong các dòng máy gán nhãn này, bao nhiêu phần trăm tay cũng gán nhãn này. "
           "Độ phủ = trong các dòng tay gán nhãn này, bao nhiêu phần trăm máy tìm ra.", ""]
    tn_hang, tn_md = [], []
    for x in nhan_ds:
        dung = dem.get((x, x), 0)
        so_tay = sum(dem.get((x, m), 0) for m in nhan_ds)
        so_may = sum(dem.get((t, x), 0) for t in nhan_ds)
        do_dung = dung / so_may if so_may else None
        do_phu = dung / so_tay if so_tay else None
        tn_hang.append({"nhan": x, "so_dong_tay": so_tay, "so_dong_may": so_may, "dung": dung,
                        "do_dung": "" if do_dung is None else f"{do_dung:.4f}", "do_phu": "" if do_phu is None else f"{do_phu:.4f}"})
        tn_md.append([x, so_tay, so_may, dung, f"{pc(do_dung)} ({dung}/{so_may})", f"{pc(do_phu)} ({dung}/{so_tay})"])
    md += [bang_md(["nhãn", "số dòng tay", "số dòng máy", "đúng", "độ đúng", "độ phủ"], tn_md), ""]
    ghi_csv(ra / "tung-nhan.csv", ["nhan", "so_dong_tay", "so_dong_may", "dung", "do_dung", "do_phu"], tn_hang)

    # 4. theo do_chac
    md += ["## 4. Tỉ lệ trùng theo mức chắc chắn máy tự báo (do_chac)", ""]
    theo = defaultdict(list)
    for i in chung:
        dc = (may[i].get("do_chac") or "").strip() or "khong_ro"
        theo[dc].append(cap[i])
    thu_tu = [d for d in THU_TU_DO_CHAC if d in theo] + sorted(d for d in theo if d not in THU_TU_DO_CHAC)
    dc_md, dc_csv = [], []
    for d in thu_tu:
        k, m = so_trung(theo[d])
        lo2, hi2 = wilson(k, m)
        dc_md.append([d, m, k, pc(k / m), f"{pc(lo2)} đến {pc(hi2)}"])
        h = dong_tong(d, k, m)
        dc_csv.append(h)
    md += [bang_md(["do_chac", "số dòng", "trùng", "tỉ lệ trùng", "khoảng tin cậy 95%"], dc_md), ""]
    ghi_csv(ra / "theo-do-chac.csv", ["nhom", "so_dong", "trung", "ti_le", "tin_cay_thap", "tin_cay_cao"], dc_csv)
    if "chac" in theo and "luong_chung" in theo:
        kc, nc = so_trung(theo["chac"])
        kl, nl = so_trung(theo["luong_chung"])
        chenh = 100 * (kc / nc - kl / nl)
        md += [f"Nhận xét: ca máy báo lưng chừng trùng {pc(kl / nl)} ({kl}/{nl}) so với {pc(kc / nc)} ({kc}/{nc}) của ca máy báo chắc, "
               f"chênh {chenh:+.1f} điểm phần trăm" + (" (ca lưng chừng kém hơn, đọc lại chúng là đúng chỗ)" if chenh > 0 else " (ca lưng chừng KHÔNG kém hơn ở mẫu này)")
               + ". Hai nhóm này nhỏ, chỉ nên coi là gợi ý.", ""]
    elif len(theo) > 1:
        md += ["Nhận xét: mẫu này không có đủ cả ca chắc và ca lưng chừng để so.", ""]

    # 5. hai model
    co_hai = "nhan_re" in cot_may and "nhan_xin" in cot_may
    hai_csv = []
    if co_hai:
        md += ["## 5. Hai model: so từng model với nhãn tay", ""]
        re_cap = [(co_tay[i], (may[i].get("nhan_re") or "").strip()) for i in co_tay if i in may and (may[i].get("nhan_re") or "").strip()]
        kre, nre = so_trung(re_cap)
        len_bac = [i for i in chung if (may[i].get("nhan_xin") or "").strip()]
        re_len = [(co_tay[i], (may[i].get("nhan_re") or "").strip()) for i in len_bac if (may[i].get("nhan_re") or "").strip()]
        xin_len = [(co_tay[i], may[i]["nhan_xin"].strip()) for i in len_bac]
        kc2, nc2 = so_trung(list(cap.values()))
        md += [bang_md(["so với nhãn tay", "số dòng", "trùng", "tỉ lệ", "khoảng tin cậy 95%"], [
            ["Model rẻ, mọi dòng rẻ đã gán", nre, kre, pc(kre / nre) if nre else "n/a", " đến ".join(pc(x) for x in wilson(kre, nre))],
            ["Kết quả cuối (rẻ + xịn gộp)", n, k_tong, pc(k_tong / n), f"{pc(lo)} đến {pc(hi)}"]]), ""]
        hai_csv += [dong_tong("re_moi_dong", kre, nre), dong_tong("ket_qua_cuoi", k_tong, n)]
        if len_bac:
            k_r, n_r = so_trung(re_len)
            k_x, n_x = so_trung(xin_len)
            md += [f"Trên {len(len_bac)} dòng đã lên bậc hai (cùng tập dòng, so công bằng):", "",
                   bang_md(["model", "số dòng", "trùng", "tỉ lệ"], [["rẻ", n_r, k_r, pc(k_r / n_r) if n_r else "n/a"],
                                                                     ["xịn", n_x, k_x, pc(k_x / n_x)]]), ""]
            hai_csv += [dong_tong("len_bac_hai_re", k_r, n_r), dong_tong("len_bac_hai_xin", k_x, n_x)]
            dy = [i for i in len_bac if (may[i].get("hai_model_dong_y") or "") == "co"]
            kd = [i for i in len_bac if (may[i].get("hai_model_dong_y") or "") == "khong"]
            if dy or kd:
                dy_dung = sum(1 for i in dy if cap[i][0] == may[i]["nhan_xin"].strip())
                kd_re = sum(1 for i in kd if cap[i][0] == (may[i].get("nhan_re") or "").strip())
                kd_xin = sum(1 for i in kd if cap[i][0] == may[i]["nhan_xin"].strip())
                kd_khong = sum(1 for i in kd if cap[i][0] not in ((may[i].get("nhan_re") or "").strip(), may[i]["nhan_xin"].strip()))
                md += [f"- Hai model đồng ý: {len(dy)} dòng, nhãn đúng với nhãn tay ở {dy_dung} dòng.",
                       f"- Hai model lệch nhau: {len(kd)} dòng; model rẻ đúng {kd_re}, model xịn đúng {kd_xin}, không model nào đúng {kd_khong}.", ""]
                hai_csv += [dong_tong("hai_model_dong_y", dy_dung, len(dy)),
                            dict(dong_tong("hai_model_lech_xin_dung", kd_xin, len(kd)))]
            md += [f"Mẫu có {len(len_bac)} dòng lên bậc hai nên so sánh rẻ với xịn chỉ là ước lượng.", ""]
        else:
            md += ["Không có dòng nào đã gán tay mà lên bậc hai trong mẫu này, nên chưa so được rẻ với xịn.", ""]
        ghi_csv(ra / "hai-model.csv", ["nhom", "so_dong", "trung", "ti_le", "tin_cay_thap", "tin_cay_cao"], hai_csv)

    # 6. dòng lệch theo cặp
    muc_so = "6" if co_hai else "5"
    md += [f"## {muc_so}. Dòng lệch, xếp theo cặp nhãn hay nhầm nhất", ""]
    lech = [i for i in chung if cap[i][0] != cap[i][1]]
    cap_nham = defaultdict(list)
    for i in lech:
        cap_nham[tuple(sorted(cap[i]))].append(i)
    xep = sorted(cap_nham.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    lech_csv = []
    if not lech:
        md += ["Không có dòng nào lệch.", ""]
    for (x, y), ids in xep:
        xy = sum(1 for i in ids if cap[i] == (x, y))
        yx = len(ids) - xy
        md += [f"### Cặp {x} ↔ {y}: {len(ids)} dòng", "",
               f"- tay = {x}, máy = {y}: {xy} dòng. tay = {y}, máy = {x}: {yx} dòng."]
        if len(ids) >= 2:
            md += [f"- Gợi ý: hai nhãn này hay bị lẫn. Đọc lại mô tả của `{x}` và `{y}` trong tệp nhãn, "
                   "làm rõ ranh giới hoặc thêm ví dụ rồi thử lại mẫu mới. Báo cáo chỉ nêu cặp, không tự viết lại nhãn."]
        else:
            md += ["- Chỉ 1 dòng, có thể là nhiễu hoặc nhãn tay chưa chuẩn; chưa đủ để kết luận về mô tả nhãn."]
        md += ["", "| mã dòng | tay | máy | do_chac | cần đọc lại |" + (" nội dung |" if a.cot else ""),
               "|---|---|---|---|---|" + ("---|" if a.cot else "")]
        for i in sorted(ids, key=lambda s: (len(s), s)):
            noi = (may[i].get(a.cot) or "").replace("|", "/").replace("\n", " ")[:80] if a.cot else ""
            md.append(f"| {i} | {cap[i][0]} | {cap[i][1]} | {may[i].get('do_chac', '')} | {'có' if may[i].get('can_doc_lai') == '1' else 'không'} |"
                      + (f" {noi} |" if a.cot else ""))
            lech_csv.append({"cap_nham": f"{x}|{y}", "so_dong_cua_cap": len(ids), "ma_dong": i, "nhan_tay": cap[i][0], "nhan_may": cap[i][1],
                             "do_chac": may[i].get("do_chac", ""), "can_doc_lai": may[i].get("can_doc_lai", ""),
                             "noi_dung": (may[i].get(a.cot) or "") if a.cot else ""})
        md.append("")
    ghi_csv(ra / "dong-lech.csv", ["cap_nham", "so_dong_cua_cap", "ma_dong", "nhan_tay", "nhan_may", "do_chac", "can_doc_lai", "noi_dung"], lech_csv)

    ghi_csv(ra / "tong-quat.csv", ["nhom", "so_dong", "trung", "ti_le", "tin_cay_thap", "tin_cay_cao"], tong_hang)
    md += ["---", "Khoảng tin cậy tính bằng công thức Wilson, mức 95%. Nhãn tay cũng do người gán, có thể sai; "
           "trùng thấp chưa chắc máy sai.", ""]
    (ra / "bao-cao.md").write_text("\n".join(md), encoding="utf-8")
    print(f"So {n} dòng: trùng {k_tong} ({pc(k_tong / n)}), khoảng tin cậy 95% {pc(lo)} đến {pc(hi)}. {nhan_xet_mau(n)}")
    print(f"Dòng lệch: {len(lech)}, thuộc {len(xep)} cặp nhãn." + (f" Cặp hay nhầm nhất: {xep[0][0][0]} ↔ {xep[0][0][1]} ({len(xep[0][1])} dòng)." if xep else ""))
    print(f"Ghi {ra / 'bao-cao.md'} và các tệp CSV cạnh nó.")


def main():
    ap = argparse.ArgumentParser(description="Báo cáo so nhãn máy với nhãn gán tay", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--may", required=True, help="CSV kết quả của lệnh thu hoặc chay")
    ap.add_argument("--tay", help="CSV nhãn tay. Có cột ma_dong thì ghép theo ma_dong; không có thì ghép theo thứ tự dòng (chỉ khi số dòng bằng nhau và, nếu có --cot, nội dung từng dòng khớp). "
                    "Bỏ --tay nếu nhãn tay đã nằm sẵn trong tệp kết quả (khi đó cần --cot-nhan-tay)")
    ap.add_argument("--cot-nhan-tay", help="tên cột nhãn tay (không phân biệt hoa thường, dấu cách thừa); mặc định nhan_tay. Cột nằm trong --tay, hoặc trong --may nếu bỏ --tay")
    ap.add_argument("--ra", default="bao-cao", help="thư mục ghi báo cáo (mặc định bao-cao)")
    ap.add_argument("--nhom", help="tệp nhãn (để xếp thứ tự nhãn và hiện cả nhãn chưa có dòng nào)")
    ap.add_argument("--cot", help="tên cột văn bản trong tệp kết quả (để hiện nội dung các dòng lệch)")
    chay(ap.parse_args())


if __name__ == "__main__":
    main()
