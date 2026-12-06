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
    g = D(du_an, "giong")
    try:   # 03/12/2026: giong/cau-NN.wav có thể là của video KHÁC (lời khác) -> trước đây dựng ra nhầm giọng mà không báo
        so = {x["file"]: " ".join(str(x.get("text", "")).split()) for x in doc_json(g / "so.json").get("sentences", [])} if (g / "so.json").exists() else {}
    except Exception:
        so = {}
    sai = []
    for i, c in enumerate(plan.get("cards") or []):
        if c.get("say"):
            n += 1
            p = g / ("cau-%02d.wav" % n)
            say = " ".join(str(c["say"]).split())
            if so and p.name in so and so[p.name] != say:
                alt = g / "theo-loi" / (chung.khoa_loi(c["say"]) + ".wav")
                if alt.exists():
                    p = alt
                else:
                    sai.append(p.name)
            out[i] = p
    if sai:
        raise Loi(_("Giọng %s trong giong/ là của video khác (lời khác với kế hoạch này). Tạo lại giọng cho đúng lời của video này (giong.py với tệp lời của nó) rồi dựng lại.",
                    "Voice %s in voice/ belongs to another video (its text differs from this plan). Make the voice again for this video's lines (voice.py with its line file), then build again.") % ", ".join(sai))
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
SCHEMA = 5          # version of the .dung.json written next to each video (check-video reads it)


def load_plan(path):
    """Read a plan (either key language) and clean the markdown an AI leaves in `text`/`say` (**bold**, _x_, `x`, #, "*word*," ...).
    What was changed is kept in plan["_md"] so check/build can tell the author."""
    p = norm(doc_json(path))
    fixes = []
    for i, c in enumerate(p.get("cards") or []):
        if not isinstance(c, dict):
            continue
        for k in ("text", "say"):
            if isinstance(c.get(k), str):
                new = chung.lam_sach_md(c[k])
                if new != " ".join(c[k].split()):
                    fixes.append((i + 1, k, c[k], new, chung.md_loi(c[k])))
                    c[k] = new
    p["_md"] = fixes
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


def scene_table(plan, du_an, ds, kiem=None):
    """One row per scene with the real source seconds it uses: {card, scene, kind, id, t0, t1, frm, to, speed, in_source, allow_repeat, allow_other_set}.
    Used to catch off-topic clips (other set) and the same piece of a clip used twice (overlapping seconds)."""
    kiem = kiem if kiem is not None else kiem_json(du_an)
    rows = []
    t = 0.0
    src = D(du_an, "source")
    for i, c in enumerate(plan.get("cards") or []):
        al = scene_alloc(c, ds[i])
        tt = t
        for j, (s, a) in enumerate(zip(card_scenes(c), al)):
            kind = "clip" if s.get("clip") else ("image" if s.get("image") else ("host" if s.get("host") else None))
            if kind:
                try:
                    f = tim_nguon(du_an, s[kind])
                except Loi:
                    f = None
                if f is not None:
                    row = {"card": i + 1, "scene": j + 1, "kind": kind, "id": f.stem, "t0": round(tt, 2), "t1": round(tt + a, 2),
                           "in_source": Path(f).parent == src, "allow_repeat": bool(s.get("allow_repeat")), "allow_other_set": bool(s.get("allow_other_set"))}
                    if kind != "image" and not la_anh(f):
                        sp = float(s.get("speed") or 1.0)
                        ss = None
                        if s.get("from") is not None:
                            ss = float(s["from"])
                        else:
                            kk = kiem.get(f.stem) or kiem.get(f.name)
                            if kk:
                                ss = float(kk["from"])
                        if ss is not None:
                            row.update({"frm": round(ss, 2), "to": round(ss + a * sp, 2), "speed": sp})
                    rows.append(row)
            tt += a
        t += ds[i]
    return rows


