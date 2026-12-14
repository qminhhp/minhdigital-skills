# -*- coding: utf-8 -*-
"""Voice maker (VN: giong.py, EN: voice.py). Reads the sentences from the plan (or a .txt file) ("say" fields) and writes voice/cau-01.wav, cau-02.wav...

Modes (--mode / --che-do)
  own        you recorded it yourself (best): put cau-01.wav... (one file per sentence) OR one long recording (any audio file) in the voice folder.
             A single long recording is split at the pauses; it must contain exactly the sentences of the plan, in order.
  colab      YOUR voice cloned with OmniVoice on a FREE Google Colab GPU (T4), driven by Google's official Colab CLI: the
             easiest way for a beginner (fast, nothing heavy on your computer). Needs a Google account; sign in once
             (--dang-nhap-colab, then --ma-colab CODE). Same voice sample as omnivoice. The sample and the lines are sent to Google Colab.
  co-san     ready-made voice files already in the voice folder: cau-01.wav, cau-02.wav... (e.g. made in the Colab notebook):
             only checked, trimmed and levelled, no new voice is made.
  omnivoice  free, on your own computer, nothing is sent out: clones YOUR voice from one 10-20 s sample (voice/mau/mau.wav (EN pack: voice/sample/sample.wav)) with the
             "Tao giong" app's OmniVoice engine, then reads every sentence. First run downloads ~7 GB; CPU-only machines are slow.
  gemini     Gemini text-to-speech with YOUR OWN Google AI Studio key. Free only while the key's project has NO billing account
             (measured 01/12/2026: about 10 requests per day per model; Google may use the text to improve its products).
             Key: environment variable GEMINI_API_KEY, or the file ~/.edit-ai/aistudio-key.txt. The key is never printed or stored in the project.
  none       no voice (music only).
  (the old "system" mode, the computer's built-in voice, was removed 01/12/2026)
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
import colab_eai
from chung import _, S, Loi, D, norm, ffmpeg, doc_json, ghi_json, TYPES

MODEL = "gemini-3.8-flash-tts"
MODELS = {"flash": "gemini-3.8-flash-tts", "lite": "gemini-3.8-flash-lite-tts"}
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
    raise Loi(_("Chưa có khoá Google AI Studio. Lấy khoá ở aistudio.google.com trong một dự án KHÔNG gắn thanh toán (mục Get API key), rồi lưu vào file %s (chỉ một dòng) hoặc đặt biến môi trường GEMINI_API_KEY. Đừng dán khoá vào cuộc trò chuyện.",
                "No Google AI Studio key. Get a key at aistudio.google.com in a project with NO billing account (Get API key), then save it in the file %s (one line) or set the GEMINI_API_KEY environment variable. Never paste the key into the chat.") % f)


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


def gemini_one(text, voice, style, key, model=MODEL, tries=4):
    body = {"model": model,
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
            try:
                emsg = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", "")
            except Exception:
                emsg = ""
            daily = e.code == 429 and re.search(r"per day|daily", emsg, re.I)
            if e.code in (429, 500, 503) and t < tries - 1 and not daily:
                time.sleep(6 * (t + 1))
                continue
            if daily:
                m = re.search(r"retry in ([0-9hms\.]+)", emsg)
                raise Loi(_("Gemini: hết lượt miễn phí trong NGÀY cho model %s (bậc Free chỉ cho khoảng 10 lượt/ngày/model). Đợi %s, hoặc thử --model lite (model khác, hạn mức riêng), hoặc dùng --che-do omnivoice / own. Câu đã tạo được giữ lại.",
                            "Gemini: the free DAILY quota for model %s is used up (the Free tier allows about 10 requests/day/model). Wait %s, or try --model lite (another model, its own quota), or use --mode omnivoice / own. Finished sentences are kept.") % (model, m.group(1) if m else "?"))
            msg = {400: _("câu lệnh sai (kiểm tên model/giọng)", "bad request (check model/voice name)"),
                   401: _("khoá sai", "wrong key"), 403: _("khoá bị từ chối hoặc vùng không hỗ trợ", "key rejected or region not supported"),
                   429: _("quá nhiều yêu cầu, đợi một phút rồi chạy lại (câu đã tạo được giữ lại)", "too many requests, wait a minute and run again (finished sentences are kept)")}.get(e.code, "")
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


def omni_python():
    """Python of the "Tao giong" app (it has OmniVoice). Env OMNIVOICE_PYTHON wins; else ~/TaoGiong/.venv."""
    cands = []
    if os.environ.get("OMNIVOICE_PYTHON"):
        cands.append(Path(os.environ["OMNIVOICE_PYTHON"]))
    home = Path(os.environ.get("TAO_GIONG_NHA") or (Path.home() / "TaoGiong"))
    cands.append(home / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    for c in cands:
        if c.exists():
            r = subprocess.run([str(c), "-c", "import omnivoice, torch"], capture_output=True)
            if r.returncode == 0:
                return c
    return None


def omni_cai_lenh():
    if os.name == "nt":
        return ('irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/voice-setup/cai-win-v3b.ps1 -OutFile "$env:TEMP\\cai-tao-giong.ps1"; '
                'powershell -NoProfile -ExecutionPolicy Bypass -File "$env:TEMP\\cai-tao-giong.ps1"')
    return "curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/voice-setup/cai-v3.sh -o /tmp/cai-tao-giong.sh && bash /tmp/cai-tao-giong.sh"


def omnivoice_all(files, ss, lang, out, tam, redo):
    """Make every missing sentence with OmniVoice (one run of the worker: the model loads once)."""
    todo = [(f, s) for f, s in zip(files, ss) if redo or not f.exists()]
    for f in files:
        if f.exists() and not redo:
            print("  %s %s" % (f.name, _("(đã có, giữ nguyên)", "(exists, kept)")))
    if not todo:
        return
    py = omni_python()
    if not py:
        raise Loi(_("Chưa có bộ giọng OmniVoice. Cài ứng dụng \"Tạo giọng\" của minhdigital (miễn phí, chạy trên máy, tải khoảng 7 GB, cần 15 GB ổ trống) bằng đúng một lệnh rồi chạy lại. Đọc file cài trước khi chạy:\n%s\n(Đã cài ở chỗ khác thì đặt biến OMNIVOICE_PYTHON trỏ tới python của nó.)",
                    "OmniVoice is not installed. Install minhdigital's \"Tao giong\" app (free, runs on your computer, about 7 GB download, 15 GB free disk needed) with exactly one command, then run again. Read the installer before you run it:\n%s\n(Installed elsewhere? Set OMNIVOICE_PYTHON to its python.)") % omni_cai_lenh())
    srcs, txtf, mdir = find_sample(out)
    if not srcs:
        raise Loi(_("Chưa có giọng mẫu. Thu 10-20 giây bạn nói liền, tự nhiên, chỗ yên tĩnh (đọc một đoạn văn bất kỳ, đầu và cuối có nửa giây im lặng), chép vào %s/mau.wav (m4a, mp3 cũng được). Nên ghi lời đã nói vào %s/mau.txt để máy khỏi tải thêm bộ nghe chữ. Chỉ dùng giọng của chính bạn hoặc người đã đồng ý.",
                    "No voice sample yet. Record 10-20 s of yourself speaking continuously and naturally in a quiet place (read any paragraph, with half a second of silence at the start and the end) and copy it to %s/sample.wav (m4a, mp3 also fine). Better write what you said into %s/sample.txt so the machine does not have to download the speech-to-text model. Use only your own voice or someone's who agreed.") % (mdir, mdir))
    if len(srcs) > 1:
        raise Loi(_("Có %d file trong %s. Để đúng MỘT file giọng mẫu.", "%d files in %s. Keep exactly ONE voice sample file.") % (len(srcs), mdir))
    mau24 = tam / "mau24.wav"
    ffmpeg(["-i", srcs[0], "-vn", "-ac", 1, "-ar", 24000, "-c:a", "pcm_s16le", mau24], han=300)
    job = {"mau": str(mau24), "mau_txt": txtf.read_text(encoding="utf-8").strip() if txtf.exists() else "", "lang": lang,
           "ui": "en" if chung.LANG == "en" else "vi", "seed": int(time.time()),
           "tam": str(tam / "omni"), "items": [{"out": str(Path(str(f) + ".raw.wav")), "text": chung.chu_tron(s)} for f, s in todo]}
    jf = tam / "omni-job.json"
    jf.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    worker = Path(__file__).resolve().parent / "omnivoice-gen.py"
    print(_("OmniVoice: %d câu, chạy trên máy bạn (lần đầu tải ~7 GB; máy chỉ có CPU thì chậm, tính vài phút mỗi câu). Đừng chạy lệnh thứ hai chồng lên.",
            "OmniVoice: %d sentences, running on your computer (first run downloads ~7 GB; a CPU-only machine is slow, count minutes per sentence). Do not start a second command on top.") % len(todo))
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    r = subprocess.run([str(py), str(worker), "--job", str(jf)], env=env)
    if r.returncode:
        raise Loi(_("OmniVoice báo lỗi (xem dòng trên). Câu đã tạo được giữ lại; chạy lại cùng lệnh để làm tiếp.",
                    "OmniVoice reported an error (see the line above). Finished sentences are kept; run the same command again to continue."))
    for f, _s in todo:
        raw = Path(str(f) + ".raw.wav")
        chung.to_wav48(raw, f)
        raw.unlink()
        polish(f)
        print("  %s %.1f s" % (f.name, chung.wav_dai(f)))


SAMPLE_NAMES = ("giong-mau", "mau", "sample", "voice-sample")


def is_sample(p):
    return p.stem.lower() in SAMPLE_NAMES


def find_sample(out):
    """Voice sample: <voice>/mau/mau.wav (EN: voice/sample/sample.wav) or a file giong-mau.* / voice-sample.* straight in the voice folder.
    Returns (audio files found, text file of what the sample says, folder)."""
    mau_ten = "sample" if chung.LANG == "en" else "mau"
    mdir = out / mau_ten
    srcs = [p for p in sorted(mdir.iterdir()) if p.suffix.lower() in chung.AUDIO_EXT] if mdir.exists() else []
    if srcs:
        return srcs, mdir / (mau_ten + ".txt"), mdir
    loose = [p for p in sorted(out.iterdir()) if p.suffix.lower() in chung.AUDIO_EXT and is_sample(p)] if out.exists() else []
    if loose:
        return loose, loose[0].with_suffix(".txt"), out
    return [], mdir / (mau_ten + ".txt"), mdir



def cat_cau_cu(files, ss, out):
    """03/12/2026: video thứ hai trong cùng dự án có lời KHÁC nhưng giong/ còn cau-01.wav... của video trước.
    Trước đây máy in "(đã có, giữ nguyên)" và dùng nhầm giọng cũ. Nay: so lời với giong/so.json; câu nào lời đổi thì
    cất file cũ sang giong/cu-<giờ>/ (không xoá) để tạo lại."""
    try:
        cu = {x["file"]: x.get("text", "").strip() for x in json.loads((out / "so.json").read_text(encoding="utf-8")).get("sentences", [])}
    except Exception:
        return
    # câu có trong sổ mà lời khác, HOẶC file có sẵn mà sổ lần trước không ghi (sót từ một lần chạy cũ dài hơn)
    doi = [f for f, s in zip(files, ss) if f.exists() and (f.name not in cu or cu[f.name] != s.strip())]
    if not doi:
        return
    cat = out / ("cu-" + time.strftime("%Y%m%d-%H%M%S"))
    cat.mkdir(parents=True, exist_ok=True)
    for f in doi:
        f.rename(cat / f.name)
    print(_("Lời của %d câu khác lần tạo giọng trước (%s): cất file cũ vào %s rồi tạo lại.",
            "%d lines differ from the last voice run (%s): old files moved to %s, making them again.") % (len(doi), ", ".join(f.name for f in doi), cat))

def colab_all(files, ss, lang, out, tam, redo):
    """Make every missing sentence with OmniVoice on a free Colab GPU (one VM, stopped at the end)."""
    todo = [(f, s) for f, s in zip(files, ss) if redo or not f.exists()]
    for f in files:
        if f.exists() and not redo:
            print("  %s %s" % (f.name, _("(đã có, giữ nguyên)", "(exists, kept)")))
    if not todo:
        return
    srcs, txtf, mdir = find_sample(out)
    if not srcs:
        raise Loi(_("Chưa có giọng mẫu. Thu 10-20 giây bạn nói liền, tự nhiên, chỗ yên tĩnh (đầu và cuối có nửa giây im lặng), chép vào %s/mau.wav "
                    "(m4a, mp3 cũng được; hoặc đặt tên giong-mau.wav ngay trong %s). Gõ đúng lời đã nói vào tệp .txt cùng tên (một dòng). Chỉ dùng giọng của chính bạn hoặc người đã đồng ý.",
                    "No voice sample yet. Record 10-20 s of yourself speaking continuously in a quiet place (half a second of silence at both ends) and copy it to %s/sample.wav "
                    "(m4a, mp3 also fine; or name it voice-sample.wav right in %s). Type what you said into a .txt file with the same name (one line). Use only your own voice or someone's who agreed.") % (mdir, out))
    if len(srcs) > 1:
        raise Loi(_("Có %d file giọng mẫu (%s). Để đúng MỘT file.", "%d voice sample files (%s). Keep exactly ONE.") % (len(srcs), ", ".join(p.name for p in srcs)))
    mau24 = tam / "mau24.wav"
    ffmpeg(["-i", srcs[0], "-vn", "-ac", 1, "-ar", 24000, "-c:a", "pcm_s16le", mau24], han=300)
    mau_txt = txtf.read_text(encoding="utf-8").strip() if txtf.exists() else ""
    if not mau_txt:
        print(_("LƯU Ý: chưa có lời của giọng mẫu (%s): máy ảo sẽ tự nghe mẫu, lâu hơn khoảng 1 phút.", "NOTE: no text for the voice sample (%s): the VM will listen to it itself, about 1 minute longer.") % txtf.name)
    print(_("LƯU Ý: giọng mẫu và lời đọc được gửi lên máy ảo Google Colab của tài khoản bạn để tạo giọng, rồi máy ảo bị tắt.",
            "NOTE: the voice sample and the lines are sent to the Google Colab VM of your account to make the voice; the VM is stopped afterwards."))
    items = [(str(f) + ".raw.wav", chung.chu_tron(s)) for f, s in todo]
    colab_eai.make_voices(items, mau24, mau_txt, lang, tam, int(time.time()))
    thieu = [Path(r).name for r, _s in items if not Path(r).exists()]
    if thieu:
        raise Loi(_("Colab trả về thiếu %d câu (%s). Chạy lại cùng lệnh để làm tiếp các câu thiếu.", "Colab returned %d sentences short (%s). Run the same command again to make the missing ones.") % (len(thieu), ", ".join(thieu)))
    for f, _s in todo:
        raw = Path(str(f) + ".raw.wav")
        chung.to_wav48(raw, f)
        raw.unlink()
        polish(f)
        print("  %s %.1f s" % (f.name, chung.wav_dai(f)))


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
    ap.add_argument("plan", nargs="?", help="plan .json or a .txt file with one spoken sentence per line")
    ap.add_argument("--du-an", "--project", dest="du_an")
    ap.add_argument("--che-do", "--mode", dest="mode", default="own", choices=["own", "tu-thu", "colab", "co-san", "ready", "omnivoice", "gemini", "system", "none", "khong"])
    ap.add_argument("--dang-nhap-colab", "--colab-login", dest="colab_login", action="store_true", help="sign in to Google Colab once (prints a link)")
    ap.add_argument("--ma-colab", "--colab-code", dest="colab_code", help="the code Google showed after the sign-in link")
    ap.add_argument("--hoi-ma", "--ask-code", dest="ask_code", action="store_true",
                    help="with --dang-nhap-colab: wait for the code right here (only when YOU run it in Terminal/PowerShell; never when an AI runs it)")
    ap.add_argument("--giong", "--voice", dest="voice", default="Kore", help="Gemini voice name (default Kore)")
    ap.add_argument("--model", dest="model", default="flash", help="Gemini model: flash (gemini-3.8-flash-tts, default), lite (gemini-3.8-flash-lite-tts) or a full model name")
    ap.add_argument("--kieu", "--style", dest="style", default="", help="Gemini speaking style, e.g. 'warm and calm'")
    ap.add_argument("--ngon-ngu", "--lang", dest="lang", default="vi", help="language of a .txt lines file (vi or en)")
    ap.add_argument("--lam-lai", "--redo", dest="redo", action="store_true", help="redo sentences even if the file exists")
    args = ap.parse_args()
    if args.colab_code:
        colab_eai.login_finish(args.colab_code)
        return
    if args.colab_login:
        # 03/12/2026: KHÔNG tự đoán theo isatty: terminal của Antigravity là TTY nên lệnh ngồi chờ mã, cuộc trò chuyện còn
        # "1 background task" và mã người dùng dán vào chat bị xếp hàng (Queued) mãi. Chỉ chờ mã tại chỗ khi có --hoi-ma.
        ask = bool(args.ask_code) and sys.stdin is not None and sys.stdin.isatty()
        colab_eai.login_start(interactive=ask)
        if not ask:
            print(_("AI: đưa nguyên link trên cho người dùng, chờ họ dán mã vào chat, rồi chạy cùng lệnh này với --ma-colab \"<MÃ>\" thay cho --dang-nhap-colab.",
                    "AI: give the user the link above exactly, wait for them to paste the code into the chat, then run this same command with --colab-code \"<CODE>\" instead of --colab-login."))
        return
    if not args.plan:
        raise Loi(_("Thiếu tệp lời (vd ke-hoach/loi.txt).", "Missing the lines file (e.g. plans/lines.txt)."))
    du_an = chung.du_an_tu_dong(args.du_an)
    plan_p = chung.tim_tep(du_an, args.plan, "ke-hoach")
    if not plan_p.exists():
        raise Loi(_("Không thấy tệp lời %s (tính từ thư mục dự án %s).", "Cannot find the lines file %s (looked from the project folder %s).") % (args.plan, du_an))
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
    mode = {"tu-thu": "own", "khong": "none", "ready": "co-san"}.get(args.mode, args.mode)
    if mode == "system":
        raise Loi(_("Chế độ system (giọng có sẵn của máy tính) đã BỎ ngày 01/12/2026. Dùng: (1) own, tự thu (khuyên dùng), (2) omnivoice, giọng của chính bạn tạo trên máy, miễn phí, hoặc (3) gemini nếu bạn có khoá AI Studio.",
                    "Mode system (the computer's built-in voice) was REMOVED on 01/12/2026. Use: (1) own, record yourself (recommended), (2) omnivoice, your own voice made on your computer, free, or (3) gemini if you have an AI Studio key."))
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
    if mode in ("colab", "omnivoice", "gemini") and not args.redo:
        cat_cau_cu(files, ss, out)
    if mode == "co-san":
        have = [f for f in files if f.exists()]
        if len(have) < n:
            sub = [p for p in out.rglob("cau-*.wav") if p.parent != out]
            goi_y = (_(" Thấy file câu nằm trong thư mục con %s: chép các file cau-NN.wav ra thẳng thư mục giong/.", " Found sentence files inside the sub-folder %s: move the cau-NN.wav files straight into voice/.") % sub[0].parent) if sub else ""
            raise Loi(_("Chế độ co-san cần đủ %d file cau-01.wav đến cau-%02d.wav trong %s (mỗi câu của lời một file, đúng thứ tự). Đang thiếu: %s.%s",
                        "Mode ready needs all %d files cau-01.wav to cau-%02d.wav in %s (one per line, in order). Missing: %s.%s")
                      % (n, n, out, ", ".join(f.name for f in files if not f.exists()), goi_y))
        du = sorted(p.name for p in out.glob("cau-*.wav") if p not in files)
        if du:
            print(_("CHÚ Ý: có file thừa %s (lời chỉ có %d câu): máy bỏ qua chúng.", "NOTE: extra files %s (the lines have only %d sentences): ignored.") % (", ".join(du), n))
        print(_("Dùng giọng có sẵn, không tạo giọng mới: chỉ đổi về 48 kHz, cắt lặng thừa, chỉnh mức to.", "Using the ready-made voice, no new voice is made: only converted to 48 kHz, trimmed and levelled."))
        for f in files:
            tmp = Path(str(f) + ".t.wav")
            chung.to_wav48(f, tmp)
            tmp.replace(f)
            polish(f)
            print("  %s %.1f s" % (f.name, chung.wav_dai(f)))
    elif mode == "colab":
        colab_all(files, ss, lang, out, tam, args.redo)
    elif mode == "own":
        have = [f for f in files if f.exists()]
        if len(have) == n:
            for f in files:
                tmp = Path(str(f) + ".t.wav")
                chung.to_wav48(f, tmp)
                tmp.replace(f)
                polish(f)
        else:
            recs = [p for p in sorted(out.iterdir()) if p.suffix.lower() in chung.AUDIO_EXT and not re.match(r"cau-\d+\.wav$", p.name) and not is_sample(p)]
            if have and not recs:
                thieu = [f.name for f in files if not f.exists()]
                raise Loi(_("Thư mục giong/ có %d/%d file câu, còn thiếu: %s. Lời có %d câu thì cần đủ cau-01.wav đến cau-%02d.wav (đúng thứ tự lời).",
                            "The voice/ folder has %d/%d sentence files, missing: %s. %d lines need cau-01.wav to cau-%02d.wav (in the order of the lines).") % (len(have), n, ", ".join(thieu), n, n))
            if not recs:
                raise Loi(_("Thư mục giong/ chưa có gì. Thu lời đọc (điện thoại cũng được) rồi chép vào đây, hoặc dùng --che-do omnivoice / gemini.",
                            "The voice/ folder is empty. Record the lines (a phone is fine) and copy the file here, or use --mode omnivoice / gemini."))
            if len(recs) > 1:
                raise Loi(_("Có %d file thu lẻ trong giong/. Để đúng MỘT file thu dài, hoặc mỗi câu một file cau-01.wav...", "%d loose recordings in voice/. Keep exactly ONE long recording, or one file per sentence: cau-01.wav...") % len(recs))
            print(_("Cắt bản thu '%s' thành %d câu...", "Splitting the recording '%s' into %d sentences...") % (recs[0].name, n))
            split_recording(recs[0], n, out, tam)
            for f in files:
                polish(f)
    elif mode == "omnivoice":
        omnivoice_all(files, ss, lang, out, tam, args.redo)
    else:
        key = key_aistudio()
        model = MODELS.get(args.model, args.model)
        print(_("LƯU Ý: bậc miễn phí của Google AI Studio có thể dùng chữ bạn gửi để cải thiện sản phẩm của Google, và chỉ cho khoảng 10 lượt/ngày/model. Chỉ miễn phí khi dự án của khoá KHÔNG gắn tài khoản thanh toán. Đừng đưa nội dung riêng tư.",
                "NOTE: the free tier of Google AI Studio may use the text you send to improve Google's products, and allows only about 10 requests/day/model. It is free only while the key's project has NO billing account. Do not send private content."))
        for i, (f, s) in enumerate(zip(files, ss)):
            if f.exists() and not args.redo:
                print("  %s %s" % (f.name, _("(đã có, giữ nguyên)", "(exists, kept)")))
                continue
            txt = chung.chu_tron(s)
            raw = gemini_one(txt, args.voice, args.style, key, model)
            decode_to_wav(raw, f)
            time.sleep(1.2)
            polish(f)
            print("  %s %.1f s" % (f.name, chung.wav_dai(f)))
    info = [{"file": f.name, "seconds": round(chung.wav_dai(f), 2), "text": s} for f, s in zip(files, ss)]
    ghi_json(out / "so.json", {"mode": mode, "sentences": info})
    # 03/12/2026: cất thêm một bản theo lời (giong/theo-loi/<khoá>.wav) để sau này dựng/sửa lại video CŨ vẫn đúng giọng
    # dù giong/cau-NN.wav đã bị video mới hơn thay.
    import shutil
    tl = out / "theo-loi"
    tl.mkdir(exist_ok=True)
    for f, s in zip(files, ss):
        if f.exists():
            shutil.copy2(f, tl / (chung.khoa_loi(s) + ".wav"))
    tot = sum(x["seconds"] for x in info)
    print(_("XONG: %d câu, %.1f giây giọng, mất %.0f giây.", "DONE: %d sentences, %.1f s of voice, took %.0f s.") % (n, tot, time.time() - t0))
    print(_("Nghe thử file đầu rồi chạy %s.", "Listen to the first file, then run %s.") % S("build"))


if __name__ == "__main__":
    chung.run(main)
