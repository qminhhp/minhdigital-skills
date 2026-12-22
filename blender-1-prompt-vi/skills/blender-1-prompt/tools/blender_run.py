# -*- coding: utf-8 -*-
"""Run Blender in the background (no window) on a scene script, safely.

    python blender_run.py [--timeout 900] [--frames A-B | --still N[,N...]] [--out ra/khung/canh_####] [--raw] SCRIPT.py [-- script args]

What it does
  * finds .blender-ai/env.json (walk up from the current folder, or BLENDER_AI_HOME) and uses that Blender;
  * runs  blender -b --factory-startup --python-exit-code 1 --python SCRIPT.py [-o OUT] [-s A -e B -a | -f N] [-- script args]
    from the project folder (so relative paths in your script start at the project);
  * --still 1,60,120 renders just those single frames (a quick look at the start, middle and end);
  * REFUSES more than 60 frames in one command (render in pieces: --frames 1-60, then --frames 61-120);
  * takes ONE computer-wide lock, so only one Blender runs at a time (a second call waits, up to 7200 s);
    lock file: $BLENDER_AI_LOCK, default /tmp/blender-1-prompt.lock (Windows: %TEMP%\\blender-1-prompt.lock);
  * hard time limit (--timeout, default 900 s): on expiry the whole process tree is killed (exit code 124);
  * low priority (nice 10 / BELOW_NORMAL) so the computer stays usable; prints seconds per frame when rendering.

  --raw   pass the arguments after "--" straight to Blender, nothing added:  blender_run.py --raw -- --version

Exit code: Blender's own code; 2 = bad arguments (for example more than 60 frames); 124 = time limit hit.
"""
import argparse
import os
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _env  # noqa: E402

MAX_FRAMES = 60
LOCK_WAIT_S = 7200


def default_lock():
    p = os.environ.get("BLENDER_AI_LOCK")
    if p:
        return Path(p)
    if _env.IS_WIN:
        return Path(tempfile.gettempdir()) / "blender-1-prompt.lock"
    return Path("/tmp/blender-1-prompt.lock")


class Lock:
    """Computer-wide mutual exclusion. POSIX: fcntl.flock (same kind of lock as /usr/bin/lockf). Windows: msvcrt.locking."""

    def __init__(self, path):
        self.path = Path(path)
        self.fh = None

    def _try(self):
        if _env.IS_WIN:
            import msvcrt
            self.fh.seek(0)
            try:
                msvcrt.locking(self.fh.fileno(), msvcrt.LK_NBLCK, 1)
                return True
            except OSError:
                return False
        import fcntl
        try:
            fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def acquire(self, wait_s):
        try:
            self.fh = open(self.path, "a+")
        except PermissionError:   # a lock file made by another user of this computer: use our own copy
            alt = Path(tempfile.gettempdir()) / ("blender-1-prompt-%s.lock" % os.environ.get("USERNAME", os.environ.get("USER", "me")))
            self.fh = open(alt, "a+")
        t0 = time.time()
        last = 0.0
        while not self._try():
            waited = time.time() - t0
            if waited > wait_s:
                sys.exit("Gave up waiting for the other Blender job after %d s." % wait_s)
            if waited - last >= 60 or last == 0.0:
                print("[blender_run] another Blender job is running on this computer; waiting for it (%d s so far)..." % waited, flush=True)
                last = waited if waited else 0.001
            time.sleep(1)
        if time.time() - t0 > 1:
            print("[blender_run] got the lock after waiting %.0f s" % (time.time() - t0), flush=True)

    def release(self):
        if self.fh is not None:
            try:
                if _env.IS_WIN:
                    import msvcrt
                    self.fh.seek(0)
                    msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            self.fh.close()
            self.fh = None


def parse_frames(txt):
    m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", txt)
    if not m:
        _bad("--frames must look like 1-60 (first-last) or 5 (one frame); got %r" % txt)
    a = int(m.group(1))
    b = int(m.group(2) or m.group(1))
    if b < a:
        _bad("--frames: last frame %d is before first frame %d" % (b, a))
    return a, b


def _bad(msg):
    print("blender_run: " + msg, file=sys.stderr)
    sys.exit(2)


