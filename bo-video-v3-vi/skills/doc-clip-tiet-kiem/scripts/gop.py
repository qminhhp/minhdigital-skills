# -*- coding: utf-8 -*-
"""Merge the analysis (VN: gop.py, EN: merge.py): check the AI filled the descriptions, then write ban-text-source.md (source-text.md)."""
import argparse
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, K, S, Loi, D, norm, doc_json, VIDEO_EXT, IMAGE_EXT


def merged(segs):
    out = []
    for s in sorted(segs, key=lambda x: x["from"]):
        if not s.get("usable"):
            continue
        if out and abs(out[-1][1] - s["from"]) < 0.05:
            out[-1][1] = s["to"]
            out[-1][2] |= set(s.get("tag") or [])
        else:
            out.append([s["from"], s["to"], set(s.get("tag") or [])])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--du-an", "--project", dest="du_an")
    args = ap.parse_args()
    du_an = chung.du_an_tu_dong(args.du_an)
    pt = D(du_an, "phan-tich")
    fs = sorted(p for p in pt.glob("*.json") if not p.name.startswith(("luoi", "sheet")))
    if not fs:
        raise Loi(_("Chưa có phan-tich/*.json. Chạy %s trước.", "No analysis/*.json yet. Run %s first.") % S("sheets"))
    errs = []
    rows = []
    n_use = 0
    sec_use = 0.0
    for f in fs:
        d = norm(doc_json(f))
        cid = d.get("clip") or d.get("image") or f.stem
        desc = (d.get("desc") or "").strip()
        if len(desc) < 8:
            errs.append(_("%s: chưa điền \"%s\" (một câu mô tả cả clip, ít nhất 8 ký tự).", "%s: \"%s\" is empty (one sentence about the whole clip, 8+ characters).") % (f.name, K("desc")))
        for s in d.get("segments") or []:
            if s.get("usable") is False and s.get("auto") == "ok" and len((s.get("desc") or "").strip()) < 4:
                errs.append(_("%s đoạn %s-%s: đặt \"%s\": false thì ghi lý do vào \"%s\".", "%s slot %s-%s: when \"%s\" is false, write the reason in \"%s\".") % (f.name, s.get("from"), s.get("to"), K("usable"), K("desc")))
        rg = merged(d.get("segments") or [])
        is_img = "image" in d and "clip" not in d
        n_use += len(rg)
        sec_use += sum(b - a for a, b, _t in rg)
        rows.append((cid, d.get("seconds", 0), desc, rg, is_img, d))
    chung.bao_loi(errs, "analysis/*.json" if chung.LANG == "en" else "phan-tich/*.json")
    name = "source-text.md" if chung.LANG == "en" else "ban-text-source.md"
    L = [_("# Bản chữ của source\n", "# Source text\n"),
         _("| Mã | Dài | Mô tả | Đoạn dùng được (giây) |\n|---|---|---|---|", "| Id | Length | Description | Usable ranges (seconds) |\n|---|---|---|---|")]
    for cid, dai, desc, rg, is_img, d in rows:
        rs = _("ảnh", "photo") if is_img else "; ".join("%g-%g%s" % (a, b, (" [" + ",".join(sorted(t)) + "]") if t else "") for a, b, t in rg) or "-"
        L.append("| %s | %s | %s | %s |" % (cid, ("%.1f s" % dai) if dai else "-", desc.replace("|", "/"), rs))
    L.append("")
    L.append(_("Tổng: %d đoạn dùng được, %.0f giây.", "Total: %d usable ranges, %.0f seconds.") % (n_use, sec_use))
    (du_an / name).write_text("\n".join(L), encoding="utf-8")
    print(_("XONG: %d clip/ảnh, %d đoạn dùng được (%.0f giây). Bản chữ: %s", "DONE: %d clips/photos, %d usable ranges (%.0f s). Text file: %s") % (len(rows), n_use, sec_use, name))
    print(_("Dừng ở đây và báo người dùng số đoạn dùng được. Bước tiếp (cuộc trò chuyện mới): chọn skill dựng.", "Stop here and tell the user how many usable ranges there are. Next (NEW chat): pick a build skill."))


if __name__ == "__main__":
    chung.run(main)
