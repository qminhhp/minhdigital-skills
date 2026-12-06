#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Soát lại lời đã bóc bằng model lớn hơn, chỉ ra từng chỗ hai bản khác nhau (video-transcribe).

    python3 soat_lai.py --ra boc-loi-ket-qua [--mo-hinh-lon TEN] [--clip TEN ...] [--han-clip 1800]
    python3 soat_lai.py --ra boc-loi-ket-qua --ap-dung TEN ...     (dùng bản model lớn làm bản chính cho clip đó)
    python3 soat_lai.py --ra boc-loi-ket-qua --khoi-phuc TEN ...   (clip nghi loại nhầm: nhận bản model lớn làm lời của clip)

Clip hang_cho.py xếp 'nghi-loai-nham' (không còn câu nào nhưng có câu bị bộ lọc loại vì giống câu bịa quen thuộc) cũng được soát,
bằng cách bóc lại KHÔNG qua danh sách câu quen thuộc. Cần hàng chờ do hang_cho.py lập (để biết clip gốc và tuỳ chọn đã dùng). Mỗi clip có lời được bóc lại một lần
bằng model lớn, kết quả cất ở <ra>/_soat/ (chạy lại không bóc lại clip đã soát). Báo cáo: <ra>/soat-lai.json và soat-lai.txt.
Mã thoát: 0 soát xong; 1 có clip không soát được; 2 sai cách dùng.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import difflib
import platform
import re
import shutil
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _chung as C  # noqa: E402

MLX_LON = "mlx-community/whisper-large-v3-mlx"
THANG_FASTER = ["tiny", "base", "small", "medium", "large-v3-turbo", "large-v3"]
NGUONG_KHOP = 0.95        # từ khớp từ mức này trở lên: coi như khớp
NGUONG_KHAC_NHIEU = 0.75  # dưới mức này: hai bản khác nhiều, nghe lại cả clip
TOI_DA_CUM = 6            # mỗi chỗ khác báo tối đa chừng này từ mỗi bên
NGU_CANH = 2              # số từ ngữ cảnh in hai bên mỗi chỗ khác
NGUONG_LOI_THAT = 0.75    # clip nghi loại nhầm: từ khớp với câu bị loại từ mức này thì coi model lớn xác nhận


def chon_engine(luu):
    return C.engine_cua((luu or {}).get("may") or "auto")


def mac_dinh_lon(engine, mo_hinh_dau):
    """Model lớn mặc định: mlx dùng large-v3 đầy đủ; faster-whisper lên một bậc so với model đã bóc."""
    if engine == "mlx":
        return MLX_LON
    cu = (mo_hinh_dau or "small").lower()
    if cu in ("tiny", "base"):
        return "small"
    if cu in ("medium", "large-v3-turbo"):
        return "large-v3"
    return "medium"


def tach_tu(s):
    return re.findall(r"[\w]+", C.chuan_nfc(s).lower(), flags=re.UNICODE)


def so_trong(s):
    return re.findall(r"\d+(?:[.,]\d+)*", s or "")


def tu_voi_thoi_gian(cau):
    """Mỗi từ kèm giây ước lượng: chia đều trong câu chứa nó (model chỉ cho mốc theo câu)."""
    ra = []
    for c in cau:
        ds = tach_tu(c["chu"])
        n = max(1, len(ds))
        for k, w in enumerate(ds):
            ra.append((w, c["bat_dau"] + (c["ket_thuc"] - c["bat_dau"]) * k / n))
    return ra


def lap_tu(tu, nguong=6):
    """Có đoạn lặp liên tiếp: một từ, hoặc cụm 2 đến 4 từ, lặp từ `nguong` lần trở lên (model bị lặp vòng)."""
    n_tu = len(tu)
    for n in (1, 2, 3, 4):
        for i in range(0, n_tu - n * nguong + 1):
            cum = tu[i:i + n]
            if all(tu[i + k * n:i + (k + 1) * n] == cum for k in range(nguong)):
                return True
    return False