def main():
    argv = sys.argv[1:]
    script_args = []
    if "--" in argv:
        i = argv.index("--")
        argv, script_args = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(add_help=True, usage="blender_run.py [--timeout 900] [--frames A-B | --still N[,N...]] [--out PATH] [--raw] SCRIPT.py [-- script args]")
    ap.add_argument("--timeout", type=int, default=900, help="hard limit in seconds (default 900)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--frames", help="render frames A-B (at most %d)" % MAX_FRAMES)
    g.add_argument("--still", help="render only frame N, or several single frames: 1,60,120")
    ap.add_argument("--out", default="ra/khung/canh_####", help="frame file pattern, #### = frame number (default ra/khung/canh_####)")
    ap.add_argument("--raw", action="store_true", help="pass the arguments after -- straight to Blender")
    ap.add_argument("script", nargs="?", help="scene script (.py)")
    a = ap.parse_args(argv)

    env, home = _env.find_env()
    proj = _env.project_dir(env, home)
    blender = env.get("blender")
    if not blender or not Path(blender).exists():
        sys.exit("Blender not found at %r (see %s). Run the installer again." % (blender, home / "env.json"))

    if a.raw:
        cmd = [blender] + script_args
    else:
        if not a.script:
            _bad("give the scene script, e.g.  blender_run.py --frames 1-60 my_scene.py -- --aspect land")
        script = Path(a.script).expanduser()
        script = script if script.is_absolute() else (Path.cwd() / script)
        if not script.is_file():
            _bad("script not found: %s" % script)
        cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script.resolve())]
        nframes = 0
        if a.frames or a.still:
            outp = Path(a.out).expanduser()
            outp = outp if outp.is_absolute() else (proj / outp)
            outp.parent.mkdir(parents=True, exist_ok=True)
            cmd += ["-o", str(outp)]
            if a.still:
                try:
                    stills = [int(x) for x in a.still.split(",") if x.strip()]
                except ValueError:
                    _bad("--still must be a frame number or a comma list such as 1,60,120; got %r" % a.still)
                if not stills or len(stills) > MAX_FRAMES:
                    _bad("--still: give between 1 and %d frame numbers" % MAX_FRAMES)
                for n_ in stills:
                    cmd += ["-f", str(n_)]
                nframes = len(stills)
            else:
                fa, fb = parse_frames(a.frames)
                nframes = fb - fa + 1
                if nframes > MAX_FRAMES:
                    _bad("%d frames in one command is too many (limit %d). Render in pieces, for example --frames %d-%d and then --frames %d-%d."
                         % (nframes, MAX_FRAMES, fa, fa + MAX_FRAMES - 1, fa + MAX_FRAMES, fb))
                cmd += ["-s", str(fa), "-e", str(fb), "-a"]
        if script_args:
            cmd += ["--"] + script_args

    child_env = dict(os.environ)
    child_env["BLENDER_AI_HOME"] = str(home)
    # keep Blender's own settings and cache inside the project folder instead of the user's home
    ud = home / "blender-user"
    for k, sub in (("BLENDER_USER_CONFIG", "config"), ("BLENDER_USER_SCRIPTS", "scripts"), ("BLENDER_USER_DATAFILES", "datafiles"), ("BLENDER_USER_EXTENSIONS", "extensions")):
        child_env.setdefault(k, str(ud / sub))
        Path(child_env[k]).mkdir(parents=True, exist_ok=True)

    stats = {"saved": [], "seen": {}}

    def on_line(line):
        if not line.strip():
            return
        if ("Fra:" in line and "Rendering " in line and "samples" in line) or line.startswith("Fra:"):
            return                                  # noisy per-sample progress lines
        if "Saved: '" in line:
            stats["saved"].append(time.time())
        n = stats["seen"].get(line, 0) + 1
        stats["seen"][line] = n
        if n <= 2:                                  # repeated warnings are shown twice, then hidden
            print(line, flush=True)

    lock = Lock(default_lock())
    lock.acquire(LOCK_WAIT_S)
    t0 = time.time()
    try:
        print("[blender_run] %s" % " ".join(Path(c).name if i == 0 else c for i, c in enumerate(cmd)), flush=True)
        rc, timed_out = _env.run_limited(cmd, a.timeout, cwd=proj, env=child_env, on_line=on_line)
    finally:
        lock.release()
    dt = time.time() - t0
    hidden = sum(n - 2 for n in stats["seen"].values() if n > 2)
    if hidden:
        print("[blender_run] (%d repeated lines hidden)" % hidden)
    n = len(stats["saved"])
    if n:
        steady = ""
        if n >= 2:
            steady = ", %.2f s/frame while rendering" % ((stats["saved"][-1] - stats["saved"][0]) / (n - 1))
        print("[blender_run] rendered %d frame(s) in %.1f s (%.2f s/frame including start-up%s)" % (n, dt, dt / n, steady))
    if timed_out:
        print("[blender_run] TIME LIMIT of %d s reached: Blender was stopped." % a.timeout, file=sys.stderr)
        sys.exit(124)
    if rc != 0:
        print("[blender_run] Blender exited with code %s (%.1f s)" % (rc, dt), file=sys.stderr)
    else:
        print("[blender_run] done in %.1f s" % dt)
    sys.exit(rc)


if __name__ == "__main__":
    main()
