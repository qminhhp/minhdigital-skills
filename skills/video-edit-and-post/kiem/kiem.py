# -*- coding: utf-8 -*-
"""Bộ kiểm tự chạy của video-edit-and-post. Một lệnh, không tham số bắt buộc:

  python kiem/kiem.py             (Mac: python3 kiem/kiem.py)
  python kiem/kiem.py --json kq.json
  python kiem/kiem.py --lich-that   (tạo lịch THẬT của hệ điều hành ở CHẾ ĐỘ CHẠY KHÔ, kích chạy, rồi gỡ; mặc định không tạo)

Bộ kiểm này KHÔNG đăng gì, KHÔNG mở trình duyệt, KHÔNG gọi mạng, không đụng hồ sơ đăng nhập nào.
  - Mọi lần gọi lich.py ở chế độ đăng thật đều dùng "lệnh đăng giả" (một tệp Python nhỏ ghi lại tham số) thay cho dang.py.
  - Lịch của hệ điều hành chỉ được tạo với --chay-kho.
  - dang.py thật chỉ được chạy phần kiem-tra (in phiên bản, không mở trình duyệt).
Cần ffmpeg và ffprobe (đọc video mẫu); thiếu thì các phép dùng video in BỎ QUA.

Mỗi tính năng in một dòng: ĐẠT / CHƯA ĐẠT / BỎ QUA. Mã thoát 0 khi không có CHƯA ĐẠT.
Mã P1..P4: lịch đăng (lich.py). Mã L1..L2: dựng và đăng một video (dung.py, dang.py). Mã H1: không để lại __pycache__.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import csv
import datetime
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
sys.path.insert(0, str(SC))
import lich_chung as L  # noqa: E402

HE = "Windows" if os.name == "nt" else ("Mac" if sys.platform == "darwin" else sys.platform)
CHI_TIET = []
TRANG = "Trang Sao Mai Thử"
NHOM = "Nhóm Thử Nghiệm"

GIA_PY = r'''# -*- coding: utf-8 -*-
# Lenh dang GIA cua bo kiem: khong mo trinh duyet, khong mang. Chi ghi lai tham so va tra ma thoat theo che do.
import sys, os, json, time
a = sys.argv[1:]
with open(os.environ["DDV_GIA_LOG"], "a", encoding="utf-8") as f:
    f.write(json.dumps(a, ensure_ascii=False) + "\n")
try:
    with open(os.environ["DDV_GIA_CHE_DO"], encoding="utf-8") as f:
        cd = json.load(f)
except Exception:
    cd = {}
nen, ten = a[0], os.path.basename(a[1])
m = cd.get(nen + ":" + ten, "ok")
if m == "ok":
    print("XONG %s (gia)." % nen)
    sys.exit(0)
if m == "2":
    print("CHUA DANG NHAP (gia)")
    sys.exit(2)
if m == "1":
    print("LOI O BUOC: gia")
    sys.exit(1)
if m == "thieu-xong":
    print("khong in dong ket thuc")
    sys.exit(0)
if m == "treo":
    with open(os.environ["DDV_GIA_PID"], "w") as f:
        f.write(str(os.getpid()))
    time.sleep(120)
    sys.exit(0)
'''


class Hong(Exception):
    pass


class BoQua(Exception):
    pass


def co_ffprobe():
    return bool(L.tim_ffprobe()) and bool(shutil.which("ffmpeg"))


def moi_truong(thu, gia=None, home=None):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["DUNG_DANG_VIDEO_HOME"] = str(home or (thu / "home"))
    for k in ("DDV_LENH_DANG_GIA", "DDV_GIA_LOG", "DDV_GIA_CHE_DO", "DDV_GIA_PID", "DUNG_DANG_VIDEO_CHI_KHO"):
        env.pop(k, None)
    if gia:
        env.update(gia)
    return env


def chay(thu, args, han=300, cwd=None, gia=None, home=None):
    """Chạy một script bằng Python hiện tại. AN TOÀN: chạy `chay-toi-han` mà không có --chay-kho thì BẮT BUỘC có lệnh đăng giả."""
    ds = [str(x) for x in args]
    if "chay-toi-han" in ds and "--chay-kho" not in ds:
        if not gia or "DDV_LENH_DANG_GIA" not in gia or not Path(gia["DDV_LENH_DANG_GIA"]).name.startswith("gia"):
            raise Hong("DỪNG AN TOÀN: bộ kiểm không được chạy chay-toi-han thật khi chưa có lệnh đăng giả")
    try:
        p = subprocess.run([sys.executable, "-B", *ds], stdin=subprocess.DEVNULL, capture_output=True, timeout=han,
                           env=moi_truong(thu, gia, home or ((Path(cwd) / "home") if cwd else None)), cwd=cwd)
    except subprocess.TimeoutExpired:
        raise Hong("lệnh chạy quá %d giây: %s" % (han, " ".join(ds)[:100]))
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def can(dk, msg):
    if not dk:
        raise Hong(msg)


def doc_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def ghi_csv(p, rows):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=L.CAC_COT)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in L.CAC_COT})


def chuan_bi(thu, ten):
    """Thư mục làm việc riêng có 4 video mẫu. Trả đường dẫn."""
    w = thu / ten
    (w / "video").mkdir(parents=True)
    for x in "abcd":
        shutil.copy(VD / "video" / ("clip-%s.mp4" % x), w / "video" / ("clip-%s.mp4" % x))
    return w


def tao_bang(thu, w, bang="lich.csv", them=(), gia=None):
    rc, out = chay(thu, [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--nen-tang", "youtube,facebook", "--bat-dau", "ngay-mai",
                         "--thong-tin", VD / "thong-tin.csv", "--trang", TRANG, "--ra", w / bang, *them], gia=gia)
    can(rc == 0, "tao-bang lỗi: " + out[-300:])
    return w / bang


def moc_gio(bang, i, phut):
    """Giờ (chuỗi) cách giờ hẹn của dòng thứ i (xếp theo giờ) `phut` phút."""
    rows = sorted(doc_csv(bang), key=lambda r: r["gio_dang"])
    return (datetime.datetime.strptime(rows[i]["gio_dang"], "%Y-%m-%d %H:%M") + datetime.timedelta(minutes=phut)).strftime("%Y-%m-%d %H:%M")


def khoi_dong(out, n):
    """Lấy phần in của dòng bảng số n (từ 'Dòng n ' tới 'Dòng n+1 ' hoặc KET QUA)."""
    m = re.search(r"^Dòng %d \[.*?(?=^Dòng \d+ \[|^KET QUA)" % n, out, re.M | re.S)
    return m.group(0) if m else ""


# ---------------------------------------------------------------- P1 kiểm bảng đúng
def t_p1(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p1")
    b = tao_bang(thu, w)
    rc, out = chay(thu, [SC / "lich.py", "kiem", b], cwd=w)
    can(rc == 0 and "KET QUA: DAT" in out, "bảng đúng mà kiem báo không đạt: " + out[-500:])
    can("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===" in out and "Số dòng: 8" in out and "Dòng đạt: 8. Dòng có lỗi: 0." in out, "thiếu khối dán cho người dùng hoặc số liệu sai: " + out[-400:])
    can(out.count(": ĐẠT") == 8, "mỗi dòng phải in ĐẠT: " + out[:400])
    can("nhãn AI" in khoi_dong(out, 7) or "nội dung AI" in khoi_dong(out, 7), "dòng khai nhãn AI phải có cảnh báo")
    can('lich.py" xem' in out or "lich.py xem" in out, "kiem không in lệnh bước tiếp theo")
    # chữ có dấu tiếng Việt đi qua đủ
    rc, out2 = chay(thu, [SC / "lich.py", "xem", b], cwd=w)
    can(rc == 0 and "Mẹo sắp xếp góc làm việc gọn trong 5 phút" in out2, "xem không in đúng tiêu đề có dấu: " + out2[:300])
    return "bảng 8 dòng (4 video x YouTube, Facebook) qua kiểm; khối dán; cảnh báo nhãn AI; lệnh bước tiếp"


# ---------------------------------------------------------------- P1E bắt lỗi
def t_p1e(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p1e")
    (w / "loi").mkdir()
    for n in ("clip-ngang.mp4", "clip-qua-dai.mp4"):
        shutil.copy(VD / "loi" / n, w / "loi" / n)
    shutil.copy(w / "video" / "clip-a.mp4", w / "video" / "clip-a-ban-sao.mp4")
    td = "Mẹo thử nghiệm số một"
    md = "Mô tả đủ dài để qua kiểm tra của máy."

    def r(video, nen, gio, **kw):
        d = {"video": video, "nen_tang": nen, "gio_dang": gio, "tieu_de": td, "mo_ta": md, "trang": TRANG if nen == "facebook" else "",
             "nhom": NHOM if nen == "zalo" else "", "che_do": "", "ten_nhac": "khong", "nguon_nhac": "", "nhan_ai": "khong"}
        d.update(kw)
        return d
    rows = [
        r("video/clip-d.mp4", "zalo", "2026-11-17 09:00"),                                        # 1 dòng đúng
        r("video/khong-co.mp4", "youtube", "2026-11-17 10:00"),                                   # 2
        r("loi/clip-ngang.mp4", "youtube", "2026-11-17 11:00"),                                   # 3
        r("loi/clip-qua-dai.mp4", "youtube", "2026-11-17 12:00"),                                 # 4
        r("video/clip-a.mp4", "youtube", "2026-11-18 08:00", tieu_de=""),                         # 5
        r("video/clip-b.mp4", "youtube", "2026-11-18 09:00", tieu_de="T" * 101),                  # 6
        r("video/clip-c.mp4", "youtube", "2026-11-18 10:00", mo_ta="[tên sản phẩm] rất đáng dùng nhé"),   # 7
        r("video/clip-a.mp4", "facebook", "2026-11-18 11:00", trang=""),                          # 8
        r("video/clip-b.mp4", "facebook", "2026-11-18 12:00", ten_nhac="Bài thử", nguon_nhac=""),   # 9
        r("video/clip-c.mp4", "facebook", "2026-11-18 13:00", nhan_ai=""),                        # 10
        r("video/clip-d.mp4", "facebook", "2026-11-16 10:00"),                                    # 11
        r("video/clip-a.mp4", "zalo", "2026-11-30 08:00"),                                        # 12
        r("video/clip-b.mp4", "zalo", "2026-11-19 08:00", nhom=""),                               # 13
        r("video/clip-c.mp4", "zalo", "2026-11-19 15:00"),                                        # 14
        r("video/clip-d.mp4", "youtube", "2026-11-19 15:05"),                                     # 15
        r("video/clip-a-ban-sao.mp4", "youtube", "2026-11-20 08:00"),                             # 16
    ]
    b = w / "xau.csv"
    ghi_csv(b, rows)
    rc, out = chay(thu, [SC / "lich.py", "kiem", b, "--bay-gio", "2026-11-16 20:00"], cwd=w)
    can(rc == 1 and "KET QUA: KHONG DAT" in out, "bảng sai mà kiem không báo KHONG DAT (mã thoát %s)" % rc)
    mong = {1: None, 2: "Không thấy tệp video", 3: "Không đúng khung dọc 9:16", 4: "quá mức YouTube Shorts", 5: "Tiêu đề đang trống",
            6: "Tiêu đề quá dài", 7: "ký hiệu giữ chỗ", 8: "Facebook phải ghi tên Trang", 9: "chưa ghi nguồn", 10: "Nhãn AI chưa khai",
            11: "đã qua", 12: "ngoài lịch 7 ngày", 13: "Zalo phải ghi tên nhóm", 14: "Trùng giờ", 15: "Trùng giờ", 16: "Trùng video"}
    for n, ch in mong.items():
        k = khoi_dong(out, n)
        can(k, "không thấy khối của dòng %d trong kết quả" % n)
        if ch is None:
            can(": ĐẠT" in k.splitlines()[0] and "LỖI" not in k, "dòng đúng (dòng 1) bị báo lỗi oan: " + k[:300])
        else:
            can(": LỖI" in k.splitlines()[0] and ch in k, "dòng %d phải báo '%s': %s" % (n, ch, k[:300]))
    dan = out.split("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")[-1]
    can("clip-ngang.mp4" in dan and "Không đúng khung dọc 9:16" in dan and "clip-qua-dai.mp4" in dan and "Tiêu đề đang trống" in dan,
        "khối dán của kiem phải nêu TÊN VIDEO và lỗi ngắn từng dòng: " + dan[:600])
    k5 = khoi_dong(out, 5)
    can("Trùng video với dòng 16" in k5, "trùng video theo nội dung tệp (đổi tên) phải báo cả hai phía: " + k5[:300])
    can("Dòng đạt: 1. Dòng có lỗi: 15." in out, "số liệu tóm tắt sai: " + out[-500:])
    # mức giới hạn đổi được bằng tệp: dung lượng
    gh = w / "gh.json"
    gh.write_text(json.dumps({"youtube": {"max_mb": 0.01}}), encoding="utf-8")
    ghi_csv(w / "mot.csv", [r("video/clip-a.mp4", "youtube", "2026-11-18 08:00")])
    rc, out = chay(thu, [SC / "lich.py", "kiem", w / "mot.csv", "--bay-gio", "2026-11-16 20:00", "--gioi-han", gh], cwd=w)
    can(rc == 1 and "quá mức YouTube Shorts trong kiểm (0.01 MB)" in out, "dung lượng vượt mức phải báo lỗi: " + out[:300])
    # tối đa mỗi ngày mỗi nền tảng
    rc, out = chay(thu, [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--nen-tang", "youtube", "--so-ngay", "2", "--moi-ngay", "2",
                         "--khung-gio", "08:00,12:00", "--thong-tin", VD / "thong-tin.csv", "--ra", w / "hai-ngay.csv"])
    can(rc == 0, "tao-bang 2 ngày lỗi: " + out[-300:])
    rc, out = chay(thu, [SC / "lich.py", "kiem", w / "hai-ngay.csv", "--toi-da-moi-ngay", "1"], cwd=w)
    can(rc == 1 and "quá mức 1 bài mỗi ngày mỗi nền tảng" in out, "vượt số bài mỗi ngày phải báo lỗi: " + out[:300])
    return "16 dòng cố ý sai bắt đúng 14 loại lỗi (tệp, 9:16, dài, chữ, giữ chỗ, trang, nhạc, nhãn AI, giờ qua, quá 7 ngày, nhóm, trùng giờ, trùng video đổi tên) + dung lượng + mỗi ngày; dòng đúng không bị báo oan"


# ---------------------------------------------------------------- P1C cột lạ
def t_p1c(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p1c")
    ngay = (datetime.date.today() + datetime.timedelta(days=2)).strftime("%d/%m/%Y")
    dau = "Tệp video;Kênh;Thời gian;Dòng chữ chính;Mô tả;Nhạc;Nguồn nhạc;Nhãn AI;Ghi chú"
    dong = "video/clip-a.mp4;YouTube;%s 08:00;Mẹo sắp xếp góc làm việc gọn;Ba bước dọn bàn làm việc cho gọn gàng hơn;khong;;khong;nhớ xem lại" % ngay
    b = w / "excel.csv"
    b.write_text(dau + "\n" + dong + "\n", encoding="utf-8-sig")
    rc, out = chay(thu, [SC / "lich.py", "kiem", b], cwd=w)
    can(rc == 2 and "Cột lạ" in out and "Dòng chữ chính" in out and "Ghi chú" in out and "--cot" in out and "--bo-qua-cot" in out and "KHÔNG sửa tệp gốc" in out, "cột lạ phải làm dừng và nêu rõ cột + cách xử lý (mã 2): rc=%s %s" % (rc, out[:300]))
    can("KET QUA: DAT" not in out, "cột lạ mà vẫn báo đạt")
    rc, out = chay(thu, [SC / "lich.py", "kiem", b, "--cot", "Dòng chữ chính=tieu_de"], cwd=w)
    can(rc == 2 and "Ghi chú" in out and "Dòng chữ chính" not in out.split("Cột lạ trong bảng lịch:")[1].split(". Nếu")[0], "sau khi ánh xạ Tựa, Ghi chú vẫn phải bị nêu: " + out[:300])
    rc, out = chay(thu, [SC / "lich.py", "kiem", b, "--cot", "Dòng chữ chính=tieu_de", "--bo-qua-cot", "Ghi chú"], cwd=w)
    can(rc == 0 and "KET QUA: DAT" in out and "Dòng đạt: 1." in out, "ánh xạ + bỏ qua cột có chủ ý phải qua kiểm (dấu ; của Excel VN): " + out[:400])
    thieu = w / "thieu.csv"
    thieu.write_text("video,nen_tang,gio_dang\nvideo/clip-a.mp4,youtube,2026-11-20 08:00\n", encoding="utf-8")
    rc, out = chay(thu, [SC / "lich.py", "kiem", thieu], cwd=w)
    can(rc == 2 and "Thiếu cột bắt buộc" in out and "tieu_de" in out, "thiếu cột phải dừng và nêu tên cột: " + out[:300])
    rc, out = chay(thu, [SC / "lich.py", "kiem", b, "--cot", "Dòng chữ chính=khong_co_cot_nay"], cwd=w)
    can(rc == 2 and "không phải cột của skill" in out, "--cot sai tên đích phải báo: " + out[:200])
    # tên cột quen thuộc tự nhận (Tựa, Có AI không...), giá trị không/có có dấu
    tq = w / "quen.csv"
    tq.write_text("Tên file;Kênh;Thời gian;Tựa;Mô tả;Nhạc;Nguồn nhạc;Có AI không\nvideo/clip-a.mp4;YouTube;%s 08:00;Mẹo sắp xếp góc làm việc gọn;Ba bước dọn bàn làm việc cho gọn gàng hơn;không;;Không\n" % ngay, encoding="utf-8-sig")
    rc, out = chay(thu, [SC / "lich.py", "kiem", tq], cwd=w)
    can(rc == 0 and "KET QUA: DAT" in out, "tên cột quen (Tên file, Tựa, Có AI không) và giá trị 'không' có dấu phải tự nhận: " + out[:400])
    # --thong-tin với cột lạ: dừng, rồi --bo-qua-cot; không/có có dấu sang khong/co; tệp gốc không bị sửa
    tt = w / "tt-la.csv"
    tt.write_text("Tên file;Tiêu đề;Mô tả;Nhạc;Nguồn nhạc;Có AI không;Ghi chú nội bộ\n"
                  "clip-a.mp4;Mẹo A;Mô tả dài đủ cho clip a;không;;không;x\nclip-b.mp4;Mẹo B;Mô tả dài đủ cho clip b;không;;Có;y\n", encoding="utf-8-sig")
    goc = tt.read_bytes()
    cmd = [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--bo", "clip-c.mp4", "--bo", "clip-d.mp4", "--nen-tang", "youtube", "--thong-tin", tt, "--ra", w / "tt.csv"]
    rc, out = chay(thu, cmd, cwd=w)
    can(rc == 2 and "Cột lạ trong tệp --thong-tin: Ghi chú nội bộ" in out and "--bo-qua-cot" in out and not (w / "tt.csv").exists(), "tao-bang --thong-tin có cột lạ phải dừng và nêu tên: " + out[:300])
    rc, out = chay(thu, cmd + ["--bo-qua-cot", "Ghi chú nội bộ"], cwd=w)
    rr = doc_csv(w / "tt.csv") if (w / "tt.csv").exists() else []
    can(rc == 0 and [r["nhan_ai"] for r in rr] == ["khong", "co"] and rr[1]["tieu_de"] == "Mẹo B", "tao-bang --bo-qua-cot: 'không'/'Có' phải thành khong/co: rc=%s %s %s" % (rc, rr, out[-200:]))
    can(tt.read_bytes() == goc, "tệp --thong-tin gốc của người dùng bị sửa")
    return "dấu ; của Excel VN, cột lạ dừng + nêu tên, --cot ánh xạ, --bo-qua-cot, thiếu cột bắt buộc, đích --cot sai; tên cột quen tự nhận (Tên file, Tựa, Có AI không); tao-bang --thong-tin có --cot/--bo-qua-cot, không/có có dấu, tệp gốc không bị sửa"


# ---------------------------------------------------------------- P2 lập bảng 7 ngày
def t_p2(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p2")
    b = tao_bang(thu, w)
    rows = doc_csv(b)
    can(len(rows) == 8, "4 video x 2 nền tảng phải ra 8 dòng, ra %d" % len(rows))
    gios = sorted(datetime.datetime.strptime(r["gio_dang"], "%Y-%m-%d %H:%M") for r in rows)
    ngay_mai = datetime.date.today() + datetime.timedelta(days=1)
    can(gios[0].date() == ngay_mai, "bài đầu phải rơi vào ngày mai")
    can((gios[-1] - datetime.datetime.combine(ngay_mai, datetime.time(0, 0))).days < 7, "có bài ngoài khung 7 ngày")
    can(all(b2 - a2 >= datetime.timedelta(minutes=15) for a2, b2 in zip(gios, gios[1:])), "có hai bài cách nhau dưới 15 phút")
    yt = [r for r in rows if r["nen_tang"] == "youtube"]
    can(len({r["gio_dang"][:10] for r in yt}) == 4, "4 bài YouTube phải rơi vào 4 ngày khác nhau")
    can(len({r["gio_dang"][:10] for r in yt}) >= 4 and (datetime.datetime.strptime(yt[-1]["gio_dang"], "%Y-%m-%d %H:%M").date() - ngay_mai).days >= 4,
        "bài phải rải đều ra cả tuần, không dồn vào đầu")
    can(len({r["video"] for r in yt}) == 4, "mỗi video chỉ đăng một lần mỗi nền tảng")
    fb = [r for r in rows if r["nen_tang"] == "facebook"]
    can(all(r["trang"] == TRANG for r in fb) and all(r["trang"] == "" for r in yt), "tên Trang chỉ điền cho dòng Facebook")
    can(rows[0]["tieu_de"] == "Mẹo sắp xếp góc làm việc gọn trong 5 phút", "tiêu đề từ --thong-tin phải sang đúng video, giữ dấu")
    rc, out = chay(thu, [SC / "lich.py", "xem", b], cwd=w)
    can(rc == 0 and out.count("(không đăng)") == 2 and re.search(r"Thứ (Ba|Tư|Năm|Sáu|Bảy|Hai)|Chủ Nhật", out) and "[mã " in out, "xem phải in lịch theo ngày có thứ, ngày trống: " + out[:400])
    # không tự bịa: không có --thong-tin thì chữ để trống và kiem chặn
    rc, out = chay(thu, [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--nen-tang", "youtube", "--ra", w / "trong.csv"])
    can(rc == 0 and "để trống, máy không tự bịa" in out, "thiếu thông tin phải báo để trống: " + out[-300:])
    rc, out = chay(thu, [SC / "lich.py", "kiem", w / "trong.csv"], cwd=w)
    can(rc == 1 and "Tiêu đề đang trống" in out and "Chưa khai nhạc nền" in out and "Nhãn AI chưa khai" in out, "bảng để trống phải bị kiem chặn: " + out[:300])
    # hết chỗ, sai tham số
    rc, out = chay(thu, [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--nen-tang", "youtube", "--so-ngay", "2", "--thong-tin", VD / "thong-tin.csv", "--ra", w / "it.csv"])
    can(rc == 0 and "CHƯA XẾP ĐƯỢC 2 video" in out, "4 video vào 2 ngày x 1 bài phải báo 2 video chưa xếp: " + out[-300:])
    can(len(doc_csv(w / "it.csv")) == 2, "bảng 2 ngày phải 2 dòng")
    rc, out = chay(thu, [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--nen-tang", "youtube", "--so-ngay", "9", "--ra", w / "x.csv"])
    can(rc == 2 and "tối đa 7 ngày" in out, "--so-ngay 9 phải bị từ chối")
    rc, out = chay(thu, [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--nen-tang", "tiktok", "--ra", w / "x.csv"])
    can(rc == 2 and "không hiểu" in out, "nền tảng lạ phải bị từ chối")
    rc, out = chay(thu, [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--nen-tang", "youtube", "--ra", b])
    can(rc == 2 and "--ghi-de" in out, "không được ghi đè bảng cũ khi chưa cho phép")
    return "4 video x 2 nền tảng rải 4 ngày trong tuần, cách nhau từ 20 phút, đúng Trang, chữ có dấu; xem theo ngày; để trống khi thiếu thông tin; báo hết chỗ; chặn tham số sai"


# ---------------------------------------------------------------- P2L xếp liền ngày, ngày trống, khối dán của xem
def t_p2l(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p2l")
    base = [SC / "lich.py", "tao-bang", "--video-thu-muc", w / "video", "--nen-tang", "youtube,facebook", "--bat-dau", "2026-11-17",
            "--thong-tin", VD / "thong-tin.csv", "--trang", TRANG]
    rc, out = chay(thu, base + ["--ra", w / "rai.csv"], cwd=w)
    can(rc == 0 and "NGÀY TRỐNG (không có bài): 19/11 (Thứ Năm), 21/11 (Thứ Bảy), 23/11 (Thứ Hai)" in out and "--xep lien-ngay" in out, "xếp rải đều 4 video/7 ngày phải nêu ngày trống và lý do: " + out[:700])
    rc, out = chay(thu, base + ["--xep", "lien-ngay", "--ra", w / "lien.csv"], cwd=w)
    ngay = sorted({r["gio_dang"][:10] for r in doc_csv(w / "lien.csv")})
    can(rc == 0 and ngay == ["2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"], "liền ngày: 4 video phải rơi vào 4 ngày liên tiếp, ra %s" % ngay)
    can("NGÀY TRỐNG (không có bài): 21/11 (Thứ Bảy), 22/11 (Chủ Nhật), 23/11 (Thứ Hai)" in out and "LIỀN NGÀY" in out, "liền ngày phải nêu các ngày cuối trống và lý do: " + out[:700])
    yt = [r for r in doc_csv(w / "lien.csv") if r["nen_tang"] == "youtube"]
    fb = [r for r in doc_csv(w / "lien.csv") if r["nen_tang"] == "facebook"]
    can(all(y["gio_dang"][:10] == f["gio_dang"][:10] and (datetime.datetime.strptime(f["gio_dang"], "%Y-%m-%d %H:%M") - datetime.datetime.strptime(y["gio_dang"], "%Y-%m-%d %H:%M")).seconds == 1200
            for y, f in zip(yt, fb)), "Facebook phải cùng ngày và lùi 20 phút so với YouTube")
    can(json.loads((w / "lien.lich" / "xep.json").read_text(encoding="utf-8")).get("xep") == "lien-ngay", "phải lưu cách xếp để xếp lại sau này")
    # xem: khối dán có cảnh báo đăng thật, YouTube riêng tư, giờ từng nền tảng, lùi 20 phút; mã dòng có chú thích
    rc, out = chay(thu, [SC / "lich.py", "xem", w / "lien.csv"], cwd=w)
    dan = out.split("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")[-1]
    can(rc == 0 and "ĐĂNG THẬT" in dan and "Riêng tư" in dan and "lúc 08:00" in dan and "lúc 08:20" in dan and "lùi 20 phút" in dan and "CHƯA DUYỆT" in dan,
        "khối dán của xem thiếu cảnh báo đăng thật / Riêng tư / giờ từng nền tảng / lùi 20 phút: " + dan[:700])
    can("(Mã trong ngoặc vuông" in out, "xem phải chú thích mã dòng trong ngoặc vuông")
    return "xếp LIỀN NGÀY: 4 video vào 4 ngày liên tiếp, nêu ngày trống và lý do (rải đều cũng nêu); Facebook lùi 20 phút; xem in cảnh báo đăng thật, Riêng tư, giờ từng nền tảng"


# ---------------------------------------------------------------- P2S bỏ video, xếp lại, sửa chữ
def t_p2s(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p2s")
    b = tao_bang(thu, w, them=["--xep", "lien-ngay"])
    ld = w / "lich.lich"
    chay(thu, [SC / "lich.py", "duyet", b, "--xac-nhan"], cwd=w)
    can((ld / "duyet.json").exists(), "chuẩn bị: bảng phải được duyệt")
    # sửa: xem trước không ghi gì; ghi thì sửa mọi nền tảng và xoá dấu duyệt
    goc = b.read_bytes()
    rc, out = chay(thu, [SC / "lich.py", "sua", b, "clip-a.mp4", "--tieu-de", "Tiêu đề mới của clip a"], cwd=w)
    can(rc == 0 and "SẼ SỬA 2 dòng" in out and "CHƯA GHI GÌ" in out and b.read_bytes() == goc and (ld / "duyet.json").exists(), "sua không --xac-nhan không được ghi gì: " + out[:300])
    rc, out = chay(thu, [SC / "lich.py", "sua", b, "clip-a.mp4", "--tieu-de", "Tiêu đề mới của clip a", "--xac-nhan"], cwd=w)
    rr = doc_csv(b)
    can(rc == 0 and "PHẢI DUYỆT LẠI" in out and not (ld / "duyet.json").exists(), "sua phải xoá dấu duyệt và nói PHẢI DUYỆT LẠI: " + out[-300:])
    can([r["tieu_de"] for r in rr if r["video"].endswith("clip-a.mp4")] == ["Tiêu đề mới của clip a"] * 2, "sua phải đổi tiêu đề ở cả YouTube lẫn Facebook của video đó")
    can(all(r["tieu_de"] != "Tiêu đề mới của clip a" for r in rr if not r["video"].endswith("clip-a.mp4")), "sua làm đổi nhầm video khác")
    rc, out = chay(thu, [SC / "lich.py", "sua", b, "clip-khong-co.mp4", "--tieu-de", "x", "--xac-nhan"], cwd=w)
    can(rc == 2 and "Không có video hoặc mã nào khớp" in out, "sua video không có trong bảng phải báo: " + out[:200])
    # bỏ video + xếp lại
    chay(thu, [SC / "lich.py", "duyet", b, "--xac-nhan"], cwd=w)
    goc = b.read_bytes()
    rc, out = chay(thu, [SC / "lich.py", "bo-video", b, "clip-b.mp4", "--xep-lai"], cwd=w)
    can(rc == 0 and "SẼ BỎ 2 dòng" in out and "XẾP LẠI 6 dòng" in out and "CHƯA GHI GÌ" in out and b.read_bytes() == goc, "bo-video không --xac-nhan không được ghi gì: " + out[:400])
    rc, out = chay(thu, [SC / "lich.py", "bo-video", b, "clip-b.mp4", "--xep-lai", "--xac-nhan"], cwd=w)
    rr = doc_csv(b)
    ngay = sorted({r["gio_dang"][:10] for r in rr})
    can(rc == 0 and len(rr) == 6 and all("clip-b" not in r["video"] for r in rr) and len(ngay) == 3 and datetime.date.fromisoformat(ngay[2]) - datetime.date.fromisoformat(ngay[0]) == datetime.timedelta(days=2),
        "bo-video --xep-lai: còn 6 dòng, 3 ngày liên tiếp không hở: rc=%s ngày=%s %s" % (rc, ngay, out[-300:]))
    can(not (ld / "duyet.json").exists() and ("CHƯA DUYỆT" in out or "PHẢI DUYỆT LẠI" in out or "chưa duyệt" in out.lower()), "bo-video phải xoá dấu duyệt và nói rõ: " + out[-300:])
    rc, out = chay(thu, [SC / "lich.py", "kiem", b], cwd=w)
    can(rc == 0 and "Dòng đạt: 6." in out, "bảng sau khi bỏ + xếp lại phải qua kiem: " + out[-300:])
    # xếp lại sang kiểu khác
    rc, out = chay(thu, [SC / "lich.py", "xep-lai", b, "--xep", "rai-deu"], cwd=w)
    can(rc == 0 and "CHƯA GHI GÌ" in out and "NGÀY TRỐNG" in out, "xep-lai không --xac-nhan chỉ in: " + out[:400])
    return "sua: xem trước không ghi, ghi thì đổi chữ MỌI nền tảng của video và xoá dấu duyệt (PHẢI DUYỆT LẠI); bo-video --xep-lai lấp chỗ hở; xep-lai xem trước"


# ---------------------------------------------------------------- P3U chạy khô khi chưa duyệt + giả định giờ
def t_p3u(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p3u")
    b = tao_bang(thu, w, them=["--xep", "lien-ngay"])
    ld = w / "lich.lich"
    rows = sorted(doc_csv(b), key=lambda r: r["gio_dang"])
    gd = datetime.datetime.strptime(rows[2]["gio_dang"], "%Y-%m-%d %H:%M") + datetime.timedelta(minutes=15)
    chuoi = gd.strftime("%d/%m/%Y %H:%M")
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--gia-dinh-luc", chuoi], cwd=w)
    can(rc == 0 and "bảng chưa duyệt: nếu là lịch thật thì máy sẽ KHÔNG đăng bài nào" in out and ("giả định bây giờ là " + chuoi) in out, "chạy khô khi chưa duyệt + giả định giờ phải chạy được và ghi rõ: " + out[:400])
    kho = doc_csv(ld / "nhat-ky-kho.csv")
    can(any(r["ghi_chu"].startswith("den-gio") and "chưa duyệt" in r["ghi_chu"] for r in kho) and any(r["ghi_chu"].startswith("chua-den-gio") for r in kho)
        and kho[-1]["lenh_se_chay"].startswith("CHAY KHO: 3 bai den gio, 5 bai chua den gio") and sum(1 for r in kho if r["ghi_chu"].startswith("tre-qua-han")) == 2 and kho[-1]["ghi_chu"].startswith("bảng chưa duyệt"),
        "nhật ký phải ghi bài đến giờ, bài chưa đến giờ, dòng tổng, và 'bảng chưa duyệt': %s" % [(r["ghi_chu"], r["lenh_se_chay"][:30]) for r in kho])
    can(not (ld / "trang-thai.json").exists() and not (ld / "nhat-ky.csv").exists(), "chạy khô không được đổi trạng thái")
    # giờ giả định không dùng được khi đăng thật (lệnh đăng giả chỉ để qua chốt an toàn của bộ kiểm; lệnh bị từ chối trước khi gọi gì)
    gia, glog, _ = dung_gia(w)
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--gia-dinh-luc", chuoi], cwd=w, gia=gia)
    can(rc == 2 and "--gia-dinh-luc chỉ dùng được cùng --chay-kho" in out and not (ld / "nhat-ky.csv").exists() and not glog.exists(), "--gia-dinh-luc không có --chay-kho phải bị từ chối (rc=%s): %s" % (rc, out[:300]))
    # đăng thật mà chưa duyệt vẫn dừng mã 3 (lệnh đăng giả, không được gọi)
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", gd.strftime("%Y-%m-%d %H:%M")], cwd=w, gia=gia)
    can(rc == 3 and "CHƯA DUYỆT" in out and not glog.exists(), "đăng thật chưa duyệt phải mã 3, không gọi lệnh đăng: " + out[:200])
    # biến môi trường tắt cứng không đòi --gia-dinh-luc vô nghĩa
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--gia-dinh-luc", "ngày sai", "--chay-kho"], cwd=w)
    can(rc == 2 and "giờ" in out.lower(), "giờ giả định sai định dạng phải báo lỗi (rc=%s): %s" % (rc, out[:200]))
    return "chạy khô khi CHƯA DUYỆT chạy được, ghi 'bảng chưa duyệt' và cả bài chưa đến giờ; --gia-dinh-luc chỉ đi cùng --chay-kho; đăng thật chưa duyệt vẫn mã 3"


# ---------------------------------------------------------------- P3D duyệt bảng
def t_p3d(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p3d")
    b = tao_bang(thu, w)
    ld = w / "lich.lich"
    bg = moc_gio(b, 0, 10)
    gia, glog, _ = dung_gia(w)
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", bg], cwd=w, gia=gia)
    can(rc == 3 and "CHƯA DUYỆT" in out and not glog.exists(), "đăng thật mà chưa duyệt phải dừng mã 3 và không gọi lệnh đăng (rc=%s): %s" % (rc, out[:200]))
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--bay-gio", bg], cwd=w)
    can(rc == 0 and "bảng chưa duyệt: nếu là lịch thật thì máy sẽ KHÔNG đăng bài nào" in out and not (ld / "trang-thai.json").exists(),
        "chạy khô khi chưa duyệt phải chạy được và ghi 'bảng chưa duyệt' (rc=%s): %s" % (rc, out[:300]))
    can("chưa duyệt" in " ".join(r["ghi_chu"] for r in doc_csv(ld / "nhat-ky-kho.csv")), "nhật ký chạy khô phải ghi bảng chưa duyệt")
    rc, out = chay(thu, [SC / "lich.py", "duyet", b], cwd=w)
    can(rc == 0 and "CHƯA GHI GÌ" in out and not (ld / "duyet.json").exists(), "duyet không có --xac-nhan không được ghi gì")
    rc, out = chay(thu, [SC / "lich.py", "duyet", b, "--xac-nhan"], cwd=w)
    can(rc == 0 and "ĐÃ DUYỆT" in out and (ld / "duyet.json").exists(), "duyệt không được: " + out[-300:])
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--bay-gio", bg], cwd=w)
    can(rc == 0 and "ĐẾN GIỜ" in out, "đã duyệt mà chạy khô không báo đến giờ: " + out[:300])
    # sửa một ô sau khi duyệt
    goc = b.read_text(encoding="utf-8-sig")
    b.write_text(goc.replace("Mẹo sắp xếp góc làm việc gọn trong 5 phút", "Mẹo sắp xếp góc làm việc gọn trong 6 phút", 1), encoding="utf-8-sig")
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", bg], cwd=w, gia=gia)
    can(rc == 3 and "BẢNG ĐÃ ĐỔI SAU KHI DUYỆT" in out and not glog.exists(), "sửa ô sau khi duyệt mà đăng thật vẫn chạy (rc=%s): %s" % (rc, out[:200]))
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--bay-gio", bg], cwd=w)
    can(rc == 0 and "bảng đã đổi sau khi duyệt" in out, "chạy khô khi bảng đã đổi phải nói rõ lịch thật sẽ không đăng (rc=%s): %s" % (rc, out[:300]))
    b.write_text(goc, encoding="utf-8-sig")
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--bay-gio", bg], cwd=w)
    can(rc == 0, "trả bảng về nguyên trạng thì phải chạy lại được: " + out[:200])
    # đổi nội dung tệp video sau khi duyệt
    v = w / "video" / "clip-a.mp4"
    nguyen = v.read_bytes()
    v.write_bytes(nguyen + b"\x00\x00\x00\x08free")
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--bay-gio", bg], cwd=w)
    can(rc == 1 and "TỆP VIDEO ĐÃ ĐỔI" in out, "đổi tệp video sau khi duyệt mà vẫn qua (rc=%s): %s" % (rc, out[:300]))
    v.write_bytes(nguyen)
    # duyệt bảng còn lỗi bị từ chối
    b.write_text(goc.replace("Trang Sao Mai Thử", "", 1), encoding="utf-8-sig")
    rc, out = chay(thu, [SC / "lich.py", "duyet", b, "--xac-nhan"], cwd=w)
    can(rc == 1 and "KHÔNG DUYỆT" in out, "bảng còn lỗi mà vẫn duyệt được: " + out[-300:])
    return "đăng thật mà chưa duyệt thì dừng mã 3 (chạy khô thì chạy được và ghi bảng chưa duyệt); duyệt cần --xac-nhan; sửa một ô hoặc đổi tệp video sau khi duyệt thì dừng; bảng lỗi không duyệt được"


# ---------------------------------------------------------------- P3K chạy khô
def t_p3k(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p3k")
    b = tao_bang(thu, w)
    chay(thu, [SC / "lich.py", "duyet", b, "--xac-nhan"], cwd=w)
    ld = w / "lich.lich"
    mau = w / "gia-nguy-hiem.py"
    mau.write_text("import sys,os\nopen(os.environ['DDV_BAO_DONG'],'w').write('bi goi')\nsys.exit(0)\n", encoding="utf-8")
    bd = w / "bao-dong.txt"
    # cố ý trỏ lệnh đăng vào một tệp sẽ để lại dấu nếu bị gọi: chạy khô phải không gọi
    gia = {"DDV_LENH_DANG_GIA": str(mau), "DDV_BAO_DONG": str(bd)}
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--bay-gio", moc_gio(b, 1, 5)], cwd=w, gia=gia)
    can(rc == 0, "chạy khô lỗi: " + out[:300])
    can(not bd.exists(), "CHẠY KHÔ ĐÃ GỌI LỆNH ĐĂNG (có dấu báo động)")
    can(not (ld / "trang-thai.json").exists() and not (ld / "nhat-ky.csv").exists(), "chạy khô không được đổi trạng thái hay ghi nhật ký đăng")
    kho = doc_csv(ld / "nhat-ky-kho.csv")
    can(len(kho) == 9 and kho[-1]["lenh_se_chay"].startswith("CHAY KHO: 2 bai den gio, 6 bai chua den gio")
        and sum(1 for r in kho if r["ghi_chu"].startswith("den-gio")) == 2 and sum(1 for r in kho if r["ghi_chu"].startswith("chua-den-gio")) == 6,
        "nhật ký chạy khô phải có 2 bài đến giờ, 6 bài chưa đến giờ + dòng tổng: %s" % [r["ghi_chu"] for r in kho])
    can("CHƯA ĐẾN GIỜ, máy sẽ chạy lúc" in out and "(chạy thử, không đăng gì)" in out, "chạy khô phải in cả bài chưa đến giờ và giải thích chữ 'chạy khô': " + out[:400])
    can("ĐẾN GIỜ" in out and "chạy thử nên không chạy" in out and "--thu" not in out, "chạy khô phải nói rõ không chạy")
    # biến môi trường tắt cứng cũng buộc chạy khô dù quên cờ
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", moc_gio(b, 1, 5)], cwd=w, gia={**gia, "DUNG_DANG_VIDEO_CHI_KHO": "1"})
    can(rc == 0 and not bd.exists() and "CHẠY KHÔ" in out, "DUNG_DANG_VIDEO_CHI_KHO=1 phải buộc chạy khô: " + out[:200])
    return "đến giờ chỉ ghi nhật ký lệnh SẼ chạy; không gọi lệnh đăng (có dấu báo động), không đổi trạng thái; biến DUNG_DANG_VIDEO_CHI_KHO=1 buộc chạy khô"


# ---------------------------------------------------------------- P3 chạy tới giờ với lệnh đăng giả
def dung_gia(w, che_do=None):
    gp = w / "gia-dang.py"
    gp.write_text(GIA_PY, encoding="ascii")
    log = w / "gia.log"
    cd = w / "gia-che-do.json"
    cd.write_text(json.dumps(che_do or {}), encoding="utf-8")
    return {"DDV_LENH_DANG_GIA": str(gp), "DDV_GIA_LOG": str(log), "DDV_GIA_CHE_DO": str(cd), "DDV_GIA_PID": str(w / "gia.pid")}, log, cd


def doc_log(log):
    if not Path(log).exists():
        return []
    return [json.loads(x) for x in Path(log).read_text(encoding="utf-8").splitlines() if x.strip()]


def t_p3(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p3")
    b = tao_bang(thu, w)
    rows = sorted(doc_csv(b), key=lambda r: r["gio_dang"])
    gia, log, cd = dung_gia(w)
    ld = w / "lich.lich"
    tt = lambda: json.loads((ld / "trang-thai.json").read_text(encoding="utf-8")) if (ld / "trang-thai.json").exists() else {}  # noqa: E731
    chay(thu, [SC / "lich.py", "duyet", b, "--xac-nhan"], cwd=w)
    ma = {}
    rc, out = chay(thu, [SC / "lich.py", "bao-cao", b], cwd=w)
    for i, r in enumerate(rows):
        m = re.findall(r"\[(\w{8})\] " + datetime.datetime.strptime(r["gio_dang"], "%Y-%m-%d %H:%M").strftime("%d/%m %H:%M"), out)
        can(m, "bao-cao không in mã dòng %d" % i)
        ma[i] = m[0]
    g = lambda r: datetime.datetime.strptime(r["gio_dang"], "%Y-%m-%d %H:%M")  # noqa: E731
    f = lambda d: d.strftime("%Y-%m-%d %H:%M")  # noqa: E731
    cd.write_text(json.dumps({"youtube:clip-a.mp4": "ok", "facebook:clip-a.mp4": "2", "youtube:clip-b.mp4": "1"}), encoding="utf-8")
    # giai đoạn A: dòng 0 và 1 đến giờ; 0 đăng ổn, 1 chưa đăng nhập
    bgA = g(rows[1]) + datetime.timedelta(minutes=5)
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", f(bgA)], cwd=w, gia=gia)
    can(rc == 1, "có bài chưa đăng nhập thì mã thoát phải 1, được %s: %s" % (rc, out[-300:]))
    lg = doc_log(log)
    can(len(lg) == 2, "phải gọi lệnh đăng đúng 2 lần, gọi %d" % len(lg))
    a0, a1 = lg
    can(a0[0] == "youtube" and a0[1].endswith("clip-a.mp4") and a0[a0.index("--tieu-de") + 1] == rows[0]["tieu_de"] and a0[a0.index("--mo-ta") + 1] == rows[0]["mo_ta"],
        "tham số lệnh đăng YouTube sai: %s" % a0)
    can("--cong-khai" not in a0 and "--thu" not in a0 and "--thu" not in a1, "lệnh đăng có tham số không được phép (--cong-khai/--thu): %s" % a0)
    can(a1[0] == "facebook" and a1[a1.index("--trang") + 1] == TRANG, "tham số lệnh đăng Facebook sai: %s" % a1)
    s = tt()
    can(s[ma[0]]["trang_thai"] == "da-dang" and s[ma[1]]["trang_thai"] == "chua-dang-nhap", "trạng thái sau lần A sai: %s" % {k: v["trang_thai"] for k, v in s.items()})
    can("CHƯA ĐĂNG NHẬP" in out and "XONG" in out, "phải in kết quả từng bài")
    nk = doc_csv(ld / "nhat-ky.csv")
    can([x["ket_qua"] for x in nk] == ["da-dang", "chua-dang-nhap"], "nhật ký sai: %s" % [x["ket_qua"] for x in nk])
    can(len(doc_csv(w / "home" / "lich-da-dang.csv")) == 1, "lịch sử đã đăng phải có 1 dòng")
    # chạy lại cùng giờ: không đăng lại bài xong, bài chưa đăng nhập nghỉ 60 phút
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", f(bgA)], cwd=w, gia=gia)
    can(rc == 0 and len(doc_log(log)) == 2, "chạy lại ngay phải không gọi lệnh đăng lần nào (hiện %d lần)" % len(doc_log(log)))
    # sau 61 phút: thử lại bài chưa đăng nhập (giờ đã đăng nhập ổn)
    cd.write_text(json.dumps({"youtube:clip-b.mp4": "1"}), encoding="utf-8")
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", f(bgA + datetime.timedelta(minutes=61))], cwd=w, gia=gia)
    lg = doc_log(log)
    can(rc == 0 and len(lg) == 3 and lg[2][0] == "facebook" and tt()[ma[1]]["trang_thai"] == "da-dang", "sau 61 phút phải thử lại đúng bài chưa đăng nhập và đăng được: rc=%s %s" % (rc, out[-300:]))
    # giai đoạn B: bài lỗi (mã 1) không tự chạy lại
    bgB = g(rows[2]) + datetime.timedelta(minutes=2)
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", f(bgB)], cwd=w, gia=gia)
    can(rc == 1 and tt()[ma[2]]["trang_thai"] == "loi-can-kiem" and "KHÔNG tự chạy lại" in out and len(doc_log(log)) == 4, "bài lỗi phải thành loi-can-kiem, rc=1: %s" % out[-300:])
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", f(bgB + datetime.timedelta(minutes=5))], cwd=w, gia=gia)
    can(rc == 0 and len(doc_log(log)) == 4, "bài lỗi không được tự chạy lại (để khỏi đăng trùng)")
    rc, out = chay(thu, [SC / "lich.py", "danh-dau", b, ma[2], "chua-dang"], cwd=w)
    can(rc == 0 and ma[2] not in tt(), "danh-dau chua-dang phải xoá trạng thái")
    cd.write_text(json.dumps({}), encoding="utf-8")
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", f(bgB + datetime.timedelta(minutes=8))], cwd=w, gia=gia)
    can(rc == 0 and len(doc_log(log)) == 5 and tt()[ma[2]]["trang_thai"] == "da-dang", "sau khi người dùng kiểm tay và đánh dấu chưa đăng thì được đăng lại: " + out[-300:])
    # giai đoạn C: trễ quá hạn
    bgC = g(rows[5]) + datetime.timedelta(minutes=30)
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", f(bgC)], cwd=w, gia=gia)
    lg = doc_log(log)
    can(tt()[ma[3]]["trang_thai"] == "tre-qua-han" and tt()[ma[4]]["trang_thai"] == "da-dang" and tt()[ma[5]]["trang_thai"] == "da-dang", "bài 3 trễ phải bị bỏ, bài 4 và 5 đăng: %s" % {k: v["trang_thai"] for k, v in tt().items()})
    can(len(lg) == 7 and not any(x[1].endswith("clip-b.mp4") and x[0] == "facebook" for x in lg[5:]), "bài trễ quá hạn không được đăng")
    # giai đoạn D: nhãn AI không tự đăng
    bgD = g(rows[7]) + datetime.timedelta(minutes=10)
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", f(bgD)], cwd=w, gia=gia)
    can(rc == 0 and len(doc_log(log)) == 7 and tt()[ma[6]]["trang_thai"] == "cho-tay" and tt()[ma[7]]["trang_thai"] == "cho-tay", "bài khai nhãn AI phải chờ đăng tay, không gọi lệnh đăng: " + out[-300:])
    rc, out = chay(thu, [SC / "lich.py", "bao-cao", b], cwd=w)
    can("CẦN NGƯỜI XỬ LÝ" in out and "cho-tay" in out and "tre-qua-han" in out and "Lịch đã hết việc" in out, "bao-cao phải nêu việc cần người xử lý và báo hết việc: " + out[-400:])
    # lịch sử chống trùng: video đã đăng thì bảng mới bị chặn
    w2 = chuan_bi(thu, "p3-moi")
    b2 = tao_bang(thu, w2)
    rc, out = chay(thu, [SC / "lich.py", "kiem", b2], cwd=w2, home=w / "home")
    can(rc == 1 and "đã đăng lên YouTube Shorts" in out, "video đã đăng ở bảng trước phải bị chặn khi hẹn lại: " + out[:400])
    return "đến giờ gọi đúng tham số (không --thu, không --cong-khai), không đăng lại bài xong, chưa đăng nhập thử lại sau 60 phút, bài lỗi không tự chạy lại, bài trễ bị bỏ, nhãn AI chờ đăng tay, chống trùng với bài đã đăng (LỆNH ĐĂNG GIẢ)"


def t_p3t(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "p3t")
    b = tao_bang(thu, w)
    gia, log, cd = dung_gia(w, {"youtube:clip-a.mp4": "treo"})
    chay(thu, [SC / "lich.py", "duyet", b, "--xac-nhan"], cwd=w)
    rows = sorted(doc_csv(b), key=lambda r: r["gio_dang"])
    bg = datetime.datetime.strptime(rows[0]["gio_dang"], "%Y-%m-%d %H:%M") + datetime.timedelta(minutes=1)
    t0 = time.time()
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--bay-gio", bg.strftime("%Y-%m-%d %H:%M"), "--han-moi-bai", "4"], cwd=w, gia=gia, han=120)
    can(rc == 1 and time.time() - t0 < 100, "bài treo phải bị dừng đúng hạn (rc=%s, %.0f giây): %s" % (rc, time.time() - t0, out[-300:]))
    s = json.loads((w / "lich.lich" / "trang-thai.json").read_text(encoding="utf-8"))
    can(any(v["trang_thai"] == "loi-can-kiem" and "quá 4 giây" in v["ghi_chu"] for v in s.values()), "bài quá hạn phải thành loi-can-kiem: %s" % s)
    pid = (w / "gia.pid").read_text(encoding="utf-8").strip()
    for _ in range(20):
        if not L.pid_con_song(pid):
            break
        time.sleep(0.5)
    can(not L.pid_con_song(pid), "tiến trình đăng treo (pid %s) vẫn còn sống sau khi quá hạn" % pid)
    # khoá chống chạy chồng
    ld = w / "lich.lich"
    (ld / "khoa.json").write_text(json.dumps({"pid": os.getpid(), "luc": time.time()}), encoding="utf-8")
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--bay-gio", bg.strftime("%Y-%m-%d %H:%M")], cwd=w)
    can(rc == 0 and "ĐANG CÓ LẦN CHẠY KHÁC" in out and not (ld / "nhat-ky-kho.csv").exists(), "có khoá của tiến trình đang sống thì phải không làm gì: " + out[:300])
    chet = subprocess.Popen([sys.executable, "-c", "pass"])
    chet.wait()
    (ld / "khoa.json").write_text(json.dumps({"pid": chet.pid, "luc": time.time()}), encoding="utf-8")
    rc, out = chay(thu, [SC / "lich.py", "chay-toi-han", b, "--chay-kho", "--bay-gio", bg.strftime("%Y-%m-%d %H:%M")], cwd=w)
    can(rc == 0 and "ĐANG CÓ LẦN CHẠY KHÁC" not in out and (ld / "nhat-ky-kho.csv").exists() and not (ld / "khoa.json").exists(), "khoá của tiến trình đã chết phải được dọn và chạy tiếp: " + out[:300])
    return "bài treo bị dừng đúng hạn và thành loi-can-kiem, tiến trình con đã chết; khoá chống chạy chồng (đang sống thì nhường, đã chết thì dọn)"


# ---------------------------------------------------------------- P4 lịch hệ điều hành (chỉ chạy khô)
def liet_ke(thu):
    rc, out = chay(thu, [SC / "lich.py", "ds-lich"])
    can(rc == 0, "ds-lich lỗi: " + out[-200:])
    return out


def t_p4(thu, thu_muc_thu):
    can(co_ffprobe(), "")
    ten = "thu-ddv-%d" % os.getpid()
    mac = sys.platform == "darwin"
    label = ("com.dungdangvideo." if mac else "dung-dang-video-") + ten
    cha = Path(thu_muc_thu) if thu_muc_thu else Path.home() / ("ddv-thu-%d" % os.getpid())
    w = cha / ("lich-%d" % os.getpid())
    (w / "video").mkdir(parents=True)
    shutil.copy(VD / "video" / "clip-a.mp4", w / "video" / "clip-a.mp4")
    b = w / "lich.csv"
    nhat = []
    da_tao = False
    try:
        bay_gio = datetime.datetime.now().replace(microsecond=0)
        gio_hen = (bay_gio - datetime.timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M")
        ghi_csv(b, [{"video": "video/clip-a.mp4", "nen_tang": "youtube", "gio_dang": gio_hen, "tieu_de": "Mẹo thử lịch hệ điều hành", "mo_ta": "Mô tả thử lịch chạy khô, không đăng gì cả.",
                     "ten_nhac": "khong", "nhan_ai": "khong"}])
        truoc = liet_ke(thu)
        # chưa duyệt: lịch thật bị từ chối, lịch chạy khô thì được xem trước
        rc, out = chay(thu, [SC / "lich.py", "dat-lich-he-thong", b, "--ten", ten, "--moi-phut", "1439", "--xac-nhan"], cwd=w)
        can(rc == 3 and "KHÔNG TẠO LỊCH THẬT" in out and ten not in liet_ke(thu), "bảng chưa duyệt mà tạo được lịch ĐĂNG THẬT (rc=%s): %s" % (rc, out[-300:]))
        rc, out = chay(thu, [SC / "lich.py", "dat-lich-he-thong", b, "--ten", ten, "--chay-kho", "--moi-phut", "1439"], cwd=w)
        can(rc == 0 and "CHƯA TẠO GÌ" in out and "CHẠY KHÔ (chạy thử, không đăng gì)" in out and ten in out and "Trình Python lịch sẽ dùng" in out, "xem trước phải nói rõ chạy khô, chưa tạo gì: " + out[-400:])
        can("KHÔNG TẠO LỊCH THẬT" not in out and "lịch thật sẽ không" not in out.lower() and "cả bài đến giờ lẫn bài chưa đến giờ" in out, "xem trước lịch CHẠY KHÔ không được in câu 'không tạo lịch thật': " + out[-500:])
        can(liet_ke(thu) == truoc, "xem trước đã tạo lịch thật")
        nhat.append("xem trước: " + [ln for ln in out.splitlines() if "Việc sẽ làm" in ln][0][:120])
        # duyệt với giờ giả định cách đây 2 giờ (bài hẹn 30 phút trước)
        rc, out = chay(thu, [SC / "lich.py", "duyet", b, "--xac-nhan", "--bay-gio", (bay_gio - datetime.timedelta(hours=2)).strftime("%Y-%m-%d %H:%M")], cwd=w)
        can(rc == 0 and "ĐÃ DUYỆT" in out, "duyệt lỗi: " + out[-300:])
        rc, out = chay(thu, [SC / "lich.py", "dat-lich-he-thong", b, "--ten", ten, "--moi-phut", "1439"], cwd=w)
        can(rc == 0 and "CHƯA TẠO GÌ" in out and "ĐĂNG THẬT" in out and "mở trình duyệt CÓ CỬA SỔ" in out, "xem trước lịch đăng thật phải cảnh báo rõ (và vẫn không tạo): " + out[-500:])
        can(liet_ke(thu) == truoc, "xem trước lịch đăng thật đã tạo lịch")
        rc, out = chay(thu, [SC / "lich.py", "dat-lich-he-thong", b, "--ten", ten, "--chay-kho", "--moi-phut", "1439", "--xac-nhan"], cwd=w)
        can(rc == 0 and "ĐÃ TẠO" in out and "CẢNH BÁO" not in out, "tạo lịch chạy khô không được: " + out[-400:])
        da_tao = True
        nhat.append("tạo: " + [ln for ln in out.splitlines() if "ĐÃ TẠO" in ln][0])
        ds = liet_ke(thu)
        can(ten in ds, "ds-lich không liệt kê lịch vừa tạo: " + ds)
        if mac:
            can("CHẠY KHÔ" in ds, "ds-lich phải ghi lịch này là CHẠY KHÔ: " + ds)
        nhat.append("liệt kê khi đang có lịch: " + ds.strip().replace("\n", " // ")[:300])
        rc, out = chay(thu, [SC / "lich.py", "dat-lich-he-thong", b, "--ten", ten, "--chay-kho", "--moi-phut", "1439", "--xac-nhan"], cwd=w)
        can(rc == 2 and "đã có" in out, "tạo trùng tên phải bị từ chối")
        # kích chạy ngay
        if mac:
            r = subprocess.run(["launchctl", "kickstart", "-k", "gui/%d/%s" % (os.getuid(), label)], capture_output=True, timeout=60)
            can(r.returncode == 0, "launchctl kickstart lỗi: " + (r.stderr or b"").decode("utf-8", "replace"))
        else:
            r = subprocess.run(["schtasks", "/Run", "/TN", label], capture_output=True, timeout=60)
            can(r.returncode == 0, "schtasks /Run lỗi: " + (r.stdout + r.stderr).decode("utf-8", "replace"))
        kho = w / "lich.lich" / "nhat-ky-kho.csv"
        han = time.time() + 420
        while time.time() < han and not kho.exists():
            time.sleep(3)
        lg = w / "lich.lich" / "chay-he-thong.log"
        can(kho.exists(), "đã kích chạy nhưng sau 7 phút chưa có nhật ký chạy khô. Log: " + (lg.read_text(encoding="utf-8", errors="replace")[-300:] if lg.exists() else "không có"))
        dong = doc_csv(kho)
        can(len(dong) >= 2 and "CHAY KHO: 1 bai den gio" in dong[-1]["lenh_se_chay"], "lần chạy do lịch kích phải thấy 1 bài đến giờ: %s" % dong)
        can(not (w / "lich.lich" / "trang-thai.json").exists() and not (w / "lich.lich" / "nhat-ky.csv").exists(), "lần chạy khô do lịch kích đã đổi trạng thái hoặc ghi nhật ký đăng")
        nhat.append("lịch kích chạy ngay: nhật ký chạy khô ghi %d dòng, bài đến giờ được nhận ra, không đổi trạng thái" % len(dong))
    finally:
        cmd_tep = w / "lich.lich" / ("chay-%s.cmd" % ten)
        co_cmd_truoc = cmd_tep.exists()
        rc, out = chay(thu, [SC / "lich.py", "go-lich", "--ten", ten, "--xac-nhan"])
        nhat.append("gỡ: " + out.strip().replace("\n", " // ")[:300])
        loi_go = ""
        if da_tao:
            if "ĐÃ GỠ" not in out:
                loi_go = "go-lich không in dòng ĐÃ GỠ"
            elif not mac and (cmd_tep.exists() or (co_cmd_truoc and "đã xoá tệp lệnh" not in out)):
                loi_go = "go-lich (Windows) phải xoá tệp lệnh chay-%s.cmd và nêu trong dòng ĐÃ GỠ (còn tệp: %s, trước đó có: %s)" % (ten, cmd_tep.exists(), co_cmd_truoc)
            elif not mac and not co_cmd_truoc:
                loi_go = "dat-lich-he-thong (Windows) không sinh tệp lệnh chay-%s.cmd để kiểm việc gỡ" % ten
            elif mac and "đã xoá tệp lịch" not in out:
                loi_go = "go-lich (Mac) phải nêu đã xoá tệp lịch .plist trong dòng ĐÃ GỠ"
        sau = liet_ke(thu)
        nhat.append("LIỆT KÊ SAU KHI GỠ: " + sau.strip().replace("\n", " // "))
        con = ten in sau
        if mac:
            con = con or (Path.home() / "Library" / "LaunchAgents" / ("%s.plist" % label)).exists() or \
                subprocess.run(["launchctl", "print", "gui/%d/%s" % (os.getuid(), label)], capture_output=True).returncode == 0
        else:
            con = con or subprocess.run(["schtasks", "/Query", "/TN", label], capture_output=True).returncode == 0
        shutil.rmtree(cha if not thu_muc_thu else w, ignore_errors=True)
        CHI_TIET.append(("P4", nhat))
        if con:
            raise Hong("CHƯA GỠ SẠCH lịch thử " + label + " - phải gỡ tay: " + " | ".join(nhat[-2:]))
        if loi_go:
            raise Hong(loi_go + ": " + out.strip()[:300])
    return "xem trước không tạo gì (lịch chạy khô không in câu 'không tạo lịch thật'); chưa duyệt thì không tạo lịch đăng thật; tạo lịch CHẠY KHÔ, liệt kê, kích chạy ngay, nhật ký ghi bài đến giờ mà không đăng; gỡ sạch: dòng ĐÃ GỠ nêu việc đã xoá (Windows xoá cả tệp .cmd, Mac xoá .plist), liệt kê sau khi gỡ không còn"


# ---------------------------------------------------------------- L: dựng và đăng một video
def t_l1(thu):
    rc, out = chay(thu, [SC / "dang.py", "kiem-tra"])
    can("Python:" in out and "ffmpeg:" in out and "Hồ sơ đăng nhập lưu ở:" in out, "dang.py kiem-tra không in đủ phần kiểm máy: " + out[:300])
    can(str(thu / "home") in out, "dang.py kiem-tra phải đọc thư mục hồ sơ từ DUNG_DANG_VIDEO_HOME")
    can(not (thu / "home" / "ho-so").exists() or not any((thu / "home" / "ho-so").iterdir()), "kiem-tra không được tạo hồ sơ trình duyệt")
    return "dang.py kiem-tra chạy (in phiên bản, ffmpeg, hồ sơ; không mở trình duyệt, không tạo hồ sơ)"


def t_l2(thu):
    can(co_ffprobe(), "")
    w = chuan_bi(thu, "l2")
    phieu = {"ra": "ket-qua/video.mp4", "canh": [
        {"file": "video/clip-a.mp4", "tu": 0, "den": 3, "chu_chinh": "TIÊU ĐỀ THỬ", "chu_phu": "Dòng phụ có dấu"},
        {"file": "video/clip-b.mp4", "tu": 0, "den": 3}]}
    (w / "phieu.json").write_text(json.dumps(phieu, ensure_ascii=False), encoding="utf-8")
    rc, out = chay(thu, [SC / "dung.py", w / "phieu.json"], han=900, cwd=w)
    can(rc == 0 and "XONG:" in out, "dung.py không dựng được: " + out[-500:])
    v = w / "ket-qua" / "video.mp4"
    can(v.exists() and v.stat().st_size > 10000 and (w / "ket-qua" / "video-xem.jpg").exists(), "thiếu video hoặc ảnh xem nhanh")
    info = L.doc_video(v)
    can(info["rong"] == 1080 and info["cao"] == 1920 and info["co_tieng"] and 5.5 < info["giay"] < 6.6, "video dựng sai khung/tiếng/thời lượng: %s" % info)
    ghi_csv(w / "mot.csv", [{"video": "ket-qua/video.mp4", "nen_tang": "youtube", "gio_dang": (datetime.datetime.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d 08:00"),
                              "tieu_de": "Video dựng bằng dung.py", "mo_ta": "Video ghép hai cảnh mẫu để thử kiểm.", "ten_nhac": "khong", "nhan_ai": "khong"}])
    rc, out = chay(thu, [SC / "lich.py", "kiem", w / "mot.csv"], cwd=w)
    can(rc == 0 and "KET QUA: DAT" in out and "Độ phân giải thấp" not in out, "video do dung.py dựng phải qua kiem (1080x1920): " + out[:300])
    return "dung.py dựng 2 cảnh mẫu ra 1080x1920 có tiếng 6 giây, rồi lich.py kiem nhận video đó là đạt"


def t_h1(thu):
    thua = [str(p.relative_to(GOC)) for p in GOC.rglob("__pycache__")]
    can(not thua, "chạy bộ kiểm làm sinh __pycache__ trong thư mục skill: " + ", ".join(thua[:4]))
    return "chạy xong không có __pycache__ trong thư mục skill"


CAC = [("P1", "Kiểm trước khi hẹn: bảng đúng qua kiểm, in khối dán cho người dùng, cảnh báo nhãn AI", t_p1, False),
       ("P1E", "Kiểm trước khi hẹn: bắt lỗi (tệp, 9:16, độ dài, dung lượng, chữ, nhạc, nhãn AI, giờ, trùng giờ, trùng video)", t_p1e, False),
       ("P1C", "Kiểm trước khi hẹn: cột lạ thì dừng, ánh xạ cột, dấu ; của Excel", t_p1c, False),
       ("P2", "Lịch 7 ngày: lập bảng rải đều, xem theo ngày, không tự bịa chữ", t_p2, False),
       ("P2L", "Lịch 7 ngày: xếp liền ngày (mỗi ngày một video), nêu ngày trống, xem in khối dán đủ ý", t_p2l, False),
       ("P2S", "Lịch 7 ngày: bỏ video, xếp lại, sửa chữ một video (mọi nền tảng), phải duyệt lại", t_p2s, False),
       ("P3D", "Lịch 7 ngày: người dùng duyệt, sửa sau duyệt thì dừng", t_p3d, False),
       ("P3U", "Lịch 7 ngày: chạy khô khi chưa duyệt, giả định giờ, hiện cả bài chưa đến giờ", t_p3u, False),
       ("P3K", "Lịch 7 ngày: chạy khô (không đăng, không mở trình duyệt)", t_p3k, False),
       ("P3", "Lịch 7 ngày: đến giờ gọi lệnh đăng đúng tham số, không đăng trùng, bài lỗi không tự chạy lại (lệnh đăng giả)", t_p3, False),
       ("P3T", "Lịch 7 ngày: quá hạn thì dừng đúng, khoá chống chạy chồng", t_p3t, False),
       ("P4", "Lịch của hệ điều hành (chạy khô): xem trước, tạo, kích chạy, liệt kê, gỡ sạch", None, True),
       ("L1", "Cơ bản: dang.py kiem-tra", t_l1, False),
       ("L2", "Cơ bản: dung.py dựng video, lich.py kiem nhận video đó", t_l2, False),
       ("H1", "Sạch: chạy mọi phép trên không để lại __pycache__ trong thư mục skill", t_h1, False)]


def main():
    ap = argparse.ArgumentParser(description="Bộ kiểm video-edit-and-post")
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--lich-that", action="store_true", help="thử tạo lịch của hệ điều hành (chỉ ở chế độ CHẠY KHÔ), kích chạy, gỡ")
    ap.add_argument("--thu-muc-thu", help="thư mục cha cho bảng lịch của phép thử P4 (mặc định: thư mục nhà; launchd không tin thư mục tạm)")
    ap.add_argument("--chi-tiet", action="store_true", help="in thêm chi tiết của phép thử lịch")
    ap.add_argument("--chi", help="chỉ chạy các mã này, cách nhau dấu phẩy (ví dụ P1,P3K)")
    a = ap.parse_args()
    thu = Path(tempfile.mkdtemp(prefix="ddv_kiem_"))
    (thu / "home").mkdir()
    kq = []
    chon = [x.strip().upper() for x in a.chi.split(",")] if a.chi else None
    for ma, ten, ham, can_co in CAC:
        if chon and ma not in chon:
            continue
        t0 = time.time()
        try:
            if ma == "P4":
                if not a.lich_that:
                    raise BoQua("thiếu cờ --lich-that (bộ kiểm không tự tạo lịch của hệ điều hành trên máy bạn)")
                if not co_ffprobe():
                    raise BoQua("thiếu ffmpeg hoặc ffprobe")
                ly = t_p4(thu, a.thu_muc_thu)
            else:
                try:
                    ly = ham(thu)
                except Hong as e:
                    if str(e) == "" and not co_ffprobe():
                        raise BoQua("thiếu ffmpeg hoặc ffprobe (cài ffmpeg rồi chạy lại)")
                    raise
            ket = "ĐẠT"
        except BoQua as e:
            ket, ly = "BỎ QUA", str(e)
        except Hong as e:
            ket, ly = "CHƯA ĐẠT", str(e)[:400]
        except Exception as e:  # noqa: BLE001
            ket, ly = "CHƯA ĐẠT", ("%s: %s" % (type(e).__name__, e))[:400]
        nhan = {"ĐẠT": "ĐẠT       ", "CHƯA ĐẠT": "CHƯA ĐẠT  ", "BỎ QUA": "BỎ QUA    "}[ket]
        print("%s%s %s%s" % (nhan, ma, ten, (": " + ly) if ly else ""))
        kq.append({"ma": ma, "ten": ten, "ket_qua": ket, "ly_do": ly, "he_dieu_hanh": HE, "giay": round(time.time() - t0, 1)})
    d = sum(1 for k in kq if k["ket_qua"] == "ĐẠT")
    h = sum(1 for k in kq if k["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for k in kq if k["ket_qua"] == "BỎ QUA")
    print("KẾT QUẢ: %d ĐẠT, %d CHƯA ĐẠT, %d BỎ QUA" % (d, h, b))
    if a.chi_tiet:
        for ma, ds in CHI_TIET:
            for x in ds:
                print("  [%s] %s" % (ma, x))
    if a.json:
        for k in kq:
            for ma, ds in CHI_TIET:
                if k["ma"] == ma:
                    k["chi_tiet"] = ds
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False, indent=1)
    if a.giu:
        print("Giữ thư mục tạm:", thu)
    else:
        shutil.rmtree(thu, ignore_errors=True)
    sys.exit(0 if h == 0 else 1)


if __name__ == "__main__":
    main()
