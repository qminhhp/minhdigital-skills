# -*- coding: utf-8 -*-
"""Tạo giọng — ứng dụng tạo giọng đọc bằng giọng của chính bạn, chạy trên máy Mac (chip Apple) và Windows, miễn phí.
Giao diện mở trong trình duyệt. Bộ máy giọng: OmniVoice (k2-fsa, giấy phép Apache-2.0).
Chạy:  bấm đúp biểu tượng "Tạo giọng" trên màn hình nền (Mac và Windows).
Chỉ nhân bản giọng của chính bạn hoặc của người đã đồng ý."""
import datetime, difflib, hashlib, json, os, re, subprocess, sys, threading, time, unicodedata, wave
from pathlib import Path

for _s in (sys.stdout, sys.stderr):        # cửa sổ lệnh Windows: in tiếng Việt không lỗi
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
import numpy as np
import gradio as gr

NHA = Path(os.environ.get("TAO_GIONG_NHA", Path.home() / "TaoGiong"))
MAU_DIR, CACHE, RA_GOC = NHA / "mau", NHA / "cache", Path(os.environ.get("TAO_GIONG_RA", Path.home() / "Downloads" / "Tao-giong"))
BANG_FILE = NHA / "bang-sua-tu.json"
for d in (MAU_DIR, CACHE):
    d.mkdir(parents=True, exist_ok=True)
SR = 24000
# Cấu hình giọng đã dùng làm video thật: 24 bước, guidance 2.0
CFG = dict(num_step=24, guidance_scale=2.0, t_shift=0.1, class_temperature=0.0, position_temperature=5.0,
           denoise=True, preprocess_prompt=True, postprocess_output=True)
# Hậu kỳ "hào hứng": lọc trầm 70 Hz, nhanh hơn 10 %, nén nhẹ, sáng giọng +3 dB ở 3 kHz, to đều -14 LUFS
HAUKY_HAO_HUNG = ("highpass=f=70,atempo=1.10,acompressor=threshold=-22dB:ratio=2.2:attack=8:release=90:makeup=2,"
                  "equalizer=f=3000:width_type=o:width=1.4:g=3,loudnorm=I=-14:TP=-1.5:LRA=9")
HAUKY_THUONG = "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9"
BANG_MAC_DINH = [["timeline", "tham lai"], ["CapCut", "cáp cắt"], ["GB", "ghi"], ["video-dau-tien", "video đầu tiên"]]
SO_LAN_THU = 3          # máy tự nghe lại: tạo tối đa 3 lần, giữ bản nghe đúng nhất
NGUONG = 0.85


def tu_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FF = tu_ffmpeg()


def ff(*a):
    subprocess.run([FF, "-nostdin", "-v", "error", "-y", *a], check=True, timeout=300)


def doc_wav(p):
    with wave.open(str(p), "rb") as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a, sr


def ghi_wav(p, a, sr=SR):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


def ve_nha(p):
    """Đường dẫn hiện cho người dùng: thay thư mục nhà bằng ~ (không lộ tên máy)."""
    s = str(p); h = str(Path.home())
    return "~" + s[len(h):] if s.startswith(h) else s


# ------------------------------------------------------------------ bộ máy giọng (nạp một lần)
_may = {}
_khoa_may = threading.Lock()


def may_giong():
    with _khoa_may:
        if "m" not in _may:
            import torch
            from omnivoice import OmniVoice
            dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
            print("Đang nạp bộ giọng (lần đầu máy tải khoảng 3 GB, chờ vài phút)...", flush=True)
            _may["m"] = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev, dtype=torch.float32)
            print("Bộ giọng đã sẵn sàng.", flush=True)
        return _may["m"]


def may_nghe():
    m = may_giong()
    with _khoa_may:
        if not _may.get("asr"):
            print("Đang nạp bộ nghe chữ (lần đầu máy tải khoảng 1,6 GB)...", flush=True)
            m.load_asr_model()
            _may["asr"] = True
    return m


def nghe_chu(wav_path):
    """Máy nghe lại một file và chép ra chữ (tiếng Việt)."""
    m = may_nghe()
    a, sr = doc_wav(wav_path)
    pad = np.zeros(int(0.4 * sr), np.float32)
    r = m._asr_pipe({"array": np.concatenate([pad, a, pad]), "sampling_rate": sr},
                    generate_kwargs={"language": "vi", "task": "transcribe"})
    return (r.get("text") or "").strip()


# ------------------------------------------------------------------ chữ: số, bảng sửa từ, tách câu
CS = "không một hai ba bốn năm sáu bảy tám chín".split()


