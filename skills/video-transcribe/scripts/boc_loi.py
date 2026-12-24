#!/usr/bin/env python3
"""Bóc lời nói trong video/âm thanh thành chữ có mốc giây, bắt "ảo giác" (câu model bịa trên nền nhạc hoặc chỗ im lặng).

Chạy được trên Mac và Windows. Cần: Python 3.10+, ffmpeg + ffprobe trong PATH, và MỘT trong hai bộ nhận giọng:
  - Mac chip Apple (M1 trở lên): pip install mlx-whisper   (lệnh `mlx_whisper`)
  - Windows, Linux, Mac Intel:    pip install faster-whisper
Link YouTube cần thêm: pip install yt-dlp

    python3 boc_loi.py <thư mục | file video/âm thanh> [--ra boc-loi-ket-qua] [--ngon-ngu vi] [--goi-y "tên riêng, từ khó"]
    python3 boc_loi.py --url <link YouTube của bạn> [--ra ...]

Ra thư mục --ra, mỗi clip: <tên>.srt, <tên>.txt (có mốc [mm:ss]), <tên>.json, và tong-hop.json / tong-hop.txt.
Chỉ dùng cho video của bạn hoặc video bạn được phép bóc lời.
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import tempfile
import unicodedata
import wave
from array import array
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")

DUOI = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"}
MLX_MAC_DINH = "mlx-community/whisper-large-v3-turbo"
CAU_AO_GIAC = (   # câu Whisper hay bịa trên nhạc hoặc im lặng (đã bỏ dấu, chữ thường)
    "hay subscribe", "subscribe cho kenh", "dang ky kenh", "cam on cac ban da theo doi", "cam on cac ban da xem",
    "hen gap lai cac ban", "hen gap lai o video", "phu de boi", "phu de duoc", "subtitles by", "thanks for watching",
    "thank you for watching", "please subscribe", "like va subscribe", "nho dang ky", "bam chuong", "amara.org",
    "vietsub", "transcribed by", "cam on da xem", "bien tap boi", "dich boi", "ung ho kenh",
)
DB_IM = -45.0          # cửa sổ 0,25 giây nhỏ hơn mức này là im lặng
DB_CAM = -50.0         # cả clip, phân vị 95 thấp hơn mức này là clip câm
TU_TOI_THIEU = 4       # lời còn lại ít hơn số từ này thì coi như không có lời


def bo_dau(s):
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9. ]+", " ", s).strip()


def chay(lenh, han=7200):
    try:
        return subprocess.run(lenh, capture_output=True, text=True, timeout=han, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        sys.exit("Không tìm thấy lệnh '%s'. Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh." % lenh[0])
    except subprocess.TimeoutExpired:
        sys.exit("Lệnh '%s' chạy quá hạn, dừng." % lenh[0])


def co_audio(f):
    r = chay(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(f)], 60)
    return "audio" in r.stdout


def ra_wav(f, wav):
    """Một ffmpeg đổi tiếng sang wav 16 kHz mono."""
    r = chay(["ffmpeg", "-hide_banner", "-v", "error", "-i", str(f), "-vn", "-ac", "1", "-ar", "16000",
              "-c:a", "pcm_s16le", "-y", str(wav)], 3600)
    return r.returncode == 0 and wav.exists()


def nang_luong(wav):
    """Mức năng lượng (dB) theo cửa sổ 0,25 giây. Chỉ dùng thư viện chuẩn, lấy mẫu thưa cho nhanh."""
    with wave.open(str(wav), "rb") as w:
        sr, n = w.getframerate(), w.getnframes()
        du_lieu = array("h")
        du_lieu.frombytes(w.readframes(n))
    if sys.byteorder == "big":
        du_lieu.byteswap()
    cua = max(1, int(sr * 0.25))
    ra = []
    for i in range(0, len(du_lieu) - cua + 1, cua):
        mau = du_lieu[i:i + cua:4]
        if not mau:
            continue
        ms = sum(x * x for x in mau) / len(mau)
        ra.append(10 * __import__("math").log10(ms / (32768.0 ** 2) + 1e-12))
    return ra


def phan_vi(ds, p):
    if not ds:
        return -99.0
    s = sorted(ds)
    return s[min(len(s) - 1, int(len(s) * p))]


def ty_le_im(nl, a, b):
    i, j = int(a / 0.25), max(int(a / 0.25) + 1, int(b / 0.25))
    cua = nl[i:j]
    return (sum(1 for x in cua if x < DB_IM) / len(cua)) if cua else 0.0


# ---------- nhận giọng ----------
# Bộ nhận giọng cài trong .venv của dự án thì không nằm trên PATH (và python đang chạy có thể không phải python của .venv đó),
# nên tìm thêm: python đang chạy, rồi .venv/venv của dự án, rồi mới tới PATH.
BIEN_DA_DOI = "MINHDIGITAL_DA_DOI_PYTHON"
THU_MUC_LENH = "Scripts" if os.name == "nt" else "bin"


def venv_du_an():
    """Các .venv/venv đi ngược lên từ thư mục đang đứng và từ chỗ đặt skill, dừng trước thư mục nhà."""
    nha = Path.home().resolve()
    ra = []
    for goc in (Path.cwd().resolve(), Path(__file__).resolve().parent):
        for d in (goc, *goc.parents):
            if d == nha or d == d.parent:
                break
            for ten in (".venv", "venv"):
                v = d / ten
                if (v / "pyvenv.cfg").is_file() and v not in ra:
                    ra.append(v)
    return ra


def tim_mlx_whisper():
    """Đường dẫn đầy đủ của lệnh mlx_whisper, hoặc None."""
    # không resolve sys.executable: python trong .venv là liên kết tượng trưng tới python gốc
    noi = [os.path.dirname(os.path.abspath(sys.executable))] + [str(v / THU_MUC_LENH) for v in venv_du_an()]
    for d in noi:
        lenh = shutil.which("mlx_whisper", path=d)
        if lenh:
            return lenh
    return shutil.which("mlx_whisper")


def python_venv_co(goi):
    """Python của .venv dự án đã cài gói `goi` (bỏ qua .venv đang chạy), hoặc None."""
    for v in venv_du_an():
        if v.resolve() == Path(sys.prefix).resolve():
            continue
        py = v / THU_MUC_LENH / ("python.exe" if os.name == "nt" else "python")
        mau = "Lib/site-packages/" + goi if os.name == "nt" else "lib/python*/site-packages/" + goi
        if py.is_file() and any(v.glob(mau)):
            return py
    return None


def chon_may(yeu_cau):
    mac_apple = sys.platform == "darwin" and platform.machine() == "arm64"
    if yeu_cau in ("auto", "mlx") and (mac_apple or yeu_cau == "mlx") and tim_mlx_whisper():
        return "mlx"
    if yeu_cau in ("auto", "faster"):
        try:
            import faster_whisper  # noqa: F401
            return "faster"
        except ImportError:
            pass
        # faster-whisper được import ngay trong python đang chạy: nó nằm trong .venv thì chạy lại bằng python của .venv đó
        py = python_venv_co("faster_whisper")
        if py and not os.environ.get(BIEN_DA_DOI):
            print("Dùng python của .venv dự án: %s" % py, file=sys.stderr, flush=True)
            sys.exit(subprocess.call([str(py), "-B", str(Path(sys.argv[0]).resolve()), *sys.argv[1:]],
                                     env={**os.environ, BIEN_DA_DOI: "1"}))
    sys.exit("Chưa có bộ nhận giọng (đã tìm ở python đang chạy, .venv của dự án và PATH). Cài một trong hai:\n"
             "  Mac chip Apple:        pip3 install mlx-whisper\n"
             "  Windows/Linux/Mac Intel: pip install faster-whisper\n"
             "(Windows gõ `pip`, Mac gõ `pip3`; model tự tải về ở lần chạy đầu, vài trăm MB đến vài GB.)")


class Nghe:
    def __init__(self, may, mo_hinh):
        self.may = may
        self.mo_hinh = mo_hinh
        self._fw = None

    def chay(self, wav, ngon_ngu, goi_y, lap_vong=False):
        return self._mlx(wav, ngon_ngu, goi_y, lap_vong) if self.may == "mlx" else self._faster(wav, ngon_ngu, goi_y, lap_vong)

    def _mlx(self, wav, ngon_ngu, goi_y, lap_vong):
        with tempfile.TemporaryDirectory(prefix="boc-loi-") as td:
            lenh = [tim_mlx_whisper() or "mlx_whisper", str(wav), "--model", self.mo_hinh or MLX_MAC_DINH, "--output-format", "json",
                    "--output-dir", td, "--verbose", "False", "--condition-on-previous-text", "False" if lap_vong else "True"]
            if ngon_ngu:
                lenh += ["--language", ngon_ngu]
            if goi_y:
                lenh += ["--initial-prompt", goi_y]
            r = chay(lenh)
            j = next(Path(td).glob("*.json"), None)
            if r.returncode or not j:
                sys.exit("mlx_whisper lỗi:\n" + "\n".join(r.stderr.strip().splitlines()[-6:]))
            d = json.loads(j.read_text(encoding="utf-8"))
        segs = [{"bat_dau": float(s["start"]), "ket_thuc": float(s["end"]), "chu": s["text"].strip(),
                 "no_speech": s.get("no_speech_prob", 0.0), "logprob": s.get("avg_logprob", 0.0)} for s in d.get("segments", [])]
        return segs, d.get("language")

    def _nap_faster(self, cuda):
        """Nạp WhisperModel. Có card NVIDIA nhưng không hỗ trợ float16 (card đời cũ) hoặc thiếu thư viện CUDA thì
        lùi dần: int8_float16, int8 trên card, cuối cùng chạy CPU (int8, model mặc định nhỏ hơn)."""
        from faster_whisper import WhisperModel
        cach = [("cuda", "float16"), ("cuda", "int8_float16"), ("cuda", "int8")] if cuda else []
        cach.append(("cpu", "int8"))
        loi = None
        for may, kieu in cach:
            ten = self.mo_hinh or ("large-v3-turbo" if may == "cuda" else "small")
            try:
                fw = WhisperModel(ten, device=may, compute_type=kieu)
                self._may_fw = may
                if loi is not None:
                    print("  (faster-whisper: dùng %s/%s, %s)" % (may, kieu, ten), file=sys.stderr)
                return fw
            except Exception as e:  # noqa: BLE001
                loi = e
        raise loi

    def _faster(self, wav, ngon_ngu, goi_y, lap_vong):
        if self._fw is None:
            cuda = False
            try:
                import ctranslate2
                cuda = ctranslate2.get_cuda_device_count() > 0
            except Exception:
                pass
            self._fw = self._nap_faster(cuda)
        kw = dict(language=ngon_ngu or None, initial_prompt=goi_y or None,
                  condition_on_previous_text=not lap_vong, vad_filter=True)
        try:
            it, info = self._fw.transcribe(str(wav), **kw)
            segs = [{"bat_dau": float(s.start), "ket_thuc": float(s.end), "chu": s.text.strip(),
                     "no_speech": float(s.no_speech_prob), "logprob": float(s.avg_logprob)} for s in it]
        except Exception as e:  # noqa: BLE001
            # thiếu cublas/cudnn lúc chạy thật: bỏ card, chạy CPU
            if getattr(self, "_may_fw", "cpu") != "cuda" or not any(k in str(e).lower() for k in ("cublas", "cudnn", "cuda")):
                raise
            print("  (card NVIDIA không chạy được: %s) chuyển sang CPU" % str(e).splitlines()[0][:120], file=sys.stderr)
            self._fw = self._nap_faster(False)
            it, info = self._fw.transcribe(str(wav), **kw)
            segs = [{"bat_dau": float(s.start), "ket_thuc": float(s.end), "chu": s.text.strip(),
                     "no_speech": float(s.no_speech_prob), "logprob": float(s.avg_logprob)} for s in it]
        return segs, info.language


# ---------- lọc ảo giác ----------
def lap_vong_nang(segs):
    best = run = 0
    prev = None
    for s in segs:
        t = bo_dau(s["chu"])
        run = run + 1 if t and t == prev else 1
        prev = t
        best = max(best, run)
    return best >= 4


def loc_ao_giac(segs, nl, goi_y, cau_them):
    giu, bo = [], []
    ds_cam = CAU_AO_GIAC + tuple(bo_dau(c) for c in cau_them)
    gy = bo_dau(goi_y)
    for s in segs:
        t = bo_dau(s["chu"])
        if not t:
            continue
        ly = None
        if any(c in t for c in ds_cam):
            ly = "câu bịa quen thuộc"
        elif gy and len(t.split()) >= 2 and t in gy:
            ly = "chép lại phần gợi ý"
        elif ty_le_im(nl, s["bat_dau"], s["ket_thuc"]) > 0.7:
            ly = "rơi vào đoạn im lặng"
        elif s.get("no_speech", 0) > 0.6 and s.get("logprob", 0) < -1.0:
            ly = "model tự nhận là không có lời"
        elif len(giu) >= 2 and all(bo_dau(x["chu"]) == t for x in giu[-2:]):
            ly = "lặp lại"
        if ly:
            bo.append({**s, "ly_do": ly})
        else:
            giu.append(s)
    return giu, bo


# ---------- phụ đề có sẵn (link YouTube) ----------
def _giay(s):
    p = s.strip().replace(",", ".").split(":")
    return sum(float(x) * m for x, m in zip(reversed(p), (1, 60, 3600)))


def doc_phu_de(f):
    txt = Path(f).read_text(encoding="utf-8-sig", errors="replace").replace("\r", "")
    ds = []
    for kh in re.split(r"\n\s*\n", txt):
        dong = [d for d in kh.split("\n") if d.strip()]
        m, k = None, 0
        for k, d in enumerate(dong):
            m = re.match(r"\s*([\d:.,]+)\s*-->\s*([\d:.,]+)", d)
            if m:
                break
        if not m:
            continue
        chu = " ".join(re.sub(r"<[^>]+>", "", d).strip() for d in dong[k + 1:]).strip()
        if chu and not ds or (chu and ds and ds[-1]["chu"] != chu):
            ds.append({"bat_dau": _giay(m.group(1)), "ket_thuc": _giay(m.group(2)), "chu": chu})
    return ds


def diem_nguon(segs, nl):
    """Điểm 0..1: độ phủ đoạn có tiếng, trừ lặp và câu bịa."""
    if not segs:
        return 0.0
    co_tieng = [i for i, x in enumerate(nl) if x >= DB_IM]
    if not co_tieng:
        return 0.0
    phu = sum(1 for i in co_tieng if any(s["bat_dau"] <= i * 0.25 < s["ket_thuc"] for s in segs)) / len(co_tieng)
    lap = sum(1 for a, b in zip(segs, segs[1:]) if bo_dau(a["chu"]) == bo_dau(b["chu"])) / len(segs)
    ao = sum(1 for s in segs if any(c in bo_dau(s["chu"]) for c in CAU_AO_GIAC)) / len(segs)
    return max(0.0, min(1.0, phu) - lap - ao)


def do_khop(a, b):
    ta = set(bo_dau(" ".join(s["chu"] for s in a)).split())
    tb = set(bo_dau(" ".join(s["chu"] for s in b)).split())
    return len(ta & tb) / max(1, len(ta | tb))


# ---------- ghi kết quả ----------
def mmss(t):
    return "%02d:%02d" % (int(t) // 60, int(t) % 60)


def srt_giay(x):
    ms = int(round(max(0.0, x) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def ghi(ra, ten, segs):
    (ra / (ten + ".srt")).write_text("".join("%d\n%s --> %s\n%s\n\n" % (i, srt_giay(s["bat_dau"]), srt_giay(s["ket_thuc"]), s["chu"])
                                             for i, s in enumerate(segs, 1)), encoding="utf-8")
    (ra / (ten + ".txt")).write_text("".join("[%s] %s\n" % (mmss(s["bat_dau"]), s["chu"]) for s in segs), encoding="utf-8")
    (ra / (ten + ".json")).write_text(json.dumps([{"bat_dau": round(s["bat_dau"], 2), "ket_thuc": round(s["ket_thuc"], 2), "chu": s["chu"]}
                                                   for s in segs], ensure_ascii=False, indent=1), encoding="utf-8")


def xu_ly(f, ten, ra, nghe, a, cau_them, phu_de=None):
    kq = {"clip": str(ten), "co_loi": False, "ly_do": None, "so_cau": 0, "so_tu": 0, "ngon_ngu": None, "nguon_loi": "nhận giọng"}
    if not co_audio(f):
        kq["ly_do"] = "không có đường tiếng"
        return kq
    with tempfile.TemporaryDirectory(prefix="boc-loi-wav-") as td:
        wav = Path(td) / "a.wav"
        if not ra_wav(f, wav):
            kq["ly_do"] = "ffmpeg không đọc được tiếng"
            return kq
        nl = nang_luong(wav)
        if phan_vi(nl, 0.95) < DB_CAM:
            kq["ly_do"] = "clip câm (năng lượng quá thấp), không nghe"
            return kq
        segs, ngon = nghe.chay(wav, a.ngon_ngu, a.goi_y)
        if lap_vong_nang(segs):
            print("   model bị lặp vòng, chạy lại một lần không dựa vào câu trước")
            segs, ngon = nghe.chay(wav, a.ngon_ngu, a.goi_y, lap_vong=True)
    giu, bo = loc_ao_giac(segs, nl, a.goi_y, cau_them)
    kq["ngon_ngu"] = ngon
    if phu_de:
        p_sub, p_loi = diem_nguon(phu_de, nl), diem_nguon(giu, nl)
        khop = do_khop(phu_de, giu)
        kq["so_sanh_nguon"] = {"diem_phu_de": round(p_sub, 2), "diem_nhan_giong": round(p_loi, 2), "do_khop": round(khop, 2)}
        if p_sub > p_loi + 0.1:
            giu, kq["nguon_loi"] = phu_de, "phụ đề có sẵn"
    kq["so_cau"] = len(giu)
    kq["so_tu"] = sum(len(s["chu"].split()) for s in giu)
    kq["bo"] = [{"chu": s["chu"], "ly_do": s["ly_do"], "tu_giay": round(s["bat_dau"], 1)} for s in bo]
    if kq["so_tu"] < TU_TOI_THIEU:
        kq["ly_do"] = "không có lời (chỉ nhạc hoặc tiếng ồn)" if bo or kq["so_tu"] == 0 else "lời quá ít"
        return kq
    kq["co_loi"] = True
    ghi(ra, ten, giu)
    return kq


def tai_youtube(url, td):
    """Tải âm thanh (và phụ đề nếu có) của một link. YouTube hay chặn phụ đề theo IP nên đường chính là tải âm thanh."""
    if not shutil.which("yt-dlp"):
        sys.exit("Chưa có yt-dlp. Cài: pip install yt-dlp")
    r = chay(["yt-dlp", "--no-playlist", "-f", "bestaudio", "-o", str(td / "%(id)s.%(ext)s"), url], 1800)
    am = [p for p in td.iterdir() if p.suffix.lower() in DUOI]
    if r.returncode or not am:
        sys.exit("yt-dlp không tải được âm thanh (video riêng tư, bị chặn vùng hoặc YouTube đòi đăng nhập):\n" +
                 "\n".join(r.stderr.strip().splitlines()[-4:]))
    chay(["yt-dlp", "--no-playlist", "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", "vi.*,en.*",
          "--convert-subs", "srt", "-o", str(td / "%(id)s.%(ext)s"), url], 300)   # lỗi thì bỏ qua
    sub = sorted(p for p in td.iterdir() if p.suffix.lower() == ".srt")
    return am[0], (sub[0] if sub else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nguon", nargs="?", help="thư mục hoặc file video/âm thanh")
    ap.add_argument("--url", help="link YouTube của bạn (tải âm thanh rồi bóc lời)")
    ap.add_argument("--ra", default="boc-loi-ket-qua")
    ap.add_argument("--ngon-ngu", default=None, help="mã ngôn ngữ như vi, en; bỏ trống thì model tự dò")
    ap.add_argument("--goi-y", default="", help="tên riêng, từ khó để model nghe đúng, ví dụ: Minh, Hà Nội, ffmpeg")
    ap.add_argument("--mo-hinh", default=None, help="mlx: tên repo như mlx-community/whisper-small-mlx; faster-whisper: tên như small, medium, large-v3-turbo")
    ap.add_argument("--may", default="auto", choices=["auto", "mlx", "faster"])
    ap.add_argument("--cau-ao-giac", default=None, help="file .txt, mỗi dòng một câu bịa muốn thêm vào danh sách chặn")
    ap.add_argument("--de-quy", action="store_true")
    a = ap.parse_args()
    if not a.nguon and not a.url:
        ap.error("cần thư mục/file hoặc --url")
    cau_them = []
    if a.cau_ao_giac:
        cau_them = [x.strip() for x in Path(a.cau_ao_giac).read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    nghe = Nghe(chon_may(a.may), a.mo_hinh)
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    kq_all = []
    if a.url:
        with tempfile.TemporaryDirectory(prefix="boc-loi-yt-") as td:
            am, sub = tai_youtube(a.url, Path(td))
            kq_all.append(xu_ly(am, am.stem, ra, nghe, a, cau_them, doc_phu_de(sub) if sub else None))
    else:
        p = Path(a.nguon)
        if p.is_dir():
            ds = sorted((p.rglob("*") if a.de_quy else p.iterdir()), key=lambda x: x.name.lower())
            ds = [x for x in ds if x.is_file() and x.suffix.lower() in DUOI and not x.name.startswith(".")]
        elif p.is_file():
            ds = [p]
        else:
            sys.exit("Không thấy: %s" % p)
        if not ds:
            sys.exit("Không có file video/âm thanh nào.")
        for i, f in enumerate(ds, 1):
            print("[%d/%d] %s" % (i, len(ds), f.name), flush=True)
            kq_all.append(xu_ly(f, f.stem, ra, nghe, a, cau_them))
    (ra / "tong-hop.json").write_text(json.dumps(kq_all, ensure_ascii=False, indent=1), encoding="utf-8")
    dong = []
    for k in kq_all:
        dong.append("%-6s %-40s %s" % ("CÓ LỜI" if k["co_loi"] else "KHÔNG", k["clip"][:40],
                                       ("%d câu, %d từ, ngôn ngữ %s, nguồn: %s" % (k["so_cau"], k["so_tu"], k["ngon_ngu"], k["nguon_loi"]))
                                       if k["co_loi"] else k["ly_do"]))
        for b in k.get("bo", [])[:5]:
            dong.append("         đã loại (%s) giây %s: %s" % (b["ly_do"], b["tu_giay"], b["chu"][:70]))
    txt = "\n".join(dong)
    (ra / "tong-hop.txt").write_text(txt + "\n", encoding="utf-8")
    print(txt)
    print("Kết quả ở:", ra.resolve(), "\nLưu ý: luôn đọc lại file chữ; tên riêng, số liệu, mã số model hay nghe sai.")


if __name__ == "__main__":
    main()
