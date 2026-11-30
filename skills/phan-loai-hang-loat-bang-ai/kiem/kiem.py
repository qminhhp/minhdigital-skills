#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bộ kiểm của phan-loai-hang-loat-bang-ai. Một lệnh: python kiem/kiem.py  (Mac: python3).
Chạy THẬT các lệnh của skill trên dữ liệu vi-du/ với một máy chủ API giả chạy trên máy (127.0.0.1, cổng ngẫu nhiên),
rồi mở kết quả ra kiểm nội dung. Không gọi mạng ngoài, không cần khoá thật.

  L1-L3  hồi quy phần cơ bản (uoc-tinh, thu + so-sanh, chay + chạy tiếp) bằng phan_loai.py
  P1     tự chạy tiếp khi đứt (429, 5xx, ngắt kết nối, hết giờ, Retry-After, gác lô, chạy tiếp sau tắt máy, trần chi phí)
  P2     hai bậc model cho ca lưng chừng
  P3     báo cáo so với nhãn gán tay (so từng số với số tính tay)
  K1     khoá giả đặc biệt không lọt ra tệp nào, không lọt ra màn hình
  B1     đưa dữ liệu và cấu hình sai vào, phải báo lỗi đúng
  U1-U5  các chỗ người dùng thật đã vấp: nhãn tay trong tệp gốc, hai bậc 0 dòng, model hết token cho phần nghĩ, thu -n lớn,
         tóm tắt có số dòng theo nhãn, cảnh báo token ra thực vượt 3 lần ước tính, AI_EXTRA_JSON ghi đè trần token
  C1     chạy xong không có __pycache__ trong thư mục skill

