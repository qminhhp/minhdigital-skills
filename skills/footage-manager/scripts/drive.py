# -*- coding: utf-8 -*-
"""Đẩy source + sổ lên Google Drive bằng rclone (chỉ COPY, không bao giờ xoá/đồng bộ ngược). TUỲ CHỌN: chỉ dùng khi người dùng muốn lưu Drive.
Dùng được với remote rclone của bất kỳ tài khoản nào (người dùng tự cấu hình, bộ skill không giữ mật khẩu hay token).

    python drive.py huong-dan                         in cách cấu hình rclone lần đầu (Mac/Windows)
    python drive.py kiem <remote>                     thử kết nối remote, ví dụ: drive
    python drive.py day <remote>:<thư-mục> [--thu]    chép <dự-án>/source lên Drive (--thu = chạy khô rclone --dry-run)
    python drive.py day-so <remote>:<thư-mục>         đẩy so-source.csv, Drive tự đổi thành Google Sheet
    python drive.py xac-minh <remote>:<thư-mục>       so md5 trên Drive với sổ, ghi trạng thái vào sổ
    python drive.py giai-phong <remote>:<thư-mục> [--dong-y]   liệt kê/xoá bản trên máy khi md5 Drive khớp
"""
import sys
sys.dont_write_bytecode = True
import argparse
import os
import shutil
import subprocess
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi
import quet

def huong_dan():
    t = """CẤU HÌNH RCLONE LẦN ĐẦU (người dùng tự làm, AI KHÔNG hỏi hay đọc mật khẩu/token)

1. Cài rclone nếu chưa có:  Mac: brew install rclone   |   Windows: %(cai_rclone)s
   (Windows không có winget thì cai-dat.py tự tải zip rclone về thư mục người dùng.)
2. Mở cửa sổ lệnh (Mac: Terminal; Windows: PowerShell) rồi gõ:   rclone config
3. Trả lời lần lượt (Enter = để trống):
     n                      (New remote)
     name>  drive           (đặt tên remote; các lệnh sau dùng tên này)
     Storage>  drive        (gõ chữ drive, hoặc số ứng với "Google Drive")
     client_id>             (Enter)
     client_secret>         (Enter)
     scope>  1              (Full access)  [muốn hẹp quyền thì chọn 3 drive.file]
     service_account_file>  (Enter)
     Edit advanced config>  n
     Use web browser to automatically authenticate>  y
        -> trình duyệt mở, TỰ đăng nhập Google và bấm Cho phép, rồi quay lại cửa sổ lệnh
     Configure as Shared Drive>  n
     Keep this "drive" remote>  y
     q                      (thoát)
4. Kiểm:   %(kiem)s
5. Đẩy thử (chưa đẩy gì):   %(thu)s
   Đẩy thật:                %(day)s
   Đẩy sổ (thành Google Sheet):   %(so)s
(Các lệnh trên dùng remote tên "drive" và thư mục "video-source" làm ví dụ; thay bằng tên của bạn, và thêm --du-an "<thư mục dự án>" nếu không đứng trong thư mục dự án.)
Máy không có trình duyệt (SSH/máy từ xa): ở bước 'web browser' trả lời n và làm theo hướng dẫn rclone authorize.""" % {
        "cai_rclone": chung.lenh("cai-dat.py", "--cai-rclone"),
        "kiem": chung.lenh("drive.py", "kiem", "drive"),
        "thu": chung.lenh("drive.py", "day", "drive:video-source", "--thu"),
        "day": chung.lenh("drive.py", "day", "drive:video-source"),
        "so": chung.lenh("drive.py", "day-so", "drive:video-source")}
    return t


def rclone():
    p = shutil.which("rclone")
    if not p and os.name == "nt":
        goc = Path(os.environ.get("LOCALAPPDATA") or "") / "Programs" / "rclone"
        ung = sorted(goc.glob("**/rclone.exe"))
        p = str(ung[-1]) if ung else None
    if not p:
        raise Loi("Chưa có rclone. Chạy: %s (Mac: brew install rclone)." % chung.lenh("cai-dat.py", "--cai-rclone"))
    return p


