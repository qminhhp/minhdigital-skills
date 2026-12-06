# -*- coding: utf-8 -*-
"""Kiểm báo cáo Word do bao_cao_word.py tạo: đọc lại tệp .docx và kiểm màu đúng mức, đủ mục, đủ câu hỏi, không tràn lề.

  python scripts/kiem_bao_cao_word.py --bao-cao ket-qua/bao-cao-soat-hop-dong.docx --checklist ket-qua/checklist-dich-vu.json \
      --danh-gia ket-qua/danh-gia.json [--so-sanh-3 ket-qua/so-sanh-3-ban.json]

Cuối cùng in khối "=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===" gồm mọi dòng [ĐẠT], [LỖI] và dòng KET QUA: DAT hoặc KET QUA: KHONG DAT. Mã thoát 0 hoặc 1 (2 nếu thiếu tệp).
"""
import sys
sys.dont_write_bytecode = True

import argparse
import re
from pathlib import Path

import _mo_rong_chung as C
import bao_cao_word as B
from docx import Document
from docx.oxml.ns import qn

LOI, DAT, DONG = [], [], []


def dat(m):
    DAT.append(m)
    DONG.append("[ĐẠT] " + m)


def hong(m):
    LOI.append(m)
    DONG.append("[LỖI] " + m)


def hong_nhieu(truoc, ds):
    """Mỗi mục bị bắt một dòng [LỖI], in đủ chữ, không cắt."""
    for x in ds:
        hong(f"{truoc}: {x}")


def mau_nen(cell):
    tcpr = cell._tc.tcPr
    if tcpr is None:
        return None
    shd = tcpr.find(qn("w:shd"))
    return None if shd is None else (shd.get(qn("w:fill")) or "").upper()


def chu_o(cell):
    return "\n".join(p.text for p in cell.paragraphs).strip()


def tong_cot(tb):
    return sum(int(g.get(qn("w:w"), "0")) for g in tb._tbl.tblGrid.findall(qn("w:gridCol")))


def tim_bang(doc, tieu_de_dau):
    for tb in doc.tables:
        if [chu_o(c) for c in tb.rows[0].cells] == tieu_de_dau:
            return tb
    return None


