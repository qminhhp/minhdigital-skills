# -*- coding: utf-8 -*-
"""Make the voice with OmniVoice on a FREE Google Colab GPU (T4), driven by Google's official Colab CLI (github.com/googlecolab/google-colab-cli).
Used by giong.py --che-do colab (EN: voice.py --mode colab). Nothing is installed system-wide:
  the CLI goes into <EDIT_AI_HOME>/uv-tools (command <EDIT_AI_HOME>/bin/colab), installed by the pack's own uv on first use;
  its sign-in token is ONE file, <EDIT_AI_HOME>/colab/token.json (delete it to sign out); its settings live in <EDIT_AI_HOME>/colab/.
Rules: one Colab session at a time (never several sessions or accounts to get around Google's limits), every command has a hard
timeout, the session is ALWAYS stopped at the end (also after an error), long work runs in the background on the VM and is polled.
"""
import functools
import json
import os
import subprocess
import sys
import tarfile
import time
from pathlib import Path

import chung
from chung import _, Loi

print = functools.partial(print, flush=True)
HERE = Path(__file__).resolve().parent
CLI_VER = "0.8.0"
OMNI_VER = "0.2.1"
SESSION = "eai-giong"
VM = "/content/eai"


def nha():
    return chung.NHA


def cli():
    return nha() / "bin" / ("colab.exe" if os.name == "nt" else "colab")


def tool_python():
    d = nha() / "uv-tools" / "google-colab-cli"
    return d / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def token_file():
    return nha() / "colab" / "token.json"


def uv_env():
    n = nha()
    return dict(os.environ, UV_TOOL_DIR=str(n / "uv-tools"), UV_TOOL_BIN_DIR=str(n / "bin"), UV_PYTHON_INSTALL_DIR=str(n / "python"),
                UV_CACHE_DIR=str(n / "cache" / "uv"), UV_PYTHON_PREFERENCE="only-managed", UV_NO_CONFIG="1", UV_NO_MODIFY_PATH="1",
                UV_PYTHON_BIN_DIR=str(n / "python" / "bin"))


def cli_env():
    home = nha() / "colab"
    home.mkdir(parents=True, exist_ok=True)
    e = dict(os.environ, HOME=str(home), PYTHON_KEYRING_BACKEND="colab_keyfile.FileKeyring", PYTHONPATH=str(HERE),
             EDIT_AI_COLAB_TOKEN=str(token_file()), PYTHONIOENCODING="utf-8", PYTHONUTF8="1", NO_COLOR="1", TERM="dumb", COLUMNS="200")
    if os.name == "nt":
        e["USERPROFILE"] = str(home)
    return e


def install_cli():
    """First use: install the Colab CLI with the pack's own uv (about 1 minute, ~60 MB). Returns nothing, raises Loi."""
    if cli().exists() and tool_python().exists():
        return
    uv = nha() / "bin" / ("uv.exe" if os.name == "nt" else "uv")
    if not uv.exists():
        raise Loi(_("Thiếu công cụ uv của bộ skill (%s). Dán lại dòng cài một dòng của bộ skill (README.md, mục Cài đặt) rồi chạy lại.",
                    "The pack's uv tool is missing (%s). Paste the pack's one-line install command again (README.md, Install) and run again.") % uv)
    print(_("Lần đầu dùng Colab: đang cài công cụ dòng lệnh Colab chính chủ của Google vào %s (khoảng 1 phút)...",
            "First Colab use: installing Google's official Colab command-line tool into %s (about 1 minute)...") % (nha() / "uv-tools"))
    r = subprocess.run([str(uv), "tool", "install", "-q", "--python", "3.12", "google-colab-cli==" + CLI_VER], env=uv_env(), timeout=900)
    if r.returncode or not cli().exists():
        raise Loi(_("Không cài được công cụ Colab (mạng?). Chạy lại lệnh sau ít phút.", "Could not install the Colab tool (network?). Run the command again in a few minutes."))
    subprocess.run([str(uv), "cache", "clean", "-q"], env=uv_env(), capture_output=True, timeout=300)   # free the download cache


def run(args, han=120, stdin_text=None, show=False):
    """One Colab CLI command with a hard timeout. Returns (code, text)."""
    cmd = [str(cli()), "--config", str(nha() / "colab" / "sessions.json")] + [str(a) for a in args]
    try:
        r = subprocess.run(cmd, input=stdin_text if stdin_text is not None else "", capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=cli_env(), timeout=han)
    except subprocess.TimeoutExpired:
        return 124, _("(quá hạn %d giây)", "(timed out after %d s)") % han
    out = (r.stdout or "") + (r.stderr or "")
    if show and out.strip():
        print(out.rstrip())
    return r.returncode, out


