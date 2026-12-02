# -*- coding: utf-8 -*-
"""OmniVoice worker (runs INSIDE the "Tao giong" app's Python, or on a Google Colab GPU VM; not in the pack's venv). Called by giong.py --che-do omnivoice / colab.
Free, runs on your computer, nothing is sent out. Clones the voice of ONE short sample and reads each sentence with it.

  python omnivoice-gen.py --job job.json
job.json: {"mau": "<24 kHz mono wav>", "mau_txt": "<what the sample says, or ''>", "lang": "vi"|"en", "seed": 123, "ui": "vi"|"en",
           "items": [{"out": "<raw wav>", "text": "..."}], "tam": "<temp folder>"}
Prints progress lines, then "OK" (or an error line and exit 1). Result files are raw 24 kHz mono wav; giong.py polishes them.
"""
import json
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np

SR = 24000
CFG = dict(num_step=24, guidance_scale=2.0, t_shift=0.1, class_temperature=0.0, position_temperature=5.0,
           denoise=True, preprocess_prompt=True, postprocess_output=True)   # the setting used for real videos
UI = "vi"


def T(vi, en):
    return en if UI == "en" else vi


CS = "không một hai ba bốn năm sáu bảy tám chín".split()


def doc_wav(p):
    with wave.open(str(p), "rb") as w:
        sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a, sr


def ghi_wav(p, a, sr=SR):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- Vietnamese digits -> words
def _ba(n, du):
    tr, ch, dv = n // 100, (n // 10) % 10, n % 10
    k = []
    if tr or du:
        k.append(CS[tr] + " trăm")
    if ch > 1:
        k.append(CS[ch] + " mươi")
    elif ch == 1:
        k.append("mười")
    elif (tr or du) and dv:
        k.append("lẻ")
    if dv:
        k.append("mốt" if ch > 1 and dv == 1 else "lăm" if ch >= 1 and dv == 5 else "tư" if ch > 1 and dv == 4 else CS[dv])
    return " ".join(k)


def doc_so(n):
    if n == 0:
        return "không"
    k, du = [], False
    for gt, ten in ((10 ** 9, "tỷ"), (10 ** 6, "triệu"), (10 ** 3, "nghìn")):
        q, n = divmod(n, gt)
        if q:
            k.append(_ba(q, du) + " " + ten)
            du = True
    if n or not k:
        k.append(_ba(n, du))
    return " ".join(" ".join(k).split())


def so_thanh_chu(s):
    s = re.sub(r"\b(\d{1,3}(?:\.\d{3})+)\b", lambda m: m.group(1).replace(".", ""), s)
    s = re.sub(r"(\d+)\s*%", lambda m: m.group(1) + " phần trăm", s)
    s = re.sub(r"(\d+),(\d+)", lambda m: doc_so(int(m.group(1))) + " phẩy " + " ".join(CS[int(c)] for c in m.group(2)), s)
    s = re.sub(r"\d{5,}", lambda m: " ".join(CS[int(c)] for c in m.group(0)), s)
    return re.sub(r"\d+", lambda m: doc_so(int(m.group(0))), s)


def chu_doc(text, lang):
    s = re.sub(r"[“”\"*]", "", text)
    if lang == "vi":
        s = so_thanh_chu(s)
    s = " ".join(s.split())
    return s[:1].upper() + s[1:]


# ---------------------------------------------------------------- sample: cut at pauses + fade
def db_khung(a, sr, hop_s=0.01):
    hop = int(sr * hop_s)
    n = len(a) // hop
    rms = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-7
    return 20 * np.log10(rms)


def cho_ngung(a, sr):
    """Silences >= 0.2 s (threshold 35 dB under the peak, raised for noisy recordings). Returns [(start, end)] in seconds."""
    db = db_khung(a, sr)
    if len(db) == 0:
        return []
    p10, p95 = np.percentile(db, 10), np.percentile(db, 95)
    lang = db < max(p95 - 35, p10 + 0.3 * (p95 - p10))
    ds, bd = [], None
    for i, x in enumerate(np.append(lang, False)):
        if x and bd is None:
            bd = i
        if not x and bd is not None:
            if i - bd >= 20:
                ds.append((bd / 100, i / 100))
            bd = None
    return ds


def chon_doan(a, sr, ngung):
    """Best 8-14 s span that starts and ends inside a pause (long recording, no transcript)."""
    dai = len(a) / sr
    mocs = [(0.0, 0.0)] + ngung + [(dai, dai)]
    ung = []
    for i, (s0, s1) in enumerate(mocs):
        bd = max(s0, s1 - 0.25)
        for e0, e1 in mocs[i + 1:]:
            kt = min(e1, e0 + 0.3)
            d = kt - bd
            if d < 8:
                continue
            if d > 14:
                break
            giua = [n for n in ngung if n[0] > s1 and n[1] < e0]
            im_dai = sum(n[1] - n[0] for n in giua if n[1] - n[0] > 0.8)
            ung.append((-0.3 * abs(d - 11) + min(s1 - s0, 0.7) + 1.5 * min(e1 - e0, 0.7) - 3 * im_dai, bd, kt))
    ung.sort(reverse=True)
    return (ung[0][1], ung[0][2]) if ung else None


def cat_mau(a, sr, bd, kt):
    b = a[int(bd * sr):int(kt * sr)].copy()
    fi, fo = int(0.05 * sr), int(0.12 * sr)
    if len(b) > fi + fo:
        b[:fi] *= np.linspace(0, 1, fi)
        b[-fo:] *= np.linspace(1, 0, fo)
    return b


