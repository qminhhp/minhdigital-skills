# -*- coding: utf-8 -*-
"""Bộ kiểm tự chạy của video-edit. Một lệnh, không tham số bắt buộc:

  python kiem/kiem.py             (Mac: python3 kiem/kiem.py)
  python kiem/kiem.py --json kq.json
  python kiem/kiem.py --chi P1,P6     (chỉ chạy các mã này)

Bộ kiểm KHÔNG đăng gì, KHÔNG mở trình duyệt, KHÔNG gọi mạng. Nó dựng video thật từ clip mẫu trong vi-du/ (cần ffmpeg, ffprobe, Pillow),
nên chạy mất vài phút. Mỗi lúc chỉ một ffmpeg (các lệnh chạy tuần tự). Chạy được bằng Python thường lẫn Python của môi trường ảo.

Mỗi tính năng in một dòng: ĐẠT / CHƯA ĐẠT / BỎ QUA. Mã thoát 0 khi không có CHƯA ĐẠT.
Mã P: tính năng chuỗi một lệnh. Mã L: phần dựng tay (dung.py với phiếu viết tay). Mã H: không để lại __pycache__.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SC = GOC / "scripts"
VD = GOC / "vi-du"
MAU = GOC / "mau"
CHUOI = SC / "chuoi.py"
HE = "Windows" if os.name == "nt" else ("Mac" if sys.platform == "darwin" else sys.platform)
CHI_TIET = []
MAU_MA = ["gioi-thieu-san-pham", "meo-nhanh", "ke-chuyen", "tuyen-dung", "truoc-sau"]
CHINH = ["GIỮ NHIỆT TỐT", "NẮP KHÓA CHẮC", "ĐẶT HÀNG NGAY", "DÙNG CẢ NGÀY", "BỀN ĐẸP RẺ", "LỜI CHỐT", "BẠN ĐÃ THỬ"]
PHU = ["Dùng cả ngày dài", "Bền và dễ rửa", "Nhắn tin để hỏi thêm"]
CA = {}          # kết quả dùng chung giữa các phép (ví dụ thư mục kết quả của P2)


class Hong(Exception):
    pass


class BoQua(Exception):
    pass


def can(dk, msg):
    if not dk:
        raise Hong(msg)


def co_ffmpeg():
    return bool(shutil.which("ffmpeg")) and bool(shutil.which("ffprobe"))


def co_pillow():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def moi_truong(path=None):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("PYTHONDONTWRITEBYTECODE", None)       # để chứng minh mã tự không ghi __pycache__ (không kèm -B)
    if path is not None:
        env["PATH"] = path
    return env


def chay(args, han=600, cwd=None, path=None):
    """Chạy bằng đúng trình Python đang chạy bộ kiểm (kể cả môi trường ảo). Không kèm -B."""
    ds = [str(x) for x in args]
    try:
        p = subprocess.run([sys.executable, *ds], stdin=subprocess.DEVNULL, capture_output=True, timeout=han, env=moi_truong(path), cwd=cwd)
    except subprocess.TimeoutExpired:
        raise Hong("lệnh chạy quá %d giây: %s" % (han, " ".join(ds)[:120]))
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def chuoi(args, **kw):
    return chay([CHUOI, *args], **kw)


def ffprobe_json(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)], capture_output=True, timeout=60)
    can(r.returncode == 0, "ffprobe không đọc được %s" % p)
    return json.loads(r.stdout.decode("utf-8", "replace"))


def thong_so(p):
    j = ffprobe_json(p)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return {"w": int(v["width"]), "h": int(v["height"]), "giay": float(j["format"]["duration"]), "co_tieng": any(s["codec_type"] == "audio" for s in j["streams"]),
            "codec": v.get("codec_name")}


def ff(args, han=120):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *[str(a) for a in args]], capture_output=True, timeout=han)
    can(r.returncode == 0, "ffmpeg lỗi: " + (r.stderr or b"").decode("utf-8", "replace")[-300:])


def chuan_bi_clip(thu, ten="clip", chi=None):
    w = thu / ten
    w.mkdir(parents=True)
    for p in sorted(VD.glob("*.mp4")):
        if chi is None or p.name in chi:
            shutil.copy(p, w / p.name)
    return w


def doc_json(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def lenh_cuoi(out):
    """Dòng `Bước tiếp:` cuối cùng trong phần in."""
    ds = [d for d in out.splitlines() if d.startswith("Bước tiếp:")]
    return ds[-1][len("Bước tiếp:"):].strip() if ds else ""


def tach_lenh(dong):
    """Tách dòng `Bước tiếp` thành danh sách đối số (bỏ & của PowerShell), bỏ trình Python và đường dẫn chuoi.py."""
    d = dong.strip()
    if d.startswith("& "):
        d = d[2:]
    ds = re.findall(r'"([^"]*)"|(\S+)', d)
    ds = [a or b for a, b in ds]
    return ds


def chay_dong_tiep(dong, han=900, cwd=None):
    """Chạy ĐÚNG dòng lệnh mà máy in (như trợ lý sẽ làm): kiểm luôn nó dùng đúng trình Python và đường dẫn có nháy."""
    ds = tach_lenh(dong)
    can(len(ds) >= 3, "dòng Bước tiếp quá ngắn: %r" % dong)
    can(ds[0] == sys.executable, "Bước tiếp phải in đúng trình Python đang chạy (%s), thấy %s" % (sys.executable, ds[0]))
    can(os.path.abspath(ds[1]) == os.path.abspath(str(CHUOI)), "Bước tiếp phải trỏ đúng chuoi.py (%s), thấy %s" % (CHUOI, ds[1]))
    p = subprocess.run(ds, stdin=subprocess.DEVNULL, capture_output=True, timeout=han, env=moi_truong(), cwd=cwd)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def lam_het_cong(ra, thu_muc_clip, tuy_chon_xoay=None, chu_them=None):
    """Làm như một trợ lý: đọc phiếu nháp, nhìn (ở đây: biết trước clip nào nghiêng), rồi điền chữ và xác nhận bằng LỆNH, không sửa JSON bằng tay."""
    nhap = doc_json(Path(ra) / "phieu-nhap.json")
    k = 0
    for i, c in enumerate(nhap["canh"], 1):
        ten = Path(c["file"]).name
        if "nghieng" in ten:
            rc, out = chuoi(["xoay", ra, str(i), "phai"])
            can(rc == 0, "xoay lỗi: " + out[-200:])
        for khoa, opt, yc, ds in (("chu_chinh", "--chinh", c["yeu_cau_chu_chinh"], CHINH), ("chu_phu", "--phu", c["yeu_cau_chu_phu"], PHU)):
            if yc == "bat-buoc":
                rc, out = chuoi(["chu", ra, str(i), opt, ds[k % len(ds)]])
                can(rc == 0, "chu lỗi: " + out[-200:])
                k += 1
    rc, out = chuoi(["xac-nhan", ra, "--thu-tu", "--xoay-dung-het"])
    can(rc == 0, "xac-nhan lỗi: " + out[-200:])


def khung_giua(video, t, ra_png):
    ff(["-ss", "%.2f" % t, "-i", video, "-frames:v", 1, ra_png])


def la_do(px):
    return px[0] > 170 and px[1] < 100 and px[2] < 100


# ---------------------------------------------------------------- P0 gói chép sang nơi khác vẫn chạy
def t_p0(thu):
    dich = thu / "Nơi cài thử" / "video-edit"
    shutil.copytree(GOC, dich, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    rc, out = chay([dich / "scripts" / "chuoi.py", "mau", "truoc-sau"])
    can(rc == 0 and "Trước và sau" in out and "Cảnh Trước và cảnh Sau luôn được giữ" in out, "lệnh mau lỗi ở nơi cài khác: " + out[-300:])
    rc, out = chay([dich / "scripts" / "chuoi.py", "mau"])
    can(rc == 0 and all(m in out for m in MAU_MA), "danh sách mẫu thiếu: " + out[-300:])
    can(not list(dich.rglob("__pycache__")), "để lại __pycache__ ở nơi cài khác")
    return "chạy từ nơi cài có dấu cách và chữ có dấu; không dựa vào đường dẫn kho nguồn"


# ---------------------------------------------------------------- P1 một lệnh chạy chuỗi tới cổng đầu
def t_p1(thu):
    can(co_ffmpeg(), "")
    clip = chuan_bi_clip(thu)
    truoc = sorted(p.name for p in clip.iterdir())
    w = thu / "p1"
    w.mkdir()
    ra = w / "kq"
    rc, out = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3, "phải dừng ở cổng (mã 3), thấy mã %d: %s" % (rc, out[-500:]))
    can("DỪNG Ở CỔNG (không phải lỗi)" in out and "CỔNG 1/3" in out and "CỔNG 3/3" in out, "thiếu khối cổng: " + out[-600:])
    for f in ("phieu-nhap.json", "so-tien-do.json", "do-clip.json", "luoi-tong-quan-1.jpg"):
        can((ra / f).exists(), "thiếu " + f)
    luoi = sorted((ra / "luoi").glob("*.jpg"))
    can(len(luoi) == 6, "cần 6 ảnh lưới, thấy %d" % len(luoi))
    can(all(p.stat().st_size > 2000 for p in luoi), "ảnh lưới rỗng")
    nhap = doc_json(ra / "phieu-nhap.json")
    can(len(nhap["canh"]) == 6, "6 clip phải ra 6 cảnh, thấy %d" % len(nhap["canh"]))
    can([c["id"] for c in nhap["canh"]] == ["mo", "noi-bat", "noi-bat-2", "su-dung", "chi-tiet", "ket"], "thứ tự vai sai: %s" % [c["id"] for c in nhap["canh"]])
    can(all(c["chu_chinh"] == "" and c["chu_phu"] == "" for c in nhap["canh"]), "mẫu phải để TRỐNG chữ nội dung")
    can(all(c["goi_y_chu_chinh"] for c in nhap["canh"]), "thiếu gợi ý chữ")
    can(not video_co(ra), "chưa qua cổng mà đã dựng video")
    can(sorted(p.name for p in clip.iterdir()) == truoc, "máy ghi tệp vào thư mục clip nguồn")
    d = lenh_cuoi(out)
    can('"%s"' % sys.executable in d and '"%s"' % CHUOI in d and '"%s"' % ra in d, "dòng Bước tiếp thiếu nháy kép, trình Python hoặc đường dẫn đầy đủ: " + d)
    can("--mau gioi-thieu-san-pham" in d, "Bước tiếp thiếu --mau")
    CA["p1"] = (clip, ra)
    return "đo 6 clip, 6 ảnh lưới + ảnh tổng quan, phiếu nháp 6 cảnh (chữ để trống), dừng ở 3 cổng, không ghi vào thư mục clip, Bước tiếp có nháy kép"


def video_co(ra):
    return (Path(ra) / "video.mp4").exists()


# ---------------------------------------------------------------- P2 làm hết cổng bằng lệnh sửa, chạy lại ĐÚNG lệnh cũ ra video
def t_p2(thu):
    can(co_ffmpeg() and co_pillow(), "")
    can("p1" in CA, "cần P1 đạt trước")
    clip, ra = CA["p1"]
    # cổng chữ: nêu tên cảnh và tên clip
    rc, out = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra])
    can(rc == 3 and "chưa viết" in out and "01-toan-canh.mp4" in out, "cổng chữ phải nêu cảnh và tên clip: " + out[-500:])
    dong = lenh_cuoi(out)                 # đúng dòng lệnh máy in ở lần dừng này
    lam_het_cong(ra, clip)
    nhap = doc_json(ra / "phieu-nhap.json")
    can(nhap["da_xac_nhan_thu_tu"] and all(c["xoay_xac_nhan"] for c in nhap["canh"]), "xac-nhan chưa ghi")
    can(nhap["canh"][4]["xoay"] == "phai", "clip nghiêng phải được đặt phai")
    # chạy lại ĐÚNG dòng lệnh máy đã in
    rc, out = chay_dong_tiep(dong, han=900)
    can(rc == 0, "chạy lại sau khi qua cổng phải xong (mã 0), thấy %d: %s" % (rc, out[-900:]))
    v = ra / "video.mp4"
    can(v.exists() and (ra / "anh-xem-nhanh.jpg").exists() and (ra / "video-xem.jpg").exists(), "thiếu video hoặc ảnh xem nhanh")
    ts = thong_so(v)
    can((ts["w"], ts["h"]) == (1080, 1920) and ts["co_tieng"] and ts["codec"] == "h264", "video sai định dạng: %s" % ts)
    can("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===" in out and "=== HẾT KHỐI ===" in out, "thiếu khối dán cho người dùng")
    can("CHƯA ĐẠT:" not in out, "kiểm báo CHƯA ĐẠT: " + out[-700:])
    can('chữ chính "%s"' % CHINH[0] in out and "Mở đầu: thấy sản phẩm" in out, "khối dán thiếu tên cảnh hoặc chữ")
    can(re.search(r"Máy kiểm bản xuất: \d+ ĐẠT, 0 CHƯA ĐẠT", out) is not None, "dòng tổng kiểm sai: " + out[-500:])
    can("Việc còn lại của trợ lý: mở ảnh xem nhanh" in out, "thiếu dặn trợ lý mở ảnh xem nhanh")
    CA["p2"] = (clip, ra, ts)
    return "qua cổng bằng lệnh chu, xoay, xac-nhan; chạy đúng dòng Bước tiếp ra video 1080x1920 H.264 có tiếng; kiểm không CHƯA ĐẠT; có ảnh xem nhanh và khối dán"


# ---------------------------------------------------------------- P3 chạy lại làm tiếp
def t_p3(thu):
    can(co_ffmpeg() and co_pillow(), "")
    can("p2" in CA, "cần P2 đạt trước")
    clip, ra, _ = CA["p2"]
    v = ra / "video.mp4"
    m0 = v.stat().st_mtime_ns
    rc, out = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra])
    can(rc == 0 and "giữ nguyên" in out and "không dựng lại" in out, "chạy lại khi không đổi gì phải giữ nguyên: " + out[-400:])
    can(not re.search(r"đo clip \d+/\d+:", out), "chạy lại không được đo lại clip đã đo")
    can(v.stat().st_mtime_ns == m0, "video bị dựng lại dù không đổi")
    # cắt ngang giữa lúc dựng: hạn 1 giây, rồi chạy lại đúng lệnh cũ
    w = thu / "p3"
    w.mkdir()
    clip2 = chuan_bi_clip(w)
    ra2 = w / "kq"
    rc, out = chuoi(["chay", clip2, "--mau", "truoc-sau", "--ra", ra2], cwd=w)
    can(rc == 3, "p3: phải dừng ở cổng: " + out[-300:])
    lam_het_cong(ra2, clip2)
    luoi = sorted((ra2 / "luoi").glob("*.jpg"))
    mt = {p.name: p.stat().st_mtime_ns for p in luoi}
    rc, out = chuoi(["chay", clip2, "--mau", "truoc-sau", "--ra", ra2, "--han", "1"], cwd=w)
    can(rc == 1 and "Quá hạn" in out and "ĐÚNG lệnh cũ" in out, "quá hạn phải báo mã 1 và nói chạy lại đúng lệnh cũ (mã %d): %s" % (rc, out[-400:]))
    rc, out = chuoi(["chay", clip2, "--mau", "truoc-sau", "--ra", ra2], han=900, cwd=w)
    can(rc == 0 and not re.search(r"đo clip \d+/\d+:", out), "chạy lại sau khi bị cắt phải xong mà không đo lại clip (mã %d): %s" % (rc, out[-500:]))
    can({p.name: p.stat().st_mtime_ns for p in luoi} == mt, "ảnh lưới bị làm lại")
    can((ra2 / "video.mp4").exists(), "chạy lại không ra video")
    so = doc_json(ra2 / "so-tien-do.json")
    can(so["buoc"]["dung"]["khoa"] and so["buoc"]["kiem"]["tom"], "sổ tiến độ thiếu bước dựng hoặc kiểm")
    return "chạy lại khi không đổi: giữ video, không đo lại; bị cắt do quá hạn thì chạy lại đúng lệnh cũ làm tiếp, ảnh lưới không làm lại"


# ---------------------------------------------------------------- P4 năm mẫu
def t_p4(thu):
    ds = {}
    for ma in MAU_MA:
        p = MAU / (ma + ".json")
        can(p.exists(), "thiếu mẫu " + ma)
        m = doc_json(p)
        can(m["ma"] == ma and len(m["vai"]) >= 4, "mẫu %s sai khung" % ma)
        ids = [v["id"] for v in m["vai"]]
        can(len(set(ids)) == len(ids), "mẫu %s trùng mã vai" % ma)
        ups = sorted(v["uu_tien"] for v in m["vai"])
        can(ups == list(range(1, len(ups) + 1)), "mẫu %s: uu_tien phải là 1..n không trùng" % ma)
        for v in m["vai"]:
            can(v["giay"][0] < v["giay"][1] and v["chu_chinh"]["goi_y"] and v["chu_phu"]["goi_y"], "mẫu %s vai %s thiếu độ dài hoặc gợi ý chữ" % (ma, v["id"]))
            can(v["chu_chinh"]["che_do"] in ("bat-buoc", "tuy-chon", "khong") and v["chu_phu"]["che_do"] in ("bat-buoc", "tuy-chon", "khong"), "chế độ chữ lạ")
        can(m["nhac"]["che_do"] in ("nen", "nho", "rat-nho", "khong"), "chế độ nhạc lạ")
        ds[ma] = (len(m["vai"]), tuple(ids), m["nhac"]["che_do"], tuple(v["chu_chinh"]["che_do"] for v in m["vai"]),
                  tuple(v["chu_phu"]["che_do"] for v in m["vai"]), tuple(tuple(v["giay"]) for v in m["vai"]), tuple(m["tong_giay_goi_y"]))
    can(len(set(ds.values())) == 5, "5 mẫu phải khác nhau thật")
    can(len({d[0] for d in ds.values()}) >= 3, "số vai quá giống nhau giữa các mẫu")
    can(len({d[2] for d in ds.values()}) >= 3, "chế độ nhạc quá giống nhau")
    can(len({d[1] for d in ds.values()}) == 5 and all(len(set(d[1]) & set(e[1])) < max(len(d[1]), len(e[1])) - 1 for k, d in ds.items() for j, e in ds.items() if k < j), "vai các mẫu trùng nhau quá")
    can(len({d[3] for d in ds.values()}) == 5, "khung chữ chính các mẫu trùng nhau")
    for ma in MAU_MA:
        rc, out = chuoi(["mau", ma])
        can(rc == 0 and "chữ chính [" in out and "chữ phụ" in out and "Cần ít nhất" in out, "lệnh mau %s lỗi" % ma)
    return "5 mẫu có số vai, độ dài từng cảnh, chữ bắt buộc hoặc tuỳ chọn, nhạc khác nhau; mọi vai có gợi ý chữ, không có chữ điền sẵn"


def t_p4d(thu):
    can(co_ffmpeg() and co_pillow(), "")
    kq = []
    w = thu / "p4d"
    w.mkdir()
    clip = chuan_bi_clip(w)
    ds_tuyen = w / "ds-tuyen.txt"
    ds_tuyen.write_text("# chỉ bốn clip, để thử thiếu clip\n01-toan-canh.mp4\n02-diem-noi-bat.mp4\n05-nghieng.mp4\n06-co-the-xoay.mp4\n", encoding="utf-8")
    for ma in MAU_MA:
        ra = w / ("kq-" + ma)
        them = []
        if ma == "tuyen-dung":
            them = ["--danh-sach", ds_tuyen]
        rc, out = chuoi(["chay", clip, "--mau", ma, "--ra", ra, *them], cwd=w)
        can(rc == 3, "%s: phải dừng ở cổng, mã %d: %s" % (ma, rc, out[-300:]))
        nhap = doc_json(ra / "phieu-nhap.json")
        can(all(c["chu_chinh"] == "" and c["chu_phu"] == "" for c in nhap["canh"]), "%s: mẫu điền sẵn chữ" % ma)
        lam_het_cong(ra, clip)
        rc, out = chuoi(["chay", clip, "--mau", ma, "--ra", ra, *them], han=900, cwd=w)
        can(rc == 0, "%s: dựng phải xong, mã %d: %s" % (ma, rc, out[-700:]))
        v = ra / "video.mp4"
        ts = thong_so(v)
        can((ts["w"], ts["h"]) == (1080, 1920), "%s: sai khung" % ma)
        nhap = doc_json(ra / "phieu-nhap.json")
        tong = sum((c["den"] or 0) - c["tu"] for c in nhap["canh"])
        can(abs(ts["giay"] - tong) < 0.7, "%s: độ dài video %.1f lệch tổng cảnh %.1f" % (ma, ts["giay"], tong))
        can(re.search(r"Máy kiểm bản xuất: \d+ ĐẠT, 0 CHƯA ĐẠT", out) is not None, "%s: kiểm có CHƯA ĐẠT: %s" % (ma, out[-600:]))
        kq.append("%s %d cảnh %.0f giây" % (ma, len(nhap["canh"]), ts["giay"]))
        CA["mau-" + ma] = ra
    return "dựng đủ 5 mẫu ra video đạt kiểm: " + "; ".join(kq)


# ---------------------------------------------------------------- P5 xếp clip vào vai
def t_p5(thu):
    can(co_ffmpeg(), "")
    w = thu / "p5"
    w.mkdir()
    clip = chuan_bi_clip(w)
    t = ["--thu"]

    def xem(ma, *them, rc_mong=0):
        rc, out = chuoi(["chay", clip, "--mau", ma, "--ra", w / ("kq-" + ma), *them, *t], cwd=w)
        can(rc == rc_mong, "%s %s: mã %d, mong %d: %s" % (ma, them, rc, rc_mong, out[-500:]))
        return out

    def dong_canh(out, n):
        m = re.search(r"^\s*%d\s*\|\s*(.*?)\s*\|\s*(\S+)\s*\|" % n, out, re.M)
        return (m.group(1).strip(), m.group(2)) if m else (None, None)
    # theo thứ tự tệp
    o = xem("gioi-thieu-san-pham")
    can(dong_canh(o, 1)[1] == "01-toan-canh.mp4" and dong_canh(o, 6)[1] == "06-co-the-xoay.mp4", "xếp theo thứ tự tệp sai: " + o[-700:])
    can("THỪA CLIP: đã thêm cảnh cho vai Điểm nổi bật (+1)" in o, "thiếu ghi chú thừa clip")
    can("ĐÂY CHỈ LÀ XEM TRƯỚC" in o.upper() or "chỉ là xem trước" in o, "xem trước phải nói rõ là xem trước")
    # theo danh sách của người dùng
    ds = w / "ds.txt"
    ds.write_text("﻿06-co-the-xoay.mp4\n\n# bỏ qua dòng này\n03-dung-that.mp4\n01-toan-canh.mp4\n02-diem-noi-bat.mp4\n", encoding="utf-8")
    o = xem("meo-nhanh", "--danh-sach", ds)
    can(dong_canh(o, 1)[1] == "06-co-the-xoay.mp4" and dong_canh(o, 4)[1] == "02-diem-noi-bat.mp4", "xếp theo danh sách sai: " + o[-700:])
    can("danh sách trong ds.txt" in o, "phải nói xếp theo danh sách")
    # chỉ định vai
    o = xem("gioi-thieu-san-pham", "--gan", "ket=02-diem-noi-bat.mp4")
    can(dong_canh(o, 6)[1] == "02-diem-noi-bat.mp4" and dong_canh(o, 1)[1] == "01-toan-canh.mp4" and dong_canh(o, 2)[1] == "03-dung-that.mp4", "--gan sai: " + o[-700:])
    # thiếu clip: ba clip vào mẫu giới thiệu: bỏ Dùng thật rồi Chi tiết
    ds3 = w / "ds3.txt"
    ds3.write_text("01-toan-canh.mp4\n02-diem-noi-bat.mp4\n03-dung-that.mp4\n", encoding="utf-8")
    o = xem("gioi-thieu-san-pham", "--danh-sach", ds3)
    can("THIẾU CLIP: đã bỏ vai" in o and "Dùng thật" in o and "Chi tiết" in o, "thiếu clip phải nói bỏ vai nào: " + o[-600:])
    can(dong_canh(o, 3)[1] == "03-dung-that.mp4" and "Chốt" in dong_canh(o, 3)[0], "cảnh kết phải được giữ khi thiếu clip: " + o[-500:])
    # thiếu quá mức
    ds2 = w / "ds2.txt"
    ds2.write_text("01-toan-canh.mp4\n02-diem-noi-bat.mp4\n", encoding="utf-8")
    o = xem("gioi-thieu-san-pham", "--danh-sach", ds2, rc_mong=3)
    can("cần ít nhất 3 clip" in o and "không tự lặp" in o, "thiếu quá mức phải dừng và nói rõ: " + o[-500:])
    # mẫu ít cảnh nhận được 2 clip
    o = xem("truoc-sau", "--danh-sach", ds2)
    can(dong_canh(o, 1)[0].startswith("Trước") and dong_canh(o, 2)[0].startswith("Sau"), "trước-sau với 2 clip phải ra Trước và Sau: " + o[-500:])
    # thừa clip: mẫu trước-sau có 6 clip, tối đa 5 cảnh
    o = xem("truoc-sau")
    can("CLIP THỪA, KHÔNG DÙNG" in o and "06-co-the-xoay.mp4" in o.split("CLIP THỪA, KHÔNG DÙNG")[1], "clip thừa phải được liệt kê tên: " + o[-500:])
    # clip trong danh sách không có thật: dừng, nêu dòng
    bad = w / "bad.txt"
    bad.write_text("01-toan-canh.mp4\nkhong-co-that.mp4\n", encoding="utf-8")
    o = xem("meo-nhanh", "--danh-sach", bad, rc_mong=2)
    can("khong-co-that.mp4" in o and "dòng 2" in o, "clip không có thật phải nêu tên và dòng: " + o[-400:])
    return "xếp theo thứ tự tệp, theo danh sách (bỏ dòng trống và chú thích), theo --gan; thiếu clip bỏ vai ít quan trọng và nói rõ; dưới mức tối thiểu thì dừng; thừa clip liệt kê tên; danh sách sai thì dừng nêu dòng"


# ---------------------------------------------------------------- P6 chữ giữ chỗ và chữ quá dài thì dừng
def t_p6(thu):
    can(co_ffmpeg() and co_pillow(), "")
    w = thu / "p6"
    w.mkdir()
    clip = chuan_bi_clip(w)
    ra = w / "kq"
    rc, out = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3, "p6: dừng ở cổng đầu")
    lam_het_cong(ra, clip)
    nhap = doc_json(ra / "phieu-nhap.json")
    goi_y = nhap["canh"][0]["goi_y_chu_chinh"]
    kq = []
    for ten, chu in (("chữ gợi ý chép nguyên", goi_y), ("[[Tên sản phẩm]]", "[[Tên sản phẩm]]"), ("<<viết ở đây>>", "<<viết ở đây>>"), ("...", "Giữ nóng...")):
        rc, o = chuoi(["chu", ra, "1", "--chinh", chu])
        can(rc == 0 and "CẢNH BÁO" in o, "lệnh chu phải cảnh báo chữ giữ chỗ (%s): %s" % (ten, o[-300:]))
        bt = lenh_cuoi(o)
        can("đã ghi, nhưng cổng chữ sẽ chặn khi dựng" in o and " chu " in bt and " chay " not in bt and "<chữ chính mới>" in bt,
            "chu còn CẢNH BÁO thì phải nói đã ghi nhưng cổng chặn, và Bước tiếp là lệnh sửa chữ (không phải chay) (%s): %s" % (ten, o[-500:]))
        rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
        can(rc == 3 and "chữ giữ chỗ" in o.replace("giữ chỗ", "giữ chỗ") and "CỔNG" in o, "còn chữ giữ chỗ (%s) mà không dừng, mã %d: %s" % (ten, rc, o[-400:]))
        can(not video_co(ra), "còn chữ giữ chỗ (%s) mà vẫn dựng ra video" % ten)
        kq.append(ten)
    # người dùng tự sửa JSON bằng tay thành chữ giữ chỗ
    rc, o = chuoi(["chu", ra, "1", "--chinh", CHINH[0]])
    can(rc == 0, "chu lỗi")
    can("cổng chữ sẽ chặn" not in o and " chay " in lenh_cuoi(o), "chu không có cảnh báo thì Bước tiếp phải là lệnh chay: " + o[-300:])
    p = ra / "phieu-nhap.json"
    d = doc_json(p)
    d["canh"][1]["chu_chinh"] = "XXX"
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3 and not video_co(ra) and "cảnh 2" in o, "sửa JSON tay thành XXX phải bị chặn: " + o[-400:])
    # chữ quá dài (3 dòng) và chữ chính + chữ phụ chồng nhau
    rc, o = chuoi(["chu", ra, "2", "--chinh", "ĐIỂM NỔI BẬT"])
    rc, o = chuoi(["chu", ra, "1", "--chinh", "MỘT ĐOẠN CHỮ RẤT DÀI KHÔNG THỂ VỪA HAI DÒNG TRÊN KHUNG HÌNH ĐỨNG"])
    can(re.search(r"chữ chính dài \d+ dòng", o) is not None, "lệnh chu phải cảnh báo chữ quá dài: " + o[-300:])
    can("đã ghi, nhưng cổng chữ sẽ chặn khi dựng" in o and " chu " in lenh_cuoi(o) and " chay " not in lenh_cuoi(o), "chữ quá dài: Bước tiếp phải là lệnh sửa chữ: " + o[-400:])
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3 and "dài" in o and not video_co(ra), "chữ quá dài phải bị chặn trước khi dựng: " + o[-400:])
    # chữ chính 2 dòng + chữ phụ 2 dòng: máy đẩy chữ phụ xuống, KHÔNG còn báo chồng nhau
    rc, o = chuoi(["chu", ra, "1", "--chinh", "NẮP KHÓA CHẮC CHẮN", "--phu", "Một dòng phụ khá dài cần hai dòng chữ trên hình"])
    can(rc == 0 and "chồng" not in o and "CẢNH BÁO" not in o, "chữ chính 2 dòng + chữ phụ 2 dòng không được báo chồng: " + o[-400:])
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra, "--thu"], cwd=w)
    can(rc == 0 and "chồng" not in o and "không đủ chỗ" not in o, "xem trước không được chặn chữ 2 dòng + 2 dòng: " + o[-400:])
    # ca chồng THẬT còn lại (khung thấp, không đủ chỗ): câu báo nêu số dòng, số đo, số ký tự và dặn hỏi lại người dùng
    p = ra / "phieu-nhap.json"
    d = doc_json(p)
    d["khung"] = [1080, 600]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3 and not video_co(ra) and re.search(r"chữ chính 2 dòng và chữ phụ 2 dòng không đủ chỗ trong khung cao 600 px", o) is not None
        and re.search(r"tối đa khoảng \d+ ký tự", o) is not None and "hỏi lại họ" in o, "ca không đủ chỗ phải bị chặn kèm số đo: " + o[-700:])
    d["khung"] = [1080, 1920]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    # chữ bắt buộc để trống
    rc, o = chuoi(["chu", ra, "1", "--chinh", CHINH[0], "--phu", PHU[0]])
    rc, o = chuoi(["chu", ra, "6", "--bo-chinh"])
    can(rc == 0, "bo-chinh lỗi")
    return "chữ gợi ý chép nguyên, [[ ]], << >>, ..., XXX sửa tay, chữ 3 dòng đều bị chặn trước khi dựng và không ra video; chữ chính 2 dòng + chữ phụ 2 dòng được nhận (máy đẩy chữ phụ xuống); ca thật sự không đủ chỗ bị chặn kèm số dòng, số đo, số ký tự; --bo-chinh là quyết định rõ của người dùng"


# ---------------------------------------------------------------- P7 chiều xoay
def t_p7(thu):
    can(co_ffmpeg() and co_pillow(), "")
    can("p1" in CA and "p2" in CA, "cần P1 và P2 đạt trước")
    clip, ra, ts = CA["p2"]
    nhap = doc_json(ra / "phieu-nhap.json")
    # máy không tự đoán: ngay sau lần quét đầu clip nghiêng vẫn là khong và chưa xác nhận (xem P1 ra khác)
    ra1 = CA["p1"][1]
    d1 = doc_json(ra1 / "phieu-nhap.json") if (ra1 / "phieu-nhap.json").exists() else None
    can(d1 is not None, "thiếu phiếu của P1")
    # đọc lại phiếu gốc của P1 đã bị P2 sửa; kiểm bằng một lần quét mới
    w = thu / "p7"
    w.mkdir()
    clip2 = chuan_bi_clip(w)
    ra2 = w / "kq"
    rc, out = chuoi(["chay", clip2, "--mau", "gioi-thieu-san-pham", "--ra", ra2], cwd=w)
    can(rc == 3 and "CỔNG 2/3: CHIỀU XOAY" in out or "CHIỀU XOAY" in out, "phải có cổng chiều xoay: " + out[-300:])
    n2 = doc_json(ra2 / "phieu-nhap.json")
    can(all(c["xoay"] == "khong" and not c["xoay_xac_nhan"] for c in n2["canh"]), "máy không được tự đoán hay tự xác nhận chiều xoay")
    can("phai (xoay 90 độ theo chiều kim đồng hồ" in out, "cổng xoay phải giải thích khong/trai/phai/180")
    # hình thật: cảnh 5 (clip nằm nghiêng, đặt phai) và cảnh 6 (cờ xoay trong tệp) phải có dải đỏ ở mép TRÊN
    from PIL import Image
    t = 0.0
    mid = []
    for c in nhap["canh"]:
        d = (c["den"] or 0) - c["tu"]
        mid.append(t + d / 2.0)
        t += d
    ket = {}
    for i in (3, 4, 5):
        png = thu / ("p7-%d.png" % (i + 1))
        khung_giua(ra / "video.mp4", mid[i], png)
        im = Image.open(png).convert("RGB")
        ket[i] = (im.getpixel((540, 40)), im.getpixel((30, 960)))
    can(la_do(ket[4][0]) and not la_do(ket[4][1]), "clip nghiêng sau khi đặt phai phải có dải đỏ ở mép trên, không ở bên trái: %s" % (ket[4],))
    can(la_do(ket[5][0]) and not la_do(ket[5][1]), "clip có cờ xoay trong tệp phải đứng thẳng (dải đỏ mép trên): %s" % (ket[5],))
    # đối chứng: đặt sai (khong) thì dải đỏ nằm bên trái, chứng tỏ giá trị xoay có tác dụng thật
    w2 = thu / "p7b"
    w2.mkdir()
    cl = w2 / "clip"
    cl.mkdir()
    shutil.copy(VD / "05-nghieng.mp4", cl / "a.mp4")
    shutil.copy(VD / "01-toan-canh.mp4", cl / "b.mp4")
    ra3 = w2 / "kq"
    rc, out = chuoi(["chay", cl, "--mau", "truoc-sau", "--ra", ra3], cwd=w2)
    can(rc == 3, "p7b dừng ở cổng")
    rc, out = chuoi(["chu", ra3, "1", "--chinh", "TRƯỚC"])
    rc, out = chuoi(["chu", ra3, "2", "--chinh", "SAU"])
    rc, out = chuoi(["xac-nhan", ra3, "--thu-tu", "--xoay-dung-het"])
    rc, out = chuoi(["chay", cl, "--mau", "truoc-sau", "--ra", ra3], han=900, cwd=w2)
    can(rc == 0, "p7b dựng: " + out[-400:])
    n3 = doc_json(ra3 / "phieu-nhap.json")
    png = thu / "p7-sai.png"
    khung_giua(ra3 / "video.mp4", ((n3["canh"][0]["den"] or 0) / 2.0), png)
    im = Image.open(png).convert("RGB")
    can(la_do(im.getpixel((20, 960))) and not la_do(im.getpixel((540, 40))), "đặt sai xoay thì dải đỏ phải nằm bên trái (chứng minh phép thử nhạy): %s %s" % (im.getpixel((20, 960)), im.getpixel((540, 40))))
    return "máy không tự đoán xoay; clip nghiêng đặt phai thì dải đỏ lên mép trên, clip có cờ xoay trong tệp đứng thẳng; để sai thì dải đỏ ở bên trái (phép thử nhạy)"


# ---------------------------------------------------------------- P8 lệnh sửa từng ô
def t_p8(thu):
    can(co_ffmpeg(), "")
    w = thu / "p8"
    w.mkdir()
    clip = chuan_bi_clip(w)
    ra = w / "kq"
    rc, out = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3, "p8 dừng ở cổng")
    p = ra / "phieu-nhap.json"

    def doc():
        return doc_json(p)
    b0 = p.read_bytes()
    rc, o = chuoi(["chu", ra, "2", "--chinh", "ĐIỂM NỔI BẬT", "--thu"])
    can(rc == 0 and "XEM TRƯỚC" in o.upper() and p.read_bytes() == b0, "--thu không được ghi: " + o[-300:])
    rc, o = chuoi(["chu", ra, "2", "--chinh", "ĐIỂM NỔI BẬT", "--phu", "Giải thích ngắn"])
    can(rc == 0 and "ĐÃ GHI" in o and doc()["canh"][1]["chu_chinh"] == "ĐIỂM NỔI BẬT" and doc()["canh"][1]["chu_phu"] == "Giải thích ngắn", "chu không ghi: " + o[-300:])
    can((ra / "phieu-nhap.truoc.json").exists(), "thiếu bản trước khi sửa")
    can("Bước tiếp:" in o, "lệnh sửa phải in Bước tiếp")
    rc, o = chuoi(["chu", ra, "noi-bat", "--chinh", "THEO MÃ VAI"])
    can(rc == 0 and doc()["canh"][1]["chu_chinh"] == "THEO MÃ VAI", "địa chỉ cảnh bằng mã vai lỗi")
    rc, o = chuoi(["chu", ra, "02-diem-noi-bat", "--chinh", "THEO TÊN CLIP"])
    can(rc == 0 and doc()["canh"][1]["chu_chinh"] == "THEO TÊN CLIP", "địa chỉ cảnh bằng tên clip lỗi")
    rc, o = chuoi(["xac-nhan", ra, "--thu-tu"])
    can(doc()["da_xac_nhan_thu_tu"], "xác nhận thứ tự không ghi")
    f2, f3 = doc()["canh"][1]["file"], doc()["canh"][2]["file"]
    rc, o = chuoi(["doi-cho", ra, "2", "3"])
    d = doc()
    can(rc == 0 and d["canh"][1]["file"] == f3 and d["canh"][2]["file"] == f2 and not d["da_xac_nhan_thu_tu"], "doi-cho lỗi hoặc không mở lại cổng thứ tự: " + o[-300:])
    can([c["vai"] for c in d["canh"]][:3] == ["mo", "noi-bat", "noi-bat"], "doi-cho không được đổi vai")
    rc, o = chuoi(["doi-clip", ra, "1", "03-dung-that.mp4"])
    can(rc == 0 and Path(doc()["canh"][0]["file"]).name == "03-dung-that.mp4" and not doc()["canh"][0]["xoay_xac_nhan"], "doi-clip lỗi: " + o[-300:])
    rc, o = chuoi(["cat", ra, "1", "--tu", "1", "--den", "3.5"])
    can(rc == 0 and doc()["canh"][0]["tu"] == 1 and doc()["canh"][0]["den"] == 3.5, "cat lỗi")
    rc, o = chuoi(["cat", ra, "1", "--tu", "5", "--den", "3"])
    can(rc == 2 and "Mốc cắt sai" in o, "cat sai mốc phải báo lỗi mã 2")
    rc, o = chuoi(["xoay", ra, "5", "phai"])
    can(rc == 0 and doc()["canh"][4]["xoay"] == "phai" and doc()["canh"][4]["xoay_xac_nhan"], "xoay lỗi")
    rc, o = chuoi(["xoay", ra, "5", "ngang"])
    can(rc == 2 and "khong, trai, phai, 180" in o, "xoay giá trị lạ phải báo lỗi rõ")
    rc, o = chuoi(["bo-canh", ra, "6"])
    can(rc == 0 and len(doc()["canh"]) == 5 and "mở đầu" not in o, "bo-canh lỗi: " + o[-300:])
    rc, o = chuoi(["bo-canh", ra, "99"])
    can(rc == 2 and "Không có cảnh 99" in o, "cảnh không có phải báo lỗi rõ: " + o[-200:])
    rc, o = chuoi(["tuy-chon", ra, "--nhac", VD / "nhac-mau.m4a", "--am-luong", "0.1"])
    can(rc == 0 and doc()["nhac"]["file"] and doc()["nhac"]["am_luong"] == 0.1, "tuy-chon nhạc lỗi: " + o[-300:])
    rc, o = chuoi(["tuy-chon", ra, "--khong-nhac"])
    can(rc == 0 and doc()["nhac"]["file"] is None, "bỏ nhạc lỗi")
    rc, o = chuoi(["tuy-chon", ra, "--nhac", w / "khong-co.m4a"])
    can(rc == 2 and "Không thấy tệp nhạc" in o, "nhạc không có thật phải báo lỗi")
    rc, o = chuoi(["trang-thai", ra])
    can(rc == 3 and "CỔNG" in o and "BẢY BƯỚC" in o and "Bước tiếp:" in o, "trang-thai phải liệt kê bảy bước và cổng: " + o[-400:])
    return "chu (số cảnh, mã vai, tên clip), doi-cho, doi-clip, cat, xoay, bo-canh, tuy-chon, xac-nhan đều ghi đúng; --thu không ghi; sai tham số báo lỗi rõ; mỗi lệnh in Bước tiếp"


# ---------------------------------------------------------------- P9 kiểm bản xuất bắt lỗi
def t_p9(thu):
    can(co_ffmpeg() and co_pillow(), "")
    can("p2" in CA, "cần P2 đạt trước")
    clip, ra_ok, _ = CA["p2"]
    nhap = doc_json(ra_ok / "phieu-nhap.json")
    tong = sum((c["den"] or 0) - c["tu"] for c in nhap["canh"])
    rc, out = chuoi(["kiem", ra_ok])
    can(rc == 0 and "CHƯA ĐẠT:" not in out, "bản tốt phải qua kiểm: " + out[-500:])
    moc, t = [], 0.0
    for c in nhap["canh"]:
        d = (c["den"] or 0) - c["tu"]
        moc.append((t, t + d))
        t += d

    def hong(ten, loc_video, bat):
        ra = thu / ("p9-" + ten)
        shutil.copytree(ra_ok, ra)
        v = ra / "video.mp4"
        v.unlink()
        loc_video(v)
        rc, o = chuoi(["kiem", ra], han=300)
        can(rc == 1, "%s: phải CHƯA ĐẠT (mã 1), thấy mã %d: %s" % (ten, rc, o[-600:]))
        can("CHƯA ĐẠT" in o and bat(o), "%s: lý do không nêu đúng: %s" % (ten, o[-900:]))
        return ten
    ok = []
    D = "%.2f" % tong
    # 1 sai khung
    ok.append(hong("sai-khung", lambda v: ff(["-f", "lavfi", "-i", "color=c=blue:s=720x1280:r=30:d=%s" % D, "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=48000", "-t", D,
                                              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", v]),
                   lambda o: re.search(r"^\s*CHƯA ĐẠT\s+Định dạng chuẩn.*720x1280", o, re.M) is not None))
    # 2 khung đen ở cảnh 3
    a, b = moc[2]
    ok.append(hong("khung-den", lambda v: ff(["-f", "lavfi", "-i", "color=c=blue:s=1080x1920:r=30:d=%s" % D, "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=48000", "-t", D,
                                              "-vf", "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,%.2f,%.2f)'" % (a + 0.2, b - 0.2),
                                              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", v]),
                   lambda o: re.search(r"^\s*CHƯA ĐẠT\s+Không có khung đen.*khung đen từ giây.*cảnh 3", o, re.M) is not None))
    # 3 mất tiếng
    ok.append(hong("mat-tieng", lambda v: ff(["-f", "lavfi", "-i", "color=c=blue:s=1080x1920:r=30:d=%s" % D, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", D,
                                              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", v]),
                   lambda o: re.search(r"^\s*CHƯA ĐẠT\s+Có tiếng, không mất tiếng.*gần như im", o, re.M) is not None))
    # 4 chữ chính không hiện (video đúng khung, có tiếng, không có chữ vàng)
    ok.append(hong("mat-chu", lambda v: ff(["-f", "lavfi", "-i", "color=c=blue:s=1080x1920:r=30:d=%s" % D, "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=48000", "-t", D,
                                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", v]),
                   lambda o: re.search(r"^\s*CHƯA ĐẠT\s+Chữ chính.*cảnh 1.*chữ chính \"%s\" không thấy trên khung hình" % re.escape(CHINH[0]), o, re.M) is not None))
    # 5 độ dài lệch
    ok.append(hong("lech-dai", lambda v: ff(["-f", "lavfi", "-i", "color=c=blue:s=1080x1920:r=30:d=3", "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=48000", "-t", "3",
                                             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", v]),
                   lambda o: re.search(r"^\s*CHƯA ĐẠT\s+Độ dài khớp", o, re.M) is not None))
    # 6 không có video
    ra = thu / "p9-khong-video"
    shutil.copytree(ra_ok, ra)
    (ra / "video.mp4").unlink()
    rc, o = chuoi(["kiem", ra])
    can(rc == 1 and "CHƯA ĐẠT" in o and "không thấy video.mp4" in o, "thiếu video phải báo CHƯA ĐẠT: " + o[-300:])
    return "bản tốt qua kiểm; cài lỗi sai khung, khung đen (nêu đúng cảnh 3), mất tiếng, chữ chính không hiện (nêu cảnh và chữ), lệch độ dài, thiếu video đều CHƯA ĐẠT kèm lý do"


# ---------------------------------------------------------------- P10 không ghi vào thư mục clip, quét bỏ qua thư mục kết quả
def t_p10(thu):
    can(co_ffmpeg(), "")
    w = thu / "p10"
    w.mkdir()
    clip = chuan_bi_clip(w, "clip-goc")
    truoc = sorted(str(p.relative_to(clip)) for p in clip.rglob("*"))
    # kết quả của chính chuỗi nằm trong thư mục clip
    ra = clip / "ket-qua-dung-video" / "x"
    rc, out = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", ra], cwd=w)
    can(rc == 3, "p10: dừng ở cổng: " + out[-300:])
    (ra / "video.mp4").write_bytes((VD / "01-toan-canh.mp4").read_bytes())      # giả một video kết quả
    can((ra / "so-tien-do.json").exists(), "thiếu sổ")
    rc, out = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", ra.parent / "y", "--de-quy", "--thu"], cwd=w)
    can(rc == 0, "quét --de-quy lỗi: " + out[-300:])
    can("video.mp4" not in out, "quét --de-quy đã nhặt video kết quả làm clip nguồn: " + out[-600:])
    can("Số clip: 6" in out, "phải thấy đúng 6 clip nguồn: " + out[-300:])
    # thư mục kết quả có dấu của sổ nhưng đặt tên khác cũng bị bỏ qua
    kq2 = clip / "ra-khac"
    kq2.mkdir()
    (kq2 / "so-tien-do.json").write_text("{}", encoding="utf-8")
    (kq2 / "video-ra.mp4").write_bytes((VD / "02-diem-noi-bat.mp4").read_bytes())
    rc, out = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", w / "z", "--de-quy", "--thu"], cwd=w)
    can(rc == 0 and "video-ra.mp4" not in out and "Số clip: 6" in out, "thư mục có so-tien-do.json phải bị bỏ qua: " + out[-400:])
    # thư mục kết quả trùng thư mục clip bị từ chối
    rc, out = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", clip], cwd=w)
    can(rc == 2 and "không được trùng thư mục clip" in out, "ra == thư mục clip phải bị từ chối: " + out[-200:])
    sau = sorted(str(p.relative_to(clip)) for p in clip.rglob("*") if "ket-qua-dung-video" not in p.parts and "ra-khac" not in p.parts and p.name != "ra-khac")
    can(sau == truoc, "thư mục clip nguồn bị ghi thêm: %s" % (set(sau) ^ set(truoc)))
    return "kết quả nằm trong thư mục riêng; quét --de-quy bỏ qua thư mục kết quả (kể cả tên lạ có so-tien-do.json); --ra trùng thư mục clip bị từ chối"


# ---------------------------------------------------------------- P11 chạy thử ở mọi trạng thái
def snap(d):
    return sorted((str(p.relative_to(d)), p.stat().st_mtime_ns, p.stat().st_size) for p in Path(d).rglob("*") if p.is_file())


def t_p11(thu):
    can(co_ffmpeg(), "")
    w = thu / "p11"
    w.mkdir()
    clip = chuan_bi_clip(w)
    ra = w / "kq"
    # a) chưa chạy lần nào: không tạo gì
    truoc = snap(w)
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra, "--thu"], cwd=w)
    can(rc == 0 and "XEM TRƯỚC KẾ HOẠCH" in o and "Kế hoạch" in o, "xem trước lúc chưa có gì: " + o[-300:])
    can(snap(w) == truoc and not ra.exists(), "xem trước đã ghi tệp")
    can("Bước tiếp: " in o and "chạy thật" in o, "xem trước phải in lệnh chạy thật")
    # b) giữa chừng (sau cổng đầu)
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3, "p11: dừng cổng")
    truoc = snap(w)
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra, "--thu"], cwd=w)
    can(rc == 0 and "DỪNG ở 3 cổng" in o and snap(w) == truoc, "xem trước giữa chừng: " + o[-300:])
    # c) sổ hỏng
    (ra / "so-tien-do.json").write_text("{không phải json", encoding="utf-8")
    truoc = snap(w)
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra, "--thu"], cwd=w)
    can(rc == 0 and "hỏng" in o and snap(w) == truoc, "xem trước khi sổ hỏng: " + o[-300:])
    # d) phiếu hỏng
    (ra / "phieu-nhap.json").write_text("[1, 2", encoding="utf-8")
    truoc = snap(w)
    rc, o = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra, "--thu"], cwd=w)
    can(rc == 0 and "bị hỏng" in o and "Kế hoạch" in o and snap(w) == truoc, "xem trước khi phiếu hỏng: " + o[-300:])
    # e) sau khi dựng xong (bản P2)
    can("p2" in CA, "cần P2 đạt trước")
    c2, ra2, _ = CA["p2"]
    truoc = snap(ra2)
    rc, o = chuoi(["chay", c2, "--mau", "gioi-thieu-san-pham", "--ra", ra2, "--thu"], cwd=w)
    can(rc == 0 and "mở hết" in o and snap(ra2) == truoc, "xem trước sau khi dựng xong: " + o[-300:])
    # f) thư mục rỗng, không có thư mục, không chọn mẫu
    rong = w / "rong"
    rong.mkdir()
    rc, o = chuoi(["chay", rong, "--mau", "meo-nhanh", "--thu"], cwd=w)
    can(rc == 2 and "Không thấy clip nào" in o, "thư mục rỗng: " + o[-200:])
    rc, o = chuoi(["chay", w / "khong-co", "--mau", "meo-nhanh", "--thu"], cwd=w)
    can(rc == 2 and "Không thấy thư mục clip" in o, "thư mục không có: " + o[-200:])
    rc, o = chuoi(["chay", clip, "--thu"], cwd=w)
    can(rc == 2 and all(m in o for m in MAU_MA), "không chọn mẫu phải liệt kê mẫu: " + o[-300:])
    can(not (w / "ket-qua-dung-video").exists(), "xem trước đã tạo thư mục kết quả mặc định")
    # g) máy không có ffmpeg: vẫn xem trước được, nói rõ
    rong_path = thu / "path-rong"
    rong_path.mkdir()
    truoc = snap(w)
    rc, o = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", w / "kq-khong-ff", "--thu"], cwd=w, path=str(rong_path))
    can(rc == 0 and "chưa có ffmpeg" in o and "Kế hoạch" in o and snap(w) == truoc, "xem trước khi không có ffmpeg: " + o[-400:])
    rc, o = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", w / "kq-khong-ff"], cwd=w, path=str(rong_path))
    can(rc == 2 and "ffmpeg" in o and "brew install ffmpeg" in o, "chạy thật khi không có ffmpeg phải nói cách cài: " + o[-300:])
    return "--thu chạy được khi chưa có gì, giữa chừng, sổ hỏng, phiếu hỏng, sau khi dựng xong, thư mục rỗng hoặc không có, thiếu ffmpeg; không ghi tệp nào"


# ---------------------------------------------------------------- P12 nhạc và phụ đề
def t_p12(thu):
    can(co_ffmpeg() and co_pillow(), "")
    w = thu / "p12"
    w.mkdir()
    clip = chuan_bi_clip(w)
    ra = w / "kq"
    rc, o = chuoi(["chay", clip, "--mau", "tuyen-dung", "--ra", ra, "--nhac", VD / "nhac-mau.m4a", "--phu-de", VD / "phu-de-mau.srt"], cwd=w)
    can(rc == 3 and "gợi ý KHÔNG dùng nhạc" in o, "mẫu tuyển dụng gợi ý không nhạc phải nhắc khi đưa --nhac: " + o[-500:])
    lam_het_cong(ra, clip)
    rc, o = chuoi(["chay", clip, "--mau", "tuyen-dung", "--ra", ra, "--nhac", VD / "nhac-mau.m4a", "--phu-de", VD / "phu-de-mau.srt"], han=900, cwd=w)
    can(rc == 0, "dựng có nhạc và phụ đề: " + o[-600:])
    pd = doc_json(ra / "phieu.json")
    can(pd.get("nhac", {}).get("file", "").endswith("nhac-mau.m4a") and pd.get("phu_de", "").endswith("phu-de-mau.srt"), "phieu.json thiếu nhạc hoặc phụ đề")
    can("Có tiếng, không mất tiếng" in o and "ĐẠT" in o, "kiểm tiếng")
    # mẫu nên có nhạc mà chưa đưa --nhac: có ghi chú, vẫn dựng không nhạc
    ra2 = w / "kq2"
    rc, o = chuoi(["chay", clip, "--mau", "truoc-sau", "--ra", ra2], cwd=w)
    can(rc == 3 and "chưa đưa --nhac" in o, "mẫu gợi ý nhạc phải nhắc: " + o[-400:])
    return "đưa --nhac và --phu-de vào phiếu và dựng đạt kiểm; mẫu gợi ý nhạc hay không nhạc đều có ghi chú đúng"


# ---------------------------------------------------------------- P13 tên có dấu, dấu cách, clip hỏng
def t_p13(thu):
    can(co_ffmpeg() and co_pillow(), "")
    w = thu / "Thư mục làm việc thử"
    w.mkdir()
    cl = w / "Clip quay thô"
    cl.mkdir()
    shutil.copy(VD / "01-toan-canh.mp4", cl / "Cảnh một.mp4")
    shutil.copy(VD / "02-diem-noi-bat.mp4", cl / "Cảnh hai.mp4")
    shutil.copy(VD / "03-dung-that.mp4", cl / "Cảnh ba.mp4")
    (cl / "hỏng.mp4").write_bytes(b"day khong phai video " * 50)
    ra = w / "Kết quả"
    rc, o = chuoi(["chay", cl, "--mau", "truoc-sau", "--ra", ra], cwd=w)
    can(rc == 3, "dừng ở cổng, mã %d: %s" % (rc, o[-300:]))
    can("KHÔNG ĐỌC ĐƯỢC" in o and "hỏng.mp4" in o, "clip hỏng phải được nêu tên, không bỏ qua âm thầm: " + o[-600:])
    nhap = doc_json(ra / "phieu-nhap.json")
    can([Path(c["file"]).name for c in nhap["canh"]] == ["Cảnh ba.mp4", "Cảnh hai.mp4", "Cảnh một.mp4"] or len(nhap["canh"]) == 3, "xếp clip có dấu: %s" % [Path(c["file"]).name for c in nhap["canh"]])
    lam_het_cong(ra, cl)
    rc, o = chuoi(["chay", cl, "--mau", "truoc-sau", "--ra", ra], han=900, cwd=w)
    can(rc == 1 and (ra / "video.mp4").exists() and "không đọc được" in o, "có clip hỏng thì dựng phần còn lại nhưng thoát mã 1 (thấy %d): %s" % (rc, o[-500:]))
    can(thong_so(ra / "video.mp4")["w"] == 1080, "video sai khung")
    return "thư mục và tệp có dấu cách, chữ có dấu chạy tốt; clip hỏng được nêu tên, các clip còn lại vẫn dựng, mã thoát 1"


# ---------------------------------------------------------------- P14 hai lệnh chay không đè nhau
def t_p14(thu):
    can(co_ffmpeg(), "")
    w = thu / "p14"
    w.mkdir()
    clip = chuan_bi_clip(w)
    ra = w / "kq"
    rc, o = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", ra], cwd=w)
    can(rc == 3 and not (ra / "khoa-chay.json").exists(), "lệnh chay xong phải gỡ khoá: " + o[-200:])
    kh = ra / "khoa-chay.json"
    kh.write_text(json.dumps({"pid": os.getpid(), "gio": "thử"}), encoding="utf-8")        # tiến trình đang sống
    b0 = (ra / "phieu-nhap.json").read_bytes()
    rc, o = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", ra], cwd=w)
    can(rc == 2 and "Đang có một lệnh chay khác" in o and (ra / "phieu-nhap.json").read_bytes() == b0, "đang có lệnh khác chạy thì phải từ chối (mã 2): " + o[-300:])
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    kh.write_text(json.dumps({"pid": p.pid, "gio": "thử"}), encoding="utf-8")                # tiến trình đã chết
    rc, o = chuoi(["chay", clip, "--mau", "meo-nhanh", "--ra", ra], cwd=w)
    can(rc == 3 and not kh.exists(), "khoá của tiến trình đã chết phải bị bỏ qua và gỡ: " + o[-300:])
    return "đang có lệnh chay khác trong thư mục kết quả thì từ chối (mã 2, không ghi gì); khoá của tiến trình đã chết thì bỏ qua; xong thì gỡ khoá"


# ---------------------------------------------------------------- L (dựng tay), H
# ---------------------------------------------------------------- P15 chữ chính 2 dòng + chữ phụ của người dùng: dựng được, không chồng
CHU_MUA_CHINH = "Máy pha cà phê KP215"
CHU_MUA_PHU = "Pha một ly chỉ 90 giây"


def dung_module():
    if str(SC) not in sys.path:
        sys.path.insert(0, str(SC))
    import dung
    return dung


def clip_mau(duong, mau, giay=3, tieng=True):
    """Clip nền một màu (540x960, có tiếng) tự tạo bằng ffmpeg."""
    a = ["-f", "lavfi", "-i", "color=c=%s:s=540x960:r=15:d=%d" % (mau, giay)]
    if tieng:
        a += ["-f", "lavfi", "-i", "sine=frequency=330:sample_rate=48000", "-shortest", "-c:a", "aac"]
    ff(a + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-t", str(giay), str(duong)])


def dai_mau(png, la_mau, y_tu=0.05, y_den=0.60):
    """(hàng đầu, hàng cuối, số điểm) của các điểm ảnh thoả la_mau trong dải dọc [y_tu, y_den] của khung."""
    from PIL import Image
    im = Image.open(str(png)).convert("RGB")
    W, H = im.size
    top, bot, n = None, None, 0
    for y in range(int(H * y_tu), int(H * y_den)):
        hang = [im.getpixel((x, y)) for x in range(0, W, 1)]
        c = sum(1 for q in hang if la_mau(q))
        if c:
            n += c
            top = y if top is None else top
            bot = y
    return top, bot, n


def la_vang(q):
    return q[0] >= 200 and 150 <= q[1] <= 245 and q[2] <= 110


def la_trang(q):
    return min(q) >= 235


def dung_mot_canh(w, ten, chinh, phu, tieng=True):
    """Dựng thẳng bằng dung.py một cảnh nền xanh đậm có chữ; trả (đường video, khung giữa png)."""
    clip = w / ("%s.mp4" % ten)
    clip_mau(clip, "0x203060", 3, tieng=tieng)
    cs = {"file": str(clip), "tu": 0, "den": 2, "chu_chinh": chinh}
    if phu:
        cs["chu_phu"] = phu
    ph = w / ("%s.json" % ten)
    ph.write_text(json.dumps({"ra": "%s-ra.mp4" % ten, "khung": [1080, 1920], "fps": 30, "canh": [cs]}, ensure_ascii=False), encoding="utf-8")
    rc, o = chay([SC / "dung.py", ph], cwd=w)
    can(rc == 0, "dung.py lỗi (%s): %s" % (ten, o[-300:]))
    v = w / ("%s-ra.mp4" % ten)
    png = w / ("%s.png" % ten)
    ff(["-ss", "1.0", "-i", v, "-frames:v", 1, png])
    return v, png


def t_p15(thu):
    can(co_ffmpeg() and co_pillow(), "")
    w = thu / "p15"
    w.mkdir()
    d = dung_module()
    W, H = 1080, 1920
    # a) đúng cặp chữ của người dùng, dựng thẳng: đo bằng hộp chữ và bằng điểm ảnh
    v, png = dung_mot_canh(w, "mua", CHU_MUA_CHINH, CHU_MUA_PHU)
    tam = w / "t"
    tam.mkdir()
    hc = d.ve_chu_png(CHU_MUA_CHINH, d.tim_font(None), int(W * 0.8), int(W * 0.085), str(tam / "c.png"), mau=(255, 214, 0))[1]
    hp = d.ve_chu_png(CHU_MUA_PHU, d.tim_font(None), int(W * 0.8), int(W * 0.055), str(tam / "p.png"), mau=(255, 255, 255))[1]
    do_vien, them, cao_dong = max(2, int(W * 0.085) // 14), int(W * 0.085) // 3, int(int(W * 0.085) * 1.25)
    so_dong = round((hc - (2 * do_vien + 8 + them)) / cao_dong)
    can(so_dong == 2, "ca người dùng phải là chữ chính 2 dòng, đo được %d dòng (chiều cao hộp %d)" % (so_dong, hc))
    vt = d.bo_tri_chu(H, hc, hp)
    duoi_chinh, tren_phu = vt["chu_chinh"] + hc / 2.0, vt["chu_phu"] - hp / 2.0
    can(tren_phu >= duoi_chinh + 8 - 1, "hộp chữ phụ chồng hộp chữ chính: đáy chính %.0f, đỉnh phụ %.0f" % (duoi_chinh, tren_phu))
    vy = dai_mau(png, la_vang)
    tr = dai_mau(png, la_trang)
    can(vy[2] > 800 and tr[2] > 300, "trên hình thiếu chữ: điểm vàng %d, điểm trắng %d" % (vy[2], tr[2]))
    can(vy[0] >= vt["chu_chinh"] - hc / 2.0 and vy[1] <= duoi_chinh, "chữ chính vàng nằm ngoài hộp chữ: hàng %s đến %s" % (vy[0], vy[1]))
    can(tr[0] >= tren_phu - 1 and tr[1] <= vt["chu_phu"] + hp / 2.0 + 1, "chữ phụ trắng nằm ngoài hộp chữ: hàng %s đến %s" % (tr[0], tr[1]))
    can(tr[0] > vy[1], "chữ phụ chồng lên chữ chính theo điểm ảnh: vàng đến hàng %d, trắng từ hàng %d" % (vy[1], tr[0]))
    # b) phiếu cũ không bị chồng (chữ chính 1 dòng): vị trí không đổi (20% và 30%)
    v1, png1 = dung_mot_canh(w, "cu", "GIỮ NHIỆT TỐT", "Dùng cả ngày")
    va, tb = dai_mau(png1, la_vang), dai_mau(png1, la_trang)
    can(va[2] > 500 and tb[2] > 200, "phiếu cũ thiếu chữ")
    cy, cp = (va[0] + va[1]) / 2.0, (tb[0] + tb[1]) / 2.0
    can(abs(cy - H * 0.20) <= 14 and abs(cp - H * 0.30) <= 14, "phiếu cũ đổi vị trí: tâm chữ chính %.0f (mong %.0f), chữ phụ %.0f (mong %.0f)" % (cy, H * 0.2, cp, H * 0.3))
    h1 = d.ve_chu_png("GIỮ NHIỆT TỐT", d.tim_font(None), int(W * 0.8), int(W * 0.085), str(tam / "c1.png"))[1]
    h2 = d.ve_chu_png("Dùng cả ngày", d.tim_font(None), int(W * 0.8), int(W * 0.055), str(tam / "p1.png"))[1]
    can(d.bo_tri_chu(H, h1, h2) == {"chu_chinh": H * 0.20, "chu_phu": H * 0.30}, "phiếu cũ không chồng mà vị trí chữ đã đổi")
    # c) đi hết chuỗi như người dùng: lệnh chu nhận đủ hai chữ, dựng ra video, kiểm đạt cả hai chữ
    clip = chuan_bi_clip(w)
    ra = w / "kq"
    rc, out = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3, "p15: dừng cổng")
    lam_het_cong(ra, clip)
    rc, o = chuoi(["chu", ra, "1", "--chinh", CHU_MUA_CHINH, "--phu", CHU_MUA_PHU])
    can(rc == 0 and "CẢNH BÁO" not in o and "chồng" not in o, "lệnh chu phải nhận cặp chữ của người dùng, không cảnh báo: " + o[-300:])
    rc, out = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w, han=900)
    can(rc == 0, "chay phải dựng được, mã %d: %s" % (rc, out[-700:]))
    can('chữ chính "%s", chữ phụ "%s"' % (CHU_MUA_CHINH, CHU_MUA_PHU) in out, "khối dán phải nêu cả hai chữ của cảnh 1: " + out[-900:])
    can("CHƯA ĐẠT:" not in out and re.search(r"^\s*ĐẠT\s+Chữ phụ", out, re.M) is not None and re.search(r"^\s*ĐẠT\s+Chữ chính", out, re.M) is not None, "kiểm phải đạt cả chữ chính và chữ phụ: " + out[-900:])
    return "đúng cặp chữ của người dùng (chữ chính 2 dòng + chữ phụ): lệnh chu không cảnh báo, dựng ra video có cả hai chữ, hộp chữ không chồng (đáy chính %.0f, đỉnh phụ %.0f) và điểm ảnh không chồng (vàng đến hàng %d, trắng từ hàng %d); phiếu cũ chữ 1 dòng giữ vị trí 20%% và 30%%; kiểm đạt" % (duoi_chinh, tren_phu, vy[1], tr[0])


# ---------------------------------------------------------------- P16 kiểm chữ trên nền vàng, cam, trắng: không báo nhầm, bắt được lỗi thật
def t_p16(thu):
    can(co_ffmpeg() and co_pillow(), "")
    w = thu / "p16"
    w.mkdir()
    clip = w / "clip"
    clip.mkdir()
    for ten, mau in (("01-vang.mp4", "0xFFD600"), ("02-cam.mp4", "0xDC9622"), ("03-trang.mp4", "0xFFFFFF")):
        clip_mau(clip / ten, mau, 4)
    ra = w / "kq"
    rc, out = chuoi(["chay", clip, "--mau", "truoc-sau", "--ra", ra], cwd=w)
    can(rc == 3, "p16: dừng cổng, mã %d: %s" % (rc, out[-300:]))
    lam_het_cong(ra, clip)
    nhap = doc_json(ra / "phieu-nhap.json")
    can(len(nhap["canh"]) == 3, "p16: cần 3 cảnh, có %d" % len(nhap["canh"]))
    for i in (1, 2, 3):
        rc, o = chuoi(["chu", ra, str(i), "--chinh", CHINH[i], "--phu", PHU[i % 3]])
        can(rc == 0, "chu lỗi: " + o[-200:])
    rc, out = chuoi(["chay", clip, "--mau", "truoc-sau", "--ra", ra], cwd=w, han=900)
    can(rc == 0, "nền vàng, cam, trắng có chữ đúng phải qua kiểm (mã 0), thấy %d: %s" % (rc, out[-900:]))
    can(re.search(r"^\s*(CHƯA ĐẠT|CẢNH BÁO)\s", out, re.M) is None and "KHÔNG CHẮC" not in out, "báo nhầm trên nền vàng, cam, trắng: " + out[-900:])
    can(re.search(r"^\s*ĐẠT\s+Chữ chính.*3 cảnh", out, re.M) is not None and re.search(r"^\s*ĐẠT\s+Chữ phụ.*3 cảnh", out, re.M) is not None, "kiểm phải ĐẠT chữ chính và chữ phụ của cả 3 cảnh: " + out[-900:])

    def ban_sao(ten):
        dich = w / ten
        shutil.copytree(ra, dich)
        return dich
    # lỗi 1: chữ thật sự mất (cùng nền vàng, cam, trắng, không có chữ) phải bị bắt ở cả 3 cảnh
    m1 = ban_sao("mat-chu")
    ph = doc_json(m1 / "phieu.json")
    for c in ph["canh"]:
        c.pop("chu_chinh", None)
        c.pop("chu_phu", None)
    (m1 / "phieu.json").write_text(json.dumps(ph, ensure_ascii=False, indent=1), encoding="utf-8")
    (m1 / "video.mp4").unlink()
    rc, o = chay([SC / "dung.py", m1 / "phieu.json"], cwd=m1)
    can(rc == 0 and (m1 / "video.mp4").exists(), "không dựng được bản không chữ: " + o[-300:])
    rc, o = chuoi(["kiem", m1], han=300)
    can(rc == 1 and o.count("không thấy trên khung hình") >= 6, "chữ mất trên nền vàng, cam, trắng phải bị bắt ở cả 3 cảnh (chính và phụ), mã %d: %s" % (rc, o[-900:]))
    # lỗi 2: chữ tràn mép (đo bằng font, không đoán từ màu): sửa phiếu thành một từ quá dài
    m2 = ban_sao("tran")
    nh = doc_json(m2 / "phieu-nhap.json")
    nh["canh"][1]["chu_chinh"] = "SIÊUDÀIKHỔNGLỒSIÊUDÀIKHỔNGLỒ"
    (m2 / "phieu-nhap.json").write_text(json.dumps(nh, ensure_ascii=False, indent=1), encoding="utf-8")
    rc, o = chuoi(["kiem", m2], han=300)
    can(rc == 1 and re.search(r"cảnh 2.*tràn mép khung \(đo bằng font: rộng \d+ px, khung 1080 px", o) is not None, "chữ tràn phải bị bắt kèm số đo, mã %d: %s" % (rc, o[-700:]))
    # chữ không so được (khung hình khác cỡ): phải ghi KHÔNG CHẮC, cần mắt (CẢNH BÁO), không phải CHƯA ĐẠT của chữ
    m3 = ban_sao("khong-chac")
    (m3 / "video.mp4").unlink()
    ff(["-f", "lavfi", "-i", "color=c=0xFFD600:s=720x1280:r=30:d=12", "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=48000", "-t", "12",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", m3 / "video.mp4"])
    rc, o = chuoi(["kiem", m3], han=300)
    can(re.search(r"^\s*CẢNH BÁO\s+Chữ lên hình: KHÔNG CHẮC, cần mắt.*khung hình 720x1280 khác 1080x1920", o, re.M) is not None
        and re.search(r"^\s*CHƯA ĐẠT\s+Chữ (chính|phụ)", o, re.M) is None, "chữ không so được phải ghi KHÔNG CHẮC (CẢNH BÁO), không CHƯA ĐẠT của chữ: " + o[-900:])
    return "nền vàng, cam, trắng có chữ đúng: kiểm ĐẠT (chữ chính và chữ phụ), không báo nhầm; chữ mất trên cả ba nền bị bắt (nêu cảnh và chữ); chữ tràn bị bắt kèm số đo bằng font; chữ không so chắc được ghi KHÔNG CHẮC thay vì CHƯA ĐẠT"


# ---------------------------------------------------------------- P17 nhiều lệnh sửa phiếu chạy cùng lúc không đè nhau
def t_p17(thu):
    can(co_ffmpeg(), "")
    w = thu / "p17"
    w.mkdir()
    clip = chuan_bi_clip(w)
    ra = w / "kq"
    rc, out = chuoi(["chay", clip, "--mau", "gioi-thieu-san-pham", "--ra", ra], cwd=w)
    can(rc == 3, "p17: dừng cổng")
    n = len(doc_json(ra / "phieu-nhap.json")["canh"])
    can(n == 6, "p17: cần 6 cảnh, có %d" % n)
    for vong in range(3):
        chu = ["Vòng %d cảnh %d: chữ riêng" % (vong + 1, i + 1) for i in range(6)]
        ps = [subprocess.Popen([sys.executable, str(CHUOI), "chu", str(ra), str(i + 1), "--chinh", chu[i]], stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=moi_truong(), cwd=str(w)) for i in range(6)]
        kq = []
        for p in ps:
            try:
                o, _ = p.communicate(timeout=120)
            except subprocess.TimeoutExpired:
                p.kill()
                raise Hong("lệnh chu chạy song song quá 120 giây")
            kq.append((p.returncode, o.decode("utf-8", "replace")))
        can(all(rc_ == 0 for rc_, _ in kq), "6 lệnh chu song song phải đều xong (mã 0): " + " | ".join("%d:%s" % (r, o[-120:]) for r, o in kq if r))
        nhap = doc_json(ra / "phieu-nhap.json")
        thieu = [i + 1 for i in range(6) if nhap["canh"][i]["chu_chinh"] != chu[i]]
        can(not thieu, "vòng %d: phiếu mất sửa của cảnh %s (lệnh sau đè lệnh trước)" % (vong + 1, thieu))
        can(isinstance(doc_json(ra / "so-tien-do.json"), dict), "sổ tiến độ hỏng sau khi sửa song song")
    can(not (ra / "khoa-sua.json").exists(), "khoá sửa phiếu còn sót sau khi xong")
    can(not list(ra.glob("*.tam")), "còn tệp tạm .tam: %s" % list(ra.glob("*.tam")))
    # khoá của tiến trình đã chết thì bị bỏ qua
    (ra / "khoa-sua.json").write_text("999999\n", encoding="utf-8")
    rc, o = chuoi(["chu", ra, "1", "--chinh", "Sau khoá chết"])
    can(rc == 0 and doc_json(ra / "phieu-nhap.json")["canh"][0]["chu_chinh"] == "Sau khoá chết", "khoá của tiến trình đã chết phải bị bỏ qua: " + o[-300:])
    # khoá đang bị giữ thật (tiến trình này còn sống): chờ ngắn rồi báo bận, không ghi
    (ra / "khoa-sua.json").write_text("%d\n" % os.getpid(), encoding="utf-8")
    truoc = (ra / "phieu-nhap.json").read_bytes()
    env = moi_truong()
    env["DV_CHO_KHOA"] = "2"
    p = subprocess.run([sys.executable, str(CHUOI), "chu", str(ra), "2", "--chinh", "Không được ghi"], stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=120)
    o = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
    can(p.returncode == 2 and "Đang có lệnh sửa phiếu khác" in o and "lần lượt" in o, "khoá đang giữ phải báo bận (mã 2): %d %s" % (p.returncode, o[-300:]))
    can((ra / "phieu-nhap.json").read_bytes() == truoc, "lệnh bị báo bận vẫn ghi phiếu")
    (ra / "khoa-sua.json").unlink()
    return "6 lệnh chu chạy song song trên 6 cảnh, 3 vòng: phiếu đủ cả 6 sửa mỗi vòng, sổ không hỏng, không sót khoá hay tệp tạm; khoá của tiến trình đã chết bị bỏ qua; khoá đang giữ thật thì chờ ngắn rồi báo bận (mã 2) và không ghi"


# ---------------------------------------------------------------- P18 clip câm: có tiếng lặng, không lỗi, không coi là mất tiếng
def do_tieng(video, t0, dai):
    """Âm lượng trung bình (dB) của đoạn [t0, t0+dai]; -91 nếu im tuyệt đối."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", "%.2f" % t0, "-t", "%.2f" % dai, "-i", str(video), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, timeout=120)
    e = (r.stderr or b"").decode("utf-8", "replace")
    m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf)\s*dB", e)
    can(m is not None, "không đo được âm lượng đoạn %.1f: %s" % (t0, e[-200:]))
    return -91.0 if m.group(1) == "-inf" else float(m.group(1))


