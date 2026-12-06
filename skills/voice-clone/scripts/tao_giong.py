# -*- coding: utf-8 -*-
"""Tạo giọng đọc bằng giọng của CHÍNH BẠN (hoặc người đã đồng ý bằng văn bản), từng câu một, dùng cho lồng tiếng video.

Chỉ nhân bản giọng của chính mình hoặc người đã đồng ý bằng văn bản. Không dùng để giả giọng người khác.
Bộ máy giọng: OmniVoice (k2-fsa, giấy phép Apache-2.0), chạy trên máy bạn. Chạy được trên Mac (chip Apple) và Windows.
Cần: Python 3.12 trong môi trường riêng đã cài omnivoice, torch, transformers (xem SKILL.md), ffmpeg (hoặc imageio-ffmpeg).

    python tao_giong.py mau  ghi-am-cua-toi.m4a --ten toi --xac-nhan-giong-cua-minh [--chu "lời trong mẫu"]
    python tao_giong.py tao  loi.txt --mau toi --ra thu-muc-ra [--tu-nghe] [--bang bang-sua-tu.json] [--kieu thuong|hao-hung]
    python tao_giong.py ds                                         liệt kê mẫu giọng đã lưu

`loi.txt`: mỗi dòng một câu. Số viết bằng chữ số được đổi sang chữ. Sửa một dòng rồi chạy lại: chỉ câu đó được tạo lại.
Ra: cau/NNN_<mã>.wav (từng câu), noi.wav (ghép, nghỉ 0,35 giây), bao-cao.md.
Thư mục làm việc: ~/TaoGiong (đổi bằng biến môi trường TAO_GIONG_NHA).
"""
import argparse
import datetime
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import unicodedata
import wave
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên (khuyên dùng 3.12).")
for _s in (sys.stdout, sys.stderr):        # cửa sổ lệnh Windows: in tiếng Việt không lỗi
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

NHA = Path(os.environ.get("TAO_GIONG_NHA", Path.home() / "TaoGiong"))
MAU_DIR = NHA / "mau"
SR = 24000
CFG = dict(num_step=24, guidance_scale=2.0, t_shift=0.1, class_temperature=0.0, position_temperature=5.0,
           denoise=True, preprocess_prompt=True, postprocess_output=True)
HAU_KY = {
    "thuong": "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9",
    "hao-hung": ("highpass=f=70,atempo=1.10,acompressor=threshold=-22dB:ratio=2.2:attack=8:release=90:makeup=2,"
                 "equalizer=f=3000:width_type=o:width=1.4:g=3,loudnorm=I=-14:TP=-1.5:LRA=9"),
}
XAC_NHAN = "Toi xac nhan day la giong cua chinh toi hoac nguoi da dong y bang van ban."
NGUONG_KHOP = 0.85


def thieu(ten, cai):
    sys.exit("Thiếu thư viện %s. Chạy script này bằng Python trong môi trường đã cài bộ giọng (xem SKILL.md, mục Cài đặt).\n%s" % (ten, cai))


try:
    import numpy as np
except ImportError:
    thieu("numpy", "Cài: pip install numpy")


def tu_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FF = tu_ffmpeg()


def ff(*a):
    try:
        subprocess.run([FF, "-nostdin", "-hide_banner", "-v", "error", "-y", *a], check=True, timeout=300,
                       capture_output=True)
    except FileNotFoundError:
        sys.exit("Không tìm thấy ffmpeg. Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh.")
    except subprocess.CalledProcessError as e:
        sys.exit("ffmpeg lỗi:\n" + (e.stderr or b"").decode("utf-8", "replace")[-600:])


def doc_wav(p):
    with wave.open(str(p), "rb") as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a, sr


def ghi_wav(p, a, sr=SR):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


# ---------- chữ: số thành chữ, bảng sửa từ ----------
CS = "không một hai ba bốn năm sáu bảy tám chín".split()


