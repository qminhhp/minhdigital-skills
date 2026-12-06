#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phụ đề tiếng Việt mở rộng: 5 kiểu, nhấn từ khoá, soát chữ trước khi in.

    python3 phu_de_mo_rong.py kieu                                       liệt kê 5 kiểu
    python3 phu_de_mo_rong.py soat loi.srt [--video v.mp4] [--kieu K]    soát chữ, không in gì vào video
    python3 phu_de_mo_rong.py xem-kieu v.mp4 loi.srt [--ra thu-muc]      ảnh thử cả 5 kiểu trên một khung hình của video
    python3 phu_de_mo_rong.py ghi v.mp4 loi.srt --kieu K [--nhan "từ, cụm từ"] [-o ra.mp4]   soát rồi in phụ đề

Chạy được trên Mac và Windows. Cần Python 3.10+, Pillow, ffmpeg + ffprobe. Chữ vẽ bằng Pillow nên không cần drawtext hay libass.
Mã thoát: 0 ổn; 1 có lỗi chặn in (soát) hoặc ffmpeg lỗi; 2 sai cách dùng.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phu_de as L  # noqa: E402  (phu_de.py, nằm cùng thư mục)

VANG = (255, 212, 0, 255)
THU_MUC_FONT_HT = []
if os.name == "nt":
    THU_MUC_FONT_HT.append(Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts")
else:
    THU_MUC_FONT_HT += [Path("/System/Library/Fonts/Supplemental"), Path("/Library/Fonts"), Path.home() / "Library/Fonts",
                        Path("/usr/share/fonts/truetype/noto"), Path("/usr/share/fonts/truetype/dejavu")]
THU_MUC_FONT_HT.append(L.THU_MUC_FONT)

# Mỗi kiểu một font riêng (font hệ thống của máy bạn), một cách vẽ riêng, một vị trí riêng.
KIEU = {
    "vien-den": {"ten": "Viền đen", "font": ["arialbd.ttf", "Arial Bold.ttf", "NotoSans-Bold.ttf"], "co": 0.056, "vi_tri": 0.70,
                 "mo_ta": "Chữ trắng viền đen dày, từ khoá màu vàng. Đọc được trên mọi nền. Kiểu quen của video ngắn."},
    "hop-den": {"ten": "Hộp đen", "font": ["tahomabd.ttf", "Tahoma Bold.ttf", "segoeuib.ttf", "Arial Bold.ttf"], "co": 0.050, "vi_tri": 0.72,
                "mo_ta": "Chữ trắng trên hộp đen bo góc, từ khoá màu vàng. Sạch, hợp video tin tức và hướng dẫn."},
    "nen-mau": {"ten": "Nền màu", "font": ["verdanab.ttf", "Verdana Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"], "co": 0.046, "vi_tri": 0.66,
                "mo_ta": "Mỗi dòng một dải nền vàng chữ đen, từ khoá thành nhãn đỏ chữ trắng. Nổi bật, hợp quảng cáo và mẹo nhanh."},
    "bong-mem": {"ten": "Bóng mềm", "font": ["georgiab.ttf", "Georgia Bold.ttf", "NotoSans-Bold.ttf"], "co": 0.052, "vi_tri": 0.72,
                 "mo_ta": "Chữ trắng có đường nét serif, không viền, chỉ có bóng đổ mềm, từ khoá màu cam. Nhẹ, hợp video kể chuyện."},
    "karaoke": {"ten": "Karaoke", "font": ["timesbd.ttf", "Times New Roman Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"], "co": 0.064, "vi_tri": 0.58,
                "mo_ta": "Từng từ đổi từ trắng sang vàng theo nhịp đọc (chia theo độ dài từ, không phải mốc từng từ thật). Đặt cao hơn các kiểu khác."},
}
THU_TU = ["vien-den", "hop-den", "nen-mau", "bong-mem", "karaoke"]


# ---------- chuẩn hoá và dò từ khoá ----------
def bo_dau(s):
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "", s)


def chuan_hoa(s):
    """NFC, bỏ khoảng trắng thừa, bỏ dấu cách trước dấu câu."""
    s = unicodedata.normalize("NFC", s or "")
    s = re.sub(r"[ \t\u00a0]+", " ", s)
    s = re.sub(r"\s+([,.!?;:])", r"\1", s)
    return "\n".join(x.strip() for x in s.split("\n")).strip()


def doc_cum_nhan(chuoi, tep):
    ds = []
    for x in re.split(r"[,;\n]", chuoi or ""):
        if x.strip():
            ds.append(x.strip())
    if tep:
        p = Path(tep)
        if not p.is_file():
            L.sys.exit("Không thấy tệp từ khoá: %s" % p)
        for x in p.read_text(encoding="utf-8-sig").splitlines():
            if x.strip() and not x.strip().startswith("#"):
                ds.append(x.strip())
    out = []
    for x in ds:
        if x not in out:
            out.append(x)
    return out


def danh_dau_tu(tu, cum_nhan, nhan_so, trung):
    """Cờ nhấn cho từng từ của một phụ đề. `trung` đếm số lần khớp từng cụm (dùng để báo cụm không có trong lời)."""
    nt = [bo_dau(w) for w in tu]
    co = [False] * len(tu)
    for cum in cum_nhan:
        t = [bo_dau(w) for w in cum.split() if bo_dau(w)]
        if not t:
            continue
        for i in range(len(nt) - len(t) + 1):
            if nt[i:i + len(t)] == t:
                for k in range(len(t)):
                    co[i + k] = True
                trung[cum] = trung.get(cum, 0) + 1
    if nhan_so:
        for i, w in enumerate(tu):
            if re.search(r"\d", w):
                co[i] = True
    return co


# ---------- font ----------
def tim_font_kieu(k, font_nguoi_dung=None):
    """Trả (đường dẫn font, dùng đúng font của kiểu hay không)."""
    if font_nguoi_dung:
        return Path(L.tim_font(font_nguoi_dung)), True
    for ten in KIEU[k]["font"]:
        for thu in THU_MUC_FONT_HT:
            p = thu / ten
            if p.is_file() and L.font_du_dau(p):
                return p, True
    return Path(L.tim_font(None)), False


