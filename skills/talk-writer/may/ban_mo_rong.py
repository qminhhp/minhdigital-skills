# -*- coding: utf-8 -*-
"""Phần dùng chung của các lệnh mở rộng (slide ảnh, video tập nói, bộ mẫu).
Không chạy trực tiếp. Chỉ dùng thư viện chuẩn; Pillow chỉ nạp khi cần vẽ."""
import sys
sys.dont_write_bytecode = True
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import importlib.util
import os
import re
import shutil
import subprocess
from pathlib import Path

W, H = 1920, 1080
WPM = 140            # cùng nhịp với cham_bai.py và xem_bai.py
MAX_TU_SLIDE = 7
LE_AN_TOAN = (100, 100, 1820, 850)   # vùng chữ slide phải nằm trọn trong khung này (x0, y0, x1, y1)
HOP_CHU = (160, 140, 1760, 820)      # hộp để xếp chữ slide

# Bảng màu nền trơn (mỗi phần của bài lấy một màu theo vòng). Chữ trắng, đều là màu tối.
BANG_MAU = {
    "xanh-dem": ["#14213d", "#1d3557", "#22577a", "#264653", "#2b2d42"],
    "rung": ["#1b4332", "#2d6a4f", "#184e3c", "#2f4858", "#1f3d2b"],
    "tim-dat": ["#3c1a4a", "#4a2c6d", "#2f2a58", "#5a2a52", "#33264d"],
    "cam-dat": ["#5c2a1a", "#7a3b1d", "#8a4b2a", "#4a2f1f", "#6b3a2a"],
    "xam-than": ["#1f2933", "#2d3742", "#3b4754", "#252b33", "#323d49"],
}
BANG_MAU_MAC_DINH = "xanh-dem"

