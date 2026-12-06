# -*- coding: utf-8 -*-
"""Bộ kiểm của skill contract-review. Chạy: python kiem/kiem.py   (Mac: python3)

Chạy THẬT từng tính năng trên dữ liệu trong vi-du/, ghi kết quả ra thư mục tạm, rồi mở kết quả ra kiểm nội dung.
Tùy chọn: --json <tệp> ghi kết quả từng mã; --giu giữ thư mục tạm.

Về ảnh quét (P5): máy KHÔNG đọc chữ trong ảnh. Bộ kiểm chạy bước xuất ảnh, kiểm đủ trang, kiểm số khớp chữ, lập bảng đối chiếu
và đưa bản chép (vi-du/ban-chep-dich-vu-quet.txt, do trợ lý AI đọc ảnh mẫu rồi gõ lại) qua hệ thống. Bộ kiểm không tự đọc ảnh.
"""
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.dont_write_bytecode = True

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SCRIPTS = GOC / "scripts"
VIDU = GOC / "vi-du"
MAU = GOC / "mau" / "checklist"
sys.path.insert(0, str(SCRIPTS))

ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
HE = {"win32": "Windows", "darwin": "Mac"}.get(sys.platform, platform.system())
TMP = None


def chay(script, *args, timeout=240):
    lenh = [sys.executable, "-B", str(SCRIPTS / script)] + [str(a) for a in args]
    r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=ENV, cwd=str(TMP))
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def cuoi(out):
    d = [x for x in out.strip().splitlines() if x.strip()]
    return d[-1] if d else ""


def can(dk, msg):
    if not dk:
        raise AssertionError(msg)


def doc_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


# ---------------------------------------------------------------- P1: checklist 6 loại
LOAI_MAU = [
    ("dich-vu", "dich-vu-khach-sua-2.docx", {
        "dich-vu.so-huu-san-pham": "co-dau-hieu-xau", "dich-vu.cham-dut-dich-vu": "co-dau-hieu-xau",
        "dich-vu.phat-boi-thuong": "co-nhac-den", "dich-vu.giam-tru-tien": "khong-thay", "dich-vu.viec-phat-sinh": "khong-thay",
        "chung.bat-kha-khang": "khong-thay", "chung.tranh-chap": "co-dau-hieu-xau"}),
    ("mua-ban", "mua-ban-mau.docx", {
        "mua-ban-hang-hoa.huy-don-coc": "co-dau-hieu-xau", "mua-ban-hang-hoa.kiem-hang-khieu-nai": "co-dau-hieu-xau",
        "mua-ban-hang-hoa.phat-cham": "co-dau-hieu-xau", "mua-ban-hang-hoa.gia-thanh-toan": "co-dau-hieu-xau",
        "mua-ban-hang-hoa.doi-tra-bao-hanh": "khong-thay"}),
    ("thue-nha", "thue-nha-mau.docx", {
        "thue-nha-van-phong.tien-coc": "co-dau-hieu-xau", "thue-nha-van-phong.tra-nha-som": "co-dau-hieu-xau",
        "thue-nha-van-phong.quyen-vao-nha": "co-dau-hieu-xau", "thue-nha-van-phong.gia-thue-tang-gia": "co-dau-hieu-xau",
        "thue-nha-van-phong.cai-tao-bien-hieu": "khong-thay"}),
    ("lao-dong", "lao-dong-mau.docx", {
        "lao-dong.ky-luat-boi-thuong": "co-dau-hieu-xau", "lao-dong.dao-tao-hoan-phi": "co-dau-hieu-xau",
        "lao-dong.nghi-viec-bao-truoc": "co-dau-hieu-xau", "lao-dong.bao-hiem-thue": "khong-thay"}),
    ("dai-ly", "dai-ly-mau.docx", {
        "dai-ly-phan-phoi.chi-tieu-doanh-so": "co-dau-hieu-xau", "dai-ly-phan-phoi.cham-dut-hang-ton": "co-dau-hieu-xau",
        "dai-ly-phan-phoi.chiet-khau-hoa-hong": "co-dau-hieu-xau", "dai-ly-phan-phoi.hang-ton-doi-tra": "khong-thay"}),
    ("thi-cong", "thi-cong-mau.docx", {
        "thi-cong.phat-cham-tien-do": "co-dau-hieu-xau", "thi-cong.phat-sinh-thay-doi": "co-dau-hieu-xau",
        "thi-cong.nghiem-thu": "co-dau-hieu-xau", "thi-cong.tam-ung-giu-lai": "co-dau-hieu-xau"}),
]
RE_LUAT = re.compile(r"\bĐiều\s+\d|\d+/\d{4}(/|\b)|Bộ luật|Nghị định|Thông tư|Nghị quyết|\bLuật\s+[A-ZĐ]")


def test_p1():
    code, out = chay("checklist_hd.py", "--cac-loai")
    can(code == 0, "--cac-loai lỗi: " + cuoi(out))
    ds = sorted(MAU.glob("*.json"))
    loai = [p for p in ds if p.stem != "chung"]
    can(len(loai) == 6, f"cần đúng 6 loại, có {len(loai)}")
    tat_ca = {}
    for p in loai:
        j = doc_json(p)
        can(len(j["muc"]) >= 12, f"{p.stem}: chỉ {len(j['muc'])} mục riêng, cần ít nhất 12")
        can(p.stem in out, f"--cac-loai không in {p.stem}")
        ma = [m["ma"] for m in j["muc"]]
        can(len(set(ma)) == len(ma), f"{p.stem}: mã mục trùng")
        for m in j["muc"]:
            for k in ("nhom", "diem", "vi_sao", "tu_khoa", "thieu_la", "hoi", "ai_hoi"):
                can(m.get(k), f"{p.stem}.{m['ma']}: thiếu {k}")
            can(m["thieu_la"] in ("cao", "trung-binh", "thap"), f"{p.stem}.{m['ma']}: thieu_la lạ")
            re.compile(m["tu_khoa"])
            for d in m.get("co_do", []):
                re.compile(d["re"])
            text = " ".join([m["diem"], m["vi_sao"], " ".join(m["hoi"])] + [d["ghi_chu"] for d in m.get("co_do", [])])
            kl = RE_LUAT.search(text)
            can(kl is None, f"{p.stem}.{m['ma']}: có viện dẫn số điều hoặc số luật: {kl.group(0) if kl else ''}")
            can(m["diem"] not in tat_ca, f"điểm cần xem của {p.stem}.{m['ma']} chép lại từ {tat_ca.get(m['diem'])}")
            tat_ca[m["diem"]] = f"{p.stem}.{m['ma']}"
    ch = doc_json(MAU / "chung.json")
    can(len(ch["muc"]) == 6, "phần chung cần 6 mục")
    # chạy thật trên 6 hợp đồng mẫu
    for ten, tep, ky_vong in LOAI_MAU:
        ra = TMP / "p1" / ten
        code, out = chay("checklist_hd.py", "--loai", ten, "--hop-dong", VIDU / tep, "--ben-minh", "Bên B", "--ra", ra)
        can(code == 0, f"{ten}: checklist lỗi: {cuoi(out)}")
        js = list(ra.glob("checklist-*.json"))
        can(len(js) == 1, f"{ten}: không ra checklist")
        kq = doc_json(js[0])
        can(kq["so_muc"] == len(kq["muc"]) >= 18, f"{ten}: số mục {kq['so_muc']}")
        tt = {m["ma"]: m["trang_thai"] for m in kq["muc"]}
        for ma, ky in ky_vong.items():
            can(tt.get(ma) == ky, f"{ten}: {ma} máy báo '{tt.get(ma)}', đáng ra '{ky}'")
        can(any(m["cho_thay"] for m in kq["muc"]), f"{ten}: không mục nào tìm thấy chỗ trong hợp đồng")
        md = (ra / js[0].name.replace(".json", ".md")).read_text(encoding="utf-8")
        can("Máy chỉ lọc" in md and "không viện dẫn số điều" in md, f"{ten}: checklist.md thiếu lời nhắc")
        mau = doc_json(next(ra.glob("danh-gia-mau-*.json")))
        can(len(mau["muc"]) == kq["so_muc"] and all(v["muc"] == "" for v in mau["muc"].values()), f"{ten}: danh-gia-mau phải để trống mức")
    # loại lạ thì dừng và nói rõ
    code, out = chay("checklist_hd.py", "--loai", "xe-co", "--hop-dong", VIDU / "mua-ban-mau.docx", "--ra", TMP / "p1" / "x")
    can(code == 2 and "Các loại có sẵn" in out, "loại lạ không bị chặn")


# ---------------------------------------------------------------- P2: so ba bản
def hang_theo_dau(kq, dau):
    for r in kq["hang"]:
        for k in ("ban_goc", "lan_1", "lan_2"):
            if r[k] and r[k].startswith(dau):
                return r
    return None


MAU_KY_VONG = [
    ("1.1.", "giu"), ("2.2.", "sua-hai-lan"), ("2.3.", "sua-hai-lan"), ("3.2.", "sua-roi-tra-ve"),
    ("4.1.", "sua-hai-lan"), ("4.2.", "bo-roi-khoi-phuc"), ("5.1.", "bo-roi-khoi-phuc"), ("5.3.", "them-roi-bo"),
    ("5.2.", "giu"), ("6.1.", "sua-hai-lan"), ("6.2.", "doi-lan-1"), ("Quyền sở hữu sản phẩm thuộc", "doi-lan-1"),
    ("Hai bên cùng giữ bí mật", "doi-lan-1"), ("Hai bên thương lượng", "doi-lan-1"),
    ("Bài viết nội dung |", "doi-lan-1"), ("Bài đăng mạng xã hội |", "doi-lan-2"), ("Cộng mỗi tháng", "sua-hai-lan"),
    ("Điều 11. Giao thầu phụ", "them-lan-2"), ("Bên B không được giao việc cho thầu phụ", "them-lan-2"),
]


def ketqua(out):
    """Dòng KET QUA: của một lệnh kiểm (nằm trong khối dán, không còn là dòng cuối)."""
    return next((x for x in out.splitlines() if x.startswith("KET QUA:")), cuoi(out))


