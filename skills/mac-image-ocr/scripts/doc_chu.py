#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đọc chữ trong ảnh bằng bộ đọc chữ của macOS (Vision). CHỈ MAC. Ảnh không gửi đi đâu.

    python doc_chu.py anh1.png anh2.jpg
    python doc_chu.py thu-muc-anh --ra ket-qua.csv      (cột: tep, so_dong, dong_chu)
    python doc_chu.py thu-muc-anh --ra ket-qua.txt

Lần đầu chạy, script tự biên dịch ocr.swift (cần công cụ lập trình của Apple: xcode-select --install).
"""
import argparse
import csv
import platform
import subprocess
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from pathlib import Path

DUOI = {".png", ".jpg", ".jpeg", ".heic", ".tif", ".tiff", ".bmp", ".gif", ".webp"}
GOC = Path(__file__).resolve().parent
NGUON = GOC / "ocr.swift"
BIN_DIR = Path.home() / ".cache" / "doc-chu-trong-anh-mac"
BIN = BIN_DIR / "ocr"


def bien_dich():
    if BIN.exists() and BIN.stat().st_mtime >= NGUON.stat().st_mtime:
        return
    BIN_DIR.mkdir(parents=True, exist_ok=True)
    print("Biên dịch ocr.swift lần đầu (khoảng nửa phút)...", file=sys.stderr)
    r = subprocess.run(["swiftc", "-O", str(NGUON), "-o", str(BIN)], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        sys.exit("Biên dịch lỗi. Cài công cụ lập trình của Apple bằng: xcode-select --install\n" + r.stderr[-600:])


def thu_thap(dau_vao):
    tep = []
    for p in map(Path, dau_vao):
        if p.is_dir():
            tep += sorted(f for f in p.iterdir() if f.suffix.lower() in DUOI and not f.name.startswith("."))
        elif p.exists():
            tep.append(p)
        else:
            print(f"Không thấy: {p}", file=sys.stderr)
    return tep


def doc(tep, ngon_ngu):
    """Trả dict {tên tệp: [các dòng chữ]}."""
    ket = {}
    for i in range(0, len(tep), 20):  # gọi theo lô 20 ảnh
        lo = tep[i:i + 20]
        r = subprocess.run([str(BIN), f"--lang={ngon_ngu}"] + [str(f) for f in lo], capture_output=True, text=True, timeout=600)
        if r.stderr.strip():
            print(r.stderr.strip(), file=sys.stderr)
        hien = None
        for dong in r.stdout.splitlines():
            if dong.startswith("===== ") and dong.endswith(" ====="):
                hien = dong[6:-6]
                ket[hien] = []
            elif hien is not None and dong.strip():
                ket[hien].append(dong)
    return ket


def main():
    if platform.system() != "Darwin":
        sys.exit("Skill này chỉ chạy trên Mac (dùng Vision framework của macOS).")
    ap = argparse.ArgumentParser(description="Đọc chữ trong ảnh bằng bộ đọc chữ của macOS")
    ap.add_argument("vao", nargs="+", help="ảnh hoặc thư mục chứa ảnh")
    ap.add_argument("--ra", help="ghi ra tệp .csv hoặc .txt (không có thì in ra màn hình)")
    ap.add_argument("--ngon-ngu", default="vi-VN,en-US", help="ngôn ngữ nhận dạng, mặc định vi-VN,en-US")
    a = ap.parse_args()

    tep = thu_thap(a.vao)
    if not tep:
        sys.exit("Không có ảnh nào để đọc.")
    bien_dich()
    ket = doc(tep, a.ngon_ngu)
    if a.ra and a.ra.lower().endswith(".csv"):
        with open(a.ra, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["tep", "so_dong", "dong_chu"])
            for ten, dong in ket.items():
                for k, d in enumerate(dong, 1):
                    w.writerow([ten, k, d])
        print(f"Ghi {a.ra}: {len(ket)} ảnh")
    else:
        out = "\n".join(f"===== {ten} =====\n" + "\n".join(dong) + "\n" for ten, dong in ket.items())
        if a.ra:
            Path(a.ra).write_text(out, encoding="utf-8")
            print(f"Ghi {a.ra}: {len(ket)} ảnh")
        else:
            print(out)


if __name__ == "__main__":
    main()