def chia_cum(opcodes):
    """Từ các đoạn khác của SequenceMatcher, gộp các chỗ khác cách nhau không quá 1 từ giống nhau, nhưng không để một chỗ
    vượt TOI_DA_CUM từ mỗi bên; chỗ vẫn dài hơn thì chia đều thành các cụm ngắn. Trả danh sách (i1, i2, j1, j2)."""
    gop = []
    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            continue
        if gop and i1 - gop[-1][1] <= 1 and j1 - gop[-1][3] <= 1 and max(i2 - gop[-1][0], j2 - gop[-1][2]) <= TOI_DA_CUM:
            g = gop[-1]
            gop[-1] = (g[0], i2, g[2], j2)
        else:
            gop.append((i1, i2, j1, j2))
    ra = []
    for i1, i2, j1, j2 in gop:
        m = max(i2 - i1, j2 - j1)
        k = -(-m // TOI_DA_CUM)
        if k <= 1:
            ra.append((i1, i2, j1, j2))
            continue
        for t in range(k):
            a1, a2 = i1 + (i2 - i1) * t // k, i1 + (i2 - i1) * (t + 1) // k
            b1, b2 = j1 + (j2 - j1) * t // k, j1 + (j2 - j1) * (t + 1) // k
            if a2 > a1 or b2 > b1:
                ra.append((a1, a2, b1, b2))
    return ra


def so_sanh_nghi_loai(cau_bi_loai, cau_lon, muc_tin=None):
    """Clip bị xếp không lời vì câu quen thuộc: model lớn (không qua danh sách đó) có nghe ra đúng câu bị loại không."""
    loai = [c for c in cau_bi_loai if c.get("ly_do") == "câu bịa quen thuộc"]
    tu_loai = [w for c in loai for w in tach_tu(c.get("chu", ""))]
    tu_lon = [w for c in cau_lon for w in tach_tu(c["chu"])]
    kq = {"cau_bi_loai": [{"chu": c.get("chu", ""), "tu_giay": c.get("tu_giay")} for c in loai], "van_ban_lon": " ".join(c["chu"] for c in cau_lon)}
    if muc_tin and muc_tin.get("giu"):
        g = muc_tin["giu"]
        kq["no_speech_tb"] = round(sum(x.get("no_speech", 0) for x in g) / len(g), 2)
        kq["logprob_tb"] = round(sum(x.get("logprob", 0) for x in g) / len(g), 2)
    if not tu_lon:
        kq.update({"khop": 0.0, "ket_luan": "MODEL LỚN KHÔNG XÁC NHẬN",
                   "ly_do": "model lớn không nghe ra lời nào ở clip này (hoặc lời quá ít): giữ nguyên là không có lời"})
        return kq
    sm = difflib.SequenceMatcher(None, tu_loai, tu_lon, autojunk=False)
    khop = sum(b.size for b in sm.get_matching_blocks()) / float(max(1, len(tu_loai)))
    kq["khop"] = round(khop, 3)
    if khop >= NGUONG_LOI_THAT:
        kq.update({"ket_luan": "CÓ THỂ LÀ LỜI THẬT BỊ LOẠI NHẦM",
                   "ly_do": "model lớn nghe ra đúng câu bị loại (%.0f%% từ khớp) ở đoạn không phải im lặng. Nghe lại clip rồi quyết định" % (khop * 100)})
    else:
        kq.update({"ket_luan": "MODEL LỚN KHÔNG XÁC NHẬN",
                   "ly_do": "model lớn nghe ra lời khác với câu bị loại (chỉ %.0f%% từ khớp): giữ nguyên là không có lời, nghe lại nếu nghi ngờ" % (khop * 100)})
    return kq


def so_sanh(cau_nho, cau_lon, nguong_khop=NGUONG_KHOP, nguong_nhieu=NGUONG_KHAC_NHIEU):
    """So hai bản lời (danh sách {bat_dau, ket_thuc, chu}). Trả dict kết quả."""
    A = tu_voi_thoi_gian(cau_nho)
    B = tu_voi_thoi_gian(cau_lon)
    ta, tb = [w for w, _ in A], [w for w, _ in B]
    kq = {"so_tu_nho": len(ta), "so_tu_lon": len(tb), "khac": [], "so_chi_khac_dau": 0}
    van_a = " ".join(c["chu"] for c in cau_nho)
    van_b = " ".join(c["chu"] for c in cau_lon)
    sa, sb = so_trong(van_a), so_trong(van_b)
    kq["so_chi_co_o_ban_nho"] = sorted(set(sa) - set(sb))
    kq["so_chi_co_o_ban_lon"] = sorted(set(sb) - set(sa))
    kq["lap_tu_o_ban_nho"] = lap_tu(ta)
    if not ta and not tb:
        kq.update({"khop": 1.0, "khop_khong_dau": 1.0, "ket_luan": "KHỚP", "ly_do": "cả hai bản đều không có lời"})
        return kq
    if ta and not tb:
        kq.update({"khop": 0.0, "khop_khong_dau": 0.0, "ket_luan": "NGHI ẢO GIÁC",
                   "ly_do": "bản nhỏ có %d từ, model lớn không nghe ra lời nào (hoặc loại hết vì nghi bịa): nghe lại, nhiều khả năng clip chỉ có nhạc hoặc tiếng ồn" % len(ta)})
        return kq
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    kq["khop"] = round(sm.ratio(), 3)
    kq["khop_khong_dau"] = round(difflib.SequenceMatcher(None, [C.bo_dau(w) for w in ta], [C.bo_dau(w) for w in tb], autojunk=False).ratio(), 3)
    chunks = chia_cum(sm.get_opcodes())
    for i1, i2, j1, j2 in chunks:
        x, y = " ".join(ta[i1:i2]), " ".join(tb[j1:j2])
        giay = A[i1][1] if i1 < len(A) else (B[j1][1] if j1 < len(B) else 0.0)
        chi_dau = bool(x) and bool(y) and C.bo_dau(x) == C.bo_dau(y)
        loai = "chi-khac-dau" if chi_dau else ("thieu-o-ban-nho" if not x else ("thua-o-ban-nho" if not y else "doi-tu"))
        kq["so_chi_khac_dau"] += 1 if chi_dau else 0
        kq["khac"].append({"khoang_giay": round(giay, 1), "ban_nho": x, "ban_lon": y, "loai": loai,
                           "truoc": " ".join(ta[max(0, i1 - NGU_CANH):i1]), "sau": " ".join(ta[i2:i2 + NGU_CANH])})
    co_so_khac = bool(kq["so_chi_co_o_ban_nho"] or kq["so_chi_co_o_ban_lon"])
    if kq["khop"] >= nguong_khop and not co_so_khac:
        kq["ket_luan"], kq["ly_do"] = "KHỚP", "hai bản giống nhau từ %.0f%% trở lên" % (nguong_khop * 100)
    elif kq["khop"] < nguong_nhieu:
        kq["ket_luan"], kq["ly_do"] = "KHÁC NHIỀU", "chỉ %.0f%% từ khớp: nghe lại cả clip, bản nào cũng có thể sai" % (kq["khop"] * 100)
    else:
        kq["ket_luan"] = "NÊN NGHE LẠI"
        kq["ly_do"] = "%d chỗ khác" % len(kq["khac"]) + ("; có SỐ LIỆU khác nhau giữa hai bản" if co_so_khac else "")
    if co_so_khac and kq["ket_luan"] == "KHỚP":
        kq["ket_luan"] = "NÊN NGHE LẠI"
    if kq["lap_tu_o_ban_nho"]:
        kq["ly_do"] += "; bản nhỏ lặp một từ nhiều lần liên tiếp (nghi model bị lặp vòng)"
    return kq


def boc_ban_lon(m, ra, luu, mo_hinh_lon, han, lam_lai, khong_loc=False):
    """Bóc lại một clip bằng model lớn (có nhớ: chạy lại không bóc lại nếu tệp và model không đổi).
    khong_loc: dùng cho clip nghi loại nhầm, bỏ danh sách câu quen thuộc của boc_loi.py (các kiểm khác giữ nguyên).
    khong_loc=None: nhận kết quả đã cất dù bóc có lọc hay không (chỉ dùng để đọc lại, không để bóc mới)."""
    thu = ra / "_soat"
    thu.mkdir(parents=True, exist_ok=True)
    ten = m["ten_ra"]
    meta_p = thu / (ten + ".meta.json")
    dv = m["dau_van_tay"]
    if meta_p.is_file() and not lam_lai:
        try:
            meta = C.doc_json(meta_p)
            if (meta.get("mo_hinh") == mo_hinh_lon and meta.get("dau_van_tay") == dv and meta.get("ngon_ngu") == luu.get("ngon_ngu")
                    and meta.get("goi_y") == luu.get("goi_y") and (khong_loc is None or bool(meta.get("khong_loc")) == khong_loc)):
                return "dung-lai", meta
        except ValueError:
            pass
    opt = dict(luu)
    opt["mo_hinh"] = mo_hinh_lon
    tam = thu / ("_tam-" + ten)
    loai, nd = C.chay_co_ban_mot_clip(Path(m["tep"]), tam, opt, han, khong_loc=khong_loc)
    if loai != "ok":
        shutil.rmtree(tam, ignore_errors=True)
        return "loi", nd
    kq = nd
    muc_tin = None
    if khong_loc and (tam / "muc-tin.json").is_file():
        try:
            muc_tin = C.doc_json(tam / "muc-tin.json")
        except ValueError:
            muc_tin = None
    for d in (".srt", ".txt", ".json"):
        p = thu / (ten + ".lon" + d)
        if p.exists():
            p.unlink()
        for ten_co_ban in (Path(m["tep"]).stem, C.ten_tep_an_toan(Path(m["tep"]).stem)):
            nguon = tam / (ten_co_ban + d)
            if kq.get("co_loi") and nguon.is_file():
                shutil.move(str(nguon), str(p))
                break
    shutil.rmtree(tam, ignore_errors=True)
    meta = {"mo_hinh": mo_hinh_lon, "dau_van_tay": dv, "ngon_ngu": luu.get("ngon_ngu"), "goi_y": luu.get("goi_y"), "khong_loc": bool(khong_loc),
            "co_loi": bool(kq.get("co_loi")), "ly_do": kq.get("ly_do"), "bo": kq.get("bo", []), "muc_tin": muc_tin, "luc": C.thoi_gian()}
    C.ghi_json(meta_p, meta)
    return "moi", meta


def tim_muc(hang, ten):
    return next((x for x in hang["muc"] if ten in (x["ten_ra"], Path(x["tep"]).name, Path(x["tep"]).stem)), None)


def ap_dung(ra, hang, ten_ds):
    ket = []
    for t in ten_ds:
        m = tim_muc(hang, t)
        if not m:
            ket.append((t, False, "không có clip tên này trong hàng"))
            continue
        ten = m["ten_ra"]
        lon = ra / "_soat" / (ten + ".lon.json")
        if not lon.is_file():
            ket.append((t, False, "chưa có bản model lớn (chạy soát lại trước, hoặc model lớn không nghe ra lời)"))
            continue
        for d in (".srt", ".txt", ".json"):
            hien, cu, moi = ra / (ten + d), ra / (ten + ".ban-dau" + d), ra / "_soat" / (ten + ".lon" + d)
            if hien.is_file() and not cu.exists():
                shutil.copy2(str(hien), str(cu))
            if moi.is_file():
                shutil.copy2(str(moi), str(hien))
        m["ban_dung"] = "model lớn (đã soát lại)"
        ket.append((t, True, "bản cũ giữ ở %s.ban-dau.*" % ten))
    C.ghi_hang(ra, hang)
    return ket


def khoi_phuc(ra, hang, ten_ds):
    """Clip nghi loại nhầm: người dùng đã nghe và đồng ý, nhận bản model lớn làm lời của clip, trạng thái thành xong."""
    import hang_cho as H
    ket = []
    for t in ten_ds:
        m = tim_muc(hang, t)
        if not m:
            ket.append((t, False, "không có clip tên này trong hàng"))
            continue
        if m["trang_thai"] == H.XONG:
            ket.append((t, False, "clip này đã có lời, không cần khôi phục (muốn dùng bản model lớn: --ap-dung)"))
            continue
        ten = m["ten_ra"]
        lon = ra / "_soat" / (ten + ".lon.json")
        if not lon.is_file():
            ket.append((t, False, "chưa có bản model lớn không qua bộ lọc câu quen thuộc: chạy soat_lai.py --ra ... trước"))
            continue
        meta_p = ra / "_soat" / (ten + ".meta.json")
        try:
            meta = C.doc_json(meta_p)
        except (OSError, ValueError):
            meta = {}
        if not meta.get("khong_loc"):
            ket.append((t, False, "bản model lớn này đã qua bộ lọc câu quen thuộc, không dùng để khôi phục: chạy lại soat_lai.py"))
            continue
        for d in (".srt", ".txt", ".json"):
            moi = ra / "_soat" / (ten + ".lon" + d)
            if moi.is_file():
                shutil.copy2(str(moi), str(ra / (ten + d)))
        cau = C.doc_cau(lon)
        kq = dict(m.get("ket_qua") or {})
        kq.update({"co_loi": True, "ly_do": None, "so_cau": len(cau), "so_tu": sum(len(c["chu"].split()) for c in cau),
                   "nguon_loi": "model lớn %s, khôi phục theo quyết định của người dùng" % meta.get("mo_hinh")})
        m["ket_qua"] = kq
        m["trang_thai"] = H.XONG
        m["thong_bao"] = "khôi phục theo quyết định của người dùng (bản model lớn %s)" % meta.get("mo_hinh")
        m["ban_dung"] = "model lớn (khôi phục)"
        m["ky_tu_la"] = C.ky_tu_la(" ".join(c["chu"] for c in cau))
        ket.append((t, True, "đã ghi %s.srt, .txt, .json từ bản model lớn (%d câu, %d từ)" % (ten, len(cau), kq["so_tu"])))
    C.ghi_hang(ra, hang)
    H.ghi_tong_hop(ra, hang)
    return ket


def dong_khac(k):
    kieu = {"chi-khac-dau": "chỉ khác dấu", "thieu-o-ban-nho": "bản nhỏ thiếu", "thua-o-ban-nho": "bản nhỏ thừa", "doi-tu": "đổi từ"}[k["loai"]]
    return "  khoảng giây %s [%s]: ...%s | nhỏ \"%s\" | lớn \"%s\" | %s..." % (k["khoang_giay"], kieu, k.get("truoc", ""), k["ban_nho"], k["ban_lon"], k.get("sau", ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ra", default="boc-loi-ket-qua")
    ap.add_argument("--mo-hinh-lon", default=None, help="tên ngắn (mlx: tiny, base, small, medium, large-v3, large-v3-turbo; faster-whisper: tiny, base, small, medium, large-v3) hoặc tên đầy đủ")
    ap.add_argument("--clip", nargs="+", default=None, metavar="TEN", help="chỉ soát các clip này")
    ap.add_argument("--han-clip", type=int, default=1800, help="giây tối đa cho model lớn bóc một clip (mặc định 1800)")
    ap.add_argument("--lam-lai", action="store_true", help="bóc lại bằng model lớn dù đã có kết quả cũ")
    ap.add_argument("--nguong-khop", type=float, default=NGUONG_KHOP)
    ap.add_argument("--ap-dung", nargs="+", default=None, metavar="TEN", help="dùng bản model lớn làm bản chính cho các clip này (bản cũ giữ lại .ban-dau)")
    ap.add_argument("--khoi-phuc", nargs="+", default=None, metavar="TEN", help="clip nghi loại nhầm: nhận bản model lớn làm lời của clip (chỉ sau khi người dùng nghe và đồng ý)")
    a = ap.parse_args()
    ra = Path(a.ra).absolute()
    hang = C.doc_hang(ra)
    if not hang:
        C.thoat("Chưa có hàng chờ ở %s. Lập bằng hang_cho.py chay trước:\n  %s" % (ra, C.lenh_py(Path(__file__).resolve().with_name("hang_cho.py"), "chay", "<thư mục clip>", "--ra", str(ra))))
    luu = hang["tuy_chon"]
    if a.ap_dung:
        for t, ok, tb in ap_dung(ra, hang, a.ap_dung):
            print("%s %s: %s" % ("ĐÃ ÁP DỤNG" if ok else "KHÔNG ÁP DỤNG", t, tb))
        return 0
    if a.khoi_phuc:
        loi = False
        for t, ok, tb in khoi_phuc(ra, hang, a.khoi_phuc):
            print("%s %s: %s" % ("ĐÃ KHÔI PHỤC" if ok else "KHÔNG KHÔI PHỤC", t, tb))
            loi = loi or not ok
        return 1 if loi else 0
    engine = chon_engine(luu)
    if a.mo_hinh_lon:
        a.mo_hinh_lon, ghi_chu = C.chuan_ten_model(a.mo_hinh_lon, luu.get("may") or "auto")
        if ghi_chu:
            print(ghi_chu, flush=True)
    lon = a.mo_hinh_lon or mac_dinh_lon(engine, luu.get("mo_hinh"))
    if lon == luu.get("mo_hinh"):
        C.thoat("Model soát (%s) trùng model đã bóc. Chọn model lớn hơn bằng --mo-hinh-lon." % lon)
    muc = [m for m in hang["muc"] if m["trang_thai"] in ("xong", "nghi-loai-nham") and (not a.clip or m["ten_ra"] in a.clip or Path(m["tep"]).stem in a.clip)]
    if not muc:
        C.thoat("Không có clip nào đã bóc có lời hoặc nghi loại nhầm để soát%s." % (" (tên không khớp)" if a.clip else ""))
    print("Soát lại %d clip bằng model: %s (bóc lần đầu bằng: %s)" % (len(muc), lon, luu.get("mo_hinh") or "model mặc định"), flush=True)
    kq_all, co_loi_soat = [], False
    t0 = time.time()
    for i, m in enumerate(muc, 1):
        t1 = time.time()
        nghi = m["trang_thai"] == "nghi-loai-nham"
        print("[%d/%d] %s%s ..." % (i, len(muc), m["ten_ra"], " (nghi loại nhầm: bóc lại không qua danh sách câu quen thuộc)" if nghi else ""), flush=True)
        try:
            tt, meta = boc_ban_lon(m, ra, luu, lon, a.han_clip, a.lam_lai, khong_loc=True if nghi else None)
        except C.LoiNang as e:
            C.thoat("DỪNG: %s" % e)
        if tt == "loi":
            co_loi_soat = True
            kq_all.append({"clip": m["ten_ra"], "ket_luan": "KHÔNG SOÁT ĐƯỢC", "ly_do": meta, "khac": []})
            print("    -> không soát được: %s" % (meta.splitlines()[0] if meta else ""))
            continue
        lon_p = ra / "_soat" / (m["ten_ra"] + ".lon.json")
        cau_lon = C.doc_cau(lon_p) if lon_p.is_file() else []
        if nghi:
            r = so_sanh_nghi_loai(m.get("cau_bi_loai", []), cau_lon, meta.get("muc_tin"))
            r.update({"clip": m["ten_ra"], "nghi_loai_nham": True, "khac": [], "mo_hinh_nho": luu.get("mo_hinh"), "mo_hinh_lon": lon, "lon_co_loi": meta.get("co_loi")})
        else:
            try:
                nho = C.doc_cau(ra / (m["ten_ra"] + ".json"))
            except (OSError, ValueError):
                nho = []
            r = so_sanh(nho, cau_lon, a.nguong_khop)
            if r["ket_luan"] == "NGHI ẢO GIÁC" and not meta.get("khong_loc"):
                # model lớn không ra chữ nào: có thể chính bộ lọc câu quen thuộc đã xoá lời thật (như câu kết "cảm ơn các bạn đã xem"). Bóc lại không qua bộ lọc đó rồi so tiếp.
                print("    -> model lớn không ra chữ; bóc lại không qua danh sách câu quen thuộc để chắc chắn ...", flush=True)
                tt2, meta2 = boc_ban_lon(m, ra, luu, lon, a.han_clip, True, khong_loc=True)
                if tt2 != "loi":
                    lon2 = ra / "_soat" / (m["ten_ra"] + ".lon.json")
                    cau2 = C.doc_cau(lon2) if lon2.is_file() else []
                    if cau2:
                        tt, meta, cau_lon = tt2, meta2, cau2
                        r = so_sanh(nho, cau_lon, a.nguong_khop)
            if meta.get("khong_loc") and cau_lon:
                loai = [b for b in (meta.get("bo") or []) if b.get("ly_do") == "câu bịa quen thuộc"]
                r["ly_do"] += "; model lớn CHỈ nghe ra lời khi bỏ bộ lọc câu quen thuộc%s (có thể là lời thật bị bộ lọc loại, nghe lại)" % (
                    (", câu bị lọc: " + "; ".join('"%s"' % b["chu"] for b in loai[:3])) if loai else "")
                r["loc_loai_lon"] = [b["chu"] for b in loai]
            r.update({"clip": m["ten_ra"], "mo_hinh_nho": luu.get("mo_hinh"), "mo_hinh_lon": lon, "lon_co_loi": meta.get("co_loi"),
                      "van_ban_nho": " ".join(c["chu"] for c in nho), "van_ban_lon": " ".join(c["chu"] for c in cau_lon)})
        kq_all.append(r)
        print("    -> %s (%s, %.0f giây)" % (r["ket_luan"], "dùng lại kết quả cũ" if tt == "dung-lai" else "đã bóc lại", time.time() - t1), flush=True)
    C.ghi_json(ra / "soat-lai.json", kq_all)
    dong = []
    for r in kq_all:
        if r.get("nghi_loai_nham"):
            dong.append("%s: %s (clip đang xếp KHÔNG CÓ LỜI vì bộ lọc loại câu giống câu bịa quen thuộc)" % (r["clip"], r["ket_luan"]))
            dong.append("  Lý do: %s" % r.get("ly_do", ""))
            for c in r.get("cau_bi_loai", []):
                dong.append("  Câu bị bộ lọc loại, giây %s: \"%s\"" % (c.get("tu_giay"), c["chu"]))
            if r.get("van_ban_lon"):
                dong.append("  Model lớn nghe ra: \"%s\"" % r["van_ban_lon"])
            if "no_speech_tb" in r:
                dong.append("  Độ tin của model lớn: no_speech trung bình %s (càng thấp càng chắc có tiếng nói), logprob trung bình %s (càng gần 0 càng chắc)." % (r["no_speech_tb"], r["logprob_tb"]))
            if r["ket_luan"].startswith("CÓ THỂ"):
                dong.append("  Máy KHÔNG tự khôi phục. Nghe lại clip; nếu đúng là lời thật thì khôi phục: %s" % C.lenh_py(Path(__file__).resolve(), "--ra", str(ra), "--khoi-phuc", r["clip"]))
            continue
        dong.append("%s: %s%s" % (r["clip"], r["ket_luan"], (" (khớp %.0f%% theo từ, %.0f%% nếu bỏ qua dấu)" % (r["khop"] * 100, r["khop_khong_dau"] * 100)) if "khop_khong_dau" in r else ""))
        if r.get("ly_do"):
            dong.append("  Lý do: %s" % r["ly_do"])
        for k in r["khac"][:12]:
            dong.append(dong_khac(k))
        if len(r["khac"]) > 12:
            dong.append("  ... còn %d chỗ khác nữa, xem soat-lai.json" % (len(r["khac"]) - 12))
        if r.get("so_chi_co_o_ban_nho") or r.get("so_chi_co_o_ban_lon"):
            dong.append("  SỐ LIỆU khác nhau: số chỉ có ở bản nhỏ: %s; số chỉ có ở bản lớn: %s. Hỏi lại người nói hoặc nghe lại." % (", ".join(r.get("so_chi_co_o_ban_nho") or []) or "không có", ", ".join(r.get("so_chi_co_o_ban_lon") or []) or "không có"))
    (ra / "soat-lai.txt").write_text("\n".join(dong) + "\n", encoding="utf-8")
    d = {}
    for r in kq_all:
        d[r["ket_luan"]] = d.get(r["ket_luan"], 0) + 1
    print("===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    print("Soát lại %d clip bằng model lớn hơn (%s):" % (len(kq_all), lon))
    for k, v in d.items():
        print("  %s: %d" % (k, v))
    for r in kq_all:
        if r.get("nghi_loai_nham"):
            print("  - %s (xếp không lời, nghi loại nhầm): %s. %s" % (r["clip"], r["ket_luan"], r.get("ly_do", "")))
            for c in r.get("cau_bi_loai", []):
                print("      câu bị loại, giây %s: \"%s\"" % (c.get("tu_giay"), c["chu"]))
        elif r["ket_luan"] != "KHỚP":
            print("  - %s: %s. %s" % (r["clip"], r["ket_luan"], r.get("ly_do", "")))
    print("Báo cáo đầy đủ: %s" % (ra / "soat-lai.txt"))
    print("Model lớn không đảm bảo đúng tuyệt đối: chỗ nào hai bản khác nhau thì người nghe lại quyết định.")
    print("===== HẾT KHỐI =====")
    me = Path(__file__).resolve()
    ung = [r["clip"] for r in kq_all if r["ket_luan"] in ("NÊN NGHE LẠI", "KHÁC NHIỀU") and r.get("lon_co_loi")]
    if ung:
        print("Nếu muốn dùng bản model lớn làm bản chính (bản cũ được giữ): %s" % C.lenh_py(me, "--ra", str(ra), "--ap-dung", ung[0]))
    kp = [r["clip"] for r in kq_all if r["ket_luan"].startswith("CÓ THỂ LÀ LỜI THẬT")]
    if kp:
        print("Clip nghi loại nhầm được model lớn xác nhận. Cho người dùng NGHE LẠI, đồng ý thì khôi phục: %s" % C.lenh_py(me, "--ra", str(ra), "--khoi-phuc", *kp))
    print("Xuất theo mẫu: %s" % C.lenh_py(me.with_name("xuat_mau.py"), "--ra", str(ra), "--mau", "van-ban", "--ban", "lon"))
    print("Tổng thời gian: %.0f giây" % (time.time() - t0))
    return 1 if co_loi_soat else 0


if __name__ == "__main__":
    sys.exit(main())
