# -*- coding: utf-8 -*-
"""Start a project (VN: khoi-tao.py, EN: init.py): make the folders and check the machine (Python, ffmpeg, Pillow, font)."""
import argparse
import sys
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, S, D, PROJECT_DIRS, exe, tim_font


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--du-an", "--project", dest="du_an")
    args = ap.parse_args()
    du_an = chung.du_an_tu_dong(args.du_an)
    D(du_an, "clip-goc").mkdir(parents=True, exist_ok=True)
    print(_("Dự án: %s", "Project: %s") % du_an)
    for t in PROJECT_DIRS:
        if t in ("tam",):
            continue
        print("  %s/" % D(du_an, t).name)
    ok = True
    print(_("Kiểm máy:", "Machine check:"))
    print("  Python %d.%d %s" % (sys.version_info[0], sys.version_info[1], "OK" if sys.version_info >= (3, 10) else _("CẦN 3.10 TRỞ LÊN", "NEEDS 3.10+")))
    ok &= sys.version_info >= (3, 10)
    for t in ("ffmpeg", "ffprobe"):
        try:
            print("  %s OK (%s)" % (t, exe(t)))
        except Exception as e:
            print("  %s %s" % (t, _("THIẾU", "MISSING")))
            ok = False
    try:
        import PIL
        print("  Pillow %s OK" % PIL.__version__)
    except Exception:
        print("  Pillow %s" % _("THIẾU: dán lại dòng cài một dòng (README.md, mục Cài đặt)", "MISSING: paste the one-line install command again (README.md, Install)"))
        ok = False
    try:
        print("  %s OK (%s)" % (_("Font", "Font"), Path(tim_font("Bold")).name))
    except Exception:
        ok = False
    rules = du_an / ("my-rules.md" if chung.LANG == "en" else "luat-cua-toi.md")
    if not rules.exists():
        rules.write_text(_("# Luật của tôi (mỗi dòng một luật, có ngày)\n", "# My rules (one rule per line, dated)\n"), encoding="utf-8")
    print(_("Chép clip/ảnh của bạn vào %s/ rồi chạy %s.", "Copy your clips/photos into %s/ then run %s.") % (D(du_an, "clip-goc").name, S("scan")))
    print(_("KẾT QUẢ: ", "RESULT: ") + (_("máy sẵn sàng", "machine ready") if ok else _("còn thiếu, xem ở trên", "something is missing, see above")))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    chung.run(main)
