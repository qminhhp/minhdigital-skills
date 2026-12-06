# -*- coding: utf-8 -*-
"""Chuẩn bị hợp đồng dạng ảnh (PDF ảnh quét, ảnh chụp, ảnh quét) để TRỢ LÝ AI đọc và chép lại thành chữ.

  python scripts/chuan_bi_anh_quet.py hop-dong-quet.pdf --ra ket-qua
  python scripts/chuan_bi_anh_quet.py thu-muc-anh-chup --ra ket-qua
  python scripts/chuan_bi_anh_quet.py trang1.jpg trang2.jpg --ra ket-qua

Máy KHÔNG đọc chữ trong ảnh (không OCR). Việc của lệnh này là:
  1. xuất mỗi trang thành một ảnh PNG đủ lớn, đúng chiều, đặt tên theo thứ tự;
  2. tạo tệp ban-chep.txt có sẵn dòng === TRANG n === cho từng trang, để trợ lý AI xem ảnh rồi chép chữ vào;
  3. ghi anh-quet.json (số trang, kích thước) để bước kiểm biết đủ trang chưa.
Sau đó chạy kiem_ban_chep.py để kiểm đủ trang và lập bảng số tiền, ngày, tỷ lệ để NGƯỜI đối chiếu với ảnh.
Mã thoát: 0 xong, 2 sai đầu vào hoặc thiếu thư viện.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import re
from pathlib import Path

import _mo_rong_chung as C

DUOI_ANH = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp")
CANH_DAI_TOI_DA = 2000


def loi(msg, ma=2):
    print("LỖI: " + msg)
    sys.exit(ma)


def sap_xep_tu_nhien(ds):
    def khoa(p):
        return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", p.name)]
    return sorted(ds, key=khoa)


def doc_danh_sach_trang(txt, tong):
    """'1,3-4' -> [1,3,4]. Trang ngoài phạm vi thì lỗi."""
    ds = []
    for phan in re.split(r"[,;\s]+", (txt or "").strip()):
        if not phan:
            continue
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", phan)
        if not m:
            loi(f"--trang '{txt}' không đúng dạng 1,3-4")
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if a < 1 or b < a or b > tong:
            loi(f"--trang {phan} nằm ngoài 1-{tong} (PDF có {tong} trang)")
        ds += list(range(a, b + 1))
    return sorted(set(ds))


def lam_ro(img):
    from PIL import ImageFilter, ImageOps
    g = ImageOps.autocontrast(img.convert("L"), cutoff=1)
    return g.filter(ImageFilter.UnsharpMask(radius=2, percent=120, threshold=3)).convert("RGB")


def thu_nho(img):
    from PIL import Image
    w, h = img.size
    cd = max(w, h)
    if cd > CANH_DAI_TOI_DA:
        k = CANH_DAI_TOI_DA / cd
        img = img.resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS)
    return img


def cat_ngang(img, n):
    w, h = img.size
    phan = h / n
    chong = int(0.08 * h)
    out = []
    for i in range(n):
        t = max(0, int(i * phan) - (chong if i else 0))
        d = min(h, int((i + 1) * phan) + (chong if i < n - 1 else 0))
        out.append(img.crop((0, t, w, d)))
    return out


def main():
    ap = argparse.ArgumentParser(description="Xuất trang thành ảnh để trợ lý AI đọc và chép")
    ap.add_argument("nguon", nargs="+", help="một PDF, một thư mục ảnh, hoặc nhiều tệp ảnh")
    ap.add_argument("--ra", default="ket-qua", help="thư mục làm việc (mặc định ket-qua)")
    ap.add_argument("--ten", help="tên thư mục con trong ket-qua/anh-quet (mặc định lấy từ tên tệp)")
    ap.add_argument("--trang", help="chỉ lấy các trang này của PDF, ví dụ 1,3-4 (dùng khi PDF chỉ vài trang là ảnh)")
    ap.add_argument("--dpi", type=int, default=150, help="độ phân giải khi xuất trang PDF (mặc định 150)")
    ap.add_argument("--cat", type=int, default=1, help="cắt mỗi trang thành N dải ngang có chồng nhau để chữ nhỏ đọc rõ hơn (mặc định 1)")
    ap.add_argument("--lam-ro", action="store_true", help="đổi ảnh xám, tăng tương phản, làm nét (dùng cho ảnh mờ, nền xám)")
    a = ap.parse_args()
    try:
        from PIL import Image, ImageOps
    except ImportError:
        loi("Thiếu thư viện pillow. Cài bằng: pip install pillow pypdfium2 (Mac nếu báo externally-managed-environment thì dùng ~/skill-venv, xem mục Cài đặt trong SKILL.md)")
    if not 1 <= a.cat <= 6:
        loi("--cat chỉ nhận từ 1 đến 6")
    if not 72 <= a.dpi <= 300:
        loi("--dpi chỉ nhận từ 72 đến 300")

    nguon = [Path(x) for x in a.nguon]
    for p in nguon:
        if not p.exists():
            loi(f"Không thấy {p}. Kiểm lại đường dẫn (có dấu cách thì đặt trong nháy kép).")
    pdfs = [p for p in nguon if p.suffix.lower() == ".pdf"]
    anh = []
    for p in nguon:
        if p.is_dir():
            anh += sap_xep_tu_nhien([x for x in p.iterdir() if x.suffix.lower() in DUOI_ANH and not x.name.startswith(".")])
        elif p.suffix.lower() in DUOI_ANH:
            anh.append(p)
    if pdfs and anh or len(pdfs) > 1:
        loi("Mỗi lần chỉ một PDF, hoặc chỉ các tệp ảnh của một hợp đồng. Chạy riêng cho từng hợp đồng.")
    if not pdfs and not anh:
        loi("Không có PDF hoặc ảnh (.jpg .png .tif .bmp .webp) nào trong đầu vào.")

    goc = pdfs[0] if pdfs else (nguon[0] if nguon[0].is_dir() else Path(anh[0]).parent)
    ten = a.ten or re.sub(r"[\\/:*?\"<>|\s]+", "-", (goc.stem if goc.is_file() else goc.name)).strip("-") or "hop-dong"
    thu_muc = Path(a.ra) / "anh-quet" / ten
    thu_muc.mkdir(parents=True, exist_ok=True)
    for cu in thu_muc.glob("trang-*.png"):
        cu.unlink()

    trang = []  # (so_trang_goc, PIL image)
    if pdfs:
        try:
            import pypdfium2 as pdfium
        except ImportError:
            loi("Thiếu thư viện pypdfium2. Cài bằng: pip install pypdfium2 pillow (Mac nếu báo externally-managed-environment thì dùng ~/skill-venv)")
        try:
            pdf = pdfium.PdfDocument(str(pdfs[0]))
        except Exception as e:  # noqa: BLE001
            loi(f"Không mở được {pdfs[0]}: {e}")
        tong = len(pdf)
        chon = doc_danh_sach_trang(a.trang, tong) if a.trang else list(range(1, tong + 1))
        for so in chon:
            img = pdf[so - 1].render(scale=a.dpi / 72).to_pil().convert("RGB")
            trang.append((so, img))
        loai = "pdf"
    else:
        if a.trang:
            loi("--trang chỉ dùng cho PDF")
        for i, p in enumerate(anh, start=1):
            try:
                img = Image.open(p)
                img = ImageOps.exif_transpose(img).convert("RGB")  # đúng chiều theo thông tin của máy ảnh
            except Exception as e:  # noqa: BLE001
                loi(f"Không mở được ảnh {p.name}: {e}. Ảnh hỏng hoặc không đúng định dạng.")
            trang.append((i, img))
        tong = len(anh)
        loai = "anh"

    muc = []
    for so, img in trang:
        img = thu_nho(img)
        if a.lam_ro:
            img = lam_ro(img)
        phan = cat_ngang(img, a.cat)
        tep = []
        for k, im in enumerate(phan, start=1):
            ten_tep = f"trang-{so:02d}.png" if a.cat == 1 else f"trang-{so:02d}-{k}.png"
            im.save(thu_muc / ten_tep, "PNG")
            tep.append({"tep": ten_tep, "rong": im.size[0], "cao": im.size[1]})
        muc.append({"so": so, "cac_anh": tep})

    ghi = ["=== TRANG %d ===\n[CHƯA CHÉP]\n" % m["so"] for m in muc]
    (thu_muc / "ban-chep.txt").write_text("\n".join(ghi), encoding="utf-8")
    manifest = {"nguon": goc.name, "loai": loai, "so_trang_nguon": tong, "dpi": a.dpi, "cat": a.cat, "lam_ro": a.lam_ro,
                "trang": muc, "ngay": C.ngay_hom_nay()}
    C.ghi_json(thu_muc / "anh-quet.json", manifest)
    huong = (
        "CÁCH CHÉP (dành cho trợ lý AI)\n"
        "0. CHÉP TỪ ẢNH TRƯỚC. Trong lúc chép, KHÔNG mở bản chữ (.docx, .pdf có lớp chữ, .txt) của bất kỳ bản hợp đồng nào khác, kể cả bản mà sau đó người dùng muốn so. "
        "Mở bản chữ rồi mới chép thì không phân biệt được là đã đọc ảnh hay chép lại từ bản kia. Chép xong, kiểm xong mới được so với bản khác.\n"
        "1. Mở từng ảnh theo thứ tự, đọc kỹ rồi chép chữ vào ban-chep.txt, thay cho dòng [CHƯA CHÉP] của đúng trang.\n"
        "2. Giữ nguyên dòng === TRANG n === (n là số trang). Không xóa, không thêm trang. Giữ ĐÚNG ranh giới trang: chữ nằm ở trang nào trong ảnh thì chép vào trang đó. "
        "Tiêu đề Điều ở cuối trang 1 mà thân điều ở đầu trang 2 thì tiêu đề chép ở cuối trang 1, thân chép ở đầu trang 2, không dồn cả vào một trang.\n"
        "3. ban-chep.txt CHỈ gồm chữ có trong ảnh, nguyên văn từng chữ, từng con số, kể cả chỗ có vẻ sai. Không sửa lỗi chính tả của hợp đồng, không tóm tắt, không thêm chữ, "
        "không chèn nhận xét của bạn vào bản chép (ví dụ '[không thấy chữ ký]', '[có dấu đỏ]'): chèn như vậy máy sẽ tính là chữ của hợp đồng và báo khác biệt giả khi so.\n"
        "4. Hết một đoạn thì để một dòng trống. Tiêu đề Điều đứng riêng một dòng (ví dụ: Điều 4. Phạt vi phạm). Số thứ tự 4.1., 1.2. giữ đầu dòng.\n"
        "5. Bảng: mỗi hàng một dòng, các ô cách nhau dấu |. Ô trống bỏ qua.\n"
        "6. Chữ nào không đọc chắc thì chép [không rõ] (hoặc [không rõ: đoán là ...]). Không đoán rồi chép như thật, nhất là số tiền, ngày, tỷ lệ, số ngày. "
        "Ngoài [không rõ] (và [CHƯA CHÉP] của bản trống), KHÔNG dùng thêm nhãn nào trong ngoặc vuông.\n"
        "7. Chữ ký, ký nháy, con dấu, chữ viết tay không đọc được: KHÔNG chép vào bản chép. Ghi nhận xét vào tệp riêng ghi-chu-anh.txt (cạnh ban-chep.txt): trang nào, thấy gì "
        "(có chữ ký, ký nháy, dấu hay không, chỗ khó đọc). Nếu người dùng hỏi về chữ ký, ký nháy hoặc con dấu thì xem lại ảnh từng trang và báo rõ: có thấy hay không, ở trang nào. "
        "Máy không kiểm được các thứ này.\n"
        "8. Số trang in ở chân trang hay đầu trang (1, 2, Trang 1/2) thì bỏ qua, không chép.\n"
        "9. Số tiền ghi cả bằng số lẫn bằng chữ thì chép cả hai; máy sẽ đối chiếu hai cách ghi.\n"
        "10. Chép xong chạy kiem_ban_chep.py, rồi đưa người dùng bảng can-doi-chieu.md để họ xem ảnh đối chiếu các số, và dán nguyên khối kết quả kiểm cho họ.\n"
        "11. Lời kết luận cho người dùng: nói 'bản chép không thấy khác' (hoặc nêu chỗ khác) kèm lời nhắc đối chiếu số liệu với ảnh theo can-doi-chieu.md. "
        "Không dùng các chữ 'tuyệt đối', 'chắc chắn', 'đảm bảo giống 100%'.\n"
    )
    (thu_muc / "ghi-chu-anh.txt").write_text(
        "GHI CHÚ VỀ ẢNH (của trợ lý AI, KHÔNG phải chữ của hợp đồng; không đưa nội dung tệp này vào ban-chep.txt)\n"
        "Ghi theo trang: trang nào, thấy chữ ký, ký nháy, con dấu, chữ viết tay hay chỗ khó đọc ở đâu; không thấy thì ghi 'không thấy'.\n\n", encoding="utf-8")
    (thu_muc / "huong-dan-chep.txt").write_text(huong, encoding="utf-8")

    print(f"Đã xuất {len(muc)} trang thành ảnh trong: {thu_muc}")
    for m in muc:
        for t in m["cac_anh"]:
            print(f"  trang {m['so']}: {thu_muc / t['tep']}  ({t['rong']}x{t['cao']})")
    print(f"Bản chép trống: {thu_muc / 'ban-chep.txt'}")
    print(f"Cách chép: {thu_muc / 'huong-dan-chep.txt'}")
    print(f"Nhận xét về ảnh (chữ ký, dấu, chỗ khó đọc) ghi vào: {thu_muc / 'ghi-chu-anh.txt'} (không ghi vào ban-chep.txt)")
    print("VIỆC CỦA TRỢ LÝ AI: mở từng ảnh ở trên (đọc thật, đừng đoán), chép chữ vào ban-chep.txt đúng trang, rồi chạy bước kiểm.")
    C.in_buoc_tiep(C.lenh("kiem_ban_chep.py", "--ban-chep", thu_muc / "ban-chep.txt", "--ra", a.ra))


if __name__ == "__main__":
    main()
