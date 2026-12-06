# -*- coding: utf-8 -*-
"""Tạo giọng đọc, phần mở rộng: bảng sửa từ mở rộng, chạy hàng loạt, nghe lại bắt câu lệch.
Chạy bằng Python trong môi trường đã cài bộ giọng (xem SKILL.md). Chỉ clone giọng của chính mình hoặc người đã đồng ý
bằng văn bản; mẫu giọng lưu bằng lệnh `mau` của tao_giong.py (có sẵn trong skill).

    py tao_giong_mo_rong.py kiem-bang  bang1.json bang2.csv ...          soát bảng sửa từ
    py tao_giong_mo_rong.py xem-chu    loi.txt --bang bang.json           xem máy sẽ đọc chữ gì (không tạo giọng)
    py tao_giong_mo_rong.py lo         loi1.txt thu-muc-loi/ --mau toi    tạo giọng hàng loạt, có hàng chờ, chạy tiếp khi đứt
    py tao_giong_mo_rong.py nghe-lai   thu-muc-ra [--sua-lech --mau toi]  bắt câu lệch trong thư mục giọng đã tạo
"""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import hashlib
import json
import os
import re
import shutil
import threading
import time
import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import tao_giong as L
import chu_mo_rong as C
import dong_co as D
import nghe_mo_rong as N

SCRIPT = Path(os.path.abspath(__file__))       # không phân giải liên kết: in đúng đường dẫn người dùng đã gọi
NGUONG = L.NGUONG_KHOP
GHI_CHAP_NHAN = "người dùng đã nghe và chấp nhận"


def tuyet_doi(p):
    """Đường dẫn tuyệt đối nhưng KHÔNG phân giải liên kết (khác resolve)."""
    return Path(os.path.abspath(str(p)))


def py_nguoi_dung():
    """Python đúng như người dùng đã gọi, không phân giải liên kết, để in trong lệnh bước tiếp.
    Python trên Mac chạy qua một lớp khởi động nên sys.executable đã là đường dẫn thật; vì vậy thử lần lượt những chỗ người dùng
    thường gọi: tham số dòng lệnh gốc, biến TAO_GIONG_PY, môi trường ảo đang bật (VIRTUAL_ENV), môi trường mặc định TaoGiong.
    Chỉ nhận ứng viên trỏ đúng vào bộ Python đang chạy; không có thì dùng sys.executable."""
    home = Path.home() / "TaoGiong" / ".venv"
    ung_vien = []
    a0 = (getattr(sys, "orig_argv", None) or [""])[0]
    if a0:
        ung_vien.append(os.path.abspath(a0) if (os.sep in a0 or (os.altsep and os.altsep in a0)) else (shutil.which(a0) or ""))
    ung_vien.append(os.environ.get("TAO_GIONG_PY", ""))
    ve = os.environ.get("VIRTUAL_ENV", "")
    for goc in ([ve] if ve else []) + [str(home)]:
        ung_vien.append(os.path.join(goc, "Scripts", "python.exe") if os.name == "nt" else os.path.join(goc, "bin", "python"))
    for c in ung_vien:
        try:
            if not c or not os.path.exists(c) or not os.path.samefile(c, sys.executable):
                continue
            goc = os.path.dirname(os.path.dirname(c))
            if os.path.exists(os.path.join(goc, "pyvenv.cfg")) and not os.path.samefile(goc, sys.prefix):
                continue
            return c
        except OSError:
            continue
    return sys.executable


class HetGio(Exception):
    def __init__(self, da=0):
        super().__init__("hết hạn")
        self.da = da


def q(x):
    return '"%s"' % x


def lenh(*phan):
    """Lệnh đầy đủ để người dùng chép chạy tiếp: Python và tệp mã bằng đường dẫn đầy đủ, mọi chuỗi lạ có nháy kép."""
    return " ".join([q(py_nguoi_dung()), q(SCRIPT)] + [str(p) if re.fullmatch(r"[\w.,=-]+", str(p)) else q(p) for p in phan])


def thoat(msg, ma=1):
    print(msg, flush=True)
    sys.exit(ma)


