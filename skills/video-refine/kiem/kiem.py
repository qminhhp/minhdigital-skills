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

# ===== BỘ KIỂM RIÊNG CỦA video-refine =====
MAU = VD / "du-an-mau"
KH_MAU = json.loads((MAU / "ke-hoach" / "di-bo-moi-ngay-mau.json").read_text(encoding="utf-8"))
TEN = KH_MAU["ten"]
_C = {}


def du_an_moi(ten):
    d = TAM / ten
    shutil.copytree(MAU, d)
    return d


def soat_chua_dat(da, ten=TEN, loai="tuong-thuat", dat=False):
    """Dự án đang ở trạng thái 'vừa soát xong, CHƯA ĐẠT': dung.json, soat.json và ket-qua-soat.json điền sẵn (bản điền sẵn, không phải video thật đã soát)."""
    (da / "xuat").mkdir(exist_ok=True)
    dj = {"loai": loai, "ten": ten, "thoi_luong": 18.2, "ke_hoach": "ke-hoach/%s.json" % ten, "cau": [], "phu_de": []}
    (da / "xuat" / (ten + ".dung.json")).write_text(json.dumps(dj, ensure_ascii=False), encoding="utf-8")
    ra = da / "soat" / ten
    ra.mkdir(parents=True, exist_ok=True)
    tc = {"C3": {"diem": 2, "ghi_chu": "", "loi": [{"giay": 4.0, "mo_ta": "phụ đề che nửa mặt người nói (điền sẵn)"}]},
          "N4": {"diem": 6, "ghi_chu": "", "loi": [{"giay": 9.0, "mo_ta": "hai cảnh liền nhau cùng góc máy (điền sẵn)"}]},
          "K5": {"diem": 9, "ghi_chu": "", "loi": []}}
    (ra / "soat.json").write_text(json.dumps({"video": "xuat/%s.mp4" % ten, "loai": loai, "so_anh_luoi_da_xem": 2, "tieu_chi": tc,
                                              "loai_thang": [{"ma": "L5", "giay": 4.0, "mo_ta": "chữ đè mặt (điền sẵn)"}], "viec_phai_sua": ["đổi cảnh câu 3"]}, ensure_ascii=False), encoding="utf-8")
    kq = {"video": "xuat/%s.mp4" % ten, "loai": loai, "diem_cuoi": 8.4 if dat else 4.0, "dat": dat,
          "loai_thang": [] if dat else [{"ma": "L5", "giay": 4.0, "mo_ta": "chữ đè mặt (điền sẵn)"}], "loi_nang_nhat": [],
          "tieu_chi_duoi_8": [] if dat else ["C3", "N4"], "viec_phai_sua": []}
    (ra / "ket-qua-soat.json").write_text(json.dumps(kq, ensure_ascii=False), encoding="utf-8")


def vong(da, *a, han=300, env=None):
    return chay("vong.py", *a, "--du-an", da, han=han, env=env)


def sua_kh(da, ham, ten=TEN):
    f = da / "ke-hoach" / (ten + ".json")
    kh = json.loads(f.read_text(encoding="utf-8"))
    ham(kh)
    f.write_text(json.dumps(kh, ensure_ascii=False, indent=2), encoding="utf-8")
    return kh


