#!/usr/bin/env python3
"""Tạo ảnh chữ mẫu tự soạn (hoá đơn quán giả định) để thử đọc chữ. Chỉ Mac (tìm phông chữ hệ thống).
    python tao_anh_mau.py [thu-muc-ra]
"""
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ra = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "anh"
ra.mkdir(parents=True, exist_ok=True)
for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"):
    if Path(p).exists():
        font_path = p
        break
else:
    sys.exit("Không tìm thấy phông chữ hệ thống.")

MAU = {
    "hoa-don-1.png": ["HOÁ ĐƠN BÁN HÀNG", "Quán Ví Dụ", "Cà phê sữa đá    25.000", "Bánh mì thịt    20.000", "Tổng cộng: 45.000 đồng"],
    "bang-gia-2.png": ["BẢNG GIÁ THAM KHẢO", "Trà đào cam sả    35.000", "Nước ép dưa hấu    30.000", "Sinh tố bơ    40.000"],
}
for ten, dong in MAU.items():
    im = Image.new("RGB", (900, 120 + 70 * len(dong)), (255, 255, 255))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(font_path, 40)
    for i, t in enumerate(dong):
        d.text((50, 50 + 70 * i), t, fill=(20, 20, 20), font=f)
    im.save(ra / ten)
    print(ra / ten)
