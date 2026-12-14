# -*- coding: utf-8 -*-
"""Bóc lời có mốc giây từng từ bằng faster-whisper (CPU, tiếng Việt), bắt câu bịa ở đoạn chỉ có nhạc/gió.

    python boc-loi.py <tên-clip> [<tên-clip> ...] [--model small|medium] [--du-an D] [--ep]
    python boc-loi.py --tat-ca                    mọi clip trong so-source.csv có co_tieng_noi là co hoặc nghi

Chỉ MỘT tiến trình whisper mỗi lúc (có khoá). Kết quả: phan-tich/<tên>.loi.json
"""
import argparse
import os
import re
import wave
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, ffmpeg

CAU_BIA = ["đăng ký kênh", "đăng kí kênh", "subscribe", "ghiền mì gõ", "cảm ơn các bạn đã xem", "hẹn gặp lại các bạn trong",
           "like và share", "bấm đăng ký", "xin chào các bạn", "amara.org", "phụ đề"]


def am_thanh_16k(f, ra):
    ffmpeg(["-i", str(f), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(ra)], han=600)


def doc_wav(p):
    import numpy as np
    with wave.open(str(p), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768


def loc_giong(x, sr=16000):
    """Lọc dải 300–3400 Hz bằng FFT (thay highpass) để đo tiếng nói, bỏ gió."""
    import numpy as np
    sp = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    sp[(f < 300) | (f > 3400)] = 0
    return np.fft.irfft(sp, len(x))


def db_doan(y, tu, den, sr=16000):
    import numpy as np
    a, b = int(max(0, tu) * sr), int(max(tu + 0.05, den) * sr)
    seg = y[a:b]
    if len(seg) < 100:
        return -99.0
    return float(20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9))


def lap_tu(ds, n=3):
    dem, truoc = 1, None
    for t in ds:
        tl = t.lower().strip(".,!?")
        if tl and tl == truoc:
            dem += 1
            if dem >= n:
                return True
        else:
            dem, truoc = 1, tl
    return False


