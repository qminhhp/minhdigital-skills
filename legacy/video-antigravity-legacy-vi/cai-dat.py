#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cài bộ 8 skill dựng video chạy bộ cho Antigravity (và Claude Code, Codex nếu có).

    python cai-dat.py                 kiểm máy + cài thư viện vào venv riêng + tải font + chép skill   (Mac: python3)
    python cai-dat.py --chi-kiem      chỉ kiểm máy, không cài gì
    python cai-dat.py --chi-chep      chỉ chép skill
    python cai-dat.py --thay          chép đè lên skill cùng tên đã có (mặc định KHÔNG đè, chỉ báo và thoát mã 3)
    python cai-dat.py --dich "thư mục" chép vào một thư mục tuỳ chọn thay vì các trợ lý AI
    python cai-dat.py --cai-ffmpeg    tự cài ffmpeg (Mac: brew; Windows: winget hoặc tải zip gyan.dev)
    python cai-dat.py --cai-rclone    tự cài rclone (cần cho việc đẩy source lên Google Drive)
    python cai-dat.py --tai-model small|medium   tải sẵn model nhận dạng giọng nói (mặc định small, khoảng 460 MB)
    python cai-dat.py --chi-tai-model small|medium   chỉ tải model (không cài gì khác)
    python cai-dat.py --tai-model-curl           bỏ qua cách tải bằng Python, tải thẳng từng file bằng curl
    python cai-dat.py --khong-venv    cài thư viện vào Python đang chạy thay vì venv riêng

Venv, font, model nằm ở ~/.edit-ai (đổi bằng biến môi trường EDIT_AI_HOME). Không cài gì toàn máy.

