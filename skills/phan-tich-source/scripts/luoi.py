# -*- coding: utf-8 -*-
"""Cắt 1 khung/giây thành lưới ảnh nhỏ có nhãn giây để MÔ HÌNH TỰ XEM, và đo sẵn độ sáng/độ nét/mặt người mỗi giây.

    python luoi.py <tên-clip> [<tên-clip> ...] [--du-an D] [--tat-ca]

Ra: phan-tich/luoi/<tên>/luoi-01.jpg ...  (mỗi ảnh ghi rõ giây đầu–giây cuối trong muc-luc.json)
    phan-tich/<tên>.do.json  (mỗi giây: sang, net, so_mat) — dùng để gop.py đối chiếu lời mô tả của mô hình.
Một ffmpeg mỗi clip, ghi khung ra file tạm, rồi Pillow ghép lưới (không nối ống).
"""
import sys
sys.dont_write_bytecode = True
import argparse
import shutil
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, ffmpeg


def kich_o(w, h):
    """(số cột, số hàng, rộng ô, cao ô) giữ ảnh lưới rộng ≤ 1500 px."""
    ti = w / h
    if ti < 0.8:
        cot, hang = 6, 3
    elif ti < 1.3:
        cot, hang = 5, 4
    else:
        cot, hang = 4, 4
    rong = 1500 // cot
    cao = int(rong / ti)
    return cot, hang, rong, cao


