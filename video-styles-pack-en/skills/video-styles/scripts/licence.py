# -*- coding: utf-8 -*-
"""licence.py - bảng giấy phép của từng thành phần video 3D vừa dựng, theo ĐÚNG lựa chọn của bạn. / Licence table of every component of the 3D video, matching YOUR choices.

Chạy riêng:  python licence.py kich-ban.json [--giong giong]     (đọc giong/so.json, giong/nguon.txt, nhac/nguon.txt nếu có)
render.py tự in bảng này ở cuối mỗi lần dựng và ghi xuat/<tên>.giay-phep.txt.
Chỗ chưa chắc ghi "bạn tự đọc điều khoản": máy KHÔNG đoán giấy phép thay bạn. / Where unsure it says "read the terms yourself": the tool never guesses a licence for you.
"""
import sys
from pathlib import Path

import chung
from chung import _


def doc_ghi_chu(p):
    try:
        return Path(p).read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def bang(da, kb, giong_dir=None, nhac_tep=None):
    da = Path(da)
    gd = Path(giong_dir) if giong_dir else da / "giong"
    d = []
    d.append((_("Hình 3D (nhân vật, bối cảnh, phong cách)", "3D picture (characters, settings, styles)"),
              _("Vẽ bằng code của bộ skill này (khối cơ bản, ánh sáng, vật liệu và hậu kỳ viết sẵn) trên máy bạn: KHÔNG có ảnh AI nào, KHÔNG có hình mờ, không tốn credit. Hình do bạn tạo ra là của bạn; texture nếu bạn tự thêm (CC0 hay khác) thì bạn tự đọc điều khoản.",
                "Drawn by this skill's own code (basic shapes, lights, materials and post-processing) on your machine: NO AI images, NO watermark, no credits. What you render is yours; if you add your own textures (CC0 or other) read their terms yourself.")))
    if kb.get("_tu_do"):
        d.append((_("Tệp cảnh (chế độ tự do)", "Scene file (free mode)"),
                  _("canh.js phong cách '%s': mã do skill viết sẵn và AI/bạn sửa cho đề mới, vẽ trên máy bạn; không ảnh AI, không hình mờ. Nếu bạn tự thêm ảnh/texture thì tự đọc điều khoản của chúng.",
                    "canh.js of the '%s' style: code shipped with the skill and edited by the AI/you for the new topic, drawn on your machine; no AI images, no watermark. If you add your own images/textures, read their terms yourself.") % kb["_tu_do"]))
    if any((c.get("spec") for c in kb.get("canh", []))):
        d.append((_("Đặc tả cảnh (scene-spec.json)", "Scene spec (scene-spec.json)"), _("Tệp bạn đưa vào: nguồn và giấy phép là của bạn (nếu xuất từ Blender hay model tải về, bạn tự đọc điều khoản của model).", "A file you supplied: its source and licence are yours to check (if exported from Blender or a downloaded model, read that model's terms yourself).")))
    so = None
    try:
        so = chung.doc_json(gd / "so.json")
    except Exception:
        pass
    ghi_g = doc_ghi_chu(gd / "nguon.txt")
    che = (so or {}).get("che_do")
    if che == "own":
        g = _("Giọng tự thu của bạn: không dính giấy phép của ai, không gửi đi đâu.", "Your own recorded voice: no third-party licence, nothing sent anywhere.")
    elif che == "omnivoice":
        g = _("OmniVoice: mã Apache-2.0 nhưng TRỌNG SỐ MODEL là CC-BY-NC = CẤM dùng thương mại (video kiếm tiền, nhận tài trợ, bán hàng). Chỉ dùng học/thử. Nhân bản giọng chỉ khi đó là giọng của bạn hoặc người đã đồng ý.",
              "OmniVoice: code Apache-2.0 but the MODEL WEIGHTS are CC-BY-NC = NO commercial use (monetised, sponsored or selling videos). Learning/tests only. Clone a voice only if it is yours or the person agreed.")
    elif che == "gemini":
        g = _("Gemini TTS bậc miễn phí: miễn phí khi dự án khoá không gắn thanh toán; Google CÓ THỂ dùng chữ bạn gửi để cải thiện sản phẩm. Điều khoản dùng thương mại của đầu ra: bạn tự đọc điều khoản Google.",
              "Gemini TTS free tier: free while the key's project has no billing account; Google MAY use the text you sent to improve its products. Commercial terms for the output: read Google's terms yourself.")
    elif che == "other":
        g = _("Giọng do bạn đưa vào từ nguồn khác (ví dụ ElevenLabs): máy không biết điều khoản. Bạn tự ghi nguồn và giấy phép vào giong/nguon.txt (ElevenLabs bậc Free: chỉ phi thương mại và phải ghi nguồn).",
              "Voice from another source you supplied (e.g. ElevenLabs): the tool does not know its terms. Write the source and licence into giong/nguon.txt (ElevenLabs Free tier: non-commercial and attribution required).")
    elif che == "none" or not gd.exists() or not any(gd.iterdir()):
        g = _("Không có giọng.", "No voice.")
    else:
        g = _("Giọng do bạn đưa vào giong/ (không qua voice.py): máy không biết nguồn. Bạn tự ghi nguồn và giấy phép vào giong/nguon.txt.", "Voice files you placed in giong/ yourself (not made by voice.py): the tool does not know the source. Write the source and licence into giong/nguon.txt.")
    d.append((_("Giọng", "Voice"), g + ((" | " + ghi_g) if ghi_g else "")))
    nh = kb.get("nhac")
    if nhac_tep or (isinstance(nh, dict) and nh.get("tep")):
        tep = nhac_tep or nh.get("tep")
        d.append((_("Nhạc", "Music"), _("Bài '%s' do bạn đưa vào: nguồn và giấy phép là của bạn (thư viện âm thanh YouTube: bài ghi \"Attribution required\" phải ghi nguồn trong mô tả). Máy không đoán giấy phép.", "Track '%s' supplied by you: its source and licence are yours to check (YouTube Audio Library: a track marked \"Attribution required\" needs credit in the description). The tool does not guess a licence.") % Path(str(tep)).name))
    elif nh is False:
        d.append((_("Nhạc", "Music"), _("Không dùng nhạc.", "No music.")))
    else:
        d.append((_("Nhạc và hiệu ứng", "Music and effects"), _("Nhạc và hiệu ứng nhẹ do audio.py của skill tự tổng hợp bằng toán trên máy bạn: không lấy mẫu của ai, không dính giấy phép ngoài.", "Music and light effects are synthesised by the skill's audio.py with maths on your machine: no samples from anyone, no external licence.")))
    d.append((_("Chuyển động, phụ đề", "Motion, subtitles"), _("Mã dựng của bộ skill này (vẽ bằng Chrome thật + ffmpeg trên máy bạn).", "Render code of this skill (drawn by real Chrome + ffmpeg on your machine).")))
    d.append((_("Thư viện 3D", "3D library"), "Three.js r170 (MIT, khung/three.module.js)"))
    d.append((_("Phông chữ", "Font"), "Be Vietnam Pro (SIL Open Font License 1.1, khung/font/OFL.txt)" + ("; Patrick Hand (SIL OFL 1.1, khung/font/OFL-PatrickHand.txt)" if kb.get("_tu_do") else "")))
    d.append((_("Công cụ", "Tools"), "Playwright (Apache-2.0), Pillow (HPND), numpy (BSD-3-Clause), ffmpeg (LGPL/GPL tuỳ bản dựng / depending on build), whisper.cpp (MIT, tuỳ chọn / optional)"))
    return d


def in_bang(d):
    out = [_("BẢNG GIẤY PHÉP THÀNH PHẦN (theo lựa chọn của bạn)", "COMPONENT LICENCE TABLE (matching your choices)")]
    for k, v in d:
        out.append("  - %s: %s" % (k, v))
    out.append(_("  Tôi không phải luật sư; hãy đọc điều khoản từng hãng vào ngày bạn làm.", "  I am not a lawyer; read each vendor's terms on the day you publish."))
    return "\n".join(out)


def main():
    if len(sys.argv) < 2:
        print("python licence.py <kich-ban.json> [giong-dir]"); return 1
    kb = chung.nap_kich_ban(sys.argv[1])
    da = Path(sys.argv[1]).resolve().parent
    print(in_bang(bang(da, kb, sys.argv[2] if len(sys.argv) > 2 else None)))
    return 0


if __name__ == "__main__":
    chung.run(main)
