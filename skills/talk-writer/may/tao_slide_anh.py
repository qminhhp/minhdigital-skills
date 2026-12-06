# -*- coding: utf-8 -*-
"""P1. Slide ảnh từ kịch bản: mỗi slide trong kịch bản thành một ảnh PNG 1920x1080.

  python3 tao_slide_anh.py bai-noi/noidung.py [--ra bai-noi/slide] [--anh bai-noi/anh]
                           [--bang-mau xanh-dem] [--font duong/dan/phong.ttf] [--khong-kiem]

- Chữ lấy từ cột "chữ trên slide" của kịch bản, to, có dấu tiếng Việt, tự xuống dòng, không tràn khung.
- Quá 7 từ: cảnh báo (vẫn vẽ, chữ nhỏ lại cho vừa).
- Có ảnh người dùng đặt ở anh/<khoá>.png (hoặc .jpg .jpeg .webp): cắt cho vừa khung 16:9, phủ lớp tối, chữ trắng lên trên.
  Chưa có ảnh: nền màu trơn theo bảng màu của bài (mỗi phần một màu).
- Ghi mo-ta-hinh.md: câu mô tả hình cho từng slide còn thiếu ảnh, để nhờ công cụ vẽ ảnh bất kỳ.
  Skill KHÔNG tự gọi dịch vụ vẽ ảnh nào.
- Cuối cùng chạy kiem_slide.py (đủ số ảnh, đúng kích thước, chữ không tràn, slide bật nào cũng có ảnh).
Mã thoát: 0 đạt, 2 kiểm có lỗi, 3 thiếu Pillow hoặc phông, 1 lỗi khác."""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import re
from itertools import combinations
from pathlib import Path

import ban_mo_rong as bp

DO_TOI = 0.55          # độ phủ tối lên ảnh nền
PHAN_MO_RONG = (".png", ".jpg", ".jpeg", ".webp")
def thong_diep_pillow():
    return "Thiếu thư viện Pillow. Cài vào đúng Python đang chạy: " + bp.lenh_pip("pillow")


def can_pillow():
    try:
        import PIL  # noqa: F401
    except ImportError:
        raise bp.LoiPro(thong_diep_pillow())


DAU_NGAN = "·•|–—-+/→,"          # dấu ngăn: không để dòng nào bắt đầu hoặc kết thúc bằng chúng
CUOI_CAU = ".?!:…"               # dấu kết câu (kể cả dấu hai chấm): chỗ ngắt dòng tốt nhất
CO_THU_NHO_TOI_DA = 0.85         # được thu nhỏ chữ tới 85% cỡ lớn nhất để ngắt ở chỗ tốt hơn


def tach_muc(chu):
    """Tách chữ thành các mục (từ, dấu ngăn đi sau từ). Dấu ngăn đứng riêng (·, |, –...) hoặc dính cuối từ (gì,)
    được tách ra khỏi từ; dấu ngăn ở đầu chữ bị bỏ."""
    ra = []
    for t in chu.split():
        if all(c in DAU_NGAN for c in t):
            if ra:
                ra[-1]["sep"] += " " + t
            continue
        m = re.match(r"^(.*?[^" + re.escape(DAU_NGAN) + r"])([" + re.escape(DAU_NGAN) + r"]+)$", t)
        if m:
            ra.append(dict(txt=m.group(1), sep=m.group(2)))
        else:
            ra.append(dict(txt=t, sep=""))
    return ra


def chu_dong(muc, a, b):
    """Chữ của dòng gồm các mục a..b-1; dấu ngăn của mục cuối bị bỏ (không kết thúc dòng bằng dấu ngăn)."""
    return " ".join(x["txt"] + (x["sep"] if i < b - 1 else "") for i, x in enumerate(muc[a:b], start=a))


def muc_do_ngat(muc, c):
    """Chất lượng chỗ ngắt ngay sau mục c-1: 0 sau dấu kết câu (. ? ! :), 1 tại dấu ngăn, 2 khoảng trắng thường."""
    x = muc[c - 1]
    if x["txt"][-1] in CUOI_CAU:
        return 0
    return 1 if x["sep"] else 2


def so_dong_it_nhat(f, muc, rong):
    n, dau = 1, 0
    for i in range(1, len(muc) + 1):
        if f.getlength(chu_dong(muc, dau, i)) > rong and i - dau > 1:
            n += 1
            dau = i - 1
    return n