def so_ba(v0, v1, v2, ra):
    code, out = chay("so_sanh_3_ban.py", "--v0", v0, "--v1", v1, "--v2", v2, "--ra", ra)
    return code, out


def test_p2():
    ra = TMP / "p2"
    code, out = so_ba(VIDU / "dich-vu-ban-goc.docx", VIDU / "dich-vu-khach-sua-1.docx", VIDU / "dich-vu-khach-sua-2.docx", ra)
    can(code == 0, "so_sanh_3_ban lỗi: " + cuoi(out))
    kq = doc_json(ra / "so-sanh-3-ban.json")
    # bảo toàn: mọi đoạn của mỗi bản nằm đúng trong một hàng
    for v, k in enumerate(("ban_goc", "lan_1", "lan_2")):
        n = sum(1 for r in kq["hang"] if r[k] is not None)
        can(n == kq["so_doan"][v], f"bản {v}: {kq['so_doan'][v]} đoạn nhưng chỉ có {n} đoạn trong bảng so sánh")
    can(kq["tong_doan_thay_doi"] == 17, f"tổng đoạn thay đổi {kq['tong_doan_thay_doi']}, đáp án 17")
    can(kq["tong_doan_qua_lai"] == 9, f"đoạn sửa rồi sửa lại {kq['tong_doan_qua_lai']}, đáp án 9")
    # ghép theo số điều: 13 điều (kể cả phần đầu và phần chữ ký), 9 điều có đổi, 5 điều sửa rồi sửa lại
    can(kq["che_do"] == "dieu" and kq["tong_muc"] == 13, f"phải ghép theo điều, 13 mục; máy báo {kq['che_do']} {kq['tong_muc']}")
    can(kq["tong_thay_doi"] == 9 and kq["tong_qua_lai"] == 5, f"điều có đổi {kq['tong_thay_doi']} (đáp án 9), điều sửa rồi sửa lại {kq['tong_qua_lai']} (đáp án 5)")
    can(sum(len(m["hang"]) for m in kq["muc"]) == kq["tong_hang"], "mọi đoạn phải thuộc đúng một điều")
    # số điều in ra phải là số điều thật của từng bản (phần đầu và phần chữ ký không tính), không phải số mục
    can(kq["so_dieu"] == [10, 10, 11] and kq["tong_dieu_thay_doi"] == 9, f"số điều {kq['so_dieu']}, điều đổi {kq['tong_dieu_thay_doi']}; đáp án 10, 10, 11 và 9")
    can("9 điều có thay đổi; bản gốc 10 điều, lần 1 10 điều, lần 2 11 điều" in out and "13 điều" not in out, "lời in số điều gây hiểu nhầm: " + "; ".join(x for x in out.splitlines() if "điều có thay đổi" in x))
    can("9 điều có thay đổi; bản gốc 10 điều, lần 1 10 điều, lần 2 11 điều" in (ra / "so-sanh-3-ban.md").read_text(encoding="utf-8"), "so-sanh-3-ban.md không có câu đếm điều")
    # bảng tóm tắt: mỗi điều có thay đổi một dòng, có mặt cả ở màn hình lẫn tệp md
    dong_ts = [x for x in out.splitlines() if re.match(r"^\| Điều \d+ \| ", x)]
    can(len(dong_ts) == kq["tong_thay_doi"] == len(kq["bang_tom_tat"]), f"bảng tóm tắt in {len(dong_ts)} dòng, cần {kq['tong_thay_doi']}")
    md_ts = [x for x in (ra / "so-sanh-3-ban.md").read_text(encoding="utf-8").splitlines() if re.match(r"^\| Điều \d+ \| ", x)]
    can(len(md_ts) == kq["tong_thay_doi"] and all(x.count("→") == 2 for x in md_ts), "bảng tóm tắt trong md thiếu dòng hoặc thiếu đủ ba giá trị")
    for m in kq["muc"]:
        if m["thay_doi"]:
            can(any(x.startswith(f"| {m['nhan_ngan']} | ") for x in dong_ts), f"bảng tóm tắt thiếu {m['nhan_ngan']}")
    can(any(x.startswith("| Điều 11 | Giao thầu phụ | (không có) → (không có) →") for x in dong_ts), "điều thêm ở lần 2 phải có dòng (không có) → (không có) → ...")
    can("--ben-minh" in out and "<Bên A hoặc Bên B>" in out, "lệnh bước tiếp theo thiếu --ben-minh")
    # cột đầu của bảng tóm tắt là số điều thật, không có số thứ tự 1..N
    can(all(re.match(r"^\| Điều \d+ \| ", x) for x in dong_ts) and [x.split(" | ")[0][2:] for x in dong_ts] == [f"Điều {n}" for n in (2, 3, 4, 5, 6, 7, 8, 9, 11)], "cột đầu bảng tóm tắt phải là số điều thật: " + str([x.split(" | ")[0] for x in dong_ts]))
    can(not any(re.match(r"^\|\s*\d+\s*\|", x) for x in out.splitlines()) and "Chép nguyên bảng này vào câu trả lời" in out, "bảng tóm tắt còn cột số thứ tự hoặc thiếu dòng 'chép nguyên bảng này'")
    can("| Điều | Nội dung | Bản gốc → Lần 1 → Lần 2" in out and "|---|---|---|---|" in out, "bảng tóm tắt không phải bảng Markdown dán được")
    for dau, mau in MAU_KY_VONG:
        r = hang_theo_dau(kq, dau)
        can(r is not None, f"không thấy đoạn '{dau}'")
        can(r["mau"] == mau, f"đoạn '{dau}': máy xếp '{r['mau']}', đáp án '{mau}'")
    # đổi 05 ngày thành 10 ngày phải là đổi thật, không được coi như trả về bản gốc
    r22 = hang_theo_dau(kq, "2.2.")
    can("05 ngày" in " ".join(r22["so"]["ban_goc"]) and "10 ngày" in " ".join(r22["so"]["lan_2"]), "2.2.: không theo dõi được số ngày qua ba bản")
    # thấy thay đổi qua từng vòng: điều 4.1 có số liệu ở cả ba bản
    r41 = hang_theo_dau(kq, "4.1.")
    can(r41["so"]["ban_goc"] and r41["so"]["lan_1"] and r41["so"]["lan_2"] and r41["chi_tiet_goc_lan_1"] and r41["chi_tiet_lan_1_lan_2"], "4.1.: thiếu chi tiết qua hai vòng")
    md = (ra / "so-sanh-3-ban.md").read_text(encoding="utf-8")
    can("CHÚ Ý: sửa rồi sửa lại" in md and "Điều 4. Phạt vi phạm và bồi thường" in md, "so-sanh-3-ban.md thiếu mục theo điều hoặc cảnh báo sửa rồi sửa lại")
    # --word: tệp Word riêng cho bản so ba bản, trên trang ngang, đủ dòng
    from docx import Document
    code, out = chay("so_sanh_3_ban.py", "--v0", VIDU / "dich-vu-ban-goc.docx", "--v1", VIDU / "dich-vu-khach-sua-1.docx",
                     "--v2", VIDU / "dich-vu-khach-sua-2.docx", "--ra", TMP / "p2-word", "--word")
    can(code == 0 and (TMP / "p2-word" / "so-sanh-3-ban.docx").exists(), "--word lỗi: " + cuoi(out))
    dw = Document(str(TMP / "p2-word" / "so-sanh-3-ban.docx"))
    can(dw.sections[0].page_width > dw.sections[0].page_height, "so-sanh-3-ban.docx phải nằm trên trang ngang")
    hs = {r["id"]: r for r in kq["hang"]}
    so_dong = sum(1 for m in kq["muc"] if m["thay_doi"] for i in m["hang"] if hs[i]["thay_doi"] or hs[i].get("la_tieu_de"))
    can(len(dw.tables) >= 2 and len(dw.tables[-1].rows) == so_dong + 1, "so-sanh-3-ban.docx thiếu dòng so sánh")
    # ba bản giống nhau thì không có thay đổi
    code, out = so_ba(VIDU / "dich-vu-ban-goc.docx", VIDU / "dich-vu-ban-goc.docx", VIDU / "dich-vu-ban-goc.docx", TMP / "p2-giong")
    can(code == 0, "ba bản giống nhau bị lỗi")
    k0 = doc_json(TMP / "p2-giong" / "so-sanh-3-ban.json")
    can(k0["tong_thay_doi"] == 0 and k0["tong_qua_lai"] == 0 and k0["tong_doan_thay_doi"] == 0, f"ba bản giống nhau mà báo {k0['tong_thay_doi']} thay đổi")
    # tệp không đọc được: dừng và nói rõ
    code, out = so_ba(VIDU / "khong-co.docx", VIDU / "dich-vu-khach-sua-1.docx", VIDU / "dich-vu-khach-sua-2.docx", TMP / "p2-loi")
    can(code == 2 and "Không thấy tệp" in out, "tệp thiếu không bị chặn với lời nhắc rõ")
    test_p2_theo_dieu()


def tao_docx(path, doan):
    from docx import Document
    d = Document()
    for t in doan:
        d.add_paragraph(t)
    d.save(str(path))


def muc_theo_so(kq, so):
    """Các mục có tiêu đề điều là 'Điều <so>.' ở bất kỳ bản nào."""
    return [m for m in kq["muc"] if any(x == so for x in m["so_dieu"])]


KET = ["Hợp đồng lập thành 02 bản, mỗi bên giữ 01 bản.", "ĐẠI DIỆN BÊN A ĐẠI DIỆN BÊN B"]
DAU = ["HỢP ĐỒNG DỊCH VỤ MẪU", "Hai bên thống nhất ký hợp đồng với các điều khoản sau:"]


