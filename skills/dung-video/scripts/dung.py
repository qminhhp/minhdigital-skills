#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Máy dựng video ngắn mini: ghép nhiều clip thành video dọc 9:16, có chữ lên hình, phụ đề, nhạc nền.

Cần: ffmpeg + ffprobe (có trong PATH), Python 3.10+, `pip install pillow`.
Không cần ffmpeg có drawtext/libass: chữ và phụ đề được vẽ bằng Pillow thành ảnh PNG rồi chồng lên.

    python3 dung.py phieu.json            # dựng cả video
    python3 dung.py phieu.json --canh 3   # chỉ dựng lại cảnh số 3 (đếm từ 1) rồi ghép lại

Hai điểm cần biết: (1) không ghi __pycache__; (2) chữ phụ tự đẩy xuống khi chữ chính cao 2 dòng chạm chữ phụ (hàm bo_tri_chu).
Phiếu mà hai chữ vốn không chạm nhau thì vị trí chữ giữ nguyên (chữ chính ở 20%, chữ phụ ở 30% chiều cao).

Phiếu (JSON):
{
  "ra": "ket-qua/video.mp4",
  "khung": [1080, 1920], "fps": 30,
  "font": "/duong/dan/font-co-du-dau-tieng-viet.ttf",     # bỏ trống = tự tìm font hệ thống
  "kieu_nen": "mo",                  # "mo" = clip nằm giữa, nền là chính clip làm mờ (mặc định, không cắt mất hình)
                                     # "cat" = cắt đầy khung (chỉ dùng khi clip đã quay dọc)
  "chinh_mau": {"sang": 0.0, "tuong_phan": 1.0, "dam_mau": 1.0},     # tuỳ chọn, bộ lọc eq của ffmpeg
  "nhac": {"file": "nhac.mp3", "am_luong": 0.15},                    # tuỳ chọn
  "phu_de": "loi.srt",                                               # tuỳ chọn, phụ đề đốt thẳng vào hình
  "canh": [
    {"file": "clip1.mp4", "tu": 0, "den": 5, "xoay": "khong",       # xoay: khong | trai | phai | 180
     "chu_chinh": "CHÂN GỖ SỒI", "chu_phu": "Bảo hành 5 năm",       # tuỳ chọn, chữ phải khớp ĐÚNG hình của cảnh
     "giu_tieng": true}                                             # false = bỏ tiếng gốc của clip
  ]
}
"""
import json
import os
import re
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import tempfile

from PIL import Image, ImageDraw, ImageFont

FONT_UNG_VIEN = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",            # macOS
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",                                 # Windows
    "C:/Windows/Fonts/segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",         # Linux
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
]
THU = "ƯỜỞẶỄ"   # chữ thử: font thiếu dấu tiếng Việt thì vẽ ra ô vuông mà KHÔNG báo lỗi


def chay(lenh):
    r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit("LOI ffmpeg:\n" + " ".join(lenh) + "\n" + r.stderr[-1500:])
    return r.stdout


def co_tieng(f):
    o = chay(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f])
    return bool(o.strip())


def do_dai(f):
    return float(chay(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).strip())


def tim_font(font):
    ds = ([font] if font else []) + FONT_UNG_VIEN
    for p in ds:
        if p and os.path.exists(p):
            return p
    sys.exit("Không tìm thấy font. Tải Be Vietnam Pro (Google Fonts) rồi ghi đường dẫn vào phiếu: \"font\": \"...\"")


def ve_chu_png(chu, font, rong_toi_da, co, ra, mau=(255, 255, 255), vien=(0, 0, 0), do_vien=None):
    """Vẽ chữ (tự xuống dòng) ra PNG trong suốt, có viền cho dễ đọc trên mọi nền."""
    f = ImageFont.truetype(font, co)
    do_vien = do_vien or max(2, co // 14)
    tu = chu.split()
    dong, cur = [], ""
    for t in tu:
        thu = (cur + " " + t).strip()
        if f.getlength(thu) <= rong_toi_da or not cur:
            cur = thu
        else:
            dong.append(cur)
            cur = t
    if cur:
        dong.append(cur)
    cao_dong = int(co * 1.25)
    w = int(max(f.getlength(d) for d in dong)) + 2 * do_vien + 8
    them = co // 3          # chừa chỗ phía trên cho dấu chồng (Ồ, Ổ, Ặ...) khỏi bị cắt
    h = cao_dong * len(dong) + 2 * do_vien + 8 + them
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for i, d in enumerate(dong):
        x = (w - f.getlength(d)) / 2
        y = do_vien + 4 + them + i * cao_dong
        dr.text((x, y), d, font=f, fill=mau, stroke_width=do_vien, stroke_fill=vien)
    im.save(ra)
    return im.size


def bo_tri_chu(H, cao_chinh, cao_phu, khe=8):
    """Tâm dọc (px) của chữ chính và chữ phụ. Mặc định chữ chính ở 20% chiều cao, chữ phụ ở 30%.
    Chỉ khi hộp chữ chính (cao thật, tính cả số dòng) chạm hộp chữ phụ thì chữ phụ được đẩy xuống, chừa khe 8 px.
    Phiếu mà hai chữ vốn không chạm nhau thì vị trí giữ y như cũ."""
    ra = {"chu_chinh": H * 0.20, "chu_phu": H * 0.30}
    if cao_chinh and cao_phu:
        duoi_chinh = H * 0.20 + cao_chinh / 2.0
        tren_phu = H * 0.30 - cao_phu / 2.0
        if tren_phu < duoi_chinh + khe:
            ra["chu_phu"] = float(round(duoi_chinh + khe + cao_phu / 2.0))
    return ra


def toan_lang(f):
    """True nếu đường tiếng của tệp hoàn toàn im lặng (mọi clip câm hoặc toàn tiếng lặng). Chuẩn hoá âm lượng loudnorm gặp im lặng tuyệt đối
    sẽ ra NaN và ffmpeg lỗi, nên ca này phải bỏ qua bước chuẩn hoá."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = r.stdout.decode("utf-8", "replace")
    m = re.search(r"max_volume:\s*(-?[\d.]+|-inf)\s*dB", out)
    if not m:
        return True
    return m.group(1) == "-inf" or float(m.group(1)) <= -80.0