def p1():
    """Mở vòng: sao lưu kế hoạch, liệt kê việc theo thứ tự ưu tiên kèm cách sửa, ghi nhật ký."""
    da = du_an_moi("p1")
    soat_chua_dat(da)
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0, o[-500:]
    assert "VÒNG 1/3" in o and "Điểm hiện tại: 4.00" in o, o[-400:]
    i_l5, i_c3, i_n4 = o.index("[LOẠI THẲNG L5]"), o.index("[C3]"), o.index("[N4]")
    assert i_l5 < i_c3 < i_n4, "thứ tự phải: lỗi loại thẳng, rồi tiêu chí dưới 8 từ nặng tới nhẹ"
    assert "Chữ đè mặt" in o and "bỏ 'chu_cao'" in o and "Ít góc máy" in o, "thiếu cách sửa gợi ý: " + o[-800:]
    assert "giây 4.0: phụ đề che nửa mặt người nói" in o, "thiếu lỗi theo giây"
    assert "vong.py" in o and "dung" in o and "--da-sua" in o, "thiếu lệnh dựng lại in sẵn"
    vd = da / "tinh-chinh" / TEN / "vong-1"
    assert json.loads((vd / "ke-hoach.truoc.json").read_text(encoding="utf-8")) == KH_MAU, "kế hoạch sao lưu khác bản gốc"
    assert (vd / "ket-qua-soat.json").exists()
    nk = json.loads((da / "tinh-chinh" / TEN / "nhat-ky.json").read_text(encoding="utf-8"))
    assert len(nk["vong"]) == 1 and nk["vong"][0]["diem_truoc"] == 4.0 and nk["vong"][0]["da_sua"] is None and set(nk["vong"][0]["tieu_chi_sua"]) == {"C3", "N4", "L5"}, nk
    rc, o = vong(da, "nhat-ky", TEN)
    assert rc == 0 and "Vòng 1" in o and "điểm trước 4.0" in o and "(vòng đang mở, chưa dựng lại)" in o and "sửa: chưa ghi việc sửa" in o and "None" not in o, o
    # video đã đạt thì không cần sửa
    da2 = du_an_moi("p1-dat")
    soat_chua_dat(da2, dat=True)
    rc, o = vong(da2, "goi-y", TEN)
    assert rc == 0 and "đã ĐẠT" in o and not (da2 / "tinh-chinh" / TEN / "vong-1").exists(), "video đạt mà vẫn mở vòng: " + o[-300:]


def p2():
    """Các cổng chặn: không dựng lại khi chưa mở vòng, khi thiếu lời ghi, khi kế hoạch chưa đổi; hết 3 vòng thì dừng; thiếu bản chấm thì không mở vòng."""
    da = du_an_moi("p2")
    rc, o = vong(da, "goi-y", TEN)
    assert rc != 0, "chưa có dung.json mà vẫn chạy"
    soat_chua_dat(da)
    (da / "soat" / TEN / "ket-qua-soat.json").rename(da / "soat" / "tam-kq.json")
    rc, o = vong(da, "goi-y", TEN)
    assert rc != 0 and "Chưa có" in o and "video-quality-check" in o, "thiếu bản chấm mà vẫn mở vòng: " + o[-300:]
    (da / "soat" / "tam-kq.json").rename(da / "soat" / TEN / "ket-qua-soat.json")
    rc, o = vong(da, "dung", TEN, "--da-sua", "x")
    assert rc != 0 and "Chưa mở vòng mới" in o, "chưa mở vòng mà dựng được: " + o[-300:]
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0
    rc, o = vong(da, "dung", TEN)
    assert rc != 0 and "Thiếu --da-sua" in o, "thiếu lời ghi mà dựng được: " + o[-300:]
    rc, o = vong(da, "dung", TEN, "--da-sua", "chưa sửa gì")
    assert rc != 0 and "CHƯA thay đổi" in o, "kế hoạch chưa đổi mà vẫn dựng lại: " + o[-300:]
    assert not list((da / "xuat").glob("*.mp4")), "bị từ chối mà vẫn ghi video"
    # ba vòng rồi dừng (mỗi lần gọi goi-y mở thêm một vòng)
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0 and "VÒNG 2/3" in o
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0 and "VÒNG 3/3" in o
    rc, o = vong(da, "goi-y", TEN)
    assert rc != 0 and "Đã đủ 3 vòng" in o and "DỪNG" in o, "vòng thứ 4 phải bị chặn: " + o[-300:]
    nk = json.loads((da / "tinh-chinh" / TEN / "nhat-ky.json").read_text(encoding="utf-8"))
    assert len(nk["vong"]) == 3, "nhật ký phải giữ đủ 3 vòng, không bị xoá"
    # loại video mà gói không có skill dựng
    da3 = du_an_moi("p2-chu")
    soat_chua_dat(da3, loai="the-chu")
    rc, o = vong(da3, "goi-y", TEN)
    assert rc == 0
    sua_kh(da3, lambda kh: kh.update(tieu_de="Đã đổi tiêu đề"))
    rc, o = vong(da3, "dung", TEN, "--da-sua", "đổi tiêu đề")
    assert rc != 0 and "the-chu" in o and "narrated-video" in o, "loại the-chu phải bị từ chối rõ: " + o[-400:]
    # thiếu skill dựng cạnh skill này: báo rõ, không chạy mò (giả lập HOME rỗng và thư mục skill không có skill anh em)
    iso = TAM / "iso"
    shutil.copytree(SC, iso / "tinh-chinh" / "scripts")
    nha = TAM / "nha-rong"
    nha.mkdir()
    da4 = du_an_moi("p2-thieu")
    soat_chua_dat(da4)
    env = {"HOME": str(nha), "USERPROFILE": str(nha), "EDIT_AI_HOME": str(nha), "EDIT_AI_TRONG_VENV": "1"}
    rc, o = chay(iso / "tinh-chinh" / "scripts" / "vong.py", "goi-y", TEN, "--du-an", da4, env=env)
    assert rc == 0, o[-300:]
    sua_kh(da4, lambda kh: kh.update(tieu_de="Đã đổi tiêu đề"))
    rc, o = chay(iso / "tinh-chinh" / "scripts" / "vong.py", "dung", TEN, "--da-sua", "đổi tiêu đề", "--du-an", da4, env=env)
    assert rc != 0 and "Không thấy skill narrated-video cài cạnh" in o, "thiếu skill dựng phải báo rõ: " + o[-300:]


