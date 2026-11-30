#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Xuất kế hoạch bài từ bảng nhóm đã gộp biến thể (nhom.csv) và ý định, bằng LUẬT cố định, không dùng AI.

    python ke_hoach_bai.py nhom.csv --ra-thu-muc ke-hoach [--luat luat-uu-tien.json] [--y-dinh y-dinh.json]

LUẬT (ghi đúng như máy làm, đổi được bằng --luat):
  1. Bỏ nhóm có tổng lượt tìm dưới --toi-thieu-luot (mặc định 1, tức bỏ nhóm 0 lượt).
  2. Gom bài: nhóm A là "từ phụ" của nhóm B khi (a) cùng ý định, (b) cụm từ khoá bỏ dấu của B nằm trọn, theo ranh giới từ,
     trong cụm của A, (c) B có từ 2 từ trở lên (toi_thieu_tu_chinh). Có nhiều B thì lấy B dài nhất, hoà thì lượt tìm cao hơn.
     Chuỗi A -> B -> C thì gom hết về C. Từ khoá chính của bài là nhóm gốc; mọi nhóm vào đúng một bài.
  3. Tổng lượt tìm của bài = tổng lượt tìm khử trùng của các nhóm trong bài.
  4. Điểm = tổng lượt tìm x hệ số ý định (he_so_y_dinh). Xếp điểm giảm dần; hoà thì tổng lượt tìm lớn hơn trước,
     hoà nữa thì theo chữ cái từ khoá chính bỏ dấu. Thứ tự ưu tiên = số thứ tự sau khi xếp.
  5. Loại bài gợi ý lấy theo ý định (loai_bai). Ý định chưa nhận ra thì ghi rõ cần người chọn.