def hinh_chu(f, ch):
    im = Image.new("L", (60, 60), 0)
    ImageDraw.Draw(im).text((5, 5), ch, font=f, fill=255)
    return im.tobytes()


def doc_srt(duong):
    txt = open(duong, encoding="utf-8-sig").read().replace("\r", "")
    ra = []
    for kh in re.split(r"\n\s*\n", txt.strip()):
        d = kh.split("\n")
        m = None
        for i, dong in enumerate(d):
            m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", dong)
            if m:
                g = [int(x) for x in m.groups()]
                a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                b = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                ra.append((a, b, " ".join(d[i + 1:]).strip()))
                break
    return ra


XOAY = {"khong": "", "trai": "transpose=2,", "phai": "transpose=1,", "180": "transpose=1,transpose=1,"}


def dung_canh(i, c, p, tam, font):
    W, H = p.get("khung", [1080, 1920])
    fps = p.get("fps", 30)
    ra = os.path.join(tam, "canh%02d.mp4" % i)
    xoay = XOAY[c.get("xoay", "khong")]
    mau = p.get("chinh_mau") or {}
    eq = ""
    if mau:
        eq = ",eq=brightness=%s:contrast=%s:saturation=%s" % (mau.get("sang", 0), mau.get("tuong_phan", 1), mau.get("dam_mau", 1))
    if p.get("kieu_nen", "mo") == "cat":
        nen = "[0:v]%sscale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d%s[base]" % (xoay, W, H, W, H, eq)
    else:
        nen = ("[0:v]%ssplit=2[bg][fg];[bg]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,boxblur=30:5[b];"
               "[fg]scale=%d:%d:force_original_aspect_ratio=decrease[f];[b][f]overlay=(W-w)/2:(H-h)/2%s[base]"
               % (xoay, W, H, W, H, W, H, eq))
    lenh = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    if c.get("tu") is not None:
        lenh += ["-ss", str(c["tu"])]
    if c.get("den") is not None:
        lenh += ["-t", str(c["den"] - (c.get("tu") or 0))]
    lenh += ["-i", c["file"]]
    tieng = c.get("giu_tieng", True) and co_tieng(c["file"])
    if not tieng:
        lenh += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    chain = nen
    nhan = "base"
    n_in = 2 if not tieng else 1
    # vẽ chữ trước để biết chiều cao thật, rồi mới đặt vị trí (chữ phụ tự đẩy xuống khi chữ chính cao 2 dòng)
    cao = {}
    png_chu = {}
    for khoa, co in (("chu_chinh", int(W * 0.085)), ("chu_phu", int(W * 0.055))):
        if c.get(khoa):
            png = os.path.join(tam, "c%02d_%s.png" % (i, khoa))
            cao[khoa] = ve_chu_png(c[khoa], font, int(W * 0.8), co, png, mau=(255, 214, 0) if khoa == "chu_chinh" else (255, 255, 255))[1]
            png_chu[khoa] = png
    tam_y = bo_tri_chu(H, cao.get("chu_chinh"), cao.get("chu_phu"))
    for k, khoa in enumerate(("chu_chinh", "chu_phu")):
        if khoa in png_chu:
            lenh += ["-i", png_chu[khoa]]
            mac_dinh = 0.20 if khoa == "chu_chinh" else 0.30
            y = "H*%s" % mac_dinh if tam_y[khoa] == H * mac_dinh else "%d" % tam_y[khoa]
            chain += ";[%s][%d:v]overlay=(W-w)/2:%s-h/2[t%d]" % (nhan, n_in, y, k)
            nhan = "t%d" % k
            n_in += 1
    chain += ";[%s]fps=%d,format=yuv420p[v]" % (nhan, fps)
    lenh += ["-filter_complex", chain, "-map", "[v]"]
    lenh += ["-map", "0:a" if tieng else "1:a", "-af", "aresample=48000,aformat=channel_layouts=stereo",
             "-c:v", "libx264", "-crf", "19", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", "-ar", "48000"]
    if not tieng:
        d = (c["den"] - (c.get("tu") or 0)) if c.get("den") is not None else do_dai(c["file"]) - (c.get("tu") or 0)
        lenh += ["-t", str(d)]
    lenh += [ra]
    chay(lenh)
    return ra


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    p = json.load(open(sys.argv[1], encoding="utf-8-sig"))
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    os.chdir(base)
    chi_canh = int(sys.argv[sys.argv.index("--canh") + 1]) if "--canh" in sys.argv else None
    font = tim_font(p.get("font"))
    if "--thu-font" in sys.argv:       # vẽ chữ mẫu để bạn NHÌN xem font có đủ dấu tiếng Việt không
        ve_chu_png("ƯỜỞẶ ỒỔỖỘ Ằ Ẳ Ẵ Đ đ ơ ư", font, 1400, 90, "thu-font.png")
        print("Đã vẽ thu-font.png bằng font", font, "- mở ra xem, ô vuông/thiếu dấu thì đổi font")
        return
    # kiểm font có đủ dấu tiếng Việt: chữ "thiếu" thường vẽ ra cùng một hình ô vuông
    f = ImageFont.truetype(font, 40)
    if len({hinh_chu(f, ch) for ch in THU}) < len(THU) - 1:
        print("CẢNH BÁO: font %s có vẻ thiếu dấu tiếng Việt, hãy đổi font." % font)
    W, H = p.get("khung", [1080, 1920])
    tam = os.path.join(base, ".tam-dung")
    os.makedirs(tam, exist_ok=True)
    cac_canh = []
    for i, c in enumerate(p["canh"], 1):
        ra = os.path.join(tam, "canh%02d.mp4" % i)
        if chi_canh and i != chi_canh and os.path.exists(ra):
            cac_canh.append(ra)
            continue
        print("cảnh", i, c["file"], flush=True)
        cac_canh.append(dung_canh(i, c, p, tam, font))
    ds = os.path.join(tam, "ds.txt")
    open(ds, "w", encoding="utf-8").write("".join("file '%s'\n" % x.replace("'", "'\\''") for x in cac_canh))
    ghep = os.path.join(tam, "ghep.mp4")
    chay(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", ds, "-c", "copy", ghep])

    # lượt cuối: nhạc nền, phụ đề, chuẩn hoá âm lượng
    dai = do_dai(ghep)
    lenh = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", ghep]
    chain_v, nhan_v, n_in = "", "0:v", 1
    nhac = p.get("nhac")
    if nhac:
        lenh += ["-stream_loop", "-1", "-i", nhac["file"]]
        n_in += 1
    srt = doc_srt(p["phu_de"]) if p.get("phu_de") else []
    hinh_srt = []
    for k, (a, b, chu) in enumerate(srt):
        png = os.path.join(tam, "pd%04d.png" % k)
        ve_chu_png(chu, font, int(W * 0.85), int(W * 0.055), png)
        lenh += ["-i", png]
        hinh_srt.append((n_in, a, b))
        n_in += 1
    cv = []
    for j, (idx, a, b) in enumerate(hinh_srt):
        cv.append("[%s][%d:v]overlay=(W-w)/2:H*0.74:enable='between(t,%.3f,%.3f)'[s%d]" % (nhan_v, idx, a, b, j))
        nhan_v = "s%d" % j
    cv.append("[%s]format=yuv420p[vout]" % nhan_v)
    am = "[0:a]aresample=48000[a0]"
    lang = (not nhac) and toan_lang(ghep)
    if lang:
        print("LƯU Ý: video không có tiếng (mọi clip đều câm, không có nhạc): đường tiếng AAC là im lặng, bỏ qua bước chuẩn hoá âm lượng. Muốn có tiếng thì thêm nhạc nền (\"nhac\" trong phiếu).", flush=True)
    if nhac:
        am += (";[1:a]volume=%s,atrim=0:%.3f,afade=t=out:st=%.3f:d=2[m];"
               "[a0][m]amix=inputs=2:duration=first:normalize=0[amix]" % (nhac.get("am_luong", 0.15), dai, max(0, dai - 2)))
    else:
        am += ";[a0]anull[amix]"
    am += ";[amix]anull[aout]" if lang else ";[amix]loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
    lenh += ["-filter_complex", ";".join(cv) + ";" + am, "-map", "[vout]", "-map", "[aout]",
             "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-movflags", "+faststart", "-t", "%.3f" % dai]
    ra = p.get("ra", "video.mp4")
    os.makedirs(os.path.dirname(os.path.abspath(ra)), exist_ok=True)
    lenh += [ra]
    chay(lenh)
    print("XONG:", ra, "%.1f giây" % dai)
    # 6 khung hình để bạn (hoặc AI) NHÌN lại thành phẩm
    xem = os.path.splitext(ra)[0] + "-xem.jpg"
    chay(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", ra, "-vf",
          "fps=%.5f,scale=270:-2,tile=6x1" % (6 / dai), "-frames:v", "1", xem])
    print("Ảnh xem nhanh:", xem)


if __name__ == "__main__":
    main()
