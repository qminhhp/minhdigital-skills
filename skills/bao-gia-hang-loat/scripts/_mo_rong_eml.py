# -*- coding: utf-8 -*-
"""Tạo thư nháp .eml (có X-Unsent: 1 nên mở ra là thư nháp, chưa gửi). Chương trình KHÔNG gửi thư: không dùng giao thức gửi nào."""
import sys
sys.dont_write_bytecode = True

import re
from email import policy
from email.message import EmailMessage
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

RE_MAIL = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$")
LOAI = {".pdf": ("application", "pdf"),
        ".docx": ("application", "vnd.openxmlformats-officedocument.wordprocessingml.document")}

THU_MAC_DINH = """Kính gửi {{nguoi_lien_he}},

{{ban_ten}} xin gửi {{ten_khach}} báo giá số {{so_bao_gia}} ngày {{ngay}}, tổng cộng {{tong_cong}} đồng ({{bang_chu}})
Báo giá có hiệu lực đến {{han_hieu_luc}} và được đính kèm thư này.

Nếu cần điều chỉnh, xin liên hệ {{ban_dien_thoai}}.

Trân trọng,
{{ban_nguoi_lap}}
{{ban_ten}}
"""
TIEU_DE_MAC_DINH = "Báo giá {{so_bao_gia}} - {{ten_khach}}"


def tach_nguoi_nhan(s):
    """'a@example.com; b@example.com' -> ['a@example.com','b@example.com']. Sai định dạng thì ValueError."""
    ds = [x.strip() for x in re.split(r"[;,]", s or "") if x.strip()]
    if not ds:
        raise ValueError("ô email đang trống")
    for d in ds:
        if not RE_MAIL.match(d):
            raise ValueError(f"email '{d}' sai định dạng")
    return ds


def tao_eml(den, tieu_de, noi_dung, dinh_kem, tu=None):
    """Trả bytes của thư nháp. dinh_kem là list đường dẫn tệp (.pdf hoặc .docx)."""
    if "\n" in tieu_de or "\r" in tieu_de:
        raise ValueError("tiêu đề thư có xuống dòng")
    m = EmailMessage(policy=policy.SMTP)
    m["To"] = ", ".join(den)
    if tu:
        m["From"] = tu
    m["Subject"] = tieu_de
    m["X-Unsent"] = "1"
    m.set_content(noi_dung.replace("\r\n", "\n"), charset="utf-8")
    for f in dinh_kem:
        f = Path(f)
        mt, st = LOAI.get(f.suffix.lower(), ("application", "octet-stream"))
        m.add_attachment(f.read_bytes(), maintype=mt, subtype=st, filename=f.name)
    return m.as_bytes()
