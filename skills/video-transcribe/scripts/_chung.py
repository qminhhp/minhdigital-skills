# -*- coding: utf-8 -*-
"""Đồ dùng chung của ba lệnh (hang_cho.py, soat_lai.py, xuat_mau.py). Không chạy trực tiếp."""
import sys
sys.dont_write_bytecode = True

import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boc_loi import tim_mlx_whisper  # noqa: E402

THU_MUC = Path(__file__).resolve().parent
CO_BAN = THU_MUC / "boc_loi.py"
CO_BAN_KHONG_LOC = THU_MUC / "boc_loi_khong_loc.py"   # boc_loi.py chạy với danh sách câu bịa quen thuộc để trống (chỉ dùng khi soát lại)
TEN_HANG = "hang-cho.json"
DUOI = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"}
KY_TU_CAM = '\\/:*?"<>|'


class LoiNang(Exception):
    """Lỗi làm dừng cả hàng (ví dụ chưa cài bộ nhận giọng), khác với lỗi của một clip."""


def thoat(msg, ma=2):
    """Báo lỗi cách dùng ra stderr rồi thoát với mã 2 (mã 1 dành cho lỗi thật khi chạy)."""
    print(msg, file=sys.stderr)
    sys.exit(ma)


def thoi_gian():
    return datetime.datetime.now().isoformat(timespec="seconds")


def bo_dau(s):
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()


def chuan_nfc(s):
    return unicodedata.normalize("NFC", s or "")


def dau_van_tay(p):
    st = Path(p).stat()
    return [st.st_size, st.st_mtime_ns]


def doc_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def ghi_json(p, obj):
    """Ghi nguyên tử: ghi tệp tạm rồi đổi tên, bị ngắt giữa chừng thì tệp cũ còn nguyên."""
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(p.name + ".tam")
    tam.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(str(tam), str(p))


def ten_tep_an_toan(s):
    s = "".join("_" if c in KY_TU_CAM or ord(c) < 32 else c for c in s).strip(" .")
    return s or "clip"


def dong_lenh(*phan):
    """Chuỗi lệnh chép dán được: trình Python đang chạy và mỗi phần có nháy kép nếu cần."""
    ra = []
    for x in phan:
        x = str(x)
        ra.append('"%s"' % x if (x == "" or re.search(r"[\s\"'()&;|<>^$]", x) or "\\" in x) else x)
    return " ".join(ra)


def py():
    return '"%s"' % sys.executable


def lenh_py(script, *tham_so):
    return py() + " " + dong_lenh(str(script), *tham_so)


