# -*- coding: utf-8 -*-
# BÀI MẪU: workshop 60 phút (chế độ bài giảng, nhịp tương tác 90/20/8).
# Đề tài trung tính: viết email công việc ngắn, rõ, dễ được trả lời. Khung: VIỆC, HẠN, NGƯỜI.
# Chạy chấm: python may/cham_bai.py <file này> --che-do bai-giang --phut 60
# Các "thư mẫu" trong bài là thư giả do bài này tự viết để làm ví dụ; chuyện thật của người dạy để ở khối fill.
# Không có số liệu nào được bịa trong bài này.
# Định dạng đầy đủ: xem đầu file may/noidung-mau.py
#
# Sợi chỉ xuyên suốt: một thư, một việc; người đọc biết mình cần làm gì ngay ở dòng đầu.

SECTIONS = []

# ---------------------------------------------------------------- 1. Kết nối (0-8)
SECTIONS.append(dict(
 id="ketnoi", title="Kết nối", t0=0, t1=8, extra=5.8,
 extra_note="lượt giơ tay, chuyện thật của người dạy, đoán trước, người học viết nhanh",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: khung của cả buổi, phần này là Kết nối.",
  "Mở bài trong 30 giây đầu: câu hỏi về hộp thư chưa đọc, kèm giơ tay chọn mốc.",
  "Hỏi giơ tay / thăm dò khán giả: ba mốc số thư chưa đọc, người dạy giơ tay trước.",
  "Thú nhận trước: người dạy kể một thư của chính mình từng gây hiểu lầm (khối fill).",
  "Lời hứa có con số + một câu uy tín: sáu mươi phút, ba việc; câu uy tín do người dạy điền ở khối fill.",
  "Cho đoán trước rồi mới nói đáp án: đoán người nhận sẽ làm gì với thư mẫu A.",
  "Vòng mở: câu hỏi về thư mẫu A, đáp án ở phần Kết luận.",
  "Bản đồ bài / báo trước lộ trình: bốn phần và hai lượt viết.",
 ],
 slides=[
  ("mo", "Hộp thư chưa đọc", "Màn hình hộp thư với rất nhiều thư xếp chồng, nhìn từ sau vai một người ngồi làm việc, không có chữ đọc được."),
  ("hua", "Một thư. Một việc.", "Một phong thư đơn giản trên nền sáng, bên cạnh là một dấu tích xanh lớn, không có chữ."),
  ("thu_a", "Thư mẫu A: Hỏi chút", "Một tờ thư in đặt trên bàn, vài dòng chữ mờ không đọc được, một chiếc bút cạnh bên."),
  ("ban_do", "Bốn phần. Hai lượt viết.", "Bốn bậc thang đi lên, hai bậc cuối có hình cây bút, không có chữ."),
 ],
 blocks=[
  ("stage", "[Bước lên, chưa nói gì. {s:mo} đã bật. Dừng 3 giây.]"),
  ("say", "hoc", "Hộp thư của anh chị bây giờ có bao nhiêu thư chưa đọc?"),
  ("stage", "[hỏi: chọn một mốc, dưới mười thư, từ mười đến năm mươi thư, hay hơn năm mươi thư? Mời giơ tay từng mốc. Người dạy giơ tay trước.]"),
  ("say", "y", "Mình thấy rồi. Dù tay giơ ở mốc nào cũng không sao, vì cả phòng này đều đọc thư mỗi ngày."),
  ("say", "hoc", "Điều đáng nói không phải là số thư. Điều đáng nói là chỉ vài giây đầu để người ta quyết định mở thư nào trước."),
  ("fill", "[NGƯỜI DẠY KỂ MỘT CHUYỆN CÓ THẬT, khoảng 30 giây: một thư của chính mình từng gây hiểu lầm hoặc bị trả lời sai việc. Cần: thư nói gì, người nhận hiểu thế nào, mất thêm bao nhiêu lượt thư để sửa. Không nêu tên người.]"),
  ("say", "y", "Chuyện đó không phải vì người nhận kém. Thư của mình không nói rõ mình cần gì."),
  ("stage", "[bật {s:hua}]"),
  ("say", "hoc", "Sáu mươi phút. Ba việc. Viết chủ đề, viết dòng đầu, viết dòng cuối."),
  ("fill", "[NGƯỜI DẠY NÓI MỘT CÂU UY TÍN ĐÚNG SỰ THẬT: vì sao mình dạy được chủ đề này (ví dụ công việc mình đang làm với thư từ hằng ngày). Không nói quá, không nêu số mình chưa kiểm.]"),
  ("say", "hoc", "Cuối buổi, mỗi người ra khỏi phòng với một thư đã sửa xong và gửi được ngay."),
  ("say", "y", "Mình không hứa các bạn viết thư hay như văn. Mình hứa các bạn viết thư mà người nhận làm được ngay."),
  ("say", "y", "Ba thoả thuận nhỏ. Chưa hiểu chỗ nào thì hỏi ngay, đừng chờ hết buổi. Mọi thư mẫu của buổi đều là thư giả. Còn thư thật của anh chị, anh chị tự quyết có đưa ra cho cả phòng xem hay không."),
  ("stage", "[bật {s:thu_a}. Đổi giọng nhập vai người viết thư, nói nhỏ và ngập ngừng.]"),
  ("say", "hoc", "Chủ đề: hỏi chút."),
  ("say", "hoc", "Chào chị, hôm trước bên mình có nói về cái báo cáo. Em thấy hình như còn thiếu vài thứ nên em muốn hỏi chị xem sao, chị xem giúp em khi rảnh nhé."),
  ("stage", "[hỏi: nếu anh chị là người nhận thư này, anh chị sẽ làm gì? Mời giơ tay chọn: trả lời ngay, để đó đọc sau, hay nhắn hỏi lại. Chờ cả phòng 20 giây.]"),
  ("say", "y", "Mình chưa nói đáp án. Cuối buổi, mình sẽ quay lại hỏi chính câu này."),
  ("stage", "[bật {s:ban_do}. Giơ bốn ngón tay.]"),
  ("say", "y", "Buổi hôm nay có bốn phần: kết nối, khái niệm, thực hành, kết luận. Hai lượt viết nằm ở giữa, vì viết thư thì phải viết mới nhớ."),
  ("say", "y", "Cứ khoảng tám phút, mình sẽ mời anh chị làm một việc: giơ tay, nói với bạn bên cạnh, hoặc cầm bút. Không ai ngồi nghe suốt một tiếng."),
  ("stage", "[hỏi: ai mang theo một thư thật của mình, đã gửi hoặc chưa gửi, để dùng ở lượt viết thứ hai? Mời giơ tay. Chờ cả phòng 15 giây.]"),
 ]))

