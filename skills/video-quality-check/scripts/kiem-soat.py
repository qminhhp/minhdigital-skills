# -*- coding: utf-8 -*-
"""Kiểm schema soat.json do mô hình điền, đối chiếu với số đo máy, tính điểm cuối và ghi ket-qua-soat.json.

    python kiem-soat.py soat/<tên>/soat.json [--du-an D]
"""
import sys
sys.dont_write_bytecode = True
import argparse
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, doc_json, ghi_json

TRONG_SO = {
    "the-chu": dict(K1=5, K2=5, K3=4, K4=8, K5=5, K6=2, K7=3, K8=6, C1=8, C2=7, C3=6, C4=4, C5=4, C6=2, N1=5, N2=6, N3=5, N4=3, N5=3, N6=3, M1=3, M2=2, T1=4, T2=3, T3=2),
    "tuong-thuat": dict(K1=5, K2=3, K3=4, K4=8, K5=6, K6=8, K7=3, K8=5, C1=7, C2=6, C3=4, C4=3, C5=4, C6=2, N1=4, N2=5, N3=3, N4=2, N5=2, N6=3, M1=5, M2=1, M3=4, R1=6, R2=4, R3=4, R5=5, R6=2),
    "chill-tua-cham": dict(K1=5, K2=5, K3=4, K4=6, K5=5, K6=1, K7=3, K8=8, C1=4, C2=4, C3=2, C4=3, C5=2, C6=1, N1=6, N2=6, N3=3, N5=3, N6=2, M1=3, M2=3, S1=6, S2=8, S3=4, S4=6, S5=2),
}
CO_THE_BO_QUA = {"C1", "C2", "C3", "C4", "C5", "C6", "K6", "M3", "T2"}      # được ghi diem=null kèm lý do khi video không có chữ/tiếng nói/số
MAY_XAC_NHAN = {"M1", "M2", "N5", "R5"}      # được ghi diem=null CHỈ khi do.json (máy) đã xác nhận: kế hoạch không có nhạc (M1, M2), máy không thấy người (N5, R5)
LOAI_THANG = {"L1": "cử chỉ ra lệnh/giơ tay chỉ vào máy", "L2": "cảnh cầm điện thoại ở đầu clip", "L3": "cảnh chân đất", "L4": "lộ biển số xe/số điện thoại đọc rõ",
              "L5": "chữ đè mặt", "L6": "nháy sáng/light-leak", "L7": "nhắc tên thiết bị quay", "L8": "áo phao/áo rộng phồng", "L9": "tư thế phi thực/đơ lơ lửng",
              "L10": "bịa số liệu/chuyện cụ thể"}
TEN_NGAN = {"K1": "khung/định dạng", "K2": "độ dài", "K3": "đen/đứng hình", "K4": "giật/mối nối", "K5": "âm lượng", "K6": "lặng/lỗ câm", "K7": "nháy sáng", "K8": "màu",
            "C1": "chính tả", "C2": "vùng an toàn", "C3": "chữ đè mặt", "C4": "cỡ chữ/độ đọc", "C5": "nhịp chữ", "C6": "font/màu", "N1": "nhịp cắt", "N2": "cảnh dùng được",
            "N3": "cảnh trùng", "N4": "đa dạng góc", "N5": "động tác tự nhiên", "N6": "3 giây đầu", "M1": "trộn nhạc/lời", "M2": "chọn nhạc", "M3": "tiếng thật sạch",
            "T1": "chữ khớp cảnh", "T2": "số liệu đúng", "T3": "thẻ cuối có điểm dừng", "R1": "cắt đúng câu", "R2": "hình khớp lời", "R3": "phụ đề theo cụm", "R5": "cắt 9:16 bám người",
            "R6": "cảnh phụ phù hợp", "S1": "cảnh đẹp", "S2": "tua chậm mượt", "S3": "tốc độ đúng", "S4": "chuyển động không nhoè", "S5": "nhạc hợp nhịp chậm"}


