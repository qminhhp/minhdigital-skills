#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1: báo cáo Search Console hằng tuần cho một hoặc nhiều site, gửi bản tóm tắt qua Telegram, đặt lịch tự chạy.

  python bao_cao_tuan.py luu cau-hinh.json --site "Tên hiển thị|sc-domain:example.com|du-lieu/example" [--site ...]
  python bao_cao_tuan.py xem-cot <thư mục site hoặc tệp CSV> [--cot "clicks=Số lượt nhấp"] [--bo-qua-cot "Quốc gia"]
  python bao_cao_tuan.py luu-telegram            (đọc TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID rồi cất vào tệp cấu hình ngoài thư mục skill)
  python bao_cao_tuan.py thu-telegram [cau-hinh.json]
  python bao_cao_tuan.py chay cau-hinh.json [--khong-gui] [--gui-lai]
  python bao_cao_tuan.py dat-lich cau-hinh.json --thu cn --gio 08:00 [--xac-nhan]     (mặc định chỉ IN việc sẽ làm)
  python bao_cao_tuan.py ds-lich
  python bao_cao_tuan.py go-lich --ten <tên> [--xac-nhan]

Đường dẫn tương đối trong tệp cấu hình tính từ thư mục chứa tệp cấu hình.
Mã thoát: 0 đạt; 1 có site lỗi/không có dữ liệu hoặc Telegram chưa gửi được; 2 lỗi cấu hình hoặc cách dùng. Thiếu dữ liệu một kỳ là cảnh báo, không phải lỗi.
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
import datetime
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import mo_rong_chung as P  # noqa: E402
import gsc_so as S  # noqa: E402
import telegram_gui as T  # noqa: E402

TIEN_TO_MAC = "com.phantichgsc."
TIEN_TO_WIN = "phan-tich-gsc-"
THU = {"t2": (1, "MON"), "t3": (2, "TUE"), "t4": (3, "WED"), "t5": (4, "THU"), "t6": (5, "FRI"), "t7": (6, "SAT"), "cn": (0, "SUN")}
TEN_THU = {"t2": "Thứ Hai", "t3": "Thứ Ba", "t4": "Thứ Tư", "t5": "Thứ Năm", "t6": "Thứ Sáu", "t7": "Thứ Bảy", "cn": "Chủ Nhật"}
DO_TRE_NGAY = 3
CU_SAU_NGAY = 10      # dữ liệu cũ hơn chừng này ngày so với ngày chạy thì ghi "CŨ"


def loi(msg, ma=2):
    print("LỖI: " + msg)
    sys.exit(ma)


def lenh(*phan):
    return P.lenh_in(P.python_dang_chay(), SCRIPT_DIR / "bao_cao_tuan.py", *phan)


# ------------------------------------------------------------------ cấu hình
def doc_cau_hinh(path):
    p = Path(path)
    if not p.exists():
        loi(f"Không thấy tệp cấu hình {path}")
    try:
        with open(p, encoding="utf-8-sig") as f:
            cfg = json.load(f)
    except ValueError as e:
        loi(f"Tệp cấu hình {path} không phải JSON đúng: {e}")
    ds = cfg.get("cac_site")
    if not isinstance(ds, list) or not ds:
        loi("Cấu hình cần \"cac_site\": danh sách site, mỗi site có \"ten\" và \"du_lieu\" (thư mục chứa dữ liệu).")
    ten_thay = set()
    for i, s in enumerate(ds, 1):
        if not s.get("ten") or not s.get("du_lieu"):
            loi(f"Site thứ {i} trong cấu hình thiếu \"ten\" hoặc \"du_lieu\".")
        if s["ten"] in ten_thay:
            loi(f"Hai site cùng tên \"{s['ten']}\": mỗi site phải có tên riêng.")
        ten_thay.add(s["ten"])
    cfg.setdefault("ten", "bao-cao-tuan")
    return cfg, p.resolve().parent


def duong(base, s):
    p = Path(s)
    return p if p.is_absolute() else base / p


