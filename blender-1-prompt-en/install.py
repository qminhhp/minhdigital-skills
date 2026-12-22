#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Last step of the blender-1-prompt installer (the one-line .sh / .ps1 installers call this) / Bước cuối của bộ cài blender-1-prompt.

    python install.py --project PROJECT --home PROJECT/.blender-ai --blender PATH-TO-BLENDER [--replace]

What it does (standard library only; nothing outside the project folder is touched):
  1. checks that PROJECT is a real project folder (not your Home folder, not a drive root) and that `blender --version` says 5.3.1;
  2. looks at the two skill folders PROJECT/.claude/skills/blender-1-prompt and PROJECT/.agents/skills/blender-1-prompt:
       - not there            -> copied
       - there, identical     -> kept as it is (running the installer twice is safe)
       - there, different     -> NOTHING is copied and the exit code is 3 (the user decides); with --replace the old copy is moved to
                                 HOME/sao-luu-skill/<time>/ first, nothing is lost;
  3. writes HOME/env.json (paths of Blender, Python, ffmpeg, ffprobe), CLAUDE.md and AGENTS.md (only when they do not exist yet; otherwise
     CLAUDE-blender-1-prompt.md / AGENTS-blender-1-prompt.md next to them) and the folder ra/;
  4. prints the box with "CÀI XONG / INSTALLED" and the test command.
Exit code: 0 done, 3 a different skill with the same name exists, 1 error.
The language (English / Vietnamese) comes from lang.txt next to this file. Same file in both packs.
"""
import argparse
import functools
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

print = functools.partial(print, flush=True)
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

GOC = Path(__file__).resolve().parent
try:
    EN = (GOC / "lang.txt").read_text(encoding="utf-8").strip().lower().startswith("en")
except Exception:
    EN = True
LANG = "en" if EN else "vi"
NAME = "blender-1-prompt"
BLENDER_VERSION = "5.3.1"


def _(vi, en):
    return en if EN else vi


AGENTS_EN = """# Blender project: AI makes animations with one prompt (skill blender-1-prompt)

