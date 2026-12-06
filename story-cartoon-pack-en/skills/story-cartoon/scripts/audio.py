# -*- coding: utf-8 -*-
"""audio.py - ghép giọng, chuẩn bị nhạc của người dùng, tự hạ nhạc khi có giọng, biên độ giọng cho chuyển động. / Voice track, user's music, ducking, voice envelope.

KHÔNG tạo nhạc AI, KHÔNG hiệu ứng âm thanh: chỉ dùng tệp nhạc bạn đưa vào nhac/. / No AI music, no sound effects: only the music file you supply.
Âm lượng tổng -14 LUFS được chỉnh ở bước ffmpeg cuối (render.py). / The -14 LUFS target is applied in the final ffmpeg step (render.py).
"""
import numpy as np

import chung
from chung import _, Loi

SR = 48000


def _rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x)) + 1e-12) + 1e-9)


def giong_ghep(starts, wavs, tong):
    """Đặt giọng từng cảnh vào đúng giây của nó. -> mảng mono float32 dài tong giây (48 kHz)."""
    buf = np.zeros(int(tong * SR) + SR, dtype=np.float32)
    for st, w in zip(starts, wavs):
        if not w:
            continue
        a, sr = chung.doc_wav(w)
        if sr != SR:
            raise Loi(_("%s không phải 48 kHz (chạy voice.py để chuẩn hoá).", "%s is not 48 kHz (run voice.py to normalise).") % w)
        i = int(st * SR)
        buf[i:i + len(a)] += a[:max(0, len(buf) - i)]
    return buf[:int(tong * SR)]


def bien_do(wav, dai_s, fps=30):
    """Biên độ giọng 0..1 mỗi 1/fps giây từ đầu tệp (làm mượt) - dùng cho nhân vật nhún/thở theo giọng."""
    a, sr = chung.doc_wav(wav)
    h = int(sr / fps)
    n = int(dai_s * fps) + 1
    e = np.zeros(n, dtype=np.float32)
    m = min(n, len(a) // h)
    if m > 0:
        e[:m] = np.sqrt(np.mean(np.square(a[:m * h].reshape(m, h)), axis=1))
    ref = np.percentile(e[e > 1e-4], 95) if np.any(e > 1e-4) else 1.0
    e = np.clip(e / (ref + 1e-9), 0, 1)
    k = np.array([0.25, 0.5, 0.25], dtype=np.float32)
    e = np.convolve(e, k, mode="same")
    return [round(float(v), 3) for v in e]


def nhac_chuan_bi(tep, tong, tmp):
    """Giải mã nhạc -> 48 kHz stereo, lặp có crossfade nếu ngắn, cắt nếu dài, vào/ra dần. -> (mảng (n,2) float32, thông tin)."""
    w = tmp / "_nhac48.wav"
    chung.ffmpeg(["-i", tep, "-ar", SR, "-ac", 2, "-c:a", "pcm_s16le", w], han=240)
    import wave
    with wave.open(str(w), "rb") as f:
        raw = f.readframes(f.getnframes())
    a = (np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0).reshape(-1, 2)
    w.unlink(missing_ok=True)
    dai0 = len(a) / SR
    n = int(tong * SR)
    lap = 0
    if len(a) < 2 * SR:
        raise Loi(_("Bài nhạc '%s' quá ngắn (%.1f s).", "The music track '%s' is too short (%.1f s).") % (tep, dai0))
    if len(a) >= n:
        out = a[:n].copy()
    else:
        xf = int(1.2 * SR)
        out = a.copy()
        t = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
        gi, go = np.sin(t * np.pi / 2), np.cos(t * np.pi / 2)
        while len(out) < n:
            out = np.concatenate([out[:-xf], out[-xf:] * go + a[:xf] * gi, a[xf:]])
            lap += 1
        out = out[:n].copy()
    fi, fo = int(0.8 * SR), int(min(2.5, tong / 3) * SR)
    out[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    return out, {"dai_goc_s": round(dai0, 1), "lap_lai": lap}


def tron(ra, tong, voice, nhac, to_nho=1.0, ha_db=10.0):
    """Trộn giọng (mono) + nhạc (stereo) -> ra (WAV 48 kHz stereo). Nhạc tự hạ ha_db khi có giọng. Trả số đo."""
    n = int(tong * SR)
    v = np.zeros(n, dtype=np.float32)
    v[:min(n, len(voice))] = voice[:n]
    info = {}
    hoat = np.abs(v) > 0
    if np.any(hoat):
        # giọng về cùng mức: RMS khi đang nói ~ -18 dBFS
        h = 960
        m = n // h
        e = 20 * np.log10(np.sqrt(np.mean(np.square(v[:m * h].reshape(m, h)), axis=1)) + 1e-9)
        act = e > (e.max() - 35)
        rms_nc = _rms_db(np.concatenate([v[i * h:(i + 1) * h] for i in np.where(act)[0]])) if act.any() else -30
        g = 10 ** ((-18 - rms_nc) / 20)
        v = np.clip(v * g, -1, 1)
        info["giong_rms_db"] = round(float(rms_nc + 20 * np.log10(g)), 1)
        # đường bao hạ nhạc: vào nhanh 60 ms, ra chậm 450 ms
        env = np.zeros(m, dtype=np.float32)
        ea, er = 1 - np.exp(-0.02 / 0.06), 1 - np.exp(-0.02 / 0.45)
        cur = 0.0
        for i in range(m):
            tgt = 1.0 if act[i] else 0.0
            cur += (tgt - cur) * (ea if tgt > cur else er)
            env[i] = cur
        env_n = np.interp(np.arange(n), (np.arange(m) + 0.5) * h, env).astype(np.float32)
    else:
        env_n = np.zeros(n, dtype=np.float32)
    if nhac is None:
        mix = np.stack([v, v], axis=1)
        info["nhac"] = False
    else:
        rm = _rms_db(nhac)
        base = 10 ** ((-22 - rm) / 20) * float(to_nho)
        sup = 10 ** (-float(ha_db) / 20)
        gain = base * (1 - env_n * (1 - sup))
        mu = nhac[:n] * gain[:, None]
        mix = mu + np.stack([v, v], axis=1)
        info["nhac"] = True
        info["nhac_rms_db_tu_do"] = round(float(-22 + 20 * np.log10(max(to_nho, 1e-3))), 1)
        info["nhac_ha_db_khi_co_giong"] = float(ha_db)
        if np.any(hoat):
            kv = env_n > 0.9
            if kv.any():
                info["chenh_giong_nhac_db"] = round(float(_rms_db(v[kv]) - _rms_db(mu[kv])), 1)
    pk = float(np.max(np.abs(mix)) + 1e-9)
    if pk > 0.98:
        mix = mix * (0.98 / pk)
    w16 = (np.clip(mix, -1, 1) * 32767).astype("<i2")
    import wave
    with wave.open(str(ra), "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes(w16.tobytes())
    return info
