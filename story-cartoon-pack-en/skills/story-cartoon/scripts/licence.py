# -*- coding: utf-8 -*-
"""licence.py - bảng giấy phép của từng thành phần video vừa dựng, theo ĐÚNG lựa chọn của bạn. / Licence table of every component, matching YOUR choices.

Chạy riêng:  python licence.py kich-ban.json     (đọc giong/so.json, nhac/nguon.txt, giong/nguon.txt, anh/nguon.txt nếu có)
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


def bang(da, kb, nhac_tep=None):
    da = Path(da)
    d = []
    # ---- ảnh
    ng = (kb.get("nguon_anh") or "").lower()
    ghi_anh = doc_ghi_chu(da / "anh" / "nguon.txt")
    if "chatgpt" in ng or "openai" in ng:
        a = _("ChatGPT (OpenAI). Đo 06/12/2026: ảnh KHÔNG có hình mờ nhìn thấy. Dùng thương mại hay không phụ thuộc điều khoản OpenAI và gói của bạn: bạn tự đọc điều khoản.",
              "ChatGPT (OpenAI). Measured 2026-12-06: images have NO visible watermark. Commercial use depends on OpenAI's terms and your plan: read the terms yourself.")
    elif "flow" in ng or "gemini" in ng or "google" in ng or "nano" in ng:
        a = _("Google (Flow/Gemini). Ở Việt Nam ảnh bị đóng HÌNH MỜ ngôi sao 4 cánh ở góc dưới phải (đo 06/12/2026), không gỡ được trừ gói Ultra 20x. Đăng ảnh có hình mờ lên kênh là việc bạn tự cân nhắc. Có thêm SynthID vô hình. Điều khoản dùng thương mại: bạn tự đọc.",
              "Google (Flow/Gemini). In Vietnam images carry a VISIBLE four-point-star watermark at the bottom right (measured 2026-12-06), not removable except on the Ultra 20x plan. Whether to post watermarked images is your call. Invisible SynthID is added too. Commercial terms: read them yourself.")
    else:
        a = _("Chưa khai nguồn ảnh (\"nguon_anh\" trong kịch bản). Bạn tự đọc điều khoản của công cụ đã tạo ảnh; ảnh có hình mờ thì máy chỉ báo, không xoá.",
              "Image source not declared (\"image_source\" in the scenario). Read the terms of the tool that made the images yourself; if an image has a watermark the tool only reports it, never removes it.")
    d.append((_("Ảnh", "Images"), a + ((" | " + ghi_anh) if ghi_anh else "")))
    # ---- giọng
    so = None
    try:
        so = chung.doc_json(da / "giong" / "so.json")
    except Exception:
        pass
    ghi_g = doc_ghi_chu(da / "giong" / "nguon.txt")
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
    elif che == "none":
        g = _("Không có giọng.", "No voice.")
    elif so is None and (da / "giong").exists() and any((da / "giong").iterdir()):
        g = _("Giọng do bạn đưa vào giong/ (không qua voice.py): máy không biết nguồn. Bạn tự ghi nguồn và giấy phép vào giong/nguon.txt (vd ElevenLabs bậc Free: chỉ phi thương mại và phải ghi nguồn).",
              "Voice files you placed in giong/ yourself (not made by voice.py): the tool does not know the source. Write the source and licence into giong/nguon.txt (e.g. ElevenLabs Free tier: non-commercial and attribution required).")
    else:
        g = _("Không có giọng.", "No voice.")
    d.append((_("Giọng", "Voice"), g + ((" | " + ghi_g) if ghi_g else "")))
    # ---- nhạc
    if nhac_tep:
        ghi_n = doc_ghi_chu(da / "nhac" / "nguon.txt")
        n = _("Bài '%s' do bạn tải từ thư viện âm thanh của YouTube. Mỗi bài có điều kiện riêng: bài ghi \"Attribution required\" phải ghi nguồn trong mô tả video; bài không yêu cầu thì không cần. Đọc cột Attribution của bài đó. Máy không tạo nhạc và không đoán giấy phép.",
              "Track '%s' downloaded by you from the YouTube Audio Library. Each track has its own terms: a track marked \"Attribution required\" needs credit in the video description, others do not. Read that track's Attribution column. The tool makes no music and does not guess a licence.") % Path(nhac_tep).name
        d.append((_("Nhạc", "Music"), n + ((" | " + _("DÒNG GHI NGUỒN CHO MÔ TẢ: ", "CREDIT LINE FOR THE DESCRIPTION: ") + ghi_n) if ghi_n else _(" | Chưa có nhac/nguon.txt: ghi tên bài và dòng ghi nguồn vào đó để dán vào mô tả.", " | No nhac/nguon.txt yet: write the track name and credit line there to paste into the description."))))
    else:
        d.append((_("Nhạc", "Music"), _("Không dùng nhạc.", "No music.")))
    d.append((_("Chuyển động, phụ đề", "Motion, subtitles"), _("Mã dựng của bộ skill này (vẽ bằng Chrome thật + ffmpeg trên máy bạn): không dính giấy phép ngoài, không tốn credit.", "Render code of this skill (drawn by real Chrome + ffmpeg on your machine): no external licence, no credits.")))
    d.append((_("Phông chữ", "Font"), "Be Vietnam Pro (SIL Open Font License 1.1, khung/font/OFL.txt)"))
    d.append((_("Công cụ", "Tools"), "Playwright (Apache-2.0), Pillow (HPND), numpy (BSD-3-Clause), ffmpeg (LGPL/GPL tuỳ bản dựng / depending on build), whisper.cpp (MIT, tuỳ chọn / optional)"))
    return d


def in_bang(d):
    out = [_("BẢNG GIẤY PHÉP THÀNH PHẦN (theo lựa chọn của bạn)", "COMPONENT LICENCE TABLE (matching your choices)")]
    for k, v in d:
        out.append("  - %s: %s" % (k, v))
    return "\n".join(out)


def main():
    if len(sys.argv) < 2:
        print("python licence.py <kich-ban.json>"); return 1
    kb = chung.nap_kich_ban(sys.argv[1])
    da = Path(sys.argv[1]).resolve().parent
    import prep
    nh = prep.kiem(da, kb, in_ra=False)["nhac"]
    print(in_bang(bang(da, kb, nh)))
    return 0


if __name__ == "__main__":
    chung.run(main)
