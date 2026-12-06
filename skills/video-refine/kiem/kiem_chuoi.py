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

# ===== KIỂM CẢ CHUỖI: clip thô -> dự án -> bóc lời -> phân tích -> kế hoạch -> soát chữ -> dựng -> soát video -> tinh chỉnh =====
_C = {}


def tim_skill(ten):
    for d in (SKILL.parent, Path.home() / ".claude" / "skills"):
        if (d / ten / "scripts").is_dir():
            return d / ten
    raise Bo("skill %s cài cạnh skill này" % ten)


def lenh(skill, script, *a, han=900, env=None):
    return chay(tim_skill(skill) / "scripts" / script, *a, han=han, env=env)


def chuan_tu(w):
    return re.sub(r"[^\w]", "", w.lower())


def can_het():
    can_ffmpeg()
    thieu_thu_vien("numpy", "PIL", "cv2", "faster_whisper")
    for s in ("footage-manager", "footage-analysis", "narrated-video", "caption-proofread", "video-quality-check"):
        tim_skill(s)
    for m in ("small", "medium"):
        if not model_co(m):
            raise Bo("model giọng nói %s (chạy cai-dat.py --chi-tai-model %s)" % (m, m))


def buoc_truoc(k):
    if k not in _C:
        raise Bo("bước trước chưa xong")
    return _C[k]


def c1():
    can_het()
    clip = TAM / "clip-tho"
    shutil.copytree(tim_skill("footage-manager") / "vi-du" / "clip-tho", clip)
    da = TAM / "du-an"
    rc, o = lenh("footage-manager", "quet.py", clip, "--du-an", da, "--xem-nhe", han=1200)
    assert rc == 0 and "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in o, "quet.py lỗi: " + o[-600:]
    rows = doc_csv(da / "so-source.csv")
    assert len(rows) == 4 and len(list((da / "source").glob("*.mp4"))) == 4 and len(list((da / "xem-nhe").glob("*.mp4"))) == 4, "phải có 4 clip trong source/ và xem-nhe/"
    assert sorted(r["co_tieng_noi"] for r in rows) == ["co", "co", "khong", "khong"], "dò tiếng nói thô: %s" % [r["co_tieng_noi"] for r in rows]
    _C["da"], _C["rows"] = da, rows


def c2():
    da, rows = buoc_truoc("da"), _C["rows"]
    ten_moi = {r["ten_goc"]: r["ten"] for r in rows}
    rc, o = lenh("footage-analysis", "boc-loi.py", "--tat-ca", "--du-an", da, han=2400)
    assert rc == 0, "boc-loi lỗi: " + o[-500:]
    rc, o = lenh("footage-analysis", "luoi.py", "--tat-ca", "--du-an", da, han=1800)
    assert rc == 0, "luoi lỗi: " + o[-500:]
    # bản phân tích do trợ lý AI viết sau khi xem lưới: ở đây dùng tệp điền sẵn của skill footage-analysis, đổi tên clip theo sổ vừa lập
    pts = tim_skill("footage-analysis") / "vi-du"
    mau = {r["ten_goc"]: r["ten"] for r in doc_csv(pts / "du-an-mau" / "so-source.csv")}
    for goc, ten_cu in mau.items():
        j = json.loads((pts / "phan-tich-da-dien" / (ten_cu + ".json")).read_text(encoding="utf-8"))
        j["clip"] = ten_moi[goc]
        (da / "phan-tich" / (ten_moi[goc] + ".json")).write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, o = lenh("footage-analysis", "gop.py", "gop", "--du-an", da)
    assert rc == 0 and (da / "ban-text-source.md").exists(), "gop lỗi: " + o[-500:]
    _C["ten_moi"] = ten_moi
    cau = []
    for r in rows:
        lf = da / "phan-tich" / (r["ten"] + ".loi.json")
        if lf.exists():
            cau += [c for c in json.loads(lf.read_text(encoding="utf-8"))["cau"] if not c["nghi_bia"]]
    assert len(cau) >= 6, "bóc lời chỉ ra %d câu dùng được, mong ≥ 6 (giọng đọc mẫu có 7 câu)" % len(cau)


def kich_ban_tu():
    f = tim_skill("footage-analysis") / "vi-du" / "kich-ban-mau.json"
    return {chuan_tu(w) for cs in json.loads(f.read_text(encoding="utf-8")).values() for c in cs for w in c.split()}


