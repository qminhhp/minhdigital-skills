#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phân loại hàng loạt bằng AI, bản mở rộng: máy tự lo khi API đứt (P1) và hai bậc model (P2).
Chỉ dùng thư viện chuẩn. Dùng chung phần đọc dữ liệu, lời nhắc, ước lượng token với phan_loai.py.

Các lệnh:
  uoc-tinh   ước số token và tiền, KHÔNG gọi API (thêm --hai-bac để tính cả hai bậc)
  thu        chạy thử N dòng ngẫu nhiên, ghi ket-qua-thu.csv và mau-thu-gan-tay.csv
  chay       chạy toàn bộ: tự thử lại khi API lỗi tạm, gác lô hỏng làm lô khác rồi quay lại,
             chạy tiếp được nếu bị tắt máy giữa chừng (gõ lại đúng lệnh cũ)

Khoá chỉ đọc từ biến môi trường, KHÔNG có tham số nhận khoá, không ghi ra tệp nào.
Biến môi trường của model rẻ (giống phan_loai.py):
  AI_API_KEY, AI_API_URL, AI_MODEL, AI_KIEU (openai|anthropic), AI_GIA_VAO_USD_1M, AI_GIA_RA_USD_1M, AI_EXTRA_JSON
Biến môi trường của model xịn (chỉ cần khi dùng --hai-bac):
  AI_MODEL_XIN            tên model xịn (bắt buộc)
  AI_GIA_VAO_XIN_USD_1M   giá USD cho 1 triệu token vào của model xịn (bắt buộc)
  AI_GIA_RA_XIN_USD_1M    giá USD cho 1 triệu token ra của model xịn (bắt buộc)
  AI_API_URL_XIN          địa chỉ API của model xịn (không khai thì dùng AI_API_URL)
  AI_API_KEY_XIN          khoá của model xịn (không khai thì dùng AI_API_KEY; BẮT BUỘC nếu AI_API_URL_XIN khác AI_API_URL)
  AI_KIEU_XIN             openai hoặc anthropic (không khai thì dùng AI_KIEU)
  AI_EXTRA_JSON_XIN       JSON gộp thêm vào thân yêu cầu của model xịn (không khai thì không gộp gì)

Ví dụ:
  python phan_loai_mo_rong.py uoc-tinh --vao binh-luan.csv --cot binh_luan --nhom nhan.txt --hai-bac
  python phan_loai_mo_rong.py chay --vao binh-luan.csv --cot binh_luan --nhom nhan.txt --ra ket-qua.csv --tran-usd 2 --hai-bac
