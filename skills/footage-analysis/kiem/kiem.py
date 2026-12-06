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

# ===== BỘ KIỂM RIÊNG CỦA footage-analysis =====
import importlib.util

MAU = VD / "du-an-mau"
DIEN = VD / "phan-tich-da-dien"
KICH_BAN = json.loads((VD / "kich-ban-mau.json").read_text(encoding="utf-8"))      # câu mà giọng máy đã đọc, theo tên clip
TEN_CLIP = [r["ten"] for r in doc_csv(MAU / "so-source.csv")]
TEN_A, TEN_B, TEN_C, TEN_D = TEN_CLIP
LUMA_MAU = dict(zip(TEN_CLIP, (82, 105, 146, 85)))      # xanh dương, xanh lá, cam, tím
_C = {}


def chuan_tu(w):
    return re.sub(r"[^\w]", "", w.lower())


def du_an_moi(ten):
    d = TAM / ten
    shutil.copytree(MAU, d)
    return d


def lam_loi_va_luoi():
    """Một dự án đã bóc lời (hai clip có giọng, bằng whisper small thật) và làm lưới, dùng chung cho các phép kiểm sau."""
    if "da" in _C:
        return _C["da"]
    can_ffmpeg()
    thieu_thu_vien("numpy", "faster_whisper", "PIL", "cv2")
    if not model_co("small"):
        raise Bo("model giọng nói small (chạy cai-dat.py --chi-tai-model small)")
    da = du_an_moi("chung")
    rc, out = chay("boc-loi.py", "--tat-ca", "--toi-da", "1", "--du-an", da, han=2400)
    assert rc == 0, "boc-loi lô 1 lỗi: " + out[-400:]
    _C["lo1"] = out
    rc, out = chay("boc-loi.py", "--tat-ca", "--du-an", da, han=2400)
    assert rc == 0, "boc-loi lô 2 lỗi: " + out[-400:]
    _C["lo2"] = out
    rc, out = chay("boc-loi.py", "--tat-ca", "--du-an", da, han=300)
    _C["lo3"] = out
    _C["da"] = da
    return da


def p1():
    da = lam_loi_va_luoi()
    assert "CÒN 1 CLIP" in _C["lo1"] and "Nạp model" in _C["lo1"], "lô 1 (--toi-da 1) phải làm 1 clip và báo còn 1: " + _C["lo1"][-300:]
    assert "Bỏ qua 1 clip đã có loi.json" in _C["lo2"], "lô 2 phải bỏ qua clip đã làm, chỉ làm nốt: " + _C["lo2"][-300:]
    assert "Bỏ qua 2 clip" in _C["lo3"] and "Nạp model" not in _C["lo3"], "lần 3 không còn gì làm thì không được nạp model: " + _C["lo3"][-300:]
    assert len(list((da / "phan-tich").glob("*.loi.json"))) == 2
    for ten in (TEN_A, TEN_B):
        j = json.loads((da / "phan-tich" / (ten + ".loi.json")).read_text(encoding="utf-8"))
        kb = KICH_BAN[ten]
        assert j["co_loi_noi"] is True and j["model"] == "small" and j["ngon_ngu"] == "vi"
        assert abs(len(j["cau"]) - len(kb)) <= 1, "%s: có %d câu, giọng máy đọc %d câu" % (ten, len(j["cau"]), len(kb))
        truoc = 0.0
        tu_may = []
        for c in j["cau"]:
            assert c["id"] == "%s#%d" % (ten, c["so"]) and c["tu"] >= truoc - 0.01 and c["den"] > c["tu"], "mốc câu sai: %s" % c["id"]
            truoc = c["den"]
            ctr = c["tu"]
            for w in c["tu_chi_tiet"]:
                assert w["tu"] < w["den"] and w["tu"] >= ctr - 0.01 and 0 <= w["p"] <= 1 and w["den"] <= j["thoi_luong"] + 0.5, "mốc từ sai: %s" % w
                ctr = w["den"]
                tu_may.append(chuan_tu(w["w"]))
            assert c["nghi_bia"] is False, "giọng đọc rõ mà bị đánh dấu nghi bịa: %s" % c["ly_do_nghi_bia"]
        tu_goc = [chuan_tu(w) for cau in kb for w in cau.split()]
        khop = sum(1 for w in tu_goc if w in tu_may)
        assert khop / len(tu_goc) >= 0.8, "%s: chỉ %d/%d từ trong kịch bản có trong lời bóc ra (%s)" % (ten, khop, len(tu_goc), " ".join(tu_may))