def _ba_so(n, day_du):
    tram, chuc, dv = n // 100, (n // 10) % 10, n % 10
    kq = []
    if tram or day_du:
        kq.append(CS[tram] + " trăm")
    if chuc > 1:
        kq.append(CS[chuc] + " mươi")
    elif chuc == 1:
        kq.append("mười")
    elif (tram or day_du) and dv:
        kq.append("lẻ")
    if dv:
        kq.append("mốt" if chuc > 1 and dv == 1 else "lăm" if chuc >= 1 and dv == 5 else "tư" if chuc > 1 and dv == 4 else CS[dv])
    return " ".join(kq)


def doc_so(n):
    if n == 0:
        return "không"
    kq, da = [], False
    for gt, ten in ((10 ** 9, "tỷ"), (10 ** 6, "triệu"), (10 ** 3, "nghìn")):
        q, n = divmod(n, gt)
        if q:
            kq.append(_ba_so(q, da) + " " + ten)
            da = True
    if n or not kq:
        kq.append(_ba_so(n, da))
    return re.sub(r"\s+", " ", " ".join(kq)).strip()


def so_thanh_chu(s):
    s = re.sub(r"\b(\d{1,3}(?:\.\d{3})+)\b", lambda m: m.group(1).replace(".", ""), s)
    s = re.sub(r"(\d+)\s*%", lambda m: m.group(1) + " phần trăm", s)

    def thap_phan(m):
        a, dau, b = m.group(1), m.group(2), m.group(3)
        sau = doc_so(int(b)) if (dau == "." or len(b) == 2 and b[0] != "0") else " ".join(CS[int(c)] for c in b)
        return "%s %s %s" % (doc_so(int(a)), "chấm" if dau == "." else "phẩy", sau)
    s = re.sub(r"(\d+)([,.])(\d+)", thap_phan, s)
    s = re.sub(r"\d{5,}", lambda m: " ".join(CS[int(c)] for c in m.group(0)), s)
    return re.sub(r"\d+", lambda m: doc_so(int(m.group(0))), s)


def doc_bang(duong):
    if not duong:
        return []
    return [[str(a).strip(), str(b).strip()] for a, b in json.loads(Path(duong).read_text(encoding="utf-8-sig")) if str(a).strip() and str(b).strip()]


def ap_bang(s, bang):
    for viet, doc in sorted(bang, key=lambda r: -len(r[0])):
        s = re.sub(r"(?<![\w-])" + re.escape(viet) + r"(?![\w-])", lambda m, d=doc: d, s, flags=re.I)
    return s


def chu_doc(cau, bang):
    s = so_thanh_chu(ap_bang(cau, bang))
    s = re.sub(r"\s+", " ", re.sub(r"[“”\"]", "", s)).strip()
    return s[:1].upper() + s[1:]


def tu_chuan(s, bang=None):
    s = re.sub(r"(\d)([A-Za-z])", r"\1 \2", s)
    if bang:
        s = ap_bang(s, bang)
    s = unicodedata.normalize("NFC", so_thanh_chu(s.lower()))
    s = s.replace("đ", "d")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")   # chấm không tính dấu thanh
    out = []
    for t in re.findall(r"[^\W_]+", s):
        if t.startswith("gi") and len(t) > 2:
            t = "d" + t[2:]
        elif t.startswith("r"):
            t = "d" + t[1:]
        if t.startswith("tr"):
            t = "ch" + t[2:]
        if t.startswith("x"):
            t = "s" + t[1:]
        out.append(t)
    return out


def diem_khop(goc, nghe, bang):
    a, b = tu_chuan(goc), tu_chuan(nghe, bang)
    if not a:
        return 1.0
    if not b:
        return 0.0
    khop = sum(x.size for x in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    return round(min(khop / len(a), khop / len(b)), 3)


# ---------- bộ máy giọng ----------
_may = {}


def may_giong():
    if "m" not in _may:
        try:
            import torch
            from omnivoice import OmniVoice
        except ImportError:
            thieu("omnivoice/torch", "Cài theo SKILL.md: uv pip install omnivoice==0.2.1 torch==2.14.0 torchaudio==2.11.0 transformers==5.16.1 librosa==1.0.0 imageio-ffmpeg==0.6.0")
        dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
        print("Đang nạp bộ giọng trên %s (lần đầu máy tải khoảng 3 GB, chờ vài phút)..." % dev, flush=True)
        _may["m"] = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev, dtype=torch.float32)
    return _may["m"]


