#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Máy dựng video ngắn mini: ghép clip thành video dọc 9:16, có chữ lên hình, phụ đề, nhạc nền.

Chạy được trên Mac và Windows. Cần: ffmpeg + ffprobe (trong PATH), Python 3.10+, `pip install pillow`.
Không cần ffmpeg có drawtext/libass: chữ và phụ đề được vẽ bằng Pillow thành ảnh PNG rồi chồng lên.
Mỗi lúc chỉ chạy MỘT ffmpeg (tuần tự), không nối nhiều ffmpeg qua ống.

    python dung.py phieu.json              # dựng cả video theo phiếu
    python dung.py phieu.json --canh 3     # chỉ dựng lại cảnh số 3 (đếm từ 1) rồi ghép lại
    python dung.py phieu.json --thu-font   # vẽ thu-font.png để nhìn xem font có đủ dấu tiếng Việt không
    python dung.py a.mp4 b.mp4 --ra ket-qua/video.mp4   # chế độ nhanh: ghép nguyên các clip, không chữ

Phiếu (JSON), mọi khoá trừ "canh" đều tuỳ chọn:
{
  "ra": "ket-qua/video.mp4",
  "khung": [1080, 1920], "fps": 30,
  "font": "duong/dan/font-co-du-dau-tieng-viet.ttf",      # bỏ trống = tự tìm font hệ thống
  "kieu_nen": "mo",                  # "mo" = clip nằm giữa, nền là chính clip làm mờ (mặc định, không cắt mất hình)
                                     # "cat" = cắt đầy khung (chỉ dùng khi clip đã quay dọc)
  "chinh_mau": {"sang": 0.0, "tuong_phan": 1.0, "dam_mau": 1.0},
  "nhac": {"file": "nhac.mp3", "am_luong": 0.15},
  "phu_de": "loi.srt",               # phụ đề đốt thẳng vào hình
  "canh": [
    {"file": "clip1.mp4", "tu": 0, "den": 5, "xoay": "khong",    # xoay: khong | trai | phai | 180
     "chu_chinh": "TIÊU ĐỀ CẢNH", "chu_phu": "Dòng phụ",         # chữ phải khớp ĐÚNG hình của cảnh
     "giu_tieng": true}                                          # false = bỏ tiếng gốc của clip
  ]
}
Đường dẫn trong phiếu tính từ thư mục chứa file phiếu.
"""
import json
import os
import re
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")
for _luong in (sys.stdout, sys.stderr):      # Windows: in tiếng Việt không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Thiếu thư viện Pillow. Cài bằng lệnh:  pip install pillow")

CACH_CAI_FFMPEG = "Mac: brew install ffmpeg   |   Windows: tải ffmpeg-release-essentials.zip ở gyan.dev/ffmpeg/builds, thêm thư mục bin vào PATH, mở lại cửa sổ lệnh"
HAN_MOI_LENH = 1800        # giây; ffmpeg quá hạn này là coi như treo

FONT_UNG_VIEN = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",            # macOS
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",                                 # Windows
    "C:/Windows/Fonts/segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",         # Linux
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
]
THU = "ƯỜỞẶỄ"   # chữ thử: font thiếu dấu tiếng Việt thì vẽ ra ô vuông mà KHÔNG báo lỗi

XOAY = {"khong": "", "trai": "transpose=2,", "phai": "transpose=1,", "180": "transpose=1,transpose=1,"}


def kiem_ffmpeg():
    for ten in ("ffmpeg", "ffprobe"):
        if not shutil.which(ten):
            sys.exit("Không tìm thấy %s trong PATH.\nCài: %s" % (ten, CACH_CAI_FFMPEG))


def chay(lenh):
    """Chạy MỘT lệnh ffmpeg/ffprobe, đợi xong, lỗi thì dừng và in phần cuối thông báo."""
    try:
        r = subprocess.run([str(x) for x in lenh], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=HAN_MOI_LENH)
    except subprocess.TimeoutExpired:
        sys.exit("LỖI: lệnh chạy quá %d giây, coi như treo:\n%s" % (HAN_MOI_LENH, " ".join(map(str, lenh))))
    if r.returncode:
        sys.exit("LỖI ffmpeg:\n" + " ".join(map(str, lenh)) + "\n" + r.stderr[-1500:])
    return r.stdout


def co_tieng(f):
    o = chay(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f])
    return bool(o.strip())


def do_dai(f):
    return float(chay(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).strip())


def tim_font(font):
    ds = ([font] if font else []) + FONT_UNG_VIEN
    for p in ds:
        if p and Path(p).exists():
            return str(p)
    sys.exit('Không tìm thấy font. Tải Be Vietnam Pro (Google Fonts) rồi ghi đường dẫn vào phiếu: "font": "..."')


def ve_chu_png(chu, font, rong_toi_da, co, ra, mau=(255, 255, 255), vien=(0, 0, 0), do_vien=None):
    """Vẽ chữ (tự xuống dòng) ra PNG trong suốt, có viền cho dễ đọc trên mọi nền."""
    f = ImageFont.truetype(font, co)
    do_vien = do_vien or max(2, co // 14)
    dong, cur = [], ""
    for t in chu.split():
        thu = (cur + " " + t).strip()
        if f.getlength(thu) <= rong_toi_da or not cur:
            cur = thu
        else:
            dong.append(cur)
            cur = t
    if cur:
        dong.append(cur)
    if not dong:
        dong = [" "]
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
    im.save(str(ra))
    return im.size


def hinh_chu(f, ch):
    im = Image.new("L", (60, 60), 0)
    ImageDraw.Draw(im).text((5, 5), ch, font=f, fill=255)
    return im.tobytes()


def doc_srt(duong):
    txt = Path(duong).read_text(encoding="utf-8-sig").replace("\r", "")
    ra = []
    for kh in re.split(r"\n\s*\n", txt.strip()):
        d = kh.split("\n")
        for i, dong in enumerate(d):
            m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", dong)
            if m:
                g = [int(x) for x in m.groups()]
                a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                b = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                ra.append((a, b, " ".join(d[i + 1:]).strip()))
                break
    return ra


def dung_canh(i, c, p, tam, font):
    """Dựng MỘT cảnh ra file trung gian có thông số chuẩn (khung, fps, h264, aac 48 kHz stereo)."""
    W, H = p.get("khung", [1080, 1920])
    fps = p.get("fps", 30)
    ra = tam / ("canh%02d.mp4" % i)
    try:
        xoay = XOAY[c.get("xoay", "khong")]
    except KeyError:
        sys.exit("Cảnh %d: 'xoay' chỉ nhận khong | trai | phai | 180" % i)
    mau = p.get("chinh_mau") or {}
    eq = ""
    if mau:
        eq = ",eq=brightness=%s:contrast=%s:saturation=%s" % (
            mau.get("sang", 0), mau.get("tuong_phan", 1), mau.get("dam_mau", 1))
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
    for k, (khoa, co, y) in enumerate((("chu_chinh", int(W * 0.085), 0.20), ("chu_phu", int(W * 0.055), 0.30))):
        if c.get(khoa):
            png = tam / ("c%02d_%s.png" % (i, khoa))
            ve_chu_png(c[khoa], font, int(W * 0.8), co, png,
                       mau=(255, 214, 0) if khoa == "chu_chinh" else (255, 255, 255))
            lenh += ["-i", png]
            chain += ";[%s][%d:v]overlay=(W-w)/2:H*%s-h/2[t%d]" % (nhan, n_in, y, k)
            nhan = "t%d" % k
            n_in += 1
    chain += ";[%s]fps=%d,setsar=1,format=yuv420p[v]" % (nhan, fps)
    lenh += ["-filter_complex", chain, "-map", "[v]"]
    lenh += ["-map", "0:a" if tieng else "1:a", "-af", "aresample=48000,aformat=channel_layouts=stereo",
             "-c:v", "libx264", "-crf", "19", "-preset", "fast",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",   # mọi cảnh cùng nhãn màu, nếu không ghép xong ffmpeg đổi cấu hình giữa chừng và ảnh xem nhanh bị thiếu khung
             "-c:a", "aac", "-b:a", "160k", "-ar", "48000"]
    if not tieng:
        d = (c["den"] - (c.get("tu") or 0)) if c.get("den") is not None else do_dai(c["file"]) - (c.get("tu") or 0)
        lenh += ["-t", str(d)]
    lenh += [ra]
    chay(lenh)
    return ra


def luot_cuoi(p, ghep, tam, font, ra):
    """Lượt cuối (một ffmpeg): nhạc nền, phụ đề, chuẩn hoá âm lượng, xuất MP4 chuẩn đăng mạng."""
    W, H = p.get("khung", [1080, 1920])
    dai = do_dai(ghep)
    lenh = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", ghep]
    n_in = 1
    nhac = p.get("nhac")
    if nhac:
        lenh += ["-stream_loop", "-1", "-i", nhac["file"]]
        n_in += 1
    srt = doc_srt(p["phu_de"]) if p.get("phu_de") else []
    cv, nhan_v = [], "0:v"
    for k, (a, b, chu) in enumerate(srt):
        png = tam / ("pd%04d.png" % k)
        ve_chu_png(chu, font, int(W * 0.85), int(W * 0.055), png)
        lenh += ["-i", png]
        cv.append("[%s][%d:v]overlay=(W-w)/2:H*0.74:enable='between(t,%.3f,%.3f)'[s%d]" % (nhan_v, n_in, a, b, k))
        nhan_v = "s%d" % k
        n_in += 1
    if cv:
        cv.append("[%s]format=yuv420p[vout]" % nhan_v)
    am = "[0:a]aresample=48000,aformat=channel_layouts=stereo[a0]"
    if nhac:
        am += (";[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=%s,atrim=0:%.3f,afade=t=out:st=%.3f:d=2[m];"
               "[a0][m]amix=inputs=2:duration=first:normalize=0[amix]" % (nhac.get("am_luong", 0.15), dai, max(0, dai - 2)))
    else:
        am += ";[a0]anull[amix]"
    am += ";[amix]loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
    lenh += ["-filter_complex", ";".join(cv + [am])]
    if cv:      # có phụ đề: hình phải nén lại
        lenh += ["-map", "[vout]", "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p"]
    else:       # không phụ đề: giữ nguyên hình, đỡ mất chất lượng và nhanh hơn
        lenh += ["-map", "0:v", "-c:v", "copy"]
    lenh += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-movflags", "+faststart", "-t", "%.3f" % dai, ra]
    chay(lenh)
    return dai


def tao_phieu_nhanh(dau_vao, ra):
    """Chế độ nhanh: danh sách file mp4 -> phiếu ghép nguyên từng clip."""
    return {"ra": ra or "ket-qua/video.mp4",
            "canh": [{"file": str(Path(x).resolve())} for x in dau_vao]}


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if args else 1)
    chi_canh = None
    ra_nhanh = None
    if "--canh" in args:
        k = args.index("--canh")
        chi_canh = int(args[k + 1])
        del args[k:k + 2]
    if "--ra" in args:
        k = args.index("--ra")
        ra_nhanh = args[k + 1]
        del args[k:k + 2]
    thu_font = "--thu-font" in args
    la = [a for a in args if a.startswith("--") and a != "--thu-font"]
    if la:
        sys.exit("Không hiểu tuỳ chọn: %s. Nhạc nền, chữ, phụ đề phải ghi trong phiếu .json (gõ: python dung.py --help)" % " ".join(la))
    dau_vao = [a for a in args if not a.startswith("--")]
    if not dau_vao:
        sys.exit("Thiếu file phiếu .json hoặc danh sách clip .mp4. Gõ: python dung.py --help")
    if dau_vao[0].lower().endswith(".json"):
        pj = Path(dau_vao[0]).resolve()
        p = json.loads(pj.read_text(encoding="utf-8-sig"))
        base = pj.parent
    else:
        base = Path.cwd()
        p = tao_phieu_nhanh(dau_vao, ra_nhanh)
    if not thu_font:
        kiem_ffmpeg()
        for c in p.get("canh", []):
            f = c.get("file", "")
            f = f if Path(f).is_absolute() else str(base / f)
            if not Path(f).is_file():
                sys.exit("Không thấy file: " + f)
            if not chay(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=index", "-of", "csv=p=0", f]).strip():
                sys.exit("File không có hình, không dùng làm cảnh được: " + f + " (nhạc nền ghi vào mục \"nhac\" của phiếu)")
    if not p.get("canh") and not thu_font:
        sys.exit("Phiếu chưa có cảnh nào ('canh').")
    os.chdir(str(base))
    font = tim_font(p.get("font"))
    if thu_font:       # vẽ chữ mẫu để NHÌN xem font có đủ dấu tiếng Việt không
        ve_chu_png("ƯỜỞẶ ỒỔỖỘ Ằ Ẳ Ẵ Đ đ ơ ư", font, 1400, 90, base / "thu-font.png")
        print("Đã vẽ thu-font.png bằng font", font, "- mở ra xem, ô vuông/thiếu dấu thì đổi font")
        return
    f = ImageFont.truetype(font, 40)
    if len({hinh_chu(f, ch) for ch in THU}) < len(THU) - 1:
        print("CẢNH BÁO: font %s có vẻ thiếu dấu tiếng Việt, hãy đổi font." % font)
    tam = base / ".tam-dung"
    tam.mkdir(exist_ok=True)
    cac_canh = []
    for i, c in enumerate(p["canh"], 1):
        if not Path(c["file"]).exists():
            sys.exit("Không thấy clip của cảnh %d: %s" % (i, c["file"]))
        ra = tam / ("canh%02d.mp4" % i)
        if chi_canh and i != chi_canh and ra.exists():
            cac_canh.append(ra)
            continue
        print("cảnh", i, c["file"], flush=True)
        cac_canh.append(dung_canh(i, c, p, tam, font))
    ds = tam / "ds.txt"
    ds.write_text("".join("file '%s'\n" % x.resolve().as_posix().replace("'", "'\\''") for x in cac_canh),
                  encoding="utf-8")
    ghep = tam / "ghep.mp4"
    chay(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", ds,
          "-c", "copy", ghep])
    ra = Path(p.get("ra", "ket-qua/video.mp4")).resolve()
    ra.parent.mkdir(parents=True, exist_ok=True)
    dai = luot_cuoi(p, ghep, tam, font, ra)
    print("XONG:", ra, "%.1f giây" % dai)
    # 6 khung hình để bạn (hoặc AI) NHÌN lại thành phẩm
    xem = ra.with_name(ra.stem + "-xem.jpg")
    chay(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", ra, "-vf",
          "fps=%.5f,scale=270:-2,tile=6x1" % (6 / dai), "-frames:v", "1", "-update", "1", xem])
    print("Ảnh xem nhanh:", xem)


if __name__ == "__main__":
    main()
