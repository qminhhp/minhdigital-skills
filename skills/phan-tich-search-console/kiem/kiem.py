# -*- coding: utf-8 -*-
"""Bộ kiểm tự chạy của phan-tich-search-console. Một lệnh, không tham số bắt buộc:

  python kiem/kiem.py                (Mac: python3 kiem/kiem.py)
  python kiem/kiem.py --json kq.json
  python kiem/kiem.py --lich-that    (tạo lịch THẬT trên máy này, kích chạy với máy chủ Telegram giả, rồi gỡ ngay; mặc định không tạo)

Mọi phép kiểm dùng CSV giả trong vi-du/ và hai máy chủ giả chạy trên chính máy này (Telegram giả, website giả). KHÔNG đăng nhập Google,
KHÔNG gọi Search Console API thật, KHÔNG gửi tin Telegram thật, KHÔNG dùng khoá hay tên miền thật. Phần kéo dữ liệu thật qua OAuth chưa thử với tài khoản thật.

Mỗi tính năng in một dòng: ĐẠT / CHƯA ĐẠT / BỎ QUA. Mã thoát 0 khi không có CHƯA ĐẠT.
Mã P1..P3: báo cáo tuần, so hai kỳ, tiêu đề. Mã L1, L2: phần phân tích một site (kéo và phân tích). Mã E1..E6: phép kiểm có BẮT được bản lỗi không (chèn lỗi vào bản chép mã rồi xem phép kiểm trượt).
Mã H1: chạy xong không để lại __pycache__ hay tệp khoá.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import contextlib
import csv
import datetime
import importlib.util
import io
import itertools
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SC = GOC / "scripts"
VD = GOC / "vi-du"
NS = VD / "nhieu-site"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import may_chu_gia as MG  # noqa: E402

HE = "Windows" if os.name == "nt" else ("Mac" if sys.platform == "darwin" else sys.platform)
CHI_TIET = []
HOM = "2026-11-12"
BI_MAT_GIA = "123456789:" + "AAFakeSecretForTestsOnly" + "-0123456789abcdef"      # khoá giả, ghép lúc chạy
CHAT_GIA = "-1001234500099"
SITES = [("la-xanh", "Cửa hàng cây Lá Xanh"), ("hat-nau", "Quán cà phê Hạt Nâu"), ("goc-pho", "Studio ảnh Góc Phố")]
DEM_MUT = itertools.count(1)


class Hong(Exception):
    pass


class BoQua(Exception):
    pass


class Ctx:
    def __init__(self, sc, thu):
        self.sc, self.thu = Path(sc), Path(thu)


def can(dk, msg):
    if not dk:
        raise Hong(msg)


# ------------------------------------------------------------------ đồ dùng
def moi_env(ctx, cfgdir=None, **them):
    loai = {"TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "TELEGRAM_API_BASE", "GSC_CONFIG_DIR", "PYTHONDONTWRITEBYTECODE"}
    e = {k: v for k, v in os.environ.items() if k not in loai}
    e["PYTHONIOENCODING"] = "utf-8"
    e["GSC_CONFIG_DIR"] = str(cfgdir or (ctx.thu / "cfg-trong"))
    e.update(them)
    return e


def chay(ctx, tep, *args, env=None, han=300):
    """Chạy đúng như người dùng gõ: python <tệp> ... (KHÔNG kèm -B)."""
    cmd = [sys.executable, str(ctx.sc / tep), *[str(x) for x in args]]
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=han, env=env or moi_env(ctx), cwd=str(ctx.thu))
    except subprocess.TimeoutExpired:
        raise Hong(f"lệnh chạy quá {han} giây: {tep} {' '.join(str(x) for x in args)[:80]}")
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def sao_ns(ctx, ten):
    d = ctx.thu / f"{ten}-{next(DEM_MUT)}"      # tên không trùng, vì phép kiểm bắt lỗi chạy lại cùng hàm
    shutil.copytree(NS, d)
    return d


def sua_cau_hinh(ns, **sua):
    p = ns / "cau-hinh.json"
    c = json.loads(p.read_text(encoding="utf-8"))
    for k, v in sua.items():
        if isinstance(v, dict) and isinstance(c.get(k), dict):
            c[k].update(v)
        else:
            c[k] = v
    p.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def csv_so(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def tong_tep(p, cot_click="clicks", cot_hien="impressions"):
    r = csv_so(p)
    return sum(int(x[cot_click]) for x in r), sum(int(x[cot_hien]) for x in r)


def vn(n, le=0):
    s = f"{abs(n):,.{le}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return ("-" if n < 0 else "") + s


def tim_khong_co(thu_muc, chuoi, bo_qua=()):
    """Tìm chuỗi trong mọi tệp dưới thu_muc. Trả list tệp có chứa."""
    gap = []
    b = chuoi.encode("utf-8")
    for r, ds, fs in os.walk(thu_muc):
        for f in fs:
            p = Path(r) / f
            if p in bo_qua:
                continue
            try:
                if b in p.read_bytes():
                    gap.append(str(p))
            except OSError:
                pass
    return gap


def env_tg(ctx, srv, cfgdir=None):
    return moi_env(ctx, cfgdir, TELEGRAM_BOT_TOKEN=BI_MAT_GIA, TELEGRAM_CHAT_ID=CHAT_GIA, TELEGRAM_API_BASE=srv.goc)


def mutant(ctx, thay):
    d = ctx.thu / f"mut-{next(DEM_MUT)}"
    shutil.copytree(ctx.sc, d, ignore=shutil.ignore_patterns("__pycache__"))
    for tep, cu, moi in thay:
        p = d / tep
        s = p.read_text(encoding="utf-8")
        if cu is None:
            s += "\n" + moi + "\n"
        else:
            if cu not in s:
                raise Hong(f"không chèn được lỗi vào {tep}: không thấy đoạn cần thay (mã đã đổi, sửa lại phép thử)")
            s = s.replace(cu, moi)
        p.write_text(s, encoding="utf-8")
    return Ctx(d, ctx.thu)


def bat_loi(ctx, ham, thay, mo_ta):
    m = mutant(ctx, thay)
    try:
        ham(m)
    except Hong as e:
        return f"{mo_ta}: phép kiểm trượt như mong muốn ({str(e)[:90]})"
    raise Hong(f"phép kiểm KHÔNG bắt được bản lỗi ({mo_ta})")


# ------------------------------------------------------------------ L1, L2: phần một site
def t_l1(ctx):
    ra = ctx.thu / "l1"
    rc, out = chay(ctx, "phan_tich.py", "--thu-muc", VD / "du-lieu-mau", "--ra", ra, "--top", "6")
    can(rc == 0, "phan_tich.py (cơ bản) báo lỗi: " + out[-300:])
    moi = [x for x in (ra / "bao-cao.md").read_text(encoding="utf-8").splitlines() if not x.startswith("Nguồn")]
    mau = [x for x in (VD / "bao-cao-mau.md").read_text(encoding="utf-8").splitlines() if not x.startswith("Nguồn")]
    can(moi == mau, "báo cáo cơ bản khác báo cáo mẫu (trừ dòng Nguồn)")
    for t in ("co-hoi-nhanh.csv", "sua-tieu-de.csv", "trang-tut.csv", "tranh-nhau-tu-khoa.csv"):
        can((ra / t).is_file(), f"thiếu {t}")
    return "báo cáo cơ bản trên dữ liệu mẫu giống từng dòng báo cáo mẫu, đủ 5 tệp"


def t_l3(ctx):
    ra = ctx.thu / "l3-mau"
    rc = subprocess.run([sys.executable, str(VD / "tao_du_lieu_mau.py"), str(ra)], capture_output=True, timeout=120, stdin=subprocess.DEVNULL,
                        env=moi_env(ctx)).returncode
    can(rc == 0 and sorted(p.name for p in ra.iterdir()) == sorted(p.name for p in (VD / "du-lieu-mau").iterdir()), "tao_du_lieu_mau.py không tạo đủ tệp")
    ra2 = ctx.thu / "l3-nhieu"
    p = subprocess.run([sys.executable, str(VD / "tao_du_lieu_nhieu_site.py"), str(ra2)], capture_output=True, timeout=180, stdin=subprocess.DEVNULL, env=moi_env(ctx))
    can(p.returncode == 0, "tao_du_lieu_nhieu_site.py báo lỗi")
    a = sorted(x.relative_to(ra2).as_posix() for x in ra2.rglob("*") if x.is_file())
    b = sorted(x.relative_to(NS).as_posix() for x in NS.rglob("*") if x.is_file())
    can(a == b, "danh sách tệp dữ liệu mẫu sinh lại khác bản đi kèm")
    khac = [t for t in a if (ra2 / t).read_bytes() != (NS / t).read_bytes()]
    can(not khac, f"{len(khac)} tệp dữ liệu mẫu sinh lại khác bản đi kèm, ví dụ {khac[:2]}")
    return "trình sinh dữ liệu mẫu chạy; dữ liệu nhiều site sinh lại đúng từng byte so với bản đi kèm"


class SvGia:
    """Giả đối tượng dịch vụ Search Console (không gọi mạng): trả dòng theo chiều, hỗ trợ startRow và rowLimit."""

    def __init__(self):
        self.goi = []
        self.ngay = [datetime.date(2026, 9, 20) + datetime.timedelta(days=i) for i in range(60)]

    def searchanalytics(self):
        return self

    def query(self, siteUrl, body):
        self.b = body
        return self

    def tat_ca(self, dims):
        if dims == ["date"]:
            return [{"keys": [d.isoformat()], "clicks": i + 1, "impressions": 20, "ctr": (i + 1) / 20, "position": 5.0 + (i % 3)} for i, d in enumerate(self.ngay)]
        keys = lambda i: [f"{c}{i}" for c in ("tu-khoa-", "trang-")][: len(dims)]
        return [{"keys": keys(i), "clicks": 3 + i, "impressions": 60, "ctr": (3 + i) / 60, "position": 4.5} for i in range(7)]

    def execute(self):
        b = self.b
        self.goi.append((b["dimensions"], b["startRow"], b["rowLimit"]))
        return {"rows": self.tat_ca(b["dimensions"])[b["startRow"]: b["startRow"] + b["rowLimit"]]}


def nap_gsc(ctx):
    sp = importlib.util.spec_from_file_location(f"gsc_thu_{next(DEM_MUT)}", ctx.sc / "gsc.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def t_l2(ctx):
    g = nap_gsc(ctx)
    sv = SvGia()
    g.TRANG_API = 3
    rows = g.lay_het(sv, "sc-domain:vi-du.example", {"dimensions": ["query", "page"]}, nghi=0)
    can(len(rows) == 7 and [x[1] for x in sv.goi] == [0, 3, 6], f"phân trang sai: {len(rows)} dòng, các lần gọi {sv.goi}")
    g.TRANG_API = 25
    sv = SvGia()
    ra = ctx.thu / "l2"

    class A:
        site, thang, ngay, loai, toi_da_dong, du_lieu_moi = "sc-domain:vi-du.example", 16, 90, "web", 1000, False
    A.ra = str(ra)
    with contextlib.redirect_stdout(io.StringIO()):
        g.cmd_keo(A, sv)
    ten = sorted(p.name for p in ra.iterdir())
    can(ten == sorted(["theo-thang.csv", "truy-van-trang-90.csv", "truy-van-90.csv", "trang-90.csv", "trang-ky-nay.csv", "trang-ky-truoc.csv"]), f"tệp ra khác mong đợi: {ten}")
    tt = csv_so(ra / "theo-thang.csv")
    mong = {}
    for i, d in enumerate(sv.ngay):
        mong[d.strftime("%Y-%m")] = mong.get(d.strftime("%Y-%m"), 0) + i + 1
    can({r["thang"]: int(r["clicks"]) for r in tt} == mong, f"gộp tháng sai: {tt} so với {mong}")
    tv = csv_so(ra / "truy-van-trang-90.csv")
    can(len(tv) == 7 and list(tv[0].keys()) == ["query", "page", "clicks", "impressions", "ctr", "position"] and tv[0]["ctr"] == "5.0",
        f"tệp từ khoá x trang sai: {tv[:1]}")
    return "keo bằng đối tượng giả: phân trang 3+3+1, đủ 6 tệp, gộp tháng và cột đúng (chưa thử lại với tài khoản Google thật)"


# ------------------------------------------------------------------ P1: báo cáo tuần
def t_p1(ctx):
    ns = sao_ns(ctx, "p1")
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can(rc == 0, f"chay mã thoát {rc}: " + out[-400:])
    can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "Bước tiếp:" in out and "không gửi" in out, "thiếu khối DÁN NGUYÊN KHỐI hoặc Bước tiếp: " + out[-300:])
    hang = {r["site"]: r for r in csv_so(ns / "ket-qua" / f"bao-cao-tuan-{HOM}.csv")}
    can(set(hang) == {t for _, t in SITES}, f"CSV không đủ 3 site: {list(hang)}")
    for slug, ten in SITES:
        d = ns / slug / "90-ngay" / "2026-11-08"
        cn, hn = tong_tep(d / "trang-ky-nay.csv")
        ct, ht = tong_tep(d / "trang-ky-truoc.csv")
        r = hang[ten]
        can(int(r["click_nay"]) == cn and int(r["click_truoc"]) == ct and int(r["hien_thi_nay"]) == hn and int(r["hien_thi_truoc"]) == ht,
            f"{ten}: tổng khác tính độc lập ({r['click_nay']}/{cn}, {r['click_truoc']}/{ct})")
        can(abs(float(r["doi_click_pct"]) - round(100.0 * (cn - ct) / ct, 1)) < 0.06, f"{ten}: % đổi sai")
        nay = {x["page"]: int(x["clicks"]) for x in csv_so(d / "trang-ky-nay.csv")}
        tr = {x["page"]: int(x["clicks"]) for x in csv_so(d / "trang-ky-truoc.csv")}
        tut = tang = 0
        for p in set(nay) | set(tr):
            dd = nay.get(p, 0) - tr.get(p, 0)
            pc = None if not tr.get(p) else 100.0 * dd / tr[p]
            if abs(dd) >= 10 and (pc is None or abs(pc) >= 30):
                tut += dd < 0
                tang += dd > 0
        can(int(r["so_trang_tut"]) == tut and int(r["so_trang_tang"]) == tang, f"{ten}: số trang tụt/tăng {r['so_trang_tut']}/{r['so_trang_tang']} khác tính độc lập {tut}/{tang}")
        can(tut >= 1 and tang >= 1, f"{ten}: dữ liệu mẫu phải có trang tụt và trang tăng")
        can(f"click {vn(cn)}" in out, f"{ten}: khối DÁN không có 'click {vn(cn)}'")
    md = (ns / "ket-qua" / f"bao-cao-tuan-{HOM}.md").read_text(encoding="utf-8")
    can(md.count("## ") >= 3 and "Dữ liệu đến 08/11/2026" in md and "Tuần bắt đầu từ Chủ Nhật 08/11/2026" in md, "báo cáo md thiếu mục")
    can(re.search(r"sen-da/ *\| *\d+ *\| *\d+ *\| *-\d+ *\| *tụt", md) and re.search(r"xuong-rong-mini/ *\| *\d+ *\| *\d+ *\| *\+\d+ *\| *tăng", md), "md không có trang tụt (sen-da) và trang tăng (xuong-rong-mini) như dữ liệu mẫu cài sẵn")
    can("Click 28 ngày theo các lần kéo" in md and md.count("/2026: ") >= 5, "thiếu xu hướng qua các lần kéo")
    can("Theo dõi tiêu đề" not in md, "chưa có bảng theo dõi mà báo cáo vẫn ghi theo dõi tiêu đề")
    # lệnh luu: tạo cấu hình từ dòng lệnh rồi chạy được, ra cùng số với cấu hình đi kèm
    cfg2 = ns / "luu-thu" / "cau-hinh.json"
    rc, out = chay(ctx, "bao_cao_tuan.py", "luu", cfg2, "--site", f"Cửa hàng cây Lá Xanh|sc-domain:la-xanh.example|{ns / 'la-xanh'}",
                   "--site", f"Quán B|https://hat-nau.example/|{ns / 'hat-nau'}", "--khong-telegram", "--keo-truoc")
    can(rc == 0 and "Bước tiếp:" in out and cfg2.is_file(), "luu không tạo cấu hình: " + out[-300:])
    c2 = json.loads(cfg2.read_text(encoding="utf-8"))
    can(len(c2["cac_site"]) == 2 and c2["telegram"]["gui"] is False and c2["keo_truoc"] is True, "cấu hình do luu tạo sai")
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg2, "--hom-nay", HOM, "--khong-keo")
    can(rc == 0 and "không gửi" in out, "chạy cấu hình do luu tạo lỗi: " + out[-300:])
    h2 = {r["site"]: r for r in csv_so(cfg2.parent / "ket-qua" / f"bao-cao-tuan-{HOM}.csv")}
    can(h2["Cửa hàng cây Lá Xanh"]["click_nay"] == hang["Cửa hàng cây Lá Xanh"]["click_nay"] and "Quán B" in h2, "cấu hình do luu tạo ra số khác cấu hình đi kèm")
    return "3 site: tổng 28 ngày, % đổi, số trang tụt/tăng khớp tính độc lập; md có trang tụt, trang tăng, xu hướng 5 lần kéo"


def t_p1c(ctx):
    ns = sao_ns(ctx, "p1c")
    cfg = ns / "cau-hinh-tay.json"
    cfg.write_text(json.dumps({"ten": "xuat-tay", "cac_site": [{"ten": "Xuất tay EN", "du_lieu": "xuat-tay/en"}, {"ten": "Xuất tay VI", "du_lieu": "xuat-tay/vi"}],
                               "ra": {"thu_muc": "kq-tay"}, "telegram": {"gui": False}}, ensure_ascii=False), encoding="utf-8")
    rc, out = chay(ctx, "bao_cao_tuan.py", "xem-cot", ns / "xuat-tay" / "vi")
    can(rc == 0 and "'Số lượt nhấp' -> clicks" in out and "'Tỷ lệ nhấp (CTR)' -> ctr" in out and "'Các trang hàng đầu' -> page" in out, "xem-cot không nhận cột tiếng Việt: " + out[-400:])
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg, "--khong-gui", "--hom-nay", HOM)
    can(rc == 0, "xuất tay EN/VI chạy lỗi: " + out[-400:])
    h = {r["site"]: r for r in csv_so(ns / "kq-tay" / f"bao-cao-tuan-{HOM}.csv")}
    c = 0
    en = csv_so(ns / "xuat-tay" / "en" / "trang-ky-nay.csv")
    cn = sum(int(x["Clicks"]) for x in en)
    hn = sum(int(x["Impressions"]) for x in en)
    can(int(h["Xuất tay EN"]["click_nay"]) == cn and int(h["Xuất tay VI"]["click_nay"]) == cn, "click tiếng Anh và tiếng Việt khác nhau hoặc khác tính độc lập")
    can(int(h["Xuất tay EN"]["hien_thi_nay"]) == hn and int(h["Xuất tay VI"]["hien_thi_nay"]) == hn, "hiển thị kiểu 4.075 không đọc đúng")
    can(abs(float(h["Xuất tay VI"]["ctr_nay"]) - 100.0 * cn / hn) < 0.01, "CTR kiểu 9,4% không đọc đúng")
    # cột lạ: dừng và nói rõ, site khác vẫn chạy
    for ten in ("en-la", "en-map", "en-thieu", "en-hong"):
        shutil.copytree(ns / "xuat-tay" / "en", ns / "xuat-tay" / ten)

    def sua(ten, ham):
        for k in ("nay", "truoc"):
            p = ns / "xuat-tay" / ten / f"trang-ky-{k}.csv"
            p.write_text(ham(p.read_text(encoding="utf-8-sig")), encoding="utf-8-sig")
    sua("en-la", lambda t: "\n".join((ln + (",Quốc gia" if i == 0 else ",VN")) if ln else ln for i, ln in enumerate(t.splitlines())) + "\n")
    sua("en-map", lambda t: t.replace("Clicks", "Lượt bấm", 1))
    sua("en-thieu", lambda t: "\n".join(",".join(ln.split(",")[:4]) for ln in t.splitlines()) + "\n")
    p = ns / "xuat-tay" / "en-hong" / "trang-ky-nay.csv"
    p.write_text(p.read_text(encoding="utf-8-sig") + "https://vi-du.example/hong/,abc,10,1%,2\n", encoding="utf-8-sig")
    cfg2 = ns / "cau-hinh-la.json"
    cfg2.write_text(json.dumps({"ten": "la", "cac_site": [{"ten": "Có cột lạ", "du_lieu": "xuat-tay/en-la"}, {"ten": "Bình thường", "du_lieu": "xuat-tay/en"}],
                                "ra": {"thu_muc": "kq-la"}, "telegram": {"gui": False}}, ensure_ascii=False), encoding="utf-8")
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg2, "--khong-gui", "--hom-nay", HOM)
    can(rc == 1 and "'Quốc gia'" in out and "--bo-qua-cot" in out and "--cot" in out, f"cột lạ phải dừng site đó, nêu đúng tên cột, mã thoát 1 (rc={rc}): " + out[-400:])
    hh = {r["site"]: r for r in csv_so(ns / "kq-la" / f"bao-cao-tuan-{HOM}.csv")}
    can(hh["Có cột lạ"]["trang_thai"] == "LỖI" and hh["Bình thường"]["click_nay"] == str(cn), "site cột lạ làm hỏng hoặc che site bình thường")
    can("Bước tiếp: báo người dùng site lỗi" in out and "Không tự sửa" in out, "Bước tiếp khi lỗi cột phải là hỏi người dùng")
    sua_c = json.loads(cfg2.read_text(encoding="utf-8"))
    sua_c["cac_site"][0]["bo_qua_cot"] = ["Quốc gia"]
    cfg2.write_text(json.dumps(sua_c, ensure_ascii=False), encoding="utf-8")
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg2, "--khong-gui", "--hom-nay", HOM)
    can(rc == 0 and csv_so(ns / "kq-la" / f"bao-cao-tuan-{HOM}.csv")[0]["click_nay"] == str(cn), "bỏ qua cột có chủ ý (bo_qua_cot) không chạy được: " + out[-300:])
    # ánh xạ cột
    rc, out = chay(ctx, "bao_cao_tuan.py", "xem-cot", ns / "xuat-tay" / "en-map")
    can(rc == 1 and "'Lượt bấm'" in out and "--cot" in out, "cột lạ 'Lượt bấm' phải dừng ở xem-cot: " + out[-300:])
    rc, out = chay(ctx, "bao_cao_tuan.py", "xem-cot", ns / "xuat-tay" / "en-map", "--cot", "clicks=Lượt bấm")
    can(rc == 0 and "'Lượt bấm' -> clicks" in out, "ánh xạ --cot không chạy: " + out[-300:])
    cfg3 = ns / "cau-hinh-map.json"
    cfg3.write_text(json.dumps({"ten": "map", "cac_site": [{"ten": "Cột tự đặt", "du_lieu": "xuat-tay/en-map", "cot": {"clicks": "Lượt bấm"}}],
                                "ra": {"thu_muc": "kq-map"}, "telegram": {"gui": False}}, ensure_ascii=False), encoding="utf-8")
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg3, "--khong-gui", "--hom-nay", HOM)
    can(rc == 0 and csv_so(ns / "kq-map" / f"bao-cao-tuan-{HOM}.csv")[0]["click_nay"] == str(cn), "ánh xạ cột trong cấu hình không chạy: " + out[-300:])
    # thiếu cột
    rc, out = chay(ctx, "bao_cao_tuan.py", "xem-cot", ns / "xuat-tay" / "en-thieu")
    can(rc == 1 and "thiếu cột position" in out, "thiếu cột phải dừng và nêu đúng cột: " + out[-300:])
    # dòng hỏng: cảnh báo, không im lặng
    rc, out = chay(ctx, "bao_cao_tuan.py", "xem-cot", ns / "xuat-tay" / "en-hong")
    can(rc == 0 and "bỏ 1 dòng không đọc được" in out, "dòng số hỏng phải được báo: " + out[-300:])
    return "xuất tay tiếng Anh và tiếng Việt (dấu ; , 4.075, 9,4%) ra cùng số; cột lạ, cột thiếu dừng và nêu tên; --cot, bo_qua_cot chạy; dòng hỏng được báo"


def khoi_telegram(ctx, ten, **kw):
    """Chép dữ liệu mẫu, bật Telegram về máy chủ giả. Trả (ns, cau_hinh)."""
    ns = sao_ns(ctx, ten)
    return ns, ns / "cau-hinh.json"


def t_p1t(ctx):
    ns, cfg = khoi_telegram(ctx, "p1t")
    srv = MG.TelegramGia(BI_MAT_GIA)
    try:
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg, "--hom-nay", HOM, env=env_tg(ctx, srv))
        can(rc == 0 and "ĐÃ GỬI 1 tin" in out, f"gửi Telegram không thành (rc={rc}): " + out[-400:])
        can(len(srv.tin) == 1 and len(srv.yeu_cau) == 1, f"máy chủ giả nhận {len(srv.tin)} tin, {len(srv.yeu_cau)} yêu cầu (phải đúng 1)")
        t = srv.tin[0]
        can(t["chat_id"] == CHAT_GIA, "tin gửi sai mã nhóm")
        can(len(t["text"]) <= 4096, f"tin dài {len(t['text'])} > 4096")
        for slug, ten in SITES:
            d = ns / slug / "90-ngay" / "2026-11-08"
            cn, _ = tong_tep(d / "trang-ky-nay.csv")
            ct, _ = tong_tep(d / "trang-ky-truoc.csv")
            can(ten in t["text"] and f"click {vn(cn)} (" in t["text"], f"tin không có tên hoặc số click của {ten}")
            pc = 100.0 * (cn - ct) / ct
            can(("+" if pc > 0 else "") + vn(round(pc, 1), 1) + "%" in t["text"], f"tin không có % đổi của {ten}")
        can("Báo cáo Search Console tuần từ 08/11/2026" in t["text"] and "Dữ liệu đến 08/11/2026" in t["text"], "tin thiếu tiêu đề tuần hoặc ngày dữ liệu")
        can("Tụt:" in t["text"] and "Cơ hội:" in t["text"], "tin thiếu dòng tụt hoặc cơ hội")
        ro = tim_khong_co(ns, BI_MAT_GIA)
        can(not ro and BI_MAT_GIA not in out and BI_MAT_GIA not in t["text"], "token lọt ra tệp hoặc màn hình: " + ", ".join(ro[:3]))
        # máy chủ lỡ lặp lại token trong thân lỗi: vẫn không lọt
        srv2 = MG.TelegramGia(BI_MAT_GIA, kich_ban=lambda stt: ("echo", 400))
        try:
            ns2 = sao_ns(ctx, "p1t2")
            rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns2 / "cau-hinh.json", "--hom-nay", HOM, env=env_tg(ctx, srv2))
            can(rc == 1 and "CHƯA GỬI" in out and "HTTP 400" in out, f"lỗi 400 phải báo CHƯA GỬI và mã thoát 1 (rc={rc}): " + out[-300:])
            can(len(srv2.yeu_cau) == 1, "lỗi 400 không được thử lại")
            can(any("/bot" in y["duong"] for y in srv2.yeu_cau), "máy chủ giả không nhận đường dẫn có bot")
            ro2 = tim_khong_co(ns2, BI_MAT_GIA)
            can(BI_MAT_GIA not in out and not ro2, "token lọt ra khi máy chủ lặp lại đường dẫn lỗi: " + ", ".join(ro2[:3]))
        finally:
            srv2.dung()
    finally:
        srv.dung()
    return "một tin tới máy chủ giả: đúng nhóm, ≤ 4096, có tên site, số click, % đổi, tụt, cơ hội; token không lọt ra màn hình, md, csv, trạng thái, nhật ký, kể cả khi máy chủ lặp lại token trong lỗi"


def t_p1r(ctx):
    ns, cfg = khoi_telegram(ctx, "p1r")
    srv = MG.TelegramGia(BI_MAT_GIA, kich_ban=lambda stt: ("http", 500) if stt <= 2 else None)
    try:
        env = env_tg(ctx, srv)
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg, "--hom-nay", HOM, "--cho-thu-lai", "0.05", env=env)
        can(rc == 0 and len(srv.yeu_cau) == 3 and len(srv.tin) == 1 and "thử 3 lần" in out, f"lỗi 500 hai lần rồi ổn phải gửi được ở lần 3 (rc={rc}, yêu cầu {len(srv.yeu_cau)}): " + out[-300:])
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg, "--hom-nay", HOM, "--cho-thu-lai", "0.05", env=env)
        can(rc == 0 and "ĐÃ GỬI tuần này" in out and len(srv.yeu_cau) == 3, "chạy lại cùng tuần đã gửi lại tin (hoặc không nói rõ)")
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg, "--hom-nay", HOM, "--gui-lai", "--cho-thu-lai", "0.05", env=env)
        can(rc == 0 and len(srv.tin) == 2, "--gui-lai không gửi lại")
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", cfg, "--hom-nay", "2026-11-20", "--cho-thu-lai", "0.05", env=env)
        can(rc == 0 and len(srv.tin) == 3, "sang tuần mới phải gửi tin mới")
    finally:
        srv.dung()
    # lỗi 400: không ghi 'đã gửi'; sửa xong chạy lại thì gửi
    ns2 = sao_ns(ctx, "p1r2")
    srv = MG.TelegramGia(BI_MAT_GIA, kich_ban=lambda stt: ("http", 400) if stt == 1 else None)
    try:
        env = env_tg(ctx, srv)
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns2 / "cau-hinh.json", "--hom-nay", HOM, "--cho-thu-lai", "0.05", env=env)
        can(rc == 1 and "CHƯA GỬI" in out and len(srv.tin) == 0, "lỗi 400 phải mã thoát 1 và CHƯA GỬI")
        can((ns2 / "ket-qua" / f"bao-cao-tuan-{HOM}.md").is_file(), "gửi lỗi nhưng báo cáo md vẫn phải được ghi")
        tt = ns2 / "ket-qua" / "trang-thai.json"
        can(not tt.exists() or "da_gui" not in tt.read_text(encoding="utf-8"), "lỗi gửi mà sổ trạng thái ghi đã gửi")
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns2 / "cau-hinh.json", "--hom-nay", HOM, "--cho-thu-lai", "0.05", env=env)
        can(rc == 0 and len(srv.tin) == 1, "chạy lại sau lỗi phải gửi (chỉ làm phần chưa xong)")
    finally:
        srv.dung()
    # mất kết nối
    ns3 = sao_ns(ctx, "p1r3")
    s0 = socket_dong()
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns3 / "cau-hinh.json", "--hom-nay", HOM, "--cho-thu-lai", "0.05",
                   env=moi_env(ctx, TELEGRAM_BOT_TOKEN=BI_MAT_GIA, TELEGRAM_CHAT_ID=CHAT_GIA, TELEGRAM_API_BASE=f"http://127.0.0.1:{s0}"))
    can(rc == 1 and "không nối được Telegram" in out and "đã thử 3 lần" in out, "mất kết nối phải báo rõ sau 3 lần: " + out[-300:])
    can(BI_MAT_GIA not in out, "token lọt ra khi mất kết nối")
    # thiếu token
    ns4 = sao_ns(ctx, "p1r4")
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns4 / "cau-hinh.json", "--hom-nay", HOM)
    can(rc == 1 and "CHƯA GỬI: chưa có token" in out and "luu-telegram" in out and "hỏi người dùng" in out, "thiếu token phải CHƯA GỬI và Bước tiếp là hỏi người dùng: " + out[-300:])
    can((ns4 / "ket-qua" / f"bao-cao-tuan-{HOM}.csv").is_file(), "thiếu token vẫn phải ghi báo cáo")
    return "lỗi 500 hai lần rồi gửi được; chạy lại không gửi trùng; --gui-lai và tuần mới gửi; lỗi 400 không ghi đã gửi rồi gửi sau khi chạy lại; mất kết nối và thiếu token báo rõ"


def socket_dong():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def t_p1g(ctx):
    ns = sao_ns(ctx, "p1g")
    # 40 site; site cuối thiếu kỳ trước
    cfg = json.loads((ns / "cau-hinh.json").read_text(encoding="utf-8"))
    ds = []
    for i in range(40):
        s = dict(cfg["cac_site"][i % 3])
        s["ten"] = f"Site thử số {i + 1:02d} ({s['ten']})"
        s.pop("theo_doi", None)
        ds.append(s)
    shutil.copytree(ns / "goc-pho", ns / "thieu")
    (ns / "thieu" / "90-ngay" / "2026-11-08" / "trang-ky-truoc.csv").unlink()
    ds[-1] = {"ten": "Site thử cuối thiếu kỳ", "du_lieu": "thieu"}
    cfg["cac_site"] = ds
    (ns / "cau-hinh.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    srv = MG.TelegramGia(BI_MAT_GIA)
    try:
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM, env=env_tg(ctx, srv))
        can(rc == 0 and len(srv.tin) == 1, f"40 site: gửi lỗi (rc={rc}, tin {len(srv.tin)}): " + out[-300:])
        t = srv.tin[0]["text"]
        can(len(t) <= 3800 and len(t) <= 4096, f"tin dài {len(t)} ký tự, quá mức máy tự giữ (3800)")
        can("chưa hiện" in t and "Xem báo cáo đầy đủ" in t, "tin bị rút gọn mà không ghi rõ đã bỏ")
        can("Site thử cuối thiếu kỳ" in t and "THIẾU DỮ LIỆU: kỳ trước" in t, "site thiếu dữ liệu bị cắt mất khỏi tin: cảnh báo phải được giữ")
        md = (ns / "ket-qua" / f"bao-cao-tuan-{HOM}.md").read_text(encoding="utf-8")
        can(md.count("\n## ") == 40, "báo cáo md đầy đủ phải còn đủ 40 site")
        # giới hạn nhỏ do người dùng đặt
        srv.tin.clear()
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM, "--gui-lai", "--gioi-han-tin", "700", env=env_tg(ctx, srv))
        can(rc == 0 and len(srv.tin) == 1 and len(srv.tin[0]["text"]) <= 700, f"--gioi-han-tin 700: tin dài {len(srv.tin[0]['text']) if srv.tin else '?'}")
    finally:
        srv.dung()
    return "40 site: tin 3.800 ký tự trở xuống (không bao giờ quá 4.096), ghi rõ site bị bỏ, vẫn giữ dòng THIẾU DỮ LIỆU của site thiếu; --gioi-han-tin 700 được tôn trọng; md đầy đủ 40 site"


def t_p1s(ctx):
    cfgdir = ctx.thu / "cfg-s"
    ns = sao_ns(ctx, "p1s")
    env = moi_env(ctx, cfgdir, TELEGRAM_BOT_TOKEN=BI_MAT_GIA, TELEGRAM_CHAT_ID=CHAT_GIA)
    rc, out = chay(ctx, "bao_cao_tuan.py", "luu-telegram", env=env)
    f = cfgdir / "telegram.json"
    can(rc == 0 and f.is_file() and BI_MAT_GIA not in out, "luu-telegram không ghi tệp hoặc in token: " + out[-200:])
    d = json.loads(f.read_text(encoding="utf-8"))
    can(d.get("token") == BI_MAT_GIA and d.get("chat_id") == CHAT_GIA, "tệp telegram.json sai nội dung")
    can(GOC.resolve() not in f.resolve().parents, "tệp token nằm trong thư mục skill")
    if os.name != "nt":
        can((f.stat().st_mode & 0o077) == 0, f"tệp token phải chỉ chủ sở hữu đọc được (quyền {oct(f.stat().st_mode & 0o777)})")
    srv = MG.TelegramGia(BI_MAT_GIA)
    try:
        # chạy không có biến môi trường: đọc từ tệp
        env2 = moi_env(ctx, cfgdir, TELEGRAM_API_BASE=srv.goc)
        rc, out = chay(ctx, "bao_cao_tuan.py", "thu-telegram", env=env2)
        can(rc == 0 and len(srv.tin) == 1 and BI_MAT_GIA not in out and "tệp" in out, "thu-telegram đọc từ tệp không chạy: " + out[-300:])
        rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM, env=env2)
        can(rc == 0 and len(srv.tin) == 2 and f"token lấy từ tệp" in out, "chay không đọc token từ tệp: " + out[-300:])
    finally:
        srv.dung()
    rc, out = chay(ctx, "bao_cao_tuan.py", "luu-telegram", env=moi_env(ctx, ctx.thu / "cfg-s2"))
    can(rc == 2 and "TELEGRAM_BOT_TOKEN" in out and not (ctx.thu / "cfg-s2" / "telegram.json").exists(), "thiếu biến phải báo và không ghi tệp")
    return "token cất ngoài thư mục skill (quyền chỉ chủ), không in ra, chạy báo cáo và tin thử đọc được từ tệp khi không có biến môi trường"


def t_p1d(ctx):
    ns = sao_ns(ctx, "p1d")
    cfgdir = ctx.thu / "cfg-d"
    cfgdir.mkdir(exist_ok=True)
    (cfgdir / "telegram.json").write_text(json.dumps({"token": BI_MAT_GIA, "chat_id": CHAT_GIA}), encoding="utf-8")
    env = moi_env(ctx, cfgdir)
    cfg = ns / "cau-hinh.json"
    rc, truoc = chay(ctx, "bao_cao_tuan.py", "ds-lich", env=env)
    can(rc == 0, "ds-lich lỗi: " + truoc[-200:])
    rc, out = chay(ctx, "bao_cao_tuan.py", "dat-lich", cfg, "--ten", "thu-xem-truoc", "--thu", "cn", "--gio", "07:45", env=env)
    can(rc == 0 and "CHƯA TẠO GÌ" in out and "thu-xem-truoc" in out, "xem trước phải nêu tên lịch và CHƯA TẠO GÌ: " + out[-400:])
    can("CẢNH BÁO" in out and "thư mục tạm" in out, "cấu hình nằm trong thư mục tạm mà bản xem trước không cảnh báo")
    can("Trình Python lịch sẽ dùng" in out and sys.executable in out and "đã đăng nhập" in out, "bản xem trước thiếu trình Python hoặc nhắc đăng nhập")
    can("không ghi vào lịch" in out and BI_MAT_GIA not in out, "bản xem trước không nói token nằm ở đâu, hoặc in token")
    can("Bước tiếp:" in out and "--xac-nhan" in out, "thiếu Bước tiếp có --xac-nhan")
    rc, sau = chay(ctx, "bao_cao_tuan.py", "ds-lich", env=env)
    can(sau == truoc and "thu-xem-truoc" not in sau, "chế độ xem trước đã tạo lịch thật")
    for g in ("25:99", "8h30"):
        rc, out = chay(ctx, "bao_cao_tuan.py", "dat-lich", cfg, "--gio", g, env=env)
        can(rc == 2 and "HH:MM" in out, f"giờ {g} sai phải báo lỗi: " + out[-200:])
    rc, out = chay(ctx, "bao_cao_tuan.py", "dat-lich", cfg, "--thu", "t9", env=env)
    can(rc == 2 and "--thu" in out, "thứ sai phải báo lỗi")
    # chưa lưu token: bị chặn, --xac-nhan không tạo gì
    rc, out = chay(ctx, "bao_cao_tuan.py", "dat-lich", cfg, "--ten", "thu-xem-truoc", "--xac-nhan", env=moi_env(ctx, ctx.thu / "cfg-trong-d"))
    can(rc == 2 and "CHẶN" in out and "luu-telegram" in out and "CHƯA TẠO GÌ" in out, "chưa có token mà --xac-nhan vẫn tạo hoặc không chặn: " + out[-300:])
    # token chỉ có trong biến môi trường: lịch nền không nhận được
    rc, out = chay(ctx, "bao_cao_tuan.py", "dat-lich", cfg, "--ten", "thu-xem-truoc", "--xac-nhan",
                   env=moi_env(ctx, ctx.thu / "cfg-trong-d", TELEGRAM_BOT_TOKEN=BI_MAT_GIA, TELEGRAM_CHAT_ID=CHAT_GIA))
    can(rc == 2 and "KHÔNG nhận biến này" in out and BI_MAT_GIA not in out, "token chỉ ở biến môi trường phải bị chặn: " + out[-300:])
    rc, sau = chay(ctx, "bao_cao_tuan.py", "ds-lich", env=env)
    can(sau == truoc, "các lần bị chặn vẫn tạo lịch")
    rc, out = chay(ctx, "bao_cao_tuan.py", "go-lich", "--ten", "thu-xem-truoc", env=env)
    can(rc == 0 and "Không có lịch nào" in out, "gỡ lịch không có phải báo không có gì")
    return "xem trước không tạo gì, cảnh báo thư mục tạm, nêu trình Python, nhắc máy phải bật; giờ/thứ sai bị chặn; thiếu token hoặc token chỉ ở biến môi trường thì chặn --xac-nhan"


def t_p1l(ctx, thu_muc_thu=None):
    mac = sys.platform == "darwin"
    ten = f"thu-{os.getpid()}"
    w = Path(thu_muc_thu) if thu_muc_thu else Path.home() / f"gsc-thu-{os.getpid()}"
    w = w / f"lich-{os.getpid()}"
    shutil.copytree(NS, w / "ns")
    cfgdir = w / "cfg"
    srv = MG.TelegramGia(BI_MAT_GIA)
    sua_cau_hinh(w / "ns", telegram={"gui": True, "api_goc": srv.goc})
    cfg = w / "ns" / "cau-hinh.json"
    label = ("com.phantichgsc." if mac else "phan-tich-gsc-") + ten
    env = moi_env(ctx, cfgdir, TELEGRAM_BOT_TOKEN=BI_MAT_GIA, TELEGRAM_CHAT_ID=CHAT_GIA)
    nhat = []

    def ds():
        rc, out = chay(ctx, "bao_cao_tuan.py", "ds-lich", env=moi_env(ctx, cfgdir))
        can(rc == 0, "ds-lich lỗi: " + out[-200:])
        return out
    try:
        rc, out = chay(ctx, "bao_cao_tuan.py", "luu-telegram", env=env)
        can(rc == 0, "luu-telegram lỗi: " + out[-200:])
        rc, out = chay(ctx, "bao_cao_tuan.py", "dat-lich", cfg, "--ten", ten, "--thu", "cn", "--gio", "03:33", "--xac-nhan", env=moi_env(ctx, cfgdir))
        can(rc == 0 and "ĐÃ TẠO" in out, "tạo lịch thật không được: " + out[-400:])
        can("CẢNH BÁO" not in out, "thư mục thử lịch bị coi là thư mục tạm: " + out[-300:])
        nhat.append("tạo: " + [ln for ln in out.splitlines() if "ĐÃ TẠO" in ln][0])
        d = ds()
        can(ten in d, "ds-lich không liệt kê lịch vừa tạo: " + d)
        nhat.append("liệt kê khi đang có lịch: " + d.strip().replace("\n", " // ")[:200])
        # lịch không chứa token
        if mac:
            pl = Path.home() / "Library" / "LaunchAgents" / f"{label}.plist"
            can(pl.is_file() and BI_MAT_GIA not in pl.read_text(encoding="utf-8", errors="replace"), "tệp lịch có token hoặc không có")
            r = subprocess.run(["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/{label}"], capture_output=True, timeout=60)
            can(r.returncode == 0, "launchctl kickstart lỗi: " + (r.stderr or b"").decode("utf-8", "replace"))
        else:
            cmdf = w / "ns" / "nhat-ky-lich" / f"chay-{ten}.cmd"
            can(cmdf.is_file() and BI_MAT_GIA not in cmdf.read_text(encoding="utf-8", errors="replace"), "tệp lệnh lịch có token hoặc không có")
            r = subprocess.run(["schtasks", "/Run", "/TN", label], capture_output=True, timeout=60)
            can(r.returncode == 0, "schtasks /Run lỗi: " + (r.stdout + r.stderr).decode("utf-8", "replace"))
        han = time.time() + 420
        while time.time() < han and not srv.tin:
            time.sleep(3)
        log = w / "ns" / "nhat-ky-lich" / f"lich-{ten}.log"
        can(srv.tin, "đã kích chạy nhưng sau 7 phút máy chủ giả chưa nhận tin (lịch không chạy hoặc lỗi). Log: "
            + (log.read_text(encoding="utf-8", errors="replace")[-300:] if log.exists() else "không có"))
        t = srv.tin[0]
        can(t["chat_id"] == CHAT_GIA and all(x in t["text"] for _, x in SITES), "tin do lịch gửi thiếu site hoặc sai nhóm")
        can(not tim_khong_co(w, BI_MAT_GIA, bo_qua=(cfgdir / "telegram.json",)), "token lọt ra tệp trong thư mục thử lịch")
        nhat.append(f"lịch kích chạy ngay: máy chủ giả nhận {len(srv.tin)} tin ({len(t['text'])} ký tự), nhóm đúng, đủ 3 site, token không lọt")
    finally:
        rc, out = chay(ctx, "bao_cao_tuan.py", "go-lich", "--ten", ten, "--xac-nhan", env=moi_env(ctx, cfgdir))
        nhat.append("gỡ: " + out.strip().replace("\n", " // ")[:300])
        sau = ds()
        nhat.append("LIỆT KÊ SAU KHI GỠ: " + sau.strip().replace("\n", " // "))
        con = ten in sau
        if mac:
            con = con or (Path.home() / "Library" / "LaunchAgents" / f"{label}.plist").exists() or \
                subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{label}"], capture_output=True).returncode == 0
        else:
            con = con or subprocess.run(["schtasks", "/Query", "/TN", label], capture_output=True).returncode == 0
        srv.dung()
        shutil.rmtree(w if thu_muc_thu else w.parent, ignore_errors=True)
        CHI_TIET.append(("P1L", nhat))
        if con:
            raise Hong("CHƯA GỠ SẠCH lịch thử " + label + " — phải gỡ tay: " + " | ".join(nhat[-2:]))
    return "tạo, kích chạy ngay với máy chủ Telegram giả, tin tới đúng nhóm đủ 3 site, token không lọt, gỡ sạch (liệt kê sau khi gỡ không còn)"



STUB_GSC = """import os, pathlib, shutil, sys
a = sys.argv[1:]
with open(os.environ["GSC_STUB_LOG"], "a", encoding="utf-8") as f:
    f.write(" ".join(a) + "\\n")
