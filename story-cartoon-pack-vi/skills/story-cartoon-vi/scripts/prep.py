# -*- coding: utf-8 -*-
"""prep.py - kiểm thư mục làm việc: ảnh, giọng, nhạc, kịch bản khớp nhau chưa. / Check the working folder: images, voice, music, scenario.

  python prep.py kich-ban.json            # in báo cáo bằng lời dễ hiểu (không sửa, không xoá gì)

Thư mục làm việc <DA> (nơi đặt kich-ban.json):
  anh/    a1.png, a2.png ... (tên bất kỳ, sắp theo SỐ TỰ NHIÊN: a2 trước a10). Ảnh nhân vật tách lớp tuỳ chọn: <tên>.lop.png
  giong/  cau-01.wav|mp3|m4a ... (mỗi cảnh một tệp, đúng thứ tự cảnh)
  nhac/   *.mp3|wav|m4a (tải từ thư viện âm thanh của YouTube); nguon.txt (tuỳ chọn) ghi tên bài và dòng ghi nguồn
"""
import re
import sys
from pathlib import Path

import chung
from chung import _, Loi

EXT_ANH = (".png", ".jpg", ".jpeg", ".webp")
EXT_AM = (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg")
KHUNG_W, KHUNG_H = 1080, 1920


def ds_anh(da):
    d = Path(da) / "anh"
    if not d.exists():
        return []
    fs = [p for p in d.iterdir() if p.suffix.lower() in EXT_ANH and not p.name.startswith((".", "_")) and ".lop." not in p.name.lower()]
    return sorted(fs, key=lambda p: chung.so_tu_nhien(p.name))


def tim_lop(anh):
    for e in EXT_ANH:
        f = anh.with_name(anh.stem + ".lop" + e)
        if f.exists():
            return f
    return None


def ds_giong(da, n):
    """Trả danh sách tệp giọng theo cảnh (None nếu thiếu). Chấp nhận cau-01.wav/.mp3/.m4a..., ưu tiên .wav."""
    d = Path(da) / "giong"
    out = []
    for k in range(1, n + 1):
        f = None
        for e in (".wav",) + tuple(x for x in EXT_AM if x != ".wav"):
            c = d / ("cau-%02d%s" % (k, e))
            if c.exists():
                f = c; break
        out.append(f)
    return out


def ds_nhac(da):
    d = Path(da) / "nhac"
    if not d.exists():
        return []
    return sorted([p for p in d.iterdir() if p.suffix.lower() in EXT_AM and not p.name.startswith((".", "_"))], key=lambda p: chung.so_tu_nhien(p.name))


def kiem(da, kb, in_ra=True):
    """-> dict {anh:[Path], lop:[Path|None], giong:[Path|None], nhac:Path|None, canh_bao:[str], loi:[str], anh_info:[...]}. Không ném lỗi: để người gọi quyết."""
    da = Path(da)
    canh = kb.get("canh") or []
    n = len(canh)
    loi, cb = [], []
    if n == 0:
        loi.append(_("Kịch bản chưa có cảnh nào (khoá 'canh' / 'scenes').", "The scenario has no scenes (key 'scenes')."))
    # ----- ảnh
    tat_ca = ds_anh(da)
    anh = []
    for i, c in enumerate(canh):
        ten = c.get("anh")
        if ten:
            p = Path(ten) if Path(ten).is_absolute() else da / ten
            if not p.exists() and (da / "anh" / ten).exists():
                p = da / "anh" / ten
            if not p.exists():
                loi.append(_("Cảnh %d: không thấy ảnh '%s'.", "Scene %d: image '%s' not found.") % (i + 1, ten))
            anh.append(p if p.exists() else None)
        else:
            anh.append(tat_ca[i] if i < len(tat_ca) else None)
    if not any(c.get("anh") for c in canh):
        if len(tat_ca) < n:
            loi.append(_("Có %d cảnh nhưng thư mục anh/ chỉ có %d ảnh. Thả thêm %d ảnh vào anh/ (đúng thứ tự cảnh, tên bất kỳ), hoặc bớt cảnh.",
                         "%d scenes but the anh/ folder holds only %d images. Drop %d more image(s) into anh/ (in scene order, any names), or remove scenes.") % (n, len(tat_ca), n - len(tat_ca)))
        elif len(tat_ca) > n:
            cb.append(_("Thư mục anh/ có %d ảnh nhưng kịch bản chỉ %d cảnh: %d ảnh cuối bị bỏ qua.", "anh/ has %d images but the scenario has %d scenes: the last %d image(s) are ignored.") % (len(tat_ca), n, len(tat_ca) - n))
    info, lop, nho = [], [], {}
    try:
        from PIL import Image
    except Exception:
        Image = None
    KHUNG_W, KHUNG_H = chung.kich_thuoc(kb)
    chuan = KHUNG_W / KHUNG_H
    ten_kho = _("ngang 16:9", "landscape 16:9") if chung.la_ngang(kb) else _("dọc 9:16", "vertical 9:16")
    for i, p in enumerate(anh):
        lop.append(tim_lop(p) if p else None)
        if p is None or Image is None:
            info.append(None); continue
        try:
            with Image.open(p) as im:
                w, h = im.size
        except Exception as e:
            loi.append(_("Cảnh %d: ảnh %s mở không được (%s). Tải/tạo lại ảnh này.", "Scene %d: image %s cannot be opened (%s). Download/create it again.") % (i + 1, p.name, e))
            info.append(None); continue
        info.append({"tep": p.name, "w": w, "h": h})
        ti = w / h
        lech = abs(ti - chuan) / chuan
        if lech > 0.30:
            cb.append(_("Cảnh %d (%s, %dx%d): tỉ lệ ảnh lệch xa khổ %s, sẽ bị CẮT mất phần lớn hai bên/trên dưới. Nên tạo lại ảnh khổ %s.",
                        "Scene %d (%s, %dx%d): the aspect ratio is far from %s, a large part will be CROPPED. Better re-create the image in %s.") % (i + 1, p.name, w, h, ten_kho, ten_kho))
        elif lech > 0.04:
            cb.append(_("Cảnh %d (%s, %dx%d): hơi lệch khổ %s, một ít mép sẽ bị cắt.", "Scene %d (%s, %dx%d): slightly off %s, a little of the edge will be cropped.") % (i + 1, p.name, w, h, ten_kho))
        ph = max(KHUNG_W / w, KHUNG_H / h)
        if ph > 1.0:
            nho.setdefault((w, h, round(ph, 2)), []).append(i + 1)
    for (w, h, ph), cs in nho.items():
        cb.append(_("Cảnh %s (%dx%d): nhỏ hơn khung %dx%d, phải phóng %.0f%% (hơi mềm; máy tự phóng bằng Lanczos và làm nét nhẹ).",
                    "Scene(s) %s (%dx%d): smaller than the %dx%d frame, scaled up %.0f%% (a little soft; the tool upscales with Lanczos and sharpens lightly).") % (", ".join(map(str, cs)), w, h, KHUNG_W, KHUNG_H, (ph - 1) * 100))
    # ----- giọng
    gs = ds_giong(da, n)
    co = [g for g in gs if g]
    if co and len(co) != n:
        thieu = [str(k + 1) for k, g in enumerate(gs) if not g]
        loi.append(_("Thư mục giong/ có %d/%d tệp. Thiếu cảnh số: %s. Tạo đủ bằng voice.py, hoặc xoá hết để dựng không giọng.",
                     "giong/ has %d/%d files. Missing scene numbers: %s. Create them all with voice.py, or delete them all to render without voice.") % (len(co), n, ", ".join(thieu)))
    # ----- nhạc
    nh = kb.get("nhac")
    nhac = None
    if nh is not False:
        tep = nh.get("tep") if isinstance(nh, dict) else (nh if isinstance(nh, str) else None)
        if tep:
            p = Path(tep) if Path(tep).is_absolute() else da / tep
            if not p.exists() and (da / "nhac" / tep).exists():
                p = da / "nhac" / tep
            if p.exists():
                nhac = p
            else:
                loi.append(_("Không thấy tệp nhạc '%s'.", "Music file '%s' not found.") % tep)
        else:
            dm = ds_nhac(da)
            if dm:
                nhac = dm[0]
                if len(dm) > 1:
                    cb.append(_("nhac/ có %d bài; máy dùng bài đầu '%s'. Chọn bài khác: ghi \"nhac\": {\"tep\": \"nhac/ten.mp3\"} trong kịch bản.",
                                "nhac/ has %d tracks; using the first one '%s'. To choose another: \"music\": {\"file\": \"nhac/name.mp3\"} in the scenario.") % (len(dm), nhac.name))
            else:
                cb.append(_("Chưa có bài nhạc nào trong nhac/: video sẽ chỉ có giọng. Tải nhạc từ thư viện âm thanh của YouTube (YouTube Studio > Thư viện âm thanh), thả vào nhac/.",
                            "No music track in nhac/: the video will have the voice only. Download music from the YouTube Audio Library (YouTube Studio > Audio library) and drop it into nhac/."))
    r = {"anh": anh, "lop": lop, "giong": gs if co else [], "nhac": nhac, "canh_bao": cb, "loi": loi, "anh_info": info, "co_giong": bool(co)}
    if in_ra:
        print(_("%d cảnh | %d ảnh | giọng: %s | nhạc: %s", "%d scenes | %d images | voice: %s | music: %s") %
              (n, sum(1 for a in anh if a), (_("đủ %d tệp", "all %d files") % n) if co and len(co) == n else _("chưa có", "none"), nhac.name if nhac else _("không", "none")))
        for l in lop:
            pass
        if any(lop):
            print(_("Lớp nhân vật tách sẵn ở cảnh: ", "Cut-out character layers on scenes: ") + ", ".join(str(i + 1) for i, l in enumerate(lop) if l))
        for w in cb:
            print(_("  CẢNH BÁO: ", "  WARNING: ") + w)
        for e in loi:
            print(_("  LỖI: ", "  ERROR: ") + e)
    return r


def main():
    if len(sys.argv) < 2:
        print("python prep.py <kich-ban.json>"); return 1
    kb = chung.nap_kich_ban(sys.argv[1])
    da = Path(sys.argv[1]).resolve().parent
    r = kiem(da, kb)
    if not r["loi"]:
        print(_("Kết luận: thư mục đủ để dựng.", "Result: the folder is ready to render."))
    return 1 if r["loi"] else 0


if __name__ == "__main__":
    chung.run(main)
