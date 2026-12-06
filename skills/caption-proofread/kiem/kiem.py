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

# ===== BỘ KIỂM RIÊNG CỦA caption-proofread =====
import importlib.util
MAU = VD / "du-an-mau"
KH_MAU = json.loads((VD / "ke-hoach-tuong-thuat-mau.json").read_text(encoding="utf-8"))
TEN_KH = KH_MAU["ten"]
CLIP_A, CLIP_B = "2026-03-14_133012", "2026-03-14_134540"
_C = {}


def du_an_moi(ten):
    d = TAM / ten
    shutil.copytree(MAU, d)
    return d


def kh_goc():
    """Kế hoạch mẫu bỏ phần người dùng đã sửa/trả lời: để caption-proofread phải tự bắt chữ nghe sai."""
    kh = json.loads(json.dumps(KH_MAU))
    for c in kh["cau"]:
        c.pop("sua_cau", None)
    for k in ("tra_loi", "giu_nguyen_da_hoi_lai", "sua_tu"):
        kh.pop(k, None)
    return kh


def viet_kh(da, kh):
    f = da / "ke-hoach" / (kh["ten"] + ".json")
    f.write_text(json.dumps(kh, ensure_ascii=False, indent=2), encoding="utf-8")
    return f


def can_soat():
    can_ffmpeg()
    thieu_thu_vien("numpy", "PIL", "cv2", "faster_whisper")
    if not model_co("medium"):
        raise Bo("model giọng nói medium (chạy cai-dat.py --chi-tai-model medium)")


def doc_soat(da, ten=None):
    return json.loads((da / "ke-hoach" / ((ten or TEN_KH) + ".soat-chu.json")).read_text(encoding="utf-8"))


def p1():
    can_soat()
    da = du_an_moi("p1")
    f = viet_kh(da, kh_goc())
    t0 = time.time()
    rc, o = chay("soat-chu.py", f, "--du-an", da, han=3000)
    _C["giay_lan1"] = time.time() - t0
    assert rc == 0, "caption-proofread lỗi (mã %s): %s" % (rc, o[-600:])
    j = doc_soat(da)
    for k in ("cau_hash", "de_nghi_sua_tu", "de_nghi_sua_cau", "phai_doi_cau", "khac_do_dai", "lech_loi", "can_hoi_nguoi_dung", "do_tin_thap", "tung_cau"):
        assert k in j, "tệp soát thiếu khoá %s" % k
    assert j["cau_hash"] == chung.cau_hash(json.loads(f.read_text(encoding="utf-8"))), "cau_hash không khớp kế hoạch"
    tung = [x for x in j["tung_cau"] if "cau" in x]
    assert len(tung) == 7 and all(x["medium"].strip() for x in tung), "phải có lời nghe lại của cả 7 câu"
    assert "lan_2" in j["tung_cau"][-1] and j["tung_cau"][-1]["lan_2"].strip(), "thiếu lần nghe thứ hai trên giọng đã cắt ghép"
    tot = [x["giong"] for x in tung if x["cau"] in (1, 3, 4, 5)]
    assert all(g >= 0.9 for g in tot), "câu đọc rõ mà độ giống chữ in và lời nghe lại thấp: %s" % tot
    assert not j["phai_doi_cau"], "không câu nào lệch nhiều: %s" % j["phai_doi_cau"]
    # chữ model nhỏ nghe sai thật ("mát" thành "mắt" ở câu 2) phải bị bắt
    l2 = [l for l in j["lech_loi"] if l["cau"] == 2]
    assert l2 and "mắt" in l2[0]["in"].lower() and "mát" in l2[0]["nghe"].lower(), "câu 2 (in \"mắt\", lời nói \"mát\") phải bị bắt lệch: %s" % j["lech_loi"]
    sc = j["de_nghi_sua_cau"].get("2")
    assert sc and any("mát" in v.lower() for v in sc.values()), "phải đề nghị sua_cau cho câu 2: %s" % j["de_nghi_sua_cau"]
    assert "DE_NGHI_SUA_CAU" in o and "LECH_LOI" in o and "BƯỚC TIẾP" in o
    assert "TOÀN BỘ CHỮ SẼ IN LÊN VIDEO" in o and "  câu 1:" in o and "  câu 7:" in o and "GIỚI HẠN" in o and "vạch" in o, "thiếu khối TOÀN BỘ CHỮ SẼ IN và câu nói giới hạn: " + o[-900:]
    assert [m["muc"] for m in j["chu_se_in"] if m["muc"].startswith("câu")][:1] == ["câu 1"] and len(j["chu_se_in"]) >= 7 and all(m["cum"] for m in j["chu_se_in"]), "tệp soát phải lưu khối chữ sẽ in: %s" % j.get("chu_se_in")
    _C["da"], _C["kh"], _C["j1"] = da, kh_goc(), j


