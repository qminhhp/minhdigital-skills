# -*- coding: utf-8 -*-
"""render.py - kịch bản JSON -> video MP4 3D vẽ bằng code (dọc 1080x1920 hoặc ngang 1920x1080). / scenario JSON -> 3D MP4 drawn by code.

Chuỗi: kịch bản + giọng -> mốc từng từ + cụm phụ đề -> nhạc + hiệu ứng + trộn (tự hạ nhạc khi có tiếng)
       -> Chrome thật (Playwright) vẽ từng khung 30 fps theo thời gian do code điều khiển (tất định) -> MỘT ffmpeg ghép ra MP4 (-14 LUFS).
Chạy ở máy bạn: không tốn credit, không hình mờ. / Runs on your computer: no credits, no watermark.

  python render.py kich-ban.json --giong giong --ra xuat/video.mp4 --tam tam
  python render.py kich-ban.json --giong giong --thu 0.5,3,8      # chỉ chụp vài thời điểm ra PNG để xem (không ghép); "3@2.5" = cảnh 3, giây 2,5
  python render.py kich-ban.json --phong-cach toon --thu 1,5,9   # đổi phong cách bằng MỘT từ, chụp thử
  python render.py --liet-ke                                      # in danh sách phong cách, nhân vật, bối cảnh, hành động, máy quay, ánh sáng
  CHẾ ĐỘ TỰ DO / FREE MODE (video-styles): một tệp cảnh canh.js do AI sửa từ styles/<ten>/canh.js vẽ mọi khung:
  python render.py kich-ban.json --scene-code canh.js --try 1,6,"2@3.5"    # (hoặc "scene_code": "canh.js" trong kịch bản)
  python render.py kich-ban.json --scene-code stick-world --out ra/mau.mp4 # tên phong cách = dùng thẳng styles/stick-world/canh.js
"""
import argparse
import difflib
import functools
import http.server
import json
import math
import os
import re
import shutil
import sys
import threading
import time
from pathlib import Path

import chung
from chung import _, Loi

LAN_MO_LAI = 8      # a lost WebGL context: reopen the browser (waiting 6, 12, 18, 24, 30, 30, 30 s in between) before giving up

KHE = 0.30      # khoảng nghỉ sau mỗi câu (giây)
DAU = 0.12      # giọng bắt đầu trễ so với đầu cảnh (giây): chữ lớn hiện trước một nhịp
DUOI = 0.90     # đuôi sau câu cuối


# ------------------------------------------------------------------ danh sách hợp lệ lấy thẳng từ mã khung (luôn khớp)
def _ds(txt, ten):
    m = re.search(r"(?:export )?const %s = \[(.*?)\]" % ten, txt, re.S)
    return re.findall(r"'(\w+)'", m.group(1)) if m else []


def thu_vien():
    k = chung.KHUNG
    nv = (k / "nhan-vat.js").read_text(encoding="utf-8")
    pc = (k / "phong-cach.js").read_text(encoding="utf-8")
    bc = (k / "boi-canh.js").read_text(encoding="utf-8")
    mm = (k / "may-3d.js").read_text(encoding="utf-8")
    asg = re.findall(r"^  (\w+):\s*\{ nen", bc[bc.index("export const ANH_SANG"):], re.M)
    neo = {"phong_khach": ["giua", "truoc_sofa", "canh_cua_so", "canh_ke_sach", "ben_trai", "ben_phai"]}
    for m in re.finditer(r"if \(loai === '(\w+)'\) \{(.*?)\n  \}\n", bc, re.S):
        neo.setdefault(m.group(1), []).extend(re.findall(r"neo\('(\w+)'", m.group(2)))
    return {"phong_cach": _ds(pc, "DS_PHONG_CACH"), "nhan_vat": _ds(nv, "LOAI_NHAN_VAT"), "hanh_dong": _ds(nv, "HANH_DONG"), "bieu_cam": _ds(nv, "BIEU_CAM"),
            "boi_canh": _ds(mm, "BOI_CANH_MOI") + _ds(bc, "DANH_SACH_BOI_CANH"), "camera": _ds(mm, "KIEU_CAMERA"),
            "anh_sang": ["ngay", "hoang_hon", "dem"] + [x for x in asg if x not in ("ngay", "hoang_hon")], "neo": neo,
            "huong": ["may", "phai", "trai", "xa"], "nhac": ["vui", "binh_yen", "ky_bi", "hoi_hop", "hai"]}


STYLES = chung.SKILL / "styles"       # free-mode styles: styles/<name>/{STYLE.md, canh.js, kich-ban.json, score.json, mau/}
CAM_TU_DO = [(r"\bMath\.random\s*\(", "Math.random()", "api.rand(seed) / api.rng(seed)"), (r"\bDate\.now\s*\(", "Date.now()", "t"),
             (r"\bnew\s+Date\b", "new Date", "t"), (r"\bperformance\.now\s*\(", "performance.now()", "t"),
             (r"\brequestAnimationFrame\b", "requestAnimationFrame", "the engine calls ve(t, api) for every frame"),
             (r"\bset(?:Timeout|Interval)\s*\(", "setTimeout/setInterval", "a function of t"), (r"\bnew\s+THREE\.Clock\b|\bnew\s+Clock\b", "THREE.Clock", "t")]


def ds_phong_cach_tu_do():
    """[(name, score dict or {}, first line of STYLE.md)] for every styles/<name>/ that has a canh.js."""
    out = []
    if not STYLES.is_dir():
        return out
    for d in sorted(p for p in STYLES.iterdir() if p.is_dir() and (p / "canh.js").exists()):
        sc = {}
        sc = chung.diem_phong_cach(d)
        mo = ""
        try:
            L = [ln.strip() for ln in (d / "STYLE.md").read_text(encoding="utf-8").splitlines()]
            vi = next((ln.split(":", 1)[1].strip() for ln in L if ln.startswith("Tóm tắt (VI):")), "")
            par = []
            for ln in L:
                if ln.startswith("#"):
                    continue
                if not ln:
                    if par:
                        break
                    continue
                if not ln.startswith("Tóm tắt"):
                    par.append(ln)
            en = " ".join(par)
            en = en.split(". ")[0].rstrip(".") if ". " in en else en
            if len(en) > 150:
                en = en[:147].rsplit(" ", 1)[0] + "..."
            mo = (vi if chung.LANG == "vi" and vi else en)
        except Exception:
            pass
        out.append((d.name, sc, mo))
    return out


