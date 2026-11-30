# -*- coding: utf-8 -*-
"""Check host clips (VN: kol-kiem.py, EN: host-check.py): the clips you made in Google Flow and saved in the host folder.
For each clip: size, length, where the usable part starts (skips the still/slow opening of Veo clips) and ends (cuts the page-flip effect Veo
sometimes adds at the end), and a contact sheet (one tile every 0.5 s) for a human/AI check of hands, text and logos."""
import argparse
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, K, S, Loi, D, ffmpeg, ffmpeg_raw, thong_so, doc_json, ghi_json, VIDEO_EXT

MG = 48


def diffs(path):
    from PIL import Image, ImageChops, ImageStat
    raw = ffmpeg_raw(["-i", path, "-an", "-vf", "fps=8,scale=%d:%d:flags=area,format=gray" % (MG, MG), "-f", "rawvideo", "-"], han=300)
    n = len(raw) // (MG * MG)
    fr = [Image.frombytes("L", (MG, MG), raw[i * MG * MG:(i + 1) * MG * MG]) for i in range(n)]
    return [ImageStat.Stat(ImageChops.difference(fr[i], fr[i + 1])).mean[0] for i in range(n - 1)]


def usable(path, dur):
    d = diffs(path)
    if not d:
        return 0.0, dur
    # start: first moment the picture really moves (diff > 1.2), at most 1.2 s in
    a = 0
    for i, x in enumerate(d):
        if x > 1.2:
            a = i
            break
    a = min(a, int(1.2 * 8))
    start = max(0.0, a / 8.0 - 0.1) if a > 2 else 0.0
    # end: a hard change in the last 1.5 s (page-flip / cut effect) -> end just before it
    end = dur
    lo = max(a + 4, len(d) - int(1.5 * 8))
    for i in range(len(d) - 1, lo - 1, -1):
        if d[i] > 18 or (d[i] > 9 and d[i] > 3 * (sum(d[max(0, i - 12):i]) / max(1, len(d[max(0, i - 12):i])))):
            end = i / 8.0 - 0.05
            break
    return round(start, 2), round(min(dur, max(start + 0.5, end)) - 0.02, 2)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--du-an", "--project", dest="du_an")
    ap.add_argument("--chi", "--only", dest="only")
    args = ap.parse_args()
    du_an = chung.du_an_tu_dong(args.du_an)
    kd = D(du_an, "kol")
    kd.mkdir(exist_ok=True)
    fs = [p for p in sorted(kd.iterdir()) if p.suffix.lower() in VIDEO_EXT and not p.name.startswith(".")]
    if args.only:
        want = {x.strip() for x in args.only.split(",")}
        fs = [p for p in fs if p.stem in want or p.name in want]
    if not fs:
        raise Loi(_("Thư mục %s chưa có clip nào. Tạo clip trên Flow, tải về và chép vào đó.", "Folder %s has no clips. Make clips in Flow, download them and put them there.") % kd)
    out = doc_json(kd / "kiem.json") if (kd / "kiem.json").exists() else {}
    Image, ImageDraw, ImageFilter, ImageFont = chung._pil()
    font = ImageFont.truetype(chung.tim_font("Bold"), 20)
    for p in fs:
        info = thong_so(p)
        a, b = usable(p, info["dai"])
        warn = []
        if info["dai"] < 3:
            warn.append(_("clip ngắn hơn 3 giây", "clip shorter than 3 s"))
        if b - a < 1.5:
            warn.append(_("đoạn dùng được dưới 1,5 giây", "usable part under 1.5 s"))
        out[p.stem] = {"from": a, "to": b, "dur": round(info["dai"], 2), "size": "%dx%d" % (info["w"], info["h"]), "warn": warn}
        # sheet: one tile every 0.5 s of the usable part
        tdir = kd / ("tmp_" + p.stem)
        tdir.mkdir(exist_ok=True)
        ffmpeg(["-ss", a, "-t", max(0.5, b - a), "-i", p, "-an", "-vf", "fps=2,scale='if(gte(iw,ih),256,-2)':'if(gte(iw,ih),-2,256)'", "-q:v", "5", str(tdir / "t_%03d.jpg")], han=120)
        tl = sorted(tdir.glob("t_*.jpg"))[:16]
        ims = [Image.open(x).convert("RGB") for x in tl]
        if ims:
            cw, ch = max(i.width for i in ims), max(i.height for i in ims)
            cols = 8
            sh = Image.new("RGB", (cols * cw, ((len(ims) + cols - 1) // cols) * ch), (18, 18, 18))
            d = ImageDraw.Draw(sh)
            for k, im in enumerate(ims):
                x, y = (k % cols) * cw, (k // cols) * ch
                sh.paste(im, (x, y))
                lab = "%.1f" % (a + k * 0.5)
                d.rectangle([x, y, x + font.getlength(lab) + 8, y + 24], fill=(0, 0, 0))
                d.text((x + 4, y + 1), lab, font=font, fill=chung.VANG)
            sh.save(kd / ("%s-%s.jpg" % (_("kiem", "check"), p.stem)), quality=80)
        import shutil
        shutil.rmtree(tdir, ignore_errors=True)
        print("  %s: %dx%d, %.1f s, %s %.2f-%.2f s %s" % (p.name, info["w"], info["h"], info["dai"], _("dùng được", "usable"), a, b, ("!! " + "; ".join(warn)) if warn else ""))
    ghi_json(kd / "kiem.json", out)
    print(_("XONG. Mở xem các ảnh %s/kiem-*.jpg và soát: tay chỉ thẳng vào máy, chữ/logo lạ trong cảnh, ngón tay thừa, mặt biến dạng. Clip nào lỗi thì đừng dùng (xoá khỏi kế hoạch) hoặc tạo lại trên Flow.",
            "DONE. Open the images %s/check-*.jpg and check: a finger pointing straight at the camera, stray text/logos in the scene, extra fingers, distorted faces. Do not use a bad clip (leave it out of the plan) or make it again in Flow.") % kd.name)


if __name__ == "__main__":
    chung.run(main)
