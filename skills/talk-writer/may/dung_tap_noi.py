# -*- coding: utf-8 -*-
"""P2. Video tập nói 16:9 (1920x1080) dựng từ kịch bản.

  python3 dung_tap_noi.py bai-noi/noidung.py [--thu] [--giong bai-noi/tap-noi/giong] [--phut 60]
                          [--giong-may vi-VN-HoaiMyNeural] [--toc-do -5%] [--ra bai-noi/tap-noi]
                          [--slide bai-noi/slide] [--font ...] [--giu-tam]

Mỗi phần của kịch bản thành một đoạn video:
  - hiện slide của phần đó (ảnh từ tao_slide_anh.py; thiếu thì tự tạo), đổi slide đúng chỗ {s:khoá} trong lời dẫn;
  - giọng đọc đọc mọi câu "say" của phần (câu hoc và câu y), không đọc chỉ dẫn sân khấu hay khối fill (chỗ người nói tự kể;
    lệnh in số khối fill bị bỏ qua và ghi vào bao-cao-video.json, video vì thế ngắn hơn bài thật);
  - câu hoc (phải thuộc) hiện chữ ở dưới màn hình lúc đọc tới;
  - góc phải trên có đồng hồ phút của bài: "Phút 12 / 60" theo khung t0..t1 của kịch bản.
Rồi nối các đoạn thành một video. Chỉ một ffmpeg chạy mỗi lúc, mọi lệnh có hạn giờ.

Giọng đọc:
  - Mặc định: giọng máy tiếng Việt của gói edge-tts (dịch vụ đọc văn bản qua mạng): CẦN MẠNG.
  - Tự đưa giọng: đặt tệp giọng từng phần vào thư mục --giong, tên <id phần>.mp3 / .wav / .m4a (id là
    id="..." của phần trong kịch bản). Phần nào có tệp thì dùng tệp đó, KHÔNG cần mạng.
    Giọng máy tạo ra cũng lưu ở thư mục này; sửa hoặc thay tệp rồi chạy lại là dùng bản của bạn.
  - Mốc câu được ước theo số chữ rồi dựa vào các chỗ ngắt hơi trong tiếng; chỉ là ước lượng.
--thu: chỉ dựng 2 phần đầu có lời, ra tap-noi-thu.mp4, để xem nhanh.
Mã thoát: 0 đạt, 2 kiểm video có lỗi, 3 thiếu ffmpeg/Pillow/edge-tts, 4 không lấy được giọng qua mạng, 1 lỗi khác."""
import sys
sys.dont_write_bytecode = True
import argparse
import asyncio
import json
import math
import re
import shutil
import time
from pathlib import Path

import ban_mo_rong as bp

PAD = 0.6                  # giây lặng cuối mỗi phần
FPS = 25
GIONG_MAC_DINH = "vi-VN-HoaiMyNeural"
EXT_GIONG = (".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac", ".opus")


class LoiThieu(bp.LoiPro):
    pass


class LoiMang(bp.LoiPro):
    pass


# ---------------------------------------------------------------- lời nói

def lay_loi(sec, cur):
    """Các câu say của phần, kèm slide đang bật lúc nói. Trả về (ds, slide cuối)."""
    if cur is None and sec.get("slides"):
        cur = sec["slides"][0][0]
    ds = []
    for k, x, t in bp.phang(sec["blocks"]):
        if k == "stage":
            for g in re.findall(r"\{s:(\w+)\}", x):
                cur = g
        elif k == "say":
            ds.append(dict(kieu=x, text=t.strip(), slide=cur))
    return ds, cur


def van_ban_doc(items):
    """Văn bản đưa cho giọng đọc: bỏ phần trong [ ], mỗi câu kết thúc bằng dấu để giọng ngắt hơi."""
    ra = []
    for it in items:
        t = re.sub(r"\[[^\]]*\]", " ", it["text"])
        t = re.sub(r"\s+", " ", t).strip()
        if t and t[-1] not in ".?!…":
            t += "."
        if t:
            ra.append(t)
    return " ".join(ra)


def trong_so(text):
    """Độ dài ước của một câu khi đọc: số chữ cộng thời gian ngắt hơi."""
    return max(1.0, bp.so_tu(text) + 1.8 * len(re.findall(r"[.?!…]", text)) + 0.7 * len(re.findall(r"[,;:]", text)))


# ---------------------------------------------------------------- giọng

