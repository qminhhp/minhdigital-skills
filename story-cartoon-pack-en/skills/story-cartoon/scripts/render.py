# -*- coding: utf-8 -*-
"""render.py - kịch bản JSON + ảnh + giọng (+ nhạc) -> video MP4 dọc 1080x1920 (hoặc ngang 1920x1080 khi "khung": "ngang") 30 fps. / scenario JSON + images + voice (+ music) -> vertical MP4 (or 1920x1080 landscape with "frame": "landscape").

Chuỗi: kiểm thư mục -> mốc từng từ (whisper) + cụm phụ đề -> trộn giọng + nhạc (tự hạ nhạc khi có giọng)
       -> Chrome thật (Playwright) vẽ từng khung, chuyển động do code điều khiển (tất định)
       -> MỘT ffmpeg ghép ra MP4, âm lượng -14 LUFS -> đo lại -> bảng giấy phép.
Chạy ở máy bạn (Mac, Windows): KHÔNG tốn credit. Máy KHÔNG xoá/che hình mờ trong ảnh bạn đưa vào. / Runs on your computer: no credits. It never removes or covers a watermark.

  python render.py kich-ban.json --ra xuat/phim-1.mp4
  python render.py kich-ban.json --thu 1,5,12            # chỉ chụp vài thời điểm ra PNG để xem (không ghép)
  python render.py --liet-ke                             # kiểu chuyển động, hạt, chuyển cảnh hợp lệ
"""
import argparse
import hashlib
import http.server
import json
import os
import re
import shutil
import sys
import threading
import time
from pathlib import Path

import chung
from chung import _, Loi

LEAD0, LEAD, TAIL, TAIL_CUOI = 0.15, 0.35, 0.35, 0.90      # giây: đệm đầu cảnh đầu / cảnh khác / sau câu / sau câu cuối
TC = 0.35                                                    # giây chuyển cảnh


def in_liet_ke():
    print(_("KIỂU CHUYỂN ĐỘNG (\"chuyen_dong\" của mỗi cảnh):", "MOTION STYLES (\"motion\" of each scene):"))
    mo = {"day_vao": _("đẩy vào", "push in"), "lui_ra": _("lùi ra", "pull out"), "lia_trai": _("lia sang trái", "pan left"), "lia_phai": _("lia sang phải", "pan right"),
          "lia_len": _("lia lên", "pan up"), "lia_xuong": _("lia xuống", "pan down"), "giu_rung": _("giữ + rung nhẹ như cầm tay", "hold + light handheld shake"),
          "tho": _("phồng xẹp chậm như thở", "slow breathing zoom"), "cheo": _("đẩy vào chéo", "diagonal push in")}
    for k in chung.CHUYEN_DONG:
        print("  %-10s %s" % (chung.hien("chuyen_dong", k), mo[k]))
    print(_("HẠT (\"hat\"): ", "PARTICLES (\"particles\"): ") + ", ".join(chung.hien("hat", k) for k in chung.HAT) + _("   (lap_lanh = lấp lánh, bui = bụi bay, bong_mo = đốm sáng mờ)", "   (sparkle, dust motes, soft bokeh)"))
    print(_("CHUYỂN CẢNH (\"chuyen_canh\" của cả phim): ", "TRANSITION (\"transition\" of the whole film): ") + ", ".join(chung.hien("chuyen_canh", k) for k in chung.CHUYEN_CANH))
    print(_("Tuỳ chọn mỗi cảnh: \"tieu_diem\": [x, y] (0-1, điểm ảnh máy quay hướng tới, vd mặt nhân vật [0.5,0.35]); \"lop\": ảnh nhân vật tách nền (RGBA) để nhún/thở theo giọng.",
            "Per-scene options: \"focus\": [x, y] (0-1, the point the camera aims at, e.g. the face [0.5,0.35]); \"layer\": cut-out character image (RGBA) that bobs/breathes with the voice."))


