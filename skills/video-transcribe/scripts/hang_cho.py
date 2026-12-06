#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hàng chờ bóc lời nhiều clip, chạy tiếp khi đứt (video-transcribe).

    python3 hang_cho.py chay <thư mục | clip>... --ra boc-loi-ket-qua [--ngon-ngu vi] [--goi-y "..."] [--mo-hinh ...]
    python3 hang_cho.py chay --ra boc-loi-ket-qua            (chạy tiếp hàng đã lập: phần xong không làm lại)
    python3 hang_cho.py xem  --ra boc-loi-ket-qua            (chỉ xem trạng thái)

Mỗi clip chạy trong một tiến trình riêng với boc_loi.py, có hạn cứng. Trạng thái ghi vào
<ra>/hang-cho.json sau MỖI clip, nên bị ngắt (tắt máy, ngắt mạng, Ctrl+C) thì chạy lại đúng lệnh là làm tiếp.
Mã thoát: 0 xong hết không lỗi; 1 có clip lỗi thật; 2 sai cách dùng; 4 còn clip chờ (dừng sớm vì --dung-sau).
"""
import sys
sys.dont_write_bytecode = True

import argparse
import os
import re
import shutil
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _chung as C  # noqa: E402

CHO, DANG, XONG, KHONG_LOI, LOI_TAM, LOI_TEP, BO_CUOC = "cho", "dang-chay", "xong", "khong-loi", "loi-tam", "loi-tep", "bo-cuoc"
NGHI = "nghi-loai-nham"   # không còn câu nào, nhưng có câu bị bộ lọc loại vì giống câu bịa quen thuộc: có thể là lời thật
LY_DO_QUEN = "câu bịa quen thuộc"
NHAN = {CHO: "chờ", DANG: "đang chạy dở", XONG: "có lời", KHONG_LOI: "không có lời", NGHI: "không còn câu nào, nhưng có câu bị loại (nghi loại nhầm)", LOI_TAM: "lỗi (thử lại được)",
        LOI_TEP: "lỗi tệp", BO_CUOC: "bỏ cuộc (lỗi nhiều lần)"}
SO_LAN_LOI_TOI_DA = 3


def khoa_id(p):
    return os.path.normcase(str(Path(p).absolute()))


def quet(nguon, de_quy):
    ds, thieu = [], []
    for n in nguon:
        p = Path(n).expanduser()
        if p.is_dir():
            it = p.rglob("*") if de_quy else p.iterdir()
            for x in sorted(it, key=lambda y: str(y).lower()):
                if x.is_file() and x.suffix.lower() in C.DUOI and not x.name.startswith("."):
                    ds.append(x.absolute())
        elif p.is_file():
            ds.append(p.absolute())
        else:
            thieu.append(str(n))
    return ds, thieu


def ten_ra_duy_nhat(tep, da_dung):
    goc = C.ten_tep_an_toan(tep.stem)
    ten = goc
    if ten in da_dung:
        ten = C.ten_tep_an_toan(tep.parent.name + "__" + goc)
    k = 2
    while ten in da_dung:
        ten = "%s-%d" % (goc, k)
        k += 1
    return ten


def nhap_muc(hang, tep_ds):
    """Thêm clip mới vào hàng; clip đã có mà tệp đổi (cỡ hoặc giờ sửa) thì làm lại từ đầu. Trả (mới, đổi)."""
    co = {m["id"]: m for m in hang["muc"]}
    da_dung = {m["ten_ra"] for m in hang["muc"]}
    moi = doi = 0
    thay = set()
    for t in tep_ds:
        i = khoa_id(t)
        dv = C.dau_van_tay(t)
        if i in co:
            m = co[i]
            if m["dau_van_tay"] != dv:
                m.update({"dau_van_tay": dv, "trang_thai": CHO, "lan_loi": 0, "thong_bao": "tệp đã đổi từ lần trước, làm lại", "ket_qua": None})
                doi += 1
            thay.add(i)
            continue
        ten = ten_ra_duy_nhat(t, da_dung)
        da_dung.add(ten)
        hang["muc"].append({"id": i, "tep": str(t), "ten_ra": ten, "dau_van_tay": dv, "trang_thai": CHO, "lan_loi": 0,
                            "thong_bao": "", "ket_qua": None, "bat_dau": None, "xong_luc": None})
        moi += 1
    return moi, doi


def kiem_tep_con(m):
    p = Path(m["tep"])
    if not p.is_file():
        m.update({"trang_thai": LOI_TEP, "thong_bao": "tệp không còn ở chỗ cũ: %s" % p})
        return False
    return True


def ffprobe_doc_duoc(tep):
    rc, out = C.chay_co_han(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(tep)], 120)
    if rc == 127:
        C.thoat("Không tìm thấy ffprobe (đi kèm ffmpeg). Mac: brew install ffmpeg. Windows: winget install Gyan.FFmpeg, rồi mở lại cửa sổ lệnh.")
    return rc == 0, re.sub(r"\[[^\]]*\]\s*", "", C.doan_cuoi(out, 3))


def xoa_ket_qua_cu(ra, ten):
    for d in (".srt", ".txt", ".json"):
        p = ra / (ten + d)
        if p.exists():
            p.unlink()


def trang_thai_tu_ket_qua(kq):
    """Kết quả một clip của boc_loi.py -> xong (có lời), không có lời, hoặc nghi loại nhầm (không còn câu nào nhưng có câu
    bị loại vì giống câu bịa quen thuộc). Clip câm, nhạc, ồn (bị loại vì im lặng, lặp, model tự nhận) vẫn là không có lời."""
    if kq.get("co_loi"):
        return XONG
    if any(b.get("ly_do") == LY_DO_QUEN for b in kq.get("bo", [])):
        return NGHI
    return KHONG_LOI


def xu_ly_mot(m, ra, opt, han):
    """Cập nhật m tại chỗ. Mỗi lần chạy lại clip lỗi là một lần thử."""
    tep = Path(m["tep"])
    ok, thong = ffprobe_doc_duoc(tep)
    if not ok:
        m.update({"trang_thai": LOI_TEP, "thong_bao": "ffprobe không đọc được tệp (hỏng hoặc không phải video/âm thanh): " + thong})
        return
    tam = ra / "_dang-chay" / m["ten_ra"]
    loai, nd = C.chay_co_ban_mot_clip(tep, tam, opt, han)
    if loai == "ok":
        kq = nd
        xoa_ket_qua_cu(ra, m["ten_ra"])
        if kq.get("co_loi"):
            for d in (".srt", ".txt", ".json"):
                nguon = tam / (Path(m["tep"]).stem + d)
                if not nguon.is_file():
                    nguon = tam / (C.ten_tep_an_toan(Path(m["tep"]).stem) + d)
                if nguon.is_file():
                    shutil.move(str(nguon), str(ra / (m["ten_ra"] + d)))
            m["trang_thai"], m["thong_bao"] = XONG, ""
        else:
            m["trang_thai"], m["thong_bao"] = KHONG_LOI, kq.get("ly_do") or ""
            if trang_thai_tu_ket_qua(kq) == NGHI:
                m["trang_thai"] = NGHI
                m["thong_bao"] = "bộ lọc đã loại %d câu vì giống câu bịa quen thuộc, nghe lại bằng model lớn: chạy soat_lai.py" % sum(1 for b in kq.get("bo", []) if b.get("ly_do") == LY_DO_QUEN)
        m["cau_bi_loai"] = [{"chu": b.get("chu", ""), "ly_do": b.get("ly_do", ""), "tu_giay": b.get("tu_giay")} for b in kq.get("bo", [])]
        m["ky_tu_la"] = []
        if m["trang_thai"] == XONG:
            try:
                van = " ".join(c["chu"] for c in C.doc_cau(ra / (m["ten_ra"] + ".json")))
                m["ky_tu_la"] = C.ky_tu_la(van)
            except (OSError, ValueError):
                pass
        m["ket_qua"] = kq
    elif loai == "loi-tep":
        m.update({"trang_thai": LOI_TEP, "thong_bao": nd})
    else:
        m["lan_loi"] = m.get("lan_loi", 0) + 1
        m["thong_bao"] = nd
        m["trang_thai"] = BO_CUOC if m["lan_loi"] >= SO_LAN_LOI_TOI_DA else LOI_TAM
    shutil.rmtree(tam, ignore_errors=True)


def ghi_tong_hop(ra, hang):
    """tong-hop.json và tong-hop.txt cùng khuôn với boc_loi.py, thêm cột trạng thái."""
    kq_all, dong = [], []
    for m in hang["muc"]:
        k = dict(m.get("ket_qua") or {"clip": Path(m["tep"]).stem, "co_loi": False, "ly_do": None, "so_cau": 0, "so_tu": 0, "ngon_ngu": None, "nguon_loi": None})
        k["trang_thai"] = m["trang_thai"]
        k["ten_ra"] = m["ten_ra"]
        if m["trang_thai"] in (CHO, DANG, LOI_TAM, LOI_TEP, BO_CUOC, NGHI):
            k["ly_do"] = (NHAN[m["trang_thai"]] + (": " + m["thong_bao"].splitlines()[0] if m.get("thong_bao") else ""))
        kq_all.append(k)
        if m["trang_thai"] == XONG:
            dong.append("%-6s %-40s %d câu, %d từ, ngôn ngữ %s, nguồn: %s" % ("CÓ LỜI", m["ten_ra"][:40], k["so_cau"], k["so_tu"], k["ngon_ngu"], k["nguon_loi"]))
        elif m["trang_thai"] == KHONG_LOI:
            dong.append("%-6s %-40s %s" % ("KHÔNG", m["ten_ra"][:40], k.get("ly_do")))
        elif m["trang_thai"] == NGHI:
            dong.append("%-6s %-40s %s" % ("NGHI", m["ten_ra"][:40], k["ly_do"]))
        else:
            dong.append("%-6s %-40s %s" % ("CHƯA", m["ten_ra"][:40], k["ly_do"]))
        for b in (k.get("bo") or [])[:5]:
            dong.append("         đã loại (%s) giây %s: %s" % (b["ly_do"], b["tu_giay"], b["chu"][:70]))
    C.ghi_json(ra / "tong-hop.json", kq_all)
    (ra / "tong-hop.txt").write_text("\n".join(dong) + "\n", encoding="utf-8")


def dem(hang):
    d = {}
    for m in hang["muc"]:
        d[m["trang_thai"]] = d.get(m["trang_thai"], 0) + 1
    return d


def khoi_tom_tat(ra, hang, ban_dau_con_cho=None):
    d = dem(hang)
    n = len(hang["muc"])
    con = d.get(CHO, 0) + d.get(DANG, 0) + d.get(LOI_TAM, 0)
    loi = d.get(LOI_TEP, 0) + d.get(BO_CUOC, 0) + d.get(LOI_TAM, 0)
    nghi = [m for m in hang["muc"] if m["trang_thai"] == NGHI]
    dong = ["===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====",
            "Hàng chờ bóc lời: %d clip." % n,
            "  Có lời, đã bóc: %d" % d.get(XONG, 0),
            "  Không có lời (câm, nhạc, tiếng ồn): %d" % d.get(KHONG_LOI, 0),
            "  Clip xếp không lời nhưng có câu bị bộ lọc loại: %d" % len(nghi),
            "  Lỗi: %d" % loi,
            "  Còn chờ chạy: %d" % (d.get(CHO, 0) + d.get(DANG, 0))]
    for m in nghi:
        for b in [x for x in m.get("cau_bi_loai", []) if x.get("ly_do") == LY_DO_QUEN]:
            dong.append("    - %s: câu bị loại (giống câu bịa quen thuộc) ở giây %s: \"%s\"" % (Path(m["tep"]).name, b.get("tu_giay"), b.get("chu", "")))
    if nghi:
        dong.append("    Các clip này có thể có LỜI THẬT bị loại nhầm (ví dụ câu kết \"cảm ơn các bạn đã xem\"). Chưa được kết luận là không có lời: chạy soát lại để model lớn nghe lại.")
    for m in hang["muc"]:
        if m["trang_thai"] == XONG:
            lq = [x for x in m.get("cau_bi_loai", []) if x.get("ly_do") == LY_DO_QUEN]
            if lq:
                dong.append("  Lưu ý: clip %s có lời nhưng %d câu bị bộ lọc loại vì giống câu bịa quen thuộc: %s" % (Path(m["tep"]).name, len(lq), "; ".join('"%s" (giây %s)' % (x["chu"], x.get("tu_giay")) for x in lq)))
    for m in hang["muc"]:
        if m.get("ky_tu_la"):
            dong.append("  CẢNH BÁO ký tự lạ: clip %s có ký tự ngoài tiếng Việt trong lời: %s. Thường là model nghe sai, đọc lại chỗ đó." % (Path(m["tep"]).name, " ".join(m["ky_tu_la"])))
    for m in hang["muc"]:
        if m["trang_thai"] in (LOI_TAM, LOI_TEP, BO_CUOC):
            dong.append("    - %s: %s. %s" % (Path(m["tep"]).name, NHAN[m["trang_thai"]], (m.get("thong_bao") or "").splitlines()[0] if m.get("thong_bao") else ""))
    dong += ["Kết quả ở: %s" % ra.resolve(), "Chi tiết từng clip: %s" % (ra / "tong-hop.txt").resolve(),
             "Luôn đọc lại file chữ: tên riêng, số liệu, mã số hay bị nghe sai.", "===== HẾT KHỐI ====="]
    return "\n".join(dong), con, loi


def lenh_xem(a):
    ra = Path(a.ra).absolute()
    hang = C.doc_hang(ra)
    if not hang:
        C.thoat("Chưa có hàng chờ ở %s. Lập hàng bằng: %s" % (ra, C.lenh_py(Path(__file__).resolve(), "chay", "<thư mục clip>", "--ra", a.ra)))
    for m in hang["muc"]:
        print("%-12s %-30s lần lỗi %d  %s" % (NHAN[m["trang_thai"]], m["ten_ra"][:30], m.get("lan_loi", 0), (m.get("thong_bao") or "").splitlines()[0] if m.get("thong_bao") else ""))
    kt, con, loi = khoi_tom_tat(ra, hang)
    print(kt)
    return 1 if loi else 0


def lenh_chay(a):
    ra = Path(a.ra).absolute()
    ra.mkdir(parents=True, exist_ok=True)
    hang = C.doc_hang(ra)
    if a.mo_hinh:
        may_hieu = a.may or ((hang or {}).get("tuy_chon", {}).get("may")) or "auto"
        a.mo_hinh, ghi_chu = C.chuan_ten_model(a.mo_hinh, may_hieu)
        if ghi_chu:
            print(ghi_chu, flush=True)
    cho_phep = {"ngon_ngu": a.ngon_ngu, "goi_y": a.goi_y, "mo_hinh": a.mo_hinh, "may": a.may,
                "cau_ao_giac": str(Path(a.cau_ao_giac).absolute()) if a.cau_ao_giac else None}
    if hang is None:
        if not a.nguon:
            C.thoat("Chưa có hàng chờ ở %s và chưa đưa clip nào. Ví dụ: %s" % (ra, C.lenh_py(Path(__file__).resolve(), "chay", "thu-muc-clip", "--ra", a.ra)))
        opt = {k: v for k, v in cho_phep.items() if v is not None}
        opt.setdefault("may", "auto")
        hang = {"phien_ban": 1, "tao_luc": C.thoi_gian(), "nguon": [], "de_quy": bool(a.de_quy), "tuy_chon": opt, "muc": []}
    else:
        luu = hang["tuy_chon"]
        khac = [k for k, v in cho_phep.items() if v is not None and luu.get(k) != v]
        if khac and not a.doi_tuy_chon:
            C.thoat("Hàng chờ này đã chạy với tuỳ chọn khác: %s.\n"
                     "  Muốn giữ tuỳ chọn cũ: bỏ các tuỳ chọn đó khỏi lệnh (máy nhớ sẵn).\n"
                     "  Muốn đổi và làm lại TẤT CẢ clip với tuỳ chọn mới: thêm --doi-tuy-chon.\n"
                     "  Muốn giữ kết quả cũ và làm hàng mới: dùng thư mục --ra khác." %
                     "; ".join("%s (cũ %s, mới %s)" % (k, luu.get(k), cho_phep[k]) for k in khac))
        if khac:
            luu.update({k: cho_phep[k] for k in khac})
            for m in hang["muc"]:
                m.update({"trang_thai": CHO, "lan_loi": 0, "thong_bao": "đổi tuỳ chọn, làm lại", "ket_qua": None})
        if a.de_quy:
            hang["de_quy"] = True
    opt = hang["tuy_chon"]
    # nguồn: những gì người dùng đưa lần này cộng nguồn đã nhớ (thư mục có clip mới thì nhặt thêm)
    for n in a.nguon:
        ab = str(Path(n).expanduser().absolute())
        if ab not in hang["nguon"]:
            hang["nguon"].append(ab)
    tep_ds, thieu = quet(hang["nguon"], hang.get("de_quy", False))
    if thieu:
        print("Cảnh báo: không thấy %s" % ", ".join(thieu), file=sys.stderr)
    if not tep_ds and not hang["muc"]:
        C.thoat("Không có file video hoặc âm thanh nào trong: %s" % ", ".join(hang["nguon"]))
    moi, doi = nhap_muc(hang, tep_ds)
    if a.lam_lai:
        dich = set(a.lam_lai)
        n = 0
        for m in hang["muc"]:
            if m["ten_ra"] in dich or Path(m["tep"]).name in dich or Path(m["tep"]).stem in dich:
                m.update({"trang_thai": CHO, "lan_loi": 0, "thong_bao": "làm lại theo yêu cầu", "ket_qua": None})
                n += 1
        if n == 0:
            C.thoat("--lam-lai: không có clip nào tên %s. Xem tên bằng: %s" % (", ".join(a.lam_lai), C.lenh_py(Path(__file__).resolve(), "xem", "--ra", a.ra)))
    han = a.han_clip
    opt["han_clip"] = han
    print("Hàng chờ: %d clip (mới %d, đổi %d). Tuỳ chọn: %s" % (len(hang["muc"]), moi, doi, {k: v for k, v in opt.items() if v not in (None, "")}), flush=True)
    C.ghi_hang(ra, hang)
    xong_lan_nay = 0
    t0 = time.time()
    try:
        for i, m in enumerate(hang["muc"], 1):
            st = m["trang_thai"]
            if st in (XONG, KHONG_LOI, NGHI):
                print("[%d/%d] %s: đã có kết quả, bỏ qua" % (i, len(hang["muc"]), Path(m["tep"]).name), flush=True)
                continue
            if st == LOI_TEP:
                print("[%d/%d] %s: lỗi tệp từ lần trước, bỏ qua (%s)" % (i, len(hang["muc"]), Path(m["tep"]).name, (m.get("thong_bao") or "").splitlines()[0] if m.get("thong_bao") else ""), flush=True)
                continue
            if st == BO_CUOC:
                print("[%d/%d] %s: đã lỗi %d lần, bỏ qua (dùng --lam-lai %s sau khi sửa nguyên nhân)" % (i, len(hang["muc"]), Path(m["tep"]).name, m["lan_loi"], m["ten_ra"]), flush=True)
                continue
            if a.dung_sau is not None and xong_lan_nay >= a.dung_sau:
                break
            if not kiem_tep_con(m):
                print("[%d/%d] %s: %s" % (i, len(hang["muc"]), Path(m["tep"]).name, m["thong_bao"]), flush=True)
                C.ghi_hang(ra, hang)
                continue
            if st == DANG:
                print("[%d/%d] %s: lần trước bị ngắt giữa chừng, làm lại clip này" % (i, len(hang["muc"]), Path(m["tep"]).name), flush=True)
            print("[%d/%d] %s ..." % (i, len(hang["muc"]), Path(m["tep"]).name), flush=True)
            m["trang_thai"], m["bat_dau"] = DANG, C.thoi_gian()
            C.ghi_hang(ra, hang)
            t1 = time.time()
            xu_ly_mot(m, ra, opt, han)
            m["xong_luc"] = C.thoi_gian()
            xong_lan_nay += 1
            C.ghi_hang(ra, hang)
            ghi_tong_hop(ra, hang)
            print("    -> %s (%.0f giây)%s" % (NHAN[m["trang_thai"]], time.time() - t1, (": " + m["thong_bao"].splitlines()[0]) if m.get("thong_bao") else ""), flush=True)
    except C.LoiNang as e:
        C.ghi_hang(ra, hang)
        ghi_tong_hop(ra, hang)
        print("DỪNG CẢ HÀNG: %s" % e, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        C.ghi_hang(ra, hang)
        ghi_tong_hop(ra, hang)
        print("\nĐã ngắt. Chạy lại đúng lệnh cũ là làm tiếp từ clip dở.", file=sys.stderr)
        return 130
    C.ghi_hang(ra, hang)
    ghi_tong_hop(ra, hang)
    try:
        (ra / "_dang-chay").rmdir()
    except OSError:
        pass
    kt, con, loi = khoi_tom_tat(ra, hang)
    print(kt)
    me = Path(__file__).resolve()
    ds = hang["muc"]
    if any(m["trang_thai"] == NGHI for m in ds):
        print("Bước tiếp theo BẮT BUỘC cho clip nghi loại nhầm (model lớn nghe lại, không qua bộ lọc câu quen thuộc): %s" % C.lenh_py(me.with_name("soat_lai.py"), "--ra", str(ra)))
    elif any(m["trang_thai"] == XONG for m in ds):
        print("Bước tiếp theo (soát lại bằng model lớn hơn): %s" % C.lenh_py(me.with_name("soat_lai.py"), "--ra", str(ra)))
    if any(m["trang_thai"] == XONG for m in ds):
        print("Hoặc xuất theo mẫu: %s" % C.lenh_py(me.with_name("xuat_mau.py"), "--ra", str(ra), "--mau", "van-ban"))
    cho_con = sum(1 for m in ds if m["trang_thai"] in (CHO, DANG))
    if cho_con or any(m["trang_thai"] == LOI_TAM for m in ds):
        print("Lệnh chạy lại (làm tiếp phần chưa xong): %s" % C.lenh_py(me, "chay", "--ra", str(ra)))
    print("Tổng thời gian lần chạy này: %.0f giây" % (time.time() - t0))
    if loi:
        return 1
    return 4 if cho_con else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="lenh", required=True)
    c = sp.add_parser("chay", help="lập hoặc chạy tiếp hàng chờ")
    c.add_argument("nguon", nargs="*", help="thư mục hoặc clip (có thể nhiều)")
    c.add_argument("--ra", default="boc-loi-ket-qua")
    c.add_argument("--ngon-ngu", default=None)
    c.add_argument("--goi-y", default=None)
    c.add_argument("--mo-hinh", default=None)
    c.add_argument("--may", default=None, choices=["auto", "mlx", "faster"])
    c.add_argument("--cau-ao-giac", default=None)
    c.add_argument("--de-quy", action="store_true")
    c.add_argument("--han-clip", type=int, default=900, help="giây tối đa cho một clip (mặc định 900); quá hạn thì clip đó báo lỗi tạm, hàng đi tiếp")
    c.add_argument("--dung-sau", type=int, default=None, help="chỉ chạy tối đa N clip rồi dừng (chạy từng đợt)")
    c.add_argument("--lam-lai", nargs="+", default=None, metavar="TEN", help="đưa các clip này về chờ để chạy lại")
    c.add_argument("--doi-tuy-chon", action="store_true", help="cho phép đổi tuỳ chọn của hàng đã lập (làm lại tất cả)")
    x = sp.add_parser("xem", help="xem trạng thái hàng")
    x.add_argument("--ra", default="boc-loi-ket-qua")
    a = ap.parse_args()
    return {"chay": lenh_chay, "xem": lenh_xem}[a.lenh](a)


if __name__ == "__main__":
    sys.exit(main())