# ---------------------------------------------------------------- 2. Khái niệm 1 (8-20)
SECTIONS.append(dict(
 id="khainiem1", title="Khái niệm 1: chủ đề thư và dòng đầu", t0=8, t1=20, extra=7.2,
 extra_note="đoán, chọn chủ đề tốt nhất bằng giơ tay, nói với bạn bên cạnh",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: phần này là Khái niệm, chia hai lần (chủ đề và dòng đầu, rồi thân thư và dòng cuối).",
  "Chia ba phần, đặt tên khung: VIỆC, HẠN, NGƯỜI.",
  "Quy tắc ba: ba câu hỏi người đọc tự hỏi, việc gì, hạn nào, ai làm.",
  "Thoại trực tiếp / nhập vai: người nhận thư mẫu A tự nói trong đầu.",
  "Trước / sau: cùng một thư, chủ đề cũ và chủ đề mới.",
  "Con số cụ thể thay tính từ: “gấp” đổi thành “trước 17 giờ thứ Năm”.",
  "Cho đoán trước rồi mới nói đáp án: chọn chủ đề tốt nhất trong ba chủ đề.",
 ],
 slides=[
  ("khung", "VIỆC · HẠN · NGƯỜI", "Ba ô vuông xếp ngang, mỗi ô một biểu tượng: dấu tích, đồng hồ, hình người, không có chữ."),
  ("viec_han", "Chủ đề: VIỆC và HẠN", "Một dòng tiêu đề thư được tô sáng ở đầu một khung thư trống, không có chữ đọc được."),
  ("truoc_sau", "Chủ đề cũ. Chủ đề mới.", "Ảnh đôi: bên trái một dòng tiêu đề mờ nhạt, bên phải một dòng tiêu đề rõ nét, không có chữ đọc được."),
  ("dong_dau", "Dòng đầu: bạn cần gì?", "Hình một ngón tay chỉ vào dòng đầu tiên của một lá thư, các dòng còn lại bị làm mờ, không có chữ đọc được."),
 ],
 blocks=[
  ("stage", "[bật {s:khung}]"),
  ("say", "hoc", "Việc gì. Hạn nào. Ai làm."),
  ("say", "y", "Đó là ba câu hỏi mà người nhận thư luôn tự hỏi, dù họ không nói ra. Thư nào trả lời được cả ba thì được đọc xong và được làm xong."),
  ("stage", "[bật {s:thu_a}. Đọc lại thư mẫu A, nói chậm.]"),
  ("say", "y", "Mình nghe lại thư mẫu A, và mình đóng vai người nhận."),
  ("stage", "[Đổi giọng nhập vai người nhận, nói thầm.]"),
  ("say", "hoc", "Hỏi chút là hỏi gì? Cái báo cáo nào? Thiếu vài thứ là thiếu thứ gì? Khi rảnh là khi nào?"),
  ("say", "y", "Người nhận không làm gì được. Chị ấy chỉ còn một cách: nhắn lại để hỏi. Thế là một thư thành hai thư, rồi ba thư."),
  ("stage", "[hỏi: trong thư mẫu A, thiếu cái nào trong ba cái, việc, hạn hay người? Mời giơ tay chọn một. Chờ cả phòng 15 giây.]"),
  ("say", "y", "Đáp án: thiếu cả ba. Việc không rõ, hạn không có, và cũng không biết ai phải làm gì tiếp."),
  ("stage", "[bật {s:viec_han}]"),
  ("say", "hoc", "Chủ đề thư nói việc và hạn."),
  ("say", "y", "Có ba kiểu chủ đề làm người đọc bỏ qua. Một là quá ngắn, như “hỏi chút”. Hai là quá dài, như một đoạn kể lể. Ba là giữ nguyên chủ đề cũ dù việc đã đổi."),
  ("say", "y", "Chủ đề tốt thì đọc được trong một hơi. Chủ đề mà người nhận phải dừng lại để hiểu thì chưa đạt."),
  ("say", "y", "Chủ đề là thứ người ta thấy đầu tiên, và nhiều khi là thứ duy nhất họ thấy trước khi quyết định mở thư. Vì thế chủ đề phải gói được việc và hạn."),
  ("stage", "[bật {s:truoc_sau}]"),
  ("say", "hoc", "Chủ đề cũ: hỏi chút. Chủ đề mới: cần chị duyệt báo cáo tuần trước, trước 17 giờ thứ Năm."),
  ("say", "y", "Chữ “gấp” hay “sớm” là tính từ. Chữ “trước 17 giờ thứ Năm” là một mốc. Người đọc làm theo được mốc, không làm theo được tính từ."),
  ("stage", "[hỏi: ba chủ đề, A là báo cáo, B là nhờ duyệt báo cáo, C là nhờ duyệt báo cáo tuần trước, hạn 17 giờ thứ Năm. Chọn chủ đề tốt nhất bằng giơ tay A, rồi B, rồi C. Chờ cả phòng 20 giây.]"),
  ("say", "y", "Chọn C là hợp lý. Nhưng chủ đề C cũng chưa phải là tốt nhất nếu thư của anh chị có hai việc khác nhau. Một thư chỉ nên mang một việc."),
  ("stage", "[bật {s:dong_dau}]"),
  ("say", "hoc", "Dòng đầu nhắc lại việc cần làm, bằng một câu ngắn."),
  ("say", "y", "Dòng đầu thì không cần lời chào dài. Chào một câu, rồi vào việc ngay: “Em nhờ chị duyệt báo cáo tuần trước, trước 17 giờ thứ Năm.”"),
  ("say", "y", "Thử một phép đo: đọc dòng đầu mà không đọc thêm gì, người nhận có biết mình cần làm gì không? Nếu có, dòng đầu đạt."),
  ("say", "y", "Lời chào vẫn có chỗ của nó. Chào một câu cho lịch sự, rồi vào việc. Lịch sự không có nghĩa là vòng vo."),
  ("say", "y", "Câu nên ngắn, dưới hai mươi lăm chữ. Câu dài thì cắt đôi, câu nào cũng chỉ mang một ý."),
  ("stage", "[hỏi: quay sang bạn bên cạnh, nói lại chủ đề mới và dòng đầu của thư mẫu A bằng lời của mình. Chờ cả phòng 45 giây. Mời hai cặp nói to.]"),
  ("say", "hoc", "Chủ đề nói việc và hạn. Dòng đầu nói việc cần làm."),
 ]))