def p2():
    can_soat()
    if "j1" not in _C:
        p1()
    da, kh, j1 = _C["da"], _C["kh"], _C["j1"]
    sc = j1["de_nghi_sua_cau"]["2"]
    kh2 = json.loads(json.dumps(kh))
    kh2["cau"][1]["sua_cau"] = {k: v for k, v in sc.items()}          # chép nguyên đề nghị của caption-proofread vào câu 2
    f = viet_kh(da, kh2)
    t0 = time.time()
    rc, o = chay("soat-chu.py", f, "--du-an", da, han=1200)
    lan2 = time.time() - t0
    assert rc == 0, o[-500:]
    j2 = doc_soat(da)
    assert j2["cau_hash"] != j1["cau_hash"], "đổi sua_cau thì cau_hash phải đổi"
    assert not [l for l in j2["lech_loi"] if l["cau"] == 2], "đã chép sua_cau mà câu 2 vẫn bị báo lệch: %s" % j2["lech_loi"]
    t2 = [x for x in j2["tung_cau"] if x.get("cau") == 2][0]
    assert t2["giong"] >= 0.95 and "mát" in t2["in"].lower(), "câu 2 sau khi sửa: %s" % t2
    assert lan2 < max(30.0, _C["giay_lan1"] * 0.4), "lần hai phải nhanh nhờ bộ nhớ đệm: lần 1 %.0f giây, lần 2 %.0f giây" % (_C["giay_lan1"], lan2)
    assert (da / "tam" / (kh["ten"] + "-soat-chu") / "medium-cache.json").exists(), "thiếu bộ nhớ đệm nghe lại"


def p3():
    """Lệnh dựng thật (dung_tuong_thuat.py kèm trong skill) từ chối khi còn chữ lệch lời chưa xử lý."""
    can_soat()
    if "j1" not in _C:
        p1()
    da = TAM / "p3"
    shutil.copytree(MAU, da)
    kh = _C["kh"]
    f = viet_kh(da, kh)
    tep = da / "ke-hoach" / (kh["ten"] + ".soat-chu.json")
    tep.write_text(json.dumps(_C["j1"], ensure_ascii=False), encoding="utf-8")
    rc, o = chay("dung_tuong_thuat.py", f, "--du-an", da, han=900)
    # tệp soát thật còn chỗ chữ lệch lời (câu 2); nếu lần nghe thứ hai còn đưa thêm từ vào danh sách hỏi người dùng thì lệnh dựng báo mục đó trước
    assert rc != 0 and ("CHỖ CHỮ IN KHÁC LỜI NGHE LẠI" in o or "caption-proofread cần người dùng trả lời" in o), "tệp soát còn việc chưa xử lý mà lệnh dựng vẫn chạy (mã %s): %s" % (rc, o[-500:])
    # bỏ danh sách hỏi người dùng để thử riêng luật chữ lệch lời
    tep.write_text(json.dumps(dict(_C["j1"], can_hoi_nguoi_dung=[]), ensure_ascii=False), encoding="utf-8")
    rc, o = chay("dung_tuong_thuat.py", f, "--du-an", da, han=900)
    assert rc != 0 and "CÒN" in o and "CHỖ CHỮ IN KHÁC LỜI NGHE LẠI" in o, "còn chữ lệch lời mà lệnh dựng vẫn chạy (mã %s): %s" % (rc, o[-500:])
    assert not list((da / "xuat").glob("*.mp4")), "bị từ chối mà vẫn ghi video"
    (da / "ke-hoach" / (kh["ten"] + ".soat-chu.json")).unlink()
    rc, o = chay("dung_tuong_thuat.py", f, "--du-an", da, han=900)
    assert rc != 0 and "CHƯA SOÁT CHỮ" in o, "chưa soát chữ mà lệnh dựng vẫn chạy: " + o[-300:]


