# -*- coding: utf-8 -*-
"""Analyse source, SAVER mode (VN: luoi.py, EN: sheets.py).

The script does the heavy part so the AI reads as little as possible:
  1. cuts every clip into 2-second slots and measures brightness, motion and duplicates with plain maths (no AI);
  2. drops slots that are too dark / too shaky / duplicates of another clip (they are marked, never shown);
  3. makes SPARSE contact sheets (1 frame per 2 s, small tiles, 12 tiles per sheet) of the remaining slots only;
  4. writes analysis/<id>.json with the facts; the AI only adds a short description and tags after LOOKING at the sheets.
Photos are accepted: one slot per photo. --dense gives 1 frame/second sheets (costs more quota).
"""
import argparse
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, K, S, Loi, D, norm, ffmpeg, ffmpeg_raw, thong_so, doc_json, ghi_json, VIDEO_EXT, IMAGE_EXT, tim_nguon

DARK = 26.0           # mean brightness (0-255) below this = too dark
SHAKE = 36.0          # mean frame-to-frame difference (4 fps, 48x48) above this = very shaky / cut-heavy
MG = 48


def dhash(im):
    from PIL import Image
    g = im.convert("L").resize((9, 8))
    px = list(g.tobytes())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return bits


def ham(a, b):
    return bin(a ^ b).count("1")


