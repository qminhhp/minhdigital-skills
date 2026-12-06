# -*- coding: utf-8 -*-
"""Tạo hai video thử 10 giây để thử skill video-quality-check (hình và tiếng tổng hợp bằng ffmpeg, không dùng hình hay tiếng của ai).

    python tao-video-mau.py <thư-mục-dự-án>

Ra <dự-án>/xuat/sach.mp4 (1080x1920, 30 fps, -14 LUFS, không lỗi) và <dự-án>/xuat/xau.mp4 (25 fps, cố ý có lỗi biết trước:
đứng hình 1-2,5 giây, khung đen 3-5 giây, nháy trắng ở 6,0 và 8,0 giây, lặng tuyệt đối 7,0-8,2 giây, âm lượng -24 LUFS).
Dùng ffmpeg của máy (Windows: cũng tìm ffmpeg do cai-dat.py cài). Bộ kiểm kiem/kiem.py dùng chính các hàm này.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import chung                      # noqa: E402

W, H = 1080, 1920


def _wav_sine(ra, dai, muc_lufs):
    """Âm 1 kHz dài `dai` giây, chỉnh về đúng muc_lufs bằng cách đo rồi bù (sóng sin dừng nên bù một lần là chính xác)."""
    tho = ra.with_name(ra.stem + "-tho.wav")
    chung.ffmpeg(["-f", "lavfi", "-i", "sine=f=1000:d=%g:sample_rate=48000" % dai, "-af", "volume=0.2", "-ac", "1", "-c:a", "pcm_s16le", str(tho)], han=120)
    am = chung.do_am_luong(tho)
    chung.ffmpeg(["-i", str(tho), "-af", "volume=%.2fdB" % (muc_lufs - am["I"]), "-ac", "1", "-c:a", "pcm_s16le", str(ra)], han=120)
    tho.unlink()


def _song(i, dai, fps, t_eff="T"):
    """Nguồn hình tổng hợp: sóng sáng chạy chéo cộng ô vuông đổi mỗi giây, mỗi cảnh một kiểu và một cặp màu (vẽ ở 270x480 rồi phóng lên)."""
    t = "(%s)" % t_eff
    return ("nullsrc=s=270x480:r=%d:d=%g,format=yuv420p,geq=lum='128+70*sin(X/%d+Y/%d+%s*3)+45*sin(floor(X/45)*(2+floor(%s))*1.7+floor(Y/60)*2.3+%d)':cb='128+%d*sin(%s)':cr='128-%d*cos(%s)',scale=%d:%d:flags=bilinear"
            % (fps, dai, 18 + 7 * i, 31 + 11 * i, t, t, i * 9, 70 + 25 * i, t, 70 + 25 * i, t, W, H))


def tao_video_sach(ra):
    """Video tổng hợp 10 giây, 1080x1920, 30 fps, 3 cảnh khác hẳn nhau (sóng sáng chạy, màu đổi theo cảnh), tiếng sin -14 LUFS."""
    wav = ra.with_suffix(".wav")
    _wav_sine(wav, 10, -14.0)
    dai = [3.4, 3.3, 3.3]
    fc = ";".join("%s[v%d]" % (_song(i, d, 30), i) for i, d in enumerate(dai)) + ";[v0][v1][v2]concat=n=3:v=1:a=0,format=yuv420p[v]"
    chung.ffmpeg(["-filter_complex", fc, "-i", str(wav), "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-g", "30", "-r", "30",
                  "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", "10", str(ra)], han=300)
    wav.unlink()


def tao_video_xau(ra):
    """Video tổng hợp 10 giây, 25 fps (sai), có lỗi biết trước: đứng hình 1–2,5 s, khung đen 3–5 s, hai lần nháy trắng 1 khung ở 6,0 s và 8,0 s,
    lặng tuyệt đối 7,0–8,2 s giữa tiếng, âm lượng -24 LUFS (sai)."""
    wav = ra.with_suffix(".wav")
    _wav_sine(wav, 10, -24.0)
    t_eff = "if(lt(T,1),T,if(lt(T,2.5),1,T-1.5))"
    fc = ("%s[a];color=c=black:s=%dx%d:r=25:d=10[den];color=c=white:s=%dx%d:r=25:d=10[trang];"
          "[a][den]overlay=enable='between(t,3,5)'[b];"
          "[b][trang]overlay=enable='between(t,6,6.039)+between(t,8,8.039)',format=yuv420p[v];"
          "[0:a]volume=0:enable='between(t,7,8.2)'[a2]") % (_song(0, 10, 25, t_eff), W, H, W, H)
    chung.ffmpeg(["-i", str(wav), "-filter_complex", fc, "-map", "[v]", "-map", "[a2]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-g", "25", "-r", "25",
                  "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", "10", str(ra)], han=300)
    wav.unlink()


def main():
    if len(sys.argv) != 2:
        sys.exit("Dùng: python tao-video-mau.py <thư-mục-dự-án>")
    xuat = Path(sys.argv[1]).expanduser().resolve() / "xuat"
    xuat.mkdir(parents=True, exist_ok=True)
    tao_video_sach(xuat / "sach.mp4")
    tao_video_xau(xuat / "xau.mp4")
    print("Đã tạo %s và %s" % (xuat / "sach.mp4", xuat / "xau.mp4"))
    print("Đo thử: python scripts/do.py \"%s\" --du-an \"%s\" --loai tuong-thuat" % (xuat / "sach.mp4", xuat.parent))


if __name__ == "__main__":
    main()
