#!/usr/bin/env python3
"""Thêm phụ đề tiếng Việt cho video: chia dòng đúng nhịp, in thẳng vào hình, hoặc xuất .srt.

Chạy được trên Mac và Windows. Cần: Python 3.10+, ffmpeg + ffprobe trong PATH, Pillow (chỉ lệnh ghi và font).
Không cần ffmpeg có bộ lọc drawtext/subtitles: chữ được vẽ bằng Pillow thành ảnh PNG rồi chồng lên.

    python3 phu_de.py srt  loi.srt -o loi-chia.srt [--max-ky-tu 30] [--max-dong 2]
    python3 phu_de.py ghi  video.mp4 loi.srt [-o video-phu-de.mp4] [--font f.ttf] [--co 0.056] [--vi-tri 0.70]
    python3 phu_de.py font [--font f.ttf] [--tai-font]      kiểm font có đủ dấu tiếng Việt, vẽ font-thu.png

Đầu vào lời: file .srt hoặc .json (danh sách {"bat_dau": giây, "ket_thuc": giây, "chu": "..."}).
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import tempfile
import unicodedata
import urllib.request
import wave
from array import array
from itertools import combinations
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")

CHU_THU = "ẩượựẫỗằơữịếồĐăâêôưđáàảãạỜỞẶỄ"
THU_MUC_FONT = Path.home() / ".minhdigital-fonts"
FONT_TAI = ("https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Bold.ttf",
            "BeVietnamPro-Bold.ttf")
FONT_UNG_VIEN = [
    # Windows
    r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arial.ttf",
    # Mac
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    # Linux
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


# ---------- đọc / ghi lời ----------
def _giay(m):
    h, mi, s = m.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(mi) * 60 + float(s)


def _srt_giay(x):
    x = max(0.0, x)
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def doc_loi(duong):
    p = Path(duong)
    if not p.is_file():
        sys.exit("Không thấy file lời: %s" % p)
    txt = p.read_text(encoding="utf-8-sig")
    ra = []
    if p.suffix.lower() == ".json":
        for o in json.loads(txt):
            ra.append((float(o["bat_dau"]), float(o["ket_thuc"]), str(o["chu"]).strip()))
    else:
        for kh in re.split(r"\n\s*\n", txt.replace("\r\n", "\n").strip()):
            d = kh.strip().splitlines()
            if len(d) >= 2:
                i = 1 if "-->" in d[1] else (0 if "-->" in d[0] else None)
                if i is None:
                    continue
                a, b = d[i].split("-->")
                ra.append((_giay(a), _giay(b.split()[0]), " ".join(x.strip() for x in d[i + 1:])))
    return [x for x in ra if x[2] and x[1] > x[0]]


def ghi_srt(cac, duong):
    Path(duong).write_text("".join("%d\n%s --> %s\n%s\n\n" % (i, _srt_giay(a), _srt_giay(b), t)
                                   for i, (a, b, t) in enumerate(cac, 1)), encoding="utf-8")


# ---------- chia dòng ----------
def chia_dong(tu, do_rong, gioi_han):
    """Chia danh sách từ thành các dòng không vượt giới hạn (tham lam)."""
    dong, hien = [], []
    for w in tu:
        thu = hien + [w]
        if hien and do_rong(" ".join(thu)) > gioi_han:
            dong.append(hien)
            hien = [w]
        else:
            hien = thu
    if hien:
        dong.append(hien)
    return dong


# ---------- chọn chỗ ngắt ----------
# Mức phạt khi ngắt ở một ranh giới từ (số càng lớn càng tránh). Giữ đúng thứ tự:
# tách từ ghép (1400) > thêm một phụ đề (1000, cộng 600 nếu nó chỉ hiện dưới 0,8 giây) > thêm một dòng (100) > các điểm thưởng.
PHAT_PHU_DE, PHAT_DONG, PHAT_TU_GHEP, PHAT_LO_LUNG = 1000, 100, 1400, 60
THUONG_DAU_CAU, THUONG_LIEN_TU = 50, 15
THUONG_LANG_DONG, THUONG_LANG_PHU_DE = 25, 150   # khoảng lặng quan trọng nhất ở chỗ đổi phụ đề
DAU_CAU = ",.!?;:…"
# từ không nên đứng cuối dòng (còn dang dở)
TU_LO_LUNG = frozenset("cái con chiếc những các một mỗi mọi rất hơi đang sẽ đã vẫn cũng chỉ bị được là và thì mà của cho với ở để vì "
                       "nếu nhưng hay hoặc khi do tại bởi như hơn về từ đến trong ngoài trên dưới phải từng bằng".split())
# từ không nên mở đầu dòng (dính vào chữ đứng trước)
TU_BAM_DUOI = frozenset("được đấy đó này kia nhé nhỉ ạ nha".split())
# từ nên mở đầu dòng mới
LIEN_TU = frozenset("mà thì nhưng và để vì nên nếu còn hoặc rồi khi".split())


def _chuan_tu(w):
    return unicodedata.normalize("NFC", w).lower().strip(DAU_CAU + "\"'()[]“”‘’-–—")


def _nap_tu_ghep():
    try:
        dong = (Path(__file__).resolve().parent / "tu-ghep.txt").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return frozenset()
    return frozenset(tuple(_chuan_tu(w) for w in d.split()) for d in dong if d.strip() and not d.startswith("#"))


TU_GHEP = _nap_tu_ghep()


def tach_tu_ghep(tu, i):
    """Ngắt giữa tu[i-1] và tu[i] có cắt đôi một từ ghép hay cụm cố định không."""
    if tu[i - 1].rstrip("\"')”’")[-1:] in tuple(DAU_CAU):
        return False
    t = [_chuan_tu(w) for w in tu]
    for n in range(2, 5):
        for k in range(max(0, i - n + 1), min(i, len(t) - n + 1)):
            if tuple(t[k:k + n]) in TU_GHEP:
                return True
    # kiểu "dặn đi dặn lại", "chạy tới chạy lui": A đi|tới A lại|lui
    for k in range(max(0, i - 3), min(i, len(t) - 3)):
        if t[k] == t[k + 2] and (t[k + 1], t[k + 3]) in (("đi", "lại"), ("tới", "lui"), ("qua", "lại")):
            return True
    return False


def _phat_ngat(tu, i):
    """Mức phạt (âm là được thưởng) khi ngắt trước tu[i]."""
    truoc = tu[i - 1]
    if truoc.rstrip("\"')”’")[-1:] in tuple(DAU_CAU):
        diem = -THUONG_DAU_CAU
    elif tach_tu_ghep(tu, i):
        return PHAT_TU_GHEP
    elif _chuan_tu(truoc) in TU_LO_LUNG or _chuan_tu(tu[i]) in TU_BAM_DUOI:
        diem = PHAT_LO_LUNG
    else:
        diem = -THUONG_LIEN_TU if _chuan_tu(tu[i]) in LIEN_TU else 0
    return diem


def _vi_tri_lang(tu, a, b, nghi):
    """Lời chỉ có mốc theo câu: ước mốc mỗi ranh giới từ theo số ký tự, rồi gán từng khoảng lặng (giây) cho ranh giới gần nó.
    Trả {chỉ số ranh giới: giây của khoảng lặng}."""
    dai = [len(w) + 1 for w in tu]
    tong = sum(dai)
    moc, dem = {}, 0
    for i in range(1, len(tu)):
        dem += dai[i - 1]
        moc[i] = a + (b - a) * dem / tong
    ra = {}
    for p in nghi or ():
        if not a + 0.5 < p < b - 0.5:   # quãng lặng sát đầu, cuối câu không nói gì về chỗ ngắt bên trong
            continue
        gan = [i for i in moc if abs(moc[i] - p) <= 0.45]
        if gan:
            # ước mốc lệch một hai từ là thường: trong tầm sai số, nhận ranh giới không cắt từ ghép rồi mới tới ranh giới gần nhất
            ra[min(gan, key=lambda i: (tach_tu_ghep(tu, i), _chuan_tu(tu[i - 1]) in TU_LO_LUNG, abs(moc[i] - p)))] = p
    return ra


def ngat_cau(tu, do_rong, gioi_han, max_dong, a, b, nghi=()):
    """Chia một câu (danh sách từ) thành các phụ đề; mỗi phụ đề tối đa max_dong dòng, mỗi dòng rộng không quá gioi_han
    (trừ khi một từ đã rộng hơn). Trả [(t0, t1, [dòng, ...])]."""
    n = len(tu)
    if not n:
        return []
    if do_rong(" ".join(tu)) <= gioi_han:
        return [(a, b, [" ".join(tu)])]
    lang = _vi_tri_lang(tu, a, b, nghi)
    phat = [0] + [_phat_ngat(tu, i) for i in range(1, n)] + [0]
    rong = {}
    for i in range(n):
        for j in range(i + 1, n + 1):
            w = do_rong(" ".join(tu[i:j]))
            if w > gioi_han and j > i + 1:
                break
            rong[i, j] = w
    tong_chu = sum(len(w) for w in tu)

    def mot_phu_de(i, j):
        """Cách chia tu[i:j] thành 1..max_dong dòng rẻ nhất: (điểm, [dòng]) hoặc None."""
        ra = None
        for k in range(1, min(max_dong, j - i) + 1):
            for cat in combinations(range(i + 1, j), k - 1):
                ds = list(zip((i, *cat), (*cat, j)))
                if any(x not in rong for x in ds):
                    continue
                rr = [rong[x] for x in ds]
                d = PHAT_DONG * k + sum(phat[y] - (THUONG_LANG_DONG if y in lang else 0) for y in cat)
                d += sum(50 for x, y in ds if y - x == 1 and j - i > 2)   # dòng một từ lẻ loi
                if k > 1:
                    d += 250 * ((max(rr) - min(rr)) / gioi_han) ** 2
                if ra is None or d < ra[0]:
                    ra = (d, [" ".join(tu[x:y]) for x, y in ds])
            if ra is not None and k >= 2:
                break   # thêm dòng nữa chỉ tốn hơn, trừ khi chưa có cách nào vừa khung
        return ra

    tot = {0: (0.0, [])}
    for j in range(1, n + 1):
        for i in range(j):
            if i not in tot:
                continue
            trang = mot_phu_de(i, j)
            if trang is None:
                continue
            phan = sum(len(w) for w in tu[i:j]) / tong_chu
            d = tot[i][0] + PHAT_PHU_DE + trang[0] + 600 * phan ** 2
            if (b - a) * phan < 0.8:
                d += 600
            if j < n:
                d += 1.5 * phat[j] - (THUONG_LANG_PHU_DE if j in lang else 0)
            if j not in tot or d < tot[j][0]:
                tot[j] = (d, tot[i][1] + [(i, j, trang[1])])
    trang = tot[n][1]
    # mốc chuyển phụ đề: chia theo số chữ; đúng chỗ có khoảng lặng thì đổi ngay ở khoảng lặng
    moc, dem = [a], 0
    for i, j, _ in trang[:-1]:
        dem += sum(len(w) for w in tu[i:j])
        moc.append(a + (b - a) * dem / tong_chu)
    moc.append(b)
    for k, (_, j, _) in enumerate(trang[:-1], 1):
        if j in lang and lang[j] - moc[k - 1] >= 0.8 and moc[k + 1] - lang[j] >= 0.8:
            moc[k] = lang[j]
    return [(moc[k], moc[k + 1], dong) for k, (_, _, dong) in enumerate(trang)]


def chia_cau(cac, do_rong, gioi_han, max_dong, nghi=()):
    """Mỗi câu thành một hay nhiều phụ đề, mỗi phụ đề tối đa max_dong dòng; chia thời gian theo số chữ."""
    return [(t0, t1, "\n".join(dong)) for a, b, t in cac
            for t0, t1, dong in ngat_cau(t.split(), do_rong, gioi_han, max_dong, a, b, nghi)]


# ---------- khoảng lặng ----------
def khoang_lang_tu_muc(muc, buoc):
    """muc: độ lớn (dB) từng cửa sổ dài `buoc` giây. Trả giây giữa mỗi quãng lặng từ 0,16 giây trở lên.
    Ngưỡng tính theo chính bản thu (giữa nền ồn và mức giọng nói) để quay ngoài trời vẫn bắt được."""
    if len(muc) < 10:
        return []
    s = sorted(muc)
    nen, noi = s[len(s) // 20], s[len(s) * 9 // 10]
    if noi - nen < 10:   # không tách được giọng với nền
        return []
    nguong = nen + 0.35 * (noi - nen)
    ra, dau = [], None
    for i, x in enumerate(list(muc) + [noi]):
        if x < nguong:
            dau = i if dau is None else dau
        elif dau is not None:
            if (i - dau) * buoc >= 0.16:
                ra.append((dau + i) * buoc / 2)
            dau = None
    return ra


def tim_khoang_lang(video):
    """Một ffmpeg đổi tiếng ra wav tạm rồi đo. Không có tiếng hoặc lỗi thì trả [] (vẫn ngắt theo chữ)."""
    try:
        with tempfile.TemporaryDirectory(prefix="phu-de-tieng-") as td:
            wav = Path(td) / "a.wav"
            subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "8000",
                            "-c:a", "pcm_s16le", "-y", str(wav)], capture_output=True, timeout=900, check=True)
            with wave.open(str(wav), "rb") as w:
                du_lieu = array("h", w.readframes(w.getnframes()))
        if sys.byteorder == "big":
            du_lieu.byteswap()
        muc = [10 * math.log10(sum(x * x for x in du_lieu[i:i + 160]) / 160 / 32768.0 ** 2 + 1e-12)
               for i in range(0, len(du_lieu) - 159, 160)]
        return khoang_lang_tu_muc(muc, 0.02)
    except (OSError, subprocess.SubprocessError, wave.Error):
        return []


# ---------- font ----------
def _anh_thieu(font):
    from PIL import Image, ImageDraw
    def hinh(ch):
        im = Image.new("L", (80, 80), 0)
        ImageDraw.Draw(im).text((5, 5), ch, font=font, fill=255)
        return im.tobytes()
    trong = hinh("\uFFFE")
    return [c for c in CHU_THU if hinh(c) == trong or not any(hinh(c))]


def font_du_dau(duong):
    from PIL import ImageFont
    try:
        return not _anh_thieu(ImageFont.truetype(str(duong), 48))
    except OSError:
        return False


def tim_font(font=None):
    ds = ([font] if font else []) + [str(THU_MUC_FONT / FONT_TAI[1])] + FONT_UNG_VIEN
    for p in ds:
        if p and Path(p).is_file() and font_du_dau(p):
            return str(p)
    sys.exit("Không tìm thấy font đủ dấu tiếng Việt.\n"
             "Cách 1: chạy `phu_de.py font --tai-font` để tải Be Vietnam Pro (font miễn phí, giấy phép OFL).\n"
             "Cách 2: truyền --font đường-dẫn-tới-file.ttf (font có dấu tiếng Việt).")


def tai_font():
    THU_MUC_FONT.mkdir(parents=True, exist_ok=True)
    dich = THU_MUC_FONT / FONT_TAI[1]
    print("Tải", FONT_TAI[0])
    with urllib.request.urlopen(FONT_TAI[0], timeout=60) as r:
        du_lieu = r.read()
    if len(du_lieu) < 10000:
        sys.exit("Tải font lỗi (file quá nhỏ).")
    dich.write_bytes(du_lieu)
    print("Đã lưu:", dich, "(Be Vietnam Pro, giấy phép SIL OFL 1.1)")


# ---------- ffmpeg ----------
def ffmpeg(args, cwd=None, han=3600):
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=han, cwd=cwd)
    except FileNotFoundError:
        sys.exit("Không tìm thấy ffmpeg. Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh.")
    if r.returncode:
        sys.exit("ffmpeg lỗi:\n" + "\n".join(r.stderr.strip().splitlines()[-8:]))


def do_video(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:stream_side_data=rotation:format=duration",
                        "-of", "json", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        j = json.loads(r.stdout)
        s = j["streams"][0]
        w, h = int(s["width"]), int(s["height"])
        for sd in s.get("side_data_list", []):
            if "rotation" in sd and abs(int(float(sd["rotation"]))) % 180 == 90:
                w, h = h, w
        return w, h, float(j["format"]["duration"])
    except (KeyError, IndexError, ValueError):
        sys.exit("Không đọc được thông tin video: %s" % f)


# ---------- lệnh ----------
def lenh_srt(a):
    cac = doc_loi(a.vao)
    ra = chia_cau(cac, len, a.max_ky_tu, a.max_dong)
    out = a.o or str(Path(a.vao).with_name(Path(a.vao).stem + "-chia.srt"))
    ghi_srt(ra, out)
    print("Xong: %d câu -> %d phụ đề. File: %s" % (len(cac), len(ra), out))


def lenh_ghi(a):
    from PIL import Image, ImageDraw, ImageFont
    video = Path(a.video)
    if not video.is_file():
        sys.exit("Không thấy video: %s" % video)
    W, H, dai = do_video(video)
    font_f = tim_font(a.font)
    co = max(12, int(W * a.co))
    f = ImageFont.truetype(font_f, co)
    do_rong = lambda s: f.getlength(s)
    gioi_han = W * a.rong
    cac = chia_cau(doc_loi(a.loi), do_rong, gioi_han, a.max_dong, tim_khoang_lang(video))
    if not cac:
        sys.exit("Không có câu nào để in.")
    out = Path(a.o) if a.o else video.with_name(video.stem + "-phu-de.mp4")
    if out.resolve() == video.resolve():
        sys.exit("File ra trùng file gốc, dừng.")
    dong_cao = int(co * 1.25)
    vien = max(2, co // 14)
    with tempfile.TemporaryDirectory(prefix="phu-de-") as td:
        td = Path(td)
        trong = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        trong.save(td / "vang.png")
        ds = []
        t_hien = 0.0
        for i, (t0, t1, chu) in enumerate(cac):
            dong = chu.split("\n")
            im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dr = ImageDraw.Draw(im)
            tong_cao = dong_cao * len(dong)
            y = int(H * a.vi_tri - tong_cao / 2)
            y = max(int(H * 0.05), min(y, int(H * 0.80) - tong_cao))   # giữ trong vùng an toàn
            for k, d in enumerate(dong):
                x = (W - f.getlength(d)) / 2
                dr.text((x, y + k * dong_cao), d, font=f, fill=(255, 255, 255, 255),
                        stroke_width=vien, stroke_fill=(0, 0, 0, 255))
            im.save(td / ("c%04d.png" % i))
            t0 = max(t0, t_hien)
            if t0 > t_hien + 0.001:
                ds.append(("vang.png", t0 - t_hien))
            t1 = min(max(t1, t0 + 0.2), dai)
            if t1 > t0:
                ds.append(("c%04d.png" % i, t1 - t0))
                t_hien = t1
        if dai > t_hien:
            ds.append(("vang.png", dai - t_hien))
        if not ds:
            sys.exit("Mốc thời gian lời nằm ngoài video.")
        with open(td / "ds.txt", "w", encoding="utf-8", newline="\n") as o:
            for ten, d in ds:
                o.write("file '%s'\nduration %.3f\n" % (ten, d))
            o.write("file '%s'\n" % ds[-1][0])
        # bước 1: một ffmpeg dựng lớp phụ đề trong suốt; bước 2: một ffmpeg chồng lên video (tuần tự, không nối ống)
        ffmpeg(["-f", "concat", "-safe", "0", "-i", "ds.txt", "-vf", "fps=15,format=argb",
                "-c:v", "qtrle", "-y", "lop.mov"], cwd=str(td))
        ffmpeg(["-i", str(video), "-i", str(td / "lop.mov"), "-filter_complex",
                "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]", "-map", "[v]", "-map", "0:a?",
                "-t", "%.3f" % dai, "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "copy",
                "-movflags", "+faststart", "-y", str(out)])
    print("Xong: %s (%d phụ đề, font %s)" % (out, len(cac), Path(font_f).name))


def lenh_font(a):
    from PIL import Image, ImageDraw, ImageFont
    if a.tai_font:
        tai_font()
    font_f = tim_font(a.font)
    f = ImageFont.truetype(font_f, 72)
    im = Image.new("RGB", (1400, 260), (30, 30, 30))
    dr = ImageDraw.Draw(im)
    dr.text((20, 20), "ƯỜỞẶ ỒỔỖỘ Ằ Ẳ Ẵ Đ đ ơ ư", font=f, fill=(255, 255, 255))
    dr.text((20, 140), "Xin chào, đây là phụ đề", font=f, fill=(255, 214, 0))
    im.save("font-thu.png")
    print("Font dùng được:", font_f, "\nĐã vẽ font-thu.png: mở ra xem có ô vuông hay mất dấu không.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="lenh", required=True)
    s = sp.add_parser("srt")
    s.add_argument("vao")
    s.add_argument("-o")
    s.add_argument("--max-ky-tu", type=int, default=30)
    s.add_argument("--max-dong", type=int, default=2)
    g = sp.add_parser("ghi")
    g.add_argument("video")
    g.add_argument("loi")
    g.add_argument("-o")
    g.add_argument("--font")
    g.add_argument("--co", type=float, default=0.056, help="cỡ chữ theo chiều ngang khung (mặc định 0,056)")
    g.add_argument("--rong", type=float, default=0.84, help="bề ngang tối đa của dòng chữ (mặc định 0,84)")
    g.add_argument("--vi-tri", type=float, default=0.70, help="tâm chữ theo chiều dọc, 0,70 = 70 phần trăm từ trên xuống")
    g.add_argument("--max-dong", type=int, default=2)
    t = sp.add_parser("font")
    t.add_argument("--font")
    t.add_argument("--tai-font", action="store_true")
    a = ap.parse_args()
    {"srt": lenh_srt, "ghi": lenh_ghi, "font": lenh_font}[a.lenh](a)


if __name__ == "__main__":
    main()