async def _tts(text, voice, rate, out):
    import edge_tts
    c = edge_tts.Communicate(text, voice, rate=rate)
    await asyncio.wait_for(c.save(str(out)), timeout=400)


def tao_giong_may(text, voice, rate, out, so_lan=4, ten_phan="", in_ra=print):   # so_lan: số lần thử trước khi báo lỗi; trả về số lần đã thử
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        raise LoiThieu("Thiếu gói edge-tts (giọng đọc máy). Cài vào đúng Python đang chạy: " + bp.lenh_pip("edge-tts") +
                       ". Hoặc không cần gói và không cần mạng: đưa sẵn tệp giọng từng phần bằng --giong.")
    loi = None
    for i in range(so_lan):
        try:
            asyncio.run(_tts(text, voice, rate, out))
            if Path(out).exists() and Path(out).stat().st_size > 2000:
                return i + 1
            loi = RuntimeError("tệp giọng rỗng")
        except Exception as e:  # mạng chập chờn, dịch vụ không trả tiếng
            loi = e
        try:
            Path(out).unlink()
        except OSError:
            pass
        if i + 1 < so_lan:
            in_ra("  Giọng phần %s: lần thử %d/%d (lỗi mạng: %s: %s)" % (ten_phan, i + 2, so_lan, type(loi).__name__, str(loi)[:80]))
        time.sleep(2 * (i + 1))
    raise LoiMang("Không lấy được giọng đọc qua mạng sau %d lần thử (%s: %s)."
                  % (so_lan, type(loi).__name__ if loi else "không có âm thanh", loi))


def tim_tep_giong(thu_muc, id_phan):
    d = Path(thu_muc)
    if not d.is_dir():
        return None
    for ext in EXT_GIONG:
        for cand in (d / (id_phan + ext), d / (id_phan + ext.upper())):
            if cand.exists() and cand.stat().st_size > 0:
                return cand
    return None


def chuan_hoa_wav(ffmpeg, nguon, dich):
    bp.chay([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", nguon, "-vn", "-ar", "48000", "-ac", "2",
             "-c:a", "pcm_s16le", dich], 300, "ffmpeg (chuẩn hoá giọng)")


