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

# ===== BỘ KIỂM RIÊNG CỦA narrated-video =====
MAU = VD / "du-an-mau"
KH_MAU = json.loads((VD / "ke-hoach-tuong-thuat-mau.json").read_text(encoding="utf-8"))
TEN_KH = KH_MAU["ten"]
CLIP_A, CLIP_B, CLIP_C, CLIP_D = "2026-03-14_133012", "2026-03-14_134540", "2026-03-14_140502", "2026-11-16_164522"
_C = {}


def du_an_moi(ten):
    d = TAM / ten
    shutil.copytree(MAU, d)
    return d


def viet_kh(da, kh, ten=None):
    f = da / "ke-hoach" / ((ten or TEN_KH) + ".json")
    f.write_text(json.dumps(kh, ensure_ascii=False, indent=2), encoding="utf-8")
    return f


def kh_moi(**sua):
    kh = json.loads(json.dumps(KH_MAU))
    kh.update(sua)
    return kh


def cho_chi_kiem(da, kh, han=900):
    f = viet_kh(da, kh)
    return chay("dung.py", f, "--du-an", da, "--chi-kiem", han=han)


def can_dung():
    can_ffmpeg()
    thieu_thu_vien("numpy", "PIL", "cv2", "faster_whisper")
    if not model_co("small"):
        raise Bo("model giọng nói small (chạy cai-dat.py --chi-tai-model small)")


def p1():
    can_dung()
    da = du_an_moi("p1")
    rc, o = cho_chi_kiem(da, kh_moi())
    assert rc == 0, "kế hoạch mẫu phải qua --chi-kiem: " + o[-600:]
    assert "Kế hoạch ĐÚNG: 7 câu" in o, o[-400:]
    assert "caption-proofread" in o and "BƯỚC TIẾP" in o and "mối nối" not in o, "--chi-kiem chỉ kiểm kế hoạch, chưa tạo giọng và chưa nghe lại mối nối: " + o[-400:]
    assert not list((da / "xuat").glob("*.mp4")), "--chi-kiem không được dựng video"


def thu_sai(da, ten_ca, kh, mong, chua=None):
    rc, o = cho_chi_kiem(da, kh, han=600)
    assert rc == 2 and "KẾ HOẠCH SAI" in o, "%s: phải bị chặn với KẾ HOẠCH SAI (mã %s). In ra: %s" % (ten_ca, rc, o[-400:])
    assert mong in o, "%s: thiếu dòng báo %r. In ra: %s" % (ten_ca, mong, o[-500:])


def sua_loi(da, clip, ham):
    f = da / "phan-tich" / (clip + ".loi.json")
    j = json.loads(f.read_text(encoding="utf-8"))
    ham(j)
    f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")


def p2():
    can_dung()
    da = du_an_moi("p2")

    def kh_cau(i, **thay):
        kh = kh_moi()
        kh["cau"][i] = dict(kh["cau"][i], **thay)
        return kh
    thu_sai(da, "id không có trong loi.json", kh_cau(0, id=CLIP_A + "#9"), "không có câu %s#9" % CLIP_A)
    thu_sai(da, "nhan_manh không có trong câu", kh_cau(0, nhan_manh=["xyzxyz"]), "nhan_manh \"xyzxyz\" không phải từ trong câu")
    thu_sai(da, "chưa đủ 3 câu", dict(kh_moi(), cau=kh_moi()["cau"][:2]), "cau phải là danh sách 3–12 câu")
    thu_sai(da, "tổng quá ngắn", dict(kh_moi(), cau=kh_moi()["cau"][:4]), "nên 15–75 giây")
    thu_sai(da, "độ dài lệch đề bài", dict(kh_moi(), dai_muc_tieu=40), "ĐỘ DÀI LỆCH ĐỀ BÀI")
    thu_sai(da, "sua_tu của từ không có", dict(kh_moi(), sua_tu={"khongco": "x"}), "sua_tu: từ \"khongco\" không xuất hiện")
    thu_sai(da, "tiêu đề ngắn quá", dict(kh_moi(), tieu_de="ab"), "tieu_de (tuỳ chọn)")
    kh = kh_moi()
    kh["cau"][6]["canh_phu"] = [{"o_giay": 0.8, "d": 0.5, "clip": CLIP_D, "tu": 1.0}]
    thu_sai(da, "cảnh phụ quá ngắn", kh, "d phải trong 0.8–3.5 giây")
    kh = kh_moi()
    kh["cau"][6]["canh_phu"] = [{"o_giay": 0.8, "d": 0.9, "clip": CLIP_C, "tu": 1.0}]
    thu_sai(da, "cảnh phụ lấy từ đoạn bị loại", kh, "không nằm trong đoạn dùng được")
    kh = kh_moi()
    kh["cau"][6]["canh_phu"] = [{"o_giay": 0.8, "d": 0.9, "clip": CLIP_D, "tu": 5.5}]
    thu_sai(da, "cảnh phụ vượt độ dài clip", kh, "không nằm trong đoạn dùng được")
    # câu nghi bịa (đánh dấu trong loi.json) và từ whisper không chắc
    sua_loi(da, CLIP_A, lambda j: j["cau"][1].update(nghi_bia=True, ly_do_nghi_bia=["cau-bia-mau"]))
    thu_sai(da, "câu nghi bịa", kh_moi(), "bị đánh dấu nghi bịa")
    shutil.copy2(MAU / "phan-tich" / (CLIP_A + ".loi.json"), da / "phan-tich" / (CLIP_A + ".loi.json"))
    sua_loi(da, CLIP_B, lambda j: j["cau"][0]["tu_chi_tiet"][2].update(p=0.3))
    kh = kh_moi()
    kh.pop("da_xac_nhan_chinh_ta", None)
    thu_sai(da, "từ whisper không chắc, chưa hỏi người dùng", kh, "CẦN NGƯỜI DÙNG XÁC NHẬN CHÍNH TẢ")
    kh["da_xac_nhan_chinh_ta"] = True
    rc, o = cho_chi_kiem(da, kh, han=900)
    assert rc == 0, "người dùng đã xác nhận chính tả thì phải qua: " + o[-500:]


