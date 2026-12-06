# -*- coding: utf-8 -*-
"""Mã dùng chung của bộ skill dựng video (mỗi skill chép một bản giống hệt vào scripts/ để skill tự chạy được một mình).

Chỉ dùng Python thuần + ffmpeg + Pillow/numpy/opencv. Chạy được trên Mac và Windows.
Luật máy: mỗi lúc chỉ 1 ffmpeg, KHÔNG nối ống nhiều ffmpeg; mọi lệnh ffmpeg có hạn cứng.
"""
import sys
sys.dont_write_bytecode = True
import functools
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

print = functools.partial(print, flush=True)
for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

W, H, FPS = 1080, 1920, 30
VANG = (255, 225, 77)          # #FFE14D
TRANG = (255, 255, 255)
NHA = Path(os.environ.get("EDIT_AI_HOME") or (Path.home() / ".edit-ai"))
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".mts", ".webm"}
AUDIO_EXT = {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"}


# ---------------------------------------------------------------- luật nội dung tuỳ chọn (công tắc)
# Các luật dưới đây viết riêng cho một kiểu kênh (người quay thể thao/đi bộ), nên MẶC ĐỊNH TẮT. Bật bằng <dự-án>/luat-noi-dung.json
# (xem vi-du/luat-noi-dung-mau.json). Tắt = máy không dò, không báo lỗi, không đòi cảnh phụ che; mã chấm tương ứng bị từ chối.
LUAT_MAC_DINH = {
    "gio_tay": False,                    # L1: đoạn giơ/vẫy tay buộc cảnh phụ che; cột Tay của bản phân tích; trường cu_chi_tay; máy dò tay
    "cam_dien_thoai_dau_clip": False,    # L2: cảnh cầm điện thoại ở đầu clip
    "chan_dat": False,                   # L3: cảnh chân đất
    "ten_thiet_bi": False,               # L7: nhắc tên thiết bị quay; tieu_de đối chiếu tu-cam.txt
    "ao_rong": False,                    # L8: cảnh chúi xuống thân áo/áo rộng; máy dò tư thế cho phần này
}
LUAT_MA_L = {"gio_tay": "L1", "cam_dien_thoai_dau_clip": "L2", "chan_dat": "L3", "ten_thiet_bi": "L7", "ao_rong": "L8"}
LUAT_TAT_BAO = "luật này đang tắt trong luat-noi-dung.json; bật lên nếu kênh bạn cần, hoặc bỏ mục này"


def luat_noi_dung(du_an=None):
    """Công tắc luật nội dung: đọc <du_an>/luat-noi-dung.json (nếu có) chồng lên LUAT_MAC_DINH. Mỗi khoá là true/false.
    Dòng bắt đầu bằng // hoặc # và khoá bắt đầu bằng _ là chú thích. Khoá lạ hoặc giá trị không phải true/false thì báo lỗi rõ."""
    ra = dict(LUAT_MAC_DINH)
    f = Path(du_an) / "luat-noi-dung.json" if du_an else None
    if f is not None and f.exists():
        try:
            chu = "\n".join(d for d in f.read_text(encoding="utf-8-sig").splitlines() if not d.strip().startswith(("//", "#")))
            j = json.loads(chu or "{}")
        except Exception as e:
            raise Loi("luat-noi-dung.json không đọc được (%s). Sửa theo vi-du/luat-noi-dung-mau.json." % e)
        if not isinstance(j, dict):
            raise Loi("luat-noi-dung.json phải là một đối tượng {\"gio_tay\": true, ...}.")
        for k, v in j.items():
            if str(k).startswith("_"):
                continue
            if k not in LUAT_MAC_DINH:
                raise Loi("luat-noi-dung.json: khoá \"%s\" không có. Các khoá hợp lệ: %s." % (k, ", ".join(LUAT_MAC_DINH)))
            if not isinstance(v, bool):
                raise Loi("luat-noi-dung.json: \"%s\" phải là true hoặc false (đang là %r)." % (k, v))
            ra[k] = v
    return ra


def tu_cam(du_an=None):
    """Danh sách từ khoá tên thiết bị quay mà người dùng KHÔNG muốn nhắc trên hình/lời (mỗi dòng một từ).
    Chỉ khi luật ten_thiet_bi bật: đọc tu-cam.txt trong thư mục dự án; luật tắt hoặc không có file thì danh sách rỗng."""
    ra = []
    if du_an and not luat_noi_dung(du_an)["ten_thiet_bi"]:
        return ra
    for d in [Path(du_an)] if du_an else []:
        f = d / "tu-cam.txt"
        if f.exists():
            for dong in f.read_text(encoding="utf-8-sig").splitlines():
                dong = dong.strip().lower()
                if dong and not dong.startswith("#"):
                    ra.append(dong)
    return ra


class Loi(Exception):
    """Lỗi có thông báo rõ để người dùng/mô hình đọc và sửa."""


# ---------------------------------------------------------------- lệnh in ra cho bước tiếp theo
AQUI = Path(__file__).resolve().parent          # thư mục scripts của skill đang chạy


def _q(a):
    a = str(a)
    return a if re.fullmatch(r"[\w.\-/:=#+]+", a) and a else '"%s"' % a.replace('"', '\\"')


def lenh(script, *args, skill=None):
    """Lệnh chạy được ngay (đường dẫn đầy đủ, có nháy kép) để in cho bước tiếp theo.
    script nằm cùng thư mục scripts với file này, hoặc trong skill khác cài cạnh (skill="ten-skill").
    Không thấy script đó trên máy thì trả câu nói rõ điều đó thay vì in đường dẫn không có thật."""
    d = AQUI if not skill else AQUI.parent.parent / skill / "scripts"
    f = d / script
    if skill and not f.exists():
        return "(skill %s chưa cài cạnh skill này, nên chưa có lệnh để in; cài đủ sáu skill của bộ rồi chạy tiếp)" % skill
    py = sys.executable or "python"
    return ("& " if os.name == "nt" else "") + " ".join(['"%s"' % py, '"%s"' % f] + [_q(a) for a in args])


# ---------------------------------------------------------------- môi trường
def venv_python():
    v = Path(os.environ.get("EDIT_AI_VENV") or (Path.home() / "skill-venv"))
    p = v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return p if p.exists() else None


def vao_venv():
    """Gọi ở đầu mỗi script: nếu đã có venv của bộ skill thì chạy lại chính script bằng Python của venv."""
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


def _nhap_bo_objc(t):
    """Nhập thư viện t. Trên Mac, opencv (cv2) và av (của faster-whisper) cùng mang một bản libavdevice nên hệ điều hành in hai dòng "objc[...]: Class AVFFrameReceiver
    is implemented in both ... cv2 ... and ... av ..." ở lần nhập thứ hai. Bộ này không dùng thiết bị quay của AVFoundation nên dòng đó vô hại: chặn ĐÚNG hai dòng đó, mọi chữ
    khác in ra stderr vẫn được giữ nguyên."""
    if sys.platform != "darwin" or t not in ("cv2", "faster_whisper", "av"):
        return __import__(t)
    import tempfile
    try:
        sys.stderr.flush()
        luu = os.dup(2)
        tmp = tempfile.TemporaryFile()
        os.dup2(tmp.fileno(), 2)
    except Exception:
        return __import__(t)
    try:
        return __import__(t)
    finally:
        try:
            os.dup2(luu, 2)
            os.close(luu)
            tmp.seek(0)
            for dong in tmp.read().decode("utf-8", "replace").splitlines():
                if not (dong.startswith("objc[") and "is implemented in both" in dong):
                    print(dong, file=sys.stderr)
            tmp.close()
        except Exception:
            pass


def can_thu_vien(*ten):
    """Báo thiếu thư viện bằng tiếng Việt thay vì traceback."""
    thieu = []
    for t in ten:
        try:
            _nhap_bo_objc(t)
        except Exception:
            thieu.append(t)
    if thieu:
        sys.exit("THIẾU thư viện Python: %s. Chạy: %s rồi chạy lại lệnh vừa rồi." % (", ".join(thieu), lenh("cai-dat.py")))


def exe(ten):
    p = shutil.which(ten)
    if p:
        return p
    if os.name == "nt":
        goc = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "Programs" / "ffmpeg"
        ung = sorted(goc.glob("**/bin/%s.exe" % ten))
        if ung:
            return str(ung[-1])
    sys.exit("THIẾU %s. Chạy: %s --cai-ffmpeg (hoặc tự cài ffmpeg theo hướng dẫn của hệ điều hành) rồi chạy lại." % (ten, lenh("cai-dat.py")))


# ---------------------------------------------------------------- chạy lệnh
def tien_trinh_song(pid):
    """True nếu tiến trình pid còn chạy. Mac/Linux: os.kill(pid, 0). Windows: OpenProcess + GetExitCodeProcess
    (KHÔNG dùng os.kill vì trên Windows nó kết thúc luôn tiến trình)."""
    try:
        pid = int(pid)
    except Exception:
        return True
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            k = ctypes.WinDLL("kernel32", use_last_error=True)
            k.OpenProcess.restype = ctypes.c_void_p
            k.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
            k.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
            k.CloseHandle.argtypes = [ctypes.c_void_p]
            h = k.OpenProcess(0x1000, 0, pid)               # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return ctypes.get_last_error() == 5          # 5 = bị từ chối quyền: tiến trình vẫn đang chạy; còn lại là không tồn tại
            ma = ctypes.c_ulong()
            ok = k.GetExitCodeProcess(h, ctypes.byref(ma))
            k.CloseHandle(h)
            return (not ok) or ma.value == 259               # 259 = STILL_ACTIVE
        except Exception:
            return True
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except Exception:
        return True


class _Khoa:
    """Khoá liên tiến trình: toàn máy chỉ 1 ffmpeg (hoặc 1 whisper) của bộ skill chạy mỗi lúc.
    Tệp khoá ghi mã tiến trình (pid) đang giữ; tiến trình đó đã chết thì khoá bị gỡ ngay, không phải đợi 1 giờ."""

    def __init__(self, ten="ffmpeg"):
        self.ten = ten
        self.f = Path(tempfile.gettempdir()) / ("edit-ai-%s.lock" % ten)

    def _pid_giu(self):
        try:
            return int(self.f.read_text(encoding="utf-8", errors="replace").strip())
        except Exception:
            return None                                       # tệp vừa tạo chưa kịp ghi pid, hoặc đọc lỗi: chưa kết luận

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
                    pid = self._pid_giu()
                    if pid is not None and not tien_trinh_song(pid):
                        if self._pid_giu() == pid:             # đọc lại ngay trước khi gỡ, tránh gỡ nhầm khoá mới của tiến trình khác
                            self.f.unlink()
                            continue
                    elif time.time() - self.f.stat().st_mtime > 3600:      # còn sống mà khoá cũ quá 1 giờ: coi như treo
                        self.f.unlink()
                        continue
                except Exception:
                    pass
                if time.time() - bat_dau > 1800:
                    raise Loi("Đợi quá 30 phút mà tiến trình %s khác vẫn chiếm khoá (%s). Kiểm tra tiến trình đang chạy." % (self.ten, self.f))
                time.sleep(1.0)

    def __exit__(self, *a):
        try:
            self.f.unlink()
        except Exception:
            pass


def khoa(ten):
    """with chung.khoa('whisper'): chỉ một tiến trình mỗi lúc."""
    return _Khoa(ten)


def ffmpeg(args, han=900, info=False):
    """Chạy ĐÚNG 1 ffmpeg, tuần tự, có hạn cứng (giây). Trả về stderr khi info=True."""
    lenh = [exe("ffmpeg"), "-nostdin", "-hide_banner", "-v", "info" if info else "error", "-y"] + [str(a) for a in args]
    with _Khoa():
        try:
            r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=han)
        except subprocess.TimeoutExpired:
            raise Loi("ffmpeg quá hạn %d giây, đã dừng. Lệnh: %s" % (han, " ".join(lenh[:12])))
    if r.returncode != 0:
        raise Loi("ffmpeg lỗi (mã %d): %s\nLệnh: %s" % (r.returncode, r.stderr.strip()[-1500:], " ".join(lenh)))
    return r.stderr