def lam_ra_3_clip(w, ten_ra, clips):
    """Dựng 3 clip (tên, màu, có tiếng) bằng mẫu truoc-sau qua chuỗi; trả (thư mục clip, thư mục kết quả, đầu ra của lần chạy cuối)."""
    clip = w / ("clip-" + ten_ra)
    clip.mkdir()
    for ten, mau, tieng in clips:
        clip_mau(clip / ten, mau, 4, tieng=tieng)
    ra = w / ("kq-" + ten_ra)
    rc, out = chuoi(["chay", clip, "--mau", "truoc-sau", "--ra", ra], cwd=w)
    can(rc == 3, "p18: dừng cổng, mã %d: %s" % (rc, out[-300:]))
    lam_het_cong(ra, clip)
    for i in (1, 2, 3):
        rc, o = chuoi(["chu", ra, str(i), "--chinh", CHINH[i], "--phu", PHU[i % 3]])
        can(rc == 0, "chu lỗi: " + o[-200:])
    rc, out = chuoi(["chay", clip, "--mau", "truoc-sau", "--ra", ra], cwd=w, han=900)
    return clip, ra, rc, out


def t_p18(thu):
    can(co_ffmpeg() and co_pillow(), "")
    w = thu / "p18"
    w.mkdir()
    # a0) một cảnh ngắn câm, dựng thẳng bằng dung.py: bước chuẩn hoá âm lượng trước đây lỗi (NaN) ở ca này
    v0, _ = dung_mot_canh(w, "cam-ngan", "CLIP CÂM", None, tieng=False)
    t0_ = thong_so(v0)
    can(t0_["co_tieng"] and (t0_["w"], t0_["h"]) == (1080, 1920), "cảnh câm ngắn phải ra video có đường tiếng: %s" % t0_)
    can(do_tieng(v0, 0.2, 1.0) <= -80, "đường tiếng của video câm phải im lặng")
    # a) mọi clip câm, không nhạc
    clip, ra, rc, out = lam_ra_3_clip(w, "cam", [("01-vang.mp4", "0xFFD600", False), ("02-cam.mp4", "0xDC9622", False), ("03-xanh.mp4", "0x2060B0", False)])
    can(rc == 0, "mọi clip câm, không nhạc: phải ra video (mã 0), thấy %d: %s" % (rc, out[-900:]))
    v = ra / "video.mp4"
    ts = thong_so(v)
    can(v.exists() and ts["co_tieng"] and (ts["w"], ts["h"]) == (1080, 1920), "video câm phải có đường tiếng AAC và đúng khung: %s" % ts)
    can("video không có tiếng (mọi clip đều câm, không có nhạc)" in out, "khối kết quả phải ghi rõ video không có tiếng: " + out[-900:])
    can(re.search(r"^\s*(CHƯA ĐẠT|CẢNH BÁO)\s", out, re.M) is None, "clip câm không nhạc không được bị coi là lỗi: " + out[-900:])
    can(re.search(r"^Lưu ý: video không có tiếng \(mọi clip đều câm, không có nhạc\)\.", out, re.M) is not None, "khối dán thiếu dòng Lưu ý về video không có tiếng")
    # b) lẫn clip câm và clip có tiếng: tiếng đúng chỗ
    clip, ra, rc, out = lam_ra_3_clip(w, "lan", [("01-cam.mp4", "0xDC9622", False), ("02-co-tieng.mp4", "0x2060B0", True), ("03-cam.mp4", "0xFFD600", False)])
    can(rc == 0, "lẫn clip câm và có tiếng: phải ra video (mã 0), thấy %d: %s" % (rc, out[-900:]))
    can("video không có tiếng" not in out, "có clip có tiếng mà vẫn ghi video không có tiếng")
    nhap = doc_json(ra / "phieu-nhap.json")
    moc, t = [], 0.0
    for c in nhap["canh"]:
        d = (c["den"] or 0) - c["tu"]
        moc.append((t, d))
        t += d
    v = ra / "video.mp4"
    to = [do_tieng(v, a + 0.5, max(0.5, d - 1.0)) for a, d in moc]
    can(to[1] > -45 and to[0] < -70 and to[2] < -70, "tiếng phải nằm đúng cảnh 2: âm lượng các cảnh %s dB" % to)
    # chèn lỗi: clip có tiếng mà video ra câm vẫn phải bị bắt là mất tiếng
    hong = w / "mat-tieng"
    shutil.copytree(ra, hong)
    (hong / "video.mp4").unlink()
    dai = sum(d for _, d in moc)
    ff(["-f", "lavfi", "-i", "color=c=blue:s=1080x1920:r=30:d=%.2f" % dai, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "%.2f" % dai,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", hong / "video.mp4"])
    rc, o = chuoi(["kiem", hong], han=300)
    can(rc == 1 and re.search(r"^\s*CHƯA ĐẠT\s+Có tiếng, không mất tiếng.*gần như im", o, re.M) is not None, "clip có tiếng mà video câm phải bị bắt là mất tiếng, mã %d: %s" % (rc, o[-700:]))
    return "mọi clip câm, không nhạc: ra video 1080x1920 có đường tiếng AAC lặng, khối kết quả ghi rõ không có tiếng, kiểm không báo lỗi; lẫn clip câm và có tiếng: tiếng nằm đúng cảnh (%s dB); clip có tiếng mà video ra câm vẫn bị bắt là mất tiếng" % ", ".join("%.0f" % x for x in to)


def phieu_co_ban(thu, ten):
    w = thu / ten
    w.mkdir()
    for n in ("01-toan-canh.mp4", "02-diem-noi-bat.mp4"):
        shutil.copy(VD / n, w / n)
    ph = {"ra": "ket-qua/video.mp4", "khung": [1080, 1920], "fps": 30, "kieu_nen": "mo",
          "canh": [{"file": "01-toan-canh.mp4", "tu": 0, "den": 3, "chu_chinh": "CHÀO BẠN", "chu_phu": "Dựng bằng phiếu tay"}, {"file": "02-diem-noi-bat.mp4", "tu": 0, "den": 3}]}
    (w / "phieu.json").write_text(json.dumps(ph, ensure_ascii=False), encoding="utf-8")
    return w


def t_l1(thu):
    can(co_pillow(), "")
    w = phieu_co_ban(thu, "tay-font")
    rc, o = chay([SC / "dung.py", w / "phieu.json", "--thu-font"], han=120)
    can(rc == 0 and (w / "thu-font.png").exists() and (w / "thu-font.png").stat().st_size > 1000, "dung.py --thu-font lỗi: " + o[-300:])
    return "Dựng tay: dung.py --thu-font vẽ thu-font.png"


def t_l2(thu):
    can(co_ffmpeg() and co_pillow(), "")
    w = phieu_co_ban(thu, "tay-dung")
    rc, o = chay([SC / "dung.py", w / "phieu.json"], han=600)
    v = w / "ket-qua" / "video.mp4"
    can(rc == 0 and v.exists() and (w / "ket-qua" / "video-xem.jpg").exists(), "dung.py dựng bằng phiếu tay lỗi: " + o[-400:])
    ts = thong_so(v)
    can((ts["w"], ts["h"]) == (1080, 1920) and abs(ts["giay"] - 6.0) < 0.6 and ts["co_tieng"], "video dựng tay sai: %s" % ts)
    return "Dựng tay: dựng thẳng bằng phiếu viết tay (2 cảnh, chữ, ảnh xem nhanh) ra video 1080x1920"


def t_h1(thu):
    rac = [str(p.relative_to(GOC)) for p in GOC.rglob("__pycache__")] + [str(p.relative_to(GOC)) for p in GOC.rglob("*.pyc")]
    can(not rac, "còn __pycache__ trong thư mục skill sau khi chạy các lệnh không kèm -B: %s" % rac[:5])
    return "chạy mọi lệnh không kèm -B mà không để lại __pycache__ trong thư mục skill"


CAC = [
    ("P0", "Gói chép sang nơi khác (có dấu cách, chữ có dấu) vẫn chạy", t_p0),
    ("P1", "Một lệnh chạy chuỗi: đo clip, lưới ảnh, phiếu nháp theo mẫu, dừng ở cổng", t_p1),
    ("P2", "Qua cổng bằng lệnh, chạy đúng lệnh cũ ra video đạt kiểm, khối dán, ảnh xem nhanh", t_p2),
    ("P3", "Chạy lại làm tiếp từ chỗ dở (không đổi thì giữ; bị cắt thì làm tiếp)", t_p3),
    ("P4", "5 mẫu kế hoạch khác nhau thật, chữ để trống", t_p4),
    ("P4D", "Mỗi mẫu dựng được ra video đạt kiểm", t_p4d),
    ("P5", "Xếp clip vào vai: theo thứ tự tệp, theo danh sách, --gan, thiếu, thừa", t_p5),
    ("P6", "Chữ giữ chỗ hoặc chữ lỗi thì dừng, không dựng", t_p6),
    ("P7", "Chiều xoay: máy không đoán, đặt đúng thì hình đứng thẳng", t_p7),
    ("P8", "Lệnh sửa từng ô của phiếu nháp", t_p8),
    ("P9", "Kiểm bản xuất bắt được lỗi cài sẵn", t_p9),
    ("P10", "Kết quả ra thư mục riêng; quét bỏ qua thư mục kết quả", t_p10),
    ("P11", "Chạy thử (--thu) ở mọi trạng thái, không ghi gì", t_p11),
    ("P12", "Nhạc và phụ đề đi vào phiếu và video", t_p12),
    ("P13", "Tên có dấu, dấu cách, clip hỏng", t_p13),
    ("P14", "Hai lệnh chay cùng một thư mục kết quả không đè nhau", t_p14),
    ("P15", "Chữ chính 2 dòng + chữ phụ của người dùng: dựng được, hai chữ không chồng nhau", t_p15),
    ("P16", "Kiểm chữ trên nền vàng, cam, trắng: không báo nhầm, bắt được chữ mất và chữ tràn", t_p16),
    ("P17", "Nhiều lệnh sửa phiếu chạy cùng lúc không đè nhau (6 lệnh chu song song)", t_p17),
    ("P18", "Clip câm: video vẫn ra, có đường tiếng lặng, không bị coi là mất tiếng; mất tiếng thật vẫn bị bắt", t_p18),
    ("L1", "Dựng tay: dung.py --thu-font", t_l1),
    ("L2", "Dựng tay: dung.py dựng bằng phiếu viết tay", t_l2),
    ("H1", "Không để __pycache__ trong thư mục skill", t_h1),
]


def main():
    ap = argparse.ArgumentParser(description="Bộ kiểm video-edit")
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--chi", help="chỉ chạy các mã này, cách nhau dấu phẩy (ví dụ P1,P2,P9). Phép phụ thuộc sẽ tự chạy P1, P2 trước nếu cần")
    ap.add_argument("--chi-tiet", action="store_true", help="in thêm lý do ĐẠT")
    a = ap.parse_args()
    thu = Path(tempfile.mkdtemp(prefix="dv_kiem_"))
    chon = [x.strip().upper() for x in a.chi.split(",")] if a.chi else None
    phu_thuoc = {"P2": ["P1"], "P3": ["P1", "P2"], "P7": ["P1", "P2"], "P9": ["P1", "P2"], "P11": ["P1", "P2"]}
    if chon:
        for m in list(chon):
            for d in phu_thuoc.get(m, []):
                if d not in chon:
                    chon.append(d)
    kq = []
    for ma, ten, ham in CAC:
        if chon and ma not in chon:
            continue
        t0 = time.time()
        try:
            ly = ham(thu)
            ket = "ĐẠT"
        except BoQua as e:
            ket, ly = "BỎ QUA", str(e)
        except Hong as e:
            if str(e) == "":
                if not co_ffmpeg():
                    ket, ly = "BỎ QUA", "thiếu ffmpeg hoặc ffprobe (cài ffmpeg rồi chạy lại)"
                elif not co_pillow():
                    ket, ly = "BỎ QUA", "thiếu Pillow (cài: pip install pillow)"
                else:
                    ket, ly = "CHƯA ĐẠT", "điều kiện đầu vào không đủ"
            else:
                ket, ly = "CHƯA ĐẠT", str(e)[:600]
        except Exception as e:  # noqa: BLE001
            ket, ly = "CHƯA ĐẠT", ("%s: %s" % (type(e).__name__, e))[:600]
        nhan = {"ĐẠT": "ĐẠT       ", "CHƯA ĐẠT": "CHƯA ĐẠT  ", "BỎ QUA": "BỎ QUA    "}[ket]
        hien = ly if ket != "ĐẠT" or a.chi_tiet else ""
        print("%s%s %s%s" % (nhan, ma, ten, (": " + hien) if hien else ""), flush=True)
        kq.append({"ma": ma, "ten": ten, "ket_qua": ket, "ly_do": ly, "he_dieu_hanh": HE, "giay": round(time.time() - t0, 1)})
    d = sum(1 for k in kq if k["ket_qua"] == "ĐẠT")
    h = sum(1 for k in kq if k["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for k in kq if k["ket_qua"] == "BỎ QUA")
    print("KẾT QUẢ: %d ĐẠT, %d CHƯA ĐẠT, %d BỎ QUA" % (d, h, b))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False, indent=1)
    if a.giu:
        print("Giữ thư mục tạm:", thu)
    else:
        shutil.rmtree(thu, ignore_errors=True)
    sys.exit(0 if h == 0 else 1)


if __name__ == "__main__":
    main()
