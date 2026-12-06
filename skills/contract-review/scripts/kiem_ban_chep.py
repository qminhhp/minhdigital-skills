# -*- coding: utf-8 -*-
"""Kiểm bản chép tay từ ảnh quét (do trợ lý AI chép) và lập bảng cho NGƯỜI đối chiếu với ảnh.

  python scripts/kiem_ban_chep.py --ban-chep ket-qua/anh-quet/hop-dong/ban-chep.txt --ra ket-qua

Máy kiểm được: đủ trang, không còn chỗ chưa chép, trang không trống, số tiền viết bằng số khớp số tiền viết bằng chữ.
Máy KHÔNG kiểm được: chữ chép có đúng với ảnh hay không. Mọi số tiền, ngày, tỷ lệ, thời hạn được liệt kê trong
can-doi-chieu.md kèm số trang để người dùng mở ảnh và đối chiếu từng dòng.
Ra: can-doi-chieu.md, can-doi-chieu.json và (khi đạt) ban-chep-da-kiem.txt. Kết quả in trong khối "=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===" kèm dòng KET QUA: DAT hoặc KET QUA: KHONG DAT.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import re
from pathlib import Path

import _mo_rong_chung as C
import so_chu

RE_MARKER = re.compile(r"^\s*===\s*TRANG\s+(\d+)\s*===\s*$", re.I)
RE_KHONG_RO = re.compile(r"\[\s*(?:không rõ|\?)[^\]]*\]", re.I)
RE_CHUA_CHEP = re.compile(r"\[\s*CHƯA CHÉP\s*\]", re.I)
RE_CHU_KY = re.compile(r"^\s*\[(chữ ký|dấu|viết tay|con dấu|logo|hình)[^\]]*\]\s*$", re.I)

MAU = [
    ("tiền", re.compile(r"(?<![\d.,])\d{1,3}(?:[.,]\d{3})+(?![\d])(?:\s*(?:đồng|đ|vnđ|vnd))?|(?<![\d.,])\d+(?:[.,]\d+)?\s*(?:triệu|tỷ|nghìn|đồng|vnđ)", re.I)),
    ("phần trăm", re.compile(r"\d+(?:[.,]\d+)?\s*%")),
    ("ngày", re.compile(r"\d{1,2}\s*[/.-]\s*\d{1,2}\s*[/.-]\s*\d{2,4}|ngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4}", re.I)),
    ("thời hạn", re.compile(r"\d+\s*(?:ngày|tháng|năm|giờ|tuần)(?:\s+làm việc)?", re.I)),
    ("mã số", re.compile(r"(?<!\d)\d{10}(?:-\d{3})?(?!\d)|Số:\s*[\w./-]+", re.I)),
]


def loi_thoat(msg, ma=2):
    print("LỖI: " + msg)
    print(f"KET QUA: KHONG DAT - {msg}")
    sys.exit(ma)


def tach_trang(text):
    """Trả (list [(so, noi_dung)], phan_ngoai) theo dòng === TRANG n ===."""
    trang, ngoai, cur = [], [], None
    for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        m = RE_MARKER.match(ln)
        if m:
            cur = [int(m.group(1)), []]
            trang.append(cur)
        elif cur is None:
            if ln.strip():
                ngoai.append(ln)
        else:
            cur[1].append(ln)
    return [(so, "\n".join(nd).strip()) for so, nd in trang], ngoai


def doan_chua(text, vt, rong=60):
    """Dòng chứa chỗ tìm thấy (cắt bớt nếu quá dài)."""
    d = text.rfind("\n", 0, vt) + 1
    c = text.find("\n", vt)
    c = len(text) if c < 0 else c
    dong = re.sub(r"\s+", " ", text[d:c]).strip()
    if len(dong) > 2 * rong:
        v = vt - d
        a = max(0, v - rong)
        dong = ("..." if a else "") + dong[a:a + 2 * rong] + "..."
    return dong


def liet_ke_can_doi(trang):
    """Danh sách mục cần đối chiếu: (trang, loai, gia_tri, doan_chua) không trùng trong cùng trang."""
    ds = []
    for so, nd in trang:
        da = set()
        span_ngay = []
        for loai, rx in MAU:
            for m in rx.finditer(nd):
                if loai == "ngày":
                    span_ngay.append(m.span())
                elif loai == "thời hạn" and any(s <= m.start() < e for s, e in span_ngay):
                    continue  # '02 tháng', '11 năm' nằm trong một ngày đầy đủ
                gt = re.sub(r"\s+", " ", m.group(0)).strip()
                khoa = (loai, gt)
                if khoa in da:
                    continue
                da.add(khoa)
                ds.append({"trang": so, "loai": loai, "gia_tri": gt, "doan": doan_chua(nd, m.start())})
        for m in RE_KHONG_RO.finditer(nd):
            ds.append({"trang": so, "loai": "không rõ", "gia_tri": m.group(0), "doan": doan_chua(nd, m.start())})
    return ds


def main():
    ap = argparse.ArgumentParser(description="Kiểm bản chép từ ảnh quét và lập bảng đối chiếu")
    ap.add_argument("--ban-chep", required=True, help="ban-chep.txt đã được chép chữ")
    ap.add_argument("--anh-quet", help="anh-quet.json do chuan_bi_anh_quet.py tạo (mặc định: cạnh bản chép)")
    ap.add_argument("--so-trang", type=int, help="số trang cần có, dùng khi không có anh-quet.json")
    ap.add_argument("--ra", default="ket-qua", help="thư mục ghi can-doi-chieu.* (mặc định ket-qua)")
    ap.add_argument("--bo-qua-lech-so-chu", action="store_true",
                    help="chỉ dùng sau khi NGƯỜI đã xem ảnh và xác nhận hợp đồng gốc tự ghi lệch số và chữ")
    a = ap.parse_args()

    p = Path(a.ban_chep)
    if not p.is_file():
        loi_thoat(f"không thấy {p}. Chạy chuan_bi_anh_quet.py trước để tạo bản chép trống.")
    raw = p.read_bytes()
    try:
        text = C.nfc(raw.decode("utf-8-sig"))
    except UnicodeDecodeError:
        loi_thoat(f"{p.name} không phải UTF-8. Mở bằng Notepad, Lưu thành, chọn mã hóa UTF-8.")

    can = None
    mf = Path(a.anh_quet) if a.anh_quet else p.parent / "anh-quet.json"
    if a.so_trang:   # tham số tự nêu thì ưu tiên hơn anh-quet.json
        can = list(range(1, a.so_trang + 1))
    elif mf.is_file():
        info = C.doc_json(mf)
        can = [t["so"] for t in info["trang"]]

    trang, ngoai = tach_trang(text)
    loi_ds, chu_y = [], []
    co = [so for so, _ in trang]
    if not trang:
        loi_ds.append("không có dòng === TRANG n === nào")
    if ngoai:
        loi_ds.append(f"có chữ nằm ngoài các trang (trước dòng === TRANG ===): '{ngoai[0][:40]}'")
    trung = sorted({x for x in co if co.count(x) > 1})
    if trung:
        loi_ds.append("trang bị lặp: " + ", ".join(map(str, trung)))
    if can is not None:
        thieu = [x for x in can if x not in co]
        thua = [x for x in co if x not in can]
        if thieu:
            loi_ds.append("thiếu trang: " + ", ".join(map(str, thieu)) + " (đủ trang là trang " + ", ".join(map(str, can)) + ")")
        if thua:
            loi_ds.append("có trang không có trong ảnh: " + ", ".join(map(str, thua)))
    elif co and co != list(range(1, len(co) + 1)):
        chu_y.append("không có anh-quet.json hoặc --so-trang nên chỉ kiểm được các trang đánh số liên tục từ 1")
        loi_ds.append("số trang không liên tục từ 1: " + ", ".join(map(str, co)))
    if co and co != sorted(co):
        loi_ds.append("các dòng === TRANG n === không theo thứ tự tăng dần")

    for so, nd in trang:
        if RE_CHUA_CHEP.search(nd):
            loi_ds.append(f"trang {so} còn dòng [CHƯA CHÉP]")
            continue
        tu = len(re.findall(r"\w+", RE_KHONG_RO.sub("", nd), re.U))
        if tu == 0:
            loi_ds.append(f"trang {so} trống")
        elif tu < 25 and not any(RE_CHU_KY.match(x) for x in nd.split("\n")):
            chu_y.append(f"trang {so} chỉ có {tu} từ: kiểm lại xem có chép thiếu không (trang chỉ có chữ ký thì ghi [chữ ký])")

    # nhãn lạ trong ngoặc vuông: bản chép chỉ gồm chữ có trong ảnh; nhận xét của trợ lý thuộc về ghi-chu-anh.txt
    for so, nd in trang:
        la = [m.group(0) for m in re.finditer(r"\[[^\]\n]+\]", nd) if not re.match(r"\[\s*(?:không rõ|\?|CHƯA CHÉP)", m.group(0), re.I)]
        for x in la[:3]:
            chu_y.append(f"trang {so} có dòng trong ngoặc vuông không phải nhãn hợp lệ: '{x[:80]}'. Bản chép CHỈ gồm chữ có trong ảnh; nhận xét về chữ ký, dấu, "
                         "chỗ khó đọc ghi vào ghi-chu-anh.txt. Chỉ được dùng [không rõ] (lệnh so hai bản bỏ qua dòng nhãn lạ khi so)")
        if len(la) > 3:
            chu_y.append(f"trang {so} còn {len(la) - 3} nhãn lạ trong ngoặc vuông nữa")

    # trang dài ngắn bất thường so với các trang khác: dễ là chép dồn hoặc chia sai ranh giới trang
    dem_tu = {so: len(re.findall(r"\w+", RE_KHONG_RO.sub("", nd), re.U)) for so, nd in trang if not RE_CHUA_CHEP.search(nd)}
    if len(dem_tu) >= 2 and all(v > 0 for v in dem_tu.values()):
        ln, nn = max(dem_tu, key=dem_tu.get), min(dem_tu, key=dem_tu.get)
        if dem_tu[ln] > 2.5 * dem_tu[nn] and dem_tu[ln] - dem_tu[nn] >= 60:
            chu_y.append(f"trang {ln} có {dem_tu[ln]} từ còn trang {nn} chỉ {dem_tu[nn]} từ: dài ngắn lệch nhiều. Mở ảnh xem chữ có bị chép nhầm trang không "
                         "(ví dụ tiêu đề Điều ở cuối trang này, thân ở đầu trang sau mà bản chép dồn cả vào một trang). Trang cuối ngắn vì hết hợp đồng thì bỏ qua chú ý này")

    # số bằng số và số bằng chữ
    lech = []
    khong_doc = 0
    ok_cap = 0
    for so, nd in trang:
        for c in so_chu.cap_so_va_chu(nd):
            if c["khop"] is True:
                ok_cap += 1
            elif c["khop"] is False:
                lech.append({"trang": so, "so": c["so"], "chu": c["chu"], "gia_tri_chu": c["gia_tri_chu"]})
            else:
                khong_doc += 1
    if lech and not a.bo_qua_lech_so_chu:
        for l in lech:
            loi_ds.append(f"trang {l['trang']}: số {dau_cham(l['so'])} đồng nhưng chữ '{l['chu']}' đọc ra {dau_cham(l['gia_tri_chu'])}. "
                          "Mở ảnh xem chép sai hay hợp đồng gốc tự lệch")
    elif lech:
        chu_y.append(f"đã bỏ qua {len(lech)} chỗ số và chữ lệch nhau theo xác nhận của người dùng")
    if khong_doc:
        chu_y.append(f"{khong_doc} số tiền bằng chữ máy không đọc ra số được, người dùng tự đối chiếu số này")

    can_doi = liet_ke_can_doi(trang)
    khong_ro = [x for x in can_doi if x["loai"] == "không rõ"]
    if khong_ro:
        chu_y.append(f"{len(khong_ro)} chỗ được đánh dấu [không rõ]: người dùng phải mở ảnh trang đó và điền")

    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    L = ["# Bảng đối chiếu bản chép với ảnh", "",
         "Bản chép này do trợ lý AI đọc ảnh rồi gõ lại. Máy không đọc được ảnh nên KHÔNG biết chữ chép có đúng không.",
         "Hãy mở ảnh từng trang và tích vào cột cuối sau khi so từng dòng. Số tiền, ngày, tỷ lệ, thời hạn sai một chữ số là sai cả hợp đồng.", "",
         "| Trang | Loại | Giá trị trong bản chép | Đoạn chứa | Đã so với ảnh |", "|---|---|---|---|---|"]
    for x in can_doi:
        L.append(f"| {x['trang']} | {x['loai']} | {x['gia_tri'].replace('|', '/')} | {x['doan'].replace('|', '/')} | [ ] |")
    L += ["", f"Số tiền khớp cả số lẫn chữ: {ok_cap} chỗ (máy tự đối chiếu hai cách ghi, chưa đủ để tin là đúng với ảnh)."]
    (ra / "can-doi-chieu.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    C.ghi_json(ra / "can-doi-chieu.json", {"ban_chep": p.name, "so_trang": len(trang), "can_doi": can_doi, "lech_so_chu": lech,
                                          "so_tien_khop_so_va_chu": ok_cap, "chu_y": chu_y, "loi": loi_ds})

    khoi = [("[CHÚ Ý] " + m) for m in chu_y] + [("[LỖI] " + m) for m in loi_ds]
    khoi.append(f"Đã lập bảng đối chiếu: {ra / 'can-doi-chieu.md'} ({len(can_doi)} dòng)")
    khoi.append("Máy chỉ kiểm đủ trang và số khớp chữ. Chữ chép có đúng với ảnh hay không thì người dùng phải xem ảnh, theo bảng đối chiếu.")
    if loi_ds:
        khoi.append(f"KET QUA: KHONG DAT - {len(loi_ds)} lỗi, mỗi lỗi một dòng [LỖI] trong khối này")
    else:
        khoi.append("KET QUA: DAT" + (f" - còn {len(chu_y)} chú ý" if chu_y else ""))
    print("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")
    for x in khoi:
        print(x)
    print("=== HẾT KHỐI DÁN ===")
    if loi_ds:
        print("Việc cần làm: sửa ban-chep.txt (mở ảnh trang liên quan) rồi chạy lại lệnh kiểm này.")
        sys.exit(1)
    da = ra / "ban-chep-da-kiem.txt"
    da.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    print("FILE RA:", da)
    C.in_buoc_tiep(C.lenh("doc_tep.py", da, "--ra", a.ra),
                   "(hoặc dùng thẳng tệp này làm bản hợp đồng trong so_sanh_3_ban.py hay checklist_hd.py)")


def dau_cham(n):
    return f"{n:,}".replace(",", ".")


if __name__ == "__main__":
    main()
