#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đăng video dọc lên YouTube Shorts, Facebook Reels và Zalo bằng trình duyệt thật (Playwright).

Chạy được trên Mac và Windows. Python 3.10+, `pip install playwright`, rồi `python -m playwright install chromium`.
Phiên đăng nhập lưu trong hồ sơ riêng ở thư mục  ~/.dung-dang-video/ho-so/<nền tảng>/  (không đụng hồ sơ Chrome của bạn).

    python dang.py kiem-tra                                  # kiểm máy đã đủ đồ chưa (không mở trình duyệt)
    python dang.py dang-nhap youtube|facebook|zalo           # mở cửa sổ để TỰ bạn đăng nhập một lần
    python dang.py youtube  video.mp4 --tieu-de "..." --mo-ta "..." [--cong-khai] [--thu]
    python dang.py facebook video.mp4 --tieu-de "..." --mo-ta "..." --trang "Tên Trang hoặc tên nick" [--thu]
    python dang.py zalo     video.mp4 --nhom "Tên nhóm hoặc tên người" [--mo-ta "lời kèm"] [--thu]

--thu : đi hết các bước nhưng DỪNG trước nút đăng cuối, chụp ảnh màn hình vào ket-qua/thu-<nền tảng>-<giờ>.png.
Lỗi ở bước nào thì chụp ảnh vào ket-qua/loi-<nền tảng>-<giờ>.png và in rõ bước đó.
Mã thoát: 0 = xong, 1 = lỗi, 2 = chưa đăng nhập.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True
import time
import unicodedata
from datetime import datetime
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Cần Python 3.10 trở lên. Tải tại python.org.")
for _luong in (sys.stdout, sys.stderr):      # Windows: in tiếng Việt không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CACH_CAI = ("pip install playwright   rồi   python -m playwright install chromium\n"
            "  (Mac gõ python3 và pip3 nếu máy không nhận python/pip)")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

BASE = Path(os.environ.get("DUNG_DANG_VIDEO_HOME") or (Path.home() / ".dung-dang-video"))
HO_SO = BASE / "ho-so"
CHON_HET = "Meta+a" if sys.platform == "darwin" else "Control+a"

NEN = {
    "youtube": {"ten": "YouTube Studio", "url": "https://studio.youtube.com"},
    "facebook": {"ten": "Facebook", "url": "https://www.facebook.com/"},
    "zalo": {"ten": "Zalo Web", "url": "https://chat.zalo.me/"},
}


class ChuaDangNhap(Exception):
    pass


class Dung(Exception):
    """Dừng có chủ đích vì một điều kiện an toàn không đạt (không phải lỗi mã)."""


class Tien:
    buoc = "khởi động"


def buoc(ten):
    Tien.buoc = ten
    print("[%s] %s" % (datetime.now().strftime("%H:%M:%S"), ten), flush=True)


# ----------------------------------------------------------------------------------------- tiện ích chung
def thu_muc_ket_qua():
    d = Path.cwd() / "ket-qua"
    d.mkdir(parents=True, exist_ok=True)
    return d


def chup(page, tien_to, nen):
    """Chụp ảnh màn hình vào ket-qua/<tien_to>-<nền tảng>-<giờ>.png; trả đường dẫn (hoặc None nếu chụp không được)."""
    try:
        f = thu_muc_ket_qua() / ("%s-%s-%s.png" % (tien_to, nen, datetime.now().strftime("%H%M%S")))
        page.screenshot(path=str(f))
        return f
    except Exception:
        return None


def txt(page):
    try:
        return page.inner_text("body")
    except Exception:
        return ""


def chuan(s):
    s = unicodedata.normalize("NFC", s or "").replace("\xa0", " ").replace("​", "")
    return re.sub(r"\s+", " ", s).strip().casefold()


def cho(dieu_kien, giay, nhip=0.5):
    """Đợi tới khi dieu_kien() cho giá trị đúng hoặc hết `giay` giây. Trả giá trị cuối."""
    het = time.time() + giay
    kq = None
    while time.time() < het:
        try:
            kq = dieu_kien()
        except Dung:
            raise
        except Exception:
            kq = None
        if kq:
            return kq
        time.sleep(nhip)
    return kq


def co_chu(page, nhan, giay=0):
    """Trang có chứa một trong các chữ trong `nhan` (không phân biệt hoa thường)?"""
    dich = [chuan(x) for x in nhan]

    def f():
        t = chuan(txt(page))
        return any(d in t for d in dich)
    return cho(f, giay) if giay else f()


JS_TIM = r"""(a)=>{
  const [nhan, sel, chon, chiConHieuLuc]=a;
  const norm=s=>(s||'').replace(/[​\xa0]/g,' ').replace(/[‘’]/g,"'").replace(/\s+/g,' ').trim().toLowerCase();
  const L=nhan.map(norm);
  let c=[...document.querySelectorAll(sel)].filter(e=>{
    const r=e.getBoundingClientRect(); if(r.width<=0||r.height<=0) return false;
    const st=getComputedStyle(e); if(st.visibility==='hidden'||st.display==='none') return false;
    if(chiConHieuLuc && (e.getAttribute('aria-disabled')==='true'||e.disabled)) return false;
    const cac=[e.innerText||e.textContent, e.getAttribute('aria-label')];
    return cac.some(x=>x && L.includes(norm(x)));
  });
  if(!c.length) return null;
  c.sort((x,y)=>x.getBoundingClientRect().y-y.getBoundingClientRect().y);
  const e = chon==='cuoi' ? c[c.length-1] : c[0];
  e.scrollIntoView({block:'center'});
  const r=e.getBoundingClientRect();
  return {x:r.x+r.width/2, y:r.y+r.height/2, n:c.length};
}"""

