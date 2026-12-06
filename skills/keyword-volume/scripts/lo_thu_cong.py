#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đường KHÔNG cần Google Ads API và không tự đăng nhập hộ ai (dùng được trên Mac và Windows).

Người dùng tự thao tác trong Keyword Planner của chính họ và tải tệp CSV theo từng lô. Skill chỉ làm hai việc:
  chia   : chia danh sách từ khoá thành các tệp lô đúng giới hạn, ghi hướng dẫn bấm từng bước;
  nhan   : nhận lại mọi tệp CSV đã tải (xuất bằng giao diện tiếng Anh hoặc tiếng Việt, mã hoá UTF-16 hay UTF-8),
           nhận ra tệp nào của lô nào bằng NỘI DUNG (không cần đổi tên tệp), báo lô nào còn thiếu, rồi gộp biến thể trên toàn bộ.

    python lo_thu_cong.py chia tu-khoa.txt --ra-thu-muc luot-tim-thu-cong [--lo 1000]
    python lo_thu_cong.py nhan --ra-thu-muc luot-tim-thu-cong [--tep-vao <thư mục hoặc tệp>] [--cho-phep-thieu]
    python lo_thu_cong.py trang-thai --ra-thu-muc luot-tim-thu-cong

KHÔNG lái trình duyệt, không đăng nhập Google. Mã thoát: 0 xong; 1 có tệp không nhận ra hoặc lỗi dữ liệu; 2 còn lô chưa nhận."""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import csv
import io
import re
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_rong_chung as PC  # noqa: E402

LO_MAC_DINH = 1000
LO_TOI_DA = 10000
NGUONG_NHAN = 0.3          # lô coi là đã nhận khi các tệp trả về phủ ít nhất ngần này số từ của lô (so khớp nguyên chữ)
DUOI_DOC = {".csv", ".tsv", ".txt"}
BAT_DAU_KHONG_DOC = {".xlsx", ".xls", ".ods", ".zip"}


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- đọc tệp Keyword Planner
class TepLa(Exception):
    pass


def giai_ma(raw):
    """Trả (văn bản, tên mã hoá). Keyword Planner xuất UTF-16 có BOM, phân cách TAB; tệp lưu lại qua Excel/Notepad có thể là UTF-8."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16"), "UTF-16"
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8"), "UTF-8 có BOM"
    if b"\x00" in raw[:400]:
        try:
            return raw.decode("utf-16-le" if raw[1:2] == b"\x00" else "utf-16-be"), "UTF-16 không BOM"
        except UnicodeError:
            raise TepLa("chứa byte NUL nhưng không phải UTF-16")
    try:
        return raw.decode("utf-8"), "UTF-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace"), "Windows-1252 (mã hoá lạ, dấu tiếng Việt có thể hỏng)"


def nz(c):
    return PC.bo_dau(c).replace("_", " ").strip()


def la_cot_tu(c):
    n = nz(c)
    return n in ("keyword", "tu khoa", "keywords", "tu khoa chinh") or n.startswith("keyword (") or n.startswith("tu khoa (")


def la_cot_luot(c):
    n = nz(c)
    return (("avg" in n and "monthly" in n) or "luot tim kiem trung binh" in n
            or n in ("luot tim", "luot tim thang", "avg thang", "search volume", "avg monthly searches", "avg searches"))


def la_cot_canh_tranh(c):
    return nz(c) in ("competition", "muc do canh tranh", "canh tranh")


def tach_dong(d, dau):
    return [c.strip().strip('"').strip() for c in next(csv.reader([d], delimiter=dau))]


def chon_dau(d):
    dem = {"\t": d.count("\t"), ",": d.count(","), ";": d.count(";")}
    return max(dem, key=lambda k: (dem[k], k == "\t"))


