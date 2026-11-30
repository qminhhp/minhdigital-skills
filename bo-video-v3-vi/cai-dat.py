#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Installer of the video skill pack v3 / Bộ cài của bộ skill dựng video v3.

    python cai-dat.py                 install for every assistant found (Antigravity, Claude Code, Codex)
    python cai-dat.py --chi antigravity       ONLY Antigravity   (also: claude, codex; repeat or comma-separate)
    python cai-dat.py --dich FOLDER           ONLY copy the skills into FOLDER (a test or custom skills folder)
    python cai-dat.py --nha FOLDER            where the private Python venv and the font go (default ~/.edit-ai)
    python cai-dat.py --thay                  replace skills with the same name (default: NEVER replace, ask first)
    python cai-dat.py --chi-chep              copy skills only (no venv / Pillow)
    python cai-dat.py --chi-kiem              only check the machine
    python cai-dat.py --cai-ffmpeg            Windows: download ffmpeg for your user only

Nothing is installed system-wide. A skill with the same name that already exists is NEVER overwritten without --thay:
the installer stops (exit code 3), copies nothing, and lists the conflicts so you can ask the user.
"""
import functools
import os
import shutil
import subprocess
import sys
from pathlib import Path

print = functools.partial(print, flush=True)
for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

GOC = Path(__file__).resolve().parent
try:
    EN = (GOC / "lang.txt").read_text().strip().lower().startswith("en")
except Exception:
    EN = False


def _(vi, en):
    return en if EN else vi


if sys.version_info < (3, 10):
    sys.exit(_("Cần Python 3.10 trở lên. Tải tại python.org rồi chạy lại.", "Python 3.10 or newer is needed. Get it at python.org and run again."))

URL_FFMPEG_WIN = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
HOME = Path.home()
ASSISTANTS = {
    "antigravity": [HOME / ".gemini" / "config" / "skills", HOME / ".gemini" / "antigravity" / "skills"],
    "claude": [HOME / ".claude" / "skills"],
    "codex": [HOME / ".codex" / "skills"],
}
ROOT_OF = {"antigravity": HOME / ".gemini", "claude": HOME / ".claude", "codex": HOME / ".codex"}


def chay(lenh):
    print("  $", " ".join(str(x) for x in lenh))
    return subprocess.run([str(x) for x in lenh]).returncode == 0


def arg_list(args, flag):
    out = []
    i = 0
    while i < len(args):
        if args[i] == flag and i + 1 < len(args):
            out += [x.strip().lower() for x in args[i + 1].split(",") if x.strip()]
            i += 2
        else:
            i += 1
    return out


def arg_val(args, flag):
    return args[args.index(flag) + 1] if flag in args and args.index(flag) + 1 < len(args) else None


def find_ffmpeg():
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return True
    if os.name == "nt":
        goc = Path(os.environ.get("LOCALAPPDATA") or (HOME / "AppData" / "Local")) / "Programs" / "ffmpeg"
        return bool(sorted(goc.glob("**/bin/ffmpeg.exe")))
    return False


def cai_ffmpeg_windows():
    import tempfile
    import urllib.request
    import zipfile
    goc = Path(os.environ.get("LOCALAPPDATA") or (HOME / "AppData" / "Local")) / "Programs" / "ffmpeg"
    try:
        print(_("  tải ffmpeg (khoảng 100 MB, đợi một lúc)", "  downloading ffmpeg (about 100 MB, please wait)"))
        goc.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            zp = Path(tmp) / "ffmpeg.zip"
            with urllib.request.urlopen(URL_FFMPEG_WIN, timeout=90) as r, open(zp, "wb") as f:
                shutil.copyfileobj(r, f)
            with zipfile.ZipFile(zp) as z:
                z.extractall(goc)
        print(_("  đã cài ffmpeg vào %s (chỉ cho tài khoản của bạn).", "  ffmpeg installed in %s (for your user only).") % goc)
        return True
    except Exception as e:
        print(_("  !! Tải ffmpeg lỗi: %s", "  !! ffmpeg download failed: %s") % e)
        return False


USAGE = {"vi": """Cài bộ skill dựng video.
  python3 cai-dat.py                      cài cho mọi trợ lý tìm thấy (KHÔNG đè skill cùng tên: gặp thì dừng và hỏi)
  python3 cai-dat.py --chi antigravity    chỉ cài cho Antigravity (hoặc claude, codex)
  python3 cai-dat.py --dich THU-MUC       chỉ chép skill vào một thư mục để xem thử, không đụng thư mục skill thật
  python3 cai-dat.py --thay               được phép thay skill cùng tên (chỉ khi người dùng đồng ý)
  python3 cai-dat.py --nha THU-MUC        nơi đặt môi trường Python riêng và font (mặc định ~/.edit-ai)
  python3 cai-dat.py --chi-chep           chỉ chép skill, bỏ bước venv/Pillow/font
  python3 cai-dat.py --chi-kiem           chỉ kiểm máy (Python, ffmpeg), không chép gì
  python3 cai-dat.py --cai-ffmpeg         Windows: tải ffmpeg về riêng cho tài khoản của bạn