def run_lai(args, han=120, stdin_text=None, lan=4, cho=10):
    """Same as run(), retried when the link to the VM drops (seen 02/12/2026: 'Connection was lost' right after the kernel starts)."""
    c, t = 1, ""
    for i in range(lan):
        c, t = run(args, han=han, stdin_text=stdin_text)
        if c == 0 and "Connection was lost" not in t:
            return c, t
        if i < lan - 1:
            print(_("  (kết nối tới máy ảo bị ngắt, thử lại lần %d/%d sau %d giây...)", "  (the link to the VM dropped, retry %d/%d in %d s...)") % (i + 1, lan - 1, cho))
            time.sleep(cho)
    return c, t


def need_login(text):
    return "authorization code" in text or "To authorize colab-cli" in text


def login_state():
    return nha() / "colab" / "dang-nhap.json"


def login_start(interactive=False):
    install_cli()
    ui = "en" if chung.LANG == "en" else "vi"
    r = subprocess.run([str(tool_python()), str(HERE / "colab_login.py"), "ask" if interactive else "start", str(login_state()), ui], env=cli_env())
    if r.returncode:
        raise Loi(_("Bước đăng nhập Colab báo lỗi (xem dòng trên).", "The Colab sign-in step failed (see above)."))


def login_finish(code):
    install_cli()
    ui = "en" if chung.LANG == "en" else "vi"
    r = subprocess.run([str(tool_python()), str(HERE / "colab_login.py"), "finish", str(login_state()), code, ui], env=cli_env())
    if r.returncode:
        raise SystemExit(2)


def check_login():
    """Raise Loi with the sign-in instructions when there is no valid token."""
    if token_file().exists():
        c, t = run(["usage"], han=90)
        if c == 0 and not need_login(t):
            return t
    raise Loi(_("CHƯA ĐĂNG NHẬP COLAB (chỉ làm một lần). AI chạy lệnh đăng nhập: %s \"%s\" --dang-nhap-colab --du-an \"<DA>\"; lệnh in một link. "
                "Người dùng mở link, chọn Gmail, bấm Tiếp tục (hai lần), chép dãy mã Google hiện ra và dán vào ô chat. AI chạy tiếp: %s \"%s\" --ma-colab \"<MÃ>\" --du-an \"<DA>\". "
                "(Hoặc người dùng tự dán lệnh đăng nhập kèm --hoi-ma vào Terminal/PowerShell, lệnh sẽ hỏi mã ngay tại đó.)",
                "NOT SIGNED IN TO COLAB (one time only). The AI runs the sign-in command: %s \"%s\" --colab-login --project \"<P>\"; it prints a link. "
                "The user opens it, picks the Gmail account, clicks Continue (twice), copies the code Google shows and pastes it into the chat. The AI then runs: %s \"%s\" --colab-code \"<CODE>\" --project \"<P>\". "
                "(Or the user pastes the sign-in command with --ask-code into Terminal/PowerShell themselves; it asks for the code right there.)")
              % (chung.PY(), HERE / chung.S("voice"), chung.PY(), HERE / chung.S("voice")))


def endpoints(t):
    """Session lines '[name] endpoint | Hardware: ...' -> [(name, endpoint)]."""
    out = []
    for ln in t.splitlines():
        if "Hardware:" in ln and ln.strip().startswith("["):
            head = ln.strip().split("|")[0].strip()
            name, _, ep = head.partition("]")
            out.append((name.strip("[ "), ep.strip()))
    return out


def clean_up():
    """Stop our session; then release anything left over (an orphan VM from a `colab new` cut off half way:
    `colab stop` says 'not found' but Google still runs it and refuses the next `new`). Never leaves a VM running."""
    run(["stop", "-s", SESSION], han=180)
    for _i in range(3):
        c, t = run(["sessions"], han=90)
        left = endpoints(t)
        if not left:
            return True
        for name, ep in left:
            print(_("  Còn máy ảo %s chưa nhả: nhả bằng lệnh của chính công cụ Colab...", "  VM %s is still assigned: releasing it with the Colab tool's own call...") % ep)
            subprocess.run([str(tool_python()), str(HERE / "colab_login.py"), "unassign", str(login_state()), ep, "vi"], env=cli_env(),
                           capture_output=True, timeout=120)
        time.sleep(5)
    return False


def _units(t):
    for ln in t.splitlines():
        if "balance" in ln.lower() or "usage rate" in ln.lower() or "assignments" in ln.lower():
            print("  " + ln.strip())