def doc_tep_kp(duong, cot_tu=None, cot_luot=None):
    """Trả (hàng, meta). hàng = list (từ khoá, lượt tìm hoặc None, là_khoảng, cạnh tranh, giá trị lượt gốc).
    Ném TepLa kèm lý do và các cột đã thấy khi không nhận ra cột từ khoá và cột lượt tìm."""
    raw = Path(duong).read_bytes()
    if not raw.strip():
        raise TepLa("tệp trống")
    van_ban, ma = giai_ma(raw)
    dong = van_ban.splitlines()
    thay = []
    for i, d in enumerate(dong[:80]):
        if not d.strip():
            continue
        dau = chon_dau(d)
        try:
            cells = tach_dong(d, dau)
        except (csv.Error, StopIteration):
            continue
        if len(cells) >= 2:
            thay.append(cells[:8])
        ct = cl = None
        for j, c in enumerate(cells):
            if cot_tu:
                if nz(c) == nz(cot_tu) and ct is None:
                    ct = j
            elif la_cot_tu(c) and ct is None:
                ct = j
            if cot_luot:
                if nz(c) == nz(cot_luot) and cl is None:
                    cl = j
            elif la_cot_luot(c) and cl is None:
                cl = j
        if ct is not None and cl is not None and ct != cl:
            cc = next((j for j, c in enumerate(cells) if la_cot_canh_tranh(c)), None)
            r = csv.reader(io.StringIO("\n".join(dong[i + 1:])), delimiter=dau)
            hang = []
            for row in r:
                if len(row) <= max(ct, cl):
                    continue
                tu = PC.chuan_tu(row[ct])
                if not tu:
                    continue
                goc = row[cl].strip()
                luot, khoang = PC.GOP.so_luot(goc)
                hang.append((tu, luot, khoang, row[cc].strip() if cc is not None and len(row) > cc else "", goc))
            lang = "tiếng Việt" if nz(cells[ct]) == "tu khoa" or "luot tim kiem" in nz(cells[cl]) else "tiếng Anh"
            return hang, {"ma_hoa": ma, "dau": {"\t": "TAB", ",": "phẩy", ";": "chấm phẩy"}[dau], "giao_dien": lang,
                          "cot_tu": cells[ct], "cot_luot": cells[cl], "dong_tieu_de": i + 1}
    mo_ta = "; ".join(" | ".join(c) for c in thay[:4]) or "(không có dòng nào có từ hai cột)"
    raise TepLa("không thấy dòng tiêu đề có cột từ khoá và cột lượt tìm trung bình. Các dòng đầu tệp có cột: " + mo_ta
                + ". Nếu đây đúng là tệp lượt tìm, chỉ tên cột bằng --cot-tu và --cot-luot.")


# ---------------------------------------------------------------- sổ
def duong_so(tm):
    return Path(tm) / "tien-do-thu-cong.json"


def lo_tu_dir(tm, so):
    ds = PC.doc_danh_sach_tu(Path(tm) / "tu-khoa.txt")
    return PC.cat_lo(ds, so["lo_kich_thuoc"]), ds


def cmd_chia(a):
    tm = Path(a.ra_thu_muc).expanduser().resolve()
    lo_kt = a.lo or LO_MAC_DINH
    if not (1 <= lo_kt <= LO_TOI_DA):
        sys.exit(f"--lo phải từ 1 đến {LO_TOI_DA}.")
    ds = PC.doc_danh_sach_tu(a.vao, a.cot)
    dau_vet = PC.dau_vet_danh_sach(ds, lo_kt)
    tm.mkdir(parents=True, exist_ok=True)
    try:
        with PC.KhoaTep(duong_so(tm), cho=30):
            cu = PC.doc_json(duong_so(tm))
            if cu and cu.get("dau_vet") != dau_vet:
                if not a.bat_dau_lai:
                    sys.exit("Thư mục này đã có sổ lô của MỘT DANH SÁCH KHÁC (hoặc cỡ lô khác). Dùng thư mục --ra-thu-muc khác, "
                             "hoặc thêm --bat-dau-lai (bỏ sổ và tệp lô cũ ở thư mục này).")
                for p in (tm / "lo").glob("lo-*"):
                    p.unlink()
                cu = None
            lo = PC.cat_lo(ds, lo_kt)
            (tm / "lo").mkdir(exist_ok=True)
            (tm / "nhan").mkdir(exist_ok=True)
            for i, x in enumerate(lo, 1):
                PC.ghi_nguyen_tu(tm / "lo" / f"lo-{i:03d}.txt", "\n".join(x) + "\n")
                PC.ghi_nguyen_tu(tm / "lo" / f"lo-{i:03d}.csv", "Keyword\n" + "\n".join('"%s"' % t.replace('"', '""') for t in x) + "\n")
            PC.ghi_nguyen_tu(tm / "tu-khoa.txt", "\n".join(ds) + "\n")
            so = cu or {"phien_ban": 1, "dau_vet": dau_vet, "so_tu": len(ds), "lo_kich_thuoc": lo_kt, "tao_luc": now(),
                        "lo": {str(i): {"so_tu": len(x), "trang_thai": "cho-tai", "phu": 0.0, "tep": [], "cap_nhat": ""}
                               for i, x in enumerate(lo, 1)}}
            PC.ghi_json(duong_so(tm), so)
    except PC.KhoaBan:
        print("Đang có lệnh khác ghi sổ ở thư mục này, chờ rồi chạy lại.")
        return 3
    viet_huong_dan(tm, lo)
    print(f"{PC.so(len(ds))} từ khoá (sau khi bỏ dòng trống và dòng trùng) chia thành {len(lo)} lô, mỗi lô tối đa {PC.so(lo_kt)} từ.")
    print(f"Tệp lô: {tm / 'lo'} (mỗi lô có .txt để dán và .csv để tải lên). Thư mục bỏ tệp tải về: {tm / 'nhan'}")
    print(f"Hướng dẫn bấm từng bước: {tm / 'HUONG-DAN-TUNG-LO.md'}")
    print("Bước tiếp: ĐƯA người dùng đọc HUONG-DAN-TUNG-LO.md và tự làm từng lô trong Keyword Planner của họ (máy không đăng nhập hộ). "
          "Khi họ nói đã bỏ tệp tải về vào thư mục nhan, chạy:")
    print("  " + PC.ghep_lenh(__file__, ["nhan", "--ra-thu-muc", str(tm)]))
    return 0