# ---------------------------------------------------------------- 3. Thực hành 1 (20-30)
SECTIONS.append(dict(
 id="thuchanh1", title="Thực hành 1: sửa chủ đề và dòng đầu", t0=20, t1=30, extra=8.3,
 extra_note="ba lượt: người dạy làm, cả phòng cùng làm, từng cặp tự làm",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: phần này là Thực hành cụ thể, lượt viết thứ nhất.",
  "Tôi làm – ta cùng làm – bạn làm: thư mẫu B người dạy làm, thư mẫu C cả phòng cùng làm, thư mẫu D từng cặp tự làm.",
  "Khen cụ thể hành vi: khen đúng người vừa đổi tính từ thành một mốc giờ.",
  "Luật 90/20/8: cả phần đổi hoạt động ba lần, người học làm hoặc nói ở mỗi lượt.",
  "Biến sự cố thành bài học: chủ đề viết chưa tốt của một cặp được cả phòng cùng sửa.",
 ],
 slides=[
  ("lam_mau", "Tôi làm. Các bạn nhìn.", "Một bàn tay đang gõ vào bàn phím, màn hình mờ phía sau, nhìn qua vai, không có chữ đọc được."),
  ("cung_lam", "Cùng làm. Đếm ngược.", "Hai bàn tay cùng đặt trên một tờ giấy, một đồng hồ cát bên cạnh, không có chữ."),
  ("tu_lam", "Bạn làm. Tôi đi quanh.", "Một dãy bàn có từng cặp người cúi xuống một tờ giấy, nhìn từ xa, không có chữ."),
 ],
 blocks=[
  ("stage", "[bật {s:lam_mau}. Chiếu thư mẫu B, do người dạy chuẩn bị: chủ đề “Lịch”, thân thư “Anh ơi cái lịch tuần sau em chưa chốt được, anh xem giúp em nhé”.]"),
  ("say", "hoc", "Lượt một: tôi làm, các bạn nhìn. Chưa ai cầm bút."),
  ("say", "y", "Thư mẫu B nói về một cái lịch. Mình tự hỏi: việc gì? Chốt lịch tuần sau. Hạn nào? Chưa có. Ai làm? Anh ấy xem, nhưng xem gì thì chưa rõ."),
  ("say", "y", "Mình viết chủ đề mới: cần anh chốt lịch tuần sau, trước 11 giờ thứ Sáu. Mình nói to cả chỗ phân vân: hạn này mình đặt, vì ngày kia cần có lịch."),
  ("say", "y", "Dòng đầu mới: em nhờ anh chốt lịch tuần sau, trước 11 giờ thứ Sáu. Mình đọc lại: chưa đọc gì khác, anh ấy đã biết mình cần gì."),
  ("stage", "[bật {s:cung_lam}. Chiếu thư mẫu C, do người dạy chuẩn bị: chủ đề “Về tài liệu”, thân thư “Chào cả nhóm, mình gửi lại tài liệu hôm trước, mọi người xem giúp, có gì thì báo mình”.]"),
  ("game", "Lượt hai: cùng sửa chủ đề và dòng đầu của thư mẫu C", [
   ("say", "hoc", "Lượt hai: ta cùng làm. Cả phòng nói, mình gõ."),
   ("stage", "[Đếm ngược cùng cả phòng: ba, hai, một, bắt đầu. Mời một người đọc to việc, một người nói hạn. Người dạy gõ lên màn hình.]"),
   ("stage", "[hỏi: việc gì? Mời giơ tay trả lời. Gọi một người.]"),
   ("say", "y", "Mình ghi lại chữ của bạn vào chủ đề. Còn thiếu hạn: ai đặt giúp mình một mốc cụ thể?"),
   ("stage", "[hỏi: hạn nào? Mời giơ tay. Gọi một người. Gõ mốc vào chủ đề.]"),
   ("say", "y", "Bây giờ cả phòng đọc to chủ đề vừa viết, một lần."),
  ]),
  ("stage", "[Khen cụ thể hành vi: khen đúng người vừa đổi tính từ thành một mốc giờ. Nói tên hành vi, không nói “giỏi quá”. Cả phòng vỗ tay.]"),
  ("say", "hoc", "Bạn vừa đổi chữ “sớm” thành một mốc giờ. Đó chính là điều mình muốn cả phòng làm."),
  ("say", "y", "Trước khi sang lượt ba, mình nhắc ba câu hỏi để các bạn tự kiểm: việc gì, hạn nào, ai làm. Chủ đề và dòng đầu phải trả lời được hai câu đầu."),
  ("stage", "[bật {s:tu_lam}. Phát hoặc chiếu thư mẫu D, do người dạy chuẩn bị: chủ đề “Thông tin”, thân thư “Em gửi anh thông tin khách hàng như anh yêu cầu, anh xem giúp em nhé”.]"),
  ("game", "Lượt ba: bạn làm, từng cặp sửa chủ đề và dòng đầu của thư mẫu D", [
   ("say", "hoc", "Lượt ba: bạn làm. Mỗi cặp sửa thư mẫu D. Bốn phút."),
   ("stage", "[bấm đồng hồ 4 phút. Đi quanh phòng, đọc qua vai các cặp. Ghi lại một chủ đề viết chưa tốt để dùng làm ví dụ.]"),
   ("stage", "[hỏi: cặp nào xong rồi? Mời giơ tay. Gọi hai cặp đọc to chủ đề và dòng đầu của mình.]"),
  ]),
  ("stage", "[Biến sự cố thành bài học: chiếu chủ đề chưa tốt đã xin phép, cả phòng cùng sửa tại chỗ.]"),
  ("say", "y", "Chủ đề này sai ở chỗ nào cũng không sao. Sửa ở đây chỉ tốn một lượt. Sửa sau khi gửi thì tốn một lượt thư."),
  ("say", "hoc", "Chủ đề nói việc và hạn. Dòng đầu nói việc cần làm."),
 ]))

