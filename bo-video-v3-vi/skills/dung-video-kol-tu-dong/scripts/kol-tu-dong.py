# -*- coding: utf-8 -*-
"""Auto host (VN: kol-tu-dong.py, EN: auto-host.py): from ONE topic line to a finished host video, stopping exactly ONCE.

  prepare <auto-host.json>   check the lines, make the voice-over, write the Flow prompts, then STOP (you make the clips in Flow)
  assemble <auto-host.json>  check the downloaded clips, build the plan, render both formats

Fallback that costs nothing (mode "still"): the host is a still picture with slow motion instead of a Flow clip.
The AI writes only the JSON file (topic, 6-8 spoken lines, the host's short actions). Everything else is done by scripts.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, K, S, Loi, D, norm, doc_json, ghi_json, show, TYPES
import kiemchu

ALIAS = {"chu-de": "topic", "ten": "name", "ngon-ngu": "language", "loi": "lines", "nhan-vat": "character", "canh": "shots", "che-do": "mode",
         "luat": "rules", "nhac": "music", "canh-phu": "cutaways", "anh": "image", "mo-ta": "desc", "trang-phuc": "outfit", "ma": "id",
         "hanh-dong": "action", "bo-cuc": "setting", "khung": "aspect", "giong": "voice", "bo": "set"}


def canon(d):
    if isinstance(d, dict):
        return {ALIAS.get(k, k): canon(v) for k, v in d.items()}
    if isinstance(d, list):
        return [canon(x) for x in d]
    return d


def sib(key, *args):
    """Run a sibling script of this pack and stream its output."""
    p = Path(__file__).resolve().parent / chung.S(key)
    r = subprocess.run([sys.executable, str(p)] + [str(a) for a in args])
    if r.returncode != 0:
        raise SystemExit(r.returncode)


def load(a):
    du_an = chung.du_an_tu_dong(a.du_an)
    f = chung.tim_tep(du_an, a.file, "kol")
    d = canon(doc_json(f))
    errs = []
    if not d.get("name"):
        errs.append(_("Thiếu \"ten\".", "Missing \"name\"."))
    ls = d.get("lines") or []
    if not (4 <= len(ls) <= 12):
        errs.append(_("\"loi\" cần 4-12 câu (đang có %d); video 30-45 giây thường 6-8 câu.", "\"lines\" needs 4-12 sentences (you have %d); a 30-45 s video is usually 6-8.") % len(ls))
    mode = str(d.get("mode", "flow")).lower()
    if mode in ("anh-tinh", "still"):
        mode = "still"
    elif mode != "flow":
        errs.append(_("\"che-do\" là flow hoặc anh-tinh.", "\"mode\" is flow or still."))
    if mode == "flow" and not (d.get("shots") and (d.get("character") or {}).get("desc")):
        errs.append(_("Chế độ flow cần \"nhan-vat\".\"mo-ta\" và danh sách \"canh\".", "Mode flow needs \"character\".\"desc\" and a \"shots\" list."))
    lang = str(d.get("language", "vi")).lower()[:2]
    cut = d.get("cutaways") or []
    if cut:                                       # extra shots must come from ONE set (topic); the host clips are a separate thing
        bs = sorted({chung.bo_cua(du_an, c).lower() for c in cut})
        want = str(d.get("set") or "").lower()
        if want and any(b != want for b in bs):
            errs.append(_("\"canh-phu\" có clip ngoài bộ \"%s\" (%s). Chỉ dùng clip cùng bộ (chủ đề).", "\"cutaways\" has clips outside set \"%s\" (%s). Use clips of the same set (topic) only.") % (want, ", ".join(bs)))
        elif not want and len(bs) > 1:
            errs.append(_("\"canh-phu\" lấy từ %d bộ khác nhau (%s). Chọn MỘT bộ và ghi \"bo\": \"<tên>\".", "\"cutaways\" come from %d different sets (%s). Pick ONE set and write \"set\": \"<name>\".") % (len(bs), ", ".join(bs)))
    r = kiemchu.check([(_("câu %d", "line %d") % (i + 1), x) for i, x in enumerate(ls)], lang, (d.get("rules") or []) + ["kol"], du_an)
    errs += [_("Luật nội dung: ", "Content rule: ") + x for x in r["block"]]
    chung.bao_loi(errs, str(f))
    d["mode"] = mode
    d["_du_an"] = du_an
    d["_file"] = f
    return d, r


def skeleton(d):
    plan = {"name": d["name"], "type": "auto-host", "language": d.get("language", "vi"), "formats": ["9x16", "16x9"],
            "cards": [{"say": x} for x in d["lines"]], "rules": d.get("rules") or []}
    if d.get("music"):
        plan["music"] = d["music"]
    if d.get("set"):
        plan["set"] = d["set"]
    return plan


def cmd_prepare(a):
    d, r = load(a)
    du_an = d["_du_an"]
    ghi_json(D(du_an, "ke-hoach") / (d["name"] + ".json"), show(skeleton(d)))
    if r["warn"] or r["ask"]:
        print(_("HỎI NGƯỜI DÙNG trước khi tạo giọng:", "ASK THE USER before making the voice:"))
        kiemchu.in_ket_qua({"block": [], "warn": r["warn"], "ask": r["ask"]})
    sib("voice", D(du_an, "ke-hoach") / (d["name"] + ".json"), "--du-an", du_an, "--mode", a.voice_mode, "--voice", a.voice_name)
    if d["mode"] == "flow":
        shots = {"character": d["character"], "shots": d["shots"], "aspect": d.get("aspect", "9x16")}
        tmp = D(du_an, "kol") / "_auto-shots.json"
        ghi_json(tmp, shots)
        try:
            sib("hostprompts", "prompts", tmp, "--du-an", du_an, "--shown", str(d["_file"]))
        finally:
            tmp.unlink(missing_ok=True)
        print(_("ĐÃ DỪNG (một lần duy nhất). Người dùng: tạo clip trên Flow theo %s, tải vào thư mục %s/, rồi nhắn \"đã tải\".",
                "STOPPED (the one and only time). User: make the clips in Flow following %s, download them into %s/, then say \"downloaded\".") % ("huong-dan-flow.txt" if chung.LANG != "en" else "flow-guide.txt", D(du_an, "kol").name))
    else:
        print(_("Chế độ anh-tinh: không cần Flow. Chép ảnh nhân vật vào %s/ rồi nhắn \"đã có ảnh\" và chạy assemble.", "Mode still: no Flow needed. Put the character image(s) in %s/ and run assemble.") % D(du_an, "kol").name)


def host_pieces(du_an, d, need_total, cards_need):
    """Plan the pieces: cycle through host clips (usable ranges from kiem.json), re-using them with a different zoom/focus when they run out."""
    kiem = doc_json(D(du_an, "kol") / "kiem.json") if (D(du_an, "kol") / "kiem.json").exists() else {}
    stems = sorted(kiem)
    if not stems:
        raise Loi(_("Chưa có clip nào trong kol/ đã kiểm. Chạy %s.", "No checked clips in host/. Run %s.") % S("hostcheck"))
    return kiem, stems


def cmd_assemble(a):
    d, r = load(a)
    du_an = d["_du_an"]
    import importlib.util
    spec = importlib.util.spec_from_file_location("dung_engine", str(Path(__file__).resolve().parent / chung.S("build")))
    dung = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dung)
    voice_dur = []
    for i in range(len(d["lines"])):
        p = D(du_an, "giong") / ("cau-%02d.wav" % (i + 1))
        if not p.exists():
            raise Loi(_("Chưa có giọng %s. Chạy prepare trước.", "Voice %s is missing. Run prepare first.") % p.name)
        voice_dur.append(chung.wav_dai(p) + dung.LEAD + dung.TAIL)
    cut = d.get("cutaways") or []
    if not cut and d.get("set"):
        # 03/12/2026: có "bo" mà không liệt kê "canh-phu" thì trước đây video ra toàn người dẫn, không có cảnh sản phẩm.
        # Nay tự lấy mọi clip của bộ đó trong source/ làm cảnh phụ (vẫn cứ ba câu một lần, không lặp đoạn).
        cut = chung.tat_ca_bo(du_an).get(str(d["set"]).lower(), [])
        if cut:
            print(_("Cảnh phụ: tự lấy %d clip của bộ \"%s\" (không ghi \"canh-phu\" trong tệp).", "Cutaways: using the %d clips of set \"%s\" (no \"cutaways\" in the file).") % (len(cut), d["set"]))
    rs = dung.usable_ranges(du_an, cut) if cut else []
    cards = []
    if d["mode"] == "flow":
        sub = ["--du-an", du_an]
        sib("hostcheck", *sub)
        kiem = doc_json(D(du_an, "kol") / "kiem.json")
        stems = sorted(kiem)
        cur = {s: kiem[s]["from"] for s in stems}
        zoom = {s: 1.0 for s in stems}
        ki = 0
        piece = 3.4

        def host_piece(need):
            nonlocal ki
            for _try in range(len(stems) * 2 + 1):
                s = stems[ki % len(stems)]
                ki += 1
                if cur[s] + need <= kiem[s]["to"] + 0.05:
                    sc = {"host": s, "from": round(cur[s], 2), "to": kiem[s]["to"]}
                    if zoom[s] != 1.0:
                        sc["zoom"] = zoom[s]
                        sc["focus"] = [0.35 if int(zoom[s] * 10) % 2 else 0.65, 0.4]
                    cur[s] += need + 0.2
                    return sc
            for s in stems:                              # all used: start again, a closer crop so it does not look the same
                cur[s] = kiem[s]["from"]
                zoom[s] = round(zoom[s] + 0.25, 2)
            return host_piece(need)
        for i, vd in enumerate(voice_dur):
            n = max(1, int(round(vd / piece)))
            each = vd / n
            sc = []
            for k in range(n):
                if rs and i % 3 == 2 and k == n - 1:
                    rr = next((x for x in rs if x["image"] or x["to"] - x["cursor"] >= each + 0.1), None)
                    if rr:
                        if rr["image"]:
                            sc.append({"image": rr["id"], "motion": "in"})
                        else:
                            sc.append({"clip": rr["id"], "from": round(rr["cursor"], 2), "to": rr["to"]})
                            rr["cursor"] += each + chung.REPEAT_GAP + 0.05
                        rs.append(rs.pop(rs.index(rr)))
                        continue
                sc.append(host_piece(each))
            cards.append({"say": d["lines"][i], "scene": sc[0] if len(sc) == 1 else sc})
        ptype = "auto-host"
    else:
        imgs = d.get("image") or []
        imgs = imgs if isinstance(imgs, list) else [imgs]
        if not imgs:
            # 03/12/2026: trước đây lấy MỌI ảnh trong kol/, lẫn cả ảnh kiểm kiem-kol-*.jpg (lưới khung) và ảnh nhân vật của video
            # khác -> video ảnh tĩnh chiếu cả tấm lưới và hai người khác nhau. Nay bỏ ảnh kiểm, và nếu còn nhiều ảnh thì chỉ dùng
            # ảnh MỚI NHẤT (nhân vật vừa làm); muốn ảnh khác thì ghi "anh": "kol/<tên>.png" trong tệp.
            ks = [p for p in D(du_an, "kol").iterdir() if p.suffix.lower() in chung.IMAGE_EXT
                  and not p.name.lower().startswith(("kiem-", "check-", "thumb")) and not p.name.startswith(".")] if D(du_an, "kol").exists() else []
            ks = sorted(ks, key=lambda p: p.stat().st_mtime, reverse=True)
            if len(ks) > 1:
                print(_("Có %d ảnh nhân vật trong kol/; dùng ảnh mới nhất %s. Muốn ảnh khác: ghi \"anh\" trong tệp.",
                        "%d character images in host/; using the newest, %s. For another one, set \"image\" in the file.") % (len(ks), ks[0].name))
            imgs = [str(p) for p in ks[:1]]
        if not imgs:
            raise Loi(_("Chế độ anh-tinh cần ít nhất một ảnh nhân vật trong kol/.", "Mode still needs at least one character image in host/."))
        motions = ["in", "left", "out", "right", "up"]
        for i, vd in enumerate(voice_dur):
            n = max(1, int(round(vd / 3.4)))
            sc = []
            for k in range(n):
                if rs and i % 3 == 2 and k == n - 1:
                    rr = next((x for x in rs if x["image"] or x["to"] - x["cursor"] >= vd / n + 0.1), None)
                    if rr:
                        sc.append({"image": rr["id"], "motion": "in"} if rr["image"] else {"clip": rr["id"], "from": round(rr["cursor"], 2), "to": rr["to"]})
                        if not rr["image"]:
                            rr["cursor"] += vd / n + chung.REPEAT_GAP + 0.05
                        continue
                sc.append({"image": imgs[(i + k) % len(imgs)], "motion": motions[(i * 2 + k) % len(motions)], "focus": [0.5, 0.42]})
            cards.append({"say": d["lines"][i], "scene": sc[0] if len(sc) == 1 else sc})
        ptype = "auto-host"
    plan = skeleton(d)
    plan["cards"] = cards
    plan["type"] = ptype
    out = D(du_an, "ke-hoach") / (d["name"] + ".json")
    ghi_json(out, show(plan))
    print(_("Đã dựng kế hoạch %s (%d thẻ).", "Plan written: %s (%d cards).") % (out, len(cards)))
    sib("build", "build", out, "--du-an", du_an)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=__import__("argparse").RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("file")
    p.add_argument("--du-an", "--project", dest="du_an")
    p.add_argument("--voice-mode", "--che-do-giong", dest="voice_mode", default="own", choices=["own", "colab", "co-san", "omnivoice", "gemini", "system"])
    p.add_argument("--voice-name", "--ten-giong", dest="voice_name", default="Kore")
    b = sub.add_parser("assemble")
    b.add_argument("file")
    b.add_argument("--du-an", "--project", dest="du_an")
    a = ap.parse_args()
    (cmd_prepare if a.cmd == "prepare" else cmd_assemble)(a)


if __name__ == "__main__":
    chung.run(main)