def viet_huong_dan(tm, lo):
    d = ["# Làm từng lô trong Keyword Planner", "",
         f"Có {len(lo)} lô. Làm lần lượt, xong lô này mới sang lô kia. Mỗi lô tối đa {len(lo[0])} từ khoá.", "",
         "Bạn tự đăng nhập tài khoản Google Ads của bạn. Skill không đăng nhập hộ, không mở trình duyệt thay bạn.", "",
         "## Mỗi lô làm như sau", "",
         "1) Mở Google Ads, vào Công cụ, chọn Trình lập kế hoạch từ khoá (Keyword Planner).",
         "2) Chọn \"Nhận số liệu về lượt tìm kiếm và dự báo\" (Get search volume and forecasts).",
         "3) Mở tệp lô trong thư mục `lo` (ví dụ `lo-001.txt`), chép toàn bộ nội dung, dán vào ô nhập từ khoá. "
         "Hoặc dùng chức năng tải tệp lên với `lo-001.csv`.",
         "4) Đặt vị trí là Việt Nam, ngôn ngữ là tiếng Việt, bấm bắt đầu (Get started).",
         "5) Khi bảng kết quả hiện, bấm nút tải xuống (Download), chọn định dạng CSV.",
         "6) Chép tệp vừa tải vào thư mục `nhan` của lần làm này. Không cần đổi tên: skill nhận ra tệp của lô nào bằng nội dung.",
         "7) Sang lô tiếp theo.", "",
         "Tên nút và thứ tự màn hình có thể khác theo phiên bản giao diện của Google. Nếu khác, tìm nút Tải xuống và chọn CSV; "
         "tệp tiếng Anh hay tiếng Việt, UTF-16 hay UTF-8 đều nhận được. Tệp Excel (.xlsx) chưa đọc được: tải lại dạng CSV.", "",
         "Tài khoản Google Ads không có chi tiêu thường chỉ cho khoảng làm tròn (ví dụ 1K - 10K). Các dòng đó không cộng được vào tổng; "
         "skill sẽ báo rõ có bao nhiêu dòng.", "",
         "## Danh sách lô", "", "| Lô | Số từ | Tệp dán | Tệp tải lên |", "|---|---|---|---|"]
    for i, x in enumerate(lo, 1):
        d.append(f"| {i} | {len(x)} | lo/lo-{i:03d}.txt | lo/lo-{i:03d}.csv |")
    PC.ghi_nguyen_tu(Path(tm) / "HUONG-DAN-TUNG-LO.md", "\n".join(d) + "\n")


# ---------------------------------------------------------------- nhận lại
def thu_tep(nguon):
    ds = []
    for n in nguon:
        p = Path(n).expanduser()
        if p.is_dir():
            ds += sorted(x for x in p.iterdir() if x.is_file() and not x.name.startswith(("._", "~$", ".")))
        elif p.is_file():
            ds.append(p)
        else:
            sys.exit(f"Không thấy: {p}")
    return ds


