# -*- coding: utf-8 -*-
"""Check a finished video (VN: soat-video.py, EN: check-video.py): machine measurements + small contact sheets for the AI to look at.
Measures: size, fps, codecs, length, loudness (-14 LUFS), true peak, frozen/black frames, silence, text inside the safe zone,
content rules and typos in the burned-in text. No AI scoring: the AI only looks at the sheets for things a machine cannot see."""
import argparse
import json
import re
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, K, S, Loi, D, ffmpeg, thong_so, doc_json, ghi_json, SIZE
import kiemchu

GFPS = 4             # frames per second sampled for the contrast and repeated-shot checks
GSC = 3              # reduction factor of those frames (360x640 for a vertical video)
DUP_BITS = 28        # two shots whose 16x16 gradient hashes differ in at most this many of 256 bits count as the SAME footage (same slow pan 3 s apart: 25-31; the same footage under another file name: under 10; merely similar close-ups of one sofa: 34+)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("--du-an", "--project", dest="du_an")
    args = ap.parse_args()
    du_an = chung.du_an_tu_dong(args.du_an)
    v = Path(args.video)
    if not v.exists():
        v = D(du_an, "xuat") / args.video
    if not v.exists():
        raise Loi(_("Không thấy video %s", "Video not found: %s") % args.video)
    m = re.search(r"-(9x16|16x9)$", v.stem)
    fmt = m.group(1) if m else None
    meta_f = v.with_suffix("").with_name(v.stem + ".dung.json")
    meta = doc_json(meta_f) if meta_f.exists() else {}
    fmt = fmt or meta.get("format")
    info = thong_so(v)
    out = D(du_an, "soat") / v.stem
    out.mkdir(parents=True, exist_ok=True)
    checks = []

    def add(code, ok, text, detail=""):
        checks.append({"code": code, "ok": bool(ok), "what": text, "detail": detail})

    # 1 size / fps / codec
    if fmt:
        W, H = SIZE[fmt]
        add("K1", (info["w"], info["h"]) == (W, H), _("Kích thước %dx%d", "Size %dx%d") % (W, H), "%dx%d" % (info["w"], info["h"]))
    else:
        add("K1", info["w"] in (1080, 1920) and info["h"] in (1080, 1920), _("Kích thước 1080x1920 hoặc 1920x1080", "Size 1080x1920 or 1920x1080"), "%dx%d" % (info["w"], info["h"]))
    add("K2", abs(info["fps"] - 30) < 0.05, "30 fps", "%.2f" % info["fps"])
    add("K3", info["codec"] == "h264" and info["pix_fmt"] == "yuv420p" and info["co_am"], _("h264, yuv420p, có tiếng", "h264, yuv420p, has audio"), "%s %s audio=%s" % (info["codec"], info["pix_fmt"], info["co_am"]))
    exp = meta.get("duration")
    if exp:
        add("K4", abs(info["dai"] - exp) < 0.4, _("Độ dài khớp kế hoạch", "Length matches the plan"), "%.1f vs %.1f" % (info["dai"], exp))
    # 2 one ffmpeg pass: frozen, black, silence, loudness
    err = ffmpeg(["-i", v, "-vf", "freezedetect=n=0.0008:d=1.6,blackdetect=d=0.25:pix_th=0.10", "-af",
                  "silencedetect=n=-50dB:d=2.0,loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], han=900, info=True)
    freeze = re.findall(r"freeze_start: ([\d.]+)", err)
    black = re.findall(r"black_start:([\d.]+)", err)
    sil = re.findall(r"silence_start: ([\d.]+)", err)
    add("K5", not freeze, _("Không có đoạn hình đứng > 1,6 s", "No frozen picture over 1.6 s"), ",".join(freeze[:6]))
    add("K6", not black, _("Không có khung đen", "No black frames"), ",".join(black[:6]))
    mm = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    I = TP = None
    if mm:
        j = json.loads(mm.group(0))
        I, TP = float(j["input_i"]), float(j["input_tp"])
    add("A1", I is not None and abs(I + 14.0) <= 1.0, _("Âm lượng -14 LUFS (±1)", "Loudness -14 LUFS (±1)"), "%s LUFS" % I)
    add("A2", TP is not None and TP <= -0.9, _("Đỉnh âm ≤ -1 dBTP", "True peak ≤ -1 dBTP"), "%s dBTP" % TP)
    add("A3", not sil, _("Không im lặng > 2 s", "No silence over 2 s"), ",".join(sil[:6]))
    # 3 text safe zone, rules and typos on the text really burned in
    boxes = meta.get("text_boxes") or []
    if fmt and boxes:
        sz = chung.safe_rect(fmt, *SIZE[fmt])
        bad = [b for b in boxes if b["rect"][0] < sz[0] or b["rect"][1] < sz[1] or b["rect"][2] > sz[2] or b["rect"][3] > sz[3]]
        add("C1", not bad, _("Chữ nằm trong vùng an toàn %s", "Text inside the safe zone %s") % (str(sz)), ";".join("%.1fs «%s»" % (b["t0"], b["text"]) for b in bad[:5]))
        small = [b for b in boxes if b["size"] < (0.036 * min(SIZE[fmt]))]
        add("C2", not small, _("Cỡ chữ đọc được trên điện thoại", "Text size readable on a phone"), "%d" % len(small))
    if boxes:
        items = [("%.1fs" % b["t0"], b["text"]) for b in boxes]
        r = kiemchu.check(items, meta.get("language", "vi"), meta.get("rules") or [], du_an)
        add("C3", not r["block"], _("Chữ trên hình không vi phạm luật nội dung", "Burned-in text breaks no content rule"), "; ".join(r["block"][:5]))
        add("C4", not r["warn"], _("Chính tả chữ trên hình (không nghi sai)", "Spelling of the burned-in text (nothing suspect)"), "; ".join(r["warn"][:6]))
        asks = r["ask"]
    else:
        asks = []
    asks = list(asks)
    # 3b markdown / stray symbols, text contrast, off-topic clips, repeated shots
    Image, ImageDraw, ImageFilter, ImageFont = chung._pil()
    schema = meta.get("schema")
    if boxes:
        if schema:
            bad = [(b["t0"], chung.ky_hieu_thua(b.get("drawn"))) for b in boxes if chung.ky_hieu_thua(b.get("drawn"))]
            add("C5", not bad, _("Chữ in lên hình không có ký hiệu thừa (*, _, `, #)", "No stray symbols (*, _, `, #) in the burned-in text"),
                "; ".join("%.1fs %s" % (t, " ".join(x)) for t, x in bad[:6]))
        else:
            bad = [(i + 1, c.get(k)) for i, c in enumerate(meta.get("cards") or []) for k in ("text", "say") if c.get(k) and chung.sao_thua_cu(c[k])]
            add("C5", not bad, _("Chữ in lên hình không có ký hiệu thừa (*, _, `, #)", "No stray symbols (*, _, `, #) in the burned-in text"),
                "; ".join(_("thẻ %d «%s»: video dựng bằng bản cũ, dấu * lọt lên hình", "card %d «%s»: built by an old version, a * shows on screen") % x for x in bad[:4]))
    frames = None
    if (boxes and fmt) or meta.get("cards"):
        gdir = out / "g"
        gdir.mkdir(exist_ok=True)
        for f in gdir.glob("*.jpg"):
            f.unlink()
        Wf, Hf = info["w"], info["h"]
        ffmpeg(["-i", v, "-an", "-vf", "fps=%d,scale=%d:%d:flags=area" % (GFPS, Wf // GSC, Hf // GSC), "-q:v", "3", str(gdir / "g_%05d.jpg")], han=600)
        frames = []
        for k, f in enumerate(sorted(gdir.glob("g_*.jpg"))):
            with Image.open(f) as im:
                frames.append((k / float(GFPS), im.convert("L").copy()))
        import shutil as _sh
        _sh.rmtree(gdir, ignore_errors=True)
    if boxes and fmt and frames:
        low = []
        for b in boxes:
            fr = [g for t, g in frames if b["t0"] + 0.2 <= t <= b["t1"] - 0.2] or [min(frames, key=lambda x: abs(x[0] - (b["t0"] + b["t1"]) / 2))[1]]       # inside the box only: a frame sampled at its very edge may already show the next text
            worst = None
            for g in fr:
                m = chung.trung_vi(chung.vung_nen(g, b["rect"], GSC))
                if m is not None:
                    L = chung.luma_l(m)
                    worst = L if worst is None else max(worst, L)
            if worst is None:
                continue
            lt = chung.TEXT_L["vang"] if (b.get("kind") == "card" or b.get("hl", True)) else chung.TEXT_L["trang"]
            r = chung.tuong_phan(lt, worst)
            if r < chung.NEN_TP:
                low.append((b["t0"], r, b["text"]))
        add("C6", not low, _("Chữ đủ tương phản với hình phía sau (≥ 3:1, có dải nền khi nền sáng)", "Text has enough contrast over the picture behind it (>= 3:1, dark band on a bright picture)"),
            "; ".join("%.1fs %.1f:1 «%s»" % x for x in low[:5]))
    rows = meta.get("scenes")
    if meta_f.exists() and meta:
        if rows is None:
            add("C7", False, _("Clip thuộc đúng bộ (chủ đề) của video", "Clips belong to the video's set (topic)"), _("video dựng bằng bản cũ, không có dữ liệu cảnh: dựng lại bằng bản mới", "built by an old version, no scene data: rebuild with the new version"))
            add("C8", False, _("Không dùng lại cùng đoạn clip (trùng nguồn + chồng hoặc sát giây)", "No piece of a clip used twice (same source, overlapping or too close in seconds)"), _("video dựng bằng bản cũ, không có dữ liệu cảnh: dựng lại bằng bản mới", "built by an old version, no scene data: rebuild with the new version"))
        else:
            e, w, used = chung.kiem_bo(du_an, rows, meta.get("set"), bool(meta.get("allow_other_set")))
            add("C7", not e, _("Clip thuộc đúng bộ (chủ đề) của video", "Clips belong to the video's set (topic)"), "; ".join(e[:3]) or ("%s" % (used if used else "")))
            cho_lap = bool(meta.get("allow_repeat"))
            rep = [(a, b, d) for a, b, d in chung.trung_doan(rows) if not (cho_lap or a.get("allow_repeat") or b.get("allow_repeat"))]
            add("C8", not rep, _("Không dùng lại cùng đoạn clip (trùng nguồn + chồng hoặc sát giây)", "No piece of a clip used twice (same source, overlapping or too close in seconds)"),
                "; ".join(_("%s giây %.1f-%.1f (video %.1fs) và %.1f-%.1f (video %.1fs)", "%s s %.1f-%.1f (video %.1fs) and %.1f-%.1f (video %.1fs)") % (a["id"], a["frm"], a["to"], a["t0"], b["frm"], b["to"], b["t0"]) for a, b, d in rep[:4]))
        if frames and not meta.get("allow_repeat"):
            units = [(r["t0"], r["t1"], "%s@%.1fs" % (r["id"], r["t0"])) for r in (rows or []) if r.get("kind") == "clip"]
            if not rows:
                units = [(c["start"], c["start"] + c["dur"], "card %d" % (i + 1)) for i, c in enumerate(meta.get("cards") or [])]
            hs = []
            for t0, t1, lab in units:
                fr = [g for t, g in frames if t0 + 0.3 <= t < t1 - 0.2] or [min(frames, key=lambda x: abs(x[0] - (t0 + t1) / 2))[1]]
                hs.append((t0, t1, lab, [chung.dhash_anh(g) for g in fr]))
            dup = []
            for i in range(len(hs)):
                for j in range(i + 1, len(hs)):
                    dmin = min(chung.ham(x, y) for x in hs[i][3] for y in hs[j][3])
                    if dmin <= DUP_BITS:
                        dup.append((hs[i], hs[j], dmin))
            add("C9", not dup, _("Không có hai cảnh trông giống hệt nhau (cảnh lặp)", "No two shots look identical (repeated shot)"),
                "; ".join("%.1f-%.1fs giống %.1f-%.1fs (%d/256 bit lệch)" % (a[0], a[1], b[0], b[1], d) for a, b, d in dup[:4]))
    # 4 contact sheets
    tdir = out / "t"
    tdir.mkdir(exist_ok=True)
    for f in tdir.glob("*.jpg"):
        f.unlink()
    step = 1.5
    ffmpeg(["-i", v, "-an", "-vf", "fps=1/%g,scale='if(gte(iw,ih),320,-2)':'if(gte(iw,ih),-2,320)'" % step, "-q:v", "5", str(tdir / "t_%03d.jpg")], han=300)
    tiles = [("%gs" % (k * step), p) for k, p in enumerate(sorted(tdir.glob("t_*.jpg")))]
    import importlib.util
    sheets = []
    font = ImageFont.truetype(chung.tim_font("Bold"), 20)
    cols = 5
    per = 15
    for s in range(0, len(tiles), per):
        grp = tiles[s:s + per]
        ims = [Image.open(p).convert("RGB") for _l, p in grp]
        cw, ch = max(i.width for i in ims), max(i.height for i in ims)
        sh = Image.new("RGB", (cols * cw, ((len(grp) + cols - 1) // cols) * ch), (18, 18, 18))
        d = ImageDraw.Draw(sh)
        for k, ((lab, _p), im) in enumerate(zip(grp, ims)):
            x, y = (k % cols) * cw, (k // cols) * ch
            sh.paste(im, (x, y))
            d.rectangle([x, y, x + font.getlength(lab) + 10, y + 26], fill=(0, 0, 0))
            d.text((x + 5, y + 2), lab, font=font, fill=chung.VANG)
        ra = out / ("%s-%02d.jpg" % (_("luoi", "sheet"), s // per + 1))
        sh.save(ra, quality=80)
        sheets.append(str(ra))
    import shutil
    shutil.rmtree(tdir, ignore_errors=True)
    ok = all(c["ok"] for c in checks)
    n_ok = sum(c["ok"] for c in checks)
    res = {"video": str(v), "pass": ok, "score": "%d/%d" % (n_ok, len(checks)), "checks": checks, "confirm": asks, "sheets": sheets,
           "look_for": _("Mở xem các tấm lưới: chữ đè mặt người, chữ sai, logo/tem giá/biển số, tay chỉ vào máy, cảnh trùng.", "Open the sheets: text over a face, wrong text, logo/price tag/licence plate, a finger pointing at the camera, repeated shots.")}
    ghi_json(out / ("ket-qua.json" if chung.LANG != "en" else "result.json"), res)
    L = ["# %s %s" % (_("Soát", "Check"), v.name), "", "%s: %s (%s)" % (_("Kết quả máy đo", "Machine result"), _("ĐẠT", "PASS") if ok else _("KHÔNG ĐẠT", "FAIL"), res["score"]), ""]
    for c in checks:
        L.append("- [%s] %s %s %s" % ("x" if c["ok"] else " ", c["code"], c["what"], ("(" + c["detail"] + ")") if c["detail"] else ""))
    if asks:
        L += ["", _("Hỏi người dùng:", "Ask the user:")] + ["- " + a for a in asks[:15]]
    L += ["", res["look_for"]] + ["- " + s for s in sheets]
    (out / _("bao-cao.md", "report.md")).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    print(_("KẾT QUẢ: ĐẠT. Báo người dùng điểm máy đo %s.", "RESULT: PASS. Tell the user the machine score %s.") % res["score"] if ok else
          _("KẾT QUẢ: CHƯA ĐẠT (%s). Chép các mục [ ] ở trên cho người dùng; sửa một vòng bằng skill sửa.", "RESULT: NOT PASSED (%s). Show the [ ] items above to the user; fix in one round with the fix skill.") % res["score"])
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    chung.run(main)
