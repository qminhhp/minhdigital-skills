# -*- coding: utf-8 -*-
"""Mốc thời gian từng TỪ của giọng + chia phụ đề thành cụm theo NGỮ NGHĨA.
Word-level timing of the voice + semantic subtitle phrase chunking.

Thứ tự thử (tự động) / order tried:
  1. whisper.cpp (`whisper-cli`) có mốc từ  -> khớp với lời trong kịch bản bằng so khớp chuỗi (chữ hiển thị luôn là chữ CỦA BẠN, đúng dấu)
  2. không có whisper: ước lượng theo vùng có tiếng (năng lượng) + số âm tiết, dừng ở dấu phẩy/chấm ("ước lượng", lệch cỡ 0,1 s)

Dùng riêng / standalone:  python align.py <kich-ban.json> <thư-mục-giọng>   (ghi <giọng>/moc-tu.json, in báo cáo)
"""
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import chung
from chung import _, Loi, chuan, chu_doc

PUNCT_END = re.compile(r"[.,!?:;…]+[\"')\]]*$")

# Từ KHÔNG được đứng cuối cụm (phải dính với từ sau) / words that must not END a chunk
TRAIL_VI = set("""như mà và của với cho để là thì rất đã sẽ đang không chẳng chả một các những từ trong ở tại bị được cả mỗi nếu khi vì nên hay hoặc
thứ cái con ly chiếc bởi do tới đến sau trước lúc này nào cũng vẫn còn đều chỉ sắp mới hãy phải có làm ra vào lên xuống thật hơi quá khá
tự nhờ dù tuy mặc dẫu giữa ngoài trên dưới theo bằng về qua đối cùng nhưng song tuy""".split())
BREAK_BEFORE_VI = set("và mà nhưng nếu thì khi để vì nên với trong ở của rồi còn hay hoặc sau bởi nhờ dù tuy như lúc cho".split())
TRAIL_EN = set("""the a an to of in on at for with and or but if that your my his her our their its is are was were be been not no this these those
from by as so than then into about over after before can will would could should do does did have has had very just also some any each every
when while because which who whom whose what""".split())
BREAK_BEFORE_EN = set("and but or because so if when while that which who with to for from in on at after before than then until".split())


def tu_ghep():
    """Tập các CẶP âm tiết liền nhau thuộc cùng một từ ghép (không được cắt giữa)."""
    p = chung.SKILL / "data" / "tu-ghep-vi.txt"
    out = set()
    if p.exists():
        for l in p.read_text(encoding="utf-8").splitlines():
            l = l.strip()
            if l and not l.startswith("#"):
                ws = [chuan(w) for w in l.split()]
                for a, b in zip(ws, ws[1:]):
                    out.add((a, b))
    return out


# ------------------------------------------------------------------ từ hiển thị và từ được đọc
def tach_tu_doc(cau, lang):
    """Các từ máy đọc (số đã thành chữ, tách theo khoảng trắng và dấu nối)."""
    return [t for t in re.split(r"[\s\-]+", chu_doc(cau, lang)) if chan(t)]


def chan(t):
    return bool(chuan(t))


def tach_hien_thi(txt, lang):
    """phu_de/cau -> [{w, n(nhấn), noi(dính từ sau), ngat(ngắt cứng sau từ), k(số từ đọc)}]. Hỗ trợ *nhấn*, tu_ghep (gạch dưới), | ngắt cứng."""
    out, nhan = [], False
    for raw in txt.split():
        if raw == "|":
            if out:
                out[-1]["ngat"] = True
            continue
        bd = raw.startswith("*") or raw.startswith("(*")
        kt = raw.rstrip(".,!?:;…\"')").endswith("*")
        if bd:
            nhan = True
        w = raw.replace("*", "").replace("_", " ")
        if raw.endswith("|"):
            w = w.rstrip("|")
        if w:
            k = len(tach_tu_doc(w, lang)) or 1
            out.append({"w": w, "n": nhan, "noi": "_" in raw, "ngat": raw.endswith("|"), "k": k})
        if kt:
            nhan = False
    return out


# ------------------------------------------------------------------ mốc từ
def am_tiet(w, lang):
    w = chuan(w)
    if lang == "vi":
        return 1.0 + 0.07 * max(0, len(w) - 4)
    n = len(re.findall(r"[aeiouy]+", w)) or 1
    return n + 0.04 * len(w)