def doi_tu(da, clip, so_cau, vt, moi):
    f = da / "phan-tich" / (clip + ".loi.json")
    j = json.loads(f.read_text(encoding="utf-8"))
    c = j["cau"][so_cau - 1]
    c["tu_chi_tiet"][vt - 1]["w"] = moi
    c["chu"] = " ".join(t["w"] for t in c["tu_chi_tiet"])
    f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")


def p4():
    """Mã số, số liệu và âm tiết lạ phải vào can_hoi_nguoi_dung để hỏi người dùng.
    Giọng mẫu không đọc mã số, nên: lời bóc trong loi.json được sửa tay thành chữ có mã số, và bộ nhớ đệm nghe lại được điền sẵn đúng chữ đó
    (mô phỏng model medium nghe ra mã số). Hai câu này caption-proofread không chạy model lớn lần 1; lần nghe thứ hai trên giọng cắt ghép vẫn chạy thật."""
    can_soat()
    da = du_an_moi("p4")
    doi_tu(da, CLIP_A, 4, 8, "P845")             # "Ba tuần nay mình đi bộ mỗi P845"
    doi_tu(da, CLIP_A, 3, 9, "nhẹz")             # âm tiết không hợp lệ
    kh = {"loai": "tuong-thuat", "ten": "thu-hoi", "cau": [{"id": CLIP_A + "#3", "nhan_manh": ["nhịp"]}, {"id": CLIP_A + "#4", "nhan_manh": ["tuần"]}]}
    f = viet_kh(da, kh)
    sp = importlib.util.spec_from_file_location("soat_chu_kiem", SC / "soat-chu.py")
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    lj = json.loads((da / "phan-tich" / (CLIP_A + ".loi.json")).read_text(encoding="utf-8"))
    cache = {}
    for so_cau, chu in ((3, "Mình đi đều chân và giữ nhịp thở thật nhẹz"), (4, "Ba tuần nay mình đi bộ mỗi P845")):
        c = lj["cau"][so_cau - 1]
        bd, kt, _ = mod.khoang({"id": c["id"]}, c["tu_chi_tiet"])
        cache["%s|%.2f|%.2f" % (c["id"], bd, kt)] = chu
    tam = da / "tam" / "thu-hoi-soat-chu"
    tam.mkdir(parents=True)
    (tam / "medium-cache.json").write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    rc, o = chay("soat-chu.py", f, "--du-an", da, han=1800)
    assert rc == 0, o[-500:]
    j = doc_soat(da, "thu-hoi")
    ma = [h for h in j["can_hoi_nguoi_dung"] if "mã số" in h["ly_do"]]
    assert ma and ma[0]["cau"] == 2 and any(ch.isdigit() for ch in ma[0]["tu"]), "mã số P845 phải vào danh sách hỏi người dùng: %s" % j["can_hoi_nguoi_dung"]
    at = [h for h in j["can_hoi_nguoi_dung"] if h["tu"] == "nhẹz"]
    assert at and "âm tiết" in at[0]["ly_do"] and at[0]["cau"] == 1, "âm tiết lạ phải vào danh sách hỏi: %s" % j["can_hoi_nguoi_dung"]
    assert not j["phai_doi_cau"] and "CAN_HOI_NGUOI_DUNG" in o


def p5():
    """Video thẻ chữ: bắt chữ sai âm tiết tiếng Việt, không cần model giọng nói."""
    da = du_an_moi("p5")
    kh = {"loai": "the-chu", "ten": "the-thu", "the": [{"chu": "Đi bộ mỗi ngày"}, {"chu": "Hôm nay ngàyx mới"}, {"chu": "Giữ nhịp thở thật nhẹ"}]}
    f = viet_kh(da, kh)
    rc, o = chay("soat-chu.py", f, "--du-an", da, han=300)
    assert rc == 0, o[-400:]
    j = doc_soat(da, "the-thu")
    ts = [h["tu"] for h in j["can_hoi_nguoi_dung"]]
    assert ts == ["ngàyx"], "thẻ 2 có âm tiết sai phải bị bắt đúng một từ, thẻ đúng không bị báo: %s" % j["can_hoi_nguoi_dung"]
    assert j["can_hoi_nguoi_dung"][0]["cau"] == 2 and "thẻ 2" in j["can_hoi_nguoi_dung"][0]["ly_do"]
    kh["the"][1]["chu"] = "Hôm nay ngày mới"
    f = viet_kh(da, kh)
    rc, o = chay("soat-chu.py", f, "--du-an", da, han=300)
    assert rc == 0 and doc_soat(da, "the-thu")["can_hoi_nguoi_dung"] == [], "chữ đã sửa vẫn bị báo: " + o[-300:]
    # kho âm tiết đi kèm skill và đọc được
    kho = (SKILL / "du-lieu" / "am-tiet-vi.txt").read_text(encoding="utf-8").split()
    assert len(kho) > 1000 and "ngày" in kho and "tuần" in kho, "kho âm tiết thiếu hoặc quá ít (%d)" % len(kho)