def lam_mau(src, txt, tam):
    """-> (path of the sample to clone from, seconds). Raises SystemExit with a clear message when unusable."""
    a, sr = doc_wav(src)
    dai = len(a) / sr
    if dai < 6:
        sys.exit(T("LỖI: mẫu giọng chỉ %.1f giây, cần 10-20 giây nói liền.", "ERROR: the voice sample is only %.1f s, it needs 10-20 s of continuous speech.") % dai)
    ngung = cho_ngung(a, sr)
    if dai > 22:
        if txt:
            sys.exit(T("LỖI: mẫu dài %.0f giây nhưng mẫu chỉ có lời 10-20 giây. Cắt mẫu còn 10-20 giây (bắt đầu và kết thúc ở chỗ nghỉ) rồi chạy lại.",
                       "ERROR: the sample is %.0f s but the sample text covers only 10-20 s: cut the sample to 10-20 s (start and end in a pause) and run again.") % dai)
        d = chon_doan(a, sr, ngung)
        if not d:
            sys.exit(T("LỖI: không tìm được đoạn 8-14 giây bắt đầu và kết thúc ở chỗ nghỉ trong bản thu dài.", "ERROR: no 8-14 s span between pauses found in the long recording."))
        bd, kt = d
    else:
        # trim to the pauses around the speech: start inside the leading pause, end inside the trailing pause
        db = db_khung(a, sr)
        on = np.where(db > np.percentile(db, 95) - 35)[0]
        bd = max(0.0, on[0] * 0.01 - 0.2)
        kt = min(dai, (on[-1] + 1) * 0.01 + 0.3)
    b = cat_mau(a, sr, bd, kt)
    p = Path(tam) / "mau-cat.wav"
    ghi_wav(p, b, sr)
    return p, len(b) / sr


def cat_lang_thua(a, sr):
    """Trim the generated hiss before the first word and after the last (24 dB under the loud part), keep 0.10 s / 0.15 s."""
    db = db_khung(a, sr)
    if len(db) < 3:
        return a
    on = np.where(db > np.percentile(db, 95) - 24)[0]
    if len(on) == 0:
        return a
    b = a[max(0, int((on[0] * 0.01 - 0.10) * sr)):min(len(a), int(((on[-1] + 1) * 0.01 + 0.15) * sr))].copy()
    fi, fo = int(0.008 * sr), int(0.04 * sr)
    if len(b) > fi + fo:
        b[:fi] *= np.linspace(0, 1, fi)
        b[-fo:] *= np.linspace(1, 0, fo)
    return b


def main():
    global UI
    job = json.loads(Path(sys.argv[sys.argv.index("--job") + 1]).read_text(encoding="utf-8"))
    UI = job.get("ui", "vi")
    import torch
    from omnivoice import OmniVoice, OmniVoiceGenerationConfig
    tam = Path(job["tam"])
    tam.mkdir(parents=True, exist_ok=True)
    mau, giay = lam_mau(job["mau"], (job.get("mau_txt") or "").strip(), tam)
    print(T("Mẫu giọng dùng: %.1f giây", "Voice sample used: %.1f s") % giay)
    dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    t0 = time.time()
    print(T("Đang nạp bộ giọng trên %s (lần đầu máy tải khoảng 3 GB)...", "Loading the voice model on %s (first time downloads about 3 GB)...") % dev)
    m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev, dtype=torch.float16 if dev == "cuda" else torch.float32)   # fp16 on an NVIDIA GPU (Colab T4)
    ref = (job.get("mau_txt") or "").strip() or None
    if ref is None:
        print(T("Chưa có lời mẫu (mau.txt): nạp bộ nghe chữ để tự nghe mẫu (lần đầu tải thêm khoảng 1,6 GB)...", "No sample text (sample.txt): loading the speech-to-text model to listen to the sample (first time downloads about 1.6 GB more)..."))
        m.load_asr_model()
    prompt = m.create_voice_clone_prompt(ref_audio=str(mau), ref_text=ref)
    print(T("Bộ giọng sẵn sàng sau %.0f giây.", "Voice model ready after %.0f s.") % (time.time() - t0))
    items = job["items"]
    lang = job.get("lang", "vi")
    for i, it in enumerate(items, 1):
        t1 = time.time()
        txt = chu_doc(it["text"], lang)
        torch.manual_seed(int(job.get("seed", 0)) + i)
        au = m.generate(text=txt, language=("en" if lang == "en" else "vi"), voice_clone_prompt=prompt,
                        generation_config=OmniVoiceGenerationConfig(**CFG))
        a = au[0] if isinstance(au, (list, tuple)) else au
        a = a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)
        a = np.clip(np.squeeze(a).astype(np.float32), -1, 1)
        sr = int(getattr(m, "sampling_rate", None) or getattr(m, "sample_rate", None) or SR)
        ghi_wav(it["out"], cat_lang_thua(a, sr), sr)
        print(T("  câu %d/%d: %.1f giây giọng, mất %.0f giây", "  sentence %d/%d: %.1f s of voice, took %.0f s") % (i, len(items), len(a) / sr, time.time() - t1))
    print("OK")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        print("%s %s: %s" % (T("LỖI", "ERROR"), type(e).__name__, e))
        sys.exit(1)
