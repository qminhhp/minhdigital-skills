#!/usr/bin/env python3
"""Chạy một lệnh nặng ở chế độ nền an toàn: có hạn cứng, báo khi bị đứng, có khoá hàng chờ.

Dùng:
  python3 chay_co_han.py --han 7200 -- python3 dung.py phieu.json
  python3 chay_co_han.py --han 600 --kiem-moi 30 --dung-sau 4 --giet-khi-dung -- ffmpeg -i vao.mp4 ra.mp4
  python3 chay_co_han.py --han 7200 --khoa video --cho-khoa 1800 -- python3 viec_nang.py

  --han          hạn cứng tính bằng giây; quá hạn là diệt cả nhóm tiến trình con (bắt buộc)
  --kiem-moi     cứ N giây đo thời gian CPU của cả cây tiến trình một lần (mặc định 30)
  --dung-sau     sau N lần đo liên tiếp mà CPU không tăng thì báo "ĐỨNG" (mặc định 4)
  --giet-khi-dung  gặp "ĐỨNG" thì diệt luôn (mặc định chỉ báo). Cẩn thận với việc chờ mạng/ổ đĩa
                 vì chúng dùng ít CPU nhưng không hỏng.
  --khoa TEN     chỉ cho một việc cùng tên khoá chạy mỗi lúc; việc đến sau xếp hàng chờ
  --cho-khoa     chờ khoá tối đa N giây (mặc định 600), hết giờ thì thoát mã 4, không chờ vô hạn

Mã thoát: mã của lệnh con; 3 = quá hạn cứng; 5 = bị diệt vì đứng; 4 = không lấy được khoá.
Chỉ dùng thư viện chuẩn, Python 3.10+, chạy trên Mac, Linux và Windows.
"""
import argparse
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LA_WINDOWS = os.name == "nt"


def _giay_tu_chuoi(s):
    """'[dd-]hh:mm:ss' | 'mm:ss.xx' (kết quả của ps) -> giây."""
    s = s.strip()
    ngay = 0
    if "-" in s:
        d, s = s.split("-", 1)
        ngay = int(d)
    phan = [float(x) for x in s.split(":")]
    tong = 0.0
    for x in phan:
        tong = tong * 60 + x
    return tong + ngay * 86400