def uoc_luong(tokens, t_on, t_off, lang):
    """Ước lượng mốc từ theo số âm tiết và dấu câu trong vùng có tiếng."""
    pau = []
    for t in tokens:
        m = re.search(r"[.!?…]+$", t)
        c = re.search(r"[,;:]+$", t)
        pau.append(0.28 if m else 0.14 if c else 0.0)
    pau[-1] = 0.0
    dai = max(0.2, (t_off - t_on) - sum(pau))
    w = [am_tiet(t, lang) for t in tokens]
    s = sum(w) or 1
    out, t = [], t_on
    for i, t_ in enumerate(tokens):
        d = dai * w[i] / s
        out.append((t, t + d)); t += d + pau[i]
    return out


def chay_whisper(wav, lang):
    """Trả danh sách (từ, t0, t1) hoặc None."""
    w = chung.tim_whisper()
    if not w:
        return None
    exe, model = w
    tmp = Path(tempfile.mkdtemp(prefix="v3d-whisper-"))
    try:
        w16 = tmp / "a16.wav"
        chung.ffmpeg(["-i", wav, "-ar", 16000, "-ac", 1, "-c:a", "pcm_s16le", w16], han=120)
        base = tmp / "out"
        cmd = [exe, "-m", model, "-f", str(w16), "-l", "vi" if lang == "vi" else "en", "-ojf", "-of", str(base), "-sow", "-ml", "1", "-np"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        j = base.with_suffix(".json")
        if r.returncode != 0 or not j.exists():
            return None
        d = json.loads(j.read_text(encoding="utf-8"))
        out = []
        for e in d.get("transcription", []):
            tx = (e.get("text") or "").strip()
            if not tx or tx.startswith("[") or not chan(tx):
                continue
            o = e.get("offsets") or {}
            out.append((tx, o.get("from", 0) / 1000.0, o.get("to", 0) / 1000.0))
        return out or None
    except Exception:
        return None
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def can_chinh(tokens, wh, t_on, t_off, lang):
    """Khớp từ đọc với từ whisper nghe được; từ không khớp nội suy giữa các mốc đã biết."""
    a = [chuan(t) for t in tokens]
    b = [chuan(x[0]) for x in wh]
    n = len(a)
    t0 = [None] * n
    t1 = [None] * n
    khop = 0
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                t0[i1 + k], t1[i1 + k] = wh[j1 + k][1], wh[j1 + k][2]; khop += 1
        elif tag == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                t0[i1 + k], t1[i1 + k] = wh[j1 + k][1], wh[j1 + k][2]
    # mốc biên
    est = uoc_luong(tokens, t_on, t_off, lang)
    known = [i for i in range(n) if t0[i] is not None]
    if not known:
        return est, 0.0
    # nội suy các đoạn thiếu giữa hai mốc đã biết (theo trọng số âm tiết)
    def fill(i_from, i_to, ta, tb):
        idx = list(range(i_from, i_to))
        if not idx:
            return
        w = [am_tiet(tokens[i], lang) for i in idx]
        s = sum(w) or 1
        t = ta
        for i, wi in zip(idx, w):
            d = (tb - ta) * wi / s
            t0[i], t1[i] = t, t + d; t += d
    prev_end = max(t_on, 0.0)
    i = 0
    while i < n:
        if t0[i] is not None:
            prev_end = t1[i]; i += 1; continue
        j = i
        while j < n and t0[j] is None:
            j += 1
        nxt = t0[j] if j < n else max(t_off, prev_end + 0.1)
        fill(i, j, prev_end, max(nxt, prev_end + 0.05 * (j - i)))
        i = j
    # đơn điệu, kẹp trong vùng tiếng
    last = t_on
    for i in range(n):
        s = max(t0[i], last, t_on - 0.03)
        e = max(t1[i], s + 0.05)
        if i + 1 < n and t0[i + 1] is not None:
            e = min(e, max(t0[i + 1], s + 0.05))
        t0[i], t1[i] = s, e; last = s
    return list(zip(t0, t1)), khop / max(1, n)


def _khoa_cache(cau, wav, lang):
    import hashlib
    h = hashlib.md5()
    h.update(Path(wav).read_bytes()); h.update(("|" + lang + "|" + cau).encode("utf-8"))
    return h.hexdigest()


def moc_tu_canh(cau, wav, lang, cho_phep_whisper=True):
    """-> {'tu':[tokens], 'moc':[(t0,t1)], 'cach':str, 'khop':float}. Kết quả whisper được nhớ trong <thư mục giọng>/moc-tu-cache.json (dựng lại lần sau khỏi nghe lại)."""
    tokens = tach_tu_doc(cau, lang)
    cache_f = Path(wav).parent / "moc-tu-cache.json"
    cache = {}
    try:
        cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}
    except Exception:
        cache = {}
    k = _khoa_cache(cau, wav, lang)
    if cho_phep_whisper and k in cache:
        d = cache[k]
        return {"tu": tokens, "moc": [tuple(m) for m in d["moc"]], "cach": "whisper(nho)", "khop": d["khop"], "t_on": d["t_on"], "t_off": d["t_off"]}
    a, sr = chung.doc_wav(wav)
    t_on, t_off = chung.vung_tieng(a, sr)
    wh = chay_whisper(wav, lang) if cho_phep_whisper else None
    if wh:
        moc, kh = can_chinh(tokens, wh, t_on, t_off, lang)
        if kh >= 0.5:
            cache[k] = {"moc": [list(m) for m in moc], "khop": round(kh, 2), "t_on": t_on, "t_off": t_off}
            try:
                cache_f.write_text(json.dumps(cache), encoding="utf-8")
            except Exception:
                pass
            return {"tu": tokens, "moc": moc, "cach": "whisper", "khop": round(kh, 2), "t_on": t_on, "t_off": t_off}
    return {"tu": tokens, "moc": uoc_luong(tokens, t_on, t_off, lang), "cach": "uoc-luong", "khop": 0.0, "t_on": t_on, "t_off": t_off}


