# -*- coding: utf-8 -*-
# BÀI MẪU: giới thiệu 5 phút (chế độ thuyết trình).
# Đề tài trung tính: giới thiệu với nhóm một thói quen nhỏ, "bảng việc chung ba cột".
# Chạy chấm: python may/cham_bai.py <file này> --che-do thuyet-trinh --phut 5
# Chỗ cần chuyện thật của người nói để ở khối fill. Không có số liệu nào được bịa trong bài này.
# Định dạng đầy đủ: xem đầu file may/noidung-mau.py
#
# Sợi chỉ xuyên suốt: việc nhìn thấy được thì mới xong được.

SECTIONS = []

SECTIONS.append(dict(
 id="mo", title="Mở đầu", t0=0, t1=1.6, extra=0.9,
 extra_note="lượt giơ tay và chuyện thật của người nói",
 techs=[
  "Mở bài trong 30 giây đầu: câu hỏi mở ngay sau khi slide đã bật.",
  "Hỏi giơ tay / thăm dò khán giả: ai từng quên một việc đã hứa, người nói giơ tay trước.",
  "Thú nhận trước: người nói kể việc của chính mình bị sót (khối fill).",
  "Vòng mở: hứa cuối bài sẽ nói tờ giấy nhớ dùng làm gì.",
 ],
 slides=[
  ("mo", "Một tờ giấy nhớ", "Một tờ giấy nhớ màu vàng dán hơi lệch ở cạnh màn hình máy tính, ánh sáng buổi sáng, trên giấy để trống."),
  ("ban_do", "Ba cột. Ba phút.", "Ba ô chữ nhật trống xếp cạnh nhau trên một bảng trắng, chưa có gì trong các ô."),
 ],
 blocks=[
  ("stage", "[Bước lên, chưa nói gì. {s:mo} đã bật. Dừng 3 giây.]"),
  ("say", "hoc", "Trong tuần này, ai từng quên một việc mà mình đã hứa sẽ làm?"),
  ("stage", "[hỏi: ai từng quên một việc đã hứa? Mời giơ tay. Người nói giơ tay trước.]"),
  ("fill", "[NGƯỜI NÓI KỂ CHUYỆN THẬT CỦA MÌNH, khoảng 30 giây: một việc từng bị sót vì chỉ nằm trong đầu hoặc trong tin nhắn. Cần: việc gì, ai liên quan, chuyện gì xảy ra sau đó. Không nêu tên người.]"),
  ("say", "y", "Chuyện này không hiếm. Việc nằm trong đầu mỗi người thì chỉ người đó nhìn thấy. Khi người đó bận, ốm hoặc nghỉ phép, việc ấy cũng biến mất theo."),
  ("say", "hoc", "Hôm nay mình xin ba phút để giới thiệu một thứ rất nhỏ: một bảng ba cột."),
  ("say", "y", "Không cần phần mềm mới, không cần thêm buổi họp. Chỉ cần một chỗ để cả nhóm cùng nhìn."),
  ("say", "y", "Cuối bài, mình sẽ nói tờ giấy nhớ này dùng để làm gì."),
  ("stage", "[bật {s:ban_do}. Giơ ba ngón tay.]"),
  ("say", "hoc", "Ba cột. Ba phút. Và một việc làm ngay tuần này."),
 ]))

