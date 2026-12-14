# -*- coding: utf-8 -*-
"""Dựng video thẻ chữ 8–25 giây: B-roll chạy + thẻ chữ vàng + nhạc. Mọi tính toán nằm ở đây; mô hình chỉ điền ke-hoach.

    python dung.py ke-hoach/<tên>.json [--du-an D] [--chi-kiem]

--chi-kiem: chỉ kiểm kế hoạch, in lỗi để sửa, không dựng.
Ra: xuat/<ten>.mp4 (1080x1920, 30 fps, -14 LUFS) và xuat/<ten>.dung.json (hộp chữ, mốc cảnh, số đo).
"""
import argparse
import re
import statistics
import sys
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, doc_json, ffmpeg

TU_KHOA_DEM = ["đêm", "khuya"]
TU_KHOA_SANG = ["bình minh", "hoàng hôn", "nắng"]


def goi_y_tu(f, ts, pt, tu, giay, chu, cx, toi_da=10):
    """Thử vài giây bắt đầu khác trong cùng clip (nằm trong đoạn dùng được) xem chữ có đặt được không; trả chuỗi gợi ý hoặc ''."""
    ra = []
    t = 0.0
    dai = pt["thoi_luong"]
    thu = 0
    while t + giay <= dai + 0.01 and len(ra) < 3 and thu < toi_da:
        if abs(t - tu) >= 0.5 and chung.doan_dung_duoc(pt, t, t + giay):
            thu += 1
            if chung.dat_chu_tranh_nguoi(chu, chung.nguoi_trong_cat(f, t, giay, cx=cx)):
                ra.append("tu=%.1f" % t)
        t += 1.0
    return ", ".join(ra)