def chay_clip(model, ten, du_an, ten_model):
    f = chung.ban_xem_nhe(du_an, ten)       # tiếng lấy từ bản xem nhẹ (cùng mốc giây với clip gốc, tệp nhỏ hơn nhiều)
    tam = du_an / "tam"
    wav = tam / (ten + ".16k.wav")
    ts = chung.thong_so(f)
    if not ts["co_am"]:
        out = {"clip": ten, "model": ten_model, "thoi_luong": ts["dai"], "co_loi_noi": False, "cau": [], "ghi_chu": "clip không có đường tiếng"}
        chung.ghi_json(du_an / "phan-tich" / (ten + ".loi.json"), out)
        print("  %s: không có đường tiếng, ghi file trống" % ten)
        return out
    am_thanh_16k(f, wav)
    x = doc_wav(wav)
    y = loc_giong(x)
    # đưa mảng số thẳng cho whisper (không để faster-whisper tự giải mã bằng PyAV: bản PyAV mới hay lệch phiên bản)
    seg_iter, info = model.transcribe(x.astype("float32"), language="vi", word_timestamps=True, vad_filter=True,
                                      vad_parameters={"min_silence_duration_ms": 400}, condition_on_previous_text=False,
                                      beam_size=5, no_speech_threshold=0.6)
    cau = []
    for i, s in enumerate(seg_iter, 1):
        tu = [{"w": (w.word or "").strip(), "tu": round(w.start, 2), "den": round(w.end, 2), "p": round(w.probability, 2)}
              for w in (s.words or []) if (w.word or "").strip()]
        chu = (s.text or "").strip()
        ly = []
        db = db_doan(y, s.start, s.end)
        if s.no_speech_prob > 0.6:
            ly.append("no_speech_prob=%.2f (>0.6)" % s.no_speech_prob)
        if db < -45:
            ly.append("am-phang (%.0f dB trong dải giọng nói)" % db)
        if lap_tu([t["w"] for t in tu]):
            ly.append("lap-tu (một từ lặp từ 3 lần liền)")
        if s.compression_ratio > 2.4:
            ly.append("nen-cao (compression_ratio=%.1f, dấu hiệu lặp vô nghĩa)" % s.compression_ratio)
        if any(c in chu.lower() for c in CAU_BIA) and (s.avg_logprob < -0.5 or s.no_speech_prob > 0.3 or db < -38):
            ly.append("cau-bia-mau (câu hay bị whisper bịa ở đoạn chỉ có nhạc/gió)")
        cung = [l for l in ly if not l.startswith("no_speech") or s.avg_logprob < -0.7]
        nghi_bia = bool(cung)
        cau.append({"id": "%s#%d" % (ten, i), "so": i, "tu": round(s.start, 2), "den": round(s.end, 2), "chu": chu,
                    "tu_chi_tiet": tu, "db_giong": round(db, 1), "do_tin_cay": round(s.avg_logprob, 2),
                    "nghi_bia": nghi_bia, "ly_do_nghi_bia": ly if nghi_bia else [],
                    "tu_nghi_van": [t["w"] for t in tu if t["p"] < 0.5]})
    thuc = [c for c in cau if not c["nghi_bia"] and len(c["tu_chi_tiet"]) >= 3]
    out = {"clip": ten, "model": ten_model, "ngon_ngu": info.language, "thoi_luong": round(ts["dai"], 1), "co_loi_noi": bool(thuc),
           "so_cau": len(cau), "so_cau_nghi_bia": sum(c["nghi_bia"] for c in cau), "cau": cau,
           "ghi_chu": "Whisper hay ghi sai từ lạ. Câu có nghi_bia=true KHÔNG được dùng. Từ trong tu_nghi_van phải hỏi người dùng xác nhận trước khi in lên hình."}
    chung.ghi_json(du_an / "phan-tich" / (ten + ".loi.json"), out)
    wav.unlink(missing_ok=True)
    print("  %s: %d câu (%d nghi bịa), có lời nói thật: %s" % (ten, len(cau), out["so_cau_nghi_bia"], "CÓ" if out["co_loi_noi"] else "KHÔNG"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="*")
    ap.add_argument("--model", default="small", choices=["small", "medium"])
    ap.add_argument("--du-an")
    ap.add_argument("--tat-ca", action="store_true")
    ap.add_argument("--ep", action="store_true", help="bóc cả clip mà sổ ghi co_tieng_noi=khong")
    ap.add_argument("--toi-da", type=int, default=4, help="chỉ bóc tối đa N clip mỗi lượt (mặc định 4); phần còn lại chạy lệnh lần sau")
    ap.add_argument("--lam-lai", action="store_true", help="bóc lại cả clip đã có loi.json")
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    ds = list(a.clips)
    if a.tat_ca:
        import quet_so
        ds = [r["ten"] for r in quet_so.doc(du_an) if r.get("co_tieng_noi") in ("co", "nghi")]
    if not ds:
        raise Loi("Không có clip nào để bóc lời. Đưa tên clip (cột ten trong so-source.csv) hoặc dùng --tat-ca.")
    da = [t for t in ds if (du_an / "phan-tich" / (t + ".loi.json")).exists()]
    if not a.lam_lai:
        ds_can = [t for t in ds if t not in da]
    else:
        ds_can = ds
    if da and not a.lam_lai:
        print("Bỏ qua %d clip đã có loi.json: %s" % (len(da), ", ".join(da)))
    lo, con = ds_can[:a.toi_da], ds_can[a.toi_da:]
    if lo:
        chung.can_thu_vien("numpy", "faster_whisper")
        from faster_whisper import WhisperModel
        with chung.khoa("whisper"):
            print("Nạp model %s (lần đầu tự tải, vài trăm MB) ..." % a.model)
            chung.bao_dam_model(a.model)
            model = WhisperModel(a.model, device="cpu", compute_type="int8", download_root=str(chung.NHA / "models"))
            for ten in lo:
                chay_clip(model, ten, du_an, a.model)
    if con:
        print("CÒN %d CLIP CHƯA BÓC LỜI (chạy lại đúng lệnh này): %s" % (len(con), ", ".join(con)))
    print("XONG. Chưa dùng được ngay: mở phan-tich/<tên>.loi.json xem câu nghi bịa; rồi chạy luoi.py để xem hình.")


if __name__ == "__main__":
    chung.bat_loi(main)