def p3():
    """Luật gio_tay BẬT bằng luat-noi-dung.json của dự án: hành vi cũ (đoạn giơ tay buộc cảnh phụ che)."""
    can_dung()
    da = du_an_moi("p3")
    (da / "luat-noi-dung.json").write_text(json.dumps({"gio_tay": True}), encoding="utf-8")
    # nhãn cu_chi_tay trong phan-tich: đoạn 0–2 s của clip A có giơ tay (tách đoạn 0–6 s thành 0–2 và 2–6)
    f = da / "phan-tich" / (CLIP_A + ".json")
    j = json.loads(f.read_text(encoding="utf-8"))
    d0 = j["doan"][0]
    j["doan"][0:1] = [dict(d0, den=2.0, cu_chi_tay=True), dict(d0, tu=2.0)]
    f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    thu_sai(da, "giơ tay chưa có cảnh phụ che", kh_moi(), "có giơ/vẫy tay (phan-tich ghi cu_chi_tay) mà chưa có canh_phu che")
    kh = kh_moi()
    kh["cau"][0]["canh_phu"] = [{"o_giay": 0.0, "d": 2.2, "clip": CLIP_D, "tu": 0.0}]
    thu_sai(da, "cảnh phụ dùng lại đoạn đã dùng", kh, "cảnh phụ thứ 1 của câu 7 lấy đoạn clip %s giây 1.0–1.9, trùng đoạn cảnh phụ thứ 1 của câu 1 (0.0–2.2)" % CLIP_D)
    kh = kh_moi()
    kh["cau"][2]["canh_phu"] = [{"o_giay": 0.0, "d": 1.0, "clip": CLIP_A, "tu": 1.0}]       # đúng đoạn tiếng của câu 1 (cùng clip)
    rc, o = cho_chi_kiem(da, kh, han=600)
    assert rc == 2 and "cảnh phụ thứ 1 của câu 3 lấy đoạn clip %s giây 1.0–2.0, trùng lời của câu 1 (" % CLIP_A in o, "thông báo trùng lời phải nêu cảnh phụ thứ k của câu i, clip, giây, câu j: " + o[-700:]
    assert "gồm đệm 0.10 giây trước từ đầu và 0.12 giây sau từ cuối" in o, "thông báo trùng phải nói rõ đệm: " + o[-500:]
    kh = kh_moi()
    kh["cau"][0]["canh_phu"] = [{"o_giay": 0.0, "d": 2.2, "clip": CLIP_D, "tu": 0.0}]
    kh["cau"][0]["canh_phu"] = [{"o_giay": 0.0, "d": 2.2, "clip": CLIP_D, "tu": 3.0}]
    rc, o = cho_chi_kiem(da, kh, han=900)
    assert rc == 0 and "giơ/vẫy tay" not in o, "đã phủ cảnh phụ che trọn đoạn giơ tay mà vẫn bị báo: " + o[-500:]


def gan_nhan_gio_tay(da):
    """Đoạn 0–2 s của clip A đánh cu_chi_tay=true (tách đoạn 0–6 s thành 0–2 và 2–6)."""
    f = da / "phan-tich" / (CLIP_A + ".json")
    j = json.loads(f.read_text(encoding="utf-8"))
    d0 = j["doan"][0]
    j["doan"][0:1] = [dict(d0, den=2.0, cu_chi_tay=True), dict(d0, tu=2.0)]
    f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")


def p6():
    """Mặc định mọi luật tuỳ chọn TẮT: đoạn giơ tay không bị bắt, tu-cam.txt không áp; bật thì hành vi cũ trở lại; tệp luật sai bị báo rõ."""
    can_dung()
    da = du_an_moi("p6")
    gan_nhan_gio_tay(da)
    rc, o = cho_chi_kiem(da, kh_moi(), han=900)
    assert rc == 0 and "giơ/vẫy tay" not in o and "MÁY DÒ THẤY" not in o and "Kế hoạch ĐÚNG" in o, "mặc định (luật giơ tay tắt) mà đoạn giơ tay vẫn bị bắt: " + o[-500:]
    # tu-cam.txt chỉ có tác dụng khi luật ten_thiet_bi bật
    (da / "tu-cam.txt").write_text("# từ không được nhắc trong tiêu đề\nđi bộ\n", encoding="utf-8")
    rc, o = cho_chi_kiem(da, kh_moi(), han=900)
    assert rc == 0, "luật ten_thiet_bi tắt mà tieu_de vẫn bị đối chiếu tu-cam.txt: " + o[-400:]
    (da / "luat-noi-dung.json").write_text(json.dumps({"ten_thiet_bi": True}), encoding="utf-8")
    thu_sai(da, "tiêu đề có từ trong tu-cam.txt khi luật bật", kh_moi(), "tieu_de (tuỳ chọn) phải là chữ 3–40 ký tự, không nhắc từ trong tu-cam.txt")
    # bật giơ tay trong cùng tệp: bắt lại
    (da / "luat-noi-dung.json").write_text(json.dumps({"gio_tay": True}), encoding="utf-8")
    thu_sai(da, "giơ tay khi luật bật", kh_moi(), "có giơ/vẫy tay (phan-tich ghi cu_chi_tay) mà chưa có canh_phu che")
    # tệp luật sai thì báo rõ, không đoán
    for noi_dung, mong in (('{"gio_tai": true}', 'khoá "gio_tai" không có'), ('{"chan_dat": "co"}', "phải là true hoặc false"), ("{khong phai json", "luat-noi-dung.json không đọc được")):
        (da / "luat-noi-dung.json").write_text(noi_dung, encoding="utf-8")
        f = viet_kh(da, kh_moi())
        rc, o = chay("dung.py", f, "--du-an", da, "--chi-kiem", han=300)
        assert rc != 0 and mong in o, "tệp luật %s phải bị báo %r (mã %s): %s" % (noi_dung, mong, rc, o[-400:])
    # có dòng chú thích // và khoá _ghi_chu thì vẫn đọc được
    (da / "luat-noi-dung.json").write_text('// chú thích\n{"_ghi_chu": "x", "gio_tay": false}\n', encoding="utf-8")
    rc, o = cho_chi_kiem(da, kh_moi(), han=900)
    assert rc == 0, "tệp luật có chú thích bị từ chối: " + o[-400:]


_MA_DEM = r"""
import sys, json
sys.path.insert(0, %(sc)r)
import chung
chung.vao_venv = lambda: None
import importlib.util
sp = importlib.util.spec_from_file_location("dung_kiem", %(dung)r)
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)
dem = {"tay": 0, "tu_the": []}
def tay(*a, **k):
    dem["tay"] += 1
    return []
def tu_the(duong, tu, dai, **k):
    dem["tu_the"].append(round(dai, 2))
    return None
chung.tay_gio_trong_khoang = tay
chung.tu_the_trong_cat = tu_the
from pathlib import Path
kh = json.loads(Path(%(kh)r).read_text(encoding="utf-8"))
m.kiem(kh, Path(%(da)r))
print("DEM " + json.dumps(dem))
"""


def dem_may_do(da, luat):
    f = viet_kh(da, kh_moi())
    lf = da / "luat-noi-dung.json"
    if luat is None:
        if lf.exists():
            lf.unlink()
    else:
        lf.write_text(json.dumps(luat), encoding="utf-8")
    ma = _MA_DEM % {"sc": str(SC), "dung": str(SC / "dung.py"), "kh": str(f), "da": str(da)}
    r = subprocess.run([sys.executable, "-c", ma], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env=moi_truong())
    dong = [d for d in (r.stdout or "").splitlines() if d.startswith("DEM ")]
    assert dong, "không đếm được lần gọi máy dò: " + ((r.stdout or "") + (r.stderr or ""))[-500:]
    return json.loads(dong[-1][4:])


def p7():
    """Công tắc quyết định máy dò tư thế có chạy hay không: tắt hết thì chỉ dò 3 giây đầu của câu đầu (luật 3 giây đầu luôn bật), không dò tay."""
    can_dung()
    da = du_an_moi("p7")
    mac_dinh = dem_may_do(da, None)
    assert mac_dinh["tay"] == 0 and len(mac_dinh["tu_the"]) == 1 and mac_dinh["tu_the"][0] <= 3.21, "mặc định: không được dò tay, chỉ dò 3 giây đầu của câu đầu: %s" % mac_dinh
    chi_tay = dem_may_do(da, {"gio_tay": True})
    assert chi_tay["tay"] == 7 and len(chi_tay["tu_the"]) == 1, "bật gio_tay: dò tay mọi câu, vẫn chỉ dò tư thế 3 giây đầu: %s" % chi_tay
    chi_ao = dem_may_do(da, {"ao_rong": True})
    assert chi_ao["tay"] == 0 and len(chi_ao["tu_the"]) == 7, "bật ao_rong: dò tư thế cả câu của mọi câu, không dò tay: %s" % chi_ao
    ca_hai = dem_may_do(da, {"gio_tay": True, "ao_rong": True})
    assert ca_hai["tay"] == 7 and len(ca_hai["tu_the"]) == 7, "bật cả hai: %s" % ca_hai


