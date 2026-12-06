# -*- coding: utf-8 -*-
# ===== KHUNG BỘ KIỂM (giống nhau ở cả sáu skill) =====
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import csv
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SC = SKILL / "scripts"
VD = SKILL / "vi-du"
sys.path.insert(0, str(SC))
import chung                      # noqa: E402  (chung.py nằm cùng skill)
chung.vao_venv()                  # có ~/skill-venv thì chạy lại bằng Python của nó

KQ = []
TAM = None
DANG_CHAY = []


def he_dieu_hanh():
    return "windows" if os.name == "nt" else ("mac" if sys.platform == "darwin" else platform.system().lower())


def ghi(ma, ten, trang_thai, ly_do=""):
    """trang_thai: True = ĐẠT, False = CHƯA ĐẠT, None = BỎ QUA (thiếu thứ bên ngoài)."""
    if trang_thai is True:
        print("ĐẠT       %s %s" % (ma, ten))
    elif trang_thai is None:
        print("BỎ QUA   %s %s: %s" % (ma, ten, ly_do))
    else:
        print("CHƯA ĐẠT  %s %s: %s" % (ma, ten, ly_do))
    KQ.append({"ma": ma, "ten": ten, "ket_qua": "ĐẠT" if trang_thai is True else ("BỎ QUA" if trang_thai is None else "CHƯA ĐẠT"),
               "ly_do": ly_do, "he_dieu_hanh": he_dieu_hanh()})


class Bo(Exception):
    """Ném khi thiếu thứ bên ngoài: phép kiểm in BỎ QUA, không in ĐẠT."""


def moi_truong(them=None):
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    if them:
        e.update(them)
    return e


