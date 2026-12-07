# -*- coding: utf-8 -*-
"""qa.py - SOÁT video đã dựng bằng số đo của máy: khung hình, đứng hình, giật, nháy sáng, âm lượng, vùng an toàn của chữ. / QA of the finished video by measurements.

  python qa.py xuat/phim-1.mp4                       # ghi xuat/phim-1.soat.json + in lỗi theo giây
Máy đo phần ĐO ĐƯỢC. Phần ĐẸP/CHỮ ĐỌC ĐƯỢC trên điện thoại do bạn (AI) tự xem lưới ảnh (sheet.py) rồi tự chấm. / The tool measures what can be measured; you (the AI) judge looks/legibility from the contact sheet (sheet.py).
"""
import argparse
import json
import re
import tempfile
from pathlib import Path

import numpy as np

import chung
from chung import _, Loi


def thong_tin(mp4):
    r = chung.ffmpeg(["-i", mp4], han=60, doc=True)
    t = r.stderr
    m = re.search(r"Video:.*?, (\d+)x(\d+).*?, ([\d.]+) fps", t, re.S)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    return {"w": int(m.group(1)) if m else 0, "h": int(m.group(2)) if m else 0, "fps": float(m.group(3)) if m else 0,
            "giay": (int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))) if d else 0,
            "co_am": "Audio:" in t}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    ap.add_argument("--ra", "--out", dest="ra", default="")
    ap.add_argument("--kb", default="", help=_("tam/kb.json: để biết chỗ chuyển cảnh (không bắt buộc)", "tam/kb.json: to know the scene cuts (optional)"))
    x = ap.parse_args()
    mp4 = Path(x.mp4)
    if not mp4.exists():
        raise Loi(_("Không có tệp %s", "No file %s") % mp4)
    loi, diem = [], {}
    with chung.buoc(_("Thông tin tệp", "File info")):
        ti = thong_tin(mp4)
        print("  %dx%d, %.2f fps, %.2f s, %s" % (ti["w"], ti["h"], ti["fps"], ti["giay"], _("có tiếng", "with audio") if ti["co_am"] else _("KHÔNG tiếng", "NO audio")))
        if (ti["w"], ti["h"]) not in ((1080, 1920), (1920, 1080)):
            loi.append({"giay": 0, "loai": "khung", "noi_dung": _("Khung %dx%d, cần 1080x1920 (dọc) hoặc 1920x1080 (ngang).", "Frame %dx%d, need 1080x1920 (vertical) or 1920x1080 (landscape).") % (ti["w"], ti["h"])})
        if abs(ti["fps"] - 30) > 0.5:
            loi.append({"giay": 0, "loai": "khung", "noi_dung": _("%.2f khung/giây, cần 30.", "%.2f fps, need 30.") % ti["fps"]})
    cuts = []
    if x.kb and Path(x.kb).exists():
        kb = chung.doc_json(x.kb)
        acc = 0.0
        for i, c in enumerate(kb["canh"]):          # điểm cắt cảnh: t0 nếu có, không thì cộng dồn thoi_luong
            if i > 0:
                cuts.append(c["t0"] if c.get("t0") is not None else acc)
            acc += float(c.get("thoi_luong") or 0)
    tmp = Path(tempfile.mkdtemp(prefix="hh-qa-"))
    try:
        raw = tmp / "g.raw"
        sw, sh = (192, 108) if ti["w"] > ti["h"] else (108, 192)
        with chung.buoc(_("Cắt khung nhỏ để đo (1 ffmpeg)", "Extract small frames to measure (1 ffmpeg)")):
            chung.ffmpeg(["-i", mp4, "-vf", "scale=%d:%d,format=gray" % (sw, sh), "-f", "rawvideo", "-pix_fmt", "gray", raw], han=600)
        a = np.fromfile(raw, dtype=np.uint8)
        n = len(a) // (sw * sh)
        a = a[:n * sw * sh].reshape(n, sh, sw).astype(np.float32)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    fps = ti["fps"] or 30
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))          # chênh trung bình giữa hai khung liền nhau
    med = float(np.median(d))
    dup = np.where(d < 0.02)[0]
    # đứng hình: chuỗi >= 8 khung liền giống hệt
    run, stuck = 0, []
    for i, v in enumerate(d):
        run = run + 1 if v < 0.02 else 0
        if run == 8:
            stuck.append(i / fps)
    nhay = np.abs(np.diff(a.mean(axis=(1, 2))))
    gan_cat = lambda t: any(abs(t - c) < 0.6 for c in cuts)
    spikes = [(i / fps, float(v)) for i, v in enumerate(d) if v > max(6 * med, 10) and not gan_cat(i / fps)]
    nhaps = [(i / fps, float(v)) for i, v in enumerate(nhay) if v > 14 and not gan_cat(i / fps)]
    print(_("Khung: %d | chênh khung trung vị %.2f | cặp khung giống hệt %d | đứng hình dài %d | đỉnh giật %d | nháy sáng %d",
            "Frames: %d | median frame diff %.2f | identical pairs %d | long freezes %d | jerk peaks %d | brightness flashes %d") % (n, med, len(dup), len(stuck), len(spikes), len(nhaps)))
    for t in stuck:
        loi.append({"giay": round(t, 2), "loai": "dung_hinh", "noi_dung": _("Đứng hình từ giây %.1f (>= 8 khung giống hệt).", "Frozen from %.1fs (>= 8 identical frames).") % t})
    for t, v in spikes[:8]:
        loi.append({"giay": round(t, 2), "loai": "giat", "noi_dung": _("Đột biến hình %.1f (gấp %.0f lần trung vị) không nằm ở chỗ chuyển cảnh.", "Image jump %.1f (%.0fx the median) away from a scene cut.") % (v, v / max(med, 0.01))})
    for t, v in nhaps[:8]:
        loi.append({"giay": round(t, 2), "loai": "nhay_sang", "noi_dung": _("Độ sáng đổi %.0f mức chỉ trong 1 khung (nháy).", "Brightness changed %.0f levels in one frame (flash).") % v})
    diem["giat"] = 10 if not (stuck or spikes) and len(dup) <= max(2, n * 0.002) else (7 if len(stuck) == 0 and len(spikes) <= 3 else 4)
    diem["nhay_sang"] = 10 if not nhaps else (7 if len(nhaps) <= 2 else 4)
    # âm lượng
    if ti["co_am"]:
        import render
        I, TP = render.do_ebur(mp4)
        print(_("Âm lượng: %s LUFS, đỉnh thật %s dBTP (mục tiêu -14 ±0,5 LUFS, đỉnh <= -1,0)", "Loudness: %s LUFS, true peak %s dBTP (target -14 ±0.5 LUFS, peak <= -1.0)") % (I, TP))
        ok_i = I is not None and abs(I + 14) <= 0.5
        ok_p = TP is not None and TP <= -1.0
        if not ok_i:
            loi.append({"giay": 0, "loai": "am_luong", "noi_dung": _("Âm lượng %s LUFS lệch mục tiêu -14.", "Loudness %s LUFS off the -14 target.") % I})
        if not ok_p:
            loi.append({"giay": 0, "loai": "am_luong", "noi_dung": _("Đỉnh thật %s dBTP quá cao (cần <= -1,0).", "True peak %s dBTP too high (need <= -1.0).") % TP})
        diem["am_luong"] = 10 if (ok_i and ok_p) else 5
    # vùng an toàn chữ
    sd = mp4.with_suffix(".so-do.json")
    if not sd.exists() and x.kb and (Path(x.kb).parent / "stats.json").exists():
        sd = Path(x.kb).parent / "stats.json"        # render.py luôn ghi tam/stats.json: dùng khi không có --so-do
    if sd.exists():
        j = chung.doc_json(sd)
        bad = j.get("chu_ngoai_vung_an_toan")
        if bad is not None:
            diem["vung_an_toan_chu"] = 10 if not bad else 4
            for b in bad[:8]:
                loi.append({"giay": None, "loai": "vung_an_toan", "noi_dung": _("Cảnh %d cụm %d: chữ ra ngoài vùng an toàn %s", "Scene %d phrase %d: text outside the safe area %s") % (b["canh"], b["cum"], json.dumps(b))})
            print(_("Vùng an toàn chữ: %s", "Text safe area: %s") % (_("đạt", "OK") if not bad else _("%d cụm lọt ra", "%d phrase(s) outside") % len(bad)))
        s3 = j.get("soat_3d")
        if s3 is not None:           # soát riêng của video 3D (render.py ghi vào so-do.json): nhân vật cắt mép, phụ đề đè nhân vật, cháy sáng, khung trống, mặt không hướng máy
            l3 = s3.get("loi") or []
            cat = [e for e in l3 if e.get("loai") == "nhan_vat_cat_mep"]
            de = [e for e in l3 if e.get("loai") == "phu_de_de_nhan_vat"]
            khac = [e for e in l3 if e.get("loai") not in ("nhan_vat_cat_mep", "phu_de_de_nhan_vat")]
            diem["nhan_vat_trong_khung"] = 10 if not cat else (7 if len(cat) <= 2 else 4)
            diem["phu_de_khong_de_nhan_vat"] = 10 if not de else (7 if len(de) <= 2 else 4)
            diem["soat_3d_khac"] = 10 if not khac else 5
            loi.extend(l3)
            print(_("Soát 3D: %d mốc nhân vật cắt mép, %d mốc phụ đề đè nhân vật, %d lỗi khác.", "3D check: %d samples with a character cut at the edge, %d samples with a subtitle over the character, %d other issue(s).") % (len(cat), len(de), len(khac)))
            for e in l3[:8]:
                print("  - %ss %s: %s" % (e.get("giay"), e.get("loai"), e.get("noi_dung")))
    ra = Path(x.ra) if x.ra else mp4.with_suffix(".soat.json")
    chung.ghi_json(ra, {"tep": mp4.name, "thong_tin": ti, "diem_do_duoc": diem, "loi": loi,
                        "so_do": {"khung": n, "chenh_trung_vi": round(med, 3), "cap_giong_het": len(dup)},
                        "ban_tu_cham": _("Các mục sau do bạn (AI) tự xem lưới ảnh rồi chấm 0-10: đẹp, chuyển động mượt và đa dạng, chữ đọc được trên điện thoại, nhân vật đồng nhất. Dưới 8 thì sửa.",
                                         "These are for you (the AI) to score 0-10 from the contact sheet: looks, smooth and varied motion, text legible on a phone, character consistency. Below 8: fix.")})
    print(_("Điểm đo được: ", "Measured scores: ") + ", ".join("%s=%s" % kv for kv in diem.items()) + " | " + (_("%d lỗi, xem %s", "%d issue(s), see %s") % (len(loi), ra)))
    return 0


if __name__ == "__main__":
    chung.run(main)
