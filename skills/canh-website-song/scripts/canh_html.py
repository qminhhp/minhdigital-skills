# -*- coding: utf-8 -*-
"""Dựng trang trạng thái: một tệp HTML tĩnh, không tải gì từ bên ngoài, xem được trên điện thoại.

Không có JavaScript, không có địa chỉ ngoài trong src, href hay url(). Chỉ ghi những gì có trong trạng thái đã lưu:
không bao giờ đọc biến môi trường nên không thể lộ token hay mật khẩu.
"""
import sys
sys.dont_write_bytecode = True

import datetime
import html
import time

import canh_chung as C

THANH_DAI = 60  # số lần kiểm gần nhất vẽ thành thanh


def _gio(ts):
    return time.strftime("%H:%M %d/%m/%Y", time.localtime(ts))


def _thoi_luong(giay):
    giay = int(max(0, giay))
    if giay < 90:
        return f"{giay} giây"
    p = giay // 60
    if p < 120:
        return f"{p} phút"
    h, p = divmod(p, 60)
    if h < 48:
        return f"{h} giờ {p} phút"
    return f"{h // 24} ngày {h % 24} giờ"


def ty_le(lich_su, tu_ts):
    """Tỉ lệ sống trong các lần kiểm từ tu_ts đến nay. Trả (phần trăm hoặc None, số lần)."""
    xs = [x for x in lich_su if x[0] >= tu_ts]
    if not xs:
        return None, 0
    return 100.0 * sum(1 for x in xs if x[1]) / len(xs), len(xs)


def chuoi_ty_le(lich_su, bay_gio, giay):
    pt, n = ty_le(lich_su, bay_gio - giay)
    if pt is None:
        return "chưa có dữ liệu"
    return f"{pt:.2f}% ({n} lần kiểm)".replace(".", ",")


def _the_site(site, s, bay_gio):
    e = html.escape
    ten = site["ten"]
    lich_su = s.get("lich_su", [])
    ht = s.get("hien_tai") or {}
    if not ht:
        trang_thai, lop = "Chưa kiểm", "chua"
    elif ht.get("ok"):
        trang_thai, lop = "Đang sống", "ok"
    else:
        trang_thai, lop = "Đang hỏng", "hong"
    mo = s["su_co"][-1] if s.get("su_co") and s["su_co"][-1].get("den") is None else None
    dong = [f'<section class="the {lop}" aria-label="{e(ten)}">',
            f'<h2>{e(ten)} <span class="nhan {lop}">{trang_thai}</span></h2>']
    if ht:
        dong.append(f'<p class="nho">Kiểm lần cuối {e(_gio(ht["t"]))} ({e(_thoi_luong(bay_gio - ht["t"]))} trước)'
                    + (f'; hỏng từ {e(_gio(mo["tu"]))}' if mo else "") + "</p>")
        dong.append('<ul class="trang">')
        for x in ht.get("trang", []):
            ly = x.get("ly") or ""
            dong.append(f'<li class="{"ok" if x["ok"] else "hong"}"><span class="u">{e(str(x["url"]))}</span> '
                        f'<span class="kq">{e(str(x["ma"]))} · {x["giay"]:.1f}s{(" · " + e(ly)) if ly else ""}</span></li>')
        dong.append("</ul>")
    dong.append('<dl class="so">')
    dong.append(f'<div><dt>24 giờ qua</dt><dd>{e(chuoi_ty_le(lich_su, bay_gio, 86400))}</dd></div>')
    dong.append(f'<div><dt>7 ngày qua</dt><dd>{e(chuoi_ty_le(lich_su, bay_gio, 7 * 86400))}</dd></div>')
    tong, tok = s.get("tong_lan", 0), s.get("tong_ok", 0)
    if tong:
        dong.append(f'<div><dt>Từ khi bắt đầu canh</dt><dd>{(100.0 * tok / tong):.2f}% ({tong} lần kiểm)</dd></div>'.replace(".", ",", 1))
    t_ssl, l_ssl = C.mo_ta_ssl(site, s.get("ssl"))
    dong.append(f'<div><dt>Chứng chỉ SSL</dt><dd class="{l_ssl}">{e(t_ssl)}</dd></div>')
    t_tm, l_tm = C.mo_ta_ten_mien(site, s.get("ten_mien"))
    dong.append(f'<div><dt>Tên miền</dt><dd class="{l_tm}">{e(t_tm)}</dd></div>')
    dong.append("</dl>")
    if lich_su:
        dong.append(f'<div class="thanh" role="img" aria-label="{THANH_DAI} lần kiểm gần nhất, mới nhất bên phải">')
        for ts, ok, _ in lich_su[-THANH_DAI:]:
            dong.append(f'<i class="b {"o" if ok else "x"}" title="{e(_gio(ts))}: {"sống" if ok else "hỏng"}"></i>')
        dong.append("</div>")
    sc = list(reversed(s.get("su_co", [])))[:5]
    if sc:
        dong.append('<h3>Sự cố gần đây</h3><ul class="suco">')
        for x in sc:
            if x.get("den"):
                kq = f"đến {_gio(x['den'])}, kéo dài {_thoi_luong(x['den'] - x['tu'])}"
            else:
                kq = f"chưa hết, đã {_thoi_luong(bay_gio - x['tu'])}"
            ly = "; ".join(x.get("ly", [])[:3])
            dong.append(f'<li><b>{e(_gio(x["tu"]))}</b> {e(kq)}' + (f'<br><span class="nho">{e(ly)}</span>' if ly else "") + "</li>")
        dong.append("</ul>")
    dong.append("</section>")
    return "\n".join(dong)