def lam_clip(ten, du_an):
    chung.can_thu_vien("PIL", "numpy", "cv2")
    from PIL import Image, ImageDraw, ImageFont
    import cv2
    import numpy as np
    f = chung.ban_xem_nhe(du_an, ten)       # bản xem nhẹ 540p nếu có: KHÔNG bao giờ giải mã clip gốc 4K để làm lưới (nhanh hơn nhiều lần)
    ts = chung.thong_so(f)
    tam = du_an / "tam" / ("luoi-" + ten)
    if tam.exists():
        shutil.rmtree(tam)
    tam.mkdir(parents=True)
    ra_dir = du_an / "phan-tich" / "luoi" / ten
    if ra_dir.exists():
        shutil.rmtree(ra_dir)
    ra_dir.mkdir(parents=True)
    dai_canh = 640
    vf = "fps=1:round=up,scale='if(gt(iw,ih),%d,-2)':'if(gt(iw,ih),-2,%d)':flags=bicubic" % (dai_canh, dai_canh)
    ffmpeg(["-i", str(f), "-an", "-vf", vf, "-q:v", "3", str(tam / "f%04d.jpg")], han=1800)
    anh = sorted(tam.glob("f*.jpg"))
    if not anh:
        raise Loi("Không tách được khung nào từ %s" % f)
    cot, hang, rong, cao = kich_o(ts["w"], ts["h"])
    font = ImageFont.truetype(chung.tim_font("Bold"), max(16, rong // 9))
    mau = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    do = []
    muc_luc = []
    moi_anh = cot * hang
    for k in range(0, len(anh), moi_anh):
        nhom = anh[k:k + moi_anh]
        so_hang = -(-len(nhom) // cot)            # chỉ vẽ số hàng thật sự có khung (clip ngắn không thừa ảnh trống)
        tam_anh = Image.new("RGB", (min(cot, len(nhom)) * rong, so_hang * cao), (20, 20, 20))
        for j, p in enumerate(nhom):
            t = k + j
            im = Image.open(p).convert("RGB")
            g = np.asarray(im.convert("L"), dtype="float32")
            net = float(cv2.Laplacian(g, cv2.CV_32F).var())
            gm = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2GRAY)
            hh, ww = gm.shape
            mat = mau.detectMultiScale(gm, scaleFactor=1.1, minNeighbors=6, minSize=(int(0.05 * ww), int(0.05 * hh)))
            do.append({"t": t, "sang": round(float(g.mean()), 1), "net": round(net, 1), "so_mat": int(len(mat))})
            o = im.resize((rong, cao))
            d = ImageDraw.Draw(o)
            nhan = "%ds" % t
            d.rectangle([0, 0, font.getlength(nhan) + 12, font.size + 8], fill=(0, 0, 0))
            d.text((6, 3), nhan, font=font, fill=(255, 225, 77))
            tam_anh.paste(o, ((j % cot) * rong, (j // cot) * cao))
        ten_anh = "luoi-%02d.jpg" % (k // moi_anh + 1)
        tam_anh.save(ra_dir / ten_anh, quality=88)
        muc_luc.append({"anh": ten_anh, "giay_dau": k, "giay_cuoi": k + len(nhom) - 1, "cot": cot, "hang": hang,
                        "cach_doc": "ô đọc từ trái sang phải, từ trên xuống; nhãn vàng ở góc ô là giây (mỗi ô cách nhau 1 giây)"})
    chung.ghi_json(ra_dir / "muc-luc.json", {"clip": ten, "thoi_luong": ts["dai"], "so_anh": len(muc_luc), "anh": muc_luc})
    chung.ghi_json(du_an / "phan-tich" / (ten + ".do.json"), {"clip": ten, "thoi_luong": ts["dai"], "so_anh_luoi": len(muc_luc), "giay": do})
    shutil.rmtree(tam, ignore_errors=True)
    print("  %s: %d khung -> %d ảnh lưới trong %s" % (ten, len(anh), len(muc_luc), ra_dir))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="*")
    ap.add_argument("--du-an")
    ap.add_argument("--tat-ca", action="store_true")
    ap.add_argument("--toi-da", type=int, default=4, help="chỉ làm tối đa N clip mỗi lượt (mặc định 4); phần còn lại chạy lệnh lần sau")
    ap.add_argument("--lam-lai", action="store_true", help="làm lại cả clip đã có lưới")
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    ds = list(a.clips)
    if a.tat_ca:
        import quet_so
        ds = [r["ten"] for r in quet_so.doc(du_an)]
    if not ds:
        raise Loi("Không có clip nào. Đưa tên clip hoặc --tat-ca.")
    xong, lam, hong = [], 0, []
    lam_ds = []
    for ten in ds:
        da = (du_an / "phan-tich" / "luoi" / ten / "muc-luc.json").exists() and (du_an / "phan-tich" / (ten + ".do.json")).exists()
        if da and not a.lam_lai:
            xong.append(ten)
            continue
        if lam >= a.toi_da:
            continue
        try:
            lam_clip(ten, du_an)
            lam_ds.append(ten)
        except Exception as e:                       # một clip lỗi không làm dừng các clip khác
            print("  LỖI %s: %s" % (ten, e))
            hong.append(ten)
        lam += 1
    con = [t for t in ds if t not in xong and t not in lam_ds and t not in hong]
    if xong:
        print("Bỏ qua %d clip đã có lưới: %s" % (len(xong), ", ".join(xong)))
    if con:
        print("CÒN %d CLIP CHƯA LÀM LƯỚI (chạy lại đúng lệnh này sau khi xem xong lô này): %s" % (len(con), ", ".join(con)))
    if hong:
        print("CÓ %d CLIP LỖI: %s. Các clip khác đã xong." % (len(hong), ", ".join(hong)))
    xem = lam_ds[:1] or xong[:1]
    print("XONG. BƯỚC TIẾP: MỞ TỪNG ẢNH %s bằng công cụ xem ảnh (đọc muc-luc.json cùng thư mục), rồi viết %s theo vi-du/phan-tich-mau.json" % (
        (du_an / "phan-tich" / "luoi" / xem[0] / "luoi-NN.jpg") if xem else "phan-tich/luoi/<tên>/luoi-NN.jpg",
        (du_an / "phan-tich" / (xem[0] + ".json")) if xem else "phan-tich/<tên>.json"))
    if xem:
        print("Khi viết xong, kiểm: %s" % chung.lenh("gop.py", "kiem", xem[0], "--du-an", du_an))
    if hong:
        raise SystemExit(1)


if __name__ == "__main__":
    chung.bat_loi(main)
