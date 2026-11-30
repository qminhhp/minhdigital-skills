# -*- coding: utf-8 -*-
"""Voice maker (VN: giong.py, EN: voice.py). Reads the sentences from the plan (or a .txt file) ("say" fields) and writes voice/cau-01.wav, cau-02.wav...

Modes (--mode / --che-do)
  own      you recorded it yourself (best): put cau-01.wav... (one file per sentence) OR one long recording (any audio file) in the voice folder.
           A single long recording is split at the pauses; it must contain exactly the sentences of the plan, in order.
  gemini   Gemini text-to-speech with YOUR OWN Google AI Studio key (free tier: Google may use the text to improve its products).
           Key: environment variable GEMINI_API_KEY, or the file ~/.edit-ai/aistudio-key.txt. The key is never printed or stored in the project.
  system   the voice built into your computer (Mac `say`, Windows speech). Offline, robotic, good for a quick test only.
  none     no voice (music only).
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, S, Loi, D, norm, ffmpeg, doc_json, ghi_json, TYPES

MODEL = "gemini-3.8-flash-tts"
URL = os.environ.get("GEMINI_TTS_URL") or "https://generativelanguage.googleapis.com/v1beta/interactions"
SR = 48000


def sentences(plan):
    return [c["say"] for c in plan.get("cards") or [] if c.get("say")]


def key_aistudio():
    k = os.environ.get("GEMINI_API_KEY")
    if k:
        return k.strip()
    f = chung.NHA / "aistudio-key.txt"
    if f.exists():
        return f.read_text().strip()
    raise Loi(_("Chưa có khoá Google AI Studio. Lấy khoá miễn phí ở aistudio.google.com (mục Get API key), rồi lưu vào file %s (chỉ một dòng) hoặc đặt biến môi trường GEMINI_API_KEY. Đừng dán khoá vào cuộc trò chuyện.",
                "No Google AI Studio key. Get a free key at aistudio.google.com (Get API key), then save it in the file %s (one line) or set the GEMINI_API_KEY environment variable. Never paste the key into the chat.") % f)


def _find_audio_b64(obj):
    """Walk the JSON response and return the first base64 audio payload."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "data" and isinstance(v, str) and len(v) > 200:
                return v
            r = _find_audio_b64(v)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find_audio_b64(v)
            if r:
                return r
    return None


def gemini_one(text, voice, style, key, tries=4):
    body = {"model": MODEL,
            "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
                                                         "annotations": [dict({"type": "speech_metadata"}, **({"style": style} if style else {}))]}]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]}}
    data = json.dumps(body).encode("utf-8")
    for t in range(tries):
        req = urllib.request.Request(URL, data=data, headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                j = json.loads(r.read().decode("utf-8"))
            b = _find_audio_b64(j)
            if not b:
                raise Loi(_("Google trả về nhưng không có âm thanh.", "Google answered but there was no audio."))
            return base64.b64decode(b)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and t < tries - 1:
                time.sleep(6 * (t + 1))
                continue
            msg = {400: _("câu lệnh sai (kiểm tên model/giọng)", "bad request (check model/voice name)"),
                   401: _("khoá sai", "wrong key"), 403: _("khoá bị từ chối hoặc vùng không hỗ trợ", "key rejected or region not supported"),
                   429: _("hết lượt miễn phí, đợi rồi chạy lại (câu đã tạo được giữ lại)", "free quota used up, wait and run again (finished sentences are kept)")}.get(e.code, "")
            raise Loi(_("Gemini TTS lỗi HTTP %d %s", "Gemini TTS HTTP error %d %s") % (e.code, msg))
        except urllib.error.URLError as e:
            if t < tries - 1:
                time.sleep(3)
                continue
            raise Loi(_("Không nối được tới Google: %s", "Cannot reach Google: %s") % e.reason)


def decode_to_wav(raw, dst):
    """Gemini returns WAV (RIFF) or raw 24 kHz 16-bit PCM: write a temp file and convert to 48 kHz mono wav."""
    tmp = Path(str(dst) + ".src")
    if raw[:4] == b"RIFF":
        tmp.write_bytes(raw)
        chung.to_wav48(tmp, dst)
    else:
        tmp.write_bytes(raw)
        ffmpeg(["-f", "s16le", "-ar", 24000, "-ac", 1, "-i", tmp, "-ar", SR, "-ac", 1, "-c:a", "pcm_s16le", dst], han=120)
    tmp.unlink()


def system_one(text, lang, dst):
    tmp = Path(str(dst) + ".src")
    if sys.platform == "darwin":
        voice = "Linh" if lang == "vi" else "Samantha"
        r = subprocess.run(["say", "-v", voice, "-o", str(tmp) + ".aiff", text], capture_output=True, text=True)
        if r.returncode:
            raise Loi(_("Mac không có giọng '%s' (Cài đặt > Trợ năng > Nội dung nói). %s", "This Mac has no '%s' voice (System Settings > Accessibility > Spoken Content). %s") % (voice, r.stderr.strip()))
        chung.to_wav48(str(tmp) + ".aiff", dst)
        Path(str(tmp) + ".aiff").unlink()
    elif os.name == "nt":
        cul = "vi" if lang == "vi" else "en"
        txtf = Path(str(dst) + ".txt")
        txtf.write_text(text, encoding="utf-8")
        ps = ("Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              "$v=$s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq '%s' } | Select-Object -First 1; "
              "if(-not $v){ Write-Output 'NOVOICE'; exit 3 }; $s.SelectVoice($v.VoiceInfo.Name); $s.SetOutputToWaveFile('%s'); "
              "$s.Speak([IO.File]::ReadAllText('%s',[Text.Encoding]::UTF8)); $s.Dispose()" % (cul, str(tmp) + ".wav", str(txtf)))
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
        txtf.unlink()
        if r.returncode:
            raise Loi(_("Windows chưa có giọng đọc tiếng %s. Dùng chế độ own (tự thu) hoặc gemini.", "Windows has no %s speech voice installed. Use mode own (record yourself) or gemini.") % cul)
        chung.to_wav48(str(tmp) + ".wav", dst)
        Path(str(tmp) + ".wav").unlink()
    else:
        raise Loi(_("Chế độ system chỉ có trên Mac và Windows.", "Mode system only exists on Mac and Windows."))


