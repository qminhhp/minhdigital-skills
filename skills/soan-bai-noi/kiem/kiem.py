# -*- coding: utf-8 -*-
"""Bộ kiểm của skill soan-bai-noi. Một lệnh, không tham số bắt buộc:

    python3 kiem/kiem.py            (Windows: python kiem\\kiem.py)
    python3 kiem/kiem.py --json ket-qua.json --giu

Chạy THẬT từng tính năng trên dữ liệu trong vi-du/ và mau/, ghi vào thư mục tạm, rồi mở kết quả ra kiểm nội dung.
Mỗi tính năng một dòng: ĐẠT / CHƯA ĐẠT / BỎ QUA (thiếu thứ bên ngoài). Mã thoát 0 khi không có CHƯA ĐẠT.
Cần: Pillow (P1, P2); ffmpeg, ffprobe, thư viện edge-tts và mạng (P2). Thiếu thì dòng đó là BỎ QUA."""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
MAY = GOC / "may"
sys.path.insert(0, str(MAY))
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
KET_QUA = []


class BoQua(Exception):
    pass


class Hong(Exception):
    pass


def chay(lenh, han=120, cwd=None, env=None):
    """Chạy lệnh con có hạn giờ. Trả về (mã thoát, stdout+stderr)."""
    try:
        r = subprocess.run([str(x) for x in lenh], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=han, env=env or ENV, cwd=str(cwd) if cwd else None)
    except subprocess.TimeoutExpired:
        raise Hong("quá hạn %d giây: %s" % (han, " ".join(str(x) for x in lenh[:3])))
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def py(script, *args, han=120, cwd=None, env=None):
    return chay([sys.executable, MAY / script, *args], han, cwd, env)


def can(dk, msg):
    if not dk:
        raise Hong(msg)


def co_pillow():
    return importlib.util.find_spec("PIL") is not None


def tim(ten):
    import ban_mo_rong as bp
    return bp.tim_bin(ten)


def doc_py(duong):
    spec = importlib.util.spec_from_file_location("kb_kiem_%d" % abs(hash(str(duong))), str(duong))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ghi(ma, ten, kq, ly_do=""):
    nhan = {"ĐẠT": "ĐẠT       ", "CHƯA ĐẠT": "CHƯA ĐẠT  ", "BỎ QUA": "BỎ QUA   "}[kq]
    dong = "%s%s %s" % (nhan, ma, ten)
    if kq != "ĐẠT" and ly_do:
        dong += (": " + ly_do.replace("\n", " ")[:300]) if kq != "BỎ QUA" else (": thiếu " + ly_do)
    print(dong, flush=True)
    KET_QUA.append(dict(ma=ma, ten=ten, ket_qua=kq, ly_do=ly_do, he_dieu_hanh=platform.system() + " " + platform.release()))


def chay_kiem(ma, ten, ham, *a):
    try:
        ham(*a)
        ghi(ma, ten, "ĐẠT")
    except BoQua as e:
        ghi(ma, ten, "BỎ QUA", str(e))
    except Hong as e:
        ghi(ma, ten, "CHƯA ĐẠT", str(e))
    except Exception as e:  # lỗi bất ngờ cũng phải hiện, không nuốt
        ghi(ma, ten, "CHƯA ĐẠT", "%s: %s" % (type(e).__name__, e))


# ---------------------------------------------------------------- dữ liệu dùng chung

def tieu_de_ky_thuat():
    """Tên 52 kỹ thuật trong hộp đồ nghề (phần tiếng Việt trước dấu ngoặc cuối của dòng tiêu đề ###)."""
    ra = {}
    for tep in ("do-nghe-1.md", "do-nghe-2.md"):
        for dong in (GOC / "tham-khao" / tep).read_text(encoding="utf-8").splitlines():
            m = re.match(r"^### (\d+)\.\s+(.*)$", dong)
            if m:
                ten = m.group(2).strip()
                ten = ten.rsplit(" (", 1)[0] if ten.endswith(")") and " (" in ten else ten
                ra[int(m.group(1))] = ten
    return ra