def ghi_json(p, du):
    t = Path(str(p) + ".tmp")
    t.write_text(json.dumps(du, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(t, p)


def doc_cau(vao):
    return [l.strip() for l in Path(vao).read_text(encoding="utf-8-sig").splitlines() if l.strip()]


# ---------------------------------------------------------------- bảng
def cot_tu_chuoi(s):
    cot = {}
    for phan in [p for p in re.split(r"\s*;\s*|,\s*(?=\w+=)", s or "") if p.strip()]:
        if "=" not in phan:
            thoat("--cot phải dạng viet=TênCột,doc=TênCột (nhận được: %s)" % phan, 2)
        k, v = phan.split("=", 1)
        if k.strip() not in C.BI_DANH:
            thoat("--cot: tên trường lạ \"%s\" (nhận: %s)" % (k.strip(), ", ".join(C.BI_DANH)), 2)
        cot[k.strip()] = v.strip()
    return cot


def lenh_lai(bo_di=()):
    """Đúng lệnh vừa chạy, đường dẫn tệp và thư mục ra thành đường dẫn đầy đủ (để chạy lại từ thư mục nào cũng được)."""
    kq, truoc = [], ""
    for n, x in enumerate(sys.argv[1:]):
        if x in bo_di:
            continue
        if n and (truoc == "--ra-goc" or (not x.startswith("--") and Path(x).exists())):     # n=0 là tên lệnh con, giữ nguyên
            x = str(tuyet_doi(x))
        kq.append(x)
        truoc = x
    return lenh(*kq)


def tham_so_bang(a):
    """Các tham số bảng của lệnh hiện tại, để in lại trong lệnh bước tiếp (đường dẫn đầy đủ)."""
    kq = []
    for b in getattr(a, "bang", None) or []:
        kq += ["--bang", str(tuyet_doi(b))]
    for t in getattr(a, "bang_mau", None) or []:
        kq += ["--bang-mau", t]
    if getattr(a, "cot", ""):
        kq += ["--cot", a.cot]
    for c in getattr(a, "bo_qua_cot", None) or []:
        kq += ["--bo-qua-cot", c]
    return kq


def nap_bang_tu_tham_so(a, chiu_loi=False):
    bang = C.nap_bang(a.bang or [], cot_tu_chuoi(a.cot), a.bo_qua_cot or [], a.bang_mau or [])
    loi, cb, so = C.soat_bang(bang)
    if loi and not chiu_loi:
        print("BẢNG SỬA TỪ CÓ %d LỖI, dừng. Sửa rồi chạy lại:" % len(loi))
        for l in loi:
            print("  - " + l)
        print("Soát lại bảng: " + lenh("kiem-bang", *(a.bang or [])))
        sys.exit(1)
    return bang, loi, cb, so


def lenh_kiem_bang(a):
    a.bang = list(a.bang or []) + list(a.tep_bang or [])
    if not (a.bang or a.bang_mau):
        thoat("Cho ít nhất một tệp bảng. Ví dụ: " + lenh("kiem-bang", "bang-sua-tu.json"), 2)
    bang, loi, cb, so = nap_bang_tu_tham_so(a, chiu_loi=True)
    for b in bang:
        print("Bảng %s: %d mục" % (b.ten, len(b.muc)))
    for c in cb:
        print("  cảnh báo: " + c)
    for l in loi:
        print("  LỖI: " + l)
    print("Kết luận: %d bảng, %d mục, %d lỗi, %d cảnh báo." % (len(bang), so, len(loi), len(cb)))
    if loi:
        print("Chưa dùng được. Sửa các lỗi trên rồi chạy lại đúng lệnh vừa rồi.")
        sys.exit(1)
    print("Bảng dùng được. Bước tiếp: xem máy đọc thế nào: " + lenh("xem-chu", "--cau", "câu của bạn", *tham_so_bang(a)))


def ten_mau_co_san():
    return sorted(p.name[:-len(".dong-y.txt")] for p in L.MAU_DIR.glob("*.dong-y.txt")) if L.MAU_DIR.is_dir() else []


def lenh_xem_chu(a):
    try:
        qt = C.chon_quy_tac(a.quy_tac)
    except ValueError as e:
        thoat(str(e), 2)
    bang, loi, cb, so = nap_bang_tu_tham_so(a)
    cau = list(a.cau or [])
    nhan = [""] * len(cau)
    viec = tim_viec(a.vao) if a.vao else []
    for v in viec:
        d = doc_cau(v["vao"])
        cau += d
        nhan += [v["id"]] * len(d)
    if not cau:
        thoat("Cho ít nhất một câu: --cau \"...\" hoặc tệp lời. Ví dụ: " + lenh("xem-chu", "--cau", "Họp lúc 14h30 ngày 25/12/2026"), 2)
    dem = {}
    dong = []
    for i, c in enumerate(cau, 1):
        d = C.chu_doc_mo_rong(c, bang, qt, dem)
        if len(viec) > 1 and (i == 1 or nhan[i - 1] != nhan[i - 2]):
            print("== %s" % nhan[i - 1])
        print("%d) viết: %s\n   đọc: %s" % (i, c, d))
        dong.append((i, c, d))
    ap = dict(dem)
    ap.update(C.gom_dem(bang))
    print("Đã áp dụng: " + ("; ".join("%s x%d" % (k, v) for k, v in ap.items()) if ap else "không có quy tắc hay mục bảng nào khớp"))
    chua = ["%s: %s" % (b.ten, m["viet"]) for b in bang for m in b.muc if not m["dem"]]
    if chua:
        print("Mục bảng chưa khớp câu nào: " + "; ".join(chua))
    if a.ra:
        Path(a.ra).write_text("| Câu | Viết | Đọc |\n|---|---|---|\n" + "\n".join("| %d | %s | %s |" % x for x in dong) + "\n", encoding="utf-8")
        print("Đã ghi bảng xem trước: " + str(a.ra))
    print("Bước tiếp: tạo giọng hàng loạt (đổi tên sau --mau nếu dùng mẫu khác; chưa có mẫu thì lưu mẫu trước): " +
          lenh("lo", *([v["vao"] for v in viec] or ["loi.txt"]), "--mau", (ten_mau_co_san() or ["TÊN-MẪU"])[0], *tham_so_bang(a)))


# ---------------------------------------------------------------- tạo giọng
def chuan_bi_viec(vao, bang, qt, ma_mau, kieu):
    cau = doc_cau(vao)
    if not cau:
        raise ValueError("tệp lời trống")
    viec = []
    for i, c in enumerate(cau, 1):
        doc = C.chu_doc_mo_rong(c, bang, qt)
        ma = hashlib.sha1(("%s|%s|%s|%s" % (ma_mau, kieu, L.CFG["num_step"], doc)).encode()).hexdigest()[:8]
        viec.append(dict(i=i, cau=c, doc=doc, ten="%03d_%s" % (i, ma)))
    return viec


def chuan_hoa_nghe(bang, qt):
    """Đưa chữ máy nghe về cùng dạng với chữ đọc: áp bảng sửa từ và quy tắc đọc (không làm đổi bộ đếm 'đã áp dụng')."""
    muc = [m for b in bang for m in b.muc]

    def f(s):
        truoc = [m["dem"] for m in muc]
        try:
            return C.chu_doc_mo_rong(s, bang, qt)
        finally:
            for m, d in zip(muc, truoc):
                m["dem"] = d
    return f


def doc_chap_nhan(ra):
    f = Path(ra) / "chap-nhan.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except ValueError:
        return {}


def ghep_noi(ra, ten_theo_thu_tu):
    phan, sr = [], L.SR
    for t in ten_theo_thu_tu:
        x, sr = L.doc_wav(ra / "cau" / (t + ".wav"))
        phan += [x, np.zeros(int(0.35 * sr), np.float32)]
    if phan:
        L.ghi_wav(ra / "noi.wav", np.concatenate(phan[:-1]), sr)


def tao_cac_cau(dc, lay_prompt, ra, viec, ep, kieu, tu_nghe, so_lan, han_het, chuan_hoa=None):
    """Giống lệnh tao của tao_giong.py, trả (số câu tạo mới, dict so). Cùng tên tệp, cùng mã băm, nên dùng chung được bộ nhớ đệm."""
    cau_dir = ra / "cau"
    cau_dir.mkdir(parents=True, exist_ok=True)
    con = {v["ten"] for v in viec}
    for f in cau_dir.glob("*.wav"):
        if f.stem not in con:
            (ra / "cu").mkdir(exist_ok=True)
            f.replace(ra / "cu" / f.name)
    can = [v for v in viec if v["i"] in ep or not (cau_dir / (v["ten"] + ".wav")).exists()]
    so_f = ra / "so.json"
    so = json.loads(so_f.read_text(encoding="utf-8")) if so_f.exists() else {}
    prompt = lay_prompt() if can else None
    for da, v in enumerate(can):
        if han_het and time.time() > han_het:
            raise HetGio(da)
        tot = None
        for lan in range(so_lan if tu_nghe else 1):
            seed = int(hashlib.sha1(v["doc"].encode()).hexdigest()[:7], 16) + (lan + (7 if v["i"] in ep else 0)) * 7919
            f = cau_dir / ("%s.l%d.wav" % (v["ten"], lan))
            dc.tao(prompt, v["doc"], seed, kieu, f)
            r = dict(file=f, dai=round(len(L.doc_wav(f)[0]) / L.SR, 2), diem=None, nghe=None, khop_theo=None, diem_doc=None)
            if tu_nghe:
                r["nghe"] = dc.nghe(f)
                r["diem"], r["khop_theo"], _, r["diem_doc"] = N.cham(v["doc"], r["nghe"], chuan_hoa)
            print("  câu %d lần %d: %s" % (v["i"], lan + 1, ("khớp %.2f%s" % (r["diem"], " (theo chữ viết gốc, so thẳng chữ đọc chỉ %.2f)" % r["diem_doc"] if r["khop_theo"] == "chu-viet-goc" else ""))
                                           if r["diem"] is not None else "đã tạo"), flush=True)
            if tot is None or (r["diem"] or 0) > (tot["diem"] or 0):
                tot = r
            if not tu_nghe or r["diem"] >= NGUONG:
                break
        for f in cau_dir.glob(v["ten"] + ".l*.wav"):
            if f != tot["file"]:
                f.unlink()
        os.replace(tot["file"], cau_dir / (v["ten"] + ".wav"))
        so[v["ten"]] = dict(i=v["i"], cau=v["cau"], doc=v["doc"], dai_s=tot["dai"], diem=tot["diem"], nghe=tot["nghe"],
                            khop_theo=tot["khop_theo"], diem_chu_doc=tot["diem_doc"])
        ghi_json(so_f, so)
    return len(can), so


def viet_bao_cao(ra, viec, so, so_moi, tu_nghe):
    chap = doc_chap_nhan(ra)
    nghi = [so[v["ten"]] for v in viec if so.get(v["ten"], {}).get("diem") is not None and so[v["ten"]]["diem"] < NGUONG and v["ten"] not in chap]
    dong = ["# Giọng đọc: %d câu" % len(viec), "", "- File ghép: noi.wav; từng câu: cau/", "- Tạo mới lượt này: %d câu" % so_moi]
    if tu_nghe:
        dong.append("- Chấm điểm: máy nghe lại rồi so với chữ đọc VÀ với chữ viết gốc (sau khi đưa số, viết tắt, tiền, giờ về cùng dạng bằng bảng sửa từ và quy tắc đọc), lấy điểm cao hơn.")
        dong.append("- Câu máy nghe lại thấy lệch chữ (cần nghe bằng tai): %d" % len(nghi))
        for r in nghi:
            dong.append("  - Câu %d \"%s\" (khớp %.2f), máy nghe ra: \"%s\"" % (r["i"], r["cau"], r["diem"], r["nghe"]))
        for v in viec:
            r = so.get(v["ten"], {})
            if r.get("khop_theo") == "chu-viet-goc":
                dong.append("  - Câu %d khớp theo chữ viết gốc (máy nghe ghi số hoặc viết tắt): khớp %.2f, so thẳng chữ đọc chỉ %.2f; máy nghe ra: \"%s\"" % (
                    r["i"], r["diem"], r.get("diem_chu_doc") or 0, r["nghe"]))
    else:
        dong.append("- Chưa bật --tu-nghe nên chưa kiểm chữ tự động. Kiểm sau bằng: " + lenh("nghe-lai", str(ra)))
    (ra / "bao-cao.md").write_text("\n".join(dong) + "\n", encoding="utf-8")
    return [r["i"] for r in nghi]


def tim_viec(cac_vao):
    kq, dung = [], set()
    for v in cac_vao:
        p = Path(v)
        if p.is_dir():
            ds = sorted(f for f in p.iterdir() if f.is_file() and f.suffix.lower() == ".txt")
            if not ds:
                thoat("Thư mục lời không có tệp .txt: %s" % p)
        elif p.is_file():
            ds = [p]
        else:
            thoat("Không thấy: %s" % p)
        for f in ds:
            ten = re.sub(r"[\\/:*?\"<>|]+", "-", f.stem).strip(" .") or "loi"
            goc, n = ten, 2
            while ten in dung:
                ten = "%s-%d" % (goc, n)
                n += 1
            dung.add(ten)
            kq.append(dict(id=ten, vao=str(tuyet_doi(f))))
    return kq


def dau_vet(vao, bang_tep, mau_ma, kieu, qt, tu_nghe, so_lan):
    h = hashlib.sha1()
    h.update(Path(vao).read_bytes())
    for t in bang_tep:
        h.update(Path(t).read_bytes() if Path(t).is_file() else b"-")
    h.update(("|%s|%s|%s|%s|%s" % (mau_ma, kieu, ",".join(qt), tu_nghe, so_lan)).encode())
    return h.hexdigest()[:12]


def lenh_lo(a):
    try:
        qt = C.chon_quy_tac(a.quy_tac)
    except ValueError as e:
        thoat(str(e), 2)
    bang, loi, cb, so_muc = nap_bang_tu_tham_so(a)
    wav, txt, dy = L.MAU_DIR / (a.mau + ".wav"), L.MAU_DIR / (a.mau + ".txt"), L.MAU_DIR / (a.mau + ".dong-y.txt")
    chua_mau = None
    if not (wav.is_file() and txt.is_file()):
        chua_mau = "chưa có mẫu giọng '%s': lưu mẫu trước khi tạo thật (lệnh `mau` của tao_giong.py, hỏi người dùng xác nhận trước)." % a.mau
    elif not dy.is_file():
        chua_mau = "mẫu '%s' chưa có xác nhận đồng ý giọng: lưu lại mẫu bằng lệnh `mau --xac-nhan-giong-cua-minh` trước khi tạo thật." % a.mau
    if chua_mau and not a.xem_truoc:
        thoat(chua_mau[0].upper() + chua_mau[1:])
    ma_mau = hashlib.sha1(wav.read_bytes() + txt.read_bytes()).hexdigest()[:10] if not chua_mau else "chua-co-mau"
    viec = tim_viec(a.vao)
    ra_goc = tuyet_doi(a.ra_goc)
    if not a.xem_truoc:
        ra_goc.mkdir(parents=True, exist_ok=True)
    bang_tep = list(a.bang or []) + [str(C.THU_MUC_MAU / ("bang-%s.json" % t)) for t in (a.bang_mau or [])]
    st_f = ra_goc / "hang-cho.json"
    st = json.loads(st_f.read_text(encoding="utf-8")) if st_f.exists() else {}
    cu = {v["id"]: v for v in st.get("viec", [])}
    ep = {int(i) for i in a.lam_lai.split(",") if i}
    for v in viec:
        v["ra"] = str(ra_goc / v["id"])
        v["dau_vet"] = dau_vet(v["vao"], bang_tep, ma_mau, a.kieu, qt, a.tu_nghe, a.so_lan)
        k = cu.get(v["id"], {})
        if k.get("dau_vet") == v["dau_vet"] and k.get("trang_thai") == "xong" and not ep:
            v.update(trang_thai="xong", so_cau=k.get("so_cau"), tao_moi=0, lech=k.get("lech", 0), lech_so=k.get("lech_so", []), thong_bao=k.get("thong_bao", ""))
        else:
            v.update(trang_thai="cho", so_cau=None, tao_moi=0, lech=0, lech_so=[], thong_bao="")
    # xem trước: không cần model
    for v in viec:
        try:
            vi = chuan_bi_viec(v["vao"], bang, qt, ma_mau, a.kieu)
            v["so_cau"] = len(vi)
            v["can"] = sum(1 for x in vi if not (Path(v["ra"]) / "cau" / (x["ten"] + ".wav")).exists())
            if v["trang_thai"] == "xong":       # số câu lệch lấy lại từ so.json (nghe-lai --sua-lech có thể đã sửa)
                sf = Path(v["ra"]) / "so.json"
                sj = json.loads(sf.read_text(encoding="utf-8")) if sf.is_file() else {}
                chap = doc_chap_nhan(v["ra"])
                v["lech_so"] = [x["i"] for x in vi if sj.get(x["ten"], {}).get("diem") is not None and sj[x["ten"]]["diem"] < NGUONG and x["ten"] not in chap]
                v["lech"] = len(v["lech_so"])
        except Exception as e:
            v.update(trang_thai="loi", thong_bao=str(e))
    if a.xem_truoc:
        print("XEM TRƯỚC (chưa tạo gì). Mẫu '%s', kiểu %s, quy tắc: %s" % (a.mau, a.kieu, ",".join(qt) or "không"))
        if chua_mau:
            print("CẢNH BÁO: " + chua_mau)
        for v in viec:
            if v["trang_thai"] == "xong":
                print("  %s: xong rồi (không đổi từ lần trước)" % v["id"])
            elif v["trang_thai"] == "loi":
                print("  %s: LỖI %s" % (v["id"], v["thong_bao"]))
            else:
                print("  %s: %d câu, cần tạo %d" % (v["id"], v["so_cau"], v.get("can", 0)))
        print("Chạy thật: " + lenh_lai(("--xem-truoc",)))
        return
    han_het = time.time() + a.han if a.han > 0 else None
    if a.han_cung > 0:
        tm = threading.Timer(a.han_cung, lambda: (print("QUÁ HẠN CỨNG, dừng. Chạy lại đúng lệnh cũ để làm tiếp.", flush=True), os._exit(3)))
        tm.daemon = True
        tm.start()

    def luu():
        ghi_json(st_f, dict(cap_nhat=datetime.datetime.now().isoformat(timespec="seconds"), mau=a.mau, kieu=a.kieu,
                            quy_tac=qt, bang=bang_tep, viec=[{k: v[k] for k in ("id", "vao", "ra", "trang_thai", "so_cau", "tao_moi", "lech", "lech_so", "thong_bao", "dau_vet") if k in v} for v in viec]))
    luu()
    dc = D.chon()
    hop = {}

    def lay_prompt():
        if "p" not in hop:
            dc.chuan_bi()
            hop["p"] = dc.tao_prompt(wav, txt.read_text(encoding="utf-8-sig"))
        return hop["p"]
    het_gio = False
    dang_do = None
    phai_tao = [v for v in viec if v["trang_thai"] == "cho"]
    print("%d tệp lời: %d cần chạy, %d đã xong từ trước, %d lỗi ngay từ đầu" % (
        len(viec), len(phai_tao), sum(1 for v in viec if v["trang_thai"] == "xong"), sum(1 for v in viec if v["trang_thai"] == "loi")), flush=True)
    for v in phai_tao:
        print("== %s" % v["id"], flush=True)
        try:
            for m in (mm for b in bang for mm in b.muc):
                m["dem"] = 0
            vi = chuan_bi_viec(v["vao"], bang, qt, ma_mau, a.kieu)
            ra = Path(v["ra"])
            moi, so = tao_cac_cau(dc, lay_prompt, ra, vi, ep, a.kieu, a.tu_nghe, a.so_lan, han_het, chuan_hoa_nghe(bang, qt))
            ghep_noi(ra, [x["ten"] for x in vi])
            nghi = viet_bao_cao(ra, vi, so, moi, a.tu_nghe)
            ghi_json(ra / "mo-rong.json", dict(mau=a.mau, kieu=a.kieu, quy_tac=qt, bang=bang_tep, cot=a.cot or "", bo_qua_cot=a.bo_qua_cot or [],
                                          tao_luc=datetime.datetime.now().isoformat(timespec="seconds"), ap_dung=C.gom_dem(bang)))
            v.update(trang_thai="xong", so_cau=len(vi), tao_moi=moi, lech=len(nghi), lech_so=nghi, thong_bao="")
        except HetGio as e:
            het_gio = True
            dang_do = (v["id"], e.da)
            v["thong_bao"] = "dừng vì hết hạn --han, các câu đã tạo được giữ lại"
            luu()
            break
        except D.KhongCoMay as e:
            v.update(trang_thai="loi", thong_bao=str(e))
            luu()
            print("KHÔNG TẠO ĐƯỢC GIỌNG: %s\nCác tệp lời còn lại chưa chạy. Cài môi trường giọng theo SKILL.md, rồi chạy lại đúng lệnh cũ." % e, flush=True)
            sys.exit(1)
        except Exception as e:
            v.update(trang_thai="loi", thong_bao="%s: %s" % (type(e).__name__, e))
            print("  LỖI tệp này (các tệp khác vẫn chạy): %s" % v["thong_bao"], flush=True)
        luu()
    # tổng kết
    xong = [v for v in viec if v["trang_thai"] == "xong"]
    loi_v = [v for v in viec if v["trang_thai"] == "loi"]
    cho = [v for v in viec if v["trang_thai"] == "cho"]
    tong_cau = sum(v.get("so_cau") or 0 for v in xong)
    tao_moi = sum(v.get("tao_moi") or 0 for v in xong)
    lech = sum(v.get("lech") or 0 for v in xong)
    dong = ["# Tổng kết chạy hàng loạt", "", "| Tệp lời | Trạng thái | Số câu | Tạo mới | Câu lệch | Ghi chú |", "|---|---|---|---|---|---|"]
    for v in viec:
        dong.append("| %s | %s | %s | %s | %s | %s |" % (v["id"], v["trang_thai"], v.get("so_cau") or "", v.get("tao_moi") or 0, v.get("lech") or 0, v.get("thong_bao") or ""))
    (ra_goc / "tong-ket.md").write_text("\n".join(dong) + "\n", encoding="utf-8")
    print("\nDÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG:")
    print("Hàng loạt: %d tệp lời, %d xong, %d lỗi, %d chưa chạy. Tổng %d câu xong, tạo mới %d, đã có sẵn %d, câu máy nghe thấy lệch: %s." % (
        len(viec), len(xong), len(loi_v), len(cho), tong_cau, tao_moi, tong_cau - tao_moi, lech if a.tu_nghe else "chưa kiểm (chưa bật --tu-nghe)"))
    print("Thư mục ra: %s (mỗi tệp lời một thư mục con, tổng kết ở tong-ket.md)" % ra_goc)
    for v in loi_v:
        print("Lỗi %s: %s" % (v["id"], v["thong_bao"]))
    if dang_do:
        print("Đang dở %s: đã tạo thêm %d câu trước khi hết hạn, các câu này được giữ." % dang_do)
    if cho or het_gio:
        print("CHƯA XONG. Chạy lại đúng lệnh này để làm tiếp, chỉ phần chưa xong được làm:\n" + lenh_lai())
    for v in xong:
        if v.get("lech"):
            print("Tệp %s có %d câu lệch: câu số %s. Bước tiếp: %s" % (v["id"], v["lech"], ", ".join(map(str, v.get("lech_so") or [])), lenh("nghe-lai", v["ra"])))
    sys.exit(1 if loi_v else 4 if (cho or het_gio) else 2 if lech else 0)


# ---------------------------------------------------------------- nghe lại
def phan_tich_thu_muc(ra, dc, nghe_chu, chuan_hoa):
    """Trả (danh sách kết quả từng câu theo thứ tự câu, trạng thái nghe chữ)."""
    so = json.loads((ra / "so.json").read_text(encoding="utf-8"))
    chap = doc_chap_nhan(ra)
    ds = sorted([(v.get("i", 0), t, v) for t, v in so.items() if (ra / "cau" / (t + ".wav")).is_file()])
    if not ds:
        thoat("Không có câu nào trong %s (cần thư mục có cau/ và so.json do lệnh lo hoặc tao tạo ra)." % ra)
    do = {}
    for i, t, v in ds:
        x, sr = L.doc_wav(ra / "cau" / (t + ".wav"))
        do[t] = N.do_tin_hieu(x, sr, v.get("doc", ""))
    tv_nhip = N.trung_vi([d["nhip"] for d in do.values() if d["am_tiet"] >= 4])
    tv_db = N.trung_vi([d["muc_db"] for d in do.values()]) if len(do) >= 3 else None
    kq, trang_thai = [], "da-nghe" if nghe_chu else "khong-nghe"
    for i, t, v in ds:
        r = dict(i=i, ten=t, cau=v.get("cau", ""), doc=v.get("doc", ""), tin_hieu=do[t], chap_nhan=t in chap,
                 tin=[dict(ma=m, mo_ta=mt) for m, mt in N.ket_luan_tin_hieu(do[t], tv_nhip, tv_db, len(do))], diem=None, nghe=None,
                 khop_theo=None, diem_chu_doc=None, lech_chu=[], tu_nghi=[])
        kq.append(r)
    if nghe_chu:
        for r in kq:
            try:
                r["nghe"] = dc.nghe(ra / "cau" / (r["ten"] + ".wav"))
            except D.KhongCoMay as e:
                return kq, "khong-co-may: %s" % e
            r["diem"], r["khop_theo"], r["lech_chu"], r["diem_chu_doc"] = N.so_chu(r["doc"], r["nghe"], chuan_hoa)
            r["tu_nghi"] = N.tu_nghi(r["cau"])
            print("  câu %d: khớp %.2f%s" % (r["i"], r["diem"], " (theo chữ viết gốc, so thẳng chữ đọc chỉ %.2f)" % r["diem_chu_doc"] if r["khop_theo"] == "chu-viet-goc" else ""), flush=True)
    return kq, trang_thai


def la_lech(r, ng=NGUONG):
    if r.get("chap_nhan"):
        return False
    return any(t["ma"] in N.NANG for t in r["tin"]) or (r["diem"] is not None and r["diem"] < ng)


def de_xuat(kq, bang, ng=NGUONG):
    ds, thay = [], set()
    for r in kq:
        if r["diem"] is None or r["diem"] >= ng or r.get("chap_nhan"):
            continue
        goc = set(L.tu_chuan(" ".join(l["goc"] for l in r["lech_chu"])))
        for w, loai in r["tu_nghi"]:
            k = w.lower()
            tok = set(L.tu_chuan(w))
            if not tok or not (tok <= goc or (loai == "số" and tok & goc)):
                continue            # chỉ đề xuất từ nằm đúng chỗ máy nghe lệch
            if k in thay or any(m["re"].search(w) for b in bang for m in b.muc):
                continue            # từ đã có trong bảng sửa từ của người dùng thì không đề xuất lại
            thay.add(k)
            ds.append(dict(viet=w, doc=N.ten_chu_cai(w) if loai == "viết tắt" else "", kieu="tu",
                           ghi_chu="%s; câu %d, máy nghe ra: %s" % (loai, r["i"], r["nghe"])))
    return ds


def cau_lech_chuoi(ds):
    return ("%d câu lệch: câu số %s" % (len(ds), ", ".join(str(r["i"]) for r in ds))) if ds else "0 câu lệch"


def lenh_chap_nhan(a, ra):
    so = json.loads((ra / "so.json").read_text(encoding="utf-8"))
    theo_i = {v.get("i"): t for t, v in so.items() if (ra / "cau" / (t + ".wav")).is_file()}
    try:
        ds = sorted({int(x) for x in re.split(r"[,\s]+", a.chap_nhan.strip()) if x})
    except ValueError:
        thoat("--chap-nhan nhận số thứ tự câu, ví dụ 2 hoặc 2,5 (nhận được: %s)" % a.chap_nhan, 2)
    la = [i for i in ds if i not in theo_i]
    if not ds or la:
        thoat("Thư mục này không có câu số %s (có câu số %s)." % (", ".join(map(str, la or ds)), ", ".join(map(str, sorted(theo_i)))), 2)
    cn = doc_chap_nhan(ra)
    for i in ds:
        t = theo_i[i]
        cn[t] = dict(i=i, cau=so[t].get("cau", ""), luc=datetime.datetime.now().isoformat(timespec="seconds"), ghi=GHI_CHAP_NHAN)
    ghi_json(ra / "chap-nhan.json", cn)
    print("Đã ghi vào %s: câu số %s, %s. Các lần chạy sau không báo lệch câu này nữa (sửa chữ câu thì ghi chấp nhận tự mất hiệu lực)." % (
        ra / "chap-nhan.json", ", ".join(map(str, ds)), GHI_CHAP_NHAN))
    print("Xem kết quả mới: " + lenh("nghe-lai", str(ra), "--khong-nghe"))
    sys.exit(0)


def in_buoc_tiep_lech(ra, lech, ten_mau, sau_sua):
    for r in lech:
        print("Câu số %d còn lệch%s. Nghe bằng tai tệp: %s" % (r["i"], " sau khi đã tạo lại hết số lần cho phép" if sau_sua else "", ra / "cau" / (r["ten"] + ".wav")))
        print("   Viết: %s" % r["cau"])
        if r["nghe"]:
            print("   Máy nghe ra: %s" % r["nghe"])
    so_cau = ",".join(str(r["i"]) for r in lech)
    print("Việc tiếp theo cho các câu trên:")
    print("  - Nếu tai nghe thấy ĐỌC ĐÚNG: ghi chấp nhận để lần sau không báo lại: " + lenh("nghe-lai", str(ra), "--chap-nhan", so_cau))
    print("  - Nếu tai nghe thấy đọc SAI: thêm từ đó vào bảng sửa từ (đề xuất ở de-xuat-bang.json nếu có, soát bằng kiem-bang), rồi chạy lại đúng lệnh lo cũ; chỉ câu có từ đổi được tạo lại.")
    if not sau_sua:
        print("  - Muốn máy thử đọc lại: " + lenh("nghe-lai", str(ra), "--sua-lech", "--mau", ten_mau))


def lenh_nghe_lai(a):
    ra = tuyet_doi(a.thu_muc)
    if not (ra / "so.json").is_file() or not (ra / "cau").is_dir():
        thoat("Thư mục %s không phải thư mục giọng (thiếu so.json hoặc cau/). Chạy lệnh lo trước." % ra)
    if a.chap_nhan:
        lenh_chap_nhan(a, ra)
    meta = json.loads((ra / "mo-rong.json").read_text(encoding="utf-8")) if (ra / "mo-rong.json").is_file() else {}
    if not (a.bang or a.bang_mau) and meta.get("bang"):          # dùng lại đúng bảng của lần chạy lo
        co = [b for b in meta["bang"] if Path(b).is_file()]
        if len(co) < len(meta["bang"]):
            print("Lưu ý: %d bảng sửa từ dùng ở lần chạy trước không còn ở chỗ cũ, bỏ qua." % (len(meta["bang"]) - len(co)))
        a.bang, a.cot, a.bo_qua_cot = co, meta.get("cot", ""), meta.get("bo_qua_cot") or []
    bang = nap_bang_tu_tham_so(a)[0]
    try:
        qt = C.chon_quy_tac(a.quy_tac if a.quy_tac else (",".join(meta["quy_tac"]) or "khong") if "quy_tac" in meta else "mac-dinh")
    except ValueError as e:
        thoat(str(e), 2)
    chuan_hoa = chuan_hoa_nghe(bang, qt)
    ng = a.nguong
    ten_mau = a.mau or meta.get("mau") or (ten_mau_co_san() or ["TÊN-MẪU"])[0]
    dc = D.chon()
    kq, tt = phan_tich_thu_muc(ra, dc, not a.khong_nghe, chuan_hoa)
    da_sua = []
    if a.sua_lech:
        mau = a.mau or meta.get("mau")
        kieu = a.kieu or meta.get("kieu") or "thuong"
        if not mau:
            thoat("--sua-lech cần --mau <tên mẫu giọng> (thư mục này chưa ghi mẫu đã dùng).", 2)
        wav, txt, dy = L.MAU_DIR / (mau + ".wav"), L.MAU_DIR / (mau + ".txt"), L.MAU_DIR / (mau + ".dong-y.txt")
        if not (wav.is_file() and txt.is_file() and dy.is_file()):
            thoat("Mẫu '%s' chưa có hoặc chưa xác nhận đồng ý giọng. Lưu mẫu bằng lệnh `mau --xac-nhan-giong-cua-minh`." % mau)
        lech = [r for r in kq if la_lech(r, ng)]
        if lech:
            try:
                dc.chuan_bi()
                prompt = dc.tao_prompt(wav, txt.read_text(encoding="utf-8-sig"))
            except D.KhongCoMay as e:
                thoat("KHÔNG TẠO ĐƯỢC GIỌNG: %s\nCài môi trường giọng theo SKILL.md rồi chạy lại đúng lệnh cũ." % e)
            so = json.loads((ra / "so.json").read_text(encoding="utf-8"))
            for r in lech:
                v = so[r["ten"]]
                vong = int(v.get("vong", 0)) + 1
                tot = None
                for lan in range(a.so_lan):
                    seed = int(hashlib.sha1(r["doc"].encode()).hexdigest()[:7], 16) + (3 + 4 * vong + lan) * 7919
                    f = ra / "cau" / ("%s.s%d.wav" % (r["ten"], lan))
                    dc.tao(prompt, r["doc"], seed, kieu, f)
                    x, sr = L.doc_wav(f)
                    do = N.do_tin_hieu(x, sr, r["doc"])
                    tin = N.ket_luan_tin_hieu(do, N.trung_vi([d["tin_hieu"]["nhip"] for d in kq if d["tin_hieu"]["am_tiet"] >= 4]), None, 0)
                    nghe, diem, khop_theo, diem_doc = None, None, None, None
                    if not a.khong_nghe:
                        try:
                            nghe = dc.nghe(f)
                            diem, khop_theo, _, diem_doc = N.cham(r["doc"], nghe, chuan_hoa)
                        except D.KhongCoMay:
                            pass
                    nang = sum(1 for m, _ in tin if m in N.NANG)
                    dat = nang == 0 and (diem is None or diem >= ng)
                    print("  sửa câu %d lần %d: %s%s" % (r["i"], lan + 1, "tín hiệu %s" % ("ổn" if not nang else "còn %d lỗi" % nang),
                                                       ", khớp %.2f%s" % (diem, " (theo chữ viết gốc)" if khop_theo == "chu-viet-goc" else "") if diem is not None else ""), flush=True)
                    diem_xep = (-nang, diem if diem is not None else 0)
                    if tot is None or diem_xep > tot["xep"]:
                        if tot:
                            tot["f"].unlink(missing_ok=True)
                        tot = dict(f=f, xep=diem_xep, dai=round(len(x) / sr, 2), diem=diem, nghe=nghe, khop_theo=khop_theo, diem_doc=diem_doc)
                    else:
                        f.unlink(missing_ok=True)
                    if dat:
                        break
                os.replace(tot["f"], ra / "cau" / (r["ten"] + ".wav"))
                v.update(dai_s=tot["dai"], diem=tot["diem"] if tot["diem"] is not None else v.get("diem"),
                         nghe=tot["nghe"] if tot["nghe"] is not None else v.get("nghe"), vong=vong,
                         khop_theo=tot["khop_theo"], diem_chu_doc=tot["diem_doc"])
                ghi_json(ra / "so.json", so)
                da_sua.append(r["i"])
            ghep_noi(ra, [r["ten"] for r in kq])
            kq, tt = phan_tich_thu_muc(ra, dc, not a.khong_nghe, chuan_hoa)
    elif not a.khong_nghe and tt == "da-nghe":      # cập nhật điểm vào so.json để bao-cao của lệnh lo khớp
        so = json.loads((ra / "so.json").read_text(encoding="utf-8"))
        for r in kq:
            so[r["ten"]].update(diem=r["diem"], nghe=r["nghe"], khop_theo=r["khop_theo"], diem_chu_doc=r["diem_chu_doc"])
        ghi_json(ra / "so.json", so)
    lech = [r for r in kq if la_lech(r, ng)]
    chap = [r for r in kq if r.get("chap_nhan")]
    dx = de_xuat(kq, bang, ng)
    ghi_json(ra / "nghe-lai.json", dict(nghe_chu=tt, cau=[{k: v for k, v in r.items()} for r in kq], da_sua=da_sua))
    dong = ["# Nghe lại: %d câu, %s" % (len(kq), cau_lech_chuoi(lech)), "",
            "- Số đo tín hiệu (nhịp đọc, lặng giữa câu, vỡ tiếng, độ to): đã làm cho %d câu" % len(kq),
            "- Nghe lại bằng máy nghe chữ: " + {"da-nghe": "đã làm; điểm là điểm cao hơn của hai cách so (với chữ đọc, và với chữ viết gốc sau khi đưa số, viết tắt về cùng dạng)",
                                               "khong-nghe": "bỏ qua theo --khong-nghe"}.get(tt, "CHƯA làm, " + tt)]
    if da_sua:
        dong.append("- Đã tạo lại các câu: %s" % ", ".join(map(str, da_sua)))
    if chap:
        dong.append("- Câu %s: %s (chap-nhan.json), không tính là lệch" % (", ".join(str(r["i"]) for r in chap), GHI_CHAP_NHAN))
    dong.append("")
    for r in kq:
        theo_viet = r["khop_theo"] == "chu-viet-goc"
        if not la_lech(r, ng) and not r["tin"] and not theo_viet and not r.get("chap_nhan"):
            continue
        dong.append("## Câu %d%s" % (r["i"], " (%s)" % GHI_CHAP_NHAN if r.get("chap_nhan") else "" if la_lech(r, ng) else " (chỉ lưu ý)"))
        dong.append("- Viết: %s" % r["cau"])
        if r["doc"] != r["cau"]:
            dong.append("- Máy đọc: %s" % r["doc"])
        for t in r["tin"]:
            dong.append("- Tín hiệu: " + t["mo_ta"])
        if theo_viet:
            dong.append("- Khớp theo chữ viết gốc (máy nghe ghi số hoặc viết tắt): khớp %.2f, so thẳng chữ đọc chỉ %.2f; máy nghe ra: %s" % (r["diem"], r["diem_chu_doc"], r["nghe"]))
        if r["diem"] is not None and r["diem"] < ng:
            dong.append("- Nghe lại: khớp %.2f, máy nghe ra: %s" % (r["diem"], r["nghe"]))
            for l in r["lech_chu"]:
                dong.append("  - %s: gốc \"%s\", nghe \"%s\" (từ thứ %d)" % (l["loai"], l["goc"], l["nghe"], l["vi_tri"]))
            if r["tu_nghi"]:
                dong.append("  - Từ nghi đọc sai (chỉ là nghi, nghe bằng tai để biết có đọc sai thật không): " + "; ".join("%s (%s)" % x for x in r["tu_nghi"]))
        dong.append("")
    (ra / "bao-cao-nghe-lai.md").write_text("\n".join(dong), encoding="utf-8")
    if dx:
        ghi_json(ra / "de-xuat-bang.json", dx)
    print("\nDÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG:")
    print("Nghe lại %s: %d câu, %s%s. Nghe chữ: %s." % (ra, len(kq), cau_lech_chuoi(lech),
          "; đã chấp nhận: câu số " + ", ".join(str(r["i"]) for r in chap) if chap else "",
          {"da-nghe": "đã làm", "khong-nghe": "bỏ qua theo yêu cầu"}.get(tt, "CHƯA làm (%s)" % tt)))
    if da_sua:
        print("Đã tạo lại câu số: %s." % ", ".join(map(str, da_sua)))
    print("Báo cáo: %s" % (ra / "bao-cao-nghe-lai.md"))
    if dx:
        print("Đề xuất mục cho bảng sửa từ (chỉ điền khi tai nghe thấy đọc sai thật; cột chữ đọc để trống thì phải điền): %s" % (ra / "de-xuat-bang.json"))
        print("Điền xong, soát: " + lenh("kiem-bang", str(ra / "de-xuat-bang.json")))
    if lech:
        in_buoc_tiep_lech(ra, lech, ten_mau, bool(a.sua_lech))
    sys.exit(2 if lech else 0)


def main():
    cha = argparse.ArgumentParser(add_help=False)
    cha.add_argument("--bang", action="append", help="tệp bảng sửa từ (.json, .csv, .txt), lặp được; bảng đứng trước thắng")
    cha.add_argument("--bang-mau", action="append", help="bảng dựng sẵn trong gói: cong-nghe, van-phong")
    cha.add_argument("--cot", default="", help="nối cột CSV/khoá JSON lạ, ví dụ viet=TừGốc,doc=CáchĐọc")
    cha.add_argument("--bo-qua-cot", action="append", help="tên cột CSV cố ý bỏ qua")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="lenh", required=True)
    k = sp.add_parser("kiem-bang", parents=[cha])
    k.add_argument("tep_bang", nargs="*", help="các tệp bảng cần soát")
    x = sp.add_parser("xem-chu", parents=[cha])
    x.add_argument("vao", nargs="*", help="tệp lời .txt hoặc thư mục chứa các tệp lời (nhiều cũng được)")
    x.add_argument("--cau", action="append")
    x.add_argument("--quy-tac", default="mac-dinh", help="ngay,gio,tien,sdt,don-vi,so-lon,viet-tat | mac-dinh | tat-ca | khong")
    x.add_argument("--ra", default=None)
    lo = sp.add_parser("lo", parents=[cha])
    lo.add_argument("vao", nargs="+", help="tệp lời .txt hoặc thư mục chứa các tệp lời")
    lo.add_argument("--mau", required=True)
    lo.add_argument("--ra-goc", default="giong-ra")
    lo.add_argument("--kieu", default="thuong", choices=list(L.HAU_KY))
    lo.add_argument("--quy-tac", default="mac-dinh")
    lo.add_argument("--tu-nghe", action="store_true")
    lo.add_argument("--so-lan", type=int, default=3)
    lo.add_argument("--lam-lai", default="", help="ép tạo lại các câu số (đếm từ 1 trong từng tệp), ví dụ 3,7")
    lo.add_argument("--xem-truoc", action="store_true", help="chỉ liệt kê việc sẽ làm, không tạo giọng")
    lo.add_argument("--han", type=int, default=7200, help="hết số giây này thì dừng gọn sau câu đang làm (mặc định 7200)")
    lo.add_argument("--han-cung", type=int, default=7800, help="quá số giây này thì tự tắt (mặc định 7800)")
    nl = sp.add_parser("nghe-lai", parents=[cha])
    nl.add_argument("thu_muc")
    nl.add_argument("--khong-nghe", action="store_true", help="chỉ đo tín hiệu, không chạy bộ nghe chữ")
    nl.add_argument("--sua-lech", action="store_true", help="tạo lại riêng các câu lệch")
    nl.add_argument("--mau", default=None)
    nl.add_argument("--kieu", default=None, choices=list(L.HAU_KY))
    nl.add_argument("--so-lan", type=int, default=3)
    nl.add_argument("--chap-nhan", default="", help="ghi nhận người dùng đã nghe và chấp nhận câu số này (ví dụ 2 hoặc 2,5), không báo lệch nữa")
    nl.add_argument("--quy-tac", default=None, help="quy tắc đọc dùng để đưa chữ máy nghe về cùng dạng (mặc định: như lần chạy lo)")
    nl.add_argument("--nguong", type=float, default=NGUONG, help="điểm khớp chữ dưới số này là lệch (mặc định %.2f; 0.95 là nghiêm hơn)" % NGUONG)
    a = ap.parse_args()
    {"kiem-bang": lenh_kiem_bang, "xem-chu": lenh_xem_chu, "lo": lenh_lo, "nghe-lai": lenh_nghe_lai}[a.lenh](a)


if __name__ == "__main__":
    main()