def p2():
    can_ffmpeg()
    thieu_thu_vien("numpy", "faster_whisper")
    da = du_an_moi("bia")
    # (a) thật: đoạn chỉ có gió không ra lời; clip không có đường tiếng ghi file trống
    if model_co("small"):
        rc, out = chay("boc-loi.py", TEN_C, TEN_D, "--du-an", da, han=1800)
        assert rc == 0, out[-300:]
        jc = json.loads((da / "phan-tich" / (TEN_C + ".loi.json")).read_text(encoding="utf-8"))
        assert jc["co_loi_noi"] is False, "clip chỉ có tiếng gió mà báo có lời nói thật: %s" % jc["cau"]
        jd = json.loads((da / "phan-tich" / (TEN_D + ".loi.json")).read_text(encoding="utf-8"))
        assert jd["co_loi_noi"] is False and jd["cau"] == [] and "không có đường tiếng" in jd["ghi_chu"]
    # (b) luật bắt câu bịa: đưa vào model GIẢ vài câu mà whisper hay bịa; kiểm luật của skill, không phải kiểm whisper thật
    sp = importlib.util.spec_from_file_location("boc_loi_kiem", SC / "boc-loi.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)

    class Tu:
        def __init__(s, w, a, b, p):
            s.word, s.start, s.end, s.probability = w, a, b, p

    class Doan:
        def __init__(s, a, b, chu, logp, nosp, nen, tu):
            s.start, s.end, s.text, s.avg_logprob, s.no_speech_prob, s.compression_ratio = a, b, chu, logp, nosp, nen
            s.words = tu

    def tu_doan(chu, a, b):
        ws = chu.split()
        d = (b - a) / len(ws)
        return [Tu(" " + w, a + i * d, a + (i + 1) * d, 0.9) for i, w in enumerate(ws)]

    pa = json.loads((da / "phan-tich" / (TEN_A + ".loi.json")).read_text(encoding="utf-8")) if (da / "phan-tich" / (TEN_A + ".loi.json")).exists() else None
    doan = [("Chào mọi người hôm nay mình đi dạo", 0.5, 3.4, -0.2, 0.05, 1.2),                      # đoạn có tiếng thật: phải giữ
            ("Hãy đăng ký kênh để không bỏ lỡ những video hấp dẫn", 3.9, 4.5, -0.9, 0.7, 1.1),     # câu bịa quen thuộc ở đoạn lặng
            ("ha ha ha ha ha ha", 4.6, 5.4, -0.3, 0.1, 1.0),                                          # một từ lặp liền
            ("nói gì đó rất dài và vô nghĩa", 5.5, 6.4, -0.3, 0.1, 3.1)]                              # nén cao
    seg = [Doan(a, b, c, lp, ns, nen, tu_doan(c, a, b)) for (c, a, b, lp, ns, nen) in doan]
    seg = [Doan(s.start, s.end, s.text, s.avg_logprob, s.no_speech_prob, s.compression_ratio, s.words) for s in seg]

    class ModelGia:
        def transcribe(self, *a, **k):
            class Thong:
                language = "vi"
            return iter(seg), Thong()
    out = m.chay_clip(ModelGia(), TEN_A, da, "gia")
    ds = out["cau"]
    assert [c["nghi_bia"] for c in ds] == [False, True, True, True], "cờ nghi_bia sai: %s" % [(c["id"], c["nghi_bia"], c["ly_do_nghi_bia"]) for c in ds]
    assert any("cau-bia-mau" in l for l in ds[1]["ly_do_nghi_bia"]), "câu 'hãy đăng ký kênh' ở đoạn lặng phải bị bắt là câu bịa mẫu: %s" % ds[1]["ly_do_nghi_bia"]
    assert any("lap-tu" in l for l in ds[2]["ly_do_nghi_bia"]), "từ lặp liền phải bị bắt"
    assert any("nen-cao" in l for l in ds[3]["ly_do_nghi_bia"]), "độ nén cao phải bị bắt"
    assert out["so_cau_nghi_bia"] == 3 and out["co_loi_noi"] is True


def _lam_luoi():
    """Làm lưới cho cả sổ trên dự án chung, sau khi XOÁ source/ (để chứng minh chỉ dùng bản xem nhẹ)."""
    da = lam_loi_va_luoi()
    if "luoi" not in _C:
        shutil.rmtree(da / "source")
        rc, out = chay("luoi.py", "--tat-ca", "--toi-da", "2", "--du-an", da, han=1800)
        assert rc == 0, "luoi.py lô 1 lỗi: " + out[-400:]
        assert "CÒN 2 CLIP" in out, "lô 1 (--toi-da 2) phải báo còn 2 clip: " + out[-300:]
        rc, out2 = chay("luoi.py", "--tat-ca", "--du-an", da, han=1800)
        assert rc == 0 and "Bỏ qua 2 clip đã có lưới" in out2, "lô 2 phải bỏ qua 2 clip đã làm: " + out2[-300:]
        rc, out3 = chay("luoi.py", "--tat-ca", "--du-an", da, han=600)
        assert "Bỏ qua 4 clip đã có lưới" in out3, "lần 3 phải bỏ qua cả 4: " + out3[-300:]
        _C["luoi"] = out2
    return da


def p3():
    thieu_thu_vien("PIL", "cv2")
    da = _lam_luoi()
    from PIL import Image
    import numpy as np
    for ten in TEN_CLIP:
        ml = json.loads((da / "phan-tich" / "luoi" / ten / "muc-luc.json").read_text(encoding="utf-8"))
        do = json.loads((da / "phan-tich" / (ten + ".do.json")).read_text(encoding="utf-8"))
        ts = thong_so(MAU / "xem-nhe" / (ten + ".mp4"))
        so_giay = len(do["giay"])
        assert abs(so_giay - ts["dai"]) <= 1.01, "%s: %d khung 1 giây cho clip dài %.1f giây" % (ten, so_giay, ts["dai"])
        tong = 0
        for a in ml["anh"]:
            f = da / "phan-tich" / "luoi" / ten / a["anh"]
            im = Image.open(f)
            assert im.width <= 1500, "ảnh lưới rộng quá 1500 px"
            tong += a["giay_cuoi"] - a["giay_dau"] + 1
            nhan = im.convert("RGB").crop((0, 0, 90, 56))
            arr = np.asarray(nhan)
            vang = int(((arr[..., 0] > 200) & (arr[..., 1] > 170) & (arr[..., 2] < 140)).sum())
            assert vang > 20, "%s: không thấy nhãn giây màu vàng ở góc ô đầu" % a["anh"]
        assert ml["so_anh"] == len(ml["anh"]) and tong == so_giay, "%s: mục lục lưới không khớp số khung (%d/%d)" % (ten, tong, so_giay)
        sang = [g["sang"] for g in do["giay"]]
        luma = LUMA_MAU[ten]                         # độ sáng của màu nền đã dùng để dựng clip mẫu (Y = 0,299 R + 0,587 G + 0,114 B)
        assert abs(sum(sang) / len(sang) - luma) <= 35, "%s: độ sáng đo được %.0f, màu nền mẫu có độ sáng %.0f" % (ten, sum(sang) / len(sang), luma)
        assert all(g["so_mat"] == 0 for g in do["giay"]), "hình tổng hợp không có mặt mà máy báo có mặt"
        assert all(g["net"] > 1 for g in do["giay"]), "độ nét bằng 0"
    cot_c = json.loads((da / "phan-tich" / "luoi" / TEN_C / "muc-luc.json").read_text(encoding="utf-8"))["anh"][0]["cot"]
    cot_a = json.loads((da / "phan-tich" / "luoi" / TEN_A / "muc-luc.json").read_text(encoding="utf-8"))["anh"][0]["cot"]
    assert cot_c == 6 and cot_a == 4, "clip dọc phải 6 cột, clip ngang 4 cột (đang %d, %d)" % (cot_c, cot_a)


def p4():
    da0 = du_an_moi("tiendo0")
    rc, o = chay("tien-do.py", "--du-an", da0)
    assert rc == 0 and "0/4 clip xong" in o and "LÔ TIẾP THEO (bước 2" in o, "tiến độ ban đầu: " + o[-400:]
    assert TEN_A in o and TEN_B in o and "boc-loi.py" in o and str(da0) in o, "phải in lệnh bóc lời cho hai clip có giọng với đường dẫn đầy đủ"
    assert TEN_C not in o.split("LÔ TIẾP THEO (bước 2")[1].split("\n")[0], "clip chỉ có gió không được xếp vào lô bóc lời"
    assert (SC / "boc-loi.py").exists() and (SC / "luoi.py").exists()
    da = _lam_luoi()
    rc, o = chay("tien-do.py", "--du-an", da)
    assert rc == 0 and "LÔ TIẾP THEO (bước 4-6" in o and "gop.py" in o and "kiem" in o, "sau lời và lưới phải sang bước xem ảnh và viết mô tả: " + o[-500:]
    assert "LÔ TIẾP THEO (bước 2" not in o and "LÔ TIẾP THEO (bước 3" not in o
    for f in DIEN.glob("*.json"):
        shutil.copy2(f, da / "phan-tich" / f.name)
    rc, o = chay("tien-do.py", "--du-an", da)
    assert "4/4 clip xong" in o and "MỌI CLIP ĐÃ XONG" in o and "gop.py" in o and "gop" in o, "xong cả bốn thì phải nhắc bước gộp: " + o[-400:]
    tj = json.loads((da / "phan-tich" / ".tien-do.json").read_text(encoding="utf-8"))
    assert tj["tong"] == 4 and tj["xong"] == 4


def _du_an_da_dien(ten):
    da = TAM / ten
    shutil.copytree(_lam_luoi(), da)
    for f in DIEN.glob("*.json"):
        shutil.copy2(f, da / "phan-tich" / f.name)
    return da


def p5():
    da = _du_an_da_dien("gop")
    rc, o = chay("gop.py", "kiem", "--du-an", da)
    assert rc == 0 and o.count("ĐÚNG ") == 4 and "SAI" not in o, "bản điền sẵn phải qua kiểm: " + o[-500:]
    rc, o = chay("gop.py", "gop", "--du-an", da)
    assert rc == 0, o[-400:]
    md = (da / "ban-text-source.md").read_text(encoding="utf-8")
    for ten in TEN_CLIP:
        assert "## " + ten in md, "thiếu mục %s trong ban-text-source.md" % ten
    assert md.count("| Giây | Cảnh | Góc máy") == 4 and "Lời nói (câu bịa đã loại" in md
    cau_dung = 0
    for ten in (TEN_A, TEN_B):
        lj = json.loads((da / "phan-tich" / (ten + ".loi.json")).read_text(encoding="utf-8"))
        for c in lj["cau"]:
            if not c["nghi_bia"]:
                cau_dung += 1
                assert "`%s`" % c["id"] in md, "thiếu câu %s trong bản text" % c["id"]
    rows = doc_csv(da / "so-source.csv")
    for cot in ("da_phan_tich", "so_doan", "giay_dung_duoc", "giay_bi_loai", "goc_may_chinh", "loi_noi_ky_tu"):
        assert cot in rows[0], "so-source.csv thiếu cột %s sau khi gộp" % cot
    tot = sum(d["den"] - d["tu"] for f in DIEN.glob("*.json") for d in json.loads(f.read_text(encoding="utf-8"))["doan"] if d["dung_duoc"])
    loai = sum(d["den"] - d["tu"] for f in DIEN.glob("*.json") for d in json.loads(f.read_text(encoding="utf-8"))["doan"] if not d["dung_duoc"])
    assert "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in o and "- Số clip đã phân tích: 4" in o
    assert "- Tổng giây dùng được: %.1f; tổng giây bị loại: %.1f" % (tot, loai) in o, "số trong khối tóm tắt lệch: " + o[-700:]
    assert "- Số câu nói dùng được (không nghi bịa): %d" % cau_dung in o, "số câu dùng được lệch: " + o[-700:]
    assert "BƯỚC TIẾP" in o and "ban-text-source.md" in o


def _sua(da, ten, ham):
    f = da / "phan-tich" / (ten + ".json")
    j = json.loads(f.read_text(encoding="utf-8"))
    ham(j)
    f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")


def p6():
    da = _du_an_da_dien("sai")

    def thu(ten_ca, ham, mong, ten=TEN_A):
        _sua(da, ten, ham)
        rc, o = chay("gop.py", "kiem", ten, "--du-an", da)
        assert rc != 0 and "SAI %s" % ten in o and mong in o, "%s: phải bị bắt (%s). In ra: %s" % (ten_ca, mong, o[-500:])
        shutil.copy2(DIEN / (ten + ".json"), da / "phan-tich" / (ten + ".json"))
        rc2, o2 = chay("gop.py", "kiem", ten, "--du-an", da)
        assert rc2 == 0, "khôi phục xong mà vẫn lỗi: " + o2[-300:]
    thu("số ảnh đã xem sai", lambda j: j.update(so_anh_luoi_da_xem=0), "so_anh_luoi_da_xem phải bằng")
    thu("hở giữa các đoạn", lambda j: j["doan"][1].update(tu=7.5), "hở từ")
    thu("chưa phủ hết clip", lambda j: j["doan"].pop(1), "mô tả nốt phần còn lại")
    thu("đoạn quá 20 giây", lambda j: (j["doan"].__setitem__(0, dict(j["doan"][0], den=25.0)), j["doan"].__delitem__(slice(1, None))), "dài hơn 20 giây")
    thu("góc máy lạ", lambda j: j["doan"][0].update(goc_may="tu-tren-troi"), "goc_may phải là một trong")
    thu("dùng được mà có lý do loại", lambda j: j["doan"][0].update(ly_do_loai=["mo"]), "dung_duoc=true nhưng ly_do_loai không rỗng")
    thu("loại mà không nêu lý do", lambda j: j["doan"][0].update(dung_duoc=False, ly_do_loai=[]), "dung_duoc=false thì phải ghi ly_do_loai")
    thu("lý do loại ngoài danh sách", lambda j: j["doan"][0].update(dung_duoc=False, ly_do_loai=["khong-thich"]), "ly_do_loai phải là danh sách")
    thu("mô tả quá ngắn", lambda j: j["doan"][0].update(canh="ngắn"), "canh phải là câu mô tả 8–200 ký tự")
    # đối chiếu số đo máy: ghi sáng mà máy đo tối
    f = da / "phan-tich" / (TEN_A + ".do.json")
    do = json.loads(f.read_text(encoding="utf-8"))
    goc = json.dumps(do)
    for g in do["giay"]:
        g["sang"] = 20.0
    f.write_text(json.dumps(do), encoding="utf-8")
    _sua(da, TEN_A, lambda j: j["doan"][0].update(do_sang="sang"))
    rc, o = chay("gop.py", "kiem", TEN_A, "--du-an", da)
    assert rc != 0 and "máy đo độ sáng trung bình chỉ 20/255" in o, "ghi sáng mà máy đo tối phải bị bắt: " + o[-400:]
    f.write_text(goc, encoding="utf-8")
    shutil.copy2(DIEN / (TEN_A + ".json"), da / "phan-tich" / (TEN_A + ".json"))
    # gộp phải từ chối khi còn lỗi, và không ghi ban-text-source.md
    _sua(da, TEN_B, lambda j: j.update(so_anh_luoi_da_xem=9))
    rc, o = chay("gop.py", "gop", "--du-an", da)
    assert rc != 0 and not (da / "ban-text-source.md").exists(), "còn lỗi mà vẫn gộp"
    # clip chưa có lưới
    da2 = du_an_moi("chua-luoi")
    shutil.copy2(DIEN / (TEN_A + ".json"), da2 / "phan-tich" / (TEN_A + ".json")) if (da2 / "phan-tich").exists() else None
    (da2 / "phan-tich").mkdir(exist_ok=True)
    shutil.copy2(DIEN / (TEN_A + ".json"), da2 / "phan-tich" / (TEN_A + ".json"))
    rc, o = chay("gop.py", "kiem", TEN_A, "--du-an", da2)
    assert rc != 0 and "Chưa có lưới/số đo" in o, "chưa làm lưới mà viết mô tả phải bị bắt: " + o[-300:]


def p7():
    """Luật nội dung tuỳ chọn (luat-noi-dung.json), cả hai chiều: mặc định tắt thì cu_chi_tay không bắt buộc, không có cột Tay, lý do chan-dat/dung-im-gio-tay bị từ chối;
    bật thì hành vi cũ trở lại."""
    da = _du_an_da_dien("luat")
    MSG = "luật này đang tắt trong luat-noi-dung.json; bật lên nếu kênh bạn cần, hoặc bỏ mục này"
    LUAT_F = da / "luat-noi-dung.json"

    def bo_tay(j):
        for d in j["doan"]:
            d.pop("cu_chi_tay", None)

    def dung_duoc_sai(j, ly):
        j["doan"][0].update(dung_duoc=False, ly_do_loai=[ly])

    def kiem(ten=TEN_A):
        return chay("gop.py", "kiem", ten, "--du-an", da)

    def khoi_phuc():
        shutil.copy2(DIEN / (TEN_A + ".json"), da / "phan-tich" / (TEN_A + ".json"))
    # --- mặc định (tắt)
    _sua(da, TEN_A, bo_tay)
    rc, o = kiem()
    assert rc == 0 and "SAI" not in o, "mặc định: thiếu cu_chi_tay phải qua kiểm: " + o[-400:]
    for ly in ("chan-dat", "dung-im-gio-tay", "cam-dien-thoai", "ao-rong"):
        khoi_phuc()
        _sua(da, TEN_A, lambda j, ly=ly: dung_duoc_sai(j, ly))
        rc, o = kiem()
        assert rc != 0 and MSG in o and ly in o, "mặc định: lý do %s phải bị từ chối với câu báo luật tắt: %s" % (ly, o[-400:])
    khoi_phuc()
    for t in TEN_CLIP:
        _sua(da, t, bo_tay)
    rc, o = chay("gop.py", "gop", "--du-an", da)
    md = (da / "ban-text-source.md").read_text(encoding="utf-8")
    assert rc == 0 and "| Lý do loại |\n" in md and "| Tay |" not in md and "GIƠ/VẪY TAY" not in md, "mặc định: bảng gộp không có cột Tay: " + o[-300:]
    # --- bật bằng luat-noi-dung.json của dự án
    LUAT_F.write_text(json.dumps({"gio_tay": True, "chan_dat": True}), encoding="utf-8")
    rc, o = kiem()
    assert rc != 0 and "cu_chi_tay phải là true hoặc false" in o, "bật gio_tay: thiếu cu_chi_tay phải bị bắt: " + o[-400:]
    khoi_phuc()
    _sua(da, TEN_A, lambda j: dung_duoc_sai(j, "chan-dat"))
    rc, o = kiem()
    assert rc == 0 and "SAI" not in o, "bật chan_dat: lý do chan-dat phải được nhận: " + o[-400:]
    _sua(da, TEN_A, lambda j: dung_duoc_sai(j, "ao-rong"))
    rc, o = kiem()
    assert rc != 0 and MSG in o, "chỉ bật chan_dat thì ao-rong vẫn bị từ chối: " + o[-400:]
    for t in TEN_CLIP:
        shutil.copy2(DIEN / (t + ".json"), da / "phan-tich" / (t + ".json"))
    _sua(da, TEN_A, lambda j: j["doan"][0].update(cu_chi_tay=True))
    rc, o = chay("gop.py", "gop", "--du-an", da)
    md = (da / "ban-text-source.md").read_text(encoding="utf-8")
    assert rc == 0 and "| Lý do loại | Tay |" in md and "GIƠ/VẪY TAY: tránh" in md, "bật gio_tay: bảng gộp phải có cột Tay và đánh dấu đoạn giơ tay: " + o[-300:]


def p9_luat_skill():
    kiem_cau_trong_skill("Hình không khớp điều người dùng mô tả KHÔNG phải lý do dừng", "Không suy đoán nguồn gốc clip")


def p8():
    for s in sorted(SC.glob("*.py")):
        if s.name in ("chung.py", "cai-dat.py", "quet_so.py", "dung_tuong_thuat.py"):
            continue
        rc, out = chay(s, "--help", bo_env_bytecode=True, han=120)
        assert rc == 0 and "usage" in out.lower(), "%s --help lỗi: %s" % (s.name, out[-200:])
    khong_pycache()


def main():
    args, loc = khoi_dong("Bộ kiểm footage-analysis")
    try:
        chay_tung([
            ("P1", "Bóc lời mốc từng từ (whisper small), chia lô, chạy lại làm tiếp, lần cuối không nạp lại model", p1),
            ("P2", "Nhận diện câu bịa: đoạn chỉ gió không ra lời, clip không tiếng, luật bắt câu bịa/lặp từ/nén cao", p2),
            ("P3", "Lưới ảnh 1 khung/giây chỉ từ bản xem nhẹ, nhãn giây, số đo sáng/nét/mặt", p3),
            ("P4", "Tiến độ và lô việc tiếp theo, lệnh in ra là lệnh thật", p4),
            ("P5", "Kiểm bản phân tích và gộp thành ban-text-source.md, thêm cột vào sổ, khối tóm tắt đúng số", p5),
            ("P6", "Bắt lỗi phân tích sai (ảnh chưa xem, hở đoạn, lý do lạ, đối chiếu số đo máy, chưa có lưới)", p6),
            ("P7", "Luật nội dung tuỳ chọn: mặc định tắt (cu_chi_tay không bắt buộc, không cột Tay, từ chối lý do chan-dat/dung-im-gio-tay), bật bằng luat-noi-dung.json thì như cũ", p7),
            ("P8", "SKILL.md có luật: hình không khớp điều người dùng mô tả không phải lý do dừng", p9_luat_skill),
            ("P9", "Mọi script chạy không để __pycache__ trong thư mục skill", p8),
        ], loc)
    finally:
        don(args)
    return ket_thuc(args)


if __name__ == "__main__":
    sys.exit(main())