def p3():
    """Một vòng thật: sửa kế hoạch (bỏ một câu), dựng lại bằng narrated-video, đo lại bằng video-quality-check, cất bản chấm cũ, ghi nhật ký."""
    can_ffmpeg()
    thieu_thu_vien("numpy", "PIL", "cv2", "faster_whisper")
    if not model_co("small"):
        raise Bo("model giọng nói small (chạy cai-dat.py --chi-tai-model small)")
    for s in ("narrated-video", "video-quality-check"):
        if not (SKILL.parent / s / "scripts").is_dir() and not (Path.home() / ".claude" / "skills" / s / "scripts").is_dir():
            raise Bo("skill %s cài cạnh skill này" % s)
    da = du_an_moi("p3")
    soat_chua_dat(da)
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0, o[-300:]
    kh = sua_kh(da, lambda kh: kh["cau"].pop(3))                          # bỏ câu "Ba tuần nay mình đi bộ mỗi ngày"
    # tệp soát chữ viết tay cho kế hoạch đã sửa (mô phỏng đầu ra của skill caption-proofread; lệnh dựng đòi có)
    sj = {"ten": TEN, "loai": "tuong-thuat", "cau_hash": chung.cau_hash(kh), "de_nghi_sua_tu": {}, "de_nghi_sua_cau": {}, "phai_doi_cau": [], "khac_do_dai": [],
          "lech_loi": [{"loai": "khac", "in": "cảm", "nghe": "Tạm", "vi_tri": 1, "o_cuoi_cau": True, "cau": 5}, {"loai": "khac", "in": "nhẫn", "nghe": "dẫn", "vi_tri": 9, "o_cuoi_cau": False, "cau": 6}],
          "can_hoi_nguoi_dung": [], "do_tin_thap": []}
    (da / "ke-hoach" / (TEN + ".soat-chu.json")).write_text(json.dumps(sj, ensure_ascii=False), encoding="utf-8")
    t0 = time.time()
    rc, o = vong(da, "dung", TEN, "--da-sua", "bỏ câu 4 cho gọn", han=2400)
    assert rc == 0 and "Đã dựng lại vòng 1 và đo lại" in o, "dựng lại lỗi (mã %s): %s" % (rc, o[-800:])
    mp4 = da / "xuat" / (TEN + ".mp4")
    assert mp4.exists() and mp4.stat().st_mtime >= t0 - 1, "không có video mới"
    dj = json.loads((da / "xuat" / (TEN + ".dung.json")).read_text(encoding="utf-8"))
    assert len(dj["cau"]) == 6 and all(c["id"] != "2026-03-14_133012#4" for c in dj["cau"]), "video mới phải thiếu câu đã bỏ"
    ts = thong_so(mp4)
    assert abs(ts["dai"] - dj["thoi_luong"]) < 0.15 and 12 <= ts["dai"] < 18.0, "video mới dài %.1f giây, phải ngắn hơn bản 18,2 giây" % ts["dai"]
    ra = da / "soat" / TEN
    assert (ra / "do.json").exists() and (ra / "soat-mau.json").exists(), "chưa đo lại bằng video-quality-check"
    assert not (ra / "soat.json").exists(), "bản chấm cũ chưa được cất đi"
    assert (da / "tinh-chinh" / TEN / "vong-1" / "soat.truoc.json").exists(), "thiếu soat.truoc.json"
    nk = json.loads((da / "tinh-chinh" / TEN / "nhat-ky.json").read_text(encoding="utf-8"))
    assert nk["vong"][0]["da_sua"] == "bỏ câu 4 cho gọn" and nk["vong"][0].get("thoi_gian_dung_lai"), nk
    assert "kiem-soat.py" in o and "BƯỚC TIẾP" in o
    rc, o = vong(da, "nhat-ky", TEN)
    assert "bỏ câu 4 cho gọn" in o