def p6():
    """Bản dung_tuong_thuat.py kèm trong gói cũng theo công tắc luật nội dung: mặc định đoạn giơ tay KHÔNG bị bắt, bật bằng luat-noi-dung.json thì bị bắt."""
    can_ffmpeg()
    thieu_thu_vien("numpy", "PIL", "cv2")
    da = du_an_moi("p6")
    f = da / "phan-tich" / (CLIP_A + ".json")
    j = json.loads(f.read_text(encoding="utf-8"))
    d0 = j["doan"][0]
    j["doan"][0:1] = [dict(d0, den=2.0, cu_chi_tay=True), dict(d0, tu=2.0)]
    f.write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    kf = viet_kh(da, KH_MAU)
    rc, o = chay("dung_tuong_thuat.py", kf, "--du-an", da, "--chi-kiem", han=900)
    assert rc == 0 and "giơ/vẫy tay" not in o and "Kế hoạch ĐÚNG" in o, "mặc định (luật giơ tay tắt) mà đoạn giơ tay vẫn bị bắt (mã %s): %s" % (rc, o[-500:])
    (da / "luat-noi-dung.json").write_text(json.dumps({"gio_tay": True}), encoding="utf-8")
    rc, o = chay("dung_tuong_thuat.py", kf, "--du-an", da, "--chi-kiem", han=900)
    assert rc == 2 and "có giơ/vẫy tay (phan-tich ghi cu_chi_tay) mà chưa có canh_phu che" in o, "bật gio_tay mà đoạn giơ tay không bị bắt (mã %s): %s" % (rc, o[-500:])


def p8_khoi():
    """Khối TOÀN BỘ CHỮ SẼ IN: mỗi cụm theo thứ tự, ĐÃ áp tra_loi (cùng hàm với lệnh dựng). Người dùng trả lời "Hôm nay" cho hai từ "hôm" và "nay" thì khối in "Hôm nay"
    (một lần, viết hoa) và caption-proofread không báo lệch lời vì chữ do chính người dùng chọn."""
    can_soat()
    if "j1" not in _C:
        p1()
    da, kh = _C["da"], _C["kh"]
    j0 = _C["j1"]
    cum_cau1 = [m for m in j0["chu_se_in"] if m["muc"] == "câu 1"][0]["cum"]
    assert any("hôm nay" in c for c in cum_cau1) and not any("Hôm nay" in c for c in cum_cau1), "chưa có tra_loi thì in chữ gốc: %s" % cum_cau1
    kh2 = json.loads(json.dumps(kh))
    kh2["tra_loi"] = {"hôm": "Hôm nay", "nay": "Hôm nay"}
    f = viet_kh(da, kh2)
    rc, o = chay("soat-chu.py", f, "--du-an", da, han=1500)
    assert rc == 0, o[-500:]
    j = doc_soat(da)
    cum2 = [m for m in j["chu_se_in"] if m["muc"] == "câu 1"][0]["cum"]
    chu = " | ".join(cum2)
    assert "Hôm nay" in chu and "Hôm nay nay" not in chu and "hôm nay" not in chu, "khối chữ sẽ in phải ĐÃ áp tra_loi (một 'Hôm nay'): %s" % cum2
    assert "  1) " in o and "Hôm nay" in o, "khối in ra phải đánh số từng cụm: " + o[-700:]
    lech_hom_nay = [l for l in j["lech_loi"] if l["cau"] == 1 and re.search(r"hôm|nay", (l["in"] + " " + l["nghe"]).lower())]       # chỗ khác của câu có thể do model nghe khác nhau giữa các máy
    assert not lech_hom_nay, "chữ do người dùng chọn ('Hôm nay') không bị bắt lệch lời: %s" % lech_hom_nay