def cach_chia_tot_nhat(f, muc, rong, n_dong, max_dong):
    """Cách chia tốt nhất ở một cỡ chữ: thử số dòng ít nhất và nhiều hơn một dòng. Thứ tự ưu tiên chỗ ngắt:
    sau dấu kết câu, rồi tại dấu ngăn (bỏ dấu ngăn ở chỗ ngắt), cuối cùng khoảng trắng thường; cùng mức thì
    chọn cách các dòng cân nhất (dòng dài nhất ngắn nhất); chỉ thêm một dòng khi bài vốn đã nhiều dòng. Trả về (khoá so sánh, các dòng) hoặc None nếu không cách nào vừa chiều rộng."""
    m = len(muc)
    cache = {}

    def rong_dong(a, b):
        if (a, b) not in cache:
            cache[(a, b)] = f.getlength(chu_dong(muc, a, b))
        return cache[(a, b)]
    tot = None
    for n in range(n_dong, min(n_dong + (1 if n_dong >= 2 else 0), max_dong, m) + 1):
        if n == 1:
            moc_ds = [(0, m)]
        else:
            moc_ds = [(0,) + c + (m,) for c in combinations(range(1, m), n - 1)]
        for moc in moc_ds:
            w = [rong_dong(moc[k], moc[k + 1]) for k in range(n)]
            if max(w) > rong:
                continue
            mdo = [muc_do_ngat(muc, c) for c in moc[1:-1]]
            khoa = (mdo.count(2), mdo.count(1), max(w), sum(x * x for x in w), n)
            if tot is None or khoa < tot[0]:
                tot = (khoa, moc)
    if tot is None:
        return None
    moc = tot[1]
    return tot[0], [chu_dong(muc, moc[k], moc[k + 1]) for k in range(len(moc) - 1)]


