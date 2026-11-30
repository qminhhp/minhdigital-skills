#!/usr/bin/env python3
"""Đọc khung hình video: mỗi giây ít nhất một khung, đo điểm cắt cảnh, cú máy, chữ trên hình (OCR), có mặt người hay không,
ghép ảnh lưới có nhãn giây để AI hoặc bạn "xem" video, và (tuỳ chọn, tốn tiền API) nhờ AI mô tả từng cảnh.

Chạy được trên Mac và Windows. Cần: Python 3.10+, ffmpeg + ffprobe trong PATH, Pillow, numpy.
Tuỳ chọn: opencv-python-headless (dò mặt người), pytesseract + chương trình Tesseract (chữ trên hình),
          khoá API Claude trong biến môi trường ANTHROPIC_API_KEY (chỉ với --mo-ta-ai).

    python3 doc_khung.py video.mp4 [--ra doc-khung-ket-qua] [--khong-ocr] [--toi-da 900]
    python3 doc_khung.py video.mp4 --mo-ta-ai --uoc-tinh        chỉ in ước tính chi phí, không gọi API
    python3 doc_khung.py video.mp4 --mo-ta-ai [--yes]           hiện ước tính chi phí rồi hỏi trước khi gọi API

Ra thư mục --ra: khung/ (ảnh các khung đã chọn), bang-NN.jpg (ảnh lưới có nhãn giây, nhãn CUT (điểm cắt cảnh)), do.json, bang-canh.txt.
Chỉ dùng với video của bạn hoặc được phép dùng.
"""
import argparse
import base64
import difflib
import io
import json
import re
import subprocess
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")
try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Thiếu thư viện. Cài: pip install pillow numpy (Mac: pip3).")

CANH_DAI = 640          # cạnh dài của khung lưu (điểm ảnh)
FPS = 4                 # tần số lấy khung để đo
NGUONG_CAT = 0.35       # ngưỡng ffmpeg scene để báo điểm cắt
NGUONG_MAU = 0.25       # ngưỡng khác nhau về phân bố màu giữa hai khung liền nhau (0 đến 1)
GOP_CAT = 0.35          # điểm cắt cách nhau dưới số giây này coi là một (chuyển cảnh mờ dần)
O_BANG = 12
# Giá tham khảo (USD cho 1 triệu token vào / ra) CHỈ để ước tính; hãy chỉnh theo bảng giá hiện hành của nhà cung cấp
GIA_VAO, GIA_RA = 3.0, 15.0
MODEL_MAC_DINH = "claude-sonnet-5-5"


def chay(lenh, han=3600):
    try:
        return subprocess.run(lenh, capture_output=True, text=True, timeout=han, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        sys.exit("Không tìm thấy ffmpeg/ffprobe. Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh.")
    except subprocess.TimeoutExpired:
        sys.exit("Lệnh '%s' chạy quá hạn, dừng." % lenh[0])


def thong_so(f):
    r = chay(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
              "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", str(f)], 60)
    try:
        j = json.loads(r.stdout)
        s = j["streams"][0]
        w, h = int(s["width"]), int(s["height"])
        for sd in s.get("side_data_list", []):
            if "rotation" in sd and abs(int(float(sd["rotation"]))) % 180 == 90:
                w, h = h, w
        return w, h, float(j["format"]["duration"])
    except (KeyError, IndexError, ValueError):
        sys.exit("Không đọc được video: %s" % f)


def diem_cat(f, toi_da):
    """Một ffmpeg: các mốc giây có đổi cảnh (bộ lọc scene). Gộp điểm gần nhau (chuyển cảnh mờ dần)."""
    r = chay(["ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-t", "%.2f" % toi_da, "-i", str(f), "-an",
              "-vf", "select='gt(scene,%g)',showinfo" % NGUONG_CAT, "-f", "null", "-"])
    t = sorted(float(m) for m in re.findall(r"pts_time:([\d.]+)", r.stderr))
    gop = []
    for x in t:
        if not gop or x - gop[-1] > GOP_CAT:
            gop.append(x)
    return [round(x, 2) for x in gop if x > 0.2]


