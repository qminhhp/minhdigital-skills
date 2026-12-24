# -*- coding: utf-8 -*-
"""Bộ kiểm tự chạy của video-transcribe. Một lệnh, không tham số bắt buộc:

  python kiem/kiem.py            (Mac: python3 kiem/kiem.py)
  python kiem/kiem.py --json kq.json
  python kiem/kiem.py --mo-hinh-nho TEN --mo-hinh-lon TEN   (đổi cặp model dùng để thử)

Chạy THẬT trên clip mẫu trong vi-du/ (có bóc lời bằng model nhận giọng, nên cần ffmpeg và một bộ nhận giọng).
Thời gian: vài phút (lần đầu thêm thời gian tải model). Mỗi tính năng in một dòng ĐẠT / CHƯA ĐẠT / BỎ QUA.
Mã P1..P3: hàng chờ, soát lại, xuất theo mẫu. Mã L1..L2: phần cơ bản (boc_loi.py). Mã H1: không để lại __pycache__.
Mã thoát 0 khi không có CHƯA ĐẠT.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import csv
import difflib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SC = GOC / "scripts"
VD = GOC / "vi-du"
sys.path.insert(0, str(SC))
import _chung as C  # noqa: E402
import boc_loi as B  # noqa: E402

HE = "Windows" if os.name == "nt" else ("Mac" if sys.platform == "darwin" else sys.platform)
KET_QUA = []
S = {}          # trạng thái dùng chung giữa các phép kiểm


class Hong(Exception):
    pass


class BoQua(Exception):
    pass


def chay(script, *args, han=900, cwd=None):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        p = subprocess.run([sys.executable, "-B", str(SC / script)] + [str(x) for x in args], stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=han, env=env, cwd=cwd)
    except subprocess.TimeoutExpired:
        raise Hong("lệnh %s quá hạn %ds" % (script, han))
    return p.returncode, p.stdout.decode("utf-8", errors="replace"), p.stderr.decode("utf-8", errors="replace")


def tu_khoa(s):
    return re.findall(r"\w+", C.chuan_nfc(s).lower(), flags=re.UNICODE)


def khop_voi(van, kich_ban):
    return difflib.SequenceMatcher(None, tu_khoa(van), tu_khoa(kich_ban), autojunk=False).ratio()


def doc_kich_ban():
    return json.loads((VD / "kich-ban-mau.json").read_text(encoding="utf-8"))


def co_ffmpeg():
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def chon_engine():
    if sys.platform == "darwin" and platform.machine() == "arm64" and B.tim_mlx_whisper():
        return "mlx"
    try:
        import faster_whisper  # noqa: F401
        return "faster"
    except ImportError:
        return "faster" if B.python_venv_co("faster_whisper") else None


def danh_sach_tien_trinh():
    try:
        if os.name == "nt":
            r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | ForEach-Object { $_.CommandLine }"],
                               capture_output=True, timeout=120)
        else:
            r = subprocess.run(["ps", "-axo", "command"], capture_output=True, timeout=60)
        return r.stdout.decode("utf-8", errors="replace")
    except Exception:
        return ""


def doi_ket_qua(dieu_kien, han, moi=0.3):
    t = time.time()
    while time.time() - t < han:
        v = dieu_kien()
        if v:
            return v
        time.sleep(moi)
    return None


def doc_hang_tren_dia(ra):
    try:
        return C.doc_json(Path(ra) / C.TEN_HANG)
    except (OSError, ValueError):
        return None


def trang_thai(ra):
    h = doc_hang_tren_dia(ra)
    return {m["ten_ra"]: m["trang_thai"] for m in h["muc"]} if h else {}


def kiem(ma, ten):
    def dec(f):
        KET_QUA.append((ma, ten, f))
        return f
    return dec


def can(ok, msg):
    if not ok:
        raise Hong(msg)


def tao_nguon(td, ds, ten="src"):
    d = td / ten
    d.mkdir(parents=True, exist_ok=True)
    for t in ds:
        shutil.copy2(str(VD / t), str(d / t))
    return d


def can_may():
    if not co_ffmpeg():
        raise BoQua("thiếu ffmpeg hoặc ffprobe trong PATH")
    if S["engine"] is None:
        raise BoQua("thiếu bộ nhận giọng (Mac chip Apple: mlx-whisper; còn lại: faster-whisper)")


# ---------------------------------------------------------------- L: phần cơ bản
@kiem("L1", "Cơ bản: bóc lời một clip giọng máy ra .srt .txt .json có mốc giây")
def l1(td):
    can_may()
    ra = td / "l1"
    rc, out, err = chay("boc_loi.py", VD / "loi-1.mp4", "--ra", ra, "--ngon-ngu", "vi", "--mo-hinh", S["nho"], han=900)
    can(rc == 0, "boc_loi.py thoát %d: %s" % (rc, (err or out)[-300:]))
    for d in (".srt", ".txt", ".json"):
        can((ra / ("loi-1" + d)).is_file(), "thiếu loi-1" + d)
    cau = C.doc_cau(ra / "loi-1.json")
    can(len(cau) >= 1, "không có câu nào")
    van = " ".join(c["chu"] for c in cau)
    kb = doc_kich_ban()["loi-1"]
    r = khop_voi(van, kb)
    can(r >= 0.3, "lời máy bóc khác kịch bản quá nhiều (khớp %.0f%%): %s" % (r * 100, van[:120]))
    can(all(c["ket_thuc"] > c["bat_dau"] >= 0 for c in cau), "mốc giây không hợp lệ")
    srt = (ra / "loi-1.srt").read_text(encoding="utf-8")
    can(re.search(r"\d\d:\d\d:\d\d,\d{3} --> \d\d:\d\d:\d\d,\d{3}", srt), "srt sai khuôn")


@kiem("L2", "Cơ bản: clip câm bị nhận ra và không ghi file lời")
def l2(td):
    can_may()
    ra = td / "l2"
    rc, out, err = chay("boc_loi.py", VD / "cam.mp4", "--ra", ra, "--ngon-ngu", "vi", "--mo-hinh", S["nho"], han=600)
    can(rc == 0, "boc_loi.py thoát %d: %s" % (rc, (err or out)[-300:]))
    kq = json.loads((ra / "tong-hop.json").read_text(encoding="utf-8"))[0]
    can(kq["co_loi"] is False and "câm" in (kq["ly_do"] or ""), "không nhận ra clip câm: %s" % kq)
    can(not (ra / "cam.srt").exists(), "clip câm mà vẫn ghi file lời")


# ---------------------------------------------------------------- P1: hàng chờ
@kiem("P1", "Hàng chờ: lập hàng nhiều clip, ghi trạng thái từng clip, chạy tiếp khi đứt (tắt giữa chừng rồi chạy lại)")
def p1(td):
    can_may()
    src = tao_nguon(td, ["loi-1.mp4", "loi-2.mp4", "loi-ket.mp4", "nhac.mp4", "cam.mp4"])
    ra = td / "ra1"
    S["ra1"], S["src1"] = ra, src
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    kw = {"creationflags": 0x00000200 | 0x08000000} if os.name == "nt" else {"start_new_session": True}
    log = open(td / "p1-lan1.log", "wb")
    p = subprocess.Popen([sys.executable, "-B", str(SC / "hang_cho.py"), "chay", str(src), "--ra", str(ra), "--ngon-ngu", "vi",
                          "--mo-hinh", S["nho"], "--han-clip", "900"], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env=env, **kw)
    try:
        # đợi tới khi loi-1 xong và loi-2 đang chạy dở, rồi tắt cả cây tiến trình (giống mất điện hoặc đóng cửa sổ)
        ok = doi_ket_qua(lambda: (lambda t: t.get("loi-1") == "xong" and t.get("loi-2") == "dang-chay")(trang_thai(ra)), 1200)
    finally:
        C.giet_cay(p)
        log.close()
    can(ok, "lần chạy đầu không tới được trạng thái 'loi-1 xong, loi-2 đang chạy' (trạng thái: %s)" % trang_thai(ra))
    t_sau_tat = trang_thai(ra)
    can(t_sau_tat.get("loi-1") == "xong" and t_sau_tat.get("loi-2") == "dang-chay", "sau khi tắt, trạng thái không như mong đợi: %s" % t_sau_tat)
    dau_1 = (ra / "loi-1.json").stat().st_mtime_ns
    noi_dung_1 = (ra / "loi-1.json").read_bytes()
    time.sleep(1.5)
    # chạy lại bằng lệnh ngắn nhất: không đưa lại clip, không đưa lại tuỳ chọn (máy nhớ)
    rc, out, err = chay("hang_cho.py", "chay", "--ra", ra, han=1800)
    S["p1_lan2"] = out
    can(rc == 0, "chạy tiếp thoát %d (cần 0): %s" % (rc, (err or out)[-400:]))
    t = trang_thai(ra)
    can(t.get("loi-1") == "xong" and t.get("loi-2") == "xong", "sau khi chạy tiếp: %s" % t)
    can(t.get("cam") == "khong-loi", "clip câm phải ở trạng thái không có lời: %s" % t)
    can(t.get("nhac") in ("xong", "khong-loi", "nghi-loai-nham"), "clip nhạc chưa xong: %s" % t)
    can(t.get("loi-ket") in ("xong", "khong-loi", "nghi-loai-nham"), "clip loi-ket chưa xong: %s" % t)
    can((ra / "loi-1.json").stat().st_mtime_ns == dau_1 and (ra / "loi-1.json").read_bytes() == noi_dung_1, "loi-1 bị bóc lại (đáng ra phải bỏ qua)")
    can("loi-1.mp4: đã có kết quả, bỏ qua" in out, "không thấy dòng bỏ qua loi-1")
    can("lần trước bị ngắt giữa chừng" in out, "không thấy dòng báo loi-2 bị ngắt")
    # con số trong khối tóm tắt phải khớp trạng thái thật
    m = re.search(r"Có lời, đã bóc: (\d+)", out)
    n_co = sum(1 for v in t.values() if v == "xong")
    can(m and int(m.group(1)) == n_co, "khối tóm tắt ghi số clip có lời khác trạng thái thật (%s vs %d)" % (m and m.group(1), n_co))
    can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "Hàng chờ bóc lời: 5 clip" in out, "thiếu khối tóm tắt")
    th = json.loads((ra / "tong-hop.json").read_text(encoding="utf-8"))
    can(len(th) == 5 and {x["trang_thai"] for x in th} <= {"xong", "khong-loi", "nghi-loai-nham"}, "tong-hop.json không đủ 5 clip")
    # nội dung lời của clip thứ hai khớp kịch bản
    van2 = " ".join(c["chu"] for c in C.doc_cau(ra / "loi-2.json"))
    can(khop_voi(van2, doc_kich_ban()["loi-2"]) >= 0.3, "lời loi-2 khác kịch bản quá nhiều: %s" % van2[:100])
    # tuỳ chọn nhớ: đổi ngôn ngữ mà không có --doi-tuy-chon thì dừng, không đụng gì
    truoc = (ra / C.TEN_HANG).read_bytes()
    rc, out, err = chay("hang_cho.py", "chay", "--ra", ra, "--ngon-ngu", "en", han=120)
    can(rc == 2 and "--doi-tuy-chon" in (err + out), "đổi tuỳ chọn không bị chặn (mã %d)" % rc)
    can((ra / C.TEN_HANG).read_bytes() == truoc, "hàng chờ bị sửa dù lệnh bị chặn")
    # tệp đổi thì nhận ra và đưa về chờ
    f = src / "loi-2.mp4"
    st = f.stat()
    os.utime(str(f), ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))
    rc, out, err = chay("hang_cho.py", "chay", "--ra", ra, "--dung-sau", "0", han=300)
    can(rc == 4, "dừng sớm phải thoát 4, được %d: %s" % (rc, (err or out)[-200:]))
    can(trang_thai(ra).get("loi-2") == "cho" and "đổi 1" in out, "tệp đổi không được nhận ra: %s" % trang_thai(ra))
    # chạy lại phần đó cho hàng sạch lại để các phép kiểm sau dùng
    rc, out, err = chay("hang_cho.py", "chay", "--ra", ra, han=1800)
    can(rc == 0 and trang_thai(ra).get("loi-2") == "xong", "làm lại clip đổi không xong: %s" % trang_thai(ra))


@kiem("P1E", "Hàng chờ: tệp hỏng và clip quá hạn không làm dừng các clip khác; mã thoát khác 0; tiến trình quá hạn bị dừng sạch")
def p1e(td):
    can_may()
    src = td / "src2"
    src.mkdir()
    (src / "hong.mp4").write_bytes(b"day khong phai video")
    shutil.copy2(str(VD / "loi-2.mp4"), str(src / "loi-2.mp4"))
    ra = td / "ra2"
    rc, out, err = chay("hang_cho.py", "chay", src, "--ra", ra, "--ngon-ngu", "vi", "--mo-hinh", S["nho"], "--han-clip", "1", han=600)
    t = trang_thai(ra)
    if t.get("loi-2") == "xong":
        raise BoQua("máy quá nhanh: clip xong trong 1 giây, không thử được đường quá hạn")
    can(rc == 1, "có lỗi thật mà mã thoát là %d (cần 1)" % rc)
    can(t.get("hong") == "loi-tep", "tệp hỏng phải ở trạng thái loi-tep: %s" % t)
    can(t.get("loi-2") == "loi-tam", "clip quá hạn phải ở trạng thái loi-tam: %s" % t)
    h = doc_hang_tren_dia(ra)
    m2 = next(m for m in h["muc"] if m["ten_ra"] == "loi-2")
    can(m2["lan_loi"] == 1 and "quá hạn" in m2["thong_bao"], "ghi chú quá hạn sai: %s" % m2)
    can("hong.mp4" in out and "Lỗi: 2" in out, "khối tóm tắt không nêu lỗi")
    time.sleep(1.0)
    ds = danh_sach_tien_trinh()
    can(str(td) not in ds, "còn tiến trình con chạy sau khi quá hạn (đáng ra bị dừng cả cây)")
    # sửa nguyên nhân (cho đủ giờ) rồi chạy lại đúng lệnh cũ: clip tạm lỗi được làm tiếp, tệp hỏng không bị thử lại
    rc, out, err = chay("hang_cho.py", "chay", "--ra", ra, "--han-clip", "900", han=1800)
    t = trang_thai(ra)
    can(t.get("loi-2") == "xong", "chạy lại không làm xong clip quá hạn: %s" % t)
    can(t.get("hong") == "loi-tep" and "lỗi tệp từ lần trước, bỏ qua" in out, "tệp hỏng bị thử lại hoặc mất dấu: %s" % t)
    can(rc == 1, "còn tệp hỏng thì phải thoát 1, được %d" % rc)


# ---------------------------------------------------------------- P2: soát lại bằng model lớn
@kiem("P2", "Soát lại bằng model lớn hơn: bóc lại, so từng chỗ, ghi báo cáo, chạy lại không bóc lại")
def p2(td):
    can_may()
    can("ra1" in S, "cần P1 đạt trước (cần hàng chờ đã bóc)")
    ra = S["ra1"]
    args = ["--ra", ra, "--han-clip", "1500"]
    if S.get("lon"):
        args += ["--mo-hinh-lon", S["lon"]]
    t0 = time.time()
    rc, out, err = chay("soat_lai.py", *args, han=3000)
    S["thoi_gian_soat"] = time.time() - t0
    can(rc == 0, "soat_lai.py thoát %d: %s" % (rc, (err or out)[-400:]))
    kq = json.loads((ra / "soat-lai.json").read_text(encoding="utf-8"))
    xong = [k for k, v in trang_thai(ra).items() if v in ("xong", "nghi-loai-nham")]
    can(sorted(k["clip"] for k in kq) == sorted(xong), "báo cáo không đủ clip: %s vs %s" % ([k["clip"] for k in kq], xong))
    for k in kq:
        can(k["ket_luan"] in ("KHỚP", "NÊN NGHE LẠI", "KHÁC NHIỀU", "NGHI ẢO GIÁC", "CÓ THỂ LÀ LỜI THẬT BỊ LOẠI NHẦM", "MODEL LỚN KHÔNG XÁC NHẬN"), "kết luận lạ: %s" % k["ket_luan"])
        can(0.0 <= k["khop"] <= 1.0, "khớp ngoài 0..1")
        can(k["mo_hinh_lon"] != k["mo_hinh_nho"], "model soát trùng model bóc")
    can((ra / "soat-lai.txt").is_file() and "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out, "thiếu báo cáo chữ hoặc khối tóm tắt")
    kb = doc_kich_ban()
    for ten in ("loi-1", "loi-2"):
        r = next(k for k in kq if k["clip"] == ten)
        can(r["van_ban_lon"].strip() != "", "%s: model lớn không ra chữ" % ten)
        rn, rl = khop_voi(r["van_ban_nho"], kb[ten]), khop_voi(r["van_ban_lon"], kb[ten])
        can(rl >= 0.5, "%s: bản model lớn lệch kịch bản nhiều (%.0f%%)" % (ten, rl * 100))
        can(rl >= rn - 0.1, "%s: model lớn kém model nhỏ rõ rệt (%.0f%% so với %.0f%%)" % (ten, rl * 100, rn * 100))
    S["soat_kq"] = kq
    # chạy lại: dùng kết quả cũ, không bóc lại
    t0 = time.time()
    rc, out2, err = chay("soat_lai.py", *args, han=900)
    can(rc == 0 and out2.count("dùng lại kết quả cũ") == len(kq), "chạy lại vẫn bóc lại hoặc báo sai: %s" % out2[-300:])
    S["thoi_gian_soat_lai_cache"] = time.time() - t0


@kiem("P2E", "Soát lại bắt được lỗi: từ nghe sai, số liệu khác, clip nghi ảo giác; bản giống hệt thì KHỚP; model soát trùng model bóc bị chặn")
def p2e(td):
    can_may()
    can("soat_kq" in S, "cần P2 đạt trước")
    ra = S["ra1"]
    # chọn clip mà bản model lớn có chữ số (để thử bắt số liệu)
    ten = None
    for t in ("loi-1", "loi-2"):
        p_lon = ra / "_soat" / (t + ".lon.json")
        if p_lon.is_file() and any(w.isdigit() for w in tu_khoa(" ".join(c["chu"] for c in C.doc_cau(p_lon)))):
            ten = t
            break
    if ten is None:
        raise BoQua("model lớn không ghi số nào trong hai clip mẫu, không thử được phần bắt số liệu")
    lon = C.doc_cau(ra / "_soat" / (ten + ".lon.json"))
    van_lon = " ".join(c["chu"] for c in lon)
    json_goc = (ra / (ten + ".json")).read_bytes()
    # (a) bản nhỏ giống hệt bản lớn -> KHỚP
    (ra / (ten + ".json")).write_bytes((ra / "_soat" / (ten + ".lon.json")).read_bytes())
    args = ["--ra", ra, "--clip", ten] + (["--mo-hinh-lon", S["lon"]] if S.get("lon") else [])
    rc, out, err = chay("soat_lai.py", *args, han=600)
    can(rc == 0, "thoát %d: %s" % (rc, (err or out)[-300:]))
    r = json.loads((ra / "soat-lai.json").read_text(encoding="utf-8"))[0]
    can(r["ket_luan"] == "KHỚP" and r["khac"] == [] and r["khop"] == 1.0, "hai bản giống hệt mà không KHỚP: %s" % r)
    # (b) cố ý làm sai bản nhỏ: đổi một từ có dấu và một con số
    ds = tu_khoa(van_lon)
    so = [w for w in ds if w.isdigit()]
    sai = re.sub(r"\b%s\b" % so[0], "99", van_lon, count=1)
    tu_doi = next((w for w in ds if len(w) >= 4 and not w.isdigit()), None)
    can(tu_doi, "không có từ để đổi")
    sai = re.sub(r"\b%s\b" % re.escape(tu_doi), "xyz", sai, count=1, flags=re.IGNORECASE)
    cau_sai = [{"bat_dau": lon[0]["bat_dau"], "ket_thuc": lon[-1]["ket_thuc"], "chu": sai}]
    (ra / (ten + ".json")).write_text(json.dumps(cau_sai, ensure_ascii=False), encoding="utf-8")
    rc, out, err = chay("soat_lai.py", *args, han=600)
    can(rc == 0, "thoát %d" % rc)
    r = json.loads((ra / "soat-lai.json").read_text(encoding="utf-8"))[0]
    can(r["ket_luan"] != "KHỚP", "bản nhỏ bị cố ý sai mà vẫn KHỚP")
    can(any("xyz" in k["ban_nho"] and tu_doi in k["ban_lon"].lower() for k in r["khac"]), "không chỉ ra chỗ từ bị đổi (%s -> xyz): %s" % (tu_doi, r["khac"]))
    can("99" in r["so_chi_co_o_ban_nho"] and so[0] in r["so_chi_co_o_ban_lon"], "không bắt số liệu khác: %s / %s" % (r["so_chi_co_o_ban_nho"], r["so_chi_co_o_ban_lon"]))
    can("SỐ LIỆU khác nhau" in (ra / "soat-lai.txt").read_text(encoding="utf-8"), "báo cáo chữ không nêu số liệu")
    # (c) khôi phục bản gốc; model soát trùng model bóc thì chặn
    (ra / (ten + ".json")).write_bytes(json_goc)
    rc, out, err = chay("soat_lai.py", "--ra", ra, "--mo-hinh-lon", S["nho"], han=120)
    can(rc != 0 and "trùng model" in (err + out), "model soát trùng model bóc không bị chặn")
    # (d) hàm so sánh trực tiếp: nhạc có chữ nhưng model lớn không có -> nghi ảo giác; lặp từ -> cảnh báo
    import soat_lai as SL
    nho = [{"bat_dau": 0, "ket_thuc": 5, "chu": " ".join(["bây giờ"] * 30)}]
    r = SL.so_sanh(nho, [])
    can(r["ket_luan"] == "NGHI ẢO GIÁC", "không nghi ảo giác khi model lớn không có lời: %s" % r["ket_luan"])
    r = SL.so_sanh(nho, [{"bat_dau": 0, "ket_thuc": 5, "chu": "Xin chào các bạn"}])
    can(r["lap_tu_o_ban_nho"] is True, "không bắt lặp từ")
    r = SL.so_sanh([{"bat_dau": 0, "ket_thuc": 3, "chu": "Hôm nay trời đẹp"}], [{"bat_dau": 0, "ket_thuc": 3, "chu": "Hôm nay trời đẹp"}])
    can(r["ket_luan"] == "KHỚP", "giống hệt mà không KHỚP")
    r = SL.so_sanh([{"bat_dau": 0, "ket_thuc": 3, "chu": "Hom nay troi dep ca ngay"}], [{"bat_dau": 0, "ket_thuc": 3, "chu": "Hôm nay trời đẹp cả ngày"}])
    can(r["so_chi_khac_dau"] >= 1 and r["khac"] and r["khac"][0]["loai"] == "chi-khac-dau", "không phân biệt chỉ-khác-dấu: %s" % r)


@kiem("P1K", "Clip có câu bị bộ lọc loại vì giống câu bịa quen thuộc KHÔNG bị xếp 'không có lời' âm thầm: có cờ nghi loại nhầm, khối tóm tắt nêu nguyên câu bị loại; clip câm, nhạc, ồn vẫn không lời và không cờ")
def p1k(td):
    can_may()
    can("ra1" in S, "cần P1 đạt trước")
    import hang_cho as H
    # phân loại đúng trên mọi kiểu kết quả của boc_loi.py (không cần chạy model)
    can(H.trang_thai_tu_ket_qua({"co_loi": True, "bo": []}) == "xong", "có lời phải là xong")
    can(H.trang_thai_tu_ket_qua({"co_loi": True, "bo": [{"ly_do": "câu bịa quen thuộc"}]}) == "xong", "còn lời thì vẫn là xong")
    can(H.trang_thai_tu_ket_qua({"co_loi": False, "bo": []}) == "khong-loi", "clip câm phải là không lời, không cờ")
    for ly in ("rơi vào đoạn im lặng", "model tự nhận là không có lời", "lặp lại", "chép lại phần gợi ý"):
        can(H.trang_thai_tu_ket_qua({"co_loi": False, "bo": [{"ly_do": ly}]}) == "khong-loi", "câu bị loại vì '%s' (tiếng ồn, nhạc, lặp) phải là không lời, không cờ" % ly)
    can(H.trang_thai_tu_ket_qua({"co_loi": False, "bo": [{"ly_do": "rơi vào đoạn im lặng"}, {"ly_do": "câu bịa quen thuộc"}]}) == "nghi-loai-nham", "có câu quen thuộc bị loại thì phải có cờ")
    ra = S["ra1"]
    t = trang_thai(ra)
    can(t.get("cam") == "khong-loi", "clip câm phải là không lời: %s" % t)
    hang = doc_hang_tren_dia(ra)
    cam = next(m for m in hang["muc"] if m["ten_ra"] == "cam")
    can(not [b for b in cam.get("cau_bi_loai", []) if b["ly_do"] == "câu bịa quen thuộc"], "clip câm bị gắn câu quen thuộc")
    if t.get("loi-ket") != "nghi-loai-nham":
        raise BoQua("model nhỏ không bóc ra đúng câu kết mẫu (trạng thái: %s), không thử được bằng clip thật" % t.get("loi-ket"))
    m = next(x for x in hang["muc"] if x["ten_ra"] == "loi-ket")
    loai = [b for b in m["cau_bi_loai"] if b["ly_do"] == "câu bịa quen thuộc"]
    can(loai and all(b["chu"].strip() for b in loai), "thiếu nguyên văn câu bị loại trong hang-cho.json: %s" % m.get("cau_bi_loai"))
    rc, out, err = chay("hang_cho.py", "xem", "--ra", ra, han=60)
    can("Clip xếp không lời nhưng có câu bị bộ lọc loại: 1" in out, "khối tóm tắt không đếm clip nghi loại nhầm: %s" % out[-500:])
    for b in loai:
        can('"%s"' % b["chu"] in out and "loi-ket.mp4" in out, "khối tóm tắt không nêu nguyên câu bị loại: %s" % b["chu"])
    can("Không có lời (câm, nhạc, tiếng ồn): 1" in out or "Không có lời (câm, nhạc, tiếng ồn): 2" in out, "đếm không lời sai: %s" % out[-500:])
    can("Bước tiếp theo BẮT BUỘC" in S["p1_lan2"] and "soat_lai.py" in S["p1_lan2"], "thiếu dòng bước tiếp theo cho clip nghi loại nhầm")
    # tong-hop.txt nêu clip bằng chữ NGHI, không phải KHÔNG
    can(re.search(r"^NGHI\s+loi-ket", (ra / "tong-hop.txt").read_text(encoding="utf-8"), re.M), "tong-hop.txt không đánh dấu NGHI cho loi-ket")


@kiem("P1L", "Ký tự lạ (chữ Hán, Kirin...) lọt vào lời bị cảnh báo trong khối tóm tắt, nêu tên clip")
def p1l(td):
    import hang_cho as H
    can(C.ky_tu_la("Cảm ơn các bạn đã xem, hẹn gặp lại ở video sau ĐƯỢC ưu đãi") == [], "chữ Việt bị báo là ký tự lạ")
    can(C.ky_tu_la("Chúng tôi 調 cho Привет") == ["調", "П", "р", "и", "в", "е", "т"], "không bắt chữ Hán và Kirin: %s" % C.ky_tu_la("Chúng tôi 調 cho Привет"))
    ra = td / "ra-la"
    ra.mkdir()
    hang = {"phien_ban": 1, "nguon": [], "tuy_chon": {}, "muc": [
        {"id": "a", "tep": str(td / "clip-la.mp4"), "ten_ra": "clip-la", "dau_van_tay": [1, 1], "trang_thai": "xong", "lan_loi": 0, "thong_bao": "", "ky_tu_la": ["調"], "cau_bi_loai": [], "ket_qua": {}},
        {"id": "b", "tep": str(td / "clip-sach.mp4"), "ten_ra": "clip-sach", "dau_van_tay": [1, 1], "trang_thai": "xong", "lan_loi": 0, "thong_bao": "", "ky_tu_la": [], "cau_bi_loai": [], "ket_qua": {}}]}
    kt, con, loi = H.khoi_tom_tat(ra, hang)
    can("CẢNH BÁO ký tự lạ: clip clip-la.mp4" in kt and "調" in kt and "clip-sach" not in kt, "khối tóm tắt thiếu cảnh báo ký tự lạ: %s" % kt)
    # đường chạy thật: clip có chữ lạ trong .json được ghi vào hàng
    can_may()
    src = tao_nguon(td, ["loi-1.mp4"], "src-la")
    ra2 = td / "ra-la2"
    rc, out, err = chay("hang_cho.py", "chay", src, "--ra", ra2, "--ngon-ngu", "vi", "--mo-hinh", S["nho"], "--han-clip", "900", han=900)
    can(rc == 0 and trang_thai(ra2).get("loi-1") == "xong", "không bóc được clip thử: %s" % (err or out)[-200:])
    (ra2 / "loi-1.json").write_text(json.dumps([{"bat_dau": 0.0, "ket_thuc": 3.0, "chu": "Xin chào 調 các bạn"}], ensure_ascii=False), encoding="utf-8")
    h = doc_hang_tren_dia(ra2)
    can(h["muc"][0]["ky_tu_la"] == [], "lời sạch mà có ký tự lạ: %s" % h["muc"][0]["ky_tu_la"])


@kiem("P1N", "Tên model ngắn (tiny, small, large...): mlx đổi sang tên đầy đủ và in ra tên đã đổi; tên lạ báo danh sách tên hợp lệ")
def p1n(td):
    t, ghi = C.chuan_ten_model("tiny", "mlx")
    can(t == "mlx-community/whisper-tiny" and ghi and "tiny" in ghi and "mlx-community/whisper-tiny" in ghi, "tiny trên mlx: %s %s" % (t, ghi))
    t, _ = C.chuan_ten_model("large", "mlx")
    can(t == "mlx-community/whisper-large-v3-mlx", "large trên mlx: %s" % t)
    t, _ = C.chuan_ten_model("Large-V3-Turbo", "mlx")
    can(t == "mlx-community/whisper-large-v3-turbo", "large-v3-turbo trên mlx: %s" % t)
    can(C.chuan_ten_model("mlx-community/whisper-tiny", "mlx") == ("mlx-community/whisper-tiny", None), "tên đầy đủ phải giữ nguyên")
    can(C.chuan_ten_model("small", "faster") == ("small", None) and C.chuan_ten_model("large-v3", "faster")[0] == "large-v3", "tên faster-whisper phải giữ nguyên")
    for ten, may, mong in (("khong-co-model", "mlx", "tiny, base, small"), ("large-v9", "faster", "large-v3")):
        rc, out, err = chay("hang_cho.py", "chay", VD, "--ra", td / "ra-ten", "--mo-hinh", ten, "--may", may, han=60)
        can(rc == 2 and mong in (err + out) and ten in (err + out), "tên lạ '%s' không bị báo đúng (mã %d): %s" % (ten, rc, (err + out)[-200:]))
    # soat_lai nhận tên ngắn và in tên đã đổi (dừng sớm ở bước kiểm trùng model, không chạy model)
    if "ra1" in S and S["engine"] == "mlx":
        rc, out, err = chay("soat_lai.py", "--ra", S["ra1"], "--mo-hinh-lon", "tiny", han=60)
        can(rc == 2 and "Đã đổi tên model 'tiny' thành 'mlx-community/whisper-tiny'" in (out + err) and "trùng model" in (out + err), "soat_lai không đổi tên ngắn: %s" % (out + err)[-300:])


@kiem("P2C", "Báo cáo soát lại chia chỗ khác thành cụm từ ngắn (tối đa 6 từ mỗi bên) kèm từ ngữ cảnh, kể cả khi cả câu khác nhau")
def p2c(td):
    import soat_lai as SL
    nho = [{"bat_dau": 0, "ket_thuc": 12, "chu": "xin chào các bạn hôm nay mình lời thiệu kỹ hoại rà mát sàn phần mở vào ngày mười lăm tháng mười hai tại cửa hàng"}]
    lon = [{"bat_dau": 0, "ket_thuc": 12, "chu": "Xin chào các bạn, hôm nay mình giới thiệu kế hoạch ra mắt sản phẩm mới vào ngày 15 tháng 12 tại cửa hàng"}]
    r = SL.so_sanh(nho, lon)
    can(len(r["khac"]) >= 2, "một cụm dài không được chia: %s" % r["khac"])
    for k in r["khac"]:
        can(len(k["ban_nho"].split()) <= 6 and len(k["ban_lon"].split()) <= 6, "cụm quá dài (%d/%d từ): %s" % (len(k["ban_nho"].split()), len(k["ban_lon"].split()), k))
    can(any(k["truoc"] and k["sau"] for k in r["khac"]), "thiếu từ ngữ cảnh hai bên: %s" % r["khac"])
    can("kỹ hoại" in " ".join(k["ban_nho"] for k in r["khac"]) and "kế hoạch" in " ".join(k["ban_lon"] for k in r["khac"]), "chỗ nghe sai không nằm trong báo cáo: %s" % r["khac"])
    # cả câu khác hẳn: vẫn chia nhỏ
    nho2 = [{"bat_dau": 0, "ket_thuc": 9, "chu": " ".join("a%d" % i for i in range(30))}]
    lon2 = [{"bat_dau": 0, "ket_thuc": 9, "chu": " ".join("b%d" % i for i in range(28))}]
    r2 = SL.so_sanh(nho2, lon2)
    can(len(r2["khac"]) >= 5 and all(len(k["ban_nho"].split()) <= 6 and len(k["ban_lon"].split()) <= 6 for k in r2["khac"]), "câu khác hẳn không được chia cụm: %d cụm" % len(r2["khac"]))
    # câu bị loại vs model lớn
    loai = [{"chu": "Cảm ơn các bạn đã xem.", "ly_do": "câu bịa quen thuộc", "tu_giay": 0.0}]
    r3 = SL.so_sanh_nghi_loai(loai, [{"bat_dau": 0, "ket_thuc": 3, "chu": "Cảm ơn các bạn đã xem."}])
    can(r3["ket_luan"] == "CÓ THỂ LÀ LỜI THẬT BỊ LOẠI NHẦM" and r3["khop"] == 1.0, "model lớn nghe đúng mà không xác nhận: %s" % r3)
    r3 = SL.so_sanh_nghi_loai(loai, [{"bat_dau": 0, "ket_thuc": 3, "chu": "Hôm nay trời mưa to lắm"}])
    can(r3["ket_luan"] == "MODEL LỚN KHÔNG XÁC NHẬN", "model lớn nghe khác hẳn mà vẫn xác nhận: %s" % r3)
    r3 = SL.so_sanh_nghi_loai(loai, [])
    can(r3["ket_luan"] == "MODEL LỚN KHÔNG XÁC NHẬN" and r3["khop"] == 0.0, "model lớn không nghe ra gì mà vẫn xác nhận: %s" % r3)


@kiem("P2K", "Soát lại clip nghi loại nhầm: model lớn bóc lại KHÔNG qua danh sách câu quen thuộc, báo CÓ THỂ LÀ LỜI THẬT BỊ LOẠI NHẦM kèm nguyên câu; máy không tự khôi phục; chỉ khôi phục khi người dùng ra lệnh")
def p2k(td):
    can_may()
    can("soat_kq" in S, "cần P2 đạt trước")
    ra = S["ra1"]
    r = next((k for k in S["soat_kq"] if k["clip"] == "loi-ket"), None)
    if r is not None and trang_thai(ra).get("loi-ket") == "xong":
        # model nhỏ nghe méo câu kết nên clip đã có chữ (không bị cờ): model lớn nghe đúng thì không được kết luận "chỉ có nhạc" chỉ vì bộ lọc xoá câu đó
        can(r["ket_luan"] != "NGHI ẢO GIÁC" or "bỏ bộ lọc" in r.get("ly_do", ""), "clip có lời thật bị kết luận 'nghi ảo giác' (nhạc) mà không thử bóc lại không qua bộ lọc câu quen thuộc: %s" % r)
        raise BoQua("model nhỏ không bóc ra đúng câu kết (clip đã xếp 'xong' với chữ nghe méo), không thử được đường khôi phục bằng clip thật; đã kiểm clip này không bị kết luận nhầm là nhạc (kết luận: %s)" % r["ket_luan"])
    if r is None:
        raise BoQua("clip loi-ket không bị nghi loại nhầm ở lần bóc này, không thử được bằng clip thật")
    can(r.get("nghi_loai_nham") and r["ket_luan"] == "CÓ THỂ LÀ LỜI THẬT BỊ LOẠI NHẦM", "model lớn không xác nhận lời thật bị loại nhầm: %s" % {k: r.get(k) for k in ("ket_luan", "khop", "van_ban_lon", "ly_do")})
    can(r["cau_bi_loai"] and all(c["chu"] for c in r["cau_bi_loai"]) and "cảm ơn" in r["van_ban_lon"].lower(), "thiếu nguyên câu bị loại hoặc chữ của model lớn: %s" % r)
    # P2E đã ghi đè soat-lai.txt bằng lượt soát vài clip: soát lại riêng clip này (đọc kết quả đã cất, không bóc lại)
    args = ["--ra", ra, "--clip", "loi-ket", "--han-clip", "1500"] + (["--mo-hinh-lon", S["lon"]] if S.get("lon") else [])
    rc, out, err = chay("soat_lai.py", *args, han=900)
    can(rc == 0, "soát lại riêng loi-ket thoát %d: %s" % (rc, (err or out)[-300:]))
    txt = (ra / "soat-lai.txt").read_text(encoding="utf-8")
    can("Câu bị bộ lọc loại, giây" in txt and "--khoi-phuc" in txt and "Máy KHÔNG tự khôi phục" in txt, "báo cáo chữ thiếu câu bị loại hoặc lệnh khôi phục")
    can(trang_thai(ra).get("loi-ket") == "nghi-loai-nham" and not (ra / "loi-ket.json").exists(), "máy đã tự khôi phục (không được)")
    rc, out, err = chay("soat_lai.py", "--ra", ra, "--khoi-phuc", "loi-1", han=60)
    can(rc == 1 and "KHÔNG KHÔI PHỤC" in out, "khôi phục clip đã có lời không bị chặn (mã %d)" % rc)
    rc, out, err = chay("soat_lai.py", "--ra", ra, "--khoi-phuc", "khong-co-clip-nay", han=60)
    can(rc == 1 and "không có clip tên này" in out, "khôi phục clip lạ không báo lỗi")
    rc, out, err = chay("soat_lai.py", "--ra", ra, "--khoi-phuc", "loi-ket", han=60)
    can(rc == 0 and "ĐÃ KHÔI PHỤC loi-ket" in out, "khôi phục thoát %d: %s" % (rc, (err or out)[-300:]))
    can(trang_thai(ra).get("loi-ket") == "xong", "trạng thái sau khôi phục: %s" % trang_thai(ra))
    for d in (".srt", ".txt", ".json"):
        can((ra / ("loi-ket" + d)).is_file(), "thiếu loi-ket" + d)
    can("cảm ơn" in " ".join(c["chu"] for c in C.doc_cau(ra / "loi-ket.json")).lower(), "lời khôi phục không có câu kết")
    h = doc_hang_tren_dia(ra)
    m = next(x for x in h["muc"] if x["ten_ra"] == "loi-ket")
    can("khôi phục theo quyết định của người dùng" in m["thong_bao"] and m["ket_qua"]["co_loi"] is True, "thiếu ghi chú khôi phục: %s" % m["thong_bao"])
    th = (ra / "tong-hop.txt").read_text(encoding="utf-8")
    can(re.search(r"^CÓ LỜI\s+loi-ket", th, re.M), "tong-hop.txt chưa cập nhật loi-ket")
    rc, out, err = chay("hang_cho.py", "xem", "--ra", ra, han=60)
    can("Lưu ý: clip loi-ket.mp4 có lời nhưng" in out and "câu bị bộ lọc loại" in out, "clip đã khôi phục vẫn phải được nêu là có câu bị loại: %s" % out[-400:])


# ---------------------------------------------------------------- P3: xuất theo mẫu
CAU_THU = [
    {"bat_dau": 0.0, "ket_thuc": 4.2, "chu": "Xin chào các bạn, hôm nay mình giới thiệu \"kế hoạch tháng 12\" | phần một."},
    {"bat_dau": 4.6, "ket_thuc": 9.1, "chu": "Ngân sách là 200 triệu đồng, chia đều cho 3 tuần liên tiếp để mỗi tuần có đủ nguồn lực thực hiện."},
    {"bat_dau": 11.0, "ket_thuc": 13.4, "chu": "Cảm ơn các bạn đã theo dõi."},
]


def tao_hang_gia(td):
    ra = td / "ra3"
    ra.mkdir()
    (ra / "clip-gia.json").write_text(json.dumps(CAU_THU, ensure_ascii=False), encoding="utf-8")
    hang = {"phien_ban": 1, "nguon": [], "tuy_chon": {"may": "auto"}, "muc": [{
        "id": "x", "tep": str(td / "Clip Giả.mp4"), "ten_ra": "clip-gia", "dau_van_tay": [1, 1], "trang_thai": "xong", "lan_loi": 0,
        "thong_bao": "", "ket_qua": {"ngon_ngu": "vi"}}]}
    (ra / C.TEN_HANG).write_text(json.dumps(hang, ensure_ascii=False), encoding="utf-8")
    return ra


def doc_srt(p):
    mau = re.split(r"\n\s*\n", p.read_text(encoding="utf-8").strip())
    ra = []
    for kh in mau:
        d = kh.splitlines()
        m = re.match(r"(\d\d):(\d\d):(\d\d),(\d{3}) --> (\d\d):(\d\d):(\d\d),(\d{3})", d[1])
        can(m, "dòng thời gian SRT sai: %s" % d[1])
        g = [int(x) for x in m.groups()]
        ra.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000, d[2:]))
    return ra


@kiem("P3", "Xuất theo mẫu: 5 mẫu có sẵn ra đúng tệp, đủ câu, đúng mốc giây, đúng khuôn (CSV mở được, SRT đúng, bảng Markdown)")
def p3(td):
    ra = tao_hang_gia(td)
    S["ra3"] = ra
    ten_mau = ["van-ban", "bien-ban", "bang-excel", "phu-de-gon", "kich-ban"]
    rc, out, err = chay("xuat_mau.py", "--danh-sach", han=60)
    can(rc == 0 and all(t in out for t in ten_mau), "--danh-sach không nêu đủ 5 mẫu")
    ket = {}
    for t in ten_mau:
        rc, out, err = chay("xuat_mau.py", "--ra", ra, "--mau", t, han=60)
        can(rc == 0, "mẫu %s thoát %d: %s" % (t, rc, (err or out)[-300:]))
        can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "Đã xuất: 1 clip" in out, "mẫu %s: thiếu khối tóm tắt" % t)
        ket[t] = next((ra / "xuat" / t).glob("clip-gia.*"), None)
        can(ket[t] is not None, "mẫu %s: không có tệp ra" % t)
    toan_van = " ".join(c["chu"] for c in CAU_THU)
    # van-ban
    v = ket["van-ban"].read_text(encoding="utf-8")
    can(ket["van-ban"].suffix == ".txt" and "clip-gia" in v, "van-ban: sai đuôi hoặc thiếu tên")
    can(re.sub(r"\s+", " ", v).count(re.sub(r"\s+", " ", CAU_THU[0]["chu"])) == 1 and CAU_THU[2]["chu"] in v, "van-ban: thiếu câu")
    can(v.index(CAU_THU[0]["chu"]) < v.index(CAU_THU[1]["chu"]) < v.index(CAU_THU[2]["chu"]), "van-ban: sai thứ tự câu")
    can("\n\n" in v.strip().split("\n\n", 1)[1], "van-ban: lời nghỉ 1,8 giây không tách đoạn (câu 2 -> 3 cách 1,9 giây)")
    # bien-ban
    b = ket["bien-ban"].read_text(encoding="utf-8")
    can(ket["bien-ban"].suffix == ".md" and "Clip Giả.mp4" in b and "Số câu: 3" in b, "bien-ban: thiếu tiêu đề hoặc số câu")
    for c in CAU_THU:
        can("- [%s] %s" % (C.mmss(c["bat_dau"]), c["chu"]) in b, "bien-ban: thiếu dòng của câu '%s'" % c["chu"][:20])
    can("## Quyết định" in b and "## Việc cần làm" in b and "Lời kéo dài đến: 00:13" in b, "bien-ban: thiếu mục hoặc thời lượng sai")
    # bang-excel
    raw = ket["bang-excel"].read_bytes()
    can(raw[:3] == b"\xef\xbb\xbf", "bang-excel: thiếu BOM UTF-8 cho Excel")
    with open(ket["bang-excel"], encoding="utf-8-sig", newline="") as f:
        dong = list(csv.reader(f))
    can(dong[0] == ["STT", "Bắt đầu", "Kết thúc", "Giây bắt đầu", "Giây kết thúc", "Số từ", "Nội dung"], "bang-excel: sai dòng tiêu đề %s" % dong[0])
    can(len(dong) == 4 and all(len(d) == 7 for d in dong), "bang-excel: sai số dòng hoặc số cột")
    for d, c in zip(dong[1:], CAU_THU):
        can(d[6] == c["chu"], "bang-excel: nội dung lệch (nháy kép hoặc dấu phẩy bị hỏng): %r" % d[6])
        can(abs(float(d[3]) - c["bat_dau"]) < 0.01 and abs(float(d[4]) - c["ket_thuc"]) < 0.01 and int(d[5]) == len(c["chu"].split()), "bang-excel: số lệch")
    # phu-de-gon
    srt = doc_srt(ket["phu-de-gon"])
    can(len(srt) > len(CAU_THU), "phu-de-gon: câu dài không được tách (%d phụ đề)" % len(srt))
    prev = -1
    for a, b2, dong2 in srt:
        can(b2 > a >= prev and 1 <= len(dong2) <= 2 and all(len(x) <= 38 for x in dong2), "phu-de-gon: mốc, số dòng hoặc độ dài sai: %s" % dong2)
        prev = b2
    can(" ".join(" ".join(d) for _, _, d in srt).split() == toan_van.split(), "phu-de-gon: chữ thiếu hoặc thừa so với lời gốc")
    can(abs(srt[-1][1] - 13.4) < 0.01 and abs(srt[0][0] - 0.0) < 0.01, "phu-de-gon: lệch mốc đầu cuối")
    # kich-ban
    k = ket["kich-ban"].read_text(encoding="utf-8")
    hang_bang = [x for x in k.splitlines() if x.startswith("| ") and "---" not in x and "Mốc" not in x]
    can(len(hang_bang) == 3, "kich-ban: sai số dòng bảng (%d)" % len(hang_bang))
    can("\\|" in hang_bang[0] and hang_bang[0].startswith("| 00:00 |"), "kich-ban: dấu | trong lời không được né: %s" % hang_bang[0])
    can(hang_bang[2].startswith("| 00:11 |"), "kich-ban: sai mốc câu 3")


@kiem("P3E", "Xuất theo mẫu: mẫu của bạn chạy được; giữ chỗ lạ, khối sai, tên mẫu lạ, thiếu bản lớn đều báo lỗi rõ, không bỏ qua lặng lẽ")
def p3e(td):
    can("ra3" in S, "cần P3 đạt trước")
    ra = S["ra3"]
    mau = td / "cua-toi.txt.mau"
    mau.write_text("Clip {{ten_clip}} ({{so_cau}} câu)\n{{#cau}}{{stt}}) {{mmss}} {{chu}}\n{{/cau}}Hết.\n", encoding="utf-8")
    rc, out, err = chay("xuat_mau.py", "--ra", ra, "--mau-tep", mau, "--vao", td / "xuat-cua-toi", han=60)
    can(rc == 0, "mẫu riêng thoát %d: %s" % (rc, (err or out)[-300:]))
    v = (td / "xuat-cua-toi" / "clip-gia.txt").read_text(encoding="utf-8")
    can(v.startswith("Clip clip-gia (3 câu)\n1) 00:00 Xin chào") and "\n3) 00:11 Cảm ơn" in v and v.endswith("Hết.\n"), "mẫu riêng ra sai: %r" % v[:200])
    for noi_dung, mong in (("{{ten_sai}}\n", "ten_sai"), ("{{chu}}\n", "BÊN TRONG khối"), ("{{#cau}}{{chu}}\n", "cặp"), ("@@ lung-tung=1\n{{ten_clip}}\n", "lung-tung")):
        sai = td / "sai.txt.mau"
        sai.write_text(noi_dung, encoding="utf-8")
        rc, out, err = chay("xuat_mau.py", "--ra", ra, "--mau-tep", sai, "--vao", td / "xuat-sai", han=60)
        can(rc != 0 and mong in (err + out), "mẫu sai %r không bị báo đúng (mã %d): %s" % (noi_dung[:15], rc, (err + out)[-200:]))
    can(not (td / "xuat-sai").exists() or not any((td / "xuat-sai").iterdir()), "mẫu sai mà vẫn ghi tệp ra")
    rc, out, err = chay("xuat_mau.py", "--ra", ra, "--mau", "khong-co-mau-nay", han=60)
    can(rc != 0 and "Mẫu có sẵn" in (err + out), "tên mẫu lạ không báo mẫu có sẵn")
    rc, out, err = chay("xuat_mau.py", "--ra", ra, "--mau", "van-ban", "--ban", "lon", han=60)
    can(rc == 1 and "KHÔNG XUẤT ĐƯỢC clip-gia" in out, "thiếu bản lớn mà không báo lỗi (mã %d)" % rc)
    # trên dữ liệu thật của P1/P2 (nếu có): --ban lon ra thư mục riêng, không đè bản đã bóc
    if "soat_kq" in S:
        ra1 = S["ra1"]
        rc, out, err = chay("xuat_mau.py", "--ra", ra1, "--mau", "van-ban", han=60)
        can(rc == 0 and "ĐANG XUẤT BẢN: ĐÃ BÓC" in out, "xuất bản đã bóc lỗi: %s" % (err or out)[-200:])
        truoc = {p.name: p.read_bytes() for p in (ra1 / "xuat" / "van-ban").glob("*.txt")}
        rc, out, err = chay("xuat_mau.py", "--ra", ra1, "--mau", "van-ban", "--ban", "lon", han=60)
        can("ĐANG XUẤT BẢN: MODEL LỚN" in out and "van-ban-ban-lon" in out, "không nêu rõ đang xuất bản lớn: %s" % out[:300])
        co_lon = sorted(p.name[:-len(".lon.json")] for p in (ra1 / "_soat").glob("*.lon.json") if trang_thai(ra1).get(p.name[:-len(".lon.json")]) == "xong")
        da_xuat = sorted(p.stem for p in (ra1 / "xuat" / "van-ban-ban-lon").glob("*.txt"))
        can(da_xuat == co_lon, "xuất bản lớn không khớp clip có bản lớn: %s vs %s" % (da_xuat, co_lon))
        sau = {p.name: p.read_bytes() for p in (ra1 / "xuat" / "van-ban").glob("*.txt")}
        can(truoc == sau and truoc, "xuất bản lớn đã đè lên bản đã bóc")
        rc, out, err = chay("xuat_mau.py", "--ra", ra1, "--mau", "bien-ban", "--clip", "loi-1", han=60)
        can(rc == 0 and (ra1 / "xuat" / "bien-ban" / "loi-1.md").is_file(), "xuất biên bản từ dữ liệu thật lỗi")
        b = (ra1 / "xuat" / "bien-ban" / "loi-1.md").read_text(encoding="utf-8")
        can("loi-1.mp4" in b and "[00:00]" in b, "biên bản từ dữ liệu thật thiếu tên tệp hoặc mốc")


# ---------------------------------------------------------------- H1
def venv_gia(goc):
    """.venv giả (không cần mạng): python liên kết tới python đang chạy, thư mục lệnh theo hệ điều hành."""
    v = goc / ".venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(v)], check=True, capture_output=True, timeout=300)
    return v


def chay_python(py, ma, cwd, path, skill_scripts=SC):
    env = dict(os.environ)
    env.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", PATH=path)
    env.pop(B.BIEN_DA_DOI, None)
    dau = "import sys; sys.path.insert(0, %r)\n" % str(skill_scripts)
    p = subprocess.run([str(py), "-B", "-c", dau + ma], capture_output=True, timeout=300, env=env, cwd=str(cwd))
    return p.returncode, p.stdout.decode("utf-8", errors="replace") + p.stderr.decode("utf-8", errors="replace")


@kiem("V1", "Tìm mlx_whisper trong python đang chạy và .venv của dự án dù PATH không có")
def v1(td):
    da = td / "v1" / "du-an"
    da.mkdir(parents=True)
    v = venv_gia(da)
    ten = "mlx_whisper.exe" if os.name == "nt" else "mlx_whisper"
    lenh = v / B.THU_MUC_LENH / ten
    lenh.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    lenh.chmod(0o755)
    trong = str(td / "v1" / "khong-co")
    ma = "import boc_loi; print(boc_loi.tim_mlx_whisper())"
    vpy = v / B.THU_MUC_LENH / ("python.exe" if os.name == "nt" else "python")
    for mo_ta, py, cwd in (("python của .venv, không kích hoạt", vpy, td), ("python khác, đứng trong dự án", sys.executable, da)):
        rc, out = chay_python(py, ma, cwd, trong)
        can(rc == 0 and out.strip().lower().endswith(os.path.join(".venv", B.THU_MUC_LENH, ten).lower()), "%s: %s" % (mo_ta, out[-300:]))
    # skill cài vào dự án (.agents/skills), lệnh chạy từ thư mục ngoài dự án
    skill = da / ".agents" / "skills" / "video-transcribe" / "scripts"
    shutil.copytree(SC, skill)
    # chỉ hỏi danh sách .venv: python đang chạy bộ kiểm có thể có sẵn mlx_whisper và được ưu tiên
    rc, out = chay_python(sys.executable, "import boc_loi; print(boc_loi.venv_du_an())", td, trong, skill)
    can(rc == 0 and str(v.resolve()) in out, "skill trong .agents/skills: %s" % out[-300:])


@kiem("V2", "faster-whisper nằm trong .venv dự án: lệnh tự chạy lại bằng python của .venv (đường Windows, Linux, Mac Intel)")
def v2(td):
    da = td / "v2" / "du-an"
    da.mkdir(parents=True)
    v = venv_gia(da)
    site = next(v.glob("Lib/site-packages" if os.name == "nt" else "lib/python*/site-packages"))
    (site / "faster_whisper").mkdir()
    (site / "faster_whisper" / "__init__.py").write_text("", encoding="utf-8")
    try:
        import faster_whisper  # noqa: F401
        raise BoQua("python đang chạy đã có faster-whisper")
    except ImportError:
        pass
    ma = "import boc_loi, sys; sys.argv = [%r, '-c-thu']; print('CHON', boc_loi.chon_may('faster'))" % str(td / "v2" / "in.py")
    (td / "v2" / "in.py").write_text("import sys; print('DA CHAY BANG', sys.prefix)\n", encoding="utf-8")
    rc, out = chay_python(sys.executable, ma, da, os.environ.get("PATH", ""))
    can(rc == 0 and "DA CHAY BANG" in out and str(v.resolve()) in out, "không chạy lại bằng python của .venv: %s" % out[-300:])


@kiem("H1", "Chạy xong không để lại __pycache__ trong thư mục skill")
def h1(td):
    rac = [str(p) for p in GOC.rglob("__pycache__")] + [str(p) for p in GOC.rglob("*.pyc")]
    can(not rac, "còn rác bytecode: %s" % rac[:3])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None)
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm để xem")
    ap.add_argument("--mo-hinh-nho", default=None, help="model bóc lần đầu khi thử")
    ap.add_argument("--mo-hinh-lon", default=None, help="model soát lại khi thử")
    a = ap.parse_args()
    S["engine"] = chon_engine()
    S["nho"] = a.mo_hinh_nho or ("mlx-community/whisper-tiny" if S["engine"] == "mlx" else "tiny")
    S["lon"] = a.mo_hinh_lon or ("mlx-community/whisper-large-v3-turbo" if S["engine"] == "mlx" else "small")
    td = Path(tempfile.mkdtemp(prefix="kiem-boc-loi-"))
    print("video-transcribe: bộ kiểm trên %s (%s). Bộ nhận giọng: %s. Model bóc: %s; model soát lại: %s." % (HE, platform.machine(), S["engine"] or "CHƯA CÓ", S["nho"], S["lon"]), flush=True)
    dem = {"ĐẠT": 0, "CHƯA ĐẠT": 0, "BỎ QUA": 0}
    chi_tiet = []
    for ma, ten, f in KET_QUA:
        t0 = time.time()
        try:
            f(td)
            kq, ly = "ĐẠT", ""
        except BoQua as e:
            kq, ly = "BỎ QUA", str(e)
        except Hong as e:
            kq, ly = "CHƯA ĐẠT", str(e)
        except Exception as e:  # noqa: BLE001
            kq, ly = "CHƯA ĐẠT", "lỗi bất ngờ %s: %s" % (type(e).__name__, e)
        dem[kq] += 1
        nhan = {"ĐẠT": "ĐẠT      ", "CHƯA ĐẠT": "CHƯA ĐẠT ", "BỎ QUA": "BỎ QUA   "}[kq]
        print("%s %s %s%s  (%.0f giây)" % (nhan, ma, ten, (": " + ly) if ly else "", time.time() - t0), flush=True)
        chi_tiet.append({"ma": ma, "ten": ten, "ket_qua": kq, "ly_do": ly, "he_dieu_hanh": HE})
    if not a.giu:
        shutil.rmtree(td, ignore_errors=True)
    else:
        print("Giữ thư mục tạm:", td)
    print("KẾT QUẢ: %d ĐẠT, %d CHƯA ĐẠT, %d BỎ QUA" % (dem["ĐẠT"], dem["CHƯA ĐẠT"], dem["BỎ QUA"]))
    if a.json:
        Path(a.json).write_text(json.dumps(chi_tiet, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if dem["CHƯA ĐẠT"] else 0


if __name__ == "__main__":
    sys.exit(main())
