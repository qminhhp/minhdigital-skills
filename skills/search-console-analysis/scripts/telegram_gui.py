# -*- coding: utf-8 -*-
"""Gửi tin Telegram cho báo cáo tuần. Token và mã nhóm chỉ đọc từ biến môi trường hoặc tệp cấu hình NGOÀI thư mục skill
(telegram.json trong thư mục cấu hình, mặc định ~/.minhdigital-gsc). Không in token, không ghi token vào nhật ký hay báo cáo.
Chỉ dùng thư viện chuẩn."""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import mo_rong_chung as P

GOC_MAC_DINH = "https://api.telegram.org"
GIOI_HAN_TELEGRAM = 4096          # giới hạn một tin của Telegram
GIOI_HAN_TIN = 3800               # mức máy tự giữ, chừa chỗ cho dòng ghi chú
TEP_CAU_HINH = P.THU_MUC_CAU_HINH / "telegram.json"


class LoiTelegram(Exception):
    pass


def kiem_goc(goc):
    g = goc.rstrip("/")
    if g.startswith("https://") or re.match(r"^http://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?$", g):
        return g
    raise LoiTelegram("Địa chỉ API Telegram phải là https://… (chỉ cho http:// khi là máy chủ giả trên chính máy này, 127.0.0.1).")


def doc_cau_hinh(cfg_tg=None):
    """Trả dict(token, chat, goc, nguon_token, nguon_chat). Thiếu thì token/chat là ''. Thứ tự: biến môi trường, rồi tệp telegram.json."""
    cfg_tg = cfg_tg or {}
    tep = {}
    if TEP_CAU_HINH.is_file():
        try:
            tep = json.loads(TEP_CAU_HINH.read_text(encoding="utf-8-sig"))
        except ValueError:
            tep = {}
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    nguon_t = "biến môi trường TELEGRAM_BOT_TOKEN" if token else ""
    if not token and tep.get("token"):
        token, nguon_t = str(tep["token"]).strip(), f"tệp {TEP_CAU_HINH}"
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    nguon_c = "biến môi trường TELEGRAM_CHAT_ID" if chat else ""
    if not chat and tep.get("chat_id"):
        chat, nguon_c = str(tep["chat_id"]).strip(), f"tệp {TEP_CAU_HINH}"
    goc = os.environ.get("TELEGRAM_API_BASE", "").strip() or cfg_tg.get("api_goc") or tep.get("api_goc") or GOC_MAC_DINH
    return {"token": token, "chat": chat, "goc": kiem_goc(goc), "nguon_token": nguon_t, "nguon_chat": nguon_c}


def luu_cau_hinh():
    """Ghi telegram.json từ biến môi trường TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID. Không in token."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat:
        raise LoiTelegram("Chưa đặt biến môi trường TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID trong cửa sổ lệnh này.")
    P.ghi_nguyen_tu(TEP_CAU_HINH, json.dumps({"token": token, "chat_id": chat}, ensure_ascii=False, indent=1) + "\n")
    try:
        os.chmod(TEP_CAU_HINH, 0o600)      # Windows bỏ qua; tệp nằm trong thư mục cá nhân của người dùng
    except OSError:
        pass
    return TEP_CAU_HINH


def gui(text, cfg, cho=(2, 6), han=20):
    """Gửi một tin. cfg từ doc_cau_hinh. Thử lại tối đa 3 lần khi lỗi tạm (mất mạng, hết giờ, 429, 5xx), chờ theo 'cho' giây.
    Trả dict(ok, so_lan, ma, mo_ta). mo_ta đã che token."""
    if not cfg["token"] or not cfg["chat"]:
        raise LoiTelegram("Chưa có token hoặc mã nhóm Telegram.")
    if len(text) > GIOI_HAN_TELEGRAM:
        raise LoiTelegram(f"Tin dài {len(text)} ký tự, vượt giới hạn {GIOI_HAN_TELEGRAM} của Telegram.")
    url = f"{cfg['goc']}/bot{cfg['token']}/sendMessage"
    body = json.dumps({"chat_id": cfg["chat"], "text": text, "disable_web_page_preview": True}).encode("utf-8")
    bi_mat = (cfg["token"],)
    ma, mo_ta = 0, ""
    for lan in range(1, 4):
        tam = False
        try:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
            with urllib.request.urlopen(req, timeout=han) as r:
                kq = json.loads(r.read().decode("utf-8", "replace") or "{}")
            if kq.get("ok"):
                return {"ok": True, "so_lan": lan, "ma": 200, "mo_ta": "đã gửi"}
            ma, mo_ta = 200, "Telegram trả ok=false: " + P.che_bi_mat(str(kq.get("description", ""))[:200], bi_mat)
        except urllib.error.HTTPError as e:
            ma = e.code
            try:
                mo = json.loads(e.read().decode("utf-8", "replace")).get("description", "")
            except Exception:
                mo = ""
            mo_ta = f"Telegram trả HTTP {e.code}" + (": " + P.che_bi_mat(str(mo)[:200], bi_mat) if mo else "")
            tam = e.code == 429 or e.code >= 500
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            ma, mo_ta, tam = 0, f"không nối được Telegram ({type(e).__name__})", True
        except ValueError:
            ma, mo_ta, tam = 0, "Telegram trả dữ liệu không đọc được", True
        if not tam or lan == 3:
            return {"ok": False, "so_lan": lan, "ma": ma, "mo_ta": mo_ta}
        time.sleep(cho[min(lan - 1, len(cho) - 1)])
    return {"ok": False, "so_lan": 3, "ma": ma, "mo_ta": mo_ta}
