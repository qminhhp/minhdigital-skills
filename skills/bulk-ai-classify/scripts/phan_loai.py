#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phân loại hàng trăm, hàng nghìn dòng văn bản (bình luận, câu hỏi khách, từ khoá, câu cần kiểm luật)
bằng một model AI qua API: chia lô, ước tính chi phí TRƯỚC, có trần chi phí, thử mẫu so với tự làm,
đánh dấu ca lưng chừng để người đọc lại. Chỉ dùng thư viện chuẩn của Python.

Các lệnh:
  uoc-tinh   đếm dòng, ước số token và chi phí, KHÔNG gọi API
  thu        chạy thử N dòng ngẫu nhiên, ghi mau-thu.csv để bạn tự gán nhãn tay rồi so sánh
  so-sanh    so nhãn của máy với nhãn bạn gán tay trên cùng các dòng
  chay       chạy toàn bộ (có thể chạy tiếp nếu bị ngắt)

Cấu hình qua biến môi trường (khoá KHÔNG bao giờ đưa vào tham số dòng lệnh hay ghi ra tệp):
  AI_API_KEY             khoá API (bắt buộc cho thu / chay)
  AI_API_URL             địa chỉ API (bắt buộc cho thu / chay)
  AI_MODEL               tên model (bắt buộc cho thu / chay)
  AI_KIEU                openai (mặc định: kiểu chat/completions) hoặc anthropic (kiểu /v1/messages)
  AI_GIA_VAO_USD_1M      giá USD cho 1 triệu token đầu vào (bắt buộc để ước tính và canh trần chi phí)
  AI_GIA_RA_USD_1M       giá USD cho 1 triệu token đầu ra
  AI_EXTRA_JSON          JSON gộp thêm vào thân yêu cầu, ví dụ để tắt chế độ "nghĩ" nếu API hỗ trợ

Ví dụ:
  python phan_loai.py uoc-tinh --vao binh-luan.csv --cot binh_luan --nhom nhan.txt
  python phan_loai.py thu      --vao binh-luan.csv --cot binh_luan --nhom nhan.txt -n 30
  python phan_loai.py so-sanh  --may ket-qua-thu.csv --tay nhan-tay.csv
  python phan_loai.py chay     --vao binh-luan.csv --cot binh_luan --nhom nhan.txt --ra ket-qua.csv --tran-usd 2