def tim_canh_js(gt, kb_path):
    """--scene-code value or "scene_code" field -> Path of the scene file. A bare style name means styles/<name>/canh.js."""
    if not gt:
        return None
    gt = str(gt)
    if not gt.lower().endswith(".js") and (STYLES / gt / "canh.js").exists():
        return (STYLES / gt / "canh.js").resolve()
    p = Path(os.path.expanduser(gt))
    if not p.is_absolute():
        p1 = Path.cwd() / p
        p2 = Path(kb_path).resolve().parent / p if kb_path else p1
        p = p1 if p1.exists() else p2
    if not p.exists():
        co = ", ".join(n for n, _s, _m in ds_phong_cach_tu_do())
        raise Loi(_("Không thấy tệp cảnh %s. Chép một cảnh mẫu vào dự án (styles/<tên>/canh.js) hoặc dùng tên phong cách: %s.",
                    "Scene file %s not found. Copy a sample scene into the project (styles/<name>/canh.js) or use a style name: %s.") % (p, co))
    return p.resolve()


def kiem_canh_js(p):
    """Static check of the scene file: the drawing must be a function of t only (same t, same frame)."""
    loi = []
    for k, ln in enumerate(Path(p).read_text(encoding="utf-8").splitlines(), 1):
        code = re.sub(r"//.*$", "", ln)
        for pat, ten, thay in CAM_TU_DO:
            if re.search(pat, code):
                loi.append(_("  dòng %d: %s (cấm: hình phải là hàm của t; dùng %s)", "  line %d: %s (not allowed: the picture must be a function of t; use %s)") % (k, ten, thay))
    if loi:
        raise Loi(_("Tệp cảnh %s dùng thứ làm video không tất định:\n", "The scene file %s uses something that makes the video non-deterministic:\n") % Path(p).name + "\n".join(loi[:12]))
    txt = Path(p).read_text(encoding="utf-8")
    if not re.search(r"export\s+(?:async\s+)?function\s+ve\s*\(|export\s+(?:const|let)\s+ve\s*=", txt):
        raise Loi(_("Tệp cảnh %s thiếu `export function ve(t, api) { ... }`.", "The scene file %s is missing `export function ve(t, api) { ... }`.") % Path(p).name)


def kiem_tu_do(kb):
    if not kb.get("canh"):
        raise Loi(_("Kịch bản không có cảnh nào (khoá 'canh' / 'scenes').", "The scenario has no scenes (key 'scenes')."))
    for i, c in enumerate(kb["canh"], 1):
        if not c.get("cau") and not c.get("thoi_luong"):
            raise Loi(_("Cảnh %d: cần 'cau' (lời đọc) hoặc 'thoi_luong' (giây).", "Scene %d: needs 'say' (spoken line) or 'duration' (seconds).") % i)
    nh = kb.get("nhac")
    if isinstance(nh, dict) and nh.get("kieu") and not nh.get("tep"):
        import audio
        hop = ["vui", "binh_yen", "ky_bi", "hoi_hop", "hai"]
        if nh["kieu"] not in hop and nh["kieu"] not in audio.ALIAS_NHAC:
            raise Loi(_("Kiểu nhạc '%s' không có. Có: %s.", "Music style '%s' unknown. Available: %s.") % (nh["kieu"], HL("nhac", hop)))


def HL(cat, lst):
    return ", ".join(chung.hien(cat, x) for x in lst)


def goi_y(x, ds):
    m = difflib.get_close_matches(str(x), ds, n=2, cutoff=0.5)
    return (_(" Ý bạn là: ", " Did you mean: ") + ", ".join(m)) if m else ""


def kiem_kich_ban(kb, tv):
    if not kb.get("canh"):
        raise Loi(_("Kịch bản không có cảnh nào (khoá 'canh' / 'scenes').", "The scenario has no scenes (key 'scenes')."))
    pcs = tv["phong_cach"]
    if kb.get("phong_cach") and kb["phong_cach"] not in pcs:
        raise Loi(_("Phong cách '%s' không có. Có: %s.", "Style '%s' unknown. Available: %s.") % (kb["phong_cach"], ", ".join(pcs)) + goi_y(kb["phong_cach"], pcs))
    dan = kb.get("dan_nhan_vat") or {}
    for k, v in dan.items():
        if v.get("loai", "robot") not in tv["nhan_vat"]:
            raise Loi(_("Nhân vật %s: loại '%s' không có. Có: %s.", "Character %s: type '%s' unknown. Available: %s.") % (k, v.get("loai"), ", ".join(tv["nhan_vat"])))
    for i, c in enumerate(kb["canh"], 1):
        p = _("Cảnh %d: ", "Scene %d: ") % i
        if c.get("boi_canh") not in tv["boi_canh"]:
            raise Loi(p + _("bối cảnh '%s' không có. Có: %s.", "setting '%s' unknown. Available: %s.") % (c.get("boi_canh"), ", ".join(tv["boi_canh"])) + goi_y(c.get("boi_canh"), tv["boi_canh"]))
        if c.get("anh_sang") and c["anh_sang"] not in tv["anh_sang"]:
            raise Loi(p + _("ánh sáng '%s' không có. Có: %s.", "lighting '%s' unknown. Available: %s.") % (c.get("anh_sang"), ", ".join(tv["anh_sang"])) + goi_y(c.get("anh_sang"), tv["anh_sang"]))
        if c.get("phong_cach") and c["phong_cach"] not in pcs:
            raise Loi(p + _("phong cách '%s' không có. Có: %s.", "style '%s' unknown. Available: %s.") % (c["phong_cach"], ", ".join(pcs)))
        cam = c.get("camera") or {}
        if cam.get("kieu") and cam["kieu"] not in tv["camera"]:
            raise Loi(p + _("kiểu máy quay '%s' không có. Có: %s.", "camera type '%s' unknown. Available: %s.") % (cam["kieu"], ", ".join(tv["camera"])) + goi_y(cam["kieu"], tv["camera"]))
        neo = tv["neo"].get(c["boi_canh"], [])
        for n in c.get("nhan_vat") or []:
            ten = n.get("id")
            loai = n.get("loai") or (dan.get(ten) or {}).get("loai") or "robot"
            if loai not in tv["nhan_vat"]:
                raise Loi(p + _("nhân vật '%s' loại '%s' không có. Có: %s.", "character '%s' type '%s' unknown. Available: %s.") % (ten, loai, ", ".join(tv["nhan_vat"])))
            v = n.get("vi_tri")
            if isinstance(v, str) and v not in neo:
                raise Loi(p + _("điểm neo '%s' không có trong %s. Có: %s. (hoặc dùng [x,y,z])", "anchor '%s' not in %s. Available: %s. (or use [x,y,z])") % (v, c["boi_canh"], ", ".join(neo)))
            if isinstance(n.get("huong"), str) and n["huong"] not in tv["huong"]:
                raise Loi(p + _("hướng '%s' không có. Có: %s (hoặc số độ).", "facing '%s' unknown. Available: %s (or degrees).") % (n["huong"], ", ".join(tv["huong"])))
            for a in n.get("hanh_dong") or []:
                if a.get("kieu") not in tv["hanh_dong"]:
                    raise Loi(p + _("hành động '%s' không có. Có: %s.", "action '%s' unknown. Available: %s.") % (a.get("kieu"), ", ".join(tv["hanh_dong"])) + goi_y(a.get("kieu"), tv["hanh_dong"]))
                if a.get("bieu_cam") and a["bieu_cam"] not in tv["bieu_cam"]:
                    raise Loi(p + _("biểu cảm '%s' không có. Có: %s.", "face '%s' unknown. Available: %s.") % (a["bieu_cam"], ", ".join(tv["bieu_cam"])))
                if a.get("t") is None:
                    raise Loi(p + _("hành động '%s' thiếu 't' (giây bắt đầu).", "action '%s' needs 't' (start second).") % a.get("kieu"))
        if not c.get("cau") and not c.get("thoi_luong"):
            raise Loi(p + _("cần 'cau' (lời đọc) hoặc 'thoi_luong' (giây).", "needs 'say' (spoken line) or 'duration' (seconds)."))
    nh = kb.get("nhac")
    if isinstance(nh, dict) and nh.get("kieu") and nh["kieu"] not in tv["nhac"] and not nh.get("tep"):
        import audio
        if nh["kieu"] not in audio.ALIAS_NHAC:
            raise Loi(_("Kiểu nhạc '%s' không có. Có: %s.", "Music style '%s' unknown. Available: %s.") % (nh["kieu"], ", ".join(tv["nhac"])))