def _ba_so(n, day_du):
    tram, chuc, dv = n // 100, (n // 10) % 10, n % 10
    kq = []
    if tram or day_du: kq.append(CS[tram] + " trăm")
    if chuc > 1: kq.append(CS[chuc] + " mươi")
    elif chuc == 1: kq.append("mười")
    elif (tram or day_du) and dv: kq.append("lẻ")
    if dv:
        if chuc > 1 and dv == 1: kq.append("mốt")
        elif chuc >= 1 and dv == 5: kq.append("lăm")
        elif chuc > 1 and dv == 4: kq.append("tư")
        else: kq.append(CS[dv])
    return " ".join(kq)


def doc_so(n):
    if n == 0: return "không"
    kq, da = [], False
    for gt, ten in ((10 ** 9, "tỷ"), (10 ** 6, "triệu"), (10 ** 3, "nghìn")):
        q, n = divmod(n, gt)
        if q: kq.append(_ba_so(q, da) + " " + ten); da = True
    if n or not kq: kq.append(_ba_so(n, da))
    return re.sub(r"\s+", " ", " ".join(kq)).strip()


def so_thanh_chu(s):
    s = re.sub(r"\b(\d{1,3}(?:\.\d{3})+)\b", lambda m: m.group(1).replace(".", ""), s)          # 1.500 -> 1500
    s = re.sub(r"(\d+)\s*%", lambda m: m.group(1) + " phần trăm", s)
    def thap_phan(m):
        a, dau, b = m.group(1), m.group(2), m.group(3)
        sau = doc_so(int(b)) if (dau == "." or len(b) == 2 and b[0] != "0") else " ".join(CS[int(c)] for c in b)
        return f"{doc_so(int(a))} {'chấm' if dau == '.' else 'phẩy'} {sau}"
    s = re.sub(r"(\d+)([,.])(\d+)", thap_phan, s)                                            # 1,6 -> một phẩy sáu; 3.11 -> ba chấm mười một
    s = re.sub(r"\d{5,}", lambda m: " ".join(CS[int(c)] for c in m.group(0)), s)               # dãy dài đọc từng số
    return re.sub(r"\d+", lambda m: doc_so(int(m.group(0))), s)


def bang_sach(bang):
    out = []
    if hasattr(bang, "values") and hasattr(bang, "columns"): bang = bang.values.tolist()      # bảng pandas
    for r in (bang if bang is not None else []):
        if isinstance(r, dict): r = list(r.values())
        r = [("" if x is None else str(x)).strip() for x in list(r)[:2]] + ["", ""]
        if r[0] and r[1]: out.append([r[0], r[1]])
    return out


def ap_bang(s, bang):
    for viet, doc in sorted(bang_sach(bang), key=lambda r: -len(r[0])):
        s = re.sub(r"(?<![\w-])" + re.escape(viet) + r"(?![\w-])", doc, s, flags=re.I)
    return s


