# -*- coding: utf-8 -*-
"""Phần dùng chung của chuoi.py (video-edit): chạy tiến trình có hạn, đo clip, lưới ảnh, mẫu kế hoạch, xếp clip vào vai.

Không chạy trực tiếp. Mọi lệnh ffmpeg ở đây chạy TUẦN TỰ, mỗi lúc một cái, có hạn giờ. Không nối hai ffmpeg qua ống.
"""
import sys
sys.dont_write_bytecode = True

import datetime
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

SC = Path(os.path.abspath(__file__)).parent
GOC = SC.parent
MAU_DIR = GOC / "mau"
DUOI_VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts", ".mpg", ".mpeg"}
TEN_THU_MUC_RA = "ket-qua-dung-video"
XOAY_HOP_LE = ("khong", "trai", "phai", "180")


class Loi(Exception):
    """Lỗi người dùng đọc được. ma = mã thoát."""
    def __init__(self, msg, ma=2):
        Exception.__init__(self, msg)
        self.ma = ma


# ------------------------------------------------------------------ chữ, lệnh, tệp
def bay_gio():
    return datetime.datetime.now().replace(microsecond=0).isoformat(sep=" ")


def an_toan(ten):
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", ten).strip(" .") or "tep"


def khoa_nat(s):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", str(s))]


def dong_lenh(*phan, **kw):
    """Một dòng lệnh dán được. Đối tượng Path luôn có nháy kép; chuỗi thường chỉ có nháy khi cần.
    Trên Windows (PowerShell) thêm `& ` ở đầu vì dòng bắt đầu bằng chuỗi có nháy phải có toán tử gọi."""
    ra = []
    for p in phan:
        if isinstance(p, Path):
            ra.append('"%s"' % p)
        else:
            s = str(p)
            ra.append(s if re.match(r"^[A-Za-z0-9_.,=:/\\-]+$", s) and "/" not in s and "\\" not in s else '"%s"' % s)
    s = " ".join(ra)
    return ("& " + s) if os.name == "nt" else s


