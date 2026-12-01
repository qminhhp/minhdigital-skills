# -*- coding: utf-8 -*-
"""Manage source (VN: quet.py, EN: scan.py). Scan raw-clips/, make neutral-named copies in source/, log them, make small previews.
Never deletes, moves or renames your originals (copies or hard-links them)."""
import argparse
import csv
import os
import re
import shutil
import unicodedata
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, S, Loi, D, ffmpeg, thong_so, VIDEO_EXT, IMAGE_EXT


def slug(name):
    t = unicodedata.normalize("NFD", str(name).replace("đ", "d").replace("Đ", "D"))
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "clip"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--du-an", "--project", dest="du_an")
    ap.add_argument("--tien-to", "--prefix", dest="prefix", default="clip", help="name prefix for clips directly in the raw folder (clip-01, clip-02...); a clip in a SUB-FOLDER is named after that folder instead (sofa/ -> sofa-01)")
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
    src, prev = D(du_an, "source"), D(du_an, "xem-nhe")
    src.mkdir(exist_ok=True)
    prev.mkdir(exist_ok=True)
    name = "clip-log.csv" if chung.LANG == "en" else "so-source.csv"
    # what an earlier scan already made: a clip that is already in source/ keeps its name and its set (scanning again with another prefix must
    # never make a second copy of the same footage under a new name, that is how clips of another topic end up inside a set)
    old_rows = {}
    if (du_an / name).exists():
        with open(du_an / name, encoding="utf-8-sig", newline="") as fh:
            for r in csv.reader(fh):
                if r and r[0] != "id" and len(r) >= 9:
                    old_rows[r[0]] = (r + [""] * 10)[:10]
    by_ino = {}
    for f in src.iterdir():
        if f.is_file() and not f.name.startswith("."):
            st = f.stat()
            by_ino[(st.st_dev, st.st_ino)] = f.stem
    taken = {}
    for cid in list(old_rows) + list(by_ino.values()):
        m = re.match(r"^(.*)-(\d+)$", cid)
        if m:
            taken[m.group(1)] = max(taken.get(m.group(1), 0), int(m.group(2)))
    rows = []
    log = {cid: r for cid, r in old_rows.items()}
    reused = 0
    for p in files:
        st = p.stat()
        cid_old = by_ino.get((st.st_dev, st.st_ino))
        if not cid_old:
            for cid, r in old_rows.items():
                f2 = next((q for q in src.glob(cid + ".*")), None)
                if r[1] == p.name and f2 is not None and f2.stat().st_size == st.st_size:
                    cid_old = cid
                    break
        if cid_old:
            reused += 1
            if cid_old not in log:
                log[cid_old] = [cid_old, p.name, "image" if p.suffix.lower() in IMAGE_EXT else "video", "", "", "", "", "", "", chung.bo_cua(du_an, cid_old)]
            elif not log[cid_old][9]:
                log[cid_old][9] = chung.bo_cua(du_an, cid_old)
            continue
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
        rel = p.relative_to(raw).parts
        bo = slug(rel[0]) if len(rel) > 1 else slug(args.prefix)       # the SET (topic) of the clip: its sub-folder, else the prefix
        rows.append((key, st.st_mtime, p, info, bo))
    rows.sort(key=lambda r: (r[4], r[0], r[1], r[2].name))
    for k, (key, mt, p, info, bo) in enumerate(rows, 1):
        taken[bo] = taken.get(bo, 0) + 1
        cid = "%s-%02d" % (bo, taken[bo])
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
        log[cid] = [cid, p.name, kind, round(info["dai"], 2), info["w"], info["h"], info["fps"], key[:19], ";".join(flags), bo]
        pv = prev / (cid + ".mp4")
        if kind == "video" and not args.no_preview and not (pv.exists() and pv.stat().st_size > 1000):
            ls = 640
            vf = "scale='if(gte(iw,ih),%d,-2)':'if(gte(iw,ih),-2,%d)',fps=12" % (ls, ls)
            ffmpeg(["-i", p, "-an", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p", pv], han=600)
        print("  %s <- %s  (%s %.1f s %dx%d)" % (cid, p.name, kind, info["dai"], info["w"], info["h"]))
    if reused:
        print(_("  (%d clip đã có trong source/ từ lần quét trước: giữ nguyên tên và bộ, không tạo bản sao thứ hai)", "  (%d clips were already in source/ from an earlier scan: name and set kept, no second copy made)") % reused)
    log = [log[k] for k in sorted(log)]
    with open(du_an / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", _("ten-goc", "original-name"), _("loai", "kind"), _("giay", "seconds"), "w", "h", "fps", _("quay-luc", "taken"), _("canh-bao", "warnings"), _("bo", "set")])
        w.writerows(log)
    flat = [slug(re.sub(r"[-_ ]?\d+$", "", p.stem)) for p in files if len(p.relative_to(raw).parts) == 1]
    if len({x for x in flat if x}) > 1 and all(len(p.relative_to(raw).parts) == 1 for p in files):
        print(_("LƯU Ý: tên gốc trong %s có vẻ thuộc nhiều chủ đề (%s) nhưng đang nằm chung một chỗ nên đều thành bộ \"%s\". Nếu khác chủ đề thật, bỏ mỗi chủ đề vào một thư mục con của %s/ (ví dụ %s/sofa/) rồi chạy lại: clip đã quét giữ nguyên, clip mới theo thư mục.",
                "NOTE: the original names in %s look like several topics (%s) but they all sit together so they all became set \"%s\". If they really are different topics, put each topic in a sub-folder of %s/ (for example %s/sofa/) and run again: clips already scanned stay as they are, new ones follow the folder.")
              % (raw.name, ", ".join(sorted({x for x in flat if x})[:6]), slug(args.prefix), raw.name, raw.name))
    nv = sum(1 for r in log if r[2] == "video")
    print(_("XONG: %d clip + %d ảnh. Sổ: %s. Bản gốc của bạn không bị đổi.", "DONE: %d clips + %d photos. Log: %s. Your originals were not changed.") % (nv, len(log) - nv, name))
    sets = {}
    for r in log:
        sets[r[9]] = sets.get(r[9], 0) + 1
    print(_("Các BỘ clip (mỗi video chỉ dùng MỘT bộ): ", "SETS of clips (one video uses ONE set): ") + ", ".join("%s (%d)" % kv for kv in sorted(sets.items())))
    if len(sets) > 1:
        print(_("Có nhiều bộ: khi dựng, hỏi người dùng video này về bộ nào và đưa vào kế hoạch (\"bo\"); máy từ chối clip ngoài bộ.", "There are several sets: when building, ask the user which set the video is about and put it in the plan (\"set\"); the machine rejects clips from outside the set."))
    print(_("Bước tiếp: python %s", "Next: python %s") % S("sheets"))


if __name__ == "__main__":
    chung.run(main)
