# -*- coding: utf-8 -*-
# Kịch bản bài nói. Token {s:key} trong khối stage = bật slide key.
# Khối: ('say','hoc'|'y',text)  hoc = câu người nói học thuộc nguyên văn; y = nói theo ý
#       ('stage',text)  chỉ dẫn sân khấu, viết trong [ ]
#       ('fill',text)   chỗ người nói tự điền (chuyện thật, thông tin chưa có), viết trong [ ]
#       ('game',tiêu đề,[khối...])  trò chơi / hoạt động có khối con
#       ('note',text)   chỉ dùng trong SLACK
# Mỗi phần: t0/t1 = phút bắt đầu/kết thúc theo kế hoạch; extra = số phút dừng, chờ, thực hành (không phải lời nói)
# techs = tên kỹ thuật đã dùng (lấy đúng tên trong tham-khao/do-nghe-1.md và do-nghe-2.md)
# slides = (key, chữ trên slide ≤7 từ, mô tả hình để vẽ)

SECTIONS = []

SECTIONS.append(dict(
 id="mo", title="Mở đầu", t0=0, t1=5, extra=1.5,
 extra_note="các lần dừng và một lượt giơ tay",
 techs=[
  "Mở bài trong 30 giây đầu: ...",
  "Vòng mở (open loop): ...",
  "Bản đồ bài, chia ba phần: ...",
 ],
 slides=[
  ("mo", "Chữ slide mở đầu", "Mô tả hình: một đồ vật cụ thể sẽ quay lại ở phần kết."),
  ("ban_do", "Ba phần · ba chữ", "Ba biểu tượng cho ba phần."),
 ],
 blocks=[
  ("stage", "[Bước lên, chưa nói gì. {s:mo} đã bật. Dừng 3 giây.]"),
  ("say", "hoc", "Câu mở đầu học thuộc."),
  ("stage", "[hỏi: ... Mời giơ tay. Người nói giơ tay trước.]"),
  ("fill", "[NGƯỜI NÓI KỂ CHUYỆN THẬT, 30 giây: ...]"),
  ("stage", "[bật {s:ban_do}. Giơ ba ngón tay.]"),
  ("say", "hoc", "Hôm nay mình mang về cho anh chị ba thứ."),
 ]))

SECTIONS.append(dict(
 id="ket", title="Kết", t0=5, t1=8, extra=0.5,
 extra_note="dừng trước câu chốt",
 techs=[
  "Gọi lại (callback) đồ vật ở phần mở đầu.",
  "Khẩu quyết mang về.",
  "Một việc làm ngay tối nay.",
 ],
 slides=[
  ("ket", "Câu chốt mang về", "Đồ vật của phần mở đầu, nay ở trạng thái khác."),
 ],
 blocks=[
  ("stage", "[bật {s:ket}]"),
  ("say", "hoc", "Câu chốt. Nhắc lại chữ trên slide mở đầu."),
 ]))

SLACK = dict(title="Dư giờ", t0=8, t1=10, blocks=[("note", "Hỏi đáp hoặc bù giờ.")])
PROMPTS = []
ONEPAGE = [("0–5′  MỞ ĐẦU", ["Câu mở.", "Giơ tay."]), ("5–8′  KẾT", ["Câu chốt."])]