Máy không viết tiêu đề bài. Tiêu đề và nội dung do người dùng hoặc trợ lý AI của họ viết sau.
Mã thoát: 0 xong; 1 có lỗi dữ liệu (cột lạ, số không đọc được)."""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import argparse
import csv
import json
import re
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_rong_chung as PC  # noqa: E402

LUAT_MAC_DINH = {
    "he_so_y_dinh": {"mua-ngay": 1.5, "so-sanh-danh-gia": 1.2, "tim-hieu": 1.0, "khac": 0.6, "_mac_dinh": 1.0},
    "loai_bai": {
        "mua-ngay": "Trang danh mục hoặc trang sản phẩm (có giá, nút mua, liên hệ)",
        "so-sanh-danh-gia": "Bài so sánh, top danh sách hoặc bài đánh giá",
        "tim-hieu": "Bài hướng dẫn hoặc bài giải thích",
        "khac": "Chưa rõ ý định: người xem lại từ khoá rồi chọn loại bài",
        "_mac_dinh": "Nhãn ý định chưa có trong luật loai_bai: người chọn loại bài"},
    "toi_thieu_tu_chinh": 2,
    "toi_da_tu_phu_hien": 8,
    "cum_lon_tu": 20,
}
COT_RA = ["thu_tu_uu_tien", "ma_bai", "nhom", "tu_khoa_chinh", "tu_phu", "so_tu_phu", "tong_luot_tim", "y_dinh",
          "loai_bai_goi_y", "diem_uu_tien", "cach_go_khac_cua_tu_chinh", "so_nhom_gop", "ghi_chu"]


def doc_luat(duong):
    luat = json.loads(json.dumps(LUAT_MAC_DINH))
    if duong:
        try:
            d = json.loads(Path(duong).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as e:
            sys.exit(f"Không đọc được tệp luật {duong}: {e}")
        for k, v in d.items():
            if k not in luat:
                sys.exit(f"Tệp luật có khoá lạ '{k}'. Khoá hợp lệ: {', '.join(luat)}")
            if isinstance(luat[k], dict):
                if not isinstance(v, dict):
                    sys.exit(f"Luật '{k}' phải là một đối tượng JSON.")
                luat[k].update(v)
            else:
                luat[k] = v
        for k, v in luat["he_so_y_dinh"].items():
            if not isinstance(v, (int, float)) or v < 0:
                sys.exit(f"Hệ số ý định '{k}' phải là số không âm.")
    return luat


def chuan_cot(t):
    return PC.bo_dau(t).replace("_", " ")


def tim_cot(tieu_de, chi_dinh, dung_ten):
    """Trả tên cột thật trong tệp. chi_dinh do người dùng nêu (không phân biệt hoa thường, dấu); dung_ten là các tên mặc định."""
    map_ten = {chuan_cot(c): c for c in tieu_de}
    if chi_dinh:
        k = chuan_cot(chi_dinh)
        if k not in map_ten:
            sys.exit(f"Không thấy cột '{chi_dinh}' trong tệp. Các cột có: {tieu_de}")
        return map_ten[k]
    for t in dung_ten:
        if chuan_cot(t) in map_ten:
            return map_ten[chuan_cot(t)]
    return None


def doc_nhom(duong, a):
    p = Path(duong)
    if not p.is_file():
        sys.exit(f"Không thấy tệp: {p}")
    van_ban = PC.GOP.doc_van_ban(p)
    import io
    dau = "\t" if van_ban.split("\n", 1)[0].count("\t") > van_ban.split("\n", 1)[0].count(",") else ","
    r = csv.DictReader(io.StringIO(van_ban), delimiter=dau)
    tieu_de = [c for c in (r.fieldnames or [])]
    if not tieu_de:
        sys.exit(f"Tệp {p.name} trống.")
    c_tu = tim_cot(tieu_de, a.cot_tu, ["dai_dien"])
    c_luot = tim_cot(tieu_de, a.cot_luot, ["luot_tim_khu_trung"])
    thu_cong = bool(a.cot_tu or a.cot_luot)
    if c_tu is None and not a.cot_tu and tim_cot(tieu_de, None, ["tu_khoa", "keyword"]):
        sys.exit(f"Tệp {p.name} là danh sách từ khoá thô (có cột tu_khoa), chưa gộp biến thể. Gộp trước bằng:\n  "
                 + PC.ghep_lenh(Path(__file__).with_name("gop_bien_the.py"), [str(p.resolve()), "--ra", "nhom.csv", "--y-dinh",
                                                                               str(PC.Y_DINH_MAC_DINH)])
                 + "\nHoặc nêu rõ --cot-tu và --cot-luot nếu mỗi dòng của tệp ĐÃ là một nhóm đã gộp.")
    if c_tu is None or c_luot is None:
        sys.exit(f"Không xác định được cột từ khoá / lượt tìm trong {p.name}. Các cột có: {tieu_de}.\n"
                 "Tệp phải là nhom.csv do gop_bien_the.py hoặc kwp_lo.py ghi (cột dai_dien, luot_tim_khu_trung), "
                 "hoặc chỉ cột bằng --cot-tu và --cot-luot (mỗi dòng coi là một nhóm đã gộp).")
    c_y = tim_cot(tieu_de, a.cot_y_dinh, ["y_dinh"])
    c_bt = tim_cot(tieu_de, a.cot_bien_the, ["cac_bien_the"])
    c_ma = tim_cot(tieu_de, a.cot_ma, ["nhom"])
    c_dau = tim_cot(tieu_de, None, ["nhieu_dang_co_dau"])
    ra, loi = [], []
    for so_dong, row in enumerate(r, 2):
        tu = PC.chuan_tu(row.get(c_tu) or "")
        if not tu:
            continue
        txt = (row.get(c_luot) or "").strip()
        luot, khoang = PC.GOP.so_luot(txt)
        if khoang or luot is None or (txt and not re.search(r"\d", txt)):
            loi.append((so_dong, tu, txt))
            continue
        bt = [x.strip() for x in (row.get(c_bt) or "").split("|") if x.strip()] if c_bt else []
        ra.append({"ma": (row.get(c_ma) or str(len(ra) + 1)).strip() if c_ma else str(len(ra) + 1), "tu": tu, "luot": luot,
                   "y": (row.get(c_y) or "").strip() if c_y else None, "bien_the": bt,
                   "nhieu_dau": (row.get(c_dau) or "").strip() == "1" if c_dau else False})
    return ra, loi, thu_cong


def gom_bai(nhom, toi_thieu_tu):
    """Trả parent[i] (chỉ số nhóm cha trực tiếp hoặc None). Cha luôn ngắn hơn con theo số từ, nên không có vòng."""
    khoa = [tuple(PC.bo_dau(g["tu"]).split()) for g in nhom]
    chi = {}
    for i, k in enumerate(khoa):
        if k not in chi or nhom[i]["luot"] > nhom[chi[k]]["luot"]:
            chi[k] = i
    cha = [None] * len(nhom)
    for i, k in enumerate(khoa):
        n = len(k)
        for do_dai in range(n - 1, toi_thieu_tu - 1, -1):
            ung = []
            for vt in range(0, n - do_dai + 1):
                j = chi.get(k[vt:vt + do_dai])
                if j is not None and j != i and nhom[j]["y"] == nhom[i]["y"]:
                    ung.append((nhom[j]["luot"], -vt, j))
            if ung:
                cha[i] = max(ung)[2]
                break
    return cha


def lap_ke_hoach(nhom, luat):
    cha = gom_bai(nhom, int(luat["toi_thieu_tu_chinh"]))

    def goc(i, nho={}):
        d = i
        while cha[d] is not None:
            d = cha[d]
        return d
    bai = {}
    for i in range(len(nhom)):
        bai.setdefault(goc(i), []).append(i)
    ra = []
    he_so = luat["he_so_y_dinh"]
    for g, ds in bai.items():
        con = sorted((i for i in ds if i != g), key=lambda i: (-nhom[i]["luot"], PC.bo_dau(nhom[i]["tu"])))
        tong = sum(nhom[i]["luot"] for i in ds)
        y = nhom[g]["y"]
        hs = he_so.get(y, he_so.get("_mac_dinh", 1.0))
        loai = luat["loai_bai"].get(y) or luat["loai_bai"].get("_mac_dinh", "")
        ghi = []
        if len(con) >= int(luat["cum_lon_tu"]):
            ghi.append(f"cụm lớn ({len(con)} từ phụ): nên tách thành vài bài")
        if any(nhom[i]["nhieu_dau"] for i in ds):
            ghi.append("có nhóm nhiều dạng có dấu: thường là gõ sai dấu của cùng một từ, đôi khi là hai từ khác nghĩa bị gộp; xem lại trước khi viết bài")
        if y not in luat["he_so_y_dinh"]:
            ghi.append(f"nhãn ý định '{y}' chưa có trong he_so_y_dinh, dùng hệ số _mac_dinh")
        khac = [x for x in nhom[g]["bien_the"] if x != nhom[g]["tu"]][:5]
        ra.append({"g": g, "con": con, "tong": tong, "y": y, "hs": hs, "diem": round(tong * hs, 1), "loai": loai,
                   "khac": khac, "ghi": ghi})
    ra.sort(key=lambda b: (-b["diem"], -b["tong"], PC.bo_dau(nhom[b["g"]]["tu"])))
    return ra


def doc_thieu_lo(duong_nhom):
    """Nếu nhom.csv do đường tải tay ghi khi còn thiếu lô (--cho-phep-thieu), tom-tat.json cạnh nó nêu lô nào thiếu. Trả dict hoặc None."""
    d = PC.doc_json(Path(duong_nhom).resolve().parent / "tom-tat.json")
    if isinstance(d, dict) and d.get("lo_thieu"):
        return {"lo": d["lo_thieu"], "so_tu": int(d.get("so_tu_thieu", 0)), "tep": d.get("tep_lo_thieu", [])}
    return None


def cau_thieu(t):
    return (f"kế hoạch này còn thiếu {PC.so(t['so_tu'])} từ của lô {', '.join(map(str, t['lo']))} ({', '.join(t['tep'])}) "
            "chưa có lượt tìm: các từ đó không nằm trong bài nào")


def viet_md(duong, ra, nhom, luat, tk, a, thieu=None):
    he = ", ".join(f"{k} x{v}" for k, v in luat["he_so_y_dinh"].items() if k != "_mac_dinh")
    dong = ["# Kế hoạch bài từ khoá", "",
            f"Máy xếp theo luật cố định, không dùng AI. {PC.so(tk['so_bai'])} bài từ {PC.so(tk['so_nhom_dung'])} nhóm từ khoá "
            f"(tổng lượt tìm mỗi tháng trong kế hoạch: {PC.so(tk['tong_ke_hoach'])}).", "",
            *(["**CẢNH BÁO: " + cau_thieu(thieu) + ".**", ""] if thieu else []),
            *([PC.dong_nhieu_dau(tk["so_nhieu_dau"]), ""] if tk["so_nhieu_dau"] else []),
            "## Luật xếp ưu tiên", "",
            f"1. Bỏ nhóm dưới {a.toi_thieu_luot} lượt tìm (đã bỏ {PC.so(tk['so_nhom_bo'])} nhóm, tổng {PC.so(tk['tong_bo'])} lượt).",
            f"2. Gom bài: nhóm A thành từ phụ của nhóm B khi cùng ý định và cụm từ của B (từ {luat['toi_thieu_tu_chinh']} từ trở lên, bỏ dấu) "
            "nằm trọn trong cụm từ của A. Từ khoá chính của bài là nhóm gốc.",
            "3. Tổng lượt tìm của bài = cộng lượt tìm khử trùng của mọi nhóm trong bài.",
            f"4. Điểm = tổng lượt tìm x hệ số ý định ({he}). Điểm lớn đứng trước; hoà thì tổng lượt tìm lớn hơn, rồi theo chữ cái.",
            "5. Loại bài gợi ý chọn theo ý định. Lượt tìm là số ước lượng của Google, không phải đảm bảo lượng truy cập.", "",
            "## 30 bài đứng đầu", "",
            "| Thứ tự | Từ khoá chính | Từ phụ | Tổng lượt tìm | Ý định | Loại bài gợi ý | Điểm |", "|---|---|---|---|---|---|---|"]
    for stt, b in enumerate(ra[:30], 1):
        phu = "; ".join(nhom[i]["tu"] for i in b["con"][:3]) + (" ..." if len(b["con"]) > 3 else "")
        dong.append(f"| {stt} | {nhom[b['g']]['tu']} | {phu or '-'} | {PC.so(b['tong'])} | {b['y']} | {b['loai']} | {b['diem']:g} |")
    dong += ["", "Bảng đầy đủ nằm ở `ke-hoach-bai.csv`; mỗi nhóm thuộc bài nào nằm ở `ke-hoach-chi-tiet.csv`.", ""]
    PC.ghi_nguyen_tu(duong, "\n".join(dong), ma="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Xuất kế hoạch bài từ nhom.csv bằng luật cố định (không AI)")
    ap.add_argument("vao", help="nhom.csv (từ gop_bien_the.py hoặc kwp_lo.py hoặc lo_thu_cong.py)")
    ap.add_argument("--ra-thu-muc", default="ke-hoach")
    ap.add_argument("--luat", help="JSON luật (xem mau/luat-uu-tien.json); không có thì dùng luật mặc định")
    ap.add_argument("--y-dinh", help="JSON quy tắc ý định để phân loại lại theo từ khoá chính (không có thì dùng cột y_dinh của tệp)")
    ap.add_argument("--toi-thieu-luot", type=int, default=1, help="bỏ nhóm dưới số lượt này (mặc định 1)")
    ap.add_argument("--khong-gom", action="store_true", help="mỗi nhóm một bài, không gom từ phụ")
    ap.add_argument("--cot-tu")
    ap.add_argument("--cot-luot")
    ap.add_argument("--cot-y-dinh")
    ap.add_argument("--cot-bien-the")
    ap.add_argument("--cot-ma")
    a = ap.parse_args()
    t0 = time.time()
    luat = doc_luat(a.luat)
    if a.khong_gom:
        luat["toi_thieu_tu_chinh"] = 10 ** 6
    nhom, loi, thu_cong = doc_nhom(a.vao, a)
    thieu = doc_thieu_lo(a.vao)
    quy_tac = None
    if a.y_dinh:
        quy_tac = PC.GOP.tai_y_dinh(a.y_dinh)
    elif any(g["y"] is None or g["y"] == "" for g in nhom):
        quy_tac = PC.GOP.tai_y_dinh(str(PC.Y_DINH_MAC_DINH))
        print(f"Tệp chưa có ý định cho mọi nhóm: dùng quy tắc mặc định {PC.Y_DINH_MAC_DINH.name} trên từ khoá chính (có dấu).")
    for g in nhom:
        if quy_tac is not None and (a.y_dinh or not g["y"]):
            g["y"] = PC.GOP.y_dinh_cua(g["tu"], quy_tac)
        g["y"] = g["y"] or "khac"
    giu = [g for g in nhom if g["luot"] >= a.toi_thieu_luot]
    bo = [g for g in nhom if g["luot"] < a.toi_thieu_luot]
    ra = lap_ke_hoach(giu, luat)
    tong_nhom_giu = sum(g["luot"] for g in giu)
    tong_ke_hoach = sum(b["tong"] for b in ra)
    so_nhom_trong_bai = sum(1 + len(b["con"]) for b in ra)
    kiem_ok = tong_ke_hoach == tong_nhom_giu and so_nhom_trong_bai == len(giu)
    tm = Path(a.ra_thu_muc)
    tm.mkdir(parents=True, exist_ok=True)
    bo_hien = int(luat["toi_da_tu_phu_hien"])
    hang, ct = [], []
    for stt, b in enumerate(ra, 1):
        g = giu[b["g"]]
        hang.append({"thu_tu_uu_tien": stt, "ma_bai": f"B{stt:04d}", "nhom": g["ma"], "tu_khoa_chinh": g["tu"],
                     "tu_phu": " | ".join(giu[i]["tu"] for i in b["con"][:bo_hien]) + (f" | (+{len(b['con']) - bo_hien} từ nữa)" if len(b["con"]) > bo_hien else ""),
                     "so_tu_phu": len(b["con"]), "tong_luot_tim": b["tong"], "y_dinh": b["y"], "loai_bai_goi_y": b["loai"],
                     "diem_uu_tien": f"{b['diem']:g}", "cach_go_khac_cua_tu_chinh": " | ".join(b["khac"]), "so_nhom_gop": 1 + len(b["con"]),
                     "ghi_chu": "; ".join(b["ghi"])})
        for i in [b["g"]] + b["con"]:
            ct.append({"ma_bai": f"B{stt:04d}", "vai_tro": "chinh" if i == b["g"] else "phu", "nhom": giu[i]["ma"],
                       "tu_khoa": giu[i]["tu"], "luot_tim_khu_trung": giu[i]["luot"], "y_dinh": giu[i]["y"]})
    for g in bo:
        ct.append({"ma_bai": "", "vai_tro": "bo", "nhom": g["ma"], "tu_khoa": g["tu"], "luot_tim_khu_trung": g["luot"], "y_dinh": g["y"]})
    PC.ghi_csv_utf8(tm / "ke-hoach-bai.csv", COT_RA, hang)
    PC.ghi_csv_utf8(tm / "ke-hoach-chi-tiet.csv", ["ma_bai", "vai_tro", "nhom", "tu_khoa", "luot_tim_khu_trung", "y_dinh"], ct)
    tk = {"so_bai": len(ra), "so_nhom_dung": len(giu), "so_nhom_bo": len(bo), "tong_bo": sum(g["luot"] for g in bo),
          "tong_ke_hoach": tong_ke_hoach, "so_nhieu_dau": sum(1 for g in giu if g["nhieu_dau"])}
    viet_md(tm / "ke-hoach-bai.md", ra, giu, luat, tk, a, thieu)
    theo = {}
    for b in ra:
        d = theo.setdefault(b["y"], [0, 0])
        d[0] += 1
        d[1] += b["tong"]
    dong = [f"Nhóm đưa vào: {PC.so(len(nhom))}; bỏ {PC.so(len(bo))} nhóm dưới {a.toi_thieu_luot} lượt (tổng {PC.so(tk['tong_bo'])} lượt).",
            f"Kế hoạch: {PC.so(len(ra))} bài từ {PC.so(len(giu))} nhóm; tổng lượt tìm mỗi tháng trong kế hoạch {PC.so(tong_ke_hoach)}.",
            "Theo ý định: " + ", ".join(f"{k}: {n} bài, {PC.so(t)} lượt" for k, (n, t) in sorted(theo.items(), key=lambda kv: -kv[1][1]))]
    for stt, b in enumerate(ra[:5], 1):
        dong.append(f"  {stt}. {giu[b['g']]['tu']} ({b['y']}): {PC.so(b['tong'])} lượt, {len(b['con'])} từ phụ, điểm {b['diem']:g}")
    dong.append(f"Kiểm bảo toàn (tổng lượt và số nhóm trong kế hoạch bằng đầu vào đã giữ): {'ĐÚNG' if kiem_ok else 'SAI, báo người bán'}.")
    dong.append(f"Thời gian: {time.time() - t0:.2f} giây, bộ nhớ đỉnh {PC.bo_nho_dinh_mb()} MB.")
    if tk["so_nhieu_dau"]:
        dong.append(PC.dong_nhieu_dau(tk["so_nhieu_dau"]))
    if thieu:
        dong.append("CẢNH BÁO: " + cau_thieu(thieu) + ".")
    if thu_cong:
        dong.append("Lưu ý: tệp đưa vào được coi là mỗi dòng một nhóm đã gộp biến thể (do --cot-tu/--cot-luot).")
    PC.in_khoi("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG (không đếm lại, không làm tròn lại)", dong)
    print(f"Tệp ra trong {tm.resolve()}: ke-hoach-bai.csv, ke-hoach-bai.md, ke-hoach-chi-tiet.csv")
    if loi:
        print(f"LỖI DỮ LIỆU: {len(loi)} dòng có lượt tìm không đọc được hoặc chỉ là khoảng, đã bỏ khỏi kế hoạch:")
        for so_dong, tu, txt in loi[:10]:
            print(f"  dòng {so_dong}: '{tu}' lượt tìm '{txt}'")
        print("Bước tiếp: HỎI người dùng về các dòng trên (sửa tệp hoặc bỏ). Không tự sửa số của họ.")
        sys.exit(1)
    if not kiem_ok:
        sys.exit(1)
    print("Bước tiếp: đưa người dùng khối trên và mở ke-hoach-bai.md; hỏi họ muốn viết tiêu đề và nội dung bài nào trước.")


if __name__ == "__main__":
    main()
