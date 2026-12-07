# -*- coding: utf-8 -*-
"""Thư viện dùng chung / Shared library of the story-cartoon skill (photo-to-animated-story).

Chỉ cần Python 3.9+, ffmpeg, Pillow, numpy, Playwright (+ Chrome hoặc Edge). Chạy trên Mac và Windows.
Luật: MỘT ffmpeg mỗi lúc (khoá tệp), mọi lệnh ngoài đều có hạn cứng, không cài gì vào máy.
Only Python 3.9+, ffmpeg, Pillow, numpy, Playwright (+ Chrome or Edge). Mac and Windows.
Rules: ONE ffmpeg at a time (file lock), every external command has a hard timeout, nothing is installed system-wide.
"""
import contextlib
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import wave
from pathlib import Path

print = functools.partial(print, flush=True)
for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

GOC = Path(__file__).resolve().parent          # <skill>/scripts
SKILL = GOC.parent                              # <skill>
KHUNG = SKILL / "khung"
WIN = os.name == "nt"


def _lang():
    v = os.environ.get("STORY_CARTOON_LANG")
    if v:
        return "en" if v.lower().startswith("en") else "vi"
    try:
        return "en" if (GOC / "lang.txt").read_text().strip().lower().startswith("en") else "vi"
    except Exception:
        return "vi"


LANG = _lang()


def _(vi, en):
    return en if LANG == "en" else vi


class Loi(Exception):
    """Lỗi có lời nhắn rõ cho người dùng / AI đọc rồi sửa. Error with a clear message."""


class GLMat(Loi):
    """Chrome lost its WebGL context (GPU busy or reset). Everything drawn after that can come out with wrong light/colour, so render.py
    closes the browser, opens a new one and goes on from the frame it was at (frames already saved were drawn before the loss)."""


