#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cài đồ nghề cho bộ skill dựng video có máy soát: kiểm máy, thư viện Python (venv ~/skill-venv), font, model dò người và tư thế, model nhận dạng giọng nói.

    python cai-dat.py                 kiểm máy + cài thư viện vào venv riêng + tải font và model dò người/tư thế   (Mac: python3)
    python cai-dat.py --chi-kiem      chỉ kiểm máy, không cài gì
    python cai-dat.py --cai-ffmpeg    tự cài ffmpeg (Mac: brew; Windows: winget hoặc tải zip, cài vào thư mục người dùng)
    python cai-dat.py --cai-rclone    tự cài rclone (chỉ cần khi đẩy source lên Google Drive, tuỳ chọn)
    python cai-dat.py --tai-model small|medium   tải sẵn model nhận dạng giọng nói (small khoảng 460 MB, medium khoảng 1,5 GB)
    python cai-dat.py --chi-tai-model small|medium   chỉ tải model (không cài gì khác)
    python cai-dat.py --tai-model-curl           bỏ qua cách tải bằng Python, tải thẳng từng file bằng curl
    python cai-dat.py --khong-venv    cài thư viện vào Python đang chạy thay vì venv riêng

Venv ở ~/skill-venv (đổi bằng EDIT_AI_VENV); font và model ở ~/.edit-ai (đổi bằng EDIT_AI_HOME). Không đổi PATH, không cài gì toàn máy.
Cần mạng ở lần cài (tải thư viện, font, model). Dùng thật xong thì chạy ngoại tuyến.

Tải model nhận dạng giọng: thử bằng Python (huggingface) trước. Sau EDIT_AI_CHO_TAI giây (mặc định 240)
mà thư mục model không nhận thêm byte nào thì dừng và tải từng file bằng curl (Mac, Windows 10 trở lên đều có sẵn),
đặt đúng cấu trúc thư mục cache mà các skill tìm model. Tải dở thì chạy lại là tải tiếp, không tải lại từ đầu.
"""
import sys
sys.dont_write_bytecode = True
import functools
import hashlib
import json
import os
import shutil
import subprocess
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

NHA = Path(os.environ.get("EDIT_AI_HOME") or (Path.home() / ".edit-ai"))
VENV = Path(os.environ.get("EDIT_AI_VENV") or (Path.home() / "skill-venv"))
# OpenCV 5 đã bỏ bộ dò mặt Haar nên ghim <5
LIBS = ["pillow", "numpy", "opencv-python-headless>=4.9,<5", "faster-whisper"]
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-%s.ttf"
FONT_DAM = ["Black", "ExtraBold", "Bold", "Regular"]
URL_FFMPEG_WIN = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
URL_RCLONE_WIN = "https://downloads.rclone.org/rclone-current-windows-amd64.zip"


def chay(lenh, **kw):
    print("  $", " ".join(str(x) for x in lenh))
    return subprocess.run([str(x) for x in lenh], **kw).returncode == 0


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
        print("  đã cài vào", ung[-1].parent, "(các skill tự tìm ở thư mục này, không cần đổi PATH)")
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
        VENV.parent.mkdir(parents=True, exist_ok=True)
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


def dung_tu_the():
    """Model dò tư thế chỉ dùng cho luật \"3 giây đầu\" (và giơ tay, áo rộng khi bật luật) của skill dựng: skill không có script dựng thì khỏi tải."""
    aqui = Path(__file__).resolve().parent
    return any((aqui / n).exists() for n in ("dung.py", "dung_tuong_thuat.py"))


