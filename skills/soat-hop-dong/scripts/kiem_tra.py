# -*- coding: utf-8 -*-
"""Kiểm tra tất định kết quả soát hợp đồng. Dòng cuối: 'KET QUA: DAT' hoặc 'KET QUA: KHONG DAT - lý do'.

  python scripts/kiem_tra.py --goc ban-minh-gui.docx --khach ban-khach-sua.docx --ra ket-qua
Kiểm: (1) so-sanh.json khớp phép so sánh tính lại và không bỏ sót chỗ nào, (2) báo cáo so sánh Word không tràn,
(3) báo cáo rủi ro đủ 8 nhóm, có lời nhắc không phải tư vấn pháp lý, điều luật nào cũng có link nguồn chính thức.
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import urlparse

import _chung  # noqa: F401
from docx import Document
from docx.oxml.ns import qn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from so_sanh import chuan, doc_hop_dong, so_sanh_hai_file  # noqa: E402

LOI, CANH_BAO = [], []
NHOM = ["Phạt và bồi thường", "Giảm trừ tiền theo từng đầu việc", "Số kỳ vọng, KPI, cam kết kết quả",
        "Điều kiện nghiệm thu và thanh toán", "Thời hạn, gia hạn, chấm dứt", "Sở hữu kết quả", "Bảo mật",
        "Luật áp dụng và nơi giải quyết tranh chấp"]
MUC_RUI_RO = ("cao", "trung bình", "thấp", "không có điều khoản")
LUAT = re.compile(r"(Bộ luật|Luật|Nghị định|Thông tư|Nghị quyết|Pháp lệnh)[^.\n]{0,90}?\bĐiều\s+\d+|\bĐiều\s+\d+[^.\n]{0,50}?(Bộ luật|Luật|Nghị định|Thông tư|Nghị quyết|Pháp lệnh)")


def dat(m):
    print("[ĐẠT] " + m)


def hong(m):
    print("[LỖI] " + m)
    LOI.append(m)


def cb(m):
    print("[CHÚ Ý] " + m)
    CANH_BAO.append(m)


def tap_chu(path):
    khoi, _ = doc_hop_dong(path)
    ps, cells = [], []
    for b in khoi:
        if b["kieu"] == "p":
            ps.append(b["text"])
        else:
            for r in b["rows"]:
                for c in r:
                    if c:
                        cells.append(c)
    return ps, cells


def host_chinh_thuc(url):
    h = (urlparse(url).hostname or "").lower()
    chinh_thuc = ("gov.vn", "vbpl.vn", "chinhphu.vn", "quochoi.vn")
    return any(h == d or h.endswith("." + d) for d in chinh_thuc)


def kiem_so_sanh(goc, khach, ra):
    p = os.path.join(ra, "so-sanh.json")
    if not os.path.exists(p):
        hong("Thiếu so-sanh.json (chưa chạy so_sanh.py)")
        return None
    js = json.load(open(p, encoding="utf-8-sig"))
    items, _, _, _, _ = so_sanh_hai_file(goc, khach)
    if len(items) != js["tong"] or len(items) != len(js["items"]):
        hong(f"so-sanh.json có {js['tong']} chỗ nhưng tính lại ra {len(items)} chỗ (file bị sửa hoặc so sánh sai bản)")
    else:
        sai = [i["id"] for i, j in zip(items, js["items"]) if (i["loai"], i["ban_goc"], i["ban_khach"]) != (j["loai"], j["ban_goc"], j["ban_khach"])]
        if sai:
            hong(f"so-sanh.json lệch với phép so sánh tính lại ở các chỗ số {sai[:5]}")
        else:
            dat(f"so-sanh.json khớp phép so sánh tính lại ({len(items)} chỗ)")
    # kiểm không bỏ sót, cách làm độc lập: đoạn nào chỉ có ở một bên phải nằm trong báo cáo
    pa, ca = tap_chu(goc)
    pb, cb_ = tap_chu(khach)
    van_goc = " ¦ ".join(chuan(i["ban_goc"]) for i in js["items"])
    van_khach = " ¦ ".join(chuan(i["ban_khach"]) for i in js["items"])
    thieu = []
    sb = set(chuan(x) for x in pb)
    sa = set(chuan(x) for x in pa)
    for x in pa:
        if chuan(x) not in sb and chuan(x) not in van_goc:
            thieu.append("gốc: " + x[:40])
    for x in pb:
        if chuan(x) not in sa and chuan(x) not in van_khach:
            thieu.append("khách: " + x[:40])
    csb = set(chuan(x) for x in cb_)
    csa = set(chuan(x) for x in ca)
    for x in ca:
        if chuan(x) not in csb and chuan(x) not in van_goc:
            thieu.append("ô bảng gốc: " + x[:30])
    for x in cb_:
        if chuan(x) not in csa and chuan(x) not in van_khach:
            thieu.append("ô bảng khách: " + x[:30])
    if thieu:
        hong(f"Báo cáo so sánh bỏ sót {len(thieu)} chỗ khác nhau: " + " || ".join(thieu[:4]))
    else:
        dat("Mọi đoạn và ô bảng chỉ có ở một bên đều có trong báo cáo so sánh")
    return js


def kiem_docx_bao_cao(ra, js):
    p = os.path.join(ra, "bao-cao-so-sanh.docx")
    if not os.path.exists(p):
        hong("Thiếu bao-cao-so-sanh.docx")
        return
    try:
        d = Document(p)
    except Exception as e:  # noqa: BLE001
        hong(f"Không mở được bao-cao-so-sanh.docx: {e}")
        return
    if not d.tables:
        if js and js["tong"] == 0:
            dat("Hai bản giống nhau nên báo cáo không có bảng")
        else:
            hong("Báo cáo so sánh Word không có bảng")
        return
    t = d.tables[0]
    if js and len(t.rows) != js["tong"] + 1:
        hong(f"Bảng báo cáo có {len(t.rows)} dòng, cần {js['tong'] + 1} (tiêu đề + từng chỗ)")
    else:
        dat("Bảng báo cáo Word đủ số dòng, mỗi chỗ khác nhau một dòng")
    s = d.sections[0]
    rong = (s.page_width - s.left_margin - s.right_margin) / 635.0
    tong = sum(int(g.get(qn("w:w"), "0")) for g in t._tbl.tblGrid.findall(qn("w:gridCol")))
    (hong if tong > rong + 30 else dat)(f"Bảng báo cáo {'tràn lề' if tong > rong + 30 else 'nằm trong vùng chữ, không tràn'}")


def kiem_rui_ro(ra, js, ten_md):
    p = os.path.join(ra, ten_md)
    if not os.path.exists(p):
        hong(f"Thiếu {ten_md} (báo cáo soát rủi ro AI phải viết theo assets/mau-bao-cao-rui-ro.md)")
        return
    van = open(p, encoding="utf-8-sig").read()
    if re.search(r"<<|>>|\{\{|\[\s*(điền|nhập)|\bTODO\b|lorem", van, flags=re.I):
        hong("Báo cáo rủi ro còn chỗ chưa điền (<<...>>, [điền...])")
    else:
        dat("Báo cáo rủi ro không còn chỗ giữ chỗ chưa điền")
    if re.search(r"không phải (là )?tư vấn pháp lý", van, flags=re.I) and re.search(r"luật sư", van, flags=re.I):
        dat("Có nhắc: không phải tư vấn pháp lý, việc lớn hỏi luật sư")
    else:
        hong("Thiếu lời nhắc 'không phải tư vấn pháp lý' và 'hỏi luật sư'")
    if js is not None:
        m = re.search(r"Tổng số chỗ khác nhau:\s*(\d+)", van)
        if not m:
            hong("Báo cáo rủi ro thiếu dòng 'Tổng số chỗ khác nhau: N'")
        elif int(m.group(1)) != js["tong"]:
            hong(f"Báo cáo ghi {m.group(1)} chỗ khác nhau nhưng so-sanh.json có {js['tong']}")
        else:
            dat(f"Số chỗ khác nhau ghi trong báo cáo khớp so-sanh.json ({js['tong']})")
    # 8 nhóm
    parts = re.split(r"(?m)^##\s+", van)
    muc = {}
    for ph in parts[1:]:
        tieu = ph.split("\n", 1)[0].strip()
        muc[tieu] = ph
    thieu_nhom, loi_nhom = [], []
    for i, ten in enumerate(NHOM, start=1):
        key = next((k for k in muc if re.match(rf"{i}\.\s*", k) and chuan(ten).lower()[:12] in chuan(k).lower()), None)
        if key is None:
            thieu_nhom.append(f"{i}. {ten}")
            continue
        nd = muc[key]
        m = re.search(r"Mức rủi ro:\s*(.+)", nd)
        if not m or not any(x in m.group(1).strip().lower() for x in MUC_RUI_RO):
            loi_nhom.append(f"{i} thiếu 'Mức rủi ro' hợp lệ (Cao/Trung bình/Thấp/Không có điều khoản)")
        elif len(nd.strip()) < 80:
            loi_nhom.append(f"{i} quá sơ sài")
        elif "cao" in m.group(1).strip().lower().split()[:1] and not re.search(r"Đề xuất:\s*\S+(?:\s+\S+){2,}", nd):
            loi_nhom.append(f"{i} rủi ro Cao nhưng chưa có 'Đề xuất'")
    if thieu_nhom:
        hong("Thiếu nhóm trong báo cáo: " + "; ".join(thieu_nhom))
    if loi_nhom:
        hong("Nhóm chưa đạt: " + "; ".join(loi_nhom))
    if not thieu_nhom and not loi_nhom:
        dat("Đủ 8 nhóm, nhóm nào cũng có mức rủi ro và nội dung")
    # điều luật phải có link chính thức
    dong = van.split("\n")
    xau = []
    for k, l in enumerate(dong):
        if LUAT.search(l):
            vung = " ".join(dong[k:k + 2])
            urls = re.findall(r"https?://[^\s)>\]]+", vung)
            if not urls:
                xau.append(l.strip()[:70] + "  -> thiếu link")
            elif not any(host_chinh_thuc(u) for u in urls):
                xau.append(l.strip()[:70] + "  -> link không phải trang chính thức (.gov.vn, vbpl.vn, chinhphu.vn, quochoi.vn)")
    if xau:
        hong("Nêu điều luật mà chưa kèm link nguồn chính thức: " + " || ".join(xau[:3]))
    else:
        dat("Không có điều luật nào thiếu link nguồn chính thức")
    if LUAT.search(van) and not re.search(r"tự kiểm tra", van, flags=re.I):
        hong("Có nêu điều luật nhưng thiếu câu nhắc người dùng tự kiểm tra link")
    elif not LUAT.search(van):
        print("(Báo cáo không nêu số điều luật nào, nên không cần link)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--goc", required=True)
    ap.add_argument("--khach", required=True)
    ap.add_argument("--ra", default="ket-qua")
    ap.add_argument("--bao-cao-rui-ro", default="bao-cao-rui-ro.md", help="tên file báo cáo rủi ro trong thư mục --ra")
    a = ap.parse_args()
    print("Kiểm tra thư mục:", a.ra)
    js = kiem_so_sanh(a.goc, a.khach, a.ra)
    kiem_docx_bao_cao(a.ra, js)
    kiem_rui_ro(a.ra, js, a.bao_cao_rui_ro)
    if LOI:
        print(f"KET QUA: KHONG DAT - {len(LOI)} lỗi: " + " | ".join(l[:100] for l in LOI[:3]))
        sys.exit(1)
    print("KET QUA: DAT" + (f" - còn {len(CANH_BAO)} chú ý" if CANH_BAO else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