# ------------------------------------------------------------------ chia cụm phụ đề
def chia_cum(hien, moc_hien, lang, toi_da_ky_tu=28, toi_da_tu=7):
    """hien: list token hiển thị; moc_hien: [(t0,t1)] theo từng token hiển thị. Trả list [(i, j)] (j loại trừ)."""
    n = len(hien)
    ghep = tu_ghep() if lang == "vi" else set()
    TRAIL = TRAIL_VI if lang == "vi" else TRAIL_EN
    BREAK = BREAK_BEFORE_VI if lang == "vi" else BREAK_BEFORE_EN
    muc_tieu = 4 if lang == "vi" else 3.5
    nc = [chuan(h["w"].split()[-1]) for h in hien]          # từ cuối của mỗi token hiển thị
    nd = [chuan(h["w"].split()[0]) for h in hien]           # từ đầu
    INF = 1e9
    best = [INF] * (n + 1)
    prev = [-1] * (n + 1)
    best[0] = 0
    for j in range(1, n + 1):
        for i in range(max(0, j - toi_da_tu), j):
            if best[i] >= INF:
                continue
            nw = j - i
            txt = " ".join(h["w"] for h in hien[i:j])
            if len(txt) > toi_da_ky_tu and nw > 1:
                continue
            cost = (nw - muc_tieu) ** 2 * 3
            if nw == 1 and not (PUNCT_END.search(hien[j - 1]["w"]) or j == n):
                cost += 25
            # chất lượng chỗ ngắt sau token j-1
            if j < n:
                w = hien[j - 1]
                if hien[j - 1]["ngat"]:
                    cost -= 400
                else:
                    if PUNCT_END.search(w["w"]):
                        cost -= 40
                    if w["noi"]:
                        cost += 400
                    if nc[j - 1] in TRAIL and not PUNCT_END.search(w["w"]):
                        cost += 120
                    if re.match(r"^\d", hien[j - 1]["w"]):
                        cost += 150          # số đứng cuối cụm ("3 | ly"): dính với từ sau
                    if (nc[j - 1], nd[j]) in ghep:
                        cost += 220
                    if nd[j] in BREAK:
                        cost -= 15
                    elif not PUNCT_END.search(w["w"]) and nc[j - 1] not in TRAIL and nc[j - 1] not in BREAK and not w["noi"]:
                        cost += 28          # ngắt giữa hai từ nội dung (rất hay là một từ ghép): tránh nếu còn chỗ ngắt tốt hơn
                    gap = moc_hien[j][0] - moc_hien[j - 1][1] if moc_hien else 0
                    cost -= min(30.0, max(0.0, gap) * 100)
            else:
                pass
            # ngắt cứng bắt buộc: không được bỏ qua | ở giữa cụm
            if any(h["ngat"] for h in hien[i:j - 1]):
                continue
            if best[i] + cost < best[j]:
                best[j] = best[i] + cost; prev[j] = i
    out, j = [], n
    while j > 0:
        i = prev[j]
        out.append((i, j)); j = i
    out.reverse()
    return out