# mã loại thẳng thuộc luật nội dung tuỳ chọn (luat-noi-dung.json, mặc định tắt): chỉ nhận khi luật bật
MA_THEO_LUAT = {ma: khoa for khoa, ma in chung.LUAT_MA_L.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("soat_json")
    ap.add_argument("--du-an")
    a = ap.parse_args()
    f = Path(a.soat_json)
    j = doc_json(f)
    do = doc_json(f.parent / "do.json")
    loai = do["loai"]
    if j.get("loai") != loai:
        raise Loi("soat.json: loai phải là \"%s\"." % loai)
    loi = []
    du_an_luat = Path(a.du_an).expanduser().resolve() if a.du_an else f.resolve().parent.parent.parent
    luat = chung.luat_noi_dung(du_an_luat)
    ma_tat = {ma for ma, khoa in MA_THEO_LUAT.items() if not luat[khoa]}
    ma_nhan = sorted(m for m in LOAI_THANG if m not in ma_tat)
    n_anh = len(do["anh_luoi_1fps"]) + len(do["anh_luoi_dau"])
    if j.get("so_anh_luoi_da_xem") != n_anh:
        loi.append("so_anh_luoi_da_xem phải bằng %d (số ảnh lưới thật trong thư mục soat; đang là %r). MỞ XEM hết các ảnh luoi-1fps-NN.jpg và luoi-dau-NN.jpg rồi điền đúng." % (n_anh, j.get("so_anh_luoi_da_xem")))
    tc = j.get("tieu_chi")
    if not isinstance(tc, dict):
        raise Loi("Thiếu khối tieu_chi.")
    tw = TRONG_SO[loai]
    co_chu = bool(do.get("hop_chu_sai") is not None and (f.parent.parent.parent / "xuat" / (f.parent.name + ".dung.json")).exists())
    tong = sw = 0.0
    thap = []
    bo_ra = {}                                  # tiêu chí không áp dụng: không tính vào điểm, trọng số còn lại tự chia lại
    for ma, w in tw.items():
        c = tc.get(ma)
        if not isinstance(c, dict):
            loi.append("Thiếu tiêu chí %s (%s)." % (ma, TEN_NGAN.get(ma, "")))
            continue
        d = c.get("diem")
        if d is None:
            ly_may = (do.get("khong_ap_dung") or {}).get(ma)
            if ma in MAY_XAC_NHAN and not ly_may:
                loi.append("%s (%s): diem=null chỉ được dùng khi MÁY đã xác nhận không áp dụng (do.json khong_ap_dung): M1, M2 khi kế hoạch không có nhạc; N5, R5 khi máy không thấy người. "
                           "Lần đo này máy KHÔNG xác nhận, hãy chấm số 0–10 theo ảnh lưới." % (ma, TEN_NGAN.get(ma, "")))
            elif ma not in CO_THE_BO_QUA and ma not in MAY_XAC_NHAN or len(str(c.get("ghi_chu", ""))) < 5:
                loi.append("%s: diem=null chỉ được dùng cho %s khi video không có phần đó (và %s khi máy xác nhận), kèm ghi_chu nêu lý do." % (ma, sorted(CO_THE_BO_QUA), sorted(MAY_XAC_NHAN)))
            else:
                bo_ra[ma] = ly_may or str(c.get("ghi_chu", ""))
            continue
        if not isinstance(d, (int, float)) or isinstance(d, bool) or not 0 <= d <= 10:
            loi.append("%s: diem phải là số 0–10 (đang là %r)." % (ma, d))
            continue
        ls = c.get("loi", [])
        if d < 8:
            if not isinstance(ls, list) or not ls or any(not isinstance(x, dict) or not isinstance(x.get("giay"), (int, float)) or len(str(x.get("mo_ta", ""))) < 8 for x in ls):
                loi.append("%s (%s): điểm %s < 8 thì phải ghi loi = [{\"giay\": số, \"mo_ta\": \"≥ 8 ký tự, nói cụ thể thấy gì\"}]." % (ma, TEN_NGAN.get(ma, ""), d))
            else:
                thap.append((ma, d, ls))
        m = do["diem_may"].get(ma)
        if m and d > m["diem"] + 1 and len(str(c.get("ghi_chu", ""))) < 25:
            loi.append("%s: bạn chấm %s nhưng máy đo chỉ %s (%s). Hạ điểm cho khớp, hoặc ghi ghi_chu ≥ 25 ký tự nêu bằng chứng nhìn thấy trên ảnh lưới (giây nào)." % (ma, d, m["diem"], m["vi_sao"]))
        tong += d * w
        sw += w
    for x in j.get("loai_thang", []) or []:
        if isinstance(x, dict) and x.get("ma") in ma_tat:
            loi.append("loai_thang: mã %s (%s): %s." % (x["ma"], LOAI_THANG[x["ma"]], chung.LUAT_TAT_BAO))
        elif not isinstance(x, dict) or x.get("ma") not in LOAI_THANG or not isinstance(x.get("giay"), (int, float)) or len(str(x.get("mo_ta", ""))) < 8:
            loi.append("loai_thang: mỗi mục phải là {\"ma\": một trong %s, \"giay\": số, \"mo_ta\": ≥ 8 ký tự}." % ma_nhan)
    if "viec_phai_sua" not in j or not isinstance(j["viec_phai_sua"], list):
        loi.append("Thiếu viec_phai_sua (danh sách việc cần sửa; rỗng [] nếu đạt).")
    nhay = do.get("nhay_sang_giay") or []
    if len(nhay) >= 2 and not any(x.get("ma") == "L6" for x in j.get("loai_thang", []) or []):
        loi.append("Máy thấy %d đỉnh nháy sáng (giây %s) mà loai_thang không có L6. Xem lưới quanh các giây đó: nếu đúng là nháy, thêm L6; nếu là chuyển cảnh bình thường, ghi vào ghi_chu của K7." % (len(nhay), nhay))
    diem_ok = [tc[m].get("diem") for m in tw if isinstance(tc.get(m), dict) and isinstance(tc[m].get("diem"), (int, float))]
    if diem_ok and all(d >= 10 for d in diem_ok):
        loi.append("Mọi tiêu chí đều 10: gần như chắc chưa soát kỹ. Xem lại ảnh lưới, tìm ít nhất cảnh yếu nhất và ghi vào ghi_chu.")
    if loi:
        print("SOAT.JSON SAI (%d lỗi), sửa theo từng dòng rồi chạy lại:" % len(loi))
        for i, l in enumerate(loi, 1):
            print("  %d. %s" % (i, l))
        raise SystemExit(2)
    c3 = tc.get("C3", {}).get("diem")
    lt = list(j.get("loai_thang", []) or [])
    if isinstance(c3, (int, float)) and c3 <= 3 and not any(x["ma"] == "L5" for x in lt):
        lt.append({"ma": "L5", "giay": 0, "mo_ta": "C3 ≤ 3 nên tự coi là chữ đè mặt"})
    diem = tong / sw if sw else 0
    if lt:
        diem = min(diem, 4.0)
    thap.sort(key=lambda x: (tw[x[0]] * (10 - x[1])), reverse=True)
    kq = {"video": do["video"], "loai": loai, "diem_cuoi": round(diem, 2), "dat": diem >= 8 and not lt and not any(d <= 4 for _, d, _ in thap), "loai_thang": lt,
          "loi_nang_nhat": [{"ma": m, "ten": TEN_NGAN.get(m, ""), "diem": d, "loi": ls[:3]} for m, d, ls in thap[:3]],
          "tieu_chi_duoi_8": [m for m, _, _ in thap], "viec_phai_sua": j["viec_phai_sua"],
          "khong_ap_dung": bo_ra, "trong_so_da_tinh": round(sw, 2), "trong_so_tong": sum(tw.values())}
    ghi_json(f.parent / "ket-qua-soat.json", kq)
    print("ĐIỂM CUỐI: %.2f/10 -> %s" % (diem, "ĐẠT (≥ 8, không vi phạm loại thẳng, không tiêu chí nào ≤ 4)" if kq["dat"] else "CHƯA ĐẠT"))
    nang = [(m, d) for m, d, _ in thap if d <= 4]
    if nang and diem >= 8 and not lt:
        print("CHƯA ĐẠT dù điểm trung bình ≥ 8: có tiêu chí ≤ 4 (%s). Một tiêu chí hỏng nặng vẫn là video hỏng, phải sửa đúng chỗ đó (skill video-refine)." % ", ".join("%s=%s" % x for x in nang))
    if lt:
        print("VI PHẠM LOẠI THẲNG (điểm tối đa 4): %s" % "; ".join("%s giây %s: %s" % (x["ma"], x["giay"], x["mo_ta"]) for x in lt))
    for x in kq["loi_nang_nhat"]:
        print("  lỗi nặng: %s %s = %s; %s" % (x["ma"], x["ten"], x["diem"], "; ".join("giây %s: %s" % (l["giay"], l["mo_ta"]) for l in x["loi"])))
    du_an = du_an_luat
    print("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG:")
    print("- Video: %s" % do["video"])
    print("- Điểm cuối: %.2f/10; kết quả: %s" % (diem, "ĐẠT" if kq["dat"] else "CHƯA ĐẠT"))
    print("- Vi phạm loại thẳng: %s" % ("; ".join("%s giây %s" % (x["ma"], x["giay"]) for x in lt) or "không"))
    print("- Tiêu chí dưới 8: %s" % (", ".join("%s=%s" % (m, d) for m, d, _ in thap) or "không"))
    if bo_ra:
        print("- Tiêu chí không áp dụng (máy xác nhận, bỏ khỏi điểm; trọng số còn lại %.0f/%.0f): %s" % (sw, sum(tw.values()), "; ".join("%s (%s)" % (m, ly) for m, ly in bo_ra.items())))
    for x in kq["loi_nang_nhat"]:
        print("- Lỗi nặng: %s %s = %s; %s" % (x["ma"], x["ten"], x["diem"], "; ".join("giây %s: %s" % (l["giay"], l["mo_ta"]) for l in x["loi"])))
    print("- Bản chấm nằm ở: %s" % (f.parent / "ket-qua-soat.json"))
    print("HẾT KHỐI.")
    print("BƯỚC TIẾP: %s" % ("xong, báo người dùng bằng khối trên." if kq["dat"] else "skill video-refine, mở vòng sửa: %s" % chung.lenh("vong.py", "goi-y", f.resolve().parent.name, "--du-an", du_an, skill="video-refine")))


if __name__ == "__main__":
    chung.bat_loi(main)