def test_p2_theo_dieu():
    """Ghép theo số điều: một điều là một mục dù tiêu đề và thân bị sửa qua hai vòng, điều bị xoá rồi khôi phục khác đi
    vẫn là một điều, chèn điều mới làm lệch số thì ghép theo nội dung, văn bản không đánh số điều thì ghép theo đoạn."""
    w = TMP / "p2-dieu"
    w.mkdir(parents=True, exist_ok=True)
    d1 = ["Điều 1. Phạm vi", "Bên B bảo trì định kỳ mỗi tháng 01 lần cho 25 máy in."]
    d2 = ["Điều 2. Thời hạn", "Hợp đồng có thời hạn 12 tháng kể từ ngày ký."]
    d3_0 = ["Điều 3. Giới hạn bồi thường", "Tổng mức bồi thường thiệt hại của Bên B không vượt quá tổng phí dịch vụ của 03 tháng."]
    d3_1 = ["Điều 3. Bồi thường thiệt hại", "Bên B bồi thường toàn bộ thiệt hại thực tế phát sinh cho Bên A, không giới hạn mức bồi thường."]
    d3_2 = ["Điều 3. Giới hạn bồi thường", "Tổng mức bồi thường thiệt hại của Bên B không vượt quá tổng phí dịch vụ của 12 tháng."]
    d4_0 = ["Điều 4. Chậm thanh toán", "Nếu Bên A chậm thanh toán thì trả lãi 0,05% mỗi ngày trên số tiền chậm trả."]
    d4_2 = ["Điều 4. Chậm thanh toán", "Nếu Bên A chậm thanh toán thì trả lãi 0,03% mỗi ngày trên số tiền chậm trả."]
    d5 = ["Điều 5. Bảo mật", "Hai bên giữ bí mật thông tin của nhau trong thời hạn hợp đồng."]
    d6_1 = ["Điều 6. Gia hạn", "Hết thời hạn, hợp đồng tự động gia hạn thêm 12 tháng."]
    tao_docx(w / "v0.docx", DAU + d1 + d2 + d3_0 + d4_0 + d5 + KET)
    tao_docx(w / "v1.docx", DAU + d1 + d2 + d3_1 + d5 + d6_1 + KET)      # xoá điều 4, thêm điều 6 (điều cuối đổi, phần chữ ký không được dính theo)
    tao_docx(w / "v2.docx", DAU + d1 + d2 + d3_2 + d4_2 + d5 + d6_1 + KET)
    code, out = so_ba(w / "v0.docx", w / "v1.docx", w / "v2.docx", w / "kq")
    can(code == 0, "so ba bản (ca Điều 3) lỗi: " + cuoi(out))
    kq = doc_json(w / "kq" / "so-sanh-3-ban.json")
    can(kq["che_do"] == "dieu", "hợp đồng có đánh số điều mà không ghép theo điều")
    m3 = muc_theo_so(kq, "3")
    can(len(m3) == 1, f"Điều 3 bị tách thành {len(m3)} mục, đáp án 1 mục")
    m3 = m3[0]
    can(m3["mau"] == "sua-hai-lan", f"Điều 3 xếp '{m3['mau']}', đáp án sửa cả hai lần")
    can(all(m3[k] and "Điều 3." in m3[k] for k in ("ban_goc", "lan_1", "lan_2")), "Điều 3 phải có đủ ba phiên bản trong một mục")
    can("03 tháng" in m3["ban_goc"] and "không giới hạn mức bồi thường" in m3["lan_1"] and "12 tháng" in m3["lan_2"], "Điều 3: nội dung ba phiên bản không đúng")
    m4 = muc_theo_so(kq, "4")
    can(len(m4) == 1, f"Điều 4 (xoá rồi khôi phục) bị tách thành {len(m4)} mục")
    can(m4[0]["mau"] == "bo-roi-viet-lai" and m4[0]["lan_1"] is None and "0,05%" in m4[0]["ban_goc"] and "0,03%" in m4[0]["lan_2"]
        and "Điều 4." in m4[0]["lan_2"], f"Điều 4: loại '{m4[0]['mau']}', phải là bỏ ở lần 1 rồi viết lại, có tiêu đề và thân cùng mục")
    m6 = muc_theo_so(kq, "6")
    can(len(m6) == 1 and m6[0]["mau"] == "them-lan-1", "Điều 6 (khách thêm ở lần 1, lần 2 giữ) xếp sai")
    can(all(m["mau"] == "giu" for m in muc_theo_so(kq, "5")) and len(muc_theo_so(kq, "5")) == 1, "Điều 5 không đổi mà báo có đổi")
    cuoi_m = [m for m in kq["muc"] if m["dieu"].startswith("Phần cuối")]
    can(len(cuoi_m) == 1 and cuoi_m[0]["mau"] == "giu", "phần chữ ký bị dính vào điều cuối khác nhau giữa các bản")
    can(kq["tong_thay_doi"] == 3, f"có {kq['tong_thay_doi']} điều đổi, đáp án 3 (điều 3, 4, 6)")
    can("3 điều có thay đổi; bản gốc 5 điều, lần 1 5 điều, lần 2 6 điều" in out, "lời in số điều sai: " + "; ".join(x for x in out.splitlines() if "điều có thay đổi" in x))
    d3_dong = next((x for x in out.splitlines() if x.startswith("| Điều 3 |")), "")
    can("03 tháng →" in d3_dong and "không giới hạn" in d3_dong and d3_dong.split(" | ")[2].endswith("12 tháng"), "bảng tóm tắt Điều 3 phải đọc liền: 03 tháng → không giới hạn → 12 tháng: " + d3_dong)
    d4_dong = next((x for x in out.splitlines() if x.startswith("| Điều 4 |")), "")
    can("0,05% → (không có) → 0,03%" in d4_dong, "bảng tóm tắt Điều 4 sai: " + d4_dong)
    md = (w / "kq" / "so-sanh-3-ban.md").read_text(encoding="utf-8")
    can(len(re.findall(r"^## Điều \d+\.", md, re.M)) == 3 and "## Số" not in md and "Bản gốc:" in md and "Lần 1:" in md and "Lần 2:" in md, "so-sanh-3-ban.md phải có đúng 3 mục điều, mỗi mục đủ ba phiên bản")
    # chèn điều mới làm lệch số: cùng nội dung nhưng số điều khác, ghép theo nội dung và ghi chú đổi số điều
    moi = ["Điều 2. Bảo hiểm", "Bên B mua bảo hiểm trách nhiệm cho thiết bị đang bảo trì."]
    tao_docx(w / "n0.docx", DAU + d1 + d2 + d3_0 + d4_0 + KET)
    sau = lambda L: [("Điều %d. " % (int(t.split(".")[0].split()[1]) + 1) + t.split(". ", 1)[1]) if t.startswith("Điều ") else t for t in L]
    tao_docx(w / "n1.docx", DAU + d1 + moi + sau(d2) + sau(d3_0) + sau(d4_0) + KET)
    tao_docx(w / "n2.docx", DAU + d1 + moi + sau(d2) + sau(d3_0) + sau(d4_0) + KET)
    code, out2 = so_ba(w / "n0.docx", w / "n1.docx", w / "n2.docx", w / "kn")
    out = out2
    can(code == 0, "so ba bản (ca đổi số điều) lỗi: " + cuoi(out))
    kn = doc_json(w / "kn" / "so-sanh-3-ban.json")
    moi_m = next((m for m in kn["muc"] if "Bảo hiểm" in m["dieu"]), None)
    can(moi_m is not None and moi_m["mau"] == "them-lan-1", "điều mới chèn ở lần 1 phải là 'khách thêm ở lần 1'")
    doi_so = [m for m in kn["muc"] if m["mau"] == "doi-so-dieu"]
    can(len(doi_so) == 3 and all(m["doi_so_dieu"] for m in doi_so), f"3 điều chỉ đổi số phải xếp 'đổi số điều', máy báo {len(doi_so)}")
    m_th = next(m for m in kn["muc"] if "Giới hạn bồi thường" in m["dieu"])
    can(m_th["so_dieu"] == ["3", "4", "4"] and "03 tháng" in m_th["ban_goc"] and "03 tháng" in m_th["lan_1"], "điều lệch số phải ghép theo nội dung với đúng số điều ở từng bản")
    can(kn["tong_thay_doi"] == 4, f"chèn 1 điều làm lệch 3 điều: đáp án 4 mục đổi, máy báo {kn['tong_thay_doi']}")
    can("4 điều có thay đổi; bản gốc 4 điều, lần 1 5 điều, lần 2 5 điều" in out2, "lời in số điều (ca đổi số) sai")
    md = (w / "kn" / "so-sanh-3-ban.md").read_text(encoding="utf-8")
    can("Đổi số điều:" in md, "so-sanh-3-ban.md thiếu ghi chú đổi số điều")
    # văn bản không đánh số điều: giữ cách ghép theo đoạn
    tx = ["Hợp đồng mua bán mẫu.", "Bên bán giao hàng trong 05 ngày.", "Bên mua thanh toán trong 15 ngày.", "Tranh chấp do toà án nơi bên bán giải quyết."]
    (w / "t0.txt").write_text("\n\n".join(tx), encoding="utf-8")
    (w / "t1.txt").write_text("\n\n".join([tx[0], "Bên bán giao hàng trong 10 ngày.", tx[2], tx[3]]), encoding="utf-8")
    (w / "t2.txt").write_text("\n\n".join([tx[0], "Bên bán giao hàng trong 10 ngày.", tx[2], tx[3]]), encoding="utf-8")
    code, out = so_ba(w / "t0.txt", w / "t1.txt", w / "t2.txt", w / "kt")
    can(code == 0, "so ba bản văn bản không số điều lỗi: " + cuoi(out))
    kt = doc_json(w / "kt" / "so-sanh-3-ban.json")
    can(kt["che_do"] == "doan" and kt["tong_thay_doi"] == 1 and kt["tong_muc"] == 4, f"văn bản không số điều phải ghép theo đoạn: {kt['che_do']}, {kt['tong_thay_doi']} đổi trên {kt['tong_muc']}")
    # so HAI bản (không có --v2): hai bản giống hệt, hai bản khác một con số, hai bản khác loại tệp
    tao_docx(w / "h0.docx", DAU + d1 + d2 + d3_0 + KET)
    tao_docx(w / "h0b.docx", DAU + d1 + d2 + d3_0 + KET)
    tao_docx(w / "h1.docx", DAU + d1 + d2 + d3_2 + KET)
    code, out = chay("so_sanh_3_ban.py", "--v0", w / "h0.docx", "--v1", w / "h0b.docx", "--ra", w / "kh0")
    can(code == 0 and "KẾT LUẬN: máy không thấy chỗ nào khác về chữ giữa hai bản" in out and (w / "kh0" / "so-sanh-2-ban.json").exists(), "hai bản giống hệt phải in 'không khác' rõ ràng: " + cuoi(out))
    k0 = doc_json(w / "kh0" / "so-sanh-2-ban.json")
    can(k0["so_ban"] == 2 and k0["tong_thay_doi"] == 0 and k0["bang_tom_tat"] == [], "hai bản giống hệt mà báo có thay đổi")
    can("không thấy chỗ nào khác" in (w / "kh0" / "so-sanh-2-ban.md").read_text(encoding="utf-8"), "so-sanh-2-ban.md thiếu kết luận không khác")
    code, out = chay("so_sanh_3_ban.py", "--v0", w / "h0.docx", "--v1", w / "h1.docx", "--ra", w / "kh1")
    k1 = doc_json(w / "kh1" / "so-sanh-2-ban.json")
    can(code == 0 and k1["tong_thay_doi"] == 1 and k1["tong_dieu_thay_doi"] == 1 and k1["muc"][[m["thay_doi"] for m in k1["muc"]].index(True)]["mau"] == "doi-lan-1", "hai bản khác một con số phải báo đúng 1 điều đổi: " + cuoi(out))
    can(k1["bang_tom_tat"][0]["gia_tri"] == ["03 tháng", "12 tháng"] and "hai bản khác nhau ở 1 điều" in out, "bảng tóm tắt hai bản sai: " + str(k1["bang_tom_tat"]))
    can(all(m["lan_2"] is None for m in k1["muc"]) and "Lần 2" not in (w / "kh1" / "so-sanh-2-ban.md").read_text(encoding="utf-8").split("Chú giải")[0], "so hai bản mà còn cột Lần 2")
    # hai bản khác loại tệp: Word và bản chép .txt của ảnh quét giống nhau về chữ
    code, out = chay("so_sanh_3_ban.py", "--v0", VIDU / "dich-vu-khach-sua-1.docx", "--v1", VIDU / "ban-chep-dich-vu-quet.txt", "--ra", w / "kh2")
    can(code == 0 and "không thấy chỗ nào khác" in out, "Word so với bản chép từ ảnh (cùng chữ) phải không khác: " + cuoi(out))
    code, out = chay("so_sanh_3_ban.py", "--v0", VIDU / "dich-vu-khach-sua-2.docx", "--v1", VIDU / "ban-chep-dich-vu-quet.txt", "--ra", w / "kh3")
    can(code == 0 and "hai bản khác nhau ở" in out, "Word lần 2 so với bản chép lần 1 phải thấy khác: " + cuoi(out))
    can("chữ ký" in out and "ảnh" in out, "so hai bản thiếu lời nhắc máy không nói được chữ ký, con dấu")
    # doc_tep: lệnh bước tiếp theo không in tên tệp không có thật
    code, out = chay("doc_tep.py", VIDU / "dich-vu-khach-sua-1.pdf", "--ra", w / "dt")
    can(code == 0 and "ban-minh-gui.docx" not in out and "khach-sua-lan-2.docx" not in out and "<bản mình gửi>" in out and "dich-vu-khach-sua-1.pdf" in out, "doc_tep in tên tệp không có thật hoặc thiếu chỗ điền: " + out[-300:])


