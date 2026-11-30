# -*- coding: utf-8 -*-
"""Build engine (VN: dung.py, EN: build.py). One plan file -> 9:16 and 16:9 videos, with burned-in text, voice, music, -14 LUFS.

Commands
  draft   write a first plan from a text file (one card per line) and the analysed clips
  check   validate a plan only (no render)
  build   render (default)

Everything heavy is done here (ffmpeg, text, audio). The AI only writes the plan (or the line file for `draft`).
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import chung
chung.vao_venv()
from chung import (_, K, S, Loi, D, norm, ffmpeg, thong_so, doc_json, ghi_json, tim_nguon, la_anh, TYPES, FORMATS, SIZE, FPS)
import kiemchu

SEG_VERSION = 2   # bump when the segment encoding changes (the cache key includes it)
COLOR = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]   # every scene carries the SAME colour tags, otherwise ffmpeg re-builds the filter graph at a scene boundary and the text overlays vanish
LEAD = 0.10       # voice starts this long after the card starts
TAIL = 0.40       # pause after each voice sentence
MIN_CARD = 1.6


# ------------------------------------------------------------------ helpers
def as_list(x):
    return x if isinstance(x, list) else ([x] if x else [])


def plan_formats(plan):
    fs = []
    for f in as_list(plan.get("formats")) or ["9x16", "16x9"]:
        g = FORMATS.get(str(f).lower())
        if g and g not in fs:
            fs.append(g)
    return fs


def kiem_json(du_an):
    f = D(du_an, "kol") / "kiem.json"
    return doc_json(f) if f.exists() else {}


def voice_files(plan, du_an):
    """Map card index -> voice wav for the cards that have `say`, numbered in order of appearance (cau-01.wav ...)."""
    out = {}
    n = 0
    for i, c in enumerate(plan.get("cards") or []):
        if c.get("say"):
            n += 1
            out[i] = D(du_an, "giong") / ("cau-%02d.wav" % n)
    return out


_probe = {}


def probe(p):
    p = str(p)
    if p not in _probe:
        _probe[p] = thong_so(p) if not la_anh(p) else _img_size(p)
    return _probe[p]


def _img_size(p):
    Image, *_x = chung._pil()
    with Image.open(p) as im:
        from PIL import ImageOps
        im = ImageOps.exif_transpose(im)
        return {"dai": 0, "w": im.width, "h": im.height, "fps": 0}


# ------------------------------------------------------------------ plan loading and checking
def load_plan(path):
    p = norm(doc_json(path))
    return p


def card_scenes(card):
    sc = card.get("scene")
    if isinstance(sc, dict):
        return [sc]
    return [x for x in as_list(sc) if isinstance(x, dict)]


def card_durations(plan, du_an, errs=None):
    """Seconds of each card. Voice cards: voice length + lead + tail; others: `dur`."""
    vf = voice_files(plan, du_an)
    ds = []
    for i, c in enumerate(plan.get("cards") or []):
        d = None
        if i in vf and vf[i].exists():
            d = chung.wav_dai(vf[i]) + LEAD + TAIL
        if c.get("dur") is not None:
            try:
                d = max(float(c["dur"]), d or 0)
            except Exception:
                pass
        if d is None:
            d = 2.4 if not c.get("say") else len(c["say"]) / 14.0 + 0.5
        ds.append(max(MIN_CARD, d))
    return ds


def scene_alloc(card, total):
    """Split a card's duration across its scenes: scenes with explicit `dur` keep it, the rest share the remainder."""
    sc = card_scenes(card)
    fixed = sum(float(s["dur"]) for s in sc if s.get("dur") is not None)
    free = [s for s in sc if s.get("dur") is None]
    each = max(0.4, (total - fixed) / len(free)) if free else 0
    out = []
    for s in sc:
        out.append(float(s["dur"]) if s.get("dur") is not None else each)
    if free and fixed == 0:
        pass
    elif not free and out:
        out[-1] += max(0, total - sum(out))       # explicit durations too short: stretch the last one
    return out


