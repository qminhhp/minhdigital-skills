#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chạy cả chuỗi BẢY BƯỚC dựng video bằng một lệnh (video-edit).

  python3 chuoi.py chay <thu-muc-clip> --mau gioi-thieu-san-pham          chạy chuỗi, dừng ở "cổng" khi cần mắt hoặc cần người quyết
  python3 chuoi.py chay <thu-muc-clip> --mau meo-nhanh --thu              chỉ xem trước kế hoạch (không ghi gì, không dựng)
  python3 chuoi.py mau [ma-mau]                                           xem 5 mẫu kế hoạch
  python3 chuoi.py trang-thai <thu-muc-ket-qua>                           xem đang ở bước nào
  python3 chuoi.py chu | xoay | doi-cho | bo-canh | doi-clip | cat | tuy-chon | xac-nhan <thu-muc-ket-qua> ...   sửa phiếu nháp bằng lệnh
  python3 chuoi.py kiem <thu-muc-ket-qua>                                 kiểm lại bản đã dựng

Mã thoát: 0 xong (hoặc xem trước), 1 lỗi thật, 2 sai tham số hoặc thiếu đầu vào, 3 DỪNG Ở CỔNG (không phải lỗi: cần người hoặc trợ lý xem, điền, quyết).
Kết quả ghi vào thư mục kết quả riêng (mặc định ./ket-qua-dung-video/<tên thư mục clip>-<mẫu>), KHÔNG ghi vào thư mục clip.
"""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import os
import shutil
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(os.path.abspath(__file__)).parent))
import chuoi_chung as C  # noqa: E402
from chuoi_chung import Loi  # noqa: E402

SCRIPT = Path(os.path.abspath(__file__))
PY = Path(sys.executable)          # đúng trình Python người dùng đã gọi (kể cả môi trường ảo), không phân giải liên kết
KHUNG = [1080, 1920]
FPS = 30


def L(*phan):
    return C.dong_lenh(PY, SCRIPT, *phan)


# ================================================================== sổ tiến độ, phiếu nháp
def so_moi():
    return {"phien_ban": 1, "tao": C.bay_gio(), "tuy_chon": {}, "buoc": {}, "vong_dung": 0, "nhat_ky": [], "anh_tong_quan": []}


def doc_so(ra, ghi_hong=True):
    """Trả (sổ, ghi_chú). Sổ hỏng: ghi_hong=True thì đổi tên tệp hỏng và làm sổ mới; False (xem trước) thì chỉ báo."""
    p = Path(ra) / "so-tien-do.json"
    if not p.exists():
        return so_moi(), None
    try:
        so = C.doc_json(p)
        if not isinstance(so, dict):
            raise ValueError("không phải bảng")
        for k, v in so_moi().items():
            so.setdefault(k, v)
        return so, None
    except Exception as e:
        if ghi_hong:
            moi = p.with_name("so-tien-do.hong-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
            try:
                os.replace(str(p), str(moi))
            except OSError:
                pass
            return so_moi(), "Sổ tiến độ bị hỏng (%s): đã đổi tên thành %s và lập sổ mới. Phiếu nháp và clip đã đo vẫn dùng lại được." % (e, moi.name)
        return so_moi(), "Sổ tiến độ bị hỏng (%s): xem trước coi như chưa có sổ." % e


# ================================================================== khoá sửa phiếu (nhiều lệnh sửa chạy cùng lúc không đè nhau)
_DANG_GIU = {}


class khoa_sua:
    """Khoá tệp `khoa-sua.json` trong thư mục kết quả. Lệnh sửa phiếu đọc, sửa, ghi trong khoá này.
    Chờ tối đa `cho` giây (hàng đợi ngắn) rồi mới báo bận. Khoá của tiến trình đã chết hoặc quá 120 giây thì bỏ qua.
    Trong cùng một tiến trình khoá có thể vào lại (ghi sổ trong lúc đang giữ khoá)."""

    def __init__(self, ra, cho=30.0):
        self.p = Path(ra) / "khoa-sua.json"
        try:
            self.cho = float(os.environ.get("DV_CHO_KHOA") or cho)       # biến này chỉ để bộ kiểm thử rút ngắn thời gian chờ
        except ValueError:
            self.cho = cho

    def _thu_tao(self):
        try:
            fd = os.open(str(self.p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except OSError:
            return False
        try:
            os.write(fd, ("%d\n" % os.getpid()).encode("ascii"))
        finally:
            os.close(fd)
        return True

    def _la_khoa_chet(self):
        try:
            tuoi = time.time() - self.p.stat().st_mtime
            try:
                pid = int(self.p.read_text(encoding="ascii").strip() or 0)
            except Exception:
                pid = 0
        except OSError:
            return False
        return tuoi > 120 or bool(pid and not _con_song(pid))

    def __enter__(self):
        k = str(self.p)
        if _DANG_GIU.get(k):
            _DANG_GIU[k] += 1
            return self
        han = time.time() + self.cho
        lan_xet = 0.0
        da_vao = self._thu_tao()
        while not da_vao:
            if time.time() - lan_xet > 2.0:
                lan_xet = time.time()
                if self._la_khoa_chet():
                    try:
                        self.p.unlink()
                    except OSError:
                        pass
            if time.time() > han:
                raise Loi("Đang có lệnh sửa phiếu khác ghi vào thư mục này (chờ %d giây vẫn bận). Chạy các lệnh sửa phiếu lần lượt, hoặc chờ rồi chạy lại. "
                          "Nếu chắc chắn không còn lệnh nào đang chạy thì xoá tệp %s." % (self.cho, self.p), 2)
            time.sleep(0.08)
            da_vao = self._thu_tao()
        _DANG_GIU[k] = 1
        return self

    def __exit__(self, *e):
        k = str(self.p)
        n = _DANG_GIU.get(k, 0)
        if n > 1:
            _DANG_GIU[k] = n - 1
            return False
        _DANG_GIU.pop(k, None)
        try:
            self.p.unlink()
        except OSError:
            pass
        return False


def sua_trong_khoa(ham):
    """Gói một lệnh sửa phiếu: giữ khoá từ lúc đọc phiếu tới lúc ghi xong (trừ --thu, chỉ xem, không ghi)."""
    def goi(a):
        if getattr(a, "thu", False):
            return ham(a)
        ra = tim_ra(a.ra)
        with khoa_sua(ra):
            return ham(a)
    goi.__name__ = ham.__name__
    goi.__doc__ = ham.__doc__
    return goi


def luu_so(ra, so, viec=None):
    if viec:
        so["nhat_ky"].append({"gio": C.bay_gio(), "viec": viec})
        del so["nhat_ky"][:-60]
    with khoa_sua(ra):
        C.ghi_json(Path(ra) / "so-tien-do.json", so)


def doc_nhap(ra):
    p = Path(ra) / "phieu-nhap.json"
    if not p.exists():
        raise Loi("Không thấy phieu-nhap.json trong %s. Chưa chạy `chay` lần nào ở thư mục này?" % ra, 2)
    try:
        return C.doc_json(p)
    except Exception as e:
        raise Loi("phieu-nhap.json bị hỏng (%s). Sửa tay hoặc chạy lại `chay` với --lam-lai-phieu." % e, 1)


def luu_nhap(ra, nhap, giu_ban_cu=True):
    p = Path(ra) / "phieu-nhap.json"
    if giu_ban_cu and p.exists():
        try:
            shutil.copyfile(str(p), str(p.with_name("phieu-nhap.truoc.json")))
        except OSError:
            pass
    with khoa_sua(ra):
        C.ghi_json(p, nhap)


def ten_ra(a_ra, thu_muc, ma):
    if a_ra:
        return Path(a_ra).absolute()
    return (Path.cwd() / C.TEN_THU_MUC_RA / ("%s-%s" % (C.an_toan(Path(thu_muc).name), ma))).absolute()


def tim_ra(arg):
    p = Path(arg).absolute()
    if p.is_file():
        p = p.parent
    if not (p / "phieu-nhap.json").exists():
        raise Loi("%s không phải thư mục kết quả của chuỗi (thiếu phieu-nhap.json). Đưa đúng thư mục `--ra` đã dùng ở lệnh chay." % p, 2)
    return p


# ================================================================== in ấn
def tieu_de(s):
    print("\n=== %s ===" % s)


def mo_ta_canh(i, c):
    return 'cảnh %d "%s" (%s)' % (i, c["ten_vai"], Path(c["file"]).name)


def in_bang_canh(canh, info=None):
    info = info or {}
    print("  Cảnh | Vai                      | Clip                          | Cắt từ-đến (giây) | Chữ chính / chữ phụ")
    for i, c in enumerate(canh, 1):
        den = c.get("den")
        if den is None:
            g = info.get(c["file"], {}).get("giay")
            den = g
        cat = "%s-%s" % (("%g" % c.get("tu", 0)), ("%g" % den) if den else "?")
        chu = "%s / %s" % (('"%s"' % c["chu_chinh"]) if c.get("chu_chinh") else "(trống)", ('"%s"' % c["chu_phu"]) if c.get("chu_phu") else "(trống)")
        print("  %-4d | %-24s | %-29s | %-17s | %s" % (i, C.thay_dau(c["ten_vai"], 24), C.thay_dau(Path(c["file"]).name, 29), cat, chu))


def in_bay_buoc(trang_thai):
    tieu_de("BẢY BƯỚC (máy làm phần đo được, cổng dừng ở phần cần mắt hoặc cần người quyết)")
    nhan = [
        "1 Nhìn nguyên liệu (đo clip, lưới khung hình)",
        "2 Tách nhóm, chọn clip và thứ tự",
        "3 Lời nói, kịch bản, phụ đề",
        "4 Viết phiếu (xoay, chữ)",
        "5 Kiểm font rồi dựng",
        "6 Nhìn thành phẩm (kiểm bản xuất, ảnh xem nhanh)",
        "7 Sửa rồi dựng lại cảnh sai",
    ]
    for n, t in zip(nhan, trang_thai):
        print("  %-52s %s" % (n, t))


def trang_thai_bay_buoc(so, nhap, cong, da_dung, kiem):
    t = ["chưa", "chưa", "", "chưa", "chưa", "chưa", ""]
    b = so.get("buoc", {})
    if b.get("do"):
        t[0] = "MÁY xong (%s)" % b["do"].get("ghi", "")
    thu_tu = [x for x in cong if x["ma"] == "thu-tu"]
    t[1] = "CỔNG: chờ người xem lưới ảnh" if thu_tu else ("xong (đã xác nhận thứ tự)" if nhap else "chưa")
    t[2] = "KHÔNG tự động: nghe ra chữ cần Whisper (tuỳ chọn); có sẵn .srt thì đưa --phu-de"
    if nhap:
        chu_xoay = [x for x in cong if x["ma"] in ("xoay", "chu")]
        t[3] = "MÁY lập nháp xong; CỔNG chờ: %s" % ", ".join(x["ten_ngan"] for x in chu_xoay) if chu_xoay else "xong (xoay, chữ đã điền và xác nhận)"
    t[4] = "MÁY xong" if da_dung else "chưa dựng"
    if kiem:
        t[5] = "MÁY kiểm xong: %s; trợ lý còn phải mở ảnh xem nhanh" % kiem.get("tom", "")
    t[6] = "đã dựng lại %d lần sau lần đầu" % max(0, so.get("vong_dung", 0) - 1) if so.get("vong_dung", 0) > 1 else "chưa cần"
    return t


# ================================================================== cổng
def do_chu_canh(nhap, c, font):
    """Trả danh sách lỗi (chuỗi) về độ dài, số dòng, chỗ đặt chữ của một cảnh. Câu nào cũng nêu số đo thật.
    Chữ chính 2 dòng với chữ phụ 1 hoặc 2 dòng KHÔNG còn bị chặn: máy dựng tự đẩy chữ phụ xuống theo chiều cao thật của chữ chính."""
    W, H = nhap.get("khung", KHUNG)
    loi = []
    kq = {}
    ten_khoa = {"chu_chinh": "chữ chính", "chu_phu": "chữ phụ"}
    for khoa in ("chu_chinh", "chu_phu"):
        co, _ = C.co_chu_khoa(W, khoa)
        s = (c.get(khoa) or "").strip()
        if not s:
            continue
        n, w, h = C.do_chu(s, font, W, co)
        kq[khoa] = (n, w, h)
        ten = ten_khoa[khoa]
        if n > 2:
            loi.append("%s dài %d dòng (tối đa 2): rút ngắn còn khoảng %d ký tự hoặc ít hơn (một dòng chứa khoảng %d ký tự). Chữ này do người dùng đưa: hỏi lại họ, đừng tự cắt" % (
                ten, n, 2 * C.ky_tu_moi_dong(s, font, W, co), C.ky_tu_moi_dong(s, font, W, co)))
        if w > W - 40:
            loi.append("%s rộng %d px, khung chỉ chứa %d px (có từ quá dài): đổi từ hoặc rút ngắn" % (ten, w, W - 40))
    if kq:
        vi_tri = C.bo_tri_chu(H, kq.get("chu_chinh", (0, 0, 0))[2] or None, kq.get("chu_phu", (0, 0, 0))[2] or None)
        gioi_han = H * 0.72        # dưới mốc này là chỗ của phụ đề (đặt ở 74% chiều cao)
        for khoa in ("chu_chinh", "chu_phu"):
            if khoa not in kq:
                continue
            tren = vi_tri[khoa] - kq[khoa][2] / 2.0
            duoi = vi_tri[khoa] + kq[khoa][2] / 2.0
            if tren < 0 or duoi > gioi_han:
                n1, n2 = kq.get("chu_chinh", (0,))[0], kq.get("chu_phu", (0,))[0]
                loi.append("chữ chính %d dòng và chữ phụ %d dòng không đủ chỗ trong khung cao %d px (%s chiếm từ %d đến %d px, vùng chữ chỉ từ 0 đến %d px): rút chữ phụ còn 1 dòng, tối đa khoảng %d ký tự. Chữ này do người dùng đưa: hỏi lại họ, đừng tự bỏ" % (
                    n1, n2, H, ten_khoa[khoa], tren, duoi, gioi_han,
                    C.ky_tu_moi_dong((c.get("chu_phu") or "x"), font, W, C.co_chu_khoa(W, "chu_phu")[0])))
                break
    return loi


def cac_cong(nhap, so, kiem_do_chu=True):
    """Danh sách cổng còn đóng. Mỗi cổng: ma, ten_ngan, noi_dung (dòng), lenh (dòng)."""
    ra = Path(so.get("ra", "."))
    cong = []
    canh = nhap["canh"]
    anh = so.get("anh_tong_quan", [])
    # cổng 1: thứ tự
    if not nhap.get("da_xac_nhan_thu_tu"):
        cong.append({"ma": "thu-tu", "ten_ngan": "thứ tự và clip lạc đề",
                     "noi_dung": ["Máy xếp clip vào vai theo %s. Máy KHÔNG biết clip nào lạc đề hay cảnh nào nên mở, nên cần người hoặc trợ lý nhìn." % nhap.get("cach_xep_clip", "thứ tự tệp"),
                                  "Mở và ĐỌC ảnh lưới (bằng công cụ đọc ảnh): " + ("; ".join('"%s"' % p for p in anh) if anh else "(chưa có ảnh lưới)"),
                                  "Mỗi hàng là một clip, 6 khung đầu (đủ để biết chủ đề). Bảng máy đã xếp ở phần \"Kế hoạch\" phía trên: mỗi vai một clip.",
                                  "Đúng thứ tự, không clip nào lạc đề thì xác nhận. Sai thì dùng doi-cho, doi-clip hoặc bo-canh rồi xác nhận."],
                     "lenh": ["Xác nhận: " + L("xac-nhan", ra, "--thu-tu"),
                              "Đổi chỗ hai cảnh: " + L("doi-cho", ra, "<cảnh A>", "<cảnh B>"),
                              "Đặt clip khác vào một cảnh: " + L("doi-clip", ra, "<cảnh>", "<tên clip>"),
                              "Bỏ một cảnh: " + L("bo-canh", ra, "<cảnh>")]})
    # cổng 2: xoay
    chua_xoay = [(i, c) for i, c in enumerate(canh, 1) if not c.get("xoay_xac_nhan")]
    if chua_xoay:
        cong.append({"ma": "xoay", "ten_ngan": "chiều xoay",
                     "noi_dung": ["Máy KHÔNG đoán chiều xoay (phải nhìn). Nhìn ảnh lưới ở trên: hình trong mỗi clip đã đứng thẳng chưa (người, vật đứng, chữ không nằm ngang)?",
                                  "Cảnh chưa xác nhận xoay: " + ", ".join('%d (%s)' % (i, Path(c["file"]).name) for i, c in chua_xoay),
                                  "Giá trị xoay: khong (giữ nguyên) | phai (xoay 90 độ theo chiều kim đồng hồ: dùng khi đỉnh đầu người đang chỉ sang TRÁI) | trai (ngược chiều kim đồng hồ: đỉnh đầu chỉ sang PHẢI) | 180 (lộn ngược).",
                                  "Clip có cờ xoay trong tệp thì ffmpeg đã tự xoay, thường để khong."],
                     "lenh": ["Hình đứng thẳng hết: " + L("xac-nhan", ra, "--xoay-dung-het"),
                              "Clip nào nghiêng: " + L("xoay", ra, "<số cảnh hoặc tên clip>", "<khong|trai|phai|180>") + "   (đặt xong là tính đã xác nhận cảnh đó)"]})
    # cổng 3: chữ
    van_de = []
    font = None
    if kiem_do_chu:
        try:
            font = C.tim_font(nhap.get("font"))
        except Loi:
            font = None
    for i, c in enumerate(canh, 1):
        for khoa, ten, ycau, bo in (("chu_chinh", "chữ chính", c.get("yeu_cau_chu_chinh"), c.get("bo_chu_chinh")),
                                    ("chu_phu", "chữ phụ", c.get("yeu_cau_chu_phu"), c.get("bo_chu_phu"))):
            s = (c.get(khoa) or "").strip()
            goi_y = c.get("goi_y_" + khoa, "")
            if C.la_chu_giu_cho(s, goi_y):
                van_de.append((i, c, "%s còn là chữ gợi ý hoặc chữ giữ chỗ (%r): thay bằng chữ thật, hoặc xoá" % (ten, s)))
            elif not s and ycau == "bat-buoc" and not bo:
                van_de.append((i, c, "%s chưa viết. Gợi ý: %s" % (ten, goi_y)))
        if font and not any(x[0] == i for x in van_de):
            for m in do_chu_canh(nhap, c, font):
                van_de.append((i, c, m))
    if van_de:
        dong = []
        for i, c, m in van_de:
            dong.append("  %s: %s" % (mo_ta_canh(i, c), m))
        cong.append({"ma": "chu", "ten_ngan": "chữ lên hình",
                     "noi_dung": ["Máy KHÔNG tự bịa chữ. Chữ lên hình do người dùng đưa; chưa có thì hỏi họ (một câu hỏi gom đủ các cảnh dưới đây), rồi đặt bằng lệnh `chu`.",
                                  "Chữ phải khớp ĐÚNG cái đang thấy trong cảnh đó (nhìn ảnh lưới của clip), không viết theo thứ tự khi chưa nhìn hình."] + dong,
                     "lenh": ["Đặt chữ cho một cảnh: " + L("chu", ra, "<số cảnh>", "--chinh", "<chữ chính>", "--phu", "<chữ phụ, bỏ được>"),
                              "Cảnh cố ý không có chữ chính: " + L("chu", ra, "<số cảnh>", "--bo-chinh")]})
    return cong


def in_cong(cong, lenh_tiep):
    tieu_de("DỪNG Ở CỔNG (không phải lỗi): cần người hoặc trợ lý xem, điền, quyết rồi chạy tiếp")
    for k, g in enumerate(cong, 1):
        print("\nCỔNG %d/%d: %s" % (k, len(cong), g["ten_ngan"].upper()))
        for d in g["noi_dung"]:
            print("  " + d)
        for d in g["lenh"]:
            print("  Lệnh: " + d)
    print("\nLàm hết các cổng trên (lệnh `chu`, `xoay`, `xac-nhan`...), rồi chạy lại ĐÚNG lệnh cũ, máy làm tiếp từ chỗ dở:")
    print("Bước tiếp: " + lenh_tiep)


# ================================================================== phiếu cho dung.py
def tao_phieu_dung(nhap):
    p = {"ra": nhap.get("ra_video", "video.mp4"), "khung": nhap.get("khung", KHUNG), "fps": nhap.get("fps", FPS),
         "kieu_nen": nhap.get("kieu_nen", "mo"), "canh": []}
    if nhap.get("font"):
        p["font"] = nhap["font"]
    nh = nhap.get("nhac") or {}
    if nh.get("file"):
        p["nhac"] = {"file": nh["file"], "am_luong": nh.get("am_luong", 0.15)}
    if nhap.get("phu_de"):
        p["phu_de"] = nhap["phu_de"]
    for c in nhap["canh"]:
        d = {"file": c["file"], "tu": c.get("tu", 0), "xoay": c.get("xoay", "khong"), "giu_tieng": bool(c.get("giu_tieng", True))}
        if c.get("den") is not None:
            d["den"] = c["den"]
        if (c.get("chu_chinh") or "").strip():
            d["chu_chinh"] = c["chu_chinh"].strip()
        if (c.get("chu_phu") or "").strip():
            d["chu_phu"] = c["chu_phu"].strip()
        p["canh"].append(d)
    return p


# ================================================================== bước 1: đo và lưới
def buoc_do(ra, clips, in_ra=True):
    """Đo từng clip, làm lưới khung hình. Làm tiếp: clip đã đo và lưới còn nguyên thì bỏ qua. Trả (info theo đường dẫn, lỗi theo đường dẫn, số đã có sẵn)."""
    ra = Path(ra)
    cache = C.tai_do_cache(ra)
    info, loi = {}, {}
    da_co = 0
    for k, clip in enumerate(clips, 1):
        khoa = C.khoa_tep(clip)
        e = cache.get(str(clip))
        if e and e.get("khoa") == khoa and e["info"].get("luoi") and (ra / "luoi" / e["info"]["luoi"]).exists():
            info[str(clip)] = e["info"]
            da_co += 1
            continue
        if in_ra:
            print("  đo clip %d/%d: %s" % (k, len(clips), clip.name), flush=True)
        t = C.doc_thong_so(clip)
        if t.get("loi"):
            loi[str(clip)] = t["loi"]
            continue
        ten = "%02d-%s.jpg" % (k, C.an_toan(clip.stem))
        ok, err, hang = C.lam_luoi(clip, ra / "luoi" / ten, t["giay"])
        if not ok:
            loi[str(clip)] = "không làm được lưới khung hình: " + err.strip()[-150:]
            continue
        t.update(C.phan_tich_luoi(ra / "luoi" / ten, hang))
        t["luoi"], t["hang"] = ten, hang
        if t["co_tieng"]:
            t["am_luong"] = C.do_am_luong(clip)
        info[str(clip)] = t
        cache[str(clip)] = {"khoa": khoa, "info": t}
        C.ghi_json(ra / "do-clip.json", cache)       # ghi từng clip: bị cắt giữa chừng thì lần sau làm tiếp
    return info, loi, da_co


def in_clip(clips, info, loi):
    print("  Clip | Tên                           | Giây | Khung hiển thị | FPS | Tiếng | Nhận xét của máy")
    for k, c in enumerate(clips, 1):
        if str(c) in loi:
            print("  %-4d | %-29s | KHÔNG ĐỌC ĐƯỢC: %s" % (k, C.thay_dau(c.name, 29), loi[str(c)]))
            continue
        i = info.get(str(c))
        if not i:
            print("  %-4d | %-29s | (chưa đo)" % (k, C.thay_dau(c.name, 29)))
            continue
        nx = "; ".join(t for _, t in C.nhan_xet_clip(i)) or "không thấy gì lạ"
        tieng = "có" if i["co_tieng"] else "câm"
        print("  %-4d | %-29s | %-4.1f | %-14s | %-3g | %-5s | %s" % (k, C.thay_dau(c.name, 29), i["giay"], "%dx%d" % (i["hien_rong"], i["hien_cao"]), i["fps"], tieng, nx))


# ================================================================== lập phiếu nháp
def lap_nhap(a, thu_muc, ra, mau, clips, info, gan, cach):
    canh_xep, ghi, thua, vai_bo = C.xep_clip_vao_vai(mau, clips, gan)
    canh = C.tao_canh_nhap(canh_xep, info)
    nh = mau.get("nhac", {})
    nhap = {"phien_ban": 1, "mau": mau["ma"], "ten_mau": mau["ten"], "thu_muc_clip": str(thu_muc), "cach_xep_clip": cach,
            "ra_video": "video.mp4", "khung": KHUNG, "fps": FPS, "kieu_nen": "mo", "font": a.font or None,
            "nhac": {"file": None, "am_luong": nh.get("am_luong", 0.15) or 0.15, "che_do_mau": nh.get("che_do", "nen"), "ghi_chu_mau": nh.get("ghi_chu", "")},
            "phu_de": None, "da_xac_nhan_thu_tu": False, "canh": canh, "ghi_chu_xep": ghi, "clip_thua": [str(p) for p in thua]}
    return nhap


def ap_tuy_chon(a, nhap):
    """Áp --nhac, --am-luong, --phu-de, --font vào phiếu nháp. Trả danh sách ghi chú."""
    ghi = []
    if getattr(a, "nhac", None):
        p = Path(a.nhac).absolute()
        if not p.is_file():
            raise Loi("Không thấy tệp nhạc: %s" % p, 2)
        nhap["nhac"]["file"] = str(p)
    if getattr(a, "am_luong", None) is not None:
        if not 0 <= a.am_luong <= 1:
            raise Loi("--am-luong phải từ 0 đến 1 (gợi ý 0.05 đến 0.15).", 2)
        nhap["nhac"]["am_luong"] = a.am_luong
    if getattr(a, "phu_de", None):
        p = Path(a.phu_de).absolute()
        if not p.is_file():
            raise Loi("Không thấy tệp phụ đề .srt: %s" % p, 2)
        nhap["phu_de"] = str(p)
    if getattr(a, "font", None):
        p = Path(a.font).absolute()
        if not p.is_file():
            raise Loi("Không thấy tệp font: %s" % p, 2)
        nhap["font"] = str(p)
    che = nhap["nhac"].get("che_do_mau")
    if not nhap["nhac"].get("file"):
        if che in ("nen", "nho", "rat-nho"):
            ghi.append("Mẫu '%s' gợi ý có nhạc nền (%s) nhưng chưa đưa --nhac: dựng KHÔNG nhạc." % (nhap["mau"], nhap["nhac"].get("ghi_chu_mau", "")))
    elif che == "khong":
        ghi.append("Mẫu '%s' gợi ý KHÔNG dùng nhạc, nhưng bạn đưa --nhac: máy vẫn dùng. Muốn bỏ: dùng lệnh tuy-chon --khong-nhac." % nhap["mau"])
    return ghi


# ================================================================== bước dựng, kiểm, xem nhanh
def thoi_diem_canh(ra, nhap):
    """Mốc bắt đầu và độ dài từng cảnh, đọc từ các tệp .tam-dung/canhNN.mp4 máy dựng đã làm. Thiếu thì dùng độ dài trong phiếu."""
    ra = Path(ra)
    ds = []
    t = 0.0
    for i, c in enumerate(nhap["canh"], 1):
        f = ra / ".tam-dung" / ("canh%02d.mp4" % i)
        dai = None
        if f.exists():
            inf = C.doc_thong_so(f)
            if not inf.get("loi"):
                dai = inf["giay"]
        if dai is None:
            dai = float(c.get("den") or 0) - float(c.get("tu") or 0)
        ds.append((t, dai))
        t += dai
    return ds


def canh_chua(moc, a, b):
    ra = []
    for i, (t0, d) in enumerate(moc):
        lo, hi = max(a, t0), min(b, t0 + d)
        if hi - lo > 0.2:
            ra.append(i)
    return ra


CAU_KHONG_TIENG = "video không có tiếng (mọi clip đều câm, không có nhạc)"


def kiem_ban_xuat(ra, nhap, so, han=300):
    """Kiểm bản xuất. Trả (items, ảnh xem nhanh). item = (kết quả, tên, chi tiết). Kết quả: ĐẠT | CHƯA ĐẠT | CẢNH BÁO."""
    from PIL import Image, ImageDraw
    ra = Path(ra)
    items = []
    video = ra / nhap.get("ra_video", "video.mp4")
    canh = nhap["canh"]
    moc = thoi_diem_canh(ra, nhap)
    tong_ky_vong = sum(d for _, d in moc)

    def them(kq, ten, ct=""):
        items.append((kq, ten, ct))
    if not video.exists():
        them("CHƯA ĐẠT", "Có tệp video", "không thấy %s" % video.name)
        return items, None
    inf = C.doc_thong_so(video)
    if inf.get("loi"):
        them("CHƯA ĐẠT", "Mở được video", inf["loi"])
        return items, None
    them("ĐẠT", "Có tệp video", "%s, %.1f giây" % (video.name, inf["giay"]))
    # định dạng
    loi = []
    if (inf["hien_rong"], inf["hien_cao"]) != tuple(nhap.get("khung", KHUNG)):
        loi.append("khung %dx%d, cần %dx%d" % (inf["hien_rong"], inf["hien_cao"], nhap.get("khung", KHUNG)[0], nhap.get("khung", KHUNG)[1]))
    if inf["codec"] != "h264":
        loi.append("codec hình %s, cần h264" % inf["codec"])
    if inf["pix_fmt"] != "yuv420p":
        loi.append("pix_fmt %s, cần yuv420p" % inf["pix_fmt"])
    if abs(inf["fps"] - nhap.get("fps", FPS)) > 0.6:
        loi.append("%g khung/giây, cần %d" % (inf["fps"], nhap.get("fps", FPS)))
    if not inf["co_tieng"]:
        loi.append("không có đường tiếng")
    them("CHƯA ĐẠT" if loi else "ĐẠT", "Định dạng chuẩn (1080x1920, H.264, yuv420p, 30 khung/giây, có đường tiếng)", "; ".join(loi))
    # thời lượng
    lech = abs(inf["giay"] - tong_ky_vong)
    them("CHƯA ĐẠT" if lech > 0.6 else "ĐẠT", "Độ dài khớp tổng các cảnh", "video %.1f giây, tổng cảnh %.1f giây" % (inf["giay"], tong_ky_vong) if lech > 0.6 else "")
    # đen, im lặng, âm lượng: MỘT lệnh ffmpeg
    rc, out, err = C.chay(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "blackdetect=d=0.5:pix_th=0.10",
                           "-af", "silencedetect=noise=-50dB:d=1.5,volumedetect", "-f", "null", "-"], han=han)
    import re
    den = []
    for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)", err):
        den.append((float(m.group(1)), float(m.group(2))))
    loi_den = []
    for a_, b_ in den:
        if b_ - a_ >= 0.8:
            cs = canh_chua(moc, a_, b_)
            ten = "; ".join(mo_ta_canh(i + 1, canh[i]) for i in cs) or "ngoài các cảnh"
            loi_den.append("khung đen từ giây %.1f đến %.1f (%s)" % (a_, b_, ten))
    if rc != 0 and not den and "mean_volume" not in err:
        them("CHƯA ĐẠT", "Không có khung đen", "ffmpeg không đọc được video để dò (mã %d)" % rc)
    else:
        them("CHƯA ĐẠT" if loi_den else "ĐẠT", "Không có khung đen (từ 0,8 giây trở lên)", " | ".join(loi_den))
    m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf)\s*dB", err)
    tb = None if not m else (-91.0 if m.group(1) == "-inf" else float(m.group(1)))
    mong_tieng = bool((nhap.get("nhac") or {}).get("file"))
    cs_tieng = []
    cache_do = C.tai_do_cache(ra)
    for i, c in enumerate(canh):
        inf_clip = (cache_do.get(str(Path(c["file"]))) or {}).get("info")
        co = bool(mong_tieng or (c.get("giu_tieng", True) and inf_clip and inf_clip.get("co_tieng") and (inf_clip.get("am_luong") or -91) > -50))
        cs_tieng.append(co)
    if tb is None:
        them("CHƯA ĐẠT", "Có tiếng, không mất tiếng", "không đo được âm lượng")
    elif any(cs_tieng) and tb < -55:
        them("CHƯA ĐẠT", "Có tiếng, không mất tiếng", "âm lượng trung bình %.0f dB: gần như im, trong khi clip hoặc nhạc có tiếng (mất tiếng khi ghép?)" % tb)
    else:
        ct = "âm lượng trung bình %.0f dB" % tb if any(cs_tieng) else (CAU_KHONG_TIENG + ": đường tiếng AAC im lặng, đúng với phiếu (phiếu không có nguồn tiếng nào)")
        them("ĐẠT", "Có tiếng, không mất tiếng", ct)
    im_lang = []
    mo = None
    for mm in re.finditer(r"silence_start:\s*(-?[\d.]+)|silence_end:\s*(-?[\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", err):
        if mm.group(1):
            mo = float(mm.group(1))
        elif mo is not None:
            im_lang.append((mo, float(mm.group(2))))
            mo = None
    if mo is not None:
        im_lang.append((mo, inf["giay"]))
    canh_im = []
    for a_, b_ in im_lang:
        for i in canh_chua(moc, a_, b_):
            if cs_tieng[i]:
                canh_im.append("%s: im lặng từ giây %.1f đến %.1f" % (mo_ta_canh(i + 1, canh[i]), a_, b_))
    if canh_im:
        them("CẢNH BÁO", "Không có đoạn im dài bất thường trong cảnh có tiếng", " | ".join(canh_im))
    # khung từng cảnh: chữ chính và chữ phụ (so với hình chữ máy dựng đã vẽ), ảnh xem nhanh
    tam = Path(tempfile.mkdtemp(prefix="dv_kiem_", dir=str(ra)))
    anh = []
    ket = {"chu_chinh": {"loi": [], "ok": 0, "so": 0}, "chu_phu": {"loi": [], "ok": 0, "so": 0}}
    chua_chac = []
    try:
        W, H = nhap.get("khung", KHUNG)
        font = None
        try:
            font = C.tim_font(nhap.get("font"))
        except Loi:
            font = None
        for i, c in enumerate(canh):
            t0, d = moc[i]
            t = t0 + d / 2.0
            jp = tam / ("c%02d.jpg" % (i + 1))
            rc2, o2, e2 = C.ff(["-ss", "%.2f" % t, "-i", video, "-frames:v", 1, "-q:v", 2, "-pix_fmt", "yuvj420p", jp], han=60)
            if rc2 or not jp.exists():
                ket["chu_chinh"]["loi"].append("%s: không lấy được khung hình" % mo_ta_canh(i + 1, c))
                anh.append(None)
                continue
            im = Image.open(str(jp)).convert("RGB")
            anh.append(im.resize((270, 480), Image.LANCZOS))
            cao = {}
            cac_chu = [k for k in ("chu_chinh", "chu_phu") if (c.get(k) or "").strip()]
            if not cac_chu:
                continue
            if font is None or im.size != (W, H):
                for k in cac_chu:
                    ket[k]["so"] += 1
                    chua_chac.append("%s: không so được chữ (%s)" % (mo_ta_canh(i + 1, c), "không tìm thấy font" if font is None else "khung hình %dx%d khác %dx%d" % (im.size[0], im.size[1], W, H)))
                continue
            png = {}
            for k in cac_chu:
                co, mau = C.co_chu_khoa(W, k)
                png[k] = tam / ("t%02d_%s.png" % (i + 1, k))
                cao[k] = C.nap_dung().ve_chu_png(c[k].strip(), font, int(W * 0.8), co, str(png[k]), mau=mau)
            vt = C.bo_tri_chu(H, cao.get("chu_chinh", (0, 0))[1] or None, cao.get("chu_phu", (0, 0))[1] or None)
            for k in cac_chu:
                ket[k]["so"] += 1
                ten = "chữ chính" if k == "chu_chinh" else "chữ phụ"
                rong, cao_k = cao[k]
                x0 = int((W - rong) / 2)
                y0 = int(vt[k] - cao_k / 2.0)
                if x0 < 8 or x0 + rong > W - 8 or y0 < 0:
                    ket[k]["loi"].append('%s: %s "%s" tràn mép khung (đo bằng font: rộng %d px, khung %d px, hộp chữ từ x=%d đến x=%d)' % (
                        mo_ta_canh(i + 1, c), ten, c[k], rong, W, x0, x0 + rong))
                    continue
                f, o, nf, no = C.khop_chu(im, png[k], x0, y0, C.co_chu_khoa(W, k)[1])
                if nf < 60 or no < 60:
                    chua_chac.append("%s: %s quá nhỏ để so với khung hình, cần mắt" % (mo_ta_canh(i + 1, c), ten))
                elif f >= 0.85 and o >= 0.85:
                    ket[k]["ok"] += 1
                elif f < 0.5 or o < 0.5:
                    ket[k]["loi"].append('%s: %s "%s" không thấy trên khung hình (khớp màu chữ %d%%, khớp viền đen %d%% ở đúng chỗ máy dựng đặt chữ)' % (
                        mo_ta_canh(i + 1, c), ten, c[k], round(f * 100), round(o * 100)))
                else:
                    chua_chac.append('%s: %s "%s" chỉ khớp một phần (màu chữ %d%%, viền đen %d%%)' % (mo_ta_canh(i + 1, c), ten, c[k], round(f * 100), round(o * 100)))
        for k, ten, mau_ten in (("chu_chinh", "Chữ chính", "vàng"), ("chu_phu", "Chữ phụ", "trắng")):
            kk = ket[k]
            tieu = "%s (%s) hiện trên hình, không tràn mép" % (ten, mau_ten)
            if kk["loi"]:
                them("CHƯA ĐẠT", tieu, " | ".join(kk["loi"]))
            elif kk["ok"]:
                them("ĐẠT", tieu, "%d cảnh có %s, so với hình chữ máy dựng vẽ: khớp" % (kk["ok"], ten.lower()))
            elif k == "chu_chinh":
                them("ĐẠT", tieu, "không có cảnh nào đặt chữ chính")
        if chua_chac:
            them("CẢNH BÁO", "Chữ lên hình: KHÔNG CHẮC, cần mắt", " | ".join(chua_chac) + ". Mở ảnh xem nhanh nhìn tận mắt (đây không phải lỗi dựng)")
        # ảnh xem nhanh có nhãn
        f1, f2 = C.font_nhan(17), C.font_nhan(14)
        o_w, o_h, nhan_cao = 270, 480, 52
        cot = min(6, max(1, len(canh)))
        hang = (len(canh) + cot - 1) // cot
        sheet = Image.new("RGB", (cot * (o_w + 8) + 8, hang * (o_h + nhan_cao + 8) + 8), (28, 28, 32))
        d = ImageDraw.Draw(sheet)
        for i, c in enumerate(canh):
            x = 8 + (i % cot) * (o_w + 8)
            y = 8 + (i // cot) * (o_h + nhan_cao + 8)
            if anh[i] is not None:
                sheet.paste(anh[i].resize((o_w, o_h)), (x, y))
            d.text((x, y + o_h + 4), "Cảnh %d: %s" % (i + 1, c["ten_vai"]), font=f1, fill=(240, 240, 240))
            d.text((x, y + o_h + 28), "%s | %.1f giây" % (C.thay_dau(Path(c["file"]).name, 24), moc[i][1]), font=f2, fill=(180, 180, 190))
        tep_anh = ra / "anh-xem-nhanh.jpg"
        sheet.save(str(tep_anh), quality=85)
    finally:
        shutil.rmtree(str(tam), ignore_errors=True)
    them("ĐẠT" if tep_anh.exists() else "CHƯA ĐẠT", "Có ảnh xem nhanh từng cảnh (mỗi cảnh một khung giữa cảnh, có nhãn vai)", tep_anh.name)
    return items, tep_anh


def buoc_dung(ra, nhap, so, han):
    """Dựng bằng dung.py (máy dựng chính). Có hạn giờ; bị cắt thì chạy lại đúng lệnh cũ."""
    ra = Path(ra)
    phieu = tao_phieu_dung(nhap)
    C.ghi_json(ra / "phieu.json", phieu)
    font = C.tim_font(nhap.get("font"))
    if C.font_thieu_dau(font):
        raise Loi("Font %s thiếu dấu tiếng Việt (chữ sẽ ra ô vuông). Đưa font khác: %s" % (font, L("tuy-chon", ra, "--font", "<đường dẫn font>")), 1)
    if (ra / "thu-font.png").exists():
        pass
    khoa = C.khoa_dung(phieu, nhap)
    t0 = time.time()
    print("  dựng %d cảnh bằng dung.py (hạn %d giây)..." % (len(nhap["canh"]), han), flush=True)
    rc, cuoi = C.chay_phat([PY, "-B", C.SC / "dung.py", ra / "phieu.json"], han, cwd=str(ra), env=C.moi_truong_con())
    if rc == 124:
        raise Loi("Quá hạn %d giây khi dựng. Chạy lại ĐÚNG lệnh cũ (máy làm tiếp, đo clip và lưới đã xong không làm lại). Vẫn quá hạn thì thêm --han với số giây lớn hơn, hoặc cắt clip ngắn lại." % han, 1)
    if rc != 0 or not (ra / nhap.get("ra_video", "video.mp4")).exists():
        raise Loi("Dựng lỗi (mã %s). Mấy dòng cuối của dung.py:\n%s" % (rc, "\n".join(cuoi[-12:])), 1)
    giay = round(time.time() - t0, 1)
    truoc = (so.get("buoc", {}).get("dung") or {}).get("khoa")
    if truoc and truoc != khoa:
        so["vong_dung"] = so.get("vong_dung", 1) + 1
    elif not truoc:
        so["vong_dung"] = max(1, so.get("vong_dung", 0) + 1)
    so["buoc"]["dung"] = {"khoa": khoa, "gio": C.bay_gio(), "giay": giay}
    so["buoc"].pop("kiem", None)
    luu_so(ra, so, "đã dựng (%.1f giây)" % giay)
    return khoa


def khoi_dan(ra, nhap, so, items, tep_anh):
    """Khối trợ lý phải dán nguyên cho người dùng."""
    video = Path(ra) / nhap.get("ra_video", "video.mp4")
    inf = C.doc_thong_so(video) if video.exists() else {}
    d = sum(1 for k, _, _ in items if k == "ĐẠT")
    h = sum(1 for k, _, _ in items if k == "CHƯA ĐẠT")
    cb = sum(1 for k, _, _ in items if k == "CẢNH BÁO")
    print("\n=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    print("Video: %s" % video)
    print("Mẫu kế hoạch: %s. Độ dài %.1f giây, khung %dx%d." % (nhap["ten_mau"], inf.get("giay", 0), inf.get("hien_rong", 0), inf.get("hien_cao", 0)))
    if tep_anh:
        print("Ảnh xem nhanh (mỗi cảnh một khung): %s" % tep_anh)
    print("Các cảnh:")
    for i, c in enumerate(nhap["canh"], 1):
        chu = []
        if (c.get("chu_chinh") or "").strip():
            chu.append('chữ chính "%s"' % c["chu_chinh"].strip())
        if (c.get("chu_phu") or "").strip():
            chu.append('chữ phụ "%s"' % c["chu_phu"].strip())
        g = float(c.get("den") or 0) - float(c.get("tu") or 0)
        print("  %d. %s: %s, %s%s" % (i, c["ten_vai"], Path(c["file"]).name, ("%.1f giây" % g) if g > 0 else "cả clip", (", " + ", ".join(chu)) if chu else ", không chữ"))
    print("Máy kiểm bản xuất: %d ĐẠT, %d CHƯA ĐẠT, %d CẢNH BÁO." % (d, h, cb))
    for k, ten, ct in items:
        if k != "ĐẠT":
            print("  %s: %s%s" % (k, ten, (" (" + ct + ")") if ct else ""))
    if any(CAU_KHONG_TIENG in ct for k, _, ct in items):
        print("Lưu ý: %s. Báo người dùng điều này; muốn có tiếng thì thêm nhạc nền: %s" % (CAU_KHONG_TIENG, L("tuy-chon", ra, "--nhac", "<tệp nhạc>")))
    if so.get("vong_dung", 1) > 3:
        print("Lưu ý: đã dựng lại %d lần sau lần đầu (luật của skill: tối đa 2 vòng sửa)." % (so["vong_dung"] - 1))
    print("Máy KHÔNG nhìn được: hình có đúng chủ đề, chữ có đúng ý nghĩa, chiều xoay (đã do người hoặc trợ lý xác nhận ở cổng).")
    print("Việc còn lại của trợ lý: mở ảnh xem nhanh, nhìn từng ô, nói thật điều thấy (chữ đủ dấu, không tràn, đúng vai cảnh), rồi hỏi người dùng sửa gì hoặc đăng.")
    print("=== HẾT KHỐI ===")



# ================================================================== khoá chống hai lệnh chay cùng một thư mục kết quả
def _con_song(pid):
    try:
        pid = int(pid)
    except Exception:
        return False
    if pid == os.getpid():
        return True
    if os.name == "nt":
        rc, out, err = C.chay(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], han=30)
        return str(pid) in out
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def khoa_chay_vao(ra):
    p = Path(ra) / "khoa-chay.json"
    if p.exists():
        try:
            k = C.doc_json(p)
        except Exception:
            k = {}
        tuoi = time.time() - p.stat().st_mtime
        if _con_song(k.get("pid")) and tuoi < 6 * 3600:
            raise Loi("Đang có một lệnh chay khác làm việc trong thư mục này (PID %s, từ %s). Hai lệnh cùng ghi một sổ sẽ làm mất dữ liệu: chờ lệnh kia xong. "
                      "Nếu chắc chắn nó đã chết thì xoá tệp %s rồi chạy lại." % (k.get("pid"), k.get("gio"), p), 2)
    C.ghi_json(p, {"pid": os.getpid(), "gio": C.bay_gio()})


def khoa_chay_ra(ra):
    try:
        p = Path(ra) / "khoa-chay.json"
        if p.exists() and C.doc_json(p).get("pid") == os.getpid():
            p.unlink()
    except Exception:
        pass


# ================================================================== lệnh: chay
def gom_clip(a, thu_muc):
    """Danh sách clip theo thứ tự ưu tiên: --clip, rồi --danh-sach, rồi quét thư mục. Trả (clips, cách)."""
    if a.clip:
        ra = []
        for s in a.clip:
            p = Path(s)
            p = (p if p.is_absolute() else Path(thu_muc) / s).absolute()
            if not p.is_file():
                raise Loi("Không thấy clip trong --clip: %s" % p, 2)
            ra.append(p)
        return ra, "danh sách --clip của bạn"
    if a.danh_sach:
        ds = Path(a.danh_sach).absolute()
        if not ds.is_file():
            raise Loi("Không thấy tệp danh sách: %s" % ds, 2)
        ra, thieu = [], []
        for n, p in C.doc_danh_sach(ds, thu_muc):
            if p.is_file():
                ra.append(p.absolute())
            else:
                thieu.append("dòng %d: %s" % (n, p))
        if thieu:
            raise Loi("Danh sách có clip không tồn tại (máy không lặng lẽ bỏ qua):\n  " + "\n  ".join(thieu), 2)
        return ra, "danh sách trong %s" % ds.name
    ra = C.quet_clip(thu_muc, a.de_quy)
    return ra, "thứ tự tên tệp"


def doc_gan(a, thu_muc):
    gan = {}
    for g in a.gan or []:
        for phan in g.split(","):
            if not phan.strip():
                continue
            if "=" not in phan:
                raise Loi("--gan phải dạng vai=clip (ví dụ --gan mo=01.mp4). Sai ở: %s" % phan, 2)
            vai, ten = phan.split("=", 1)
            p = Path(ten.strip())
            p = (p if p.is_absolute() else Path(thu_muc) / ten.strip()).absolute()
            if not p.is_file():
                raise Loi("Không thấy clip trong --gan: %s" % p, 2)
            gan[vai.strip()] = p
    return gan


def kiem_dau_vao(a):
    if not C.co_ffmpeg():
        raise Loi(C.thieu_ffmpeg_msg(), 2)
    C.nap_dung()


def lenh_tiep_chay(thu_muc, ra, ma):
    return L("chay", Path(thu_muc), "--mau", ma, "--ra", Path(ra))


def lenh_chay(a):
    thu_muc = Path(a.thu_muc).absolute()
    if not thu_muc.is_dir():
        raise Loi("Không thấy thư mục clip: %s" % thu_muc, 2)
    if a.thu:
        return xem_truoc(a, thu_muc)
    kiem_dau_vao(a)
    ma = a.mau
    ra = None
    if a.ra:
        ra = Path(a.ra).absolute()
    if not ma and ra and (ra / "phieu-nhap.json").exists():
        ma = doc_nhap(ra)["mau"]
    if not ma:
        in_ds_mau()
        raise Loi("Chưa chọn mẫu kế hoạch. Thêm --mau <mã> (một trong các mẫu ở trên) vào lệnh chay.", 2)
    mau = C.tai_mau(ma)
    ra = ra or ten_ra(None, thu_muc, ma)
    if ra == thu_muc:
        raise Loi("Thư mục kết quả không được trùng thư mục clip nguồn.", 2)
    ra.mkdir(parents=True, exist_ok=True)
    khoa_chay_vao(ra)
    try:
        return _chay_chinh(a, thu_muc, ra, mau)
    finally:
        khoa_chay_ra(ra)


def _chay_chinh(a, thu_muc, ra, mau):
    so, ghi_so = doc_so(ra)
    if ghi_so:
        print("CHÚ Ý: " + ghi_so)
    so["ra"] = str(ra)
    han = a.han or 1800
    print("Thư mục kết quả: %s" % ra)
    print("Mẫu: %s (%s)" % (mau["ten"], mau["ma"]))
    nhap_p = ra / "phieu-nhap.json"
    co_nhap = nhap_p.exists() and not a.lam_lai_phieu
    if a.lam_lai_phieu and nhap_p.exists():
        cu = ra / ("phieu-nhap.cu-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
        os.replace(str(nhap_p), str(cu))
        print("Đã cất phiếu nháp cũ (có chữ bạn đã điền) thành %s" % cu.name)
    if co_nhap:
        nhap = doc_nhap(ra)
        if nhap["mau"] != mau["ma"]:
            raise Loi("Thư mục kết quả này đã làm theo mẫu '%s'. Muốn đổi sang '%s' thì thêm --lam-lai-phieu (phiếu cũ được cất lại) hoặc dùng --ra khác." % (nhap["mau"], mau["ma"]), 2)
        if str(thu_muc) != nhap["thu_muc_clip"]:
            raise Loi("Phiếu nháp này làm từ thư mục clip khác: %s. Dùng đúng thư mục đó hoặc --ra khác." % nhap["thu_muc_clip"], 2)
        clips = [Path(c["file"]) for c in nhap["canh"]]
        thieu = [c for c in clips if not c.is_file()]
        if thieu:
            raise Loi("Clip trong phiếu nháp không còn: %s. Đặt lại tệp, hoặc dùng doi-clip / bo-canh." % ", ".join(c.name for c in thieu), 2)
        if (a.clip or a.danh_sach or a.gan) and so["tuy_chon"].get("xep") != [list(map(str, a.clip or [])), a.danh_sach or "", list(a.gan or [])]:
            print("CHÚ Ý: đã có phiếu nháp nên máy giữ cách xếp clip cũ, bỏ qua --clip/--danh-sach/--gan lần này. Muốn xếp lại: thêm --lam-lai-phieu (phiếu cũ được cất).")
    else:
        clips, cach = gom_clip(a, thu_muc)
        gan = doc_gan(a, thu_muc)
        for p in gan.values():
            if p not in clips:
                clips.append(p)
        if not clips:
            raise Loi("Không thấy clip nào trong %s (đuôi hợp lệ: %s). Đưa thư mục khác, hoặc --clip, hoặc --danh-sach." % (thu_muc, " ".join(sorted(C.DUOI_VIDEO))), 2)
        so["tuy_chon"]["xep"] = [list(map(str, a.clip or [])), a.danh_sach or "", list(a.gan or [])]
    # bước 1
    tieu_de("BƯỚC 1/7: nhìn nguyên liệu (đo từng clip; làm \"lưới khung hình\": một ảnh gồm 1 khung mỗi giây để nhìn nhanh cả clip)")
    info, loi_clip, da_co = buoc_do(ra, clips)
    clips_doc = [c for c in clips if str(c) in info]
    ghi_do = "%d clip đo được%s%s" % (len(clips_doc), (", %d đã đo từ lần trước" % da_co) if da_co else "", (", %d KHÔNG ĐỌC ĐƯỢC" % len(loi_clip)) if loi_clip else "")
    so["buoc"]["do"] = {"gio": C.bay_gio(), "ghi": ghi_do}
    if not co_nhap:
        so["clip_khong_doc"] = dict(loi_clip)
    elif so.get("clip_khong_doc"):
        loi_clip = dict(so["clip_khong_doc"])
    in_clip(clips, info, {k: v for k, v in loi_clip.items() if k in {str(c) for c in clips}})
    if loi_clip:
        print("\nCLIP KHÔNG ĐỌC ĐƯỢC (máy bỏ qua các clip này, không âm thầm):")
        for p, m in loi_clip.items():
            print("  %s: %s" % (Path(p).name, m))
    if not clips_doc:
        luu_so(ra, so)
        raise Loi("Không clip nào đọc được. Kiểm tệp có phải video không, hoặc ffprobe có chạy được không.", 1)
    tinfo = {str(c): dict(info[str(c)]) for c in clips_doc}
    sheets = C.lam_tong_quan([{"duong": c, "nhan": "[%d] %s | %.1f giây | %dx%d%s" % (k, c.name, info[str(c)]["giay"], info[str(c)]["hien_rong"], info[str(c)]["hien_cao"],
                                                                              " | câm" if not info[str(c)]["co_tieng"] else "")}
                             for k, c in enumerate(clips_doc, 1)], ra, tinfo)
    so["anh_tong_quan"] = [str(p) for p in sheets]
    print("\nẢnh lưới tổng quan (mỗi hàng một clip, 6 khung đầu): " + "; ".join(str(p) for p in sheets))
    print("Ảnh lưới đầy đủ từng clip (1 khung mỗi giây) nằm ở: %s" % (ra / "luoi"))
    if not co_nhap:
        # bước 2 + 4: lập phiếu nháp
        tieu_de("BƯỚC 2 và 4 /7: xếp clip vào vai, lập phiếu nháp theo mẫu")
        try:
            nhap = lap_nhap(a, thu_muc, ra, mau, clips_doc, info, doc_gan(a, thu_muc), cach)
        except C.ThieuClip as e:
            luu_so(ra, so)
            print("DỪNG (không phải lỗi, thiếu clip): " + str(e))
            return 3
        nhap["ghi_chu_xep"] = nhap.get("ghi_chu_xep", [])
    ghi_tc = ap_tuy_chon(a, nhap)
    if not co_nhap:
        for g in ghi_tc:
            print("  " + g)
        luu_nhap(ra, nhap, giu_ban_cu=False)
        print("  Đã ghi phieu-nhap.json. Đây là \"phiếu nháp\": danh sách cảnh, clip nào, cắt đoạn nào, chữ gì. Chữ để TRỐNG, chỉ có gợi ý.")
    else:
        luu_nhap(ra, nhap, giu_ban_cu=False)
    if nhap.get("ghi_chu_xep"):
        for g in nhap["ghi_chu_xep"]:
            print("  " + g)
    moi = [c for c in (C.quet_clip(thu_muc, a.de_quy) if not (a.clip or a.danh_sach) else []) if str(c) not in {x["file"] for x in nhap["canh"]} and str(c) not in nhap.get("clip_thua", [])]
    if co_nhap and moi:
        print("  CLIP MỚI trong thư mục chưa nằm trong phiếu: %s (muốn dùng: doi-clip, hoặc chạy lại với --lam-lai-phieu)" % ", ".join(c.name for c in moi))
    tieu_de("KẾ HOẠCH (phiếu nháp). \"Vai\" là vị trí của cảnh trong khung của mẫu: mở, điểm nổi bật, kết...")
    in_bang_canh(nhap["canh"], tinfo)
    so["buoc"]["phieu"] = {"gio": C.bay_gio()}
    luu_so(ra, so, "đo, lưới, phiếu nháp")
    # cổng
    cong = cac_cong(nhap, so)
    tiep = lenh_tiep_chay(thu_muc, ra, mau["ma"])
    da_dung = bool(so["buoc"].get("dung"))
    if cong:
        in_bay_buoc(trang_thai_bay_buoc(so, nhap, cong, da_dung, None))
        in_cong(cong, tiep)
        luu_so(ra, so, "dừng ở cổng: " + ", ".join(g["ma"] for g in cong))
        return 3 if not loi_clip else 3
    # bước 5: dựng
    phieu = tao_phieu_dung(nhap)
    khoa_moi = C.khoa_dung(phieu, nhap)
    video = ra / nhap.get("ra_video", "video.mp4")
    tieu_de("BƯỚC 5/7: kiểm font rồi dựng")
    giu_nguyen = so["buoc"].get("dung", {}).get("khoa") == khoa_moi and video.exists()
    if giu_nguyen:
        print("  Phiếu và clip không đổi từ lần dựng trước (%s): giữ nguyên %s, không dựng lại." % (so["buoc"]["dung"]["gio"], video.name))
    else:
        if so["buoc"].get("dung") and so.get("vong_dung", 0) >= 1:
            vong_sua = so["vong_dung"]
            print("  Phiếu đã đổi sau lần dựng trước: dựng lại. Đây là VÒNG SỬA thứ %d (luật: tối đa 2 vòng, vòng ba vẫn sai thì dừng và báo người dùng đang vướng gì)." % vong_sua)
            if vong_sua >= 3:
                print("  CẢNH BÁO: đã quá 2 vòng sửa. Nên dừng và hỏi người dùng thay vì sửa tiếp.")
        buoc_dung(ra, nhap, so, han)
    # bước 6: kiểm
    tieu_de("BƯỚC 6/7: kiểm bản xuất, làm ảnh xem nhanh")
    kiem_cu = so["buoc"].get("kiem") or {}
    if giu_nguyen and kiem_cu.get("khoa") == khoa_moi and kiem_cu.get("anh") and Path(kiem_cu["anh"]).exists():
        print("  Dùng kết quả kiểm lần trước (phiếu và clip không đổi). Muốn kiểm lại: %s" % L("kiem", ra))
        items, tep_anh = [tuple(x) for x in kiem_cu["items"]], Path(kiem_cu["anh"])
    else:
        items, tep_anh = kiem_ban_xuat(ra, nhap, so)
    for k, ten, ct in items:
        print("  %-9s %s%s" % (k, ten, (": " + ct) if ct else ""))
    d = sum(1 for k, _, _ in items if k == "ĐẠT")
    h = sum(1 for k, _, _ in items if k == "CHƯA ĐẠT")
    cb = sum(1 for k, _, _ in items if k == "CẢNH BÁO")
    so["buoc"]["kiem"] = {"khoa": so["buoc"].get("dung", {}).get("khoa"), "gio": C.bay_gio(), "tom": "%d ĐẠT, %d CHƯA ĐẠT, %d CẢNH BÁO" % (d, h, cb),
                          "items": [list(x) for x in items], "anh": str(tep_anh) if tep_anh else None}
    luu_so(ra, so, "kiểm: %d ĐẠT, %d CHƯA ĐẠT" % (d, h))
    in_bay_buoc(trang_thai_bay_buoc(so, nhap, [], True, so["buoc"]["kiem"]))
    khoi_dan(ra, nhap, so, items, tep_anh)
    if h:
        print("\nKiểm CHƯA ĐẠT: sửa phiếu theo dòng lỗi (lệnh `xoay`, `cat`, `doi-clip`...), rồi chạy lại ĐÚNG lệnh cũ để dựng lại. Chữ lên hình là của người dùng: lỗi ở chữ thì hỏi lại họ, KHÔNG tự bỏ hay tự rút chữ để chiều máy.")
    print("Bước tiếp: " + tiep)
    if loi_clip:
        print("Có %d clip không đọc được (đã nêu ở trên): kết thúc với mã 1." % len(loi_clip))
        return 1
    return 1 if h else 0


# ================================================================== lệnh: xem trước (không ghi gì)
def xem_truoc(a, thu_muc):
    tieu_de("XEM TRƯỚC KẾ HOẠCH (--thu): không ghi tệp nào, không dựng")
    ma = a.mau
    ra = Path(a.ra).absolute() if a.ra else None
    nhap = None
    if ra and (ra / "phieu-nhap.json").exists():
        try:
            nhap = C.doc_json(ra / "phieu-nhap.json")
            print("Đã có phiếu nháp ở %s (mẫu %s): xem trước theo phiếu đó." % (ra, nhap["mau"]))
        except Exception as e:
            print("Phiếu nháp ở %s bị hỏng (%s): xem trước coi như chưa có." % (ra, e))
    if not ma and nhap:
        ma = nhap["mau"]
    if not ma and not nhap:
        in_ds_mau()
        print("\nChưa chọn mẫu. Thêm --mau <mã> vào lệnh.")
        return 2
    mau = C.tai_mau(ma)
    if ra is None:
        ra = ten_ra(None, thu_muc, ma)
        if (ra / "phieu-nhap.json").exists() and nhap is None:
            try:
                nhap = C.doc_json(ra / "phieu-nhap.json")
                print("Đã có phiếu nháp ở %s: xem trước theo phiếu đó." % ra)
            except Exception as e:
                print("Phiếu nháp ở %s bị hỏng (%s): xem trước coi như chưa có." % (ra, e))
    so, ghi_so = doc_so(ra, ghi_hong=False)
    if ghi_so:
        print("CHÚ Ý: " + ghi_so)
    if not C.co_ffmpeg():
        print("CHÚ Ý: chưa có ffmpeg/ffprobe nên không đo được độ dài clip; kế hoạch dưới đây chỉ xếp theo tên. " + C.thieu_ffmpeg_msg())
    info = {}
    if nhap is None:
        clips, cach = gom_clip(a, thu_muc)
        gan = doc_gan(a, thu_muc)
        for p in gan.values():
            if p not in clips:
                clips.append(p)
        if not clips:
            print("Không thấy clip nào trong %s. Đưa thư mục khác, hoặc --clip, hoặc --danh-sach." % thu_muc)
            return 2
        if C.co_ffmpeg():
            cache = C.tai_do_cache(ra)
            for c in clips:
                e = cache.get(str(c))
                if e and e.get("khoa") == C.khoa_tep(c):
                    info[str(c)] = e["info"]
                else:
                    t = C.doc_thong_so(c)
                    if not t.get("loi"):
                        info[str(c)] = t
                    else:
                        print("  Clip không đọc được (sẽ bị bỏ qua khi chạy thật): %s: %s" % (c.name, t["loi"]))
            clips = [c for c in clips if str(c) in info] or clips
        try:
            nhap = lap_nhap(a, thu_muc, ra, mau, clips, info, gan, cach)
        except C.ThieuClip as e:
            print("Xem trước: máy sẽ DỪNG vì thiếu clip. " + str(e))
            return 3
        print("Số clip: %d. Cách xếp: %s." % (len(clips), cach))
    for g in nhap.get("ghi_chu_xep", []):
        print("  " + g)
    ghi_tc = ap_tuy_chon(a, nhap) if (a.nhac or a.phu_de or a.font or a.am_luong is not None) else []
    for g in ghi_tc:
        print("  " + g)
    tieu_de("Kế hoạch (mỗi vai một clip)")
    in_bang_canh(nhap["canh"], info)
    for i, c in enumerate(nhap["canh"], 1):
        for g in c.get("ghi_chu", []):
            print("  %s: %s" % (mo_ta_canh(i, c), g))
    so_x = dict(so)
    so_x["ra"] = str(ra)
    try:
        cong = cac_cong(nhap, so_x)
    except Loi as e:
        cong = []
        print("Không dự đoán được cổng chữ: %s" % e)
    if cong:
        print("\nKhi chạy thật, máy sẽ DỪNG ở %d cổng: %s." % (len(cong), "; ".join(g["ten_ngan"] for g in cong)))
        for g in cong:
            if g["ma"] == "chu":
                for d in g["noi_dung"][2:]:
                    print("  " + d)
    else:
        print("\nCác cổng đã mở hết: chạy thật sẽ đi thẳng tới dựng.")
    print("\nĐây chỉ là xem trước: chưa ghi tệp nào, chưa dựng.")
    print("Bước tiếp: " + lenh_tiep_chay(thu_muc, ra, mau["ma"]) + "   (chạy thật: không có --thu)")
    return 0


def in_ds_mau():
    tieu_de("5 MẪU KẾ HOẠCH VIDEO")
    for m in C.liet_ke_mau():
        print("  %-22s %s (%d vai, %d đến %d giây, nhạc: %s)" % (m["ma"], m["ten"], len(m["vai"]), m["tong_giay_goi_y"][0], m["tong_giay_goi_y"][1], m["nhac"]["che_do"]))


def lenh_mau(a):
    if not a.ma:
        in_ds_mau()
        print("\nBước tiếp: xem khung một mẫu: " + L("mau", "<mã mẫu>"))
        return 0
    m = C.tai_mau(a.ma)
    tieu_de("MẪU: %s (%s)" % (m["ten"], m["ma"]))
    print(m["mo_ta"])
    print("Tổng độ dài gợi ý: %d đến %d giây. Cần ít nhất %d clip. Tối đa %d cảnh." % (m["tong_giay_goi_y"][0], m["tong_giay_goi_y"][1], m["toi_thieu_clip"], m["toi_da_canh"]))
    print("Nhạc: %s, âm lượng %g. %s" % (m["nhac"]["che_do"], m["nhac"]["am_luong"], m["nhac"]["ghi_chu"]))
    print("Cách xếp clip: %s" % m["cach_xep"])
    print("Chữ chính màu vàng đặt ở 20 phần trăm chiều cao khung, chữ phụ màu trắng ở 30 phần trăm (máy dựng đặt, không đổi được; chữ chính 2 dòng thì chữ phụ tự đẩy xuống), nên chữ nằm nửa trên.")
    print("\n  Vai (theo thứ tự trong video):")
    for v in m["vai"]:
        print("  - %s [%s]: %d đến %d giây, ưu tiên giữ %d%s" % (v["ten"], v["id"], v["giay"][0], v["giay"][1], v["uu_tien"], (", nhận thêm tới %d cảnh" % v["nhan_them"]) if v["nhan_them"] else ""))
        print("      hình: %s. %s" % (v["hinh_nen_quay"], v["mo_ta"]))
        print("      chữ chính [%s]: %s" % (v["chu_chinh"]["che_do"], v["chu_chinh"]["goi_y"]))
        print("      chữ phụ   [%s]: %s" % (v["chu_phu"]["che_do"], v["chu_phu"]["goi_y"]))
    print("\nBước tiếp: xem trước kế hoạch với clip của bạn: " + L("chay", "<thư mục clip>", "--mau", m["ma"], "--thu"))
    return 0


# ================================================================== lệnh sửa phiếu nháp
def tim_canh(nhap, ref):
    ds = nhap["canh"]
    ref = str(ref).strip()
    if ref.isdigit():
        n = int(ref)
        if not 1 <= n <= len(ds):
            raise Loi("Không có cảnh %d (phiếu có %d cảnh)." % (n, len(ds)), 2)
        return n - 1
    for i, c in enumerate(ds):
        if ref == c["id"] or ref == Path(c["file"]).name or ref == c["file"]:
            return i
    for i, c in enumerate(ds):
        if ref.lower() == Path(c["file"]).stem.lower():
            return i
    raise Loi("Không tìm thấy cảnh hoặc clip '%s'. Dùng số cảnh (1 đến %d), mã vai (%s) hoặc tên clip." % (ref, len(ds), ", ".join(c["id"] for c in ds)), 2)


def xong_sua(ra, nhap, thu, dong_doi, can_xac_nhan_lai=False, chan_chu=None):
    """chan_chu: số cảnh còn chữ lỗi (cổng chữ sẽ chặn khi dựng). Khi đó dòng `Bước tiếp:` là lệnh sửa chữ, không phải lệnh chạy."""
    for d in dong_doi:
        print("  " + d)
    if thu:
        print("ĐÂY CHỈ LÀ XEM TRƯỚC (--thu): chưa ghi gì.")
        return 0
    luu_nhap(ra, nhap)
    so, _ = doc_so(ra)
    luu_so(ra, so, "sửa phiếu: " + "; ".join(dong_doi)[:150])
    print("ĐÃ GHI vào phieu-nhap.json (bản trước giữ ở phieu-nhap.truoc.json)." + (" Video đã dựng trước đó cần dựng lại." if (Path(ra) / nhap.get("ra_video", "video.mp4")).exists() else ""))
    if can_xac_nhan_lai:
        print("Thứ tự hoặc clip đã đổi nên cổng thứ tự mở lại: nhìn ảnh lưới rồi xác nhận: " + L("xac-nhan", ra, "--thu-tu"))
    if chan_chu:
        print("CẢNH BÁO: đã ghi, nhưng cổng chữ sẽ chặn khi dựng cho tới khi sửa chữ của cảnh %d (xem các dòng CẢNH BÁO ở trên). Chữ này do người dùng đưa: hỏi lại họ, đừng tự bỏ hay tự rút." % chan_chu)
        print("Bước tiếp: " + L("chu", ra, str(chan_chu), "--chinh", "<chữ chính mới>", "--phu", "<chữ phụ mới>") + "   (đặt lại chữ cho cảnh %d, hoặc hỏi người dùng trước; CHƯA chạy `chay`)" % chan_chu)
        return 0
    print("Bước tiếp: " + lenh_tiep_chay(nhap["thu_muc_clip"], ra, nhap["mau"]))
    return 0


@sua_trong_khoa
def lenh_chu(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    i = tim_canh(nhap, a.canh)
    c = nhap["canh"][i]
    dong = []
    if a.chinh is not None:
        dong.append('%s: chữ chính %r -> %r' % (mo_ta_canh(i + 1, c), c["chu_chinh"], a.chinh))
        c["chu_chinh"] = a.chinh.strip()
        c["bo_chu_chinh"] = False
    if a.phu is not None:
        dong.append('%s: chữ phụ %r -> %r' % (mo_ta_canh(i + 1, c), c["chu_phu"], a.phu))
        c["chu_phu"] = a.phu.strip()
        c["bo_chu_phu"] = False
    if a.bo_chinh:
        dong.append("%s: bỏ chữ chính (cố ý không có chữ)" % mo_ta_canh(i + 1, c))
        c["chu_chinh"], c["bo_chu_chinh"] = "", True
    if a.bo_phu:
        dong.append("%s: bỏ chữ phụ (cố ý không có chữ)" % mo_ta_canh(i + 1, c))
        c["chu_phu"], c["bo_chu_phu"] = "", True
    if not dong:
        raise Loi("Không có gì để đổi. Dùng --chinh, --phu, --bo-chinh hoặc --bo-phu.", 2)
    canh_bao = False
    try:
        font = C.tim_font(nhap.get("font"))
        for m in do_chu_canh(nhap, c, font):
            dong.append("CẢNH BÁO: " + m)
            canh_bao = True
    except Loi:
        pass
    for k, g in (("chu_chinh", c.get("goi_y_chu_chinh")), ("chu_phu", c.get("goi_y_chu_phu"))):
        if C.la_chu_giu_cho(c.get(k), g):
            dong.append("CẢNH BÁO: %s còn giống chữ gợi ý hoặc chữ giữ chỗ, máy sẽ dừng ở cổng chữ" % ("chữ chính" if k == "chu_chinh" else "chữ phụ"))
            canh_bao = True
    return xong_sua(ra, nhap, a.thu, dong, chan_chu=(i + 1) if canh_bao else None)


@sua_trong_khoa
def lenh_xoay(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    if a.gia_tri not in C.XOAY_HOP_LE:
        raise Loi("Giá trị xoay phải là một trong: %s" % ", ".join(C.XOAY_HOP_LE), 2)
    i = tim_canh(nhap, a.canh)
    c = nhap["canh"][i]
    dong = ["%s: xoay %s -> %s (đã tính là xác nhận xoay cảnh này)" % (mo_ta_canh(i + 1, c), c["xoay"], a.gia_tri)]
    c["xoay"], c["xoay_xac_nhan"] = a.gia_tri, True
    return xong_sua(ra, nhap, a.thu, dong)


@sua_trong_khoa
def lenh_doi_cho(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    i, j = tim_canh(nhap, a.canh_a), tim_canh(nhap, a.canh_b)
    if i == j:
        raise Loi("Hai cảnh trùng nhau.", 2)
    ds = nhap["canh"]
    dong = ["đổi chỗ %s và %s" % (mo_ta_canh(i + 1, ds[i]), mo_ta_canh(j + 1, ds[j]))]
    # đổi clip và phần gắn với clip (tu, den, xoay), giữ nguyên vai và chữ của từng vị trí
    for k in ("file", "tu", "den", "xoay", "xoay_xac_nhan", "giu_tieng"):
        ds[i][k], ds[j][k] = ds[j][k], ds[i][k]
    nhap["da_xac_nhan_thu_tu"] = False
    dong.append("Chữ giữ theo VAI (vị trí), clip đổi chỗ. Nếu chữ gắn với hình thì đổi lại chữ bằng lệnh `chu`.")
    return xong_sua(ra, nhap, a.thu, dong, True)


@sua_trong_khoa
def lenh_bo_canh(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    i = tim_canh(nhap, a.canh)
    c = nhap["canh"][i]
    if len(nhap["canh"]) <= 1:
        raise Loi("Không bỏ được cảnh cuối cùng.", 2)
    dong = ["bỏ %s" % mo_ta_canh(i + 1, c)]
    if c.get("yeu_cau_chu_chinh") == "bat-buoc" and i in (0, len(nhap["canh"]) - 1):
        dong.append("CHÚ Ý: đây là cảnh %s; video thiếu cảnh này sẽ không còn đúng khung của mẫu." % ("mở đầu" if i == 0 else "kết"))
    del nhap["canh"][i]
    nhap["da_xac_nhan_thu_tu"] = False
    return xong_sua(ra, nhap, a.thu, dong, True)


@sua_trong_khoa
def lenh_doi_clip(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    i = tim_canh(nhap, a.canh)
    c = nhap["canh"][i]
    p = Path(a.clip)
    if not p.is_absolute():
        p = Path(nhap["thu_muc_clip"]) / a.clip
    if not p.is_file():
        raise Loi("Không thấy clip: %s" % p, 2)
    t = C.doc_thong_so(p) if C.co_ffmpeg() else {}
    if t.get("loi"):
        raise Loi("Clip không đọc được: %s" % t["loi"], 2)
    dong = ["%s: clip %s -> %s" % (mo_ta_canh(i + 1, c), Path(c["file"]).name, p.name)]
    c["file"], c["tu"] = str(p.absolute()), 0
    lo, hi = c["giay_goi_y"]
    c["den"] = round(min(t["giay"], hi), 1) if t.get("giay") else None
    c["xoay"], c["xoay_xac_nhan"] = "khong", False
    dong.append("Cắt lại từ giây 0 (gợi ý vai: %d đến %d giây); xoay đặt lại khong và cần xác nhận lại. Muốn đoạn khác: dùng lệnh cat. Clip mới chưa có ảnh lưới: chạy lại lệnh chay để làm lưới." % (lo, hi))
    nhap["da_xac_nhan_thu_tu"] = False
    return xong_sua(ra, nhap, a.thu, dong, True)


@sua_trong_khoa
def lenh_cat(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    i = tim_canh(nhap, a.canh)
    c = nhap["canh"][i]
    tu = c.get("tu", 0) if a.tu is None else a.tu
    den = c.get("den") if a.den is None else a.den
    if tu < 0 or (den is not None and den <= tu):
        raise Loi("Mốc cắt sai: phải 0 <= --tu < --den.", 2)
    dong = ["%s: cắt từ giây %g đến giây %s -> từ %g đến %s" % (mo_ta_canh(i + 1, c), c.get("tu", 0), c.get("den"), tu, den)]
    c["tu"], c["den"] = tu, den
    return xong_sua(ra, nhap, a.thu, dong)


@sua_trong_khoa
def lenh_tuy_chon(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    dong = []
    if a.khong_nhac:
        dong.append("nhạc: bỏ (%s)" % nhap["nhac"].get("file"))
        nhap["nhac"]["file"] = None
    if a.khong_phu_de:
        dong.append("phụ đề: bỏ (%s)" % nhap.get("phu_de"))
        nhap["phu_de"] = None
    if a.nhac or a.phu_de or a.font or a.am_luong is not None:
        for g in ap_tuy_chon(a, nhap):
            dong.append("Ghi chú: " + g)
        if a.nhac:
            dong.append("nhạc: %s (âm lượng %g)" % (nhap["nhac"]["file"], nhap["nhac"]["am_luong"]))
        if a.am_luong is not None:
            dong.append("âm lượng nhạc: %g" % a.am_luong)
        if a.phu_de:
            dong.append("phụ đề: %s" % nhap["phu_de"])
        if a.font:
            dong.append("font: %s" % nhap["font"])
    if not dong:
        raise Loi("Không có gì để đổi. Dùng --nhac, --am-luong, --khong-nhac, --phu-de, --khong-phu-de, --font.", 2)
    return xong_sua(ra, nhap, a.thu, dong)


@sua_trong_khoa
def lenh_xac_nhan(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    dong = []
    if a.thu_tu:
        nhap["da_xac_nhan_thu_tu"] = True
        dong.append("xác nhận thứ tự cảnh và clip (người hoặc trợ lý đã nhìn ảnh lưới)")
    if a.xoay_dung_het:
        n = 0
        for c in nhap["canh"]:
            if not c.get("xoay_xac_nhan"):
                c["xoay_xac_nhan"] = True
                n += 1
        dong.append("xác nhận chiều xoay hiện tại đúng cho %d cảnh còn lại (giữ nguyên giá trị xoay đang đặt)" % n)
    if not dong:
        raise Loi("Chọn việc cần xác nhận: --thu-tu và/hoặc --xoay-dung-het.", 2)
    return xong_sua(ra, nhap, a.thu, dong)


# ================================================================== lệnh: trang-thai, kiem
def lenh_trang_thai(a):
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    so, ghi = doc_so(ra, ghi_hong=False)
    if ghi:
        print("CHÚ Ý: " + ghi)
    so["ra"] = str(ra)
    tieu_de("TRẠNG THÁI: %s (mẫu %s)" % (ra, nhap["mau"]))
    in_bang_canh(nhap["canh"])
    for g in nhap.get("ghi_chu_xep", []):
        print("  " + g)
    cong = cac_cong(nhap, so)
    video = ra / nhap.get("ra_video", "video.mp4")
    khoa = None
    try:
        khoa = C.khoa_dung(tao_phieu_dung(nhap), nhap)
    except Exception:
        pass
    da_dung = bool(so["buoc"].get("dung")) and video.exists()
    cu = da_dung and so["buoc"]["dung"].get("khoa") != khoa
    kiem = so["buoc"].get("kiem")
    in_bay_buoc(trang_thai_bay_buoc(so, nhap, cong, da_dung, kiem if (kiem and not cu) else None))
    tiep = lenh_tiep_chay(nhap["thu_muc_clip"], ra, nhap["mau"])
    if cong:
        in_cong(cong, tiep)
        return 3
    if cu:
        print("\nPhiếu đã đổi sau lần dựng cuối: cần dựng lại. Bước tiếp: " + tiep)
        return 0
    if not da_dung:
        print("\nChưa dựng. Bước tiếp: " + tiep)
        return 0
    if kiem:
        khoi_dan(ra, nhap, so, [tuple(x) for x in kiem["items"]], Path(kiem["anh"]) if kiem.get("anh") else None)
    return 0


def lenh_kiem(a):
    kiem_dau_vao(a)
    ra = tim_ra(a.ra)
    nhap = doc_nhap(ra)
    so, _ = doc_so(ra)
    so["ra"] = str(ra)
    try:
        if (so["buoc"].get("dung") or {}).get("khoa") != C.khoa_dung(tao_phieu_dung(nhap), nhap):
            print("CHÚ Ý: phiếu hoặc clip đã đổi sau lần dựng cuối, nên kiểm này là của BẢN CŨ. Chạy lệnh chay để dựng lại.")
    except Exception:
        pass
    tieu_de("KIỂM BẢN XUẤT")
    items, tep_anh = kiem_ban_xuat(ra, nhap, so)
    for k, ten, ct in items:
        print("  %-9s %s%s" % (k, ten, (": " + ct) if ct else ""))
    d = sum(1 for k, _, _ in items if k == "ĐẠT")
    h = sum(1 for k, _, _ in items if k == "CHƯA ĐẠT")
    cb = sum(1 for k, _, _ in items if k == "CẢNH BÁO")
    so["buoc"]["kiem"] = {"khoa": (so["buoc"].get("dung") or {}).get("khoa"), "gio": C.bay_gio(), "tom": "%d ĐẠT, %d CHƯA ĐẠT, %d CẢNH BÁO" % (d, h, cb),
                          "items": [list(x) for x in items], "anh": str(tep_anh) if tep_anh else None}
    luu_so(ra, so, "kiểm lại")
    khoi_dan(ra, nhap, so, items, tep_anh)
    print("Bước tiếp: " + ("sửa phiếu theo các dòng CHƯA ĐẠT (chữ của người dùng thì hỏi lại họ, không tự đổi) rồi chạy lại: " if h else "") + lenh_tiep_chay(nhap["thu_muc_clip"], ra, nhap["mau"]))
    return 1 if h else 0


# ================================================================== main
def tao_parser():
    ap = argparse.ArgumentParser(prog="chuoi.py", description="Chạy cả chuỗi bảy bước dựng video bằng một lệnh (video-edit).")
    sp = ap.add_subparsers(dest="lenh", metavar="lệnh")

    def them_thu(p):
        p.add_argument("--thu", action="store_true", help="chỉ xem trước, không ghi gì")

    p = sp.add_parser("chay", help="chạy chuỗi (làm tiếp từ chỗ dở nếu đã chạy)")
    p.add_argument("thu_muc", help="thư mục chứa clip quay thô")
    p.add_argument("--mau", help="mã mẫu kế hoạch (xem lệnh `mau`)")
    p.add_argument("--ra", help="thư mục kết quả (mặc định ./ket-qua-dung-video/<tên thư mục clip>-<mẫu>)")
    p.add_argument("--clip", nargs="+", help="danh sách clip theo thứ tự (thay cho quét thư mục)")
    p.add_argument("--danh-sach", help="tệp .txt, mỗi dòng một clip, theo thứ tự")
    p.add_argument("--gan", action="append", help="chỉ định clip cho một vai: vai=clip (lặp được, hoặc cách nhau dấu phẩy)")
    p.add_argument("--de-quy", action="store_true", help="quét cả thư mục con (tự bỏ qua thư mục kết quả)")
    p.add_argument("--nhac", help="tệp nhạc nền")
    p.add_argument("--am-luong", type=float, help="âm lượng nhạc 0 đến 1")
    p.add_argument("--phu-de", help="tệp phụ đề .srt (đốt vào hình)")
    p.add_argument("--font", help="tệp font có đủ dấu tiếng Việt")
    p.add_argument("--han", type=int, help="hạn giờ bước dựng, giây (mặc định 1800)")
    p.add_argument("--lam-lai-phieu", action="store_true", help="lập lại phiếu nháp (phiếu cũ được cất lại)")
    them_thu(p)
    p.set_defaults(ham=lenh_chay)

    p = sp.add_parser("mau", help="xem 5 mẫu kế hoạch")
    p.add_argument("ma", nargs="?")
    p.set_defaults(ham=lenh_mau)

    p = sp.add_parser("trang-thai", help="xem đang ở bước nào")
    p.add_argument("ra")
    p.set_defaults(ham=lenh_trang_thai)

    p = sp.add_parser("kiem", help="kiểm lại bản đã dựng")
    p.add_argument("ra")
    p.set_defaults(ham=lenh_kiem)

    p = sp.add_parser("chu", help="đặt chữ cho một cảnh")
    p.add_argument("ra")
    p.add_argument("canh", help="số cảnh, mã vai hoặc tên clip")
    p.add_argument("--chinh")
    p.add_argument("--phu")
    p.add_argument("--bo-chinh", action="store_true")
    p.add_argument("--bo-phu", action="store_true")
    them_thu(p)
    p.set_defaults(ham=lenh_chu)

    p = sp.add_parser("xoay", help="đặt chiều xoay (và xác nhận) cho một cảnh")
    p.add_argument("ra")
    p.add_argument("canh")
    p.add_argument("gia_tri", help="khong | trai | phai | 180")
    them_thu(p)
    p.set_defaults(ham=lenh_xoay)

    p = sp.add_parser("doi-cho", help="đổi chỗ clip của hai cảnh")
    p.add_argument("ra")
    p.add_argument("canh_a")
    p.add_argument("canh_b")
    them_thu(p)
    p.set_defaults(ham=lenh_doi_cho)

    p = sp.add_parser("bo-canh", help="bỏ một cảnh")
    p.add_argument("ra")
    p.add_argument("canh")
    them_thu(p)
    p.set_defaults(ham=lenh_bo_canh)

    p = sp.add_parser("doi-clip", help="đặt một clip khác vào cảnh")
    p.add_argument("ra")
    p.add_argument("canh")
    p.add_argument("clip")
    them_thu(p)
    p.set_defaults(ham=lenh_doi_clip)

    p = sp.add_parser("cat", help="đổi đoạn cắt của cảnh")
    p.add_argument("ra")
    p.add_argument("canh")
    p.add_argument("--tu", type=float)
    p.add_argument("--den", type=float)
    them_thu(p)
    p.set_defaults(ham=lenh_cat)

    p = sp.add_parser("tuy-chon", help="đổi nhạc, phụ đề, font")
    p.add_argument("ra")
    p.add_argument("--nhac")
    p.add_argument("--am-luong", type=float)
    p.add_argument("--khong-nhac", action="store_true")
    p.add_argument("--phu-de")
    p.add_argument("--khong-phu-de", action="store_true")
    p.add_argument("--font")
    them_thu(p)
    p.set_defaults(ham=lenh_tuy_chon)

    p = sp.add_parser("xac-nhan", help="xác nhận phần đã được nhìn bằng mắt (thứ tự, chiều xoay)")
    p.add_argument("ra")
    p.add_argument("--thu-tu", action="store_true")
    p.add_argument("--xoay-dung-het", action="store_true")
    them_thu(p)
    p.set_defaults(ham=lenh_xac_nhan)
    return ap


def main(argv=None):
    ap = tao_parser()
    a = ap.parse_args(argv)
    if not getattr(a, "ham", None):
        ap.print_help()
        return 2
    try:
        return a.ham(a) or 0
    except Loi as e:
        print("LỖI: %s" % e, file=sys.stderr)
        return e.ma
    except KeyboardInterrupt:
        print("Đã dừng. Chạy lại ĐÚNG lệnh cũ để làm tiếp từ chỗ dở.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