CSS = """
:root{--nen:#f6f7f9;--the:#fff;--chu:#1b1f24;--phu:#5b6470;--vien:#d9dde3;--ok:#1a7f37;--hong:#c62828;--canh:#9a6700;--oknen:#e6f4ea;--hongnen:#fdecea}
@media (prefers-color-scheme:dark){:root{--nen:#14171b;--the:#1d2228;--chu:#e8eaed;--phu:#9aa3ad;--vien:#343b44;--ok:#5ac07a;--hong:#ff7a70;--canh:#e3b341;--oknen:#173222;--hongnen:#3a1d1b}}
*{box-sizing:border-box}
body{margin:0;background:var(--nen);color:var(--chu);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:760px;margin:0 auto;padding:16px}
h1{font-size:1.4rem;margin:8px 0}
h2{font-size:1.15rem;margin:0 0 4px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;overflow-wrap:anywhere}
h3{font-size:1rem;margin:16px 0 4px}
.nho{color:var(--phu);font-size:.9rem;margin:2px 0}
.tong{padding:12px 16px;border-radius:10px;font-weight:600;margin:8px 0 16px}
.tong.ok{background:var(--oknen);color:var(--ok)}.tong.hong{background:var(--hongnen);color:var(--hong)}.tong.chua{background:var(--the);border:1px solid var(--vien)}
.the{background:var(--the);border:1px solid var(--vien);border-left:6px solid var(--vien);border-radius:10px;padding:12px 16px;margin:0 0 16px}
.the.ok{border-left-color:var(--ok)}.the.hong{border-left-color:var(--hong)}
.nhan{font-size:.85rem;padding:2px 10px;border-radius:99px;border:1px solid currentColor}
.nhan.ok{color:var(--ok)}.nhan.hong{color:var(--hong)}.nhan.chua{color:var(--phu)}
ul{padding-left:0;list-style:none;margin:8px 0}
.trang li{display:flex;flex-wrap:wrap;gap:2px 12px;justify-content:space-between;padding:4px 0;border-top:1px solid var(--vien)}
.trang .u{overflow-wrap:anywhere}.trang .kq{color:var(--phu);font-size:.9rem}.trang li.hong .kq{color:var(--hong);font-weight:600}
.so{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px 16px;margin:8px 0}
.so div{min-width:0}.so dt{color:var(--phu);font-size:.85rem}.so dd{margin:0;font-weight:600;overflow-wrap:anywhere}
dd.ok{color:var(--ok)}dd.hong{color:var(--hong)}dd.canh{color:var(--canh)}dd.chua{color:var(--phu);font-weight:400}
.thanh{display:flex;gap:2px;align-items:flex-end;height:28px;margin:8px 0;overflow:hidden}
.b{display:block;flex:1 1 0;min-width:3px;max-width:10px;border-radius:2px}
.b.o{height:60%;background:var(--ok)}.b.x{height:100%;background:var(--hong)}
.suco li{padding:6px 0;border-top:1px solid var(--vien)}
footer{color:var(--phu);font-size:.85rem;margin:8px 0 24px}
"""


def dung_trang(cfg, st, bay_gio=None):
    """Trả nội dung HTML (chuỗi). cfg là cấu hình đã đọc, st là trạng thái đã lưu."""
    e = html.escape
    bay_gio = bay_gio or time.time()
    ten = cfg.get("ten") or "Website"
    the, hong = [], []
    for site in cfg["sites"]:
        s = st["sites"].get(site["ten"], {})
        the.append(_the_site(site, s, bay_gio))
        if s.get("hien_tai") and not s["hien_tai"].get("ok"):
            hong.append(site["ten"])
    co_du_lieu = any(st["sites"].get(x["ten"], {}).get("hien_tai") for x in cfg["sites"])
    if not co_du_lieu:
        tong, lop = "Chưa có lần kiểm nào", "chua"
    elif hong:
        tong, lop = f"{len(hong)} trên {len(cfg['sites'])} site đang hỏng: " + ", ".join(hong), "hong"
    else:
        tong, lop = f"Cả {len(cfg['sites'])} site đang sống", "ok"
    iso = datetime.datetime.fromtimestamp(bay_gio, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return (
        "<!doctype html>\n<html lang=\"vi\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<meta http-equiv=\"refresh\" content=\"300\">\n"
        f"<title>Tình trạng {e(ten)}</title>\n<style>{CSS}</style>\n</head>\n<body>\n<main>\n"
        f"<h1>Tình trạng {e(ten)}</h1>\n"
        f"<p class=\"nho\">Cập nhật lúc <time datetime=\"{iso}\">{e(_gio(bay_gio))}</time> theo giờ máy canh. "
        "Trang này tự làm mới mỗi lần máy canh chạy.</p>\n"
        f"<div class=\"tong {lop}\">{e(tong)}</div>\n"
        + "\n".join(the)
        + "\n<footer>Tạo bởi canh-website-song. Chỉ kiểm từ một vị trí mạng. Tỉ lệ sống tính trên các lần kiểm máy đã chạy, "
          "không tính lúc máy canh tắt.</footer>\n</main>\n</body>\n</html>\n")