# ---------------------------------------------------------------- 4. Khái niệm 2 (30-40)
SECTIONS.append(dict(
 id="khainiem2", title="Khái niệm 2: thân thư và dòng cuối", t0=30, t1=40, extra=6.4,
 extra_note="nhớ lại không nhìn slide, đoán, nói với bạn bên cạnh",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: phần này là Khái niệm, lần hai.",
  "Bắt nhớ lại: đầu phần, nhớ lại ba câu hỏi VIỆC, HẠN, NGƯỜI không nhìn slide.",
  "Quy tắc ba: thân thư ba ý, mỗi ý một dòng.",
  "Đối xứng tương phản: viết cho người đọc, đừng viết cho mình.",
  "Cho đoán trước rồi mới nói đáp án: đoán dòng cuối nào khiến người nhận biết mình phải làm gì tiếp.",
  "Mỗi slide một ý, cắt chi tiết thừa, làm nổi chỗ cần nhìn: một slide cho thân thư, một slide cho dòng cuối.",
  "Trước / sau: thư mẫu A trước và sau khi sửa trọn vẹn.",
 ],
 slides=[
  ("nho_lai", "Không nhìn slide. Ba câu hỏi?", "Một màn hình tối, trước màn hình có ba ngón tay đang giơ lên, không có chữ."),
  ("than_thu", "Thân thư: ba ý là đủ", "Ba dòng ngắn xếp dọc trong một khung thư, mỗi dòng có một chấm tròn đầu dòng, không có chữ đọc được."),
  ("dong_cuoi", "Dòng cuối: ai làm gì, khi nào", "Dòng cuối cùng của một lá thư được tô sáng, bên cạnh là hình một bàn tay đưa ra, không có chữ đọc được."),
  ("thu_a_moi", "Thư mẫu A, bản đã sửa", "Một lá thư gọn gàng ba đoạn ngắn đặt cạnh lá thư dài lộn xộn đã bị gạch bỏ, không có chữ đọc được."),
 ],
 blocks=[
  ("stage", "[bật {s:nho_lai}. Che màn hình hoặc tắt slide.]"),
  ("say", "hoc", "Không nhìn slide. Người nhận thư tự hỏi ba câu gì?"),
  ("stage", "[Bắt nhớ lại: quay sang bạn bên cạnh, nói ba câu hỏi bằng lời của mình. Chờ cả phòng 30 giây. Mời hai người nói to.]"),
  ("say", "y", "Việc gì, hạn nào, ai làm. Hai lượt viết trước mới chỉ lo hai câu đầu. Câu thứ ba nằm ở cuối thư, mình sang phần đó."),
  ("stage", "[bật {s:than_thu}]"),
  ("say", "hoc", "Thân thư chỉ cần ba ý, mỗi ý một dòng."),
  ("say", "y", "Ba ý là: vì sao việc này cần làm, người nhận cần có gì trong tay, và phần nào mình đã làm xong. Ý nào không giúp người nhận làm việc thì bỏ."),
  ("say", "y", "Có một cặp đối xứng để mình nhớ: viết cho người đọc, đừng viết cho mình. Mình viết cho mình thì kể hết chuyện. Mình viết cho người đọc thì chỉ kể điều họ cần."),
  ("say", "y", "Tệp đính kèm cũng vậy. Thân thư nói rõ tệp nào, trong tệp có gì, và người nhận cần nhìn vào đâu."),
  ("say", "y", "Nếu thư gửi cho nhiều người, hãy ghi tên người ở đầu dòng việc của họ. Việc không có tên người thì dễ không ai làm, vì ai cũng có thể nghĩ đó là việc của người khác."),
  ("stage", "[hỏi: nếu thư của anh chị đang có năm ý, anh chị bỏ ý nào trước? Mời giơ tay trả lời. Gọi hai người. Chờ cả phòng 20 giây.]"),
  ("stage", "[bật {s:dong_cuoi}]"),
  ("say", "hoc", "Dòng cuối nói ai làm gì, khi nào."),
  ("say", "y", "Một chữ “cảm ơn” ở cuối thư thì tốt, nhưng nó không thay được mốc giờ. Cảm ơn xong rồi vẫn phải nói ai làm gì, khi nào."),
  ("say", "y", "Dòng cuối trả lời câu hỏi thứ ba: ai làm. Chị làm gì, em làm gì, và mốc giờ nào."),
  ("say", "y", "Ví dụ: chị duyệt giúp em trước 17 giờ thứ Năm. Nếu chị chưa kịp, chị báo em trước 15 giờ để em sắp lại lịch."),
  ("stage", "[hỏi: dòng cuối nào trong hai dòng sau khiến người nhận biết mình phải làm gì? Một là: mong chị phản hồi sớm. Hai là: chị duyệt giúp em trước 17 giờ thứ Năm. Mời giơ tay chọn. Chờ cả phòng 15 giây.]"),
  ("say", "y", "Dòng hai. Dòng một không có mốc và không có việc. Nó chỉ là một lời mong."),
  ("stage", "[bật {s:thu_a_moi}]"),
  ("say", "hoc", "Chủ đề: cần chị duyệt báo cáo tuần trước, trước 17 giờ thứ Năm."),
  ("say", "y", "Chào chị, em nhờ chị duyệt báo cáo tuần trước, trước 17 giờ thứ Năm. Báo cáo đã có số liệu, còn thiếu phần nhận xét của chị. Em gửi kèm tệp ở dưới."),
  ("say", "y", "Chị duyệt giúp em trước 17 giờ thứ Năm. Nếu chị chưa kịp, chị báo em trước 15 giờ để em sắp lại lịch."),
  ("say", "hoc", "Việc gì, hạn nào, ai làm. Thư này trả lời đủ cả ba."),
  ("stage", "[hỏi: quay sang bạn bên cạnh, đọc to bản thư mẫu A đã sửa, người nghe giơ ba ngón tay nếu thấy đủ ba câu trả lời. Chờ cả phòng 30 giây.]"),
 ]))