def html_cum(hien, i, j, lang="vi"):
    """HTML của một cụm. Giữa hai từ thuộc cùng từ ghép / sau chữ số dùng khoảng trắng không ngắt, để phụ đề không xuống dòng giữa từ."""
    ghep = tu_ghep() if lang == "vi" else set()
    out = []
    for k in range(i, j):
        h = hien[k]
        w = ("<b>%s</b>" % _esc(h["w"])) if h["n"] else _esc(h["w"])
        out.append(w)
        if k < j - 1:
            a_, b_ = chuan(h["w"].split()[-1]), chuan(hien[k + 1]["w"].split()[0])
            dinh = (a_, b_) in ghep or re.match(r"^\d", h["w"]) or h["noi"]
            out.append("&nbsp;" if dinh else " ")
    return "".join(out)


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def phu_de_canh(canh, wav, lang, dau=0.0, cho_phep_whisper=True):
    """Tính cụm phụ đề cho một cảnh. dau = độ trễ giọng so với đầu cảnh. Trả (cum, thong_tin)."""
    cau = canh.get("cau") or ""
    txt = canh.get("phu_de") or cau
    if not wav or not Path(wav).exists():
        return [], {"cach": "khong-giong"}
    mt = moc_tu_canh(cau, wav, lang, cho_phep_whisper)
    toks, moc = mt["tu"], mt["moc"]
    hien = tach_hien_thi(txt, lang)
    if not hien:
        return [], mt
    # ánh xạ token hiển thị -> các từ đọc
    k = [h["k"] for h in hien]
    nd, ns = len(hien), len(toks)
    if sum(k) == ns:
        pos, p = [], 0
        for kk in k:
            pos.append((p, p + kk)); p += kk
    else:
        pos = [(int(i * ns / nd), max(int(i * ns / nd) + 1, int((i + 1) * ns / nd))) for i in range(nd)]
        mt["anh_xa"] = "ty-le"
    pos = [(a, min(b, ns)) for a, b in pos]
    moc_hien = [(moc[a][0], moc[min(b, ns) - 1][1]) if a < ns else (moc[-1][1], moc[-1][1]) for a, b in pos]
    cums = chia_cum(hien, moc_hien, lang)
    cum = []
    for (i, j) in cums:
        cum.append({"s": html_cum(hien, i, j, lang), "a": round(moc_hien[i][0] + dau, 3), "b": round(moc_hien[j - 1][1] + dau, 3)})
    return cum, mt


def main():
    if len(sys.argv) < 3:
        print("python align.py <kich-ban.json> <thư mục giọng có cau-NN.wav>"); return 1
    kb = chung.chuan_hoa(chung.doc_json(sys.argv[1]))
    lang = kb.get("ngon_ngu", chung.LANG)
    gd = Path(sys.argv[2])
    ra = {}
    for i, c in enumerate(kb["canh"], 1):
        wav = gd / ("cau-%02d.wav" % i)
        cum, mt = phu_de_canh(c, wav, lang)
        ra[i] = {"cach": mt.get("cach"), "khop": mt.get("khop"), "cum": cum}
        print("canh %d [%s khop=%s]: %s" % (i, mt.get("cach"), mt.get("khop"), " | ".join(re.sub(r"<[^>]+>", "", x["s"]) + " %.2f-%.2f" % (x["a"], x["b"]) for x in cum)))
    chung.ghi_json(gd / "moc-tu.json", ra)
    return 0


if __name__ == "__main__":
    chung.run(main)