def validate(plan, du_an):
    errs = []
    warns = []
    K_ = K
    if not plan.get("name"):
        errs.append(_("Thiếu \"%s\" (tên video, không dấu, không dấu cách).", "Missing \"%s\" (video name, no spaces).") % K_("name"))
    t = TYPES.get(str(plan.get("type", "")).lower())
    if not t:
        errs.append(_("\"%s\" phải là một trong: the-chu, long-tieng, kol, kol-tu-dong.", "\"%s\" must be one of: text-cards, voiceover, host, auto-host.") % K_("type"))
    lang = str(plan.get("language", "vi")).lower()[:2]
    if lang not in ("vi", "en"):
        errs.append(_("\"%s\" phải là vi hoặc en.", "\"%s\" must be vi or en.") % K_("language"))
    fs = plan_formats(plan)
    if not fs:
        errs.append(_("\"%s\" phải có doc và/hoặc ngang.", "\"%s\" must contain vertical and/or horizontal.") % K_("formats"))
    cards = plan.get("cards")
    if not isinstance(cards, list) or not cards:
        errs.append(_("\"%s\" phải là danh sách có ít nhất 1 thẻ.", "\"%s\" must be a list with at least 1 card.") % K_("cards"))
        return errs, warns
    vf = voice_files(plan, du_an)
    if t in ("voice", "host", "auto") and not vf:
        errs.append(_("Loại này cần lời đọc: điền \"%s\" cho từng thẻ.", "This type needs a voice-over: fill \"%s\" on each card.") % K_("say"))
    for i, v in vf.items():
        if not v.exists():
            errs.append(_("Thẻ %d: chưa có file giọng %s. Chạy %s trước.", "Card %d: voice file %s is missing. Run %s first.") % (i + 1, v.name, S("voice")))
    ds = card_durations(plan, du_an)
    kiem = kiem_json(du_an)
    host_sec = 0.0
    nhost = 0
    for i, c in enumerate(cards):
        n = i + 1
        sc = card_scenes(c)
        if not sc:
            errs.append(_("Thẻ %d: thiếu \"%s\" (clip/ảnh/kol).", "Card %d: missing \"%s\" (clip/image/host).") % (n, K_("scene")))
            continue
        alloc = scene_alloc(c, ds[i])
        if t == "cards" and not c.get("text"):
            errs.append(_("Thẻ %d: thiếu \"%s\" (chữ hiện lên).", "Card %d: missing \"%s\" (the text shown).") % (n, K_("text")))
        if c.get("text") and len(re.sub(r"\*", "", c["text"]).split()) > 9:
            warns.append(_("Thẻ %d: chữ hơi dài (>9 từ), nên ngắn lại.", "Card %d: text is long (>9 words), shorten it.") % n)
        for j, s in enumerate(sc):
            who = _("Thẻ %d cảnh %d", "Card %d scene %d") % (n, j + 1)
            kinds = [k for k in ("clip", "image", "host") if s.get(k)]
            if len(kinds) != 1:
                errs.append(_("%s: đúng MỘT trong \"%s\", \"%s\", \"%s\".", "%s: exactly ONE of \"%s\", \"%s\", \"%s\".") %
                            (who, K_("clip"), K_("image"), K_("host")))
                continue
            kind = kinds[0]
            try:
                f = tim_nguon(du_an, s[kind])
            except Loi as e:
                errs.append("%s: %s" % (who, e))
                continue
            if kind == "image" or la_anh(f):
                continue
            info = probe(f)
            sp = float(s.get("speed") or 1.0)
            if sp <= 0 or sp > 4:
                errs.append(_("%s: \"%s\" phải trong 0.1-4.", "%s: \"%s\" must be in 0.1-4.") % (who, K_("speed")))
                continue
            rng = None
            if kind == "host" and s.get("from") is None:
                kk = kiem.get(Path(f).stem) or kiem.get(Path(f).name)
                if not kk:
                    errs.append(_("%s: clip kol chưa kiểm. Chạy %s trước (hoặc điền \"%s\" và \"%s\").",
                                  "%s: host clip not checked yet. Run %s first (or set \"%s\" and \"%s\").") % (who, S("hostcheck"), K_("from"), K_("to")))
                    continue
                rng = (kk["from"], kk["to"])
                host_sec += alloc[j]
                nhost += 1
            else:
                if s.get("from") is None:
                    errs.append(_("%s: thiếu \"%s\" (giây bắt đầu trong clip).", "%s: missing \"%s\" (start second inside the clip).") % (who, K_("from")))
                    continue
                rng = (float(s["from"]), float(s["to"]) if s.get("to") is not None else info["dai"])
                if kind == "host":
                    host_sec += alloc[j]
                    nhost += 1
            need = alloc[j] * sp
            if rng[0] < -0.01 or rng[0] >= info["dai"] - 0.1:
                errs.append(_("%s: \"%s\"=%.1f nằm ngoài clip (dài %.1f giây).", "%s: \"%s\"=%.1f is outside the clip (%.1f s long).") % (who, K_("from"), rng[0], info["dai"]))
            elif rng[0] + need > min(rng[1], info["dai"]) + 0.08:
                errs.append(_("%s: cần %.1f giây hình từ giây %.1f nhưng đoạn dùng được chỉ tới giây %.1f. Chọn đoạn dài hơn, thêm cảnh, hoặc giảm \"%s\".",
                              "%s: needs %.1f s of picture from second %.1f but the usable range ends at %.1f. Use a longer range, add a scene, or lower \"%s\".")
                            % (who, need, rng[0], min(rng[1], info["dai"]), K_("speed")))
    if t == "host" and nhost == 0:
        errs.append(_("Loại kol cần ít nhất một cảnh \"%s\".", "Host videos need at least one \"%s\" scene.") % K_("host"))
    tot = sum(ds)
    if t == "cards" and not (8 <= tot <= 25):
        warns.append(_("Tổng %.1f giây, video thẻ chữ nên 8-25 giây.", "Total %.1f s; text-card videos should be 8-25 s.") % tot)
    if host_sec and tot and host_sec / tot > 0.55 and t == "host":
        warns.append(_("Người dẫn chiếm %.0f%% thời lượng, nên ≤ 50%% (phần còn lại là cảnh sản phẩm thật).", "The host is on screen %.0f%% of the time, aim for ≤ 50%% (the rest is real product shots).") % (100 * host_sec / tot))
    m = plan.get("music")
    mf = m.get("file") if isinstance(m, dict) else m
    if mf:
        p = Path(mf)
        if not p.is_absolute():
            p = Path(du_an) / mf
            if not p.exists():
                p = D(du_an, "nhac") / Path(mf).name
        if not p.exists():
            errs.append(_("Không thấy nhạc \"%s\". Chép nhạc bạn có quyền dùng vào thư mục nhac/.", "Music file \"%s\" not found. Copy music you have the right to use into the music/ folder.") % mf)
    elif t == "cards":
        warns.append(_("Chưa có nhạc: video sẽ im lặng.", "No music: the video will be silent."))
    # content rules and typos on every burned-in / spoken text
    items = []
    for i, c in enumerate(cards):
        if c.get("text"):
            items.append((_("thẻ %d chữ", "card %d text") % (i + 1), c["text"]))
        if c.get("say"):
            items.append((_("thẻ %d lời", "card %d voice") % (i + 1), c["say"]))
    profs = as_list(plan.get("rules"))
    if t in ("host", "auto") and "kol" not in profs:
        profs = profs + ["kol"]
    r = kiemchu.check(items, lang, profs, du_an)
    for x in r["block"]:
        errs.append(_("Luật nội dung: ", "Content rule: ") + x)
    for x in r["warn"][:25]:
        warns.append(x)
    plan["_asks"] = r["ask"]
    return errs, warns