# ---------------------------------------------------------------- 5. Thực hành 2 (40-52)
SECTIONS.append(dict(
 id="thuchanh2", title="Thực hành 2: viết lại cả một thư", t0=40, t1=52, extra=9.9,
 extra_note="từng cặp viết lại một thư thật, đổi thư nhận xét, ba cặp đọc to",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: phần này là Thực hành cụ thể, lượt viết thứ hai.",
  "Tôi làm – ta cùng làm – bạn làm: người dạy chiếu một thư đã viết lại, cặp đôi sửa chung, rồi từng người tự viết.",
  "Khen cụ thể hành vi: khen đúng cặp vừa bỏ một ý thừa khỏi thân thư.",
  "Biến sự cố thành bài học: nếu một thư vẫn còn hai việc, cả phòng cùng tách thành hai thư.",
  "Luật 90/20/8: lượt viết dài nhất của buổi, nhưng cứ khoảng 8 phút có một lần người học nói hoặc đổi thư.",
  "Chín sự kiện dạy học: thực hành, phản hồi và đánh giá nằm gọn trong phần này.",
 ],
 slides=[
  ("cap_doi", "Cặp đôi viết lại", "Hai chiếc ghế quay vào nhau cạnh một chiếc bàn nhỏ có hai máy tính xách tay, không có chữ."),
  ("kiem_ba", "Kiểm ba câu hỏi", "Ba ô tích hàng dọc, hai ô đã tích, một ô còn trống, không có chữ."),
  ("doc_to", "Đọc to cho cả phòng", "Một người đứng nói trước một dãy bàn có nhiều người đang nghe, nhìn từ cuối phòng, không có chữ."),
 ],
 blocks=[
  ("stage", "[bật {s:cap_doi}]"),
  ("say", "hoc", "Lượt viết thứ hai. Mỗi người một thư thật của mình, viết lại cả thư."),
  ("stage", "[hỏi: ai đã có sẵn thư để viết lại? Mời giơ tay. Ai chưa có thì nhận thư mẫu E của người dạy.]"),
  ("say", "y", "Thư nào cũng được, miễn là thư của anh chị. Xoá tên người và số liệu nhạy cảm đi, chỉ cần giữ ý."),
  ("fill", "[NGƯỜI DẠY CHUẨN BỊ MỘT THƯ MẪU E DỰ PHÒNG cho người nào không mang thư thật: một thư giả có hai việc lẫn trong nhau, không có tên người hay công ty thật.]"),
  ("say", "y", "Các bước là ba: một, viết lại chủ đề. Hai, viết lại dòng đầu. Ba, viết lại thân thư và dòng cuối. Mỗi bước kiểm bằng ba câu hỏi: việc gì, hạn nào, ai làm."),
  ("stage", "[bật {s:kiem_ba}]"),
  ("game", "Viết lại: mỗi người một thư, mười phút", [
   ("stage", "[bấm đồng hồ 10 phút. Đi quanh phòng. Ba phút đầu viết chủ đề và dòng đầu, bốn phút giữa viết thân thư, ba phút cuối viết dòng cuối.]"),
   ("say", "y", "Mình nhắc một lần khi còn ba phút: ai chưa viết dòng cuối thì viết ngay bây giờ."),
   ("stage", "[hỏi: ai đã viết xong dòng cuối? Mời giơ tay. Chờ cả phòng 10 giây.]"),
  ]),
  ("game", "Đổi thư nhận xét", [
   ("say", "hoc", "Đổi thư với bạn bên cạnh. Chỉ nhận xét bằng ba câu hỏi."),
   ("stage", "[bấm đồng hồ 3 phút. Mỗi người đọc thư của bạn, đánh dấu ba ô: việc gì, hạn nào, ai làm. Ô nào thiếu thì khoanh tròn, không sửa hộ.]"),
   ("stage", "[hỏi: ai nhận được thư mà cả ba ô đều đã đủ? Mời giơ tay. Người dạy đếm số tay.]"),
  ]),
  ("stage", "[Khen cụ thể hành vi: khen đúng cặp vừa bỏ một ý thừa khỏi thân thư. Nói tên hành vi, cả phòng vỗ tay.]"),
  ("say", "hoc", "Cặp này vừa bỏ một ý ra khỏi thân thư và thư ngắn lại mà vẫn đủ. Đó là điều mình muốn cả phòng làm."),
  ("stage", "[bật {s:doc_to}]"),
  ("say", "y", "Bây giờ ba cặp tình nguyện đọc to chủ đề, dòng đầu và dòng cuối của thư mình. Cả phòng nghe và giơ tay nếu nghe thấy đủ cả ba câu trả lời."),
  ("stage", "[hỏi: ba cặp tình nguyện đọc to. Mời giơ tay. Chọn ba cặp. Sau mỗi cặp, cả phòng giơ tay nếu đủ việc, hạn và người.]"),
  ("stage", "[Biến sự cố thành bài học: nếu có thư vẫn còn hai việc lẫn nhau, cả phòng cùng tách thành hai thư, mỗi thư một việc.]"),
  ("say", "y", "Thư nào còn hai việc thì tách ra thành hai thư. Hai thư ngắn dễ trả lời hơn một thư dài."),
  ("say", "hoc", "Một thư, một việc."),
 ]))

