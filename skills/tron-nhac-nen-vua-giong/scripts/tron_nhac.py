#!/usr/bin/env python3
"""Đặt nhạc nền vào video ở mức không lấn giọng nói, và kiểm thành phẩm.

Chạy được trên Mac và Windows. Cần: Python 3.10+, ffmpeg 4.4+ (kèm ffprobe) trong PATH. Không cần thư viện Python nào khác.

    python3 tron_nhac.py do   video.mp4                           đo độ lớn giọng (LUFS)
    python3 tron_nhac.py tron video.mp4 nhac.mp3 [-o ra.mp4] [--duoi 14] [--ha 8]
    python3 tron_nhac.py kiem thanh-pham.mp4 --giong video-goc.mp4   nhạc có át giọng không

Cách tron: đo độ lớn (LUFS) của giọng và của đoạn nhạc sẽ phát (nhạc ngắn thì lặp), đặt nhạc thấp hơn
giọng --duoi LU, rồi tự hạ thêm khi có lời nói (sidechain), nhạc vào/ra có tắt dần. Hình giữ nguyên (không nén lại).
Mỗi lần chạy chỉ một ffmpeg, tuần tự.
"""
import argparse
import json
import re
import statistics
import subprocess
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")


def chay(args, han=3600):
    """Chạy một ffmpeg, trả về stderr. Hạn cứng để không treo."""
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True,
                           text=True, timeout=han, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        sys.exit("Không tìm thấy ffmpeg. Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh.")
    except subprocess.TimeoutExpired:
        sys.exit("ffmpeg chạy quá hạn, dừng.")
    if r.returncode:
        sys.exit("ffmpeg lỗi:\n" + "\n".join(r.stderr.strip().splitlines()[-8:]))
    return r.stderr


