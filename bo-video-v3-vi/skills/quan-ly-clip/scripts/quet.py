# -*- coding: utf-8 -*-
"""Manage source (VN: quet.py, EN: scan.py). Scan raw-clips/, make neutral-named copies in source/, log them, make small previews.
Never deletes, moves or renames your originals (copies or hard-links them)."""
import argparse
import csv
import os
import shutil
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, S, Loi, D, ffmpeg, thong_so, VIDEO_EXT, IMAGE_EXT


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--du-an", "--project", dest="du_an")
    ap.add_argument("--tien-to", "--prefix", dest="prefix", default="clip", help="name prefix for the neutral names (clip-01, clip-02...)")
    ap.add_argument("--khong-xem-nhe", "--no-preview", dest="no_preview", action="store_true")
    args = ap.parse_args()
    du_an = chung.du_an_tu_dong(args.du_an)
    raw = D(du_an, "clip-goc")
    if not raw.exists():
        raw.mkdir(parents=True)
        raise Loi(_("Đã tạo thư mục %s. Chép clip/ảnh của bạn vào đó (file thật, không phải đường dẫn tắt) rồi chạy lại.",
                    "Created folder %s. Copy your clips/photos into it (real files, not shortcuts) and run again.") % raw)
    files = [p for p in sorted(raw.rglob("*")) if p.is_file() and not p.name.startswith(("._", ".")) and p.suffix.lower() in VIDEO_EXT | IMAGE_EXT]
    if not files:
        raise Loi(_("Thư mục %s chưa có clip hoặc ảnh nào.", "Folder %s has no clips or photos yet.") % raw)
    rows = []
    for p in files:
        try:
            if p.suffix.lower() in IMAGE_EXT:
                from PIL import Image
                with Image.open(p) as im:
                    info = {"dai": 0, "w": im.width, "h": im.height, "fps": 0, "tao_luc": "", "co_am": False}
            else:
                info = thong_so(p)
        except Exception as e:
            print(_("  Bỏ qua %s (không đọc được: %s)", "  Skipped %s (cannot read: %s)") % (p.name, e))
            continue
        key = info.get("tao_luc") or ""
        rows.append((key, p.stat().st_mtime, p, info))
    rows.sort(key=lambda r: (r[0], r[1], r[2].name))
    src, prev = D(du_an, "source"), D(du_an, "xem-nhe")
    src.mkdir(exist_ok=True)
    prev.mkdir(exist_ok=True)
    log = []
    for k, (key, mt, p, info) in enumerate(rows, 1):
        cid = "%s-%02d" % (args.prefix, k)
        dst = src / (cid + p.suffix.lower())
        if not dst.exists():
            try:
                os.link(p, dst)
            except Exception:
                shutil.copy2(p, dst)
        kind = "image" if p.suffix.lower() in IMAGE_EXT else "video"
        flags = []
        if kind == "video" and info["dai"] < 1.5:
            flags.append(_("quá ngắn", "too short"))
        if kind == "video" and info["w"] and min(info["w"], info["h"]) < 720:
            flags.append(_("độ phân giải thấp", "low resolution"))
        log.append([cid, p.name, kind, round(info["dai"], 2), info["w"], info["h"], info["fps"], key[:19], ";".join(flags)])
        pv = prev / (cid + ".mp4")
        if kind == "video" and not args.no_preview and not (pv.exists() and pv.stat().st_size > 1000):
            ls = 640
            vf = "scale='if(gte(iw,ih),%d,-2)':'if(gte(iw,ih),-2,%d)',fps=12" % (ls, ls)
            ffmpeg(["-i", p, "-an", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p", pv], han=600)
        print("  %s <- %s  (%s %.1f s %dx%d)" % (cid, p.name, kind, info["dai"], info["w"], info["h"]))
    name = "clip-log.csv" if chung.LANG == "en" else "so-source.csv"
    with open(du_an / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", _("ten-goc", "original-name"), _("loai", "kind"), _("giay", "seconds"), "w", "h", "fps", _("quay-luc", "taken"), _("canh-bao", "warnings")])
        w.writerows(log)
    nv = sum(1 for r in log if r[2] == "video")
    print(_("XONG: %d clip + %d ảnh. Sổ: %s. Bản gốc của bạn không bị đổi.", "DONE: %d clips + %d photos. Log: %s. Your originals were not changed.") % (nv, len(log) - nv, name))
    print(_("Bước tiếp: python %s", "Next: python %s") % S("sheets"))


if __name__ == "__main__":
    chung.run(main)
