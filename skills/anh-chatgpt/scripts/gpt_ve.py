#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vẽ ảnh bằng ChatGPT (chatgpt.com) qua Playwright, dùng MỘT hồ sơ Chrome riêng đã đăng nhập sẵn.

Cần: Python 3.10+, `pip install playwright`, và Google Chrome đã cài (dùng channel="chrome").
Chạy:
    python3 gpt_ve.py --dang-nhap                      # lần đầu: mở cửa sổ để bạn tự đăng nhập
    python3 gpt_ve.py <danh-sach.json> <thu-muc-ra>    # vẽ hàng loạt

danh-sach.json: [{"ten": "bia-01", "lenh": "Generate an image: ...", "anh": "tham-chieu.jpg (tuỳ chọn)", "so_ban": 1}]
Kết quả: <thu-muc-ra>/<ten>-gpt-<k>.png (khi ChatGPT trả 2 ảnh "so đôi" thì ảnh thứ hai có đuôi -b).
Ảnh đã có trong thư mục ra thì bỏ qua — muốn vẽ lại thì xoá file cũ trước.

Biến môi trường:
    CHATGPT_HO_SO   thư mục hồ sơ Chrome dành riêng cho ChatGPT (mặc định ~/.chatgpt-ho-so)
    GPT_HEADLESS=1  chạy không cửa sổ (nên thử 1 ảnh trước; thấy đăng xuất hay Cloudflare thì dừng)