def cmd_nhan(a):
    t0 = time.time()
    tm = Path(a.ra_thu_muc).expanduser().resolve()
    so0 = PC.doc_json(duong_so(tm))
    if not so0:
        sys.exit(f"Chưa có sổ lô ở {tm}. Chạy `chia` trước:\n  " + PC.ghep_lenh(__file__, ["chia", "<tệp từ khoá>", "--ra-thu-muc", str(tm)]))
    lo, ds = lo_tu_dir(tm, so0)
    if PC.dau_vet_danh_sach(ds, so0["lo_kich_thuoc"]) != so0["dau_vet"]:
        sys.exit("tu-khoa.txt trong thư mục này không còn khớp sổ lô (có ai sửa tay?). Chạy lại `chia` với --bat-dau-lai.")
    nguon = a.tep_vao or [str(tm / "nhan")]
    tep = thu_tep(nguon)
    khoa_lo = [{PC.bo_dau(t) for t in x} for x in lo]                   # để nhận ra dòng có thuộc danh sách (kể cả cách gõ khác)
    khoa_tat_ca = {k: i for i, s in enumerate(khoa_lo) for k in s}
    chinh_lo = [{PC.khoa_chuan(t) for t in x} for x in lo]              # để nhận ra tệp của lô nào: so khớp NGUYÊN chữ, các lô không trùng nhau
    in_ds = {PC.khoa_chuan(t): t for t in ds}
    doc_duoc, loi_tep, bo_qua, bo_theo_ten = [], [], [], []
    ten_bo = {PC.chuan_tu(x).lower() for x in (a.bo_qua or [])}
    for p in tep:
        if p.name.lower() in ten_bo:
            bo_theo_ten.append(p.name)
            continue
        if p.suffix.lower() in BAT_DAU_KHONG_DOC:
            loi_tep.append((p.name, "định dạng " + p.suffix + " chưa đọc được: tải lại bằng CSV"))
            continue
        if p.suffix.lower() not in DUOI_DOC:
            bo_qua.append(p.name)
            continue
        try:
            hang, meta = doc_tep_kp(p, a.cot_tu, a.cot_luot)
            doc_duoc.append((p, hang, meta))
        except (TepLa, UnicodeError, OSError) as e:
            loi_tep.append((p.name, str(e)))
    # gộp từng dòng; cùng từ khoá mà số khác nhau thì lấy tệp mới hơn và ghi cảnh báo
    dong_theo_tu, xung_dot, trung_tep = {}, [], 0
    mtime = {p.name: p.stat().st_mtime for p, _, _ in doc_duoc}
    khoa_tep = {}
    for p, hang, meta in sorted(doc_duoc, key=lambda x: (x[0].stat().st_mtime, x[0].name)):
        khoa_tep[p.name] = {PC.khoa_chuan(h[0]) for h in hang}
        for tu, luot, khoang, canh, goc in hang:
            k = PC.khoa_chuan(tu)
            cu = dong_theo_tu.get(k)
            if cu is not None:
                trung_tep += 1
                if (cu["luot"], cu["khoang"]) != (luot, khoang):
                    xung_dot.append((tu, cu["tep"], cu["goc"], p.name, goc))
            dong_theo_tu[k] = {"tu": tu, "luot": luot, "khoang": khoang, "canh": canh, "goc": goc, "tep": p.name}
    # phủ từng lô
    co_chinh = set(dong_theo_tu)
    so_phu, tep_cua_lo = [], []
    for i, s in enumerate(chinh_lo):
        phu = len(s & co_chinh) / len(s) if s else 1.0
        so_phu.append(phu)
        tep_cua_lo.append(sorted(n for n, ks in khoa_tep.items() if ks & s))
    da_nhan = [i for i, p in enumerate(so_phu) if p >= NGUONG_NHAN]
    chua = [i + 1 for i in range(len(lo)) if i not in da_nhan]
    ngoai = [v for v in dong_theo_tu.values() if PC.bo_dau(v["tu"]) not in khoa_tat_ca]
    trong_ds = [v for v in dong_theo_tu.values() if PC.bo_dau(v["tu"]) in khoa_tat_ca]
    # ghi sổ
    def cap_nhat(so):
        for i in range(len(lo)):
            v = so["lo"][str(i + 1)]
            v.update({"trang_thai": "da-nhan" if i in da_nhan else "cho-tai", "phu": round(so_phu[i], 4), "tep": tep_cua_lo[i], "cap_nhat": now()})
    try:
        PC.sua_so_tien_do(duong_so(tm), cap_nhat)
    except PC.KhoaBan:
        print("Đang có lệnh khác ghi sổ ở thư mục này, chờ rồi chạy lại.")
        return 3
    print(f"Đã quét {len(tep)} tệp trong {', '.join(map(str, nguon))}: đọc được {len(doc_duoc)}, không nhận ra {len(loi_tep)}, bỏ qua {len(bo_qua)} (không phải CSV/TSV/TXT).")
    for p, hang, meta in doc_duoc:
        lo_cua = [str(i + 1) for i, s in enumerate(chinh_lo) if khoa_tep[p.name] & s]
        print(f"  {p.name}: {len(hang)} dòng, {meta['ma_hoa']}, phân cách {meta['dau']}, giao diện {meta['giao_dien']}, "
              f"cột từ khoá '{meta['cot_tu']}', cột lượt tìm '{meta['cot_luot']}'; thuộc lô {', '.join(lo_cua) or '(không khớp lô nào)'}")
    for ten, ly_do in loi_tep:
        print(f"  KHÔNG NHẬN RA {ten}: {ly_do}")
    for ten in bo_qua:
        print(f"  bỏ qua {ten}")
    for ten in bo_theo_ten:
        print(f"  BỎ QUA THEO YÊU CẦU (--bo-qua) {ten}: không đọc, không xoá, không dời")
    khong_thay = sorted(ten_bo - {x.lower() for x in bo_theo_ten})
    for ten in khong_thay:
        print(f"  CẢNH BÁO: --bo-qua '{ten}' không khớp tệp nào trong nơi quét (kiểm tra tên tệp, gõ đúng cả đuôi).")
    for i in range(len(lo)):
        print(f"  lô {i + 1}/{len(lo)}: " + (f"đã nhận, phủ {PC.phan_tram(so_phu[i], 1)} số từ" if i in da_nhan else "CHƯA nhận")
              + (f" (tệp: {', '.join(tep_cua_lo[i])})" if tep_cua_lo[i] else ""))
        if i in da_nhan and so_phu[i] < 0.8:
            print(f"    lưu ý: lô {i + 1} chỉ phủ {PC.phan_tram(so_phu[i], 1)} số từ. Từ không có số liệu thường không được trả về; "
                  "nếu bạn thấy ít quá thì kiểm tra tệp đã tải đủ chưa.")
    cap_trung = tim_cap_trung(khoa_tep, chinh_lo)
    if trung_tep:
        print(f"Có {PC.so(trung_tep)} dòng trùng giữa các tệp (cùng một từ ở hai tệp, ví dụ tải hai lần): chỉ tính một lần.")
        for c in cap_trung:
            print("  " + mo_ta_trung(c))
    for tu, t1, g1, t2, g2 in xung_dot[:10]:
        print(f"  CẢNH BÁO xung đột: '{tu}' là {g1} ở {t1} nhưng {g2} ở {t2}; lấy số của tệp mới hơn ({t2}).")
    if ngoai:
        print(f"Có {PC.so(len(ngoai))} dòng trong tệp tải về KHÔNG thuộc danh sách từ khoá của bạn (ví dụ ý tưởng Google gợi thêm): "
              "không đưa vào tổng, ghi ở ngoai-danh-sach.csv.")
        PC.ghi_csv_utf8(tm / "ngoai-danh-sach.csv", ["tu_khoa", "luot_tim_thang", "tep"],
                        [{"tu_khoa": v["tu"], "luot_tim_thang": v["goc"], "tep": v["tep"]} for v in ngoai])
    # chặn: tệp lạ hoặc thiếu lô. Mọi vấn đề được gom vào MỘT bản tổng hợp để trợ lý hỏi người dùng đúng một lần.
    chan_thieu = bool(chua) and not a.cho_phep_thieu
    if loi_tep or chan_thieu:
        return chan(a, tm, nguon, lo, loi_tep, chua, tep_cua_lo, trung_tep, xung_dot, ngoai, chan_thieu, cap_trung)
    return gop(a, tm, so0, lo, ds, trong_ds, in_ds, chua, so_phu, t0)


