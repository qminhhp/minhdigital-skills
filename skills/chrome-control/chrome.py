# -*- coding: utf-8 -*-
"""Lái Chrome ĐANG SỐNG của người dùng qua Apple Event.

Vì sao không dùng cổng gỡ lỗi từ xa: Chrome từ bản 136 cấm --remote-debugging-port trên hồ sơ
mặc định. Muốn dùng nó phải nhân bản cả hồ sơ (1,8 GB) sang thư mục khác. Apple Event
nói thẳng với cửa sổ người dùng đang đăng nhập — không đụng hồ sơ, không cần cookie.

Điều kiện bắt buộc: Chrome bật View › Developer › Allow JavaScript from Apple Events.

CHỈ CHẠY TRÊN MAC (dùng osascript). Cần Python 3.8 trở lên, không cần cài thư viện nào.

Dùng:
    import sys; sys.path.insert(0, "<thư mục chứa chrome.py>")
    from chrome import Tab
    t = Tab.mo("https://www.capcut.com/")     # mở tab mới, giữ id
    t.js("document.title")
    t.go_vao("textarea", "câu lệnh tiếng Việt có dấu")
    t.cho_den("document.querySelectorAll('video').length", lambda v: v and int(v)>0, 300)
"""
import os
import subprocess
import time

TAM = os.path.join(os.environ.get("TMPDIR", "/tmp"), "chrome_lai")
os.makedirs(TAM, exist_ok=True)


def _osa(script, cho=90):
    r = subprocess.run(["osascript", "-"], input=script, capture_output=True,
                       text=True, timeout=cho)
    if r.returncode:
        raise RuntimeError("osascript: " + r.stderr.strip()[:300])
    return r.stdout.rstrip("\n")


def _bat_chrome():
    """Chrome tắt hẳn thì `tell application` trả -600 và mọi lệnh sau trượt."""
    if subprocess.run(["pgrep", "-x", "Google Chrome"],
                      capture_output=True).returncode != 0:
        subprocess.run(["open", "-a", "Google Chrome"], capture_output=True)
        time.sleep(8)