def polish(dst):
    """Trim leading/trailing silence, peak-normalise to -3 dBFS, keep 48 kHz mono 16-bit."""
    sr, a = chung.doc_pcm(dst)
    a = chung.cat_lang(a, sr)
    pk = max((abs(x) for x in a), default=1) or 1
    g = (32768 * 0.708) / pk
    if g < 1.0 or g > 1.0:
        import array
        a = array.array("h", [max(-32768, min(32767, int(x * g))) for x in a])
    chung.ghi_pcm(dst, sr, a)


def split_recording(src, n, outdir, tam):
    """Cut one long recording into n sentences at the pauses."""
    wav = Path(tam) / "rec48.wav"
    chung.to_wav48(src, wav, han=300)
    sr, a = chung.doc_pcm(wav)
    # find speech/silence with a simple energy envelope (20 ms frames)
    fr = int(0.02 * sr)
    env = []
    for i in range(0, len(a) - fr, fr):
        seg = a[i:i + fr]
        env.append(sum(abs(x) for x in seg) / float(fr))
    peak = max(env) if env else 1
    for thr_db, min_pause in ((-38, 0.45), (-38, 0.32), (-34, 0.28), (-42, 0.5), (-30, 0.22)):
        thr = peak * (10 ** (thr_db / 20.0))
        speech = [e > thr for e in env]
        runs = []
        i = 0
        while i < len(speech):
            if speech[i]:
                j = i
                while j < len(speech) and speech[j]:
                    j += 1
                runs.append([i, j])
                i = j
            else:
                i += 1
        # merge runs separated by less than min_pause
        mg = []
        for r in runs:
            if mg and (r[0] - mg[-1][1]) * 0.02 < min_pause:
                mg[-1][1] = r[1]
            else:
                mg.append(r)
        mg = [r for r in mg if (r[1] - r[0]) * 0.02 > 0.25]
        if len(mg) == n:
            import array
            for k, (i0, i1) in enumerate(mg, 1):
                s = array.array("h", a[max(0, i0 * fr - int(0.1 * sr)):min(len(a), i1 * fr + int(0.15 * sr))])
                chung.ghi_pcm(Path(outdir) / ("cau-%02d.wav" % k), sr, s)
            return True
        best = len(mg)
    raise Loi(_("Bản thu có %d đoạn nói nhưng kế hoạch có %d câu. Thu lại mỗi câu cách nhau khoảng nửa giây im lặng, hoặc đưa mỗi câu một file cau-01.wav, cau-02.wav...",
                "The recording has %d spoken parts but the plan has %d sentences. Re-record with about half a second of silence between sentences, or give one file per sentence: cau-01.wav, cau-02.wav...") % (best, n))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=__import__("argparse").RawDescriptionHelpFormatter)
    ap.add_argument("plan", help="plan .json or a .txt file with one spoken sentence per line")
    ap.add_argument("--du-an", "--project", dest="du_an")
    ap.add_argument("--che-do", "--mode", dest="mode", default="own", choices=["own", "tu-thu", "gemini", "system", "none", "khong"])
    ap.add_argument("--giong", "--voice", dest="voice", default="Kore", help="Gemini voice name (default Kore)")
    ap.add_argument("--kieu", "--style", dest="style", default="", help="Gemini speaking style, e.g. 'warm and calm'")
    ap.add_argument("--ngon-ngu", "--lang", dest="lang", default="vi", help="language of a .txt lines file (vi or en)")
    ap.add_argument("--lam-lai", "--redo", dest="redo", action="store_true", help="redo sentences even if the file exists")
    args = ap.parse_args()
    du_an = chung.du_an_tu_dong(args.du_an)
    plan_p = Path(args.plan)
    if not plan_p.exists():
        plan_p = D(du_an, "ke-hoach") / args.plan
    if plan_p.suffix.lower() == ".txt":
        ss = []
        for ln in plan_p.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln and not ln.startswith("#"):
                ss.append(ln.rsplit("|", 1)[0].strip() if "|" in ln else ln)
        lang = args.lang
    else:
        plan = norm(doc_json(plan_p))
        lang = str(plan.get("language", "vi")).lower()[:2]
        ss = sentences(plan)
    mode = {"tu-thu": "own", "khong": "none"}.get(args.mode, args.mode)
    if mode == "none" or not ss:
        print(_("Không có giọng đọc cần tạo.", "No voice to make."))
        return
    out = D(du_an, "giong")
    out.mkdir(parents=True, exist_ok=True)
    tam = D(du_an, "tam")
    tam.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    n = len(ss)
    files = [out / ("cau-%02d.wav" % (i + 1)) for i in range(n)]
    if mode == "own":
        have = [f for f in files if f.exists()]
        if len(have) == n:
            for f in files:
                tmp = Path(str(f) + ".t.wav")
                chung.to_wav48(f, tmp)
                tmp.replace(f)
                polish(f)
        else:
            recs = [p for p in sorted(out.iterdir()) if p.suffix.lower() in chung.AUDIO_EXT and not re.match(r"cau-\d+\.wav$", p.name)]
            if not recs:
                raise Loi(_("Thư mục giong/ chưa có gì. Thu lời đọc (điện thoại cũng được) rồi chép vào đây, hoặc dùng --che-do gemini.",
                            "The voice/ folder is empty. Record the lines (a phone is fine) and copy the file here, or use --mode gemini."))
            if len(recs) > 1:
                raise Loi(_("Có %d file thu lẻ trong giong/. Để đúng MỘT file thu dài, hoặc mỗi câu một file cau-01.wav...", "%d loose recordings in voice/. Keep exactly ONE long recording, or one file per sentence: cau-01.wav...") % len(recs))
            print(_("Cắt bản thu '%s' thành %d câu...", "Splitting the recording '%s' into %d sentences...") % (recs[0].name, n))
            split_recording(recs[0], n, out, tam)
            for f in files:
                polish(f)
    else:
        key = key_aistudio() if mode == "gemini" else None
        if mode == "gemini":
            print(_("LƯU Ý: bậc miễn phí của Google AI Studio có thể dùng chữ bạn gửi để cải thiện sản phẩm của Google. Đừng đưa nội dung riêng tư.",
                    "NOTE: the free tier of Google AI Studio may use the text you send to improve Google's products. Do not send private content."))
        for i, (f, s) in enumerate(zip(files, ss)):
            if f.exists() and not args.redo:
                print("  %s %s" % (f.name, _("(đã có, giữ nguyên)", "(exists, kept)")))
                continue
            txt = re.sub(r"\*", "", s)
            if mode == "gemini":
                raw = gemini_one(txt, args.voice, args.style, key)
                decode_to_wav(raw, f)
                time.sleep(1.2)
            else:
                system_one(txt, lang, f)
            polish(f)
            print("  %s %.1f s" % (f.name, chung.wav_dai(f)))
    info = [{"file": f.name, "seconds": round(chung.wav_dai(f), 2), "text": s} for f, s in zip(files, ss)]
    ghi_json(out / "so.json", {"mode": mode, "sentences": info})
    tot = sum(x["seconds"] for x in info)
    print(_("XONG: %d câu, %.1f giây giọng, mất %.0f giây.", "DONE: %d sentences, %.1f s of voice, took %.0f s.") % (n, tot, time.time() - t0))
    print(_("Nghe thử file đầu rồi chạy %s.", "Listen to the first file, then run %s.") % S("build"))


if __name__ == "__main__":
    chung.run(main)
