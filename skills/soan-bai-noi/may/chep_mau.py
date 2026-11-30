# -*- coding: utf-8 -*-
"""P3. Chép một bộ bài mẫu ra thư mục làm việc để sửa. Không ghi đè tệp đã có.

  python3 chep_mau.py --ds                       liệt kê các bộ mẫu
  python3 chep_mau.py workshop-60                chép vào bai-noi/workshop-60/ (tạo nếu chưa có)
  python3 chep_mau.py gioi-thieu-5 --den bai-noi/buoi-gioi-thieu    chọn thư mục khác cho bài
  python3 chep_mau.py dao-tao-30 --kiem          chép rồi chạy máy chấm cham_bai.py

Mỗi bài một thư mục riêng, mặc định bai-noi/<tên mẫu>/ (tính từ thư mục đang đứng; đứng trong thư mục skill thì
dùng ~/bai-noi/<tên mẫu>/), nên nhiều bài nằm cạnh nhau không đè lên nhau.
Mỗi bộ gồm noidung.py (kịch bản đúng định dạng của skill, đã qua máy chấm) và danh-sach-slide.md.
Các lệnh khác (tao_slide_anh.py, dung_tap_noi.py...) nhận đường dẫn tới noidung.py và ghi kết quả cạnh tệp đó.
Mã thoát: 0 xong, 1 lỗi hoặc có tệp đã tồn tại (không chép gì), 2 chép xong nhưng máy chấm báo CHƯA ĐẠT."""
import sys
sys.dont_write_bytecode = True
import argparse
import shutil
import subprocess
from pathlib import Path

import ban_mo_rong as bp

GOC = Path(__file__).resolve().parent.parent
BO_MAU = {
    "workshop-60": dict(ten="Workshop 60 phút: viết email công việc ngắn, rõ, dễ được trả lời", che_do="bai-giang", phut=60),
    "gioi-thieu-5": dict(ten="Bài giới thiệu 5 phút: bảng việc chung ba cột cho nhóm", che_do="thuyet-trinh", phut=5),
    "dao-tao-30": dict(ten="Buổi đào tạo nội bộ 30 phút: nhân viên mới học quy trình đề nghị thanh toán", che_do="bai-giang", phut=30),
}


def main():
    ap = argparse.ArgumentParser(description="Chép bộ bài mẫu ra thư mục làm việc")
    ap.add_argument("bo", nargs="?", help="workshop-60 | gioi-thieu-5 | dao-tao-30")
    ap.add_argument("--ds", action="store_true", help="liệt kê các bộ mẫu")
    ap.add_argument("--den", default=None, help="thư mục đích của bài (mặc định: bai-noi/<tên mẫu>)")
    ap.add_argument("--kiem", action="store_true", help="chạy máy chấm sau khi chép")
    a = ap.parse_args()
    if a.ds or not a.bo:
        print("Các bộ bài mẫu (chấm bằng cham_bai.py, chế độ và số phút đi kèm):")
        for k, v in BO_MAU.items():
            print("  %-14s %s [--che-do %s --phut %d]" % (k, v["ten"], v["che_do"], v["phut"]))
        print("Chép: " + bp.lenh_python("chep_mau.py") + " <tên bộ> [--den <thư mục>]")
        sys.exit(0 if a.ds else 1)
    if a.bo not in BO_MAU:
        print("LỖI: không có bộ mẫu %r. Có: %s" % (a.bo, ", ".join(BO_MAU)))
        sys.exit(1)
    nguon = GOC / "mau" / a.bo
    if a.den:
        den = Path(a.den)
    else:
        den = Path("bai-noi") / a.bo
        cwd = Path.cwd().resolve()
        if cwd == GOC or GOC in cwd.parents:
            # đứng trong thư mục skill: không ghi bài của người dùng vào thư mục skill (cập nhật skill sẽ làm mất)
            den = Path.home() / "bai-noi" / a.bo
            print("Bạn đang đứng trong thư mục skill nên bài được chép vào thư mục cá nhân: %s" % den)
    cac_tep = ["noidung.py", "danh-sach-slide.md"]
    da_co = [t for t in cac_tep if (den / t).exists()]
    if da_co:
        print("LỖI: %s đã có %s. Không ghi đè. Chọn thư mục khác bằng --den, hoặc đổi tên tệp cũ." % (den, ", ".join(da_co)))
        sys.exit(1)
    den.mkdir(parents=True, exist_ok=True)
    for t in cac_tep:
        shutil.copyfile(str(nguon / t), str(den / t))
        print("Đã chép %s" % (den / t))
    v = BO_MAU[a.bo]
    lenh_cham = bp.lenh_python("cham_bai.py", Path(den / "noidung.py").resolve(), "--che-do", v["che_do"], "--phut", v["phut"])
    print("Sửa chỗ [NGƯỜI ... ] (khối fill) bằng chuyện và thông tin thật của bạn, rồi chấm lại:")
    print("  " + lenh_cham)
    print("Làm ảnh slide (kết quả ở %s):" % (Path(den).resolve() / "slide"))
    print("  " + bp.lenh_python("tao_slide_anh.py", Path(den / "noidung.py").resolve()))
    if a.kiem:
        r = subprocess.run([sys.executable, str(GOC / "may" / "cham_bai.py"), str(den / "noidung.py"), "--che-do", v["che_do"],
                            "--phut", str(v["phut"])], text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=120)
        print(r.stdout)
        sys.exit(2 if r.returncode else 0)


if __name__ == "__main__":
    main()