def chay(script, *args, han=600, cwd=None, env=None, bo_env_bytecode=False):
    """Chạy một script của skill như người dùng sẽ chạy. Trả (mã thoát, toàn bộ chữ in ra)."""
    f = Path(script)
    if not f.is_absolute():
        f = SC / script
    e = moi_truong(env)
    if bo_env_bytecode:
        e.pop("PYTHONDONTWRITEBYTECODE", None)
    try:
        r = subprocess.run([sys.executable, str(f)] + [str(a) for a in args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=han, cwd=str(cwd) if cwd else None, env=e)
    except subprocess.TimeoutExpired:
        return 124, "QUÁ HẠN %d giây" % han
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def doc_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def md5(p):
    return chung.md5_file(p)


def thong_so(p):
    return chung.thong_so(p)


def can_ffmpeg():
    if not shutil.which("ffmpeg") and os.name != "nt":
        raise Bo("ffmpeg")
    try:
        chung.exe("ffmpeg")
    except SystemExit:
        raise Bo("ffmpeg")


def thieu_thu_vien(*ten):
    for t in ten:
        try:
            __import__(t)
        except Exception:
            raise Bo("thư viện Python %s (chạy cai-dat.py)" % t)


def model_co(ten):
    """Model nhận dạng giọng nói small/medium đã có trong NHA/models chưa."""
    return bool(list((chung.NHA / "models" / ("models--Systran--faster-whisper-" + ten)).glob("snapshots/*/model.bin")))


def chay_tung(ds, loc):
    for ma, ten, ham in ds:
        if loc and ma not in loc:
            continue
        t0 = time.time()
        try:
            ket = ham()
            ghi(ma, ten, True if ket in (None, True) else False, "" if ket in (None, True) else str(ket))
        except Bo as e:
            ghi(ma, ten, None, "thiếu %s" % e)
        except AssertionError as e:
            ghi(ma, ten, False, str(e) or "điều kiện kiểm không đúng")
        except Exception as e:
            ghi(ma, ten, False, "%s: %s" % (type(e).__name__, str(e)[:300]))
        if os.environ.get("KIEM_IN_GIO"):
            print("    (%s mất %.0f giây)" % (ma, time.time() - t0))


def ket_thuc(args):
    d = sum(1 for k in KQ if k["ket_qua"] == "ĐẠT")
    c = sum(1 for k in KQ if k["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for k in KQ if k["ket_qua"] == "BỎ QUA")
    print("KẾT QUẢ: %d ĐẠT, %d CHƯA ĐẠT, %d BỎ QUA" % (d, c, b))
    if args.json:
        Path(args.json).write_text(json.dumps(KQ, ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if c else 0


def khoi_dong(mo_ta):
    global TAM
    ap = argparse.ArgumentParser(description=mo_ta)
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="không xoá thư mục tạm khi xong")
    ap.add_argument("--chi", help="chỉ chạy các mã này, cách nhau dấu phẩy (ví dụ P1,P3)")
    args = ap.parse_args()
    TAM = Path(tempfile.mkdtemp(prefix="kiem-"))
    return args, (set(x.strip() for x in args.chi.split(",")) if args.chi else None)


def don(args):
    if args.giu:
        print("Giữ thư mục tạm: %s" % TAM)
    else:
        shutil.rmtree(TAM, ignore_errors=True)


def kiem_cai_dat_model(co_dung):
    """cai-dat.py --chi-kiem luôn in cả hai dòng model (dò người, dò tư thế); skill không dựng video ghi rõ tư thế KHÔNG cần."""
    rc, out = chay("cai-dat.py", "--chi-kiem", han=120)
    assert "model dò người:" in out and "model dò tư thế:" in out, "bảng kiểm máy phải liệt kê model dò người và model dò tư thế: " + out[-600:]
    dong = [x for x in out.splitlines() if "model dò tư thế:" in x][0]
    assert ("KHÔNG cần" in dong) == (not co_dung), "dòng tư thế %s: %s" % ("của skill có dựng phải nói có/chưa có" if co_dung else "của skill không dựng phải nói KHÔNG cần", dong)
    assert rc in (0, 1)


def khong_chu_rieng():
    """Chữ in ra/gợi ý/hướng dẫn của skill không còn từ riêng của một kiểu kênh cụ thể (danh sách từ dò nằm ngay dưới). Mã loại cảnh và giọng mẫu trong vi-du/ được giữ;
    chỉ soát mã nguồn script và SKILL.md."""
    rieng = ("người chạy", "cảnh chạy", "buổi chạy", "giày", "cận chân", "chạy bộ", "chân nhoè", "chân bước", "độ nét chân")
    sai = []
    for f in sorted((SKILL / "scripts").glob("*.py")) + [SKILL / "SKILL.md"]:
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8")
        sai += ["%s: %s" % (f.name, w) for w in rieng if w in t]
    assert not sai, "còn từ riêng của một kiểu kênh cụ thể trong chữ in ra/hướng dẫn: %s" % sai


def kiem_cau_trong_skill(*cau):
    """SKILL.md của skill phải có các câu luật này (kiểm bằng cụm chữ; luật hành vi của trợ lý không chạy thử được bằng máy)."""
    t = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    thieu = [c for c in cau if c not in t]
    assert not thieu, "SKILL.md thiếu câu luật: %s" % thieu


def khong_pycache():
    """Không có __pycache__ trong thư mục skill sau khi chạy; chữ in ra không còn từ riêng của một kiểu kênh cụ thể."""
    co = [str(p) for p in SKILL.rglob("__pycache__")]
    assert not co, "còn __pycache__ trong thư mục skill: %s" % co[:3]
    khong_chu_rieng()
# ===== HẾT KHUNG =====

# ===== BỘ KIỂM RIÊNG CỦA footage-manager =====
import datetime as dt

CLIPS = ["CLIP_0001.mp4", "CLIP_0002.mp4", "CLIP_0003.mp4", "CLIP_0004.mp4"]
COT17 = ["ten", "ten_goc", "ngay_quay", "gio_quay", "nguon_ngay", "thoi_luong_giay", "do_phan_giai", "fps", "codec", "co_am_thanh",
         "am_luong_db", "co_tieng_noi", "md5", "dung_luong_mb", "duong_dan_goc", "trang_thai_drive", "xem_nhe"]


def chuan_bi_clip(ten):
    d = TAM / ten
    d.mkdir()
    for c in CLIPS:
        shutil.copy2(VD / "clip-tho" / c, d / c)
    return d


def ten_mong_doi(f):
    """Tên chuẩn mà người dùng phải thấy: giờ quay (creation_time) theo múi giờ của máy."""
    tl = thong_so(f)["tao_luc"]
    if not tl:
        return None
    d = dt.datetime.fromisoformat(tl.replace("Z", "+00:00"))
    return d.astimezone().strftime("%Y-%m-%d_%H%M%S")


def du_an_da_quet(ten, xem_nhe=True):
    """Quét bộ clip mẫu vào một dự án mới, trả (thư mục clip, thư mục dự án, lần chạy)."""
    nguon = chuan_bi_clip("tho-" + ten)
    da = TAM / ("da-" + ten)
    rc, out = chay("quet.py", nguon, "--du-an", da, *(["--xem-nhe"] if xem_nhe else []), han=900)
    assert rc == 0, "quet.py lỗi (mã %d): %s" % (rc, out[-400:])
    return nguon, da, out


_CHUNG = {}


def du_an_chung():
    """Một dự án đã quét (không kèm xem nhẹ), dùng chung cho các phép kiểm không cần quét lại."""
    if "v" not in _CHUNG:
        _CHUNG["v"] = du_an_da_quet("chung", xem_nhe=False)
    return _CHUNG["v"]


def p1():
    can_ffmpeg()
    thieu_thu_vien("numpy")
    nguon = chuan_bi_clip("tho1")
    da = TAM / "da1"
    rc, out = chay("quet.py", nguon, "--du-an", da, "--chay-kho")
    assert rc == 0 and "CHẠY KHÔ XONG" in out, "chạy khô lỗi: " + out[-300:]
    assert not da.exists(), "chạy khô mà đã tạo thư mục dự án (phải không ghi gì)"
    assert "2026-" in out
    rc, out = chay("quet.py", nguon, "--du-an", da, han=900)
    assert rc == 0, "quét thật lỗi: " + out[-400:]
    rows = doc_csv(da / "so-source.csv")
    assert len(rows) == 4, "sổ có %d dòng, phải 4" % len(rows)
    assert list(rows[0].keys()) == COT17, "sổ phải đủ 17 cột đúng thứ tự, đang là %s" % list(rows[0].keys())
    theo = {r["ten_goc"]: r for r in rows}
    for c in CLIPS[:3]:
        mong = ten_mong_doi(nguon / c)
        r = theo[c]
        assert r["ten"] == mong, "%s phải đặt tên %s, đang là %s" % (c, mong, r["ten"])
        assert r["nguon_ngay"] == "creation_time", "%s: nguon_ngay=%s" % (c, r["nguon_ngay"])
    assert theo["CLIP_0004.mp4"]["nguon_ngay"] == "gio-sua-file", "clip không ghi giờ quay phải ghi gio-sua-file"
    assert "gio-sua-file" in out and "hỏi người dùng" in out, "thiếu cảnh báo clip tên theo giờ sửa file"
    for c in CLIPS:
        r = theo[c]
        f = da / "source" / (r["ten"] + ".mp4")
        assert f.exists(), "thiếu %s trong source/" % f.name
        assert md5(f) == r["md5"] == md5(nguon / c), "%s: md5 trong sổ/bản chép/bản gốc không khớp" % c
        ts = thong_so(nguon / c)
        assert abs(float(r["thoi_luong_giay"]) - ts["dai"]) < 0.2, "%s: thời lượng sổ %s, thật %.1f" % (c, r["thoi_luong_giay"], ts["dai"])
        assert r["do_phan_giai"] == "%dx%d" % (ts["w"], ts["h"])
        assert (nguon / c).exists() and md5(nguon / c) == md5(VD / "clip-tho" / c), "file gốc bị đổi"
    # lệnh in ra cho bước tiếp phải là lệnh thật (có nháy kép, đúng thư mục dự án), không phải tên giữ chỗ
    assert "Lệnh chạy lại" in out and str(da) in out and "BƯỚC TIẾP" in out
    assert "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "- Số clip trong sổ: 4" in out and "- Clip không có âm thanh: 1" in out, "thiếu khối tóm tắt đúng số: " + out[-900:]


def p2():
    can_ffmpeg()
    nguon, da, _ = du_an_chung()
    shutil.copy2(nguon / CLIPS[0], nguon / "BAN_SAO.mp4")        # cùng nội dung, tên khác
    truoc = (da / "so-source.csv").read_bytes()
    rc, out = chay("quet.py", nguon, "--du-an", da, han=900)
    assert rc == 0, out[-300:]
    assert out.count("ĐÃ CÓ trong sổ") == 5, "chạy lại phải bỏ qua 5 tệp (4 clip + bản sao), in: " + out[-500:]
    assert (da / "so-source.csv").read_bytes() == truoc, "chạy lại đã đổi sổ"
    assert len(list((da / "source").glob("*.mp4"))) == 4 and not [f for f in (da / "source").glob("*.mp4") if f.stem.endswith("_2")], "chạy lại tạo thêm bản trùng"   # tên theo giờ quay (…_20xxxx) nên không dò "*_2*"
    # chạy khô khi sổ đã có: dò trùng md5 như chạy thật, báo đúng 0 clip mới (không báo "_2" như clip mới)
    truoc = (da / "so-source.csv").read_bytes()
    rc, out = chay("quet.py", nguon, "--du-an", da, "--chay-kho", han=900)
    assert rc == 0, out[-300:]
    assert out.count("ĐÃ CÓ trong sổ") == 5 and "sẽ có 0 clip mới, 5 clip đã có trong sổ" in out and " -> " not in out, "chạy khô khi sổ đã có phải báo 0 clip mới, 5 đã có: " + out[-600:]
    assert (da / "so-source.csv").read_bytes() == truoc and len(list((da / "source").glob("*.mp4"))) == 4, "chạy khô đã ghi gì đó"


def p3():
    can_ffmpeg()
    nguon, da, _ = du_an_chung()
    theo = {r["ten_goc"]: r for r in doc_csv(da / "so-source.csv")}
    assert theo["CLIP_0001.mp4"]["co_tieng_noi"] == "co" and theo["CLIP_0002.mp4"]["co_tieng_noi"] == "co", "clip có giọng nói phải ghi co"
    assert theo["CLIP_0003.mp4"]["co_am_thanh"] == "co" and theo["CLIP_0003.mp4"]["co_tieng_noi"] == "khong", "clip chỉ có tiếng gió phải ghi co_tieng_noi=khong"
    assert theo["CLIP_0004.mp4"]["co_am_thanh"] == "khong" and theo["CLIP_0004.mp4"]["co_tieng_noi"] == "khong", "clip không có đường tiếng phải ghi co_am_thanh=khong"
    assert -40 < float(theo["CLIP_0001.mp4"]["am_luong_db"]) < -10, "âm lượng clip có giọng: %s" % theo["CLIP_0001.mp4"]["am_luong_db"]


def p4():
    can_ffmpeg()
    nguon, da, out = du_an_da_quet("xn", xem_nhe=True)
    for r in doc_csv(da / "so-source.csv"):
        f = da / "xem-nhe" / (r["ten"] + ".mp4")
        assert f.exists() and r["xem_nhe"] == "xem-nhe/%s.mp4" % r["ten"], "thiếu bản xem nhẹ của %s" % r["ten"]
        ts = thong_so(f)
        ts0 = thong_so(nguon / r["ten_goc"])
        ngan = min(ts["w"], ts["h"])
        assert ngan == 540, "%s: cạnh ngắn bản xem nhẹ phải 540, đang là %d (%dx%d)" % (r["ten"], ngan, ts["w"], ts["h"])
        assert abs(ts["dai"] - ts0["dai"]) < 0.3, "%s: độ dài bản xem nhẹ lệch" % r["ten"]
        assert (ts["w"] > ts["h"]) == (ts0["w"] > ts0["h"]), "%s: bản xem nhẹ đổi chiều khung" % r["ten"]


def p5():
    can_ffmpeg()
    nguon, da, out = du_an_da_quet("tiep", xem_nhe=False)
    assert not (da / "xem-nhe").exists() or not list((da / "xem-nhe").glob("*.mp4")), "chưa xin xem nhẹ mà đã làm"
    truoc = {r["ten"] for r in doc_csv(da / "so-source.csv")}
    rc, out = chay("quet.py", nguon, "--du-an", da, "--xem-nhe", han=900)
    assert rc == 0, out[-300:]
    rows = doc_csv(da / "so-source.csv")
    assert {r["ten"] for r in rows} == truoc and len(rows) == 4, "chạy lại kèm --xem-nhe làm thay đổi danh sách clip"
    assert len(list((da / "xem-nhe").glob("*.mp4"))) == 4 and all(r["xem_nhe"] for r in rows), "chạy lại kèm --xem-nhe phải làm nốt 4 bản xem nhẹ"
    assert "bản xem nhẹ còn thiếu" in out


def p6():
    can_ffmpeg()
    # (a) thư mục không có clip
    rong = TAM / "rong"
    rong.mkdir()
    rc, out = chay("quet.py", rong, "--du-an", TAM / "da-rong")
    assert rc == 1 and "Không thấy clip" in out, "thư mục rỗng phải báo lỗi mã 1: rc=%d %s" % (rc, out[-200:])
    # (b) đổi tên ngoài thư mục source, và thiếu --dong-y
    nguon = chuan_bi_clip("tho6")
    rc, out = chay("quet.py", nguon, "--du-an", TAM / "da6", "--che-do", "doi-ten", "--dong-y")
    assert rc == 1 and "chỉ dùng khi thư mục clip chính là" in out, "doi-ten ngoài source phải bị từ chối: " + out[-200:]
    da7 = TAM / "da7"
    (da7 / "source").mkdir(parents=True)
    shutil.copy2(VD / "clip-tho" / CLIPS[0], da7 / "source" / CLIPS[0])
    rc, out = chay("quet.py", da7 / "source", "--du-an", da7, "--che-do", "doi-ten")
    assert rc == 1 and "đồng ý" in out and (da7 / "source" / CLIPS[0]).exists(), "doi-ten thiếu --dong-y phải bị từ chối và không đổi gì"
    rc, out = chay("quet.py", da7 / "source", "--du-an", da7, "--che-do", "doi-ten", "--dong-y")
    ten_moi = ten_mong_doi(VD / "clip-tho" / CLIPS[0])
    assert rc == 0 and (da7 / "source" / (ten_moi + ".mp4")).exists() and not (da7 / "source" / CLIPS[0]).exists(), "doi-ten --dong-y phải đổi tên: " + out[-300:]
    # (c) một clip hỏng + một tệp đuôi lạ: clip tốt vẫn vào sổ, mã thoát 1, đuôi lạ bị nêu tên
    hon = TAM / "hon"
    hon.mkdir()
    shutil.copy2(VD / "clip-tho" / CLIPS[0], hon / CLIPS[0])
    shutil.copy2(VD / "clip-tho" / CLIPS[1], hon / CLIPS[1])
    (hon / "HONG.mp4").write_text("khong phai video", encoding="utf-8")
    (hon / "quay-them.mxf").write_bytes(b"\x00" * 2048)
    rc, out = chay("quet.py", hon, "--du-an", TAM / "da-hon", han=900)
    assert rc == 1, "có clip hỏng thì mã thoát phải khác 0, đang là %d" % rc
    assert "LỖI HONG.mp4" in out, "phải nêu tên clip hỏng"
    assert "quay-them.mxf" in out and "KHÔNG được quét" in out, "tệp đuôi lạ phải được nêu tên, không bỏ qua lặng lẽ"
    assert len(doc_csv(TAM / "da-hon" / "so-source.csv")) == 2, "clip tốt phải vẫn vào sổ khi một clip lỗi"


def _rclone():
    p = shutil.which("rclone")
    if not p and os.name == "nt":
        goc = Path(os.environ.get("LOCALAPPDATA") or "") / "Programs" / "rclone"
        ung = sorted(goc.glob("**/rclone.exe"))
        p = str(ung[-1]) if ung else None
    if not p:
        raise Bo("rclone (cài khi cần đẩy Drive: xem `drive.py huong-dan`)")
    return p


def p7():
    """Đẩy Drive bằng rclone: thử với remote kiểu `local` của rclone (cùng lệnh, không cần tài khoản Google)."""
    can_ffmpeg()
    _rclone()
    nguon, da, out = du_an_da_quet("drive", xem_nhe=False)
    conf = TAM / "rclone.conf"
    conf.write_text("[thu]\ntype = local\n", encoding="utf-8")
    kho = TAM / "kho-drive"
    kho.mkdir()
    env = {"RCLONE_CONFIG": str(conf)}
    dich = "thu:%s" % (kho / "vs").as_posix()
    rc, o = chay("drive.py", "kiem", "thu", "--du-an", da, env=env, han=120)
    assert rc == 0 and "Kết nối thu: OK" in o, "kiem: " + o[-300:]
    rc, o = chay("drive.py", "kiem", "khong-co", env=env, han=120)
    assert rc == 1 and "Không có remote" in o, "remote sai phải báo lỗi: " + o[-300:]
    rc, o = chay("drive.py", "day", dich, "--du-an", da, "--thu", env=env, han=300)
    assert rc == 0 and not (kho / "vs").exists(), "chạy thử --thu mà đã tạo thư mục trên Drive"
    rc, o = chay("drive.py", "day", dich, "--du-an", da, env=env, han=300)
    assert rc == 0 and len(list((kho / "vs" / "source").glob("*.mp4"))) == 4, "đẩy thật phải có 4 clip trên kho: " + o[-300:]
    rc, o = chay("drive.py", "day-so", dich, "--du-an", da, env=env, han=300)
    assert rc == 0 and (kho / "vs" / "so-source.csv").exists(), "chưa đẩy sổ: " + o[-300:]
    rc, o = chay("drive.py", "xac-minh", dich, "--du-an", da, env=env, han=300)
    assert rc == 0 and "Khớp md5: 4" in o, "xác minh phải khớp 4: " + o[-300:]
    assert all(r["trang_thai_drive"] == "da-day-khop-md5" for r in doc_csv(da / "so-source.csv")), "sổ phải ghi da-day-khop-md5"
    # hỏng một bản trên Drive: phải bị bắt LECH-md5 và KHÔNG được liệt vào danh sách xoá
    hong = next((kho / "vs" / "source").glob("*.mp4"))
    with open(hong, "ab") as f:
        f.write(b"x")
    rc, o = chay("drive.py", "xac-minh", dich, "--du-an", da, env=env, han=300)
    assert rc == 1 and "LỆCH md5" in o, "bản hỏng trên Drive phải bị báo LỆCH md5 và mã thoát 1: " + o[-300:]
    rc, o = chay("drive.py", "giai-phong", dich, "--du-an", da, env=env, han=300)
    assert "Có 3 clip" in o and "CHƯA XOÁ GÌ" in o, "chỉ 3 clip khớp mới được liệt kê, và chưa được xoá: " + o[-400:]
    assert len(list((da / "source").glob("*.mp4"))) == 4, "giai-phong khi chưa có --dong-y đã xoá file"
    rc, o = chay("drive.py", "giai-phong", dich, "--du-an", da, "--dong-y", env=env, han=300)
    assert rc == 0 and len(list((da / "source").glob("*.mp4"))) == 1, "--dong-y phải xoá đúng 3 bản khớp, giữ bản lệch: " + o[-300:]
    assert hong.exists()


def p8():
    rc, out = chay("cai-dat.py", "--chi-kiem", han=120)
    assert "KIỂM MÁY" in out and "ffmpeg" in out and "model nhận dạng giọng nói small" in out, "cai-dat.py --chi-kiem không in bảng kiểm máy: " + out[-300:]
    assert rc in (0, 1)
    kiem_cai_dat_model(False)


def p9():
    """Khoá liên tiến trình (chung.khoa): khoá do tiến trình đã chết giữ thì gỡ ngay (không đợi 1 giờ); tiến trình còn sống giữ thì phải đợi."""
    ten = "kiem-chet-%d" % os.getpid()
    f = Path(tempfile.gettempdir()) / ("edit-ai-%s.lock" % ten)
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    chet = p.pid
    assert chung.tien_trinh_song(os.getpid()) is True and chung.tien_trinh_song(chet) is False, "tien_trinh_song nhận sai tiến trình sống/chết"
    f.write_text(str(chet), encoding="utf-8")
    try:
        t0 = time.time()
        with chung.khoa(ten):
            assert f.read_text(encoding="utf-8").strip() == str(os.getpid()), "khoá phải ghi pid của tiến trình đang giữ"
        assert time.time() - t0 < 5 and not f.exists(), "khoá của tiến trình đã chết phải gỡ ngay (mất %.1f giây, còn tệp: %s)" % (time.time() - t0, f.exists())
        ma = "import sys, time\nsys.path.insert(0, %r)\nimport chung\nwith chung.khoa(%r):\n    print('GIU', flush=True)\n    time.sleep(5)\n" % (str(SC), ten)
        giu = subprocess.Popen([sys.executable, "-c", ma], stdout=subprocess.PIPE, text=True, env=moi_truong())
        try:
            assert giu.stdout.readline().strip() == "GIU", "tiến trình giữ khoá không khởi động được"
            t1 = time.time()
            with chung.khoa(ten):
                cho = time.time() - t1
            assert cho >= 2.5, "khoá do tiến trình còn sống giữ mà chỉ đợi %.1f giây" % cho
        finally:
            giu.kill()
            giu.wait()
    finally:
        try:
            f.unlink()
        except Exception:
            pass


def p10():
    for s in sorted(SC.glob("*.py")):
        if s.name in ("chung.py", "cai-dat.py"):
            continue
        rc, out = chay(s, "--help", bo_env_bytecode=True, han=120)
        assert rc == 0 and "usage" in out.lower(), "%s --help lỗi: %s" % (s.name, out[-200:])
    chay("cai-dat.py", "--chi-kiem", bo_env_bytecode=True, han=120)
    khong_pycache()


def main():
    args, loc = khoi_dong("Bộ kiểm footage-manager")
    try:
        chay_tung([
            ("P1", "Quét clip, đặt tên theo giờ quay, sổ 17 cột, chạy khô không ghi gì", p1),
            ("P2", "Chạy lại không làm thêm gì (trùng md5 bị bỏ qua, kể cả bản sao tên khác)", p2),
            ("P3", "Dò tiếng nói thô: có giọng, chỉ gió, không có đường tiếng", p3),
            ("P4", "Bản xem nhẹ 540p đúng chiều khung, đúng độ dài", p4),
            ("P5", "Chạy lại kèm --xem-nhe chỉ làm nốt bản xem nhẹ còn thiếu", p5),
            ("P6", "Bắt lỗi: thư mục rỗng, đổi tên thiếu đồng ý, clip hỏng, đuôi lạ", p6),
            ("P7", "Đẩy Drive qua rclone (thử bằng remote local): đẩy thử, đẩy thật, đẩy sổ, xác minh md5, bắt bản lệch, giải phóng", p7),
            ("P8", "cai-dat.py --chi-kiem in bảng kiểm máy", p8),
            ("P9", "Khoá liên tiến trình: khoá của tiến trình đã chết được gỡ ngay, tiến trình còn sống giữ thì phải đợi", p9),
            ("P10", "Mọi script chạy không để __pycache__ trong thư mục skill", p10),
        ], loc)
    finally:
        don(args)
    return ket_thuc(args)


if __name__ == "__main__":
    sys.exit(main())