def thong_so(p):
    """ffprobe một file: dai, w, h, fps, co_am, codec, tao_luc (chuỗi ISO), xoay."""
    r = subprocess.run([exe("ffprobe"), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    if r.returncode:
        raise Loi("ffprobe không đọc được %s: %s" % (p, r.stderr.strip()[-300:]))
    j = json.loads(r.stdout or "{}")
    vs = [s for s in j.get("streams", []) if s.get("codec_type") == "video" and s.get("width")
          and s.get("codec_name") not in ("mjpeg", "png")]
    if not vs:
        vs = [s for s in j.get("streams", []) if s.get("codec_type") == "video" and s.get("width")]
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
    tao = (fm.get("tags") or {}).get("creation_time") or (v.get("tags") or {}).get("creation_time") or ""
    try:
        dai = float(fm.get("duration") or v.get("duration") or 0)
    except Exception:
        dai = 0.0
    return {"dai": dai, "w": w, "h": h, "fps": round(fps, 3), "co_am": bool(au), "codec": v.get("codec_name", ""),
            "tao_luc": tao, "xoay": xoay, "kich_thuoc": int(fm.get("size") or 0),
            "sample_rate": int(au[0].get("sample_rate") or 0) if au else 0,
            "kenh_am": int(au[0].get("channels") or 0) if au else 0,
            "pix_fmt": v.get("pix_fmt", ""), "bit_rate": int(fm.get("bit_rate") or 0)}


def md5_file(p, khoi=1 << 22):
    h = hashlib.md5()
    with open(p, "rb") as f:
        while True:
            b = f.read(khoi)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- json, thư mục dự án
def doc_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise Loi("Không thấy file %s" % p)
    except UnicodeDecodeError:
        raise Loi("File %s không phải văn bản UTF-8 (có thể là file rác ._ của ổ đĩa). Bỏ qua file này." % p)
    except json.JSONDecodeError as e:
        raise Loi("File %s không phải JSON hợp lệ: %s (dòng %d, cột %d). Sửa dấu phẩy/ngoặc rồi chạy lại." % (p, e.msg, e.lineno, e.colno))


def ghi_json(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def du_an_tu_dong(args_du_an=None):
    """Thư mục dự án: --du-an hoặc thư mục đang đứng."""
    p = Path(args_du_an).expanduser().resolve() if args_du_an else Path.cwd().resolve()
    for t in ("source", "phan-tich", "nhac", "ke-hoach", "xuat", "tam"):
        (p / t).mkdir(parents=True, exist_ok=True)
    return p


def tim_clip(du_an, ten):
    for d in (Path(du_an) / "source", Path(du_an)):
        for e in sorted(VIDEO_EXT):
            f = d / (ten + e)
            if f.exists():
                return f
    raise Loi("Không thấy clip '%s' trong %s/source. Xem tên chuẩn trong so-source.csv." % (ten, du_an))


def ban_xem_nhe(du_an, ten):
    """Đường dẫn bản xem nhẹ 540p của clip nếu có (giải mã nhanh hơn nhiều so với clip 4K gốc), không thì clip nguồn. Dùng cho các phép dò tư thế."""
    for e in sorted(VIDEO_EXT):
        f = Path(du_an) / "xem-nhe" / (ten + e)
        if f.exists() and f.stat().st_size > 1000:
            return f
    return tim_clip(du_an, ten)


def doc_phan_tich(du_an, ten):
    f = Path(du_an) / "phan-tich" / (ten + ".json")
    if not f.exists():
        raise Loi("Chưa có phan-tich/%s.json: chạy skill footage-analysis cho clip này trước." % ten)
    j = doc_json(f)
    if not isinstance(j.get("thoi_luong"), (int, float)) or isinstance(j.get("thoi_luong"), bool):
        # bản phân tích viết tay có thể thiếu thoi_luong: lấy từ số đo của lưới (.do.json), không có thì ffprobe clip
        dai = None
        fd = Path(du_an) / "phan-tich" / (ten + ".do.json")
        if fd.exists():
            try:
                dai = float(doc_json(fd)["thoi_luong"])
            except Exception:
                dai = None
        if dai is None:
            dai = float(thong_so(tim_clip(du_an, ten))["dai"])
        j["thoi_luong"] = dai
    return j


def doan_dung_duoc(pt, tu, den, dung_sai=0.05):
    """True nếu [tu, den] nằm trọn trong các đoạn dung_duoc=true liền nhau của bản phân tích."""
    cur = tu
    for d in sorted(pt.get("doan", []), key=lambda x: x["tu"]):
        if d["den"] <= cur + 1e-6:
            continue
        if d["tu"] > cur + dung_sai:
            return False
        if not d.get("dung_duoc"):
            return False
        cur = d["den"]
        if cur >= den - dung_sai:
            return True
    return cur >= den - dung_sai


def doan_chua(pt, t):
    for d in pt.get("doan", []):
        if d["tu"] - 1e-6 <= t < d["den"] + 1e-6:
            return d
    return None


def bao_loi_ke_hoach(ds, ten="ke-hoach.json"):
    if ds:
        print("KẾ HOẠCH SAI (%d lỗi). Sửa %s theo từng dòng rồi chạy lại, KHÔNG tự đổi script:" % (len(ds), ten))
        for i, l in enumerate(ds, 1):
            print("  %d. %s" % (i, l))
        sys.exit(2)


def co_tu_cam(chu, du_an=None):
    t = (chu or "").lower()
    return [x for x in tu_cam(du_an) if x in t]


# ---------------------------------------------------------------- khung hình 9:16
def hinh_cat(w, h, cx=0.5, cy=0.5, z=1.0):
    """Cửa sổ cắt 9:16 trong khung w×h: trả (cw, ch, x0, y0) số nguyên chẵn."""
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
    return cw, ch, x0, y0


SCALE = "scale=%d:%d:flags=lanczos+accurate_rnd+full_chroma_int,setsar=1" % (W, H)


def vf_khung(w, h, cx=0.5, cy=0.5, z=1.0):
    """Chuỗi bộ lọc đưa mọi nguồn về 1080×1920 (cắt giữa hoặc theo cx, cy)."""
    cw, ch, x0, y0 = hinh_cat(w, h, cx, cy, z)
    if (cw, ch) == (w, h):
        return SCALE
    return "crop=%d:%d:%d:%d,%s" % (cw, ch, x0, y0, SCALE)


def vf_khung_dong(w, h, x_t, cy=0.5, z=1.0):
    """Cắt bám theo mặt: x_t = (cx0, cx_vx) nghĩa là tâm cắt (tỉ lệ) = cx0 + vx*t, t tính từ đầu cảnh."""
    cw, ch, _, y0 = hinh_cat(w, h, 0.5, cy, z)
    cx0, vx = x_t
    bieu = "min(max((%.5f+%.6f*t)*%d-%d/2,0),%d)" % (cx0, vx, w, cw, w - cw)
    return "crop=%d:%d:x='%s':y=%d,%s" % (cw, ch, bieu, y0, SCALE)


# ---------------------------------------------------------------- font và chữ
def tim_font(dam="Black"):
    """Tìm Be Vietnam Pro đúng độ đậm (Black, ExtraBold, Bold, Regular)."""
    ten = "BeVietnamPro-%s.ttf" % dam
    ds = [Path(__file__).resolve().parent.parent / "font" / ten, NHA / "font" / ten]
    for d in ds:
        if d.exists():
            return str(d)
    # phương án cuối: font hệ thống có đủ dấu tiếng Việt
    for f in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
              "C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if Path(f).exists():
            print("CẢNH BÁO: chưa có font Be Vietnam Pro, tạm dùng %s. Chạy %s để tải font." % (f, lenh("cai-dat.py")))
            return f
    raise Loi("Không có font nào. Chạy %s để tải Be Vietnam Pro." % lenh("cai-dat.py"))


def _pil():
    can_thu_vien("PIL")
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    return Image, ImageDraw, ImageFilter, ImageFont


def _bo_sao(chu):
    return re.sub(r"\*", "", chu or "")


def cat_dong(chu, font, rong):
    """Chia chữ làm 1 hoặc 2 dòng cân nhau, mỗi dòng ≤ rong px. Trả None nếu không vừa 2 dòng."""
    tu = chu.split()
    if not tu:
        return None
    dai = lambda s: font.getlength(s)
    if len(chu) <= 14 and dai(chu) <= rong:
        return [chu]
    best = None
    for i in range(1, len(tu)):
        if re.fullmatch(r"\d+(?:[.,]\d+)?", tu[i - 1]) and re.fullmatch(_DON_VI_IN, tu[i], flags=re.IGNORECASE):
            continue  # không ngắt dòng giữa số và đơn vị ("5 / KM")
        a, b = " ".join(tu[:i]), " ".join(tu[i:])
        m = max(dai(a), dai(b))
        if m <= rong and (best is None or m < best[0]):
            best = (m, [a, b])
    if best:
        return best[1]
    if dai(chu) <= rong:
        return [chu]
    return None


def vua_chu(chu, co_toi_thieu=72, rong=860, co_max=None):
    """Kiểm chữ thẻ có vừa ≤2 dòng, cỡ ≥ co_toi_thieu trong rộng 860 px (x 60–920) không. Trả (ok, cỡ, dòng)."""
    _, _, _, ImageFont = _pil()
    t = _bo_sao(chu_hien_thi(chu)).upper()
    co = min(int(0.105 * W), co_max or 10 ** 6)
    fp = tim_font("Black")
    while co >= co_toi_thieu:
        f = ImageFont.truetype(fp, co)
        d = cat_dong(t, f, rong)
        if d and len(d) <= 2:
            return True, co, d
        co = int(co * 0.92)
    return False, 0, []


def chu_cao_theo_mat(y_mat):
    """Đỉnh khối chữ (tỉ lệ chiều cao) theo vị trí dọc của mặt trong khung; None = không thấy mặt."""
    if y_mat is None:
        return 0.30
    if y_mat < 0.30:
        return 0.62
    if y_mat <= 0.60:
        return 0.16
    return 0.30


CHU_DINH_MIN = 0.10      # đỉnh khối chữ không cao hơn y = 0,10 chiều cao (luật Mốc 3B; trên đó dễ sát mép và đè đầu người)
CHU_DAY_MAX = 0.635      # đáy khối chữ chính không thấp hơn 0,635 chiều cao


def ve_the_chu(chu, ra_png, chu_cao=0.30, co_toi_thieu=72, co_max=None):
    """Thẻ chữ loại 1 và 3: Be Vietnam Pro Black, vàng #FFE14D, in hoa, bóng đen lệch, ≤2 dòng, trong vùng an toàn.
    Mép trái ưu tiên x=216, dịch trái nếu tràn mép phải 920. Đáy khối ≤ 0,635 chiều cao. Trả dict hộp chữ."""
    Image, ImageDraw, ImageFilter, ImageFont = _pil()
    ok, co, dong = vua_chu(chu, co_toi_thieu, co_max=co_max)
    if not ok:
        raise Loi("Chữ '%s' quá dài: không vừa 2 dòng với cỡ ≥ %d px. Rút còn ≤ 30 ký tự." % (chu, co_toi_thieu))
    f = ImageFont.truetype(tim_font("Black"), co)
    cach = int(co * 1.16)
    rong = int(max(f.getlength(d) for d in dong))
    x = 216
    if x + rong > 920:
        x = max(60, 920 - rong)
    cao_khoi = cach * len(dong)
    y = int(max(chu_cao, CHU_DINH_MIN) * H)
    if y + cao_khoi > CHU_DAY_MAX * H:
        y = int(max(CHU_DINH_MIN * H, CHU_DAY_MAX * H - cao_khoi))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bong = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    db, dr = ImageDraw.Draw(bong), ImageDraw.Draw(im)
    for i, d in enumerate(dong):
        yy = y + i * cach
        db.text((x + 3, yy + 3), d, font=f, fill=(0, 0, 0, 140))
        db.text((x + 2, yy + 4), d, font=f, fill=(0, 0, 0, 140))
        dr.text((x, yy), d, font=f, fill=VANG + (255,), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im = Image.alpha_composite(bong, im)
    Path(ra_png).parent.mkdir(parents=True, exist_ok=True)
    im.save(ra_png)
    return {"x0": x, "y0": y, "x1": x + rong, "y1": y + cao_khoi, "co": co, "dong": len(dong), "chu_cao": round(y / H, 3)}


def ve_phu_de(tu_list, ra_png):
    """Phụ đề theo cụm (loại 2). tu_list = [(chữ, là_từ_khoá)]. Be Vietnam Pro ExtraBold 84 px giảm dần ≥40 cho vừa 840 px,
    tâm x=490, tâm dòng ở 0,725 chiều cao, trắng + từ khoá vàng, viền đen 3, bóng mờ. Trả dict hộp chữ."""
    Image, ImageDraw, ImageFilter, ImageFont = _pil()
    tu_list = [(chu_hien_thi(w), k) for w, k in tu_list]
    fp = tim_font("ExtraBold")
    co = 84
    while True:
        f = ImageFont.truetype(fp, co)
        sp = f.getlength(" ")
        tong = sum(f.getlength(w) for w, _ in tu_list) + sp * (len(tu_list) - 1)
        if tong <= 840 or co <= 40:
            break
        co -= 2
    dong = [tu_list]
    if tong > 840:       # vẫn tràn ở cỡ 40: chia 2 dòng
        m = len(tu_list) // 2
        dong = [tu_list[:m], tu_list[m:]]
    cach = int(co * 1.2)
    tam_y = int(0.725 * H)
    y0 = tam_y - cach * len(dong) // 2
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bong = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr, db = ImageDraw.Draw(im), ImageDraw.Draw(bong)
    hop = [W, H, 0, 0]
    for i, d in enumerate(dong):
        rong = sum(f.getlength(w) for w, _ in d) + sp * (len(d) - 1)
        x = 490 - rong / 2
        y = y0 + i * cach
        for w, key in d:
            db.text((x + 3, y + 5), w, font=f, fill=(0, 0, 0, 170))
            dr.text((x, y), w, font=f, fill=(VANG if key else TRANG) + (255,), stroke_width=3, stroke_fill=(0, 0, 0, 255))
            x += f.getlength(w) + sp
        hop = [min(hop[0], 490 - rong / 2), min(hop[1], y), max(hop[2], 490 + rong / 2), max(hop[3], y + co)]
    bong = bong.filter(ImageFilter.GaussianBlur(7))
    im = Image.alpha_composite(bong, im)
    im.save(ra_png)
    return {"x0": int(hop[0]), "y0": int(hop[1]), "x1": int(hop[2]), "y1": int(hop[3]), "co": co, "dong": len(dong)}


def ve_nhan(chu, ra_png, y=168):
    """Thẻ tiêu đề nhỏ (hộp vàng bo góc, chữ đen) ở đầu khung."""
    Image, ImageDraw, ImageFilter, ImageFont = _pil()
    chu = chu_hien_thi(chu)
    f = ImageFont.truetype(tim_font("ExtraBold"), 40)
    while f.getlength(chu) > 800 and f.size > 24:
        f = ImageFont.truetype(tim_font("ExtraBold"), f.size - 2)
    rw = int(f.getlength(chu)) + 56
    rh = f.size + 36
    x = int(490 - rw / 2)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x, y, x + rw, y + rh], radius=rh // 2, fill=VANG + (255,))
    d.text((x + 28, y + 14), chu, font=f, fill=(15, 15, 15, 255))
    im.save(ra_png)
    return {"x0": x, "y0": y, "x1": x + rw, "y1": y + rh}


# ---------------------------------------------------------------- mặt người (OpenCV Haar, không cần tải thêm)
def tim_mat_video(duong, mocs, rong_xu_ly=640):
    """Dò mặt lớn nhất ở các mốc giây. Trả danh sách (t, cx, cy, cao) tỉ lệ 0–1 hoặc None nếu không thấy."""
    can_thu_vien("cv2")
    import cv2
    cap = cv2.VideoCapture(str(duong))
    mau = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    kq = []
    for t in mocs:
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000)
        ok, fr = cap.read()
        if not ok:
            kq.append((t, None))
            continue
        h0, w0 = fr.shape[:2]
        k = rong_xu_ly / max(w0, h0)
        if k < 1:
            fr = cv2.resize(fr, (int(w0 * k), int(h0 * k)))
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        hh, ww = g.shape[:2]
        ds = mau.detectMultiScale(g, scaleFactor=1.1, minNeighbors=6, minSize=(int(0.05 * ww), int(0.05 * hh)))
        if len(ds) == 0:
            kq.append((t, None))
            continue
        x, y, w, h = max(ds, key=lambda r: r[2] * r[3])
        kq.append((t, ((x + w / 2) / ww, (y + h / 2) / hh, h / hh)))
    cap.release()
    return kq


def tim_nguoi_video(duong, mocs):
    """Dò người (cả thân, kể cả nhìn từ sau lưng) bằng HOG có sẵn trong OpenCV. Trả [(top, bottom)] tỉ lệ 0–1 của người lớn nhất ở mỗi mốc (None nếu không thấy)."""
    can_thu_vien("cv2")
    import cv2
    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    cap = cv2.VideoCapture(str(duong))
    kq = []
    for t in mocs:
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000)
        ok, fr = cap.read()
        if not ok:
            kq.append(None)
            continue
        h0, w0 = fr.shape[:2]
        k = 480 / h0
        im = cv2.resize(fr, (int(w0 * k), 480))
        rects, _ = hog.detectMultiScale(im, winStride=(8, 8), padding=(8, 8), scale=1.05, hitThreshold=0)
        if len(rects) == 0:
            kq.append(None)
            continue
        x, y, w, h = max(rects, key=lambda r: r[3])
        kq.append((y / 480, (y + h) / 480))
    cap.release()
    return kq


def cao_khoi_chu(chu):
    """Chiều cao (px) khối chữ thẻ sau khi vừa khung."""
    ok, co, dong = vua_chu(chu)
    return int(co * 1.16) * max(1, len(dong)) if ok else 0


def chu_cao_tu_dong(canh_mp4, dai, chu):
    """Đặt chữ thẻ tránh mặt VÀ tránh người: thấy mặt thì theo vị trí mặt; không thấy mặt mà thấy người thì đặt khối chữ ngay phía trên đầu người;
    không thấy gì thì 0,30. Trả (chu_cao, y_mat hoặc None, đỉnh_người hoặc None)."""
    mocs = [0.3, dai / 2, max(0.3, dai - 0.3)]
    ys = sorted(v[1] for _, v in tim_mat_video(canh_mp4, mocs) if v)
    if ys:
        y = ys[len(ys) // 2]
        return chu_cao_theo_mat(y), y, None
    tops = sorted(x[0] for x in tim_nguoi_video(canh_mp4, mocs) if x)
    if tops:
        top = tops[0]                                     # lấy đỉnh cao nhất (người nhún khi chạy), chừa 1,5% khung
        ch = top - 0.015 - cao_khoi_chu(chu) / H
        return round(min(0.62, max(0.06, ch)), 3), None, top
    return 0.30, None, None


# ---------------------------------------------------------------- dò người bằng YOLOX-nano (OpenCV DNN, 3,6 MB, Apache-2.0)
# Bộ dò HOG cũ bỏ sót gần hết người đang di chuyển nhìn từ sau lưng/bên hông (thẻ chữ đè đầu và thân người ở Mốc 3); YOLOX-nano bắt đúng cả ba hướng.
URL_MODEL_NGUOI = "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx"
_MANG_NGUOI = {}


def duong_model_nguoi(tai=True):
    for d in (Path(__file__).resolve().parent, NHA / "models"):
        f = d / "yolox_nano.onnx"
        if f.exists() and f.stat().st_size > 3_000_000:
            return f
    if not tai:
        return None
    f = NHA / "models" / "yolox_nano.onnx"
    try:
        import urllib.request
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        with urllib.request.urlopen(URL_MODEL_NGUOI, timeout=60) as r, open(tmp, "wb") as o:
            shutil.copyfileobj(r, o)
        if tmp.stat().st_size < 3_000_000:
            raise Loi("file tải về quá nhỏ")
        tmp.replace(f)
        return f
    except Exception as e:
        print("CẢNH BÁO: không tải được model dò người (%s). Tạm dùng bộ dò HOG, kém chính xác hơn; chạy lại cai-dat.py khi có mạng." % e)
        return None


def _do_nguoi_yolox(net, fr, nguong):
    import cv2
    import numpy as np
    h, w = fr.shape[:2]
    r = 416 / max(h, w)
    im = cv2.resize(fr, (max(1, int(w * r)), max(1, int(h * r))))
    pad = np.full((416, 416, 3), 114, np.uint8)
    pad[:im.shape[0], :im.shape[1]] = im
    net.setInput(pad.transpose(2, 0, 1)[None].astype(np.float32))
    o = net.forward()[0]
    luoi, buoc = [], []
    for st in (8, 16, 32):
        n = 416 // st
        xv, yv = np.meshgrid(np.arange(n), np.arange(n))
        g = np.stack((xv, yv), 2).reshape(-1, 2)
        luoi.append(g)
        buoc.append(np.full((g.shape[0], 1), st))
    G, S = np.concatenate(luoi), np.concatenate(buoc)
    xy, wh = (o[:, :2] + G) * S, np.exp(o[:, 2:4]) * S
    sc = o[:, 4] * o[:, 5]                                   # lớp 0 = person
    k = sc > nguong
    if not k.any():
        return []
    b = np.concatenate([xy[k] - wh[k] / 2, wh[k]], 1) / r
    idx = cv2.dnn.NMSBoxes(b.tolist(), sc[k].tolist(), nguong, 0.45)
    ra = []
    for i in np.array(idx).flatten():
        x, y, bw, bh = b[i]
        ra.append((max(0.0, x / w), max(0.0, y / h), min(1.0, (x + bw) / w), min(1.0, (y + bh) / h), float(sc[k][i])))
    return ra


def do_nguoi(fr, nguong=0.35):
    """Dò người trong một khung ảnh BGR. Trả [(x0, y0, x1, y1, điểm)] tỉ lệ 0–1 so với khung."""
    can_thu_vien("cv2")
    import cv2
    if "net" not in _MANG_NGUOI:
        f = duong_model_nguoi()
        _MANG_NGUOI["net"] = cv2.dnn.readNetFromONNX(str(f)) if f else None
    net = _MANG_NGUOI["net"]
    if net is not None:
        return _do_nguoi_yolox(net, fr, nguong)
    h0, w0 = fr.shape[:2]                                  # dự phòng: HOG
    im = cv2.resize(fr, (int(w0 * 480 / h0), 480))
    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    rects, _ = hog.detectMultiScale(im, winStride=(8, 8), padding=(8, 8), scale=1.05, hitThreshold=0)
    return [(x / im.shape[1], y / 480, (x + w) / im.shape[1], (y + h) / 480, 0.5) for (x, y, w, h) in rects]


# ---------------------------------------------------------------- dò tư thế (khớp tay, mặt) bằng YOLOv8n-pose (OpenCV DNN, 13 MB)
# Dùng cho: (1) bắt giơ/vẫy tay ở cảnh người nói; (2) bắt cảnh mặt bị khung cắt ngang. Giấy phép trọng số: AGPL-3.0 (Ultralytics), bản ONNX của Xenova;
# dùng nội bộ để soát, không đóng gói vào video. Không có model thì các chốt này bỏ qua và in cảnh báo, không chặn dựng.
URL_MODEL_POSE = "https://huggingface.co/Xenova/yolov8n-pose/resolve/main/onnx/model.onnx"
_MANG_POSE = {}


def duong_model_pose(tai=True):
    for d in (Path(__file__).resolve().parent, NHA / "models"):
        f = d / "yolov8n-pose.onnx"
        if f.exists() and f.stat().st_size > 10_000_000:
            return f
    if not tai:
        return None
    f = NHA / "models" / "yolov8n-pose.onnx"
    try:
        import urllib.request
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        with urllib.request.urlopen(URL_MODEL_POSE, timeout=120) as r, open(tmp, "wb") as o:
            shutil.copyfileobj(r, o)
        if tmp.stat().st_size < 10_000_000:
            raise Loi("file tải về quá nhỏ")
        tmp.replace(f)
        return f
    except Exception as e:
        print("CẢNH BÁO: không tải được model dò tư thế (%s). Chốt \"3 giây đầu có mặt người\" (và giơ tay/áo rộng nếu đã bật) tạm bỏ qua; chạy lại cai-dat.py khi có mạng." % e)
        return None


def do_tu_the(fr, nguong=0.35):
    """Dò người kèm 17 khớp (chuẩn COCO) trong một khung BGR. Trả [{"diem", "hop": (x0,y0,x1,y1), "kp": [(x, y, độ_tin)]*17}], toạ độ 0–1 so với khung.
    Khớp: 0 mũi, 1-2 mắt, 5-6 vai, 7-8 khuỷu, 9-10 cổ tay. Trả None nếu chưa có model."""
    can_thu_vien("cv2")
    import cv2
    import numpy as np
    if "net" not in _MANG_POSE:
        f = duong_model_pose()
        _MANG_POSE["net"] = cv2.dnn.readNetFromONNX(str(f)) if f else None
    net = _MANG_POSE["net"]
    if net is None:
        return None
    H, W = fr.shape[:2]
    r = 640 / max(H, W)
    nh, nw = int(round(H * r)), int(round(W * r))
    oy, ox = (640 - nh) // 2, (640 - nw) // 2
    im = np.full((640, 640, 3), 114, np.uint8)
    im[oy:oy + nh, ox:ox + nw] = cv2.resize(fr, (nw, nh))
    net.setInput(cv2.dnn.blobFromImage(im, 1 / 255.0, (640, 640), swapRB=True))
    o = net.forward()[0]
    idx = np.where(o[4] > nguong)[0]
    if not len(idx):
        return []
    boxes = [[float(o[0, i] - o[2, i] / 2), float(o[1, i] - o[3, i] / 2), float(o[2, i]), float(o[3, i])] for i in idx]
    keep = cv2.dnn.NMSBoxes(boxes, [float(o[4, i]) for i in idx], nguong, 0.5)
    ra = []
    for k in np.array(keep).flatten():
        i = idx[k]
        kp = o[5:, i].reshape(17, 3)
        ra.append({"diem": float(o[4, i]),
                   "hop": ((o[0, i] - o[2, i] / 2 - ox) / r / W, (o[1, i] - o[3, i] / 2 - oy) / r / H,
                           (o[0, i] + o[2, i] / 2 - ox) / r / W, (o[1, i] + o[3, i] / 2 - oy) / r / H),
                   "kp": [((p[0] - ox) / r / W, (p[1] - oy) / r / H, float(p[2])) for p in kp]})
    return ra


# Tay giơ = cẳng tay dựng lên: cổ tay cao hơn khuỷu ít nhất 10% chiều cao người VÀ cổ tay không thấp hơn vai quá 12% chiều cao người,
# cả hai khớp tin cậy. Phải thấy ở ≥ 2 mốc liên tiếp (4 mốc/giây) mới tính, để bỏ nhiễu một khung.
TAY_DO_KHUYU = 0.10
TAY_DO_VAI = 0.12
TAY_TIN = 0.5


def tay_gio_o_khung(ng):
    """Người (dict từ do_tu_the) có đang giơ tay không. Trả (đúng/sai, mô tả)."""
    x0, y0, x1, y1 = ng["hop"]
    h = max(1e-6, y1 - y0)
    kp = ng["kp"]
    for ten, (v, k, c) in (("tay phải", (6, 8, 10)), ("tay trái", (5, 7, 9))):
        vai, khuyu, co = kp[v], kp[k], kp[c]
        if co[2] < TAY_TIN or khuyu[2] < 0.35 or vai[2] < 0.35:
            continue
        if (khuyu[1] - co[1]) >= TAY_DO_KHUYU * h and (co[1] - vai[1]) <= TAY_DO_VAI * h:
            return True, "%s: cổ tay cao hơn khuỷu %.0f%% chiều cao người, cách vai %+.0f%%" % (ten, 100 * (khuyu[1] - co[1]) / h, 100 * (co[1] - vai[1]) / h)
    return False, ""


def tay_gio_trong_khoang(duong, tu, den, buoc=0.25):
    """Quét clip NGUỒN từ `tu` đến `den` giây (4 mốc/giây), trả [(giây_đầu, giây_cuối, mô tả)] các khoảng người chính giơ tay (≥ 2 mốc liền).
    Người chính = người có hộp lớn nhất. Trả None nếu chưa có model tư thế."""
    can_thu_vien("cv2")
    import cv2
    cap = cv2.VideoCapture(str(duong))
    mocs, t = [], max(0.0, tu)
    while t <= den + 1e-9:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        ds = do_tu_the(fr)
        if ds is None:
            cap.release()
            return None
        ng = max(ds, key=lambda d: (d["hop"][2] - d["hop"][0]) * (d["hop"][3] - d["hop"][1])) if ds else None
        d, mt = tay_gio_o_khung(ng) if ng else (False, "")
        mocs.append((t, d, mt))
        t += buoc
    cap.release()
    ra, i = [], 0
    while i < len(mocs):
        if mocs[i][1]:
            j = i
            while j + 1 < len(mocs) and mocs[j + 1][1]:
                j += 1
            if j > i:
                ra.append((mocs[i][0], mocs[j][0] + buoc, mocs[i][2]))
            i = j + 1
        else:
            i += 1
    return ra


def mat_bi_cat(ng):
    """Khung có mặt bị mép khung cắt ngang không (thấy cằm/mũi/miệng mà mất mắt hoặc trán). ng là dict từ do_tu_the TRÊN KHUNG ĐÃ CẮT 9:16.
    Trả mô tả lỗi hoặc None. Đầu mất hẳn (không thấy mũi) là cảnh cận phần thân dưới hợp lệ, không phải lỗi."""
    kp = ng["kp"]
    mui, m1, m2 = kp[0], kp[1], kp[2]
    if mui[2] < 0.4:
        return None
    mat_y = [m[1] for m in (m1, m2) if m[2] >= 0.4]
    gan_mep = mui[1] < 0.10 or (mat_y and min(mat_y) < 0.03)
    thieu_mat = (m1[2] < 0.4 and m2[2] < 0.4)
    if gan_mep and (thieu_mat or mui[1] < 0.06):
        return "mặt bị mép trên khung cắt ngang (mũi ở y=%.2f)" % mui[1]
    return None


def nguoi_trong_cat(duong, tu, dai, cx=0.5, cy=0.5, z=1.0, so_mau=6, cao_min=0.08):
    """Dò người ở `so_mau` mốc trong [tu, tu+dai] của clip NGUỒN, đổi sang toạ độ của khung cắt 9:16 (đúng khung sẽ lên video).
    Trả danh sách (mỗi mốc) các hộp (x0, y0, x1, y1, điểm) tỉ lệ 0–1 trong khung cắt; bỏ người cao dưới cao_min hoặc nằm ngoài khung cắt."""
    can_thu_vien("cv2")
    import cv2
    cap = cv2.VideoCapture(str(duong))
    ra = []
    for k in range(so_mau):
        t = tu + 0.1 + (dai - 0.2) * (k / max(1, so_mau - 1))
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000)
        ok, fr = cap.read()
        if not ok:
            continue
        fh, fw = fr.shape[:2]
        cw, ch, x0, y0 = hinh_cat(fw, fh, cx, cy, z)
        hs = []
        for (a, b, c, d, sc) in do_nguoi(fr):
            ax, bx = (a * fw - x0) / cw, (c * fw - x0) / cw
            ay, by = (b * fh - y0) / ch, (d * fh - y0) / ch
            dien_tich_goc = max(1e-9, (c - a) * (d - b) * fw * fh)
            ax, bx, ay, by = max(0.0, ax), min(1.0, bx), max(0.0, ay), min(1.0, by)
            if bx <= ax or by <= ay:
                continue
            if (bx - ax) * (by - ay) * cw * ch < 0.3 * dien_tich_goc or (by - ay) < cao_min:
                continue
            hs.append((ax, ay, bx, by, sc))
        ra.append(hs)
    cap.release()
    return ra


def tu_the_trong_cat(duong, tu, dai, cx=0.5, cy=0.5, z=1.0, so_mau=6):
    """Dò tư thế người ở `so_mau` mốc của clip NGUỒN trên đúng khung cắt 9:16 sẽ lên video. Trả [(giây, [người...])] (người là dict của do_tu_the,
    toạ độ trong khung cắt), hoặc None nếu chưa có model tư thế."""
    can_thu_vien("cv2")
    import cv2
    cap = cv2.VideoCapture(str(duong))
    ra = []
    for k in range(so_mau):
        t = tu + 0.1 + (dai - 0.2) * (k / max(1, so_mau - 1))
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000)
        ok, fr = cap.read()
        if not ok:
            continue
        fh, fw = fr.shape[:2]
        cw, ch, x0, y0 = hinh_cat(fw, fh, cx, cy, z)
        ds = do_tu_the(fr[y0:y0 + ch, x0:x0 + cw])
        if ds is None:
            cap.release()
            return None
        ra.append((t, ds))
    cap.release()
    return ra