This folder is your (the AI's) ONLY working area. Before you do anything, read the skill:
`.claude/skills/blender-1-prompt/SKILL.md` (Antigravity / Codex: `.agents/skills/blender-1-prompt/SKILL.md`).

## Safety rules
- Read and write only inside this folder. Do NOT write to ~/.claude, ~/.gemini, ~/.codex, ~/.agents, ~/.config.
- Do NOT install anything system-wide: no sudo, no brew, no winget, no `pip install` into the system Python, no `npm -g`.
- Run Python with the project's own interpreter: `.blender-ai/venv/bin/python` (Windows: `.blender-ai\\venv\\Scripts\\python.exe`).
- Run Blender ONLY through `tools/blender_run.py` of the skill (one Blender at a time, at most 60 frames per command, hard time limit).
- Look at the pictures you render (contact sheet) before you say something works.
- Do NOT publish or send anything out. Videos go to `ra/` inside this folder. Keep the content bright and friendly.
"""

AGENTS_VI = """# Dự án Blender: AI làm hoạt hình bằng một prompt (skill blender-1-prompt)

Thư mục này là phạm vi làm việc DUY NHẤT của bạn (AI). Trước khi làm bất cứ việc gì, hãy đọc skill:
`.claude/skills/blender-1-prompt/SKILL.md` (Antigravity / Codex: `.agents/skills/blender-1-prompt/SKILL.md`).

## Luật an toàn
- Chỉ đọc và ghi trong thư mục này. KHÔNG ghi vào ~/.claude, ~/.gemini, ~/.codex, ~/.agents, ~/.config.
- KHÔNG cài gì toàn máy: không sudo, không brew, không winget, không `pip install` vào Python hệ thống, không `npm -g`.
- Chạy Python bằng bản riêng của dự án: `.blender-ai/venv/bin/python` (Windows: `.blender-ai\\venv\\Scripts\\python.exe`).
- Chỉ chạy Blender qua `tools/blender_run.py` của skill (mỗi lúc một Blender, tối đa 60 khung mỗi lệnh, có hạn thời gian cứng).
- Phải xem ảnh đã render (lưới khung) trước khi nói là chạy được.
- KHÔNG đăng hay gửi gì ra ngoài. Video nằm ở `ra/` trong thư mục này. Giữ nội dung tươi sáng, thân thiện.
"""


def is_win():
    return os.name == "nt"


def tree_files(d):
    out = {}
    for p in sorted(Path(d).rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.name == ".DS_Store" or p.suffix == ".pyc":
            continue
        out[p.relative_to(d).as_posix()] = p
    return out


def same_tree(a, b):
    fa, fb = tree_files(a), tree_files(b)
    if set(fa) != set(fb):
        return False
    return all(fa[k].read_bytes() == fb[k].read_bytes() for k in fa)


def fail(msg, code=1):
    print(_("LỖI: ", "ERROR: ") + msg)
    sys.exit(code)


def find_tool(home, name):
    ext = ".exe" if is_win() else ""
    p = home / "bin" / (name + ext)
    if p.is_file():
        return str(p)
    w = shutil.which(name)
    return str(Path(w)) if w else ""


def main():
    ap = argparse.ArgumentParser(description="blender-1-prompt installer, last step")
    ap.add_argument("--project", required=True, help=_("thư mục dự án", "the project folder"))
    ap.add_argument("--home", help=_("thư mục .blender-ai (mặc định PROJECT/.blender-ai)", "the .blender-ai folder (default PROJECT/.blender-ai)"))
    ap.add_argument("--blender", required=True, help=_("đường dẫn tới chương trình Blender", "path to the Blender executable"))
    ap.add_argument("--replace", action="store_true", help=_("thay skill cùng tên (cất bản cũ trước)", "replace a same-named skill (the old copy is kept first)"))
    a = ap.parse_args()

    proj = Path(os.path.abspath(os.path.expanduser(a.project)))
    if not proj.is_dir():
        fail(_("Thư mục dự án không tồn tại: %s", "The project folder does not exist: %s") % proj)
    if proj.resolve() == Path.home().resolve() or proj.resolve() == Path(proj.resolve().anchor):
        fail(_("Đừng dùng thư mục Home hay ổ gốc làm dự án. Tạo một thư mục riêng (ví dụ my-animation), vào đó rồi chạy lại.",
               "Do not use your Home folder or a drive root as the project. Make a folder of its own (for example my-animation), go into it and run this again."))
    home = Path(os.path.abspath(os.path.expanduser(a.home))) if a.home else proj / ".blender-ai"
    blender = os.path.abspath(os.path.expanduser(a.blender))
    src = GOC / "skills" / NAME
    if not (src / "SKILL.md").is_file():
        fail(_("Không thấy skills/%s/SKILL.md cạnh install.py.", "Cannot find skills/%s/SKILL.md next to install.py.") % NAME)

    # ---- 1. Blender really is 5.3.1
    print(_("1/4 Kiểm Blender", "1/4 Checking Blender"))
    try:
        r = subprocess.run([blender, "--version"], capture_output=True, text=True, timeout=120)
        ver = (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        fail(_("Không chạy được Blender (%s): %s", "Cannot run Blender (%s): %s") % (blender, e))
    first = ver.strip().splitlines()[0] if ver.strip() else "?"
    if BLENDER_VERSION not in ver:
        fail(_("Cần Blender %s nhưng đây là: %s", "Blender %s is needed but this is: %s") % (BLENDER_VERSION, first))
    print("  " + first)

    # ---- 2. skill folders: decide BEFORE copying anything
    targets = [proj / ".claude" / "skills" / NAME, proj / ".agents" / "skills" / NAME]
    keep = [t for t in targets if t.exists() and same_tree(src, t)]
    clash = [t for t in targets if t.exists() and t not in keep]
    if clash and not a.replace:
        print("")
        print(_("CÓ SKILL CÙNG TÊN NHƯNG KHÁC BẢN NÀY (%d chỗ). CHƯA CHÉP GÌ, CHƯA ĐÈ GÌ:", "A SKILL WITH THE SAME NAME BUT A DIFFERENT VERSION EXISTS (%d places). NOTHING COPIED, NOTHING OVERWRITTEN:") % len(clash))
        for t in clash:
            print("   " + str(t))
        print(_("HỎI NGƯỜI DÙNG có muốn thay bằng bản này không. Nếu có, chạy lại bộ cài với biến BLENDER_1P_THAY=1 (bản cũ được cất vào .blender-ai/sao-luu-skill/, không mất gì).",
                "ASK THE USER whether to replace it with this version. If yes, run the installer again with the environment variable BLENDER_1P_THAY=1 (the old copy is kept in .blender-ai/sao-luu-skill/, nothing is lost)."))
        sys.exit(3)

    print(_("2/4 Chép skill vào dự án", "2/4 Copying the skill into the project"))
    for t in targets:
        if t in keep:
            print(_("  %s: đã đúng bản này, giữ nguyên", "  %s: already this version, left as it is") % t)
            continue
        t.parent.mkdir(parents=True, exist_ok=True)
        if t.exists():
            bk = home / "sao-luu-skill" / time.strftime("%Y%m%d-%H%M%S") / (t.parent.parent.name.lstrip(".") + "-" + NAME)
            bk.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(t), str(bk))
            print(_("  bản cũ cất ở %s", "  the old copy was kept in %s") % bk)
        shutil.copytree(src, t, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        print("  " + str(t))

    # ---- 3. env.json, CLAUDE.md / AGENTS.md, ra/
    print(_("3/4 Ghi env.json và luật an toàn", "3/4 Writing env.json and the safety rules"))
    home.mkdir(parents=True, exist_ok=True)
    env = {"blender": blender, "python": os.path.abspath(sys.executable), "ffmpeg": find_tool(home, "ffmpeg"), "ffprobe": find_tool(home, "ffprobe"),
           "blender_version": BLENDER_VERSION, "lang": LANG, "home": str(home), "project": str(proj)}
    (home / "env.json").write_text(json.dumps(env, indent=2, ensure_ascii=False), encoding="utf-8")
    print("  " + str(home / "env.json"))
    if not env["ffmpeg"]:
        print(_("  !! Chưa thấy ffmpeg (encode.py cần). Chạy lại bộ cài một dòng để nó tải về.", "  !! ffmpeg not found (encode.py needs it). Run the one-line installer again so it downloads it."))
    text = AGENTS_EN if EN else AGENTS_VI
    for base in ("CLAUDE", "AGENTS"):
        f = proj / (base + ".md")
        if f.exists() and f.read_text(encoding="utf-8", errors="replace") == text:
            print(_("  %s đã có (đúng bản này), giữ nguyên.", "  %s already exists (this same text), left as it is.") % f.name)
            continue
        if f.exists():
            f = proj / (base + "-" + NAME + ".md")
            if f.exists():
                print(_("  %s đã có, giữ nguyên.", "  %s already exists, left as it is.") % f.name)
                continue
            f.write_text(text, encoding="utf-8")
            print(_("  Dự án đã có %s.md: KHÔNG đụng vào, đã viết %s bên cạnh (hãy gộp ý cần thiết).", "  The project already has %s.md: NOT touched, wrote %s next to it (merge what you need).") % (base, f.name))
        else:
            f.write_text(text, encoding="utf-8")
            print(_("  Đã viết %s", "  Wrote %s") % f.name)
    (proj / "ra").mkdir(exist_ok=True)

    # ---- 4. final box
    if is_win():
        smoke = r".blender-ai\venv\Scripts\python.exe .claude\skills\blender-1-prompt\tools\smoke_test.py"
    else:
        smoke = ".blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/smoke_test.py"
    print(_("4/4 Xong phần cài", "4/4 Install finished"))
    print("")
    print("=" * 64)
    print("CÀI XONG / INSTALLED  (blender-1-prompt, Blender %s)" % BLENDER_VERSION)
    print(_("Dự án: %s", "Project: %s") % proj)
    print(_("Skill: %s", "Skill: %s") % (proj / ".claude" / "skills" / NAME / "SKILL.md"))
    print(_("Lệnh thử (chạy từ thư mục dự án, mất khoảng 10-60 giây, rồi xem ảnh ra/smoke_test.png):",
            "Test command (run it from the project folder; takes about 10-60 seconds, then look at ra/smoke_test.png):"))
    print("  " + smoke)
    print("=" * 64)


if __name__ == "__main__":
    if os.environ.get("BLENDER_1P_THAY") == "1" and "--replace" not in sys.argv:
        sys.argv.append("--replace")
    main()
