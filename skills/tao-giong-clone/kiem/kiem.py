# -*- coding: utf-8 -*-
"""Bộ kiểm của tao-giong-clone. Một lệnh:  python kiem/kiem.py   (Mac: python3)

  --json tep.json   ghi kết quả từng mã ra JSON
  --giu             giữ thư mục tạm để xem
  --that            thử cả TẠO GIỌNG THẬT (cần môi trường đã cài bộ giọng, chạy vài phút, tải model nếu máy chưa có)
  --py-giong PY     Python của môi trường bộ giọng (mặc định: biến TAO_GIONG_PY, rồi ~/TaoGiong/.venv)

Cách thử: các tính năng chạy qua script thật (subprocess) trên dữ liệu trong vi-du/. Phần không cần model (bảng sửa từ,
quy tắc đọc, soát bảng, số đo tín hiệu) chạy thật hoàn toàn. Phần cần model giọng (hàng chờ, nghe lại bằng chữ, tạo lại câu
lệch) chạy bằng ĐỘNG CƠ THỬ (TAO_GIONG_DONG_CO=thu): không phải giọng người, chỉ để thử đường chạy; giọng thật chỉ thử khi có --that.
"""
import sys
sys.dont_write_bytecode = True
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
import wave
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL / "scripts"
VI_DU = SKILL / "vi-du"
MO_RONG = SCRIPTS / "tao_giong_mo_rong.py"
CO_BAN = SCRIPTS / "tao_giong.py"
HE = "windows" if sys.platform.startswith("win") else "mac" if sys.platform == "darwin" else "linux"
KQ = []


def ghi(ma, ten, kq, ly_do=""):
    KQ.append(dict(ma=ma, ten=ten, ket_qua=kq, ly_do=ly_do, he_dieu_hanh=HE))
    nhan = {"ĐẠT": "ĐẠT      ", "CHƯA ĐẠT": "CHƯA ĐẠT ", "BỎ QUA": "BỎ QUA   "}[kq]
    print("%s %s %s%s" % (nhan, ma, ten, (": " + ly_do) if ly_do else ""), flush=True)


class Loi(Exception):
    pass


def can(dk, msg):
    if not dk:
        raise Loi(msg)