def tai_model_tu_the():
    if not dung_tu_the():
        print("  bỏ qua model dò tư thế: skill này không dựng video (skill narrated-video tự tải khi cài)")
        return
    f = NHA / "models" / "yolov8n-pose.onnx"
    if f.exists() and f.stat().st_size > 10_000_000:
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    url = "https://huggingface.co/Xenova/yolov8n-pose/resolve/main/onnx/model.onnx"
    try:
        print("  tải model dò tư thế YOLOv8n-pose (13 MB, trọng số AGPL-3.0 của Ultralytics, chỉ dùng để soát nội bộ; dùng cho luật \"3 giây đầu phải có mặt người\" của narrated-video, và cho giơ tay/áo rộng nếu bạn bật hai luật đó)")
        urllib.request.urlretrieve(url, f)
        if f.stat().st_size < 10_000_000:
            f.unlink()
            raise RuntimeError("file tải về quá nhỏ")
    except Exception as e:
        print("  !! Tải model dò tư thế lỗi:", e, "- chốt \"3 giây đầu phải có mặt người\" (và giơ tay/áo rộng nếu đã bật) tạm bỏ qua; chạy lại cai-dat.py khi có mạng.")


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
        print("  !! Chưa tải được model %s. Kiểm mạng rồi chạy lại: \"%s\" \"%s\" --chi-tai-model %s" % (m, sys.executable, Path(__file__).resolve(), m))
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
    print("  rclone   %s   (chỉ cần khi đẩy source lên Google Drive, tuỳ chọn)" % (shutil.which("rclone") or "chưa có"))
    kq = subprocess.run([str(py), "-c", "import PIL,numpy,cv2,faster_whisper;print('PIL %s numpy %s cv2 %s faster-whisper %s' % (PIL.__version__,numpy.__version__,cv2.__version__,faster_whisper.__version__)); "
                         "assert hasattr(cv2,'CascadeClassifier'), 'OPENCV5'"], capture_output=True, text=True)
    ok_lib = kq.returncode == 0
    if ok_lib:
        print("  thư viện %s" % kq.stdout.strip().splitlines()[-1])
    elif "OPENCV5" in (kq.stderr or ""):
        print("  thư viện OpenCV 5 không có bộ dò mặt. Cài bản cũ hơn: %s -m pip install \"opencv-python-headless>=4.9,<5\"" % py)
    else:
        print("  thư viện THIẾU (chạy cai-dat.py không kèm --chi-kiem)")
    if not ok_lib:
        thieu.append("thu-vien")
    fo = [d for d in FONT_DAM if (NHA / "font" / ("BeVietnamPro-%s.ttf" % d)).exists()]
    print("  font Be Vietnam Pro: %s" % (", ".join(fo) if fo else "CHƯA CÓ"))
    if len(fo) < 3:
        thieu.append("font")
    co = (NHA / "models" / "yolox_nano.onnx").exists()
    print("  model dò người: %s" % ("có" if co else "chưa có (bộ dò người dự phòng kém chính xác hơn; chữ vẫn đặt được; ô \"máy không thấy người\" của video-quality-check không kết luận)"))
    co = (NHA / "models" / "yolov8n-pose.onnx").exists()
    if dung_tu_the():
        print("  model dò tư thế: %s" % ("có" if co else "chưa có (chốt \"3 giây đầu có mặt người\" và giơ tay/áo rộng khi bật luật tạm bỏ qua)"))
    else:
        print("  model dò tư thế: %s (skill này không dựng video nên KHÔNG cần; chỉ skill narrated-video dùng)" % ("có" if co else "chưa có"))
    for m in MODEL_WHISPER:
        co = bool(list((NHA / "models" / ("models--" + MODEL_WHISPER[m].replace("/", "--"))).glob("snapshots/*/model.bin")))
        print("  model nhận dạng giọng nói %s: %s" % (m, "có" if co else "chưa có (tải bằng --chi-tai-model %s)" % m))
    print("  thư mục nhạc: tự chép nhạc CÓ QUYỀN DÙNG vào thư mục nhac/ của dự án (bộ skill không kèm nhạc)")
    return thieu


def main():
    args = sys.argv[1:]
    if "--chi-tai-model" in args:
        i = args.index("--chi-tai-model")
        m = args[i + 1] if len(args) > i + 1 else "small"
        py = venv_py() if (venv_py().exists() and "--khong-venv" not in args) else sys.executable
        sys.exit(0 if tai_model_whisper(py, m, "--tai-model-curl" in args) else 1)
    py = venv_py() if (venv_py().exists() and "--khong-venv" not in args) else sys.executable
    if "--chi-kiem" in args:
        t = kiem(py)
        sys.exit(1 if t else 0)
    print("1/4 ffmpeg")
    if not shutil.which("ffmpeg") or "--cai-ffmpeg" in args:
        if "--cai-ffmpeg" in args or sys.platform == "win32":
            cai_ffmpeg()
        else:
            print("  Chưa có ffmpeg. Mac: brew install ffmpeg (hoặc chạy lại kèm --cai-ffmpeg)")
    if "--cai-rclone" in args:
        print("   rclone")
        cai_rclone()
    print("2/4 Thư viện Python (pillow, numpy, opencv, faster-whisper)")
    py = cai_thu_vien("--khong-venv" in args)
    print("3/4 Font Be Vietnam Pro (giấy phép OFL, từ Google Fonts) và model dò người, dò tư thế")
    tai_font()
    tai_model_nguoi()
    tai_model_tu_the()
    if "--tai-model" in args:
        m = args[args.index("--tai-model") + 1] if len(args) > args.index("--tai-model") + 1 else "small"
        print("   tải model nhận dạng giọng nói", m)
        tai_model_whisper(py, m, "--tai-model-curl" in args)
    print("4/4 Kiểm lại")
    t = kiem(py)
    if t:
        print("\nCÒN THIẾU:", ", ".join(t))
    print("\nXONG. Model nhận dạng giọng nói chưa tải thì chạy: \"%s\" \"%s\" --chi-tai-model small" % (sys.executable, Path(__file__).resolve()))
    sys.exit(1 if t else 0)


if __name__ == "__main__":
    main()