def p8():
    """Bản phân tích viết tay thiếu thoi_luong vẫn dùng được: lấy từ .do.json, không có thì ffprobe clip (trước đây KeyError)."""
    can_dung()
    da = du_an_moi("p8")
    f = da / "phan-tich" / (CLIP_D + ".json")
    j = json.loads(f.read_text(encoding="utf-8"))
    assert "thoi_luong" in j
    j.pop("thoi_luong")
    f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, o = cho_chi_kiem(da, kh_moi(), han=900)
    assert rc == 0 and "KeyError" not in o and "Traceback" not in o, "thiếu thoi_luong (còn .do.json) phải vẫn kiểm được: " + o[-500:]
    (da / "phan-tich" / (CLIP_D + ".do.json")).unlink()
    rc, o = cho_chi_kiem(da, kh_moi(), han=900)
    assert rc == 0 and "Traceback" not in o, "thiếu thoi_luong và .do.json phải lấy độ dài bằng ffprobe: " + o[-500:]
    kh = kh_moi()
    kh["cau"][6]["canh_phu"] = [{"o_giay": 0.8, "d": 0.9, "clip": CLIP_D, "tu": 5.5}]
    thu_sai(da, "cảnh phụ vượt độ dài clip khi thiếu thoi_luong", kh, "không nằm trong đoạn dùng được")


def kh_soat_chu(kh, **them):
    j = {"ten": kh["ten"], "loai": "tuong-thuat", "cau_hash": chung.cau_hash(kh), "de_nghi_sua_tu": {}, "de_nghi_sua_cau": {}, "phai_doi_cau": [],
         "khac_do_dai": [], "lech_loi": [], "can_hoi_nguoi_dung": [], "do_tin_thap": []}
    j.update(them)
    return j


def viet_soat(da, j):
    (da / "ke-hoach" / (TEN_KH + ".soat-chu.json")).write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")


def thu_dung_bi_chan(da, kh, mong, han=600):
    f = viet_kh(da, kh)
    rc, o = chay("dung.py", f, "--du-an", da, han=han)
    assert rc != 0 and mong in o, "dựng thật phải bị từ chối với %r (mã %s). In ra: %s" % (mong, rc, o[-500:])
    assert not list((da / "xuat").glob("*.mp4")), "bị từ chối mà vẫn ghi video"


def p4():
    """Lệnh dựng thật từ chối khi chưa soát chữ. Tệp .soat-chu.json viết tay (mô phỏng đầu ra của skill caption-proofread), không chạy model lớn."""
    can_dung()
    da = du_an_moi("p4")
    kh = kh_moi()
    thu_dung_bi_chan(da, kh, "CHƯA SOÁT CHỮ")
    viet_soat(da, kh_soat_chu(dict(kh, cau=kh["cau"][:3])))
    thu_dung_bi_chan(da, kh, "Kế hoạch đã đổi câu/thẻ sau lần soát chữ")
    viet_soat(da, kh_soat_chu(kh, phai_doi_cau=[{"cau": 3, "id": CLIP_A + "#3"}]))
    thu_dung_bi_chan(da, kh, "caption-proofread báo 1 câu lệch nhiều")
    viet_soat(da, kh_soat_chu(kh, can_hoi_nguoi_dung=[{"cau": 1, "tu": "P845", "ly_do": "mã số"}]))
    thu_dung_bi_chan(da, kh, "Còn 1 từ caption-proofread cần người dùng trả lời")
    lech = [{"loai": "khac", "in": "dạo", "nghe": "rạo", "vi_tri": 7, "o_cuoi_cau": False, "cau": 1}]
    viet_soat(da, kh_soat_chu(kh, lech_loi=lech))
    kh2 = dict(kh, tra_loi={}, giu_nguyen_da_hoi_lai=False)
    thu_dung_bi_chan(da, kh2, "CÒN 1 CHỖ CHỮ IN KHÁC LỜI NGHE LẠI")
    kh3 = dict(kh, tra_loi={"dạo": "giữ nguyên"}, giu_nguyen_da_hoi_lai=False)
    thu_dung_bi_chan(da, kh3, "CẢNH BÁO GIỮ NGUYÊN CHỮ LỆCH LỜI")
    sj = json.loads((da / "ke-hoach" / (TEN_KH + ".soat-chu.json")).read_text(encoding="utf-8"))
    assert sj.get("canh_bao_giu_nguyen") and sj["canh_bao_giu_nguyen"][0]["da_hoi_lai"] is False, "phải ghi cảnh báo giữ nguyên vào tệp soát"


def anh_khung(video, t, ra):
    chung.ffmpeg(["-ss", "%.3f" % t, "-i", str(video), "-frames:v", "1", str(ra)], han=120)
    from PIL import Image
    return Image.open(ra).convert("RGB")