SEL_NUT = "div[role=button], button, [role=button], ytcp-button, span"


def tim_nut(page, nhan, sel=SEL_NUT, chon="dau", con_hieu_luc=True):
    """Tìm phần tử nhìn thấy có chữ (hoặc aria-label) đúng bằng một trong `nhan`. Trả {x,y,n} hoặc None. Không bấm."""
    try:
        return page.evaluate(JS_TIM, [list(nhan), sel, chon, con_hieu_luc])
    except Exception:
        return None


def bam(page, nhan, sel=SEL_NUT, chon="dau", con_hieu_luc=True):
    v = tim_nut(page, nhan, sel, chon, con_hieu_luc)
    if not v:
        return False
    page.mouse.click(v["x"], v["y"])
    return True


def go_chu(page, o, noi_dung):
    """Xoá sạch ô nhập (contenteditable) rồi dán chữ vào bằng bàn phím thật, để trình soạn cập nhật trạng thái."""
    o.click()
    page.wait_for_timeout(250)
    page.keyboard.press(CHON_HET)
    page.keyboard.press("Delete")
    page.keyboard.insert_text(noi_dung)
    page.wait_for_timeout(400)
    dau = chuan(noi_dung)[:15]
    if dau and dau not in chuan(o.inner_text()):
        o.type(noi_dung, delay=3)


def kiem_file(duong):
    f = Path(duong).expanduser().resolve()
    if not f.is_file():
        raise Dung("Không thấy file video: %s" % f)
    if f.stat().st_size == 0:
        raise Dung("File video rỗng: %s" % f)
    if f.suffix.lower() not in (".mp4", ".mov", ".m4v", ".webm"):
        print("CẢNH BÁO: đuôi file là %s, nên dùng .mp4 (H.264 + AAC)." % f.suffix)
    if shutil.which("ffprobe"):
        try:
            o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height:format=duration", "-of", "json", str(f)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout
            j = json.loads(o)
            w, h = j["streams"][0]["width"], j["streams"][0]["height"]
            d = float(j["format"]["duration"])
            print("Video: %dx%d, %.1f giây, %.1f MB" % (w, h, d, f.stat().st_size / 1048576))
            if h <= w:
                print("CẢNH BÁO: video không phải khung dọc, YouTube sẽ không xếp vào Shorts và Reels có thể bị cắt.")
            if d > 180:
                print("CẢNH BÁO: video dài hơn 3 phút, YouTube sẽ không xếp vào Shorts.")
        except Exception:
            pass
    return f


def mo_trinh_duyet(p, nen, vi_tri=None, an=False):
    """Mở trình duyệt với hồ sơ riêng của nền tảng (mặc định có cửa sổ; an=True: chạy ẩn, không hiện cửa sổ). Ưu tiên Chrome thật nếu máy có, không thì Chromium của Playwright."""
    thu_muc = HO_SO / nen
    thu_muc.mkdir(parents=True, exist_ok=True)
    args = ["--no-first-run", "--no-default-browser-check", "--disable-blink-features=AutomationControlled"]
    if vi_tri:
        args.append("--window-position=%s" % vi_tri)
    chung = dict(headless=an, viewport={"width": 1400, "height": 900}, args=args,
                 ignore_default_args=["--enable-automation"])
    loi_chrome = None
    try:
        ctx = p.chromium.launch_persistent_context(str(thu_muc), channel="chrome", **chung)
        return ctx, "Chrome"
    except Exception as e:
        loi_chrome = str(e).strip().splitlines()[0][:200] if str(e).strip() else "?"
    try:
        ctx = p.chromium.launch_persistent_context(str(thu_muc), **chung)
        return ctx, "Chromium của Playwright"
    except Exception as e:
        raise Dung("Không mở được trình duyệt.\n  Chrome: %s\n  Chromium: %s\n"
                   "  Nếu chưa cài: python -m playwright install chromium\n"
                   "  Nếu báo hồ sơ đang bận: đóng cửa sổ trình duyệt do dang.py mở trước đó rồi chạy lại."
                   % (loi_chrome, str(e).strip().splitlines()[0][:200]))


def vao(page, url):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
    except Exception as e:
        if "net::" in str(e) or "Timeout" in str(e):
            raise Dung("Không mở được %s (mạng chậm hoặc bị chặn): %s" % (url, str(e).splitlines()[0][:120]))
        raise


# ----------------------------------------------------------------------------------------- kiểm đăng nhập
def dang_nhap_youtube(page, giay=30, bao_thieu_kenh=False):
    def f():
        u = page.url.lower()
        if "accounts.google" in u or "/signin" in u:
            return "chua"
        if page.locator("#create-icon, #upload-icon").count():
            return "co"
        if bao_thieu_kenh and co_chu(page, ["Create a channel", "Tạo kênh"]):
            raise Dung("Tài khoản Google đã đăng nhập nhưng chưa có kênh YouTube. Tạo kênh trước rồi thử lại.")
        return None
    return cho(f, giay) == "co"