if os.environ.get("GSC_STUB_LOI"):
    print("loi gia lap, chuoi bi mat " + os.environ["GSC_STUB_LOI"])
    sys.exit(1)
ra = pathlib.Path(a[a.index("--ra") + 1])
ra.mkdir(parents=True)
nguon = pathlib.Path(os.environ["GSC_STUB_NGUON"])
if "--ngay" in a:
    shutil.copy(nguon / "7-ngay" / "2026-11-08" / "truy-van-trang-90.csv", ra)
else:
    for t in (nguon / "90-ngay" / "2026-11-08").glob("*.csv"):
        shutil.copy(t, ra)
"""


def t_p1k(ctx):
    """Kéo trước: chạy với một gsc.py GIẢ (ghi sẵn CSV, không gọi Google) để kiểm logic thư mục theo ngày, chạy lại, lỗi kéo. Không kiểm OAuth thật."""
    d = ctx.thu / f"sc-gia-{next(DEM_MUT)}"
    shutil.copytree(ctx.sc, d, ignore=shutil.ignore_patterns("__pycache__"))
    (d / "gsc.py").write_text(STUB_GSC, encoding="utf-8")
    c2 = Ctx(d, ctx.thu)
    ns = sao_ns(ctx, "p1k")
    sua_cau_hinh(ns, keo_truoc=True, telegram={"gui": False})
    (ns / "theo-doi").mkdir(exist_ok=True)
    (ns / "theo-doi" / "la-xanh.csv").write_text("trang,tu_khoa,ngay_doi\n", encoding="utf-8")
    nhat = ctx.thu / f"stub-{next(DEM_MUT)}.log"
    cfgd = ctx.thu / f"cfg-k-{next(DEM_MUT)}"
    cfgd.mkdir()
    env = moi_env(ctx, cfgd, GSC_STUB_LOG=str(nhat), GSC_STUB_NGUON=str(ns / "la-xanh"))
    cfg = ns / "cau-hinh.json"
    # chưa đăng nhập OAuth: nói rõ, dùng dữ liệu có sẵn
    rc, out = chay(c2, "bao_cao_tuan.py", "chay", cfg, "--khong-gui", "--hom-nay", "2026-11-14", env=env)
    can(rc == 0 and "chưa đăng nhập OAuth" in out and not nhat.exists(), "chưa có token.json phải bỏ qua bước kéo và nói rõ: " + out[-300:])
    (cfgd / "token.json").write_text("{}", encoding="utf-8")
    # đã đăng nhập: kéo (giả) vào thư mục theo ngày kết thúc = hôm nay trừ 3
    rc, out = chay(c2, "bao_cao_tuan.py", "chay", cfg, "--khong-gui", "--hom-nay", "2026-11-14", env=env)
    can(rc == 0, "kéo trước (gsc.py giả) lỗi: " + out[-300:])
    for slug in ("la-xanh", "hat-nau", "goc-pho"):
        t = ns / slug / "90-ngay" / "2026-11-11"
        can(t.is_dir() and len(list(t.glob("*.csv"))) == 6, f"{slug}: chưa có thư mục kéo 2026-11-11 đủ 6 tệp")
    can((ns / "la-xanh" / "7-ngay" / "2026-11-11" / "truy-van-trang-90.csv").is_file(), "site có bảng theo dõi phải kéo thêm 7 ngày")
    can(not (ns / "hat-nau" / "7-ngay" / "2026-11-11").exists(), "site không có bảng theo dõi không cần kéo 7 ngày")
    dong = nhat.read_text(encoding="utf-8").splitlines()
    can(len(dong) == 4 and "keo --site sc-domain:la-xanh.example --ra" in dong[0] and sum("--ngay 7" in x for x in dong) == 1, f"lệnh gọi gsc.py sai: {dong}")
    h = {r["site"]: r for r in csv_so(ns / "ket-qua" / "bao-cao-tuan-2026-11-14.csv")}
    can(all(r["ngay_du_lieu"] == "2026-11-11" for r in h.values()), "báo cáo phải dùng lần kéo mới (2026-11-11)")
    can(not list(ns.rglob("*.dang-keo")), "còn thư mục kéo dở")
    # chạy lại cùng ngày: không kéo lại
    rc, out = chay(c2, "bao_cao_tuan.py", "chay", cfg, "--khong-gui", "--hom-nay", "2026-11-14", env=env)
    can(rc == 0 and len(nhat.read_text(encoding="utf-8").splitlines()) == 4 and "đã có lần kéo" in out, "chạy lại cùng ngày đã kéo lại")
    # kéo lỗi: dùng dữ liệu cũ, báo rõ, không để thư mục dở, chuỗi bí mật bị che
    env2 = dict(env, GSC_STUB_LOI=BI_MAT_GIA)
    rc, out = chay(c2, "bao_cao_tuan.py", "chay", cfg, "--khong-gui", "--hom-nay", "2026-11-22", env=env2)
    can(rc == 0 and "kéo lỗi" in out and "dùng dữ liệu cũ" in out, "kéo lỗi phải báo rõ và vẫn làm báo cáo: " + out[-300:])
    can(not (ns / "la-xanh" / "90-ngay" / "2026-11-19").exists() and not list(ns.rglob("*.dang-keo")), "kéo lỗi để lại thư mục dở")
    h = {r["site"]: r for r in csv_so(ns / "ket-qua" / "bao-cao-tuan-2026-11-22.csv")}
    can(all(r["ngay_du_lieu"] == "2026-11-11" for r in h.values()), "kéo lỗi thì báo cáo phải dùng lần kéo cũ nhất còn có")
    can("CŨ" in (ns / "ket-qua" / "bao-cao-tuan-2026-11-22.md").read_text(encoding="utf-8"), "dữ liệu cũ phải được ghi là CŨ")
    # --khong-keo
    n0 = len(nhat.read_text(encoding="utf-8").splitlines())
    rc, out = chay(c2, "bao_cao_tuan.py", "chay", cfg, "--khong-gui", "--khong-keo", "--hom-nay", "2026-11-28", env=env)
    can(rc == 0 and len(nhat.read_text(encoding="utf-8").splitlines()) == n0, "--khong-keo vẫn kéo")
    can(BI_MAT_GIA not in out, "chuỗi bí mật lọt ra màn hình khi kéo lỗi")
    return "kéo trước bằng gsc.py giả: không có token thì bỏ qua và nói rõ; có thì kéo vào 90-ngay/<ngày>/ (và 7-ngay khi có bảng theo dõi), chạy lại không kéo lại, kéo lỗi dùng dữ liệu cũ và báo rõ, không để thư mục dở (chưa thử OAuth thật)"


# ------------------------------------------------------------------ P2: so hai kỳ nhiều site
def t_p2(ctx):
    ns = sao_ns(ctx, "p2")
    ra = ctx.thu / "p2-ra"
    rc, out = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns / "cau-hinh.json", "--ra", ra, "--hom-nay", HOM)
    can(rc == 0, f"so hai kỳ mã thoát {rc}: " + out[-400:])
    can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "Bước tiếp:" in out, "thiếu khối DÁN hoặc Bước tiếp")
    hang = {r["site"]: r for r in csv_so(ra / f"so-hai-ky-28-ngay-{HOM}.csv")}
    can(len(hang) == 3, "CSV phải đủ 3 site, một dòng mỗi site")
    for slug, ten in SITES:
        d = ns / slug / "90-ngay" / "2026-11-08"
        cn, hn = tong_tep(d / "trang-ky-nay.csv")
        ct, ht = tong_tep(d / "trang-ky-truoc.csv")
        r = hang[ten]
        can(r["trang_thai"] == "ĐỦ" and int(r["click_nay"]) == cn and int(r["click_truoc"]) == ct and int(r["hien_thi_nay"]) == hn and int(r["hien_thi_truoc"]) == ht,
            f"{ten}: tổng sai ({r['click_nay']}/{cn}, {r['click_truoc']}/{ct})")
        can(r["ky_nay"] == "12/10/2026 đến 08/11/2026" and r["ky_truoc"] == "14/09/2026 đến 11/10/2026", f"{ten}: khoảng ngày kỳ sai: {r['ky_nay']} / {r['ky_truoc']}")
        can(f"click {vn(ct)} sang {vn(cn)}" in out, f"{ten}: khối DÁN không có số click")
    lon = csv_so(ra / f"thay-doi-lon-28-ngay-{HOM}.csv")
    la = [(x["trang"].rstrip("/").rsplit("/", 1)[1], x["huong"]) for x in lon if "la-xanh" in x["trang"]]
    can(("sen-da", "giảm") in la and ("xuong-rong-mini", "tăng") in la, f"thay đổi lớn của Lá Xanh không có sen-da giảm, xuong-rong-mini tăng: {la}")
    # kiểu tháng
    rc, out = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns / "cau-hinh.json", "--kieu", "thang", "--ra", ra, "--hom-nay", HOM)
    can(rc == 0, "kiểu tháng lỗi: " + out[-300:])
    th = {r["site"]: r for r in csv_so(ra / f"so-hai-ky-thang-{HOM}.csv")}
    for slug, ten in SITES:
        tt = csv_so(ns / slug / "90-ngay" / "2026-11-08" / "theo-thang.csv")
        d = {x["thang"]: x for x in tt}
        r = th[ten]
        can(r["ky_nay"] == "2026-10" and r["ky_truoc"] == "2026-09" and int(r["click_nay"]) == int(d["2026-10"]["clicks"]) and int(r["click_truoc"]) == int(d["2026-09"]["clicks"]),
            f"{ten}: kiểu tháng phải so 2026-10 với 2026-09 (tháng 11 chưa đủ ngày): {r['ky_nay']} {r['click_nay']}")
    can("chưa đủ ngày" in (ra / f"so-hai-ky-thang-{HOM}.md").read_text(encoding="utf-8"), "kiểu tháng không ghi rõ đã bỏ tháng chưa đủ ngày")
    return "3 site: tổng hai kỳ 28 ngày và khoảng ngày đúng tính độc lập, thay đổi lớn đúng trang cài sẵn; kiểu tháng bỏ tháng chưa đủ ngày"


def t_p2e(ctx):
    ns = sao_ns(ctx, "p2e")
    d = ns / "goc-pho" / "90-ngay" / "2026-11-08"
    (d / "trang-ky-truoc.csv").unlink()                                   # thiếu kỳ trước
    shutil.rmtree(ns / "hat-nau")                                         # thiếu cả site
    ra = ctx.thu / f"p2e-ra-{next(DEM_MUT)}"
    rc, out = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns / "cau-hinh.json", "--ra", ra, "--hom-nay", HOM)
    can(rc == 1, f"có site không có dữ liệu thì mã thoát phải 1, được {rc}")
    hang = {r["site"]: r for r in csv_so(ra / f"so-hai-ky-28-ngay-{HOM}.csv")}
    can(len(hang) == 3, f"site thiếu bị bỏ lặng lẽ khỏi CSV: {list(hang)}")
    can(hang["Studio ảnh Góc Phố"]["trang_thai"] == "THIẾU DỮ LIỆU" and "kỳ trước" in hang["Studio ảnh Góc Phố"]["ghi_chu"], "site thiếu kỳ trước phải ghi THIẾU DỮ LIỆU và nêu kỳ nào")
    can(hang["Quán cà phê Hạt Nâu"]["trang_thai"] == "KHÔNG CÓ DỮ LIỆU", "site mất thư mục phải ghi KHÔNG CÓ DỮ LIỆU")
    can(hang["Cửa hàng cây Lá Xanh"]["trang_thai"] == "ĐỦ" and int(hang["Cửa hàng cây Lá Xanh"]["click_nay"]) > 0, "site đủ dữ liệu bị ảnh hưởng bởi site hỏng")
    can("THIẾU DỮ LIỆU" in out and "KHÔNG CÓ DỮ LIỆU" in out and "Studio ảnh Góc Phố" in out and "Quán cà phê Hạt Nâu" in out, "khối DÁN không nêu rõ hai site thiếu")
    can("Bước tiếp: báo người dùng các site lỗi" in out, "Bước tiếp khi có site lỗi phải là báo/hỏi người dùng")
    md = (ra / f"so-hai-ky-28-ngay-{HOM}.md").read_text(encoding="utf-8")
    can(md.count("\n## ") == 3, "md phải có mục cho cả 3 site")
    # chỉ thiếu kỳ: cảnh báo, mã thoát 0
    ns2 = sao_ns(ctx, "p2e2")
    (ns2 / "goc-pho" / "90-ngay" / "2026-11-08" / "trang-ky-truoc.csv").unlink()
    rc, out = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns2 / "cau-hinh.json", "--ra", ctx.thu / f"p2e2-ra-{next(DEM_MUT)}", "--hom-nay", HOM)
    can(rc == 0 and "THIẾU DỮ LIỆU" in out and "thiếu kỳ trước" in out, f"chỉ thiếu một kỳ phải là cảnh báo (mã 0) và nói rõ (rc={rc}): " + out[-300:])
    # kỳ trước toàn 0
    ns3 = sao_ns(ctx, "p2e3")
    p = ns3 / "goc-pho" / "90-ngay" / "2026-11-08" / "trang-ky-truoc.csv"
    p.write_text("page,clicks,impressions,ctr,position\nhttps://goc-pho.example/x/,0,0,0,0\n", encoding="utf-8")
    rc, out = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns3 / "cau-hinh.json", "--ra", ctx.thu / f"p2e3-ra-{next(DEM_MUT)}", "--hom-nay", HOM)
    can(rc == 0 and "toàn số 0" in out, "kỳ trước toàn 0 phải được nói rõ: " + out[-300:])
    # báo cáo tuần cũng nói rõ
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns2 / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can(rc == 0 and "THIẾU DỮ LIỆU:** kỳ trước" in (ns2 / "ket-qua" / f"bao-cao-tuan-{HOM}.md").read_text(encoding="utf-8"), "báo cáo tuần không nói rõ site thiếu kỳ")
    return "thiếu kỳ trước: ghi THIẾU DỮ LIỆU (mã 0); mất cả site: KHÔNG CÓ DỮ LIỆU (mã 1); kỳ toàn 0 nói rõ; cả 3 site luôn có mặt; site đủ không bị ảnh hưởng"


# ------------------------------------------------------------------ P3: tiêu đề
TIEU_DE_MOI = {"chau-cay-de-ban": "Chậu cây để bàn giá từ nhỏ đến lớn, đẹp và bền",
               "cay-luoi-ho": "Cây lưỡi hổ giá bao nhiêu? Bảng giá theo kích thước",
               "cay-kim-tien": "Cây kim tiền giá tốt, nhiều kích cỡ, giao tận nơi"}
TIEU_DE_CU = {"/chau-cay-de-ban/": "Chậu cây để bàn - Cửa hàng cây Lá Xanh", "/cay-luoi-ho/": "Cây lưỡi hổ &amp; chăm sóc | Lá Xanh",
              "/cay-kim-tien/": "Cây kim tiền - Lá Xanh"}


def chon_la_xanh(ctx, ns, ra=None, nhieu=()):
    ra = ra or ctx.thu / (ns.name + "-dx")
    rc, out = chay(ctx, "tieu_de.py", "chon", ns / "la-xanh" / "90-ngay" / "2026-10-04", "--ra", ra, *nhieu)
    can(rc == 0, "chon lỗi: " + out[-300:])
    return ra / "de-xuat-tieu-de.csv", out


def ghi_dx(f, sua):
    """Sửa các dòng của tệp đề xuất. sua(hang) sửa tại chỗ."""
    with open(f, encoding="utf-8-sig", newline="") as fh:
        r = csv.DictReader(fh)
        cot, hang = r.fieldnames, list(r)
    sua(hang)
    with open(f, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cot)
        w.writeheader()
        w.writerows(hang)


def slug_trang(url):
    return url.rstrip("/").rsplit("/", 1)[1]


def t_p3(ctx):
    ns = sao_ns(ctx, "p3")
    dx, out = chon_la_xanh(ctx, ns)
    hang = csv_so(dx)
    can([slug_trang(r["trang"]) for r in hang][:3] == ["chau-cay-de-ban", "cay-luoi-ho", "cay-kim-tien"] or {slug_trang(r["trang"]) for r in hang} == {"chau-cay-de-ban", "cay-luoi-ho", "cay-kim-tien"},
        f"máy phải chọn đúng ba trang cài sẵn (vị trí tốt, CTR thấp): {[slug_trang(r['trang']) for r in hang]}")
    tv = {(r["query"], r["page"]): r for r in csv_so(ns / "la-xanh" / "90-ngay" / "2026-10-04" / "truy-van-trang-90.csv")}
    for r in hang:
        x = tv[(r["tu_khoa_chinh"], r["trang"])]
        can(int(r["hien_thi"]) == int(x["impressions"]) and int(r["click"]) == int(x["clicks"]) and float(r["vi_tri"]) == float(x["position"]),
            f"số liệu dòng {r['stt']} khác tệp gốc")
        can(float(r["vi_tri"]) <= 10.49 and float(r["ctr_pct"]) < 0.6 * float(r["ctr_muc_tieu_pct"]), "dòng chọn không thoả luật vị trí tốt, CTR thấp")
        can(r["tieu_de_moi"] == "" and r["nguoi_viet"].startswith("trợ lý AI"), "máy không được tự điền tiêu đề mới; cột nguoi_viet phải ghi trợ lý AI")
    can(int(hang[0]["them_click_uoc_tinh"]) >= int(hang[-1]["them_click_uoc_tinh"]), "chưa xếp theo số click có thể thêm")
    can("DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "Bước tiếp:" in out and "lay-tieu-de" in out, "thiếu khối DÁN hoặc Bước tiếp")
    # không ghi đè
    ghi_dx(dx, lambda h: h[0].update(tieu_de_moi="Dấu vết người viết"))
    rc, out = chay(ctx, "tieu_de.py", "chon", ns / "la-xanh" / "90-ngay" / "2026-10-04", "--ra", dx.parent)
    can(rc == 0 and "không ghi đè" in out and "Dấu vết người viết" in dx.read_text(encoding="utf-8"), "chon chạy lại đã ghi đè tiêu đề đã viết")
    rc, out = chay(ctx, "tieu_de.py", "chon", ns / "la-xanh" / "90-ngay" / "2026-10-04", "--ra", dx.parent, "--ghi-de")
    can("Dấu vết người viết" not in dx.read_text(encoding="utf-8"), "--ghi-de không ghi đè")
    # thư mục site: lấy lần kéo mới nhất
    rc, out = chay(ctx, "tieu_de.py", "chon", ns / "la-xanh", "--ra", ctx.thu / "p3-goc")
    can(rc == 0 and csv_so(ctx.thu / "p3-goc" / "de-xuat-tieu-de.csv")[0]["den_ngay"] == "2026-11-08", "thư mục site phải lấy lần kéo mới nhất")
    rc, out = chay(ctx, "tieu_de.py", "chon", ns / "la-xanh" / "90-ngay" / "2026-10-04", "--ra", ctx.thu / "p3-rong", "--hien-thi-toi-thieu", "9999999")
    can(rc == 0 and "Không có trang nào" in out, "không có trang nào thì phải nói rõ")
    return "chọn đúng 3 trang cài sẵn, số liệu khớp tệp gốc, xếp theo click có thể thêm, không tự viết tiêu đề, không ghi đè khi chạy lại"


def t_p3f(ctx):
    ns = sao_ns(ctx, "p3f")
    dx, _ = chon_la_xanh(ctx, ns)
    web = MG.TrangGia({"/chau-cay-de-ban/": TIEU_DE_CU["/chau-cay-de-ban/"], "/cay-luoi-ho/": None})
    try:
        ghi_dx(dx, lambda h: h.append(dict(h[0], stt="9", trang="file:///khong-duoc-doc", tu_khoa_chinh="x", tieu_de_cu="")))
        rc, out = chay(ctx, "tieu_de.py", "lay-tieu-de", dx, "--thay-goc", f"https://la-xanh.example={web.goc}", "--nghi", "0")
        can(rc == 0, "lay-tieu-de lỗi: " + out[-300:])
        h = {slug_trang(r["trang"]) if r["trang"].startswith("http") else "file": r for r in csv_so(dx)}
        can(h["chau-cay-de-ban"]["tieu_de_cu"] == "Chậu cây để bàn - Cửa hàng cây Lá Xanh", f"không lấy đúng tiêu đề: {h['chau-cay-de-ban']['tieu_de_cu']!r}")
        can(h["cay-luoi-ho"]["tieu_de_cu"] == "" and "trang không có thẻ title" in h["cay-luoi-ho"]["ghi_chu"], "trang không có title phải ghi rõ")
        can(h["cay-kim-tien"]["tieu_de_cu"] == "" and "HTTP 404" in h["cay-kim-tien"]["ghi_chu"], "trang 404 phải ghi HTTP 404")
        can(h["file"]["tieu_de_cu"] == "" and "chỉ nhận địa chỉ http" in h["file"]["ghi_chu"], "địa chỉ file:// phải bị từ chối")
        can("KHÔNG LẤY ĐƯỢC" in out and "hỏi người dùng tiêu đề hiện tại" in out, "thiếu thông báo và Bước tiếp là hỏi người dùng")
        can("ĐỪNG dừng để hỏi" in out and "VẪN viết cột tieu_de_moi" in out and "chưa kiểm khác tiêu đề cũ" in out and "lượt hỏi cuối" in out and "CẤM tự điền tiêu đề cũ giả định" in out,
            "Bước tiếp khi không lấy được tiêu đề cũ phải bảo VẪN viết tiêu đề mới, chạy kiem, hỏi ở lượt cuối, cấm điền giả định: " + out[-500:])
        n = len(web.da_goi)
        rc, out = chay(ctx, "tieu_de.py", "lay-tieu-de", dx, "--thay-goc", f"https://la-xanh.example={web.goc}", "--nghi", "0")
        can("/chau-cay-de-ban/" not in web.da_goi[n:], "chạy lại đã tải lại trang đã có tiêu đề cũ (phải chỉ làm phần chưa xong)")
    finally:
        web.dung()
    return "đọc thẻ title (có HTML entity), trang không có title/404/file:// được ghi rõ lý do, chạy lại chỉ làm dòng còn thiếu"


def hang_kiem(ten_cot_tu_khoa, cu, moi, stt):
    return {"stt": str(stt), "trang": f"https://vi-du.example/{stt}/", "tu_khoa_chinh": ten_cot_tu_khoa, "tieu_de_cu": cu, "tieu_de_moi": moi, "nguoi_viet": "trợ lý AI"}


def t_p3k(ctx):
    f = ctx.thu / "p3k.csv"
    cot = ["stt", "trang", "tu_khoa_chinh", "tieu_de_cu", "tieu_de_moi", "nguoi_viet"]

    def ghi(ds):
        with open(f, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cot)
            w.writeheader()
            w.writerows(ds)
    dai = "Chậu cây để bàn giá rẻ đẹp bền cho văn phòng và nhà ở giao nhanh"        # > 60
    ca = [hang_kiem("chậu cây để bàn giá", "Cũ 1", "Chậu cây để bàn giá từ nhỏ đến lớn, đẹp", 1),     # đạt
          hang_kiem("chậu cây để bàn giá", "Cũ 2", dai, 2),                                            # dài
          hang_kiem("cây kim tiền giá", "Cũ 3", "Kim tiền", 3),                                         # ngắn và thiếu từ khoá
          hang_kiem("cây kim tiền giá", "Cũ 4", "Mua cây lưỡi hổ để bàn làm việc đẹp", 4),            # thiếu từ khoá
          hang_kiem("sen đá giá", "Sen đá giá rẻ nhất thị trường", "SEN ĐÁ GIÁ RẺ NHẤT THỊ TRƯỜNG", 5),   # giống cũ
          hang_kiem("xương rồng mini giá", "Cũ 6", "Xương rồng mini giá tốt tại cửa hàng", 6),       # trùng với 7
          hang_kiem("xương rồng mini giá", "Cũ 7", "xuong rong mini gia tot tai cua hang", 7),         # trùng (không dấu)
          hang_kiem("giỏ treo cây giá", "Cũ 8", "Giá giỏ treo cây đẹp dùng trong nhà", 8),             # khác thứ tự: đạt, lưu ý
          hang_kiem("ảnh thẻ lấy ngay", "Cũ 9", "", 9),                                                # chưa viết
          hang_kiem("chụp ảnh cưới giá", "Cũ 10", "Chup anh cuoi gia tron goi dep tu nhien", 10),    # không dấu mà đủ cụm: đạt
          hang_kiem("hoa hồng thơm giá", "", "Hoa hồng thơm giá tốt giao tận nhà", 11)]             # chưa có tiêu đề cũ: đạt nhưng chưa kiểm khác cũ
    ghi(ca)
    rc, out = chay(ctx, "tieu_de.py", "kiem", f)
    can(rc == 1, f"có dòng không đạt thì mã thoát phải 1 (được {rc})")

    def dong(n):
        m = re.search(rf"^{n}\) .*?\n(?:.*\n){{2}}   kết quả: (.*)$", out, re.M)
        return m.group(1) if m else ""
    can(dong(1).startswith("ĐẠT"), f"dòng 1 phải đạt: {dong(1)}")
    can("quá dài" in dong(2), f"dòng 2 phải quá dài: {dong(2)}")
    can("quá ngắn" in dong(3) and "thiếu từ khoá chính" in dong(3), f"dòng 3: {dong(3)}")
    can("thiếu từ khoá chính" in dong(4), f"dòng 4 thiếu từ khoá: {dong(4)}")
    can("giống tiêu đề cũ" in dong(5), f"dòng 5: {dong(5)}")
    can("trùng tiêu đề mới của dòng 7" in dong(6) and "trùng tiêu đề mới của dòng 6" in dong(7), f"dòng 6, 7 trùng nhau: {dong(6)} | {dong(7)}")
    can(dong(8).startswith("ĐẠT, lưu ý"), f"dòng 8 khác thứ tự phải đạt có lưu ý: {dong(8)}")
    can(dong(9).startswith("CHƯA CÓ"), f"dòng 9: {dong(9)}")
    can(dong(10).startswith("ĐẠT"), f"dòng 10 (không dấu) phải đạt: {dong(10)}")
    can(dong(11).startswith("ĐẠT") and "chưa kiểm khác tiêu đề cũ" in dong(11) and "chưa có tiêu đề cũ" in dong(11),
        f"dòng 11 (không có tiêu đề cũ) phải ghi rõ chưa kiểm khác tiêu đề cũ: {dong(11)}")
    can("chưa kiểm khác tiêu đề cũ" not in dong(1), f"dòng 1 có tiêu đề cũ mà vẫn ghi chưa kiểm: {dong(1)}")
    can("TỔNG: 4 đạt, 6 cần sửa, 1 chưa có tiêu đề mới; 1 trang chưa kiểm được 'khác tiêu đề cũ'" in out, "dòng TỔNG sai: " + [x for x in out.splitlines() if x.startswith("TỔNG")][0])
    can("khác tiêu đề cũ nếu đã có tiêu đề cũ" in out, "dòng đầu khối vẫn nói chắc là đã kiểm khác tiêu đề cũ")
    can("do trợ lý AI viết" in out, "bản in phải ghi rõ ai viết tiêu đề mới")
    ghi([ca[0], ca[7], ca[9]])
    rc, out = chay(ctx, "tieu_de.py", "kiem", f)
    can(rc == 0 and "TỔNG: 3 đạt, 0 cần sửa, 0 chưa có" in out and "Bước tiếp: đưa bảng trên cho người dùng duyệt" in out, "ba dòng đạt phải mã thoát 0 và Bước tiếp là đưa người dùng duyệt: " + out[-300:])
    can("chưa kiểm" not in out, "đủ tiêu đề cũ thì không được ghi chưa kiểm: " + out[-300:])
    ghi([ca[0], ca[10]])
    rc, out = chay(ctx, "tieu_de.py", "kiem", f)
    can(rc == 0 and "TỔNG: 2 đạt, 0 cần sửa, 0 chưa có tiêu đề mới; 1 trang chưa kiểm được" in out and "lay-tieu-de" in out.split("=== HẾT KHỐI ===")[1],
        "dòng thiếu tiêu đề cũ phải được đếm ở TỔNG và Bước tiếp phải chỉ cách lấy tiêu đề cũ: " + out[-400:])
    return ("bắt tiêu đề quá dài, quá ngắn, thiếu từ khoá, giống tiêu đề cũ, trùng nhau, chưa viết; chấp nhận không dấu và khác thứ tự (có lưu ý); ghi rõ do trợ lý AI viết; "
            "dòng chưa có tiêu đề cũ ghi rõ chưa kiểm khác tiêu đề cũ và được đếm ở TỔNG")


def so_tuan(ns, slug, ngay, query, page):
    p = ns / slug / "7-ngay" / ngay / "truy-van-trang-90.csv"
    for r in csv_so(p):
        if r["query"] == query and r["page"] == page:
            return int(r["impressions"]), int(r["clicks"])
    return 0, 0


def chuan_bi_theo_doi(ctx, ns, ten):
    """Chọn, lấy tiêu đề cũ (máy chủ giả), AI giả viết tiêu đề mới, kiểm, bắt đầu theo dõi. Trả (đề xuất, bảng)."""
    ten = f"{ten}-{next(DEM_MUT)}"
    dx, _ = chon_la_xanh(ctx, ns, ctx.thu / (ten + "-dx"))
    web = MG.TrangGia(TIEU_DE_CU)
    try:
        rc, out = chay(ctx, "tieu_de.py", "lay-tieu-de", dx, "--thay-goc", f"https://la-xanh.example={web.goc}", "--nghi", "0")
        can(rc == 0, "lay-tieu-de lỗi: " + out[-300:])
    finally:
        web.dung()
    ghi_dx(dx, lambda h: [r.update(tieu_de_moi=TIEU_DE_MOI[slug_trang(r["trang"])]) for r in h])
    rc, out = chay(ctx, "tieu_de.py", "kiem", dx)
    can(rc == 0 and "TỔNG: 3 đạt" in out, "kiem tiêu đề mới không đạt: " + out[-300:])
    bang = ctx.thu / (ten + "-theo-doi.csv")
    rc, out = chay(ctx, "tieu_de.py", "bat-dau", bang, "--tu", dx, "--ngay-doi", "2026-10-11", "--tat-ca", "--hom-nay", HOM)
    can(rc == 0, "bat-dau lỗi: " + out[-300:])
    return dx, bang


def t_p3t(ctx):
    ns = sao_ns(ctx, "p3t")
    dx, bang = chuan_bi_theo_doi(ctx, ns, "p3t")
    dxh = {slug_trang(r["trang"]): r for r in csv_so(dx)}
    bh = csv_so(bang)
    can(len(bh) == 3 and all(r["ngay_doi"] == "2026-10-11" and r["so_tuan_co_du_lieu"] == "0" for r in bh), "bảng mới phải có 3 dòng, ngày đổi 2026-10-11, chưa có tuần nào")
    can(all("chưa đủ dữ liệu" in r["ket_luan"] for r in bh), "bảng mới (chưa có tuần nào) phải ghi chưa đủ dữ liệu")
    b = {slug_trang(r["trang"]): r for r in bh}
    for s, r in b.items():
        can(r["tieu_de_cu"] == TIEU_DE_CU["/" + s + "/"].replace("&amp;", "&") and r["tieu_de_moi"] == TIEU_DE_MOI[s] and r["nguoi_viet"] == "trợ lý AI", f"{s}: tiêu đề cũ/mới/người viết sai")
        for c in ("hien_thi", "click"):
            can(r["truoc_" + c] == dxh[s][c], f"{s}: số liệu trước khác đề xuất")
        can(r["truoc_so_ngay"] == "90" and r["truoc_den_ngay"] == "2026-10-04", "bảng phải ghi số liệu trước tính trên 90 ngày đến 04/10/2026")
    rc, out = chay(ctx, "tieu_de.py", "cap-nhat", bang, "--thu-muc-tuan", ns / "la-xanh", "--hom-nay", HOM)
    can(rc == 0 and "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" in out and "Bước tiếp:" in out, "cap-nhat lỗi: " + out[-300:])
    b = {slug_trang(r["trang"]): r for r in csv_so(bang)}
    tuan = ["2026-10-18", "2026-10-25", "2026-11-01", "2026-11-08"]
    for s, r in b.items():
        q = r["tu_khoa"]
        tc, th = 0, 0
        for k, ng in enumerate(tuan, 1):
            h, c = so_tuan(ns, "la-xanh", ng, q, r["trang"])
            can(r[f"t{k}_den_ngay"] == ng and int(r[f"t{k}_hien_thi"]) == h and int(r[f"t{k}_click"]) == c, f"{s} tuần {k}: số khác tệp tuần ({r[f't{k}_hien_thi']}/{h}, {r[f't{k}_click']}/{c})")
            tc, th = tc + c, th + h
        can(r["so_tuan_co_du_lieu"] == "4", f"{s}: phải có 4 tuần")
    can(b["chau-cay-de-ban"]["ket_luan_ma"] == "tang" and "CTR tăng rõ" in b["chau-cay-de-ban"]["ket_luan"], f"trang A phải CTR tăng rõ: {b['chau-cay-de-ban']['ket_luan']}")
    can(b["cay-luoi-ho"]["ket_luan_ma"] == "khong_ro" and "chưa thấy khác biệt rõ" in b["cay-luoi-ho"]["ket_luan"], f"trang B phải chưa thấy khác biệt rõ: {b['cay-luoi-ho']['ket_luan']}")
    can(b["cay-kim-tien"]["ket_luan_ma"] == "chua_du" and "hiển thị quá ít" in b["cay-kim-tien"]["ket_luan"], f"trang C phải chưa đủ dữ liệu vì ít hiển thị: {b['cay-kim-tien']['ket_luan']}")
    can("tuần 4 (đến 08/11/2026)" in out and "KẾT LUẬN:" in out and "Chưa xác nhận:" in out, "khối DÁN thiếu tuần 4, kết luận hoặc nhắc điều chưa xác nhận")
    md = bang.with_suffix(".md").read_text(encoding="utf-8")
    can("Tuần 4" in md and "do trợ lý AI viết" in md and "Kết luận" in md, "tệp md của bảng theo dõi thiếu mục")
    # chạy lại: không đổi số
    cu = [{k: v for k, v in r.items() if k != "cap_nhat_luc"} for r in csv_so(bang)]
    rc, out = chay(ctx, "tieu_de.py", "cap-nhat", bang, "--thu-muc-tuan", ns / "la-xanh", "--hom-nay", HOM)
    moi = [{k: v for k, v in r.items() if k != "cap_nhat_luc"} for r in csv_so(bang)]
    can(rc == 0 and cu == moi and len(moi) == 3, "chạy lại cap-nhat làm đổi số hoặc nhân dòng")
    # báo cáo tuần nhắc theo dõi
    (ns / "theo-doi").mkdir(exist_ok=True)
    shutil.copy(bang, ns / "theo-doi" / "la-xanh.csv")
    rc, out = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    md2 = (ns / "ket-qua" / f"bao-cao-tuan-{HOM}.md").read_text(encoding="utf-8")
    can(rc == 0 and "Theo dõi tiêu đề: 3 trang đã đổi tiêu đề, tuần có dữ liệu nhiều nhất 4/4: 1 CTR tăng rõ, 1 chưa thấy khác biệt rõ, 1 chưa đủ dữ liệu" in md2,
        "báo cáo tuần không tóm bảng theo dõi")
    return "bảng 4 tuần: tiêu đề cũ/mới, ngày đổi, số trước, 4 tuần sau khớp tệp tuần; kết luận A tăng rõ, B chưa rõ, C chưa đủ dữ liệu; chạy lại không đổi; báo cáo tuần tóm bảng"


def t_p3n(ctx):
    ns = sao_ns(ctx, "p3n")
    dx, bang = chuan_bi_theo_doi(ctx, ns, "p3n")
    # chỉ 2 tuần đầu
    shutil.rmtree(ns / "la-xanh" / "7-ngay" / "2026-11-01")
    shutil.rmtree(ns / "la-xanh" / "7-ngay" / "2026-11-08")
    rc, out = chay(ctx, "tieu_de.py", "cap-nhat", bang, "--thu-muc-tuan", ns / "la-xanh", "--hom-nay", HOM)
    b = csv_so(bang)
    can(rc == 0 and all(r["so_tuan_co_du_lieu"] == "2" and r["ket_luan_ma"] == "chua_du" and "mới có 2/4 tuần" in r["ket_luan"] and "chưa kết luận" in r["ket_luan"] for r in b),
        "chỉ có 2/4 tuần phải ghi chưa đủ dữ liệu, không kết luận: " + out[-300:])
    can("tăng rõ" not in " ".join(r["ket_luan"] for r in b) and "giảm rõ" not in " ".join(r["ket_luan"] for r in b), "kết luận sớm khi mới có 2 tuần")
    can(all(r["t3_den_ngay"] == "" and r["t4_den_ngay"] == "" for r in b), "tuần chưa có tệp phải để trống, không điền số 0")
    can("tuần 3: chưa có tệp 7 ngày" in out, "khối DÁN phải nói tuần 3 chưa có tệp")
    # tệp lệch ngày: 10-23 không được nhận làm tuần 1
    shutil.copytree(ns / "la-xanh" / "7-ngay" / "2026-10-18", ns / "la-xanh" / "7-ngay" / "2026-10-23")
    shutil.rmtree(ns / "la-xanh" / "7-ngay" / "2026-10-18")
    rc, out = chay(ctx, "tieu_de.py", "cap-nhat", bang, "--thu-muc-tuan", ns / "la-xanh", "--hom-nay", HOM)
    b = csv_so(bang)
    can(all(r["t1_den_ngay"] == "" and r["so_tuan_co_du_lieu"] == "1" for r in b), "tệp lệch 5 ngày không được nhận làm tuần 1")
    # không có tệp tuần nào
    shutil.rmtree(ns / "la-xanh" / "7-ngay")
    rc, out = chay(ctx, "tieu_de.py", "cap-nhat", bang, "--thu-muc-tuan", ns / "la-xanh", "--hom-nay", HOM)
    b = csv_so(bang)
    can(rc == 0 and "Chưa thấy lần kéo 7 ngày nào" in out and all("chưa có tệp 7 ngày nào" in r["ket_luan"] for r in b), "không có tệp tuần nào phải nói rõ")
    # đủ 4 tuần nhưng ít hiển thị: ngưỡng cao
    ns2 = sao_ns(ctx, "p3n2")
    dx2, bang2 = chuan_bi_theo_doi(ctx, ns2, "p3n2")
    rc, out = chay(ctx, "tieu_de.py", "cap-nhat", bang2, "--thu-muc-tuan", ns2 / "la-xanh", "--toi-thieu-hien-thi", "100000", "--hom-nay", HOM)
    b = csv_so(bang2)
    can(all(r["ket_luan_ma"] == "chua_du" and "hiển thị quá ít" in r["ket_luan"] for r in b), "ngưỡng hiển thị cao: phải chưa đủ dữ liệu cho mọi dòng")
    return "mới 2/4 tuần: không kết luận; tuần chưa có tệp để trống; tệp lệch 5 ngày không nhận; không có tệp nào và hiển thị quá ít đều nói rõ chưa đủ dữ liệu"


def t_p3b(ctx):
    ns = sao_ns(ctx, "p3b")
    dx, _ = chon_la_xanh(ctx, ns)
    bang = ctx.thu / "p3b-td.csv"
    rc, out = chay(ctx, "tieu_de.py", "bat-dau", bang, "--tu", dx, "--ngay-doi", "2026-10-11", "--tat-ca", "--hom-nay", HOM)
    can(rc == 1 and "DỪNG" in out and "CHƯA CÓ" in out and not bang.exists() and "Bước tiếp:" in out, "tiêu đề chưa viết thì bat-dau phải dừng, không tạo bảng: " + out[-300:])
    ghi_dx(dx, lambda h: [r.update(tieu_de_moi=TIEU_DE_MOI[slug_trang(r["trang"])]) for r in h])
    rc, out = chay(ctx, "tieu_de.py", "bat-dau", bang, "--tu", dx, "--ngay-doi", "2026-10-11", "--hom-nay", HOM)
    can(rc == 2 and "--tat-ca" in out and "không đoán" in out, "thiếu --tat-ca/--trang phải hỏi lại: " + out[-200:])
    rc, out = chay(ctx, "tieu_de.py", "bat-dau", bang, "--tu", dx, "--ngay-doi", "2026-12-01", "--tat-ca", "--hom-nay", HOM)
    can(rc == 2 and "sau ngày hôm nay" in out, "ngày đổi ở tương lai phải bị chặn")
    rc, out = chay(ctx, "tieu_de.py", "bat-dau", bang, "--tu", dx, "--ngay-doi", "2026-10-03", "--tat-ca", "--hom-nay", HOM)
    can(rc == 1 and "lẫn số liệu sau khi đổi" in out and not bang.exists(), "ngày đổi trước ngày kết thúc số liệu 'trước' phải bị chặn: " + out[-300:])
    rc, out = chay(ctx, "tieu_de.py", "bat-dau", bang, "--tu", dx, "--ngay-doi", "2026-10-11", "--trang", "https://khong-co.example/", "--hom-nay", HOM)
    can(rc == 2 and "không có trong đề xuất" in out, "trang lạ phải báo")
    rc, out = chay(ctx, "tieu_de.py", "bat-dau", bang, "--tu", dx, "--ngay-doi", "2026-10-11", "--trang", "https://la-xanh.example/cay-luoi-ho/", "--hom-nay", HOM)
    can(rc == 0 and len(csv_so(bang)) == 1, "bắt đầu theo dõi một trang đã đổi")
    rc, out = chay(ctx, "tieu_de.py", "bat-dau", bang, "--tu", dx, "--ngay-doi", "2026-10-11", "--tat-ca", "--hom-nay", HOM)
    can(rc == 0 and len(csv_so(bang)) == 3 and "thêm 2 dòng (đã có sẵn 1)" in out, "chạy lại phải thêm phần còn thiếu, không nhân đôi dòng đã có: " + out[-200:])
    return "bat-dau dừng khi tiêu đề chưa viết, ngày đổi tương lai hoặc trước ngày số liệu, trang lạ; thiếu --tat-ca/--trang thì hỏi; chạy lại không nhân đôi"


def t_p3p(ctx):
    cot_dx = ["stt", "trang", "tu_khoa_chinh", "tu_khoa_phu", "vi_tri", "hien_thi", "click", "ctr_pct", "ctr_muc_tieu_pct", "them_click_uoc_tinh",
              "so_ngay_du_lieu", "den_ngay", "tieu_de_cu", "tieu_de_moi", "nguoi_viet", "ghi_chu"]
    dx = ctx.thu / f"p3p-dx-{next(DEM_MUT)}.csv"
    with open(dx, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cot_dx)
        w.writeheader()
        for i in range(1, 9):
            w.writerow({"stt": i, "trang": f"https://vi-du.example/trang-{i}/", "tu_khoa_chinh": f"từ khoá số {i}", "tu_khoa_phu": "", "vi_tri": 5, "hien_thi": 500,
                        "click": 3, "ctr_pct": 0.6, "ctr_muc_tieu_pct": 2.5, "them_click_uoc_tinh": 9, "so_ngay_du_lieu": 90, "den_ngay": "2026-10-04",
                        "tieu_de_cu": f"Cũ {i}", "tieu_de_moi": f"Tiêu đề mới cho từ khoá số {i} đầy đủ", "nguoi_viet": "trợ lý AI", "ghi_chu": ""})
    bang = ctx.thu / f"p3p-td-{next(DEM_MUT)}.csv"
    env = moi_env(ctx)
    ps = [subprocess.Popen([sys.executable, str(ctx.sc / "tieu_de.py"), "bat-dau", str(bang), "--tu", str(dx), "--ngay-doi", "2026-10-11",
                            "--trang", f"https://vi-du.example/trang-{i}/", "--hom-nay", HOM],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd=str(ctx.thu)) for i in range(1, 9)]
    for p in ps:
        try:
            p.communicate(timeout=240)
        except subprocess.TimeoutExpired:
            p.kill()
            raise Hong("một tiến trình bat-dau chạy quá 240 giây (khoá bị kẹt?)")
    rc = [p.returncode for p in ps]
    can(all(x == 0 for x in rc), f"có tiến trình báo lỗi: {rc}")
    h = csv_so(bang)
    can(sorted(r["trang"] for r in h) == sorted(f"https://vi-du.example/trang-{i}/" for i in range(1, 9)),
        f"8 lệnh chạy cùng lúc, bảng chỉ có {len(h)} dòng: mất cập nhật")
    sot = [p.name for p in ctx.thu.iterdir() if p.name.startswith(bang.name) and p.name != bang.name and not p.name.endswith(".md")]
    can(not sot, f"còn tệp khoá hoặc tệp tạm: {sot}")
    return "8 lệnh bat-dau chạy cùng lúc vào một bảng: đủ 8 dòng, không mất cập nhật, không còn tệp khoá hay tệp tạm"



# ------------------------------------------------------------------ P1X, P1H, P1N: ctr, khoảng trống lần kéo, tiêu đề hai kỳ
def chia_ctr_100(goc):
    """Đổi cột ctr của mọi CSV dưới goc từ phần trăm (12,45) sang phân số (0,1245): kiểu dữ liệu người dùng tự xuất hay gặp."""
    dem = 0
    for p in Path(goc).rglob("*.csv"):
        hang = csv_so(p)
        if not hang or "ctr" not in hang[0]:
            continue
        cot = list(hang[0].keys())
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cot)
            w.writeheader()
            for r in hang:
                r["ctr"] = f"{float(r['ctr']) / 100:.6f}"
                w.writerow(r)
        dem += 1
    return dem


def khoi_dan(out):
    can("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===" in out and "=== HẾT KHỐI ===" in out, "thiếu khối DÁN: " + out[-200:])
    return out.split("=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===")[1].split("=== HẾT KHỐI ===")[0]


def dong_site(khoi, ten):
    return next((x for x in khoi.splitlines() if x.startswith(f"- {ten}:")), "")


def chon_so(dx):
    return [(slug_trang(r["trang"]), r["tu_khoa_chinh"], int(r["hien_thi"]), int(r["click"]), float(r["ctr_pct"]), float(r["ctr_muc_tieu_pct"])) for r in csv_so(dx)]


def t_p1x(ctx):
    ns = sao_ns(ctx, "p1x")
    # 1) dữ liệu đúng: không được có cảnh báo oan ở bất kỳ lệnh nào
    dx_ok, out = chon_la_xanh(ctx, ns, ctx.thu / f"p1x-ok-{next(DEM_MUT)}")
    can("CẢNH BÁO" not in out and "ctr lệch" not in out, "dữ liệu đúng mà chon vẫn cảnh báo ctr: " + out[:300])
    ref = chon_so(dx_ok)
    can(len(ref) >= 3, "dữ liệu đúng phải chọn được ít nhất 3 trang")
    rc, out_bc = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can(rc == 0 and "ctr lệch" not in out_bc and "CẢNH BÁO" not in out_bc, "dữ liệu đúng mà báo cáo tuần cảnh báo ctr: " + out_bc[-300:])
    ref_dong = dong_site(khoi_dan(out_bc), "Cửa hàng cây Lá Xanh")
    can(ref_dong != "", "không thấy dòng của site Lá Xanh trong khối DÁN")
    rc, out_so = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM, "--ra", ctx.thu / f"p1x-so-ok-{next(DEM_MUT)}")
    can(rc == 0 and "ctr lệch" not in out_so, "dữ liệu đúng mà so hai kỳ cảnh báo ctr: " + out_so[-300:])
    rc, out_l = chay(ctx, "phan_tich.py", "--thu-muc", VD / "du-lieu-mau", "--ra", ctx.thu / f"p1x-co-ban-ok-{next(DEM_MUT)}", "--top", "6")
    can(rc == 0 and "CẢNH BÁO" not in out_l, "dữ liệu mẫu đúng mà phan_tich.py cảnh báo ctr: " + out_l[-300:])
    # 2) mọi tệp ctr đổi sang phân số
    can(chia_ctr_100(ns / "la-xanh") >= 20 and chia_ctr_100(ns / "hat-nau") >= 20 and chia_ctr_100(ns / "goc-pho") >= 20, "không đổi được ctr sang phân số ở đủ tệp")
    dx_f, out = chon_la_xanh(ctx, ns, ctx.thu / f"p1x-f-{next(DEM_MUT)}")
    got = chon_so(dx_f)
    can([x[:4] for x in got] == [x[:4] for x in ref], f"ctr dạng phân số làm chon chọn sai trang: {[x[:2] for x in got]} thay vì {[x[:2] for x in ref]}")
    can(all(abs(a[4] - b[4]) <= 0.011 and abs(a[5] - b[5]) <= 0.011 for a, b in zip(got, ref)), f"ctr và mục tiêu sau khi tính lại khác bản đúng: {got[:2]} / {ref[:2]}")
    kd = khoi_dan(out)
    can("CẢNH BÁO DỮ LIỆU" in kd and "PHẦN TRĂM" in kd and "tính lại" in kd, "chon: khối DÁN phải có cảnh báo ctr lệch, nói ctr là phần trăm và máy đã tính lại")
    can("CTR 0,0" not in out.split("=== HẾT KHỐI ===")[0], "chon vẫn in CTR dạng phân số như phần trăm")
    rc, out_bc = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can(rc == 0, "báo cáo tuần lỗi với ctr phân số: " + out_bc[-300:])
    kd = khoi_dan(out_bc)
    can("cột ctr lệch" in kd and "PHẦN TRĂM" in kd, "báo cáo tuần: khối DÁN thiếu cảnh báo ctr lệch")
    can(dong_site(kd, "Cửa hàng cây Lá Xanh") == ref_dong, f"báo cáo tuần: số khác bản đúng khi ctr là phân số:\n{dong_site(kd, 'Cửa hàng cây Lá Xanh')}\n{ref_dong}")
    srv = MG.TelegramGia(BI_MAT_GIA)
    try:
        rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM, env=env_tg(ctx, srv))
        can(rc == 0 and len(srv.tin) == 1 and "ctr lệch" in srv.tin[0]["text"], "tin Telegram phải mang cảnh báo ctr lệch")
    finally:
        srv.dung()
    rc, out_so = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM, "--ra", ctx.thu / f"p1x-so-f-{next(DEM_MUT)}")
    can(rc == 0 and "cột ctr lệch" in out_so, "so hai kỳ: thiếu cảnh báo ctr lệch")
    # 3) phần cơ bản (một site)
    co_ban = ctx.thu / f"p1x-co-ban-{next(DEM_MUT)}"
    shutil.copytree(VD / "du-lieu-mau", co_ban)
    can(chia_ctr_100(co_ban) >= 3, "không đổi được ctr của dữ liệu mẫu")
    rc, out_l = chay(ctx, "phan_tich.py", "--thu-muc", co_ban, "--ra", ctx.thu / f"p1x-co-ban-ra-{next(DEM_MUT)}", "--top", "6")
    can(rc == 0 and "CẢNH BÁO" in out_l and "PHẦN TRĂM" in out_l, "phan_tich.py không cảnh báo ctr lệch: " + out_l[:300])
    return "ctr dạng phân số (0,1245): chon chọn đúng trang như dữ liệu đúng, báo cáo tuần và so hai kỳ ra cùng số, cả ba có cảnh báo (cả trong tin Telegram); dữ liệu đúng không bị cảnh báo oan"


def bo_lan_keo(ns, slug, *ngay):
    for n in ngay:
        for k in ("90-ngay", "7-ngay"):
            p = ns / slug / k / n
            if p.is_dir():
                shutil.rmtree(p)


def cau_thieu(ten, ngay_dmy):
    return f"THIẾU DỮ LIỆU: {ten} không có lần kéo tuần kết thúc {ngay_dmy}"


def t_p1h(ctx):
    ten = dict(SITES)
    # 1) không thiếu gì thì không được báo thiếu oan (cả hai lệnh, cả hai kiểu)
    ns0 = sao_ns(ctx, "p1h0")
    rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns0 / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can(rc == 0 and "không có lần kéo" not in o, "đủ lần kéo mà báo cáo tuần báo thiếu: " + o[-300:])
    for kieu in ("28-ngay", "thang"):
        rc, o = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns0 / "cau-hinh.json", "--kieu", kieu, "--hom-nay", HOM, "--ra", ctx.thu / f"p1h0-{kieu}-{next(DEM_MUT)}")
        can("không có lần kéo" not in o, f"đủ lần kéo mà so hai kỳ ({kieu}) báo thiếu: " + o[-300:])
    # 2) ba kiểu mất: giữa chuỗi; mới nhất; hai tuần liền
    ns = sao_ns(ctx, "p1h")
    bo_lan_keo(ns, "la-xanh", "2026-10-25")
    bo_lan_keo(ns, "hat-nau", "2026-11-08")
    bo_lan_keo(ns, "goc-pho", "2026-10-18", "2026-10-25")
    mong = [cau_thieu(ten["la-xanh"], "25/10/2026"), cau_thieu(ten["hat-nau"], "08/11/2026"),
            cau_thieu(ten["goc-pho"], "18/10/2026"), cau_thieu(ten["goc-pho"], "25/10/2026")]
    rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can(rc == 0, "báo cáo tuần lỗi khi thiếu lần kéo: " + o[-300:])
    kd = khoi_dan(o)
    for m in mong:
        can(kd.count(m) == 1, f"khối DÁN thiếu hoặc lặp dòng: {m}")
    can(kd.count("không có lần kéo") == 4, "khối DÁN có dòng thiếu lần kéo ngoài ý muốn: " + kd)
    md = (ns / "ket-qua" / f"bao-cao-tuan-{HOM}.md").read_text(encoding="utf-8")
    for m in mong:
        can(m.replace("THIẾU DỮ LIỆU:", "**THIẾU DỮ LIỆU:**") in md, f"md thiếu: {m}")
    cs = {r["site"]: r for r in csv_so(ns / "ket-qua" / f"bao-cao-tuan-{HOM}.csv")}
    can(all(r["trang_thai"] == "THIẾU DỮ LIỆU" for r in cs.values()), "CSV phải đánh dấu THIẾU DỮ LIỆU cho cả ba site")
    can("không có lần kéo tuần kết thúc 25/10/2026" in cs[ten["la-xanh"]]["ghi_chu"], "CSV thiếu ghi chú lần kéo")
    can("hỏi người dùng" in o.split("=== HẾT KHỐI ===")[1], "Bước tiếp phải bảo hỏi người dùng về dữ liệu thiếu")
    # 3) so hai kỳ: cả hai kiểu
    for kieu in ("28-ngay", "thang"):
        ra = ctx.thu / f"p1h-so-{kieu}-{next(DEM_MUT)}"
        rc, o = chay(ctx, "so_hai_ky_nhieu_site.py", "chay", ns / "cau-hinh.json", "--kieu", kieu, "--hom-nay", HOM, "--ra", ra)
        kd = khoi_dan(o)
        for m in mong:
            can(kd.count(m) == 1, f"so hai kỳ ({kieu}): khối DÁN thiếu dòng: {m}")
        md = next(ra.glob("so-hai-ky-*.md")).read_text(encoding="utf-8")
        can(all(m.replace("THIẾU DỮ LIỆU:", "**THIẾU DỮ LIỆU:**") in md for m in mong), f"so hai kỳ ({kieu}): md thiếu dòng lần kéo")
        c = {r["site"]: r for r in csv_so(next(ra.glob("so-hai-ky-*.csv")))}
        can("không có lần kéo tuần kết thúc 25/10/2026" in c[ten["la-xanh"]]["ghi_chu"], f"so hai kỳ ({kieu}): CSV thiếu ghi chú")
    # 4) tin Telegram rút gọn vẫn giữ dòng thiếu: chỉ site hat-nau mất tuần 25/10, giới hạn 600 ký tự
    ns2 = sao_ns(ctx, "p1h2")
    bo_lan_keo(ns2, "hat-nau", "2026-10-25")
    srv = MG.TelegramGia(BI_MAT_GIA)
    try:
        rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns2 / "cau-hinh.json", "--hom-nay", HOM, "--gioi-han-tin", "600", env=env_tg(ctx, srv))
        can(rc == 0 and len(srv.tin) == 1, "gửi tin rút gọn lỗi: " + o[-300:])
        t = srv.tin[0]["text"]
        can(len(t) <= 600 and "chưa hiện" in t, f"tin phải rút gọn trong 600 ký tự và ghi đã bỏ site ({len(t)})")
        can(cau_thieu(ten["hat-nau"], "25/10/2026") in t, "tin Telegram rút gọn làm mất dòng THIẾU DỮ LIỆU về lần kéo:\n" + t)
    finally:
        srv.dung()
    # 5) một site duy nhất vẫn bắt được; site mới thêm (chỉ có hai lần kéo cuối) không bị đòi dữ liệu cũ
    ns3 = sao_ns(ctx, "p1h3")
    shutil.copytree(ns3 / "goc-pho", ns3 / "moi")
    bo_lan_keo(ns3, "moi", "2026-10-04", "2026-10-11", "2026-10-18", "2026-10-25")
    cfg = json.loads((ns3 / "cau-hinh.json").read_text(encoding="utf-8"))
    cfg["cac_site"].append({"ten": "Site mới thêm", "du_lieu": "moi"})
    (ns3 / "cau-hinh.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns3 / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can("không có lần kéo" not in o, "site mới thêm bị đòi dữ liệu cũ, hoặc site khác bị báo oan: " + khoi_dan(o))
    bo_lan_keo(ns3, "la-xanh", "2026-10-25")
    cfg["cac_site"] = [cfg["cac_site"][0]]
    (ns3 / "cau-hinh.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns3 / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can(cau_thieu(ten["la-xanh"], "25/10/2026") in khoi_dan(o), "một site duy nhất mất một tuần mà không báo: " + khoi_dan(o))
    return "tuần mất giữa chuỗi, tuần mới nhất mất, hai tuần liền mất: báo đúng ngày ở khối DÁN, md, CSV của cả báo cáo tuần và so hai kỳ (28 ngày và tháng); tin Telegram rút gọn vẫn giữ dòng; đủ dữ liệu và site mới không bị báo oan"


def t_p1n(ctx):
    ns = sao_ns(ctx, "p1n")
    rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    can(rc == 0, "chay lỗi: " + o[-300:])
    kd = khoi_dan(o)
    can("So sánh 28 ngày tới 08/11/2026 so với 28 ngày trước đó" in kd and "không phải tuần với tuần" in kd, "khối DÁN thiếu dòng nói rõ so sánh 28 ngày")
    can("kỳ này 12/10/2026 đến 08/11/2026" in kd and "kỳ trước 14/09/2026 đến 11/10/2026" in kd, "khối DÁN thiếu khoảng ngày của hai kỳ (28 ngày đến 08/11: 12/10 đến 08/11, trước đó 14/09 đến 11/10)")

    def pc(a, b):
        v = 100.0 * (a - b) / b
        return ("+" if v > 0 else "") + vn(v, 1) + "%"
    for slug, t in SITES:
        d = ns / slug / "90-ngay" / "2026-11-08"
        cn, hn = tong_tep(d / "trang-ky-nay.csv")
        ct, ht = tong_tep(d / "trang-ky-truoc.csv")
        dong = dong_site(kd, t)
        can(f"hiển thị {vn(hn)} ({pc(hn, ht)})" in dong, f"{t}: dòng thiếu hiển thị 28 ngày đúng ({vn(hn)} {pc(hn, ht)}): {dong}")
        can(f"click {vn(cn)} ({pc(cn, ct)} so với 28 ngày trước)" in dong, f"{t}: click/% sai: {dong}")
        # 7 ngày: hai lần kéo 7 ngày cách đúng 7 ngày, tính độc lập
        c1, h1 = tong_tep(ns / slug / "7-ngay" / "2026-11-08" / "truy-van-trang-90.csv")
        c0, h0 = tong_tep(ns / slug / "7-ngay" / "2026-11-01" / "truy-van-trang-90.csv")
        can(f"7 ngày đến 08/11/2026 so với 7 ngày đến 01/11/2026: click {vn(c1)} ({pc(c1, c0)}), hiển thị {vn(h1)} ({pc(h1, h0)})" in kd, f"{t}: dòng so 7 ngày sai hoặc thiếu")
    md = (ns / "ket-qua" / f"bao-cao-tuan-{HOM}.md").read_text(encoding="utf-8")
    can("So sánh 28 ngày tới 08/11/2026" in md and md.count("7 ngày đến 08/11/2026 so với 7 ngày đến 01/11/2026") == 3, "md thiếu dòng hai kỳ hoặc dòng 7 ngày")
    srv = MG.TelegramGia(BI_MAT_GIA)
    try:
        rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM, env=env_tg(ctx, srv))
        t = srv.tin[0]["text"]
        can("So sánh 28 ngày tới 08/11/2026 với 28 ngày trước đó (không phải tuần với tuần)" in t and t.count("7 ngày đến 08/11/2026 so với 7 ngày đến 01/11/2026") == 3,
            "tin Telegram thiếu dòng hai kỳ hoặc dòng 7 ngày:\n" + t[:500])
        srv.tin.clear()
        rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM, "--gui-lai", "--gioi-han-tin", "600", env=env_tg(ctx, srv))
        can("So sánh 28 ngày tới 08/11/2026" in srv.tin[0]["text"], "tin rút gọn mất dòng nói rõ so sánh 28 ngày")
    finally:
        srv.dung()
    # thiếu một trong hai tuần 7 ngày thì KHÔNG in dòng 7 ngày (không đoán)
    bo_lan_keo(ns, "la-xanh", "2026-11-01")
    rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--khong-gui", "--hom-nay", HOM)
    kd = khoi_dan(o)
    can(kd.count("7 ngày đến 08/11/2026 so với 7 ngày đến 01/11/2026") == 2, "site thiếu tuần 7 ngày liền trước mà vẫn in dòng so 7 ngày")
    return "khối DÁN, md và tin Telegram nói rõ so 28 ngày với 28 ngày trước kèm khoảng ngày; có hiển thị từng site; dòng 7 ngày với 7 ngày trước khớp tính độc lập và biến mất khi thiếu một tuần"



# ------------------------------------------------------------------ P3V, P3H, P1Q: mốc CTR theo vị trí, lời hứa trong tiêu đề, tạo cấu hình từ thư mục
def ghi_tvt(thu_muc, hang):
    """Ghi truy-van-trang-90.csv giả. hang: (từ khoá, trang, click, hiển thị, vị trí)."""
    thu_muc.mkdir(parents=True, exist_ok=True)
    with open(thu_muc / "truy-van-trang-90.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["query", "page", "clicks", "impressions", "ctr", "position"])
        for q, p, c, h, v in hang:
            w.writerow([q, p, c, h, f"{100.0 * c / h:.2f}", v])


def t_p3v(ctx):
    goc = "https://thu.example/"
    a = ("bánh kem bắp", goc + "banh-kem-bap/", 501, 5000, 3.1)       # vị trí 3, CTR 10,02%: bình thường, KHÔNG chọn
    b = ("thay nhớt xe máy", goc + "thay-nhot/", 358, 4000, 3.4)      # vị trí 3,4, CTR 8,95%: bình thường, KHÔNG chọn
    c = ("trang tốt nhất", goc + "vi-tri-1-5/", 240, 4000, 1.5)       # vị trí 1,5, CTR 6%: thấp so với 21,5%, PHẢI chọn
    d = ("đầu bảng", goc + "dau-bang/", 1200, 4000, 1.0)              # vị trí 1, CTR 30%: tốt, KHÔNG chọn
    e = ("hạng năm tốt", goc + "hang-nam-tot/", 250, 5000, 5.0)       # vị trí 5, CTR 5%: bình thường, KHÔNG chọn
    f = ("hạng năm kém", goc + "hang-nam-kem/", 30, 3000, 5.0)        # vị trí 5, CTR 1%: PHẢI chọn
    g = ("vị trí ba thấp", goc + "vi-tri-3-thap/", 30, 1000, 3.0)      # vị trí 3, CTR 3%: chọn khi mốc là 10% (mặc định), KHÔNG chọn khi site đo được mốc khoảng 4%

    def chon(ten, hang, *them):
        d0 = ctx.thu / f"p3v-{ten}-{next(DEM_MUT)}"
        ghi_tvt(d0 / "2026-10-04", hang)
        rc, out = chay(ctx, "tieu_de.py", "chon", d0 / "2026-10-04", "--ra", d0 / "ra", *them)
        return rc, out, d0 / "ra" / "de-xuat-tieu-de.csv"

    def trang(dx):
        return {r["trang"].split("/")[-2] for r in csv_so(dx)} if dx.is_file() else set()
    # 1) mốc ước lệ từng vị trí (site chưa đủ dòng để đo)
    rc, out, dx = chon("mac-dinh", [a, b, c, d, e, f, g])
    can(rc == 0, "chon lỗi: " + out[-300:])
    can(trang(dx) == {"vi-tri-1-5", "hang-nam-kem", "vi-tri-3-thap"},
        f"mốc theo từng vị trí: phải chọn đúng vị trí 1,5 CTR 6%, vị trí 5 CTR 1%, vị trí 3 CTR 3% và KHÔNG chọn vị trí 3 CTR 10%/8,95%: {sorted(trang(dx))}")
    hang = {r["trang"].split("/")[-2]: r for r in csv_so(dx)}
    can(abs(float(hang["vi-tri-1-5"]["ctr_muc_tieu_pct"]) - 21.5) < 0.011, f"vị trí 1,5 phải so với 21,5% (nội suy 28 và 15): {hang['vi-tri-1-5']['ctr_muc_tieu_pct']}")
    can(abs(float(hang["vi-tri-3-thap"]["ctr_muc_tieu_pct"]) - 10.0) < 0.011, "vị trí 3,0 phải so với 10%")
    can("vị trí 1,5" in khoi_dan(out) and "21,50%" in khoi_dan(out), "khối DÁN không ghi mốc kỳ vọng ở đúng vị trí")
    can("ước lệ" in out and "KHÔNG phải số của Google" in out and "ctr-ky-vong.json" in out, "thiếu câu nói rõ mốc là ước lệ, không phải số của Google")
    can("cần từ 20 dòng" in out and "hiện có" in out and "3 (" in out, "thiếu câu nói rõ cần bao nhiêu dòng/hiển thị và hiện có bao nhiêu")
    can("banh-kem-bap" in hang["vi-tri-1-5"]["cac_truy_van"] or "trang tốt nhất" in hang["vi-tri-1-5"]["cac_truy_van"], "thiếu cột cac_truy_van")
    # 2) site có đủ dòng ở vị trí 3 thì dùng số đo của chính nó (4%): trang vị trí 3 CTR 3% hết bị chọn
    loc = [(f"từ khoá lọc {i}", goc + f"loc-{i}/", 60, 2000, 3.0) for i in range(25)]      # cùng ba trang a, b, g: tổng đo được khoảng 3,98%
    rc, out, dx = chon("do", [a, b, c, d, e, f, g] + loc)
    can(rc == 0 and "3: 3,9" in out and "(đo)" in out, "vị trí 3 đủ dòng phải dùng số đo của site (khoảng 3,98%): " + out[:700])
    can("vi-tri-3-thap" not in trang(dx) and "vi-tri-1-5" in trang(dx) and "banh-kem-bap" not in trang(dx), f"dùng số đo vị trí 3 (khoảng 4%) sai trang: {sorted(trang(dx))}")
    # 3) tệp mốc do người dùng sửa
    tep = ctx.thu / f"muc-{next(DEM_MUT)}.json"
    muc = json.loads((GOC / "ctr-ky-vong.json").read_text(encoding="utf-8"))
    muc["ctr_pct"]["3"] = 30.0
    tep.write_text(json.dumps(muc), encoding="utf-8")
    rc, out, dx = chon("tuy-chinh", [a, b, c, d, e, f, g], "--muc-ctr", tep)
    can(rc == 0 and "banh-kem-bap" in trang(dx), f"sửa mốc vị trí 3 thành 30% thì trang vị trí 3 CTR 10% phải được chọn: {sorted(trang(dx))}")
    muc["ctr_pct"].pop("3")
    tep.write_text(json.dumps(muc), encoding="utf-8")
    rc, out, dx = chon("hong", [a], "--muc-ctr", tep)
    can(rc == 2 and "khoá \"3\"" in out, "tệp mốc thiếu vị trí phải dừng và nói rõ: " + out[-200:])
    return "mốc CTR theo từng vị trí (nội suy 1,5 thành 21,5%): chọn vị trí 1,5 CTR 6% và không chọn vị trí 3 CTR 10%; dùng số đo của site khi đủ 20 dòng và 2.000 hiển thị; tệp mốc sửa được; nói rõ cần gì thì đủ"


def ghi_dx_kiem(ctx, ten, ds, *them):
    f = ctx.thu / f"{ten}-{next(DEM_MUT)}.csv"
    cot = ["stt", "trang", "tu_khoa_chinh", "tu_khoa_phu", "cac_truy_van", "tieu_de_cu", "tieu_de_moi", "nguoi_viet"]
    with open(f, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cot)
        w.writeheader()
        for i, (kw, tv, cu, moi) in enumerate(ds, 1):
            w.writerow({"stt": i, "trang": f"https://thu.example/{i}/", "tu_khoa_chinh": kw, "tu_khoa_phu": "", "cac_truy_van": tv, "tieu_de_cu": cu, "tieu_de_moi": moi,
                        "nguoi_viet": "trợ lý AI"})
    return f


def t_p3h(ctx):
    ds = [("bánh kem bắp", "", "Bánh kem bắp Sài Gòn", "Bánh kem bắp giao tận nơi trong ngày"),                          # 1: hứa 'giao tận nơi', 'trong ngày'
          ("bánh kem sữa", "", "Bánh kem sữa giao tận nơi trong ngày hôm nay", "Bánh kem sữa giao tận nơi trong ngày ngon"),  # 2: có sẵn ở tiêu đề cũ: không báo
          ("bánh kem dâu", "bánh kem giá rẻ ; bánh kem dâu", "Bánh kem dâu Hà Nội", "Bánh kem dâu giá rẻ cho mọi nhà"),    # 3: có sẵn trong truy vấn: không báo
          ("thay nhớt xe máy", "", "Thay nhớt xe máy tại tiệm", "Thay nhớt xe máy chính hãng bảo hành 12 tháng"),        # 4: chính hãng, bảo hành, 12
          ("bánh kem hộp", "", "Bánh kem hộp Hà Nội", "Đặc sản bánh kem hộp tại Đà Lạt"),                                  # 5: đặc sản, tại Đà Lạt
          ("bánh kem mứt", "", "Bánh kem mứt ngọt", "Bánh kem mứt thơm ngon cho bữa sáng 2026"),                         # 6: sạch (năm 2026 không tính)
          ("bánh kem trà", "", "", "Bánh kem trà xanh miễn phí nhận hàng"),                                                  # 7: chưa có tiêu đề cũ, hứa miễn phí
          ("cách làm bánh flan", "", "Cách làm bánh flan | Ngọt Ngào", "Cách làm bánh flan tại nhà mềm mịn, không bị rỗ"),    # 8: 'tại nhà' viết thường: KHÔNG báo
          ("thay lốp xe máy", "", "Thay lốp xe máy", "Thay lốp xe máy tại 12 Lê Lợi, tại sao nên thay sớm"),                  # 9: 'tại 12 Lê Lợi' báo, 'tại sao' không
          ("cách làm bánh bông lan", "", "Cách làm bánh bông lan | Ngọt Ngào", "Cách Làm Bánh Bông Lan Tại Nhà Mềm Xốp"),     # 10: viết hoa từng chữ, 'Tại Nhà' KHÔNG báo
          ("vá lốp xe máy", "", "Vá lốp xe máy", "Vá lốp xe máy tại tiệm, làm trong lúc bạn chờ")]                         # 11: 'tại tiệm' viết thường, không phải tên riêng: KHÔNG báo
    f = ghi_dx_kiem(ctx, "p3h", ds)
    rc, out = chay(ctx, "tieu_de.py", "kiem", f)
    can(rc == 0, f"kiem lỗi (mã {rc}): " + out[-400:])

    def dong(n):
        m = re.search(rf"^{n}\) .*?\n(?:.*\n){{2}}   kết quả: (.*)$", out, re.M)
        return m.group(1) if m else ""
    can("CẦN NGƯỜI DÙNG XÁC NHẬN: tiêu đề hứa 'giao tận nơi', 'trong ngày'" in dong(1) and "máy không thấy trong tiêu đề cũ hay truy vấn" in dong(1) and "chỉ dùng nếu trang thật có điều này" in dong(1),
        f"dòng 1 phải báo lời hứa giao tận nơi, trong ngày: {dong(1)}")
    can("XÁC NHẬN" not in dong(2), f"dòng 2: lời hứa đã có ở tiêu đề cũ thì không báo: {dong(2)}")
    can("XÁC NHẬN" not in dong(3), f"dòng 3: lời hứa đã có trong truy vấn thì không báo: {dong(3)}")
    khoi3 = out.split("\n3) ")[1].split("\n4) ")[0]
    can("lời hứa lấy theo truy vấn: 'giá rẻ'" in khoi3 and "tiêu đề cũ không có" in khoi3 and "máy không biết trang có đáp ứng không" in khoi3,
        f"dòng 3: lời hứa có trong truy vấn nhưng tiêu đề cũ không có phải in dòng 'lời hứa lấy theo truy vấn': {khoi3[-300:]}")
    khoi2 = out.split("\n2) ")[1].split("\n3) ")[0]
    can("lời hứa lấy theo truy vấn" not in khoi2, f"dòng 2: lời hứa đã có ở tiêu đề cũ thì không in dòng theo truy vấn: {khoi2[-200:]}")
    can("1 tiêu đề có lời hứa lấy theo truy vấn" in out and "chuyển NGUYÊN các dòng này" in out.split("=== HẾT KHỐI ===")[1], "TỔNG và Chú ý phải nêu tiêu đề có lời hứa lấy theo truy vấn")
    can(all(x in dong(4) for x in ("'chính hãng'", "'bảo hành'", "'12 tháng'")), f"dòng 4: chính hãng, bảo hành, số 12: {dong(4)}")
    can("'Đặc sản'" in dong(5) and "'tại Đà Lạt'" in dong(5), f"dòng 5: đặc sản, địa điểm: {dong(5)}")
    can("XÁC NHẬN" not in dong(6) and dong(6).startswith("ĐẠT"), f"dòng 6 sạch (năm 2026 không bị coi là con số hứa): {dong(6)}")
    can("'miễn phí'" in dong(7) and "chưa kiểm khác tiêu đề cũ" in dong(7), f"dòng 7: miễn phí, chưa có tiêu đề cũ: {dong(7)}")
    can("XÁC NHẬN" not in dong(8), f"dòng 8: 'tại nhà' viết thường trong tiêu đề hướng dẫn không được báo là lời hứa: {dong(8)}")
    can("'tại 12 Lê Lợi'" in dong(9) and "tại sao" not in dong(9).split("XÁC NHẬN")[-1], f"dòng 9: 'tại 12 Lê Lợi' phải báo, 'tại sao' không: {dong(9)}")
    can("XÁC NHẬN" not in dong(10) and "lời hứa lấy theo truy vấn" not in out.split("\n10) ")[1].split("TỔNG")[0],
        f"dòng 10: 'Tại Nhà' trong tiêu đề viết hoa từng chữ không được báo là nơi chốn: {dong(10)}")
    can("XÁC NHẬN" not in dong(11), f"dòng 11: 'tại tiệm' viết thường không phải tên riêng, không được báo: {dong(11)}")
    can(re.search(r"TỔNG: 11 đạt, 0 cần sửa, 0 chưa có tiêu đề mới; 1 trang chưa kiểm được 'khác tiêu đề cũ' vì chưa có tiêu đề cũ; 5 tiêu đề CẦN NGƯỜI DÙNG XÁC NHẬN lời hứa; 1 tiêu đề có lời hứa lấy theo truy vấn", out),
        "dòng TỔNG phải đếm 5 tiêu đề cần xác nhận: " + [x for x in out.splitlines() if x.startswith("TỔNG")][0])
    can("cụm mới (không có trong tiêu đề cũ và truy vấn của trang)" in out and "dò theo danh sách cụm" in out and "không phải hiểu nội dung trang" in out,
        "thiếu dòng cụm mới hoặc câu nói rõ chỉ dò theo danh sách")
    can("Chuyển NGUYÊN danh sách" in out.split("=== HẾT KHỐI ===")[1], "Bước tiếp phải bảo chuyển nguyên danh sách cho người dùng")
    # danh sách do người dùng sửa
    tep = ctx.thu / f"loi-hua-{next(DEM_MUT)}.json"
    tep.write_text(json.dumps({"cum": ["thơm ngon"], "so_cu_the": False, "dia_diem": False}, ensure_ascii=False), encoding="utf-8")
    rc, out = chay(ctx, "tieu_de.py", "kiem", f, "--loi-hua", tep)
    can("'thơm ngon'" in out and "'giao tận nơi'" not in out and "'miễn phí'" not in out, "danh sách do người dùng sửa phải thay danh sách mặc định: " + out[:300])
    tep.write_text("{không phải json", encoding="utf-8")
    rc, out = chay(ctx, "tieu_de.py", "kiem", f, "--loi-hua", tep)
    can(rc == 2 and "không phải JSON" in out, "tệp danh sách hỏng phải dừng và nói rõ: " + out[-200:])
    return "tiêu đề hứa giao hàng, trong ngày, chính hãng, bảo hành, con số, đặc sản, tại <nơi>... được liệt kê để người dùng xác nhận khi tiêu đề cũ và truy vấn không có; có sẵn thì không báo; TỔNG đếm; danh sách sửa được; nói rõ chỉ dò theo danh sách"


def t_p1q(ctx):
    ns = sao_ns(ctx, "p1q")
    (ns / "cau-hinh.json").unlink()
    rc, out = chay(ctx, "bao_cao_tuan.py", "tao-cau-hinh", ns, "--khong-telegram")
    can(rc == 0, "tao-cau-hinh lỗi: " + out[-300:])
    cfg = json.loads((ns / "cau-hinh.json").read_text(encoding="utf-8"))
    can([s["ten"] for s in cfg["cac_site"]] == ["goc-pho", "hat-nau", "la-xanh"], f"phải dò đúng 3 thư mục site: {[s['ten'] for s in cfg['cac_site']]}")
    can(all(s["site"] == "" and s["du_lieu"] == s["ten"] for s in cfg["cac_site"]) and cfg["telegram"]["gui"] is False and cfg["keo_truoc"] is False,
        f"cấu hình sai: {cfg}")
    can("3 site" in out and "6 lần kéo" in out and "Bước tiếp:" in out and "--khong-gui" in out, "bản in thiếu số site, số lần kéo hoặc Bước tiếp: " + out[:400])
    rc, o = chay(ctx, "bao_cao_tuan.py", "chay", ns / "cau-hinh.json", "--hom-nay", HOM)
    can(rc == 0, "chạy cấu hình vừa tạo lỗi: " + o[-300:])
    hang = {r["site"]: r for r in csv_so(ns / "ket-qua" / f"bao-cao-tuan-{HOM}.csv")}
    cn, hn = tong_tep(ns / "la-xanh" / "90-ngay" / "2026-11-08" / "trang-ky-nay.csv")
    can(int(hang["la-xanh"]["click_nay"]) == cn and int(hang["la-xanh"]["hien_thi_nay"]) == hn, "số trong báo cáo khác tính độc lập")
    # không ghi đè
    rc, out = chay(ctx, "bao_cao_tuan.py", "tao-cau-hinh", ns, "--khong-telegram")
    can(rc == 2 and "không ghi đè" in out, "đã có cấu hình thì không được ghi đè: " + out[-200:])
    rc, out = chay(ctx, "bao_cao_tuan.py", "tao-cau-hinh", ns, "--khong-telegram", "--ghi-de")
    can(rc == 0, "--ghi-de phải tạo lại: " + out[-200:])
    # một thư mục site đơn lẻ
    rc, out = chay(ctx, "bao_cao_tuan.py", "tao-cau-hinh", ns / "la-xanh", "--cau-hinh", ctx.thu / f"mot-site-{next(DEM_MUT)}" / "cau-hinh.json")
    can(rc == 0 and "1 site" in out, "thư mục một site phải tạo được cấu hình một site: " + out[-300:])
    # thư mục không có site nào
    rong = ctx.thu / f"rong-{next(DEM_MUT)}"
    rong.mkdir()
    (rong / "ghi-chu.txt").write_text("không phải số liệu", encoding="utf-8")
    rc, out = chay(ctx, "bao_cao_tuan.py", "tao-cau-hinh", rong)
    can(rc == 2 and "Không thấy thư mục site nào" in out and not (rong / "cau-hinh.json").exists(), "thư mục không có site phải dừng, nói cách bố trí và không tạo cấu hình: " + out[-300:])
    # cột lạ trong một site
    shutil.copytree(ns / "la-xanh", ns / "la")
    p = ns / "la" / "90-ngay" / "2026-11-08" / "trang-ky-nay.csv"
    p.write_text(p.read_text(encoding="utf-8-sig").replace("page,", "page,Quốc gia,", 1).replace("\n", ",VN\n"), encoding="utf-8-sig")
    rc, out = chay(ctx, "bao_cao_tuan.py", "tao-cau-hinh", ns, "--ghi-de")
    can(rc == 1 and "CỘT LẠ" in out and "Quốc gia" in out and "Bước tiếp: hỏi người dùng" in out, "cột lạ phải được nêu ngay lúc tạo cấu hình: " + out[-400:])
    # --thu: giá trị hợp lệ
    cfg = ns / "cau-hinh.json"
    rc, out = chay(ctx, "bao_cao_tuan.py", "dat-lich", cfg, "--thu", "thu2")
    can(rc == 2 and all(x in out for x in ("t2 (Thứ Hai)", "t7 (Thứ Bảy)", "cn (Chủ Nhật)")), "--thu sai phải in đủ giá trị hợp lệ: " + out[-300:])
    rc, out = chay(ctx, "bao_cao_tuan.py", "dat-lich", cfg, "--thu", "CN")
    can("không hợp lệ" not in out, "--thu CN (viết hoa) phải được nhận: " + out[-200:])
    return "tao-cau-hinh dò 3 thư mục site, ghi site để trống, chạy được ngay và ra đúng số; không ghi đè; nêu cột lạ; thư mục không có site thì dừng và chỉ cách bố trí; --thu sai in đủ t2..t7, cn"


# ------------------------------------------------------------------ E: bắt được bản lỗi
def t_e1(ctx):
    return bat_loi(ctx, t_p1t, [("mo_rong_chung.py", None, "def che_bi_mat(s, bi_mat=()):\n    return str(s)")], "bản không che token")


def t_e2(ctx):
    return bat_loi(ctx, t_p1g, [("bao_cao_tuan.py", "        if len(txt) <= gioi_han:\n            return txt, muc, 0", "        if True:\n            return txt, muc, 0")], "bản không giữ giới hạn độ dài tin")


def t_e3(ctx):
    return bat_loi(ctx, t_p3k, [("tieu_de.py", '        if c == "thieu":', "        if False:")], "bản không kiểm từ khoá")


def t_e4(ctx):
    mut = ("import contextlib as _c, time as _t\n"
           "@_c.contextmanager\n"
           "def khoa_tep(duong, han=90, tuoi_het=180):\n    yield\n"
           "_ghi_cu = ghi_nguyen_tu\n"
           "def ghi_nguyen_tu(duong, noi_dung, ma_hoa='utf-8'):\n    _t.sleep(0.4)\n    return _ghi_cu(duong, noi_dung, ma_hoa)")
    return bat_loi(ctx, t_p3p, [("mo_rong_chung.py", None, mut)], "bản không khoá tệp")


def t_e5(ctx):
    return bat_loi(ctx, t_p2e, [("so_hai_ky_nhieu_site.py", '        kq.append((s["ten"], k))', '        if k["trang_thai"] != "ĐỦ":\n            continue\n        kq.append((s["ten"], k))')],
                   "bản bỏ lặng lẽ site thiếu dữ liệu")


def t_e6(ctx):
    return bat_loi(ctx, t_p3n, [("tieu_de.py", "    if n < SO_TUAN:\n        return \"chua_du\"", "    if False:\n        return \"chua_du\"")], "bản kết luận khi chưa đủ 4 tuần")


def t_e7(ctx):
    a = bat_loi(ctx, t_p1x, [("mo_rong_chung.py", "        canh_bao.extend(doi_chieu_ctr(hang, p.name))", "        pass")], "bản không đối chiếu ctr")
    b = bat_loi(ctx, t_p1x, [("mo_rong_chung.py", "        r[\"ctr\"] = dung", "        pass")], "bản chỉ cảnh báo mà vẫn dùng ctr sai")
    return a + " | " + b


def t_e8(ctx):
    a = bat_loi(ctx, t_p1h, [("gsc_so.py", "    ngay_keo = sorted(ngay_keo or [])\n    if not ngay_keo:\n        return []", "    return []")], "bản không phát hiện lần kéo mất")
    b = bat_loi(ctx, t_p1h, [("bao_cao_tuan.py", "    for t in info[\"thieu\"]:\n        L.append(", "    for t in (info[\"thieu\"] if muc else []):\n        L.append(")], "bản làm mất dòng THIẾU khỏi tin Telegram gọn")
    return a + " | " + b


def t_e9(ctx):
    return bat_loi(ctx, t_p3k, [("tieu_de.py", "    return bool((r.get(\"tieu_de_moi\") or \"\").strip()) and not (r.get(\"tieu_de_cu\") or \"\").strip()", "    return False")],
                   "bản nói ĐẠT mà không nhắc chưa kiểm tiêu đề cũ")


def t_e10(ctx):
    return bat_loi(ctx, t_p1n, [("bao_cao_tuan.py", "    if not b:\n        return None\n    n, t = b[\"nay\"]", "    return None\n    n, t = b[\"nay\"]")], "bản không in dòng so 7 ngày")


def t_e11(ctx):
    return bat_loi(ctx, t_p3v, [("tieu_de.py", "        muc_tieu = M.muc_tieu(r[\"position\"], muc)", "        muc_tieu = 18.0 if r[\"position\"] < 4 else M.muc_tieu(r[\"position\"], muc)")],
                   "bản gộp mốc vị trí 1 đến 3 thành 18%")


def t_e12(ctx):
    a = bat_loi(ctx, t_p3h, [("loi_hua.py", "    for _, _, nhan in giu:", "    for _, _, nhan in []:")], "bản không báo lời hứa")
    b = bat_loi(ctx, t_p3h, [("loi_hua.py", "(m[j][0][:1].isupper() or m[j][0][:1].isdigit())", "True")], "bản coi mọi chữ sau 'tại' là nơi chốn (báo oan 'tại nhà')")
    b += "; " + bat_loi(ctx, t_p3h, [("loi_hua.py", "and tn[i + 1] not in KHONG_PHAI_NOI:", ":")], "bản báo oan 'Tại Nhà' khi tiêu đề viết hoa từng chữ")
    c = bat_loi(ctx, t_p3h, [("loi_hua.py", "theo_truy_van = [x for x in _hua(m, tn, n_cu, ds)", "theo_truy_van = [x for x in []")], "bản không nêu lời hứa lấy theo truy vấn")
    return a + "; " + b + "; " + c


def t_e13(ctx):
    return bat_loi(ctx, t_p1q, [("bao_cao_tuan.py", "    return d.is_dir() and (", "    return False and (")], "bản không dò được thư mục site")


def t_h1(ctx):
    rac = [str(p) for p in GOC.rglob("__pycache__")] + [str(p) for p in GOC.rglob("*.pyc")] + [str(p) for p in GOC.rglob("*.khoa")] + [str(p) for p in GOC.rglob("*.tam*")]
    can(not rac, "còn rác trong thư mục skill: " + ", ".join(rac[:3]))
    return "sau mọi phép trên (chạy KHÔNG kèm -B) không có __pycache__, tệp khoá hay tệp tạm trong thư mục skill"


CAC = [("L1", "Phần một site: phân tích dữ liệu mẫu ra đúng báo cáo mẫu", t_l1, False),
       ("L2", "Phần một site: kéo dữ liệu (đối tượng giả, không gọi Google) phân trang, ghi 6 tệp, gộp tháng", t_l2, False),
       ("L3", "Dữ liệu mẫu: hai trình sinh dữ liệu chạy được, dữ liệu nhiều site sinh lại đúng từng byte", t_l3, False),
       ("P1", "Báo cáo tuần nhiều site: tổng, so kỳ, trang tụt/tăng, cơ hội, xu hướng khớp tính độc lập", t_p1, False),
       ("P1C", "Báo cáo tuần: tên cột tiếng Anh/Việt, ánh xạ cột, cột lạ dừng và nêu rõ, site khác vẫn chạy", t_p1c, False),
       ("P1T", "Gửi Telegram (máy chủ giả): nội dung tin đúng, trong giới hạn, token không lọt ra", t_p1t, False),
       ("P1R", "Gửi Telegram: thử lại khi lỗi tạm, không gửi trùng, gửi sau khi lỗi, báo rõ mất kết nối và thiếu token", t_p1r, False),
       ("P1G", "Tin Telegram dài: rút gọn trong giới hạn, ghi rõ đã bỏ, giữ cảnh báo thiếu dữ liệu", t_p1g, False),
       ("P1X", "ctr dạng phân số: chon chọn đúng trang, báo cáo tuần và so hai kỳ ra cùng số và có cảnh báo; dữ liệu đúng không bị cảnh báo oan", t_p1x, False),
       ("P1H", "Thiếu một lần kéo hằng tuần: báo cáo tuần và so hai kỳ ghi đúng ngày thiếu, tin Telegram rút gọn vẫn giữ dòng", t_p1h, False),
       ("P1N", "Báo cáo tuần nói rõ so 28 ngày với 28 ngày trước (kèm khoảng ngày), có hiển thị, dòng so 7 ngày khi có hai tuần liền nhau", t_p1n, False),
       ("P1Q", "tao-cau-hinh từ thư mục số liệu có sẵn (không cần Search Console), nêu cột lạ, --thu sai in đủ giá trị hợp lệ", t_p1q, False),
       ("P1K", "Kéo trước theo thư mục ngày (gsc.py giả, không gọi Google): chạy lại không kéo lại, kéo lỗi báo rõ", t_p1k, False),
       ("P1S", "Cất token ngoài thư mục skill, đọc lại từ tệp khi chạy báo cáo", t_p1s, False),
       ("P1D", "Đặt lịch hằng tuần: xem trước không tạo gì, cảnh báo, chặn khi chưa có token", t_p1d, False),
       ("P1L", "Đặt lịch hằng tuần thật: tạo, kích chạy, tin tới máy chủ giả, gỡ sạch", None, True),
       ("P2", "So hai kỳ nhiều site: một dòng mỗi site, thay đổi lớn, kiểu 28 ngày và kiểu tháng", t_p2, False),
       ("P2E", "So hai kỳ: site thiếu dữ liệu một kỳ hoặc mất cả site được nói rõ, không bỏ lặng lẽ", t_p2e, False),
       ("P3", "Gợi ý tiêu đề: máy chọn trang vị trí tốt CTR thấp, lập đề xuất, không ghi đè", t_p3, False),
       ("P3V", "Gợi ý tiêu đề: mốc CTR theo từng vị trí (không gộp 1 đến 3), dùng số đo của site khi đủ dòng, nói rõ cần gì thì đủ", t_p3v, False),
       ("P3F", "Gợi ý tiêu đề: lấy tiêu đề hiện tại (website giả), ghi rõ trang không lấy được", t_p3f, False),
       ("P3K", "Gợi ý tiêu đề: máy kiểm độ dài và từ khoá của tiêu đề do trợ lý AI viết", t_p3k, False),
       ("P3H", "Kiểm tiêu đề: liệt kê lời hứa (giao hàng, giá, con số, nơi chốn) mà tiêu đề cũ và truy vấn không có, bắt người dùng xác nhận", t_p3h, False),
       ("P3B", "Bảng theo dõi: điều kiện bắt đầu (đã kiểm, ngày đổi hợp lệ, hỏi trang nào đã đổi)", t_p3b, False),
       ("P3T", "Bảng theo dõi 4 tuần: cập nhật bằng dữ liệu mới, số khớp, kết luận, tóm trong báo cáo tuần", t_p3t, False),
       ("P3N", "Bảng theo dõi: chưa đủ dữ liệu thì nói rõ, không kết luận sớm", t_p3n, False),
       ("P3P", "Bảng theo dõi: nhiều lệnh chạy cùng lúc không mất dữ liệu", t_p3p, False),
       ("E1", "Bắt lỗi: phép kiểm token bắt được bản không che token", t_e1, False),
       ("E2", "Bắt lỗi: phép kiểm độ dài tin bắt được bản không giữ giới hạn", t_e2, False),
       ("E3", "Bắt lỗi: phép kiểm từ khoá bắt được bản không kiểm từ khoá", t_e3, False),
       ("E4", "Bắt lỗi: phép kiểm chạy song song bắt được bản không khoá tệp", t_e4, False),
       ("E5", "Bắt lỗi: phép kiểm site thiếu dữ liệu bắt được bản bỏ lặng lẽ", t_e5, False),
       ("E6", "Bắt lỗi: phép kiểm chưa đủ dữ liệu bắt được bản kết luận sớm", t_e6, False),
       ("E7", "Bắt lỗi: phép kiểm ctr phân số bắt được bản không đối chiếu hoặc chỉ cảnh báo mà vẫn dùng số sai", t_e7, False),
       ("E8", "Bắt lỗi: phép kiểm lần kéo mất bắt được bản không phát hiện hoặc làm mất dòng THIẾU khỏi tin gọn", t_e8, False),
       ("E9", "Bắt lỗi: phép kiểm tiêu đề cũ bắt được bản nói ĐẠT mà không nhắc chưa kiểm", t_e9, False),
       ("E10", "Bắt lỗi: phép kiểm dòng 7 ngày bắt được bản không in dòng đó", t_e10, False),
       ("E11", "Bắt lỗi: phép kiểm mốc theo vị trí bắt được bản gộp mốc 1 đến 3", t_e11, False),
       ("E12", "Bắt lỗi: phép kiểm lời hứa bắt được bản không báo lời hứa", t_e12, False),
       ("E13", "Bắt lỗi: phép kiểm tao-cau-hinh bắt được bản không dò được thư mục site", t_e13, False),
       ("H1", "Sạch: không để lại __pycache__, tệp khoá, tệp tạm trong thư mục skill", t_h1, False)]


def main():
    ap = argparse.ArgumentParser(description="Bộ kiểm phan-tich-search-console")
    ap.add_argument("--json", help="ghi kết quả từng mã ra tệp JSON")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm")
    ap.add_argument("--lich-that", action="store_true", help="thử đặt lịch thật (tạo, kích chạy với máy chủ giả, gỡ) trên máy này")
    ap.add_argument("--thu-muc-thu", help="thư mục cha để đặt dữ liệu của lịch thử (mặc định: thư mục nhà)")
    ap.add_argument("--chi-tiet", action="store_true", help="in thêm chi tiết của phép thử lịch")
    ap.add_argument("--chi", help="chỉ chạy các mã này, cách nhau dấu phẩy (ví dụ P1T,P3T)")
    a = ap.parse_args()
    thu = Path(tempfile.mkdtemp(prefix="gscpro_kiem_"))
    ctx = Ctx(SC, thu)
    chi = set(a.chi.split(",")) if a.chi else None
    kq = []
    for ma, ten, ham, can_co in CAC:
        if chi and ma not in chi:
            continue
        t0 = time.time()
        try:
            if ma == "P1L":
                if not a.lich_that:
                    raise BoQua("thiếu cờ --lich-that (bộ kiểm không tự tạo lịch thật trên máy bạn)")
                ly = t_p1l(ctx, a.thu_muc_thu)
            else:
                ly = ham(ctx)
            ket = "ĐẠT"
        except BoQua as e:
            ket, ly = "BỎ QUA", str(e)
        except Hong as e:
            ket, ly = "CHƯA ĐẠT", str(e)[:400]
        except Exception as e:  # noqa: BLE001
            ket, ly = "CHƯA ĐẠT", f"{type(e).__name__}: {e}"[:400]
        nhan = {"ĐẠT": "ĐẠT       ", "CHƯA ĐẠT": "CHƯA ĐẠT  ", "BỎ QUA": "BỎ QUA    "}[ket]
        print(f"{nhan}{ma} {ten}" + (f": {ly}" if ly and ket != "ĐẠT" else ""), flush=True)
        kq.append({"ma": ma, "ten": ten, "ket_qua": ket, "ly_do": ly, "he_dieu_hanh": HE, "giay": round(time.time() - t0, 1)})
    d = sum(1 for k in kq if k["ket_qua"] == "ĐẠT")
    h = sum(1 for k in kq if k["ket_qua"] == "CHƯA ĐẠT")
    b = sum(1 for k in kq if k["ket_qua"] == "BỎ QUA")
    print(f"KẾT QUẢ: {d} ĐẠT, {h} CHƯA ĐẠT, {b} BỎ QUA")
    if a.chi_tiet:
        for ma, ds in CHI_TIET:
            for x in ds:
                print(f"  [{ma}] {x}")
    if a.json:
        for k in kq:
            for ma, ds in CHI_TIET:
                if k["ma"] == ma:
                    k["chi_tiet"] = ds
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(kq, f, ensure_ascii=False, indent=1)
    if a.giu:
        print("Giữ thư mục tạm:", thu)
    else:
        shutil.rmtree(thu, ignore_errors=True)
    sys.exit(0 if h == 0 else 1)


if __name__ == "__main__":
    main()