def make_voices(job_items, mau24, mau_txt, lang, ra_dir, seed):
    """job_items: [(out_raw_path, text)]. Writes the raw 24 kHz wavs to out_raw_path. Always stops the session."""
    install_cli()
    t_all = time.time()
    print(_("Colab: kiểm đăng nhập và số đơn vị tính toán...", "Colab: checking sign-in and compute units..."))
    u = check_login()
    _units(u)
    def phien():
        c, t = run(["sessions"], han=90)
        if need_login(t):
            raise Loi(_("Đăng nhập Colab hết hạn. Chạy lại lệnh đăng nhập.", "The Colab sign-in expired. Run the sign-in command again."))
        return [ln.strip() for ln in t.splitlines() if "Hardware:" in ln]
    other = phien()
    if any(ln.startswith("[%s]" % SESSION) for ln in other):
        print(_("  Còn phiên cũ của bộ skill, tắt nó trước...", "  An old session of this pack is still there, stopping it first..."))
        run(["stop", "-s", SESSION], han=180)
        other = phien()
    if other:
        raise Loi(_("Tài khoản Colab này đang có một phiên máy ảo khác đang chạy (có thể là tab Colab đang mở trên trình duyệt):\n%s\n"
                    "Mỗi tài khoản chỉ chạy MỘT phiên một lúc. Đợi phiên đó xong, hoặc trong tab Colab chọn Thời gian chạy > Ngắt kết nối và xoá thời gian chạy, rồi chạy lại.",
                    "This Colab account already has another VM session running (maybe a Colab tab open in your browser):\n%s\n"
                    "Run only ONE session per account. Wait for it to finish, or in that Colab tab choose Runtime > Disconnect and delete runtime, then run again.")
                  % "\n".join("  " + x for x in other))
    started = True     # from here on the VM may exist (even when `new` is cut off), so ALWAYS clean up
    try:
        print(_("Colab: đang xin máy Colab có GPU T4 miễn phí, có thể mất vài phút (tối đa khoảng 10 phút)...", "Colab: asking for a free Colab T4 GPU VM, this can take a few minutes (up to about 10)..."))
        c, t = run(["new", "-s", SESSION, "--gpu", "T4"], han=660)
        if c != 0 or "READY" not in t.upper():
            if c == 124 or "refused" in t.lower() or "precondition" in t.lower() or "capacity" in t.lower() or "quota" in t.lower() or "unavailable" in t.lower():
                raise Loi(_("Colab miễn phí đang hết máy có GPU (hoặc bạn đã dùng nhiều trong ngày). Thử lại sau ít phút (30-60 phút nếu vẫn báo), "
                            "hoặc chạy ngay trên máy: --che-do omnivoice (chậm hơn). Đừng tạo thêm tài khoản để lách. Máy ảo đã được nhả, không tốn gì thêm.",
                            "Free Colab has no GPU machine for you right now (or you used a lot today). Try again in a few minutes (30-60 if it keeps saying so), "
                            "or run it on your own computer: --mode omnivoice (slower). Do not make extra accounts to get around it. The VM was released, nothing more is used."))
            raise Loi(_("Không mở được máy ảo Colab: %s", "Could not start the Colab VM: %s") % t.strip()[-600:])
        print(_("  Đã có máy ảo GPU.", "  GPU VM ready."))
        print(_("Colab: cài OmniVoice %s trên máy ảo (khoảng 1 phút)...", "Colab: installing OmniVoice %s on the VM (about 1 minute)...") % OMNI_VER)
        c, t = run_lai(["exec", "-s", SESSION, "--timeout", "120"], han=180, stdin_text="print('san sang')\n")   # wait until the kernel answers
        c, t = run_lai(["install", "-s", SESSION, "omnivoice==" + OMNI_VER], han=900)
        if c != 0:
            raise Loi(_("Cài OmniVoice trên máy ảo lỗi: %s", "Installing OmniVoice on the VM failed: %s") % t.strip()[-600:])
        run_lai(["exec", "-s", SESSION, "--timeout", "60"], han=120, stdin_text="!mkdir -p %s/ra %s/tam\n" % (VM, VM))
        job = {"mau": VM + "/mau24.wav", "mau_txt": mau_txt, "lang": lang, "ui": "en" if chung.LANG == "en" else "vi", "seed": seed,
               "tam": VM + "/tam", "items": [{"out": "%s/ra/cau-%02d.raw.wav" % (VM, i + 1), "text": s} for i, (_o, s) in enumerate(job_items)]}
        jf = Path(ra_dir) / "colab-job.json"
        jf.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        print(_("Colab: tải giọng mẫu và lời lên máy ảo...", "Colab: uploading the voice sample and the lines..."))
        for src, dst in ((jf, VM + "/job.json"), (mau24, VM + "/mau24.wav"), (HERE / "omnivoice-gen.py", VM + "/omnivoice-gen.py")):
            c, t = run_lai(["upload", "-s", SESSION, src, dst], han=300)
            if c != 0:
                raise Loi(_("Tải tệp lên máy ảo lỗi: %s", "Upload to the VM failed: %s") % t.strip()[-400:])
        # long work in the background on the VM: `colab exec` gives up after a silent spell, so we poll the log instead
        # marker file: a retried start never launches a second copy (a pgrep guard would match its own command line)
        run_lai(["exec", "-s", SESSION, "--timeout", "60"], han=120,
                stdin_text="!cd %s && [ -f da-chay ] || (touch da-chay; PYTHONUNBUFFERED=1 PYTHONWARNINGS=ignore setsid nohup python omnivoice-gen.py --job job.json > run.out 2>&1 &)\n" % VM)
        print(_("Colab: đang tạo %d câu trên GPU (lần đầu máy ảo tải bộ giọng khoảng 3 GB, 1-3 phút)...", "Colab: making %d sentences on the GPU (the VM first downloads the voice model, about 3 GB, 1-3 minutes)...") % len(job_items))
        han_tong = 900 + 60 * len(job_items)
        t0 = time.time()
        seen = 0
        done = False
        while time.time() - t0 < han_tong:
            time.sleep(20)
            c, t = run(["exec", "-s", SESSION, "--timeout", "60"], han=120,
                       stdin_text="!cat %s/run.out 2>/dev/null; echo; pgrep -f \"omnivoice-ge[n].py\" >/dev/null && echo __CHAY__ || echo __DUNG__\n" % VM)
            lines = [ln for ln in t.splitlines() if ln.strip() and not ln.startswith("[colab]") and "__CHAY__" not in ln and "__DUNG__" not in ln]
            useful = [ln for ln in lines if not ln.lstrip().startswith(("Warning", "warnings.warn", "Downloading", "Fetching", "Loading weights"))
                      and "it/s]" not in ln and "SyntaxWarning" not in ln]
            for ln in useful[seen:]:
                print("  [Colab] " + ln.strip())
            seen = max(seen, len(useful))
            if any(ln.strip() == "OK" for ln in lines):
                done = True
                break
            if "__DUNG__" in t:
                raise Loi(_("OmniVoice trên Colab dừng mà chưa xong (xem dòng [Colab] ở trên). Chạy lại lệnh; câu đã tạo được giữ lại.",
                            "OmniVoice on Colab stopped before finishing (see the [Colab] lines above). Run the command again; finished sentences are kept."))
        if not done:
            raise Loi(_("Colab chạy quá %d phút, đã dừng. Chạy lại lệnh.", "Colab ran over %d minutes and was stopped. Run the command again.") % (han_tong // 60))
        print(_("Colab: tải giọng về máy...", "Colab: downloading the voice files..."))
        run_lai(["exec", "-s", SESSION, "--timeout", "60"], han=120, stdin_text="!cd %s && tar czf ra.tgz ra\n" % VM)
        tgz = Path(ra_dir) / "colab-ra.tgz"
        c, t = run_lai(["download", "-s", SESSION, VM + "/ra.tgz", tgz], han=600)
        if c != 0 or not tgz.exists():
            raise Loi(_("Tải giọng về lỗi: %s", "Downloading the voice failed: %s") % t.strip()[-400:])
        with tarfile.open(str(tgz)) as tf:
            for m in tf.getmembers():
                if m.isfile() and m.name.startswith("ra/") and m.name.endswith(".raw.wav") and "/" not in m.name[3:]:
                    i = int(m.name[3:].split("-")[1].split(".")[0]) - 1
                    if 0 <= i < len(job_items):
                        data = tf.extractfile(m).read()
                        Path(job_items[i][0]).write_bytes(data)
        tgz.unlink()
    finally:
        if started:
            print(_("Colab: tắt máy ảo (để khỏi tốn lượt)...", "Colab: stopping the VM (so it does not use up your quota)..."))
            if not clean_up():
                print(_("  !! Không chắc đã tắt được máy ảo. Mở colab.research.google.com > Thời gian chạy > Quản lý phiên để tắt tay.",
                        "  !! Not sure the VM was stopped. Open colab.research.google.com > Runtime > Manage sessions and stop it by hand."))
            c, t = run(["usage"], han=90)
            _units(t)
    print(_("Colab: xong sau %.0f giây.", "Colab: done after %.0f s.") % (time.time() - t_all))
