# -*- coding: utf-8 -*-
"""Shared helpers of the blender-1-prompt tools: find .blender-ai/env.json, start processes with a hard time limit.

Standard library only. Works on macOS and Windows (pathlib, no shell=True).
"""
import json
import os
import signal
import subprocess
import sys
import threading
from pathlib import Path

IS_WIN = os.name == "nt"

for _s in (sys.stdout, sys.stderr):      # a Windows console may not be UTF-8: never crash on a strange character
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def find_env():
    """Return (env_dict, home_dir). Looks at BLENDER_AI_HOME first, then walks up from the current folder
    looking for .blender-ai/env.json. Exits with a clear message when nothing is found."""
    cands = []
    h = os.environ.get("BLENDER_AI_HOME")
    if h:
        cands.append(Path(h).expanduser())
    here = Path.cwd().resolve()
    for d in [here] + list(here.parents):
        cands.append(d / ".blender-ai")
    for c in cands:
        f = c / "env.json"
        if f.is_file():
            try:
                return json.loads(f.read_text(encoding="utf-8")), c.resolve()
            except Exception as e:  # broken json
                sys.exit("env.json is not valid (%s): %s" % (f, e))
    sys.exit("Cannot find .blender-ai/env.json. Run this from inside the project folder "
             "(the one where the installer was run), or set BLENDER_AI_HOME to the .blender-ai folder.")


def project_dir(env, home):
    p = env.get("project")
    if p and Path(p).is_dir():
        return Path(p)
    return home.parent


def kill_tree(proc):
    """Kill a process and everything it started."""
    try:
        if IS_WIN:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        else:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                return
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def popen_kwargs(low_priority=True):
    """Keyword arguments for subprocess.Popen: new process group (so the whole tree can be killed) and low priority."""
    if IS_WIN:
        flags = subprocess.CREATE_NEW_PROCESS_GROUP
        if low_priority:
            flags |= subprocess.BELOW_NORMAL_PRIORITY_CLASS
        return {"creationflags": flags}
    kw = {"start_new_session": True}
    if low_priority:
        kw["preexec_fn"] = lambda: os.nice(10)
    return kw


def run_limited(cmd, timeout, cwd=None, env=None, low_priority=True, on_line=None):
    """Run cmd (a list, never a shell string) with a hard time limit. Streams stdout+stderr line by line to on_line
    (or prints them). Returns (returncode, timed_out). On timeout the whole process tree is killed."""
    proc = subprocess.Popen([str(c) for c in cmd], cwd=str(cwd) if cwd else None, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=1,
                            universal_newlines=True, encoding="utf-8", errors="replace",
                            **popen_kwargs(low_priority))
    state = {"timed_out": False}

    def _kill():
        state["timed_out"] = True
        kill_tree(proc)

    timer = threading.Timer(timeout, _kill)
    timer.daemon = True
    timer.start()
    try:
        for line in proc.stdout:
            line = line.rstrip("\n")
            if on_line:
                on_line(line)
            else:
                print(line, flush=True)
        proc.wait()
    except KeyboardInterrupt:
        kill_tree(proc)
        raise
    finally:
        timer.cancel()
    return proc.returncode, state["timed_out"]