def cmd_luu(a):
    ds = []
    for x in a.site:
        c = [t.strip() for t in x.split("|")]
        if len(c) < 3 or not c[0] or not c[2]:
            loi(f"--site phải dạng \"Tên hiển thị|tên site trên Search Console|thư mục dữ liệu[|tệp theo dõi tiêu đề]\", nhận được: {x}")
        s = {"ten": c[0], "site": c[1], "du_lieu": c[2]}
        if len(c) > 3 and c[3]:
            s["theo_doi"] = c[3]
        ds.append(s)
    cfg = {"ten": a.ten or "bao-cao-tuan", "cac_site": ds, "ra": {"thu_muc": a.ra_thu_muc},
           "telegram": {"gui": not a.khong_telegram}, "keo_truoc": a.keo_truoc}
    if a.cot:
        cfg["cot"] = dict(x.split("=", 1) for x in a.cot)
    if a.bo_qua_cot:
        cfg["bo_qua_cot"] = a.bo_qua_cot
    p = Path(a.cau_hinh)
    p.parent.mkdir(parents=True, exist_ok=True)
    P.ghi_nguyen_tu(p, json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
    print("Đã lưu cấu hình:", p.resolve())
    print("Bước tiếp: " + lenh("chay", p.resolve(), "--khong-gui"))


def la_thu_muc_site(d):
    """Thư mục có vẻ là một site: có 90-ngay, 7-ngay hoặc ít nhất một tệp CSV đúng tên."""
    return d.is_dir() and ((d / "90-ngay").is_dir() or (d / "7-ngay").is_dir() or any((d / t).is_file() for t in P.TEP))


def cmd_tao_cau_hinh(a):
    goc = Path(a.thu_muc).resolve()
    if not goc.is_dir():
        loi(f"Không thấy thư mục {goc}")
    if la_thu_muc_site(goc):
        cac = [goc]
    else:
        cac = [d for d in sorted(goc.iterdir()) if not d.name.startswith(".") and la_thu_muc_site(d)]
    if not cac:
        loi(f"Không thấy thư mục site nào trong {goc}. Mỗi site phải là một thư mục con có 90-ngay/<ngày>/ (hoặc 7-ngay/<ngày>/), "
            "hoặc có sẵn các tệp CSV đúng tên (trang-ky-nay.csv, trang-ky-truoc.csv...). Xem mục Định dạng tệp dữ liệu trong SKILL.md.")
    p = Path(a.cau_hinh) if a.cau_hinh else goc / "cau-hinh.json"
    if p.exists() and not a.ghi_de:
        loi(f"Đã có {p}: không ghi đè (có thể bạn đã sửa tay). Thêm --ghi-de nếu muốn tạo lại.")
    base = p.resolve().parent
    ds = []
    for d in cac:
        try:
            rel = str(d.relative_to(base))        # nằm trong thư mục chứa cấu hình thì ghi đường dẫn tương đối, không thì đường dẫn đầy đủ
        except ValueError:
            rel = str(d)
        ds.append({"ten": d.name, "site": "", "du_lieu": rel.replace("\\", "/")})
    cfg = {"ten": a.ten or "bao-cao-tuan", "cac_site": ds, "ra": {"thu_muc": a.ra_thu_muc},
           "telegram": {"gui": not a.khong_telegram}, "keo_truoc": False}
    if a.cot:
        cfg["cot"] = dict(x.split("=", 1) for x in a.cot)
    if a.bo_qua_cot:
        cfg["bo_qua_cot"] = a.bo_qua_cot
    p.parent.mkdir(parents=True, exist_ok=True)
    P.ghi_nguyen_tu(p, json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
    print(f"Dò thấy {len(cac)} site trong {goc}:")
    van_de = 0
    try:
        anh_xa = P.phan_tich_anh_xa(a.cot)
    except P.LoiCot as e:
        loi(str(e))
    for d in cac:
        bans = P.tim_ban_chup(d, "90")
        if bans:
            b = bans[-1]
            ngay = f"{len(bans)} lần kéo, mới nhất {P.dmy(b['ngay'])}{' (ngày theo giờ sửa tệp)' if b['theo_gio_sua'] else ''}"
            tep = [(b["thu_muc"] / t, k) for t, k in P.TEP.items() if (b["thu_muc"] / t).is_file()]
        else:
            ngay, tep = "chưa có lần kéo 90 ngày nào (chỉ có 7-ngay?)", []
        con = []
        for f, kieu in tep:
            try:
                P.doc_bang(f, kieu, anh_xa, a.bo_qua_cot or [])
            except P.LoiCot as e:
                con.append(f"{f.name}: {str(e)[:200]}")
        print(f"- {d.name}: {ngay}; {len(tep)} tệp CSV nhận được" + (f"; CỘT LẠ: {' | '.join(con)}" if con else ""))
        van_de += bool(con)
    print("Trường \"site\" để trống: báo cáo chạy từ tệp có sẵn, không kéo dữ liệu từ Search Console (muốn kéo tự động thì điền tên site đúng như `liet-ke` rồi dùng keo_truoc).")
    print("Đã lưu cấu hình:", p.resolve())
    if van_de:
        print("Bước tiếp: hỏi người dùng các cột lạ ở trên (hoặc chạy " + lenh("xem-cot", "<thư mục site>") + "), thêm --cot hoặc --bo-qua-cot rồi tạo lại cấu hình với --ghi-de.")
        sys.exit(1)
    print("Bước tiếp: " + lenh("chay", p.resolve(), "--khong-gui"))


# ------------------------------------------------------------------ xem cột
def cmd_xem_cot(a):
    p = Path(a.duong_dan)
    try:
        anh_xa = P.phan_tich_anh_xa(a.cot)
    except P.LoiCot as e:
        loi(str(e))
    if p.is_file():
        kieu = a.kieu or P.TEP.get(p.name)
        if not kieu:
            loi("Không đoán được loại tệp từ tên. Thêm --kieu truy-van-trang | truy-van | trang | thang.")
        tep = [(p, kieu)]
    elif p.is_dir():
        bans = P.tim_ban_chup(p, "90")
        if not bans:
            loi(f"Không thấy lần kéo dữ liệu nào trong {p} (cần thư mục con 90-ngay/<ngày>/ hoặc tệp CSV nằm thẳng trong đó).")
        b = bans[-1]
        print(f"Lần kéo mới nhất: {P.dmy(b['ngay'])}{' (ngày theo giờ sửa tệp)' if b['theo_gio_sua'] else ''} ({b['thu_muc']})")
        tep = [(b["thu_muc"] / t, k) for t, k in P.TEP.items() if (b["thu_muc"] / t).is_file()]
    else:
        loi(f"Không thấy {p}")
    van_de = 0
    for f, kieu in tep:
        print(f"== {f.name} (loại {kieu}) ==")
        try:
            hang, cb = P.doc_bang(f, kieu, anh_xa, a.bo_qua_cot)
        except P.LoiCot as e:
            print("CẦN XỬ LÝ: " + str(e))
            van_de += 1
            continue
        txt = P._doc_chu(f)
        d = P._dau_phan_cach(txt.splitlines()[0])
        for h in next(csv.reader([txt.splitlines()[0]], delimiter=d)):
            n = P.chuan_ten_cot(h)
            nguoc = {P.chuan_ten_cot(v): k for k, v in anh_xa.items()}
            ten = nguoc.get(n) or next((k for k in P.CHUAN if n in P.ALIAS_CHUAN[k]), None)
            print(f"  '{h}' -> {ten if ten else '(bỏ qua có chủ ý)'}")
        print(f"  Đọc được {len(hang)} dòng." + ("".join("\n  Chú ý: " + c for c in cb)))
    if van_de:
        print(f"KẾT QUẢ: {van_de} tệp cần xử lý trước khi chạy báo cáo.")
        print("Bước tiếp: hỏi người dùng cột lạ là cột nào (hoặc có bỏ qua được không), rồi chạy lại lệnh này kèm --cot hoặc --bo-qua-cot. "
              "Không tự sửa tệp của người dùng.")
        sys.exit(1)
    print("KẾT QUẢ: mọi cột đã nhận đủ.")
    print("Bước tiếp: " + lenh("chay", "<tệp cấu hình>", "--khong-gui"))


# ------------------------------------------------------------------ Telegram
def cmd_luu_telegram(a):
    try:
        p = T.luu_cau_hinh()
    except T.LoiTelegram as e:
        loi(str(e) + " Đặt biến rồi chạy lại. Mac: export TELEGRAM_BOT_TOKEN=... ; Windows PowerShell: $env:TELEGRAM_BOT_TOKEN='...' (cả TELEGRAM_CHAT_ID).")
    print(f"Đã cất token và mã nhóm vào {p} (ngoài thư mục skill, không in token). Đừng đưa tệp này lên GitHub hay gửi cho ai.")
    print("Bước tiếp: " + lenh("thu-telegram"))


def cmd_thu_telegram(a):
    tg = {}
    if a.cau_hinh:
        cfg, _ = doc_cau_hinh(a.cau_hinh)
        tg = cfg.get("telegram") or {}
    try:
        c = T.doc_cau_hinh(tg)
    except T.LoiTelegram as e:
        loi(str(e))
    if not c["token"] or not c["chat"]:
        loi("Chưa có token hoặc mã nhóm Telegram. Chạy luu-telegram (sau khi đặt TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID).")
    kq = T.gui("Thử kết nối: báo cáo Search Console tuần sẽ được gửi vào nhóm này.", c, cho=(a.cho_thu_lai,))
    print(("ĐÃ GỬI tin thử." if kq["ok"] else "CHƯA GỬI được: " + kq["mo_ta"]) + f" (token lấy từ {c['nguon_token']})")
    sys.exit(0 if kq["ok"] else 1)


# ------------------------------------------------------------------ kéo trước (OAuth)
def keo_truoc(site, cfg, base, hom):
    """Nếu đã đăng nhập OAuth thì kéo dữ liệu mới. Trả list ghi chú. Lỗi kéo không làm dừng báo cáo: dùng dữ liệu có sẵn và nói rõ."""
    ghi = []
    if not site.get("site"):
        return ["không kéo được: site chưa khai tên trên Search Console (trường \"site\"), dùng dữ liệu có sẵn"]
    if not (P.THU_MUC_CAU_HINH / "token.json").is_file():
        return ["chưa đăng nhập OAuth (không thấy token.json) nên bỏ qua bước kéo, dùng dữ liệu có sẵn"]
    ket = hom - datetime.timedelta(days=DO_TRE_NGAY)
    goc = duong(base, site["du_lieu"])
    viec = [("90-ngay", [])]
    if site.get("theo_doi") and duong(base, site["theo_doi"]).is_file():
        viec.append(("7-ngay", ["--ngay", "7"]))
    for ten, them in viec:
        dich = goc / ten / ket.isoformat()
        if dich.is_dir() and any(dich.glob("*.csv")):
            ghi.append(f"{ten}: đã có lần kéo ngày {P.dmy(ket)}, không kéo lại")
            continue
        tam = dich.with_name(dich.name + ".dang-keo")
        shutil.rmtree(tam, ignore_errors=True)
        cmd = [sys.executable, str(SCRIPT_DIR / "gsc.py"), "keo", "--site", site["site"], "--ra", str(tam), *them]
        try:
            p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=int(cfg.get("han_keo_giay", 1800)),
                               env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
            out = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
            ok = p.returncode == 0 and any(tam.glob("*.csv"))
        except subprocess.TimeoutExpired:
            out, ok = "quá hạn giờ kéo", False
        if ok:
            dich.parent.mkdir(parents=True, exist_ok=True)
            os.replace(tam, dich)
            ghi.append(f"{ten}: đã kéo dữ liệu mới đến {P.dmy(ket)}")
        else:
            shutil.rmtree(tam, ignore_errors=True)
            cuoi = [x for x in out.strip().splitlines() if x.strip()][-1:] or ["không rõ"]
            ghi.append(f"{ten}: kéo lỗi ({P.che_bi_mat(cuoi[0])[:150]}), dùng dữ liệu cũ")
    return ghi


# ------------------------------------------------------------------ nội dung
def xu_huong_vi_tri(nay, truoc):
    d = nay - truoc
    if abs(d) < 0.05:
        return "vị trí gần như giữ nguyên"
    return f"vị trí {P.so(nay, 1)} ({'tốt hơn' if d < 0 else 'kém hơn'} {P.so(abs(d), 1)})"


def dong_dau(info):
    tn, tt = info["t_nay"], info.get("t_truoc")
    if not tt:
        return f"28 ngày: click {P.so(tn['click'])}, hiển thị {P.so(tn['hien_thi'])}, CTR {P.so(tn['ctr'], 2)}%, vị trí {P.so(tn['vi_tri'], 1)}"
    return (f"28 ngày: click {P.so(tn['click'])} ({P.pct_doi(tn['click'], tt['click'])}), hiển thị {P.so(tn['hien_thi'])} "
            f"({P.pct_doi(tn['hien_thi'], tt['hien_thi'])}), CTR {P.so(tn['ctr'], 2)}%, {xu_huong_vi_tri(tn['vi_tri'], tt['vi_tri'])}")


def dong_7_ngay(info):
    """Dòng so 7 ngày với 7 ngày liền trước (chỉ khi có hai lần kéo 7 ngày cách đúng 7 ngày), hoặc None."""
    b = info.get("bay_ngay")
    if not b:
        return None
    n, t = b["nay"], b["truoc"]
    return (f"7 ngày đến {P.dmy(b['den_ngay'])} so với 7 ngày đến {P.dmy(b['den_ngay_truoc'])}: click {P.so(n['click'])} ({P.pct_doi(n['click'], t['click'])}), "
            f"hiển thị {P.so(n['hien_thi'])} ({P.pct_doi(n['hien_thi'], t['hien_thi'])}) (tính trên các dòng từ khoá x trang, thấp hơn tổng thật)")


def moc_ngay(cac):
    """Ngày dữ liệu mới nhất trong các site (None nếu không site nào có)."""
    ds = [c["ban"]["ngay"] for c in cac if c.get("ban")]
    return max(ds) if ds else None


def tieu_de_hai_ky(cac):
    """Câu nói rõ báo cáo so hai kỳ 28 ngày, không phải tuần với tuần, kèm khoảng ngày thật."""
    m = moc_ngay(cac)
    if m is None:
        return "So sánh 28 ngày với 28 ngày liền trước (không phải tuần với tuần)."
    a, b, c, d = S.khoang_28(m)
    khac = len({x["ban"]["ngay"] for x in cac if x.get("ban")}) > 1
    return (f"So sánh 28 ngày tới {P.dmy(m)} so với 28 ngày trước đó (không phải tuần với tuần): kỳ này {P.dmy(a)} đến {P.dmy(b)}, kỳ trước {P.dmy(c)} đến {P.dmy(d)}."
            + (" Các site có ngày dữ liệu khác nhau, xem 'dữ liệu đến' ở từng site." if khac else ""))


def mo_ta_trang(d):
    pct = "" if d["doi_pct"] is None else f", {P.pct_doi(d['click_nay'], d['click_truoc'])}"
    nhan = f" [trang {d['loai']}]" if d["loai"] else ""
    return f"{S.duong_ngan(d['trang'])} {'+' if d['doi'] > 0 else ''}{d['doi']} click{pct}{nhan}"


def khoi_site(i, info, hom, muc):
    """Các dòng chữ của một site. muc 2 đủ, 1 gọn, 0 chỉ dòng đầu và cảnh báo. Cảnh báo thiếu/lỗi luôn có mặt."""
    L = [f"{i}) {info['ten']}"]
    if info.get("loi"):
        L.append("LỖI: " + info["loi"])
        return L
    ban = info["ban"]
    tuoi = (hom - ban["ngay"]).days
    gio = " (ngày theo giờ sửa tệp)" if ban["theo_gio_sua"] else ""
    cu = f", CŨ {tuoi} ngày so với ngày chạy" if tuoi > CU_SAU_NGAY else ""
    L.append(f"Dữ liệu đến {P.dmy(ban['ngay'])}{gio}{cu}")
    if "t_nay" in info:
        L.append(dong_dau(info))
    if muc >= 1 and dong_7_ngay(info):
        L.append(dong_7_ngay(info))
    for t in info["thieu"]:
        L.append("THIẾU DỮ LIỆU: " + t + (", nên chưa so được hai kỳ" if t.startswith("kỳ") else ""))
    if muc >= 1:
        for d in info.get("giam", [])[: 2 if muc == 2 else 1]:
            L.append("Tụt: " + mo_ta_trang(d))
        for d in info.get("tang", [])[: 2 if muc == 2 else 1]:
            L.append("Tăng: " + mo_ta_trang(d))
    if muc >= 2:
        for c in info.get("co_hoi", [])[:2]:
            L.append(f"Cơ hội: \"{c['tu_khoa']}\" hạng {P.so(c['vi_tri'], 1)}, thêm khoảng {P.so(c['them_click_neu_len_top3_moi_90_ngay'])} click/90 ngày nếu lên top 3")
        if len(info.get("xu_huong", [])) >= 2:
            L.append("Click 28 ngày theo các lần kéo: " + " > ".join(f"{d.strftime('%d/%m')} {P.so(c)}" for d, c in info["xu_huong"]))
    if info.get("theo_doi"):
        L.append("Theo dõi tiêu đề: " + info["theo_doi"])
    for g in info.get("ghi_chu", []):
        L.append("Ghi chú: " + g)
    for c in info.get("canh_bao", []):
        L.append("Chú ý: " + c)
    return L


def dung_tin(cac, hom, tuan, gioi_han):
    """Tin Telegram. Thử đủ, rồi gọn, rồi chỉ dòng đầu; vẫn dài thì bỏ bớt site và ghi rõ đã bỏ. Không bao giờ vượt gioi_han."""
    m = moc_ngay(cac)
    dau = [f"Báo cáo Search Console tuần từ {P.dmy(tuan)} (chạy {P.dmy(hom)})",
           f"{len(cac)} site. So sánh 28 ngày" + (f" tới {P.dmy(m)}" if m else "") + " với 28 ngày trước đó (không phải tuần với tuần)"]
    thieu = sum(1 for c in cac if c.get("loi") or c.get("thieu"))
    chan = ([f"Có {thieu} site thiếu dữ liệu hoặc lỗi, xem các dòng THIẾU và LỖI ở trên."] if thieu else [])
    for muc in (2, 1, 0):
        khoi = [khoi_site(i, c, hom, muc) for i, c in enumerate(cac, 1)]
        txt = "\n".join(dau) + "\n\n" + "\n\n".join("\n".join(k) for k in khoi) + ("\n\n" + "\n".join(chan) if chan else "")
        if len(txt) <= gioi_han:
            return txt, muc, 0
    prob = [i for i, c in enumerate(cac) if c.get("loi") or c.get("thieu")]
    thu_tu = prob + [i for i in range(len(cac)) if i not in prob]        # site có vấn đề đứng trước để không bao giờ bị cắt mất
    khoi = [khoi_site(i + 1, cac[i], hom, 0) for i in thu_tu]
    chan_cuoi = lambda n: f"… còn {n} site chưa hiện vì tin Telegram có giới hạn độ dài. Xem báo cáo đầy đủ trên máy."
    for k in range(len(khoi), -1, -1):
        txt = "\n".join(dau) + "\n\n" + "\n\n".join("\n".join(x) for x in khoi[:k]) + ("\n\n" if k else "") + chan_cuoi(len(khoi) - k)
        if len(txt) <= gioi_han:
            return txt, 0, len(khoi) - k
    return (txt[:gioi_han]), 0, len(khoi)


def bao_cao_md(cfg, cac, hom, tuan, ghi_keo):
    md = [f"# Báo cáo Search Console hằng tuần", "",
          f"Tuần bắt đầu từ Chủ Nhật {P.dmy(tuan)}, chạy ngày {P.dmy(hom)}. {len(cac)} site.", "", tieu_de_hai_ky(cac), ""]
    for i, c in enumerate(cac, 1):
        md.append(f"## {i}. {c['ten']}")
        md.append("")
        if c.get("loi"):
            md += [f"**LỖI:** {c['loi']}", ""]
            continue
        ban = c["ban"]
        tuoi = (hom - ban["ngay"]).days
        md.append(f"Dữ liệu đến {P.dmy(ban['ngay'])}{' (ngày theo giờ sửa tệp)' if ban['theo_gio_sua'] else ''}"
                  f"{', **CŨ ' + str(tuoi) + ' ngày so với ngày chạy**' if tuoi > CU_SAU_NGAY else ''}; có {c['so_lan_keo']} lần kéo trong thư mục.")
        md.append("")
        for t in c["thieu"]:
            md.append(f"**THIẾU DỮ LIỆU:** {t}")
        if "t_nay" in c:
            md.append(dong_dau(c))
            if dong_7_ngay(c):
                md.append(dong_7_ngay(c))
            md.append("")
        if c.get("giam") or c.get("tang"):
            md += ["| Trang | Click kỳ trước | Click kỳ này | Đổi | Hướng |", "|---|---|---|---|---|"]
            for d in c.get("giam", [])[:10] + c.get("tang", [])[:10]:
                md.append(f"| {S.duong_ngan(d['trang'], 60)} | {d['click_truoc']} | {d['click_nay']} | {d['doi']:+d} | {'tăng' if d['doi'] > 0 else 'tụt'}{(' (' + d['loai'] + ')') if d['loai'] else ''} |")
            md.append("")
        if c.get("co_hoi"):
            md += ["Cơ hội nhanh (vị trí 4 đến 20, thêm click nếu lên top 3, 90 ngày):", "",
                   "| Từ khoá | Vị trí | Hiển thị | Click | Thêm click |", "|---|---|---|---|---|"]
            for x in c["co_hoi"][:10]:
                md.append(f"| {x['tu_khoa']} | {x['vi_tri']} | {x['hien_thi']} | {x['click']} | {x['them_click_neu_len_top3_moi_90_ngay']} |")
            md.append("")
        if c["xu_huong"]:
            md.append("Click 28 ngày theo các lần kéo: " + ", ".join(f"{P.dmy(d)}: {c_}" for d, c_ in c["xu_huong"]))
            md.append("")
        if c.get("theo_doi"):
            md += ["Theo dõi tiêu đề: " + c["theo_doi"], ""]
        for g in c.get("ghi_chu", []):
            md.append("Ghi chú: " + g)
        for cb in c.get("canh_bao", []):
            md.append("Chú ý: " + cb)
        md.append("")
    md += ["---", "Số liệu lấy từ các tệp CSV Search Console đã kéo về. Search Console chậm vài ngày và giấu một phần từ khoá hiếm. "
           "\"Thêm click nếu lên top 3\" là trần lý thuyết, không phải dự báo."]
    return "\n".join(md) + "\n"


CSV_COT = ["site", "trang_thai", "ngay_du_lieu", "click_nay", "click_truoc", "doi_click_pct", "hien_thi_nay", "hien_thi_truoc",
           "ctr_nay", "ctr_truoc", "vi_tri_nay", "vi_tri_truoc", "so_trang_tut", "so_trang_tang", "so_co_hoi", "ghi_chu"]


def hang_csv(c):
    if c.get("loi"):
        return {"site": c["ten"], "trang_thai": "LỖI", "ghi_chu": c["loi"]}
    r = {"site": c["ten"], "ngay_du_lieu": c["ban"]["ngay"].isoformat(), "so_co_hoi": len(c.get("co_hoi", [])),
         "ghi_chu": "; ".join(c["thieu"] + c.get("ghi_chu", []))}
    r["trang_thai"] = "THIẾU DỮ LIỆU" if c["thieu"] else "ĐỦ"
    if "t_nay" in c:
        n = c["t_nay"]
        r.update(click_nay=n["click"], hien_thi_nay=n["hien_thi"], ctr_nay=round(n["ctr"], 2), vi_tri_nay=round(n["vi_tri"], 1))
    if "t_truoc" in c:
        t, n = c["t_truoc"], c["t_nay"]
        r.update(click_truoc=t["click"], hien_thi_truoc=t["hien_thi"], ctr_truoc=round(t["ctr"], 2), vi_tri_truoc=round(t["vi_tri"], 1),
                 doi_click_pct=(round(100.0 * (n["click"] - t["click"]) / t["click"], 1) if t["click"] else ""),
                 so_trang_tut=len(c.get("giam", [])), so_trang_tang=len(c.get("tang", [])))
    return r


# ------------------------------------------------------------------ chạy
def doc_trang_thai(p):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def cmd_chay(a):
    cfg, base = doc_cau_hinh(a.cau_hinh)
    hom = P.hom_nay(a.hom_nay)
    tuan = P.chu_nhat_dau_tuan(hom)
    ra = duong(base, (cfg.get("ra") or {}).get("thu_muc") or "ket-qua")
    ra.mkdir(parents=True, exist_ok=True)
    cot_chung, bo_qua_chung = cfg.get("cot") or {}, cfg.get("bo_qua_cot") or []
    cac, ghi_keo_tong = [], []
    try:
        theo_doi_mod = __import__("tieu_de")
    except Exception:  # noqa: BLE001
        theo_doi_mod = None
    for s in cfg["cac_site"]:
        info = {"ten": s["ten"], "ghi_chu": []}
        try:
            if cfg.get("keo_truoc") and not a.khong_keo:
                for g in keo_truoc(s, cfg, base, hom):
                    info["ghi_chu"].append(g)
            anh_xa = dict(cot_chung, **(s.get("cot") or {}))
            P.phan_tich_anh_xa([f"{k}={v}" for k, v in anh_xa.items()])
            t = S.tom_site(duong(base, s["du_lieu"]), anh_xa, list(bo_qua_chung) + list(s.get("bo_qua_cot") or []))
            if not t["co_du_lieu"]:
                info["loi"] = f"KHÔNG CÓ DỮ LIỆU trong \"{duong(base, s['du_lieu'])}\" (cần thư mục 90-ngay/<ngày>/ hoặc tệp CSV)"
            else:
                info.update(t)
                info["ghi_chu"] = info.get("ghi_chu", [])
                if s.get("theo_doi") and theo_doi_mod and duong(base, s["theo_doi"]).is_file():
                    info["theo_doi"] = theo_doi_mod.tom_tat_theo_doi(duong(base, s["theo_doi"]))
        except P.LoiCot as e:
            info["loi"] = str(e)
        except Exception as e:  # noqa: BLE001
            info["loi"] = f"{type(e).__name__}: {P.che_bi_mat(str(e))[:200]}"
        cac.append(info)
    for ten, ds in S.ghi_thieu_lan_keo(cac).items():
        c = next(x for x in cac if x["ten"] == ten)
        if ds:
            c.setdefault("thieu", []).extend(ds)
            c["thieu_lan_keo"] = list(ds)

    # tệp kết quả
    ngay_s = hom.isoformat()
    md_p, csv_p = ra / f"bao-cao-tuan-{ngay_s}.md", ra / f"bao-cao-tuan-{ngay_s}.csv"
    P.ghi_nguyen_tu(md_p, bao_cao_md(cfg, cac, hom, tuan, []))
    P.ghi_csv(csv_p, CSV_COT, [hang_csv(c) for c in cac])
    gioi_han = max(300, min(a.gioi_han_tin or T.GIOI_HAN_TIN, T.GIOI_HAN_TELEGRAM))
    tin, muc, bo = dung_tin(cac, hom, tuan, gioi_han)

    # in kết quả từng site
    loi_that = sum(1 for c in cac if c.get("loi"))
    thieu = sum(1 for c in cac if c.get("thieu"))
    print(f"Báo cáo tuần (Chủ Nhật {P.dmy(tuan)}), {len(cac)} site, ngày chạy {P.dmy(hom)}")
    for c in cac:
        for g in c.get("ghi_chu", []):
            print(f"  [{c['ten']}] {g}")
    print("Đã ghi:", md_p)
    print("Đã ghi:", csv_p)

    # Telegram
    gui_cfg = (cfg.get("telegram") or {}).get("gui", True) and not a.khong_gui
    tt_telegram, tg_ok, chan_buoc = "không gửi (người dùng tắt hoặc dùng --khong-gui)", True, None
    p_tt = ra / "trang-thai.json"
    nk = ra / "nhat-ky" / (P.slug(cfg["ten"]) + ".csv")
    if gui_cfg:
        try:
            tgc = T.doc_cau_hinh(cfg.get("telegram"))
        except T.LoiTelegram as e:
            loi(str(e))
        with P.khoa_tep(p_tt):
            tt = doc_trang_thai(p_tt)
            da = (tt.get("tuan") or {}).get(tuan.isoformat())
            if da and da.get("da_gui") and not a.gui_lai:
                tt_telegram = f"ĐÃ GỬI tuần này lúc {da.get('luc', '?')}, không gửi lại (thêm --gui-lai nếu muốn gửi nữa)"
            elif not tgc["token"] or not tgc["chat"]:
                tg_ok = False
                tt_telegram = "CHƯA GỬI: chưa có token hoặc mã nhóm Telegram"
                chan_buoc = "Bước tiếp: hỏi người dùng có muốn gửi Telegram không. Nếu có: đặt TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID trong cửa sổ lệnh rồi chạy " + lenh("luu-telegram") + " , sau đó chạy lại " + lenh("chay", Path(a.cau_hinh).resolve())
            else:
                kq = T.gui(tin, tgc, cho=(a.cho_thu_lai,))
                if kq["ok"]:
                    tt_telegram = f"ĐÃ GỬI 1 tin ({len(tin)} ký tự, thử {kq['so_lan']} lần, token lấy từ {tgc['nguon_token']})"
                    tt.setdefault("tuan", {})[tuan.isoformat()] = {"da_gui": True, "luc": datetime.datetime.now().isoformat(timespec="seconds"),
                                                                    "so_ky_tu": len(tin), "chu_ky": hashlib.sha1(tin.encode("utf-8")).hexdigest()[:12]}
                    P.ghi_nguyen_tu(p_tt, json.dumps(tt, ensure_ascii=False, indent=1) + "\n")
                else:
                    tg_ok = False
                    tt_telegram = "CHƯA GỬI: " + P.che_bi_mat(kq["mo_ta"], (tgc["token"],)) + f" (đã thử {kq['so_lan']} lần)"
                    chan_buoc = "Bước tiếp: báo người dùng lỗi Telegram ở trên; sửa nguyên nhân rồi chạy lại đúng lệnh cũ (lần chạy lại chỉ gửi phần chưa gửi): " + lenh("chay", Path(a.cau_hinh).resolve())
    try:
        with P.khoa_tep(nk):
            moi = not nk.exists()
            with open(nk, "a", encoding="utf-8-sig" if moi else "utf-8", newline="") as f:
                w = csv.writer(f)
                if moi:
                    w.writerow(["thoi_gian", "tuan", "so_site", "site_loi", "site_thieu", "telegram", "so_ky_tu_tin"])
                w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), tuan.isoformat(), len(cac), loi_that, thieu, tt_telegram[:80], len(tin)])
    except (OSError, TimeoutError) as e:
        print("CHÚ Ý: không ghi được nhật ký:", type(e).__name__)

    print("")
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    print(f"Báo cáo tuần: {len(cac)} site, dữ liệu mới nhất theo từng site như dưới đây.")
    print(tieu_de_hai_ky(cac))
    for i, c in enumerate(cac, 1):
        if c.get("loi"):
            print(f"- {c['ten']}: LỖI. {c['loi']}")
            continue
        t = c.get("t_nay")
        dong = f"- {c['ten']}: dữ liệu đến {P.dmy(c['ban']['ngay'])}"
        if t:
            tr = c.get("t_truoc")
            dong += f", 28 ngày click {P.so(t['click'])}" + (f" ({P.pct_doi(t['click'], tr['click'])} so với 28 ngày trước)" if tr else "")
            dong += f", hiển thị {P.so(t['hien_thi'])}" + (f" ({P.pct_doi(t['hien_thi'], tr['hien_thi'])})" if tr else "")
            if tr:
                dong += f", {len(c.get('giam', []))} trang tụt mạnh, {len(c.get('tang', []))} trang tăng mạnh"
            dong += f", {len(c.get('co_hoi', []))} cơ hội nhanh"
        gap = c.get("thieu_lan_keo", [])
        kia = [x for x in c["thieu"] if x not in gap]
        if kia:
            dong += ". THIẾU DỮ LIỆU: " + "; ".join(kia)
        print(dong)
        if dong_7_ngay(c):
            print("    " + dong_7_ngay(c))
        for g in gap:
            print("  THIẾU DỮ LIỆU: " + g)
        for cb in c.get("canh_bao", []):
            print("  CẢNH BÁO: " + cb)
    print(f"Telegram: {tt_telegram}")
    if muc < 2 or bo:
        print(f"Tin Telegram đã rút gọn cho vừa giới hạn độ dài ({'bỏ ' + str(bo) + ' site' if bo else 'mức gọn ' + str(muc)}); báo cáo đầy đủ ở tệp .md trên máy.")
    print("Chưa xác nhận: số liệu là số Search Console đã kéo về; mọi so sánh dựa trên hai kỳ 28 ngày; cơ hội nhanh là ước lượng, không phải dự báo.")
    print("=== HẾT KHỐI ===")
    ma = 1 if (loi_that or not tg_ok) else 0
    if chan_buoc:
        print(chan_buoc)
    elif loi_that:
        print("Bước tiếp: báo người dùng site lỗi ở trên (thiếu thư mục dữ liệu hoặc cột lạ), hỏi cách xử lý; chạy " + lenh("xem-cot", "<thư mục site>") + " để xem cột. Không tự sửa tệp của người dùng.")
    elif thieu:
        print("Bước tiếp: hỏi người dùng site thiếu kỳ có muốn kéo/xuất bổ sung không (xem dòng THIẾU DỮ LIỆU); chưa có thì báo cáo vẫn đúng với phần đã có.")
    else:
        print("Bước tiếp: nếu người dùng muốn chạy tự động mỗi tuần, xem trước lịch: " + lenh("dat-lich", Path(a.cau_hinh).resolve(), "--thu", "t2", "--gio", "08:00"))
    sys.exit(ma)


