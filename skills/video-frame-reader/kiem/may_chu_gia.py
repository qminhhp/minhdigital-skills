#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Máy chủ API giả chạy trên máy (127.0.0.1, cổng ngẫu nhiên) cho bộ kiểm. Đóng vai một model nhận ảnh.
Hiểu cả hai kiểu API: /v1/messages (ảnh dạng image/base64) và /v1/chat/completions (ảnh dạng image_url data:).
Mở từng ảnh nhận được, đoán màu nền chủ yếu, rồi mô tả cảnh theo màu đó, nên bộ kiểm biết mô tả có đúng cảnh hay không.
Có thể giả: lỗi 429, 500, 400, ngắt kết nối, chậm, trả rác, trả rỗng chạm trần token (model nghĩ hết token), đếm token gấp nhiều lần.
Nhật ký chỉ giữ trong bộ nhớ, không ghi ra tệp."""
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill (đặt trước mọi import khác)
import base64
import hashlib
import io
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BANG_MAU = [("đỏ", (200, 40, 40)), ("xanh dương", (30, 90, 200)), ("xanh lá", (30, 150, 70)), ("vàng", (230, 200, 30)),
            ("tím", (130, 50, 170)), ("cam", (240, 130, 20)), ("đen", (20, 20, 20)), ("hồng", (240, 120, 160)),
            ("nâu", (120, 80, 40)), ("trắng", (245, 245, 245)), ("xám", (128, 128, 128))]


def ten_mau(rgb):
    return min(BANG_MAU, key=lambda m: sum((a - b) ** 2 for a, b in zip(m[1], rgb)))[0]


def mau_chu_yeu(du_lieu_jpeg):
    """Màu nền chủ yếu: màu thường gặp nhất sau khi lượng tử hoá. Trả (tên màu, (rộng, cao))."""
    from PIL import Image
    im = Image.open(io.BytesIO(du_lieu_jpeg)).convert("RGB")
    nho = im.resize((32, 32))
    dem = {}
    for p in nho.getdata():
        k = tuple(v // 32 * 32 + 16 for v in p)
        dem[k] = dem.get(k, 0) + 1
    return ten_mau(max(dem.items(), key=lambda kv: kv[1])[0]), im.size


class _MayChu(ThreadingHTTPServer):
    def handle_error(self, request, client_address):   # client bỏ ngang (hết giờ, bị kill) là chuyện thường của bộ kiểm
        pass


class MayChuGia:
    def __init__(self, loi_theo_stt=None, loi_neu=None, tre=0.0, he_so_token=1, rong_het_tran=False, khong_usage=False):
        """loi_theo_stt: {số thứ tự yêu cầu: hành động}; loi_neu(yeu_cau) -> hành động hoặc None.
        Hành động: ("http", ma[, {header}]), ("ngat",), ("cham", giay), ("rac",) trả 200 nhưng không phải JSON.
        he_so_token: nhân token vào báo về (giả model đếm token ảnh gấp nhiều lần ước tính).
        rong_het_tran: trả nội dung rỗng với số token ra bằng đúng max_tokens (giả model nghĩ hết token)."""
        self.loi_theo_stt, self.loi_neu = dict(loi_theo_stt or {}), loi_neu
        self.tre, self.he_so_token, self.rong_het_tran, self.khong_usage = tre, he_so_token, rong_het_tran, khong_usage
        self.nhat_ky = []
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
                else:
                    khoa = (self.headers.get("Authorization", "") or "").replace("Bearer ", "")
                anh, van = [], ""
                for nd in body["messages"][-1]["content"]:
                    if nd.get("type") == "image":
                        anh.append(base64.b64decode(nd["source"]["data"]))
                    elif nd.get("type") == "image_url":
                        anh.append(base64.b64decode(nd["image_url"]["url"].split(",", 1)[1]))
                    elif nd.get("type") == "text":
                        van = nd["text"]
                mau, tok_vao = [], 0
                for b in anh:
                    m, (w, h) = mau_chu_yeu(b)
                    mau.append(m)
                    tok_vao += int(w * h / 750)
                tok_vao = (tok_vao + 350) * may.he_so_token
                with may._khoa:
                    stt = len(may.nhat_ky) + 1
                    yc = {"stt": stt, "kieu": kieu, "model": body.get("model", ""), "khoa": khoa, "so_anh": len(anh), "mau": mau,
                          "anh_bam": [hashlib.sha1(b).hexdigest()[:12] for b in anh], "max_tokens": body.get("max_tokens"),
                          "co_khoa_nghi": [k for k in body if k in ("reasoning_effort", "think")], "ket_qua": "", "lenh_co_json": "JSON" in van}
                    may.nhat_ky.append(yc)
                    hd = may.loi_theo_stt.get(stt) or (may.loi_neu(yc) if may.loi_neu else None)
                if hd:
                    yc["ket_qua"] = hd[0] + (":" + str(hd[1]) if len(hd) > 1 else "")
                    if hd[0] == "http":
                        d = json.dumps({"error": {"message": "loi gia lap khoa=" + khoa}}).encode()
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
                if may.rong_het_tran:
                    van_ban, tok_ra = "", int(body.get("max_tokens", 0))
                else:
                    c = mau[0] if mau else "không rõ"
                    van_ban = json.dumps({"mo_ta": "Cảnh nền màu %s, hình khối đơn giản." % c, "co_canh": "toan", "doi_tuong": ["nền %s" % c],
                                          "co_nguoi": False}, ensure_ascii=False)
                    tok_ra = max(20, len(van_ban) // 3)
                yc["ket_qua"] = "ok"
                yc["token_vao"], yc["token_ra"] = tok_vao, tok_ra
                u = {} if may.khong_usage else ({"input_tokens": tok_vao, "output_tokens": tok_ra} if kieu == "anthropic"
                                                  else {"prompt_tokens": tok_vao, "completion_tokens": tok_ra})
                if kieu == "anthropic":
                    d = {"content": [{"type": "text", "text": van_ban}], "usage": u}
                else:
                    d = {"choices": [{"message": {"content": van_ban}}], "usage": u}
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

    def url(self, kieu="anthropic"):
        return "http://127.0.0.1:%d" % self.cong + ("/v1/messages" if kieu == "anthropic" else "/v1/chat/completions")
