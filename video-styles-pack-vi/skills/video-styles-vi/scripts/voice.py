# -*- coding: utf-8 -*-
"""Tạo/chuẩn bị giọng đọc: mỗi cảnh một tệp giong/cau-NN.wav (48 kHz, mono, 16 bit). / Make or prepare the voice: one file per scene.

Chế độ / modes (--che-do / --mode):
  own        BẠN TỰ THU (khuyên dùng, nhất là khi kênh kiếm tiền): mỗi cảnh một tệp cau-NN.(wav|mp3|m4a) HOẶC một bản thu dài (máy tự cắt theo chỗ nghỉ).
             Tự thu = giọng của bạn, không dính giấy phép của ai, không gửi gì ra ngoài. / Recording yourself = your own voice, no third-party licence, nothing leaves your computer.
  omnivoice  chạy MIỄN PHÍ trên máy (hoặc Colab), nhân bản giọng từ 1 đoạn mẫu 10-20 s hoặc "thiết kế giọng" bằng mô tả chữ.
             !! TRỌNG SỐ MODEL OmniVoice là CC-BY-NC = CẤM DÙNG THƯƠNG MẠI (mã nguồn Apache-2.0 nhưng model thì không). Chỉ dùng để học, thử, video phi thương mại.
             !! The OmniVoice MODEL WEIGHTS are CC-BY-NC = NO COMMERCIAL USE (the code is Apache-2.0, the model is not). Learning / tests / non-commercial only.
  gemini     Gemini TTS bậc miễn phí của Google AI Studio: khoá của DỰ ÁN KHÔNG GẮN THANH TOÁN, ~10 lượt/ngày/model, Google CÓ THỂ dùng chữ bạn gửi để cải thiện sản phẩm.
             Gắn thanh toán vào dự án là bị tính tiền từ lần gọi đầu. Khoá lưu ở ~/.video-3d/aistudio-key.txt hoặc biến GEMINI_API_KEY; đừng dán khoá vào chat.
             (Đường gọi viết theo tài liệu của Google, CHƯA được thử ở bản này vì không có khoá.)
  none       không giọng: video vẫn ra, có phụ đề + nhạc (thời lượng mỗi cảnh ước theo số từ).
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import chung
from chung import _, Loi, chu_doc

MODELS = {"flash": "gemini-3.8-flash-tts", "lite": "gemini-3.8-flash-lite-tts"}
URL = os.environ.get("GEMINI_TTS_URL") or "https://generativelanguage.googleapis.com/v1beta/interactions"
SR = 48000


def doc_cau(nguon):
    """Danh sách câu đọc theo thứ tự cảnh: từ kịch bản JSON (trường cau) hoặc tệp .txt (mỗi dòng một câu)."""
    p = Path(nguon)
    if p.suffix.lower() == ".json":
        kb = chung.nap_kich_ban(p)
        return [c.get("cau", "") for c in kb["canh"]], kb.get("ngon_ngu", chung.LANG)
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()], chung.LANG


def lam_sach(f):
    """Cắt lặng thừa hai đầu (chừa 0,10 s đầu, 0,15 s cuối), làm mờ hai đầu."""
    import numpy as np
    a, sr = chung.doc_wav(f)
    t_on, t_off = chung.vung_tieng(a, sr)
    b = a[max(0, int((t_on - 0.10) * sr)):min(len(a), int((t_off + 0.15) * sr))].copy()
    fi, fo = int(0.008 * sr), int(0.04 * sr)
    if len(b) > fi + fo:
        b[:fi] *= np.linspace(0, 1, fi); b[-fo:] *= np.linspace(1, 0, fo)
    chung.ghi_wav(f, b, sr)


# ------------------------------------------------------------------ own
def cat_ban_thu(src, n, out):
    """Một bản thu dài -> n câu theo n-1 chỗ nghỉ dài nhất."""
    import numpy as np
    tmp = out / "_ban-thu.wav"
    chung.ve_wav48(src, tmp)
    a, sr = chung.doc_wav(tmp)
    h = int(sr * 0.01)
    m = len(a) // h
    e = 20 * np.log10(np.sqrt((a[:m * h].reshape(m, h) ** 2).mean(axis=1)) + 1e-9)
    ng = max(-50, e.max() - 36)
    act = e > ng
    # các khoảng lặng nằm giữa hai đoạn có tiếng
    idx = np.where(act)[0]
    if len(idx) == 0:
        raise Loi(_("Bản thu không có tiếng.", "The recording has no sound."))
    gaps = []
    i = idx[0]
    last = idx[0]
    for j in idx[1:]:
        if j - last > 15:
            gaps.append((last + 1, j, j - last - 1))
        last = j
    if len(gaps) < n - 1:
        raise Loi(_("Chỉ thấy %d chỗ nghỉ trong bản thu, cần %d (để cắt thành %d câu). Thu lại, nghỉ khoảng nửa giây giữa các câu, hoặc đưa mỗi câu một tệp cau-01.wav...",
                    "Only %d pauses found in the recording, %d needed (to cut %d sentences). Record again with half a second of silence between sentences, or give one file per sentence: cau-01.wav...") % (len(gaps), n - 1, n))
    cuts = sorted(sorted(gaps, key=lambda g: -g[2])[:n - 1])
    pts = [0] + [int((g[0] + g[1]) / 2 * h) for g in cuts] + [len(a)]
    for k in range(n):
        chung.ghi_wav(out / ("cau-%02d.wav" % (k + 1)), a[pts[k]:pts[k + 1]], sr)
    tmp.unlink()


def che_do_own(cau, out):
    n = len(cau)
    exts = (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg")
    have = []
    for k in range(1, n + 1):
        f = None
        for e in exts:
            if (out / ("cau-%02d%s" % (k, e))).exists():
                f = out / ("cau-%02d%s" % (k, e)); break
        have.append(f)
    if all(have):
        for k, f in enumerate(have, 1):
            dst = out / ("cau-%02d.wav" % k)
            tmp = out / ("_t%02d.wav" % k)
            chung.ve_wav48(f, tmp); tmp.replace(dst)
            lam_sach(dst)
        return
    recs = [p for p in sorted(out.iterdir()) if p.suffix.lower() in exts and not re.match(r"cau-\d+\.", p.name) and not p.name.startswith("_") and not p.name.startswith("mau")]
    if any(have) and not recs:
        raise Loi(_("Thư mục %s có %d/%d tệp câu. Cần đủ cau-01 đến cau-%02d (đúng thứ tự cảnh).", "Folder %s has %d/%d sentence files. Need cau-01 to cau-%02d (in scene order).") % (out, sum(1 for h in have if h), n, n))
    if not recs:
        raise Loi(_("Thư mục %s chưa có giọng. Thu lời đọc (điện thoại cũng được) rồi chép vào đây: mỗi cảnh một tệp cau-01.m4a... hoặc MỘT bản thu dài, nghỉ nửa giây giữa các câu. Hoặc dùng --che-do omnivoice / gemini / none.",
                    "Folder %s has no voice yet. Record the lines (a phone is fine) and copy them here: one file per scene (cau-01.m4a...) or ONE long recording with half a second of silence between sentences. Or use --mode omnivoice / gemini / none.") % out)
    if len(recs) > 1:
        raise Loi(_("Có %d tệp thu lẻ trong %s. Để đúng MỘT bản thu dài, hoặc mỗi câu một tệp cau-01...", "%d loose recordings in %s. Keep exactly ONE long recording, or one file per sentence: cau-01...") % (len(recs), out))
    print(_("Cắt bản thu '%s' thành %d câu theo chỗ nghỉ...", "Splitting '%s' into %d sentences at the pauses...") % (recs[0].name, n))
    cat_ban_thu(recs[0], n, out)
    for k in range(1, n + 1):
        lam_sach(out / ("cau-%02d.wav" % k))


# ------------------------------------------------------------------ omnivoice
def che_do_omnivoice(cau, lang, out, x):
    try:
        import torch
        from omnivoice import OmniVoice, OmniVoiceGenerationConfig
    except Exception:
        _ov = chung.tim_omnivoice() if not os.environ.get("_HH_REEXEC") else None
        py = _ov[1] if _ov else None
        if py and Path(py).exists() and not os.environ.get("_HH_REEXEC"):
            print(_("Chạy lại bằng Python có OmniVoice: %s", "Re-running with the Python that has OmniVoice: %s") % py)
            env = dict(os.environ, _HH_REEXEC="1")
            sys.exit(subprocess.run([py] + sys.argv, env=env).returncode)
        raise Loi(_("Chưa cài OmniVoice (gói pip `omnivoice`, cần torch; model tải khoảng 3-7 GB lần đầu, cần ~15 GB ổ trống). Cài trong một venv riêng: `python -m pip install omnivoice` rồi chạy lại, hoặc đặt biến OMNIVOICE_PYTHON trỏ tới python đã có OmniVoice. Nhắc: model CC-BY-NC = không dùng thương mại.",
                    "OmniVoice is not installed (pip package `omnivoice`, needs torch; the model downloads about 3-7 GB the first time, ~15 GB free disk). Install in a separate venv: `python -m pip install omnivoice` then run again, or set OMNIVOICE_PYTHON to a python that has it. Reminder: model is CC-BY-NC = no commercial use."))
    print(_("LƯU Ý GIẤY PHÉP: trọng số OmniVoice là CC-BY-NC (cấm thương mại). Video kiếm tiền: hãy tự thu giọng (--che-do own).",
            "LICENCE NOTE: the OmniVoice weights are CC-BY-NC (no commercial use). For monetised videos record your own voice (--mode own)."))
    dev = "cuda" if torch.cuda.is_available() else ("mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else "cpu")
    print(_("Nạp model trên %s ...", "Loading the model on %s ...") % dev)
    t0 = time.time()
    m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev, dtype=torch.float32)
    sr = int(getattr(m, "sample_rate", 0) or 24000)
    print(_("  nạp xong %.0f s", "  loaded in %.0f s") % (time.time() - t0))
    prompt = None
    mau = x.mau or (str(out / "mau" / "mau.wav") if (out / "mau" / "mau.wav").exists() else None)
    if mau and Path(mau).exists():
        loi_mau = x.mau_loi
        if not loi_mau:
            tx = Path(mau).with_suffix(".txt")
            if tx.exists():
                loi_mau = tx.read_text(encoding="utf-8").strip()
        prompt = m.create_voice_clone_prompt(ref_audio=str(mau), ref_text=loi_mau or None)
        print(_("  nhân bản giọng từ %s", "  cloning the voice from %s") % mau)
        inst = None
    else:
        inst = x.thiet_ke or ("female, young adult, american accent" if lang == "en" else "male, moderate pitch")
        print(_("  không có mẫu giọng: thiết kế giọng bằng mô tả '%s' (đổi bằng --thiet-ke)", "  no voice sample: designing a voice from '%s' (change with --design)") % inst)
    cfg = OmniVoiceGenerationConfig(num_step=24, guidance_scale=2.0, t_shift=0.1, class_temperature=0.0, position_temperature=5.0,
                                    denoise=True, preprocess_prompt=True, postprocess_output=True)
    ten_ngon = "Vietnamese" if lang == "vi" else "English"
    import numpy as np
    for k, c in enumerate(cau, 1):
        f = out / ("cau-%02d.wav" % k)
        if f.exists() and not x.lam_lai:
            print("  %s %s" % (f.name, _("(đã có, giữ nguyên)", "(exists, kept)"))); continue
        txt = chu_doc(c, lang)
        t1 = time.time()
        kw = {"speed": x.toc_do} if x.toc_do and x.toc_do != 1.0 else {}
        if prompt is not None:
            au = m.generate(text=txt, language=ten_ngon, voice_clone_prompt=prompt, generation_config=cfg, **kw)
        else:
            au = m.generate(text=txt, language=ten_ngon, instruct=inst, generation_config=cfg, **kw)
        a = au[0] if isinstance(au, (list, tuple)) else au
        a = a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)
        a = np.clip(np.squeeze(a).astype(np.float32), -1, 1)
        tho = out / ("_tho%02d.wav" % k)
        chung.ghi_wav(tho, a, sr)
        chung.ve_wav48(tho, f); tho.unlink()
        lam_sach(f)
        print("  %s %.1f s (%.0f s tạo)" % (f.name, chung.wav_dai(f), time.time() - t1))


# ------------------------------------------------------------------ gemini
def khoa_aistudio():
    k = os.environ.get("GEMINI_API_KEY")
    if k:
        return k.strip()
    f = chung.NHA / "aistudio-key.txt"
    if f.exists():
        return f.read_text().strip()
    raise Loi(_("Chưa có khoá Google AI Studio. Lấy ở aistudio.google.com: tạo dự án MỚI, KHÔNG gắn thanh toán, rồi Get API key; lưu vào tệp %s (một dòng) hoặc đặt biến GEMINI_API_KEY. Đừng dán khoá vào cuộc trò chuyện.",
                "No Google AI Studio key. Get one at aistudio.google.com: create a NEW project with NO billing account, then Get API key; save it to %s (one line) or set GEMINI_API_KEY. Never paste the key into the chat.") % f)


def _tim_audio(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "data" and isinstance(v, str) and len(v) > 200:
                return v
            r = _tim_audio(v)
            if r:
                return r
    elif isinstance(o, list):
        for v in o:
            r = _tim_audio(v)
            if r:
                return r
    return None


def gemini_mot(text, giong, kieu, key, model, tries=4):
    body = {"model": model,
            "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
                                                         "annotations": [dict({"type": "speech_metadata"}, **({"style": kieu} if kieu else {}))]}]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": giong}]}}
    data = json.dumps(body).encode("utf-8")
    for t in range(tries):
        req = urllib.request.Request(URL, data=data, headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                j = json.loads(r.read().decode("utf-8"))
            b = _tim_audio(j)
            if not b:
                raise Loi(_("Google trả về nhưng không có âm thanh.", "Google answered but there was no audio."))
            return base64.b64decode(b)
        except urllib.error.HTTPError as e:
            try:
                emsg = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", "")
            except Exception:
                emsg = ""
            ngay = e.code == 429 and re.search(r"per day|daily", emsg, re.I)
            if e.code in (429, 500, 503) and t < tries - 1 and not ngay:
                time.sleep(6 * (t + 1)); continue
            if ngay:
                raise Loi(_("Gemini: hết lượt miễn phí trong NGÀY cho model %s (bậc Free khoảng 10 lượt/ngày/model). Đợi sang ngày, thử --model lite (hạn mức riêng), hoặc dùng --che-do own / omnivoice. Câu đã tạo được giữ lại.",
                            "Gemini: the free DAILY quota for model %s is used up (Free tier ~10 requests/day/model). Wait until tomorrow, try --model lite (its own quota), or use --mode own / omnivoice. Finished sentences are kept.") % model)
            raise Loi("Gemini TTS HTTP %d %s" % (e.code, emsg[:200]))
        except urllib.error.URLError as e:
            if t < tries - 1:
                time.sleep(3); continue
            raise Loi(_("Không nối được tới Google: %s", "Cannot reach Google: %s") % e.reason)


def che_do_gemini(cau, lang, out, x):
    key = khoa_aistudio()
    model = MODELS.get(x.model, x.model)
    print(_("LƯU Ý: bậc miễn phí của Google AI Studio có thể dùng chữ bạn gửi để cải thiện sản phẩm Google và chỉ cho ~10 lượt/ngày/model; chỉ miễn phí khi dự án của khoá KHÔNG gắn thanh toán. Đừng gửi nội dung riêng tư.",
            "NOTE: the free tier of Google AI Studio may use the text you send to improve Google's products and allows only ~10 requests/day/model; it is free only while the key's project has NO billing account. Do not send private content."))
    for k, c in enumerate(cau, 1):
        f = out / ("cau-%02d.wav" % k)
        if f.exists() and not x.lam_lai:
            print("  %s %s" % (f.name, _("(đã có, giữ nguyên)", "(exists, kept)"))); continue
        raw = gemini_mot(chu_doc(c, lang), x.giong, x.kieu, key, model)
        tmp = out / ("_g%02d.raw" % k)
        tmp.write_bytes(raw)
        if raw[:4] == b"RIFF":
            chung.ve_wav48(tmp, f)
        else:
            chung.ffmpeg(["-f", "s16le", "-ar", 24000, "-ac", 1, "-i", tmp, "-ar", SR, "-ac", 1, "-c:a", "pcm_s16le", f], han=120)
        tmp.unlink()
        lam_sach(f)
        print("  %s %.1f s" % (f.name, chung.wav_dai(f)))
        time.sleep(1.2)


def kiem_nghe(cau, lang, out):
    """Nếu có whisper: nghe lại từng câu, báo câu nào lệch chữ (để bạn nghe bằng tai và tạo lại)."""
    import difflib
    import align
    if not chung.tim_whisper():
        return
    print(_("Nghe lại bằng whisper để soát chữ:", "Listening back with whisper to check the words:"))
    for k, c in enumerate(cau, 1):
        wh = align.chay_whisper(out / ("cau-%02d.wav" % k), lang)
        if not wh:
            continue
        a = [chung.chuan(t) for t in align.tach_tu_doc(c, lang)]
        b = [chung.chuan(w[0]) for w in wh]
        r = difflib.SequenceMatcher(None, a, b).ratio()
        print("  cau-%02d khớp %.2f%s" % (k, r, "" if r >= 0.88 else _("   <- NGHE LẠI BẰNG TAI, có thể đọc sai/sai dấu", "   <- LISTEN, may be misread")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nguon", help=_("kich-ban.json (lấy trường cau) hoặc loi.txt", "scenario .json (uses the say field) or lines.txt"))
    ap.add_argument("--che-do", "--mode", dest="che_do", default="own", choices=["own", "omnivoice", "gemini", "none", "khong"])
    ap.add_argument("--ra", "--out", dest="ra", default="giong", help=_("thư mục giọng (mặc định giong/)", "voice folder (default giong/)"))
    ap.add_argument("--ngon-ngu", "--lang", dest="lang", default="")
    ap.add_argument("--mau", "--sample", dest="mau", default="", help=_("omnivoice: tệp mẫu giọng 10-20 s", "omnivoice: 10-20 s voice sample file"))
    ap.add_argument("--mau-loi", "--sample-text", dest="mau_loi", default="", help=_("omnivoice: chữ đã nói trong mẫu (nên có)", "omnivoice: the text spoken in the sample (recommended)"))
    ap.add_argument("--thiet-ke", "--design", dest="thiet_ke", default="", help=_("omnivoice, khi không có mẫu: mô tả giọng, vd 'female, young adult, american accent'", "omnivoice without a sample: voice description, e.g. 'female, young adult, american accent'"))
    ap.add_argument("--toc-do", "--speed", dest="toc_do", type=float, default=1.0)
    ap.add_argument("--model", default="flash", help="gemini: flash | lite")
    ap.add_argument("--giong", "--voice", dest="giong", default="Kore", help="gemini: tên giọng / voice name")
    ap.add_argument("--kieu", "--style", dest="kieu", default="", help="gemini: kiểu đọc / reading style")
    ap.add_argument("--nguon-giong", "--voice-source", dest="nguon_giong", default="own", choices=["own", "omnivoice", "gemini", "other", "khac"],
                    help=_("chỉ với --che-do own: tệp giọng bạn đưa vào do đâu mà có (để bảng giấy phép ghi đúng): own = bạn tự thu; omnivoice/gemini = bạn đã tạo bằng công cụ đó ở nơi khác; other = nguồn khác (ElevenLabs...)",
                           "only with --mode own: where the voice files you supplied came from (so the licence table is right): own = you recorded them; omnivoice/gemini = made elsewhere with that tool; other = another source (ElevenLabs...)"))
    ap.add_argument("--lam-lai", "--redo", dest="lam_lai", action="store_true")
    ap.add_argument("--chi", "--only", dest="chi", default="", help=_("chỉ tạo lại các câu số này (đếm từ 1), vd 3,7", "only regenerate these sentence numbers (from 1), e.g. 3,7"))
    x = ap.parse_args()
    cau, lang = doc_cau(x.nguon)
    lang = x.lang or lang
    out = Path(x.ra); out.mkdir(parents=True, exist_ok=True)
    che = "none" if x.che_do == "khong" else x.che_do
    for i in [int(t) for t in x.chi.split(",") if t.strip()]:
        (out / ("cau-%02d.wav" % i)).unlink(missing_ok=True)
    t0 = time.time()
    if che == "none":
        print(_("Không có giọng: video vẫn dựng (phụ đề + nhạc), thời lượng mỗi cảnh ước theo số từ.", "No voice: the video is still made (subtitles + music), scene length estimated from the word count."))
        return 0
    if not all(cau):
        raise Loi(_("Có cảnh chưa có trường 'cau' (lời đọc).", "Some scenes have no 'say' (spoken line)."))
    with chung.buoc(_("Giọng (%s)", "Voice (%s)") % che):
        if che == "own":
            che_do_own(cau, out)
        elif che == "omnivoice":
            che_do_omnivoice(cau, lang, out, x)
        else:
            che_do_gemini(cau, lang, out, x)
    tot = 0.0
    info = []
    for k, c in enumerate(cau, 1):
        f = out / ("cau-%02d.wav" % k)
        if not f.exists():
            raise Loi(_("Thiếu %s", "Missing %s") % f)
        d = chung.wav_dai(f); tot += d
        info.append({"file": f.name, "giay": round(d, 2), "cau": c})
    che_ghi = che
    if che == "own" and x.nguon_giong not in ("own",):
        che_ghi = "other" if x.nguon_giong == "khac" else x.nguon_giong
    chung.ghi_json(out / "so.json", {"che_do": che_ghi, "ngon_ngu": lang, "cau": info})
    print(_("XONG: %d câu, %.1f giây giọng, mất %.0f giây. Hãy NGHE từng câu bằng tai trước khi dựng.", "DONE: %d sentences, %.1f s of voice, took %.0f s. LISTEN to every sentence before rendering.") % (len(cau), tot, time.time() - t0))
    try:
        kiem_nghe(cau, lang, out)
    except Exception as e:
        print(_("(bỏ qua bước nghe lại: %s)", "(listen-back skipped: %s)") % e)
    return 0


if __name__ == "__main__":
    chung.run(main)