class Tab:
    """Một tab, gọi theo id — KHÔNG gọi theo chuỗi URL.

    Gọi theo URL là chui nhầm vào tab người dùng đang mở. id không đổi khi trang
    chuyển hướng, nên bám được suốt phiên.
    """

    def __init__(self, tab_id):
        # Bẫy: id tab lớn (9 chữ số) bị AppleScript in ra dạng khoa học
        # `9.89115225E+8` rồi báo "Chỉ mục không hợp lệ (-1719)". Ép về số nguyên.
        self.id = str(int(float(str(tab_id).replace(",", "."))))

    # ── mở / tìm ────────────────────────────────────────────────────────────
    @classmethod
    def mo(cls, url, cho_giay=6):
        """Mở tab MỚI. Không mượn tab có sẵn của người dùng."""
        _bat_chrome()
        for lan in range(5):
            try:
                r = _osa('tell application "Google Chrome"\n'
                         'activate\n'
                         'if (count of windows) = 0 then make new window\n'
                         'set t to make new tab at end of tabs of front window '
                         'with properties {URL:"%s"}\n'
                         'return id of t\nend tell' % url)
                if r.strip().isdigit():
                    time.sleep(cho_giay)
                    return cls(r.strip())
            except Exception:
                pass
            time.sleep(8)
            subprocess.run(["open", "-a", "Google Chrome"], capture_output=True)
            time.sleep(6)
        raise RuntimeError("khong mo duoc tab: " + url)

    @classmethod
    def tim(cls, chuoi_url):
        """Tìm tab NGƯỜI DÙNG đang mở sẵn theo chuỗi URL. Chỉ dùng khi cần bám
        vào phiên đăng nhập có sẵn; sau đó giữ id, đừng tìm lại theo URL nữa."""
        _bat_chrome()
        r = _osa('tell application "Google Chrome"\n'
                 'repeat with w in windows\n'
                 'repeat with t in tabs of w\n'
                 'if (URL of t) contains "%s" then return id of t\n'
                 'end repeat\nend repeat\nend tell\nreturn ""' % chuoi_url)
        return cls(r.strip()) if r.strip().isdigit() else None

    def con_song(self):
        try:
            _osa('tell application "Google Chrome" to get URL of '
                 '(first tab of window 1 whose id is %s)' % self.id)
            return True
        except Exception:
            return False

    # ── chạy JS ─────────────────────────────────────────────────────────────
    def js(self, code, cho=90):
        """JS đi qua FILE, không nhét thẳng vào osascript.

        Nhét thẳng phải thoát dấu nháy hai tầng (shell + AppleScript) và hỏng
        ngay khi nội dung có tiếng Việt.
        """
        f = os.path.join(TAM, "js_%s.js" % self.id)
        open(f, "w", encoding="utf-8").write(code)
        # `whose id is N` bắt AppleScript ép số sang thực rồi in ra dạng khoa
        # học (9.89115225E+8) -> lỗi -1719. Duyệt tay và so id DẠNG CHỮ.
        return _osa('set js to read POSIX file "%s" as «class utf8»\n'
                    'tell application "Google Chrome"\n'
                    'repeat with w in windows\n'
                    'repeat with t in tabs of w\n'
                    'if ((id of t) as text) is "%s" then\n'
                    'return execute t javascript js\n'
                    'end if\n'
                    'end repeat\n'
                    'end repeat\n'
                    'end tell\n'
                    'return "KHONG THAY TAB"' % (f, self.id), cho=cho)

    def url(self, dat=None):
        if dat is None:
            return _osa('tell application "Google Chrome"\n'
                        'repeat with w in windows\n repeat with t in tabs of w\n'
                        'if ((id of t) as text) is "%s" then return URL of t\n'
                        'end repeat\n end repeat\nend tell' % self.id)
        _osa('tell application "Google Chrome"\n'
             'repeat with w in windows\n repeat with t in tabs of w\n'
             'if ((id of t) as text) is "%s" then set URL of t to "%s"\n'
             'end repeat\n end repeat\nend tell' % (self.id, dat))
        return dat

    def hien_len(self):
        """Đưa tab ra trước. Cần khi trang hoãn việc lúc chạy nền.

        Bẫy: viết `first window whose id of tabs contains N` là
        cú pháp sai — AppleScript không lỗi ngay mà TREO, kéo cả tiến trình chết
        im, nhật ký rỗng. Phải duyệt tay từng cửa sổ từng tab.
        """
        _osa('tell application "Google Chrome"\n'
             'activate\n'
             'repeat with w in windows\n'
             'set i to 0\n'
             'repeat with t in tabs of w\n'
             'set i to i + 1\n'
             'if (id of t) is %s then\n'
             'set active tab index of w to i\n'
             'set index of w to 1\n'
             'return "OK"\n'
             'end if\n'
             'end repeat\n'
             'end repeat\n'
             'end tell\nreturn "KHONG THAY"' % self.id, cho=20)

    # ── gõ chữ ──────────────────────────────────────────────────────────────
    def go_vao(self, chon, chu):
        """Gõ chữ vào ô nhập. Phải focus rồi execCommand insertText — gán
        .value thẳng thì React không nhận, nút gửi vẫn mờ."""
        import json as _j
        return self.js(
            "var el=document.querySelector(%s);"
            "if(!el)'KHONG_THAY_O';else{el.focus();"
            "document.execCommand('insertText',false,%s);'OK'}"
            % (_j.dumps(chon), _j.dumps(chu)))

    def bam(self, chon):
        import json as _j
        return self.js("var e=document.querySelector(%s);"
                       "if(!e)'KHONG_THAY';else{e.click();'OK'}" % _j.dumps(chon))

    # ── chờ ─────────────────────────────────────────────────────────────────
    def cho_den(self, code, hop, giay, nhip=1.5):
        """Chờ tới khi JS trả về giá trị thoả `hop`. Trả None nếu hết giờ.

        Mốc XONG phải là dấu hiệu DỨT KHOÁT trong DOM (nút hiện ra, thuộc tính
        đổi), KHÔNG phải "nhìn thấy kết quả rồi" — nhiều trang cho xem bản thô
        rồi còn chạy tiếp.
        """
        het = time.time() + giay
        while time.time() < het:
            try:
                v = self.js(code)
            except Exception:
                v = ""
            if hop(v):
                return v
            time.sleep(nhip)
        return None

    # ── tải tệp về ──────────────────────────────────────────────────────────
    def tai_ve(self, url_tep, ra, cho=180):
        """Tải tệp CÙNG NGUỒN cần cookie, bằng cách fetch TRONG TRANG rồi đọc
        data URL ra. curl ngoài không có cookie. Thẻ <a download> thì bật hộp
        thoại 'lưu ở đâu' chặn cả máy.
        """
        import base64
        import json as _j
        d = self.js(
            "(async()=>{try{const r=await fetch(%s);const b=await r.blob();"
            "return await new Promise(k=>{const f=new FileReader();"
            "f.onload=()=>k(f.result);f.readAsDataURL(b)})}"
            "catch(e){return 'LOI:'+e}})()" % _j.dumps(url_tep), cho=cho)
        if not d or not d.startswith("data:"):
            return None
        open(ra, "wb").write(base64.b64decode(d.split(",", 1)[1]))
        return ra
