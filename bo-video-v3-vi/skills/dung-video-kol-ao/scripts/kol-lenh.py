# -*- coding: utf-8 -*-
"""Virtual host helper (VN: kol-lenh.py, EN: host-prompts.py).

  prompts  <host-shots.json>   write the Google Flow prompts (character image + one prompt per clip) and a click-by-click Flow guide.
                               The AI only writes the short "action" of each shot; the script adds the safe rules (one consistent character,
                               never points at the camera, modest clothing, no text/logos in the scene, does not speak).
  insert   <plan.json>         put the host into a plan made by `draft`: host at the start (2 s), the middle (1.5 s) and the end (2 s);
                               product shots in between; one continuous voice-over.
Flow is made by hand by you (the pack never clicks Flow for you).
"""
import argparse
import re
from pathlib import Path

import chung
chung.vao_venv()
from chung import _, K, S, Loi, D, norm, doc_json, ghi_json, show

ALIAS = {"nhan-vat": "character", "canh": "shots", "ma": "id", "hanh-dong": "action", "bo-cuc": "setting", "mo-ta": "desc", "trang-phuc": "outfit",
         "anh": "image", "khung": "aspect", "ngon-ngu": "language"}

BAD_ACTION = [(r"\bpoint(?:s|ing)?\b|\bfinger\b|ngón tay|chỉ tay|chỉ vào", "no pointing: use open-palm gestures"),
              (r"\bsay(?:s|ing)?\b|\bspeak(?:s|ing)?\b|\btalk(?:s|ing)?\b|\bsings?\b|nói|hát", "the host does not speak in the clip (the voice-over is added later)"),
              (r"\btext\b|\bsign(?:board)?\b|\blogo\b|\bbrand\b|\bwatermark\b|\bcaption\b|biển hiệu|chữ", "no text, signs or logos in the scene"),
              (r"bikini|swimsuit|lingerie|cleavage|sexy|low-cut|gợi cảm|hở", "modest clothing only")]


def canon(d):
    if isinstance(d, dict):
        return {ALIAS.get(k, k): canon(v) for k, v in d.items()}
    if isinstance(d, list):
        return [canon(x) for x in d]
    return d


FLOW_GUIDE = {
    "vi": """HƯỚNG DẪN TẠO CLIP NHÂN VẬT TRÊN GOOGLE FLOW (làm bằng tay, mỗi clip vài phút)
Giá và giới hạn đọc ngày 30/11/2026, có thể đổi: xem lại ở trang trợ giúp của Flow.

1. Mở flow.google.com bằng tài khoản Google của bạn, bấm "New project".
2. Tạo ẢNH nhân vật trước (ảnh không tốn credit): dán câu lệnh trong mục "ẢNH NHÂN VẬT" ở file cau-lenh-flow.txt, chọn Nano Banana, tạo vài ảnh, chọn một ảnh ưng ý. Lưu thành %(anh)s.
   Đừng dùng mặt người thật khi chưa được phép.
3. Với MỖI câu lệnh clip (CLIP 1, CLIP 2...): thêm ảnh nhân vật làm "thành phần" (ingredient) của câu lệnh, dán câu lệnh, chọn khung hình %(aspect)s, mô hình Veo 3.1 Lite (khoảng 10 credit một clip 8 giây, 720p), bấm tạo.
4. Tải clip về, đặt tên kol-1.mp4, kol-2.mp4... và chép vào thư mục kol/ của dự án. Rồi chạy kol-kiem.py.

Nói thật về bản miễn phí: 50 credit mỗi ngày (khoảng 5 clip), không cộng dồn; ở Việt Nam clip có hình mờ nhỏ (watermark, dấu ngôi sao góc dưới phải), cả gói Pro cũng có; giờ cao điểm 21h-24h người dùng miễn phí có thể không tạo được. Gói Pro thêm 1.000 credit mỗi tháng nhưng vẫn có hình mờ; trợ giúp Flow chỉ ghi gói Ultra 20x là không bị gắn.
KHÔNG cho phần mềm hay AI tự bấm Flow thay bạn: dễ bị Google chặn tài khoản. Bạn tự bấm, phần còn lại máy làm.
Không có credit hôm nay? Dùng phương án 0 đồng: ảnh nhân vật có chuyển động (skill dung-video-kol-tu-dong, chế độ anh-tinh).
""",
    "en": """HOW TO MAKE THE HOST CLIPS IN GOOGLE FLOW (by hand, a few minutes per clip)
Prices and limits read on 30 Nov 2026 and may change: check Flow's help page.

1. Open flow.google.com with your Google account and click "New project".
2. Make the character IMAGE first (images cost no credits): paste the prompt from the "CHARACTER IMAGE" section of flow-prompts.txt, pick Nano Banana, generate a few and choose one. Save it as %(anh)s.
   Do not use a real person's face without permission.
3. For EACH clip prompt (CLIP 1, CLIP 2...): add the character image as an ingredient, paste the prompt, choose the %(aspect)s aspect ratio and Veo 3.1 Lite (about 10 credits for an 8-second 720p clip), then generate.
4. Download each clip, name it kol-1.mp4, kol-2.mp4... and put it in the project's host/ folder. Then run host-check.py.

The honest part about the free plan: 50 credits a day (about 5 clips), not carried over; in Vietnam the clips carry a small watermark (a star in the lower right corner), on the Pro plan too; at peak hours (9 pm to midnight, Vietnam time) free users may not be able to generate. The Pro plan adds 1,000 credits a month but keeps the watermark; Flow help names only the Ultra 20x plan as unmarked.
Do NOT let software or an AI click Flow for you: Google may block the account. You click, the machine does the rest.
No credits today? Use the 0-cost fallback: still image with motion (skill auto-host, mode still).
""",
}