def dang_nhap_facebook(page, giay=20):
    def f():
        u = page.url.lower()
        if any(k in u for k in ("/login", "checkpoint", "two_step", "recover", "device-based")):
            return "chua"
        if page.locator("input[name=email], input[name=pass]").count():
            return "chua"
        if page.locator("[role=banner]").count() and page.locator("[role=navigation], [role=main]").count():
            return "co"
        return None
    return cho(f, giay) == "co"


def dang_nhap_zalo(page, giay=30):
    t0 = time.time()

    def f():
        if page.locator("#contact-search-input").count() and page.locator("#contact-search-input").first.is_visible():
            return "co"
        if time.time() - t0 > 6 and co_chu(page, ["Đăng nhập qua mã QR", "Log in with QR code", "Đăng nhập tài khoản Zalo"]):
            return "chua"
        return None
    return cho(f, giay) == "co"


KIEM_DANG_NHAP = {"youtube": dang_nhap_youtube, "facebook": dang_nhap_facebook, "zalo": dang_nhap_zalo}


def yeu_cau_dang_nhap(page, nen):
    buoc("mở %s và kiểm đã đăng nhập chưa" % NEN[nen]["ten"])
    vao(page, NEN[nen]["url"])
    ok = dang_nhap_youtube(page, bao_thieu_kenh=True) if nen == "youtube" else KIEM_DANG_NHAP[nen](page)
    if not ok:
        raise ChuaDangNhap("Chưa đăng nhập %s trong hồ sơ này. Người dùng cần tự đăng nhập một lần bằng:  python dang.py dang-nhap %s"
                           % (NEN[nen]["ten"], nen))
    print("  đã đăng nhập %s" % NEN[nen]["ten"])


# ----------------------------------------------------------------------------------------- YOUTUBE
RE_KHONG_TRE_EM = re.compile(r"(không,? nội dung này không dành cho trẻ em|no,? it.?s not made for kids)", re.I)


def radio_chon(page, ma, nhan_re):
    """Chọn một nút radio của Studio theo thuộc tính name, không được thì theo chữ. Trả True nếu xác nhận đã chọn."""
    r = page.locator('tp-yt-paper-radio-button[name="%s"]' % ma)
    if r.count():
        r.first.click()
    else:
        page.get_by_text(nhan_re).first.click()
    page.wait_for_timeout(600)
    return r.count() > 0 and r.first.get_attribute("aria-checked") == "true"


def doc_link_youtube(page):
    for sel in ("a[href*='youtu.be/']", "a[href*='youtube.com/shorts/']", "a[href*='youtube.com/watch']"):
        try:
            loc = page.locator(sel)
            for i in range(loc.count()):
                h = loc.nth(i).get_attribute("href") or ""
                if re.search(r"(youtu\.be/|/shorts/|v=)[\w-]{6,}", h):
                    return h
        except Exception:
            pass
    return None