"""
import sys
sys.dont_write_bytecode = True  # không để __pycache__ trong thư mục skill (đặt trước mọi import khác)
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import csv
import hashlib
import http.client
import json
import math
import os
import random
import re
import socket
import time
import urllib.error
import urllib.request
from collections import Counter
from email.utils import parsedate_to_datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phan_loai as L  # phan_loai.py, chỉ import, không sửa

TEN_DO_CHAC = L.DO_CHAC            # {3: chac, 2: kha_chac, 1: luong_chung}
# Thử với model thật cho thấy câu trả lời xuống dòng, thụt lề tốn khoảng 25 token mỗi dòng (phan_loai.py ước 14, trần 14 mỗi dòng + 200,
# lô 20 dòng suýt chạm trần). Ở đây (chỉ trong tiến trình này, không đụng tệp phan_loai.py) ước 26 và đặt trần rộng hơn nhiều.
L.TOKEN_RA_MOI_DONG = 26
TOKEN_RA_TRAN_MOI_DONG = 40
TOKEN_RA_TRAN_CONG = 300
NGUONG = {"luong_chung": 1, "kha_chac": 2}   # --bac-hai-tu: dòng model rẻ có do_chac không quá mức này (và dòng lỗi định dạng) lên bậc hai
_KHOA_CAN_CHE = []                 # chuỗi khoá cần che nếu lỡ lọt vào thông báo lỗi


# ---------------------------------------------------------------- cấu hình hai model

class CauHinh:
    def __init__(self, ten, kieu, url, model, khoa, gia_vao, gia_ra, them):
        self.ten, self.kieu, self.url, self.model, self.khoa = ten, kieu, url, model, khoa
        self.gia_vao, self.gia_ra, self.them = gia_vao, gia_ra, them

    def usd(self, vao, ra):
        return (vao * (self.gia_vao or 0) + ra * (self.gia_ra or 0)) / 1e6


def _so_env(ten):
    v = os.environ.get(ten, "").strip()
    try:
        return float(v) if v else None
    except ValueError:
        sys.exit(f"{ten} phải là một số.")


def doc_cau_hinh_re(can_khoa=True):
    ch = L.Cau_hinh(can_khoa=can_khoa)  # cùng cách đọc và cùng thông báo lỗi như phan_loai.py
    return CauHinh("re", ch.kieu, ch.url, ch.model, ch.khoa, ch.gia_vao, ch.gia_ra, ch.them)


def doc_cau_hinh_xin(re, can_khoa=True):
    """Đọc cấu hình model xịn. Thiếu gì thì dừng và nói rõ thiếu gì."""
    e = os.environ.get
    model = e("AI_MODEL_XIN", "").strip()
    if can_khoa and not model:
        sys.exit("Thiếu AI_MODEL_XIN: chưa khai model xịn nên không chạy hai bậc được. "
                 "Khai AI_MODEL_XIN, AI_GIA_VAO_XIN_USD_1M, AI_GIA_RA_XIN_USD_1M "
                 "(và AI_API_URL_XIN, AI_API_KEY_XIN, AI_KIEU_XIN nếu model xịn ở nhà cung cấp khác), "
                 "hoặc bỏ --hai-bac để chạy một bậc.")
    gia_vao, gia_ra = _so_env("AI_GIA_VAO_XIN_USD_1M"), _so_env("AI_GIA_RA_XIN_USD_1M")
    if gia_vao is None or gia_ra is None:
        sys.exit("Thiếu AI_GIA_VAO_XIN_USD_1M và AI_GIA_RA_XIN_USD_1M. Cần giá model xịn để ước tính tiền hai bậc "
                 "và canh trần chi phí (không dùng lại giá model rẻ, vì hai model giá khác nhau).")
    url = e("AI_API_URL_XIN", "").strip() or re.url
    khoa_rieng = e("AI_API_KEY_XIN", "").strip()
    if url != re.url and not khoa_rieng:
        sys.exit("AI_API_URL_XIN khác AI_API_URL nhưng chưa có AI_API_KEY_XIN. Không gửi khoá của model rẻ sang địa chỉ khác; "
                 "hãy khai AI_API_KEY_XIN.")
    kieu = e("AI_KIEU_XIN", "").strip().lower() or re.kieu
    if kieu not in ("openai", "anthropic"):
        sys.exit("AI_KIEU_XIN chỉ nhận openai hoặc anthropic.")
    try:
        them = json.loads(e("AI_EXTRA_JSON_XIN", "") or "{}")
    except ValueError:
        sys.exit("AI_EXTRA_JSON_XIN không phải JSON hợp lệ.")
    return CauHinh("xin", kieu, url, model, khoa_rieng or re.khoa, gia_vao, gia_ra, them)


def tran_token_that(cfg, max_tok):
    """Trần token ra thật của yêu cầu. AI_EXTRA_JSON (hoặc AI_EXTRA_JSON_XIN) được gộp SAU CÙNG vào thân yêu cầu
    (goi_api: body.update(cfg.them)) nên nếu có khoá max_tokens thì nó ghi đè trần máy đặt."""
    try:
        v = int(cfg.them.get("max_tokens", max_tok))
        return v if v > 0 else max_tok
    except (ValueError, TypeError, AttributeError):
        return max_tok


def che_khoa(t):
    for k in _KHOA_CAN_CHE:
        if k:
            t = t.replace(k, "***")
    return t


# ---------------------------------------------------------------- gọi API và phân loại lỗi

class LoiApi(Exception):
    """loai: 'tam' (đáng thử lại), 'lo' (lô này hỏng hẳn, lô khác vẫn làm được), 'ca_lan' (dừng cả lần chạy).
    nhom: 429 | 5xx | mang | het_gio | khac (để thống kê)."""
    def __init__(self, loai, nhom, mo_ta, cho=None):
        super().__init__(mo_ta)
        self.loai, self.nhom, self.mo_ta, self.cho = loai, nhom, mo_ta, cho


def doc_retry_after(v):
    if not v:
        return None
    v = v.strip()
    try:
        return max(0.0, float(v))
    except ValueError:
        pass
    try:
        return max(0.0, parsedate_to_datetime(v).timestamp() - time.time())
    except Exception:
        return None


def loi_tu_http(e):
    ma = e.code
    try:
        than = e.read(400).decode("utf-8", "replace").replace("\n", " ").strip()
    except Exception:
        than = ""
    mo_ta = f"HTTP {ma}" + (f": {che_khoa(than)[:200]}" if than else "")
    cho = doc_retry_after(e.headers.get("Retry-After")) if e.headers else None
    if ma == 429:
        return LoiApi("tam", "429", mo_ta, cho)
    if ma in (408, 425) or ma >= 500:
        return LoiApi("tam", "5xx", mo_ta, cho)
    if ma in (401, 403, 404):
        return LoiApi("ca_lan", "khac", mo_ta)
    return LoiApi("lo", "khac", mo_ta)


def goi_api(cfg, he_thong, nguoi_dung, max_tokens, het_gio):
    """Trả (văn bản trả lời, token vào, token ra). Ném LoiApi đã phân loại."""
    if cfg.kieu == "anthropic":
        body = {"model": cfg.model, "max_tokens": max_tokens, "system": he_thong,
                "messages": [{"role": "user", "content": nguoi_dung}]}
        head = {"x-api-key": cfg.khoa, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    else:
        body = {"model": cfg.model, "temperature": 0, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": he_thong}, {"role": "user", "content": nguoi_dung}]}
        head = {"Authorization": "Bearer " + cfg.khoa, "content-type": "application/json"}
    body.update(cfg.them)
    rq = urllib.request.Request(cfg.url, data=json.dumps(body).encode("utf-8"), headers=head, method="POST")
    try:
        with urllib.request.urlopen(rq, timeout=het_gio) as r:
            tho = r.read()
    except urllib.error.HTTPError as e:
        raise loi_tu_http(e)
    except (socket.timeout, TimeoutError):
        raise LoiApi("tam", "het_gio", f"hết giờ chờ ({het_gio:g}s)")
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise LoiApi("tam", "het_gio", f"hết giờ chờ ({het_gio:g}s)")
        raise LoiApi("tam", "mang", "lỗi mạng: " + che_khoa(f"{type(e.reason).__name__} {e.reason}")[:150])
    except (ConnectionError, http.client.HTTPException, OSError) as e:
        raise LoiApi("tam", "mang", "mất kết nối: " + che_khoa(f"{type(e).__name__} {e}")[:150])
    try:
        d = json.loads(tho.decode("utf-8"))
        if cfg.kieu == "anthropic":
            text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
            u = d.get("usage", {})
            return text, int(u.get("input_tokens", 0)), int(u.get("output_tokens", 0))
        text = d["choices"][0]["message"]["content"] or ""
        u = d.get("usage", {})
        return text, int(u.get("prompt_tokens", 0)), int(u.get("completion_tokens", 0))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise LoiApi("tam", "khac", "phản hồi 200 nhưng không đúng dạng API")


def doc_mang_json(text):
    """Lấy mảng JSON từ câu trả lời. Nếu câu trả lời bị cắt giữa chừng (hết trần token, không có dấu ]) hoặc mảng hỏng,
    nhặt từng đối tượng {...} còn nguyên để không mất các dòng đã trả đủ."""
    try:
        d = L.bo_json(text)
        if isinstance(d, list):
            return d
    except ValueError:
        pass
    out = []
    for m in re.finditer(r"\{[^{}]*\}", text):
        try:
            x = json.loads(m.group(0))
        except ValueError:
            continue
        if isinstance(x, dict) and "id" in x:
            out.append(x)
    return out


# ---------------------------------------------------------------- tệp tiến độ (tương thích phan_loai.py)

class TienDo:
    """Mỗi dòng JSON: {"id","nhan","do_chac","tong_usd"} như phan_loai.py, thêm "bac" (1 hoặc 2).
    Dòng "loai":"dau" (dấu vết dữ liệu) và "loai":"chi" (tiền, token cộng dồn) là dòng riêng của phan_loai_mo_rong.py,
    phan_loai.py đọc tệp này sẽ bỏ qua hai loại dòng đó."""

    def __init__(self, duong, dau_vet, hai_bac=False, nguong="luong_chung"):
        self.duong = Path(duong) if duong else None
        self.nguong_cu = None       # ngưỡng của lần chạy hai bậc gần nhất ghi trong tệp (nếu có)
        self.kq = {1: {}, 2: {}}
        self.usd = {1: 0.0, 2: 0.0}
        self.tok = {1: [0, 0], 2: [0, 0]}
        tong_co_ban = 0.0
        if self.duong and self.duong.exists():
            van = self.duong.read_text(encoding="utf-8")
            for d in van.splitlines():
                try:
                    x = json.loads(d)
                except ValueError:
                    continue
                if not isinstance(x, dict):
                    continue
                if x.get("loai") == "dau":
                    if x.get("hai_bac") and x.get("nguong"):
                        self.nguong_cu = x["nguong"]
                    if x.get("dau_vet") and x["dau_vet"] != dau_vet:
                        sys.exit(f"Tệp tiến độ {self.duong.name} là của một dữ liệu hoặc bộ nhãn khác "
                                 f"(không khớp --vao/--cot/--nhom hiện tại). Đổi --ra sang tên khác, hoặc xoá tệp này nếu muốn làm lại từ đầu.")
                elif x.get("loai") == "chi":
                    for b in (1, 2):
                        self.usd[b] = max(self.usd[b], float(x.get(f"usd{b}", 0)))
                        self.tok[b][0] = max(self.tok[b][0], int(x.get(f"tv{b}", 0)))
                        self.tok[b][1] = max(self.tok[b][1], int(x.get(f"tr{b}", 0)))
                elif "id" in x:
                    try:
                        bac = 2 if int(x.get("bac", 1)) == 2 else 1
                        self.kq[bac][int(x["id"])] = (x["nhan"], int(x["do_chac"]))
                        tong_co_ban = max(tong_co_ban, float(x.get("tong_usd", 0)))
                    except (ValueError, KeyError):
                        pass
            if hai_bac and self.nguong_cu and self.nguong_cu != nguong:
                sys.exit(f"Tệp tiến độ {self.duong.name} đã chạy hai bậc với ngưỡng --bac-hai-tu {self.nguong_cu}, "
                         f"nay bạn chọn {nguong}. Đổi ngưỡng giữa chừng sẽ làm kết quả lẫn hai kiểu; chạy lại với "
                         f"--bac-hai-tu {self.nguong_cu}, hoặc đổi --ra sang tên khác (hoặc xoá tệp tiến độ) để làm lại từ đầu.")
            if self.usd[1] + self.usd[2] < tong_co_ban:
                self.usd[1] = tong_co_ban - self.usd[2]
            if van and not van.endswith("\n"):          # dòng cuối bị cắt do tắt máy: xuống dòng để không dính dòng mới
                self._ghi("")
                self._ghi_tho("\n")
            if hai_bac and not self.nguong_cu:
                self._ghi({"loai": "dau", "dau_vet": dau_vet, "hai_bac": True, "nguong": nguong})
        elif self.duong:
            self._ghi({"loai": "dau", "dau_vet": dau_vet, "hai_bac": bool(hai_bac), "nguong": nguong if hai_bac else ""})

    def _ghi_tho(self, s):
        with open(self.duong, "a", encoding="utf-8") as f:
            f.write(s)
            f.flush()

    def _ghi(self, x):
        if self.duong and x != "":
            self._ghi_tho(json.dumps(x, ensure_ascii=False) + "\n")

    def tong(self):
        return self.usd[1] + self.usd[2]

    def ghi_dong(self, bac, i, nhan, dc):
        self.kq[bac][i] = (nhan, dc)
        self._ghi({"id": i, "nhan": nhan, "do_chac": dc, "tong_usd": round(self.tong(), 6), "bac": bac})

    def ghi_chi(self, bac, tv, tr, usd):
        self.usd[bac] += usd
        self.tok[bac][0] += tv
        self.tok[bac][1] += tr
        self._ghi({"loai": "chi", "usd1": round(self.usd[1], 8), "usd2": round(self.usd[2], 8),
                   "tv1": self.tok[1][0], "tr1": self.tok[1][1], "tv2": self.tok[2][0], "tr2": self.tok[2][1]})


# ---------------------------------------------------------------- tiện ích

def dong_gon(ids):
    """[21,22,23,30] -> '21–23, 30'."""
    ids = sorted(ids)
    doan, i = [], 0
    while i < len(ids):
        j = i
        while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1:
            j += 1
        doan.append(str(ids[i]) if i == j else f"{ids[i]}–{ids[j]}")
        i = j + 1
    return ", ".join(doan[:6]) + (f", … (+{len(doan) - 6} đoạn)" if len(doan) > 6 else "")


def uoc_nhom(nhom, muc, lo):
    vao = ra = 0.0
    for k in range(0, len(muc), lo):
        v, r = L.uoc_tinh_lo(nhom, muc[k:k + lo])
        vao += v
        ra += r
    return vao, ra


def chon_deu(muc, k):
    if k <= 0 or not muc:
        return []
    if k >= len(muc):
        return list(muc)
    return [muc[int(j * len(muc) / k)] for j in range(k)]


def ty_le_tu_tep(duong, nguong="luong_chung"):
    """Tỉ lệ dòng thật của một tệp kết quả thử mà model rẻ sẽ đẩy lên bậc hai theo ngưỡng đã chọn.
    Trả (tỉ lệ, số dòng lên bậc hai, số dòng)."""
    p = Path(duong)
    if not p.exists():
        sys.exit(f"Không thấy tệp --ty-le-tu: {p}")
    with open(p, encoding="utf-8-sig", newline="") as f:
        hang = list(csv.DictReader(f))
    if not hang:
        sys.exit(f"Tệp {p} rỗng, không tính được tỉ lệ.")
    cot = hang[0].keys()
    ten_cot = "do_chac_re" if "do_chac_re" in cot else ("do_chac" if "do_chac" in cot else None)
    if ten_cot is None:
        sys.exit(f"Tệp {p} không có cột do_chac (đây có phải kết quả của lệnh thu/chay?).")
    len_bac = {"luong_chung", "loi", ""} | ({"kha_chac"} if NGUONG[nguong] >= 2 else set())
    lung = sum(1 for h in hang if (h.get(ten_cot) or "") in len_bac)
    return lung / len(hang), lung, len(hang)


def tinh_uoc(re, xin, nhom, can1, cho2_biet, tat_ca, lo, lo_xin, ty_le):
    """Ước tính cả hai bậc cho phần việc còn lại. Trả dict."""
    v1, r1 = uoc_nhom(nhom, can1, lo)
    kq = {"v1": v1, "r1": r1, "usd1": re.usd(v1, r1), "so1": len(can1), "lo1": math.ceil(len(can1) / lo) if can1 else 0}
    if xin is None:
        return kq
    them = math.ceil(ty_le * len(can1) - 1e-9)
    muc2 = list(cho2_biet) + chon_deu(can1, them)
    v2, r2 = uoc_nhom(nhom, muc2, lo_xin)
    vf, rf = uoc_nhom(nhom, tat_ca, lo)
    kq.update({"v2": v2, "r2": r2, "usd2": xin.usd(v2, r2), "so2": len(muc2),
               "lo2": math.ceil(len(muc2) / lo_xin) if muc2 else 0, "usd_toan_xin": xin.usd(vf, rf), "so_tat_ca": len(tat_ca)})
    return kq


def in_uoc(u, ty_le, nguon_ty_le, tran):
    print(f"Bậc 1 (model rẻ): {u['so1']} dòng, {u['lo1']} lô. Ước tính vào ~{u['v1']:,.0f} token, ra ~{u['r1']:,.0f} token: "
          f"~{u['usd1']:.6f} USD.")
    if "usd2" not in u:
        return u["usd1"]
    print(f"Bậc 2 (model xịn): {u['so2']} dòng, {u['lo2']} lô ({nguon_ty_le}). Ước tính vào ~{u['v2']:,.0f} token, "
          f"ra ~{u['r2']:,.0f} token: ~{u['usd2']:.6f} USD.")
    tong = u["usd1"] + u["usd2"]
    print(f"Tổng hai bậc ước tính: ~{tong:.6f} USD (trần {tran} USD).")
    do = u["usd_toan_xin"] - tong
    if u["usd_toan_xin"] > 0:
        print(f"Nếu chạy toàn bộ {u['so_tat_ca']} dòng bằng model xịn: ~{u['usd_toan_xin']:.6f} USD. "
              + (f"Hai bậc đỡ ~{do:.6f} USD ({100 * do / u['usd_toan_xin']:.0f}%) nếu giả định tỉ lệ lưng chừng đúng."
                 if do > 0 else "Với giả định này hai bậc KHÔNG rẻ hơn chạy toàn bộ bằng model xịn."))
    return tong


# ---------------------------------------------------------------- máy chạy

class DungChay(Exception):
    def __init__(self, ly_do, ma=2):
        super().__init__(ly_do)
        self.ly_do, self.ma = ly_do, ma


class May:
    def __init__(self, a, nhom, td):
        self.a, self.nhom, self.td = a, nhom, td
        self.so_goi = self.so_goi_loi = 0
        self.dut = Counter()
        self.cho_tong = 0.0
        self.lo_gac_lai = 0
        self.chan_doan = Counter()      # số lần phản hồi rỗng/bị cắt mà token ra chạm trần, theo bậc
        self.lo_nghi_nghi = False
        self.nghi_lien_tiep = 0         # số lô bậc hai liên tiếp hỏng kiểu hết token
        self.tu_choi_lien_tiep = 0   # số lô liên tiếp bị từ chối vĩnh viễn (4xx), để dừng sớm nếu lỗi nằm ở cấu hình
        self.hong = []          # [(bac, [id], lý do)] còn hỏng sau mọi vòng
        self.thoi_gian_bat_dau = time.monotonic()
        self.tok_ra = {1: 0, 2: 0}      # token ra thật của lần chạy này, theo bậc
        self.uoc_ra = {1: 0.0, 2: 0.0}  # token ra ước tính cho đúng phần việc đã chạy, theo bậc

    def da_tieu(self):
        return self.td.tong()

    def _cho(self, giay, vi_sao):
        if self.cho_tong + giay > self.a.tran_cho:
            raise DungChay(f"đã hết trần thời gian chờ ({self.a.tran_cho:g}s) mà API vẫn chưa ổn ({vi_sao}). "
                           f"Kết quả đã làm được vẫn lưu; chạy lại đúng lệnh cũ sau khi API ổn để làm tiếp.")
        print(f"    {vi_sao}; chờ {giay:.1f}s rồi thử lại", flush=True)
        t0 = time.monotonic()
        time.sleep(giay)
        self.cho_tong += time.monotonic() - t0

    def _kiem_tran(self, cfg, con):
        v, r = L.uoc_tinh_lo(self.nhom, con)
        if self.da_tieu() + cfg.usd(v, r) > self.a.tran_usd:
            raise DungChay(f"dừng để giữ trần {self.a.tran_usd} USD: đã tiêu ~{self.da_tieu():.4f} USD, "
                           f"lô kế ước ~{cfg.usd(v, r):.4f} USD. Kết quả đã làm được vẫn lưu.")

    def xu_ly_lo(self, bac, cfg, lo):
        """Làm một lô. Dòng nào xong thì ghi tiến độ NGAY. Trả (các dòng còn thiếu, lý do, kiểu: '', tam, dinh_dang, lo)."""
        hop_le = {n for n, _ in self.nhom}
        con = list(lo)
        thu_tam = thu_dd = 0
        self.lo_nghi_nghi = False
        while con:
            self._kiem_tran(cfg, con)
            he, nd = L.dung_loi_nhac(self.nhom, con)
            max_tok = TOKEN_RA_TRAN_MOI_DONG * len(con) + TOKEN_RA_TRAN_CONG
            try:
                text, tv, tr = goi_api(cfg, he, nd, max_tok, self.a.het_gio)
            except LoiApi as e:
                self.so_goi += 1
                self.so_goi_loi += 1
                if e.loai == "ca_lan":
                    raise DungChay(f"lỗi không thử lại được, dừng cả lần chạy: {e.mo_ta}. Kết quả đã làm vẫn lưu.", ma=1)
                if e.loai == "lo":
                    return con, e.mo_ta, "lo"
                self.dut[e.nhom] += 1
                if thu_tam >= self.a.thu_lai:
                    return con, f"{e.mo_ta} (đã thử {thu_tam + 1} lần)", "tam"
                cho = max(min(self.a.cho_dau * 2 ** thu_tam, self.a.cho_toi_da), e.cho or 0.0)
                self._cho(cho, "lỗi tạm: " + e.mo_ta)
                thu_tam += 1
                continue
            self.so_goi += 1
            self.td.ghi_chi(bac, tv, tr, cfg.usd(tv, tr))
            self.tok_ra[bac] += tr
            xong = {}
            ids_con = {k for k, _ in con}
            for x in doc_mang_json(text):
                try:
                    i = int(x["id"])
                    nhan = str(x.get("nhan", "")).strip()
                    dc = int(x.get("do_chac", 1)) if str(x.get("do_chac", "1")).isdigit() else 1
                except (KeyError, ValueError, TypeError, AttributeError):
                    continue
                if nhan in hop_le and i not in xong and i in ids_con:
                    xong[i] = (nhan, min(max(dc, 1), 3))
            for i, (nhan, dc) in xong.items():
                self.td.ghi_dong(bac, i, nhan, dc)
            con = [m for m in con if m[0] not in xong]
            if not con:
                break
            tran_that = tran_token_that(cfg, max_tok)      # AI_EXTRA_JSON có max_tokens thì trần thật là số đó
            if tr >= 0.9 * tran_that:      # phản hồi rỗng hoặc bị cắt mà token ra chạm trần: nghi model dùng hết token cho phần nghĩ
                self.chan_doan[bac] += 1
                ten, bien = ("bậc 1 (model rẻ)", "AI_EXTRA_JSON") if bac == 1 else ("bậc 2 (model xịn)", "AI_EXTRA_JSON_XIN")
                print(f"    CHẨN ĐOÁN {ten}: phản hồi {'rỗng' if not text.strip() else 'bị cắt'} và số token ra ({tr}) chạm trần ({tran_that}). "
                      f"Có thể model đang dùng hết token cho phần nghĩ; khai {bien} để tắt hoặc giảm chế độ nghĩ. "
                      f"Ví dụ với Ollama qua địa chỉ có đuôi /v1/chat/completions: đặt {bien} bằng {{\"reasoning_effort\":\"none\"}} "
                      f"(máy chủ khác thì xem tài liệu của máy chủ đó). "
                      f"Không tắt được thì nới trần token ra: đặt {bien} bằng {{\"max_tokens\":4000}}, giảm --lo (ví dụ 4), tăng --het-gio. "
                      f"Lưu ý: AI_EXTRA_JSON chỉ áp cho model rẻ, model xịn phải khai riêng AI_EXTRA_JSON_XIN.", flush=True)
                if not xong:              # hỏi lại y nguyên chỉ tốn thêm token: bỏ lô này
                    self.lo_nghi_nghi = True
                    return con, f"model trả rỗng hoặc bị cắt, token ra chạm trần {tran_that} (nghi hết token cho phần nghĩ)", "dinh_dang"
            thu_dd += 1
            if thu_dd > self.a.thu_lai_dinh_dang:
                return con, "model trả thiếu mục hoặc nhãn không hợp lệ", "dinh_dang"
        return [], "", ""

    def chay_bac(self, bac, cfg, muc, lo_kich):
        """Làm mọi dòng trong muc ở một bậc. Lô hỏng tạm thì gác lại, làm lô khác, cuối cùng quay lại."""
        ten = "bậc 1" if bac == 1 else "bậc 2"
        lo_list = [muc[i:i + lo_kich] for i in range(0, len(muc), lo_kich)]
        vong = 0
        while lo_list:
            gac = []
            for k, lo in enumerate(lo_list, 1):
                con, ly_do, kieu = self.xu_ly_lo(bac, cfg, lo)
                self.tu_choi_lien_tiep = self.tu_choi_lien_tiep + 1 if kieu == "lo" else 0
                if self.tu_choi_lien_tiep >= 3:
                    self.hong.append((bac, [i for i, _ in con], ly_do))
                    raise DungChay(f"3 lô liên tiếp bị API từ chối vĩnh viễn ({ly_do}); thử tiếp cũng vô ích. "
                                   f"Sửa nguyên nhân (khoá, hạn mức, tên model, địa chỉ) rồi gõ lại đúng lệnh cũ.", ma=1)
                nhan_lo = f"[{ten} · lô {k}/{len(lo_list)}{' · quay lại vòng ' + str(vong) if vong else ''}]"
                if not con:
                    print(f"{nhan_lo} {len(lo)}/{len(lo)} dòng, đã tiêu ~{self.da_tieu():.4f} USD", flush=True)
                    continue
                ids = [i for i, _ in con]
                if kieu == "tam":
                    print(f"{nhan_lo} {len(lo) - len(con)}/{len(lo)} dòng; còn {len(con)} dòng ({dong_gon(ids)}) bị lỗi tạm, "
                          f"GÁC LẠI làm lô khác trước. {ly_do}", flush=True)
                    gac.append((con, ly_do))
                elif kieu == "dinh_dang" and bac == 1 and self.a.hai_bac:
                    for i in ids:                       # lỗi định dạng ở bậc 1: đánh dấu để lên bậc hai
                        self.td.ghi_dong(1, i, "", 0)
                    print(f"{nhan_lo} {len(lo) - len(con)}/{len(lo)} dòng; {len(con)} dòng ({dong_gon(ids)}) model rẻ trả sai định dạng, "
                          f"chuyển lên bậc hai.", flush=True)
                else:
                    print(f"{nhan_lo} {len(lo) - len(con)}/{len(lo)} dòng; còn {len(con)} dòng ({dong_gon(ids)}) không làm được: {ly_do}",
                          flush=True)
                    self.hong.append((bac, ids, ly_do))
                if bac == 2:
                    self.nghi_lien_tiep = self.nghi_lien_tiep + 1 if (con and self.lo_nghi_nghi) else 0
                    if self.nghi_lien_tiep >= 2:
                        raise DungChay("Bậc 2 dừng sớm: 2 lô liên tiếp model xịn trả rỗng hoặc bị cắt, token ra chạm trần (nghi dùng hết token cho phần nghĩ). "
                                       "Các dòng chưa qua bậc hai giữ nhãn model rẻ và can_doc_lai = 1. Khai AI_EXTRA_JSON_XIN (riêng cho model xịn, "
                                       "không dùng chung AI_EXTRA_JSON) để tắt hoặc giảm chế độ nghĩ, rồi gõ lại đúng lệnh cũ.")
            if not gac:
                break
            if vong >= self.a.vong_lai:
                for con, ly_do in gac:
                    self.hong.append((bac, [i for i, _ in con], ly_do))
                break
            vong += 1
            self.lo_gac_lai += len(gac)
            print(f"Quay lại {len(gac)} lô đã gác ({ten}, vòng {vong}/{self.a.vong_lai}); nghỉ trước.", flush=True)
            self._cho(self.a.cho_toi_da, "nghỉ trước khi quay lại các lô đã gác")
            lo_list = [con for con, _ in gac]


# ---------------------------------------------------------------- kết quả

def ket_luan(td, i, hai_bac, nguong=1):
    """Trả dict các cột kết quả cho một dòng."""
    n1 = td.kq[1].get(i)
    n2 = td.kq[2].get(i)
    if not hai_bac:
        nhan, dc = n1 if (n1 and n1[1] >= 1) else ("", 0)
        return {"nhan": nhan, "do_chac": TEN_DO_CHAC.get(dc, "loi"), "can_doc_lai": 1 if dc <= 1 else 0}
    re_nhan, re_dc = n1 if (n1 and n1[1] >= 1) else ("", 0)
    r = {"nhan_re": re_nhan, "do_chac_re": TEN_DO_CHAC.get(re_dc, "loi"), "nhan_xin": "", "do_chac_xin": "",
         "model_quyet": "", "hai_model_dong_y": ""}
    if re_dc > nguong:
        r.update(nhan=re_nhan, do_chac=TEN_DO_CHAC[re_dc], can_doc_lai=0, model_quyet="re")
    elif n2 and n2[1] >= 1:
        xin_nhan, xin_dc = n2
        dong_y = "" if not re_nhan else ("co" if re_nhan == xin_nhan else "khong")
        r.update(nhan_xin=xin_nhan, do_chac_xin=TEN_DO_CHAC[xin_dc], nhan=xin_nhan, do_chac=TEN_DO_CHAC[xin_dc],
                 model_quyet="xin", hai_model_dong_y=dong_y, can_doc_lai=1 if (xin_dc == 1 or dong_y == "khong") else 0)
    elif re_dc >= 1:      # chưa qua được bậc hai: giữ nhãn model rẻ, bắt đọc lại
        r.update(nhan=re_nhan, do_chac=TEN_DO_CHAC[re_dc], can_doc_lai=1, model_quyet="re")
    else:
        r.update(nhan="", do_chac="loi", can_doc_lai=1)
    return r


def ghi_ket_qua(duong, cot_goc, hang, td, hai_bac, nguong=1):
    cot = list(cot_goc) + ["ma_dong", "nhan", "do_chac", "can_doc_lai"]
    if hai_bac:
        cot += ["nhan_re", "do_chac_re", "nhan_xin", "do_chac_xin", "model_quyet", "hai_model_dong_y"]
    p = Path(duong)
    tam = p.with_name(p.name + ".tam")
    with open(tam, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
        w.writeheader()
        for h in hang:
            w.writerow(dict(h, **ket_luan(td, int(h["ma_dong"]), hai_bac, nguong)))
    os.replace(tam, p)


# ---------------------------------------------------------------- các lệnh

def dau_vet_du_lieu(muc, nhom):
    h = hashlib.sha256()
    for i, t in muc:
        h.update(f"{i}\t{t}\n".encode("utf-8"))
    h.update(("|".join(n for n, _ in nhom)).encode("utf-8"))
    return h.hexdigest()[:16]


def kiem_tham_so(a):
    if getattr(a, "lo", 1) < 1 or a.thu_lai < 0 or a.vong_lai < 0 or a.cho_dau < 0 or a.cho_toi_da < 0 or a.tran_cho < 0 or a.het_gio <= 0:
        sys.exit("Các tham số --lo, --thu-lai, --vong-lai, --cho-dau, --cho-toi-da, --tran-cho phải không âm (--lo từ 1, --het-gio lớn hơn 0).")
    if not 0 <= a.ty_le_lung_chung <= 1:
        sys.exit("--ty-le-lung-chung phải nằm trong khoảng 0 đến 1.")


def ty_le_va_nguon(a):
    if a.ty_le_tu:
        t, lung, n = ty_le_tu_tep(a.ty_le_tu, a.bac_hai_tu)
        return t, (f"tỉ lệ thật của mẫu {Path(a.ty_le_tu).name} theo ngưỡng {a.bac_hai_tu}: {lung}/{n} dòng = {100 * t:.0f}% "
                   f"{'khá chắc, ' if NGUONG[a.bac_hai_tu] >= 2 else ''}lưng chừng hoặc lỗi định dạng")
    return a.ty_le_lung_chung, (f"giả định {100 * a.ty_le_lung_chung:.0f}% dòng lên bậc hai theo ngưỡng {a.bac_hai_tu}; "
                                f"đổi bằng --ty-le-lung-chung hoặc --ty-le-tu")


def cmd_uoc_tinh(a):
    kiem_tham_so(a)
    nhom = L.doc_nhom(a)
    _, hang = L.doc_dong(a)
    re = doc_cau_hinh_re(can_khoa=False)
    muc = [x for lo in L.chia_lo(hang, a.cot, a.lo, a.che_sdt) for x in lo]
    if re.gia_vao is None or re.gia_ra is None:
        sys.exit("Thiếu AI_GIA_VAO_USD_1M và AI_GIA_RA_USD_1M nên chưa quy ra tiền được.")
    xin, ty, nguon = None, 0.0, ""
    if a.hai_bac:
        xin = doc_cau_hinh_xin(re, can_khoa=False)
        if not os.environ.get("AI_MODEL_XIN", "").strip():
            print("Lưu ý: chưa khai AI_MODEL_XIN; ước tính vẫn tính được nhưng lệnh chay sẽ không chạy cho tới khi khai.")
        ty, nguon = ty_le_va_nguon(a)
    u = tinh_uoc(re, xin, nhom, muc, [], muc, a.lo, a.lo_xin or a.lo, ty)
    in_uoc(u, ty, nguon, a.tran_usd)


def chay_mo_rong(a, hang, cot_goc, ra_csv, tiendo_duong):
    kiem_tham_so(a)
    re = doc_cau_hinh_re()
    xin = doc_cau_hinh_xin(re) if a.hai_bac else None
    _KHOA_CAN_CHE.extend([re.khoa, xin.khoa if xin else ""])
    nhom = L.doc_nhom(a)
    muc = [x for lo in L.chia_lo(hang, a.cot, a.lo, a.che_sdt) for x in lo]
    van = dict(muc)
    ng = NGUONG[a.bac_hai_tu]
    td = TienDo(tiendo_duong, dau_vet_du_lieu(muc, nhom), a.hai_bac, a.bac_hai_tu)
    if td.duong and td.kq[1]:
        print(f"Chạy tiếp: đã có {sum(1 for i in td.kq[1] if i in van)} dòng bậc 1 và "
              f"{sum(1 for i in td.kq[2] if i in van)} dòng bậc 2 từ lần trước (không gọi lại).")
    lo_xin = a.lo_xin or a.lo

    def xong1(i):
        n = td.kq[1].get(i)
        return n is not None and (a.hai_bac or n[1] >= 1)

    can1 = [m for m in muc if not xong1(m[0])]
    cho2_biet = [(i, van[i]) for i in sorted(td.kq[1]) if i in van and a.hai_bac and td.kq[1][i][1] <= ng and i not in td.kq[2]]
    ty, nguon = ty_le_va_nguon(a) if a.hai_bac else (0.0, "")
    u = tinh_uoc(re, xin, nhom, can1, cho2_biet, muc, a.lo, lo_xin, ty)
    uoc = in_uoc(u, ty, nguon, a.tran_usd)
    if td.tong() + uoc > a.tran_usd and (can1 or cho2_biet):
        sys.exit(f"DỪNG: đã tiêu ~{td.tong():.4f} USD cộng ước tính còn lại ~{uoc:.4f} USD vượt trần {a.tran_usd} USD. "
                 f"Giảm số dòng, đổi model rẻ hơn, hoặc nâng --tran-usd có chủ ý. Chưa gọi API lần nào.")
    may = May(a, nhom, td)
    may.uoc_ra[1] = u["r1"]
    dung = None
    try:
        if can1:
            may.chay_bac(1, re, can1, a.lo)
        if a.hai_bac:
            cho2 = [(i, van[i]) for i in sorted(td.kq[1]) if i in van and td.kq[1][i][1] <= ng and i not in td.kq[2]]
            if cho2:
                may.uoc_ra[2] = uoc_nhom(nhom, cho2, lo_xin)[1]
                print(f"Bậc 2: {len(cho2)} dòng ({'khá chắc, ' if ng >= 2 else ''}lưng chừng hoặc lỗi định dạng) gửi lại cho model xịn.", flush=True)
                may.chay_bac(2, xin, cho2, lo_xin)
    except DungChay as e:
        dung = e
    except KeyboardInterrupt:
        dung = DungChay("bị ngắt tay (Ctrl+C). Kết quả đã làm được vẫn lưu; gõ lại đúng lệnh cũ để làm tiếp.")
    ghi_ket_qua(ra_csv, cot_goc, hang, td, a.hai_bac, ng)
    return tom_tat(a, may, td, van, muc, re, xin, dung, ra_csv)


def tom_tat(a, may, td, van, muc, re, xin, dung, ra_csv):
    ng = NGUONG[a.bac_hai_tu]
    kl = {i: ket_luan(td, i, a.hai_bac, ng) for i, _ in muc}
    n = len(muc)
    xong = sum(1 for k in kl.values() if k["nhan"])
    lung = sum(1 for k in kl.values() if k["can_doc_lai"] == 1 and k["nhan"])
    chua = n - xong
    tong = td.tong()
    ts = {"so_dong": n, "xong": xong, "can_doc_lai": lung, "chua_phan_loai": chua, "hai_bac": bool(a.hai_bac),
          "lan_chay_nay": {"goi_api": may.so_goi, "goi_loi": may.so_goi_loi, "dut": dict(may.dut),
                           "so_lan_dut": sum(may.dut.values()), "cho_giay": round(may.cho_tong, 2),
                           "lo_gac_lai": may.lo_gac_lai, "giay_chay": round(time.monotonic() - may.thoi_gian_bat_dau, 2)},
          "lo_con_hong": [{"bac": b, "dong": dong_gon(ids), "so_dong": len(ids), "ly_do": ld} for b, ids, ld in may.hong],
          "dung_vi": dung.ly_do if dung else "", "tong_usd": round(tong, 6), "tran_usd": a.tran_usd,
          "bac1": {"dong": sum(1 for i in van if i in td.kq[1]), "usd": round(td.usd[1], 6),
                   "token_vao": td.tok[1][0], "token_ra": td.tok[1][1]}}
    print("\n================ Tóm tắt ================")
    print(f"Xong {xong}/{n} dòng. Cần đọc lại (can_doc_lai = 1): {lung}. Chưa phân loại được: {chua}.")
    dem_nhan = Counter(k["nhan"] for k in kl.values() if k["nhan"])
    ts["theo_nhan"] = {ten: dem_nhan.get(ten, 0) for ten, _ in may.nhom}
    print("Số dòng theo nhãn (nhãn cuối cùng): " + ", ".join(f"{ten} {c}" for ten, c in ts["theo_nhan"].items()) + ".")
    print(f"Lần chạy này: gọi API {may.so_goi} lần, trong đó {may.so_goi_loi} lần lỗi. Số lần đứt (lỗi tạm): "
          f"{sum(may.dut.values())}" + (" (" + ", ".join(f"{k}: {v}" for k, v in sorted(may.dut.items())) + ")" if may.dut else "")
          + f". Tổng thời gian chờ: {may.cho_tong:.1f}s (trần {a.tran_cho:g}s). Lô gác lại rồi quay lại làm: {may.lo_gac_lai}.")
    if may.hong:
        print("Lô còn hỏng sau mọi vòng thử:")
        for b, ids, ld in may.hong:
            print(f"  - bậc {b}, dòng {dong_gon(ids)}: {ld}")
        print("  Chạy lại đúng lệnh cũ khi API ổn: chỉ các dòng này được làm tiếp.")
    else:
        print("Lô còn hỏng: không có.")
    if a.hai_bac:
        n2 = sum(1 for i in van if i in td.kq[2])
        len_bac2 = sum(1 for i in van if td.kq[1].get(i, ("", 3))[1] <= ng and i in td.kq[1])
        chua_qua = len_bac2 - n2
        dong_y = sum(1 for k in kl.values() if k["hai_model_dong_y"] == "co")
        khong = sum(1 for k in kl.values() if k["hai_model_dong_y"] == "khong")
        ts["bac_hai_tu"] = a.bac_hai_tu
        pb = Counter(k["do_chac_re"] for k in kl.values())
        phan_bo = {"chac": pb.get("chac", 0), "kha_chac": pb.get("kha_chac", 0), "luong_chung": pb.get("luong_chung", 0), "loi": pb.get("loi", 0)}
        ts["phan_bo_do_chac_model_re"] = phan_bo
        ts.update({"bac2": {"dong_len_bac": len_bac2, "dong_da_xong": n2, "dong_chua_qua": chua_qua, "usd": round(td.usd[2], 6),
                            "token_vao": td.tok[2][0], "token_ra": td.tok[2][1], "dong_y": dong_y, "khong_dong_y": khong}})
        print(f"Ngưỡng lên bậc hai (--bac-hai-tu): {a.bac_hai_tu} "
              f"({'dòng khá chắc, lưng chừng và lỗi định dạng' if ng >= 2 else 'dòng lưng chừng và lỗi định dạng'}).")
        print(f"Bậc 1 (model rẻ): {ts['bac1']['dong']} dòng, ~{td.usd[1]:.4f} USD.")
        print(f"Bậc 2 (model xịn): {len_bac2} dòng lên bậc hai ({100 * len_bac2 / n:.0f}% số dòng), {n2} dòng đã xong"
              + (f", {chua_qua} dòng chưa qua được bậc hai (giữ nhãn của model rẻ, can_doc_lai = 1)" if chua_qua else "")
              + f", ~{td.usd[2]:.4f} USD. Hai model đồng ý: {dong_y}, lệch nhau: {khong}.")
        print(f"Phân bố do_chac của model rẻ: chắc {phan_bo['chac']}, khá chắc {phan_bo['kha_chac']}, lưng chừng {phan_bo['luong_chung']}, lỗi/không trả {phan_bo['loi']}.")
        if len_bac2 == 0 and ts["bac1"]["dong"] > 0:
            canh = ("CHÚ Ý: model xịn CHƯA được dùng cho dòng nào, vì model rẻ không báo dòng nào dưới ngưỡng "
                    f"--bac-hai-tu {a.bac_hai_tu}. Kết quả trên hoàn toàn là của model rẻ; đừng hiểu là model xịn đã kiểm lại chỗ khó. "
                    + ("Có thể thử --bac-hai-tu kha_chac (gửi cả dòng khá chắc lên bậc hai)" + (f"; trong lần chạy này có {phan_bo['kha_chac']} dòng khá chắc." if phan_bo["kha_chac"] else ", nhưng lần chạy này cũng không có dòng khá chắc nào.")
                       if ng < 2 else "Đã dùng ngưỡng kha_chac mà vẫn không có dòng nào: model rẻ báo chắc ở mọi dòng, hai bậc không có tác dụng với model rẻ này."))
            ts["canh_bao_bac_hai"] = canh
            print(canh)
        elif 0 < len_bac2 < max(3, 0.05 * n) and ts["bac1"]["dong"] > 0:
            canh = (f"Lưu ý: chỉ {len_bac2}/{n} dòng ({100 * len_bac2 / n:.0f}%) lên bậc hai; model xịn gần như không được dùng, "
                    "phần lớn kết quả là của model rẻ." + (" Có thể thử --bac-hai-tu kha_chac." if ng < 2 else ""))
            ts["canh_bao_bac_hai"] = canh
            print(canh)
        print(f"Tổng ~{tong:.4f} USD (trần {a.tran_usd} USD).")
        if ts["bac1"]["dong"] == n and td.tok[1][0] > 0:
            full = xin.usd(td.tok[1][0], td.tok[1][1])
            ts["toan_bo_bang_xin_usd"] = round(full, 6)
            ts["do_di_usd"] = round(full - tong, 6)
            print(f"Nếu chạy toàn bộ {n} dòng bằng model xịn (lấy số token thật đo ở bậc 1, tính theo giá bạn khai): ~{full:.4f} USD. "
                  + (f"Hai bậc đỡ ~{full - tong:.4f} USD ({100 * (full - tong) / full:.0f}%)." if full > tong
                     else "Lần này hai bậc KHÔNG rẻ hơn."))
        else:
            print("Chưa tính được mức đỡ so với chạy toàn bộ bằng model xịn (bậc 1 chưa xong hết).")
    else:
        print(f"Chi phí thật ~{tong:.4f} USD (trần {a.tran_usd} USD).")
    canh_tok = []
    for b in (1, 2):
        thuc, uoc = may.tok_ra[b], may.uoc_ra[b]
        if uoc > 0 and thuc > 3 * uoc:
            bien = "AI_EXTRA_JSON" if b == 1 else "AI_EXTRA_JSON_XIN"
            canh_tok.append(f"bậc {b}: token ra thực tế {thuc} gấp {thuc / uoc:.1f} lần ước tính ({uoc:.0f})")
            print(f"CHÚ Ý bậc {b}: token ra thực tế {thuc} gấp {thuc / uoc:.1f} lần ước tính ({uoc:.0f}). Model có thể đang nghĩ "
                  f"(phần nghĩ tính vào token ra) nên tiền thật cao hơn ước tính; ước tính chỉ sát với model không nghĩ. "
                  f"Thử tắt phần nghĩ bằng {bien}, ví dụ {{\"reasoning_effort\":\"none\"}} với Ollama qua địa chỉ /v1/chat/completions "
                  f"(máy chủ khác thì xem tài liệu của máy chủ đó).")
    if canh_tok:
        ts["canh_bao_token_ra"] = canh_tok
    if dung:
        print(f"\nDỪNG GIỮA CHỪNG: {dung.ly_do}")
    if may.chan_doan:
        ts["chan_doan_het_token"] = {f"bac{b}": c for b, c in sorted(may.chan_doan.items())}
    p = Path(ra_csv)
    tt = p.with_suffix(".tom-tat.json")
    tt.write_text(json.dumps(ts, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nGhi {p}" + f" và {tt.name}")
    hoan_tat = (not dung) and chua == 0 and not may.hong and (not a.hai_bac or ts["bac2"]["dong_chua_qua"] == 0)
    return 0 if hoan_tat else (dung.ma if dung else 2)


def cmd_chay(a):
    cot, hang = L.doc_dong(a)
    ra = Path(a.ra or "ket-qua.csv")
    sys.exit(chay_mo_rong(a, hang, cot, str(ra), str(ra.with_suffix(".tiendo.jsonl"))))


def cmd_thu(a):
    cot, hang = L.doc_dong(a)
    random.seed(a.hat)
    if a.n > len(hang):
        print(f"Bộ dữ liệu chỉ có {len(hang)} dòng, ít hơn -n {a.n}: lấy hết {len(hang)} dòng để thử. "
              "Bộ nhỏ như vậy không cần bước thử mẫu: có thể chạy thẳng lệnh chay rồi bao_cao.py.")
    mau = sorted(random.sample(hang, min(a.n, len(hang))), key=lambda h: int(h["ma_dong"]))
    ra = Path(a.ra or "ket-qua-thu.csv")
    ma = chay_mo_rong(a, mau, cot, str(ra), None)
    tay = ra.with_name("mau-thu-gan-tay.csv")
    with open(tay, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ma_dong", a.cot, "nhan_tay"])
        for h in mau:
            w.writerow([h["ma_dong"], h.get(a.cot, ""), ""])
    print(f"\nBước tiếp: mở {tay}, TỰ gán nhãn vào cột nhan_tay (chưa nhìn kết quả máy), rồi chạy:\n"
          f"  python bao_cao.py --may {ra} --tay {tay} --ra bao-cao")
    sys.exit(ma)


def main():
    ap = argparse.ArgumentParser(description="Phân loại hàng loạt bằng AI, bản mở rộng: tự chạy tiếp khi đứt, hai bậc model",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="lenh", required=True)

    def chung(p, chay=True):
        p.add_argument("--vao", required=True, help="CSV (kèm --cot) hoặc TXT mỗi dòng một mục")
        p.add_argument("--cot", help="tên cột chứa văn bản cần phân loại (khi vào là CSV)")
        p.add_argument("--nhom", required=True, help="tệp nhãn (mỗi dòng 'nhãn' hoặc 'nhãn: mô tả') hoặc chuỗi 'a,b,c'")
        p.add_argument("--lo", type=int, default=20, help="số dòng mỗi lô gửi một lần (mặc định 20)")
        p.add_argument("--lo-xin", type=int, default=0, help="số dòng mỗi lô ở bậc hai (mặc định bằng --lo)")
        p.add_argument("--che-sdt", action="store_true", help="thay số điện thoại và email bằng [sdt] [email] trước khi gửi")
        p.add_argument("--tran-usd", type=float, default=1.0, help="trần chi phí USD gộp cả hai bậc (mặc định 1.0)")
        p.add_argument("--hai-bac", action="store_true",
                       help="chạy bằng model rẻ, chỉ dòng lưng chừng hoặc lỗi định dạng gửi lại model xịn (cần AI_MODEL_XIN...)")
        p.add_argument("--bac-hai-tu", choices=list(NGUONG), default="luong_chung",
                       help="ngưỡng lên bậc hai: luong_chung (mặc định: dòng lưng chừng và lỗi định dạng) hoặc kha_chac (thêm cả dòng khá chắc)")
        p.add_argument("--ty-le-lung-chung", type=float, default=0.2, help="giả định tỉ lệ dòng lên bậc hai khi ước tính (mặc định 0.2; tuỳ ngưỡng --bac-hai-tu)")
        p.add_argument("--ty-le-tu", help="tệp kết quả của lệnh thu: lấy tỉ lệ lưng chừng thật của mẫu thay cho giả định")
        p.add_argument("--thu-lai", type=int, default=5, help="số lần thử lại tối đa cho một lô trong một vòng khi API lỗi tạm (mặc định 5)")
        p.add_argument("--cho-dau", type=float, default=2.0, help="giây chờ lần thử lại đầu, sau đó gấp đôi mỗi lần (mặc định 2)")
        p.add_argument("--cho-toi-da", type=float, default=60.0, help="trần giây chờ mỗi lần theo bậc thang (mặc định 60); Retry-After lớn hơn vẫn được tôn trọng")
        p.add_argument("--tran-cho", type=float, default=900.0, help="trần TỔNG giây chờ cả lần chạy (mặc định 900); hết thì dừng, kết quả giữ nguyên")
        p.add_argument("--vong-lai", type=int, default=2, help="số vòng quay lại các lô đã gác (mặc định 2)")
        p.add_argument("--het-gio", type=float, default=120.0, help="giây chờ tối đa mỗi lần gọi (mặc định 120)")
        p.add_argument("--thu-lai-dinh-dang", type=int, default=2, help="số lần hỏi lại riêng các dòng model trả thiếu hoặc sai nhãn (mặc định 2)")

    p = sub.add_parser("uoc-tinh", help="ước số token và tiền (có thể cả hai bậc), không gọi API")
    chung(p)
    p.set_defaults(f=cmd_uoc_tinh)
    p = sub.add_parser("thu", help="chạy thử N dòng ngẫu nhiên")
    chung(p)
    p.add_argument("-n", type=int, default=30, help="số dòng thử (mặc định 30)")
    p.add_argument("--hat", type=int, default=7, help="hạt giống chọn ngẫu nhiên")
    p.add_argument("--ra", help="tệp kết quả thử (mặc định ket-qua-thu.csv)")
    p.set_defaults(f=cmd_thu)
    p = sub.add_parser("chay", help="chạy toàn bộ, tự thử lại khi đứt, chạy tiếp được nếu bị tắt máy")
    chung(p)
    p.add_argument("--ra", help="tệp kết quả (mặc định ket-qua.csv)")
    p.set_defaults(f=cmd_chay)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