# ---------------------------------------------------------------- P3: báo cáo Word tô màu
def dung_bao_cao(thu_muc, danh_gia=None):
    thu_muc = Path(thu_muc)
    code, out = so_ba(VIDU / "dich-vu-ban-goc.docx", VIDU / "dich-vu-khach-sua-1.docx", VIDU / "dich-vu-khach-sua-2.docx", thu_muc)
    can(code == 0, "so ba bản lỗi: " + cuoi(out))
    code, out = chay("checklist_hd.py", "--loai", "dich-vu", "--hop-dong", VIDU / "dich-vu-khach-sua-2.docx", "--so-sanh-3",
                     thu_muc / "so-sanh-3-ban.json", "--ben-minh", "Bên B", "--ra", thu_muc)
    can(code == 0, "checklist lỗi: " + cuoi(out))
    dg = thu_muc / "danh-gia.json"
    if danh_gia is None:
        shutil.copyfile(VIDU / "danh-gia-dich-vu.json", dg)
    else:
        dg.write_text(json.dumps(danh_gia, ensure_ascii=False), encoding="utf-8")
    return dg


def goi_bao_cao(thu_muc, ten="bao-cao.docx"):
    thu_muc = Path(thu_muc)
    return chay("bao_cao_word.py", "--checklist", thu_muc / "checklist-dich-vu.json", "--danh-gia", thu_muc / "danh-gia.json",
                "--so-sanh-3", thu_muc / "so-sanh-3-ban.json", "--ra", thu_muc / ten)


def goi_kiem_bao_cao(thu_muc, ten="bao-cao.docx"):
    thu_muc = Path(thu_muc)
    return chay("kiem_bao_cao_word.py", "--bao-cao", thu_muc / ten, "--checklist", thu_muc / "checklist-dich-vu.json",
                "--danh-gia", thu_muc / "danh-gia.json", "--so-sanh-3", thu_muc / "so-sanh-3-ban.json")


def bang_rui_ro(d):
    return next(t for t in d.tables if len(t.rows[0].cells) >= 3 and t.rows[0].cells[2].text.strip() == "Mức rủi ro")