Tuỳ chọn: --json <tệp> ghi kết quả từng mã; --giu giữ thư mục tạm."""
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
from may_chu_gia import MayChuGia  # noqa: E402

SC = GOC / "scripts"
VD = GOC / "vi-du"
CO_BAN = str(SC / "phan_loai.py")
MO_RONG = str(SC / "phan_loai_mo_rong.py")
BAO_CAO = str(SC / "bao_cao.py")
NHAN = ["khen", "che", "hoi-gia", "khac"]
TMP = None


class Loi(Exception):
    pass


def kiem(dk, thong_bao):
    if not dk:
        raise Loi(thong_bao)


# ---------------------------------------------------------------- tiện ích

def chan_ly():
    with open(VD / "nhan-tay.csv", encoding="utf-8-sig", newline="") as f:
        return {int(r["ma_dong"]): r["nhan_tay"] for r in csv.DictReader(f)}


T = chan_ly()


def khac_nhan(x, buoc=1):
    return NHAN[(NHAN.index(x) + buoc) % 4]


def thu_muc(ten):
    d = Path(TMP) / ten
    d.mkdir(parents=True, exist_ok=True)
    return d


def moi_truong(url, kieu="openai", model="mo-hinh-re", khoa="KHOA-GIA-RE", gia=("10", "10"), **them):
    env = {k: v for k, v in os.environ.items() if not k.startswith("AI_")}
    env.update({"AI_API_URL": url, "AI_KIEU": kieu, "AI_MODEL": model, "AI_API_KEY": khoa,
                "AI_GIA_VAO_USD_1M": gia[0], "AI_GIA_RA_USD_1M": gia[1],
                "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1", "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"})
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        env.pop(k, None)
    env.update({k: str(v) for k, v in them.items()})
    return env


def chay_lenh(script, args, env, cwd, timeout=120):
    r = subprocess.run([sys.executable, "-B", script] + [str(x) for x in args], env=env, cwd=str(cwd),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return r


def du_lieu_args(extra=()):
    return ["--vao", VD / "binh-luan.csv", "--cot", "binh_luan", "--nhom", VD / "nhan.txt"] + list(extra)


def doc_ket_qua(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return {int(r["ma_dong"]): r for r in csv.DictReader(f)}


def doc_tiendo(p):
    out = []
    if Path(p).exists():
        for d in Path(p).read_text(encoding="utf-8").splitlines():
            try:
                x = json.loads(d)
            except ValueError:
                continue
            if isinstance(x, dict) and "id" in x:
                out.append(x)
    return out


def so_dong_ra_ngoai(srv, model=None):
    return [y for y in srv.nhat_ky if model is None or y["model"] == model]


def dem_ok(srv, model=None):
    """{id: số yêu cầu THÀNH CÔNG có chứa id}."""
    d = {}
    for y in so_dong_ra_ngoai(srv, model):
        if y["ket_qua"] == "ok":
            for i in y.get("tra_ve", y["ids"]):
                d[i] = d.get(i, 0) + 1
    return d


def doc_tom_tat(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def thuc_chat(srv):
    """Đợi các yêu cầu đang xử lý trong máy chủ giả xong (để đếm nhật ký cho chuẩn)."""
    time.sleep(0.15)


def chan_ly_fn(model, i, t):
    return (T[i], 3)


# ---------------------------------------------------------------- L1 L2 L3: hồi quy phần cơ bản

def kiem_L1():
    d = thu_muc("L1")
    env = moi_truong("http://127.0.0.1:9/khong-dung-toi")
    r = chay_lenh(CO_BAN, ["uoc-tinh"] + du_lieu_args(), env, d)
    kiem(r.returncode == 0, f"mã thoát {r.returncode}: {r.stderr[-200:]}")
    kiem("40 dòng, 2 lô" in r.stdout, "không thấy '40 dòng, 2 lô' trong kết quả: " + r.stdout[:200])
    kiem("Chi phí ước tính" in r.stdout, "không thấy dòng chi phí ước tính")


def kiem_L2():
    d = thu_muc("L2")
    srv = MayChuGia(chan_ly_fn).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(CO_BAN, ["thu"] + du_lieu_args(["-n", "30", "--ra", d / "ket-qua-thu.csv", "--lo", "10"]), env, d)
        kiem(r.returncode == 0, f"thu: mã thoát {r.returncode}: {r.stderr[-200:]}")
        kq = doc_ket_qua(d / "ket-qua-thu.csv")
        kiem(len(kq) == 30, f"ket-qua-thu.csv có {len(kq)} dòng, cần 30")
        kiem(all(v["nhan"] == T[i] for i, v in kq.items()), "nhãn máy khác chân lý ở máy chủ giả")
        tay = d / "mau-thu-gan-tay.csv"
        with open(tay, encoding="utf-8-sig", newline="") as f:
            hang = list(csv.DictReader(f))
        kiem(len(hang) == 30 and set(hang[0].keys()) == {"ma_dong", "binh_luan", "nhan_tay"}, "mau-thu-gan-tay.csv sai cột hoặc sai số dòng")
        for k, h in enumerate(hang):
            h["nhan_tay"] = khac_nhan(T[int(h["ma_dong"])]) if k < 3 else T[int(h["ma_dong"])]
        with open(tay, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["ma_dong", "binh_luan", "nhan_tay"])
            w.writeheader()
            w.writerows(hang)
        r = chay_lenh(CO_BAN, ["so-sanh", "--may", d / "ket-qua-thu.csv", "--tay", tay], env, d)
        kiem(r.returncode == 0, f"so-sanh: mã thoát {r.returncode}")
        kiem("So 30 dòng: trùng 27 (90%)" in r.stdout, "so-sanh không ra 'So 30 dòng: trùng 27 (90%)': " + r.stdout[:160])
        kiem(r.stdout.count(" | ") >= 9, "so-sanh không liệt kê 3 dòng lệch")
    finally:
        srv.tat()


def kiem_L3():
    d = thu_muc("L3")
    srv = MayChuGia(chan_ly_fn, loi_theo_stt={1: ("http", 500)}).bat()
    try:
        env = moi_truong(srv.url("anthropic"), kieu="anthropic")
        args = ["chay"] + du_lieu_args(["--lo", "10", "--ra", d / "ket-qua.csv"])
        r = chay_lenh(CO_BAN, args, env, d)
        kiem(r.returncode == 0, f"chay: mã thoát {r.returncode}: {r.stderr[-200:]}")
        kq = doc_ket_qua(d / "ket-qua.csv")
        kiem(len(kq) == 40 and all(v["nhan"] == T[i] for i, v in kq.items()), "kết quả chay không đủ 40 dòng đúng")
        kiem(len(doc_tiendo(d / "ket-qua.tiendo.jsonl")) == 40, "tệp .tiendo.jsonl không có 40 dòng")
        so_yc = len(srv.nhat_ky)
        r = chay_lenh(CO_BAN, args, env, d)
        kiem("Chạy tiếp: đã có 40 dòng" in r.stdout, "chạy lại không báo 'Chạy tiếp: đã có 40 dòng'")
        kiem(len(srv.nhat_ky) == so_yc, "chạy lại vẫn gọi API")
    finally:
        srv.tat()


# ---------------------------------------------------------------- P1

def lenh_p1(d, extra=(), ten="ket-qua.csv"):
    return ["chay"] + du_lieu_args(["--ra", d / ten, "--lo", "10", "--cho-dau", "0.05", "--cho-toi-da", "0.2", "--het-gio", "1"] + list(extra))


def kiem_dung_mot_lan(srv, d, ten="ket-qua.csv", model=None):
    kq = doc_ket_qua(d / ten)
    kiem(len(kq) == 40 and all(v["nhan"] == T[i] and v["can_doc_lai"] == "0" for i, v in kq.items()), "kết quả không đủ 40 dòng đúng")
    td = doc_tiendo(d / Path(ten).with_suffix(".tiendo.jsonl").name)
    dem = {}
    for x in td:
        dem[x["id"]] = dem.get(x["id"], 0) + 1
    kiem(set(dem) == set(range(1, 41)) and set(dem.values()) == {1}, "tệp tiến độ không có đúng một dòng cho mỗi mã dòng")
    ok = dem_ok(srv, model)
    kiem(set(ok) == set(range(1, 41)) and set(ok.values()) == {1}, f"có dòng bị gọi lại sau khi đã xong: { {i: c for i, c in ok.items() if c != 1} }")


def kiem_P1():
    # S1: lần lượt 429 (Retry-After 1), 500, ngắt kết nối, hết giờ, 503 rồi mới trót lọt
    d = thu_muc("P1-S1")
    srv = MayChuGia(chan_ly_fn, loi_theo_stt={1: ("http", 429, {"Retry-After": "1"}), 2: ("http", 500), 3: ("ngat",),
                                                4: ("cham", 2.0), 5: ("http", 503)}).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d, ["--thu-lai", "6"]), env, d)
        kiem(r.returncode == 0, f"S1 mã thoát {r.returncode}: {r.stdout[-300:]} {r.stderr[-200:]}")
        thuc_chat(srv)
        ts = doc_tom_tat(d / "ket-qua.tom-tat.json")["lan_chay_nay"]
        kiem(ts["so_lan_dut"] == 5 and ts["dut"] == {"429": 1, "5xx": 2, "mang": 1, "het_gio": 1}, f"S1 thống kê đứt sai: {ts}")
        kiem(1.65 <= ts["cho_giay"] <= 3.2, f"S1 tổng chờ {ts['cho_giay']}s ngoài khoảng 1,65 đến 3,2 (Retry-After 1s phải được tôn trọng)")
        kiem(len(srv.nhat_ky) == 9, f"S1 số yêu cầu {len(srv.nhat_ky)}, cần 9 (5 lỗi + 4 lô)")
        kiem("Số lần đứt (lỗi tạm): 5" in r.stdout and "Lô còn hỏng: không có" in r.stdout, "S1 tóm tắt cuối thiếu dòng số lần đứt hoặc lô còn hỏng")
        kiem_dung_mot_lan(srv, d)
    finally:
        srv.tat()

    # S2: lô 1 hỏng liên tiếp thì gác lại, làm lô khác, quay lại cuối
    d = thu_muc("P1-S2")
    dem_loi = [0]

    def loi_s2(yc):
        if 1 in yc["ids"] and dem_loi[0] < 3:
            dem_loi[0] += 1
            return ("http", 503)

    srv = MayChuGia(chan_ly_fn, loi_neu=loi_s2).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d, ["--thu-lai", "1", "--vong-lai", "2", "--cho-dau", "0.02", "--cho-toi-da", "0.05"]), env, d)
        kiem(r.returncode == 0, f"S2 mã thoát {r.returncode}: {r.stdout[-300:]}")
        nk = srv.nhat_ky
        kiem(len(nk) == 7, f"S2 số yêu cầu {len(nk)}, cần 7")
        kiem([nk[k]["ket_qua"] for k in range(7)] == ["http:503", "http:503", "ok", "ok", "ok", "http:503", "ok"], "S2 thứ tự kết quả yêu cầu sai: " + str([y["ket_qua"] for y in nk]))
        kiem(all(1 not in nk[k]["ids"] for k in (2, 3, 4)), "S2 lô hỏng không được gác lại: các lô khác vẫn phải làm trước")
        kiem(1 in nk[6]["ids"], "S2 cuối cùng không quay lại lô đã gác")
        ts = doc_tom_tat(d / "ket-qua.tom-tat.json")
        kiem(ts["lan_chay_nay"]["lo_gac_lai"] == 1 and ts["lo_con_hong"] == [], f"S2 tóm tắt sai: {ts['lan_chay_nay']}")
        kiem_dung_mot_lan(srv, d)
    finally:
        srv.tat()

    # S3: lô hỏng hẳn (dòng 21–30), các lô khác vẫn xong; sửa máy chủ rồi chạy lại chỉ làm đúng lô đó
    d = thu_muc("P1-S3")
    srv = MayChuGia(chan_ly_fn, loi_neu=lambda yc: ("http", 503) if 21 in yc["ids"] else None).bat()
    try:
        env = moi_truong(srv.url("openai"))
        cmd = lenh_p1(d, ["--thu-lai", "1", "--vong-lai", "1", "--cho-dau", "0.02", "--cho-toi-da", "0.05"])
        r = chay_lenh(MO_RONG, cmd, env, d)
        kiem(r.returncode == 2, f"S3 mã thoát {r.returncode}, cần 2 (chưa xong)")
        ts = doc_tom_tat(d / "ket-qua.tom-tat.json")
        kiem(ts["xong"] == 30 and ts["chua_phan_loai"] == 10, f"S3 xong/chưa sai: {ts['xong']}/{ts['chua_phan_loai']}")
        kiem(len(ts["lo_con_hong"]) == 1 and ts["lo_con_hong"][0]["dong"] == "21–30" and ts["lo_con_hong"][0]["bac"] == 1, f"S3 lô còn hỏng sai: {ts['lo_con_hong']}")
        kiem("Lô còn hỏng sau mọi vòng thử" in r.stdout and "21–30" in r.stdout, "S3 màn hình không nêu lô còn hỏng")
        kq = doc_ket_qua(d / "ket-qua.csv")
        kiem(all(kq[i]["nhan"] == "" and kq[i]["do_chac"] == "loi" and kq[i]["can_doc_lai"] == "1" for i in range(21, 31)), "S3 dòng 21–30 phải để trống, do_chac loi, can_doc_lai 1")
        kiem(all(kq[i]["nhan"] == T[i] for i in list(range(1, 21)) + list(range(31, 41))), "S3 các lô còn lại có nhãn sai")
        so_yc = len(srv.nhat_ky)
        srv.loi_neu = None
        r = chay_lenh(MO_RONG, cmd, env, d)
        kiem(r.returncode == 0, f"S3 chạy lại mã thoát {r.returncode}: {r.stdout[-300:]}")
        moi = srv.nhat_ky[so_yc:]
        kiem(len(moi) == 1 and sorted(moi[0]["ids"]) == list(range(21, 31)), f"S3 chạy lại phải chỉ làm đúng dòng 21–30 một lượt, thực tế: {[y['ids'] for y in moi]}")
        kiem_dung_mot_lan(srv, d)
    finally:
        srv.tat()

    # S4: bị tắt máy giữa chừng (kill) rồi gõ lại đúng lệnh cũ
    d = thu_muc("P1-S4")
    srv = MayChuGia(chan_ly_fn, tre=0.8).bat()
    try:
        env = moi_truong(srv.url("openai"))
        cmd = lenh_p1(d)
        p = subprocess.Popen([sys.executable, "-B", MO_RONG] + [str(x) for x in cmd], env=env, cwd=str(d), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        han = time.time() + 30
        while time.time() < han:
            if len(doc_tiendo(d / "ket-qua.tiendo.jsonl")) >= 10 or p.poll() is not None:
                break
            time.sleep(0.02)
        da_xong_som = p.poll() is not None
        if not da_xong_som:
            p.kill()
        p.wait()
        kiem(not da_xong_som, "S4 tiến trình đã tự xong trước khi bị ngắt, kịch bản không có ý nghĩa")
        with open(d / "ket-qua.tiendo.jsonl", "a", encoding="utf-8") as f:
            f.write('{"id": 41, "nh')        # dòng cuối bị cắt dở do tắt máy
        S = {x["id"] for x in doc_tiendo(d / "ket-qua.tiendo.jsonl")}
        kiem(10 <= len(S) < 40, f"S4 lúc ngắt có {len(S)} dòng trong tệp tiến độ (cần từ 10 đến 39)")
        so_yc = len(srv.nhat_ky)
        srv.tre = 0
        r = chay_lenh(MO_RONG, cmd, env, d)
        kiem(r.returncode == 0, f"S4 chạy tiếp mã thoát {r.returncode}: {r.stdout[-300:]}")
        kiem("Chạy tiếp" in r.stdout, "S4 không báo chạy tiếp")
        moi = srv.nhat_ky[so_yc:]
        thua = [y["ids"] for y in moi if S & set(y["ids"])]
        kiem(not thua, f"S4 sau khi chạy tiếp vẫn gọi lại dòng đã xong: {thua}")
        # dòng của lô đang dở lúc bị ngắt có thể đã được máy chủ trả lời nhưng chưa kịp ghi: tính phần còn lại
        dem_tiendo = {}
        for x in doc_tiendo(d / "ket-qua.tiendo.jsonl"):
            dem_tiendo[x["id"]] = dem_tiendo.get(x["id"], 0) + 1
        kiem(set(dem_tiendo) == set(range(1, 41)) and set(dem_tiendo.values()) == {1}, "S4 tệp tiến độ sau chạy tiếp không đúng một dòng cho mỗi mã")
        kq = doc_ket_qua(d / "ket-qua.csv")
        kiem(len(kq) == 40 and all(v["nhan"] == T[i] for i, v in kq.items()), "S4 kết quả cuối không đủ 40 dòng đúng")
    finally:
        srv.tat()

    # S5: trần chi phí
    d = thu_muc("P1-S5a")
    srv = MayChuGia(chan_ly_fn).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d, ["--tran-usd", "0.001"]), env, d)
        kiem(r.returncode != 0 and "DỪNG" in r.stdout + r.stderr and "vượt trần" in r.stdout + r.stderr, "S5a ước tính vượt trần mà vẫn chạy")
        kiem(len(srv.nhat_ky) == 0, "S5a vượt trần ngay từ ước tính mà vẫn gọi API")
    finally:
        srv.tat()
    d = thu_muc("P1-S5b")
    srv = MayChuGia(chan_ly_fn, he_so_token=20).bat()       # token thật gấp 20 lần ước tính, ước tính vẫn dưới trần
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d, ["--tran-usd", "0.03"]), env, d)
        kiem(r.returncode == 2, f"S5b mã thoát {r.returncode}, cần 2")
        kiem(len(srv.nhat_ky) == 1, f"S5b sau khi vượt trần còn gọi API: {len(srv.nhat_ky)} yêu cầu")
        kiem("DỪNG GIỮA CHỪNG" in r.stdout and "trần" in r.stdout, "S5b không báo dừng vì trần")
        kq = doc_ket_qua(d / "ket-qua.csv")
        kiem(sum(1 for v in kq.values() if v["nhan"]) == 10, "S5b kết quả đã làm không được giữ (cần 10 dòng)")
    finally:
        srv.tat()

    # S6: lỗi 401 không thử lại, dừng ngay
    d = thu_muc("P1-S6")
    srv = MayChuGia(chan_ly_fn, loi_neu=lambda yc: ("http", 401)).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d), env, d)
        kiem(r.returncode == 1, f"S6 mã thoát {r.returncode}, cần 1")
        kiem(len(srv.nhat_ky) == 1 and "401" in r.stdout, "S6 lỗi 401 phải dừng ngay sau 1 yêu cầu và nêu mã 401")
    finally:
        srv.tat()

    # S6b: API từ chối vĩnh viễn (400) liên tiếp thì dừng sau 3 lô, không đốt hết các lô còn lại
    d = thu_muc("P1-S6b")
    srv = MayChuGia(chan_ly_fn, loi_neu=lambda yc: ("http", 400)).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d, ["--lo", "5"]), env, d)
        kiem(r.returncode == 1 and len(srv.nhat_ky) == 3 and "3 lô liên tiếp" in r.stdout, f"S6b phải dừng sau 3 yêu cầu bị từ chối, thực tế {len(srv.nhat_ky)} yêu cầu, mã {r.returncode}")
    finally:
        srv.tat()

    # S7: hết trần tổng thời gian chờ thì dừng
    d = thu_muc("P1-S7")
    srv = MayChuGia(chan_ly_fn, loi_neu=lambda yc: ("http", 503)).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d, ["--tran-cho", "0.5", "--cho-dau", "0.2", "--cho-toi-da", "0.4", "--thu-lai", "10"]), env, d)
        kiem(r.returncode == 2, f"S7 mã thoát {r.returncode}, cần 2")
        kiem(len(srv.nhat_ky) == 2 and "trần thời gian chờ" in r.stdout, f"S7 phải dừng sau 2 yêu cầu vì hết trần chờ, thực tế {len(srv.nhat_ky)}")
    finally:
        srv.tat()

    # S8: cùng kịch bản (3 lần 500 liên tiếp ở lô đầu): phan_loai.py bỏ lô, phan_loai_mo_rong.py làm đủ
    d = thu_muc("P1-S8-co-ban")
    srv = MayChuGia(chan_ly_fn, loi_theo_stt={1: ("http", 500), 2: ("http", 500), 3: ("http", 500)}).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(CO_BAN, ["chay"] + du_lieu_args(["--lo", "10", "--ra", d / "ket-qua.csv"]), env, d)
        kq = doc_ket_qua(d / "ket-qua.csv")
        kiem(sum(1 for v in kq.values() if v["nhan"]) == 30 and all(kq[i]["do_chac"] == "loi" for i in range(1, 11)),
             "S8 phan_loai.py không bỏ lô đầu như đã mô tả (30 dòng xong, dòng 1–10 lỗi)")
    finally:
        srv.tat()
    d = thu_muc("P1-S8-mo-rong")
    srv = MayChuGia(chan_ly_fn, loi_theo_stt={1: ("http", 500), 2: ("http", 500), 3: ("http", 500)}).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d), env, d)
        kiem(r.returncode == 0, f"S8 phan_loai_mo_rong.py mã thoát {r.returncode}")
        kiem_dung_mot_lan(srv, d)
    finally:
        srv.tat()


    # S10: câu trả lời bị cắt giữa chừng (hết trần token, mất dấu ]): vẫn nhặt các dòng đã trả đủ, chỉ hỏi lại phần thiếu
    d = thu_muc("P1-S10")
    srv = MayChuGia(chan_ly_fn, cat_sau=7).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d, ["--lo", "10"]), env, d)
        kiem(r.returncode == 0, f"S10 mã thoát {r.returncode}: {r.stdout[-300:]}")
        kiem(len(srv.nhat_ky) == 8, f"S10 số yêu cầu {len(srv.nhat_ky)}, cần 8 (mỗi lô 10 dòng: 7 dòng rồi 3 dòng còn thiếu)")
        kiem(all(len(y["ids"]) in (10, 3) for y in srv.nhat_ky), "S10 lần hỏi lại phải chỉ gồm các dòng còn thiếu")
        kiem_dung_mot_lan(srv, d)
    finally:
        srv.tat()

    # S9: tệp tiến độ của phan_loai_mo_rong.py vẫn đọc được bằng phan_loai.py (gõ lệnh phan_loai.py để làm tiếp)
    d = thu_muc("P1-S9")
    srv = MayChuGia(chan_ly_fn, loi_neu=lambda yc: ("http", 503) if 21 in yc["ids"] else None).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, lenh_p1(d, ["--thu-lai", "0", "--vong-lai", "0"]), env, d)
        kiem(r.returncode == 2, f"S9 mã thoát {r.returncode}, cần 2")
        so_yc = len(srv.nhat_ky)
        srv.loi_neu = None
        r = chay_lenh(CO_BAN, ["chay"] + du_lieu_args(["--lo", "10", "--ra", d / "ket-qua.csv"]), env, d)
        kiem("Chạy tiếp: đã có 30 dòng" in r.stdout, "S9 phan_loai.py không đọc được tệp tiến độ của phan_loai_mo_rong.py: " + r.stdout[:200])
        moi = srv.nhat_ky[so_yc:]
        kiem(len(moi) == 1 and sorted(moi[0]["ids"]) == list(range(21, 31)), "S9 phan_loai.py làm tiếp phải chỉ hỏi dòng 21–30")
        kiem_dung_mot_lan(srv, d)
    finally:
        srv.tat()


# ---------------------------------------------------------------- P2

LUNG = {5, 12, 18, 23, 30, 36}       # model rẻ báo lưng chừng
DD = {9, 27}                          # model rẻ không trả (lỗi định dạng)
SAI_CHAC = 33                         # model rẻ sai mà vẫn báo chắc: bậc hai không bắt được


def re_fn(i):
    if i in DD:
        return None
    if i in LUNG:
        return (khac_nhan(T[i]) if i == 12 else T[i], 1)
    if i == SAI_CHAC:
        return (khac_nhan(T[i]), 3)
    return (T[i], 2 if i % 7 == 0 else 3)


XIN = {5: (T[5], 3), 12: (T[12], 3), 18: (T[18], 1), 23: (khac_nhan(T[23], 2), 3), 30: (T[30], 2), 36: (T[36], 3),
       9: (T[9], 3), 27: (T[27], 1)}


def hai_model(model, i, t):
    if model == "mo-hinh-re":
        return re_fn(i)
    return XIN.get(i, ("che", 3))        # hỏi nhầm dòng ở bậc hai thì trả nhãn rác để lộ ra


# ngưỡng kha_chac: ngoài các dòng trên, 5 dòng model rẻ báo "khá chắc" (7, 14, 21, 28, 35) cũng lên bậc hai
XIN_KC = dict(XIN)
XIN_KC.update({7: (T[7], 3), 14: (T[14], 3), 21: (khac_nhan(T[21], 2), 3), 28: (T[28], 1), 35: (T[35], 3)})


def hai_model_kc(model, i, t):
    if model == "mo-hinh-re":
        return re_fn(i)
    return XIN_KC.get(i, ("che", 3))


def mong_doi_p2(XIN=XIN):
    TEN = {3: "chac", 2: "kha_chac", 1: "luong_chung"}
    kq = {}
    for i in range(1, 41):
        if i in XIN:
            r = re_fn(i)
            xn, xd = XIN[i]
            dy = "" if r is None else ("co" if r[0] == xn else "khong")
            kq[i] = dict(nhan=xn, do_chac=TEN[xd], can_doc_lai=str(1 if (xd == 1 or dy == "khong") else 0), nhan_re="" if r is None else r[0],
                         do_chac_re="loi" if r is None else TEN[r[1]], nhan_xin=xn, do_chac_xin=TEN[xd], model_quyet="xin", hai_model_dong_y=dy)
        else:
            n, d = re_fn(i)
            kq[i] = dict(nhan=n, do_chac=TEN[d], can_doc_lai="0", nhan_re=n, do_chac_re=TEN[d], nhan_xin="", do_chac_xin="",
                         model_quyet="re", hai_model_dong_y="")
    return kq


def so_voi_mong_doi(kq, mong, ten):
    kiem(len(kq) == 40, f"{ten}: kết quả có {len(kq)} dòng, cần 40")
    for i, m in mong.items():
        for cot, v in m.items():
            kiem(kq[i].get(cot) == v, f"{ten}: dòng {i} cột {cot} = {kq[i].get(cot)!r}, cần {v!r}")


def lay_usd(chuoi):
    return float(re.search(r"~([0-9]+\.[0-9]+) USD", chuoi).group(1))


def kiem_P2():
    d = thu_muc("P2")
    mong = mong_doi_p2()
    srv_a = MayChuGia(hai_model).bat()   # nhà cung cấp của model rẻ (kiểu anthropic, khoá A)
    srv_b = MayChuGia(hai_model).bat()   # nhà cung cấp của model xịn (kiểu openai, khoá B)
    try:
        env = moi_truong(srv_a.url("anthropic"), kieu="anthropic", khoa="KHOA-A", gia=("2", "4"),
                         AI_MODEL_XIN="mo-hinh-xin", AI_API_URL_XIN=srv_b.url("openai"), AI_API_KEY_XIN="KHOA-B", AI_KIEU_XIN="openai",
                         AI_GIA_VAO_XIN_USD_1M="10", AI_GIA_RA_XIN_USD_1M="30")
        cmd = ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "10", "--hai-bac", "--tran-usd", "1"])
        r = chay_lenh(MO_RONG, cmd, env, d)
        kiem(r.returncode == 0, f"mã thoát {r.returncode}: {r.stdout[-400:]} {r.stderr[-200:]}")
        thuc_chat(srv_a)
        kq = doc_ket_qua(d / "ket-qua.csv")
        so_voi_mong_doi(kq, mong, "P2")
        kiem(srv_a.khoa_thay == {"KHOA-A"} and srv_b.khoa_thay == {"KHOA-B"}, "P2 khoá bị gửi nhầm sang nhà cung cấp kia")
        kiem({y["model"] for y in srv_a.nhat_ky} == {"mo-hinh-re"} and {y["model"] for y in srv_b.nhat_ky} == {"mo-hinh-xin"}, "P2 model gọi nhầm máy chủ")
        dem_a = {}
        for y in srv_a.nhat_ky:
            for i in y["ids"]:
                dem_a[i] = dem_a.get(i, 0) + 1
        kiem(set(dem_a) == set(range(1, 41)), "P2 model rẻ không được hỏi đủ 40 dòng")
        kiem(all(dem_a[i] == (3 if i in DD else 1) for i in dem_a), f"P2 số lần hỏi model rẻ sai (dòng lỗi định dạng phải 3 lần, còn lại 1): { {i: c for i, c in dem_a.items() if c != (3 if i in DD else 1)} }")
        dem_b = {}
        for y in srv_b.nhat_ky:
            for i in y["ids"]:
                dem_b[i] = dem_b.get(i, 0) + 1
        kiem(dem_b == {i: 1 for i in XIN}, f"P2 model xịn phải được hỏi đúng 8 dòng lưng chừng/lỗi định dạng, mỗi dòng một lần: {dem_b}")
        kiem(sorted(i for i, v in kq.items() if v["can_doc_lai"] == "1") == [12, 18, 23, 27], "P2 tập can_doc_lai = 1 sai")
        ts = doc_tom_tat(d / "ket-qua.tom-tat.json")
        a_tv = sum(y.get("token_vao", 0) for y in srv_a.nhat_ky)
        a_tr = sum(y.get("token_ra", 0) for y in srv_a.nhat_ky)
        b_tv = sum(y.get("token_vao", 0) for y in srv_b.nhat_ky)
        b_tr = sum(y.get("token_ra", 0) for y in srv_b.nhat_ky)
        u1, u2 = (a_tv * 2 + a_tr * 4) / 1e6, (b_tv * 10 + b_tr * 30) / 1e6
        full = (a_tv * 10 + a_tr * 30) / 1e6
        kiem(abs(ts["bac1"]["usd"] - u1) < 2e-6 and abs(ts["bac2"]["usd"] - u2) < 2e-6, f"P2 tiền từng bậc: máy báo {ts['bac1']['usd']}/{ts['bac2']['usd']}, tính tay {u1:.6f}/{u2:.6f}")
        kiem(abs(ts["tong_usd"] - (u1 + u2)) < 4e-6, "P2 tổng tiền sai")
        kiem(abs(ts["toan_bo_bang_xin_usd"] - full) < 2e-6 and abs(ts["do_di_usd"] - (full - u1 - u2)) < 4e-6, f"P2 mức đỡ sai: {ts.get('toan_bo_bang_xin_usd')} / {ts.get('do_di_usd')}, tính tay {full:.6f}")
        b2 = ts["bac2"]
        kiem(b2["dong_len_bac"] == 8 and b2["dong_da_xong"] == 8 and b2["dong_y"] == 4 and b2["khong_dong_y"] == 2, f"P2 số dòng bậc hai/đồng ý sai: {b2}")
        kiem("8 dòng lên bậc hai" in r.stdout and "Hai model đồng ý: 4, lệch nhau: 2" in r.stdout and "đỡ" in r.stdout, "P2 tóm tắt màn hình thiếu số dòng lên bậc hai, đồng ý/lệch hoặc mức đỡ")
    finally:
        srv_a.tat()
        srv_b.tat()

    # cùng một nhà cung cấp: chỉ khai AI_MODEL_XIN và giá, URL và khoá lấy theo model rẻ
    d = thu_muc("P2-chung")
    srv = MayChuGia(hai_model).bat()
    try:
        env = moi_truong(srv.url("openai"), khoa="KHOA-CHUNG", AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="30", AI_GIA_RA_XIN_USD_1M="60")
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "10", "--hai-bac"]), env, d)
        kiem(r.returncode == 0, f"cùng nhà cung cấp: mã thoát {r.returncode}: {r.stdout[-300:]}")
        so_voi_mong_doi(doc_ket_qua(d / "ket-qua.csv"), mong, "P2 chung")
        kiem(srv.khoa_thay == {"KHOA-CHUNG"} and {y["model"] for y in srv.nhat_ky} == {"mo-hinh-re", "mo-hinh-xin"}, "cùng nhà cung cấp: khoá hoặc model sai")
    finally:
        srv.tat()

    # bậc hai hỏng thì giữ nhãn model rẻ, chạy lại chỉ làm bậc hai
    d = thu_muc("P2-bac2-hong")
    srv = MayChuGia(hai_model, loi_neu=lambda yc: ("http", 503) if yc["model"] == "mo-hinh-xin" else None).bat()
    try:
        env = moi_truong(srv.url("openai"), AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="30", AI_GIA_RA_XIN_USD_1M="60")
        cmd = ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "10", "--hai-bac", "--thu-lai", "0", "--vong-lai", "0", "--cho-dau", "0.01"])
        r = chay_lenh(MO_RONG, cmd, env, d)
        kiem(r.returncode == 2, f"bậc hai hỏng: mã thoát {r.returncode}, cần 2")
        kq = doc_ket_qua(d / "ket-qua.csv")
        for i in LUNG:
            kiem(kq[i]["nhan"] == re_fn(i)[0] and kq[i]["can_doc_lai"] == "1" and kq[i]["model_quyet"] == "re", f"bậc hai hỏng: dòng {i} phải giữ nhãn model rẻ và can_doc_lai 1")
        for i in DD:
            kiem(kq[i]["nhan"] == "" and kq[i]["do_chac"] == "loi", f"bậc hai hỏng: dòng {i} (rẻ trả sai định dạng, xịn hỏng) phải để trống")
        so_yc = len(srv.nhat_ky)
        srv.loi_neu = None
        r = chay_lenh(MO_RONG, cmd, env, d)
        kiem(r.returncode == 0, f"chạy lại bậc hai: mã thoát {r.returncode}: {r.stdout[-300:]}")
        moi = srv.nhat_ky[so_yc:]
        kiem(moi and all(y["model"] == "mo-hinh-xin" for y in moi), "chạy lại: model rẻ bị gọi lại thừa")
        kiem(sorted(i for y in moi for i in y["ids"]) == sorted(XIN), "chạy lại: bậc hai phải hỏi đúng 8 dòng")
        so_voi_mong_doi(doc_ket_qua(d / "ket-qua.csv"), mong, "P2 sau chạy lại")
    finally:
        srv.tat()

    # ngưỡng --bac-hai-tu kha_chac: dòng "khá chắc" cũng lên bậc hai, dòng "chắc" thì không
    d = thu_muc("P2-kha-chac")
    mong_kc = mong_doi_p2(XIN_KC)
    srv = MayChuGia(hai_model_kc).bat()
    try:
        env = moi_truong(srv.url("openai"), AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="30", AI_GIA_RA_XIN_USD_1M="60")
        cmd = ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "10", "--hai-bac", "--bac-hai-tu", "kha_chac"])
        r = chay_lenh(MO_RONG, cmd, env, d)
        kiem(r.returncode == 0, f"kha_chac: mã thoát {r.returncode}: {r.stdout[-300:]}")
        so_voi_mong_doi(doc_ket_qua(d / "ket-qua.csv"), mong_kc, "P2 kha_chac")
        dem_x = {}
        for y in srv.nhat_ky:
            if y["model"] == "mo-hinh-xin":
                for i in y["ids"]:
                    dem_x[i] = dem_x.get(i, 0) + 1
        kiem(dem_x == {i: 1 for i in XIN_KC}, f"kha_chac: bậc hai phải hỏi đúng 13 dòng (khá chắc, lưng chừng, lỗi định dạng), mỗi dòng một lần: {sorted(dem_x)}")
        kq = doc_ket_qua(d / "ket-qua.csv")
        kiem(all(kq[i]["model_quyet"] == "re" for i in kq if kq[i]["do_chac_re"] == "chac"), "kha_chac: có dòng model rẻ báo chắc bị đưa lên bậc hai")
        ts = doc_tom_tat(d / "ket-qua.tom-tat.json")
        kiem(ts["bac_hai_tu"] == "kha_chac" and ts["bac2"]["dong_len_bac"] == 13 and "kha_chac" in r.stdout, f"kha_chac: tóm tắt không ghi ngưỡng/số dòng: {ts.get('bac_hai_tu')} {ts['bac2']}")
        so_yc = len(srv.nhat_ky)
        r = chay_lenh(MO_RONG, cmd, env, d)
        kiem(r.returncode == 0 and len(srv.nhat_ky) == so_yc, "kha_chac: chạy lại cùng ngưỡng không được gọi API nữa")
        # đổi ngưỡng giữa chừng trên cùng tệp tiến độ: từ chối, không gọi API
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "10", "--hai-bac"]), env, d)
        kiem(r.returncode != 0 and "ngưỡng" in r.stdout + r.stderr and len(srv.nhat_ky) == so_yc, "đổi ngưỡng giữa chừng phải bị từ chối, không gọi API")
        # mặc định luong_chung: kết quả ghi ngưỡng mặc định
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "mac-dinh.csv", "--lo", "10", "--hai-bac"]), moi_truong(srv.url("openai"), AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="30", AI_GIA_RA_XIN_USD_1M="60"), d)
        kiem(doc_tom_tat(d / "mac-dinh.tom-tat.json")["bac_hai_tu"] == "luong_chung", "ngưỡng mặc định phải là luong_chung")
    finally:
        srv.tat()

    # lệnh thu của phan_loai_mo_rong.py chạy được hai bậc, ra mẫu gán tay
    d = thu_muc("P2-thu")
    srv = MayChuGia(hai_model).bat()
    try:
        env = moi_truong(srv.url("openai"), AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="30", AI_GIA_RA_XIN_USD_1M="60")
        r = chay_lenh(MO_RONG, ["thu"] + du_lieu_args(["-n", "30", "--lo", "10", "--hai-bac", "--ra", d / "ket-qua-thu.csv"]), env, d)
        kiem(r.returncode == 0, f"thu hai bậc: mã thoát {r.returncode}: {r.stdout[-300:]}")
        kq = doc_ket_qua(d / "ket-qua-thu.csv")
        mau = doc_csv_nhieu(d / "mau-thu-gan-tay.csv")
        kiem(len(kq) == 30 and len(mau) == 30 and set(kq) == {int(h["ma_dong"]) for h in mau}, "thu hai bậc: sai số dòng hoặc sai mã dòng giữa hai tệp")
        kiem(all("nhan_xin" in v and "hai_model_dong_y" in v for v in kq.values()), "thu hai bậc: thiếu cột hai model")
        kiem(sorted(i for y in srv.nhat_ky if y["model"] == "mo-hinh-xin" for i in y["ids"]) == sorted(i for i in kq if i in XIN), "thu hai bậc: bậc hai hỏi sai tập dòng")
    finally:
        srv.tat()

    # ước tính hai bậc
    d = thu_muc("P2-uoc")
    env = moi_truong("http://127.0.0.1:9/x", gia=("2", "4"), AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="2", AI_GIA_RA_XIN_USD_1M="4")

    def uoc(extra, env_):
        r = chay_lenh(MO_RONG, ["uoc-tinh"] + du_lieu_args(["--lo", "10", "--hai-bac"] + extra), env_, d)
        kiem(r.returncode == 0, f"uoc-tinh mã thoát {r.returncode}: {r.stdout[-200:]}{r.stderr[-200:]}")
        b1 = lay_usd(re.search(r"Bậc 1.*", r.stdout).group(0))
        b2 = lay_usd(re.search(r"Bậc 2.*", r.stdout).group(0))
        tong = lay_usd(re.search(r"Tổng hai bậc.*", r.stdout).group(0))
        return b1, b2, tong, r.stdout
    b1, b2, tong, _ = uoc(["--ty-le-lung-chung", "1"], env)
    kiem(abs(b2 - b1) < 2e-6 and abs(tong - 2 * b1) < 3e-6, f"ước tính: giá xịn bằng giá rẻ, tỉ lệ 100% thì bậc 2 phải bằng bậc 1: {b1} {b2} {tong}")
    b1, b2, tong, _ = uoc(["--ty-le-lung-chung", "0"], env)
    kiem(b2 == 0 and abs(tong - b1) < 2e-6, f"ước tính: tỉ lệ 0 thì bậc 2 phải bằng 0: {b2}")
    env3 = dict(env, AI_GIA_VAO_XIN_USD_1M="6", AI_GIA_RA_XIN_USD_1M="12")
    b1, b2, tong, out = uoc(["--ty-le-lung-chung", "1"], env3)
    kiem(abs(b2 - 3 * b1) < 4e-6, f"ước tính: giá xịn gấp 3 thì bậc 2 phải gấp 3: {b1} {b2}")
    tong_100_3x = tong
    kiem("giả định 100% dòng lên bậc hai" in out and ("đỡ" in out or "KHÔNG rẻ hơn" in out), "ước tính không nêu giả định tỉ lệ và so với chạy toàn bộ bằng model xịn")
    # tỉ lệ thật của mẫu
    mau = d / "ket-qua-thu.csv"
    with open(mau, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ma_dong", "nhan", "do_chac", "can_doc_lai"])
        for i in range(1, 11):
            w.writerow([i, "khen", "luong_chung" if i <= 3 else "chac", 1 if i <= 3 else 0])
    _, _, tong_mau, out = uoc(["--ty-le-tu", mau], env)
    _, _, tong_gia, _ = uoc(["--ty-le-lung-chung", "0.3"], env)
    kiem("3/10 dòng = 30%" in out, "ước tính không nêu tỉ lệ thật của mẫu (3/10 = 30%)")
    kiem(abs(tong_mau - tong_gia) < 2e-6, "dùng tỉ lệ từ mẫu phải cho cùng kết quả với --ty-le-lung-chung 0.3")
    # --ty-le-tu theo ngưỡng: mẫu 10 dòng gồm 2 lưng chừng, 3 khá chắc, 5 chắc
    mau2 = d / "ket-qua-thu-2.csv"
    with open(mau2, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ma_dong", "nhan", "do_chac", "can_doc_lai"])
        for i in range(1, 11):
            w.writerow([i, "khen", "luong_chung" if i <= 2 else ("kha_chac" if i <= 5 else "chac"), 1 if i <= 2 else 0])
    _, _, tong_l, out_l = uoc(["--ty-le-tu", mau2], env)
    _, _, tong_k, out_k = uoc(["--ty-le-tu", mau2, "--bac-hai-tu", "kha_chac"], env)
    _, _, tong_l2, _ = uoc(["--ty-le-lung-chung", "0.2"], env)
    _, _, tong_k5, _ = uoc(["--ty-le-lung-chung", "0.5", "--bac-hai-tu", "kha_chac"], env)
    kiem("2/10 dòng = 20%" in out_l and "5/10 dòng = 50%" in out_k, "ước tính --ty-le-tu không đếm theo ngưỡng (luong_chung 2/10, kha_chac 5/10)")
    kiem(abs(tong_l - tong_l2) < 2e-6 and abs(tong_k - tong_k5) < 2e-6 and tong_k > tong_l, "tổng ước tính theo ngưỡng sai")
    # trần gộp cả hai bậc: bậc 1 một mình dưới trần, hai bậc vượt trần
    tran = (b1 + tong_100_3x) / 2
    kiem(b1 < tran < tong_100_3x, "dữ liệu thử trần không hợp lệ")
    srv = MayChuGia(hai_model).bat()
    try:
        env_c = moi_truong(srv.url("openai"), gia=("2", "4"), AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="6", AI_GIA_RA_XIN_USD_1M="12")
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "ket-qua-tran.csv", "--lo", "10", "--hai-bac", "--ty-le-lung-chung", "1", "--tran-usd", f"{tran:.6f}"]), env_c, d)
        kiem(r.returncode != 0 and "vượt trần" in r.stdout + r.stderr and len(srv.nhat_ky) == 0, "trần chi phí không tính gộp hai bậc (hoặc vẫn gọi API khi ước tính đã vượt trần)")
    finally:
        srv.tat()


# ---------------------------------------------------------------- P3

def _ghi_csv(p, cot, hang):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot)
        w.writeheader()
        w.writerows(hang)


def doc_csv_nhieu(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def gan(x, k, tol=6e-4):
    return abs(float(x) - k) <= tol


def kiem_P3():
    d = thu_muc("P3")
    # 40 dòng dựng sẵn từ bảng nhầm lẫn tính tay: (nhãn tay, nhãn máy, số dòng)
    o = [("khen", "khen", 10), ("khen", "che", 2), ("khen", "khac", 1), ("che", "khen", 1), ("che", "che", 9), ("che", "khac", 2),
         ("hoi-gia", "hoi-gia", 7), ("hoi-gia", "khac", 1), ("khac", "khen", 1), ("khac", "che", 1), ("khac", "hoi-gia", 1), ("khac", "khac", 4)]
    hang = []
    for t, m, c in o:
        hang += [(t, m)] * c
    kiem(len(hang) == 40, "dữ liệu dựng sai")
    dung_i = [k for k, (t, m) in enumerate(hang) if t == m]
    sai_i = [k for k, (t, m) in enumerate(hang) if t != m]
    dc = {}
    for j, k in enumerate(dung_i):
        dc[k] = "chac" if j < 22 else ("kha_chac" if j < 28 else "luong_chung")
    for j, k in enumerate(sai_i):
        dc[k] = "chac" if j < 2 else ("kha_chac" if j < 6 else "luong_chung")
    may_h, tay_h = [], []
    for k, (t, m) in enumerate(hang):
        i = k + 1
        may_h.append({"binh_luan": f"binh luan so {i}", "ma_dong": i, "nhan": m, "do_chac": dc[k], "can_doc_lai": 1 if dc[k] == "luong_chung" else 0})
        tay_h.append({"ma_dong": i, "nhan_tay": t})
    for i in (41, 42, 43):                       # có nhãn tay nhưng máy chưa gán
        may_h.append({"binh_luan": f"binh luan so {i}", "ma_dong": i, "nhan": "", "do_chac": "loi", "can_doc_lai": 1})
        tay_h.append({"ma_dong": i, "nhan_tay": "khen"})
    for i in (44, 45):                           # máy có, tay không
        may_h.append({"binh_luan": f"binh luan so {i}", "ma_dong": i, "nhan": "khen", "do_chac": "chac", "can_doc_lai": 0})
    _ghi_csv(d / "may.csv", ["binh_luan", "ma_dong", "nhan", "do_chac", "can_doc_lai"], may_h)
    _ghi_csv(d / "tay.csv", ["ma_dong", "nhan_tay"], tay_h)
    r = chay_lenh(BAO_CAO, ["--may", d / "may.csv", "--tay", d / "tay.csv", "--nhom", VD / "nhan.txt", "--cot", "binh_luan", "--ra", d / "bc"], moi_truong("x"), d)
    kiem(r.returncode == 0, f"bao_cao mã thoát {r.returncode}: {r.stderr[-300:]}")
    bc = d / "bc"
    # tổng quát: 30/40 = 75%, Wilson 95% = 0,5981 đến 0,8581 (tính tay)
    tq = doc_csv_nhieu(bc / "tong-quat.csv")[0]
    kiem(tq["so_dong"] == "40" and tq["trung"] == "30" and gan(tq["ti_le"], 0.75), f"tổng quát sai: {tq}")
    kiem(gan(tq["tin_cay_thap"], 0.5981) and gan(tq["tin_cay_cao"], 0.8581), f"khoảng tin cậy sai: {tq['tin_cay_thap']}..{tq['tin_cay_cao']}")
    md = (bc / "bao-cao.md").read_text(encoding="utf-8")
    kiem("Trùng: 30/40 = 75.0%" in md and "Bỏ vì máy chưa gán nhãn: 3" in md and "Số dòng có nhãn gán tay: 43" in md, "bao-cao.md thiếu số tổng quát")
    kiem("Mẫu nhỏ (n=40" in md and "ước lượng" in md, "bao-cao.md không nói rõ mẫu nhỏ chỉ là ước lượng")
    # bảng nhầm lẫn
    nl = {h["nhan_tay"]: h for h in doc_csv_nhieu(bc / "nham-lan.csv")}
    cell = {(t, m): c for t, m, c in o}
    for t in NHAN:
        for m in NHAN:
            kiem(int(nl[t][m]) == cell.get((t, m), 0), f"bảng nhầm lẫn ô (tay={t}, máy={m}) = {nl[t][m]}, cần {cell.get((t, m), 0)}")
    kiem([h["nhan_tay"] for h in doc_csv_nhieu(bc / "nham-lan.csv")] == NHAN, "thứ tự nhãn không theo tệp --nhom")
    # độ đúng, độ phủ (tính tay: khen 10/12 và 10/13; che 9/12 và 9/12; hoi-gia 7/8 và 7/8; khac 4/8 và 4/7)
    tn = {h["nhan"]: h for h in doc_csv_nhieu(bc / "tung-nhan.csv")}
    mong = {"khen": (13, 12, 10, 10 / 12, 10 / 13), "che": (12, 12, 9, 0.75, 0.75), "hoi-gia": (8, 8, 7, 0.875, 0.875), "khac": (7, 8, 4, 0.5, 4 / 7)}
    for x, (st, sm, dg, dd, dp) in mong.items():
        h = tn[x]
        kiem((int(h["so_dong_tay"]), int(h["so_dong_may"]), int(h["dung"])) == (st, sm, dg) and gan(h["do_dung"], dd, 1e-4) and gan(h["do_phu"], dp, 1e-4), f"độ đúng/độ phủ nhãn {x} sai: {h}")
    # theo do_chac: chac 22/24, kha_chac 6/10, luong_chung 2/6
    dcs = {h["nhom"]: h for h in doc_csv_nhieu(bc / "theo-do-chac.csv")}
    kiem([(dcs[k]["so_dong"], dcs[k]["trung"]) for k in ("chac", "kha_chac", "luong_chung")] == [("24", "22"), ("10", "6"), ("6", "2")], f"tách theo do_chac sai: {dcs}")
    kiem(gan(dcs["chac"]["ti_le"], 22 / 24, 1e-4) and gan(dcs["luong_chung"]["ti_le"], 1 / 3, 1e-4), "tỉ lệ theo do_chac sai")
    kiem("33.3%" in md and "91.7%" in md and "KHÔNG kém hơn" not in md, "bao-cao.md thiếu nhận xét ca lưng chừng kém hơn ca chắc")
    # dòng lệch xếp theo cặp: che|khac 3, che|khen 3, hoi-gia|khac 2, khac|khen 2
    lech = doc_csv_nhieu(bc / "dong-lech.csv")
    kiem(len(lech) == 10, f"số dòng lệch {len(lech)}, cần 10")
    thu_tu, dem = [], {}
    for h in lech:
        if h["cap_nham"] not in dem:
            thu_tu.append(h["cap_nham"])
        dem[h["cap_nham"]] = dem.get(h["cap_nham"], 0) + 1
    kiem(thu_tu == ["che|khac", "che|khen", "hoi-gia|khac", "khac|khen"] and [dem[k] for k in thu_tu] == [3, 3, 2, 2], f"thứ tự cặp nhầm sai: {thu_tu} {dem}")
    kiem(md.count("- Gợi ý:") == 4 and "không tự viết lại nhãn" in md, "gợi ý sửa mô tả nhãn phải có đúng cho 4 cặp (mỗi cặp từ 2 dòng) và nói rõ không tự sửa")
    kiem(all(h["noi_dung"].startswith("binh luan so ") for h in lech), "dong-lech.csv thiếu nội dung dòng")

    # hai model: 20 dòng dựng sẵn
    cot2 = ["ma_dong", "nhan", "do_chac", "can_doc_lai", "nhan_re", "do_chac_re", "nhan_xin", "do_chac_xin", "model_quyet", "hai_model_dong_y"]
    R = [  # tay, re, dc_re (chữ), xin, dc_xin
        ("khen", "khen", "chac"), ("khen", "khen", "chac"), ("khen", "che", "kha_chac"), ("che", "che", "chac"), ("che", "che", "chac"), ("che", "che", "chac"),
        ("hoi-gia", "hoi-gia", "chac"), ("hoi-gia", "hoi-gia", "chac"), ("khac", "khac", "chac"), ("khac", "khen", "kha_chac"), ("khen", "khen", "chac"), ("che", "che", "chac")]
    X = [("khen", "che", "khen", "kha_chac"), ("khen", "khen", "khen", "chac"), ("che", "khen", "che", "chac"), ("che", "che", "khen", "kha_chac"),
         ("hoi-gia", "khac", "hoi-gia", "kha_chac"), ("khac", "khac", "khac", "chac"), ("khac", "khen", "khen", "luong_chung"), ("che", "che", "che", "chac")]
    m2, t2 = [], []
    for k, (t, rn, dcn) in enumerate(R, 1):
        m2.append({"ma_dong": k, "nhan": rn, "do_chac": dcn, "can_doc_lai": 0, "nhan_re": rn, "do_chac_re": dcn, "nhan_xin": "", "do_chac_xin": "", "model_quyet": "re", "hai_model_dong_y": ""})
        t2.append({"ma_dong": k, "nhan_tay": t})
    for k, (t, rn, xn, xd) in enumerate(X, 13):
        dy = "co" if rn == xn else "khong"
        m2.append({"ma_dong": k, "nhan": xn, "do_chac": xd, "can_doc_lai": 1 if (xd == "luong_chung" or dy == "khong") else 0, "nhan_re": rn,
                   "do_chac_re": "luong_chung", "nhan_xin": xn, "do_chac_xin": xd, "model_quyet": "xin", "hai_model_dong_y": dy})
        t2.append({"ma_dong": k, "nhan_tay": t})
    _ghi_csv(d / "may2.csv", cot2, m2)
    _ghi_csv(d / "tay2.csv", ["ma_dong", "nhan_tay"], t2)
    r = chay_lenh(BAO_CAO, ["--may", d / "may2.csv", "--tay", d / "tay2.csv", "--ra", d / "bc2"], moi_truong("x"), d)
    kiem(r.returncode == 0, f"bao_cao hai model mã thoát {r.returncode}: {r.stderr[-300:]}")
    b2 = d / "bc2"
    tq = doc_csv_nhieu(b2 / "tong-quat.csv")[0]
    kiem((tq["so_dong"], tq["trung"]) == ("20", "16") and gan(tq["tin_cay_thap"], 0.584) and gan(tq["tin_cay_cao"], 0.9193), f"hai model: tổng quát sai {tq}")
    hm = {h["nhom"]: h for h in doc_csv_nhieu(b2 / "hai-model.csv")}
    mong = {"re_moi_dong": (20, 14), "ket_qua_cuoi": (20, 16), "len_bac_hai_re": (8, 4), "len_bac_hai_xin": (8, 6), "hai_model_dong_y": (4, 3), "hai_model_lech_xin_dung": (4, 3)}
    for k, (n, tr) in mong.items():
        kiem(k in hm and (int(hm[k]["so_dong"]), int(hm[k]["trung"])) == (n, tr), f"hai model: {k} = {hm.get(k)}, cần {tr}/{n}")
    md2 = (b2 / "bao-cao.md").read_text(encoding="utf-8")
    kiem("Hai model đồng ý: 4 dòng, nhãn đúng với nhãn tay ở 3 dòng" in md2 and "model rẻ đúng 1, model xịn đúng 3, không model nào đúng 0" in md2, "hai model: câu đồng ý/lệch sai")
    dcs = {h["nhom"]: (h["so_dong"], h["trung"]) for h in doc_csv_nhieu(b2 / "theo-do-chac.csv")}
    kiem(dcs == {"chac": ("14", "14"), "kha_chac": ("5", "2"), "luong_chung": ("1", "0")}, f"hai model: theo do_chac sai {dcs}")
    lech = doc_csv_nhieu(b2 / "dong-lech.csv")
    kiem([h["cap_nham"] for h in lech] == ["che|khen", "che|khen", "khac|khen", "khac|khen"], "hai model: thứ tự cặp nhầm sai")
    kiem(not (b2 / "hai-model.csv").read_text(encoding="utf-8").strip() == "", "hai-model.csv rỗng")
    # chạy trên dữ liệu mẫu đi kèm gói
    r = chay_lenh(BAO_CAO, ["--may", VD / "ket-qua-hai-bac-mau.csv", "--tay", VD / "nhan-tay.csv", "--nhom", VD / "nhan.txt", "--cot", "binh_luan", "--ra", d / "bc3"], moi_truong("x"), d)
    kiem(r.returncode == 0 and (d / "bc3" / "hai-model.csv").exists(), f"báo cáo trên vi-du/ket-qua-hai-bac-mau.csv lỗi: {r.stdout[-200:]}{r.stderr[-200:]}")


# ---------------------------------------------------------------- K1

def kiem_K1():
    d = thu_muc("K1")
    khoa_a = "KHOAGIA" + secrets.token_hex(10)
    khoa_b = "KHOAXIN" + secrets.token_hex(10)
    srv_a = MayChuGia(hai_model, loi_theo_stt={1: ("echo", 500), 2: ("http", 429, {"Retry-After": "0"})}).bat()
    srv_b = MayChuGia(hai_model, loi_theo_stt={1: ("echo", 503)}).bat()
    srv_c = MayChuGia(hai_model, loi_neu=lambda yc: ("echo", 401)).bat()
    man_hinh = []
    try:
        env = moi_truong(srv_a.url("openai"), khoa=khoa_a, gia=("2", "4"), AI_MODEL_XIN="mo-hinh-xin", AI_API_URL_XIN=srv_b.url("openai"),
                         AI_API_KEY_XIN=khoa_b, AI_GIA_VAO_XIN_USD_1M="10", AI_GIA_RA_XIN_USD_1M="30")
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "10", "--hai-bac", "--cho-dau", "0.02", "--cho-toi-da", "0.05"]), env, d)
        kiem(r.returncode == 0, f"chạy hai bậc có lỗi tạm: mã thoát {r.returncode}: {r.stdout[-300:]}")
        man_hinh += [r.stdout, r.stderr]
        kiem("HTTP 500" in r.stdout and "HTTP 503" in r.stdout, "kịch bản không tạo được lỗi có lặp lại khoá")
        # lỗi 401 có lặp lại khoá trong thân lỗi
        d2 = thu_muc("K1-401")
        env2 = moi_truong(srv_c.url("openai"), khoa=khoa_a)
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d2 / "ket-qua.csv", "--lo", "10"]), env2, d2)
        man_hinh += [r.stdout, r.stderr]
        kiem(r.returncode == 1 and "401" in r.stdout, "kịch bản 401 không chạy như mong đợi")
        # phan_loai.py, thử và báo cáo
        d3 = thu_muc("K1-co-ban")
        r = chay_lenh(CO_BAN, ["chay"] + du_lieu_args(["--ra", d3 / "ket-qua.csv", "--lo", "20"]), moi_truong(srv_b.url("openai"), khoa=khoa_b, AI_MODEL="mo-hinh-xin"), d3)
        man_hinh += [r.stdout, r.stderr]
        r = chay_lenh(BAO_CAO, ["--may", d / "ket-qua.csv", "--tay", VD / "nhan-tay.csv", "--ra", d / "bc"], env, d)
        man_hinh += [r.stdout, r.stderr]
    finally:
        srv_a.tat()
        srv_b.tat()
        srv_c.tat()
    so_tep = 0
    for p in Path(TMP).rglob("*"):
        if p.is_file() and not p.name.startswith("."):
            so_tep += 1
            b = p.read_bytes()
            for k in (khoa_a, khoa_b):
                kiem(k.encode() not in b, f"khoá lọt vào tệp {p.relative_to(TMP)}")
    kiem(so_tep >= 10, "không tìm thấy đủ tệp ra để quét")
    for t in man_hinh:
        for k in (khoa_a, khoa_b):
            kiem(k not in t, "khoá lọt ra màn hình")
    for p in list(SC.rglob("*.py")) + [GOC / "SKILL.md"]:
        if p.exists() and re.search(r"(?i)api[_-]?key\s*[:=]\s*['\"]?[A-Za-z0-9_-]{16,}", p.read_text(encoding="utf-8")):
            raise Loi(f"có vẻ có khoá viết cứng trong {p.name}")


# ---------------------------------------------------------------- B1

def kiem_B1():
    d = thu_muc("B1")
    srv = MayChuGia(chan_ly_fn).bat()
    try:
        url = srv.url("openai")
        # a. nhãn tay trống
        _ghi_csv(d / "tay-trong.csv", ["ma_dong", "nhan_tay"], [{"ma_dong": 1, "nhan_tay": ""}])
        _ghi_csv(d / "may.csv", ["ma_dong", "nhan", "do_chac", "can_doc_lai"], [{"ma_dong": 1, "nhan": "khen", "do_chac": "chac", "can_doc_lai": 0}])
        r = chay_lenh(BAO_CAO, ["--may", d / "may.csv", "--tay", d / "tay-trong.csv", "--ra", d / "bc"], moi_truong(url), d)
        kiem(r.returncode != 0 and "nhãn tay còn trống" in r.stdout + r.stderr, "báo cáo phải từ chối nhãn tay còn trống")
        # b. thiếu cột
        _ghi_csv(d / "tay-sai.csv", ["stt", "nhan_tay"], [{"stt": 1, "nhan_tay": "khen"}, {"stt": 2, "nhan_tay": "che"}])
        r = chay_lenh(BAO_CAO, ["--may", d / "may.csv", "--tay", d / "tay-sai.csv", "--ra", d / "bc"], moi_truong(url), d)
        kiem(r.returncode != 0 and "không có cột ma_dong và số dòng không khớp" in r.stdout + r.stderr, "báo cáo phải từ chối khi tệp tay không có ma_dong và số dòng lệch")
        # c. hai bậc mà không khai AI_MODEL_XIN
        base = ["chay"] + du_lieu_args(["--ra", d / "kq.csv", "--lo", "10", "--hai-bac"])
        r = chay_lenh(MO_RONG, base, moi_truong(url, AI_GIA_VAO_XIN_USD_1M="1", AI_GIA_RA_XIN_USD_1M="1"), d)
        kiem(r.returncode != 0 and "AI_MODEL_XIN" in r.stdout + r.stderr, "thiếu AI_MODEL_XIN phải báo rõ")
        # d. có model xịn nhưng không có giá
        r = chay_lenh(MO_RONG, base, moi_truong(url, AI_MODEL_XIN="mo-hinh-xin"), d)
        kiem(r.returncode != 0 and "AI_GIA_VAO_XIN_USD_1M" in r.stdout + r.stderr, "thiếu giá model xịn phải báo rõ")
        # e. URL khác mà không có khoá riêng: không gửi khoá model rẻ sang địa chỉ khác
        r = chay_lenh(MO_RONG, base, moi_truong(url, AI_MODEL_XIN="mo-hinh-xin", AI_API_URL_XIN="http://127.0.0.1:9/khac", AI_GIA_VAO_XIN_USD_1M="1", AI_GIA_RA_XIN_USD_1M="1"), d)
        kiem(r.returncode != 0 and "AI_API_KEY_XIN" in r.stdout + r.stderr, "URL xịn khác mà thiếu khoá riêng phải bị chặn")
        # g. tỉ lệ sai
        r = chay_lenh(MO_RONG, base + ["--ty-le-lung-chung", "1.5"], moi_truong(url, AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="1", AI_GIA_RA_XIN_USD_1M="1"), d)
        kiem(r.returncode != 0 and "0 đến 1" in r.stdout + r.stderr, "--ty-le-lung-chung ngoài 0..1 phải bị từ chối")
        kiem(len(srv.nhat_ky) == 0, "các ca cấu hình sai không được gọi API")
        # f. tệp tiến độ của dữ liệu khác
        env = moi_truong(url)
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "tiep.csv", "--lo", "20"]), env, d)
        kiem(r.returncode == 0, f"chạy mồi mã thoát {r.returncode}")
        ngan = d / "ngan.csv"
        with open(VD / "binh-luan.csv", encoding="utf-8-sig", newline="") as f:
            hang = list(csv.DictReader(f))[:25]
        _ghi_csv(ngan, ["binh_luan"], hang)
        so_yc = len(srv.nhat_ky)
        r = chay_lenh(MO_RONG, ["chay", "--vao", ngan, "--cot", "binh_luan", "--nhom", VD / "nhan.txt", "--ra", d / "tiep.csv"], env, d)
        kiem(r.returncode != 0 and "không khớp" in r.stdout + r.stderr and len(srv.nhat_ky) == so_yc, "tệp tiến độ của dữ liệu khác phải bị từ chối, không gọi API")
    finally:
        srv.tat()


# ---------------------------------------------------------------- U1 U2 U3 U4: các chỗ người dùng thật đã vấp

def cau_hoi_khach():
    with open(VD / "cau-hoi-khach.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def doc_tq(p):
    return doc_csv_nhieu(p)[0]


def kiem_U1():
    d = thu_muc("U1")
    hang = cau_hoi_khach()
    nhan_tay = {i: h["Nhãn của tôi"] for i, h in enumerate(hang, 1)}
    may_nhan = dict(nhan_tay)
    may_nhan[3], may_nhan[12] = "che", "khac"            # máy sai đúng 2 dòng
    srv = MayChuGia(lambda m, i, t: (may_nhan[i], 3)).bat()
    try:
        env = moi_truong(srv.url("openai"))
        r = chay_lenh(MO_RONG, ["chay", "--vao", VD / "cau-hoi-khach.csv", "--cot", "Câu hỏi", "--nhom", VD / "nhan.txt", "--ra", d / "ket-qua.csv"], env, d)
        kiem(r.returncode == 0, f"chay trên tệp kiểu người dùng: mã thoát {r.returncode}: {r.stdout[-300:]}")
        kq = doc_csv_nhieu(d / "ket-qua.csv")
        kiem(list(kq[0].keys())[:3] == ["STT", "Câu hỏi", "Nhãn của tôi"] and kq[0]["ma_dong"] == "1" and kq[23]["ma_dong"] == "24", "kết quả phải giữ nguyên cột gốc và ma_dong là số thứ tự dòng 1..N")
    finally:
        srv.tat()
    chung = ["--nhom", VD / "nhan.txt", "--cot", "Câu hỏi"]

    def bao(ten, args):
        r = chay_lenh(BAO_CAO, ["--may", d / "ket-qua.csv", "--ra", d / ten] + [str(x) for x in args], moi_truong("x"), d)
        return r

    # cách 1: nhãn tay nằm sẵn trong tệp kết quả, tên cột gõ lệch hoa thường và dấu cách thừa
    r = bao("bc1", ["--cot-nhan-tay", "  nhãn   CỦA tôi "] + chung)
    kiem(r.returncode == 0, f"cách 1: mã thoát {r.returncode}: {r.stdout[-300:]} {r.stderr[-200:]}")
    t1 = doc_tq(d / "bc1" / "tong-quat.csv")
    kiem((t1["so_dong"], t1["trung"]) == ("24", "22"), f"cách 1: số liệu sai {t1}")
    # cách 2: tệp gốc của người dùng, không có ma_dong, ghép theo thứ tự dòng (số dòng bằng nhau, nội dung khớp)
    r = bao("bc2", ["--tay", VD / "cau-hoi-khach.csv", "--cot-nhan-tay", "Nhãn của tôi"] + chung)
    kiem(r.returncode == 0, f"cách 2: mã thoát {r.returncode}: {r.stdout[-300:]} {r.stderr[-200:]}")
    kiem(doc_tq(d / "bc2" / "tong-quat.csv") == t1 and "ghép theo thứ tự dòng" in (d / "bc2" / "bao-cao.md").read_text(encoding="utf-8")
         and "khớp từng dòng" in (d / "bc2" / "bao-cao.md").read_text(encoding="utf-8"), "cách 2: số liệu khác cách 1 hoặc báo cáo không ghi cách ghép")
    # cách 3: tệp riêng có ma_dong, nhan_tay (cách cũ)
    _ghi_csv(d / "tay-ma.csv", ["ma_dong", "nhan_tay"], [{"ma_dong": i, "nhan_tay": v} for i, v in nhan_tay.items()])
    r = bao("bc3", ["--tay", d / "tay-ma.csv"] + chung)
    kiem(r.returncode == 0 and doc_tq(d / "bc3" / "tong-quat.csv") == t1, "cách 3: số liệu khác cách 1")
    lech = doc_csv_nhieu(d / "bc1" / "dong-lech.csv")
    kiem(sorted(int(h["ma_dong"]) for h in lech) == [3, 12], "dòng lệch phải đúng là 3 và 12")
    kiem(any("ưng ý" in h["noi_dung"] for h in lech), "dong-lech.csv thiếu nội dung câu hỏi")
    # ghép theo thứ tự bị từ chối: nội dung lệch
    sai = [dict(h) for h in hang]
    sai[6]["Câu hỏi"] = "Một câu hoàn toàn khác"
    _ghi_csv(d / "tay-lech.csv", ["STT", "Câu hỏi", "Nhãn của tôi"], sai)
    r = bao("bc4", ["--tay", d / "tay-lech.csv", "--cot-nhan-tay", "Nhãn của tôi"] + chung)
    kiem(r.returncode != 0 and "TỪ CHỐI" in r.stdout + r.stderr and "dòng 7" in r.stdout + r.stderr and not (d / "bc4" / "bao-cao.md").exists(), "ghép lệch nội dung phải bị từ chối và nêu dòng 7")
    # số dòng lệch
    _ghi_csv(d / "tay-thieu.csv", ["STT", "Câu hỏi", "Nhãn của tôi"], hang[:23])
    r = bao("bc5", ["--tay", d / "tay-thieu.csv", "--cot-nhan-tay", "Nhãn của tôi"] + chung)
    kiem(r.returncode != 0 and "không khớp" in r.stdout + r.stderr, "ghép lệch số dòng phải bị từ chối")
    # không có --cot: vẫn ghép được khi số dòng bằng nhau nhưng báo chưa kiểm nội dung
    r = bao("bc6", ["--tay", VD / "cau-hoi-khach.csv", "--cot-nhan-tay", "Nhãn của tôi", "--nhom", VD / "nhan.txt"])
    kiem(r.returncode == 0 and "CHƯA kiểm được nội dung" in (d / "bc6" / "bao-cao.md").read_text(encoding="utf-8"), "ghép không --cot phải ghi rõ chưa kiểm nội dung")
    # nhãn tay gõ sai: nêu từng dòng, không tính vào so sánh
    sai = [dict(h) for h in hang]
    sai[1]["Nhãn của tôi"] = "Hoi-gia"       # khác hoa thường
    sai[8]["Nhãn của tôi"] = "hoi-gia "      # thừa dấu cách
    sai[14]["Nhãn của tôi"] = "khenn"        # gõ sai
    _ghi_csv(d / "tay-go-sai.csv", ["STT", "Câu hỏi", "Nhãn của tôi"], sai)
    r = bao("bc7", ["--tay", d / "tay-go-sai.csv", "--cot-nhan-tay", "Nhãn của tôi"] + chung)
    kiem(r.returncode == 0, f"nhãn gõ sai: mã thoát {r.returncode}: {r.stderr[-200:]}")
    o = r.stdout
    kiem("NHÃN TAY KHÔNG THUỘC DANH SÁCH" in o and "dòng 2: nhãn tay 'Hoi-gia' (gợi ý: hoi-gia)" in o and "dòng 9: nhãn tay 'hoi-gia ' (gợi ý: hoi-gia)" in o
         and "dòng 15: nhãn tay 'khenn' (không giống nhãn nào)" in o, "nhãn gõ sai: không nêu đúng từng dòng và gợi ý: " + o[:500])
    t7 = doc_tq(d / "bc7" / "tong-quat.csv")
    kiem((t7["so_dong"], t7["trung"]) == ("21", "19"), f"nhãn gõ sai: 3 dòng sai nhãn phải bị loại khỏi so sánh, số liệu {t7}")
    kiem(sorted(int(h["ma_dong"]) for h in doc_csv_nhieu(d / "bc7" / "nhan-tay-khong-hop-le.csv")) == [2, 9, 15], "nhan-tay-khong-hop-le.csv sai")
    kiem("Nhãn tay không thuộc danh sách nhãn" in (d / "bc7" / "bao-cao.md").read_text(encoding="utf-8"), "bao-cao.md thiếu mục nhãn tay không hợp lệ")


def chay_hai_bac(d, srv, extra=(), ten="ket-qua.csv"):
    env = moi_truong(srv.url("openai"), AI_MODEL_XIN="mo-hinh-xin", AI_GIA_VAO_XIN_USD_1M="30", AI_GIA_RA_XIN_USD_1M="60")
    return chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / ten, "--lo", "10", "--hai-bac", "--cho-dau", "0.02"] + list(extra)), env, d)


def kiem_U2():
    d = thu_muc("U2")
    # model rẻ báo chắc mọi dòng: 0 dòng lên bậc hai
    srv = MayChuGia(lambda m, i, t: (T[i], 3)).bat()
    try:
        r = chay_hai_bac(d, srv)
        kiem(r.returncode == 0, f"mã thoát {r.returncode}")
        o = r.stdout
        kiem("CHƯA được dùng cho dòng nào" in o and "Phân bố do_chac của model rẻ: chắc 40, khá chắc 0, lưng chừng 0" in o and "--bac-hai-tu kha_chac" in o and "đừng hiểu là model xịn" in o,
             "thiếu đoạn cảnh báo 0 dòng lên bậc hai: " + o[-700:])
        ts = doc_tom_tat(d / "ket-qua.tom-tat.json")
        kiem("CHƯA được dùng" in ts.get("canh_bao_bac_hai", "") and ts["phan_bo_do_chac_model_re"] == {"chac": 40, "kha_chac": 0, "luong_chung": 0, "loi": 0}, f"tóm tắt thiếu cảnh báo/phân bố: {ts.get('canh_bao_bac_hai')} {ts.get('phan_bo_do_chac_model_re')}")
        kiem(not [y for y in srv.nhat_ky if y["model"] == "mo-hinh-xin"], "0 dòng lên bậc hai mà vẫn gọi model xịn")
        r = chay_hai_bac(d, srv, ["--bac-hai-tu", "kha_chac"], "ket-qua-kc.csv")
        kiem("model rẻ báo chắc ở mọi dòng" in r.stdout, "ngưỡng kha_chac mà vẫn 0 dòng phải nói hai bậc không có tác dụng")
    finally:
        srv.tat()
    # chỉ 1 dòng lên bậc hai: cảnh báo nhẹ
    srv = MayChuGia(lambda m, i, t: (T[i], 1 if (m == "mo-hinh-re" and i == 5) else 3)).bat()
    try:
        r = chay_hai_bac(d, srv, [], "ket-qua-1.csv")
        kiem(r.returncode == 0 and "chỉ 1/40 dòng" in r.stdout and "CHƯA được dùng" not in r.stdout, "1 dòng lên bậc hai phải có lưu ý nhẹ, không phải cảnh báo 0 dòng")
    finally:
        srv.tat()


def kiem_U3():
    d = thu_muc("U3")
    # bậc hai: model xịn trả rỗng, số token ra bằng trần
    srv = MayChuGia(hai_model, rong_het_tran={"mo-hinh-xin"}).bat()
    try:
        r = chay_hai_bac(d, srv, ["--lo-xin", "2"])
        kiem(r.returncode == 2, f"bậc hai rỗng: mã thoát {r.returncode}, cần 2")
        o = r.stdout
        kiem("CHẨN ĐOÁN bậc 2 (model xịn)" in o and "AI_EXTRA_JSON_XIN" in o and "dùng hết token cho phần nghĩ" in o, "thiếu chẩn đoán đúng bậc 2: " + o[-800:])
        kiem(len([y for y in srv.nhat_ky if y["model"] == "mo-hinh-xin"]) == 2, "phải dừng bậc hai sau 2 lô liên tiếp hỏng (mỗi lô 1 yêu cầu), không hỏi lại thừa")
        kiem("Bậc 2 dừng sớm" in o, "thiếu thông báo dừng bậc hai sớm")
        kq = doc_ket_qua(d / "ket-qua.csv")
        for i in LUNG:
            kiem(kq[i]["nhan"] == re_fn(i)[0] and kq[i]["can_doc_lai"] == "1" and kq[i]["model_quyet"] == "re", f"dòng {i} phải giữ nhãn model rẻ và can_doc_lai 1")
        kiem(doc_tom_tat(d / "ket-qua.tom-tat.json").get("chan_doan_het_token") == {"bac2": 2}, "tóm tắt thiếu chan_doan_het_token")
    finally:
        srv.tat()
    # bậc một: model rẻ trả rỗng, chẩn đoán bậc 1 và không hỏi lại y nguyên
    d = thu_muc("U3-bac1")
    srv = MayChuGia(chan_ly_fn, rong_het_tran={"mo-hinh-re"}).bat()
    try:
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "40"]), moi_truong(srv.url("openai")), d)
        kiem(r.returncode == 2 and "CHẨN ĐOÁN bậc 1 (model rẻ)" in r.stdout and "khai AI_EXTRA_JSON để" in r.stdout, "thiếu chẩn đoán đúng bậc 1: " + r.stdout[-600:])
        kiem(len(srv.nhat_ky) == 1, f"model rẻ trả rỗng chạm trần phải không bị hỏi lại y nguyên, thực tế {len(srv.nhat_ky)} yêu cầu")
    finally:
        srv.tat()


def kiem_U4():
    d = thu_muc("U4")
    srv = MayChuGia(chan_ly_fn).bat()
    try:
        r = chay_lenh(MO_RONG, ["thu"] + du_lieu_args(["-n", "100", "--ra", d / "ket-qua-thu.csv"]), moi_truong(srv.url("openai")), d)
        kiem(r.returncode == 0 and "chỉ có 40 dòng, ít hơn -n 100: lấy hết 40 dòng" in r.stdout and "chạy thẳng lệnh chay" in r.stdout, "thu -n lớn hơn số dòng phải nói rõ lấy hết")
        kiem(len(doc_ket_qua(d / "ket-qua-thu.csv")) == 40, "thu -n 100 phải lấy hết 40 dòng")
    finally:
        srv.tat()
    kiem(len(cau_hoi_khach()) == 24 and list(cau_hoi_khach()[0].keys()) == ["STT", "Câu hỏi", "Nhãn của tôi"], "vi-du/cau-hoi-khach.csv sai cột hoặc sai số dòng")


def kiem_U5():
    d = thu_muc("U5")
    # a. tóm tắt cuối in số dòng theo nhãn (để trợ lý chép, không tự đếm); chạy bình thường thì không có cảnh báo token
    srv = MayChuGia(chan_ly_fn).bat()
    try:
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "10"]), moi_truong(srv.url("openai")), d)
        kiem(r.returncode == 0, f"U5a mã thoát {r.returncode}: {r.stdout[-300:]}")
        dem = {n: sum(1 for i in range(1, 41) if T[i] == n) for n in NHAN}
        mong = "Số dòng theo nhãn (nhãn cuối cùng): " + ", ".join(f"{n} {dem[n]}" for n in NHAN) + "."
        kiem(mong in r.stdout, f"U5a tóm tắt thiếu dòng '{mong}': " + r.stdout[-500:])
        kiem(doc_tom_tat(d / "ket-qua.tom-tat.json").get("theo_nhan") == dem, "U5a tom-tat.json thiếu hoặc sai theo_nhan")
        kiem("CHÚ Ý bậc" not in r.stdout and "canh_bao_token_ra" not in doc_tom_tat(d / "ket-qua.tom-tat.json"), "U5a token ra bình thường mà vẫn cảnh báo")
        kiem({y["max_tokens"] for y in srv.nhat_ky} == {40 * 10 + 300}, f"U5a trần token mặc định sai: {[y['max_tokens'] for y in srv.nhat_ky]}")
    finally:
        srv.tat()
    # b. token ra thực gấp hơn 3 lần ước tính (giả model nghĩ): phải in cảnh báo nêu hai số và gợi ý tắt phần nghĩ
    d = thu_muc("U5-nghi")
    srv = MayChuGia(chan_ly_fn, he_so_token=20).bat()
    try:
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "10", "--tran-usd", "5"]), moi_truong(srv.url("openai")), d)
        kiem(r.returncode == 0, f"U5b mã thoát {r.returncode}: {r.stdout[-300:]}")
        m = re.search(r"CHÚ Ý bậc 1: token ra thực tế (\d+) gấp ([0-9.]+) lần ước tính \((\d+)\)", r.stdout)
        kiem(m is not None, "U5b thiếu cảnh báo token ra thực vượt 3 lần ước tính: " + r.stdout[-700:])
        thuc = sum(y["token_ra"] for y in srv.nhat_ky)
        kiem(int(m.group(1)) == thuc and int(m.group(3)) > 0 and int(m.group(1)) > 3 * int(m.group(3)), f"U5b hai con số trong cảnh báo sai: {m.group(0)}, token ra thật {thuc}")
        kiem("reasoning_effort" in r.stdout and "tài liệu của máy chủ đó" in r.stdout, "U5b cảnh báo thiếu gợi ý tắt phần nghĩ")
        kiem(doc_tom_tat(d / "ket-qua.tom-tat.json").get("canh_bao_token_ra"), "U5b tom-tat.json thiếu canh_bao_token_ra")
    finally:
        srv.tat()
    # c. max_tokens trong AI_EXTRA_JSON ghi đè trần token của yêu cầu, và chẩn đoán nêu đúng trần thật cùng cách chữa
    d = thu_muc("U5-tran")
    srv = MayChuGia(chan_ly_fn, rong_het_tran={"mo-hinh-re"}).bat()
    try:
        r = chay_lenh(MO_RONG, ["chay"] + du_lieu_args(["--ra", d / "ket-qua.csv", "--lo", "40"]),
                      moi_truong(srv.url("openai"), AI_EXTRA_JSON='{"max_tokens":4000}'), d)
        kiem(r.returncode == 2 and len(srv.nhat_ky) == 1, f"U5c mã thoát {r.returncode}, số yêu cầu {len(srv.nhat_ky)}")
        kiem(srv.nhat_ky[0]["max_tokens"] == 4000, f"U5c AI_EXTRA_JSON max_tokens không ghi đè trần của yêu cầu: {srv.nhat_ky[0]['max_tokens']}")
        o = r.stdout
        kiem("chạm trần (4000)" in o and 'AI_EXTRA_JSON bằng {"reasoning_effort":"none"}' in o and 'AI_EXTRA_JSON bằng {"max_tokens":4000}' in o
             and "giảm --lo" in o and "tăng --het-gio" in o and "tài liệu của máy chủ đó" in o, "U5c chẩn đoán thiếu trần thật, ví dụ hoặc cách chữa: " + o[-900:])
    finally:
        srv.tat()


# ---------------------------------------------------------------- C1

def kiem_C1():
    """Chạy xong mọi lệnh ở trên mà thư mục skill của người dùng không sinh __pycache__ hay .pyc."""
    thua = [str(p.relative_to(GOC)) for p in GOC.rglob("*") if p.name == "__pycache__" or p.suffix == ".pyc"]
    kiem(not thua, "có tệp bytecode trong thư mục skill: " + ", ".join(thua[:5]))
    for ten in ("phan_loai_mo_rong.py", "bao_cao.py"):
        van = (SC / ten).read_text(encoding="utf-8")
        kiem(van.index("sys.dont_write_bytecode = True") < van.index("import argparse"), f"{ten}: dont_write_bytecode phải đặt trước các import khác")
    van = (GOC / "kiem" / "may_chu_gia.py").read_text(encoding="utf-8")
    kiem(van.index("sys.dont_write_bytecode = True") < van.index("import json"), "may_chu_gia.py: dont_write_bytecode phải đặt trước các import khác")


# ---------------------------------------------------------------- chạy

BAI = [
    ("L1", "Cơ bản: uoc-tinh", kiem_L1),
    ("L2", "Cơ bản: thu và so-sanh", kiem_L2),
    ("L3", "Cơ bản: chay và chạy tiếp", kiem_L3),
    ("P1", "Tự chạy tiếp khi đứt", kiem_P1),
    ("P2", "Hai bậc model cho ca lưng chừng", kiem_P2),
    ("P3", "Báo cáo so với nhãn gán tay", kiem_P3),
    ("K1", "Khoá giả không lọt ra tệp hay màn hình", kiem_K1),
    ("B1", "Bắt lỗi dữ liệu và cấu hình sai", kiem_B1),
    ("U1", "Báo cáo nhận nhãn tay từ tệp của người dùng, bắt nhãn gõ sai", kiem_U1),
    ("U2", "Cảnh báo khi hai bậc mà không dòng nào lên bậc hai", kiem_U2),
    ("U3", "Chẩn đoán model hết token cho phần nghĩ, dừng bậc hai sớm", kiem_U3),
    ("U4", "thu -n lớn hơn số dòng, tệp mẫu kiểu người dùng", kiem_U4),
    ("U5", "Số dòng theo nhãn ở tóm tắt, cảnh báo token ra vượt 3 lần ước tính, AI_EXTRA_JSON ghi đè trần token", kiem_U5),
    ("C1", "Không để __pycache__ trong thư mục skill", kiem_C1),
]


def main():
    global TMP
    ap = argparse.ArgumentParser(description="Bộ kiểm phan-loai-hang-loat-bang-ai", epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--chi", help="chỉ chạy các mã này, cách nhau dấu phẩy (ví dụ P1,P3)")
    a = ap.parse_args()
    TMP = tempfile.mkdtemp(prefix="plpro_")
    he = platform.system() + " " + platform.release() + ", Python " + platform.python_version()
    kq = []
    dat = chua = bo = 0
    try:
        for ma, ten, fn in BAI:
            if a.chi and ma not in a.chi.split(","):
                continue
            t0 = time.time()
            try:
                fn()
                dat += 1
                print(f"ĐẠT       {ma} {ten}", flush=True)
                kq.append({"ma": ma, "ten": ten, "ket_qua": "DAT", "ly_do": "", "he_dieu_hanh": he, "giay": round(time.time() - t0, 1)})
            except Loi as e:
                chua += 1
                print(f"CHƯA ĐẠT  {ma} {ten}: {e}", flush=True)
                kq.append({"ma": ma, "ten": ten, "ket_qua": "CHUA_DAT", "ly_do": str(e), "he_dieu_hanh": he, "giay": round(time.time() - t0, 1)})
            except subprocess.TimeoutExpired as e:
                chua += 1
                print(f"CHƯA ĐẠT  {ma} {ten}: lệnh con quá hạn giờ ({e.timeout}s)", flush=True)
                kq.append({"ma": ma, "ten": ten, "ket_qua": "CHUA_DAT", "ly_do": "quá hạn giờ", "he_dieu_hanh": he, "giay": round(time.time() - t0, 1)})
            except Exception as e:
                chua += 1
                print(f"CHƯA ĐẠT  {ma} {ten}: lỗi bất ngờ {type(e).__name__}: {e}", flush=True)
                traceback.print_exc()
                kq.append({"ma": ma, "ten": ten, "ket_qua": "CHUA_DAT", "ly_do": f"{type(e).__name__}: {e}", "he_dieu_hanh": he, "giay": round(time.time() - t0, 1)})
        print(f"KẾT QUẢ: {dat} ĐẠT, {chua} CHƯA ĐẠT, {bo} BỎ QUA")
        if a.json:
            Path(a.json).write_text(json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        if a.giu:
            print("Giữ thư mục tạm:", TMP)
        else:
            shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(0 if chua == 0 else 1)


if __name__ == "__main__":
    main()
