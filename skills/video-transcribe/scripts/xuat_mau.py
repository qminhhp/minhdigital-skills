#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Xuất lời đã bóc theo mẫu (video-transcribe).

    python3 xuat_mau.py --danh-sach                                  (liệt kê mẫu và chỗ giữ chỗ dùng được)
    python3 xuat_mau.py --ra boc-loi-ket-qua --mau bien-ban          (mọi clip có lời, ra <ra>/xuat/bien-ban/)
    python3 xuat_mau.py --ra boc-loi-ket-qua --mau-tep mau-cua-toi.md.mau --clip TEN
    python3 xuat_mau.py --ra boc-loi-ket-qua --mau van-ban --ban lon (dùng bản model lớn của soat_lai.py)

Mẫu là tệp chữ tên <tên>.<đuôi>.mau, ví dụ bien-ban.md.mau sẽ ra tệp .md. Chỗ giữ chỗ dạng {{ten}}; khối lặp
mỗi câu một lần nằm giữa hai dòng {{#cau}} và {{/cau}}. Giữ chỗ không có trong danh sách thì lệnh DỪNG và nêu tên,
không bỏ qua lặng lẽ. Mã thoát: 0 xong; 1 có clip không xuất được; 2 sai cách dùng hoặc mẫu lỗi.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import datetime
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _chung as C  # noqa: E402

THU_MUC_MAU = Path(__file__).resolve().parent.parent / "mau"
CHO_TOAN = {
    "ten_clip": "tên clip (tên tệp không đuôi)", "tep_nguon": "tên tệp video gốc", "ngay_xuat": "ngày xuất dd/mm/yyyy",
    "thoi_luong": "mốc kết thúc của câu cuối, dạng mm:ss", "so_cau": "số câu", "so_tu": "tổng số từ", "ngon_ngu": "ngôn ngữ model dò được",
    "van_ban": "toàn bộ lời, các câu cách nhau một dấu cách", "doan_van": "lời chia đoạn (đoạn mới khi nghỉ từ 1,5 giây hoặc đủ 4 câu), đoạn cách nhau một dòng trống",
}
CHO_CAU = {
    "stt": "số thứ tự câu (từ 1)", "mmss": "mốc bắt đầu mm:ss", "mmss_ket": "mốc kết thúc mm:ss", "giay_bat_dau": "giây bắt đầu, 2 số lẻ",
    "giay_ket_thuc": "giây kết thúc, 2 số lẻ", "srt_bat_dau": "mốc bắt đầu kiểu SRT 00:00:01,500", "srt_ket_thuc": "mốc kết thúc kiểu SRT",
    "chu": "lời của câu", "csv_chu": "lời của câu, đã đặt trong nháy kép cho CSV", "chu_md": "lời của câu, đã né dấu | cho bảng Markdown",
    "so_tu_cau": "số từ của câu",
}
CHI_THI = {"bom", "chia-dong"}


def doc_mau(p):
    p = Path(p)
    ten = p.name
    if not ten.endswith(".mau") or ten.count(".") < 2:
        C.thoat("Tên mẫu phải có dạng <tên>.<đuôi>.mau (ví dụ bien-ban.md.mau): %s" % ten)
    duoi = ten[:-4].rsplit(".", 1)[1]
    txt = p.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    chi_thi, dong = {}, txt.split("\n")
    while dong and dong[0].startswith("@@"):
        for kv in dong[0][2:].split(";"):
            kv = kv.strip()
            if not kv:
                continue
            k, _, v = kv.partition("=")
            k = k.strip()
            if k not in CHI_THI:
                C.thoat("Mẫu %s: chỉ thị @@ lạ '%s'. Chỉ có: %s" % (ten, k, ", ".join(sorted(CHI_THI))))
            chi_thi[k] = v.strip() or "1"
        dong = dong[1:]
    than = "\n".join(dong)
    # kiểm giữ chỗ
    mo, dong_ = than.count("{{#cau}}"), than.count("{{/cau}}")
    if mo != dong_ or mo > 1:
        C.thoat("Mẫu %s: cần đúng một cặp {{#cau}} ... {{/cau}} hoặc không có (đang có %d mở, %d đóng)." % (ten, mo, dong_))
    trong = None
    if mo:
        a = than.index("{{#cau}}")
        b = than.index("{{/cau}}")
        if b < a:
            C.thoat("Mẫu %s: {{/cau}} đứng trước {{#cau}}." % ten)
        trong = (a, b)
    for m in re.finditer(r"\{\{\s*([^{}]*?)\s*\}\}", than):
        ten_gc = m.group(1)
        if ten_gc in ("#cau", "/cau"):
            continue
        ok = ten_gc in CHO_TOAN or (trong and trong[0] < m.start() < trong[1] and ten_gc in CHO_CAU)
        if not ok:
            ngoai = ten_gc in CHO_CAU
            C.thoat("Mẫu %s: chỗ giữ chỗ {{%s}} %s.\nDùng được ngoài khối: %s\nDùng được trong khối {{#cau}}: %s" % (
                ten, ten_gc, "chỉ dùng được BÊN TRONG khối {{#cau}} ... {{/cau}}" if ngoai else "không có",
                ", ".join(sorted(CHO_TOAN)), ", ".join(sorted(CHO_CAU))))
    return {"ten": ten[:-4].rsplit(".", 1)[0], "duoi": duoi, "chi_thi": chi_thi, "than": than}


def liet_ke_mau():
    return sorted(THU_MUC_MAU.glob("*.mau"))


def chia_dong_cau(cau, toi_da):
    """Chia mỗi câu thành các phụ đề tối đa 2 dòng, mỗi dòng không quá toi_da ký tự; thời gian chia theo số chữ."""
    ra = []
    for c in cau:
        tu = c["chu"].split()
        dong, hien = [], ""
        for w in tu:
            thu = (hien + " " + w).strip()
            if hien and len(thu) > toi_da:
                dong.append(hien)
                hien = w
            else:
                hien = thu
        if hien:
            dong.append(hien)
        trang = [dong[i:i + 2] for i in range(0, len(dong), 2)] or [[""]]
        n = [max(1, sum(len(x) for x in t)) for t in trang]
        tong = sum(n)
        t0 = c["bat_dau"]
        for t, k in zip(trang, n):
            t1 = t0 + (c["ket_thuc"] - c["bat_dau"]) * k / tong
            ra.append({"bat_dau": t0, "ket_thuc": t1, "chu": "\n".join(t)})
            t0 = t1
    return ra


def doan_van(cau):
    ds, hien, truoc = [], [], None
    for c in cau:
        if hien and (c["bat_dau"] - truoc >= 1.5 or len(hien) >= 4):
            ds.append(" ".join(hien))
            hien = []
        hien.append(c["chu"])
        truoc = c["ket_thuc"]
    if hien:
        ds.append(" ".join(hien))
    return "\n\n".join(ds)


def dung(mau, cau, thong_tin):
    chi_thi = mau["chi_thi"]
    if "chia-dong" in chi_thi:
        cau = chia_dong_cau(cau, int(chi_thi["chia-dong"]))
    cuoi = max([c["ket_thuc"] for c in cau] or [0])
    toan = {"ten_clip": thong_tin["ten_clip"], "tep_nguon": thong_tin["tep_nguon"], "ngay_xuat": datetime.date.today().strftime("%d/%m/%Y"),
            "thoi_luong": C.mmss(cuoi), "so_cau": str(len(cau)), "so_tu": str(sum(len(c["chu"].split()) for c in cau)),
            "ngon_ngu": thong_tin.get("ngon_ngu") or "chưa rõ", "van_ban": " ".join(c["chu"].replace("\n", " ") for c in cau), "doan_van": doan_van(cau)}
    than = mau["than"]

    def thay(s, gt):
        return re.sub(r"\{\{\s*([^{}#/][^{}]*?)\s*\}\}", lambda m: gt[m.group(1)], s)

    if "{{#cau}}" in than:
        a, b = than.index("{{#cau}}"), than.index("{{/cau}}")
        dau, khoi, duoi = than[:a], than[a + len("{{#cau}}"):b], than[b + len("{{/cau}}"):]
        khoi = khoi[1:] if khoi.startswith("\n") else khoi
        duoi = duoi[1:] if duoi.startswith("\n") else duoi
        phan = []
        for i, c in enumerate(cau, 1):
            gt = dict(toan)
            chu = c["chu"]
            gt.update({"stt": str(i), "mmss": C.mmss(c["bat_dau"]), "mmss_ket": C.mmss(c["ket_thuc"]), "giay_bat_dau": "%.2f" % c["bat_dau"],
                       "giay_ket_thuc": "%.2f" % c["ket_thuc"], "srt_bat_dau": C.srt_giay(c["bat_dau"]), "srt_ket_thuc": C.srt_giay(c["ket_thuc"]),
                       "chu": chu, "csv_chu": '"%s"' % chu.replace("\n", " ").replace('"', '""'), "chu_md": chu.replace("\n", " ").replace("|", "\\|"),
                       "so_tu_cau": str(len(chu.split()))})
            phan.append(thay(khoi, gt))
        ra = thay(dau, toan) + "".join(phan) + thay(duoi, toan)
    else:
        ra = thay(than, toan)
    return ra


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ra", default="boc-loi-ket-qua")
    ap.add_argument("--mau", default=None, help="tên mẫu có sẵn (xem --danh-sach)")
    ap.add_argument("--mau-tep", default=None, help="tệp mẫu của bạn, dạng <tên>.<đuôi>.mau")
    ap.add_argument("--clip", nargs="+", default=None, metavar="TEN")
    ap.add_argument("--ban", default="nho", choices=["nho", "lon"], help="nho: bản đã bóc (hoặc bản đã áp dụng); lon: bản model lớn của soat_lai.py")
    ap.add_argument("--vao", default=None, help="thư mục xuất (mặc định <ra>/xuat/<mẫu>, hoặc <ra>/xuat/<mẫu>-ban-lon khi dùng --ban lon, để hai bản không đè nhau)")
    ap.add_argument("--danh-sach", action="store_true")
    a = ap.parse_args()
    if a.danh_sach:
        for p in liet_ke_mau():
            m = doc_mau(p)
            print("%-14s ra tệp .%s  %s" % (m["ten"], m["duoi"], ("(chỉ thị: %s)" % m["chi_thi"]) if m["chi_thi"] else ""))
        print("\nGiữ chỗ ngoài khối:")
        for k, v in CHO_TOAN.items():
            print("  {{%s}}  %s" % (k, v))
        print("Giữ chỗ trong khối {{#cau}} ... {{/cau}} (lặp mỗi câu một lần):")
        for k, v in CHO_CAU.items():
            print("  {{%s}}  %s" % (k, v))
        print("Chỉ thị ở đầu mẫu (dòng @@): bom=1 (ghi UTF-8 có BOM cho Excel); chia-dong=N (tách câu thành phụ đề tối đa 2 dòng, mỗi dòng N ký tự)")
        return 0
    if bool(a.mau) == bool(a.mau_tep):
        C.thoat("Chọn đúng một trong --mau TEN hoặc --mau-tep TỆP. Xem mẫu có sẵn: %s" % C.lenh_py(Path(__file__).resolve(), "--danh-sach"))
    if a.mau:
        p = next((x for x in liet_ke_mau() if x.name.startswith(a.mau + ".")), None)
        if not p:
            C.thoat("Không có mẫu '%s'. Mẫu có sẵn: %s" % (a.mau, ", ".join(doc_mau(x)["ten"] for x in liet_ke_mau())))
    else:
        p = Path(a.mau_tep)
        if not p.is_file():
            C.thoat("Không thấy tệp mẫu: %s" % p)
    mau = doc_mau(p)
    ra = Path(a.ra).absolute()
    hang = C.doc_hang(ra)
    if not hang:
        C.thoat("Chưa có hàng chờ ở %s. Bóc lời trước bằng: %s" % (ra, C.lenh_py(Path(__file__).resolve().with_name("hang_cho.py"), "chay", "<thư mục clip>", "--ra", str(ra))))
    muc = [m for m in hang["muc"] if m["trang_thai"] == "xong" and (not a.clip or m["ten_ra"] in a.clip or Path(m["tep"]).stem in a.clip)]
    if not muc:
        C.thoat("Không có clip nào đã bóc có lời để xuất%s." % (" (tên không khớp)" if a.clip else ""))
    dich = Path(a.vao).absolute() if a.vao else ra / "xuat" / (mau["ten"] + ("-ban-lon" if a.ban == "lon" else ""))
    print("ĐANG XUẤT BẢN: %s. Thư mục ra: %s" % ("MODEL LỚN (từ soat_lai.py)" if a.ban == "lon" else "ĐÃ BÓC (bản chính của clip)", dich), flush=True)
    dich.mkdir(parents=True, exist_ok=True)
    xong, loi = [], []
    for m in muc:
        nguon = ra / (m["ten_ra"] + ".json") if a.ban == "nho" else ra / "_soat" / (m["ten_ra"] + ".lon.json")
        if not nguon.is_file():
            loi.append((m["ten_ra"], "chưa có bản model lớn (chạy soat_lai.py trước, hoặc model lớn không nghe ra lời)" if a.ban == "lon" else "thiếu %s" % nguon.name))
            continue
        cau = C.doc_cau(nguon)
        info = {"ten_clip": m["ten_ra"], "tep_nguon": Path(m["tep"]).name, "ngon_ngu": (m.get("ket_qua") or {}).get("ngon_ngu")}
        ra_txt = dung(mau, cau, info)
        out = dich / (C.ten_tep_an_toan(m["ten_ra"]) + "." + mau["duoi"])
        out.write_text(ra_txt, encoding="utf-8-sig" if mau["chi_thi"].get("bom") else "utf-8", newline="\n")
        xong.append((m["ten_ra"], out, len(cau)))
    print("===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    print("Xuất theo mẫu '%s' (.%s), nguồn lời: %s." % (mau["ten"], mau["duoi"], "bản model lớn" if a.ban == "lon" else "bản đã bóc"))
    print("  Đã xuất: %d clip" % len(xong))
    for ten, out, n in xong:
        print("    - %s: %d câu -> %s" % (ten, n, out))
    for ten, ly in loi:
        print("  KHÔNG XUẤT ĐƯỢC %s: %s" % (ten, ly))
    print("Lời do máy bóc: đọc lại tên riêng và số liệu trước khi dùng.")
    print("===== HẾT KHỐI =====")
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
