# -*- coding: utf-8 -*-
"""Xuất PDF từ file Word (.docx) bằng LibreOffice chạy không cửa sổ.

  python scripts/xuat_pdf.py ket-qua/cong-van.docx
  python scripts/xuat_pdf.py ket-qua/hang-loat --ra ket-qua/hang-loat-pdf      (cả thư mục, dùng ngay sau dien_csv.py)

Mỗi file chạy lần lượt (không chạy song song), có hồ sơ LibreOffice riêng và hạn giờ.
Chỉ dùng LibreOffice. Không có LibreOffice thì báo cách cài và dừng, không làm giả.
Kiểm PDF ra: có tệp, mở đầu %PDF, số trang lớn hơn 0.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

LOI_THIEU_LO = """KHÔNG TÌM THẤY LIBREOFFICE nên chưa xuất được PDF (máy không làm giả PDF).
Cách cài:
  Mac:      tải ở https://www.libreoffice.org/download/ rồi kéo vào Applications, hoặc gõ: brew install --cask libreoffice
  Windows:  tải ở https://www.libreoffice.org/download/ rồi cài, hoặc gõ: winget install TheDocumentFoundation.LibreOffice
Đã cài mà vẫn báo thiếu: chỉ đường dẫn bằng tham số --soffice "đường dẫn tới soffice" hoặc đặt biến môi trường SOFFICE."""


def tim_soffice(chi_dinh=None):
    """Tìm soffice theo thứ tự: tham số, biến SOFFICE, PATH, vị trí cài mặc định Mac/Windows."""
    ung = []
    ro = chi_dinh or os.environ.get("SOFFICE")
    if ro:  # người dùng đã chỉ đường dẫn thì chỉ dùng đường đó, sai thì báo thiếu chứ không đổi sang bản khác
        return ro if Path(ro).is_file() else None
    for ten in ("soffice", "libreoffice"):
        w = shutil.which(ten)
        if w:
            ung.append(w)
    ung.append("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    for goc in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
        ung.append(str(Path(goc) / "LibreOffice" / "program" / "soffice.exe"))
    for u in ung:
        if u and Path(u).is_file():
            return str(u)
    return None


def diet_cay(p):
    """Dừng hẳn tiến trình và các tiến trình con (soffice.bin chạy dưới soffice)."""
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, timeout=30)
        else:
            os.killpg(p.pid, signal.SIGKILL)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass


def chay_co_han(lenh, han):
    kw = {}
    if sys.platform == "win32":
        kw["creationflags"] = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    p = subprocess.Popen(lenh, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
    try:
        out, err = p.communicate(timeout=han)
    except subprocess.TimeoutExpired:
        diet_cay(p)
        try:
            p.communicate(timeout=10)
        except Exception:
            pass
        return None, f"quá hạn {han} giây, đã dừng LibreOffice"
    return p.returncode, (out + err).decode("utf-8", errors="replace").strip()


RE_TRANG = re.compile(rb"/Type\s*/Page(?![A-Za-z])")
RE_DEM = re.compile(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)|/Count\s+(\d+)[^>]*?/Type\s*/Pages\b")


def dem_trang_pdf(data):
    """Đếm trang bằng thư viện chuẩn: đếm đối tượng /Type /Page; nếu bị nén thì giải nén các luồng rồi đếm."""
    n = len(RE_TRANG.findall(data))
    tong = [int(a or b) for a, b in RE_DEM.findall(data)]
    if n == 0:
        for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
            try:
                d = zlib.decompress(m.group(1))
            except Exception:
                continue
            n += len(RE_TRANG.findall(d))
            tong += [int(a or b) for a, b in RE_DEM.findall(d)]
    return n if n else (max(tong) if tong else 0)


def kiem_pdf(path):
    """Trả (đạt?, số trang, lý do)."""
    p = Path(path)
    if not p.is_file():
        return False, 0, "không có tệp PDF"
    data = p.read_bytes()
    if len(data) == 0:
        return False, 0, "tệp PDF rỗng"
    if not data.startswith(b"%PDF"):
        return False, 0, "tệp không mở đầu bằng %PDF"
    n = dem_trang_pdf(data)
    if n <= 0:
        return False, 0, "PDF không có trang nào"
    return True, n, ""


def liet_ke(vao):
    p = Path(vao)
    if p.is_dir():
        return sorted(x for x in p.iterdir() if x.is_file() and x.suffix.lower() == ".docx" and not x.name.startswith("~$"))
    return [p]


def main():
    ap = argparse.ArgumentParser(description="Xuất PDF từ .docx bằng LibreOffice không cửa sổ")
    ap.add_argument("dau_vao", help="một file .docx hoặc một thư mục chứa các file .docx")
    ap.add_argument("--ra", help="thư mục chứa PDF (mặc định: thư mục 'pdf' cạnh file Word)")
    ap.add_argument("--soffice", help="đường dẫn soffice nếu máy để ở chỗ lạ")
    ap.add_argument("--han-giay", type=int, default=120, help="hạn mỗi file, giây (mặc định 120)")
    a = ap.parse_args()

    vao = Path(a.dau_vao)
    if not vao.exists():
        print(f"LỖI: không thấy {a.dau_vao}")
        print("KET QUA: KHONG DAT - không thấy đầu vào")
        sys.exit(2)
    ds = liet_ke(vao)
    if not ds:
        print(f"LỖI: không có file .docx nào trong {a.dau_vao}")
        print("KET QUA: KHONG DAT - không có file .docx")
        sys.exit(2)
    soffice = tim_soffice(a.soffice)
    if not soffice:
        print(LOI_THIEU_LO)
        print("KET QUA: KHONG DAT - chưa có LibreOffice")
        sys.exit(3)
    ra = Path(a.ra) if a.ra else (vao if vao.is_dir() else vao.parent) / "pdf"
    ra.mkdir(parents=True, exist_ok=True)
    print(f"LibreOffice: {soffice}")
    print(f"Chuyển {len(ds)} file, lần lượt từng file, hạn {a.han_giay} giây mỗi file. PDF ghi ở: {ra}")
    ho_so = Path(tempfile.mkdtemp(prefix="lw-lo-"))
    uri = ho_so.resolve().as_uri()
    loi = 0
    try:
        for f in ds:
            pdf = ra / (f.stem + ".pdf")
            if pdf.exists():
                pdf.unlink()
            lenh = [soffice, "--headless", "--norestore", "--nolockcheck", f"-env:UserInstallation={uri}",
                    "--convert-to", "pdf", "--outdir", str(ra), str(f)]
            ma, nd = chay_co_han(lenh, a.han_giay)
            if ma is None:
                loi += 1
                print(f"[LỖI] {f.name}: {nd}")
                continue
            ok, trang, ly = kiem_pdf(pdf)
            if ok:
                print(f"[ĐẠT] {f.name} -> {pdf.name} ({trang} trang)")
            else:
                loi += 1
                print(f"[LỖI] {f.name}: {ly}" + (f" (LibreOffice báo: {nd[:150]})" if nd else ""))
    finally:
        shutil.rmtree(ho_so, ignore_errors=True)
    print(f"Tổng: {len(ds)} file, {len(ds) - loi} đạt, {loi} lỗi.")
    if loi:
        print(f"KET QUA: KHONG DAT - {loi}/{len(ds)} file lỗi")
        sys.exit(1)
    print("KET QUA: DAT")


if __name__ == "__main__":
    main()