FONT_UNG_VIEN = [
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Tahoma Bold.ttf",
    "/System/Library/Fonts/Supplemental/Verdana Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "~/Library/Fonts/BeVietnamPro-Bold.ttf",
    "~/Library/Fonts/NotoSans-Bold.ttf",
    # Windows
    "{WINDIR}/Fonts/segoeuib.ttf",
    "{WINDIR}/Fonts/arialbd.ttf",
    "{WINDIR}/Fonts/tahomabd.ttf",
    "{WINDIR}/Fonts/verdanab.ttf",
    "{WINDIR}/Fonts/calibrib.ttf",
    "{LOCALAPPDATA}/Microsoft/Windows/Fonts/BeVietnamPro-Bold.ttf",
    "{LOCALAPPDATA}/Microsoft/Windows/Fonts/NotoSans-Bold.ttf",
    # Linux
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
CHU_THU_DAU = "ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ"


def _nhay(x):
    x = str(x)
    return '"%s"' % x if (isinstance(x, str) and re.search(r"[\s/\\]", x)) else x


def lenh_python(script, *args):
    """Dòng lệnh đầy đủ chạy được nguyên văn từ thư mục nào cũng được: trình Python đang chạy (kể cả trong venv),
    đường dẫn tuyệt đối tới script, nháy kép quanh mọi đường dẫn."""
    return " ".join(['"%s"' % sys.executable, '"%s"' % (Path(__file__).resolve().parent / script)] + [_nhay(a) for a in args])


def lenh_pip(goi):
    """Lệnh cài gói vào đúng Python đang chạy."""
    return '"%s" -m pip install %s' % (sys.executable, goi)


class LoiPro(Exception):
    """Lỗi có thông báo tiếng Việt, in ra cho người dùng (không in traceback)."""


# ---------------------------------------------------------------- đọc kịch bản

def nap(duong):
    p = Path(duong).resolve()
    if not p.exists():
        raise LoiPro("Không thấy file kịch bản: %s" % duong)
    spec = importlib.util.spec_from_file_location("noidung_mo_rong", str(p))
    m = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(m)
    except Exception as e:
        raise LoiPro("Không đọc được kịch bản %s: %s: %s" % (p.name, type(e).__name__, e))
    if not hasattr(m, "SECTIONS"):
        raise LoiPro("Kịch bản %s không có biến SECTIONS (xem định dạng ở may/noidung-mau.py)." % p.name)
    return m


def so_tu(s):
    return len(re.findall(r"\w+", s))


def phang(blocks):
    """Dàn phẳng các khối, kể cả khối con trong game (giống cham_bai.py)."""
    for b in blocks:
        if b[0] == "game":
            yield ("game_bat_dau", b[1], None)
            yield from phang(b[2])
        else:
            yield (b[0], b[1], b[2] if len(b) > 2 else None)


def danh_sach_slide(m):
    """[(stt, chỉ số phần, id phần, tên phần, khoá, chữ, mô tả hình)] theo thứ tự trong kịch bản."""
    ra, stt = [], 0
    for i, s in enumerate(m.SECTIONS):
        for (k, c, mt) in s.get("slides", []):
            stt += 1
            ra.append(dict(stt=stt, phan=i, phan_id=s.get("id", "p%d" % i), phan_ten=s.get("title", ""), khoa=k, chu=c, mo_ta=mt))
    return ra


def slide_duoc_bat(m):
    """Khoá slide được bật bằng {s:khoá} trong các khối stage, theo thứ tự xuất hiện."""
    ra = []
    for s in m.SECTIONS:
        for k, x, t in phang(s["blocks"]):
            if k == "stage":
                for g in re.findall(r"\{s:(\w+)\}", x):
                    ra.append(g)
    return ra


def ten_an_toan(s):
    """Tên tệp chạy được trên Windows và Mac: thay ký tự cấm bằng dấu gạch dưới."""
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", str(s)).strip(" .")
    return s or "_"


def bang_slide_md(m):
    """Danh sách slide dạng Markdown (dùng cho bộ mẫu)."""
    dong = ["# Danh sách slide", "",
            "Mỗi dòng: số thứ tự, khoá (tên tệp ảnh nền là `anh/<khoá>.png`), chữ trên slide, mô tả hình.", "",
            "| # | Phần | Khoá | Chữ trên slide | Mô tả hình |", "|---|---|---|---|---|"]
    for d in danh_sach_slide(m):
        dong.append("| %d | %s | %s | %s | %s |" % (d["stt"], d["phan_ten"].replace("|", "/"), d["khoa"], d["chu"].replace("|", "/"), d["mo_ta"].replace("|", "/")))
    return "\n".join(dong) + "\n"


# ---------------------------------------------------------------- màu

def hex_sang_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise LoiPro("Màu không đúng dạng #rrggbb: %r" % h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def doc_bang_mau(ten):
    """Tên bảng màu có sẵn, hoặc danh sách mã màu cách nhau dấu phẩy ("#112233,#334455")."""
    ten = (ten or BANG_MAU_MAC_DINH).strip()
    if ten in BANG_MAU:
        return [hex_sang_rgb(h) for h in BANG_MAU[ten]]
    if "#" in ten or "," in ten:
        return [hex_sang_rgb(h) for h in ten.split(",") if h.strip()]
    raise LoiPro("Không có bảng màu %r. Có sẵn: %s; hoặc đưa mã màu: \"#14213d,#1d3557\"." % (ten, ", ".join(BANG_MAU)))


def do_sang(rgb):
    def k(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (k(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def mau_chu_tren(rgb):
    """Chọn trắng hay gần đen cho chữ đọc rõ nhất trên nền rgb."""
    lb = do_sang(rgb)
    tuong_phan_trang = 1.05 / (lb + 0.05)
    tuong_phan_den = (lb + 0.05) / (do_sang((17, 17, 17)) + 0.05)
    return (255, 255, 255) if tuong_phan_trang >= tuong_phan_den else (17, 17, 17)


# ---------------------------------------------------------------- phông chữ

def _hinh_chu(ImageFont, Image, ImageDraw, f, ch):
    im = Image.new("L", (160, 160), 0)
    ImageDraw.Draw(im).text((10, 10), ch, font=f, fill=255)
    return im.tobytes(), im.getbbox()


def co_du_dau(duong):
    """True nếu phông vẽ được đủ chữ tiếng Việt (chữ thiếu thường vẽ ra ô vuông mà không báo lỗi)."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        f = ImageFont.truetype(str(duong), 48)
    except Exception:
        return False
    khung_trong, _ = _hinh_chu(ImageFont, Image, ImageDraw, f, "\uffff")
    for ch in CHU_THU_DAU:
        b, bb = _hinh_chu(ImageFont, Image, ImageDraw, f, ch)
        if bb is None or b == khung_trong:
            return False
    return True


def tim_font(font=None):
    """Trả về (đường dẫn, ghi chú). Không tìm được phông đủ dấu thì ném LoiPro nói rõ."""
    chi_dinh = font or os.environ.get("FONT_CHU")
    if chi_dinh:
        nguon = "--font" if font else "biến FONT_CHU"
        if not os.path.exists(chi_dinh):
            raise LoiPro("Không thấy phông chữ bạn chỉ định (%s): %s" % (nguon, chi_dinh))
        if not co_du_dau(chi_dinh):
            raise LoiPro("Phông chữ bạn chỉ định (%s) thiếu dấu tiếng Việt hoặc không mở được: %s. "
                         "Dùng Be Vietnam Pro hoặc Noto Sans." % (nguon, chi_dinh))
        return chi_dinh, "%s: %s" % (nguon, chi_dinh)
    windir = os.environ.get("WINDIR", "C:/Windows")
    local = os.environ.get("LOCALAPPDATA", "")
    thieu_dau = []
    for u in FONT_UNG_VIEN:
        if "{LOCALAPPDATA}" in u and not local:
            continue
        u = os.path.expanduser(u.replace("{WINDIR}", windir).replace("{LOCALAPPDATA}", local))
        if os.path.exists(u):
            if co_du_dau(u):
                return u, "hệ thống: %s" % u
            thieu_dau.append(u)
    msg = "Không tìm thấy phông chữ có đủ dấu tiếng Việt trên máy này."
    if thieu_dau:
        msg += " Đã thấy nhưng thiếu dấu: " + "; ".join(thieu_dau[:3]) + "."
    msg += (" Cách xử lý: tải phông Be Vietnam Pro hoặc Noto Sans (Google Fonts, miễn phí), rồi chạy lại với "
            "--font \"đường/dẫn/BeVietnamPro-Bold.ttf\" (hoặc đặt biến môi trường FONT_CHU).")
    raise LoiPro(msg)


# ---------------------------------------------------------------- ffmpeg

def tim_bin(ten):
    """Tìm ffmpeg/ffprobe: biến môi trường FFMPEG/FFPROBE (đường dẫn đầy đủ), PATH, hoặc cạnh ffmpeg."""
    env = os.environ.get(ten.upper())
    if env and os.path.exists(env):
        return env
    p = shutil.which(ten)
    if p:
        return p
    ff = os.environ.get("FFMPEG")
    if ff:
        cand = Path(ff).with_name(ten + (".exe" if os.name == "nt" else ""))
        if cand.exists():
            return str(cand)
    return None


GOI_Y_FFMPEG = ("Cài ffmpeg: Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg "
                "(mở lại cửa sổ lệnh sau khi cài), hoặc đặt biến môi trường FFMPEG và FFPROBE trỏ tới file .exe.")


def chay(lenh, han, ten="lệnh"):
    """Chạy một lệnh có hạn giờ cứng; quá hạn thì giết lệnh. Trả về CompletedProcess."""
    try:
        r = subprocess.run([str(x) for x in lenh], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=han)
    except subprocess.TimeoutExpired:
        raise LoiPro("Quá hạn %d giây, đã dừng: %s" % (han, ten))
    except FileNotFoundError:
        raise LoiPro("Không chạy được %s (thiếu chương trình). %s" % (ten, GOI_Y_FFMPEG))
    if r.returncode:
        raise LoiPro("Lỗi %s (mã %d):\n%s" % (ten, r.returncode, (r.stderr or "")[-1200:]))
    return r


def do_dai_giay(ffprobe, tep):
    r = chay([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(tep)], 60, "ffprobe")
    try:
        return float(r.stdout.strip().splitlines()[0])
    except Exception:
        raise LoiPro("Không đo được độ dài của %s" % tep)