def kiem(kh, du_an):
    ds = []
    if kh.get("loai") != "the-chu":
        ds.append('loai phải là "the-chu" (đang là %r).' % kh.get("loai"))
    chung.kiem_ten_va_nhac(kh, du_an, ds)
    so_cp = kh.get("so_cho_phep", [])
    if not isinstance(so_cp, list) or any(not isinstance(x, str) for x in so_cp):
        ds.append('so_cho_phep phải là danh sách chuỗi, ví dụ ["5", "10,5"]: chỉ ghi số mà người dùng đã đưa (để [] nếu không có số nào).')
        so_cp = []
    so_cp = {x.replace(",", ".") for x in so_cp}
    the = kh.get("the")
    if not isinstance(the, list):
        ds.append("Thiếu mảng the (danh sách thẻ chữ).")
        return ds
    if not 4 <= len(the) <= 10:
        ds.append("Số thẻ phải từ 4 đến 10 (khuyên 5–9); đang có %d." % len(the))
    tong = 0.0
    dung = {}
    khoang = []
    prev = None
    pt_cache = {}
    for i, t in enumerate(the, 1):
        ma = "the %d" % i
        if not isinstance(t, dict):
            ds.append("%s phải là đối tượng {chu, giay, clip, tu}." % ma)
            continue
        chu, giay, clip, tu = t.get("chu"), t.get("giay"), t.get("clip"), t.get("tu")
        if not isinstance(chu, str) or not chu.strip():
            ds.append("%s: thiếu chu." % ma)
        else:
            if len(chu) > 60:
                ds.append("%s: chu dài %d ký tự (tối đa 60). Rút còn ≤ 30 ký tự." % (ma, len(chu)))
            ok, co, _ = chung.vua_chu(chu)
            if not ok and len(chu) <= 60:
                ds.append("%s: chữ \"%s\" quá dài, không vừa 2 dòng với cỡ chữ đọc được. Rút còn ≤ 30 ký tự." % (ma, chu))
            if chung.co_tu_cam(chu):
                ds.append("%s: chữ nhắc tên thiết bị quay (%s). Bỏ từ đó." % (ma, ", ".join(chung.co_tu_cam(chu))))
            for so in re.findall(r"\d+(?:[.,]\d+)?", chu):
                if so.replace(",", ".") not in so_cp:
                    ds.append("%s: số \"%s\" trong chữ chưa có trong so_cho_phep. Chỉ in số người dùng đã đưa; nếu họ đưa số đó, thêm vào so_cho_phep; nếu không, bỏ số khỏi chữ." % (ma, so))
        if not isinstance(giay, (int, float)) or isinstance(giay, bool):
            ds.append("%s: giay phải là số." % ma)
            continue
        gioi_han = (2.0, 5.0) if i in (1, len(the)) else (2.0, 3.2)
        if not gioi_han[0] <= giay <= gioi_han[1]:
            ds.append("%s: giay=%s ngoài khoảng %s–%s (%s)." % (ma, giay, gioi_han[0], gioi_han[1], "thẻ đầu/cuối" if i in (1, len(the)) else "thẻ giữa"))
        tong += giay
        if not isinstance(clip, str) or not isinstance(tu, (int, float)) or isinstance(tu, bool) or tu < 0:
            ds.append("%s: cần clip (tên chuẩn trong so-source.csv) và tu (giây bắt đầu ≥ 0)." % ma)
            continue
        try:
            chung.tim_clip(du_an, clip)
            pt = pt_cache.get(clip) or pt_cache.setdefault(clip, chung.doc_phan_tich(du_an, clip))
        except Loi as e:
            ds.append("%s: %s" % (ma, e))
            continue
        if tu + giay > pt["thoi_luong"] + 0.05:
            ds.append("%s: tu+giay=%.1f vượt độ dài clip %s (%.1fs)." % (ma, tu + giay, clip, pt["thoi_luong"]))
            continue
        if not chung.doan_dung_duoc(pt, tu, tu + giay):
            bad = [d for d in pt["doan"] if d["den"] > tu and d["tu"] < tu + giay and not d["dung_duoc"]]
            ds.append("%s: %s giây %.1f–%.1f nằm ngoài đoạn dùng được%s. Chọn đoạn khác trong ban-text-source.md." % (
                ma, clip, tu, tu + giay, (" (đoạn bị loại: %s)" % "; ".join("%.0f–%.0fs vì %s" % (d["tu"], d["den"], ",".join(d["ly_do_loai"])) for d in bad)) if bad else ""))
            continue
        if any(d.get("cu_chi_tay") and d["den"] > tu + 0.2 and d["tu"] < tu + giay - 0.2 for d in pt["doan"]):
            ds.append("%s: %s giây %.1f–%.1f có giơ/vẫy tay (phan-tich ghi cu_chi_tay). Chọn đoạn khác." % (ma, clip, tu, tu + giay))
        d0 = chung.doan_chua(pt, tu + 0.01)
        if i in (1, len(the)) and d0 and d0["chuyen_dong"] == "dung-im":
            ds.append("%s: thẻ %s không được dùng cảnh đứng im (%s %.0f–%.0fs)." % (ma, "đầu" if i == 1 else "cuối", clip, d0["tu"], d0["den"]))
        if isinstance(chu, str) and d0:
            lc = chu.lower()
            if any(k in lc for k in TU_KHOA_DEM) and d0["do_sang"] == "sang":
                ds.append("%s: chữ nói về đêm nhưng cảnh %s %.0fs ghi do_sang=sang. Chọn cảnh tối hơn." % (ma, clip, tu))
            if any(k in lc for k in TU_KHOA_SANG) and d0["do_sang"] == "toi":
                ds.append("%s: chữ nói về nắng/bình minh/hoàng hôn nhưng cảnh %s %.0fs quá tối." % (ma, clip, tu))
        if prev == clip:
            ds.append("%s: dùng cùng clip %s với thẻ liền trước. Đổi clip khác." % (ma, clip))
        prev = clip
        dung[clip] = dung.get(clip, 0) + 1
        if dung[clip] > 2:
            ds.append("%s: clip %s đã dùng quá 2 lần trong video." % (ma, clip))
        for (c2, a, b) in khoang:
            if c2 == clip and tu < b - 0.01 and tu + giay > a + 0.01:
                ds.append("%s: trùng đoạn giây %.1f–%.1f của clip %s với một thẻ khác. Lấy đoạn khác." % (ma, a, b, clip))
        khoang.append((clip, tu, tu + giay))
        ch = t.get("chu_cao")
        if ch is not None and (not isinstance(ch, (int, float)) or isinstance(ch, bool) or not chung.CHU_DINH_MIN <= ch <= 0.62):
            ds.append("%s: chu_cao (tuỳ chọn) phải trong %.2f–0.62; bỏ trường này để máy tự đặt tránh người." % (ma, chung.CHU_DINH_MIN))
            ch = None
        # chữ phải né người: dò người trên đúng khung cắt sẽ lên video, cấm CẢ HỘP NGƯỜI (nới lên trên 15% chiều cao người, hai bên 4%), đỉnh chữ ≥ 0,10
        if isinstance(chu, str) and chu.strip() and chung.vua_chu(chu)[0] and not chung.co_tu_cam(chu):
            try:
                f = chung.tim_clip(du_an, clip)
                ts = chung.thong_so(f)
                cx = t.get("cx", 0.56 if 0.9 < ts["w"] / ts["h"] < 1.1 else 0.5)
                mau = chung.nguoi_trong_cat(f, tu, giay, cx=cx)
                try:
                    tt = chung.tu_the_trong_cat(chung.ban_xem_nhe(du_an, clip), tu, giay, cx=cx)
                    pl = chung.phan_loai_canh_tu_the(tt) if tt else None
                except Exception as e:
                    pl = None
                    print("CẢNH BÁO: không dò được tư thế ở %s (%s)." % (ma, e))
                if pl and pl["mat_cat"] >= 2:
                    ds.append("%s: MẶT BỊ KHUNG CẮT NGANG ở %d/%d mốc trong %s giây %.1f–%.1f (thấy cằm/miệng mà mất mắt hoặc trán). Chọn đoạn khác hoặc clip khác." % (ma, pl["mat_cat"], pl["so_mau"], clip, tu, tu + giay))
                if pl and (pl["ao_tb"] >= 0.30 or pl["ao_max"] >= chung.AO_TI_LE_MAX):
                    ds.append("%s: VẠT ÁO CHIẾM %.0f%% khung (cao nhất %.0f%%) trong %s giây %.1f–%.1f (quay chúi xuống thân áo). Chọn cảnh người gọn trong khung." % (ma, pl["ao_tb"] * 100, pl["ao_max"] * 100, clip, tu, tu + giay))
                vt = chung.dat_chu_tranh_nguoi(chu, mau)
                if ch is not None:
                    loi_ch = chung.kiem_chu_cao(chu, ch, mau)
                    if loi_ch:
                        ds.append("%s: %s" % (ma, loi_ch))
                    vt = {"chu_cao": ch, "co": None}
                if vt is None:
                    goi_y = goi_y_tu(f, ts, pt, tu, giay, chu, cx)
                    ds.append("%s: KHÔNG ĐẶT ĐƯỢC chữ \"%s\" mà không chạm người trong %s giây %.1f–%.1f (người nằm giữa khung, nới lên trên 15%% chiều cao người thì không còn chỗ giữa y=0,10 và y=0,635). "
                              "Đổi sang đoạn người nhỏ/xa (goc_may tren-cao hoặc canh-rong trong ban-text-source.md), cảnh không có người, hoặc đổi tu/clip.%s" % (
                                  ma, chu, clip, tu, tu + giay, (" Gợi ý đã thử: %s." % goi_y) if goi_y else ""))
                else:
                    kh.setdefault("_vi_tri", {})[i] = vt
            except Loi as e:
                ds.append("%s: %s" % (ma, e))
    if not 8.0 <= tong <= 25.0:
        ds.append("Tổng độ dài các thẻ là %.1f giây, phải trong 8–25 giây." % tong)
    return ds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ke_hoach")
    ap.add_argument("--du-an")
    ap.add_argument("--chi-kiem", action="store_true")
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    kh = doc_json(a.ke_hoach)
    ds = kiem(kh, du_an)
    chung.bao_loi_ke_hoach(ds, a.ke_hoach)
    the = kh["the"]
    print("Kế hoạch ĐÚNG: %d thẻ, tổng %.1fs." % (len(the), sum(t["giay"] for t in the)))
    if a.chi_kiem:
        return
    chung.kiem_soat_chu(kh, a.ke_hoach)
    ten = kh["ten"]
    tam = du_an / "tam" / ten
    tam.mkdir(parents=True, exist_ok=True)
    canh, pngs, hop, moc = [], [], [], []
    t0 = 0.0
    for i, t in enumerate(the, 1):
        f = chung.tim_clip(du_an, t["clip"])
        ts = chung.thong_so(f)
        cx = t.get("cx", 0.56 if 0.9 < ts["w"] / ts["h"] < 1.1 else 0.5)
        ra = tam / ("canh-%02d.mp4" % i)
        n = max(1, round(t["giay"] * chung.FPS))
        dai = n / chung.FPS
        chung.render_canh(f, ra, t["tu"], dai, chung.vf_khung(ts["w"], ts["h"], cx=cx))
        y_mat = nguoi = None
        vt = kh["_vi_tri"][i]                      # đã dò và kiểm ở bước kiểm kế hoạch (né người, đỉnh chữ ≥ 0,10)
        chu_cao = vt["chu_cao"]
        png = tam / ("chu-%02d.png" % i)
        b = chung.ve_the_chu(t["chu"], png, chu_cao, co_max=vt.get("co"))
        pngs.append((png, t0, t0 + dai))
        canh.append(ra)
        moc.append({"the": i, "chu": chung.chu_hien_thi(t["chu"]), "bat_dau": round(t0, 3), "ket_thuc": round(t0 + dai, 3), "clip": t["clip"], "tu": t["tu"],
                    "y_mat": None if y_mat is None else round(y_mat, 3), "dinh_nguoi": None if nguoi is None else round(nguoi, 3), "hop_chu": b})
        print("  thẻ %d: %s %.1f–%.1fs, chữ cỡ %d, %d dòng, đỉnh chữ %.2f%s" % (i, t["clip"], t["tu"], t["tu"] + dai, b["co"], b["dong"], b["chu_cao"],
                                                                         ("" if y_mat is None else " (mặt ở y=%.2f)" % y_mat) + ("" if nguoi is None else " (đỉnh người y=%.2f)" % nguoi)))
        t0 += dai
    tong = t0
    hinh = tam / "hinh.mp4"
    chung.noi_canh(canh, hinh, tam)
    # âm thanh: nhạc −17 LUFS, SFX tạo bằng numpy, trộn rồi chuẩn −14 LUFS hai lượt
    nhac = tam / "nhac.wav"
    chung.nhac_wav(du_an, kh["nhac"], tong, nhac, am_db=kh["nhac"].get("am_db", 0.0), I=-17.0)
    mix = tam / "mix.wav"
    if kh.get("sfx", True):
        sfx = chung.tao_sfx(tam)
        vao = ["-i", str(nhac), "-i", sfx["whoosh"]]
        cf = ["[1:a]aformat=channel_layouts=stereo,adelay=0|0[w0]"]
        nhan = ["[0:a]", "[w0]"]
        k = 2
        for i in range(1, len(the)):
            ms = int(moc[i]["bat_dau"] * 1000) if i < len(the) - 1 else int(moc[i]["bat_dau"] * 1000)
            vao += ["-i", sfx["ting"]]
            cf.append("[%d:a]aformat=channel_layouts=stereo,adelay=%d|%d[s%d]" % (k, ms, ms, k))
            nhan.append("[s%d]" % k)
            k += 1
        ms = int(moc[-1]["bat_dau"] * 1000) + 150
        vao += ["-i", sfx["nhan"]]
        cf.append("[%d:a]aformat=channel_layouts=stereo,adelay=%d|%d[s%d]" % (k, ms, ms, k))
        nhan.append("[s%d]" % k)
        k += 1
        cf.append("%samix=inputs=%d:normalize=0:duration=first,alimiter=limit=0.95[m]" % ("".join(nhan), k))
        chung.ffmpeg(vao + ["-filter_complex", ";".join(cf), "-map", "[m]", "-t", "%.3f" % tong, "-ar", "48000", "-ac", "2", str(mix)], han=600)
    else:
        mix = nhac
    cuoi = tam / "cuoi.wav"
    d1 = chung.loudnorm_cuoi(mix, cuoi, I=-14.0, TP=-2.0)
    ra = du_an / "xuat" / (ten + ".mp4")
    chung.ma_hoa_cuoi(hinh, pngs, cuoi, ra, tong, crf=18)
    do = chung.do_thanh_pham(ra)
    chung.ghi_dung_json(du_an, ten, {"loai": "the-chu", "ten": ten, "thoi_luong": round(tong, 3), "the": moc, "nhac": kh["nhac"],
                                    "an_toan": {"x": [60, 920], "y_toi_da_chu_chinh": int(0.635 * chung.H)}, "do": do,
                                    "ke_hoach": a.ke_hoach})
    print("XONG: %s" % ra)
    print("Đo: %dx%d, %.2f fps, %.1fs, I=%.1f LUFS, TP=%.1f dBFS" % (do["rong"], do["cao"], do["fps"], do["dai"], do["I_LUFS"], do["TP_dBFS"]))
    print("BƯỚC TIẾP: skill video-quality-check (python do.py %s)" % ra)
    import shutil
    shutil.rmtree(tam, ignore_errors=True)


if __name__ == "__main__":
    chung.bat_loi(main)
