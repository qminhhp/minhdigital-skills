# -*- coding: utf-8 -*-
"""Canh nhiều website. Một tệp cấu hình liệt kê site và trang cần kiểm.

  python canh_nhieu.py mau --ra canh-website/cau-hinh.json          tạo tệp cấu hình mẫu
  python canh_nhieu.py bi-mat --tep ~/.canh-website-song/bi-mat.env  tạo tệp bí mật (token, mật khẩu) để người dùng tự điền
  python canh_nhieu.py xem cau-hinh.json                             soát cấu hình, chưa kiểm gì
  python canh_nhieu.py thu cau-hinh.json                             gửi tin thử qua Telegram và email (có chữ [THU])
  python canh_nhieu.py chay cau-hinh.json                            kiểm mọi site, báo nếu cần, ghi trang trạng thái
  python canh_nhieu.py dat-lich cau-hinh.json [--xac-nhan]           đặt lịch (mặc định chỉ xem trước)
  python canh_nhieu.py ds-lich | go-lich --ten ... [--xac-nhan]

Luật báo: hỏng thì chờ rồi kiểm lại, hỏng hai lần liền mới báo, sống lại báo đúng một tin.
Mỗi site có trạng thái riêng. Mã thoát: 0 mọi site sống, 1 có site hỏng, 2 cấu hình hoặc cách dùng sai,
3 có tin báo không gửi được, 5 đang có lần chạy khác giữ khoá quá lâu.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import datetime
import json
import os
import stat
import threading
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import canh_bao as B  # noqa: E402
import canh_chung as C  # noqa: E402
import canh_cau_hinh as CH  # noqa: E402
import canh_html as H  # noqa: E402
from canh_cau_hinh import lenh, q  # noqa: E402

UTC = datetime.timezone.utc
MAU_CAU_HINH = """{
  "_ghi_chu": "Khoá bắt đầu bằng dấu gạch dưới là ghi chú, máy bỏ qua. Token Telegram và mật khẩu email KHÔNG ghi ở đây.",
  "ten": "Các website của tôi",
  "han_giay": 20,
  "cho_lan_2_giay": 20,
  "nhac_lai_phut": 60,
  "du_lieu": "du-lieu-canh",
  "tep_bi_mat": "~/.canh-website-song/bi-mat.env",
  "_email_mau": {
    "_ghi_chu": "Muốn báo thêm qua email thì đổi tên khoá _email_mau thành email, điền máy chủ SMTP của bạn. Mật khẩu để trong biến môi trường hoặc tệp bí mật, tên biến ghi ở mat_khau_env.",
    "may_chu": "smtp.example.com",
    "cong": 587,
    "bao_mat": "starttls",
    "tai_khoan": "canh@example.com",
    "mat_khau_env": "CANH_SMTP_MAT_KHAU",
    "tu": "canh@example.com",
    "den": ["ban@example.com"]
  },
  "sites": [
    {
      "ten": "Trang mẫu thứ nhất",
      "chu": "Example Domain",
      "trang": ["https://example.com/"],
      "ten_mien": "example.com"
    },
    {
      "ten": "Trang mẫu thứ hai",
      "trang": [{"url": "https://example.org/", "chu": "Example Domain"}, "https://example.net/"]
    }
  ]
}
"""
MAU_BI_MAT = """# Tệp bí mật của canh-website-song. Chỉ điền giá trị sau dấu =, không để dấu nháy. Đừng gửi tệp này cho ai, đừng đưa vào kho mã.
# Telegram: lấy token từ @BotFather, chat id theo hướng dẫn trong SKILL.md.
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
# Mật khẩu SMTP, chỉ cần khi báo thêm qua email. Tên biến phải trùng khoá mat_khau_env trong cấu hình.
CANH_SMTP_MAT_KHAU=
"""


def loi(msg, ma=2):
    print("LỖI: " + msg)
    sys.exit(ma)


def gio_ngan(ts):
    return time.strftime("%H:%M %d/%m", time.localtime(ts))


def iso(dt):
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def tu_iso(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


def nap_cau_hinh(duong_dan):
    try:
        return CH.doc_cau_hinh(duong_dan)
    except CH.LoiCauHinh as e:
        CH.in_loi_cau_hinh(e)
        sys.exit(2)


# ------------------------------------------------------------------ khoá tệp và ghi nguyên tử
class KhoaBan(Exception):
    pass


class Khoa:
    """Khoá bằng tệp tạo kiểu O_EXCL. Lệnh thứ hai chờ lệnh thứ nhất xong (trợ lý hay phát nhiều lệnh cùng lúc)."""

    def __init__(self, duong, cho=600, cu=900):
        self.duong, self.cho, self.cu, self.fd = Path(duong), cho, cu, None

    def __enter__(self):
        t0 = time.time()
        while True:
            try:
                self.fd = os.open(str(self.duong), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self.fd, f"{os.getpid()} {int(time.time())}\n".encode())
                return self
            except FileExistsError:
                try:
                    if time.time() - self.duong.stat().st_mtime > self.cu:
                        self.duong.unlink()  # khoá của lần chạy đã chết
                        continue
                except OSError:
                    pass
                if time.time() - t0 > self.cho:
                    raise KhoaBan()
                time.sleep(0.25)

    def __exit__(self, *a):
        try:
            if self.fd is not None:
                os.close(self.fd)
            self.duong.unlink()
        except OSError:
            pass


def ghi_nguyen_tu(duong, noi_dung):
    duong = Path(duong)
    duong.parent.mkdir(parents=True, exist_ok=True)
    tam = duong.with_name(duong.name + f".{os.getpid()}.tmp")
    with open(tam, "w", encoding="utf-8", newline="\n") as f:
        f.write(noi_dung)
        f.flush()
        os.fsync(f.fileno())
    for lan in range(8):
        try:
            os.replace(tam, duong)
            return
        except PermissionError:  # Windows: tệp đích đang bị chương trình khác mở trong giây lát
            time.sleep(0.2 * (lan + 1))
    os.replace(tam, duong)


def doc_trang_thai(duong):
    duong = Path(duong)
    moi = {"phien_ban": 1, "sites": {}, "chung": {}}
    if not duong.exists():
        return moi, None
    try:
        st = json.loads(duong.read_text(encoding="utf-8"))
        if not isinstance(st, dict) or not isinstance(st.get("sites"), dict):
            raise ValueError("dạng lạ")
        st.setdefault("chung", {})
        return st, None
    except (ValueError, OSError):
        hong = duong.with_name(f"{duong.stem}.hong-{int(time.time())}.json")
        try:
            os.replace(duong, hong)
        except OSError:
            pass
        return moi, f"tệp trạng thái cũ hỏng, đã cất sang {hong.name} và bắt đầu lại"


def site_moi(now):
    return {"sap": False, "tu": 0, "nhac": 0, "tong_lan": 0, "tong_ok": 0, "tu_ngay": now, "lich_su": [], "su_co": [],
            "hien_tai": {}, "ssl": None, "ten_mien": None}


# ------------------------------------------------------------------ kiểm một site (chạy trong luồng riêng)
def _kiem_site(site, cfg, s_cu, ket):
    ten = site["ten"]
    try:
        t0 = time.time()
        han = cfg["han_giay"]
        kq = [C.kiem_trang(u, chu, han, site["ca"]) for u, chu in site["trang"]]
        hong = [i for i, x in enumerate(kq) if not x["ok"]]
        if hong:  # luật kiểm lại lần hai: hỏng thì chờ rồi kiểm lại, hỏng hai lần liền mới tính là hỏng
            time.sleep(cfg["cho_lan_2_giay"])
            for i in hong:
                kq[i] = C.kiem_trang(site["trang"][i][0], site["trang"][i][1], han, site["ca"])
                kq[i]["lan"] = 2
        res = {"ok": all(x["ok"] for x in kq), "trang": kq, "kiem_lai": bool(hong), "giay": round(time.time() - t0, 2), "ssl": None}
        # hạn SSL: đọc hạn chứng chỉ thật của máy chủ; không đọc quá thường xuyên
        if site["ssl"]:
            cu = s_cu.get("ssl") or {}
            if time.time() - cu.get("kiem_luc", 0) >= cfg["ssl_moi_phut"] * 60:
                ds, loi_ = [], []
                for host, cong in site["hosts"]:
                    try:
                        nb, na = C.doc_han_ssl(host, cong, min(han, 20))
                        ds.append({"host": host, "cong": cong, "han": iso(na), "con_ngay": C.so_ngay(na)})
                    except Exception as e:  # noqa: BLE001
                        loi_.append(f"{host}:{cong} {type(e).__name__}")
                res["ssl"] = {"kiem_luc": int(time.time()), "ds": ds, "loi": "; ".join(loi_) or None}
        ket[ten] = res
    except Exception as e:  # noqa: BLE001  một site lỗi máy không được kéo theo site khác
        ket[ten] = {"ok": False, "kiem_lai": False, "giay": 0, "ssl": None,
                    "trang": [{"url": "(cả site)", "ok": False, "ma": "LoiMayCanh:" + type(e).__name__, "giay": 0, "ly": ""}]}


def kiem_tat_ca(cfg, st):
    ket, ths = {}, []
    for site in cfg["sites"]:
        t = threading.Thread(target=_kiem_site, args=(site, cfg, st["sites"].get(site["ten"], {}), ket), daemon=True)
        t.start()
        ths.append((site, t))
    han_tong = time.time() + cfg["han_tong_giay"]
    for site, t in ths:
        t.join(max(0.0, han_tong - time.time()))
        if site["ten"] not in ket:
            ket[site["ten"]] = {"ok": False, "kiem_lai": False, "giay": cfg["han_tong_giay"], "ssl": None,
                                "trang": [{"url": "(cả site)", "ok": False, "ma": "QuaHanTong", "giay": cfg["han_tong_giay"],
                                           "ly": f"quá {cfg['han_tong_giay']} giây vẫn chưa kiểm xong (có thể mạng hoặc DNS treo)"}]}
    return ket


# ------------------------------------------------------------------ tin báo
def tin_sap(site, loi_trang, s, nhac_lai, now, tu_su_co=None):
    ten = site["ten"]
    # tin báo lần đầu ghi giờ PHÁT HIỆN lấy từ sổ trạng thái, không phải giờ gửi (khác nhau khi báo bù)
    tu_phat_hien = tu_su_co if (not nhac_lai and tu_su_co) else now
    dau = f"{ten} CÓ THỂ ĐANG SẬP ({gio_ngan(tu_phat_hien)})" + (" (nhắc lại)" if nhac_lai else "")
    dong = [dau] + [f"- {C.mo_ta_trang(x)}" for x in loi_trang]
    if nhac_lai:
        dong.append(f"Sập từ {gio_ngan(s['tu'])}, đã khoảng {(now - s['tu']) // 60} phút.")
    else:
        dong.append("Máy đã kiểm hai lần liên tiếp, cả hai đều hỏng.")
        if tu_su_co and now - tu_su_co >= 120:
            dong.append(f"Báo trễ vì lúc đó chưa có kênh báo nào hoặc tin chưa gửi được (gửi lúc {gio_ngan(now)}). Máy phát hiện hỏng từ {gio_ngan(tu_su_co)}.")
    return f"[Canh web] {ten}: có thể đang sập", "\n".join(dong)


def tin_song_lai(site, s, now):
    ten = site["ten"]
    return (f"[Canh web] {ten}: đã sống lại",
            f"{ten} sống lại ({gio_ngan(now)}). Sập từ {gio_ngan(s['tu'])}, khoảng {(now - s['tu']) // 60} phút.")


def muc_nguong(con_ngay, ds):
    khop = [t for t in sorted(set(ds) | {0}) if con_ngay <= t]
    return min(khop) if khop else None


def tin_ssl(site, host, han, con_ngay):
    ten = site["ten"]
    if con_ngay < 0:
        nd = f"{ten}: chứng chỉ SSL của {host} ĐÃ HẾT HẠN {-con_ngay} ngày trước (hạn {han[:10]}, giờ UTC). Khách vào web sẽ thấy cảnh báo. Gia hạn ngay."
    elif con_ngay == 0:
        nd = f"{ten}: chứng chỉ SSL của {host} còn dưới 1 ngày (hạn {han[:10]}, giờ UTC). Gia hạn ngay."
    else:
        nd = f"{ten}: chứng chỉ SSL của {host} còn {con_ngay} ngày (hạn {han[:10]}, giờ UTC). Cần gia hạn."
    return f"[Canh web] {ten}: chứng chỉ SSL sắp hết hạn", nd


def tin_ten_mien(site, mien, han, con_ngay):
    ten = site["ten"]
    if con_ngay < 0:
        nd = f"{ten}: tên miền {mien} ĐÃ HẾT HẠN {-con_ngay} ngày trước (hạn {han[:10]}). Gia hạn ở nơi đăng ký tên miền."
    elif con_ngay == 0:
        nd = f"{ten}: tên miền {mien} còn dưới 1 ngày (hạn {han[:10]}). Gia hạn ngay ở nơi đăng ký tên miền."
    else:
        nd = f"{ten}: tên miền {mien} còn {con_ngay} ngày (hạn {han[:10]}). Gia hạn ở nơi đăng ký tên miền."
    return f"[Canh web] {ten}: tên miền sắp hết hạn", nd


# ------------------------------------------------------------------ áp kết quả vào trạng thái
def ap_dung_site(site, cfg, s, kq, now, ev):
    ok = kq["ok"]
    s["tong_lan"] += 1
    s["tong_ok"] += 1 if ok else 0
    s["lich_su"].append([now, 1 if ok else 0, kq["giay"]])
    del s["lich_su"][:-cfg["lich_su_toi_da"]]
    for k in ("ssl", "ten_mien"):  # số ngày còn lại tính lại mỗi lần chạy từ hạn đã đọc
        if s.get(k) and s[k].get("han"):
            s[k]["con_ngay"] = C.so_ngay(tu_iso(s[k]["han"]))
    s["hien_tai"] = {"t": now, "ok": ok, "giay": kq["giay"], "trang": kq["trang"], "kiem_lai": kq["kiem_lai"]}
    loi_trang = [x for x in kq["trang"] if not x["ok"]]
    mo = s["su_co"][-1] if s["su_co"] and s["su_co"][-1].get("den") is None else None
    if not ok and mo is None:
        s["su_co"].append({"tu": now, "den": None, "ly": [C.mo_ta_trang(x) for x in loi_trang][:5]})
        del s["su_co"][:-50]
    elif not ok and mo is not None:
        mo["ly"] = [C.mo_ta_trang(x) for x in loi_trang][:5]
    elif ok and mo is not None:
        mo["den"] = now
    # luật báo: 1 tin cho mỗi sự cố, nhắc lại sau nhac_lai_phut, sống lại báo đúng một tin
    if not ok and (not s["sap"] or now - s.get("nhac", 0) >= cfg["nhac_lai_phut"] * 60):
        nhac = s["sap"]
        tu_su_co = s["su_co"][-1]["tu"] if s["su_co"] and s["su_co"][-1].get("den") is None else now
        tieu, nd = tin_sap(site, loi_trang, s, nhac, now, tu_su_co)

        def patch(s=s, now=now, tu_su_co=tu_su_co):
            s["tu"] = s["tu"] if s["sap"] else tu_su_co
            s["sap"] = True
            s["nhac"] = now
        ev.append({"loai": "nhac" if nhac else "sap", "site": site["ten"], "tieu": tieu, "nd": nd, "ap": patch})
    elif ok and s["sap"]:
        tieu, nd = tin_song_lai(site, s, now)

        def patch(s=s):
            s["sap"], s["tu"], s["nhac"] = False, 0, 0
        ev.append({"loai": "song_lai", "site": site["ten"], "tieu": tieu, "nd": nd, "ap": patch})

    # SSL
    if kq.get("ssl"):
        moi = kq["ssl"]
        cu = s.get("ssl") or {}
        if moi["ds"]:
            xau = min(moi["ds"], key=lambda x: x["con_ngay"])
            ban_ghi = {"kiem_luc": moi["kiem_luc"], "han": xau["han"], "con_ngay": xau["con_ngay"], "host": xau["host"], "loi": moi["loi"],
                       "nguong_da_bao": cu.get("nguong_da_bao")}
            if cu.get("han") and xau["han"] > cu["han"] and xau["host"] == cu.get("host"):
                ban_ghi["nguong_da_bao"] = None  # đã gia hạn: báo lại từ đầu cho kỳ hạn mới
            s["ssl"] = ban_ghi
        else:
            s["ssl"] = {**cu, "kiem_luc": moi["kiem_luc"], "loi": moi["loi"], "han": cu.get("han")}
    sl = s.get("ssl")
    if sl and sl.get("han") and kq.get("ssl") and kq["ssl"]["ds"]:
        muc = muc_nguong(sl["con_ngay"], site["ssl_ngay"])
        if muc is not None and (sl.get("nguong_da_bao") is None or muc < sl["nguong_da_bao"]):
            tieu, nd = tin_ssl(site, sl["host"], sl["han"], sl["con_ngay"])

            def patch(sl=sl, muc=muc):
                sl["nguong_da_bao"] = muc
            ev.append({"loai": "ssl", "site": site["ten"], "tieu": tieu, "nd": nd, "ap": patch})


def lam_ten_mien(site, cfg, s, st, now, ev, het_gio):
    """Tra hạn tên miền (RDAP) khi đến kỳ. Không tra được thì ghi lý do thật, không đoán."""
    mien = site["ten_mien"]
    if not mien:
        s["ten_mien"] = None
        return
    cu = s.get("ten_mien") or {}
    # lỗi tạm thì lần chạy sau tra lại sớm (15 phút); lỗi dứt khoát (đuôi không có RDAP, 404) thì chờ lâu
    chu_ky = 900 if cu.get("tam") else (cfg["ten_mien_moi_gio"] * 3600 if cu.get("han") else min(cfg["ten_mien_moi_gio"], 6) * 3600)
    if cu.get("mien") == mien and now - cu.get("kiem_luc", 0) < chu_ky:
        return
    if time.time() > het_gio:
        return  # hết ngân sách thời gian cho lần chạy này, để lần sau
    han_dt, ly, tam = None, None, False
    try:
        bs = st["chung"].get("rdap")
        if not bs or now - bs.get("lay_luc", 0) > 7 * 86400 or bs.get("nguon") != os.environ.get("CANH_RDAP_BOOTSTRAP", ""):
            bs = {"lay_luc": now, "nguon": os.environ.get("CANH_RDAP_BOOTSTRAP", ""), "dich": C.bootstrap_rdap(20)}
            st["chung"]["rdap"] = bs
        han_dt = C.tra_han_ten_mien(mien, bs["dich"], 20)
    except C.LoiTra as e:
        ly, tam = str(e), e.tam
    if han_dt is not None:
        con = C.so_ngay(han_dt)
        ban = {"mien": mien, "kiem_luc": now, "han": iso(han_dt), "con_ngay": con, "loi": None, "nguong_da_bao": cu.get("nguong_da_bao")}
        if cu.get("han") and ban["han"] > cu["han"]:
            ban["nguong_da_bao"] = None
        s["ten_mien"] = ban
        muc = muc_nguong(con, site["tm_ngay"])
        if muc is not None and (ban["nguong_da_bao"] is None or muc < ban["nguong_da_bao"]):
            tieu, nd = tin_ten_mien(site, mien, ban["han"], con)

            def patch(ban=ban, muc=muc):
                ban["nguong_da_bao"] = muc
            ev.append({"loai": "ten_mien", "site": site["ten"], "tieu": tieu, "nd": nd, "ap": patch})
    elif tam and cu.get("han"):  # lỗi tạm: giữ hạn đã tra được lần trước, ghi thêm lần tra gần nhất lỗi
        s["ten_mien"] = {**cu, "kiem_luc": now, "loi": ly, "tam": True}
    else:
        s["ten_mien"] = {"mien": mien, "kiem_luc": now, "han": None, "con_ngay": None, "loi": ly, "tam": tam}


# ------------------------------------------------------------------ nhật ký khi chạy theo lịch
def chuyen_nhat_ky(dd):
    p = Path(dd) / "lich.log"
    try:
        Path(dd).mkdir(parents=True, exist_ok=True)
        if p.exists() and p.stat().st_size > 512 * 1024:
            data = p.read_bytes()[-128 * 1024:]
            with open(p, "r+b") as f:
                f.seek(0)
                f.write(data)
                f.truncate()
        f = open(p, "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = f
        print(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} chạy theo lịch ---")
    except OSError:
        pass


# ------------------------------------------------------------------ lệnh chay
def dong_site(site, s, kq):
    ht = s.get("hien_tai", {})
    ok = ht.get("ok")
    ds = ht.get("trang", [])
    t = f"{site['ten']}: " + ("SỐNG" if ok else "HỎNG") + f", {sum(1 for x in ds if x['ok'])}/{len(ds)} trang đạt, {ht.get('giay', 0):.1f} giây"
    t += "\n    SSL: " + C.mo_ta_ssl(site, s.get("ssl"))[0]
    t += "\n    Tên miền: " + C.mo_ta_ten_mien(site, s.get("ten_mien"))[0]
    for x in ds:
        if not x["ok"]:
            t += f"\n    hỏng: {C.mo_ta_trang(x)}"
    return t


def cmd_chay(a):
    cfg = nap_cau_hinh(a.cau_hinh)
    dd = cfg["du_lieu"]
    if a.tu_lich:
        chuyen_nhat_ky(dd)
    nap, canh_bao = CH.nap_bi_mat(cfg)
    for x in canh_bao:
        print("CẢNH BÁO: " + x)
    dd.mkdir(parents=True, exist_ok=True)
    kenh = B.Kenh(cfg)
    try:
        khoa = Khoa(dd / "khoa.lock", cho=cfg["han_tong_giay"] * 3 + 60)
        khoa.__enter__()
    except KhoaBan:
        print("LỖI: đang có một lần chạy khác giữ khoá quá lâu. Chờ nó xong rồi chạy lại đúng lệnh này.")
        print("Lệnh chạy lại: " + lenh("chay", q(cfg["_duong"])))
        return 5
    try:
        t_bat_dau = time.time()
        st, canh = doc_trang_thai(dd / "trang-thai.json")
        if canh:
            print("CẢNH BÁO: " + canh)
        now = int(time.time())
        for ten in [t for t in st["sites"] if t not in {x["ten"] for x in cfg["sites"]}]:
            print(f"Ghi chú: bỏ trạng thái của site \"{ten}\" vì không còn trong cấu hình.")
            del st["sites"][ten]
        ket = kiem_tat_ca(cfg, st)
        now = int(time.time())
        ev = []
        for site in cfg["sites"]:
            s = st["sites"].setdefault(site["ten"], site_moi(now))
            ap_dung_site(site, cfg, s, ket[site["ten"]], now, ev)
        het_gio = time.time() + 60
        for site in cfg["sites"]:
            lam_ten_mien(site, cfg, st["sites"][site["ten"]], st, now, ev, het_gio)
        # gửi tin; chỉ ghi nhớ "đã báo" khi tin thật sự tới ít nhất một kênh, không tới thì lần sau thử lại
        da_gui, loi_gui, kenh_kq, chua_kenh = 0, 0, [], 0
        for e in ev:
            if a.khong_gui:  # chỉ in, không gửi và KHÔNG đánh dấu đã báo: lần chạy thật sau vẫn báo đủ
                print("[không gửi] " + e["tieu"] + "\n" + e["nd"])
                continue
            if not kenh.ten_kenh():  # chưa có kênh nào: tin CHƯA tới ai, không được coi là đã báo (có kênh sau này sẽ gửi ngay)
                print("[chưa gửi được cho ai: chưa cấu hình kênh báo] " + e["tieu"] + "\n" + e["nd"])
                chua_kenh += 1
                continue
            toi, kq = kenh.gui(e["tieu"], e["nd"])
            kenh_kq.append(f"{e['loai']} ({e['site']}): " + "; ".join(kq))
            if toi:
                e["ap"]()
                da_gui += 1
            else:
                loi_gui += 1
        st["tao_luc"] = st.get("tao_luc", now)
        st["cap_nhat"] = now
        ghi_nguyen_tu(dd / "trang-thai.json", json.dumps(st, ensure_ascii=False))
        ghi_nguyen_tu(cfg["trang_html"], H.dung_trang(cfg, st, now))
    finally:
        khoa.__exit__()
    # ---- khối báo cho người dùng
    n_hong = sum(1 for x in cfg["sites"] if not ket[x["ten"]]["ok"])
    print("\n===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    print(f"Kiểm lúc {time.strftime('%H:%M %d/%m/%Y', time.localtime(now))}: {len(cfg['sites'])} site, {len(cfg['sites']) - n_hong} sống, {n_hong} hỏng.")
    for site in cfg["sites"]:
        print("- " + dong_site(site, st["sites"][site["ten"]], ket[site["ten"]]))
    if ev:
        if a.khong_gui:
            print(f"Tin báo: {len(ev)} sự kiện, chỉ in ra màn hình (--khong-gui), chưa đánh dấu đã báo.")
        elif chua_kenh:
            print(f"Tin báo: {len(ev)} sự kiện cần báo, chưa gửi được cho ai: chưa cấu hình kênh báo. "
                  "Sự cố đang diễn ra vẫn tính là CHƯA báo: khi có kênh, lần chạy sau gửi ngay một tin cho mỗi sự cố.")
        else:
            print(f"Tin báo: {len(ev)} sự kiện cần báo, {da_gui} đã gửi tới kênh, {loi_gui} chưa gửi được (lần chạy sau sẽ thử lại).")
        for x in kenh_kq:
            print("  " + x)
    else:
        print("Tin báo: không có sự kiện nào cần báo lần này.")
    print("Kênh báo đang bật: " + (", ".join(kenh.ten_kenh()) if kenh.ten_kenh() else "chưa có kênh nào (chỉ in ra màn hình)"))
    print(f"Trang trạng thái: {cfg['trang_html']}")
    thu = st["chung"].get("thu") or {}
    chua = []
    if kenh.ten_kenh() and not thu.get("ok"):
        chua.append("chưa có lần gửi tin thử (lệnh thu) nào thành công, nên chưa biết người dùng có nhận được tin báo không")
    if not kenh.ten_kenh():
        chua.append("chưa có kênh báo nào (Telegram hoặc email) nên sự cố không báo được cho ai; trang trạng thái vẫn cập nhật")
    for x in chua:
        print("Chưa xác nhận: " + x)
    print("===== HẾT KHỐI =====")
    me = lenh("chay", q(cfg["_duong"]))
    print("Lệnh chạy lại: " + me)
    if loi_gui:
        print("Bước tiếp: có tin báo chưa gửi được. Báo người dùng, rồi kiểm kênh bằng: " + lenh("thu", q(cfg["_duong"])))
    elif chua_kenh:
        print("Bước tiếp: có sự cố chưa báo cho ai vì chưa có kênh báo. Báo người dùng site nào đang hỏng, hỏi họ muốn nhận tin qua Telegram hay email "
              "(SKILL.md, bước 4), rồi chạy lại đúng lệnh chay: máy gửi ngay tin cho sự cố đang diễn ra. Đừng sửa cấu hình cho máy báo \"sống\".")
    elif n_hong:
        print("Bước tiếp: báo người dùng site nào đang hỏng và lý do ở trên. Đừng sửa cấu hình cho máy báo \"sống\". Kiểm lại sau bằng: " + me)
    elif chua and kenh.ten_kenh():
        print("Bước tiếp: gửi tin thử và hỏi người dùng đã nhận chưa: " + lenh("thu", q(cfg["_duong"])))
    else:
        print("Bước tiếp: hỏi người dùng có muốn chạy tự động không. Nếu có, xem trước lịch (chưa tạo gì): "
              + lenh("dat-lich", q(cfg["_duong"]), "--moi-phut 5", nho="canh_nhieu.py"))
    return 3 if loi_gui else (1 if n_hong else 0)


# ------------------------------------------------------------------ lệnh xem
def mo_ta_kenh(cfg):
    dong, canh = [], []
    thieu = [k for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID") if not os.environ.get(k, "").strip()]
    if cfg["telegram"] is False:
        dong.append("Telegram: tắt (telegram = false trong cấu hình)")
    elif not thieu:
        dong.append("Telegram: có đủ TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID (không in giá trị)")
    else:
        dong.append("Telegram: chưa dùng, thiếu " + " và ".join(thieu))
    for bien, y in (("TELEGRAM_API_BASE", "tin Telegram sẽ đi tới máy chủ này, KHÔNG tới Telegram thật"),
                    ("CANH_RDAP_BOOTSTRAP", "tra hạn tên miền sẽ dùng danh sách RDAP này, không phải của IANA")):
        if os.environ.get(bien, "").strip():
            canh.append(f"đang đặt biến {bien} ({C.url_hien(os.environ[bien])}): {y}. Biến này chỉ để thử; dùng thật thì bỏ nó đi")
    em = cfg["email"]
    if not em:
        dong.append("Email: chưa khai khối \"email\" trong cấu hình")
    else:
        bien = em["mat_khau_env"]
        mk = "có" if os.environ.get(bien, "") else "CHƯA CÓ"
        dong.append(f"Email: máy chủ SMTP {em['may_chu']} cổng {em['cong']}, bảo mật {em['bao_mat']}, gửi từ {em['tu']} tới {', '.join(em['den'])}; "
                    + (f"tài khoản {em['tai_khoan']}, biến mật khẩu {bien}: {mk}" if em["tai_khoan"] else "không đăng nhập (không khai tai_khoan)"))
        if em["tai_khoan"] and mk == "CHƯA CÓ":
            canh.append(f"email cần mật khẩu trong biến {bien} (đặt biến môi trường hoặc ghi vào tệp bí mật) nhưng chưa có")
    return dong, canh


def cmd_xem(a):
    cfg = nap_cau_hinh(a.cau_hinh)
    nap, canh = CH.nap_bi_mat(cfg)
    kenh_dong, canh2 = mo_ta_kenh(cfg)
    canh += canh2
    n_trang = sum(len(s["trang"]) for s in cfg["sites"])
    tam = [f"{ten} ({p})" for p, ten in ((cfg["_duong"], "tệp cấu hình"), (cfg["du_lieu"], "thư mục dữ liệu"), (cfg["trang_html"], "trang trạng thái")) if CH.trong_thu_muc_tam(p)]
    if tam:
        canh.append("; ".join(tam) + " nằm trong thư mục tạm của hệ điều hành: lịch có thể không chạy (Mac: launchd không tin thư mục tạm) và bị dọn mất. Chuyển sang thư mục thường")
    thieu_bi_mat = bool(cfg["tep_bi_mat"] and not cfg["tep_bi_mat"].is_file())
    khong_kenh = not B.Kenh(cfg).ten_kenh()
    if khong_kenh:
        canh.append("chưa có kênh báo nào: hỏng thì chỉ in ra màn hình, không ai nhận tin")
    print("===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    print(f"Cấu hình: {cfg['_duong']}")
    print(f"Nhóm: {cfg['ten']}; {len(cfg['sites'])} site, {n_trang} trang. Hạn mỗi trang {cfg['han_giay']:g} giây; hỏng thì chờ {cfg['cho_lan_2_giay']:g} giây kiểm lại; nhắc lại sau {cfg['nhac_lai_phut']:g} phút.")
    for i, s in enumerate(cfg["sites"], 1):
        print(f"{i}. {s['ten']}")
        for u, chu in s["trang"]:
            print(f"   - {C.url_hien(u)}" + (f" (phải có chữ: {chu})" if chu else " (chỉ kiểm mã 200)"))
        print("   SSL: " + (("đọc hạn chứng chỉ của " + ", ".join(f"{h}:{p}" for h, p in s["hosts"])) if s["ssl"] else "không kiểm"))
        print("   Tên miền: " + (f"tra hạn {s['ten_mien']} bằng RDAP" if s["ten_mien"] else "không khai ten_mien nên không tra"))
    for x in kenh_dong:
        print(x)
    print(f"Tệp bí mật: " + (f"{cfg['tep_bi_mat']} ({'có, khoá có giá trị: ' + (', '.join(sorted(CH.doc_tep_bi_mat(cfg['tep_bi_mat']))) or 'chưa có khoá nào') if cfg['tep_bi_mat'].is_file() else 'chưa có'})" if cfg["tep_bi_mat"] else "không dùng"))
    print(f"Dữ liệu ghi vào: {cfg['du_lieu']}; trang trạng thái: {cfg['trang_html']}")
    for x in canh:
        print("CẢNH BÁO: " + x)
    print("===== HẾT KHỐI =====")
    ch = q(cfg["_duong"])
    if thieu_bi_mat or khong_kenh:
        print("Bước tiếp: hỏi người dùng muốn báo qua kênh nào (Telegram, email). Làm theo SKILL.md phần kênh báo, rồi chạy lại: " + lenh("xem", ch))
    else:
        print("Bước tiếp: gửi tin thử rồi hỏi người dùng đã nhận chưa: " + lenh("thu", ch))
    return 0


# ------------------------------------------------------------------ lệnh thu
def cmd_thu(a):
    cfg = nap_cau_hinh(a.cau_hinh)
    nap, canh = CH.nap_bi_mat(cfg)
    for x in canh:
        print("CẢNH BÁO: " + x)
    kenh = B.Kenh(cfg)
    ch = q(cfg["_duong"])
    if not kenh.ten_kenh():
        kd, _ = mo_ta_kenh(cfg)
        print("KHÔNG CÓ KÊNH NÀO ĐỂ THỬ:")
        for x in kd:
            print("  " + x)
        print("Bước tiếp: hỏi người dùng muốn dùng Telegram hay email, làm theo SKILL.md, rồi chạy lại: " + lenh("thu", ch))
        return 2
    tieu = f"[THU] Tin thử của canh-website-song ({cfg['ten']})"
    nd = (f"[THU] Tin thử từ máy canh website: nhóm \"{cfg['ten']}\", {len(cfg['sites'])} site. "
          f"Web không sập; đây chỉ là tin thử đường báo ({time.strftime('%H:%M %d/%m')}).")
    toi, kq = kenh.gui(tieu, nd)
    print("===== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG =====")
    for x in kq:
        print("Tin thử qua " + x)
    print("Hỏi người dùng: bạn có thấy tin có chữ [THU] chưa?" if toi else "Chưa tin nào tới được. Xem dòng LỖI ở trên.")
    print("===== HẾT KHỐI =====")
    try:
        with Khoa(cfg["du_lieu"] / "khoa.lock", cho=120):
            st, _ = doc_trang_thai(cfg["du_lieu"] / "trang-thai.json")
            st["chung"]["thu"] = {"luc": int(time.time()), "ok": bool(toi)}
            ghi_nguyen_tu(cfg["du_lieu"] / "trang-thai.json", json.dumps(st, ensure_ascii=False))
    except (KhoaBan, OSError):
        pass
    if toi:
        print("Bước tiếp: người dùng xác nhận đã thấy tin [THU] thì chạy kiểm thật: " + lenh("chay", ch))
        return 0
    print("Bước tiếp: báo người dùng lý do ở trên (token sai, chưa Start bot, mật khẩu SMTP sai...), sửa rồi chạy lại: " + lenh("thu", ch))
    return 3


# ------------------------------------------------------------------ lệnh mau, bi-mat
def cmd_mau(a):
    p = Path(os.path.expanduser(a.ra))
    if p.exists():
        loi(f"{p} đã có, không ghi đè. Chọn tên khác bằng --ra hoặc xoá tệp cũ.")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(MAU_CAU_HINH, encoding="utf-8", newline="\n")
    p = p.resolve()
    print(f"Đã tạo tệp cấu hình mẫu: {p}")
    print("Trong tệp là hai site mẫu (example.com, example.org). Sửa tên, địa chỉ trang và chữ cần có theo website của người dùng.")
    print("Bước tiếp: hỏi người dùng danh sách site, trang và chữ cần có, sửa tệp, rồi soát: " + lenh("xem", q(p)))
    return 0


def cmd_bi_mat(a):
    p = Path(os.path.expanduser(a.tep))
    if p.exists():
        kh = CH.doc_tep_bi_mat(p)
        print(f"Tệp bí mật đã có: {p}")
        print("Khoá có giá trị: " + (", ".join(sorted(kh)) or "chưa có khoá nào") + " (không in giá trị)")
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(MAU_BI_MAT, encoding="utf-8", newline="\n")
        print(f"Đã tạo tệp bí mật (các khoá còn trống): {p}")
    try:
        if os.name != "nt":
            os.chmod(p, stat.S_IRUSR | stat.S_IWUSR)
            print("Đã đặt quyền chỉ chủ máy đọc được (chmod 600).")
    except OSError:
        pass
    print("Người dùng TỰ mở tệp bằng trình soạn thảo, dán token và chat id sau dấu =. Đừng nhờ người dùng gõ token vào khung chat.")
    if a.cau_hinh:
        print("Bước tiếp: khi người dùng báo đã điền xong, soát lại (khoá tep_bi_mat trong cấu hình phải trỏ tới tệp này): "
              + lenh("xem", q(Path(a.cau_hinh).resolve())))
    else:
        print("Bước tiếp: khi người dùng báo đã điền xong, chạy lệnh xem với tệp cấu hình của họ (khoá tep_bi_mat trong cấu hình phải trỏ tới tệp này).")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Canh nhiều website")
    sp = ap.add_subparsers(dest="lenh", required=True)
    p = sp.add_parser("mau", help="tạo tệp cấu hình mẫu")
    p.add_argument("--ra", default="canh-website/cau-hinh.json")
    p.set_defaults(ham=cmd_mau)
    p = sp.add_parser("bi-mat", help="tạo tệp bí mật cho token và mật khẩu")
    p.add_argument("--tep", default="~/.canh-website-song/bi-mat.env")
    p.add_argument("--cau-hinh", help="tệp cấu hình, để in đúng lệnh bước tiếp")
    p.set_defaults(ham=cmd_bi_mat)
    p = sp.add_parser("xem", help="soát cấu hình, chưa kiểm site nào")
    p.add_argument("cau_hinh")
    p.set_defaults(ham=cmd_xem)
    p = sp.add_parser("thu", help="gửi tin thử qua Telegram và email")
    p.add_argument("cau_hinh")
    p.set_defaults(ham=cmd_thu)
    p = sp.add_parser("chay", help="kiểm mọi site, báo nếu cần, ghi trang trạng thái")
    p.add_argument("cau_hinh")
    p.add_argument("--khong-gui", action="store_true", help="in tin ra màn hình, không gửi và không đánh dấu đã báo")
    p.add_argument("--tu-lich", action="store_true", help="dùng khi lịch gọi: ghi mọi dòng in ra vào lich.log trong thư mục dữ liệu")
    p.set_defaults(ham=cmd_chay)
    p = sp.add_parser("dat-lich", help="đặt lịch chạy nền (mặc định chỉ xem trước)")
    p.add_argument("cau_hinh")
    p.add_argument("--ten", help="tên lịch (mặc định theo tên nhóm trong cấu hình)")
    p.add_argument("--moi-phut", type=int, default=5, help="chạy mỗi bao nhiêu phút (mặc định 5)")
    p.add_argument("--xac-nhan", action="store_true", help="tạo lịch thật")
    p.set_defaults(ham=None, ten_lenh="dat-lich")
    p = sp.add_parser("ds-lich", help="liệt kê lịch canh-website-song")
    p.set_defaults(ham=None, ten_lenh="ds-lich")
    p = sp.add_parser("go-lich", help="gỡ lịch (mặc định chỉ xem trước)")
    p.add_argument("--ten", required=True)
    p.add_argument("--cau-hinh", help="tệp cấu hình, để in đúng lệnh bước tiếp")
    p.add_argument("--xac-nhan", action="store_true", help="gỡ thật")
    p.set_defaults(ham=None, ten_lenh="go-lich")
    a = ap.parse_args(argv)
    if a.ham is None:
        import canh_lich
        return canh_lich.chay(a)
    return a.ham(a)


if __name__ == "__main__":
    sys.exit(main())
