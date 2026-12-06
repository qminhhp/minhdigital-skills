#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Máy chủ GIẢ chạy trên chính máy này (127.0.0.1, cổng ngẫu nhiên) đóng vai Google Ads API (generateKeywordHistoricalMetrics)
và máy chủ đổi token OAuth, cho bộ kiểm. Không gọi mạng ngoài. Nhật ký chỉ giữ trong bộ nhớ.

Hành động lỗi do bộ kiểm chỉ định qua loi_neu(yeu_cau) -> hành động hoặc None:
  ("http", mã[, {header}[, thân]])  trả mã lỗi (có thể kèm Retry-After)
  ("echo", mã)                       trả mã lỗi kèm thân LẶP LẠI các header nhận được (để thử che khoá)
  ("ngat",)                          đóng kết nối không trả gì
  ("cham", giây)                     chờ rồi trả bình thường
  ("rac",)                           trả 200 nhưng thân không phải JSON"""
import sys
sys.dont_write_bytecode = True
import json
import re
import socket
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import sinh_du_lieu as S


class _May(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):   # client bỏ ngang (bị kill, hết giờ) là chuyện thường của bộ kiểm
        pass


class MayChuAdsGia:
    def __init__(self, du_lieu, khach, dev, cid, csec, rtok, login="", loi_neu=None, phien_ban="v26", token_het_han_lan_dau=False):
        self.d, self.khach, self.dev, self.cid, self.csec, self.rtok, self.login = du_lieu, khach, dev, cid, csec, rtok, login
        self.loi_neu, self.phien_ban = loi_neu, phien_ban
        self.token_het_han_lan_dau = token_het_han_lan_dau
        self.nhat_ky = []          # mỗi yêu cầu Ads: {stt, so_tu, dau, ket_qua}
        self.so_token = 0
        self.khong_hop_le = []     # yêu cầu sai khoá/thiếu header
        self._khoa = threading.Lock()
        self._token_hop_le = set()
        self._stt = 0
        may = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _gui(self, ma, thanh, header=None, ctype="application/json"):
                b = thanh if isinstance(thanh, bytes) else thanh.encode("utf-8")
                self.send_response(ma)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(b)))
                for k, v in (header or {}).items():
                    self.send_header(k, str(v))
                self.end_headers()
                self.wfile.write(b)

            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                raw = self.rfile.read(n)
                if self.path.startswith("/oauth2/"):
                    f = urllib.parse.parse_qs(raw.decode("utf-8"))
                    ok = (f.get("client_id", [""])[0] == may.cid and f.get("client_secret", [""])[0] == may.csec
                          and f.get("refresh_token", [""])[0] == may.rtok and f.get("grant_type", [""])[0] == "refresh_token")
                    if not ok:
                        with may._khoa:
                            may.khong_hop_le.append("token")
                        return self._gui(400, json.dumps({"error": "invalid_grant"}))
                    with may._khoa:
                        may.so_token += 1
                        tok = f"AT-{may.so_token}-{time.time_ns()}"
                        may._token_hop_le.add(tok)
                    return self._gui(200, json.dumps({"access_token": tok, "expires_in": 3600, "token_type": "Bearer"}))
                m = re.fullmatch(rf"/{may.phien_ban}/customers/(\d+):generateKeywordHistoricalMetrics", self.path)
                if not m or m.group(1) != may.khach:
                    return self._gui(404, json.dumps({"error": {"code": 404, "message": "not found"}}))
                tok = (self.headers.get("Authorization", "") or "").replace("Bearer ", "")
                with may._khoa:
                    may._stt += 1
                    stt = may._stt
                    hop_le_tok = tok in may._token_hop_le
                    het_han = may.token_het_han_lan_dau and stt == 1
                if het_han or not hop_le_tok:
                    return self._gui(401, json.dumps({"error": {"code": 401, "status": "UNAUTHENTICATED"}}))
                if self.headers.get("developer-token", "") != may.dev or (may.login and self.headers.get("login-customer-id", "") != may.login):
                    with may._khoa:
                        may.khong_hop_le.append("header")
                    return self._gui(403, json.dumps({"error": {"code": 403, "status": "PERMISSION_DENIED"}}))
                yc = json.loads(raw.decode("utf-8"))
                kw = yc["keywords"]
                ban_ghi = {"stt": stt, "so_tu": len(kw), "dau": kw[0] if kw else "", "ket_qua": "ok", "tu": kw}
                if len(kw) > 10000:
                    return self._gui(400, json.dumps({"error": {"code": 400, "message": "too many keywords"}}))
                hd = may.loi_neu({"stt": stt, "keywords": kw, "body": yc}) if may.loi_neu else None
                if hd:
                    ban_ghi["ket_qua"] = hd[0]
                    ban_ghi["tu"] = kw if hd[0] == "cham" else []
                    with may._khoa:
                        may.nhat_ky.append(ban_ghi)
                    if hd[0] == "http":
                        return self._gui(hd[1], hd[3] if len(hd) > 3 else json.dumps({"error": {"code": hd[1], "message": "loi gia"}}),
                                         hd[2] if len(hd) > 2 else None)
                    if hd[0] == "echo":
                        dau = sorted(self.headers.items(), key=lambda kv: kv[0].lower() not in ("developer-token", "authorization"))
                        return self._gui(hd[1], json.dumps({"error": {"code": hd[1], "message": "echo " + " ".join(
                            f"{k}={v}" for k, v in dau)}}))
                    if hd[0] == "ngat":
                        self.close_connection = True
                        try:
                            self.connection.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                        return
                    if hd[0] == "rac":
                        return self._gui(200, "<html>khong phai json</html>", ctype="text/html")
                    if hd[0] == "cham":
                        time.sleep(hd[1])
                        ban_ghi["ket_qua"] = "ok"
                else:
                    with may._khoa:
                        may.nhat_ky.append(ban_ghi)
                kq = []
                for t, vol, gop in S.tra_so_lieu(kw, may.d):
                    kq.append({"text": t, "closeVariants": gop, "keywordMetrics": {
                        "avgMonthlySearches": str(vol), "competition": ("LOW", "MEDIUM", "HIGH")[vol % 3],
                        "monthlySearchVolumes": [{"month": mo, "year": str(y), "monthlySearches": str(x)}
                                                 for (y, mo, _), x in zip(S.THANG, S.so_thang(vol, t))],
                        "lowTopOfPageBidMicros": str(1000000 + vol), "highTopOfPageBidMicros": str(3000000 + vol)}})
                self._gui(200, json.dumps({"results": kq}, ensure_ascii=False))

        self.httpd = _May(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.url_token = self.url + "/oauth2/v3/token"
        self._luong = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._luong.start()

    def dung(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    # ---- tiện ích đọc nhật ký
    def da_goi_ok(self):
        """{từ khoá: số lần được trả lời thành công}."""
        d = {}
        with self._khoa:
            for y in self.nhat_ky:
                if y["ket_qua"] == "ok":
                    for t in y["tu"]:
                        d[t] = d.get(t, 0) + 1
        return d

    def so_yeu_cau(self, dau=None):
        with self._khoa:
            return len([y for y in self.nhat_ky if dau is None or y["dau"] == dau])

    def xoa_nhat_ky(self):
        with self._khoa:
            self.nhat_ky.clear()