def c3():
    da = buoc_truoc("da")
    cs = []
    for r in _C["rows"]:
        lf = da / "phan-tich" / (r["ten"] + ".loi.json")
        if lf.exists():
            for c in json.loads(lf.read_text(encoding="utf-8"))["cau"]:
                if not c["nghi_bia"] and len(c["tu_chi_tiet"]) >= 3:
                    nhan = max((chuan_tu(t["w"]) for t in c["tu_chi_tiet"]), key=len)
                    cs.append({"id": c["id"], "nhan_manh": [nhan]})
    kh = {"loai": "tuong-thuat", "ten": "chuoi-thu", "tieu_de": "Đi bộ mỗi ngày", "nhac": {"file": "nhac/nhac-mau.mp3", "tu_giay": 0, "am_db": 0}, "cau": cs[:10]}
    (da / "nhac").mkdir(exist_ok=True)
    shutil.copy2(tim_skill("narrated-video") / "vi-du" / "du-an-mau" / "nhac" / "nhac-mau.mp3", da / "nhac" / "nhac-mau.mp3")
    f = da / "ke-hoach" / "chuoi-thu.json"
    f.write_text(json.dumps(kh, ensure_ascii=False, indent=2), encoding="utf-8")
    loai_bo = []
    for lan in range(4):
        rc, o = lenh("narrated-video", "dung.py", f, "--du-an", da, "--chi-kiem", han=900)
        if rc == 0:
            break
        if "CẦN NGƯỜI DÙNG XÁC NHẬN CHÍNH TẢ" in o:     # người dùng (bộ kiểm) xác nhận chữ whisper không chắc: giọng mẫu là giọng máy đã biết lời
            kh["da_xac_nhan_chinh_ta"] = True
        hong = sorted({int(x) for x in re.findall(r"^\s*\d+\. cau (\d+):", o, flags=re.M)}, reverse=True)
        for i in hong:                                # người dùng chọn câu khác khi máy báo câu hỏng (ví dụ câu sát cuối clip, hình ngoài phần đã phân tích)
            loai_bo.append(kh["cau"].pop(i - 1)["id"])
        if not hong and "da_xac_nhan_chinh_ta" not in kh:
            break
        f.write_text(json.dumps(kh, ensure_ascii=False, indent=2), encoding="utf-8")
    _C["loai_bo"] = loai_bo
    assert rc == 0 and "Kế hoạch ĐÚNG" in o, "kế hoạch chọn từ lời bóc không qua --chi-kiem: " + o[-700:]
    _C["kh"], _C["kh_f"] = kh, f


