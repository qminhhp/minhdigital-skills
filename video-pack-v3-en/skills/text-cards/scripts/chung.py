# -*- coding: utf-8 -*-
"""Shared library of the video skill pack v3 / Thư viện dùng chung của bộ skill dựng video v3.

Only Python + ffmpeg + Pillow. Runs on Mac and Windows.
Rules: ONE ffmpeg at a time (file lock), every ffmpeg has a hard timeout, nothing is installed system-wide.
Messages are bilingual: language = scripts/lang.txt ("vi" or "en"), or env EDIT_AI_LANG.
"""
import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
import array
from pathlib import Path

print = functools.partial(print, flush=True)
for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
NHA = Path(os.environ.get("EDIT_AI_HOME") or (Path.home() / ".edit-ai"))
FPS = 30
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".mts", ".webm"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic"}
AUDIO_EXT = {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"}
VANG = (255, 225, 77)
TRANG = (255, 255, 255)

# ------------------------------------------------------------------ language
def _lang():
    v = os.environ.get("EDIT_AI_LANG")
    if v:
        return "en" if v.lower().startswith("en") else "vi"
    try:
        return "en" if (HERE / "lang.txt").read_text().strip().lower().startswith("en") else "vi"
    except Exception:
        return "vi"


LANG = _lang()


def _(vi, en):
    """Pick the message in the pack language."""
    return en if LANG == "en" else vi


class Loi(Exception):
    """Error with a clear message for the user / the AI to read and fix."""


# Script names differ per language (build.py in the EN pack, dung.py in the VN pack)
SCRIPT = {
    "init": ("khoi-tao.py", "init.py"), "scan": ("quet.py", "scan.py"), "sheets": ("luoi.py", "sheets.py"),
    "merge": ("gop.py", "merge.py"), "build": ("dung.py", "build.py"), "voice": ("giong.py", "voice.py"),
    "checktext": ("soat-chu.py", "check-text.py"), "checkvideo": ("soat-video.py", "check-video.py"),
    "hostprompts": ("kol-lenh.py", "host-prompts.py"), "hostcheck": ("kol-kiem.py", "host-check.py"),
    "auto": ("kol-tu-dong.py", "auto-host.py"), "fix": ("sua.py", "fix.py"),
}


def S(key):
    return SCRIPT[key][1 if LANG == "en" else 0]


def tim_tep(du_an, ten, *thu_muc):
    """A file named on the command line: as given (absolute or from the current folder), else from the project folder,
    else inside one of the given project sub-folders. Returns the first that exists, or the path as given."""
    p = Path(ten)
    if p.exists():
        return p
    if not p.is_absolute():
        for g in (Path(du_an),) + tuple(D(du_an, t) for t in thu_muc):
            if (g / p).exists():
                return g / p
    return p


def PY():
    """The command to show the user for running a script: the pack's own Python when it exists."""
    v = NHA / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if v.exists():
        return str(v)
    return "python" if os.name == "nt" else "python3"


# Plan keys: canonical (English) -> (vietnamese, english)
KEY = {
    "name": ("ten", "name"), "type": ("loai", "type"), "language": ("ngon-ngu", "language"), "formats": ("kho", "formats"),
    "music": ("nhac", "music"), "voice": ("giong", "voice"), "cards": ("the", "cards"), "text": ("chu", "text"),
    "say": ("loi", "say"), "scene": ("canh", "scene"), "clip": ("clip", "clip"), "image": ("anh", "image"),
    "host": ("kol", "host"), "from": ("tu", "from"), "to": ("den", "to"), "dur": ("dai", "dur"),
    "speed": ("toc-do", "speed"), "focus": ("tam", "focus"), "zoom": ("phong", "zoom"), "motion": ("chuyen-dong", "motion"),
    "fit": ("khung", "fit"), "position": ("vi-tri", "position"), "rules": ("luat", "rules"), "mode": ("che-do", "mode"),
    "db": ("db", "db"), "file": ("tep", "file"), "tag": ("nhan", "tag"), "style": ("kieu", "style"),
    "segments": ("doan", "segments"), "usable": ("dung-duoc", "usable"), "auto": ("tu-dong", "auto"), "desc": ("mo-ta", "desc"),
    "set": ("bo", "set"), "allow_repeat": ("cho-phep-lap", "allow-repeat"), "allow_other_set": ("cho-phep-ngoai-bo", "allow-other-set"),
}
_ALIAS = {}
for _c, (_v, _e) in KEY.items():
    _ALIAS[_v] = _c
    _ALIAS[_e] = _c
    _ALIAS[_c] = _c


def K(canon):
    """Key name as the user sees it in this pack."""
    return KEY[canon][1 if LANG == "en" else 0]


def norm(d):
    """Return a dict with canonical keys (accepts Vietnamese and English key names, recursively for lists/dicts)."""
    if isinstance(d, dict):
        return {_ALIAS.get(k, k): norm(v) for k, v in d.items()}
    if isinstance(d, list):
        return [norm(x) for x in d]
    return d


TYPES = {"the-chu": "cards", "text-cards": "cards", "cards": "cards",
         "long-tieng": "voice", "voiceover": "voice", "voice": "voice",
         "kol": "host", "host": "host", "virtual-host": "host",
         "kol-tu-dong": "auto", "auto-host": "auto", "auto": "auto"}
FORMATS = {"doc": "9x16", "dọc": "9x16", "vertical": "9x16", "9x16": "9x16", "9:16": "9x16",
           "ngang": "16x9", "horizontal": "16x9", "16x9": "16x9", "16:9": "16x9"}
SIZE = {"9x16": (1080, 1920), "16x9": (1920, 1080)}


# ------------------------------------------------------------------ environment
def venv_python():
    v = Path(os.environ.get("EDIT_AI_VENV") or (NHA / "venv"))
    p = v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return p if p.exists() else None


def vao_venv():
    """Call at the top of each script: re-run it with the pack's own venv Python if that exists."""
    if os.environ.get("EDIT_AI_TRONG_VENV"):
        return
    p = venv_python()
    if not p:
        return
    try:
        if Path(sys.prefix).resolve() == p.parent.parent.resolve():
            return
    except Exception:
        pass
    env = dict(os.environ, EDIT_AI_TRONG_VENV="1", PYTHONIOENCODING="utf-8")
    sys.exit(subprocess.run([str(p)] + sys.argv, env=env).returncode)


def can_thu_vien(*ten):
    thieu = []
    for t in ten:
        try:
            __import__(t)
        except Exception:
            thieu.append(t)
    if thieu:
        sys.exit(_("THIẾU thư viện Python: %s. Chạy cai-dat.py (ở thư mục gốc của bộ skill) rồi chạy lại.",
                   "MISSING Python library: %s. Run cai-dat.py (in the pack's root folder) and try again.") % ", ".join(thieu))


def exe(ten):
    """ffmpeg/ffprobe: the pack's own copy in <EDIT_AI_HOME>/bin first (put there by the one-line installer), then PATH."""
    rieng = NHA / "bin" / (ten + (".exe" if os.name == "nt" else ""))
    if rieng.is_file() and os.access(str(rieng), os.X_OK):
        return str(rieng)
    p = shutil.which(ten)
    if p:
        return p
    if os.name == "nt":
        goc = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "Programs" / "ffmpeg"
        ung = sorted(goc.glob("**/bin/%s.exe" % ten))
        if ung:
            return str(ung[-1])
    raise Loi(_("THIẾU %s. Cách dễ nhất: dán lại dòng cài một dòng của bộ skill vào Terminal (Mac) hoặc PowerShell (Windows), nó tự tải ffmpeg riêng vào %s, không cần quyền quản trị. Xem mục Cài đặt trong README.md.",
                "MISSING %s. Easiest: paste the pack's one-line install command again into Terminal (Mac) or PowerShell (Windows); it downloads a private ffmpeg into %s, no admin rights needed. See Install in README.md.") % (ten, NHA / "bin"))


class _Khoa:
    """Machine-wide lock: only one ffmpeg of this pack runs at a time."""

    def __init__(self, ten="ffmpeg"):
        self.ten = ten
        self.f = Path(tempfile.gettempdir()) / ("edit-ai-%s.lock" % ten)

    def __enter__(self):
        bat_dau = time.time()
        while True:
            try:
                fd = os.open(str(self.f), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    if time.time() - self.f.stat().st_mtime > 1800:
                        self.f.unlink()
                        continue
                except Exception:
                    pass
                if time.time() - bat_dau > 900:
                    raise Loi(_("Đợi quá 15 phút mà tiến trình khác vẫn giữ khoá %s.", "Waited 15 min and another process still holds lock %s.") % self.f)
                time.sleep(0.5)

    def __exit__(self, *a):
        try:
            self.f.unlink()
        except Exception:
            pass


def ffmpeg(args, han=600, info=False):
    """Run exactly ONE ffmpeg with a hard timeout (seconds). Returns stderr."""
    lenh = [exe("ffmpeg"), "-nostdin", "-hide_banner", "-v", "info" if info else "error", "-y"] + [str(a) for a in args]
    with _Khoa():
        try:
            r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=han)
        except subprocess.TimeoutExpired:
            raise Loi(_("ffmpeg quá hạn %d giây, đã dừng.", "ffmpeg exceeded %d s and was stopped.") % han)
    if r.returncode != 0:
        raise Loi(_("ffmpeg lỗi (mã %d): %s", "ffmpeg failed (code %d): %s") % (r.returncode, r.stderr.strip()[-1200:]))
    return r.stderr


def ffmpeg_raw(args, han=600):
    """One ffmpeg writing raw bytes to stdout (read by Python). Returns bytes."""
    lenh = [exe("ffmpeg"), "-nostdin", "-hide_banner", "-v", "error"] + [str(a) for a in args]
    with _Khoa():
        try:
            r = subprocess.run(lenh, capture_output=True, timeout=han)
        except subprocess.TimeoutExpired:
            raise Loi(_("ffmpeg quá hạn %d giây.", "ffmpeg exceeded %d s.") % han)
    if r.returncode != 0:
        raise Loi(_("ffmpeg lỗi: %s", "ffmpeg failed: %s") % r.stderr.decode("utf-8", "replace")[-800:])
    return r.stdout


def thong_so(p):
    """ffprobe: dai, w, h, fps, co_am, codec, tao_luc."""
    r = subprocess.run([exe("ffprobe"), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    if r.returncode:
        raise Loi(_("ffprobe không đọc được %s", "ffprobe cannot read %s") % p)
    j = json.loads(r.stdout or "{}")
    vs = [s for s in j.get("streams", []) if s.get("codec_type") == "video" and s.get("width")
          and s.get("codec_name") not in ("mjpeg", "png")] or \
         [s for s in j.get("streams", []) if s.get("codec_type") == "video" and s.get("width")]
    au = [s for s in j.get("streams", []) if s.get("codec_type") == "audio"]
    v = vs[0] if vs else {}
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    xoay = 0
    try:
        xoay = int(float((v.get("tags") or {}).get("rotate", 0)))
    except Exception:
        pass
    for sd in v.get("side_data_list") or []:
        if "rotation" in sd:
            xoay = int(float(sd["rotation"]))
    if abs(xoay) % 180 == 90:
        w, h = h, w
    fps = 0.0
    for k in ("avg_frame_rate", "r_frame_rate"):
        try:
            a, b = str(v.get(k, "0/1")).split("/")
            fps = float(a) / float(b) if float(b) else 0.0
        except Exception:
            fps = 0.0
        if fps > 0:
            break
    fm = j.get("format", {})
    try:
        dai = float(fm.get("duration") or v.get("duration") or 0)
    except Exception:
        dai = 0.0
    tao = (fm.get("tags") or {}).get("creation_time") or (v.get("tags") or {}).get("creation_time") or ""
    return {"dai": dai, "w": w, "h": h, "fps": round(fps, 3), "co_am": bool(au), "codec": v.get("codec_name", ""),
            "tao_luc": tao, "pix_fmt": v.get("pix_fmt", ""), "sample_rate": int(au[0].get("sample_rate") or 0) if au else 0}


# ------------------------------------------------------------------ json, project
def doc_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise Loi(_("Không thấy file %s", "File not found: %s") % p)
    except json.JSONDecodeError as e:
        raise Loi(_("File %s không phải JSON hợp lệ: %s (dòng %d, cột %d). Sửa dấu phẩy/ngoặc rồi chạy lại.",
                    "File %s is not valid JSON: %s (line %d, column %d). Fix the comma/bracket and run again.") % (p, e.msg, e.lineno, e.colno))


def ghi_json(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


PROJECT_DIRS = ("clip-goc", "source", "xem-nhe", "phan-tich", "nhac", "giong", "kol", "ke-hoach", "xuat", "soat", "tam")
PROJECT_DIRS_EN = ("raw-clips", "source", "previews", "analysis", "music", "voice", "host", "plans", "export", "checks", "tmp")
_DIRMAP = dict(zip(PROJECT_DIRS, PROJECT_DIRS_EN))


def D(du_an, ten):
    """Project sub-folder by canonical (Vietnamese) name, shown in the pack language."""
    return Path(du_an) / (_DIRMAP[ten] if LANG == "en" else ten)


def du_an_tu_dong(args_du_an=None, tao=True):
    p = Path(args_du_an).expanduser().resolve() if args_du_an else Path.cwd().resolve()
    if tao:
        for t in PROJECT_DIRS:
            if t in ("clip-goc",):
                continue
            D(p, t).mkdir(parents=True, exist_ok=True)
    return p


def bao_loi(ds, ten="plan"):
    if ds:
        print(_("KẾ HOẠCH SAI (%d lỗi). Sửa file %s theo từng dòng rồi chạy lại, KHÔNG sửa script:",
                "PLAN HAS %d ERROR(S). Fix the file %s line by line and run again, do NOT edit the scripts:") % (len(ds), ten))
        for i, l in enumerate(ds, 1):
            print("  %d. %s" % (i, l))
        sys.exit(2)


def run(fn):
    """Run main() and turn Loi into a clean message + exit code 2."""
    try:
        fn()
    except Loi as e:
        print(_("LỖI: ", "ERROR: ") + str(e))
        sys.exit(2)


def tim_nguon(du_an, ten):
    """Find a source file (video or image) by id in source/ (also raw clips folder, and a direct path)."""
    ten = str(ten)
    p = Path(ten)
    if p.is_absolute() and p.exists():
        return p
    for d in (D(du_an, "source"), Path(du_an), D(du_an, "clip-goc"), D(du_an, "kol")):
        q = d / ten
        if q.exists() and q.is_file():
            return q
        for e in sorted(VIDEO_EXT | IMAGE_EXT):
            q = d / (ten + e)
            if q.exists():
                return q
    raise Loi(_("Không thấy clip/ảnh '%s' trong source/. Xem tên trong so-source.csv.", "Clip/image '%s' not found in source/. See the names in clip-log.csv.") % ten)


def la_anh(p):
    return Path(p).suffix.lower() in IMAGE_EXT


# ------------------------------------------------------------------ geometry
def vf_cover(w, h, W, H, cx=0.5, cy=0.5, z=1.0):
    """Filter chain that crops a w×h source to the W×H aspect (around cx,cy) and scales to W×H."""
    ti = W / H
    if w / h >= ti:
        ch = h / z
        cw = ch * ti
    else:
        cw = w / z
        ch = cw / ti
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    x0 = int(min(max(cx * w - cw / 2, 0), w - cw)) // 2 * 2
    y0 = int(min(max(cy * h - ch / 2, 0), h - ch)) // 2 * 2
    sc = "scale=%d:%d:flags=lanczos+accurate_rnd+full_chroma_int,setsar=1" % (W, H)
    if (cw, ch) == (w, h):
        return sc
    return "crop=%d:%d:%d:%d,%s" % (cw, ch, x0, y0, sc)


def fit_blur_graph(W, H, vf_in=""):
    """filter_complex body: blurred cover background + sharp fitted foreground."""
    pre = (vf_in + ",") if vf_in else ""
    return ("[0:v]%ssplit=2[a][b];[a]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,boxblur=28:4,setsar=1[bg];"
            "[b]scale=%d:%d:force_original_aspect_ratio=decrease:flags=lanczos,setsar=1[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]"
            % (pre, W, H, W, H, W, H))


# ------------------------------------------------------------------ text drawing
def tim_font(dam="Black"):
    ten = "BeVietnamPro-%s.ttf" % dam
    for d in (HERE.parent.parent.parent / "font", HERE.parent / "font", NHA / "font",
              HERE.parent.parent.parent.parent / "font"):
        if (d / ten).exists():
            return str(d / ten)
    for f in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if Path(f).exists():
            print(_("CẢNH BÁO: chưa có font Be Vietnam Pro, tạm dùng %s.", "WARNING: Be Vietnam Pro font missing, using %s for now.") % f)
            return f
    raise Loi(_("Không có font. Chạy cai-dat.py.", "No font found. Run cai-dat.py."))


def _pil():
    can_thu_vien("PIL")
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    return Image, ImageDraw, ImageFilter, ImageFont


def safe_rect(fmt, W, H):
    """Safe zone for burned-in text (x0,y0,x1,y1). 9:16: clear of the top bar, the app buttons on the right and the caption/profile area below."""
    if fmt == "9x16":
        return (int(0.05 * W), int(0.10 * H), int(0.86 * W), int(0.635 * H))
    return (int(0.06 * W), int(0.08 * H), int(0.94 * W), int(0.92 * H))


STARS = "*＊∗✻⁎✱✲✳﹡"       # every asterisk look-alike
_RE_STAR_CHARS = re.compile("[%s]" % re.escape(STARS))


def tach_nhan(s):
    """Split text into [(word, highlighted)]. A run of one or more asterisks (any look-alike) toggles the highlight; NO asterisk ever
    stays inside a word, whatever follows it (`*slowly*,` -> `slowly`, highlighted). Words never contain a space."""
    s = _RE_STAR_CHARS.sub("*", str(s or ""))
    out, cur, hl, on = [], "", False, False
    for part in re.split(r"(\*+)", s):
        if part and part[0] == "*":
            on = not on
            continue
        for ch in part:
            if ch.isspace():
                if cur:
                    out.append((cur, hl))
                    cur, hl = "", False
            else:
                cur += ch
                if on and ch.isalnum():
                    hl = True
    if cur:
        out.append((cur, hl))
    return out


def _dung_nhan(ws):
    """[(word, hl)] -> text with well-formed `*a b*` spans (trailing punctuation kept OUTSIDE the closing mark: `*slowly*,`)."""
    res, i = [], 0
    while i < len(ws):
        if ws[i][1]:
            j = i
            while j + 1 < len(ws) and ws[j + 1][1]:
                j += 1
            seg = [w for w, _h in ws[i:j + 1]]
            m = re.match(r"^(.*?[^\W_])([,.;:!?\u2026)\u201d\"']+)$", seg[-1])
            tail = ""
            if m:
                seg[-1], tail = m.group(1), m.group(2)
            res.append("*" + " ".join(seg) + "*" + tail)
            i = j + 1
        else:
            res.append(ws[i][0])
            i += 1
    return " ".join(res)


def lam_sach_md(s):
    """Clean the markdown an AI tends to leave in a line: **bold**, _italic_, `code`, # headings, - bullets, [links](url), stray *.
    Returns plain text where highlights are ONLY well-formed `*word*` pairs (the pack's own mark); an odd number of marks is dropped."""
    t = _RE_STAR_CHARS.sub("*", str(s or ""))
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = t.replace("`", "").replace("~~", "")
    t = re.sub(r"(?<![\w&])#(?!\d)", "", t)
    t = re.sub(r"^\s*(?:#{1,6}|>+|[-+•·]|\d{1,2}[.)])\s+", "", t)
    t = re.sub(r"(?<![\w*])_{1,2}(?=[^\s_])(.+?)(?<=[^\s_])_{1,2}(?![\w*])", r"*\1*", t)
    t = t.replace("_", " ")
    if (len(re.findall(r"\*+", t))) % 2:
        t = re.sub(r"\*+", "", t)                  # unmatched mark: drop them all (safe)
    return _dung_nhan(tach_nhan(t))


def chu_tron(s):
    """Plain text: markdown cleaned and highlight marks removed (what is really read out / shown)."""
    return " ".join(w for w, _h in tach_nhan(lam_sach_md(s)))


def md_loi(s):
    """Problems with markdown / stray symbols in a text (the engine cleans them itself, but the author should know). Returns short messages."""
    t = _RE_STAR_CHARS.sub("*", str(s or ""))
    out = []
    if re.search(r"\*\*", t):
        out.append(_("có ** (chữ đậm kiểu markdown)", "has ** (markdown bold)"))
    if len(re.findall(r"\*+", t)) % 2:
        out.append(_("có dấu * chưa đóng cặp", "has an unmatched * mark"))
    if re.search(r"\w\*\w", t):
        out.append(_("có dấu * dính liền chữ hai phía", "has a * stuck between letters"))
    if re.search(r"`|~~|^\s*#{1,6}\s|^\s*>|^\s*[-+•]\s|\[[^\]]+\]\([^)]*\)|(?<![\w])_[^\s_]", t):
        out.append(_("có ký hiệu markdown (`, #, >, -, _, liên kết)", "has markdown symbols (`, #, >, -, _, links)"))
    return out


_RE_THUA = re.compile("[%s_`~\\\\|<>]|#(?!\\d)" % re.escape(STARS))


def ky_hieu_thua(s):
    """Stray markup characters that must never be BURNED INTO the picture (asterisks, _, `, ~, \\, |, <, >, # not before a digit)."""
    return sorted(set(m.group(0) for m in _RE_THUA.finditer(str(s or ""))))


def sao_thua_cu(s):
    """True when the OLD (v4 and earlier) tokenizer would draw a stray * on screen for this text (used to catch videos built by old versions)."""
    return any("*" in w.strip("*") for w in str(s or "").split())


def _strip(chu):
    return " ".join(w for w, _h in tach_nhan(lam_sach_md(chu)))


def _wrap(chu, font, rong, max_lines):
    """Split into 1..max_lines balanced lines each <= rong px. None when it does not fit."""
    tu = chu.split()
    if not tu:
        return None
    if font.getlength(chu) <= rong:
        return [chu]
    best = None
    if max_lines >= 2:
        for i in range(1, len(tu)):
            a, b = " ".join(tu[:i]), " ".join(tu[i:])
            m = max(font.getlength(a), font.getlength(b))
            if m <= rong and (best is None or m < best[0]):
                best = (m, [a, b])
    if best:
        return best[1]
    if max_lines >= 3:
        for i in range(1, len(tu) - 1):
            for j in range(i + 1, len(tu)):
                ls = [" ".join(tu[:i]), " ".join(tu[i:j]), " ".join(tu[j:])]
                m = max(font.getlength(x) for x in ls)
                if m <= rong and (best is None or m < best[0]):
                    best = (m, ls)
    return best[1] if best else None


NEN_ALPHA = 150          # dark band behind text where the picture is too bright (0-255)
NEN_TP = 3.0             # smallest contrast ratio (WCAG large text) the text must have over what is behind it
TEXT_L = {"trang": 1.0, "vang": 0.72}      # relative luminance (gamma 2.2 approximation) of the two text colours


def draw_text(chu, fmt, ra_png, kieu="card", vi_tri=None, nen=False):
    """Draw burned-in text to a transparent full-frame PNG. kieu: 'card' (big yellow caps) or 'caption' (white, outline).
    nen=True adds a dark rounded band behind the text (for bright pictures).
    Returns dict(rect=(x0,y0,x1,y1), size=px, lines=[...], drawn=<text exactly as drawn>, hl=<any highlighted word>, band=rect|None)."""
    Image, ImageDraw, ImageFilter, ImageFont = _pil()
    W, H = SIZE[fmt]
    s = min(W, H)
    safe = safe_rect(fmt, W, H)
    rong = int(((safe[2] - safe[0]) if fmt == "9x16" else 0.74 * W) * 0.96)
    words = tach_nhan(lam_sach_md(chu))
    if kieu == "card":
        words = [(w.upper(), h) for w, h in words]
        fp = tim_font("Black")
        co = int(0.105 * s)
        co_min = int(0.062 * s)
        max_lines = 2
    else:
        fp = tim_font("Bold")
        co = int(0.074 * s) if fmt == "9x16" else int(0.060 * s)
        co_min = int(0.040 * s)
        max_lines = 2
    txt = " ".join(w for w, _h in words)
    while True:
        f = ImageFont.truetype(fp, co)
        dong = _wrap(txt, f, rong, max_lines)
        if dong or co <= co_min:
            break
        co = int(co * 0.93)
    if not dong:
        dong = _wrap(txt, f, rong, 3) or [txt]
    marked = _chia_theo_dong(words, dong)
    gian = int(co * 1.22)
    cao = gian * len(dong)
    vi_tri = vi_tri or ("tren" if kieu == "card" else "duoi")
    vi_tri = {"top": "tren", "middle": "giua", "bottom": "duoi", "on": "tren", "trên": "tren"}.get(str(vi_tri).lower(), str(vi_tri).lower())
    if fmt == "9x16":
        top = {"tren": 0.17 * H, "giua": 0.36 * H - cao / 2, "duoi": 0.62 * H - cao}.get(vi_tri, 0.17 * H)
        top = min(max(top, safe[1]), safe[3] - cao)
    else:
        top = {"tren": 0.12 * H, "giua": 0.5 * H - cao / 2, "duoi": 0.88 * H - cao}.get(vi_tri, 0.8 * H)
        top = min(max(top, safe[1]), safe[3] - cao)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ban = max(2, co // 14)
    x0 = W
    x1 = 0
    cx = (safe[0] + safe[2]) / 2 if fmt == "9x16" else W / 2
    bong = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bong)
    d = ImageDraw.Draw(im)
    drawn = []
    for i, (ln, ml) in enumerate(zip(dong, marked)):
        w_ln = f.getlength(ln)
        x = cx - w_ln / 2
        y = top + i * gian
        x0, x1 = min(x0, x), max(x1, x + w_ln)
        # shadow + outline, then words (highlight words in yellow)
        pos = x
        for tok, hl in ml:
            for dx in range(-ban, ban + 1):
                for dy in range(-ban, ban + 1):
                    if dx * dx + dy * dy <= ban * ban + 1:
                        bd.text((pos + dx, y + dy + ban), tok, font=f, fill=(0, 0, 0, 235))
            pos += f.getlength(tok)
        pos = x
        for tok, hl in ml:
            col = VANG if (hl or kieu == "card") else TRANG
            d.text((pos, y), tok, font=f, fill=col + (255,))
            pos += f.getlength(tok)
        drawn.append("".join(t for t, _h in ml))
    bong = bong.filter(ImageFilter.GaussianBlur(co / 40))
    out = Image.alpha_composite(bong, im)
    band = None
    if nen:
        px, py = co * 0.5, co * 0.3
        band = (int(max(0, x0 - px)), int(max(0, top - py)), int(min(W, x1 + px)), int(min(H, top + cao + py)))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).rounded_rectangle(band, radius=int(co * 0.4), fill=(0, 0, 0, NEN_ALPHA))
        out = Image.alpha_composite(lay, out)
    out.save(ra_png)
    rect = (int(x0 - ban), int(top), int(x1 + ban), int(top + cao))
    return {"rect": rect, "size": co, "lines": dong, "drawn": " / ".join(drawn), "hl": any(h for _w, h in words), "band": band}


def _chia_theo_dong(words, dong):
    """Return per line a list of (token_with_space, highlighted); `words` = [(word, hl)] from tach_nhan, `dong` = the wrapped lines."""
    ra = []
    i = 0
    for ln in dong:
        n = len(ln.split())
        seg = words[i:i + n]
        i += n
        parts = []
        for k, (w, h) in enumerate(seg):
            parts.append((w + (" " if k < len(seg) - 1 else ""), h))
        ra.append(parts)
    return ra


def chia_cum(text, toi_da=4):
    """Split a sentence into caption chunks of at most `toi_da` words, preferring punctuation. A highlight that runs over a chunk border
    is closed at the end of one chunk and re-opened in the next, so every chunk has its own balanced marks."""
    words = tach_nhan(lam_sach_md(text))
    out, cur = [], []
    for w, h in words:
        cur.append((w, h))
        if re.search(r"[,.;:!?…]$", w) and len(cur) >= 2 or len(cur) >= toi_da:
            out.append(cur)
            cur = []
    if cur:
        if out and len(cur) == 1:
            out[-1] += cur
        else:
            out.append(cur)

    return [_dung_nhan(c) for c in out]


# ------------------------------------------------------------------ contrast of the text over the picture
def luma_l(y):
    """Gray level 0-255 -> relative luminance 0-1 (gamma 2.2 approximation)."""
    return (max(0.0, min(255.0, float(y))) / 255.0) ** 2.2


def tuong_phan(l_chu, l_nen):
    return (l_chu + 0.05) / (l_nen + 0.05)


def anh_xam(path_or_img):
    Image = _pil()[0]
    im = path_or_img if hasattr(path_or_img, "convert") else Image.open(path_or_img)
    return im.convert("L")


def vung_nen(g, rect, sc, pad_in=6, pad_out=16):
    """Gray values (0-255) of the ring just OUTSIDE a text rect (rect in full-size pixels, g = gray image reduced by factor sc)."""
    w, h = g.size
    x0, y0, x1, y1 = [v / sc for v in rect]
    a, b = pad_in / sc, pad_out / sc
    boxes = [(x0 - b, y0 - b, x1 + b, y0 - a), (x0 - b, y1 + a, x1 + b, y1 + b), (x0 - b, y0 - a, x0 - a, y1 + a), (x1 + a, y0 - a, x1 + b, y1 + a)]
    vals = []
    for bx in boxes:
        bx = (max(0, int(bx[0])), max(0, int(bx[1])), min(w, int(bx[2] + 0.999)), min(h, int(bx[3] + 0.999)))
        if bx[2] - bx[0] > 0 and bx[3] - bx[1] > 0:
            vals += list(g.crop(bx).tobytes())
    return vals


def trung_vi(v):
    v = sorted(v)
    return v[len(v) // 2] if v else None


# ------------------------------------------------------------------ source sets (one video uses ONE set of clips)
def _so_clip(du_an):
    out = {}
    for nm in ("so-source.csv", "clip-log.csv"):
        f = Path(du_an) / nm
        if f.exists():
            import csv
            try:
                with open(f, encoding="utf-8-sig", newline="") as fh:
                    for r in csv.DictReader(fh):
                        b = (r.get("bo") or r.get("set") or "").strip()
                        if r.get("id") and b:
                            out[r["id"].strip()] = b
            except Exception:
                pass
    return out


_so_cache = {}


def khoa_loi(s):
    """03/12/2026: khoá của một câu lời (bỏ khoảng trắng thừa) để cất/tìm file giọng theo lời: giong/theo-loi/<khoá>.wav."""
    import hashlib
    return hashlib.sha1(" ".join(str(s).split()).encode("utf-8")).hexdigest()[:12]


def bo_cua(du_an, cid):
    """The set a clip belongs to: the `bo`/`set` column of the clip log, else the name without its trailing number (sofa-07 -> sofa)."""
    k = str(du_an)
    if k not in _so_cache:
        _so_cache[k] = _so_clip(du_an)
    stem = Path(str(cid)).stem
    if stem in _so_cache[k]:
        return _so_cache[k][stem]
    m = re.match(r"^(.*?)[-_ ]?\d+$", stem)
    return (m.group(1) if m and m.group(1) else stem).lower()


def tat_ca_bo(du_an):
    """{set: [ids]} of everything in source/."""
    out = {}
    src = D(du_an, "source")
    if src.exists():
        for p in sorted(src.iterdir()):
            if p.is_file() and p.suffix.lower() in VIDEO_EXT | IMAGE_EXT and not p.name.startswith("."):
                out.setdefault(bo_cua(du_an, p.stem), []).append(p.stem)
    return out


def kiem_bo(du_an, rows, khai=None, cho_phep=False):
    """Check the scenes of one video against the set(s). rows: scene rows (kind, id, card, scene). khai: declared set(s) or None.
    Returns (errors, warnings, set_used)."""
    errs, warns = [], []
    ds = [r for r in rows if r.get("kind") in ("clip", "image") and r.get("in_source")]
    if not ds:
        return errs, warns, khai
    sets = [khai] if isinstance(khai, str) and khai else [str(x) for x in (khai or [])]
    sets = [x.lower() for x in sets]
    count = {}
    for r in ds:
        b0 = bo_cua(du_an, r["id"]).lower()
        count[b0] = count.get(b0, 0) + 1
    suy = False
    if not sets:
        main = max(count, key=lambda k: count[k])
        if len(count) > 1 and count[main] >= 0.6 * len(ds):
            sets, suy = [main], True
        elif len(count) > 1:
            warns.append(_("Cảnh lấy từ %d bộ khác nhau (%s) mà chưa khai \"%s\". Mỗi video chỉ nên dùng clip của MỘT bộ (chủ đề): khai \"%s\" trong kế hoạch.",
                           "Scenes come from %d different sets (%s) and \"%s\" is not declared. One video should use clips of ONE set (topic): declare \"%s\" in the plan.")
                         % (len(count), ", ".join("%s=%d" % kv for kv in sorted(count.items())), KEY["set"][1 if LANG == "en" else 0], KEY["set"][1 if LANG == "en" else 0]))
            return errs, warns, None
        else:
            return errs, warns, main
    for r in ds:
        b = bo_cua(du_an, r["id"]).lower()
        if b not in sets and not r.get("allow_other_set") and not cho_phep:
            kn = KEY["allow_other_set"][1 if LANG == "en" else 0]
            errs.append(_("Thẻ %d cảnh %d: clip %s thuộc bộ \"%s\", ngoài bộ của video (%s)%s. Đổi sang clip của bộ đúng, hoặc nếu cố ý thì đặt \"%s\": true.",
                          "Card %d scene %d: clip %s belongs to set \"%s\", outside this video's set (%s)%s. Use a clip of the right set, or set \"%s\": true if you mean it.")
                        % (r["card"], r["scene"], r["id"], b, ",".join(sets), _(" (máy đoán theo số cảnh nhiều nhất)", " (guessed from the most-used set)") if suy else "", kn))
    return errs, warns, sets[0] if len(sets) == 1 else sets


REPEAT_GAP = 2.0       # seconds: two uses of the same clip closer than this (in the source) look like the same shot


def trung_doan(rows, gap=None):
    """Pairs of clip scenes that use the SAME source clip over overlapping seconds, or over ranges closer than `gap` seconds in the source
    (a slow pan looks identical 0.3 s later). Playing on without a break (adjacent in the video AND contiguous in the source) is fine.
    Returns [(a, b, distance)] where distance < 0 means they overlap by -distance seconds."""
    gap = REPEAT_GAP if gap is None else gap
    out = []
    cl = [r for r in rows if r.get("kind") == "clip" and r.get("frm") is not None]
    for i in range(len(cl)):
        for j in range(i + 1, len(cl)):
            a, b = cl[i], cl[j]
            if a["id"] != b["id"]:
                continue
            d = max(a["frm"], b["frm"]) - min(a["to"], b["to"])
            if d >= gap:
                continue
            first, second = (a, b) if a["t0"] <= b["t0"] else (b, a)
            if abs(second["t0"] - first["t1"]) < 0.05 and abs(second["frm"] - first["to"]) < 0.15:
                continue          # one continuous shot cut in two scenes
            out.append((a, b, d))
    return out


def dhash_anh(im, n=16):
    g = im.convert("L").resize((n + 1, n))
    px = list(g.tobytes())
    bits = 0
    for r in range(n):
        for c in range(n):
            bits = (bits << 1) | (1 if px[r * (n + 1) + c] > px[r * (n + 1) + c + 1] else 0)
    return bits


def ham(a, b):
    return bin(a ^ b).count("1")


# ------------------------------------------------------------------ audio
def wav_info(p):
    with wave.open(str(p), "rb") as w:
        return w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()


def wav_dai(p):
    sr, ch, sw, n = wav_info(p)
    return n / float(sr)


def to_wav48(src, dst, han=120):
    ffmpeg(["-i", src, "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", dst], han=han)


def doc_pcm(p):
    with wave.open(str(p), "rb") as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1, "wav must be mono 16-bit"
        a = array.array("h")
        a.frombytes(w.readframes(w.getnframes()))
        return w.getframerate(), a


def ghi_pcm(p, sr, a):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(a.tobytes())


def cat_lang(a, sr, nguong_db=-45.0, dau=0.08, cuoi=0.20):
    """Trim leading/trailing silence of a 16-bit array, keep a small lead and a longer tail."""
    nguong = int(32768 * (10 ** (nguong_db / 20.0)))
    n = len(a)
    i = 0
    while i < n and abs(a[i]) < nguong:
        i += 1
    j = n - 1
    while j > i and abs(a[j]) < nguong:
        j -= 1
    if i >= j:
        return a
    i = max(0, i - int(dau * sr))
    j = min(n, j + int(cuoi * sr))
    return a[i:j]


def do_loudnorm(wav, I=-14.0, TP=-1.5, LRA=11.0):
    """Measure integrated loudness with ffmpeg loudnorm (first pass). Returns dict or None."""
    err = ffmpeg(["-i", wav, "-af", "loudnorm=I=%g:TP=%g:LRA=%g:print_format=json" % (I, TP, LRA), "-f", "null", "-"], han=300, info=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def loudnorm_cuoi(wav_vao, wav_ra, I=-14.0, TP=-1.5, LRA=11.0):
    """Two-pass loudnorm to I LUFS (linear), output 48 kHz stereo PCM.
    A peaky mix (needs more gain than the true-peak ceiling allows, e.g. a voice with a few loud peaks) makes loudnorm fall back to its
    dynamic mode and land 1-2 LU under the target: then raise the gain and catch the peaks with a limiter, re-measuring up to 3 times."""
    m = do_loudnorm(wav_vao, I, TP, LRA)
    if m:
        try:
            need = I - float(m["input_i"])
            if float(m["input_tp"]) + need > TP and need > 0:
                lim = 10 ** ((TP - 0.3) / 20.0)
                g, tmp = need, Path(str(wav_ra) + ".lim.wav")
                for _i in range(4):
                    ffmpeg(["-i", wav_vao, "-af", "volume=%.2fdB,alimiter=limit=%.3f:attack=5:release=60:level=disabled,aresample=48000" % (g, lim),
                            "-ac", "2", "-c:a", "pcm_s16le", tmp], han=300)
                    r = do_loudnorm(str(tmp), I, TP, LRA)
                    err = I - float(r["input_i"]) if r else 0.0
                    if abs(err) <= 0.3:
                        break
                    g += err
                tmp.replace(wav_ra)
                return
        except Exception:
            pass
        af = ("loudnorm=I=%g:TP=%g:LRA=%g:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true"
              % (I, TP, LRA, m["input_i"], m["input_tp"], m["input_lra"], m["input_thresh"], m["target_offset"]))
    else:
        af = "loudnorm=I=%g:TP=%g:LRA=%g" % (I, TP, LRA)
    ffmpeg(["-i", wav_vao, "-af", af + ",aresample=48000", "-ac", "2", "-c:a", "pcm_s16le", wav_ra], han=300)


def sha(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(str(p).encode("utf-8"))
        h.update(b"|")
    return h.hexdigest()[:14]


def hms(sec):
    sec = int(sec)
    return "%d:%02d" % (sec // 60, sec % 60)


class Dong:
    """Tiny step timer: prints 'STEP name ... Ns' and records seconds."""

    def __init__(self):
        self.ds = []

    def __call__(self, ten):
        outer = self

        class _C:
            def __enter__(s):
                s.t = time.time()
                return s

            def __exit__(s, *a):
                x = round(time.time() - s.t, 1)
                outer.ds.append((ten, x))
                print("  [%s] %.1fs" % (ten, x))
        return _C()


def dem_gio():
    return time.time()


def show(x):
    """Rename canonical plan keys to the names of this pack (before writing a plan for the user/AI to edit)."""
    if isinstance(x, dict):
        return {(K(k) if k in KEY else k): show(v) for k, v in x.items()}
    if isinstance(x, list):
        return [show(v) for v in x]
    return x


def faces_in(jpg):
    """Face boxes of a picture as fractions (x0,y0,x1,y1), or None when OpenCV is not installed (the pack then uses fixed text positions)."""
    try:
        import cv2
    except Exception:
        return None
    try:
        import os as _os
        cand = []
        try:
            cand.append(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        except Exception:
            pass
        cand.append(str(Path(cv2.__file__).parent / "data" / "haarcascade_frontalface_default.xml"))
        xml = next((c for c in cand if _os.path.exists(c)), None)
        if not xml:
            return None
        im = cv2.imread(str(jpg))
        if im is None:
            return None
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        h, w = g.shape
        det = cv2.CascadeClassifier(xml).detectMultiScale(g, scaleFactor=1.1, minNeighbors=5, minSize=(int(0.07 * h), int(0.07 * h)))
        return [(x / w, y / h, (x + fw) / w, (y + fh) / h) for (x, y, fw, fh) in det]
    except Exception:
        return None


def overlap_frac(rect, faces, W, H, pad=0.12):
    """Share (0..1+) of face area covered by the text rect (rect in pixels, faces as fractions), faces grown by pad."""
    tot = 0.0
    for fx0, fy0, fx1, fy1 in faces:
        fw, fh = fx1 - fx0, fy1 - fy0
        a = ((fx0 - pad * fw) * W, (fy0 - pad * fh) * H, (fx1 + pad * fw) * W, (fy1 + pad * fh) * H)
        ix = max(0, min(rect[2], a[2]) - max(rect[0], a[0]))
        iy = max(0, min(rect[3], a[3]) - max(rect[1], a[1]))
        area = max(1.0, (a[2] - a[0]) * (a[3] - a[1]))
        tot += ix * iy / area
    return tot