def dang_youtube(page, a, f):
    yeu_cau_dang_nhap(page, "youtube")
    buoc("bấm nút Tạo")
    mo = bam(page, ("Tạo", "Create"), sel="ytcp-button, button, [role=button]")
    if not mo:
        page.locator("#create-icon").first.click()
    page.wait_for_timeout(1200)
    buoc("chọn Tải video lên")
    if not bam(page, ("Tải video lên", "Upload videos", "Upload video"),
               sel="tp-yt-paper-item, ytcp-text-menu-item, [role=menuitem], [role=option], a"):
        raise RuntimeError("không thấy mục 'Tải video lên / Upload videos' trong menu Tạo")
    page.wait_for_timeout(1500)
    buoc("chọn file video")
    o_file = page.locator("input[type=file]")
    cho(lambda: o_file.count() > 0, 30)
    if o_file.count():
        o_file.first.set_input_files(str(f))
    else:
        with page.expect_file_chooser(timeout=20000) as fc:
            bam(page, ("Chọn tệp", "Select files", "Select file"))
        fc.value.set_files(str(f))
    buoc("chờ hộp chi tiết video")
    o_td = page.locator("#title-textarea #textbox")
    if not cho(lambda: o_td.count() > 0 and o_td.first.is_visible(), 120):
        o_td = page.locator("ytcp-uploads-dialog #textbox")
        if not cho(lambda: o_td.count() > 0, 10):
            raise RuntimeError("không thấy ô Tiêu đề sau khi chọn file")
    tieu_de = (a.tieu_de or f.stem)[:100]
    buoc("điền tiêu đề")
    go_chu(page, o_td.first, tieu_de)
    if a.mo_ta:
        buoc("điền mô tả")
        o_mt = page.locator("#description-textarea #textbox")
        if not o_mt.count():
            o_mt = page.locator("ytcp-uploads-dialog #textbox")
            o_mt = o_mt.nth(1) if o_mt.count() > 1 else o_mt.first
        go_chu(page, o_mt.first, a.mo_ta[:5000])
    buoc("chọn 'Không, nội dung này không dành cho trẻ em'")
    radio_chon(page, "VIDEO_MADE_FOR_KIDS_NOT_MADE_FOR_KIDS", RE_KHONG_TRE_EM)
    # Tiếp x3: Thành phần video -> Kiểm tra -> Chế độ hiển thị
    for i in range(1, 5):
        if page.locator('tp-yt-paper-radio-button[name="PRIVATE"]').count() and \
                page.locator('tp-yt-paper-radio-button[name="PRIVATE"]').first.is_visible():
            break
        buoc("bấm Tiếp (%d)" % i)
        nut = page.locator("#next-button")
        if nut.count():
            nut.first.click()
        elif not bam(page, ("Tiếp", "Next")):
            raise RuntimeError("không thấy nút Tiếp / Next")
        page.wait_for_timeout(1800)
    ma, ten_che_do = ("PUBLIC", "Công khai") if a.cong_khai else ("PRIVATE", "Riêng tư")
    buoc("đặt chế độ hiển thị: %s" % ten_che_do)
    re_che_do = re.compile(r"^\s*(Công khai|Public)\s*$" if a.cong_khai else r"^\s*(Riêng tư|Private)\s*$", re.I)
    if not radio_chon(page, ma, re_che_do):
        raise Dung("Không xác nhận được chế độ '%s' đã được chọn, dừng để khỏi đăng sai chế độ." % ten_che_do)
    link = cho(lambda: doc_link_youtube(page), 20)
    if a.thu:
        anh = chup(page, "thu", "youtube")
        print("  [thử] DỪNG trước nút cuối. Chế độ đã chọn: %s. Ảnh: %s" % (ten_che_do, anh))
        print("  Lưu ý: bước tải file đã chạy thật, YouTube giữ video này ở dạng bản nháp riêng tư trong Studio; xoá tay nếu không cần.")
        return
    buoc("chờ YouTube tải xong file (nút Lưu/Xuất bản sáng lên)")
    xong = page.locator("#done-button")

    def tai_xong():
        return xong.count() and xong.first.get_attribute("aria-disabled") != "true"
    t0 = time.time()
    if not cho(tai_xong, 1500, nhip=3):
        raise RuntimeError("quá 25 phút mà YouTube vẫn chưa tải/kiểm xong file")
    print("  tải xong sau %d giây" % (time.time() - t0))
    link = doc_link_youtube(page) or link
    buoc("bấm %s" % ("Xuất bản" if a.cong_khai else "Lưu (Riêng tư)"))
    xong.first.click()
    ok = cho(lambda: co_chu(page, ["Video published", "Video đã được xuất bản", "Đã xuất bản video",
                                   "Video saved", "Đã lưu video", "Video đã được lưu", "Video is processing",
                                   "Đang xử lý video"]) or not page.locator("ytcp-uploads-dialog").count(), 90)
    if not ok:
        raise RuntimeError("bấm xong nhưng không thấy YouTube báo đã lưu/xuất bản")
    link = doc_link_youtube(page) or link
    chup(page, "xong", "youtube")
    print("XONG YouTube (%s)." % ten_che_do)
    print("LINK:", link or "(không đọc được link, xem trong YouTube Studio > Nội dung)")
    if not a.cong_khai:
        print("  Video đang ở chế độ Riêng tư. Muốn công khai: chạy lại với --cong-khai (video mới) hoặc đổi trong Studio.")


# ----------------------------------------------------------------------------------------- FACEBOOK
def ten_tu_tieu_de(t):
    t = re.sub(r"^\(\d+\+?\)\s*", "", t or "").strip()
    t = re.sub(r"\s*[|\-–]\s*Facebook\s*$", "", t).strip()
    return t


def doc_vai_facebook(page):
    """Mở /me, đợi Facebook chuyển về hồ sơ đang mang vai, trả (tên, url, các chuỗi để so sánh)."""
    vao(page, "https://www.facebook.com/me")
    cho(lambda: not re.search(r"facebook\.com/me/?($|\?)", page.url), 20)
    cho(lambda: chuan(ten_tu_tieu_de(page.title())) not in ("", "facebook", "đang tải...", "loading..."), 20)
    page.wait_for_timeout(1500)
    if any(k in page.url.lower() for k in ("/login", "checkpoint")):
        raise ChuaDangNhap("Facebook đã đăng xuất. Chạy:  python dang.py dang-nhap facebook")
    ten = ten_tu_tieu_de(page.title())
    ung_vien = [ten]
    try:
        ung_vien += [x.strip() for x in page.locator("[role=main] h1, h1").all_inner_texts() if x.strip()][:5]
    except Exception:
        pass
    return ten, page.url, ung_vien


def khop_ten(mong_muon, ung_vien):
    m = chuan(mong_muon)
    return bool(m) and any(m in chuan(x) or (chuan(x) and chuan(x) in m) for x in ung_vien)


def chuyen_vai_facebook(page, ten_muon):
    """Thử chuyển sang đúng Trang/nick cần đăng (giao diện tiếng Việt hoặc Anh)."""
    vao(page, "https://www.facebook.com/")
    page.wait_for_timeout(4000)
    for lab in ("Trang cá nhân của bạn", "Tài khoản của bạn", "Your profile", "Account", "Your profile and settings"):
        try:
            b = page.get_by_label(lab).first
            if b.count() and b.is_visible():
                b.click()
                page.wait_for_timeout(2000)
                break
        except Exception:
            pass
    bam(page, ("Xem tất cả trang cá nhân", "See all profiles"))
    page.wait_for_timeout(2000)
    v = tim_nut(page, (ten_muon,), sel="div[role=button], div[role=menuitem], span, a, div[role=radio]")
    if v:
        page.mouse.click(v["x"], v["y"])
        page.wait_for_timeout(6000)
        return True
    return False


