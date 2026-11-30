# -*- coding: utf-8 -*-
"""Đo thành phẩm bằng máy (mỗi lúc 1 ffmpeg) + tạo lưới 1 khung/giây để mô hình xem. Chưa chấm: chấm là việc của mô hình trong soat.json.

    python do.py <video.mp4> [--du-an D] [--loai the-chu|tuong-thuat|chill-tua-cham]

Ra thư mục soat/<tên>/: ky-thuat.txt, freeze-black.txt, lap-khung.txt, giat.txt, am-luong.txt, lang.txt, sang.txt, vung-chu.txt,
luoi-1fps-NN.jpg, luoi-dau.jpg, do.json (số đo + điểm máy gợi ý) và soat-mau.json (khung để mô hình điền).
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import re
import shutil
import statistics
import subprocess
import wave
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, ffmpeg, doc_json, ghi_json

TIEU_CHI = {
    "the-chu": ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "C1", "C2", "C3", "C4", "C5", "C6", "N1", "N2", "N3", "N4", "N5", "N6", "M1", "M2", "T1", "T2", "T3"],
    "tuong-thuat": ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "C1", "C2", "C3", "C4", "C5", "C6", "N1", "N2", "N3", "N4", "N5", "N6", "M1", "M2", "M3", "R1", "R2", "R3", "R5", "R6"],
    "chill-tua-cham": ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "C1", "C2", "C3", "C4", "C5", "C6", "N1", "N2", "N3", "N5", "N6", "M1", "M2", "S1", "S2", "S3", "S4", "S5"],
}


# Lưới ảnh: ô nhãn "15s" phải là khung ở ĐÚNG giây 15,0. fps=1 mặc định (round=near) lấy khung ở giữa giây (khoảng k+0,47 s) nên ô lệch gần nửa giây so với nhãn;
# round=up lấy khung đầu tiên tại hoặc sau mốc k.
VF_LUOI_1FPS = "fps=1:round=up,scale=270:480"
VF_LUOI_DAU = "fps=4:round=up,scale=270:480"


def chay_do(args, han=600):
    return ffmpeg(args, han=han, info=True)


def khung_lap_le(v, dai):
    """Khung bị lặp LẺ (một khung giống hệt khung trước giữa lúc hình đang chuyển động), thường ở mối nối cắt.
    Một ffmpeg đọc khung xám nhỏ ra ống, Python so từng cặp khung. Trả danh sách giây."""
    import subprocess as sp
    import numpy as np
    W, H = 54, 96
    lenh = [chung.exe("ffmpeg"), "-nostdin", "-hide_banner", "-v", "error", "-i", str(v), "-an", "-vf",
            "scale=%d:%d:flags=area,format=gray" % (W, H), "-f", "rawvideo", "-"]
    with chung._Khoa():
        r = sp.run(lenh, stdout=sp.PIPE, stderr=sp.PIPE, timeout=600)
    if r.returncode:
        return []
    a = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(a) // (W * H)
    if n < 12:
        return []
    f = a[:n * W * H].reshape(n, H, W).astype("float32")
    d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))        # d[i] = khác biệt khung i và i+1
    ra = []
    for i in range(len(d)):
        if d[i] < 0.35:
            lan = np.concatenate([d[max(0, i - 4):i], d[i + 1:i + 5]])
            if len(lan) >= 4 and float(np.median(lan)) > 1.2:
                ra.append(round((i + 1) / 30.0, 2))
    return ra


def luoi_anh(frames, ra_prefix, cot, cell=(216, 384), bat_dau=0, buoc=1.0):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(chung.tim_font("Bold"), 20)
    moi = cot * 5
    ds = []
    for k in range(0, len(frames), moi):
        nhom = frames[k:k + moi]
        hang = (len(nhom) + cot - 1) // cot
        im = Image.new("RGB", (cot * cell[0], hang * cell[1]), (20, 20, 20))
        for j, p in enumerate(nhom):
            o = Image.open(p).convert("RGB").resize(cell)
            d = ImageDraw.Draw(o)
            nhan = "%.2gs" % (bat_dau + (k + j) * buoc)
            d.rectangle([0, 0, font.getlength(nhan) + 10, 28], fill=(0, 0, 0))
            d.text((5, 3), nhan, font=font, fill=(255, 225, 77))
            im.paste(o, ((j % cot) * cell[0], (j // cot) * cell[1]))
        ten = "%s-%02d.jpg" % (ra_prefix, k // moi + 1)
        im.save(ten, quality=88)
        ds.append(ten)
    return ds


def doc_ke_hoach(dung, du_an):
    """ke-hoach.json mà video này dựng từ đó (đường dẫn ghi trong .dung.json), hoặc None nếu không thấy."""
    p = (dung or {}).get("ke_hoach")
    if not p:
        return None
    for f in (Path(p), Path(du_an) / p, Path(du_an) / "ke-hoach" / Path(p).name):
        try:
            if f.exists():
                return doc_json(f)
        except Exception:
            pass
    return None


def khong_thay_nguoi(v, dai, so_mau=10):
    """(kết luận, mô tả). Kết luận True khi MÁY không thấy người nào (model dò người YOLOX-nano ngưỡng 0,35 và bộ dò mặt) ở so_mau khung đều nhau;
    False khi thấy; None khi không dò được (thiếu model hoặc OpenCV): khi đó KHÔNG được coi là 'không có người'."""
    try:
        import cv2
        if chung.duong_model_nguoi(tai=False) is None:
            return None, "chưa có model dò người (chạy cai-dat.py), máy không kết luận được"
        mocs = [dai * (k + 0.5) / so_mau for k in range(so_mau)]
        cap = cv2.VideoCapture(str(v))
        thay = 0
        for t in mocs:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, fr = cap.read()
            if ok and chung.do_nguoi(fr, 0.35):
                thay += 1
        cap.release()
        mat = sum(1 for _, x in chung.tim_mat_video(v, mocs) if x)
        if thay or mat:
            return False, "máy thấy người ở %d/%d khung mẫu, mặt ở %d" % (thay, so_mau, mat)
        return True, "máy không thấy người và không thấy mặt ở cả %d khung mẫu (model dò người ngưỡng 0,35 và bộ dò mặt)" % so_mau
    except Exception as e:
        return None, "không dò được (%s: %s)" % (type(e).__name__, str(e)[:120])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--du-an")
    ap.add_argument("--loai", choices=list(TIEU_CHI))
    a = ap.parse_args()
    chung.can_thu_vien("PIL", "numpy")
    import numpy as np
    du_an = chung.du_an_tu_dong(a.du_an)
    v = Path(a.video)
    if not v.is_absolute() and not v.exists():
        v = du_an / v
    if not v.exists():
        raise Loi("Không thấy video %s" % a.video)
    ten = v.stem
    dung = None
    dj = du_an / "xuat" / (ten + ".dung.json")
    if dj.exists():
        dung = doc_json(dj)
    loai = a.loai or (dung or {}).get("loai")
    if loai not in TIEU_CHI:
        raise Loi("Không biết loại video. Thêm --loai tuong-thuat (video dựng bằng dung-tuong-thuat có sẵn file .dung.json). Hai loại the-chu và chill-tua-cham dành cho video dựng bằng skill khác, không nằm trong bộ này.")
    ra = du_an / "soat" / ten
    if ra.exists():
        for p in ra.glob("*"):
            if p.is_file() and p.name != "soat.json":
                p.unlink()
    ra.mkdir(parents=True, exist_ok=True)
    tam = ra / "tam"
    tam.mkdir(exist_ok=True)
    ts = chung.thong_so(v)
    dai = ts["dai"]
    tong_khung = round(dai * ts["fps"]) if ts["fps"] else 0
    ky = ("duration=%.3f\nwidth=%d\nheight=%d\navg_frame_rate=%s\ncodec=%s\npix_fmt=%s\nsample_rate=%s\nchannels=%s\nbit_rate=%s\n"
          % (dai, ts["w"], ts["h"], ts["fps"], ts["codec"], ts["pix_fmt"], ts["sample_rate"], ts["kenh_am"], ts["bit_rate"]))
    (ra / "ky-thuat.txt").write_text(ky, encoding="utf-8")
    print("1/9 thông số: %dx%d %.2f fps %.2fs" % (ts["w"], ts["h"], ts["fps"], dai))

    # --- lưới 1 khung/giây + lưới 3 giây đầu dày
    fr = tam / "f1"
    fr.mkdir()
    ffmpeg(["-i", str(v), "-an", "-vf", VF_LUOI_1FPS, "-q:v", "3", str(fr / "f%04d.jpg")], han=300)
    f1 = sorted(fr.glob("f*.jpg"))
    luoi = luoi_anh(f1, str(ra / "luoi-1fps"), 10, (216, 384))
    fd = tam / "fd"
    fd.mkdir()
    ffmpeg(["-t", "3", "-i", str(v), "-an", "-vf", VF_LUOI_DAU, "-q:v", "3", str(fd / "f%04d.jpg")], han=300)
    luoi_dau = luoi_anh(sorted(fd.glob("f*.jpg")), str(ra / "luoi-dau"), 6, (270, 480), buoc=0.25)
    print("2/9 lưới: %d ảnh 1 khung/giây + %d ảnh 3 giây đầu" % (len(luoi), len(luoi_dau)))

    # --- đứng hình, khung đen
    r = chay_do(["-i", str(v), "-vf", "freezedetect=n=-60dB:d=0.12,blackdetect=d=0.1:pix_th=0.10", "-an", "-f", "null", "-"])
    fb = [l for l in r.splitlines() if re.search(r"freeze_(start|end|duration)|black_(start|end|duration)", l)]
    (ra / "freeze-black.txt").write_text("\n".join(fb), encoding="utf-8")
    dung_h, den_k = [], []
    cur = None
    for l in r.splitlines():
        m = re.search(r"freeze_start: ([\d.]+)", l)
        if m:
            cur = float(m.group(1))
        m = re.search(r"freeze_end: ([\d.]+)", l)
        if m and cur is not None:
            dung_h.append((cur, float(m.group(1))))
            cur = None
        m = re.search(r"black_start:([\d.]+) black_end:([\d.]+)", l)
        if m:
            den_k.append((float(m.group(1)), float(m.group(2))))
    if cur is not None:
        dung_h.append((cur, dai))
    print("3/9 đứng hình: %d đoạn, khung đen: %d đoạn" % (len(dung_h), len(den_k)))

    # --- khung lặp
    r = chay_do(["-i", str(v), "-vf", "mpdecimate=hi=64*12:lo=64*5:frac=0.33,setpts=N/FRAME_RATE/TB", "-an", "-f", "null", "-"])
    m = re.findall(r"frame=\s*(\d+)", r)
    con_lai = int(m[-1]) if m else tong_khung
    ty_lap = max(0.0, 1 - con_lai / tong_khung) if tong_khung else 0.0
    (ra / "lap-khung.txt").write_text("frame còn lại %d / tổng %d, tỉ lệ khung lặp %.1f%%\n" % (con_lai, tong_khung, ty_lap * 100), encoding="utf-8")
    print("4/9 khung lặp: %.1f%%" % (ty_lap * 100))
    lap_le = khung_lap_le(v, dai)
    (ra / "lap-le.txt").write_text("khung lặp lẻ ở giây: %s\n" % (", ".join("%.2f" % t for t in lap_le) or "không có"), encoding="utf-8")
    print("4b/9 khung lặp lẻ: %d (%s)" % (len(lap_le), ", ".join("%.2f" % t for t in lap_le[:10])))

    # --- độ sáng từng khung, nháy sáng
    with chung.khoa("ffmpeg"):                      # cùng khoá với mọi lệnh ffmpeg khác của bộ skill: mỗi lúc một ffmpeg
        r = subprocess.run([chung.exe("ffmpeg"), "-nostdin", "-hide_banner", "-v", "error", "-i", str(v), "-vf",
                            "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-an", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    yavg = [float(x) for x in re.findall(r"YAVG=([\d.]+)", r.stdout)]
    (ra / "sang.txt").write_text("\n".join("%d %.1f" % (i, y) for i, y in enumerate(yavg)), encoding="utf-8")
    dinh = []
    for i in range(3, len(yavg) - 3):
        xq = yavg[i - 3:i] + yavg[i + 1:i + 4]
        if abs(yavg[i] - statistics.median(xq)) > 30 and abs(yavg[i - 1] - statistics.median(xq)) < 15:
            dinh.append(round(i / ts["fps"], 2))
    print("5/9 độ sáng: %d đỉnh nháy nghi ngờ" % len(dinh))

    # --- âm lượng, lặng, lỗ câm
    am = {"I": None, "LRA": None, "TP": None}
    lang, lo_cam, lo_cam_ct = [], [], []
    if ts["co_am"]:
        am = chung.do_am_luong(v)
        r = chay_do(["-i", str(v), "-af", "silencedetect=noise=-50dB:d=0.3", "-vn", "-f", "null", "-"])
        sl = [l for l in r.splitlines() if "silence_" in l]
        (ra / "lang.txt").write_text("\n".join(sl), encoding="utf-8")
        for m in re.finditer(r"silence_start: ([\d.]+)", r):
            pass
        st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
        en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
        lang = list(zip(st, en + [dai] * (len(st) - len(en))))
        (ra / "am-luong.txt").write_text("I=%.1f LUFS\nLRA=%.1f LU\nTP=%.1f dBFS\n" % (am["I"], am["LRA"], am["TP"]), encoding="utf-8")
        if loai == "tuong-thuat":
            w = tam / "a.wav"
            ffmpeg(["-i", str(v), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(w)], han=300)
            with wave.open(str(w), "rb") as wf:
                x = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").astype("float32") / 32768
            n = 160  # 10 ms
            k = len(x) // n
            db = 20 * np.log10(np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(axis=1)) + 1e-9)
            i = 0
            while i < k:
                if db[i] < -90:
                    j = i
                    while j < k and db[j] < -90:
                        j += 1
                    if j - i >= 2 and i > 5 and j < k - 5 and db[max(0, i - 5):i].max() > -40 and db[j:j + 5].max() > -40:
                        lo_cam.append(round(i / 100, 2))
                        lo_cam_ct.append({"tu": round(i / 100, 2), "den": round(j / 100, 2), "dai": round((j - i) / 100, 2)})
                    i = j
                else:
                    i += 1
    else:
        (ra / "am-luong.txt").write_text("không có đường tiếng\n", encoding="utf-8")
    mo_ta_lo = "%d lỗ câm%s" % (len(lo_cam_ct), (": " + "; ".join("giây %.2f–%.2f (dài %.2f s)" % (x["tu"], x["den"], x["dai"]) for x in lo_cam_ct)) if lo_cam_ct else "")
    print("6/9 âm lượng: I=%s, lặng %d đoạn, %s" % (am["I"], len(lang), mo_ta_lo))
    if lo_cam_ct:
        print("  (mỗi lỗ câm là MỘT khoảng riêng; không gộp các lỗ thành một khoảng mất tiếng)")

    # --- cắt cảnh (nhịp cắt)
    r = chay_do(["-i", str(v), "-an", "-vf", "scale=135:240,select='gt(scene,0.30)',showinfo", "-f", "null", "-"])
    cat = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r)]
    moc_cat = [0.0] + cat + [dai]
    canh_dai = [round(b - a_, 2) for a_, b in zip(moc_cat, moc_cat[1:])]
    print("7/9 cắt cảnh: %d chỗ cắt, cảnh dài nhất %.1fs, ngắn nhất %.1fs" % (len(cat), max(canh_dai), min(canh_dai)))

    # --- cảnh trùng (dHash) và độ sáng/cháy trên lưới
    hs = [chung.dhash(p) for p in f1]
    nhom, bd = [], 0
    for i in range(1, len(hs) + 1):
        if i == len(hs) or chung.hamming(hs[i], hs[i - 1]) > 14:
            nhom.append((bd, i - 1))
            bd = i
    trung = []
    for x in range(len(nhom)):
        for y in range(x + 1, len(nhom)):
            if chung.hamming(hs[nhom[x][0]], hs[nhom[y][0]]) <= 6:
                trung.append({"giay_a": nhom[x][0], "giay_b": nhom[y][0]})
    chay_toi = []
    from PIL import Image
    for i, p in enumerate(f1):
        g = np.asarray(Image.open(p).convert("L"), dtype="float32")
        ch = float((g > 245).mean())
        if ch > 0.12:
            chay_toi.append({"giay": i, "loi": "cháy sáng %.0f%% điểm ảnh" % (ch * 100)})
        if g.mean() < 35:
            chay_toi.append({"giay": i, "loi": "tối bệt (độ sáng TB %.0f/255)" % g.mean()})
    print("8/9 cảnh trùng nghi ngờ: %d cặp; khung cháy/tối: %d" % (len(trung), len(chay_toi)))

    # --- vùng chữ (từ file .dung.json của skill dựng)
    vung, chu_loi = [], []
    if dung:
        boxes = []
        for t in dung.get("the", []):
            boxes.append(("the %s" % t["the"], t["hop_chu"], t["bat_dau"], True))
        for t in dung.get("canh", []):
            if t.get("hop_chu"):
                boxes.append(("canh %s" % t["canh"], t["hop_chu"], t["bat_dau"], True))
        for t in dung.get("phu_de", []):
            boxes.append(("phu de cau %s" % t["cau"], t["hop_chu"], t["bat_dau"], False))
        ymax = int(0.635 * chung.H)
        for ten_b, b, t0, the in boxes:
            sai = []
            if b["x0"] < 60:
                sai.append("mép trái %d < 60" % b["x0"])
            if b["x1"] > 920:
                sai.append("mép phải %d > 920" % b["x1"])
            if the and b["y1"] > ymax:
                sai.append("đáy %d > %d (0,635 chiều cao)" % (b["y1"], ymax))
            if not the and (b["y0"] < 150 or b["y1"] > 1480):
                sai.append("ngoài y 150–1480")
            vung.append("%s @%.1fs: x %d–%d, y %d–%d %s" % (ten_b, t0, b["x0"], b["x1"], b["y0"], b["y1"], ("SAI: " + "; ".join(sai)) if sai else "ok"))
            if sai:
                chu_loi.append({"vi_tri": ten_b, "giay": t0, "loi": "; ".join(sai)})
    # --- chữ THẬT có trên khung hình không (đo bằng điểm ảnh, không tin sổ dựng): mỗi cụm phụ đề ở giữa cụm, nhãn tiêu đề ở đầu/giữa/cuối
    chu_mat = []
    if dung and (dung.get("phu_de") or dung.get("tieu_de")):
        print("8b/9 soát chữ thật trên khung hình (%d cụm phụ đề%s)..." % (len(dung.get("phu_de", [])), ", nhãn tiêu đề" if dung.get("tieu_de") else ""))
        try:
            kq_chu = chung.kiem_chu_tren_video(v, chung.muc_chu_tu_dung_json(dict(dung, thoi_luong=dai)), ra)
        except Exception as e:
            kq_chu = None
            vung.append("CHƯA ĐO ĐƯỢC chữ thật trên khung hình: %s: %s" % (type(e).__name__, str(e)[:200]))
        for x in kq_chu or []:
            if x["ok"]:
                vung.append("chữ thật %s @%.1fs: CÓ (khớp sáng %s, tối %s)" % (x["ten"], x["giay"], x["sang"], x["toi"]))
            else:
                vung.append("chữ thật %s @%.1fs: THIẾU CHỮ TRÊN KHUNG HÌNH (%s)" % (x["ten"], x["giay"], x["vi_sao"]))
                chu_mat.append({"vi_tri": x["ten"], "giay": x["giay"], "loi": x["vi_sao"]})
        if chu_mat:
            print("  !! THIẾU CHỮ trên %d/%d chỗ đo, xem vung-chu.txt" % (len(chu_mat), len(kq_chu)))
    (ra / "vung-chu.txt").write_text("\n".join(vung) or "không có hộp chữ ghi lại (không có .dung.json)", encoding="utf-8")

    # --- điểm máy gợi ý
    dm = {}

    def dat(ma, d, vi_sao):
        dm[ma] = {"diem": max(0, min(10, d)), "vi_sao": vi_sao}
    k1, vs = 10, []
    if abs(ts["w"] / max(1, ts["h"]) - 9 / 16) > 0.01:
        k1, vs = 0, ["không phải 9:16"]
    else:
        if (ts["w"], ts["h"]) != (1080, 1920):
            k1 -= 3; vs.append("cỡ %dx%d" % (ts["w"], ts["h"]))
        if abs(ts["fps"] - 30) > 0.05:
            k1 -= 3; vs.append("fps %.2f ≠ 30" % ts["fps"])
        if ts["sample_rate"] != 48000:
            k1 -= 3; vs.append("sample rate %s ≠ 48000" % ts["sample_rate"])
        if ts["codec"] != "h264" or ts["pix_fmt"] != "yuv420p":
            k1 -= 3; vs.append("codec/pix_fmt %s/%s" % (ts["codec"], ts["pix_fmt"]))
    dat("K1", k1, "; ".join(vs) or "1080x1920, 30 fps, h264, yuv420p, 48 kHz")
    muc = (dung or {}).get("ke_hoach")
    if loai == "the-chu":
        out = 0 if 8 <= dai <= 25 else min(abs(dai - 8), abs(dai - 25))
        dat("K2", 10 if out == 0 else 7 if out < 1 else 3 if out < 3 else 0, "dài %.1fs, khoảng cho phép 8–25s" % dai)
    else:
        dat("K2", 10 if 8 <= dai <= 75 else 3, "dài %.1fs (so với yêu cầu đầu bài: mô hình tự đối chiếu và hạ điểm nếu lệch >10%%)" % dai)
    bad_f = [d for d in dung_h if d[1] - d[0] >= 0.5]
    bad_b = [d for d in den_k if d[0] > 0.8 and d[1] < dai - 0.8]
    dat("K3", 10 - 3 * (len(bad_f) + len(bad_b)), "đứng hình ≥0,5s: %s; khung đen giữa video: %s" % (bad_f or "không", bad_b or "không"))
    ngan = [c for c in canh_dai if c < 0.5]
    le = [d for d in dung_h if 0.12 <= d[1] - d[0] < 0.5]
    vp = len(ngan) + len(le) + (len(lap_le) if loai != "chill-tua-cham" else 0) + (1 if (ty_lap > 0.08 and loai != "chill-tua-cham") else 0)
    dat("K4", 0 if vp >= 4 else 10 - 2 * vp, "đoạn <0,5s: %d; đứng lẻ 0,12–0,5s: %d; khung lặp lẻ giữa chuyển động: %d (giây %s); khung lặp %.1f%%%s" % (
        len(ngan), len(le), len(lap_le), ", ".join("%.1f" % t for t in lap_le[:8]) or "-", ty_lap * 100, " (chill: xét ở S2)" if loai == "chill-tua-cham" else ""))
    if am["I"] is not None:
        dv = abs(am["I"] + 14)
        if am["TP"] > 0 or dv > 4:
            k5 = 0
        elif dv <= 1:
            k5 = 10 if am["TP"] <= -1.0 else 8
        else:
            k5 = 7 if dv <= 2 else 4
        dat("K5", k5, "I=%.1f LUFS, TP=%.1f dBFS" % (am["I"], am["TP"]))
    else:
        dat("K5", 0, "không có đường tiếng")
    dat("K6", 10 - 3 * len(lo_cam) - 2 * len([s for s in lang if s[1] - s[0] > 0.8]), "%s (mỗi lỗ là một khoảng riêng); lặng >0,8s: %d" % (mo_ta_lo if lo_cam_ct else "0 lỗ câm giữa lời", len([s for s in lang if s[1] - s[0] > 0.8])))
    dat("K7", 10 - 5 * len(dinh), "đỉnh nháy sáng: %s" % (dinh or "không"))
    if dung:
        dat("C2", 10 - 2 * len(chu_loi) - 3 * len(chu_mat), "%d hộp chữ sai vùng an toàn; %d chỗ THIẾU CHỮ THẬT trên khung hình (xem vung-chu.txt)" % (len(chu_loi), len(chu_mat)))
        if chu_mat:
            dat("C4", 10 - 5 * len(chu_mat), "THIẾU CHỮ trên khung hình ở giây %s (vung-chu.txt): người xem không đọc được; chấm điểm theo cái THẤY trên ảnh lưới, không theo sổ dựng" % ", ".join(
                "%.1f" % x["giay"] for x in chu_mat[:8]))
    if loai == "the-chu":
        sai = [i for i, c in enumerate(canh_dai) if c > 6 or c < 0.7]
        dat("N1", 10 - 2 * len(sai), "cảnh dài nhất %.1fs, ngắn nhất %.1fs" % (max(canh_dai), min(canh_dai)))
    elif loai == "tuong-thuat":
        sai = [c for c in canh_dai if c > 4.2 or c < 0.7]
        dat("N1", 10 - 2 * len(sai), "cảnh dài nhất %.1fs (≤4s), ngắn nhất %.1fs" % (max(canh_dai), min(canh_dai)))
    else:
        sai = [c for c in canh_dai if c > 10 or c < 1.0]
        dat("N1", 10 - 2 * len(sai), "cảnh dài nhất %.1fs, ngắn nhất %.1fs" % (max(canh_dai), min(canh_dai)))
    dat("N3", 10 - 2 * len(trung), "cặp cảnh nghi trùng: %s" % (trung or "không"))
    if loai == "chill-tua-cham" and dung:
        net = [c.get("ty_le_net_chan") for c in dung.get("canh", []) if c.get("ty_le_net_chan") is not None]
        if net:
            m = min(net)
            dat("S4", 10 if m >= 0.8 else 5 if m >= 0.6 else 2, "độ nét vùng chuyển động thấp nhất %.0f%% so với tốc độ thường (đo bằng Laplacian)" % (m * 100))
        slow = [c for c in dung.get("canh", []) if c["toc"] < 0.99]
        if slow:
            dat("S3", 10, "tốc độ đúng kế hoạch (script tính độ dài từ toc): %s" % ", ".join("%.2gx" % c["toc"] for c in slow))
            nsx = [c for c in slow if c["noi_suy"] not in ("khong-can",)]
            dat("S2", 10 if not nsx and ty_lap <= 0.08 else 6 if ty_lap <= 0.25 else 2,
                "khung lặp toàn video %.1f%%; cảnh chậm có nội suy/lặp khung: %d" % (ty_lap * 100, len(nsx)))
    # --- tiêu chí KHÔNG ÁP DỤNG do MÁY xác nhận: mô hình mới được ghi diem=null cho đúng các mã này (kiem-soat.py đối chiếu với do.json)
    kad = {}
    kh_ = doc_ke_hoach(dung, du_an)
    if kh_ is not None and not kh_.get("nhac"):
        kad["M1"] = "kế hoạch không có khối nhac: video không có nhạc nền, không có gì để trộn với lời"
        kad["M2"] = "kế hoạch không có khối nhac: không có nhạc để chọn"
    if loai in ("tuong-thuat", "the-chu", "chill-tua-cham"):
        kq_ng, mo_ta_ng = khong_thay_nguoi(v, dai)
        print("  dò người trên video: %s" % mo_ta_ng)
        if kq_ng is True:
            kad["N5"] = mo_ta_ng + ": không có động tác người để chấm"
            if loai == "tuong-thuat":
                kad["R5"] = mo_ta_ng + ": không có người để cắt 9:16 bám theo"
    bang = {"loai": loai, "video": str(v), "ky_thuat": ts, "dai": dai, "so_khung": tong_khung, "dung_hinh": dung_h, "khung_den": den_k,
            "khung_lap_ti_le": round(ty_lap, 4), "nhay_sang_giay": dinh, "am_luong": am, "lang": lang, "lo_cam_giay": lo_cam, "lo_cam": lo_cam_ct, "lang_chi_tiet": [{"tu": a_, "den": b_, "dai": round(b_ - a_, 2)} for a_, b_ in lang],
            "diem_cat_giay": [round(c, 2) for c in cat], "do_dai_canh": canh_dai, "canh_trung_nghi": trung, "chay_toi": chay_toi,
            "hop_chu_sai": chu_loi, "chu_thieu": chu_mat, "khong_ap_dung": kad, "diem_may": dm, "anh_luoi_1fps": [str(Path(p).name) for p in luoi], "anh_luoi_dau": [str(Path(p).name) for p in luoi_dau]}
    ghi_json(ra / "do.json", bang)
    mau = {"video": str(v), "loai": loai, "so_anh_luoi_da_xem": len(luoi) + len(luoi_dau),
           "tieu_chi": {ma: ({"diem": None, "ghi_chu": "KHÔNG ÁP DỤNG (máy xác nhận): " + kad[ma], "loi": []} if ma in kad else
                             {"diem": dm.get(ma, {}).get("diem"), "ghi_chu": "", "loi": []}) for ma in TIEU_CHI[loai]},
           "loai_thang": [], "viec_phai_sua": []}
    if lo_cam_ct:
        mau["ghi_chu_may"] = {"K6_M3_lo_cam": mo_ta_lo + ". Mỗi lỗ là MỘT khoảng riêng (không phải một khoảng mất tiếng liên tục từ lỗ đầu đến lỗ cuối); chấm K6, M3 theo từng lỗ này."}
    ghi_json(ra / "soat-mau.json", mau)
    shutil.rmtree(tam, ignore_errors=True)
    print("9/9 XONG. Thư mục: %s" % ra)
    print("Điểm máy gợi ý:", ", ".join("%s=%s" % (k, x["diem"]) for k, x in dm.items()))
    for ma, ly in kad.items():
        print("KHÔNG ÁP DỤNG %s (máy xác nhận): %s -> soat-mau.json đã ghi sẵn diem=null; chỉ giữ null nếu ảnh lưới đúng như vậy, thấy ngược lại thì chấm số." % (ma, ly))
    print("BƯỚC TIẾP: MỞ TỪNG ẢNH %s và %s (đủ %d ảnh: %s) bằng công cụ xem ảnh, rồi chép %s thành %s, điền điểm 0–10 và lỗi theo giây, đặt so_anh_luoi_da_xem = %d, rồi chạy: %s" % (
        ra / "luoi-1fps-NN.jpg", ra / "luoi-dau-NN.jpg", len(luoi) + len(luoi_dau), ", ".join(Path(p).name for p in luoi + luoi_dau), ra / "soat-mau.json", ra / "soat.json",
        len(luoi) + len(luoi_dau), chung.lenh("kiem-soat.py", ra / "soat.json", "--du-an", du_an)))


if __name__ == "__main__":
    chung.bat_loi(main)