def slot_metrics(path, dai, step):
    """Return per-slot dict(from,to,luma,motion,hash) using ONE ffmpeg that writes small gray frames (4 fps)."""
    from PIL import Image, ImageChops, ImageStat
    raw = ffmpeg_raw(["-i", path, "-an", "-vf", "fps=4,scale=%d:%d:flags=area,format=gray" % (MG, MG), "-f", "rawvideo", "-"], han=600)
    n = len(raw) // (MG * MG)
    frames = [Image.frombytes("L", (MG, MG), raw[i * MG * MG:(i + 1) * MG * MG]) for i in range(n)]
    per = int(step * 4)
    out = []
    t = 0.0
    k = 0
    while t < dai - 0.5 and k < n:
        seg = frames[k:k + per]
        if not seg:
            break
        luma = sum(ImageStat.Stat(f).mean[0] for f in seg) / len(seg)
        mo = 0.0
        if len(seg) > 1:
            mo = sum(ImageStat.Stat(ImageChops.difference(seg[i], seg[i + 1])).mean[0] for i in range(len(seg) - 1)) / (len(seg) - 1)
        out.append({"from": round(t, 2), "to": int(min(t + step, dai) * 100) / 100.0, "luma": round(luma, 1), "motion": round(mo, 1), "hash": dhash(seg[len(seg) // 2])})
        t += step
        k += per
    return out


def tile_frames(path, dai, step, ra_dir):
    """One ffmpeg: one small JPG per slot (taken in the middle of the slot)."""
    for old in ra_dir.glob("t_*.jpg"):
        old.unlink()
    ffmpeg(["-ss", "%.2f" % (step / 2.0), "-i", path, "-an", "-vf", "fps=1/%g,scale='if(gte(iw,ih),360,-2)':'if(gte(iw,ih),-2,360)'" % step,
            "-q:v", "4", str(ra_dir / "t_%03d.jpg")], han=600)
    return sorted(ra_dir.glob("t_*.jpg"))


def make_sheets(tiles, out_prefix, cols=4, rows=3):
    """tiles: list of (label, jpg path). Returns list of sheet paths."""
    Image, ImageDraw, ImageFilter, ImageFont = chung._pil()
    font = ImageFont.truetype(chung.tim_font("Bold"), 22)
    sheets = []
    per = cols * rows
    for s in range(0, len(tiles), per):
        grp = tiles[s:s + per]
        ims = [Image.open(p).convert("RGB") for _l, p in grp]
        cw = max(i.width for i in ims)
        ch = max(i.height for i in ims)
        sh = Image.new("RGB", (cols * cw, ((len(grp) + cols - 1) // cols) * ch), (18, 18, 18))
        d = ImageDraw.Draw(sh)
        for k, ((lab, _p), im) in enumerate(zip(grp, ims)):
            x, y = (k % cols) * cw, (k // cols) * ch
            sh.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
            w = font.getlength(lab)
            d.rectangle([x, y, x + w + 12, y + 30], fill=(0, 0, 0))
            d.text((x + 6, y + 3), lab, font=font, fill=chung.VANG)
        ra = "%s-%02d.jpg" % (out_prefix, s // per + 1)
        sh.save(ra, quality=82)
        sheets.append(ra)
    return sheets


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--du-an", "--project", dest="du_an")
    ap.add_argument("--chi", "--only", dest="only", help="comma list of source ids (default: all)")
    ap.add_argument("--dense", "--day", dest="dense", action="store_true", help="1 frame per second sheets (more quota)")
    ap.add_argument("--lam-lai", "--redo", dest="redo", action="store_true")
    args = ap.parse_args()
    du_an = chung.du_an_tu_dong(args.du_an)
    src = D(du_an, "source")
    ids = [x.strip() for x in args.only.split(",")] if args.only else sorted(p.stem for p in src.iterdir() if p.suffix.lower() in VIDEO_EXT | IMAGE_EXT)
    if not ids:
        raise Loi(_("source/ trống. Chạy %s trước.", "source/ is empty. Run %s first.") % S("scan"))
    step = 1.0 if args.dense else 2.0
    pt = D(du_an, "phan-tich")
    pt.mkdir(exist_ok=True)
    timer = chung.Dong()
    all_slots = []         # (id, slot) for duplicate detection across clips
    results = {}
    tiles = []
    img_tiles = []
    for cid in ids:
        f = tim_nguon(du_an, cid)
        jf = pt / (cid + ".json")
        if jf.exists() and not args.redo:
            old = norm(doc_json(jf))
            if old.get("desc"):
                print(_("  %s: đã phân tích, giữ nguyên (dùng --lam-lai để làm lại)", "  %s: already analysed, kept (use --redo to redo)") % cid)
                continue
        if f.suffix.lower() in IMAGE_EXT:
            from PIL import Image
            with Image.open(f) as im:
                im2 = im.convert("RGB")
                im2.thumbnail((360, 360))
                tf = pt / ("t_img_%s.jpg" % cid)
                im2.save(tf, quality=85)
            img_tiles.append((cid, tf))
            ghi_json(jf, {K("image"): cid, K("desc"): "", K("segments"): [{K("from"): 0, K("to"): 0, K("auto"): "ok", K("usable"): True, K("tag"): []}]})
            continue
        prev = D(du_an, "xem-nhe") / (cid + ".mp4")
        use = prev if prev.exists() else f
        info = thong_so(f)
        with timer("measure " + cid):
            slots = slot_metrics(use, info["dai"], step)
        for s in slots:
            s["auto"] = "ok"
            if s["luma"] < DARK:
                s["auto"] = "dark"
            elif s["motion"] > SHAKE:
                s["auto"] = "shaky"
        results[cid] = (f, use, info, slots)
    # duplicates between different clips (same view filmed twice): keep the first, mark later ones
    seen = []
    for cid in ids:
        if cid not in results:
            continue
        for s in results[cid][3]:
            if s["auto"] != "ok":
                continue
            for oc, oh in seen:
                if oc != cid and ham(s["hash"], oh) <= 3:
                    s["auto"] = "duplicate"
                    break
            else:
                seen.append((cid, s["hash"]))
    tot_ok = tot_all = 0
    for cid, (f, use, info, slots) in results.items():
        td = pt / ("tmp_" + cid)
        td.mkdir(exist_ok=True)
        with timer("tiles " + cid):
            jp = tile_frames(use, info["dai"], step, td)
        for k, s in enumerate(slots):
            s["jpg"] = jp[k] if k < len(jp) else None
        segs = []
        for s in slots:
            segs.append({K("from"): s["from"], K("to"): s["to"], K("auto"): s["auto"], K("usable"): s["auto"] == "ok", K("tag"): [],
                         "luma": s["luma"], "motion": s["motion"]})
            tot_all += 1
            tot_ok += s["auto"] == "ok"
            if s["auto"] == "ok" and s["jpg"]:
                tiles.append(("%s @%gs" % (cid, s["from"]), s["jpg"]))
        ghi_json(pt / (cid + ".json"), {K("clip"): cid, "seconds": round(info["dai"], 2), "size": "%dx%d" % (info["w"], info["h"]), K("desc"): "", K("segments"): segs})
    sheets = []
    if tiles:
        pre = str(pt / ("luoi" if chung.LANG != "en" else "sheet"))
        for old in pt.glob(Path(pre).name + "-*.jpg"):
            old.unlink()
        sheets += make_sheets(tiles, pre)
    if img_tiles:
        sheets += make_sheets([(c, p) for c, p in img_tiles], str(pt / ("luoi-anh" if chung.LANG != "en" else "sheet-photos")))
    import shutil
    for d in pt.glob("tmp_*"):
        shutil.rmtree(d, ignore_errors=True)
    for f in pt.glob("t_img_*.jpg"):
        f.unlink()
    print(_("XONG: %d đoạn 2 giây, %d đoạn dùng được (đã loại %d đoạn tối/rung/trùng bằng máy), %d ảnh, %d tấm lưới.",
            "DONE: %d two-second slots, %d usable (machine dropped %d dark/shaky/duplicate slots), %d photos, %d sheets.") % (tot_all, tot_ok, tot_all - tot_ok, len(img_tiles), len(sheets)))
    for s in sheets:
        print("  " + str(s))
    print(_("AI: MỞ XEM từng tấm lưới ở trên (đừng bắt AI đọc clip nào khác), rồi mở %s/<id>.json và điền \"%s\" (một câu cho cả clip), \"%s\" cho đoạn có thể dùng, đặt \"%s\": false cho đoạn có logo, tem giá, biển số, mặt người lạ. Xong chạy %s.",
            "AI: LOOK at each sheet above (do not read any other clip), then open %s/<id>.json and fill \"%s\" (one sentence per clip), \"%s\" on usable slots, and set \"%s\": false on slots with a logo, price tag, licence plate or a stranger's face. Then run %s.")
          % (pt.name, K("desc"), K("tag"), K("usable"), S("merge")))
    ghi_json(pt / "luoi-thoi-gian.json", {"steps": timer.ds})


if __name__ == "__main__":
    chung.run(main)