def dang_facebook(page, a, f):
    yeu_cau_dang_nhap(page, "facebook")
    buoc("kiểm Facebook đang mang vai nào")
    ten, url, ung_vien = doc_vai_facebook(page)
    print("  >>> Đang mang vai: %s   (%s)" % (ten or "(không đọc được tên)", url))
    if not a.trang:
        if not a.thu:
            raise Dung("Thiếu --trang. Đăng thật bắt buộc ghi rõ tên Trang/nick muốn đăng để máy đối chiếu.\n"
                       "  Vai đang mang: %s. Nếu đúng, chạy lại với  --trang \"%s\"" % (ten, ten))
        print("  [thử] chưa có --trang nên chưa đối chiếu; khi đăng thật phải thêm --trang \"tên đúng\".")
    elif not khop_ten(a.trang, ung_vien):
        buoc("vai chưa đúng '%s', thử chuyển" % a.trang)
        chuyen_vai_facebook(page, a.trang)
        ten, url, ung_vien = doc_vai_facebook(page)
        print("  >>> Sau khi chuyển, đang mang vai: %s   (%s)" % (ten, url))
        if not khop_ten(a.trang, ung_vien):
            chup(page, "vai", "facebook")
            raise Dung("KHÔNG ĐĂNG: Facebook đang mang vai '%s' chứ không phải '%s'.\n"
                       "  Cách xử lý: chạy  python dang.py dang-nhap facebook --giu  rồi TỰ chuyển sang đúng Trang "
                       "trong cửa sổ đó, đóng cửa sổ, chạy lại." % (ten, a.trang))
    else:
        print("  vai khớp với --trang \"%s\"" % a.trang)
    buoc("mở trình tạo Reels")
    vao(page, "https://www.facebook.com/reels/create")
    if not cho(lambda: page.locator("input[type=file]").count() > 0
               or co_chu(page, ["Thêm video", "Add video", "Tải video lên", "Upload video"]), 60):
        raise RuntimeError("trình tạo Reels không mở (không thấy ô thêm video)")
    buoc("chọn file video")
    o_file = page.locator("input[type=file]")
    chon = o_file.first
    for i in range(o_file.count()):
        if "video" in (o_file.nth(i).get_attribute("accept") or ""):
            chon = o_file.nth(i)
            break
    if o_file.count():
        chon.set_input_files(str(f))
    else:
        with page.expect_file_chooser(timeout=20000) as fc:
            bam(page, ("Thêm video", "Add video", "Tải video lên", "Upload video"))
        fc.value.set_files(str(f))
    buoc("chờ Facebook tải file")
    if not cho(lambda: tim_nut(page, ("Tiếp", "Next"), chon="cuoi") or "100%" in txt(page), 600, nhip=2):
        raise RuntimeError("quá 10 phút mà Facebook chưa tải xong file")
    o_mt = page.locator("[contenteditable=true]:visible")
    for i in range(1, 5):
        if o_mt.count():
            break
        buoc("bấm Tiếp (%d) để tới ô mô tả" % i)
        if not bam(page, ("Tiếp", "Next"), chon="cuoi"):
            page.wait_for_timeout(2000)
        page.wait_for_timeout(4000)
    if not o_mt.count():
        raise RuntimeError("không thấy ô mô tả sau khi tải xong")
    noi_dung = "\n\n".join(x for x in (a.tieu_de, a.mo_ta) if x)
    if noi_dung:
        buoc("điền mô tả")
        go_chu(page, o_mt.first, noi_dung)
    if a.trang:
        print("  tên '%s' %s trên trang tạo Reels" % (a.trang, "có" if co_chu(page, [a.trang]) else "không hiện"))
    NHAN_DANG = ("Đăng", "Publish", "Post")
    for i in range(1, 5):
        if tim_nut(page, NHAN_DANG, chon="cuoi"):
            break
        buoc("bấm Tiếp (%d) để tới nút Đăng" % i)
        bam(page, ("Tiếp", "Next"), chon="cuoi")
        page.wait_for_timeout(4000)
    if not tim_nut(page, NHAN_DANG, chon="cuoi"):
        raise RuntimeError("không thấy nút Đăng / Publish")
    if a.thu:
        anh = chup(page, "thu", "facebook")
        print("  [thử] DỪNG trước nút Đăng. Vai: %s. Ảnh: %s" % (ten, anh))
        return
    buoc("bấm Đăng (vai: %s)" % ten)
    bam(page, NHAN_DANG, chon="cuoi")
    DAU_HIEU = ["Đã đăng", "đang được xử lý", "Thước phim của bạn", "Your reel", "is being processed",
                "đã được chia sẻ", "has been shared", "Reel của bạn"]
    ok = cho(lambda: co_chu(page, DAU_HIEU) or "reels/create" not in page.url, 90)
    if not ok:
        raise RuntimeError("đã bấm Đăng nhưng không thấy Facebook xác nhận")
    page.wait_for_timeout(3000)
    link = None
    try:
        h = page.locator("a[href*='/reel/']").first
        if h.count():
            link = h.get_attribute("href")
            if link and link.startswith("/"):
                link = "https://www.facebook.com" + link
    except Exception:
        pass
    chup(page, "xong", "facebook")
    print("XONG Facebook Reels (vai: %s)." % ten)
    print("LINK:", link or "(Facebook chưa trả link ngay; xem ở tab Thước phim của Trang/nick sau vài phút)")