# ------------------------------------------------------------------ kiểm kịch bản
def kiem_kich_ban(kb):
    k = str(kb.get("khung") or "").strip().lower()
    if k and k not in ("doc", "portrait", "vertical", "9:16", "9x16") and not chung.la_ngang(kb):
        raise Loi(_("\"khung\" = '%s' không có. Dùng \"doc\" (9:16, mặc định) hoặc \"ngang\" (16:9).", "\"frame\" = '%s' unknown. Use \"vertical\" (9:16, default) or \"landscape\" (16:9).") % kb.get("khung"))
    for i, c in enumerate(kb["canh"], 1):
        p = _("Cảnh %d: ", "Scene %d: ") % i
        if c.get("chuyen_dong") and c["chuyen_dong"] not in chung.CHUYEN_DONG:
            raise Loi(p + _("kiểu chuyển động '%s' không có. Có: %s.", "motion '%s' unknown. Available: %s.") % (c["chuyen_dong"], ", ".join(chung.hien("chuyen_dong", k) for k in chung.CHUYEN_DONG)))
        if c.get("hat") and c["hat"] not in chung.HAT:
            raise Loi(p + _("hạt '%s' không có. Có: %s.", "particles '%s' unknown. Available: %s.") % (c["hat"], ", ".join(chung.hien("hat", k) for k in chung.HAT)))
        if not c.get("cau") and not c.get("thoi_luong"):
            raise Loi(p + _("cần 'cau' (lời đọc) hoặc 'thoi_luong' (giây).", "needs 'say' (spoken line) or 'duration' (seconds)."))
        td = c.get("tieu_diem")
        if td is not None and not (isinstance(td, list) and len(td) == 2 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in td)):
            raise Loi(p + _("\"tieu_diem\" phải là [x, y] trong khoảng 0-1.", "\"focus\" must be [x, y] within 0-1."))
    if kb.get("chuyen_canh") and kb["chuyen_canh"] not in chung.CHUYEN_CANH:
        raise Loi(_("Chuyển cảnh '%s' không có. Có: %s.", "Transition '%s' unknown. Available: %s.") % (kb["chuyen_canh"], ", ".join(chung.hien("chuyen_canh", k) for k in chung.CHUYEN_CANH)))