def test_p3():
    from docx import Document
    from docx.oxml.ns import qn
    ra = TMP / "p3"
    dung_bao_cao(ra)
    code, out = goi_bao_cao(ra)
    can(code == 0, "bao_cao_word lỗi: " + cuoi(out))
    code, out = goi_kiem_bao_cao(ra)
    can(code == 0 and ketqua(out) == "KET QUA: DAT", "kiem_bao_cao_word: " + cuoi(out))
    # kiểm độc lập: tự đọc lại tệp Word, đếm ô theo màu
    d = Document(str(ra / "bao-cao.docx"))
    dg = doc_json(ra / "danh-gia.json")
    dem = {"Cao": 0, "Trung bình": 0, "Thấp": 0, "Không có điều khoản": 0}
    for v in dg["muc"].values():
        if not v.get("khong_ap_dung"):   # điểm không áp dụng không vào bảng rủi ro
            dem[v["muc"]] += 1
    tb = bang_rui_ro(d)
    mau_chu = {}
    for r in tb.rows[1:]:
        shd = r.cells[2]._tc.tcPr.find(qn("w:shd"))
        mau_chu.setdefault(r.cells[2].text.strip(), set()).add(shd.get(qn("w:fill")))
    can(all(len(v) == 1 for v in mau_chu.values()), "cùng một mức mà có hai màu: " + str(mau_chu))
    can(len({next(iter(v)) for v in mau_chu.values()}) == len(mau_chu), "hai mức khác nhau dùng chung một màu")
    can(len(tb.rows) - 1 == sum(dem.values()), "số dòng bảng rủi ro khác số mục")
    for m, n in dem.items():
        can(sum(1 for r in tb.rows[1:] if r.cells[2].text.strip() == m) == n, f"mức {m}: số dòng không khớp {n}")
    can(any(s.page_width > s.page_height for s in d.sections), "không có trang ngang cho bảng ba bản")
    # bắt lỗi 1: đổi màu một ô Cao thành màu Trung bình thì bộ kiểm phải báo
    d2 = Document(str(ra / "bao-cao.docx"))
    tb2 = bang_rui_ro(d2)
    sua = False
    for r in tb2.rows[1:]:
        if r.cells[2].text.strip() == "Cao":
            r.cells[2]._tc.tcPr.find(qn("w:shd")).set(qn("w:fill"), "FFE08A")
            sua = True
            break
    can(sua, "không có dòng Cao để thử")
    d2.save(str(ra / "bao-cao-sai-mau.docx"))
    code, out = goi_kiem_bao_cao(ra, "bao-cao-sai-mau.docx")
    can(code == 1 and "tô màu" in out and "KET QUA: KHONG DAT" in out, "ô Cao bị tô sai màu mà bộ kiểm không bắt: " + cuoi(out))
    # bắt lỗi 2: xóa một dòng của bảng rủi ro
    d3 = Document(str(ra / "bao-cao.docx"))
    tb3 = bang_rui_ro(d3)
    tb3._tbl.remove(tb3.rows[-1]._tr)
    d3.save(str(ra / "bao-cao-thieu-dong.docx"))
    code, out = goi_kiem_bao_cao(ra, "bao-cao-thieu-dong.docx")
    can(code == 1 and "KET QUA: KHONG DAT" in out, "xóa một mục mà bộ kiểm không bắt")
    # bắt lỗi 3: đánh giá thiếu mục, mức lạ, mức Cao không đề xuất, viện dẫn số luật
    base = doc_json(VIDU / "danh-gia-dich-vu.json")

    def thu(ten, sua_fn, mong):
        dg2 = json.loads(json.dumps(base))
        sua_fn(dg2)
        r2 = TMP / ("p3-" + ten)
        r2.mkdir(parents=True, exist_ok=True)
        for f in ("checklist-dich-vu.json", "so-sanh-3-ban.json"):
            shutil.copyfile(ra / f, r2 / f)
        (r2 / "danh-gia.json").write_text(json.dumps(dg2, ensure_ascii=False), encoding="utf-8")
        c, o = goi_bao_cao(r2)
        can(c == 2 and mong in o, f"{ten}: đáng lẽ dừng với lời '{mong}', được mã {c}: {cuoi(o)}")
        can(not (r2 / "bao-cao.docx").exists(), f"{ten}: vẫn tạo báo cáo dù đánh giá sai")

    # chỉ một bản hợp đồng, không so ba bản: checklist, báo cáo và bộ kiểm vẫn chạy
    r1 = TMP / "p3-mot-ban"
    code, out = chay("checklist_hd.py", "--loai", "dich-vu", "--hop-dong", VIDU / "dich-vu-khach-sua-2.docx", "--ben-minh", "Bên B", "--ra", r1)
    can(code == 0, "checklist một bản lỗi: " + cuoi(out))
    dg1 = doc_json(VIDU / "danh-gia-dich-vu.json")
    dg1.pop("dieu", None)   # không có so ba bản thì không có đánh giá từng điều khách sửa
    (r1 / "danh-gia.json").write_text(json.dumps(dg1, ensure_ascii=False), encoding="utf-8")
    code, out = chay("bao_cao_word.py", "--checklist", r1 / "checklist-dich-vu.json", "--danh-gia", r1 / "danh-gia.json", "--ra", r1 / "bao-cao.docx")
    can(code == 0, "báo cáo một bản lỗi: " + cuoi(out))
    code, out = chay("kiem_bao_cao_word.py", "--bao-cao", r1 / "bao-cao.docx", "--checklist", r1 / "checklist-dich-vu.json", "--danh-gia", r1 / "danh-gia.json")
    can(code == 0 and ketqua(out) == "KET QUA: DAT" and "So sánh ba bản" not in out, "báo cáo một bản không đạt: " + cuoi(out))
    can(not any(s.page_width > s.page_height for s in Document(str(r1 / "bao-cao.docx")).sections), "báo cáo một bản mà có trang ngang")
    thu("thieu-muc", lambda g: g["muc"].pop("dich-vu.bao-mat-du-lieu"), "thiếu 1 mục")
    thu("muc-la", lambda g: g["muc"]["dich-vu.so-lan-sua"].update(muc="Nguy hiểm"), "không hợp lệ")
    thu("cao-khong-de-xuat", lambda g: g["muc"]["dich-vu.so-huu-san-pham"].update(de_xuat=""), "mức Cao nhưng chưa có đề xuất")
    thu("vien-dan-luat", lambda g: g["muc"]["dich-vu.so-lan-sua"].update(vi_sao="Trái với Luật Thương mại 2005, Điều 300."), "viện dẫn số điều")
    thu("ngay-sai", lambda g: g.update(ngay_soat="ngày 16 tháng mười một"), "ngay_soat")
    thu("khong-tom-tat", lambda g: g.update(tom_tat=[]), "tom_tat")
    # điều khách sửa phải được đánh giá từng điều
    thu("thieu-dieu", lambda g: g["dieu"].pop("8"), "chưa đánh giá 1 điều khách đã sửa")
    thu("dieu-la", lambda g: g["dieu"].update({"99": g["dieu"]["2"]}), "không có điều nào đổi mang khóa 99")
    thu("dieu-muc-la", lambda g: g["dieu"]["4"].update(muc="Không có điều khoản"), "không hợp lệ")
    thu("dieu-cao-khong-de-xuat", lambda g: g["dieu"]["4"].update(de_xuat=""), "mức Cao nhưng chưa có đề xuất")
    thu("dieu-diem-la", lambda g: g["dieu"]["4"].update(diem_checklist=["khong.co.ma.nay"]), "không có trong checklist")
    # điều khách sửa mức Cao hoặc Trung bình bắt buộc có câu hỏi riêng nêu số điều và số liệu
    thu("dieu-khong-cau-hoi", lambda g: g["dieu"]["4"].update(cau_hoi=[]), "chưa có câu hỏi riêng")
    thu("dieu-cau-hoi-khong-nen-so-dieu", lambda g: g["dieu"]["3"].update(cau_hoi=["Giá giảm 7.600.000 đồng có chấp nhận được không?"]), "phải nêu rõ số điều")
    thu("dieu-cau-hoi-khong-nen-so-lieu", lambda g: g["dieu"]["3"].update(cau_hoi=["Điều 3: giá giảm như vậy có chấp nhận được không?"]), "phải nêu số liệu")
    thu("diem-cao-khong-cau-hoi", lambda g: g["muc"]["dich-vu.so-huu-san-pham"].update(giu_cau_mau=False, cau_hoi=[]), "chưa có câu hỏi riêng")
    thu("khong-ap-dung-thieu-ly-do", lambda g: g["muc"]["dich-vu.giam-tru-tien"].update(ly_do=""), "ly_do")
    thu("khong-ap-dung-diem-co-dau-hieu-xau", lambda g: g["muc"].update({"dich-vu.so-huu-san-pham": {"khong_ap_dung": True, "ly_do": "không liên quan hợp đồng này"}}), "dấu hiệu bất lợi")
    # bộ kiểm báo KHONG DAT khi tệp Word thiếu đánh giá cho một điều có thay đổi: đánh giá có 9 điều nhưng bỏ dòng cuối của bảng điều
    d4 = Document(str(ra / "bao-cao.docx"))
    td = next(t for t in d4.tables if [c.text.strip() for c in t.rows[0].cells][:2] == ["Điều", "Nội dung điều khách sửa"])
    td._tbl.remove(td.rows[-1]._tr)
    d4.save(str(ra / "bao-cao-thieu-dieu.docx"))
    code, out = goi_kiem_bao_cao(ra, "bao-cao-thieu-dieu.docx")
    can(code == 1 and "chưa được đánh giá rủi ro" in out and "KET QUA: KHONG DAT" in out, "bảng thiếu một điều có thay đổi mà bộ kiểm không bắt: " + cuoi(out))
    # nội dung báo cáo: bảng điều khách sửa tô màu, điều không thuộc điểm checklist nào (Điều 11, số 9) vẫn có dòng
    d = Document(str(ra / "bao-cao.docx"))
    td = next(t for t in d.tables if [c.text.strip() for c in t.rows[0].cells][:2] == ["Điều", "Nội dung điều khách sửa"])
    ss = doc_json(ra / "so-sanh-3-ban.json")
    can(len(td.rows) - 1 == ss["tong_thay_doi"] == len(dg["dieu"]), "bảng điều khách sửa không đủ dòng")
    can([r.cells[0].text.strip() for r in td.rows[1:]] == [f"Điều {n}" for n in (2, 3, 4, 5, 6, 7, 8, 9, 11)], "cột đầu bảng điều khách sửa phải là số điều thật, xếp tăng dần: " + str([r.cells[0].text.strip() for r in td.rows[1:]]))
    mau_dieu = {r.cells[2].text.strip(): r.cells[2]._tc.tcPr.find(qn("w:shd")).get(qn("w:fill")) for r in td.rows[1:]}
    can(mau_dieu == {"Cao": "F4B6B6", "Trung bình": "FFE08A", "Thấp": "BFE3B4"}, f"màu bảng điều khách sửa sai: {mau_dieu}")
    can(any(r.cells[0].text.strip() == "Điều 11" and "Giao thầu phụ" in r.cells[1].text for r in td.rows[1:]), "Điều 11 (không thuộc điểm checklist nào) phải có dòng riêng")
    # bộ kiểm báo đúng điều nào thiếu câu hỏi riêng khi dg bị sửa sau khi tạo báo cáo
    dg_thieu = json.loads(json.dumps(dg))
    dg_thieu["dieu"]["4"]["cau_hoi"] = []
    (ra / "danh-gia-thieu-cau-hoi.json").write_text(json.dumps(dg_thieu, ensure_ascii=False), encoding="utf-8")
    code, out = chay("kiem_bao_cao_word.py", "--bao-cao", ra / "bao-cao.docx", "--checklist", ra / "checklist-dich-vu.json",
                     "--danh-gia", ra / "danh-gia-thieu-cau-hoi.json", "--so-sanh-3", ra / "so-sanh-3-ban.json")
    can(code == 1 and "KET QUA: KHONG DAT" in out and any(x.startswith("[LỖI]") and "Điều 4" in x and "chưa có câu hỏi riêng" in x for x in out.splitlines()), "điều mức Cao thiếu câu hỏi riêng mà bộ kiểm không nêu điều nào: " + out[-400:])
    can("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===" in out and "=== HẾT KHỐI DÁN ===" in out, "kiem_bao_cao_word thiếu khối dán nguyên văn")
    ten_dong_loi = [x for x in out.splitlines() if x.startswith("[LỖI]")]
    can(all(not x.endswith("…") and not x.endswith("...") for x in ten_dong_loi), "dòng lỗi bị cắt cụt")
    # nhãn 'Qua ba bản' chỉ gắn theo diem_checklist trợ lý chỉ định, không gắn bằng từ khóa
    nhan = {}
    for r in bang_rui_ro(d).rows[1:]:
        ma = re.findall(r"\(([\w.-]+)\)", r.cells[1].text)[-1]
        nhan[ma] = r.cells[3].text.count("Qua ba bản, Điều")
    dung = {}
    for k, v in dg["dieu"].items():
        for ma in v["diem_checklist"]:
            dung[ma] = dung.get(ma, 0) + 1
    can(all(nhan.get(ma, 0) == n for ma, n in dung.items()) and sum(nhan.values()) == sum(dung.values()), f"nhãn qua ba bản không khớp diem_checklist: {nhan}")
    can(nhan.get("chung.thong-bao", 0) == 0 and nhan.get("dich-vu.viec-phat-sinh", 0) == 0, "điểm không được chỉ định mà vẫn bị gắn nhãn qua ba bản")
    # câu hỏi: điểm không áp dụng không có câu, điểm Thấp ở mục phụ, không trùng
    van_hoi = [p for p in d.paragraphs]
    h3 = [i for i, p in enumerate(van_hoi) if p.style.name == "Heading 3" and p.text.strip() == "Câu hỏi thêm nếu cần"]
    can(len(h3) == 1, "thiếu mục 'Câu hỏi thêm nếu cần'")
    i0 = next(i for i, p in enumerate(van_hoi) if p.style.name == "Heading 2" and p.text.strip() == "Câu hỏi mang đi hỏi người có chuyên môn")
    chinh = [p.text for p in van_hoi[i0:h3[0]] if re.match(r"^\d+\.\s", p.text)]
    them = [p.text for p in van_hoi[h3[0]:] if re.match(r"^\d+\.\s", p.text)]
    can(chinh and all("mức Thấp" not in x and "mức Không có" not in x for x in chinh), "danh sách chính có câu của điểm Thấp hoặc không có điều khoản")
    can(them and any("mức Thấp" in x for x in them), "mục phụ không chứa câu của điểm Thấp")
    can(not any("Các điểm trong báo cáo này có liên quan tới quy định pháp luật" in p.text for p in d.paragraphs), "còn câu mẫu chung về quy định pháp luật")
    # câu mẫu của checklist mặc định ở mục phụ; chỉ lên danh sách chính khi trợ lý chọn giữ (so-huu-san-pham có giu_cau_mau)
    from_cl = doc_json(ra / "checklist-dich-vu.json")
    ho_lan_sua = next(m for m in from_cl["muc"] if m["ma"] == "dich-vu.so-lan-sua")["hoi"][0]
    ho_so_huu = next(m for m in from_cl["muc"] if m["ma"] == "dich-vu.so-huu-san-pham")["hoi"][0]
    can(not any(ho_lan_sua[:40] in x for x in chinh) and any(ho_lan_sua[:40] in x for x in them), "câu mẫu của điểm không chọn giữ phải nằm ở mục phụ")
    can(any(ho_so_huu[:40] in x for x in chinh), "câu mẫu của điểm trợ lý chọn giữ (giu_cau_mau) phải nằm ở danh sách chính")
    toan = "\n".join(p.text for p in d.paragraphs)
    can("Giảm trừ tiền" not in toan.split("Điểm không áp dụng cho hợp đồng này")[0].split("Câu hỏi mang đi")[-1], "điểm không áp dụng (giảm trừ tiền) vẫn có câu hỏi")
    can("Điểm không áp dụng cho hợp đồng này" in toan and "chuyển nhượng" in toan.split("Điểm không áp dụng cho hợp đồng này")[1], "thiếu phần liệt kê điểm không áp dụng ở cuối")
    # câu trùng chỉ giữ một: thêm cùng một câu (khác hoa thường, dấu câu) vào hai nơi
    dgt = json.loads(json.dumps(base))
    dgt["cau_hoi_them"] = [{"cau_hoi": "Mức phạt có hợp lý không?"}, {"cau_hoi": "mức phạt  có hợp lý không"}, {"cau_hoi": "MỨC PHẠT CÓ HỢP LÝ KHÔNG??"}]
    # điều mức Thấp có câu hỏi: vào mục phụ, không vào danh sách chính
    dgt["dieu"]["5"]["cau_hoi"] = ["Điều 5: cam kết top 3 trong 3 tháng và tăng 50% đã được trả về như bản gốc, có cần ghi thêm gì không?"]
    r5 = TMP / "p3-trung"
    r5.mkdir(parents=True, exist_ok=True)
    for f in ("checklist-dich-vu.json", "so-sanh-3-ban.json"):
        shutil.copyfile(ra / f, r5 / f)
    (r5 / "danh-gia.json").write_text(json.dumps(dgt, ensure_ascii=False), encoding="utf-8")
    c, o = goi_bao_cao(r5)
    can(c == 0, "báo cáo có câu trùng lỗi: " + cuoi(o))
    d5 = Document(str(r5 / "bao-cao.docx"))
    can(sum(1 for p in d5.paragraphs if re.match(r"^\d+\.\s+mức phạt\s+có hợp lý không", p.text, re.I)) == 1, "câu hỏi trùng vẫn xuất hiện nhiều lần")
    p5 = list(d5.paragraphs)
    ih3 = next(i for i, p in enumerate(p5) if p.style.name == "Heading 3" and p.text.strip() == "Câu hỏi thêm nếu cần")
    can(any(re.match(r"^\d+\.", p.text) and "Điều 5: cam kết top 3" in p.text for p in p5[ih3:]) and not any(re.match(r"^\d+\.", p.text) and "Điều 5: cam kết top 3" in p.text for p in p5[:ih3]), "câu hỏi của điều mức Thấp phải nằm ở mục 'Câu hỏi thêm nếu cần'")
    c, o = goi_kiem_bao_cao(r5)
    can(c == 0 and ketqua(o) == "KET QUA: DAT", "kiểm báo cáo có câu trùng: " + cuoi(o))