def p5():
    """Dựng thật một video 18 giây từ kế hoạch mẫu, rồi đo lại bằng ffmpeg (không tin dòng 'Đo:' của chính script)."""
    can_dung()
    da = du_an_moi("p5")
    kh = kh_moi()
    viet_kh(da, kh)
    lech = [{"loai": "khac", "in": "cảm", "nghe": "Tạm", "vi_tri": 1, "o_cuoi_cau": True, "cau": 6},
            {"loai": "khac", "in": "nhẫn", "nghe": "dẫn", "vi_tri": 9, "o_cuoi_cau": False, "cau": 7}]
    viet_soat(da, kh_soat_chu(kh, lech_loi=lech))        # tệp soát viết tay: người dùng đã trả lời giữ nguyên hai chỗ (tra_loi trong kế hoạch mẫu)
    rc, o = chay("dung.py", da / "ke-hoach" / (TEN_KH + ".json"), "--du-an", da, han=2400)
    assert rc == 0 and "XONG:" in o, "dựng thật lỗi (mã %s): %s" % (rc, o[-800:])
    assert "Nghe lại các mối nối bằng whisper small" in o and o.count("  mối nối ") == 6 and "LẶP TỪ" not in o, "phải nghe lại đủ 6 mối nối và không thấy lặp từ: " + o[-900:]
    mp4 = da / "xuat" / (TEN_KH + ".mp4")
    dj = json.loads((da / "xuat" / (TEN_KH + ".dung.json")).read_text(encoding="utf-8"))
    ts = thong_so(mp4)
    assert (ts["w"], ts["h"]) == (1080, 1920) and abs(ts["fps"] - 30) < 0.01, "khung hình %sx%s %s fps" % (ts["w"], ts["h"], ts["fps"])
    assert ts["codec"] == "h264" and ts["pix_fmt"] == "yuv420p" and ts["sample_rate"] == 48000, "codec/âm: %s" % ts
    assert abs(ts["dai"] - dj["thoi_luong"]) < 0.15, "dài %.2f giây, ghi nhận %.2f" % (ts["dai"], dj["thoi_luong"])
    assert 15 <= ts["dai"] <= 22, "dài %.1f giây, kế hoạch mẫu ước 18 giây" % ts["dai"]
    am = chung.do_am_luong(mp4)
    assert abs(am["I"] + 14) <= 1.2 and am["TP"] <= -1.0, "âm lượng I=%.1f LUFS TP=%.1f dBFS (cần -14 ±1,2 và đỉnh ≤ -1)" % (am["I"], am["TP"])
    assert len(dj["cau"]) == 7 and [c["id"] for c in dj["cau"]] == [c["id"] for c in kh["cau"]], "thứ tự câu trong video khác kế hoạch"
    assert len(dj["phu_de"]) >= 7 and all(0 <= p["bat_dau"] < p["ket_thuc"] <= dj["thoi_luong"] + 0.05 for p in dj["phu_de"]), "mốc phụ đề lạ"
    truoc = 0.0
    for p in dj["phu_de"]:
        assert p["bat_dau"] >= truoc - 0.05, "phụ đề chồng nhau ở %.2f" % p["bat_dau"]
        truoc = p["ket_thuc"]
        hc = p["hop_chu"]
        assert hc["x0"] >= 60 and hc["x1"] <= 920 and 150 <= hc["y0"] and hc["y1"] <= 1480, "phụ đề ra ngoài vùng an toàn: %s" % p
    chu_in = " ".join(p["chu"] for p in dj["phu_de"]).lower()
    assert "mát" in chu_in and "mắt" not in chu_in, "sua_cau của câu 2 (mắt -> mát) không được áp dụng: " + chu_in
    # (a) phụ đề thật sự được vẽ: nhiều điểm ảnh trắng trong hộp chữ hơn vùng đối chứng cùng cỡ
    p1_ = dj["phu_de"][1]
    t = (p1_["bat_dau"] + p1_["ket_thuc"]) / 2
    im = anh_khung(mp4, t, TAM / "p5-chu.png")
    hc = p1_["hop_chu"]
    import numpy as np
    arr = np.asarray(im).astype(int)

    def dem(x0, y0, x1, y1):
        r = arr[y0:y1, x0:x1]
        y = 0.299 * r[..., 0] + 0.587 * r[..., 1] + 0.114 * r[..., 2]
        return int((r.min(axis=2) >= 235).sum()), int((y < 35).sum())        # (điểm trắng, điểm tối)
    trang_co, toi_co = dem(hc["x0"], hc["y0"], hc["x1"], hc["y1"])
    trang_dc, toi_dc = dem(hc["x0"], hc["y0"] - 360, hc["x1"], hc["y1"] - 360)
    # phụ đề có nền/viền tối và chữ trắng; hình nền mẫu không có điểm tối (vạch trắng chạy ngang có thể rơi vào cả hai vùng nên không dùng để so)
    assert toi_co >= 1500 and toi_co > 5 * max(toi_dc, 1) and trang_co >= 500, "không thấy chữ phụ đề trong hộp chữ (trắng %d, tối %d; vùng đối chứng trắng %d, tối %d)" % (trang_co, toi_co, trang_dc, toi_dc)
    # (b) cảnh phụ: lúc cảnh phụ chạy, hình đổi sang cảnh của clip khác (cảnh D màu tím: đỏ trội hơn lục), hình người nói thì xanh dương/xanh lá
    t_cau7 = sum(c["dur"] for c in dj["cau"][:6])
    cp = kh["cau"][6]["canh_phu"][0]
    t_pu = t_cau7 + cp["o_giay"] + cp["d"] / 2
    t_nguoi = t_cau7 + 0.3
    def mau_tb(tt, ten):
        im2 = anh_khung(mp4, tt, TAM / ten)
        reg = im2.crop((200, 800, 880, 1100)).resize((1, 1))
        return reg.getpixel((0, 0))
    r_, g_, b_ = mau_tb(t_pu, "p5-phu.png")
    assert r_ > g_ + 15, "lúc cảnh phụ (giây %.1f) hình phải là cảnh tím của clip khác, đo được RGB %s" % (t_pu, (r_, g_, b_))
    r2, g2, b2 = mau_tb(t_nguoi, "p5-nguoi.png")
    assert r2 < g2 + 5, "lúc người nói (giây %.1f) hình không được là cảnh tím, đo được RGB %s" % (t_nguoi, (r2, g2, b2))
    # (c) nhạc nền có mặt: đỉnh 110 Hz (nốt trầm của nhạc mẫu) nổi hẳn so với vùng lân cận
    wav = TAM / "p5-am.wav"
    chung.ffmpeg(["-i", str(mp4), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)], han=120)
    import wave
    import numpy as np
    with wave.open(str(wav), "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768
    F = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    fr = np.fft.rfftfreq(len(x), 1 / 16000)
    dinh = F[(fr >= 108) & (fr <= 112)].sum() / max(1, ((fr >= 108) & (fr <= 112)).sum())
    nen = np.median(F[((fr >= 90) & (fr <= 106)) | ((fr >= 114) & (fr <= 130))])
    assert dinh > 8 * nen, "không thấy nốt 110 Hz của nhạc nền trong video (đỉnh/nền = %.1f)" % (dinh / max(nen, 1e-12))
    _C["video"] = mp4
    _C["do"] = ts


def _lam_canh(ra, mau, the_mau):
    """Cảnh 3 giây 1080x1920 30 fps một màu; the_mau=True thì gắn thẻ màu (tv, bt470bg) như clip của máy quay khác."""
    vf = "format=yuv420p" + (",setparams=colorspace=bt470bg:color_primaries=bt470bg:color_trc=smpte170m:range=tv" if the_mau else "")
    chung.ffmpeg(["-f", "lavfi", "-i", "color=c=%s:s=1080x1920:r=30:d=3" % mau, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                  "-pix_fmt", "yuv420p", "-r", "30", str(ra)], han=120)


def _ma_hoa_cu(hinh, pngs, ra, dai):
    """Bản ma_hoa_cuoi CŨ (trước khi sửa lỗi mất chữ): PNG chữ là luồng một khung, không lặp. Dùng để chứng minh phép đo bắt được bản lỗi."""
    args = ["-i", str(hinh)]
    for p, _, _ in pngs:
        args += ["-i", str(p)]
    parts, cur = [], "0:v"
    for i, (_, a, b) in enumerate(pngs):
        parts.append("[%s][%d:v]overlay=0:0:enable='gte(t,%.3f)*lt(t,%.3f)':format=auto[v%d]" % (cur, i + 1, a, b, i + 1))
        cur = "v%d" % (i + 1)
    parts.append("[%s]format=yuv420p[vf]" % cur)
    chung.ffmpeg(args + ["-filter_complex", ";".join(parts), "-map", "[vf]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", "30", "-t", "%.3f" % dai, str(ra)], han=300)


def p10():
    """Phép đo chữ thật bằng điểm ảnh: BẮT được bản lỗi cũ (chữ mất sau chỗ đổi thẻ màu giữa hai cảnh) trên nền sáng và nền tối, và bản đã sửa thì đủ chữ;
    thẻ màu của mọi cảnh do render_canh dựng ra giống nhau dù nguồn khác thẻ."""
    can_ffmpeg()
    thieu_thu_vien("numpy", "PIL")
    d = TAM / "p10"
    d.mkdir()
    muc = [{"ten": "cụm 1", "kieu": "phu_de", "tu_ve": [["Xin", False], ["chào", True]], "giay": [1.4]},
           {"ten": "cụm 2", "kieu": "phu_de", "tu_ve": [["hôm", False], ["nay", False], ["mình", False]], "giay": [4.6]},
           {"ten": "tiêu đề", "kieu": "tieu_de", "chu": "Máy pha cà phê", "giay": [0.5, 3.0, 5.5]}]
    for tenmau, (m1, m2) in (("sang", ("white", "white")), ("toi", ("0x202020", "0x101010")), ("giua", ("0x808080", "0x606060"))):
        a_, b_, hinh = d / (tenmau + "-a.mp4"), d / (tenmau + "-b.mp4"), d / (tenmau + "-hinh.mp4")
        _lam_canh(a_, m1, False)
        _lam_canh(b_, m2, True)                                    # cảnh sau khác thẻ màu: đúng ca người dùng đã gặp
        chung.noi_canh([a_, b_], hinh, d)
        png = []
        for i, (mc, ga, gb) in enumerate(((muc[0], 0.2, 2.6), (muc[1], 3.4, 5.8), (muc[2], 0.0, 6.0))):
            f = d / ("%s-p%d.png" % (tenmau, i))
            (chung.ve_nhan(mc["chu"], f) if mc["kieu"] == "tieu_de" else chung.ve_phu_de([(w, k) for w, k in mc["tu_ve"]], f))
            png.append((f, ga, gb))
        cu = d / (tenmau + "-cu.mp4")
        _ma_hoa_cu(hinh, png, cu, 6.0)
        kq = chung.kiem_chu_tren_video(cu, muc, d)
        thieu = {(x["ten"], x["giay"]) for x in kq if not x["ok"]}
        assert ("cụm 1", 1.4) not in thieu and ("tiêu đề", 0.5) not in thieu, "%s: chữ trước chỗ đổi thẻ có thật mà bị báo thiếu: %s" % (tenmau, thieu)
        assert ("cụm 2", 4.6) in thieu and ("tiêu đề", 5.5) in thieu, "%s: bản lỗi cũ (chữ mất sau chỗ đổi thẻ màu) phải bị phép đo bắt, đang chỉ báo thiếu: %s" % (tenmau, sorted(thieu))
        # bản đã sửa: cùng hình, ma_hoa_cuoi mới
        wav = d / "im.wav"
        chung.ffmpeg(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "6", "-c:a", "pcm_s16le", str(wav)], han=60)
        moi = d / (tenmau + "-moi.mp4")
        chung.ma_hoa_cuoi(hinh, png, wav, moi, 6.0, crf=19)
        kq = chung.kiem_chu_tren_video(moi, muc, d)
        assert all(x["ok"] for x in kq) and len(kq) == 5, "%s: bản đã sửa phải đủ chữ ở 5 chỗ đo: %s" % (tenmau, [x for x in kq if not x["ok"]])
    # khung hoàn toàn không có chữ (không dán gì) trên nền sáng: phải bị báo thiếu cả ba
    ko = d / "sang-hinh.mp4"
    kq = chung.kiem_chu_tren_video(ko, muc, d)
    assert not any(x["ok"] for x in kq), "video không có chữ nào mà phép đo vẫn cho qua: %s" % kq
    # thẻ màu cảnh do render_canh dựng ra: nguồn có thẻ và nguồn không thẻ cho cùng thẻ bt709/tv
    nguon_the, nguon_tran = d / "sang-b.mp4", d / "sang-a.mp4"
    ts = []
    for i, ng in enumerate((nguon_the, nguon_tran)):
        ra = d / ("canh%d.mp4" % i)
        chung.render_canh(ng, ra, 0.0, 1.0, chung.vf_khung(1080, 1920))
        r = subprocess.run([chung.exe("ffprobe"), "-v", "error", "-select_streams", "v", "-show_entries", "stream=color_range,color_space,color_transfer,color_primaries",
                            "-of", "csv=p=0", str(ra)], capture_output=True, text=True)
        ts.append(r.stdout.strip())
    assert ts[0] == ts[1] == "tv,bt709,bt709,bt709", "thẻ màu cảnh dựng ra phải giống nhau (bt709, tv) dù nguồn khác thẻ: %s" % ts


