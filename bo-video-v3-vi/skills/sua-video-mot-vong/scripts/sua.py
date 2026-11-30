# -*- coding: utf-8 -*-
"""Fix in ONE round (VN: sua.py, EN: fix.py).

  begin  <plan>    read my rules + the last check report, back up the plan; allowed once per video (a second round needs --more)
  finish <plan> [--rule "text"]   after the plan was edited (only the cards that have a problem): re-render (unchanged cards are reused,
                                  so it is fast), check the video again, and save each new rule with today's date.
Look at the sheets yourself, write the problems with timestamps; do not trust a self-given score.
"""
import argparse
import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, K, S, Loi, D, norm, doc_json, ghi_json


def rules_file(du_an):
    return du_an / ("my-rules.md" if chung.LANG == "en" else "luat-cua-toi.md")


def find_plan(du_an, p):
    f = Path(p)
    if not f.exists():
        f = D(du_an, "ke-hoach") / p
    if not f.exists():
        raise Loi(_("Không thấy kế hoạch %s", "Plan not found: %s") % p)
    return f


def state_file(du_an, name):
    return D(du_an, "soat") / (name + ".vong.json")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=__import__("argparse").RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["begin", "finish"])
    ap.add_argument("plan")
    ap.add_argument("--du-an", "--project", dest="du_an")
    ap.add_argument("--more", "--them", dest="more", action="store_true", help="allow one more round")
    ap.add_argument("--rule", "--luat", dest="rule", action="append", default=[], help="a lesson to remember (repeatable)")
    a = ap.parse_args()
    du_an = chung.du_an_tu_dong(a.du_an)
    pf = find_plan(du_an, a.plan)
    plan = norm(doc_json(pf))
    name = plan["name"]
    sf = state_file(du_an, name)
    st = json.loads(sf.read_text()) if sf.exists() else {"rounds": 0}
    if a.cmd == "begin":
        if st["rounds"] >= 1 and not a.more:
            raise Loi(_("Video này đã sửa %d vòng. Trên bản miễn phí chỉ sửa MỘT vòng (mỗi vòng tốn một lượt dựng + soát). Muốn thêm một vòng: chạy lại với --them.",
                        "This video already had %d fix round. On the free plan do ONE round (each round costs a build + check). For one more round run again with --more.") % st["rounds"])
        rf = rules_file(du_an)
        if rf.exists():
            print(_("LUẬT CỦA NGƯỜI DÙNG (đọc trước khi sửa, đừng phạm lại):", "THE USER'S RULES (read before editing, never break them again):"))
            print(rf.read_text(encoding="utf-8"))
        for rep in sorted(list(D(du_an, "soat").glob(name + "-*/bao-cao.md")) + list(D(du_an, "soat").glob(name + "-*/report.md"))):
            print("--- %s" % rep)
            print(rep.read_text(encoding="utf-8")[:3500])
        bak = D(du_an, "ke-hoach") / ("%s.v%d.json" % (name, st["rounds"] + 1))
        shutil.copy2(pf, bak)
        print(_("Đã sao lưu kế hoạch cũ: %s", "Old plan backed up: %s") % bak)
        print(_("Bây giờ: sửa ĐÚNG các thẻ có lỗi trong %s (không dựng lại cả kế hoạch), rồi chạy: python %s finish %s", "Now: edit ONLY the cards that have problems in %s (do not rewrite the whole plan), then run: python %s finish %s") % (pf.name, S("fix"), pf.name))
        return
    # finish
    bak = D(du_an, "ke-hoach") / ("%s.v%d.json" % (name, st["rounds"] + 1))
    if bak.exists():
        old = norm(doc_json(bak))
        ch = [i + 1 for i, (x, y) in enumerate(zip(old.get("cards") or [], plan.get("cards") or [])) if x != y]
        extra = abs(len(old.get("cards") or []) - len(plan.get("cards") or []))
        print(_("Thẻ đã đổi: %s%s", "Cards changed: %s%s") % (ch or "-", (_(" (+%d thẻ thêm/bớt)", " (+%d added/removed)") % extra) if extra else ""))
    here = Path(__file__).resolve().parent
    r = subprocess.run([sys.executable, str(here / S("build")), "build", str(pf), "--du-an", str(du_an)])
    if r.returncode:
        raise SystemExit(r.returncode)
    fs = chung.plan_formats(plan) if hasattr(chung, "plan_formats") else ["9x16"]
    code = 0
    for f in sorted(D(du_an, "xuat").glob(name + "-*.mp4")):
        c = subprocess.run([sys.executable, str(here / S("checkvideo")), str(f), "--du-an", str(du_an)]).returncode
        code = code or c
    if a.rule:
        rf = rules_file(du_an)
        with open(rf, "a", encoding="utf-8") as fh:
            for x in a.rule:
                fh.write("- %s: %s\n" % (datetime.date.today().isoformat(), x))
        print(_("Đã ghi %d luật vào %s", "Saved %d rule(s) to %s") % (len(a.rule), rf.name))
    st["rounds"] += 1
    sf.write_text(json.dumps(st))
    print(_("Đã dùng %d vòng sửa. Báo người dùng kết quả; đừng sửa thêm nếu họ chưa yêu cầu.", "Fix rounds used: %d. Report the result to the user; do not fix more unless they ask.") % st["rounds"])
    raise SystemExit(code)


if __name__ == "__main__":
    chung.run(main)
