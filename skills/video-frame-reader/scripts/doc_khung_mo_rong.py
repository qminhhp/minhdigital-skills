#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đọc khung hình video: AI mô tả từng cảnh cho NHIỀU video một lệnh, có trần chi phí dừng thật,
chạy tiếp không gọi lại cảnh đã xong, và xuất bảng cảnh thành kịch bản (Markdown, CSV, TXT).

Phần đo (điểm cắt, cú máy, chữ trên hình, ảnh lưới) là mã của doc_khung.py; tệp này gọi nó cho từng video.

Các lệnh:
  uoc-tinh   đo video (miễn phí), in số cảnh cần gọi AI và chi phí ước tính. KHÔNG gọi API.
  chay       đo + nhờ AI mô tả từng cảnh. Dừng thật trước khi vượt --tran-usd. Gõ lại đúng lệnh để làm tiếp.
  kich-ban   xuất bảng cảnh (kèm mô tả AI, chữ trên hình, lời thoại từ tệp .srt nếu có) thành kịch bản .md, .csv, .txt
  kiem-tra   đọc lại thư mục kết quả, kiểm số cảnh, số tiền, tệp kịch bản; in khối tóm tắt để báo người dùng

Cấu hình qua biến môi trường (khoá không bao giờ nằm trong tham số dòng lệnh, không ghi ra tệp):
  AI_API_KEY (hoặc ANTHROPIC_API_KEY)   khoá API
  AI_API_URL    địa chỉ API (mặc định: API Claude, https://api.anthropic.com/v1/messages)
  AI_KIEU       anthropic (kiểu /v1/messages) hoặc openai (kiểu /v1/chat/completions, dùng cho model chạy tại chỗ); bỏ trống thì đoán theo đuôi địa chỉ
  AI_MODEL      tên model (hoặc --mo-hinh); mặc định claude-sonnet-5-5 khi dùng địa chỉ mặc định
  AI_GIA_VAO_USD_1M, AI_GIA_RA_USD_1M   giá USD cho 1 triệu token vào, ra (hoặc --gia-vao, --gia-ra); đặt 0 cho model chạy tại chỗ
  AI_EXTRA_JSON JSON gộp thêm vào thân yêu cầu, ví dụ tắt chế độ "nghĩ": {"reasoning_effort":"none"}

Ví dụ:
  python doc_khung_mo_rong.py uoc-tinh thu-muc-video --ra kq
  python doc_khung_mo_rong.py chay thu-muc-video --ra kq --tran-usd 0.5
  python doc_khung_mo_rong.py kich-ban --ra kq [--loi thu-muc-srt]
Chỉ dùng với video của bạn hoặc được phép dùng.
"""
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill (đặt trước mọi import khác)
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import csv
import datetime
import hashlib
import http.client
import json
import os
import re
import socket
import subprocess
import time
import urllib.error
import urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")

QUA = Path(__file__).resolve().parent
CO_BAN = QUA / "doc_khung.py"
PHIEN_BAN_LENH = "v1"             # đổi lời nhắc thì đổi số này để cảnh cũ được mô tả lại
URL_MAC_DINH = "https://api.anthropic.com/v1/messages"
MODEL_MAC_DINH = "claude-sonnet-5-5"
GIA_MAC_DINH = (3.0, 15.0)        # CHỈ để ước tính khi dùng địa chỉ mặc định; hãy chỉnh theo bảng giá hiện hành
HE_SO_VAO_BAN_DAU = 1.15          # nhân thêm vào ước tính token vào cho lượt đầu; sau đó chỉnh theo token thật
TOKEN_LOI_NHAC = 350
TOKEN_RA_KY_VONG = 140
DUOI_VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}
KY_TU_CAM = re.compile(r'[\\/:*?"<>|\x00-\x1f]')

MAC_DINH = dict(ra="doc-khung-ket-qua-ai", toi_da=900.0, khong_ocr=False, anh_moi_canh=2, mo_hinh=None, tran_usd=1.0,
                gia_vao=None, gia_ra=None, max_tokens=300, het_gio=120.0, thu_lai=3, thu_lai_dinh_dang=1,
                cho_dau=2.0, cho_toi_da=60.0, tran_cho=600.0, han_do=1800.0, dinh_dang="md,csv,txt", loi=None)
KHONG_LUU = {"yes", "nhu_lan_truoc", "lenh"}
_KHOA_CAN_CHE = []


def che_khoa(t):
    for k in _KHOA_CAN_CHE:
        if k:
            t = t.replace(k, "***")
    return t


def nhay(s):
    return '"' + str(s) + '"'


def lenh_dau():
    return ("& " if sys.platform == "win32" else "") + nhay(sys.executable) + " " + nhay(Path(__file__).resolve())


def ten_an_toan(s):
    s = KY_TU_CAM.sub("-", s).strip(" .")
    return s or "video"


def giay_hhmmss(s):
    s = max(0.0, float(s))
    return "%d:%04.1f" % (int(s) // 60, s % 60)


def ghi_nguyen_tu(duong, noi_dung):
    """Ghi tệp văn bản qua tệp tạm rồi đổi tên: bị ngắt giữa chừng không để lại tệp hỏng."""
    tam = duong.with_name(duong.name + ".tam")
    tam.write_text(noi_dung, encoding="utf-8")
    os.replace(tam, duong)


# ---------------------------------------------------------------- khoá thư mục (một thư mục kết quả, một tiến trình)

def tien_trinh_song(pid):
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        k.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        k.CloseHandle.argtypes = [ctypes.c_void_p]
        k.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        h = k.OpenProcess(0x1000, False, pid)       # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            ma = ctypes.c_ulong()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(ma))) and ma.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


class KhoaThuMuc:
    """Hai tiến trình cùng ghi một sổ chi phí là mất dữ liệu: giữ một tệp khoá có PID; khoá của tiến trình đã chết thì bỏ."""

    def __init__(self, ra):
        self.duong = ra / ".dang-chay"
        self.co = False

    def __enter__(self):
        for _ in range(3):
            try:
                fd = os.open(str(self.duong), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                self.co = True
                return self
            except FileExistsError:
                try:
                    pid = int(self.duong.read_text(encoding="utf-8").strip() or 0)
                except (ValueError, OSError):
                    pid = 0
                if pid and tien_trinh_song(pid):
                    sys.exit("Thư mục kết quả đang được một lệnh khác dùng (PID %d). Chờ lệnh đó xong, hoặc dùng --ra khác." % pid)
                try:
                    self.duong.unlink()
                except OSError:
                    pass
        sys.exit("Không giữ được khoá thư mục kết quả (%s)." % self.duong)

    def __exit__(self, *a):
        if self.co:
            try:
                self.duong.unlink()
            except OSError:
                pass


# ---------------------------------------------------------------- tìm video

def thu_thap_video(nguon):
    ds, thieu = [], []

    def them(p):
        p = Path(p)
        if p not in ds:
            ds.append(p)

    for n in nguon:
        p = Path(n)
        if p.is_dir():
            vs = sorted((x for x in p.iterdir() if x.is_file() and x.suffix.lower() in DUOI_VIDEO), key=lambda x: x.name.lower())
            if not vs:
                thieu.append("%s (thư mục không có video .mp4 .mov .mkv .webm .m4v .avi)" % p)
            for v in vs:
                them(v)
        elif p.is_file() and p.suffix.lower() == ".txt":
            for d in p.read_text(encoding="utf-8-sig").splitlines():
                d = d.strip()
                if not d or d.startswith("#"):
                    continue
                q = Path(d)
                q = q if q.is_absolute() else p.parent / q
                if q.is_file():
                    them(q)
                else:
                    thieu.append("%s (ghi trong %s)" % (q, p.name))
        elif p.is_file():
            them(p)
        else:
            thieu.append(str(p))
    if thieu:
        sys.exit("Không thấy các mục sau, dừng trước khi làm gì (sửa đường dẫn rồi gõ lại):\n  " + "\n  ".join(thieu))
    if not ds:
        sys.exit("Chưa có video nào. Đưa vào một tệp video, một thư mục chứa video, hoặc một tệp .txt liệt kê đường dẫn video.")
    return [d.resolve() for d in ds]


def dau_van_tay(v):
    h = hashlib.sha1()
    kt = v.stat().st_size
    h.update(str(kt).encode())
    with open(v, "rb") as f:
        h.update(f.read(262144))
        if kt > 524288:
            f.seek(-262144, 2)
            h.update(f.read(262144))
    return h.hexdigest()


def dat_ten_thu_muc(ds):
    """Tên thư mục kết quả cho từng video; trùng tên thì thêm 4 ký tự băm của đường dẫn."""
    dem = {}
    for v in ds:
        dem[v.stem.lower()] = dem.get(v.stem.lower(), 0) + 1
    ra = []
    for v in ds:
        t = ten_an_toan(v.stem)
        if dem[v.stem.lower()] > 1:
            t += "-" + hashlib.sha1(str(v).encode("utf-8")).hexdigest()[:4]
        ra.append(t)
    return ra


# ---------------------------------------------------------------- đo (gọi doc_khung.py)

def do_video(v, tm, a):
    """Trả (do.json đã đọc, 'moi'|'da_co', thông báo lỗi hoặc '', ghi chú máy đo)."""
    tm.mkdir(parents=True, exist_ok=True)
    nguon = tm / "nguon-do.json"
    dau = dau_van_tay(v)
    mong = {"dau": dau, "toi_da": a.toi_da, "khong_ocr": bool(a.khong_ocr)}
    try:
        cu = json.loads(nguon.read_text(encoding="utf-8")) if nguon.exists() else None
    except (ValueError, OSError):
        cu = None
    dj = tm / "do.json"
    if cu == mong and dj.exists():
        try:
            return json.loads(dj.read_text(encoding="utf-8")), "da_co", "", []
        except (ValueError, OSError):
            pass
    cmd = [sys.executable, str(CO_BAN), str(v), "--ra", str(tm), "--toi-da", str(a.toi_da)] + (["--khong-ocr"] if a.khong_ocr else [])
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=a.han_do, env=env)
    except subprocess.TimeoutExpired:
        return None, "", "đo quá hạn %g giây" % a.han_do, []
    if r.returncode != 0 or not dj.exists():
        duoi = [d for d in (r.stdout + "\n" + r.stderr).strip().splitlines() if d.strip()][-3:]
        return None, "", "máy đo báo lỗi (mã %d): %s" % (r.returncode, " | ".join(duoi)), []
    try:
        d = json.loads(dj.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None, "", "do.json không đọc được", []
    ghi_nguyen_tu(nguon, json.dumps(mong))
    return d, "moi", "", d.get("ghi_chu", [])


# ---------------------------------------------------------------- cấu hình API

class CauHinh:
    def __init__(self, kieu, url, model, khoa, gia_vao, gia_ra, them, tu_mac_dinh):
        self.kieu, self.url, self.model, self.khoa = kieu, url, model, khoa
        self.gia_vao, self.gia_ra, self.them, self.tu_mac_dinh = gia_vao, gia_ra, them, tu_mac_dinh

    def usd(self, vao, ra):
        return (vao * self.gia_vao + ra * self.gia_ra) / 1e6


def _so(ten):
    v = os.environ.get(ten, "").strip()
    try:
        return float(v) if v else None
    except ValueError:
        sys.exit("%s phải là một số." % ten)


def doc_cau_hinh(a, can_khoa):
    e = os.environ.get
    url = e("AI_API_URL", "").strip() or URL_MAC_DINH
    mac_dinh = url == URL_MAC_DINH
    model = a.mo_hinh or e("AI_MODEL", "").strip() or (MODEL_MAC_DINH if mac_dinh else "")
    if not model:
        sys.exit("Thiếu tên model: đặt AI_MODEL hoặc --mo-hinh (khi dùng địa chỉ API riêng thì không có model mặc định).")
    kieu = e("AI_KIEU", "").strip().lower()
    if not kieu:
        if url.rstrip("/").endswith("/messages"):
            kieu = "anthropic"
        elif url.rstrip("/").endswith("/chat/completions"):
            kieu = "openai"
        else:
            sys.exit("Không đoán được kiểu API từ địa chỉ. Đặt AI_KIEU là anthropic hoặc openai.")
    if kieu not in ("anthropic", "openai"):
        sys.exit("AI_KIEU chỉ nhận anthropic hoặc openai.")
    model_mac_dinh = not (a.mo_hinh or e("AI_MODEL", "").strip())
    gv = a.gia_vao if a.gia_vao is not None else _so("AI_GIA_VAO_USD_1M")
    gr = a.gia_ra if a.gia_ra is not None else _so("AI_GIA_RA_USD_1M")
    gia_mac_dinh = gv is None or gr is None
    if gv is None or gr is None:
        if mac_dinh:
            gv, gr = GIA_MAC_DINH
        else:
            sys.exit("Thiếu giá model: đặt AI_GIA_VAO_USD_1M và AI_GIA_RA_USD_1M (USD cho 1 triệu token; đặt 0 nếu model chạy tại chỗ, miễn phí). "
                     "Cần giá để ước tính tiền và canh trần chi phí.")
    if gv < 0 or gr < 0:
        sys.exit("Giá token không được âm.")
    try:
        them = json.loads(e("AI_EXTRA_JSON", "") or "{}")
        if not isinstance(them, dict):
            raise ValueError
    except ValueError:
        sys.exit("AI_EXTRA_JSON không phải JSON hợp lệ (một đối tượng { ... }). Mac: export AI_EXTRA_JSON='{\"reasoning_effort\":\"none\"}'. "
                 "Windows PowerShell: $env:AI_EXTRA_JSON = '{\"reasoning_effort\":\"none\"}'")
    khoa = e("AI_API_KEY", "").strip() or e("ANTHROPIC_API_KEY", "").strip()
    cuc_bo = re.match(r"https?://(127\.0\.0\.1|localhost|\[::1\])[:/]", url) is not None
    if can_khoa and not khoa and not cuc_bo:
        sys.exit("Chưa có khoá API: đặt biến môi trường AI_API_KEY (hoặc ANTHROPIC_API_KEY). Không dán khoá vào lệnh hay tệp.")
    if khoa:
        _KHOA_CAN_CHE.append(khoa)
    cfg = CauHinh(kieu, url, model, khoa, gv, gr, them, mac_dinh)
    cfg.model_mac_dinh, cfg.gia_mac_dinh = model_mac_dinh, gia_mac_dinh
    return cfg


def tran_token_that(cfg, max_tok):
    """AI_EXTRA_JSON được gộp SAU CÙNG vào thân yêu cầu, nên khoá max_tokens trong đó ghi đè trần máy đặt."""
    try:
        v = int(cfg.them.get("max_tokens", max_tok))
        return v if v > 0 else max_tok
    except (ValueError, TypeError):
        return max_tok


# ---------------------------------------------------------------- gọi API

class LoiApi(Exception):
    def __init__(self, loai, nhom, mo_ta, cho=None):
        super().__init__(mo_ta)
        self.loai, self.nhom, self.mo_ta, self.cho = loai, nhom, mo_ta, cho


def doc_retry_after(v):
    if not v:
        return None
    v = v.strip()
    try:
        return max(0.0, float(v))
    except ValueError:
        pass
    try:
        return max(0.0, parsedate_to_datetime(v).timestamp() - time.time())
    except Exception:
        return None


def loi_tu_http(e):
    ma = e.code
    try:
        than = e.read(400).decode("utf-8", "replace").replace("\n", " ").strip()
    except Exception:
        than = ""
    mo_ta = "HTTP %d" % ma + (": " + che_khoa(than)[:200] if than else "")
    cho = doc_retry_after(e.headers.get("Retry-After")) if e.headers else None
    if ma == 429 or ma in (408, 425) or ma >= 500:
        return LoiApi("tam", "429" if ma == 429 else "5xx", mo_ta, cho)
    if ma in (401, 403, 404):
        return LoiApi("ca_lan", "khac", mo_ta)
    return LoiApi("lo", "khac", mo_ta)


def goi_api(cfg, anh_b64, lenh, max_tokens, het_gio):
    """Trả (văn bản, token vào, token ra). Ném LoiApi đã phân loại."""
    if cfg.kieu == "anthropic":
        nd = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b}} for b in anh_b64]
        body = {"model": cfg.model, "max_tokens": max_tokens, "messages": [{"role": "user", "content": nd + [{"type": "text", "text": lenh}]}]}
        head = {"anthropic-version": "2023-06-01", "content-type": "application/json"}
        if cfg.khoa:
            head["x-api-key"] = cfg.khoa
    else:
        nd = [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}} for b in anh_b64]
        body = {"model": cfg.model, "temperature": 0, "max_tokens": max_tokens, "messages": [{"role": "user", "content": nd + [{"type": "text", "text": lenh}]}]}
        head = {"content-type": "application/json"}
        if cfg.khoa:
            head["Authorization"] = "Bearer " + cfg.khoa
    body.update(cfg.them)
    rq = urllib.request.Request(cfg.url, data=json.dumps(body).encode("utf-8"), headers=head, method="POST")
    try:
        with urllib.request.urlopen(rq, timeout=het_gio) as r:
            tho = r.read()
    except urllib.error.HTTPError as e:
        raise loi_tu_http(e)
    except (socket.timeout, TimeoutError):
        raise LoiApi("tam", "het_gio", "hết giờ chờ (%gs)" % het_gio)
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise LoiApi("tam", "het_gio", "hết giờ chờ (%gs)" % het_gio)
        raise LoiApi("tam", "mang", "lỗi mạng: " + che_khoa("%s %s" % (type(e.reason).__name__, e.reason))[:150])
    except (ConnectionError, http.client.HTTPException, OSError) as e:
        raise LoiApi("tam", "mang", "mất kết nối: " + che_khoa("%s %s" % (type(e).__name__, e))[:150])
    try:
        d = json.loads(tho.decode("utf-8"))
        if cfg.kieu == "anthropic":
            text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
            u = d.get("usage", {})
            return text, int(u.get("input_tokens", 0)), int(u.get("output_tokens", 0))
        text = d["choices"][0]["message"]["content"] or ""
        u = d.get("usage", {})
        return text, int(u.get("prompt_tokens", 0)), int(u.get("completion_tokens", 0))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise LoiApi("tam", "khac", "phản hồi 200 nhưng không đúng dạng API")


LOI_NHAC = ("Các ảnh là khung hình liên tiếp của MỘT cảnh trong video. Mô tả khách quan, không bình luận hay đánh giá. "
            "Chỉ trả về JSON một dòng, không thêm chữ nào khác: "
            '{"mo_ta": "một câu về cảnh", "co_canh": "toan|trung|can|cuc-can|khac", "doi_tuong": ["tối đa 5 vật hoặc người thấy rõ"], '
            '"co_nguoi": true|false}')


def doc_ket_qua_ai(text):
    """Lấy đối tượng JSON mô tả cảnh từ văn bản model trả. Trả dict có mo_ta khác rỗng, hoặc None."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None
    if not isinstance(d, dict) or not str(d.get("mo_ta", "")).strip():
        return None
    out = {"mo_ta": str(d["mo_ta"]).strip()}
    if d.get("co_canh") not in (None, ""):
        out["co_canh"] = str(d["co_canh"]).strip()
    dt = d.get("doi_tuong")
    if isinstance(dt, list):
        out["doi_tuong"] = [str(x).strip() for x in dt if str(x).strip()][:5]
    elif isinstance(dt, str) and dt.strip():
        out["doi_tuong"] = [dt.strip()]
    if isinstance(d.get("co_nguoi"), bool):
        out["co_nguoi"] = d["co_nguoi"]
    return out


# ---------------------------------------------------------------- sổ tiến độ và chi phí

class So:
    """Tệp nối thêm từng dòng JSON: 'chi' (mỗi phản hồi có tính tiền) và 'xong' (cảnh đã có mô tả). Ghi ngay sau mỗi lượt."""

    def __init__(self, duong):
        self.duong = duong
        self.xong = {}
        self.chi_usd = 0.0
        self.chi_tv = self.chi_tr = 0
        self.dong_hong = 0
        self.can_xuong_dong = False
        if duong.exists():
            tho = duong.read_text(encoding="utf-8")
            self.can_xuong_dong = bool(tho) and not tho.endswith("\n")
            for d in tho.splitlines():
                if not d.strip():
                    continue
                try:
                    j = json.loads(d)
                except ValueError:
                    self.dong_hong += 1
                    continue
                if j.get("loai") == "chi":
                    self.chi_usd += float(j.get("usd", 0))
                    self.chi_tv += int(j.get("tv", 0))
                    self.chi_tr += int(j.get("tr", 0))
                elif j.get("loai") == "xong" and j.get("khoa"):
                    self.xong[j["khoa"]] = j.get("mo_ta_ai", {})

    def _ghi(self, j):
        with open(self.duong, "a", encoding="utf-8") as f:
            if self.can_xuong_dong:
                f.write("\n")
                self.can_xuong_dong = False
            f.write(json.dumps(j, ensure_ascii=False) + "\n")
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass

    def ghi_chi(self, video, canh, tv, tr, usd):
        self._ghi({"loai": "chi", "video": video, "canh": canh, "tv": tv, "tr": tr, "usd": round(usd, 8),
                   "luc": datetime.datetime.now().isoformat(timespec="seconds")})
        self.chi_usd += usd
        self.chi_tv += tv
        self.chi_tr += tr

    def ghi_xong(self, khoa, video, canh, mo_ta_ai):
        self._ghi({"loai": "xong", "khoa": khoa, "video": video, "canh": canh, "mo_ta_ai": mo_ta_ai})
        self.xong[khoa] = mo_ta_ai


# ---------------------------------------------------------------- việc cần làm

class Canh:
    def __init__(self, video, tm, c, khung, khoa, ghi_chu=""):
        self.video, self.tm, self.c, self.khung, self.khoa, self.ghi_chu = video, tm, c, khung, khoa, ghi_chu


LE_BIEN = 0.5      # giây: khung có nhãn giây cách điểm cắt gần hơn mức này bị coi là có thể thuộc cảnh bên cạnh
GHI_CHU_NGAN = "cảnh ngắn, ảnh mẫu có thể lẫn cảnh bên"


def gio_khung(ten):
    """Nhãn giây của khung do doc_khung.py lưu: f00030.jpg là 3,0 giây."""
    m = re.match(r"f(\d+)\.jpg$", ten)
    return int(m.group(1)) / 10.0 if m else None


def rai_deu(ds, n):
    if n >= len(ds):
        return list(ds)
    if n == 1:
        return [ds[len(ds) // 2]]
    return [ds[i] for i in sorted({round(i * (len(ds) - 1) / (n - 1)) for i in range(n)})]


def trich_khung_giua(video, t, out):
    """Một ffmpeg: một khung tại giây t, cạnh dài 640 như doc_khung.py. Trả True nếu có tệp."""
    sc = "scale='if(gt(iw,ih),640,-2)':'if(gt(iw,ih),-2,640)'"
    tam = out.with_name(out.stem + ".tam.jpg")
    try:
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-ss", "%.3f" % t, "-i", str(video), "-frames:v", "1", "-an",
                        "-vf", "format=yuv420p," + sc, "-pix_fmt", "yuvj420p", "-q:v", "3", str(tam)],
                       capture_output=True, timeout=180)
        if tam.exists() and tam.stat().st_size > 0:
            os.replace(tam, out)
            return True
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        tam.unlink()
    except OSError:
        pass
    return False


def chon_khung(c, kd, n, video=None, het_video=None):
    """Chọn ảnh gửi AI cho một cảnh. Trả (list đường dẫn, ghi chú).
    doc_khung.py lưu khung mỗi giây với nhãn giây làm tròn tới 0,25 giây, và điểm cắt cũng lệch tới 0,25 giây, nên khung nằm sát biên
    có thể đã là hình của cảnh bên cạnh. Chỉ lấy khung cách mỗi biên (điểm cắt) ít nhất LE_BIEN giây. Cảnh không còn khung nào
    như vậy: trích riêng một khung ở giữa cảnh bằng ffmpeg (nếu có video), không được thì lấy khung gần giữa nhất; ghi chú cảnh ngắn."""
    ds = c.get("khung") or []
    if not ds:
        return [], ""
    tu, den = c["tu"], c["den"]
    thap = tu + LE_BIEN if tu > 0.001 else -1.0
    cao = den - LE_BIEN if (het_video is None or den < het_video - 0.001) else 1e9
    an_toan = [t for t in ds if gio_khung(t) is not None and thap <= gio_khung(t) <= cao]
    if an_toan:
        return [kd / t for t in rai_deu(an_toan, n)], ""
    giua = (tu + den) / 2
    p = kd / ("g%06d.jpg" % int(round(giua * 100)))
    if p.exists() or (video is not None and trich_khung_giua(video, giua, p)):
        return [p], GHI_CHU_NGAN
    gan = min(ds, key=lambda t: abs((gio_khung(t) if gio_khung(t) is not None else giua) - giua))
    return [kd / gan], GHI_CHU_NGAN


def khoa_canh(khung, model, n):
    h = hashlib.sha1(("%s|%s|%d|" % (PHIEN_BAN_LENH, model, n)).encode("utf-8"))
    for p in khung:
        h.update(hashlib.sha1(p.read_bytes()).digest())
    return h.hexdigest()[:24]


def lap_viec(cac_video, model, n):
    """cac_video: [(tên, thư mục, do.json, đường dẫn video)]. Trả list Canh theo thứ tự video rồi cảnh."""
    ra = []
    for ten, tm, do, v in cac_video:
        kd = tm / "khung"
        for c in do.get("canh", []):
            kh, gc = chon_khung(c, kd, n, v, do.get("da_doc_den_giay"))
            ra.append(Canh(ten, tm, c, kh, khoa_canh(kh, model, n) if kh else "", gc))
    return ra


def uoc_tinh_canh(L, canh, n_anh):
    tv = 0
    for p in canh.khung[:n_anh]:
        _, (w, h) = L.anh_b64(p)
        tv += int(w * h / 750)
    return tv + TOKEN_LOI_NHAC


# ---------------------------------------------------------------- chạy

class DungChay(Exception):
    def __init__(self, ly_do, ma=2):
        super().__init__(ly_do)
        self.ly_do, self.ma = ly_do, ma


class May:
    def __init__(self, a, cfg, so, L):
        self.a, self.cfg, self.so, self.L = a, cfg, so, L
        self.he_so = HE_SO_VAO_BAN_DAU
        self.so_goi = self.so_goi_loi = 0
        self.cho_tong = 0.0
        self.lan_nay_usd = 0.0
        self.lan_nay_tv = self.lan_nay_tr = 0
        self.goi_xong = 0
        self.canh_xong_lan_nay = 0
        self.hong = []                # [(video, stt, lý do)]
        self.lo_lien_tiep = 0         # cảnh liên tiếp bị từ chối vĩnh viễn (lỗi 4xx)
        self.tam_lien_tiep = 0
        self.nghi_lien_tiep = 0
        self.tran_that = tran_token_that(cfg, a.max_tokens)

    def toi_da_luot(self, tv_uoc):
        return self.cfg.usd(tv_uoc * self.he_so, self.tran_that)

    def kiem_tran(self, tv_uoc, con_lai):
        t = self.toi_da_luot(tv_uoc)
        if self.so.chi_usd + t > self.a.tran_usd:
            raise DungChay("DỪNG để giữ trần %g USD: đã tiêu %.4f USD (cộng dồn các lần chạy trong thư mục này), lượt kế có thể tốn tới %.4f USD "
                           "(tính theo trần token ra %d). Còn %d cảnh chưa mô tả. Muốn làm tiếp: nâng --tran-usd có chủ ý rồi gõ lại đúng lệnh cũ."
                           % (self.a.tran_usd, self.so.chi_usd, t, self.tran_that, con_lai), ma=2)

    def cho(self, giay, vi_sao):
        if self.cho_tong + giay > self.a.tran_cho:
            raise DungChay("đã hết trần thời gian chờ (%gs) mà API vẫn chưa ổn (%s). Kết quả đã làm được vẫn lưu; gõ lại đúng lệnh cũ sau khi API ổn." % (self.a.tran_cho, vi_sao), ma=2)
        print("    %s; chờ %.1fs rồi thử lại" % (vi_sao, giay), flush=True)
        t0 = time.monotonic()
        time.sleep(giay)
        self.cho_tong += time.monotonic() - t0

    def lam_canh(self, canh, tv_uoc, con_lai):
        """Làm một cảnh. Trả None nếu xong, hoặc chuỗi lý do nếu cảnh này hỏng (các cảnh khác vẫn làm)."""
        a = self.a
        anh = [self.L.anh_b64(p)[0] for p in canh.khung[:a.anh_moi_canh]]
        thu_tam = thu_dd = 0
        while True:
            self.kiem_tran(tv_uoc, con_lai)
            try:
                text, tv, tr = goi_api(self.cfg, anh, LOI_NHAC, a.max_tokens, a.het_gio)
            except LoiApi as e:
                self.so_goi += 1
                self.so_goi_loi += 1
                if e.loai == "ca_lan":
                    raise DungChay("lỗi không thử lại được, dừng cả lần chạy: %s. Kiểm khoá, địa chỉ, tên model. Kết quả đã làm vẫn lưu." % e.mo_ta, ma=1)
                if e.loai == "lo":
                    self.lo_lien_tiep += 1
                    if self.lo_lien_tiep >= 3:
                        raise DungChay("3 cảnh liên tiếp bị máy chủ từ chối (%s). Có thể model này không nhận ảnh, hoặc AI_EXTRA_JSON sai. "
                                       "Dừng để khỏi gọi tiếp vô ích; kết quả đã làm vẫn lưu." % e.mo_ta, ma=1)
                    return e.mo_ta
                if thu_tam >= a.thu_lai:
                    self.tam_lien_tiep += 1
                    if self.tam_lien_tiep >= 3:
                        raise DungChay("3 cảnh liên tiếp lỗi tạm (%s). API chưa ổn: dừng, kết quả đã làm vẫn lưu; gõ lại đúng lệnh cũ sau." % e.mo_ta, ma=2)
                    return "%s (đã thử %d lần)" % (e.mo_ta, thu_tam + 1)
                cho = max(min(a.cho_dau * 2 ** thu_tam, a.cho_toi_da), e.cho or 0.0)
                self.cho(cho, "lỗi tạm: " + e.mo_ta)
                thu_tam += 1
                continue
            self.lo_lien_tiep = self.tam_lien_tiep = 0
            self.so_goi += 1
            usd = self.cfg.usd(tv, tr)
            if tv == 0 and tr == 0:      # máy chủ không báo token: tính theo ước tính tối đa để trần vẫn có nghĩa
                tv, tr = int(tv_uoc * self.he_so), self.tran_that
                usd = self.cfg.usd(tv, tr)
            self.so.ghi_chi(canh.video, canh.c["stt"], tv, tr, usd)
            self.lan_nay_usd += usd
            self.lan_nay_tv += tv
            self.lan_nay_tr += tr
            self.goi_xong += 1
            if tv_uoc > 0 and tv > 0:
                self.he_so = max(self.he_so, tv / tv_uoc, 1.0)
            kq = doc_ket_qua_ai(text)
            if kq:
                self.nghi_lien_tiep = 0
                self.so.ghi_xong(canh.khoa, canh.video, canh.c["stt"], kq)
                self.canh_xong_lan_nay += 1
                return None
            if tr >= 0.9 * self.tran_that:     # rỗng hoặc bị cắt mà token ra chạm trần: nghi model dùng hết token cho phần nghĩ
                self.nghi_lien_tiep += 1
                print("    CHẨN ĐOÁN: phản hồi %s và số token ra (%d) chạm trần (%d). Có thể model đang dùng hết token cho phần nghĩ. "
                      "Khai AI_EXTRA_JSON để tắt hoặc giảm chế độ nghĩ; ví dụ với Ollama qua địa chỉ có đuôi /v1/chat/completions: "
                      "{\"reasoning_effort\":\"none\"} (máy chủ khác thì xem tài liệu của máy chủ đó). "
                      "Không tắt được thì nới trần: {\"max_tokens\":4000} (trần chi phí sẽ tính theo số này), tăng --het-gio."
                      % ("rỗng" if not text.strip() else "bị cắt", tr, self.tran_that), flush=True)
                if self.nghi_lien_tiep >= 2:
                    raise DungChay("2 cảnh liên tiếp model trả rỗng hoặc bị cắt, token ra chạm trần (nghi dùng hết token cho phần nghĩ). "
                                   "Dừng để khỏi tốn thêm. Khai AI_EXTRA_JSON như chẩn đoán trên rồi gõ lại đúng lệnh cũ.", ma=2)
                return "model trả rỗng hoặc bị cắt (token ra chạm trần %d)" % self.tran_that
            thu_dd += 1
            if thu_dd > a.thu_lai_dinh_dang:
                return "model trả không đúng dạng JSON mô tả cảnh"


def gop_vao_ket_qua(cac_video, so, viec):
    """Ghi mô tả AI (và ghi chú ảnh cảnh ngắn) vào do.json và bang-canh.txt của từng video (tệp của doc_khung.py, giữ nguyên các cột đo)."""
    co = 0
    theo = {(cv.tm, cv.c["stt"]): cv for cv in viec}
    for ten, tm, do, v in cac_video:
        doi = False
        mo = {}
        for c in do.get("canh", []):
            cv = theo.get((tm, c["stt"]))
            if cv is None:
                continue
            if cv.ghi_chu:
                c["ghi_chu_anh"] = cv.ghi_chu
                doi = True
            elif "ghi_chu_anh" in c:
                del c["ghi_chu_anh"]
                doi = True
            if cv.khoa and cv.khoa in so.xong:
                c["mo_ta_ai"] = so.xong[cv.khoa]
                mo[c["stt"]] = str(so.xong[cv.khoa].get("mo_ta", ""))
                doi = True
                co += 1
        if not doi:
            continue
        ghi_nguyen_tu(tm / "do.json", json.dumps(do, ensure_ascii=False, indent=1))
        bc = tm / "bang-canh.txt"
        if bc.exists() and mo:
            theo_c = {c["stt"]: c for c in do.get("canh", [])}
            dong = []
            for d in bc.read_text(encoding="utf-8").splitlines():
                m = re.match(r"^(\d+)\s", d)
                if m and int(m.group(1)) in theo_c and int(m.group(1)) in mo:
                    c = theo_c[int(m.group(1))]
                    mat = "?" if c.get("co_mat_nhin_thang") is None else ("có" if c["co_mat_nhin_thang"] else "không")
                    d = "%-4d %-13s %-6s %-26s %-6s %s" % (c["stt"], "%.1f-%.1f" % (c["tu"], c["den"]), c["dai"], c["cu_may"], mat, mo[c["stt"]][:60])
                dong.append(d)
            ghi_nguyen_tu(bc, "\n".join(dong) + "\n")
    return co


def luu_tuy_chon(ra, a):
    d = {k: v for k, v in vars(a).items() if k not in KHONG_LUU and k not in ("cmd",) and not callable(v)}
    ghi_nguyen_tu(ra / "tuy-chon.json", json.dumps(d, ensure_ascii=False, indent=1))


def dong_thieu_tuy_chon(ghi_chu, khong_ocr=False):
    """Máy chưa cài phần tuỳ chọn thì cột tương ứng để trống: nói rõ điều đó. Trả list dòng (rỗng nếu không thiếu gì)."""
    mat = any("bỏ qua dò mặt" in g for g in ghi_chu)
    chu = any("bỏ qua chữ trên hình" in g for g in ghi_chu)
    cot, nn, ra = [], [], []
    if mat:
        cot.append("Mặt nhìn thẳng")
        nn.append("opencv (bộ dò mặt; OpenCV 5 không có bộ này, cần cài opencv-python-headless<5)")
    if chu:
        cot.append("Chữ trên hình")
        nn.append("Tesseract và pytesseract (đọc chữ)")
    if cot:
        ra.append("Cột %s để trống vì máy chưa cài %s. Cài xong thì xoá thư mục con của video trong thư mục kết quả rồi chạy lại `chay` "
                  "(mô tả AI đã có vẫn được dùng lại, không tính tiền lại)." % (" và cột ".join(cot), " và ".join(nn)))
    if khong_ocr and not chu:
        ra.append("Cột Chữ trên hình để trống vì lần đo này dùng --khong-ocr.")
    if any("chưa có gói tiếng Việt" in g for g in ghi_chu):
        ra.append("Tesseract chưa có gói tiếng Việt (vie) nên chữ có dấu trong cột Chữ trên hình đọc sai.")
    return ra


def nhac_bien_ai():
    # chỉ liệt kê các biến của skill này, không liệt kê biến AI_* lạ có sẵn trên máy người dùng
    cua_skill = ("AI_API_KEY", "AI_API_URL", "AI_KIEU", "AI_MODEL", "AI_GIA_VAO_USD_1M", "AI_GIA_RA_USD_1M", "AI_EXTRA_JSON", "ANTHROPIC_API_KEY")
    co = [k for k in cua_skill if os.environ.get(k)]
    if co:
        ds = "đang có trong cửa sổ này: " + ", ".join(co)
    else:
        ds = "hiện chưa có biến AI_* nào, cũng chưa có ANTHROPIC_API_KEY"
    return ("Nhớ: các biến AI_* (địa chỉ, model, giá, khoá) phải được đặt trong CÙNG cửa sổ lệnh với lệnh này; %s (chỉ in tên biến, không in giá trị)." % ds)


def lenh_chay_lai(a):
    p = [lenh_dau(), "chay"] + [nhay(x) for x in a.nguon] + ["--ra", nhay(Path(a.ra).resolve())]
    mo = {"toi_da": "--toi-da", "anh_moi_canh": "--anh-moi-canh", "tran_usd": "--tran-usd", "max_tokens": "--max-tokens", "het_gio": "--het-gio",
          "thu_lai": "--thu-lai", "cho_dau": "--cho-dau", "cho_toi_da": "--cho-toi-da", "tran_cho": "--tran-cho", "han_do": "--han-do"}
    for k, c in mo.items():
        p += [c, "%g" % getattr(a, k)]
    if a.mo_hinh:
        p += ["--mo-hinh", nhay(a.mo_hinh)]
    if a.gia_vao is not None:
        p += ["--gia-vao", "%g" % a.gia_vao]
    if a.gia_ra is not None:
        p += ["--gia-ra", "%g" % a.gia_ra]
    if a.khong_ocr:
        p.append("--khong-ocr")
    return " ".join(p)


def cmd_chay(a, chi_uoc_tinh):
    ra = Path(a.ra).resolve()
    ra.mkdir(parents=True, exist_ok=True)
    with KhoaThuMuc(ra):
        return _chay_trong_khoa(a, ra, chi_uoc_tinh)


def _chay_trong_khoa(a, ra, chi_uoc_tinh):
    ds = thu_thap_video(a.nguon)
    a.nguon = [str(v) for v in ds]
    cfg = doc_cau_hinh(a, can_khoa=not chi_uoc_tinh)
    if cfg.gia_vao == 0 and cfg.gia_ra == 0:
        print("Giá khai bằng 0 (model chạy tại máy): không tốn tiền, trần chi phí không dùng tới.")
    sys.path.insert(0, str(QUA))
    import doc_khung as L  # doc_khung.py, chỉ dùng hàm đọc và thu nhỏ ảnh
    ten_tm = dat_ten_thu_muc(ds)
    print("Đo %d video (miễn phí, chạy tại máy)..." % len(ds), flush=True)
    cac, loi_do, ghi_chu = [], [], []
    for v, t in zip(ds, ten_tm):
        t0 = time.monotonic()
        do, kieu, loi, gc = do_video(v, ra / t, a)
        if do is None:
            loi_do.append((v.name, loi))
            print("  [LỖI ĐO] %s: %s" % (v.name, loi), flush=True)
            continue
        ghi_chu += [g for g in gc if g not in ghi_chu]
        cac.append((t, ra / t, do, v))
        print("  %s: %d cảnh, %s (%.1fs)" % (v.name, len(do.get("canh", [])), "đã đo sẵn từ lần trước, dùng lại" if kieu == "da_co" else "đo xong", time.monotonic() - t0), flush=True)
    for g in ghi_chu:
        print("  Ghi chú máy đo: " + g)
    so = So(ra / "tien-do-ai.jsonl")
    if so.dong_hong:
        print("CHÚ Ý: sổ tiến độ có %d dòng hỏng (thường do bị tắt giữa chừng khi đang ghi); bỏ qua các dòng đó." % so.dong_hong)
    viec = lap_viec(cac, cfg.model, a.anh_moi_canh)
    can_lam = [c for c in viec if c.khoa and c.khoa not in so.xong]
    sans = [c for c in viec if c.khoa and c.khoa in so.xong]
    thieu_khung = [c for c in viec if not c.khoa]
    max_tok = tran_token_that(cfg, a.max_tokens)
    tv_uoc = {}
    for c in can_lam:
        tv_uoc[c.khoa] = uoc_tinh_canh(L, c, a.anh_moi_canh)
    tong_v = sum(tv_uoc.values())
    tong_r = TOKEN_RA_KY_VONG * len(can_lam)
    usd_kv = cfg.usd(tong_v, tong_r)
    usd_max = sum(cfg.usd(v * HE_SO_VAO_BAN_DAU, max_tok) for v in tv_uoc.values())
    print("\nƯỚC TÍNH CHI PHÍ (chỉ để tham khảo, sai số vài chục phần trăm):")
    print("  %d video đã đo, %d cảnh; đã có mô tả trong sổ %d cảnh (không gọi lại, không tốn tiền); cần gọi AI %d cảnh" % (len(cac), len(viec), len(sans), len(can_lam)))
    print("  địa chỉ API: %s (kiểu %s); model: %s; giá để tính tiền: %g và %g USD cho 1 triệu token (vào, ra)" % (cfg.url, cfg.kieu, cfg.model, cfg.gia_vao, cfg.gia_ra))
    if cfg.tu_mac_dinh:
        print("  Đang dùng mặc định API Claude vì chưa khai AI_API_URL. Muốn dùng API hoặc model khác thì đặt các biến AI_* TRƯỚC khi chạy lệnh này.")
    if cfg.model_mac_dinh and cfg.tu_mac_dinh:
        print("  Model cũng là mặc định vì chưa khai AI_MODEL (hoặc --mo-hinh).")
    if cfg.gia_mac_dinh:
        print("  Giá là giá mặc định, chỉ để ước tính: hãy đối chiếu bảng giá hiện hành rồi chỉnh bằng --gia-vao, --gia-ra.")
    print("  khoảng %d token vào, %d token ra; ƯỚC TÍNH: khoảng %.4f USD (model %s)" % (tong_v, tong_r, usd_kv, cfg.model))
    print("  trường hợp xấu nhất (mỗi lượt dùng hết %d token ra): %.4f USD" % (max_tok, usd_max))
    print("  đã tiêu trước đó trong thư mục này: %.4f USD; trần: %g USD. Máy kiểm trần TRƯỚC mỗi lượt gọi, theo trường hợp xấu nhất của lượt đó, "
          "nên sẽ dừng trước khi vượt (không đợi gọi xong mới biết)." % (so.chi_usd, a.tran_usd))
    if thieu_khung:
        print("  CHÚ Ý: %d cảnh không có khung hình để gửi AI (video quá ngắn?): bỏ qua, sẽ ghi 'chưa có mô tả AI' trong kịch bản." % len(thieu_khung))
    for ten, loi in loi_do:
        print("  [LỖI ĐO] %s: %s" % (ten, loi))
    if usd_max + so.chi_usd > a.tran_usd and can_lam and not chi_uoc_tinh:
        print("  Ước tính xấu nhất vượt trần: máy sẽ làm được tới đâu thì dừng ở đó, phần còn lại làm sau khi bạn nâng trần.")
    if chi_uoc_tinh:
        print("(Mới in ước tính, chưa gọi API.)")
        for d in dong_thieu_tuy_chon(ghi_chu, a.khong_ocr):
            print("Chú ý: " + d)
        print("\nBước tiếp (chỉ sau khi người dùng đã xem ước tính và đồng ý, thêm --yes vào cuối): " + lenh_chay_lai(a))
        print(nhac_bien_ai())
        return 1 if loi_do and not cac else 0
    luu_tuy_chon(ra, a)
    dung = None
    may = May(a, cfg, so, L)
    if can_lam:
        if not a.yes:
            tl = None
            try:
                if sys.stdin is not None and sys.stdin.isatty():      # Windows: thiết bị NUL cũng báo là bàn phím, nên còn bắt EOFError
                    tl = input("Gọi API với chi phí ước tính trên? [y/N] ")
            except EOFError:
                tl = None
            if tl is None:
                sys.exit("Chưa có người xác nhận chi phí (không có bàn phím). Chưa gọi API. Đưa ước tính trên cho người dùng; "
                         "họ đồng ý thì gõ lại đúng lệnh cũ kèm --yes.")
            if tl.strip().lower() not in ("y", "yes", "có", "co"):
                sys.exit("Đã huỷ, chưa gọi API.")
        print("\nGọi AI mô tả %d cảnh..." % len(can_lam), flush=True)
        try:
            for i, c in enumerate(can_lam, 1):
                if c.khoa in so.xong:      # cảnh giống hệt một cảnh vừa làm xong: dùng lại, không gọi lại
                    continue
                ly_do = may.lam_canh(c, tv_uoc[c.khoa], len(can_lam) - i + 1)
                if ly_do:
                    may.hong.append((c.video, c.c["stt"], ly_do))
                    print("  [LỖI] %s cảnh %d: %s" % (c.video, c.c["stt"], ly_do), flush=True)
                else:
                    print("  %s cảnh %d (%d/%d): %s   [đã tiêu %.4f USD]" % (c.video, c.c["stt"], i, len(can_lam),
                          str(so.xong[c.khoa].get("mo_ta", ""))[:70], so.chi_usd), flush=True)
        except DungChay as e:
            dung = e
            print("\n" + e.ly_do)
        except KeyboardInterrupt:
            dung = DungChay("bị ngắt bằng Ctrl-C; kết quả đã làm vẫn lưu, gõ lại đúng lệnh cũ để làm tiếp.", ma=130)
            print("\n" + dung.ly_do)
    gop_vao_ket_qua(cac, so, viec)
    return tom_tat(a, ra, cfg, so, may, viec, sans, thieu_khung, can_lam, dung, loi_do, cac)


def tom_tat(a, ra, cfg, so, may, viec, sans, thieu_khung, can_lam, dung, loi_do, cac):
    xong_tong = sum(1 for c in viec if c.khoa and c.khoa in so.xong)
    chua = len(viec) - xong_tong - len(thieu_khung)
    hong_ten = {(v, s) for v, s, _ in may.hong}
    if dung is not None:
        trang_thai = dung.ly_do if dung.ly_do.startswith("DỪNG") else "DỪNG: " + dung.ly_do
    elif chua or may.hong or loi_do:
        trang_thai = "CHƯA XONG: còn %d cảnh chưa mô tả (xem dòng [LỖI] ở trên); gõ lại đúng lệnh cũ để làm tiếp phần chưa xong" % chua
    else:
        trang_thai = "XONG"
    tt = {"video_do_xong": len(cac), "video_loi_do": len(loi_do), "canh_tong": len(viec), "canh_co_mo_ta_ai": xong_tong,
          "canh_mo_ta_moi_lan_nay": may.canh_xong_lan_nay, "canh_dung_lai_tu_so": len(sans), "canh_chua_mo_ta": chua, "canh_loi": len(may.hong),
          "canh_khong_co_khung": len(thieu_khung), "luot_goi_api": may.so_goi, "luot_loi_tam": may.so_goi_loi,
          "cho_tong_giay": round(may.cho_tong, 1), "token_vao_lan_nay": may.lan_nay_tv, "token_ra_lan_nay": may.lan_nay_tr,
          "usd_lan_nay": round(may.lan_nay_usd, 6), "usd_cong_don": round(so.chi_usd, 6), "tran_usd": a.tran_usd,
          "model": cfg.model, "trang_thai": trang_thai, "ma_thoat": 0}
    ma = 0
    if dung is not None:
        ma = dung.ma
    elif chua or loi_do:
        ma = 3
    tt["ma_thoat"] = ma
    ghi_nguyen_tu(ra / "tom-tat.json", json.dumps(tt, ensure_ascii=False, indent=1))
    print("\n===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    print("Video: %d đã đo%s" % (tt["video_do_xong"], (", %d lỗi khi đo" % tt["video_loi_do"]) if loi_do else ""))
    print("Cảnh: %d tổng; có mô tả AI %d (lần này mô tả mới %d, dùng lại từ sổ %d); chưa có %d (trong đó lỗi %d); không có khung hình để gửi %d"
          % (tt["canh_tong"], xong_tong, may.canh_xong_lan_nay, len(sans), chua, len(may.hong), len(thieu_khung)))
    print("Chi phí thật lần này: %.4f USD (%d token vào, %d token ra); cộng dồn trong thư mục này: %.4f USD; trần %g USD"
          % (may.lan_nay_usd, may.lan_nay_tv, may.lan_nay_tr, so.chi_usd, a.tran_usd))
    print("Lượt gọi API: %d (lỗi tạm %d, chờ tổng %.1f giây); model %s" % (may.so_goi, may.so_goi_loi, may.cho_tong, cfg.model))
    ngan = sum(1 for c in viec if c.ghi_chu)
    if ngan:
        print("Cảnh ngắn, ảnh mẫu có thể lẫn cảnh bên: %d (đã tránh khung sát điểm cắt, xem trường ghi_chu_anh trong do.json)" % ngan)
    gc_do = []
    for _, _, d, _ in cac:
        gc_do += [g for g in d.get("ghi_chu", []) if g not in gc_do]
    for d in dong_thieu_tuy_chon(gc_do, a.khong_ocr):
        print("Chú ý: " + d)
    print("Trạng thái: " + trang_thai)
    print("===== HẾT KHỐI =====")
    print("\nLệnh chạy lại (đủ mọi tuỳ chọn của lần này): " + lenh_chay_lai(a))
    print(nhac_bien_ai())
    print("Bước tiếp, xuất kịch bản: %s kich-ban --ra %s" % (lenh_dau(), nhay(ra)))
    return ma


# ---------------------------------------------------------------- kịch bản

def doc_srt(duong):
    """Trả (list [(từ, đến, chữ)], số khối hỏng). Chịu BOM, CRLF, dấu chấm thay dấu phẩy."""
    van = duong.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    ra, hong = [], 0
    for kh in re.split(r"\n\s*\n", van.strip()):
        dong = [d for d in kh.split("\n") if d.strip() != ""]
        if not dong:
            continue
        i = 0
        if re.fullmatch(r"\d+", dong[0].strip()):
            i = 1
        m = re.match(r"\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})", dong[i]) if i < len(dong) else None
        if not m:
            hong += 1
            continue
        g = [int(x) for x in m.groups()]
        t0 = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / (10 ** len(m.group(4)))
        t1 = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / (10 ** len(m.group(8)))
        chu = " ".join(d.strip() for d in dong[i + 1:])
        if chu and t1 > t0:
            ra.append((t0, t1, chu))
        else:
            hong += 1
    return ra, hong


def chong(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


CO_CANH = {"toan": "toàn cảnh", "trung": "trung cảnh", "can": "cận cảnh", "cuc-can": "cực cận", "khac": "khác"}


def dung_dong_kich_ban(do, loi):
    canh = do.get("canh", [])
    chu = do.get("chu_tren_hinh", []) or []
    gan_loi = {c["stt"]: [] for c in canh}
    for (t0, t1, ch) in loi or []:
        tot, ct = 0.0, None
        for c in canh:
            o = chong(t0, t1, c["tu"], c["den"])
            if o > tot:
                tot, ct = o, c["stt"]
        if ct is not None:
            gan_loi[ct].append(ch)
    dong = []
    for c in canh:
        ai = c.get("mo_ta_ai") or {}
        chu_c = [o["chu"] for o in chu if chong(o["tu"], o["den"], c["tu"], c["den"]) >= 0.5]
        mat = c.get("co_mat_nhin_thang")
        dong.append({
            "canh": c["stt"], "tu": c["tu"], "den": c["den"], "dai": c["dai"],
            "co_canh": CO_CANH.get(str(ai.get("co_canh", "")).lower(), str(ai.get("co_canh", ""))), "cu_may": c.get("cu_may", ""),
            "mat_nhin_thang": "" if mat is None else ("có" if mat else "không"),
            "mo_ta": ai.get("mo_ta", ""), "doi_tuong": ", ".join(ai.get("doi_tuong", []) or []),
            "co_nguoi": "" if "co_nguoi" not in ai else ("có" if ai["co_nguoi"] else "không"),
            "chu_tren_hinh": " / ".join(chu_c), "loi": " ".join(gan_loi[c["stt"]]),
            "ghi_chu_anh": c.get("ghi_chu_anh", ""), "thieu": "" if ai.get("mo_ta") else "chưa có mô tả AI"})
    return dong


COT_CSV = [("video", "Video"), ("canh", "Cảnh"), ("tu", "Từ (giây)"), ("den", "Đến (giây)"), ("dai", "Dài (giây)"), ("co_canh", "Cỡ cảnh"),
           ("cu_may", "Cú máy"), ("mat_nhin_thang", "Mặt nhìn thẳng"), ("mo_ta", "Hình (mô tả AI)"), ("doi_tuong", "Đối tượng"),
           ("co_nguoi", "Có người (AI)"), ("chu_tren_hinh", "Chữ trên hình"), ("loi", "Lời"), ("ghi_chu", "Ghi chú")]


def ghi_chu_dong(d):
    g = []
    if d["thieu"]:
        g.append(d["thieu"])
    if d["cu_may"] == "quá ngắn để đo":
        g.append("cảnh quá ngắn để đo cú máy")
    if d.get("ghi_chu_anh"):
        g.append(d["ghi_chu_anh"])
    return "; ".join(g)


def viet_md(ten, do, dong, loi_tt):
    n = do.get("nhip", {})
    L = ["# Kịch bản: %s" % ten, "",
         "Video %s, %.1f giây, %d cảnh, %s điểm cắt (%s cắt mỗi phút), cảnh trung bình %s giây." % (do.get("khung_hinh", "?"), do.get("thoi_luong", 0), len(dong),
                                                                                                    n.get("so_diem_cat", "?"), n.get("cat_moi_phut", "?"), n.get("dai_canh_trung_binh", "?")),
         "Nguồn: bảng cảnh do máy đo; phần Hình do AI mô tả (có thể sai, đối chiếu với ảnh lưới bang-NN.jpg); chữ trên hình do OCR (có thể sai)." + {"co": " Lời lấy từ tệp .srt.", "thieu": " Không có tệp lời (.srt) cho video này nên mục Lời để trống.",
                                                                                                                                                                         "khong_dung": " Không dùng --loi nên không có mục Lời."}[loi_tt], ""]
    for d in dong:
        L.append("## Cảnh %d (%s đến %s, dài %.1f giây)" % (d["canh"], giay_hhmmss(d["tu"]), giay_hhmmss(d["den"]), d["dai"]))
        L.append("- Hình: " + (d["mo_ta"] or "(chưa có mô tả AI)"))
        if d["co_canh"]:
            L.append("- Cỡ cảnh: " + d["co_canh"])
        L.append("- Máy quay: " + d["cu_may"])
        if d["mat_nhin_thang"]:
            L.append("- Có mặt người nhìn thẳng (máy đo): " + d["mat_nhin_thang"])
        if d["doi_tuong"]:
            L.append("- Đối tượng: " + d["doi_tuong"])
        L.append("- Chữ trên hình: " + (d["chu_tren_hinh"] or "(không có)"))
        if loi_tt == "co":
            L.append("- Lời: " + (d["loi"] or "(không có)"))
        elif loi_tt == "thieu":
            L.append("- Lời: (không có tệp lời)")
        if d["ghi_chu"]:
            L.append("- Ghi chú: " + d["ghi_chu"])
        L.append("")
    thieu = [str(d["canh"]) for d in dong if d["thieu"]]
    if thieu:
        L += ["## Việc cần làm tiếp", "- Cảnh chưa có mô tả AI: " + ", ".join(thieu) + ". Chạy lại lệnh `chay` để mô tả nốt.", ""]
    return "\n".join(L)


def viet_txt(ten, dong, loi_tt):
    L = ["KỊCH BẢN: %s" % ten, "=" * 60]
    for d in dong:
        L.append("")
        L.append("CẢNH %d   %s - %s   (%.1f giây)" % (d["canh"], giay_hhmmss(d["tu"]), giay_hhmmss(d["den"]), d["dai"]))
        L.append("  Hình    : " + (d["mo_ta"] or "(chưa có mô tả AI)"))
        L.append("  Máy quay: " + d["cu_may"] + ((", cỡ cảnh " + d["co_canh"]) if d["co_canh"] else ""))
        L.append("  Chữ     : " + (d["chu_tren_hinh"] or "(không có)"))
        if loi_tt == "co":
            L.append("  Lời     : " + (d["loi"] or "(không có)"))
        elif loi_tt == "thieu":
            L.append("  Lời     : (không có tệp lời)")
        if d["ghi_chu"]:
            L.append("  Ghi chú : " + d["ghi_chu"])
    return "\n".join(L) + "\n"


def tim_do_json(nguon, ra):
    """Trả list [(tên, đường dẫn do.json)]."""
    ra_ = []

    def xet(p):
        p = Path(p)
        if p.is_file() and p.name == "do.json":
            ra_.append((p.parent.name if p.parent.name else "video", p))
            return True
        if p.is_dir() and (p / "do.json").is_file():
            ra_.append((p.name, p / "do.json"))
            return True
        return False

    if nguon:
        for n in nguon:
            p = Path(n)
            if xet(p):
                continue
            if p.is_dir():
                con = sorted(x for x in p.iterdir() if x.is_dir() and (x / "do.json").is_file())
                if not con:
                    sys.exit("Không thấy do.json trong %s. Chạy lệnh `chay` hoặc doc_khung.py trước." % p)
                ra_ += [(x.name, x / "do.json") for x in con]
            else:
                sys.exit("Không thấy %s." % p)
    else:
        p = Path(ra)
        con = sorted(x for x in p.iterdir() if x.is_dir() and (x / "do.json").is_file()) if p.is_dir() else []
        if not con:
            sys.exit("Không thấy video đã đo nào trong %s. Chạy lệnh `chay` trước, hoặc đưa thư mục/do.json vào lệnh." % p)
        ra_ += [(x.name, x / "do.json") for x in con]
    return ra_


def cmd_kich_ban(a):
    ra = Path(a.ra).resolve()
    ra.mkdir(parents=True, exist_ok=True)
    dd = [x.strip().lower() for x in a.dinh_dang.split(",") if x.strip()]
    sai = [x for x in dd if x not in ("md", "csv", "txt")]
    if sai or not dd:
        sys.exit("--dinh-dang chỉ nhận md, csv, txt (cách nhau bằng dấu phẩy). Không hiểu: %s" % (", ".join(sai) or "(trống)"))
    muc = tim_do_json(a.nguon, ra)
    loi_dir = Path(a.loi) if a.loi else None
    if loi_dir and not loi_dir.exists():
        sys.exit("Không thấy --loi: %s" % loi_dir)
    ra_kb = ra / "kich-ban"
    ra_kb.mkdir(exist_ok=True)
    tat_ca, ra_tep, ghi_chu = [], [], []
    thieu_tong = canh_co_loi = canh_ngan = 0
    video_thieu_loi, gc_do, khong_ocr = [], [], False
    for ten, dj in muc:
        try:
            do = json.loads(dj.read_text(encoding="utf-8-sig"))
        except (ValueError, OSError) as e:
            sys.exit("Không đọc được %s: %s" % (dj, e))
        loi, hong = None, 0
        loi_tt = "khong_dung"
        gc_do += [g for g in do.get("ghi_chu", []) if g not in gc_do]
        try:
            khong_ocr = khong_ocr or bool(json.loads((dj.parent / "nguon-do.json").read_text(encoding="utf-8")).get("khong_ocr"))
        except (ValueError, OSError):
            pass
        if loi_dir:
            if loi_dir.is_file():
                tep = loi_dir
                if len(muc) > 1:
                    sys.exit("--loi là một tệp mà có %d video: đưa một THƯ MỤC chứa <tên video>.srt cho từng video." % len(muc))
            else:
                tep = next((loi_dir / (n + ".srt") for n in (ten, Path(do.get("video", "")).stem) if n and (loi_dir / (n + ".srt")).is_file()), None)
            loi_tt = "co" if tep else "thieu"
            if tep:
                loi, hong = doc_srt(tep)
                if hong:
                    ghi_chu.append("%s: bỏ qua %d khối trong tệp lời %s (không đúng dạng SRT)" % (ten, hong, tep.name))
            else:
                ghi_chu.append("%s: không thấy tệp lời %s.srt trong %s; kịch bản này không có mục Lời" % (ten, ten, loi_dir))
                video_thieu_loi.append(do.get("video", ten))
        dong = dung_dong_kich_ban(do, loi)
        for d in dong:
            d["video"] = do.get("video", ten)
            d["ghi_chu"] = ghi_chu_dong(d)
            if loi_tt == "thieu":
                d["ghi_chu"] = (d["ghi_chu"] + "; " if d["ghi_chu"] else "") + "không có tệp lời"
        canh_co_loi += sum(1 for d in dong if d["loi"])
        canh_ngan += sum(1 for d in dong if d["ghi_chu_anh"])
        thieu_tong += sum(1 for d in dong if d["thieu"])
        base = ten_an_toan(ten)
        if "md" in dd:
            ghi_nguyen_tu(ra_kb / (base + ".md"), viet_md(do.get("video", ten), do, dong, loi_tt))
            ra_tep.append(base + ".md")
        if "txt" in dd:
            ghi_nguyen_tu(ra_kb / (base + ".txt"), viet_txt(do.get("video", ten), dong, loi_tt))
            ra_tep.append(base + ".txt")
        if "csv" in dd:
            with open(ra_kb / (base + ".csv"), "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow([t for _, t in COT_CSV])
                for d in dong:
                    w.writerow([d.get(k, "") for k, _ in COT_CSV])
            ra_tep.append(base + ".csv")
        tat_ca += dong
    if "csv" in dd and len(muc) > 1:
        with open(ra_kb / "tat-ca.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow([t for _, t in COT_CSV])
            for d in tat_ca:
                w.writerow([d.get(k, "") for k, _ in COT_CSV])
        ra_tep.append("tat-ca.csv")
    ghi_nguyen_tu(ra / "kich-ban.json", json.dumps({"video": len(muc), "canh": len(tat_ca), "canh_thieu_mo_ta": thieu_tong, "dung_loi": loi_dir is not None,
                                                  "canh_co_loi": canh_co_loi, "video_thieu_loi": video_thieu_loi, "canh_ngan": canh_ngan, "tep": ra_tep}, ensure_ascii=False, indent=1))
    print("===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    print("Kịch bản: %d video, %d cảnh; cảnh chưa có mô tả AI: %d" % (len(muc), len(tat_ca), thieu_tong))
    if loi_dir is not None:
        print("Cảnh có lời: %d/%d%s" % (canh_co_loi, len(tat_ca), ("; video thiếu tệp lời: " + ", ".join(video_thieu_loi)) if video_thieu_loi else ""))
    else:
        print("Chưa ghép lời (không có --loi): kịch bản không có mục Lời.")
    if canh_ngan:
        print("Cảnh ngắn, ảnh mẫu có thể lẫn cảnh bên: %d (đã ghi trong cột Ghi chú)" % canh_ngan)
    print("Tệp: %s (lần xuất sau ghi đè tệp của lần trước trong cùng thư mục)" % ", ".join(ra_tep))
    print("Thư mục: %s" % ra_kb)
    for g in ghi_chu:
        print("Chú ý: " + g)
    for d in dong_thieu_tuy_chon(gc_do, khong_ocr):
        print("Chú ý: " + d)
    print("===== HẾT KHỐI =====")
    if thieu_tong:
        print("Còn cảnh chưa có mô tả AI. Chạy lệnh `chay` (có trần chi phí) để mô tả nốt, rồi xuất lại kịch bản.")
    print("Bước tiếp, kiểm lại: %s kiem-tra --ra %s" % (lenh_dau(), nhay(ra)))
    return 0


# ---------------------------------------------------------------- kiểm

def cmd_kiem_tra(a):
    ra = Path(a.ra).resolve()
    if not ra.is_dir():
        sys.exit("Không thấy thư mục kết quả: %s" % ra)
    loi, chu_y = [], []
    muc = [(x.name, x / "do.json") for x in sorted(ra.iterdir()) if x.is_dir() and (x / "do.json").is_file()]
    if not muc:
        loi.append("không có video đã đo nào (không thấy thư mục con có do.json)")
    so = So(ra / "tien-do-ai.jsonl")
    tong_canh = co_ai = tong_ngan = 0
    for ten, dj in muc:
        try:
            do = json.loads(dj.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            loi.append("%s: do.json không đọc được" % ten)
            continue
        cs = do.get("canh", [])
        tong_canh += len(cs)
        tong_ngan += sum(1 for c in cs if c.get("ghi_chu_anh"))
        for c in cs:
            if (c.get("mo_ta_ai") or {}).get("mo_ta"):
                co_ai += 1
        if [c["stt"] for c in cs] != list(range(1, len(cs) + 1)):
            loi.append("%s: số thứ tự cảnh không liền nhau" % ten)
        for c in cs:
            if c["den"] < c["tu"]:
                loi.append("%s cảnh %d: thời gian ngược" % (ten, c["stt"]))
    try:
        tt = json.loads((ra / "tom-tat.json").read_text(encoding="utf-8")) if (ra / "tom-tat.json").exists() else None
    except ValueError:
        tt = None
    tran = a.tran_usd if a.tran_usd is not None else (tt or {}).get("tran_usd")
    if tran is not None and so.chi_usd > tran + 1e-9:
        loi.append("tổng tiền trong sổ %.4f USD VƯỢT trần %g USD" % (so.chi_usd, tran))
    if tran is None:
        chu_y.append("chưa có tom-tat.json (chưa chạy lệnh chay) nên chưa biết trần để so; thêm --tran-usd để kiểm")
    if so.dong_hong:
        chu_y.append("sổ tiến độ có %d dòng hỏng" % so.dong_hong)
    kb = ra / "kich-ban.json"
    dong_loi = []
    if kb.exists():
        try:
            k = json.loads(kb.read_text(encoding="utf-8"))
            if k.get("dung_loi"):
                dong_loi.append("Cảnh có lời: %d/%d" % (k.get("canh_co_loi", 0), k.get("canh", 0)))
                if k.get("video_thieu_loi"):
                    dong_loi.append("Video thiếu tệp lời (chỉ nêu, không tính là lỗi): " + ", ".join(k["video_thieu_loi"]))
            else:
                dong_loi.append("Chưa ghép lời: kịch bản xuất không có --loi.")
            for t in k.get("tep", []):
                if not (ra / "kich-ban" / t).exists():
                    loi.append("thiếu tệp kịch bản %s" % t)
            for t in k.get("tep", []):
                if t.endswith(".csv") and t != "tat-ca.csv":
                    with open(ra / "kich-ban" / t, encoding="utf-8-sig", newline="") as f:
                        n = max(0, len(list(csv.reader(f))) - 1)
                    ten = t[:-4]
                    dj = ra / ten / "do.json"
                    if dj.exists() and n != len(json.loads(dj.read_text(encoding="utf-8")).get("canh", [])):
                        loi.append("%s: số dòng (%d) khác số cảnh của video" % (t, n))
            if k.get("canh") != tong_canh:
                chu_y.append("kịch bản xuất lúc trước có %s cảnh, hiện có %d cảnh: xuất lại kịch bản" % (k.get("canh"), tong_canh))
        except (ValueError, OSError, KeyError) as e:
            loi.append("kich-ban.json không đọc được: %s" % e)
    else:
        chu_y.append("chưa xuất kịch bản (chưa có kich-ban.json)")
    if tong_canh and co_ai < tong_canh:
        chu_y.append("%d trong %d cảnh chưa có mô tả AI" % (tong_canh - co_ai, tong_canh))
    print("===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    print("Video đã đo: %d; cảnh: %d; có mô tả AI: %d" % (len(muc), tong_canh, co_ai))
    print("Tiền đã tiêu trong sổ: %.4f USD%s" % (so.chi_usd, (" (trần %g USD)" % tran) if tran is not None else ""))
    for x in dong_loi:
        print(x)
    if tong_ngan:
        print("Cảnh ngắn, ảnh mẫu có thể lẫn cảnh bên: %d" % tong_ngan)
    for x in chu_y:
        print("Chú ý: " + x)
    for x in loi:
        print("LỖI: " + x)
    print("KIỂM: " + ("KHÔNG ĐẠT" if loi else "ĐẠT"))
    print("===== HẾT KHỐI =====")
    return 1 if loi else 0


# ---------------------------------------------------------------- dòng lệnh

def dung_parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    S = argparse.SUPPRESS

    def chung(p, nguon_bat_buoc=False):
        p.add_argument("nguon", nargs="*", default=None, help="video, thư mục chứa video, hoặc tệp .txt liệt kê video (mỗi dòng một đường dẫn)")
        p.add_argument("--ra", default=S, help="thư mục kết quả (mặc định doc-khung-ket-qua-ai)")
        p.add_argument("--toi-da", type=float, default=S, help="chỉ đọc tối đa bấy nhiêu giây đầu của MỖI video (mặc định 900)")
        p.add_argument("--khong-ocr", action="store_true", default=S)
        p.add_argument("--anh-moi-canh", type=int, default=S, help="số ảnh gửi AI cho mỗi cảnh (mặc định 2)")
        p.add_argument("--mo-hinh", default=S)
        p.add_argument("--tran-usd", type=float, default=S, help="trần chi phí USD, cộng dồn mọi lần chạy trong cùng thư mục --ra (mặc định 1.0)")
        p.add_argument("--gia-vao", type=float, default=S)
        p.add_argument("--gia-ra", type=float, default=S)
        p.add_argument("--max-tokens", type=int, default=S, help="trần token ra cho mỗi lượt (mặc định 300); trần chi phí tính theo số này")
        p.add_argument("--han-do", type=float, default=S, help="hạn cứng (giây) để đo một video (mặc định 1800)")
        p.add_argument("--nhu-lan-truoc", action="store_true", default=S, help="dùng lại tuỳ chọn lần chạy trước trong --ra (tuỳ chọn gõ thêm thì thắng)")

    u = sp.add_parser("uoc-tinh", help="đo và in ước tính chi phí, không gọi API")
    chung(u)
    c = sp.add_parser("chay", help="đo và nhờ AI mô tả từng cảnh, có trần chi phí")
    chung(c)
    c.add_argument("--yes", action="store_true", default=False, help="đã xem ước tính chi phí và đồng ý, không hỏi lại")
    c.add_argument("--het-gio", type=float, default=S, help="hạn chờ mỗi lượt gọi API, giây (mặc định 120)")
    c.add_argument("--thu-lai", type=int, default=S, help="số lần thử lại khi lỗi tạm (429, 5xx, mất mạng); mặc định 3")
    c.add_argument("--thu-lai-dinh-dang", type=int, default=S, help="số lần hỏi lại khi model trả sai dạng (mặc định 1)")
    c.add_argument("--cho-dau", type=float, default=S, help="giây chờ trước lần thử lại đầu, gấp đôi mỗi lần (mặc định 2)")
    c.add_argument("--cho-toi-da", type=float, default=S, help="giây chờ tối đa mỗi lần thử lại (mặc định 60)")
    c.add_argument("--tran-cho", type=float, default=S, help="trần TỔNG giây chờ cả lần chạy (mặc định 600); hết thì dừng, kết quả giữ nguyên")
    k = sp.add_parser("kich-ban", help="xuất bảng cảnh thành kịch bản .md .csv .txt")
    k.add_argument("nguon", nargs="*", default=None, help="thư mục kết quả của một video, tệp do.json; bỏ trống thì lấy mọi video trong --ra")
    k.add_argument("--ra", default=S)
    k.add_argument("--loi", default=S, help="tệp .srt (một video) hoặc thư mục chứa <tên video>.srt (nhiều video) để ghép lời vào kịch bản")
    k.add_argument("--dinh-dang", default=S, help="md,csv,txt (mặc định cả ba)")
    t = sp.add_parser("kiem-tra", help="kiểm lại thư mục kết quả")
    t.add_argument("--ra", default=S)
    t.add_argument("--tran-usd", type=float, default=S)
    return ap


def nap_tuy_chon(cli):
    d = dict(MAC_DINH)
    ra = Path(cli.get("ra", MAC_DINH["ra"]))
    if cli.get("nhu_lan_truoc"):
        tep = ra / "tuy-chon.json"
        if not tep.exists():
            sys.exit("--nhu-lan-truoc: chưa có %s (chưa chạy lệnh `chay` lần nào trong thư mục này)." % tep)
        try:
            cu = json.loads(tep.read_text(encoding="utf-8"))
        except ValueError:
            sys.exit("%s hỏng; xoá tệp đó và gõ đủ tuỳ chọn." % tep)
        d.update({k: v for k, v in cu.items() if k in MAC_DINH or k == "nguon"})
    d.update({k: v for k, v in cli.items() if k != "nguon" or v})
    return d


def main():
    ap = dung_parser()
    ns = ap.parse_args()
    cli = vars(ns)
    cmd = cli.pop("cmd")
    d = nap_tuy_chon(cli)
    d.setdefault("yes", False)
    d.setdefault("nguon", [])
    a = argparse.Namespace(**d)
    if cmd in ("uoc-tinh", "chay"):
        if not a.nguon:
            sys.exit("Thiếu video: đưa một tệp video, một thư mục chứa video, hoặc tệp .txt liệt kê video.")
        if a.tran_usd <= 0:
            sys.exit("--tran-usd phải lớn hơn 0.")
        if a.anh_moi_canh < 1:
            sys.exit("--anh-moi-canh phải từ 1 trở lên.")
        if a.max_tokens < 1:
            sys.exit("--max-tokens phải từ 1 trở lên.")
        for k in ("thu_lai", "thu_lai_dinh_dang", "cho_dau", "cho_toi_da", "tran_cho"):
            if getattr(a, k) < 0:
                sys.exit("Các tham số --thu-lai, --thu-lai-dinh-dang, --cho-dau, --cho-toi-da, --tran-cho không được âm.")
        if a.het_gio <= 0 or a.han_do <= 0 or a.toi_da <= 0:
            sys.exit("--het-gio, --han-do, --toi-da phải lớn hơn 0.")
        sys.exit(cmd_chay(a, cmd == "uoc-tinh"))
    if cmd == "kich-ban":
        sys.exit(cmd_kich_ban(a))
    a.tran_usd = cli.get("tran_usd")      # chỉ so với trần khi người dùng gõ --tran-usd (hoặc lấy từ tom-tat.json)
    sys.exit(cmd_kiem_tra(a))


if __name__ == "__main__":
    main()
