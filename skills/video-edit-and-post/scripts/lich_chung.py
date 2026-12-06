# -*- coding: utf-8 -*-
"""Phần dùng chung của lịch đăng: đọc bảng lịch, kiểm trước khi hẹn, trạng thái, khoá chống chạy chồng.

Không mở trình duyệt, không gọi mạng. Chỉ thư viện chuẩn, cộng ffprobe (đi kèm ffmpeg) để đọc video.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import csv
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BASE = Path(os.environ.get("DUNG_DANG_VIDEO_HOME") or (Path.home() / ".dung-dang-video"))

NEN_TEN = {"youtube": "YouTube Shorts", "facebook": "Facebook Reels", "zalo": "Zalo"}
THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]

CAC_COT = ["video", "nen_tang", "gio_dang", "tieu_de", "mo_ta", "trang", "nhom", "che_do", "ten_nhac", "nguon_nhac", "nhan_ai"]
COT_BAT_BUOC = ["video", "nen_tang", "gio_dang", "tieu_de", "mo_ta", "ten_nhac", "nguon_nhac", "nhan_ai"]
BI_DANH = {
    "video": ["video", "tep", "file", "tep_video", "duong_dan", "clip", "ten_file", "ten_video", "ten_tep", "file_video", "video_file"],
    "nen_tang": ["nen_tang", "nen", "kenh", "noi_dang"],
    "gio_dang": ["gio_dang", "gio", "thoi_gian", "ngay_gio", "ngay_dang", "hen_gio"],
    "tieu_de": ["tieu_de", "tieude", "title", "tua", "tua_de", "ten_bai"],
    "mo_ta": ["mo_ta", "mota", "noi_dung", "caption", "loi_kem", "mo_ta_video"],
    "trang": ["trang", "trang_facebook", "page"],
    "nhom": ["nhom", "nhom_zalo", "nguoi_nhan", "ten_nhom"],
    "che_do": ["che_do", "che_do_hien_thi", "hien_thi"],
    "ten_nhac": ["ten_nhac", "nhac", "bai_nhac", "nhac_nen", "ten_nhac_nen"],
    "nguon_nhac": ["nguon_nhac", "giay_phep_nhac", "ban_quyen_nhac", "nguon_nhac_nen"],
    "nhan_ai": ["nhan_ai", "ai", "noi_dung_ai", "co_ai_khong", "co_ai", "dung_ai", "co_dung_ai", "video_ai", "ai_khong"],
}
TRANG_THAI_XONG = ("da-dang", "loi-can-kiem", "tre-qua-han", "bo-qua", "cho-tay", "khong-qua-kiem")


class LoiBang(Exception):
    """Bảng lịch không đọc được hoặc sai cấu trúc (cột lạ, thiếu cột...): dừng, không kiểm tiếp."""


def chuan_ten(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D").lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def nfc(s):
    return unicodedata.normalize("NFC", str(s or "")).strip()


# ------------------------------------------------------------------ giới hạn
def doc_gioi_han(duong=None):
    with open(SCRIPT_DIR / "gioi-han-nen-tang.json", encoding="utf-8-sig") as f:
        gh = json.load(f)
    if duong:
        try:
            with open(duong, encoding="utf-8-sig") as f:
                them = json.load(f)
        except (OSError, ValueError) as e:
            raise LoiBang("Không đọc được tệp giới hạn %s: %s" % (duong, e))
        for k, v in them.items():
            if isinstance(v, dict) and isinstance(gh.get(k), dict):
                gh[k].update(v)
            else:
                gh[k] = v
    return gh


# ------------------------------------------------------------------ đọc bảng
def phan_tich_gio(s):
    s = nfc(s)
    for kieu in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S"):
        try:
            return datetime.datetime.strptime(s, kieu)
        except ValueError:
            pass
    return None


def chuan_nen(s):
    k = chuan_ten(s)
    if k in ("youtube", "yt", "youtube_shorts", "shorts"):
        return "youtube"
    if k in ("facebook", "fb", "facebook_reels", "reels"):
        return "facebook"
    if k == "zalo":
        return "zalo"
    return None


def chuan_co_khong(s):
    k = chuan_ten(s)
    if k in ("khong", "no", "n", "0", "false"):
        return "khong"
    if k in ("co", "yes", "y", "1", "true"):
        return "co"
    return None


def chuan_che_do(s):
    k = chuan_ten(s)
    if k in ("", "rieng_tu", "private"):
        return "rieng-tu"
    if k in ("cong_khai", "public"):
        return "cong-khai"
    return None


def doc_csv_tho(duong, anh_xa=None, bo_qua_cot=(), bat_buoc=None, ten="bảng lịch"):
    """Đọc CSV và ánh xạ cột. Trả dict {delim, tieu, rows (danh sách ô thô, bỏ dòng trống), ban_do {vị trí: tên cột skill}}.
    Cột lạ hoặc thiếu cột bắt buộc thì LoiBang (không lặng lẽ bỏ qua)."""
    bat_buoc = COT_BAT_BUOC if bat_buoc is None else bat_buoc
    p = Path(duong)
    if not p.is_file():
        raise LoiBang("Không thấy %s: %s" % (ten, p))
    try:
        text = p.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise LoiBang("%s không phải UTF-8. Excel: Lưu thành > CSV UTF-8 (có dấu phân cách)." % ten.capitalize())
    dong_dau = next((ln for ln in text.splitlines() if ln.strip()), "")
    if not dong_dau:
        raise LoiBang("%s trống." % ten.capitalize())
    dau = max((",", ";", "\t"), key=lambda d: dong_dau.count(d))
    rd = list(csv.reader(text.splitlines(), delimiter=dau))
    rd = [r for r in rd if any(c.strip() for c in r)]
    tieu = rd[0]
    tu_don = {}
    for c, nhan in BI_DANH.items():
        for n in nhan:
            tu_don[n] = c
    for k, v in (anh_xa or {}).items():
        v2 = tu_don.get(chuan_ten(v), chuan_ten(v))
        if v2 not in CAC_COT:
            raise LoiBang("--cot \"%s=%s\": '%s' không phải cột của skill. Cột hợp lệ: %s" % (k, v, v, ", ".join(CAC_COT)))
        tu_don[chuan_ten(k)] = v2
    bo = {chuan_ten(x) for x in bo_qua_cot}
    ban_do, la, trung = {}, [], []
    for i, h in enumerate(tieu):
        k = chuan_ten(h)
        if not k:
            if any(len(r) > i and r[i].strip() for r in rd[1:]):
                la.append("(cột không có tên, vị trí %d, có dữ liệu)" % (i + 1))
            continue
        if k in bo:
            continue
        c = tu_don.get(k)
        if not c:
            la.append(h.strip())
        elif c in ban_do.values():
            trung.append("%s (cùng nghĩa cột %s)" % (h.strip(), c))
        else:
            ban_do[i] = c
    loi = []
    if la:
        loi.append("Cột lạ trong %s: %s. Nếu là cột bạn cần thì ánh xạ bằng --cot \"Tên cột=tên_cột_của_skill\" (tên cột của skill: %s); "
                   "nếu không cần thì thêm --bo-qua-cot \"Tên cột\". Skill không tự bỏ qua cột lạ, và KHÔNG sửa tệp gốc của bạn." % (ten, ", ".join(la), ", ".join(CAC_COT)))
    if trung:
        loi.append("Hai cột cùng nghĩa: %s. Dùng --bo-qua-cot cho một trong hai." % ", ".join(trung))
    thieu = [c for c in bat_buoc if c not in ban_do.values()]
    if thieu:
        loi.append("Thiếu cột bắt buộc trong %s: %s. Ghi thêm cột vào dòng đầu (hoặc ánh xạ bằng --cot)." % (ten, ", ".join(thieu)))
    if loi:
        raise LoiBang("\n".join(loi))
    return {"delim": dau, "tieu": tieu, "rows": rd[1:], "ban_do": ban_do}


def doc_bang(duong, anh_xa=None, bo_qua_cot=()):
    """Đọc bảng lịch CSV. Trả (danh sách dòng, thư mục gốc)."""
    t = doc_csv_tho(duong, anh_xa, bo_qua_cot)
    rows = []
    for n, r in enumerate(t["rows"], 1):
        if r and r[0].strip().startswith("#"):
            continue
        d = {c: "" for c in CAC_COT}
        for i, c in t["ban_do"].items():
            d[c] = nfc(r[i]) if len(r) > i else ""
        d["_stt"] = n
        d["_dong_csv"] = n + 1
        rows.append(d)
    if not rows:
        raise LoiBang("Bảng lịch chưa có dòng nào.")
    return rows, Path(duong).resolve().parent


def ghi_csv_tho(duong, t, rows):
    """Ghi lại CSV với đúng dấu phân cách và tiêu đề gốc của người dùng."""
    with open(duong, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=t["delim"])
        w.writerow(t["tieu"])
        w.writerows(rows)


def duong_video(goc, s):
    p = Path(s)
    return p if p.is_absolute() else (goc / p)


def ma_dong(d):
    khoa = "|".join([nfc(d["video"]).lower().replace("\\", "/"), str(d.get("nen") or d["nen_tang"]).lower(), nfc(d["gio_dang"]),
                     nfc(d["trang"]).lower(), nfc(d["nhom"]).lower()])
    return hashlib.sha1(khoa.encode("utf-8")).hexdigest()[:8]


def chuan_hoa(rows):
    """Điền các giá trị đã chuẩn hoá (_nen, _gio, _che_do...) và mã dòng. Giá trị sai ghi vào d['_loi_dinh_dang']."""
    for d in rows:
        d["_loi_dinh_dang"] = []
        d["_nen"] = chuan_nen(d["nen_tang"])
        if not d["_nen"]:
            d["_loi_dinh_dang"].append("Nền tảng '%s' không hiểu. Dùng youtube, facebook hoặc zalo." % d["nen_tang"])
        d["_gio"] = phan_tich_gio(d["gio_dang"])
        if d["_gio"] is None:
            d["_loi_dinh_dang"].append("Giờ đăng '%s' không đọc được. Ghi dạng 2026-11-17 08:00 hoặc 17/11/2026 08:00." % d["gio_dang"])
        d["_che_do"] = chuan_che_do(d["che_do"])
        if d["_che_do"] is None:
            d["_loi_dinh_dang"].append("Chế độ '%s' không hiểu. Để trống hoặc ghi rieng-tu, hoặc cong-khai." % d["che_do"])
        d["_ai"] = chuan_co_khong(d["nhan_ai"])
        if d["_ai"] is None:
            d["_loi_dinh_dang"].append("Nhãn AI chưa khai rõ ('%s'). Ghi khong hoặc co cho từng video." % d["nhan_ai"])
        d["_nhac_khong"] = chuan_co_khong(d["ten_nhac"]) == "khong"
        d["_ma"] = ma_dong({**d, "nen": d["_nen"] or d["nen_tang"], "gio_dang": d["_gio"].strftime("%Y-%m-%d %H:%M") if d["_gio"] else d["gio_dang"]})
    return rows


def ma_bang(rows):
    """Mã băm của toàn bảng (không phụ thuộc thứ tự dòng). Đổi bất cứ ô nào là mã đổi."""
    dong = []
    for d in rows:
        dong.append("\x1f".join([d["_ma"]] + [nfc(d[c]) for c in CAC_COT]))
    return hashlib.sha256("\n".join(sorted(dong)).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ đọc video
def tim_ffprobe():
    p = os.environ.get("FFPROBE")
    if p and Path(p).exists():
        return p
    return shutil.which("ffprobe")


def sha256_tep(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for kh in iter(lambda: f.read(1 << 20), b""):
            h.update(kh)
    return h.hexdigest()


def doc_video(p, han=60):
    """Trả dict {rong, cao, giay, co_tieng, codec_v} hoặc ném LoiBang. Một lần ffprobe cho một tệp."""
    ff = tim_ffprobe()
    if not ff:
        raise LoiBang("Không tìm thấy ffprobe (đi kèm ffmpeg). Cài ffmpeg rồi mở lại cửa sổ lệnh.")
    try:
        r = subprocess.run([ff, "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height:stream_side_data=rotation:format=duration",
                            "-of", "json", str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=han,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise LoiBang("ffprobe chạy quá %d giây" % han)
    if r.returncode != 0:
        raise LoiBang("ffprobe không đọc được tệp (hỏng hoặc không phải video)")
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        raise LoiBang("ffprobe trả kết quả lạ")
    vs = [s for s in j.get("streams", []) if s.get("codec_type") == "video"]
    if not vs:
        raise LoiBang("Tệp không có đường hình")
    v = vs[0]
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    for sd in v.get("side_data_list") or []:
        if "rotation" in sd and abs(int(float(sd["rotation"]))) % 180 == 90:
            w, h = h, w
    try:
        giay = float((j.get("format") or {}).get("duration") or 0)
    except ValueError:
        giay = 0.0
    return {"rong": w, "cao": h, "giay": giay, "co_tieng": any(s.get("codec_type") == "audio" for s in j.get("streams", [])),
            "codec_v": v.get("codec_name", "")}


RE_GIU_CHO = re.compile(
    r"(\{[^}]*\}|<[^>]*>|\[\s*(?:tên|ten|điền|dien|nhập|nhap|sản phẩm|san pham|link|giá|gia|ngày|ngay|sdt|xxx|\.\.\.|…)[^\]]*\]"
    r"|\bTODO\b|\bTBD\b|\bxxx+\b|lorem ipsum|chưa điền|chua dien|nhập tiêu đề|nhap tieu de|^\.{2,}$)", re.I)


def kiem_chu(ten, s, toi_thieu, toi_da, loi, bat_buoc=True, cam_ngoac=False):
    s = nfc(s)
    if not s:
        if bat_buoc:
            loi.append("%s đang trống." % ten)
        return
    if any(unicodedata.category(c) == "Cc" and c not in "\n\t" for c in s):
        loi.append("%s có ký tự điều khiển lạ (thường do dán từ nơi khác)." % ten)
    if RE_GIU_CHO.search(s):
        loi.append("%s còn ký hiệu giữ chỗ chưa thay (ví dụ [tên], {…}, <…>, TODO): \"%s\"" % (ten, s[:60]))
    if cam_ngoac and ("<" in s or ">" in s):
        loi.append("%s có ký tự < hoặc >, YouTube không nhận." % ten)
    if toi_thieu and len(s) < toi_thieu:
        loi.append("%s quá ngắn (%d ký tự, cần từ %d)." % (ten, len(s), toi_thieu))
    if toi_da and len(s) > toi_da:
        loi.append("%s quá dài (%d ký tự, tối đa %d)." % (ten, len(s), toi_da))


def kiem_dong(d, goc, gh, tep_cache):
    """Kiểm một dòng, KHÔNG gồm luật giờ và luật giữa các dòng. Trả (danh sách lỗi, danh sách cảnh báo)."""
    loi, canh = list(d["_loi_dinh_dang"]), []
    nen = d["_nen"]
    g = gh.get(nen or "", {})
    ten_nen = NEN_TEN.get(nen, "?")
    # video
    if not d["video"]:
        loi.append("Chưa ghi tệp video.")
    else:
        p = duong_video(goc, d["video"])
        if not p.is_file():
            loi.append("Không thấy tệp video: %s" % d["video"])
        elif p.suffix.lower() not in (".mp4", ".mov", ".m4v", ".webm"):
            loi.append("Đuôi tệp %s không dùng được. Xuất lại thành .mp4 (H.264 + AAC)." % p.suffix)
        else:
            if p.suffix.lower() != ".mp4":
                canh.append("Đuôi %s: nên dùng .mp4 (H.264 + AAC)." % p.suffix)
            size = p.stat().st_size
            if size == 0:
                loi.append("Tệp video rỗng.")
            else:
                if g.get("max_mb") and size > g["max_mb"] * 1048576:
                    loi.append("Tệp %.2f MB, quá mức %s trong kiểm (%g MB)." % (size / 1048576, ten_nen, g["max_mb"]))
                try:
                    kh = p.resolve()
                    if kh not in tep_cache:
                        tep_cache[kh] = doc_video(kh)
                    v = tep_cache[kh]
                except LoiBang as e:
                    loi.append("Không kiểm được video: %s." % e)
                    v = None
                if v:
                    ch = gh.get("chung", {})
                    if v["cao"] <= 0 or abs(v["rong"] / v["cao"] - ch.get("ti_le_doc", 0.5625)) > ch.get("sai_so_ti_le", 0.02):
                        loi.append("Không đúng khung dọc 9:16 (video %dx%d)." % (v["rong"], v["cao"]))
                    elif v["rong"] < 720:
                        canh.append("Độ phân giải thấp (%dx%d), nên từ 720x1280 trở lên." % (v["rong"], v["cao"]))
                    if g.get("max_giay") and v["giay"] > g["max_giay"]:
                        loi.append("Dài %.0f giây, quá mức %s (%d giây)." % (v["giay"], ten_nen, g["max_giay"]))
                    if g.get("min_giay") and v["giay"] < g["min_giay"]:
                        loi.append("Ngắn %.1f giây, dưới mức %s (%s giây)." % (v["giay"], ten_nen, g["min_giay"]))
                    if not v["co_tieng"]:
                        canh.append("Video không có đường tiếng.")
                    if v["codec_v"] and v["codec_v"] not in ("h264", "hevc"):
                        canh.append("Mã hoá hình là %s, nên dùng H.264." % v["codec_v"])
                    if not d["_nhac_khong"] and not v["co_tieng"] and d["ten_nhac"]:
                        canh.append("Khai có nhạc nhưng video không có tiếng.")
    # chữ
    if nen == "youtube":
        kiem_chu("Tiêu đề", d["tieu_de"], g.get("tieu_de_toi_thieu"), g.get("tieu_de_max"), loi, True, True)
        kiem_chu("Mô tả", d["mo_ta"], g.get("mo_ta_toi_thieu"), g.get("mo_ta_max"), loi, True, True)
    elif nen == "facebook":
        kiem_chu("Tiêu đề", d["tieu_de"], g.get("tieu_de_toi_thieu"), None, loi, True)
        kiem_chu("Mô tả", d["mo_ta"], g.get("mo_ta_toi_thieu"), None, loi, True)
        tong = len(nfc(d["tieu_de"])) + len(nfc(d["mo_ta"])) + 2
        if g.get("loi_kem_max") and tong > g["loi_kem_max"]:
            loi.append("Tiêu đề và mô tả ghép lại %d ký tự, quá mức %d của Reels." % (tong, g["loi_kem_max"]))
        if not nfc(d["trang"]):
            loi.append("Facebook phải ghi tên Trang hoặc nick cần đăng (cột trang). Máy đối chiếu tên này trước khi bấm Đăng.")
    elif nen == "zalo":
        kiem_chu("Tiêu đề", d["tieu_de"], None, None, loi, False)
        kiem_chu("Mô tả", d["mo_ta"], None, None, loi, False)
        tong = len(nfc(d["tieu_de"])) + len(nfc(d["mo_ta"])) + 1
        if g.get("loi_kem_max") and tong > g["loi_kem_max"]:
            loi.append("Lời kèm %d ký tự, quá mức %d của Zalo." % (tong, g["loi_kem_max"]))
        if not nfc(d["nhom"]):
            loi.append("Zalo phải ghi tên nhóm hoặc tên người nhận (cột nhom), đúng từng chữ.")
    if nen != "youtube" and nfc(d["che_do"]) and d["_che_do"] == "cong-khai":
        canh.append("Cột che_do chỉ có tác dụng với YouTube, bị bỏ qua ở %s." % ten_nen)
    # nhạc
    if not nfc(d["ten_nhac"]):
        loi.append("Chưa khai nhạc nền: ghi khong nếu không dùng nhạc, hoặc ghi tên bài.")
    elif not d["_nhac_khong"]:
        if len(nfc(d["ten_nhac"])) < 3:
            loi.append("Tên nhạc quá ngắn.")
        if len(nfc(d["nguon_nhac"])) < 3:
            loi.append("Có nhạc \"%s\" nhưng chưa ghi nguồn hoặc giấy phép (cột nguon_nhac)." % nfc(d["ten_nhac"])[:40])
        if RE_GIU_CHO.search(d["ten_nhac"]) or RE_GIU_CHO.search(d["nguon_nhac"]):
            loi.append("Tên nhạc hoặc nguồn nhạc còn ký hiệu giữ chỗ.")
    # nhãn AI
    if d["_ai"] == "co":
        canh.append("Khai có nội dung AI: máy không bật được nhãn AI của nền tảng, nên dòng này KHÔNG tự đăng khi đến giờ (để đăng tay).")
    return loi, canh


def kiem_bang(rows, goc, gh, bay_gio, lich_dir=None, tep_cache=None, lich_su=None, bang=None):
    """Kiểm cả bảng (gồm luật giờ và luật giữa các dòng). Mỗi dòng gắn d['_loi'], d['_canh'].
    Trả danh sách lỗi chung (không thuộc riêng dòng nào)."""
    tep_cache = {} if tep_cache is None else tep_cache
    ch = gh.get("chung", {})
    chung = []
    for d in rows:
        d["_loi"], d["_canh"] = kiem_dong(d, goc, gh, tep_cache)
        d["_sha"] = None
        if d["video"]:
            p = duong_video(goc, d["video"])
            if p.is_file() and p.stat().st_size > 0:
                try:
                    d["_sha"] = sha256_tep(p)
                except OSError:
                    pass
    # giờ
    gioi_han_ngay = int(ch.get("so_ngay_toi_da", 7))
    cuoi = bay_gio + datetime.timedelta(days=gioi_han_ngay)
    for d in rows:
        g = d["_gio"]
        if g is None:
            continue
        if g <= bay_gio:
            d["_loi"].append("Giờ đăng %s đã qua (bây giờ là %s)." % (g.strftime("%d/%m %H:%M"), bay_gio.strftime("%d/%m %H:%M")))
        elif g > cuoi:
            d["_loi"].append("Giờ đăng %s xa hơn %d ngày kể từ bây giờ, ngoài lịch %d ngày." % (g.strftime("%d/%m %H:%M"), gioi_han_ngay, gioi_han_ngay))
    # trùng giờ (mọi nền tảng, vì máy đăng từng bài một)
    gap = datetime.timedelta(minutes=int(ch.get("khoang_cach_phut", 15)))
    co_gio = sorted([d for d in rows if d["_gio"]], key=lambda x: x["_gio"])
    for a, b in zip(co_gio, co_gio[1:]):
        if b["_gio"] - a["_gio"] < gap:
            for d, o in ((a, b), (b, a)):
                d["_loi"].append("Trùng giờ với dòng %d (%s): hai bài cách nhau dưới %d phút. Máy đăng từng bài một, bài YouTube có thể mất cả chục phút."
                                 % (o["_stt"], o["_gio"].strftime("%d/%m %H:%M"), int(gap.total_seconds() // 60)))
    # tối đa mỗi ngày mỗi nền tảng
    toi_da = int(ch.get("toi_da_moi_ngay_moi_nen_tang", 3))
    dem = {}
    for d in co_gio:
        if d["_nen"]:
            dem.setdefault((d["_nen"], d["_gio"].date()), []).append(d)
    for (nen, ngay), ds in dem.items():
        if len(ds) > toi_da:
            for d in ds:
                d["_loi"].append("%s ngày %s có %d bài, quá mức %d bài mỗi ngày mỗi nền tảng (tự động hoá đăng nhiều dễ bị nền tảng hạn chế tài khoản)."
                                 % (NEN_TEN[nen], ngay.strftime("%d/%m"), len(ds), toi_da))
    # trùng video (cùng nền tảng): theo nội dung tệp, không theo tên
    theo = {}
    for d in rows:
        if d["_sha"] and d["_nen"]:
            theo.setdefault((d["_sha"], d["_nen"]), []).append(d)
    for (sha, nen), ds in theo.items():
        if len(ds) > 1:
            for d in ds:
                o = [x for x in ds if x is not d]
                d["_loi"].append("Trùng video với dòng %s (cùng nội dung tệp, đăng lên %s hai lần)." % (", ".join(str(x["_stt"]) for x in o), NEN_TEN[nen]))
    # trùng tiêu đề (cảnh báo)
    tt = {}
    for d in rows:
        if d["_nen"] and nfc(d["tieu_de"]):
            tt.setdefault((d["_nen"], nfc(d["tieu_de"]).casefold()), []).append(d)
    for ds in tt.values():
        if len(ds) > 1:
            for d in ds:
                d["_canh"].append("Tiêu đề giống dòng %s (cùng nền tảng)." % ", ".join(str(x["_stt"]) for x in ds if x is not d))
    # đã đăng trước đó (lịch sử)
    for d in rows:
        if d["_sha"] and d["_nen"] and lich_su:
            for h in lich_su:
                cung_dong = bang is not None and h.get("bang") == str(Path(bang).resolve()) and h["ma"] == d["_ma"]
                if h["sha256"] == d["_sha"] and h["nen"] == d["_nen"] and not cung_dong:
                    d["_loi"].append("Video này đã đăng lên %s lúc %s (bảng %s, dòng mã %s). Đăng lại sẽ trùng." % (NEN_TEN[d["_nen"]], h["luc"][:16].replace("T", " "), Path(h.get("bang") or "?").name, h["ma"]))
                    break
    # mã dòng trùng (hai dòng y hệt)
    ma_dem = {}
    for d in rows:
        ma_dem.setdefault(d["_ma"], []).append(d)
    for ds in ma_dem.values():
        if len(ds) > 1:
            for d in ds:
                d["_loi"].append("Dòng giống hệt dòng %s (cùng video, nền tảng, giờ)." % ", ".join(str(x["_stt"]) for x in ds if x is not d))
    return chung


# ------------------------------------------------------------------ thư mục lịch, trạng thái, nhật ký
def thu_muc_lich(bang):
    b = Path(bang).resolve()
    return b.with_name(b.stem + ".lich")


def doc_json(p, mac_dinh):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return mac_dinh


def ghi_json(p, du_lieu):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_name(p.name + ".tam")
    with open(tam, "w", encoding="utf-8", newline="\n") as f:
        json.dump(du_lieu, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tam, p)


def doc_trang_thai(ld):
    return doc_json(Path(ld) / "trang-thai.json", {})


def dat_trang_thai(ld, ma, trang_thai, ghi_chu="", luc=None, **them):
    tt = doc_trang_thai(ld)
    cu = tt.get(ma, {})
    luc = luc or datetime.datetime.now()
    tt[ma] = {"trang_thai": trang_thai, "luc": luc.isoformat(timespec="seconds"), "ghi_chu": ghi_chu[:300],
              "lan": int(cu.get("lan", 0)) + (1 if trang_thai in ("da-dang", "loi-can-kiem", "chua-dang-nhap") else 0), **them}
    ghi_json(Path(ld) / "trang-thai.json", tt)


def ghi_nhat_ky(duong, tieu, dong):
    duong = Path(duong)
    duong.parent.mkdir(parents=True, exist_ok=True)
    moi = not duong.exists()
    with open(duong, "a", encoding="utf-8-sig" if moi else "utf-8", newline="") as f:
        w = csv.writer(f)
        if moi:
            w.writerow(tieu)
        w.writerow(dong)


def doc_lich_su():
    p = BASE / "lich-da-dang.csv"
    if not p.is_file():
        return []
    try:
        with open(p, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def ghi_lich_su(nen, sha, ten_video, ma, bang):
    ghi_nhat_ky(BASE / "lich-da-dang.csv", ["luc", "nen", "sha256", "video", "ma", "bang"],
                [datetime.datetime.now().isoformat(timespec="seconds"), nen, sha, ten_video, ma, str(Path(bang).resolve())])


# ------------------------------------------------------------------ khoá chống chạy chồng
def pid_con_song(pid):
    """Còn sống không. KHÔNG dùng os.kill(pid, 0) trên Windows: ở đó nó có thể kết thúc tiến trình."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            ma = ctypes.c_ulong()
            if not k.GetExitCodeProcess(h, ctypes.byref(ma)):
                return False
            return ma.value == 259              # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class Khoa:
    """Khoá bằng tệp (tạo độc quyền). Khoá cũ của tiến trình đã chết hoặc quá 6 giờ thì tự dọn."""
    HAN_CU = 6 * 3600

    def __init__(self, ld):
        self.p = Path(ld) / "khoa.json"
        self.co = False
        self.dang_giu = ""

    def lay(self):
        self.p.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                fd = os.open(str(self.p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                cu = doc_json(self.p, {})
                tuoi = datetime.datetime.now().timestamp() - float(cu.get("luc", 0) or 0)
                if (not pid_con_song(cu.get("pid"))) or tuoi > self.HAN_CU:
                    try:
                        self.p.unlink()
                    except OSError:
                        pass
                    continue
                self.dang_giu = "pid %s từ %s" % (cu.get("pid"), datetime.datetime.fromtimestamp(float(cu.get("luc", 0))).strftime("%H:%M:%S"))
                return False
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"pid": os.getpid(), "luc": datetime.datetime.now().timestamp()}, f)
            self.co = True
            return True
        return False

    def tra(self):
        if self.co:
            try:
                self.p.unlink()
            except OSError:
                pass
            self.co = False
