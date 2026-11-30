# -*- coding: utf-8 -*-
"""Bộ kiểm tự chạy của canh-website-song. Một lệnh, không tham số bắt buộc:

  python kiem/kiem.py            (Mac: python3 kiem/kiem.py)
  python kiem/kiem.py --json kq.json
  python kiem/kiem.py --lich-that   (tạo lịch THẬT trên máy này, kích chạy, gỡ ngay; mặc định không tạo)

Mọi phép thử chạy với máy chủ GIẢ ngay trên máy này (website, Telegram, SMTP, RDAP, chứng chỉ SSL tự ký do bộ kiểm tự sinh).
Không gửi tin Telegram thật, không gửi email thật, không tra tên miền của ai. Chỉ phép P6 gọi example.com (một trang, một lần đọc
chứng chỉ, một lần tra RDAP); không có mạng thì P6 BỎ QUA.
Mỗi tính năng in một dòng: ĐẠT / CHƯA ĐẠT / BỎ QUA. Mã thoát 0 khi không có CHƯA ĐẠT.
P: các tính năng của canh_nhieu.py. L: canh_web.py (một nhóm URL). H: sạch. P0: máy kiểm tự bắt được bản lỗi.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import base64
import datetime
import email
import email.policy
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SC = GOC / "scripts"
VD = GOC / "vi-du"
HE = "Windows" if os.name == "nt" else ("Mac" if sys.platform == "darwin" else sys.platform)
UTC = datetime.timezone.utc
CHI_TIET = []
THU_LICH_MAC_DINH = None


class Hong(Exception):
    pass


class BoQua(Exception):
    pass


def can(dk, msg):
    if not dk:
        raise Hong(msg)


# ------------------------------------------------------------------ chứng chỉ SSL tự ký có hạn tuỳ chỉnh (thuần Python, không cần openssl)
_NHO = [p for p in range(2, 400) if all(p % d for d in range(2, int(p ** 0.5) + 1))]


def _nguyen_to(n):
    for p in _NHO:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(14):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _so_nguyen_to(bits):
    while True:
        n = secrets.randbits(bits) | (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if _nguyen_to(n):
            return n


def _tao_khoa_rsa(bits=2048):
    e = 65537
    while True:
        p, q = _so_nguyen_to(bits // 2), _so_nguyen_to(bits // 2)
        if p != q and math.gcd(e, (p - 1) * (q - 1)) == 1:
            break
    n = p * q
    d = pow(e, -1, (p - 1) * (q - 1))
    return {"n": n, "e": e, "d": d, "p": p, "q": q}


def _der(tag, nd):
    n = len(nd)
    if n < 128:
        dai = bytes([n])
    else:
        b = n.to_bytes((n.bit_length() + 7) // 8, "big")
        dai = bytes([0x80 | len(b)]) + b
    return bytes([tag]) + dai + nd


def _d_int(n):
    b = n.to_bytes(max(1, (n.bit_length() + 8) // 8), "big")
    return _der(0x02, b)


def _d_oid(s):
    a = [int(x) for x in s.split()]  # OID viết cách nhau bằng dấu cách
    out = bytes([a[0] * 40 + a[1]])
    for x in a[2:]:
        t = [x & 0x7F]
        x >>= 7
        while x:
            t.append(0x80 | (x & 0x7F))
            x >>= 7
        out += bytes(reversed(t))
    return _der(0x06, out)


def _seq(*xs):
    return _der(0x30, b"".join(xs))


def _tao_chung_chi(khoa, nb, na, ten="localhost"):
    """Chứng chỉ tự ký, hiệu lực từ nb đến na (datetime UTC). Trả DER."""
    sha_rsa = _seq(_d_oid("1 2 840 113549 1 1 11"), _der(0x05, b""))
    cn = _seq(_der(0x31, _seq(_d_oid("2 5 4 3"), _der(0x0C, ten.encode()))))
    gio = lambda d: _der(0x17, d.strftime("%y%m%d%H%M%SZ").encode())  # noqa: E731
    spk = _seq(_d_int(khoa["n"]), _d_int(khoa["e"]))
    spki = _seq(_seq(_d_oid("1 2 840 113549 1 1 1"), _der(0x05, b"")), _der(0x03, b"\x00" + spk))
    ski = hashlib.sha1(spk).digest()
    ext = _seq(
        _seq(_d_oid("2 5 29 19"), _der(0x01, b"\xff"), _der(0x04, _seq(_der(0x01, b"\xff")))),
        _seq(_d_oid("2 5 29 15"), _der(0x01, b"\xff"), _der(0x04, _der(0x03, b"\x02\xa4"))),
        _seq(_d_oid("2 5 29 37"), _der(0x04, _seq(_d_oid("1 3 6 1 5 5 7 3 1")))),
        _seq(_d_oid("2 5 29 17"), _der(0x04, _seq(_der(0x82, b"localhost"), _der(0x87, bytes([127, 0, 0, 1]))))),
        _seq(_d_oid("2 5 29 14"), _der(0x04, _der(0x04, ski))),
        _seq(_d_oid("2 5 29 35"), _der(0x04, _seq(_der(0x80, ski)))),
    )
    tbs = _seq(_der(0xA0, _d_int(2)), _d_int(secrets.randbits(63) + 1), sha_rsa, cn, _seq(gio(nb), gio(na)), cn, spki, _der(0xA3, ext))
    k = (khoa["n"].bit_length() + 7) // 8
    ti = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(tbs).digest()
    em = b"\x00\x01" + b"\xff" * (k - len(ti) - 3) + b"\x00" + ti
    sig = pow(int.from_bytes(em, "big"), khoa["d"], khoa["n"]).to_bytes(k, "big")
    return _seq(tbs, sha_rsa, _der(0x03, b"\x00" + sig))


def _pem(nhan, der):
    b = base64.b64encode(der).decode()
    return f"-----BEGIN {nhan}-----\n" + "\n".join(b[i:i + 64] for i in range(0, len(b), 64)) + f"\n-----END {nhan}-----\n"


class ChungChi:
    """Một chứng chỉ tự ký đã ghi ra tệp .pem (chứng chỉ) và -khoa.pem (khoá riêng của máy chủ giả)."""

    def __init__(self, thu, ten, khoa, nb, na):
        self.nb, self.na = nb, na
        self.cert = Path(thu) / f"{ten}.pem"
        self.khoa = Path(thu) / f"{ten}-khoa.pem"
        self.cert.write_text(_pem("CERTIFICATE", _tao_chung_chi(khoa, nb, na)), encoding="ascii")
        rsa = _seq(_d_int(0), _d_int(khoa["n"]), _d_int(khoa["e"]), _d_int(khoa["d"]), _d_int(khoa["p"]), _d_int(khoa["q"]),
                   _d_int(khoa["d"] % (khoa["p"] - 1)), _d_int(khoa["d"] % (khoa["q"] - 1)), _d_int(pow(khoa["q"], -1, khoa["p"])))
        loai = "RSA PRIVATE KEY"
        self.khoa.write_text(_pem(loai, rsa), encoding="ascii")


_KHOA_RSA = []


def khoa_rsa():
    if not _KHOA_RSA:
        t = time.time()
        _KHOA_RSA.append(_tao_khoa_rsa())
        CHI_TIET.append(("P4", [f"sinh khoá RSA 2048 thuần Python mất {time.time() - t:.1f} giây"]))
    return _KHOA_RSA[0]


def gio_tron(**kw):
    return (datetime.datetime.now(UTC) + datetime.timedelta(**kw)).replace(microsecond=0)


# ------------------------------------------------------------------ máy chủ giả
class _HTTP(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False
    ssl_ctx = None

    def get_request(self):
        sock, addr = self.socket.accept()
        if self.ssl_ctx is not None:
            sock = self.ssl_ctx.wrap_socket(sock, server_side=True, do_handshake_on_connect=False)
        return sock, addr

    def handle_error(self, request, client_address):
        pass


class _Chay:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.dong()

    def bat_dau(self, httpd):
        self.httpd = httpd
        self.cong = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()

    def dong(self):
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:  # noqa: BLE001
            pass


class MayChuWeb(_Chay):
    """Website giả. che_do: ok | 500 | trang_trang (200 nhưng thiếu chữ) | cham (ngủ cham giây rồi mới trả)."""

    def __init__(self, chu="Cửa hàng Sao Mai", chung_chi=None):
        self.chu, self.che_do, self.cham, self.hong_n = chu, "ok", 30.0, 0
        self.duong = []
        self._khoa = threading.Lock()
        may = self
        mau = (VD / "trang-gia.html").read_text(encoding="utf-8")

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"

            def do_GET(self):
                with may._khoa:
                    may.duong.append(self.path)
                    loi_nay = may.hong_n > 0
                    if loi_nay:
                        may.hong_n -= 1
                try:
                    if "khong-co-trang-nay" in self.path:
                        return self._tra(404, "khong co trang")
                    if loi_nay or may.che_do == "500":
                        return self._tra(500, "loi may chu gia")
                    if may.che_do == "cham":
                        time.sleep(may.cham)
                    if may.che_do == "trang_trang":
                        return self._tra(200, "<html></html>")
                    self._tra(200, mau.replace("{{CHU}}", may.chu))
                except OSError:
                    pass

            def _tra(self, ma, body):
                b = body.encode("utf-8")
                self.send_response(ma)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def log_message(self, *a):
                pass

        httpd = _HTTP(("127.0.0.1", 0), H)
        self.ctx = None
        if chung_chi:
            self.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            self.ctx.load_cert_chain(str(chung_chi.cert), str(chung_chi.khoa))
            httpd.ssl_ctx = self.ctx
        self.bat_dau(httpd)

    def doi_chung_chi(self, chung_chi):
        self.ctx.load_cert_chain(str(chung_chi.cert), str(chung_chi.khoa))

    def dem(self, duong):
        with self._khoa:
            return sum(1 for p in self.duong if p.split("?")[0] == duong)

    @property
    def url(self):
        return f"{'https' if self.ctx else 'http'}://127.0.0.1:{self.cong}/"


class MayChuTele(_Chay):
    """Máy chủ Telegram giả: ghi lại mọi tin gửi tới /bot<token>/sendMessage."""

    def __init__(self):
        self.tin, self.che_do = [], "ok"
        may = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length", "0"))
                f = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8"))
                m = re.match(r"^/bot([^/]+)/sendMessage$", self.path)
                if not m or may.che_do != "ok":
                    self.send_response(500 if may.che_do == "500" else 429 if may.che_do == "429" else 404)
                    self.end_headers()
                    return
                may.tin.append({"token": m.group(1), "chat_id": (f.get("chat_id") or [""])[0], "text": (f.get("text") or [""])[0]})
                b = b'{"ok":true}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def log_message(self, *a):
                pass

        self.bat_dau(_HTTP(("127.0.0.1", 0), H))

    @property
    def url(self):
        return f"http://127.0.0.1:{self.cong}"


class MayChuRDAP(_Chay):
    """RDAP giả kèm danh sách đuôi tên miền (bootstrap). han: {tên miền: datetime}."""

    def __init__(self):
        self.han, self.dem, self.kich_ban = {}, {}, {}
        may = self

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                may.dem[self.path] = may.dem.get(self.path, 0) + 1
                acts = may.kich_ban.get(self.path)
                if acts:
                    a = acts.pop(0)
                    if a == "ngat":  # đóng kết nối mà không trả gì (RemoteDisconnected)
                        self.close_connection = True
                        return
                    if a in ("500", "429"):
                        b = b"{}"
                        self.send_response(int(a))
                        if a == "429":
                            self.send_header("Retry-After", "1")
                        self.send_header("Content-Length", str(len(b)))
                        self.end_headers()
                        self.wfile.write(b)
                        return
                goc = f"http://127.0.0.1:{may.cong}"
                if self.path == "/bootstrap.json":
                    return self._json(200, {"version": "1.0", "services": [[["kiemthu"], [goc + "/rdap/"]], [["loi"], [goc + "/rdap-loi/"]],
                                                                          [["khongngay"], [goc + "/rdap-khong-ngay/"]]]})
                m = re.match(r"^/rdap/domain/(.+)$", self.path)
                if m:
                    d = may.han.get(m.group(1))
                    if d is None:
                        return self._json(404, {"errorCode": 404})
                    return self._json(200, {"events": [{"eventAction": "registration", "eventDate": "2020-01-01T00:00:00Z"},
                                                       {"eventAction": "expiration", "eventDate": d.strftime("%Y-%m-%dT%H:%M:%SZ")}]})
                if self.path.startswith("/rdap-khong-ngay/domain/"):
                    return self._json(200, {"events": [{"eventAction": "registration", "eventDate": "2020-01-01T00:00:00Z"}]})
                self._json(500, {"errorCode": 500})

            def _json(self, ma, d):
                b = json.dumps(d).encode()
                self.send_response(ma)
                self.send_header("Content-Type", "application/rdap+json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def log_message(self, *a):
                pass

        self.bat_dau(_HTTP(("127.0.0.1", 0), H))

    @property
    def bootstrap(self):
        return f"http://127.0.0.1:{self.cong}/bootstrap.json"


class MaySMTP:
    """SMTP giả (EHLO, STARTTLS, AUTH PLAIN, MAIL, RCPT, DATA). che_do: ok | tu_choi (từ chối MAIL FROM)."""

    def __init__(self, tai_khoan, mat_khau, chung_chi=None, smtps=False, che_do="ok"):
        self.thu, self.tai_khoan, self.mat_khau, self.che_do, self.smtps = [], tai_khoan, mat_khau, che_do, smtps
        self.ctx = None
        if chung_chi:
            self.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            self.ctx.load_cert_chain(str(chung_chi.cert), str(chung_chi.khoa))
        self.dung = False
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(8)
        self.cong = self.sock.getsockname()[1]
        threading.Thread(target=self._vong, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.dung = True
        try:
            self.sock.close()
        except OSError:
            pass

    def _vong(self):
        while not self.dung:
            try:
                c, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._xu_ly, args=(c,), daemon=True).start()

    def _xu_ly(self, c):
        buf = b""

        def dong():
            nonlocal buf
            while b"\r\n" not in buf:
                d = c.recv(4096)
                if not d:
                    raise EOFError
                buf += d
            l, _, buf = buf.partition(b"\r\n")
            return l.decode("utf-8", "replace")

        def gui(t):
            c.sendall((t + "\r\n").encode())

        try:
            c.settimeout(15)
            tls = False
            if self.smtps:
                c = self.ctx.wrap_socket(c, server_side=True)
                tls = True
            gui("220 may-gia ESMTP")
            thu = {"tu": "", "den": [], "data": b"", "tls": False, "auth": None}
            dang_nhap = None
            while True:
                l = dong()
                lenh = l.upper()
                if lenh.startswith("EHLO") or lenh.startswith("HELO"):
                    gui("250-may-gia")
                    if self.ctx and not tls:
                        gui("250-STARTTLS")
                    gui("250 AUTH PLAIN")
                elif lenh == "STARTTLS":
                    gui("220 san sang")
                    c = self.ctx.wrap_socket(c, server_side=True)
                    tls, buf = True, b""
                elif lenh.startswith("AUTH PLAIN"):
                    phan = l.split(None, 2)
                    if len(phan) < 3:
                        gui("334 ")
                        phan = [None, None, dong()]
                    _, tk, mk = base64.b64decode(phan[2]).decode("utf-8", "replace").split("\0")
                    dang_nhap = (tk, mk)
                    if tk == self.tai_khoan and mk == self.mat_khau:
                        gui("235 dang nhap xong")
                    else:
                        gui("535 sai tai khoan hoac mat khau")
                elif lenh.startswith("MAIL FROM"):
                    if self.che_do == "tu_choi":
                        gui("554 tu choi gui")
                        continue
                    thu["tu"] = l.split(":", 1)[1].strip().strip("<>")
                    gui("250 ok")
                elif lenh.startswith("RCPT TO"):
                    thu["den"].append(l.split(":", 1)[1].strip().strip("<>"))
                    gui("250 ok")
                elif lenh == "DATA":
                    gui("354 gui di, ket thuc bang dau cham")
                    dong_data = []
                    while True:
                        x = dong()
                        if x == ".":
                            break
                        dong_data.append(x[1:] if x.startswith("..") else x)
                    thu["data"] = ("\r\n".join(dong_data) + "\r\n").encode("utf-8")
                    thu["tls"], thu["auth"] = tls, dang_nhap
                    self.thu.append(thu)
                    thu = {"tu": "", "den": [], "data": b"", "tls": False, "auth": None}
                    gui("250 da nhan")
                elif lenh == "QUIT":
                    gui("221 tam biet")
                    return
                else:
                    gui("250 ok")
        except (EOFError, OSError, ssl.SSLError):
            pass
        finally:
            try:
                c.close()
            except OSError:
                pass


# ------------------------------------------------------------------ dựng môi trường thử và chạy lệnh của skill
def moi_truong(extra=None, giu_bytecode=False, proxy_nhanh=True, nghi_rdap="0.2"):
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(("TELEGRAM_", "CANH_"))}
    if nghi_rdap:
        e["CANH_RDAP_NGHI_GIAY"] = nghi_rdap  # thử lại RDAP nghỉ ngắn cho bộ kiểm chạy nhanh; mặc định thật là 3 giây
    e["PYTHONIOENCODING"] = "utf-8"
    if giu_bytecode:
        e.pop("PYTHONDONTWRITEBYTECODE", None)
    else:
        e["PYTHONDONTWRITEBYTECODE"] = "1"
    if proxy_nhanh:
        e["NO_PROXY"] = e["no_proxy"] = "127.0.0.1,localhost"
    e.update(extra or {})
    return e


def chay_lenh(sc, args, env=None, han=180, bo_b=False, cwd=None):
    cmd = [sys.executable] + ([] if bo_b else ["-B"]) + [str(Path(sc) / args[0])] + [str(x) for x in args[1:]]
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=han, env=env if env is not None else moi_truong(), cwd=cwd)
    except subprocess.TimeoutExpired:
        raise Hong(f"lệnh chạy quá {han} giây: {' '.join(str(x) for x in args)[:100]}")
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


class Bi:
    """Khoá giả sinh ngẫu nhiên mỗi lần chạy bộ kiểm, để thử xem có lọt ra không."""

    def __init__(self):
        self.token = f"{secrets.randbelow(900000000) + 100000000}:{secrets.token_urlsafe(24)}"
        self.chat = "-100" + str(secrets.randbelow(10 ** 9) + 10 ** 9)
        self.smtp = secrets.token_urlsafe(14)
        self.query = "ChiaKhoaNhay" + secrets.token_hex(5)

    def env(self, tele=None, smtp=True):
        e = {}
        if tele is not None:
            e.update({"TELEGRAM_BOT_TOKEN": self.token, "TELEGRAM_CHAT_ID": self.chat, "TELEGRAM_API_BASE": tele.url})
        if smtp:
            e["CANH_SMTP_MAT_KHAU"] = self.smtp
        return e

    def gia_tri(self):
        return {"token": self.token, "phần bí mật của token": self.token.split(":", 1)[1], "chat id": self.chat, "mật khẩu SMTP": self.smtp}


class Cau:
    """Một thư mục thử: tệp cấu hình, dữ liệu, các đầu ra đã in (để soát rò rỉ)."""

    def __init__(self, thu, sc, ten):
        self.d = Path(thu) / ten
        self.d.mkdir(parents=True)
        self.sc = Path(sc)
        self.ra = []
        self.cfg = self.d / "cau-hinh.json"

    def ghi(self, cfg, ten="cau-hinh.json"):
        p = self.d / ten
        p.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
        if ten == "cau-hinh.json":
            self.cfg = p
        return p

    def chay(self, *args, env=None, han=180, cfg=True):
        a = list(args)
        if cfg and len(a) == 1 and a[0] in ("chay", "xem", "thu"):
            a.append(self.cfg)
        rc, out = chay_lenh(self.sc, ["canh_nhieu.py"] + a, env=env, han=han)
        self.ra.append(out)
        return rc, out

    def state(self, du_lieu="du-lieu"):
        return json.loads((self.d / du_lieu / "trang-thai.json").read_text(encoding="utf-8"))

    def sua_state(self, ham, du_lieu="du-lieu"):
        p = self.d / du_lieu / "trang-thai.json"
        st = json.loads(p.read_text(encoding="utf-8"))
        ham(st)
        p.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")


def cau_hinh_thu(a, b, c):
    s = (VD / "cau-hinh-thu.json").read_text(encoding="utf-8")
    for k, v in (("__CONG_A__", a), ("__CONG_B__", b), ("__CONG_C__", c)):
        can(k in s, f"mẫu cau-hinh-thu.json thiếu {k}")
        s = s.replace(k, str(v.cong))
    return json.loads(s)


def quet_ro(cau, bi, ngoai=()):
    """Không giá trị bí mật nào được nằm trong đầu ra đã in hay trong bất kỳ tệp nào thư mục thử ghi ra (trừ tệp bí mật do chính người dùng tạo)."""
    for ten, v in bi.gia_tri().items():
        for out in cau.ra:
            can(v not in out, f"{ten} lọt ra màn hình")
        for p in cau.d.rglob("*"):
            if p.is_file() and p.name not in ngoai:
                can(v.encode() not in p.read_bytes(), f"{ten} lọt vào tệp {p.name}")


def doc_thu(m):
    """Đọc thư SMTP giả đã nhận: trả (tiêu đề, nội dung đã giải mã, toàn bộ tệp thô). Nội dung thư có thể mã hoá base64 nên phải đọc bản giải mã mới thấy chữ thật."""
    msg = email.message_from_bytes(m["data"], policy=email.policy.default)
    return str(msg["Subject"]), msg.get_content(), m["data"]


def tin_ve(t):
    return [x["text"] for x in t.tin]


# ------------------------------------------------------------------ P1 nhiều site, luật kiểm lại lần hai
def kb_nhap_nhay(thu, sc):
    """Hỏng một lần rồi sống lại trong lần kiểm lại thì KHÔNG được báo."""
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuWeb("Nội thất Hoa Mai") as Cm, MayChuTele() as T:
        cau = Cau(thu, sc, "nhap-nhay")
        cau.ghi(cau_hinh_thu(A, Bm, Cm))
        env = moi_truong(bi.env(T))
        Bm.hong_n = 1
        rc, out = cau.chay("chay", env=env)
        can(rc == 0, f"một lần hỏng rồi sống lại mà lệnh thoát mã {rc}: " + out[-300:])
        can(len(T.tin) == 0, "hỏng một lần rồi sống lại trong lần kiểm lại mà vẫn báo: " + str(tin_ve(T))[:200])
        can(Bm.dem("/") >= 2, "không kiểm lại trang vừa hỏng")
    return "hỏng một lần rồi sống ngay lần kiểm lại: không báo"


def t_p1(thu, sc):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuWeb("Nội thất Hoa Mai") as Cm, MayChuTele() as T:
        cau = Cau(thu, sc, "p1")
        cau.ghi(cau_hinh_thu(A, Bm, Cm))
        env = moi_truong(bi.env(T))
        rc, out = cau.chay("chay", env=env)
        can(rc == 0 and "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "3 site, 3 sống, 0 hỏng" in out, "lần chạy đầu (cả ba site sống) không đúng: " + out[-500:])
        can(len(T.tin) == 0, "site sống mà vẫn báo tin")
        st = cau.state()
        can(set(st["sites"]) == {"Cửa hàng Sao Mai", "Thực phẩm Bình An", "Nội thất Hoa Mai"}, "trạng thái không có đủ ba site riêng")
        # B hỏng
        Bm.che_do = "500"
        n0 = Bm.dem("/")
        rc, out = cau.chay("chay", env=env)
        can(rc == 1, f"một site hỏng mà mã thoát là {rc}")
        can(len(T.tin) == 1, f"phải đúng 1 tin khi B hỏng, có {len(T.tin)}")
        t = T.tin[0]
        can("Thực phẩm Bình An CÓ THỂ ĐANG SẬP" in t["text"] and "Cửa hàng Sao Mai" not in t["text"] and "Nội thất Hoa Mai" not in t["text"],
            "tin báo sập phải nêu đúng site hỏng và không nhắc site khác: " + t["text"][:200])
        can(t["token"] == bi.token and t["chat_id"] == bi.chat, "tin không gửi bằng token và chat id đã đặt")
        can(Bm.dem("/") - n0 >= 2 and Bm.dem("/lien-he/") >= 2, "trang hỏng không được kiểm lại sau khi chờ (luật hỏng hai lần liền)")
        st = cau.state()["sites"]
        can(st["Thực phẩm Bình An"]["sap"] and not st["Cửa hàng Sao Mai"]["sap"] and not st["Nội thất Hoa Mai"]["sap"], "trạng thái từng site không riêng")
        can(not st["Thực phẩm Bình An"]["hien_tai"]["ok"] and st["Cửa hàng Sao Mai"]["hien_tai"]["ok"], "kết quả hiện tại từng site sai")
        # lần sau chưa tới hạn nhắc: không báo thêm
        rc, out = cau.chay("chay", env=env)
        can(rc == 1 and len(T.tin) == 1, "chưa tới 60 phút mà báo lại")

        def lui(st):
            st["sites"]["Thực phẩm Bình An"]["nhac"] -= 61 * 60
        cau.sua_state(lui)
        rc, out = cau.chay("chay", env=env)
        can(len(T.tin) == 2 and "(nhắc lại)" in T.tin[1]["text"] and "Sập từ" in T.tin[1]["text"], "quá 60 phút phải nhắc lại đúng một tin: " + str(tin_ve(T))[:300])
        # sống lại
        Bm.che_do = "ok"
        rc, out = cau.chay("chay", env=env)
        can(rc == 0 and len(T.tin) == 3, f"sống lại phải báo đúng một tin, tin hiện có {len(T.tin)}")
        can("Thực phẩm Bình An sống lại" in T.tin[2]["text"] and re.search(r"khoảng \d+ phút", T.tin[2]["text"]) and "Cửa hàng Sao Mai" not in T.tin[2]["text"],
            "tin sống lại sai nội dung: " + T.tin[2]["text"])
        rc, out = cau.chay("chay", env=env)
        can(len(T.tin) == 3 and rc == 0, "đã sống lại mà vẫn báo thêm")
        can(not cau.state()["sites"]["Thực phẩm Bình An"]["sap"], "sống lại mà vẫn còn cờ sập")
        quet_ro(cau, bi)
    kb_nhap_nhay(thu, sc)
    return "3 site riêng; hỏng hai lần liền mới báo (một tin, nêu đúng site); nhắc lại sau 60 phút; sống lại một tin; hỏng một lần rồi sống không báo"


# ------------------------------------------------------------------ P2 một site hỏng không chặn, không che site khác
def kb_song_song(thu, sc, ten="p2"):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Nội thất Hoa Mai") as Cm, MayChuTele() as T:
        cham = [MayChuWeb(f"Treo {i}") for i in range(3)]
        try:
            for m in cham:
                m.che_do = "cham"
                m.cham = 30
            dong = socket.socket()
            dong.bind(("127.0.0.1", 0))
            cong_dong = dong.getsockname()[1]
            dong.close()
            sites = [{"ten": "Cửa hàng Sao Mai", "chu": "Cửa hàng Sao Mai", "trang": [A.url], "ssl": False},
                     {"ten": "Nội thất Hoa Mai", "chu": "Nội thất Hoa Mai", "trang": [Cm.url], "ssl": False}]
            sites += [{"ten": f"Site treo {i}", "trang": [m.url], "ssl": False} for i, m in enumerate(cham)]
            sites += [{"ten": "Site đóng cổng", "trang": [f"http://127.0.0.1:{cong_dong}/"], "ssl": False}]
            cau = Cau(thu, sc, ten)
            cau.ghi({"ten": "thử song song", "han_giay": 2, "cho_lan_2_giay": 1, "du_lieu": "du-lieu", "sites": sites})
            env = moi_truong(bi.env(T))
            t0 = time.time()
            rc, out = cau.chay("chay", env=env)
            dt = time.time() - t0
            return cau, T, rc, out, dt, [m.url for m in cham]
        finally:
            for m in cham:
                m.dong()


def t_p2(thu, sc):
    cau, T, rc, out, dt, _ = kb_song_song(thu, sc)
    can(rc == 1, f"có site hỏng mà mã thoát là {rc}: " + out[-300:])
    can(dt < 11, f"ba site treo mỗi site mất khoảng 5 giây mà cả lượt chạy {dt:.1f} giây: các site đang bị kiểm nối đuôi nhau")
    st = cau.state()["sites"]
    can(st["Cửa hàng Sao Mai"]["hien_tai"]["ok"] and st["Nội thất Hoa Mai"]["hien_tai"]["ok"], "site sống bị che hoặc bị kéo theo site hỏng")
    can(not st["Cửa hàng Sao Mai"]["sap"] and not st["Nội thất Hoa Mai"]["sap"], "site sống bị đánh dấu sập")
    for i in range(3):
        x = st[f"Site treo {i}"]["hien_tai"]
        can(not x["ok"] and x["trang"][0]["ma"] == "HetGio", f"site treo {i} phải hỏng với mã HetGio, đang là {x['trang'][0]['ma']}")
    can(not st["Site đóng cổng"]["hien_tai"]["ok"], "site đóng cổng phải hỏng")
    ten_sap = sorted(re.match(r"(.+?) CÓ THỂ", x).group(1) for x in tin_ve(T))
    can(ten_sap == ["Site treo 0", "Site treo 1", "Site treo 2", "Site đóng cổng"], f"phải đúng 4 tin cho 4 site hỏng, đang là {ten_sap}")
    can(all("Cửa hàng Sao Mai" not in x and "Nội thất Hoa Mai" not in x for x in tin_ve(T)), "tin báo của site hỏng nhắc tới site sống")
    chi = [f"6 site (2 sống, 3 treo, 1 đóng cổng) chạy xong trong {dt:.1f} giây (nối đuôi sẽ mất khoảng 16 giây)"]
    # hạn tổng
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Treo") as Tr:
        Tr.che_do, Tr.cham = "cham", 30
        c2 = Cau(thu, sc, "p2-han-tong")
        c2.ghi({"ten": "hạn tổng", "han_giay": 10, "cho_lan_2_giay": 1, "han_tong_giay": 5, "du_lieu": "du-lieu",
                "sites": [{"ten": "Cửa hàng Sao Mai", "chu": "Cửa hàng Sao Mai", "trang": [A.url], "ssl": False}, {"ten": "Site treo", "trang": [Tr.url], "ssl": False}]})
        t0 = time.time()
        rc, out = c2.chay("chay", env=moi_truong())
        dt2 = time.time() - t0
        st = c2.state()["sites"]
        can(dt2 < 9, f"hạn tổng 5 giây mà lượt chạy mất {dt2:.1f} giây")
        can(st["Site treo"]["hien_tai"]["trang"][0]["ma"] == "QuaHanTong" and "quá 5 giây" in st["Site treo"]["hien_tai"]["trang"][0]["ly"], "site quá hạn tổng không được ghi rõ lý do")
        can(st["Cửa hàng Sao Mai"]["hien_tai"]["ok"] and rc == 1, "site sống bị che khi có site quá hạn tổng")
    chi.append(f"hạn tổng 5 giây: site treo bị ghi \"QuaHanTong\", lượt chạy {dt2:.1f} giây, site sống vẫn đạt")
    CHI_TIET.append(("P2", chi))
    return f"{dt:.1f} giây cho 6 site (3 treo, 1 đóng cổng); site sống không bị che; hạn tổng ghi rõ lý do"


# ------------------------------------------------------------------ P3 trang trạng thái
RE_NGOAI = [r"(?i)\b(?:src|href|action|data|poster)\s*=\s*[\"']?\s*(?:https?:)?//", r"(?i)url\s*\(", r"(?i)@import", r"(?i)<script", r"(?i)<link", r"(?i)<iframe",
            r"(?i)<img", r"(?i)<form", r"(?i)<object", r"(?i)<embed"]


def kiem_html_sach(h):
    can("<!doctype html>" in h.lower()[:40], "không phải tài liệu HTML đầy đủ")
    can('name="viewport"' in h and "width=device-width" in h, "thiếu thẻ viewport cho điện thoại")
    can("@media" in h and "max-width:760px" in h and "overflow-wrap" in h, "thiếu quy tắc co giãn cho màn hình hẹp")
    for pat in RE_NGOAI:
        m = re.search(pat, h)
        can(not m, f"trang có thứ tải từ bên ngoài hoặc mã chạy được: '{m.group(0) if m else ''}'")


def kb_trang_trang_thai(thu, sc, ten="p3"):
    bi = Bi()
    ten_la = 'Cửa hàng <u onclick=alert(1)>"Sao" Mai</u> & Co'
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuTele() as T:
        cau = Cau(thu, sc, ten)
        cau.ghi({"ten": "Nhóm <thử>", "han_giay": 3, "cho_lan_2_giay": 1, "du_lieu": "du-lieu", "trang_html": "trang/tinh-trang.html",
                 "sites": [{"ten": ten_la, "chu": "Cửa hàng Sao Mai", "trang": [A.url + "?khoa=" + bi.query], "ssl": False},
                           {"ten": "Thực phẩm Bình An", "chu": "Thực phẩm Bình An", "trang": [Bm.url], "ssl": False}]})
        env = moi_truong(bi.env(T))
        html_p = cau.d / "trang" / "tinh-trang.html"
        giai = []
        for buoc, che_do in enumerate(["ok", "500", "500", "ok"], 1):
            Bm.che_do = che_do
            rc, out = cau.chay("chay", env=env)
            can(html_p.is_file(), "chưa có tệp HTML trang trạng thái ở nơi cấu hình chỉ định")
            h = html_p.read_text(encoding="utf-8")
            kiem_html_sach(h)
            giai.append(h)
            n_thanh = h.count('class="b o"') + h.count('class="b x"')
            can(n_thanh == 2 * buoc, f"sau {buoc} lần chạy phải có {2 * buoc} vạch lịch sử (2 site), thấy {n_thanh}: trang không tự cập nhật")
            if che_do == "ok" and buoc == 1:
                can("Cả 2 site đang sống" in h and "Đang hỏng" not in h, "lần đầu cả hai sống mà trang không nói vậy")
            if buoc == 2:
                can("Đang hỏng" in h and "1 trên 2 site đang hỏng" in h and "Thực phẩm Bình An" in h and "Sự cố gần đây" in h and "hỏng từ" in h,
                    "trang không nêu site đang hỏng và sự cố")
        h = giai[-1]
        can("Đang sống" in h and "Đang hỏng" not in h and "kéo dài" in h, "sau khi sống lại, trang phải nói đang sống và ghi sự cố đã kết thúc")
        can("50,00% (4 lần kiểm)" in h, "tỉ lệ sống của site hỏng 2 trên 4 lần phải là 50,00% (4 lần kiểm)")
        can("100,00% (4 lần kiểm)" in h, "tỉ lệ sống của site sống cả 4 lần phải là 100,00%")
        can("<u onclick" not in h and "&lt;u onclick" in h and "Nhóm &lt;thử&gt;" in h, "tên site và tên nhóm chưa được thoát ký tự HTML")
        can(bi.query not in h and all(bi.query not in x for x in tin_ve(T)) and all(bi.query not in o for o in cau.ra)
            and bi.query not in (cau.d / "du-lieu" / "trang-thai.json").read_text(encoding="utf-8"),
            "phần sau dấu ? của địa chỉ (có thể là khoá) lọt vào trang, tin báo hoặc màn hình")
        can(any(bi.query in p for p in A.duong), "máy không thật sự gọi địa chỉ có tham số (phép thử vô nghĩa)")
        quet_ro(cau, bi)
    return h, giai


def t_p3(thu, sc):
    h, giai = kb_trang_trang_thai(thu, sc)
    CHI_TIET.append(("P3", [f"trang {len(h)} byte, cập nhật qua 4 lần chạy (vạch lịch sử 2, 4, 6, 8), không src/href/script/link/url() bên ngoài"]))
    return "tự cập nhật mỗi lần chạy, sống/hỏng, sự cố, tỉ lệ sống, viewport, không tải gì ngoài, tên site được thoát HTML, không lộ khoá"


# ------------------------------------------------------------------ P4 hạn SSL
def kb_ssl(thu, sc, day_du=True):
    bi = Bi()
    k = khoa_rsa()
    d = Path(thu) / "ssl-chung-chi"
    d.mkdir(parents=True, exist_ok=True)
    gan = ChungChi(d, "gan", k, gio_tron(days=-1), gio_tron(days=5, hours=2))
    xa = ChungChi(d, "xa", k, gio_tron(days=-1), gio_tron(days=300, hours=2))
    het = ChungChi(d, "het", k, gio_tron(days=-400), gio_tron(days=-3, hours=2))
    with MayChuWeb("Cửa hàng Sao Mai", gan) as Wg, MayChuWeb("Nội thất Hoa Mai", xa) as Wx, MayChuWeb("Thực phẩm Bình An", het) as Wh, MayChuTele() as T:
        cau = Cau(thu, sc, "p4")
        (cau.d / "ca-gan-xa.pem").write_text(gan.cert.read_text() + xa.cert.read_text(), encoding="ascii")
        shutil.copy(xa.cert, cau.d / "ca-xa.pem")
        shutil.copy(het.cert, cau.d / "ca-het.pem")
        cau.ghi({"ten": "thử SSL", "han_giay": 3, "cho_lan_2_giay": 1, "ssl_moi_phut": 0, "du_lieu": "du-lieu",
                 "sites": [{"ten": "SSL gần hạn", "chu": "Cửa hàng Sao Mai", "trang": [Wg.url], "ca": "ca-gan-xa.pem"},
                           {"ten": "SSL xa hạn", "chu": "Nội thất Hoa Mai", "trang": [Wx.url], "ca": "ca-xa.pem"},
                           {"ten": "SSL đã hết hạn", "chu": "Thực phẩm Bình An", "trang": [Wh.url], "ca": "ca-het.pem"},
                           {"ten": "Không kiểm SSL", "chu": "Nội thất Hoa Mai", "trang": [Wx.url], "ca": "ca-xa.pem", "ssl": False}]})
        env = moi_truong(bi.env(T))
        rc, out = cau.chay("chay", env=env)
        can(rc == 1, f"có site hết hạn chứng chỉ mà mã thoát là {rc}: " + out[-400:])
        st = cau.state()["sites"]

        def han(ten):
            return st[ten]["ssl"]["han"]
        can(st["SSL gần hạn"]["hien_tai"]["ok"] and st["SSL xa hạn"]["hien_tai"]["ok"], "trang có chứng chỉ tự ký đã tin cậy phải kiểm được: " + out[-400:])
        can(st["SSL gần hạn"]["ssl"]["con_ngay"] == 5 and st["SSL xa hạn"]["ssl"]["con_ngay"] == 300 and st["SSL đã hết hạn"]["ssl"]["con_ngay"] == -3,
            f"số ngày còn lại sai: {[st[x]['ssl']['con_ngay'] for x in ('SSL gần hạn', 'SSL xa hạn', 'SSL đã hết hạn')]} (đúng: 5, 300, -3)")
        can(han("SSL gần hạn") == gan.na.strftime("%Y-%m-%dT%H:%M:%SZ") and han("SSL xa hạn") == xa.na.strftime("%Y-%m-%dT%H:%M:%SZ")
            and han("SSL đã hết hạn") == het.na.strftime("%Y-%m-%dT%H:%M:%SZ"), "ngày hết hạn đọc ra không khớp ngày đã đặt trong chứng chỉ")
        # đối chiếu độc lập với bộ đọc chứng chỉ của chính Python (chỉ làm được khi chứng chỉ còn hạn và được tin)
        ctx = ssl.create_default_context()
        ctx.load_verify_locations(cafile=str(gan.cert))
        with socket.create_connection(("127.0.0.1", Wg.cong), timeout=10) as s:
            with ctx.wrap_socket(s, server_hostname="127.0.0.1") as ss:
                py = datetime.datetime.fromtimestamp(ssl.cert_time_to_seconds(ss.getpeercert()["notAfter"]), UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        can(py == han("SSL gần hạn"), f"ngày hạn máy đọc ({han('SSL gần hạn')}) khác bộ đọc của Python ({py})")
        can(st["SSL đã hết hạn"]["hien_tai"]["trang"][0]["ma"] == "LoiChungChiSSL", "chứng chỉ hết hạn: trang phải báo LoiChungChiSSL")
        can(not st["Không kiểm SSL"].get("ssl"), "site khai ssl=false mà vẫn đọc hạn chứng chỉ")
        tin = tin_ve(T)
        ssl_tin = [x for x in tin if "chứng chỉ SSL" in x]
        can(len(ssl_tin) == 2 and any("SSL gần hạn" in x and "còn 5 ngày" in x for x in ssl_tin) and any("SSL đã hết hạn" in x and "ĐÃ HẾT HẠN 3 ngày trước" in x for x in ssl_tin),
            "phải có đúng 2 tin SSL (gần hạn còn 5 ngày; đã hết hạn 3 ngày trước): " + str(ssl_tin)[:400])
        can(not any("SSL xa hạn" in x for x in tin), "chứng chỉ còn 300 ngày mà vẫn báo")
        n_tin = len(tin)
        rc, out = cau.chay("chay", env=env)
        can(len(T.tin) == n_tin, "chứng chỉ không đổi mà lần chạy sau báo SSL lại (mỗi mức chỉ báo một lần)")
        if not day_du:
            return "ssl cơ bản"
        # gia hạn: máy chủ đổi sang chứng chỉ 300 ngày, rồi trở lại 5 ngày
        Wg.doi_chung_chi(xa)
        rc, out = cau.chay("chay", env=env)
        s2 = cau.state()["sites"]["SSL gần hạn"]["ssl"]
        can(s2["con_ngay"] == 300 and s2.get("nguong_da_bao") is None and len(T.tin) == n_tin, f"gia hạn xong mà trạng thái chưa đặt lại: {s2}")
        Wg.doi_chung_chi(gan)
        rc, out = cau.chay("chay", env=env)
        can(len(T.tin) == n_tin + 1 and "còn 5 ngày" in T.tin[-1]["text"], "kỳ hạn mới về lại mức thấp phải báo lại một tin")
        quet_ro(cau, bi)
    return "5 ngày, 300 ngày, đã hết hạn 3 ngày; khớp bộ đọc của Python; báo mỗi mức một lần; gia hạn thì đặt lại"


def t_p4(thu, sc):
    return kb_ssl(thu, sc)


# ------------------------------------------------------------------ P5 hạn tên miền
def kb_ten_mien(thu, sc, ten="p5"):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuRDAP() as R, MayChuTele() as T:
        han1 = gio_tron(days=10, hours=2)
        R.han["cua-hang.kiemthu"] = han1
        mk = lambda ten, mien: {"ten": ten, "chu": "Cửa hàng Sao Mai", "trang": [A.url], "ssl": False, "ten_mien": mien}  # noqa: E731
        cau = Cau(thu, sc, ten)
        cau.ghi({"ten": "thử tên miền", "han_giay": 3, "cho_lan_2_giay": 1, "du_lieu": "du-lieu",
                 "sites": [mk("Tên miền có hạn", "cua-hang.kiemthu"), mk("RDAP lỗi 500", "x.loi"), mk("RDAP không có ngày", "y.khongngay"),
                           mk("Đuôi không hỗ trợ", "vi-du.example"), mk("Không khai tên miền", None)]})
        env = moi_truong({**bi.env(T), "CANH_RDAP_BOOTSTRAP": R.bootstrap})
        rc, out = cau.chay("chay", env=env)
        can(rc == 0, f"mã thoát {rc}: " + out[-400:])
        st = cau.state()["sites"]
        a = st["Tên miền có hạn"]["ten_mien"]
        can(a["han"] == han1.strftime("%Y-%m-%dT%H:%M:%SZ") and a["con_ngay"] == 10, f"hạn tên miền đọc sai: {a}")
        for ten_s, mau in (("RDAP lỗi 500", "máy chủ RDAP trả mã 500"), ("RDAP không có ngày", "không trả ngày hết hạn"), ("Đuôi không hỗ trợ", "đuôi .example không có trong danh sách")):
            x = st[ten_s]["ten_mien"]
            can(x["han"] is None and x["con_ngay"] is None and mau in (x["loi"] or ""), f"{ten_s}: phải ghi 'không tra được' kèm lý do thật ({mau}), đang là {x}")
        can(not st["Không khai tên miền"].get("ten_mien"), "site không khai ten_mien mà vẫn tra")
        can("không tra được" in out and "đuôi .example" in out, "dòng tóm tắt không nói rõ tên miền nào không tra được")
        tin = tin_ve(T)
        can(len(tin) == 1 and "cua-hang.kiemthu còn 10 ngày" in tin[0], "phải đúng 1 tin cho tên miền sắp hết hạn (còn 10 ngày), tên miền không tra được không được báo gì: " + str(tin)[:300])
        h = (cau.d / "du-lieu" / "trang-trang-thai.html").read_text(encoding="utf-8")
        can("vi-du.example: không tra được (đuôi .example" in h and "cua-hang.kiemthu còn 10 ngày" in h, "trang trạng thái không nói rõ hạn tên miền hoặc 'không tra được'")
        dem0 = dict(R.dem)
        can(dem0.get("/bootstrap.json") == 1 and dem0.get("/rdap/domain/cua-hang.kiemthu") == 1, f"số lần gọi RDAP lần đầu lạ: {dem0}")
        rc, out = cau.chay("chay", env=env)
        can(R.dem == dem0, "lần chạy sau lại gọi RDAP trong khi chưa tới kỳ tra (phải dùng bộ nhớ đệm): " + str(R.dem))
        # tới kỳ tra, hạn rút ngắn còn 3 ngày
        R.han["cua-hang.kiemthu"] = gio_tron(days=3, hours=2)

        def cu(st):
            st["sites"]["Tên miền có hạn"]["ten_mien"]["kiem_luc"] -= 25 * 3600
        cau.sua_state(cu)
        rc, out = cau.chay("chay", env=env)
        can(R.dem.get("/rdap/domain/cua-hang.kiemthu") == 2 and R.dem.get("/bootstrap.json") == 1, f"tới kỳ phải tra lại đúng một lần, không tải lại danh sách: {R.dem}")
        can(len(T.tin) == 2 and "còn 3 ngày" in T.tin[1]["text"], "hạn rút còn 3 ngày phải báo thêm một tin")
        rc, out = cau.chay("chay", env=env)
        can(len(T.tin) == 2, "cùng mức mà báo lại")
        quet_ro(cau, bi)
    return "có hạn thì báo đúng mức; RDAP lỗi, thiếu ngày, đuôi không hỗ trợ đều ghi 'không tra được' kèm lý do và không báo; có bộ nhớ đệm"


def t_p5(thu, sc):
    return kb_ten_mien(thu, sc)


# ------------------------------------------------------------------ P16 RDAP lỗi tạm thì thử lại
def kb_rdap_thu_lai(thu, sc, ten="p16"):
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuRDAP() as R:
        R.han["thu-lai.kiemthu"] = gio_tron(days=20, hours=2)
        R.han["hong-het.kiemthu"] = gio_tron(days=20, hours=2)
        R.han["cho-429.kiemthu"] = gio_tron(days=20, hours=2)
        R.kich_ban["/rdap/domain/thu-lai.kiemthu"] = ["ngat"]
        R.kich_ban["/rdap/domain/hong-het.kiemthu"] = ["ngat", "500", "ngat"]
        R.kich_ban["/rdap/domain/cho-429.kiemthu"] = ["429"]
        mk = lambda ten, mien: {"ten": ten, "chu": "Cửa hàng Sao Mai", "trang": [A.url], "ssl": False, "ten_mien": mien}  # noqa: E731
        cau = Cau(thu, sc, ten)
        cau.ghi({"ten": "thử tra lại", "han_giay": 3, "cho_lan_2_giay": 1, "du_lieu": "du-lieu",
                 "sites": [mk("Ngắt một lần", "thu-lai.kiemthu"), mk("Hỏng cả ba lần", "hong-het.kiemthu"), mk("Bị 429 có Retry-After", "cho-429.kiemthu"),
                           mk("404 dứt khoát", "khong-co.kiemthu")]})
        env = moi_truong({"CANH_RDAP_BOOTSTRAP": R.bootstrap})
        t0 = time.time()
        rc, out = cau.chay("chay", env=env)
        dt = time.time() - t0
        st = cau.state()["sites"]
        a = st["Ngắt một lần"]["ten_mien"]
        can(a["han"] and a["con_ngay"] == 20 and R.dem["/rdap/domain/thu-lai.kiemthu"] == 2, f"ngắt kết nối lần đầu, lần hai đúng thì phải ra hạn (đã gọi {R.dem.get('/rdap/domain/thu-lai.kiemthu')} lần): {a}")
        b = st["Hỏng cả ba lần"]["ten_mien"]
        can(b["han"] is None and b["con_ngay"] is None and R.dem["/rdap/domain/hong-het.kiemthu"] == 3 and "đã thử 3 lần" in b["loi"] and "RemoteDisconnected" in b["loi"],
            f"hỏng cả ba lần phải ghi 'không tra được' kèm lý do thật và 'đã thử 3 lần': {b} (gọi {R.dem.get('/rdap/domain/hong-het.kiemthu')} lần)")
        c = st["Bị 429 có Retry-After"]["ten_mien"]
        can(c["han"] and R.dem["/rdap/domain/cho-429.kiemthu"] == 2 and dt >= 0.95, f"429 kèm Retry-After 1 giây phải chờ rồi thử lại ({dt:.1f} giây): {c}")
        d = st["404 dứt khoát"]["ten_mien"]
        can(d["han"] is None and R.dem["/rdap/domain/khong-co.kiemthu"] == 1 and "mã 404" in d["loi"] and not d.get("tam"), f"404 là lỗi dứt khoát, không được thử lại: {d} (gọi {R.dem.get('/rdap/domain/khong-co.kiemthu')} lần)")
        can(b.get("tam") is True, "lỗi tạm phải được đánh dấu để lần sau tra lại sớm")
        # lỗi tạm không bị nhớ lâu: lần chạy sau 15 phút tra lại, lúc đó máy chủ đã ổn
        n = R.dem["/rdap/domain/hong-het.kiemthu"]
        rc, out = cau.chay("chay", env=env)
        can(R.dem["/rdap/domain/hong-het.kiemthu"] == n, "chưa tới 15 phút mà đã tra lại lỗi tạm")

        def cu(st):
            st["sites"]["Hỏng cả ba lần"]["ten_mien"]["kiem_luc"] -= 16 * 60
        cau.sua_state(cu)
        rc, out = cau.chay("chay", env=env)
        e = cau.state()["sites"]["Hỏng cả ba lần"]["ten_mien"]
        can(R.dem["/rdap/domain/hong-het.kiemthu"] == n + 1 and e["han"] and not e.get("tam"), f"sau 15 phút phải tra lại và ra hạn: {e}")
    return "ngắt lần đầu thì lần hai ra hạn; hỏng ba lần thì ghi lý do và 'đã thử 3 lần'; 429 chờ Retry-After; 404 không thử lại; lỗi tạm tra lại sau 15 phút"


def t_p16(thu, sc):
    return kb_rdap_thu_lai(thu, sc)


# ------------------------------------------------------------------ P6 địa chỉ công cộng thật
def t_p6(thu, sc):
    """Phụ thuộc mạng công cộng: không có mạng, hoặc dịch vụ ngoài không trả lời sau các lần thử lại thì BỎ QUA (miễn là máy xử lý đúng:
    ghi 'không tra được' kèm lý do thật, không đoán). Chỉ CHƯA ĐẠT khi máy làm sai."""
    try:
        with socket.create_connection(("example.com", 443), timeout=8):
            pass
    except OSError as e:
        raise BoQua(f"không có mạng tới example.com ({type(e).__name__})")
    cau = Cau(thu, sc, "p6")
    cau.ghi({"ten": "địa chỉ công cộng", "han_giay": 20, "cho_lan_2_giay": 5, "du_lieu": "du-lieu",
             "sites": [{"ten": "Trang ví dụ công cộng", "chu": "Example Domain", "trang": ["https://example.com/"], "ten_mien": "example.com"}]})
    rc, out = cau.chay("chay", env=moi_truong(proxy_nhanh=False, nghi_rdap=None), han=200)
    s = cau.state()["sites"]["Trang ví dụ công cộng"]
    x = s["hien_tai"]["trang"][0]
    if not s["hien_tai"]["ok"]:
        can(not isinstance(x["ma"], int), "example.com trả về nhưng trang không qua kiểm: " + out[-400:])
        raise BoQua(f"example.com không trả lời lúc này ({x['ma']}); máy đã báo hỏng đúng cách")
    sl = s["ssl"]
    if not (sl and sl.get("han")):
        can(sl and sl.get("loi"), "không đọc được hạn SSL mà cũng không ghi lý do: " + str(sl))
        raise BoQua(f"không đọc được chứng chỉ example.com lúc này ({sl['loi']}); máy đã ghi lý do")
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection(("example.com", 443), timeout=15) as sk:
            with ctx.wrap_socket(sk, server_hostname="example.com") as ss:
                py = datetime.datetime.fromtimestamp(ssl.cert_time_to_seconds(ss.getpeercert()["notAfter"]), UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    except OSError as e:
        raise BoQua(f"không tới được example.com để đối chiếu chứng chỉ ({type(e).__name__})")
    can(sl["han"] == py, f"hạn SSL thật máy đọc ({sl['han']}) khác bộ đọc của Python ({py})")
    tm = s["ten_mien"]
    if not (tm and tm.get("han")):
        can(tm and tm.get("loi") and tm.get("con_ngay") is None and "không tra được" in out, f"RDAP không trả lời mà máy không ghi 'không tra được' kèm lý do thật: {tm}")
        if tm.get("tam"):
            raise BoQua(f"mạng hoặc dịch vụ tra tên miền không trả lời lúc này ({tm['loi']}); máy đã ghi 'không tra được' kèm lý do, không đoán")
        raise Hong(f"RDAP thật trả lỗi dứt khoát cho example.com: {tm['loi']}")
    can(0 < tm["con_ngay"] < 3000, f"hạn tên miền example.com vô lý: {tm}")
    CHI_TIET.append(("P6", [f"example.com: SSL còn {sl['con_ngay']} ngày (hạn {sl['han']}), tên miền còn {tm['con_ngay']} ngày (hạn {tm['han']}), trang {s['hien_tai']['giay']:.1f} giây"]))
    return f"example.com thật: trang đạt, SSL còn {sl['con_ngay']} ngày khớp Python, tên miền còn {tm['con_ngay']} ngày (RDAP)"


# ------------------------------------------------------------------ P7 email
def kb_email(thu, sc, ten="p7", chi_ban_dau=False):
    bi = Bi()
    k = khoa_rsa()
    d = Path(thu) / ten
    d.mkdir(parents=True, exist_ok=True)
    cc = ChungChi(d, "smtp", k, gio_tron(days=-1), gio_tron(days=30))
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MaySMTP("canh@example.com", bi.smtp) as S1, \
            MaySMTP("canh@example.com", bi.smtp, cc) as S2, MaySMTP("canh@example.com", bi.smtp, cc, smtps=True) as S3:
        cau = Cau(thu, sc, ten + "-chay")
        shutil.copy(cc.cert, cau.d / "ca-smtp.pem")

        def cfg(mail):
            return {"ten": "thử email", "han_giay": 3, "cho_lan_2_giay": 1, "du_lieu": "du-lieu", "telegram": False, "email": mail,
                    "sites": [{"ten": "Cửa hàng Sao Mai", "chu": "Cửa hàng Sao Mai", "trang": [A.url], "ssl": False},
                              {"ten": "Thực phẩm Bình An", "chu": "Thực phẩm Bình An", "trang": [Bm.url], "ssl": False}]}
        base = {"tai_khoan": "canh@example.com", "tu": "canh@example.com", "den": ["chu-web@example.com", "ban@example.com"]}
        env = moi_truong(bi.env(None))
        cau.ghi(cfg({**base, "may_chu": "127.0.0.1", "cong": S1.cong, "bao_mat": "khong"}))
        rc, out = cau.chay("chay", env=env)
        can(rc == 0 and not S1.thu, "mọi site sống mà vẫn gửi email")
        Bm.che_do = "500"
        rc, out = cau.chay("chay", env=env)
        can(rc == 1 and len(S1.thu) == 1, f"site hỏng phải gửi đúng 1 email, có {len(S1.thu)}: " + out[-400:])
        m = S1.thu[0]
        tieu, nd, tho = doc_thu(m)
        can(tieu.startswith("[Canh web]") and "Thực phẩm Bình An" in tieu and "sập" in tieu, f"tiêu đề email sai: {tieu}")
        can("Thực phẩm Bình An CÓ THỂ ĐANG SẬP" in nd and "Cửa hàng Sao Mai" not in nd and "500" in nd, "nội dung email sai: " + nd[:300])
        can(m["den"] == ["chu-web@example.com", "ban@example.com"] and m["tu"] == "canh@example.com", f"người gửi hoặc người nhận sai: {m['tu']} {m['den']}")
        can(m["auth"] == ("canh@example.com", bi.smtp), "máy chủ SMTP giả không nhận được đúng tài khoản và mật khẩu (đăng nhập hỏng)")
        can(bi.smtp not in nd and bi.smtp not in tieu and bi.smtp.encode() not in tho, "mật khẩu SMTP nằm trong nội dung thư")
        if chi_ban_dau:
            quet_ro(cau, bi)
            return "email"
        Bm.che_do = "ok"
        rc, out = cau.chay("chay", env=env)
        can(len(S1.thu) == 2 and "sống lại" in str(email.message_from_bytes(S1.thu[1]["data"], policy=email.policy.default)["Subject"]), "sống lại phải gửi đúng một email nữa")
        # STARTTLS và SSL, chứng chỉ máy chủ thư tự ký được tin qua khoá "ca"
        for ten_c, S, bm in (("starttls", S2, "starttls"), ("ssl", S3, "ssl")):
            c2 = Cau(thu, sc, f"{ten}-{ten_c}")
            shutil.copy(cc.cert, c2.d / "ca-smtp.pem")
            Bm.che_do = "ok"
            c2.ghi(cfg({**base, "may_chu": "127.0.0.1", "cong": S.cong, "bao_mat": bm, "ca": "ca-smtp.pem"}))
            Bm.che_do = "500"
            rc, out = c2.chay("chay", env=env)
            can(len(S.thu) == 1 and S.thu[0]["tls"] is True, f"{ten_c}: thư phải tới qua kênh mã hoá: " + out[-400:])
            can(bi.smtp not in doc_thu(S.thu[0])[1] and bi.smtp.encode() not in S.thu[0]["data"], f"{ten_c}: mật khẩu nằm trong thư")
            quet_ro(c2, bi)
        # lỗi gửi thì không đánh dấu đã báo, lần sau thử lại
        c3 = Cau(thu, sc, f"{ten}-loi")
        Bm.che_do = "500"
        with MaySMTP("canh@example.com", bi.smtp, che_do="tu_choi") as S4:
            c3.ghi(cfg({**base, "may_chu": "127.0.0.1", "cong": S4.cong, "bao_mat": "khong"}))
            rc, out = c3.chay("chay", env=env)
            can(rc == 3 and "chưa gửi được" in out and "SMTPSenderRefused" in out, f"SMTP từ chối mà mã thoát {rc} / không nói rõ: " + out[-500:])
            can(not c3.state()["sites"]["Thực phẩm Bình An"]["sap"], "email chưa gửi được mà đã đánh dấu đã báo (sẽ mất tin)")
        with MaySMTP("canh@example.com", bi.smtp) as S5:
            c3.ghi(cfg({**base, "may_chu": "127.0.0.1", "cong": S5.cong, "bao_mat": "khong"}))
            rc, out = c3.chay("chay", env=env)
            can(rc == 1 and len(S5.thu) == 1, "sửa SMTP xong, lần chạy sau phải gửi lại tin còn nợ")
        # sai mật khẩu: nói rõ, không in mật khẩu
        with MaySMTP("canh@example.com", "mat-khau-khac-" + secrets.token_hex(3)) as S6:
            c4 = Cau(thu, sc, f"{ten}-sai-mk")
            c4.ghi(cfg({**base, "may_chu": "127.0.0.1", "cong": S6.cong, "bao_mat": "khong"}))
            rc, out = c4.chay("chay", env=env)
            can(rc == 3 and "SMTPAuthenticationError" in out and "535" in out, "sai mật khẩu SMTP phải báo rõ lỗi đăng nhập: " + out[-400:])
            quet_ro(c4, bi)
        # thiếu biến mật khẩu
        c5 = Cau(thu, sc, f"{ten}-thieu-mk")
        c5.ghi(cfg({**base, "may_chu": "127.0.0.1", "cong": S1.cong, "bao_mat": "khong"}))
        rc, out = c5.chay("thu", env=moi_truong(), cfg=True)
        can(rc != 0 and "CANH_SMTP_MAT_KHAU" in out, "thiếu mật khẩu SMTP phải nêu tên biến cần đặt: " + out[-300:])
        # lệnh thu
        n = len(S1.thu)
        rc, out = cau.chay("thu", env=env)
        can(rc == 0 and len(S1.thu) == n + 1 and "[THU]" in str(email.message_from_bytes(S1.thu[-1]["data"], policy=email.policy.default)["Subject"]), "lệnh thu phải gửi email có chữ [THU]")
        quet_ro(cau, bi)
    return "tiêu đề, nội dung, người gửi, người nhận, đăng nhập đúng; STARTTLS và SSL; lỗi gửi thì thử lại; sai mật khẩu nói rõ; mật khẩu không lọt"


def t_p7(thu, sc):
    return kb_email(thu, sc)


# ------------------------------------------------------------------ P8 Telegram
def kb_telegram_dai(thu, sc):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuTele() as T:
        A.che_do = "500"
        cau = Cau(thu, sc, "p8-dai")
        trang = [A.url + ("d" * 90) + str(i) + "/" for i in range(80)]
        cau.ghi({"ten": "thử tin dài", "han_giay": 3, "cho_lan_2_giay": 1, "du_lieu": "du-lieu",
                 "sites": [{"ten": "Site nhiều trang", "trang": trang, "ssl": False}]})
        rc, out = cau.chay("chay", env=moi_truong(bi.env(T)))
        can(len(T.tin) == 1, f"phải 1 tin, có {len(T.tin)}: " + out[-300:])
        n = len(T.tin[0]["text"])
        can(n <= 4096, f"tin dài {n} ký tự, quá giới hạn 4096 của Telegram")
        can(n >= 3500 and "bị cắt bớt" in T.tin[0]["text"], f"tin dài phải bị cắt bớt có ghi chú, đang dài {n}")
    return n


def t_p8(thu, sc):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuTele() as T:
        cau = Cau(thu, sc, "p8")
        cau.ghi({"ten": "thử Telegram", "han_giay": 3, "cho_lan_2_giay": 1, "du_lieu": "du-lieu",
                 "sites": [{"ten": "Cửa hàng Sao Mai", "chu": "Cửa hàng Sao Mai", "trang": [A.url], "ssl": False},
                           {"ten": "Thực phẩm Bình An", "chu": "Thực phẩm Bình An", "trang": [Bm.url, Bm.url + "lien-he/"], "ssl": False}]})
        env = moi_truong(bi.env(T))
        # lệnh thu
        rc, out = cau.chay("thu", env=env)
        can(rc == 0 and len(T.tin) == 1 and T.tin[0]["text"].startswith("[THU]") and "Web không sập" in T.tin[0]["text"], "lệnh thu phải gửi một tin có chữ [THU]: " + out[-300:])
        can("DÁN NGUYÊN KHỐI" in out and "Telegram: đã gửi" in out, "lệnh thu thiếu khối báo người dùng")
        # trang hiện chữ khác: 200 nhưng thiếu chữ cần có vẫn tính là hỏng
        Bm.che_do = "trang_trang"
        rc, out = cau.chay("chay", env=env)
        can(rc == 1 and len(T.tin) == 2 and "thiếu chữ cần có" in T.tin[1]["text"] and "Thực phẩm Bình An CÓ THỂ ĐANG SẬP" in T.tin[1]["text"],
            "trang 200 nhưng thiếu chữ phải bị báo: " + str(tin_ve(T))[:300])
        can(re.search(r"- http://127\.0\.0\.1:\d+/ 200 [\d.]+s thiếu chữ cần có", T.tin[1]["text"]), "dòng trang hỏng thiếu địa chỉ, mã hoặc thời gian")
        # gửi lỗi thì không đánh dấu đã báo
        Bm.che_do = "500"
        T.che_do = "500"
        c2 = Cau(thu, sc, "p8-loi")
        shutil.copy(cau.cfg, c2.d / "cau-hinh.json")
        c2.cfg = c2.d / "cau-hinh.json"
        rc, out = c2.chay("chay", env=env)
        can(rc == 3 and "chưa gửi được" in out and "Telegram trả mã 500" in out, f"Telegram lỗi mà mã thoát {rc}: " + out[-400:])
        can(not c2.state()["sites"]["Thực phẩm Bình An"]["sap"], "tin chưa tới Telegram mà đã đánh dấu đã báo")
        T.che_do = "ok"
        n0 = len(T.tin)
        rc, out = c2.chay("chay", env=env)
        can(rc == 1 and len(T.tin) == n0 + 1, "Telegram chạy lại được thì lần sau phải gửi tin còn nợ")
        # chưa cấu hình kênh: chỉ in
        c3 = Cau(thu, sc, "p8-khong-kenh")
        shutil.copy(cau.cfg, c3.d / "cau-hinh.json")
        c3.cfg = c3.d / "cau-hinh.json"
        n1 = len(T.tin)
        rc, out = c3.chay("chay", env=moi_truong())
        can(rc == 1 and len(T.tin) == n1 and "chưa gửi được cho ai: chưa cấu hình kênh báo" in out, "chưa có token mà không nói rõ chưa gửi được cho ai: " + out[-300:])
        # --khong-gui: in tin, không gửi, không đánh dấu đã báo
        c4 = Cau(thu, sc, "p8-khong-gui")
        shutil.copy(cau.cfg, c4.d / "cau-hinh.json")
        n2 = len(T.tin)
        rc, out = c4.chay("chay", c4.d / "cau-hinh.json", "--khong-gui", cfg=False, env=env)
        can(len(T.tin) == n2 and "[không gửi]" in out and not c4.state()["sites"]["Thực phẩm Bình An"]["sap"], "--khong-gui không được gửi tin hay đánh dấu đã báo: " + out[-300:])
        quet_ro(cau, bi)
        quet_ro(c2, bi)
        quet_ro(c3, bi)
        quet_ro(c4, bi)
    n = kb_telegram_dai(thu, sc)
    return f"nội dung, chữ thiếu, thu, tin dài bị cắt ({n} ký tự trong 4096), gửi lỗi thì thử lại, token không lọt"


# ------------------------------------------------------------------ P14 chưa có kênh báo: sự cố chưa được coi là đã báo
def kb_chua_co_kenh(thu, sc, ten="p14"):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuWeb("Nội thất Hoa Mai") as Cm, MayChuTele() as T:
        Bm.che_do = Cm.che_do = "500"
        cau = Cau(thu, sc, ten)
        cau.ghi(cau_hinh_thu(A, Bm, Cm))
        khong = moi_truong()
        for lan in (1, 2):
            rc, out = cau.chay("chay", env=khong)
            can(rc == 1 and "chưa gửi được cho ai: chưa cấu hình kênh báo" in out, f"lần {lan} không kênh: khối kết quả phải nói rõ chưa gửi được cho ai: " + out[-700:])
            can(out.count("CÓ THỂ ĐANG SẬP") >= 2, f"lần {lan} không kênh: sự cố đang diễn ra phải được in lại, không được coi là đã báo")
        st = cau.state()["sites"]
        can(not st["Thực phẩm Bình An"]["sap"] and not st["Nội thất Hoa Mai"]["sap"], "chưa có kênh nào mà đã ghi nhớ là đã báo (sẽ không bao giờ báo khi có kênh)")
        # sự cố đã kéo dài từ lâu: lúc có kênh tin phải nói rõ muộn
        def lui(st):
            for t in ("Thực phẩm Bình An", "Nội thất Hoa Mai"):
                st["sites"][t]["su_co"][-1]["tu"] -= 3600
        cau.sua_state(lui)
        env = moi_truong(bi.env(T))
        rc, out = cau.chay("chay", env=env)
        can(rc == 1 and len(T.tin) == 2, f"thêm kênh Telegram rồi chạy: phải gửi ngay đúng 1 tin cho mỗi site đang hỏng (2), có {len(T.tin)}: " + out[-500:])
        ten_sap = sorted(re.match(r"(.+?) CÓ THỂ", x).group(1) for x in tin_ve(T))
        can(ten_sap == ["Nội thất Hoa Mai", "Thực phẩm Bình An"] and all("Cửa hàng Sao Mai" not in x for x in tin_ve(T)), f"tin gửi không đúng các site đang hỏng: {ten_sap}")
        st2 = cau.state()["sites"]
        for x in tin_ve(T):
            ten_s = re.match(r"(.+?) CÓ THỂ", x).group(1)
            gio_phat_hien = time.strftime("%H:%M %d/%m", time.localtime(st2[ten_s]["su_co"][-1]["tu"]))
            gio_gui = time.strftime("%H:%M %d/%m", time.localtime(st2[ten_s]["hien_tai"]["t"]))
            can(f"CÓ THỂ ĐANG SẬP ({gio_phat_hien})" in x, f"giờ trong tin phải là giờ PHÁT HIỆN trong sổ ({gio_phat_hien}), không phải giờ gửi ({gio_gui}): " + x[:120])
            can("Báo trễ vì lúc đó chưa có kênh báo" in x and f"Máy phát hiện hỏng từ {gio_phat_hien}" in x, "tin báo bù phải ghi rõ báo trễ và giờ phát hiện: " + x)
        can(gio_phat_hien != gio_gui, "phép kiểm vô nghĩa: giờ phát hiện trùng giờ gửi")
        rc, out = cau.chay("chay", env=env)
        can(len(T.tin) == 2, f"đã báo rồi mà lần sau gửi lặp ({len(T.tin)} tin)")
        Bm.che_do = "ok"
        rc, out = cau.chay("chay", env=env)
        can(len(T.tin) == 3 and "Thực phẩm Bình An sống lại" in T.tin[2]["text"] and "khoảng 6" in T.tin[2]["text"], "sống lại phải đúng một tin, tính số phút từ lúc hỏng thật: " + str(tin_ve(T)[-1:]))
        quet_ro(cau, bi)
    return "không kênh: sự cố không bị coi là đã báo; thêm kênh thì gửi ngay đúng một tin mỗi site hỏng, nói rõ hỏng từ lúc nào; không lặp; sống lại tính từ lúc hỏng thật"


def t_p14(thu, sc):
    return kb_chua_co_kenh(thu, sc)


# ------------------------------------------------------------------ P15 mỗi site luôn có dòng SSL và tên miền
def t_p15(thu, sc):
    with MayChuWeb("Cửa hàng Sao Mai") as A:
        cau = Cau(thu, sc, "p15")
        cau.ghi({"ten": "thử hai dòng", "han_giay": 2, "cho_lan_2_giay": 1, "du_lieu": "du-lieu",
                 "sites": [{"ten": "Địa chỉ IP http", "chu": "Cửa hàng Sao Mai", "trang": [A.url]},
                           {"ten": "Tắt SSL, có tên máy", "trang": ["https://localhost:9/"], "ssl": False},
                           {"ten": "Có tên miền khai", "chu": "Cửa hàng Sao Mai", "trang": [A.url], "ten_mien": "vi-du.example"}]})
        rc, out = cau.chay("chay", env=moi_truong({"CANH_RDAP_BOOTSTRAP": "http://127.0.0.1:9/khong-co.json"}))
        khoi = out.split("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")[1].split("===== HẾT KHỐI")[0].splitlines()
        mong = {"Địa chỉ IP http": ("SSL: không có (mọi địa chỉ của site là http", "Tên miền: không tra (địa chỉ là số IP"),
                "Tắt SSL, có tên máy": ('SSL: không kiểm (cấu hình khai "ssl": false)', 'Tên miền: không tra (chưa khai "ten_mien"'),
                "Có tên miền khai": ("SSL: không có (mọi địa chỉ của site là http", "Tên miền: vi-du.example: không tra được")}
        for ten, (a, b) in mong.items():
            i = next((k for k, l in enumerate(khoi) if l.startswith(f"- {ten}:")), None)
            can(i is not None, f"khối kết quả thiếu site {ten}")
            can(khoi[i + 1].strip().startswith(a) and khoi[i + 2].strip().startswith(b), f"{ten}: hai dòng SSL và tên miền sai hoặc thiếu: {khoi[i + 1:i + 3]}")
        h = (cau.d / "du-lieu" / "trang-trang-thai.html").read_text(encoding="utf-8")
        can(h.count("<dt>Chứng chỉ SSL</dt>") == 3 and h.count("<dt>Tên miền</dt>") == 3, "trang trạng thái phải có mục SSL và Tên miền cho mỗi site")
        can("không có (mọi địa chỉ của site là http" in h and "không tra (địa chỉ là số IP" in h and 'không kiểm (cấu hình khai &quot;ssl&quot;: false)' in h
            and "không tra (chưa khai" in h, "trang trạng thái thiếu lý do khi không áp dụng")
    return "mỗi site luôn có dòng SSL và Tên miền, không áp dụng thì ghi lý do (http, số IP, ssl=false, chưa khai ten_mien), cả khối in lẫn trang HTML"


# ------------------------------------------------------------------ P9 chạy nhiều lệnh cùng lúc
def kb_song_song_lenh(thu, sc, so=4):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuWeb("Nội thất Hoa Mai") as Cm, MayChuTele() as T:
        Bm.che_do = "500"
        cau = Cau(thu, sc, "p9")
        cau.ghi(cau_hinh_thu(A, Bm, Cm))
        env = moi_truong(bi.env(T))
        cmd = [sys.executable, "-B", str(Path(sc) / "canh_nhieu.py"), "chay", str(cau.cfg)]
        ps = [subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env) for _ in range(so)]
        outs = []
        for p in ps:
            try:
                o, _ = p.communicate(timeout=120)
            except subprocess.TimeoutExpired:
                p.kill()
                raise Hong("một lệnh chạy song song bị kẹt quá 120 giây (khoá tệp treo?)")
            outs.append((p.returncode, o.decode("utf-8", "replace")))
        cau.ra += [o for _, o in outs]
        can(all(rc == 1 for rc, _ in outs), f"mã thoát các lệnh song song: {[rc for rc, _ in outs]}")
        can(len(T.tin) == 1, f"{so} lệnh chạy cùng lúc phải báo đúng 1 tin (không báo trùng), có {len(T.tin)}")
        st = cau.state()
        for ten, s in st["sites"].items():
            can(s["tong_lan"] == so and len(s["lich_su"]) == so, f"{ten}: {so} lần chạy phải ghi đủ {so} lần kiểm, ghi {s['tong_lan']} (mất lần ghi)")
        can(not list((cau.d / "du-lieu").glob("*.tmp")) and not (cau.d / "du-lieu" / "khoa.lock").exists(), "còn tệp .tmp hoặc khoá sau khi chạy xong")
        h = (cau.d / "du-lieu" / "trang-trang-thai.html").read_text(encoding="utf-8")
        can(h.startswith("<!doctype html>") and h.rstrip().endswith("</html>"), "trang trạng thái bị ghi dở khi chạy song song")
    return so


def t_p9(thu, sc):
    n = kb_song_song_lenh(thu, sc)
    return f"{n} lệnh cùng lúc: 1 tin duy nhất, đủ {n} lần ghi cho từng site, không còn tệp tạm hay khoá"


# ------------------------------------------------------------------ P10 khoá giả không lọt ra
def t_p10(thu, sc):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuWeb("Nội thất Hoa Mai") as Cm, MayChuTele() as T, MaySMTP("canh@example.com", bi.smtp) as S:
        Bm.che_do = "500"
        cau = Cau(thu, sc, "p10")
        cfg = cau_hinh_thu(A, Bm, Cm)
        cfg["tep_bi_mat"] = "bi-mat.env"
        cfg["email"] = {"may_chu": "127.0.0.1", "cong": S.cong, "bao_mat": "khong", "tai_khoan": "canh@example.com", "tu": "canh@example.com", "den": ["ban@example.com"]}
        cau.ghi(cfg)
        # lệnh bi-mat tạo tệp mẫu, không ghi đè khi đã có
        bm = cau.d / "bi-mat.env"
        rc, out = cau.chay("bi-mat", "--tep", bm, "--cau-hinh", cau.cfg, cfg=False)
        can(rc == 0 and bm.is_file() and "TELEGRAM_BOT_TOKEN=" in bm.read_text(encoding="utf-8"), "lệnh bi-mat không tạo tệp mẫu")
        can("Bước tiếp:" in out and str(cau.cfg) in out, "lệnh bi-mat không in lệnh bước tiếp đúng tệp cấu hình")
        if os.name != "nt":
            can((bm.stat().st_mode & 0o077) == 0, "tệp bí mật phải chỉ chủ máy đọc được (chmod 600)")
        noi_dung = bm.read_text(encoding="utf-8").replace("TELEGRAM_BOT_TOKEN=", f"TELEGRAM_BOT_TOKEN={bi.token}").replace(
            "TELEGRAM_CHAT_ID=", f"TELEGRAM_CHAT_ID={bi.chat}").replace("CANH_SMTP_MAT_KHAU=", f"CANH_SMTP_MAT_KHAU={bi.smtp}") + f"TELEGRAM_API_BASE={T.url}\n"
        bm.write_text(noi_dung, encoding="utf-8")
        rc, out = cau.chay("bi-mat", "--tep", bm, cfg=False)
        can("Khoá có giá trị: " in out and "TELEGRAM_BOT_TOKEN" in out and bm.read_text(encoding="utf-8") == noi_dung, "chạy lại bi-mat khi tệp đã có phải giữ nguyên nội dung")
        # từ đây không đặt biến môi trường nào: mọi thứ phải lấy từ tệp bí mật
        env = moi_truong()
        rc, out = cau.chay("xem", env=env)
        can(rc == 0 and "Telegram: có đủ TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID" in out and "biến mật khẩu CANH_SMTP_MAT_KHAU: có" in out, "xem phải thấy khoá từ tệp bí mật (không in giá trị): " + out[-600:])
        can("DÁN NGUYÊN KHỐI" in out and "Bước tiếp:" in out and " thu " in out.split("Bước tiếp:")[-1], "xem phải in bước tiếp là lệnh thu")
        can("TELEGRAM_API_BASE" in out and "KHÔNG tới Telegram thật" in out and bi.token not in out, "xem phải cảnh báo khi đang đặt TELEGRAM_API_BASE (biến thử) mà không in token")
        rc, out = cau.chay("thu", env=env)
        can(rc == 0 and len(T.tin) == 1 and len(S.thu) == 1, "thu phải gửi qua cả Telegram và email, khoá lấy từ tệp bí mật: " + out[-400:])
        rc, out = cau.chay("chay", env=env)
        can(rc == 1 and len(T.tin) == 2 and len(S.thu) == 2, f"chay phải báo qua cả hai kênh: Telegram {len(T.tin)}, email {len(S.thu)}: " + out[-400:])
        can(bi.token not in str(T.tin[1]["text"]) and T.tin[1]["token"] == bi.token, "token phải được dùng đúng nhưng không nằm trong nội dung tin")
        rc, out = cau.chay("dat-lich", cau.cfg, "--moi-phut", "5", "--ten", "kiem-thu-xem-truoc", cfg=False)
        can(rc == 0 and "CHƯA TẠO GÌ" in out, "dat-lich không kèm --xac-nhan phải chỉ xem trước: " + out[-300:])
        quet_ro(cau, bi, ngoai=("bi-mat.env",))
        # kiểm hai phía: nếu dán token vào cấu hình thì máy phải nhận ra chỗ nhầm tên biến
        xau = cau.d / "xau.json"
        c2 = dict(cfg)
        c2["email"] = dict(cfg["email"], mat_khau_env=bi.smtp + "!")
        xau.write_text(json.dumps(c2, ensure_ascii=False), encoding="utf-8")
        rc, out = chay_lenh(sc, ["canh_nhieu.py", "xem", xau], env=moi_truong())
        can(rc == 2 and "TÊN biến môi trường" in out and bi.smtp not in out, "dán mật khẩu vào chỗ tên biến phải bị chặn và không in lại mật khẩu: " + out[-300:])
    return "khoá chỉ lấy từ tệp bí mật; xem/thu/chay/dat-lich không in khoá; không có khoá trong state, html, nhật ký; tệp bí mật 600; dán mật khẩu nhầm chỗ bị chặn"


# ------------------------------------------------------------------ P11 cấu hình sai
def t_p11(thu, sc):
    cau = Cau(thu, sc, "p11")
    with MayChuWeb("Cửa hàng Sao Mai") as W:
        cd = Cau(thu, sc, "p11-dau")
        cd.ghi({"ten": "đường dẫn có dấu", "han_giay": 3, "cho_lan_2_giay": 1, "du_lieu": "du-lieu",
                "sites": [{"ten": "A", "chu": "Cửa hàng Sao Mai", "trang": [W.url + "sản-phẩm/ghế-gỗ?loại=có dấu"], "ssl": False}]})
        rc, out = cd.chay("chay", env=moi_truong())
        can(rc == 0 and any("%E1%BA%A3n" in p for p in W.duong), "địa chỉ có chữ có dấu tiếng Việt phải kiểm được (đổi sang dạng mã hoá %): " + out[-300:])
    tot = {"ten": "x", "sites": [{"ten": "A", "trang": ["http://127.0.0.1:9/"]}]}
    ca = [
        ("khoá lạ ở site", {**tot, "sites": [{"ten": "A", "trangg": ["http://127.0.0.1:9/"], "trang": ["http://127.0.0.1:9/"]}]}, 'khoá lạ "trangg"'),
        ("khoá lạ ngoài cùng", {**tot, "han_gay": 5}, 'khoá lạ "han_gay"'),
        ("thiếu trang", {**tot, "sites": [{"ten": "A"}]}, 'thiếu "trang"'),
        ("trùng tên site", {**tot, "sites": [{"ten": "A", "trang": ["http://127.0.0.1:9/"]}, {"ten": "a", "trang": ["http://127.0.0.1:9/"]}]}, "trùng với sites[0]"),
        ("địa chỉ thiếu http", {**tot, "sites": [{"ten": "A", "trang": ["vi-du.example/"]}]}, "phải bắt đầu bằng http:// hoặc https://"),
        ("ten_mien có http", {**tot, "sites": [{"ten": "A", "trang": ["http://127.0.0.1:9/"], "ten_mien": "https://vi-du.example/"}]}, '"ten_mien" phải là tên miền'),
        ("hạn giây sai kiểu", {**tot, "han_giay": "20"}, '"han_giay" phải là một số'),
        ("email thiếu người nhận", {**tot, "email": {"may_chu": "smtp.example.com", "tu": "a@example.com"}}, '"den" phải là'),
        ("bảo mật email lạ", {**tot, "email": {"may_chu": "smtp.example.com", "tu": "a@example.com", "den": "b@example.com", "bao_mat": "tls"}}, '"bao_mat" phải là'),
        ("không có site nào", {"ten": "x", "sites": []}, 'thiếu "sites"'),
    ]
    for ten, cfg, mau in ca:
        p = cau.ghi(cfg, ten="sai.json")
        rc, out = cau.chay("chay", p, cfg=False, env=moi_truong())
        can(rc == 2 and mau in out and "Máy chưa kiểm site nào" in out, f"cấu hình '{ten}': phải dừng mã 2 và nêu '{mau}': " + out[-300:])
        can(not (cau.d / "du-lieu").exists(), f"cấu hình '{ten}' sai mà máy vẫn tạo dữ liệu")
    bom = cau.d / "bom.json"
    bom.write_bytes(b"\xef\xbb\xbf" + json.dumps(tot).encode())
    rc, out = cau.chay("xem", bom, cfg=False, env=moi_truong())
    can(rc == 0, "tệp JSON có BOM (Notepad, PowerShell) phải đọc được: " + out[-200:])
    hong = cau.d / "hong.json"
    hong.write_text('{"ten": "x", "sites": [', encoding="utf-8")
    rc, out = cau.chay("chay", hong, cfg=False, env=moi_truong())
    can(rc == 2 and "không phải JSON đúng" in out, "JSON hỏng phải báo rõ: " + out[-200:])
    rc, out = cau.chay("chay", cau.d / "khong-co.json", cfg=False, env=moi_truong())
    can(rc == 2 and "không thấy tệp cấu hình" in out, "thiếu tệp phải báo rõ")
    rc, out = cau.chay("mau", "--ra", cau.d / "mau" / "cau-hinh.json", cfg=False, env=moi_truong())
    can(rc == 0 and (cau.d / "mau" / "cau-hinh.json").is_file(), "lệnh mau không tạo cấu hình")
    can(str(cau.d / "mau" / "cau-hinh.json") in out.split("Bước tiếp:")[-1], "lệnh mau phải in bước tiếp đúng tệp vừa tạo")
    rc, out = cau.chay("mau", "--ra", cau.d / "mau" / "cau-hinh.json", cfg=False, env=moi_truong())
    can(rc == 2 and "không ghi đè" in out, "lệnh mau không được ghi đè tệp cấu hình đã có")
    rc, out = cau.chay("xem", cau.d / "mau" / "cau-hinh.json", cfg=False, env=moi_truong())
    can(rc == 0 and "2 site, 3 trang" in out and "_email_mau" not in out and "example.com" in out, "cấu hình mẫu phải qua lệnh xem: " + out[-300:])
    mau_vd = VD / "cau-hinh-mau.json"
    can(mau_vd.is_file() and json.loads(mau_vd.read_text(encoding="utf-8")).get("sites"), "vi-du/cau-hinh-mau.json thiếu hoặc hỏng")
    rc, out = cau.chay("xem", mau_vd, cfg=False, env=moi_truong())
    can(rc == 0 and "2 site" in out, "vi-du/cau-hinh-mau.json phải qua lệnh xem: " + out[-300:])
    return "10 kiểu cấu hình sai đều dừng mã 2, nêu đúng khoá, không kiểm site nào; BOM đọc được; mau không ghi đè; địa chỉ có chữ có dấu kiểm được"


# ------------------------------------------------------------------ P12 lịch: xem trước
def danh_sach_lich(sc):
    rc, out = chay_lenh(sc, ["canh_nhieu.py", "ds-lich"], env=moi_truong())
    return out


def t_p12(thu, sc):
    bi = Bi()
    truoc = danh_sach_lich(sc)
    cau = Cau(thu, sc, "p12")
    cau.ghi({"ten": "Nhóm xem trước", "du_lieu": "du-lieu", "sites": [{"ten": "A", "trang": ["http://127.0.0.1:9/"], "ssl": False}]})
    # cửa sổ này có biến Telegram nhưng tệp bí mật không có: lịch không thấy được
    env = moi_truong({"TELEGRAM_BOT_TOKEN": bi.token, "TELEGRAM_CHAT_ID": bi.chat})
    for moi in ("5", "10"):
        rc, out = cau.chay("dat-lich", cau.cfg, "--moi-phut", moi, "--ten", "kiem-thu-xem-truoc", cfg=False, env=env)
        can(rc == 0 and "CHƯA TẠO GÌ" in out and "Nhóm xem trước" in out, f"xem trước mỗi {moi} phút không đúng: " + out[-400:])
        can(f"mỗi {moi} phút" in out, "bản xem trước không nói chu kỳ")
        can(sys.executable in out and "Trình Python lịch sẽ dùng" in out, "bản xem trước không nói rõ trình Python")
        can("CẢNH BÁO" in out and "thư mục tạm" in out, "cấu hình nằm trong thư mục tạm mà không cảnh báo")
        can("KHÔNG thấy được" in out or "không thấy được chúng" in out, "cửa sổ có biến Telegram nhưng lịch không thấy mà bản xem trước không cảnh báo")
        can("đã đăng nhập" in out and "Bước tiếp:" in out and "--xac-nhan" in out.split("Bước tiếp:")[-1], "thiếu nhắc đăng nhập hoặc lệnh bước tiếp kèm --xac-nhan")
        can(bi.token not in out and bi.chat not in out, "bản xem trước in ra token hoặc chat id")
    if sys.platform == "darwin":
        can("StartInterval" in out and "com.canhwebsitesong.kiem-thu-xem-truoc" in out and "--tu-lich" in out, "bản xem trước Mac thiếu nội dung tệp lịch")
        can(bi.token not in out, "token nằm trong nội dung tệp lịch")
    else:
        can("schtasks" in out and "canh-website-song-kiem-thu-xem-truoc" in out and "/MO" in out, "bản xem trước Windows thiếu lệnh schtasks")
    rc, out = cau.chay("dat-lich", cau.cfg, "--moi-phut", "0", "--xac-nhan", cfg=False, env=env)
    can(rc == 2 and "--moi-phut" in out, "chu kỳ 0 phải bị từ chối và không tạo gì: " + out[-200:])
    rc, out = cau.chay("go-lich", "--ten", "kiem-thu-xem-truoc", "--xac-nhan", cfg=False, env=env)
    can(rc == 0 and "Không có lịch nào tên này" in out, "gỡ lịch không có phải nói không có gì: " + out[-200:])
    sau = danh_sach_lich(sc)
    can(sau == truoc and "kiem-thu-xem-truoc" not in sau, "chế độ xem trước đã tạo lịch thật")
    return "xem trước không tạo gì; nêu Python, cảnh báo thư mục tạm và biến môi trường lịch không thấy; chu kỳ sai bị chặn; gỡ lịch không có thì nói rõ"


# ------------------------------------------------------------------ P13 lịch thật
def t_p13(thu, sc, thu_muc_thu):
    goc = Path(thu_muc_thu) if thu_muc_thu else Path.home() / f"canhweb-kiem-thu-lich-{os.getpid()}"
    w = goc / f"lich-{os.getpid()}"
    w.mkdir(parents=True)
    try:
        return _t_p13(thu, sc, w)
    finally:
        shutil.rmtree(w if thu_muc_thu else goc, ignore_errors=True)


def _t_p13(thu, sc, w):
    bi = Bi()
    ten = f"kiem-thu-xoa-di-{os.getpid()}"
    mac = sys.platform == "darwin"
    label = ("com.canhwebsitesong." if mac else "canh-website-song-") + ten
    nhat = []
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuTele() as T:
        Bm.che_do = "500"
        cau = Cau(w, sc, "lich")
        cfg = {"ten": "Nhóm thử lịch", "han_giay": 3, "cho_lan_2_giay": 1, "du_lieu": "du-lieu", "tep_bi_mat": "bi-mat-thu.env",
               "sites": [{"ten": "Cửa hàng Sao Mai", "chu": "Cửa hàng Sao Mai", "trang": [A.url], "ssl": False},
                         {"ten": "Thực phẩm Bình An", "chu": "Thực phẩm Bình An", "trang": [Bm.url], "ssl": False}]}
        cau.ghi(cfg)
        (cau.d / "bi-mat-thu.env").write_text(f"TELEGRAM_BOT_TOKEN={bi.token}\nTELEGRAM_CHAT_ID={bi.chat}\nTELEGRAM_API_BASE={T.url}\nNO_PROXY=127.0.0.1,localhost\n", encoding="utf-8")
        if os.name != "nt":
            os.chmod(cau.d / "bi-mat-thu.env", 0o600)
        env = moi_truong()
        try:
            rc, out = cau.chay("dat-lich", cau.cfg, "--moi-phut", "5", "--ten", ten, "--xac-nhan", cfg=False, env=env)
            can(rc == 0 and "ĐÃ TẠO" in out, "tạo lịch thật không được: " + out[-500:])
            can("thư mục tạm" not in out, "thư mục thử lịch bị coi là thư mục tạm: " + out[-300:])
            nhat.append("tạo: " + [ln for ln in out.splitlines() if "ĐÃ TẠO" in ln][0])
            ds = danh_sach_lich(sc)
            can(ten in ds, "ds-lich không liệt kê lịch vừa tạo: " + ds)
            nhat.append("liệt kê khi đang có lịch: " + ds.strip().replace("\n", " // ")[:300])
            st_p = cau.d / "du-lieu" / "trang-thai.json"
            han = time.time() + 60
            kich = False
            while time.time() < han and not st_p.exists():
                time.sleep(2)
            if not st_p.exists():  # lịch chưa tự chạy kịp: kích tay
                kich = True
                if mac:
                    subprocess.run(["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/{label}"], capture_output=True, timeout=60)
                else:
                    subprocess.run(["schtasks", "/Run", "/TN", label], capture_output=True, timeout=60)
                han = time.time() + 180
                while time.time() < han and not st_p.exists():
                    time.sleep(3)
            can(st_p.exists(), "đã tạo lịch nhưng sau thời gian chờ chưa có trạng thái. Nhật ký: "
                + ((cau.d / "du-lieu" / "lich.log").read_text(encoding="utf-8", errors="replace")[-400:] if (cau.d / "du-lieu" / "lich.log").exists() else "không có lich.log"))
            nhat.append("lịch " + ("phải kích tay" if kich else "tự chạy ngay khi tạo"))
            time.sleep(2)
            lg = (cau.d / "du-lieu" / "lich.log").read_text(encoding="utf-8", errors="replace")
            can("HẾT KHỐI" in lg and "chạy theo lịch" in lg, "lich.log không ghi lần chạy do lịch: " + lg[-300:])
            can(len(T.tin) == 1 and "Thực phẩm Bình An CÓ THỂ ĐANG SẬP" in T.tin[0]["text"], f"lần chạy do lịch phải gửi đúng 1 tin sập tới máy chủ Telegram giả (khoá lấy từ tệp bí mật), có {len(T.tin)}")
            can(T.tin[0]["token"] == bi.token, "lần chạy do lịch không dùng token trong tệp bí mật")
            h = (cau.d / "du-lieu" / "trang-trang-thai.html").read_text(encoding="utf-8")
            kiem_html_sach(h)
            can("1 trên 2 site đang hỏng" in h, "trang trạng thái do lịch ghi không đúng")
            quet_ro(cau, bi, ngoai=("bi-mat-thu.env",))
            nhat.append(f"lần chạy do lịch: 1 tin tới máy chủ giả, trang trạng thái và lich.log đúng, không lộ khoá")
        finally:
            rc, out = cau.chay("go-lich", "--ten", ten, "--xac-nhan", cfg=False, env=env)
            nhat.append("gỡ: " + out.strip().replace("\n", " // ")[:300])
            sau = danh_sach_lich(sc)
            nhat.append("LIỆT KÊ SAU KHI GỠ: " + sau.strip().replace("\n", " // "))
            con = ten in sau
            if mac:
                con = con or (Path.home() / "Library" / "LaunchAgents" / f"{label}.plist").exists() or \
                    subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{label}"], capture_output=True).returncode == 0
            else:
                con = con or subprocess.run(["schtasks", "/Query", "/TN", label], capture_output=True).returncode == 0
            kl = cau.d / "du-lieu" / "khoa.lock"
            han = time.time() + 30
            while kl.exists() and time.time() < han:
                time.sleep(1)
            CHI_TIET.append(("P13", nhat))
            if con:
                raise Hong("KHÔNG gỡ sạch được lịch thử " + label + ", cần gỡ tay")
    return "tạo lịch thật, chạy theo lịch với khoá từ tệp bí mật, tin tới máy chủ giả, gỡ sạch không còn lịch"


# ------------------------------------------------------------------ L1, L2: canh_web.py (một nhóm URL)
def t_l1(thu, sc):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuTele() as T:
        st = Path(thu) / "co-ban1.json"
        env = moi_truong(bi.env(T))
        lenh = ["canh_web.py", "--url", A.url, "--chu", "Cửa hàng Sao Mai", "--ten", "WEB CƠ BẢN", "--trang-thai", st, "--cho-lan-2", "1"]
        rc, out = chay_lenh(sc, lenh, env=env)
        can(rc == 0 and not T.tin, "canh_web.py: web sống mà báo hoặc mã thoát khác 0: " + out[-300:])
        A.che_do = "500"
        rc, out = chay_lenh(sc, lenh, env=env)
        can(rc == 1 and len(T.tin) == 1 and "WEB CƠ BẢN CÓ THỂ ĐANG SẬP" in T.tin[0]["text"], "canh_web.py: web sập phải báo đúng 1 tin: " + out[-300:])
        rc, out = chay_lenh(sc, lenh, env=env)
        can(len(T.tin) == 1, "canh_web.py: báo trùng khi chưa tới 60 phút")
        A.che_do = "ok"
        rc, out = chay_lenh(sc, lenh, env=env)
        can(rc == 0 and len(T.tin) == 2 and "sống lại" in T.tin[1]["text"], "canh_web.py: sống lại phải báo đúng một tin")
    return "canh_web.py: sống, sập (1 tin), không báo trùng, sống lại (1 tin)"


def t_l2(thu, sc):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuTele() as T:
        st = Path(thu) / "co-ban2.json"
        lenh = ["canh_web.py", "--url", A.url, "--thu-loi", "--ten", "WEB CƠ BẢN", "--trang-thai", st, "--cho-lan-2", "1"]
        rc, out = chay_lenh(sc, lenh, env=moi_truong(bi.env(T)))
        can(len(T.tin) == 1 and T.tin[0]["text"].startswith("[THU]") and not st.exists(), "canh_web.py --thu-loi phải gửi tin có [THU] và không ghi trạng thái thật: " + out[-300:])
        rc, out = chay_lenh(sc, ["canh_web.py", "--url", A.url, "--trang-thai", st, "--khong-gui"], env=moi_truong())
        can(rc == 0 and "OK" in out, "canh_web.py --khong-gui phải chạy được không cần token: " + out[-200:])
    return "canh_web.py --thu-loi gửi tin [THU] không ghi trạng thái; --khong-gui chạy không cần token"


# ------------------------------------------------------------------ H1 sạch
def t_h1(thu, sc):
    bi = Bi()
    with MayChuWeb("Cửa hàng Sao Mai") as A, MayChuWeb("Thực phẩm Bình An") as Bm, MayChuWeb("Nội thất Hoa Mai") as Cm:
        cau = Cau(thu, sc, "h1")
        cau.ghi(cau_hinh_thu(A, Bm, Cm))
        env = moi_truong(giu_bytecode=False)
        env.pop("PYTHONDONTWRITEBYTECODE", None)
        for lenh in (["canh_nhieu.py", "xem", cau.cfg], ["canh_nhieu.py", "chay", cau.cfg], ["canh_nhieu.py", "dat-lich", cau.cfg], ["canh_nhieu.py", "ds-lich"]):
            rc, out = chay_lenh(sc, lenh, env=env, bo_b=True)
            can("Traceback" not in out, "lệnh lỗi: " + out[-300:])
    # bỏ qua thư mục tmp ở gốc: nơi người thử có thể đặt TEMP cho bộ kiểm; thư mục skill thật không có nó
    tat_ca = [p for p in GOC.rglob("*") if p.relative_to(GOC).parts[0] != "tmp"]
    thua = [str(p.relative_to(GOC)) for p in tat_ca if p.name == "__pycache__"]
    can(not thua, "chạy lệnh KHÔNG kèm -B (và không đặt PYTHONDONTWRITEBYTECODE) mà sinh __pycache__: " + ", ".join(thua[:4]))
    thua2 = [p.name for p in tat_ca if p.suffix in (".pyc", ".tmp", ".lock") or p.name == ".DS_Store"]
    can(not thua2, "còn tệp rác trong thư mục skill: " + ", ".join(thua2[:4]))
    return "chạy xem, chay, dat-lich, ds-lich KHÔNG kèm -B: không sinh __pycache__ trong thư mục skill"


# ------------------------------------------------------------------ P0 máy kiểm tự bắt được bản lỗi
def sao_chep_loi(thu, ten, sua):
    """Chép scripts/ sang thư mục tạm rồi chèn một lỗi vào. sua = [(tệp, đoạn cũ, đoạn mới)]. Mỗi chỗ sửa phải thật sự khớp."""
    dich = Path(thu) / f"loi-{ten}"
    shutil.copytree(SC, dich, ignore=shutil.ignore_patterns("__pycache__"))
    for tep, cu, moi in sua:
        p = dich / tep
        s = p.read_text(encoding="utf-8")
        can(s.count(cu) == 1, f"không chèn được lỗi '{ten}': đoạn cần sửa trong {tep} xuất hiện {s.count(cu)} lần")
        p.write_text(s.replace(cu, moi), encoding="utf-8")
    return dich


def phai_bat_loi(ten, ham, *a):
    try:
        ham(*a)
    except Hong as e:
        return str(e)[:110]
    raise Hong(f"bản lỗi '{ten}' lọt qua phép kiểm (phép kiểm không bắt được)")


def t_p0(thu, sc):
    nhat = []
    muc = [
        ("bỏ kiểm lại lần hai (báo ngay lần hỏng đầu)", [("canh_nhieu.py", "if hong:  # luật kiểm lại lần hai", "if False:  # luật kiểm lại lần hai")], kb_nhap_nhay),
        ("trang trạng thái tải một tệp CSS bên ngoài", [("canh_html.py", '"<meta http-equiv=\\"refresh\\" content=\\"300\\">\\n"',
                                                          '"<meta http-equiv=\\"refresh\\" content=\\"300\\"><link rel=\\"stylesheet\\" href=\\"https://cdn.example.com/x.css\\">\\n"')], kb_trang_trang_thai),
        ("số ngày hạn SSL lệch 10 ngày", [("canh_chung.py", "return int((han_dt - bay_gio).total_seconds() // 86400)", "return int((han_dt - bay_gio).total_seconds() // 86400) + 10")],
         lambda t, s: kb_ssl(t, s, day_du=False)),
        ("mật khẩu SMTP lọt vào nội dung thư", [("canh_bao.py", 'msg.set_content(noi_dung, charset="utf-8")', 'msg.set_content(noi_dung + " " + mk, charset="utf-8")')],
         lambda t, s: kb_email(t, s, chi_ban_dau=True)),
        ("tin Telegram không bị cắt khi dài", [("canh_bao.py", "    if len(noi_dung) <= gioi_han:\n        return noi_dung", "    return noi_dung")], kb_telegram_dai),
        ("không có khoá tệp khi chạy song song", [("canh_nhieu.py", "khoa.__enter__()", "pass")], kb_song_song_lenh),
        ("đoán ngày hết hạn khi RDAP không trả", [("canh_chung.py", 'raise LoiTra("máy chủ RDAP không trả ngày hết hạn của tên miền này")',
                                                    "return datetime.datetime.now(UTC) + datetime.timedelta(days=365)")], kb_ten_mien),
        ("tra RDAP không thử lại khi ngắt kết nối", [("canh_chung.py", "def _lay_json(url, han, thu_lai=2):", "def _lay_json(url, han, thu_lai=0):")], kb_rdap_thu_lai),
        ("tin báo bù ghi giờ gửi thay vì giờ phát hiện", [("canh_nhieu.py", "({gio_ngan(tu_phat_hien)})", "({gio_ngan(now)})")], kb_chua_co_kenh),
        ("chưa có kênh báo mà vẫn coi là đã báo", [("canh_nhieu.py", "                chua_kenh += 1\n                continue", "                chua_kenh += 1\n                e[\"ap\"]()\n                continue")], kb_chua_co_kenh),
        ("site hỏng bị kiểm nối đuôi (không song song)", [("canh_nhieu.py", "        t.start()\n        ths.append((site, t))", "        t.start()\n        t.join()\n        ths.append((site, t))")],
         lambda t, s: kb_song_song_ban(t, s)),
    ]
    for i, (ten, sua, ham) in enumerate(muc):
        d = sao_chep_loi(thu, f"{i}", sua)
        ly = phai_bat_loi(ten, ham, Path(thu) / f"m{i}", d)
        nhat.append(f"bắt được: {ten} -> phép kiểm báo: {ly}")
    CHI_TIET.append(("P0", nhat))
    return f"{len(muc)} bản lỗi cố ý đều bị phép kiểm tương ứng bắt"


def kb_song_song_ban(thu, sc):
    cau, T, rc, out, dt, _ = kb_song_song(thu, sc, ten="p2m")
    can(dt < 11, f"các site bị kiểm nối đuôi: {dt:.1f} giây")


# ------------------------------------------------------------------ chạy tất cả
CAC = [
    ("P1", "Nhiều site, mỗi site một trạng thái: hỏng hai lần liền mới báo, nhắc lại, sống lại một tin", t_p1, False),
    ("P2", "Một site hỏng hoặc treo không làm chậm, không che site khác", t_p2, False),
    ("P3", "Trang trạng thái HTML tĩnh: sống/hỏng, lịch sử, tỉ lệ sống, xem được trên điện thoại, không tải gì ngoài, không lộ khoá", t_p3, False),
    ("P4", "Hạn chứng chỉ SSL đọc từ máy chủ giả: gần hạn, xa hạn, đã hết hạn, gia hạn", t_p4, False),
    ("P5", "Hạn tên miền qua RDAP (máy chủ giả): báo đúng mức; không tra được thì nói rõ, không đoán", t_p5, False),
    ("P6", "Địa chỉ công cộng thật example.com: trang, hạn SSL, hạn tên miền", t_p6, False),
    ("P7", "Báo qua email (SMTP giả): tiêu đề, nội dung, STARTTLS và SSL, mật khẩu không lọt, gửi lỗi thì thử lại", t_p7, False),
    ("P8", "Báo qua Telegram (máy chủ giả): nội dung, tin dài bị cắt, token không lọt, gửi lỗi thì thử lại", t_p8, False),
    ("P9", "Nhiều lệnh chạy cùng lúc: khoá tệp, không báo trùng, không mất lần ghi", t_p9, False),
    ("P10", "Khoá giả không lọt ra; tệp bí mật; lịch lấy khoá từ tệp bí mật", t_p10, False),
    ("P11", "Cấu hình sai: dừng, nêu đúng khoá, không kiểm gì; lệnh mau; BOM", t_p11, False),
    ("P12", "Đặt lịch: xem trước không tạo gì, nêu Python, cảnh báo thư mục tạm và biến môi trường", t_p12, False),
    ("P13", "Đặt lịch thật: tạo, chạy theo lịch, tin tới máy chủ giả, gỡ sạch", None, True),
    ("L1", "canh_web.py báo sập, không báo trùng, báo sống lại", t_l1, False),
    ("L2", "canh_web.py: --thu-loi và --khong-gui", t_l2, False),
    ("P16", "Tra RDAP gặp lỗi tạm (ngắt kết nối, 429, 5xx) thì thử lại tối đa 2 lần; lỗi dứt khoát thì không", t_p16, False),
    ("P15", "Mỗi site luôn có dòng SSL và tên miền, không áp dụng thì nói lý do (khối in và trang HTML)", t_p15, False),
    ("P14", "Chưa có kênh báo: sự cố chưa bị coi là đã báo; thêm kênh thì gửi ngay một tin mỗi site hỏng", t_p14, False),
    ("P0", "Máy kiểm bắt được bản lỗi cố ý (11 lỗi chèn vào bản chép)", t_p0, False),
    ("H1", "Sạch: chạy lệnh KHÔNG kèm -B không để lại __pycache__ trong thư mục skill", t_h1, False),
]


def main():
    ap = argparse.ArgumentParser(description="Bộ kiểm canh-website-song")
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--lich-that", action="store_true", help="thử đặt lịch thật (tạo, chạy, gỡ) trên máy này")
    ap.add_argument("--thu-muc-thu", help="thư mục cha để đặt cấu hình của lịch thử (mặc định: thư mục nhà)")
    ap.add_argument("--chi-tiet", action="store_true", help="in thêm chi tiết")
    ap.add_argument("--chi", help="chỉ chạy các mã này, cách nhau bằng dấu phẩy (ví dụ P1,P4)")
    a = ap.parse_args()
    chon = set(x.strip().upper() for x in a.chi.split(",")) if a.chi else None
    thu = Path(tempfile.mkdtemp(prefix="canhweb_kiem_"))
    kq = []
    for ma, ten, ham, can_co in CAC:
        if chon and ma not in chon:
            continue
        t0 = time.time()
        try:
            if ma == "P13":
                if not a.lich_that:
                    raise BoQua("thiếu cờ --lich-that (bộ kiểm không tự tạo lịch thật trên máy bạn)")
                ly = t_p13(thu, SC, a.thu_muc_thu)
            else:
                ly = ham(thu, SC)
            ket = "ĐẠT"
        except BoQua as e:
            ket, ly = "BỎ QUA", str(e)
        except Hong as e:
            ket, ly = "CHƯA ĐẠT", str(e)[:500]
        except Exception as e:  # noqa: BLE001
            ket, ly = "CHƯA ĐẠT", f"{type(e).__name__}: {e}"[:500]
        nhan = {"ĐẠT": "ĐẠT       ", "CHƯA ĐẠT": "CHƯA ĐẠT  ", "BỎ QUA": "BỎ QUA    "}[ket]
        print(f"{nhan}{ma} {ten}" + (f": {ly}" if ly else ""), flush=True)
        kq.append({"ma": ma, "ten": ten, "ket_qua": ket, "ly_do": ly, "he_dieu_hanh": HE, "giay": round(time.time() - t0, 1)})
    d = sum(1 for k in kq if k["ket_qua"] == "ĐẠT")
    h = sum(1 for k in kq if k["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for k in kq if k["ket_qua"] == "BỎ QUA")
    print(f"KẾT QUẢ: {d} ĐẠT, {h} CHƯA ĐẠT, {b} BỎ QUA")
    if a.chi_tiet:
        for ma, ds in CHI_TIET:
            for x in ds:
                print(f"  [{ma}] {x}")
    if a.json:
        for k in kq:
            for ma, ds in CHI_TIET:
                if k["ma"] == ma:
                    k["chi_tiet"] = ds
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False, indent=1)
    if a.giu:
        print("Giữ thư mục tạm:", thu)
    else:
        shutil.rmtree(thu, ignore_errors=True)
    return 1 if h else 0


if __name__ == "__main__":
    sys.exit(main())