def run(main):
    try:
        sys.exit(main() or 0)
    except Loi as e:
        print(_("LỖI: ", "ERROR: ") + str(e), file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit(130)


# ------------------------------------------------------------------ chụp khung an toàn / safe frame capture
# 07/12/2026: on a real Windows 11 test the FIRST render after a fresh Chrome start could begin with 0.2-0.5 s of black frames
# (WebGL context lost / not ready while the GPU was busy) and still print DONE. Now: a warm-up before frame 0, every captured frame is
# checked, a blank one is redrawn (up to LAN_CHUP_LAI times), and a frame that stays blank stops the render with an error.
CHUP_LAI = 0          # how many frames had to be captured again in this run
LAN_CHUP_LAI = 4


def do_khung(anh):
    """(mean, std) of the grey levels of a small thumbnail of a JPEG/PNG; None when Pillow cannot read it."""
    try:
        import io
        from PIL import Image, ImageStat
        im = Image.open(io.BytesIO(anh))
        try:
            im.draft("L", (270, 480))
        except Exception:
            pass
        im = im.convert("L")
        if im.width > 270:
            im = im.resize((135, 240))
        st = ImageStat.Stat(im)
        return st.mean[0], st.stddev[0]
    except Exception:
        return None


def khung_trong(anh, den_hop_le=False):
    """True when the picture is blank: one single colour, or (nearly) black with no content. den_hop_le = the scene is
    meant to be dark at this instant (a cut dip), so black alone is not a fault."""
    m = do_khung(anh)
    if m is None:
        return False
    mean, std = m
    if std < 1.0:
        return not (den_hop_le and mean < 20)
    return (mean < 4.0 and std < 3.0) and not den_hop_le


def _gl_mat(pg):
    try:
        return bool(pg.evaluate("window.glMat ? window.glMat() : false"))
    except Exception:
        return False


def kiem_mat_gl(pg, t=None):
    """Raise GLMat when the page has lost its WebGL context at any time (3D pages only; others never raise)."""
    n = _so_mat_gl(pg)
    if n or _gl_mat(pg):
        raise GLMat(_("Chrome mất ngữ cảnh WebGL %d lần%s (GPU bận hoặc vừa reset): hình vẽ sau đó có thể lệch ánh sáng/màu. Máy mở lại trình duyệt và vẽ tiếp.",
                      "Chrome lost its WebGL context %d time(s)%s (busy or reset GPU): what is drawn afterwards can have wrong light/colour. The browser is reopened and drawing goes on.") % (max(1, n), "" if t is None else _(" ở khung giây %.2f", " at frame second %.2f") % t))


def cho_gl(pg, han_s=15.0):
    """Wait (up to han_s) until the WebGL context is usable (3D pages only; others return at once)."""
    han = time.time() + han_s
    while _gl_mat(pg) and time.time() < han:
        time.sleep(0.3)


def lam_nong(pg, t=0.0, toi_da_s=25.0):
    """Warm-up: draw and screenshot throw-away frames until three in a row come out with content (and the GL context is alive).
    Output frames are not affected (veKhung(t) draws the same picture for the same t, whatever was drawn before)."""
    han = time.time() + toi_da_s
    tot = 0
    for k in range(60):
        kiem_mat_gl(pg, t)
        pg.evaluate("t=>window.veKhung(t)", t)
        try:
            b = pg.screenshot(type="jpeg", quality=40)
        except Exception:
            b = None
        if b is not None and not _gl_mat(pg) and not khung_trong(b):
            tot += 1
        else:
            tot = 0
            time.sleep(0.25)
        if tot >= 3 and k >= 3:
            return True
        if time.time() > han:
            break
    print(_("  CẢNH BÁO: khởi động nóng chưa ra khung có hình sau %.0f s (GPU bận?). Vẫn thử dựng, từng khung được kiểm.",
            "  WARNING: warm-up did not produce a frame with content after %.0f s (busy GPU?). Rendering goes on, every frame is checked.") % toi_da_s)
    return False


def _so_mat_gl(pg):
    """How many times the page lost its WebGL context so far (window._glLostN, set by the 3D pages; 0 for pages without WebGL)."""
    try:
        return int(pg.evaluate("window._glLostN || 0"))
    except Exception:
        return 0


def chup_khung(pg, t, chat_luong=90, png=False):
    """Draw frame t and return the screenshot bytes. A blank frame or a screenshot that raises (Chrome: "Unable to capture screenshot")
    is redone after a short wait, up to LAN_CHUP_LAI times; if it still fails this raises Loi (render.py then exits with code 2 and never
    prints DONE). If the WebGL context was lost at any time this raises GLMat before anything is saved (render.py reopens the browser)."""
    global CHUP_LAI
    loi_cuoi = ""
    for lan in range(LAN_CHUP_LAI + 1):
        if lan:
            CHUP_LAI += 1
            time.sleep(0.3 * lan)
        kiem_mat_gl(pg, t)
        anh = None
        try:
            pg.evaluate("t=>window.veKhung(t)", t)
            anh = pg.screenshot(type="png") if png else pg.screenshot(type="jpeg", quality=chat_luong)
        except Exception as e:                        # e.g. "Page.screenshot: Protocol error (Page.captureScreenshot): Unable to capture screenshot"
            loi_cuoi = str(e).strip().splitlines()[0][:160] if str(e).strip() else type(e).__name__
            continue
        kiem_mat_gl(pg, t)                            # lost while this frame was drawn: the picture is not trustworthy, nothing is saved
        if not khung_trong(anh):
            return anh
        try:
            dip = float(pg.evaluate("window._dip || 0"))
        except Exception:
            dip = 0.0
        if dip > 0.5 and not khung_trong(anh, True):
            return anh                               # dark on purpose (cut dip), and it is the dark we expect
        loi_cuoi = "blank frame"
    raise Loi(_("Khung ở giây %.3f vẫn hỏng sau %d lần chụp lại (%s). Chrome hoặc GPU đang lỗi, thường do máy bận lúc mở trình duyệt lần đầu. "
                "KHÔNG xuất video. Chạy lại đúng lệnh này (khung đã chụp xong được giữ); nếu vẫn lỗi, đóng bớt chương trình đang dùng GPU rồi chạy lại.",
                "The frame at second %.3f is still bad after %d re-captures (%s). Chrome or the GPU is misbehaving, usually a busy machine when the browser starts for the first time. "
                "NO video was written. Run the same command again (finished frames are kept); if it still fails, close programs that use the GPU and run it again.") % (t, LAN_CHUP_LAI, loi_cuoi))


# ------------------------------------------------------------------ thời gian từng bước / timing of each step
T0 = time.time()
BUOC = []     # (tên, giây)


@contextlib.contextmanager
def buoc(ten):
    t = time.time()
    print("[%s] %s ..." % (time.strftime("%H:%M:%S"), ten))
    try:
        yield
    finally:
        d = time.time() - t
        BUOC.append((ten, round(d, 1)))
        print("[%s] %s: %s %.1f s" % (time.strftime("%H:%M:%S"), ten, _("xong", "done"), d))


def tong_ket(extra=None):
    tong = time.time() - T0
    print("-" * 60)
    for n, s in BUOC:
        print("  %-52s %7.1f s" % (n, s))
    print("  %-52s %7.1f s" % (_("TỔNG THỜI GIAN", "TOTAL TIME"), tong))
    print(_("Nhắc: bước dựng chạy trên máy bạn, KHÔNG tốn credit. Hình mờ (nếu có) là của ẢNH bạn đưa vào, máy chỉ báo chứ không xoá.",
            "Reminder: the render ran on your computer, NO credits used. Any watermark belongs to the IMAGES you supplied: the tool only reports it, it never removes it."))
    return {"buoc": BUOC, "tong_s": round(tong, 1)}


def ha_uu_tien():
    """Chạy ưu tiên thấp để máy vẫn dùng được (Mac/Linux: nice, Windows: BELOW_NORMAL)."""
    try:
        if WIN:
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
        else:
            os.nice(10)
    except Exception:
        pass


# ------------------------------------------------------------------ tìm công cụ / find tools
NHA = Path(os.environ.get("STORY_CARTOON_HOME") or (Path.home() / ".story-cartoon"))
if "PLAYWRIGHT_BROWSERS_PATH" not in os.environ and (NHA / "browsers").is_dir():
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(NHA / "browsers")   # Chromium riêng do bộ cài một dòng tải (khi máy không có Chrome/Edge)
THEM_PATH = [NHA / "bin", Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path.home() / ".edit-ai" / "bin"]   # ffmpeg riêng do bộ cài một dòng đặt vào NHA/bin được ưu tiên


def tim_lenh(ten):
    p = shutil.which(ten)
    if p:
        return p
    for d in THEM_PATH:
        for suf in ([".exe"] if WIN else [""]):
            f = d / (ten + suf)
            if f.exists():
                return str(f)
    if WIN:
        wg = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
        if wg.exists():
            for f in wg.glob("**/bin/%s.exe" % ten):
                return str(f)
        for d in (Path("C:/ffmpeg/bin"), Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "ffmpeg" / "bin"):
            if (d / (ten + ".exe")).exists():
                return str(d / (ten + ".exe"))
    return None


def ffmpeg_exe():
    p = tim_lenh("ffmpeg")
    if not p:
        raise Loi(_("Không tìm thấy ffmpeg. Cài: Mac `brew install ffmpeg`; Windows PowerShell `winget install Gyan.FFmpeg` (rồi mở lại cửa sổ). Chạy `python scripts/check.py` để kiểm lại.",
                    "ffmpeg not found. Install: Mac `brew install ffmpeg`; Windows PowerShell `winget install Gyan.FFmpeg` (then reopen the window). Run `python scripts/check.py` to re-check."))
    return p


def tim_whisper():
    """(whisper-cli, model) hoặc None. Biến STORY_CARTOON_WHISPER / STORY_CARTOON_WHISPER_MODEL ghi đè."""
    exe = os.environ.get("STORY_CARTOON_WHISPER") or tim_lenh("whisper-cli") or tim_lenh("whisper-cpp")
    if not exe:
        return None
    mod = os.environ.get("STORY_CARTOON_WHISPER_MODEL")
    cands = []
    if mod:
        cands.append(Path(mod))
    for d in (Path.home() / "whisper-models", NHA / "models", Path.home() / ".cache" / "whisper", Path("/opt/homebrew/share/whisper-cpp")):
        if d.exists():
            for pat in ("ggml-large-v3-turbo*.bin", "ggml-medium*.bin", "ggml-small*.bin", "ggml-base*.bin", "ggml-*.bin"):
                for f in sorted(d.glob(pat)):
                    if "silero" in f.name or "vad" in f.name:
                        continue
                    cands.append(f)
    for c in cands:
        if c.exists():
            return exe, str(c)
    return None


# ------------------------------------------------------------------ ffmpeg có khoá + hạn cứng
@contextlib.contextmanager
def khoa_ffmpeg(cho=900):
    """Chỉ MỘT ffmpeg toàn máy cho bộ skill này. Khoá tệp tự bỏ nếu tiến trình giữ đã chết."""
    lock = Path(tempfile.gettempdir()) / "story-cartoon-ffmpeg.lock"
    t0 = time.time()
    n = 0
    while True:
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode()); os.close(fd)
            break
        except FileExistsError:
            try:
                pid = int(lock.read_text().strip() or 0)
                alive = True
                if pid and not WIN:
                    try:
                        os.kill(pid, 0)
                    except OSError:
                        alive = False
                if (not alive) or time.time() - lock.stat().st_mtime > 3600:
                    lock.unlink(missing_ok=True)
                    continue
            except Exception:
                pass
            n += 1
            if time.time() - t0 > cho:
                raise Loi(_("Đang có một ffmpeg khác chạy quá %d giây (khoá %s). Đợi nó xong rồi chạy lại.", "Another ffmpeg has been running over %d s (lock %s). Wait for it, then run again.") % (cho, lock))
            time.sleep(1.0)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def ffmpeg(args, han=600, doc=False):
    """Chạy ffmpeg với hạn cứng. Trả CompletedProcess. doc=True: giữ stderr (đo âm lượng)."""
    cmd = [ffmpeg_exe(), "-hide_banner", "-nostdin", "-y"] + ([] if doc else ["-loglevel", "error"]) + [str(a) for a in args]
    with khoa_ffmpeg():
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=han)
        except subprocess.TimeoutExpired:
            raise Loi(_("ffmpeg quá %d giây, đã dừng.", "ffmpeg took over %d s, stopped.") % han)
    if r.returncode != 0 and not doc:
        raise Loi("ffmpeg: " + (r.stderr or "")[-600:])
    return r