def chu_doc(cau, bang):
    """Câu hiển thị -> chữ đưa vào máy đọc."""
    s = ap_bang(cau, bang)
    s = so_thanh_chu(s)
    s = re.sub(r"[“”\"]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:1].upper() + s[1:]


def tach_cau(van):
    ds = []
    for dong in (van or "").splitlines():
        dong = dong.strip()
        if not dong: continue
        for c in re.split(r"(?<=[.?!…])\s+(?=[A-ZÀ-Ỹ\"“(0-9])", dong):
            if c.strip(): ds.append(c.strip())
    return ds


def tu_chuan(s, bang=None):
    s = re.sub(r"(\d)([A-Za-z])", r"\1 \2", s)                                          # 1,6GB -> 1,6 GB
    if bang: s = ap_bang(s, bang)
    s = so_thanh_chu(unicodedata.normalize("NFC", s.lower()))
    for a, b in (("oà", "òa"), ("oá", "óa"), ("oả", "ỏa"), ("oạ", "ọa"), ("uý", "úy"), ("uỷ", "ủy"), ("uỵ", "ụy")):
        s = s.replace(a, b)
    # whisper nghe dấu thanh không chắc (giọng -> rộng, cáp -> cắp): chấm không tính dấu, chỉ bắt thiếu/thừa/sai chữ
    s = s.replace("đ", "d")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    out = []
    for t in re.findall(r"[^\W_]+", s):
        if t.startswith("gi") and len(t) > 2: t = "d" + t[2:]          # giọng Bắc: gi / d / r nghe như nhau
        elif t.startswith("r"): t = "d" + t[1:]
        if t.startswith("tr"): t = "ch" + t[2:]
        if t.startswith("x"): t = "s" + t[1:]
        out.append(t)
    return out


def diem_khop(goc, nghe, bang):
    a, b = tu_chuan(goc), tu_chuan(nghe, bang)
    if not a: return 1.0
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    khop = sum(x.size for x in sm.get_matching_blocks())
    return round(min(khop / len(a), khop / max(len(b), 1) if b else 0) if b else 0.0, 3)


# ------------------------------------------------------------------ mẫu giọng: tìm chỗ ngừng, cắt
def ve_24k(vao, ra):
    ff("-i", str(vao), "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(ra))


def db_khung(a, sr, hop_s=0.01):
    hop = int(sr * hop_s); n = len(a) // hop
    rms = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-7
    return 20 * np.log10(rms)


def tim_cho_ngung(a, sr):
    """Các khoảng lặng >= 0,2 s. Ngưỡng: thấp hơn đỉnh 35 dB; file có tiếng nền (gió, quạt) thì nâng ngưỡng theo tiếng nền.
    Trả list (bắt đầu, kết thúc) giây."""
    db = db_khung(a, sr)
    if len(db) == 0: return []
    p10, p95 = np.percentile(db, 10), np.percentile(db, 95)
    lang = db < max(p95 - 35, p10 + 0.3 * (p95 - p10))
    ds, bd = [], None
    for i, x in enumerate(np.append(lang, False)):
        if x and bd is None: bd = i
        if not x and bd is not None:
            if i - bd >= 20: ds.append((bd / 100, i / 100))
            bd = None
    return ds


def goi_y_doan(a, sr, ngung):
    """Chọn đoạn 8–14 giây: bắt đầu trong một chỗ ngừng, kết thúc trong một chỗ ngừng, ít khoảng im dài ở giữa."""
    dai = len(a) / sr
    mocs = [(0.0, 0.0)] + ngung + [(dai, dai)]
    ung = []
    for i, (s0, s1) in enumerate(mocs):
        bd = max(s0, s1 - 0.25)
        for e0, e1 in mocs[i + 1:]:
            kt = min(e1, e0 + 0.3)
            d = kt - bd
            if d < 8: continue
            if d > 14: break
            giua = [n for n in ngung if n[0] > s1 and n[1] < e0]
            im_dai = sum(n[1] - n[0] for n in giua if n[1] - n[0] > 0.8)
            # hết câu thường ngừng lâu hơn: thưởng chỗ ngừng dài ở hai đầu, nhất là đầu cuối
            diem = -0.3 * abs(d - 11) + min(s1 - s0, 0.7) + 1.5 * min(e1 - e0, 0.7) - 3 * im_dai
            ung.append((diem, round(bd, 2), round(kt, 2)))
    ung.sort(reverse=True)
    return [(b, k) for _, b, k in ung[:3]]


def anh_song(a, sr, ngung, bd=None, kt=None, rong=1000, cao=230):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (rong, cao), (255, 255, 255)); dr = ImageDraw.Draw(img)
    font = None
    for f in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        try: font = ImageFont.truetype(f, 18); break
        except Exception: pass
    font = font or ImageFont.load_default()
    dai = len(a) / sr; h0 = 30; h = cao - h0 - 30
    x = lambda t: int(t / dai * (rong - 1)) if dai else 0
    for s0, s1 in ngung:
        dr.rectangle([x(s0), h0, x(s1), h0 + h], fill=(255, 236, 200))
    if bd is not None and kt is not None:
        dr.rectangle([x(bd), h0, x(kt), h0 + h], fill=(214, 228, 255))
    n = len(a); buoc = max(1, n // rong)
    for i in range(rong):
        k = a[i * buoc:(i + 1) * buoc]
        if len(k) == 0: break
        v = float(np.max(np.abs(k)))
        y = int(v / (np.max(np.abs(a)) + 1e-9) * h / 2)
        dr.line([i, h0 + h // 2 - y, i, h0 + h // 2 + y], fill=(60, 72, 110))
    if bd is not None and kt is not None:
        for t in (bd, kt):
            dr.line([x(t), h0 - 6, x(t), h0 + h + 6], fill=(47, 91, 255), width=3)
        nhan = f"Đoạn mẫu {bd:.2f}–{kt:.2f} giây ({kt - bd:.1f} giây)".replace(".", ",")
        dr.text((min(x(bd) + 6, rong - 330), 4), nhan, fill=(47, 91, 255), font=font)
    buoc_t = 5 if dai > 20 else 2
    t = 0
    while t <= dai:
        dr.text((x(t) + 2, cao - 24), f"{t:g}s", fill=(91, 100, 120), font=font); dr.line([x(t), cao - 28, x(t), cao - 24], fill=(91, 100, 120))
        t += buoc_t
    return img


def cat_mau(a, sr, bd, kt):
    b = a[int(bd * sr):int(kt * sr)].copy()
    fi, fo = int(0.05 * sr), int(0.12 * sr)
    if len(b) > fi + fo:
        b[:fi] *= np.linspace(0, 1, fi); b[-fo:] *= np.linspace(1, 0, fo)
    return b


def slug(s):
    s = unicodedata.normalize("NFD", s or "").replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower() or "mau"


def ds_mau():
    return sorted(p.stem for p in MAU_DIR.glob("*.wav") if p.with_suffix(".txt").exists())


# ------------------------------------------------------------------ tạo giọng từng câu, lưu sẵn
_prompt = {}


def prompt_cua(ten):
    wav, txt = MAU_DIR / f"{ten}.wav", MAU_DIR / f"{ten}.txt"
    k = (ten, wav.stat().st_mtime, txt.read_text(encoding="utf-8"))
    if _prompt.get(ten, (None,))[0] != k:
        m = may_giong()
        _prompt[ten] = (k, m.create_voice_clone_prompt(ref_audio=str(wav), ref_text=k[2]))
    return _prompt[ten][1]


def ma_mau(ten):
    wav, txt = MAU_DIR / f"{ten}.wav", MAU_DIR / f"{ten}.txt"
    return hashlib.sha1(wav.read_bytes() + txt.read_bytes()).hexdigest()[:10]


def cat_lang_thua(a, sr):
    db = db_khung(a, sr)
    if len(db) < 3: return a
    on = np.where(db > np.percentile(db, 95) - 35)[0]
    if len(on) == 0: return a
    b = a[max(0, int((on[0] * 0.01 - 0.10) * sr)):min(len(a), int(((on[-1] + 1) * 0.01 + 0.15) * sr))].copy()
    fi, fo = int(0.008 * sr), int(0.04 * sr)
    if len(b) > fi + fo:
        b[:fi] *= np.linspace(0, 1, fi); b[-fo:] *= np.linspace(1, 0, fo)
    return b


def tao_mot_ban(ten_mau, doc, seed, hau_ky, dich):
    import torch
    from omnivoice import OmniVoiceGenerationConfig
    m = may_giong()
    torch.manual_seed(seed)
    au = m.generate(text=doc, voice_clone_prompt=prompt_cua(ten_mau), generation_config=OmniVoiceGenerationConfig(**CFG))
    a = au[0] if isinstance(au, (list, tuple)) else au
    a = a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)
    a = np.clip(np.squeeze(a).astype(np.float32), -1, 1)
    tho = Path(str(dich) + ".tho.wav")
    ghi_wav(tho, a, int(getattr(m, "sample_rate", SR) or SR))
    try:
        ff("-i", str(tho), "-af", HAUKY_HAO_HUNG if hau_ky else HAUKY_THUONG, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(dich) + ".h.wav")
        b, sr = doc_wav(str(dich) + ".h.wav")
        ghi_wav(dich, cat_lang_thua(b, sr), sr)
    finally:
        for p in (tho, Path(str(dich) + ".h.wav")):
            p.unlink(missing_ok=True)
    return dich


def thu_muc_cau(ten_mau, doc, hau_ky):
    k = hashlib.sha1(f"{ma_mau(ten_mau)}|{doc}|{int(bool(hau_ky))}|n24gs2".encode()).hexdigest()[:14]
    return CACHE / k


def nap_ban(d):
    f = d / "ban.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


def luu_ban(d, ban):
    (d / "ban.json").write_text(json.dumps(ban, ensure_ascii=False, indent=1), encoding="utf-8")


def tao_ban_moi(ten_mau, cau, doc, hau_ky, bang, tu_nghe, so_lan):
    """Tạo thêm bản mới cho một câu. tu_nghe: máy nghe lại, sai thì tạo lại tối đa so_lan lần, giữ bản khớp nhất."""
    d = thu_muc_cau(ten_mau, doc, hau_ky); d.mkdir(parents=True, exist_ok=True)
    ban = nap_ban(d)
    tot = None
    for _ in range(so_lan):
        stt = len(ban) + 1
        seed = int(hashlib.sha1(doc.encode()).hexdigest()[:7], 16) + stt * 7919
        t0 = time.time()
        f = tao_mot_ban(ten_mau, doc, seed, hau_ky, d / f"ban{stt}.wav")
        r = dict(file=str(f), stt=stt, giay_may=round(time.time() - t0, 1), dai=round(len(doc_wav(f)[0]) / SR, 2))
        if tu_nghe:
            r["nghe"] = nghe_chu(f); r["diem"] = diem_khop(doc, r["nghe"], bang)
        ban.append(r); luu_ban(d, ban)
        if tot is None or r.get("diem", 1) > tot.get("diem", 1): tot = r
        if not tu_nghe or r["diem"] >= NGUONG: break
    return ban, tot["stt"]


# ------------------------------------------------------------------ giao diện
CSS = """
.gradio-container{max-width:980px!important;width:100%!important;min-width:0!important;margin:auto}
.gradio-container .main, .gradio-container .wrap, .gradio-container main, .gradio-container .column, .gradio-container .gr-group, .gradio-container .styler{min-width:0!important}
.gradio-container .timestamps{width:100%!important}
#tieu-de h1{font-size:1.7rem;margin:.2rem 0}
.buoc h2{font-size:1.25rem;margin:.3rem 0}
.cau-the{border:1px solid #d6dcea;border-radius:12px;padding:10px 12px;margin:6px 0;background:#fff}
.nho{font-size:.92rem;color:#5B6478}
footer{display:none!important}
#anh-song img{width:100%!important;height:auto!important;max-width:100%!important;object-fit:contain}
#anh-song{min-height:0!important}
.gradio-container .block{max-width:100%;overflow-x:hidden}
.gradio-container .block > div, .gradio-container .timestamps, .gradio-container .controls{max-width:100%!important}
.gradio-container wave, .gradio-container ::part(wrapper), .gradio-container ::part(scroll){max-width:100%!important}
"""
VI = {"upload_text.click_to_upload": "Bấm để chọn file", "upload_text.drop_audio": "Thả file ghi âm vào đây", "common.or": "hoặc",
      "upload_text.drop_file": "Thả file vào đây", "audio.record": "Thu âm", "audio.stop": "Dừng", "audio.pause": "Tạm dừng",
      "audio.waiting": "Đang chờ", "audio.no_microphone": "Không thấy micro", "audio.allow_recording_access": "Cho phép trình duyệt dùng micro để thu"}
JS = """() => { const u = new URL(window.location); if (u.searchParams.get('__theme') !== 'light') { u.searchParams.set('__theme','light'); window.location.replace(u); } }"""


def tao_giao_dien():
    bang_dau = json.loads(BANG_FILE.read_text(encoding="utf-8")) if BANG_FILE.exists() else BANG_MAC_DINH
    mau_co = ds_mau()
    with gr.Blocks(title="Tạo giọng") as app:
        st_cau = gr.State([])
        st_goc = gr.State(None)
        gr.Markdown("# Tạo giọng đọc bằng giọng của bạn\n"
                    "<span class='nho'>Chạy ngay trên máy của bạn, miễn phí. Chỉ dùng giọng của chính bạn hoặc của người đã đồng ý.</span>",
                    elem_id="tieu-de")

        # -------- Bước 1
        with gr.Group(elem_classes="buoc"):
            gr.Markdown("## Bước 1. Mẫu giọng")
            with gr.Row():
                chon_mau = gr.Dropdown(choices=mau_co, value=(mau_co[-1] if mau_co else None), label="Mẫu giọng đã lưu", scale=3)
                nut_mau_moi = gr.Button("Làm mẫu mới", scale=1)
            with gr.Column(visible=not mau_co) as khung_mau_moi:
                file_goc = gr.Audio(sources=["upload", "microphone"], type="filepath", label="Thả file ghi âm giọng bạn vào đây, hoặc bấm micro để thu (nói tự nhiên 20–60 giây)")
                nut_tim = gr.Button("Tìm đoạn mẫu 8–14 giây", variant="primary")
                anh = gr.Image(show_label=False, interactive=False, visible=False, buttons=[], elem_id="anh-song")
                goi_y = gr.Radio(label="Trên hình: màu cam là chỗ ngừng, màu xanh là đoạn mẫu đang chọn. Máy gợi ý 3 đoạn, mỗi đoạn bắt đầu và kết thúc ở chỗ ngừng. Bấm từng đoạn rồi nghe, chọn đoạn nói trọn câu", visible=False)
                with gr.Accordion("Chỉnh tay mốc cắt (không bắt buộc)", open=False, visible=False) as hang_moc:
                    with gr.Row():
                        o_bd = gr.Number(label="Bắt đầu (giây)", precision=2, step=0.05)
                        o_kt = gr.Number(label="Kết thúc (giây)", precision=2, step=0.05)
                    nut_cat_lai = gr.Button("Cắt lại theo mốc này")
                nghe_mau = gr.Audio(label="Nghe đoạn mẫu đã cắt", type="filepath", interactive=False, visible=False)
                loi_mau = gr.Textbox(label="Lời trong đoạn mẫu (máy tự chép, bạn sửa cho đúng từng chữ)", lines=3, visible=False)
                with gr.Row(visible=False) as hang_luu:
                    ten_mau = gr.Textbox(label="Đặt tên mẫu", value="giong-cua-toi", scale=3)
                    nut_luu_mau = gr.Button("Lưu mẫu này", variant="primary", scale=1)
            bao_mau = gr.Markdown("")

        # -------- Bước 2
        with gr.Group(elem_classes="buoc"):
            gr.Markdown("## Bước 2. Bảng sửa từ\n<span class='nho'>Từ nào máy đọc sai thì thêm một dòng: cột trái là chữ bạn viết, cột phải là cách bạn muốn máy đọc. Bấm vào ô để sửa.</span>")
            bang = gr.Dataframe(value=bang_dau, headers=["Chữ viết", "Máy đọc là"], datatype=["str", "str"], column_count=(2, "fixed"), type="array",
                                row_count=(len(bang_dau), "dynamic"), interactive=True, label="Bảng sửa từ")
            with gr.Row():
                nut_them_dong = gr.Button("Thêm một dòng")
                nut_luu_bang = gr.Button("Lưu bảng")
            bao_bang = gr.Markdown("")

        # -------- Bước 3
        with gr.Group(elem_classes="buoc"):
            gr.Markdown("## Bước 3. Gõ chữ cần đọc rồi bấm Tạo giọng\n<span class='nho'>Mỗi câu một dòng càng tốt. Máy tạo từng câu và lưu sẵn: sửa một câu thì chỉ câu đó phải tạo lại.</span>")
            van = gr.Textbox(label="Chữ cần đọc", lines=6, placeholder="Ví dụ: Mở CapCut, kéo clip vào timeline.")
            with gr.Row():
                hk = gr.Checkbox(value=True, label="Hậu kỳ cho giọng hào hứng (nhanh hơn 10%, rõ hơn, to đều)")
                tu_nghe = gr.Checkbox(value=True, label="Máy tự nghe lại từng câu, câu sai thì tự tạo lại")
            nut_tao = gr.Button("Tạo giọng", variant="primary", size="lg")
            bao_tao = gr.Markdown("")

            @gr.render(inputs=st_cau)
            def ve_cau(ds):
                for i, c in enumerate(ds):
                    with gr.Column(elem_classes="cau-the"):
                        nhan = f"**Câu {i + 1}.** {c['cau']}"
                        if c["doc"] != c["cau"]: nhan += f"  \n<span class='nho'>Máy đọc: {c['doc']}</span>"
                        gr.Markdown(nhan)
                        ban = c["ban"]; chon = c["chon"]
                        b = next((x for x in ban if x["stt"] == chon), ban[-1])
                        gr.Audio(value=b["file"], type="filepath", interactive=False, show_label=False, buttons=["download"], key=f"au-{i}-{b['file']}")
                        if "nghe" in b:
                            dat = b["diem"] >= NGUONG
                            gr.Markdown(f"<span class='nho'>{'✅ Máy nghe khớp' if dat else '⚠️ Nên nghe lại'} ({b['diem']:.2f}): “{b['nghe']}”</span>")
                        with gr.Row():
                            r = gr.Radio(choices=[f"Bản {x['stt']}" for x in ban], value=f"Bản {chon}", label="Chọn bản", scale=3, key=f"r-{i}-{len(ban)}")
                            nl = gr.Button("Tạo lại câu này", scale=1, key=f"nl-{i}")

                        def doi_ban(v, ds, i=i):
                            ds = [dict(x) for x in ds]; ds[i]["chon"] = int(v.split()[-1]); return ds

                        def tao_lai(ds, ten, hkv, bng, tn, i=i, progress=gr.Progress()):
                            ds = [dict(x) for x in ds]
                            progress(0, desc=f"Đang tạo lại câu {i + 1}...")
                            ban, chon = tao_ban_moi(ten, ds[i]["cau"], ds[i]["doc"], hkv, bng, tn, 1)
                            ds[i]["ban"], ds[i]["chon"] = ban, ban[-1]["stt"]
                            return ds

                        r.input(doi_ban, [r, st_cau], st_cau)
                        nl.click(tao_lai, [st_cau, chon_mau, hk, bang, tu_nghe], st_cau)

        # -------- Bước 4
        with gr.Group(elem_classes="buoc"):
            gr.Markdown("## Bước 4. Lưu file")
            with gr.Row():
                ten_ra = gr.Textbox(label="Tên file", value="giong-doc", scale=3)
                nut_luu = gr.Button("Ghép và lưu", variant="primary", scale=1)
            file_ra = gr.File(label="File đã lưu", interactive=False)
            bao_luu = gr.Markdown("")

        # ---------------- xử lý
        def mo_mau_moi():
            return gr.update(visible=True)

        def tim(fp, progress=gr.Progress()):
            if not fp: raise gr.Error("Chưa có file ghi âm. Thả file vào ô trên hoặc bấm micro để thu.")
            goc = NHA / "tam-goc.wav"; ve_24k(fp, goc)
            a, sr = doc_wav(goc)
            if len(a) / sr < 9: raise gr.Error("Đoạn ghi âm ngắn quá. Cần ít nhất khoảng 15 giây nói liền.")
            ngung = tim_cho_ngung(a, sr)
            gy = goi_y_doan(a, sr, ngung)
            if not gy: raise gr.Error("Không tìm được đoạn 8–14 giây có chỗ ngừng ở hai đầu. Thử ghi âm lại, nói chậm rãi, có ngắt câu.")
            bd, kt = gy[0]
            nhan = [nhan_doan(i, b, k) for i, (b, k) in enumerate(gy)]
            return (str(goc), gr.update(value=anh_song(a, sr, ngung, bd, kt), visible=True), gr.update(visible=True), bd, kt,
                    gr.update(choices=nhan, value=nhan[0], visible=True)) + cap_nhat_cat(str(goc), bd, kt, progress)

        def nhan_doan(i, b, k):
            return f"Đoạn {i + 1}: {b:.2f} – {k:.2f} giây ({k - b:.1f} giây)".replace(".", ",")

        def chon_goi_y(goc, v, progress=gr.Progress()):
            m = re.search(r"([\d,]+) – ([\d,]+) giây", v or "")
            if not (goc and m): return (gr.update(),) * 6
            bd, kt = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
            return (bd, kt) + doi_moc(goc, bd, kt, progress)

        def cap_nhat_cat(goc, bd, kt, progress=gr.Progress()):
            a, sr = doc_wav(goc)
            bd, kt = max(0.0, float(bd)), min(len(a) / sr, float(kt))
            p = NHA / f"tam-mau-{int(time.time() * 1000)}.wav"
            for cu in NHA.glob("tam-mau-*.wav"): cu.unlink(missing_ok=True)
            ghi_wav(p, cat_mau(a, sr, bd, kt), sr)
            progress(0.3, desc="Máy đang chép lời trong mẫu...")
            loi = nghe_chu(p)
            return (gr.update(value=str(p), visible=True), gr.update(value=so_thanh_chu(loi), visible=True), gr.update(visible=True))

        def doi_moc(goc, bd, kt, progress=gr.Progress()):
            if not goc: return (gr.update(),) * 4
            a, sr = doc_wav(goc)
            return (gr.update(value=anh_song(a, sr, tim_cho_ngung(a, sr), float(bd), float(kt))),) + cap_nhat_cat(goc, bd, kt, progress)

        def luu_mau(nghe, loi, ten):
            if not nghe or not (loi or "").strip(): raise gr.Error("Chưa có đoạn mẫu hoặc chưa có lời.")
            ten = slug(ten)
            a, sr = doc_wav(nghe); ghi_wav(MAU_DIR / f"{ten}.wav", a, sr)
            (MAU_DIR / f"{ten}.txt").write_text(so_thanh_chu(loi.strip()), encoding="utf-8")
            return gr.update(choices=ds_mau(), value=ten), f"Đã lưu mẫu **{ten}** ({len(a) / sr:.1f} giây). Lần sau mở ứng dụng là có sẵn.", gr.update(visible=False)

        def them_dong(b):
            b = bang_sach(b) + [["", ""]]
            return gr.update(value=b, row_count=(len(b), "dynamic"))

        def luu_bang(b):
            b = bang_sach(b); BANG_FILE.write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
            return f"Đã lưu bảng ({len(b)} dòng)."

        def tao(ten, v, hkv, bng, tn, ds_cu, progress=gr.Progress()):
            if not ten: raise gr.Error("Chưa chọn mẫu giọng ở Bước 1.")
            cau = tach_cau(v)
            if not cau: raise gr.Error("Chưa có chữ cần đọc.")
            BANG_FILE.write_text(json.dumps(bang_sach(bng), ensure_ascii=False, indent=1), encoding="utf-8")
            ds, moi, t0 = [], 0, time.time()
            for i, c in enumerate(cau):
                doc = chu_doc(c, bng)
                d = thu_muc_cau(ten, doc, hkv)
                ban = nap_ban(d)
                cu = next((x for x in ds_cu if x["doc"] == doc and x["ban"] and Path(x["ban"][0]["file"]).parent == d), None)
                if ban and all(Path(x["file"]).exists() for x in ban):
                    chon = cu["chon"] if cu else max(ban, key=lambda x: x.get("diem", 1))["stt"]
                else:
                    progress(i / len(cau), desc=f"Đang tạo câu {i + 1}/{len(cau)}...")
                    ban, chon = tao_ban_moi(ten, c, doc, hkv, bng, tn, SO_LAN_THU if tn else 1); moi += 1
                ds.append(dict(cau=c, doc=doc, ban=ban, chon=chon))
                yield ds, f"Đang làm: {i + 1}/{len(cau)} câu"
            yield ds, f"Xong {len(cau)} câu: tạo mới {moi}, lấy lại từ bản đã lưu {len(cau) - moi}. Mất {time.time() - t0:.0f} giây."

        def luu(ds, ten):
            if not ds: raise gr.Error("Chưa có câu nào. Bấm Tạo giọng trước.")
            thu = RA_GOC / f"{slug(ten)}-{datetime.datetime.now():%Y%m%d-%H%M%S}"; thu.mkdir(parents=True, exist_ok=True)
            lang = np.zeros(int(0.35 * SR), np.float32); phan = []
            for i, c in enumerate(ds, 1):
                b = next(x for x in c["ban"] if x["stt"] == c["chon"])
                a, sr = doc_wav(b["file"]); ghi_wav(thu / f"cau-{i:02d}.wav", a, sr); phan += [a, lang]
            toan = thu / "toan-bo.wav"; ghi_wav(toan, np.concatenate(phan[:-1]))
            ff("-i", str(toan), "-c:a", "libmp3lame", "-b:a", "160k", str(thu / "toan-bo.mp3"))
            return str(thu / "toan-bo.mp3"), f"Đã lưu vào thư mục **{ve_nha(thu)}**: file toàn bộ (wav và mp3) và từng câu riêng (cau-01.wav, cau-02.wav...) để kéo vào CapCut."

        def mo_trang():                                              # mỗi lần mở hay tải lại trang: lấy mẫu và bảng mới nhất trên máy
            mau = ds_mau()
            b = json.loads(BANG_FILE.read_text(encoding="utf-8")) if BANG_FILE.exists() else BANG_MAC_DINH
            return (gr.update(choices=mau, value=(mau[-1] if mau else None)), gr.update(visible=not mau),
                    gr.update(value=b, row_count=(len(b), "dynamic")))

        app.load(mo_trang, None, [chon_mau, khung_mau_moi, bang])
        nut_mau_moi.click(mo_mau_moi, None, khung_mau_moi)
        nut_tim.click(tim, file_goc, [st_goc, anh, hang_moc, o_bd, o_kt, goi_y, nghe_mau, loi_mau, hang_luu])
        goi_y.input(chon_goi_y, [st_goc, goi_y], [o_bd, o_kt, anh, nghe_mau, loi_mau, hang_luu])
        nut_cat_lai.click(doi_moc, [st_goc, o_bd, o_kt], [anh, nghe_mau, loi_mau, hang_luu])
        nut_luu_mau.click(luu_mau, [nghe_mau, loi_mau, ten_mau], [chon_mau, bao_mau, khung_mau_moi])
        nut_them_dong.click(them_dong, bang, bang)
        nut_luu_bang.click(luu_bang, bang, bao_bang)
        nut_tao.click(tao, [chon_mau, van, hk, bang, tu_nghe, st_cau], [st_cau, bao_tao])
        nut_luu.click(luu, [st_cau, ten_ra], [file_ra, bao_luu])
    return app


if __name__ == "__main__":
    import socket, webbrowser
    cong = int(os.environ.get("TAO_GIONG_CONG", "7860"))
    with socket.socket() as s:
        dang_chay = s.connect_ex(("127.0.0.1", cong)) == 0
    if dang_chay:                                                    # bấm đúp lần nữa khi ứng dụng đang mở: chỉ mở lại trang
        print("Tạo giọng đang chạy rồi, mở lại trang trong trình duyệt.")
        webbrowser.open(f"http://127.0.0.1:{cong}/?__theme=light"); sys.exit(0)
    threading.Thread(target=may_giong, daemon=True).start()       # nạp sẵn bộ giọng trong lúc mở giao diện
    print("\nỨng dụng Tạo giọng đang mở trong trình duyệt. Đừng đóng cửa sổ này khi đang dùng; dùng xong thì đóng nó.\n", flush=True)
    tao_giao_dien().queue(default_concurrency_limit=1).launch(
        server_name="127.0.0.1", server_port=cong, inbrowser=os.environ.get("TAO_GIONG_KHONG_MO") != "1",
        theme=gr.themes.Soft(primary_hue="blue"), css=CSS, js=JS, allowed_paths=[str(NHA), str(RA_GOC)], footer_links=[],
        i18n=gr.I18n(en=VI, vi=VI))