def cmd_prompts(a):
    du_an = chung.du_an_tu_dong(a.du_an)
    f = chung.tim_tep(du_an, a.file, "kol")
    d = canon(doc_json(f))
    ch = d.get("character") or {}
    desc = (ch.get("desc") or "").strip()
    outfit = (ch.get("outfit") or "").strip()
    if not desc:
        raise Loi(_("Thiếu nhan-vat.mo-ta (tả nhân vật bằng tiếng Anh: tuổi, tóc, mặt...).", "Missing character.desc (describe the character in English: age, hair, face...)."))
    shots = d.get("shots") or []
    if not shots:
        raise Loi(_("Thiếu danh sách canh (các cảnh cần clip).", "Missing the shots list."))
    errs = []
    for i, s in enumerate(shots, 1):
        txt = " ".join(str(s.get(k, "")) for k in ("action", "setting"))
        for rx, msg in BAD_ACTION:
            if re.search(rx, txt, re.I):
                errs.append(_("Cảnh %d: «%s» vi phạm: %s. Viết lại \"hanh-dong\" và \"bo-cuc\" bằng TIẾNG ANH, không có chữ nói/hát/chỉ tay/chữ trên hình.", "Shot %d: «%s» breaks a rule: %s. Rewrite it.") % (i, re.search(rx, txt, re.I).group(0), msg))
        if not s.get("action"):
            errs.append(_("Cảnh %d: thiếu hanh-dong.", "Shot %d: missing action.") % i)
    chung.bao_loi(errs, a.shown or str(f))
    aspect = {"doc": "9:16", "vertical": "9:16", "9x16": "9:16", "9:16": "9:16", "ngang": "16:9", "horizontal": "16:9", "16x9": "16:9"}.get(str(d.get("aspect", "9x16")).lower(), "9:16")
    # 03/12/2026: không ghi chữ "9:16" vào câu lệnh (Veo từng vẽ chữ "9:16" lên đỉnh khung); khổ đã chọn trong Flow
    ori = "Vertical portrait framing" if aspect == "9:16" else "Horizontal landscape framing"
    rules = ("She never points her finger at the camera; her gestures are open-palm and natural. She wears modest, fully covered clothing. "
             "There is no text, no sign, no logo and no brand name anywhere in the scene. She is completely silent the whole time: her lips stay gently closed in a soft smile, she never talks and never opens her mouth. "
             "Realistic, natural lighting, handheld smartphone look, no cinematic effects, no page-flip or transition effect at the end.")
    imgp = ("Photorealistic portrait of %s, %s. Neutral background, soft natural light, head and shoulders, looking slightly off-camera, relaxed smile. "
            "Modest clothing, no text, no logo, no jewellery with writing." % (desc, outfit or "plain modest clothes"))
    L = ["# %s\n" % _("CÂU LỆNH FLOW (dán nguyên văn, đừng dịch)", "FLOW PROMPTS (paste as they are)"),
         "== %s ==" % _("ẢNH NHÂN VẬT (Nano Banana, không tốn credit)", "CHARACTER IMAGE (Nano Banana, no credits)"), imgp, ""]
    for i, s in enumerate(shots, 1):
        L.append("== CLIP %d (%s) ==" % (i, s.get("id") or i))
        who = desc.rstrip(".") + ((", wearing " + outfit.rstrip(".")) if outfit else "")
        act = s["action"].strip().rstrip(".")
        act = act[:1].upper() + act[1:]
        sett = (s.get("setting") or "").strip().rstrip(".")
        L.append("%s. %s. %sCamera: %s. %s" % (who, act, (sett[:1].upper() + sett[1:] + ". ") if sett else "", "slow, steady, medium shot", rules) + (" %s, about 8 seconds, no captions and no numbers on screen." % ori))
        L.append("")
    kd = D(du_an, "kol")
    kd.mkdir(exist_ok=True)
    fn = "flow-prompts.txt" if chung.LANG == "en" else "cau-lenh-flow.txt"
    (kd / fn).write_text("\n".join(L), encoding="utf-8")
    anh = ch.get("image") or "%s/%s" % (kd.name, "character.png" if chung.LANG == "en" else "anh-nhan-vat.png")
    gd = "flow-guide.txt" if chung.LANG == "en" else "huong-dan-flow.txt"
    (kd / gd).write_text(FLOW_GUIDE[chung.LANG] % {"anh": anh, "aspect": aspect}, encoding="utf-8")
    print(_("Đã viết %d câu lệnh clip + 1 câu lệnh ảnh: %s", "Wrote %d clip prompts + 1 image prompt: %s") % (len(shots), kd / fn))
    print(_("Hướng dẫn bấm Flow: %s", "Click-by-click Flow guide: %s") % (kd / gd))
    print(_("DỪNG Ở ĐÂY. Báo người dùng: tự tạo clip trên Flow, tải vào %s/, rồi nhắn \"đã tải\".", "STOP HERE. Tell the user: make the clips in Flow yourself, download them into %s/, then say \"downloaded\".") % kd.name)


