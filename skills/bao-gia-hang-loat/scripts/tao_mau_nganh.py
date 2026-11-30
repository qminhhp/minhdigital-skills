# -*- coding: utf-8 -*-
"""Tạo lại 6 mẫu báo giá theo ngành bằng mã (python-docx).

  python scripts/tao_mau_nganh.py --ra mau-cua-toi          (tạo cả 6 mẫu vào thư mục đó)
  python scripts/tao_mau_nganh.py --ra mau-cua-toi --chi ban-hang

Mẫu kèm sẵn nằm ở thư mục mau/ của skill. Chạy lệnh này khi muốn bản gốc mới để sửa trong Word.
"""
import sys
sys.dont_write_bytecode = True

import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _mo_rong_mau


def main():
    ap = argparse.ArgumentParser(description="Tạo 6 mẫu báo giá theo ngành")
    ap.add_argument("--ra", required=True, help="thư mục chứa mẫu")
    ap.add_argument("--chi", help="chỉ tạo một mẫu: " + ", ".join(_mo_rong_mau.MAU))
    a = ap.parse_args()
    if a.chi:
        if a.chi not in _mo_rong_mau.MAU:
            print(f"LỖI: không có mẫu '{a.chi}'. Các mẫu: {', '.join(_mo_rong_mau.MAU)}")
            sys.exit(2)
        p = Path(a.ra)
        p.mkdir(parents=True, exist_ok=True)
        _mo_rong_mau.MAU[a.chi]["ham"]().save(str(p / f"{a.chi}.docx"))
        print(f"Đã tạo {p / (a.chi + '.docx')}")
        return
    for f in _mo_rong_mau.tao_tat_ca(a.ra):
        print(f"Đã tạo {f}")


if __name__ == "__main__":
    main()
