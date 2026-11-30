#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bộ kiểm của lay-luot-tim-tu-khoa. Một lệnh: python kiem/kiem.py  (Mac: python3).
Chạy THẬT các lệnh của skill trên dữ liệu GIẢ do mã sinh ra (kiem/sinh_du_lieu.py, có đáp án biết trước), với một máy chủ
Google Ads API GIẢ chạy trên máy (127.0.0.1). Không gọi mạng ngoài, không đăng nhập Google, không cần khoá thật.

  L1-L2  hồi quy phần cơ bản (gộp biến thể trên tệp mẫu; cột đặt tên theo ý người dùng)
  P1     chạy 5.000 từ khoá qua API: chia lô, sổ tiến độ, gộp trên toàn bộ (đo thời gian và bộ nhớ)
  P2     đứt thì chạy tiếp: lô lỗi, 429 có Retry-After, tắt tiến trình giữa chừng, lô xong không gọi lại
  P3     xuất kế hoạch bài: luật ưu tiên, gom từ phụ, bảo toàn tổng (đáp án tính tay)
  P4     đường không cần API: chia lô, nhận và gộp tệp CSV Keyword Planner (EN/VI, UTF-16/UTF-8), báo lô thiếu
  S1     hai lệnh chạy cùng lúc không làm hỏng sổ
  K1     khoá giả không lọt ra màn hình, sổ, tệp kết quả
  B1     dữ liệu và cấu hình sai bị báo đúng
  M1     các phép kiểm trên bắt được bản lỗi (chèn lỗi vào bản chép rồi xem có trượt)
  C1     chạy KHÔNG kèm -B xong không có __pycache__ trong thư mục skill