def in_liet_ke(tv):
    print(_("PHONG CÁCH (đổi bằng một trường \"phong_cach\"): ", "STYLES (switch with one field \"style\"): ") + HL("phong_cach", tv["phong_cach"]))
    print(_("NHÂN VẬT: ", "CHARACTERS: ") + HL("loai", tv["nhan_vat"]))
    print(_("BỐI CẢNH (kèm điểm neo để đặt \"vi_tri\"):", "SETTINGS (with anchors usable as \"position\"):"))
    for b in tv["boi_canh"]:
        print("  %-15s %s" % (chung.hien("boi_canh", b), ", ".join(chung.hien("neo", a) for a in tv["neo"].get(b, []))))
    print(_("ÁNH SÁNG: ", "LIGHTING: ") + HL("anh_sang", tv["anh_sang"]))
    print(_("HÀNH ĐỘNG: ", "ACTIONS: ") + HL("hanh_dong", tv["hanh_dong"]))
    print(_("BIỂU CẢM: ", "FACES: ") + HL("bieu_cam", tv["bieu_cam"]))
    print(_("HƯỚNG NHÌN: ", "FACING: ") + ", ".join(tv["huong"]) + _(" hoặc số độ", " or degrees"))
    print(_("MÁY QUAY: ", "CAMERA: ") + HL("camera_kieu", tv["camera"]))
    import audio
    print(_("NHẠC: ", "MUSIC: ") + HL("nhac", tv["nhac"]))
    print(_("HIỆU ỨNG ÂM THANH: ", "SOUND EFFECTS: ") + HL("sfx", audio.DS_SFX))
    try:
        bang = chung.doc_json(chung.SKILL / "data" / "diem-phong-cach.json")
        print(_("BONUS - 5 CHẤT LIỆU CỦA MỘT MÁY NHÂN VẬT KHỐI (--style; KHÔNG tính vào các phong cách tự do bên dưới; chấm theo ngưỡng cũ 6/10, xem data/diem-phong-cach.json):",
                "BONUS - 5 MATERIAL LOOKS OF ONE BLOCK-CHARACTER ENGINE (--style; NOT counted among the free-mode styles below; scored at an older 6/10 threshold, see data/diem-phong-cach.json):"))
        for k, v in bang.items():
            print("  %-10s %s" % (k, v.get("trang_thai_vi" if chung.LANG == "vi" else "trang_thai_en", "")))
    except Exception:
        pass
    ds = ds_phong_cach_tu_do()
    if ds:
        print(_("PHONG CÁCH TỰ DO (chế độ --scene-code, mỗi kiểu có canh.js mẫu chạy được trong styles/<tên>/; chỉ khoe kiểu ĐẠT):",
                "FREE-MODE STYLES (--scene-code mode, each has a working sample canh.js in styles/<name>/; only showcase the ones marked PASS):"))
        for n, sc, mo in ds:
            d = sc.get("score")
            tt = (_("ĐẠT", "PASS") if sc.get("pass") else _("CHƯA ĐẠT, đừng khoe", "NOT GOOD ENOUGH, do not showcase")) if d is not None else _("chưa chấm", "not scored")
            print("  %-22s %s%s | %s" % (n, tt, (" %.1f/10" % d) if d is not None else "", mo))
        print(_("Điểm = AI tự chấm, n=1 video mẫu mỗi kiểu, chưa có người chấm thứ hai. ĐẠT khi điểm >= 7.", "Score = the AI's own rating, n=1 sample video per style, no second rater. PASS when the score is >= 7."))


# ------------------------------------------------------------------ giọng, thời lượng, phụ đề
def uoc_thoi_luong(c, lang):
    import align
    n = len(align.tach_tu_doc(c.get("cau") or c.get("phu_de") or "", lang))
    return c.get("thoi_luong") or max(2.0, n * (0.40 if lang == "vi" else 0.36) + 0.8)