""", "en": """Install the video skills.
  python3 cai-dat.py                      install for every assistant found (NEVER overwrites a same-named skill: stops and asks)
  python3 cai-dat.py --only antigravity   install for Antigravity only (or claude, codex)
  python3 cai-dat.py --dest FOLDER        only copy the skills into a folder to look at, real skill folders untouched
  python3 cai-dat.py --replace            allowed to replace same-named skills (only when the user agrees)
  python3 cai-dat.py --home FOLDER        where the private Python environment and font go (default ~/.edit-ai)
  python3 cai-dat.py --copy-only          only copy the skills, skip the venv/Pillow/font step
  python3 cai-dat.py --check-only         only check the machine (Python, ffmpeg), copy nothing
  python3 cai-dat.py --install-ffmpeg     Windows: download ffmpeg for your user only
"""}
KNOWN = {"--nha", "--home", "--dich", "--dest", "--chi", "--only", "--thay", "--replace", "--chi-chep", "--copy-only", "--chi-kiem", "--check-only",
         "--cai-ffmpeg", "--install-ffmpeg", "-h", "--help"}


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(USAGE["en" if EN else "vi"])
        sys.exit(0)
    unknown = [a for a in args if a.startswith("-") and a not in KNOWN]
    if unknown:
        print(_("Lệnh lạ: %s. CHƯA CHÉP GÌ.\n", "Unknown option: %s. NOTHING WAS COPIED.\n") % " ".join(unknown))
        print(USAGE["en" if EN else "vi"])
        sys.exit(2)
    skills_src = GOC / "skills"
    if not skills_src.is_dir():
        sys.exit(_("Không thấy thư mục skills/ cạnh file này.", "Cannot find the skills/ folder next to this file."))
    nha = Path((arg_val(args, "--nha") or arg_val(args, "--home")) or os.environ.get("EDIT_AI_HOME") or (HOME / ".edit-ai")).expanduser()
    os.environ["EDIT_AI_HOME"] = str(nha)
    names = sorted(p.name for p in skills_src.iterdir() if (p / "SKILL.md").exists())
    # ---- machine check
    print(_("Kiểm máy:", "Machine check:"))
    print("  Python %d.%d OK" % sys.version_info[:2])
    ff = find_ffmpeg()
    print("  ffmpeg %s" % ("OK" if ff else _("CHƯA CÓ", "MISSING")))
    if not ff:
        if "--cai-ffmpeg" in args and os.name == "nt":
            ff = cai_ffmpeg_windows()
        else:
            print(_("  Cài ffmpeg: Mac chạy `brew install ffmpeg`; Windows chạy `python cai-dat.py --cai-ffmpeg` (tải về riêng cho tài khoản của bạn).",
                    "  Install ffmpeg: on Mac run `brew install ffmpeg`; on Windows run `python cai-dat.py --install-ffmpeg` (downloaded for your user only)."))
    if "--install-ffmpeg" in args and not ff and os.name == "nt":
        ff = cai_ffmpeg_windows()
    if "--chi-kiem" in args or "--check-only" in args:
        sys.exit(0 if ff else 1)
    # ---- targets, conflicts (BEFORE copying anything)
    dich = arg_val(args, "--dich") or arg_val(args, "--dest")
    chi = arg_list(args, "--chi") + arg_list(args, "--only")
    bad = [c for c in chi if c not in ASSISTANTS]
    if bad:
        sys.exit(_("--chi chỉ nhận: antigravity, claude, codex.", "--only accepts: antigravity, claude, codex."))
    if dich:
        targets = [("custom", Path(dich).expanduser())]
    else:
        pick = chi or [a for a in ASSISTANTS if ROOT_OF[a].exists()] or ["antigravity"]
        targets = [(a, d) for a in pick for d in ASSISTANTS[a]]
        if not chi:
            # Antigravity keeps one extra legacy folder only when it already exists
            targets = [(a, d) for a, d in targets if not (a == "antigravity" and d.name == "skills" and d.parent.name == "antigravity" and not d.parent.exists())]
    thay = "--thay" in args or "--replace" in args
    conflicts = [(a, d / n) for a, d in targets for n in names if (d / n).exists()]
    if conflicts and not thay:
        print(_("\nCÓ SKILL CÙNG TÊN ĐÃ CÀI SẴN (%d chỗ). CHƯA CHÉP GÌ, CHƯA ĐÈ GÌ:", "\nSKILLS WITH THE SAME NAME ALREADY EXIST (%d places). NOTHING COPIED, NOTHING OVERWRITTEN:") % len(conflicts))
        for a, p in conflicts[:30]:
            print("   [%s] %s" % (a, p))
        print(_("HỎI NGƯỜI DÙNG: thay bằng bản mới (chạy lại cùng lệnh kèm --thay), chỉ cài cho một trợ lý (--chi antigravity | claude | codex), hay chép sang thư mục khác (--dich THƯ-MỤC)?",
                "ASK THE USER: replace with the new version (run the same command with --replace), install for one assistant only (--only antigravity | claude | codex), or copy to another folder (--dest FOLDER)?"))
        sys.exit(3)
    # ---- venv + Pillow + font
    if "--chi-chep" not in args and "--copy-only" not in args:
        print(_("1/3 Tạo môi trường Python riêng và cài Pillow (không cài gì toàn máy)", "1/3 Making a private Python environment and installing Pillow (nothing system-wide)"))
        venv = nha / "venv"
        vpy = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not vpy.exists():
            nha.mkdir(parents=True, exist_ok=True)
            if not chay([sys.executable, "-m", "venv", venv]):
                print(_("  !! Không tạo được venv. Trên Linux cài gói python3-venv.", "  !! Could not create the venv. On Linux install python3-venv."))
        if vpy.exists():
            have = subprocess.run([str(vpy), "-c", "import PIL"], capture_output=True).returncode == 0
            if have:
                print(_("  Pillow đã có trong môi trường này, giữ nguyên.", "  Pillow is already in this environment, left as it is."))
            elif not chay([vpy, "-m", "pip", "install", "--disable-pip-version-check", "-q", "pillow"]):
                print(_("  !! Cài Pillow lỗi (mạng?). Chạy tay: %s -m pip install pillow", "  !! Installing Pillow failed (network?). Run by hand: %s -m pip install pillow") % vpy)
        print(_("2/3 Chép font Be Vietnam Pro (giấy phép OFL) vào %s", "2/3 Copying the Be Vietnam Pro font (OFL licence) to %s") % (nha / "font"))
        (nha / "font").mkdir(parents=True, exist_ok=True)
        for f in (GOC / "font").glob("*"):
            shutil.copy2(f, nha / "font" / f.name)
    print(_("3/3 Chép %d skill", "3/3 Copying %d skills") % len(names))
    done = []
    for a, d in targets:
        d.mkdir(parents=True, exist_ok=True)
        for n in names:
            dst = d / n
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(skills_src / n, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        done.append((a, d))
        print("  [%s] %s" % (a, d))
    # make the venv/home known to the scripts when it is not the default place
    if str(nha) != str(HOME / ".edit-ai"):
        print(_("LƯU Ý: bạn dùng --nha khác mặc định. Trước khi chạy script, đặt biến môi trường EDIT_AI_HOME=%s.", "NOTE: you used a non-default --nha. Before running the scripts set the environment variable EDIT_AI_HOME=%s.") % nha)
    print(_("\nXONG. Skill đã nằm ở:", "\nDONE. The skills are in:"))
    for a, d in done:
        print("   [%s] %s" % (a, d))
    print(_("Mở lại ứng dụng (Antigravity / Claude Code / Codex) để nó nhận skill mới.", "Reopen the app (Antigravity / Claude Code / Codex) so it picks up the new skills."))
    hub = (GOC / "HUB.txt").read_text().strip() if (GOC / "HUB.txt").exists() else names[0]
    print(_("Bắt đầu bằng cách nói với AI: \"Dùng skill %s để giúp tôi bắt đầu\".", "Start by telling the AI: \"Use the %s skill to help me get started\".") % hub)


if __name__ == "__main__":
    main()