def lenh_nhan(tm, a, nguon, them):
    args = ["nhan", "--ra-thu-muc", str(tm)]
    if a.tep_vao:
        args += ["--tep-vao"] + [PC.duong_tuyet(x) for x in nguon]
    for x in a.bo_qua or []:
        args += ["--bo-qua", x]
    if a.y_dinh:
        args += ["--y-dinh", PC.duong_tuyet(a.y_dinh)]
    if a.cot_tu and a.cot_luot:
        args += ["--cot-tu", a.cot_tu, "--cot-luot", a.cot_luot]
    if a.cho_phep_thieu and "--cho-phep-thieu" not in them:
        them = list(them) + ["--cho-phep-thieu"]
    return PC.ghep_lenh(__file__, args + them)


def tim_cap_trung(khoa_tep, chinh_lo):
    """Cặp tệp trùng nhau: cùng phủ một lô và chung từ ít nhất một nửa số từ của tệp nhỏ hơn. Trả list (số lô, tệp A, tệp B, số từ chung, cùng nội dung?)."""
    ten = sorted(khoa_tep)
    ra = []
    for i, x in enumerate(ten):
        for y in ten[i + 1:]:
            chung = khoa_tep[x] & khoa_tep[y]
            nho = min(len(khoa_tep[x]), len(khoa_tep[y]))
            if chung and nho and len(chung) * 2 >= nho:
                lo_chung = [k + 1 for k, s in enumerate(chinh_lo) if chung & s]
                ra.append((lo_chung, x, y, len(chung), khoa_tep[x] == khoa_tep[y]))
    return ra


