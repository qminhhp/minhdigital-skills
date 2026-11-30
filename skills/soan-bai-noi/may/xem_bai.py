# -*- coding: utf-8 -*-
"""Xuất kịch bản (noidung.py) thành MỘT trang HTML để đọc và in.
Mỗi phần: phút, số từ, kỹ thuật, lời. Câu học thuộc in đậm; chỉ dẫn sân khấu in nghiêng; chỗ để trống tô vàng.

  python3 xem_bai.py <noidung.py> [--ra bai-noi.html]

Chỉ cần Python 3.10+ chuẩn (không cài thêm gì), chạy được trên Windows, Mac, Linux.
Không --ra thì file HTML nằm cạnh file kịch bản, tên bai-noi.html. Mở bằng cách bấm đúp file đó."""
import sys
sys.dont_write_bytecode = True   # đặt trước mọi import: không để lại __pycache__
import argparse, html, importlib.util, re
from pathlib import Path
for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except Exception:
        pass

WPM = 140  # nhịp nói tiếng Việt, cùng với cham_bai.py


def nap(p):
    spec = importlib.util.spec_from_file_location("noidung_xem", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def so_tu(s):
    return len(re.findall(r"\w+", s))


def esc(s):
    return html.escape(s, quote=False)


def tieu_de_slide(m):
    return {k: c for s in m.SECTIONS for (k, c, _) in s.get("slides", [])}


def stage_html(text, chu):
    """Chỉ dẫn sân khấu: thoát ký tự HTML, đổi {s:key} thành nhãn Slide."""
    t = esc(text)
    return re.sub(r"\{s:(\w+)\}", lambda mo: '<span class="sl">Slide: %s</span>' % esc(chu.get(mo.group(1), mo.group(1))), t)


def khoi_html(b, chu):
    loai = b[0]
    if loai == "say":
        kieu, text = b[1], b[2]
        if kieu == "hoc":
            return '<p class="hoc"><strong>%s</strong></p>' % esc(text)
        return '<p class="y">%s</p>' % esc(text)
    if loai == "stage":
        return '<p class="stage"><em>%s</em></p>' % stage_html(b[1], chu)
    if loai == "fill":
        return '<p class="fill"><b>Người nói tự điền.</b> %s</p>' % esc(b[1])
    if loai == "game":
        con = "".join(khoi_html(x, chu) for x in b[2])
        return '<div class="game"><h4>Hoạt động: %s</h4>%s</div>' % (esc(b[1]), con)
    if loai == "note":
        return '<p class="note">%s</p>' % esc(b[1])
    return '<p>%s</p>' % esc(" ".join(str(x) for x in b))


def dem_tu_noi(blocks):
    n = 0
    for b in blocks:
        if b[0] == "say":
            n += so_tu(b[2])
        elif b[0] == "game":
            n += dem_tu_noi(b[2])
    return n


CSS = """
:root{--nen:#fbfaf7;--chu:#1f2328;--nhat:#6a737d;--vien:#e3dfd6;--vang:#fff3c4;--xanh:#1d5fa8}
@media (prefers-color-scheme:dark){:root{--nen:#16181b;--chu:#e8e6e1;--nhat:#9aa1a9;--vien:#33373c;--vang:#4a4020;--xanh:#7db4ee}}
*{box-sizing:border-box}
body{margin:0;background:var(--nen);color:var(--chu);font:18px/1.7 "Noto Sans","Segoe UI",system-ui,-apple-system,sans-serif}
main{max-width:760px;margin:0 auto;padding:24px 16px 80px}
h1{font-size:26px;line-height:1.3;margin:0 0 4px}
.tong{color:var(--nhat);margin:0 0 24px;font-size:15px}
section{border-top:2px solid var(--vien);padding-top:18px;margin-top:28px}
h2{font-size:21px;margin:0 0 6px;line-height:1.35}
.so{color:var(--nhat);font-size:14px;margin:0 0 10px}
.tech{background:rgba(127,127,127,.1);border-radius:8px;padding:8px 14px 8px 30px;margin:0 0 14px;font-size:15px}
.tech li{margin:2px 0}
.tech b{color:var(--xanh)}
p{margin:0 0 12px}
.hoc{border-left:4px solid var(--xanh);padding-left:12px}
.stage{color:var(--nhat);font-size:16px}
.fill{background:var(--vang);border-radius:8px;padding:10px 14px;font-size:16px}
.game{border:1px dashed var(--nhat);border-radius:8px;padding:6px 14px;margin:0 0 14px}
.game h4{margin:6px 0 8px;font-size:16px}
.note{color:var(--nhat)}
.sl{display:inline-block;background:var(--xanh);color:#fff;border-radius:4px;padding:0 6px;font-size:13px;font-style:normal}
.slides{font-size:14px;color:var(--nhat);margin:0 0 12px}
@media print{body{font-size:12pt}section{page-break-inside:auto}}
"""


def main():
    ap = argparse.ArgumentParser(description="Xuất kịch bản noidung.py thành một trang HTML")
    ap.add_argument("file", help="file kịch bản noidung.py")
    ap.add_argument("--ra", default=None, help="đường dẫn file HTML (mặc định: bai-noi.html cạnh kịch bản)")
    a = ap.parse_args()

    nguon = Path(a.file).resolve()
    m = nap(str(nguon))
    chu = tieu_de_slide(m)
    ra = Path(a.ra).resolve() if a.ra else nguon.with_name("bai-noi.html")

    ds = list(m.SECTIONS)
    slack = getattr(m, "SLACK", None)
    tong_tu = tong_phut = 0.0
    phan = []
    for s in ds:
        w = dem_tu_noi(s["blocks"])
        ph = w / WPM + s.get("extra", 0)
        tong_tu += w
        tong_phut += ph
        kt = "".join("<li>%s</li>" % esc(t) for t in s.get("techs", []))
        sl = ""
        if s.get("slides"):
            sl = '<p class="slides">Slide: ' + " · ".join(esc(c) for (_, c, _) in s["slides"]) + "</p>"
        phan.append(
            "<section><h2>%s</h2><p class=\"so\">Phút %g–%g · ước %.1f phút · %d từ nói%s</p>%s%s%s</section>"
            % (
                esc(s["title"]), s["t0"], s["t1"], ph, w,
                (" + %g phút %s" % (s["extra"], esc(s.get("extra_note", "dừng, tương tác")))) if s.get("extra") else "",
                ('<ul class="tech">%s</ul>' % kt) if kt else "",
                sl,
                "".join(khoi_html(b, chu) for b in s["blocks"]),
            )
        )
    if slack:
        phan.append(
            "<section><h2>%s</h2><p class=\"so\">Phút %g–%g · dự phòng</p>%s</section>"
            % (esc(slack["title"]), slack["t0"], slack["t1"], "".join(khoi_html(b, chu) for b in slack["blocks"]))
        )

    trang = (
        '<!doctype html><html lang="vi"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Bài nói</title><style>%s</style></head><body><main>"
        "<h1>Bài nói</h1><p class=\"tong\">%d phần · %d từ nói · ước %.0f phút (nhịp %d từ/phút, đã cộng thời gian dừng và tương tác). "
        "Chữ <strong>đậm</strong> là câu học thuộc; chữ <em>nghiêng</em> là chỉ dẫn sân khấu; ô vàng là chỗ người nói tự điền.</p>%s"
        "</main></body></html>"
    ) % (CSS, len(ds), tong_tu, tong_phut, WPM, "".join(phan))
    ra.write_text(trang, encoding="utf-8")
    print("Đã xuất: %s" % ra)
    print("%d phần, %d từ nói, ước %.0f phút." % (len(ds), tong_tu, tong_phut))


if __name__ == "__main__":
    main()