Tuỳ chọn: --json <tệp> ghi kết quả từng mã; --giu giữ thư mục tạm; --chi P1,P3 chỉ chạy các mã nêu."""
import sys
sys.dont_write_bytecode = True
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
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import traceback
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "kiem"))
import sinh_du_lieu as S  # noqa: E402
from may_chu_gia import MayChuAdsGia  # noqa: E402

SC = GOC / "scripts"
VD = GOC / "vi-du"
TMP = None
KHACH = "1234567890"
def _chu(n):
    """Chuỗi chữ cái ngẫu nhiên (không có chữ số, để máy che dãy số dài không vô tình che hộ khoá giả)."""
    return "".join(secrets.choice("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(n))


CR = {"dev": "DEV" + _chu(20), "cid": "CID" + _chu(20) + ".apps.example", "csec": "SEC" + _chu(20), "rtok": "RT" + _chu(24)}
DO = {}          # số đo thật để in cùng dòng kết quả
CACHE = {}       # kết quả dùng chung giữa các mã (P1 -> P3, K1)


class Loi(Exception):
    pass


def kiem(dk, thong_bao):
    if not dk:
        raise Loi(thong_bao)


def thu_muc(ten):
    d = Path(TMP) / ten
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- tiện ích chạy lệnh
def moi_truong(srv=None, home=None, **them):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GOOGLE_ADS_", "GOOGLE_OAUTH"))}
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"})
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        env.pop(k, None)
    h = str(home or thu_muc("home"))
    env["HOME"] = env["USERPROFILE"] = h
    if srv is not None:
        env.update({"GOOGLE_ADS_DEVELOPER_TOKEN": CR["dev"], "GOOGLE_ADS_CLIENT_ID": CR["cid"], "GOOGLE_ADS_CLIENT_SECRET": CR["csec"],
                    "GOOGLE_ADS_REFRESH_TOKEN": CR["rtok"], "GOOGLE_ADS_CUSTOMER_ID": KHACH,
                    "GOOGLE_ADS_API_BASE": srv.url, "GOOGLE_OAUTH_TOKEN_URL": srv.url_token})
    env.update({k: str(v) for k, v in them.items()})
    return env


def chay_py(script, args, env, timeout=180, cwd=None, bo_b=False):
    lenh = [sys.executable] + ([] if bo_b else ["-B"]) + [str(script)] + [str(x) for x in args]
    return subprocess.run(lenh, env=env, cwd=str(cwd or TMP), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def tach_lenh(dong):
    """Tách dòng lệnh máy in ra ('python3 -B "đường dẫn" chay ...') thành list tham số, thay trình Python bằng bản đang chạy."""
    toks = [t[1:-1] if t.startswith('"') and t.endswith('"') else t for t in re.findall(r'"[^"]*"|\S+', dong)]
    toks[0] = sys.executable
    return toks


def lenh_buoc_tiep(stdout, chua=None):
    """Lấy lệnh sau 'Bước tiếp' (cùng dòng hoặc dòng thụt vào ngay sau) chứa chuỗi `chua`."""
    dong = stdout.splitlines()
    for i, d in enumerate(dong):
        if d.startswith("Bước tiếp") or d.startswith("Lệnh"):
            for x in [d.split(":", 1)[-1].strip()] + [y.strip() for y in dong[i + 1:i + 3]]:
                if re.match(r"^(python3?|py)\b", x) and (chua is None or chua in x):
                    return x
    return None


def chay_lenh_in(dong_lenh, env, timeout=180):
    return subprocess.run(tach_lenh(dong_lenh), env=env, cwd=str(TMP), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def ghi_tu(duong, ds):
    Path(duong).write_text("\n".join(ds) + "\n", encoding="utf-8")


def doc_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def doc_so(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def mk_srv(d, **kw):
    return MayChuAdsGia(d, KHACH, CR["dev"], CR["cid"], CR["csec"], CR["rtok"], **kw)


def lo_dau(d, k, co):
    """Từ đầu tiên của lô thứ k (1..)."""
    return d.ds_vao[(k - 1) * co]


def lo_tu(d, k, co):
    return d.ds_vao[(k - 1) * co:k * co]


def so_voi_dap_an(nhom_csv, d):
    rows = doc_csv(nhom_csv)
    co = {S.bo_dau(r["dai_dien"]): int(r["luot_tim_khu_trung"]) for r in rows}
    kiem(len(rows) == len(co), "nhom.csv có hai nhóm trùng khoá")
    sai = [(k, co.get(k), t) for k, (t, _) in d.nhom.items() if co.get(k) != t]
    kiem(not sai, f"{len(sai)} nhóm sai so với đáp án, ví dụ {sai[:3]}")
    kiem(set(co) == set(d.nhom), f"số nhóm {len(co)} khác đáp án {len(d.nhom)}")
    kiem(sum(co.values()) == d.tong_khu_trung, "tổng khử trùng khác đáp án")


CAU_DAU = ("nhóm có từ 2 cách viết có dấu khác nhau: thường là gõ sai dấu của cùng một từ, đôi khi là hai từ khác nghĩa bị gộp; "
           "hãy xem lại các nhóm này trước khi viết bài")


def kiem_cau_dau(nhom_csv, ra, ten, so_toi_thieu=1):
    """Khối in phải có đúng câu chuẩn và đúng số nhóm có nhieu_dang_co_dau = 1 (đếm độc lập từ nhom.csv)."""
    n = sum(1 for x in doc_csv(nhom_csv) if x.get("nhieu_dang_co_dau") == "1")
    kiem(n >= so_toi_thieu, f"{ten}: dữ liệu thử không có nhóm nhiều dạng có dấu để kiểm ({n})")
    dong = f"Cần xem lại: {n:,}".replace(",", ".") + " " + CAU_DAU + "."
    kiem(dong in ra, f"{ten}: khối in thiếu dòng '{dong[:60]}...' (số nhóm nhiều dạng có dấu {n})")
    kiem("ghép nhầm hai từ khác nghĩa" not in ra, f"{ten}: còn câu cũ 'ghép nhầm hai từ khác nghĩa'")
    return n


def doc_tien_do_cho(p, dieu_kien, han=60):
    t0 = time.time()
    while time.time() - t0 < han:
        try:
            so = json.loads(Path(p).read_text(encoding="utf-8"))
            if dieu_kien(so):
                return so
        except (OSError, ValueError):
            pass
        time.sleep(0.1)
    raise Loi("chờ sổ tiến độ quá hạn")


# ---------------------------------------------------------------- L1, L2: hồi quy phần cơ bản
MAU_NHOM = {"ban hoc go": 6120, "gia ban hoc go": 2220, "ban hoc thong minh": 2400, "cach chon ban hoc cho be": 1050,
            "ghe cong thai hoc": 11200, "ghe cong thai hoc loai nao tot": 1000, "mua ghe cong thai hoc o dau": 260,
            "ke sach go": 4190, "thiet ke phong ngu": 1600, "ke sach lam giau": 110}


def kt_co_ban_gop(sc):
    out = thu_muc("l1")
    r = chay_py(Path(sc) / "gop_bien_the.py", [VD / "keyword-stats-mau.csv", "--ra", out / "nhom.csv", "--chi-tiet", out / "ct.csv",
                                                "--y-dinh", VD / "y-dinh.json"], moi_truong())
    kiem(r.returncode == 0, f"gop_bien_the.py thoát {r.returncode}: {r.stderr[-200:]}")
    kiem("39,550" in r.stdout and "30,150" in r.stdout, "không in 39,550 (cộng hết) và 30,150 (gộp đúng): " + r.stdout[:300])
    co = {S.bo_dau(x["dai_dien"]): int(x["luot_tim_khu_trung"]) for x in doc_csv(out / "nhom.csv")}
    kiem(co == MAU_NHOM, f"các nhóm khác đáp án tính tay: {co}")
    y = {S.bo_dau(x["dai_dien"]): x["y_dinh"] for x in doc_csv(out / "nhom.csv")}
    kiem(y["gia ban hoc go"] == "mua-ngay" and y["cach chon ban hoc cho be"] == "tim-hieu" and y["ghe cong thai hoc loai nao tot"] == "so-sanh-danh-gia",
         f"ý định sai: {y}")


def kt_co_ban_cot(sc):
    out = thu_muc("l2")
    tep = out / "tu-nguoi-dung.csv"
    tep.write_bytes(b"\xef\xbb\xbf" + "Từ tìm\tLượt mỗi tháng\r\nbàn học gỗ\t100\r\nban hoc go\t100\r\nban hoc go ben\t50\r\nbàn học gổ\t30\r\n".encode("utf-8"))
    r = chay_py(Path(sc) / "gop_bien_the.py", [tep, "--ra", out / "n.csv", "--cot-tu", "Từ tìm", "--cot-luot", "Lượt mỗi tháng"], moi_truong())
    kiem(r.returncode == 0, f"thoát {r.returncode}: {r.stdout[-200:]} {r.stderr[-200:]}")
    rows = doc_csv(out / "n.csv")
    co = {S.bo_dau(x["dai_dien"]): int(x["luot_tim_khu_trung"]) for x in rows}
    kiem(co == {"ban hoc go": 130, "ban hoc go ben": 50}, f"gộp sai: {co}")
    r2 = chay_py(Path(sc) / "gop_bien_the.py", [tep, "--ra", out / "n2.csv"], moi_truong())
    kiem(r2.returncode != 0 and "Không" in (r2.stdout + r2.stderr), "cột lạ phải bị báo, không được lặng lẽ đoán")
    # hai cách viết chỉ khác số dấu cách KHÔNG phải "nhiều dạng có dấu"; gõ sai dấu thật thì có
    tep2 = out / "dau-cach.csv"
    tep2.write_bytes("Keyword,Avg. monthly searches\nghế  sofa,1000\nghế sofa,1000\nghe sofa,1000\ntủ gỗ,500\ntủ gổ,500\ntu go,500\n".encode("utf-8"))
    r4 = chay_py(Path(sc) / "gop_bien_the.py", [tep2, "--ra", out / "n4.csv"], moi_truong())
    kiem(r4.returncode == 0, f"thoát {r4.returncode}: {r4.stderr[-200:]}")
    co4 = {S.bo_dau(x["dai_dien"]).replace("  ", " "): int(x["nhieu_dang_co_dau"]) for x in doc_csv(out / "n4.csv")}
    kiem(co4 == {"ghe sofa": 0, "tu go": 1}, f"cột nhieu_dang_co_dau sai (khác số dấu cách không tính, sai dấu thì tính): {co4}")
    r3 = chay_py(Path(sc) / "kwp_api.py", ["--help"], moi_truong())
    kiem(r3.returncode == 0 and "y-tuong" in r3.stdout, "kwp_api.py --help lỗi")


# ---------------------------------------------------------------- P1: 5.000 từ khoá qua API
def kt_gop_dung(sc, n=600, lo=150):
    """Chạy qua API giả với n từ, so từng nhóm với đáp án. Dùng cho P1 (bản nhỏ), M1."""
    d = S.sinh(n, seed=7)
    srv = mk_srv(d)
    try:
        tm = thu_muc(f"gd-{secrets.token_hex(3)}")
        ghi_tu(tm / "tu.txt", d.ds_vao)
        r = chay_py(Path(sc) / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", lo, "--nghi-giua-lo", 0],
                    moi_truong(srv))
        kiem(r.returncode == 0, f"kwp_lo.py thoát {r.returncode}: {r.stdout[-300:]} {r.stderr[-300:]}")
        so_voi_dap_an(tm / "o" / "nhom.csv", d)
    finally:
        srv.dung()


def kt_p1():
    d = S.sinh(5000)
    CACHE["d5000"] = d
    srv = mk_srv(d)
    try:
        tm = thu_muc("p1")
        ghi_tu(tm / "tu-khoa.txt", d.ds_vao)
        env = moi_truong(srv)
        r0 = chay_py(SC / "kwp_lo.py", ["uoc-tinh", tm / "tu-khoa.txt"], env)
        kiem(r0.returncode == 0 and "5.000 từ khoá" in r0.stdout and "5 lô" in r0.stdout, "uoc-tinh sai: " + r0.stdout[:300])
        kiem(not (tm / "o").exists(), "uoc-tinh không được tạo thư mục kết quả")
        t0 = time.time()
        r = chay_py(SC / "kwp_lo.py", ["chay", tm / "tu-khoa.txt", "--ra-thu-muc", tm / "o", "--nghi-giua-lo", 0], env, timeout=600)
        giay = time.time() - t0
        kiem(r.returncode == 0, f"thoát {r.returncode}: {r.stdout[-400:]} {r.stderr[-400:]}")
        so = doc_so(tm / "o" / "tien-do.json")
        kiem(len(so["lo"]) == 5 and all(v["trang_thai"] == "xong" for v in so["lo"].values()), "sổ tiến độ không đủ 5 lô xong")
        ok = srv.da_goi_ok()
        kiem(len(ok) == 5000 and set(ok.values()) == {1}, f"mỗi từ phải được hỏi đúng 1 lần: {len(ok)} từ, số lần {set(ok.values())}")
        kiem(srv.so_yeu_cau() == 5, f"phải đúng 5 yêu cầu, thấy {srv.so_yeu_cau()}")
        so_voi_dap_an(tm / "o" / "nhom.csv", d)
        tt = doc_so(tm / "o" / "tom-tat.json")
        kiem(tt["so_nhom"] == d.so_nhom == 3600 and tt["tong_khu_trung"] == d.tong_khu_trung, "tom-tat.json khác đáp án")
        kiem("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in r.stdout and f"{d.so_nhom:,}".replace(",", ".") in r.stdout
             and f"{d.tong_khu_trung:,}".replace(",", ".") in r.stdout, "khối tóm tắt thiếu hoặc sai số")
        n_dau = kiem_cau_dau(tm / "o" / "nhom.csv", r.stdout, "P1")
        kiem(tt.get("so_nhom_nhieu_dang_co_dau") == n_dau, "tom-tat.json thiếu hoặc sai so_nhom_nhieu_dang_co_dau")
        lenh = lenh_buoc_tiep(r.stdout, "ke_hoach_bai.py")
        kiem(lenh and str(tm / "o" / "nhom.csv") in lenh, "dòng Bước tiếp thiếu lệnh làm kế hoạch bài với đường dẫn đầy đủ")
        # luot-tim.csv đọc lại được bằng chính gop_bien_the.py và ra cùng tổng
        r2 = chay_py(SC / "gop_bien_the.py", [tm / "o" / "luot-tim.csv", "--ra", tm / "co-ban.csv"], moi_truong())
        kiem(r2.returncode == 0 and f"{d.tong_khu_trung:,}" in r2.stdout, "gop_bien_the.py đọc luot-tim.csv ra tổng khác: " + r2.stdout[:300])
        # chạy lại khi đã xong: không gọi API
        n_truoc = srv.so_yeu_cau()
        r3 = chay_py(SC / "kwp_lo.py", ["chay", "--ra-thu-muc", tm / "o"], env)
        kiem(r3.returncode == 0 and srv.so_yeu_cau() == n_truoc and "đã xong từ trước" in r3.stdout, "chạy lại khi đã xong vẫn gọi API")
        # cấu hình ở tệp google-ads.yaml ngoài thư mục skill, không có biến môi trường khoá
        d2 = S.sinh(120, seed=3)
        srv2 = mk_srv(d2)
        try:
            ghi_tu(tm / "t2.txt", d2.ds_vao)
            home = thu_muc("home-yaml")
            (tm / "gads.yaml").write_text(
                f"developer_token: {CR['dev']}\nclient_id: {CR['cid']}\nclient_secret: {CR['csec']}\nrefresh_token: {CR['rtok']}\n", encoding="utf-8")
            env2 = moi_truong(None, home, GOOGLE_ADS_CUSTOMER_ID=KHACH, GOOGLE_ADS_API_BASE=srv2.url, GOOGLE_OAUTH_TOKEN_URL=srv2.url_token)
            r4 = chay_py(SC / "kwp_lo.py", ["chay", tm / "t2.txt", "--ra-thu-muc", tm / "o2", "--cau-hinh", tm / "gads.yaml", "--nghi-giua-lo", 0], env2)
            kiem(r4.returncode == 0, f"đọc google-ads.yaml thất bại: {r4.stdout[-200:]} {r4.stderr[-200:]}")
            so_voi_dap_an(tm / "o2" / "nhom.csv", d2)
        finally:
            srv2.dung()
        CACHE["p1_dir"] = tm / "o"
        CACHE["p1_ra"] = (r.stdout, r.stderr)
        DO["P1"] = f"5.000 từ, 5 lô, {tt['thoi_gian_giay']:.1f} giây trong lệnh ({giay:.1f} giây cả tiến trình), bộ nhớ đỉnh {tt['bo_nho_dinh_mb']} MB"
    finally:
        srv.dung()


def kt_cau_dau(sc):
    """Bản nhỏ cho cả 3 khối in: đường API, đường tải tay, kế hoạch bài đều nêu câu chuẩn về nhóm nhiều dạng có dấu và đúng số nhóm."""
    d = S.sinh(600, seed=7)
    srv = mk_srv(d)
    try:
        tm = thu_muc(f"cd-{secrets.token_hex(3)}")
        ghi_tu(tm / "tu.txt", d.ds_vao)
        r = chay_py(Path(sc) / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 150, "--nghi-giua-lo", 0], moi_truong(srv))
        kiem(r.returncode == 0, f"kwp_lo.py thoát {r.returncode}: {r.stdout[-300:]}")
        n = kiem_cau_dau(tm / "o" / "nhom.csv", r.stdout, "đường API")
        kiem(doc_so(tm / "o" / "tom-tat.json").get("so_nhom_nhieu_dang_co_dau") == n, "tom-tat.json (API) thiếu hoặc sai so_nhom_nhieu_dang_co_dau")
    finally:
        srv.dung()
    env = moi_truong()
    t2 = thu_muc(f"cd2-{secrets.token_hex(3)}")
    ghi_tu(t2 / "tu.txt", d.ds_vao)
    r = chay_py(Path(sc) / "lo_thu_cong.py", ["chia", t2 / "tu.txt", "--ra-thu-muc", t2 / "o", "--lo", 300], env)
    kiem(r.returncode == 0, "chia lỗi")
    ghi_nhan(t2 / "o", d, 300, {1: ("a.csv", "en-utf16"), 2: ("b.csv", "vi-utf8-phay")})
    r = chay_py(Path(sc) / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", t2 / "o"], env)
    kiem(r.returncode == 0, f"nhan thoát {r.returncode}: {r.stdout[-300:]}")
    kiem_cau_dau(t2 / "o" / "nhom.csv", r.stdout, "đường tải tay")
    r = chay_py(Path(sc) / "ke_hoach_bai.py", [t2 / "o" / "nhom.csv", "--ra-thu-muc", t2 / "kh"], env)
    kiem(r.returncode == 0, f"ke_hoach_bai thoát {r.returncode}: {r.stdout[-300:]}")
    kiem_cau_dau(t2 / "o" / "nhom.csv", r.stdout, "kế hoạch bài (khối in)")
    kiem_cau_dau(t2 / "o" / "nhom.csv", (t2 / "kh" / "ke-hoach-bai.md").read_text(encoding="utf-8"), "kế hoạch bài (md)")
    kiem(any("thường là gõ sai dấu của cùng một từ" in x["ghi_chu"] for x in doc_csv(t2 / "kh" / "ke-hoach-bai.csv")), "ghi_chu từng bài thiếu câu mới")


# ---------------------------------------------------------------- P2: đứt thì chạy tiếp
def kt_resume(sc, n=600, lo=150):
    """Lô 3 hỏng (500) -> thoát 2, lô khác xong; sửa lỗi, chạy ĐÚNG lệnh in ra -> chỉ lô 3 được hỏi lại."""
    d = S.sinh(n, seed=11)
    hong = {"bat": True}
    dau3 = lo_dau(d, 3, lo)
    srv = mk_srv(d, loi_neu=lambda y: ("http", 500) if hong["bat"] and y["keywords"][0] == dau3 else None)
    try:
        tm = thu_muc(f"rs-{secrets.token_hex(3)}")
        ghi_tu(tm / "tu.txt", d.ds_vao)
        env = moi_truong(srv)
        a = ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", lo, "--nghi-giua-lo", 0, "--cho-dau", 0.02, "--thu-lai", 2, "--vong-lai", 2]
        r = chay_py(Path(sc) / "kwp_lo.py", a, env)
        kiem(r.returncode == 2, f"lần 1 phải thoát 2, thoát {r.returncode}: {r.stdout[-300:]} {r.stderr[-200:]}")
        so = doc_so(tm / "o" / "tien-do.json")
        tt = {k: v["trang_thai"] for k, v in so["lo"].items()}
        kiem(tt == {"1": "xong", "2": "xong", "3": "loi", "4": "xong"}, f"trạng thái lô sau lần 1: {tt}")
        kiem(not (tm / "o" / "nhom.csv").exists(), "chưa đủ lô mà đã ghi nhom.csv (gộp thiếu thì số sai)")
        kiem(srv.so_yeu_cau(dau3) == 4, f"lô hỏng phải được thử 2 lần x 2 vòng = 4, thấy {srv.so_yeu_cau(dau3)}")
        kiem("CHƯA XONG" in r.stdout, "không báo CHƯA XONG")
        lenh = lenh_buoc_tiep(r.stdout, "chay")
        kiem(lenh and str(tm / "o") in lenh and "kwp_lo.py" in lenh, "thiếu dòng Bước tiếp là lệnh chạy lại đầy đủ")
        hong["bat"] = False
        srv.xoa_nhat_ky()
        r2 = chay_lenh_in(lenh, env)
        kiem(r2.returncode == 0, f"chạy lại bằng đúng lệnh máy in thoát {r2.returncode}: {r2.stdout[-300:]} {r2.stderr[-200:]}")
        ok = srv.da_goi_ok()
        kiem(set(ok) == set(lo_tu(d, 3, lo)), "chạy lại phải chỉ hỏi lô 3; thấy hỏi thêm từ của lô khác")
        so_voi_dap_an(tm / "o" / "nhom.csv", d)
    finally:
        srv.dung()


def kt_p2():
    kt_resume(SC, 1200, 300)
    # 429 có Retry-After: máy phải chờ đúng theo đó rồi làm tiếp
    d = S.sinh(600, seed=5)
    dau2 = lo_dau(d, 2, 150)
    dem = {"n": 0}

    def loi429(y):
        if y["keywords"][0] == dau2 and dem["n"] == 0:
            dem["n"] += 1
            return ("http", 429, {"Retry-After": "2"})
    srv = mk_srv(d, loi_neu=loi429)
    try:
        tm = thu_muc("p2-429")
        ghi_tu(tm / "tu.txt", d.ds_vao)
        t0 = time.time()
        r = chay_py(SC / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 150, "--nghi-giua-lo", 0, "--cho-dau", 0.05], moi_truong(srv))
        giay = time.time() - t0
        kiem(r.returncode == 0, f"thoát {r.returncode}: {r.stdout[-300:]}")
        tt = doc_so(tm / "o" / "tom-tat.json")
        kiem(tt["thong_ke_api"]["429"] == 1 and srv.so_yeu_cau(dau2) == 2, f"phải đúng 1 lần 429 và lô 2 được hỏi 2 lần: {tt['thong_ke_api']}")
        kiem(tt["thong_ke_api"]["cho_giay"] >= 2.0 and giay >= 2.0, f"không chờ đủ Retry-After 2 giây (chờ {tt['thong_ke_api']['cho_giay']})")
        so_voi_dap_an(tm / "o" / "nhom.csv", d)
        # tắt máy đúng lúc đã ghi kết quả lô nhưng chưa kịp đánh dấu xong: chạy tiếp (chỉ có --ra-thu-muc) không gọi lại lô đó
        so = doc_so(tm / "o" / "tien-do.json")
        so["lo"]["3"]["trang_thai"] = "cho"
        (tm / "o" / "tien-do.json").write_text(json.dumps(so), encoding="utf-8")
        n0 = srv.so_yeu_cau()
        (tm / "o" / "nhom.csv").unlink()
        r = chay_py(SC / "kwp_lo.py", ["chay", "--ra-thu-muc", tm / "o"], moi_truong(srv))
        kiem(r.returncode == 0 and srv.so_yeu_cau() == n0, f"lô đã có kết quả hợp lệ mà sổ ghi chưa xong thì không được gọi lại: rc={r.returncode}")
        kiem(doc_so(tm / "o" / "tien-do.json")["lo"]["3"]["trang_thai"] == "xong", "sổ phải được sửa lại thành xong")
        so_voi_dap_an(tm / "o" / "nhom.csv", d)
    finally:
        srv.dung()
    # hết hạn token giữa chừng (401) -> làm mới rồi làm tiếp
    d = S.sinh(300, seed=6)
    srv = mk_srv(d, token_het_han_lan_dau=True)
    try:
        tm = thu_muc("p2-401")
        ghi_tu(tm / "tu.txt", d.ds_vao)
        r = chay_py(SC / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 100, "--nghi-giua-lo", 0], moi_truong(srv))
        kiem(r.returncode == 0 and srv.so_token == 2, f"token hết hạn phải được làm mới đúng 1 lần (so_token={srv.so_token}) rc={r.returncode}")
        so_voi_dap_an(tm / "o" / "nhom.csv", d)
    finally:
        srv.dung()
    # tắt tiến trình giữa chừng (kill), sổ còn khoá cũ -> chạy lại làm tiếp
    d = S.sinh(600, seed=9)
    dau3 = lo_dau(d, 3, 150)
    treo = {"bat": True}
    srv = mk_srv(d, loi_neu=lambda y: ("cham", 25) if treo["bat"] and y["keywords"][0] == dau3 else None)
    try:
        tm = thu_muc("p2-kill")
        ghi_tu(tm / "tu.txt", d.ds_vao)
        env = moi_truong(srv)
        a = ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 150, "--nghi-giua-lo", 0]
        p = subprocess.Popen([sys.executable, "-B", str(SC / "kwp_lo.py")] + [str(x) for x in a], env=env, cwd=str(TMP),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            doc_tien_do_cho(tm / "o" / "tien-do.json", lambda s: s["lo"]["1"]["trang_thai"] == "xong" and s["lo"]["2"]["trang_thai"] == "xong", 60)
            t0 = time.time()
            while srv.so_yeu_cau(dau3) < 1 and time.time() - t0 < 30:
                time.sleep(0.05)
            kiem(srv.so_yeu_cau(dau3) >= 1, "tiến trình không tới lô 3")
        finally:
            p.kill()
            p.wait()
        kiem((tm / "o" / "dang-chay.khoa").exists(), "bản kiểm không dựng được tình huống khoá cũ sau khi kill")
        treo["bat"] = False
        r = chay_py(SC / "kwp_lo.py", a, env)
        kiem(r.returncode == 0, f"chạy lại sau kill thoát {r.returncode}: {r.stdout[-300:]}")
        d1, d2_, d4 = (lo_dau(d, k, 150) for k in (1, 2, 4))
        kiem(srv.so_yeu_cau(d1) == 1 and srv.so_yeu_cau(d2_) == 1 and srv.so_yeu_cau(d4) == 1 and srv.so_yeu_cau(dau3) == 2,
             f"số lần hỏi theo lô 1..4: {[srv.so_yeu_cau(lo_dau(d, k, 150)) for k in (1, 2, 3, 4)]} (mong đợi 1,1,2,1)")
        so_voi_dap_an(tm / "o" / "nhom.csv", d)
    finally:
        srv.dung()


# ---------------------------------------------------------------- P3: kế hoạch bài
NHOM_TAY = [  # (nhóm, từ khoá, lượt, ý định)
    (1, "bàn học", 1000, "khac"), (2, "bàn học gỗ", 500, "khac"), (3, "giá bàn học gỗ", 400, "mua-ngay"),
    (4, "bàn học gỗ cho bé", 300, "khac"), (5, "ghế xoay", 800, "khac"), (6, "mua ghế xoay", 700, "mua-ngay"),
    (7, "cách chọn ghế xoay", 600, "tim-hieu"), (8, "ghế xoay tốt nhất", 200, "so-sanh-danh-gia"), (9, "đèn bàn", 0, "khac"),
    (10, "tủ", 50, "khac"), (11, "tủ giày", 40, "khac"), (12, "bàn học gỗ sồi", 100, "khac"), (13, "giá bàn học", 150, "mua-ngay"),
    (14, "kệ sách", 300, "khac"), (15, "tủ bếp", 300, "khac")]
# đáp án tính tay: (từ khoá chính, tổng, ý định, điểm, số từ phụ)
DAP_AN_TAY = [("bàn học", 1900, "khac", 1140, 3), ("mua ghế xoay", 700, "mua-ngay", 1050, 0), ("giá bàn học", 550, "mua-ngay", 825, 1),
              ("cách chọn ghế xoay", 600, "tim-hieu", 600, 0), ("ghế xoay", 800, "khac", 480, 0), ("ghế xoay tốt nhất", 200, "so-sanh-danh-gia", 240, 0),
              ("kệ sách", 300, "khac", 180, 0), ("tủ bếp", 300, "khac", 180, 0), ("tủ", 50, "khac", 30, 0), ("tủ giày", 40, "khac", 24, 0)]


def ghi_nhom_tay(p):
    cot = ["nhom", "dai_dien", "luot_tim_khu_trung", "so_bien_the", "so_dong_trung_so", "cac_bien_the", "cac_so", "nhieu_dang_co_dau", "y_dinh"]
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cot)
        for n, tu, luot, y in NHOM_TAY:
            w.writerow([n, tu, luot, 1, 0, tu, luot, 0, y])


def kt_ke_hoach_tay(sc):
    tm = thu_muc(f"kh-{secrets.token_hex(3)}")
    ghi_nhom_tay(tm / "nhom.csv")
    r = chay_py(Path(sc) / "ke_hoach_bai.py", [tm / "nhom.csv", "--ra-thu-muc", tm / "kh"], moi_truong())
    kiem(r.returncode == 0, f"thoát {r.returncode}: {r.stdout[-300:]} {r.stderr[-300:]}")
    rows = doc_csv(tm / "kh" / "ke-hoach-bai.csv")
    got = [(x["tu_khoa_chinh"], int(x["tong_luot_tim"]), x["y_dinh"], float(x["diem_uu_tien"]), int(x["so_tu_phu"])) for x in rows]
    kiem(got == DAP_AN_TAY, f"kế hoạch khác đáp án tính tay:\n  máy: {got}\n  tay: {DAP_AN_TAY}")
    kiem([int(x["thu_tu_uu_tien"]) for x in rows] == list(range(1, len(rows) + 1)), "thứ tự ưu tiên không liên tục 1..n")
    ct = doc_csv(tm / "kh" / "ke-hoach-chi-tiet.csv")
    bo = [x for x in ct if x["vai_tro"] == "bo"]
    kiem([x["tu_khoa"] for x in bo] == ["đèn bàn"], "nhóm 0 lượt phải được liệt kê là bỏ")
    gom = sorted(x["tu_khoa"] for x in ct if x["ma_bai"] == rows[0]["ma_bai"])
    kiem(gom == sorted(["bàn học", "bàn học gỗ", "bàn học gỗ cho bé", "bàn học gỗ sồi"]), f"bài 1 gom sai: {gom}")
    kiem(rows[2]["tu_phu"] == "giá bàn học gỗ", "bài 'giá bàn học' phải có từ phụ 'giá bàn học gỗ' (cùng ý định mua-ngay)")
    return tm


def kt_p3():
    tm = kt_ke_hoach_tay(SC)
    # luật đổi được: hạ hệ số mua-ngay thì đổi thứ tự
    (tm / "luat.json").write_text(json.dumps({"he_so_y_dinh": {"mua-ngay": 0.1}}), encoding="utf-8")
    r = chay_py(SC / "ke_hoach_bai.py", [tm / "nhom.csv", "--ra-thu-muc", tm / "kh2", "--luat", tm / "luat.json"], moi_truong())
    kiem(r.returncode == 0, "chạy với --luat lỗi")
    th = [x["tu_khoa_chinh"] for x in doc_csv(tm / "kh2" / "ke-hoach-bai.csv")]
    kiem(th == ["bàn học", "cách chọn ghế xoay", "ghế xoay", "ghế xoay tốt nhất", "kệ sách", "tủ bếp", "mua ghế xoay", "giá bàn học", "tủ", "tủ giày"],
         f"thứ tự sau khi đổi luật sai: {th}")
    r = chay_py(SC / "ke_hoach_bai.py", [tm / "nhom.csv", "--ra-thu-muc", tm / "kh3", "--khong-gom"], moi_truong())
    kiem(r.returncode == 0, "--khong-gom lỗi")
    rows = doc_csv(tm / "kh3" / "ke-hoach-bai.csv")
    kiem(len(rows) == 14 and sum(int(x["tong_luot_tim"]) for x in rows) == sum(n[2] for n in NHOM_TAY), "--khong-gom: phải 14 bài, mỗi nhóm một bài, bảo toàn tổng")
    # bản lớn: nhom.csv của P1 (3.600 nhóm). Kiểm bất biến độc lập, không dựa vào mã của skill.
    if "p1_dir" not in CACHE:
        kt_p1()
    nh = CACHE.get("p1_dir")
    kiem(nh is not None and (nh / "nhom.csv").exists(), "thiếu kết quả P1 để làm bản lớn")
    t0 = time.time()
    r = chay_py(SC / "ke_hoach_bai.py", [nh / "nhom.csv", "--ra-thu-muc", nh / "ke-hoach"], moi_truong())
    giay = time.time() - t0
    kiem(r.returncode == 0, f"bản lớn thoát {r.returncode}: {r.stdout[-300:]} {r.stderr[-300:]}")
    nhom = {x["nhom"]: x for x in doc_csv(nh / "nhom.csv")}
    luot = {k: int(v["luot_tim_khu_trung"]) for k, v in nhom.items()}
    kh = doc_csv(nh / "ke-hoach" / "ke-hoach-bai.csv")
    ct = doc_csv(nh / "ke-hoach" / "ke-hoach-chi-tiet.csv")
    giu = {k for k, v in luot.items() if v >= 1}
    trong = [x["nhom"] for x in ct if x["vai_tro"] != "bo"]
    kiem(len(trong) == len(set(trong)) == len(giu) and set(trong) == giu, "mỗi nhóm có lượt tìm phải vào đúng một bài")
    kiem(sum(int(x["tong_luot_tim"]) for x in kh) == sum(luot[k] for k in giu), "tổng lượt tìm trong kế hoạch khác đầu vào")
    he = {"mua-ngay": 1.5, "so-sanh-danh-gia": 1.2, "tim-hieu": 1.0, "khac": 0.6}
    diem = [float(x["diem_uu_tien"]) for x in kh]
    kiem(all(abs(float(x["diem_uu_tien"]) - round(int(x["tong_luot_tim"]) * he[x["y_dinh"]], 1)) < 0.06 for x in kh), "điểm không bằng tổng x hệ số")
    kiem(all(diem[i] >= diem[i + 1] for i in range(len(diem) - 1)), "điểm không giảm dần")
    kiem([int(x["thu_tu_uu_tien"]) for x in kh] == list(range(1, len(kh) + 1)), "thứ tự ưu tiên không liên tục")
    # từ phụ: cụm gốc nằm trọn trong cụm con, cùng ý định; và không còn bài gốc nào lẽ ra phải gom
    tu = {x["nhom"]: nhom[x["nhom"]]["dai_dien"] for x in ct}
    y = {x["nhom"]: x["y_dinh"] for x in ct}
    goc_cua = {x["ma_bai"]: x["nhom"] for x in ct if x["vai_tro"] == "chinh"}

    def tu_khoa_bd(g):
        return tuple(S.bo_dau(tu[g]).split())

    def la_con(con, cha):
        return any(con[i:i + len(cha)] == cha for i in range(len(con) - len(cha) + 1))
    for x in ct:
        if x["vai_tro"] == "phu":
            g = goc_cua[x["ma_bai"]]
            kiem(y[x["nhom"]] == y[g] and la_con(tu_khoa_bd(x["nhom"]), tu_khoa_bd(g)) and len(tu_khoa_bd(g)) >= 2, f"từ phụ '{tu[x['nhom']]}' không hợp luật với bài '{tu[g]}'")
    khoa_ca = {(tu_khoa_bd(x["nhom"]), y[x["nhom"]]) for x in ct if x["vai_tro"] != "bo"}
    sot = 0
    for g in goc_cua.values():
        k = tu_khoa_bd(g)
        for do_dai in range(2, len(k)):
            for i in range(len(k) - do_dai + 1):
                if (k[i:i + do_dai], y[g]) in khoa_ca:
                    sot += 1
    kiem(sot == 0, f"{sot} bài gốc lẽ ra phải gom vào bài khác")
    kiem("Kiểm bảo toàn" in r.stdout and "ĐÚNG" in r.stdout.split("Kiểm bảo toàn", 1)[1][:200], "khối tóm tắt thiếu dòng kiểm bảo toàn")
    kiem_cau_dau(nh / "nhom.csv", r.stdout, "P3 khối in")
    kiem_cau_dau(nh / "nhom.csv", (nh / "ke-hoach" / "ke-hoach-bai.md").read_text(encoding="utf-8"), "P3 ke-hoach-bai.md")
    kiem(any("thường là gõ sai dấu của cùng một từ" in x["ghi_chu"] for x in kh), "cột ghi_chu của bài có nhóm nhiều dạng có dấu phải dùng câu mới")
    r = chay_py(SC / "ke_hoach_bai.py", [VD / "nhom-mau.csv", "--ra-thu-muc", tm / "kh-mau"], moi_truong())
    kiem(r.returncode == 0 and "ĐÚNG" in r.stdout.split("Kiểm bảo toàn", 1)[-1][:200] and (tm / "kh-mau" / "ke-hoach-bai.csv").exists(),
         "ke_hoach_bai.py trên vi-du/nhom-mau.csv lỗi: " + r.stdout[-300:])
    DO["P3"] = f"{len(nhom):,} nhóm thành {len(kh):,} bài".replace(",", ".") + f", {giay:.1f} giây cả tiến trình"


# ---------------------------------------------------------------- P4: đường không cần API
def ghi_nhan(tm, d, co_lo, ten_kieu):
    """ten_kieu: {số lô: (tên tệp, kiểu xuất)}"""
    for k, (ten, kieu) in ten_kieu.items():
        (tm / "nhan" / ten).write_bytes(S.xuat_kp(lo_tu(d, k, co_lo), d, kieu))


def kt_thieu_lo(sc):
    """3 lô nhỏ; chỉ nộp 2 lô -> nhan thoát 2, không ghi nhom.csv; nộp đủ -> thoát 0 và đúng đáp án."""
    d = S.sinh(300, seed=21)
    tm = thu_muc(f"tl-{secrets.token_hex(3)}")
    ghi_tu(tm / "tu.txt", d.ds_vao)
    env = moi_truong()
    r = chay_py(Path(sc) / "lo_thu_cong.py", ["chia", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 100], env)
    kiem(r.returncode == 0, f"chia thoát {r.returncode}: {r.stdout[-200:]} {r.stderr[-200:]}")
    ghi_nhan(tm / "o", d, 100, {1: ("a.csv", "en-utf16"), 3: ("b.csv", "vi-utf8-phay")})
    r = chay_py(Path(sc) / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "o"], env)
    kiem(r.returncode == 2, f"thiếu lô 2 mà nhan thoát {r.returncode}: {r.stdout[-300:]}")
    kiem("lô 2" in r.stdout and "CHƯA GỘP" in r.stdout, "không nêu lô 2 còn thiếu")
    kiem(not (tm / "o" / "nhom.csv").exists(), "thiếu lô mà vẫn ghi nhom.csv")
    # người dùng cho phép bỏ lô 2: khối in phải nêu ĐỦ danh sách, đã có, còn thiếu; kế hoạch bài phải nhắc lại phần thiếu
    r = chay_py(Path(sc) / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "o", "--cho-phep-thieu"], env)
    kiem(r.returncode == 0, f"--cho-phep-thieu thoát {r.returncode}: {r.stdout[-300:]}")
    ds2 = lo_tu(d, 2, 100)
    dau = f"Danh sách: 300 từ; đã có lượt tìm: 200 từ (2/3 lô); CÒN THIẾU: {len(ds2)} từ ở lô 2 (lo/lo-002.txt)"
    kiem(dau in r.stdout, f"khối thiếu lô phải có câu '{dau}': " + r.stdout[-900:])
    tt = doc_so(tm / "o" / "tom-tat.json")
    kiem(tt["so_tu_danh_sach"] == 300 and tt["so_tu_thieu"] == len(ds2) and tt["lo_thieu"] == [2], f"tom-tat.json thiếu số: {tt}")
    r = chay_py(Path(sc) / "ke_hoach_bai.py", [tm / "o" / "nhom.csv", "--ra-thu-muc", tm / "kh"], env)
    cau = f"kế hoạch này còn thiếu {len(ds2)} từ của lô 2"
    kiem(r.returncode == 0 and cau in r.stdout, f"kế hoạch bài phải nhắc '{cau}': " + r.stdout[-600:])
    kiem(cau in (tm / "kh" / "ke-hoach-bai.md").read_text(encoding="utf-8"), "ke-hoach-bai.md phải nhắc phần thiếu")
    ghi_nhan(tm / "o", d, 100, {2: ("c.csv", "vi-utf16")})
    r = chay_py(Path(sc) / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "o"], env)
    kiem(r.returncode == 0, f"đủ lô mà nhan thoát {r.returncode}: {r.stdout[-300:]}")
    kiem("CÒN THIẾU" not in r.stdout and "Danh sách: 300 từ; đã có lượt tìm: 300 từ (3/3 lô)" in r.stdout, "đủ lô thì không được còn dòng THIẾU")
    so_voi_dap_an(tm / "o" / "nhom.csv", d)
    r = chay_py(Path(sc) / "ke_hoach_bai.py", [tm / "o" / "nhom.csv", "--ra-thu-muc", tm / "kh2"], env)
    kiem(r.returncode == 0 and "còn thiếu" not in r.stdout, "đủ lô thì kế hoạch bài không được nhắc thiếu")


def kt_tep_la(sc):
    """Tệp lạ + lô thiếu + tệp trùng cùng lúc: MỘT lần dừng phải nêu đủ; lối đi --bo-qua không buộc dời tệp."""
    d = S.sinh(300, seed=22)
    tm = thu_muc(f"tla-{secrets.token_hex(3)}")
    ghi_tu(tm / "tu.txt", d.ds_vao)
    env = moi_truong()
    chay_py(Path(sc) / "lo_thu_cong.py", ["chia", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 100], env)
    nh = tm / "o" / "nhan"
    ghi_nhan(tm / "o", d, 100, {1: ("a.csv", "en-utf16"), 3: ("c.csv", "vi-utf8-phay")})
    shutil.copy(nh / "a.csv", nh / "a-chep-lai.csv")
    la = "Tên khách,Thành phố\nAn,Hà Nội\n"
    (nh / "danh-sach-khach.csv").write_text(la, encoding="utf-8")
    r = chay_py(Path(sc) / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "o"], env)
    o = r.stdout
    kiem(r.returncode == 1, f"tệp lạ phải thoát 1: {r.returncode}")
    kiem(not (tm / "o" / "nhom.csv").exists(), "có tệp lạ mà vẫn ghi kết quả")
    tong = o.split("TỔNG HỢP VẤN ĐỀ", 1)[-1]
    kiem("danh-sach-khach.csv" in tong and "lô 2 (100 từ, tệp lô" in tong and "dòng trùng giữa các tệp" in tong and "MỘT lần" in tong
         and "lô 1 có 2 tệp cùng nội dung: 'a-chep-lai.csv' và 'a.csv'" in tong and "máy không tự xoá" in tong,
         "bản tổng hợp phải nêu tệp lạ, lô thiếu và tệp trùng trong CÙNG lần dừng: " + tong[:700])
    lenh_bo = [x.strip() for x in o.splitlines() if x.strip().startswith(("python", "py ")) and "--bo-qua" in x]
    kiem(len(lenh_bo) == 2 and "--cho-phep-thieu" not in lenh_bo[0] and "--cho-phep-thieu" in lenh_bo[1], f"phải có sẵn 2 lệnh --bo-qua (tải nốt, và bỏ lô thiếu): {lenh_bo}")
    kiem("chỉ chạy sau khi" in o.lower() or "CHỈ chạy sau khi" in o, "thiếu câu dặn chỉ chạy sau khi người dùng xác nhận")
    kiem("KHÔNG tự xoá, dời" in o, "thiếu câu dặn không tự xoá/dời tệp")
    truoc = (nh / "danh-sach-khach.csv").read_bytes()
    r1 = chay_lenh_in(lenh_bo[0], env)
    kiem(r1.returncode == 2 and "KHÔNG NHẬN RA" not in r1.stdout and "tệp không nhận ra" not in r1.stdout and "BỎ QUA THEO YÊU CẦU" in r1.stdout,
         f"bỏ tệp lạ theo tên thì chỉ còn câu hỏi lô thiếu (thoát 2): rc={r1.returncode} {r1.stdout[-500:]}")
    r2 = chay_lenh_in(lenh_bo[1], env)
    kiem(r2.returncode == 0 and (tm / "o" / "nhom.csv").exists(), f"bỏ tệp lạ và lô thiếu thì phải gộp được: rc={r2.returncode} {r2.stdout[-400:]}")
    kiem((nh / "danh-sach-khach.csv").read_bytes() == truoc and (nh / "a-chep-lai.csv").exists(), "máy không được xoá hay sửa tệp của người dùng")
    kiem("CÒN THIẾU: 100 từ ở lô 2" in r2.stdout, "khối phải nêu phần còn thiếu")
    ghi_nhan(tm / "o", d, 100, {2: ("b.csv", "vi-utf16")})
    r3 = chay_lenh_in(lenh_bo[0], env)
    kiem(r3.returncode == 0, f"tải nốt lô 2 rồi chạy lệnh --bo-qua phải xong: {r3.returncode} {r3.stdout[-300:]}")
    so_voi_dap_an(tm / "o" / "nhom.csv", d)
    r4 = chay_py(Path(sc) / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "o", "--bo-qua", "khong-co-tep-nay.csv", "--bo-qua", "danh-sach-khach.csv"], env)
    kiem(r4.returncode == 0 and "CẢNH BÁO: --bo-qua 'khong-co-tep-nay.csv' không khớp" in r4.stdout, "tên --bo-qua gõ sai phải được cảnh báo")


def kt_p4():
    kt_thieu_lo(SC)
    kt_cau_dau(SC)
    d = S.sinh(5000)
    tm = thu_muc("p4")
    ghi_tu(tm / "tu-khoa.txt", d.ds_vao)
    env = moi_truong()
    r = chay_py(SC / "lo_thu_cong.py", ["chia", tm / "tu-khoa.txt", "--ra-thu-muc", tm / "o"], env)
    kiem(r.returncode == 0, f"chia thoát {r.returncode}: {r.stdout[-300:]} {r.stderr[-300:]}")
    # lô đúng giới hạn, không trùng, đủ 5.000 từ
    tep = sorted((tm / "o" / "lo").glob("lo-*.txt"))
    kiem(len(tep) == 5, f"phải có 5 tệp lô, thấy {len(tep)}")
    gop_lo = []
    for i, p in enumerate(tep, 1):
        ds = p.read_text(encoding="utf-8").splitlines()
        kiem(len(ds) <= 1000, f"lô {i} vượt giới hạn 1.000 từ: {len(ds)}")
        kiem(ds == lo_tu(d, i, 1000), f"lô {i} không đúng lát cắt của danh sách")
        gop_lo += ds
    kiem(len(gop_lo) == len(set(gop_lo)) == 5000 and set(gop_lo) == set(d.ds_vao), "các lô không phủ đúng 5.000 từ không trùng")
    csv1 = (tm / "o" / "lo" / "lo-001.csv").read_text(encoding="utf-8").splitlines()
    kiem(csv1[0] == "Keyword" and len(csv1) == 1001, "tệp lô .csv sai dạng (tiêu đề Keyword, 1.000 dòng)")
    huong = (tm / "o" / "HUONG-DAN-TUNG-LO.md").read_text(encoding="utf-8")
    kiem("Có 5 lô" in huong and "Tải xuống" in huong and "không đăng nhập hộ" in huong, "hướng dẫn thiếu mục")
    kiem(lenh_buoc_tiep(r.stdout, "lo_thu_cong.py") is not None and str(tm / "o") in r.stdout, "thiếu lệnh nhan đầy đủ ở Bước tiếp")
    # nộp 4 lô (lô 4 thiếu), tên tệp tuỳ ý, mã hoá khác nhau
    ghi_nhan(tm / "o", d, 1000, {1: ("Keyword Stats 2026-11-16 at 10_01_02.csv", "en-utf16"), 2: ("Thống kê từ khoá (2).csv", "vi-utf16"),
                                 3: ("z.csv", "vi-utf8-phay"), 5: ("kết quả năm.csv", "en-utf8-phay-trich-dan")})
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "o"], env)
    kiem(r.returncode == 2 and "lô 4" in r.stdout and "CHƯA GỘP" in r.stdout, f"thiếu lô 4 phải thoát 2 và nêu lô 4: rc={r.returncode} {r.stdout[-400:]}")
    kiem(not (tm / "o" / "nhom.csv").exists(), "thiếu lô mà đã gộp")
    so = doc_so(tm / "o" / "tien-do-thu-cong.json")
    kiem([so["lo"][str(k)]["trang_thai"] for k in range(1, 6)] == ["da-nhan", "da-nhan", "da-nhan", "cho-tai", "da-nhan"], "sổ lô sai sau lần nhận đầu")
    # nộp lô 4, thêm một bản chép trùng của lô 2 và một tệp không phải của Keyword Planner
    ghi_nhan(tm / "o", d, 1000, {4: ("tải về (1).csv", "en-utf16")})
    shutil.copy(tm / "o" / "nhan" / "Thống kê từ khoá (2).csv", tm / "o" / "nhan" / "chép lại.csv")
    (tm / "o" / "nhan" / "ghi-chu.csv").write_text("Tên,Ghi chú\nAn,hẹn mai\n", encoding="utf-8")
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "o"], env)
    kiem(r.returncode == 1 and "KHÔNG NHẬN RA ghi-chu.csv" in r.stdout and "Tên | Ghi chú" in r.stdout, f"tệp lạ phải bị báo kèm cột đã thấy: rc={r.returncode} {r.stdout[-500:]}")
    kiem(not (tm / "o" / "nhom.csv").exists(), "có tệp lạ mà vẫn ghi kết quả")
    kiem("HỎI người dùng" in r.stdout, "dòng Bước tiếp phải là câu hỏi người dùng khi có tệp lạ")
    (tm / "o" / "nhan" / "ghi-chu.csv").unlink()
    t0 = time.time()
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "o"], env)
    giay = time.time() - t0
    kiem(r.returncode == 0, f"đủ lô mà thoát {r.returncode}: {r.stdout[-400:]} {r.stderr[-300:]}")
    so_voi_dap_an(tm / "o" / "nhom.csv", d)
    kiem_cau_dau(tm / "o" / "nhom.csv", r.stdout, "P4")
    tt = doc_so(tm / "o" / "tom-tat.json")
    kiem(tt["so_nhom"] == 3600 and tt["tong_khu_trung"] == d.tong_khu_trung and tt["so_tu_vao"] == 5000, "tom-tat.json khác đáp án")
    kiem("giao diện tiếng Việt" in r.stdout and "giao diện tiếng Anh" in r.stdout and "UTF-16" in r.stdout and "UTF-8" in r.stdout,
         "không nhận ra cả tiếng Anh lẫn tiếng Việt, UTF-16 lẫn UTF-8")
    kiem("trùng giữa các tệp" in r.stdout, "không báo tệp trùng")
    kiem("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in r.stdout, "thiếu khối tóm tắt")
    kiem(lenh_buoc_tiep(r.stdout, "ke_hoach_bai.py") is not None, "thiếu Bước tiếp làm kế hoạch bài")
    kt_tep_la(SC)
    # luot-tim.csv của đường tay cũng đọc lại được bằng gop_bien_the.py
    r2 = chay_py(SC / "gop_bien_the.py", [tm / "o" / "luot-tim.csv", "--ra", tm / "co-ban.csv"], moi_truong())
    kiem(r2.returncode == 0 and f"{d.tong_khu_trung:,}" in r2.stdout, "gop_bien_the.py đọc luot-tim.csv của đường tay ra tổng khác")
    CACHE["p4_dir"] = tm / "o"
    # cột đặt tên lạ: dừng và nêu cột; chỉ cột bằng tham số thì chạy
    d3 = S.sinh(60, seed=4)
    t3 = thu_muc("p4-cotla")
    ghi_tu(t3 / "t.txt", d3.ds_vao)
    r = chay_py(SC / "lo_thu_cong.py", ["chia", t3 / "t.txt", "--ra-thu-muc", t3 / "o"], env)
    ra = S.tra_so_lieu(d3.ds_vao, d3)
    (t3 / "o" / "nhan" / "la.csv").write_text("﻿Từ gõ,Lượt hàng tháng\n" + "\n".join(f'"{t}",{v}' for t, v, _ in ra) + "\n", encoding="utf-8")
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", t3 / "o"], env)
    kiem(r.returncode == 1 and "Từ gõ" in r.stdout and "Lượt hàng tháng" in r.stdout, f"cột lạ phải dừng và nêu tên cột: {r.stdout[-400:]}")
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", t3 / "o", "--cot-tu", "Từ gõ", "--cot-luot", "Lượt hàng tháng"], env)
    kiem(r.returncode == 0, f"có --cot-tu/--cot-luot mà vẫn lỗi: {r.stdout[-300:]}")
    so_voi_dap_an(t3 / "o" / "nhom.csv", d3)
    # tài khoản không chi tiêu: dòng chỉ có khoảng bị báo, không cộng
    t4 = thu_muc("p4-khoang")
    (t4 / "t.txt").write_text("bàn học gỗ\nghế xoay\nkệ sách\n", encoding="utf-8")
    chay_py(SC / "lo_thu_cong.py", ["chia", t4 / "t.txt", "--ra-thu-muc", t4 / "o"], env)
    (t4 / "o" / "nhan" / "k.csv").write_bytes(b"\xff\xfe" + "Keyword\tAvg. monthly searches\r\nbàn học gỗ\t1K – 10K\r\nghế xoay\t320\r\nkệ sách\t1K - 10K\r\n".encode("utf-16-le"))
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", t4 / "o"], env)
    kiem(r.returncode == 0 and "CẢNH BÁO: 2 dòng chỉ có khoảng" in r.stdout and doc_so(t4 / "o" / "tom-tat.json")["tong_khu_trung"] == 320, f"khoảng phải được báo và không cộng: {r.stdout[-400:]}")
    kiem("HỎI người dùng" in r.stdout, "có dòng chỉ có khoảng thì Bước tiếp phải hỏi người dùng")
    # các ví dụ trong SKILL.md chạy đúng trên dữ liệu mẫu đi kèm skill
    dm = S.sinh(300, seed=2026)
    kiem((VD / "tu-khoa-300.txt").read_text(encoding="utf-8").split() == "\n".join(dm.ds_vao).split(), "tu-khoa-300.txt không khớp bộ sinh mẫu")
    t5 = thu_muc("p4-mau")
    r = chay_py(SC / "lo_thu_cong.py", ["chia", VD / "tu-khoa-300.txt", "--ra-thu-muc", t5 / "o", "--lo", 100], env)
    kiem(r.returncode == 0 and "3 lô" in r.stdout, "chia dữ liệu mẫu lỗi: " + r.stdout[-200:])
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", t5 / "o", "--tep-vao", VD / "kp-tai-ve"], env)
    kiem(r.returncode == 0, f"nhan dữ liệu mẫu thoát {r.returncode}: {r.stdout[-300:]}")
    so_voi_dap_an(t5 / "o" / "nhom.csv", dm)
    r = chay_py(SC / "kwp_lo.py", ["uoc-tinh", VD / "tu-khoa-300.txt", "--lo", 100], env)
    kiem(r.returncode == 0 and "300 từ khoá" in r.stdout and "3 lô" in r.stdout, "uoc-tinh dữ liệu mẫu lỗi: " + r.stdout[:200])
    DO["P4"] = f"5.000 từ, 5 lô, nhận và gộp trong {tt['thoi_gian_giay']:.1f} giây ({giay:.1f} giây cả tiến trình), bộ nhớ đỉnh {tt['bo_nho_dinh_mb']} MB"


# ---------------------------------------------------------------- S1: hai lệnh cùng lúc
def kt_s1():
    d = S.sinh(600, seed=13)
    srv = mk_srv(d, loi_neu=lambda y: ("cham", 0.3))
    try:
        tm = thu_muc("s1")
        ghi_tu(tm / "tu.txt", d.ds_vao)
        env = moi_truong(srv)
        a = ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 150, "--nghi-giua-lo", 0]
        ps = [subprocess.Popen([sys.executable, "-B", str(SC / "kwp_lo.py")] + [str(x) for x in a], env=env, cwd=str(TMP),
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace") for _ in range(2)]
        outs = [p.communicate(timeout=120)[0] for p in ps]
        rc = sorted(p.returncode for p in ps)
        kiem(rc == [0, 3], f"hai lệnh cùng lúc phải thoát 0 và 3, thấy {rc}")
        kiem(any("Đang có một lệnh `chay` khác" in o for o in outs), "lệnh bị từ chối phải nói rõ lý do")
        ok = srv.da_goi_ok()
        kiem(len(ok) == 600 and set(ok.values()) == {1}, f"mỗi từ phải được hỏi đúng 1 lần dù chạy 2 lệnh: {set(ok.values())}")
        doc_so(tm / "o" / "tien-do.json")
        so_voi_dap_an(tm / "o" / "nhom.csv", d)
        kiem(not list((tm / "o").glob("*.khoa")) and not list((tm / "o").glob("*.tam-*")), "còn tệp khoá hoặc tệp tạm sau khi xong")
    finally:
        srv.dung()
    # hai lệnh `nhan` cùng lúc trên một sổ
    d = S.sinh(1000, seed=14)
    tm = thu_muc("s1-nhan")
    ghi_tu(tm / "t.txt", d.ds_vao)
    env = moi_truong()
    chay_py(SC / "lo_thu_cong.py", ["chia", tm / "t.txt", "--ra-thu-muc", tm / "o", "--lo", 250], env)
    ghi_nhan(tm / "o", d, 250, {k: (f"lo{k}.csv", "en-utf16") for k in range(1, 5)})
    a = ["nhan", "--ra-thu-muc", tm / "o"]
    ps = [subprocess.Popen([sys.executable, "-B", str(SC / "lo_thu_cong.py")] + [str(x) for x in a], env=env, cwd=str(TMP),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace") for _ in range(3)]
    for p in ps:
        p.communicate(timeout=120)
    kiem([p.returncode for p in ps] == [0, 0, 0], f"ba lệnh nhan cùng lúc phải đều thoát 0: {[p.returncode for p in ps]}")
    so = doc_so(tm / "o" / "tien-do-thu-cong.json")
    kiem(all(v["trang_thai"] == "da-nhan" for v in so["lo"].values()), "sổ lô hỏng sau khi chạy song song")
    so_voi_dap_an(tm / "o" / "nhom.csv", d)
    kiem(not list((tm / "o").glob("*.khoa")), "còn tệp khoá")


# ---------------------------------------------------------------- K1: khoá không lọt ra
def tat_ca_van_ban(thu_muc_goc, them=()):
    ds = list(them)
    for p in Path(thu_muc_goc).rglob("*"):
        if p.is_file():
            raw = p.read_bytes()
            ds.append((str(p.name), raw.decode("utf-8", errors="replace")))
            if b"\x00" in raw[:100]:
                ds.append((str(p.name), raw.decode("utf-16", errors="replace")))
    return ds


def kt_khoa(sc, quet_them=()):
    """Server lặp lại toàn bộ header (kèm khoá) trong thân lỗi 500; máy phải che trước khi in hoặc ghi sổ."""
    d = S.sinh(300, seed=17)
    dau2 = lo_dau(d, 2, 100)
    srv = mk_srv(d, loi_neu=lambda y: ("echo", 500) if y["keywords"][0] == dau2 else None)
    try:
        tm = thu_muc(f"k-{secrets.token_hex(3)}")
        ghi_tu(tm / "tu.txt", d.ds_vao)
        r = chay_py(Path(sc) / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 100, "--nghi-giua-lo", 0, "--cho-dau", 0.02,
                                              "--thu-lai", 2, "--vong-lai", 1], moi_truong(srv))
        kiem(r.returncode == 2, f"phải thoát 2 vì lô 2 hỏng: {r.returncode}")
        kho = [("stdout", r.stdout), ("stderr", r.stderr)] + tat_ca_van_ban(tm / "o") + list(quet_them)
        bi_mat = [CR["dev"], CR["csec"], CR["rtok"], CR["cid"]]
        for ten, vb in kho:
            for b in bi_mat:
                kiem(b not in vb, f"khoá lọt ra ở {ten}")
            kiem(not re.search(r"AT-\d+-\d+", vb), f"access token lọt ra ở {ten}")
        so = doc_so(tm / "o" / "tien-do.json")
        kiem("***" in so["lo"]["2"]["loi"] or "echo" in so["lo"]["2"]["loi"], "sổ phải ghi lý do lỗi (đã che khoá)")
        return len(kho)
    finally:
        srv.dung()


def kt_k1():
    n = kt_khoa(SC)
    # quét cả hai lần chạy 5.000 từ (P1 và P4) và các thư mục kết quả
    them = []
    if CACHE.get("p1_dir"):
        them += tat_ca_van_ban(CACHE["p1_dir"])
        them += [("p1-stdout", CACHE["p1_ra"][0]), ("p1-stderr", CACHE["p1_ra"][1])]
    if CACHE.get("p4_dir"):
        them += tat_ca_van_ban(CACHE["p4_dir"])
    for ten, vb in them:
        for b in (CR["dev"], CR["csec"], CR["rtok"], CR["cid"]):
            kiem(b not in vb, f"khoá lọt ra ở {ten}")
    # mã nguồn không chứa khoá
    for p in SC.glob("*.py"):
        vb = p.read_text(encoding="utf-8")
        kiem(not re.search(r"(developer_token|refresh_token|client_secret)\s*=\s*['\"][A-Za-z0-9]{8,}['\"]", vb), f"{p.name} gán cứng khoá")


# ---------------------------------------------------------------- B1: dữ liệu và cấu hình sai
def kt_b1():
    d = S.sinh(300, seed=19)
    tm = thu_muc("b1")
    ghi_tu(tm / "tu.txt", d.ds_vao)
    # thiếu cấu hình: nêu TÊN biến thiếu, không tạo sổ
    r = chay_py(SC / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o-thieu"], moi_truong())
    kiem(r.returncode != 0 and "GOOGLE_ADS_DEVELOPER_TOKEN" in (r.stdout + r.stderr) and "GOOGLE_ADS_REFRESH_TOKEN" in (r.stdout + r.stderr), "thiếu cấu hình phải nêu tên biến")
    kiem(not (tm / "o-thieu" / "tien-do.json").exists(), "thiếu cấu hình mà vẫn tạo sổ")
    # địa chỉ không https
    srv = mk_srv(d)
    try:
        r = chay_py(SC / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o-http", "--lo", 100], moi_truong(srv, GOOGLE_ADS_API_BASE="http://example.com"))
        kiem(r.returncode != 0 and "https" in (r.stdout + r.stderr), "địa chỉ API không https phải bị từ chối")
        # --lo ngoài khoảng
        r = chay_py(SC / "kwp_lo.py", ["uoc-tinh", tm / "tu.txt", "--lo", 0], moi_truong(srv))
        kiem(r.returncode != 0, "--lo 0 phải bị từ chối")
        r = chay_py(SC / "kwp_lo.py", ["uoc-tinh", tm / "tu.txt", "--lo", 10001], moi_truong(srv))
        kiem(r.returncode != 0 and "10.000" in (r.stdout + r.stderr), "--lo 10001 phải bị từ chối kèm giới hạn API")
        # chạy xong rồi đổi danh sách ở cùng thư mục: từ chối, không động sổ
        a = ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o", "--lo", 100, "--nghi-giua-lo", 0]
        r = chay_py(SC / "kwp_lo.py", a, moi_truong(srv))
        kiem(r.returncode == 0, "chạy bình thường lỗi")
        truoc = (tm / "o" / "tien-do.json").read_bytes()
        ghi_tu(tm / "tu2.txt", d.ds_vao[:-3])
        r = chay_py(SC / "kwp_lo.py", ["chay", tm / "tu2.txt", "--ra-thu-muc", tm / "o", "--lo", 100], moi_truong(srv))
        kiem(r.returncode != 0 and "DANH SÁCH KHÁC" in (r.stdout + r.stderr), "đổi danh sách ở thư mục cũ phải bị từ chối")
        kiem((tm / "o" / "tien-do.json").read_bytes() == truoc, "từ chối mà vẫn sửa sổ")
    finally:
        srv.dung()
    # 403 (sai quyền): dừng cả lần chạy, exit 1, không có kết quả gộp
    srv = mk_srv(d, loi_neu=lambda y: ("http", 403))
    try:
        r = chay_py(SC / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o403", "--lo", 100, "--nghi-giua-lo", 0], moi_truong(srv))
        kiem(r.returncode == 1 and "DỪNG" in r.stdout and srv.so_yeu_cau() == 1, f"403 phải dừng ngay sau 1 yêu cầu, rc=1: rc={r.returncode} yêu cầu={srv.so_yeu_cau()}")
        kiem(not (tm / "o403" / "nhom.csv").exists(), "403 mà vẫn ghi kết quả")
        kiem("Bước tiếp: HỎI người dùng" in r.stdout, "lỗi cấu hình thì Bước tiếp phải là câu hỏi người dùng, không phải lệnh chạy lại")
    finally:
        srv.dung()
    # 400 cho một lô: lô đó bị từ chối, không thử lại, các lô khác vẫn xong, Bước tiếp là hỏi người dùng
    dau2 = lo_dau(d, 2, 100)
    srv = mk_srv(d, loi_neu=lambda y: ("http", 400) if y["keywords"][0] == dau2 else None)
    try:
        r = chay_py(SC / "kwp_lo.py", ["chay", tm / "tu.txt", "--ra-thu-muc", tm / "o400", "--lo", 100, "--nghi-giua-lo", 0, "--cho-dau", 0.02], moi_truong(srv))
        so = doc_so(tm / "o400" / "tien-do.json")
        kiem(r.returncode == 2 and srv.so_yeu_cau(dau2) == 1, f"lô bị 400 phải thoát 2 và chỉ hỏi 1 lần: rc={r.returncode} hỏi={srv.so_yeu_cau(dau2)}")
        kiem([v["trang_thai"] for k, v in sorted(so["lo"].items())] == ["xong", "bi-tu-choi", "xong"], "trạng thái lô sau 400 sai")
        kiem("TỪ CHỐI" in r.stdout and "KHÔNG tự bỏ" in r.stdout and "Bước tiếp: HỎI người dùng" in r.stdout, "phải báo lô bị từ chối, hỏi người dùng và dặn không tự sửa danh sách")
        kiem(lenh_buoc_tiep(r.stdout, "chay --ra-thu-muc") is None, "lô bị từ chối thì Bước tiếp không được là lệnh chạy lại y nguyên")
    finally:
        srv.dung()
    # kế hoạch bài: tệp thô, luật lạ, cột lạ
    r = chay_py(SC / "ke_hoach_bai.py", [CACHE["p1_dir"] / "luot-tim.csv", "--ra-thu-muc", tm / "kh"], moi_truong()) if CACHE.get("p1_dir") else None
    if r is not None:
        kiem(r.returncode != 0 and "chưa gộp biến thể" in (r.stdout + r.stderr) and "gop_bien_the.py" in (r.stdout + r.stderr), "tệp thô phải bị từ chối kèm lệnh gộp")
    ghi_nhom_tay(tm / "nhom.csv")
    (tm / "luat-sai.json").write_text('{"he_so_ydinh": {}}', encoding="utf-8")
    r = chay_py(SC / "ke_hoach_bai.py", [tm / "nhom.csv", "--ra-thu-muc", tm / "kh", "--luat", tm / "luat-sai.json"], moi_truong())
    kiem(r.returncode != 0 and "khoá lạ" in (r.stdout + r.stderr), "khoá lạ trong luật phải bị báo")
    (tm / "la.csv").write_text("A,B\nx,1\n", encoding="utf-8")
    r = chay_py(SC / "ke_hoach_bai.py", [tm / "la.csv", "--ra-thu-muc", tm / "kh"], moi_truong())
    kiem(r.returncode != 0 and "Các cột có" in (r.stdout + r.stderr), "cột lạ phải dừng và nêu các cột")
    (tm / "xau.csv").write_text("dai_dien,luot_tim_khu_trung,y_dinh\nbàn học,abc,khac\nghế xoay,300,khac\n", encoding="utf-8")
    r = chay_py(SC / "ke_hoach_bai.py", [tm / "xau.csv", "--ra-thu-muc", tm / "kh-xau"], moi_truong())
    kiem(r.returncode == 1 and "bàn học" in r.stdout and "HỎI người dùng" in r.stdout and (tm / "kh-xau" / "ke-hoach-bai.csv").exists(),
         "số xấu: làm hết dòng tốt, nêu dòng xấu, thoát 1, Bước tiếp là hỏi người dùng")
    # nhan khi chưa chia, và khi thư mục nhan trống
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "chua-chia"], moi_truong())
    kiem(r.returncode != 0 and "chia" in (r.stdout + r.stderr), "nhan khi chưa chia phải chỉ lệnh chia")
    chay_py(SC / "lo_thu_cong.py", ["chia", tm / "tu.txt", "--ra-thu-muc", tm / "trong", "--lo", 100], moi_truong())
    r = chay_py(SC / "lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "trong"], moi_truong())
    kiem(r.returncode == 2 and "1, 2, 3" in r.stdout, f"thư mục nhan trống phải thoát 2 và nêu cả 3 lô thiếu: {r.returncode} {r.stdout[-300:]}")


# ---------------------------------------------------------------- M1: phép kiểm có bắt được bản lỗi
def chep_ma_loi(ten_tep, cu, moi):
    tm = thu_muc(f"mut-{secrets.token_hex(3)}")
    shutil.copytree(SC, tm / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(VD, tm / "vi-du")
    p = tm / "scripts" / ten_tep
    vb = p.read_text(encoding="utf-8")
    kiem(cu in vb, f"không áp được lỗi chèn vào {ten_tep} (mã đã đổi, sửa bộ kiểm)")
    p.write_text(vb.replace(cu, moi, 1), encoding="utf-8")
    return tm / "scripts"


def kt_m1():
    cac_ca = [
        ("cộng trùng lượt tìm của biến thể", "gop_bien_the.py", "so_rieng = sorted(set(co_so), reverse=True)", "so_rieng = sorted(co_so, reverse=True)", kt_gop_dung),
        ("coi hai cách viết chỉ khác số dấu cách là hai dạng có dấu", "gop_bien_the.py", 're.sub(r"\\s+", " ", t.lower())', 're.sub(r"\\\\s+", " ", t.lower())', kt_co_ban_cot),
        ("bỏ hệ số ý định khi tính điểm", "ke_hoach_bai.py", '"diem": round(tong * hs, 1)', '"diem": round(tong * 1.0, 1)', kt_ke_hoach_tay),
        ("chạy lại làm lại cả lô đã xong", "kwp_lo.py", 'if so["lo"][str(i)]["trang_thai"] != "xong" and i not in bi_tu_choi]', "if i not in bi_tu_choi]", kt_resume),
        ("coi lô chưa tải là đã nhận", "lo_thu_cong.py", "NGUONG_NHAN = 0.3", "NGUONG_NHAN = -1.0", kt_thieu_lo),
        ("kế hoạch bài quên nhắc phần thiếu lô", "ke_hoach_bai.py", "    thieu = doc_thieu_lo(a.vao)", "    thieu = None", kt_thieu_lo),
        ("bản tổng hợp không nêu tên hai tệp trùng", "lo_thu_cong.py", "    cap_trung = tim_cap_trung(khoa_tep, chinh_lo)", "    cap_trung = []", kt_tep_la),
        ("--bo-qua không bỏ tệp", "lo_thu_cong.py", "        if p.name.lower() in ten_bo:", "        if False:", kt_tep_la),
        ("bản tổng hợp bỏ sót lô thiếu", "lo_thu_cong.py", '        muc.append("lô còn thiếu: " + "; ".join(', '        (lambda *x: None)("lô còn thiếu: " + "; ".join(', kt_tep_la),
        ("khối in đường API quên nhắc nhóm nhiều dạng có dấu", "kwp_lo.py", "    if so_dau:\n        dong.append(PC.dong_nhieu_dau(so_dau))", "    if False:\n        dong.append(PC.dong_nhieu_dau(so_dau))", kt_cau_dau),
        ("kế hoạch bài quên nhắc nhóm nhiều dạng có dấu", "ke_hoach_bai.py", "    if tk[\"so_nhieu_dau\"]:\n        dong.append(PC.dong_nhieu_dau", "    if False:\n        dong.append(PC.dong_nhieu_dau", kt_cau_dau),
        ("câu nhóm nhiều dạng có dấu quay lại 'ghép nhầm hai từ khác nghĩa'", "mo_rong_chung.py", "thường là gõ sai dấu của cùng một từ, \"\n                 \"đôi khi là hai từ khác nghĩa bị gộp;", "có thể ghép nhầm hai từ khác nghĩa, \"\n                 \"đôi khi là hai từ khác nghĩa bị gộp;", kt_cau_dau),
        ("in nguyên khoá trong lỗi", "kwp_lo.py", "            if len(v) >= 4:\n                s = s.replace(v, \"***\")", "            if False:\n                s = s.replace(v, \"***\")", kt_khoa),
    ]
    thieu = []
    for ten, tep, cu, moi, ham in cac_ca:
        ham(SC)                      # bản tốt phải qua
        sc = chep_ma_loi(tep, cu, moi)
        try:
            ham(sc)
        except Loi:
            continue
        except Exception:
            continue                 # bản lỗi làm hỏng hẳn lệnh cũng là bị bắt
        thieu.append(ten)
    kiem(not thieu, "phép kiểm KHÔNG bắt được các bản lỗi: " + "; ".join(thieu))
    DO["M1"] = f"{len(cac_ca)} bản lỗi đều bị bắt"


# ---------------------------------------------------------------- C1: không __pycache__
def kt_c1():
    env = moi_truong()
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    d = S.sinh(120, seed=23)
    srv = mk_srv(d)
    try:
        tm = thu_muc("c1")
        ghi_tu(tm / "t.txt", d.ds_vao)
        env_api = moi_truong(srv)
        env_api.pop("PYTHONDONTWRITEBYTECODE", None)
        for script, args, e in [
            ("kwp_lo.py", ["chay", tm / "t.txt", "--ra-thu-muc", tm / "a", "--nghi-giua-lo", 0], env_api),
            ("kwp_lo.py", ["trang-thai", "--ra-thu-muc", tm / "a"], env),
            ("lo_thu_cong.py", ["chia", tm / "t.txt", "--ra-thu-muc", tm / "b"], env),
            ("lo_thu_cong.py", ["nhan", "--ra-thu-muc", tm / "b"], env),
            ("ke_hoach_bai.py", [tm / "a" / "nhom.csv", "--ra-thu-muc", tm / "kh"], env),
            ("gop_bien_the.py", [VD / "keyword-stats-mau.csv", "--ra", tm / "n.csv"], env),
            ("kwp_api.py", ["--help"], env)]:
            r = chay_py(SC / script, args, e, bo_b=True)
            kiem(r.returncode in (0, 2), f"{script} {args[0]} lỗi khi chạy không kèm -B: {r.returncode} {r.stdout[-200:]} {r.stderr[-200:]}")
    finally:
        srv.dung()
    rac = [str(p) for p in GOC.rglob("__pycache__")] + [str(p) for p in GOC.rglob("*.pyc")]
    kiem(not rac, f"còn __pycache__: {rac[:3]}")


# ---------------------------------------------------------------- khung chạy
def main():
    global TMP
    ap = argparse.ArgumentParser(description="Bộ kiểm lay-luot-tim-tu-khoa")
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--chi", help="chỉ chạy các mã nêu, cách nhau dấu phẩy (ví dụ P1,P3)")
    a = ap.parse_args()
    TMP = tempfile.mkdtemp(prefix="llttk-kiem-")
    he = f"{platform.system()} {platform.release()} Python {platform.python_version()}"
    cac = [("L1", "Cơ bản: gộp biến thể trên tệp mẫu (39.550 -> 30.150)", lambda: kt_co_ban_gop(SC)),
           ("L2", "Cơ bản: cột đặt tên theo ý người dùng, báo cột lạ", lambda: kt_co_ban_cot(SC)),
           ("P1", "Chạy 5.000 từ khoá qua API: chia lô, sổ tiến độ, gộp trên toàn bộ", kt_p1),
           ("P2", "Đứt thì chạy tiếp: lô lỗi, 429 Retry-After, token hết hạn, kill giữa chừng", kt_p2),
           ("P3", "Xuất kế hoạch bài: luật ưu tiên, gom từ phụ, bảo toàn tổng", kt_p3),
           ("P4", "Đường không cần API: chia lô, nhận và gộp CSV Keyword Planner EN/VI, UTF-16/UTF-8", kt_p4),
           ("S1", "Hai lệnh chạy cùng lúc không hỏng sổ", kt_s1),
           ("K1", "Khoá giả không lọt ra màn hình, sổ, tệp kết quả", kt_k1),
           ("B1", "Dữ liệu và cấu hình sai bị báo đúng", kt_b1),
           ("M1", "Phép kiểm bắt được bản lỗi chèn vào bản chép", kt_m1),
           ("C1", "Chạy không kèm -B xong không có __pycache__", kt_c1)]
    chi = {x.strip().upper() for x in a.chi.split(",")} if a.chi else None
    kq = []
    try:
        for ma, ten, ham in cac:
            if chi and ma not in chi:
                continue
            t0 = time.time()
            try:
                ham()
                tt, ly = "ĐẠT", ""
                ten_in = ten + (f" ({DO[ma]})" if ma in DO else "")
                print(f"ĐẠT       {ma} {ten_in}")
            except Loi as e:
                tt, ly = "CHƯA ĐẠT", str(e)
                print(f"CHƯA ĐẠT  {ma} {ten}: {ly[:600]}")
            except subprocess.TimeoutExpired as e:
                tt, ly = "CHƯA ĐẠT", f"quá hạn giờ: {str(e.cmd)[-120:]}"
                print(f"CHƯA ĐẠT  {ma} {ten}: {ly}")
            except Exception as e:
                tt, ly = "CHƯA ĐẠT", f"lỗi bộ kiểm: {type(e).__name__}: {e}"
                print(f"CHƯA ĐẠT  {ma} {ten}: {ly[:600]}")
                if os.environ.get("KIEM_CHI_TIET"):
                    traceback.print_exc()
            sys.stdout.flush()
            kq.append({"ma": ma, "ten": ten, "ket_qua": tt, "ly_do": ly, "he_dieu_hanh": he, "giay": round(time.time() - t0, 1),
                       "do": DO.get(ma, "")})
    finally:
        if a.giu:
            print(f"Giữ thư mục tạm: {TMP}")
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    dat = sum(1 for x in kq if x["ket_qua"] == "ĐẠT")
    hong = sum(1 for x in kq if x["ket_qua"] == "CHƯA ĐẠT")
    bo = sum(1 for x in kq if x["ket_qua"] == "BỎ QUA")
    print(f"KẾT QUẢ: {dat} ĐẠT, {hong} CHƯA ĐẠT, {bo} BỎ QUA")
    if a.json:
        Path(a.json).write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if hong else 0)


if __name__ == "__main__":
    main()