def thong_tin(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                        "-of", "json", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        j = json.loads(r.stdout)
        return float(j["format"]["duration"]), any(s.get("codec_type") == "audio" for s in j["streams"])
    except (KeyError, ValueError):
        sys.exit("Không đọc được file: %s" % f)


def _co_hinh(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_type",
                        "-of", "csv=p=0", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return "video" in r.stdout


def lufs(f, dai=None, lap=False):
    """LUFS tích hợp (ebur128) của `dai` giây đầu của file; lap=True thì lặp file cho đủ."""
    args = ["-v", "info"]
    if lap:
        args += ["-stream_loop", "-1"]
    args += ["-i", str(f), "-vn"]
    if dai:
        args += ["-t", "%.3f" % dai]
    args += ["-af", "ebur128", "-f", "null", "-"]
    err = chay(args)
    m = re.search(r"I:\s*(-?\d+\.?\d*)\s*LUFS", err.rsplit("Summary:", 1)[-1])
    if not m or float(m.group(1)) < -69:
        return None
    return float(m.group(1))


def lenh_do(a):
    dai, co_tieng = thong_tin(a.video)
    if not co_tieng:
        sys.exit("Video không có đường tiếng.")
    v = lufs(a.video)
    print("Độ dài %.1f giây, độ lớn giọng %s LUFS" % (dai, "không đo được" if v is None else "%.1f" % v))


def lenh_tron(a):
    video, nhac = Path(a.video), Path(a.nhac)
    for f in (video, nhac):
        if not f.is_file():
            sys.exit("Không thấy file: %s" % f)
    out = Path(a.o) if a.o else video.with_name(video.stem + "-co-nhac.mp4")
    if out.resolve() in (video.resolve(), nhac.resolve()):
        sys.exit("File ra trùng file vào, dừng.")
    dai, co_tieng = thong_tin(video)
    l_giong = lufs(video) if co_tieng else None
    if co_tieng and l_giong is None:
        print("Cảnh báo: giọng quá nhỏ hoặc câm, không đo được; coi như không có giọng.")
        co_tieng = False
    l_nhac = lufs(nhac, dai, lap=True)
    if l_nhac is None:
        sys.exit("Không đo được độ lớn của file nhạc (câm?).")
    dich = (l_giong - a.duoi) if co_tieng else a.nhac_khong_giong
    gain = dich - l_nhac
    print("Giọng %s LUFS | nhạc đoạn phát %.1f LUFS | đích nhạc %.1f LUFS | chỉnh nhạc %+.1f dB" % (
        "%.1f" % l_giong if co_tieng else "(không có)", l_nhac, dich, gain))
    ra = max(0.0, dai - a.tat_dan)
    nhac_f = "[1:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,volume=%.2fdB,afade=t=in:d=%.2f,afade=t=out:st=%.3f:d=%.2f" % (
        dai, gain, a.vao_dan, ra, a.tat_dan)
    if co_tieng:
        # hạ nhạc thêm khi có lời: sidechain lấy chính giọng làm tín hiệu điều khiển
        g = ("[0:a]asplit=2[g1][g2];%s[m];[m][g2]sidechaincompress=threshold=0.03:ratio=%.1f:attack=20:release=450[mh];"
             "[g1][mh]amix=inputs=2:duration=first:normalize=0:dropout_transition=0[a]" % (nhac_f, a.ha))
    else:
        g = "%s[a]" % nhac_f
    # đầu vào chỉ có tiếng (wav/mp3): không map hình; đuôi file ra quyết định bộ nén tiếng
    co_hinh = _co_hinh(video)
    duoi = out.suffix.lower()
    if co_hinh:
        map_hinh, nen_hinh, nen_tieng = ["-map", "0:v:0"], ["-c:v", "copy"], ["-c:a", "aac", "-b:a", "192k"]
    else:
        map_hinh, nen_hinh = [], []
        nen_tieng = (["-c:a", "pcm_s16le"] if duoi == ".wav" else
                     ["-c:a", "libmp3lame", "-b:a", "192k"] if duoi == ".mp3" else ["-c:a", "aac", "-b:a", "192k"])
    chay(["-v", "error", "-i", str(video), "-stream_loop", "-1", "-i", str(nhac), "-filter_complex", g,
          *map_hinh, "-map", "[a]", *nen_hinh, *nen_tieng, "-ar", "48000",
          "-t", "%.3f" % dai, *(["-movflags", "+faststart"] if co_hinh else []), "-y", str(out)])
    print("Xong:", out)
    print("Kiểm lại: python3 tron_nhac.py kiem \"%s\" --giong \"%s\"" % (out, video))


def lenh_kiem(a):
    """Lấy độ lớn từng 0,1 giây của thành phẩm; so lúc có lời với lúc lặng lời (xác định từ file giọng gốc)."""
    tp, goc = Path(a.thanh_pham), Path(a.giong)
    for f in (tp, goc):
        if not f.is_file():
            sys.exit("Không thấy file: %s" % f)
    dai, _ = thong_tin(tp)
    # bước 1: một ffmpeg tìm đoạn lặng của giọng gốc
    err = chay(["-v", "info", "-i", str(goc), "-vn", "-af", "silencedetect=noise=%ddB:d=0.4" % a.nguong_lang,
                "-f", "null", "-"])
    lang, mo = [], None
    for dong in err.splitlines():
        m = re.search(r"silence_start:\s*(-?[\d.]+)", dong)
        if m:
            mo = max(0.0, float(m.group(1)))
        m = re.search(r"silence_end:\s*([\d.]+)", dong)
        if m and mo is not None:
            lang.append((mo, float(m.group(1))))
            mo = None
    if mo is not None:
        lang.append((mo, dai))

    def trong_lang(t):
        return any(x <= t < y for x, y in lang)
    # bước 2: một ffmpeg đo độ lớn tức thời của thành phẩm
    err = chay(["-v", "info", "-i", str(tp), "-vn", "-af", "ebur128", "-f", "null", "-"])
    co_loi, im_loi = [], []
    for dong in err.split("Summary:")[0].splitlines():
        m = re.search(r"\bt:\s*([\d.]+).*?\bM:\s*(-?[\d.]+|-inf)", dong)
        if not m or m.group(2) == "-inf":
            continue
        t, v = float(m.group(1)), float(m.group(2))
        if v < -69:
            continue
        # chừa 0,3 giây quanh mép để tránh phần chuyển giữa có lời và lặng lời
        a0, a1, a2 = trong_lang(t - 0.3), trong_lang(t), trong_lang(t + 0.3)
        if a0 == a1 == a2:
            (im_loi if a1 else co_loi).append(v)
    tong = lufs(tp)
    print("Thành phẩm: %.1f giây, độ lớn chung %s LUFS" % (dai, "?" if tong is None else "%.1f" % tong))
    if len(co_loi) < 10 or len(im_loi) < 10:
        print("KHÔNG KẾT LUẬN ĐƯỢC: cần đủ cả đoạn có lời và đoạn lặng lời (mỗi loại tối thiểu 1 giây) "
              "trong file giọng gốc. Có lời: %d mẫu, lặng: %d mẫu." % (len(co_loi), len(im_loi)))
        print("Có thể giọng nói liên tục suốt video: khi đó hãy nghe thử đoạn đầu và cuối.")
        return 2
    m_loi, m_lang = statistics.median(co_loi), statistics.median(im_loi)
    chenh = m_loi - m_lang
    print("Độ lớn lúc có lời (giọng + nhạc đã hạ): %.1f LUFS" % m_loi)
    print("Độ lớn lúc lặng lời (chỉ nhạc):         %.1f LUFS" % m_lang)
    print("Giọng nổi hơn nhạc nền: %.1f LU" % chenh)
    if chenh >= a.toi_thieu:
        print("ĐẠT: nhạc nằm dưới giọng đủ xa.")
        return 0
    if chenh >= a.toi_thieu - 4:
        print("GẦN ĐẠT: nhạc hơi to; tron lại với --duoi lớn hơn 3 đến 4 (ví dụ --duoi 17).")
        return 1
    print("KHÔNG ĐẠT: nhạc át giọng; tron lại với --duoi lớn hơn rõ rệt (ví dụ --duoi 18).")
    return 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="lenh", required=True)
    d = sp.add_parser("do")
    d.add_argument("video")
    t = sp.add_parser("tron")
    t.add_argument("video")
    t.add_argument("nhac")
    t.add_argument("-o")
    t.add_argument("--duoi", type=float, default=14, help="nhạc thấp hơn giọng bao nhiêu LU trước khi hạ theo lời (mặc định 14)")
    t.add_argument("--ha", type=float, default=6, help="độ mạnh hạ nhạc khi có lời, tỉ số nén (mặc định 6)")
    t.add_argument("--vao-dan", type=float, default=1.0, help="nhạc vào dần, giây")
    t.add_argument("--tat-dan", type=float, default=2.0, help="nhạc tắt dần ở cuối, giây")
    t.add_argument("--nhac-khong-giong", type=float, default=-16.0, help="video không có tiếng: đích LUFS của nhạc")
    k = sp.add_parser("kiem")
    k.add_argument("thanh_pham")
    k.add_argument("--giong", required=True, help="file có giọng gốc cùng mốc thời gian (thường là video trước khi trộn nhạc)")
    k.add_argument("--toi-thieu", type=float, default=10, help="giọng phải nổi hơn nhạc nền ít nhất bao nhiêu LU (mặc định 10)")
    k.add_argument("--nguong-lang", type=int, default=-40, help="ngưỡng lặng lời của file giọng, dB")
    a = ap.parse_args()
    r = {"do": lenh_do, "tron": lenh_tron, "kiem": lenh_kiem}[a.lenh](a)
    sys.exit(r or 0)


if __name__ == "__main__":
    main()