def p4():
    """Công tắc luật nội dung, hai chiều: bản chấm có mã của luật tuỳ chọn (L3, do luật chan_dat BẬT khi soát) được liệt kê là lỗi loại thẳng cần sửa;
    bản chấm mặc định (luật tắt, chỉ có L5) thì không có dòng L3."""
    da = du_an_moi("p4-bat")
    soat_chua_dat(da)
    ra = da / "soat" / TEN
    kq = json.loads((ra / "ket-qua-soat.json").read_text(encoding="utf-8"))
    kq["loai_thang"].append({"ma": "L3", "giay": 7.0, "mo_ta": "cảnh chân đất (điền sẵn, luật chan_dat bật)"})
    (ra / "ket-qua-soat.json").write_text(json.dumps(kq, ensure_ascii=False), encoding="utf-8")
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0 and "[LOẠI THẲNG L3] giây 7.0" in o and "[LOẠI THẲNG L5]" in o, "bản chấm có L3 (luật bật) phải liệt kê L3 và L5: " + o[-500:]
    da2 = du_an_moi("p4-tat")
    soat_chua_dat(da2)
    rc, o = vong(da2, "goi-y", TEN)
    assert rc == 0 and "[LOẠI THẲNG L5]" in o and "[LOẠI THẲNG L3]" not in o, "bản chấm mặc định không có L3: " + o[-500:]


def _nk(da):
    return json.loads((da / "tinh-chinh" / TEN / "nhat-ky.json").read_text(encoding="utf-8"))


def _gia_dung_lai(da, mo_ta="sửa giả lập (bộ kiểm)"):
    """Mô phỏng `vong.py dung` đã xong (không dựng thật): ghi da_sua và thời điểm dựng lại vào nhật ký."""
    f = da / "tinh-chinh" / TEN / "nhat-ky.json"
    nk = json.loads(f.read_text(encoding="utf-8"))
    nk["vong"][-1]["da_sua"] = mo_ta
    nk["vong"][-1]["thoi_gian_dung_lai"] = time.strftime("%Y-%m-%d %H:%M:%S")
    f.write_text(json.dumps(nk, ensure_ascii=False), encoding="utf-8")


def _cham_lai(da, diem):
    """Mô phỏng người dùng đã chạy kiem-soat.py: ghi ket-qua-soat.json MỚI với điểm cho trước."""
    f = da / "soat" / TEN / "ket-qua-soat.json"
    kq = json.loads(f.read_text(encoding="utf-8"))
    kq["diem_cuoi"] = diem
    kq["dat"] = diem >= 8
    f.write_text(json.dumps(kq, ensure_ascii=False), encoding="utf-8")