def chuan(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def thu_muc_mau(tmp, ten):
    d = tmp / ten
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- L: phần cơ bản (chấm, trang đọc, hộp đồ nghề)

def kiem_L1(tmp):
    d = thu_muc_mau(tmp, "l1")
    shutil.copyfile(GOC / "vi-du" / "kich-ban-thu.py", d / "noidung.py")
    rc, out = py("cham_bai.py", d / "noidung.py", "--che-do", "thuyet-trinh", "--phut", "4")
    can(rc == 0 and "Kết quả: ĐẠT" in out, "máy chấm không ĐẠT với ví dụ cơ bản (mã %d): %s" % (rc, out[-200:]))
    can(out.count("khung ") >= 3 and "Mở đầu" in out and "Ba việc nhờ AI làm ngay" in out, "bảng chấm thiếu thời lượng từng phần")
    # bắt lỗi: bật slide không tồn tại phải bị chặn
    xau = (d / "noidung.py").read_text(encoding="utf-8").replace("{s:ba}", "{s:khong_co_slide_nay}")
    (d / "xau.py").write_text(xau, encoding="utf-8")
    rc2, out2 = py("cham_bai.py", d / "xau.py", "--che-do", "thuyet-trinh", "--phut", "4")
    can(rc2 == 2 and "khong_co_slide_nay" in out2 and "CHƯA ĐẠT" in out2, "máy chấm không bắt được slide không tồn tại (mã %d)" % rc2)


def kiem_L2(tmp):
    d = thu_muc_mau(tmp, "l2")
    shutil.copyfile(GOC / "vi-du" / "kich-ban-thu.py", d / "noidung.py")
    rc, out = py("xem_bai.py", d / "noidung.py")
    can(rc == 0, "xem_bai.py lỗi (mã %d): %s" % (rc, out[-200:]))
    h = d / "bai-noi.html"
    can(h.exists(), "không có bai-noi.html")
    t = h.read_text(encoding="utf-8")
    can(t.count("<section>") == 4, "trang đọc phải có 3 phần cộng phần dư giờ, thấy %d" % t.count("<section>"))
    can("Ba việc nhờ AI làm ngay" in t and 'class="hoc"' in t and 'class="fill"' in t, "trang đọc thiếu tiêu đề phần, câu học thuộc hoặc ô điền")


def kiem_L3(tmp):
    ds = tieu_de_ky_thuat()
    can(sorted(ds) == list(range(1, 53)), "hộp đồ nghề phải đủ kỹ thuật 1 đến 52, thấy %d mục" % len(ds))


# ---------------------------------------------------------------- P1: slide ảnh

def doc_png(p):
    from PIL import Image
    return Image.open(p).convert("RGB")


def kiem_P1(tmp):
    if not co_pillow():
        raise BoQua("thư viện Pillow (python3 -m pip install pillow)")
    from PIL import Image, ImageDraw, ImageFont
    d = thu_muc_mau(tmp, "p1")
    shutil.copyfile(GOC / "vi-du" / "kich-ban-thu.py", d / "noidung.py")
    (d / "anh").mkdir(exist_ok=True)
    for f in (GOC / "vi-du" / "anh").iterdir():
        shutil.copyfile(f, d / "anh" / f.name)
    rc, out = py("tao_slide_anh.py", d / "noidung.py", cwd=d)
    if rc == 3:
        raise BoQua("phông chữ có đủ dấu tiếng Việt (%s)" % out.strip()[:120])
    can(rc == 0, "tao_slide_anh.py mã %d: %s" % (rc, out[-300:]))
    sl = d / "slide"
    pngs = sorted(p.name for p in sl.glob("*.png"))
    can(len(pngs) == 3, "cần 3 ảnh, thấy %d: %s" % (len(pngs), pngs))
    for n in pngs:
        im = doc_png(sl / n)
        can(im.size == (1920, 1080), "%s sai kích thước %s" % (n, im.size))
    # slide 1 có ảnh nền (đã cắt + phủ tối), slide 2 nền trơn đúng màu bảng màu
    import ban_mo_rong as bp
    mau = bp.doc_bang_mau(None)
    a1, a2, a3 = (doc_png(sl / n) for n in pngs)
    can(a2.getpixel((5, 5)) == mau[1], "slide 2 phải nền trơn %s, thấy %s" % (mau[1], a2.getpixel((5, 5))))
    can(a1.getpixel((5, 5)) != mau[0] and len(a1.resize((64, 36)).getcolors(maxcolors=5000) or []) > 200, "slide 1 phải lấy ảnh nền của người dùng")
    can(sum(a1.getpixel((5, 5))) < 3 * 150, "slide 1 chưa được phủ lớp tối")
    can(a3.getpixel((5, 5)) != mau[2], "slide 3 (ảnh vuông) phải được cắt vừa khung làm nền")
    # mô tả hình chỉ cho slide thiếu ảnh
    md = (sl / "mo-ta-hinh.md").read_text(encoding="utf-8")
    can("02. ba" in md and "01. mo" not in md and "03. ket" not in md, "mo-ta-hinh.md phải chỉ liệt kê slide `ba` (slide thiếu ảnh)")
    can("không có chữ, không logo" in md.lower() and "Ba biểu tượng đơn giản" in md, "mo-ta-hinh.md thiếu câu nhờ vẽ đúng chuẩn")
    # máy kiểm độc lập
    rc, out = py("kiem_slide.py", d / "noidung.py", sl)
    can(rc == 0 and "Kết quả kiểm slide: ĐẠT" in out, "kiem_slide.py mã %d: %s" % (rc, out[-200:]))
    # chữ quá 7 từ: cảnh báo nhưng vẫn vẽ, vẫn không tràn
    dai = (d / "noidung.py").read_text(encoding="utf-8").replace(
        '"Chép. Soát. Soạn.", "Ba biểu tượng', '"Chép soát soạn rồi gửi đi cho người nhận xem ngay", "Ba biểu tượng')
    (d / "dai.py").write_text(dai, encoding="utf-8")
    rc, out = py("tao_slide_anh.py", d / "dai.py", "--ra", d / "slide-dai", cwd=d)
    can(rc == 0 and "CẢNH BÁO" in out and "tối đa 7 từ" in out, "chữ quá 7 từ phải bị cảnh báo, mã %d: %s" % (rc, out[-300:]))
    # bắt lỗi 1: thiếu một ảnh
    h1 = tmp / "p1-hong1"
    shutil.copytree(sl, h1)
    (h1 / "02-ba.png").unlink()
    rc, out = py("kiem_slide.py", d / "noidung.py", h1)
    can(rc == 2 and "Thiếu" in out, "kiem_slide phải báo thiếu ảnh (mã %d)" % rc)
    # bắt lỗi 2: chữ tràn ra mép (vẽ chữ to sát mép trái lên slide nền trơn)
    h2 = tmp / "p1-hong2"
    shutil.copytree(sl, h2)
    im = doc_png(h2 / "02-ba.png")
    f = ImageFont.truetype(json.loads((sl / "bo-cuc.json").read_text(encoding="utf-8"))["font"], 170)
    ImageDraw.Draw(im).text((0, 400), "Chép. Soát. Soạn. Chép. Soát.", font=f, fill=(255, 255, 255))
    im.save(h2 / "02-ba.png")
    rc, out = py("kiem_slide.py", d / "noidung.py", h2)
    can(rc == 2 and "tràn" in out, "kiem_slide phải bắt chữ tràn (mã %d): %s" % (rc, out[-200:]))
    # bắt lỗi 3: slide được bật nhưng không có ảnh (xoá khỏi bố cục giả lập: đổi tên khoá trong lời dẫn)
    xau = (d / "noidung.py").read_text(encoding="utf-8").replace("{s:ba}", "{s:chua_co}")
    (d / "xau.py").write_text(xau, encoding="utf-8")
    rc, out = py("kiem_slide.py", d / "xau.py", sl)
    can(rc == 2 and "chua_co" in out, "kiem_slide phải báo slide bật mà không có ảnh (mã %d)" % rc)
    # ngắt dòng: không dòng nào bắt đầu hoặc kết thúc bằng dấu ngăn
    nd = (d / "noidung.py").read_text(encoding="utf-8")
    nd = nd.replace('"Chép. Soát. Soạn.", "Ba biểu tượng', '"ĐANG LÀM · CHỜ · XONG", "Ba biểu tượng')
    nd = nd.replace('"Chép. Soát. Soạn.", "Ly cà phê', '"Dòng cuối: ai làm gì, khi nào", "Ly cà phê')
    (d / "ngat.py").write_text(nd, encoding="utf-8")
    rc, out = py("tao_slide_anh.py", d / "ngat.py", "--ra", d / "slide-ngat", cwd=d)
    can(rc == 0 and "Ngắt dòng: không dòng nào" in out, "ngắt dòng: mã %d: %s" % (rc, out[-300:]))
    bcn = json.loads((d / "slide-ngat" / "bo-cuc.json").read_text(encoding="utf-8"))
    dau = "·•|–—-+/→,"
    dong_ba = [x for x in bcn["slide"] if x["khoa"] == "ba"][0]["dong"]
    can(len(dong_ba) >= 1 and all(t.strip()[0] not in dau and t.strip()[-1] not in dau for t in dong_ba), "slide ĐANG LÀM · CHỜ · XONG bị ngắt xấu: %s" % dong_ba)
    can(" ".join(dong_ba).replace("·", "").split() == ["ĐANG", "LÀM", "CHỜ", "XONG"], "mất chữ khi ngắt dòng: %s" % dong_ba)
    for x in bcn["slide"]:
        for t in x["dong"]:
            can(t.strip()[0] not in dau and t.strip()[-1] not in dau, "slide %s có dòng bắt đầu hoặc kết thúc bằng dấu ngăn: %r" % (x["khoa"], t))
    # bắt lỗi: sửa tay bo-cuc.json để một dòng kết thúc bằng dấu ngăn
    h3 = tmp / "p1-hong3"
    shutil.copytree(d / "slide-ngat", h3)
    bcx = json.loads((h3 / "bo-cuc.json").read_text(encoding="utf-8"))
    for x in bcx["slide"]:
        if x["khoa"] == "ba":
            x["dong"] = ["ĐANG LÀM ·", "CHỜ · XONG"]
    (h3 / "bo-cuc.json").write_text(json.dumps(bcx, ensure_ascii=False), encoding="utf-8")
    rc, out = py("kiem_slide.py", d / "ngat.py", h3)
    can(rc == 2 and "dấu ngăn" in out, "kiem_slide phải bắt dòng kết thúc bằng dấu ngăn (mã %d): %s" % (rc, out[-200:]))
    # bài mẫu có slide ba cột: cũng không có dòng treo dấu ngăn
    g5 = thu_muc_mau(tmp, "p1-gt5")
    shutil.copyfile(GOC / "mau" / "gioi-thieu-5" / "noidung.py", g5 / "noidung.py")
    rc, out = py("tao_slide_anh.py", g5 / "noidung.py", cwd=g5)
    can(rc == 0, "P1 trên gioi-thieu-5 mã %d: %s" % (rc, out[-200:]))
    b5 = json.loads((g5 / "slide" / "bo-cuc.json").read_text(encoding="utf-8"))
    dong5 = [x for x in b5["slide"] if x["khoa"] == "ba_cot"][0]["dong"]
    can(all(t.strip()[0] not in dau and t.strip()[-1] not in dau for t in dong5), "slide ĐANG LÀM · CHỜ · XONG (bài mẫu) bị ngắt xấu: %s" % dong5)
    # ngắt dòng theo cụm: ưu tiên sau dấu kết câu; không cắt giữa cụm
    d30 = thu_muc_mau(tmp, "p1-d30")
    shutil.copyfile(GOC / "mau" / "dao-tao-30" / "noidung.py", d30 / "noidung.py")
    rc, out = py("tao_slide_anh.py", d30 / "noidung.py", cwd=d30)
    can(rc == 0, "P1 trên dao-tao-30 mã %d: %s" % (rc, out[-200:]))
    can("Có dấu kết câu ở giữa" not in out, "bài mẫu dao-tao-30 còn slide ngắt giữa cụm: %s" % out[-300:])
    b30 = {x["khoa"]: x["dong"] for x in json.loads((d30 / "slide" / "bo-cuc.json").read_text(encoding="utf-8"))["slide"]}
    can(b30["hua"] == ["Ba bước.", "Ba mươi phút."], "slide 'Ba bước. Ba mươi phút.' phải ngắt sau dấu chấm: %s" % b30["hua"])
    can(b30["nho_lai"] == ["Không nhìn slide.", "Ba bước?"], "slide 'Không nhìn slide. Ba bước?' phải ngắt sau dấu chấm: %s" % b30["nho_lai"])
    can(b5.get("slide") is not None and "Có dấu kết câu ở giữa" not in py("kiem_slide.py", g5 / "noidung.py", g5 / "slide")[1], "gioi-thieu-5 còn slide ngắt giữa cụm")
    w60 = thu_muc_mau(tmp, "p1-w60b")
    shutil.copyfile(GOC / "mau" / "workshop-60" / "noidung.py", w60 / "noidung.py")
    rc, out = py("tao_slide_anh.py", w60 / "noidung.py", cwd=w60)
    can(rc == 0 and "Có dấu kết câu ở giữa" not in out, "workshop-60 còn slide ngắt giữa cụm: %s" % out[-300:])
    # cảnh báo (không phải lỗi) khi dòng bị ngắt giữa cụm dù có dấu kết câu
    h4 = tmp / "p1-hong4"
    shutil.copytree(d30 / "slide", h4)
    bcy = json.loads((h4 / "bo-cuc.json").read_text(encoding="utf-8"))
    for x in bcy["slide"]:
        if x["khoa"] == "hua":
            x["dong"] = ["Ba bước. Ba", "mươi phút."]
    (h4 / "bo-cuc.json").write_text(json.dumps(bcy, ensure_ascii=False), encoding="utf-8")
    rc, out = py("kiem_slide.py", d30 / "noidung.py", h4)
    can("Có dấu kết câu ở giữa" in out and "hua" in out and "XEM" in out, "kiem_slide phải cảnh báo ngắt giữa cụm: %s" % out[-300:])
    can(rc == 0, "cảnh báo ngắt dòng không được làm kiem_slide thoát lỗi (mã %d)" % rc)
    # phông chỉ định sai phải báo rõ
    rc, out = py("tao_slide_anh.py", d / "noidung.py", "--ra", d / "slide-x", "--font", d / "khong-co.ttf", cwd=d)
    can(rc == 3 and "phông" in out, "phông sai phải báo rõ (mã %d): %s" % (rc, out[-200:]))
    # chạy trên bộ mẫu workshop 60 phút (20 slide, không ảnh nền)
    w = thu_muc_mau(tmp, "p1-workshop")
    shutil.copyfile(GOC / "mau" / "workshop-60" / "noidung.py", w / "noidung.py")
    rc, out = py("tao_slide_anh.py", w / "noidung.py", cwd=w)
    can(rc == 0, "P1 trên workshop-60 mã %d: %s" % (rc, out[-300:]))
    n = len(list((w / "slide").glob("*.png")))
    can(n == 20, "workshop-60 cần 20 ảnh, thấy %d" % n)
    can("Kết quả kiểm slide: ĐẠT" in out, "kiểm slide của workshop-60 không ĐẠT")
    md = (w / "slide" / "mo-ta-hinh.md").read_text(encoding="utf-8")
    can(md.count("- Câu nhờ vẽ:") == 20, "mo-ta-hinh.md của workshop-60 cần 20 câu mô tả, thấy %d" % md.count("- Câu nhờ vẽ:"))


# ---------------------------------------------------------------- P2: video tập nói

def do_dai(ffprobe, f):
    rc, out = chay([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], 60)
    return float(out.strip().splitlines()[0])


def kiem_dau_vao_video():
    if not co_pillow():
        raise BoQua("thư viện Pillow")
    ff, fp = tim("ffmpeg"), tim("ffprobe")
    if not ff or not fp:
        raise BoQua("ffmpeg/ffprobe")
    return ff, fp


def kiem_video_chung(tmp, ten, video, bao_cao, giong_dir_files, ff, fp, slide_png):
    """Kiểm độc lập video: kích thước, tiếng, thời lượng, đoạn câm, chữ và đồng hồ hiện lên."""
    rc, out = chay([fp, "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "csv=p=0", video], 60)
    can("video,1920,1080" in out, "video sai kích thước: %s" % out.strip().replace("\n", " "))
    can("audio" in out, "video không có đường tiếng")
    dv = do_dai(fp, video)
    tong = sum(do_dai(fp, f) for f in giong_dir_files)
    ky = tong + 0.6 * len(giong_dir_files)
    can(abs(dv - ky) <= max(1.5, 0.03 * ky), "thời lượng video %.1f giây, tổng giọng + lặng nối %.1f giây" % (dv, ky))
    rc, out = chay([ff, "-hide_banner", "-nostats", "-i", video, "-vn", "-af", "silencedetect=n=-45dB:d=3,volumedetect", "-f", "null", "-"], 300)
    can("silence_duration" not in out, "có đoạn câm từ 3 giây trở lên")
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", out)
    can(m and float(m.group(1)) > -50, "tiếng quá nhỏ hoặc im")
    # khung hình tại giây thứ 2: câu hoc ở dưới và đồng hồ ở góc phải trên
    from PIL import Image
    khung = tmp / (ten + "-khung.png")
    chay([ff, "-hide_banner", "-loglevel", "error", "-y", "-ss", "2", "-i", video, "-frames:v", "1", khung], 120)
    kv = Image.open(khung).convert("L")
    ks = Image.open(slide_png).convert("L")

    def sang(im, box):
        return im.crop(box).point(lambda v: 255 if v > 200 else 0).histogram()[255]
    can(sang(kv, (0, 880, 1920, 1050)) - sang(ks, (0, 880, 1920, 1050)) > 400, "không thấy chữ câu phải thuộc ở dưới màn hình")
    can(sang(kv, (1480, 20, 1920, 110)) - sang(ks, (1480, 20, 1920, 110)) > 100, "không thấy đồng hồ phút ở góc phải trên")
    return dv, ky


def kiem_fill(out, bc, m, so_phan):
    """Lệnh dựng video phải in và ghi báo cáo số khối fill bị bỏ qua (chỗ người nói tự kể)."""
    import ban_mo_rong as bp
    co_loi = [s for s in m.SECTIONS if any(k == "say" for k, x, t in bp.phang(s["blocks"]))][:so_phan]
    mong = sum(1 for s in co_loi for k, x, t in bp.phang(s["blocks"]) if k == "fill")
    can(bc.get("so_khoi_fill_bo_qua") == mong and len(bc.get("bo_qua_fill", [])) == mong, "báo cáo video phải ghi %d khối fill bị bỏ qua, thấy %s" % (mong, bc.get("so_khoi_fill_bo_qua")))
    if mong:
        can(("Bỏ qua %d khối fill (chỗ bạn tự kể)" % mong) in out, "lệnh phải in 'Bỏ qua %d khối fill (chỗ bạn tự kể)'" % mong)
        can("ngắn hơn bài thật" in out, "lệnh phải nói video ngắn hơn bài thật")


def kiem_P2(tmp):
    ff, fp = kiem_dau_vao_video()
    if importlib.util.find_spec("edge_tts") is None:
        raise BoQua("gói edge-tts (python3 -m pip install edge-tts)")
    d = thu_muc_mau(tmp, "p2")
    shutil.copyfile(GOC / "mau" / "gioi-thieu-5" / "noidung.py", d / "noidung.py")
    rc, out = py("dung_tap_noi.py", d / "noidung.py", "--thu", han=900, cwd=d)
    if rc == 4:
        raise BoQua("mạng hoặc dịch vụ giọng đọc (giọng máy cần mạng): " + out.strip().splitlines()[-1][:200])
    if rc == 3:
        raise BoQua(out.strip()[:200])
    can(rc == 0, "dung_tap_noi.py --thu mã %d: %s" % (rc, out[-400:]))
    ra = d / "tap-noi"
    video = ra / "tap-noi-thu.mp4"
    can(video.exists() and video.stat().st_size > 10000, "không có tap-noi-thu.mp4")
    bc = json.loads((ra / "bao-cao-video-thu.json").read_text(encoding="utf-8"))
    can(len(bc["phan"]) == 2 and [p["id"] for p in bc["phan"]] == ["mo", "bang"], "--thu phải dựng đúng 2 phần đầu, thấy %s" % [p["id"] for p in bc["phan"]])
    can(all(p["nguon_giong"].startswith("giọng máy") for p in bc["phan"]), "giọng phải do máy tạo")
    kiem_fill(out, bc, doc_py(d / "noidung.py"), 2)
    can(all(isinstance(p.get("so_lan_thu_giong"), int) and 1 <= p["so_lan_thu_giong"] <= 4 for p in bc["phan"]),
        "báo cáo phải ghi so_lan_thu_giong từ 1 đến 4: %s" % [p.get("so_lan_thu_giong") for p in bc["phan"]])
    can(("lần thử" in out) == any(p["so_lan_thu_giong"] > 1 for p in bc["phan"]), "dòng 'lần thử' chỉ được in khi có phần phải thử lại")
    giong = [ra / "giong" / (p["id"] + ".mp3") for p in bc["phan"]]
    can(all(g.exists() and g.stat().st_size > 2000 for g in giong), "thiếu tệp giọng đã tạo")
    can("Kết quả kiểm video: ĐẠT" in out, "máy kiểm video trong lệnh không ĐẠT: %s" % out[-300:])
    kiem_video_chung(tmp, "p2", video, ra / "bao-cao-video-thu.json", giong, ff, fp, d / "slide" / "01-mo.png")
    # không còn thư mục tạm
    can(not (ra / ".tam").exists(), "thư mục tạm .tam chưa được dọn")


def tao_tieng(ff, tep, giay):
    rc, out = chay([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=%s" % giay,
                    "-ar", "24000", "-ac", "1", tep], 120)
    can(rc == 0, "không tạo được tiếng thử: " + out[-200:])


def kiem_P2b(tmp):
    ff, fp = kiem_dau_vao_video()
    d = thu_muc_mau(tmp, "p2b")
    shutil.copyfile(GOC / "vi-du" / "kich-ban-thu.py", d / "noidung.py")
    g = d / "giong"
    g.mkdir()
    tao_tieng(ff, g / "mo.wav", 8)
    tao_tieng(ff, g / "than.wav", 10)
    rc, out = py("dung_tap_noi.py", d / "noidung.py", "--thu", "--giong", g, han=600, cwd=d)
    can(rc == 0, "dung_tap_noi.py với tệp giọng có sẵn mã %d: %s" % (rc, out[-400:]))
    ra = d / "tap-noi"
    bc = json.loads((ra / "bao-cao-video-thu.json").read_text(encoding="utf-8"))
    can([p["nguon_giong"] for p in bc["phan"]] == ["tệp có sẵn", "tệp có sẵn"], "phải dùng đúng tệp giọng của người dùng: %s" % bc["phan"])
    kiem_fill(out, bc, doc_py(d / "noidung.py"), 2)
    # dòng cảnh báo thời lượng ngay sau "Đã dựng:"
    dong = out.splitlines()
    i_dung = [i for i, x in enumerate(dong) if x.startswith("Đã dựng:")]
    can(i_dung and i_dung[0] + 1 < len(dong) and dong[i_dung[0] + 1].startswith("Lưu ý: video này dài"),
        "thiếu dòng 'Lưu ý: video này dài ...' ngay sau 'Đã dựng:': %s" % out[-400:])
    lu = dong[i_dung[0] + 1]
    can("1 khối fill" in lu and "theo kịch bản" in lu and "--thu" in lu and re.search(r"dài \d+ giây \(\d+ phút \d\d giây\)", lu),
        "dòng lưu ý thiếu số: %s" % lu)
    can([p.get("so_lan_thu_giong") for p in bc["phan"]] == [0, 0], "báo cáo phải ghi so_lan_thu_giong=0 cho tệp có sẵn: %s" % bc["phan"])
    # kịch bản không có khối fill thì không in dòng lưu ý
    nguon = (d / "noidung.py").read_text(encoding="utf-8")
    khong_fill = re.sub(r'^ *\("fill",.*\),[ \t]*\n', "", nguon, flags=re.M)
    can(khong_fill != nguon, "không bỏ được khối fill khỏi kịch bản thử")
    d3 = thu_muc_mau(tmp, "p2d")
    (d3 / "noidung.py").write_text(khong_fill, encoding="utf-8")
    rc, out3 = py("dung_tap_noi.py", d3 / "noidung.py", "--thu", "--giong", g, han=600, cwd=d3)
    can(rc == 0 and "Đã dựng:" in out3 and "Lưu ý: video này dài" not in out3, "kịch bản không có fill thì không được in dòng lưu ý (mã %d): %s" % (rc, out3[-300:]))
    can(sorted(x.name for x in g.iterdir()) == ["mo.wav", "than.wav"], "không được tạo thêm giọng máy khi đã có tệp")
    dv, ky = kiem_video_chung(tmp, "p2b", ra / "tap-noi-thu.mp4", ra / "bao-cao-video-thu.json", [g / "mo.wav", g / "than.wav"], ff, fp, d / "slide" / "01-mo.png")
    can(abs(dv - 19.2) < 1.5, "thời lượng %.1f giây, mong khoảng 19,2" % dv)
    # lỗi lấy giọng máy: báo rõ, giữ tệp giọng đã có, chỉ cách chạy lại và đường không cần mạng
    if importlib.util.find_spec("edge_tts") is not None:
        d2 = thu_muc_mau(tmp, "p2c")
        shutil.copyfile(GOC / "vi-du" / "kich-ban-thu.py", d2 / "noidung.py")
        g2 = d2 / "giong"
        g2.mkdir()
        tao_tieng(ff, g2 / "mo.wav", 6)
        rc, out = py("dung_tap_noi.py", d2 / "noidung.py", "--thu", "--giong", g2, "--giong-may", "vi-VN-KhongCoGiongNay", "--lan-thu", "2", han=300, cwd=d2)
        can(rc == 4, "lỗi lấy giọng phải thoát mã 4, thấy %d: %s" % (rc, out[-300:]))
        for cum in ("được giữ lại", "mo", "Chạy lại ĐÚNG lệnh cũ", "chỉ lấy tiếp phần còn thiếu", "Không cần mạng", "than.mp3"):
            can(cum in out, "câu báo lỗi giọng thiếu ý %r: %s" % (cum, out[-400:]))
        can((g2 / "mo.wav").exists(), "tệp giọng đã có phải được giữ lại")
        can("Giọng phần than: lần thử 2/2 (lỗi mạng:" in out, "mỗi lần thử hỏng phải in 'Giọng phần than: lần thử 2/2 (lỗi mạng: ...)': %s" % out[-500:])
    # bắt lỗi 1: báo cáo nói thời lượng khác xa thực tế
    sai = dict(bc, tong_ky_vong_s=bc["tong_ky_vong_s"] + 30)
    (tmp / "sai.json").write_text(json.dumps(sai), encoding="utf-8")
    rc, out = py("kiem_video.py", ra / "tap-noi-thu.mp4", tmp / "sai.json")
    can(rc == 2 and "lệch" in out, "kiem_video phải báo lệch thời lượng (mã %d): %s" % (rc, out[-200:]))
    # bắt lỗi 2: video có đoạn câm dài
    cam = tmp / "cam.mp4"
    rc0, o = chay([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1920x1080:d=6:r=10",
                   "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", cam], 120)
    can(rc0 == 0, "không tạo được video câm thử: " + o[-200:])
    (tmp / "cam.json").write_text(json.dumps(dict(tong_ky_vong_s=6.0)), encoding="utf-8")
    rc, out = py("kiem_video.py", cam, tmp / "cam.json")
    can(rc == 2 and "câm" in out, "kiem_video phải báo đoạn câm (mã %d): %s" % (rc, out[-200:]))
    # bắt lỗi 3: sai kích thước
    nho = tmp / "nho.mp4"
    chay([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=4", "-f", "lavfi", "-i",
          "color=c=blue:s=640x360:d=4:r=10", "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", nho], 120)
    (tmp / "nho.json").write_text(json.dumps(dict(tong_ky_vong_s=4.0)), encoding="utf-8")
    rc, out = py("kiem_video.py", nho, tmp / "nho.json")
    can(rc == 2 and "kích thước" in out, "kiem_video phải báo sai kích thước (mã %d): %s" % (rc, out[-200:]))
    # kịch bản có phần lấy giọng thiếu và không có mạng: lỗi phải rõ, không treo (thiếu tệp giọng + giọng máy không dùng được thì báo)
    # (không chạy ở đây vì phụ thuộc mạng; đã kiểm ở P2)


# ---------------------------------------------------------------- P3: ba bộ bài mẫu

BO = [("workshop-60", "bai-giang", 60), ("gioi-thieu-5", "thuyet-trinh", 5), ("dao-tao-30", "bai-giang", 30)]


def kiem_P3(tmp):
    import ban_mo_rong as bp
    ky_thuat = [chuan(v) for v in tieu_de_ky_thuat().values()]
    for ten, che_do, phut in BO:
        den = tmp / "p3" / ten
        rc, out = py("chep_mau.py", ten, "--den", den)
        can(rc == 0 and (den / "noidung.py").exists() and (den / "danh-sach-slide.md").exists(), "chep_mau.py %s mã %d: %s" % (ten, rc, out[-200:]))
        # dòng gợi ý lệnh phải chạy được nguyên văn (trình Python đang chạy, đường dẫn tuyệt đối có nháy kép)
        goi_y = [x.strip() for x in out.splitlines() if x.startswith("  ") and "cham_bai.py" in x]
        can(len(goi_y) == 1 and goi_y[0].startswith('"%s" "%s"' % (sys.executable, MAY / "cham_bai.py")), "gợi ý lệnh chấm phải dùng sys.executable và đường dẫn tuyệt đối: %s" % goi_y)
        can("python3 may/" not in out, "còn gợi ý lệnh kiểu python3 may/: %s" % out[-300:])
        rc_g = subprocess.run(goi_y[0], shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, env=ENV, cwd=str(tmp))
        can(rc_g.returncode == 0 and "Kết quả: ĐẠT" in rc_g.stdout, "chạy nguyên văn gợi ý lệnh chấm không được (mã %d): %s" % (rc_g.returncode, (rc_g.stdout + rc_g.stderr)[-200:]))
        if co_pillow():
            gs = [x.strip() for x in out.splitlines() if x.startswith("  ") and "tao_slide_anh.py" in x]
            can(len(gs) == 1, "thiếu gợi ý lệnh làm slide")
            rc_g = subprocess.run(gs[0], shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, env=ENV, cwd=str(tmp))
            can(rc_g.returncode in (0,) and (den / "slide" / "bo-cuc.json").exists(), "chạy nguyên văn gợi ý lệnh làm slide không được (mã %d): %s" % (rc_g.returncode, (rc_g.stdout + rc_g.stderr)[-200:]))
        # không ghi đè
        (den / "noidung.py").write_text((den / "noidung.py").read_text(encoding="utf-8") + "\n# sửa tay\n", encoding="utf-8")
        rc, out = py("chep_mau.py", ten, "--den", den)
        can(rc == 1 and "Không ghi đè" in out and "# sửa tay" in (den / "noidung.py").read_text(encoding="utf-8"), "chep_mau.py phải từ chối ghi đè %s" % ten)
        # máy chấm
        rc, out = py("cham_bai.py", den / "noidung.py", "--che-do", che_do, "--phut", str(phut))
        can(rc == 0 and "Kết quả: ĐẠT" in out, "bộ %s không ĐẠT ở máy chấm (mã %d): %s" % (ten, rc, out[-300:]))
        can(re.search(r"Kết quả: ĐẠT \(0 lỗi cứng, 0 cảnh báo\)", out), "bộ %s còn cảnh báo: %s" % (ten, [x for x in out.splitlines() if x.startswith("XEM")][:3]))
        # kịch bản thật: techs đúng tên hộp đồ nghề, có fill, slide khớp danh sách
        m = doc_py(den / "noidung.py")
        for s in m.SECTIONS:
            can(len(s["techs"]) >= 3, "bộ %s, phần %s ghi dưới 3 kỹ thuật" % (ten, s["id"]))
            for t in s["techs"]:
                can(any(chuan(t).startswith(k) for k in ky_thuat), "bộ %s, kỹ thuật không có trong hộp đồ nghề: %s" % (ten, t[:60]))
        n_fill = sum(1 for s in m.SECTIONS for k, x, t in bp.phang(s["blocks"]) if k == "fill")
        can(n_fill >= 1, "bộ %s không có khối fill cho chuyện thật của người nói" % ten)
        can((den / "danh-sach-slide.md").read_text(encoding="utf-8") == bp.bang_slide_md(m), "danh-sach-slide.md của %s không khớp kịch bản" % ten)
        # bài giảng 60 phút: nhịp tương tác không quá 8 phút (máy chấm đã kiểm), thêm ràng buộc: có phần dừng/tương tác ghi rõ
        can(sum(s.get("extra", 0) for s in m.SECTIONS) > 0, "bộ %s chưa ghi thời gian dừng/tương tác" % ten)
    # mô tả bộ mẫu không nhắc tên người hay công ty thật: kiểm nhanh bằng danh sách cấm ở bước grep cuối, không ở đây


def kiem_P3b(tmp):
    """Hai bài trong cùng một thư mục làm việc không đè lên nhau."""
    if not co_pillow():
        raise BoQua("thư viện Pillow")
    ff, fp = tim("ffmpeg"), tim("ffprobe")
    if not ff or not fp:
        raise BoQua("ffmpeg/ffprobe")
    w = thu_muc_mau(tmp, "p3b")          # thư mục làm việc dùng chung
    for ten in ("gioi-thieu-5", "dao-tao-30"):
        rc, out = py("chep_mau.py", ten, cwd=w)      # không có --den: mặc định bai-noi/<tên mẫu>
        can(rc == 0 and (w / "bai-noi" / ten / "noidung.py").exists(), "chep_mau.py %s (mặc định) mã %d: %s" % (ten, rc, out[-200:]))
    can(sorted(p.name for p in (w / "bai-noi").iterdir()) == ["dao-tao-30", "gioi-thieu-5"], "bai-noi/ chỉ được có hai thư mục bài")
    a, b = w / "bai-noi" / "gioi-thieu-5", w / "bai-noi" / "dao-tao-30"
    # ảnh nền chỉ của bài thứ nhất
    (a / "anh").mkdir()
    shutil.copyfile(GOC / "vi-du" / "anh" / "mo.jpg", a / "anh" / "mo.jpg")
    for x in (a, b):
        rc, out = py("tao_slide_anh.py", x / "noidung.py", cwd=w)
        can(rc == 0, "tao_slide_anh.py %s mã %d: %s" % (x.name, rc, out[-200:]))
    na, nb = len(list((a / "slide").glob("*.png"))), len(list((b / "slide").glob("*.png")))
    can((na, nb) == (5, 12), "mỗi bài phải có ảnh của riêng mình (5 và 12), thấy %d và %d" % (na, nb))
    import ban_mo_rong as bp
    mau = bp.doc_bang_mau(None)
    can(doc_png(b / "slide" / "01-mo.png").getpixel((5, 5)) == mau[0], "ảnh nền của bài này không được dính sang bài kia")
    can(doc_png(a / "slide" / "01-mo.png").getpixel((5, 5)) != mau[0], "bài có ảnh nền phải dùng ảnh của mình")
    # video thử cho cả hai bài bằng tệp giọng có sẵn, mỗi bài một thư mục giọng riêng
    giay = {"gioi-thieu-5": (6, 7, ["mo", "bang"]), "dao-tao-30": (9, 10, ["ketnoi", "khainiem"])}
    for ten, (g1, g2, ids) in giay.items():
        x = w / "bai-noi" / ten
        (x / "tap-noi" / "giong").mkdir(parents=True)
        tao_tieng(ff, x / "tap-noi" / "giong" / (ids[0] + ".wav"), g1)
        tao_tieng(ff, x / "tap-noi" / "giong" / (ids[1] + ".wav"), g2)
        rc, out = py("dung_tap_noi.py", x / "noidung.py", "--thu", han=600, cwd=w)
        can(rc == 0, "dung_tap_noi.py %s mã %d: %s" % (ten, rc, out[-300:]))
    for ten, (g1, g2, ids) in giay.items():
        v = w / "bai-noi" / ten / "tap-noi" / "tap-noi-thu.mp4"
        can(v.exists(), "thiếu video của bài %s" % ten)
        dv = do_dai(fp, v)
        can(abs(dv - (g1 + g2 + 1.2)) < 1.5, "video bài %s dài %.1f giây, mong %.1f" % (ten, dv, g1 + g2 + 1.2))
        ids_bc = [p["id"] for p in json.loads((w / "bai-noi" / ten / "tap-noi" / "bao-cao-video-thu.json").read_text(encoding="utf-8"))["phan"]]
        can(ids_bc == ids, "báo cáo video bài %s lẫn phần của bài khác: %s" % (ten, ids_bc))
    # không có gì rơi ra ngoài thư mục bài
    can(sorted(p.name for p in w.iterdir()) == ["bai-noi"], "thư mục làm việc có tệp lạ: %s" % sorted(p.name for p in w.iterdir()))
    can(sorted(p.name for p in (w / "bai-noi").iterdir()) == ["dao-tao-30", "gioi-thieu-5"], "bai-noi/ có tệp lạ")


def kiem_L4(tmp):
    """Chạy các lệnh như người dùng (không có PYTHONDONTWRITEBYTECODE): không được sinh __pycache__."""
    sach = {k: v for k, v in os.environ.items() if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
    sach["PYTHONIOENCODING"] = "utf-8"
    sk = tmp / "l4" / "skill"
    shutil.copytree(GOC, sk, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    w = thu_muc_mau(tmp, "l4/work")
    m = sk / "may"
    def chay_py(*a, han=300):
        return chay([sys.executable, *a], han, w, sach)
    rc, out = chay_py(m / "chep_mau.py", "gioi-thieu-5")
    can(rc == 0, "chep_mau mã %d: %s" % (rc, out[-200:]))
    # đứng trong thư mục skill: bài phải được chép ra thư mục cá nhân, không vào thư mục skill
    nha = tmp / "l4" / "nha"
    nha.mkdir()
    env_nha = dict(sach, HOME=str(nha), USERPROFILE=str(nha))
    rc, out = chay([sys.executable, m / "chep_mau.py", "dao-tao-30"], 120, sk, env_nha)
    can(rc == 0 and (nha / "bai-noi" / "dao-tao-30" / "noidung.py").exists() and not (sk / "bai-noi").exists(),
        "đứng trong thư mục skill, bài phải được chép vào thư mục cá nhân (mã %d): %s" % (rc, out[-200:]))
    nd = w / "bai-noi" / "gioi-thieu-5" / "noidung.py"
    rc, out = chay_py(m / "cham_bai.py", nd, "--che-do", "thuyet-trinh", "--phut", "5")
    can(rc == 0, "cham_bai mã %d" % rc)
    rc, out = chay_py(m / "xem_bai.py", nd)
    can(rc == 0, "xem_bai mã %d" % rc)
    if co_pillow():
        rc, out = chay_py(m / "tao_slide_anh.py", nd)
        can(rc == 0, "tao_slide_anh mã %d: %s" % (rc, out[-200:]))
        rc, out = chay_py(m / "kiem_slide.py", nd, nd.parent / "slide")
        can(rc == 0, "kiem_slide mã %d" % rc)
        ff = tim("ffmpeg")
        if ff:
            g = nd.parent / "tap-noi" / "giong"
            g.mkdir(parents=True)
            tao_tieng(ff, g / "mo.wav", 5)
            tao_tieng(ff, g / "bang.wav", 5)
            rc, out = chay_py(m / "dung_tap_noi.py", nd, "--thu")
            can(rc == 0, "dung_tap_noi mã %d: %s" % (rc, out[-200:]))
    rac = [str(p.relative_to(tmp)) for p in (tmp / "l4").rglob("__pycache__")] + [str(p) for p in (tmp / "l4").rglob("*.pyc")]
    can(not rac, "chạy như người dùng sinh ra __pycache__: %s" % rac[:4])
    rac2 = [str(p) for p in GOC.rglob("__pycache__")]
    can(not rac2, "thư mục skill có __pycache__ sau khi chạy bộ kiểm: %s" % rac2[:3])


KIEM = [
    ("L1", "Máy chấm bài (cơ bản) chạy với ví dụ cơ bản", kiem_L1),
    ("L2", "Trang đọc HTML (cơ bản) xuất từ ví dụ cơ bản", kiem_L2),
    ("L3", "Hộp đồ nghề cơ bản đủ 52 kỹ thuật", kiem_L3),
    ("P1", "Slide ảnh 1920x1080 từ kịch bản", kiem_P1),
    ("P2", "Video tập nói 16:9, giọng máy (cần mạng), --thu", kiem_P2),
    ("P2b", "Video tập nói 16:9 bằng tệp giọng có sẵn (không cần mạng), --thu", kiem_P2b),
    ("P3", "Ba bộ bài mẫu qua máy chấm, chép không ghi đè", kiem_P3),
    ("P3b", "Hai bài trong cùng thư mục làm việc không đè lên nhau", kiem_P3b),
    ("L4", "Chạy xong không sinh __pycache__ trong thư mục skill", kiem_L4),
]


def main():
    ap = argparse.ArgumentParser(description="Bộ kiểm skill soan-bai-noi")
    ap.add_argument("--json", default=None, help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm để xem")
    a = ap.parse_args()
    tmp = Path(tempfile.mkdtemp(prefix="kiem-soan-bai-noi-"))
    t0 = time.time()
    try:
        for ma, ten, ham in KIEM:
            chay_kiem(ma, ten, ham, tmp)
    finally:
        if a.giu:
            print("Giữ thư mục tạm:", tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    # không được để lại __pycache__ trong thư mục skill
    rac = [str(p) for p in GOC.rglob("__pycache__")]
    for p in rac:
        shutil.rmtree(p, ignore_errors=True)
    d = sum(1 for k in KET_QUA if k["ket_qua"] == "ĐẠT")
    h = sum(1 for k in KET_QUA if k["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for k in KET_QUA if k["ket_qua"] == "BỎ QUA")
    print("KẾT QUẢ: %d ĐẠT, %d CHƯA ĐẠT, %d BỎ QUA" % (d, h, b))
    if a.json:
        Path(a.json).write_text(json.dumps(KET_QUA, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if h else 0)


if __name__ == "__main__":
    main()