def ky_tu_thieu_glyph(duong_font, chuoi):
    """Các ký tự (khác khoảng trắng) mà font không vẽ được: ảnh giống ký tự trống/ô vuông của font."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(duong_font), 48)

    def hinh(ch):
        im = Image.new("L", (90, 90), 0)
        ImageDraw.Draw(im).text((8, 8), ch, font=f, fill=255)
        return im.tobytes()
    trong = hinh("\uFFFE")
    thieu = []
    for ch in sorted(set(chuoi)):
        if ch.isspace() or ord(ch) < 32:
            continue
        h = hinh(ch)
        if h == trong or not any(h):
            thieu.append(ch)
    return thieu


# ---------- vẽ ----------
def _do(f, s):
    return f.getlength(s)


def _bo_cuc(dong_tu, f, co):
    """dong_tu: danh sách dòng, mỗi dòng danh sách (từ, cờ). Trả độ rộng từng dòng và độ rộng dấu cách."""
    kc = _do(f, " ")
    rong = []
    for d in dong_tu:
        rong.append(sum(_do(f, w) for w, _ in d) + kc * max(0, len(d) - 1))
    return rong, kc


def _clamp_y(y, cao, H):
    return max(int(H * 0.05), min(int(y), int(H * 0.80) - int(cao)))


def tach_dong(chu, co_nhan):
    """Chữ nhiều dòng + cờ theo thứ tự từ -> danh sách dòng (từ, cờ)."""
    ra, k = [], 0
    for d in chu.split("\n"):
        ws = d.split()
        ra.append([(w, co_nhan[k + i] if k + i < len(co_nhan) else False) for i, w in enumerate(ws)])
        k += len(ws)
    return ra


def ve_vien_den(W, H, dong, f, co, vi_tri, da_doc=None):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    rong, kc = _bo_cuc(dong, f, co)
    cao_dong = int(co * 1.25)
    tong = cao_dong * len(dong)
    y = _clamp_y(H * vi_tri - tong / 2, tong, H)
    vien = max(2, co // 14)
    for i, d in enumerate(dong):
        x = (W - rong[i]) / 2
        for w, nh in d:
            dr.text((x, y + i * cao_dong), w, font=f, fill=VANG if nh else (255, 255, 255, 255), stroke_width=vien, stroke_fill=(0, 0, 0, 255))
            x += _do(f, w) + kc
    return im


def ve_hop_den(W, H, dong, f, co, vi_tri, da_doc=None):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    rong, kc = _bo_cuc(dong, f, co)
    cao_dong = int(co * 1.3)
    px, py = int(co * 0.6), int(co * 0.4)
    cao = cao_dong * len(dong) + 2 * py
    rong_hop = max(rong) + 2 * px
    x0 = (W - rong_hop) / 2
    y0 = _clamp_y(H * vi_tri - cao / 2, cao, H)
    dr.rounded_rectangle([x0, y0, x0 + rong_hop, y0 + cao], radius=int(co * 0.45), fill=(0, 0, 0, 178))
    for i, d in enumerate(dong):
        x = (W - rong[i]) / 2
        for w, nh in d:
            dr.text((x, y0 + py + i * cao_dong), w, font=f, fill=VANG if nh else (255, 255, 255, 255))
            x += _do(f, w) + kc
    return im


def ve_nen_mau(W, H, dong, f, co, vi_tri, da_doc=None):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    rong, kc = _bo_cuc(dong, f, co)
    cao_dong = int(co * 1.45)
    cao_ron = int(co * 1.3)
    tong = cao_dong * len(dong)
    y = _clamp_y(H * vi_tri - tong / 2, tong, H)
    px = int(co * 0.40)
    for i, d in enumerate(dong):
        x0 = (W - rong[i]) / 2
        y0 = y + i * cao_dong
        dr.rounded_rectangle([x0 - px, y0, x0 + rong[i] + px, y0 + cao_ron], radius=int(co * 0.22), fill=(255, 214, 0, 255))
        x = x0
        for w, nh in d:
            wd = _do(f, w)
            if nh:
                dr.rounded_rectangle([x - co * 0.14, y0 + co * 0.06, x + wd + co * 0.14, y0 + cao_ron - co * 0.06], radius=int(co * 0.16), fill=(214, 28, 66, 255))
            dr.text((x, y0 + co * 0.10), w, font=f, fill=(255, 255, 255, 255) if nh else (24, 24, 24, 255))
            x += wd + kc
    return im


def ve_bong_mem(W, H, dong, f, co, vi_tri, da_doc=None):
    from PIL import Image, ImageDraw, ImageFilter
    rong, kc = _bo_cuc(dong, f, co)
    cao_dong = int(co * 1.3)
    tong = cao_dong * len(dong)
    y = _clamp_y(H * vi_tri - tong / 2, tong, H)
    bong = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    chu = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    db, dc = ImageDraw.Draw(bong), ImageDraw.Draw(chu)
    dx, dy = int(co * 0.05), int(co * 0.09)
    for i, d in enumerate(dong):
        x = (W - rong[i]) / 2
        for w, nh in d:
            db.text((x + dx, y + i * cao_dong + dy), w, font=f, fill=(0, 0, 0, 255))
            dc.text((x, y + i * cao_dong), w, font=f, fill=(255, 190, 40, 255) if nh else (255, 255, 255, 255))
            x += _do(f, w) + kc
    rong_mo = bong.filter(ImageFilter.GaussianBlur(max(2, co * 0.12)))
    gan = bong.filter(ImageFilter.GaussianBlur(max(1, co * 0.04)))
    out = Image.alpha_composite(Image.alpha_composite(rong_mo, rong_mo), gan)
    return Image.alpha_composite(out, chu)


def ve_karaoke(W, H, dong, f, co, vi_tri, da_doc=0):
    """da_doc: số từ (theo thứ tự) đã chuyển sang vàng."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    rong, kc = _bo_cuc(dong, f, co)
    cao_dong = int(co * 1.3)
    tong = cao_dong * len(dong)
    y = _clamp_y(H * vi_tri - tong / 2, tong, H)
    vien = max(2, co // 12)
    k = 0
    for i, d in enumerate(dong):
        x = (W - rong[i]) / 2
        for w, nh in d:
            if k < da_doc:
                mau = (255, 140, 0, 255) if nh else VANG
            else:
                mau = (255, 255, 255, 255)
            dr.text((x, y + i * cao_dong), w, font=f, fill=mau, stroke_width=vien, stroke_fill=(10, 20, 70, 255))
            x += _do(f, w) + kc
            k += 1
    return im


VE = {"vien-den": ve_vien_den, "hop-den": ve_hop_den, "nen-mau": ve_nen_mau, "bong-mem": ve_bong_mem, "karaoke": ve_karaoke}
LE_NGANG = {"hop-den": 0.6, "nen-mau": 0.4}   # phần đệm hai bên (theo cỡ chữ) cần trừ khỏi bề ngang cho phép


def thong_so(kieu, W, a_co, a_rong, a_vi_tri):
    s = KIEU[kieu]
    co = max(12, int(W * (a_co if a_co else s["co"])))
    vi_tri = a_vi_tri if a_vi_tri else s["vi_tri"]
    gioi_han = W * a_rong - 2 * LE_NGANG.get(kieu, 0) * co
    return co, vi_tri, gioi_han


# Số và đơn vị đi liền nhau ("3,5 ký", "4 triệu 900 nghìn đồng", "30 phần trăm"): không ngắt dòng ở giữa
SO = r"\d+(?:[.,]\d+)*"
DON_VI = ["phần trăm", "triệu", "nghìn", "ngàn", "tỷ", "đồng", "kg", "ký", "cân", "gam", "km", "m2", "m²", "mét", "cm", "mm", "lít", "ml",
          "giờ", "phút", "giây", "ngày", "tuần", "tháng", "năm", "tầng", "phòng", "người", "cái", "chiếc", "bộ", "lần",
          "%", "₫", "đ", "tr", "k", "g", "m"]
DV_RE = "(?:%s)" % "|".join(re.escape(x) for x in sorted(DON_VI, key=len, reverse=True))
CUM_SO_RE = re.compile(r"(?<![\w])%s(?:\s?%s(?![\w]))?(?:\s+%s(?:\s?%s(?![\w]))?)*(?:\s?(?:đồng|đ|₫)(?![\w]))?" % (SO, DV_RE, SO, DV_RE))
KET_CAU = ",.!?;:"


def _la_so(w):
    return bool(re.fullmatch(SO, w))


def _la_dv(w):
    return w.lower() in DON_VI


def gom_so_don_vi(tu):
    """Gom từ thành mục; số đi liền đơn vị (hoặc phần còn lại của số) thành một mục có dấu cách thật bên trong."""
    ra, i = [], 0
    while i < len(tu):
        w = tu[i]
        if not _la_so(w):
            ra.append(w)
            i += 1
            continue
        nhom, j = [w], i + 1
        while j < len(tu):
            nxt = tu[j]
            if nhom[-1][-1] in KET_CAU:
                break
            lõi = nxt.rstrip(KET_CAU)
            if nxt.lower().startswith("phần") and j + 1 < len(tu) and tu[j + 1].lower().rstrip(KET_CAU) == "trăm":
                nhom += [nxt, tu[j + 1]]
                j += 2
                continue
            if _la_so(lõi) or _la_dv(lõi):
                nhom.append(nxt)
                j += 1
                continue
            break
        # số đứng một mình giữa chừng (không có đơn vị theo sau) không cần gom
        ra.append(" ".join(nhom) if len(nhom) > 1 else w)
        i = j
    return ra


def _gon_lai(cum, do_rong, gioi_han):
    """Cụm số-đơn vị rộng hơn khung: tách ở chỗ đơn vị chạm số kế ("4 triệu | 900 nghìn đồng"), đoạn nào vẫn rộng thì tách hẳn từng từ."""
    tu = cum.split()
    doan, hien = [], [tu[0]]
    for w in tu[1:]:
        if _la_dv(hien[-1].rstrip(KET_CAU)) and _la_so(w):
            doan.append(hien)
            hien = [w]
        else:
            hien.append(w)
    doan.append(hien)
    ra = []
    for d in doan:
        x = " ".join(d)
        ra += [x] if len(d) == 1 or do_rong(x) <= gioi_han else d
    return ra


def chia_cue(cues, f, gioi_han, max_dong):
    """Như phu_de.py (chia theo bề rộng chữ, dồn đều, cân hai dòng) nhưng không ngắt dòng giữa số và đơn vị của nó."""
    do_rong = lambda s: f.getlength(s)
    ra = []
    for a, b, t in cues:
        tu = []
        for x in gom_so_don_vi(t.split()):
            tu += _gon_lai(x, do_rong, gioi_han) if " " in x and do_rong(x) > gioi_han else [x]
        dong = L.chia_dong(tu, do_rong, gioi_han)
        trang = [dong[i:i + max_dong] for i in range(0, len(dong), max_dong)]
        if len(trang) > 1:
            khoi = L.chia_deu(tu, len(trang))
            moi = [L.chia_dong(k, do_rong, gioi_han) for k in khoi]
            if all(len(m) <= max_dong for m in moi):
                trang = moi
        n_chu = [sum(len(w) for d in tr for w in d) for tr in trang]
        tong = max(1, sum(n_chu))
        t0 = a
        for tr, n in zip(trang, n_chu):
            t1 = t0 + (b - a) * n / tong
            ra.append((t0, t1, "\n".join(L.can_bang(tr, do_rong, gioi_han))))
            t0 = t1
    return ra


def hinh_cho_cue(kieu, W, H, chu, co_nhan, f, co, vi_tri):
    """Danh sách (ảnh, tỉ lệ thời gian) của một phụ đề: một ảnh, riêng karaoke có một ảnh cho mỗi từ."""
    dong = tach_dong(chu, co_nhan)
    if kieu != "karaoke":
        return [(VE[kieu](W, H, dong, f, co, vi_tri), 1.0)]
    tu = [w for d in dong for w, _ in d]
    nang = [len(w) + 1 for w in tu]
    tong = sum(nang) or 1
    return [(ve_karaoke(W, H, dong, f, co, vi_tri, k + 1), nang[k] / tong) for k in range(len(tu))]


# ---------- đọc lời có báo lỗi ----------
def doc_loi_day_du(duong):
    """Đọc .srt/.json giữ lại MỌI vấn đề (phu_de.py lặng lẽ bỏ phụ đề hỏng). Trả (danh sách [a, b, chữ, số thứ tự], vấn đề)."""
    p = Path(duong)
    if not p.is_file():
        L.sys.exit("Không thấy file lời: %s" % p)
    txt = p.read_text(encoding="utf-8-sig")
    cues, van_de = [], []
    if p.suffix.lower() == ".json":
        try:
            ds = json.loads(txt)
        except ValueError as e:
            return [], [{"muc": "LOI", "ma": "L-DOC", "stt": 0, "noi_dung": "tệp JSON hỏng: %s" % e}]
        for i, o in enumerate(ds, 1):
            try:
                cues.append([float(o["bat_dau"]), float(o["ket_thuc"]), str(o["chu"]), i])
            except (KeyError, ValueError, TypeError):
                van_de.append({"muc": "LOI", "ma": "L-DOC", "stt": i, "noi_dung": "mục thứ %d thiếu bat_dau, ket_thuc hoặc chu" % i})
    else:
        khoi = [k for k in re.split(r"\n\s*\n", txt.replace("\r\n", "\n").replace("\r", "\n").strip()) if k.strip()]
        for i, kh in enumerate(khoi, 1):
            d = kh.strip().splitlines()
            vt = next((j for j, x in enumerate(d[:2]) if "-->" in x), None)
            if vt is None:
                van_de.append({"muc": "LOI", "ma": "L-DOC", "stt": i, "noi_dung": "khối thứ %d không có dòng thời gian (-->): %s" % (i, d[0][:40])})
                continue
            try:
                a, b = d[vt].split("-->")
                cues.append([L._giay(a), L._giay(b.split()[0]), " ".join(x.strip() for x in d[vt + 1:]), i])
            except (ValueError, IndexError):
                van_de.append({"muc": "LOI", "ma": "L-DOC", "stt": i, "noi_dung": "dòng thời gian sai khuôn ở khối %d: %s" % (i, d[vt][:40])})
    return cues, van_de


MA_VO = re.compile("\ufffd|Ã[\u0080-\u00bf¡-ÿ]|Ä[\u0080-\u00bf]|áº|á»|â€")
KY_TU_HOP_LE = re.compile(r"^[0-9A-Za-zÀ-ỹĐđ\s.,!?;:'\"()\-–—…%&@#/+*=_°$₫\[\]]+$")


def soat(cues, van_de, kieu, W, H, dai, font_path, co, gioi_han, max_dong=2, font_dung_kieu=True):
    """Soát chữ. Trả dict: van_de (LOI/CANH_BAO/HOI), cues sạch (đã chuẩn hoá), thống kê."""
    vd = list(van_de)
    sach = []
    n_chuan = 0
    toan = " ".join(c[2] for c in cues)
    co_dau_trong_file = bool(re.search(r"[À-ỹđĐ]", toan))
    thieu = ky_tu_thieu_glyph(font_path, unicodedata.normalize("NFC", toan)) if toan.strip() else []
    prev = None
    for a, b, chu, stt in cues:
        ten = "phụ đề %d (giây %.1f)" % (stt, a)
        moi = chuan_hoa(chu)
        if unicodedata.normalize("NFC", chu) != chu or re.search(r"[ \t\u00a0]{2,}|\s[,.!?;:]", chu):
            n_chuan += 1
        if not moi:
            vd.append({"muc": "CANH_BAO", "ma": "W-RONG", "stt": stt, "noi_dung": "%s: chữ rỗng, sẽ bỏ qua" % ten})
            continue
        if b <= a:
            vd.append({"muc": "LOI", "ma": "L-GIO", "stt": stt, "noi_dung": "%s: mốc kết thúc (%.2f) không sau mốc bắt đầu (%.2f)" % (ten, b, a)})
            continue
        if MA_VO.search(chu):
            vd.append({"muc": "LOI", "ma": "L-MA", "stt": stt, "noi_dung": "%s: chữ bị vỡ mã hoá (có ký tự như Ã, á», �). Lưu lại tệp lời bằng UTF-8 rồi chạy lại: %s" % (ten, chu[:50])})
        tt = [c for c in thieu if c in moi]
        if tt:
            vd.append({"muc": "LOI", "ma": "L-FONT", "stt": stt, "noi_dung": "%s: font %s không vẽ được ký tự %s. Đổi chữ hoặc dùng --font có ký tự đó" % (ten, font_path.name, " ".join("'%s'" % c for c in tt))})
        la = sorted({c for c in moi if not KY_TU_HOP_LE.match(c) and c not in tt and not c.isspace()})
        if la:
            vd.append({"muc": "CANH_BAO", "ma": "W-LA", "stt": stt, "noi_dung": "%s: có ký tự lạ %s (vẽ được nhưng nên xem lại)" % (ten, " ".join("'%s'" % c for c in la))})
        if dai is not None:
            if a >= dai:
                vd.append({"muc": "LOI", "ma": "L-NGOAI", "stt": stt, "noi_dung": "%s: bắt đầu sau khi video đã hết (video dài %.1f giây)" % (ten, dai)})
            elif b > dai + 0.05:
                vd.append({"muc": "CANH_BAO", "ma": "W-CAT", "stt": stt, "noi_dung": "%s: kết thúc ở %.1f giây, quá độ dài video (%.1f giây), phần thừa bị cắt" % (ten, b, dai)})
        if prev is not None and a < prev[1] - 0.05:
            vd.append({"muc": "CANH_BAO", "ma": "W-CHONG", "stt": stt, "noi_dung": "%s: chồng %.2f giây lên phụ đề trước, phụ đề này sẽ bị dời muộn" % (ten, prev[1] - a)})
        if b - a < 0.6:
            vd.append({"muc": "CANH_BAO", "ma": "W-NGAN", "stt": stt, "noi_dung": "%s: chỉ hiện %.2f giây, khó đọc kịp" % (ten, b - a)})
        n_ky = len(re.sub(r"\s", "", moi))
        if b > a and n_ky / (b - a) > 20:
            vd.append({"muc": "CANH_BAO", "ma": "W-NHANH", "stt": stt, "noi_dung": "%s: %.0f ký tự mỗi giây, người xem khó đọc kịp (nên dưới 20)" % (ten, n_ky / (b - a))})
        tu = moi.split()
        for i in range(len(tu) - 1):
            if bo_dau(tu[i]) and bo_dau(tu[i]) == bo_dau(tu[i + 1]) and tu[i].lower() == tu[i + 1].lower():
                vd.append({"muc": "CANH_BAO", "ma": "W-LAP", "stt": stt, "noi_dung": "%s: lặp từ liền nhau '%s %s'" % (ten, tu[i], tu[i + 1])})
                break
        if prev is not None and bo_dau(prev[2]) and bo_dau(prev[2]) == bo_dau(moi):
            vd.append({"muc": "CANH_BAO", "ma": "W-LAP", "stt": stt, "noi_dung": "%s: giống hệt phụ đề liền trước" % ten})
        if co_dau_trong_file and len(tu) >= 5 and not re.search(r"[À-ỹđĐ]", moi) and re.search(r"[A-Za-z]{3,}", moi):
            vd.append({"muc": "CANH_BAO", "ma": "W-KHONG-DAU", "stt": stt, "noi_dung": "%s: câu dài mà không có dấu nào trong khi các câu khác có dấu, có thể bị mất dấu: %s" % (ten, moi[:50])})
        # câu phải vừa khung sau khi chia dòng
        sach.append([a, b, moi, stt])
        prev = (a, b, moi)
    # mỗi từ đơn lẻ phải vừa bề ngang cho phép
    from PIL import ImageFont
    f = ImageFont.truetype(str(font_path), co)
    for a, b, chu, stt in sach:
        for w in chu.split():
            if f.getlength(w) > gioi_han:
                vd.append({"muc": "LOI", "ma": "L-DAI", "stt": stt, "noi_dung": "phụ đề %d: từ '%s' dài hơn bề ngang cho phép, sẽ tràn khung" % (stt, w[:30])})
    # cần người đối chiếu với nguồn
    so, ten_rieng, ma_lien_he = [], [], []
    for a, b, chu, stt in sach:
        ma_cau = set()
        for m in re.finditer(r"[\w.\-]+@[\w.\-]+|https?://\S+|www\.\S+|\b(?=[A-Za-z]*\d)(?=\d*[A-Za-z])[A-Za-z0-9\-]{4,}\b", chu):
            ma_lien_he.append((stt, m.group(0)))
            ma_cau.add(m.group(0).lower())
        for m in CUM_SO_RE.finditer(chu):
            so.append((stt, m.group(0).strip()))
        dau_cau = True
        for w in chu.split():
            sach_w = re.sub(r"^[^\w]+|[^\w]+$", "", w)
            # mã như KP215 đã nằm ở H-MA, không nêu lần nữa ở tên riêng
            if sach_w and not dau_cau and sach_w[0].isupper() and not re.search(r"\d", sach_w) and sach_w.lower() not in ma_cau:
                ten_rieng.append((stt, sach_w))
            dau_cau = bool(re.search(r"[.!?]$", w))
    hoi = []
    if so:
        hoi.append({"muc": "HOI", "ma": "H-SO", "noi_dung": "Số liệu, tiền, phần trăm cần đối chiếu với nguồn: " + "; ".join("%s (phụ đề %d)" % (x, s) for s, x in so[:20])})
    if ten_rieng:
        hoi.append({"muc": "HOI", "ma": "H-TEN", "noi_dung": "Từ viết hoa giữa câu (nghi tên riêng) cần xem đúng chính tả: " + "; ".join("%s (phụ đề %d)" % (x, s) for s, x in ten_rieng[:20])})
    if ma_lien_he:
        hoi.append({"muc": "HOI", "ma": "H-MA", "noi_dung": "Mã, email, địa chỉ web cần đối chiếu từng ký tự: " + "; ".join("%s (phụ đề %d)" % (x, s) for s, x in ma_lien_he[:20])})
    vd += hoi
    if not font_dung_kieu:
        vd.append({"muc": "CANH_BAO", "ma": "W-FONT-THAY", "noi_dung": "Không tìm thấy font riêng của kiểu %s trên máy, đang dùng %s. Kiểu vẫn khác nhau về cách vẽ nhưng không đúng font thiết kế." % (kieu, font_path.name)})
    return {"van_de": vd, "cues": sach, "so_da_chuan_hoa": n_chuan, "ky_tu_thieu_glyph": thieu}


def in_ket_qua_soat(kq, kieu, font_path, n_phu_de_sau_chia=None):
    vd = kq["van_de"]
    loi = [v for v in vd if v["muc"] == "LOI"]
    cb = [v for v in vd if v["muc"] == "CANH_BAO"]
    hoi = [v for v in vd if v["muc"] == "HOI"]
    for v in loi:
        print("LỖI       [%s] %s" % (v["ma"], v["noi_dung"]))
    for v in cb:
        print("CẢNH BÁO  [%s] %s" % (v["ma"], v["noi_dung"]))
    for v in hoi:
        print("HỎI NGƯỜI [%s] %s" % (v["ma"], v["noi_dung"]))
    print("===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    print("Soát chữ phụ đề: %d phụ đề đọc được, kiểu %s, font %s." % (len(kq["cues"]), KIEU[kieu]["ten"], font_path.name))
    print("  Lỗi chặn in: %d" % len(loi))
    print("  Cảnh báo (không chặn, nên xem): %d" % len(cb))
    print("  Đã tự chuẩn hoá (dấu tổ hợp, khoảng trắng thừa): %d phụ đề" % kq["so_da_chuan_hoa"])
    print("  Cần người đối chiếu với nguồn: %s" % (", ".join({"H-SO": "số liệu", "H-TEN": "tên riêng", "H-MA": "mã, địa chỉ"}[v["ma"]] for v in hoi) or "không có"))
    print("  KẾT LUẬN: %s" % ("KHÔNG IN: sửa %d lỗi ở trên rồi chạy lại" % len(loi) if loi else "ĐƯỢC IN"))
    print("===== HẾT KHỐI =====")
    return len(loi)


def ghi_srt_sach(cues, duong):
    L.ghi_srt([(a, b, t) for a, b, t, _ in cues], duong)


# ---------- lệnh ----------
def lenh_kieu(a):
    for k in THU_TU:
        p, ok = tim_font_kieu(k)
        print("%-9s %-10s font: %s%s\n          %s" % (k, KIEU[k]["ten"], p.name, "" if ok else " (thay thế, máy không có font riêng của kiểu)", KIEU[k]["mo_ta"]))
    print("\nDùng: --kieu TÊN. Nhấn từ khoá: --nhan \"giá, ưu đãi\" hoặc --nhan-tep tu-khoa.txt hoặc --nhan-so (mọi từ có chữ số).")
    return 0


def chuan_bi(a, kieu, can_video=True):
    """Đọc lời, đo video, chọn font; trả các thứ dùng chung của soat và ghi."""
    from PIL import ImageFont
    if kieu not in KIEU:
        L.sys.exit("Kiểu '%s' không có. Kiểu có: %s" % (kieu, ", ".join(THU_TU)))
    W = H = dai = None
    video = getattr(a, "video", None)
    if video:
        if not Path(video).is_file():
            L.sys.exit("Không thấy video: %s" % video)
        W, H, dai = L.do_video(Path(video))
    if W is None:
        W, H = 1080, 1920
    font_path, ok = tim_font_kieu(kieu, getattr(a, "font", None))
    co, vi_tri, gioi_han = thong_so(kieu, W, getattr(a, "co", None), getattr(a, "rong", 0.84), getattr(a, "vi_tri", None))
    cues, van_de = doc_loi_day_du(a.loi)
    kq = soat(cues, van_de, kieu, W, H, dai, font_path, co, gioi_han, getattr(a, "max_dong", 2), ok)
    return W, H, dai, font_path, co, vi_tri, gioi_han, kq


def lenh_soat(a):
    W, H, dai, font_path, co, vi_tri, gioi_han, kq = chuan_bi(a, a.kieu)
    n_loi = in_ket_qua_soat(kq, a.kieu, font_path)
    if a.ra_sach:
        ghi_srt_sach(kq["cues"], a.ra_sach)
        print("Đã ghi bản chữ đã chuẩn hoá (không sửa nội dung): %s" % Path(a.ra_sach).resolve())
    if a.bao_cao:
        Path(a.bao_cao).write_text(json.dumps({"kieu": a.kieu, "font": font_path.name, "van_de": kq["van_de"], "so_phu_de": len(kq["cues"])}, ensure_ascii=False, indent=1), encoding="utf-8")
    me = Path(__file__).resolve()
    if not n_loi:
        if a.video:
            print("Bước tiếp theo (chưa chốt kiểu thì xem thử trước: %s)" % _lenh(me, "xem-kieu", _tuyet_doi(a.video), _tuyet_doi(a.loi)))
            print("Bước tiếp theo (đã chốt kiểu thì in luôn, video ra thư mục %s): %s" % (thu_muc_ra_mac_dinh(), _lenh(me, "ghi", _tuyet_doi(a.video), _tuyet_doi(a.loi), "--kieu", a.kieu)))
        else:
            print("Bước tiếp theo: chạy lại lệnh soát này kèm --video DUONG-DAN-DAY-DU-VIDEO để soát cả mốc thời gian với độ dài video.")
    else:
        print("Sửa CHÍNH tệp lời %s (không sửa bản --ra-sach, không sửa trong thư mục kết quả), rồi chạy lại đúng lệnh soát này." % _tuyet_doi(a.loi))
    return 1 if n_loi else 0


THU_MUC_KET_QUA = "phu-de-ket-qua"
GOC_SKILL = Path(__file__).resolve().parent.parent


def thu_muc_ra_mac_dinh():
    """Thư mục riêng cho video đã in phụ đề: `phu-de-ket-qua/` trong thư mục đang đứng; nếu đang đứng trong chính thư mục skill thì dùng thư mục nhà."""
    cwd = Path.cwd().resolve()
    goc = cwd
    try:
        cwd.relative_to(GOC_SKILL.resolve())
        goc = Path.home()
    except ValueError:
        pass
    return goc / THU_MUC_KET_QUA


def _tuyet_doi(x):
    return str(Path(x).expanduser().resolve())


def _lenh(*phan):
    def q(x):
        x = str(x)
        return '"%s"' % x if re.search(r"[\s\"'()&;|<>^$\\]", x) or x == "" else x
    return '"%s" %s' % (sys.executable, " ".join(q(x) for x in phan))


def dung_hinh_nen_khung(video, giay, ra_png):
    L.ffmpeg(["-ss", "%.2f" % giay, "-i", str(video), "-frames:v", "1", "-y", str(ra_png)])


def lenh_xem_kieu(a):
    from PIL import Image, ImageDraw, ImageFont
    video = Path(a.video)
    W, H, dai = L.do_video(video) if video.is_file() else L.sys.exit("Không thấy video: %s" % video)
    cues, van_de = doc_loi_day_du(a.loi)
    cues = [c for c in cues if c[1] > c[0] and c[2].strip()]
    if not cues:
        L.sys.exit("Không có phụ đề nào đọc được trong %s." % a.loi)
    cum = doc_cum_nhan(a.nhan, a.nhan_tep)
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    n = min(max(1, a.cau), len(cues)) - 1 if a.cau else max(range(len(cues)), key=lambda i: len(cues[i][2]))
    c = cues[n]
    giay = min(max((c[0] + c[1]) / 2, 0.0), max(0.0, dai - 0.2))
    with tempfile.TemporaryDirectory(prefix="phu-de-xem-") as td:
        nen_p = Path(td) / "nen.png"
        dung_hinh_nen_khung(video, giay, nen_p)
        nen = Image.open(nen_p).convert("RGBA")
        anh = []
        for k in THU_TU:
            font_path, _ = tim_font_kieu(k, a.font)
            co, vi_tri, gh = thong_so(k, W, None, 0.84, None)
            f = ImageFont.truetype(str(font_path), co)
            sub = chia_cue([(c[0], c[1], chuan_hoa(c[2]))], f, gh, 2)
            chu = sub[0][2]
            tu = chu.split()
            co_nhan = danh_dau_tu(tu, cum, a.nhan_so, {})
            ds = hinh_cho_cue(k, W, H, chu, co_nhan, f, co, vi_tri)
            im = ds[min(len(ds) - 1, len(ds) // 2)][0]
            kq = Image.alpha_composite(nen.resize((W, H)), im).convert("RGB")
            p = ra / ("kieu-%s.png" % k)
            kq.save(p)
            anh.append((k, kq))
            print("Đã vẽ: %s" % p.resolve())
        # tờ ghép
        rong_o = int(W * 0.6)
        cao_o = int(H * 0.6)
        tren = 36
        to = Image.new("RGB", (rong_o * len(anh), cao_o + tren), (30, 30, 30))
        dr = ImageDraw.Draw(to)
        fnh, _ = tim_font_kieu("vien-den", a.font)
        nhan_f = ImageFont.truetype(str(fnh), 22)
        for i, (k, im) in enumerate(anh):
            to.paste(im.resize((rong_o, cao_o)), (i * rong_o, tren))
            dr.text((i * rong_o + 10, 5), "%s (%s)" % (KIEU[k]["ten"], k), font=nhan_f, fill=(255, 255, 255))
        to.save(ra / "xem-kieu.png")
    print("Tờ ghép cả 5 kiểu: %s" % (ra / "xem-kieu.png").resolve())
    print("Xem-kieu chỉ để chọn kiểu, KHÔNG bắt buộc (người dùng đã chốt kiểu từ trước thì bỏ qua bước này). Chọn xong, in bằng cách thay TÊN trong lệnh dưới bằng một trong: %s" % ", ".join(THU_TU))
    print("Bước tiếp theo: %s" % _lenh(Path(__file__).resolve(), "ghi", _tuyet_doi(a.video), _tuyet_doi(a.loi), "--kieu", "TÊN"))
    return 0


def lenh_ghi(a):
    from PIL import Image, ImageFont
    video = Path(a.video)
    if not video.is_file():
        L.sys.exit("Không thấy video: %s" % video)
    W, H, dai, font_path, co, vi_tri, gioi_han, kq = chuan_bi(a, a.kieu)
    if a.bo_qua_soat:
        print("CẢNH BÁO: đã bỏ qua soát chữ theo yêu cầu (--bo-qua-soat). Ký tự thiếu trong font sẽ hiện thành ô vuông.")
        n_loi = 0
    else:
        n_loi = in_ket_qua_soat(kq, a.kieu, font_path)
    if n_loi:
        print("KHÔNG IN video vì còn lỗi chặn. Sửa CHÍNH tệp lời %s (không sửa bản --ra-sach, không sửa trong thư mục kết quả), rồi chạy lại soát, rồi chạy lại ghi." % _tuyet_doi(a.loi))
        print("Soát riêng: %s" % _lenh(Path(__file__).resolve(), "soat", _tuyet_doi(a.loi), "--video", _tuyet_doi(a.video), "--kieu", a.kieu))
        return 1
    out = Path(a.o) if a.o else thu_muc_ra_mac_dinh() / (video.stem + "-phu-de-" + a.kieu + ".mp4")
    if out.resolve() == video.resolve():
        L.sys.exit("File ra trùng file gốc, dừng.")
    cum = doc_cum_nhan(a.nhan, a.nhan_tep)
    f = ImageFont.truetype(str(font_path), co)
    nhom = [chia_cue([(c[0], c[1], c[2])], f, gioi_han, a.max_dong) for c in kq["cues"]]
    cac = [x for g in nhom for x in g]
    n_goc, n_cau_chia = len(kq["cues"]), sum(1 for g in nhom if len(g) > 1)
    if not cac:
        L.sys.exit("Không có phụ đề nào để in.")
    trung = {}
    thoi_gian_lo = 0
    with tempfile.TemporaryDirectory(prefix="phu-de-") as td:
        td = Path(td)
        Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(td / "vang.png")
        ds, t_hien = [], 0.0
        n_tu_khoa = n_so_them = 0
        for i, (t0, t1, chu) in enumerate(cac):
            tu = chu.split()
            co_kh = danh_dau_tu(tu, cum, False, trung)
            co_nhan = [c or (a.nhan_so and bool(re.search(r"\d", w))) for c, w in zip(co_kh, tu)]
            n_tu_khoa += sum(1 for x in co_kh if x)
            n_so_them += sum(1 for x, k in zip(co_nhan, co_kh) if x and not k)
            hinh = hinh_cho_cue(a.kieu, W, H, chu, co_nhan, f, co, vi_tri)
            ten_png = []
            for j, (im, ti_le) in enumerate(hinh):
                p = "c%04d_%02d.png" % (i, j)
                im.save(td / p)
                ten_png.append((p, ti_le))
            t0 = max(t0, t_hien)
            if t0 > t_hien + 0.001:
                ds.append(("vang.png", t0 - t_hien))
            t1 = min(max(t1, t0 + 0.2), dai)
            if t1 > t0:
                for p, ti_le in ten_png:
                    ds.append((p, (t1 - t0) * ti_le))
                t_hien = t1
        if dai > t_hien:
            ds.append(("vang.png", dai - t_hien))
        if not ds:
            L.sys.exit("Mốc thời gian lời nằm ngoài video.")
        with open(td / "ds.txt", "w", encoding="utf-8", newline="\n") as o:
            for ten, d in ds:
                o.write("file '%s'\nduration %.3f\n" % (ten, max(d, 0.001)))
            o.write("file '%s'\n" % ds[-1][0])
        # hai ffmpeg nối tiếp (không nối ống): dựng lớp chữ trong suốt, rồi chồng lên video
        L.ffmpeg(["-f", "concat", "-safe", "0", "-i", "ds.txt", "-vf", "fps=15,format=argb", "-c:v", "qtrle", "-y", "lop.mov"], cwd=str(td))
        out.parent.mkdir(parents=True, exist_ok=True)
        L.ffmpeg(["-i", str(video), "-i", str(td / "lop.mov"), "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]",
                  "-map", "[v]", "-map", "0:a?", "-t", "%.3f" % dai, "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "copy",
                  "-movflags", "+faststart", "-y", str(out)])
    print("Xong: %s (video gốc %s giữ nguyên)" % (out.resolve(), video.resolve()))
    print("===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    if n_goc == len(cac):
        print("Đã in %d phụ đề, kiểu %s (%s), font %s." % (n_goc, KIEU[a.kieu]["ten"], a.kieu, font_path.name))
    else:
        print("Đã in kiểu %s (%s), font %s: %d phụ đề trong tệp, hiện thành %d lượt vì %d câu dài được chia." % (KIEU[a.kieu]["ten"], a.kieu, font_path.name, n_goc, len(cac), n_cau_chia))
    if cum:
        print("  Từ khoá: %d chỗ khớp cụm từ khoá, %d từ được nhấn màu." % (sum(trung.values()), n_tu_khoa))
        for c in cum:
            if trung.get(c, 0) == 0:
                print("  CẢNH BÁO: từ khoá '%s' không có trong lời, không nhấn được." % c)
    if a.nhan_so:
        print("  Từ có chữ số (--nhan-so): %d từ được nhấn thêm." % n_so_them)
    if not cum and not a.nhan_so:
        print("  Không nhấn từ nào (không có --nhan, --nhan-tep hay --nhan-so).")
    print("  Vị trí chữ nằm trong vùng an toàn (cách mép trên và dưới ít nhất 5 phần trăm và 20 phần trăm chiều cao).")
    print("  Xem thử: trích vài khung hình rồi nhìn thật (chữ tràn, che mặt, thiếu dấu).")
    print("===== HẾT KHỐI =====")
    print("Bước tiếp theo: xem vài khung hình thật. Ví dụ: ffmpeg -ss 5 -i %s -frames:v 1 %s" % ('"%s"' % out.resolve(), '"%s"' % (out.resolve().parent / "khung.png")))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="lenh", required=True)
    sp.add_parser("kieu")
    s = sp.add_parser("soat")
    s.add_argument("loi")
    s.add_argument("--video")
    s.add_argument("--kieu", default="vien-den")
    s.add_argument("--font")
    s.add_argument("--co", type=float)
    s.add_argument("--rong", type=float, default=0.84)
    s.add_argument("--max-dong", type=int, default=2)
    s.add_argument("--ra-sach", help="ghi bản .srt đã chuẩn hoá (chỉ dấu tổ hợp và khoảng trắng, không đổi nội dung)")
    s.add_argument("--bao-cao", help="ghi kết quả soát ra .json")
    x = sp.add_parser("xem-kieu")
    x.add_argument("video")
    x.add_argument("loi")
    x.add_argument("--ra", default="xem-kieu")
    x.add_argument("--cau", type=int, default=0, help="số thứ tự phụ đề dùng để thử (mặc định: phụ đề dài nhất)")
    x.add_argument("--nhan", default="")
    x.add_argument("--nhan-tep")
    x.add_argument("--nhan-so", action="store_true")
    x.add_argument("--font")
    g = sp.add_parser("ghi")
    g.add_argument("video")
    g.add_argument("loi")
    g.add_argument("--kieu", default="vien-den", choices=THU_TU)
    g.add_argument("-o")
    g.add_argument("--nhan", default="", help="từ khoá cần nhấn, cách nhau bằng dấu phẩy; gõ có dấu hay không dấu đều khớp")
    g.add_argument("--nhan-tep", help="tệp .txt, mỗi dòng một từ khoá")
    g.add_argument("--nhan-so", action="store_true", help="nhấn mọi từ có chữ số")
    g.add_argument("--font")
    g.add_argument("--co", type=float)
    g.add_argument("--rong", type=float, default=0.84)
    g.add_argument("--vi-tri", type=float)
    g.add_argument("--max-dong", type=int, default=2)
    g.add_argument("--bo-qua-soat", action="store_true")
    a = ap.parse_args()
    if a.lenh == "soat" and a.kieu not in KIEU:
        ap.error("kiểu phải là một trong: %s" % ", ".join(THU_TU))
    return {"kieu": lenh_kieu, "soat": lenh_soat, "xem-kieu": lenh_xem_kieu, "ghi": lenh_ghi}[a.lenh](a)


if __name__ == "__main__":
    sys.exit(main())