def nghe_chu(wav):
    """Máy nghe lại một file và chép ra chữ tiếng Việt (lần đầu tải thêm khoảng 1,6 GB)."""
    m = may_giong()
    if not _may.get("asr"):
        print("Đang nạp bộ nghe chữ...", flush=True)
        m.load_asr_model()
        _may["asr"] = True
    a, sr = doc_wav(wav)
    pad = np.zeros(int(0.4 * sr), np.float32)
    r = m._asr_pipe({"array": np.concatenate([pad, a, pad]), "sampling_rate": sr},
                    generate_kwargs={"language": "vi", "task": "transcribe"})
    return (r.get("text") or "").strip()


# ---------- mẫu giọng ----------
def lenh_mau(a):
    if not a.xac_nhan_giong_cua_minh:
        sys.exit("DỪNG: chỉ lưu mẫu giọng của chính bạn hoặc người đã đồng ý bằng văn bản.\n"
                 "Nếu đúng như vậy, chạy lại và thêm cờ --xac-nhan-giong-cua-minh.")
    src = Path(a.file)
    if not src.is_file():
        sys.exit("Không thấy file: %s" % src)
    ten = re.sub(r"[^A-Za-z0-9_-]+", "-", a.ten).strip("-") or "mau"
    MAU_DIR.mkdir(parents=True, exist_ok=True)
    wav = MAU_DIR / (ten + ".wav")
    ff("-i", str(src), "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(wav))
    x, sr = doc_wav(wav)
    dai = len(x) / sr
    if dai < 3 or dai > 20:
        wav.unlink(missing_ok=True)
        sys.exit("Mẫu dài %.1f giây. Cần khoảng 10 đến 15 giây, một người nói, ít tiếng ồn, cắt ở chỗ ngừng. Cắt lại rồi chạy lại." % dai)
    chu = a.chu
    if not chu:
        print("Chưa có lời của mẫu: máy nghe và chép (nên đọc lại cho đúng)...", flush=True)
        chu = nghe_chu(wav)
    (MAU_DIR / (ten + ".txt")).write_text(chu.strip(), encoding="utf-8")
    (MAU_DIR / (ten + ".dong-y.txt")).write_text(
        "%s\n%s\nMẫu: %s (%.1f giây)\n" % (datetime.datetime.now().isoformat(timespec="seconds"), XAC_NHAN, ten, dai), encoding="utf-8")
    print("Đã lưu mẫu '%s' (%.1f giây). Lời trong mẫu: %s" % (ten, dai, chu.strip()))


def lenh_ds(a):
    ds = sorted(p.stem for p in MAU_DIR.glob("*.wav")) if MAU_DIR.exists() else []
    print("\n".join(ds) if ds else "Chưa có mẫu giọng nào. Chạy lệnh `mau` trước.")


# ---------- tạo giọng ----------
def cat_lang_thua(x, sr):
    hop = int(sr * 0.01)
    n = len(x) // hop
    if n < 3:
        return x
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-7)
    on = np.where(db > np.percentile(db, 95) - 35)[0]
    if len(on) == 0:
        return x
    b = x[max(0, int((on[0] * 0.01 - 0.10) * sr)):min(len(x), int(((on[-1] + 1) * 0.01 + 0.15) * sr))].copy()
    fi, fo = int(0.008 * sr), int(0.04 * sr)
    if len(b) > fi + fo:
        b[:fi] *= np.linspace(0, 1, fi)
        b[-fo:] *= np.linspace(1, 0, fo)
    return b