def cpu_cay(pid):
    """Tổng thời gian CPU (giây) của tiến trình pid và mọi tiến trình con cháu. None nếu không đo được."""
    try:
        if LA_WINDOWS:
            lenh = ("$ids=@(" + str(pid) + "); do { $n=$ids.Count; "
                    "$ids += (Get-CimInstance Win32_Process | Where-Object { $ids -contains $_.ParentProcessId }).ProcessId; "
                    "$ids = $ids | Select-Object -Unique } while ($ids.Count -gt $n); "
                    "($ids | ForEach-Object { (Get-Process -Id $_ -ErrorAction SilentlyContinue).TotalProcessorTime.TotalSeconds } "
                    "| Measure-Object -Sum).Sum")
            r = subprocess.run(["powershell", "-NoProfile", "-Command", lenh], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            return float(r.stdout.strip().replace(",", ".")) if r.stdout.strip() else None
        r = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,time="], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15)
        cha_con, cpu = {}, {}
        for dong in r.stdout.splitlines():
            p = dong.split()
            if len(p) < 3:
                continue
            cha_con.setdefault(int(p[1]), []).append(int(p[0]))
            cpu[int(p[0])] = _giay_tu_chuoi(p[2])
        tong, can = 0.0, [pid]
        while can:
            x = can.pop()
            tong += cpu.get(x, 0.0)
            can.extend(cha_con.get(x, []))
        return tong
    except Exception:
        return None


def diet(proc):
    """Diệt cả cây tiến trình con."""
    try:
        if LA_WINDOWS:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGTERM)
            for _ in range(20):
                if proc.poll() is not None:
                    return
                time.sleep(0.25)
            os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def song(pid):
    try:
        if LA_WINDOWS:
            r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True, encoding="utf-8", errors="replace")
            return str(pid) in r.stdout
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def lay_khoa(ten, cho_giay):
    """Khoá bằng file tạo nguyên tử. Trả đường dẫn file khoá hoặc None nếu hết giờ chờ."""
    thu_muc = Path(tempfile.gettempdir()) / "chay-viec-nen-khoa"
    thu_muc.mkdir(parents=True, exist_ok=True)
    f = thu_muc / f"{ten}.lock"
    han = time.time() + cho_giay
    while True:
        try:
            fd = os.open(str(f), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return f
        except FileExistsError:
            try:
                chu = int(f.read_text().strip() or 0)
            except Exception:
                chu = 0
            if chu and not song(chu):  # khoá mồ côi: chủ đã chết
                try:
                    f.unlink()
                except Exception:
                    pass
                continue
            if time.time() >= han:
                return None
            print(f"[chay_co_han] đang chờ khoá '{ten}' (chủ khoá: tiến trình {chu})...", flush=True)
            time.sleep(min(10, max(1, han - time.time())))


def main(argv):
    for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
        if hasattr(_luong, "reconfigure"):
            _luong.reconfigure(encoding="utf-8", errors="replace")
    if "--" not in argv:
        sys.exit("Thiếu '--' trước lệnh cần chạy. Ví dụ: chay_co_han.py --han 600 -- python3 viec.py")
    i = argv.index("--")
    ap = argparse.ArgumentParser(description="Chạy lệnh nặng có hạn cứng, báo đứng, khoá hàng chờ")
    ap.add_argument("--han", type=float, required=True)
    ap.add_argument("--kiem-moi", type=float, default=30)
    ap.add_argument("--dung-sau", type=int, default=4)
    ap.add_argument("--giet-khi-dung", action="store_true")
    ap.add_argument("--khoa")
    ap.add_argument("--cho-khoa", type=float, default=600)
    a = ap.parse_args(argv[:i])
    lenh = argv[i + 1:]
    if not lenh:
        sys.exit("Không có lệnh sau '--'.")

    file_khoa = None
    if a.khoa:
        file_khoa = lay_khoa(a.khoa, a.cho_khoa)
        if file_khoa is None:
            print(f"[chay_co_han] KHÔNG LẤY ĐƯỢC KHOÁ '{a.khoa}' sau {a.cho_khoa:.0f} giây. Không chạy.", flush=True)
            return 4
    kw = {}
    if LA_WINDOWS:
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True  # để diệt được cả nhóm
    bat_dau = time.time()
    ma = 0
    try:
        proc = subprocess.Popen(lenh, **kw)
        print(f"[chay_co_han] bắt đầu tiến trình {proc.pid}, hạn cứng {a.han:.0f} giây", flush=True)
        cpu_truoc, dung, da_bao = None, 0, False
        moc_do = time.time() + a.kiem_moi
        while True:
            ma_con = proc.poll()
            if ma_con is not None:
                ma = ma_con
                break
            if time.time() - bat_dau >= a.han:
                print(f"[chay_co_han] QUÁ HẠN {a.han:.0f} giây, diệt tiến trình {proc.pid} và các con.", flush=True)
                diet(proc)
                proc.wait()
                ma = 3
                break
            if time.time() >= moc_do:
                moc_do += a.kiem_moi
                cpu = cpu_cay(proc.pid)
                if cpu is not None:
                    if cpu_truoc is not None and cpu <= cpu_truoc + 0.05:
                        dung += 1
                    else:
                        dung, da_bao = 0, False
                    cpu_truoc = cpu
                    print(f"[chay_co_han] {time.time() - bat_dau:.0f}s, CPU cả cây: {cpu:.1f}s, đứng {dung}/{a.dung_sau} lần đo", flush=True)
                    if dung >= a.dung_sau:
                        if a.giet_khi_dung:
                            print("[chay_co_han] ĐỨNG (CPU không tăng): diệt.", flush=True)
                            diet(proc)
                            proc.wait()
                            ma = 5
                            break
                        if not da_bao:
                            print(f"[chay_co_han] CẢNH BÁO ĐỨNG: CPU không tăng sau {dung} lần đo "
                                  f"(~{dung * a.kiem_moi:.0f} giây). Kiểm tra việc này.", flush=True)
                            da_bao = True
            time.sleep(0.5)
    except KeyboardInterrupt:
        diet(proc)
        ma = 130
    finally:
        if file_khoa is not None:
            try:
                file_khoa.unlink()
            except Exception:
                pass
    print(f"[chay_co_han] kết thúc sau {time.time() - bat_dau:.0f} giây, mã thoát {ma}", flush=True)
    return ma


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
