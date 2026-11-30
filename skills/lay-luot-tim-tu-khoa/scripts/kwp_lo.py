#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chạy từ vài nghìn từ khoá qua Google Ads API (CHỈ ĐỌC): chia lô, sổ tiến độ, đứt thì chạy tiếp, gộp biến thể trên toàn bộ.

Gọi bằng HTTPS thẳng tới Google Ads API (REST) bằng thư viện chuẩn: KHÔNG cần cài thư viện google-ads.
Chỉ gọi KeywordPlanIdeaService.GenerateKeywordHistoricalMetrics. Không tạo chiến dịch, không sửa gì, không tiêu tiền.

    python kwp_lo.py uoc-tinh tu-khoa.txt [--lo 1000]
    python kwp_lo.py chay tu-khoa.txt --ra-thu-muc luot-tim-5000 [--lo 1000] [--y-dinh y-dinh.json]
    python kwp_lo.py chay --ra-thu-muc luot-tim-5000            (chạy tiếp: máy làm lô chưa xong)
    python kwp_lo.py trang-thai --ra-thu-muc luot-tim-5000

Khoá và token CHỈ đọc từ biến môi trường hoặc tệp google-ads.yaml ngoài thư mục skill; không có tham số nhận khoá,
không in ra màn hình, không ghi vào sổ hay tệp kết quả.
Mã thoát: 0 xong; 1 lỗi cấu hình hoặc lỗi không thử lại được; 2 còn lô chưa xong (chạy lại đúng lệnh cũ); 3 đang có lệnh khác chạy ở thư mục này.
Chưa thử với Google Ads API thật (cần developer token và tài khoản có chi tiêu); bộ kiểm dùng máy chủ giả trên máy."""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import http.client
import json
import os
import random
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_rong_chung as PC  # noqa: E402

LO_MAC_DINH = 1000
LO_TOI_DA = 10000            # giới hạn của API: tối đa 10.000 từ mỗi lần gọi
PHIEN_BAN_API = "v26"        # xem https://developers.google.com/google-ads/api/docs/sunset-dates ; đổi bằng --phien-ban-api
CUA_API = "https://googleads.googleapis.com"
CUA_DOI_MA = "https://www.googleapis.com/oauth2/v3/token"
THANG = {m: i for i, m in enumerate(["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST",
                                     "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"], 1)}
MAC_DINH = {"lo": LO_MAC_DINH, "vung": "2704", "ngon_ngu": "1040", "phien_ban_api": PHIEN_BAN_API, "y_dinh": "",
            "thu_lai": 5, "vong_lai": 2, "cho_dau": 2.0, "cho_toi_da": 60.0, "tran_cho": 900.0, "het_gio": 120.0,
            "nghi_giua_lo": 1.0, "cot": ""}


class LoiTam(Exception):
    def __init__(self, kind, msg, cho=None):
        super().__init__(msg)
        self.kind, self.msg, self.cho = kind, msg, cho


class LoiDung(Exception):
    """Lỗi cấu hình hoặc lỗi không thử lại được: dừng cả lần chạy."""


class LoiLo(Exception):
    """Google từ chối riêng lô này (4xx khác): không thử lại lô đó."""


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- cấu hình (khoá chỉ đọc từ môi trường hoặc tệp ngoài)
def doc_yaml_phang(p):
    d = {}
    for ln in Path(p).read_text(encoding="utf-8-sig").splitlines():
        if ln.lstrip().startswith("#"):
            continue
        m = re.match(r"^\s*([A-Za-z_]+)\s*:\s*(.*?)\s*$", ln)
        if m:
            v = m.group(2)
            if v[:1] in "\"'" and v[-1:] == v[:1] and len(v) >= 2:
                v = v[1:-1]
            d[m.group(1)] = v.strip()
    return d


def lay_cau_hinh(a):
    env = os.environ
    duong = a.cau_hinh or env.get("GOOGLE_ADS_CONFIGURATION_FILE") or str(Path.home() / "google-ads.yaml")
    y = {}
    nguon = "biến môi trường"
    if Path(duong).is_file():
        try:
            y = doc_yaml_phang(duong)
            nguon = "tệp " + Path(duong).name + " + biến môi trường"
        except (OSError, UnicodeError):
            y = {}
        try:
            if PC.GOC_SKILL in Path(duong).resolve().parents:
                print("CẢNH BÁO: tệp cấu hình nằm TRONG thư mục skill. Dời ra ngoài (ví dụ thư mục cá nhân) "
                      "để khỏi lộ khi chia sẻ thư mục skill.")
        except OSError:
            pass

    def lay(env_ten, yaml_ten):
        return (env.get(env_ten) or y.get(yaml_ten) or "").strip()
    cfg = {"developer_token": lay("GOOGLE_ADS_DEVELOPER_TOKEN", "developer_token"),
           "client_id": lay("GOOGLE_ADS_CLIENT_ID", "client_id"),
           "client_secret": lay("GOOGLE_ADS_CLIENT_SECRET", "client_secret"),
           "refresh_token": lay("GOOGLE_ADS_REFRESH_TOKEN", "refresh_token"),
           "login_customer_id": re.sub(r"\D", "", lay("GOOGLE_ADS_LOGIN_CUSTOMER_ID", "login_customer_id")),
           "khach_hang": re.sub(r"\D", "", a.khach_hang or env.get("GOOGLE_ADS_CUSTOMER_ID", ""))}
    ten_thieu = {"developer_token": "GOOGLE_ADS_DEVELOPER_TOKEN", "client_id": "GOOGLE_ADS_CLIENT_ID",
                 "client_secret": "GOOGLE_ADS_CLIENT_SECRET", "refresh_token": "GOOGLE_ADS_REFRESH_TOKEN",
                 "khach_hang": "GOOGLE_ADS_CUSTOMER_ID (hoặc --khach-hang)"}
    thieu = [v for k, v in ten_thieu.items() if not cfg[k]]
    if thieu:
        sys.exit("Thiếu cấu hình Google Ads API: " + ", ".join(thieu) + ".\n"
                 "Khai bằng biến môi trường (tên ở trên) hoặc tệp google-ads.yaml (developer_token, client_id, client_secret, "
                 "refresh_token, login_customer_id nếu đi qua tài khoản quản lý) đặt ở thư mục cá nhân hoặc trỏ bằng --cau-hinh. "
                 "Mã tài khoản: 10 chữ số, không gạch. Máy không đọc khoá từ tham số dòng lệnh.")
    if len(cfg["khach_hang"]) != 10:
        sys.exit("Mã tài khoản Google Ads phải đủ 10 chữ số (không gạch ngang).")
    cfg["nguon"] = nguon
    return cfg


def kiem_dia_chi(url, ten):
    u = urllib.parse.urlparse(url)
    if u.scheme == "https":
        return
    if u.scheme == "http" and (u.hostname or "") in ("127.0.0.1", "localhost", "::1"):
        return
    sys.exit(f"{ten} phải là địa chỉ https (chỉ máy chủ giả trên chính máy này mới được dùng http): {u.scheme}://{u.hostname}")


def mo_opener(url):
    host = urllib.parse.urlparse(url).hostname or ""
    if host in ("127.0.0.1", "localhost", "::1"):
        return urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener()


# ---------------------------------------------------------------- một lần chạy
class May:
    def __init__(self, cfg, tc):
        self.cfg, self.tc = cfg, tc
        self.api = os.environ.get("GOOGLE_ADS_API_BASE", CUA_API).rstrip("/")
        self.url_token = os.environ.get("GOOGLE_OAUTH_TOKEN_URL", CUA_DOI_MA)
        kiem_dia_chi(self.api, "GOOGLE_ADS_API_BASE")
        kiem_dia_chi(self.url_token, "GOOGLE_OAUTH_TOKEN_URL")
        self.bi_mat = [v for k, v in cfg.items() if k in ("developer_token", "client_secret", "refresh_token", "client_id") and v]
        self.access = ""
        self.cho_tong = 0.0
        self.dem = {"goi": 0, "429": 0, "5xx": 0, "mang": 0, "het_gio": 0, "phan_hoi": 0, "tu_choi": 0, "lam_moi_token": 0}
        self.tu_choi_lien_tiep = 0

    def che(self, s, dai=240):
        s = str(s)
        for v in self.bi_mat + ([self.access] if self.access else []):
            if len(v) >= 4:
                s = s.replace(v, "***")
        s = re.sub(r"\d{6,}", "<id>", s)
        return re.sub(r"\s+", " ", s)[:dai]

    def cho(self, giay):
        self.cho_tong += giay
        if self.cho_tong > self.tc["tran_cho"]:
            raise LoiDung(f"hết trần thời gian chờ ({self.tc['tran_cho']:.0f} giây, --tran-cho)")
        time.sleep(giay)

    def post(self, url, data, header, kieu="json"):
        req = urllib.request.Request(url, data=data, headers=header, method="POST")
        try:
            with mo_opener(url).open(req, timeout=self.tc["het_gio"]) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            try:
                body = e.read()
            except Exception:
                body = b""
            return e.code, body, e.headers
        except (socket.timeout, TimeoutError):
            raise LoiTam("het_gio", "hết giờ chờ phản hồi")
        except urllib.error.URLError as e:
            if isinstance(e.reason, (socket.timeout, TimeoutError)):
                raise LoiTam("het_gio", "hết giờ chờ phản hồi")
            raise LoiTam("mang", "lỗi mạng: " + self.che(e.reason))
        except (ConnectionError, http.client.HTTPException, OSError) as e:
            raise LoiTam("mang", "ngắt kết nối: " + self.che(e))

    def lam_moi_token(self):
        self.dem["lam_moi_token"] += 1
        d = urllib.parse.urlencode({"grant_type": "refresh_token", "client_id": self.cfg["client_id"],
                                    "client_secret": self.cfg["client_secret"], "refresh_token": self.cfg["refresh_token"]}).encode()
        ma, body, h = self.post(self.url_token, d, {"Content-Type": "application/x-www-form-urlencoded"})
        if ma == 200:
            try:
                self.access = json.loads(body.decode("utf-8"))["access_token"]
                return
            except (ValueError, KeyError, UnicodeError):
                raise LoiTam("phan_hoi", "máy chủ đăng nhập trả phản hồi lạ")
        if ma in (429, 500, 502, 503, 504, 408):
            raise LoiTam("429" if ma == 429 else "5xx", f"đổi token tạm lỗi HTTP {ma}")
        raise LoiDung(f"Google từ chối làm mới token (HTTP {ma}): {self.che(body.decode('utf-8', 'replace'))}. "
                      "Kiểm tra client_id, client_secret, refresh_token.")

    def goi_api(self, lo_tu):
        """Một lần gọi cho một lô. Trả dict kết quả đã phân tích, hoặc ném LoiTam/LoiLo/LoiDung."""
        if not self.access:
            self.lam_moi_token()
        url = f"{self.api}/{self.tc['phien_ban_api']}/customers/{self.cfg['khach_hang']}:generateKeywordHistoricalMetrics"
        than = json.dumps({"keywords": lo_tu, "language": f"languageConstants/{self.tc['ngon_ngu']}",
                           "geoTargetConstants": [f"geoTargetConstants/{self.tc['vung']}"],
                           "keywordPlanNetwork": "GOOGLE_SEARCH"}, ensure_ascii=False).encode("utf-8")
        for lam_moi in (False, True):
            header = {"Content-Type": "application/json; charset=utf-8", "Authorization": "Bearer " + self.access,
                      "developer-token": self.cfg["developer_token"]}
            if self.cfg["login_customer_id"]:
                header["login-customer-id"] = self.cfg["login_customer_id"]
            self.dem["goi"] += 1
            ma, body, h = self.post(url, than, header)
            if ma == 401 and not lam_moi:
                self.lam_moi_token()
                continue
            break
        txt = body.decode("utf-8", "replace")
        if ma == 200:
            try:
                d = json.loads(txt)
                if not isinstance(d, dict):
                    raise ValueError
            except ValueError:
                raise LoiTam("phan_hoi", "HTTP 200 nhưng không phải JSON đúng dạng")
            self.tu_choi_lien_tiep = 0
            return phan_tich(d, lo_tu)
        cho = None
        try:
            cho = float(h.get("Retry-After")) if h and h.get("Retry-After") else None
        except (TypeError, ValueError):
            cho = None
        if ma == 429:
            raise LoiTam("429", "HTTP 429 (chạm hạn mức)", cho)
        if ma in (408, 425) or 500 <= ma < 600:
            raise LoiTam("5xx", f"HTTP {ma}: {self.che(txt, 120)}", cho)
        if ma in (401, 403, 404):
            raise LoiDung(f"HTTP {ma}: {self.che(txt)}. Kiểm tra developer token, quyền truy cập tài khoản, mã tài khoản, phiên bản API "
                          f"({self.tc['phien_ban_api']}). Không thử lại.")
        self.dem["tu_choi"] += 1
        self.tu_choi_lien_tiep += 1
        if self.tu_choi_lien_tiep >= 3:
            raise LoiDung(f"3 lô liên tiếp bị Google từ chối (HTTP {ma}): {self.che(txt)}. Thường là lỗi cấu hình hoặc từ khoá không hợp lệ.")
        raise LoiLo(f"HTTP {ma}: {self.che(txt)}")

    def thu_lo(self, lo_tu):
        """Tối đa thu_lai lần cho một lô trong một vòng. Trả (trang_thai, du_lieu_hoac_ly_do)."""
        ly_do = ""
        for lan in range(1, int(self.tc["thu_lai"]) + 1):
            try:
                return "xong", self.goi_api(lo_tu)
            except LoiTam as e:
                self.dem[e.kind] = self.dem.get(e.kind, 0) + 1
                ly_do = e.msg
                if lan >= int(self.tc["thu_lai"]):
                    break
                cho = min(self.tc["cho_toi_da"], self.tc["cho_dau"] * (2 ** (lan - 1)))
                cho += random.uniform(0, 0.2 * cho)
                if e.cho is not None and e.cho > cho:
                    cho = e.cho       # tôn trọng Retry-After của Google, kể cả khi lớn hơn --cho-toi-da
                self.cho(cho)
            except LoiLo as e:
                return "tu-choi", str(e)
        return "loi", ly_do


def chuan(t):
    return re.sub(r"\s+", " ", str(t).strip()).lower()


def phan_tich(d, lo_tu):
    hang, co_dong, thay = [], set(), set()
    for r in d.get("results") or []:
        text = r.get("text", "")
        m = r.get("keywordMetrics") or {}
        thang = {}
        for x in m.get("monthlySearchVolumes") or []:
            mm = THANG.get(str(x.get("month", "")).upper())
            try:
                if mm:
                    thang[f"{int(x.get('year')):04d}-{mm:02d}"] = int(x.get("monthlySearches") or 0)
            except (TypeError, ValueError):
                pass
        try:
            luot = int(m.get("avgMonthlySearches") or 0)
        except (TypeError, ValueError):
            luot = 0
        micro = lambda v: round(int(v or 0) / 1e6, 2)  # noqa: E731
        hang.append({"tu_khoa": text, "luot": luot, "canh_tranh": str(m.get("competition") or ""),
                     "cpc_thap": micro(m.get("lowTopOfPageBidMicros")), "cpc_cao": micro(m.get("highTopOfPageBidMicros")),
                     "thang": thang, "bien_the_google": " | ".join(r.get("closeVariants") or []), "ghi_chu": ""})
        co_dong.add(chuan(text))
        thay.add(chuan(text))
        thay.update(chuan(v) for v in (r.get("closeVariants") or []))
    khong_tra = [t for t in lo_tu if chuan(t) not in thay]
    da_gop = [t for t in lo_tu if chuan(t) in thay and chuan(t) not in co_dong]
    return {"hang": hang, "khong_tra": khong_tra, "da_gop": da_gop}


# ---------------------------------------------------------------- sổ tiến độ
def lenh_chay_lai(thu_muc, dung_khach_hang):
    args = ["chay", "--ra-thu-muc", thu_muc]
    if dung_khach_hang:
        args += ["--khach-hang", "<mã tài khoản 10 chữ số như lần trước>"]
    return PC.ghep_lenh(__file__, args)


def lo_tu_so(thu_muc):
    return thu_muc / "lo"


def tep_kq(thu_muc, k):
    return thu_muc / "lo" / f"kq-{int(k):04d}.json"


def nap_ket_qua_lo(thu_muc, k, dau_vet, so_tu):
    d = PC.doc_json(tep_kq(thu_muc, k))
    if isinstance(d, dict) and d.get("dau_vet") == dau_vet and d.get("lo") == int(k) and d.get("so_tu") == so_tu:
        return d
    return None


def ghep_tuy_chon(a, cu):
    tc = dict(MAC_DINH)
    tc.update({k: v for k, v in (cu or {}).items() if k in MAC_DINH})
    for k in MAC_DINH:
        v = getattr(a, k, None)
        if v is not None:
            tc[k] = v
    for k in ("lo", "thu_lai", "vong_lai"):
        tc[k] = int(tc[k])
    for k in ("cho_dau", "cho_toi_da", "tran_cho", "het_gio", "nghi_giua_lo"):
        tc[k] = float(tc[k])
    if not (1 <= tc["lo"] <= LO_TOI_DA):
        sys.exit(f"--lo phải từ 1 đến {LO_TOI_DA} (giới hạn của API là {PC.so(LO_TOI_DA)} từ mỗi lần gọi).")
    if not re.fullmatch(r"v\d{1,3}", str(tc["phien_ban_api"])):
        sys.exit("--phien-ban-api phải dạng v26.")
    return tc


def cmd_uoc_tinh(a):
    ds = PC.doc_danh_sach_tu(a.vao, a.cot)
    tc = ghep_tuy_chon(a, None)
    lo = PC.cat_lo(ds, tc["lo"])
    nghi = tc["nghi_giua_lo"] * max(0, len(lo) - 1)
    print(f"{PC.so(len(ds))} từ khoá (sau khi bỏ dòng trống và dòng trùng) -> {len(lo)} lô, mỗi lô tối đa {PC.so(tc['lo'])} từ, "
          f"mỗi lô một lần gọi API.")
    print(f"Thời gian nghỉ giữa các lô: {nghi:.0f} giây (chưa tính thời gian Google trả lời, chưa đo với dịch vụ thật).")
    print("Chưa gọi API, chưa tốn gì.")
    print("Bước tiếp:", PC.ghep_lenh(__file__, ["chay", PC.duong_tuyet(a.vao), "--ra-thu-muc", PC.duong_tuyet("luot-tim-" + str(len(ds)))])
          + "  (đổi tên thư mục kết quả nếu muốn)")
    return 0


def cmd_trang_thai(a):
    tm = Path(a.ra_thu_muc).expanduser().resolve()
    so = PC.doc_json(tm / "tien-do.json")
    if not so:
        print(f"Chưa có sổ tiến độ ở {tm}.")
        return 1
    dem = {}
    for k, v in so["lo"].items():
        dem[v["trang_thai"]] = dem.get(v["trang_thai"], 0) + 1
    print(f"Thư mục {tm}: {PC.so(so['so_tu'])} từ, {len(so['lo'])} lô. " + ", ".join(f"{t}: {n}" for t, n in sorted(dem.items())))
    for k in sorted(so["lo"], key=int):
        v = so["lo"][k]
        print(f"  lô {k}: {v['trang_thai']}, {v['so_tu']} từ, đã gọi {v['so_lan_goi']} lần" + (f", lỗi cuối: {v['loi']}" if v.get("loi") else ""))
    print("Bước tiếp:", lenh_chay_lai(str(tm), False))
    return 0


def cmd_chay(a):
    tm = Path(a.ra_thu_muc).expanduser().resolve()
    tm.mkdir(parents=True, exist_ok=True)
    try:
        with PC.KhoaTep(tm / "dang-chay", cho=0):
            return chay(a, tm)
    except PC.KhoaBan:
        print("Đang có một lệnh `chay` khác làm việc ở thư mục này. Chờ nó xong rồi chạy lại ĐÚNG lệnh này "
              "(không chạy hai lệnh cùng lúc trên một thư mục).")
        print("Bước tiếp:", lenh_chay_lai(str(tm), bool(a.khach_hang)))
        return 3


def chay(a, tm):
    t0 = time.time()
    so_cu = PC.doc_json(tm / "tien-do.json")
    tc = ghep_tuy_chon(a, (so_cu or {}).get("tuy_chon"))
    if a.vao:
        ds = PC.doc_danh_sach_tu(a.vao, a.cot if a.cot is not None else tc["cot"] or None)
    elif so_cu and (tm / "tu-khoa.txt").is_file():
        ds = PC.doc_danh_sach_tu(tm / "tu-khoa.txt")
    else:
        sys.exit("Lần đầu cần đường dẫn tệp từ khoá: chay <tu-khoa.txt> --ra-thu-muc <thư mục>.")
    dau_vet = PC.dau_vet_danh_sach(ds, tc["lo"], tc["vung"], tc["ngon_ngu"])
    if so_cu and so_cu.get("dau_vet") != dau_vet:
        if a.bat_dau_lai:
            for p in list((tm / "lo").glob("kq-*.json")):
                p.unlink()
            so_cu = None
        else:
            sys.exit("Thư mục này đã có sổ tiến độ của MỘT DANH SÁCH KHÁC (hoặc cỡ lô, vùng, ngôn ngữ khác). Không chạy tiếp để khỏi lẫn số. "
                     "Dùng thư mục --ra-thu-muc khác, hoặc thêm --bat-dau-lai để bỏ sổ và kết quả lô cũ ở thư mục này.")
    lo = PC.cat_lo(ds, tc["lo"])
    so = so_cu or {"phien_ban": 1, "dau_vet": dau_vet, "so_tu": len(ds), "tao_luc": now(), "thong_ke": {},
                   "lo": {str(i): {"trang_thai": "cho", "so_tu": len(x), "so_lan_goi": 0, "loi": "", "cap_nhat": ""} for i, x in enumerate(lo, 1)}}
    # lô có tệp kết quả hợp lệ mà sổ chưa kịp ghi (tắt máy đúng lúc) thì coi là xong, không gọi lại
    for k, x in enumerate(lo, 1):
        if so["lo"][str(k)]["trang_thai"] != "xong" and nap_ket_qua_lo(tm, k, dau_vet, len(x)):
            so["lo"][str(k)].update({"trang_thai": "xong", "loi": "", "cap_nhat": now()})
    cho_lam = [i for i in range(1, len(lo) + 1) if so["lo"][str(i)]["trang_thai"] != "xong"]
    may = None
    dung_khach = bool(a.khach_hang)
    if cho_lam:
        cfg = lay_cau_hinh(a)          # thiếu cấu hình thì dừng TRƯỚC khi tạo sổ, khỏi để lại thư mục rác
        may = May(cfg, tc)
    (tm / "lo").mkdir(exist_ok=True)
    PC.ghi_nguyen_tu(tm / "tu-khoa.txt", "\n".join(ds) + "\n")
    so["tuy_chon"] = {k: tc[k] for k in MAC_DINH}
    if a.y_dinh:
        so["tuy_chon"]["y_dinh"] = PC.duong_tuyet(a.y_dinh)
    PC.ghi_json(tm / "tien-do.json", so)
    if cho_lam:
        print(f"{PC.so(len(ds))} từ, {len(lo)} lô (mỗi lô tối đa {PC.so(tc['lo'])} từ), còn {len(cho_lam)} lô cần gọi. Nguồn khoá: {cfg['nguon']}.")
    else:
        print(f"{PC.so(len(ds))} từ, {len(lo)} lô: mọi lô đã xong từ trước, chỉ gộp lại.")
    loi_dung = ""
    bi_tu_choi = set()
    for vong in range(1, tc["vong_lai"] + 1):
        ds_vong = [i for i in range(1, len(lo) + 1) if so["lo"][str(i)]["trang_thai"] != "xong" and i not in bi_tu_choi]
        if not ds_vong or may is None:
            break
        if vong > 1:
            print(f"Vòng {vong}: quay lại {len(ds_vong)} lô đã gác.")
            try:
                may.cho(min(tc["cho_toi_da"], tc["cho_dau"] * 2))
            except LoiDung as e:
                loi_dung = str(e)
                break
        for k in ds_vong:
            if k != ds_vong[0]:
                time.sleep(tc["nghi_giua_lo"])
            truoc = may.dem["goi"]
            try:
                tt, du_lieu = may.thu_lo(lo[k - 1])
            except LoiDung as e:
                loi_dung = str(e)
                break
            v = so["lo"][str(k)]
            v["so_lan_goi"] = v.get("so_lan_goi", 0) + may.dem["goi"] - truoc
            if tt == "xong":
                PC.ghi_json(tep_kq(tm, k), {"lo": k, "dau_vet": dau_vet, "so_tu": len(lo[k - 1]), "ket_qua": du_lieu["hang"],
                                            "khong_tra": du_lieu["khong_tra"], "da_gop": du_lieu["da_gop"]})
                v.update({"trang_thai": "xong", "loi": "", "cap_nhat": now()})
                print(f"  lô {k}/{len(lo)} xong: {len(lo[k - 1])} từ -> {len(du_lieu['hang'])} dòng "
                      f"({len(du_lieu['da_gop'])} từ Google đã gộp vào dòng khác, {len(du_lieu['khong_tra'])} từ không có số liệu)")
            else:
                v.update({"trang_thai": "loi" if tt == "loi" else "bi-tu-choi", "loi": may.che(du_lieu, 200), "cap_nhat": now()})
                if tt != "loi":
                    bi_tu_choi.add(k)
                print(f"  lô {k}/{len(lo)} chưa xong ({tt}): {may.che(du_lieu, 200)}")
            PC.sua_so_tien_do(tm / "tien-do.json", lambda d, k=k, v=v: d["lo"].__setitem__(str(k), v))
        if loi_dung:
            break
    if may is not None:
        def cong(d):
            th = d.setdefault("thong_ke", {})
            for key, n in may.dem.items():
                th[key] = th.get(key, 0) + n
            th["cho_giay"] = round(th.get("cho_giay", 0) + may.cho_tong, 1)
        so = PC.sua_so_tien_do(tm / "tien-do.json", cong)
    so = PC.doc_json(tm / "tien-do.json")
    chua = [int(k) for k, v in so["lo"].items() if v["trang_thai"] != "xong"]
    if loi_dung:
        print("DỪNG: " + loi_dung)
        print("Lô đã xong được giữ nguyên trong sổ.")
        if "hết trần" in loi_dung:
            print("Bước tiếp:", lenh_chay_lai(str(tm), dung_khach))
            return 2
        print("Bước tiếp: HỎI người dùng sửa nguyên nhân trên (khoá, quyền, mã tài khoản hoặc phiên bản API; máy không đoán, không đổi hộ). "
              "Chỉ sau khi họ báo đã sửa mới chạy lại đúng lệnh này:")
        print("  " + lenh_chay_lai(str(tm), dung_khach))
        return 1
    if chua:
        tu_choi = sorted(int(k) for k, v in so["lo"].items() if v["trang_thai"] == "bi-tu-choi")
        print(f"CHƯA XONG: còn {len(chua)} lô ({', '.join(map(str, sorted(chua)))}). Kết quả gộp CHƯA được ghi (gộp thiếu lô thì số sai).")
        if tu_choi:
            print(f"Lô {', '.join(map(str, tu_choi))} bị Google TỪ CHỐI (lỗi 4xx, không phải lỗi tạm; lý do trong sổ, xem `trang-thai`). "
                  "Chạy lại y nguyên sẽ bị từ chối tiếp.")
            print("Bước tiếp: HỎI người dùng: báo lý do trên và hỏi có sửa danh sách từ khoá không. "
                  "KHÔNG tự bỏ từ, KHÔNG tự sửa danh sách của họ. Xem lý do từng lô bằng:")
            print("  " + PC.ghep_lenh(__file__, ["trang-thai", "--ra-thu-muc", str(tm)]))
        else:
            print("Chạy lại ĐÚNG lệnh cũ, máy làm tiếp từ chỗ dở, lô đã xong không bị gọi lại.")
            print("Bước tiếp:", lenh_chay_lai(str(tm), dung_khach))
        return 2
    return gop_toan_bo(tm, so, lo, dau_vet, t0, may, dung_khach)


def gop_toan_bo(tm, so, lo, dau_vet, t0, may, dung_khach):
    hang, khong, da_gop = [], [], 0
    for k in range(1, len(lo) + 1):
        d = nap_ket_qua_lo(tm, k, dau_vet, len(lo[k - 1]))
        if d is None:
            sys.exit(f"Tệp kết quả lô {k} mất hoặc hỏng. Chạy lại với --bat-dau-lai hoặc xoá lô đó khỏi sổ.")
        hang += d["ket_qua"]
        khong += d["khong_tra"]
        da_gop += len(d["da_gop"])
    for t in khong:
        hang.append({"tu_khoa": t, "luot": 0, "canh_tranh": "", "cpc_thap": "", "cpc_cao": "", "thang": {}, "bien_the_google": "",
                     "ghi_chu": "khong-co-so-lieu"})
    y = (so.get("tuy_chon") or {}).get("y_dinh") or None
    nhom, chi_tiet, tk, ten_y = PC.gop_va_ghi(hang, tm, y)
    theo = PC.theo_y_dinh(nhom)
    th = so.get("thong_ke", {})
    chenh = tk["tong_cong_het"] - tk["tong_khu_trung"]
    so_dau = sum(1 for n in nhom if n.get("nhieu_dang_co_dau") == 1)
    tt = {"so_nhom_nhieu_dang_co_dau": so_dau, "so_tu_vao": so["so_tu"], "so_lo": len(lo), "so_dong_luot_tim": len(hang), "so_nhom": tk["so_nhom"],
          "tong_cong_het": tk["tong_cong_het"], "tong_khu_trung": tk["tong_khu_trung"], "chenh": chenh,
          "so_tu_khong_co_so_lieu": len(khong), "so_tu_google_gop": da_gop, "so_dong_chi_co_khoang": tk["so_khoang"],
          "theo_y_dinh": theo, "thong_ke_api": th, "thoi_gian_giay": round(time.time() - t0, 2),
          "bo_nho_dinh_mb": PC.bo_nho_dinh_mb(), "ghi_luc": now()}
    PC.ghi_json(tm / "tom-tat.json", tt)
    dong = [f"Từ khoá vào: {PC.so(so['so_tu'])}, chia {len(lo)} lô, lô nào cũng xong.",
            f"Dòng trong luot-tim.csv: {PC.so(len(hang))} (trong đó {PC.so(len(khong))} từ Google không trả số liệu, ghi 0; "
            f"{PC.so(da_gop)} từ Google đã gộp vào dòng khác nên không có dòng riêng).",
            f"Sau khi gộp biến thể không dấu và sai dấu: {PC.so(tk['so_nhom'])} nhóm.",
            f"Tổng lượt tìm mỗi tháng, cộng hết mọi dòng (SAI, đếm trùng): {PC.so(tk['tong_cong_het'])}.",
            f"Tổng lượt tìm mỗi tháng sau khi gộp (ĐÚNG, dùng số này): {PC.so(tk['tong_khu_trung'])}.",
            f"Chênh: {PC.so(chenh)} ({PC.phan_tram(chenh, tk['tong_cong_het'])})."]
    if so_dau:
        dong.append(PC.dong_nhieu_dau(so_dau))
    if theo:
        dong.append("Theo ý định: " + ", ".join(f"{k or '(chưa phân)'}: {PC.so(v)}" for k, v in theo.items()) + f". Quy tắc ý định: {ten_y}")
    if tk["so_khoang"]:
        dong.append(f"CẢNH BÁO: {tk['so_khoang']} dòng chỉ có khoảng, không cộng vào tổng.")
    dong.append(f"Số yêu cầu gửi tới API: {th.get('goi', 0)} (mỗi lô cần ít nhất một; thêm khi phải thử lại hoặc làm mới token); đứt tạm: 429 {th.get('429', 0)}, 5xx {th.get('5xx', 0)}, mạng {th.get('mang', 0)}, "
                f"hết giờ {th.get('het_gio', 0)}; chờ tổng {th.get('cho_giay', 0)} giây (cộng dồn mọi lần chạy).")
    dong.append(f"Lần chạy này: {tt['thoi_gian_giay']} giây, bộ nhớ đỉnh {tt['bo_nho_dinh_mb']} MB.")
    PC.in_khoi("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG (không đếm lại, không làm tròn lại)", dong)
    print(f"Tệp ra trong {tm}: luot-tim.csv, nhom.csv, chi-tiet.csv, tom-tat.json")
    print("Bước tiếp (làm kế hoạch bài):", PC.ghep_lenh(Path(__file__).with_name("ke_hoach_bai.py"),
                                                          [str(tm / "nhom.csv"), "--ra-thu-muc", str(tm / "ke-hoach")]))
    return 0


def main():
    ap = argparse.ArgumentParser(description="Lấy lượt tìm Keyword Planner qua Google Ads API theo lô, có sổ tiến độ (chỉ đọc)")
    sub = ap.add_subparsers(dest="lenh", required=True)

    def chung(p, vao_bat_buoc):
        p.add_argument("vao", nargs=None if vao_bat_buoc else "?", help="tệp .txt (mỗi dòng một từ) hoặc .csv (kèm --cot)")
        p.add_argument("--cot", default=None, help="tên cột từ khoá khi đầu vào là CSV")
        p.add_argument("--lo", type=int, default=None, help=f"số từ mỗi lô (mặc định {LO_MAC_DINH}, tối đa {LO_TOI_DA})")
        p.add_argument("--vung", default=None, help="mã vùng địa lý (mặc định 2704 = Việt Nam)")
        p.add_argument("--ngon-ngu", dest="ngon_ngu", default=None, help="mã ngôn ngữ (mặc định 1040 = tiếng Việt)")
        p.add_argument("--phien-ban-api", dest="phien_ban_api", default=None, help=f"mặc định {PHIEN_BAN_API}")
        p.add_argument("--nghi-giua-lo", dest="nghi_giua_lo", type=float, default=None, help="giây nghỉ giữa hai lô (mặc định 1)")

    p = sub.add_parser("uoc-tinh", help="đếm số lô, chưa gọi API")
    chung(p, True)
    p.set_defaults(f=cmd_uoc_tinh, khach_hang=None)
    p = sub.add_parser("chay", help="chạy (hoặc chạy tiếp) từ danh sách từ khoá")
    chung(p, False)
    p.add_argument("--ra-thu-muc", required=True, help="thư mục kết quả và sổ tiến độ")
    p.add_argument("--khach-hang", help="mã tài khoản Google Ads 10 chữ số (hoặc biến GOOGLE_ADS_CUSTOMER_ID)")
    p.add_argument("--cau-hinh", help="đường dẫn google-ads.yaml (hoặc biến GOOGLE_ADS_CONFIGURATION_FILE)")
    p.add_argument("--y-dinh", help="JSON quy tắc ý định (mặc định vi-du/y-dinh.json)")
    p.add_argument("--thu-lai", type=int, default=None, help="số lần thử mỗi lô trong một vòng (mặc định 5)")
    p.add_argument("--vong-lai", type=int, default=None, help="số vòng quay lại lô đã gác (mặc định 2)")
    p.add_argument("--cho-dau", type=float, default=None, help="giây chờ lần đầu, gấp đôi mỗi lần (mặc định 2)")
    p.add_argument("--cho-toi-da", type=float, default=None, help="giây chờ tối đa mỗi lần (mặc định 60)")
    p.add_argument("--tran-cho", type=float, default=None, help="tổng giây chờ tối đa cả lần chạy (mặc định 900)")
    p.add_argument("--het-gio", type=float, default=None, help="giây chờ phản hồi mỗi lần gọi (mặc định 120)")
    p.add_argument("--bat-dau-lai", action="store_true", help="bỏ sổ cũ ở thư mục này khi danh sách đã đổi")
    p.set_defaults(f=cmd_chay)
    p = sub.add_parser("trang-thai", help="xem sổ tiến độ")
    p.add_argument("--ra-thu-muc", required=True)
    p.set_defaults(f=cmd_trang_thai)
    a = ap.parse_args()
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
