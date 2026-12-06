# -*- coding: utf-8 -*-
"""Dựng video tường thuật giọng thật: cắt theo câu đã bóc lời, ghép, phụ đề theo cụm, cảnh phụ, nhạc nền hạ theo giọng, -14 LUFS.

    python dung.py ke-hoach/<tên>.json [--du-an D] [--chi-kiem]

Mô hình chỉ chọn câu (id trong phan-tich/<clip>.loi.json), cảnh phụ, từ nhấn. Script tự tính mốc cắt từ mốc từng từ.
Ra: xuat/<ten>.mp4 và xuat/<ten>.dung.json
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import re
import shutil
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, doc_json, ffmpeg

DEM_DAU = 0.10          # lấy trước từ đầu 0,10 s
DEM_CUOI = 0.12         # lấy sau từ cuối 0,12 s (luật: ≥ 0,06 s)
GAP0 = 0.18             # đệm sau mỗi câu
DEM_NOI = "%.2f giây trước từ đầu và %.2f giây sau từ cuối" % (DEM_DAU, DEM_CUOI)
CAN_HINH = "eq=contrast=1.03:saturation=1.06,colorbalance=bm=-0.12:rm=0.02,curves=all='0/0 0.25/0.30 0.5/0.57 0.85/0.87 1/0.97',vignette=angle=0.45"
CHUOI_GIONG = ("highpass=f=90,afftdn=nr=10:nf=-32,equalizer=f=3000:t=q:w=1:g=1.5,"
               "acompressor=threshold=-20dB:ratio=2.5:attack=5:release=90")
BO_DAU = re.compile(r"[,.;:…]+$")


def chuan(w):
    return re.sub(r"[^\w]", "", w.lower())


def doc_loi(du_an, clip, cache):
    if clip not in cache:
        f = Path(du_an) / "phan-tich" / (clip + ".loi.json")
        if not f.exists():
            raise Loi("Chưa có phan-tich/%s.loi.json: chạy boc-loi.py (footage-analysis) cho clip này." % clip)
        cache[clip] = doc_json(f)
    return cache[clip]


class NangLuong:
    """Năng lượng tiếng (RMS 10 ms) của một clip, để cắt mối nối đúng giữa khoảng lặng thay vì tin hoàn toàn mốc từ của whisper."""
    KHUNG = 0.01

    def __init__(self, du_an, clip):
        import numpy as np
        import wave
        f = chung.tim_clip(du_an, clip)
        tam = Path(du_an) / "tam" / "_nang-luong"
        tam.mkdir(parents=True, exist_ok=True)
        wav = tam / (clip + ".16k.wav")
        if not wav.exists():
            ffmpeg(["-i", str(f), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)], han=600)
        with wave.open(str(wav), "rb") as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768
        k = int(16000 * self.KHUNG)
        n = len(x) // k
        r = np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(axis=1) + 1e-12)
        self.e = np.convolve(r, np.ones(3) / 3, mode="same")        # làm mượt 30 ms
        self.np = np

    def thung_lung(self, lo, hi):
        """Thời điểm (giây) có năng lượng thấp nhất trong [lo, hi]."""
        a = max(0, int(lo / self.KHUNG))
        b = max(a + 1, min(len(self.e), int(hi / self.KHUNG) + 1))
        return (a + int(self.np.argmin(self.e[a:b]))) * self.KHUNG + self.KHUNG / 2


def diem_noi(p, q, nl):
    """Điểm cắt giữa từ p (trước) và từ q (sau): đáy năng lượng trong khoảng lặng quanh chỗ whisper ghi p kết thúc.
    Mốc từ của whisper hay sai 0,1–0,3 s (từ sau bị ghi bắt đầu đúng chỗ từ trước kết thúc), nên không cộng đệm cố định."""
    e = p["den"]
    hi = min(e + 0.22, max(e + 0.03, q["den"] - 0.05))
    return nl.thung_lung(e, hi)


def lang_gieng(lj, id_cau):
    """(từ cuối của câu liền trước, từ đầu của câu liền sau) trong cùng clip theo loi.json; None nếu không có."""
    ds = lj["cau"]
    k = next((i for i, x in enumerate(ds) if x["id"] == id_cau), None)
    if k is None:
        return None, None
    truoc = ds[k - 1]["tu_chi_tiet"][-1] if k > 0 and ds[k - 1]["tu_chi_tiet"] else None
    sau = ds[k + 1]["tu_chi_tiet"][0] if k + 1 < len(ds) and ds[k + 1]["tu_chi_tiet"] else None
    return truoc, sau


def khoang_cau(cau, w, nl=None, truoc=None, sau=None):
    """Mốc cắt một câu: trả (bắt_đầu, kết_thúc, danh_sách_từ_đã_chọn).
    Có `nl` (NangLuong): đầu và cuối câu cắt tại đáy năng lượng giữa hai từ (từ lân cận kể cả của câu trước/sau trong clip: `truoc`, `sau`).
    Hai câu liền nhau trong clip dùng CHUNG một điểm cắt nên không lặp, không cụt từ."""
    a = cau.get("tu_tu") or 1
    b = cau.get("den_tu") or len(w)
    ws = w[a - 1:b]
    if nl is None:
        bd = max(0.0, ws[0]["tu"] - DEM_DAU)
        kt = ws[-1]["den"] + DEM_CUOI
        if b < len(w):
            kt = min(kt, w[b]["tu"] - 0.02)           # không lấn sang từ kế tiếp
        if a > 1:
            bd = max(bd, w[a - 2]["den"] + 0.02)
        return bd, max(kt, ws[-1]["den"] + 0.06), ws
    pre = w[a - 2] if a > 1 else truoc
    nxt = w[b] if b < len(w) else sau
    if pre is not None and ws[0]["tu"] - pre["den"] < 0.6:
        bd = diem_noi(pre, ws[0], nl)             # cùng một hàm cho cuối câu trước và đầu câu này: hai câu liền nhau dùng CHUNG điểm cắt
    else:
        bd = max(0.0, ws[0]["tu"] - DEM_DAU)
    if nxt is not None and nxt["tu"] - ws[-1]["den"] < 0.6:
        kt = diem_noi(ws[-1], nxt, nl)
    else:
        kt = ws[-1]["den"] + DEM_CUOI
    return bd, kt, ws


def doan_tay(pt, bd, kt, o_phu):
    """Các khoảng cử chỉ tay (giây trong câu) mà phần hình chính (không bị cảnh phụ che) vẫn để lộ. o_phu: [(từ, đến)] giây trong câu."""
    ra = []
    for d in pt.get("doan", []):
        if not d.get("cu_chi_tay"):
            continue
        g0, g1 = max(d["tu"], bd) - bd, min(d["den"], kt) - bd
        if g1 - g0 < 0.2:
            continue
        con = [(g0, g1)]
        for (p0, p1) in o_phu:
            moi = []
            for (x0, x1) in con:
                if p1 <= x0 or p0 >= x1:
                    moi.append((x0, x1))
                else:
                    if p0 > x0:
                        moi.append((x0, p0))
                    if p1 < x1:
                        moi.append((p1, x1))
            con = moi
        ra += [(x0, x1) for (x0, x1) in con if x1 - x0 >= 0.2]
    return ra


def phan_con_lai(g0, g1, o_phu, toi_thieu=0.2):
    """Phần của khoảng (g0, g1) giây trong câu mà các cảnh phụ o_phu [(từ, đến)] KHÔNG che, chỉ giữ mẩu dài ≥ toi_thieu."""
    con = [(g0, g1)]
    for (p0, p1) in o_phu:
        moi = []
        for (x0, x1) in con:
            if p1 <= x0 or p0 >= x1:
                moi.append((x0, x1))
            else:
                if p0 > x0:
                    moi.append((x0, p0))
                if p1 < x1:
                    moi.append((p1, x1))
        con = moi
    return [(x0, x1) for (x0, x1) in con if x1 - x0 >= toi_thieu]


def kiem(kh, du_an):
    ds = []
    luat = chung.luat_noi_dung(du_an)             # công tắc luật nội dung (luat-noi-dung.json), mặc định tắt: gio_tay, ao_rong, ten_thiet_bi
    if kh.get("loai") != "tuong-thuat":
        ds.append('loai phải là "tuong-thuat" (đang là %r).' % kh.get("loai"))
    chung.kiem_ten_va_nhac(kh, du_an, ds, can_nhac=False)
    cs = kh.get("cau")
    if not isinstance(cs, list) or not 3 <= len(cs) <= 12:
        ds.append("cau phải là danh sách 3–12 câu (đang có %s)." % (len(cs) if isinstance(cs, list) else "không phải danh sách"))
        return ds, []
    cache_loi, cache_pt, cache_nl = {}, {}, {}
    chon = []
    nghi = []
    dung_khoang = []
    tong = 0.0
    sua = kh.get("sua_tu", {})
    if not isinstance(sua, dict):
        ds.append('sua_tu phải là {"từ nghe sai": "từ đúng"}.')
        sua = {}
    da_xn = kh.get("da_xac_nhan_chinh_ta") is True
    sua_dung = set()
    tl_chu = chung.tra_loi_doi_chu(kh)
    tl_dung = set()                          # khoá tra_loi đã tác dụng ở ít nhất một chỗ
    ap_tl = []
    for i, c in enumerate(cs, 1):
        ma = "cau %d" % i
        if not isinstance(c, dict) or not isinstance(c.get("id"), str) or "#" not in c["id"]:
            ds.append("%s: cần id dạng \"<tên-clip>#<số>\" lấy từ phan-tich/<tên-clip>.loi.json." % ma)
            continue
        clip = c["id"].split("#")[0]
        try:
            lj = doc_loi(du_an, clip, cache_loi)
            pt = cache_pt.get(clip) or cache_pt.setdefault(clip, chung.doc_phan_tich(du_an, clip))
            chung.tim_clip(du_an, clip)
        except Loi as e:
            ds.append("%s: %s" % (ma, e))
            continue
        m = next((x for x in lj["cau"] if x["id"] == c["id"]), None)
        if not m:
            ds.append("%s: không có câu %s trong %s.loi.json (có %d câu, id #1…#%d)." % (ma, c["id"], clip, len(lj["cau"]), len(lj["cau"])))
            continue
        if m["nghi_bia"]:
            ds.append("%s: câu %s bị đánh dấu nghi bịa (%s). Không được dùng; chọn câu khác." % (ma, c["id"], "; ".join(m["ly_do_nghi_bia"])))
            continue
        w = m["tu_chi_tiet"]
        a, b = c.get("tu_tu") or 1, c.get("den_tu") or len(w)
        if not (isinstance(a, int) and isinstance(b, int) and 1 <= a <= b <= len(w)):
            ds.append("%s: tu_tu/den_tu phải là số thứ tự từ (1…%d) với tu_tu ≤ den_tu." % (ma, len(w)))
            continue
        if b - a + 1 < 3:
            ds.append("%s: đoạn chọn chỉ có %d từ, phải ≥ 3 từ." % (ma, b - a + 1))
            continue
        try:
            nl = cache_nl.get(clip) or cache_nl.setdefault(clip, NangLuong(du_an, clip))
        except Exception as e:
            nl = None
            ds.append("%s: không đọc được tiếng của %s để cắt mối nối (%s)." % (ma, clip, e))
        tr, sa = lang_gieng(lj, c["id"])
        bd, kt, ws = khoang_cau(c, w, nl, tr, sa)
        n = max(1, round((kt - bd + GAP0) * chung.FPS))
        dur = n / chung.FPS
        tong += dur
        z = c.get("zoom", 1.0)
        if not isinstance(z, (int, float)) or isinstance(z, bool) or not 1.0 <= z <= 1.3:
            ds.append("%s: zoom phải trong 1.0–1.3 (đang là %r)." % (ma, z))
        if not chung.doan_dung_duoc(pt, bd, kt):
            bad = [d for d in pt["doan"] if d["den"] > bd and d["tu"] < kt and not d["dung_duoc"]]
            ds.append("%s: hình của câu %s (%.1f–%.1fs) có đoạn bị loại: %s. Chọn câu khác, hoặc rút tu_tu/den_tu tránh đoạn đó." % (
                ma, c["id"], bd, kt, "; ".join("%.0f–%.0fs vì %s" % (d["tu"], d["den"], ",".join(d["ly_do_loai"])) for d in bad) or "ngoài phân tích"))
        for (c2, x, y, nhan) in dung_khoang:
            if c2 == clip and bd < y - 0.03 and kt > x + 0.03:   # đoạn tiếng của hai câu cùng clip không được chồng nhau (chồng là lặp âm ở mối nối)
                ds.append("%s: lấy đoạn clip %s giây %.1f–%.1f, trùng %s (%.1f–%.1f%s). Mỗi đoạn chỉ dùng một lần: đổi tu_tu/den_tu hoặc chọn câu khác." % (
                    ma, clip, bd, kt, nhan, x, y, ", gồm đệm %s" % DEM_NOI if nhan.startswith("lời của câu") else ""))
        dung_khoang.append((clip, bd, kt, "lời của câu %d" % i))
        sc = c.get("sua_cau")
        if sc is not None:
            if not isinstance(sc, dict):
                ds.append('%s: sua_cau phải là {"vị trí từ trong câu": "chữ đúng"} (vị trí đánh số như tu_tu/den_tu).' % ma)
            else:
                for k, v in sc.items():
                    try:
                        vt = int(k)
                    except Exception:
                        ds.append("%s: sua_cau có khoá %r không phải số thứ tự từ." % (ma, k))
                        continue
                    if not a <= vt <= b:
                        ds.append("%s: sua_cau vị trí %d ngoài đoạn từ đã chọn (%d–%d)." % (ma, vt, a, b))
                    if not isinstance(v, str) or len(v) > 40:
                        ds.append("%s: sua_cau[%s] phải là chữ ≤ 40 ký tự (rỗng = bỏ từ)." % (ma, k))
        tu_goc = {chuan(t["w"]) for t in ws}
        for k in c.get("nhan_manh", []) or []:
            if chuan(k) not in tu_goc:
                ds.append("%s: nhan_manh \"%s\" không phải từ trong câu đã chọn." % (ma, k))
        for t in ws:
            if t["p"] < 0.5:
                nghi.append((clip, t["w"], t["tu"]))
            if t["w"] in sua or chuan(t["w"]) in {chuan(k) for k in sua}:
                sua_dung.add(chuan(t["w"]))
        # cảnh phụ và nhịp hình
        pu = c.get("canh_phu", []) or []
        if not isinstance(pu, list):
            ds.append("%s: canh_phu phải là danh sách." % ma)
            pu = []
        moc = []
        for j, p in enumerate(pu, 1):
            mp = "%s canh_phu %d" % (ma, j)
            try:
                o, d, tu, pclip = float(p["o_giay"]), float(p["d"]), float(p["tu"]), p["clip"]
            except Exception:
                ds.append("%s: cần o_giay (giây trong câu), clip, tu, d (số)." % mp)
                continue
            if not 0.8 <= d <= 3.5:
                ds.append("%s: d phải trong 0.8–3.5 giây." % mp)
            if o < 0 or o + d > dur + 0.01:
                ds.append("%s: o_giay+d=%.1f vượt độ dài câu %.1fs." % (mp, o + d, dur))
            try:
                chung.tim_clip(du_an, pclip)
                ptp = cache_pt.get(pclip) or cache_pt.setdefault(pclip, chung.doc_phan_tich(du_an, pclip))
            except Loi as e:
                ds.append("%s: %s" % (mp, e))
                continue
            if tu < 0 or tu + d > ptp["thoi_luong"] + 0.05 or not chung.doan_dung_duoc(ptp, tu, tu + d):
                ds.append("%s: %s giây %.1f–%.1f không nằm trong đoạn dùng được." % (mp, pclip, tu, tu + d))
            for (c2, x, y, nhan) in dung_khoang:
                if c2 == pclip and tu < y and tu + d > x:
                    ds.append("cảnh phụ thứ %d của câu %d lấy đoạn clip %s giây %.1f–%.1f, trùng %s (%.1f–%.1f%s). Đổi 'tu' sang đoạn khác của clip (hoặc clip khác)." % (
                        j, i, pclip, tu, tu + d, nhan, x, y, ", gồm đệm %s" % DEM_NOI if nhan.startswith("lời của câu") else ""))
            dung_khoang.append((pclip, tu, tu + d, "đoạn cảnh phụ thứ %d của câu %d" % (j, i)))
            moc.append((o, o + d))
        moc.sort()
        if luat["gio_tay"]:
            for (g0, g1) in doan_tay(pt, bd, kt, moc):
                ds.append("%s: hình người nói ở giây %.1f–%.1f của câu (clip %s %.1f–%.1fs) có giơ/vẫy tay (phan-tich ghi cu_chi_tay) mà chưa có canh_phu che. "
                          "Thêm canh_phu {o_giay: %.1f, d: %.1f, clip, tu} phủ đúng đoạn đó (tiếng người nói vẫn chạy), hoặc chọn câu khác." % (
                              ma, g0, g1, clip, bd + g0, bd + g1, max(0.0, g0 - 0.2), min(3.5, max(0.8, g1 - g0 + 0.4))))
            # chốt cử chỉ tay BẰNG MÁY (không chỉ dựa vào nhãn của bản phân tích): dò tư thế người nói ở 4 mốc/giây trong đúng đoạn cắt
            try:
                tay_may = chung.tay_gio_trong_khoang(chung.ban_xem_nhe(du_an, clip), bd, kt)
            except Exception as e:
                tay_may = None
                print("CẢNH BÁO: không dò được tay ở %s (%s)." % (ma, e))
            if tay_may:
                for (t0, t1, mt) in tay_may:
                    for (g0, g1) in phan_con_lai(t0 - bd, t1 - bd, moc):
                        ds.append("%s: MÁY DÒ THẤY người nói giơ/vẫy tay ở giây %.1f–%.1f của câu (clip %s %.1f–%.1fs; %s) mà chưa có canh_phu che. "
                                  "Thêm canh_phu {o_giay: %.1f, d: %.1f, clip, tu} phủ đúng đoạn đó (tiếng người nói vẫn chạy), hoặc rút tu_tu/den_tu bỏ đoạn đó, hoặc chọn câu khác." % (
                                      ma, g0, g1, clip, bd + g0, bd + g1, mt, max(0.0, g0 - 0.2), min(3.5, max(0.8, g1 - g0 + 0.4))))
        # Cảnh ÁO RỘNG / CHÚI XUỐNG (luật ao_rong, mặc định tắt) và "3 giây đầu phải có mặt người hoặc cảnh đẹp" (luôn bật).
        # Máy dò tư thế chỉ chạy khi ao_rong bật (cả câu), còn khi tắt thì chỉ chạy cho 3 giây đầu của câu đầu.
        tt = None
        if luat["ao_rong"] or i == 1:
            try:
                dai_do = (kt - bd) if luat["ao_rong"] else min(kt - bd, 3.2)
                nmau = max(4, int(dai_do * 3) + 1)
                tt = chung.tu_the_trong_cat(chung.ban_xem_nhe(du_an, clip), bd, dai_do, cx=0.56 if 0.9 < chung.thong_so(chung.tim_clip(du_an, clip))["w"] / chung.thong_so(chung.tim_clip(du_an, clip))["h"] < 1.1 else 0.5, so_mau=nmau)
            except Exception as e:
                tt = None
                print("CẢNH BÁO: không dò được tư thế người ở %s (%s)." % (ma, e))
        if tt:
            doan_ao, moc_ao = chung.doan_ao_chui(tt)
            if luat["ao_rong"]:
                for (t0, t1, ao) in doan_ao:
                    for (g0, g1) in phan_con_lai(max(0.0, t0 - bd), t1 - bd, moc, toi_thieu=0.5):
                        ds.append("%s: hình người nói ở giây %.1f–%.1f của câu (clip %s %.1f–%.1fs) là cảnh QUAY CHÚI XUỐNG/ÁO RỘNG: vạt áo phủ %.0f%% khung, không thấy đầu (giới hạn %.0f%%), mà chưa có canh_phu che. "
                                  "Thêm canh_phu {o_giay: %.1f, d: %.1f, clip, tu} phủ đúng đoạn đó (cảnh có người rõ hoặc cảnh đẹp từ clip khác; tiếng người nói vẫn chạy), hoặc chọn câu khác." % (
                                      ma, g0, g1, clip, bd + g0, bd + g1, ao * 100, chung.AO_CANH_NGUONG * 100, max(0.0, g0 - 0.1), min(3.5, max(0.8, g1 - g0 + 0.2))))
            if i == 1:
                xau = sorted(t - bd for t, m in moc_ao.items() if t - bd <= 3.0 and m["co_nguoi"] and not m["thay_dau"] and m["ao"] >= 0.15)
                con = [g for g in xau if any(abs(g - x) < 1e-9 for (a0, a1) in phan_con_lai(0.0, 3.0, moc, toi_thieu=0.0) for x in [g] if a0 - 1e-9 <= g <= a1 + 1e-9)]
                if con:
                    ds.append("%s: 3 GIÂY ĐẦU của video phải có mặt người hoặc cảnh đẹp, nhưng hình người nói ở giây %s của câu đầu chỉ thấy thân áo (không thấy đầu) mà chưa có canh_phu che. "
                              "Thêm canh_phu {o_giay: 0.0, d: 3.0, clip, tu} bằng cảnh có người rõ hoặc cảnh đẹp phủ 3 giây đầu, hoặc chọn câu đầu khác có mặt người." % (ma, ", ".join("%.1f" % g for g in con[:6])))
        for (x1, y1), (x2, y2) in zip(moc, moc[1:]):
            if x2 < y1 - 0.01:
                ds.append("%s: hai cảnh phụ chồng nhau." % ma)
        cur = 0.0
        for (x, y) in moc + [(dur, dur)]:
            if x - cur > 4.0 + 1e-6:
                ds.append("%s: có đoạn hình %.1fs liền một cảnh (từ %.1fs đến %.1fs trong câu), phải ≤ 4s. Chèn thêm canh_phu vào chỗ đó." % (ma, x - cur, cur, x))
            if 0 < x - cur < 0.7 and cur > 0:
                ds.append("%s: có đoạn hình chỉ %.1fs ở giây %.1f trong câu (quá ngắn, chớp). Dời canh_phu." % (ma, x - cur, cur))
            cur = y
        sua_ok = sua if isinstance(sua, dict) else {}
        hien0, _ = chu_in_cau(c, ws, sua_ok, {})            # chữ in TRƯỚC khi áp tra_loi
        _hien, ap = chu_in_cau(c, ws, sua_ok, tl_chu)
        ap_tl.extend((i, x) for x in ap)
        gom0 = [chung._ck(x) for x in hien0 if x]
        for k0 in range(len(gom0)):                        # khoá tra_loi gặp ở chữ sẽ in (kể cả chỗ đã đúng sẵn) cũng tính là có tác dụng
            for L in range(1, 5):
                g = "".join(gom0[k0:k0 + L])
                if g in tl_chu:
                    tl_dung.add(g)
        chon.append({"id": c["id"], "clip": clip, "bd": bd, "kt": kt, "dur": dur, "n": n, "a": a, "b": b, "hien": _hien})
    for k in sua:
        if chuan(k) not in sua_dung:
            ds.append("sua_tu: từ \"%s\" không xuất hiện trong lời đã chọn." % k)
    can_xn = [(cl, w, t) for (cl, w, t) in nghi if chuan(w) not in {chuan(k) for k in sua}]
    if can_xn and not da_xn:
        ds.append("CẦN NGƯỜI DÙNG XÁC NHẬN CHÍNH TẢ: whisper không chắc các từ này (clip, từ, giây): %s. CHƯA hỏi người dùng lúc này: chạy skill caption-proofread trước (lệnh ở BƯỚC TIẾP bên dưới), "
                  "rồi gom MỘT lần hỏi gồm khối TOÀN BỘ CHỮ SẼ IN và các mục cần hỏi (gồm các từ này). Họ sửa từ nào thì ghi vào sua_tu {\"sai\":\"đúng\"}; "
                  "đặt \"da_xac_nhan_chinh_ta\": true chỉ SAU KHI họ đã đọc khối chữ sẽ in và xác nhận. KHÔNG tự đoán." %
                  "; ".join("%s \"%s\" %.1fs" % x for x in can_xn[:12]))
    if tong and not 15 <= tong <= 75:
        ds.append("Tổng độ dài ước tính %.1fs, nên 15–75 giây (thêm/bớt câu)." % tong)
    dmt = kh.get("dai_muc_tieu")
    if dmt is not None:
        if not isinstance(dmt, (int, float)) or isinstance(dmt, bool) or not 10 <= dmt <= 90:
            ds.append("dai_muc_tieu (giây) phải là số 10–90, lấy từ đề bài của người dùng (đang là %r)." % (dmt,))
        elif tong and abs(tong - dmt) > 0.10 * dmt:
            thieu = dmt - tong
            ds.append("ĐỘ DÀI LỆCH ĐỀ BÀI: tổng các câu ước tính %.1fs, đề bài muốn khoảng %.0fs (lệch %.0f%%, cho phép 10%%). %s" % (
                tong, dmt, 100 * abs(tong - dmt) / dmt,
                ("Thêm khoảng %.0f giây câu nữa (mỗi câu thường 2–5 s): chọn thêm câu chưa dùng trong phan-tich/*.loi.json, nhớ chọn câu không bị loại, không nghi bịa." % thieu) if thieu > 0
                else "Bớt khoảng %.0f giây (bỏ câu yếu nhất hoặc rút tu_tu/den_tu)." % -thieu))
    elif dmt is None and tong:
        print("GỢI Ý: đề bài của người dùng có nói độ dài (vd \"khoảng 40 giây\") thì ghi \"dai_muc_tieu\": 40 vào kế hoạch để máy soát độ dài.")
    tt = kh.get("tieu_de")
    if tt is not None and (not isinstance(tt, str) or not 3 <= len(tt) <= 40 or chung.co_tu_cam(tt, du_an)):
        ds.append("tieu_de (tuỳ chọn) phải là chữ 3–40 ký tự%s." % (", không nhắc từ trong tu-cam.txt (luật ten_thiet_bi đang bật)" if luat["ten_thiet_bi"] else ""))
    chon_ap_tl[:] = ap_tl
    goc_khoa = {chung._ck(k): k for k in (kh.get("tra_loi") or {}) if isinstance(kh.get("tra_loi"), dict)}       # in ĐÚNG khoá người dùng ghi, không in dạng chữ thường
    for khoa, v in tl_chu.items():
        if khoa in tl_dung:
            continue
        khoa = goc_khoa.get(khoa, khoa)
        gop = [w for x in chon for w in x.get("hien", []) if w and chung._ck(v) == chung._ck(w)]
        if gop:
            print("LƯU Ý (không chặn): tra_loi khoá \"%s\" không khớp từ riêng nào trong chữ sẽ in, vì từ đó đã được gộp vào \"%s\" (do sua_cau hoặc số tách rời); chữ in đã đúng như bạn trả lời, khoá này không làm gì thêm." % (khoa, gop[0]))
        else:
            print("LƯU Ý (không chặn): tra_loi khoá \"%s\" -> \"%s\" không khớp từ nào trong chữ sẽ in của các câu đã chọn (từ đó không có trong các câu, hoặc đã bị sua_cau bỏ); khoá này không có tác dụng ở lần dựng này." % (khoa, v))
    return ds, chon


chon_ap_tl = []                                 # (số câu, chỗ tra_loi đã áp) của lần kiem() gần nhất, để main() in ra


def gom_cum(ws, sua):
    """Gom từ thành cụm 2–6 từ theo ngắt hơi. Trả [(danh_sách_từ, bắt_đầu, kết_thúc)] theo giây trong clip."""
    cum, cur = [], []
    for i, t in enumerate(ws):
        cur.append(t)
        sau = ws[i + 1] if i + 1 < len(ws) else None
        ngat = sau is None or sau["tu"] - t["den"] > 0.25 or len(cur) >= 6 or sum(len(x["w"]) + 1 for x in cur) >= 26 \
            or (re.search(r"[.?!,;]$", t["w"]) and len(cur) >= 2)
        if ngat:
            cum.append(cur)
            cur = []
    ra = []
    for c in cum:                                  # cụm 1 từ: dính vào cụm kế (hoặc trước) nếu được
        if len(c) == 1 and ra and len(ra[-1]) + 1 <= 6:
            ra[-1] = ra[-1] + c
        else:
            ra.append(c)
    return ra


def hien_thi(t, sua):
    w = BO_DAU.sub("", t["w"])
    for k, v in sua.items():
        if chuan(k) == chuan(w):
            return v
    return w


def chu_in_cau(c, ws, sua, tl):
    """Chữ SẼ IN của từng từ trong câu (cùng thứ tự với ws; "" = từ bị bỏ). Thứ tự ưu tiên: sua_cau (theo vị trí), sua_tu (theo từ), rồi tra_loi của người dùng
    (đổi đúng chữ người dùng đã trả lời: "KP" + "215" trả lời "KP215" in liền). Trả (danh_sách_chữ, danh_sách_chỗ_tra_loi_đã_áp)."""
    a0 = c.get("tu_tu") or 1
    sc_ = chung.sua_cau_cua(c)
    hien = []
    for k, t in enumerate(ws):
        vt = a0 + k
        hien.append(sc_[vt] if vt in sc_ else hien_thi(t, sua))
    hien, _ = chung.gop_so_tach(hien)
    return chung.ap_tra_loi(hien, tl or {})


def chu_cac_cum(c, ws, sua, tl, cums=None):
    """Chữ SẼ IN của từng cụm phụ đề: [[(chữ, nhấn_mạnh)...] mỗi cụm]. dung.py vẽ phụ đề bằng đúng hàm này; caption-proofread dùng nó để in khối TOÀN BỘ CHỮ SẼ IN
    cho người dùng đọc trước khi dựng thật. Trả (danh_sách_cụm_chữ, các_chỗ_tra_loi_đã_áp)."""
    hien, ap = chu_in_cau(c, ws, sua, tl)
    cums = cums if cums is not None else gom_cum(ws, sua)
    chi_so = {id(t): k for k, t in enumerate(ws)}
    nhan = {chuan(k) for k in (c.get("nhan_manh") or [])}
    ra = []
    for cm in cums:
        ra.append([(hien[chi_so[id(t)]], chuan(t["w"]) in nhan) for t in cm if hien[chi_so[id(t)]]])
    return ra, ap


def khoi_chu_se_in(kh, du_an):
    """Toàn bộ chữ SẼ IN lên video theo thứ tự: [("tiêu đề"|"câu N", [cụm 1, cụm 2...])], đã áp sua_cau, sua_tu, tra_loi. caption-proofread in khối này cho người dùng đọc và
    ghi mã băm của nó (ma_khoi_chu) vào .soat-chu.json; lệnh dựng so lại để biết chữ sắp in còn đúng là khối đã in ra cho người dùng."""
    ra = []
    if kh.get("tieu_de"):
        ra.append(("tiêu đề", [str(kh["tieu_de"])]))
    sua = kh.get("sua_tu") or {}
    tl = chung.tra_loi_doi_chu(kh)
    cache = {}
    for i, c in enumerate(kh["cau"], 1):
        lj = doc_loi(du_an, c["id"].split("#")[0], cache)
        m = next(x for x in lj["cau"] if x["id"] == c["id"])
        _, _, ws = khoang_cau(c, m["tu_chi_tiet"])
        cums, _ = chu_cac_cum(c, ws, sua, tl)
        ra.append(("câu %d" % i, [" ".join(chung.chu_hien_thi(w) for w, _ in cm) for cm in cums if cm]))
    return ra


def ma_khoi_chu(khoi):
    import hashlib
    return hashlib.sha1(json.dumps([[t, c] for t, c in khoi], ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def theo_mat(f, ts, a, b, z):
    """Cắt 9:16 bám mặt trên đoạn nguồn [a,b]: trả (cx0, vx, cy). Mặt đặt ở 0,47 chiều ngang và 0,36 chiều dọc khung cắt."""
    w, h = ts["w"], ts["h"]
    if abs(w / h - chung.W / chung.H) < 0.01:
        return None
    cw, ch, _, _ = chung.hinh_cat(w, h, 0.5, 0.5, z)
    mocs = [a + k * 0.5 for k in range(max(2, int((b - a) / 0.5) + 1)) if a + k * 0.5 <= b]
    ds = [(t - a, v) for t, v in chung.tim_mat_video(f, mocs) if v]
    default_cx = 0.56 if 0.9 < w / h < 1.1 else 0.5
    if len(ds) < 2:
        return (default_cx, 0.0, 0.5)
    xs = [(t, fx + 0.03 * cw / w) for t, (fx, fy, fh) in ds]
    ys = sorted(fy + 0.14 * ch / h for t, (fx, fy, fh) in ds)
    n = len(xs)
    mt = sum(t for t, _ in xs) / n
    mx = sum(x for _, x in xs) / n
    den = sum((t - mt) ** 2 for t, _ in xs)
    vx = sum((t - mt) * (x - mx) for t, x in xs) / den if den > 1e-6 else 0.0
    vx = max(-0.04, min(0.04, vx))
    cx0 = mx - vx * mt
    return (cx0, vx, ys[len(ys) // 2])


def tao_giong(f, bd, kt, dur, wav):
    # Cắt bằng atrim sau khi giải mã (chính xác). Không dùng -ss trước -i: ffmpeg 9 trên một số file mp4 bắt đầu từ mốc khung chính kế tiếp,
    # mất tới 1 giây đầu tiếng nói rồi apad bù im lặng ở cuối câu.
    ffmpeg(["-i", str(f), "-vn", "-af",
            "atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,%s,afade=t=in:st=0:d=0.03,afade=t=out:st=%.3f:d=0.06,loudnorm=I=-17:TP=-2:LRA=11,aresample=48000,apad=whole_dur=%.4f" % (bd, kt, CHUOI_GIONG, max(0, kt - bd - 0.06), dur),
            "-t", "%.4f" % dur, "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(wav)], han=300)


def kiem_noi_whisper(giong_wav, chon, kh, du_an, cache_loi, tam):
    """Nghe lại vùng ±1 s quanh mỗi mối nối của giọng đã ghép bằng whisper small (một con): từ cuối câu trước LẶP ở đầu câu sau thì báo lỗi.
    Trả danh sách lỗi (rỗng nếu sạch)."""
    import wave
    import numpy as np
    chung.can_thu_vien("faster_whisper")
    from faster_whisper import WhisperModel
    with wave.open(str(giong_wav), "rb") as w:
        sr, nch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768
    if nch > 1:
        x = x.reshape(-1, nch).mean(axis=1)
    k = 16000 / sr
    x = np.interp(np.arange(0, len(x) * k) / k, np.arange(len(x)), x).astype("float32") if sr != 16000 else x
    try:
        model = WhisperModel("small", device="cpu", compute_type="int8", download_root=str(chung.NHA / "models"))
    except Exception as e:
        raise Loi("Không nạp được model giọng nói small (%s: %s). Tải sẵn bằng: %s" % (type(e).__name__, str(e)[:200], chung.lenh("cai-dat.py", "--chi-tai-model", "small")))
    # nghe cả đoạn giọng đã ghép MỘT lần (cửa sổ 2 giây quanh mối nối làm whisper bịa chữ ở chỗ lặng), rồi xét lân cận từng mối nối
    seg, _ = model.transcribe(x, language="vi", word_timestamps=True, vad_filter=False, condition_on_previous_text=False, beam_size=5)
    tu = []
    for sg in seg:
        for wd in (sg.words or []):
            tu.append((chuan(wd.word), wd.start, wd.end, wd.word.strip()))
    loi = []
    t = 0.0
    for i in range(len(chon) - 1):
        t += chon[i]["dur"]
        tu_a, tu_b = tu_cua_cau(du_an, chon, i, cache_loi), tu_cua_cau(du_an, chon, i + 1, cache_loi)
        mong_doi = bool(tu_a and tu_b and chuan(tu_a[-1]) == chuan(tu_b[0]))
        for j in range(len(tu) - 1):
            if tu[j][0] and tu[j][0] == tu[j + 1][0] and tu[j][2] <= t + 0.35 and tu[j + 1][1] >= t - 0.35 and not mong_doi:
                loi.append("LẶP TỪ Ở MỐI NỐI giây %.1f (giữa câu %d và %d): whisper nghe lại thấy \"%s %s\"; lời chọn không có chỗ lặp này. "
                           "Hai câu này đang chồng lên nhau ở âm cuối/đầu từ. Đổi câu liền sau/trước, hoặc rút den_tu của câu %d bỏ từ cuối, hoặc rút tu_tu của câu %d bỏ từ đầu." % (
                               t, i + 1, i + 2, tu[j][3], tu[j + 1][3], i + 1, i + 2))
                break
        print("  mối nối %d (giây %.1f): nghe lại \"%s\"" % (i + 1, t, " ".join(z[3] for z in tu if z[1] >= t - 1.0 and z[2] <= t + 1.0)))
    return loi


def tu_cua_cau(du_an, chon, i, cache_loi):
    """Các từ (đúng chữ whisper bóc) của câu thứ i đã chọn."""
    c = chon[i]
    lj = doc_loi(du_an, c["clip"], cache_loi)
    m = next(x for x in lj["cau"] if x["id"] == c["id"])
    return [t["w"] for t in m["tu_chi_tiet"][c["a"] - 1:c["b"]]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ke_hoach")
    ap.add_argument("--du-an")
    ap.add_argument("--chi-kiem", action="store_true")
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    kh = doc_json(a.ke_hoach)
    ds, chon = kiem(kh, du_an)
    if ds and all(d.startswith("CẦN NGƯỜI DÙNG XÁC NHẬN CHÍNH TẢ") for d in ds):
        # kế hoạch đúng, chỉ còn mục chờ người dùng: chỉ MỘT đường đi, chạy caption-proofread trước rồi mới hỏi
        print("KẾ HOẠCH SAI (%d lỗi). Sửa %s theo từng dòng rồi chạy lại, KHÔNG tự đổi script:" % (len(ds), a.ke_hoach))
        for i, l in enumerate(ds, 1):
            print("  %d. %s" % (i, l))
        print("Ngoài mục trên kế hoạch không còn lỗi nào.")
        print("BƯỚC TIẾP: skill caption-proofread (nghe lại bằng model lớn, bắt buộc trước lệnh dựng thật): %s" % chung.lenh("soat-chu.py", Path(a.ke_hoach).resolve(), "--du-an", du_an, skill="caption-proofread"))
        sys.exit(2)
    chung.bao_loi_ke_hoach(ds, a.ke_hoach)
    print("Kế hoạch ĐÚNG: %d câu, ước %.1fs." % (len(chon), sum(c["dur"] for c in chon)))
    for i_, x in chon_ap_tl:
        print("  tra_loi ĐỔI CHỮ IN ở câu %d: %s -> \"%s\" (đúng chữ người dùng đã trả lời)" % (i_, " + ".join('"%s"' % t for t in x["tu"]), x["thanh"]))
    if a.chi_kiem:
        print("BƯỚC TIẾP: skill caption-proofread (nghe lại bằng model lớn, bắt buộc trước lệnh dựng thật): %s" % chung.lenh("soat-chu.py", Path(a.ke_hoach).resolve(), "--du-an", du_an, skill="caption-proofread"))
        return
    chung.kiem_soat_chu(kh, a.ke_hoach)
    try:
        j_sc = json.loads((Path(a.ke_hoach).resolve().parent / (kh["ten"] + ".soat-chu.json")).read_text(encoding="utf-8"))
    except Exception:
        j_sc = {}
    if j_sc.get("ma_khoi_chu") and j_sc["ma_khoi_chu"] != ma_khoi_chu(khoi_chu_se_in(kh, du_an)):
        raise Loi("CHỮ SẼ IN ĐÃ KHÁC KHỐI caption-proofread in ra cho người dùng ở lần soát gần nhất (sau đó bạn sửa sua_cau, sua_tu hoặc tra_loi làm đổi chữ). Chạy lại caption-proofread (nhanh nhờ bộ nhớ đệm), "
                  "đưa người dùng đọc KHỐI MỚI, đợi họ xác nhận rồi mới đặt da_xac_nhan_chinh_ta: %s" % chung.lenh("soat-chu.py", Path(a.ke_hoach).resolve(), "--du-an", du_an, skill="caption-proofread"))
    ten = kh["ten"]
    sua = kh.get("sua_tu", {}) or {}
    tl_chu = chung.tra_loi_doi_chu(kh)
    tam = du_an / "tam" / ten
    tam.mkdir(parents=True, exist_ok=True)
    cache_loi = {}
    shots, wavs, pngs, moc = [], [], [], []
    # bước 1: giọng từng câu + ghép, nghe lại các mối nối bằng whisper TRƯỚC khi tốn công dựng hình
    for i, (c, ch) in enumerate(zip(kh["cau"], chon), 1):
        wav = tam / ("giong-%02d.wav" % i)
        tao_giong(chung.tim_clip(du_an, ch["clip"]), ch["bd"], ch["kt"], ch["dur"], wav)
        wavs.append(wav)
    giong_thu = tam / "giong-thu.wav"
    chung.noi_canh(wavs, giong_thu, tam)
    print("Nghe lại các mối nối bằng whisper small:")
    loi_noi = kiem_noi_whisper(giong_thu, chon, kh, du_an, cache_loi, tam)
    if loi_noi:
        print("MỐI NỐI CÂU CÓ LỖI (%d). Sửa kế hoạch rồi chạy lại, KHÔNG tự đổi script:" % len(loi_noi))
        for k, l in enumerate(loi_noi, 1):
            print("  %d. %s" % (k, l))
        shutil.rmtree(tam, ignore_errors=True)
        raise SystemExit(2)
    t0 = 0.0
    for i, (c, ch) in enumerate(zip(kh["cau"], chon), 1):
        lj = doc_loi(du_an, ch["clip"], cache_loi)
        m = next(x for x in lj["cau"] if x["id"] == c["id"])
        _, _, ws = khoang_cau(c, m["tu_chi_tiet"])
        f = chung.tim_clip(du_an, ch["clip"])
        ts = chung.thong_so(f)
        z = c.get("zoom", 1.0)
        dur, n, bd, kt = ch["dur"], ch["n"], ch["bd"], ch["kt"]
        # hình: chia theo cảnh phụ
        pu = sorted(c.get("canh_phu", []) or [], key=lambda p: p["o_giay"])
        cuts, cur = [], 0
        for p in pu:
            o = round(p["o_giay"] * chung.FPS)
            cuts.append(("chinh", cur, o - cur, None))
            dn = round(p["d"] * chung.FPS)
            cuts.append(("phu", o, dn, p))
            cur = o + dn
        cuts.append(("chinh", cur, n - cur, None))
        for k, (loai, o, nf, p) in enumerate([x for x in cuts if x[2] > 0], 1):
            ra = tam / ("canh-%02d-%02d.mp4" % (i, k))
            dai = nf / chung.FPS
            if loai == "chinh":
                ss = bd + o / chung.FPS
                g = theo_mat(f, ts, ss, ss + dai, z)
                if g is None:
                    vf = chung.vf_khung(ts["w"], ts["h"], z=z)
                else:
                    vf = chung.vf_khung_dong(ts["w"], ts["h"], (g[0], g[1]), g[2], z)
                chung.render_canh(f, ra, ss, dai, vf, extra_vf=CAN_HINH)
            else:
                fp = chung.tim_clip(du_an, p["clip"])
                tp = chung.thong_so(fp)
                chung.render_canh(fp, ra, p["tu"], dai, chung.vf_khung(tp["w"], tp["h"]), extra_vf=CAN_HINH)
            shots.append(ra)
        # phụ đề
        cums = gom_cum(ws, sua)
        lsts, _ = chu_cac_cum(c, ws, sua, tl_chu, cums)
        for j, cm in enumerate(cums):
            a_, b_ = t0 + (cm[0]["tu"] - bd), t0 + (cm[-1]["den"] - bd) + 0.10
            if j + 1 < len(cums):
                b_ = min(b_, t0 + (cums[j + 1][0]["tu"] - bd) - 0.02)
            b_ = max(b_, a_ + 0.5)
            if j + 1 < len(cums):
                b_ = min(b_, t0 + (cums[j + 1][0]["tu"] - bd) - 0.01)
            b_ = min(b_, t0 + dur)
            lst = lsts[j]
            if not lst:
                continue
            png = tam / ("pd-%02d-%02d.png" % (i, j))
            hop = chung.ve_phu_de(lst, png)
            pngs.append((png, a_, b_))
            moc.append({"cau": i, "chu": " ".join(chung.chu_hien_thi(x[0]) for x in lst), "bat_dau": round(a_, 3), "ket_thuc": round(b_, 3), "hop_chu": hop,
                        "tu_ve": [[x[0], bool(x[1])] for x in lst]})
        print("  câu %d: %s %.2f–%.2fs (%.2fs trên màn), %d cụm phụ đề, %d cảnh phụ" % (i, ch["clip"], bd, kt, dur, len(cums), len(pu)))
        t0 += dur
    tong = t0
    hinh = tam / "hinh.mp4"
    chung.noi_canh(shots, hinh, tam)
    giong = tam / "giong.wav"
    chung.noi_canh(wavs, giong, tam)
    mix = giong
    if kh.get("nhac"):
        nhac = tam / "nhac.wav"
        chung.nhac_wav(du_an, kh["nhac"], tong, nhac, am_db=kh["nhac"].get("am_db", 0.0), vao=0.6, ra_fade=1.6, I=-17.0)
        mix = tam / "mix.wav"
        ffmpeg(["-i", str(nhac), "-i", str(giong), "-filter_complex",
                "[1:a]asplit[v1][v2];[0:a]volume=0.15[m];[m][v2]sidechaincompress=threshold=0.04:ratio=5:attack=20:release=400[md];"
                "[v1][md]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.85:level=disabled[o]", "-map", "[o]", "-t", "%.3f" % tong,
                "-ar", "48000", "-ac", "2", str(mix)], han=600)
    hop_td = None
    if kh.get("tieu_de"):
        png = tam / "tieu-de.png"
        hop_td = chung.ve_nhan(kh["tieu_de"], png)
        pngs.append((png, 0.0, tong))
    cuoi = tam / "cuoi.wav"
    chung.loudnorm_cuoi(mix, cuoi, I=-14.0, TP=-2.0)
    ra = du_an / "xuat" / (ten + ".mp4")
    chung.ma_hoa_cuoi(hinh, pngs, cuoi, ra, tong, crf=19)
    do = chung.do_thanh_pham(ra)
    dj = {"loai": "tuong-thuat", "ten": ten, "thoi_luong": round(tong, 3), "phu_de": moc, "cau": chon,
          "tieu_de": ({"chu": kh["tieu_de"], "hop_chu": hop_td} if hop_td else None),
          "an_toan": {"x": [60, 920], "y": [150, 1480]}, "do": do, "ke_hoach": a.ke_hoach}
    # soát CHỮ THẬT trên khung hình của video vừa dựng (mỗi cụm phụ đề ở giữa cụm, nhãn tiêu đề ở đầu/giữa/cuối), không tin ffmpeg báo thành công
    print("Soát chữ trên khung hình thật của video (từng cụm phụ đề và nhãn tiêu đề):")
    kq_chu = chung.kiem_chu_tren_video(ra, chung.muc_chu_tu_dung_json(dj), tam)
    thieu = [x for x in kq_chu if not x["ok"]]
    dj["kiem_chu"] = {"so_phep_do": len(kq_chu), "thieu": thieu}
    if thieu:
        hong = Path(ra).with_name(ten + ".CHU-LOI.mp4")
        Path(ra).replace(hong)
        print("CHỮ BỊ MẤT TRÊN VIDEO (%d/%d chỗ). Video đã đổi tên thành %s, KHÔNG dùng:" % (len(thieu), len(kq_chu), hong.name))
        for k, x in enumerate(thieu, 1):
            print("  %d. %s ở giây %s: %s" % (k, x["ten"], x["giay"], x["vi_sao"]))
        print("Chạy lại đúng lệnh dựng; lỗi lặp lại thì dừng và báo người dùng kèm các dòng trên (không bỏ qua, không ghi 'ok').")
        raise SystemExit(2)
    print("  chữ có đủ ở %d/%d chỗ đo." % (len(kq_chu), len(kq_chu)))
    chung.ghi_dung_json(du_an, ten, dj)
    print("XONG: %s" % ra)
    print("Đo: %dx%d, %.2f fps, %.1fs, I=%.1f LUFS, TP=%.1f dBFS" % (do["rong"], do["cao"], do["fps"], do["dai"], do["I_LUFS"], do["TP_dBFS"]))
    print("BƯỚC TIẾP: skill video-quality-check, bước đo: %s" % chung.lenh("do.py", ra, "--du-an", du_an, skill="video-quality-check"))
    shutil.rmtree(tam, ignore_errors=True)


if __name__ == "__main__":
    chung.bat_loi(main)