# ------------------------------------------------------------------ đặt lịch
def phan_tich_gio(s):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", s or "")
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        loi("Giờ phải dạng HH:MM, ví dụ 08:00 hoặc 17:30.")
    return int(m.group(1)), int(m.group(2))


def duong_la_mac():
    return Path.home() / "Library" / "LaunchAgents"


def thu_muc_tam():
    ds = ["/tmp", "/private/tmp", "/var/folders", "/private/var/folders", tempfile.gettempdir()]
    ds += [os.environ[k] for k in ("TMPDIR", "TMP", "TEMP") if os.environ.get(k)]
    ket = []
    for d in ds:
        try:
            r = str(Path(d).resolve())
        except OSError:
            continue
        if r not in ket:
            ket.append(r)
    return ket


def trong_thu_muc_tam(p):
    rp = str(Path(p).resolve())
    return any(rp == t or rp.startswith(t.rstrip(os.sep) + os.sep) for t in thu_muc_tam())


def kiem_dat_lich(a, cfg, cfg_path, base):
    """In cảnh báo trước khi đặt lịch. Trả list lỗi chặn (không tạo lịch khi còn lỗi chặn)."""
    chan = []
    nho = {"tệp cấu hình": cfg_path, "thư mục dữ liệu và kết quả": base}
    tam = [f"{k} ({v})" for k, v in nho.items() if trong_thu_muc_tam(v)]
    if tam:
        print("  CẢNH BÁO: " + "; ".join(tam) + " nằm trong thư mục tạm của hệ điều hành. Lịch có thể không chạy "
              "(Mac: launchd không tin thư mục tạm; thư mục tạm còn bị tự dọn). Chuyển sang thư mục thường (ví dụ Documents) rồi đặt lại.")
    print(f"  Trình Python lịch sẽ dùng: {sys.executable}")
    print("  Nhắc: máy phải bật và đã đăng nhập vào giờ đó thì lịch mới chạy.")
    cd = os.environ.get("GSC_CONFIG_DIR")
    print(f"  Thư mục cấu hình Telegram và OAuth: {P.THU_MUC_CAU_HINH}" + (" (lấy từ biến GSC_CONFIG_DIR, sẽ ghi vào lịch)" if cd else ""))
    if (cfg.get("telegram") or {}).get("gui", True):
        try:
            c = T.doc_cau_hinh(cfg.get("telegram"))
        except T.LoiTelegram as e:
            chan.append(str(e))
            return chan
        try:
            tep = json.loads(T.TEP_CAU_HINH.read_text(encoding="utf-8-sig")) if T.TEP_CAU_HINH.is_file() else {}
        except ValueError:
            tep = {}
        co_tep = bool(tep.get("token") and tep.get("chat_id"))
        if co_tep:
            print(f"  Telegram: token và mã nhóm nằm ở {T.TEP_CAU_HINH} (ngoài thư mục skill), không ghi vào lịch.")
        elif c["token"] and c["chat"]:
            chan.append("Token Telegram mới có trong biến môi trường của cửa sổ này; lịch chạy nền KHÔNG nhận biến này. Chạy " + lenh("luu-telegram") + " để cất vào tệp cấu hình rồi đặt lại.")
        else:
            chan.append("Chưa có token hoặc mã nhóm Telegram nên lịch sẽ không gửi được. Chạy " + lenh("luu-telegram") + " trước (sau khi đặt TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID).")
    if cfg.get("keo_truoc"):
        print("  Kéo trước: có (chỉ kéo khi đã có token.json của OAuth; lỗi kéo thì dùng dữ liệu cũ và báo rõ).")
    for c in chan:
        print("  CHẶN: " + c)
    return chan