# ---------------------------------------------------------------- P4: PDF có lớp chữ
def test_p4():
    import doc_tep as D
    # PDF có lớp chữ: đọc được, số Điều và nội dung đúng
    ra = TMP / "p4"
    code, out = chay("doc_tep.py", VIDU / "dich-vu-khach-sua-1.pdf", "--ra", ra)
    can(code == 0, "doc_tep.py trên PDF có lớp chữ lỗi: " + cuoi(out))
    can("2 trang, có lớp chữ" in out, "không báo số trang và lớp chữ: " + out[:120])
    txt = next(ra.glob("*.doc-ra.txt")).read_text(encoding="utf-8")
    for c in ("20% giá trị hợp đồng", "45 ngày", "4.200.000", "Điều 10. Điều khoản chung", "top 3 trên Google", "Tòa án nơi Bên A có trụ sở"):
        can(c in txt, f"chữ trích từ PDF thiếu '{c}'")
    khoi_pdf, info = D.doc_van_ban(VIDU / "dich-vu-khach-sua-1.pdf")
    khoi_doc, _ = D.doc_van_ban(VIDU / "dich-vu-khach-sua-1.docx")
    can(info["so_trang"] == 2, "số trang PDF sai")
    dieu = [b for b in khoi_pdf if b["la_tieu_de"]]
    can(len(dieu) == 10, f"PDF: {len(dieu)} đầu mục Điều, đáp án 10")
    can(not any(re.fullmatch(r"\d{1,2}", b["text"]) for b in khoi_pdf), "số trang bị lẫn vào nội dung")
    tap_pdf = {b["text"] for b in khoi_pdf}
    khop = sum(1 for b in khoi_doc if b["text"] in tap_pdf)
    ty = khop / len(khoi_doc)
    can(ty >= 0.9, f"chỉ {khop}/{len(khoi_doc)} đoạn của bản Word có trong bản trích từ PDF ({ty:.0%})")
    # so ba bản với bản lần 1 là PDF: các điều khoản chính vẫn xếp đúng
    code, out = so_ba(VIDU / "dich-vu-ban-goc.docx", VIDU / "dich-vu-khach-sua-1.pdf", VIDU / "dich-vu-khach-sua-2.docx", TMP / "p4-3ban")
    can(code == 0, "so ba bản với PDF lỗi: " + cuoi(out))
    kq = doc_json(TMP / "p4-3ban" / "so-sanh-3-ban.json")
    for dau, mau in MAU_KY_VONG:
        if dau.startswith("Cộng mỗi tháng") or "|" in dau:
            continue  # bảng: PDF không giữ ô bảng, bản trích chỉ đọc gần đúng
        r = hang_theo_dau(kq, dau)
        can(r is not None and r["mau"] == mau, f"với PDF: đoạn '{dau}' xếp '{r['mau'] if r else None}', đáp án '{mau}'")
    # PDF ảnh quét: không có lớp chữ thì dừng, mã 3, chỉ đường sang chuẩn bị ảnh
    code, out = chay("doc_tep.py", VIDU / "dich-vu-khach-sua-1-quet.pdf", "--ra", TMP / "p4-quet")
    can(code == 3 and "không có lớp chữ" in out and "chuan_bi_anh_quet.py" in out, "PDF ảnh quét không bị chặn đúng: " + cuoi(out))
    can(not list((TMP / "p4-quet").glob("*.txt")) if (TMP / "p4-quet").exists() else True, "PDF ảnh quét mà vẫn ghi ra bản chữ")
    # lớp chữ hỏng (font cũ): nhận ra
    can(D.danh_gia_lop_chu("Hợp đồng dịch vụ giữa các bên về việc cung cấp " * 8)[0] == "tot", "lớp chữ tốt bị coi là hỏng")
    can(D.danh_gia_lop_chu("")[0] == "trong", "lớp chữ rỗng không nhận ra")
    rac = "�Hp ng dch v�� " * 12
    can(D.danh_gia_lop_chu(rac)[0] == "hong", "chữ rác từ font cũ không nhận ra")
    can(D.danh_gia_lop_chu("xqzv wkrt plmn bvcx " * 40)[0] == "hong", "chữ không có từ tiếng Việt nào không bị nghi")