def tao_mot_ban(prompt, doc, seed, kieu, dich):
    import torch
    from omnivoice import OmniVoiceGenerationConfig
    m = may_giong()
    torch.manual_seed(seed)
    au = m.generate(text=doc, voice_clone_prompt=prompt, generation_config=OmniVoiceGenerationConfig(**CFG))
    x = au[0] if isinstance(au, (list, tuple)) else au
    x = x.detach().cpu().numpy() if hasattr(x, "detach") else np.asarray(x)
    x = np.clip(np.squeeze(x).astype(np.float32), -1, 1)
    tho, hk = Path(str(dich) + ".tho.wav"), Path(str(dich) + ".h.wav")
    ghi_wav(tho, x, int(getattr(m, "sample_rate", SR) or SR))
    try:
        ff("-i", str(tho), "-af", HAU_KY[kieu], "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(hk))
        b, sr = doc_wav(hk)
        ghi_wav(dich, cat_lang_thua(b, sr), sr)
    finally:
        tho.unlink(missing_ok=True)
        hk.unlink(missing_ok=True)


def lenh_tao(a):
    wav, txt, dy = MAU_DIR / (a.mau + ".wav"), MAU_DIR / (a.mau + ".txt"), MAU_DIR / (a.mau + ".dong-y.txt")
    if not (wav.is_file() and txt.is_file()):
        sys.exit("Chưa có mẫu giọng '%s'. Chạy lệnh `mau` trước (hoặc `ds` để xem mẫu đang có)." % a.mau)
    if not dy.is_file():
        sys.exit("Mẫu '%s' chưa có xác nhận đồng ý giọng. Lưu lại mẫu bằng lệnh `mau --xac-nhan-giong-cua-minh`." % a.mau)
    ma_mau = hashlib.sha1(wav.read_bytes() + txt.read_bytes()).hexdigest()[:10]
    bang = doc_bang(a.bang)
    vao = Path(a.vao)
    if not vao.is_file():
        sys.exit("Không thấy file lời: %s" % vao)
    cau = [l.strip() for l in vao.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    if not cau:
        sys.exit("File lời trống.")
    ra = Path(a.ra)
    cau_dir = ra / "cau"
    cau_dir.mkdir(parents=True, exist_ok=True)
    ep = {int(i) for i in a.lam_lai.split(",") if i}
    viec = []
    for i, c in enumerate(cau, 1):
        doc = chu_doc(c, bang)
        ma = hashlib.sha1(("%s|%s|%s|%s" % (ma_mau, a.kieu, CFG["num_step"], doc)).encode()).hexdigest()[:8]
        viec.append(dict(i=i, cau=c, doc=doc, ten="%03d_%s" % (i, ma)))
    con = {v["ten"] for v in viec}
    for f in cau_dir.glob("*.wav"):               # câu đã đổi chữ: dời bản cũ sang cu/
        if f.stem not in con:
            (ra / "cu").mkdir(exist_ok=True)
            f.replace(ra / "cu" / f.name)
    can = [v for v in viec if v["i"] in ep or not (cau_dir / (v["ten"] + ".wav")).exists()]
    print("%d câu, cần tạo %d, đã có sẵn %d" % (len(cau), len(can), len(cau) - len(can)), flush=True)
    so_f = ra / "so.json"
    so = json.loads(so_f.read_text(encoding="utf-8")) if so_f.exists() else {}
    if can:
        m = may_giong()
        prompt = m.create_voice_clone_prompt(ref_audio=str(wav), ref_text=txt.read_text(encoding="utf-8-sig"))
        for v in can:
            tot = None
            for lan in range(a.so_lan if a.tu_nghe else 1):
                seed = int(hashlib.sha1(v["doc"].encode()).hexdigest()[:7], 16) + (lan + (7 if v["i"] in ep else 0)) * 7919
                f = cau_dir / ("%s.l%d.wav" % (v["ten"], lan))
                tao_mot_ban(prompt, v["doc"], seed, a.kieu, f)
                r = dict(file=f, dai=round(len(doc_wav(f)[0]) / SR, 2), diem=None, nghe=None)
                if a.tu_nghe:
                    r["nghe"] = nghe_chu(f)
                    r["diem"] = diem_khop(v["doc"], r["nghe"], bang)
                print("  câu %d lần %d: %s" % (v["i"], lan + 1, "khớp %.2f" % r["diem"] if r["diem"] is not None else "đã tạo"), flush=True)
                if tot is None or (r["diem"] or 0) > (tot["diem"] or 0):
                    tot = r
                if not a.tu_nghe or r["diem"] >= NGUONG_KHOP:
                    break
            for f in cau_dir.glob(v["ten"] + ".l*.wav"):
                if f != tot["file"]:
                    f.unlink()
            os.replace(tot["file"], cau_dir / (v["ten"] + ".wav"))
            so[v["ten"]] = dict(i=v["i"], cau=v["cau"], doc=v["doc"], dai_s=tot["dai"], diem=tot["diem"], nghe=tot["nghe"])
            so_f.write_text(json.dumps(so, ensure_ascii=False, indent=1), encoding="utf-8")
    phan, sr = [], SR
    for v in viec:
        x, sr = doc_wav(cau_dir / (v["ten"] + ".wav"))
        phan += [x, np.zeros(int(0.35 * sr), np.float32)]
    ghi_wav(ra / "noi.wav", np.concatenate(phan[:-1]), sr)
    nghi = [so[v["ten"]] for v in viec if so.get(v["ten"], {}).get("diem") is not None and so[v["ten"]]["diem"] < NGUONG_KHOP]
    dong = ["# Giọng đọc: %d câu" % len(viec), "", "- File ghép: noi.wav; từng câu: cau/", "- Tạo mới lượt này: %d câu" % len(can)]
    if a.tu_nghe:
        dong.append("- Câu máy nghe lại thấy lệch chữ (cần nghe bằng tai): %d" % len(nghi))
        for r in nghi:
            dong.append("  - Câu %d \"%s\" (khớp %.2f), máy nghe ra: \"%s\"" % (r["i"], r["cau"], r["diem"], r["nghe"]))
    else:
        dong.append("- Chưa bật --tu-nghe nên chưa kiểm chữ tự động: hãy nghe lại bằng tai, nhất là số, tên riêng, từ nước ngoài.")
    (ra / "bao-cao.md").write_text("\n".join(dong) + "\n", encoding="utf-8")
    print("\n".join(dong))
    sys.exit(2 if nghi else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--han-cung", type=int, default=7200, help="quá số giây này thì tự dừng (mặc định 7200)")
    sp = ap.add_subparsers(dest="lenh", required=True)
    m = sp.add_parser("mau")
    m.add_argument("file")
    m.add_argument("--ten", required=True)
    m.add_argument("--chu", default="", help="lời trong mẫu (nên tự gõ cho đúng; bỏ trống thì máy nghe chép)")
    m.add_argument("--xac-nhan-giong-cua-minh", action="store_true",
                   help="xác nhận đây là giọng của chính bạn hoặc người đã đồng ý bằng văn bản")
    t = sp.add_parser("tao")
    t.add_argument("vao")
    t.add_argument("--mau", required=True)
    t.add_argument("--ra", required=True)
    t.add_argument("--bang", default=None, help="file JSON bảng sửa từ: [[\"chữ viết\", \"chữ đọc\"], ...]")
    t.add_argument("--kieu", default="thuong", choices=list(HAU_KY))
    t.add_argument("--tu-nghe", action="store_true", help="máy nghe lại từng câu, lệch thì tạo lại tối đa --so-lan lần")
    t.add_argument("--so-lan", type=int, default=3)
    t.add_argument("--lam-lai", default="", help="ép tạo lại các câu số (đếm từ 1), ví dụ 3,7")
    sp.add_parser("ds")
    a = ap.parse_args()
    if a.han_cung > 0:
        tm = threading.Timer(a.han_cung, lambda: (print("QUÁ HẠN CỨNG, dừng.", flush=True), os._exit(3)))
        tm.daemon = True
        tm.start()
    {"mau": lenh_mau, "tao": lenh_tao, "ds": lenh_ds}[a.lenh](a)


if __name__ == "__main__":
    main()
