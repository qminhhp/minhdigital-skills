# -*- coding: utf-8 -*-
"""Check text (VN: soat-chu.py, EN: check-text.py): content rules + typos + figures to confirm, BEFORE building.
Reads the plan (card text and spoken lines) or a video's .dung.json (the text really burned into the picture)."""
import argparse
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, K, S, Loi, D, norm, doc_json, ghi_json
import kiemchu


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", help="plan .json (plans/) or <video>.dung.json (export/)")
    ap.add_argument("--du-an", "--project", dest="du_an")
    args = ap.parse_args()
    du_an = chung.du_an_tu_dong(args.du_an)
    p = Path(args.file)
    if not p.exists():
        for d in (D(du_an, "ke-hoach"), D(du_an, "xuat")):
            if (d / args.file).exists():
                p = d / args.file
                break
    d = norm(doc_json(p))
    items = []
    if "text_boxes" in d:
        lang = d.get("language", "vi")
        profs = d.get("rules") or []
        for b in d["text_boxes"]:
            items.append(("%.1fs" % b["t0"], b["text"]))
    else:
        lang = str(d.get("language", "vi")).lower()[:2]
        profs = d.get("rules") or []
        if not isinstance(profs, list):
            profs = [profs]
        t = chung.TYPES.get(str(d.get("type", "")).lower())
        if t in ("host", "auto") and "kol" not in profs:
            profs = profs + ["kol"]
        for i, c in enumerate(d.get("cards") or []):
            if c.get("text"):
                items.append((_("thẻ %d chữ", "card %d text") % (i + 1), c["text"]))
            if c.get("say"):
                items.append((_("thẻ %d lời", "card %d voice") % (i + 1), c["say"]))
    r = kiemchu.check(items, lang, profs, du_an)
    if "text_boxes" in d:
        # what the engine REALLY drew (v5+ writes it); older videos only have the plan text: test it with the old drawing rule
        for b in d["text_boxes"]:
            bad = chung.ky_hieu_thua(b.get("drawn")) if b.get("drawn") is not None else []
            if bad:
                r["block"].append(_("%.1fs: chữ in lên hình có ký hiệu thừa %s: «%s»", "%.1fs: the text burned into the picture has stray symbols %s: «%s»") % (b["t0"], " ".join(bad), b.get("drawn")))
        if d.get("schema") is None:
            for i, c in enumerate(d.get("cards") or []):
                for k in ("text", "say"):
                    if c.get(k) and chung.sao_thua_cu(c[k]):
                        r["block"].append(_("thẻ %d (%s): video dựng bằng bản cũ, dấu * sát dấu câu hiện lên hình: «%s». Dựng lại bằng bản mới.", "card %d (%s): built by an older version, a * next to punctuation shows on screen: «%s». Rebuild with the new version.") % (i + 1, k, c[k]))
    print(_("Soát %d đoạn chữ (%s, luật: %s)", "Checked %d texts (%s, rules: %s)") % (len(items), lang, ",".join(["mac-dinh"] + list(profs))))
    kiemchu.in_ket_qua(r)
    ten = d.get("name") or p.stem
    ghi_json(D(du_an, "ke-hoach") / (ten + ".soat-chu.json"), r)
    if r["block"]:
        print(_("KẾT QUẢ: KHÔNG ĐẠT, có %d lỗi phải sửa trong kế hoạch.", "RESULT: FAIL, %d issue(s) to fix in the plan.") % len(r["block"]))
        raise SystemExit(2)
    if r["ask"] or r["warn"]:
        print(_("KẾT QUẢ: ĐẠT, nhưng hãy HỎI người dùng các mục \"nghi sai\" và \"hỏi\" ở trên trước khi dựng.", "RESULT: PASS, but ASK the user about the \"suspect\" and \"ask\" items above before building."))
    else:
        print(_("KẾT QUẢ: ĐẠT, không thấy gì cần hỏi.", "RESULT: PASS, nothing to ask."))


if __name__ == "__main__":
    chung.run(main)
