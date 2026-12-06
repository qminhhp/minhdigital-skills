#!/usr/bin/env python3
"""Tạo ảnh mẫu tự vẽ: hình tròn cam có hai 'mắt' trắng bên trong, đặt trên nền trắng.
    python tao_anh_mau.py [ra.png]
"""
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from pathlib import Path

from PIL import Image, ImageDraw

ra = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("anh-mau.png")
im = Image.new("RGB", (600, 500), (255, 255, 255))
d = ImageDraw.Draw(im)
d.ellipse((120, 80, 480, 440), fill=(240, 120, 40), outline=(30, 40, 90), width=10)
for x in (230, 370):  # mắt trắng, nằm hẳn bên trong hình nên phải được giữ lại
    d.ellipse((x - 35, 210, x + 35, 280), fill=(255, 255, 255), outline=(30, 40, 90), width=6)
    d.ellipse((x - 12, 232, x + 12, 258), fill=(30, 40, 90))
d.arc((220, 290, 380, 380), 20, 160, fill=(30, 40, 90), width=8)
im.save(ra)
print(ra)