def chuan_bi_thoi_gian(kb, gd, lang):
    n = len(kb["canh"])
    wavs = [Path(gd) / ("cau-%02d.wav" % (i + 1)) if gd else None for i in range(n)]
    co = [w for w in wavs if w and w.exists()]
    if co and len(co) != n:
        raise Loi(_("Thư mục giọng có %d/%d tệp cau-NN.wav. Chạy lại voice.py cho đủ, hoặc xoá hết để dựng không giọng.", "The voice folder has %d/%d cau-NN.wav files. Run voice.py again to complete it, or delete them all to render without voice.") % (len(co), n))
    giong = bool(co)
    for i, c in enumerate(kb["canh"]):
        if giong:
            d = chung.wav_dai(wavs[i])
            c["dai_giong"] = round(d, 4)
            c["thoi_luong"] = round(max(DAU + d + (KHE if i < n - 1 else DUOI), float(c.get("thoi_luong_toi_thieu") or 0)), 4)
        else:
            c["dai_giong"] = 0.0
            c["thoi_luong"] = round(max(uoc_thoi_luong(c, lang) + (0 if i < n - 1 else 0.5), float(c.get("thoi_luong_toi_thieu") or 0)), 4)
    kb["_tong"] = round(sum(c["thoi_luong"] for c in kb["canh"]), 4)
    return giong, wavs


def tinh_phu_de(kb, wavs, giong, lang, whisper=True):
    import align
    tom_tat = []
    for i, c in enumerate(kb["canh"]):
        if giong:
            cum, mt = align.phu_de_canh(c, wavs[i], lang, DAU, whisper)
        else:                                       # không giọng: cụm đều theo ước lượng từ
            toks = align.tach_tu_doc(c.get("cau") or c.get("phu_de") or "", lang)
            moc = align.uoc_luong(toks, 0.2, c["thoi_luong"] - 0.5, lang) if toks else []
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
                    cum.append({"s": align.html_cum(hien, a, b, lang), "a": round(mh[a][0], 3), "b": round(mh[b - 1][1], 3)})
        c["cum"] = cum
        tom_tat.append({"canh": i + 1, "cach": mt.get("cach"), "khop": mt.get("khop"), "so_cum": len(cum),
                        "cum": [re.sub(r"<[^>]+>", "", x["s"]).replace("&nbsp;", " ") for x in cum]})
    return tom_tat