def mo_ta_trung(c):
    lo, x, y, n, giong = c
    return (f"lô {', '.join(map(str, lo))} có 2 tệp {'cùng nội dung' if giong else 'trùng nhau phần lớn'}: '{x}' và '{y}' "
            f"({PC.so(n)} từ chung); máy chỉ tính một lần; bạn có thể xoá một tệp, máy không tự xoá")


def chan(a, tm, nguon, lo, loi_tep, chua, tep_cua_lo, trung_tep, xung_dot, ngoai, chan_thieu, cap_trung=()):
    ten_lo = lambda k: str(tm / "lo" / f"lo-{k:03d}.txt")  # noqa: E731
    muc = []
    if loi_tep:
        print("CHƯA GỘP: có tệp không nhận ra (xem trên). Máy không đoán cột.")
        muc.append(f"{len(loi_tep)} tệp không nhận ra: " + "; ".join(f"'{t}'" for t, _ in loi_tep))
    if chan_thieu:
        print(f"CHƯA GỘP: còn {len(chua)} lô chưa nhận ({', '.join(map(str, chua))}). Gộp thiếu lô thì số sai.")
        muc.append("lô còn thiếu: " + "; ".join(f"lô {k} ({PC.so(len(lo[k - 1]))} từ, tệp lô {ten_lo(k)})" for k in chua))
    if trung_tep:
        muc.append(f"{PC.so(trung_tep)} dòng trùng giữa các tệp, không cần làm gì: "
                   + ("; ".join(mo_ta_trung(c) for c in cap_trung) or "(tệp trùng từng phần, máy chỉ tính một lần)"))
    if xung_dot:
        muc.append(f"{len(xung_dot)} từ có số khác nhau giữa hai tệp (đã lấy tệp mới hơn)")
    if ngoai:
        muc.append(f"{PC.so(len(ngoai))} dòng ngoài danh sách (ghi ở ngoai-danh-sach.csv, không vào tổng)")
    print()
    print("======== TỔNG HỢP VẤN ĐỀ (hỏi người dùng MỘT lần, gộp mọi câu hỏi) ========")
    for k, m in enumerate(muc, 1):
        print(f"{k}) {m}")
    cau = []
    if loi_tep:
        cau.append("Các tệp không nhận ra có phải tệp lượt tìm của Keyword Planner không? (xem cột đã thấy ở dòng KHÔNG NHẬN RA phía trên)")
    if chan_thieu:
        cau.append(f"Lô {', '.join(map(str, chua))}: bạn sẽ tải nốt (làm theo HUONG-DAN-TUNG-LO.md) hay không cần các lô đó?")
    print("Câu hỏi gộp cho người dùng: " + " | ".join(f"({k}) {c}" for k, c in enumerate(cau, 1)))
    print("Lệnh tương ứng với câu trả lời (CHỈ chạy sau khi người dùng đã trả lời):")
    bo = [x for x in (t for t, _ in loi_tep)]
    cac = []
    if loi_tep:
        co_bo = [y for t in bo for y in ("--bo-qua", t)]
        if chan_thieu:
            cac.append(("Người dùng xác nhận các tệp lạ KHÔNG phải tệp lượt tìm VÀ sẽ tải nốt lô thiếu (chạy sau khi họ đã bỏ tệp lô vào nhan)",
                        lenh_nhan(tm, a, nguon, co_bo)))
            cac.append(("Người dùng xác nhận các tệp lạ KHÔNG phải tệp lượt tìm VÀ không cần lô thiếu (kết quả ghi rõ là thiếu lô)",
                        lenh_nhan(tm, a, nguon, co_bo + ["--cho-phep-thieu"])))
        else:
            cac.append(("Người dùng xác nhận các tệp lạ KHÔNG phải tệp lượt tìm", lenh_nhan(tm, a, nguon, co_bo)))
        cac.append(("Các tệp lạ ĐÚNG là tệp lượt tìm nhưng đặt tên cột khác (thay hai tên cột bằng nguyên văn trong tệp)",
                    lenh_nhan(tm, a, nguon, ["--cot-tu", "<tên cột từ khoá>", "--cot-luot", "<tên cột lượt tìm>"])))
    else:
        cac.append(("Người dùng đã tải nốt lô thiếu vào thư mục nhan", lenh_nhan(tm, a, nguon, [])))
        cac.append(("Người dùng nói rõ KHÔNG cần các lô thiếu (kết quả ghi rõ là thiếu lô, kế hoạch bài sẽ nhắc lại)", lenh_nhan(tm, a, nguon, ["--cho-phep-thieu"])))
    for tieu, lenh in cac:
        print(f"- {tieu}:")
        print("  " + lenh)
    print("======== HẾT TỔNG HỢP ========")
    print("Bước tiếp: HỎI người dùng MỘT lần, gộp các câu ở bản tổng hợp, rồi chạy đúng lệnh ứng với câu trả lời. "
          "Chỉ chạy sau khi người dùng xác nhận (ví dụ: tệp này không phải tệp lượt tìm). KHÔNG tự xoá, dời, sửa tệp hay bỏ lô của họ.")
    return 1 if loi_tep else 2