_MA_BUYER = r"""
import sys, json, importlib.util
sys.path.insert(0, %(sc)r)
import chung
sp = importlib.util.spec_from_file_location("soat_chu_kiem", %(f)r)
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)
tu = ['Xin', 'chào,', 'hôm', 'nay', 'tôi', 'giới', 'thiệu', 'máy', 'pha', 'Cà', 'Phê', 'Mã', 'Cà', 'P215.', 'Máy', 'nặng', '3', ',5', 'kỷ,', 'giá', '4', ',900', '.000', 'đồng.']
ws = [{"w": x, "tu": i * 0.3, "den": i * 0.3 + 0.2, "p": 0.9} for i, x in enumerate(tu)]
ind, gop = m.tach_tu_hien({"tu_tu": 1}, ws, {}, {})
tok = [(vt, t) for vt, ts in ind for t in ts]
lon = "Xin chào, hôm nay tôi giới thiệu máy pha cà phê mã KP215. Máy nặng 3,5kg, giá 4.900.000 đồng"
r, lech, dn = m.so_chu_in_voi_loi(tok, lon, frozenset())
print("KQ " + json.dumps({"ty_le": r, "gop": {str(k): v for k, v in gop.items()}, "dn": {str(k): v for k, v in dn.items()}, "in": " ".join(t for _, t in tok)}, ensure_ascii=False))
"""


def p9_ca_nguoi_mua():
    """B1: câu thật của người dùng. small tách số ("3" ",5" "kỷ", "4" ",900" ".000") và medium ra "3,5kg", "4.900.000": sau khi gộp số tách rời, độ giống phải >= 70%
    (không còn bị xếp BẮT BUỘC đổi câu), đề nghị sua_cau gộp "KP"+"215" thành "KP215" và bỏ từ bị gộp. Không cần model giọng nói."""
    f = SC / "soat-chu.py"
    r = subprocess.run([sys.executable, "-B", "-c", _MA_BUYER % {"sc": str(SC), "f": str(f)}], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, env=moi_truong())
    dong = [x for x in (r.stdout or "").splitlines() if x.startswith("KQ ")]
    assert dong, "không chạy được: " + ((r.stdout or "") + (r.stderr or ""))[-500:]
    kq = json.loads(dong[-1][3:])
    assert kq["ty_le"] >= 0.7, "câu có số bị tách phải đạt độ giống >= 70%% sau khi gộp số, đang là %.2f (in: %s)" % (kq["ty_le"], kq["in"])
    assert "3,5" in kq["in"].split() and "4,900.000" in kq["in"].split() and "3 ,5" not in kq["in"], "số tách rời phải được gộp: " + kq["in"]
    assert kq["gop"] == {"18": 17, "22": 21, "23": 21}, "từ bị gộp: %s" % kq["gop"]
    assert kq["dn"].get("13") == "KP215" and kq["dn"].get("14") == "", "mã KP215 phải đề nghị liền một từ ở vị trí 13, bỏ vị trí 14: %s" % kq["dn"]
    assert kq["dn"].get("19") == "kg", "đề nghị sửa 'kỷ' thành 'kg': %s" % kq["dn"]