def tim_im_lang(ffmpeg, wav):
    """Các chỗ ngắt hơi trong tiếng: danh sách (giữa quãng, độ dài) tính bằng giây."""
    r = bp.chay([ffmpeg, "-hide_banner", "-nostats", "-i", wav, "-af", "silencedetect=n=-35dB:d=0.2", "-f", "null", "-"],
                300, "ffmpeg (tìm chỗ ngắt hơi)")
    ra, bd = [], None
    for dong in r.stderr.splitlines():
        m = re.search(r"silence_start:\s*(-?[\d.]+)", dong)
        if m:
            bd = max(0.0, float(m.group(1)))
        m = re.search(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", dong)
        if m and bd is not None:
            kt, dai = float(m.group(1)), float(m.group(2))
            ra.append(((bd + kt) / 2, dai))
            bd = None
    return ra


def chia_moc(items, dur, im_lang):
    """Mốc bắt đầu/kết thúc từng câu: ước theo số chữ, rồi kéo về chỗ ngắt hơi dài gần nhất (trong ±1,2 giây)."""
    w = [trong_so(it["text"]) for it in items]
    tong = sum(w)
    cum, uoc = 0.0, [0.0]
    for x in w:
        cum += x
        uoc.append(dur * cum / tong)
    chon = [0.0]
    for i in range(1, len(items)):
        e = uoc[i]
        tot = None
        for (mid, dai) in im_lang:
            if abs(mid - e) <= 1.2 and mid > chon[-1] + 0.4 and mid < dur - 0.4:
                diem = abs(mid - e) / 1.2 - 0.6 * min(dai, 0.6) / 0.6
                if tot is None or diem < tot[0]:
                    tot = (diem, mid)
        v = tot[1] if tot else e
        chon.append(max(v, chon[-1] + 0.3) if len(items) > 1 else v)
    chon.append(dur)
    for i, it in enumerate(items):
        it["a"], it["b"] = chon[i], min(chon[i + 1], dur)
    return items


# ---------------------------------------------------------------- hình

def xuong_dong_don(f, tu, rong):
    """Ngắt dòng tham lam, giữ nguyên chữ (câu phải thuộc không được bỏ dấu câu)."""
    dong, cur = [], ""
    for t in tu:
        thu = (cur + " " + t).strip()
        if f.getlength(thu) <= rong or not cur:
            cur = thu
        else:
            dong.append(cur)
            cur = t
    if cur:
        dong.append(cur)
    return dong


class Ve:
    """Vẽ khung hình: slide + chữ câu hoc + đồng hồ phút."""

    def __init__(self, duong_font, thu_muc_slide, bo_cuc, mau):
        from PIL import Image, ImageDraw, ImageFont
        self.Image, self.ImageDraw, self.ImageFont = Image, ImageDraw, ImageFont
        self.font = duong_font
        self.d = Path(thu_muc_slide)
        self.tep = {x["khoa"]: x["file"] for x in bo_cuc["slide"]}
        self.mau = mau
        self.cache_nen = {}
        self.f_dong_ho = ImageFont.truetype(duong_font, 44)
        self.f_nhan = ImageFont.truetype(duong_font, 28)

    def nen(self, khoa, chu_du_phong, phan_idx):
        k = khoa if khoa in self.tep else ("_the_%d" % phan_idx)
        if k not in self.cache_nen:
            if k == khoa:
                self.cache_nen[k] = self.Image.open(self.d / self.tep[khoa]).convert("RGB")
            else:
                import tao_slide_anh as tsa
                self.cache_nen[k] = tsa.ve_the_phan(chu_du_phong, self.font, self.mau[phan_idx % len(self.mau)])
        return self.cache_nen[k]

    def khung(self, nen, cau_hoc, dong_ho):
        Image, ImageDraw, ImageFont = self.Image, self.ImageDraw, self.ImageFont
        im = nen.convert("RGBA")
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        bb = d.textbbox((0, 0), dong_ho, font=self.f_dong_ho)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x1, y0 = bp.W - 36, 28
        x0, y1 = x1 - tw - 52, y0 + th + 40
        d.rounded_rectangle((x0, y0, x1, y1), radius=18, fill=(0, 0, 0, 165))
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), dong_ho, font=self.f_dong_ho, fill=(255, 255, 255, 255), anchor="mm")
        if cau_hoc:
            d.rectangle((0, 866, bp.W, 1062), fill=(0, 0, 0, 175))
            d.text((100, 884), "CÂU PHẢI THUỘC", font=self.f_nhan, fill=(255, 214, 0, 255), anchor="lm")
            tu = cau_hoc.split()
            dong, co, lh = [], 36, 44
            for co in range(58, 33, -2):
                f = ImageFont.truetype(self.font, co)
                lh = int(co * 1.22)
                dong = xuong_dong_don(f, tu, 1720)
                if len(dong) * lh <= 150 and all(f.getlength(x) <= 1720 for x in dong):
                    break
            f = ImageFont.truetype(self.font, co)
            y = 906 + lh / 2
            for x in dong:
                d.text((100, y), x, font=f, fill=(255, 255, 255, 255), anchor="lm")
                y += lh
        return Image.alpha_composite(im, ov).convert("RGB")


def lap_doan(items, dur, t0, t1):
    """Chia thời gian phần thành các đoạn có trạng thái hình không đổi."""
    moc = {0.0, dur}
    for it in items:
        moc.add(it["a"])
        moc.add(it["b"])
    if t1 > t0:
        for m in range(int(math.floor(t0)) + 1, int(math.ceil(t1))):
            if t0 < m < t1:
                moc.add((m - t0) / (t1 - t0) * dur)
    moc = sorted(moc)
    seg = []
    for a, b in zip(moc, moc[1:]):
        if b - a < 1e-3:
            continue
        mid = (a + b) / 2
        idx = 0
        for i, it in enumerate(items):
            if it["a"] <= mid < it["b"]:
                idx = i
                break
        else:
            idx = len(items) - 1
        plan = t0 + (t1 - t0) * mid / dur if t1 > t0 else t0
        seg.append(dict(a=a, b=b, idx=idx, phut=int(math.floor(plan + 1e-9))))
    gop = []
    for s in seg:
        if gop and (s["b"] - s["a"] < 0.25):
            gop[-1]["b"] = s["b"]
        else:
            gop.append(s)
    if len(gop) > 1 and gop[0]["b"] - gop[0]["a"] < 0.25:
        gop[1]["a"] = gop[0]["a"]
        gop = gop[1:]
    return gop


def dong_cho_concat(p):
    return "file '%s'\n" % Path(p).resolve().as_posix().replace("'", "'\\''")


# ---------------------------------------------------------------- dựng