CAN_CHAN_CAO_MIN = 0.45   # người nguyên thân cao dưới 45% khung: phần thân dưới quá nhỏ, không phải cảnh cận
NGUOI_NHO_CAO = 0.25     # người cao dưới 25% khung = quá nhỏ, không tính là "cảnh có người rõ"
AO_TI_LE_MAX = 0.40      # vạt áo (thân người không thấy đầu) chiếm quá 40% khung = cảnh quay chúi xuống thân áo


def phan_loai_canh_tu_the(tt):
    """Từ kết quả tu_the_trong_cat, đo từng mốc rồi trả dict:
    mat_cat: số mốc có mặt bị khung cắt ngang; ao_max/ao_tb: tỉ lệ khung bị vạt áo (người không thấy đầu, hông trong khung) chiếm;
    cao_nhat: chiều cao lớn nhất của người so với khung ở mỗi mốc (trung vị); so_mau."""
    mat_cat, ao, cao = 0, [], []
    for (_, ds) in tt:
        ao_m, cao_m, cat = 0.0, 0.0, False
        for ng in ds:
            x0, y0, x1, y1 = ng["hop"]
            x0, y0, x1, y1 = max(0.0, x0), max(0.0, y0), min(1.0, x1), min(1.0, y1)
            cao_m = max(cao_m, y1 - y0)
            if mat_bi_cat(ng):
                cat = True
            kp = ng["kp"]
            thay_dau = kp[0][2] >= 0.4 and 0.0 <= kp[0][1] <= 1.0
            hong = [k for k in (kp[11], kp[12]) if k[2] >= 0.3]
            if not thay_dau and hong:
                y_h = min(1.0, sum(k[1] for k in hong) / len(hong))
                ao_m = max(ao_m, (x1 - x0) * max(0.0, y_h - y0))
        mat_cat += 1 if cat else 0
        ao.append(ao_m)
        cao.append(cao_m)
    cao_s = sorted(cao)
    return {"mat_cat": mat_cat, "ao_max": max(ao) if ao else 0.0, "ao_tb": sum(ao) / len(ao) if ao else 0.0,
            "cao_nhat": cao_s[len(cao_s) // 2] if cao_s else 0.0, "so_mau": len(tt)}


AO_CANH_NGUONG = 0.30    # tường thuật: vạt áo (người không thấy đầu) chiếm trên 30% khung = cảnh chúi xuống thân áo, phải che bằng canh_phu


def doan_ao_chui(tt, nguong=AO_CANH_NGUONG, buoc=0.34):
    """Từ tu_the_trong_cat (nhiều mốc cách nhau ~buoc giây), tìm các khoảng cảnh ÁO RỘNG/CHÚI XUỐNG: người chính không thấy đầu mà thân áo
    (hộp người × từ đỉnh tới hông) phủ ≥ nguong khung, ở ≥ 2 mốc liền (hoặc 1 mốc nếu chỉ có 1 mốc). Trả ([(giây_đầu, giây_cuối, tỉ lệ_áo_max)], dict_mốc)
    với dict_mốc[t] = {"ao": tỉ lệ áo, "thay_dau": bool, "co_nguoi": bool} dùng cho luật 3 giây đầu."""
    moc = []
    for (t, ds) in tt:
        ao_m, thay_dau, co_nguoi = 0.0, False, False
        for ng in ds:
            x0, y0, x1, y1 = ng["hop"]
            x0, y0, x1, y1 = max(0.0, x0), max(0.0, y0), min(1.0, x1), min(1.0, y1)
            if (x1 - x0) * (y1 - y0) < 0.03:
                continue
            co_nguoi = True
            kp = ng["kp"]
            if kp[0][2] >= 0.4 and 0.0 <= kp[0][1] <= 1.0 and 0.0 <= kp[0][0] <= 1.0:
                thay_dau = True
                continue
            hong = [k for k in (kp[11], kp[12]) if k[2] >= 0.3]
            if hong:
                y_h = min(1.0, sum(k[1] for k in hong) / len(hong))
                ao_m = max(ao_m, (x1 - x0) * max(0.0, y_h - y0))
            else:
                ao_m = max(ao_m, (x1 - x0) * (y1 - y0))   # không thấy hông: lấy cả hộp người (cận cảnh thân)
        moc.append((t, ao_m, thay_dau, co_nguoi))
    ra, i = [], 0
    can = 2 if len(moc) >= 2 else 1
    while i < len(moc):
        if moc[i][1] >= nguong:
            j = i
            while j + 1 < len(moc) and moc[j + 1][1] >= nguong:
                j += 1
            if j - i + 1 >= can:
                ra.append((max(0.0, moc[i][0] - buoc / 2), moc[j][0] + buoc / 2, max(m[1] for m in moc[i:j + 1])))
            i = j + 1
        else:
            i += 1
    return ra, {m[0]: {"ao": m[1], "thay_dau": m[2], "co_nguoi": m[3]} for m in moc}


def cuc_chu(chu, co_max=None):
    """Bố cục thẻ chữ (đúng như ve_the_chu): trả dict x0, x1, cao (tỉ lệ khung), co, so_dong, hoặc None nếu không vừa."""
    _, _, _, ImageFont = _pil()
    ok, co, dong = vua_chu(chu, co_max=co_max)
    if not ok:
        return None
    f = ImageFont.truetype(tim_font("Black"), co)
    cach = int(co * 1.16)
    rong = int(max(f.getlength(d) for d in dong))
    x = 216
    if x + rong > 920:
        x = max(60, 920 - rong)
    return {"x0": x / W, "x1": (x + rong) / W, "cao": cach * len(dong) / H, "co": co, "so_dong": len(dong)}


def vung_cam_chu(mau, le_tren=0.15, le_ngang=0.04, le_duoi=0.02):
    """Vùng cấm đặt chữ quanh từng người: CẢ HỘP NGƯỜI, kể cả cận cảnh cắt mất đầu (Mốc 3c: chữ không được nằm trên thân người).
    Nới lên TRÊN ít nhất 15% chiều cao người (chừa chỗ cho đầu nhún khi chạy), 4% hai bên, 2% phía dưới."""
    ra = []
    for hs in mau:
        for (x0, y0, x1, y1, _) in hs:
            h = y1 - y0
            ra.append((x0 - le_ngang, y0 - le_tren * h - 0.01, x1 + le_ngang, y1 + le_duoi))
    return ra


def la_can_chan(mau):
    """Cảnh có đúng là cảnh cận phần thân dưới không, theo máy dò người trên khung cắt. Mốc 3c: cảnh cận = thân dưới là chủ thể trong khung, tức là hoặc mất đầu/vai
    (cận cảnh thân dưới), hoặc người gọn nhưng đủ lớn để chi tiết thân dưới thấy rõ (cao ≥ 45% khung, quay bên hông/bám theo). Người nguyên thân cao dưới 45% khung
    (đầu trong khung) ở quá nửa số mốc là cảnh người ở xa/nhỏ, không phải cảnh cận. Trả (đúng/sai, lý do)."""
    co = [hs for hs in mau if hs]
    toan_than = 0
    for hs in co:
        chinh = max(hs, key=lambda b: b[3] - b[1])      # người chính = người cao nhất khung (bỏ qua người phụ ở xa)
        if chinh[1] > 0.05 and (chinh[3] - chinh[1]) < CAN_CHAN_CAO_MIN:
            toan_than += 1
    if mau and toan_than * 2 > len(mau):
        return False, "máy dò thấy cả người (đầu trong khung) cao dưới %.0f%% khung ở %d/%d mốc: đây là cảnh người nhỏ/xa, chi tiết thân dưới không rõ, không phải cảnh cận" % (CAN_CHAN_CAO_MIN * 100, toan_than, len(mau))
    return True, ""


def chu_cham_nguoi(x0, x1, y0, y1, cam):
    return any(x0 < c[2] and x1 > c[0] and y0 < c[3] and y1 > c[1] for c in cam)


def dat_chu_tranh_nguoi(chu, mau, uu_tien=0.25):
    """Tìm vị trí (đỉnh khối chữ, cỡ chữ) KHÔNG chạm vùng cấm quanh người: đỉnh ≥ CHU_DINH_MIN, đáy ≤ CHU_DAY_MAX.
    Ưu tiên cỡ lớn, rồi vị trí gần `uu_tien`. Trả dict {chu_cao, co, x0, x1, y0, y1} hoặc None nếu không đặt được."""
    cam = vung_cam_chu(mau)
    ok, co0, _ = vua_chu(chu)
    if not ok:
        return None
    co_ds, co = [], co0
    while co >= 72:
        co_ds.append(co)
        co = int(co * 0.92)
    if co_ds[-1] != 72:
        co_ds.append(72)
    for co in co_ds:
        cc = cuc_chu(chu, co_max=co)
        if not cc:
            continue
        lo, hi = CHU_DINH_MIN, CHU_DAY_MAX - cc["cao"]
        if hi < lo:
            continue
        n = int(round((hi - lo) / 0.01))
        for y in sorted((lo + i * 0.01 for i in range(n + 1)), key=lambda v: abs(v - uu_tien)):
            if not chu_cham_nguoi(cc["x0"] - 0.005, cc["x1"] + 0.005, y - 0.005, y + cc["cao"] + 0.005, cam):
                return {"chu_cao": round(y, 3), "co": cc["co"], "x0": round(cc["x0"], 3), "x1": round(cc["x1"], 3),
                        "y0": round(y, 3), "y1": round(y + cc["cao"], 3)}
    return None


def kiem_chu_cao(chu, chu_cao, mau):
    """Kiểm một vị trí chữ cho trước (chu_cao do kế hoạch ép): trả thông báo lỗi hoặc None."""
    if chu_cao < CHU_DINH_MIN - 1e-9:
        return "chu_cao=%.2f cao hơn giới hạn %.2f (đỉnh chữ sát mép trên)." % (chu_cao, CHU_DINH_MIN)
    cc = cuc_chu(chu)
    if not cc:
        return "chữ không vừa khung."
    if chu_cao + cc["cao"] > CHU_DAY_MAX + 1e-9:
        return "chu_cao=%.2f làm đáy chữ (%.2f) thấp hơn %.3f." % (chu_cao, chu_cao + cc["cao"], CHU_DAY_MAX)
    if chu_cham_nguoi(cc["x0"], cc["x1"], chu_cao, chu_cao + cc["cao"], vung_cam_chu(mau)):
        return "chu_cao=%.2f làm chữ chạm vùng quanh người (hộp người nới lên trên 15%% chiều cao). Bỏ chu_cao để máy tự đặt." % chu_cao
    return None


def do_net_chan(duong, t, vung=(0.60, 1.0)):
    """Độ nét (phương sai Laplacian) của vùng đáy khung ở giây t, đo trên khung dọc đã thu về ≤720 px."""
    can_thu_vien("cv2")
    import cv2
    cap = cv2.VideoCapture(str(duong))
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    cap.release()
    if not ok:
        return None
    h, w = fr.shape[:2]
    k = 720 / max(w, h)
    if k < 1:
        fr = cv2.resize(fr, (int(w * k), int(h * k)))
        h, w = fr.shape[:2]
    cat = fr[int(h * vung[0]):int(h * vung[1]), :]
    return float(cv2.Laplacian(cv2.cvtColor(cat, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())


# ---------------------------------------------------------------- âm thanh
def luu_wav_mono(p, mang, sr=48000):
    import numpy as np
    x = np.clip(mang, -1, 1)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def tao_sfx(thu_muc):
    """Tạo 3 hiệu ứng âm bằng numpy (không cần kho âm thanh): whoosh mở bài, ting đầu thẻ, nhấn thẻ chốt.
    Đỉnh: whoosh −8, ting −12, nhấn −6 dBFS. Trả dict tên -> đường dẫn wav."""
    import numpy as np
    sr = 48000
    rng = np.random.default_rng(7)
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    db = lambda d: 10 ** (d / 20)
    # whoosh: nhiễu hồng lọc 300–5000 Hz, bao dạng chuông
    n = int(0.7 * sr)
    sp = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / sr)
    sp = sp / np.sqrt(np.maximum(f, 50)) * ((f > 300) & (f < 5000))
    x = np.fft.irfft(sp, n)
    x *= np.sin(np.linspace(0, np.pi, n)) ** 2
    x = x / np.max(np.abs(x)) * db(-8)
    luu_wav_mono(thu_muc / "whoosh.wav", x, sr)
    # ting
    n = int(0.5 * sr)
    t = np.arange(n) / sr
    x = (np.sin(2 * np.pi * 1760 * t) + 0.4 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 9)
    x[:int(0.004 * sr)] *= np.linspace(0, 1, int(0.004 * sr))
    x = x / np.max(np.abs(x)) * db(-12)
    luu_wav_mono(thu_muc / "ting.wav", x, sr)
    # nhấn: tiếng trầm + nhiễu ngắn
    n = int(0.6 * sr)
    t = np.arange(n) / sr
    x = np.sin(2 * np.pi * (90 - 40 * t) * t) * np.exp(-t * 6) + 0.25 * rng.standard_normal(n) * np.exp(-t * 30)
    x = x / np.max(np.abs(x)) * db(-6)
    luu_wav_mono(thu_muc / "nhan.wav", x, sr)
    return {k: str(thu_muc / (k + ".wav")) for k in ("whoosh", "ting", "nhan")}


def do_loudnorm(duong_wav, I=-14.0, TP=-2.0, LRA=11.0):
    """Lượt 1 của loudnorm: đo, trả dict measured_*."""
    ra = ffmpeg(["-i", duong_wav, "-af", "loudnorm=I=%g:TP=%g:LRA=%g:print_format=json" % (I, TP, LRA), "-vn", "-f", "null", "-"],
                han=600, info=True)
    m = re.findall(r"\{[^{}]*\}", ra, re.S)
    if not m:
        raise Loi("Không đọc được kết quả loudnorm: %s" % ra[-500:])
    return json.loads(m[-1])


def loudnorm_cuoi(wav_vao, wav_ra, I=-14.0, TP=-2.0, LRA=11.0):
    """loudnorm 2 lượt (đo rồi chỉnh tuyến tính) → wav 48 kHz stereo. Trả số đo lượt 1."""
    d = do_loudnorm(wav_vao, I, TP, LRA)
    if d.get("input_i") in ("-inf", "inf"):
        raise Loi("Âm thanh toàn im lặng, không chuẩn hoá được (%s)." % wav_vao)
    f = ("loudnorm=I=%g:TP=%g:LRA=%g:measured_I=%s:measured_LRA=%s:measured_TP=%s:measured_thresh=%s:offset=%s:linear=true,"
         "aresample=48000" % (I, TP, LRA, d["input_i"], d["input_lra"], d["input_tp"], d["input_thresh"], d["target_offset"]))
    ffmpeg(["-i", wav_vao, "-af", f, "-ac", "2", "-ar", "48000", wav_ra], han=600)
    return d


def do_am_luong(duong):
    """Đo ebur128 của file (video/âm): trả I, LRA, TP (dBTP)."""
    ra = ffmpeg(["-i", duong, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"], han=900, info=True)
    tail = ra[ra.rfind("Summary:"):]
    g = lambda pat: (re.search(pat, tail) or [None, None])[1]
    return {"I": float(g(r"I:\s+(-?[\d.]+) LUFS") or "nan"), "LRA": float(g(r"LRA:\s+(-?[\d.]+) LU") or "nan"),
            "TP": float(g(r"Peak:\s+(-?[\d.]+) dBFS") or "nan")}


def nhac_wav(du_an, nhac, dai, ra, am_db=0.0, vao=0.6, ra_fade=1.6, I=-17.0):
    """Cắt nhạc nền vừa độ dài, fade, chuẩn về I LUFS (lượt dynamic), cộng am_db. Nhạc ngắn hơn thì lặp."""
    f = duong_nhac(du_an, nhac["file"])
    if not f.exists():
        raise Loi("Không thấy file nhạc %s. Chép nhạc có quyền dùng vào thư mục nhac/ của dự án." % f)
    tu = float(nhac.get("tu_giay", 0))
    ts = thong_so(f)
    if tu + dai > ts["dai"] and ts["dai"] > dai + 0.5:
        tu = max(0.0, ts["dai"] - dai - 0.5)
    vao_f = float(nhac.get("fade_vao", vao))
    ra_f = float(nhac.get("fade_ra", ra_fade))
    chuoi = ("afade=t=in:st=0:d=%.2f,afade=t=out:st=%.3f:d=%.2f,loudnorm=I=%g:TP=-2:LRA=11,volume=%gdB,aresample=48000"
             % (vao_f, max(0, dai - ra_f), ra_f, I, am_db))
    lap = ["-stream_loop", "-1"] if ts["dai"] < dai + tu else []
    ffmpeg(lap + ["-ss", "%.3f" % tu, "-i", str(f), "-t", "%.3f" % dai, "-vn", "-af", chuoi, "-ac", "2", "-ar", "48000", ra], han=600)
    return ra


# ---------------------------------------------------------------- mã hoá cuối
def ma_hoa_cuoi(vao_video, ds_png, wav, ra, dai, crf=19):
    """MỘT ffmpeg: dán các PNG chữ theo thời gian lên video đã nối + gắn wav. ds_png = [(png, bắt_đầu, kết_thúc)]."""
    # -reinit_filter 0: video vào đổi thẻ màu giữa chừng thì KHÔNG dựng lại đồ thị lọc (dựng lại làm rơi vài khung chữ quanh chỗ đổi).
    args = ["-reinit_filter", "0", "-i", str(vao_video)]
    for p, _, _ in ds_png:
        # -loop 1: PNG là luồng MỘT khung. Nếu giữa chừng video vào đổi thông số (ví dụ hai cảnh nguồn khác thẻ màu) thì ffmpeg dựng lại đồ thị lọc
        # và các PNG một khung đã hết sẽ KHÔNG còn: toàn bộ chữ từ chỗ đó biến mất mà ffmpeg vẫn báo thành công. Lặp PNG (15 khung/giây, dài đúng bằng video) thì không mất.
        args += ["-loop", "1", "-framerate", "15", "-t", "%.3f" % (dai + 0.5), "-i", str(p)]
    args += ["-i", str(wav)]
    na = len(ds_png) + 1
    if ds_png:
        parts, cur = [], "0:v"
        for i, (_, a, b) in enumerate(ds_png):
            nxt = "v%d" % (i + 1)
            parts.append("[%s][%d:v]overlay=0:0:enable='gte(t,%.3f)*lt(t,%.3f)':format=auto[%s]" % (cur, i + 1, a, b, nxt))
            cur = nxt
        parts.append("[%s]format=yuv420p[vf]" % cur)
        args += ["-filter_complex", ";".join(parts), "-map", "[vf]"]
    else:
        args += ["-map", "0:v", "-pix_fmt", "yuv420p"]
    args += ["-map", "%d:a" % na, "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-maxrate", "12M", "-bufsize", "24M",
             "-r", str(FPS), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-t", "%.3f" % dai, str(ra)]
    Path(ra).parent.mkdir(parents=True, exist_ok=True)
    ffmpeg(args, han=1500)


def render_canh(nguon, ra, ss, dai, vf, toc_do=1.0, extra_vf=""):
    """MỘT ffmpeg dựng 1 cảnh (không tiếng) ra mp4 cùng thông số: 1080x1920, 30 fps, yuv420p, libx264 crf 14 (trung gian)."""
    n = max(1, round(dai * FPS))
    # setpts=PTS-STARTPTS: khung đầu của đoạn cắt về đúng giây 0. Thiếu bước này, -ss rơi giữa hai khung nguồn (29,97 fps)
    # thì bộ lọc fps nhân đôi khung đầu và mỗi mối nối có thêm 1 khung đứng lẻ (lỗi đã đo ở Mốc 3, K4 = 0).
    cham = "setpts=(PTS-STARTPTS)/%.5f," % toc_do if abs(toc_do - 1) > 1e-6 else "setpts=PTS-STARTPTS,"
    # Chốt thẻ màu giống nhau cho MỌI cảnh (bt709, dải tv): cảnh nguồn thì có thẻ (tv, bt470bg), thì không thẻ; ghép -c copy rồi dán chữ
    # thì ffmpeg dựng lại đồ thị lọc ở chỗ đổi thẻ và chữ biến mất từ đó (lỗi đã gặp 16/11). scale=out_color_matrix=bt709 ĐỔI THẬT ma trận màu
    # của cảnh về bt709 (nguồn bt470bg/smpte170m/không thẻ được hiểu là BT.601, đúng như bước mã hoá cuối vẫn làm trước đây); setparams chỉ dán thẻ
    # SAU khi đã đổi. Chỉ dán thẻ mà không đổi thì màu của clip bt470bg, smpte170m, không thẻ lệch (xanh lá thuần 254 thành 212; kiem P16 đo lỗi này).
    f = "%s%sfps=%d,%s%s,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+lanczos,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv,tpad=stop_mode=clone:stop_duration=1" % (
        cham, "", FPS, vf, ("," + extra_vf) if extra_vf else "")
    nguon_dai = dai * toc_do + 0.5
    ffmpeg(["-ss", "%.3f" % ss, "-t", "%.3f" % nguon_dai, "-i", str(nguon), "-an", "-vf", f, "-frames:v", str(n),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS), str(ra)], han=900)


def noi_canh(ds_mp4, ra, thu_muc_tam):
    """Nối các cảnh cùng thông số bằng concat demuxer, -c copy (không nối ống)."""
    ds = Path(thu_muc_tam) / ("ds-%d.txt" % os.getpid())
    ds.write_text("".join("file '%s'\n" % str(Path(p).resolve()).replace("\\", "/").replace("'", "'\\''") for p in ds_mp4), encoding="utf-8")
    ffmpeg(["-f", "concat", "-safe", "0", "-i", str(ds), "-c", "copy", str(ra)], han=600)
    ds.unlink()


def doc_nhac_chi_dung(du_an):
    """Nhạc có sẵn trong nhac/ (để báo lỗi dễ hiểu)."""
    return sorted(p.name for p in (Path(du_an) / "nhac").glob("*") if p.suffix.lower() in AUDIO_EXT and not p.name.startswith("."))


def duong_nhac(du_an, file):
    """Đường dẫn file nhạc: tuyệt đối, hoặc tương đối dự án, hoặc chỉ tên file nằm trong nhac/."""
    f = Path(file)
    if f.is_absolute():
        return f
    for c in (Path(du_an) / f, Path(du_an) / "nhac" / f):
        if c.exists():
            return c
    return Path(du_an) / f


def dhash(duong_anh, kich=8):
    """Dấu vân khung 64 bit (dHash) từ ảnh."""
    Image = _pil()[0]
    im = Image.open(duong_anh).convert("L").resize((kich + 1, kich))
    px = list(im.getdata())
    bits = 0
    for r in range(kich):
        for c in range(kich):
            bits = (bits << 1) | (px[r * (kich + 1) + c] > px[r * (kich + 1) + c + 1])
    return bits


def hamming(a, b):
    return bin(a ^ b).count("1")


def thoi_gian():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def cuoi(ten_lenh_tiep=None, **kv):
    for k, v in kv.items():
        print("%s: %s" % (k, v))
    if ten_lenh_tiep:
        print("BƯỚC TIẾP: %s" % ten_lenh_tiep)


def bat_loi(ham):
    """Bọc main: in lỗi dễ đọc thay traceback, mã thoát 1."""
    try:
        ham()
    except Loi as e:
        print("LỖI: %s" % e)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)


def kiem_ten_va_nhac(kh, du_an, ds, can_nhac=True):
    """Kiểm 'ten' (tên file ra) và khối 'nhac' dùng chung mọi loại dựng."""
    ten = kh.get("ten")
    if not isinstance(ten, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,60}", ten or ""):
        ds.append("ten phải là chữ thường không dấu, số, gạch ngang/gạch dưới, 2–60 ký tự (ví dụ \"dong-cam-01\"); đang là %r." % ten)
    n = kh.get("nhac")
    if n is None:
        if can_nhac:
            co = doc_nhac_chi_dung(du_an)
            ds.append("Thiếu khối nhac. Chép nhạc CÓ QUYỀN DÙNG vào thư mục nhac/ rồi ghi {\"file\": \"nhac/<tên-file>\"}. Nhạc đang có: %s." % (", ".join(co) or "chưa có file nào"))
        return
    if not isinstance(n, dict) or not isinstance(n.get("file"), str):
        ds.append("nhac phải là {\"file\": \"nhac/ten.mp3\", \"tu_giay\": 8, \"am_db\": 0}.")
        return
    f = duong_nhac(du_an, n["file"])
    if not f.exists():
        ds.append("Không thấy file nhạc %s. Nhạc đang có trong nhac/: %s." % (n["file"], ", ".join(doc_nhac_chi_dung(du_an)) or "chưa có file nào"))
    for k, lo, hi in (("tu_giay", 0, 3600), ("am_db", -12, 6), ("fade_vao", 0, 5), ("fade_ra", 0, 8)):
        v = n.get(k)
        if v is not None and (not isinstance(v, (int, float)) or isinstance(v, bool) or not lo <= v <= hi):
            ds.append("nhac.%s phải là số trong khoảng %s–%s (đang là %r)." % (k, lo, hi, v))
    if isinstance(n.get("fade_ra"), (int, float)) and n["fade_ra"] < 1.2:
        ds.append("nhac.fade_ra phải ≥ 1,2 giây để nhạc tắt mượt.")


def ghi_dung_json(du_an, ten, d):
    """Ghi xuat/<ten>.dung.json: mọi thứ script đã làm (hộp chữ, cảnh, mốc) để skill soát đối chiếu."""
    ghi_json(Path(du_an) / "xuat" / (ten + ".dung.json"), d)


# ---------------------------------------------------------------- soát CHỮ THẬT trên khung hình của video thành phẩm
CHU_SANG_MIN = 0.70      # tỉ lệ điểm ảnh "sáng" (nét chữ trắng/vàng, nền thẻ vàng) của chữ vẽ lại mà khung video khớp độ sáng
CHU_TOI_MIN = 0.50       # tỉ lệ điểm ảnh "tối" (viền đen, chữ đen trên thẻ) khớp
CHU_SAI_SO_Y = 60        # sai lệch độ sáng (0–255) coi là khớp


def _khung_cat(video, t, x0, y0, x1, y1, tam):
    """Lấy MỘT khung của video ở giây t, cắt vùng (x0,y0,x1,y1) ra mảng RGB. Một ffmpeg, tuần tự."""
    import numpy as np
    Image = _pil()[0]
    f = Path(tam) / ("kc-%d.png" % os.getpid())
    ffmpeg(["-ss", "%.3f" % max(0.0, t), "-i", str(video), "-frames:v", "1", "-vf", "crop=%d:%d:%d:%d" % (x1 - x0, y1 - y0, x0, y0), str(f)], han=120)
    with Image.open(f) as im:
        a = np.asarray(im.convert("RGB")).astype(int)
    f.unlink()
    return a


def kiem_chu_tren_video(video, muc, tam=None):
    """Xác nhận chữ THẬT có trên khung hình của video đã dựng (không tin sổ dựng). Với mỗi mục (cụm phụ đề, nhãn tiêu đề):
    vẽ lại đúng chữ đó bằng chính hàm vẽ (ve_phu_de / ve_nhan), lấy khung ở các giây yêu cầu, rồi đo trong vùng chữ: tại các điểm ảnh đặc (alpha ≥ 250) của chữ vẽ lại,
    độ sáng khung video có khớp độ sáng chữ không, tách hai nhóm: điểm sáng (nét chữ, nền thẻ) và điểm tối (viền, chữ đen). Thiếu chữ thì MỘT trong hai nhóm lệch
    (nền trắng không có chữ vẫn khớp nhóm sáng nhưng trượt nhóm tối viền đen; nền đen thì ngược lại; nền hình thường trượt cả hai).
    GIỚI HẠN: chỉ nhìn các điểm ảnh đặc, không phân biệt chữ bị CHỒNG thêm bởi chữ khác giống hệt; vẽ lại cần cùng phông chữ (cai-dat.py); khung lấy theo giây nên
    nếu mốc thời gian ghi sai thì cũng báo thiếu chữ (đúng ý nghĩa: người xem không thấy chữ ở giây đó).
    muc = [{"ten": str, "kieu": "phu_de" | "tieu_de", "tu_ve": [[chữ, khoá]] (phu_de) hoặc "chu": str (tieu_de), "giay": [t, ...]}]
    Trả [{"ten", "giay", "sang", "toi", "ok", "vi_sao"}] (mỗi mục một dòng cho mỗi giây)."""
    import numpy as np
    Image = _pil()[0]
    import tempfile as _tf
    ra = []
    with _tf.TemporaryDirectory(prefix="kiem-chu-") as td:
        for m in muc:
            png = Path(td) / "m.png"
            if m.get("kieu") == "tieu_de":
                ve_nhan(m.get("chu") or "", png)
            else:
                ve_phu_de([(w, bool(k)) for w, k in m["tu_ve"]], png)
            with Image.open(png) as im:
                rgba = np.asarray(im.convert("RGBA")).astype(int)
            ys, xs = np.nonzero(rgba[..., 3] > 0)
            if len(ys) == 0:
                ra.append({"ten": m["ten"], "giay": None, "sang": 0.0, "toi": 0.0, "ok": False, "vi_sao": "chữ vẽ lại rỗng"})
                continue
            x0, y0, x1, y1 = max(0, xs.min() - 6) // 2 * 2, max(0, ys.min() - 6) // 2 * 2, min(W, xs.max() + 7) // 2 * 2, min(H, ys.max() + 7) // 2 * 2   # kích thước chẵn (yuv420p)
            cr = rgba[y0:y1, x0:x1]
            y_png = 0.299 * cr[..., 0] + 0.587 * cr[..., 1] + 0.114 * cr[..., 2]
            dac = cr[..., 3] >= 250
            sang, toi = dac & (y_png >= 150), dac & (y_png <= 90)
            for t in m["giay"]:
                kh = _khung_cat(video, t, x0, y0, x1, y1, td)
                y_kh = 0.299 * kh[..., 0] + 0.587 * kh[..., 1] + 0.114 * kh[..., 2]
                khop = np.abs(y_kh - y_png) <= CHU_SAI_SO_Y
                ts = float(khop[sang].mean()) if sang.sum() >= 30 else None
                tt = float(khop[toi].mean()) if toi.sum() >= 30 else None
                loi = []
                if ts is None and tt is None:
                    loi.append("chữ vẽ lại quá ít điểm ảnh đặc để đo")
                if ts is not None and ts < CHU_SANG_MIN:
                    loi.append("nét sáng chỉ khớp %.0f%% (cần ≥ %.0f%%)" % (ts * 100, CHU_SANG_MIN * 100))
                if tt is not None and tt < CHU_TOI_MIN:
                    loi.append("nét tối chỉ khớp %.0f%% (cần ≥ %.0f%%)" % (tt * 100, CHU_TOI_MIN * 100))
                ra.append({"ten": m["ten"], "giay": round(float(t), 2), "sang": None if ts is None else round(ts, 3), "toi": None if tt is None else round(tt, 3),
                           "ok": not loi, "vi_sao": "; ".join(loi)})
    return ra


def muc_chu_tu_dung_json(dj):
    """Từ .dung.json (hoặc dict cùng dạng) dựng danh sách mục cho kiem_chu_tren_video: mỗi cụm phụ đề đo ở giữa cụm, nhãn tiêu đề đo ở ba mốc (đầu, giữa, cuối)."""
    muc = []
    for p in dj.get("phu_de", []) or []:
        tu = p.get("tu_ve") or [[w, False] for w in str(p.get("chu", "")).split()]
        muc.append({"ten": "phụ đề câu %s \"%s\"" % (p.get("cau"), p.get("chu")), "kieu": "phu_de", "tu_ve": tu, "giay": [(p["bat_dau"] + p["ket_thuc"]) / 2]})
    td = dj.get("tieu_de")
    if isinstance(td, dict) and td.get("chu"):
        d = float(dj.get("thoi_luong") or 0) or 1.0
        muc.append({"ten": "nhãn tiêu đề \"%s\"" % td["chu"], "kieu": "tieu_de", "chu": td["chu"], "giay": [min(0.5, d / 2), d / 2, max(0.0, d - 0.5)]})
    return muc


def do_thanh_pham(ra):
    """ffprobe + ebur128 thành phẩm: dict ngắn để in và ghi vào .dung.json."""
    ts = thong_so(ra)
    am = do_am_luong(ra)
    return {"rong": ts["w"], "cao": ts["h"], "fps": ts["fps"], "dai": round(ts["dai"], 2), "codec": ts["codec"], "pix_fmt": ts["pix_fmt"],
            "sample_rate": ts["sample_rate"], "kenh_am": ts["kenh_am"], "I_LUFS": am["I"], "LRA": am["LRA"], "TP_dBFS": am["TP"]}


def sua_cau_cua(c):
    """sua_cau của một câu trong kế hoạch tường thuật: {vị trí từ trong câu (số thứ tự từ 1, cùng cách đánh số của tu_tu/den_tu): chữ đúng}.
    Chữ đúng rỗng "" nghĩa là bỏ từ đó khỏi phụ đề; cụm nhiều từ ("anh em") thay một từ. Khác sua_tu ở chỗ chỉ sửa ĐÚNG vị trí này, không đụng chỗ khác."""
    ra = {}
    sc = c.get("sua_cau") or {}
    if isinstance(sc, dict):
        for k, v in sc.items():
            try:
                ra[int(k)] = str(v).strip()
            except Exception:
                pass
    return ra


def tach_so_don_vi(text):
    """'21km' thành '21 km' (cả hai phía so sánh dùng chung để khỏi báo lệch giả). CHỈ dùng để so sánh; chữ in lên hình dùng chu_hien_thi."""
    text = re.sub(r"(\d)([^\W\d_])", r"\1 \2", text)
    return re.sub(r"([^\W\d_])(\d)", r"\1 \2", text)


_DON_VI_IN = r"(?:km|kg|mg|cm|mm|ml|bpm|kcal|m|h|s)"


def chu_hien_thi(text):
    """Chữ SẼ IN LÊN HÌNH: số dính đơn vị thì tách ('21km' thành '21 km', '80kg' thành '80 kg', '5,5km' thành '5,5 km').
    Chỉ tách số + đơn vị quen (km, kg, cm, ml, bpm, kcal, m, h, s) đứng trọn một từ; mã số như 'P845', '6h30', '5G' giữ nguyên.
    Mọi nơi dựng chữ (phụ đề tường thuật, thẻ chữ, chill) dùng hàm này để chữ in khớp chữ người dùng đã xác nhận ('21 km')."""
    if not text:
        return text
    return re.sub(r"(?<![\w.,])(\d+(?:[.,]\d+)?)(%s)(?![\w])" % _DON_VI_IN, r"\1 \2", text, flags=re.IGNORECASE)


def _ck(w):
    return re.sub(r"[^\w]", "", str(w).lower())


def tra_loi_doi_chu(kh):
    """tra_loi người dùng đã trả lời cho từ caption-proofread hỏi, dạng {khoá chuẩn hoá: cách viết đúng}, CHỈ các mục đổi chữ in:
    bỏ mục "giữ nguyên..." và mục trống. Dùng chung cho dung.py (chữ in thật) và caption-proofread (chữ so với lời nghe lại, khối TOÀN BỘ CHỮ SẼ IN)."""
    tl = kh.get("tra_loi") if isinstance(kh, dict) else None
    ra = {}
    if isinstance(tl, dict):
        for k, v in tl.items():
            if not isinstance(v, str) or not v.strip() or v.strip().lower().startswith("giữ") or not _ck(k):
                continue
            ra[_ck(k)] = v.strip()
    return ra


def gop_so_tach(hien):
    """Số bị whisper tách rời ("3" + ",5", "4" + ",900" + ".000") gộp lại thành MỘT từ ("3,5", "4,900.000") để không in "3 ,5" và để so với lời nghe lại không bị lệch giả.
    hien = chữ in của từng từ ("" = đã bỏ). Trả (hien_moi, gop) với gop = {chỉ số từ bị gộp vào: chỉ số từ đầu}. Từ đứng sau chỉ bị gộp khi bắt đầu bằng , hoặc . rồi chữ số."""
    moi = list(hien)
    gop = {}
    cuoi = None
    for i, w in enumerate(moi):
        if not w:
            continue
        if cuoi is not None and re.fullmatch(r"[,.]\d[\d,.]*", w) and re.search(r"\d$", moi[cuoi]):
            moi[cuoi] += w
            moi[i] = ""
            gop[i] = cuoi
        else:
            cuoi = i
    return moi, gop


def ap_tra_loi(hien, tl):
    """Áp tra_loi lên chữ sẽ in. hien = chữ in của từng từ trong câu theo thứ tự (chuỗi rỗng = từ đã bị bỏ), SAU sua_cau và sua_tu.
    Từ (hoặc 2–4 từ liền nhau) có khoá chuẩn hoá trong tl thì được THAY bằng đúng chữ người dùng trả lời; các từ liền sau mà chữ đã nằm trong câu trả lời
    thì gộp vào (từ "KP" và "215" trả lời "KP215" thành MỘT từ "KP215", không còn "KP 215"; "3,5" và "kg" trả lời "3,5 kg" không bị in hai lần "kg").
    Trả (hien_moi, ds) với ds = [{"tu": [chữ cũ...], "thanh": chữ mới, "chi_so": [...]}]. Chạy lại trên kết quả cũ không đổi thêm gì."""
    moi = list(hien)
    ds = []
    n = len(moi)
    i = 0
    while i < n:
        if not moi[i]:
            i += 1
            continue
        tot, cur, idx = None, "", []
        for k in range(i, n):
            if not moi[k]:
                continue
            cur += _ck(moi[k])
            idx.append(k)
            if len(idx) > 4:
                break
            if cur in tl:
                tot = (list(idx), cur)
        if tot is None:
            i += 1
            continue
        idx, khoa = tot
        a = tl[khoa]
        dich, cur, j = _ck(a), khoa, idx[-1]
        while cur != dich and dich.startswith(cur):
            k = j + 1
            while k < n and not moi[k]:
                k += 1
            if k >= n or not dich.startswith(cur + _ck(moi[k])):
                break
            cur += _ck(moi[k])
            idx.append(k)
            j = k
        cu = [moi[k] for k in idx]
        if not (len(idx) == 1 and cu[0] == a):
            moi[idx[0]] = a
            for k in idx[1:]:
                moi[k] = ""
            ds.append({"tu": cu, "thanh": a, "chi_so": idx})
        i = idx[-1] + 1
    return moi, ds


def cau_hash(kh):
    """Dấu vân tay của các câu/thẻ đã chọn: caption-proofread ghi vào .soat-chu.json, lệnh dựng so lại."""
    import hashlib
    cs = [(c.get("id"), c.get("tu_tu"), c.get("den_tu"), sorted(sua_cau_cua(c).items())) for c in kh.get("cau", []) or []]
    cs.append(sorted((kh.get("sua_tu") or {}).items()) if isinstance(kh.get("sua_tu"), dict) else [])
    ts = [(t.get("chu"), t.get("clip"), t.get("tu")) for t in kh.get("the", []) or []]
    return hashlib.sha1(json.dumps([cs, ts], ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def kiem_soat_chu(kh, duong_kh):
    """Lệnh dựng thật phải có ke-hoach/<ten>.soat-chu.json do soat-chu.py ghi, khớp các câu/thẻ đang chọn."""
    f = Path(duong_kh).resolve().parent / (kh.get("ten", "") + ".soat-chu.json")
    if not f.exists():
        raise Loi("CHƯA SOÁT CHỮ: chưa có %s. Chạy skill caption-proofread (soat-chu.py) rồi mới dựng." % f.name)
    try:
        j = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        raise Loi("%s hỏng. Chạy lại soat-chu.py." % f.name)
    if j.get("cau_hash") != cau_hash(kh):
        raise Loi("Kế hoạch đã đổi câu/thẻ sau lần soát chữ gần nhất. Chạy lại soat-chu.py.")
    if kh.get("loai") == "tuong-thuat":
        if j.get("phai_doi_cau"):
            raise Loi("caption-proofread báo %d câu lệch nhiều so với lần nghe lại (câu %s). HAI lối ra, không có cách bỏ qua: (1) bản nghe lại (medium) đúng lời đã nói thì chép DE_NGHI_SUA_CAU của câu đó "
                      "(caption-proofread đã in, nằm trong phai_doi_cau của %s) vào sua_cau, hỏi người dùng các mã/số/tên của câu, chạy lại soat-chu.py; (2) hoặc đổi sang câu khác trong kế hoạch rồi chạy lại soat-chu.py." % (
                len(j["phai_doi_cau"]), ", ".join(str(x["cau"]) for x in j["phai_doi_cau"]), f.name))
        chuan = lambda w: re.sub(r"[^\w]", "", str(w).lower())
        sua = {chuan(k) for k in (kh.get("sua_tu") or {})}
        tl = kh.get("tra_loi") or {}
        tl = {chuan(k): v for k, v in tl.items() if isinstance(v, str) and v.strip()} if isinstance(tl, dict) else {}
        # từ đã được người dùng viết đúng ngay trong câu trả lời (ví dụ hỏi "KP" và "215", trả lời "KP215": lần soát sau hỏi lại "KP215") cũng coi là đã trả lời
        tl_chu = {chuan(x) for v in tl.values() for x in re.split(r"\s+", v)}
        tlc = kh.get("tra_loi_chung")
        tlc = tlc.strip() if isinstance(tlc, str) and len(tlc.strip()) >= 4 else ""
        da_rieng = [h for h in j.get("can_hoi_nguoi_dung", []) if chuan(h["tu"]) in sua or chuan(h["tu"]) in tl or chuan(h["tu"]) in tl_chu]
        con = [h for h in j.get("can_hoi_nguoi_dung", []) if h not in da_rieng]
        if con and tlc:
            # người dùng trả lời gộp ("các chữ khác theo bản nghe lại"): tra_loi_chung chứa NGUYÊN VĂN câu họ nói, áp cho mục chưa trả lời riêng
            theo_chung = con
            con = []
        else:
            theo_chung = []
        if da_rieng or theo_chung:
            print("Trả lời của người dùng: %d mục theo trả lời RIÊNG (%s); %d mục theo trả lời GỘP tra_loi_chung%s." % (
                len(da_rieng), ", ".join('"%s"' % h["tu"] for h in da_rieng[:10]) or "-", len(theo_chung),
                (' ("%s"): %s' % (tlc, ", ".join('"%s"' % h["tu"] for h in theo_chung[:12]))) if theo_chung else ""))
            j["tra_loi_theo"] = {"rieng": [h["tu"] for h in da_rieng], "chung": [h["tu"] for h in theo_chung], "tra_loi_chung": tlc if theo_chung else ""}
            f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
        if con:
            raise Loi("Còn %d từ caption-proofread cần người dùng trả lời mà chưa có trong tra_loi (hoặc sua_tu): %s. Hỏi người dùng rồi ghi NGUYÊN VĂN câu trả lời của họ vào tra_loi {\"từ\": \"cách viết đúng\"}; nếu họ trả lời gộp (ví dụ \"các chữ khác theo bản nghe lại\") thì ghi đúng câu họ nói vào tra_loi_chung. Không tự điền." % (
                len(con), "; ".join('"%s"' % h["tu"] for h in con[:12])))
        lech = j.get("lech_loi", []) or []
        giu = []
        for l in lech:
            for t in (str(l["in"]) + " " + str(l["nghe"])).split():
                v = tl.get(chuan(t))
                if v and (chuan(v) == chuan(t) or str(v).strip().lower().startswith("giữ")) and chuan(t) in {chuan(x) for x in str(l["in"]).split()}:
                    giu.append(l)
                    break
        if giu:
            j["canh_bao_giu_nguyen"] = [{"cau": l["cau"], "in": l["in"], "nghe": l["nghe"], "da_hoi_lai": kh.get("giu_nguyen_da_hoi_lai") is True} for l in giu]
            f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
            if kh.get("giu_nguyen_da_hoi_lai") is not True:
                raise Loi("CẢNH BÁO GIỮ NGUYÊN CHỮ LỆCH LỜI: người dùng chọn giữ %d chỗ mà lời nghe lại khác (%s). Hỏi lại người dùng đúng MỘT lần, nêu cả hai bản (chữ in và lời nói), "
                          "rồi ghi trả lời của họ vào tra_loi và đặt giu_nguyen_da_hoi_lai true. Lần cảnh báo đã ghi vào %s (canh_bao_giu_nguyen)." % (
                              len(giu), "; ".join('câu %s in "%s" / nghe "%s"' % (l["cau"], l["in"], l["nghe"]) for l in giu[:6]), f.name))
        con_lech = [l for l in lech if l not in giu]
        if con_lech:
            raise Loi("CÒN %d CHỖ CHỮ IN KHÁC LỜI NGHE LẠI (thừa/thiếu/khác từ, kể cả ở cuối câu): %s. Chép de_nghi_sua_cau của caption-proofread vào sua_cau của từng câu rồi chạy lại caption-proofread, "
                      "hoặc đổi câu; người dùng muốn giữ chỗ nào thì ghi tra_loi cho chỗ đó (từ giữ nguyên). KHÔNG đặt da_xac_nhan_chinh_ta để bỏ qua." % (
                          len(con_lech), "; ".join('câu %s in "%s" / nghe "%s"' % (l["cau"], l["in"], l["nghe"]) for l in con_lech[:8])))
    elif j.get("can_hoi_nguoi_dung"):
        raise Loi("Thẻ chữ có âm tiết nghi sai: %s. Sửa thẻ rồi chạy lại soat-chu.py." % "; ".join('thẻ %d "%s"' % (h["cau"], h["tu"]) for h in j["can_hoi_nguoi_dung"][:8]))