def kiem(bao_cao, cl, dg, ss):
    try:
        doc = Document(bao_cao)
    except Exception as e:  # noqa: BLE001
        hong(f"Không mở được {bao_cao}: {e}")
        return
    dat("Mở được tệp Word")
    van = "\n".join(p.text for p in doc.paragraphs)
    for b in doc.tables:
        for r in b.rows:
            for c in r.cells:
                van += "\n" + chu_o(c)

    # 1. đủ mục (Heading 2)
    dau_muc = [p.text.strip() for p in doc.paragraphs if p.style.name == "Heading 2"]
    khong_ap = [m for m in cl["muc"] if B.la_khong_ap_dung(dg["muc"].get(m["ma"]))]
    ap_dung = [m for m in cl["muc"] if m not in khong_ap]
    can = [B.TIEU_DE[k] for k in ("tom_tat", "bang", "hoi", "tiep", "chua_kiem")]
    if khong_ap:
        can.insert(4, B.TIEU_DE["khong_ap_dung"])
    if ss:
        can.insert(2, B.TIEU_DE["dieu_sua"])
        if ss.get("so_ban", 3) == 3:
            can.insert(3, B.TIEU_DE["so_sanh"])
    thieu = [t for t in can if t not in dau_muc]
    thu_tu = [dau_muc.index(t) for t in can if t in dau_muc]
    if thieu:
        hong("Thiếu mục trong báo cáo: " + "; ".join(thieu))
    elif thu_tu != sorted(thu_tu):
        hong("Các mục không đúng thứ tự: " + " > ".join(dau_muc))
    else:
        dat(f"Đủ {len(can)} mục theo đúng thứ tự: " + ", ".join(can))
    if not any(p.style.name == "Heading 1" and "Báo cáo soát hợp đồng" in p.text for p in doc.paragraphs):
        hong("Thiếu tiêu đề lớn 'Báo cáo soát hợp đồng'")

    # 2. lưu ý không thay luật sư, phần luật chưa kiểm
    thieu_ln = [x for x in ("không phải tư vấn pháp lý", "không thay luật sư", "chưa được người có chuyên môn kiểm", "không viện dẫn số điều") if x not in van]
    if thieu_ln:
        hong("Thiếu lời nhắc: " + "; ".join(thieu_ln))
    else:
        dat("Có lời nhắc không phải tư vấn pháp lý, không thay luật sư, phần luật chưa được người có chuyên môn kiểm")

    # 3. bảng rủi ro: màu đúng mức
    tb = tim_bang(doc, ["STT", "Điểm cần xem", "Mức rủi ro", "Hợp đồng ghi gì", "Vì sao đáng lo", "Đề xuất"])
    muc_dg = dg["muc"]
    if tb is None:
        hong("Không thấy bảng rủi ro")
    else:
        mau_dung = {m: C.MAU_MUC[m].upper() for m in C.MUC}
        if len(set(mau_dung.values())) != 4:
            hong("Bốn mức rủi ro phải bốn màu khác nhau")
        thay, sai, lap = {}, [], []
        thu_tu_muc = []
        for r in tb.rows[1:]:
            c = r.cells
            ma_m = re.findall(r"\(([\w.-]+)\)", chu_o(c[1]))
            if not ma_m:
                sai.append("một dòng không có mã mục")
                continue
            ma = ma_m[-1]
            if ma in thay:
                lap.append(ma)
            muc = chu_o(c[2])
            thay[ma] = muc
            thu_tu_muc.append(C.MUC.index(muc) if muc in C.MUC else 99)
            kv = muc_dg.get(ma, {}).get("muc")
            if kv is None:
                sai.append(f"{ma}: không có trong danh-gia.json")
            elif muc != kv:
                sai.append(f"{ma}: báo cáo ghi mức '{muc}' nhưng đánh giá là '{kv}'")
            elif mau_nen(c[2]) != mau_dung.get(muc):
                sai.append(f"{ma}: mức {muc} tô màu {mau_nen(c[2])}, phải là {mau_dung.get(muc)}")
            if kv == "Cao":
                de_xuat = chu_o(c[5])
                if len(de_xuat.split()) < 3 or de_xuat.startswith("Chưa có đề xuất"):
                    sai.append(f"{ma}: mức Cao nhưng ô Đề xuất trống hoặc sơ sài")
        ma_cl = [m["ma"] for m in ap_dung]
        thieu_m = [m for m in ma_cl if m not in thay]
        thua_m = [m for m in thay if m not in ma_cl]
        if thua_m:
            sai.append("bảng có mục đã đánh dấu không áp dụng: " + ", ".join(thua_m[:3]))
        if thieu_m:
            sai.append("bảng thiếu mục: " + ", ".join(thieu_m[:5]))
        if lap:
            sai.append("mục lặp: " + ", ".join(lap))
        if len(tb.rows) - 1 != len(ma_cl):
            sai.append(f"bảng có {len(tb.rows) - 1} dòng, checklist có {len(ma_cl)} mục")
        if thu_tu_muc != sorted(thu_tu_muc):
            sai.append("các dòng chưa xếp từ mức Cao xuống Không có điều khoản")
        if sai:
            hong_nhieu("Bảng rủi ro", sai)
        else:
            dat(f"Bảng rủi ro: {len(ma_cl)} dòng, mức và màu ô đúng với đánh giá (đỏ, vàng, xanh, xám), xếp từ Cao xuống")

    # 4. bảng đếm ở phần tóm tắt
    tbd = tim_bang(doc, list(C.MUC))
    if tbd is None:
        hong("Không thấy bảng đếm số mục theo mức ở phần Tóm tắt")
    else:
        dem = {m: 0 for m in C.MUC}
        for m in ap_dung:
            dem[muc_dg[m["ma"]]["muc"]] += 1
        so = [chu_o(c) for c in tbd.rows[1].cells]
        sai = [f"{m}: ghi {s}, đúng {dem[m]}" for m, s in zip(C.MUC, so) if s != str(dem[m])]
        sai += [f"ô {m} sai màu" for m, c in zip(C.MUC, tbd.rows[0].cells) if mau_nen(c) != C.MAU_MUC[m].upper()]
        if sai:
            hong("Bảng đếm: " + " | ".join(sai))
        else:
            dat("Bảng đếm theo mức khớp đánh giá: " + ", ".join(f"{m} {dem[m]}" for m in C.MUC))

    # 4b. bảng rủi ro theo từng điều khách sửa: mỗi điều có thay đổi một dòng, đúng mức, đúng màu, xếp theo số điều tăng dần
    if ss:
        td = tim_bang(doc, ["Điều", "Nội dung điều khách sửa", "Mức rủi ro", "Khách đổi gì, ảnh hưởng gì", "Đề xuất"])
        can_d = [m for m in ss["muc"] if m["thay_doi"]]
        dieu_dg = dg.get("dieu") or {}
        if td is None:
            hong("Không thấy bảng 'Rủi ro theo từng điều khách sửa'")
        else:
            sai = []
            hang_d = td.rows[1:]
            cot0 = [chu_o(r.cells[0]) for r in hang_d]
            can0 = [m["nhan_ngan"] for m in can_d]
            for m in can_d:
                if m["nhan_ngan"] not in cot0:
                    sai.append(f"{m['nhan_ngan']} ({m['dieu'][:60]}): điều có thay đổi nhưng chưa được đánh giá rủi ro, bảng không có dòng")
            for r, x in zip(hang_d, cot0):
                m = next((mm for mm in can_d if mm["nhan_ngan"] == x), None)
                if m is None:
                    sai.append(f"dòng '{x}': không phải điều có thay đổi hoặc ghi sai số điều (cột đầu phải là số điều thật)")
                    continue
                kv = dieu_dg.get(m["khoa"], {}).get("muc")
                muc_o = chu_o(r.cells[2])
                if kv is None:
                    sai.append(f"{x}: không có trong danh-gia.json (mục dieu, khóa \"{m['khoa']}\")")
                elif muc_o != kv:
                    sai.append(f"{x}: báo cáo ghi mức '{muc_o}' nhưng đánh giá là '{kv}'")
                elif mau_nen(r.cells[2]) != C.MAU_MUC[muc_o].upper():
                    sai.append(f"{x}: mức {muc_o} tô sai màu")
            if [x for x in cot0 if x in can0] != [x for x in can0 if x in cot0]:
                sai.append("các dòng chưa xếp theo số điều tăng dần: " + ", ".join(cot0))
            if len(hang_d) != len(can_d):
                sai.append(f"bảng có {len(hang_d)} dòng, cần {len(can_d)} điều có thay đổi")
            if sai:
                hong_nhieu("Bảng rủi ro theo điều khách sửa", sai)
            else:
                dat(f"Bảng rủi ro theo điều khách sửa: đủ {len(can_d)} điều có thay đổi, cột đầu là số điều thật, xếp theo số điều tăng dần, mức và màu đúng")
        for m in can_d:
            if m["khoa"] not in dieu_dg:
                hong(f"danh-gia.json thiếu đánh giá cho {m['nhan_ngan']} (khóa \"{m['khoa']}\")")

    # 5. so sánh ba bản (mỗi điều một khối dòng: ô Điều, Nội dung, Diễn biến gộp dọc)
    if ss and ss.get("so_ban", 3) == 3:
        t3 = tim_bang(doc, ["Điều", "Nội dung điều", "Bản gốc", "Lần 1", "Lần 2", "Diễn biến"])
        doi = [m for m in ss["muc"] if m["thay_doi"]]
        if t3 is None:
            hong("Không thấy bảng so sánh ba bản")
        else:
            sai = []
            khoi = []   # mỗi phần tử: danh sách dòng của một mục
            for row in t3.rows[1:]:
                vm = row._tr.tc_lst[0].tcPr.find(qn("w:vMerge")) if row._tr.tc_lst[0].tcPr is not None else None
                tiep = vm is not None and vm.get(qn("w:val")) in (None, "continue")
                if tiep and khoi:
                    khoi[-1].append(row)
                else:
                    khoi.append([row])
            if len(khoi) != len(doi):
                sai.append(f"bảng có {len(khoi)} khối, cần {len(doi)} mục thay đổi")
            else:
                for m, rows in zip(doi, khoi):
                    dau = rows[0]
                    if chu_o(dau.cells[0]) != m["nhan_ngan"]:
                        sai.append(f"{m['nhan_ngan']} bị lệch thứ tự hoặc ghi sai số điều (ô đầu ghi '{chu_o(dau.cells[0])}')")
                        continue
                    can_mau = B.MAU_QUA_LAI if m["qua_lai"] else B.MAU_THAY_DOI
                    if mau_nen(dau.cells[5]) != can_mau:
                        sai.append(f"{m['nhan_ngan']}: ô Diễn biến sai màu")
                    if not chu_o(dau.cells[5]).startswith(m["nhan"]):
                        sai.append(f"{m['nhan_ngan']}: ô Diễn biến ghi '{chu_o(dau.cells[5])}'")
                    if not chu_o(dau.cells[1]).startswith((m["tieu_de_ngan"] or m["dieu"])[:40]):
                        sai.append(f"{m['nhan_ngan']}: ô Điều khoản ghi '{chu_o(dau.cells[1])[:50]}'")
                    n_dong = len(B.dong_hien_muc(ss, m))
                    if len(rows) != n_dong:
                        sai.append(f"{m['nhan_ngan']}: có {len(rows)} dòng, cần {n_dong}")
                    # cả ba phiên bản của điều đều nằm trong khối (đoạn nào có ở bản nào thì chữ phải có mặt)
                    for k, cot in ((0, 2), (1, 3), (2, 4)):
                        van = (m["ban_goc"], m["lan_1"], m["lan_2"])[k]
                        o = " ".join(chu_o(r.cells[cot]) for r in rows)
                        if van is None and not any(x in o for x in ("(không có)", "(bỏ)")):
                            sai.append(f"{m['nhan_ngan']}: cột phiên bản {k} phải ghi (không có)")
                        if van is not None:
                            if k == 0:
                                dau_van = van.split("\n")[0][:25]
                                if dau_van not in o:
                                    sai.append(f"{m['nhan_ngan']}: cột bản gốc thiếu chữ của điều")
                            elif not o.strip() or o.strip() in ("(không có)", "(bỏ)"):
                                sai.append(f"{m['nhan_ngan']}: cột phiên bản {k} để trống dù bản đó có điều này")
            ngang = [s for s in doc.sections if s.page_width > s.page_height]
            if not ngang:
                sai.append("không có trang ngang cho bảng ba bản")
            elif tong_cot(t3) > (ngang[0].page_width - ngang[0].left_margin - ngang[0].right_margin) / 635.0 + 30:
                sai.append("bảng ba bản tràn lề")
            qua_lai = sum(1 for m in doi if m["qua_lai"])
            n_tim = sum(1 for rows in khoi if mau_nen(rows[0].cells[5]) == B.MAU_QUA_LAI)
            if qua_lai != n_tim:
                sai.append(f"có {n_tim} khối tô tím, cần {qua_lai} (chỗ sửa rồi sửa lại)")
            if sai:
                hong_nhieu("Bảng ba bản", sai)
            else:
                dat(f"Bảng ba bản: {len(doi)} {ss.get('don_vi', 'đoạn')} thay đổi (mỗi điều một khối), {qua_lai} chỗ sửa rồi sửa lại tô tím, nằm trên trang ngang, không tràn lề")

    # 6. không tràn lề các bảng dọc
    s0 = doc.sections[0]
    rong = (s0.page_width - s0.left_margin - s0.right_margin) / 635.0
    tran = []
    for t in doc.tables:
        if [chu_o(c) for c in t.rows[0].cells][:2] == ["Điều", "Nội dung điều"]:
            continue
        if tong_cot(t) > rong + 30:
            tran.append(tong_cot(t))
    if tran:
        hong(f"Có bảng tràn lề dọc: rộng {tran[0]} so với vùng chữ {int(rong)}")
    else:
        dat("Các bảng trên trang dọc nằm trong vùng chữ, không tràn lề")

    # 7. câu hỏi mang đi hỏi. Chính: câu riêng của điều khách sửa mức Cao, Trung bình; câu riêng của điểm Cao, Trung bình; câu mẫu chỉ khi trợ lý chọn giữ.
    #    Phụ ("Câu hỏi thêm nếu cần"): mọi câu của điều hoặc điểm Thấp hay không có điều khoản, và câu mẫu không được chọn giữ.
    dong = [p for p in doc.paragraphs]
    i0 = next((i for i, p in enumerate(dong) if p.style.name == "Heading 2" and p.text.strip() == B.TIEU_DE["hoi"]), None)
    if i0 is None:
        hong("Không thấy phần câu hỏi")
    else:
        chinh, them, nhom, dang_them = [], [], [], False
        for p in dong[i0 + 1:]:
            if p.style.name == "Heading 2":
                break
            if p.style.name == "Heading 3" and p.text.strip() == B.TIEU_DE["hoi_them"]:
                dang_them = True
                continue
            if re.match(r"^\d+\.\s", p.text):
                (them if dang_them else chinh).append(p.text)
            elif p.text.startswith("Hỏi "):
                nhom.append(p.text)
        tat = chinh + them
        so_tt = [int(re.match(r"^(\d+)\.", x).group(1)) for x in tat]
        sai = []

        def cat80(h):
            return re.sub(r"^\d+\.\s*", "", h)[:80]

        def muc_cua(h):
            mm = re.search(r";\s*mức ([^)]+)\)\s*$", h)
            return mm.group(1).strip() if mm else ""
        if so_tt != list(range(1, len(tat) + 1)):
            sai.append("số thứ tự câu hỏi không liên tục từ 1")
        ch_dk, th_dk = B.cau_hoi_hai_phan(cl, dg, ss)
        can_ch = sum(len(qs) for _, qs in ch_dk)
        can_th = sum(len(qs) for _, qs in th_dk)
        if len(chinh) != can_ch:
            sai.append(f"danh sách chính có {len(chinh)} câu, cần {can_ch}")
        if len(them) != can_th:
            sai.append(f"mục 'Câu hỏi thêm nếu cần' có {len(them)} câu, cần {can_th}")
        if them and not any(p.style.name == "Heading 3" and p.text.strip() == B.TIEU_DE["hoi_them"] for p in dong):
            sai.append("thiếu tiêu đề 'Câu hỏi thêm nếu cần'")
        for h in chinh:
            if muc_cua(h) in ("Thấp", "Không có điều khoản"):
                sai.append(f"câu của điều hoặc điểm mức {muc_cua(h)} nằm ở danh sách chính, phải ở mục phụ: '{cat80(h)}'")
        chuan = [B.chuan_cau_hoi(re.sub(r"^\d+\.\s*", "", re.sub(r"\s+\(về: .*$", "", h))) for h in tat]
        trung = sorted({c for c in chuan if chuan.count(c) > 1})
        for c in trung:
            sai.append(f"câu hỏi trùng nhau: '{c[:80]}'")
        if any("quy định pháp luật" in h and "báo cáo này không tra luật" in h.lower() for h in tat):
            sai.append("còn câu mẫu chung về quy định pháp luật (ý đó đã có trong lời nhắc không thay luật sư)")
        for m in khong_ap:
            for h in tat:
                if "về: " + m["nhom"] in h:
                    sai.append(f"điểm '{m['nhom']}' ({m['ma']}) đã đánh dấu không áp dụng nhưng vẫn có câu hỏi: '{cat80(h)}'")
        co_rieng = []
        if ss:
            for m in ss["muc"]:
                d = (dg.get("dieu") or {}).get(m.get("khoa"))
                if not m["thay_doi"] or not d:
                    continue
                co_rieng += [B.chuan_cau_hoi(q) for q in d.get("cau_hoi") or []]
                if d["muc"] in ("Cao", "Trung bình") and not [q for q in d.get("cau_hoi") or [] if str(q).strip()]:
                    sai.append(f"{m['nhan_ngan']} (khóa \"{m['khoa']}\", mức {d['muc']}): chưa có câu hỏi riêng (cau_hoi) trong danh-gia.json, phải nêu số điều và số liệu")
                if d["muc"] in ("Cao", "Trung bình") and not any(f"về: điều khách sửa: {m['nhan_ngan']}" in h for h in chinh):
                    sai.append(f"{m['nhan_ngan']} (khóa \"{m['khoa']}\", mức {d['muc']}): điều khách sửa chưa có câu hỏi riêng trong danh sách chính")
        for m in ap_dung:
            d = muc_dg[m["ma"]]
            co_rieng += [B.chuan_cau_hoi(q) for q in d.get("cau_hoi") or []]
            if d["muc"] == "Cao" and not any("về: " + m["nhom"] in h for h in chinh):
                sai.append(f"{m['ma']} (mức Cao): chưa có câu hỏi nào trong danh sách chính ({m['nhom']})")
            if d["muc"] in ("Cao", "Trung bình") and not d.get("giu_cau_mau"):
                for q in m["hoi"]:
                    c = B.chuan_cau_hoi(q)
                    if c in [x for x in chuan[:len(chinh)]] and c not in co_rieng:
                        sai.append(f"{m['ma']}: câu mẫu '{q[:80]}' nằm ở danh sách chính dù trợ lý không chọn giữ (giu_cau_mau)")
        if not nhom:
            sai.append("câu hỏi chưa chia theo người cần hỏi")
        if sai:
            hong_nhieu("Danh sách câu hỏi", sai)
        else:
            dat(f"Câu hỏi: {len(chinh)} câu chính (điều khách sửa mức Cao, Trung bình có câu riêng; không câu mẫu chung) và {len(them)} câu thêm nếu cần, đánh số liên tục, không trùng, điểm không áp dụng không có câu hỏi")

    # 7b. điểm không áp dụng được liệt kê cuối báo cáo
    if khong_ap:
        i1 = next((i for i, p in enumerate(dong) if p.style.name == "Heading 2" and p.text.strip() == B.TIEU_DE["khong_ap_dung"]), None)
        if i1 is None:
            hong("Có điểm không áp dụng nhưng báo cáo không liệt kê")
        else:
            muc_ap = []
            for p in dong[i1 + 1:]:
                if p.style.name == "Heading 2":
                    break
                muc_ap.append(p.text)
            thieu_ap = [m["nhom"] for m in khong_ap if not any(m["nhom"] in t and str(dg["muc"][m["ma"]]["ly_do"]).strip()[:20] in t for t in muc_ap)]
            if thieu_ap:
                hong("Phần 'Điểm không áp dụng' thiếu: " + ", ".join(thieu_ap[:3]))
            else:
                dat(f"Liệt kê {len(khong_ap)} điểm không áp dụng kèm lý do")

    # 8. không viện dẫn số điều, số luật trong phần máy và AI viết; không còn giữ chỗ
    xau = []
    for p in doc.paragraphs:
        if B.RE_VIEN_DAN.search(p.text):
            xau.append(p.text[:50])
    if tb is not None:
        for r in tb.rows[1:]:
            for k in (4, 5):
                if B.RE_VIEN_DAN.search(chu_o(r.cells[k])):
                    xau.append(chu_o(r.cells[k])[:50])
    if xau:
        hong("Có viện dẫn số điều hoặc số luật: " + " || ".join(xau[:2]))
    else:
        dat("Không có viện dẫn số điều, số luật trong phần đánh giá, đề xuất và câu hỏi")
    if re.search(r"<<|>>|\bTODO\b|\[điền", van, re.I):
        hong("Còn chỗ giữ chỗ chưa điền")
    else:
        dat("Không còn chỗ giữ chỗ chưa điền")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bao-cao", required=True)
    ap.add_argument("--checklist", required=True)
    ap.add_argument("--danh-gia", required=True)
    ap.add_argument("--so-sanh-3")
    a = ap.parse_args()
    for t in (a.bao_cao, a.checklist, a.danh_gia) + ((a.so_sanh_3,) if a.so_sanh_3 else ()):
        if not Path(t).is_file():
            print(f"LỖI: không thấy {t}")
            print(f"KET QUA: KHONG DAT - không thấy {t}")
            sys.exit(2)
    cl, dg = C.doc_json(a.checklist), C.doc_json(a.danh_gia)
    ss = C.doc_json(a.so_sanh_3) if a.so_sanh_3 else None
    kiem(a.bao_cao, cl, dg, ss)
    ket = "KET QUA: DAT" if not LOI else f"KET QUA: KHONG DAT - {len(LOI)} lỗi, mỗi lỗi một dòng [LỖI] trong khối trên"
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    for d in DONG:
        print(d)
    print(ket)
    print("=== HẾT KHỐI DÁN ===")
    if LOI:
        sys.exit(1)


if __name__ == "__main__":
    main()