def ghi_json(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name("%s.%d.tam" % (p.name, os.getpid()))      # tên tạm riêng cho từng tiến trình
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(str(tam), str(p))


def doc_json(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def thay_dau(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"


# ------------------------------------------------------------------ chạy tiến trình có hạn
def _giet_cay(p):
    """Chỉ giết cây tiến trình do chính mình mở."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=30)
        else:
            import signal
            os.killpg(p.pid, signal.SIGKILL)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass


def _kw_tien_trinh():
    kw = {"stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kw["creationflags"] = 0x00000200 | 0x08000000      # nhóm tiến trình mới, không cửa sổ
    else:
        kw["start_new_session"] = True
    return kw


def chay(lenh, han=300, cwd=None, env=None):
    """Chạy một lệnh, gom đầu ra. Trả (mã, stdout, stderr). Quá hạn: mã 124 và giết cả cây."""
    lenh = [str(x) for x in lenh]
    try:
        p = subprocess.Popen(lenh, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env, **_kw_tien_trinh())
    except FileNotFoundError:
        return 127, "", "không tìm thấy lệnh: %s" % lenh[0]
    try:
        out, err = p.communicate(timeout=han)
    except subprocess.TimeoutExpired:
        _giet_cay(p)
        try:
            out, err = p.communicate(timeout=10)
        except Exception:
            out, err = b"", b""
        return 124, (out or b"").decode("utf-8", "replace"), ("QUÁ HẠN %d giây\n" % han) + (err or b"").decode("utf-8", "replace")
    return p.returncode, (out or b"").decode("utf-8", "replace"), (err or b"").decode("utf-8", "replace")


def chay_phat(lenh, han, cwd=None, env=None, in_ra=True):
    """Chạy lệnh dài, in từng dòng ra ngay (cho người xem biết còn chạy). Trả (mã, 40 dòng cuối)."""
    lenh = [str(x) for x in lenh]
    p = subprocess.Popen(lenh, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=cwd, env=env, **_kw_tien_trinh())
    cuoi = []

    def doc():
        for b in iter(p.stdout.readline, b""):
            dong = b.decode("utf-8", "replace").rstrip("\r\n")
            cuoi.append(dong)
            del cuoi[:-40]
            if in_ra:
                print("   | " + dong, flush=True)
    t = threading.Thread(target=doc, daemon=True)
    t.start()
    try:
        p.wait(timeout=han)
    except subprocess.TimeoutExpired:
        _giet_cay(p)
        t.join(5)
        return 124, cuoi
    t.join(10)
    return p.returncode, cuoi


def moi_truong_con():
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


# ------------------------------------------------------------------ ffmpeg, ffprobe
def co_ffmpeg():
    return bool(shutil.which("ffmpeg")) and bool(shutil.which("ffprobe"))


def thieu_ffmpeg_msg():
    return ("Chưa có ffmpeg hoặc ffprobe trong PATH. Mac: brew install ffmpeg. Windows: tải ffmpeg-release-essentials.zip ở gyan.dev/ffmpeg/builds, "
            "giải nén, thêm thư mục bin vào PATH, mở lại cửa sổ lệnh.")


def ff(args, han=300):
    return chay(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + [str(a) for a in args], han=han)


def phan_so(s):
    try:
        if "/" in str(s):
            a, b = str(s).split("/")
            return float(a) / float(b) if float(b) else 0.0
        return float(s)
    except Exception:
        return 0.0


def doc_thong_so(f):
    """ffprobe một clip. Trả dict hoặc None nếu không đọc được (kèm lý do ở khoá 'loi')."""
    rc, out, err = chay(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(f)], han=60)
    if rc:
        return {"loi": (err.strip() or out.strip() or "ffprobe lỗi")[-200:]}
    try:
        j = json.loads(out)
    except Exception:
        return {"loi": "ffprobe trả kết quả lạ"}
    v = None
    for s in j.get("streams", []):
        if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic"):
            v = s
            break
    if not v:
        return {"loi": "tệp không có hình"}
    xoay = 0
    for sd in v.get("side_data_list") or []:
        if "rotation" in sd:
            try:
                xoay = int(round(float(sd["rotation"])))
            except Exception:
                pass
    try:
        xoay = xoay or int(round(float((v.get("tags") or {}).get("rotate", 0))))
    except Exception:
        pass
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    hien_w, hien_h = (h, w) if abs(xoay) % 180 == 90 else (w, h)
    try:
        dai = float((j.get("format") or {}).get("duration") or v.get("duration") or 0)
    except Exception:
        dai = 0.0
    co_tieng = any(s.get("codec_type") == "audio" for s in j.get("streams", []))
    return {"rong": w, "cao": h, "hien_rong": hien_w, "hien_cao": hien_h, "xoay_the": xoay, "fps": round(phan_so(v.get("r_frame_rate")), 2),
            "giay": round(dai, 2), "co_tieng": co_tieng, "codec": v.get("codec_name", ""), "pix_fmt": v.get("pix_fmt", "")}


def do_am_luong(f, han=120):
    """Âm lượng trung bình (dB) bằng volumedetect. None nếu không đo được."""
    rc, out, err = chay(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-vn", "-af", "volumedetect", "-f", "null", "-"], han=han)
    m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf)\s*dB", err)
    if not m:
        return None
    return -91.0 if m.group(1) == "-inf" else float(m.group(1))


# ------------------------------------------------------------------ Pillow, font (nạp muộn)
_DUNG = None


def nap_dung():
    """Nạp scripts/dung.py (máy dựng chính) như một mô-đun, để dùng lại tim_font, ve_chu_png. Thiếu Pillow thì báo rõ."""
    global _DUNG
    if _DUNG is not None:
        return _DUNG
    try:
        import PIL  # noqa: F401
    except ImportError:
        raise Loi("Thiếu thư viện Pillow. Cài: Mac `python3 -m pip install pillow` (nếu báo externally-managed-environment thì tạo ~/skill-venv rồi "
                  "dùng ~/skill-venv/bin/python), Windows `python -m pip install pillow`.", 2)
    spec = importlib.util.spec_from_file_location("dung_may_dung", str(SC / "dung.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    _DUNG = m
    return m


def tim_font(font=None):
    d = nap_dung()
    try:
        return d.tim_font(font)
    except SystemExit as e:
        raise Loi(str(e), 2)


def font_thieu_dau(font):
    """True nếu font vẽ chữ tiếng Việt ra ô vuông (cùng cách kiểm của dung.py)."""
    d = nap_dung()
    from PIL import ImageFont
    f = ImageFont.truetype(font, 40)
    return len({d.hinh_chu(f, ch) for ch in d.THU}) < len(d.THU) - 1


def font_nhan(co):
    try:
        from PIL import ImageFont
        return ImageFont.truetype(tim_font(None), co)
    except Exception:
        from PIL import ImageFont
        return ImageFont.load_default()


def do_chu(chu, font, rong_khung, co, ty_le_rong=0.8):
    """Đo chữ như dung.py sẽ vẽ: trả (số dòng, rộng px, cao px)."""
    d = nap_dung()
    import tempfile
    tam = Path(tempfile.mkdtemp(prefix="dv_chu_"))
    try:
        png = tam / "c.png"
        w, h = d.ve_chu_png(chu, font, int(rong_khung * ty_le_rong), co, str(png))
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    do_vien = max(2, co // 14)
    them = co // 3
    cao_dong = int(co * 1.25)
    n = max(1, round((h - (2 * do_vien + 8 + them)) / cao_dong))
    return n, w, h


def bo_tri_chu(H, cao_chinh, cao_phu):
    """Tâm dọc (px) chữ chính và chữ phụ, đúng như dung.py sẽ đặt (chữ phụ tự đẩy xuống khi chữ chính cao)."""
    return nap_dung().bo_tri_chu(H, cao_chinh, cao_phu)


def co_chu_khoa(W, khoa):
    """Cỡ chữ và màu của chữ chính (vàng) hoặc chữ phụ (trắng), đúng như dung.py."""
    return (int(W * 0.085), (255, 214, 0)) if khoa == "chu_chinh" else (int(W * 0.055), (255, 255, 255))


def ky_tu_moi_dong(chu, font, W, co):
    """Ước số ký tự vừa MỘT dòng chữ (tính theo bề rộng trung bình của chính câu này)."""
    from PIL import ImageFont
    f = ImageFont.truetype(font, co)
    s = " ".join(chu.split())
    if not s:
        return 0
    return max(1, int(len(s) * (W * 0.8) / max(1.0, f.getlength(s))))


def _diem_loi(png, dieu_kien, bo, buoc_toi_da=500):
    """Điểm (x, y) nằm sâu trong vùng mà dieu_kien(r,g,b,a) đúng: co vùng vào `bo` điểm để tránh mép nhoè khi nén. Lấy thưa còn tối đa ~buoc_toi_da điểm."""
    from PIL import Image, ImageFilter
    w, h = png.size
    du = bytes(255 if dieu_kien(r, g, b, a) else 0 for r, g, b, a in png.getdata())
    mask = Image.frombytes("L", (w, h), du).filter(ImageFilter.MinFilter(2 * bo + 1))
    m = mask.tobytes()
    ds = [(i % w, i // w) for i, v in enumerate(m) if v]
    if len(ds) > buoc_toi_da:
        b = len(ds) / float(buoc_toi_da)
        ds = [ds[int(k * b)] for k in range(buoc_toi_da)]
    return ds


def khop_chu(khung, png_tep, x0, y0, mau):
    """So một khung hình thật với hình chữ đúng như dung.py đã vẽ (cùng PNG, cùng vị trí).
    Điểm tô (màu chữ) phải đúng màu chữ VÀ điểm viền phải tối: nền vàng, cam hay trắng không làm sai vì viền đen chỉ có khi chữ thật sự có mặt.
    Trả (tỉ lệ điểm tô khớp, tỉ lệ điểm viền khớp, số điểm tô, số điểm viền). Thử lệch ±3 px (làm tròn vị trí của ffmpeg)."""
    from PIL import Image
    png = Image.open(str(png_tep)).convert("RGBA")
    tu_to = _diem_loi(png, lambda r, g, b, a: a == 255 and (r, g, b) == tuple(mau), 2)
    tu_vien = _diem_loi(png, lambda r, g, b, a: a == 255 and r < 12 and g < 12 and b < 12, 1)
    px = khung.load()
    Wk, Hk = khung.size

    def la_to(p):
        if tuple(mau) == (255, 255, 255):
            return min(p) >= 200
        return abs(p[0] - mau[0]) + abs(p[1] - mau[1]) + abs(p[2] - mau[2]) <= 110

    def la_vien(p):
        return max(p) <= 90
    tot = None
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            kt = kv = 0
            for (x, y) in tu_to:
                X, Y = x0 + dx + x, y0 + dy + y
                if 0 <= X < Wk and 0 <= Y < Hk and la_to(px[X, Y]):
                    kt += 1
            for (x, y) in tu_vien:
                X, Y = x0 + dx + x, y0 + dy + y
                if 0 <= X < Wk and 0 <= Y < Hk and la_vien(px[X, Y]):
                    kv += 1
            f = kt / float(len(tu_to)) if tu_to else 0.0
            o = kv / float(len(tu_vien)) if tu_vien else 0.0
            if tot is None or f + o > tot[0] + tot[1]:
                tot = (f, o)
    f, o = tot or (0.0, 0.0)
    return f, o, len(tu_to), len(tu_vien)


# ------------------------------------------------------------------ quét clip
def quet_clip(thu_muc, de_quy=False):
    """Danh sách clip trong thư mục, theo thứ tự tên (số tự nhiên). Bỏ qua thư mục kết quả của chính chuỗi này."""
    thu_muc = Path(thu_muc)
    ra = []
    if not de_quy:
        for p in thu_muc.iterdir():
            if p.is_file() and p.suffix.lower() in DUOI_VIDEO and not p.name.startswith("."):
                ra.append(p)
    else:
        for goc, thu_cons, tep in os.walk(str(thu_muc)):
            thu_cons[:] = [t for t in thu_cons
                           if not t.startswith(".") and t != TEN_THU_MUC_RA and not (Path(goc) / t / "so-tien-do.json").exists()]
            for t in tep:
                p = Path(goc) / t
                if p.suffix.lower() in DUOI_VIDEO and not t.startswith("."):
                    ra.append(p)
    ra.sort(key=lambda p: khoa_nat(str(p.relative_to(thu_muc))))
    return [p.absolute() for p in ra]


def doc_danh_sach(tep, goc):
    """Đọc tệp danh sách clip: mỗi dòng một clip (đường dẫn tuyệt đối, hoặc tính từ thư mục clip). Dòng trống và dòng bắt đầu bằng # bỏ qua."""
    ra = []
    with open(tep, encoding="utf-8-sig") as f:
        for n, dong in enumerate(f, 1):
            s = dong.strip().strip('"')
            if not s or s.startswith("#"):
                continue
            p = Path(s)
            if not p.is_absolute():
                p = Path(goc) / s
            ra.append((n, p))
    return ra


# ------------------------------------------------------------------ đo clip và lưới ảnh
def khoa_tep(p):
    st = os.stat(str(p))
    return {"size": st.st_size, "mtime_ns": st.st_mtime_ns}


def tai_do_cache(ra):
    p = Path(ra) / "do-clip.json"
    try:
        return doc_json(p) if p.exists() else {}
    except Exception:
        return {}


def lam_luoi(clip, jpg, giay, han=180):
    """Lưới khung hình: 1 khung mỗi giây (clip dài hơn 24 giây thì lấy đúng 24 khung), 6 ô một hàng. Ô thừa tô tím để dễ nhận."""
    giay = max(giay, 0.1)
    n_mong = min(24, max(1, int(math.ceil(giay))))
    fps = 1.0 if giay <= 24 else 24.0 / giay
    hang = int(math.ceil(n_mong / 6.0))
    vf = "fps=%s,scale=240:-2,format=yuv420p,tile=6x%d:color=0xFF00FF" % (("%.6f" % fps).rstrip("0").rstrip("."), hang)
    Path(jpg).parent.mkdir(parents=True, exist_ok=True)
    rc, out, err = ff(["-i", clip, "-vf", vf, "-frames:v", 1, "-q:v", 3, "-pix_fmt", "yuvj420p", jpg], han=han)
    return rc == 0 and Path(jpg).exists(), err[-300:], hang


def phan_tich_luoi(jpg, hang):
    """Đọc lưới đã làm: độ sáng trung bình (0..255) và độ đổi hình giữa các khung. Chỉ là ước lượng."""
    from PIL import Image
    im = Image.open(str(jpg)).convert("RGB")
    W, H = im.size
    tw, th = W // 6, H // hang
    thuc = []
    for r in range(hang):
        for c in range(6):
            t = im.crop((c * tw, r * th, (c + 1) * tw, (r + 1) * th)).resize((24, 24))
            px = list(t.getdata())
            mr = sum(p[0] for p in px) / len(px)
            mg = sum(p[1] for p in px) / len(px)
            mb = sum(p[2] for p in px) / len(px)
            if mr > 220 and mg < 50 and mb > 220:      # ô thừa (tím)
                continue
            thuc.append((0.299 * mr + 0.587 * mg + 0.114 * mb, [0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] for p in px]))
    if not thuc:
        return {"sang": None, "doi_hinh": None, "so_khung": 0}
    sang = sum(t[0] for t in thuc) / len(thuc)
    doi = None
    if len(thuc) >= 2:
        ds = []
        for a, b in zip(thuc, thuc[1:]):
            ds.append(sum(abs(x - y) for x, y in zip(a[1], b[1])) / len(a[1]))
        doi = sum(ds) / len(ds)
    return {"sang": round(sang, 1), "doi_hinh": None if doi is None else round(doi, 2), "so_khung": len(thuc)}


def nhan_xet_clip(i):
    """Từ số đo suy ra các nhận xét. Mức: 'luu-y' (nên nhìn) hoặc 'thong-tin'."""
    nx = []
    if i.get("giay", 0) and i["giay"] < 1.5:
        nx.append(("luu-y", "quá ngắn (%.1f giây)" % i["giay"]))
    if i.get("sang") is not None:
        if i["sang"] < 40:
            nx.append(("luu-y", "tối (độ sáng trung bình %d trên 255)" % i["sang"]))
        elif i["sang"] > 215:
            nx.append(("luu-y", "cháy sáng (độ sáng trung bình %d trên 255)" % i["sang"]))
    if i.get("doi_hinh") is not None and i.get("so_khung", 0) >= 3 and i["doi_hinh"] < 1.2:
        nx.append(("luu-y", "hình gần như đứng im (ước lượng từ khung mỗi giây)"))
    if i.get("hien_rong") and i.get("hien_cao") and i["hien_rong"] > i["hien_cao"]:
        nx.append(("thong-tin", "clip nằm ngang: sẽ có nền mờ hai bên (đúng ý thì để nguyên)"))
    if i.get("xoay_the"):
        nx.append(("thong-tin", "tệp có cờ xoay %d độ: ffmpeg tự xoay, thường KHÔNG cần đặt thêm xoay" % i["xoay_the"]))
    if not i.get("co_tieng"):
        nx.append(("thong-tin", "clip câm (không có đường tiếng)"))
    elif i.get("am_luong") is not None and i["am_luong"] < -50:
        nx.append(("luu-y", "có đường tiếng nhưng gần như im (%.0f dB)" % i["am_luong"]))
    return nx


def lam_tong_quan(clips, ra, danh_sach_info, moi_tran=8):
    """Ảnh tổng quan để trợ lý nhìn một lượt: mỗi clip một hàng 6 khung đầu, có nhãn. Trả danh sách tệp ảnh."""
    from PIL import Image, ImageDraw
    ra = Path(ra)
    ds = []
    f_nhan = font_nhan(15)
    o_w, o_h = 210, 200
    nhom = [clips[i:i + moi_tran] for i in range(0, len(clips), moi_tran)] or [[]]
    for k, nh in enumerate(nhom, 1):
        W, H = 6 * o_w, len(nh) * (o_h + 34)
        sheet = Image.new("RGB", (W, max(H, 40)), (28, 28, 32))
        d = ImageDraw.Draw(sheet)
        y = 0
        for c in nh:
            inf = danh_sach_info[str(c["duong"])]
            d.text((6, y + 6), c["nhan"], font=f_nhan, fill=(235, 235, 235))
            jpg = ra / "luoi" / inf["luoi"] if inf.get("luoi") else None
            if jpg and jpg.exists():
                im = Image.open(str(jpg)).convert("RGB")
                tw, th = im.size[0] // 6, im.size[1] // max(1, inf.get("hang", 1))
                for col in range(6):
                    o = im.crop((col * tw, 0, (col + 1) * tw, th))
                    if col >= inf.get("so_khung", 6):
                        continue
                    o.thumbnail((o_w - 6, o_h - 6))
                    sheet.paste(o, (col * o_w + 3, y + 30))
            y += o_h + 34
        tep = ra / ("luoi-tong-quan-%d.jpg" % k)
        sheet.save(str(tep), quality=85)
        ds.append(tep)
    return ds


# ------------------------------------------------------------------ mẫu kế hoạch
THU_TU_MAU = ["gioi-thieu-san-pham", "meo-nhanh", "ke-chuyen", "tuyen-dung", "truoc-sau"]


def liet_ke_mau():
    ra = []
    for p in sorted(MAU_DIR.glob("*.json")):
        try:
            m = doc_json(p)
            ra.append(m)
        except Exception:
            pass
    ra.sort(key=lambda m: (THU_TU_MAU.index(m["ma"]) if m["ma"] in THU_TU_MAU else 99, m["ma"]))
    return ra


def tai_mau(ma):
    p = MAU_DIR / (str(ma) + ".json")
    if not p.exists():
        raise Loi("Không có mẫu '%s'. Mẫu có sẵn: %s" % (ma, ", ".join(m["ma"] for m in liet_ke_mau())), 2)
    return doc_json(p)


class ThieuClip(Loi):
    pass


def xep_clip_vao_vai(mau, clips, gan=None):
    """Xếp clip vào vai của mẫu. QUY TẮC (ghi ở SKILL.md):
    1) Clip do `gan` chỉ định (vai=clip) vào đúng vai đó, vai đó luôn được giữ.
    2) Các clip còn lại đi theo thứ tự (thứ tự tệp, hoặc thứ tự danh sách của người dùng) vào các vai còn lại, theo thứ tự vai trong mẫu.
    3) THIẾU clip: vai có uu_tien lớn nhất (ít quan trọng nhất) bị bỏ trước; cảnh mở và cảnh kết có uu_tien nhỏ nhất nên bị bỏ sau cùng.
       Mỗi vai giữ lại có đúng một clip. Số cảnh dưới `toi_thieu_clip` thì DỪNG (ThieuClip), không tự lặp clip.
    4) THỪA clip: các vai có `nhan_them` nhận thêm cảnh (theo thứ tự vai, mỗi vai tối đa `nhan_them` cảnh thêm). Hết chỗ thì clip thừa
       KHÔNG được dùng và được liệt kê.
    Trả (danh sách cảnh [{vai, ban_sao, file}], ghi_chu [str], clip_thua [Path], vai_bo [ten vai])."""
    gan = gan or {}
    vai = mau["vai"]
    ids = [v["id"] for v in vai]
    for k in gan:
        if k not in ids:
            raise Loi("Mẫu '%s' không có vai '%s'. Vai có: %s" % (mau["ma"], k, ", ".join(ids)), 2)
    da_gan = set(str(p) for p in gan.values())
    tu_do = [c for c in clips if str(c) not in da_gan]
    chua_gan = [v for v in vai if v["id"] not in gan]
    giu_n = min(len(tu_do), len(chua_gan))
    chon = sorted(chua_gan, key=lambda v: v["uu_tien"])[:giu_n]
    chon_ids = {v["id"] for v in chon}
    vai_bo = [v["ten"] for v in chua_gan if v["id"] not in chon_ids]
    con_du = len(tu_do) - giu_n
    them = {}
    for v in vai:
        if v["id"] in gan or v["id"] in chon_ids:
            t = min(int(v.get("nhan_them", 0)), con_du)
            if t > 0:
                them[v["id"]] = t
                con_du -= t
    thua = tu_do[len(tu_do) - con_du:] if con_du > 0 else []
    dung = tu_do[: len(tu_do) - len(thua)]
    seq = []
    for v in vai:
        if v["id"] in gan or v["id"] in chon_ids:
            seq.append((v, 0))
            for e in range(them.get(v["id"], 0)):
                seq.append((v, e + 1))
    if len(seq) < mau["toi_thieu_clip"]:
        raise ThieuClip("Mẫu '%s' cần ít nhất %d clip (cảnh mở, kết và các cảnh giữa), nhưng chỉ xếp được %d cảnh từ %d clip. "
                        "Cách xử lý: thêm clip, hoặc chọn mẫu ít cảnh hơn (ví dụ truoc-sau cần 2 clip). Máy không tự lặp một clip cho nhiều cảnh."
                        % (mau["ma"], mau["toi_thieu_clip"], len(seq), len(clips)), 3)
    it = iter(dung)
    canh = []
    for v, e in seq:
        if v["id"] in gan and e == 0:
            f = gan[v["id"]]
        else:
            f = next(it)
        canh.append({"vai": v, "ban_sao": e, "file": f})
    ghi = []
    if vai_bo:
        ghi.append("THIẾU CLIP: đã bỏ vai %s (vai ít quan trọng nhất bỏ trước)." % ", ".join(vai_bo))
    if them:
        ghi.append("THỪA CLIP: đã thêm cảnh cho vai %s." % ", ".join("%s (+%d)" % (next(v["ten"] for v in vai if v["id"] == k), n) for k, n in them.items()))
    if thua:
        ghi.append("CLIP THỪA, KHÔNG DÙNG (mẫu hết chỗ): %s." % ", ".join(Path(p).name for p in thua))
    return canh, ghi, thua, vai_bo


def tao_canh_nhap(canh_xep, info_clip):
    """Từ kết quả xếp clip, dựng danh sách cảnh của phiếu nháp. Chữ để TRỐNG, chỉ có gợi ý."""
    ra = []
    for k in canh_xep:
        v, e, f = k["vai"], k["ban_sao"], k["file"]
        inf = info_clip.get(str(f), {})
        dai = float(inf.get("giay") or 0)
        lo, hi = v["giay"]
        ghi = []
        den = None
        if dai > 0:
            den = round(min(dai, hi), 1)
            if dai < lo:
                ghi.append("clip ngắn hơn gợi ý của vai (%.1f giây, gợi ý %d đến %d giây): dùng cả clip" % (dai, lo, hi))
            elif dai > hi + 0.05:
                ghi.append("clip dài %.1f giây: máy lấy từ giây 0 đến giây %.1f (nhìn lưới, đoạn hay nằm chỗ khác thì dùng lệnh cat)" % (dai, hi))
        ra.append({
            "id": v["id"] if e == 0 else "%s-%d" % (v["id"], e + 1),
            "vai": v["id"],
            "ten_vai": v["ten"] if e == 0 else "%s (%d)" % (v["ten"], e + 1),
            "mo_ta_vai": v["mo_ta"],
            "file": str(f), "tu": 0, "den": den, "giay_goi_y": v["giay"],
            "xoay": "khong", "xoay_xac_nhan": False, "giu_tieng": True,
            "chu_chinh": "", "chu_phu": "",
            "yeu_cau_chu_chinh": v["chu_chinh"]["che_do"], "yeu_cau_chu_phu": v["chu_phu"]["che_do"],
            "goi_y_chu_chinh": v["chu_chinh"]["goi_y"], "goi_y_chu_phu": v["chu_phu"]["goi_y"],
            "toi_da_chu_chinh": v["chu_chinh"].get("toi_da_ky_tu", 0), "toi_da_chu_phu": v["chu_phu"].get("toi_da_ky_tu", 0),
            "bo_chu_chinh": False, "bo_chu_phu": False,
            "ghi_chu": ghi,
        })
    return ra


# ------------------------------------------------------------------ chữ giữ chỗ
GIU_CHO = re.compile(r"(<<|>>|\[\[|\]\]|\{\{|\}\}|\.\.\.|…|\bx{3,}\b|lorem|\(chưa điền\)|giữ chỗ|viết (gì|chữ) ở đây)", re.I)


def la_chu_giu_cho(chu, goi_y):
    s = (chu or "").strip()
    if not s:
        return False
    if goi_y and s.lower() == goi_y.strip().lower():
        return True
    return bool(GIU_CHO.search(s))


def khoa_dung(phieu_dung, nhap):
    """Mã băm quyết định có phải dựng lại không: phiếu đưa cho dung.py và dấu (cỡ, giờ sửa) của mọi tệp đầu vào."""
    h = hashlib.sha256()
    h.update(json.dumps(phieu_dung, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    ds = [c["file"] for c in nhap["canh"]]
    if (nhap.get("nhac") or {}).get("file"):
        ds.append(nhap["nhac"]["file"])
    if nhap.get("phu_de"):
        ds.append(nhap["phu_de"])
    for p in ds:
        try:
            k = khoa_tep(p)
            h.update(("%s|%d|%d" % (Path(p).name, k["size"], k["mtime_ns"])).encode("utf-8"))
        except OSError:
            h.update(("%s|thieu" % p).encode("utf-8"))
    return h.hexdigest()[:20]