def cmd_insert(a):
    du_an = chung.du_an_tu_dong(a.du_an)
    pp = chung.tim_tep(du_an, a.plan, "ke-hoach")
    plan = norm(doc_json(pp))
    cards = plan.get("cards") or []
    if len(cards) < 3:
        raise Loi(_("Cần ít nhất 3 thẻ để chèn người dẫn đầu, giữa, cuối.", "Need at least 3 cards to place the host at the start, middle and end."))
    hosts = [x.strip() for x in a.kol.split(",") if x.strip()]
    if not hosts:
        raise Loi(_("Cho tên các clip kol, ví dụ --kol kol-1,kol-2,kol-3", "Give the host clip names, e.g. --kol kol-1,kol-2,kol-3"))
    while len(hosts) < 3:
        hosts.append(hosts[-1])
    spots = [(0, a.start), (len(cards) // 2, a.middle), (len(cards) - 1, a.end)]
    for (i, secs), h in zip(spots, hosts):
        c = cards[i]
        old = c.get("scene")
        old = old if isinstance(old, list) else [old]
        old = [o for o in old if o and not o.get("host")]
        c["scene"] = [{"host": h, "dur": secs}] + old
    plan["type"] = "host"
    out = D(du_an, "ke-hoach") / (plan["name"] + ".json")
    ghi_json(out, show(plan))
    print(_("Đã chèn người dẫn vào thẻ %s (%.1f / %.1f / %.1f giây). File: %s", "Host inserted in cards %s (%.1f / %.1f / %.1f s). File: %s") % (",".join(str(i + 1) for i, _s in spots), a.start, a.middle, a.end, out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=__import__("argparse").RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompts")
    p.add_argument("file")
    p.add_argument("--du-an", "--project", dest="du_an")
    p.add_argument("--shown", dest="shown", help=argparse.SUPPRESS)
    i = sub.add_parser("insert")
    i.add_argument("plan")
    i.add_argument("--kol", "--host", dest="kol", required=True)
    i.add_argument("--du-an", "--project", dest="du_an")
    i.add_argument("--start", "--dau", dest="start", type=float, default=2.0)
    i.add_argument("--middle", "--giua", dest="middle", type=float, default=1.5)
    i.add_argument("--end", "--cuoi", dest="end", type=float, default=2.0)
    a = ap.parse_args()
    (cmd_prompts if a.cmd == "prompts" else cmd_insert)(a)


if __name__ == "__main__":
    chung.run(main)