def gop(a, tm, so0, lo, ds, trong_ds, in_ds, chua, so_phu, t0):
    # khi cho phép thiếu thì chỉ tính từ khoá của các lô đã nhận
    ds_dung = [t for i, x in enumerate(lo, 1) if i not in chua for t in x]
    hang = []
    for v in trong_ds:
        luot = v["luot"]
        hang.append({"tu_khoa": v["tu"], "luot": (v["goc"] if v["khoang"] else luot), "canh_tranh": v["canh"], "ghi_chu": "tep=" + v["tep"]})
    thay = {PC.bo_dau(h["tu_khoa"]) for h in hang}
    thay_chuan = {PC.khoa_chuan(h["tu_khoa"]) for h in hang}
    khong_so = [t for t in ds_dung if PC.bo_dau(t) not in thay]
    da_gop = [t for t in ds_dung if PC.bo_dau(t) in thay and PC.khoa_chuan(t) not in thay_chuan]
    for t in khong_so:
        hang.append({"tu_khoa": t, "luot": 0, "canh_tranh": "", "ghi_chu": "khong-co-so-lieu"})
    y = a.y_dinh
    nhom, chi_tiet, tk, ten_y = PC.gop_va_ghi(hang, tm, y)
    theo = PC.theo_y_dinh(nhom)
    chenh = tk["tong_cong_het"] - tk["tong_khu_trung"]
    thieu_tu = sum(len(lo[k - 1]) for k in chua)
    tep_thieu = [f"lo/lo-{k:03d}.txt" for k in sorted(chua)]
    so_dau = sum(1 for n in nhom if n.get("nhieu_dang_co_dau") == 1)
    tt = {"so_nhom_nhieu_dang_co_dau": so_dau, "so_tu_vao": len(ds_dung), "so_tu_danh_sach": len(ds), "so_tu_thieu": thieu_tu, "tep_lo_thieu": tep_thieu,
          "so_lo": len(lo), "lo_thieu": sorted(chua), "so_dong_luot_tim": len(hang), "so_nhom": tk["so_nhom"],
          "tong_cong_het": tk["tong_cong_het"], "tong_khu_trung": tk["tong_khu_trung"], "chenh": chenh,
          "so_tu_khong_co_so_lieu": len(khong_so), "so_tu_google_gop": len(da_gop), "so_dong_chi_co_khoang": tk["so_khoang"],
          "theo_y_dinh": theo, "thoi_gian_giay": round(time.time() - t0, 2), "bo_nho_dinh_mb": PC.bo_nho_dinh_mb(), "ghi_luc": now()}
    PC.ghi_json(tm / "tom-tat.json", tt)
    dong = [(f"Danh sách: {PC.so(len(ds))} từ; đã có lượt tìm: {PC.so(len(ds_dung))} từ ({len(lo) - len(chua)}/{len(lo)} lô); "
             f"CÒN THIẾU: {PC.so(thieu_tu)} từ ở lô {', '.join(map(str, sorted(chua)))} ({', '.join(tep_thieu)}), chưa có lượt tìm (người dùng đã cho phép bỏ).")
            if chua else f"Danh sách: {PC.so(len(ds))} từ; đã có lượt tìm: {PC.so(len(ds_dung))} từ ({len(lo)}/{len(lo)} lô).",
            f"Dòng trong luot-tim.csv: {PC.so(len(hang))} (trong đó {PC.so(len(khong_so))} từ không có số liệu trong tệp tải về, ghi 0; "
            f"{PC.so(len(da_gop))} từ chỉ có mặt dưới dạng viết khác).",
            f"Sau khi gộp biến thể không dấu và sai dấu: {PC.so(tk['so_nhom'])} nhóm.",
            f"Tổng lượt tìm mỗi tháng, cộng hết mọi dòng (SAI, đếm trùng): {PC.so(tk['tong_cong_het'])}.",
            f"Tổng lượt tìm mỗi tháng sau khi gộp (ĐÚNG, dùng số này): {PC.so(tk['tong_khu_trung'])}.",
            f"Chênh: {PC.so(chenh)} ({PC.phan_tram(chenh, tk['tong_cong_het'])})."]
    if so_dau:
        dong.append(PC.dong_nhieu_dau(so_dau))
    if theo:
        dong.append("Theo ý định: " + ", ".join(f"{k or '(chưa phân)'}: {PC.so(v)}" for k, v in theo.items()) + f". Quy tắc ý định: {ten_y}")
    if tk["so_khoang"]:
        dong.append(f"CẢNH BÁO: {PC.so(tk['so_khoang'])} dòng chỉ có khoảng (ví dụ 1K - 10K), KHÔNG cộng vào tổng. "
                    "Tài khoản Google Ads cần có chi tiêu thì Keyword Planner mới trả số cụ thể.")
    dong.append(f"Lần chạy này: {tt['thoi_gian_giay']} giây, bộ nhớ đỉnh {tt['bo_nho_dinh_mb']} MB.")
    PC.in_khoi("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG (không đếm lại, không làm tròn lại)", dong)
    print(f"Tệp ra trong {tm}: luot-tim.csv, nhom.csv, chi-tiet.csv, tom-tat.json")
    if tk["so_khoang"]:
        print("Bước tiếp: HỎI người dùng: có dòng chỉ có khoảng, tổng chưa gồm các dòng đó. Muốn tiếp tục làm kế hoạch bài với phần có số, "
              "hay xử lý tài khoản trước? Nếu tiếp tục:")
    else:
        print("Bước tiếp (làm kế hoạch bài):")
    print("  " + PC.ghep_lenh(Path(__file__).with_name("ke_hoach_bai.py"), [str(tm / "nhom.csv"), "--ra-thu-muc", str(tm / "ke-hoach")]))
    return 0


