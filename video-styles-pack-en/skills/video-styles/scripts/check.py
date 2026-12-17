# -*- coding: utf-8 -*-
"""check.py - kiểm máy có đủ đồ để chạy bộ skill này chưa, thiếu gì thì in cách cài. / Check what is missing and print how to install it.
Không cài gì cả, không sửa gì cả. / Installs nothing, changes nothing.
"""
import importlib
import os
import platform
import subprocess
import sys

import chung
from chung import _

MAC = sys.platform == "darwin"


def dong(ok, ten, chi_tiet="", cach=""):
    print("  [%s] %-22s %s" % ("OK " if ok else "THIẾU" if chung.LANG == "vi" else "MISS", ten, chi_tiet))
    if not ok and cach:
        for l in cach.splitlines():
            print("        -> " + l)
    return ok


def main():
    print(_("Máy: %s %s, Python %s", "Machine: %s %s, Python %s") % (platform.system(), platform.machine(), platform.python_version()))
    bad = 0
    pv = sys.version_info >= (3, 9)
    bad += not dong(pv, "Python >= 3.9", platform.python_version(), _("Cài Python 3.10+ từ python.org (Windows) hoặc `brew install python` (Mac).", "Install Python 3.10+ from python.org (Windows) or `brew install python` (Mac)."))
    if chung.WIN:
        pip = _("Mở PowerShell, chạy từng dòng: `py -3 -m venv $HOME\\.video-3d\\venv` rồi `$HOME\\.video-3d\\venv\\Scripts\\python.exe -m pip install pillow numpy playwright`; sau đó chạy skill bằng python của venv đó.",
                "Open PowerShell and run each line: `py -3 -m venv $HOME\\.video-3d\\venv` then `$HOME\\.video-3d\\venv\\Scripts\\python.exe -m pip install pillow numpy playwright`; then run the skill with that venv's python.")
    else:
        pip = _("Chạy: `python3 -m venv ~/.video-3d/venv && ~/.video-3d/venv/bin/python -m pip install pillow numpy playwright`; sau đó chạy skill bằng ~/.video-3d/venv/bin/python.",
                "Run: `python3 -m venv ~/.video-3d/venv && ~/.video-3d/venv/bin/python -m pip install pillow numpy playwright`; then run the skill with ~/.video-3d/venv/bin/python.")
    for mod, ten in (("PIL", "Pillow"), ("numpy", "numpy"), ("playwright", "playwright")):
        try:
            m = importlib.import_module(mod)
            bad += not dong(True, ten, getattr(m, "__version__", ""))
        except Exception:
            bad += not dong(False, ten, "", pip)
    f = chung.tim_lenh("ffmpeg")
    bad += not dong(bool(f), "ffmpeg", f or "", _("Mac: `brew install ffmpeg`. Windows (PowerShell): `winget install Gyan.FFmpeg` rồi mở lại cửa sổ.", "Mac: `brew install ffmpeg`. Windows (PowerShell): `winget install Gyan.FFmpeg` then reopen the window."))
    # trình duyệt
    ok_tr, ten_tr = False, ""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            for kenh in ("chrome", "msedge", None):
                try:
                    b = p.chromium.launch(channel=kenh, headless=True) if kenh else p.chromium.launch(headless=True)
                    ok_tr, ten_tr = True, kenh or "chromium"
                    b.close(); break
                except Exception:
                    continue
    except Exception:
        pass
    bad += not dong(ok_tr, _("Chrome/Edge", "Chrome/Edge"), ten_tr, _("Cài Google Chrome (khuyên dùng; Windows có sẵn Edge) HOẶC chạy `python -m playwright install chromium`.", "Install Google Chrome (recommended; Windows has Edge) OR run `python -m playwright install chromium`."))
    print(_("Tuỳ chọn (không bắt buộc):", "Optional (not required):"))
    w = chung.tim_whisper()
    dong(bool(w), _("whisper.cpp (mốc từng từ)", "whisper.cpp (word timing)"), "%s + %s" % (w[0], os.path.basename(w[1])) if w else _("không có: phụ đề dùng ước lượng (lệch ~0,1 s)", "missing: subtitles use an estimate (~0.1 s off)"),
         _("Mac: `brew install whisper-cpp` rồi tải một model ggml (vd ggml-medium-q5_0.bin) vào ~/whisper-models/. Windows: tải bản whisper-cli từ github.com/ggml-org/whisper.cpp/releases.", "Mac: `brew install whisper-cpp` then download a ggml model (e.g. ggml-medium-q5_0.bin) into ~/whisper-models/. Windows: get whisper-cli from github.com/ggml-org/whisper.cpp/releases."))
    ov = chung.tim_omnivoice()
    if ov:
        print("  [OK ] %-22s %s" % ("OmniVoice", _("OmniVoice found (via %s) - ĐỪNG cài lại, voice.py dùng được ngay. Model CC-BY-NC: không thương mại.", "OmniVoice found (via %s) - do NOT install it again, voice.py can use it right now. Model is CC-BY-NC: non-commercial only.") % ov[0]))
        print("        -> python: " + ov[1])
    else:
        dong(False, "OmniVoice", _("không có: dùng giọng tự thu (own)", "missing: use your own recording (own)"), _("Chỉ khi cần giọng AI phi thương mại: hỏi người dùng trước (nặng, tải model vài GB), rồi `python -m pip install omnivoice`.", "Only if you need a non-commercial AI voice: ask the user first (heavy, downloads GB of model), then `python -m pip install omnivoice`."))
    print(_("Thư mục khung: ", "Frame engine folder: ") + str(chung.KHUNG) + (_(" (có)", " (present)") if (chung.KHUNG / "three.module.js").exists() else _(" THIẾU three.module.js", " MISSING three.module.js")))
    print(_("\nKẾT LUẬN: ", "\nRESULT: ") + (_("đủ đồ để dựng video.", "everything needed is present.") if not bad else _("còn %d thứ bắt buộc chưa có, xem dòng THIẾU ở trên.", "%d required item(s) missing, see the MISS lines above.") % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    chung.run(main)