# ----------------------------------------------------------------------------------------- ZALO
JS_TIEU_DE = r"""(()=>{const e=document.querySelector('.header-title,.threadChat__title,[class*="header"] [class*="title"]');return e?e.innerText:''})()"""
JS_SO_TIN = r"""document.querySelectorAll('[id^="bb_msg_id"]').length"""
JS_O_NHAP = r"""(()=>{const e=document.querySelector('#richInput')||document.querySelector('#chatInput [contenteditable=true]');return e?e.innerText:null})()"""
JS_KET_QUA_TIM = r"""(ten)=>{
  const norm=s=>(s||'').replace(/\xa0/g,' ').replace(/\s+/g,' ').trim();
  const e=[...document.querySelectorAll('[class*="title__name"],[class*="truncate"]')]
    .filter(x=>norm(x.innerText)===norm(ten)&&x.getBoundingClientRect().width>0);
  if(!e.length) return null;
  const b=e[0].getBoundingClientRect();
  return {x:b.x+b.width/2,y:b.y+b.height/2,n:e.length};
}"""
JS_DIEU_KHIEN = r"""(re)=>{
  const R=new RegExp(re,'i');
  for(const e of document.querySelectorAll('[title],[aria-label],[data-translate-title],[data-id]')){
    const r=e.getBoundingClientRect(); if(r.width<=0||r.height<=0) continue;
    const t=[e.getAttribute('title'),e.getAttribute('aria-label'),e.getAttribute('data-translate-title'),e.getAttribute('data-id')].filter(Boolean).join(' ');
    if(R.test(t)){return {x:r.x+r.width/2,y:r.y+r.height/2,ten:t.slice(0,60)};}
  }
  return null;}"""
RE_ANH_VIDEO = r"(gửi hình ảnh|gui hinh anh|send photo|send image|send_photo|send_image|photo|image|hình ảnh)"
RE_TEP = r"(gửi file|gửi tệp|gui file|send file|send_file|đính kèm|attach)"
JS_DAN_CHU = r"""(t)=>{const e=document.querySelector('#richInput')||document.querySelector('#chatInput [contenteditable=true]');
  if(!e) return false; e.focus(); const d=new DataTransfer(); d.setData('text/plain',t);
  e.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true})); return true;}"""


def tieu_de_khung_chat(page):
    try:
        return chuan(page.evaluate(JS_TIEU_DE).split("\n")[0])
    except Exception:
        return ""


def mo_nhom_zalo(page, ten):
    o = page.locator("#contact-search-input").first
    o.click()
    page.keyboard.press(CHON_HET)
    page.keyboard.insert_text(ten)
    page.wait_for_timeout(3000)
    v = page.evaluate(JS_KET_QUA_TIM, ten)
    if not v:
        raise Dung("Không thấy kết quả tên ĐÚNG '%s' khi tìm trên Zalo. Gõ lại đúng từng chữ như trong danh sách trò chuyện." % ten)
    page.mouse.click(v["x"], v["y"])
    page.wait_for_timeout(4000)
    ten_khung = tieu_de_khung_chat(page)
    if ten_khung != chuan(ten):
        chup(page, "khung", "zalo")
        raise Dung("KHÔNG GỬI: khung chat đang mở tên '%s' chứ không phải '%s'." % (ten_khung, ten))
    # thoát ô tìm để danh sách trở lại bình thường
    try:
        o.click()
        page.keyboard.press(CHON_HET)
        page.keyboard.press("Backspace")
        page.keyboard.press("Escape")
    except Exception:
        pass
    page.wait_for_timeout(1500)
    return ten_khung


def gui_chu_zalo(page, noi_dung):
    if (page.evaluate(JS_O_NHAP) or "").strip():
        raise Dung("Ô nhập tin của khung chat đang có sẵn chữ, dừng để khỏi gửi lẫn. Xoá chữ đó rồi chạy lại.")
    page.evaluate(JS_DAN_CHU, noi_dung)
    page.wait_for_timeout(1500)
    da = [x.strip() for x in (page.evaluate(JS_O_NHAP) or "").replace("\xa0", " ").split("\n") if x.strip()]
    can = [x.strip() for x in noi_dung.split("\n") if x.strip()]
    if da != can:
        raise RuntimeError("chữ trong ô nhập khác chữ cần gửi (%d dòng so với %d dòng)" % (len(da), len(can)))
    page.keyboard.press("Enter")
    page.wait_for_timeout(3000)