def p11():
    """Ca đã gặp thật: nguồn của cảnh phụ khác thẻ màu với clip chính, câu đầu có 2 cảnh phụ và sua_cau bỏ từ, nhiều câu từ nhiều clip;
    dựng thật rồi đo chữ trên khung hình MỌI cụm phụ đề và nhãn tiêu đề (không tin sổ dựng)."""
    can_dung()
    da = du_an_moi("p11")
    src = da / "source" / (CLIP_D + ".mp4")
    tmp = da / "source" / "tam.mp4"
    chung.ffmpeg(["-i", str(src), "-c", "copy", "-bsf:v", "h264_metadata=colour_primaries=5:transfer_characteristics=6:matrix_coefficients=5:video_full_range_flag=0", str(tmp)], han=120)
    tmp.replace(src)
    kh = kh_moi()
    r = subprocess.run([sys.executable, "-c", _MA_DEM_DAI % {"sc": str(SC), "dung": str(SC / "dung.py"), "kh": str(viet_kh(da, kh)), "da": str(da)}],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env=moi_truong())
    dong = [x for x in (r.stdout or "").splitlines() if x.startswith("DAI ")]
    assert dong, "không lấy được độ dài câu: " + ((r.stdout or "") + (r.stderr or ""))[-400:]
    dur1 = json.loads(dong[-1][4:])[0]
    kh["cau"][0]["canh_phu"] = [{"o_giay": 0.0, "d": 0.8, "clip": CLIP_D, "tu": 2.2}, {"o_giay": round(dur1 - 0.8 + 0.005, 3), "d": 0.8, "clip": CLIP_D, "tu": 4.2}]       # cảnh phụ đầu câu và cuối câu, hình chính ở giữa (≥ 0,7 s mỗi đoạn)
    kh["cau"][0]["sua_cau"] = {"3": ""}                     # bỏ một từ, như ca đã gặp thật
    kh["tra_loi"] = {"hôm": "hôm nay", "nay": "hôm nay", "dạo": "Dạo"}      # người dùng trả lời: viết "hôm nay" một chỗ, "Dạo" viết hoa
    viet_kh(da, kh)
    ma = _ma_khoi(da, kh)
    viet_soat(da, kh_soat_chu(kh, ma_khoi_chu=ma))                 # mã băm khối chữ đúng: lệnh dựng phải cho qua
    rc, o = chay("dung.py", da / "ke-hoach" / (TEN_KH + ".json"), "--du-an", da, han=2400)
    assert rc == 0 and "XONG:" in o and "chữ có đủ ở" in o, "dựng lỗi hoặc chữ mất (mã %s): %s" % (rc, o[-900:])
    mp4 = da / "xuat" / (TEN_KH + ".mp4")
    dj = json.loads((da / "xuat" / (TEN_KH + ".dung.json")).read_text(encoding="utf-8"))
    assert dj["kiem_chu"]["thieu"] == [] and dj["kiem_chu"]["so_phep_do"] == len(dj["phu_de"]) + 3, "sổ dựng phải ghi kết quả đo chữ: %s" % dj["kiem_chu"]
    assert sum(1 for p in dj["phu_de"] if p["bat_dau"] > 3.0) >= 5, "ca thử phải có nhiều cụm phụ đề SAU chỗ đổi thẻ màu của câu đầu"
    chu_in = " | ".join(p["chu"] for p in dj["phu_de"] if p["cau"] == 1)
    assert "hôm nay" in chu_in and "hôm nay nay" not in chu_in and "hôm hôm" not in chu_in and "Dạo" in chu_in and " dạo" not in chu_in, "tra_loi phải ĐỔI chữ in (một 'hôm nay', 'Dạo' viết hoa): " + chu_in
    kq = chung.kiem_chu_tren_video(mp4, chung.muc_chu_tu_dung_json(dj), TAM)          # đo lại độc lập, không dùng kết quả của dung.py
    thieu = [x for x in kq if not x["ok"]]
    assert not thieu, "chữ mất trên khung hình thật: %s" % thieu[:4]


