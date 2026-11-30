# -*- coding: utf-8 -*-
"""Phần dùng chung của canh-website-song: kiểm một trang, đọc hạn chứng chỉ SSL, tra hạn tên miền bằng RDAP.

Chỉ dùng thư viện chuẩn. Không in token, không ghi tệp.
"""
import sys
sys.dont_write_bytecode = True

import datetime
import json
import os
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Linux; Android 13) Chrome/130 Mobile Safari/537.36 canh-website-song"
RDAP_BOOTSTRAP_MAC_DINH = "https://data.iana.org/rdap/dns.json"
UTC = datetime.timezone.utc


# ------------------------------------------------------------------ địa chỉ để hiện ra
def url_hien(url):
    """Bỏ tên người dùng, mật khẩu và phần sau dấu ? khỏi địa chỉ trước khi in, ghi vào tin hoặc trang trạng thái."""
    try:
        p = urllib.parse.urlsplit(url)
        host = p.hostname or ""
        if ":" in host:
            host = "[" + host + "]"
        if p.port:
            host += f":{p.port}"
        return urllib.parse.urlunsplit((p.scheme, host, p.path or "/", "", ""))
    except ValueError:
        return "(địa chỉ không đọc được)"


# ------------------------------------------------------------------ kiểm một trang
def chuan_hoa_url(url):
    """Địa chỉ có chữ có dấu (đường dẫn tiếng Việt, tên miền có dấu) thì đổi sang dạng urllib gửi được: tên miền thành punycode, đường dẫn mã hoá %."""
    p = urllib.parse.urlsplit(url)
    host = p.hostname or ""
    netloc = p.netloc
    if host and not host.isascii():
        try:
            netloc = netloc.replace(host, host.encode("idna").decode("ascii"))
        except UnicodeError:
            pass
    path = urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=~-._")
    query = urllib.parse.quote(p.query, safe="=&%+:/?@!$'()*,;~-._")
    return urllib.parse.urlunsplit((p.scheme, netloc, path, query, ""))


def ngu_canh_tls(ca=None):
    ctx = ssl.create_default_context()
    if ca:
        ctx.load_verify_locations(cafile=str(ca))
    return ctx


def kiem_trang(url, chu, han, ca=None):
    """Kiểm một trang như khách thật. Trả dict: url (đã rút gọn), ok, ma, giay, ly."""
    t = time.time()
    hien = url_hien(url)
    try:
        url_gui = chuan_hoa_url(url)
        sep = "&" if urllib.parse.urlsplit(url_gui).query else "?"
        rq = urllib.request.Request(f"{url_gui}{sep}canh={int(t)}", headers={"User-Agent": UA})
        try:
            r = urllib.request.urlopen(rq, timeout=han, context=ngu_canh_tls(ca))
        except urllib.error.URLError as e1:
            # Windows mới cài hay thiếu chứng chỉ gốc ở lần đầu: thử lại bằng bộ của certifi (nếu có)
            if not isinstance(getattr(e1, "reason", None), ssl.SSLCertVerificationError):
                raise
            try:
                import certifi
            except ImportError:
                raise e1
            ctx = ssl.create_default_context(cafile=certifi.where())
            if ca:
                ctx.load_verify_locations(cafile=str(ca))
            r = urllib.request.urlopen(rq, timeout=han, context=ctx)
        with r:
            body = r.read(400000).decode("utf-8", "ignore")
            co_chu = (not chu) or chu.lower() in body.lower()
            ok = r.status == 200 and co_chu
            return {"url": hien, "ok": ok, "ma": r.status, "giay": round(time.time() - t, 2),
                    "ly": "" if ok else ("thiếu chữ cần có" if r.status == 200 else f"mã {r.status}")}
    except Exception as e:  # noqa: BLE001
        ma = getattr(e, "code", None)
        if ma is None and isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
            ma = "LoiChungChiSSL"
        if ma is None and isinstance(e, ssl.SSLCertVerificationError):
            ma = "LoiChungChiSSL"
        if ma is None and isinstance(getattr(e, "reason", None), (socket.timeout, TimeoutError)):
            ma = "HetGio"
        if ma is None and isinstance(e, (socket.timeout, TimeoutError)):
            ma = "HetGio"
        return {"url": hien, "ok": False, "ma": ma or type(e).__name__, "giay": round(time.time() - t, 2), "ly": ""}


def mo_ta_trang(x):
    return f"{x['url']} {x['ma']} {x['giay']:.1f}s" + (f" {x['ly']}" if x.get("ly") and x["ly"].startswith("thiếu") else "")


