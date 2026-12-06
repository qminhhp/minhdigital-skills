# -*- coding: utf-8 -*-
"""Soát chính tả chữ sẽ in lên video, trước khi dựng.

    python soat-chu.py ke-hoach/<tên>.json [--du-an D]

Tường thuật: nghe lại từng câu đã chọn bằng whisper medium, so với chữ model nhỏ đã bóc trong phan-tich/<clip>.loi.json.
Thẻ chữ: kiểm từng thẻ "chu" theo quy tắc âm tiết tiếng Việt.
Lần nghe thứ hai (Mốc 4): nghe lại CẢ giọng đã cắt ghép như dung.py sẽ dựng, có độ tin từng từ; chỗ lần 1 và lần 2 lệch nhau thì đưa vào can_hoi_nguoi_dung.
Ra: ke-hoach/<tên>.soat-chu.json (de_nghi_sua_tu, khac_do_dai, can_hoi_nguoi_dung, do_tin_thap, cau_hash) và in tóm tắt.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import difflib
import hashlib
import importlib.util
import json
import re
import unicodedata
import wave
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, doc_json, ffmpeg

DEM_DAU = 0.10
DEM_CUOI = 0.12

ONSET = r"(?:ngh|ng|gh|gi|kh|nh|ph|th|tr|ch|qu|[bcdđghklmnpqrstvx])?"
NHAN = "aăâeêioôơuưy"
CODA = r"(?:ng|nh|ch|c|m|n|p|t)?"
SAC_NANG = {"́", "̣"}
TONE = {"́", "̀", "̉", "̃", "̣"}


def chuan(w):
    return re.sub(r"[^\w]", "", w.lower())


def am_tiet_hop_le(w):
    """True nếu w (một từ) là âm tiết tiếng Việt hợp lệ theo quy tắc ghép vần cơ bản; từ có số thì không xét."""
    t = unicodedata.normalize("NFC", re.sub(r"[^\w]", "", w.lower()))
    if not t or any(ch.isdigit() for ch in t):
        return True
    d = unicodedata.normalize("NFD", t)
    dau = [ch for ch in d if unicodedata.category(ch) == "Mn" and ch in TONE]
    if len(dau) > 1:
        return False
    nen = unicodedata.normalize("NFC", "".join(ch for ch in d if ch not in TONE))
    m = re.fullmatch(r"(%s)([%s]+)(%s)" % (ONSET, NHAN, CODA), nen)
    if not m:
        return False
    on, van, coda = m.groups()
    if coda in ("c", "ch", "p", "t") and not (dau and dau[0] in SAC_NANG):
        return False
    if on == "k" and not re.match(r"[eêiy]", van):
        return False
    if on == "c" and re.match(r"[eêiy]", van):
        return False
    if on in ("gh",) and not re.match(r"[eêi]", van):
        return False
    if on == "ngh" and not re.match(r"[eêi]", van):
        return False
    return True


DON_VI = {"km", "kg", "cm", "mm", "ml", "bpm", "m", "g", "s", "h"}
# từ mượn phổ biến, không phải tên riêng: không hỏi người dùng nữa (mã, giá, số đo, tên riêng VẪN hỏi)
TU_MUON = {"video", "clip", "app", "online", "offline", "wifi", "email", "internet", "website", "link", "game", "ok"}
HOI_BO = []                  # các mục đã bỏ khỏi danh sách hỏi (có lý do), ghi vào .soat-chu.json để minh bạch


_TD = None


def tu_dien():
    """Kho âm tiết tiếng Việt thường gặp (du-lieu/am-tiet-vi.txt). Thiếu file thì trả tập rỗng và bỏ qua bước này."""
    global _TD
    if _TD is None:
        f = Path(__file__).resolve().parent.parent / "du-lieu" / "am-tiet-vi.txt"
        _TD = set(f.read_text(encoding="utf-8").split()) if f.exists() else set()
    return _TD


def la_tu_la(w):
    """True nếu w là chữ (không số, không đơn vị) mà kho âm tiết không có: có thể là nghe sai dù hai model nghe giống nhau."""
    t = unicodedata.normalize("NFC", re.sub(r"[^\w]", "", w.lower()))
    td = tu_dien()
    return bool(td) and t.isalpha() and t not in td


def la_ma_so(w):
    t = re.sub(r"[^\w]", "", w)
    return any(ch.isdigit() for ch in t)


def doc_loi(du_an, clip, cache):
    if clip not in cache:
        f = Path(du_an) / "phan-tich" / (clip + ".loi.json")
        if not f.exists():
            raise Loi("Chưa có phan-tich/%s.loi.json: chạy boc-loi.py (footage-analysis) trước." % clip)
        cache[clip] = doc_json(f)
    return cache[clip]


def khoang(c, w):
    a = c.get("tu_tu") or 1
    b = c.get("den_tu") or len(w)
    ws = w[a - 1:b]
    bd = max(0.0, ws[0]["tu"] - DEM_DAU)
    kt = ws[-1]["den"] + DEM_CUOI
    if b < len(w):
        kt = min(kt, w[b]["tu"] - 0.02)
    if a > 1:
        bd = max(bd, w[a - 2]["den"] + 0.02)
    return bd, max(kt, ws[-1]["den"] + 0.06), ws


def nghe_lai(mo_hinh, f, bd, kt, tam, nho=""):
    wav = tam / "soat.wav"
    ffmpeg(["-i", f, "-vn", "-ss", "%.3f" % bd, "-t", "%.3f" % (kt - bd), "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav], han=300)
    import numpy as np
    with wave.open(str(wav)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype("float32") / 32768
    segs, _ = mo_hinh.transcribe(a, language="vi", beam_size=5, word_timestamps=False, vad_filter=False)
    kq = " ".join(s.text.strip() for s in segs).strip()
    if nho and _giong_nhau(nho, kq) < 0.2:
        # Gần như không trùng chữ nào với model nhỏ: hay là whisper "bịa" câu quen thuộc ("hãy đăng ký cho kênh…") trên đoạn nhiễu, gặp ở Windows.
        # Nghe lại bằng cấu hình chặt hơn (lọc đoạn không có tiếng, không nhớ câu trước, nhiệt độ 0, loại bản lặp), lấy bản giống model nhỏ hơn.
        try:
            segs2, _ = mo_hinh.transcribe(a, language="vi", beam_size=5, word_timestamps=False, vad_filter=True,
                                          condition_on_previous_text=False, temperature=0.0, compression_ratio_threshold=2.0, no_speech_threshold=0.5)
            kq2 = " ".join(s.text.strip() for s in segs2).strip()
            if kq2 and _giong_nhau(nho, kq2) > _giong_nhau(nho, kq):
                kq = kq2
        except Exception:
            pass
    return kq


def _giong_nhau(a, b):
    ta = [chuan(t) for t in a.split() if chuan(t)]
    tb = [chuan(t) for t in b.split() if chuan(t)]
    return difflib.SequenceMatcher(a=ta, b=tb, autojunk=False).ratio() if ta and tb else 0.0


def so(ws_nho, text_lon):
    """So từ model nhỏ với bản medium. Trả (cặp sửa, lệch_nhiều, tỉ_lệ_giống, từ_lớn)."""
    a = [chuan(t["w"]) for t in ws_nho]
    toks = text_lon.split()
    b = [chuan(t) for t in toks]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    cap = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                nho = ws_nho[i1 + k]["w"]
                lon = re.sub(r"[,.;:…?!]+$", "", toks[j1 + k])
                if chuan(nho) != chuan(lon) and chuan(lon):
                    cap.append((re.sub(r"[,.;:…?!]+$", "", nho), lon))
    return cap, sm.ratio(), toks


def medium_cache(tam, mo_hinh_ten="medium"):
    f = tam / "medium-cache.json"
    try:
        return f, json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return f, {}


def tach_tu_hien(c, ws, sua, tl=None):
    """Chữ SẼ IN LÊN HÌNH cho từng từ của câu (đúng như dung.py): sua_cau theo vị trí (ưu tiên), rồi sua_tu theo từ, rồi tra_loi của người dùng (tl).
    Trả ([(vị_trí_từ, [token...])], {vị_trí_bị_gộp: vị_trí_từ_đầu}); token rỗng nghĩa là từ bị bỏ; số whisper tách rời (\"3\" + \",5\") đã gộp thành một từ."""
    a0 = c.get("tu_tu") or 1
    sc = chung.sua_cau_cua(c)
    sua_c = {chuan(k): v for k, v in (sua or {}).items()}
    hien = []
    for k, t in enumerate(ws):
        vt = a0 + k
        w = re.sub(r"[,.;:…]+$", "", t["w"])
        if vt in sc:
            txt = sc[vt]
        elif chuan(w) in sua_c:
            txt = sua_c[chuan(w)]
        else:
            txt = w
        hien.append(txt)
    hien, gop = chung.gop_so_tach(hien)
    hien, _ = chung.ap_tra_loi(hien, tl or {})
    return [(a0 + k, chung.tach_so_don_vi(txt).split()) for k, txt in enumerate(hien)], {a0 + x: a0 + y for x, y in gop.items()}


def so_chu_in_voi_loi(in_tok, lon, da_chon=frozenset()):
    """So chữ sẽ in (in_tok: [(vị_trí_từ, token)]) với bản nghe lại medium `lon`. Trả (tỉ_lệ_giống, lech, de_nghi).
    lech: [{loai: khac|thieu|thua, in, nghe, vi_tri, o_cuoi_cau}]; de_nghi: {vị_trí_từ: chữ_mới} (chữ rỗng = bỏ từ), chép nguyên vào sua_cau."""
    a = [chuan(t) for _, t in in_tok]
    toks = [re.sub(r"^[\"'(]+|[,.;:…?!\"')]+$", "", t) for t in chung.tach_so_don_vi(lon).split() if chuan(t)]      # bỏ dấu câu dính đầu/cuối từ: đề nghị sửa không đưa "nhé." hay "thì..." lên phụ đề
    b = [chuan(t) for t in toks]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    n, m = len(in_tok), len(toks)
    thay = {}                                   # chỉ số token in -> chữ mới ("" = bỏ)
    lech = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        in_t, ng_t = [in_tok[k][1] for k in range(i1, i2)], toks[j1:j2]
        if tag == "replace" and in_t and all(chuan(t) in da_chon for t in in_t):
            continue                      # chữ do CHÍNH người dùng đã chọn (sua_tu/tra_loi): không bắt lệch lời
        loai = "khac" if (i2 - i1 == j2 - j1 and i2 > i1) else ("thieu" if j2 - j1 > i2 - i1 else "thua")
        vt0 = in_tok[min(i1, n - 1)][0]
        lech.append({"loai": loai, "in": " ".join(in_t), "nghe": " ".join(ng_t), "vi_tri": vt0, "o_cuoi_cau": (n - i2 <= 1) and (m - j2 <= 1) or i1 == 0 and j1 == 0})
        if tag == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                thay[i1 + k] = ng_t[k]
        elif tag == "replace":
            for k in range(i1, i2):
                thay[k] = " ".join(ng_t) if k == i1 else ""
        elif tag == "delete":
            for k in range(i1, i2):
                thay[k] = ""
        elif tag == "insert":
            if i1 < n:
                thay[i1] = " ".join(ng_t + [in_tok[i1][1]])
            else:
                thay[n - 1] = " ".join([in_tok[n - 1][1]] + ng_t)
    de_nghi = {}
    for vt in sorted({v for v, _ in in_tok}):
        ks = [k for k, (v, _) in enumerate(in_tok) if v == vt]
        if any(k in thay for k in ks):
            de_nghi[vt] = " ".join(x for x in (thay.get(k, in_tok[k][1]) for k in ks) if x).strip()
    # mã dính liền trong lời nghe lại ("KP215") bị tách thành hai từ khi so ("KP", "215"): đề nghị hai vị trí liền nhau thì gộp lại thành MỘT từ, kẻo in "KP 215"
    liền = {re.sub(r"[,.;:…?!]+$", "", w) for w in lon.split()}
    for vt in sorted(de_nghi):
        nx = de_nghi.get(vt + 1)
        if nx and de_nghi[vt] and (de_nghi[vt] + nx) in liền:
            de_nghi[vt] = de_nghi[vt] + nx
            de_nghi[vt + 1] = ""
    return sm.ratio(), lech, de_nghi


# ---------------------------------------------------------------- lần nghe thứ hai (Mốc 4)
# Lần 1 nghe từng câu cắt rộng riêng lẻ. Lần 2 nghe CẢ GIỌNG ĐÃ CẮT GHÉP đúng như dung.py sẽ đưa vào video (cùng mốc cắt ở đáy năng lượng,
# cùng bộ lọc giọng, câu nối câu) với độ tin từng từ. Chỗ hai lần nghe lệch nhau thì hỏi người dùng thay vì tin lần 1.
NGUONG_TIN_THAP = 0.5


def _nap_dung():
    """Nạp dung.py (bản chép dung_tuong_thuat.py nằm cùng thư mục này; không có thì dung.py của skill narrated-video cài cạnh) để dùng
    đúng mốc cắt và bộ lọc giọng như lệnh dựng. Không có cả hai thì None và lần nghe thứ hai dùng mốc cắt gần đúng."""
    f = Path(__file__).resolve().parent / "dung_tuong_thuat.py"
    if not f.exists():
        f = Path(__file__).resolve().parent.parent.parent / "narrated-video" / "scripts" / "dung.py"
    if not f.exists():
        return None
    try:
        sp = importlib.util.spec_from_file_location("dung_tuong_thuat_cho_soat", f)
        m = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(m)
        return m
    except Exception as e:
        print("CẢNH BÁO: không nạp được %s (%s); lần nghe thứ hai dùng mốc cắt gần đúng." % (f, e))
        return None


def cua_so_cat_that(kh, du_an, cache_loi):
    """Mỗi câu: {bd, kt, dur, clip}. Dùng đúng hàm cắt của dung.py (đáy năng lượng giữa hai từ); thiếu dung.py thì cắt theo khoang() của caption-proofread."""
    dung = _nap_dung()
    ra, cache_nl = [], {}
    for c in kh["cau"]:
        clip = c["id"].split("#")[0]
        lj = doc_loi(du_an, clip, cache_loi)
        m = next(x for x in lj["cau"] if x["id"] == c["id"])
        if dung is not None:
            nl = cache_nl.get(clip) or cache_nl.setdefault(clip, dung.NangLuong(du_an, clip))
            tr, sa = dung.lang_gieng(lj, c["id"])
            bd, kt, _ = dung.khoang_cau(c, m["tu_chi_tiet"], nl, tr, sa)
            gap = dung.GAP0
        else:
            bd, kt, _ = khoang(c, m["tu_chi_tiet"])
            gap = 0.18
        n = max(1, round((kt - bd + gap) * chung.FPS))
        ra.append({"clip": clip, "bd": bd, "kt": kt, "dur": n / chung.FPS})
    return ra, dung


def nghe_lan_hai(kh, du_an, mo_hinh_nap, tam, cua_so, dung):
    """Nghe lại cả giọng đã cắt ghép bằng medium, có độ tin từng từ. Trả [(từ, p)]; có bộ nhớ đệm theo mốc cắt."""
    fc, cache = medium_cache(tam)
    khoa = "__lan2__" + hashlib.sha1(json.dumps([[c["id"], round(w["bd"], 3), round(w["kt"], 3)] for c, w in zip(kh["cau"], cua_so)]).encode()).hexdigest()[:16]
    if khoa in cache:
        return [(w, p) for w, p in cache[khoa]]
    import numpy as np
    wavs = []
    for i, (c, w) in enumerate(zip(kh["cau"], cua_so), 1):
        out = tam / ("lan2-%02d.wav" % i)
        f = chung.tim_clip(du_an, w["clip"])
        if dung is not None:
            dung.tao_giong(f, w["bd"], w["kt"], w["dur"], out)
        else:
            ffmpeg(["-i", str(f), "-vn", "-ss", "%.3f" % w["bd"], "-t", "%.3f" % (w["kt"] - w["bd"]), "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(out)], han=300)
        wavs.append(out)
    giong = tam / "lan2-giong.wav"
    chung.noi_canh(wavs, giong, tam)
    with wave.open(str(giong)) as w:
        sr, nch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768
    if nch > 1:
        x = x.reshape(-1, nch).mean(axis=1)
    if sr != 16000:
        k = 16000 / sr
        x = np.interp(np.arange(0, len(x) * k) / k, np.arange(len(x)), x).astype("float32")
    segs, _ = mo_hinh_nap().transcribe(x, language="vi", beam_size=5, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    ra = [(wd.word.strip(), round(float(wd.probability), 2)) for sg in segs for wd in (sg.words or []) if wd.word.strip()]
    cache[khoa] = [[w, p] for w, p in ra]
    fc.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    for p_ in wavs + [giong]:
        p_.unlink(missing_ok=True)
    return ra


def so_hai_lan(ds_in, lan2, lan1_theo_cau, da_chon):
    """So chữ SẼ IN của cả video (ds_in: [(số câu, vị trí từ, token)]) với lần nghe thứ hai.
    Trả (lech, do_tin_thap): lech = chỗ lần 1 KHỚP chữ in mà lần 2 KHÁC (hai lần nghe lệch nhau: phải hỏi người dùng);
    do_tin_thap = từ in khớp lần 2 nhưng whisper chỉ tin < 0.5 (chỉ báo, không chặn)."""
    toks = []
    for w, p in lan2:
        for t in chung.tach_so_don_vi(w).split():
            if chuan(t):
                toks.append((re.sub(r"^[\"'(]+|[,.;:…?!\"')]+$", "", t), p))
    a = [chuan(t) for _, _, t in ds_in]
    b = [chuan(t) for t, _ in toks]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    lech, thap = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                p = toks[j1 + k][1]
                if p < NGUONG_TIN_THAP:
                    thap.append({"cau": ds_in[i1 + k][0], "tu": ds_in[i1 + k][2], "vi_tri": ds_in[i1 + k][1], "do_tin": p})
            continue
        if tag != "replace" or i2 - i1 > 3 or j2 - j1 > 3:      # chỉ xét đổi từ gọn; thừa/thiếu cuối câu do lần 1 lo
            continue
        nghe2 = " ".join(x for x, _ in toks[j1:j2])
        tin = min(p for _, p in toks[j1:j2])
        ks = [k for k in range(i1, i2) if chuan(ds_in[k][2]) not in da_chon
              and chuan(ds_in[k][2]) in {chuan(x) for x in lan1_theo_cau.get(ds_in[k][0], [])}]      # lần 1 khớp chữ in; còn lần 1 cũng lệch thì đã nằm trong lech_loi
        if not ks:
            continue
        if len({ds_in[k][0] for k in range(i1, i2)}) > 1:        # đoạn lệch vắt qua chỗ nối hai câu: phần đầu/cuối câu đã do lần nghe 1 lo, tránh báo trùng và báo nhầm
            continue
        if i2 - i1 == j2 - j1:                                    # đổi từ một-một: một mục cho mỗi từ
            for k in ks:
                lech.append({"cau": ds_in[k][0], "tu": ds_in[k][2], "vi_tri": ds_in[k][1], "nghe_lan_2": toks[j1 + (k - i1)][0], "do_tin": toks[j1 + (k - i1)][1]})
        else:                                                     # khác số từ (hay gặp ở chỗ nối hai câu): một mục cho cả cụm
            lech.append({"cau": ds_in[ks[0]][0], "tu": " ".join(ds_in[k][2] for k in range(i1, i2)), "vi_tri": ds_in[ks[0]][1], "nghe_lan_2": nghe2, "do_tin": tin})
    return lech, thap


def soat_tuong_thuat(kh, du_an, mo_hinh_nap):
    """mo_hinh_nap: hàm trả WhisperModel (chỉ gọi khi có câu chưa có trong bộ nhớ đệm nghe lại)."""
    tam = Path(du_an) / "tam" / (kh["ten"] + "-soat-chu")
    tam.mkdir(parents=True, exist_ok=True)
    fc, cache_med = medium_cache(tam)
    cache = {}
    sua = kh.get("sua_tu") or {}
    tl_ = kh.get("tra_loi") or {}
    # chữ do người dùng ĐÃ ĐỔI (sua_tu, hoặc tra_loi có giá trị khác từ gốc): không bắt lệch lời. "Giữ nguyên" (giá trị = từ gốc) KHÔNG nằm trong tập này.
    da_chon = {chuan(v) for v in sua.values() if isinstance(v, str)}
    if isinstance(tl_, dict):
        da_chon |= {chuan(v) for k, v in tl_.items() if isinstance(v, str) and chuan(v) != chuan(k) and not v.strip().lower().startswith("giữ")}
        # chữ in được tách "KP215" thành "KP" + "215" khi so với lời nghe lại: từng mảnh của câu trả lời cũng là chữ do người dùng chọn
        da_chon |= {chuan(x) for k, v in tl_.items() if isinstance(v, str) and chuan(v) != chuan(k) and not v.strip().lower().startswith("giữ")
                    for x in chung.tach_so_don_vi(v).split()}
    del HOI_BO[:]
    de_nghi_cau, khac, hoi, tung, doi, lech_tat_ca = {}, [], [], [], [], []
    in_all, lan1_theo_cau = [], {}
    for i, c in enumerate(kh["cau"], 1):
        clip = c["id"].split("#")[0]
        lj = doc_loi(du_an, clip, cache)
        m = next((x for x in lj["cau"] if x["id"] == c["id"]), None)
        if not m:
            raise Loi("cau %d: không có câu %s trong %s.loi.json." % (i, c["id"], clip))
        bd, kt, ws = khoang(c, m["tu_chi_tiet"])
        khoa = "%s|%.2f|%.2f" % (c["id"], bd, kt)
        if khoa in cache_med:
            lon = cache_med[khoa]
        else:
            lon = nghe_lai(mo_hinh_nap(), chung.tim_clip(du_an, clip), bd, kt, tam, " ".join(t["w"] for t in ws))
            cache_med[khoa] = lon
            fc.write_text(json.dumps(cache_med, ensure_ascii=False, indent=1), encoding="utf-8")
        nho = " ".join(t["w"] for t in ws)
        in_ds, gop_vt = tach_tu_hien(c, ws, sua, chung.tra_loi_doi_chu(kh))
        in_tok = [(vt, t) for vt, ts in in_ds for t in ts]
        ty_le, lech, dn = so_chu_in_voi_loi(in_tok, lon, da_chon)
        in_all += [(i, vt, t) for vt, t in in_tok]
        lan1_theo_cau[i] = chung.tach_so_don_vi(lon).split()
        mo = {"cau": i, "id": c["id"], "nho": nho, "in": " ".join(t for _, t in in_tok), "medium": lon, "giong": round(ty_le, 2)}
        tung.append(mo)
        if ty_le < 0.7:
            doi.append({"cau": i, "id": c["id"], "nho": nho, "medium": lon, "giong": round(ty_le, 2),
                        "de_nghi_sua_cau": {str(vt): v for vt, v in dn.items()},
                        "ma_so": [re.sub(r"[,.;:…?!]+$", "", t) for t in lon.split() if la_ma_so(t)],
                        "ly_do": "lệch nhiều (giống %.0f%%) nên lệnh dựng sẽ từ chối câu này. HAI lối ra: (1) bản nghe lại (medium) đúng lời đã nói: chép DE_NGHI_SUA_CAU của câu này (in ở mục PHAI_DOI_CAU bên dưới) "
                                 "vào sua_cau của câu, chạy lại caption-proofread; câu hết lệch thì qua, các mã/số/tên của câu nằm trong CAN_HOI_NGUOI_DUNG để hỏi người dùng; "
                                 "(2) hoặc đổi sang câu khác" % (ty_le * 100)})
        for l in lech:
            l["cau"] = i
            lech_tat_ca.append(l)
            khac.append({"cau": i, "id": c["id"], "nho": mo["in"], "medium": lon, "loai": l["loai"], "in": l["in"], "nghe": l["nghe"], "vi_tri": l["vi_tri"], "o_cuoi_cau": l["o_cuoi_cau"],
                         "ly_do": "chữ in %s lời nghe lại: in \"%s\" / nghe \"%s\"%s" % (
                             {"khac": "KHÁC", "thieu": "THIẾU từ so với", "thua": "THỪA từ so với"}[l["loai"]], l["in"], l["nghe"], " (ở CUỐI/ĐẦU câu)" if l["o_cuoi_cau"] else "")})
        for ab, dau in gop_vt.items():                   # số whisper tách rời đã gộp: đề nghị sửa từ đầu thì từ bị gộp phải bỏ rõ ràng
            if dau in dn and ab not in dn:
                dn[ab] = ""
        if dn:
            de_nghi_cau[str(i)] = {str(vt): v for vt, v in dn.items()}
        lon_chuan = {chuan(t) for t in chung.tach_so_don_vi(lon).split()}
        # từ phải hỏi: chữ SAU khi áp đề nghị
        cuoi = {vt: (dn[vt].split() if vt in dn else ts) for vt, ts in in_ds}
        for vt, ts in cuoi.items():
            for w in ts:
                w = re.sub(r"[,.;:…?!]+$", "", w)
                if not w or w.lower() in DON_VI:
                    continue
                if re.fullmatch(r"\d", w) and w in lon_chuan:
                    HOI_BO.append({"cau": i, "tu": w, "ly_do": "số một chữ số, hai model nghe giống nhau"})
                    continue
                if w.lower() in TU_MUON:
                    HOI_BO.append({"cau": i, "tu": w, "ly_do": "từ mượn phổ biến trong danh sách của skill"})
                    continue
                if la_ma_so(w) or not am_tiet_hop_le(w) or la_tu_la(w):
                    hoi.append({"cau": i, "tu": w, "vi_tri": vt, "ly_do": "mã số/số liệu" if la_ma_so(w) else
                                "không phải âm tiết tiếng Việt" if not am_tiet_hop_le(w) else "không có trong kho âm tiết (có thể nghe sai, tên riêng hoặc từ mượn)"})
    # lần nghe thứ hai trên giọng đã cắt ghép (Mốc 4)
    hai_lan, tin_thap = [], []
    try:
        cua_so, dung = cua_so_cat_that(kh, du_an, cache)
        lan2 = nghe_lan_hai(kh, du_an, mo_hinh_nap, tam, cua_so, dung)
        hai_lan, tin_thap = so_hai_lan(in_all, lan2, lan1_theo_cau, da_chon)
        tung.append({"lan_2": " ".join(w for w, _ in lan2)})
    except Loi:
        raise
    except Exception as e:
        print("CẢNH BÁO: lần nghe thứ hai lỗi (%s: %s); chỉ còn lần 1." % (type(e).__name__, e))
    ds_hoi = {(h["cau"], h["vi_tri"], chuan(h["tu"])) for h in hoi}
    for h in hai_lan:
        if (h["cau"], h["vi_tri"], chuan(h["tu"])) in ds_hoi:
            continue
        hoi.append({"cau": h["cau"], "tu": h["tu"], "vi_tri": h["vi_tri"], "ly_do": "HAI LẦN NGHE LỆCH NHAU: lần 1 (trong clip) khớp chữ in \"%s\", lần 2 (giọng đã cắt ghép như trong video) nghe \"%s\" (độ tin %.2f); hỏi người dùng từ đúng" % (
            h["tu"], h["nghe_lan_2"], h["do_tin"]), "nghe_lan_2": h["nghe_lan_2"], "do_tin": h["do_tin"]})
    return de_nghi_cau, khac, hoi, tung, doi, lech_tat_ca, tin_thap


def khoi_chu_se_in(kh, du_an):
    """Toàn bộ chữ SẼ IN lên video, đúng thứ tự: [("tiêu đề"|"câu 3"|"thẻ 2", [cụm 1, cụm 2, ...])]. Tường thuật: từng cụm phụ đề do chính dung.py chia và áp sua_cau, sua_tu, tra_loi;
    không nạp được dung.py thì mỗi câu là một dòng liền (cùng chữ, không chia cụm)."""
    ra = []
    if kh.get("tieu_de"):
        ra.append(("tiêu đề", [str(kh["tieu_de"])]))
    if kh.get("loai") == "the-chu":
        for i, t in enumerate(kh.get("the", []) or [], 1):
            ra.append(("thẻ %d" % i, [chung.chu_hien_thi(str(t.get("chu", "")))]))
        return ra
    dung = _nap_dung()
    if dung is not None and hasattr(dung, "khoi_chu_se_in"):
        return dung.khoi_chu_se_in(kh, du_an)
    sua = kh.get("sua_tu") or {}
    tl = chung.tra_loi_doi_chu(kh)
    cache = {}
    for i, c in enumerate(kh["cau"], 1):
        clip = c["id"].split("#")[0]
        lj = doc_loi(du_an, clip, cache)
        m = next(x for x in lj["cau"] if x["id"] == c["id"])
        _, _, ws = khoang(c, m["tu_chi_tiet"])
        if dung is not None and hasattr(dung, "chu_cac_cum"):
            cums, _ = dung.chu_cac_cum(c, ws, sua, tl)
            ra.append(("câu %d" % i, [" ".join(chung.chu_hien_thi(w) for w, _ in cm) for cm in cums if cm]))
        else:
            ra.append(("câu %d" % i, [" ".join(chung.chu_hien_thi(w) for t in tach_tu_hien(c, ws, sua, tl)[0] for w in t[1])]))
    return ra


def soat_the_chu(kh):
    hoi = []
    for i, t in enumerate(kh.get("the", []) or [], 1):
        for w in re.split(r"\s+", t.get("chu", "")):
            w2 = re.sub(r"[,.;:…?!]+$", "", w)
            if w2 and not la_ma_so(w2) and not am_tiet_hop_le(w2):
                hoi.append({"cau": i, "tu": w2, "ly_do": "thẻ %d: âm tiết nghi sai dấu/chính tả" % i})
    return hoi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ke_hoach")
    ap.add_argument("--du-an")
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    kh = doc_json(a.ke_hoach)
    ten = kh.get("ten")
    if not ten:
        raise Loi("Kế hoạch thiếu trường ten.")
    de_nghi_cau, lech, tin_thap = {}, [], []
    if kh.get("loai") == "tuong-thuat":
        chung.can_thu_vien("numpy", "faster_whisper")
        from faster_whisper import WhisperModel
        luu = {}

        def nap():
            if "m" not in luu:
                try:
                    luu["m"] = WhisperModel("medium", device="cpu", compute_type="int8", download_root=str(chung.NHA / "models"))
                except Exception as e:
                    raise Loi("Không nạp được model giọng nói medium (%s: %s). Tải sẵn bằng: %s (khoảng 1,5 GB, cần mạng)" % (
                        type(e).__name__, str(e)[:200], chung.lenh("cai-dat.py", "--chi-tai-model", "medium")))
            return luu["m"]
        with chung._Khoa("whisper"):
            de_nghi_cau, khac, hoi, tung, doi, lech, tin_thap = soat_tuong_thuat(kh, du_an, nap)
        de_nghi = {}
    elif kh.get("loai") == "the-chu":
        de_nghi, khac, hoi, tung, doi = {}, [], soat_the_chu(kh), [], []
    else:
        raise Loi('loai phải là "tuong-thuat" hoặc "the-chu".')
    ra = {"ten": ten, "loai": kh["loai"], "cau_hash": chung.cau_hash(kh), "bo_khoi_hoi": list(HOI_BO), "de_nghi_sua_tu": de_nghi, "de_nghi_sua_cau": de_nghi_cau,
          "phai_doi_cau": doi, "khac_do_dai": khac, "lech_loi": lech, "can_hoi_nguoi_dung": hoi, "do_tin_thap": tin_thap, "tung_cau": tung}
    out = Path(a.ke_hoach).resolve().parent / (ten + ".soat-chu.json")
    out.write_text(json.dumps(ra, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Đã soát %d câu/thẻ. File: %s" % (len([x for x in tung if "cau" in x]) or len(kh.get("the", []) or []), out))
    for m in [x for x in tung if "cau" in x]:
        print("  câu %d  giống %.0f%%\n    nhỏ  : %s\n    medium: %s" % (m["cau"], m["giong"] * 100, m["nho"], m["medium"]))
    print("DE_NGHI_SUA_TU (chép nguyên vào sua_tu): %s" % json.dumps(de_nghi, ensure_ascii=False))
    print("DE_NGHI_SUA_CAU (chép nguyên vào sua_cau của TỪNG câu, khoá là số thứ tự câu trong kế hoạch, giá trị {vị trí từ: chữ đúng}): %s" % json.dumps(de_nghi_cau, ensure_ascii=False))
    print("PHAI_DOI_CAU (lệnh dựng sẽ từ chối tới khi hết lệch hoặc đổi câu): %d" % len(doi))
    for k in doi:
        print("  câu %d: %s\n    nhỏ: %s\n    medium: %s" % (k["cau"], k["ly_do"], k["nho"], k["medium"]))
        print("    DE_NGHI_SUA_CAU của câu %d (chép vào sua_cau của câu này nếu bản nghe lại đúng): %s" % (k["cau"], json.dumps(k["de_nghi_sua_cau"], ensure_ascii=False)))
        print("    mã/số/tên trong câu theo bản nghe lại (hỏi người dùng): %s" % (", ".join(k["ma_so"]) or "không có"))
    if HOI_BO:
        print("ĐÃ BỎ KHỎI DANH SÁCH HỎI %d mục chắc chắn (ghi trong bo_khoi_hoi): %s" % (len(HOI_BO), "; ".join('câu %d "%s" (%s)' % (h["cau"], h["tu"], h["ly_do"]) for h in HOI_BO[:12])))
    print("LECH_LOI (chữ in khác lời nghe lại; ghi sua_cau theo đề nghị, hoặc hỏi người dùng): %d" % len(khac))
    for k in khac:
        print("  câu %d: %s\n    nhỏ: %s\n    medium: %s" % (k["cau"], k["ly_do"], k["nho"], k["medium"]))
    print("DO_TIN_THAP (chỉ báo, không chặn; từ in khớp lần nghe 2 nhưng whisper chỉ tin < %.1f): %s" % (NGUONG_TIN_THAP, "; ".join(
        'câu %d "%s" %.2f' % (t["cau"], t["tu"], t["do_tin"]) for t in tin_thap) or "không có"))
    print("CAN_HOI_NGUOI_DUNG: %d" % len(hoi))
    for h in hoi:
        print("  câu %d: \"%s\" (%s)" % (h["cau"], h["tu"], h["ly_do"]))
    try:
        khoi = khoi_chu_se_in(kh, du_an)
    except Exception as e:
        khoi = []
        print("CẢNH BÁO: không lập được khối TOÀN BỘ CHỮ SẼ IN (%s: %s)." % (type(e).__name__, e))
    if khoi:
        print("TOÀN BỘ CHỮ SẼ IN LÊN VIDEO (đúng thứ tự, từng cụm; đưa NGUYÊN KHỐI này cho người dùng đọc cùng các câu hỏi ở trên, không chỉ riêng từ máy nghi):")
        for ten_m, cums in khoi:
            print("  %s:" % ten_m)
            for k, cm in enumerate(cums, 1):
                print("    %d) %s" % (k, cm))
        ra["chu_se_in"] = [{"muc": t, "cum": c_} for t, c_ in khoi]
        d_ = _nap_dung()
        if d_ is not None and hasattr(d_, "ma_khoi_chu") and kh.get("loai") == "tuong-thuat":
            ra["ma_khoi_chu"] = d_.ma_khoi_chu(khoi)
        out.write_text(json.dumps(ra, ensure_ascii=False, indent=2), encoding="utf-8")
        print("GIỚI HẠN: máy chỉ bắt được từ mà hai model nghe KHÁC chữ in, hoặc từ lạ/mã số. Từ mà CẢ HAI model nghe sai giống nhau (ví dụ \"vạch\" thành \"vặt\") máy KHÔNG biết; chỉ người dùng đọc khối trên mới thấy.")
    if kh.get("loai") == "tuong-thuat":
        if doi or khac or hoi:
            print("BƯỚC TIẾP: xử lý các mục trên (sua_cau, đổi câu, hỏi người dùng rồi ghi tra_loi) trong %s, rồi chạy lại đúng lệnh soát này (lần hai nhanh nhờ bộ nhớ đệm): %s" % (
                Path(a.ke_hoach).resolve(), chung.lenh("soat-chu.py", Path(a.ke_hoach).resolve(), "--du-an", du_an)))
        else:
            print("BƯỚC TIẾP: máy không còn mục nào cần xử lý. Đưa người dùng đọc khối TOÀN BỘ CHỮ SẼ IN ở trên; CHỈ khi họ xác nhận đúng hết mới đặt \"da_xac_nhan_chinh_ta\": true trong %s rồi dựng thật: %s" % (
                Path(a.ke_hoach).resolve(), chung.lenh("dung.py", Path(a.ke_hoach).resolve(), "--du-an", du_an, skill="narrated-video")))
    else:
        print("BƯỚC TIẾP: sửa các thẻ nghi sai (nếu có) rồi dựng thẻ chữ bằng skill dựng thẻ chữ (không nằm trong bộ này).")


if __name__ == "__main__":
    chung.bat_loi(main)
