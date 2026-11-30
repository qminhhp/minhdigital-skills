# -*- coding: utf-8 -*-
"""Xuất PDF bằng LibreOffice chạy không cửa sổ, hồ sơ riêng, có hạn giờ. Không có LibreOffice thì nói rõ, không làm giả PDF."""
import sys
sys.dont_write_bytecode = True

import os
import re
import shutil
import signal
import subprocess
import tempfile
import zlib
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

LOI_THIEU_LO = """CHƯA CÓ LIBREOFFICE nên chưa xuất được PDF (file Word vẫn đã tạo xong, máy không làm giả PDF).
Cách cài:
  Mac:      tải ở https://www.libreoffice.org/download/ rồi kéo vào Applications, hoặc gõ: brew install --cask libreoffice
  Windows:  tải ở https://www.libreoffice.org/download/ rồi cài, hoặc gõ: winget install TheDocumentFoundation.LibreOffice
Cài xong chạy lại đúng lệnh cũ có thêm --pdf: máy chỉ làm bù PDF, không làm lại Word.
Đã cài mà vẫn báo thiếu: chỉ đường dẫn bằng --soffice "đường dẫn tới soffice" hoặc đặt biến môi trường SOFFICE."""


def tim_soffice(chi_dinh=None):
    ro = chi_dinh or os.environ.get("SOFFICE")
    if ro:  # đã chỉ đường thì chỉ dùng đường đó
        return ro if Path(ro).is_file() else None
    ung = []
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


def _diet_cay(p):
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


def _chay(lenh, han):
    kw = {}
    if sys.platform == "win32":
        kw["creationflags"] = 0x08000000 | 0x00000200
    else:
        kw["start_new_session"] = True
    p = subprocess.Popen(lenh, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
    try:
        out, err = p.communicate(timeout=han)
    except subprocess.TimeoutExpired:
        _diet_cay(p)
        try:
            p.communicate(timeout=10)
        except Exception:
            pass
        return None, f"quá hạn {han} giây, đã dừng LibreOffice"
    return p.returncode, (out + err).decode("utf-8", errors="replace").strip()


RE_TRANG = re.compile(rb"/Type\s*/Page(?![A-Za-z])")
RE_DEM = re.compile(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)|/Count\s+(\d+)[^>]*?/Type\s*/Pages\b")


def dem_trang_pdf(data):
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
    """(đạt?, số trang, lý do)."""
    p = Path(path)
    if not p.is_file():
        return False, 0, "không có tệp PDF"
    data = p.read_bytes()
    if not data.startswith(b"%PDF"):
        return False, 0, "tệp không mở đầu bằng %PDF"
    n = dem_trang_pdf(data)
    return (n > 0), n, ("" if n > 0 else "PDF không có trang nào")


def xuat_pdf(soffice, ds_docx, thu_muc_pdf, han_moi_file=90):
    """Chuyển các .docx sang PDF trong MỘT lần chạy LibreOffice (nhanh hơn mở từng lần).
    Trả dict {đường dẫn docx: (ok, ghi chú)}. File nào thiếu PDF sau lần chung thì thử lại riêng từng file."""
    thu_muc_pdf = Path(thu_muc_pdf)
    thu_muc_pdf.mkdir(parents=True, exist_ok=True)
    ho_so = Path(tempfile.mkdtemp(prefix="bg-lo-"))
    uri = ho_so.resolve().as_uri()
    kq = {}

    def goc(ds, han):
        for f in ds:
            pdf = thu_muc_pdf / (Path(f).stem + ".pdf")
            if pdf.exists():
                pdf.unlink()
        lenh = [soffice, "--headless", "--norestore", "--nolockcheck", f"-env:UserInstallation={uri}",
                "--convert-to", "pdf", "--outdir", str(thu_muc_pdf)] + [str(f) for f in ds]
        return _chay(lenh, han)

    try:
        ds = [Path(f) for f in ds_docx]
        ma, nd = goc(ds, min(900, 60 + han_moi_file * len(ds)))
        quá_han = ma is None
        for f in ds:
            ok, n, ly = kiem_pdf(thu_muc_pdf / (f.stem + ".pdf"))
            kq[str(f)] = (ok, f"{n} trang" if ok else ly)
        if not quá_han:
            for f in ds:
                if not kq[str(f)][0]:
                    ma, nd = goc([f], 150)
                    ok, n, ly = kiem_pdf(thu_muc_pdf / (f.stem + ".pdf"))
                    kq[str(f)] = (ok, f"{n} trang" if ok else (ly + (f" ({nd[:120]})" if nd else "")))
        else:
            for f in ds:
                if not kq[str(f)][0]:
                    kq[str(f)] = (False, nd)
    finally:
        shutil.rmtree(ho_so, ignore_errors=True)
    return kq