# ---------------------------------------------------------------- P5: ảnh quét, đường chuẩn bị ảnh cho trợ lý AI đọc
def test_p5():
    from PIL import Image
    import so_chu
    ra = TMP / "p5"
    code, out = chay("chuan_bi_anh_quet.py", VIDU / "dich-vu-khach-sua-1-quet.pdf", "--ra", ra)
    can(code == 0, "chuan_bi_anh_quet lỗi: " + cuoi(out))
    thu = ra / "anh-quet" / "dich-vu-khach-sua-1-quet"
    pngs = sorted(thu.glob("trang-*.png"))
    can(len(pngs) == 2, f"cần 2 ảnh trang, có {len(pngs)}")
    for p in pngs:
        im = Image.open(p)
        can(max(im.size) >= 1400, f"{p.name}: ảnh quá nhỏ {im.size}")
        g = im.convert("L")
        lo, hi = g.getextrema()
        can(hi - lo > 80, f"{p.name}: ảnh trống hoặc mất chữ (độ tương phản {hi - lo})")
    mf = doc_json(thu / "anh-quet.json")
    can(mf["so_trang_nguon"] == 2 and [t["so"] for t in mf["trang"]] == [1, 2], "anh-quet.json sai số trang")
    mau = (thu / "ban-chep.txt").read_text(encoding="utf-8")
    can(mau.count("=== TRANG") == 2 and mau.count("[CHƯA CHÉP]") == 2, "bản chép trống phải có 2 trang chờ chép")
    can("không đoán" in (thu / "huong-dan-chep.txt").read_text(encoding="utf-8").lower() or "TUYỆT ĐỐI không đoán" in (thu / "huong-dan-chep.txt").read_text(encoding="utf-8"), "hướng dẫn chép thiếu luật không đoán")
    hd = (thu / "huong-dan-chep.txt").read_text(encoding="utf-8")
    can("CHÉP TỪ ẢNH TRƯỚC" in hd and "KHÔNG mở bản chữ" in hd, "hướng dẫn chép thiếu luật chép từ ảnh trước, không mở bản chữ của bản khác")
    can("ranh giới trang" in hd and "chữ ký" in hd and "ký nháy" in hd and "con dấu" in hd, "hướng dẫn chép thiếu luật ranh giới trang hoặc chữ ký, ký nháy, con dấu")
    can("bản chép không thấy khác" in hd and "chắc chắn" in hd and "can-doi-chieu.md" in hd, "hướng dẫn chép thiếu cách nói kết luận")
    can("ghi-chu-anh.txt" in hd and "CHỈ gồm chữ có trong ảnh" in hd and "không chèn nhận xét" in hd, "hướng dẫn chép thiếu luật: bản chép chỉ gồm chữ trong ảnh, nhận xét ghi vào ghi-chu-anh.txt")
    can((thu / "ghi-chu-anh.txt").is_file() and "KHÔNG phải chữ của hợp đồng" in (thu / "ghi-chu-anh.txt").read_text(encoding="utf-8"), "thiếu tệp ghi-chu-anh.txt có tiêu đề")
    can("kiem_ban_chep.py" in out and "VIỆC CỦA TRỢ LÝ AI" in out, "không in bước tiếp theo cho trợ lý AI")
    # chưa chép thì không đạt
    code, out = chay("kiem_ban_chep.py", "--ban-chep", thu / "ban-chep.txt", "--ra", ra)
    can(code == 1 and "KET QUA: KHONG DAT" in out and "CHƯA CHÉP" in out, "bản chép trống mà vẫn đạt: " + cuoi(out))
    can("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===" in out and "=== HẾT KHỐI DÁN ===" in out and out.index("KET QUA:") > out.index("=== DÁN NGUYÊN KHỐI"), "kiem_ban_chep thiếu khối dán nguyên văn")
    can(not (ra / "ban-chep-da-kiem.txt").exists(), "bản chưa chép mà vẫn ghi ban-chep-da-kiem.txt")
    # chép dồn cả hai trang vào trang 1 (tiêu đề cuối trang 1, thân đầu trang 2 mà bản chép bỏ cả vào trang 1): máy phải cảnh báo trang dài ngắn lệch
    dong_van = "Bên B bảo trì định kỳ mỗi tháng một lần cho các máy in và máy photocopy của Bên A tại trụ sở của Bên A theo danh sách thiết bị. " * 4
    lech = TMP / "p5-lech"
    lech.mkdir(parents=True, exist_ok=True)
    (lech / "ban-chep.txt").write_text("=== TRANG 1 ===\n" + "\n\n".join(["Điều 7. Phạt vi phạm"] + [dong_van] * 4) + "\n\n=== TRANG 2 ===\nBên B chịu phạt theo mức đã thỏa thuận trong hợp đồng này.\n", encoding="utf-8")
    code, out = chay("kiem_ban_chep.py", "--ban-chep", lech / "ban-chep.txt", "--so-trang", 2, "--ra", lech)
    can("dài ngắn lệch nhiều" in out and "[CHÚ Ý] trang 1" in out, "trang dài ngắn lệch nhiều mà không cảnh báo: " + out[-300:])
    # bản chép do trợ lý AI đọc ảnh mẫu: đạt, và bảng đối chiếu có đủ số của hợp đồng gốc
    shutil.copyfile(VIDU / "ban-chep-dich-vu-quet.txt", thu / "ban-chep.txt")
    code, out = chay("kiem_ban_chep.py", "--ban-chep", thu / "ban-chep.txt", "--ra", ra)
    can(code == 0 and "KET QUA: DAT" in out, "bản chép mẫu không đạt: " + "; ".join(x for x in out.splitlines() if "LỖI" in x))
    can("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===" in out and "=== HẾT KHỐI DÁN ===" in out and "[CHÚ Ý]" not in out, "bản chép sạch mà có chú ý, hoặc thiếu khối dán: " + out[-300:])
    # trợ lý chèn nhận xét của mình vào bản chép: máy cảnh báo, và lệnh so hai bản bỏ qua dòng đó (không báo khác biệt giả ở phần chữ ký)
    cham = TMP / "p5-ghichu"
    cham.mkdir(parents=True, exist_ok=True)
    (cham / "ban-chep.txt").write_text((thu / "ban-chep.txt").read_text(encoding="utf-8").rstrip("\n") + "\n\n[không có chữ ký hoặc ký nháy trong ảnh]\n", encoding="utf-8")
    code, out_g = chay("kiem_ban_chep.py", "--ban-chep", cham / "ban-chep.txt", "--so-trang", 2, "--ra", cham)
    can("[CHÚ Ý]" in out_g and "không phải nhãn hợp lệ" in out_g and "ghi-chu-anh.txt" in out_g, "nhận xét chèn trong bản chép mà không cảnh báo: " + out_g[-300:])
    code, out_g = chay("so_sanh_3_ban.py", "--v0", VIDU / "dich-vu-khach-sua-1.docx", "--v1", cham / "ban-chep.txt", "--ra", cham / "so")
    can(code == 0 and "không thấy chỗ nào khác" in out_g, "dòng nhận xét của trợ lý bị tính là khác biệt: " + out_g[:300])
    can("người dùng phải xem ảnh" in out or "người dùng phải xem ảnh" in out.lower(), "không nhắc người dùng đối chiếu với ảnh")
    cd = doc_json(ra / "can-doi-chieu.json")
    import kiem_ban_chep as KB
    nguon, _ = __import__("doc_tep").doc_van_ban(VIDU / "dich-vu-khach-sua-1.docx")
    dap_an = set()
    for b in nguon:
        for loai, rx in KB.MAU:
            if loai in ("tiền", "phần trăm", "ngày"):
                for m in rx.finditer(b["text"]):
                    dap_an.add((loai, re.sub(r"\s+", " ", m.group(0)).strip()))
    co = {(x["loai"], x["gia_tri"]) for x in cd["can_doi"]}
    thieu = sorted(dap_an - co)
    can(not thieu, "bảng đối chiếu thiếu các số có trong hợp đồng gốc: " + str(thieu[:4]))
    can(all(x["trang"] in (1, 2) for x in cd["can_doi"]) and {x["trang"] for x in cd["can_doi"]} == {1, 2}, "bảng đối chiếu không ghi số trang")
    can("[ ]" in (ra / "can-doi-chieu.md").read_text(encoding="utf-8"), "bảng đối chiếu thiếu cột người dùng tích")
    can((ra / "ban-chep-da-kiem.txt").exists(), "đạt mà không ghi ban-chep-da-kiem.txt")
    # bắt lỗi: thiếu một trang
    txt = (thu / "ban-chep.txt").read_text(encoding="utf-8")
    trang1 = txt.split("=== TRANG 2 ===")[0]
    (thu / "ban-chep-thieu.txt").write_text(trang1, encoding="utf-8")
    code, out = chay("kiem_ban_chep.py", "--ban-chep", thu / "ban-chep-thieu.txt", "--anh-quet", thu / "anh-quet.json", "--ra", TMP / "p5-thieu")
    can(code == 1 and "thiếu trang: 2" in out, "thiếu trang 2 mà bộ kiểm không bắt: " + cuoi(out))
    # bắt lỗi: số tiền bằng số khác số tiền bằng chữ
    sai = "=== TRANG 1 ===\n" + "Điều 3. Giá trị hợp đồng. Bên A thanh toán 50.000.000 đồng (Bốn mươi triệu đồng) cho Bên B trong vòng 10 ngày kể từ ngày nghiệm thu mỗi tháng, theo thỏa thuận của hai bên đã ghi.\n"
    (thu / "ban-chep-lech.txt").write_text(sai, encoding="utf-8")
    code, out = chay("kiem_ban_chep.py", "--ban-chep", thu / "ban-chep-lech.txt", "--so-trang", "1", "--ra", TMP / "p5-lech")
    can(code == 1 and "50.000.000" in out and "40.000.000" in out, "số và chữ lệch nhau mà không bị bắt: " + cuoi(out))
    dung = sai.replace("Bốn mươi triệu", "Năm mươi triệu")
    (thu / "ban-chep-dung.txt").write_text(dung, encoding="utf-8")
    code, out = chay("kiem_ban_chep.py", "--ban-chep", thu / "ban-chep-dung.txt", "--so-trang", "1", "--ra", TMP / "p5-dung")
    can(code == 0, "số khớp chữ mà vẫn báo lỗi: " + cuoi(out))
    can(doc_json(TMP / "p5-dung" / "can-doi-chieu.json")["so_tien_khop_so_va_chu"] == 1, "không đếm được cặp số và chữ khớp")
    # chỗ đánh dấu [không rõ] hiện ra trong bảng đối chiếu
    kr = dung.replace("10 ngày", "[không rõ] ngày")
    (thu / "ban-chep-kr.txt").write_text(kr, encoding="utf-8")
    code, out = chay("kiem_ban_chep.py", "--ban-chep", thu / "ban-chep-kr.txt", "--so-trang", "1", "--ra", TMP / "p5-kr")
    can(code == 0 and "[không rõ]" in out and "[CHÚ Ý]" in out, "chỗ [không rõ] không được báo: " + cuoi(out))
    # đọc số bằng chữ
    for chu, so in (("Năm mươi triệu đồng", 50000000), ("một tỷ hai trăm triệu đồng chẵn", 1200000000), ("Tám trăm nghìn đồng", 800000),
                    ("hai trăm linh năm nghìn đồng", 205000), ("mười lăm triệu năm trăm nghìn đồng", 15500000), ("ba mươi tư triệu đồng", 34000000)):
        can(so_chu.doc_so_bang_chu(chu) == so, f"đọc '{chu}' ra {so_chu.doc_so_bang_chu(chu)}, đáp án {so}")
    can(so_chu.doc_so_bang_chu("sáu trăm hai ba") is None and so_chu.doc_so_bang_chu("không rõ") is None, "chữ lạ phải trả None, không đoán")
    # đường ảnh chụp từng trang (hai ảnh, một tệp mỗi trang) và cắt dải, chỉ lấy một trang PDF
    ra2 = TMP / "p5-anh"
    code, out = chay("chuan_bi_anh_quet.py", VIDU / "anh-chup-lan-2", "--ra", ra2)
    can(code == 0, "xuất từ thư mục ảnh chụp lỗi: " + cuoi(out))
    t2 = ra2 / "anh-quet" / "anh-chup-lan-2"
    can(len(list(t2.glob("trang-*.png"))) == 2 and doc_json(t2 / "anh-quet.json")["loai"] == "anh", "thư mục ảnh chụp phải ra 2 ảnh trang")
    code, out = chay("chuan_bi_anh_quet.py", VIDU / "dich-vu-khach-sua-1-quet.pdf", "--ra", TMP / "p5-cat", "--cat", "2", "--trang", "2", "--lam-ro")
    can(code == 0, "--cat/--trang lỗi: " + cuoi(out))
    t3 = sorted((TMP / "p5-cat" / "anh-quet" / "dich-vu-khach-sua-1-quet").glob("trang-*.png"))
    can([p.name for p in t3] == ["trang-02-1.png", "trang-02-2.png"], "cắt 2 dải trang 2: " + str([p.name for p in t3]))
    code, out = chay("chuan_bi_anh_quet.py", VIDU / "dich-vu-khach-sua-1-quet.pdf", "--ra", TMP / "p5-x", "--trang", "9")
    can(code == 2 and "ngoài 1-2" in out, "--trang ngoài phạm vi không bị chặn")
    # trọn đường: bản lần 1 là bản chép từ ảnh quét, hai bản kia là Word: kết quả so ba bản giống hệt khi cả ba là Word
    code, out = so_ba(VIDU / "dich-vu-ban-goc.docx", ra / "ban-chep-da-kiem.txt", VIDU / "dich-vu-khach-sua-2.docx", TMP / "p5-3ban")
    can(code == 0, "so ba bản với bản chép lỗi: " + cuoi(out))
    a = doc_json(TMP / "p2" / "so-sanh-3-ban.json")
    b = doc_json(TMP / "p5-3ban" / "so-sanh-3-ban.json")
    can(a["dem_mau"] == b["dem_mau"] and a["tong_thay_doi"] == b["tong_thay_doi"], f"bản chép khác bản Word: {b['dem_mau']} so với {a['dem_mau']}")
    code, out = chay("checklist_hd.py", "--loai", "dich-vu", "--hop-dong", ra / "ban-chep-da-kiem.txt", "--ra", TMP / "p5-cl")
    can(code == 0 and "Checklist Dịch vụ" in out, "checklist trên bản chép lỗi: " + cuoi(out))
    # ảnh đưa thẳng vào so_sanh_3_ban hoặc checklist: dừng và chỉ đường sang chuẩn bị ảnh
    code, out = chay("checklist_hd.py", "--loai", "dich-vu", "--hop-dong", VIDU / "anh-chup-lan-2" / "trang-1.jpg", "--ra", TMP / "p5-anh-thang")
    can(code == 3 and "chuan_bi_anh_quet.py" in out, "ảnh đưa thẳng vào checklist không bị chặn đúng: " + cuoi(out))