# ------------------------------------------------------------------ ảnh: phóng cho nét, nhớ kết quả
def nang_anh(src, dst, la_lop=False, ngang=False):
    from PIL import Image, ImageFilter
    src, dst = Path(src), Path(dst)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime and dst.stat().st_size > 1000:
        return dst
    im = Image.open(src)
    if la_lop:
        im = im.convert("RGBA")
    else:
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (0, 0, 0)); bg.paste(im, mask=im.split()[3]); im = bg
        else:
            im = im.convert("RGB")
    w, h = im.size
    mw, mh = (2880, 1620) if ngang else (1620, 2880)         # phóng tới ~1,5 lần khung để camera có chỗ lia
    f = max(mw / w, mh / h)
    if f > 1.0:
        f = min(f, 3.0)
        im = im.resize((int(round(w * f)), int(round(h * f))), Image.LANCZOS)
        if not la_lop:
            im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=40, threshold=2))
    elif max(w, h) > 3700:
        f = 3700 / max(w, h)
        im = im.resize((int(round(w * f)), int(round(h * f))), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if la_lop:
        im.save(dst, "PNG")
    else:
        im.save(dst, "JPEG", quality=95, subsampling=0)
    return dst


# ------------------------------------------------------------------ thời lượng, phụ đề
def uoc_thoi_luong(c, lang):
    import align
    n = len(align.tach_tu_doc(c.get("cau") or c.get("phu_de") or "", lang))
    return c.get("thoi_luong") or max(2.5, n * (0.40 if lang == "vi" else 0.36) + 0.8)


def tinh_thoi_gian(kb, wavs, lang):
    n = len(kb["canh"])
    t = 0.0
    for i, c in enumerate(kb["canh"]):
        dau = LEAD0 if i == 0 else LEAD
        duoi = TAIL_CUOI if i == n - 1 else TAIL
        if wavs and wavs[i]:
            d = chung.wav_dai(wavs[i])
            c["dai_giong"] = round(d, 4)
            c["voice_dau"] = dau
            c["thoi_luong"] = round(dau + d + duoi, 4)
        else:
            c["dai_giong"] = 0.0
            c["voice_dau"] = dau
            c["thoi_luong"] = round(uoc_thoi_luong(c, lang) + (0.5 if i == n - 1 else 0.0), 4)
        c["t0"] = round(t, 4)
        t += c["thoi_luong"]
    kb["_tong"] = round(t, 4)


def tinh_phu_de(kb, wavs, lang, whisper=True):
    import align
    tom_tat = []
    for i, c in enumerate(kb["canh"]):
        if wavs and wavs[i]:
            cum, mt = align.phu_de_canh(c, wavs[i], lang, c["voice_dau"], whisper)
        else:                                       # không giọng: cụm đều theo ước lượng
            toks = align.tach_tu_doc(c.get("cau") or c.get("phu_de") or "", lang)
            moc = align.uoc_luong(toks, c["voice_dau"], c["thoi_luong"] - 0.5, lang) if toks else []
            hien = align.tach_hien_thi(c.get("phu_de") or c.get("cau") or "", lang)
            cum, mt = [], {"cach": "khong-giong"}
            if hien and moc:
                k = [h["k"] for h in hien]; ns = len(toks); p = 0; pos = []
                if sum(k) == ns:
                    for kk in k:
                        pos.append((p, p + kk)); p += kk
                else:
                    pos = [(int(j * ns / len(hien)), max(int(j * ns / len(hien)) + 1, int((j + 1) * ns / len(hien)))) for j in range(len(hien))]
                mh = [(moc[a][0], moc[min(b, ns) - 1][1]) for a, b in pos]
                for (a, b) in align.chia_cum(hien, mh, lang):
                    cum.append({"s": align.html_cum(hien, a, b), "a": round(mh[a][0], 3), "b": round(mh[b - 1][1], 3)})
        c["cum"] = cum
        tom_tat.append({"canh": i + 1, "cach": mt.get("cach"), "khop": mt.get("khop"), "so_cum": len(cum),
                        "cum": [re.sub(r"<[^>]+>", "", x["s"]) for x in cum]})
    return tom_tat


# ------------------------------------------------------------------ máy chủ cục bộ + trình duyệt
def dung_may_chu(kb_path, anh_dir):
    class H(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            path = path.split("?", 1)[0]
            if path == "/kb.json":
                return str(kb_path)
            if path.startswith("/proj/"):
                return str(Path(anh_dir) / path[len("/proj/"):].replace("..", ""))
            return str(chung.KHUNG / path.lstrip("/").replace("..", ""))

        def log_message(self, *a):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()
    sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    return sv


def mo_trinh_duyet(p):
    """Thử Chrome thật, rồi Edge (Windows có sẵn), rồi chromium của Playwright. Luôn headless, hồ sơ tạm riêng (không đụng Chrome đang mở của bạn)."""
    args = ["--ignore-gpu-blocklist", "--enable-gpu-rasterization", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
            "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows", "--force-color-profile=srgb"]
    loi = []
    ep = {"chrome": ("chrome",), "msedge": ("msedge",), "chromium": (None,)}.get((os.environ.get("STORY_CARTOON_TRINH_DUYET") or "").lower())   # ép một loại (để thử/gỡ lỗi)
    for kenh in (ep or ("chrome", "msedge", None)):
        try:
            if kenh:
                return p.chromium.launch(channel=kenh, headless=True, args=args), kenh
            return p.chromium.launch(headless=True, args=args), "chromium"
        except Exception as e:
            loi.append("%s: %s" % (kenh or "chromium", str(e).splitlines()[0][:120]))
    raise Loi(_("Không mở được trình duyệt. Cài Google Chrome (hoặc dùng Edge trên Windows), hoặc chạy `python -m playwright install chromium`. Chi tiết: %s",
                "Cannot open a browser. Install Google Chrome (or use Edge on Windows), or run `python -m playwright install chromium`. Details: %s") % " | ".join(loi))


def luoi_thu(tam, ngang=False):
    from PIL import Image, ImageDraw
    fs = sorted(tam.glob("thu_*.png"))
    if not fs:
        return
    W, H = (480, 270) if ngang else (360, 640)
    cot = min(3 if ngang else 5, len(fs))
    im = Image.new("RGB", (cot * W, ((len(fs) + cot - 1) // cot) * H), (20, 20, 20))
    for i, f in enumerate(fs):
        a = Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS)
        ImageDraw.Draw(a).text((4, 4), f.stem.replace("thu_", "") + "s", fill=(255, 255, 0))
        im.paste(a, ((i % cot) * W, (i // cot) * H))
    out = tam / "preview-sheet.png"
    im.save(out)
    print("  " + _("Lưới ảnh thử: ", "Preview sheet: ") + str(out))


# ------------------------------------------------------------------ âm lượng
def do_loudnorm(wav):
    r = chung.ffmpeg(["-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], han=240, doc=True)
    try:
        return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    except Exception:
        return None


def do_ebur(mp4):
    r = chung.ffmpeg(["-i", mp4, "-af", "ebur128=peak=true", "-f", "null", "-"], han=240, doc=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    mp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(m[-1]) if m else None), (float(mp[-1]) if mp else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kich_ban", nargs="?")
    ap.add_argument("--ra", "--out", dest="ra", default="", help=_("tệp MP4 đầu ra (mặc định xuat/<tên>.mp4)", "output MP4 (default xuat/<name>.mp4)"))
    ap.add_argument("--tam", "--tmp", dest="tam", default="tam", help=_("thư mục khung tạm (ổ TRONG của máy, không đặt trên ổ mạng)", "temporary frames folder (a LOCAL disk, not a network drive)"))
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--thu", "--try", dest="thu", default="", help=_("chỉ chụp PNG các thời điểm này (giây, cách nhau dấu phẩy)", "only capture PNGs at these times (seconds, comma separated)"))
    ap.add_argument("--han-khung", "--frame-limit", dest="han_khung", type=int, default=1800, help=_("hạn cứng vòng chụp khung (giây)", "hard limit for the frame loop (seconds)"))
    ap.add_argument("--han-ffmpeg", "--ffmpeg-limit", dest="han_ffmpeg", type=int, default=900)
    ap.add_argument("--chat-luong", "--jpeg-quality", dest="chat_luong", type=int, default=92)
    ap.add_argument("--crf", type=int, default=22)
    ap.add_argument("--lam-lai", "--redo", dest="lam_lai", action="store_true", help=_("xoá khung cũ", "delete old frames"))
    ap.add_argument("--giu-khung", "--keep-frames", dest="giu_khung", action="store_true")
    ap.add_argument("--khong-whisper", "--no-whisper", dest="khong_whisper", action="store_true", help=_("không dùng whisper, ước lượng mốc từ", "do not use whisper, estimate word times"))
    ap.add_argument("--khong-nhac", "--no-music", dest="khong_nhac", action="store_true")
    ap.add_argument("--so-do", "--stats", dest="so_do", default="", help=_("ghi số đo ra tệp json", "write stats to a json file"))
    ap.add_argument("--chi-kiem", "--check-only", dest="chi_kiem", action="store_true", help=_("chỉ kiểm thư mục rồi thoát", "only check the folder and exit"))
    ap.add_argument("--liet-ke", "--list", dest="liet_ke", action="store_true")
    x = ap.parse_args()
    if x.liet_ke:
        in_liet_ke(); return 0
    if not x.kich_ban:
        ap.error(_("thiếu tệp kịch bản", "missing scenario file"))
    chung.ha_uu_tien()
    import audio
    import licence
    import prep
    kich_ban = Path(x.kich_ban).resolve()
    da = kich_ban.parent
    kb = chung.nap_kich_ban(kich_ban)
    lang = kb.get("ngon_ngu") or chung.LANG
    ngang = chung.la_ngang(kb)
    KW, KH = chung.kich_thuoc(kb)
    kb["W"], kb["H"], kb["ngang"] = KW, KH, ngang
    kiem_kich_ban(kb)
    do = {"ten": kb.get("ten"), "ngon_ngu": lang}
    with chung.buoc(_("Kiểm thư mục ảnh/giọng/nhạc", "Check images/voice/music folders")):
        kq = prep.kiem(da, kb)
    if kq["loi"]:
        raise Loi(_("Chưa dựng được: ", "Cannot render yet: ") + " | ".join(kq["loi"]))
    if x.chi_kiem:
        return 0
    do["canh_bao_thu_muc"] = kq["canh_bao"]
    wavs = kq["giong"] if kq["co_giong"] else []
    giong = bool(wavs)
    tam = Path(os.path.expanduser(x.tam)); tam.mkdir(parents=True, exist_ok=True)
    (tam / "anh").mkdir(exist_ok=True)
    if x.lam_lai:
        for f in tam.glob("f*.jpg"):
            f.unlink()

    # ---- ảnh (phóng cho nét)
    with chung.buoc(_("Chuẩn bị ảnh (phóng Lanczos cho nét)", "Prepare images (Lanczos upscale for sharpness)")):
        for i, c in enumerate(kb["canh"]):
            c["anh_url"] = "/proj/" + nang_anh(kq["anh"][i], tam / "anh" / ("a%02d.jpg" % (i + 1)), False, ngang).name
            if kq["lop"][i]:
                c["lop_url"] = "/proj/" + nang_anh(kq["lop"][i], tam / "anh" / ("a%02d.lop.png" % (i + 1)), True, ngang).name
            c["chuyen_dong"] = c.get("chuyen_dong") or chung.CHUYEN_DONG[[0, 2, 1, 3, 6, 8, 4, 7][i % 8]]
            c["hat"] = c.get("hat") or "khong"

    # ---- thời gian, phụ đề
    wav_ok = None
    if giong:
        wav_ok = []
        for w in wavs:
            if w.suffix.lower() != ".wav":
                raise Loi(_("%s chưa phải WAV 48 kHz: chạy `voice.py kich-ban.json --che-do own` để chuẩn hoá giọng trước.", "%s is not a 48 kHz WAV yet: run `voice.py scenario.json --mode own` to normalise the voice first.") % w.name)
            wav_ok.append(w)
    tinh_thoi_gian(kb, wav_ok, lang)
    tong = kb["_tong"]
    print(_("%d cảnh, %.2f giây, %s", "%d scenes, %.2f s, %s") % (len(kb["canh"]), tong, _("có giọng", "with voice") if giong else _("KHÔNG giọng (chỉ phụ đề + nhạc)", "NO voice (subtitles + music only)")))
    do.update({"tong_video_s": tong, "co_giong": giong})
    with chung.buoc(_("Mốc từng từ + chia cụm phụ đề", "Word timing + subtitle phrases")):
        tt = tinh_phu_de(kb, wav_ok, lang, not x.khong_whisper)
        chung.ghi_json(tam / "subtitles.json", tt)
        for r in tt:
            print("  %s %d [%s%s]: %s" % (_("cảnh", "scene"), r["canh"], r["cach"], "" if r.get("khop") is None else " khớp %.2f" % r["khop"], " | ".join(r["cum"])))
        do["phu_de"] = [{"canh": r["canh"], "cach": r["cach"], "khop": r.get("khop")} for r in tt]
    if giong and any(r["cach"] == "uoc-luong" for r in tt):
        print(_("  LƯU Ý: có cảnh phụ đề chỉ ước lượng (không có whisper.cpp hoặc nghe không khớp): chữ có thể lệch ~0,1-0.3 s. Cài whisper.cpp để khớp từng từ (chạy check.py); nếu whisper-cli đã cài mà vẫn ước lượng thì chương trình đó đang lỗi trên máy (thử bản dựng/model khác).",
                "  NOTE: some scenes use estimated subtitle timing (no whisper.cpp, or poor match): text may be 0.1-0.3 s off. Install whisper.cpp for word-exact timing (run check.py); if whisper-cli is installed and it still estimates, that program fails on this machine (try another build/model)."))

    # ---- âm thanh
    nh_cfg = kb.get("nhac")
    nhac_tep = None if (x.khong_nhac or nh_cfg is False) else kq["nhac"]
    with chung.buoc(_("Trộn giọng + nhạc (tự hạ nhạc khi có giọng)", "Mix voice + music (auto duck under the voice)")):
        starts = [c["t0"] + c["voice_dau"] for c in kb["canh"]]
        voice = audio.giong_ghep(starts, wav_ok, tong) if giong else __import__("numpy").zeros(int(tong * audio.SR), dtype="float32")
        if giong:
            for i, c in enumerate(kb["canh"]):
                c["amp"] = audio.bien_do(wav_ok[i], c["thoi_luong"] - c["voice_dau"] + 0.1)
                c["amp"] = [0.0] * int(round(c["voice_dau"] * 30)) + c["amp"]
        nh = None
        if nhac_tep:
            nh, ni = audio.nhac_chuan_bi(nhac_tep, tong, tam)
            do["nhac_tep"] = nhac_tep.name; do["nhac_thong_tin"] = ni
        cfg = nh_cfg if isinstance(nh_cfg, dict) else {}
        mix = tam / "am-thanh.wav"
        th = audio.tron(mix, tong, voice, nh, cfg.get("to_nho", 1.0), cfg.get("ha", 10.0))
        do["am_thanh"] = th
        print("  " + json.dumps(th, ensure_ascii=False))
        ld = do_loudnorm(mix)
        if ld:
            do["loudnorm_do"] = {k: ld[k] for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}
            print("  %s %s LUFS, %s %s dBTP" % (_("đo được", "measured"), ld["input_i"], _("đỉnh", "peak"), ld["input_tp"]))

    # ---- kịch bản cho trình duyệt
    td = kb.get("tieu_de")
    if isinstance(td, str):
        td = {"chu": td}
    if td and td.get("chu"):
        td.setdefault("t1", round(min(6.5, kb["canh"][0]["thoi_luong"]), 2))
    kb["tieu_de"] = td
    kb["tc"] = TC
    kb["chuyen_canh"] = kb.get("chuyen_canh") or "mo"
    kb_path = tam / "kb.json"
    kb_path.write_text(json.dumps(kb, ensure_ascii=False), encoding="utf-8")
    khoa = hashlib.md5((kb_path.read_bytes() + b"".join(str(p.stat().st_mtime).encode() for p in sorted((tam / "anh").iterdir())))).hexdigest()
    kf = tam / "khoa.txt"
    if kf.exists() and kf.read_text().strip() != khoa:
        for f in tam.glob("f*.jpg"):
            f.unlink()
        print(_("  Kịch bản/ảnh đã đổi so với lần trước: xoá khung cũ.", "  Scenario/images changed since last time: old frames deleted."))
    kf.write_text(khoa)
    n = int(round(tong * x.fps))

    with chung.buoc(_("Vẽ %d khung bằng Chrome (%d fps)", "Draw %d frames in Chrome (%d fps)") % (n, x.fps) if not x.thu else _("Chụp thử", "Preview")):
        from playwright.sync_api import sync_playwright
        sv = dung_may_chu(kb_path, tam / "anh")
        port = sv.server_address[1]
        t1 = time.time()
        with sync_playwright() as p:
            br, kenh = mo_trinh_duyet(p)
            do["trinh_duyet"] = kenh
            try:
                pg = br.new_page(viewport={"width": KW, "height": KH}, device_scale_factor=1)
                logs = []
                pg.on("console", lambda m: logs.append(m.text))
                pg.on("pageerror", lambda e: logs.append("PAGEERROR " + str(e)))
                pg.goto("http://127.0.0.1:%d/index.html" % port, wait_until="load")
                han_nap = time.time() + 120
                cho = 0
                while time.time() < han_nap:
                    cho += 1
                    if pg.evaluate("window.san_sang === true"):
                        break
                    le = pg.evaluate("window.loi_khung || null")
                    if le:
                        raise Loi(_("Lỗi khi dựng cảnh: ", "Error building the scene: ") + str(le)[:700])
                    time.sleep(0.3)
                else:
                    raise Loi(_("Trang không sẵn sàng sau 120 s. ", "Page not ready after 120 s. ") + str(logs[-5:]))
                print("  %s: %s | %s %.1f s" % (_("trình duyệt", "browser"), kenh, _("nạp trang + ảnh", "page + images load"), time.time() - t1))
                bad = pg.evaluate("window.kiemChu()")
                do["chu_ngoai_vung_an_toan"] = bad
                if bad:
                    print(_("  CẢNH BÁO: %d cụm phụ đề lọt ngoài vùng an toàn (hoặc quá 3 dòng): %s", "  WARNING: %d subtitle phrase(s) outside the safe area (or over 3 lines): %s") % (len(bad), json.dumps(bad[:4], ensure_ascii=False)))
                else:
                    print(_("  Vùng an toàn phụ đề: đạt (mọi cụm nằm trong x %s, y %s, tối đa 3 dòng).", "  Subtitle safe area: OK (every phrase within x %s, y %s, max 3 lines).") % (("150-1770", "740-1020") if ngang else ("90-990", "1310-1600")))
                chung.lam_nong(pg)                  # warm-up: throw-away frames until the WebGL/Chrome pipeline really draws (first start, busy GPU)
                if x.thu:
                    for old in tam.glob("thu_*.png"):
                        old.unlink()
                    for ts in [float(s) for s in x.thu.split(",") if s.strip()]:
                        f = tam / ("thu_%07.3f.png" % ts)
                        f.write_bytes(chung.chup_khung(pg, ts, png=True))
                        print("  thử", f.name)
                    for l in logs[-8:]:
                        print("  log:", l)
                    n = 0
                han = time.time() + x.han_khung
                done = 0
                t2 = time.time()
                for i in range(n):
                    f = tam / ("f%05d.jpg" % i)
                    if f.exists() and f.stat().st_size > 2000:
                        continue
                    f.write_bytes(chung.chup_khung(pg, i / x.fps, x.chat_luong))
                    done += 1
                    if done % 200 == 0:
                        print("  %s %d/%d  %.0f s  (%.1f %s)" % (_("khung", "frame"), i + 1, n, time.time() - t1, done / (time.time() - t2), _("khung/giây", "frames/s")))
                    if time.time() > han:
                        raise Loi(_("HẾT HẠN vòng chụp ở khung %d/%d: chạy lại đúng lệnh này để chụp tiếp (khung đã có được giữ).", "TIME LIMIT in the frame loop at %d/%d: run the same command again to continue (finished frames are kept).") % (i, n))
                if n:
                    do["chup_khung_s"] = round(time.time() - t2, 1); do["so_khung"] = n; do["khung_moi_giay"] = round(done / max(0.1, time.time() - t2), 1) if done else None
                    do["khung_chup_lai"] = chung.CHUP_LAI
                    if chung.CHUP_LAI:
                        print(_("  Đã chụp lại %d khung đen/trống (Chrome mới mở, GPU bận); từng khung đã được kiểm.", "  Re-captured %d black/blank frame(s) (fresh Chrome, busy GPU); every frame was checked.") % chung.CHUP_LAI)
                for l in logs[-5:]:
                    print("  log:", l)
            finally:
                br.close(); sv.shutdown()
        print("  " + _("Chrome đã đóng.", "Chrome closed."))
    if x.thu:
        luoi_thu(tam, ngang)
        return 0

    ten = re.sub(r"\W+", "-", (kb.get("ten") or "phim").lower()).strip("-") or "phim"
    ra = Path(os.path.expanduser(x.ra)) if x.ra else da / "xuat" / (ten + ".mp4")
    ra.parent.mkdir(parents=True, exist_ok=True)
    with chung.buoc(_("ffmpeg ghép khung + âm thanh ra MP4 (-14 LUFS)", "ffmpeg: frames + audio -> MP4 (-14 LUFS)")):
        local = tam / "ra.mp4"
        af = "aresample=48000,apad"
        if ld:
            af = ("loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true,aresample=48000,apad"
                  % (ld["input_i"], ld["input_tp"], ld["input_lra"], ld["input_thresh"], ld["target_offset"]))
        chung.ffmpeg(["-framerate", x.fps, "-i", tam / "f%05d.jpg", "-i", mix, "-filter_complex", "[1:a]%s[a]" % af,
                      "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", "%.3f" % tong,
                      "-c:v", "libx264", "-preset", "medium", "-crf", x.crf, "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", x.fps,
                      "-movflags", "+faststart", local], han=x.han_ffmpeg)
        I, TP = do_ebur(local)
        for vong in range(2):                                   # sửa lệch âm lượng: chỉ mã hoá lại phần tiếng (video giữ nguyên), tối đa 2 lần
            if I is None or abs(I + 14.0) <= 0.4:
                break
            delta = -14.0 - I
            print("  %s %.2f LUFS -> %s %+.2f dB" % (_("lệch", "off"), I, _("chỉnh", "adjust"), delta))
            fix = tam / "ra-fix.mp4"
            chung.ffmpeg(["-i", local, "-c:v", "copy", "-af", "volume=%.2fdB,alimiter=limit=0.84:attack=3:release=60:level=disabled" % delta, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", fix], han=x.han_ffmpeg)
            fix.replace(local)
            I, TP = do_ebur(local)
        do["lufs_final"] = I; do["true_peak_dbtp"] = TP
        print("  %s: %s LUFS, %s %s dBTP" % (_("Âm lượng bản cuối", "Final loudness"), I, _("đỉnh thật", "true peak"), TP))
        try:
            shutil.copyfile(local, ra)
        except OSError as e:
            print(_("CHÉP về %s lỗi (%s); MP4 còn ở %s", "COPY to %s failed (%s); the MP4 is still at %s") % (ra, e, local), file=sys.stderr)
            raise
        do["mp4_mb"] = round(ra.stat().st_size / 1e6, 2)
    if not x.giu_khung:
        for f in tam.glob("f*.jpg"):
            f.unlink()
        (tam / "ra.mp4").unlink(missing_ok=True)
    tk = chung.tong_ket()
    do.update(tk)
    do["mp4"] = str(ra)
    do["credit_flow_da_tieu"] = 0
    bg = licence.in_bang(licence.bang(da, kb, nhac_tep))
    print(bg)
    (ra.with_suffix(".giay-phep.txt")).write_text(bg + "\n", encoding="utf-8")
    print(_("XONG: %s (%.1f MB, %.1f giây). Credit đã tốn: 0.", "DONE: %s (%.1f MB, %.1f s). Credits spent: 0.") % (ra, do["mp4_mb"], tong))
    chung.ghi_json(x.so_do or ra.with_suffix(".so-do.json"), do)
    return 0


if __name__ == "__main__":
    chung.run(main)
