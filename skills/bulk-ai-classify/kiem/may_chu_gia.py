#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Máy chủ API giả chạy trên máy (127.0.0.1, cổng ngẫu nhiên) cho bộ kiểm. Đóng vai một hoặc hai model.
Hiểu cả hai kiểu API (đường dẫn /v1/messages và /v1/chat/completions), trả lỗi 429/500/ngắt kết nối/chậm theo kịch bản.
Nhật ký chỉ giữ trong bộ nhớ, không ghi ra tệp."""
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill (đặt trước mọi import khác)
import json
import re
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MUC = re.compile(r"^(\d+)\. (.*)$", re.M)


class _MayChu(ThreadingHTTPServer):
    def handle_error(self, request, client_address):   # client bỏ ngang (hết giờ, bị kill) là chuyện thường của bộ kiểm: không in dấu vết lỗi
        pass


class MayChuGia:
    def __init__(self, tra_loi, loi_theo_stt=None, loi_neu=None, tre=0.0, he_so_token=1, cat_sau=0, rong_het_tran=()):
        """tra_loi(model, id, text) -> (nhan, do_chac) hoặc None (bỏ qua mục đó, giả lỗi định dạng).
        loi_theo_stt: {số thứ tự yêu cầu: hành động}; loi_neu(yeu_cau) -> hành động hoặc None.
        Hành động: ("http", ma[, {header}]), ("echo", ma), ("ngat",), ("cham", giay), ("rac",) trả 200 nhưng không phải JSON."""
        self.tra_loi, self.loi_theo_stt, self.loi_neu = tra_loi, dict(loi_theo_stt or {}), loi_neu
        self.rong_het_tran = set(rong_het_tran)   # model trả nội dung rỗng với số token ra bằng đúng trần max_tokens (giả model nghĩ hết token)
        self.tre, self.he_so_token, self.cat_sau = tre, he_so_token, cat_sau   # cat_sau: trả tối đa n mục rồi cắt dở giữa đối tượng, không có dấu ] (giả hết trần token)
        self.nhat_ky = []
        self.khoa_thay = set()
        self._khoa = threading.Lock()
        may = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                kieu = "anthropic" if self.path.endswith("/messages") else "openai"
                if kieu == "anthropic":
                    khoa = self.headers.get("x-api-key", "")
                    prompt = body["messages"][0]["content"]
                else:
                    khoa = (self.headers.get("Authorization", "") or "").replace("Bearer ", "")
                    prompt = body["messages"][-1]["content"]
                muc = [(int(i), t) for i, t in MUC.findall(prompt)]
                model = body.get("model", "")
                with may._khoa:
                    stt = len(may.nhat_ky) + 1
                    yc = {"stt": stt, "model": model, "kieu": kieu, "ids": [i for i, _ in muc], "khoa": khoa, "ket_qua": "", "max_tokens": body.get("max_tokens")}
                    may.nhat_ky.append(yc)
                    may.khoa_thay.add(khoa)
                    hd = may.loi_theo_stt.get(stt) or (may.loi_neu(yc) if may.loi_neu else None)
                if hd:
                    yc["ket_qua"] = hd[0] + (":" + str(hd[1]) if len(hd) > 1 else "")
                    if hd[0] in ("http", "echo"):
                        # echo: giả một máy chủ lỡ lặp lại khoá trong thân lỗi (để thử việc che khoá)
                        msg = "loi gia lap" + (" khoa=" + khoa if hd[0] == "echo" else "")
                        d = json.dumps({"error": {"message": msg}}).encode()
                        self.send_response(hd[1])
                        for k, v in (hd[2] if len(hd) > 2 else {}).items():
                            self.send_header(k, v)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(d)))
                        self.end_headers()
                        self.wfile.write(d)
                    elif hd[0] == "ngat":
                        try:
                            self.connection.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                    elif hd[0] == "cham":
                        time.sleep(hd[1])
                    elif hd[0] == "rac":
                        d = b"<html>trang dang nhap wifi</html>"
                        self.send_response(200)
                        self.send_header("Content-Length", str(len(d)))
                        self.end_headers()
                        self.wfile.write(d)
                    return
                if may.tre:
                    time.sleep(may.tre)
                mang = []
                for i, t in muc:
                    r = may.tra_loi(model, i, t)
                    if r is not None:
                        mang.append({"id": i, "nhan": r[0], "do_chac": r[1]})
                if may.cat_sau and len(mang) > may.cat_sau:
                    dau = mang[:may.cat_sau]
                    van = "[\n  " + ",\n  ".join(json.dumps(x, ensure_ascii=False) for x in dau) + ',\n  {"id": ' + str(mang[may.cat_sau]["id"]) + ', "nh'
                    mang = dau
                else:   # dạng thật của model hay trả: xuống dòng, thụt lề
                    van = "[\n  " + ",\n  ".join(json.dumps(x, ensure_ascii=False) for x in mang) + "\n]"
                tv = max(1, len(prompt) // 3) * may.he_so_token
                tr = (14 * len(mang) + 5) * may.he_so_token
                if model in may.rong_het_tran:
                    mang, van, tr = [], "", int(body.get("max_tokens", 0))
                yc["ket_qua"] = "ok"
                yc["tra_ve"] = [x["id"] for x in mang]
                yc["token_vao"], yc["token_ra"] = tv, tr
                if kieu == "anthropic":
                    d = {"content": [{"type": "text", "text": van}], "usage": {"input_tokens": tv, "output_tokens": tr}}
                else:
                    d = {"choices": [{"message": {"content": van}}], "usage": {"prompt_tokens": tv, "completion_tokens": tr}}
                d = json.dumps(d, ensure_ascii=False).encode("utf-8")
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(d)))
                    self.end_headers()
                    self.wfile.write(d)
                except OSError:
                    pass

        self.httpd = _MayChu(("127.0.0.1", 0), H)
        self.httpd.daemon_threads = True
        self.cong = self.httpd.server_address[1]
        self._t = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def bat(self):
        self._t.start()
        return self

    def tat(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def url(self, kieu="openai"):
        return f"http://127.0.0.1:{self.cong}" + ("/v1/messages" if kieu == "anthropic" else "/v1/chat/completions")