def dang_zalo(page, a, f):
    if not a.nhom:
        raise Dung("Thiếu --nhom \"tên nhóm hoặc tên người\" trên Zalo.")
    yeu_cau_dang_nhap(page, "zalo")
    buoc("tìm và mở '%s'" % a.nhom)
    ten_khung = mo_nhom_zalo(page, a.nhom)
    print("  >>> Khung chat đang mở: %s" % ten_khung)
    so_truoc = page.evaluate(JS_SO_TIN)
    buoc("tìm nút đính kèm")
    o_file = page.locator("input[type=file]")
    dung_o = None
    for i in range(o_file.count()):
        acc = (o_file.nth(i).get_attribute("accept") or "").lower()
        if not acc or "video" in acc or "*" in acc:
            dung_o = o_file.nth(i)
            break
    nut = None
    if not dung_o:
        nut = page.evaluate(JS_DIEU_KHIEN, RE_ANH_VIDEO) or page.evaluate(JS_DIEU_KHIEN, RE_TEP)
        if not nut:
            raise RuntimeError("không thấy ô chọn file lẫn nút đính kèm trong khung chat")
        print("  nút đính kèm: %s" % nut.get("ten"))
    if a.thu:
        anh = chup(page, "thu", "zalo")
        print("  [thử] DỪNG TRƯỚC khi đính kèm (Zalo có thể gửi ngay khi chọn file). Khung chat: %s. %s. Ảnh: %s"
              % (ten_khung, "đã thấy ô input[type=file]" if dung_o else "đã thấy nút đính kèm", anh))
        return
    buoc("đính kèm video")
    if dung_o:
        dung_o.set_input_files(str(f))
    else:
        with page.expect_file_chooser(timeout=20000) as fc:
            page.mouse.click(nut["x"], nut["y"])
        fc.value.set_files(str(f))
    page.wait_for_timeout(2500)
    buoc("bấm Gửi (nếu Zalo hiện hộp xem trước)")
    cho(lambda: bam(page, ("Gửi", "Send", "Gửi ngay"),
                    sel="[role=dialog] button, [role=dialog] div[role=button], .modal button, [class*=modal] button, "
                        "[class*=popup] button, [class*=dialog] button, [class*=modal] div[class*=btn]"), 15)
    buoc("chờ video lên khung chat")
    if not cho(lambda: page.evaluate(JS_SO_TIN) > so_truoc, 240, nhip=2):
        chup(page, "khung", "zalo")
        raise RuntimeError("không thấy tin mới trong khung chat sau khi gửi video")
    page.wait_for_timeout(5000)
    noi_dung = "\n".join(x for x in (a.tieu_de, a.mo_ta) if x)
    if noi_dung:
        buoc("gửi lời kèm")
        gui_chu_zalo(page, noi_dung)
    chup(page, "xong", "zalo")
    print("XONG Zalo: đã gửi vào '%s'. Mở khung chat đó để xem video đã chạy được chưa." % ten_khung)


# ----------------------------------------------------------------------------------------- lệnh
def lenh_kiem_tra(a):
    ok = True
    print("Python:", sys.version.split()[0], "(cần 3.10+)" if sys.version_info >= (3, 10) else "  <- QUÁ CŨ")
    ok &= sys.version_info >= (3, 10)
    if sync_playwright:
        print("Playwright: có")
    else:
        print("Playwright: CHƯA CÀI. Cài:", CACH_CAI)
        ok = False
    for ten in ("ffmpeg", "ffprobe"):
        d = shutil.which(ten)
        print("%s: %s" % (ten, d or "CHƯA CÓ. Mac: brew install ffmpeg | Windows: tải ffmpeg-release-essentials.zip ở gyan.dev/ffmpeg/builds, giải nén, thêm thư mục bin vào PATH"))
        ok &= bool(d)
    try:
        import PIL
        print("Pillow: có")
    except ImportError:
        print("Pillow: CHƯA CÀI. Cài: pip install pillow")
        ok = False
    print("Hồ sơ đăng nhập lưu ở:", HO_SO)
    for n in NEN:
        print("  %s: %s" % (n, "đã có hồ sơ (chưa chắc còn đăng nhập)" if (HO_SO / n).exists() else "chưa đăng nhập lần nào"))
    return 0 if ok else 1


