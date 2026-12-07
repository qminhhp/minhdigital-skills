# -*- coding: utf-8 -*-
"""render.py - kịch bản JSON -> video MP4 dọc 1080x1920 (người que 3D). / scenario JSON -> vertical MP4.

Chuỗi: kịch bản + giọng -> mốc từng từ + cụm phụ đề -> nhạc + hiệu ứng + trộn (tự hạ nhạc khi có tiếng)
       -> Chrome thật (Playwright) vẽ từng khung 30 fps theo thời gian do code điều khiển (tất định) -> MỘT ffmpeg ghép ra MP4 (-14 LUFS).
Chạy ở máy bạn: không tốn credit, không hình mờ. / Runs on your computer: no credits, no watermark.

  python render.py kich-ban.json --giong giong --ra xuat/video.mp4 --tam tam
  python render.py kich-ban.json --giong giong --thu 0.5,3,8      # chỉ chụp vài thời điểm ra PNG để xem (không ghép)
  python render.py --liet-ke                                      # in danh sách bối cảnh, ánh sáng, hành động, điểm neo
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
def thu_vien():
    k = chung.KHUNG
    q = (k / "que.js").read_text(encoding="utf-8")
    b = (k / "boi-canh.js").read_text(encoding="utf-8")
    hd = re.findall(r"^  (\w+)\(t[,)]", q[q.index("export const HANH_DONG"):q.index("export const DANH_SACH_HANH_DONG")], re.M)
    bc = re.findall(r"'(\w+)'", re.search(r"DANH_SACH_BOI_CANH = \[(.*?)\]", b, re.S).group(1))
    asg = re.findall(r"^  (\w+):\s*\{ nen", b[b.index("export const ANH_SANG"):], re.M)
    neo = {}
    for m in re.finditer(r"if \(loai === '(\w+)'\) \{(.*?)\n  \}\n", b, re.S):
        neo.setdefault(m.group(1), []).extend(re.findall(r"neo\('(\w+)'", m.group(2)))
    return {"hanh_dong": hd, "boi_canh": bc, "anh_sang": asg, "neo": neo,
            "bieu_cam": ["ngo", "mo_to", "hoang", "met", "nham", "vui", "cuoi", "gian", "buon", "cuoi_deu", "lanh"],
            "vat_cam": ["coc", "sach", "dien_thoai", "tui", "gio", "xe", "bong", "tao", "bien"],
            "phu_kien": ["non", "mu_luoi_trai", "mu_beret", "mu_len", "toc", "toc_bup", "toc_ngan", "kinh", "but_chi", "no", "ca_vat"],
            "ao_chi_tiet": ["co", "logo", "the_ten", "tui", "soc"],
            "nhac": ["vui", "binh_yen", "ky_bi", "hoi_hop", "hai"]}


def HL(cat, lst):
    return ", ".join(chung.hien(cat, x) for x in lst)


def goi_y(x, ds):
    m = difflib.get_close_matches(str(x), ds, n=2, cutoff=0.5)
    return (_(" Ý bạn là: ", " Did you mean: ") + ", ".join(m)) if m else ""


def kiem_kich_ban(kb, tv):
    if not kb.get("canh"):
        raise Loi(_("Kịch bản không có cảnh nào (khoá 'canh' / 'scenes').", "The scenario has no scenes (key 'scenes')."))
    for i, c in enumerate(kb["canh"], 1):
        p = _("Cảnh %d: ", "Scene %d: ") % i
        if c.get("boi_canh") not in tv["boi_canh"]:
            raise Loi(p + _("bối cảnh '%s' không có. Có: %s.", "setting '%s' unknown. Available: %s.") % (chung.hien("boi_canh", c.get("boi_canh")), HL("boi_canh", tv["boi_canh"])) + goi_y(c.get("boi_canh"), tv["boi_canh"]))
        if c.get("anh_sang", "am_toi") not in tv["anh_sang"]:
            raise Loi(p + _("ánh sáng '%s' không có. Có: %s.", "lighting '%s' unknown. Available: %s.") % (c.get("anh_sang"), HL("anh_sang", tv["anh_sang"])))
        neo = tv["neo"].get(c["boi_canh"], [])

        def kt_vt(v):
            if isinstance(v, str) and v not in neo:
                raise Loi(p + _("điểm neo '%s' không có trong %s. Có: %s. (hoặc dùng [x,y,z])", "anchor '%s' not in %s. Available: %s. (or use [x,y,z])") % (v, c["boi_canh"], HL("neo", neo)))
        for n in c.get("nhan_vat") or []:
            kt_vt(n.get("vi_tri"))
            for d in n.get("di_chuyen") or []:
                kt_vt(d.get("vi_tri"))
            for a in n.get("hanh_dong") or []:
                if a.get("kieu") not in tv["hanh_dong"]:
                    raise Loi(p + _("hành động '%s' không có. Có: %s.", "action '%s' unknown. Available: %s.") % (a.get("kieu"), HL("hanh_dong", tv["hanh_dong"])) + goi_y(a.get("kieu"), tv["hanh_dong"]))
                if a.get("bieu_cam") and a["bieu_cam"] not in tv["bieu_cam"]:
                    raise Loi(p + _("biểu cảm '%s' không có. Có: %s.", "face '%s' unknown. Available: %s.") % (a["bieu_cam"], HL("bieu_cam", tv["bieu_cam"])))
                if a.get("vat_cam") and a["vat_cam"] not in tv["vat_cam"]:
                    raise Loi(p + _("vật cầm '%s' không có. Có: %s.", "held item '%s' unknown. Available: %s.") % (a["vat_cam"], HL("vat_cam", tv["vat_cam"])))
            for pk in n.get("phu_kien") or []:
                k = pk if isinstance(pk, str) else pk.get("kieu")
                if k not in tv["phu_kien"]:
                    raise Loi(p + _("phụ kiện '%s' không có. Có: %s.", "accessory '%s' unknown. Available: %s.") % (k, HL("phu_kien", tv["phu_kien"])))
        if not c.get("cau") and not c.get("thoi_luong"):
            raise Loi(p + _("cần 'cau' (lời đọc) hoặc 'thoi_luong' (giây).", "needs 'say' (spoken line) or 'duration' (seconds)."))
    for k, v in (kb.get("dan_nhan_vat") or {}).items():
        for pk in v.get("phu_kien") or []:
            kk = pk if isinstance(pk, str) else pk.get("kieu")
            if kk not in tv["phu_kien"]:
                raise Loi(_("Nhân vật %s: phụ kiện '%s' không có.", "Character %s: accessory '%s' unknown.") % (k, kk))
    nh = kb.get("nhac")
    if isinstance(nh, dict) and nh.get("kieu") and nh["kieu"] not in tv["nhac"] and not nh.get("tep"):
        import audio
        if nh["kieu"] not in audio.ALIAS_NHAC:
            raise Loi(_("Kiểu nhạc '%s' không có. Có: %s.", "Music style '%s' unknown. Available: %s.") % (nh["kieu"], HL("nhac", tv["nhac"])))


def in_liet_ke(tv):
    print(_("BỐI CẢNH (kèm điểm neo để đặt \"vi_tri\"):", "SETTINGS (with anchors usable as \"position\"):"))
    for b in tv["boi_canh"]:
        print("  %-15s %s" % (chung.hien("boi_canh", b), HL("neo", tv["neo"].get(b, []))))
    print(_("ÁNH SÁNG: ", "LIGHTING: ") + HL("anh_sang", tv["anh_sang"]))
    print(_("HÀNH ĐỘNG: ", "ACTIONS: ") + HL("hanh_dong", tv["hanh_dong"]))
    print(_("BIỂU CẢM: ", "FACES: ") + HL("bieu_cam", tv["bieu_cam"]))
    print(_("VẬT CẦM: ", "HELD ITEMS: ") + HL("vat_cam", tv["vat_cam"]))
    print(_("PHỤ KIỆN: ", "ACCESSORIES: ") + HL("phu_kien", tv["phu_kien"]))
    import audio
    print(_("NHẠC: ", "MUSIC: ") + HL("nhac", tv["nhac"]))
    print(_("HIỆU ỨNG ÂM THANH: ", "SOUND EFFECTS: ") + HL("sfx", audio.DS_SFX))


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
            c["thoi_luong"] = round(DAU + d + (KHE if i < n - 1 else DUOI), 4)
        else:
            c["dai_giong"] = 0.0
            c["thoi_luong"] = round(uoc_thoi_luong(c, lang) + (0 if i < n - 1 else 0.5), 4)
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
def dung_may_chu(kb_json_path):
    class H(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            path = path.split("?", 1)[0]
            if path == "/kb.json":
                return str(kb_json_path)
            return str(chung.KHUNG / path.lstrip("/"))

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
    ep = {"chrome": ("chrome",), "msedge": ("msedge",), "chromium": (None,)}.get((os.environ.get("NGUOI_QUE_TRINH_DUYET") or "").lower())   # ép một loại (để thử/gỡ lỗi)
    for kenh in (ep or ("chrome", "msedge", None)):
        try:
            if kenh:
                return p.chromium.launch(channel=kenh, headless=headless, args=args), kenh
            return p.chromium.launch(headless=headless, args=args), "chromium"
        except Exception as e:
            loi.append("%s: %s" % (kenh or "chromium", str(e).splitlines()[0][:120]))
    raise Loi(_("Không mở được trình duyệt. Cài Google Chrome (hoặc dùng Edge trên Windows), hoặc chạy `python -m playwright install chromium`. Chi tiết: %s",
                "Cannot open a browser. Install Google Chrome (or use Edge on Windows), or run `python -m playwright install chromium`. Details: %s") % " | ".join(loi))


def luoi_thu(tam):
    """Ghép các ảnh thu_*.png thành một lưới (tam/preview-sheet.png) bằng sheet.py chạy riêng, có hạn cứng:
    nếu Pillow treo/lỗi thì chỉ cảnh báo, các ảnh thu_*.png vẫn dùng được."""
    import subprocess
    out = tam / "preview-sheet.png"
    try:
        r = subprocess.run([sys.executable, str(chung.GOC / "sheet.py"), "--thu-dir", str(tam), "--ra", str(out)], capture_output=True, text=True, timeout=60)
        if r.returncode == 0 and out.exists():
            print("  " + _("Lưới ảnh thử: ", "Preview sheet: ") + str(out))
            return
        print("  " + _("Không ghép được lưới: ", "Could not build the sheet: ") + (r.stderr or r.stdout)[-200:])
    except subprocess.TimeoutExpired:
        print("  " + _("Ghép lưới quá 60 s (Pillow treo?). Xem trực tiếp các ảnh thu_*.png trong ", "Sheet took over 60 s (Pillow hung?). Look at the thu_*.png images directly in ") + str(tam))


def do_am_luong(wav):
    r = chung.ffmpeg(["-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], han=180, doc=True)
    try:
        return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kich_ban", nargs="?")
    ap.add_argument("--giong", "--voice", dest="giong", default="giong", help=_("thư mục có cau-NN.wav (mặc định giong/)", "folder with cau-NN.wav (default giong/)"))
    ap.add_argument("--ra", "--out", dest="ra", default="", help=_("tệp MP4 đầu ra", "output MP4"))
    ap.add_argument("--tam", "--tmp", dest="tam", default="tam", help=_("thư mục khung tạm (ổ TRONG của máy, không đặt trên ổ mạng)", "temporary frames folder (a LOCAL disk, not a network drive)"))
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--thu", "--try", dest="thu", default="", help=_("chỉ chụp PNG các thời điểm này (giây, cách nhau dấu phẩy)", "only capture PNGs at these times (seconds, comma separated)"))
    ap.add_argument("--han-khung", "--frame-limit", dest="han_khung", type=int, default=1800, help=_("hạn cứng vòng chụp khung (giây)", "hard limit for the frame loop (seconds)"))
    ap.add_argument("--han-ffmpeg", "--ffmpeg-limit", dest="han_ffmpeg", type=int, default=900)
    ap.add_argument("--chat-luong", "--jpeg-quality", dest="chat_luong", type=int, default=94)
    ap.add_argument("--lam-lai", "--redo", dest="lam_lai", action="store_true", help=_("xoá khung cũ", "delete old frames"))
    ap.add_argument("--giu-khung", "--keep-frames", dest="giu_khung", action="store_true")
    ap.add_argument("--khong-whisper", "--no-whisper", dest="khong_whisper", action="store_true", help=_("không dùng whisper, ước lượng mốc từ", "do not use whisper, estimate word times"))
    ap.add_argument("--khong-nhac", "--no-music", dest="khong_nhac", action="store_true")
    ap.add_argument("--khong-sfx", "--no-sfx", dest="khong_sfx", action="store_true")
    ap.add_argument("--so-do", "--stats", dest="so_do", default="", help=_("ghi số đo ra tệp json", "write stats to a json file"))
    ap.add_argument("--liet-ke", "--list", dest="liet_ke", action="store_true")
    x = ap.parse_args()
    tv = thu_vien()
    if x.liet_ke:
        in_liet_ke(tv); return 0
    if not x.kich_ban:
        ap.error(_("thiếu tệp kịch bản", "missing scenario file"))
    chung.ha_uu_tien()
    import audio
    kb = chung.chuan_hoa(chung.doc_json(x.kich_ban))
    lang = kb.get("ngon_ngu") or chung.LANG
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
    do = {"ten": kb.get("ten"), "ngon_ngu": lang, "tong_video_s": tong, "co_giong": giong}

    with chung.buoc(_("Mốc từng từ + chia cụm phụ đề", "Word timing + subtitle phrases")):
        tt = tinh_phu_de(kb, wavs, giong, lang, not x.khong_whisper)
        chung.ghi_json(tam / "subtitles.json", tt)
        for r in tt:
            print("  %s %d [%s%s]: %s" % (_("cảnh", "scene"), r["canh"], r["cach"], "" if r.get("khop") is None else " khớp %.2f" % r["khop"], " | ".join(r["cum"])))
        do["phu_de"] = [{"canh": r["canh"], "cach": r["cach"], "khop": r.get("khop")} for r in tt]

    with chung.buoc(_("Nhạc nền + hiệu ứng + trộn", "Music + effects + mix")):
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
        sv = dung_may_chu(kb_path)
        port = sv.server_address[1]
        t1 = time.time()
        try:
            for _vong in range(LAN_MO_LAI):      # a lost WebGL context means a new browser; frames already saved are kept
                try:
                    with sync_playwright() as p:
                        br, kenh = mo_trinh_duyet(p)
                        do["trinh_duyet"] = kenh
                        try:
                            pg = br.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
                            logs = []
                            pg.on("console", lambda m: logs.append(m.text))
                            pg.on("pageerror", lambda e: logs.append("PAGEERROR " + str(e)))
                            pg.goto("http://127.0.0.1:%d/index.html?kb=/kb.json" % port, wait_until="load")
                            han_nap = time.time() + 120
                            while time.time() < han_nap:
                                if pg.evaluate("window.san_sang === true"):
                                    break
                                le = pg.evaluate("window.loi_khung || null")
                                if le:
                                    raise Loi(_("Lỗi khi dựng cảnh: ", "Error building the scene: ") + str(le)[:700])
                                time.sleep(0.3)
                            else:
                                raise Loi(_("Trang không sẵn sàng sau 120 s. ", "Page not ready after 120 s. ") + str(logs[-5:]))
                            gl = pg.evaluate("""()=>{const c=document.createElement('canvas');const g=c.getContext('webgl2');if(!g)return 'khong co webgl2';
                              const e=g.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'?'}""")
                            do["gl"] = gl
                            print("  GL: %s (%s) | %s %.1f s" % (gl, kenh, _("nạp trang", "page load"), time.time() - t1))
                            if "swiftshader" in str(gl).lower() or "llvmpipe" in str(gl).lower():
                                print(_("  CẢNH BÁO: máy không có GPU cho trình duyệt (vẽ bằng CPU): sẽ chậm, vài khung/giây.", "  WARNING: no GPU available to the browser (CPU drawing): it will be slow, a few frames per second."))
                            chung.lam_nong(pg)                  # warm-up: throw-away frames until the WebGL/Chrome pipeline really draws (first start, busy GPU)
                            if x.thu:
                                for old in tam.glob("thu_*.png"):
                                    old.unlink()
                                for ts in [float(s) for s in x.thu.split(",") if s.strip()]:
                                    f = tam / ("thu_%07.3f.png" % ts)
                                    f.write_bytes(chung.chup_khung(pg, ts, png=True))
                                    print("  thử", f.name, "|", pg.evaluate("document.getElementById('phude').innerText").replace("\n", " "))
                                for l in logs[-8:]:
                                    print("  log:", l)
                            if x.thu:
                                n = 0
                            han = time.time() + x.han_khung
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
        luoi_thu(tam)
        return 0

    ra = Path(os.path.expanduser(x.ra or ("xuat/" + re.sub(r"\W+", "-", (kb.get("ten") or "video").lower()).strip("-") + ".mp4")))
    ra.parent.mkdir(parents=True, exist_ok=True)
    with chung.buoc(_("ffmpeg ghép khung + âm thanh ra MP4", "ffmpeg: frames + audio -> MP4")):
        local = tam / "ra.mp4"
        af = "volume=%.2fdB,alimiter=limit=0.841:attack=3:release=60:level=disabled" % g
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
        if m:
            do["lufs_final"] = float(m[-1]); do["peak_dbfs"] = float(mp[-1]) if mp else None
            print("  %s: %s LUFS, %s %s dBFS" % (_("Âm lượng bản cuối", "Final loudness"), m[-1], _("đỉnh", "peak"), mp[-1] if mp else "?"))
        do["mp4_mb"] = round(ra.stat().st_size / 1e6, 2)
    if not x.giu_khung:
        for f in tam.glob("f*.jpg"):
            f.unlink()
        (tam / "ra.mp4").unlink(missing_ok=True)
    tk = chung.tong_ket()
    do.update(tk)
    do["mp4"] = str(ra)
    print(_("XONG: %s (%.1f MB, %.1f giây)", "DONE: %s (%.1f MB, %.1f s)") % (ra, do["mp4_mb"], tong))
    if x.so_do:
        chung.ghi_json(x.so_do, do)
    chung.ghi_json(tam / "stats.json", do)
    return 0


if __name__ == "__main__":
    chung.run(main)
