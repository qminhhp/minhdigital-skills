# -*- coding: utf-8 -*-
"""Bộ kiểm tự chạy của auto-subtitles. Một lệnh, không tham số bắt buộc:

  python kiem/kiem.py            (Mac: python3 kiem/kiem.py)
  python kiem/kiem.py --json kq.json
  python kiem/kiem.py --giu      (giữ thư mục tạm có video và ảnh khung để tự xem)

Chạy THẬT trên clip mẫu trong vi-du/: in phụ đề cả 5 kiểu vào video, trích khung hình rồi đo bằng số (vị trí chữ, màu, nhấn từ khoá).
Cần Pillow, ffmpeg và ffprobe. Mỗi tính năng in một dòng ĐẠT / CHƯA ĐẠT / BỎ QUA. Mã thoát 0 khi không có CHƯA ĐẠT.
Mã P1..P6: tính năng mở rộng (phu_de_mo_rong.py). Mã L1..L2: phần cơ bản (phu_de.py). Mã H1: không để lại __pycache__.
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
import platform
import re
import shutil
import subprocess
import tempfile
import time
import unicodedata
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SC = GOC / "scripts"
VD = GOC / "vi-du"
sys.path.insert(0, str(SC))

HE = "Windows" if os.name == "nt" else ("Mac" if sys.platform == "darwin" else sys.platform)
KET_QUA = []
THU_TU = ["vien-den", "hop-den", "nen-mau", "bong-mem", "karaoke"]
T_GIUA, T_SOM, T_MUON = 6.3, 8.9, 10.9     # giây trong phu-de-mau.mp4: T_GIUA nằm trong phụ đề số 2 (4,47 đến 8,2); T_SOM và T_MUON nằm trong phụ đề số 3 (8,4 đến 11,3), một trang duy nhất ở mọi kiểu
VIDEO = VD / "phu-de-mau.mp4"
LOI_MAU = VD / "phu-de-mau.srt"


class Hong(Exception):
    pass


class BoQua(Exception):
    pass


def can(ok, msg):
    if not ok:
        raise Hong(msg)


def kiem(ma, ten):
    def dec(f):
        KET_QUA.append((ma, ten, f))
        return f
    return dec


def chay_py(script, *args, han=600, cwd=None):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        p = subprocess.run([sys.executable, "-B", str(SC / script)] + [str(x) for x in args], stdin=subprocess.DEVNULL, capture_output=True, timeout=han, env=env, cwd=cwd)
    except subprocess.TimeoutExpired:
        raise Hong("lệnh %s quá hạn %ds" % (script, han))
    return p.returncode, p.stdout.decode("utf-8", errors="replace"), p.stderr.decode("utf-8", errors="replace")


def ffprobe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", str(f)],
                       capture_output=True, timeout=120)
    j = json.loads(r.stdout.decode("utf-8", errors="replace"))
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return int(v["width"]), int(v["height"]), float(j["format"]["duration"]), any(s["codec_type"] == "audio" for s in j["streams"])


def khung(video, t, ra_png):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-ss", "%.2f" % t, "-i", str(video), "-frames:v", "1", str(ra_png)], capture_output=True, timeout=300)
    can(r.returncode == 0 and Path(ra_png).is_file(), "ffmpeg không trích được khung hình: %s" % r.stderr.decode("utf-8", errors="replace")[-200:])
    from PIL import Image
    return Image.open(ra_png).convert("RGB")


def diem_anh(im):
    """Danh sách điểm ảnh (Pillow mới bỏ getdata, đổi sang get_flattened_data)."""
    return list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())


def luma(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


def gan(p, c, d):
    return max(abs(p[0] - c[0]), abs(p[1] - c[1]), abs(p[2] - c[2])) < d


def do_chu(goc, moi):
    """Vùng chữ = nơi khung hình có phụ đề khác khung hình gốc. Trả số đo màu trong vùng đó."""
    from PIL import ImageChops
    d = ImageChops.difference(goc, moi).convert("L").point(lambda v: 255 if v > 40 else 0)
    bb = d.getbbox()
    if not bb:
        return None
    diem = sum(1 for v in diem_anh(d.crop(bb)) if v)
    px = list(diem_anh(moi.crop(bb)))
    n = len(px)
    return {"bbox": bb, "chiem": diem / float(max(1, (bb[2] - bb[0]) * (bb[3] - bb[1]))), "den": sum(1 for p in px if luma(p) < 40),
            "toi": sum(1 for p in px if luma(p) < 90) / float(n), "vang": sum(1 for p in px if gan(p, (255, 212, 0), 60)),
            "trang": sum(1 for p in px if min(p) >= 235), "do": sum(1 for p in px if gan(p, (214, 28, 66), 60)),
            "xanh_than": sum(1 for p in px if gan(p, (10, 20, 70), 45)), "so_diem": diem}


def vung_an_toan(bb, W, H):
    return bb[0] >= 0.05 * W and bb[2] <= 0.95 * W and bb[1] >= 0.05 * H and bb[3] <= 0.80 * H


def co_pillow():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def can_may(can_ff=True):
    if not co_pillow():
        raise BoQua("thiếu Pillow (pip install pillow)")
    if can_ff and not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise BoQua("thiếu ffmpeg hoặc ffprobe trong PATH")


S = {}


# ---------------------------------------------------------------- L: phần cơ bản
@kiem("L1", "Cơ bản: chia dòng .srt (mỗi dòng không quá 30 ký tự, giữ nguyên chữ)")
def l1(td):
    can_may(False)
    ra = td / "l1.srt"
    rc, out, err = chay_py("phu_de.py", "srt", VD / "loi-mau.srt", "-o", ra, "--max-ky-tu", "30", han=120)
    can(rc == 0, "phu_de.py srt thoát %d: %s" % (rc, (err or out)[-300:]))
    txt = ra.read_text(encoding="utf-8")
    dong_chu = [d for d in txt.splitlines() if d.strip() and not d.strip().isdigit() and "-->" not in d]
    can(dong_chu and all(len(d) <= 30 for d in dong_chu), "có dòng dài hơn 30 ký tự: %s" % [d for d in dong_chu if len(d) > 30][:2])
    goc = (VD / "loi-mau.srt").read_text(encoding="utf-8").split()
    goc = [w for w in goc if not re.match(r"^[\d:,>\-]+$", w)]
    moi = [w for w in txt.split() if not re.match(r"^[\d:,>\-]+$", w)]
    can(goc == moi, "chữ bị mất hoặc đổi sau khi chia dòng")
    rc, out, err = chay_py("phu_de.py", "font", cwd=td, han=120)
    can(rc == 0 and (td / "font-thu.png").stat().st_size > 1000, "phu_de.py font không vẽ được font-thu.png")


@kiem("L2", "Cơ bản: in phụ đề một kiểu cơ bản vào video, giữ tiếng, giữ độ dài")
def l2(td):
    can_may()
    out = td / "co-ban.mp4"
    rc, o, e = chay_py("phu_de.py", "ghi", VIDEO, LOI_MAU, "-o", out, han=600)
    can(rc == 0 and out.is_file(), "phu_de.py ghi thoát %d: %s" % (rc, (e or o)[-300:]))
    w, h, d, au = ffprobe(out)
    gw, gh, gd, gau = ffprobe(VIDEO)
    can((w, h) == (gw, gh) and abs(d - gd) < 0.3 and au, "video ra sai khuôn: %s" % ((w, h, d, au),))
    S["goc_6.3"] = khung(VIDEO, T_GIUA, td / "goc-giua.png")
    m = do_chu(S["goc_6.3"], khung(out, T_GIUA, td / "co-ban-giua.png"))
    can(m and m["trang"] > 100 and vung_an_toan(m["bbox"], w, h), "không thấy chữ trắng trong vùng an toàn: %s" % (m,))


# ---------------------------------------------------------------- P1: 5 kiểu
@kiem("P1", "5 kiểu phụ đề in vào video thật: đúng khuôn, chữ trong vùng an toàn, mỗi kiểu một diện mạo riêng (đo trên khung hình trích ra)")
def p1(td):
    can_may()
    rc, out, err = chay_py("phu_de_mo_rong.py", "kieu", han=60)
    can(rc == 0 and all(k in out for k in THU_TU), "lệnh kieu không nêu đủ 5 kiểu")
    gw, gh, gd, gau = ffprobe(VIDEO)
    S.setdefault("goc_6.3", khung(VIDEO, T_GIUA, td / "goc-giua.png"))
    goc = S["goc_6.3"]
    anh, so = {}, {}
    thu_muc = td / "p1"
    thu_muc.mkdir()
    for k in THU_TU:
        o = thu_muc / (k + ".mp4")
        args = ["ghi", VIDEO, LOI_MAU, "--kieu", k, "--nhan-tep", VD / "tu-khoa-mau.txt", "--nhan-so", "-o", o]
        if k == "vien-den":
            args += ["--nhan", "khuyến mãi"]
        rc, out, err = chay_py("phu_de_mo_rong.py", *args, han=900)
        can(rc == 0 and o.is_file(), "kiểu %s: ghi thoát %d: %s" % (k, rc, (err or out)[-300:]))
        mm = re.search(r"4 phụ đề trong tệp, hiện thành (\d+) lượt vì (\d+) câu dài được chia", out)
        can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and mm and int(mm.group(2)) >= 1 and int(mm.group(1)) >= 4 + int(mm.group(2)), "kiểu %s: thiếu khối tóm tắt hoặc sai số phụ đề: %s" % (k, out[-400:]))
        can(("Đã in 4 phụ đề" in out) == (mm is None), "kiểu %s: số phụ đề trong tóm tắt tự mâu thuẫn" % k)
        can("chỗ khớp cụm từ khoá" in out and "Từ có chữ số (--nhan-so)" in out, "kiểu %s: dòng đếm từ khoá sai: %s" % (k, out[-500:]))
        if k == "vien-den":
            can("từ khoá 'khuyến mãi' không có trong lời" in out and "từ khoá 'giảm' không" not in out, "không báo từ khoá không khớp (hoặc báo nhầm)")
        w, h, d, au = ffprobe(o)
        can((w, h) == (gw, gh) and abs(d - gd) < 0.3 and au, "kiểu %s: video ra sai khuôn %s" % (k, (w, h, d, au)))
        im = khung(o, T_GIUA, thu_muc / ("giua-%s.png" % k))
        anh[k] = im
        m = do_chu(goc, im)
        can(m is not None and m["so_diem"] > 400, "kiểu %s: không thấy phụ đề trên khung hình giây %.1f" % (k, T_GIUA))
        can(vung_an_toan(m["bbox"], w, h), "kiểu %s: chữ ra ngoài vùng an toàn, vùng %s trên khung %dx%d" % (k, m["bbox"], w, h))
        so[k] = m
    m = so
    can(m["vien-den"]["den"] > 500 and m["vien-den"]["vang"] > 100 and m["vien-den"]["trang"] > 500 and m["vien-den"]["chiem"] < 0.65, "vien-den thiếu viền đen, chữ trắng hoặc từ khoá vàng: %s" % m["vien-den"])
    can(m["hop-den"]["chiem"] > 0.8 and m["hop-den"]["toi"] > 0.5 and m["hop-den"]["vang"] > 50, "hop-den thiếu hộp đen phủ vùng chữ hoặc từ khoá vàng: %s" % m["hop-den"])
    can(m["nen-mau"]["vang"] > 2000 and m["nen-mau"]["do"] > 300 and m["nen-mau"]["chiem"] > 0.6, "nen-mau thiếu dải nền vàng hoặc nhãn đỏ: %s" % m["nen-mau"])
    can(m["bong-mem"]["trang"] > 300 and m["bong-mem"]["chiem"] < 0.7 and m["bong-mem"]["vang"] > 30, "bong-mem sai: cần chữ trắng không hộp, từ khoá cam: %s" % m["bong-mem"])
    can(m["karaoke"]["xanh_than"] > 500 and m["karaoke"]["chiem"] < 0.65, "karaoke thiếu viền xanh than: %s" % m["karaoke"])
    # karaoke: càng về cuối phụ đề càng nhiều chữ vàng, vị trí chữ không đổi
    ko = thu_muc / "karaoke.mp4"
    g1, g2 = khung(VIDEO, T_SOM, td / "goc-som.png"), khung(VIDEO, T_MUON, td / "goc-muon.png")
    m1, m2 = do_chu(g1, khung(ko, T_SOM, thu_muc / "kara-som.png")), do_chu(g2, khung(ko, T_MUON, thu_muc / "kara-muon.png"))
    can(m1 and m2 and m2["vang"] > m1["vang"] * 1.15 + 50, "karaoke không chạy theo nhịp: vàng %s -> %s" % (m1 and m1["vang"], m2 and m2["vang"]))
    can(m1["bbox"][1] == m2["bbox"][1] and abs(m1["bbox"][0] - m2["bbox"][0]) < 12, "karaoke: chữ bị xê dịch giữa hai thời điểm")
    # khác nhau thật: từng cặp khung chênh nhau rõ rệt ở vùng chữ
    from PIL import ImageChops, ImageStat
    for i, a in enumerate(THU_TU):
        for b in THU_TU[i + 1:]:
            bb = (min(so[a]["bbox"][0], so[b]["bbox"][0]), min(so[a]["bbox"][1], so[b]["bbox"][1]), max(so[a]["bbox"][2], so[b]["bbox"][2]), max(so[a]["bbox"][3], so[b]["bbox"][3]))
            sai = ImageStat.Stat(ImageChops.difference(anh[a].crop(bb), anh[b].crop(bb)).convert("L")).mean[0]
            can(sai > 6, "hai kiểu %s và %s gần như giống nhau (độ chênh %.1f)" % (a, b, sai))
    S["p1_anh"] = anh


# ---------------------------------------------------------------- P2: nhấn từ khoá
@kiem("P2", "Nhấn từ khoá: gõ có dấu hay không dấu đều khớp, cụm nhiều từ, từ có chữ số; không nhấn thì không có màu; từ khoá không có trong lời bị báo")
def p2(td):
    can_may(False)
    import phu_de_mo_rong as PD
    tu = "Sản phẩm giảm đến 30 phần trăm, chỉ trong ba ngày.".split()
    trung = {}
    c = PD.danh_dau_tu(tu, ["giam"], False, trung)
    can([w for w, x in zip(tu, c) if x] == ["giảm"] and trung == {"giam": 1}, "không dấu 'giam' phải khớp 'giảm': %s %s" % (c, trung))
    c = PD.danh_dau_tu(tu, ["phan TRAM"], False, {})
    can([w for w, x in zip(tu, c) if x] == ["phần", "trăm,"], "cụm 'phan TRAM' phải khớp 2 từ liền nhau: %s" % c)
    c = PD.danh_dau_tu(tu, ["trăm phần"], False, {})
    can(not any(c), "cụm sai thứ tự không được khớp")
    c = PD.danh_dau_tu(tu, [], True, {})
    can([w for w, x in zip(tu, c) if x] == ["30"], "--nhan-so chỉ nhấn từ có chữ số: %s" % c)
    trung2 = {}
    c = PD.danh_dau_tu(tu, ["khuyến mãi"], False, trung2)
    can(not any(c) and trung2 == {}, "từ khoá không có trong lời bị nhấn nhầm")
    # trên ảnh phụ đề trong suốt: không nhấn thì không có màu vàng, có nhấn thì có
    from PIL import ImageFont
    gap = 0
    for k in THU_TU:
        font_p, _ = PD.tim_font_kieu(k)
        co, vt, gh = PD.thong_so(k, 540, None, 0.84, None)
        f = ImageFont.truetype(str(font_p), co)
        chu = "Sản phẩm giảm đến 30 phần\ntrăm, chỉ trong ba ngày."
        ds0 = PD.hinh_cho_cue(k, 540, 960, chu, [False] * 11, f, co, vt)
        co_nhan = PD.danh_dau_tu(chu.split(), ["giảm"], False, {})
        ds1 = PD.hinh_cho_cue(k, 540, 960, chu, co_nhan, f, co, vt)
        im0, im1 = ds0[-1][0], ds1[-1][0]
        mau_nhan = {"vien-den": (255, 212, 0), "hop-den": (255, 212, 0), "nen-mau": (214, 28, 66), "bong-mem": (255, 190, 40), "karaoke": (255, 140, 0)}[k]
        d0 = sum(1 for p in diem_anh(im0) if p[3] > 200 and gan(p, mau_nhan, 30))
        d1 = sum(1 for p in diem_anh(im1) if p[3] > 200 and gan(p, mau_nhan, 30))
        if k == "nen-mau":
            can(d1 > 150 and d0 == 0, "nen-mau: nhãn đỏ cho từ khoá sai (%d không nhấn, %d có nhấn)" % (d0, d1))
        elif k == "karaoke":
            can(d1 > 30, "karaoke: từ khoá đã đọc xong phải đổi sang cam (%d)" % d1)
        else:
            can(d0 == 0 and d1 > 30, "%s: màu nhấn sai (%d điểm khi không nhấn, %d khi nhấn)" % (k, d0, d1))
        gap += 1
    can(gap == 5, "không thử đủ 5 kiểu")


# ---------------------------------------------------------------- P3: soát chữ
@kiem("P3", "Soát chữ trước khi in: tệp lời sạch thì cho in và nêu số liệu cần đối chiếu; đọc được cả .json; chuẩn hoá dấu tổ hợp")
def p3(td):
    can_may()
    rc, out, err = chay_py("phu_de_mo_rong.py", "soat", LOI_MAU, "--video", VIDEO, "--kieu", "hop-den", "--ra-sach", td / "sach.srt", han=120)
    can(rc == 0, "tệp sạch mà soát thoát %d: %s" % (rc, (err or out)[-300:]))
    can("KẾT LUẬN: ĐƯỢC IN" in out and "Lỗi chặn in: 0" in out and "Cảnh báo (không chặn, nên xem): 0" in out, "khối tóm tắt sai: %s" % out[-400:])
    can("[H-SO]" in out and "30 phần trăm (phụ đề 2)" in out, "không nêu số 30 để đối chiếu: %s" % out[:300])
    # .json cùng nội dung
    cac = []
    for kh in re.split(r"\n\s*\n", LOI_MAU.read_text(encoding="utf-8").strip()):
        d = kh.splitlines()
        a, b = d[1].split("-->")

        def g(x):
            h, m, s = x.strip().replace(",", ".").split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
        cac.append({"bat_dau": g(a), "ket_thuc": g(b), "chu": " ".join(d[2:])})
    (td / "loi.json").write_text(json.dumps(cac, ensure_ascii=False), encoding="utf-8")
    rc, out, err = chay_py("phu_de_mo_rong.py", "soat", td / "loi.json", "--video", VIDEO, han=120)
    can(rc == 0 and "4 phụ đề đọc được" in out, ".json không đọc được: %s" % (err or out)[-200:])
    # chuẩn hoá: dấu tổ hợp rời và khoảng trắng thừa
    nfd = unicodedata.normalize("NFD", "Cửa hàng mở cửa từ tám giờ  sáng , hôm nay")
    (td / "nfd.srt").write_text("1\n00:00:01,000 --> 00:00:04,000\n%s\n\n" % nfd, encoding="utf-8")
    can(nfd != unicodedata.normalize("NFC", nfd), "dữ liệu thử không phải dạng tổ hợp")
    rc, out, err = chay_py("phu_de_mo_rong.py", "soat", td / "nfd.srt", "--ra-sach", td / "nfd-sach.srt", han=120)
    can(rc == 0 and "Đã tự chuẩn hoá (dấu tổ hợp, khoảng trắng thừa): 1 phụ đề" in out, "không báo chuẩn hoá: %s" % out[-400:])
    s = (td / "nfd-sach.srt").read_text(encoding="utf-8")
    can("Cửa hàng mở cửa từ tám giờ sáng, hôm nay" in s and unicodedata.normalize("NFC", s) == s, "bản sạch chưa chuẩn: %r" % s)


@kiem("P3E", "Soát chữ bắt lỗi: mốc sai, vỡ mã, ký tự font không vẽ được, phụ đề ngoài video; cảnh báo chồng, quá nhanh, lặp, mất dấu; lỗi thì CHẶN in")
def p3e(td):
    can_may()
    bao = td / "soat-loi.json"
    rc, out, err = chay_py("phu_de_mo_rong.py", "soat", VD / "loi-loi.srt", "--video", VIDEO, "--kieu", "vien-den", "--bao-cao", bao, han=120)
    can(rc == 1, "tệp lỗi mà soát thoát %d (cần 1)" % rc)
    j = json.loads(bao.read_text(encoding="utf-8"))
    ma = {v["ma"] for v in j["van_de"]}
    thieu = {"L-GIO", "L-MA", "L-FONT", "L-NGOAI", "W-CHONG", "W-NGAN", "W-NHANH", "W-LAP", "W-KHONG-DAU", "H-SO", "H-MA"} - ma
    can(not thieu, "soát không bắt được: %s (bắt được: %s)" % (sorted(thieu), sorted(ma)))
    stt_loi = {v["ma"]: v.get("stt") for v in j["van_de"]}
    can(stt_loi["L-GIO"] == 2 and stt_loi["L-MA"] == 7 and stt_loi["L-FONT"] == 8, "chỉ sai số thứ tự phụ đề lỗi: %s" % stt_loi)
    can("KẾT LUẬN: KHÔNG IN" in out, "thiếu kết luận KHÔNG IN")
    # ghi bị chặn: không tạo video
    o = td / "bi-chan.mp4"
    rc, out, err = chay_py("phu_de_mo_rong.py", "ghi", VIDEO, VD / "loi-loi.srt", "--kieu", "vien-den", "-o", o, han=300)
    can(rc == 1 and not o.exists() and "KHÔNG IN video" in out, "ghi không bị chặn khi còn lỗi (mã %d, tệp %s)" % (rc, o.exists()))
    # người dùng cố ý bỏ qua soát: vẫn chạy được, và máy nói rõ đã bỏ qua
    o2 = td / "bo-qua.mp4"
    rc, out, err = chay_py("phu_de_mo_rong.py", "ghi", VIDEO, VD / "loi-loi.srt", "--kieu", "hop-den", "--bo-qua-soat", "-o", o2, han=900)
    can(rc == 0 and o2.is_file() and "đã bỏ qua soát chữ theo yêu cầu" in out, "--bo-qua-soat không chạy đúng: %s" % (err or out)[-300:])
    # tệp lời không có dòng thời gian cũng bị báo (phu_de.py lặng lẽ bỏ qua)
    (td / "hong.srt").write_text("1\n00:00:01,000 --> 00:00:03,000\nCâu tốt\n\n2\nkhông có dòng thời gian\nchữ\n\n", encoding="utf-8")
    rc, out, err = chay_py("phu_de_mo_rong.py", "soat", td / "hong.srt", han=60)
    can(rc == 1 and "L-DOC" in out, "khối thiếu dòng thời gian không bị báo: %s" % out[:200])


# ---------------------------------------------------------------- P4: xem thử kiểu
@kiem("P4", "Xem thử 5 kiểu trên một khung hình của video: ảnh từng kiểu và tờ ghép, mỗi ảnh khác nhau")
def p4(td):
    can_may()
    ra = td / "xem"
    rc, out, err = chay_py("phu_de_mo_rong.py", "xem-kieu", VIDEO, LOI_MAU, "--ra", ra, "--nhan", "ưu đãi, giảm, quà tặng", han=300)
    can(rc == 0, "xem-kieu thoát %d: %s" % (rc, (err or out)[-300:]))
    from PIL import Image, ImageChops
    ims = {}
    for k in THU_TU:
        p = ra / ("kieu-%s.png" % k)
        can(p.is_file(), "thiếu ảnh %s" % p.name)
        im = Image.open(p).convert("RGB")
        can(im.size == (540, 960), "ảnh %s sai cỡ %s" % (k, im.size))
        ims[k] = im
    for i, a in enumerate(THU_TU):
        for b in THU_TU[i + 1:]:
            can(ImageChops.difference(ims[a], ims[b]).getbbox() is not None, "ảnh hai kiểu %s và %s giống hệt" % (a, b))
    to = Image.open(ra / "xem-kieu.png")
    can(to.size[0] == 5 * int(540 * 0.6) and to.size[1] > 500, "tờ ghép sai cỡ %s" % (to.size,))


@kiem("P4V", "Vùng an toàn trên ảnh vẽ: mọi kiểu, mọi phụ đề mẫu, cả câu rất dài, ở hai cỡ khung (540 và 1080 bề ngang)")
def p4v(td):
    can_may(False)
    import phu_de_mo_rong as PD
    from PIL import ImageFont
    cac = [c[2] for c in PD.doc_loi_day_du(LOI_MAU)[0]] + [c[2] for c in PD.doc_loi_day_du(VD / "loi-mau.srt")[0]]
    cac.append("Đây là một câu rất dài để thử việc chia dòng và giữ chữ trong vùng an toàn của màn hình dọc khi lời nói kéo dài hơn bình thường nhiều lắm")
    n = 0
    for W, H in ((540, 960), (1080, 1920)):
        for k in THU_TU:
            font_p, _ = PD.tim_font_kieu(k)
            co, vt, gh = PD.thong_so(k, W, None, 0.84, None)
            f = ImageFont.truetype(str(font_p), co)
            for chu in cac:
                for t0, t1, c in PD.chia_cue([(0, 3, PD.chuan_hoa(chu))], f, gh, 2):
                    can(len(c.split("\n")) <= 2, "%s: quá 2 dòng" % k)
                    ds = PD.hinh_cho_cue(k, W, H, c, [False] * len(c.split()), f, co, vt)
                    for im, _ in ds[:: max(1, len(ds) // 3)]:
                        bb = im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
                        can(bb is not None, "%s: không vẽ ra gì" % k)
                        can(vung_an_toan(bb, W, H), "%s %dx%d: chữ ra ngoài vùng an toàn %s với câu '%s'" % (k, W, H, bb, c[:30]))
                        n += 1
    can(n > 100, "ít phép đo quá (%d)" % n)


@kiem("P5", "Số liệu: H-SO nêu nguyên cụm số và đơn vị, mã như KP215 chỉ ở H-MA; chia dòng không ngắt giữa số và đơn vị; dòng đếm từ khoá đúng khi không có --nhan-so; tóm tắt nêu số phụ đề được chia")
def p5(td):
    can_may(False)
    loi = td / "so.srt"
    loi.write_text("1\n00:00:01,000 --> 00:00:05,000\nGiá chỉ 4 triệu 900 nghìn đồng cho bộ nặng 3,5 ký.\n\n"
                   "2\n00:00:05,500 --> 00:00:09,000\nGiảm 30 phần trăm, mã KP215, bán 1.500.000đ tại Hà Nội.\n\n", encoding="utf-8")
    bao = td / "so.json"
    rc, out, err = chay_py("phu_de_mo_rong.py", "soat", loi, "--kieu", "hop-den", "--bao-cao", bao, han=120)
    can(rc == 0, "soát thoát %d: %s" % (rc, (err or out)[-200:]))
    j = {v["ma"]: v["noi_dung"] for v in json.loads(bao.read_text(encoding="utf-8"))["van_de"]}
    so = j.get("H-SO", "")
    for mong in ("4 triệu 900 nghìn đồng (phụ đề 1)", "3,5 ký (phụ đề 1)", "30 phần trăm (phụ đề 2)", "1.500.000đ (phụ đề 2)"):
        can(mong in so, "H-SO thiếu '%s': %s" % (mong, so))
    can("KP215" not in so, "mã KP215 bị nêu ở H-SO: %s" % so)
    can("KP215" in j.get("H-MA", ""), "H-MA thiếu KP215: %s" % j)
    can("KP215" not in j.get("H-TEN", ""), "KP215 bị nêu lần hai ở H-TEN: %s" % j.get("H-TEN"))
    can("Hà" in j.get("H-TEN", ""), "H-TEN mất tên riêng thật")


@kiem("P5L", "Chia dòng không ngắt ngay sau số khi từ kế là đơn vị hoặc phần còn lại của số (quét nhiều bề ngang; phu_de.py thì có ngắt)")
def p5l(td):
    can_may(False)
    import phu_de_mo_rong as PD
    from PIL import ImageFont
    font_p, _ = PD.tim_font_kieu("hop-den")
    co, vt, gh_that = PD.thong_so("hop-den", 540, None, 0.84, None)
    f = ImageFont.truetype(str(font_p), co)
    cau = "Giá chỉ 4 triệu 900 nghìn đồng cho bộ nặng 3,5 ký, giảm 30 phần trăm trong 3 ngày, mua 2 bộ tặng thêm 1 500 000 đồng nhé."
    tu = cau.split()
    rong_nhat = max(f.getlength(x) for x in PD.gom_so_don_vi(tu))

    def sai_cho(cac):
        """Danh sách chỗ ngắt sai: (hết dòng/phụ đề là số, dòng sau bắt đầu bằng đơn vị hoặc số)."""
        dong = [d.split() for t0, t1, c in cac for d in c.split("\n")]
        out = []
        for x, y in zip(dong, dong[1:]):
            if x and y and PD._la_so(x[-1]) and (PD._la_dv(y[0].rstrip(",.")) or PD._la_so(y[0].rstrip(",."))):
                out.append((x[-1], y[0]))
            if x and y and x[-1].lower() in PD.DON_VI and PD._la_so(y[0].rstrip(",.")) and len(x) > 1 and PD._la_so(x[-2]):
                out.append((x[-2] + " " + x[-1], y[0]))
        return out
    co_ban_sai = mo_rong_sai = 0
    import phu_de as L
    can(rong_nhat <= gh_that, "khung thật (%d) hẹp hơn cụm số dài nhất (%d)" % (gh_that, rong_nhat))
    for gh in range(int(rong_nhat) + 1, int(rong_nhat) + 400, 5):
        cue_mo_rong = PD.chia_cue([(0, 12, cau)], f, gh, 2)
        cue_co_ban = L.chia_cau([(0, 12, cau)], lambda x: f.getlength(x), gh, 2)
        for t0, t1, c in cue_mo_rong:
            can(len(c.split("\n")) <= 2, "bề ngang %d: quá 2 dòng" % gh)
        can([w for t0, t1, c in cue_mo_rong for w in c.split()] == tu, "bề ngang %d: chữ bị mất hoặc đổi" % gh)
        mo_rong_sai += len(sai_cho(cue_mo_rong))
        co_ban_sai += len(sai_cho(cue_co_ban))
    can(co_ban_sai > 0, "dữ liệu thử không có chỗ nào phu_de.py ngắt sai, bài thử vô nghĩa")
    can(mo_rong_sai == 0, "phu_de_mo_rong.py vẫn ngắt giữa số và đơn vị %d lần (phu_de.py %d lần)" % (mo_rong_sai, co_ban_sai))


@kiem("P7", "Chỗ ngắt: không tách từ ghép, ưu tiên dấu câu và khoảng lặng, giữ đủ chữ, đúng bề ngang, 2 dòng và mốc giây")
def p7(td):
    import phu_de as L
    rong = len
    cau = [
        "chắc là bạn nào cũng có những cái công việc mà phải lặp đi lặp lại đúng không",
        "mà đơn giản skill chính là những cái việc mà bạn phải dặn đi dặn lại ai làm",
        "tuần nào bạn cũng phải làm báo cáo doanh số cho khách hàng của công ty mình",
        "Mình quay xong rồi, sau đó mở điện thoại kiểm tra âm thanh trước khi đăng bài.",
    ]
    for c in cau:
        tu = c.split()
        for gh in range(16, 41):
            cac = L.chia_cau([(2.0, 10.0, c)], rong, gh, 2)
            dong = [d for _, _, t in cac for d in t.split("\n")]
            can(" ".join(dong).split() == tu, "bề ngang %d: mất hoặc đổi chữ" % gh)
            can(all(len(t.split("\n")) <= 2 for _, _, t in cac), "bề ngang %d: quá 2 dòng" % gh)
            can(all(len(d) <= gh for d in dong), "bề ngang %d: dòng quá rộng %s" % (gh, dong))
            can(cac[0][0] == 2.0 and cac[-1][1] == 10.0 and all(x[1] == y[0] and x[1] > x[0] for x, y in zip(cac, cac[1:])), "bề ngang %d: mốc giây sai %s" % (gh, cac))
            if gh >= 22:
                i = 0
                for d in dong[:-1]:
                    i += len(d.split())
                    can(not L.tach_tu_ghep(tu, i), "bề ngang %d: tách từ ghép '%s | %s'" % (gh, tu[i - 1], tu[i]))
    can(L.tach_tu_ghep(cau[0].split(), cau[0].split().index("việc")), "danh sách từ ghép không nạp được")
    dong = L.chia_cau([(0, 8, cau[3])], rong, 24, 2)
    can(any(t.split("\n")[-1].endswith("rồi,") or "rồi,\n" in t for _, _, t in dong), "không ngắt ở dấu phẩy: %s" % dong)
    # khoảng lặng: cùng một câu không dấu, có quãng nghỉ ở giây 5 thì phụ đề đổi đúng ở đó
    cau_lang = "anh em mình đi chợ mua rau về nấu bữa cơm ngon cho cả nhà ăn cùng nhau"
    cac = L.chia_cau([(0.0, 10.0, cau_lang)], rong, 24, 2, [5.0])
    can(5.0 in [x[1] for x in cac], "không đổi phụ đề ở khoảng lặng: %s" % cac)
    muc = [-60.0] * 50 + [-15.0] * 100 + [-55.0] * 20 + [-15.0] * 100
    can([round(x, 1) for x in L.khoang_lang_tu_muc(muc, 0.02)] == [0.5, 3.2], "dò khoảng lặng sai: %s" % L.khoang_lang_tu_muc(muc, 0.02))


@kiem("P6", "Đường dẫn và thư mục ra: ghi không có -o ra thư mục phu-de-ket-qua riêng (không phải thư mục clip nguồn), video gốc nguyên vẹn; 'Bước tiếp theo' dùng đường dẫn đầy đủ; xem-kieu nói rõ không bắt buộc")
def p6(td):
    can_may()
    nguon = td / "nguon"
    lam = td / "lam-viec"
    nguon.mkdir()
    lam.mkdir()
    shutil.copy(VIDEO, nguon / "clip.mp4")
    shutil.copy(LOI_MAU, nguon / "clip.srt")
    truoc = (nguon / "clip.mp4").read_bytes()

    def chay_tai(cwd, *args, han=900):
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        p = subprocess.run([sys.executable, "-B", str(SC / "phu_de_mo_rong.py")] + [str(x) for x in args], stdin=subprocess.DEVNULL, capture_output=True, timeout=han, env=env, cwd=str(cwd))
        return p.returncode, p.stdout.decode("utf-8", errors="replace"), p.stderr.decode("utf-8", errors="replace")
    rc, out, err = chay_tai(nguon, "soat", "clip.srt", "--video", "clip.mp4", "--kieu", "hop-den", han=120)
    can(rc == 0 and ('"%s"' % (nguon / "clip.mp4").resolve() in out or str((nguon / "clip.mp4").resolve()) in out), "Bước tiếp theo của soat không có đường dẫn đầy đủ của video: %s" % out[-500:])
    can("Bước tiếp theo" in out and "xem-kieu" in out and "phu-de-ket-qua" in out, "soat thiếu bước tiếp theo hoặc thư mục kết quả: %s" % out[-500:])
    rc, out, err = chay_tai(nguon, "xem-kieu", "clip.mp4", "clip.srt", "--ra", td / "xk", han=300)
    can(rc == 0 and "KHÔNG bắt buộc" in out and str((nguon / "clip.srt").resolve()) in out, "xem-kieu không nói rõ là không bắt buộc hoặc thiếu đường dẫn đầy đủ: %s" % out[-500:])
    can("TEN-KIEU-DA-CHON" not in out, "xem-kieu còn bắt chọn lại bằng chỗ giữ chỗ cũ")
    rc, out, err = chay_tai(nguon, "ghi", "clip.mp4", "clip.srt", "--kieu", "hop-den", "--nhan", "giảm")
    can(rc == 0, "ghi không -o thoát %d: %s" % (rc, (err or out)[-300:]))
    mac_dinh = nguon / "phu-de-ket-qua" / "clip-phu-de-hop-den.mp4"
    can(mac_dinh.is_file(), "video ra không nằm ở %s; thư mục nguồn có: %s" % (mac_dinh, sorted(x.name for x in nguon.iterdir())))
    can(sorted(x.name for x in nguon.iterdir()) == ["clip.mp4", "clip.srt", "phu-de-ket-qua"], "ghi thả tệp lạ vào thư mục clip nguồn: %s" % sorted(x.name for x in nguon.iterdir()))
    can((nguon / "clip.mp4").read_bytes() == truoc, "video gốc bị đổi")
    can("1 chỗ khớp cụm từ khoá, 1 từ được nhấn màu" in out and "chữ số" not in out and "Không nhấn từ nào" not in out, "dòng đếm từ khoá sai khi không có --nhan-so: %s" % out[-600:])
    rc, out, err = chay_tai(lam, "ghi", nguon / "clip.mp4", nguon / "clip.srt", "--kieu", "vien-den")
    can(rc == 0 and (lam / "phu-de-ket-qua" / "clip-phu-de-vien-den.mp4").is_file(), "ghi từ thư mục khác không ra phu-de-ket-qua của thư mục đó: %s" % sorted(x.name for x in lam.iterdir()))
    can("Không nhấn từ nào" in out, "không nói rõ là không nhấn từ nào: %s" % out[-400:])
    can(sorted(x.name for x in nguon.iterdir()) == ["clip.mp4", "clip.srt", "phu-de-ket-qua"], "thư mục clip nguồn bị thêm tệp")
    # còn lỗi chặn: dặn sửa chính tệp lời, rồi soát và ghi lại
    rc, out, err = chay_tai(lam, "ghi", nguon / "clip.mp4", VD / "loi-loi.srt", "--kieu", "hop-den")
    can(rc == 1 and "KHÔNG IN" in out and "Sửa CHÍNH tệp lời" in out and str((VD / "loi-loi.srt").resolve()) in out and "chạy lại soát, rồi chạy lại ghi" in out, "lời dặn sửa tệp lời chưa rõ: %s" % out[-500:])


@kiem("H1", "Chạy xong không để lại __pycache__ trong thư mục skill")
def h1(td):
    rac = [str(p) for p in GOC.rglob("__pycache__")] + [str(p) for p in GOC.rglob("*.pyc")]
    can(not rac, "còn rác bytecode: %s" % rac[:3])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None)
    ap.add_argument("--giu", action="store_true")
    a = ap.parse_args()
    td = Path(tempfile.mkdtemp(prefix="kiem-phu-de-"))
    print("auto-subtitles: bộ kiểm trên %s (%s)." % (HE, platform.machine()), flush=True)
    dem = {"ĐẠT": 0, "CHƯA ĐẠT": 0, "BỎ QUA": 0}
    chi_tiet = []
    for ma, ten, f in KET_QUA:
        t0 = time.time()
        try:
            f(td)
            kq, ly = "ĐẠT", ""
        except BoQua as e:
            kq, ly = "BỎ QUA", str(e)
        except Hong as e:
            kq, ly = "CHƯA ĐẠT", str(e)
        except Exception as e:  # noqa: BLE001
            kq, ly = "CHƯA ĐẠT", "lỗi bất ngờ %s: %s" % (type(e).__name__, e)
        dem[kq] += 1
        nhan = {"ĐẠT": "ĐẠT      ", "CHƯA ĐẠT": "CHƯA ĐẠT ", "BỎ QUA": "BỎ QUA   "}[kq]
        print("%s %s %s%s  (%.0f giây)" % (nhan, ma, ten, (": " + ly) if ly else "", time.time() - t0), flush=True)
        chi_tiet.append({"ma": ma, "ten": ten, "ket_qua": kq, "ly_do": ly, "he_dieu_hanh": HE})
    if a.giu:
        print("Giữ thư mục tạm:", td)
    else:
        shutil.rmtree(td, ignore_errors=True)
    print("KẾT QUẢ: %d ĐẠT, %d CHƯA ĐẠT, %d BỎ QUA" % (dem["ĐẠT"], dem["CHƯA ĐẠT"], dem["BỎ QUA"]))
    if a.json:
        Path(a.json).write_text(json.dumps(chi_tiet, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if dem["CHƯA ĐẠT"] else 0


if __name__ == "__main__":
    sys.exit(main())