def chay_rclone(args, han=7200, in_ra=False):
    lenh = [rclone()] + [str(x) for x in args]
    try:
        r = subprocess.run(lenh, capture_output=not in_ra, text=True, encoding="utf-8", errors="replace", timeout=han)
    except subprocess.TimeoutExpired:
        raise Loi("rclone quá hạn %d giây, đã dừng. Chạy lại lệnh (rclone tiếp tục từ chỗ dở, không đẩy lại file đã xong)." % han)
    return r


def dich_hop_le(d):
    if ":" not in d or d.startswith(":") or d.endswith(":"):
        raise Loi("Đích phải dạng <remote>:<thư-mục>, ví dụ drive:video-chay-bo. Nhận được: %s" % d)
    return d.rstrip("/")


def md5_drive(dich):
    r = chay_rclone(["md5sum", dich + "/source"], han=900)
    if r.returncode != 0:
        raise Loi("rclone md5sum lỗi: %s" % (r.stderr or "").strip()[-400:])
    kq = {}
    for dong in r.stdout.splitlines():
        if "  " in dong:
            m, ten = dong.split("  ", 1)
            kq[Path(ten.strip()).stem] = m.strip()
    return kq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lenh", choices=["huong-dan", "kiem", "day", "day-so", "xac-minh", "giai-phong"])
    ap.add_argument("dich", nargs="?")
    ap.add_argument("--du-an")
    ap.add_argument("--thu", action="store_true", help="chạy khô (rclone --dry-run)")
    ap.add_argument("--dong-y", action="store_true")
    ap.add_argument("--han", type=int, default=7200)
    a = ap.parse_args()
    if a.lenh == "huong-dan":
        print(huong_dan())
        return
    if a.lenh == "kiem":
        r = chay_rclone(["listremotes"], han=60)
        ds = [x.strip() for x in r.stdout.splitlines() if x.strip()]
        print("Remote đã cấu hình:", ", ".join(ds) if ds else "(chưa có)")
        if not ds:
            raise Loi("Chưa cấu hình remote nào. Chạy: %s rồi nhờ người dùng tự chạy rclone config." % chung.lenh("drive.py", "huong-dan"))
        if a.dich:
            ten = a.dich.rstrip(":") + ":"
            if ten not in ds:
                raise Loi("Không có remote '%s'. Remote đang có: %s" % (ten, ", ".join(ds)))
            t = chay_rclone(["lsd", ten, "--max-depth", "1"], han=120)
            if t.returncode:
                raise Loi("Kết nối %s lỗi: %s" % (ten, (t.stderr or "").strip()[-400:]))
            print("Kết nối %s OK." % ten)
            if a.du_an:
                print("BƯỚC TIẾP: hỏi người dùng tên thư mục muốn tạo trên Drive (ví dụ video-source), rồi chạy thử (chưa đẩy gì): %s" % chung.lenh("drive.py", "day", ten + "video-source", "--du-an", Path(a.du_an).expanduser().resolve(), "--thu"))
            else:
                print("BƯỚC TIẾP: hỏi người dùng tên thư mục muốn tạo trên Drive (ví dụ video-source), rồi chạy lệnh đẩy thử (chưa đẩy gì) dạng: drive.py day %svideo-source --du-an <thư mục dự án> --thu (chạy lại lệnh kiểm kèm --du-an để nhận lệnh đầy đủ)" % ten)
        return
    if not a.dich:
        raise Loi("Thiếu đích <remote>:<thư-mục>.")
    dich = dich_hop_le(a.dich)
    if not a.du_an and not (Path.cwd() / "so-source.csv").exists():
        raise Loi("Thiếu --du-an <thư mục dự án> (thư mục đang đứng không có so-source.csv).")
    du_an = chung.du_an_tu_dong(a.du_an)
    f_so = du_an / "so-source.csv"
    rows, cot = quet.doc_so(f_so)
    if a.lenh == "day":
        if not rows:
            raise Loi("Chưa có so-source.csv trong %s: chạy quet.py trước." % du_an)
        args = ["copy", str(du_an / "source"), dich + "/source", "--checksum", "--transfers", "2", "--stats", "15s", "--stats-one-line", "-v"]
        if a.thu:
            args.append("--dry-run")
        print("rclone copy (chỉ chép lên, không xoá gì ở cả hai phía) ...")
        r = chay_rclone(args, han=a.han, in_ra=True)
        if r.returncode:
            raise Loi("rclone lỗi (mã %d). Xem dòng lỗi phía trên; chạy lại sẽ tiếp tục phần còn thiếu." % r.returncode)
        if not a.thu:
            print("Đã đẩy xong. Chạy tiếp: %s" % chung.lenh("drive.py", "xac-minh", dich, "--du-an", du_an))
        return
    if a.lenh == "day-so":
        if not f_so.exists():
            raise Loi("Chưa có so-source.csv.")
        r = chay_rclone(["copy", str(f_so), dich, "--drive-import-formats", "csv", "-v"], han=600)
        if r.returncode:
            raise Loi("Đẩy sổ lỗi: %s" % (r.stderr or "").strip()[-500:])
        print("Đã đẩy sổ. Trên Drive mở thư mục '%s': file so-source tự thành Google Sheet." % dich.split(":", 1)[1])
        print("Nếu sau nhiều lần đẩy Drive hiện nhiều bản trùng tên, giữ bản mới nhất và xoá bản cũ bằng tay trên Drive.")
        print("BƯỚC TIẾP: %s" % chung.lenh("drive.py", "xac-minh", dich, "--du-an", du_an))
        return
    md = md5_drive(dich)
    khop = sai = thieu = 0
    for r in rows:
        if r["ten"] in md:
            if md[r["ten"]] == r.get("md5"):
                r["trang_thai_drive"] = "da-day-khop-md5"
                khop += 1
            else:
                r["trang_thai_drive"] = "LECH-md5"
                sai += 1
                print("  LỆCH md5: %s (sổ %s, Drive %s)" % (r["ten"], r.get("md5"), md[r["ten"]]))
        elif r.get("trang_thai_drive") != "chi-con-tren-drive":
            thieu += 1
    if a.lenh == "xac-minh":
        quet.ghi_so(f_so, rows, cot)
        print("Khớp md5: %d | lệch: %d | chưa có trên Drive: %d. Đã ghi cột trang_thai_drive." % (khop, sai, thieu))
        if sai or thieu:
            print("BƯỚC TIẾP: đẩy lại phần thiếu/lệch: %s (rclone chỉ đẩy file chưa khớp)" % chung.lenh("drive.py", "day", dich, "--du-an", du_an))
            sys.exit(1)
        print("BƯỚC TIẾP (tuỳ chọn): liệt kê clip có thể xoá trên máy: %s" % chung.lenh("drive.py", "giai-phong", dich, "--du-an", du_an))
        return
    # giai-phong
    src = du_an / "source"
    ung = []
    for r in rows:
        f = next((p for p in src.glob(r["ten"] + ".*")), None)
        if r.get("trang_thai_drive") == "da-day-khop-md5" and f and md.get(r["ten"]) == r.get("md5") and chung.md5_file(f) == r.get("md5"):
            ung.append((r, f))
    if not ung:
        print("Không có clip nào đủ điều kiện (cần md5 trên Drive = md5 sổ = md5 file trên máy).")
        return
    tong = sum(f.stat().st_size for _, f in ung) / 1e9
    print("Có %d clip đã có bản y hệt trên Drive, giải phóng được %.1f GB:" % (len(ung), tong))
    for r, f in ung:
        print("  %s (gốc: %s)" % (f.name, r["ten_goc"]))
    if not a.dong_y:
        print("CHƯA XOÁ GÌ. HỎI người dùng: 'Xoá %d file này trên máy? Bản trên Drive giữ nguyên.' Nếu họ nói đồng ý thì chạy: %s" % (len(ung), chung.lenh("drive.py", "giai-phong", dich, "--du-an", du_an, "--dong-y")))
        return
    for r, f in ung:
        f.unlink()
        r["trang_thai_drive"] = "chi-con-tren-drive"
    quet.ghi_so(f_so, rows, cot)
    print("Đã xoá %d file trên máy (chỉ trong thư mục source của dự án). File gốc ở nơi khác không đụng tới." % len(ung))


if __name__ == "__main__":
    chung.bat_loi(main)
