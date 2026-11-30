# -*- coding: utf-8 -*-
"""Đặt lịch chạy nền cho canh-website-song: launchd trên Mac, Trình lên lịch tác vụ trên Windows.

Mặc định chỉ IN việc sẽ làm. Thêm --xac-nhan mới tạo thật. Lịch chỉ gọi lệnh chay của canh_nhieu.py,
không chứa token hay mật khẩu (khoá nằm trong tệp bí mật mà lệnh chay tự nạp).
"""
import sys
sys.dont_write_bytecode = True

import csv
import os
import plistlib
import subprocess
from pathlib import Path

import canh_cau_hinh as CH
from canh_cau_hinh import lenh, q

SCRIPT_DIR = Path(__file__).resolve().parent
TIEN_TO_MAC = "com.canhwebsitesong."
TIEN_TO_WIN = "canh-website-song-"


def loi(msg, ma=2):
    print("LỖI: " + msg)
    return ma


def doc_cfg(duong):
    try:
        return CH.doc_cau_hinh(duong)
    except CH.LoiCauHinh as e:
        CH.in_loi_cau_hinh(e)
        return None


def duong_la_mac():
    return Path.home() / "Library" / "LaunchAgents"


def mac_launchctl(*args):
    p = subprocess.run(["launchctl", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def win_schtasks(*args):
    p = subprocess.run(["schtasks", *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    return p.returncode, (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")


def trinh_python_nen():
    """Windows: dùng pythonw.exe (không hiện cửa sổ đen mỗi lần chạy) nếu có cạnh python.exe."""
    py = Path(sys.executable)
    if os.name == "nt":
        w = py.with_name("pythonw.exe")
        if w.is_file():
            return str(w), True
        return str(py), False
    return str(py), True


def kenh_luc_chay_lich(cfg):
    """Lần chạy do lịch kích KHÔNG thấy biến môi trường của cửa sổ này: chỉ thấy tệp bí mật. Trả (dòng mô tả, danh sách cảnh báo)."""
    kh = {}
    canh = []
    if cfg["tep_bi_mat"] and cfg["tep_bi_mat"].is_file():
        kh = CH.doc_tep_bi_mat(cfg["tep_bi_mat"])
    tele_file = bool(kh.get("TELEGRAM_BOT_TOKEN") and kh.get("TELEGRAM_CHAT_ID"))
    tele_env = bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"))
    dong = []
    if cfg["telegram"] is False:
        dong.append("Telegram: tắt trong cấu hình")
    elif tele_file:
        dong.append("Telegram: lần chạy do lịch sẽ lấy token và chat id từ tệp bí mật")
    else:
        dong.append("Telegram: lần chạy do lịch KHÔNG có token hoặc chat id (tệp bí mật không có đủ hai khoá)")
        if tele_env:
            canh.append("cửa sổ này có biến môi trường Telegram nhưng lịch không thấy được chúng. Ghi TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID vào tệp bí mật "
                        + (f"({cfg['tep_bi_mat']})" if cfg["tep_bi_mat"] else '(thêm khoá "tep_bi_mat" vào cấu hình, tạo bằng lệnh bi-mat)') + " rồi đặt lịch lại")
    if cfg["email"]:
        bien = cfg["email"]["mat_khau_env"]
        if not cfg["email"]["tai_khoan"] or kh.get(bien):
            dong.append("Email: lần chạy do lịch gửi được qua SMTP đã khai" + (f" (mật khẩu lấy từ khoá {bien} trong tệp bí mật)" if cfg["email"]["tai_khoan"] else ""))
        else:
            dong.append(f"Email: lần chạy do lịch KHÔNG có mật khẩu (tệp bí mật thiếu khoá {bien})")
            canh.append(f"email cần mật khẩu qua khoá {bien} trong tệp bí mật; chưa có thì lịch sẽ không gửi được email")
    elif not cfg["telegram"] is False and not tele_file:
        canh.append("không kênh báo nào dùng được khi chạy theo lịch: hỏng thì chỉ ghi vào lich.log, không ai nhận tin")
    return dong, canh


def thong_tin(cfg, ten, moi_phut):
    dd = cfg["du_lieu"]
    print(f"  Trình Python lịch sẽ dùng: {sys.executable}")
    tam = [f"{k} ({v})" for k, v in (("tệp cấu hình", cfg["_duong"]), ("thư mục dữ liệu", dd), ("trang trạng thái", cfg["trang_html"])) if CH.trong_thu_muc_tam(v)]
    if tam:
        print("  CẢNH BÁO: " + "; ".join(tam) + " nằm trong thư mục tạm của hệ điều hành. Lịch có thể không chạy "
              "(Mac: launchd không tin thư mục tạm; thư mục tạm còn bị hệ điều hành tự dọn). Chuyển sang thư mục thường (ví dụ Documents) rồi đặt lịch lại.")
    dong, canh = kenh_luc_chay_lich(cfg)
    for x in dong:
        print("  " + x)
    for x in canh:
        print("  CẢNH BÁO: " + x)
    print(f"  Ghi chép khi chạy theo lịch: {dd / 'lich.log'}; trang trạng thái: {cfg['trang_html']}")
    print("  Nhắc: máy phải bật (Mac: đã đăng nhập và không ngủ; Windows: đã đăng nhập) vào các lúc đó thì lịch mới chạy. Máy tắt hoặc mất mạng thì không có ai canh.")


def plist_mac(cfg, ten, moi_phut):
    dd = cfg["du_lieu"]
    return {
        "Label": TIEN_TO_MAC + ten,
        "ProgramArguments": [sys.executable, "-B", str(SCRIPT_DIR / "canh_nhieu.py"), "chay", str(cfg["_duong"]), "--tu-lich"],
        "StartInterval": moi_phut * 60,
        "WorkingDirectory": str(cfg["_goc"]),
        "StandardOutPath": str(dd / "lich-khoi-dong.log"),
        "StandardErrorPath": str(dd / "lich-khoi-dong.log"),
        "EnvironmentVariables": {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1",
                                 "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"},
        "RunAtLoad": True,
    }


def lenh_win(cfg, ten, moi_phut):
    py, an = trinh_python_nen()
    tr = subprocess.list2cmdline([py, "-B", str(SCRIPT_DIR / "canh_nhieu.py"), "chay", str(cfg["_duong"]), "--tu-lich"])
    return TIEN_TO_WIN + ten, ["schtasks", "/Create", "/TN", TIEN_TO_WIN + ten, "/TR", tr, "/SC", "MINUTE", "/MO", str(moi_phut)], tr, an


def dat_lich(a):
    cfg = doc_cfg(a.cau_hinh)
    if cfg is None:
        return 2
    if not (1 <= a.moi_phut <= 1439):
        return loi("--moi-phut phải từ 1 đến 1439.")
    ten = CH.slug(a.ten or cfg["ten"])
    lan_dau = "lần đầu ngay khi tạo" if sys.platform == "darwin" else f"lần đầu sau khoảng {a.moi_phut} phút (muốn kiểm ngay thì chạy lệnh chay bằng tay)"
    mo_ta = f"chạy canh website nhóm \"{cfg['ten']}\" ({len(cfg['sites'])} site) mỗi {a.moi_phut} phút, {lan_dau}"
    xac = lenh("dat-lich", q(cfg["_duong"]), f"--moi-phut {a.moi_phut}", f"--ten {ten}", "--xac-nhan")
    if sys.platform == "darwin":
        label = TIEN_TO_MAC + ten
        pp = duong_la_mac() / f"{label}.plist"
        pl = plist_mac(cfg, ten, a.moi_phut)
        print(f"Việc sẽ làm trên Mac (launchd): {mo_ta}.")
        print(f"  Nhãn lịch: {label}")
        print(f"  Tệp lịch sẽ ghi: {pp}")
        thong_tin(cfg, ten, a.moi_phut)
        print("  Nội dung tệp lịch:")
        print("    " + plistlib.dumps(pl).decode("utf-8").replace("\n", "\n    ").rstrip())
        print(f"  Rồi nạp bằng: launchctl bootstrap gui/{os.getuid()} {pp}")
        if not a.xac_nhan:
            print("CHƯA TẠO GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để tạo lịch thật.")
            print("Bước tiếp: cho người dùng xem bản in trên và hỏi có đồng ý không. Nếu đồng ý, chạy: " + xac)
            return 0
        if pp.exists():
            return loi(f"Lịch \"{ten}\" đã có ({pp}). Gỡ trước bằng: " + lenh("go-lich", f"--ten {ten}", "--xac-nhan"))
        cfg["du_lieu"].mkdir(parents=True, exist_ok=True)
        pp.parent.mkdir(parents=True, exist_ok=True)
        with open(pp, "wb") as f:
            plistlib.dump(pl, f)
        ma, out = mac_launchctl("bootstrap", f"gui/{os.getuid()}", str(pp))
        if ma != 0:
            pp.unlink(missing_ok=True)
            return loi(f"launchctl không nạp được lịch: {out.strip()}")
        ma, _ = mac_launchctl("print", f"gui/{os.getuid()}/{label}")
        print(f"ĐÃ TẠO lịch {label}; launchd báo {'đã nạp' if ma == 0 else 'CHƯA thấy nạp'}.")
        print("Bước tiếp: xem lịch đã có: " + lenh("ds-lich") + f" ; sau vài chục giây xem {cfg['du_lieu'] / 'lich.log'} và mở trang trạng thái {cfg['trang_html']}")
        return 0
    if os.name == "nt":
        tn, cmd, tr, an = lenh_win(cfg, ten, a.moi_phut)
        print(f"Việc sẽ làm trên Windows (Trình lên lịch tác vụ): {mo_ta}.")
        print(f"  Tên tác vụ: {tn}")
        thong_tin(cfg, ten, a.moi_phut)
        if not an:
            print("  CẢNH BÁO: không thấy pythonw.exe cạnh python.exe, mỗi lần chạy có thể hiện cửa sổ đen thoáng qua.")
        print("  Lệnh tác vụ sẽ chạy: " + tr)
        print("  Lệnh tạo tác vụ: " + subprocess.list2cmdline(cmd))
        if len(tr) > 261:
            return loi(f"Lệnh tác vụ dài {len(tr)} ký tự, Windows chỉ nhận tối đa 261. Chép thư mục cấu hình về chỗ đường dẫn ngắn hơn (ví dụ C:\\canh-web).")
        if not a.xac_nhan:
            print("CHƯA TẠO GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để tạo lịch thật.")
            print("Bước tiếp: cho người dùng xem bản in trên và hỏi có đồng ý không. Nếu đồng ý, chạy: " + xac)
            return 0
        if win_schtasks("/Query", "/TN", tn)[0] == 0:
            return loi(f"Tác vụ \"{tn}\" đã có. Gỡ trước bằng: " + lenh("go-lich", f"--ten {ten}", "--xac-nhan"))
        cfg["du_lieu"].mkdir(parents=True, exist_ok=True)
        ma, out = win_schtasks(*cmd[1:])
        if ma != 0:
            return loi(f"schtasks không tạo được tác vụ: {out.strip()}")
        print(f"ĐÃ TẠO tác vụ {tn}. {out.strip()}")
        print("Bước tiếp: xem lịch đã có: " + lenh("ds-lich") + f" ; sau vài chục giây xem {cfg['du_lieu'] / 'lich.log'} và mở trang trạng thái {cfg['trang_html']}")
        return 0
    return loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")


def go_lich(a):
    ten = CH.slug(a.ten)
    xac = lenh("go-lich", f"--ten {ten}", "--xac-nhan")
    if sys.platform == "darwin":
        label = TIEN_TO_MAC + ten
        pp = duong_la_mac() / f"{label}.plist"
        da_nap = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
        print(f"Việc sẽ làm trên Mac: gỡ lịch {label} (đang nạp: {'có' if da_nap else 'không'}; tệp lịch: {'có' if pp.exists() else 'không có'}).")
        if not da_nap and not pp.exists():
            print("Không có lịch nào tên này, không cần gỡ.")
            return 0
        if not a.xac_nhan:
            print("CHƯA GỠ GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để gỡ thật.")
            print("Bước tiếp: hỏi người dùng có chắc muốn dừng canh không. Nếu có, chạy: " + xac)
            return 0
        if da_nap:
            mac_launchctl("bootout", f"gui/{os.getuid()}/{label}")
        pp.unlink(missing_ok=True)
        con = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
        if con or pp.exists():
            return loi(f"Chưa gỡ sạch lịch {label} (còn nạp: {con}, còn tệp: {pp.exists()}).", 1)
        print(f"ĐÃ GỠ lịch {label}: không còn nạp, không còn tệp lịch.")
        print("Bước tiếp: kiểm lại danh sách: " + lenh("ds-lich"))
        return 0
    if os.name == "nt":
        tn = TIEN_TO_WIN + ten
        co = win_schtasks("/Query", "/TN", tn)[0] == 0
        print(f"Việc sẽ làm trên Windows: xoá tác vụ {tn} (đang có: {'có' if co else 'không'}).")
        if not co:
            print("Không có lịch nào tên này (không có tác vụ trong Trình lên lịch tác vụ), không cần gỡ.")
            return 0
        if not a.xac_nhan:
            print("CHƯA GỠ GÌ (đang ở chế độ xem trước). Thêm --xac-nhan để gỡ thật.")
            print("Bước tiếp: hỏi người dùng có chắc muốn dừng canh không. Nếu có, chạy: " + xac)
            return 0
        ma, out = win_schtasks("/Delete", "/TN", tn, "/F")
        con = win_schtasks("/Query", "/TN", tn)[0] == 0
        if ma != 0 or con:
            return loi(f"Chưa gỡ sạch tác vụ {tn}: {out.strip()}", 1)
        print(f"ĐÃ GỠ tác vụ {tn}: không còn trong Trình lên lịch tác vụ.")
        print("Bước tiếp: kiểm lại danh sách: " + lenh("ds-lich"))
        return 0
    return loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")


def ds_lich(a):
    dem = 0
    if sys.platform == "darwin":
        for p in sorted(duong_la_mac().glob(TIEN_TO_MAC + "*.plist")):
            try:
                with open(p, "rb") as f:
                    pl = plistlib.load(f)
            except Exception:  # noqa: BLE001
                pl = {}
            label = pl.get("Label") or p.stem
            nap = mac_launchctl("print", f"gui/{os.getuid()}/{label}")[0] == 0
            pa = pl.get("ProgramArguments") or []
            cfg = pa[-2] if len(pa) >= 2 else "?"
            print(f"LICH: {label[len(TIEN_TO_MAC):]} | nạp: {'có' if nap else 'không'} | mỗi {int(pl.get('StartInterval', 0)) // 60} phút | cấu hình: {cfg}")
            dem += 1
    elif os.name == "nt":
        ma, out = win_schtasks("/Query", "/FO", "CSV", "/NH")
        for row in csv.reader(out.splitlines()):
            if row and row[0].lstrip("\\").lower().startswith(TIEN_TO_WIN):
                print(f"LICH: {row[0].lstrip(chr(92))[len(TIEN_TO_WIN):]} | lần chạy tới: {row[1] if len(row) > 1 else '?'} | trạng thái: {row[2] if len(row) > 2 else '?'}")
                dem += 1
    else:
        return loi("Hệ điều hành này chưa hỗ trợ đặt lịch (chỉ Mac và Windows).")
    if dem == 0:
        print("Không có lịch canh-website-song nào.")
    return 0


def chay(a):
    return {"dat-lich": dat_lich, "go-lich": go_lich, "ds-lich": ds_lich}[a.ten_lenh](a)