# ------------------------------------------------------------------ máy chủ cục bộ (module ES không nạp được từ file://)
def dung_may_chu(kb_json_path, canh_dir=None):
    canh_dir = Path(canh_dir).resolve() if canh_dir else None

    class H(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            path = path.split("?", 1)[0].split("#", 1)[0]
            if path == "/kb.json":
                return str(kb_json_path)
            if canh_dir is not None and path.startswith("/canh/"):     # free mode: the scene file and files beside it, never outside that folder
                from urllib.parse import unquote
                p = (canh_dir / unquote(path[len("/canh/"):])).resolve()
                return str(p) if (p == canh_dir or canh_dir in p.parents) else str(canh_dir / "__khong_co__")
            return str(chung.KHUNG / path.lstrip("/"))

        def guess_type(self, path):
            return "text/javascript" if str(path).endswith((".js", ".mjs")) else super().guess_type(path)

        def log_message(self, *a):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()
    sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    return sv


def mo_trinh_duyet(p, headless=True):
    """Thử Chrome thật, rồi Edge (Windows có sẵn), rồi chromium của Playwright."""
    args = ["--ignore-gpu-blocklist", "--enable-gpu-rasterization", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
            "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows"]
    loi = []
    ep = {"chrome": ("chrome",), "msedge": ("msedge",), "chromium": (None,)}.get((os.environ.get("VIDEO_3D_TRINH_DUYET") or "").lower())   # ép một loại (để thử/gỡ lỗi)
    for kenh in (ep or ("chrome", "msedge", None)):
        try:
            if kenh:
                return p.chromium.launch(channel=kenh, headless=headless, args=args), kenh
            return p.chromium.launch(headless=headless, args=args), "chromium"
        except Exception as e:
            loi.append("%s: %s" % (kenh or "chromium", str(e).splitlines()[0][:120]))
    raise Loi(_("Không mở được trình duyệt. Cài Google Chrome (hoặc dùng Edge trên Windows), hoặc chạy `python -m playwright install chromium`. Chi tiết: %s",
                "Cannot open a browser. Install Google Chrome (or use Edge on Windows), or run `python -m playwright install chromium`. Details: %s") % " | ".join(loi))


def luoi_thu(tam, ngang=False, cot=0):
    """Ghép các ảnh thu_*.png thành một lưới có nhãn giây (tam/preview-sheet.png)."""
    from PIL import Image, ImageDraw
    fs = sorted(tam.glob("thu_*.png"))
    if not fs:
        return
    cw, ch = (400, 225) if ngang else (270, 480)
    cot = cot or (4 if ngang else 6)
    hang = (len(fs) + cot - 1) // cot
    im = Image.new("RGB", (cot * cw, hang * ch), (20, 20, 20))
    for i, f in enumerate(fs):
        a = Image.open(f).convert("RGB").resize((cw, ch), Image.LANCZOS)
        d = ImageDraw.Draw(a)
        d.rectangle([0, 0, 52, 18], fill=(0, 0, 0)); d.text((4, 3), "%gs" % float(f.stem.split("_")[-1]), fill=(255, 255, 0))
        im.paste(a, ((i % cot) * cw, (i // cot) * ch))
    out = tam / "preview-sheet.png"
    im.save(out)
    print("  " + _("Lưới ảnh thử: ", "Preview sheet: ") + str(out))


def do_ebur(mp4):
    r = chung.ffmpeg(["-i", mp4, "-af", "ebur128=peak=true", "-f", "null", "-"], han=240, doc=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    mp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(m[-1]) if m else None), (float(mp[-1]) if mp else None)


def do_am_luong(wav):
    r = chung.ffmpeg(["-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], han=180, doc=True)
    try:
        return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    except Exception:
        return None


DO_LUONG_DAU = {
    "en": "# do-luong.md: processing time and AI quota per video\n\n"
          "The tool writes the first ten columns after every render. **You (the AI) fill the last two** (`usage before`, `usage after`) as `weekly% / 5-hour%`:\n"
          "in Antigravity on the command line run `agy usage`; inside the app ask the user to open View Usage and read both numbers.\n\n"
          "| date time | name | style | format | video s | processing s | processing s per video s | frames drawn per s | machine | LUFS | usage before (weekly% / 5h%) | usage after (weekly% / 5h%) |\n"
          "|---|---|---|---|---|---|---|---|---|---|---|---|\n",
    "vi": "# do-luong.md: thời gian xử lý và hạn mức AI mỗi video\n\n"
          "Máy tự ghi mười cột đầu sau mỗi lần dựng. **Bạn (AI) điền hai cột cuối** (`hạn mức trước`, `hạn mức sau`) dạng `tuần% / 5 giờ%`:\n"
          "chạy Antigravity bằng dòng lệnh thì gõ `agy usage`; chạy trong app thì nhờ người dùng mở View Usage và đọc cả hai số.\n\n"
          "| ngày giờ | tên | phong cách | khổ | giây video | giây xử lý | giây xử lý / giây video | khung vẽ/giây | máy | LUFS | hạn mức trước (tuần% / 5 giờ%) | hạn mức sau (tuần% / 5 giờ%) |\n"
          "|---|---|---|---|---|---|---|---|---|---|---|---|\n",
}


def ghi_do_luong(kb, x, giay_video, giay_may, do):
    """Mỗi lần dựng xong ghi MỘT dòng vào do-luong.md ở thư mục đang chạy (chức năng 14). Không ghi khoá, không ghi đường dẫn cá nhân. / One row per finished render."""
    import platform
    f = Path("do-luong.md")
    if not f.exists():
        f.write_text(DO_LUONG_DAU[chung.LANG], encoding="utf-8")
    pcs = sorted({(c.get("phong_cach") or kb.get("phong_cach") or "?") for c in kb.get("canh", [])})
    if kb.get("_tu_do"):
        pcs = ["free:" + kb["_tu_do"]]
    cs = do.get("chup_khung_s") or 0
    nk = do.get("so_khung") or 0
    may = "%s %s %s" % (platform.system(), platform.machine(), platform.processor() or "")
    row = "| %s | %s | %s | %s | %.1f | %.1f | %.2f | %.1f | %s | %s | | |\n" % (
        time.strftime("%Y-%m-%d %H:%M"), (kb.get("ten") or "video")[:40].replace("|", "/"), (x.phong_cach if not kb.get("_tu_do") else "") or "+".join(pcs),
        (_("ngang 1920x1080", "landscape 1920x1080") if kb.get("ngang") else _("dọc 1080x1920", "vertical 1080x1920")), giay_video, giay_may, giay_may / max(giay_video, 0.1),
        (nk / cs) if cs else 0.0, may.strip(), do.get("lufs_final", "?"))
    with open(f, "a", encoding="utf-8") as fh:
        fh.write(row)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kich_ban", nargs="?")
    ap.add_argument("--giong", "--voice", dest="giong", default="giong", help=_("thư mục có cau-NN.wav (mặc định giong/)", "folder with cau-NN.wav (default giong/)"))
    ap.add_argument("--ra", "--out", dest="ra", default="", help=_("tệp MP4 đầu ra", "output MP4"))
    ap.add_argument("--tam", "--tmp", dest="tam", default="tam", help=_("thư mục khung tạm (ổ TRONG của máy, không đặt trên ổ mạng)", "temporary frames folder (a LOCAL disk, not a network drive)"))
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--thu", "--try", dest="thu", default="", help=_("chỉ chụp PNG các thời điểm này (giây, cách nhau dấu phẩy)", "only capture PNGs at these times (seconds, comma separated)"))
    ap.add_argument("--han-khung", "--frame-limit", dest="han_khung", type=int, default=1800, help=_("hạn cứng vòng chụp khung (giây)", "hard limit for the frame loop (seconds)"))
    ap.add_argument("--han-ffmpeg", "--ffmpeg-limit", dest="han_ffmpeg", type=int, default=0, help=_("hạn cứng ffmpeg ghép (giây); 0 = tự động: 900 s nhân với tải máy / số nhân (tối đa 3600 s)", "hard limit of the assembling ffmpeg (seconds); 0 = automatic: 900 s times load / cores (at most 3600 s)"))
    ap.add_argument("--chat-luong", "--jpeg-quality", dest="chat_luong", type=int, default=94)
    ap.add_argument("--lam-lai", "--redo", dest="lam_lai", action="store_true", help=_("xoá khung cũ", "delete old frames"))
    ap.add_argument("--giu-khung", "--keep-frames", dest="giu_khung", action="store_true")
    ap.add_argument("--khong-whisper", "--no-whisper", dest="khong_whisper", action="store_true", help=_("không dùng whisper, ước lượng mốc từ", "do not use whisper, estimate word times"))
    ap.add_argument("--khong-nhac", "--no-music", dest="khong_nhac", action="store_true")
    ap.add_argument("--khong-sfx", "--no-sfx", dest="khong_sfx", action="store_true")
    ap.add_argument("--so-do", "--stats", dest="so_do", default="", help=_("ghi số đo ra tệp json", "write stats to a json file"))
    ap.add_argument("--phong-cach", "--style", dest="phong_cach", default="", help=_("ép MỌI cảnh dùng phong cách này (low_poly, toon, dat_set, giay_cat, tay_ve)", "force EVERY scene to this style (low_poly, toon, dat_set, giay_cat, tay_ve)"))
    ap.add_argument("--ngang", "--landscape", dest="ngang", action="store_true", help=_("khung ngang 16:9 1920x1080", "landscape 16:9 1920x1080"))
    ap.add_argument("--khong-soat", "--no-qa", dest="khong_soat", action="store_true", help=_("bỏ kiểm cháy sáng/mặt hướng máy", "skip the burn-out / face-to-camera check"))
    ap.add_argument("--liet-ke", "--list", dest="liet_ke", action="store_true")
    ap.add_argument("--canh", "--scene-code", dest="canh_js", default="", help=_("CHẾ ĐỘ TỰ DO: tệp cảnh .js (export function ve(t, api)) hoặc tên phong cách trong styles/", "FREE MODE: scene file .js (export function ve(t, api)) or a style name from styles/"))
    x = ap.parse_args()
    if not x.han_ffmpeg:                       # automatic: a busy machine (load above its core count) gets a longer limit, 900..3600 s
        try:
            x.han_ffmpeg = int(min(3600, max(900, 900 * os.getloadavg()[0] / max(1, os.cpu_count() or 1))))
        except Exception:                      # Windows has no getloadavg
            x.han_ffmpeg = 900
    tv = thu_vien()
    if x.liet_ke:
        in_liet_ke(tv); return 0
    if not x.kich_ban:
        ap.error(_("thiếu tệp kịch bản", "missing scenario file"))
    chung.ha_uu_tien()
    import audio
    kb = chung.nap_kich_ban(x.kich_ban)
    lang = kb.get("ngon_ngu") or chung.LANG
    canh_js = tim_canh_js(x.canh_js or kb.get("scene_code") or kb.get("canh_js"), x.kich_ban)
    if canh_js:                                   # FREE MODE: the scene file draws everything; scenes keep their own extra fields (original keys)
        kiem_canh_js(canh_js)
        tho = chung.doc_json(x.kich_ban)
        tho_canh = tho.get("scenes") or tho.get("canh") or []
        for c, r in zip(kb["canh"], tho_canh):
            c["_tho"] = r
        kb["_tu_do"] = canh_js.parent.name if canh_js.parent.parent.name == "styles" else (str(kb.get("phong_cach") or "") or canh_js.stem)
        if canh_js.parent.parent.name != "styles" and kb.get("phong_cach"):
            kb["_tu_do"] = str(kb["phong_cach"])
        print(_("CHẾ ĐỘ TỰ DO: tệp cảnh %s (phong cách %s)", "FREE MODE: scene file %s (style %s)") % (canh_js, kb["_tu_do"]))
        if x.phong_cach:
            print(_("  (bỏ qua --style: ở chế độ tự do phong cách nằm trong tệp cảnh)", "  (--style ignored: in free mode the style lives in the scene file)"))
            x.phong_cach = ""
    if x.phong_cach and not canh_js:
        kb["phong_cach"] = chung.EN["phong_cach"].get(x.phong_cach, x.phong_cach)
        for c in kb["canh"]:
            c.pop("phong_cach", None)
    if x.ngang:
        kb["khung"] = "ngang"
    kb["ngang"] = chung.la_ngang(kb)
    KW, KH = chung.kich_thuoc(kb)
    for c in kb["canh"]:                      # đặc tả cảnh (scene-spec.json): nhúng thẳng vào kịch bản đưa cho máy dựng
        sp = c.get("spec")
        if isinstance(sp, str):
            pp = Path(sp) if Path(sp).is_absolute() else Path(x.kich_ban).resolve().parent / sp
            if not pp.exists():
                raise Loi(_("Không thấy tệp đặc tả cảnh: %s", "Scene spec file not found: %s") % pp)
            c["spec"] = chung.doc_json(pp)
        tr = c.get("tracks")                      # đường chuyển động từng 0,5 giây của máy quay (tracks-CB-N.json): máy quay khớp từng nhịp với bản Blender
        if isinstance(tr, str):
            pp = Path(tr) if Path(tr).is_absolute() else Path(x.kich_ban).resolve().parent / tr
            if not pp.exists():
                raise Loi(_("Không thấy tệp đường chuyển động: %s", "Tracks file not found: %s") % pp)
            tr = chung.doc_json(pp)
        if isinstance(tr, dict) and tr.get("camera"):
            cm = tr["camera"]
            vf = ((c.get("spec") or {}).get("camera") or {}).get("vfov_deg")
            if not vf:
                lens = cm.get("lens_mm") if not isinstance(cm.get("lens_mm"), list) else cm["lens_mm"][0]
                vf = 2 * math.degrees(math.atan(18.0 / float(lens or 30)))
            ks = [{"t": t, "pos": p_, "nhin": l_, "fov": vf} for t, p_, l_ in zip(tr["t"], cm["pos"], cm["look_at"])]
            c.setdefault("camera", {})
            if c["camera"].get("kieu") in (None, "spec", "khoa") and not c["camera"].get("khoa"):
                c["camera"]["kieu"] = "khoa"; c["camera"]["khoa"] = ks; c["camera"]["fov"] = vf
            if isinstance(cm.get("dof"), dict) and not c["camera"].get("dof"):
                c["camera"]["dof"] = {"fstop": cm["dof"].get("fstop") or 2.8}
        c.pop("tracks", None)
    if canh_js:
        kiem_tu_do(kb)
    else:
        kiem_kich_ban(kb, tv)
    tam = Path(os.path.expanduser(x.tam)); tam.mkdir(parents=True, exist_ok=True)
    if x.lam_lai:
        for f in tam.glob("f*.jpg"):
            f.unlink()
    giong, wavs = chuan_bi_thoi_gian(kb, x.giong if x.giong and Path(x.giong).exists() else None, lang)
    tong = kb["_tong"]
    t0_canh, t = [], 0.0
    for c in kb["canh"]:
        t0_canh.append(t); t += c["thoi_luong"]
    print(_("%d cảnh, %.2f giây, %s", "%d scenes, %.2f s, %s") % (len(kb["canh"]), tong, _("có giọng", "with voice") if giong else _("KHÔNG giọng (chỉ phụ đề + nhạc)", "NO voice (subtitles + music only)")))
    do = {"ten": kb.get("ten"), "ngon_ngu": lang, "tong_video_s": tong, "co_giong": giong, "khung": "%dx%d" % (KW, KH), "phong_cach": ("free:" + kb["_tu_do"]) if canh_js else (kb.get("phong_cach") or "low_poly")}
    if canh_js:
        do["tep_canh"] = canh_js.name

    with chung.buoc(_("Mốc từng từ + chia cụm phụ đề", "Word timing + subtitle phrases")):
        tt = tinh_phu_de(kb, wavs, giong, lang, not x.khong_whisper)
        chung.ghi_json(tam / "subtitles.json", tt)
        for r in tt:
            print("  %s %d [%s%s]: %s" % (_("cảnh", "scene"), r["canh"], r["cach"], "" if r.get("khop") is None else " khớp %.2f" % r["khop"], " | ".join(r["cum"])))
        do["phu_de"] = [{"canh": r["canh"], "cach": r["cach"], "khop": r.get("khop")} for r in tt]

    with chung.buoc(_("Nhạc nền + hiệu ứng + trộn", "Music + effects + mix")):
        if x.thu:                                   # preview only (--try): no music, no mix, no loudness pass (17/12/2026, request S5)
            thong, g, mix = None, 0.0, None
        else:
            nh = kb.get("nhac", {"kieu": "binh_yen"})
            if x.khong_nhac or nh is False:
                nh = False
            elif isinstance(nh, str):
                nh = {"kieu": nh}
            elif nh is None or nh is True:
                nh = {"kieu": "binh_yen"}
            ev = [] if x.khong_sfx else audio.sfx_tu_dong(kb, t0_canh)
            gv = [(t0_canh[i] + DAU, wavs[i]) for i in range(len(wavs))] if giong else []
            mix = tam / "am-thanh.wav"
            thong = audio.tron(mix, tong, gv, ev, nh)
            do["am_thanh"] = thong
            print("  " + json.dumps(thong, ensure_ascii=False))
            ld = do_am_luong(mix)
            g = 0.0
            if ld:
                g = max(-12.0, min(20.0, -14.0 - float(ld["input_i"])))
                do["loudnorm_do"] = ld["input_i"]; do["gain_db"] = round(g, 2)
                print("  %s %s LUFS, %s %+.2f dB" % (_("đo được", "measured"), ld["input_i"], _("tăng", "gain"), g))

    kb_path = tam / "kb.json"
    kb_path.write_text(json.dumps(kb, ensure_ascii=False), encoding="utf-8")
    n = int(round(tong * x.fps))

    with chung.buoc(_("Vẽ %d khung bằng Chrome (30 fps)", "Draw %d frames in Chrome (30 fps)") % n if not x.thu else _("Chụp thử", "Preview")):
        from playwright.sync_api import sync_playwright
        sv = dung_may_chu(kb_path, canh_js.parent if canh_js else None)
        port = sv.server_address[1]
        t1 = time.time()
        try:
            for _vong in range(LAN_MO_LAI):      # a lost WebGL context means a new browser; frames already saved are kept
                try:
                    with sync_playwright() as p:
                        br, kenh = mo_trinh_duyet(p)
                        do["trinh_duyet"] = kenh
                        try:
                            pg = br.new_page(viewport={"width": KW, "height": KH}, device_scale_factor=1)
                            logs = []
                            pg.on("console", lambda m: logs.append(m.text))
                            pg.on("pageerror", lambda e: logs.append("PAGEERROR " + str(e)))
                            if canh_js:
                                from urllib.parse import quote
                                trang = "tu-do.html?kb=/kb.json&canh=/canh/%s%%3Fv%%3D%d" % (quote(canh_js.name), int(canh_js.stat().st_mtime))
                            else:
                                trang = "index.html?kb=/kb.json"
                            pg.goto("http://127.0.0.1:%d/%s" % (port, trang), wait_until="load")
                            han_nap = time.time() + 120
                            while time.time() < han_nap:
                                if pg.evaluate("window.san_sang === true"):
                                    break
                                le = pg.evaluate("window.loi_khung || null")
                                if le:
                                    raise Loi(_("Lỗi khi dựng cảnh: ", "Error building the scene: ") + str(le)[:1200])
                                time.sleep(0.3)
                            else:
                                raise Loi(_("Trang không sẵn sàng sau 120 s. ", "Page not ready after 120 s. ") + str(logs[-5:]))
                            if canh_js:                          # free mode: one test frame first, so an error in ve() is reported with its line
                                try:
                                    pg.evaluate("t=>window.veKhung(t)", 0.0)
                                except Exception as e:
                                    le = pg.evaluate("window.loi_khung || null")
                                    raise Loi(_("Lỗi trong tệp cảnh: ", "Error in the scene file: ") + str(le or e)[:1200])
                            gl = pg.evaluate("window.gl_ten()")
                            bad = pg.evaluate("window.kiemChu()")
                            do["chu_ngoai_vung_an_toan"] = bad
                            if bad:
                                print(_("  CẢNH BÁO: %d cụm phụ đề lọt ngoài vùng an toàn (hoặc quá 3 dòng): %s", "  WARNING: %d subtitle phrase(s) outside the safe area (or over 3 lines): %s") % (len(bad), json.dumps(bad[:3])))
                            do["gl"] = gl
                            print("  GL: %s (%s) | %s %.1f s" % (gl, kenh, _("nạp trang", "page load"), time.time() - t1))
                            if "swiftshader" in str(gl).lower() or "llvmpipe" in str(gl).lower():
                                print(_("  CẢNH BÁO: máy không có GPU cho trình duyệt (vẽ bằng CPU): sẽ chậm, vài khung/giây.", "  WARNING: no GPU available to the browser (CPU drawing): it will be slow, a few frames per second."))
                            chung.lam_nong(pg)                  # warm-up: throw-away frames until the WebGL/Chrome pipeline really draws (first start, busy GPU)
                            if x.thu:
                                for old in tam.glob("thu_*.png"):
                                    old.unlink()
                                def _tg(tok):                        # "12.5" = giây toàn video; "3@2.5" = cảnh 3, giây 2,5 trong cảnh
                                    tok = tok.strip()
                                    if "@" in tok:
                                        a_, b_ = tok.split("@")
                                        return t0_canh[int(a_) - 1] + float(b_)
                                    return float(tok)
                                for ts in [_tg(s) for s in x.thu.split(",") if s.strip()]:
                                    f = tam / ("thu_%07.3f.png" % ts)
                                    f.write_bytes(chung.chup_khung(pg, ts, png=True))
                                    print("  thử", f.name)
                                for l in logs[-8:]:
                                    print("  log:", l)
                            if x.thu:
                                n = 0
                            han = time.time() + x.han_khung
                            thong = []
                            if not x.khong_soat:
                                mocs = [round(k * 0.5, 2) for k in range(0, 7)] + [float(k) for k in range(4, int(tong) + 1)]
                                for ts in sorted(set(m for m in mocs if m < tong - 0.02)):
                                    r = pg.evaluate("t=>window.thongTin(t)", ts); r["t"] = ts; thong.append(r)
                                chung.ghi_json(tam / "thong-tin.json", thong)
                                do["thong_ke_ve"] = pg.evaluate("window.thongKe()")
                            done = 0
                            for i in range(n):
                                f = tam / ("f%05d.jpg" % i)
                                if f.exists() and f.stat().st_size > 2000:
                                    continue
                                f.write_bytes(chung.chup_khung(pg, i / x.fps, x.chat_luong))
                                done += 1
                                if done % 200 == 0:
                                    print("  %s %d/%d  %.0f s  (%.1f %s)" % (_("khung", "frame"), i + 1, n, time.time() - t1, done / (time.time() - t1), _("khung/giây", "frames/s")))
                                if time.time() > han:
                                    raise Loi(_("HẾT HẠN vòng chụp ở khung %d/%d: chạy lại đúng lệnh này để chụp tiếp (khung đã có được giữ).", "TIME LIMIT in the frame loop at %d/%d: run the same command again to continue (finished frames are kept).") % (i, n))
                            do["chup_khung_s"] = round(time.time() - t1, 1); do["so_khung"] = n
                            do["khung_chup_lai"] = chung.CHUP_LAI
                            if chung.CHUP_LAI:
                                print(_("  Đã chụp lại %d khung đen/trống (Chrome mới mở, GPU bận); từng khung đã được kiểm.", "  Re-captured %d black/blank frame(s) (fresh Chrome, busy GPU); every frame was checked.") % chung.CHUP_LAI)
                            if thong and not x.thu:
                                import qa3d
                                do["soat_3d"] = qa3d.soat(tam, thong, x.fps)
                            for l in logs[-5:]:
                                print("  log:", l)
                        finally:
                            br.close()
                    break
                except chung.GLMat as e:
                    if _vong == LAN_MO_LAI - 1:
                        raise Loi(_("Chrome mất ngữ cảnh WebGL liên tục dù đã mở lại trình duyệt %d lần (GPU đang bận hoặc lỗi). KHÔNG xuất video. Đóng bớt chương trình dùng GPU (trình duyệt khác, game, phần mềm dựng) rồi chạy lại đúng lệnh này; khung đã chụp xong được giữ.",
                                    "Chrome keeps losing its WebGL context although the browser was reopened %d times (busy or faulty GPU). NO video was written. Close programs that use the GPU (other browsers, games, editors) and run the same command again; finished frames are kept.") % LAN_MO_LAI)
                    print("  " + str(e) + " " + _("Chờ %d giây rồi mở lại.", "Waiting %d s, then reopening.") % min(30, 6 * (_vong + 1)), flush=True)
                    chung.CHUP_LAI += 1
                    time.sleep(min(30, 6 * (_vong + 1)))
        finally:
            sv.shutdown()
        print("  " + _("Chrome đã đóng.", "Chrome closed."))
    if x.thu:
        luoi_thu(tam, kb.get('ngang'))
        return 0

    ra = Path(os.path.expanduser(x.ra or ("xuat/" + re.sub(r"\W+", "-", (kb.get("ten") or "video").lower()).strip("-") + ".mp4")))
    ra.parent.mkdir(parents=True, exist_ok=True)
    with chung.buoc(_("ffmpeg ghép khung + âm thanh ra MP4", "ffmpeg: frames + audio -> MP4")):
        local = tam / "ra.mp4"
        af = "volume=%.2fdB,alimiter=limit=0.794:attack=3:release=60:level=disabled" % g
        chung.ffmpeg(["-framerate", x.fps, "-i", tam / "f%05d.jpg", "-i", mix, "-filter_complex", "[1:a]%s,apad[a]" % af,
                      "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", "%.3f" % tong,
                      "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", x.fps,
                      "-movflags", "+faststart", local], han=x.han_ffmpeg)
        try:
            shutil.copyfile(local, ra)
        except OSError as e:
            print(_("CHÉP về %s lỗi (%s); MP4 còn ở %s", "COPY to %s failed (%s); the MP4 is still at %s") % (ra, e, local), file=sys.stderr)
            raise
        r2 = chung.ffmpeg(["-i", ra, "-af", "ebur128=peak=true", "-f", "null", "-"], han=180, doc=True)
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r2.stderr)
        mp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r2.stderr)
        if m and abs(float(m[-1]) + 14.0) > 0.3:            # bản ngắn: đo lại rồi chỉnh âm lượng MỘT lần nữa (chỉ trộn lại tiếng, giữ nguyên hình)
            g2 = -14.0 - float(m[-1])
            print("  " + _("Âm lượng %s LUFS lệch mục tiêu -14: chỉnh thêm %+.2f dB (chỉ tiếng).", "Loudness %s LUFS is off the -14 target: adjusting %+.2f dB (audio only).") % (m[-1], g2))
            ra2 = local.with_name("ra2.mp4")
            chung.ffmpeg(["-i", local, "-c:v", "copy", "-af", "volume=%.2fdB,alimiter=limit=0.794:attack=3:release=60:level=disabled" % g2, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", ra2], han=x.han_ffmpeg)
            shutil.copyfile(ra2, ra); ra2.unlink(missing_ok=True)
            r2 = chung.ffmpeg(["-i", ra, "-af", "ebur128=peak=true", "-f", "null", "-"], han=180, doc=True)
            m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r2.stderr); mp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r2.stderr)
            print("  " + _("Sau khi chỉnh: %s LUFS, đỉnh %s dBFS", "After adjusting: %s LUFS, peak %s dBFS") % (m[-1] if m else "?", mp[-1] if mp else "?"))
        if m:
            do["lufs_final"] = float(m[-1]); do["peak_dbfs"] = float(mp[-1]) if mp else None
            print("  %s: %s LUFS, %s %s dBFS" % (_("Âm lượng bản cuối", "Final loudness"), m[-1], _("đỉnh", "peak"), mp[-1] if mp else "?"))
        do["mp4_mb"] = round(ra.stat().st_size / 1e6, 2)
    if not x.giu_khung:
        for f in tam.glob("f*.jpg"):
            f.unlink()
        (tam / "ra.mp4").unlink(missing_ok=True)
    try:
        import licence
        gb = licence.bang(Path(x.kich_ban).resolve().parent, kb, x.giong if giong else None, None)
        bt = licence.in_bang(gb)
        print(bt)
        ra.with_suffix(".giay-phep.txt").write_text(bt + "\n", encoding="utf-8")
    except Exception as e:                      # bảng giấy phép lỗi không được làm hỏng video
        print(_("  (không ghi được bảng giấy phép: %s)", "  (could not write the licence table: %s)") % e)
    tk = chung.tong_ket()
    do.update(tk)
    do["mp4"] = str(ra)
    try:
        ghi_do_luong(kb, x, tong, tk["tong_s"], do)
    except Exception as e:                      # ghi đo lường lỗi không được làm hỏng video
        print(_("  (không ghi được do-luong.md: %s)", "  (could not write do-luong.md: %s)") % e)
    print(_("XONG: %s (%.1f MB, %.1f giây)", "DONE: %s (%.1f MB, %.1f s)") % (ra, do["mp4_mb"], tong))
    if x.so_do:
        chung.ghi_json(x.so_do, do)
    chung.ghi_json(tam / "stats.json", do)
    return 0


if __name__ == "__main__":
    chung.run(main)