def env_lich():
    e = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    if os.environ.get("GSC_CONFIG_DIR"):
        e["GSC_CONFIG_DIR"] = os.environ["GSC_CONFIG_DIR"]
    return e


def mac_launchctl(*args):
    p = subprocess.run(["launchctl", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def win_schtasks(*args):
    p = subprocess.run(["schtasks", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def cmd_dat_lich(a):
    cfg, base = doc_cau_hinh(a.cau_hinh)
    cfg_path = Path(a.cau_hinh).resolve()
    a.thu = (a.thu or "").strip().lower()
    if a.thu not in THU:
        loi(f"--thu \"{a.thu}\" không hợp lệ. Giá trị hợp lệ: " + ", ".join(f"{k} ({TEN_THU[k]})" for k in THU) + ". Ví dụ: --thu t2 --gio 08:00.")
    h, m = phan_tich_gio(a.gio)
    ten = P.slug(a.ten or cfg["ten"])
    mo_ta = f"hằng tuần vào {a.thu.upper()} lúc {h:02d}:{m:02d}"
    chay_cmd = [sys.executable, str(SCRIPT_DIR / "bao_cao_tuan.py"), "chay", str(cfg_path)]
    if sys.platform == "darwin":
        label = TIEN_TO_MAC + ten
        plist_path = duong_la_mac() / f"{label}.plist"
        nk = base / "nhat-ky-lich"
        pl = {"Label": label, "ProgramArguments": chay_cmd,
              "StartCalendarInterval": {"Weekday": THU[a.thu][0], "Hour": h, "Minute": m},
              "WorkingDirectory": str(base), "StandardOutPath": str(nk / f"lich-{ten}.log"), "StandardErrorPath": str(nk / f"lich-{ten}.log"),
              "EnvironmentVariables": dict(env_lich(), PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"), "RunAtLoad": False}
        print(f"Việc sẽ làm trên Mac (launchd): chạy báo cáo tuần '{cfg['ten']}' {mo_ta}.")
        print(f"  Nhãn lịch: {label}")
        print(f"  Tệp lịch sẽ ghi: {plist_path}")
        print(f"  Nhật ký chạy: {pl['StandardOutPath']}")
        chan = kiem_dat_lich(a, cfg, cfg_path, base)
        print("  Nội dung tệp lịch:")
        print("    " + plistlib.dumps(pl).decode("utf-8").replace("\n", "\n    ").rstrip())
        if chan:
            print("CHƯA TẠO GÌ vì còn điều chặn ở trên.")
            print("Bước tiếp: xử lý điều chặn (CHẶN) ở trên, hỏi người dùng nếu cần, rồi xem trước lại: " + lenh("dat-lich", cfg_path, "--thu", a.thu, "--gio", a.gio))
            sys.exit(2 if a.xac_nhan else 0)
        if not a.xac_nhan:
            print("CHƯA TẠO GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để tạo lịch thật.")
            print("Bước tiếp: cho người dùng xem bản in trên; được đồng ý thì chạy: " + lenh("dat-lich", cfg_path, "--thu", a.thu, "--gio", a.gio, "--xac-nhan"))
            return
        if plist_path.exists():
            loi(f"Lịch '{ten}' đã có ({plist_path}). Gỡ trước bằng: go-lich --ten {ten} --xac-nhan")
        nk.mkdir(parents=True, exist_ok=True)
        plist_path.parent.mkdir(parents=True, exist_ok=True)
        with open(plist_path, "wb") as f:
            plistlib.dump(pl, f)
        ma, out = mac_launchctl("bootstrap", f"gui/{os.getuid()}", str(plist_path))
        if ma != 0:
            plist_path.unlink(missing_ok=True)
            loi(f"launchctl không nạp được lịch: {out.strip()}")
        ma, _ = mac_launchctl("print", f"gui/{os.getuid()}/{label}")
        print(f"ĐÃ TẠO lịch {label} ({mo_ta}); launchd báo {'đã nạp' if ma == 0 else 'CHƯA thấy nạp'}.")
        print("Bước tiếp: xem lịch: " + lenh("ds-lich") + " ; muốn gỡ: " + lenh("go-lich", "--ten", ten, "--xac-nhan"))
        return
    if os.name == "nt":
        tn = TIEN_TO_WIN + ten
        nk = base / "nhat-ky-lich"
        cmd_file = nk / f"chay-{ten}.cmd"
        dong_env = "".join(f'set "{k}={v}"\r\n' for k, v in env_lich().items())
        noi_dung = ("@echo off\r\nchcp 65001 >nul\r\n" + dong_env +
                    f'"{sys.executable}" "{SCRIPT_DIR / "bao_cao_tuan.py"}" chay "{cfg_path}" >> "{nk / ("lich-" + ten + ".log")}" 2>&1\r\n')
        tr = f'"{cmd_file}"'
        if len(tr) > 250:
            loi(f"Đường dẫn tệp chạy dài {len(tr)} ký tự, schtasks chỉ nhận tối đa 261. Chép thư mục cấu hình về chỗ ngắn hơn (ví dụ C:\\bao-cao).")
        cmd = ["schtasks", "/Create", "/TN", tn, "/TR", tr, "/SC", "WEEKLY", "/D", THU[a.thu][1], "/ST", f"{h:02d}:{m:02d}"]
        print(f"Việc sẽ làm trên Windows (Task Scheduler): chạy báo cáo tuần '{cfg['ten']}' {mo_ta}.")
        print(f"  Tên tác vụ: {tn}")
        print(f"  Tệp lệnh sẽ ghi: {cmd_file}")
        chan = kiem_dat_lich(a, cfg, cfg_path, base)
        print("  Nội dung tệp lệnh:")
        print("    " + noi_dung.replace("\r\n", "\n    ").rstrip())
        print("  Lệnh tạo tác vụ: " + subprocess.list2cmdline(cmd))
        if chan:
            print("CHƯA TẠO GÌ vì còn điều chặn ở trên.")
            print("Bước tiếp: xử lý điều chặn (CHẶN) ở trên, hỏi người dùng nếu cần, rồi xem trước lại: " + lenh("dat-lich", cfg_path, "--thu", a.thu, "--gio", a.gio))
            sys.exit(2 if a.xac_nhan else 0)
        if not a.xac_nhan:
            print("CHƯA TẠO GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để tạo lịch thật.")
            print("Bước tiếp: cho người dùng xem bản in trên; được đồng ý thì chạy: " + lenh("dat-lich", cfg_path, "--thu", a.thu, "--gio", a.gio, "--xac-nhan"))
            return
        if win_schtasks("/Query", "/TN", tn)[0] == 0:
            loi(f"Tác vụ '{tn}' đã có. Gỡ trước bằng: go-lich --ten {ten} --xac-nhan")
        nk.mkdir(parents=True, exist_ok=True)
        with open(cmd_file, "w", encoding="utf-8", newline="") as f:
            f.write(noi_dung)
        ma, out = win_schtasks(*cmd[1:])
        if ma != 0:
            cmd_file.unlink(missing_ok=True)
            loi(f"schtasks không tạo được tác vụ: {out.strip()}")
        print(f"ĐÃ TẠO tác vụ {tn} ({mo_ta}). {out.strip()}")
        print("Bước tiếp: xem lịch: " + lenh("ds-lich") + " ; muốn gỡ: " + lenh("go-lich", "--ten", ten, "--xac-nhan"))
        return
    loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")


def cmd_go_lich(a):
    ten = P.slug(a.ten)
    if sys.platform == "darwin":
        label = TIEN_TO_MAC + ten
        plist_path = duong_la_mac() / f"{label}.plist"
        da_nap = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
        print(f"Việc sẽ làm trên Mac: gỡ lịch {label} (đang nạp: {'có' if da_nap else 'không'}; tệp lịch: {'có' if plist_path.exists() else 'không có'}).")
        if not da_nap and not plist_path.exists():
            print("Không có lịch nào tên này, không cần gỡ.")
            return
        if not a.xac_nhan:
            print("CHƯA GỠ GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để gỡ thật.")
            return
        if da_nap:
            mac_launchctl("bootout", f"gui/{os.getuid()}/{label}")
        plist_path.unlink(missing_ok=True)
        con_nap = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
        if con_nap or plist_path.exists():
            loi(f"Chưa gỡ sạch lịch {label} (còn nạp: {con_nap}, còn tệp: {plist_path.exists()}).", 1)
        print(f"ĐÃ GỠ lịch {label}: không còn nạp, không còn tệp lịch.")
        return
    if os.name == "nt":
        tn = TIEN_TO_WIN + ten
        co = win_schtasks("/Query", "/TN", tn)[0] == 0
        print(f"Việc sẽ làm trên Windows: xoá tác vụ {tn} (đang có: {'có' if co else 'không'}).")
        if not co:
            print("Không có lịch nào tên này (không có tác vụ trong Task Scheduler), không cần gỡ.")
            return
        if not a.xac_nhan:
            print("CHƯA GỠ GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để gỡ thật.")
            return
        ma, out = win_schtasks("/Delete", "/TN", tn, "/F")
        con = win_schtasks("/Query", "/TN", tn)[0] == 0
        if ma != 0 or con:
            loi(f"Chưa gỡ sạch tác vụ {tn}: {out.strip()}", 1)
        print(f"ĐÃ GỠ tác vụ {tn}: không còn trong Task Scheduler.")
        return
    loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")


def cmd_ds_lich(a):
    dem = 0
    if sys.platform == "darwin":
        for p in sorted(duong_la_mac().glob(TIEN_TO_MAC + "*.plist")):
            try:
                with open(p, "rb") as f:
                    pl = plistlib.load(f)
            except Exception:  # noqa: BLE001
                pl = {}
            label = pl.get("Label") or p.stem
            nap = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
            pa = pl.get("ProgramArguments") or []
            print(f"LICH: {label[len(TIEN_TO_MAC):]} | nạp: {'có' if nap else 'không'} | lịch: {pl.get('StartCalendarInterval')} | cấu hình: {pa[-1] if pa else '?'}")
            dem += 1
    elif os.name == "nt":
        ma, out = win_schtasks("/Query", "/FO", "CSV", "/NH")
        for row in csv.reader(out.splitlines()):
            if row and row[0].lstrip("\\").lower().startswith(TIEN_TO_WIN):
                print(f"LICH: {row[0].lstrip(chr(92))[len(TIEN_TO_WIN):]} | lần chạy tới: {row[1] if len(row) > 1 else '?'} | trạng thái: {row[2] if len(row) > 2 else '?'}")
                dem += 1
    else:
        loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")
    if dem == 0:
        print("Không có lịch báo cáo Search Console nào.")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Báo cáo Search Console hằng tuần: gửi Telegram, đặt lịch")
    sp = ap.add_subparsers(dest="lenh", required=True)

    p = sp.add_parser("luu", help="tạo tệp cấu hình JSON")
    p.add_argument("cau_hinh")
    p.add_argument("--site", action="append", required=True, help="\"Tên hiển thị|tên site trên Search Console|thư mục dữ liệu[|tệp theo dõi tiêu đề]\"")
    p.add_argument("--ten", default="bao-cao-tuan")
    p.add_argument("--ra-thu-muc", default="ket-qua")
    p.add_argument("--khong-telegram", action="store_true", help="chỉ làm báo cáo, không gửi Telegram")
    p.add_argument("--keo-truoc", action="store_true", help="đã đăng nhập OAuth thì kéo dữ liệu mới trước khi làm báo cáo")
    p.add_argument("--cot", action="append", help="<tên chuẩn>=<tên cột trong tệp của bạn>")
    p.add_argument("--bo-qua-cot", action="append")
    p.set_defaults(ham=cmd_luu)

    p = sp.add_parser("tao-cau-hinh", help="tạo cấu hình từ một thư mục số liệu có sẵn (mỗi site một thư mục con), không cần nối Search Console")
    p.add_argument("thu_muc", help="thư mục chứa các thư mục site (hoặc chính một thư mục site)")
    p.add_argument("--cau-hinh", help="đường dẫn tệp cấu hình sẽ tạo (mặc định <thư mục>/cau-hinh.json)")
    p.add_argument("--ten", default="bao-cao-tuan")
    p.add_argument("--ra-thu-muc", default="ket-qua")
    p.add_argument("--khong-telegram", action="store_true", help="chỉ làm báo cáo, không gửi Telegram")
    p.add_argument("--cot", action="append", help="<tên chuẩn>=<tên cột trong tệp của bạn>")
    p.add_argument("--bo-qua-cot", action="append")
    p.add_argument("--ghi-de", action="store_true")
    p.set_defaults(ham=cmd_tao_cau_hinh)

    p = sp.add_parser("xem-cot", help="xem trước cách máy nhận cột của tệp CSV")
    p.add_argument("duong_dan", help="thư mục của một site hoặc một tệp CSV")
    p.add_argument("--kieu", choices=list(P.CAN_COT))
    p.add_argument("--cot", action="append")
    p.add_argument("--bo-qua-cot", action="append", default=[])
    p.set_defaults(ham=cmd_xem_cot)

    p = sp.add_parser("luu-telegram", help="cất token và mã nhóm Telegram (đọc từ biến môi trường) vào tệp ngoài thư mục skill")
    p.set_defaults(ham=cmd_luu_telegram)

    p = sp.add_parser("thu-telegram", help="gửi một tin thử")
    p.add_argument("cau_hinh", nargs="?")
    p.add_argument("--cho-thu-lai", type=float, default=2.0)
    p.set_defaults(ham=cmd_thu_telegram)

    p = sp.add_parser("chay", help="làm báo cáo tuần và gửi Telegram")
    p.add_argument("cau_hinh")
    p.add_argument("--khong-gui", action="store_true", help="không gửi Telegram")
    p.add_argument("--gui-lai", action="store_true", help="gửi lại dù tuần này đã gửi")
    p.add_argument("--khong-keo", action="store_true", help="không kéo dữ liệu mới dù cấu hình có keo_truoc")
    p.add_argument("--hom-nay", help="ngày chạy YYYY-MM-DD (mặc định hôm nay; dùng khi chạy bù hoặc thử)")
    p.add_argument("--gioi-han-tin", type=int, help=f"số ký tự tối đa của tin (mặc định {T.GIOI_HAN_TIN}, tối đa {T.GIOI_HAN_TELEGRAM})")
    p.add_argument("--cho-thu-lai", type=float, default=2.0, help="giây chờ giữa các lần thử lại khi Telegram lỗi tạm")
    p.set_defaults(ham=cmd_chay)

    p = sp.add_parser("dat-lich", help="đặt lịch chạy hằng tuần (mặc định chỉ in)")
    p.add_argument("cau_hinh")
    p.add_argument("--ten", help="tên lịch (mặc định tên trong cấu hình)")
    p.add_argument("--thu", default="t2", help="thứ trong tuần: t2 t3 t4 t5 t6 t7 (Thứ Hai đến Thứ Bảy) hoặc cn (Chủ Nhật)")
    p.add_argument("--gio", default="08:00", help="HH:MM")
    p.add_argument("--xac-nhan", action="store_true", help="tạo lịch thật")
    p.set_defaults(ham=cmd_dat_lich)

    p = sp.add_parser("go-lich", help="gỡ lịch (mặc định chỉ in)")
    p.add_argument("--ten", required=True)
    p.add_argument("--xac-nhan", action="store_true")
    p.set_defaults(ham=cmd_go_lich)

    p = sp.add_parser("ds-lich", help="liệt kê các lịch báo cáo Search Console")
    p.set_defaults(ham=cmd_ds_lich)

    a = ap.parse_args(argv)
    a.ham(a)


if __name__ == "__main__":
    main()
