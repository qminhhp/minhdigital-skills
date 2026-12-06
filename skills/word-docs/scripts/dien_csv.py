# -*- coding: utf-8 -*-
"""Điền hàng loạt từ CSV: mỗi dòng CSV ra một file Word, rồi kiểm từng file bằng kiem_tra.py.

Hai cách:
  1) Từ một loại văn bản (loại cơ bản hoặc loại mở rộng):
       python scripts/dien_csv.py khach.csv --loai thu-moi --chung chung.json --cot-ten "Tên công ty" --ra ket-qua/thu-moi
  2) Từ file Word mẫu riêng có {{ten_truong}}:
       python scripts/dien_csv.py khach.csv --mau-file mau.docx --cot-ten ten_file --ra ket-qua/thu

Tên cột CSV của người dùng không cần trùng tên trường:
  --anh-xa "Người nhận=kinh_gui"      cột nào thành trường nào (lặp lại được, hoặc ngăn bằng ;)
  --ghep "kinh_gui={Người nhận} - {Chức vụ?} {Tên công ty}"   ghép nhiều cột thành một trường ({Cột?} = không bắt buộc)
  --bo-cot "Ghi chú;Cột thừa"          cột cố ý không dùng
  --cot-ten "Tên công ty" --tien-to-ten "Thư mời - "           đặt tên file từ một cột gốc
Cột lạ (không phải trường, không ánh xạ/ghép/đặt tên, không --bo-cot): lệnh DỪNG, không tạo file nào.
Trường lấy từ đâu (cột nào, ghép gì, hay một giá trị chung của --chung) được in ra trước khi tạo file
và ghi ở truong-lay-tu-dau.csv cạnh bảng đối chiếu doi-chieu.csv.
Dòng thiếu trường bắt buộc: ghi lỗi dòng đó (nêu tên trường/cột) và làm tiếp dòng khác. Không tự điền chỗ thiếu.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import contextlib
import copy
import csv
import io
import json
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import _loai_mo_rong as LP  # noqa: E402
import tao_van_ban as T  # noqa: E402
from _chung import bo_dau, chuan_hoa_khoa, tim_cho_dien  # noqa: E402
from docx import Document  # noqa: E402

CAM_WIN = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
TRUONG_CO_BAN = ["co_quan_chu_quan", "co_quan", "so", "ky_hieu", "dia_danh", "ngay", "trich_yeu", "kinh_gui", "noi_dung",
               "noi_nhan", "quyen_han", "chuc_vu_ky", "nguoi_ky", "co_chu", "muc_luc", "danh_so_dau_muc"]
NHAN_DANG = {"don": ["nguoi_lam_don.ho_ten"], "giay-xac-nhan": ["ho_ten"], "bien-ban-ban-giao": ["ben_nhan.dai_dien"],
             "giay-de-nghi-thanh-toan": ["nguoi_de_nghi.ho_ten"], "bien-ban-hop": ["chu_de"], "quyet-dinh": ["trich_yeu"],
             "bao-cao-tuan": ["co_quan"], "bao-cao-thang": ["co_quan"], "ke-hoach": ["trich_yeu"]}


def ten_an_toan(s, giu_dau=False, toi_da=80):
    """Tên file từ một ô CSV: bỏ ký tự cấm của Windows, bỏ dấu (trừ khi giu_dau), thu gọn khoảng trắng."""
    s = unicodedata.normalize("NFC", str(s or "")).strip()
    s = re.sub(r"[\x00-\x1f]+", " ", s)
    s = re.sub(r"\s*[\\/:*?\"<>|]+\s*", " - ", s)
    if not giu_dau:
        s = bo_dau(s)
        s = re.sub(r"[^A-Za-z0-9._ -]+", "", s)
        s = re.sub(r"\s+", "-", s)
    else:
        s = re.sub(r"\s+", " ", s)
    s = re.sub(r"(?:-\s*){2,}", "-", s) if not giu_dau else re.sub(r"(?:\s-\s){2,}", " - ", s)
    s = s.strip(" .-_")[:toi_da].strip(" .-_")
    if s.upper().split(".")[0] in CAM_WIN:
        s = "_" + s
    return s


def chuan_cot(h):
    """Tên cột/trường để so khớp: không phân biệt hoa thường, dấu cách thừa, có dấu hay không dấu."""
    return ".".join(chuan_hoa_khoa(x) for x in str(h).strip().split("."))


def doc_csv(path):
    """Trả (cột gốc, cột đã chuẩn hóa, danh sách (số dòng trong Excel, {cột chuẩn hóa: ô}))."""
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        text = f.read()
    dong1 = text.splitlines()[0] if text.strip() else ""
    delim = max((",", ";", "\t"), key=lambda d: dong1.count(d))
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    if not rows:
        raise ValueError("CSV rỗng")
    goc = [h.strip() for h in rows[0]]
    cot = [chuan_cot(h) for h in goc]
    out = []
    for i, r in enumerate(rows[1:], start=2):
        if not any(x.strip() for x in r):
            continue
        r = list(r) + [""] * (len(cot) - len(r))
        out.append((i, {c: v.strip() for c, v in zip(cot, r) if c}))
    return goc, cot, out


def dat_long(spec, khoa, gia_tri):
    if "." not in khoa:
        spec[khoa] = gia_tri
        return
    a, b = khoa.split(".", 1)
    if not isinstance(spec.get(a), dict):
        spec[a] = {}
    dat_long(spec[a], b, gia_tri)


def lay_long(spec, khoa):
    cur = spec
    for k in khoa.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def kind_goc(loai, khoa):
    for k, kind, _ in LP._truong_day_du(loai):
        if k == khoa:
            return kind
    return None


def dung_spec_loai(loai, chung, row):
    spec = copy.deepcopy(chung)
    spec["mau"] = loai
    spec.pop("loai", None)
    for khoa, v in row.items():
        if loai in LP.LOAI and "." not in khoa and kind_goc(loai, khoa) in ("ds", "db"):
            v = [x.strip() for x in v.split("|") if x.strip()]
        elif loai not in LP.LOAI and khoa in ("noi_nhan", "kinh_gui", "noi_dung"):
            v = [x.strip() for x in v.split("|") if x.strip()]
        dat_long(spec, khoa, v)
    return spec


def dung_spec_mau(chung, row):
    spec = copy.deepcopy(chung)
    truong = dict(spec.get("truong") or {})
    for khoa, v in row.items():
        if khoa == "noi_dung":
            spec["noi_dung"] = [x.strip() for x in v.split("|") if x.strip()]
        else:
            truong[khoa] = v
    spec["truong"] = truong
    return spec


def thieu_o_mau(spec, khoa_mau):
    """Tên các {{trường}} của file mẫu mà dòng này chưa có giá trị."""
    out = []
    truong = {chuan_hoa_khoa(k): v for k, v in (spec.get("truong") or {}).items()}
    for k in sorted(khoa_mau):
        nk = chuan_hoa_khoa(k)
        if nk == "noi_dung":
            if not spec.get("noi_dung"):
                out.append("noi_dung")
        elif not str(truong.get(nk, "")).strip():
            out.append(nk)
    return out


def tao_mot(spec, loai, mau_file, khoa_mau):
    """Trả (doc, danh sách lỗi). Lỗi nêu rõ tên trường."""
    if mau_file:
        thieu = thieu_o_mau(spec, khoa_mau)
        if thieu:
            return None, ["Thiếu trường bắt buộc: " + ", ".join(thieu)]
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                doc, _ = T.sinh_tu_file_mau(spec, str(mau_file))
        except SystemExit:
            return None, [buf.getvalue().strip().replace("LỖI: ", "") or "Lỗi dựng từ file mẫu"]
        return doc, []
    if loai in LP.LOAI:
        try:
            return LP.sinh(spec, loai), []
        except LP.LoiDuLieu as e:
            return None, list(e.args[0])
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            return T.sinh_van_ban_dung_san(spec, loai), []
    except SystemExit:
        return None, [buf.getvalue().strip().replace("LỖI: ", "") or "Lỗi dựng văn bản"]


def kiem_file(file_docx, spec, toi_thieu_tu, thu_muc_tam):
    """Chạy kiem_tra.py. Trả (đạt?, tóm tắt)."""
    sp = Path(thu_muc_tam) / "spec.json"
    sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    lenh = [sys.executable, "-B", str(HERE / "kiem_tra.py"), str(file_docx), "--spec", str(sp),
            "--toi-thieu-tu", str(toi_thieu_tu)]
    try:
        r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except subprocess.TimeoutExpired:
        return False, "kiem_tra.py quá 120 giây"
    ra = r.stdout.strip().splitlines()
    cuoi = next((x for x in reversed(ra) if x.startswith("KET QUA:")), "KET QUA: KHONG DAT - không đọc được kết quả kiểm")
    return cuoi.startswith("KET QUA: DAT"), cuoi


# ---------------------------------------------------------------- ánh xạ, ghép cột
RE_CHO = re.compile(r"\{([^{}]+?)(\?)?\}")
SEP = r"(?:[,;:/]|(?<=\s)[-–](?=\s|$))"


def phan_tich_ghep(mau):
    """'{Người nhận} - {Chức vụ?} {Tên công ty}' -> [('chu', ' - '), ('cot', 'Chức vụ', False/True)...]"""
    kq = []
    vt = 0
    for m in RE_CHO.finditer(mau):
        if m.start() > vt:
            kq.append(("chu", mau[vt:m.start()]))
        kq.append(("cot", m.group(1).strip(), bool(m.group(2))))
        vt = m.end()
    if vt < len(mau):
        kq.append(("chu", mau[vt:]))
    return kq


def tidy(s):
    """Gọn chuỗi sau khi bỏ phần không bắt buộc: bỏ khoảng trắng thừa, dấu nối đôi, dấu nối thừa ở đầu/cuối."""
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(rf"({SEP})(?:\s*{SEP})+", r"\1", s)
    s = re.sub(rf"^\s*{SEP}\s*|\s*{SEP}\s*$", "", s)
    return re.sub(r"\s+", " ", s).strip()


def ghep_dong(thanh_phan, raw, ten_goc):
    """Trả (chuỗi ghép, [tên cột gốc còn thiếu]). Cột bắt buộc trống thì ghi vào danh sách thiếu."""
    thieu, out = [], []
    for tp in thanh_phan:
        if tp[0] == "chu":
            out.append(tp[1])
            continue
        v = raw.get(chuan_cot(tp[1]), "").strip()
        if v:
            out.append(v)
        elif not tp[2]:
            thieu.append(ten_goc.get(chuan_cot(tp[1]), tp[1]))
    return tidy("".join(out)), thieu


def doc_tham_so_ghep(ds):
    kq = {}
    for x in ds or []:
        if "=" not in x:
            print(f'LỖI: --ghep "{x}" phải có dạng truong={{Cột}} - {{Cột khác}}')
            sys.exit(2)
        t, m = x.split("=", 1)
        kq[chuan_cot(t)] = m
    return kq


def doc_tham_so_anh_xa(ds):
    kq = {}
    for blk in ds or []:
        for x in blk.split(";"):
            x = x.strip()
            if not x:
                continue
            if "=" not in x:
                print(f'LỖI: --anh-xa "{x}" phải có dạng "Tên cột=truong"')
                sys.exit(2)
            c, t = x.split("=", 1)
            kq[chuan_cot(c)] = chuan_cot(t)
    return kq


def nhan_dien(spec, loai, khoa_mau):
    """1-2 giá trị nhận diện chính của dòng (người nhận/kính gửi...) để soát nhanh có gửi nhầm không."""
    if khoa_mau:
        ds = [k for k in sorted(khoa_mau) if chuan_hoa_khoa(k) != "noi_dung"][:2]
        tr = {chuan_hoa_khoa(k): v for k, v in (spec.get("truong") or {}).items()}
        return " | ".join(str(tr.get(chuan_hoa_khoa(k), "")) for k in ds)
    for k in NHAN_DANG.get(loai, ["kinh_gui", "co_quan"]):
        v = lay_long(spec, k)
        if isinstance(v, list):
            v = "; ".join(str(x) for x in v)
        if v:
            return str(v)
    return ""


def rut(v, n=60):
    v = re.sub(r"\s+", " ", json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v).strip()
    return v if len(v) <= n else v[:n] + "..."


def main():
    ap = argparse.ArgumentParser(description="Điền hàng loạt từ CSV: mỗi dòng một file Word")
    ap.add_argument("csv", help="file CSV (UTF-8; dấu phẩy, chấm phẩy hoặc tab)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--loai", help="loại văn bản (xem tao_van_ban.py --cac-loai)")
    g.add_argument("--mau-file", help="file Word mẫu có {{ten_truong}}")
    ap.add_argument("--chung", help="JSON giá trị dùng chung cho mọi dòng (cột CSV ghi đè). Không đặt giá trị giữ chỗ vào đây")
    ap.add_argument("--anh-xa", action="append", metavar='"Tên cột=truong"',
                    help="ánh xạ cột CSV sang trường; lặp lại hoặc ngăn bằng dấu ;")
    ap.add_argument("--ghep", action="append", metavar='"truong={Cột} - {Cột khác?}"',
                    help="ghép nhiều cột thành một trường; {Cột?} là cột không bắt buộc")
    ap.add_argument("--bo-cot", metavar='"cột a;cột b"', help="cột CSV cố ý không dùng (ngăn bằng dấu ;)")
    ap.add_argument("--cot-ten", help="cột CSV dùng đặt tên file ra (tên cột gốc của bạn; không có thì đặt dong-<số dòng>)")
    ap.add_argument("--tien-to-ten", "--tien-to", dest="tien_to", default="", help='chữ đặt trước tên file, ví dụ "Thư mời - "')
    ap.add_argument("--giu-dau", action="store_true", help="giữ dấu tiếng Việt trong tên file (mặc định bỏ dấu)")
    ap.add_argument("--ghi-de", action="store_true", help="ghi đè file cùng tên đã có (mặc định thêm -2, -3)")
    ap.add_argument("--ra", default="ket-qua/hang-loat", help="thư mục chứa các file Word")
    ap.add_argument("--doi-chieu", help="file bảng đối chiếu .csv (mặc định <ra>/doi-chieu.csv)")
    ap.add_argument("--toi-thieu-tu", type=int, default=40, help="số từ tối thiểu khi kiểm (mặc định 40)")
    a = ap.parse_args()

    try:
        goc, cot, dong = doc_csv(a.csv)
    except Exception as e:  # noqa: BLE001
        print(f"LỖI: không đọc được {a.csv}: {e}")
        sys.exit(2)
    ten_goc = {c: h for c, h in zip(cot, goc)}
    trung = sorted({ten_goc[c] for c in cot if c and cot.count(c) > 1})
    if trung:
        print("LỖI: CSV có cột trùng tên (sau khi bỏ dấu và hoa thường): " + ", ".join(trung))
        sys.exit(2)
    chung = {}
    if a.chung:
        try:
            chung = json.loads(Path(a.chung).read_text(encoding="utf-8-sig"))
        except Exception as e:  # noqa: BLE001
            print(f"LỖI: không đọc được {a.chung}: {e}")
            sys.exit(2)

    # ---- tham số cột
    anh_xa = doc_tham_so_anh_xa(a.anh_xa)
    ghep_tho = doc_tham_so_ghep(a.ghep)
    ghep = {t: phan_tich_ghep(m) for t, m in ghep_tho.items()}
    bo_cot = {chuan_cot(x) for x in (a.bo_cot or "").split(";") if x.strip()}
    cot_ten = chuan_cot(a.cot_ten) if a.cot_ten else None
    for nhan, tap in (("--anh-xa", set(anh_xa)), ("--bo-cot", bo_cot), ("--cot-ten", {cot_ten} if cot_ten else set()),
                      ("--ghep", {chuan_cot(tp[1]) for t in ghep.values() for tp in t if tp[0] == "cot"})):
        sai = sorted(c for c in tap if c not in cot)
        if sai:
            print(f"LỖI: {nhan} nêu cột không có trong CSV: " + ", ".join(sai))
            print("Các cột của CSV: " + ", ".join(goc))
            sys.exit(2)
    for t in ghep:
        if t in anh_xa.values():
            print(f"LỖI: trường '{t}' vừa có trong --anh-xa vừa có trong --ghep. Chọn một cách.")
            sys.exit(2)

    # ---- tập trường hợp lệ
    khoa_mau = set()
    loai = a.loai
    if a.mau_file:
        mp = Path(a.mau_file)
        if not mp.exists():
            print(f"LỖI: không thấy file mẫu {a.mau_file}")
            sys.exit(2)
        khoa_mau = tim_cho_dien(Document(str(mp)))
        truong_hop_le = [chuan_hoa_khoa(k) for k in sorted(khoa_mau)]
        if "noi_dung" not in truong_hop_le:
            truong_hop_le.append("noi_dung")
        print(f"File mẫu có {len(khoa_mau)} chỗ điền: " + ", ".join(sorted(chuan_hoa_khoa(k) for k in khoa_mau)))
        bb = [chuan_hoa_khoa(k) for k in sorted(khoa_mau)]
    else:
        if loai not in LP.LOAI and loai not in T.LOAI_VAN_BAN:
            print(f"LỖI: loại '{loai}' không có. Loại có: {', '.join(list(T.LOAI_VAN_BAN) + list(LP.LOAI))}")
            sys.exit(2)
        if loai in LP.LOAI:
            truong_hop_le = [k for k, _, _ in LP._truong_day_du(loai)]
            bb = [k for k, _, b in LP._truong_day_du(loai) if b]
        else:
            truong_hop_le = list(TRUONG_CO_BAN)
            bb = []
    hop_le = set(truong_hop_le)
    for t in list(anh_xa.values()) + list(ghep):
        if t.split(".")[0] not in hop_le:
            print(f"LỖI: '{t}' không phải trường của " + (f"loại {loai}" if loai else "file mẫu") +
                  ". Các trường: " + ", ".join(truong_hop_le))
            sys.exit(2)

    # ---- cột lạ: dừng, không tạo file nào
    dung_roi = set(anh_xa) | bo_cot | ({cot_ten} if cot_ten else set()) | \
        {chuan_cot(tp[1]) for t in ghep.values() for tp in t if tp[0] == "cot"}
    la = [c for c in cot if c and c not in dung_roi and c.split(".")[0] not in hop_le]
    if la:
        print("DỪNG: CSV có cột lạ, máy không biết đưa vào trường nào: " + ", ".join(f"'{ten_goc[c]}'" for c in la))
        print("Chưa tạo file nào. Với mỗi cột lạ, chọn một cách:")
        print('  1) Đổi tên cột thành trường:        --anh-xa "' + ten_goc[la[0]] + '=ten_truong"')
        print('  2) Ghép nhiều cột thành một trường: --ghep "ten_truong={' + ten_goc[la[0]] + '} - {cột khác}"   ({Cột?} nếu không bắt buộc)')
        print('  3) Bỏ cột có chủ ý:                 --bo-cot "' + ";".join(ten_goc[c] for c in la) + '"')
        print("Các trường của " + (f"loại {loai}" if loai else "file mẫu") + ": " + ", ".join(truong_hop_le))
        print("KET QUA: KHONG DAT - có cột lạ, chưa tạo file")
        sys.exit(2)

    # ---- bảng "trường nào lấy từ đâu"
    nguon = []
    cot_truc_tiep = [c for c in cot if c and c not in anh_xa and c not in bo_cot and c != cot_ten
                     and c.split(".")[0] in hop_le and c not in ghep]
    giong_nhau = {c: len({r.get(c, "") for _, r in dong}) == 1 and len(dong) > 1 for c in cot if c}
    chung_truong = chung.get("truong", {}) if a.mau_file else {k: v for k, v in chung.items() if k not in ("mau", "loai")}
    chung_chuan = {chuan_cot(k) if a.mau_file else k: v for k, v in chung_truong.items()}
    da_co = set()
    for t in truong_hop_le:
        if t in ghep:
            nguon.append((t, "ghep", ghep_tho[t], "KHONG"))
        elif t in anh_xa.values():
            c = next(c for c, tt in anh_xa.items() if tt == t)
            nguon.append((t, "cot", f"cột '{ten_goc[c]}' (ánh xạ)", "CO" if giong_nhau.get(c) else "KHONG"))
        elif t in cot_truc_tiep or any(c.split(".")[0] == t for c in cot_truc_tiep):
            c = t if t in cot_truc_tiep else next(c for c in cot_truc_tiep if c.split(".")[0] == t)
            nguon.append((t, "cot", f"cột '{ten_goc[c]}'", "CO" if giong_nhau.get(c) else "KHONG"))
        elif t in chung_chuan:
            nguon.append((t, "chung", f"giá trị chung --chung: {rut(chung_chuan[t])}", "CO"))
        elif t in bb:
            nguon.append((t, "thieu", "BẮT BUỘC nhưng không có cột, ghép hay giá trị chung: mọi dòng sẽ lỗi", "KHONG"))
        else:
            continue
        da_co.add(t)
    print("Trường lấy từ đâu:")
    tu_csv = [x for x in nguon if x[1] in ("cot", "ghep")]
    chung_ds = [x for x in nguon if x[1] == "chung"]
    thieu_ds = [x for x in nguon if x[1] == "thieu"]
    for t, loai_n, ct, mot in tu_csv:
        print(f"  {t:<22} <- " + (f"ghép {ct}" if loai_n == "ghep" else ct) +
              ("   [cột này giống nhau ở mọi dòng]" if mot == "CO" else ""))
    if chung_ds:
        print("  Giá trị CHUNG của --chung, MỘT GIÁ TRỊ CHO MỌI DÒNG (không đổi theo từng dòng CSV):")
        for t, _, ct, _ in chung_ds:
            print(f"    {t:<20} = {ct.replace('giá trị chung --chung: ', '')}")
    chinh = set(NHAN_DANG.get(loai, ["kinh_gui"])) if loai and not khoa_mau else set()
    for t, _, _, _ in chung_ds:
        if (t in chinh or t == "kinh_gui") and len(dong) > 1:
            print(f"  [CẢNH BÁO] '{t}' (người nhận/trường nhận diện) dùng MỘT giá trị chung cho cả {len(dong)} dòng: "
                  "mọi file sẽ gửi cho cùng một người. Muốn mỗi dòng một người thì lấy từ cột CSV (--anh-xa hoặc --ghep).")
    for t, _, ct, _ in thieu_ds:
        print(f"  [THIẾU] {t:<18} {ct}")
    if a.cot_ten:
        print(f"  (tên file lấy từ cột '{ten_goc[cot_ten]}'" + (f", thêm tiền tố '{a.tien_to}'" if a.tien_to else "") + ")")
    if bo_cot:
        print("  (cột bỏ có chủ ý: " + ", ".join(ten_goc[c] for c in sorted(bo_cot)) + ")")

    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    doi_chieu = Path(a.doi_chieu) if a.doi_chieu else ra / "doi-chieu.csv"
    doi_chieu.parent.mkdir(parents=True, exist_ok=True)
    nguon_csv = doi_chieu.parent / "truong-lay-tu-dau.csv"
    with open(nguon_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["truong", "nguon", "chi_tiet", "mot_gia_tri_cho_moi_dong"])
        w.writerows(nguon)

    da_dung = set()
    ket = []
    with tempfile.TemporaryDirectory() as tam:
        for so_dong, raw in dong:
            nhan = raw.get(cot_ten, "") if cot_ten else ""
            row = {c: v for c, v in raw.items() if c in cot_truc_tiep}
            for c, t in anh_xa.items():
                row[t] = raw.get(c, "")
            loi_ghep = []
            thieu_ghep = []
            for t, tp in ghep.items():
                gt, thieu = ghep_dong(tp, raw, ten_goc)
                thieu_ghep += thieu
                if thieu:
                    loi_ghep.append(f"Thiếu giá trị cột '{', '.join(thieu)}' để ghép trường {t}")
                row[t] = gt
            spec = dung_spec_mau(chung, row) if a.mau_file else dung_spec_loai(loai, chung, row)
            nd = nhan_dien(spec, loai, khoa_mau)
            if loi_ghep:
                nd = "(thiếu " + ", ".join(sorted(set(thieu_ghep))) + ")"  # không ghi chuỗi ghép cụt
                ket.append((so_dong, nhan, nd, "", "LOI", "-", " | ".join(loi_ghep)))
                print(f"[LỖI] dòng {so_dong} ({nhan or '-'}): " + " | ".join(loi_ghep))
                continue
            doc, loi = tao_mot(spec, loai, a.mau_file, khoa_mau)
            if loi:
                ket.append((so_dong, nhan, nd or "(chưa có giá trị)", "", "LOI", "-", " | ".join(loi)))
                print(f"[LỖI] dòng {so_dong} ({nhan or '-'}): " + " | ".join(loi))
                continue
            gnc = ten_an_toan(a.tien_to + nhan, a.giu_dau) if nhan else ""
            if not gnc:
                gnc = f"{ten_an_toan(a.tien_to, a.giu_dau)}dong-{so_dong}"
            ten, n = gnc, 1
            while ten.lower() in da_dung or ((ra / (ten + ".docx")).exists() and not a.ghi_de):
                n += 1
                ten = f"{gnc}-{n}"
            da_dung.add(ten.lower())
            file_ra = ra / (ten + ".docx")
            doc.core_properties.last_modified_by = ""
            doc.save(str(file_ra))
            dat, cuoi = kiem_file(file_ra, spec, a.toi_thieu_tu, tam)
            if dat:
                ket.append((so_dong, nhan, nd, file_ra.name, "DAT", "DAT", ""))
                print(f"[ĐẠT] dòng {so_dong}: {file_ra.name}  (nhận diện: {nd})")
            else:
                ket.append((so_dong, nhan, nd, file_ra.name, "LOI", "KHONG DAT", cuoi))
                print(f"[LỖI] dòng {so_dong}: {file_ra.name} không qua kiem_tra.py: {cuoi}")
    with open(doi_chieu, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dong_csv", "gia_tri_cot_ten", "nhan_dien", "file_ra", "trang_thai", "kiem_tra", "ly_do"])
        w.writerows(ket)
    n_dat = sum(1 for k in ket if k[4] == "DAT")
    n_loi = len(ket) - n_dat
    print(f"Tổng: {len(ket)} dòng, {n_dat} đạt, {n_loi} lỗi. Bảng đối chiếu: {doi_chieu}; trường lấy từ đâu: {nguon_csv}")
    if n_loi:
        print(f"KET QUA: KHONG DAT - {n_loi}/{len(ket)} dòng lỗi (các dòng còn lại đã làm xong)")
        sys.exit(1)
    print("KET QUA: DAT")


if __name__ == "__main__":
    main()