def c4():
    """caption-proofread thật (medium). Người dùng được bộ kiểm đóng vai: biết lời trong kịch bản giọng đọc, chấp nhận đề nghị nếu lời nghe lại là từ có trong kịch bản, còn lại ghi 'giữ nguyên'."""
    da, kh, f = buoc_truoc("da"), buoc_truoc("kh"), _C["kh_f"]
    rc, o = lenh("caption-proofread", "soat-chu.py", f, "--du-an", da, han=3000)
    assert rc == 0, "caption-proofread lỗi: " + o[-500:]
    sj = json.loads((da / "ke-hoach" / "chuoi-thu.soat-chu.json").read_text(encoding="utf-8"))
    assert not sj["phai_doi_cau"], "có câu lệch nhiều: %s" % sj["phai_doi_cau"]
    script = kich_ban_tu()
    tl = {}
    for l in sj["lech_loi"]:
        c = l["cau"]
        de = sj["de_nghi_sua_cau"].get(str(c), {})
        if chuan_tu(l["nghe"]) in script and str(l["vi_tri"]) in de:
            kh["cau"][c - 1].setdefault("sua_cau", {})[str(l["vi_tri"])] = de[str(l["vi_tri"])]
        else:
            for tu in l["in"].split():                      # người dùng trả lời từng từ trong chỗ lệch
                tl[tu] = "giữ nguyên"
    for h in sj["can_hoi_nguoi_dung"]:
        tl[h["tu"]] = h["tu"]
    if tl:
        kh["tra_loi"] = tl
    f.write_text(json.dumps(kh, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, o = lenh("caption-proofread", "soat-chu.py", f, "--du-an", da, han=3000)
    assert rc == 0, o[-400:]
    sj = json.loads((da / "ke-hoach" / "chuoi-thu.soat-chu.json").read_text(encoding="utf-8"))
    con = [l for l in sj["lech_loi"] if all(tu in tl for tu in l["in"].split())]
    assert len(con) == len(sj["lech_loi"]), "còn chữ lệch lời chưa xử lý: %s" % sj["lech_loi"]
    if con:
        kh["giu_nguyen_da_hoi_lai"] = True
        f.write_text(json.dumps(kh, ensure_ascii=False, indent=2), encoding="utf-8")
    _C["kh"] = kh
    _C["lech_giu"] = len(con)


def c5():
    da, kh, f = buoc_truoc("da"), buoc_truoc("kh"), _C["kh_f"]
    rc, o = lenh("narrated-video", "dung.py", f, "--du-an", da, han=2400)
    assert rc == 0 and "XONG:" in o, "dựng thật lỗi (mã %s): %s" % (rc, o[-900:])
    mp4 = da / "xuat" / "chuoi-thu.mp4"
    ts = thong_so(mp4)
    assert (ts["w"], ts["h"]) == (1080, 1920) and abs(ts["fps"] - 30) < 0.01 and ts["codec"] == "h264", "khung hình %s" % ts
    am = chung.do_am_luong(mp4)
    assert abs(am["I"] + 14) <= 1.2 and am["TP"] <= -1.0, "âm lượng %s" % am
    # chữ THẬT trên khung hình: mọi cụm phụ đề (giữa cụm) và nhãn tiêu đề (đầu, giữa, cuối), đo độc lập với sổ dựng
    dj = json.loads((da / "xuat" / "chuoi-thu.dung.json").read_text(encoding="utf-8"))
    assert dj.get("kiem_chu", {}).get("thieu") == [] and dj["kiem_chu"]["so_phep_do"] >= len(dj["phu_de"]), "sổ dựng không ghi kết quả đo chữ: %s" % dj.get("kiem_chu")
    kq = chung.kiem_chu_tren_video(mp4, chung.muc_chu_tu_dung_json(dj), TAM)
    assert len(kq) == len(dj["phu_de"]) + 3 and all(x["ok"] for x in kq), "chữ mất trên khung hình thật: %s" % [(x["ten"], x["giay"], x["vi_sao"]) for x in kq if not x["ok"]][:4]
    _C["mp4"] = mp4


def dien_soat(ra, diem=9):
    j = json.loads((ra / "soat-mau.json").read_text(encoding="utf-8"))
    for ma, c in j["tieu_chi"].items():
        if c["diem"] is None:
            c["diem"] = diem
        if c["diem"] < 8:
            c["loi"] = [{"giay": 1, "mo_ta": "lỗi do máy đo thấy ở khoảng giây này (bản điền sẵn)"}]
    return j


def c6():
    da, mp4 = buoc_truoc("da"), buoc_truoc("mp4")
    rc, o = lenh("video-quality-check", "do.py", mp4, "--du-an", da, han=1200)
    assert rc == 0 and "9/9 XONG" in o, "do.py lỗi: " + o[-600:]
    ra = da / "soat" / "chuoi-thu"
    do = json.loads((ra / "do.json").read_text(encoding="utf-8"))
    assert do["loai"] == "tuong-thuat" and not do["nhay_sang_giay"] and not do["khung_den"], "số đo video dựng ra: nháy %s đen %s" % (do["nhay_sang_giay"], do["khung_den"])
    assert do["diem_may"]["K1"]["diem"] == 10 and do["diem_may"]["K5"]["diem"] >= 8, "K1/K5: %s %s" % (do["diem_may"]["K1"], do["diem_may"]["K5"])
    # (1) soat.json điền sẵn (phần xem ảnh lưới do mô hình AI làm, bộ kiểm không làm được): điểm máy giữ nguyên, chỗ còn lại 9
    j = dien_soat(ra)
    (ra / "soat.json").write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, o = lenh("video-quality-check", "kiem-soat.py", ra / "soat.json", "--du-an", da, han=300)
    assert rc == 0 and "ĐIỂM CUỐI" in o, "kiem-soat lỗi: " + o[-600:]
    kq = json.loads((ra / "ket-qua-soat.json").read_text(encoding="utf-8"))
    _C["kq1"] = kq
    assert kq["loai"] == "tuong-thuat" and 0 <= kq["diem_cuoi"] <= 10
    # (2) bản chấm CHƯA ĐẠT (điền sẵn: chữ đè mặt) rồi video-refine mở vòng đọc đúng bản chấm đó
    j["tieu_chi"]["C3"].update(diem=2, loi=[{"giay": 4, "mo_ta": "phụ đề che mặt người nói (bản điền sẵn)"}])
    (ra / "soat.json").write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, o = lenh("video-quality-check", "kiem-soat.py", ra / "soat.json", "--du-an", da, han=300)
    assert rc == 0 and "CHƯA ĐẠT" in o and "skill video-refine" in o, "bản chấm kém phải ra CHƯA ĐẠT và chỉ sang video-refine: " + o[-500:]
    rc, o = lenh("video-refine", "vong.py", "goi-y", "chuoi-thu", "--du-an", da, han=300)
    assert rc == 0 and "VÒNG 1/3" in o and "[LOẠI THẲNG L5]" in o and "[C3]" in o, "video-refine không đọc được bản chấm: " + o[-600:]
    assert (da / "tinh-chinh" / "chuoi-thu" / "vong-1" / "ke-hoach.truoc.json").exists()


def main():
    args, loc = khoi_dong("Kiểm cả chuỗi sáu skill: clip thô, dự án, bóc lời, phân tích, kế hoạch, soát chữ, dựng, soát video, tinh chỉnh")
    try:
        chay_tung([
            ("C1", "footage-manager: 4 clip thô thành dự án có sổ và bản xem nhẹ", c1),
            ("C2", "footage-analysis: bóc lời (whisper small), lưới, bản phân tích điền sẵn, gộp thành ban-text-source.md", c2),
            ("C3", "narrated-video: kế hoạch chọn từ lời vừa bóc qua --chi-kiem", c3),
            ("C4", "caption-proofread: nghe lại bằng model medium, xử lý đề nghị như người dùng đã biết lời", c4),
            ("C5", "narrated-video: dựng video 1080x1920, 30 fps, -14 LUFS", c5),
            ("C6", "video-quality-check và video-refine: đo video vừa dựng, chấm, bản CHƯA ĐẠT thì mở vòng sửa", c6),
        ], loc)
    finally:
        don(args)
    return ket_thuc(args)


if __name__ == "__main__":
    sys.exit(main())