def p10_phai_doi_co_loi_ra():
    """B1(b): câu lệch nhiều (medium nghe khác hẳn) vẫn bị xếp phai_doi_cau nhưng caption-proofread in sẵn DE_NGHI_SUA_CAU của câu đó, danh sách mã/số để hỏi người dùng và hai lối ra;
    lệnh dựng nói rõ hai lối ra (không chỉ 'đổi câu'). Lời nghe lại của câu 1 được đặt sẵn vào bộ nhớ đệm (không nghe lại bằng model)."""
    can_soat()
    if "j1" not in _C:
        p1()
    da, kh = _C["da"], _C["kh"]
    fc = da / "tam" / (kh["ten"] + "-soat-chu") / "medium-cache.json"
    goc = fc.read_text(encoding="utf-8")
    cache = json.loads(goc)
    khoa = [k for k in cache if k.startswith(kh["cau"][0]["id"] + "|")][0]
    cache[khoa] = "Một hai ba bốn năm sáu bảy tám chín mười mã KP215 nặng 3,5kg"
    fc.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    try:
        f = viet_kh(da, kh)
        rc, o = chay("soat-chu.py", f, "--du-an", da, han=1500)
        assert rc == 0, o[-500:]
        j = doc_soat(da)
        d1 = [x for x in j["phai_doi_cau"] if x["cau"] == 1]
        assert d1 and d1[0]["de_nghi_sua_cau"] and "KP215" in d1[0]["ma_so"] and "HAI lối ra" in d1[0]["ly_do"], "phai_doi_cau phải kèm đề nghị sửa, mã số và hai lối ra: %s" % j["phai_doi_cau"]
        assert "DE_NGHI_SUA_CAU của câu 1" in o and "mã/số/tên trong câu theo bản nghe lại" in o and "KP215" in o, "phải in sẵn đề nghị và mã số của câu lệch nhiều: " + o[-900:]
        assert any(h["cau"] == 1 and h["tu"].lower().startswith("kp") for h in j["can_hoi_nguoi_dung"]), "mã của câu lệch nhiều vẫn phải vào danh sách hỏi người dùng: %s" % j["can_hoi_nguoi_dung"]
        # lệnh dựng từ chối và nói rõ hai lối ra
        rc, o = chay("dung_tuong_thuat.py", f, "--du-an", da, han=600)
        assert rc != 0 and "HAI lối ra" in o and "DE_NGHI_SUA_CAU" in o and "đổi sang câu khác" in o, "lệnh dựng phải nói hai lối ra: " + o[-700:]
    finally:
        fc.write_text(goc, encoding="utf-8")


def p12_luat_skill():
    kiem_cau_trong_skill("còn chưa xác nhận", "chữ đúng 100%")


def p7():
    for s in sorted(SC.glob("*.py")):
        if s.name in ("chung.py", "cai-dat.py", "dung_tuong_thuat.py"):
            continue
        rc, out = chay(s, "--help", bo_env_bytecode=True, han=120)
        assert rc == 0 and "usage" in out.lower(), "%s --help lỗi: %s" % (s.name, out[-200:])
    khong_pycache()


def main():
    args, loc = khoi_dong("Bộ kiểm caption-proofread")
    try:
        chay_tung([
            ("P1", "Nghe lại từng câu bằng model medium, so với chữ in, bắt chữ nghe sai thật (mát/mắt), đề nghị sua_cau, lần nghe thứ hai trên giọng cắt ghép", p1),
            ("P2", "Chép đề nghị sua_cau thì hết lệch; chạy lại nhanh nhờ bộ nhớ đệm; đổi kế hoạch thì cau_hash đổi", p2),
            ("P3", "Lệnh dựng thật từ chối khi còn chữ lệch lời hoặc chưa soát chữ", p3),
            ("P4", "Mã số, số liệu, âm tiết lạ được đưa vào danh sách hỏi người dùng", p4),
            ("P5", "Video thẻ chữ: bắt chữ sai âm tiết, thẻ đúng không bị báo, kho âm tiết đi kèm skill", p5),
            ("P6", "Công tắc luật nội dung trong dung_tuong_thuat.py kèm skill: mặc định không bắt đoạn giơ tay, bật bằng luat-noi-dung.json thì bắt", p6),
            ("P7", "Khối TOÀN BỘ CHỮ SẼ IN lập từng cụm theo thứ tự, đã áp tra_loi, in cùng câu nói giới hạn", p8_khoi),
            ("P8", "cai-dat.py --chi-kiem liệt kê model dò người và model dò tư thế (skill có bản sao dung.py)", lambda: kiem_cai_dat_model(True)),
            ("P9", "Ca thật của người dùng: số bị tách (3 ,5 / 4 ,900 .000) được gộp nên câu không còn bị BẮT BUỘC đổi; đề nghị gộp KP215", p9_ca_nguoi_mua),
            ("P10", "Câu lệch nhiều vẫn có đề nghị sua_cau, mã số để hỏi và hai lối ra (không chỉ 'đổi câu')", p10_phai_doi_co_loi_ra),
            ("P11", "SKILL.md có luật báo cuối lượt nhắc mục còn chưa xác nhận", p12_luat_skill),
            ("P12", "Mọi script chạy không để __pycache__ trong thư mục skill", p7),
        ], loc)
    finally:
        don(args)
    return ket_thuc(args)


if __name__ == "__main__":
    sys.exit(main())