_MA_KHOI = r"""
import sys, json
sys.path.insert(0, %(sc)r)
import chung
chung.vao_venv = lambda: None
import importlib.util
sp = importlib.util.spec_from_file_location("dung_kiem", %(dung)r)
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)
from pathlib import Path
kh = json.loads(Path(%(kh)r).read_text(encoding="utf-8"))
print("MA " + m.ma_khoi_chu(m.khoi_chu_se_in(kh, Path(%(da)r))))
"""


def _ma_khoi(da, kh):
    r = subprocess.run([sys.executable, "-c", _MA_KHOI % {"sc": str(SC), "dung": str(SC / "dung.py"), "kh": str(viet_kh(da, kh)), "da": str(da)}],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env=moi_truong())
    dong = [x for x in (r.stdout or "").splitlines() if x.startswith("MA ")]
    assert dong, "không tính được mã khối chữ: " + ((r.stdout or "") + (r.stderr or ""))[-400:]
    return dong[-1][3:]


_MA_DEM_DAI = r"""
import sys, json
sys.path.insert(0, %(sc)r)
import chung
chung.vao_venv = lambda: None
import importlib.util
sp = importlib.util.spec_from_file_location("dung_kiem", %(dung)r)
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)
from pathlib import Path
kh = json.loads(Path(%(kh)r).read_text(encoding="utf-8"))
ds, chon = m.kiem(kh, Path(%(da)r))
print("DAI " + json.dumps([c["dur"] for c in chon]))
"""


_MA_TL = r"""
import sys, json
sys.path.insert(0, %(sc)r)
import chung
chung.vao_venv = lambda: None
import importlib.util
sp = importlib.util.spec_from_file_location("dung_kiem", %(dung)r)
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)
def W(txt):
    return [{"w": w, "tu": i * 0.4, "den": i * 0.4 + 0.3, "p": 0.9} for i, w in enumerate(txt.split())]
ws = W("Mã sản phẩm là KP 215 nặng 3,5 kg giá 4.900.000 đồng")
tl = chung.tra_loi_doi_chu({"tra_loi": {"KP": "KP215", "215": "KP215", "3,5": "3,5 kg", "4.900.000": "4.900.000 đồng", "đồng": "giữ nguyên", "nặng": "nặng"}})
ra = {}
def in_ra(c, tlx):
    cum, ap = m.chu_cac_cum(c, ws, {}, tlx)
    return " | ".join(" ".join(chung.chu_hien_thi(w) for w, _ in x) for x in cum if x), [x["thanh"] for x in ap]
ra["co_tra_loi"] = in_ra({"tu_tu": 11}, tl)
ra["khong_tra_loi"] = in_ra({"tu_tu": 11}, {})
ra["sua_cau_hai_vi_tri"] = in_ra({"tu_tu": 11, "sua_cau": {"15": "KP", "16": "215"}}, tl)       # chép de_nghi_sua_cau (hai từ) rồi trả lời liền: vẫn phải in liền
ra["sua_cau_bo_tu"] = in_ra({"tu_tu": 11, "sua_cau": {"11": ""}}, tl)
ra["khoa"] = sorted(tl)
print("KQ " + json.dumps(ra, ensure_ascii=False))
"""


def p12_tl():
    """tra_loi ĐỔI chữ in (người dùng trả lời "KP215", video in "KP 215" là lỗi): "KP"+"215" -> "KP215" liền; "3,5" -> "3,5 kg" không in kg hai lần; "giữ nguyên" không đổi;
    sua_cau chép từ đề nghị (hai vị trí) rồi trả lời liền vẫn ra "KP215"; --chi-kiem in dòng tra_loi đổi chữ."""
    r = subprocess.run([sys.executable, "-c", _MA_TL % {"sc": str(SC), "dung": str(SC / "dung.py")}], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=120, env=moi_truong())
    dong = [x for x in (r.stdout or "").splitlines() if x.startswith("KQ ")]
    assert dong, "không chạy được: " + ((r.stdout or "") + (r.stderr or ""))[-500:]
    ra = json.loads(dong[-1][3:])
    cum, ap = ra["co_tra_loi"]
    assert "KP215" in cum and "KP 215" not in cum, "phải in KP215 liền, không phải 'KP 215': " + cum
    assert cum.count("3,5 kg") == 1 and "kg kg" not in cum, "'3,5 kg' chỉ in một lần: " + cum
    assert cum.count("4.900.000 đồng") == 1 and "đồng đồng" not in cum, "'4.900.000 đồng' chỉ in một lần: " + cum
    assert sorted(ap) == sorted(["KP215", "3,5 kg", "4.900.000 đồng"]), "các chỗ tra_loi đã áp: %s" % ap
    assert "KP 215" in ra["khong_tra_loi"][0] and not ra["khong_tra_loi"][1], "không có tra_loi thì giữ nguyên chữ gốc: %s" % ra["khong_tra_loi"]
    assert "KP215" in ra["sua_cau_hai_vi_tri"][0] and "KP 215" not in ra["sua_cau_hai_vi_tri"][0], "sua_cau hai vị trí + tra_loi liền: " + ra["sua_cau_hai_vi_tri"][0]
    assert not ra["sua_cau_bo_tu"][0].startswith("Mã") and "KP215" in ra["sua_cau_bo_tu"][0], ra["sua_cau_bo_tu"]
    assert "đồng" not in ra["khoa"] and "nặng" in ra["khoa"], "mục 'giữ nguyên' không được là mục đổi chữ: %s" % ra["khoa"]
    # --chi-kiem in chỗ tra_loi đổi chữ, và báo khoá không khớp
    can_ffmpeg()
    da = du_an_moi("p12tl")
    kh = kh_moi()
    kh["tra_loi"] = {"hôm": "hôm nay", "nay": "hôm nay", "KhôngCóTừNày": "x"}
    rc, o = cho_chi_kiem(da, kh, han=600)
    assert rc == 0 and 'tra_loi ĐỔI CHỮ IN ở câu 1: "hôm" + "nay" -> "hôm nay"' in o, "--chi-kiem phải in chỗ tra_loi đổi chữ: " + o[-600:]
    assert 'tra_loi khoá "KhôngCóTừNày"' in o and "không có tác dụng" in o and "không chặn" in o, "khoá tra_loi không khớp phải được báo, nói rõ không chặn: " + o[-600:]
    # khoá đã bị gộp vào từ khác (người dùng trả lời "KP215" cho cả "KP" lẫn "215", sua_cau gộp thành một từ): máy phải nêu khoá nào và gộp vào từ nào
    kh = kh_moi()
    kh["cau"][0]["sua_cau"] = {"4": "hôm nay", "5": ""}                       # hôm + nay đã gộp thành "hôm nay" ngay trong sua_cau
    kh["tra_loi"] = {"hôm": "hôm nay", "nay": "hôm nay"}
    rc, o = cho_chi_kiem(da, kh, han=600)
    assert rc == 0 and 'tra_loi khoá "hôm"' in o and 'đã được gộp vào "hôm nay"' in o and "không chặn" in o, "khoá bị gộp phải được báo kèm từ đã gộp vào: " + o[-700:]


