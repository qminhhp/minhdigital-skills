# -*- coding: utf-8 -*-
"""Cho biết phân tích source đã tới đâu và lô việc tiếp theo (tối đa 4 clip mỗi lượt), để chạy lại thì BỎ QUA phần đã xong.

    python tien-do.py [--du-an D] [--lo 4]

Mỗi clip có 4 mốc: loi (bóc lời, chỉ khi sổ ghi có tiếng nói), luoi (lưới ảnh + số đo), mo-ta (phan-tich/<tên>.json do mô hình viết, đã qua kiểm), gop.
In danh sách trạng thái, rồi LÔ TIẾP THEO kèm lệnh cụ thể. Ghi phan-tich/.tien-do.json.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi
import quet_so


def trang_thai(du_an):
    ra = []
    pt = du_an / "phan-tich"
    for r in quet_so.doc(du_an):
        ten = r["ten"]
        can_loi = r.get("co_tieng_noi") in ("co", "nghi")
        ra.append({"ten": ten, "can_loi": can_loi,
                   "loi": (pt / (ten + ".loi.json")).exists() if can_loi else True,
                   "luoi": (pt / "luoi" / ten / "muc-luc.json").exists() and (pt / (ten + ".do.json")).exists(),
                   "mo_ta": (pt / (ten + ".json")).exists()})
    return ra


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--du-an")
    ap.add_argument("--lo", type=int, default=4)
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    ts = trang_thai(du_an)
    if not ts:
        raise Loi("Chưa có so-source.csv trong %s: chạy footage-manager trước." % du_an)
    xong = [t for t in ts if t["loi"] and t["luoi"] and t["mo_ta"]]
    print("TIẾN ĐỘ PHÂN TÍCH: %d/%d clip xong (lời + lưới + mô tả)." % (len(xong), len(ts)))
    for t in ts:
        print("  %-26s loi:%s luoi:%s mo-ta:%s" % (t["ten"], "ok" if t["loi"] else "CHUA", "ok" if t["luoi"] else "CHUA", "ok" if t["mo_ta"] else "CHUA"))
    can_loi = [t["ten"] for t in ts if not t["loi"]]
    can_luoi = [t["ten"] for t in ts if not t["luoi"]]
    can_mo_ta = [t["ten"] for t in ts if t["luoi"] and not t["mo_ta"]]
    lo = a.lo
    print()
    if can_loi:
        print("LÔ TIẾP THEO (bước 2, bóc lời, tối đa %d clip): %s" % (lo, chung.lenh("boc-loi.py", *can_loi[:lo], "--du-an", du_an)))
    if can_luoi:
        print("LÔ TIẾP THEO (bước 3, làm lưới ảnh từ bản xem nhẹ, tối đa %d clip): %s" % (lo, chung.lenh("luoi.py", *can_luoi[:lo], "--du-an", du_an)))
    if can_mo_ta:
        print("LÔ TIẾP THEO (bước 4-6, MỞ XEM ảnh lưới rồi viết phan-tich/<tên>.json, tối đa %d clip mỗi lượt): %s" % (lo, " ".join(can_mo_ta[:lo])))
        print("  Ảnh lưới của clip đầu lô: %s; viết vào: %s; kiểm bằng: %s" % (du_an / "phan-tich" / "luoi" / can_mo_ta[0], du_an / "phan-tich" / (can_mo_ta[0] + ".json"), chung.lenh("gop.py", "kiem", can_mo_ta[0], "--du-an", du_an)))
    if not (can_loi or can_luoi or can_mo_ta):
        print("MỌI CLIP ĐÃ XONG: chạy bước 8: %s" % chung.lenh("gop.py", "gop", "--du-an", du_an))
    chung.ghi_json(du_an / "phan-tich" / ".tien-do.json", {"tong": len(ts), "xong": len(xong), "clip": ts})
    print("Mỗi lượt chỉ làm đúng lô trên rồi BÁO TIẾN ĐỘ; lượt sau chạy lại tien-do.py. Không làm lại phần đã xong.")


if __name__ == "__main__":
    chung.bat_loi(main)
