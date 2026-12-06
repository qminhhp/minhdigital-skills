# -*- coding: utf-8 -*-
"""Checklist riêng cho 6 loại hợp đồng: điểm cần xem và vì sao, đối chiếu với hợp đồng của bạn.

  python scripts/checklist_hd.py --cac-loai
  python scripts/checklist_hd.py --loai dich-vu --hop-dong ban-moi-nhat.docx --ben-minh "Bên B" --ra ket-qua
  (thêm --so-sanh-3 ket-qua/so-sanh-3-ban.json để thấy điểm nào khách đã sửa)

Máy chỉ LỌC bằng từ khóa: điểm nào có nhắc tới, điểm nào không thấy, chỗ nào có dấu hiệu bất lợi. Máy không đánh giá mức rủi ro.
Trợ lý AI đọc kết quả, điền danh-gia-<loai>.json, rồi chạy bao_cao_word.py để ra báo cáo Word tô màu theo mức rủi ro.
Checklist viết từ thực hành thông thường, KHÔNG viện dẫn số điều, số luật; phần luật chưa được người có chuyên môn kiểm.
Mã thoát: 0 xong, 2 sai đầu vào, 3 hợp đồng là ảnh hoặc PDF ảnh quét.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import re
from pathlib import Path

import _mo_rong_chung as C
import doc_tep as D

THU_MUC_MAU = C.GOC_SKILL / "mau" / "checklist"
CHUNG = "chung"


def loi(msg, ma=2):
    print("LỖI: " + msg)
    sys.exit(ma)


def liet_ke_loai():
    ds = []
    for p in sorted(THU_MUC_MAU.glob("*.json")):
        if p.stem == CHUNG:
            continue
        j = C.doc_json(p)
        ds.append((p.stem, j["ten"], j.get("mo_ta", ""), len(j["muc"])))
    return ds


def tai_checklist(loai):
    ds = liet_ke_loai()
    ma = [x[0] for x in ds]
    if loai in ma:
        chon = loai
    else:
        kh = [m for m in ma if m.startswith(loai)]
        if len(kh) != 1:
            loi(f"Không có loại hợp đồng '{loai}'. Các loại có sẵn: " + ", ".join(ma) + ". Gõ --cac-loai để xem mô tả.")
        chon = kh[0]
    j = C.doc_json(THU_MUC_MAU / f"{chon}.json")
    c = C.doc_json(THU_MUC_MAU / f"{CHUNG}.json")
    muc = []
    for m in j["muc"]:
        muc.append(dict(m, ma=f"{chon}.{m['ma']}", rieng=True))
    for m in c["muc"]:
        muc.append(dict(m, ma=f"{CHUNG}.{m['ma']}", rieng=False))
    return chon, j["ten"], muc


def bien_dich(pattern):
    try:
        return re.compile(C.chuan_dau(pattern), re.I)
    except re.error as e:
        raise ValueError(f"mẫu từ khóa lỗi: {pattern} ({e})")


def doan_ngan(t, n=300):
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[:n] + "..."


def doi_chieu(muc, khoi, so_sanh=None):
    """Trả list kết quả theo từng mục checklist."""
    van = [(i, b, C.chuan_dau(b["text"])) for i, b in enumerate(khoi)]
    ra = []
    for m in muc:
        rx = bien_dich(m["tu_khoa"])
        thay = []
        for i, b, t in van:
            if rx.search(t):
                thay.append({"khoi": i, "vi_tri": b["ngu_canh"], "doan": doan_ngan(b["text"]), "la_tieu_de": b.get("la_tieu_de", False)})
        # ưu tiên đoạn nội dung; dòng tiêu đề chỉ giữ khi không có đoạn nội dung nào
        if any(not x["la_tieu_de"] for x in thay):
            thay = [x for x in thay if not x["la_tieu_de"]]
        co_do = []
        for d in m.get("co_do", []):
            rd = bien_dich(d["re"])
            for i, b, t in van:
                if b.get("la_tieu_de"):
                    continue
                if rd.search(t):
                    co_do.append({"ghi_chu": d["ghi_chu"], "muc": C.MA_MUC[d["muc"]], "vi_tri": b["ngu_canh"], "doan": doan_ngan(b["text"])})
                    break
        if co_do:
            trang_thai = "co-dau-hieu-xau"
        elif thay:
            trang_thai = "co-nhac-den"
        else:
            trang_thai = "khong-thay"
        ra.append({"ma": m["ma"], "rieng": m["rieng"], "nhom": m["nhom"], "diem": m["diem"], "vi_sao": m["vi_sao"],
                   "ai_hoi": m["ai_hoi"], "hoi": m["hoi"], "neu_thieu": C.MA_MUC[m["thieu_la"]],
                   "trang_thai": trang_thai, "cho_thay": thay[:3], "so_cho_thay": len(thay), "dau_hieu_xau": co_do})
    return ra


TEN_TT = {"khong-thay": "KHÔNG THẤY trong hợp đồng", "co-nhac-den": "Có nhắc tới (cần đọc nội dung)",
          "co-dau-hieu-xau": "CÓ DẤU HIỆU BẤT LỢI (cần đọc kỹ)"}


def viet_md(kq, path):
    L = [f"# Checklist {kq['ten_loai']}", "",
         f"Hợp đồng: {kq['hop_dong']}", f"Bên của bạn: {kq['ben_minh'] or '(chưa ghi)'}", f"Ngày soát: {kq['ngay']}", "",
         "Máy chỉ lọc bằng từ khóa, chưa đánh giá. Người hoặc trợ lý AI phải đọc từng mục. Checklist không viện dẫn số điều, số luật; "
         "phần luật chưa được người có chuyên môn kiểm.", "",
         f"Tổng {kq['so_muc']} mục: có nhắc {kq['dem']['co-nhac-den']}, không thấy {kq['dem']['khong-thay']}, dấu hiệu bất lợi {kq['dem']['co-dau-hieu-xau']}.", ""]
    for i, m in enumerate(kq["muc"], start=1):
        L.append(f"## {i}. {m['nhom']} ({m['ma']})")
        L.append(f"Điểm cần xem: {m['diem']}")
        L.append(f"Vì sao: {m['vi_sao']}")
        L.append(f"Máy thấy: {TEN_TT[m['trang_thai']]}" + (f" (nếu thiếu: rủi ro {m['neu_thieu']})" if m["trang_thai"] == "khong-thay" else ""))
        for h in m["cho_thay"]:
            L.append(f"- ({h['vi_tri']}) {h['doan']}")
        for d in m["dau_hieu_xau"]:
            L.append(f"- DẤU HIỆU ({d['muc']}): {d['ghi_chu']}. ({d['vi_tri']}) {d['doan']}")
        L.append(f"Hỏi {m['ai_hoi']}: " + " / ".join(m["hoi"]))
        L.append("")
    if kq.get("dieu_doi"):
        L += ["## Điều khách đã sửa (cần đánh giá từng điều trong danh-gia.json, mục dieu)", ""]
        for d in kq["dieu_doi"]:
            L.append(f"- {d['nhan_ngan']} (khóa trong dieu: \"{d['khoa']}\"): {d['dieu']}: {d['nhan']}")
        L += ["", "Máy không tự gắn điều khách sửa vào điểm checklist. Trợ lý đọc điều đó rồi ghi mã điểm liên quan (nếu có) vào diem_checklist.", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Checklist riêng cho 6 loại hợp đồng")
    ap.add_argument("--cac-loai", action="store_true", help="liệt kê 6 loại hợp đồng")
    ap.add_argument("--loai", help="loại hợp đồng, ví dụ dich-vu, mua-ban, thue-nha, lao-dong, dai-ly, thi-cong")
    ap.add_argument("--hop-dong", help="hợp đồng cần soát (.docx, .pdf có lớp chữ, .txt)")
    ap.add_argument("--ben-minh", default="", help="bạn là bên nào, ví dụ \"Bên B\" (ghi vào báo cáo)")
    ap.add_argument("--so-sanh-3", help="so-sanh-3-ban.json để thêm cột 'khách đã sửa qua các vòng'")
    ap.add_argument("--ra", default="ket-qua")
    a = ap.parse_args()
    if a.cac_loai:
        print("6 loại hợp đồng (dùng tên đầu tiên hoặc phần đầu của tên sau --loai):")
        for ma, ten, mo_ta, n in liet_ke_loai():
            print(f"  {ma}: {ten}. {mo_ta} ({n} mục riêng + 6 mục chung)")
        return
    if not a.loai or not a.hop_dong:
        loi("Cần --loai và --hop-dong. Xem các loại: " + C.lenh("checklist_hd.py", "--cac-loai"))
    loai, ten_loai, muc = tai_checklist(a.loai)
    try:
        khoi, _info = D.doc_van_ban(a.hop_dong)
    except D.LoiDocTep as e:
        print("LỖI: " + str(e))
        if e.ma == 3 and e.trang_thieu:
            C.in_buoc_tiep(C.lenh("chuan_bi_anh_quet.py", a.hop_dong, "--ra", a.ra, "--trang", ",".join(map(str, e.trang_thieu))))
        sys.exit(e.ma)
    if not khoi:
        loi(f"{a.hop_dong} không có chữ nào.")
    ss = None
    if a.so_sanh_3:
        if not Path(a.so_sanh_3).is_file():
            loi(f"Không thấy {a.so_sanh_3}. Chạy so_sanh_3_ban.py trước, hoặc bỏ --so-sanh-3.")
        ss = C.doc_json(a.so_sanh_3)
    kq_muc = doi_chieu(muc, khoi, ss)
    dem = {"khong-thay": 0, "co-nhac-den": 0, "co-dau-hieu-xau": 0}
    for m in kq_muc:
        dem[m["trang_thai"]] += 1
    kq = {"loai": loai, "ten_loai": ten_loai, "hop_dong": Path(a.hop_dong).name, "ben_minh": a.ben_minh, "ngay": C.ngay_hom_nay(),
          "so_muc": len(kq_muc), "dem": dem, "co_so_sanh_3_ban": ss is not None, "muc": kq_muc,
          "dieu_doi": [{"id": m["id"], "khoa": m["khoa"], "nhan_ngan": m["nhan_ngan"], "dieu": m["dieu"], "nhan": m["nhan"]} for m in (ss or {}).get("muc", []) if m["thay_doi"]],
          "luu_y": "Máy chỉ lọc bằng từ khóa. Checklist không viện dẫn số điều, số luật; phần luật chưa được người có chuyên môn kiểm."}
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    C.ghi_json(ra / f"checklist-{loai}.json", kq)
    viet_md(kq, ra / f"checklist-{loai}.md")
    mau = {"hop_dong": Path(a.hop_dong).name, "loai": loai, "ben_minh": a.ben_minh, "ngay_soat": C.ngay_hom_nay(),
           "huong_dan": "Điền cho MỌI mục: muc (Cao, Trung bình, Thấp hoặc Không có điều khoản), hop_dong_ghi, de_xuat (bắt buộc khi Cao). "
                        "Điểm nào không hợp với loại hợp đồng này thì thay cả mục bằng {\"khong_ap_dung\": true, \"ly_do\": \"vài chữ\"}: báo cáo liệt kê ở cuối và không sinh câu hỏi cho điểm đó. "
                        "Nếu có so ba bản: mục dieu phải có một dòng cho TỪNG điều khách sửa (muc là Cao, Trung bình hoặc Thấp đối với bên mình, nhan_xet, de_xuat, cau_hoi nếu có, "
                        "cau_hoi bắt buộc có ít nhất một câu riêng nêu số điều và số liệu khi muc là Cao hoặc Trung bình; diem_checklist là mã các điểm liên quan, có thể để trống; khóa là số điều ở bản mới nhất). Viết tom_tat 3 đến 5 dòng. Đọc hợp đồng thật, không điền theo gợi ý của máy. Không viện dẫn số điều, số luật.",
           "tom_tat": [],
           "muc": {m["ma"]: {"muc": "", "hop_dong_ghi": (m["cho_thay"][0]["doan"] if m["cho_thay"] else "Không thấy điều khoản này trong hợp đồng"),
                             "vi_sao": "", "de_xuat": "", "cau_hoi": [],
                             "_may_goi_y": TEN_TT[m["trang_thai"]]} for m in kq_muc},
           "cau_hoi_them": []}
    if ss:
        mau["dieu"] = {d["khoa"]: {"tieu_de": d["dieu"], "may_thay": d["nhan"], "muc": "", "nhan_xet": "", "de_xuat": "", "cau_hoi": [], "diem_checklist": []}
                       for d in kq["dieu_doi"]}
    C.ghi_json(ra / f"danh-gia-mau-{loai}.json", mau)
    print(f"Checklist {ten_loai}: {len(kq_muc)} mục cho {Path(a.hop_dong).name}")
    print(f"  Có nhắc tới: {dem['co-nhac-den']}; không thấy: {dem['khong-thay']}; có dấu hiệu bất lợi: {dem['co-dau-hieu-xau']}")
    for m in kq_muc:
        if m["trang_thai"] == "co-dau-hieu-xau":
            print(f"  DẤU HIỆU: {m['ma']}: " + "; ".join(d["ghi_chu"] for d in m["dau_hieu_xau"]))
    print("FILE RA:", ra / f"checklist-{loai}.json", "|", ra / f"checklist-{loai}.md", "|", ra / f"danh-gia-mau-{loai}.json")
    print("Máy chỉ lọc bằng từ khóa, chưa đánh giá. Việc của trợ lý AI: đọc checklist và hợp đồng, rồi điền mức rủi ro cho TỪNG mục vào danh-gia.json.")
    C.in_buoc_tiep(C.lenh("bao_cao_word.py", "--checklist", ra / f"checklist-{loai}.json", "--danh-gia", ra / "danh-gia.json",
                          *(["--so-sanh-3", a.so_sanh_3] if a.so_sanh_3 else []), "--ra", ra / "bao-cao-soat-hop-dong.docx"),
                   "(danh-gia.json: sao chép danh-gia-mau-" + loai + ".json ra danh-gia.json rồi điền)")


if __name__ == "__main__":
    main()
