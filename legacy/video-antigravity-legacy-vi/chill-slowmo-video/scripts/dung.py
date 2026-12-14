# -*- coding: utf-8 -*-
"""Dựng video chill: cảnh đẹp/cận chân, tua chậm 0,25–0,5x (0,1x chỉ khi nguồn ≥ 100 fps), nhạc nền khớp độ dài, fade.

    python dung.py ke-hoach/<tên>.json [--du-an D] [--chi-kiem]

Mô hình chỉ chọn cảnh, đoạn giây, tốc độ, chữ ngắn. Script tự tính độ dài, nội suy, đo độ nét chân và cảnh báo nhoè.
Ra: xuat/<ten>.mp4 và xuat/<ten>.dung.json (có ty_le_net_chan từng cảnh chậm).
"""
import argparse
import shutil
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, doc_json, ffmpeg

NOI_SUY = {
    "mci": "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
    "blend": "minterpolate=fps=30:mi_mode=blend",
    "khong": "",           # lặp khung (không nội suy): giật nếu số khung thật/giây thấp
}


# ---- chốt cứng của loại chill (Mốc 3B): kế hoạch vi phạm thì --chi-kiem từ chối, lệnh dựng thật cũng từ chối
CANH_MIN, CANH_MAX = 2.5, 4.0       # độ dài mỗi cảnh trên màn (giây)
TOC_TOI_DA = 0.5                    # mọi cảnh phải tua chậm, không để 1,0x
TI_LE_CAN_CHAN = 0.60               # cảnh cận chân chiếm ≥ 60% thời lượng
NHO_TOI_DA = 0.35                   # cảnh người nhỏ (cao < 25% khung, không phải cận chân) tối đa 35% thời lượng
AO_TB_MAX = 0.30                    # trung bình vạt áo (người không thấy đầu) chiếm khung tối đa; cao nhất một mốc: chung.AO_TI_LE_MAX
TI_LE_KHUNG_CAO = 0.30              # nếu bộ source có clip ≥ 60 fps dùng được thì ≥ 30% thời lượng lấy từ clip ≥ 60 fps
FPS_CAO = 59.0


def _giao(pj, tu, den):
    """Các đoạn phân tích giao với [tu, den]: [(đoạn, số giây giao)]."""
    ra = []
    for d in pj.get("doan", []):
        g = min(den, d["den"]) - max(tu, d["tu"])
        if g > 1e-6:
            ra.append((d, g))
    return ra


def _ti_le_doan(pj, tu, den, dk):
    gs = _giao(pj, tu, den)
    tong = sum(g for _, g in gs)
    return (sum(g for d, g in gs if dk(d)) / tong) if tong > 0 else 0.0