def lenh_dang_nhap(a):
    nen = a.nen_tang
    with sync_playwright() as p:
        ctx = None
        try:
            ctx, kieu = mo_trinh_duyet(p, nen, a.vi_tri)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            buoc("mở %s bằng %s" % (NEN[nen]["ten"], kieu))
            vao(page, NEN[nen]["url"])
            print("\n>>> HÃY TỰ ĐĂNG NHẬP trong cửa sổ vừa mở (gồm cả mã xác minh/QR nếu có).")
            print(">>> Máy không nhập mật khẩu hộ. Chờ tối đa %s." % ("%d phút" % (a.toi_da // 60) if a.toi_da >= 60 else "%d giây" % a.toi_da))
            if nen == "facebook":
                print(">>> Muốn đăng bằng một Trang: thêm cờ --giu, rồi tự chuyển sang Trang đó trong cửa sổ.")
            het = time.time() + a.toi_da
            thay = None
            while time.time() < het:
                if not ctx.pages:
                    print("Cửa sổ đã đóng.")
                    return 0 if thay else 1
                try:
                    pg = ctx.pages[-1]
                    if thay is None:
                        ok = (dang_nhap_youtube(pg, giay=1) if nen == "youtube" else KIEM_DANG_NHAP[nen](pg, giay=1))
                        if ok:
                            thay = time.time()
                            if a.giu:
                                print("Đã thấy đăng nhập. Phiên đã lưu. Xong việc của bạn thì ĐÓNG cửa sổ trình duyệt.")
                            else:
                                print("Đã thấy đăng nhập. Chờ %d giây cho phiên được lưu rồi tự đóng." % a.cho_luu)
                    elif not a.giu and time.time() - thay > a.cho_luu:
                        print("ĐÃ LƯU phiên đăng nhập %s." % NEN[nen]["ten"])
                        return 0
                except Exception:
                    pass
                time.sleep(2)
            print("Hết thời gian chờ (%d giây) mà chưa thấy đăng nhập xong." % a.toi_da)
            return 1 if thay is None else 0
        except Dung as e:
            print("LỖI:", e)
            return 1
        finally:
            try:
                if ctx:
                    ctx.close()
            except Exception:
                pass


def lenh_dang(a):
    nen = a.lenh
    if not sync_playwright:
        print("Chưa cài Playwright. Cài:", CACH_CAI)
        return 1
    try:
        f = kiem_file(a.file)
    except Dung as e:
        print("LỖI:", e)
        return 1
    ham = {"youtube": dang_youtube, "facebook": dang_facebook, "zalo": dang_zalo}[nen]
    with sync_playwright() as p:
        ctx = None
        page = None
        try:
            # Kiểm đăng nhập bằng trình duyệt ẨN trước: chưa đăng nhập thì dừng luôn, không bật cửa sổ nào lên màn hình.
            buoc("kiểm đăng nhập %s (trình duyệt ẩn, chưa hiện cửa sổ)" % NEN[nen]["ten"])
            try:
                ctx, kieu = mo_trinh_duyet(p, nen, None, an=True)
                pg_an = ctx.pages[0] if ctx.pages else ctx.new_page()
                pg_an.set_default_timeout(30000)
                yeu_cau_dang_nhap(pg_an, nen)
            finally:
                try:
                    if ctx:
                        ctx.close()
                except Exception:
                    pass
                ctx = None
            buoc("mở trình duyệt")
            ctx, kieu = mo_trinh_duyet(p, nen, a.vi_tri)
            print("  dùng %s" % kieu)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.set_default_timeout(30000)
            ham(page, a, f)
            return 0
        except Dung as e:
            anh = chup(page, "loi", nen) if page else None
            print("\nDỪNG Ở BƯỚC: %s\n  %s%s" % (Tien.buoc, str(e).replace("\n", "\n  "), "\n  Ảnh: %s" % anh if anh else ""))
            return 1
        except ChuaDangNhap as e:
            anh = chup(page, "loi", nen) if page else None
            print("\nCHƯA ĐĂNG NHẬP (dừng ở bước: %s)\n  %s%s" % (Tien.buoc, e, "\n  Ảnh: %s" % anh if anh else ""))
            print("  DÀNH CHO TRỢ LÝ AI: dừng ở đây và báo người dùng. KHÔNG đăng nhập hộ, KHÔNG hỏi mật khẩu, KHÔNG đọc thư mục hồ sơ. "
                  "Hỏi người dùng có muốn mở cửa sổ để TỰ đăng nhập không; CHƯA được đồng ý thì KHÔNG chạy dang-nhap.")
            return 2
        except Exception as e:
            anh = chup(page, "loi", nen) if page else None
            print("\nLỖI Ở BƯỚC: %s\n  %s\n  Ảnh màn hình: %s" % (Tien.buoc, str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__, anh or "(không chụp được)"))
            return 1
        finally:
            try:
                if ctx:
                    ctx.close()
            except Exception:
                pass


def main():
    ap = argparse.ArgumentParser(description="Đăng video dọc lên YouTube Shorts, Facebook Reels, Zalo.")
    sub = ap.add_subparsers(dest="lenh", required=True)
    sub.add_parser("kiem-tra", help="kiểm máy đã đủ đồ chưa")
    dn = sub.add_parser("dang-nhap", help="mở cửa sổ để tự đăng nhập một lần")
    dn.add_argument("nen_tang", choices=list(NEN))
    dn.add_argument("--giu", action="store_true", help="giữ cửa sổ mở tới khi bạn tự đóng (để chuyển sang Trang Facebook)")
    dn.add_argument("--cho-luu", type=int, default=20, help="số giây chờ lưu phiên sau khi đăng nhập xong (mặc định 20)")
    dn.add_argument("--toi-da", type=int, default=900, help="số giây tối đa chờ bạn đăng nhập (mặc định 900)")
    dn.add_argument("--vi-tri", help='vị trí cửa sổ, viết liền dấu bằng: --vi-tri=-4000,0 (đẩy sang màn hình phụ)')
    for ten, mt in (("youtube", "YouTube Shorts"), ("facebook", "Facebook Reels"), ("zalo", "Zalo")):
        s = sub.add_parser(ten, help="đăng lên " + mt)
        s.add_argument("file", help="file .mp4 dọc")
        s.add_argument("--tieu-de", default="")
        s.add_argument("--mo-ta", default="")
        s.add_argument("--thu", action="store_true", help="đi hết các bước, dừng trước nút đăng cuối")
        s.add_argument("--vi-tri", help='vị trí cửa sổ, viết liền dấu bằng: --vi-tri=-4000,0')
        if ten == "youtube":
            s.add_argument("--cong-khai", action="store_true", help="đăng Công khai (mặc định là Riêng tư)")
        if ten == "facebook":
            s.add_argument("--trang", default="", help="tên Trang/nick CẦN đăng; máy đối chiếu trước khi bấm Đăng")
        if ten == "zalo":
            s.add_argument("--nhom", "--nguoi", dest="nhom", default="", help="tên nhóm hoặc tên người nhận, gõ đúng từng chữ")
    a = ap.parse_args()
    if a.lenh == "kiem-tra":
        return lenh_kiem_tra(a)
    if not sync_playwright:
        print("Chưa cài Playwright. Cài:", CACH_CAI)
        return 1
    if a.lenh == "dang-nhap":
        return lenh_dang_nhap(a)
    return lenh_dang(a)


if __name__ == "__main__":
    sys.exit(main())