"""
import argparse
import csv
import json
import os
import random
import re
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import time
import urllib.error
import urllib.request
from pathlib import Path

DO_CHAC = {3: "chac", 2: "kha_chac", 1: "luong_chung"}
SO_KY_TU_MOI_TOKEN = 3.0      # ước lượng thận trọng cho tiếng Việt (thật thường cao hơn một chút)
TOKEN_RA_MOI_DONG = 14        # {"id":12,"nhan":"hoi-gia","do_chac":3},
TOKEN_DAN_NHAP = 220          # phần hướng dẫn cố định mỗi lô


# ---------------------------------------------------------------- đọc đầu vào

def doc_nhom(a):
    """Trả list (nhãn, mô tả). Tệp --nhom: mỗi dòng 'nhãn' hoặc 'nhãn: mô tả'. Hoặc --nhom 'a,b,c'."""
    if not a.nhom:
        sys.exit("Thiếu --nhom (tệp danh sách nhãn hoặc chuỗi 'a,b,c').")
    p = Path(a.nhom)
    if p.exists():
        dong = [d.strip() for d in p.read_text(encoding="utf-8-sig").splitlines() if d.strip() and not d.startswith("#")]
    else:
        dong = [d.strip() for d in a.nhom.split(",") if d.strip()]
    nhom = []
    for d in dong:
        ten, _, mo_ta = d.partition(":")
        nhom.append((ten.strip(), mo_ta.strip()))
    if len(nhom) < 2:
        sys.exit("Cần ít nhất 2 nhãn.")
    if len({n for n, _ in nhom}) != len(nhom):
        sys.exit("Có nhãn trùng tên.")
    return nhom


def doc_dong(a):
    """Trả (tên cột, list dict) từ CSV hoặc TXT (mỗi dòng một mục)."""
    p = Path(a.vao)
    if not p.exists():
        sys.exit(f"Không thấy tệp: {p}")
    if p.suffix.lower() == ".csv":
        with open(p, encoding="utf-8-sig", newline="") as f:
            r = csv.DictReader(f)
            if not a.cot or a.cot not in (r.fieldnames or []):
                sys.exit(f"Cần --cot là tên một cột trong CSV. Các cột có: {r.fieldnames}")
            hang = list(r)
        cot = r.fieldnames
        noidung = [(h.get(a.cot) or "").strip() for h in hang]
    else:
        noidung = [d.strip() for d in p.read_text(encoding="utf-8-sig").splitlines() if d.strip()]
        cot = ["noi_dung"]
        hang = [{"noi_dung": t} for t in noidung]
        a.cot = "noi_dung"
    for i, h in enumerate(hang, 1):
        h["ma_dong"] = str(i)
    return cot, hang


SDT = re.compile(r"(?<!\d)(?:\+?84|0)[\s.\-]?\d(?:[\s.\-]?\d){8,9}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def che_thong_tin(t):
    """Thay số điện thoại và email bằng nhãn trước khi gửi đi."""
    return EMAIL.sub("[email]", SDT.sub("[sdt]", t))


# ---------------------------------------------------------------- lời nhắc

def dung_loi_nhac(nhom, lo):
    nhan = "\n".join(f"- {n}" + (f": {m}" if m else "") for n, m in nhom)
    he_thong = (
        "Bạn là bộ phân loại văn bản. Với mỗi mục được đánh số, chọn đúng MỘT nhãn trong danh sách cho phép "
        "và cho điểm độ chắc chắn: 3 = rất chắc, 2 = khá chắc, 1 = lưng chừng (mục nhập mơ hồ hoặc nằm giữa hai nhãn). "
        "Chỉ trả về một mảng JSON, không giải thích, dạng: "
        '[{"id": 1, "nhan": "<nhãn>", "do_chac": 3}, ...]. Phải có đủ mọi id được gửi.'
    )
    nguoi_dung = f"Các nhãn cho phép:\n{nhan}\n\nCác mục cần phân loại:\n" + "\n".join(
        f"{i}. {t.replace(chr(10), ' ')}" for i, t in lo)
    return he_thong, nguoi_dung


def uoc_tinh_lo(nhom, lo):
    he, nd = dung_loi_nhac(nhom, lo)
    vao = (len(he) + len(nd)) / SO_KY_TU_MOI_TOKEN + 20
    ra = TOKEN_RA_MOI_DONG * len(lo) + 10
    return vao, ra


# ---------------------------------------------------------------- gọi API

class Cau_hinh:
    def __init__(self, can_khoa=True):
        self.kieu = os.environ.get("AI_KIEU", "openai").strip().lower()
        self.url = os.environ.get("AI_API_URL", "").strip()
        self.model = os.environ.get("AI_MODEL", "").strip()
        self.khoa = os.environ.get("AI_API_KEY", "").strip()
        self.gia_vao = self._so("AI_GIA_VAO_USD_1M")
        self.gia_ra = self._so("AI_GIA_RA_USD_1M")
        try:
            self.them = json.loads(os.environ.get("AI_EXTRA_JSON", "") or "{}")
        except ValueError:
            sys.exit("AI_EXTRA_JSON không phải JSON hợp lệ.")
        if self.kieu not in ("openai", "anthropic"):
            sys.exit("AI_KIEU chỉ nhận openai hoặc anthropic.")
        if can_khoa:
            thieu = [k for k, v in (("AI_API_KEY", self.khoa), ("AI_API_URL", self.url), ("AI_MODEL", self.model)) if not v]
            if thieu:
                sys.exit("Thiếu biến môi trường: " + ", ".join(thieu) + ". Xem hướng dẫn đầu tệp hoặc SKILL.md.")
            if self.gia_vao is None or self.gia_ra is None:
                sys.exit("Thiếu AI_GIA_VAO_USD_1M và AI_GIA_RA_USD_1M. Cần giá để ước tính và canh trần chi phí "
                         "(xem bảng giá của nhà cung cấp, đơn vị USD cho 1 triệu token).")

    @staticmethod
    def _so(ten):
        v = os.environ.get(ten, "").strip()
        try:
            return float(v) if v else None
        except ValueError:
            sys.exit(f"{ten} phải là một số.")

    def usd(self, vao, ra):
        return (vao * (self.gia_vao or 0) + ra * (self.gia_ra or 0)) / 1e6


def goi_api(ch, he_thong, nguoi_dung, max_tokens):
    """Trả (văn bản trả lời, token vào, token ra). Ném lỗi nếu hỏng."""
    if ch.kieu == "anthropic":
        body = {"model": ch.model, "max_tokens": max_tokens, "system": he_thong,
                "messages": [{"role": "user", "content": nguoi_dung}]}
        head = {"x-api-key": ch.khoa, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    else:
        body = {"model": ch.model, "temperature": 0, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": he_thong}, {"role": "user", "content": nguoi_dung}]}
        head = {"Authorization": "Bearer " + ch.khoa, "content-type": "application/json"}
    body.update(ch.them)
    rq = urllib.request.Request(ch.url, data=json.dumps(body).encode("utf-8"), headers=head, method="POST")
    with urllib.request.urlopen(rq, timeout=120) as r:
        d = json.loads(r.read().decode("utf-8"))
    if ch.kieu == "anthropic":
        text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
        u = d.get("usage", {})
        return text, int(u.get("input_tokens", 0)), int(u.get("output_tokens", 0))
    text = d["choices"][0]["message"]["content"] or ""
    u = d.get("usage", {})
    return text, int(u.get("prompt_tokens", 0)), int(u.get("completion_tokens", 0))


def bo_json(text):
    i, j = text.find("["), text.rfind("]")
    if i < 0 or j <= i:
        raise ValueError("không thấy mảng JSON")
    return json.loads(text[i:j + 1])


def phan_loai_lo(ch, nhom, lo, tran):
    """Phân loại một lô [(id, text)]. Trả (kết quả {id: (nhan, do_chac)}, token vào, token ra, lỗi)."""
    hop_le = {n for n, _ in nhom}
    he, nd = dung_loi_nhac(nhom, lo)
    tong_vao = tong_ra = 0
    ket = {}
    loi = ""
    for lan in range(3):
        try:
            text, tv, tr = goi_api(ch, he, nd, max_tokens=TOKEN_RA_MOI_DONG * len(lo) + 200)
            tong_vao += tv
            tong_ra += tr
            for x in bo_json(text):
                i = int(x["id"])
                nhan = str(x.get("nhan", "")).strip()
                dc = int(x.get("do_chac", 1)) if str(x.get("do_chac", "1")).isdigit() else 1
                if nhan in hop_le:
                    ket[i] = (nhan, min(max(dc, 1), 3))
            if all(i in ket for i, _ in lo):
                return ket, tong_vao, tong_ra, ""
            loi = "thiếu mục hoặc nhãn không hợp lệ"
        except urllib.error.HTTPError as e:
            loi = f"HTTP {e.code}"
            if e.code in (401, 403):
                break           # sai khoá hoặc không có quyền, thử lại vô ích
        except Exception as e:
            loi = type(e).__name__
        if tran and ch.usd(tong_vao, tong_ra) > tran:
            break
        time.sleep(2 ** lan)
    return ket, tong_vao, tong_ra, loi


# ---------------------------------------------------------------- các lệnh

def chia_lo(hang, cot, kich_thuoc, che):
    muc = []
    for h in hang:
        t = (h.get(cot) or "").strip()
        muc.append((int(h["ma_dong"]), che_thong_tin(t) if che else t))
    return [muc[i:i + kich_thuoc] for i in range(0, len(muc), kich_thuoc)]


def in_uoc_tinh(ch, nhom, lo_list, ten=""):
    vao = ra = 0.0
    for lo in lo_list:
        v, r = uoc_tinh_lo(nhom, lo)
        vao += v
        ra += r
    so_dong = sum(len(lo) for lo in lo_list)
    print(f"{ten}{so_dong} dòng, {len(lo_list)} lô. Ước tính (thận trọng): vào ~{vao:,.0f} token, ra ~{ra:,.0f} token.")
    usd = None
    if ch.gia_vao is not None and ch.gia_ra is not None:
        usd = ch.usd(vao, ra)
        print(f"Chi phí ước tính: ~{usd:.4f} USD (theo giá bạn khai trong AI_GIA_VAO_USD_1M / AI_GIA_RA_USD_1M).")
    else:
        print("Chưa có AI_GIA_VAO_USD_1M và AI_GIA_RA_USD_1M nên chưa quy ra tiền.")
    return usd


def cmd_uoc_tinh(a):
    nhom = doc_nhom(a)
    _, hang = doc_dong(a)
    in_uoc_tinh(Cau_hinh(can_khoa=False), nhom, chia_lo(hang, a.cot, a.lo, a.che_sdt))


def ghi_ket_qua(duong, cot_goc, hang, kq):
    cot = list(cot_goc) + ["ma_dong", "nhan", "do_chac", "can_doc_lai"]
    with open(duong, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
        w.writeheader()
        for h in hang:
            i = int(h["ma_dong"])
            nhan, dc = kq.get(i, ("", 0))
            h = dict(h, nhan=nhan, do_chac=DO_CHAC.get(dc, "loi"), can_doc_lai=1 if dc <= 1 else 0)
            w.writerow(h)


def chay_chung(a, hang, cot_goc, ra_csv, tiendo):
    ch = Cau_hinh()
    nhom = doc_nhom(a)
    lo_list = chia_lo(hang, a.cot, a.lo, a.che_sdt)
    usd = in_uoc_tinh(ch, nhom, lo_list)
    if usd is not None and usd > a.tran_usd:
        sys.exit(f"DỪNG: ước tính {usd:.4f} USD vượt trần {a.tran_usd} USD. Giảm số dòng, đổi model rẻ hơn, hoặc nâng --tran-usd có chủ ý.")
    kq = {}
    da_tieu = 0.0
    if tiendo and Path(tiendo).exists():
        for d in Path(tiendo).read_text(encoding="utf-8").splitlines():
            try:
                x = json.loads(d)
                kq[int(x["id"])] = (x["nhan"], int(x["do_chac"]))
                da_tieu = max(da_tieu, float(x.get("tong_usd", 0)))
            except (ValueError, KeyError):
                pass
        print(f"Chạy tiếp: đã có {len(kq)} dòng từ lần trước.")
    for n, lo in enumerate(lo_list, 1):
        con = [m for m in lo if m[0] not in kq]
        if not con:
            continue
        k, tv, tr, loi = phan_loai_lo(ch, nhom, con, a.tran_usd - da_tieu)
        da_tieu += ch.usd(tv, tr)
        kq.update(k)
        if tiendo and k:
            with open(tiendo, "a", encoding="utf-8") as f:
                for i, (nhan, dc) in k.items():
                    f.write(json.dumps({"id": i, "nhan": nhan, "do_chac": dc, "tong_usd": round(da_tieu, 6)}, ensure_ascii=False) + "\n")
        print(f"[lô {n}/{len(lo_list)}] {len(k)}/{len(con)} dòng"
              + (f", lỗi: {loi}" if loi else "") + f", đã tiêu ~{da_tieu:.4f} USD", flush=True)
        if da_tieu > a.tran_usd:
            print(f"DỪNG: chi phí thật đã vượt trần {a.tran_usd} USD. Kết quả đã làm được vẫn được lưu.")
            break
    ghi_ket_qua(ra_csv, cot_goc, hang, kq)
    xong = sum(1 for h in hang if int(h["ma_dong"]) in kq)
    lung = sum(1 for h in hang if kq.get(int(h["ma_dong"]), ("", 0))[1] == 1)
    thieu = len(hang) - xong
    print(f"\nXong {xong}/{len(hang)} dòng. Lưng chừng cần đọc lại: {lung}. Chưa phân loại được: {thieu}. Chi phí thật ~{da_tieu:.4f} USD.")
    print("Ghi", ra_csv)
    return xong


def cmd_thu(a):
    cot, hang = doc_dong(a)
    random.seed(a.hat)
    mau = sorted(random.sample(hang, min(a.n, len(hang))), key=lambda h: int(h["ma_dong"]))
    ra = Path(a.ra or "ket-qua-thu.csv")
    chay_chung(a, mau, cot, str(ra), None)
    tay = ra.with_name("mau-thu-gan-tay.csv")
    with open(tay, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ma_dong", a.cot, "nhan_tay"])
        for h in mau:
            w.writerow([h["ma_dong"], h.get(a.cot, ""), ""])
    print(f"\nBước tiếp: mở {tay}, TỰ gán nhãn vào cột nhan_tay (chưa nhìn kết quả máy), rồi chạy:\n"
          f"  python phan_loai.py so-sanh --may {ra} --tay {tay}")


def cmd_so_sanh(a):
    def doc(p, cot):
        with open(p, encoding="utf-8-sig", newline="") as f:
            return {r["ma_dong"]: r for r in csv.DictReader(f)}
    may, tay = doc(a.may, "nhan"), doc(a.tay, "nhan_tay")
    chung = [i for i in tay if i in may and (tay[i].get("nhan_tay") or "").strip() and may[i].get("nhan")]
    if not chung:
        sys.exit("Không có dòng nào có cả nhãn máy và nhãn tay (cột nhan_tay còn trống?).")
    khop = [i for i in chung if tay[i]["nhan_tay"].strip() == may[i]["nhan"].strip()]
    print(f"So {len(chung)} dòng: trùng {len(khop)} ({100 * len(khop) / len(chung):.0f}%).")
    chac = [i for i in chung if may[i].get("can_doc_lai") != "1"]
    if chac and len(chac) != len(chung):
        kc = [i for i in chac if i in khop]
        print(f"Riêng các dòng máy báo chắc ({len(chac)} dòng): trùng {len(kc)} ({100 * len(kc) / len(chac):.0f}%).")
    lech = [i for i in chung if i not in khop]
    if lech:
        print("\nCác dòng lệch (mã dòng | máy | tay | lưng chừng?):")
        for i in lech[:40]:
            print(f"  {i} | {may[i]['nhan']} | {tay[i]['nhan_tay']} | {'có' if may[i].get('can_doc_lai') == '1' else 'không'}")
    print("\nGợi ý: trùng dưới ~85% thì sửa mô tả nhãn trong --nhom (thêm ví dụ, ranh giới) rồi thử lại mẫu mới trước khi chạy cả bộ.")


def cmd_chay(a):
    cot, hang = doc_dong(a)
    ra = Path(a.ra or "ket-qua.csv")
    chay_chung(a, hang, cot, str(ra), str(ra.with_suffix(".tiendo.jsonl")))


def main():
    ap = argparse.ArgumentParser(description="Phân loại hàng loạt bằng AI: ước tính trước, có trần chi phí, thử mẫu",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="lenh", required=True)

    def chung(p):
        p.add_argument("--vao", required=True, help="CSV (kèm --cot) hoặc TXT mỗi dòng một mục")
        p.add_argument("--cot", help="tên cột chứa văn bản cần phân loại (khi vào là CSV)")
        p.add_argument("--nhom", required=True, help="tệp nhãn (mỗi dòng 'nhãn' hoặc 'nhãn: mô tả') hoặc chuỗi 'a,b,c'")
        p.add_argument("--lo", type=int, default=20, help="số dòng mỗi lô gửi một lần (mặc định 20)")
        p.add_argument("--che-sdt", action="store_true", help="thay số điện thoại và email bằng [sdt] [email] trước khi gửi")
        p.add_argument("--tran-usd", type=float, default=1.0, help="trần chi phí USD (mặc định 1.0); ước tính vượt trần thì không chạy")

    p = sub.add_parser("uoc-tinh", help="ước số token và chi phí, không gọi API")
    chung(p)
    p.set_defaults(f=cmd_uoc_tinh)
    p = sub.add_parser("thu", help="chạy thử N dòng ngẫu nhiên")
    chung(p)
    p.add_argument("-n", type=int, default=30, help="số dòng thử (mặc định 30)")
    p.add_argument("--hat", type=int, default=7, help="hạt giống chọn ngẫu nhiên")
    p.add_argument("--ra", help="tệp kết quả thử (mặc định ket-qua-thu.csv)")
    p.set_defaults(f=cmd_thu)
    p = sub.add_parser("chay", help="chạy toàn bộ, chạy tiếp được nếu bị ngắt")
    chung(p)
    p.add_argument("--ra", help="tệp kết quả (mặc định ket-qua.csv)")
    p.set_defaults(f=cmd_chay)
    p = sub.add_parser("so-sanh", help="so nhãn máy với nhãn gán tay")
    p.add_argument("--may", required=True, help="CSV kết quả của lệnh thu")
    p.add_argument("--tay", required=True, help="CSV có cột ma_dong và nhan_tay")
    p.set_defaults(f=cmd_so_sanh)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
