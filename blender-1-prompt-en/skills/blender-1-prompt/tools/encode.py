# -*- coding: utf-8 -*-
"""Turn rendered frames into MP4 with ONE ffmpeg command.

    python encode.py --land DIR [--port DIR | --crop-port] --fps 24 --out ra/name.mp4

  --land DIR     folder of landscape frames (canh_0001.png, canh_0002.png ...). The name pattern is detected on its own.
  --port DIR     folder of frames rendered with the vertical camera (1080x1920): writes ra/name-vertical.mp4
  --crop-port    no vertical frames: cut a 9:16 strip from the middle of the landscape frames and scale it to 1080x1920
  (neither)      only the landscape video is written

Output: libx264, crf 18, yuv420p, +faststart, no audio. Vertical file = <out without .mp4>-vertical.mp4 (1080x1920).
Exactly one ffmpeg process is started (two inputs / two outputs when a vertical video is asked for).
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _env  # noqa: E402

PAT = re.compile(r"^(.*?)(\d+)\.(png|jpg|jpeg|exr|tif|tiff)$", re.I)


def detect(folder):
    """Find the numbered frame sequence in folder. Returns (printf pattern, first number, count)."""
    d = Path(folder)
    if not d.is_dir():
        sys.exit("Not a folder: %s" % d)
    groups = {}
    for p in d.iterdir():
        m = PAT.match(p.name)
        if m:
            groups.setdefault((m.group(1), len(m.group(2)), m.group(3).lower()), []).append(int(m.group(2)))
    if not groups:
        sys.exit("No numbered frames (like canh_0001.png) in %s" % d)
    key = max(groups, key=lambda k: len(groups[k]))
    nums = sorted(groups[key])
    first, last = nums[0], nums[-1]
    if last - first + 1 != len(nums):
        miss = sorted(set(range(first, last + 1)) - set(nums))
        sys.exit("Frames are missing in %s (first gap at frame %d, %d missing). Render the gaps first, otherwise the video would stop early." % (d, miss[0], len(miss)))
    prefix, width, ext = key
    return str(d / ("%s%%0%dd.%s" % (prefix, width, ext))), first, len(nums)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--land", required=True, help="folder with the landscape frames")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--port", help="folder with the vertical frames")
    g.add_argument("--crop-port", action="store_true", help="make the vertical video by cropping the landscape frames")
    ap.add_argument("--fps", type=float, default=24)
    ap.add_argument("--out", required=True, help="output .mp4 (landscape)")
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()

    env, home = _env.find_env()
    ff = env.get("ffmpeg")
    if not ff or not Path(ff).exists():
        sys.exit("ffmpeg not found (%r). Run the installer again." % ff)
    out = Path(a.out)
    if out.suffix.lower() != ".mp4":
        sys.exit("--out must end with .mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    out_v = out.with_name(out.stem + "-vertical.mp4")

    land_pat, land_first, land_n = detect(a.land)
    enc = ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an"]
    even = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    cmd = [ff, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(a.fps), "-start_number", str(land_first), "-i", land_pat]
    outs = [out]
    if a.port:
        port_pat, port_first, port_n = detect(a.port)
        cmd += ["-framerate", str(a.fps), "-start_number", str(port_first), "-i", port_pat]
        cmd += ["-map", "0:v", "-vf", even] + enc + [str(out)]
        fit = "scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos,pad=1080:1920:(ow-iw)/2:(oh-ih)/2"
        cmd += ["-map", "1:v", "-vf", fit] + enc + [str(out_v)]
        outs.append(out_v)
        if port_n != land_n:
            print("note: %d landscape frames but %d vertical frames; the two videos will have different lengths" % (land_n, port_n))
    elif a.crop_port:
        fc = ("[0:v]split=2[l][p];[l]%s[lo];[p]crop=trunc(ih*9/32)*2:ih,scale=1080:1920:flags=lanczos[po]" % even)
        cmd += ["-filter_complex", fc, "-map", "[lo]"] + enc + [str(out), "-map", "[po]"] + enc + [str(out_v)]
        outs.append(out_v)
    else:
        cmd += ["-vf", even] + enc + [str(out)]

    print("encoding %d frames at %g fps -> %s" % (land_n, a.fps, ", ".join(str(o) for o in outs)), flush=True)
    rc, timed_out = _env.run_limited(cmd, a.timeout, low_priority=True)
    if timed_out:
        sys.exit("ffmpeg ran past the %d s limit and was stopped." % a.timeout)
    if rc != 0:
        sys.exit("ffmpeg failed (exit %s)." % rc)
    probe = env.get("ffprobe")
    for o in outs:
        if probe and Path(probe).exists():
            r = subprocess.run([probe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_frames,r_frame_rate:format=duration",
                                "-of", "default=nw=1:nk=1", str(o)], capture_output=True, text=True)
            print("%s  [%s]" % (o, " ".join(r.stdout.split())))
        else:
            print(str(o))


if __name__ == "__main__":
    main()
