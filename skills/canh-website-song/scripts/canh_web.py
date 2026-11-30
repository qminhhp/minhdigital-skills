#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Canh website còn sống: kiểm vài trang quan trọng như khách thật, hỏng hai lần liền mới báo Telegram.

Một trang coi là HỎNG khi: không trả mã 200, chậm quá 20 giây, hoặc thiếu chữ cần có.
Hỏng lần đầu thì chờ 20 giây kiểm lại; vẫn hỏng mới báo (1 tin mỗi sự cố, nhắc lại mỗi 60 phút nếu vẫn sập).
Sống lại thì báo đúng một tin.

URL và chữ cần kiểm đều lấy từ tham số, không có gì cứng trong code.

    python canh_web.py --url https://example.com/ --chu "Example Domain"
    python canh_web.py --danh-sach trang.txt --chu "Tên cửa hàng"
    python canh_web.py --danh-sach trang.txt --thu-loi          (giả lập lỗi để thử đường báo tin)

Dòng trong tệp --danh-sach:  URL      hoặc      URL | chữ riêng của trang đó
Telegram: đặt biến môi trường TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID. Chưa đặt thì chỉ in ra màn hình.
Chạy lặp 5 phút một lần bằng lịch của hệ điều hành (xem SKILL.md).
"""
import argparse
import json
import os
import ssl
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Linux; Android 13) Chrome/130 Mobile Safari/537.36 canh-website-song"
HAN_GIAY = 20
NHAC_LAI_GIAY = 3600


def doc_danh_sach(a):
    muc = [(u, a.chu) for u in a.url]
    if a.danh_sach:
        for dong in Path(a.danh_sach).read_text(encoding="utf-8-sig").splitlines():
            dong = dong.strip()
            if not dong or dong.startswith("#"):
                continue
            u, _, chu = dong.partition("|")
            muc.append((u.strip(), chu.strip() or a.chu))
    for u, _ in muc:
        if not u.startswith(("http://", "https://")):
            sys.exit(f"URL phải bắt đầu bằng http:// hoặc https://: {u}")
    if not muc:
        sys.exit("Chưa có URL nào. Dùng --url hoặc --danh-sach.")
    return muc


def kiem(url, chu, thu_loi=False):
    """Trả (ok, mô tả)."""
    if thu_loi:
        url = url.rstrip("/") + "/khong-co-trang-nay-thu-loi/"
    t = time.time()
    try:
        # thêm tham số ngẫu nhiên để không trúng bộ nhớ đệm, kiểm đúng như khách mới vào
        sep = "&" if urllib.parse.urlsplit(url).query else "?"
        rq = urllib.request.Request(f"{url}{sep}canh={int(t)}", headers={"User-Agent": UA})
        try:
            r = urllib.request.urlopen(rq, timeout=HAN_GIAY, context=ssl.create_default_context())
        except urllib.error.URLError as e1:
            # Windows mới cài hay thiếu chứng chỉ gốc trong kho hệ thống ở lần đầu: thử lại bằng bộ của certifi (nếu có)
            if not isinstance(getattr(e1, "reason", None), ssl.SSLCertVerificationError):
                raise
            try:
                import certifi
            except ImportError:
                raise e1
            r = urllib.request.urlopen(rq, timeout=HAN_GIAY, context=ssl.create_default_context(cafile=certifi.where()))
        with r:
            body = r.read(400000).decode("utf-8", "ignore")
            ok = r.status == 200 and (not chu or chu.lower() in body.lower())
            return ok, f"{url} {r.status} {time.time() - t:.1f}s" + ("" if ok else " thiếu chữ cần có")
    except Exception as e:
        ma = getattr(e, "code", None)
        if ma is None and isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
            ma = "LoiChungChiSSL"
        return False, f"{url} {ma or type(e).__name__} {time.time() - t:.1f}s"


def vong(muc, thu_loi):
    kq = [kiem(u, c, thu_loi and i == 0) for i, (u, c) in enumerate(muc)]
    return [m for ok, m in kq if not ok], kq


def gui_telegram(noi_dung):
    """Gửi tin Telegram. Trả True nếu gửi được."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat:
        print("[chưa đặt TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID, chỉ in ra màn hình]\n" + noi_dung)
        return False
    goc = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org").rstrip("/")
    data = urllib.parse.urlencode({"chat_id": chat, "text": noi_dung}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{goc}/bot{token}/sendMessage", data=data), timeout=30) as r:
            return r.status == 200
    except Exception as e:
        print(f"Gửi Telegram lỗi: {type(e).__name__}", file=sys.stderr)  # không in token
        return False


def main():
    ap = argparse.ArgumentParser(description="Canh website còn sống, hỏng hai lần liền mới báo Telegram")
    ap.add_argument("--url", action="append", default=[], help="URL cần canh (dùng nhiều lần được)")
    ap.add_argument("--danh-sach", help="tệp văn bản, mỗi dòng 'URL' hoặc 'URL | chữ cần có'")
    ap.add_argument("--chu", default="", help="chữ phải có trong trang (ví dụ tên cửa hàng); trống = chỉ kiểm mã 200")
    ap.add_argument("--ten", default="WEBSITE", help="tên hiển thị trong tin báo")
    ap.add_argument("--trang-thai", default=str(Path.home() / ".canh-website-song" / "trang-thai.json"),
                    help="tệp lưu trạng thái giữa các lần chạy")
    ap.add_argument("--cho-lan-2", type=int, default=20, help="số giây chờ trước khi kiểm lại (mặc định 20)")
    ap.add_argument("--khong-gui", action="store_true", help="không gửi Telegram, chỉ in")
    ap.add_argument("--thu-loi", action="store_true", help="giả lập trang đầu hỏng; không ghi trạng thái thật, tin có chữ [THU]")
    a = ap.parse_args()

    muc = doc_danh_sach(a)
    st = Path(a.trang_thai)
    st.parent.mkdir(parents=True, exist_ok=True)
    s = {"sap": False, "tu": 0, "nhac": 0}
    if st.exists() and not a.thu_loi:
        try:
            s = json.loads(st.read_text(encoding="utf-8"))
        except ValueError:
            pass

    loi, kq = vong(muc, a.thu_loi)
    if loi:
        time.sleep(a.cho_lan_2)
        loi, kq = vong(muc, a.thu_loi)
    now = int(time.time())
    gui = (lambda t: print(t)) if a.khong_gui else gui_telegram
    if loi and (not s["sap"] or now - s.get("nhac", 0) >= NHAC_LAI_GIAY):
        tin = (("[THU] " if a.thu_loi else "") + f"{a.ten} CÓ THỂ ĐANG SẬP ({time.strftime('%H:%M %d/%m')})\n" + "\n".join(loi)
               + (f"\nSập từ {time.strftime('%H:%M', time.localtime(s['tu']))}" if s["sap"] else "")
               + "\nMáy kiểm 5 phút một lần, hỏng 2 lần liên tiếp mới báo.")
        gui(tin)
        if not a.thu_loi:
            s = {"sap": True, "tu": s["tu"] if s["sap"] else now, "nhac": now}
    elif not loi and s["sap"]:
        gui(f"{a.ten} sống lại ({time.strftime('%H:%M %d/%m')}). Sập từ {time.strftime('%H:%M', time.localtime(s['tu']))}, "
            f"khoảng {(now - s['tu']) // 60} phút.")
        s = {"sap": False, "tu": 0, "nhac": 0}
    if not a.thu_loi:
        st.write_text(json.dumps(s), encoding="utf-8")
    print(time.strftime("%F %T"), "LOI" if loi else "OK", loi or [m for _, m in kq])
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