# ------------------------------------------------------------------ hạn chứng chỉ SSL
def _tlv(b, i):
    """Một phần tử DER tại vị trí i. Trả (thẻ, đầu nội dung, cuối nội dung)."""
    if i + 2 > len(b):
        raise ValueError("DER cụt")
    tag = b[i]
    n = b[i + 1]
    i += 2
    if n & 0x80:
        k = n & 0x7F
        if k == 0 or k > 4 or i + k > len(b):
            raise ValueError("độ dài DER lạ")
        n = int.from_bytes(b[i:i + k], "big")
        i += k
    if i + n > len(b):
        raise ValueError("DER cụt")
    return tag, i, i + n


def _doc_gio(tag, raw):
    s = raw.decode("ascii")
    if tag == 0x17:  # UTCTime YYMMDDHHMMSSZ
        yy = int(s[0:2])
        nam = 1900 + yy if yy >= 50 else 2000 + yy
        r = s[2:]
    elif tag == 0x18:  # GeneralizedTime YYYYMMDDHHMMSSZ
        nam = int(s[0:4])
        r = s[4:]
    else:
        raise ValueError("kiểu thời gian lạ")
    return datetime.datetime(nam, int(r[0:2]), int(r[2:4]), int(r[4:6]), int(r[6:8]), int(r[8:10]), tzinfo=UTC)


def han_tu_der(der):
    """Đọc ngày bắt đầu và ngày hết hạn từ chứng chỉ X.509 dạng DER. Không cần chứng chỉ được tin cậy."""
    _, s, _ = _tlv(der, 0)          # Certificate
    _, s, e = _tlv(der, s)          # TBSCertificate
    i = s
    tag, a, b = _tlv(der, i)
    if tag == 0xA0:                  # version (có hay không đều được)
        i = b
        tag, a, b = _tlv(der, i)
    i = b                            # bỏ serialNumber
    for _ in range(2):               # bỏ signature, issuer
        _, a, b = _tlv(der, i)
        i = b
    tag, a, b = _tlv(der, i)         # validity
    if tag != 0x30:
        raise ValueError("không thấy khối validity")
    t1, a1, b1 = _tlv(der, a)
    t2, a2, b2 = _tlv(der, b1)
    return _doc_gio(t1, der[a1:b1]), _doc_gio(t2, der[a2:b2])


