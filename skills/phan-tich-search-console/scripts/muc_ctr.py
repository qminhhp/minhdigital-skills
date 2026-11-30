# -*- coding: utf-8 -*-
"""Mốc CTR kỳ vọng theo TỪNG vị trí (1, 2, 3 ... 10, 11-20) cho tieu_de.py chon. Chỉ dùng thư viện chuẩn.

Thứ tự ưu tiên cho mỗi vị trí (làm tròn): số đo của chính site nếu đủ dòng và đủ hiển thị, không thì mốc ước lệ ở ctr-ky-vong.json.
Trang ở vị trí lẻ được so với điểm nội suy tuyến tính giữa hai mốc liền nhau."""
import sys
sys.dont_write_bytecode = True

import json
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TEP_MAC_DINH = SCRIPT_DIR.parent / "ctr-ky-vong.json"
MAC_DINH_DUNG_SAN = {"1": 28.0, "2": 15.0, "3": 10.0, "4": 7.0, "5": 5.0, "6": 4.0, "7": 3.2, "8": 2.6, "9": 2.2, "10": 1.9, "11-20": 0.8}
KHOA = [str(i) for i in range(1, 11)] + ["11-20"]


class LoiMuc(Exception):
    pass


def doc_muc(duong=None):
    """Trả (cấu hình, ghi chú nguồn). Không thấy tệp mặc định thì dùng mốc dựng sẵn và nói rõ; tệp do người dùng chỉ định mà hỏng thì ném LoiMuc."""
    p = Path(duong) if duong else TEP_MAC_DINH
    cfg = {"ctr_pct": dict(MAC_DINH_DUNG_SAN), "do_tren_site": {"toi_thieu_dong": 20, "toi_thieu_hien_thi": 2000}}
    if not p.is_file():
        if duong:
            raise LoiMuc(f"Không thấy tệp mốc CTR {p}")
        return cfg, "tệp ctr-ky-vong.json không có, dùng mốc dựng sẵn"
    try:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise LoiMuc(f"{p.name} không phải JSON đúng: {e}")
    ct = d.get("ctr_pct")
    if not isinstance(ct, dict):
        raise LoiMuc(f"{p.name} thiếu mục \"ctr_pct\" (mốc CTR theo vị trí, khoá \"1\" đến \"10\" và \"11-20\")")
    for k in KHOA:
        try:
            v = float(ct[k])
        except (KeyError, TypeError, ValueError):
            raise LoiMuc(f"{p.name}: mục ctr_pct thiếu hoặc sai khoá \"{k}\" (cần số, đơn vị phần trăm, ví dụ 10.0)")
        if not 0 < v <= 100:
            raise LoiMuc(f"{p.name}: ctr_pct \"{k}\" = {v} nằm ngoài khoảng 0 đến 100 (đơn vị là PHẦN TRĂM)")
        cfg["ctr_pct"][k] = v
    ds = d.get("do_tren_site") or {}
    for k in ("toi_thieu_dong", "toi_thieu_hien_thi"):
        if k in ds:
            try:
                cfg["do_tren_site"][k] = int(ds[k])
            except (TypeError, ValueError):
                raise LoiMuc(f"{p.name}: do_tren_site.{k} phải là số nguyên")
    return cfg, f"đọc từ {p}"


def vi_tri_nguyen(p):
    return min(10, max(1, int(p + 0.5)))


def dung_muc(rows, cfg):
    """Trả dict khoá '1'..'10','11-20' -> {'ctr', 'nguon' ('đo'|'ước lệ'), 'so_dong', 'hien_thi'}.
    Vị trí 1..10: số đo của site khi đủ ngưỡng; 11-20 luôn là mốc ước lệ."""
    dem = {i: [0, 0, 0] for i in range(1, 11)}
    for r in rows:
        if r["position"] <= 10.49:
            d = dem[vi_tri_nguyen(r["position"])]
            d[0] += r["clicks"]
            d[1] += r["impressions"]
            d[2] += 1
    ngay = cfg["do_tren_site"]
    ra = {}
    for i in range(1, 11):
        c, h, n = dem[i]
        if n >= ngay["toi_thieu_dong"] and h >= ngay["toi_thieu_hien_thi"] and h > 0 and c > 0:
            ra[str(i)] = {"ctr": 100.0 * c / h, "nguon": "đo", "so_dong": n, "hien_thi": h}
        else:
            ra[str(i)] = {"ctr": cfg["ctr_pct"][str(i)], "nguon": "ước lệ", "so_dong": n, "hien_thi": h}
    ra["11-20"] = {"ctr": cfg["ctr_pct"]["11-20"], "nguon": "ước lệ", "so_dong": 0, "hien_thi": 0}
    return ra


def muc_tieu(vt, muc):
    """CTR kỳ vọng (phần trăm) tại vị trí vt: nội suy tuyến tính giữa hai vị trí nguyên liền nhau."""
    if vt > 10.5:
        return muc["11-20"]["ctr"]
    if vt <= 1:
        return muc["1"]["ctr"]
    if vt >= 10:
        return muc["10"]["ctr"]
    lo = int(vt)
    f = vt - lo
    return muc[str(lo)]["ctr"] * (1 - f) + muc[str(lo + 1)]["ctr"] * f
