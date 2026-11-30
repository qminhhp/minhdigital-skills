# -*- coding: utf-8 -*-
"""Tính lại ĐỘC LẬP bằng Python từ file nguồn: kết quả mong đợi của hai kỳ (P1) và tám mẫu (P3).

Dùng bởi kiem_bao_cao.py. Không đọc công thức trong sổ; chỉ đọc file nguồn và cấu hình ghi trong sổ.
Mỗi hàm trả về {khoá bảng: mô tả kết quả mong đợi}:
  kpi:   {"kieu": "kpi", "muc": {nhãn: giá trị}}
  khoa:  {"kieu": "khoa", "hang": {khoá nhãn: [giá trị các cột sau cột nhãn]}, "tong": [...], "thu_tu": [khoá nhãn theo thứ tự]}
  ds:    {"kieu": "ds", "hang": [[...], ...]}
Giá trị None = không kiểm ô đó; "" = ô phải trống.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_rong_chung as P  # noqa: E402
from mo_rong_chung import khoa, nhom_khoa, parse_ngay, parse_so, trong  # noqa: E402


def so(v):
    if trong(v):
        return 0.0
    p = parse_so(v)
    return p[0] if p else 0.0


def chu(v):
    return "(Trống)" if trong(v) else str(v).strip()


def ngay(v):
    return parse_ngay(v)


def doc(path, sheet, anh_xa):
    """Đọc nguồn, trả về {tên chuẩn: [giá trị thô]}."""
    tieu, data, _ = P.doc_bang(path, sheet)
    return {canon: [r[tieu.index(h)] for r in data] for canon, h in anh_xa.items()}, len(data)


def nhom(keys, vals_list):
    """Cộng theo nhóm. Trả về (thứ tự khoá, nhãn hiển thị, [tổng từng danh sách])."""
    tong, nhan, thu_tu = {}, {}, []
    for i, k in enumerate(keys):
        kk = nhom_khoa(k)
        if kk not in tong:
            tong[kk] = [0.0] * len(vals_list)
            nhan[kk] = str(k).strip()
            thu_tu.append(kk)
        for j, v in enumerate(vals_list):
            tong[kk][j] += v[i]
    return thu_tu, nhan, tong


def sap(thu_tu, khoa_so):
    return sorted(thu_tu, key=lambda k: (-khoa_so(k), k))


def chia(a, b):
    return 0 if b == 0 else a / b


def thang_dau(d):
    return datetime.datetime(d.year, d.month, 1)


def dsach_thang(ds):
    d0, d1 = min(ds), max(ds)
    kq, y, m = [], d0.year, d0.month
    while (y, m) <= (d1.year, d1.month):
        kq.append(datetime.datetime(y, m, 1))
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return kq


# ------------------------------------------------------------------ P1 so sánh hai kỳ
def ref_so_hai_ky(cfg, nguon, sheets):
    """Trả về {nhóm: {"hang": {khoa: [trước, nay, chênh, %, trạng thái, dòng trước, dòng nay]}, ...}, "tong_quan": [...]}."""
    ky = []
    for p, sh in zip(nguon, sheets):
        tieu, data, _ = P.doc_bang(p, sh)
        ky.append((tieu, data))
    t1 = ky[0][0]
    k1 = [khoa(t) for t in t1]
    data = []
    for tieu, d in ky:
        k = [khoa(t) for t in tieu]
        idx = [k.index(x) for x in k1]
        data.append([[r[i] for i in idx] for r in d])
    nc = len(t1)
    kieu = [P.nhan_dang_cot(t1[j], [r[j] for dd in data for r in dd]) for j in range(nc)]
    nhom_cols = [t1[k1.index(khoa(g))] for g in cfg["nhom"] if khoa(g) in k1]
    tinh = []
    for yc in cfg["tinh"]:
        ten, bt = yc.split("=", 1)
        tinh.append((ten.strip(), bt))

    def gia_tri_dong(r):
        dong = {}
        for j in range(nc):
            dong[khoa(t1[j])] = P.gia_tri_kieu(r[j], kieu[j])
        for ten, bt in tinh:
            dong[khoa(ten)] = P.tinh_bieu_thuc(bt, dong)
        return dong
    gt_k = khoa(cfg["gia_tri"])
    vals = []
    for dd in data:
        vals.append([gia_tri_dong(r) for r in dd])
    kq = {"nhom": {}}
    tong = [sum(to_so(d[gt_k]) for d in v) for v in vals]
    sodong = [len(v) for v in vals]
    kq["tong_quan"] = [
        [tong[0], tong[1]], [sodong[0], sodong[1]],
        [chia(tong[0], sodong[0]), chia(tong[1], sodong[1])]]
    for g in cfg["nhom"]:
        gk = khoa(g)
        j = k1.index(gk)
        tong_g = [{}, {}]
        dem_g = [{}, {}]
        nhan = {}
        for ki in (0, 1):
            for r, d in zip(data[ki], vals[ki]):
                x = chu(r[j])
                kk = nhom_khoa(x)
                nhan.setdefault(kk, x)
                tong_g[ki][kk] = tong_g[ki].get(kk, 0.0) + to_so(d[gt_k])
                dem_g[ki][kk] = dem_g[ki].get(kk, 0) + 1
        hang = {}
        for kk in nhan:
            b, c = tong_g[0].get(kk, 0.0), tong_g[1].get(kk, 0.0)
            gb, gc = dem_g[0].get(kk, 0), dem_g[1].get(kk, 0)
            d = c - b
            if b == 0:
                pct = 0 if c == 0 else "n/a"
            else:
                pct = d / abs(b)
            if gb == 0 and gc == 0:
                tt = ""
            elif gb == 0:
                tt = "Mới xuất hiện"
            elif gc == 0:
                tt = "Biến mất"
            elif round(d, 2) > 0:
                tt = "Tăng"
            elif round(d, 2) < 0:
                tt = "Giảm"
            else:
                tt = "Không đổi"
            hang[kk] = [b, c, d, pct, tt, gb, gc]
        sb, sc = sum(h[0] for h in hang.values()), sum(h[1] for h in hang.values())
        gb_, gc_ = sum(h[5] for h in hang.values()), sum(h[6] for h in hang.values())
        d = sc - sb
        pct = (0 if sc == 0 else "n/a") if sb == 0 else d / abs(sb)
        tt = "" if (gb_ == 0 and gc_ == 0) else ("Mới xuất hiện" if gb_ == 0 else ("Biến mất" if gc_ == 0 else (
            "Tăng" if round(d, 2) > 0 else ("Giảm" if round(d, 2) < 0 else "Không đổi"))))
        kq["nhom"][g] = {"hang": hang, "tong": [sb, sc, d, pct, tt, gb_, gc_]}
    return kq


def to_so(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else 0


# ------------------------------------------------------------------ P3 tám mẫu
def ref_mau(cfg, nguon, sheets):
    ten = cfg["mau"]
    ham = {"doanh-so": r_doanh_so, "cong-no": r_cong_no, "ton-kho": r_ton_kho, "chi-phi": r_chi_phi, "thu-chi-thang": r_thu_chi,
           "don-hang-khach": r_don_hang_khach, "nhan-vien-chi-tieu": r_nhan_vien, "lai-gop": r_lai_gop}[ten]
    col, n = doc(nguon[0], sheets[0], cfg["anh_xa"])
    phu = None
    if cfg.get("phu"):
        phu, _ = doc(nguon[1], None, cfg["phu"][0]["anh_xa"])
    return ham(cfg, col, n, phu)


def r_doanh_so(cfg, c, n, _):
    sl, dg = [so(x) for x in c["Số lượng"]], [so(x) for x in c["Đơn giá"]]
    tt = [a * b for a, b in zip(sl, dg)]
    nd = [ngay(x) for x in c["Ngày"]]
    T = sum(tt)
    kq = {"kpi": {"kieu": "kpi", "muc": {
        "Tổng doanh số": T, "Số dòng bán": n, "Giá trị trung bình mỗi dòng": T / n, "Dòng lớn nhất": max(tt), "Từ ngày": min(nd), "Đến ngày": max(nd)}}}
    th, nh, t = nhom([chu(x) for x in c["Khu vực"]], [tt, [1] * n])
    kq["theo_khu_vuc"] = {"kieu": "khoa", "thu_tu": sap(th, lambda k: t[k][0]),
                          "hang": {k: [t[k][0], t[k][1], chia(t[k][0], t[k][1]), chia(t[k][0], T)] for k in th},
                          "tong": [T, n, T / n, 1.0 if T else 0]}
    th, nh, t = nhom([chu(x) for x in c["Sản phẩm"]], [sl, tt])
    kq["theo_san_pham"] = {"kieu": "khoa", "thu_tu": sap(th, lambda k: t[k][1]),
                           "hang": {k: [t[k][0], t[k][1], chia(t[k][1], T)] for k in th}, "tong": [sum(sl), T, 1.0 if T else 0]}
    return kq


def r_cong_no(cfg, c, n, _):
    nc = datetime.datetime.fromisoformat(cfg["ngay_chot"])
    gt, da = [so(x) for x in c["Giá trị hoá đơn"]], [so(x) for x in c["Đã thanh toán"]]
    han = [ngay(x) for x in c["Hạn thanh toán"]]
    con = [a - b for a, b in zip(gt, da)]
    qh = [0 if con[i] <= 0 else max(0, (nc - han[i]).days) for i in range(n)]

    def nhom_tuoi(i):
        if con[i] <= 0:
            return None
        q = qh[i]
        return 0 if q == 0 else (1 if q <= 30 else (2 if q <= 60 else (3 if q <= 90 else 4)))
    T = sum(x for x in con if x > 0)
    QH = sum(con[i] for i in range(n) if qh[i] > 0)
    kq = {"kpi": {"kieu": "kpi", "muc": {
        "Ngày chốt": nc, "Tổng giá trị hoá đơn": sum(gt), "Đã thanh toán": sum(da), "Tổng còn nợ": T, "Nợ quá hạn": QH,
        "Tỷ lệ nợ quá hạn": chia(QH, T), "Số hoá đơn còn nợ": sum(1 for x in con if x > 0), "Số hoá đơn quá hạn trên 90 ngày": sum(1 for x in qh if x > 90)}}}
    kh = [chu(x) for x in c["Khách hàng"]]
    th, nh, t = nhom(kh, [[x if x > 0 else 0 for x in con]])
    ma, hang = {}, {}
    for k in th:
        ma[k] = [0.0] * 5
    for i in range(n):
        g = nhom_tuoi(i)
        if g is not None:
            ma[nhom_khoa(kh[i])][g] += con[i]
    ks = [k for k in th if t[k][0] > 0]
    for k in ks:
        tong = sum(ma[k])
        hang[k] = ma[k] + [tong, chia(tong - ma[k][0], tong)]
    tot = [sum(hang[k][j] for k in ks) for j in range(5)]
    tt = sum(tot)
    kq["tuoi_no"] = {"kieu": "khoa", "thu_tu": sap(ks, lambda k: t[k][0]), "hang": hang, "tong": tot + [tt, chia(tt - tot[0], tt)]}
    return kq


def r_ton_kho(cfg, c, n, _):
    ton, mn, gv = [so(x) for x in c["Tồn hiện tại"]], [so(x) for x in c["Mức tối thiểu"]], [so(x) for x in c["Giá vốn"]]
    gtt = [a * b for a, b in zip(ton, gv)]
    can = [max(0, m - t_) for t_, m in zip(ton, mn)]
    cb = ["Hết hàng" if (ton[i] <= 0 and mn[i] > 0) else ("Dưới mức tối thiểu" if ton[i] < mn[i] else "Đủ hàng") for i in range(n)]
    kq = {"kpi": {"kieu": "kpi", "muc": {
        "Tổng số mã hàng": n, "Tổng giá trị tồn": sum(gtt), "Số mã dưới mức tối thiểu": cb.count("Dưới mức tối thiểu"),
        "Số mã hết hàng": cb.count("Hết hàng"), "Giá trị cần nhập bù (theo giá vốn)": sum(a * b for a, b in zip(can, gv))}}}
    canh = [1 if x != "Đủ hàng" else 0 for x in cb]
    th, nh, t = nhom([chu(x) for x in c["Nhóm hàng"]], [[1] * n, gtt, canh])
    hang = {k: [t[k][0], t[k][1], t[k][2], chia(t[k][2], t[k][0])] for k in th}
    kq["theo_nhom"] = {"kieu": "khoa", "thu_tu": sap(th, lambda k: t[k][1]), "hang": hang,
                       "tong": [n, sum(gtt), sum(canh), chia(sum(canh), n)]}
    ds = []
    for i in range(n):
        if cb[i] != "Đủ hàng":
            ds.append([chu(c["Mã hàng"][i]), chu(c["Tên hàng"][i]), ton[i], mn[i], can[i], cb[i]])
    so_dong = cfg.get("so_dong_ds") or 5
    rows = ds[:so_dong] + [[""] * 6] * max(0, so_dong - len(ds))
    kq["ds_nhap"] = {"kieu": "ds", "hang": rows}
    return kq


def r_chi_phi(cfg, c, n, _):
    st = [so(x) for x in c["Số tiền"]]
    nd = [ngay(x) for x in c["Ngày"]]
    hm = [chu(x) for x in c["Hạng mục"]]
    T = sum(st)
    imax = st.index(max(st))
    nn = sum(1 for x in c["Số tiền"] if not trong(x))
    kq = {"kpi": {"kieu": "kpi", "muc": {"Tổng chi phí": T, "Số khoản chi": nn, "Khoản chi lớn nhất": max(st),
                                          "Hạng mục của khoản chi lớn nhất": hm[imax], "Chi trung bình mỗi khoản": chia(T, nn)}}}
    th, nh, t = nhom(hm, [st])
    thu = sap(th, lambda k: t[k][0])
    hang, cum = {}, 0.0
    for k in thu:
        share = chia(t[k][0], T)
        truoc = cum
        cum += share
        hang[k] = [t[k][0], share, cum, "A" if round(cum - share, 6) < 0.8 else ("B" if round(cum - share, 6) < 0.95 else "C")]
        _ = truoc
    kq["theo_hang_muc"] = {"kieu": "khoa", "thu_tu": thu, "hang": hang, "tong": [T, sum(h[1] for h in hang.values()), None, None]}
    th, nh, t = nhom([chu(x) for x in c["Bộ phận"]], [st, [1] * n])
    kq["theo_bo_phan"] = {"kieu": "khoa", "thu_tu": sap(th, lambda k: t[k][0]),
                          "hang": {k: [t[k][0], chia(t[k][0], T), t[k][1]] for k in th}, "tong": [T, 1.0, n]}
    thang = dsach_thang(nd)
    tm = {m.date().isoformat(): [0.0, 0] for m in thang}
    for d, v in zip(nd, st):
        tm[thang_dau(d).date().isoformat()][0] += v
        tm[thang_dau(d).date().isoformat()][1] += 1
    kq["theo_thang"] = {"kieu": "khoa", "hang": {k: v for k, v in tm.items()}, "tong": [T, n]}
    return kq


def r_thu_chi(cfg, c, n, _):
    nd = [ngay(x) for x in c["Ngày"]]
    loai = [str(x).strip().lower() for x in c["Loại"]]
    st = [so(x) for x in c["Số tiền"]]
    thu = [v if lo == "thu" else 0 for v, lo in zip(st, loai)]
    chi = [v if lo == "chi" else 0 for v, lo in zip(st, loai)]
    thang = dsach_thang(nd)
    hang, cum, tt, tc = {}, 0.0, [], []
    for m in thang:
        b = sum(thu[i] for i in range(n) if thang_dau(nd[i]) == m)
        cc = sum(chi[i] for i in range(n) if thang_dau(nd[i]) == m)
        cum += b - cc
        hang[m.date().isoformat()] = [b, cc, b - cc, cum, chia(cc, b)]
        tt.append(b)
        tc.append(cc)
    ds = [m.date().isoformat() for m in thang]
    kq = {"kpi": {"kieu": "kpi", "muc": {
        "Tổng thu": sum(thu), "Tổng chi": sum(chi), "Lãi hoặc lỗ ròng (thu trừ chi)": sum(thu) - sum(chi),
        "Tháng chi nhiều nhất": thang[tc.index(max(tc))], "Tháng thu nhiều nhất": thang[tt.index(max(tt))]}}}
    kq["theo_thang"] = {"kieu": "khoa", "thu_tu": ds, "hang": hang, "tong": [sum(thu), sum(chi), sum(thu) - sum(chi), cum, chia(sum(chi), sum(thu))]}
    hm = [chu(x) for x in c["Hạng mục"]]
    th, nh, t = nhom(hm, [st, thu, chi])
    kq["theo_hang_muc"] = {"kieu": "khoa", "thu_tu": sap(th, lambda k: t[k][0]),
                           "hang": {k: [t[k][1], t[k][2], t[k][1] - t[k][2]] for k in th}, "tong": [sum(thu), sum(chi), sum(thu) - sum(chi)]}
    return kq


def r_don_hang_khach(cfg, c, n, _):
    gt = [so(x) for x in c["Giá trị đơn"]]
    nd = [ngay(x) for x in c["Ngày đặt"]]
    kh = [chu(x) for x in c["Khách hàng"]]
    tb = sum(gt) / n
    lon = [1 if v >= 1.5 * tb else 0 for v in gt]
    T = sum(gt)
    kq = {"kpi": {"kieu": "kpi", "muc": {"Số đơn hàng": n, "Số khách hàng": len(set(nhom_khoa(x) for x in kh)), "Tổng giá trị": T,
                                          "Giá trị trung bình mỗi đơn": tb, "Đơn lớn nhất": max(gt)}}}
    th, nh, t = nhom(kh, [[1] * n, gt, lon])
    tong_k = {k: t[k][1] for k in th}
    hang = {}
    for k in th:
        idx = [i for i in range(n) if nhom_khoa(kh[i]) == k]
        mx = max(gt[i] for i in idx)
        gan = max(nd[i] for i in idx)
        rank = 1 + sum(1 for x in tong_k.values() if x > tong_k[k])
        cum = chia(sum(x for x in tong_k.values() if x >= tong_k[k]), T)
        hang[k] = [t[k][0], t[k][1], chia(t[k][1], t[k][0]), mx, gan, chia(t[k][1], T), rank, cum,
                   "A" if round(cum, 6) <= 0.8 else ("B" if round(cum, 6) <= 0.95 else "C"), t[k][2]]
    kq["theo_khach"] = {"kieu": "khoa", "thu_tu": sap(th, lambda k: tong_k[k]), "hang": hang,
                        "tong": [n, T, tb, max(gt), max(nd), sum(h[5] for h in hang.values()), None, None, None, sum(lon)]}
    return kq


def r_nhan_vien(cfg, c, n, phu):
    ds = [so(x) for x in c["Doanh số"]]
    nv = [chu(x) for x in c["Nhân viên"]]
    muc_dat = cfg["tham_so"]["Ngưỡng đạt chỉ tiêu"]
    muc_gan = cfg["tham_so"]["Ngưỡng gần đạt"]
    ct = {}
    ten_ct = {}
    for a, b in zip(phu["Nhân viên"], phu["Chỉ tiêu"]):
        ct[nhom_khoa(a)] = so(b)
        ten_ct[nhom_khoa(a)] = str(a).strip()
    th, nh, t = nhom(nv, [ds])
    tat = list(th) + [k for k in ct if k not in th]
    hang = {}
    for k in tat:
        dsk = t[k][0] if k in t else 0.0
        ctk = ct.get(k, 0.0)
        pct = chia(dsk, ctk)
        xl = "Chưa có chỉ tiêu" if ctk == 0 else ("Đạt" if pct >= muc_dat else ("Gần đạt" if pct >= muc_gan else "Chưa đạt"))
        hang[k] = [dsk, ctk, pct, max(0, ctk - dsk), xl, None]
    for k in tat:
        hang[k][5] = 1 + sum(1 for h in hang.values() if h[2] > hang[k][2])
    T, CT = sum(h[0] for h in hang.values()), sum(h[1] for h in hang.values())
    kq = {"kpi": {"kieu": "kpi", "muc": {"Tổng doanh số": T, "Tổng chỉ tiêu": CT, "% đạt chung": chia(T, CT),
                                          "Số nhân viên đạt chỉ tiêu": sum(1 for h in hang.values() if h[4] == "Đạt"),
                                          "Số nhân viên chưa đạt": sum(1 for h in hang.values() if h[4] == "Chưa đạt")}}}
    kq["theo_nhan_vien"] = {"kieu": "khoa", "thu_tu": sap(tat, lambda k: hang[k][0]), "hang": hang,
                            "tong": [T, CT, chia(T, CT), sum(h[3] for h in hang.values()), None, None]}
    return kq


def r_lai_gop(cfg, c, n, _):
    sl, gb, gv = [so(x) for x in c["Số lượng bán"]], [so(x) for x in c["Giá bán"]], [so(x) for x in c["Giá vốn"]]
    thap, tot = cfg["tham_so"]["Ngưỡng biên thấp"], cfg["tham_so"]["Ngưỡng biên tốt"]
    dt = [a * b for a, b in zip(sl, gb)]
    gvhb = [a * b for a, b in zip(sl, gv)]
    lai = [a - b for a, b in zip(dt, gvhb)]
    th, nh, t = nhom([chu(x) for x in c["Sản phẩm"]], [sl, dt, gvhb, lai])
    L = sum(lai)
    hang = {}
    for k in th:
        bien = chia(t[k][3], t[k][1])
        hang[k] = [t[k][0], t[k][1], t[k][2], t[k][3], bien, chia(t[k][3], L), "Biên thấp" if bien < thap else ("Biên tốt" if bien >= tot else "Trung bình")]
    thu = sap(th, lambda k: t[k][3])
    kq = {"kpi": {"kieu": "kpi", "muc": {"Tổng doanh thu": sum(dt), "Tổng giá vốn hàng bán": sum(gvhb), "Tổng lãi gộp": L,
                                          "Biên lãi gộp chung": chia(L, sum(dt)), "Sản phẩm lãi gộp cao nhất": nh[thu[0]],
                                          "Số sản phẩm biên thấp": sum(1 for h in hang.values() if h[6] == "Biên thấp")}}}
    kq["theo_san_pham"] = {"kieu": "khoa", "thu_tu": thu, "hang": hang,
                           "tong": [sum(sl), sum(dt), sum(gvhb), L, chia(L, sum(dt)), sum(h[5] for h in hang.values()), None]}
    return kq