def check_sets_repeats(plan, du_an, rows, t):
    """Errors/warnings: clips outside the video's set; the same piece of a clip used twice."""
    errs, warns = [], []
    cho_ngoai = bool(plan.get("allow_other_set")) and plan.get("allow_other_set") is not False
    e, w, _used = chung.kiem_bo(du_an, rows, plan.get("set"), cho_ngoai)
    errs += e
    warns += w
    cho_lap = bool(plan.get("allow_repeat"))
    for a, b, d in chung.trung_doan(rows):
        if d < 0:
            what = _("trùng %.1f giây (giây %.1f-%.1f)", "%.1f s overlap (seconds %.1f-%.1f)") % (-d, max(a["frm"], b["frm"]), min(a["to"], b["to"]))
        else:
            what = _("chỉ cách nhau %.1f giây trong clip gốc (giây %.1f-%.1f và %.1f-%.1f), trông như cùng một cảnh",
                     "only %.1f s apart in the source clip (seconds %.1f-%.1f and %.1f-%.1f), it looks like the same shot") % (d, a["frm"], a["to"], b["frm"], b["to"])
        msg = _("Cảnh lặp: thẻ %d cảnh %d và thẻ %d cảnh %d cùng dùng %s, %s. Đổi một cảnh sang đoạn/clip khác chưa dùng (cách ít nhất %.0f giây), hoặc nếu cố ý đặt \"%s\": true.",
                "Repeated shot: card %d scene %d and card %d scene %d both use %s, %s. Switch one to an unused range/clip (at least %.0f s away), or set \"%s\": true if you mean it.") % (
            a["card"], a["scene"], b["card"], b["scene"], a["id"], what, chung.REPEAT_GAP, K("allow_repeat"))
        if cho_lap or a.get("allow_repeat") or b.get("allow_repeat"):
            continue
        errs.append(msg)
    # host clips are often few and reused on purpose (different zoom): only a note
    hs = [r for r in rows if r.get("kind") == "host" and r.get("frm") is not None]
    n = 0
    for i in range(len(hs)):
        for j in range(i + 1, len(hs)):
            if hs[i]["id"] == hs[j]["id"] and min(hs[i]["to"], hs[j]["to"]) - max(hs[i]["frm"], hs[j]["frm"]) > 0.25:
                n += 1
    if n and t == "host" and not cho_lap:
        warns.append(_("Người dẫn: %d cặp cảnh dùng lại cùng đoạn clip người dẫn. Nếu ít clip thì đổi phóng/tâm khác nhau; nếu cố ý, đặt \"%s\": true.",
                       "Host: %d pairs of scenes reuse the same piece of a host clip. If clips are few, vary zoom/focus; if intended, set \"%s\": true.") % (n, K("allow_repeat")))
    return errs, warns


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
    try:
        rows = scene_table(plan, du_an, ds, kiem)
        e2, w2 = check_sets_repeats(plan, du_an, rows, t)
        errs += e2
        warns += w2
    except Exception as ex:                     # never let the new checks hide the old ones
        warns.append("scene check: %s" % ex)
    for (n_, k_, old_, new_, why) in plan.get("_md") or []:
        warns.append(_("Thẻ %d %s: có ký hiệu thừa (%s); máy đã tự làm sạch: «%s» -> «%s».", "Card %d %s: stray markup (%s); cleaned automatically: «%s» -> «%s».")
                     % (n_, K_(k_), "; ".join(why) or "markdown", old_, new_))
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


# ------------------------------------------------------------------ text contrast
BG_SCALE = 6          # the background frames used to judge contrast are the picture reduced 6x (4 per second)
BG_FPS = 4
BAND_TP = 3.6         # band is added when the text would have less contrast than this over the picture (check-video demands >= 3.0)


