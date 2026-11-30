#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bộ kiểm của doc-khung-hinh-video. Một lệnh, không tham số bắt buộc:

    python3 kiem/kiem.py            (Windows: python kiem\\kiem.py)
    python3 kiem/kiem.py --json kq.json      ghi kết quả từng mã ra JSON
    python3 kiem/kiem.py --giu               giữ thư mục tạm để xem lại
    python3 kiem/kiem.py --model-tai-cho TEN_MODEL [--url-tai-cho URL]   thử THÊM với model chạy tại chỗ có nhận ảnh (mã T1)

Chạy THẬT từng tính năng trên clip mẫu trong vi-du/ (tự tạo, không có người thật), với một máy chủ API giả chạy trên máy:
không gọi mạng, không tốn tiền, không cần khoá. Mất vài phút vì phần đo video gọi ffmpeg (cần ffmpeg, Pillow, numpy).
Mỗi tính năng in đúng một dòng ĐẠT, CHƯA ĐẠT hoặc BỎ QUA. Mã thoát 0 khi không có CHƯA ĐẠT."""
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill (đặt trước mọi import khác)
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import csv
import json
import os
import platform
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
GOC = AQUI.parent
sys.path.insert(0, str(AQUI))
from may_chu_gia import MayChuGia  # noqa: E402

MO_RONG = GOC / "scripts" / "doc_khung_mo_rong.py"
CO_BAN = GOC / "scripts" / "doc_khung.py"
VD = GOC / "vi-du"
KHOA_GIA = "khoa-gia-kiem-tra-0123456789"
GIA_VAO, GIA_RA = "10", "50"          # USD / 1 triệu token, chỉ trong bộ kiểm
HE_DIEU_HANH = platform.system() or sys.platform

# màu thật của từng cảnh trong clip mẫu (theo giây) để biết mô tả AI có gắn đúng cảnh hay không
SU_THAT = {
    "gioi-thieu-noi-that": [(0, 3, "đỏ"), (3, 6, "xanh dương"), (6, 9, "xanh lá"), (9, 12, "vàng")],
    "Mẹo bảo quản (bản 1)": [(0, 3, "tím"), (3, 6, "cam"), (6, 9, "đen")],
    "ban-tin-ngan": [(0, 3, "hồng"), (3, 6, "nâu")],
    # điểm cắt nằm ngay sau mốc giây tròn (3,07 giây): khung nhãn 3,0 giây đã là hình của cảnh sau; cảnh 3 chỉ dài 0,6 giây
    "cat-le": [(0, 3.07, "đen"), (3.07, 6.0, "vàng"), (6.0, 6.6, "đen"), (6.6, 9.0, "cam")],
}
SO_CANH = sum(len(v) for v in SU_THAT.values())      # 13

KET_QUA = []


class Hong(Exception):
    pass


def can(dk, mo_ta):
    if not dk:
        raise Hong(mo_ta)


def ghi(ma, ten, kq, ly_do=""):
    KET_QUA.append({"ma": ma, "ten": ten, "ket_qua": kq, "ly_do": ly_do, "he_dieu_hanh": HE_DIEU_HANH})
    if kq == "ĐẠT":
        print("ĐẠT       %s %s" % (ma, ten), flush=True)
    elif kq == "BỎ QUA":
        print("BỎ QUA    %s %s: %s" % (ma, ten, ly_do), flush=True)
    else:
        print("CHƯA ĐẠT  %s %s: %s" % (ma, ten, ly_do), flush=True)


def chay_ma(ma, ten, ham, *args):
    try:
        ham(*args)
        ghi(ma, ten, "ĐẠT")
    except Hong as e:
        ghi(ma, ten, "CHƯA ĐẠT", str(e)[:400])
    except subprocess.TimeoutExpired as e:
        ghi(ma, ten, "CHƯA ĐẠT", "lệnh con quá hạn %s giây" % e.timeout)
    except Exception as e:      # lỗi của chính bộ kiểm
        ghi(ma, ten, "CHƯA ĐẠT", "lỗi khi kiểm: %s: %s" % (type(e).__name__, str(e)[:300]))


def moi_truong(may=None, kieu="anthropic", **them):
    e = {k: v for k, v in os.environ.items() if not k.startswith("AI_") and k not in ("ANTHROPIC_API_KEY",)}
    e.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    if may is not None:
        e.update(AI_API_URL=may.url(kieu), AI_KIEU=kieu, AI_API_KEY=KHOA_GIA, AI_MODEL="model-gia",
                 AI_GIA_VAO_USD_1M=GIA_VAO, AI_GIA_RA_USD_1M=GIA_RA)
    for k, v in them.items():
        if v is None:
            e.pop(k, None)
        else:
            e[k] = v
    return e


def chay(args, env, han=600, cwd=None):
    r = subprocess.run([sys.executable] + [str(a) for a in args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=han, env=env, cwd=cwd, stdin=subprocess.DEVNULL)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def doc_so(ra):
    tep = Path(ra) / "tien-do-ai.jsonl"
    chi, xong = [], []
    if tep.exists():
        for d in tep.read_text(encoding="utf-8").splitlines():
            if d.strip():
                j = json.loads(d)
                (chi if j["loai"] == "chi" else xong).append(j)
    return chi, xong


def usd_tu_nhat_ky(may):
    t = 0.0
    for y in may.nhat_ky:
        if y.get("ket_qua") == "ok":
            t += (y["token_vao"] * float(GIA_VAO) + y["token_ra"] * float(GIA_RA)) / 1e6
    return t


def goi_ok(may):
    return [y for y in may.nhat_ky if y.get("ket_qua") == "ok"]


def kiem_mau_dung(ra):
    """Mô tả AI của mọi cảnh phải nêu đúng màu thật của cảnh đó (so với bảng SU_THAT). Trả số cảnh đã kiểm."""
    n = 0
    for ten, doan in SU_THAT.items():
        dj = Path(ra) / ten / "do.json"
        can(dj.exists(), "thiếu %s" % dj)
        do = json.loads(dj.read_text(encoding="utf-8"))
        can(len(do["canh"]) == len(doan), "%s: máy đo thấy %d cảnh, đúng phải là %d" % (ten, len(do["canh"]), len(doan)))
        for c in do["canh"]:
            giua = (c["tu"] + c["den"]) / 2
            mau = next(m for (t0, t1, m) in doan if t0 <= giua < t1)
            md = (c.get("mo_ta_ai") or {}).get("mo_ta", "")
            can(("màu " + mau) in md, "%s cảnh %d phải nêu màu %s, AI ghi: %r" % (ten, c["stt"], mau, md))
            n += 1
    return n


def kiem_anh_dung(ra, may):
    """Ảnh gửi cho AI của mỗi cảnh chỉ được có màu của chính cảnh đó (không lẫn cảnh bên cạnh). Lượt gọi thứ i ứng với dòng chi thứ i trong sổ."""
    chi, _ = doc_so(ra)
    ok = goi_ok(may)
    can(len(chi) == len(ok) == SO_CANH, "sổ có %d dòng chi, máy chủ nhận %d lượt, đúng phải là %d" % (len(chi), len(ok), SO_CANH))
    mong = {}
    for ten, doan in SU_THAT.items():
        do = json.loads((Path(ra) / ten / "do.json").read_text(encoding="utf-8"))
        for c in do["canh"]:
            giua = (c["tu"] + c["den"]) / 2
            mong[(ten, c["stt"])] = next(m for (t0, t1, m) in doan if t0 <= giua < t1)
    for ch, y in zip(chi, ok):
        e = mong[(ch["video"], ch["canh"])]
        can(set(y["mau"]) == {e}, "ảnh gửi AI cho %s cảnh %d có màu %s, đúng phải chỉ có màu %s (ảnh lẫn cảnh bên cạnh)" % (ch["video"], ch["canh"], y["mau"], e))
    return len(ok)


def doc_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def quet_khoa(thu_muc, ket_qua_in=""):
    """Khoá giả không được nằm trong tệp nào hay dòng in nào."""
    can(KHOA_GIA not in ket_qua_in, "khoá API lọt vào dòng in của chương trình")
    for p in Path(thu_muc).rglob("*"):
        if p.is_file() and p.suffix.lower() in (".json", ".jsonl", ".txt", ".md", ".csv"):
            can(KHOA_GIA not in p.read_text(encoding="utf-8", errors="replace"), "khoá API nằm trong tệp %s" % p.name)


# ---------------------------------------------------------------- dựng mẫu và đo một lần

class Mau:
    pass


def dung_mau(tam):
    """Chép video mẫu sang thư mục thử (một video đổi tên có dấu và dấu cách), đo cả ba MỘT LẦN bằng `uoc-tinh`, giữ làm khuôn."""
    m = Mau()
    m.video = tam / "video-mau"
    m.video.mkdir()
    shutil.copy(VD / "gioi-thieu-noi-that.mp4", m.video / "gioi-thieu-noi-that.mp4")
    shutil.copy(VD / "meo-bao-quan.mp4", m.video / "Mẹo bảo quản (bản 1).mp4")
    shutil.copy(VD / "ban-tin-ngan.mp4", m.video / "ban-tin-ngan.mp4")
    shutil.copy(VD / "cat-le.mp4", m.video / "cat-le.mp4")
    m.khuon = tam / "khuon-do"
    rc, out = chay([MO_RONG, "uoc-tinh", m.video, "--ra", m.khuon], moi_truong(), han=1800)
    can(rc == 0, "uoc-tinh trên 3 video mẫu lỗi (mã %d): %s" % (rc, out[-400:]))
    can("cần gọi AI %d cảnh" % SO_CANH in out, "uoc-tinh không báo đúng %d cảnh cần gọi AI: %s" % (SO_CANH, out[-500:]))
    can("chưa gọi API" in out, "uoc-tinh không nói rõ là chưa gọi API")
    can("địa chỉ API: https://api.anthropic.com/v1/messages" in out and "model: claude-sonnet-5-5" in out, "uoc-tinh không in địa chỉ API và model đang dùng")
    can("Đang dùng mặc định API Claude vì chưa khai AI_API_URL" in out, "uoc-tinh không nói rõ đang dùng mặc định API Claude")
    can("Nhớ: các biến AI_*" in out and "chưa có biến AI_* nào" in out and "CÙNG cửa sổ lệnh" in out, "uoc-tinh không nhắc đặt biến AI_* cùng cửa sổ lệnh")
    can("Bước tiếp" in out and str(MO_RONG) in out and '"' in out, "uoc-tinh không in lệnh bước tiếp có đường dẫn đầy đủ trong nháy kép")
    can(not (m.khuon / "tien-do-ai.jsonl").exists(), "uoc-tinh không được ghi sổ chi phí")
    m.dem = 0
    return m


def ban_sao_khuon(m, tam, ten):
    ra = tam / ten
    shutil.copytree(m.khuon, ra)
    return ra


def lenh_chay(m, ra, *them, nguon=None):
    return [MO_RONG, "chay", nguon or m.video, "--ra", ra, "--yes"] + list(them)


# ---------------------------------------------------------------- L: phần đo cơ bản (doc_khung.py)

def kiem_co_ban(tam):
    ra = tam / "co-ban"
    rc, out = chay([CO_BAN, VD / "ban-tin-ngan.mp4", "--ra", ra, "--mo-ta-ai", "--uoc-tinh"], moi_truong(), han=900)
    can(rc == 0, "doc_khung.py lỗi mã %d: %s" % (rc, out[-400:]))
    do = json.loads((ra / "do.json").read_text(encoding="utf-8"))
    can(len(do["canh"]) == 2, "doc_khung.py đo clip 2 cảnh ra %d cảnh" % len(do["canh"]))
    can(len(do["diem_cat"]) == 1 and abs(do["diem_cat"][0] - 3.0) <= 0.5, "điểm cắt phải gần giây 3, máy ghi %s" % do["diem_cat"])
    can((ra / "bang-01.jpg").exists() and (ra / "bang-canh.txt").exists() and any((ra / "khung").glob("*.jpg")), "thiếu bang-01.jpg, bang-canh.txt hoặc khung/")
    return out


def kiem_l1(tam):
    kiem_l1.out = kiem_co_ban(tam)


def kiem_l2(tam):
    out = getattr(kiem_l1, "out", None) or kiem_co_ban(tam)
    can("ƯỚC TÍNH" in out and "chưa gọi API" in out, "doc_khung.py --mo-ta-ai --uoc-tinh không in ước tính hoặc không nói chưa gọi API")


# ---------------------------------------------------------------- P1: nhiều video một lệnh, hai kiểu API, lỗi lẻ không dừng cả lô

def kiem_p1(m, tam):
    # a) ba video một lệnh, kiểu anthropic
    may = MayChuGia().bat()
    try:
        ra = ban_sao_khuon(m, tam, "p1a")
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "5"), moi_truong(may, "anthropic"))
        can(rc == 0, "chạy 3 video mã %d: %s" % (rc, out[-500:]))
        ok = goi_ok(may)
        can(len(ok) == SO_CANH, "máy chủ giả nhận %d lượt, đúng phải là %d (mỗi cảnh một lượt)" % (len(ok), SO_CANH))
        can(all(1 <= y["so_anh"] <= 2 and y["kieu"] == "anthropic" and y["model"] == "model-gia" and y["khoa"] == KHOA_GIA for y in ok), "yêu cầu gửi lên sai (số ảnh, kiểu API, model hoặc khoá)")
        can(all(y["lenh_co_json"] for y in ok), "lời nhắc không có yêu cầu trả JSON")
        n = kiem_mau_dung(ra)
        can(n == SO_CANH, "chỉ kiểm được %d cảnh" % n)
        kiem_anh_dung(ra, may)
        do_cl = json.loads((ra / "cat-le" / "do.json").read_text(encoding="utf-8"))
        ngan = [c["stt"] for c in do_cl["canh"] if c.get("ghi_chu_anh")]
        can(ngan == [3] and "ảnh mẫu có thể lẫn cảnh bên" in do_cl["canh"][2]["ghi_chu_anh"], "cảnh ngắn 0,6 giây phải có ghi chú ảnh mẫu, các cảnh khác thì không: %s" % ngan)
        can(sum(1 for c in do_cl["canh"] for g in [c.get("ghi_chu_anh")] if g) == 1 and not any(
            c.get("ghi_chu_anh") for t in ("gioi-thieu-noi-that", "ban-tin-ngan") for c in json.loads((ra / t / "do.json").read_text(encoding="utf-8"))["canh"]),
            "ghi chú cảnh ngắn xuất hiện ở cảnh không ngắn")
        can(len(do_cl["canh"][0]["khung"]) == 4 and (ra / "cat-le" / "khung" / "g000630.jpg").exists(), "khung giữa cảnh ngắn chưa được trích riêng")
        can("Cảnh ngắn, ảnh mẫu có thể lẫn cảnh bên: 1" in out, "khối tóm tắt không nói về cảnh ngắn")
        gc_do = [g for t in SU_THAT for g in json.loads((ra / t / "do.json").read_text(encoding="utf-8")).get("ghi_chu", [])]
        if any("bỏ qua dò mặt" in g or "bỏ qua chữ trên hình" in g for g in gc_do):
            can("để trống vì máy chưa cài" in out, "máy thiếu phần tuỳ chọn mà khối tóm tắt không nói cột nào để trống: %s" % out[-600:])
        can("Nhớ: các biến AI_*" in out and "AI_API_KEY" in out and "AI_GIA_VAO_USD_1M" in out, "thiếu lời nhắc biến AI_* (tên biến đang có)")
        chi, xong = doc_so(ra)
        can(len(xong) == SO_CANH and len(chi) == SO_CANH, "sổ có %d dòng xong, %d dòng chi, đúng phải là %d" % (len(xong), len(chi), SO_CANH))
        can(abs(sum(c["usd"] for c in chi) - usd_tu_nhat_ky(may)) < 1e-6, "tiền trong sổ khác tiền tính từ token thật máy chủ báo")
        can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "Trạng thái: XONG" in out, "thiếu khối tóm tắt hoặc không báo XONG")
        can("Lệnh chạy lại" in out and "kich-ban --ra" in out, "thiếu dòng Lệnh chạy lại hoặc bước tiếp")
        tt = json.loads((ra / "tom-tat.json").read_text(encoding="utf-8"))
        can(tt["canh_tong"] == SO_CANH and tt["canh_co_mo_ta_ai"] == SO_CANH and tt["luot_goi_api"] == SO_CANH, "tom-tat.json sai số: %s" % tt)
        bc = (ra / "gioi-thieu-noi-that" / "bang-canh.txt").read_text(encoding="utf-8")
        can("màu đỏ" in bc and "màu vàng" in bc, "bang-canh.txt chưa có cột Mô tả AI")
        quet_khoa(ra, out)
        p1_ra1.ra = ra
        p1_ra1.out = out
    finally:
        may.tat()
    # b) kiểu openai (model chạy tại chỗ), có AI_EXTRA_JSON tắt chế độ nghĩ
    may = MayChuGia().bat()
    try:
        ra = ban_sao_khuon(m, tam, "p1b")
        env = moi_truong(may, "openai", AI_EXTRA_JSON='{"reasoning_effort":"none"}')
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "5", nguon=m.video / "ban-tin-ngan.mp4"), env)
        can(rc == 0, "kiểu openai mã %d: %s" % (rc, out[-400:]))
        ok = goi_ok(may)
        can(len(ok) == 2 and all(y["kieu"] == "openai" and y["so_anh"] == 2 for y in ok), "kiểu openai: %d lượt, %s" % (len(ok), [y["kieu"] for y in ok]))
        can(all(y["co_khoa_nghi"] == ["reasoning_effort"] for y in ok), "AI_EXTRA_JSON không được gộp vào yêu cầu")
        do = json.loads((ra / "ban-tin-ngan" / "do.json").read_text(encoding="utf-8"))
        can(["màu hồng" in do["canh"][0]["mo_ta_ai"]["mo_ta"], "màu nâu" in do["canh"][1]["mo_ta_ai"]["mo_ta"]] == [True, True], "mô tả kiểu openai sai cảnh")
    finally:
        may.tat()
    # c) lỗi lẻ: 429 có Retry-After rồi thử lại được; một cảnh bị từ chối (400) không làm dừng cảnh khác; chạy lại chỉ làm cảnh lỗi; khoá bị che
    may = MayChuGia(loi_theo_stt={1: ("http", 429, {"Retry-After": "0"}), 3: ("http", 400)}).bat()
    try:
        ra = ban_sao_khuon(m, tam, "p1c")
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "5", "--cho-dau", "0.05", nguon=m.video / "ban-tin-ngan.mp4"), moi_truong(may, "anthropic"))
        can(rc == 3, "một cảnh lỗi thì mã thoát phải là 3, máy ra %d: %s" % (rc, out[-400:]))
        can("[LỖI]" in out and "HTTP 400" in out, "không báo cảnh lỗi: %s" % out[-400:])
        can(KHOA_GIA not in out and "***" in out, "khoá API không được che trong thông báo lỗi")
        do = json.loads((ra / "ban-tin-ngan" / "do.json").read_text(encoding="utf-8"))
        can("mo_ta_ai" in do["canh"][0] and "mo_ta_ai" not in do["canh"][1], "cảnh 1 phải có mô tả, cảnh 2 (bị 400) chưa có")
        truoc = len(may.nhat_ky)
        rc2, out2 = chay(lenh_chay(m, ra, "--tran-usd", "5", nguon=m.video / "ban-tin-ngan.mp4"), moi_truong(may, "anthropic"))
        can(rc2 == 0, "chạy lại sau lỗi mã %d: %s" % (rc2, out2[-300:]))
        can(len(may.nhat_ky) - truoc == 1, "chạy lại phải gọi đúng 1 lượt (cảnh lỗi), máy gọi %d" % (len(may.nhat_ky) - truoc))
        do = json.loads((ra / "ban-tin-ngan" / "do.json").read_text(encoding="utf-8"))
        can("màu nâu" in do["canh"][1]["mo_ta_ai"]["mo_ta"], "cảnh 2 sau khi chạy lại phải mô tả đúng")
        quet_khoa(ra, out + out2)
    finally:
        may.tat()


def p1_ra1(*a):
    pass


# ---------------------------------------------------------------- P2: trần chi phí dừng thật

def kiem_p2(m, tam):
    # a) trần 0,05 USD: dừng thật, không vượt, còn chỗ trống nhỏ hơn một lượt xấu nhất
    may = MayChuGia().bat()
    try:
        ra = ban_sao_khuon(m, tam, "p2a")
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "0.05"), moi_truong(may))
        ok = goi_ok(may)
        chi, xong = doc_so(ra)
        tong = sum(c["usd"] for c in chi)
        can(rc == 2, "dừng vì trần phải có mã thoát 2, máy ra %d: %s" % (rc, out[-300:]))
        can("DỪNG để giữ trần" in out, "không báo dừng vì trần")
        can(1 <= len(ok) < SO_CANH, "phải gọi một phần (không phải 0, không phải tất cả): %d lượt" % len(ok))
        can(tong <= 0.05, "tổng tiền %.4f vượt trần 0,05" % tong)
        can(0.05 - tong < 0.03, "dừng quá sớm: còn %.4f USD trống mà không dùng (một lượt xấu nhất cỡ 0,024)" % (0.05 - tong))
        can(len(chi) == len(ok) and abs(tong - usd_tu_nhat_ky(may)) < 1e-6, "sổ chi phí không khớp token thật")
        can("Trạng thái: DỪNG" in out, "khối tóm tắt không báo DỪNG")
        # mô tả đã làm vẫn được ghi vào do.json
        dem_co = sum(1 for p in ra.glob("*/do.json") for c in json.loads(p.read_text(encoding="utf-8"))["canh"] if "mo_ta_ai" in c)
        can(dem_co == len(xong) and dem_co == len(ok), "cảnh đã làm không được ghi vào do.json (%d/%d)" % (dem_co, len(ok)))
        kiem_p2.ra_dung = ra
        kiem_p2.so_goi_dung = len(ok)
        kiem_p2.anh_da_gui = {h for y in ok for h in y["anh_bam"]}
    finally:
        may.tat()
    # b) trần quá thấp: không gọi lượt nào
    may = MayChuGia().bat()
    try:
        ra = ban_sao_khuon(m, tam, "p2b")
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "0.001"), moi_truong(may))
        can(rc == 2 and len(may.nhat_ky) == 0, "trần quá thấp mà vẫn gọi %d lượt (mã %d)" % (len(may.nhat_ky), rc))
        can(not doc_so(ra)[0], "sổ có chi phí dù không gọi lượt nào")
    finally:
        may.tat()
    # c) model đếm token ảnh gấp 3 lần ước tính: máy chỉnh theo token thật nên lượt sau không vượt trần
    may = MayChuGia(he_so_token=3).bat()
    try:
        ra = ban_sao_khuon(m, tam, "p2c")
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "0.05"), moi_truong(may))
        chi, _ = doc_so(ra)
        tong = sum(c["usd"] for c in chi)
        can(rc == 2 and len(goi_ok(may)) == 1, "token thật gấp 3 lần ước tính: phải dừng sau đúng 1 lượt, máy gọi %d (mã %d)" % (len(goi_ok(may)), rc))
        can(tong <= 0.05, "tổng tiền %.4f vượt trần 0,05 dù token thật gấp 3" % tong)
    finally:
        may.tat()
    # d) model "nghĩ" hết token, trả rỗng: dừng sau 2 lượt, có chẩn đoán, tiền vẫn được tính
    may = MayChuGia(rong_het_tran=True).bat()
    try:
        ra = ban_sao_khuon(m, tam, "p2d")
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "5"), moi_truong(may))
        chi, xong = doc_so(ra)
        can(rc == 2 and len(may.nhat_ky) == 2, "model trả rỗng chạm trần: phải dừng sau 2 lượt, máy gọi %d (mã %d)" % (len(may.nhat_ky), rc))
        can("CHẨN ĐOÁN" in out and "AI_EXTRA_JSON" in out and "reasoning_effort" in out, "thiếu chẩn đoán và chỉ dẫn tắt chế độ nghĩ")
        can(len(chi) == 2 and all(c["usd"] > 0 for c in chi) and not xong, "lượt rỗng vẫn tốn tiền, phải ghi vào sổ chi phí (và không ghi là xong)")
    finally:
        may.tat()
    # e) AI_EXTRA_JSON nới trần token ra thì trần chi phí tính theo trần mới
    may = MayChuGia().bat()
    try:
        ra = ban_sao_khuon(m, tam, "p2e")
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "0.05"), moi_truong(may, AI_EXTRA_JSON='{"max_tokens":4000}'))
        can(rc == 2 and len(may.nhat_ky) == 0, "trần token 4000 (xấu nhất 0,2 USD) mà vẫn gọi %d lượt với trần 0,05 (mã %d)" % (len(may.nhat_ky), rc))
    finally:
        may.tat()
    # f) tham số sai bị chặn trước khi gọi API
    may = MayChuGia().bat()
    try:
        ra = ban_sao_khuon(m, tam, "p2f")
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "0"), moi_truong(may))
        can(rc != 0 and "--tran-usd" in out and not may.nhat_ky, "--tran-usd 0 phải bị từ chối")
        e = moi_truong(may, AI_GIA_VAO_USD_1M=None, AI_GIA_RA_USD_1M=None)
        rc, out = chay(lenh_chay(m, ra), e)
        can(rc != 0 and "Thiếu giá" in out and not may.nhat_ky, "địa chỉ riêng mà thiếu giá phải bị từ chối: %s" % out[-200:])
        rc, out = chay(lenh_chay(m, ra), moi_truong(may, AI_EXTRA_JSON="{khong phai json"))
        can(rc != 0 and "AI_EXTRA_JSON" in out and not may.nhat_ky, "AI_EXTRA_JSON sai phải bị từ chối")
        rc, out = chay([MO_RONG, "chay", ra / "khong-co-video.mp4", "--ra", ra, "--yes"], moi_truong(may))
        can(rc != 0 and "Không thấy" in out and not may.nhat_ky, "video không có thật phải bị báo trước khi làm gì")
        rc, out = chay([MO_RONG, "uoc-tinh", m.video, "--ra", ra], moi_truong(may, AI_GIA_VAO_USD_1M="0", AI_GIA_RA_USD_1M="0"))
        can(rc == 0 and "Giá khai bằng 0 (model chạy tại máy): không tốn tiền, trần chi phí không dùng tới." in out and "CHÚ Ý: giá bằng 0" not in out,
            "giá 0 phải được nói bình thường, không giọng báo lỗi: %s" % out[:300])
        rc, out = chay([MO_RONG, "chay", m.video, "--ra", ra], moi_truong(may))   # không có --yes, không có bàn phím
        can(rc != 0 and "xác nhận" in out and not may.nhat_ky, "không có --yes và không có bàn phím thì không được gọi API: %s" % out[-200:])
    finally:
        may.tat()


# ---------------------------------------------------------------- P3: chạy tiếp, không gọi lại cảnh đã xong

def doi_xong(ra, so_xong, han, proc):
    t0 = time.time()
    while time.time() - t0 < han:
        if proc.poll() is not None:
            return False
        if len(doc_so(ra)[1]) >= so_xong:
            return True
        time.sleep(0.3)
    return False


def kiem_p3(m, tam):
    # a) dừng vì trần, nâng trần rồi chạy lại: chỉ gọi phần còn lại, không gọi lại cảnh cũ
    may1 = MayChuGia().bat()
    ra = ban_sao_khuon(m, tam, "p3a")
    try:
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "0.05"), moi_truong(may1))
        can(rc == 2, "lần 1 phải dừng vì trần (mã %d)" % rc)
        xong1 = len(doc_so(ra)[1])
        anh1 = {h for y in goi_ok(may1) for h in y["anh_bam"]}
    finally:
        may1.tat()
    may2 = MayChuGia().bat()
    try:
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "5"), moi_truong(may2))
        can(rc == 0, "lần 2 mã %d: %s" % (rc, out[-300:]))
        ok2 = goi_ok(may2)
        can(len(ok2) == SO_CANH - xong1, "lần 2 phải gọi đúng %d lượt (phần còn lại), máy gọi %d" % (SO_CANH - xong1, len(ok2)))
        can(not ({h for y in ok2 for h in y["anh_bam"]} & anh1), "lần 2 gửi lại ảnh của cảnh đã xong ở lần 1")
        kiem_mau_dung(ra)
        chi, xong = doc_so(ra)
        can(len(xong) == SO_CANH, "sổ chưa đủ %d cảnh xong" % SO_CANH)
        can(abs(sum(c["usd"] for c in chi) - (usd_tu_nhat_ky(may1) + usd_tu_nhat_ky(may2))) < 1e-6, "tiền cộng dồn hai lần không khớp")
        can("dùng lại từ sổ %d" % xong1 in out, "khối tóm tắt không nói rõ số cảnh dùng lại từ sổ")
    finally:
        may2.tat()
    # b) chạy lần ba khi đã xong hết: không gọi gì
    may3 = MayChuGia().bat()
    try:
        rc, out = chay(lenh_chay(m, ra, "--tran-usd", "5"), moi_truong(may3))
        can(rc == 0 and len(may3.nhat_ky) == 0, "đã xong hết mà vẫn gọi %d lượt (mã %d)" % (len(may3.nhat_ky), rc))
    finally:
        may3.tat()
    # c) bị giết giữa chừng (tắt máy): khoá thư mục của tiến trình chết bị bỏ, làm tiếp bằng --nhu-lan-truoc, không gọi lại cảnh đã ghi xong; chạy song song bị chặn
    mayk = MayChuGia(tre=1.0).bat()
    ra = ban_sao_khuon(m, tam, "p3c")
    try:
        env = moi_truong(mayk)
        p = subprocess.Popen([sys.executable] + [str(x) for x in lenh_chay(m, ra, "--tran-usd", "5")], env=env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        co = doi_xong(ra, 2, 120, p)
        can(co, "tiến trình thử không kịp ghi 2 cảnh xong trong 120 giây")
        rc2, out2 = chay(lenh_chay(m, ra, "--tran-usd", "5"), env)
        can(rc2 != 0 and "đang được một lệnh khác dùng" in out2, "chạy song song cùng thư mục phải bị chặn: %s" % out2[-200:])
        p.kill()
        p.wait(30)
        can((ra / ".dang-chay").exists(), "bộ kiểm chưa tạo được tình huống tiến trình chết để lại khoá")
        chi0, xong0 = doc_so(ra)
        n_truoc = len(xong0)
        can(2 <= n_truoc < SO_CANH, "lúc bị giết sổ có %d cảnh xong" % n_truoc)
    finally:
        mayk.tat()
    may4 = MayChuGia().bat()
    try:
        # lượt đang bay lúc bị giết có thể chưa được ghi: được phép gọi lại; cảnh đã ghi xong thì không
        rc, out = chay([MO_RONG, "chay", "--ra", ra, "--nhu-lan-truoc", "--yes"], moi_truong(may4))
        can(rc == 0, "làm tiếp bằng --nhu-lan-truoc mã %d: %s" % (rc, out[-300:]))
        ok4 = goi_ok(may4)
        can(len(ok4) == SO_CANH - n_truoc, "làm tiếp phải gọi đúng %d lượt, máy gọi %d" % (SO_CANH - n_truoc, len(ok4)))
        kiem_mau_dung(ra)
        can(not (ra / ".dang-chay").exists(), "xong rồi mà còn để khoá")
        can("Lệnh chạy lại" in out, "thiếu dòng Lệnh chạy lại")
    finally:
        may4.tat()


# ---------------------------------------------------------------- P4: xuất kịch bản

def kiem_p4(m, tam):
    # a) tệp đã đo sẵn (không cần ffmpeg), có lời .srt
    ra = tam / "p4a"
    rc, out = chay([MO_RONG, "kich-ban", VD / "do-mau", "--ra", ra, "--loi", VD / "do-mau" / "loi.srt"], moi_truong())
    can(rc == 0, "kich-ban mã %d: %s" % (rc, out[-400:]))
    kb = ra / "kich-ban"
    for t in ("do-mau.md", "do-mau.csv", "do-mau.txt"):
        can((kb / t).exists(), "thiếu %s" % t)
    hang = doc_csv(kb / "do-mau.csv")
    can((kb / "do-mau.csv").read_bytes()[:3] == b"\xef\xbb\xbf", "CSV phải ghi utf-8 có BOM để Excel mở đúng dấu")
    can(len(hang) == 6, "CSV phải có 1 dòng tiêu đề và 5 cảnh, có %d dòng" % len(hang))
    tc = {t: i for i, t in enumerate(hang[0])}
    for t in ("Cảnh", "Từ (giây)", "Hình (mô tả AI)", "Chữ trên hình", "Lời", "Ghi chú", "Cú máy"):
        can(t in tc, "CSV thiếu cột %s" % t)
    cs = {r[tc["Cảnh"]]: r for r in hang[1:]}
    can("Hôm nay mình chọn bàn ghế nhé" in cs["2"][tc["Lời"]] and "Hôm nay" not in cs["1"][tc["Lời"]],
        "lời trải qua hai cảnh phải về cảnh có nhiều giây trùng hơn (cảnh 2)")
    can("Xin chào" in cs["1"][tc["Lời"]] and "Hẹn gặp lại" in cs["5"][tc["Lời"]] and "Hai người cùng thử" in cs["4"][tc["Lời"]] and cs["3"][tc["Lời"]] == "",
        "lời xếp sai cảnh")
    can("Nội thất Sao Mai" in cs["1"][tc["Chữ trên hình"]] and "Mẹo chọn bàn ghế" in cs["2"][tc["Chữ trên hình"]] and "Mẹo chọn bàn ghế" in cs["3"][tc["Chữ trên hình"]]
        and "Cảm ơn bạn" in cs["5"][tc["Chữ trên hình"]], "chữ trên hình xếp sai cảnh (chữ hiện ở hai cảnh phải có ở cả hai)")
    can(cs["3"][tc["Hình (mô tả AI)"]] == "" and "chưa có mô tả AI" in cs["3"][tc["Ghi chú"]], "cảnh 3 chưa có mô tả AI phải để trống và ghi chú, không được bịa")
    can("Người bán hàng đứng trước kệ gỗ" in cs["1"][tc["Hình (mô tả AI)"]], "mô tả AI cảnh 1 không có trong CSV")
    md = (kb / "do-mau.md").read_text(encoding="utf-8")
    can(md.count("\n## Cảnh ") == 5 and md.count("(chưa có mô tả AI)") == 1 and "Cảnh chưa có mô tả AI: 3" in md, "Markdown sai số cảnh hoặc không liệt kê cảnh thiếu mô tả")
    can("- Lời: Xin chào các bạn." in md and "- Lời: (không có)" in md, "Markdown thiếu mục Lời")
    txt = (kb / "do-mau.txt").read_text(encoding="utf-8")
    can(txt.count("CẢNH ") == 5 and "(chưa có mô tả AI)" in txt, "TXT sai")
    can("Kịch bản: 1 video, 5 cảnh; cảnh chưa có mô tả AI: 1" in out and "DÁN NGUYÊN KHỐI" in out and "kiem-tra --ra" in out, "khối tóm tắt hoặc bước tiếp sai: %s" % out[-300:])
    # a2) máy thiếu bộ dò mặt và đọc chữ: kịch bản nói rõ hai cột để trống vì sao
    do_thieu = json.loads((VD / "do-mau" / "do.json").read_text(encoding="utf-8"))
    do_thieu["ghi_chu"] = ['chưa có opencv (hoặc là OpenCV 5, bản này đã bỏ bộ dò mặt cổ điển): bỏ qua dò mặt người. Cài bản cũ hơn: pip install "opencv-python-headless<5"',
                           "chưa có pytesseract/Tesseract: bỏ qua chữ trên hình"]
    nguon_thieu = tam / "do-mau-thieu"
    nguon_thieu.mkdir()
    (nguon_thieu / "do.json").write_text(json.dumps(do_thieu, ensure_ascii=False), encoding="utf-8")
    rc, out = chay([MO_RONG, "kich-ban", nguon_thieu, "--ra", tam / "p4a2"], moi_truong())
    can(rc == 0 and "Chú ý: Cột Mặt nhìn thẳng và cột Chữ trên hình để trống vì máy chưa cài opencv" in out and "Tesseract và pytesseract" in out,
        "thiếu opencv/Tesseract mà khối tóm tắt không nói hai cột để trống: %s" % out[-500:])
    # b) khối SRT hỏng được báo, không lặng lẽ bỏ
    hong = tam / "loi-hong.srt"
    hong.write_text((VD / "do-mau" / "loi.srt").read_text(encoding="utf-8") + "\n5\nkhông phải thời gian\nchữ lạc\n", encoding="utf-8")
    ra2 = tam / "p4b"
    rc, out = chay([MO_RONG, "kich-ban", VD / "do-mau", "--ra", ra2, "--loi", hong], moi_truong())
    can(rc == 0 and "bỏ qua 1 khối" in out, "khối SRT hỏng phải được báo: %s" % out[-300:])
    # c) chọn định dạng; định dạng lạ bị từ chối
    ra3 = tam / "p4c"
    rc, out = chay([MO_RONG, "kich-ban", VD / "do-mau", "--ra", ra3, "--dinh-dang", "csv"], moi_truong())
    can(rc == 0 and [p.name for p in (ra3 / "kich-ban").iterdir()] == ["do-mau.csv"], "--dinh-dang csv chỉ được tạo CSV")
    rc, out = chay([MO_RONG, "kich-ban", VD / "do-mau", "--ra", ra3, "--dinh-dang", "pdf"], moi_truong())
    can(rc != 0 and "pdf" in out, "định dạng pdf phải bị từ chối")
    # d) mọi video của một lần chạy (nhiều video, lời theo từng video), dùng kết quả của P1
    ra1 = getattr(p1_ra1, "ra", None)
    can(ra1 is not None and Path(ra1).exists(), "thiếu kết quả của P1 (3 video đã mô tả) để xuất kịch bản cả lô")
    ra4 = tam / "p4d"
    shutil.copytree(ra1, ra4)
    rc, out = chay([MO_RONG, "kich-ban", "--ra", ra4, "--loi", VD / "loi"], moi_truong())
    can(rc == 0, "kich-ban cả lô mã %d: %s" % (rc, out[-300:]))
    kb = ra4 / "kich-ban"
    can((kb / "tat-ca.csv").exists() and (kb / "ban-tin-ngan.md").exists() and (kb / "Mẹo bảo quản (bản 1).md").exists(), "thiếu tệp kịch bản của cả lô (tên có dấu và dấu cách phải chạy được)")
    hang = doc_csv(kb / "tat-ca.csv")
    can(len(hang) == 1 + SO_CANH, "tat-ca.csv phải có %d dòng cảnh, có %d" % (SO_CANH, len(hang) - 1))
    tc = {t: i for i, t in enumerate(hang[0])}
    can(all(r[tc["Hình (mô tả AI)"]].startswith("Cảnh nền màu") for r in hang[1:]), "có cảnh chưa có mô tả trong kịch bản cả lô")
    gt = [r for r in hang[1:] if r[tc["Video"]] == "gioi-thieu-noi-that.mp4"]
    can(len(gt) == 4 and "gỗ sồi" in gt[1][tc["Lời"]] and "Cảm ơn bạn đã xem" in gt[3][tc["Lời"]], "lời của video gioi-thieu-noi-that xếp sai cảnh")
    can("không thấy tệp lời ban-tin-ngan.srt" in out, "video thiếu tệp lời phải được báo")
    can("Cảnh có lời: 3/%d; video thiếu tệp lời:" % SO_CANH in out and "ban-tin-ngan.mp4" in out and "cat-le.mp4" in out, "khối tóm tắt không nêu số cảnh có lời và video thiếu tệp lời: %s" % out[-700:])
    bt = [r for r in hang[1:] if r[tc["Video"]] == "ban-tin-ngan.mp4"]
    can(len(bt) == 2 and all("không có tệp lời" in r[tc["Ghi chú"]] for r in bt), "video thiếu tệp lời phải có ghi chú trong cột Ghi chú của CSV")
    can("- Lời: (không có tệp lời)" in (kb / "ban-tin-ngan.md").read_text(encoding="utf-8") and "không có tệp lời" in (kb / "ban-tin-ngan.txt").read_text(encoding="utf-8"),
        "video thiếu tệp lời phải ghi 'không có tệp lời' trong .md và .txt")
    cl = [r for r in hang[1:] if r[tc["Video"]] == "cat-le.mp4"]
    can(len(cl) == 4 and "ảnh mẫu có thể lẫn cảnh bên" in cl[2][tc["Ghi chú"]] and "ảnh mẫu" not in cl[0][tc["Ghi chú"]], "ghi chú cảnh ngắn phải nằm đúng cảnh 3 của cat-le")
    can("Cảnh ngắn, ảnh mẫu có thể lẫn cảnh bên: 1" in out, "khối kịch bản không nói về cảnh ngắn")
    can("ghi đè" in out, "khối kịch bản phải nói lần xuất sau ghi đè lần trước")
    # e) chưa có mô tả AI (mới đo): kịch bản nói thật là chưa có, không bịa
    ra5 = ban_sao_khuon(m, tam, "p4e")
    rc, out = chay([MO_RONG, "kich-ban", "--ra", ra5], moi_truong())
    can(rc == 0 and ("cảnh chưa có mô tả AI: %d" % SO_CANH) in out, "kịch bản chưa mô tả AI phải nói rõ %d cảnh thiếu: %s" % (SO_CANH, out[-300:]))
    can("(chưa có mô tả AI)" in (ra5 / "kich-ban" / "ban-tin-ngan.md").read_text(encoding="utf-8"), "kịch bản bịa mô tả khi chưa có AI")
    # f) tên tệp có ký tự cấm trên Windows
    sys.path.insert(0, str(GOC / "scripts"))
    import doc_khung_mo_rong as P
    can(P.ten_an_toan('a:b*c?"d<e>f|g\\h/i') == "a-b-c--d-e-f-g-h-i" and P.ten_an_toan("  ..  ") == "video", "ten_an_toan không thay ký tự cấm")


# ---------------------------------------------------------------- P5: lệnh kiem-tra bắt lỗi

def kiem_p5(m, tam):
    ra1 = getattr(p1_ra1, "ra", None)
    can(ra1 is not None and Path(ra1).exists(), "thiếu kết quả của P1 để kiểm")
    ra = tam / "p5"
    shutil.copytree(ra1, ra)
    rc, out = chay([MO_RONG, "kich-ban", "--ra", ra, "--loi", VD / "loi"], moi_truong())
    can(rc == 0, "xuất kịch bản trước khi kiểm lỗi mã %d" % rc)
    rc, out = chay([MO_RONG, "kiem-tra", "--ra", ra, "--tran-usd", "5"], moi_truong())
    can("Cảnh có lời: 3/%d" % SO_CANH in out and "Video thiếu tệp lời (chỉ nêu, không tính là lỗi):" in out and "ban-tin-ngan.mp4" in out,
        "kiem-tra không nêu số cảnh có lời và video thiếu tệp lời: %s" % out[-500:])
    can(rc == 0 and "KIỂM: ĐẠT" in out and "Video đã đo: 4; cảnh: %d; có mô tả AI: %d" % (SO_CANH, SO_CANH) in out, "thư mục đúng mà kiem-tra không báo ĐẠT: %s" % out[-300:])
    # tiền vượt trần
    sao = tam / "p5-tien"
    shutil.copytree(ra, sao)
    with open(sao / "tien-do-ai.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"loai": "chi", "video": "x", "canh": 1, "tv": 1, "tr": 1, "usd": 99.0}) + "\n")
    rc, out = chay([MO_RONG, "kiem-tra", "--ra", sao, "--tran-usd", "5"], moi_truong())
    can(rc == 1 and "VƯỢT trần" in out and "KIỂM: KHÔNG ĐẠT" in out, "tiền vượt trần mà kiem-tra không bắt: %s" % out[-300:])
    # CSV mất một dòng
    sao = tam / "p5-csv"
    shutil.copytree(ra, sao)
    p = sao / "kich-ban" / "gioi-thieu-noi-that.csv"
    d = doc_csv(p)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(d[:-1])
    rc, out = chay([MO_RONG, "kiem-tra", "--ra", sao], moi_truong())
    can(rc == 1 and "số dòng" in out, "CSV thiếu dòng mà kiem-tra không bắt: %s" % out[-300:])
    # mất tệp kịch bản
    sao = tam / "p5-tep"
    shutil.copytree(ra, sao)
    (sao / "kich-ban" / "ban-tin-ngan.md").unlink()
    rc, out = chay([MO_RONG, "kiem-tra", "--ra", sao], moi_truong())
    can(rc == 1 and "thiếu tệp kịch bản ban-tin-ngan.md" in out, "mất tệp kịch bản mà kiem-tra không bắt: %s" % out[-300:])


# ---------------------------------------------------------------- T1 (tuỳ chọn): model thật chạy tại chỗ có nhận ảnh

def kiem_t1(m, tam, model, url):
    ra = tam / "t1"
    nguon = tam / "t1-nguon"
    nguon.mkdir()
    shutil.copy(VD / "ban-tin-ngan.mp4", nguon / "ban-tin-ngan.mp4")
    e = moi_truong(AI_API_URL=url, AI_KIEU="openai", AI_MODEL=model, AI_GIA_VAO_USD_1M="0", AI_GIA_RA_USD_1M="0",
                   AI_EXTRA_JSON='{"reasoning_effort":"none"}')
    rc, out = chay([MO_RONG, "chay", nguon, "--ra", ra, "--yes", "--anh-moi-canh", "1", "--max-tokens", "400", "--het-gio", "600", "--tran-cho", "60"], e, han=2400)
    can(rc == 0, "model tại chỗ mã %d: %s" % (rc, out[-500:]))
    do = json.loads((ra / "ban-tin-ngan" / "do.json").read_text(encoding="utf-8"))
    mo = [(c.get("mo_ta_ai") or {}).get("mo_ta", "") for c in do["canh"]]
    can(all(mo), "model chưa mô tả đủ 2 cảnh: %s" % mo)
    print("          (mô tả của model thật: %s)" % " | ".join(mo))


# ---------------------------------------------------------------- chính

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--model-tai-cho", help="tên model chạy tại chỗ có nhận ảnh, để thử thêm (mã T1)")
    ap.add_argument("--url-tai-cho", default="http://127.0.0.1:11434/v1/chat/completions")
    a = ap.parse_args()
    tam = Path(tempfile.mkdtemp(prefix="kiem-doc-khung-"))
    print("Bộ kiểm doc-khung-hinh-video (%s, Python %s)" % (HE_DIEU_HANH, platform.python_version()), flush=True)
    thieu = []
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        thieu.append("ffmpeg/ffprobe")
    try:
        import PIL  # noqa: F401
        import numpy  # noqa: F401
    except ImportError:
        thieu.append("Pillow/numpy")
    try:
        # P4 đủ chạy không cần ffmpeg (dùng tệp đo sẵn), còn lại cần đo video thật
        m = None
        if not thieu:
            try:
                m = dung_mau(tam)
            except Hong as e:
                for ma, ten in (("L1", "Cơ bản: đo video (doc_khung.py)"), ("L2", "Cơ bản: ước tính chi phí AI (doc_khung.py)"),
                                ("P1", "Mô tả AI hàng loạt nhiều video một lệnh"), ("P2", "Trần chi phí dừng thật trước khi vượt"),
                                ("P3", "Chạy tiếp, không gọi lại cảnh đã xong")):
                    ghi(ma, ten, "CHƯA ĐẠT", "đo video mẫu lỗi: %s" % e)
        else:
            for ma, ten in (("L1", "Cơ bản: đo video (doc_khung.py)"), ("L2", "Cơ bản: ước tính chi phí AI (doc_khung.py)"),
                            ("P1", "Mô tả AI hàng loạt nhiều video một lệnh"), ("P2", "Trần chi phí dừng thật trước khi vượt"),
                            ("P3", "Chạy tiếp, không gọi lại cảnh đã xong")):
                ghi(ma, ten, "BỎ QUA", "thiếu " + ", ".join(thieu))
        if m is not None:
            chay_ma("L1", "Cơ bản: đo video (doc_khung.py)", kiem_l1, tam)
            chay_ma("L2", "Cơ bản: ước tính chi phí AI (doc_khung.py)", kiem_l2, tam)
            chay_ma("P1", "Mô tả AI hàng loạt nhiều video một lệnh", kiem_p1, m, tam)
            chay_ma("P2", "Trần chi phí dừng thật trước khi vượt", kiem_p2, m, tam)
            chay_ma("P3", "Chạy tiếp, không gọi lại cảnh đã xong", kiem_p3, m, tam)
        chay_ma("P4", "Xuất bảng cảnh thành kịch bản (md, csv, txt, kèm lời .srt)", kiem_p4, m, tam) if m is not None else \
            ghi("P4", "Xuất bảng cảnh thành kịch bản (md, csv, txt, kèm lời .srt)", "BỎ QUA", "thiếu " + ", ".join(thieu))
        chay_ma("P5", "Lệnh kiem-tra bắt được lỗi thật (tiền, số dòng, tệp thiếu)", kiem_p5, m, tam) if m is not None else \
            ghi("P5", "Lệnh kiem-tra bắt được lỗi thật (tiền, số dòng, tệp thiếu)", "BỎ QUA", "thiếu " + ", ".join(thieu))
        if a.model_tai_cho:
            if m is None:
                ghi("T1", "Model tại chỗ nhận ảnh", "BỎ QUA", "thiếu " + ", ".join(thieu))
            else:
                chay_ma("T1", "Model tại chỗ %s nhận ảnh và mô tả cảnh" % a.model_tai_cho, kiem_t1, m, tam, a.model_tai_cho, a.url_tai_cho)

        def khong_pycache():
            xau = [str(p.relative_to(GOC)) for p in GOC.rglob("__pycache__")]
            can(not xau, "có __pycache__ trong thư mục skill: %s" % xau[:3])
        chay_ma("L3", "Chạy skill không để lại __pycache__ trong thư mục skill", khong_pycache)
    finally:
        if a.giu:
            print("Giữ thư mục tạm: %s" % tam)
        else:
            shutil.rmtree(tam, ignore_errors=True)
    d = sum(1 for r in KET_QUA if r["ket_qua"] == "ĐẠT")
    c = sum(1 for r in KET_QUA if r["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for r in KET_QUA if r["ket_qua"] == "BỎ QUA")
    if a.json:
        Path(a.json).write_text(json.dumps(KET_QUA, ensure_ascii=False, indent=1), encoding="utf-8")
    print("KẾT QUẢ: %d ĐẠT, %d CHƯA ĐẠT, %d BỎ QUA" % (d, c, b))
    sys.exit(1 if c else 0)


if __name__ == "__main__":
    main()
