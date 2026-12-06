# -*- coding: utf-8 -*-
"""Máy kiểm báo giá hàng loạt. Tự tính lại tiền từ dữ liệu nguồn (phân số chính xác, viết riêng, không dùng phép tính của bao_gia_mo_rong.py)
rồi so với số trong từng file Word, và kiểm PDF, thư nháp .eml, sổ trạng thái.

  python scripts/kiem_tra_mo_rong.py ket-qua/bao-gia

Đọc cấu hình (mẫu, file khách, file hàng, bậc chiết khấu...) từ so-trang-thai.json do bao_gia_mo_rong.py ghi, nên chỉ cần đưa thư mục kết quả.
Dòng cuối: 'KET QUA: DAT' hoặc 'KET QUA: KHONG DAT - lý do'. Mã thoát 0 nếu đạt, 1 nếu không.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import re
import types
from decimal import Decimal
from email import policy
from email.parser import BytesParser
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx import Document

import _chung
import _mo_rong_chung as PC
import _mo_rong_pdf
import bao_gia_mo_rong as BG
from _chung import MAU_CHO_DIEN, toan_van
from kiem_tra import chu_ra_so, phan_tich_so  # đọc ngược chữ ra số và đọc số: cách làm khác hẳn lúc tạo

GOC = Path(__file__).resolve().parent.parent
LOI, CHU_Y, DAT_N = [], [], [0]


def dat(m):
    DAT_N[0] += 1
    print("[ĐẠT] " + m)


def hong(m):
    print("[LỖI] " + m)
    LOI.append(m)


def cb(m):
    print("[CHÚ Ý] " + m)
    CHU_Y.append(m)


def vn(n):
    return f"{int(n):,}".replace(",", ".")


def lt(f):
    """làm tròn nửa lên, phân số -> số nguyên (cách viết riêng)."""
    f = Fraction(f)
    return int((f * 2 + 1) // 2) if f >= 0 else -int((-f * 2 + 1) // 2)


def so_hien(f):
    f = Fraction(f)
    if f.denominator == 1:
        return vn(f.numerator)
    d = (Decimal(f.numerator) / Decimal(f.denominator)).normalize()
    ph = format(d, "f").split(".")
    return vn(int(ph[0])) + "," + ph[1]


def thue_doc_lap(v, mac_dinh):
    s = str(v).strip()
    if s == "":
        return mac_dinh
    k = PC.chuan_khoa(s)
    if k in ("kct", "khong_chiu_thue", "khong_chiu"):
        return "KCT"
    return int(Fraction(re.sub(r"\s*%\s*$", "", s).replace(",", ".")))


def tinh_doc_lap(c, ent, ngay):
    """Tính lại từ chữ gốc trong file dữ liệu. Trả dict số kỳ vọng."""
    row = ent["row"]
    nhoms = c.mau.nhom
    co_nhom = nhoms != ["chung"]
    so_nguoi = Fraction(phan_tich_so(row["so_nguoi"])) if row.get("so_nguoi") else None
    dong = []
    for _, d in ent["lines"]:
        g = PC.chuan_khoa(d.get("nhom", "")) if co_nhom else "chung"
        cach = None
        if d.get("cach_tinh"):
            k = PC.chuan_khoa(d["cach_tinh"])
            cach = "dau_nguoi" if k in ("dau_nguoi", "theo_dau_nguoi", "nguoi", "moi_nguoi") else "tron_goi"
        if cach == "dau_nguoi":
            sl = so_nguoi
        elif cach == "tron_goi" and not d.get("so_luong"):
            sl = Fraction(1)
        else:
            sl = Fraction(phan_tich_so(d["so_luong"]))
        dg = Fraction(phan_tich_so(d["don_gia"]))
        dong.append({"g": g, "sl": sl, "dg": dg, "thue": thue_doc_lap(d.get("thue_suat", ""), c.vat_mac_dinh), "d": d, "cach": cach})
    tt = [lt(x["sl"] * x["dg"]) for x in dong]
    T = sum(tt)
    # chiết khấu
    ck = 0
    if c.bac and T > 0:
        bac = sorted((Fraction(phan_tich_so(str(t))), Fraction(phan_tich_so(str(p)))) for t, p in c.bac)
        gia_tri = sum(x["sl"] for x in dong) if c.theo == "so-luong" else Fraction(T)
        if c.kieu == "luy-tien":
            tong = Fraction(0)
            for i, (tu, pt) in enumerate(bac):
                if gia_tri <= tu:
                    break
                tran = bac[i + 1][0] if i + 1 < len(bac) else gia_tri
                tong += (min(gia_tri, tran) - tu) * pt / 100
            ck = lt(tong)
        else:
            pt = 0
            for tu, p in bac:
                if gia_tri >= tu:
                    pt = p
            ck = lt(Fraction(T) * pt / 100)
    # chia chiết khấu vào dòng: phần dư lớn nhất trước, hoà thì dòng trước
    if ck and T:
        chinh = [(Fraction(ck) * t / T) for t in tt]
        pb = [int(x) for x in chinh]
        du = sorted(range(len(tt)), key=lambda i: (-(chinh[i] - pb[i]), i))
        for i in du[: ck - sum(pb)]:
            pb[i] += 1
    else:
        pb = [0] * len(tt)
    sau = [a - b for a, b in zip(tt, pb)]
    muc = {}
    for x, s in zip(dong, sau):
        muc[x["thue"]] = muc.get(x["thue"], 0) + s
    thue = []
    for m in sorted(muc, key=lambda m: -1 if m == "KCT" else m):
        thue.append((m, muc[m], 0 if m == "KCT" else lt(Fraction(muc[m]) * m / 100)))
    tong_thue = sum(t[2] for t in thue)
    tc = T - ck + tong_thue
    kq = {"dong": dong, "tt": tt, "T": T, "ck": ck, "sau": T - ck, "thue": thue, "tong_thue": tong_thue, "tc": tc,
          "tam_ung": lt(Fraction(tc) * Fraction(phan_tich_so(str(c.tam_ung))) / 100)}
    kq["con_lai"] = tc - kq["tam_ung"]
    kq["nhom"] = {g: sum(t for t, x in zip(tt, dong) if x["g"] == g) for g in nhoms}
    if so_nguoi:
        kq["moi_nguoi"] = lt(Fraction(tc) / so_nguoi)
    return kq


def hang_trong_bang(doc):
    """Các hàng của bảng hàng: danh sách list ô (chữ), bỏ hàng tiêu đề, hàng cộng và bảng tổng kết 2 cột."""
    out = []
    for t in doc.tables:
        for r in t.rows:
            o = []
            for cell in r.cells:
                if not o or cell._tc is not o[-1][1]:
                    o.append((cell.text.strip(), cell._tc))
            ch = [x for x, _ in o]
            if len(ch) >= 5 and re.fullmatch(r"-?[\d.]+", ch[-1] or "x"):
                out.append(ch)
    return out


def hai_cot(doc):
    kq = []
    for t in doc.tables:
        for r in t.rows:
            ch = [c.text.strip() for c in r.cells]
            if len(ch) == 2 and re.fullmatch(r"-?[\d.]+", ch[1] or "x"):
                kq.append((ch[0], int(ch[1].replace(".", ""))))
    return kq


def kiem_mot_file(c, ent, st, kv, ra):
    loi = []
    f = ra / st["docx"]
    if not f.is_file():
        return [f"không có file Word {st['docx']}"]
    try:
        doc = Document(str(f))
    except Exception as e:  # noqa: BLE001
        return [f"không mở được file Word: {e}"]
    van = re.sub(r"[ \t]+", " ", toan_van(doc))
    if "{{" in van or "}}" in van or MAU_CHO_DIEN.search(van):
        loi.append("còn chỗ điền {{...}}")
    ten = ent["row"].get("ten_khach", "")
    if ten not in van:
        loi.append("không có tên khách")
    for e2 in c.khach:
        t2 = e2["row"].get("ten_khach", "")
        if t2 and t2 != ten and t2 not in ten and ten not in t2 and t2 in van:
            loi.append(f"lẫn tên khách khác '{t2[:30]}'")
    if st.get("so_bao_gia") and st["so_bao_gia"] not in van:
        loi.append(f"không thấy số báo giá {st['so_bao_gia']}")
    if st.get("ngay") and st["ngay"] not in van:
        loi.append(f"không thấy ngày báo giá {st['ngay']}")
    # từng dòng hàng
    ds = hang_trong_bang(doc)
    if len(ds) != len(kv["dong"]):
        loi.append(f"bảng hàng có {len(ds)} dòng nhưng dữ liệu có {len(kv['dong'])} dòng hàng")
    dung = [False] * len(ds)
    co_dg = any("don_gia" in ks for ks in c.mau.dong_keys.values())
    for x, tt in zip(kv["dong"], kv["tt"]):
        ten_h = re.sub(r"\s+", " ", x["d"].get("ten_hang", "")).strip()
        nhan = "KCT" if x["thue"] == "KCT" else f"{x['thue']}%"
        ok = False
        for i, ch in enumerate(ds):
            if dung[i]:
                continue
            if (ten_h in ch) and ch[-1] == vn(tt) and (not c.mau.dong_co_thue or nhan in ch) and so_hien(x["sl"]) in ch and (not co_dg or so_hien(x["dg"]) in ch):
                dung[i] = ok = True
                break
        if not ok:
            loi.append(f"dòng hàng '{ten_h[:30]}' không khớp phép tính lại (cần thành tiền {vn(tt)}, đơn giá {so_hien(x['dg'])}, thuế {nhan}, số lượng {so_hien(x['sl'])})")
    # bảng tổng kết
    hc = hai_cot(doc)
    def tim(tien_to):
        for a, b in hc:
            if a.startswith(tien_to):
                return b
        return None
    tien_hang = tim("Cộng tiền hàng")
    if tien_hang is not None and tien_hang != kv["T"]:
        loi.append(f"'Cộng tiền hàng' ghi {vn(tien_hang)}, tính lại ra {vn(kv['T'])}")
    ck = tim("Trừ chiết khấu")
    if kv["ck"] > 0:
        if ck != kv["ck"]:
            loi.append(f"chiết khấu ghi {ck if ck is None else vn(ck)}, tính lại ra {vn(kv['ck'])}")
        sau = tim("Tiền hàng sau chiết khấu")
        if sau != kv["sau"]:
            loi.append(f"'Tiền hàng sau chiết khấu' ghi {sau}, tính lại ra {vn(kv['sau'])}")
    elif ck is not None or "Trừ chiết khấu" in van:
        loi.append("khách không có chiết khấu nhưng file vẫn có dòng chiết khấu")
    th = tim("Thuế GTGT")
    if th is not None and th != kv["tong_thue"]:
        loi.append(f"'Thuế GTGT' ghi {vn(th)}, tính lại ra {vn(kv['tong_thue'])}")
    tong = tim("Tổng cộng thanh toán")
    if tong is not None and tong != kv["tc"]:
        loi.append(f"'Tổng cộng thanh toán' ghi {vn(tong)}, tính lại ra {vn(kv['tc'])}")
    if tien_hang is None or tong is None or th is None:
        if "tong_cong" in c.mau.tat_ca and vn(kv["tc"]) not in van:
            loi.append(f"không thấy tổng cộng {vn(kv['tc'])} trong file")
    tu = tim("Tạm ứng")
    if tu is not None and tu != kv["tam_ung"]:
        loi.append(f"tạm ứng ghi {vn(tu)}, tính lại ra {vn(kv['tam_ung'])}")
    cl = tim("Còn lại")
    if cl is not None and cl != kv["con_lai"]:
        loi.append(f"'Còn lại' ghi {vn(cl)}, tính lại ra {vn(kv['con_lai'])}")
    # chi tiết thuế theo mức
    if "chi_tiet_thue" in c.mau.tat_ca:
        for m, co, t in kv["thue"]:
            nhan = "KCT" if m == "KCT" else f"{m}%"
            dong_t = f"Thuế suất {nhan}: tiền hàng {vn(co)}, thuế {vn(t)}"
            if dong_t not in van:
                loi.append(f"thiếu dòng chi tiết thuế '{dong_t}'")
    # cộng từng nhóm, bình quân mỗi người
    for g, v in kv["nhom"].items():
        if f"tong_{g}" in c.mau.tat_ca and vn(v) not in van:
            loi.append(f"thiếu tổng nhóm {g}: {vn(v)}")
    if "moi_nguoi" in kv and c.mau.co_gia_moi_nguoi and vn(kv["moi_nguoi"]) not in van:
        loi.append(f"thiếu bình quân mỗi người {vn(kv['moi_nguoi'])}")
    # bằng chữ đọc ngược
    m = re.search(r"Bằng chữ:\s*(.+?\.)", van)
    if m:
        so = chu_ra_so(m.group(1))
        if so != kv["tc"]:
            loi.append(f"số tiền bằng chữ đọc ra {so} nhưng tổng cộng là {kv['tc']}")
    elif "bang_chu" in c.mau.tat_ca:
        loi.append("không thấy dòng 'Bằng chữ'")
    return loi


def doc_eml(f):
    with open(f, "rb") as fh:
        return BytesParser(policy=policy.default).parse(fh)


def kiem_eml(c, ent, st, kv, ra):
    loi = []
    f = ra / st["eml"]
    if not f.is_file():
        return [f"không có thư nháp {st['eml']}"]
    m = doc_eml(f)
    den = [x.strip() for x in re.split(r"[;,]", ent["row"].get("email", "")) if x.strip()]
    got = [a.addr_spec for a in m["To"].addresses] if m["To"] else []
    if got != den:
        loi.append(f"người nhận {got} khác dữ liệu {den}")
    tieu = str(m["Subject"] or "")
    if st["so_bao_gia"] not in tieu or ent["row"]["ten_khach"] not in tieu:
        loi.append(f"tiêu đề '{tieu}' thiếu số báo giá hoặc tên khách")
    if str(m["X-Unsent"] or "").strip() != "1":
        loi.append("thiếu X-Unsent: 1")
    mong = BG.nguoi_gui(c, c.a)
    if mong is None:
        if m["From"]:
            loi.append("thư có From dù không khai --tu và bên bán không có email")
    else:
        if not m["From"]:
            loi.append(f"thư thiếu From (cần {mong})")
        else:
            ad = m["From"].addresses[0]
            tu_mong = re.search(r"<([^>]+)>", mong)
            em = tu_mong.group(1) if tu_mong else mong
            if ad.addr_spec != em:
                loi.append(f"From {ad.addr_spec} khác mong đợi {em}")
            ten_mong = mong.split("<")[0].strip() if tu_mong else ""
            if ten_mong and ad.display_name != ten_mong:
                loi.append(f"tên người gửi '{ad.display_name}' khác tên bên bán '{ten_mong}'")
    body = m.get_body(preferencelist=("plain",))
    nd = body.get_content() if body else ""
    nl = ent["row"].get("nguoi_lien_he", "")
    if nl and nl not in nd:
        loi.append("lời thư không gọi đúng người nhận")
    if vn(kv["tc"]) not in nd:
        loi.append(f"lời thư không có tổng cộng {vn(kv['tc'])}")
    if "{{" in nd or "{{" in tieu:
        loi.append("lời thư hoặc tiêu đề còn chỗ điền {{...}}")
    att = list(m.iter_attachments())
    if not att:
        loi.append("thư không có tệp đính kèm")
    for a in att:
        ten_f = a.get_filename() or ""
        data = a.get_payload(decode=True) or b""
        if ten_f.lower().endswith(".pdf"):
            ok, n, ly = _mo_rong_pdf.kiem_pdf(_ghi_tam(ra, data, ".pdf"))
            if not ok:
                loi.append(f"đính kèm {ten_f}: {ly}")
        elif ten_f.lower().endswith(".docx"):
            try:
                d = Document(str(_ghi_tam(ra, data, ".docx")))
                if vn(kv["tc"]) not in toan_van(d):
                    loi.append(f"đính kèm {ten_f} không có tổng cộng {vn(kv['tc'])}")
            except Exception as e:  # noqa: BLE001
                loi.append(f"đính kèm {ten_f} không mở được: {e}")
        else:
            loi.append(f"đính kèm lạ: {ten_f}")
    return loi


def _ghi_tam(ra, data, hau):
    import tempfile
    f = tempfile.NamedTemporaryFile(delete=False, suffix=hau)
    f.write(data)
    f.close()
    p = Path(f.name)
    TAM.append(p)
    return p


TAM = []


def kiem_pdf_noi_dung(f, kv):
    ok, n, ly = _mo_rong_pdf.kiem_pdf(f)
    if not ok:
        return [ly], None
    try:
        from pypdf import PdfReader
    except Exception:
        return [], f"{n} trang (chưa kiểm chữ trong PDF: máy chưa có thư viện pypdf; cài bằng pip install pypdf, có trong yeu-cau.txt)"
    try:
        txt = "".join((p.extract_text() or "") for p in PdfReader(str(f)).pages)
    except Exception as e:  # noqa: BLE001
        return [f"không đọc được chữ trong PDF: {e}"], None
    if vn(kv["tc"]) not in txt:
        return [f"PDF không có tổng cộng {vn(kv['tc'])}"], None
    return [], f"{n} trang, có tổng cộng {vn(kv['tc'])} trong chữ của PDF"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("thu_muc", help="thư mục kết quả của bao_gia_mo_rong.py")
    a = ap.parse_args()
    ra = Path(a.thu_muc).resolve()
    print("Kiểm tra thư mục:", ra)
    f_so = ra / "so-trang-thai.json"
    if not f_so.is_file():
        hong(f"không có so-trang-thai.json trong {ra}: thư mục này chưa được bao_gia_mo_rong.py tạo ra")
        print("KET QUA: KHONG DAT - không có sổ trạng thái")
        sys.exit(1)
    so = json.loads(f_so.read_text(encoding="utf-8"))
    cau = dict(so.get("cau_hinh") or {})
    cau["xem_cot"] = False
    ns = types.SimpleNamespace(**cau)
    try:
        c = BG.nap(ns)
    except PC.LoiTep as e:
        hong("không nạp lại được dữ liệu nguồn: " + str(e))
        print("KET QUA: KHONG DAT - không nạp lại được dữ liệu nguồn")
        sys.exit(1)
    dat(f"Nạp lại dữ liệu nguồn: {len(c.khach)} khách, mẫu {c.mau.duong.name}")
    n_ok = 0
    n_loi_dl = 0
    thieu_email = []
    for ent in c.khach:
        key = BG.key_cua(ent)
        st = so["khach"].get(key)
        ten = ent["row"].get("ten_khach") or key
        if st is None:
            hong(f"{ten}: chưa có trong sổ trạng thái (chưa chạy bao_gia_mo_rong.py cho khách này)")
            continue
        if st.get("bam") != BG.bam_cua(c, ent):
            hong(f"{ten}: dữ liệu nguồn đã đổi sau lần chạy cuối, chạy lại bao_gia_mo_rong.py rồi kiểm lại")
            continue
        # máy tự đánh giá khách có hợp lệ không (dùng luật kiểm của bao_gia_mo_rong) rồi tự tính lại tiền
        try:
            BG.dung_khach(c, ent, "01/01/2026")
            hop_le = True
            ly_do_dl = ""
        except PC.LoiKhach as e:
            hop_le = False
            ly_do_dl = str(e)
        if not hop_le:
            n_loi_dl += 1
            if any(str(x).startswith("PDF") or str(x).startswith("thư nháp") for x in st.get("loi", [])):
                pass
            if st.get("loi"):
                hong(f"{ten}: dữ liệu lỗi, chưa có báo giá: {ly_do_dl[:160]}")
            else:
                hong(f"{ten}: dữ liệu lỗi nhưng sổ không ghi lỗi (máy kiểm thấy: {ly_do_dl[:120]})")
            continue
        if st.get("loi"):
            # lỗi phần PDF hoặc thư nháp
            hong(f"{ten}: còn lỗi chưa xử lý: " + " | ".join(st["loi"])[:200])
        kv = tinh_doc_lap(c, ent, st.get("ngay") or "01/01/2026")
        loi = kiem_mot_file(c, ent, st, kv, ra)
        if st.get("so") and st["so"].get("tong_cong") != kv["tc"]:
            loi.append(f"sổ trạng thái ghi tổng cộng {st['so'].get('tong_cong')} nhưng tính lại ra {kv['tc']}")
        if st.get("pdf"):
            l2, gc = kiem_pdf_noi_dung(ra / st["pdf"], kv)
            loi += ["PDF: " + x for x in l2]
            if gc:
                dat(f"{ten}: PDF {gc}")
        if st.get("eml"):
            loi += ["thư nháp: " + x for x in kiem_eml(c, ent, st, kv, ra)]
        elif c.a.eml:
            if not (ent["row"].get("email", "") or "").strip():
                thieu_email.append(ten)
            else:
                loi.append("thư nháp: có email nhưng chưa có file .eml (chạy lại đúng lệnh cũ để làm bù)")
        if loi:
            hong(f"{st['docx']}: " + "; ".join(loi))
        else:
            n_ok += 1
    N = len(c.khach)
    if n_ok == N:
        dat(f"{N}/{N} file Word khớp phép tính lại độc lập (từng dòng hàng, chiết khấu, thuế từng mức, tổng cộng, tạm ứng, bằng chữ đọc ngược về số)")
    n_pdf = sum(1 for e in c.khach if so["khach"].get(BG.key_cua(e), {}).get("pdf"))
    n_eml = sum(1 for e in c.khach if so["khach"].get(BG.key_cua(e), {}).get("eml"))
    if n_pdf or n_eml:
        print(f"Đã kiểm thêm: {n_pdf} PDF, {n_eml} thư nháp .eml (không có thì không kiểm).")
    if c.mo_coi:
        hong(f"{len(c.mo_coi)} dòng hàng thuộc khách không có trong danh sách khách")
    f_csv = ra / "bang-doi-chieu.csv"
    if f_csv.is_file():
        dat("Có bang-doi-chieu.csv để người dùng đối chiếu")
    else:
        cb("Không thấy bang-doi-chieu.csv")
    if thieu_email:
        cb(f"{len(thieu_email)} khách chưa có thư nháp vì thiếu email (báo giá Word/PDF của họ đúng): " + "; ".join(thieu_email))
    for p in TAM:
        try:
            p.unlink()
        except Exception:
            pass
    if LOI:
        print(f"KET QUA: KHONG DAT - {len(LOI)} lỗi: " + " | ".join(x[:110] for x in LOI[:3]))
        sys.exit(1)
    print("KET QUA: DAT" + (f" - còn {len(CHU_Y)} cảnh báo (xem các dòng [CHÚ Ý] ở trên)" if CHU_Y else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