def p15_luat_skill():
    kiem_cau_trong_skill("Hình không khớp điều người dùng mô tả KHÔNG phải lý do dừng", "Không suy đoán nguồn gốc clip", "còn chưa xác nhận", "chữ đúng 100%")


def p13_cai_dat():
    kiem_cai_dat_model(True)


def p14_tra_loi_chung():
    """B3: người dùng trả lời gộp: tra_loi_chung chứa câu họ nói, áp cho mục chưa trả lời riêng, lệnh dựng in rõ riêng/gộp; thiếu cả hai thì từ chối.
    Mã băm khối chữ (ma_khoi_chu) khác chữ sắp in thì lệnh dựng từ chối bắt chạy lại caption-proofread. Tệp soát viết tay, không chạy model lớn."""
    can_ffmpeg()
    da = du_an_moi("p14")
    kh = kh_moi()
    hoi = [{"cau": 1, "tu": "KP", "vi_tri": 3, "ly_do": "mã số/số liệu"}, {"cau": 2, "tu": "215", "vi_tri": 4, "ly_do": "mã số/số liệu"}, {"cau": 2, "tu": "giá", "vi_tri": 5, "ly_do": "x"}]
    kh["tra_loi"] = {"KP": "KP215"}
    viet_soat(da, kh_soat_chu(kh, can_hoi_nguoi_dung=hoi))
    thu_dung_bi_chan(da, kh, "Còn 2 từ caption-proofread cần người dùng trả lời")
    kh["tra_loi_chung"] = "các chữ khác theo bản nghe lại"
    viet_soat(da, kh_soat_chu(kh, can_hoi_nguoi_dung=hoi, ma_khoi_chu="0000000000000000"))
    f = viet_kh(da, kh)
    rc, o = chay("dung.py", f, "--du-an", da, han=600)
    assert rc != 0 and "CHỮ SẼ IN ĐÃ KHÁC KHỐI" in o, "mã băm khối sai phải bị từ chối bắt chạy lại caption-proofread: " + o[-600:]
    assert "Còn 2 từ" not in o and "1 mục theo trả lời RIÊNG" in o and "2 mục theo trả lời GỘP" in o and "các chữ khác theo bản nghe lại" in o, "phải in rõ mục theo trả lời riêng/gộp: " + o[-900:]
    j = json.loads((da / "ke-hoach" / (TEN_KH + ".soat-chu.json")).read_text(encoding="utf-8"))
    assert j["tra_loi_theo"]["rieng"] == ["KP"] and j["tra_loi_theo"]["chung"] == ["215", "giá"], "sổ soát phải ghi mục nào theo trả lời nào: %s" % j.get("tra_loi_theo")
    # --chi-kiem khi còn mục chờ xác nhận chính tả: một đường duy nhất, in sẵn lệnh caption-proofread
    da2 = du_an_moi("p14b")
    sua_loi(da2, CLIP_B, lambda j2: j2["cau"][0]["tu_chi_tiet"][2].update(p=0.3))
    kh2 = kh_moi()
    kh2.pop("da_xac_nhan_chinh_ta", None)
    rc, o = cho_chi_kiem(da2, kh2, han=600)
    assert rc == 2 and "CHƯA hỏi người dùng lúc này: chạy skill caption-proofread trước" in o and "BƯỚC TIẾP: skill caption-proofread" in o and "soat-chu.py" in o and "DỪNG" not in o, "--chi-kiem chỉ còn mục xác nhận phải chỉ đường caption-proofread trước: " + o[-800:]


def p12():
    for s in sorted(SC.glob("*.py")):
        if s.name in ("chung.py", "cai-dat.py"):
            continue
        rc, out = chay(s, "--help", bo_env_bytecode=True, han=120)
        assert rc == 0 and "usage" in out.lower(), "%s --help lỗi: %s" % (s.name, out[-200:])
    khong_pycache()


# ---- P16: màu cảnh nguồn khác thẻ màu không lệch sau khi dựng (render_canh đổi THẬT ma trận màu về bt709, không chỉ dán thẻ) ----
NGUONG_LECH_MAU = 10          # lệch lớn nhất của một kênh R/G/B (thang 0–255) ở mảng xanh lá thuần. Bản đổi ma trận thật đo được 1; bản "chỉ dán thẻ" đo được 31 (Mac, ffmpeg 9.0.2)


def _rgb_giua(video, t, ma_tran):
    """Màu (R, G, B) ở giữa khung video tại giây t, giải mã bằng ma trận `ma_tran` (bt709 cho video dựng ra; bt601 cho nguồn bt470bg/smpte170m/không thẻ)."""
    vf = "crop=16:16:(iw-16)/2:(ih-16)/2,scale=in_color_matrix=%s:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=rgb24" % ma_tran
    r = subprocess.run([chung.exe("ffmpeg"), "-nostdin", "-v", "error", "-ss", "%.2f" % t, "-i", str(video), "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-"],
                       capture_output=True, timeout=120)
    assert len(r.stdout) >= 3, "không giải mã được khung hình của %s: %s" % (video, r.stderr.decode("utf-8", "replace")[:200])
    return tuple(r.stdout[:3])


def _nguon_mau(ra, hex_mau, the):
    """Clip 720x1280 một màu thuần, mã hoá theo ma trận BT.601 như clip máy quay cũ; the = 'bt470bg' | 'smpte170m' | 'bt709' | None (không gắn thẻ)."""
    vf = "format=yuv420p"
    if the in ("bt470bg", "smpte170m"):
        vf += ",setparams=colorspace=%s:color_primaries=%s:color_trc=smpte170m:range=tv" % (the, the)
    elif the == "bt709":
        vf = "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv"
    chung.ffmpeg(["-f", "lavfi", "-i", "color=c=%s:s=720x1280:r=30:d=2" % hex_mau, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "12",
                  "-pix_fmt", "yuv420p", "-r", "30", str(ra)], han=120)


def _canh_chi_dan_the(nguon, ra, dai):
    """Bản render_canh LỖI: chỉ dán thẻ bt709 mà không đổi ma trận màu (đúng thứ bản cũ từng có). Dùng để chứng minh phép đo màu bắt được lỗi này."""
    f = "setpts=PTS-STARTPTS,fps=%d,%s,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv,tpad=stop_mode=clone:stop_duration=1" % (
        chung.FPS, chung.vf_khung(720, 1280))
    chung.ffmpeg(["-ss", "0", "-t", "%.3f" % (dai + 0.5), "-i", str(nguon), "-an", "-vf", f, "-frames:v", str(round(dai * chung.FPS)),
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(chung.FPS), str(ra)], han=300)


