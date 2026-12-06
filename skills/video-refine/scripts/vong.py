# -*- coding: utf-8 -*-
"""Vòng tinh chỉnh: đọc kết quả soát, gợi ý sửa đúng chỗ trong ke-hoach.json, dựng lại, soát lại. Tối đa 3 vòng, có nhật ký.

    python vong.py goi-y <tên-video>                       đọc soat/<tên>/ket-qua-soat.json, sao lưu kế hoạch, in danh sách việc sửa
    python vong.py dung <tên-video> --da-sua "mô tả"        dựng lại bằng kế hoạch đã sửa, rồi chạy do.py soát lại
    python vong.py nhat-ky <tên-video>                      in nhật ký các vòng
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import subprocess
import time
from pathlib import Path

import chung
chung.vao_venv()
from chung import Loi, doc_json, ghi_json

TOI_DA = 3
SKILL_DUNG = {"the-chu": "text-card-video", "tuong-thuat": "narrated-video", "chill-tua-cham": "chill-slowmo-video"}
CACH_SUA = {
    "K2": "Sửa tổng độ dài: đổi 'giay' của thẻ (the-chu), thêm/bớt câu trong 'cau' (tuong-thuat), hoặc 'den'/'toc' của cảnh (chill-tua-cham).",
    "K3": "Có đứng hình/khung đen: đổi cảnh (clip/tu) ở đúng thẻ/cảnh quanh giây báo lỗi sang đoạn dung_duoc khác trong ban-text-source.md.",
    "K4": "Giật/chớp: đừng để cảnh ngắn hơn 0,5s; đổi 'giay'/'d' của cảnh phụ cho dài hơn; thay cảnh đứng lẻ bằng đoạn khác của clip.",
    "K5": "Âm lượng lệch: chỉnh nhac.am_db (−6…+3). Nếu TP vượt −1 dBFS hạ am_db 2–3 dB. Không đổi script.",
    "K6": "Lỗ câm/lặng: chọn lại câu (tuong-thuat) hoặc rút 'tu_tu'/'den_tu' để bỏ chỗ ngắt; đổi nhac.tu_giay nếu nhạc bị ngắt.",
    "K7": "Nháy sáng: đổi cảnh ở các giây báo lỗi; bỏ cảnh có đèn nháy/đèn xe.",
    "K8": "Màu: đổi cảnh quá tối/cháy sang cảnh có do_sang='vua' hoặc 'sang' trong ban-text-source.md.",
    "C1": "Chính tả: sửa 'chu' (the-chu/chill) hoặc 'sua_tu' (tuong-thuat); chỉ dùng chữ người dùng đã duyệt.",
    "C2": "Chữ ra ngoài vùng an toàn: rút ngắn 'chu' (≤ 25 ký tự, ≤ 2 dòng) và bỏ trường 'chu_cao' để máy tự đặt.",
    "C3": "Chữ đè mặt: bỏ 'chu_cao' để máy dò mặt tự đặt; nếu vẫn đè, đổi cảnh của thẻ đó sang cảnh không có mặt (co_mat=false).",
    "C4": "Chữ nhỏ/khó đọc: rút 'chu' cho ngắn (cỡ chữ máy tự tăng khi chữ ngắn).",
    "C5": "Chữ hiện vội: tăng 'giay' của thẻ (≥ 2,0s) hoặc rút chữ.",
    "C6": "Sai font/màu: không sửa được bằng kế hoạch, báo người dùng (script cố định font và màu).",
    "N1": "Nhịp cắt: đổi 'giay' từng thẻ về 2–3s; tuong-thuat thêm 'canh_phu' để hình đổi ≤ 4s; chill chỉnh den−tu và toc.",
    "N2": "Cảnh không dùng được/lạc đề: đổi clip/tu sang đoạn dung_duoc=true đúng chủ đề trong ban-text-source.md.",
    "N3": "Cảnh trùng: đổi một trong hai thẻ sang clip khác; mỗi clip ≤ 2 lần và không liền nhau.",
    "N4": "Ít góc máy: chọn thêm cảnh có goc_may khác (sau-lung, ben-hong, tren-cao...) cho các thẻ giữa.",
    "N5": "Động tác đơ: đổi cảnh ở giây báo lỗi; nếu nghi tư thế phi thực thì ghi loai_thang L9 và đổi hẳn cảnh.",
    "N6": "Ba giây đầu yếu: đổi cảnh thẻ 1 (hoặc cảnh 1) sang cảnh có chuyển động rõ (cột chuyen_dong trong ban-text-source.md khác 'dung-im' và 'canh-tinh'), tuyệt đối không chọn cảnh đứng im.",
    "M1": "Nhạc át lời/cụt: chỉnh nhac.am_db (−3…−6 nếu át), nhac.fade_ra ≥ 1,6.",
    "M2": "Nhạc không hợp: đổi nhac.file sang bài khác trong nhac/ (nhạc nhẹ cho chill, nhịp vừa cho thẻ chữ).",
    "M3": "Tiếng thật lẫn gió/tiếng lạ: đổi câu sang đoạn sạch hơn (db_giong cao hơn trong loi.json).",
    "T1": "Chữ không khớp cảnh (sáng/đêm): đổi cảnh hoặc đổi chữ cho khớp do_sang của cảnh.",
    "T2": "Số trên hình sai: xoá số khỏi 'chu' hoặc sửa đúng theo số người dùng đã đưa, cập nhật so_cho_phep.",
    "T3": "Thẻ cuối cụt: tăng 'giay' thẻ cuối lên 3–4s và chọn cảnh có chuyển động (không dung-im).",
    "R1": "Cắt giữa từ/lặp từ: rút 'tu_tu'/'den_tu' bỏ phần lặp; không dùng hai câu có nội dung lặp nhau.",
    "R2": "Hình lệch khẩu hình: giảm 'canh_phu' trong câu có nói trực diện; để cảnh phụ ở đoạn người nói không thấy miệng.",
    "R3": "Phụ đề ngắt vụng: dùng 'sua_tu' sửa từ; chọn câu có ngắt hơi rõ; script tự gom cụm, chỉ đổi được câu chọn.",
    "R5": "Mặt lệch khung: đặt zoom 1.0 hoặc 1.1 cho câu đó; đổi câu nếu mặt ra khỏi khung.",
    "R6": "Cảnh phụ lạc đề/lặp: đổi 'canh_phu.clip/tu' sang đoạn khác, không lặp.",
    "S1": "Cảnh xấu: đổi sang cảnh do_sang='sang' hoặc 'vua' có bố cục rõ trong ban-text-source.md.",
    "S2": "Tua chậm giật: đổi cảnh nguồn 30 fps sang đoạn nguồn ≥ 60 fps rồi đặt 'noi_suy':'khong'; toc chỉ được 0,25–0,5. KHÔNG đặt 'blend' cho cảnh có người chuyển động (lệnh dựng từ chối).",
    "S3": "Tốc độ sai: kiểm den−tu và toc của cảnh; độ dài trên màn = (den−tu)/toc.",
    "S4": "Chuyển động nhoè/bóng ma: đổi cảnh sang đoạn nguồn ≥ 60 fps rồi đặt 'noi_suy':'khong' (không cần nội suy); hoặc chọn đoạn nguồn 30 fps có chuyển động đều. KHÔNG đặt 'blend' cho cảnh có người chuyển động (lệnh dựng từ chối).",
    "S5": "Nhạc không hợp nhịp chậm: đổi nhac.file sang bài nhẹ, không nhịp mạnh.",
}


def tim_skill(ten, tuy="--skills-dir"):
    goc = Path(__file__).resolve().parent.parent.parent
    for d in [goc, Path.home() / ".gemini" / "config" / "skills", Path.home() / ".gemini" / "antigravity" / "skills", Path.home() / ".claude" / "skills"]:
        p = d / ten
        if p.is_dir():
            return p
    raise Loi("Không thấy skill %s cài cạnh skill này. Chép đủ sáu skill của bộ (footage-manager, footage-analysis, narrated-video, caption-proofread, video-quality-check, video-refine) vào ~/.claude/skills/ (Windows: %%USERPROFILE%%\\.claude\\skills\\), rồi chạy lại." % ten)


def doc_nhat_ky(f):
    return doc_json(f) if f.exists() else {"vong": []}


def _giay(txt):
    try:
        return time.mktime(time.strptime(txt, "%Y-%m-%d %H:%M:%S"))
    except Exception:
        return None


def dien_diem_sau(nk, nk_f, kq_f):
    """Ghi điểm SAU của vòng gần nhất vào nhật ký, khi bản chấm (ket-qua-soat.json) mới hơn lúc dựng lại, tức là đã soát lại bằng kiem-soat.py.
    Bản chấm cũ (trước khi dựng lại) không được tính. Trả True nếu vừa ghi."""
    if not nk["vong"] or not kq_f.exists():
        return False
    v = nk["vong"][-1]
    if v.get("da_sua") is None or "diem_sau" in v:
        return False
    t = _giay(v.get("thoi_gian_dung_lai", ""))
    if t is None or kq_f.stat().st_mtime < t:
        return False
    kq = doc_json(kq_f)
    v["diem_sau"] = kq["diem_cuoi"]
    v["dat_sau"] = bool(kq.get("dat"))
    v["tieu_chi_con_thap"] = list(kq.get("tieu_chi_duoi_8", [])) + [x["ma"] for x in kq.get("loai_thang", [])]
    v["thoi_gian_cham_lai"] = chung.thoi_gian()
    ghi_json(nk_f, nk)
    return True


def khong_tang_hai_vong(nk):
    """Hai vòng liền nhau đều đã soát lại và cả hai điểm sau không cao hơn điểm trước (sai số 0,005)."""
    vs = nk["vong"][-2:]
    if len(vs) < 2:
        return False
    return all("diem_sau" in v and v["diem_sau"] <= v["diem_truoc"] + 0.005 for v in vs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lenh", choices=["goi-y", "dung", "nhat-ky"])
    ap.add_argument("ten")
    ap.add_argument("--du-an")
    ap.add_argument("--da-sua", default="")
    ap.add_argument("--da-hoi-nguoi-dung", action="store_true", help="chỉ dùng khi người dùng đã đồng ý sửa tiếp dù điểm không tăng sau hai vòng liền")
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    tc = du_an / "tinh-chinh" / a.ten
    tc.mkdir(parents=True, exist_ok=True)
    nk_f = tc / "nhat-ky.json"
    nk = doc_nhat_ky(nk_f)
    kq_f = du_an / "soat" / a.ten / "ket-qua-soat.json"
    if a.lenh in ("nhat-ky", "goi-y"):
        dien_diem_sau(nk, nk_f, kq_f)
    if a.lenh == "nhat-ky":
        for v in nk["vong"]:
            if "diem_sau" in v:
                sau = "%.2f (%s)" % (v["diem_sau"], "ĐẠT" if v.get("dat_sau") else "chưa đạt")
            elif v.get("da_sua") is None:
                sau = "(vòng đang mở, chưa dựng lại)"
            else:
                sau = "(chưa soát lại: xem ảnh lưới, điền soat.json, chạy kiem-soat.py, rồi chạy lại lệnh này)"
            print("Vòng %s (%s): điểm trước %s, sửa: %s; điểm sau %s" % (v["vong"], v.get("thoi_gian"), v.get("diem_truoc"), v.get("da_sua") or "chưa ghi việc sửa", sau))
        if not nk["vong"]:
            print("Chưa có vòng nào.")
        return
    dj = doc_json(du_an / "xuat" / (a.ten + ".dung.json"))
    kh_f = Path(dj["ke_hoach"])
    if not kh_f.is_absolute():
        kh_f = Path.cwd() / kh_f if (Path.cwd() / kh_f).exists() else du_an / kh_f
    if a.lenh == "goi-y":
        n = len(nk["vong"])
        if n and nk["vong"][-1].get("da_sua") is not None and "diem_sau" not in nk["vong"][-1]:
            raise Loi("Vòng %s đã dựng lại nhưng CHƯA soát lại: xem ảnh lưới mới, điền soat.json rồi chạy kiem-soat.py (nó ghi ket-qua-soat.json mới), sau đó chạy lại lệnh này. Không mở vòng mới trên điểm của video cũ." % nk["vong"][-1]["vong"])
        if n >= TOI_DA:
            raise Loi("Đã đủ %d vòng tinh chỉnh. DỪNG, báo người dùng điểm hiện tại và các lỗi còn lại (python vong.py nhat-ky %s), không sửa thêm." % (TOI_DA, a.ten))
        if not kq_f.exists():
            raise Loi("Chưa có %s: chạy video-quality-check (do.py, điền soat.json, kiem-soat.py) trước." % kq_f)
        kq = doc_json(kq_f)
        if kq["dat"]:
            print("Video đã ĐẠT (%.2f). Không cần tinh chỉnh." % kq["diem_cuoi"])
            return
        if khong_tang_hai_vong(nk) and not a.da_hoi_nguoi_dung:
            raise Loi("Điểm không tăng sau hai vòng liên tiếp (%s). DỪNG, báo người dùng điểm hiện tại và các lỗi còn lại (python vong.py nhat-ky %s); lỗi có thể nằm ở chính clip nguồn. Chỉ khi người dùng đồng ý sửa tiếp mới chạy lại lệnh này kèm --da-hoi-nguoi-dung." % (
                "; ".join("vòng %s: %.2f -> %.2f" % (v["vong"], v["diem_truoc"], v["diem_sau"]) for v in nk["vong"][-2:]), a.ten))
        v = n + 1
        vd = tc / ("vong-%d" % v)
        vd.mkdir(exist_ok=True)
        (vd / "ke-hoach.truoc.json").write_text(kh_f.read_text(encoding="utf-8"), encoding="utf-8")
        (vd / "ket-qua-soat.json").write_text(kq_f.read_text(encoding="utf-8"), encoding="utf-8")
        print("VÒNG %d/%d cho %s. Điểm hiện tại: %.2f. Đã sao lưu kế hoạch vào %s" % (v, TOI_DA, a.ten, kq["diem_cuoi"], vd / "ke-hoach.truoc.json"))
        print("Sửa ĐÚNG những chỗ dưới đây trong %s (chỉ sửa kế hoạch, không sửa script, không đụng chỗ đã tốt):" % kh_f)
        so = doc_json(du_an / "soat" / a.ten / "soat.json")
        tuc = []
        for x in kq["loai_thang"]:
            print("  [LOẠI THẲNG %s] giây %s: %s -> bắt buộc đổi cảnh/chữ đó." % (x["ma"], x["giay"], x["mo_ta"]))
            tuc.append(x["ma"])
        for ma in kq["tieu_chi_duoi_8"]:
            c = so["tieu_chi"][ma]
            print("  [%s] điểm %s. %s" % (ma, c["diem"], CACH_SUA.get(ma, "")))
            for l in c.get("loi", [])[:4]:
                print("       giây %s: %s%s" % (l["giay"], l["mo_ta"], dinh_vi(dj, l["giay"])))
        print("Sau khi sửa, chạy (thay phần trong ngoặc kép sau --da-sua bằng một câu nói bạn đã sửa gì): %s" % chung.lenh("vong.py", "dung", a.ten, "--da-sua", "đã sửa ...", "--du-an", du_an))
        nk["vong"].append({"vong": v, "thoi_gian": chung.thoi_gian(), "diem_truoc": kq["diem_cuoi"], "tieu_chi_sua": kq["tieu_chi_duoi_8"] + [x["ma"] for x in kq["loai_thang"]], "da_sua": None})
        ghi_json(nk_f, nk)
        return
    # dung
    if not nk["vong"] or nk["vong"][-1].get("da_sua") is not None:
        raise Loi("Chưa mở vòng mới: chạy python vong.py goi-y %s trước." % a.ten)
    if not a.da_sua.strip():
        raise Loi("Thiếu --da-sua \"...\": ghi ngắn bạn đã sửa gì (vào nhật ký).")
    v = nk["vong"][-1]["vong"]
    truoc = (tc / ("vong-%d" % v) / "ke-hoach.truoc.json").read_text(encoding="utf-8")
    if json.loads(truoc) == json.loads(kh_f.read_text(encoding="utf-8-sig")):
        raise Loi("ke-hoach.json CHƯA thay đổi so với trước vòng này; dựng lại sẽ ra y hệt. Sửa kế hoạch theo gợi ý rồi chạy lại.")
    kh = doc_json(kh_f)
    if dj.get("loai") != "tuong-thuat":
        raise Loi("Video này thuộc loại %r; bộ này chỉ có skill dựng narrated-video. Hai loại the-chu và chill-tua-cham cần skill dựng riêng, không nằm trong bộ." % dj.get("loai"))
    skill = tim_skill(SKILL_DUNG[dj["loai"]])
    py = str(chung.venv_python() or sys.executable)
    r = subprocess.run([py, str(skill / "scripts" / "dung.py"), str(kh_f), "--du-an", str(du_an)])
    if r.returncode:
        raise Loi("Dựng lại lỗi (mã %d). Đọc thông báo phía trên, sửa kế hoạch rồi chạy lại lệnh này (vòng không bị tính thêm)." % r.returncode)
    cu = du_an / "soat" / a.ten / "soat.json"        # bản chấm của vòng trước đã hết giá trị: cất đi để không chấm nhầm video mới
    if cu.exists():
        cu.replace(tc / ("vong-%d" % v) / "soat.truoc.json")
    soat = tim_skill("video-quality-check")
    r = subprocess.run([py, str(soat / "scripts" / "do.py"), str(du_an / "xuat" / (a.ten + ".mp4")), "--du-an", str(du_an)])
    if r.returncode:
        raise Loi("Chạy do.py lỗi (mã %d)." % r.returncode)
    nk["vong"][-1]["da_sua"] = a.da_sua
    nk["vong"][-1]["thoi_gian_dung_lai"] = chung.thoi_gian()
    ghi_json(nk_f, nk)
    print("Đã dựng lại vòng %d và đo lại. BƯỚC TIẾP: MỞ XEM ảnh lưới mới trong %s, chép soat-mau.json thành soat.json và điền, rồi chạy: %s; %s" % (
        v, du_an / "soat" / a.ten, chung.lenh("kiem-soat.py", du_an / "soat" / a.ten / "soat.json", "--du-an", du_an, skill="video-quality-check"),
        "đây là vòng cuối, nếu chưa đạt thì DỪNG và báo người dùng" if v >= TOI_DA else "chưa đạt thì mở vòng sau: %s" % chung.lenh("vong.py", "goi-y", a.ten, "--du-an", du_an)))


def dinh_vi(dj, giay):
    """Giây trong video -> thẻ/câu/cảnh tương ứng."""
    try:
        for k, ten in (("the", "thẻ"), ("canh", "cảnh")):
            for t in dj.get(k, []):
                if t["bat_dau"] - 0.01 <= giay <= t["ket_thuc"] + 0.01 and "bat_dau" in t:
                    return "  [= %s %s, clip %s]" % (ten, t.get("the", t.get("canh")), t.get("clip"))
    except Exception:
        pass
    return ""


if __name__ == "__main__":
    chung.bat_loi(main)
