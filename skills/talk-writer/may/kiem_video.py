# -*- coding: utf-8 -*-
"""Máy kiểm video tập nói (P2), đo bằng ffprobe và ffmpeg:
  - đúng kích thước 1920x1080
  - có đường tiếng, và tiếng không im hẳn
  - thời lượng xấp xỉ tổng thời lượng giọng (đọc từ bao-cao-video.json do dung_tap_noi.py ghi)
  - không có đoạn câm dài bất thường (mặc định 3 giây trở lên)

  python3 kiem_video.py tap-noi/tap-noi.mp4 tap-noi/bao-cao-video.json [--cam-toi-da 3]
Mã thoát: 0 đạt, 2 có lỗi."""
import sys
sys.dont_write_bytecode = True
import json
import re
from pathlib import Path

import ban_mo_rong as bp

NGUONG_AM = -45   # dB: dưới mức này coi là câm
NGUONG_TB = -50   # dB: âm lượng trung bình dưới mức này coi là không có tiếng


def kiem(video, bao_cao, cam_toi_da=3.0):
    loi, cb, ok = [], [], []
    ffmpeg, ffprobe = bp.tim_bin("ffmpeg"), bp.tim_bin("ffprobe")
    if not ffmpeg or not ffprobe:
        return ["Không tìm thấy ffmpeg/ffprobe để kiểm."], cb, ok
    v = Path(video)
    if not v.exists() or v.stat().st_size == 0:
        return ["Không có file video: %s" % v], cb, ok
    r = bp.chay([ffprobe, "-v", "error", "-show_entries", "stream=codec_type,width,height,duration:format=duration",
                 "-of", "json", v], 120, "ffprobe")
    info = json.loads(r.stdout)
    vs = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
    au = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    dai = float(info.get("format", {}).get("duration", 0) or 0)

    # kích thước
    if not vs:
        loi.append("Video không có đường hình.")
    elif (vs[0].get("width"), vs[0].get("height")) != (bp.W, bp.H):
        loi.append("Sai kích thước: %sx%s (cần %dx%d)." % (vs[0].get("width"), vs[0].get("height"), bp.W, bp.H))
    else:
        ok.append("Đúng kích thước %dx%d." % (bp.W, bp.H))

    # có tiếng
    if not au:
        loi.append("Video không có đường tiếng.")
    else:
        ok.append("Có đường tiếng.")

    # thời lượng so với giọng
    try:
        bc = json.loads(Path(bao_cao).read_text(encoding="utf-8-sig"))
        ky_vong = float(bc["tong_ky_vong_s"])
        dung_sai = max(1.5, 0.03 * ky_vong)
        if abs(dai - ky_vong) > dung_sai:
            loi.append("Thời lượng %.1f giây lệch tổng giọng %.1f giây quá %.1f giây." % (dai, ky_vong, dung_sai))
        else:
            ok.append("Thời lượng %.1f giây, tổng giọng (cộng lặng nối phần) %.1f giây, lệch %.2f giây." % (dai, ky_vong, abs(dai - ky_vong)))
    except Exception as e:
        loi.append("Không đọc được báo cáo %s: %s" % (bao_cao, e))

    # đoạn câm và âm lượng
    if au:
        r = bp.chay([ffmpeg, "-hide_banner", "-nostats", "-i", v, "-vn", "-af",
                     "silencedetect=n=%ddB:d=%g,volumedetect" % (NGUONG_AM, cam_toi_da), "-f", "null", "-"],
                    900, "ffmpeg (đo tiếng)")
        dai_cam = []
        for dong in r.stderr.splitlines():
            m = re.search(r"silence_duration:\s*([\d.]+)", dong)
            if m:
                dai_cam.append(float(m.group(1)))
        m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r.stderr)
        tb = float(m.group(1)) if m else None
        if dai_cam:
            loi.append("Có %d đoạn câm từ %g giây trở lên (dài nhất %.1f giây)." % (len(dai_cam), cam_toi_da, max(dai_cam)))
        else:
            ok.append("Không có đoạn câm nào từ %g giây trở lên." % cam_toi_da)
        if tb is None:
            cb.append("Không đo được âm lượng trung bình.")
        elif tb < NGUONG_TB:
            loi.append("Tiếng gần như im (âm lượng trung bình %.1f dB)." % tb)
        else:
            ok.append("Âm lượng trung bình %.1f dB." % tb)
    return loi, cb, ok


def in_ket_qua(loi, cb, ok):
    for t in ok:
        print("ĐẠT  ", t)
    for t in cb:
        print("XEM  ", t)
    for t in loi:
        print("SỬA  ", t)
    print("Kết quả kiểm video: %s (%d lỗi, %d cảnh báo)" % ("CHƯA ĐẠT" if loi else "ĐẠT", len(loi), len(cb)))


def main():
    a = sys.argv[1:]
    cam = 3.0
    if "--cam-toi-da" in a:
        i = a.index("--cam-toi-da")
        cam = float(a[i + 1])
        del a[i:i + 2]
    if len(a) < 2:
        print(__doc__)
        sys.exit(1)
    try:
        loi, cb, ok = kiem(a[0], a[1], cam)
    except bp.LoiPro as e:
        print("LỖI:", e)
        sys.exit(1)
    in_ket_qua(loi, cb, ok)
    sys.exit(2 if loi else 0)


if __name__ == "__main__":
    main()