def _dung_mau(d, ca, chi_dan_the):
    """Dựng một video ngắn từ các cảnh (the, màu): render_canh (hoặc bản lỗi), noi_canh, ma_hoa_cuoi. Trả (video, [(giây giữa cảnh, màu mong đợi, the)])."""
    dai, canh, mong = 1.5, [], []
    for i, (the, hex_mau) in enumerate(ca):
        ng, ra = d / ("ng%d.mp4" % i), d / ("canh%d.mp4" % i)
        _nguon_mau(ng, hex_mau, the)
        (_canh_chi_dan_the(ng, ra, dai) if chi_dan_the else chung.render_canh(ng, ra, 0.0, dai, chung.vf_khung(720, 1280)))
        canh.append(ra)
        # màu "đúng" = màu của clip nguồn giải mã theo đúng ma trận của nó (bt709 nếu gắn bt709; còn lại bt601, cũng là mặc định khi không có thẻ)
        mong.append((i * dai + dai / 2, _rgb_giua(ng, 0.5, "bt709" if the == "bt709" else "bt601"), the))
    hinh, wav, cuoi = d / "hinh.mp4", d / "im.wav", d / "cuoi.mp4"
    chung.noi_canh(canh, hinh, d)
    chung.ffmpeg(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "%.3f" % (dai * len(ca)), "-c:a", "pcm_s16le", str(wav)], han=60)
    chung.ma_hoa_cuoi(hinh, [], wav, cuoi, dai * len(ca), crf=14)
    return cuoi, mong


def _lech_mau(video, mong):
    """Lệch lớn nhất (một kênh) giữa màu đo trên video dựng ra (giải mã bt709) và màu mong đợi, kèm chi tiết từng cảnh."""
    ct, lech = [], 0
    for t, m, the in mong:
        g = _rgb_giua(video, t, "bt709")
        l = max(abs(a - b) for a, b in zip(g, m))
        lech = max(lech, l)
        ct.append("%s: đo %s mong %s lệch %d" % (the or "không thẻ", g, m, l))
    return lech, ct


def p16():
    """Màu của cảnh nguồn gắn bt470bg, smpte170m, không thẻ và bt709 giữ đúng sau render_canh + noi_canh + ma_hoa_cuoi (lệch <= NGUONG_LECH_MAU);
    bản chỉ dán thẻ (không đổi ma trận) bị phép đo bắt."""
    can_ffmpeg()
    d = TAM / "p16"
    d.mkdir()
    ca = [("bt470bg", "0x00C800"), (None, "0x00C800"), ("smpte170m", "0x00C800"), ("bt709", "0xC88C28")]      # xanh lá thuần: màu nhạy nhất với lệch ma trận
    (d / "tot").mkdir()
    (d / "loi").mkdir()
    cuoi, mong = _dung_mau(d / "tot", ca, False)
    lech, ct = _lech_mau(cuoi, mong)
    assert lech <= NGUONG_LECH_MAU, "màu cảnh dựng ra lệch %d (ngưỡng %d): %s" % (lech, NGUONG_LECH_MAU, "; ".join(ct))
    cuoi_loi, mong_loi = _dung_mau(d / "loi", ca, True)
    lech_loi, ct_loi = _lech_mau(cuoi_loi, mong_loi)
    assert lech_loi > 2 * NGUONG_LECH_MAU, "bản chỉ dán thẻ phải bị phép đo màu bắt (lệch > %d) mà chỉ lệch %d: %s" % (2 * NGUONG_LECH_MAU, lech_loi, "; ".join(ct_loi))
    print("    (P16: lệch lớn nhất %d với bản đổi ma trận thật; %d với bản chỉ dán thẻ)" % (lech, lech_loi))


def main():
    args, loc = khoi_dong("Bộ kiểm narrated-video")
    try:
        chay_tung([
            ("P1", "Kiểm kế hoạch mẫu đúng (--chi-kiem: chỉ kiểm, không dựng)", p1),
            ("P2", "Bắt kế hoạch sai: id lạ, nhấn từ lạ, độ dài, độ dài đề bài, cảnh phụ sai, câu nghi bịa, từ whisper không chắc", p2),
            ("P3", "Luật giơ tay BẬT bằng luat-noi-dung.json: đoạn giơ tay buộc phải có cảnh phụ che, cảnh phụ không dùng lại đoạn đã dùng", p3),
            ("P4", "Lệnh dựng thật từ chối khi chưa soát chữ, kế hoạch đổi sau soát, còn chữ lệch lời, còn từ chưa hỏi người dùng", p4),
            ("P5", "Dựng thật: nghe lại 6 mối nối, 1080x1920 30 fps -14 LUFS, phụ đề theo cụm trong vùng an toàn, sửa chữ, cảnh phụ, nhạc nền (đo lại bằng ffmpeg)", p5),
            ("P6", "Mặc định luật giơ tay và tên thiết bị TẮT (không bắt, không áp tu-cam.txt); bật bằng luat-noi-dung.json thì bắt lại; tệp luật sai bị báo rõ", p6),
            ("P7", "Công tắc quyết định máy dò tư thế: tắt hết thì không dò tay, chỉ dò 3 giây đầu của câu đầu; bật thì dò theo từng câu", p7),
            ("P8", "Bản phân tích viết tay thiếu thoi_luong vẫn dùng được (lấy từ số đo lưới hoặc ffprobe)", p8),
            ("P9", "Phép đo chữ thật trên khung hình bắt được bản lỗi cũ (chữ mất sau chỗ đổi thẻ màu), nền sáng/tối/giữa; bản đã sửa đủ chữ; thẻ màu cảnh dựng ra giống nhau", p10),
            ("P10", "Ca đã gặp thật (cảnh phụ khác thẻ màu, 2 cảnh phụ ở câu đầu, sua_cau bỏ từ, nhiều clip): dựng thật, chữ có đủ trên khung hình ở mọi cụm phụ đề và nhãn tiêu đề", p11),
            ("P11", "tra_loi ĐỔI chữ in (KP215 liền, 3,5 kg không lặp, giữ nguyên không đổi, ăn khớp sua_cau), --chi-kiem in chỗ đổi", p12_tl),
            ("P12", "cai-dat.py --chi-kiem liệt kê model dò người và model dò tư thế", p13_cai_dat),
            ("P13", "Trả lời gộp (tra_loi_chung) áp cho mục chưa trả lời riêng, in rõ riêng/gộp; mã băm khối chữ sai thì dựng từ chối; --chi-kiem chỉ MỘT đường: caption-proofread trước", p14_tra_loi_chung),
            ("P14", "SKILL.md có luật: hình không khớp không phải lý do dừng; báo cuối lượt nhắc mục còn chưa xác nhận", p15_luat_skill),
            ("P15", "Mọi script chạy không để __pycache__ trong thư mục skill", p12),
            ("P16", "Màu cảnh nguồn gắn bt470bg, smpte170m, không thẻ, bt709 không lệch sau khi dựng (ngưỡng %d/255); bản chỉ dán thẻ bị phép đo bắt" % NGUONG_LECH_MAU, p16),
        ], loc)
    finally:
        don(args)
    return ket_thuc(args)


if __name__ == "__main__":
    sys.exit(main())