def dung(m, a, in_ra=print):
    from PIL import Image  # noqa: F401  (kiểm Pillow sớm)
    ffmpeg, ffprobe = bp.tim_bin("ffmpeg"), bp.tim_bin("ffprobe")
    if not ffmpeg or not ffprobe:
        raise LoiThieu("Không tìm thấy ffmpeg/ffprobe. " + bp.GOI_Y_FFMPEG)
    goc = Path(a.file).resolve().parent
    ra = Path(a.ra) if a.ra else goc / "tap-noi"
    thu_muc_slide = Path(a.slide) if a.slide else goc / "slide"
    thu_muc_giong = Path(a.giong) if a.giong else ra / "giong"
    ra.mkdir(parents=True, exist_ok=True)
    thu_muc_giong.mkdir(parents=True, exist_ok=True)
    tam = ra / ".tam"
    if tam.exists():
        shutil.rmtree(tam, ignore_errors=True)
    tam.mkdir(parents=True)

    # slide: dùng ảnh có sẵn, thiếu thì tạo (nền trơn hoặc ảnh trong anh/ cạnh kịch bản)
    bc_tep = thu_muc_slide / "bo-cuc.json"
    can_tao = not bc_tep.exists()
    if not can_tao:
        bc = json.loads(bc_tep.read_text(encoding="utf-8-sig"))
        have = {x["khoa"] for x in bc["slide"] if (thu_muc_slide / x["file"]).exists()}
        can_tao = any(d["khoa"] not in have for d in bp.danh_sach_slide(m))
    if can_tao:
        import tao_slide_anh as tsa
        in_ra("Chưa đủ ảnh slide, tạo trong %s ..." % thu_muc_slide)
        tsa.tao(m, thu_muc_slide, goc / "anh", a.bang_mau, a.font)
    bo_cuc = json.loads(bc_tep.read_text(encoding="utf-8-sig"))
    duong_font = a.font or bo_cuc.get("font")
    if not duong_font or not Path(duong_font).exists():
        duong_font, _ = bp.tim_font(a.font)
    mau = bp.doc_bang_mau(a.bang_mau)
    ve = Ve(duong_font, thu_muc_slide, bo_cuc, mau)

    S = m.SECTIONS
    tong_phut = a.phut or (S[-1]["t1"] if S else 0)
    # lời của từng phần (slide cuối phần trước giữ sang phần sau nếu phần sau chưa bật slide nào)
    phan, cur = [], None
    for i, s in enumerate(S):
        items, cur = lay_loi(s, cur)
        if items:
            phan.append((i, s, items))
    if not phan:
        raise bp.LoiPro("Kịch bản không có câu say nào để đọc.")
    if a.thu:
        phan = phan[:2]
    in_ra("Dựng %d phần%s." % (len(phan), " (chế độ --thu: 2 phần đầu)" if a.thu else ""))
    bo_qua_fill = []
    for (i, s, items) in phan:
        for k, x, t in bp.phang(s["blocks"]):
            if k == "fill":
                bo_qua_fill.append(dict(phan=s.get("id", "p%d" % i), noi_dung=re.sub(r"\s+", " ", x).strip("[] ")[:140]))
    if bo_qua_fill:
        in_ra("Bỏ qua %d khối fill (chỗ bạn tự kể): %s" % (len(bo_qua_fill), "; ".join("[%s] %s" % (f["phan"], f["noi_dung"][:60] + ("..." if len(f["noi_dung"]) > 60 else "")) for f in bo_qua_fill)))
        in_ra("  Video chỉ có phần lời đã viết; chỗ bạn tự kể không có trong video, nên video ngắn hơn bài thật.")

    file_phan, bao_cao_phan = [], []
    for (i, s, items) in phan:
        id_phan = bp.ten_an_toan(s.get("id", "p%d" % i))
        t_ph = time.time()
        # 1. giọng
        co_san = tim_tep_giong(thu_muc_giong, id_phan)
        so_lan_thu = 0
        if co_san:
            nguon, nguon_ten = co_san, "tệp có sẵn"
        else:
            nguon = thu_muc_giong / (id_phan + ".mp3")
            in_ra("  [%s] tạo giọng đọc máy (cần mạng) ..." % id_phan)
            try:
                so_lan_thu = tao_giong_may(van_ban_doc(items), a.giong_may, a.toc_do, nguon, a.lan_thu, id_phan, in_ra)
            except LoiMang as e:
                co = sorted(x.stem for x in thu_muc_giong.iterdir() if x.suffix.lower() in EXT_GIONG and x.stat().st_size > 0)
                raise LoiMang("%s\n  Lỗi ở phần [%s]. Các phần đã có tệp giọng được giữ lại trong %s: %s.\n"
                              "  Chạy lại ĐÚNG lệnh cũ: chỉ lấy tiếp phần còn thiếu, không làm lại phần đã có.\n"
                              "  Không cần mạng: tự thu hoặc tự tạo giọng từng phần, đặt vào thư mục đó với tên <id phần>.mp3 (ví dụ %s.mp3), rồi chạy lại."
                              % (e, id_phan, thu_muc_giong, ", ".join(co) if co else "chưa có phần nào", id_phan))
            nguon_ten = "giọng máy (%s)" % a.giong_may
        wav = tam / (id_phan + ".wav")
        chuan_hoa_wav(ffmpeg, nguon, wav)
        dur = bp.do_dai_giay(ffprobe, wav)
        if dur < 0.5:
            raise bp.LoiPro("Tệp giọng của phần %s quá ngắn (%.2f giây): %s" % (id_phan, dur, nguon))
        # 2. mốc câu
        chia_moc(items, dur, tim_im_lang(ffmpeg, wav))
        # 3. hình từng đoạn
        doan = lap_doan(items, dur, s["t0"], s["t1"])
        thu_hinh = tam / ("h_" + id_phan)
        thu_hinh.mkdir()
        cache, ds_tep = {}, []
        for dd in doan:
            it = items[dd["idx"]]
            ca_hoc = it["text"] if it["kieu"] == "hoc" else None
            ca_hoc = re.sub(r"\[[^\]]*\]", "", ca_hoc).strip() if ca_hoc else None
            khoa = (it["slide"], dd["idx"] if ca_hoc else None, min(dd["phut"], int(tong_phut)) if tong_phut else dd["phut"])
            if khoa not in cache:
                chu_dp = s.get("title", "")
                nen = ve.nen(it["slide"], chu_dp, i)
                dh = "Phút %d / %g" % (khoa[2], tong_phut)
                im = ve.khung(nen, ca_hoc, dh)
                p = thu_hinh / ("k%03d.png" % len(cache))
                im.save(str(p), "PNG", compress_level=1)
                cache[khoa] = p
            ds_tep.append((cache[khoa], dd["b"] - dd["a"]))
        ds_tep[-1] = (ds_tep[-1][0], ds_tep[-1][1] + PAD)
        ds = tam / (id_phan + "-ds.txt")
        noi = []
        for p, dai in ds_tep:
            noi.append(dong_cho_concat(p) + "duration %.4f\n" % dai)
        noi.append(dong_cho_concat(ds_tep[-1][0]))   # ffmpeg cần lặp lại ảnh cuối
        ds.write_text("".join(noi), encoding="utf-8")
        tong = sum(d for _, d in ds_tep)
        mp4 = tam / (id_phan + ".mp4")
        bp.chay([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", ds, "-i", wav,
                 "-vf", "fps=%d,format=yuv420p" % FPS, "-af", "apad=pad_dur=%.2f" % PAD,
                 "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "23",
                 "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-t", "%.3f" % tong, mp4],
                int(max(300, 30 * tong)), "ffmpeg (dựng phần %s)" % id_phan)
        file_phan.append(mp4)
        n_hoc = sum(1 for it in items if it["kieu"] == "hoc")
        bao_cao_phan.append(dict(id=id_phan, tieu_de=s.get("title", ""), giong=str(nguon), nguon_giong=nguon_ten,
                                 so_lan_thu_giong=so_lan_thu, giay_giong=round(dur, 3), giay_phan=round(tong, 3), so_cau=len(items), so_cau_hoc=n_hoc,
                                 so_anh=len(cache)))
        in_ra("  [%s] %s: %.1f giây, %d câu (%d câu hoc), giọng: %s, mất %.0f giây" % (id_phan, s.get("title", ""), dur, len(items), n_hoc, nguon_ten, time.time() - t_ph))
        shutil.rmtree(thu_hinh, ignore_errors=True)
        wav.unlink()

    # nối các phần
    ten = "tap-noi-thu.mp4" if a.thu else "tap-noi.mp4"
    video = ra / ten
    dsn = tam / "noi.txt"
    dsn.write_text("".join(dong_cho_concat(p) for p in file_phan), encoding="utf-8")
    bp.chay([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", dsn, "-c", "copy",
             "-movflags", "+faststart", video], 900, "ffmpeg (nối các phần)")
    bc_out = dict(video=str(video), thu=bool(a.thu), phut_ke_hoach=tong_phut,
                  tong_giong_s=round(sum(x["giay_giong"] for x in bao_cao_phan), 3),
                  tong_ky_vong_s=round(sum(x["giay_phan"] for x in bao_cao_phan), 3), so_khoi_fill_bo_qua=len(bo_qua_fill),
                  bo_qua_fill=bo_qua_fill, phan=bao_cao_phan)
    bao_cao = ra / ("bao-cao-video-thu.json" if a.thu else "bao-cao-video.json")
    bao_cao.write_text(json.dumps(bc_out, ensure_ascii=False, indent=1), encoding="utf-8")
    if not a.giu_tam:
        shutil.rmtree(tam, ignore_errors=True)
    return video, bao_cao, bc_out