# ------------------------------------------------------------------ scene rendering
def render_image(fp, W, H, dur, motion, focus, ra, tam):
    Image, ImageDraw, ImageFilter, ImageFont = chung._pil()
    from PIL import ImageOps
    im = ImageOps.exif_transpose(Image.open(fp)).convert("RGB")
    iw, ih = im.size
    cover = max(W / iw, H / ih)
    zmax = 1.14
    # pre-shrink huge photos so frames render fast (keep >= 1.3x the output size)
    if cover * 1.0 < 0.5:
        f = max(cover * 1.6, 0.0)
        if f < 1.0:
            im = im.resize((max(1, int(iw * f)), max(1, int(ih * f))), Image.LANCZOS)
            iw, ih = im.size
            cover = max(W / iw, H / ih)
    n = max(2, int(round(dur * FPS)))
    d = Path(tam) / ("f_" + chung.sha(fp, W, H, dur, motion))
    d.mkdir(parents=True, exist_ok=True)
    cx0, cy0 = (focus or [0.5, 0.5])[:2]
    for k in range(n):
        u = k / (n - 1)
        u = u * u * (3 - 2 * u)              # smooth start/stop
        z = 1.0 + (zmax - 1.0) * (u if motion in ("in", "left", "right", "up", "down") else (1 - u))
        if motion in ("left", "right", "up", "down"):
            z = 1.12
        s = cover * z
        vw, vh = W / s, H / s
        cx, cy = cx0 * iw, cy0 * ih
        span_x, span_y = max(0, iw - vw), max(0, ih - vh)
        if motion == "left":
            cx = (iw - vw / 2) - u * span_x
        elif motion == "right":
            cx = vw / 2 + u * span_x
        elif motion == "up":
            cy = (ih - vh / 2) - u * span_y
        elif motion == "down":
            cy = vh / 2 + u * span_y
        cx = min(max(cx, vw / 2), iw - vw / 2)
        cy = min(max(cy, vh / 2), ih - vh / 2)
        a = 1.0 / s
        fr = im.transform((W, H), Image.AFFINE, (a, 0, cx - vw / 2, 0, a, cy - vh / 2), resample=Image.BICUBIC)
        fr.save(d / ("f%04d.jpg" % k), quality=94)
    ffmpeg(["-framerate", FPS, "-i", str(d / "f%04d.jpg"), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-r", FPS, "-an"] + COLOR + [ra], han=300)
    import shutil
    shutil.rmtree(d, ignore_errors=True)


def render_scene(plan, du_an, s, alloc, fmt, tam, kiem):
    """Render ONE scene to a silent 30 fps mp4 (cached). Returns path."""
    W, H = SIZE[fmt]
    kind = "clip" if s.get("clip") else ("image" if s.get("image") else "host")
    f = tim_nguon(du_an, s[kind])
    st = f.stat()
    key = chung.sha(json.dumps(s, sort_keys=True, ensure_ascii=False), round(alloc, 3), fmt, st.st_size, int(st.st_mtime), SEG_VERSION)
    ra = Path(tam) / ("seg-%s.mp4" % key)
    if ra.exists() and ra.stat().st_size > 1000:
        return ra, True
    if kind == "image" or la_anh(f):
        render_image(f, W, H, alloc, s.get("motion") or "in", s.get("focus"), ra, tam)
        return ra, False
    info = probe(f)
    sp = float(s.get("speed") or 1.0)
    if s.get("from") is not None:
        ss = float(s["from"])
    else:
        kk = kiem.get(f.stem) or kiem.get(f.name)
        ss = float(kk["from"])
    need = alloc * sp
    cx, cy = (s.get("focus") or [0.5, 0.5])[:2]
    z = float(s.get("zoom") or 1.0)
    fit = str(s.get("fit") or "").lower()
    ratio = (info["w"] / info["h"]) / (W / H)
    base = "fps=%d" % FPS
    if sp != 1.0:
        base = "setpts=PTS/%g,fps=%d" % (sp, FPS)
    blur = fit in ("blur", "fit", "vua") or (fit not in ("cover", "crop") and ratio < 0.7)
    args = ["-ss", "%.3f" % ss, "-t", "%.3f" % need, "-i", f]
    if blur:
        g = chung.fit_blur_graph(W, H, base)
        args += ["-filter_complex", g, "-map", "[v]"]
    else:
        args += ["-vf", chung.vf_cover(info["w"], info["h"], W, H, cx, cy, z) + "," + base + ",format=yuv420p"]
    args += ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-r", FPS, "-t", "%.3f" % alloc] + COLOR + [ra]
    ffmpeg(args, han=400)
    return ra, False


# ------------------------------------------------------------------ audio
def build_audio(plan, du_an, ds, starts, tam, timer):
    """Voice track + music (ducked) -> loudnorm -14 LUFS. Returns the wav path (48 kHz stereo)."""
    T = sum(ds)
    sr = 48000
    import array
    vf = voice_files(plan, du_an)
    tam = Path(tam)
    voice = None
    if vf:
        voice = array.array("h", [0]) * int((T + 0.5) * sr)
        for i, p in vf.items():
            if not p.exists():
                continue
            r, a = chung.doc_pcm(p)
            if r != sr:
                raise Loi(_("File giọng %s phải 48 kHz (chạy lại %s).", "Voice file %s must be 48 kHz (run %s again).") % (p.name, S("voice")))
            o = int((starts[i] + LEAD) * sr)
            for k in range(len(a)):
                if o + k < len(voice):
                    voice[o + k] = a[k]
        chung.ghi_pcm(tam / "loi.wav", sr, voice)
    m = plan.get("music")
    mf, mdb, mfrom = None, None, 0.0
    if isinstance(m, dict):
        mf, mdb, mfrom = m.get("file"), m.get("db"), float(m.get("from") or 0)
    elif m:
        mf = m
    mix = tam / "mix.wav"
    if mf:
        p = Path(mf)
        if not p.is_absolute():
            p = Path(du_an) / mf
            if not p.exists():
                p = D(du_an, "nhac") / Path(mf).name
        mdb = mdb if mdb is not None else (-15 if voice is not None else 0)
        fo = max(0.0, T - 1.6)
        mchain = "[%s:a]volume=%gdB,afade=t=in:d=0.6,afade=t=out:st=%.2f:d=1.6,aformat=sample_rates=48000:channel_layouts=mono[m]"
        if voice is not None:
            g = ("[0:a]aformat=sample_rates=48000:channel_layouts=mono,asplit=2[v1][v2];" + mchain % ("1", mdb, fo) +
                 ";[m][v2]sidechaincompress=threshold=0.015:ratio=9:attack=15:release=450[md];[v1][md]amix=inputs=2:duration=first:dropout_transition=0,volume=2[o]")
            ffmpeg(["-i", tam / "loi.wav", "-stream_loop", "-1", "-ss", mfrom, "-i", p, "-filter_complex", g, "-map", "[o]", "-t", "%.3f" % T,
                    "-c:a", "pcm_s16le", mix], han=400)
        else:
            g = mchain % ("0", mdb, fo) + ";[m]anull[o]"
            ffmpeg(["-stream_loop", "-1", "-ss", mfrom, "-i", p, "-filter_complex", g, "-map", "[o]", "-t", "%.3f" % T, "-c:a", "pcm_s16le", mix], han=400)
    elif voice is not None:
        ffmpeg(["-i", tam / "loi.wav", "-t", "%.3f" % T, "-c:a", "pcm_s16le", mix], han=120)
    else:
        ffmpeg(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "%.3f" % T, "-c:a", "pcm_s16le", mix], han=60)
    out = tam / "audio.wav"
    mm = chung.do_loudnorm(str(mix))
    if mm and float(mm.get("input_i", "-99")) > -60:
        chung.loudnorm_cuoi(str(mix), str(out))
    else:
        ffmpeg(["-i", mix, "-ac", "2", "-c:a", "pcm_s16le", out], han=120)
    return out


def auto_position(plan, du_an, card, dur, fmt, tam, txt, kind, seg):
    """Pick tren/giua/duoi so the text does not cover a face (needs OpenCV; otherwise the default place)."""
    default = "tren" if kind == "card" else "duoi"
    if not seg:
        return default
    p, a = seg
    jpg = Path(tam) / ("face-%s.jpg" % chung.sha(p, fmt))
    try:
        ffmpeg(["-ss", "%.2f" % (min(a, 4.0) * 0.5), "-i", p, "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4", jpg], han=60)
    except Loi:
        return default
    faces = chung.faces_in(jpg)
    if faces is None:
        return default
    W, H = SIZE[fmt]
    order = [default] + [x for x in ("tren", "duoi", "giua") if x != default]
    best = (9.0, default)
    for pos in order:
        info = chung.draw_text(txt, fmt, Path(tam) / "probe.png", kind, pos)
        o = chung.overlap_frac(info["rect"], faces, W, H)
        if o < 0.02:
            return pos
        if o < best[0]:
            best = (o, pos)
    return best[1]


# ------------------------------------------------------------------ build
def build_format(plan, du_an, fmt, ds, starts, audio, tam, timer, kiem, giu=False):
    W, H = SIZE[fmt]
    tam = Path(tam)
    ten = plan["name"]
    segs = []
    seg_of = {}
    cached = 0
    with timer("render scenes %s" % fmt):
        for i, c in enumerate(plan["cards"]):
            alloc = scene_alloc(c, ds[i])
            for j, (s, a) in enumerate(zip(card_scenes(c), alloc)):
                p, hit = render_scene(plan, du_an, s, a, fmt, tam, kiem)
                cached += 1 if hit else 0
                segs.append(p)
                if j == 0:
                    seg_of[i] = (p, a)
    print(_("  (dùng lại %d/%d cảnh đã dựng)", "  (reused %d/%d cached scenes)") % (cached, len(segs)))
    lst = tam / ("list-%s.txt" % fmt)
    lst.write_text("".join("file '%s'\n" % str(p).replace("\\", "/").replace("'", "'\\''") for p in segs), encoding="utf-8")
    vid = tam / ("video-%s.mp4" % fmt)
    with timer("concat %s" % fmt):
        ffmpeg(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], han=300)
    # text overlays
    boxes = []
    pngs = []
    lang = str(plan.get("language", "vi")).lower()[:2]
    cap_words = 5 if lang == "vi" else 4
    with timer("draw text %s" % fmt):
        for i, c in enumerate(plan["cards"]):
            t0, t1 = starts[i], starts[i] + ds[i]
            txt = c.get("text")
            pos = c.get("position")
            t_ = TYPES[str(plan["type"]).lower()]
            if t_ == "cards":
                if txt:
                    png = tam / ("txt-%s-%02d.png" % (fmt, i))
                    pos = pos or auto_position(plan, du_an, c, ds[i], fmt, tam, txt, "card", seg_of.get(i))
                    info = chung.draw_text(txt, fmt, png, "card", pos)
                    pngs.append((png, t0 + 0.10, t1))
                    boxes.append({"t0": round(t0 + 0.10, 2), "t1": round(t1, 2), "text": re.sub(r"\*", "", txt), "rect": info["rect"], "kind": "card", "size": info["size"]})
            else:
                src = txt if txt else c.get("say")
                if not src:
                    continue
                if txt and not c.get("say"):
                    chunks = [(txt, t0 + 0.1, t1 - 0.05)]
                else:
                    ch = chung.chia_cum(src, cap_words)
                    vdur = max(0.5, ds[i] - LEAD - TAIL)
                    wts = [max(3, len(x)) for x in ch]
                    tot = float(sum(wts))
                    cur = t0 + LEAD
                    chunks = []
                    for k, (x, w) in enumerate(zip(ch, wts)):
                        d_ = vdur * w / tot
                        chunks.append((x, cur, cur + d_ + (TAIL if k == len(ch) - 1 else 0)))
                        cur += d_
                pos_c = pos or auto_position(plan, du_an, c, ds[i], fmt, tam, max(chunks, key=lambda z: len(z[0]))[0], "caption", seg_of.get(i))
                for k, (x, a, b) in enumerate(chunks):
                    png = tam / ("cap-%s-%02d-%02d.png" % (fmt, i, k))
                    info = chung.draw_text(x, fmt, png, "caption", pos_c)
                    pngs.append((png, a, b))
                    boxes.append({"t0": round(a, 2), "t1": round(b, 2), "text": re.sub(r"\*", "", x), "rect": info["rect"], "kind": "caption", "size": info["size"]})
    T = sum(ds)
    ra = Path(du_an) / D(du_an, "xuat").name / ("%s-%s.mp4" % (ten, fmt))
    ra.parent.mkdir(parents=True, exist_ok=True)
    args = ["-i", vid, "-i", audio]
    for p, a, b in pngs:
        args += ["-i", p]
    if pngs:
        g = []
        prev = "[0:v]"
        for k, (p, a, b) in enumerate(pngs):
            lab = "[o%d]" % k if k < len(pngs) - 1 else "[vo]"
            g.append("%s[%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)':format=auto%s" % (prev, k + 2, a, b, lab))
            prev = lab
        args += ["-filter_complex", ";".join(g), "-map", "[vo]"]
    else:
        args += ["-map", "0:v"]
    args += ["-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", FPS,
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", "%.3f" % T, "-movflags", "+faststart", ra]
    with timer("encode %s" % fmt):
        ffmpeg(args, han=900)
    info = thong_so(ra)
    ghi_json(Path(du_an) / D(du_an, "xuat").name / ("%s-%s.dung.json" % (ten, fmt)), {
        "name": ten, "type": plan["type"], "language": lang, "format": fmt, "w": W, "h": H, "duration": round(info["dai"], 2),
        "cards": [{"start": round(starts[i], 2), "dur": round(ds[i], 2), "text": c.get("text"), "say": c.get("say")} for i, c in enumerate(plan["cards"])],
        "text_boxes": boxes, "rules": as_list(plan.get("rules"))})
    return ra, info


def cmd_build(a):
    du_an = chung.du_an_tu_dong(a.du_an)
    plan_p = Path(a.plan)
    if not plan_p.is_absolute() and not plan_p.exists():
        plan_p = D(du_an, "ke-hoach") / a.plan
    plan = load_plan(plan_p)
    errs, warns = validate(plan, du_an)
    for w in warns:
        print(_("  CHÚ Ý: ", "  NOTE: ") + w)
    chung.bao_loi(errs, str(plan_p))
    asks = plan.get("_asks") or []
    if asks:
        print(_("  CẦN XÁC NHẬN VỚI NGƯỜI DÙNG (không chặn dựng):", "  TO CONFIRM WITH THE USER (does not block the build):"))
        for x in asks[:12]:
            print("    - " + x)
    if a.kiem:
        print(_("Kế hoạch hợp lệ.", "Plan is valid."))
        return
    timer = chung.Dong()
    fs = plan_formats(plan)
    if a.kho:
        fs = [FORMATS[x] for x in a.kho.split(",") if x in FORMATS]
    ds = card_durations(plan, du_an)
    starts = []
    t = 0.0
    for d in ds:
        starts.append(t)
        t += d
    tam = D(du_an, "tam") / ("dung-" + plan["name"])
    tam.mkdir(parents=True, exist_ok=True)
    kiem = kiem_json(du_an)
    print(_("Dựng '%s' (%s, %.1f giây, %s)", "Building '%s' (%s, %.1f s, %s)") % (plan["name"], plan["type"], t, "+".join(fs)))
    with timer("audio"):
        audio = build_audio(plan, du_an, ds, starts, tam, timer)
    outs = []
    for fmt in fs:
        ra, info = build_format(plan, du_an, fmt, ds, starts, audio, tam, timer, kiem)
        outs.append(ra)
        print(_("  XONG %s: %dx%d, %.1f giây, %.1f MB", "  DONE %s: %dx%d, %.1f s, %.1f MB") % (ra, info["w"], info["h"], info["dai"], ra.stat().st_size / 1e6))
    ghi_json(D(du_an, "xuat") / (plan["name"] + ".thoi-gian.json"), {"steps": timer.ds, "total": round(sum(x for _n, x in timer.ds), 1)})
    if not a.giu_tam:
        import shutil
        for f in tam.glob("txt-*.png"):
            f.unlink()
        for f in tam.glob("cap-*.png"):
            f.unlink()
    print(_("Bước tiếp: python %s <video> (soát video).", "Next: python %s <video> (check the video).") % S("checkvideo"))


# ------------------------------------------------------------------ draft
def usable_ranges(du_an, ids):
    """Usable ranges [(id, from, to, tags, is_image)] from analysis files (or whole clips with 0.4 s margins when not analysed)."""
    rs = []
    for cid in ids:
        f = tim_nguon(du_an, cid)
        stem = f.stem
        if la_anh(f):
            rs.append({"id": stem, "from": 0.0, "to": 0.0, "tags": [], "image": True, "cursor": 0.0})
            continue
        pa = D(du_an, "phan-tich") / (stem + ".json")
        info = thong_so(f)
        if pa.exists():
            pt = norm(doc_json(pa))
            segs = sorted([d for d in (pt.get("segments") or []) if d.get("usable", True) is not False], key=lambda d: float(d["from"]))
            cur = None
            for d in segs:
                a, b = float(d["from"]), float(d["to"])
                tg = list(d.get("tag") or [])
                if cur and abs(cur["to"] - a) < 0.05:
                    cur["to"] = b
                    cur["tags"] = sorted(set(cur["tags"]) | set(tg))
                else:
                    cur = {"id": stem, "from": a, "to": b, "tags": tg, "image": False}
                    rs.append(cur)
        else:
            rs.append({"id": stem, "from": 0.4, "to": max(0.5, info["dai"] - 0.4), "tags": [], "image": False})
    for r in rs:
        r["cursor"] = r["from"]
    return rs


def cmd_draft(a):
    du_an = chung.du_an_tu_dong(a.du_an)
    lines = []
    for ln in Path(a.lines).read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        tags = []
        if "|" in ln:
            ln, tg = ln.rsplit("|", 1)
            tags = [x.strip().lower() for x in tg.split(",") if x.strip()]
        lines.append((ln.strip(), tags))
    t = TYPES[a.type.lower()]
    ids = [x.strip() for x in a.clips.split(",")] if a.clips else sorted(p.stem for p in D(du_an, "source").iterdir() if p.suffix.lower() in chung.VIDEO_EXT | chung.IMAGE_EXT)
    rs = usable_ranges(du_an, ids)
    if not rs:
        raise Loi(_("Không có clip/ảnh nào trong source/.", "No clips/images in source/."))
    cards = []
    last = None
    motions = ["in", "left", "out", "right"]
    mi = 0
    vf = {}
    n = 0
    for i, (txt, tags) in enumerate(lines):
        c = {}
        if t == "cards":
            c["text"] = txt
            need = float(a.card_dur)
            c["dur"] = need
        else:
            c["say"] = txt
            n += 1
            wp = D(du_an, "giong") / ("cau-%02d.wav" % n)
            need = (chung.wav_dai(wp) + LEAD + TAIL) if wp.exists() else (len(txt) / 14.0 + 0.5)
        pieces = 1 if need <= 4.3 else int(math.ceil(need / 3.6))
        each = need / pieces
        sc = []
        for _p in range(pieces):
            pick = None
            for want in (True, False):
                for r in rs:
                    if r["image"]:
                        ok = True
                    else:
                        ok = r["to"] - r["cursor"] >= each + 0.1
                    if ok and r["id"] != last and (not want or (tags and set(tags) & set(r["tags"]))):
                        pick = r
                        break
                if pick:
                    break
            if pick is None:
                for r in rs:
                    if r["image"] or r["to"] - r["cursor"] >= each + 0.1:
                        pick = r
                        break
            if pick is None:
                pick = max(rs, key=lambda r: r["to"] - r["cursor"])
            if pick["image"]:
                sc.append({"image": pick["id"], "motion": motions[mi % 4]})
                mi += 1
            else:
                sc.append({"clip": pick["id"], "from": round(pick["cursor"], 2), "to": round(pick["to"], 2)})
                pick["cursor"] += each + 0.25
            last = pick["id"]
            # rotate so the next card prefers another clip
            rs.append(rs.pop(rs.index(pick)))
        c["scene"] = sc[0] if len(sc) == 1 else sc
        cards.append(c)
    plan = {"name": a.name, "type": a.type, "language": a.lang, "formats": (["vertical", "horizontal"] if chung.LANG == "en" else ["doc", "ngang"]), "cards": cards}
    if a.music:
        plan["music"] = a.music
    if a.rules:
        plan["rules"] = [x for x in a.rules.split(",") if x]
    out = D(du_an, "ke-hoach") / (a.name + ".json")
    # write with the pack-language key names
    def show(x):
        if isinstance(x, dict):
            return {K(k) if k in chung.KEY else k: show(v) for k, v in x.items()}
        if isinstance(x, list):
            return [show(v) for v in x]
        return x
    ghi_json(out, show(plan))
    print(_("Đã viết kế hoạch nháp: %s (%d thẻ). Mở file, sửa chữ/cảnh nếu cần, rồi chạy %s.", "Draft plan written: %s (%d cards). Open it, adjust text/scenes if needed, then run %s.") % (out, len(cards), S("build")))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("build", help="render")
    c = sub.add_parser("check", help="validate only")
    d = sub.add_parser("draft", help="draft a plan")
    for p in (b, c):
        p.add_argument("plan")
        p.add_argument("--du-an", "--project", dest="du_an")
        p.add_argument("--kho", "--formats", dest="kho", help="9x16,16x9 (default: the plan's formats)")
        p.add_argument("--giu-tam", "--keep-tmp", dest="giu_tam", action="store_true")
    b.set_defaults(kiem=False)
    c.set_defaults(kiem=True)
    d.add_argument("--du-an", "--project", dest="du_an")
    d.add_argument("--name", "--ten", dest="name", required=True)
    d.add_argument("--type", "--loai", dest="type", required=True)
    d.add_argument("--lang", "--ngon-ngu", dest="lang", default="vi")
    d.add_argument("--lines", "--loi", dest="lines", required=True, help="text file: one card per line, optional '| tag1,tag2'")
    d.add_argument("--clips", help="comma list of source ids (default: all in source/)")
    d.add_argument("--music", "--nhac", dest="music")
    d.add_argument("--rules", "--luat", dest="rules", help="e.g. noi-that")
    d.add_argument("--card-dur", type=float, default=2.5)
    args = ap.parse_args()
    if args.cmd in (None, "build", "check") and args.cmd is None:
        ap.print_help()
        return
    if args.cmd == "draft":
        cmd_draft(args)
    else:
        cmd_build(args)


if __name__ == "__main__":
    chung.run(main)