# ------------------------------------------------------------------ WAV
def doc_wav(p):
    """Đọc WAV PCM 16 bit -> (numpy float32 mono, sr). Nhiều kênh thì lấy trung bình."""
    import numpy as np
    with wave.open(str(p), "rb") as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(n)
    if sw != 2:
        raise Loi(_("%s không phải WAV 16 bit (dùng voice.py để đổi).", "%s is not a 16-bit WAV (voice.py converts it).") % p)
    a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a, sr


def ghi_wav(p, a, sr, kenh=1):
    import numpy as np
    a = np.clip(a, -1, 1)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(kenh); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((a * 32767).astype("<i2").tobytes())


def wav_dai(p):
    with wave.open(str(p), "rb") as w:
        return w.getnframes() / w.getframerate()


def ve_wav48(src, dst):
    """Bất kỳ âm thanh nào -> WAV 48 kHz mono 16 bit."""
    ffmpeg(["-i", src, "-ar", 48000, "-ac", 1, "-c:a", "pcm_s16le", dst], han=180)


def vung_tieng(a, sr, nguong_db=-42):
    """(t_bat_dau, t_ket_thuc) của vùng có tiếng nói theo năng lượng."""
    import numpy as np
    h = int(sr * 0.01)
    n = len(a) // h
    if n < 2:
        return 0.0, len(a) / sr
    e = np.sqrt((a[:n * h].reshape(n, h) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(e + 1e-9)
    pk = db.max()
    ng = max(nguong_db, pk - 38)
    idx = np.where(db > ng)[0]
    if len(idx) == 0:
        return 0.0, len(a) / sr
    return float(idx[0] * 0.01), float((idx[-1] + 1) * 0.01)


# ------------------------------------------------------------------ chữ
def chuan(w):
    """Chuẩn hoá một từ để so khớp: NFC, chữ thường, bỏ dấu câu."""
    w = unicodedata.normalize("NFC", w).lower()
    return re.sub(r"[^\w]+", "", w, flags=re.U)


_VI = "không một hai ba bốn năm sáu bảy tám chín".split()


def _vi_ba(n, du):
    tr, ch, dv = n // 100, (n // 10) % 10, n % 10
    k = []
    if tr or du:
        k.append(_VI[tr] + " trăm")
    if ch > 1:
        k.append(_VI[ch] + " mươi")
    elif ch == 1:
        k.append("mười")
    elif (tr or du) and dv:
        k.append("lẻ")
    if dv:
        k.append("mốt" if ch > 1 and dv == 1 else "lăm" if ch >= 1 and dv == 5 else "tư" if ch > 1 and dv == 4 else _VI[dv])
    return " ".join(k)


def so_chu_vi(n):
    if n == 0:
        return "không"
    k, du = [], False
    for gt, ten in ((10 ** 9, "tỷ"), (10 ** 6, "triệu"), (10 ** 3, "nghìn")):
        q, n = divmod(n, gt)
        if q:
            k.append(_vi_ba(q, du) + " " + ten); du = True
    if n or not k:
        k.append(_vi_ba(n, du))
    return " ".join(" ".join(k).split())


_EN1 = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_EN10 = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def so_chu_en(n):
    if n < 20:
        return _EN1[n]
    if n < 100:
        return _EN10[n // 10] + ("-" + _EN1[n % 10] if n % 10 else "")
    if n < 1000:
        return _EN1[n // 100] + " hundred" + (" " + so_chu_en(n % 100) if n % 100 else "")
    if n < 1000000:
        return so_chu_en(n // 1000) + " thousand" + (" " + so_chu_en(n % 1000) if n % 1000 else "")
    return str(n)


def so_ra_chu(n, lang):
    return so_chu_vi(n) if lang == "vi" else so_chu_en(n)


SUA_PHAT_AM = {}      # {"Zô": "Dô"}: chỉ đổi chữ ĐƯA CHO MÁY ĐỌC, phụ đề vẫn hiện chữ gốc


def dat_sua_phat_am(d):
    SUA_PHAT_AM.clear()
    SUA_PHAT_AM.update({str(k): str(v) for k, v in (d or {}).items()})


def nap_kich_ban(p):
    """Đọc kich-ban.json, đổi khoá tiếng Anh sang tiếng Việt, nạp bảng sửa phát âm."""
    kb = chuan_hoa(doc_json(p))
    dat_sua_phat_am(kb.get("sua_phat_am"))
    return kb


def chu_doc(txt, lang):
    """Chữ đưa cho máy đọc: số -> chữ, bỏ dấu *nhấn*, bỏ | và _ , áp bảng sửa phát âm."""
    s = txt.replace("*", "").replace("|", " ").replace("_", " ")
    for a, b in SUA_PHAT_AM.items():
        s = re.sub(r"(?<!\w)" + re.escape(a) + r"(?!\w)", b, s, flags=re.I)
    s = re.sub(r"(\d+)\s*%", lambda m: so_ra_chu(int(m.group(1)), lang) + (" phần trăm" if lang == "vi" else " percent"), s)
    s = re.sub(r"\d+", lambda m: so_ra_chu(int(m.group(0)), lang), s)
    return " ".join(s.split())


def doc_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def ghi_json(p, d):
    Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ chuẩn hoá kịch bản (khoá tiếng Anh -> khoá chuẩn tiếng Việt)
# Bộ dựng bên trong dùng khoá tiếng Việt; bản tiếng Anh viết JSON bằng khoá tiếng Anh, hàm này đổi lại. Khoá tiếng Việt luôn dùng được ở cả hai bản.
KHOA = {
    "name": "ten", "language": "ngon_ngu", "character": "nhan_vat", "style": "phong_cach", "title": "tieu_de", "pronunciation_fixes": "sua_phat_am",
    "music": "nhac", "transition": "chuyen_canh", "scenes": "canh",
    "say": "cau", "subtitle": "phu_de", "image_prompt": "mo_ta_anh", "image": "anh", "layer": "lop", "motion": "chuyen_dong", "particles": "hat",
    "focus": "tieu_diem", "duration": "thoi_luong", "image_source": "nguon_anh", "text": "chu", "t1": "t1", "file": "tep", "volume": "to_nho", "duck": "ha",
    "frame": "khung",
}
EN = {
    "chuyen_dong": {"push_in": "day_vao", "pull_out": "lui_ra", "pan_left": "lia_trai", "pan_right": "lia_phai", "pan_up": "lia_len", "pan_down": "lia_xuong",
                    "hold_shake": "giu_rung", "breathe": "tho", "diagonal": "cheo"},
    "hat": {"sparkle": "lap_lanh", "dust": "bui", "bokeh": "bong_mo", "none": "khong"},
    "chuyen_canh": {"fade": "mo", "slide": "truot", "cut": "cat"},
}
VN2EN = {c: {v: k for k, v in d.items()} for c, d in EN.items()}
CHUYEN_DONG = ["day_vao", "lui_ra", "lia_trai", "lia_phai", "lia_len", "lia_xuong", "giu_rung", "tho", "cheo"]
HAT = ["lap_lanh", "bui", "bong_mo", "khong"]
CHUYEN_CANH = ["mo", "truot", "cat"]


def la_ngang(kb):
    """Khung ngang 16:9 (1920x1080) khi kịch bản có "khung": "ngang" (EN: "frame": "landscape"); mặc định dọc 9:16 (1080x1920)."""
    return str((kb or {}).get("khung") or "").strip().lower() in ("ngang", "landscape", "horizontal", "16:9", "16x9")


def kich_thuoc(kb):
    return (1920, 1080) if la_ngang(kb) else (1080, 1920)


def hien(cat, vn):
    """Tên hiển thị của một giá trị enum theo ngôn ngữ của bản skill (bản EN hiện tên tiếng Anh)."""
    return VN2EN.get(cat, {}).get(vn, vn) if LANG == "en" else vn


def chuan_hoa(kb):
    """Đổi khoá/giá trị tiếng Anh -> tiếng Việt (giá trị tiếng Việt giữ nguyên). Bảng sua_phat_am giữ nguyên."""
    def duyet(o, khoa=None):
        if isinstance(o, dict):
            r = {}
            for k, v in o.items():
                k2 = KHOA.get(k, k)
                r[k2] = v if k2 == "sua_phat_am" else duyet(v, k2)
            return r
        if isinstance(o, list):
            return [duyet(x, khoa) for x in o]
        if isinstance(o, str) and khoa in EN and o in EN[khoa]:
            return EN[khoa][o]
        return o
    r = duyet(kb)
    if r.get("ngon_ngu") is None:
        r["ngon_ngu"] = LANG
    return r


def so_tu_nhien(p):
    """Khoá sắp xếp tự nhiên: a2 trước a10."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(p))]
