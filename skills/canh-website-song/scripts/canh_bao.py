# -*- coding: utf-8 -*-
"""Gửi tin báo: Telegram và email qua SMTP do người dùng cấu hình.

Token và mật khẩu chỉ đọc từ biến môi trường. Không in, không ghi ra tệp.
"""
import sys
sys.dont_write_bytecode = True

import email.message
import email.utils
import os
import smtplib
import ssl
import urllib.error
import urllib.parse
import urllib.request

GIOI_HAN_TELEGRAM = 4000  # Telegram nhận tối đa 4096 ký tự một tin


def cat_tin(noi_dung, gioi_han=GIOI_HAN_TELEGRAM):
    if len(noi_dung) <= gioi_han:
        return noi_dung
    note = "\n… (tin dài quá nên bị cắt bớt)"
    return noi_dung[:gioi_han - len(note)] + note


def co_telegram():
    return bool(os.environ.get("TELEGRAM_BOT_TOKEN", "").strip() and os.environ.get("TELEGRAM_CHAT_ID", "").strip())


def gui_telegram(noi_dung):
    """Trả (True/False, ghi chú). Ghi chú không bao giờ chứa token."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    goc = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org").rstrip("/")
    data = urllib.parse.urlencode({"chat_id": chat, "text": cat_tin(noi_dung)}).encode("utf-8")
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{goc}/bot{token}/sendMessage", data=data), timeout=30) as r:
            return r.status == 200, ("" if r.status == 200 else f"mã {r.status}")
    except urllib.error.HTTPError as e:
        return False, f"Telegram trả mã {e.code}"
    except Exception as e:  # noqa: BLE001
        return False, type(e).__name__


def mat_khau_email(cfg_email):
    return os.environ.get(cfg_email.get("mat_khau_env") or "CANH_SMTP_MAT_KHAU", "")


def gui_email(cfg_email, tieu_de, noi_dung):
    """Gửi một email văn bản thường qua SMTP. Trả (True/False, ghi chú). Ghi chú không chứa mật khẩu."""
    tai_khoan = cfg_email.get("tai_khoan") or ""
    mk = mat_khau_email(cfg_email)
    if tai_khoan and not mk:
        return False, f"chưa đặt biến môi trường {cfg_email.get('mat_khau_env') or 'CANH_SMTP_MAT_KHAU'} (mật khẩu SMTP)"
    msg = email.message.EmailMessage()
    msg["Subject"] = tieu_de.replace("\r", " ").replace("\n", " ")
    msg["From"] = cfg_email["tu"]
    msg["To"] = ", ".join(cfg_email["den"])
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg["Message-ID"] = email.utils.make_msgid(domain="canh-website-song.invalid")
    msg.set_content(noi_dung, charset="utf-8")
    may, cong = cfg_email["may_chu"], int(cfg_email.get("cong", 587))
    bao_mat = cfg_email.get("bao_mat", "starttls")
    ctx = ssl.create_default_context()
    if cfg_email.get("ca"):
        ctx.load_verify_locations(cafile=str(cfg_email["ca"]))
    try:
        if bao_mat == "ssl":
            s = smtplib.SMTP_SSL(may, cong, timeout=30, context=ctx)
        else:
            s = smtplib.SMTP(may, cong, timeout=30)
        with s:
            s.ehlo()
            if bao_mat == "starttls":
                s.starttls(context=ctx)
                s.ehlo()
            if tai_khoan:
                s.login(tai_khoan, mk)
            s.send_message(msg)
        return True, ""
    except smtplib.SMTPResponseException as e:
        return False, f"{type(e).__name__} mã {e.smtp_code}"
    except Exception as e:  # noqa: BLE001
        return False, type(e).__name__


class Kenh:
    """Các kênh báo đang bật. gui() trả (đã_tới_ít_nhất_một_kênh, danh sách dòng kết quả)."""

    def __init__(self, cfg):
        self.tele = cfg.get("telegram", True) is not False and co_telegram()
        self.mail = cfg.get("email") or None

    def ten_kenh(self):
        return (["Telegram"] if self.tele else []) + (["email"] if self.mail else [])

    def gui(self, tieu_de, noi_dung):
        kq, toi = [], False
        if self.tele:
            ok, gc = gui_telegram(noi_dung)
            kq.append(f"Telegram: {'đã gửi' if ok else 'LỖI ' + gc}")
            toi = toi or ok
        if self.mail:
            ok, gc = gui_email(self.mail, tieu_de, noi_dung)
            kq.append(f"email: {'đã gửi' if ok else 'LỖI ' + gc}")
            toi = toi or ok
        return toi, kq
