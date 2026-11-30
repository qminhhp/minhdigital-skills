# -*- coding: utf-8 -*-
# Kịch bản thử, 3 phần, khoảng 4 phút. Nội dung giả để thử máy chấm và máy xuất trang đọc.
# Cách thử (trong thư mục skill, Mac: python3, Windows: python hoặc py -3):
#   python may/cham_bai.py vi-du/kich-ban-thu.py --che-do thuyet-trinh --phut 4
#   python may/xem_bai.py  vi-du/kich-ban-thu.py
# Định dạng đầy đủ: xem đầu file may/noidung-mau.py

SECTIONS = []

SECTIONS.append(dict(
 id="mo", title="Mở đầu", t0=0, t1=1.5, extra=0.5,
 extra_note="một lượt giơ tay",
 techs=[
  "Mở bài trong 30 giây đầu: câu hỏi kèm con số.",
  "Vòng mở (open loop): hứa một việc sẽ làm ở cuối bài.",
  "Bản đồ bài, chia ba phần: giơ ba ngón tay.",
 ],
 slides=[
  ("mo", "Ly cà phê nguội", "Một ly cà phê nguội cạnh bàn phím, ánh sáng sớm, không có chữ."),
 ],
 blocks=[
  ("stage", "[Bước lên, chưa nói gì. {s:mo} đã bật. Dừng 3 giây.]"),
  ("say", "hoc", "Tuần trước, mình đếm được ba giờ đồng hồ chỉ để chép lại cùng một bảng giá. Ba giờ. Một tuần."),
  ("say", "hoc", "Ai trong phòng này cũng từng ngồi chép như vậy?"),
  ("stage", "[hỏi: ai từng làm việc này? Mời giơ tay. Người nói giơ tay trước.]"),
  ("say", "y", "Cuối buổi, mình sẽ cho anh chị thấy ly cà phê này nguội hay còn nóng."),
  ("stage", "[Giơ ba ngón tay.]"),
  ("say", "hoc", "Hôm nay mình mang về cho anh chị ba việc. Ba thôi."),
 ]))

SECTIONS.append(dict(
 id="than", title="Ba việc nhờ AI làm ngay", t0=1.5, t1=3, extra=0.5,
 extra_note="cả phòng làm thử một việc",
 techs=[
  "Quy tắc ba: ba việc, mỗi việc một chữ.",
  "Thoại trực tiếp: nhập vai sếp và nhân viên.",
  "Kể một chuyện có chi tiết cụ thể.",
 ],
 slides=[
  ("ba", "Chép. Soát. Soạn.", "Ba biểu tượng đơn giản: tờ giấy, kính lúp, cây bút. Không có chữ."),
 ],
 blocks=[
  ("stage", "[bật {s:ba}]"),
  ("say", "hoc", "Chép. Soát. Soạn. Việc một: chép. Việc hai: soát. Việc ba: soạn."),
  ("say", "y", "Chép là những việc lặp lại, như bảng giá hay danh sách khách. Giao cho AI, mười phút xong."),
  ("fill", "[NGƯỜI NÓI KỂ MỘT CHUYỆN THẬT, 30 giây: lần gần nhất mình mất hàng giờ chép tay. Cần: ở đâu, mất bao lâu, ai biết chuyện.]"),
  ("stage", "[Đổi giọng nhập vai. Sếp: ra lệnh ngắn. Nhân viên: dạ vâng.]"),
  ("say", "hoc", "Sếp bảo: em làm báo giá đi. Nhân viên: dạ, báo giá cho ai ạ? Bao nhiêu mặt hàng? Giá nào?"),
  ("say", "y", "Câu hỏi của nhân viên chính là thứ AI cũng cần. Đưa đủ, nó làm đúng."),
  ("stage", "[Mời cả phòng làm thử: viết ba câu hỏi mà AI sẽ hỏi lại. Chờ cả phòng 30 giây.]"),
 ]))

SECTIONS.append(dict(
 id="ket", title="Kết", t0=3, t1=4, extra=0.5,
 extra_note="dừng trước câu chốt",
 techs=[
  "Gọi lại (callback): ly cà phê ở phần mở đầu.",
  "Khẩu quyết mang về: chép, soát, soạn.",
  "Một việc làm ngay tối nay.",
 ],
 slides=[
  ("ket", "Chép. Soát. Soạn.", "Ly cà phê ở slide đầu, nay còn nóng, hơi bốc lên. Không có chữ."),
 ],
 blocks=[
  ("stage", "[bật {s:ket}. Nâng ly lên.]"),
  ("say", "hoc", "Ly cà phê này còn nóng. Vì ba giờ chép tay của mình đã nhường chỗ cho mười phút."),
  ("say", "hoc", "Tối nay, anh chị chọn một việc chép tay, và giao nó cho AI. Một việc thôi."),
  ("say", "hoc", "Chép. Soát. Soạn. Cảm ơn anh chị."),
 ]))

SLACK = dict(title="Dư giờ", t0=4, t1=6, blocks=[("note", "Hỏi đáp hoặc bù giờ.")])