# ---------------------------------------------------------------- L1, L2, L3: phần cơ bản (so hai bản, quét 8 nhóm, báo cáo rủi ro)
def test_l1():
    ra = TMP / "l1"
    code, out = chay("so_sanh.py", "--goc", VIDU / "dich-vu-ban-goc.docx", "--khach", VIDU / "dich-vu-khach-sua-1.docx", "--ra", ra)
    can(code == 0 and "Tổng số chỗ khác nhau:" in out, "so_sanh.py (cơ bản) lỗi: " + cuoi(out))
    js = doc_json(ra / "so-sanh.json")
    can(js["tong"] >= 10, f"so sánh hai bản chỉ thấy {js['tong']} chỗ")
    can(any("20%" in " ".join(i["so_them"]) for i in js["items"]), "hai bản: không bắt được số 20% khách thêm")
    can((ra / "bao-cao-so-sanh.docx").exists() and (ra / "bao-cao-so-sanh.md").exists(), "thiếu báo cáo so sánh hai bản")
    code, out = chay("soat_rui_ro.py", "--khach", VIDU / "dich-vu-khach-sua-1.docx", "--so-sanh", ra / "so-sanh.json", "--ra", ra)
    can(code == 0 and "Phạt và bồi thường:" in out, "soat_rui_ro.py (cơ bản) lỗi: " + cuoi(out))
    rr = doc_json(ra / "rui-ro-tu-khoa.json")
    can(len(rr["nhom"]) == 8 and any(g["bi_khach_bo_so_voi_ban_goc"] for g in rr["nhom"]), "quét 8 nhóm (cơ bản) thiếu nhóm hoặc không thấy chỗ khách bỏ")


def test_l2():
    ra = TMP / "l1"
    mau = (GOC / "assets" / "vi-du-bao-cao-da-dien.md").read_text(encoding="utf-8")
    js = doc_json(ra / "so-sanh.json")
    mau = re.sub(r"Tổng số chỗ khác nhau:\s*\d+", f"Tổng số chỗ khác nhau: {js['tong']}", mau)
    (ra / "bao-cao-rui-ro.md").write_text(mau, encoding="utf-8")
    code, out = chay("kiem_tra.py", "--goc", VIDU / "dich-vu-ban-goc.docx", "--khach", VIDU / "dich-vu-khach-sua-1.docx", "--ra", ra)
    can(code == 0 and "KET QUA: DAT" in cuoi(out), "kiem_tra.py (cơ bản) không đạt: " + cuoi(out))
    code, out = chay("md_sang_docx.py", ra / "bao-cao-rui-ro.md", ra / "bao-cao-rui-ro.docx")
    can(code == 0, "md_sang_docx.py (cơ bản) lỗi: " + cuoi(out))
    from docx import Document
    d = Document(str(ra / "bao-cao-rui-ro.docx"))
    can(sum(1 for p in d.paragraphs if p.style.name == "Heading 2") >= 8, "báo cáo Word cơ bản thiếu 8 nhóm")
    # kiểm báo cáo vẫn bắt báo cáo thiếu nhóm
    (ra / "thieu.md").write_text(mau.split("## 5.")[0], encoding="utf-8")
    code, out = chay("kiem_tra.py", "--goc", VIDU / "dich-vu-ban-goc.docx", "--khach", VIDU / "dich-vu-khach-sua-1.docx", "--ra", ra, "--bao-cao-rui-ro", "thieu.md")
    can(code == 1 and "Thiếu nhóm" in out, "kiem_tra.py không bắt báo cáo thiếu nhóm")


def test_l3():
    rac = [str(p.relative_to(GOC)) for p in GOC.rglob("*") if p.name == "__pycache__" or p.suffix == ".pyc"]
    can(not rac, "có __pycache__ trong thư mục skill: " + ", ".join(rac[:3]))
    thua = [str(p.relative_to(GOC)) for p in GOC.rglob("*") if p.name in (".DS_Store", "ket-qua")]
    can(not thua, "có tệp rác trong thư mục skill: " + ", ".join(thua[:3]))


CAC_TEST = [
    ("P1", "Checklist riêng cho 6 loại hợp đồng", test_p1),
    ("P2", "So ba bản theo từng điều khoản, kể cả chỗ sửa rồi sửa lại", test_p2),
    ("P3", "Báo cáo Word tô màu theo mức rủi ro kèm câu hỏi cho người có chuyên môn", test_p3),
    ("P4", "Đọc PDF có lớp chữ", test_p4),
    ("P5", "Ảnh quét: xuất ảnh để trợ lý AI đọc, bản chép được kiểm đủ trang và số", test_p5),
    ("L1", "Cơ bản: so hai bản và quét 8 nhóm điều khoản", test_l1),
    ("L2", "Cơ bản: kiểm báo cáo rủi ro và xuất Word", test_l2),
    ("L3", "Chạy xong không để __pycache__ trong thư mục skill", test_l3),
]


def main():
    global TMP
    ap = argparse.ArgumentParser(description="Bộ kiểm contract-review")
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    a = ap.parse_args()
    try:
        import docx  # noqa: F401
        import pypdfium2  # noqa: F401
        import PIL  # noqa: F401
    except ImportError as e:
        print("Thiếu thư viện: " + str(e) + ". Cài: pip install python-docx pypdfium2 pillow (Mac: dùng ~/skill-venv/bin/python, xem mục Cài đặt trong SKILL.md)")
        sys.exit(2)
    TMP = Path(tempfile.mkdtemp(prefix="kiem_shd_"))
    ket = []
    dat = hong = 0
    for ma, ten, fn in CAC_TEST:
        try:
            fn()
            print(f"ĐẠT       {ma} {ten}")
            ket.append({"ma": ma, "ten": ten, "ket_qua": "ĐẠT", "ly_do": "", "he_dieu_hanh": HE})
            dat += 1
        except subprocess.TimeoutExpired as e:
            print(f"CHƯA ĐẠT  {ma} {ten}: quá hạn giờ ({e.timeout} giây)")
            ket.append({"ma": ma, "ten": ten, "ket_qua": "CHƯA ĐẠT", "ly_do": "quá hạn giờ", "he_dieu_hanh": HE})
            hong += 1
        except Exception as e:  # noqa: BLE001
            ly = (str(e) or e.__class__.__name__).replace("\n", " ")[:300]
            print(f"CHƯA ĐẠT  {ma} {ten}: {ly}")
            ket.append({"ma": ma, "ten": ten, "ket_qua": "CHƯA ĐẠT", "ly_do": ly, "he_dieu_hanh": HE})
            hong += 1
    print(f"KẾT QUẢ: {dat} ĐẠT, {hong} CHƯA ĐẠT, 0 BỎ QUA")
    if a.json:
        Path(a.json).write_text(json.dumps(ket, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.giu:
        print("Giữ thư mục tạm:", TMP)
    else:
        shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(1 if hong else 0)


if __name__ == "__main__":
    main()