def bg_frames(vid, fmt, tam):
    """The silent picture as small gray frames (ONE ffmpeg): [(t, gray image)]. None when it cannot be made (then no band is judged)."""
    W, H = SIZE[fmt]
    d = Path(tam) / ("bg-" + fmt)
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("b*.jpg"):
        f.unlink()
    try:
        ffmpeg(["-i", vid, "-an", "-vf", "fps=%d,scale=%d:%d:flags=area" % (BG_FPS, W // BG_SCALE, H // BG_SCALE), "-q:v", "3", str(d / "b%05d.jpg")], han=300)
    except Loi:
        return None
    Image = chung._pil()[0]
    out = []
    for k, f in enumerate(sorted(d.glob("b*.jpg"))):
        with Image.open(f) as im:
            out.append((k / float(BG_FPS), im.convert("L").copy()))
    import shutil
    shutil.rmtree(d, ignore_errors=True)
    return out


def bg_contrast(bg, rect, a, b, hl, kieu):
    """Worst contrast ratio of the text colour over the picture just around the text between a and b seconds (None = not measured)."""
    if not bg:
        return None
    fr = [g for t, g in bg if a - 0.13 <= t < b] or [min(bg, key=lambda x: abs(x[0] - (a + b) / 2))[1]]
    worst = None
    for g in fr:
        m = chung.trung_vi(chung.vung_nen(g, rect, BG_SCALE))
        if m is not None:
            L = chung.luma_l(m)
            worst = L if worst is None else max(worst, L)
    if worst is None:
        return None
    lt = chung.TEXT_L["vang"] if (kieu == "card" or hl) else chung.TEXT_L["trang"]
    return chung.tuong_phan(lt, worst)


def draw_checked(txt, fmt, png, kieu, pos, a, b, bg):
    """Draw the text; when the picture behind it is too bright for it (white text on a white table), draw it again on a dark band."""
    info = chung.draw_text(txt, fmt, png, kieu, pos)
    tp = bg_contrast(bg, info["rect"], a, b, info["hl"], kieu)
    info["nen"] = False
    if tp is not None and tp < BAND_TP:
        info = chung.draw_text(txt, fmt, png, kieu, pos, nen=True)
        info["nen"] = True
    info["tp_goc"] = None if tp is None else round(tp, 2)
    return info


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
    has_text = any(c.get("text") or c.get("say") for c in plan["cards"])
    bg = None
    if has_text:
        with timer("measure background %s" % fmt):
            bg = bg_frames(vid, fmt, tam)

    def add_box(x, a, b, info, kind):
        boxes.append({"t0": round(a, 2), "t1": round(b, 2), "text": chung.chu_tron(x), "drawn": info["drawn"], "rect": info["rect"], "kind": kind,
                      "size": info["size"], "hl": info["hl"], "band": bool(info["nen"]), "contrast_raw": info["tp_goc"]})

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
                    info = draw_checked(txt, fmt, png, "card", pos, t0 + 0.10, t1, bg)
                    pngs.append((png, t0 + 0.10, t1))
                    add_box(txt, t0 + 0.10, t1, info, "card")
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
                    info = draw_checked(x, fmt, png, "caption", pos_c, a, b, bg)
                    pngs.append((png, a, b))
                    add_box(x, a, b, info, "caption")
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
    rows = scene_table(plan, du_an, ds, kiem)
    used_set = chung.kiem_bo(du_an, rows, plan.get("set"), True)[2]
    ghi_json(Path(du_an) / D(du_an, "xuat").name / ("%s-%s.dung.json" % (ten, fmt)), {
        "name": ten, "type": plan["type"], "language": lang, "format": fmt, "w": W, "h": H, "duration": round(info["dai"], 2),
        "cards": [{"start": round(starts[i], 2), "dur": round(ds[i], 2), "text": c.get("text"), "say": c.get("say")} for i, c in enumerate(plan["cards"])],
        "text_boxes": boxes, "rules": as_list(plan.get("rules")), "schema": SCHEMA, "set": used_set, "scenes": rows,
        "allow_repeat": bool(plan.get("allow_repeat")), "allow_other_set": bool(plan.get("allow_other_set"))})
    return ra, info


def cmd_build(a):
    du_an = chung.du_an_tu_dong(a.du_an)
    plan_p = chung.tim_tep(du_an, a.plan, "ke-hoach")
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
    lp = chung.tim_tep(du_an, a.lines, "ke-hoach")   # relative to the project, whatever folder the command runs from
    if not lp.exists():
        raise Loi(_("Không thấy tệp lời %s (tính từ thư mục dự án %s).", "Cannot find the lines file %s (looked from the project folder %s).") % (a.lines, du_an))
    for ln in lp.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        tags = []
        if "|" in ln:
            ln, tg = ln.rsplit("|", 1)
            tags = [x.strip().lower() for x in tg.split(",") if x.strip()]
        lines.append((chung.lam_sach_md(ln.strip()), tags))
    t = TYPES[a.type.lower()]
    sets = chung.tat_ca_bo(du_an)
    if a.clips:
        ids = [x.strip() for x in a.clips.split(",")]
        bo = (a.bo or "").lower() or None
        if not bo:
            bs = sorted({chung.bo_cua(du_an, i).lower() for i in ids})
            if len(bs) > 1:
                raise Loi(_("--clips lấy từ %d bộ khác nhau (%s). Một video chỉ dùng MỘT bộ: chọn bộ rồi thêm --bo <tên-bộ>.", "--clips come from %d different sets (%s). One video uses ONE set: pick it and add --set <name>.") % (len(bs), ", ".join(bs)))
            bo = bs[0] if bs else None
    else:
        bo = (a.bo or "").lower() or None
        if not bo:
            if len(sets) > 1:
                raise Loi(_("source/ có %d bộ clip khác chủ đề (%s). Một video chỉ dùng MỘT bộ: hỏi người dùng video này về bộ nào rồi thêm --bo <tên-bộ>.",
                            "source/ holds %d sets of clips about different topics (%s). One video uses ONE set: ask the user which set this video is about, then add --set <name>.")
                          % (len(sets), ", ".join("%s (%d)" % (k, len(v)) for k, v in sorted(sets.items()))))
            bo = next(iter(sets), None)
        if bo and bo not in {k.lower() for k in sets}:
            raise Loi(_("Không có bộ \"%s\" trong source/. Các bộ có: %s.", "There is no set \"%s\" in source/. Sets available: %s.") % (bo, ", ".join(sorted(sets)) or "-"))
        ids = sorted(i for k, v in sets.items() if k.lower() == bo for i in v)
    if bo:
        out_set = [i for i in ids if chung.bo_cua(du_an, i).lower() != bo]
        if out_set:
            raise Loi(_("Các clip %s không thuộc bộ \"%s\". Bỏ chúng khỏi --clips (hoặc bỏ --clips để lấy cả bộ).", "Clips %s do not belong to set \"%s\". Drop them from --clips (or drop --clips to take the whole set).") % (", ".join(out_set), bo))
    rs = usable_ranges(du_an, ids)
    if not rs:
        raise Loi(_("Không có clip/ảnh nào trong source/.", "No clips/images in source/."))
    allow_rep = bool(getattr(a, "allow_repeat", False))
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
                if not allow_rep:
                    raise Loi(_("Hết đoạn chưa dùng trong bộ \"%s\" để giữ mỗi cảnh không lặp (thẻ %d cần %.1f giây). Thêm clip vào bộ, rút bớt lời/thẻ, hoặc chấp nhận cảnh lặp bằng --cho-phep-lap.",
                                "Not enough unused footage left in set \"%s\" to keep every shot unique (card %d needs %.1f s). Add clips to the set, shorten the script, or accept repeats with --allow-repeat.") % (bo or "-", i + 1, each))
                for r in rs:
                    r["cursor"] = r["from"]            # repeats were allowed: start the footage again
                pick = max(rs, key=lambda r: r["to"] - r["cursor"])
            if pick["image"]:
                sc.append({"image": pick["id"], "motion": motions[mi % 4]})
                mi += 1
            else:
                sc.append({"clip": pick["id"], "from": round(pick["cursor"], 2), "to": round(pick["to"], 2)})
                pick["cursor"] += each + chung.REPEAT_GAP + 0.05          # leave a gap so a second use of this clip never looks like the same shot
            last = pick["id"]
            # rotate so the next card prefers another clip
            rs.append(rs.pop(rs.index(pick)))
        c["scene"] = sc[0] if len(sc) == 1 else sc
        cards.append(c)
    plan = {"name": a.name, "type": a.type, "language": a.lang, "formats": (["vertical", "horizontal"] if chung.LANG == "en" else ["doc", "ngang"]), "cards": cards}
    if bo:
        plan["set"] = bo
    if allow_rep:
        plan["allow_repeat"] = True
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
    d.add_argument("--set", "--bo", dest="bo", help="the set of clips this video is about (a prefix such as sofa, or a sub-folder name of the raw-clips folder)")
    d.add_argument("--allow-repeat", "--cho-phep-lap", dest="allow_repeat", action="store_true", help="allow the same piece of a clip to be used twice")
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
