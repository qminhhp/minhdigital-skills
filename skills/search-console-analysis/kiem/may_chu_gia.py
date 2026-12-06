#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hai máy chủ GIẢ chạy trên chính máy này (127.0.0.1, cổng ngẫu nhiên) cho bộ kiểm. Không gọi ra ngoài, không dùng token hay trang thật.
  TelegramGia: đóng vai máy chủ Telegram (đường dẫn /bot<token>/sendMessage), ghi lại tin nhận được, trả lỗi theo kịch bản.
  TrangGia: đóng vai website có thẻ <title>, trả 404 cho đường dẫn lạ.
Nhật ký chỉ giữ trong bộ nhớ."""
import sys
sys.dont_write_bytecode = True  # đặt trước mọi import khác
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class _MayChu(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):   # client bỏ ngang là chuyện thường của bộ kiểm
        pass


class TelegramGia:
    def __init__(self, token_dung, kich_ban=None):
        """kich_ban(stt) -> None (trả ok) hoặc hành động: ("http", mã) | ("echo", mã) trả lỗi KÈM LẶP LẠI đường dẫn có token | ("ngat",) | ("cham", giây)."""
        self.token_dung, self.kich_ban = token_dung, kich_ban
        self.tin = []            # các tin gửi thành công: dict(chat_id, text)
        self.yeu_cau = []        # mọi yêu cầu: dict(stt, duong, ket_qua)
        self._khoa = threading.Lock()
        may = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _tra(self, ma, doi_tuong):
                d = json.dumps(doi_tuong).encode("utf-8")
                self.send_response(ma)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(d)))
                self.end_headers()
                self.wfile.write(d)

            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(n).decode("utf-8", "replace")
                with may._khoa:
                    stt = len(may.yeu_cau) + 1
                    yc = {"stt": stt, "duong": self.path, "ket_qua": ""}
                    may.yeu_cau.append(yc)
                    hd = may.kich_ban(stt) if may.kich_ban else None
                if hd and hd[0] == "ngat":
                    yc["ket_qua"] = "ngat"
                    try:
                        self.connection.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    return
                if hd and hd[0] == "cham":
                    time.sleep(hd[1])
                if hd and hd[0] in ("http", "echo"):
                    yc["ket_qua"] = f"{hd[0]}:{hd[1]}"
                    mo = "loi gia lap" + (" tai " + self.path if hd[0] == "echo" else "")
                    self._tra(hd[1], {"ok": False, "error_code": hd[1], "description": mo})
                    return
                if self.path != f"/bot{may.token_dung}/sendMessage":
                    yc["ket_qua"] = "401"
                    self._tra(401, {"ok": False, "error_code": 401, "description": "Unauthorized"})
                    return
                try:
                    d = json.loads(body)
                except ValueError:
                    yc["ket_qua"] = "400"
                    self._tra(400, {"ok": False, "error_code": 400, "description": "Bad Request: khong doc duoc"})
                    return
                if not d.get("chat_id") or not d.get("text"):
                    yc["ket_qua"] = "400"
                    self._tra(400, {"ok": False, "error_code": 400, "description": "Bad Request: thieu chat_id hoac text"})
                    return
                if len(d["text"]) > 4096:
                    yc["ket_qua"] = "400-dai"
                    self._tra(400, {"ok": False, "error_code": 400, "description": "Bad Request: message is too long"})
                    return
                with may._khoa:
                    may.tin.append({"chat_id": str(d["chat_id"]), "text": d["text"]})
                yc["ket_qua"] = "200"
                self._tra(200, {"ok": True, "result": {"message_id": len(may.tin)}})

        self.may = _MayChu(("127.0.0.1", 0), H)
        self.cong = self.may.server_address[1]
        self.goc = f"http://127.0.0.1:{self.cong}"
        self._t = threading.Thread(target=self.may.serve_forever, daemon=True)
        self._t.start()

    def dung(self):
        self.may.shutdown()
        self.may.server_close()


class TrangGia:
    def __init__(self, cac_trang):
        """cac_trang: {đường dẫn: tiêu đề} (tiêu đề None thì trang không có thẻ title)."""
        self.cac_trang = cac_trang
        self.da_goi = []
        may = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                may.da_goi.append(self.path)
                if self.path not in may.cac_trang:
                    self.send_response(404)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                t = may.cac_trang[self.path]
                d = (f"<!doctype html><html><head><meta charset=\"utf-8\">" + (f"<title>\n  {t}  </title>" if t is not None else "") +
                     "</head><body><h1>Trang giả</h1></body></html>").encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(d)))
                self.end_headers()
                self.wfile.write(d)

        self.may = _MayChu(("127.0.0.1", 0), H)
        self.goc = f"http://127.0.0.1:{self.may.server_address[1]}"
        self._t = threading.Thread(target=self.may.serve_forever, daemon=True)
        self._t.start()

    def dung(self):
        self.may.shutdown()
        self.may.server_close()