def chay(args, han=300, py=None, env=None, cwd=None):
    e = dict(os.environ)
    e.pop("PYTHONDONTWRITEBYTECODE", None)       # để chứng minh script tự không ghi __pycache__
    e.update(PYTHONIOENCODING="utf-8", TAO_GIONG_NHA=str(NHA), TAO_GIONG_DONG_CO="thu")
    e.update(env or {})
    r = subprocess.run([py or sys.executable] + [str(a) for a in args], capture_output=True, timeout=han, env=e, cwd=cwd or str(TMP))
    return r.returncode, (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")


def dem_pycache():
    return [p for p in SKILL.rglob("__pycache__")]


def thu(ma, ten, ham):
    try:
        ham()
        ghi(ma, ten, "ĐẠT")
    except Loi as e:
        ghi(ma, ten, "CHƯA ĐẠT", str(e)[:400])
    except subprocess.TimeoutExpired as e:
        ghi(ma, ten, "CHƯA ĐẠT", "quá hạn giờ: %s" % " ".join(map(str, e.cmd[-4:]))[:200])
    except Exception as e:
        ghi(ma, ten, "CHƯA ĐẠT", "%s: %s" % (type(e).__name__, e))


def doc_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def wav_dai(p):
    with wave.open(str(p), "rb") as w:
        return w.getnframes() / w.getframerate()


def sha(p):
    return hashlib.sha1(Path(p).read_bytes()).hexdigest()


def doc_ra(out):
    return [m.group(1).strip() for m in re.finditer(r"^\s+đọc: (.*)$", out, re.M)]


def ghi_wav(p, x, sr=24000):
    import numpy as np
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def noi_am_tiet(n, dai=0.2, nghi=0.04, bien=0.6, sr=24000):
    import numpy as np
    ds = []
    for i in range(n):
        m = int(dai * sr)
        t = np.arange(m) / sr
        env = np.sin(np.pi * np.arange(m) / m) ** 0.5
        ds += [(np.sin(2 * np.pi * (130 + 9 * i) * t) + 0.5 * np.sin(2 * np.pi * (260 + 18 * i) * t)) * env * bien, np.zeros(int(nghi * sr))]
    return np.concatenate([np.zeros(int(0.15 * sr))] + ds + [np.zeros(int(0.2 * sr))]).astype("float32")


# ================================================================== các phép kiểm
BANG = lambda *t: [x for n in t for x in ("--bang", str(VI_DU / n))]
COT = ["--cot", "viet=Thương hiệu,doc=Đọc là"]


def l1():
    r, out = chay([CO_BAN, "mau", VI_DU / "mau-giong-may.wav", "--ten", "x"])
    can(r != 0 and "DỪNG" in out, "Phần cơ bản phải dừng khi chưa có cờ xác nhận giọng (mã %s): %s" % (r, out[:200]))
    can(not (NHA / "mau" / "x.wav").exists(), "mẫu bị lưu dù chưa xác nhận")


def l2():
    can(shutil.which("ffmpeg"), "thiếu ffmpeg trong PATH")
    r, out = chay([CO_BAN, "mau", VI_DU / "mau-giong-may.wav", "--ten", "thu", "--xac-nhan-giong-cua-minh", "--chu",
                   (VI_DU / "mau-giong-may.txt").read_text(encoding="utf-8")], han=300)
    can(r == 0 and "Đã lưu mẫu 'thu'" in out, "lệnh mau lỗi: %s" % out[-300:])
    r, out = chay([CO_BAN, "ds"])
    can(r == 0 and "thu" in out.split(), "lệnh ds không liệt kê mẫu: %s" % out[:200])


def l3():
    dong = [x.strip() for x in (VI_DU / "loi.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    dong += ["Dùng Wi-Fi và USB để nối ffmpeg.", "Tổng 3.000 người, giảm 15%."]
    tep = TMP / "loi-l3.txt"
    tep.write_text("\n".join(dong), encoding="utf-8")
    code = ("import sys, json; sys.dont_write_bytecode = True; sys.path.insert(0, %r); import tao_giong as L; "
            "b = L.doc_bang(%r); print(json.dumps([L.chu_doc(l, b) for l in %r], ensure_ascii=False))" % (str(SCRIPTS), str(VI_DU / "bang-sua-tu.json"), dong))
    r, out = chay(["-c", code])
    can(r == 0, "không chạy được hàm cơ bản: %s" % out[-200:])
    co_ban = json.loads(out.strip().splitlines()[-1])
    r, out = chay([MO_RONG, "xem-chu", tep, "--bang", VI_DU / "bang-sua-tu.json", "--quy-tac", "khong"])
    can(r == 0, "xem-chu lỗi: %s" % out[-300:])
    mo_rong = doc_ra(out)
    can(mo_rong == co_ban, "Phần mở rộng (không quy tắc) khác phần cơ bản:\nMở rộng  %s\nCơ bản  %s" % (mo_rong, co_ban))


def p1():
    tep = TMP / "loi-p1.txt"
    tep.write_text("Mở Zalo rồi xem TikTok qua Wi-Fi.\nẢnh 1920x1080 chạy 5 m/s.\nSEO khác seo.\nCắm USB và dùng ffmpeg.\n", encoding="utf-8")
    r, out = chay([MO_RONG, "xem-chu", tep] + BANG("bang-chung.json", "bang-rieng.csv", "bang-ghi-chu.txt") + COT)
    can(r == 0, "xem-chu lỗi: %s" % out[-300:])
    mong = ["Mở da lô rồi xem tích tóc qua oai phai.",
            "Ảnh một nghìn chín trăm hai mươi nhân một nghìn không trăm tám mươi chạy năm mét trên giây.",
            "Ét e o khác seo.",
            "Cắm u ét bê và dùng ép ép em pếch."]
    can(doc_ra(out) == mong, "chữ đọc sai:\n%s\nmong đợi:\n%s" % ("\n".join(doc_ra(out)), "\n".join(mong)))
    chua = [x for x in out.splitlines() if x.startswith("Mục bảng chưa khớp")]
    can(len(chua) == 1 and "bang-rieng.csv: YouTube" in chua[0] and "bang-rieng.csv: Zalo" not in chua[0], "báo mục chưa khớp sai: %s" % chua)
    # thứ tự ưu tiên: bảng đứng trước thắng
    a = TMP / "uu-tien-a.json"
    b = TMP / "uu-tien-b.json"
    a.write_text(json.dumps([["Zalo", "da lô"]], ensure_ascii=False), encoding="utf-8")
    b.write_text(json.dumps([["Zalo", "gia lô"]], ensure_ascii=False), encoding="utf-8")
    r, o1 = chay([MO_RONG, "xem-chu", "--cau", "Mở Zalo.", "--bang", a, "--bang", b])
    r2, o2 = chay([MO_RONG, "xem-chu", "--cau", "Mở Zalo.", "--bang", b, "--bang", a])
    can(doc_ra(o1) == ["Mở da lô."] and doc_ra(o2) == ["Mở gia lô."], "bảng đứng trước chưa thắng: %s | %s" % (doc_ra(o1), doc_ra(o2)))
    # bảng dựng sẵn trong gói
    r, out = chay([MO_RONG, "xem-chu", "--cau", "Gửi email qua Gmail cho CEO.", "--bang-mau", "cong-nghe", "--bang-mau", "van-phong"])
    can(r == 0 and doc_ra(out) == ["Gửi i meo qua gờ meo cho xi i ô."], "bảng dựng sẵn: %s" % doc_ra(out))
    r, out = chay([MO_RONG, "kiem-bang", "--bang-mau", "cong-nghe", "--bang-mau", "van-phong"])
    can(r == 0 and " 0 lỗi" in out, "bảng dựng sẵn không qua soát: %s" % out[-300:])


def p2():
    tep = TMP / "loi-p2.txt"
    tep.write_text("Họp lúc 14h30 ngày 25/12/2026.\nVé 500k, hoặc 1.500.000đ, gọi 0900 000 001.\n"
                   "Rộng 25m2, nặng 2,5kg, ổ 16GB, trời 30°C.\nDùng API và CEO.\nTừ tháng 11/2026 đến ngày 5/4, lúc 9:05.\nTổng 3.000 người.\n", encoding="utf-8")
    r, out = chay([MO_RONG, "xem-chu", tep, "--quy-tac", "tat-ca"])
    can(r == 0, "xem-chu lỗi: %s" % out[-300:])
    mong = ["Họp lúc mười bốn giờ ba mươi phút ngày hai mươi lăm tháng mười hai năm hai nghìn không trăm hai mươi sáu.",
            "Vé năm trăm nghìn, hoặc một triệu năm trăm nghìn đồng, gọi không chín không không, không không không, không không một.",
            "Rộng hai mươi lăm mét vuông, nặng hai phẩy năm ki lô gam, ổ mười sáu ghi ga bai, trời ba mươi độ xê.",
            "Dùng a pê i và xê e o.",
            "Từ tháng mười một năm hai nghìn không trăm hai mươi sáu đến ngày năm tháng tư, lúc chín giờ lẻ năm phút.",
            "Tổng ba nghìn người."]
    can(doc_ra(out) == mong, "chữ đọc sai:\n%s\nmong đợi:\n%s" % ("\n".join(doc_ra(out)), "\n".join(mong)))
    r, out2 = chay([MO_RONG, "xem-chu", tep, "--quy-tac", "khong"])
    can(doc_ra(out2) != doc_ra(out) and "không có quy tắc" in out2, "tắt quy tắc chưa có tác dụng")
    r, out3 = chay([MO_RONG, "xem-chu", tep])      # mặc định: không bật viết tắt
    can("Dùng API và CEO." in doc_ra(out3), "mặc định không được tự đọc chữ hoa từng chữ cái: %s" % doc_ra(out3)[3])
    r, out4 = chay([MO_RONG, "xem-chu", "--cau", "x", "--quy-tac", "bay-ba"])
    can(r == 2 and "quy tắc lạ" in out4, "quy tắc lạ phải bị chặn (mã %s): %s" % (r, out4[:150]))


def p3():
    xau = TMP / "bang-xau.json"
    xau.write_text(json.dumps([
        {"viet": "Zalo", "doc": ""},
        {"viet": "(chua dong", "doc": "x", "kieu": "mau"},
        {"viet": "Excel", "doc": "ếch xeo"}, {"viet": "excel", "doc": "ếch xe lờ"},
        {"viet": "Word", "doc": "oớt", "mau_sac": "do"},
        {"viet": "Slack", "doc": "slách", "kieu": "lung-tung"},
    ], ensure_ascii=False), encoding="utf-8")
    r, out = chay([MO_RONG, "kiem-bang", xau])
    can(r == 1, "bảng xấu phải trả mã 1, nhận %s" % r)
    for mong in ("chưa có chữ đọc", "sai cú pháp", "hai chữ đọc khác nhau", "khoá lạ", "kiểu khớp lạ"):
        can(mong in out, "không bắt được lỗi \"%s\":\n%s" % (mong, out))
    csv_la = TMP / "bang-cot-la.csv"
    csv_la.write_text("Tên ứng dụng,Cách gọi\nZalo,da lô\n", encoding="utf-8-sig")
    r, out = chay([MO_RONG, "kiem-bang", csv_la])
    can(r == 1 and "cột lạ" in out and "--cot" in out, "cột CSV lạ phải dừng và chỉ cách nối: %s" % out[:300])
    r, out = chay([MO_RONG, "kiem-bang", csv_la, "--cot", "viet=Tên ứng dụng,doc=Cách gọi"])
    can(r == 0 and " 0 lỗi" in out, "nối cột bằng --cot phải qua: %s" % out[:300])
    r, out = chay([MO_RONG, "kiem-bang"] + [str(VI_DU / "bang-chung.json"), str(VI_DU / "bang-ghi-chu.txt")])
    can(r == 0, "bảng mẫu phải qua soát: %s" % out[-300:])
    r, out = chay([MO_RONG, "lo", VI_DU / "lo" / "01-chao.txt", "--mau", "thu", "--ra-goc", TMP / "ra-bang-xau", "--bang", xau])
    can(r == 1 and "LỖI" in out and not (TMP / "ra-bang-xau" / "01-chao").exists(), "lo phải dừng khi bảng có lỗi (mã %s)" % r)


RA_LO = None


def p4():
    global RA_LO
    can((NHA / "mau" / "thu.dong-y.txt").is_file(), "chưa có mẫu thử (L2 chưa đạt)")
    RA_LO = TMP / "ra-lo"
    r, out = chay([MO_RONG, "lo", VI_DU / "lo", "--mau", "thu", "--ra-goc", RA_LO, "--tu-nghe"] + BANG("bang-chung.json", "bang-rieng.csv", "bang-ghi-chu.txt") + COT, han=600)
    can(r == 2, "mong mã 2 (có một câu lệch cố ý), nhận %s:\n%s" % (r, out[-500:]))
    can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out, "thiếu khối tóm tắt")
    can("3 tệp lời, 3 xong, 0 lỗi, 0 chưa chạy. Tổng 11 câu xong, tạo mới 11, đã có sẵn 0, câu máy nghe thấy lệch: 1." in out, "khối tóm tắt sai số:\n%s" % out[-700:])
    dem = {"01-chao": 4, "02-huong-dan": 4, "03-ban-tin": 3}
    for ten, n in dem.items():
        d = RA_LO / ten
        can(len(list((d / "cau").glob("*.wav"))) == n, "%s: số tệp câu khác %d" % (ten, n))
        can(wav_dai(d / "noi.wav") > 0.5 * n, "%s: noi.wav quá ngắn" % ten)
        can((d / "bao-cao.md").is_file() and (d / "so.json").is_file(), "%s: thiếu bao-cao.md hoặc so.json" % ten)
    so = doc_json(RA_LO / "01-chao" / "so.json")
    docs = " | ".join(v["doc"] for v in so.values())
    can("ép ép em pếch" in docs and "mười bốn giờ ba mươi phút" in docs and "không chín không không" in docs, "chữ đọc trong so.json sai: %s" % docs)
    st = doc_json(RA_LO / "hang-cho.json")
    can([v["trang_thai"] for v in st["viec"]] == ["xong"] * 3, "hang-cho.json: %s" % [v["trang_thai"] for v in st["viec"]])
    can((RA_LO / "tong-ket.md").read_text(encoding="utf-8").count("| xong |") == 3, "tong-ket.md sai")


def p5():
    thu_muc = TMP / "lo-p5"
    thu_muc.mkdir()
    shutil.copy(VI_DU / "lo" / "01-chao.txt", thu_muc / "01-chao.txt")
    (thu_muc / "02-trong.txt").write_text("", encoding="utf-8")
    (thu_muc / "03-ok.txt").write_text("Câu một.\nCâu hai.\n", encoding="utf-8")
    ra = TMP / "ra-p5a"
    r, out = chay([MO_RONG, "lo", thu_muc, "--mau", "thu", "--ra-goc", ra])
    can(r == 1, "có tệp lỗi thì mã phải là 1, nhận %s" % r)
    st = {v["id"]: v for v in doc_json(ra / "hang-cho.json")["viec"]}
    can(st["02-trong"]["trang_thai"] == "loi" and "trống" in st["02-trong"]["thong_bao"], "tệp trống không báo lỗi: %s" % st["02-trong"])
    can(st["01-chao"]["trang_thai"] == "xong" and st["03-ok"]["trang_thai"] == "xong", "tệp lỗi làm dừng tệp khác: %s" % {k: v["trang_thai"] for k, v in st.items()})
    can("Lỗi 02-trong" in out, "tóm tắt không nêu tệp lỗi")
    # hết hạn mềm rồi chạy lại
    dai = TMP / "dai.txt"
    dai.write_text("\n".join("Câu số %d dài hơn một chút." % i for i in range(1, 21)), encoding="utf-8")
    ra2 = TMP / "ra-p5b"
    r, out = chay([MO_RONG, "lo", dai, "--mau", "thu", "--ra-goc", ra2, "--han", "2"], env=dict(TAO_GIONG_THU_CHAM="0.3"))
    can(r == 4 and "CHƯA XONG" in out and "Đang dở dai: đã tạo thêm" in out, "hết hạn mềm phải trả mã 4, nhận %s:\n%s" % (r, out[-400:]))
    xong1 = len(list((ra2 / "dai" / "cau").glob("*.wav")))
    can(0 < xong1 < 20, "sau khi dừng phải còn dở dang, có %d câu" % xong1)
    r, out = chay([MO_RONG, "lo", dai, "--mau", "thu", "--ra-goc", ra2], env=dict(TAO_GIONG_THU_CHAM="0.01"))
    can(r == 0 and ("tạo mới %d, đã có sẵn %d" % (20 - xong1, xong1)) in out, "chạy lại phải chỉ làm phần chưa xong (có sẵn %d):\n%s" % (xong1, out[-400:]))
    h = {f.name: sha(f) for f in (ra2 / "dai" / "cau").glob("*.wav")}
    r, out = chay([MO_RONG, "lo", dai, "--mau", "thu", "--ra-goc", ra2])
    can(r == 0 and "0 cần chạy, 1 đã xong từ trước" in out, "chạy lần thứ ba phải không làm gì: %s" % out[-300:])
    can(h == {f.name: sha(f) for f in (ra2 / "dai" / "cau").glob("*.wav")}, "chạy lần ba làm đổi tệp")
    # bị giết giữa chừng
    ra3 = TMP / "ra-p5c"
    e = dict(os.environ)
    e.update(PYTHONIOENCODING="utf-8", TAO_GIONG_NHA=str(NHA), TAO_GIONG_DONG_CO="thu", TAO_GIONG_THU_CHAM="0.3")
    e.pop("PYTHONDONTWRITEBYTECODE", None)
    p = subprocess.Popen([sys.executable, str(MO_RONG), "lo", str(dai), "--mau", "thu", "--ra-goc", str(ra3)], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    while time.time() - t0 < 60 and len([f for f in (ra3 / "dai" / "cau").glob("*.wav") if ".l" not in f.name]) < 4:
        time.sleep(0.2)
    p.kill()
    p.wait()
    mot = len([f for f in (ra3 / "dai" / "cau").glob("*.wav") if ".l" not in f.name])
    can(0 < mot < 20, "giết giữa chừng mà có %d câu hoàn chỉnh" % mot)
    r, out = chay([MO_RONG, "lo", dai, "--mau", "thu", "--ra-goc", ra3], env=dict(TAO_GIONG_THU_CHAM="0.01"))
    can(r == 0 and ("đã có sẵn %d" % mot) in out, "chạy tiếp sau khi bị giết lỗi:\n%s" % out[-300:])
    can(len(list((ra3 / "dai" / "cau").glob("*.wav"))) == 20 and not list((ra3 / "dai" / "cau").glob("*.l*.wav")), "sau chạy tiếp phải đủ 20 câu, không còn tệp dở")


def dung_thu_muc_tin_hieu(ra, mau):
    """mau: danh sách (doc, mảng âm thanh). Trả đường dẫn thư mục theo đúng cấu trúc của lệnh lo."""
    so = {}
    for i, (doc, x) in enumerate(mau, 1):
        ten = "%03d_%s" % (i, hashlib.sha1(doc.encode()).hexdigest()[:8])
        ghi_wav(ra / "cau" / (ten + ".wav"), x)
        so[ten] = dict(i=i, cau=doc, doc=doc, dai_s=round(len(x) / 24000, 2), diem=None, nghe=None)
    (ra / "so.json").write_text(json.dumps(so, ensure_ascii=False), encoding="utf-8")


def p6():
    import numpy as np
    bt = [noi_am_tiet(6) for _ in range(5)]
    ra = TMP / "ra-tin-hieu"
    mau = [("Một hai ba bốn năm sáu", x) for x in bt]
    mau.append(("Một hai ba bốn năm sáu bảy tám chín mười", noi_am_tiet(10, dai=0.05, nghi=0.01)))            # 6: quá nhanh
    mau.append(("Một hai ba bốn năm sáu bảy tám chín mười mười một mười hai",
                np.concatenate([noi_am_tiet(6), np.zeros(int(1.0 * 24000), "float32"), noi_am_tiet(6)])))        # 7: lặng giữa
    mau.append(("Một hai ba bốn năm sáu", np.clip(noi_am_tiet(6, bien=0.9), -1, 1)))                            # 8: vỡ tiếng
    rng = np.random.default_rng(1)
    mau.append(("Một hai ba bốn năm sáu", (rng.standard_normal(60000) * 1e-4).astype("float32")))                # 9: câm
    mau.append(("Một hai ba bốn năm sáu", noi_am_tiet(6, bien=0.012)))                                           # 10: nhỏ
    dung_thu_muc_tin_hieu(ra, mau)
    r, out = chay([MO_RONG, "nghe-lai", ra, "--khong-nghe"])
    can(r == 2, "mong mã 2 (có câu lệch), nhận %s:\n%s" % (r, out[-400:]))
    kq = doc_json(ra / "nghe-lai.json")["cau"]
    ma = {c["i"]: sorted(t["ma"] for t in c["tin"]) for c in kq}
    mong = {1: [], 2: [], 3: [], 4: [], 5: [], 6: ["nhanh"], 7: ["lang-giua"], 8: ["vo-tieng"], 9: ["cam"], 10: ["to-nho"]}
    can(ma == mong, "mã tín hiệu sai:\nnhận   %s\nmong đợi %s" % (ma, mong))
    can("Câu 6" in (ra / "bao-cao-nghe-lai.md").read_text(encoding="utf-8") and "Câu 10 (chỉ lưu ý)" in (ra / "bao-cao-nghe-lai.md").read_text(encoding="utf-8"), "bao-cao-nghe-lai.md thiếu câu lệch hoặc lưu ý")
    can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "4 câu lệch: câu số 6, 7, 8, 9" in out, "khối tóm tắt sai:\n%s" % out[-500:])
    ra2 = TMP / "ra-tin-hieu-tot"
    dung_thu_muc_tin_hieu(ra2, mau[:5])
    r, out = chay([MO_RONG, "nghe-lai", ra2, "--khong-nghe"])
    can(r == 0 and "0 câu lệch" in out, "thư mục toàn câu tốt phải mã 0 (nhận %s):\n%s" % (r, out[-300:]))


def p7():
    can((NHA / "mau" / "thu.dong-y.txt").is_file(), "chưa có mẫu thử (L2 chưa đạt)")
    loi = TMP / "loi-p7.txt"
    loi.write_text("Hôm nay dùng ffmpeg và USB để ghép video.\nĐây là câu bình thường thôi.\n", encoding="utf-8")
    ra = TMP / "ra-p7"
    r, out = chay([MO_RONG, "lo", loi, "--mau", "thu", "--ra-goc", ra, "--tu-nghe", "--so-lan", "1"])
    can(r == 2, "mong mã 2, nhận %s:\n%s" % (r, out[-300:]))
    d = ra / "loi-p7"
    r, out = chay([MO_RONG, "nghe-lai", d])
    can(r == 2 and "1 câu lệch: câu số 1." in out, "nghe-lai phải báo 1 câu lệch (mã %s):\n%s" % (r, out[-400:]))
    c = doc_json(d / "nghe-lai.json")["cau"][0]
    can(any(l["loai"] == "đổi" and "ffmpeg" in l["goc"] and "ép em pếch" in l["nghe"] for l in c["lech_chu"]), "diff từ sai: %s" % c["lech_chu"])
    can(("ffmpeg", "từ nước ngoài") in [tuple(x) for x in c["tu_nghi"]] and ("USB", "viết tắt") in [tuple(x) for x in c["tu_nghi"]], "từ nghi sai: %s" % c["tu_nghi"])
    dx = doc_json(d / "de-xuat-bang.json")
    can([x["viet"] for x in dx] == ["ffmpeg"] and dx[0]["doc"] == "", "đề xuất phải chỉ có ffmpeg, doc để trống: %s" % dx)
    r, out = chay([MO_RONG, "kiem-bang", d / "de-xuat-bang.json"])
    can(r == 1 and "chưa có chữ đọc" in out, "đề xuất chưa điền phải bị soát chặn: %s" % out[:200])
    dx[0]["doc"] = "ép ép em pếch"
    (d / "de-xuat-bang.json").write_text(json.dumps(dx, ensure_ascii=False), encoding="utf-8")
    r, out = chay([MO_RONG, "lo", loi, "--mau", "thu", "--ra-goc", ra, "--tu-nghe", "--so-lan", "1", "--bang", d / "de-xuat-bang.json"])
    can(r == 0 and "câu máy nghe thấy lệch: 0" in out and "tạo mới 1" in out, "điền đề xuất rồi chạy lại phải hết lệch và chỉ tạo lại 1 câu (mã %s):\n%s" % (r, out[-400:]))
    r, out = chay([MO_RONG, "nghe-lai", d, "--nguong", "0.999"])
    can(r == 0, "sau khi sửa bảng phải không còn lệch ngay cả ngưỡng 0.999 (mã %s):\n%s" % (r, out[-300:]))


def p8():
    can(RA_LO is not None and (RA_LO / "03-ban-tin" / "so.json").is_file(), "chưa có kết quả P4")
    d = RA_LO / "03-ban-tin"
    truoc = {f.name: sha(f) for f in (d / "cau").glob("*.wav")}
    noi0 = sha(d / "noi.wav")
    r, out = chay([MO_RONG, "nghe-lai", d, "--sua-lech", "--mau", "thu"])
    can(r == 0 and "Đã tạo lại câu số: 3." in out and "0 câu lệch" in out, "sửa lệch (mã %s):\n%s" % (r, out[-500:]))
    sau = {f.name: sha(f) for f in (d / "cau").glob("*.wav")}
    doi = [k for k in sau if sau[k] != truoc.get(k)]
    can(len(sau) == 3 and len(doi) == 1 and doi[0].startswith("003_"), "chỉ câu lệch được tạo lại, nhưng đổi: %s" % doi)
    can(sha(d / "noi.wav") != noi0, "noi.wav chưa ghép lại")
    so = doc_json(d / "so.json")
    can(so[doi[0][:-4]].get("vong") == 1 and so[doi[0][:-4]]["diem"] >= 0.85, "so.json chưa ghi vòng sửa: %s" % so[doi[0][:-4]])
    r, out = chay([MO_RONG, "nghe-lai", d])
    can(r == 0, "kiểm lại sau sửa phải sạch (mã %s)" % r)


def p9():
    can((NHA / "mau" / "thu.dong-y.txt").is_file(), "chưa có mẫu thử (L2 chưa đạt)")
    nguoc = TMP / "nguoc.json"
    nguoc.write_text(json.dumps({"ca pê hai một năm": "KP215", "ba phẩy năm ki lô gam": "3,5kg", "mười bốn giờ ba mươi phút": "14h30"}, ensure_ascii=False), encoding="utf-8")
    bang = TMP / "bang-kp.json"
    bang.write_text(json.dumps([["KP215", "ca pê hai một năm"]], ensure_ascii=False), encoding="utf-8")
    loi = TMP / "loi-p9.txt"
    loi.write_text("Hôm nay mình giới thiệu máy pha cà phê KP215.\nMáy nặng 3,5kg và họp lúc 14h30.\nDùng ffmpeg để ghép.\n", encoding="utf-8")
    e = dict(TAO_GIONG_THU_NGHE_NGUOC=str(nguoc))
    ra = TMP / "ra-p9"
    r, out = chay([MO_RONG, "lo", loi, "--mau", "thu", "--ra-goc", ra, "--tu-nghe", "--so-lan", "2", "--bang", bang], env=e)
    can(r == 2 and "câu máy nghe thấy lệch: 1." in out, "chỉ câu ffmpeg (đọc sai thật) được lệch, mã %s:\n%s" % (r, out[-500:]))
    d = ra / "loi-p9"
    so = sorted(doc_json(d / "so.json").values(), key=lambda v: v["i"])
    can("KP215" in so[0]["nghe"] and "3,5kg" in so[1]["nghe"] and "14h30" in so[1]["nghe"], "máy thử phải nghe ra dạng chữ số: %s" % [v["nghe"] for v in so])
    for v in so[:2]:
        can(v["diem_chu_doc"] < 0.85 and v["diem"] >= 0.95 and v["khop_theo"] == "chu-viet-goc",
            "câu %d: so thẳng chữ đọc %.2f (phải dưới 0,85 để ca có thật), điểm cuối %.2f, khớp theo %s" % (v["i"], v["diem_chu_doc"], v["diem"], v["khop_theo"]))
    can(so[2]["diem"] < 0.85 and so[2]["khop_theo"] == "chu-doc", "câu đọc sai thật phải vẫn lệch: %s" % so[2])
    can("khớp theo chữ viết gốc (máy nghe ghi số hoặc viết tắt)" in (d / "bao-cao.md").read_text(encoding="utf-8"), "bao-cao.md thiếu dòng khớp theo chữ viết gốc")
    r, out = chay([MO_RONG, "nghe-lai", d], env=e)      # tự dùng lại bảng của lần chạy lo
    can(r == 2 and "1 câu lệch: câu số 3." in out, "nghe-lai: chỉ câu 3 lệch (mã %s):\n%s" % (r, out[-500:]))
    kq = doc_json(d / "nghe-lai.json")["cau"]
    can([c["khop_theo"] for c in kq] == ["chu-viet-goc", "chu-viet-goc", "chu-doc"], "khop_theo sai: %s" % [c["khop_theo"] for c in kq])
    can("Khớp theo chữ viết gốc" in (d / "bao-cao-nghe-lai.md").read_text(encoding="utf-8"), "bao-cao-nghe-lai.md thiếu dòng khớp theo chữ viết gốc")
    can([x["viet"] for x in doc_json(d / "de-xuat-bang.json")] == ["ffmpeg"], "đề xuất phải chỉ có ffmpeg, không có KP215 (đã có trong bảng)")
    truoc = {f.name: sha(f) for f in (d / "cau").glob("*.wav")}
    r, out = chay([MO_RONG, "nghe-lai", d, "--sua-lech", "--mau", "thu", "--so-lan", "2"], env=e)
    sau = {f.name: sha(f) for f in (d / "cau").glob("*.wav")}
    doi = [k for k in sau if sau[k] != truoc.get(k)]
    can(r == 2 and "1 câu lệch: câu số 3." in out and all(k.startswith("003_") for k in doi) and len(sau) == 3 and "Câu số 3 còn lệch" in out,
        "--sua-lech chỉ đụng câu 3 (đọc sai thật nên còn lệch, mã %s, đổi %s):\n%s" % (r, doi, out[-500:]))


def p10():
    can((NHA / "mau" / "thu.dong-y.txt").is_file(), "chưa có mẫu thử (L2 chưa đạt)")
    loi = TMP / "loi-p10.txt"
    loi.write_text("Câu này cố tình lệch để thử máy bắt.\nCâu thứ hai bình thường thôi.\n", encoding="utf-8")
    e = dict(TAO_GIONG_THU_LECH_MAI="1")
    ra = TMP / "ra-p10"
    cmd = [MO_RONG, "lo", loi, "--mau", "thu", "--ra-goc", ra, "--tu-nghe", "--so-lan", "1"]
    r, out = chay(cmd, env=e)
    can(r == 2, "lo phải báo lệch (mã %s)" % r)
    d = ra / "loi-p10"
    r, out = chay([MO_RONG, "nghe-lai", d, "--sua-lech", "--mau", "thu", "--so-lan", "2"], env=e)
    can(r == 2 and "Câu số 1 còn lệch sau khi đã tạo lại hết số lần cho phép" in out and ".wav" in out and "--chap-nhan 1" in out and "bảng sửa từ" in out,
        "hết số lần sửa phải in bước tiếp rõ (mã %s):\n%s" % (r, out[-900:]))
    r, out = chay([MO_RONG, "nghe-lai", d, "--chap-nhan", "9"], env=e)
    can(r == 2 and "không có câu số 9" in out, "số câu không có phải bị từ chối: %s" % out[:200])
    r, out = chay([MO_RONG, "nghe-lai", d, "--chap-nhan", "1"], env=e)
    can(r == 0 and "người dùng đã nghe và chấp nhận" in out, "ghi chấp nhận (mã %s): %s" % (r, out[:300]))
    cn = doc_json(d / "chap-nhan.json")
    can(len(cn) == 1 and list(cn.values())[0]["i"] == 1 and "người dùng đã nghe và chấp nhận" in list(cn.values())[0]["ghi"], "chap-nhan.json sai: %s" % cn)
    r, out = chay([MO_RONG, "nghe-lai", d], env=e)
    can(r == 0 and "0 câu lệch; đã chấp nhận: câu số 1" in out, "sau chấp nhận phải hết báo lệch (mã %s):\n%s" % (r, out[-300:]))
    r, out = chay(cmd, env=e)
    can(r == 0 and "câu máy nghe thấy lệch: 0." in out, "lo chạy lại cũng không báo lại (mã %s):\n%s" % (r, out[-300:]))


def p11():
    r, out = chay([MO_RONG, "xem-chu", VI_DU / "lo" / "01-chao.txt", VI_DU / "lo" / "02-huong-dan.txt", "--quy-tac", "khong"])
    can(r == 0 and len(doc_ra(out)) == 8 and "== 01-chao" in out and "== 02-huong-dan" in out, "xem-chu hai tệp (mã %s): %s" % (r, out[-300:]))
    r, out = chay([MO_RONG, "xem-chu", VI_DU / "lo", "--quy-tac", "khong"])
    can(r == 0 and len(doc_ra(out)) == 11, "xem-chu thư mục phải ra 11 câu, nhận %d (mã %s)" % (len(doc_ra(out)), r))
    r, out = chay([MO_RONG, "xem-chu", VI_DU / "lo" / "01-chao.txt", "--cau", "Thêm một câu."])
    can(r == 0 and len(doc_ra(out)) == 5, "xem-chu tệp cộng --cau")
    ra = TMP / "ra-xem-truoc"
    r, out = chay([MO_RONG, "lo", VI_DU / "lo", "--mau", "khong-co-mau-nay", "--ra-goc", ra, "--xem-truoc"])
    can(r == 0 and "CẢNH BÁO: chưa có mẫu giọng 'khong-co-mau-nay': lưu mẫu trước khi tạo thật" in out and "cần tạo 4" in out and not ra.exists(),
        "xem trước khi chưa có mẫu phải mã 0, có cảnh báo, không tạo thư mục (mã %s):\n%s" % (r, out[-400:]))
    r, out = chay([MO_RONG, "lo", VI_DU / "lo", "--mau", "khong-co-mau-nay", "--ra-goc", ra])
    can(r == 1 and "Chưa có mẫu giọng" in out and not ra.exists(), "tạo thật khi chưa có mẫu phải dừng (mã %s)" % r)


def p12():
    """Lệnh Bước tiếp in đúng Python và tệp mã như người dùng gọi, không phân giải liên kết."""
    lk = TMP / "lien-ket"
    lk.mkdir()
    py = str(Path(sys.executable))
    py_goi, script_goi, e_them = py, str(MO_RONG), {}
    try:
        (lk / "py-lk").symlink_to(py)
        (lk / "scripts-lk").symlink_to(SCRIPTS, target_is_directory=True)
        script_goi = str(lk / "scripts-lk" / "tao_giong_mo_rong.py")
        py_goi = str(lk / "py-lk")
        e_them = {"TAO_GIONG_PY": py_goi}                # Python trên Mac chạy qua lớp khởi động nên không tự biết đường dẫn đã gọi
        # Python của một môi trường ảo gọi qua liên kết nằm ngoài môi trường thì mất thư viện: khi đó gọi Python trực tiếp, vẫn thử tệp mã qua liên kết
        thu_lk = subprocess.run([py_goi, "-c", "import numpy"], capture_output=True, timeout=60)
        if thu_lk.returncode != 0:
            py_goi, e_them = py, {}
    except (OSError, NotImplementedError, subprocess.SubprocessError):
        pass
    lenh_thu = [["xem-chu", "--cau", "Họp lúc 14h30"], ["kiem-bang", str(VI_DU / "bang-chung.json")],
                ["lo", str(VI_DU / "lo"), "--mau", "khong-co-mau-nay", "--ra-goc", str(TMP / "ra-p12"), "--xem-truoc"]]
    for lenh_ in lenh_thu:
        e = dict(os.environ, PYTHONIOENCODING="utf-8", TAO_GIONG_NHA=str(NHA), **e_them)
        e.pop("PYTHONDONTWRITEBYTECODE", None)
        r = subprocess.run([py_goi, script_goi] + lenh_, capture_output=True, timeout=120, env=e)
        txt = (r.stdout or b"").decode("utf-8", "replace")
        dong = [x for x in txt.splitlines() if "Bước tiếp" in x or x.startswith("Chạy thật")]
        can(r.returncode == 0 and dong, "%s: không in dòng bước tiếp (mã %s): %s" % (lenh_[0], r.returncode, txt[-300:]))
        can('"%s" "%s"' % (py_goi, script_goi) in dong[0], "%s: dòng bước tiếp phải có bằng Python và tệp mã đã gọi (%s, %s), nhận: %s" % (lenh_[0], py_goi, script_goi, dong[0][:300]))
    # môi trường ảo mặc định ~/TaoGiong/.venv nằm sau một thư mục liên kết: phải in đường dẫn qua liên kết, không in đường dẫn thật
    try:
        that = TMP / "venv-that"
        r = subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(that)], capture_output=True, timeout=300)
        nha = TMP / "home-gia"
        (nha / "TaoGiong").mkdir(parents=True)
        (nha / "TaoGiong" / ".venv").symlink_to(that, target_is_directory=True)
    except (OSError, NotImplementedError, subprocess.SubprocessError):
        return
    if r.returncode != 0:
        return
    goi = str(nha / "TaoGiong" / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    # môi trường ảo vừa dựng có thể không thấy numpy (khi bộ kiểm chạy bằng Python của một môi trường ảo khác): chỉ đường tới numpy đang dùng
    try:
        if subprocess.run([goi, "-c", "import numpy"], capture_output=True, timeout=60).returncode != 0:
            noi_np = subprocess.run([sys.executable, "-c", "import numpy, os; print(os.path.dirname(os.path.dirname(numpy.__file__)))"],
                                    capture_output=True, timeout=60).stdout.decode("utf-8", "replace").strip()
            noi_sp = subprocess.run([goi, "-c", "import site; print(site.getsitepackages()[0])"],
                                    capture_output=True, timeout=60).stdout.decode("utf-8", "replace").strip()
            if noi_np and noi_sp:
                (Path(noi_sp) / "kiem-numpy.pth").write_text(noi_np + "\n", encoding="utf-8")
        if subprocess.run([goi, "-c", "import numpy"], capture_output=True, timeout=60).returncode != 0:
            return                                       # không dựng được môi trường thử có numpy: bỏ phần này, phần trên đã kiểm
    except (OSError, subprocess.SubprocessError):
        return
    e = dict(os.environ, PYTHONIOENCODING="utf-8", TAO_GIONG_NHA=str(NHA), HOME=str(nha), USERPROFILE=str(nha))
    e.pop("PYTHONDONTWRITEBYTECODE", None)
    e.pop("TAO_GIONG_PY", None)
    r = subprocess.run([goi, str(MO_RONG), "xem-chu", "--cau", "Họp lúc 14h30"], capture_output=True, timeout=120, env=e)
    txt = (r.stdout or b"").decode("utf-8", "replace")
    dong = [x for x in txt.splitlines() if "Bước tiếp" in x]
    can(r.returncode == 0 and dong and ('"%s" "' % goi) in dong[0], "môi trường ảo sau liên kết: phải in %s, nhận: %s" % (goi, (dong or [txt[-300:]])[0][:300]))


def l4():
    can(not dem_pycache(), "có __pycache__ trong thư mục skill: %s" % dem_pycache())


def t1(py_giong):
    can(py_giong and Path(py_giong).is_file(), "không thấy Python của môi trường bộ giọng: %s" % py_giong)
    nha = TMP / "nha-that"
    e = dict(TAO_GIONG_NHA=str(nha), TAO_GIONG_DONG_CO="that", PYTHONDONTWRITEBYTECODE="1")
    r, out = chay([CO_BAN, "mau", VI_DU / "mau-giong-may.wav", "--ten", "thu", "--xac-nhan-giong-cua-minh", "--chu",
                   (VI_DU / "mau-giong-may.txt").read_text(encoding="utf-8")], py=py_giong, env=e, han=600)
    can(r == 0, "lưu mẫu: %s" % out[-300:])
    loi = TMP / "loi-that.txt"
    loi.write_text("Xin chào các bạn.\nCuộc họp bắt đầu lúc 14h30 ngày 25/12.\n", encoding="utf-8")
    ra = TMP / "ra-that"
    r, out = chay([MO_RONG, "lo", loi, "--mau", "thu", "--ra-goc", ra, "--tu-nghe", "--so-lan", "2", "--han", "3000"], py=py_giong, env=e, han=3600)
    can(r in (0, 2), "lo giọng thật mã %s:\n%s" % (r, out[-600:]))
    d = ra / "loi-that"
    ws = sorted((d / "cau").glob("*.wav"))
    can(len(ws) == 2 and all(wav_dai(w) > 0.5 for w in ws), "thiếu tệp giọng hoặc quá ngắn")
    so = doc_json(d / "so.json")
    can(all((v["nghe"] or "").strip() for v in so.values()), "bộ nghe chữ không trả chữ")
    r, out = chay([MO_RONG, "nghe-lai", d], py=py_giong, env=e, han=3600)
    can(r in (0, 2) and "Nghe chữ: đã làm" in out, "nghe-lai giọng thật mã %s:\n%s" % (r, out[-400:]))
    print("      (giọng thật) điểm khớp: %s; nhịp giây/âm tiết: %s" % (
        [v["diem"] for v in so.values()], [c["tin_hieu"]["nhip"] for c in doc_json(d / "nghe-lai.json")["cau"]]))


def main():
    global TMP, NHA
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--giu", action="store_true")
    ap.add_argument("--that", action="store_true")
    ap.add_argument("--py-giong", default=os.environ.get("TAO_GIONG_PY", ""))
    a = ap.parse_args()
    TMP = Path(tempfile.mkdtemp(prefix="tg-kiem-"))
    NHA = TMP / "nha"
    try:
        try:
            r = subprocess.run([sys.executable, "-c", "import numpy"], capture_output=True, timeout=60)
            co_numpy = r.returncode == 0
        except Exception:
            co_numpy = False
        ds = [("L1", "Cơ bản: vẫn chặn khi chưa xác nhận giọng", l1), ("L2", "Cơ bản: lưu mẫu và liệt kê mẫu", l2), ("L3", "Chữ đọc của phần mở rộng khớp phần cơ bản khi không dùng tính năng mở rộng", l3),
              ("P1", "Bảng sửa từ mở rộng: nhiều tệp JSON/CSV/TXT, ba kiểu khớp, thứ tự ưu tiên, bảng dựng sẵn", p1),
              ("P2", "Quy tắc đọc ngày, giờ, tiền, số điện thoại, đơn vị, số lớn, viết tắt", p2),
              ("P3", "Soát bảng sửa từ bắt lỗi và chặn lệnh chạy", p3),
              ("P4", "Chạy hàng loạt nhiều tệp lời, một lần nạp, báo cáo tổng", p4),
              ("P5", "Hàng chờ: lỗi một tệp không dừng cả lô, hết hạn và bị giết đều chạy tiếp được", p5),
              ("P6", "Nghe lại bằng số đo tín hiệu (không cần model)", p6),
              ("P7", "Nghe lại bằng chữ: chỉ ra từ lệch, đề xuất bảng, điền xong hết lệch", p7),
              ("P8", "Tạo lại riêng các câu lệch", p8),
              ("P9", "Chấm điểm cả theo chữ viết gốc: máy nghe ghi KP215, 3,5kg, 14h30 không bị tính lệch, đọc sai thật vẫn lệch", p9),
              ("P10", "Hết số lần tạo lại vẫn lệch: in bước tiếp rõ, ghi chấp nhận câu đã nghe bằng tai", p10),
              ("P11", "xem-chu nhận nhiều tệp và thư mục; lo --xem-truoc chạy khi chưa có mẫu giọng", p11),
              ("P12", "Dòng Bước tiếp in đúng Python và tệp mã người dùng đã gọi (không phân giải liên kết)", p12)]
        if not co_numpy:
            for ma, ten, _ in ds:
                ghi(ma, ten, "BỎ QUA", "thiếu thư viện numpy cho Python này (pip install numpy, hoặc dùng ~/skill-venv)")
        else:
            for ma, ten, f in ds:
                if ma in ("P4", "P5", "P7", "P8", "P9", "P10", "L2") and not shutil.which("ffmpeg"):
                    ghi(ma, ten, "BỎ QUA", "thiếu ffmpeg trong PATH (lệnh lưu mẫu cần)")
                    continue
                thu(ma, ten, f)
        thu("L4", "Chạy xong không để __pycache__ trong thư mục skill", l4)
        if a.that:
            py = a.py_giong or str(Path.home() / "TaoGiong" / (".venv/Scripts/python.exe" if HE == "windows" else ".venv/bin/python"))
            if Path(py).is_file():
                thu("T1", "Tạo giọng thật bằng bộ giọng OmniVoice, nghe lại bằng bộ nghe chữ", lambda: t1(py))
            else:
                ghi("T1", "Tạo giọng thật bằng bộ giọng OmniVoice", "BỎ QUA", "chưa có môi trường bộ giọng (%s); chưa thử tạo giọng thật" % py)
        else:
            ghi("T1", "Tạo giọng thật bằng bộ giọng OmniVoice", "BỎ QUA", "chưa bật --that; chưa thử tạo giọng thật")
    finally:
        if not a.giu:
            shutil.rmtree(TMP, ignore_errors=True)
        else:
            print("Giữ thư mục tạm: %s" % TMP)
    d = sum(1 for k in KQ if k["ket_qua"] == "ĐẠT")
    c = sum(1 for k in KQ if k["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for k in KQ if k["ket_qua"] == "BỎ QUA")
    print("KẾT QUẢ: %d ĐẠT, %d CHƯA ĐẠT, %d BỎ QUA" % (d, c, b))
    if a.json:
        Path(a.json).write_text(json.dumps(KQ, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if c else 0)


if __name__ == "__main__":
    main()