SECTIONS.append(dict(
 id="bang", title="Bảng ba cột", t0=1.6, t1=3.8, extra=0.6,
 extra_note="cả phòng chọn một cột bằng cách giơ tay",
 techs=[
  "Chia ba phần, đặt tên khung: ba cột ĐANG LÀM, CHỜ, XONG.",
  "Quy tắc ba: ba cột, ba chữ ngắn, một câu mỗi cột.",
  "Thoại trực tiếp / nhập vai: câu hỏi quen \"việc đó đến đâu rồi?\" nói bằng giọng sếp.",
  "Trước / sau: cùng một việc, một lần nằm trong đầu, một lần nằm trên bảng.",
  "Hỏi giơ tay / thăm dò khán giả: chọn cột sẽ đầy nhất.",
 ],
 slides=[
  ("ba_cot", "ĐANG LÀM · CHỜ · XONG", "Một bảng trắng chia ba cột, mỗi cột có vài mảnh giấy nhớ khác màu, giấy để trống."),
  ("truoc_sau", "Trong đầu. Trên bảng.", "Ảnh đôi: bên trái là bóng đầu người nhìn nghiêng với nhiều chấm lộn xộn, bên phải là bảng ba cột gọn gàng."),
 ],
 blocks=[
  ("stage", "[bật {s:ba_cot}]"),
  ("say", "hoc", "Bảng này chỉ có ba cột. Đang làm. Chờ. Xong."),
  ("say", "y", "Mỗi việc là một mảnh giấy nhớ hoặc một dòng trên màn hình chung, và việc nào cũng có tên người nhận."),
  ("say", "y", "Cột đang làm là việc có người đang cầm. Cột chờ là việc đã làm một nửa và đang đợi ai đó trả lời hoặc duyệt. Cột xong là việc đã giao."),
  ("say", "y", "Có một luật nhỏ để bảng không phình ra: mỗi người chỉ giữ tối đa ba việc ở cột đang làm. Muốn thêm việc thứ tư thì phải đưa một việc sang cột chờ hoặc cột xong."),
  ("say", "hoc", "Ba việc đang làm, không hơn."),
  ("say", "y", "Mỗi sáng, cả nhóm đứng trước bảng và đọc lướt một lượt. Không họp, không báo cáo, chỉ đọc. Cuối ngày, mỗi người chuyển mảnh giấy của mình sang đúng cột."),
  ("stage", "[Đổi giọng nhập vai. Hỏi chậm, giọng người quản lý.]"),
  ("say", "hoc", "Ngày thường mình hỏi: việc đó đến đâu rồi? Câu hỏi ấy chỉ mất một lúc, nhưng nó ngắt dòng suy nghĩ của người được hỏi."),
  ("say", "y", "Có bảng, mình nhìn là biết. Không cần hỏi."),
  ("stage", "[bật {s:truoc_sau}]"),
  ("say", "hoc", "Trong đầu thì chỉ mình mình thấy. Trên bảng thì cả nhóm cùng thấy."),
  ("stage", "[hỏi: nếu nhóm mình có bảng này từ thứ Hai, cột nào sẽ đầy nhất? Mời giơ tay chọn một cột. Chờ cả phòng 20 giây.]"),
  ("say", "hoc", "Nhìn thấy việc, mới xong việc."),
 ]))

SECTIONS.append(dict(
 id="ket", title="Kết", t0=3.8, t1=5, extra=0.4,
 extra_note="dừng trước câu chốt",
 techs=[
  "Gọi lại: tờ giấy nhớ ở slide mở đầu.",
  "Vòng mở: đóng lại lời hứa ở phần mở đầu.",
  "Khẩu quyết / câu chốt mang về: nhìn thấy việc, mới xong việc.",
  "Đối xứng tương phản: trong đầu và trên bảng.",
  "Dừng có chủ đích: dừng 3 giây trước câu chốt.",
 ],
 slides=[
  ("ket", "Một tờ giấy nhớ. Một cột.", "Tờ giấy nhớ màu vàng của slide đầu, nay đã dán ngay ngắn vào cột cuối của bảng ba cột, giấy để trống."),
 ],
 blocks=[
  ("stage", "[bật {s:ket}. Cầm tờ giấy nhớ lên.]"),
  ("say", "hoc", "Mình đã hứa cuối bài sẽ nói tờ giấy nhớ này dùng để làm gì."),
  ("say", "y", "Nó là việc đầu tiên của anh chị. Chọn một việc đang nằm trong đầu, viết lên tờ giấy này, rồi dán vào cột đang làm."),
  ("say", "y", "Nếu thứ Hai tuần sau bảng vẫn trống, mình không trách ai. Mình chỉ hỏi: việc nào còn nằm trong đầu mà chưa lên bảng?"),
  ("stage", "[dừng 3 giây. Nói chậm.]"),
  ("say", "hoc", "Một tờ giấy nhớ. Một việc. Một cột. Làm ngay hôm nay."),
  ("say", "hoc", "Nhìn thấy việc, mới xong việc. Cảm ơn mọi người."),
 ]))

SLACK = dict(title="Dư giờ", t0=5, t1=6, blocks=[("note", "Hỏi đáp hoặc bù giờ.")])