Tải model nhận dạng giọng: thử bằng Python (huggingface) trước. Sau EDIT_AI_CHO_TAI giây (mặc định 240)
mà thư mục model không nhận thêm byte nào thì dừng và tải từng file bằng curl (Mac, Windows 10 trở lên đều có sẵn),
đặt đúng cấu trúc thư mục cache mà các skill tìm model. Tải dở thì chạy lại là tải tiếp, không tải lại từ đầu.
"""
import functools
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

print = functools.partial(print, flush=True)
if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org (Windows: tick 'Add Python to PATH') rồi chạy lại.")
for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

AQUI = Path(__file__).resolve().parent
if AQUI.name == "scripts" and AQUI.parent.name == "footage-manager":      # chạy bản đã cài trong thư mục skill
    AQUI = AQUI.parent.parent
NHA = Path(os.environ.get("EDIT_AI_HOME") or (Path.home() / ".edit-ai"))
VENV = Path(os.environ.get("EDIT_AI_VENV") or (NHA / "venv"))
SKILLS = ["footage-manager", "footage-analysis", "text-card-video", "narrated-video", "chill-slowmo-video", "caption-proofread", "video-quality-check", "video-refine"]
# OpenCV 5 đã bỏ bộ dò mặt Haar nên ghim <5
LIBS = ["pillow", "numpy", "opencv-python-headless>=4.9,<5", "faster-whisper"]
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-%s.ttf"
FONT_DAM = ["Black", "ExtraBold", "Bold", "Regular"]
URL_FFMPEG_WIN = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
URL_RCLONE_WIN = "https://downloads.rclone.org/rclone-current-windows-amd64.zip"


def chay(lenh, **kw):
    print("  $", " ".join(str(x) for x in lenh))
    return subprocess.run([str(x) for x in lenh], **kw).returncode == 0


def them_path_windows(thu_muc):
    t = str(thu_muc)
    if t.lower() not in [x.strip().lower() for x in os.environ.get("PATH", "").split(os.pathsep)]:
        os.environ["PATH"] = t + os.pathsep + os.environ.get("PATH", "")
    if not shutil.which("powershell"):
        return
    ps = ("$b='%s'; $u=[Environment]::GetEnvironmentVariable('Path','User'); if(-not $u){$u=''}; $p=@($u -split ';' | Where-Object {$_}); "
          "if($p -notcontains $b){ [Environment]::SetEnvironmentVariable('Path', (($p+$b) -join ';'), 'User') }" % t.replace("'", "''"))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps])


def tai_zip_windows(url, dich, ten_exe):
    try:
        print("  tải", url)
        dich.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            zp = Path(tmp) / "x.zip"
            with urllib.request.urlopen(url, timeout=90) as r, open(zp, "wb") as f:
                shutil.copyfileobj(r, f)
            with zipfile.ZipFile(zp) as z:
                z.extractall(dich)
        ung = sorted(dich.glob("**/%s.exe" % ten_exe))
        if not ung:
            return False
        them_path_windows(ung[-1].parent)
        print("  đã cài vào", ung[-1].parent, "(mở lại cửa sổ lệnh/Antigravity để nhận PATH mới)")
        return True
    except Exception as e:
        print("  !! tải lỗi:", e)
        return False


def cai_ffmpeg():
    if sys.platform == "win32":
        if shutil.which("winget") and chay(["winget", "install", "-e", "--id", "Gyan.FFmpeg", "--scope", "user",
                                            "--accept-package-agreements", "--accept-source-agreements"]):
            return True
        goc = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "Programs" / "ffmpeg"
        return tai_zip_windows(URL_FFMPEG_WIN, goc, "ffmpeg")
    if shutil.which("brew"):
        return chay(["brew", "install", "ffmpeg"])
    print("  !! Chưa có Homebrew. Cài ffmpeg theo https://ffmpeg.org/download.html")
    return False


def cai_rclone():
    if sys.platform == "win32":
        if shutil.which("winget") and chay(["winget", "install", "-e", "--id", "Rclone.Rclone", "--scope", "user",
                                            "--accept-package-agreements", "--accept-source-agreements"]):
            return True
        goc = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "Programs" / "rclone"
        return tai_zip_windows(URL_RCLONE_WIN, goc, "rclone")
    if shutil.which("brew"):
        return chay(["brew", "install", "rclone"])
    return chay(["sh", "-c", "curl -fsSL https://rclone.org/install.sh | sudo bash"])


def venv_py():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def cai_thu_vien(khong_venv):
    if khong_venv:
        py = sys.executable
        pip = [py, "-m", "pip", "install", "--upgrade"] + LIBS
        if not chay(pip) and not chay(pip + ["--user", "--break-system-packages"]):
            print("  !! Cài thư viện lỗi. Thử tay: python -m pip install --user " + " ".join(LIBS))
        return py
    if not venv_py().exists():
        print("  tạo venv riêng ở", VENV)
        NHA.mkdir(parents=True, exist_ok=True)
        if not chay([sys.executable, "-m", "venv", VENV]):
            print("  !! Không tạo được venv (Linux: sudo apt install python3-venv). Chạy lại kèm --khong-venv.")
            return sys.executable
    py = venv_py()
    chay([py, "-m", "pip", "install", "--upgrade", "pip"], stdout=subprocess.DEVNULL)
    if not chay([py, "-m", "pip", "install", "--upgrade"] + LIBS):
        print("  !! Cài thư viện lỗi. Kiểm mạng rồi chạy lại.")
    return py


def tai_font():
    d = NHA / "font"
    d.mkdir(parents=True, exist_ok=True)
    for dam in FONT_DAM:
        f = d / ("BeVietnamPro-%s.ttf" % dam)
        if f.exists() and f.stat().st_size > 50000:
            continue
        try:
            print("  tải font Be Vietnam Pro", dam)
            urllib.request.urlretrieve(FONT_URL % dam, f)
        except Exception as e:
            print("  !! Tải font", dam, "lỗi:", e, "- tải tay từ fonts.google.com/specimen/Be+Vietnam+Pro rồi chép vào", d)


def tai_model_nguoi():
    f = NHA / "models" / "yolox_nano.onnx"
    if f.exists() and f.stat().st_size > 3_000_000:
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    url = "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx"
    try:
        print("  tải model dò người YOLOX-nano (3,6 MB, giấy phép Apache-2.0)")
        urllib.request.urlretrieve(url, f)
        if f.stat().st_size < 3_000_000:
            f.unlink()
            raise RuntimeError("file tải về quá nhỏ")
    except Exception as e:
        print("  !! Tải model dò người lỗi:", e, "- chữ vẫn đặt được nhưng dùng bộ dò HOG kém chính xác hơn; chạy lại cai-dat.py khi có mạng.")


def tai_model_tu_the():
    f = NHA / "models" / "yolov8n-pose.onnx"
    if f.exists() and f.stat().st_size > 10_000_000:
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    url = "https://huggingface.co/Xenova/yolov8n-pose/resolve/main/onnx/model.onnx"
    try:
        print("  tải model dò tư thế YOLOv8n-pose (13 MB, trọng số AGPL-3.0 của Ultralytics, chỉ dùng để soát nội bộ)")
        urllib.request.urlretrieve(url, f)
        if f.stat().st_size < 10_000_000:
            f.unlink()
            raise RuntimeError("file tải về quá nhỏ")
    except Exception as e:
        print("  !! Tải model dò tư thế lỗi:", e, "- chốt dò tay giơ/mặt bị cắt tạm bỏ qua; chạy lại cai-dat.py khi có mạng.")


HF_GOC = (os.environ.get("HF_ENDPOINT") or "https://huggingface.co").rstrip("/")
MODEL_WHISPER = {"small": "Systran/faster-whisper-small", "medium": "Systran/faster-whisper-medium"}
FILE_WHISPER = ("config.json", "preprocessor_config.json", "model.bin", "tokenizer.json", "vocabulary.txt", "vocabulary.json")


def mb(n):
    return "%.0f MB" % (n / 1048576.0)


def tong_byte(*thu_muc):
    """Tổng byte các file trong thư mục (kể cả file đang tải dở), không đi theo liên kết."""
    t = 0
    for g in thu_muc:
        for goc, _, files in os.walk(str(g)):
            for f in files:
                try:
                    t += os.lstat(os.path.join(goc, f)).st_size
                except OSError:
                    pass
    return t


def curl_exe():
    return shutil.which("curl.exe" if os.name == "nt" else "curl")


def giet_cay(p):
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
        else:
            p.kill()
    except Exception:
        pass


def tai_whisper_python(py, m, cho_giay):
    """Tải bằng Python (huggingface). Trả 'xong', 'treo' (không thêm byte nào quá cho_giay) hoặc 'loi'."""
    code = ("from faster_whisper import WhisperModel; "
            "WhisperModel('%s', device='cpu', compute_type='int8', download_root=r'%s')" % (m, NHA / "models"))
    if os.environ.get("EDIT_AI_THU_TREO"):          # chỉ để thử đường dự phòng: giả vờ Python đứng
        code = "import time; time.sleep(100000)"
    theo = [NHA / "models" / ("models--" + MODEL_WHISPER[m].replace("/", "--")), Path.home() / ".cache" / "huggingface" / "xet"]
    print("  $ python (huggingface) tải model", m)
    p = subprocess.Popen([str(py), "-c", code])
    last, t_last, t_in = tong_byte(*theo), time.time(), time.time()
    t_in_ra = t_in
    while p.poll() is None:
        time.sleep(3)
        now = tong_byte(*theo)
        if now > last:
            last, t_last = now, time.time()
        elif time.time() - t_last > cho_giay:
            print("  !! Python không nhận thêm byte nào trong %d giây (đã có %s). Dừng và tải bằng curl." % (cho_giay, mb(last)))
            giet_cay(p)
            return "treo"
        if time.time() - t_in_ra > 30:
            t_in_ra = time.time()
            print("  ... Python đang tải, đã có %s" % mb(last))
    return "xong" if p.returncode == 0 else "loi"


def curl_json(url):
    cu = curl_exe()
    if cu:
        r = subprocess.run([cu, "-sSL", "--max-time", "60", url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return json.loads(r.stdout.decode("utf-8"))
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def sha256_file(f):
    h = hashlib.sha256()
    with open(f, "rb") as x:
        for kh in iter(lambda: x.read(8 << 20), b""):
            h.update(kh)
    return h.hexdigest()


def tai_whisper_curl(m):
    """Tải từng file của model bằng curl rồi đặt đúng cấu trúc cache huggingface (blobs, snapshots, refs)."""
    cu = curl_exe()
    if not cu:
        print("  !! Máy không có curl. Mac có sẵn curl; Windows 10 bản 1803 trở lên có curl.exe.")
        return False
    repo = MODEL_WHISPER[m]
    try:
        info = curl_json("%s/api/models/%s?blobs=true" % (HF_GOC, repo))
        sha = info["sha"]
        ds = [s for s in info["siblings"] if s["rfilename"] in FILE_WHISPER]
    except Exception as e:
        print("  !! Không đọc được danh sách file của model:", e)
        return False
    if not any(s["rfilename"] == "model.bin" for s in ds):
        print("  !! Danh sách file không có model.bin")
        return False
    goc = NHA / "models" / ("models--" + repo.replace("/", "--"))
    snap, blobs, tam = goc / "snapshots" / sha, goc / "blobs", NHA / "models" / ".curl-tam"
    for d in (snap, blobs, goc / "refs", tam):
        d.mkdir(parents=True, exist_ok=True)
    print("  tải %d file của %s bằng curl (bản %s)" % (len(ds), repo, sha[:8]))
    for s in ds:
        ten, size = s["rfilename"], int(s.get("size") or 0)
        sha_lfs = (s.get("lfs") or {}).get("sha256")
        etag = sha_lfs or s["blobId"]
        dich = snap / ten
        if dich.exists() and (not size or dich.stat().st_size == size):
            print("  có sẵn", ten)
            continue
        blob = blobs / etag
        if not (blob.exists() and (not size or blob.stat().st_size == size)):
            part = tam / (etag + ".part")
            url = "%s/%s/resolve/%s/%s" % (HF_GOC, repo, sha, ten)
            ok = False
            for lan in range(1, 9):
                p = subprocess.Popen([cu, "-L", "-C", "-", "--fail", "-sS", "--connect-timeout", "30",
                                      "--speed-limit", "1024", "--speed-time", "60", "-o", str(part), url])
                t0, b0 = time.time(), (part.stat().st_size if part.exists() else 0)
                t_ra = t0
                while p.poll() is None:
                    time.sleep(3)
                    if size > 1_000_000 and time.time() - t_ra > 15:
                        t_ra = time.time()
                        now = part.stat().st_size if part.exists() else 0
                        print("  ... %s: %s / %s (%.1f MB/s)" % (ten, mb(now), mb(size), (now - b0) / max(time.time() - t0, 1) / 1048576.0))
                if p.returncode == 0 and part.exists() and (not size or part.stat().st_size == size):
                    ok = True
                    break
                print("  !! curl lần %d chưa xong (mã %s), tải tiếp từ chỗ dừng" % (lan, p.returncode))
                time.sleep(3)
            if not ok:
                print("  !! Không tải xong", ten)
                return False
            if sha_lfs:
                print("  kiểm sha256 của", ten)
                if sha256_file(part) != sha_lfs:
                    print("  !! sha256 không khớp, xoá file tải dở. Chạy lại để tải lại từ đầu.")
                    part.unlink()
                    return False
            os.replace(str(part), str(blob))
        if dich.exists() or dich.is_symlink():
            dich.unlink()
        try:
            os.symlink(os.path.relpath(str(blob), str(snap)), str(dich))
        except (OSError, NotImplementedError):
            try:
                os.link(str(blob), str(dich))
            except OSError:
                shutil.copy2(str(blob), str(dich))
        print("  đã đặt", ten, mb(size) if size > 1_000_000 else "")
    (goc / "refs" / "main").write_text(sha, encoding="utf-8")
    try:
        tam.rmdir()
    except OSError:
        pass
    return True


def model_nap_duoc(py, m):
    r = subprocess.run([str(py), "-c", "from faster_whisper import WhisperModel; WhisperModel('%s', device='cpu', compute_type='int8', download_root=r'%s', local_files_only=True); print('NAP-DUOC')"
                        % (m, NHA / "models")], capture_output=True, text=True)
    return r.returncode == 0 and "NAP-DUOC" in r.stdout


def tai_model_whisper(py, m, chi_curl=False):
    """Python trước; đứng quá EDIT_AI_CHO_TAI giây (mặc định 240) hoặc lỗi thì chuyển sang curl."""
    if m not in MODEL_WHISPER:
        print("  !! Chỉ có model small hoặc medium.")
        return False
    if model_nap_duoc(py, m):
        print("  model %s đã có sẵn và nạp được" % m)
        return True
    cho = int(os.environ.get("EDIT_AI_CHO_TAI") or 240)
    kq = "bo-qua" if (chi_curl or os.environ.get("EDIT_AI_TAI_CURL")) else tai_whisper_python(py, m, cho)
    if kq != "xong" and not tai_whisper_curl(m):
        print("  !! Chưa tải được model %s. Kiểm mạng rồi chạy lại: python cai-dat.py --chi-tai-model %s" % (m, m))
        return False
    ok = model_nap_duoc(py, m)
    print("  model %s: %s" % (m, "nạp được, xong" if ok else "tải xong nhưng chưa nạp được, báo người hỗ trợ"))
    return ok


def kiem(py):
    thieu = []
    print("KIỂM MÁY")
    print("  Python %s: %s" % (sys.version.split()[0], sys.executable))
    for ten in ("ffmpeg", "ffprobe"):
        p = shutil.which(ten)
        if not p and sys.platform == "win32":
            goc = Path(os.environ.get("LOCALAPPDATA") or "") / "Programs" / "ffmpeg"
            ung = sorted(goc.glob("**/bin/%s.exe" % ten))
            p = str(ung[-1]) if ung else None
        print("  %-8s %s" % (ten, p or "CHƯA CÓ"))
        if not p:
            thieu.append(ten)
    print("  rclone   %s   (chỉ cần khi đẩy source lên Google Drive)" % (shutil.which("rclone") or "chưa có"))
    kq = subprocess.run([str(py), "-c", "import PIL,numpy,cv2,faster_whisper;print('PIL %s numpy %s cv2 %s faster-whisper %s' % (PIL.__version__,numpy.__version__,cv2.__version__,faster_whisper.__version__))"],
                        capture_output=True, text=True)
    ok_lib = kq.returncode == 0
    print("  thư viện %s" % (kq.stdout.strip().splitlines()[-1] if ok_lib else "THIẾU (chạy cai-dat.py không kèm --chi-kiem)"))
    if not ok_lib:
        thieu.append("thu-vien")
    fo = [d for d in FONT_DAM if (NHA / "font" / ("BeVietnamPro-%s.ttf" % d)).exists()]
    print("  font Be Vietnam Pro: %s" % (", ".join(fo) if fo else "CHƯA CÓ"))
    if len(fo) < 3:
        thieu.append("font")
    print("  thư mục nhạc: tự chép nhạc CÓ QUYỀN DÙNG vào thư mục nhac/ của dự án (bộ skill không kèm nhạc)")
    return thieu


def chep_skill(args):
    thay = "--thay" in args
    if "--dich" in args:
        dich = [Path(args[args.index("--dich") + 1]).expanduser()]
        bat_buoc = dich
    else:
        h = Path.home()
        dich = [h / ".gemini" / "config" / "skills", h / ".gemini" / "antigravity" / "skills", h / ".claude" / "skills", h / ".codex" / "skills"]
        bat_buoc = [dich[0]] if (h / ".gemini").exists() else []
    da, co = [], []
    for d in dich:
        goc = d.parent.parent if d.parent.name in ("config", "antigravity") else d.parent
        if d not in bat_buoc and not goc.exists():
            continue
        if d.name == "skills" and d.parent.name == "antigravity" and not d.parent.exists():
            continue
        for s in SKILLS:
            nguon = AQUI / s
            if not nguon.is_dir():
                print("  !! thiếu thư mục skill", nguon)
                continue
            dd = d / s
            if dd.exists() and not thay:
                co.append(dd)
                continue
            d.mkdir(parents=True, exist_ok=True)
            if dd.exists():
                shutil.rmtree(dd)
            shutil.copytree(nguon, dd, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            if s == "footage-manager":                       # để skill đầu tiên tự chạy được cai-dat.py khi thiếu ffmpeg/thư viện
                shutil.copy2(Path(__file__).resolve(), dd / "scripts" / "cai-dat.py")
            da.append(dd)
    if da:
        print("ĐÃ CHÉP %d skill vào:" % len(da))
        for x in sorted({str(p.parent) for p in da}):
            print("  ", x)
    if not da and not co:
        print("Không thấy trợ lý AI nào để chép (không có ~/.gemini, ~/.claude, ~/.codex). Dùng --dich \"thư mục\" để chỉ nơi chép.")
    if co:
        print("\nCÓ SKILL CÙNG TÊN ĐÃ CÀI SẴN (%d nơi). Chưa đè gì cả." % len(co))
        print("Hỏi người dùng có muốn thay bằng bản mới không. Nếu có, chạy lại cùng lệnh kèm: --thay")
        return 3
    return 0


def main():
    args = sys.argv[1:]
    if "--chi-chep" in args:
        sys.exit(chep_skill(args))
    if "--chi-tai-model" in args:
        i = args.index("--chi-tai-model")
        m = args[i + 1] if len(args) > i + 1 else "small"
        py = venv_py() if (venv_py().exists() and "--khong-venv" not in args) else sys.executable
        sys.exit(0 if tai_model_whisper(py, m, "--tai-model-curl" in args) else 1)
    py = venv_py() if (venv_py().exists() and "--khong-venv" not in args) else sys.executable
    if "--chi-kiem" in args:
        t = kiem(py)
        sys.exit(1 if t else 0)
    print("1/5 ffmpeg")
    if not shutil.which("ffmpeg") or "--cai-ffmpeg" in args:
        if "--cai-ffmpeg" in args or sys.platform == "win32":
            cai_ffmpeg()
        else:
            print("  Chưa có ffmpeg. Mac: brew install ffmpeg (hoặc chạy lại kèm --cai-ffmpeg)")
    if "--cai-rclone" in args:
        print("   rclone")
        cai_rclone()
    print("2/5 Thư viện Python (pillow, numpy, opencv, faster-whisper)")
    py = cai_thu_vien("--khong-venv" in args)
    print("3/5 Font Be Vietnam Pro (giấy phép OFL, từ Google Fonts)")
    tai_font()
    print("   Model dò người (để chữ không đè lên người)")
    tai_model_nguoi()
    tai_model_tu_the()
    if "--tai-model" in args:
        m = args[args.index("--tai-model") + 1] if len(args) > args.index("--tai-model") + 1 else "small"
        print("   tải model nhận dạng giọng nói", m)
        tai_model_whisper(py, m, "--tai-model-curl" in args)
    print("4/5 Chép skill vào trợ lý AI")
    rc = chep_skill(args)
    print("5/5 Kiểm lại")
    t = kiem(py)
    if t:
        print("\nCÒN THIẾU:", ", ".join(t))
    print("\nXONG. Mở lại Antigravity, tạo thư mục dự án, thả clip vào rồi nói: \"quản lý source trong thư mục này\".")
    sys.exit(rc)


if __name__ == "__main__":
    main()
