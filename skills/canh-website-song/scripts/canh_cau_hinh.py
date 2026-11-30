# -*- coding: utf-8 -*-
"""Đọc và soát tệp cấu hình của canh-website-song, nạp tệp bí mật, in lệnh bước tiếp.

Cấu hình sai thì dừng và nói rõ từng chỗ sai, nguyên văn tên khoá người dùng ghi. Không bỏ qua lặng lẽ.
"""
import sys
sys.dont_write_bytecode = True

import ipaddress
import json
import os
import re
import stat
import unicodedata
import urllib.parse
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
KHOA_GOC = {"ten", "han_giay", "cho_lan_2_giay", "nhac_lai_phut", "han_tong_giay", "ssl_moi_phut", "ten_mien_moi_gio",
            "du_lieu", "trang_html", "tep_bi_mat", "telegram", "email", "lich_su_toi_da", "sites"}
KHOA_SITE = {"ten", "chu", "trang", "ca", "ssl", "ten_mien", "ssl_canh_bao_ngay", "ten_mien_canh_bao_ngay"}
KHOA_EMAIL = {"may_chu", "cong", "bao_mat", "tai_khoan", "mat_khau_env", "tu", "den", "ca"}
NGUONG_SSL = [30, 14, 7, 3, 1]
NGUONG_TEN_MIEN = [60, 30, 14, 7, 1]
RE_BIEN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class LoiCauHinh(Exception):
    pass


def q(x):
    return '"' + str(x) + '"'


def lenh(*phan, nho="canh_nhieu.py"):
    """Lệnh chạy được nguyên văn, đường dẫn đầy đủ có nháy kép."""
    return f'{q(sys.executable)} -B {q(SCRIPT_DIR / nho)} ' + " ".join(str(p) for p in phan)