def p5():
    """Nhật ký ghi và in điểm SAU mỗi vòng (không còn 'chưa soát lại' khi đã soát lại) và điều kiện dừng 'điểm không tăng sau hai vòng liên tiếp' có trong mã.
    Dùng bản chấm điền sẵn (không dựng thật): điểm do bộ kiểm đặt."""
    da = du_an_moi("p6")
    soat_chua_dat(da)
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0, o[-300:]
    time.sleep(1.3)
    _gia_dung_lai(da)
    time.sleep(1.3)
    rc, o = vong(da, "nhat-ky", TEN)
    assert rc == 0 and "chưa soát lại" in o and "điểm sau 4.00" not in o, "mới dựng lại, chưa soát lại mà vẫn in điểm sau: " + o[-300:]
    rc, o = vong(da, "goi-y", TEN)
    assert rc != 0 and "CHƯA soát lại" in o, "chưa soát lại vòng trước mà vẫn mở vòng mới: " + o[-300:]
    _cham_lai(da, 6.5)
    rc, o = vong(da, "nhat-ky", TEN)
    assert rc == 0 and "điểm sau 6.50" in o and "chưa soát lại" not in o and "chưa đạt" in o, "đã soát lại phải in điểm sau 6.50: " + o[-300:]
    nk = _nk(da)
    assert nk["vong"][0]["diem_sau"] == 6.5 and nk["vong"][0]["dat_sau"] is False and nk["vong"][0]["thoi_gian_cham_lai"], "nhật ký phải LƯU điểm sau: %s" % nk
    # vòng 2: điểm tăng ở vòng 1 (4,0 -> 6,5), vòng 2 không tăng: vẫn được mở vòng 3 (mới một vòng không tăng)
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0 and "VÒNG 2/3" in o and "Điểm hiện tại: 6.50" in o, o[-400:]
    time.sleep(1.3)
    _gia_dung_lai(da)
    time.sleep(1.3)
    _cham_lai(da, 6.0)
    rc, o = vong(da, "goi-y", TEN)
    assert rc == 0 and "VÒNG 3/3" in o, "mới một vòng không tăng thì chưa dừng: " + o[-400:]
    # nhánh dừng: hai vòng liền không tăng
    da2 = du_an_moi("p6b")
    soat_chua_dat(da2)
    rc, o = vong(da2, "goi-y", TEN)
    assert rc == 0
    for diem, mong in ((4.0, "VÒNG 2/3"),):
        time.sleep(1.3)
        _gia_dung_lai(da2)
        time.sleep(1.3)
        _cham_lai(da2, diem)
        rc, o = vong(da2, "goi-y", TEN)
        assert rc == 0 and mong in o, o[-300:]
    time.sleep(1.3)
    _gia_dung_lai(da2)
    time.sleep(1.3)
    _cham_lai(da2, 3.5)
    rc, o = vong(da2, "goi-y", TEN)
    assert rc != 0 and "không tăng sau hai vòng liên tiếp" in o and "DỪNG" in o and "vòng 1: 4.00 -> 4.00" in o and "vòng 2: 4.00 -> 3.50" in o, "hai vòng liền không tăng phải DỪNG: " + o[-500:]
    assert len(_nk(da2)["vong"]) == 2, "bị dừng thì không được mở thêm vòng"
    rc, o = vong(da2, "goi-y", TEN, "--da-hoi-nguoi-dung")
    assert rc == 0 and "VÒNG 3/3" in o, "người dùng đã đồng ý sửa tiếp thì phải mở được: " + o[-300:]


def p6():
    for s in sorted(SC.glob("*.py")):
        if s.name in ("chung.py", "cai-dat.py"):
            continue
        rc, out = chay(s, "--help", bo_env_bytecode=True, han=120)
        assert rc == 0 and "usage" in out.lower(), "%s --help lỗi: %s" % (s.name, out[-200:])
    khong_pycache()


def main():
    args, loc = khoi_dong("Bộ kiểm video-refine")
    try:
        chay_tung([
            ("P1", "Mở vòng: sao lưu kế hoạch, liệt kê việc theo thứ tự ưu tiên kèm cách sửa và lỗi theo giây, ghi nhật ký, video đã đạt thì không mở", p1),
            ("P2", "Các cổng chặn: thiếu bản chấm, chưa mở vòng, thiếu lời ghi, kế hoạch chưa đổi, hết 3 vòng, loại video không có skill dựng, thiếu skill cạnh", p2),
            ("P3", "Một vòng thật: sửa kế hoạch, dựng lại bằng narrated-video, đo lại bằng video-quality-check, cất bản chấm cũ, nhật ký", p3),
            ("P4", "Công tắc luật nội dung: bản chấm có mã luật tuỳ chọn (L3) được liệt kê khi luật bật, bản chấm mặc định không có", p4),
            ("P5", "Nhật ký ghi và in điểm sau mỗi vòng; dừng khi điểm không tăng sau hai vòng liên tiếp (mã, không chỉ SKILL.md)", p5),
            ("P6", "Mọi script chạy không để __pycache__ trong thư mục skill; chữ in ra không còn từ riêng của một kiểu kênh cụ thể", p6),
        ], loc)
    finally:
        don(args)
    return ket_thuc(args)


if __name__ == "__main__":
    sys.exit(main())