def main():
    ap = argparse.ArgumentParser(description="Dựng video tập nói 16:9 từ kịch bản noidung.py")
    ap.add_argument("file", help="kịch bản noidung.py")
    ap.add_argument("--thu", action="store_true", help="chỉ dựng 2 phần đầu có lời để xem nhanh")
    ap.add_argument("--ra", default=None, help="thư mục kết quả (mặc định: tap-noi/ cạnh kịch bản)")
    ap.add_argument("--slide", default=None, help="thư mục ảnh slide từ tao_slide_anh.py (mặc định: slide/ cạnh kịch bản)")
    ap.add_argument("--giong", default=None, help="thư mục tệp giọng từng phần <id>.mp3|wav|m4a (mặc định: <ra>/giong)")
    ap.add_argument("--giong-may", default=GIONG_MAC_DINH, help="tên giọng máy của edge-tts (mặc định %s; giọng nam: vi-VN-NamMinhNeural)" % GIONG_MAC_DINH)
    ap.add_argument("--toc-do", default="+0%", help="tốc độ giọng máy, ví dụ -10%% hoặc +5%%")
    ap.add_argument("--lan-thu", type=int, default=4, help="số lần thử lấy giọng máy mỗi phần trước khi báo lỗi (mặc định 4)")
    ap.add_argument("--phut", type=float, default=None, help="tổng số phút của bài cho đồng hồ (mặc định: t1 của phần cuối)")
    ap.add_argument("--bang-mau", default=None)
    ap.add_argument("--font", default=None)
    ap.add_argument("--giu-tam", action="store_true", help="giữ thư mục .tam (đoạn từng phần) để xem")
    ap.add_argument("--khong-kiem", action="store_true")
    ap.add_argument("--cam-toi-da", type=float, default=3.0, help="đoạn câm dài nhất cho phép, giây (mặc định 3)")
    a = ap.parse_args()
    if not re.fullmatch(r"[+-]\d+%", a.toc_do):
        print("LỖI: --toc-do phải dạng +10%% hoặc -10%%")
        sys.exit(1)
    t0 = time.time()
    try:
        try:
            import PIL  # noqa: F401
        except ImportError:
            raise LoiThieu("Thiếu thư viện Pillow. Cài vào đúng Python đang chạy: " + bp.lenh_pip("pillow"))
        m = bp.nap(a.file)
        video, bao_cao, bc = dung(m, a)
    except LoiThieu as e:
        print("LỖI:", e)
        sys.exit(3)
    except LoiMang as e:
        print("LỖI:", e)
        sys.exit(4)
    except bp.LoiPro as e:
        print("LỖI:", e)
        sys.exit(1)
    print("Đã dựng: %s (%.1f giây giọng, %d phần, mất %.0f giây)" % (video, bc["tong_giong_s"], len(bc["phan"]), time.time() - t0))
    if bc.get("bo_qua_fill"):
        giay = bc["tong_ky_vong_s"]
        ke_hoach = (", còn bài dự kiến %g phút theo kịch bản" % bc["phut_ke_hoach"]) if bc.get("phut_ke_hoach") else ""
        print("Lưu ý: video này dài %.0f giây (%d phút %02d giây)%s; %d khối fill (chỗ bạn tự kể) chưa có trong video%s."
              % (giay, giay // 60, round(giay) % 60, ke_hoach, len(bc["bo_qua_fill"]), " (chế độ --thu chỉ dựng 2 phần đầu)" if bc.get("thu") else ""))
    if a.khong_kiem:
        return
    import kiem_video
    loi, cb, ok = kiem_video.kiem(video, bao_cao, a.cam_toi_da)
    kiem_video.in_ket_qua(loi, cb, ok)
    sys.exit(2 if loi else 0)


if __name__ == "__main__":
    main()