def lay_khung(f, toi_da, tam):
    """Một ffmpeg: toàn bộ video ở FPS khung/giây, cạnh dài CANH_DAI."""
    sc = "scale='if(gt(iw,ih),%d,-2)':'if(gt(iw,ih),-2,%d)'" % (CANH_DAI, CANH_DAI)
    r = chay(["ffmpeg", "-hide_banner", "-v", "error", "-t", "%.2f" % toi_da, "-i", str(f), "-an",
              "-vf", "fps=%d,format=yuv420p,%s" % (FPS, sc), "-pix_fmt", "yuvj420p", "-q:v", "3", str(tam / "%06d.jpg")])
    ds = sorted(tam.glob("*.jpg"))
    if not ds:
        sys.exit("Không trích được khung hình:\n" + "\n".join(r.stderr.strip().splitlines()[-5:]))
    return ds


def dich_chuyen(a, b):
    A, B = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    R = A * np.conj(B)
    R /= np.maximum(np.abs(R), 1e-9)
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    h, w = r.shape
    return (x if x < w // 2 else x - w), (y if y < h // 2 else y - h)


def khoang_cach_mau(p1, p2):
    """Độ khác nhau về phân bố màu giữa hai khung (0 giống hệt, 1 hoàn toàn khác); không bị ảnh hưởng khi máy lia."""
    a = np.asarray(Image.open(p1).convert("RGB").resize((96, 96)))
    b = np.asarray(Image.open(p2).convert("RGB").resize((96, 96)))
    d = 0.0
    for k in range(3):
        h1 = np.histogram(a[..., k], bins=16, range=(0, 256))[0] / a[..., k].size
        h2 = np.histogram(b[..., k], bins=16, range=(0, 256))[0] / b[..., k].size
        d += 0.5 * float(np.abs(h1 - h2).sum())
    return d / 3


def cu_may(xam):
    """Nhãn cú máy trung tính cho một cảnh, từ các khung xám nhỏ liên tiếp."""
    if len(xam) < 3:
        return "quá ngắn để đo", None
    d = [dich_chuyen(xam[i - 1], xam[i]) for i in range(1, len(xam))]
    dx, dy = np.array([x for x, _ in d], float), np.array([y for _, y in d], float)
    mag = float(np.mean(np.abs(dx) + np.abs(dy)))
    gia_toc = float(np.mean(np.abs(np.diff(dx)) + np.abs(np.diff(dy)))) if len(d) > 1 else 0.0
    if mag < 0.5:
        return "đứng yên", round(mag, 2)
    if gia_toc > 3.5:
        return "rung hoặc cầm tay", round(mag, 2)
    mx, my = abs(float(dx.mean())), abs(float(dy.mean()))
    if mx > 1.0 and mx >= 1.5 * my:
        return "dịch ngang", round(mag, 2)
    if my > 1.0 and my >= 1.5 * mx:
        return "dịch dọc", round(mag, 2)
    return "chuyển động trong khung", round(mag, 2)


def bo_dem_mat():
    try:
        import cv2
        c = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        return cv2, c
    except Exception:
        return None, None


def co_mat(cv2, cas, anh):
    g = np.asarray(Image.open(anh).convert("L"))
    tt = max(24, g.shape[1] // 18)
    return len(cas.detectMultiScale(g, scaleFactor=1.15, minNeighbors=6, minSize=(tt, tt))) > 0


def bo_ocr():
    try:
        import pytesseract
        ngon = pytesseract.get_languages(config="")
        return pytesseract, ("vie+eng" if "vie" in ngon and "eng" in ngon else ("eng" if "eng" in ngon else None))
    except Exception:
        return None, None


def _ocr_dong(pt, ngon, im, psm):
    d = pt.image_to_data(im, lang=ngon, config="--psm %d" % psm, output_type=pt.Output.DICT)
    dong = {}
    for i, t in enumerate(d["text"]):
        t = (t or "").strip()
        try:
            conf = float(d["conf"][i])
        except ValueError:
            conf = -1
        if t and conf >= 60 and sum(c.isalnum() for c in t) >= 2:
            dong.setdefault((d["block_num"][i], d["par_num"][i], d["line_num"][i]), []).append(t)
    return [" ".join(v) for v in dong.values() if sum(len(x) for x in v) >= 3]


def doc_chu(pt, ngon, anh):
    """Chữ trong một khung (phóng to 2 lần cho Tesseract)."""
    g = Image.open(anh).convert("L")
    return _ocr_dong(pt, ngon, g.resize((g.width * 2, g.height * 2)), 11)


def gop_chu(lan_xuat):
    """lan_xuat: [(giây, chữ)] -> [{tu, den, chu}] gộp chữ giống nhau (>=0,8) ở các khung liền nhau."""
    ra = []
    for t, chu in lan_xuat:
        for c in chu:
            tim = next((o for o in ra if difflib.SequenceMatcher(None, o["chu"].lower(), c.lower()).ratio() >= 0.8 and t - o["den"] <= 2.5), None)
            if tim:
                tim["den"] = t + 1.0
                tim["so_lan"] += 1
            else:
                ra.append({"tu": t, "den": t + 1.0, "chu": c, "so_lan": 1})
    return [{"tu": round(o["tu"], 1), "den": round(o["den"], 1), "chu": o["chu"]} for o in ra if o["so_lan"] >= 2]


def ve_bang(chon, ra, w, h, cat_set):
    """chon: [(giây, đường dẫn ảnh)]. Ảnh lưới 12 ô/bảng, nhãn giây vàng, nhãn CUT (điểm cắt cảnh) đỏ."""
    doc = h >= w
    cw = 280 if doc else 510
    ch = int(cw * h / w)
    cot, hang = (4, 3) if doc else (3, 4)
    try:
        ft = ImageFont.load_default(size=16)
    except TypeError:
        ft = ImageFont.load_default()
    ds = []
    for b in range(0, len(chon), O_BANG):
        nhom = chon[b:b + O_BANG]
        n_h = (len(nhom) + cot - 1) // cot
        im = Image.new("RGB", (cot * cw, n_h * ch), (20, 20, 20))
        dr = ImageDraw.Draw(im)
        for k, (t, p) in enumerate(nhom):
            x, y = (k % cot) * cw, (k // cot) * ch
            im.paste(Image.open(p).convert("RGB").resize((cw, ch)), (x, y))
            dr.rectangle([x, y, x + 62, y + 21], fill=(255, 214, 0))
            dr.text((x + 4, y + 2), "%d:%04.1f" % (int(t) // 60, t % 60), font=ft, fill=(0, 0, 0))
            if t in cat_set:
                dr.rectangle([x + cw - 52, y, x + cw - 1, y + 21], fill=(220, 0, 0))
                dr.text((x + cw - 48, y + 2), "CUT", font=ft, fill=(255, 255, 255))
        ten = "bang-%02d.jpg" % (b // O_BANG + 1)
        im.save(ra / ten, quality=82)
        ds.append({"file": ten, "tu": round(nhom[0][0], 1), "den": round(nhom[-1][0], 1)})
    return ds


# ---------- AI mô tả (tuỳ chọn, tốn tiền) ----------
def anh_b64(p, canh=512):
    im = Image.open(p).convert("RGB")
    im.thumbnail((canh, canh))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=80)
    return base64.b64encode(b.getvalue()).decode(), im.size


def uoc_tinh(canh, khung_dir, n_anh_moi_canh, gia_vao, gia_ra):
    tok_vao = tok_ra = 0
    for c in canh:
        for f in c["khung"][:n_anh_moi_canh]:
            _, (w, h) = anh_b64(khung_dir / f)
            tok_vao += int(w * h / 750)
        tok_vao += 350                    # lời dặn + dữ kiện máy đo
        tok_ra += 140
    usd = tok_vao / 1e6 * gia_vao + tok_ra / 1e6 * gia_ra
    return len(canh), tok_vao, tok_ra, usd


def goi_ai(model, khoa, anh_list, lenh):
    nd = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b}} for b in anh_list]
    body = json.dumps({"model": model, "max_tokens": 400,
                       "messages": [{"role": "user", "content": nd + [{"type": "text", "text": lenh}]}]}).encode()
    for lan in range(3):
        rq = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST",
                                    headers={"x-api-key": khoa, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(rq, timeout=120) as r:
                j = json.loads(r.read())
            return "".join(x.get("text", "") for x in j.get("content", [])), j.get("usage", {})
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and lan < 2:
                time.sleep(5 * (lan + 1))
                continue
            sys.exit("API báo lỗi %d: %s" % (e.code, e.read()[:300].decode("utf-8", "replace")))
        except urllib.error.URLError as e:
            sys.exit("Không gọi được API: %s" % e)


def mo_ta_ai(a, canh, khung_dir):
    import os
    n, tok_vao, tok_ra, usd = uoc_tinh(canh, khung_dir, a.anh_moi_canh, a.gia_vao, a.gia_ra)
    print("\nƯỚC TÍNH CHI PHÍ (chỉ để tham khảo, sai số vài chục phần trăm):")
    print("  %d lượt gọi, khoảng %d token vào, %d token ra" % (n, tok_vao, tok_ra))
    print("  giá dùng để tính: %.2f USD / 1 triệu token vào, %.2f USD / 1 triệu token ra (chỉnh bằng --gia-vao, --gia-ra theo bảng giá hiện hành)" % (a.gia_vao, a.gia_ra))
    print("  ƯỚC TÍNH: khoảng %.3f USD, model %s" % (usd, a.mo_hinh))
    if a.uoc_tinh:
        print("(Mới in ước tính, chưa gọi API.)")
        return None
    khoa = os.environ.get("ANTHROPIC_API_KEY")
    if not khoa:
        sys.exit("Chưa có khoá API: đặt biến môi trường ANTHROPIC_API_KEY (không dán khoá vào lệnh hay file).")
    if usd > a.tran_usd and not a.yes:
        sys.exit("Ước tính vượt mức %.2f USD. Giảm số cảnh/ảnh, hoặc thêm --yes nếu chấp nhận." % a.tran_usd)
    if not a.yes:
        if not sys.stdin.isatty():
            sys.exit("Không có người xác nhận (không có bàn phím). Thêm --yes để chạy.")
        if input("Gọi API với chi phí ước tính trên? [y/N] ").strip().lower() not in ("y", "yes", "có", "co"):
            sys.exit("Đã huỷ, chưa gọi API.")
    ra = []
    lenh = ("Các ảnh là khung hình liên tiếp của MỘT cảnh trong video. Mô tả khách quan, không bình luận hay đánh giá. "
            "Chỉ trả về JSON một dòng, không thêm chữ nào khác: "
            '{"mo_ta": "một câu về cảnh", "co_canh": "toan|trung|can|cuc-can|khac", "doi_tuong": ["tối đa 5 vật hoặc người thấy rõ"], '
            '"co_nguoi": true|false}')
    tong_vao = tong_ra = 0
    for i, c in enumerate(canh, 1):
        anh = [anh_b64(khung_dir / f)[0] for f in c["khung"][:a.anh_moi_canh]]
        txt, u = goi_ai(a.mo_hinh, khoa, anh, lenh)
        tong_vao += u.get("input_tokens", 0)
        tong_ra += u.get("output_tokens", 0)
        m = re.search(r"\{.*\}", txt, re.S)
        try:
            d = json.loads(m.group(0)) if m else {"mo_ta": txt.strip()}
        except ValueError:
            d = {"mo_ta": txt.strip()}
        d["canh"] = c["stt"]
        ra.append(d)
        print("  cảnh %d/%d: %s" % (i, len(canh), str(d.get("mo_ta"))[:80]), flush=True)
    print("Số token thật: %d vào, %d ra (khoảng %.3f USD theo giá đã nhập)" % (tong_vao, tong_ra, tong_vao / 1e6 * a.gia_vao + tong_ra / 1e6 * a.gia_ra))
    return ra


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--ra", default="doc-khung-ket-qua")
    ap.add_argument("--khong-ocr", action="store_true")
    ap.add_argument("--toi-da", type=float, default=900, help="chỉ đọc tối đa bấy nhiêu giây đầu (mặc định 900)")
    ap.add_argument("--mo-ta-ai", action="store_true", help="nhờ AI mô tả từng cảnh (gọi API trả phí, hiện ước tính chi phí trước)")
    ap.add_argument("--uoc-tinh", action="store_true", help="với --mo-ta-ai: chỉ in ước tính chi phí rồi dừng")
    ap.add_argument("--yes", action="store_true", help="chấp nhận chi phí ước tính, không hỏi lại")
    ap.add_argument("--mo-hinh", default=MODEL_MAC_DINH)
    ap.add_argument("--anh-moi-canh", type=int, default=2, help="số ảnh gửi AI cho mỗi cảnh (mặc định 2)")
    ap.add_argument("--tran-usd", type=float, default=1.0, help="ước tính vượt mức này thì phải có --yes (mặc định 1 USD)")
    ap.add_argument("--gia-vao", type=float, default=GIA_VAO)
    ap.add_argument("--gia-ra", type=float, default=GIA_RA)
    a = ap.parse_args()
    f = Path(a.video)
    if not f.is_file():
        sys.exit("Không thấy video: %s" % f)
    W, H, dai = thong_so(f)
    toi_da = min(dai, a.toi_da)
    ra = Path(a.ra)
    kd = ra / "khung"
    kd.mkdir(parents=True, exist_ok=True)
    print("Video %dx%d, %.1f giây (đọc %.0f giây đầu)" % (W, H, dai, toi_da))
    cat_ffmpeg = diem_cat(f, toi_da)
    cv2, cas = bo_dem_mat()
    pt, ngon = (None, None) if a.khong_ocr else bo_ocr()
    ghi_chu = []
    if cas is None:
        ghi_chu.append("chưa có opencv (hoặc là OpenCV 5, bản này đã bỏ bộ dò mặt cổ điển): bỏ qua dò mặt người. "
                       "Cài bản cũ hơn: pip install \"opencv-python-headless<5\"")
    if not a.khong_ocr and not ngon:
        ghi_chu.append("chưa có pytesseract/Tesseract: bỏ qua chữ trên hình")
    elif ngon == "eng":
        ghi_chu.append("Tesseract chưa có gói tiếng Việt (vie): chữ có dấu sẽ đọc sai")
    with tempfile.TemporaryDirectory(prefix="doc-khung-") as td:
        anh = lay_khung(f, toi_da, Path(td))
        # điểm cắt = hợp của bộ lọc scene của ffmpeg và độ khác nhau về phân bố màu giữa hai khung liền nhau
        cat = list(cat_ffmpeg)
        for i in range(1, len(anh)):
            if khoang_cach_mau(anh[i - 1], anh[i]) >= NGUONG_MAU:
                t = i / FPS
                if all(abs(t - c) > GOP_CAT + 0.25 for c in cat):
                    cat.append(round(t, 2))
        cat = sorted(cat)
        xam = [np.asarray(Image.open(p).convert("L").resize((160, max(16, int(160 * Image.open(p).height / Image.open(p).width)))), dtype=np.float32) for p in anh]
        # chọn khung giữ lại: mỗi giây một khung + khung đầu tiên sau mỗi điểm cắt
        moc = [i / FPS for i in range(len(anh))]
        chon_i = [i for i in range(len(anh)) if i % FPS == 0]
        for c in cat:
            i = min(len(anh) - 1, int(round(c * FPS)))
            if i not in chon_i:
                chon_i.append(i)
        chon_i = sorted(set(chon_i))
        cat_set = {moc[min(len(anh) - 1, int(round(c * FPS)))] for c in cat}
        giu = []
        for i in chon_i:
            ten = "f%05d.jpg" % int(round(moc[i] * 10))
            (kd / ten).write_bytes(anh[i].read_bytes())
            giu.append((moc[i], ten, i))
        # chia cảnh
        bien = [0.0] + cat + [toi_da]
        canh = []
        for k in range(len(bien) - 1):
            t0, t1 = bien[k], bien[k + 1]
            idx = [i for i in range(len(anh)) if t0 <= moc[i] < t1]
            nhan, mag = cu_may([xam[i] for i in idx])
            khung_c = [t for (m, t, i) in giu if t0 <= m < t1] or ([giu[-1][1]] if giu else [])
            mat = None
            if cas is not None:
                mat = any(co_mat(cv2, cas, kd / t) for t in khung_c)
            canh.append({"stt": k + 1, "tu": round(t0, 2), "den": round(t1, 2), "dai": round(t1 - t0, 2), "cu_may": nhan,
                         "do_chuyen_dong": mag, "co_mat_nhin_thang": mat, "khung": khung_c})
        chu = []
        if pt and ngon:
            print("Đọc chữ trên hình (%d khung)..." % len(giu), flush=True)
            chu = gop_chu([(m, doc_chu(pt, ngon, kd / t)) for (m, t, i) in giu])
    bang = ve_bang([(m, kd / t) for (m, t, i) in giu], ra, W, H, cat_set)
    so_cat = len(cat)
    nhip = {"so_diem_cat": so_cat, "cat_moi_phut": round(so_cat / max(toi_da, 1) * 60, 1),
            "dai_canh_trung_binh": round(toi_da / max(1, len(canh)), 2)}
    ai = None
    if a.mo_ta_ai:
        ai = mo_ta_ai(a, canh, kd)
        if ai:
            for d in ai:
                canh[d["canh"] - 1]["mo_ta_ai"] = {k: v for k, v in d.items() if k != "canh"}
    kq = {"video": f.name, "khung_hinh": "%dx%d" % (W, H), "thoi_luong": round(dai, 2), "da_doc_den_giay": round(toi_da, 2),
          "nhip": nhip, "diem_cat": cat, "canh": canh, "chu_tren_hinh": chu, "bang_anh": bang, "ghi_chu": ghi_chu}
    (ra / "do.json").write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")
    dong = ["%-4s %-13s %-6s %-26s %-6s %s" % ("Cảnh", "Từ-đến (giây)", "Dài", "Cú máy", "Mặt", "Mô tả AI")]
    for c in canh:
        mat = "?" if c["co_mat_nhin_thang"] is None else ("có" if c["co_mat_nhin_thang"] else "không")
        dong.append("%-4d %-13s %-6s %-26s %-6s %s" % (c["stt"], "%.1f-%.1f" % (c["tu"], c["den"]), c["dai"], c["cu_may"], mat,
                                                       str(c.get("mo_ta_ai", {}).get("mo_ta", ""))[:60]))
    dong.append("\nNhịp: %d điểm cắt, %.1f cắt mỗi phút, cảnh trung bình %.1f giây." % (so_cat, nhip["cat_moi_phut"], nhip["dai_canh_trung_binh"]))
    if chu:
        dong.append("\nChữ trên hình (OCR, có thể sai):")
        dong += ["  [%.1f-%.1f] %s" % (o["tu"], o["den"], o["chu"]) for o in chu]
    for g in ghi_chu:
        dong.append("Ghi chú: " + g)
    (ra / "bang-canh.txt").write_text("\n".join(dong) + "\n", encoding="utf-8")
    print("\n".join(dong))
    print("\nKết quả ở:", ra.resolve(), "(mở các bang-NN.jpg để xem; AI đọc ảnh cũng đọc được các file này)")


if __name__ == "__main__":
    main()