# ---------------------------------------------------------------- 6. Kết luận (52-60)
SECTIONS.append(dict(
 id="ketluan", title="Kết luận", t0=52, t1=60, extra=5.3,
 extra_note="nhớ lại không nhìn slide, trả lời câu hỏi mở đầu, nói điều mang về",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: phần này là Kết luận, người học tự nói điều mang về.",
  "Bắt nhớ lại: không nhìn slide, nói ba câu hỏi và ba phần của thư.",
  "Gọi lại: hộp thư chưa đọc và thư mẫu A ở phần mở đầu.",
  "Vòng mở: đóng lại câu hỏi “người nhận sẽ làm gì với thư mẫu A”.",
  "Khẩu quyết / câu chốt mang về: Việc gì, hạn nào, ai làm.",
  "Dừng có chủ đích: dừng 3 giây trước câu chốt cuối buổi.",
  "Đối xứng tương phản: thư cũ cần hai lượt thư, thư mới cần một.",
 ],
 slides=[
  ("nho_lai2", "Không nhìn slide. Bạn mang gì về?", "Một chiếc ba lô mở nắp, bên trong là một phong thư sáng màu, không có chữ."),
  ("ket", "Một thư. Một việc. Gửi đi.", "Hộp thư của slide đầu, nay chỉ còn một lá thư sáng và rõ nổi lên giữa các thư mờ, không có chữ đọc được."),
 ],
 blocks=[
  ("stage", "[bật {s:nho_lai2}. Che màn hình hoặc tắt slide.]"),
  ("say", "hoc", "Không nhìn slide. Hôm nay bạn mang về điều gì?"),
  ("stage", "[Bắt nhớ lại: quay sang bạn bên cạnh, nói một câu: hôm nay mình mang về điều gì? Chờ cả phòng 40 giây. Mời ba người nói to.]"),
  ("say", "y", "Mình nghe các bạn nói bằng lời của mình, không phải lời của slide. Đó là bước đầu của nhớ."),
  ("stage", "[bật {s:ket}]"),
  ("say", "hoc", "Mình đã hứa quay lại hỏi: người nhận sẽ làm gì với thư mẫu A?"),
  ("say", "y", "Câu trả lời thật nhất là: nhắn hỏi lại. Thư mẫu A cần ít nhất hai lượt thư để biết việc gì, hạn nào, ai làm."),
  ("say", "y", "Thư mới của chúng ta cần đúng một lượt. Người nhận mở thư, đọc dòng đầu, biết việc, và làm."),
  ("stage", "[hỏi: ai muốn nói thư của mình đã đổi thế nào so với lúc đầu buổi? Mời hai người giơ tay. Chờ cả phòng 20 giây.]"),
  ("say", "hoc", "Thư cũ cần hai lượt thư. Thư mới cần một."),
  ("say", "y", "Mình quay lại hộp thư ở slide đầu. Hộp thư vẫn đầy thư chưa đọc. Nhưng thư của anh chị sẽ là thư được mở đầu tiên, vì người nhận biết ngay họ cần làm gì."),
  ("fill", "[NGƯỜI DẠY NHẮC: tệp mẫu hoặc tờ tóm tắt VIỆC, HẠN, NGƯỜI sẽ gửi ở đâu, và cách liên hệ nếu ai muốn hỏi thêm. Chỉ ghi điều có thật.]"),
  ("say", "y", "Hôm nay mình làm hai lượt viết. Lượt một sửa chủ đề và dòng đầu. Lượt hai viết lại cả thư. Ba câu hỏi đi cùng cả hai lượt."),
  ("say", "y", "Một thói quen nhỏ để luyện trong tuần: trước khi bấm gửi, đọc dòng đầu và tự hỏi ba câu. Thư nào thiếu một câu thì sửa rồi mới gửi."),
  ("say", "hoc", "Một việc làm ngay hôm nay: mở một thư nháp chưa gửi, và sửa chủ đề của nó."),
  ("stage", "[dừng 3 giây. Nói chậm.]"),
  ("say", "hoc", "Việc gì. Hạn nào. Ai làm. Một thư, một việc. Cảm ơn anh chị."),
 ]))

SLACK = dict(title="Dư giờ", t0=60, t1=65, blocks=[("note", "Hỏi đáp, hoặc viết lại thêm một thư.")])
