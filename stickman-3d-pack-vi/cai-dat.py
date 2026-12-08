#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Installer of the stickman-3D video skill / Bộ cài của skill làm video người que 3D.

    python cai-dat.py                       install for Antigravity (the default; add --chi claude / codex for the others)
    python cai-dat.py --chi antigravity     ONLY Antigravity   (also: claude, codex; repeat or comma-separate)
    python cai-dat.py --dich FOLDER         ONLY copy the skill into FOLDER (a test or custom skills folder)
    python cai-dat.py --nha FOLDER          where the private Python venv, ffmpeg and browser go (default ~/.nguoi-que)
    python cai-dat.py --thay                replace a skill with the same name (default: NEVER replace, stop and ask)
    python cai-dat.py --chi-chep            copy the skill only (no venv / libraries)
    python cai-dat.py --chi-kiem            only check the machine
    python cai-dat.py --trinh-duyet         check Chrome/Edge; install Playwright's own Chromium into --nha only when neither exists
    python cai-dat.py --mot-dong            (used by the one-line installer: Python/ffmpeg already prepared, print the final summary)

Nothing is installed system-wide. A skill with the same name that already exists is NEVER overwritten without --thay:
the installer stops (exit code 3), copies nothing, and lists the conflicts so you can ask the user.
A same-named skill whose files are IDENTICAL to this version is not a conflict: it is left as it is (running the installer twice is safe).
A same-named skill that is an UNEDITED copy of an earlier release of this skill (its files match one of the fingerprints in KNOWN_OLD) is upgraded:
the old copy is moved to <nha>/sao-luu-skill/<time>/ first, nothing is lost. A copy you edited by hand is never replaced without --thay.
"""
import filecmp
import functools
import os
import shutil
import subprocess
import sys
import time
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
    sys.exit(_("Cần Python 3.10 trở lên. Cách dễ nhất: dùng dòng cài một dòng trong README.md, nó tự lấy Python riêng, không đụng Python của máy.",
               "Python 3.10 or newer is needed. Easiest: use the one-line install command in README.md; it brings its own Python and leaves the computer's Python alone."))

URL_FFMPEG_WIN = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
HOME = Path.home()
ASSISTANTS = {
    "antigravity": [HOME / ".gemini" / "config" / "skills", HOME / ".gemini" / "antigravity" / "skills"],
    "claude": [HOME / ".claude" / "skills"],
    "codex": [HOME / ".codex" / "skills"],
}
ROOT_OF = {"antigravity": HOME / ".gemini", "claude": HOME / ".claude", "codex": HOME / ".codex"}
# 07/12/2026: the Vietnamese skill was renamed (nguoi-que-3d -> stickman-3d-vi). An older copy under the OLD name is never touched or deleted;
# the installer only tells the user that it exists. (The private folder ~/.nguoi-que keeps its name on purpose: installed copies depend on it.)
RENAMED = {"nguoi-que-3d": "stickman-3d-vi"}
THU_VIEN = ["pillow", "numpy", "playwright"]
# Fingerprints (see tree_hash) of the skill folders of EARLIER releases of this same skill. A same-named skill folder whose fingerprint is listed here
# was never edited by hand, so it is safe to upgrade (the old copy is kept in sao-luu-skill). Add the fingerprint of the previous release at every new release.
KNOWN_OLD = {
    "827c0e4e803dd08efb661ac5975fd470a4aaec743ac5d8d8ed2595b28b88f1f2": "1.1 (stickman-3d-vi)",
    "e9017dec40c7310bc3bc8444aeef209eb93c663465eec9df5884154980b82a1f": "1.1 (stickman-3d)",
    "fcdf1e3f24cb38bdeef4e16fbdd4797246094d42f60b6c472314305a9c448d40": "1.2 (stickman-3d-vi)",
    "868e9aa50e60370f96eec62d6f73e2998e2fb206f9a7131348a332d853fc273e": "1.2 (stickman-3d)",
    "0ab46c2cefe5438d92e8ad8d643a71229cb71fcfa74f60d56f1831957acbb4bc": "1.3 (stickman-3d-vi)",
    "415608313ecc4afe8252a657396baebe3c5f319384827b15a231d5c9bc7d9a05": "1.3 (stickman-3d)",
}


def chay(lenh, env=None):
    print("  $", " ".join(str(x) for x in lenh))
    return subprocess.run([str(x) for x in lenh], env=env).returncode == 0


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


def find_ffmpeg(nha=None):
    ext = ".exe" if os.name == "nt" else ""
    if nha is not None and (Path(nha) / "bin" / ("ffmpeg" + ext)).is_file() and (Path(nha) / "bin" / ("ffprobe" + ext)).is_file():
        return True
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return True
    for d in (Path("/opt/homebrew/bin"), Path("/usr/local/bin")):
        if (d / "ffmpeg").is_file() and (d / "ffprobe").is_file():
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


def tim_chrome_edge():
    """Name of the first real browser found (Playwright channel 'chrome' or 'msedge'), else None."""
    if sys.platform == "darwin":
        for base in (Path("/Applications"), HOME / "Applications"):
            if (base / "Google Chrome.app").exists():
                return "chrome"
        for base in (Path("/Applications"), HOME / "Applications"):
            if (base / "Microsoft Edge.app").exists():
                return "msedge"
    elif os.name == "nt":
        roots = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        for r in [x for x in roots if x]:
            if (Path(r) / "Google" / "Chrome" / "Application" / "chrome.exe").exists():
                return "chrome"
        for r in [x for x in roots if x]:
            if (Path(r) / "Microsoft" / "Edge" / "Application" / "msedge.exe").exists():
                return "msedge"
    else:
        for n in ("google-chrome", "google-chrome-stable", "chrome"):
            if shutil.which(n):
                return "chrome"
        if shutil.which("microsoft-edge"):
            return "msedge"
    return None


def venv_py(nha):
    return Path(nha) / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def buoc_trinh_duyet(nha):
    """Chrome/Edge present -> nothing to download. Otherwise Playwright's own Chromium goes into <nha>/browsers (this user only).
    NGUOI_QUE_CHROMIUM=1 forces the download (used for testing the fallback path)."""
    ten = tim_chrome_edge()
    ep = os.environ.get("NGUOI_QUE_CHROMIUM") == "1"
    if ten and not ep:
        print(_("  Trình duyệt: %s có sẵn trên máy, không tải thêm.", "  Browser: %s is already on this computer, nothing to download.") % ("Google Chrome" if ten == "chrome" else "Microsoft Edge"))
        return True
    vpy = venv_py(nha)
    if not vpy.exists():
        print(_("  !! Chưa có môi trường Python riêng để tải Chromium.", "  !! No private Python environment yet to download Chromium."))
        return False
    env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(Path(nha) / "browsers"))
    print(_("  Máy chưa có Chrome hoặc Edge: tải Chromium của Playwright (khoảng 200 MB) vào %s", "  No Chrome or Edge here: downloading Playwright's Chromium (about 200 MB) into %s") % (Path(nha) / "browsers"))
    ok = chay([vpy, "-m", "playwright", "install", "--only-shell", "chromium"], env=env)
    if not ok:
        print(_("  !! Không tải được Chromium. Cài Google Chrome từ google.com/chrome rồi chạy lại.", "  !! Could not download Chromium. Install Google Chrome from google.com/chrome and run this again."))
    return ok


def giong_het(a, b):
    """True when folder b holds exactly the same files (names and bytes) as folder a, ignoring caches."""
    bo = {"__pycache__", ".DS_Store"}
    c = filecmp.dircmp(str(a), str(b), ignore=list(bo))
    if c.left_only or c.right_only or c.funny_files:
        return False
    _x, khac, loi = filecmp.cmpfiles(str(a), str(b), c.common_files, shallow=False)
    if khac or loi:
        return False
    return all(giong_het(Path(a) / d, Path(b) / d) for d in c.common_dirs)


def tree_hash(d):
    """Fingerprint of a skill folder: sha256 over every file's relative path and bytes in sorted order (caches ignored)."""
    import hashlib
    h = hashlib.sha256()
    # Sort by the POSIX relative path as a plain string: Windows compares Path objects case-insensitively, which put LICENSE/README/SKILL
    # between data/ and khung/ and gave a different fingerprint than on Mac (found on a real Windows 11 test, 07/12/2026).
    for p in sorted(Path(d).rglob("*"), key=lambda q: q.relative_to(d).as_posix()):
        if not p.is_file() or "__pycache__" in p.parts or p.name == ".DS_Store" or p.suffix == ".pyc":
            continue
        h.update(p.relative_to(d).as_posix().encode() + b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def ten_he():
    return "mac" if sys.platform == "darwin" else ("win" if os.name == "nt" else "linux")


USAGE = {"vi": """Cài skill làm video người que 3D.
  python3 cai-dat.py                      cài cho Antigravity (KHÔNG đè skill cùng tên: gặp thì dừng và hỏi)
  python3 cai-dat.py --chi claude         cài cho Claude Code (hoặc codex); antigravity là mặc định
  python3 cai-dat.py --dich THU-MUC       chỉ chép skill vào một thư mục để xem thử, không đụng thư mục skill thật
  python3 cai-dat.py --thay               được phép thay skill cùng tên (chỉ khi người dùng đồng ý)
  python3 cai-dat.py --nha THU-MUC        nơi đặt Python riêng, ffmpeg, trình duyệt (mặc định ~/.nguoi-que)
  python3 cai-dat.py --chi-chep           chỉ chép skill, bỏ bước venv/thư viện
  python3 cai-dat.py --chi-kiem           chỉ kiểm máy (Python, ffmpeg, Chrome/Edge), không chép gì
  python3 cai-dat.py --trinh-duyet        kiểm Chrome/Edge; không có thì tải Chromium riêng vào thư mục --nha
  python3 cai-dat.py --cai-ffmpeg         Windows: tải ffmpeg về riêng cho tài khoản của bạn
""", "en": """Install the stickman-3D video skill.
  python3 cai-dat.py                      install for Antigravity (NEVER overwrites a same-named skill: stops and asks)
  python3 cai-dat.py --only claude        install for Claude Code (or codex); antigravity is the default
  python3 cai-dat.py --dest FOLDER        only copy the skill into a folder to look at, real skill folders untouched
  python3 cai-dat.py --replace            allowed to replace a same-named skill (only when the user agrees)
  python3 cai-dat.py --home FOLDER        where the private Python, ffmpeg and browser go (default ~/.nguoi-que)
  python3 cai-dat.py --copy-only          only copy the skill, skip the venv/libraries step
  python3 cai-dat.py --check-only         only check the machine (Python, ffmpeg, Chrome/Edge), copy nothing
  python3 cai-dat.py --browser            check Chrome/Edge; if missing download a private Chromium into --home
  python3 cai-dat.py --install-ffmpeg     Windows: download ffmpeg for your user only
"""}
KNOWN = {"--mot-dong", "--nha", "--home", "--dich", "--dest", "--chi", "--only", "--thay", "--replace", "--chi-chep", "--copy-only", "--chi-kiem", "--check-only",
         "--cai-ffmpeg", "--install-ffmpeg", "--trinh-duyet", "--browser", "-h", "--help"}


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
    nha = Path((arg_val(args, "--nha") or arg_val(args, "--home")) or os.environ.get("NGUOI_QUE_HOME") or (HOME / ".nguoi-que")).expanduser()
    os.environ["NGUOI_QUE_HOME"] = str(nha)
    names = sorted(p.name for p in skills_src.iterdir() if (p / "SKILL.md").exists())
    if "--trinh-duyet" in args or "--browser" in args:      # one step only: used by the one-line installer
        sys.exit(0 if buoc_trinh_duyet(nha) else 1)
    # ---- machine check
    print(_("Kiểm máy:", "Machine check:"))
    print("  Python %d.%d OK" % sys.version_info[:2])
    mot_dong = "--mot-dong" in args
    ff = find_ffmpeg(nha)
    print("  ffmpeg %s" % ("OK" if ff else _("CHƯA CÓ", "MISSING")))
    tr = tim_chrome_edge()
    print("  %s %s" % (_("Chrome/Edge", "Chrome/Edge"), ({"chrome": "Chrome OK", "msedge": "Edge OK"}[tr] if tr else _("CHƯA CÓ (cài Google Chrome, hoặc chạy --trinh-duyet để tải Chromium riêng)", "MISSING (install Google Chrome, or run --browser to download a private Chromium)"))))
    if not ff:
        if "--cai-ffmpeg" in args and os.name == "nt":
            ff = cai_ffmpeg_windows()
        elif mot_dong:
            print(_("  !! Bộ cài một dòng chưa lấy được ffmpeg. Dán lại dòng lệnh cài (phần đã tải được giữ lại).", "  !! The one-line installer could not get ffmpeg. Paste the install line again (what was downloaded is kept)."))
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
        pick = chi or ["antigravity"]
        targets = [(a, d) for a in pick for d in ASSISTANTS[a]]
        # Antigravity keeps one extra legacy folder only when it already exists
        targets = [(a, d) for a, d in targets if not (a == "antigravity" and d.name == "skills" and d.parent.name == "antigravity" and not d.parent.exists())]
    thay = "--thay" in args or "--replace" in args
    same = [(a, d / n) for a, d in targets for n in names if (d / n).exists() and giong_het(skills_src / n, d / n)]
    old = {(a, d / n): KNOWN_OLD[tree_hash(d / n)] for a, d in targets for n in names if (d / n).exists() and (a, d / n) not in same and tree_hash(d / n) in KNOWN_OLD}
    conflicts = [(a, d / n) for a, d in targets for n in names if (d / n).exists() and (a, d / n) not in same and (a, d / n) not in old]
    if conflicts and not thay:
        print(_("\nCÓ SKILL CÙNG TÊN ĐÃ CÀI SẴN (%d chỗ). CHƯA CHÉP GÌ, CHƯA ĐÈ GÌ:", "\nA SKILL WITH THE SAME NAME ALREADY EXISTS (%d places). NOTHING COPIED, NOTHING OVERWRITTEN:") % len(conflicts))
        for a, p in conflicts[:30]:
            print("   [%s] %s" % (a, p))
        if mot_dong:
            print(_("Skill này khác bản bạn đang cài và không phải bản cũ nguyên vẹn của bộ này (có thể bạn đã sửa tay). Bộ cài KHÔNG tự thay.",
                    "This skill differs from the version you are installing and is not an untouched copy of an earlier release (you may have edited it). The installer does NOT replace it by itself."))
            sys.exit(3)
        print(_("HỎI NGƯỜI DÙNG: thay bằng bản mới (chạy lại cùng lệnh kèm --thay), chỉ cài cho một trợ lý (--chi antigravity | claude | codex), hay chép sang thư mục khác (--dich THƯ-MỤC)?",
                "ASK THE USER: replace with the new version (run the same command with --replace), install for one assistant only (--only antigravity | claude | codex), or copy to another folder (--dest FOLDER)?"))
        sys.exit(3)
    # ---- venv + libraries
    if "--chi-chep" not in args and "--copy-only" not in args:
        print(_("1/2 Tạo môi trường Python riêng và cài thư viện (không cài gì toàn máy)", "1/2 Making a private Python environment and installing the libraries (nothing system-wide)"))
        venv = nha / "venv"
        vpy = venv_py(nha)
        if vpy.exists():
            r = subprocess.run([str(vpy), "-c", "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"], capture_output=True)
            if r.returncode:
                cu = nha / ("venv-cu-" + time.strftime("%Y%m%d-%H%M%S"))
                print(_("  Môi trường cũ %s dùng Python dưới 3.10 hoặc bị hỏng: đổi tên thành %s (không xoá) rồi tạo lại.", "  The old environment %s uses Python below 3.10 or is broken: renamed to %s (not deleted), making a new one.") % (venv, cu.name))
                venv.rename(cu)
        if not vpy.exists():
            nha.mkdir(parents=True, exist_ok=True)
            if not chay([sys.executable, "-m", "venv", venv]):
                print(_("  !! Không tạo được venv. Trên Linux cài gói python3-venv.", "  !! Could not create the venv. On Linux install python3-venv."))
        if vpy.exists():
            thieu = [m for m, p in (("PIL", "pillow"), ("numpy", "numpy"), ("playwright", "playwright")) if subprocess.run([str(vpy), "-c", "import " + m], capture_output=True).returncode != 0]
            if not thieu:
                print(_("  Pillow, numpy, Playwright đã có trong môi trường này, giữ nguyên.", "  Pillow, numpy and Playwright are already in this environment, left as they are."))
            elif not chay([vpy, "-m", "pip", "install", "--disable-pip-version-check", "-q"] + THU_VIEN):
                print(_("  !! Cài thư viện lỗi (mạng?). Chạy tay: %s -m pip install pillow numpy playwright", "  !! Installing the libraries failed (network?). Run by hand: %s -m pip install pillow numpy playwright") % vpy)
            if not mot_dong:
                buoc_trinh_duyet(nha)
    print(_("2/2 Chép skill", "2/2 Copying the skill"))
    done = []
    for a, d in targets:
        d.mkdir(parents=True, exist_ok=True)
        giu = 0
        for n in names:
            dst = d / n
            if (a, dst) in same:
                giu += 1
                continue
            if dst.exists():
                # replaced (--thay): keep the old copy OUTSIDE the skills folder (a copy inside it would load twice)
                bk = nha / "sao-luu-skill" / time.strftime("%Y%m%d-%H%M%S") / ("%s-%s" % (a, d.parent.name if d.name == "skills" else d.name)) / n
                bk.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dst), str(bk))
                if (a, dst) in old:
                    print(_("  Nâng cấp từ bản %s (chưa sửa tay) lên bản này.", "  Upgrading from version %s (not edited by hand) to this version.") % old[(a, dst)])
                print(_("  bản cũ của %s cất ở %s", "  the old %s was kept in %s") % (n, bk))
            shutil.copytree(skills_src / n, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        done.append((a, d))
        for old, new in RENAMED.items():
            if new in names and (d / old).exists():
                print(_("  Đã có bản cũ tên %s (nay đổi tên thành %s) ở %s: giữ nguyên, không xoá. Có thể tự xoá thư mục cũ khi không cần.",
                        "  An older copy named %s (now renamed %s) already exists in %s: left as it is, not deleted. You can delete the old folder yourself when you no longer need it.") % (old, new, d))
        print("  [%s] %s%s" % (a, d, (_("  (đã đúng bản này, giữ nguyên)", "  (already this version, left as it is)")) if giu else ""))
    if str(nha) != str(HOME / ".nguoi-que"):
        print(_("LƯU Ý: bạn dùng --nha khác mặc định. Trước khi chạy script, đặt biến môi trường NGUOI_QUE_HOME=%s.", "NOTE: you used a non-default --nha. Before running the scripts set the environment variable NGUOI_QUE_HOME=%s.") % nha)
    hub = (GOC / "HUB.txt").read_text().strip() if (GOC / "HUB.txt").exists() else names[0]
    chi_ag = all(a == "antigravity" for a, _d in done)
    if mot_dong:
        print("")
        print("=" * 60)
        print(_("CÀI XONG", "INSTALL COMPLETE"))
        print(_("Skill đã cài%s: %s", "Skill installed%s: %s") % (_(" cho Antigravity", " for Antigravity") if chi_ag else "", hub))
        for a, d in done:
            print("  [%s] %s" % (a, d / hub))
        if ten_he() == "mac":
            print(_("Thoát Antigravity (Command + Q) rồi mở lại.", "Quit Antigravity (Command + Q) and open it again."))
        else:
            print(_("Thoát Antigravity (đóng hẳn cửa sổ, hoặc Alt + F4) rồi mở lại.", "Quit Antigravity (close the window completely, or Alt + F4) and open it again."))
        print(_("Rồi gõ vào ô chat: Dùng skill %s, kiểm máy giúp tôi rồi làm video người que", "Then type in the chat: Use the %s skill, check my computer and then make a stickman video") % hub)
        print("=" * 60)
        return
    print(_("\nXONG. Skill đã nằm ở:", "\nDONE. The skill is in:"))
    for a, d in done:
        print("   [%s] %s" % (a, d))
    print(_("Mở lại ứng dụng (Antigravity / Claude Code / Codex) để nó nhận skill mới.", "Reopen the app (Antigravity / Claude Code / Codex) so it picks up the new skill."))
    print(_("Bắt đầu bằng cách nói với AI: \"Dùng skill %s, kiểm máy giúp tôi rồi làm video người que\".", "Start by telling the AI: \"Use the %s skill, check my computer and then make a stickman video\".") % hub)


if __name__ == "__main__":
    main()