def vua_khung(ImageFont, duong_font, chu, hop_rong, hop_cao, co_max=170, co_min=60, max_dong=4):
    """Chọn cỡ chữ và cách ngắt dòng. Trước hết tìm cỡ lớn nhất mà chữ vừa hộp; rồi cho phép thu nhỏ tới 85% nếu
    nhờ đó ngắt được ở chỗ tốt hơn (dấu kết câu > dấu ngăn > khoảng trắng). Trả về (cỡ, các dòng, cao dòng, vừa?)."""
    muc = tach_muc(chu)
    if not muc:
        return co_min, [], int(co_min * 1.22), True

    def thu(co):
        f = ImageFont.truetype(duong_font, co)
        lh = int(co * 1.22)
        n = so_dong_it_nhat(f, muc, hop_rong)
        if n > max_dong or n * lh > hop_cao:
            return None
        kq = cach_chia_tot_nhat(f, muc, hop_rong, n, min(max_dong, hop_cao // lh))
        return (kq[0], kq[1], lh) if kq else None
    co_lon = None
    for co in range(co_max, co_min - 1, -4):
        if thu(co) is not None:
            co_lon = co
            break
    if co_lon is None:
        f = ImageFont.truetype(duong_font, co_min)
        # không vừa dù nhỏ hết cỡ: ngắt tham lam để người dùng thấy rõ chỗ tràn
        dong, dau = [], 0
        for i in range(1, len(muc) + 1):
            if f.getlength(chu_dong(muc, dau, i)) > hop_rong and i - dau > 1:
                dong.append(chu_dong(muc, dau, i - 1))
                dau = i - 1
        dong.append(chu_dong(muc, dau, len(muc)))
        return co_min, dong, int(co_min * 1.22), False
    tot = None
    for co in range(co_lon, max(co_min, int(co_lon * CO_THU_NHO_TOI_DA)) - 1, -4):
        r = thu(co)
        if r is None:
            continue
        lop = r[0][:2]                      # (số chỗ ngắt thường, số chỗ ngắt tại dấu ngăn)
        if tot is None or lop < tot[0]:
            tot = (lop, co, r[1], r[2])
    return tot[1], tot[2], tot[3], True


def tim_anh(thu_muc_anh, khoa):
    if not thu_muc_anh:
        return None
    d = Path(thu_muc_anh)
    if not d.is_dir():
        return None
    for ext in PHAN_MO_RONG:
        for cand in (d / (khoa + ext), d / (khoa + ext.upper())):
            if cand.exists():
                return cand
    return None


def ve_slide(chu, duong_font, nen_rgb=None, anh=None):
    """Vẽ một slide. Trả về (ảnh PIL, thông tin bố cục)."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    x0, y0, x1, y1 = bp.HOP_CHU
    co, dong, lh, vua = vua_khung(ImageFont, duong_font, chu, x1 - x0, y1 - y0)
    f = ImageFont.truetype(duong_font, co)
    if anh is not None:
        im = Image.open(anh)
        im = ImageOps.exif_transpose(im).convert("RGB")
        im = ImageOps.fit(im, (bp.W, bp.H), method=Image.LANCZOS, centering=(0.5, 0.5))
        im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), DO_TOI)
        mau_chu, vien, sw = (255, 255, 255), (0, 0, 0), max(2, co // 18)
        nen_luu = None
    else:
        im = Image.new("RGB", (bp.W, bp.H), nen_rgb)
        mau_chu, vien, sw = bp.mau_chu_tren(nen_rgb), None, 0
        nen_luu = list(nen_rgb)
    dr = ImageDraw.Draw(im)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ux0 = uy0 = 10 ** 6
    ux1 = uy1 = -10 ** 6
    n = len(dong)
    for i, d in enumerate(dong):
        yc = cy + (i - (n - 1) / 2) * lh
        kw = dict(font=f, anchor="mm")
        if sw:
            kw.update(stroke_width=sw)
        dr.text((cx, yc), d, fill=mau_chu, **(dict(kw, stroke_fill=vien) if sw else kw))
        bb = dr.textbbox((cx, yc), d, **kw)
        ux0, uy0, ux1, uy1 = min(ux0, bb[0]), min(uy0, bb[1]), max(ux1, bb[2]), max(uy1, bb[3])
    info = dict(co_chu=co, dong=dong, cao_dong=lh, bbox=[int(ux0), int(uy0), int(ux1), int(uy1)] if dong else [0, 0, 0, 0],
                stroke=sw, nen_rgb=nen_luu, vua_hop=vua)
    return im, info


def ve_the_phan(chu, duong_font, nen_rgb):
    """Thẻ chữ trơn (dùng khi video cần hình mà phần đó không có slide)."""
    return ve_slide(chu, duong_font, nen_rgb=nen_rgb)[0]


def cau_mo_ta(mo_ta):
    mo_ta = re.sub(r"[\s,;]*(không có chữ|không chữ)[^.!…]*[.!…]?\s*$", "", mo_ta.strip(), flags=re.I).strip()
    return ("Vẽ một ảnh ngang tỉ lệ 16:9. %s Không có chữ, không logo, không watermark. "
            "Chừa khoảng giữa ảnh thoáng và không quá sáng để đặt chữ lớn lên trên sau." % (mo_ta if mo_ta.endswith((".", "!", "…")) else mo_ta + "."))


def viet_mo_ta(duong, thieu, co_anh, thu_muc_anh_goi_y, thu_muc_day_du):
    d = ["# Mô tả hình cho các slide còn thiếu ảnh", "",
         "Cách dùng: dán từng câu dưới đây cho công cụ vẽ ảnh bạn quen dùng. Lưu mỗi ảnh vào thư mục `%s` (nằm cạnh noidung.py của bài này) với đúng tên tệp ghi ở dòng \"Lưu thành\" "
         "(đuôi .png hoặc .jpg), rồi chạy lại lệnh tạo slide. Chữ trên slide do máy thêm sau, nên hình phải KHÔNG có chữ." % thu_muc_day_du, ""]
    if not thieu:
        d += ["Mọi slide đã có ảnh nền. Không cần vẽ thêm.", ""]
    for x in thieu:
        d += ["## %02d. %s (phần: %s)" % (x["stt"], x["khoa"], x["phan_ten"]), "",
              "- Chữ trên slide: %s" % x["chu"],
              "- Câu nhờ vẽ: %s" % cau_mo_ta(x["mo_ta"]),
              "- Lưu thành: %s/%s.png" % (thu_muc_anh_goi_y, x["khoa"]), ""]
    if co_anh:
        d += ["---", "Đã có ảnh: " + ", ".join(co_anh), ""]
    Path(duong).write_text("\n".join(d), encoding="utf-8")


def tao(m, thu_muc_ra, thu_muc_anh=None, bang_mau=None, font=None, in_ra=print):
    """Tạo toàn bộ ảnh slide. Trả về (bố cục dict, cảnh báo list)."""
    can_pillow()
    duong_font, ghi_chu_font = bp.tim_font(font)
    mau = bp.doc_bang_mau(bang_mau)
    ra = Path(thu_muc_ra)
    ra.mkdir(parents=True, exist_ok=True)
    ds = bp.danh_sach_slide(m)
    if not ds:
        raise bp.LoiPro("Kịch bản không có slide nào (cột slides trống ở mọi phần).")
    canh_bao, muc, thieu, co_anh = [], [], [], []
    for d in ds:
        anh = tim_anh(thu_muc_anh, d["khoa"])
        nen = mau[d["phan"] % len(mau)]
        im, info = ve_slide(d["chu"], duong_font, nen_rgb=nen, anh=anh)
        tep = "%02d-%s.png" % (d["stt"], bp.ten_an_toan(d["khoa"]))
        im.save(str(ra / tep), "PNG")
        n_tu = bp.so_tu(d["chu"])
        if n_tu > bp.MAX_TU_SLIDE:
            canh_bao.append("Slide %s có %d từ (luật: tối đa %d từ): \"%s\"" % (d["khoa"], n_tu, bp.MAX_TU_SLIDE, d["chu"]))
        if not info["vua_hop"]:
            canh_bao.append("Slide %s: chữ quá dài, đã nhỏ hết cỡ vẫn chưa vừa khung. Hãy rút ngắn." % d["khoa"])
        if anh is None:
            thieu.append(d)
        else:
            co_anh.append(d["khoa"])
        muc.append(dict(stt=d["stt"], khoa=d["khoa"], file=tep, chu=d["chu"], so_tu=n_tu, phan=d["phan"], phan_id=d["phan_id"],
                        anh_nen=(anh.name if anh else None), **info))
    bo_cuc = dict(rong=bp.W, cao=bp.H, font=duong_font, le_an_toan=list(bp.LE_AN_TOAN), slide=muc)
    (ra / "bo-cuc.json").write_text(json.dumps(bo_cuc, ensure_ascii=False, indent=1), encoding="utf-8")
    goi_y = "anh"
    if thu_muc_anh:
        goi_y = Path(thu_muc_anh).name
    viet_mo_ta(ra / "mo-ta-hinh.md", thieu, co_anh, goi_y, str(Path(thu_muc_anh).resolve()) if thu_muc_anh else goi_y)
    bo_cuc["_ghi_chu_font"] = ghi_chu_font
    return bo_cuc, canh_bao, thieu, co_anh


def main():
    ap = argparse.ArgumentParser(description="Tạo ảnh slide 1920x1080 từ kịch bản noidung.py")
    ap.add_argument("file", help="kịch bản noidung.py")
    ap.add_argument("--ra", default=None, help="thư mục ghi ảnh (mặc định: slide/ cạnh kịch bản)")
    ap.add_argument("--anh", default=None, help="thư mục ảnh nền của bạn, tên anh/<khoá>.png|jpg (mặc định: anh/ cạnh kịch bản)")
    ap.add_argument("--bang-mau", default=None, help="xanh-dem | rung | tim-dat | cam-dat | xam-than, hoặc \"#14213d,#1d3557\"")
    ap.add_argument("--font", default=None, help="phông .ttf có dấu tiếng Việt (mặc định: tự tìm trên máy)")
    ap.add_argument("--khong-kiem", action="store_true", help="bỏ bước kiểm cuối")
    a = ap.parse_args()
    try:
        goc = Path(a.file).resolve().parent
        m = bp.nap(a.file)
        ra = Path(a.ra) if a.ra else goc / "slide"
        anh = Path(a.anh) if a.anh else goc / "anh"
        bo_cuc, canh_bao, thieu, co_anh = tao(m, ra, anh, a.bang_mau, a.font)
    except bp.LoiPro as e:
        print("LỖI:", e)
        sys.exit(3 if ("Pillow" in str(e) or "phông" in str(e)) else 1)
    n = len(bo_cuc["slide"])
    print("Đã tạo %d ảnh slide 1920x1080 trong %s" % (n, ra))
    print("  Phông: %s" % bo_cuc["_ghi_chu_font"])
    print("  Slide có ảnh nền: %d; nền màu trơn: %d" % (len(co_anh), len(thieu)))
    for c in canh_bao:
        print("CẢNH BÁO:", c)
    if thieu:
        print("  Slide còn thiếu ảnh: %s" % ", ".join(x["khoa"] for x in thieu))
        print("  Câu nhờ vẽ ảnh: %s" % (ra / "mo-ta-hinh.md"))
    if a.khong_kiem:
        return
    import kiem_slide
    loi, cb, ok = kiem_slide.kiem(a.file, ra)
    kiem_slide.in_ket_qua(loi, cb, ok)
    sys.exit(2 if loi else 0)


if __name__ == "__main__":
    main()
