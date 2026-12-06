#!/usr/bin/env python3
"""So kết quả của hai model trên cùng một bộ mẫu, và ước tính chi phí chạy cả lô.

Dùng:
  python3 so_mau.py so --chuan chuan.csv --thu thu.csv
      chuan.csv: kết quả bạn tự làm hoặc model lớn làm (cột: id,ket_qua)
      thu.csv:   kết quả của model rẻ hơn đang thử (cột: id,ket_qua)
      In tỉ lệ trùng và danh sách ca lệch để bạn đọc lại.

  python3 so_mau.py chi-phi --so-muc 5000 --vao 400 --ra 60 \
      --gia-vao 1.0 --gia-ra 5.0 [--gia-vao2 3.0 --gia-ra2 15.0]
      --vao/--ra: số token trung bình mỗi mục (đầu vào / đầu ra)
      --gia-*: giá USD cho 1 triệu token, lấy từ bảng giá của nhà cung cấp
      Có tham số số 2 thì in thêm cột so sánh model thứ hai.

Chỉ dùng thư viện chuẩn, Python 3.10+, chạy được trên Mac và Windows.
"""
import argparse
import csv
import sys
from pathlib import Path


def doc_csv(duong_dan):
    ra = {}
    with open(duong_dan, encoding="utf-8-sig", newline="") as f:
        for dong in csv.DictReader(f):
            if "id" not in dong or "ket_qua" not in dong:
                sys.exit(f"{duong_dan}: cần hai cột id và ket_qua")
            ra[dong["id"].strip()] = (dong["ket_qua"] or "").strip()
    return ra


def chuan_hoa(s):
    return " ".join(s.lower().split())


def so(chuan_f, thu_f):
    chuan, thu = doc_csv(chuan_f), doc_csv(thu_f)
    chung = sorted(set(chuan) & set(thu))
    if not chung:
        sys.exit("Hai file không có id nào chung.")
    lech = [(i, chuan[i], thu[i]) for i in chung if chuan_hoa(chuan[i]) != chuan_hoa(thu[i])]
    thieu = sorted(set(chuan) ^ set(thu))
    trung = len(chung) - len(lech)
    print(f"So {len(chung)} mục chung: trùng {trung}, lệch {len(lech)}, tỉ lệ trùng {100 * trung / len(chung):.1f}%")
    if thieu:
        print(f"Cảnh báo: {len(thieu)} id chỉ có ở một bên (bỏ qua): {', '.join(thieu[:10])}")
    if lech:
        print("\nCa lệch (đọc lại bằng mắt, đừng chỉ nhìn tỉ lệ):")
        for i, a, b in lech:
            print(f"  {i}: chuẩn={a!r} | thử={b!r}")
    print("\nGợi ý: đa số việc cần ít nhất 90-95% trùng và các ca lệch không phải loại nghiêm trọng "
          "thì mới giao cả lô cho model rẻ. Mẫu 20 mục chỉ là phép thử thô; việc quan trọng thì thử 50-100 mục.")


def chi_phi(a):
    def tinh(gv, gr):
        return a.so_muc * (a.vao * gv + a.ra * gr) / 1_000_000
    c1 = tinh(a.gia_vao, a.gia_ra)
    print(f"{a.so_muc} mục, mỗi mục {a.vao} token vào và {a.ra} token ra:")
    print(f"  model 1 (giá {a.gia_vao}/{a.gia_ra} USD mỗi triệu token): ước tính {c1:.2f} USD")
    if a.gia_vao2 is not None and a.gia_ra2 is not None:
        c2 = tinh(a.gia_vao2, a.gia_ra2)
        print(f"  model 2 (giá {a.gia_vao2}/{a.gia_ra2} USD mỗi triệu token): ước tính {c2:.2f} USD")
        if c1 > 0:
            print(f"  model 2 đắt gấp {c2 / c1:.1f} lần model 1")
    print("Đây chỉ là ước tính từ số token trung bình; nhớ tính cả những lần chạy lại và các lần thử.")


def main(argv):
    ap = argparse.ArgumentParser(description="So mẫu hai model và ước tính chi phí")
    sub = ap.add_subparsers(dest="lenh", required=True)
    s = sub.add_parser("so")
    s.add_argument("--chuan", required=True, type=Path)
    s.add_argument("--thu", required=True, type=Path)
    c = sub.add_parser("chi-phi")
    c.add_argument("--so-muc", type=int, required=True)
    c.add_argument("--vao", type=float, required=True)
    c.add_argument("--ra", type=float, required=True)
    c.add_argument("--gia-vao", type=float, required=True)
    c.add_argument("--gia-ra", type=float, required=True)
    c.add_argument("--gia-vao2", type=float)
    c.add_argument("--gia-ra2", type=float)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    so(a.chuan, a.thu) if a.lenh == "so" else chi_phi(a)


if __name__ == "__main__":
    main(sys.argv[1:])