def kiem(kh, du_an):
    ds = []
    if kh.get("loai") != "chill-tua-cham":
        ds.append('loai phải là "chill-tua-cham" (đang là %r).' % kh.get("loai"))
    chung.kiem_ten_va_nhac(kh, du_an, ds)
    cs = kh.get("canh")
    if not isinstance(cs, list) or not 4 <= len(cs) <= 10:
        ds.append("canh phải là danh sách 4–10 cảnh (đang có %s)." % (len(cs) if isinstance(cs, list) else "không phải danh sách"))
        return ds
    tong = 0.0
    khoang = []
    cache = {}
    do_dai = []
    can_chan_giay = 0.0
    nho_giay = 0.0
    khung_cao_giay = 0.0
    canh_bao = []
    for i, c in enumerate(cs, 1):
        ma = "canh %d" % i
        if not isinstance(c, dict):
            ds.append("%s phải là đối tượng {clip, tu, den, toc}." % ma)
            continue
        clip, tu, den, toc = c.get("clip"), c.get("tu"), c.get("den"), c.get("toc", 1.0)
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (tu, den, toc)) or not isinstance(clip, str):
            ds.append("%s: cần clip (tên chuẩn), tu và den (giây nguồn), toc (tốc độ 0.1–0.5), đều là số." % ma)
            continue
        if not 0.1 <= toc <= TOC_TOI_DA:
            ds.append("%s: toc=%s. MỌI cảnh phải tua chậm: toc trong 0.1–%.1f (không để 1,0x; nguồn 60 fps trở lên dùng 0.5, nguồn 120 fps dùng 0.25)." % (ma, toc, TOC_TOI_DA))
            continue
        if den <= tu or tu < 0:
            ds.append("%s: den phải lớn hơn tu và tu ≥ 0." % ma)
            continue
        try:
            f = chung.tim_clip(du_an, clip)
            pt = cache.get(clip) or cache.setdefault(clip, (chung.doc_phan_tich(du_an, clip), chung.thong_so(f), f))
        except Loi as e:
            ds.append("%s: %s" % (ma, e))
            continue
        pj, ts, f = pt
        if den > ts["dai"] + 0.05:
            ds.append("%s: den=%.1f vượt độ dài clip %s (%.1fs)." % (ma, den, clip, ts["dai"]))
            continue
        if not chung.doan_dung_duoc(pj, tu, den):
            bad = [d for d in pj["doan"] if d["den"] > tu and d["tu"] < den and not d["dung_duoc"]]
            ds.append("%s: %s giây %.1f–%.1f nằm ngoài đoạn dùng được%s." % (ma, clip, tu, den, (" (bị loại: %s)" % "; ".join("%.0f–%.0fs vì %s" % (d["tu"], d["den"], ",".join(d["ly_do_loai"])) for d in bad)) if bad else ""))
            continue
        if toc < 0.25 and ts["fps"] < 100:
            ds.append("%s: toc=%.2f (<0.25) chỉ dùng khi nguồn quay ≥ 100 fps; clip %s chỉ %.0f fps. Dùng toc 0.5." % (ma, toc, clip, ts["fps"]))
        if toc < 0.25 and (den - tu) >= 1.0:
            ds.append("%s: toc=%.2f chỉ cho đoạn nguồn dưới 1 giây (đang %.1fs). Từ nguồn 120 fps dùng toc 0.25." % (ma, toc, den - tu))
        ns = c.get("noi_suy")
        if ns is not None and ns not in NOI_SUY:
            ds.append("%s: noi_suy phải là một trong %s (hoặc bỏ để máy tự chọn)." % (ma, list(NOI_SUY)))
        if ns == "blend" and any(d.get("co_nguoi") and d["den"] > tu and d["tu"] < den for d in pj.get("doan", [])):
            ds.append("%s: noi_suy \"blend\" làm bắp chân và giày hiện hai ảnh chồng (bóng ma) khi cảnh có người chạy. Đổi sang \"mci\", hoặc chọn cảnh nguồn 60 fps trở lên rồi dùng \"khong\"." % ma)
        dai_ra = (den - tu) / toc
        if not CANH_MIN - 0.05 <= dai_ra <= CANH_MAX + 0.05:
            ds.append("%s: độ dài trên màn = (den−tu)/toc = %.1fs, phải trong %.1f–%.1f giây (chill: nhịp cắt 2,5–4 s)." % (ma, dai_ra, CANH_MIN, CANH_MAX))
        do_dai.append(dai_ra)
        tong += dai_ra
        for (c2, a, b) in khoang:
            if c2 == clip and tu < b - 0.05 and den > a + 0.05:
                ds.append("%s: trùng đoạn %s %.1f–%.1fs với cảnh trước (chỉ cho phép nối liền: tu = den của cảnh trước)." % (ma, clip, a, b))
        khoang.append((clip, tu, den))
        # cử chỉ tay (giơ/vẫy) trong đoạn nguồn: bỏ cảnh này
        cc = [d for d, g in _giao(pj, tu, den) if d.get("cu_chi_tay")]
        if cc:
            ds.append("%s: %s giây %.1f–%.1f có giơ/vẫy tay (phan-tich ghi cu_chi_tay). Chọn đoạn khác của clip hoặc clip khác." % (ma, clip, tu, den))
        # cận chân (nhãn phân tích + máy dò người) và nguồn khung cao
        la_cc = _ti_le_doan(pj, tu, den, lambda d: d.get("goc_may") == "can-chan") >= 0.8
        mau = None
        try:
            mau = chung.nguoi_trong_cat(f, tu, den - tu, cx=c.get("cx", 0.56 if 0.9 < ts["w"] / ts["h"] < 1.1 else 0.5))
        except Exception as e:
            canh_bao.append("%s: không dò được người (%s)" % (ma, e))
        # Mốc 3c: tư thế trên khung cắt: mặt bị cắt ngang, vạt áo chiếm khung, người quá nhỏ
        pl = None
        try:
            tt = chung.tu_the_trong_cat(chung.ban_xem_nhe(du_an, clip), tu, den - tu, cx=c.get("cx", 0.56 if 0.9 < ts["w"] / ts["h"] < 1.1 else 0.5))
            pl = chung.phan_loai_canh_tu_the(tt) if tt else None
        except Exception as e:
            canh_bao.append("%s: không dò được tư thế (%s)" % (ma, e))
        if pl:
            if pl["mat_cat"] >= 2:
                ds.append("%s: MẶT BỊ KHUNG CẮT NGANG ở %d/%d mốc trong %s giây %.1f–%.1f (thấy cằm/miệng mà mất mắt hoặc trán). Cận chân phải mất hẳn đầu hoặc thấy trọn đầu; chọn đoạn khác." % (ma, pl["mat_cat"], pl["so_mau"], clip, tu, den))
            elif pl["mat_cat"] == 1:
                canh_bao.append("%s: có 1 mốc mặt bị mép khung cắt ngang trong %s %.1f–%.1fs; nên đổi đoạn." % (ma, clip, tu, den))
            if pl["ao_tb"] >= AO_TB_MAX or pl["ao_max"] >= chung.AO_TI_LE_MAX:
                ds.append("%s: VẠT ÁO CHIẾM %.0f%% khung (cao nhất %.0f%%) ở %s giây %.1f–%.1f: cảnh quay chúi xuống thân áo. Giới hạn là %.0f%%. Chọn cận chân quay bên hông/bám sau, người gọn trong khung." % (
                    ma, pl["ao_tb"] * 100, pl["ao_max"] * 100, clip, tu, den, chung.AO_TI_LE_MAX * 100))
        if la_cc and mau is not None:
            ok_cc, ly = chung.la_can_chan(mau)
            if not ok_cc:
                la_cc = False
                canh_bao.append("%s: nhãn can-chan nhưng %s; không tính vào phần cận chân." % (ma, ly))
        if la_cc:
            can_chan_giay += dai_ra
        if pl and not la_cc and pl["cao_nhat"] < chung.NGUOI_NHO_CAO:
            nho_giay += dai_ra
            canh_bao.append("%s: người trong %s %.1f–%.1fs chỉ cao %.0f%% khung (< %.0f%%): không tính là cảnh người rõ cũng không phải cận chân." % (ma, clip, tu, den, pl["cao_nhat"] * 100, chung.NGUOI_NHO_CAO * 100))
        if ts["fps"] >= FPS_CAO:
            khung_cao_giay += dai_ra
        if i == 1:
            co_nguoi = _ti_le_doan(pj, tu, den, lambda d: d.get("co_nguoi") or d.get("goc_may") == "can-chan") >= 0.8
            if not co_nguoi:
                ds.append("canh 1: cảnh đầu phải có người hoặc chân (phan-tich ghi co_nguoi=false cho %s %.1f–%.1fs). Mở bằng cảnh cận chân hoặc cảnh có người rõ." % (clip, tu, den))
            elif mau is not None and not la_cc and not any(b[3] - b[1] >= chung.NGUOI_NHO_CAO for hs in mau for b in hs):
                ds.append("canh 1: máy dò không thấy người rõ (cao ≥ %.0f%% khung) trong %s %.1f–%.1fs. Cảnh đầu phải thấy người hoặc chân ngay." % (chung.NGUOI_NHO_CAO * 100, clip, tu, den))
        if not _ti_le_doan(pj, tu, den, lambda d: d.get("co_nguoi")) >= 0.5 and i != 1:
            canh_bao.append("%s: cảnh không có người (%s %.1f–%.1fs). Chill ưu tiên cận chân và cảnh có người rõ." % (ma, clip, tu, den))
        chu = c.get("chu")
        if chu is not None:
            if not isinstance(chu, str) or not chu.strip():
                ds.append("%s: chu (tuỳ chọn) phải là chữ không rỗng." % ma)
            else:
                ok, _, _ = chung.vua_chu(chu)
                if not ok:
                    ds.append("%s: chữ \"%s\" quá dài, rút còn ≤ 30 ký tự." % (ma, chu))
                if chung.co_tu_cam(chu):
                    ds.append("%s: chữ nhắc tên thiết bị quay (%s)." % (ma, ", ".join(chung.co_tu_cam(chu))))
                import re
                if re.search(r"\d", chu) and not any(s in str(kh.get("so_cho_phep", [])) for s in re.findall(r"\d+", chu)):
                    ds.append("%s: chữ có số nhưng số chưa nằm trong so_cho_phep (chỉ in số người dùng đã đưa)." % ma)
                if ok and mau is not None:
                    vt = chung.dat_chu_tranh_nguoi(chu, mau, uu_tien=0.2)
                    ch = c.get("chu_cao")
                    if ch is not None:
                        if not isinstance(ch, (int, float)) or isinstance(ch, bool):
                            ds.append("%s: chu_cao phải là số." % ma)
                        else:
                            le = chung.kiem_chu_cao(chu, ch, mau)
                            if le:
                                ds.append("%s: %s" % (ma, le))
                            vt = {"chu_cao": ch, "co": None}
                    if vt is None:
                        ds.append("%s: KHÔNG ĐẶT ĐƯỢC chữ \"%s\" mà không chạm người trong %s giây %.1f–%.1f (đỉnh chữ ≥ y=0,10, chừa 15%% chiều cao người phía trên đầu). Chuyển dòng chữ sang cảnh khác (cảnh người nhỏ hoặc cận chân)." % (ma, chu, clip, tu, den))
                    else:
                        kh.setdefault("_vi_tri", {})[i] = vt
    cs = kh.get("canh") or []
    for k in range(1, len(cs)):
        a, b = cs[k - 1], cs[k]
        try:
            if a.get("clip") == b.get("clip") and abs(float(b["tu"]) - float(a["den"])) < 0.15:
                ds.append("canh %d và canh %d lấy hai đoạn NỐI LIỀN của cùng clip %s (den=%.2f, tu=%.2f): trên màn thành một cảnh liền %.1fs, vượt nhịp cắt 2,5–4 s. Đổi sang đoạn khác hoặc clip khác." % (k, k + 1, a.get("clip"), float(a["den"]), float(b["tu"]), (float(a["den"]) - float(a["tu"])) / float(a.get("toc") or 1) + (float(b["den"]) - float(b["tu"])) / float(b.get("toc") or 1)))
        except Exception:
            pass
    if len(do_dai) >= 4:
        ro = sorted({round(x, 1) for x in do_dai})
        if len(ro) < 3 or max(do_dai) - min(do_dai) < 0.6:
            ds.append("Độ dài các cảnh quá đều (%s giây). Chill cần nhịp không đơn điệu: dùng ít nhất 3 độ dài khác nhau trong 2,5–4 s, chênh nhau ≥ 0,6 s giữa cảnh ngắn nhất và dài nhất." % ", ".join("%.1f" % x for x in do_dai))
        for k in range(1, len(do_dai)):
            if abs(do_dai[k] - do_dai[k - 1]) < 0.1:
                ds.append("canh %d và canh %d dài bằng nhau (%.1fs): đổi độ dài một trong hai cảnh liền nhau." % (k, k + 1, do_dai[k]))
                break
    if tong > 0 and nho_giay / tong > NHO_TOI_DA + 1e-9:
        ds.append("Cảnh người quá nhỏ (cao < %.0f%% khung, không phải cận chân) chiếm %.0f%% thời lượng (%.1f/%.1fs), phải ≤ %.0f%%. Đổi sang cận chân hoặc cảnh người rõ." % (chung.NGUOI_NHO_CAO * 100, nho_giay / tong * 100, nho_giay, tong, NHO_TOI_DA * 100))
    if tong > 0:
        pc = can_chan_giay / tong
        if pc < TI_LE_CAN_CHAN - 1e-9:
            ds.append("Cảnh cận chân (phan-tich goc_may=can-chan và máy dò xác nhận) chỉ chiếm %.0f%% thời lượng (%.1f/%.1fs), phải ≥ %.0f%%. Thêm hoặc đổi cảnh sang đoạn cận chân/giày." % (pc * 100, can_chan_giay, tong, TI_LE_CAN_CHAN * 100))
        co_nguon_cao = []
        for fi in sorted((Path(du_an) / "source").glob("*")):
            if fi.suffix.lower() in chung.VIDEO_EXT:
                try:
                    if chung.thong_so(fi)["fps"] >= FPS_CAO and fi.stem not in cache:
                        co_nguon_cao.append(fi.stem)
                    elif fi.stem in cache and cache[fi.stem][1]["fps"] >= FPS_CAO:
                        co_nguon_cao.append(fi.stem)
                except Exception:
                    pass
        if co_nguon_cao and khung_cao_giay / tong < TI_LE_KHUNG_CAO - 1e-9:
            ds.append("Bộ source có clip khung cao (≥ 60 fps: %s) nhưng cảnh từ clip khung cao chỉ chiếm %.0f%% thời lượng, phải ≥ %.0f%% (chậm 0,5x trên 60 fps và 0,25x trên 120 fps cho khung thật, mượt, không bóng ma)." % (
                ", ".join(co_nguon_cao[:8]), khung_cao_giay / tong * 100, TI_LE_KHUNG_CAO * 100))
    muc = kh.get("dai_muc_tieu")
    if muc is not None:
        if not isinstance(muc, (int, float)) or abs(tong - muc) > 0.1 * muc:
            ds.append("Tổng độ dài %.1fs lệch quá 10%% so với dai_muc_tieu=%s." % (tong, muc))
    elif not 8 <= tong <= 60:
        ds.append("Tổng độ dài %.1fs, phải trong 8–60 giây (hoặc đặt dai_muc_tieu)." % tong)
    kh["_do"] = {"can_chan": can_chan_giay, "tong": tong, "khung_cao": khung_cao_giay, "canh_bao": canh_bao}
    return ds