def cmd_trang_thai(a):
    tm = Path(a.ra_thu_muc).expanduser().resolve()
    so = PC.doc_json(duong_so(tm))
    if not so:
        print(f"Chưa có sổ lô ở {tm}.")
        return 1
    print(f"{PC.so(so['so_tu'])} từ, {len(so['lo'])} lô, mỗi lô tối đa {PC.so(so['lo_kich_thuoc'])} từ.")
    for k in sorted(so["lo"], key=int):
        v = so["lo"][k]
        print(f"  lô {k}: {v['trang_thai']}, {v['so_tu']} từ" + (f", phủ {PC.phan_tram(v['phu'], 1)}, tệp {', '.join(v['tep'])}" if v["tep"] else ""))
    print("Bước tiếp:", PC.ghep_lenh(__file__, ["nhan", "--ra-thu-muc", str(tm)]))
    return 0


def main():
    ap = argparse.ArgumentParser(description="Đường không cần API: chia lô để người dùng tự tải CSV từ Keyword Planner, rồi nhận lại và gộp")
    sub = ap.add_subparsers(dest="lenh", required=True)
    p = sub.add_parser("chia", help="chia danh sách thành các tệp lô")
    p.add_argument("vao", help="tệp .txt (mỗi dòng một từ) hoặc .csv (kèm --cot)")
    p.add_argument("--ra-thu-muc", required=True)
    p.add_argument("--lo", type=int, default=None, help=f"số từ mỗi lô (mặc định {LO_MAC_DINH}, tối đa {LO_TOI_DA})")
    p.add_argument("--cot", help="tên cột từ khoá khi đầu vào là CSV")
    p.add_argument("--bat-dau-lai", action="store_true")
    p.set_defaults(f=cmd_chia)
    p = sub.add_parser("nhan", help="nhận các tệp CSV đã tải, báo lô thiếu, gộp biến thể")
    p.add_argument("--ra-thu-muc", required=True)
    p.add_argument("--tep-vao", nargs="+", help="thư mục hoặc tệp đã tải (mặc định: thư mục nhan trong --ra-thu-muc)")
    p.add_argument("--cot-tu", help="tên cột từ khoá nếu tệp đặt tên lạ")
    p.add_argument("--cot-luot", help="tên cột lượt tìm nếu tệp đặt tên lạ")
    p.add_argument("--y-dinh", help="JSON quy tắc ý định (mặc định vi-du/y-dinh.json)")
    p.add_argument("--cho-phep-thieu", action="store_true", help="gộp dù còn lô chưa nhận (chỉ khi người dùng đồng ý)")
    p.add_argument("--bo-qua", action="append", metavar="TÊN_TỆP",
                   help="bỏ qua đúng tệp này theo tên (không đọc, không xoá, không dời); dùng nhiều lần được. Chỉ dùng sau khi người dùng xác nhận tệp đó không phải tệp lượt tìm")
    p.set_defaults(f=cmd_nhan)
    p = sub.add_parser("trang-thai")
    p.add_argument("--ra-thu-muc", required=True)
    p.set_defaults(f=cmd_trang_thai)
    a = ap.parse_args()
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
