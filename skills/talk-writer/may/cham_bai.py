# -*- coding: utf-8 -*-
"""Bảng chấm bài nói trước khi giao. Đọc file kịch bản định dạng noidung.py (SECTIONS, khối say/stage/fill/game).

  python3 cham_bai.py <noidung.py> [--che-do thuyet-trinh|bai-giang] [--phut 60]

Mã thoát: 0 đạt, 2 có lỗi CỨNG (phải sửa trước khi giao). Cảnh báo MỀM chỉ để người soạn xem lại.
Nhịp nói tiếng Việt lấy 140 từ/phút.
Chỉ cần Python 3.10+ chuẩn, chạy được trên Windows, Mac, Linux."""
import sys
sys.dont_write_bytecode = True   # đặt trước mọi import: không để lại __pycache__
import argparse, importlib.util, re

# Windows: console mặc định không phải UTF-8, in tiếng Việt dễ lỗi. Ép UTF-8.
for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except Exception:
        pass
from collections import defaultdict
from pathlib import Path

WPM = 140
TUONG_TAC = re.compile(r"hỏi|giơ tay|mời|đếm|đoán|thực hành|bấm đồng hồ|chờ cả phòng|chờ:|gọi .*người|làm thử|đứng dậy|quay sang", re.I)


def nap(p):
    spec = importlib.util.spec_from_file_location("noidung_cham", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def phang(blocks, game=None):
    for b in blocks:
        if b[0] == "game":
            yield ("game_bat_dau", b[1], None)
            yield from phang(b[2], game=b[1])
        else:
            yield (b[0], b[1], b[2] if len(b) > 2 else None)


def so_tu(s): return len(re.findall(r"\w+", s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file"); ap.add_argument("--che-do", default="thuyet-trinh", choices=["thuyet-trinh", "bai-giang"])
    ap.add_argument("--phut", type=float, default=None, help="thời lượng mục tiêu cả bài (phút)")
    a = ap.parse_args()
    m = nap(a.file)
    S = m.SECTIONS
    cung, mem, ok = [], [], []
    nguong_tt = 8 if a.che_do == "bai-giang" else 10

    # 1. Thời lượng từng phần
    tong = 0.0
    dong = []
    for s in S:
        w = sum(so_tu(t) for k, x, t in phang(s["blocks"]) if k == "say")
        ph = w / WPM + s.get("extra", 0)
        tong += ph
        kh = s["t1"] - s["t0"]
        lech = ph - kh
        dong.append(f"  - {s['title']}: khung {kh:g}′, ước {ph:.1f}′ ({w} từ + {s.get('extra', 0):g}′ dừng/tương tác)")
        if abs(lech) > max(1.5, 0.25 * kh): mem.append(f"Thời lượng lệch ở “{s['title']}”: khung {kh:g}′ nhưng ước {ph:.1f}′.")
    muc = a.phut or (S[-1]["t1"] - S[0]["t0"])
    if tong > muc * 1.1: cung.append(f"Tổng ước {tong:.1f}′ vượt khung {muc:g}′ quá 10%.")
    else: ok.append(f"Thời lượng: ước {tong:.1f}′ / khung {muc:g}′.")

    # 2. Câu mở 30 giây đầu (~70 từ)
    dau, n = [], 0
    for k, x, t in phang(S[0]["blocks"]):
        if k == "say":
            dau.append(t); n += so_tu(t)
            if n >= 70: break
    mo = " ".join(dau)
    dau_hieu = [ten for ten, rx in [("câu hỏi", r"\?"), ("con số", r"\d|một|hai|ba|mười"), ("chuyện/thú nhận", r"chuyện|xấu hổ|thú thật|hồi đó|lần đó"),
                                    ("quà/bất ngờ", r"quà|bất ngờ|kết thúc"), ("đảo ngược", r"nhưng|ngược lại|không phải")] if re.search(rx, mo, re.I)]
    if len(dau_hieu) < 2: cung.append("Mở bài 30 giây đầu yếu (chưa có ≥2 dấu hiệu: câu hỏi, con số, chuyện, bất ngờ, đảo ngược). 70 từ đầu: " + mo[:220])
    else: ok.append("Mở bài 30 giây đầu có: " + ", ".join(dau_hieu) + ".")

    # 3. Khoảng cách giữa các lần tương tác
    moc = []
    for s in S:
        kh = s["t1"] - s["t0"]
        ds = list(phang(s["blocks"]))
        tw = sum(so_tu(t) for k, x, t in ds if k == "say") or 1
        acc = 0
        for k, x, t in ds:
            if k == "say": acc += so_tu(t)
            noi = x if k in ("stage", "game_bat_dau") else ""
            if k == "game_bat_dau" or (k == "stage" and TUONG_TAC.search(noi)):
                moc.append((s["t0"] + kh * acc / tw, (noi or "")[:60]))
    moc.sort()
    lo = []
    truoc = S[0]["t0"]
    for t, mo_ta in moc + [(S[-1]["t1"], "hết bài")]:
        if t - truoc > nguong_tt: lo.append(f"phút {truoc:.0f}→{t:.0f} ({t - truoc:.0f}′ không tương tác)")
        truoc = t
    if lo: (cung if a.che_do == "bai-giang" else mem).append(f"Quá {nguong_tt}′ không cho người nghe làm gì: " + "; ".join(lo))
    else: ok.append(f"Tương tác: {len(moc)} lần, không khoảng nào quá {nguong_tt}′.")

    # 4. Slide: ≤7 từ, mỗi slide được bật, không bật slide lạ
    keys = [k for s in S for (k, _, _) in s["slides"]]
    chu = {k: c for s in S for (k, c, _) in s["slides"]}
    bat = set()
    for s in S:
        for k, x, t in phang(s["blocks"]):
            if k == "stage": bat.update(re.findall(r"\{s:(\w+)\}", x))
    dai = [f"{k} ({so_tu(c)} từ: {c})" for k, c in chu.items() if so_tu(c) > 7]
    if dai: mem.append("Chữ slide quá 7 từ: " + "; ".join(dai))
    chua_bat = [k for k in keys if k not in bat]
    la = sorted(bat - set(keys))
    if chua_bat: cung.append("Slide có nhưng không lần nào bật trong lời dẫn: " + ", ".join(chua_bat))
    if la: cung.append("Lời dẫn bật slide không tồn tại: " + ", ".join(la))
    if len(keys) != len(set(keys)): cung.append("Trùng khoá slide.")
    if not (dai or chua_bat or la): ok.append(f"Slide: {len(keys)} slide, đều ≤7 từ và đều được bật.")

    # 5. Vòng mở - đóng: từ khoá của phần đầu xuất hiện lại ở phần cuối
    def chu_noi(s): return " ".join(t for k, x, t in phang(s["blocks"]) if k == "say").lower()
    RONG = {"anh", "chị", "cho", "các", "của", "này", "một", "hai", "những", "không", "được", "với", "người", "mình", "bạn", "hôm", "nay", "làm", "là", "và", "thì", "có", "để", "đã", "sẽ", "từng", "ai"}
    tu_dau = {w for w in re.findall(r"\w{2,}", " ".join(c for (_, c, _) in S[0]["slides"]).lower()) if w not in RONG}
    cuoi = chu_noi(S[-1])
    trung = sorted(w for w in tu_dau if w in cuoi)
    if not trung: mem.append("Chưa thấy đóng vòng: chữ trên slide phần đầu không quay lại ở phần cuối.")
    else: ok.append("Đóng vòng: phần cuối gọi lại " + ", ".join(trung[:6]) + ".")

    # 6. Câu chốt lặp lại (cụm 3–5 từ của câu 'hoc' xuất hiện ở ≥2 phần)
    cum = defaultdict(set)
    for i, s in enumerate(S):
        for k, x, t in phang(s["blocks"]):
            if k == "say" and x == "hoc":
                ws = re.findall(r"\w+", t.lower())
                for n in (3, 4):
                    for j in range(len(ws) - n + 1): cum[" ".join(ws[j:j + n])].add(i)
    lap = sorted({c for c, v in cum.items() if len(v) >= 2 and not re.fullmatch(r"(anh chị|mình|của|là|và|thì|có|không|một|cho|để|này|đó|nó)( \w+)*", c)}, key=len)[-6:]
    if not lap: mem.append("Chưa có câu chốt/khẩu quyết nào lặp lại ở ≥2 phần.")
    else: ok.append("Cụm lặp qua nhiều phần: " + " · ".join(lap))

    # 7. Kỹ thuật đã ghi
    it = [s["title"] for s in S if len(s.get("techs", [])) < 3]
    if it: mem.append("Phần ghi <3 kỹ thuật (cột techs): " + "; ".join(it))
    else: ok.append("Mỗi phần ghi ≥3 kỹ thuật.")

    # 8. Chỗ còn để trống cho người nói
    fill = [(s["title"], x[:90]) for s in S for k, x, t in phang(s["blocks"]) if k == "fill"]
    trong = [f"{a_}: {b_}" for a_, b_ in fill]
    for s in S:
        for k, x, t in phang(s["blocks"]):
            if k == "say" and re.search(r"\[[A-ZĐÀ-Ỹ ]{4,}", t): trong.append(f"{s['title']}: lời nói còn ngoặc vuông: {t[:80]}")

    # 9. Câu quá dài để nói
    dai_cau = []
    for s in S:
        for k, x, t in phang(s["blocks"]):
            if k == "say":
                for c in re.split(r"(?<=[.?!…])\s+", t):
                    if so_tu(c) > 32: dai_cau.append(c[:90] + "…")
    if dai_cau: mem.append(f"{len(dai_cau)} câu dài hơn 32 từ (khó nói một hơi): " + " | ".join(dai_cau[:4]))

    print(f"# Bảng chấm — chế độ {a.che_do}\n")
    print("Thời lượng từng phần:"); print("\n".join(dong)); print()
    for t in ok: print("ĐẠT  ", t)
    for t in mem: print("XEM  ", t)
    for t in cung: print("SỬA  ", t)
    if trong:
        print(f"\nChỗ người nói phải tự điền ({len(trong)}):")
        for t in trong: print("  -", t)
    print(f"\nKết quả: {'CHƯA ĐẠT' if cung else 'ĐẠT'} ({len(cung)} lỗi cứng, {len(mem)} cảnh báo)")
    sys.exit(2 if cung else 0)


if __name__ == "__main__":
    main()