def giet_cay(p):
    """Dừng tiến trình CON do chính mình mở và mọi tiến trình cháu của nó."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=60)
        else:
            import signal
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                p.kill()
    except Exception:
        try:
            p.kill()
        except Exception:
            pass
    try:
        p.wait(timeout=30)
    except Exception:
        pass


def chay_co_han(lenh, han, cwd=None):
    """Chạy lệnh, quá hạn thì dừng cả cây tiến trình. Trả (mã thoát hoặc None nếu quá hạn, chữ ra)."""
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = 0x00000200 | 0x08000000   # CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
    else:
        kw["start_new_session"] = True
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        p = subprocess.Popen([str(x) for x in lenh], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             cwd=cwd, env=env, **kw)
    except FileNotFoundError as e:
        return 127, "không chạy được lệnh: %s" % e
    try:
        out, _ = p.communicate(timeout=han)
    except subprocess.TimeoutExpired:
        giet_cay(p)
        try:
            out, _ = p.communicate(timeout=10)
        except Exception:
            out = b""
        return None, (out or b"").decode("utf-8", errors="replace")
    return p.returncode, (out or b"").decode("utf-8", errors="replace")


def doan_cuoi(txt, n=6):
    d = [x for x in (txt or "").strip().splitlines() if x.strip()]
    return "\n".join(d[-n:])


# ---------- tên model ----------
TEN_MLX = {
    "tiny": "mlx-community/whisper-tiny", "base": "mlx-community/whisper-base-mlx", "small": "mlx-community/whisper-small-mlx",
    "medium": "mlx-community/whisper-medium-mlx", "large": "mlx-community/whisper-large-v3-mlx", "large-v3": "mlx-community/whisper-large-v3-mlx",
    "large-v3-turbo": "mlx-community/whisper-large-v3-turbo", "turbo": "mlx-community/whisper-large-v3-turbo",
}
TEN_FASTER = ["tiny", "base", "small", "medium", "large-v2", "large-v3", "large", "large-v3-turbo", "turbo", "tiny.en", "base.en", "small.en", "medium.en"]


def engine_cua(may):
    """mlx hay faster, theo tuỳ chọn --may hoặc theo máy (Mac chip Apple có mlx_whisper thì mlx)."""
    if may in ("mlx", "faster"):
        return may
    if sys.platform == "darwin" and platform.machine() == "arm64" and tim_mlx_whisper():
        return "mlx"
    return "faster"


def chuan_ten_model(ten, may):
    """Nhận tên ngắn người dùng hay nói (tiny, small, large...). Trả (tên dùng thật, ghi chú đổi tên hoặc None).
    Tên lạ thì dừng và nêu danh sách tên hợp lệ."""
    if not ten:
        return ten, None
    eng = engine_cua(may)
    if "/" in ten or "\\" in ten or Path(ten).exists():
        return ten, None
    k = ten.strip().lower()
    if eng == "mlx":
        if k in TEN_MLX:
            moi = TEN_MLX[k]
            return moi, "Đã đổi tên model '%s' thành '%s' (bộ nhận giọng mlx)." % (ten, moi)
        thoat("Tên model '%s' không dùng được với bộ nhận giọng mlx. Tên ngắn hợp lệ: %s. Hoặc đưa tên đầy đủ kiểu mlx-community/whisper-tiny." % (ten, ", ".join(TEN_MLX)))
    if k in TEN_FASTER:
        return k, (None if k == ten else "Đã đổi tên model '%s' thành '%s'." % (ten, k))
    thoat("Tên model '%s' không dùng được với bộ nhận giọng faster-whisper. Tên hợp lệ: %s." % (ten, ", ".join(TEN_FASTER)))


def ky_tu_la(chuoi):
    """Chữ cái không thuộc bảng chữ Latin (Hán, Kirin, Thái...) lọt vào lời tiếng Việt: model hay sinh khi nghe sai."""
    ra = []
    for c in chuoi:
        if c.isalpha() and not unicodedata.name(c, "").startswith("LATIN") and c not in ra:
            ra.append(c)
    return ra


# ---------- hàng chờ ----------
def doc_hang(ra):
    p = Path(ra) / TEN_HANG
    if not p.is_file():
        return None
    try:
        return doc_json(p)
    except ValueError:
        thoat("Tệp hàng chờ hỏng (không đọc được JSON): %s\nXoá tệp đó rồi chạy lại để lập hàng mới (kết quả đã bóc nằm ở %s không bị mất)." % (p, ra))


def ghi_hang(ra, hang):
    hang["sua_luc"] = thoi_gian()
    ghi_json(Path(ra) / TEN_HANG, hang)


def doc_cau(p):
    """Đọc <tên>.json do boc_loi.py ghi: danh sách {bat_dau, ket_thuc, chu}."""
    d = doc_json(p)
    return [{"bat_dau": float(x["bat_dau"]), "ket_thuc": float(x["ket_thuc"]), "chu": str(x["chu"]).strip()} for x in d if str(x.get("chu", "")).strip()]


def mmss(t):
    t = int(max(0, t))
    return "%02d:%02d" % (t // 60, t % 60)


def srt_giay(x):
    ms = int(round(max(0.0, x) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def tuy_chon_co_ban(opt):
    """Đổi tuỳ chọn đã lưu thành tham số dòng lệnh của boc_loi.py (boc_loi.py)."""
    ds = []
    if opt.get("ngon_ngu"):
        ds += ["--ngon-ngu", opt["ngon_ngu"]]
    if opt.get("goi_y"):
        ds += ["--goi-y", opt["goi_y"]]
    if opt.get("mo_hinh"):
        ds += ["--mo-hinh", opt["mo_hinh"]]
    if opt.get("may") and opt["may"] != "auto":
        ds += ["--may", opt["may"]]
    if opt.get("cau_ao_giac"):
        ds += ["--cau-ao-giac", opt["cau_ao_giac"]]
    return ds


def hash_tep(p):
    h = hashlib.sha1()
    h.update(Path(p).read_bytes())
    return h.hexdigest()[:12]


def chay_co_ban_mot_clip(tep, thu_muc_tam, opt, han, khong_loc=False):
    """Chạy boc_loi.py cho đúng MỘT clip trong một tiến trình riêng, có hạn cứng.
    Trả (loại, nội dung): ("ok", mục tong-hop) | ("qua-han", chữ) | ("loi", chữ) | ("loi-tep", chữ)."""
    thu_muc_tam = Path(thu_muc_tam)
    if thu_muc_tam.exists():
        shutil.rmtree(thu_muc_tam, ignore_errors=True)
    thu_muc_tam.mkdir(parents=True, exist_ok=True)
    lenh = [sys.executable, "-B", str(CO_BAN_KHONG_LOC if khong_loc else CO_BAN), str(tep), "--ra", str(thu_muc_tam)] + tuy_chon_co_ban(opt)
    rc, out = chay_co_han(lenh, han)
    if rc is None:
        return "qua-han", "quá hạn %ds, đã dừng clip này" % han
    if rc != 0:
        if "Chưa có bộ nhận giọng" in out:
            raise LoiNang(doan_cuoi(out, 8))
        return "loi", doan_cuoi(out) or ("boc_loi.py thoát với mã %s" % rc)
    j = thu_muc_tam / "tong-hop.json"
    try:
        kq = doc_json(j)[0]
    except (OSError, ValueError, IndexError):
        return "loi", "boc_loi.py không ghi tong-hop.json: " + doan_cuoi(out)
    if kq.get("ly_do") == "ffmpeg không đọc được tiếng":
        return "loi-tep", "ffmpeg không đọc được tiếng của tệp này (tệp hỏng hoặc định dạng lạ)"
    return "ok", kq
