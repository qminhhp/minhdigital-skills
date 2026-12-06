# -*- coding: utf-8 -*-
"""Quét bản hợp đồng theo 8 nhóm rủi ro bằng từ khóa, đánh dấu chỗ khách mới thêm/sửa/bỏ. Đây chỉ là bước lọc,
việc đánh giá mức rủi ro do người đọc/AI làm tiếp theo mẫu trong assets/mau-bao-cao-rui-ro.md.

  python scripts/soat_rui_ro.py --khach ban-khach-sua.docx --so-sanh ket-qua/so-sanh.json --ra ket-qua
  (nếu chỉ có một bản hợp đồng thì bỏ --so-sanh)
"""
import argparse
import json
import os
import re
import sys

import _chung  # noqa: F401
from so_sanh import TIEU_DE_RE, chuan, doc_hop_dong

NHOM = [
    {"ma": "phat-boi-thuong", "ten": "Phạt và bồi thường",
     "re": r"phạt|bồi thường|bồi hoàn|thiệt hại|vi phạm|lãi chậm|lãi suất|tiền phạt|khắc phục",
     "hoi": ["Ai phạt ai: một bên hay cả hai bên có nghĩa vụ chịu phạt như nhau?",
             "Mức phạt tính theo cái gì (giá trị hợp đồng, phần vi phạm, mỗi ngày chậm) và có trần tối đa không?",
             "Bồi thường toàn bộ thiệt hại hay có giới hạn? Có phải chứng minh thiệt hại không?",
             "Phạt và bồi thường có cộng dồn với nhau không?"]},
    {"ma": "giam-tru", "ten": "Giảm trừ tiền theo từng đầu việc",
     "re": r"giảm trừ|khấu trừ|trừ (vào|tiền|phí|thanh toán)|giảm\s+\d+\s*%|chiết khấu|giảm giá|hoàn (lại )?(tiền|phí)",
     "hoi": ["Có cơ chế trừ tiền khi một hạng mục chưa đạt/chậm không? Trừ theo hạng mục hay trên tổng hợp đồng?",
             "Tiêu chí 'chưa đạt' có đo được rõ ràng không, ai là người xác nhận?",
             "Có trần giảm trừ tối đa không? Có cho sửa/làm lại trước khi trừ không?"]},
    {"ma": "ky-vong-kpi", "ten": "Số kỳ vọng, KPI, cam kết kết quả",
     "re": r"kpi|cam kết|đảm bảo|bảo đảm|top\s*\d+|thứ hạng|vị trí|traffic|lưu lượng|lượt (truy cập|xem|tiếp cận)|doanh (số|thu)|tăng trưởng|tối thiểu\s+\d|chỉ tiêu|kỳ vọng|không cam kết",
     "hoi": ["Hợp đồng có ghi số kỳ vọng/KPI nào không (thứ hạng, lượt truy cập, doanh số, số khách...)? Ghi ở đoạn nào?",
             "Số đó có bị đọc thành cam kết bắt buộc không? Nếu không đạt thì hậu quả là gì (phạt, trừ tiền, chấm dứt)?",
             "Nên chuyển số kỳ vọng sang báo giá/kế hoạch; hợp đồng chỉ ghi hạng mục, khối lượng công việc và câu không cam kết kết quả.",
             "Có câu nói rõ không cam kết kết quả cụ thể không? Khách có xóa câu đó không?"]},
    {"ma": "nghiem-thu-thanh-toan", "ten": "Điều kiện nghiệm thu và thanh toán",
     "re": r"nghiệm thu|thanh toán|tạm ứng|hóa đơn|hoá đơn|công nợ|chuyển khoản|đợt\s*\d|ngày làm việc|trong vòng\s*\d+\s*ngày",
     "hoi": ["Nghiệm thu theo tiêu chí nào, trong bao lâu, im lặng có coi là đã nghiệm thu không?",
             "Thanh toán mấy đợt, mốc nào, hạn bao nhiêu ngày, tính từ khi nào (ký, nghiệm thu, nhận hóa đơn)?",
             "Có điều kiện phụ nào đặt ra trước khi trả tiền không (biên bản, hóa đơn hợp lệ, bản gốc...)?"]},
    {"ma": "thoi-han", "ten": "Thời hạn, gia hạn, chấm dứt",
     "re": r"thời hạn|hiệu lực|gia hạn|tự động|chấm dứt|đơn phương|thanh lý|hủy hợp đồng|huỷ hợp đồng",
     "hoi": ["Hợp đồng kéo dài bao lâu, có tự động gia hạn không, ai được từ chối gia hạn và bằng cách nào?",
             "Ai được đơn phương chấm dứt, phải báo trước bao lâu, có phải bồi thường không?",
             "Điều kiện chấm dứt hai bên có ngang nhau không?"]},
    {"ma": "so-huu", "ten": "Sở hữu kết quả",
     "re": r"sở hữu|bản quyền|quyền tác giả|sở hữu trí tuệ|chuyển giao|quyền sử dụng",
     "hoi": ["Sản phẩm thuộc về ai, từ lúc nào (khi tạo ra hay sau khi trả đủ tiền)?",
             "Bên làm có được giữ/dùng lại sản phẩm (hồ sơ năng lực, công cụ riêng) không?",
             "Nếu hợp đồng chấm dứt giữa chừng thì phần đã làm thuộc về ai?"]},
    {"ma": "bao-mat", "ten": "Bảo mật",
     "re": r"bảo mật|giữ bí mật|bí mật|thông tin mật|không (được )?tiết lộ",
     "hoi": ["Nghĩa vụ bảo mật một chiều hay hai chiều? Kéo dài bao lâu sau khi hợp đồng kết thúc?",
             "Thông tin nào được coi là mật, có ngoại lệ (đã công khai, theo yêu cầu cơ quan nhà nước) không?"]},
    {"ma": "luat-tranh-chap", "ten": "Luật áp dụng và nơi giải quyết tranh chấp",
     "re": r"luật áp dụng|pháp luật|tranh chấp|tòa án|toà án|trọng tài|thương lượng|hòa giải",
     "hoi": ["Luật nước nào điều chỉnh? Giải quyết bằng thương lượng, hòa giải, trọng tài hay tòa án?",
             "Nơi giải quyết nghiêng về trụ sở bên nào, có gây bất tiện/tốn kém cho mình không?"]},
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--khach", required=True, help="bản hợp đồng cần soát (thường là bản khách sửa)")
    ap.add_argument("--so-sanh", help="so-sanh.json do so_sanh.py tạo")
    ap.add_argument("--ra", default="ket-qua")
    a = ap.parse_args()
    khoi, _ = doc_hop_dong(a.khach)
    dong = []
    for b in khoi:
        if b["kieu"] == "p":
            if TIEU_DE_RE.match(b["text"]) and len(b["text"].split()) <= 14:
                continue  # dòng tiêu đề điều khoản, không phải nội dung
            dong.append((b["text"], b["ngu_canh"]))
        else:
            for r in b["rows"]:
                t = " | ".join(c for c in r if c)
                if t:
                    dong.append((t, f"{b['ngu_canh']} - Bảng {b['bang_so']}"))
    them = {}
    bi_bo = []
    if a.so_sanh:
        js = json.load(open(a.so_sanh, encoding="utf-8-sig"))
        for it in js["items"]:
            if it["loai"] in ("them", "doi"):
                # chỉ lấy văn bản bản khách để đối chiếu
                them[chuan(it["ban_khach"])] = (it["loai"], it["id"])
            if it["loai"] in ("bot", "doi"):
                bi_bo.append(it)
    ket = []
    for g in NHOM:
        rx = re.compile(g["re"], re.I)
        hits = []
        for text, ctx in dong:
            if rx.search(text):
                st = "khong-doi"
                ref = None
                for k, (loai, idd) in them.items():
                    if k and (k == chuan(text) or chuan(text) in k or (len(k) > 20 and k in chuan(text))):
                        st = "moi" if loai == "them" else "da-sua"
                        ref = idd
                        break
                hits.append({"vi_tri": ctx, "trang_thai": st, "so_sanh_id": ref, "doan": text[:400]})
        hits.sort(key=lambda h: 0 if h["trang_thai"] != "khong-doi" else 1)
        bo = []
        for it in bi_bo:
            if rx.search(it["ban_goc"]) and it["loai"] == "bot":
                bo.append({"so_sanh_id": it["id"], "vi_tri": it["vi_tri"], "doan_bi_bo": it["ban_goc"][:400]})
        ket.append({"ma": g["ma"], "ten": g["ten"], "co_dieu_khoan": bool(hits), "so_cho": len(hits), "cho_tim_thay": hits[:15],
                    "bi_khach_bo_so_voi_ban_goc": bo, "cau_hoi_phai_tra_loi": g["hoi"]})
    os.makedirs(a.ra, exist_ok=True)
    json.dump({"khach": os.path.basename(a.khach), "nhom": ket}, open(os.path.join(a.ra, "rui-ro-tu-khoa.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    L = ["# Kết quả quét từ khóa theo 8 nhóm rủi ro", "",
         "Đây chỉ là bước lọc bằng từ khóa. Chưa phải đánh giá. Người/AI phải đọc từng chỗ rồi điền báo cáo theo mẫu.", ""]
    for i, g in enumerate(ket, start=1):
        L.append(f"## {i}. {g['ten']}")
        L.append("Có điều khoản liên quan: " + ("CÓ" if g["co_dieu_khoan"] else "KHÔNG THẤY (hãy xem có bị thiếu không)") + f" ({g['so_cho']} chỗ)")
        for h in g["cho_tim_thay"]:
            nhan = {"moi": "[KHÁCH MỚI THÊM]", "da-sua": "[KHÁCH ĐÃ SỬA]", "khong-doi": ""}[h["trang_thai"]]
            L.append(f"- {nhan} ({h['vi_tri']}) {h['doan']}")
        for b in g["bi_khach_bo_so_voi_ban_goc"]:
            L.append(f"- [KHÁCH ĐÃ BỎ, so sánh số {b['so_sanh_id']}] {b['doan_bi_bo']}")
        L.append("Câu hỏi phải trả lời:")
        L += [f"  * {q}" for q in g["cau_hoi_phai_tra_loi"]]
        L.append("")
    open(os.path.join(a.ra, "rui-ro-tu-khoa.md"), "w", encoding="utf-8").write("\n".join(L))
    for g in ket:
        print(f"{g['ten']}: {g['so_cho']} chỗ" + ("" if g["co_dieu_khoan"] else " (KHÔNG THẤY điều khoản)")
              + (f", khách bỏ {len(g['bi_khach_bo_so_voi_ban_goc'])} chỗ" if g["bi_khach_bo_so_voi_ban_goc"] else ""))
    print("FILE RA:", os.path.join(a.ra, "rui-ro-tu-khoa.md"), "|", os.path.join(a.ra, "rui-ro-tu-khoa.json"))


if __name__ == "__main__":
    main()