Mã thoát 2 = chưa đăng nhập / trang không lên / hết lượt trong ngày: dừng cả loạt.
"""
import base64
import json
import os
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import time

from playwright.sync_api import sync_playwright

HO_SO = os.environ.get("CHATGPT_HO_SO", os.path.expanduser("~/.chatgpt-ho-so"))
CO_ANH_KEM = "(()=>!!document.querySelector('form img, [data-testid*=attachment] img, div[class*=attachment] img'))()"

# Bộ dò trạng thái trang. Giao diện ChatGPT hay đổi: ảnh sinh ra là <img src="blob:...">,
# đang vẽ = testid image-gen-loading-game-board, xong = generated-image-gallery.
# Nếu một ngày script không nhận ra ảnh, mở DevTools xem lại tên các testid này.
DO = r"""(()=>{
 const loading = !!document.querySelector('[data-testid="image-gen-loading-game-board"]');
 const gallery = !!document.querySelector('[data-testid="generated-image-gallery"]');
 const im = [...document.images].filter(i => i.src.startsWith('blob:') && (i.naturalWidth>200 || !i.complete));
 const body = document.body.innerText;
 const hong=/Image generation failed|may violate our guardrails|generation failed/i.test(body);
 const qn=/Too many requests|making requests too quickly/i.test(body);
 const tam=/Something went wrong|please contact us through our help center/i.test(body);
 const het=/out of image creations|Upgrade your plan to continue|hết lượt tạo hình ảnh|đợi thêm lượt/i.test(body);
 return JSON.stringify({loading, gallery, nanh: im.length, hong, qn, tam, het});
})()"""

LIET = r"""(()=>{
 const im=[...document.images].filter(i => i.src.startsWith('blob:') && (i.naturalWidth>200 || !i.complete));
 const ds=[...new Set(im.map(i=>i.src))];
 window.__ds=ds;
 return JSON.stringify(ds.map(s=>{const e=im.find(i=>i.src===s);
   return e.naturalWidth+'x'+e.naturalHeight}));
})()"""

# Lấy file: ảnh cần cookie nên curl ngoài không tải được. fetch TRONG TRANG -> data URL -> đọc ra.
XIN = """(()=>{window.__anh='dang';
 fetch(window.__ds[%d],{credentials:'include'}).then(r=>r.blob())
  .then(b=>new Promise(res=>{const f=new FileReader();f.onload=()=>res(f.result);
                             f.readAsDataURL(b)}))
  .then(d=>{window.__anh=d}).catch(e=>{window.__anh='LOI:'+e});
 return 'DA_XIN'})()"""

# ChatGPT thỉnh thoảng bật cuộc "so đôi" (Image 1 / Image 2 / Skip). Máy KHÔNG chọn hộ:
# lấy cả hai ảnh, rồi bấm Skip cho ô sau khỏi vướng.
BO_QUA = ("(()=>{const b=[...document.querySelectorAll('button')]"
          ".find(x=>(x.innerText||'').trim()==='Skip');"
          "if(b){b.click();return 'SKIP'}return ''})()")

CHROME_ARGS = ["--no-first-run", "--no-default-browser-check", "--disable-blink-features=AutomationControlled"]


def ve(page, lenh, anh=None):
    """Gửi một câu lệnh, chờ vẽ xong, trả (mã_kết_quả, [bytes ảnh])."""
    page.goto("https://chatgpt.com/", wait_until="domcontentloaded", timeout=90000)
    for _ in range(40):
        # ô nhập có thể là <textarea id=prompt-textarea> hoặc <div contenteditable>
        if page.locator('#prompt-textarea, div[contenteditable="true"]').count():
            break
        page.wait_for_timeout(1000)
    else:
        return "trang_khong_len", []
    if "/auth/" in page.url or page.locator("[data-testid=login-button]").count():
        return "chua_dang_nhap", []
    page.wait_for_timeout(1000)
    if anh:
        page.locator("input[type=file]").first.set_input_files(anh)
        for _ in range(60):
            if page.evaluate(CO_ANH_KEM):
                break
            page.wait_for_timeout(1000)
        else:
            return "anh_kem_khong_hien", []
        page.wait_for_timeout(2500)
    page.locator('#prompt-textarea, div[contenteditable="true"]').first.click()
    page.keyboard.insert_text(lenh)
    page.wait_for_timeout(800)
    for _ in range(20):
        b = page.locator('[data-testid="send-button"], button[aria-label="Gửi"], button[aria-label="Send"]')
        if b.count() and b.first.is_enabled():
            b.first.click()
            break
        page.wait_for_timeout(700)
    else:
        return "khong_nut_gui", []
    t0 = time.time()
    moc = [time.time(), ""]
    while time.time() - t0 < 900:
        page.wait_for_timeout(4000)
        try:
            d = json.loads(page.evaluate(DO))
        except Exception:
            continue
        dau = f"{d.get('nanh')}|{d.get('loading')}|{d.get('gallery')}"
        if dau != moc[1]:
            moc = [time.time(), dau]
        elif time.time() - moc[0] > 180:
            return "treo", []          # đứng im 3 phút
        for k in ("het", "tam", "qn", "hong"):
            if d.get(k):
                return "hong:" + k, []
        # ảnh đính kèm cũng hiện thành 1 blob ảnh: có đính kèm thì phải chờ >= 2 tấm
        if d["nanh"] >= (2 if anh else 1) and d["gallery"] and not d["loading"]:
            break
    else:
        return "khong_ra_anh", []
    cos = json.loads(page.evaluate(LIET))
    ra = []
    for i in range(1 if anh else 0, len(cos)):     # bỏ tấm đính kèm đứng đầu danh sách
        page.evaluate(XIN % i)
        dd = ""
        for _ in range(60):
            dd = page.evaluate("()=>window.__anh||''")
            if dd.startswith("data:") or dd.startswith("LOI"):
                break
            page.wait_for_timeout(1000)
        if dd.startswith("data:"):
            ra.append(base64.b64decode(dd.split(",", 1)[1]))
    try:
        page.evaluate(BO_QUA)
    except Exception:
        pass
    return ("ok" if ra else "tai_hong"), ra


def mo_trinh_duyet(p, co_cua_so, ngoai_man_hinh=True):
    an = (os.environ.get("GPT_HEADLESS") == "1") and not co_cua_so
    them = {}
    if an:
        # giả UA Chrome thường (bỏ chữ HeadlessChrome) để ChatGPT không coi là thiết bị mới
        them = {"user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36", "locale": "vi-VN"}
    args = list(CHROME_ARGS)
    if ngoai_man_hinh and not co_cua_so:
        args.append("--window-position=-4000,0")     # cửa sổ nằm ngoài màn hình, không làm phiền
    if co_cua_so:
        args.append("--start-maximized")
    ctx = p.chromium.launch_persistent_context(
        HO_SO, channel="chrome", headless=an,
        viewport=None if co_cua_so else {"width": 1280, "height": 1000},
        args=args, ignore_default_args=["--enable-automation"], **them)
    ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined});window.focus=function(){};")
    return ctx


def dang_nhap():
    """Mở cửa sổ thật để bạn tự đăng nhập (kể cả mã xác thực hai lớp). Xong thì quay lại terminal, bấm Enter."""
    os.makedirs(HO_SO, exist_ok=True)
    with sync_playwright() as p:
        ctx = mo_trinh_duyet(p, co_cua_so=True)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://chatgpt.com/")
        input("Đăng nhập ChatGPT trong cửa sổ vừa mở, thấy khung chat thì quay lại đây và bấm Enter... ")
        ctx.close()
    print("Đã lưu phiên vào", HO_SO)


def main():
    ds = json.load(open(sys.argv[1], encoding="utf-8-sig"))
    thu_muc = sys.argv[2]
    os.makedirs(thu_muc, exist_ok=True)
    with sync_playwright() as p:
        ctx = mo_trinh_duyet(p, co_cua_so=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        for m in ds:
            for k in range(1, m.get("so_ban", 1) + 1):
                dich = f"{thu_muc}/{m['ten']}-gpt-{k}"
                if any(f.startswith(os.path.basename(dich)) for f in os.listdir(thu_muc)):
                    print("bỏ qua", dich)
                    continue
                t0 = time.time()
                kq, anh = ve(page, m["lenh"], m.get("anh"))
                for i, dat in enumerate(anh):
                    open(f"{dich}{'' if i == 0 else '-' + chr(98 + i - 1)}.png", "wb").write(dat)
                print(m["ten"], k, kq, len(anh), f"{time.time()-t0:.0f}s", flush=True)
                if kq in ("chua_dang_nhap", "trang_khong_len") or kq.startswith("hong:het"):
                    ctx.close()
                    sys.exit(2)
        ctx.close()


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--dang-nhap":
        dang_nhap()
    elif len(sys.argv) >= 3:
        main()
    else:
        print(__doc__)
        sys.exit(1)
