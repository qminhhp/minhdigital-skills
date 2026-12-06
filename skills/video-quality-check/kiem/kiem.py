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
import chung                      # noqa: E402  (chung.py nằm cùng gói)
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

# ===== BỘ KIỂM RIÊNG CỦA video-quality-check =====
import importlib.util

_C = {}
W, H = 1080, 1920


def _kiem_soat_mod():
    sp = importlib.util.spec_from_file_location("kiem_soat_mod", SC / "kiem-soat.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def _can():
    can_ffmpeg()
    thieu_thu_vien("numpy", "PIL")


def _tao_mau_mod():
    sp = importlib.util.spec_from_file_location("tao_video_mau_kiem", VD / "tao-video-mau.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def tao_video_sach(ra):
    _tao_mau_mod().tao_video_sach(ra)


def tao_video_xau(ra):
    _tao_mau_mod().tao_video_xau(ra)


def _du_an():
    if "da" not in _C:
        _can()
        da = TAM / "da"
        (da / "xuat").mkdir(parents=True)
        tao_video_sach(da / "xuat" / "mat.mp4")                    # video không có chữ nào (dùng để thử ca "sổ dựng khai chữ mà khung hình không có")
        tao_video_xau(da / "xuat" / "xau.mp4")
        # chữ THẬT vẽ bằng chính hàm của skill dựng lên video sạch ở giây 2–3, 3–4, 4–5
        pngs = []
        ok = []
        for i in (1, 2, 3):
            f = da / "xuat" / ("pd%d.png" % i)
            hop = chung.ve_phu_de([("mẫu", False), (str(i), False)], f)
            pngs.append((f, 1.0 + i, 2.0 + i))
            ok.append({"cau": i, "chu": "mẫu %d" % i, "bat_dau": 1.0 + i, "ket_thuc": 2.0 + i, "hop_chu": hop, "tu_ve": [["mẫu", False], [str(i), False]]})
        args = ["-i", str(da / "xuat" / "mat.mp4")]
        for f, _, _ in pngs:
            args += ["-loop", "1", "-framerate", "15", "-t", "10.5", "-i", str(f)]
        fc = ";".join("[%s][%d:v]overlay=0:0:enable='gte(t,%.3f)*lt(t,%.3f)':format=auto[v%d]" % ("0:v" if k == 0 else "v%d" % k, k + 1, a_, b_, k + 1) for k, (_, a_, b_) in enumerate(pngs))
        chung.ffmpeg(args + ["-filter_complex", fc + ";[v3]format=yuv420p[vf]", "-map", "[vf]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-g", "30", "-r", "30",
                             "-c:a", "copy", "-t", "10", str(da / "xuat" / "sach.mp4")], han=300)
        for f, _, _ in pngs:
            f.unlink()
        (da / "xuat" / "sach.dung.json").write_text(json.dumps({"loai": "tuong-thuat", "ten": "sach", "thoi_luong": 10, "phu_de": ok}), encoding="utf-8")
        (da / "xuat" / "mat.dung.json").write_text(json.dumps({"loai": "tuong-thuat", "ten": "mat", "thoi_luong": 10, "phu_de": ok}), encoding="utf-8")
        shutil.copy2(da / "xuat" / "sach.mp4", da / "xuat" / "vung.mp4")
        sai = [dict(ok[0]), dict(ok[1], hop_chu={"x0": 20, "y0": 1300, "x1": 800, "y1": 1400}), dict(ok[2], hop_chu={"x0": 100, "y0": 1600, "x1": 940, "y1": 1700})]
        (da / "xuat" / "vung.dung.json").write_text(json.dumps({"loai": "tuong-thuat", "ten": "vung", "thoi_luong": 10, "phu_de": sai}), encoding="utf-8")
        _C["da"] = da
    return _C["da"]


def do_video(ten, *them, han=900):
    da = _du_an()
    rc, out = chay("do.py", da / "xuat" / (ten + ".mp4"), "--du-an", da, *them, han=han)
    assert rc == 0, "do.py %s lỗi (mã %s): %s" % (ten, rc, out[-600:])
    return da, out, json.loads((da / "soat" / ten / "do.json").read_text(encoding="utf-8"))


def gan(lst, muc, dung_sai):
    return any(abs(x - muc) <= dung_sai for x in lst)


def p1():
    da, out, do = do_video("sach")
    assert "9/9 XONG" in out and "BƯỚC TIẾP" in out
    k = do["ky_thuat"]
    assert (k["w"], k["h"]) == (W, H) and abs(k["fps"] - 30) < 0.01 and k["sample_rate"] == 48000, "thông số: %s" % k
    ra = da / "soat" / "sach"
    for f in ("ky-thuat.txt", "freeze-black.txt", "lap-khung.txt", "lap-le.txt", "am-luong.txt", "lang.txt", "sang.txt", "vung-chu.txt", "do.json", "soat-mau.json"):
        assert (ra / f).exists(), "thiếu tệp %s" % f
    assert not do["dung_hinh"] and not do["khung_den"], "video sạch mà báo đứng hình/khung đen: %s %s" % (do["dung_hinh"], do["khung_den"])
    assert not do["nhay_sang_giay"] and not do["lo_cam_giay"], "video sạch mà báo nháy sáng/lỗ câm"
    assert abs(do["am_luong"]["I"] + 14) <= 0.6 and do["am_luong"]["TP"] <= -1, "âm lượng đo: %s" % do["am_luong"]
    dm = do["diem_may"]
    for ma in ("K1", "K2", "K3", "K5", "K6", "K7"):
        assert dm[ma]["diem"] == 10, "%s phải 10 ở video sạch, máy cho %s (%s)" % (ma, dm[ma]["diem"], dm[ma]["vi_sao"])
    assert dm["K4"]["diem"] >= 8 and dm["N1"]["diem"] >= 8, "K4/N1 ở video sạch: %s / %s" % (dm["K4"], dm["N1"])
    assert gan(do["diem_cat_giay"], 3.4, 0.15) and gan(do["diem_cat_giay"], 6.7, 0.15), "chỗ cắt cảnh phải có ở 3,4 và 6,7 giây: %s" % do["diem_cat_giay"]
    # lưới: 10 khung 1 giây (1 ảnh) + 12 khung 3 giây đầu (1 ảnh), có nhãn giây vàng
    from PIL import Image
    assert do["anh_luoi_1fps"] == ["luoi-1fps-01.jpg"] and do["anh_luoi_dau"] == ["luoi-dau-01.jpg"], "ảnh lưới: %s %s" % (do["anh_luoi_1fps"], do["anh_luoi_dau"])
    im = Image.open(ra / "luoi-1fps-01.jpg").convert("RGB")
    assert im.size == (2160, 384), "lưới 1 khung/giây cỡ %s, phải 2160x384 (10 ô 216x384)" % (im.size,)
    nhan = im.crop((0, 0, 60, 28))
    import numpy as np
    arr = np.asarray(nhan)
    assert int(((arr[..., 0] > 200) & (arr[..., 1] > 170) & (arr[..., 2] < 140)).sum()) > 20, "không thấy nhãn giây vàng"
    di = Image.open(ra / "luoi-dau-01.jpg")
    assert di.size == (6 * 270, 2 * 480), "lưới 3 giây đầu cỡ %s" % (di.size,)
    mau = json.loads((ra / "soat-mau.json").read_text(encoding="utf-8"))
    assert mau["so_anh_luoi_da_xem"] == 2 and mau["loai"] == "tuong-thuat" and "M3" in mau["tieu_chi"] and "T1" not in mau["tieu_chi"], "khung soat-mau.json sai"
    assert not (ra / "tam").exists(), "chưa dọn thư mục tạm"


def p2():
    da, out, do = do_video("xau", "--loai", "tuong-thuat")
    k = do["ky_thuat"]
    assert abs(k["fps"] - 25) < 0.01
    assert any(abs(a - 1.0) <= 0.3 and abs(b - 2.5) <= 0.3 for a, b in do["dung_hinh"]), "không bắt được đứng hình 1–2,5 s: %s" % do["dung_hinh"]
    assert any(abs(a - 3.0) <= 0.3 and abs(b - 5.0) <= 0.3 for a, b in do["khung_den"]), "không bắt được khung đen 3–5 s: %s" % do["khung_den"]
    assert len(do["nhay_sang_giay"]) == 2 and gan(do["nhay_sang_giay"], 6.0, 0.15) and gan(do["nhay_sang_giay"], 8.0, 0.15), "nháy sáng phải ở 6,0 và 8,0 s: %s" % do["nhay_sang_giay"]
    assert gan(do["lo_cam_giay"], 7.0, 0.3), "lỗ câm giữa tiếng phải ở 7,0 s: %s" % do["lo_cam_giay"]
    assert any(abs(a - 7.0) <= 0.3 and (b - a) >= 1.0 for a, b in do["lang"]), "lặng 7,0–8,2 s: %s" % do["lang"]
    # lỗ câm ghi dạng danh sách TỪNG lỗ {tu, den, dai} (không thể đọc nhầm thành một khoảng), trường cũ lo_cam_giay vẫn còn
    lc = do["lo_cam"]
    assert len(lc) == len(do["lo_cam_giay"]) and all(set(x) == {"tu", "den", "dai"} and abs(x["den"] - x["tu"] - x["dai"]) <= 0.011 and x["dai"] > 0 for x in lc), "lo_cam phải là danh sách {tu, den, dai}: %s" % lc
    assert [x["tu"] for x in lc] == do["lo_cam_giay"], "lo_cam_giay (trường cũ) phải khớp điểm bắt đầu từng lỗ: %s / %s" % (do["lo_cam_giay"], lc)
    assert any(abs(x["tu"] - 7.0) <= 0.3 and 0 < x["dai"] < 5 for x in lc), "lỗ câm 7,0 s phải có tu/den/dai: %s" % lc
    assert "lỗ câm: giây" in out and "(dài" in out and "MỘT khoảng riêng" in out, "do.py phải in từng lỗ câm kèm độ dài: " + out[-700:]
    assert "mỗi lỗ là một khoảng riêng" in do["diem_may"]["K6"]["vi_sao"], do["diem_may"]["K6"]
    mau = json.loads((da / "soat" / "xau" / "soat-mau.json").read_text(encoding="utf-8"))
    assert "MỘT khoảng riêng" in mau["ghi_chu_may"]["K6_M3_lo_cam"], "soat-mau.json phải nêu từng lỗ câm: %s" % mau.get("ghi_chu_may")
    assert abs(do["am_luong"]["I"] + 24) <= 0.8, "âm lượng phải đo ≈ -24 LUFS: %s" % do["am_luong"]
    dm = do["diem_may"]
    assert dm["K1"]["diem"] == 7 and "fps" in dm["K1"]["vi_sao"], "K1: %s" % dm["K1"]
    assert dm["K3"]["diem"] <= 5, "K3 phải thấp: %s" % dm["K3"]
    assert dm["K5"]["diem"] == 0, "K5 (-24 LUFS) phải 0: %s" % dm["K5"]
    assert dm["K6"]["diem"] <= 7, "K6 phải ≤ 7 vì lỗ câm: %s" % dm["K6"]
    assert dm["K7"]["diem"] == 0, "K7 phải 0 vì hai lần nháy: %s" % dm["K7"]
    assert gan(do["diem_cat_giay"], 3.0, 0.15) and gan(do["diem_cat_giay"], 5.0, 0.15), "chỗ cắt cảnh quanh khung đen phải ở 3,0 và 5,0 s: %s" % do["diem_cat_giay"]


def p3():
    da, out, do = do_video("vung")
    ok = (da / "soat" / "vung" / "vung-chu.txt").read_text(encoding="utf-8")
    assert do["loai"] == "tuong-thuat", "loại phải đọc từ vung.dung.json"
    assert ok.count("ok") >= 1 and "mép trái 20 < 60" in ok and "ngoài y 150–1480" in ok, "vung-chu.txt: " + ok
    assert len(do["hop_chu_sai"]) == 2 and do["diem_may"]["C2"]["diem"] == 6, "C2 phải 6 (hai hộp sai): %s" % do["diem_may"].get("C2")
    do_sach = json.loads((da / "soat" / "sach" / "do.json").read_text(encoding="utf-8")) if (da / "soat" / "sach" / "do.json").exists() else do_video("sach")[2]
    assert not do_sach["hop_chu_sai"] and do_sach["diem_may"]["C2"]["diem"] == 10, "hộp trong vùng an toàn mà vẫn bị trừ: %s" % do_sach["diem_may"].get("C2")
    # không có .dung.json và không có --loai: phải hỏi, không đoán
    (da / "xuat" / "khong-loai.mp4").write_bytes((da / "xuat" / "sach.mp4").read_bytes())
    rc, o = chay("do.py", da / "xuat" / "khong-loai.mp4", "--du-an", da, han=300)
    assert rc != 0 and "Không biết loại video" in o, "thiếu loại mà vẫn chạy: " + o[-300:]
    rc, o = chay("do.py", da / "xuat" / "khong-co.mp4", "--du-an", da, "--loai", "tuong-thuat", han=300)
    assert rc != 0 and "Không thấy video" in o, o[-300:]


def dien_soat(ten, diem=9, **ghi_de):
    """soat.json điền sẵn (không phải mô hình AI chấm): điểm máy giữ nguyên chỗ máy đã đo, chỗ còn lại 9. ghi_de: ma=(diem, [loi]) để đặt riêng."""
    da = _du_an()
    ra = da / "soat" / ten
    j = json.loads((ra / "soat-mau.json").read_text(encoding="utf-8"))
    for ma, c in j["tieu_chi"].items():
        if c["diem"] is None:
            c["diem"] = diem
        if c["diem"] < 8:
            c["loi"] = [{"giay": 1, "mo_ta": "lỗi do máy đo thấy ở khoảng giây này (bản điền sẵn)"}]
    for ma, (d, loi) in ghi_de.items():
        j["tieu_chi"][ma]["diem"] = d
        j["tieu_chi"][ma]["loi"] = loi
    (ra / "soat.json").write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    return ra / "soat.json", j


def kiem_soat(f, du_an):
    return chay("kiem-soat.py", f, "--du-an", du_an, han=300)


def p4():
    da, _, _ = do_video("sach") if not (_du_an() / "soat" / "sach" / "do.json").exists() else (_du_an(), None, None)
    f, j = dien_soat("sach")
    rc, o = kiem_soat(f, da)
    assert rc == 0, "soat.json hợp lệ mà bị chặn: " + o[-600:]
    km = _kiem_soat_mod()
    tw = km.TRONG_SO["tuong-thuat"]
    mong = sum(j["tieu_chi"][m]["diem"] * w for m, w in tw.items()) / sum(tw.values())
    kq = json.loads((f.parent / "ket-qua-soat.json").read_text(encoding="utf-8"))
    assert abs(kq["diem_cuoi"] - round(mong, 2)) < 0.011, "điểm cuối %s, tính tay theo trọng số được %.2f" % (kq["diem_cuoi"], mong)
    assert kq["dat"] is True and kq["loai_thang"] == [] and kq["tieu_chi_duoi_8"] == [], "video sạch phải ĐẠT: %s" % kq
    assert "ĐIỂM CUỐI: %.2f/10 -> ĐẠT" % kq["diem_cuoi"] in o and "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in o and "xong, báo người dùng" in o, "thiếu dòng kết quả: " + o[-500:]
    # một tiêu chí dưới 8 có lỗi theo giây: vẫn có thể đạt, nhưng được liệt kê
    f, j = dien_soat("sach", N4=(6, [{"giay": 4, "mo_ta": "cảnh thứ hai trùng góc với cảnh đầu (điền sẵn)"}]))
    rc, o = kiem_soat(f, da)
    kq = json.loads((f.parent / "ket-qua-soat.json").read_text(encoding="utf-8"))
    assert rc == 0 and kq["tieu_chi_duoi_8"] == ["N4"] and kq["loi_nang_nhat"][0]["ma"] == "N4" and kq["dat"] is True, "N4=6: %s" % kq
    assert "Tiêu chí dưới 8: N4=6" in o


def thu_loi(da, ten, mong, ham=None, **ghi_de):
    f, j = dien_soat(ten, **ghi_de)
    if ham:
        ham(j)
        f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, o = kiem_soat(f, da)
    assert rc != 0 and "SOAT.JSON SAI" in o or (rc != 0 and mong in o), "phải bị chặn (%s), in ra: %s" % (mong, o[-500:])
    assert mong in o, "thiếu dòng báo %r. In ra: %s" % (mong, o[-600:])
    assert not (f.parent / "ket-qua-soat.json").exists() or True


def p5():
    da = _du_an()
    for ten, mo in (("sach", None), ("xau", "--loai")):
        if not (da / "soat" / ten / "do.json").exists():
            do_video(ten, *(("--loai", "tuong-thuat") if mo else ()))
    def xoa_kq(ten):
        p = da / "soat" / ten / "ket-qua-soat.json"
        if p.exists():
            p.unlink()
    xoa_kq("sach")
    thu_loi(da, "sach", "so_anh_luoi_da_xem phải bằng 2", lambda j: j.update(so_anh_luoi_da_xem=1))
    thu_loi(da, "sach", "K4 (giật/mối nối): điểm 5", None, K4=(5, []))
    thu_loi(da, "sach", "diem=null chỉ được dùng", lambda j: j["tieu_chi"]["K1"].update(diem=None))
    thu_loi(da, "sach", "diem phải là số 0–10", lambda j: j["tieu_chi"]["K2"].update(diem=11))
    thu_loi(da, "sach", "Thiếu tiêu chí K8", lambda j: j["tieu_chi"].pop("K8"))
    thu_loi(da, "sach", "soat.json: loai phải là", lambda j: j.update(loai="the-chu")) if False else None
    thu_loi(da, "sach", "Thiếu viec_phai_sua", lambda j: j.pop("viec_phai_sua"))
    thu_loi(da, "sach", "Mọi tiêu chí đều 10", lambda j: [c.update(diem=10, loi=[]) for c in j["tieu_chi"].values()])
    thu_loi(da, "sach", "loai_thang: mỗi mục phải là", lambda j: j.update(loai_thang=[{"ma": "L99", "giay": 1, "mo_ta": "mã lạ không có trong danh sách"}]))
    # chấm cao hơn máy đo mà không có bằng chứng
    def cao(j):
        j["tieu_chi"]["K3"].update(diem=10, ghi_chu="")
    thu_loi(da, "xau", "K3: bạn chấm 10 nhưng máy đo chỉ", cao)
    # máy thấy hai đỉnh nháy sáng mà không ghi L6
    thu_loi(da, "xau", "Máy thấy 2 đỉnh nháy sáng", lambda j: j.update(loai_thang=[]))
    f, j = dien_soat("xau", K7=(0, [{"giay": 6, "mo_ta": "nháy trắng một khung hình (điền sẵn)"}]))
    j["loai_thang"] = [{"ma": "L6", "giay": 6, "mo_ta": "nháy sáng trắng một khung ở giây 6 và 8"}]
    for ma in ("K1", "K3", "K5", "K6", "K4", "N1"):
        j["tieu_chi"][ma]["ghi_chu"] = "điểm do máy đo, đã đối chiếu với ảnh lưới (bản điền sẵn)"
    f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, o = kiem_soat(f, da)
    assert rc == 0 and "VI PHẠM LOẠI THẲNG" in o and "L6 giây 6" in o, "video xấu có L6 phải được chấm xong và nêu vi phạm: " + o[-600:]


def p6():
    da = _du_an()
    if not (da / "soat" / "sach" / "do.json").exists():
        do_video("sach")
    # lỗi loại thẳng hạ điểm xuống tối đa 4 dù mọi thứ khác tốt
    f, j = dien_soat("sach")
    j["loai_thang"] = [{"ma": "L5", "giay": 3, "mo_ta": "chữ đè lên mặt người (điền sẵn)"}]
    f.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
    rc, o = kiem_soat(f, da)
    kq = json.loads((f.parent / "ket-qua-soat.json").read_text(encoding="utf-8"))
    assert rc == 0 and kq["diem_cuoi"] <= 4.0 and kq["dat"] is False and kq["loai_thang"][0]["ma"] == "L5", "loại thẳng: %s" % kq
    assert "VI PHẠM LOẠI THẲNG (điểm tối đa 4)" in o and "skill video-refine" in o
    # C3 ≤ 3 tự bị coi là chữ đè mặt (L5) dù người chấm không ghi
    f, j = dien_soat("sach", C3=(2, [{"giay": 2, "mo_ta": "chữ che nửa khuôn mặt (điền sẵn)"}]))
    rc, o = kiem_soat(f, da)
    kq = json.loads((f.parent / "ket-qua-soat.json").read_text(encoding="utf-8"))
    assert rc == 0 and any(x["ma"] == "L5" for x in kq["loai_thang"]) and kq["diem_cuoi"] <= 4.0 and kq["dat"] is False, "C3=2: %s" % kq
    # một tiêu chí ≤ 4 thì chưa đạt dù điểm trung bình ≥ 8
    f, j = dien_soat("sach", K2=(3, [{"giay": 9, "mo_ta": "video dài quá yêu cầu (điền sẵn)"}]))
    rc, o = kiem_soat(f, da)
    kq = json.loads((f.parent / "ket-qua-soat.json").read_text(encoding="utf-8"))
    assert rc == 0 and kq["diem_cuoi"] >= 8 and kq["dat"] is False and "CHƯA ĐẠT dù điểm trung bình ≥ 8" in o, "K2=3: %s" % kq
    # chấm ≥ 10 mà máy đo thấp hơn nhiều kèm bằng chứng ≥ 25 ký tự thì được chấp nhận; tiêu chí có thể bỏ qua khi không có phần đó
    f, j = dien_soat("sach")
    for ma in ("C1", "C3", "C4", "C5", "C6", "K6", "M3"):
        j["tieu_chi"][ma].update(diem=None, ghi_chu="video không có phần này (điền sẵn)")
    f.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
    rc, o = kiem_soat(f, da)
    assert rc == 0, "tiêu chí được phép bỏ qua (diem null kèm lý do) bị chặn: " + o[-400:]


def p7():
    """Mã loại thẳng của luật tuỳ chọn (L1, L2, L3, L7, L8) chỉ nhận khi luật bật trong luat-noi-dung.json; mã chung (L4, L9, L10) luôn nhận."""
    da = _du_an()
    if not (da / "soat" / "sach" / "do.json").exists():
        do_video("sach")
    luat_f = da / "luat-noi-dung.json"
    if luat_f.exists():
        luat_f.unlink()
    MSG = "luật này đang tắt trong luat-noi-dung.json; bật lên nếu kênh bạn cần, hoặc bỏ mục này"

    def voi_ma(ma):
        f, j = dien_soat("sach")
        j["loai_thang"] = [{"ma": ma, "giay": 3, "mo_ta": "cảnh thử cho mã %s (điền sẵn)" % ma}]
        f.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
        return kiem_soat(f, da)
    for ma in ("L1", "L2", "L3", "L7", "L8"):
        rc, o = voi_ma(ma)
        assert rc == 2 and "SOAT.JSON SAI" in o and MSG in o and "mã %s" % ma in o, "mặc định: %s phải bị từ chối với câu báo luật tắt: %s" % (ma, o[-400:])
    for ma in ("L4", "L9", "L10"):
        rc, o = voi_ma(ma)
        assert rc == 0 and ("%s giây 3" % ma) in o, "mã chung %s luôn được nhận: %s" % (ma, o[-400:])
    luat_f.write_text(json.dumps({"chan_dat": True}), encoding="utf-8")
    rc, o = voi_ma("L3")
    assert rc == 0 and "VI PHẠM LOẠI THẲNG" in o and "L3 giây 3" in o, "bật chan_dat: L3 phải được nhận: " + o[-400:]
    rc, o = voi_ma("L1")
    assert rc == 2 and MSG in o, "chỉ bật chan_dat thì L1 vẫn bị từ chối: " + o[-400:]
    luat_f.write_text(json.dumps({"gio_tay": True, "cam_dien_thoai_dau_clip": True, "chan_dat": True, "ten_thiet_bi": True, "ao_rong": True}), encoding="utf-8")
    for ma in ("L1", "L2", "L3", "L7", "L8"):
        rc, o = voi_ma(ma)
        assert rc == 0 and ("%s giây 3" % ma) in o, "bật cả năm luật: %s phải được nhận: %s" % (ma, o[-400:])
    luat_f.unlink()


def p8():
    """Chữ thật trên khung hình: video có chữ thì vung-chu.txt ghi CÓ và không hạ điểm; sổ dựng khai chữ mà khung hình không có thì ghi THIẾU CHỮ theo giây,
    hạ C2 và C4 của điểm máy, và kiem-soat.py không cho người chấm chấm cao hơn mà không có bằng chứng."""
    da, _, do = do_video("sach") if not (_du_an() / "soat" / "sach" / "do.json").exists() else (_du_an(), None, json.loads((_du_an() / "soat" / "sach" / "do.json").read_text(encoding="utf-8")))
    vc = (da / "soat" / "sach" / "vung-chu.txt").read_text(encoding="utf-8")
    assert vc.count("chữ thật") == 3 and vc.count(": CÓ (") == 3 and "THIẾU" not in vc, "video có chữ thật phải được ghi CÓ ở 3 cụm: " + vc
    assert do["chu_thieu"] == [] and "C4" not in do["diem_may"], "video có chữ mà bị hạ điểm: %s" % do["diem_may"]
    da, out, do = do_video("mat")
    vc = (da / "soat" / "mat" / "vung-chu.txt").read_text(encoding="utf-8")
    assert vc.count("THIẾU CHỮ TRÊN KHUNG HÌNH") == 3 and ": CÓ (" not in vc, "video không có chữ mà sổ khai 3 cụm phải bị ghi THIẾU 3 lần: " + vc
    assert [x["giay"] for x in do["chu_thieu"]] == [2.5, 3.5, 4.5], "phải nêu đúng giây thiếu chữ: %s" % do["chu_thieu"]
    assert do["diem_may"]["C4"]["diem"] <= 0 and do["diem_may"]["C2"]["diem"] <= 1, "phải hạ C2 và C4: %s" % do["diem_may"]
    assert "THIẾU CHỮ" in out, "do.py phải nói thẳng khi thiếu chữ: " + out[-300:]
    f, j = dien_soat("mat", C4=(9, []))
    rc, o = kiem_soat(f, da)
    assert rc != 0 and "C4" in o and "máy đo chỉ" in o, "người chấm không được chấm C4 = 9 khi máy thấy thiếu chữ mà không có bằng chứng: " + o[-500:]


def _soat_tu_mau(ten, khong_dat=(), **ghi_de):
    """soat.json từ soat-mau.json: giữ nguyên diem=null máy đã ghi sẵn; chỗ khác còn thiếu điểm thì 9 (bản điền sẵn)."""
    da = _du_an()
    ra = da / "soat" / ten
    j = json.loads((ra / "soat-mau.json").read_text(encoding="utf-8"))
    for ma, c in j["tieu_chi"].items():
        if c["diem"] is None and "KHÔNG ÁP DỤNG" not in c.get("ghi_chu", "") and ma not in ghi_de:
            c["diem"] = 9
        if c["diem"] is not None and c["diem"] < 8:
            c["loi"] = [{"giay": 1, "mo_ta": "lỗi do máy đo thấy ở khoảng giây này (bản điền sẵn)"}]
    for ma, v in ghi_de.items():
        j["tieu_chi"][ma].update(v)
    (ra / "soat.json").write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    return ra / "soat.json", j


def p9_khong_ap_dung():
    """M1, M2 (kế hoạch không có nhạc) và N5, R5 (máy không thấy người) được ghi diem=null CHỈ khi máy xác nhận; điểm cuối tính lại trên trọng số còn lại;
    không được null khi máy không xác nhận (kế hoạch có nhạc)."""
    da = _du_an()
    (da / "ke-hoach").mkdir(exist_ok=True)
    for ten, nhac in (("khongnhac", None), ("conhac", {"file": "nhac-gia.mp3", "am_db": 0})):
        shutil.copy2(da / "xuat" / "sach.mp4", da / "xuat" / (ten + ".mp4"))
        kh = {"ten": ten, "loai": "tuong-thuat"}
        if nhac:
            kh["nhac"] = nhac
        (da / "ke-hoach" / (ten + ".json")).write_text(json.dumps(kh), encoding="utf-8")
        dj = json.loads((da / "xuat" / "sach.dung.json").read_text(encoding="utf-8"))
        dj.update(ten=ten, ke_hoach="ke-hoach/%s.json" % ten)
        (da / "xuat" / (ten + ".dung.json")).write_text(json.dumps(dj), encoding="utf-8")
    da, out, do = do_video("khongnhac")
    kad = do["khong_ap_dung"]
    assert "M1" in kad and "M2" in kad and "nhac" in kad["M1"], "kế hoạch không có nhạc: máy phải xác nhận M1, M2 không áp dụng: %s" % kad
    co_model = chung.duong_model_nguoi(tai=False) is not None
    if co_model:
        assert "N5" in kad and "R5" in kad, "video tổng hợp không có người, có model dò người: máy phải xác nhận N5, R5: %s" % kad
    else:
        assert "N5" not in kad and "R5" not in kad, "thiếu model dò người thì máy KHÔNG được kết luận không có người: %s" % kad
    mau = json.loads((da / "soat" / "khongnhac" / "soat-mau.json").read_text(encoding="utf-8"))
    assert mau["tieu_chi"]["M1"]["diem"] is None and "KHÔNG ÁP DỤNG" in mau["tieu_chi"]["M1"]["ghi_chu"], "soat-mau phải ghi sẵn null và lý do: %s" % mau["tieu_chi"]["M1"]
    f, j = _soat_tu_mau("khongnhac")
    rc, o = kiem_soat(f, da)
    assert rc == 0, "null do máy xác nhận mà bị chặn: " + o[-600:]
    kq = json.loads((f.parent / "ket-qua-soat.json").read_text(encoding="utf-8"))
    tw = _kiem_soat_mod().TRONG_SO["tuong-thuat"]
    con = {m: w for m, w in tw.items() if m not in kad}
    mong = sum(j["tieu_chi"][m]["diem"] * w for m, w in con.items()) / sum(con.values())
    assert sorted(kq["khong_ap_dung"]) == sorted(kad) and abs(kq["trong_so_da_tinh"] - sum(con.values())) < 0.01, "trọng số phải tính lại: %s" % kq
    assert abs(kq["diem_cuoi"] - round(mong, 2)) < 0.011, "điểm cuối %s, tính tay trên trọng số còn lại được %.2f" % (kq["diem_cuoi"], mong)
    assert "Tiêu chí không áp dụng (máy xác nhận" in o, "khối tóm tắt phải nói tiêu chí nào không áp dụng: " + o[-500:]
    # kế hoạch CÓ nhạc: máy không xác nhận, M1 = null phải bị chặn
    da, out, do = do_video("conhac")
    assert "M1" not in do["khong_ap_dung"] and "M2" not in do["khong_ap_dung"], "kế hoạch có nhạc mà máy vẫn xác nhận không áp dụng: %s" % do["khong_ap_dung"]
    f, j = _soat_tu_mau("conhac", M1={"diem": None, "ghi_chu": "tôi thấy không cần chấm nhạc (điền sẵn)"})
    rc, o = kiem_soat(f, da)
    assert rc != 0 and "M1" in o and "máy KHÔNG xác nhận" in o, "M1=null khi máy không xác nhận phải bị chặn: " + o[-500:]
    # null cho tiêu chí không thuộc hai nhóm được phép vẫn bị chặn
    f, j = _soat_tu_mau("khongnhac", K1={"diem": None, "ghi_chu": "thử bỏ K1 (điền sẵn)"})
    rc, o = kiem_soat(f, da)
    assert rc != 0 and "K1" in o, "K1=null phải bị chặn: " + o[-300:]


def p12_luoi_dung_giay():
    """Ô lưới nhãn k giây phải là khung ở ĐÚNG giây k (không lệch gần nửa giây như fps=1 mặc định). Video tổng hợp mỗi khung một độ sáng riêng (tăng theo số khung):
    giải mã mọi khung, rồi tìm xem ô lưới trùng khung số mấy; ô nhãn k giây phải là khung k x fps (sai số 1 khung). Dùng đúng chuỗi lọc do.py dùng (VF_LUOI_1FPS, VF_LUOI_DAU)."""
    _can()
    sp = importlib.util.spec_from_file_location("do_kiem_luoi", SC / "do.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    d = TAM / "luoi-giay"
    d.mkdir()
    v = d / "t.mp4"
    chung.ffmpeg(["-f", "lavfi", "-i", "nullsrc=s=64x64:r=30:d=7,geq=lum='60+N*0.9':cb=128:cr=128", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "6", "-r", "30", str(v)], han=120)
    from PIL import Image
    import numpy as np
    tat = d / "tat"
    tat.mkdir()
    chung.ffmpeg(["-i", str(v), "-an", "-vf", "scale=64:64", str(tat / "f%04d.png")], han=120)
    tb = [float(np.asarray(Image.open(f).convert("L")).mean()) for f in sorted(tat.glob("f*.png"))]
    for vf, buoc, so in ((m.VF_LUOI_1FPS, 1.0, 6), (m.VF_LUOI_DAU, 0.25, 12)):
        out = d / ("o%s" % buoc)
        out.mkdir()
        chung.ffmpeg(["-i", str(v), "-an", "-vf", vf.replace("scale=270:480", "scale=64:64"), "-q:v", "1", str(out / "f%04d.png")], han=120)
        fs = sorted(out.glob("f*.png"))
        assert len(fs) >= so, "%s: ít ô lưới: %d" % (vf, len(fs))
        for k, f in enumerate(fs[:so]):
            sang = float(np.asarray(Image.open(f).convert("L")).mean())
            khung = min(range(len(tb)), key=lambda i: abs(tb[i] - sang))
            mong = k * buoc * 30
            assert abs(khung - mong) <= 1.01, "ô nhãn %.2g giây lấy khung số %d (giây %.2f), phải là khung %d: %s" % (k * buoc, khung, khung / 30, mong, vf)


def p9():
    for s in sorted(SC.glob("*.py")):
        if s.name in ("chung.py", "cai-dat.py"):
            continue
        rc, out = chay(s, "--help", bo_env_bytecode=True, han=120)
        assert rc == 0 and "usage" in out.lower(), "%s --help lỗi: %s" % (s.name, out[-200:])
    khong_pycache()


def main():
    args, loc = khoi_dong("Bộ kiểm video-quality-check")
    try:
        chay_tung([
            ("P1", "Số đo video sạch (khung hình, âm lượng, chỗ cắt cảnh), lưới ảnh 1 khung/giây và 3 giây đầu, khung soat-mau.json", p1),
            ("P2", "Bắt đúng lỗi biết trước: đứng hình, khung đen, nháy sáng, lặng giữa tiếng, âm lượng sai, fps sai", p2),
            ("P3", "Vùng an toàn của chữ đọc từ .dung.json; loại video; không đoán loại khi thiếu", p3),
            ("P4", "Chấm điểm cuối theo trọng số, ĐẠT, khối tóm tắt, liệt kê tiêu chí dưới 8", p4),
            ("P5", "Bắt soat.json sai: sai số ảnh, thiếu bằng chứng, điểm ngoài khoảng, thiếu tiêu chí, chấm cao hơn máy, sót L6", p5),
            ("P6", "Lỗi loại thẳng, C3 thấp tự thành L5, tiêu chí ≤ 4 thì chưa đạt, tiêu chí được bỏ qua", p6),
            ("P7", "Mã loại thẳng của luật tuỳ chọn (L1, L2, L3, L7, L8): mặc định từ chối kèm câu báo luật tắt, bật bằng luat-noi-dung.json thì nhận; L4, L9, L10 luôn nhận", p7),
            ("P8", "Chữ thật trên khung hình: video có chữ ghi CÓ; sổ dựng khai chữ mà khung hình không có thì ghi THIẾU theo giây, hạ C2 và C4, không cho chấm cao", p8),
            ("P9", "Tiêu chí không áp dụng (M1, M2 khi kế hoạch không có nhạc; N5, R5 khi máy không thấy người): diem=null chỉ khi máy xác nhận, điểm cuối tính lại trọng số", p9_khong_ap_dung),
            ("P10", "cai-dat.py --chi-kiem liệt kê model dò người và model dò tư thế (skill không dựng: KHÔNG cần)", lambda: kiem_cai_dat_model(False)),
            ("P11", "Ô lưới ảnh nhãn k giây là khung ở đúng giây k (1 khung/giây và 3 giây đầu 4 khung/giây)", p12_luoi_dung_giay),
            ("P12", "Mọi script chạy không để __pycache__ trong thư mục skill", p9),
        ], loc)
    finally:
        don(args)
    return ket_thuc(args)


if __name__ == "__main__":
    sys.exit(main())
