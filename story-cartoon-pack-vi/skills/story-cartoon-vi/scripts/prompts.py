# -*- coding: utf-8 -*-
"""prompts.py - IN câu lệnh tạo ảnh cho từng cảnh (đoạn mô tả nhân vật lặp nguyên văn ở đầu mọi câu) để bạn DÁN vào ChatGPT. / PRINT the image prompts, one per scene, with the character description repeated verbatim at the start of every prompt, to PASTE into ChatGPT.

  python prompts.py kich-ban.json            # in ra màn hình và ghi anh-prompt.txt cạnh kịch bản
Máy KHÔNG tự tạo ảnh và không gọi dịch vụ nào: chỉ in chữ. Bạn dán từng câu vào ChatGPT, tải ảnh về, đặt vào anh/ theo thứ tự (tên bất kỳ). / The tool never makes images or calls any service: it only prints text.

Vì sao ChatGPT: đo 06/12/2026, ảnh ChatGPT KHÔNG có hình mờ; ảnh Google Flow và Gemini ở Việt Nam có sao 4 cánh ở góc dưới phải (không gỡ được, trừ gói Ultra 20x). / Why ChatGPT: measured 2026-12-06, ChatGPT images carry NO watermark; Google Flow and Gemini images in Vietnam carry a four-point star at the bottom right (not removable except on Ultra 20x).
"""
import sys
from pathlib import Path

import chung
from chung import _, Loi

DUOI = ("Vertical 9:16 portrait composition, cinematic framing with the main subject in the upper two thirds and a calm lower third, "
        "absolutely no text, no letters, no logo, no watermark.")
DUOI_NGANG = ("Wide 16:9 landscape composition, cinematic framing with the main subject near the centre and a calm lower strip, "
              "absolutely no text, no letters, no logo, no watermark.")


def tao(kb):
    nv = (kb.get("nhan_vat") or "").strip()
    st = (kb.get("phong_cach") or "").strip()
    if not nv:
        raise Loi(_("Kịch bản chưa có \"nhan_vat\" (đoạn mô tả nhân vật, viết bằng tiếng Anh, thật cụ thể: loài, màu, mắt, tai, lông...). Đoạn này được lặp ở đầu MỌI câu lệnh để nhân vật không đổi.",
                    "The scenario has no \"character\" (a concrete description of the character in English: species, colours, eyes, ears, fur...). It is repeated at the start of EVERY prompt so the character stays the same."))
    out = []
    for i, c in enumerate(kb["canh"], 1):
        mt = (c.get("mo_ta_anh") or "").strip()
        if not mt:
            raise Loi(_("Cảnh %d chưa có \"mo_ta_anh\" (mô tả cảnh bằng tiếng Anh: chỗ nào, nhân vật làm gì, ánh sáng).", "Scene %d has no \"image_prompt\" (describe the scene in English: where, what the character does, the light).") % i)
        ref = "" if i == 1 else "Use the attached image from scene 1 as the character reference and keep the character exactly the same. "
        out.append("Generate an image: %s%s %s %s %s" % (ref, nv.rstrip(".") + ".", mt.rstrip(".") + ".", (st.rstrip(".") + ".") if st else "", DUOI_NGANG if chung.la_ngang(kb) else DUOI))
    return [" ".join(o.split()) for o in out]


def main():
    if len(sys.argv) < 2:
        print("python prompts.py <kich-ban.json>"); return 1
    kich_ban = Path(sys.argv[1]).resolve()
    kb = chung.nap_kich_ban(kich_ban)
    ds = tao(kb)
    n = len(ds)
    L = []
    L.append(_("CÂU LỆNH TẠO ẢNH (%d cảnh). Dán TỪNG câu vào ChatGPT (cuộc trò chuyện mới, cùng một cuộc cho cả bộ). Cảnh 2 trở đi: ĐÍNH kèm ảnh cảnh 1 để giữ nhân vật.",
               "IMAGE PROMPTS (%d scenes). Paste ONE prompt at a time into ChatGPT (one conversation for the whole set). From scene 2 on: ATTACH the scene 1 image to keep the character.") % n)
    L.append(_("Tải ảnh về và đặt vào thư mục anh/ theo thứ tự cảnh (tên bất kỳ, máy sắp theo số tự nhiên). Ảnh khổ %s, càng lớn càng nét.", "Download the images into the anh/ folder in scene order (any names; sorted by natural number). %s, bigger is sharper.") % (_("ngang 16:9", "Landscape 16:9") if chung.la_ngang(kb) else _("dọc 9:16", "Vertical 9:16")))
    L.append("")
    for i, d in enumerate(ds, 1):
        L.append("Câu lệnh %d:" % i if chung.LANG == "vi" else "Prompt %d:" % i)
        L.append(d)
        L.append("")
    L.append(_("BẢNG NHẤT QUÁN NHÂN VẬT", "CHARACTER CONSISTENCY TABLE"))
    for i, c in enumerate(kb["canh"], 1):
        L.append("  %s %d -> anh/a%d.png | %s | %s" % (_("cảnh", "scene"), i, i, _("tham chiếu: không (ảnh gốc)", "reference: none (master image)") if i == 1 else _("tham chiếu: đính ảnh cảnh 1", "reference: attach scene 1 image"), (c.get("cau") or "")[:60]))
    L.append("")
    L.append(_("NHỚ: Flow và Gemini ở Việt Nam đóng hình mờ sao 4 cánh ở góc dưới phải; ChatGPT không (đo 06/12/2026). Sau khi thả ảnh vào anh/, chạy watermark.py để kiểm; máy chỉ báo, không xoá.",
               "NOTE: Flow and Gemini in Vietnam stamp a four-point-star watermark at the bottom right; ChatGPT does not (measured 2026-12-06). After dropping the images into anh/, run watermark.py to check; it only reports, never removes."))
    txt = "\n".join(L)
    print(txt)
    (kich_ban.parent / "anh-prompt.txt").write_text(txt + "\n", encoding="utf-8")
    print(_("\nĐã ghi %s", "\nWritten to %s") % (kich_ban.parent / "anh-prompt.txt"))
    return 0


if __name__ == "__main__":
    chung.run(main)
