# -*- coding: utf-8 -*-
"""cham.py - bảng CHẤM một phong cách (hoặc một video): ghép lưới 12 khung, đo vài số, in bảng tiêu chí để AI tự xem rồi chấm /10. / Style SCORING sheet.

  python cham.py xuat/canh-chuan-toon.mp4 --phong-cach toon           # lưới 12 khung + số đo + mẫu bảng chấm (ghi .cham.json)
  python cham.py --ghi toon 7.5 "lý do ngắn" --tep data/diem-phong-cach.json   # ghi điểm AI đã chấm vào bảng trạng thái của skill
Luật của skill: phong cách chấm DƯỚI 6/10 thì sửa tối đa 2 vòng; vẫn dưới 6 thì ghi "chưa đạt, không khoe" và KHÔNG đưa vào hướng dẫn. / Below 6/10: fix at most 2 rounds, then mark "not good enough, do not showcase".
Máy chỉ đo phần đo được; ĐẸP / ĐÚNG CHẤT LIỆU do bạn (AI) nhìn lưới ảnh rồi chấm. / The tool measures what can be measured; looks are for YOU (the AI) to judge from the sheet.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import chung
from chung import _, Loi

TIEU_CHI = [
    ("nhan_vat_doc_duoc", "Nhân vật đọc được ở khung nhỏ (tay chân, mặt, hướng nhìn)", "Character readable at thumbnail size (limbs, face, facing)"),
    ("chat_lieu_dung_phong_cach", "Chất liệu đúng phong cách (nhìn ra ngay đây là low-poly / toon / đất sét / giấy cắt / tay vẽ)", "Material matches the style (instantly recognisable)"),
    ("anh_sang_va_bong", "Ánh sáng và bóng: có chiều sâu, không cháy trắng, không tối bệt", "Light and shadow: depth, no blown-out white, no crushed black"),
    ("camera", "Camera: đặt nhân vật đúng vùng 60-80% chiều cao khung, chuyển động mượt", "Camera: character placed at 60-80% of frame height, smooth motion"),
    ("chu", "Chữ: phụ đề/tiêu đề đọc được, không đè mặt nhân vật", "Text: legible, not covering the face"),
    ("giat_nhay", "Giật / nháy: không đứng hình, không nháy sáng", "Judder / flicker: none"),
]


def do_so(mp4):
    import qa
    from PIL import Image
    ti = qa.thong_tin(mp4)
    tmp = Path(__import__("tempfile").mkdtemp(prefix="v3d-cham-"))
    try:
        raw = tmp / "g.raw"
        sw, sh = (192, 108) if ti["w"] > ti["h"] else (108, 192)
        chung.ffmpeg(["-i", mp4, "-vf", "scale=%d:%d,format=rgb24" % (sw, sh), "-f", "rawvideo", "-pix_fmt", "rgb24", raw], han=300)
        a = np.fromfile(raw, dtype=np.uint8)
        n = len(a) // (sw * sh * 3)
        a = a[:n * sw * sh * 3].reshape(n, sh, sw, 3).astype(np.float32)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    g = a.mean(axis=3)
    d = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))
    mx, mn = a.max(axis=3), a.min(axis=3)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean()
    r = {"khung": int(n), "giay": round(ti["giay"], 2), "kich_thuoc": "%dx%d" % (ti["w"], ti["h"]), "fps": ti["fps"],
         "chay_trang_pct": round(float((mn >= 250).mean() * 100), 3), "den_bet_pct": round(float((mx <= 6).mean() * 100), 3),
         "do_bao_hoa_tb": round(float(sat), 3), "do_sang_tb": round(float(g.mean()), 1), "chenh_khung_trung_vi": round(float(np.median(d)), 3), "chenh_khung_max": round(float(d.max()), 3),
         "cap_khung_giong_het": int((d < 0.02).sum())}
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4", nargs="?")
    ap.add_argument("--phong-cach", "--style", dest="pc", default="")
    ap.add_argument("--ra", "--out", dest="ra", default="")
    ap.add_argument("--ghi", "--record", dest="ghi", nargs=3, metavar=("PHONG_CACH", "DIEM", "LY_DO"))
    ap.add_argument("--tep", "--file", dest="tep", default="")
    x = ap.parse_args()
    if x.ghi:
        pc, diem, ly = x.ghi[0], float(x.ghi[1].replace(",", ".")), x.ghi[2]
        f = Path(x.tep or (chung.SKILL / "data" / "diem-phong-cach.json"))
        j = chung.doc_json(f) if f.exists() else {}
        dat = diem >= 6.0
        j[pc] = {"diem": diem, "dat": dat, "ly_do": ly,
                 "trang_thai_vi": ("ĐẠT %.1f/10: %s" % (diem, ly)) if dat else ("CHƯA ĐẠT %.1f/10, KHÔNG khoe: %s" % (diem, ly)),
                 "trang_thai_en": ("PASS %.1f/10: %s" % (diem, ly)) if dat else ("NOT GOOD ENOUGH %.1f/10, do not showcase: %s" % (diem, ly))}
        chung.ghi_json(f, j)
        print(j[pc]["trang_thai_vi" if chung.LANG == "vi" else "trang_thai_en"])
        return 0
    if not x.mp4:
        ap.error(_("thiếu tệp MP4", "missing MP4 file"))
    mp4 = Path(x.mp4)
    if not mp4.exists():
        raise Loi(_("Không có tệp %s", "No file %s") % mp4)
    ra = Path(x.ra) if x.ra else mp4.with_name(mp4.stem + "-luoi12.png")
    with chung.buoc(_("Lưới 12 khung", "12-frame sheet")):
        import qa
        ti = qa.thong_tin(mp4)
        moi = max(0.25, round(ti["giay"] / 12.0, 2))
        r = subprocess.run([sys.executable, str(chung.GOC / "sheet.py"), str(mp4), "--ra", str(ra), "--moi", str(moi), "--cot", "6" if ti["w"] < ti["h"] else "4"], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise Loi(_("Không ghép được lưới: ", "Could not build the sheet: ") + (r.stderr or r.stdout)[-300:])
        print("  " + _("Lưới ảnh: ", "Sheet: ") + str(ra) + _(" (hãy MỞ rồi nhìn từng khung)", " (OPEN it and look at every frame)"))
    with chung.buoc(_("Số đo", "Measurements")):
        so = do_so(mp4)
        print("  " + json.dumps(so, ensure_ascii=False))
    print()
    print(_("BẢNG CHẤM (bạn tự nhìn lưới ảnh rồi chấm 0-10 từng tiêu chí, cho điểm TỔNG bằng cảm quan; ghi lý do một câu):", "SCORING TABLE (look at the sheet yourself and give 0-10 for each item, then an overall score; one sentence of reasons):"))
    for k, vi, en in TIEU_CHI:
        print("  - %-26s %s" % (k, _(vi, en)))
    print(_("LUẬT: dưới 6/10 -> sửa tối đa 2 vòng; vẫn dưới 6 -> ghi 'chưa đạt, không khoe'. Ghi điểm: cham.py --ghi <phong_cach> <điểm> \"<lý do>\"", "RULE: below 6/10 -> fix at most 2 rounds; still below 6 -> mark 'not good enough, do not showcase'. Record: cham.py --ghi <style> <score> \"<reason>\""))
    ghi = {"phong_cach": x.pc or None, "tep": str(mp4), "luoi": str(ra), "do_duoc": so, "ai_cham": {k: None for k, _v, _e in TIEU_CHI}, "ai_diem_tong": None, "ai_ly_do": ""}
    out = mp4.with_suffix(".cham.json")
    chung.ghi_json(out, ghi)
    print(_("Đã ghi mẫu: ", "Template written: ") + str(out))
    return 0


if __name__ == "__main__":
    chung.run(main)