def lap_net(va):
    return va if va else 0.0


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
    cs = kh["canh"]
    do = kh["_do"]
    print("Kế hoạch ĐÚNG: %d cảnh, ước %.1fs; cận chân %.0f%%; từ clip khung cao (≥ 60 fps) %.0f%%." % (
        len(cs), do["tong"], do["can_chan"] / do["tong"] * 100, do["khung_cao"] / do["tong"] * 100))
    for b in do["canh_bao"]:
        print("CHÚ Ý:", b)
    if a.chi_kiem:
        return
    ten = kh["ten"]
    tam = du_an / "tam" / ten
    tam.mkdir(parents=True, exist_ok=True)
    canh, pngs, moc, canh_bao = [], [], [], []
    t0 = 0.0
    for i, c in enumerate(cs, 1):
        f = chung.tim_clip(du_an, c["clip"])
        ts = chung.thong_so(f)
        toc = float(c.get("toc", 1.0))
        n = max(1, round((c["den"] - c["tu"]) / toc * chung.FPS))
        dai = n / chung.FPS
        that = ts["fps"] * toc
        can_ns = that < 29.5
        ns = c.get("noi_suy") or ("mci" if can_ns else "khong")
        if not can_ns:
            ns = "khong"
        cx = c.get("cx", 0.56 if 0.9 < ts["w"] / ts["h"] < 1.1 else 0.5)
        vf = chung.vf_khung(ts["w"], ts["h"], cx=cx)
        cham = ("setpts=PTS/%.5f," % toc) if abs(toc - 1) > 1e-6 else ""
        loc = "%s,%s%s%sfps=%d,tpad=stop_mode=clone:stop_duration=1" % (vf, cham, NOI_SUY[ns], "," if NOI_SUY[ns] else "", chung.FPS)
        ra = tam / ("canh-%02d.mp4" % i)
        ffmpeg(["-ss", "%.3f" % c["tu"], "-t", "%.3f" % ((c["den"] - c["tu"]) + 0.6), "-i", str(f), "-an", "-vf", loc, "-frames:v", str(n),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(chung.FPS), str(ra)], han=1800)
        thong_tin = {"canh": i, "clip": c["clip"], "tu": c["tu"], "den": c["den"], "toc": toc, "fps_nguon": ts["fps"],
                     "khung_that_moi_giay": round(that, 1), "noi_suy": ns if can_ns else "khong-can", "bat_dau": round(t0, 3), "ket_thuc": round(t0 + dai, 3)}
        if can_ns:
            canh_bao.append("canh %d: nguồn %.0f fps ở %.2fx chỉ còn %.1f khung thật/giây; %s" % (
                i, ts["fps"], toc, that, "đã nội suy %s: chân có thể nhoè hoặc có bóng ma, xem kết quả đo độ nét" % ns if ns != "khong" else "KHÔNG nội suy nên lặp khung, có thể giật"))
            # đo độ nét vùng chân so với bản tốc độ thường cùng nội dung (3 mốc)
            tm = (c["tu"] + c["den"]) / 2
            ref = tam / ("ref-%02d.mp4" % i)
            ffmpeg(["-ss", "%.3f" % tm, "-t", "0.8", "-i", str(f), "-an", "-vf", "%s,fps=%d" % (vf, chung.FPS), "-frames:v", "12",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", str(ref)], han=600)
            r0 = [chung.do_net_chan(ref, t) for t in (0.1, 0.2, 0.3)]
            ro = [chung.do_net_chan(ra, (tm - c["tu"]) / toc + d) for d in (-0.1, 0.0, 0.1)]
            r0 = [x for x in r0 if x]
            ro = [x for x in ro if x]
            if r0 and ro:
                ty = (sum(ro) / len(ro)) / (sum(r0) / len(r0))
                thong_tin["ty_le_net_chan"] = round(ty, 2)
                if ty < 0.8:
                    canh_bao.append("canh %d: độ nét vùng chân chỉ %.0f%% so với tốc độ thường (<80%%): đổi noi_suy hoặc tăng toc." % (i, ty * 100))
            ref.unlink(missing_ok=True)
        if c.get("chu"):
            png = tam / ("chu-%02d.png" % i)
            vt = kh["_vi_tri"][i]                  # đã dò và kiểm ở bước kiểm kế hoạch (né người, đỉnh chữ ≥ 0,10)
            thong_tin["hop_chu"] = chung.ve_the_chu(c["chu"], png, vt["chu_cao"], co_max=vt.get("co"))
            pngs.append((png, t0, t0 + dai))
        moc.append(thong_tin)
        canh.append(ra)
        print("  cảnh %d: %s %.1f–%.1fs ×%.2f -> %.1fs trên màn (%s)" % (i, c["clip"], c["tu"], c["den"], toc, dai, thong_tin["noi_suy"]))
        t0 += dai
    tong = t0
    hinh = tam / "hinh.mp4"
    chung.noi_canh(canh, hinh, tam)
    nhac = tam / "nhac.wav"
    chung.nhac_wav(du_an, kh["nhac"], tong, nhac, am_db=kh["nhac"].get("am_db", 0.0), vao=0.6, ra_fade=1.6, I=-17.0)
    cuoi = tam / "cuoi.wav"
    chung.loudnorm_cuoi(nhac, cuoi, I=-14.0, TP=-2.0)
    ra = du_an / "xuat" / (ten + ".mp4")
    chung.ma_hoa_cuoi(hinh, pngs, cuoi, ra, tong, crf=18)
    do = chung.do_thanh_pham(ra)
    chung.ghi_dung_json(du_an, ten, {"loai": "chill-tua-cham", "ten": ten, "thoi_luong": round(tong, 3), "canh": moc, "canh_bao": canh_bao,
                                    "an_toan": {"x": [60, 920], "y_toi_da_chu_chinh": int(0.635 * chung.H)}, "do": do, "ke_hoach": a.ke_hoach})
    print("XONG: %s" % ra)
    print("Đo: %dx%d, %.2f fps, %.1fs, I=%.1f LUFS, TP=%.1f dBFS" % (do["rong"], do["cao"], do["fps"], do["dai"], do["I_LUFS"], do["TP_dBFS"]))
    for b in canh_bao:
        print("CẢNH BÁO:", b)
    print("BƯỚC TIẾP: skill video-quality-check (python do.py %s)" % ra)
    shutil.rmtree(tam, ignore_errors=True)


if __name__ == "__main__":
    chung.bat_loi(main)