def slug(s):
    s = unicodedata.normalize("NFD", str(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "canh-web"


def _so(v, ten, loi, thap, cao, nguyen=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        loi.append(f'"{ten}" phải là một số, đang là {json.dumps(v, ensure_ascii=False)}')
        return None
    if nguyen and int(v) != v:
        loi.append(f'"{ten}" phải là số nguyên, đang là {v}')
        return None
    if not (thap <= v <= cao):
        loi.append(f'"{ten}" phải nằm trong khoảng {thap} đến {cao}, đang là {v}')
        return None
    return int(v) if nguyen else v


def _ds_ngay(v, ten, loi):
    if not isinstance(v, list) or not v or not all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 3650 for x in v):
        loi.append(f'"{ten}" phải là danh sách số ngày, ví dụ [30, 14, 7, 3, 1]')
        return None
    return sorted(set(v), reverse=True)


def _duong(goc, s):
    p = Path(os.path.expanduser(str(s)))
    return p if p.is_absolute() else (goc / p)


def _la_ip(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def _kiem_url(u, vitri, loi):
    if not isinstance(u, str) or not u.startswith(("http://", "https://")):
        loi.append(f"{vitri}: địa chỉ phải bắt đầu bằng http:// hoặc https://, đang là {json.dumps(u, ensure_ascii=False)}")
        return None
    try:
        p = urllib.parse.urlsplit(u)
        host, port = p.hostname, p.port
    except ValueError:
        loi.append(f"{vitri}: địa chỉ không hợp lệ: {u}")
        return None
    if not host:
        loi.append(f"{vitri}: địa chỉ thiếu tên máy: {u}")
        return None
    return host, port or (443 if p.scheme == "https" else 80), p.scheme


def doc_cau_hinh(duong_dan, in_loi=print):
    """Đọc, soát và chuẩn hoá tệp cấu hình. Trả dict. Sai thì ném LoiCauHinh (danh sách lỗi trong .args[0])."""
    p = Path(os.path.expanduser(str(duong_dan)))
    if not p.is_file():
        raise LoiCauHinh([f"không thấy tệp cấu hình {duong_dan}"])
    try:
        raw = json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise LoiCauHinh([f"tệp {p.name} không phải JSON đúng: {e}"])
    p = p.resolve()
    goc = p.parent
    loi = []
    if not isinstance(raw, dict):
        raise LoiCauHinh(["tệp cấu hình phải là một đối tượng JSON { ... }"])
    la_ghi_chu = lambda k: str(k).startswith("_")  # noqa: E731
    for k in raw:
        if k not in KHOA_GOC and not la_ghi_chu(k):
            loi.append(f'khoá lạ "{k}" ở cấp ngoài cùng. Các khoá được phép: ' + ", ".join(sorted(KHOA_GOC)))
    cfg = {"_duong": p, "_goc": goc, "ten": str(raw.get("ten") or "Website của tôi")}
    for k, mac, thap, cao, nguyen in (("han_giay", 20, 1, 120, False), ("cho_lan_2_giay", 20, 0, 600, False),
                                       ("nhac_lai_phut", 60, 1, 10080, False), ("han_tong_giay", 180, 5, 3600, False),
                                       ("ssl_moi_phut", 60, 0, 10080, False), ("ten_mien_moi_gio", 24, 1, 720, False),
                                       ("lich_su_toi_da", 2100, 50, 20000, True)):
        cfg[k] = _so(raw[k], k, loi, thap, cao, nguyen) if k in raw else mac
    cfg["du_lieu"] = _duong(goc, raw.get("du_lieu") or "du-lieu-canh")
    cfg["trang_html"] = _duong(goc, raw["trang_html"]) if raw.get("trang_html") else cfg["du_lieu"] / "trang-trang-thai.html"
    cfg["tep_bi_mat"] = _duong(goc, raw["tep_bi_mat"]) if raw.get("tep_bi_mat") else None
    tele = raw.get("telegram", True)
    if not isinstance(tele, bool):
        loi.append('"telegram" chỉ nhận true hoặc false (false là tắt Telegram dù đã đặt biến môi trường)')
        tele = True
    cfg["telegram"] = tele

    em = raw.get("email")
    cfg["email"] = None
    if em is not None:
        if not isinstance(em, dict):
            loi.append('"email" phải là một khối { "may_chu": ..., "tu": ..., "den": [...] }')
        else:
            for k in em:
                if k not in KHOA_EMAIL and not la_ghi_chu(k):
                    loi.append(f'email: khoá lạ "{k}". Các khoá được phép: ' + ", ".join(sorted(KHOA_EMAIL)))
            e = {}
            for k in ("may_chu", "tu"):
                if not isinstance(em.get(k), str) or not em.get(k).strip():
                    loi.append(f'email: thiếu "{k}"')
                else:
                    e[k] = em[k].strip()
            den = em.get("den")
            den = [den] if isinstance(den, str) else den
            if not isinstance(den, list) or not den or not all(isinstance(x, str) and "@" in x for x in den):
                loi.append('email: "den" phải là một địa chỉ email hoặc danh sách địa chỉ')
            else:
                e["den"] = [x.strip() for x in den]
            if isinstance(e.get("tu"), str) and "@" not in e["tu"]:
                loi.append('email: "tu" phải là địa chỉ email')
            e["cong"] = _so(em["cong"], "email.cong", loi, 1, 65535, True) if "cong" in em else 587
            e["bao_mat"] = em.get("bao_mat", "starttls")
            if e["bao_mat"] not in ("starttls", "ssl", "khong"):
                loi.append('email: "bao_mat" phải là "starttls", "ssl" hoặc "khong"')
            e["tai_khoan"] = em.get("tai_khoan") or ""
            e["mat_khau_env"] = em.get("mat_khau_env") or "CANH_SMTP_MAT_KHAU"
            if not RE_BIEN.match(str(e["mat_khau_env"])):
                loi.append('email: "mat_khau_env" là TÊN biến môi trường (ví dụ CANH_SMTP_MAT_KHAU), không phải mật khẩu. Mật khẩu chỉ đặt trong biến môi trường hoặc tệp bí mật')
            if em.get("ca"):
                e["ca"] = _duong(goc, em["ca"])
                if not e["ca"].is_file():
                    loi.append(f'email: "ca" trỏ tới tệp không có: {e["ca"]}')
            cfg["email"] = e

    sites_raw = raw.get("sites")
    cfg["sites"] = []
    if not isinstance(sites_raw, list) or not sites_raw:
        loi.append('thiếu "sites": danh sách các site cần canh, mỗi site có "ten" và "trang"')
        sites_raw = []
    da_co = {}
    for i, sr in enumerate(sites_raw):
        vt = f"sites[{i}]"
        if not isinstance(sr, dict):
            loi.append(f"{vt} phải là một khối {{ \"ten\": ..., \"trang\": [...] }}")
            continue
        for k in sr:
            if k not in KHOA_SITE and not la_ghi_chu(k):
                loi.append(f'{vt}: khoá lạ "{k}". Các khoá được phép: ' + ", ".join(sorted(KHOA_SITE)))
        ten = sr.get("ten")
        if not isinstance(ten, str) or not ten.strip():
            loi.append(f'{vt}: thiếu "ten" (tên hiện trong tin báo)')
            ten = f"site-{i + 1}"
        ten = ten.strip()
        if ten.casefold() in da_co:
            loi.append(f'{vt}: tên site "{ten}" trùng với sites[{da_co[ten.casefold()]}]. Mỗi site cần một tên riêng')
        da_co[ten.casefold()] = i
        chu_mac_dinh = str(sr.get("chu") or "")
        trang, hosts, tat_ca_host = [], [], []
        tr = sr.get("trang")
        if not isinstance(tr, list) or not tr:
            loi.append(f'{vt} ("{ten}"): thiếu "trang": danh sách địa chỉ cần kiểm')
            tr = []
        for j, t in enumerate(tr):
            u, chu = (t, chu_mac_dinh) if isinstance(t, str) else ((t.get("url"), str(t.get("chu") or chu_mac_dinh)) if isinstance(t, dict) else (None, ""))
            if isinstance(t, dict):
                for k in t:
                    if k not in ("url", "chu") and not la_ghi_chu(k):
                        loi.append(f'{vt}.trang[{j}]: khoá lạ "{k}" (chỉ có "url" và "chu")')
            kq = _kiem_url(u, f'{vt} ("{ten}").trang[{j}]', loi)
            if kq:
                trang.append((u.strip(), chu))
                tat_ca_host.append(kq[0])
                if kq[2] == "https" and (kq[0], kq[1]) not in hosts:
                    hosts.append((kq[0], kq[1]))
        ca = None
        if sr.get("ca"):
            ca = _duong(goc, sr["ca"])
            if not ca.is_file():
                loi.append(f'{vt} ("{ten}"): "ca" trỏ tới tệp không có: {ca}')
        ssl_bat = sr.get("ssl", True)
        if not isinstance(ssl_bat, bool):
            loi.append(f'{vt} ("{ten}"): "ssl" chỉ nhận true hoặc false')
            ssl_bat = True
        mien = sr.get("ten_mien")
        if mien is not None and (not isinstance(mien, str) or not re.fullmatch(r"[^\s/:@]+\.[^\s/:@]+", mien.strip())):
            loi.append(f'{vt} ("{ten}"): "ten_mien" phải là tên miền như vi-du.example (không kèm http://, không kèm đường dẫn)')
            mien = None
        la_ip = bool(tat_ca_host) and all(_la_ip(h) for h in tat_ca_host)
        if not hosts:
            ssl_ly = "không có (mọi địa chỉ của site là http, không có chứng chỉ để đọc)"
        elif not ssl_bat:
            ssl_ly = 'không kiểm (cấu hình khai "ssl": false)'
        else:
            ssl_ly = ""
        if mien:
            tm_ly = ""
        elif la_ip:
            tm_ly = "không tra (địa chỉ là số IP, không có tên miền)"
        else:
            tm_ly = 'không tra (chưa khai "ten_mien" trong cấu hình)'
        site = {"ten": ten, "trang": trang, "ca": ca, "ssl": ssl_bat and bool(hosts), "hosts": hosts, "ssl_ly": ssl_ly, "tm_ly": tm_ly,
                "ten_mien": mien.strip() if isinstance(mien, str) else None,
                "ssl_ngay": _ds_ngay(sr["ssl_canh_bao_ngay"], f"{vt}.ssl_canh_bao_ngay", loi) if "ssl_canh_bao_ngay" in sr else NGUONG_SSL,
                "tm_ngay": _ds_ngay(sr["ten_mien_canh_bao_ngay"], f"{vt}.ten_mien_canh_bao_ngay", loi) if "ten_mien_canh_bao_ngay" in sr else NGUONG_TEN_MIEN}
        cfg["sites"].append(site)
    if loi:
        raise LoiCauHinh(loi)
    return cfg


def in_loi_cau_hinh(e):
    ds = e.args[0]
    print(f"LỖI CẤU HÌNH ({len(ds)}):")
    for x in ds:
        print("  - " + x)
    print("Máy chưa kiểm site nào. Sửa tệp cấu hình đúng như các dòng trên rồi chạy lại; đừng sửa dữ liệu của người dùng cho vừa máy: nếu chưa rõ ý người dùng thì hỏi lại.")


# ------------------------------------------------------------------ tệp bí mật
def doc_tep_bi_mat(p):
    """Đọc tệp KEY=VALUE. Trả dict. Không in giá trị."""
    kq = {}
    for dong in Path(p).read_text(encoding="utf-8-sig").splitlines():
        dong = dong.strip()
        if not dong or dong.startswith("#") or "=" not in dong:
            continue
        k, _, v = dong.partition("=")
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        if RE_BIEN.match(k) and v:
            kq[k] = v
    return kq


def nap_bi_mat(cfg):
    """Nạp các khoá trong tệp bí mật vào biến môi trường của tiến trình này (biến đã có thì giữ nguyên).
    Trả (tên các khoá đã nạp, danh sách cảnh báo)."""
    p = cfg.get("tep_bi_mat")
    if not p:
        return [], []
    if not p.is_file():
        return [], [f"không thấy tệp bí mật {p} (khoá tep_bi_mat trong cấu hình). Tạo bằng: "
                    + lenh("bi-mat", "--tep", q(p), "--cau-hinh", q(cfg["_duong"]))]
    canh_bao = []
    try:
        if os.name != "nt" and (p.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO)):
            canh_bao.append(f"tệp bí mật {p} cho người khác trên máy đọc được. Nên chạy: chmod 600 {q(p)}")
    except OSError:
        pass
    nap = []
    for k, v in doc_tep_bi_mat(p).items():
        if not os.environ.get(k):
            os.environ[k] = v
            nap.append(k)
    return nap, canh_bao


def thu_muc_tam():
    import tempfile
    ds = ["/tmp", "/private/tmp", "/var/folders", "/private/var/folders", tempfile.gettempdir()]
    ds += [os.environ[k] for k in ("TMPDIR", "TMP", "TEMP") if os.environ.get(k)]
    kq = []
    for d in ds:
        try:
            r = str(Path(d).resolve())
        except OSError:
            continue
        if r not in kq:
            kq.append(r)
    return kq


def trong_thu_muc_tam(p):
    rp = str(Path(p).resolve())
    return any(rp == t or rp.startswith(t.rstrip(os.sep) + os.sep) for t in thu_muc_tam())