def doc_han_ssl(host, port, han):
    """Kết nối TLS tới host:port, đọc hạn chứng chỉ máy chủ gửi về (kể cả chứng chỉ tự ký hoặc đã hết hạn).
    Trả (ngày bắt đầu, ngày hết hạn) giờ UTC."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection((host, port), timeout=han) as s:
        with ctx.wrap_socket(s, server_hostname=host) as ss:
            der = ss.getpeercert(binary_form=True)
    if not der:
        raise ValueError("máy chủ không gửi chứng chỉ")
    return han_tu_der(der)


def so_ngay(han_dt, bay_gio=None):
    """Số ngày nguyên còn lại (làm tròn xuống). Âm là đã hết hạn."""
    bay_gio = bay_gio or datetime.datetime.now(UTC)
    return int((han_dt - bay_gio).total_seconds() // 86400)


def mo_ta_ssl(site, sl):
    """Một dòng về chứng chỉ SSL của site, luôn có (không áp dụng thì nói lý do). Trả (chữ, mức: ok/canh/hong/chua)."""
    if not site["ssl"]:
        return site["ssl_ly"], "chua"
    if sl and sl.get("han"):
        n = sl["con_ngay"]
        t = f"còn {n} ngày (hạn {sl['han'][:10]})" if n >= 0 else f"ĐÃ HẾT HẠN {-n} ngày trước (hạn {sl['han'][:10]})"
        if sl.get("loi"):
            t += f"; lần đọc gần nhất lỗi: {sl['loi']}"
        return t, "hong" if n < 7 else ("canh" if n < 30 else "ok")
    return "không đọc được" + (f" ({sl['loi']})" if sl and sl.get("loi") else " (chưa đọc lần nào)"), "canh"


def mo_ta_ten_mien(site, tm):
    """Một dòng về hạn tên miền của site, luôn có. Trả (chữ, mức)."""
    if not site["ten_mien"]:
        return site["tm_ly"], "chua"
    if tm and tm.get("han"):
        n = tm["con_ngay"]
        t = f"{site['ten_mien']} còn {n} ngày (hạn {tm['han'][:10]})" if n >= 0 else f"{site['ten_mien']} ĐÃ HẾT HẠN {-n} ngày trước (hạn {tm['han'][:10]})"
        if tm.get("loi"):
            t += f"; lần tra gần nhất lỗi: {tm['loi']}"
        return t, "hong" if n < 7 else ("canh" if n < 30 else "ok")
    return f"{site['ten_mien']}: không tra được" + (f" ({tm['loi']})" if tm and tm.get("loi") else " (chưa tra lần nào)"), "canh"


# ------------------------------------------------------------------ hạn tên miền (RDAP)
class LoiTra(Exception):
    """Không tra được hạn tên miền. Nội dung là lý do nói với người dùng. tam=True: lỗi tạm (ngắt kết nối, hết giờ, 429, 5xx), nên tra lại sớm."""

    def __init__(self, msg, tam=False):
        super().__init__(msg)
        self.tam = tam


def _lay_json(url, han, thu_lai=2):
    """Lấy JSON. Lỗi tạm (ngắt kết nối, hết giờ, 429, 5xx) thì thử lại tối đa thu_lai lần, nghỉ vài giây (theo Retry-After nếu có).
    Lỗi dứt khoát (404, dữ liệu lạ) thì không thử lại."""
    rq = urllib.request.Request(url, headers={"User-Agent": "canh-website-song/1", "Accept": "application/rdap+json, application/json"})
    nghi = float(os.environ.get("CANH_RDAP_NGHI_GIAY", "3"))
    loi = None
    for lan in range(thu_lai + 1):
        cho = nghi
        try:
            with urllib.request.urlopen(rq, timeout=han, context=ngu_canh_tls()) as r:
                return json.loads(r.read(2000000).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if not (e.code == 429 or 500 <= e.code < 600):
                raise LoiTra(f"máy chủ RDAP trả mã {e.code}")
            loi = LoiTra(f"máy chủ RDAP trả mã {e.code}", tam=True)
            try:
                cho = max(nghi, float(e.headers.get("Retry-After", "")))
            except (TypeError, ValueError):
                pass
        except ValueError:
            raise LoiTra("máy chủ RDAP trả dữ liệu không đọc được")
        except Exception as e:  # noqa: BLE001
            loi = LoiTra(f"không kết nối được máy chủ RDAP ({type(e).__name__})", tam=True)
        if lan < thu_lai:
            time.sleep(min(cho, 30.0))
    raise LoiTra(f"{loi}, đã thử {thu_lai + 1} lần", tam=True)


def bootstrap_rdap(han):
    """Danh sách đuôi tên miền và máy chủ RDAP tương ứng (của IANA). Trả dict {đuôi: [địa chỉ]}."""
    url = os.environ.get("CANH_RDAP_BOOTSTRAP", "").strip() or RDAP_BOOTSTRAP_MAC_DINH
    j = _lay_json(url, han)
    kq = {}
    try:
        for ten, dich in j["services"]:
            for t in ten:
                kq[str(t).lower()] = [str(d) for d in dich]
    except (KeyError, TypeError, ValueError):
        raise LoiTra("danh sách RDAP của IANA có dạng lạ")
    if not kq:
        raise LoiTra("danh sách RDAP của IANA rỗng")
    return kq


def tra_han_ten_mien(mien, bootstrap, han):
    """Tra ngày hết hạn của tên miền qua RDAP. Trả datetime UTC, hoặc ném LoiTra với lý do thật. Không đoán."""
    m = (mien or "").strip().strip(".").lower()
    try:
        m = m.encode("idna").decode("ascii")
    except UnicodeError:
        raise LoiTra("tên miền không hợp lệ")
    nhan = m.split(".")
    if len(nhan) < 2 or not all(nhan):
        raise LoiTra("tên miền không hợp lệ (cần dạng ten.duoi)")
    duoi = nhan[-1]
    ds = bootstrap.get(duoi)
    if not ds:
        raise LoiTra(f"đuôi .{duoi} không có trong danh sách RDAP của IANA (không tra được bằng cách này)")
    ds = sorted(ds, key=lambda u: 0 if u.startswith("https://") else 1)
    j = _lay_json(ds[0].rstrip("/") + "/domain/" + urllib.parse.quote(m), han)
    han_dt = None
    for ev in (j.get("events") or []) if isinstance(j, dict) else []:
        if str(ev.get("eventAction", "")).lower() == "expiration":
            try:
                d = datetime.datetime.fromisoformat(str(ev.get("eventDate", "")).replace("Z", "+00:00"))
            except ValueError:
                continue
            if d.tzinfo is None:
                d = d.replace(tzinfo=UTC)
            han_dt = d.astimezone(UTC)
            break
    if han_dt is None:
        raise LoiTra("máy chủ RDAP không trả ngày hết hạn của tên miền này")
    return han_dt
