# -*- coding: utf-8 -*-
# BÀI MẪU: buổi đào tạo nội bộ 30 phút (chế độ bài giảng) hướng dẫn nhân viên mới một quy trình.
# Đề tài trung tính: quy trình đề nghị thanh toán chi phí, ba bước Giữ - Điền - Nộp.
# Chạy chấm: python may/cham_bai.py <file này> --che-do bai-giang --phut 30
# Thông tin riêng của từng công ty (tên biểu mẫu, hạn nộp, người nhận, kênh nộp, số liệu về phiếu bị trả lại)
# KHÔNG được bịa: chúng nằm trong các khối fill để người hướng dẫn tự điền.
# Định dạng đầy đủ: xem đầu file may/noidung-mau.py
#
# Sợi chỉ xuyên suốt: một khoản chi chỉ xong khi có chứng từ rõ ràng đi kèm.

SECTIONS = []

SECTIONS.append(dict(
 id="ketnoi", title="Kết nối", t0=0, t1=5, extra=3.1,
 extra_note="lượt giơ tay, chuyện thật của người hướng dẫn, dừng ghi lên bảng",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: khung của cả buổi, phần này là Kết nối.",
  "Mở bài trong 30 giây đầu: câu hỏi về tờ hoá đơn trong túi áo, kèm giơ tay.",
  "Hỏi giơ tay / thăm dò khán giả: người hướng dẫn giơ tay trước.",
  "Vòng mở: câu hỏi về tờ hoá đơn mờ, đáp án ở phần Kết luận.",
  "Lời hứa có con số + một câu uy tín: ba bước, ba mươi phút; câu uy tín do người hướng dẫn điền ở khối fill.",
  "Luật 90/20/8: buổi ngắn nhưng cứ khoảng 8 phút có một việc cho người học làm.",
  "Bản đồ bài / báo trước lộ trình: bốn phần của buổi, phần dài nhất là thực hành.",
 ],
 slides=[
  ("mo", "Một tờ hoá đơn mờ", "Một tờ hoá đơn giấy bị mờ chữ, thò ra từ túi áo khoác, ánh sáng dịu, không có chữ đọc được trên giấy."),
  ("hua", "Ba bước. Ba mươi phút.", "Ba bậc thang đơn giản đi lên trên nền sáng, không có chữ."),
 ],
 blocks=[
  ("stage", "[Bước lên, chưa nói gì. {s:mo} đã bật. Dừng 3 giây.]"),
  ("say", "hoc", "Ai trong phòng từng để một tờ hoá đơn trong túi áo, rồi quên, rồi giặt cả cái áo?"),
  ("stage", "[hỏi: ai từng giặt nhầm hoá đơn? Mời giơ tay. Người hướng dẫn giơ tay trước.]"),
  ("say", "y", "Mình thấy tay giơ lên rồi. Không có gì phải ngại."),
  ("fill", "[NGƯỜI HƯỚNG DẪN KỂ MỘT CHUYỆN CÓ THẬT, khoảng 30 giây: một khoản chi bị trả lại hoặc bị chậm vì thiếu chứng từ. Cần: việc gì, hậu quả gì, ai phải làm lại. Không nêu tên người.]"),
  ("say", "hoc", "Một tờ hoá đơn mờ chữ. Cuối buổi mình sẽ hỏi lại các bạn: nếu chỉ còn tờ hoá đơn mờ này, bạn làm gì?"),
  ("stage", "[bật {s:hua}. Giơ ba ngón tay.]"),
  ("say", "hoc", "Ba bước. Ba mươi phút. Cuối buổi, mỗi bạn tự điền được một phiếu đề nghị thanh toán mẫu."),
  ("fill", "[NGƯỜI HƯỚNG DẪN NÓI MỘT CÂU UY TÍN ĐÚNG SỰ THẬT: vì sao mình nói được về quy trình này (ví dụ đã làm việc với quy trình này bao lâu, hoặc mình là người nhận hồ sơ). Không nói quá.]"),
  ("say", "y", "Lý do rất đơn giản. Khi công ty chi tiền, công ty cần chứng minh được khoản chi đó đã diễn ra, vào lúc nào và vì việc gì. Phiếu và chứng từ chính là bằng chứng ấy."),
  ("say", "hoc", "Một khoản chi chỉ xong khi có chứng từ rõ ràng đi kèm."),
  ("say", "y", "Hình dung một bạn đi công tác về, trong túi có ba tờ giấy: một tờ rõ, một tờ nhàu, một tờ mờ chữ. Hồ sơ của bạn ấy đi nhanh hay chậm là do tờ yếu nhất."),
  ("say", "y", "Mình không dạy các bạn thuộc lòng từng quy định. Mình dạy một thói quen nhỏ, để quy định nào cũng làm theo được."),
  ("say", "y", "Buổi hôm nay có bốn phần: kết nối, khái niệm, thực hành, kết luận. Phần dài nhất là thực hành, vì quy trình thì phải làm mới nhớ."),
  ("say", "y", "Quy trình ở công ty có thể khác một chút so với những gì mình nói hôm nay. Chỗ nào khác, mình sẽ ghi lên bảng để các bạn chép đúng bản của công ty."),
  ("stage", "[hỏi: ai đã từng nộp một phiếu thanh toán ở nơi làm việc trước? Mời giơ tay. Đếm số tay, ghi lên bảng.]"),
  ("say", "y", "Người đã nộp rồi thì hôm nay là ôn lại. Người chưa nộp lần nào thì hôm nay là lần đầu tiên, và thế là đủ."),
 ]))

SECTIONS.append(dict(
 id="khainiem", title="Khái niệm: ba bước", t0=5, t1=12, extra=3.6,
 extra_note="hai lượt giơ tay, một lượt đoán, một bạn đứng dậy nhắc lại",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: phần này là Khái niệm, gọn trong ba bước.",
  "Chia ba phần, đặt tên khung: GIỮ, ĐIỀN, NỘP.",
  "Quy tắc ba: ba bước, ba động từ.",
  "Cho đoán trước rồi mới nói đáp án: đoán ô nào hay bị bỏ sót, rồi người hướng dẫn nói điều thật của công ty.",
  "Mỗi slide một ý, cắt chi tiết thừa, làm nổi chỗ cần nhìn: một bước một slide.",
 ],
 slides=[
  ("ba_buoc", "GIỮ · ĐIỀN · NỘP", "Ba bậc thang đi lên, mỗi bậc một biểu tượng: tờ giấy, cây bút, phong bì. Không có chữ."),
  ("giu", "Chụp ngay trong ngày", "Bàn tay cầm điện thoại chụp một tờ hoá đơn đặt phẳng trên bàn, ánh sáng đều, không có chữ đọc được."),
  ("dien", "Điền đủ ô, đúng số", "Một mẫu biểu giấy với các ô trống rõ ràng và một cây bút đặt bên cạnh, không có chữ."),
  ("nop", "Nộp đúng hạn, đúng người", "Một phong bì đang được bỏ vào khe hộp thư trên bàn làm việc, không có chữ."),
 ],
 blocks=[
  ("stage", "[bật {s:ba_buoc}]"),
  ("say", "hoc", "Giữ. Điền. Nộp. Ba động từ. Ba bước."),
  ("say", "y", "Mình đi từng bước một, mỗi bước một slide. Xong mỗi bước, mình hỏi các bạn một câu."),
  ("stage", "[bật {s:giu}]"),
  ("say", "hoc", "Bước một: giữ. Chứng từ chỉ có giá trị khi chữ còn đọc được."),
  ("say", "y", "Hoá đơn, biên lai, vé đi lại: cái gì chứng minh khoản chi thì giữ. Chụp ngay trong ngày bằng điện thoại, vì giấy in nhiệt dễ phai chữ."),
  ("say", "y", "Vì sao phải chụp ngay? Vì trí nhớ và giấy tờ đều phai. Qua hôm sau, bạn không còn nhớ mình đã trả tiền ở đâu, và tờ giấy có thể đã nằm trong một cái túi khác."),
  ("say", "y", "Chụp phẳng, đủ sáng, thấy rõ ba thứ: ngày, nơi bán, số tiền. Ba thứ đó mà mờ thì bộ phận xử lý khó duyệt."),
  ("stage", "[hỏi: theo các bạn, trong ba thứ đó, thứ nào hay bị bỏ sót nhất? Mời giơ tay, đoán một thứ: ngày, nơi bán hay số tiền. Chờ cả phòng 15 giây.]"),
  ("fill", "[NGƯỜI HƯỚNG DẪN NÊU ĐÁP ÁN THẬT từ kinh nghiệm của công ty: hai hoặc ba lý do phiếu thường bị trả lại. Nếu chưa có số liệu thì nói rõ là chưa có, không nêu số đoán.]"),
  ("stage", "[bật {s:dien}]"),
  ("say", "hoc", "Bước hai: điền. Điền đủ ô, đúng số, rồi đọc lại một lần."),
  ("say", "y", "Phiếu đề nghị thanh toán thường hỏi: chi cho việc gì, vào ngày nào, số tiền bao nhiêu và đính kèm gì. Mẫu thật của công ty, mình sẽ phát ở phần thực hành."),
  ("say", "y", "Mục đích chi thì viết thành một câu: ai, làm gì, cho việc gì. Ví dụ giả định: tiếp khách của một dự án đang làm, hoặc mua văn phòng phẩm cho cả phòng."),
  ("say", "y", "Viết “chi phí khác” là câu trả lời mà người đọc không hiểu. Viết rõ việc thì người đọc duyệt nhanh hơn."),
  ("say", "y", "Số tiền trên phiếu phải khớp số tiền trên chứng từ, từng con số. Lệch một con số là phiếu quay về chỗ bạn."),
  ("stage", "[bật {s:nop}]"),
  ("say", "hoc", "Bước ba: nộp. Nộp đúng hạn, đúng người."),
  ("fill", "[NGƯỜI HƯỚNG DẪN NÓI RÕ: hạn nộp của công ty, người nhận hồ sơ, kênh nộp (giấy hay hệ thống). Viết cả ba lên bảng để người học chép.]"),
  ("say", "hoc", "Phiếu đúng mà nộp muộn vẫn là phiếu chưa xong."),
  ("say", "y", "Nộp muộn thì khoản chi có thể phải chờ kỳ sau. Nộp nhầm người thì hồ sơ nằm yên ở chỗ không ai mở."),
  ("say", "y", "Nếu chưa chắc, hãy hỏi trước khi nộp, đừng nộp rồi mới hỏi. Nộp xong thì ghi lại ngày nộp vào sổ của mình."),
  ("fill", "[NGƯỜI HƯỚNG DẪN NÓI: công ty thường xử lý phiếu trong bao lâu, và quá hạn đó thì hỏi ai. Viết lên bảng.]"),
  ("stage", "[hỏi: ai nhắc lại giúp mình ba bước, không nhìn slide? Mời một bạn đứng dậy nói. Cả phòng vỗ tay.]"),
  ("say", "hoc", "Giữ. Điền. Nộp."),
 ]))

SECTIONS.append(dict(
 id="thuchanh", title="Thực hành cụ thể: ba lượt làm", t0=12, t1=25, extra=9.9,
 extra_note="ba lượt làm trên phiếu mẫu: xem, cùng làm, tự làm theo cặp",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: phần này là Thực hành cụ thể.",
  "Tôi làm – ta cùng làm – bạn làm: ba lượt, mỗi lượt một phiếu mẫu.",
  "Cho đoán trước rồi mới nói đáp án: đoán chỗ sai trên phiếu số 3 trước khi sửa.",
  "Khen cụ thể hành vi: khen đúng người vừa đọc lại số tiền.",
  "Biến sự cố thành bài học: phiếu điền sai của một cặp được cả phòng cùng sửa.",
  "Luật 90/20/8: trong 13 phút, người học làm, nói hoặc chọn nhiều hơn một lần mỗi 8 phút.",
 ],
 slides=[
  ("lam_mau", "Tôi làm. Các bạn nhìn.", "Một bàn tay đặt chứng từ cạnh một phiếu giấy, nhìn từ trên xuống, ánh sáng đều, không có chữ."),
  ("cung_lam", "Cùng làm. Đếm ngược.", "Hai bàn tay cùng cầm bút trên một phiếu giấy, bên cạnh là đồng hồ cát, không có chữ."),
  ("tu_lam", "Bạn làm. Tôi đi quanh.", "Một dãy bàn có từng cặp người cúi xuống một tờ giấy, nhìn từ xa, không có chữ."),
  ("loi", "Tìm đúng một chỗ sai", "Một kính lúp phóng to một ô trên phiếu giấy, ô đó được khoanh nhẹ, không có chữ."),
 ],
 blocks=[
  ("stage", "[bật {s:lam_mau}. Chiếu phiếu mẫu số 1 và chứng từ mẫu số 1 (người hướng dẫn tự chuẩn bị, dữ liệu giả).]"),
  ("say", "y", "Luật chơi: lượt một mình làm, lượt hai cả phòng cùng làm, lượt ba các bạn tự làm theo cặp. Cứ đúng thứ tự đó."),
  ("say", "hoc", "Lượt một: tôi làm, các bạn nhìn. Chưa ai cầm bút."),
  ("say", "y", "Mình có một chứng từ mẫu. Bước giữ: mình kiểm tra ngày, nơi bán, số tiền. Đủ cả ba, chữ rõ."),
  ("say", "y", "Bước điền: mình chép ba thứ ấy sang phiếu, rồi viết mục đích chi bằng một câu ngắn, đủ để người đọc hiểu mà không phải hỏi lại."),
  ("say", "y", "Mình nói to cả chỗ mình phân vân. Ví dụ ngày trên hoá đơn khác ngày chi, mình sẽ ghi chú ngắn vào phiếu để người đọc khỏi phải đoán."),
  ("say", "y", "Bước nộp: mình kiểm tra hạn, rồi gửi đúng người. Mình đọc to từng bước khi làm, để các bạn nghe được lý do."),
  ("stage", "[bật {s:cung_lam}. Phát phiếu mẫu số 2 và chứng từ mẫu số 2.]"),
  ("game", "Lượt hai: cùng làm phiếu mẫu số 2", [
   ("stage", "[Đếm ngược cùng cả phòng: ba, hai, một, bắt đầu. Cả phòng điền cùng lúc, người hướng dẫn đọc từng bước và dừng chờ.]"),
   ("say", "hoc", "Lượt hai: ta cùng làm. Cầm chứng từ lên. Ngày nào? Nơi bán? Số tiền?"),
   ("stage", "[bấm đồng hồ 30 giây cho ô ngày và ô nơi bán. Đi quanh phòng.]"),
   ("say", "y", "Tiếp theo là ô số tiền. Số tiền trên phiếu phải khớp số tiền trên chứng từ."),
   ("stage", "[hỏi: ai đã điền xong số tiền? Mời giơ tay. Gọi một người đọc to số mình điền.]"),
  ]),
  ("stage", "[Khen cụ thể hành vi: khen đúng người vừa đọc lại số tiền hai lần. Nói tên hành vi, không nói 'giỏi quá'. Cả phòng vỗ tay.]"),
  ("say", "hoc", "Bạn vừa đọc lại số tiền trước khi sang bước tiếp. Đó chính là điều mình muốn cả phòng làm."),
  ("stage", "[bật {s:loi}. Phát phiếu mẫu số 3, người hướng dẫn đã cố ý cài MỘT chỗ sai.]"),
  ("say", "hoc", "Lượt ba: bạn làm. Phiếu này có đúng một chỗ sai. Tìm ra rồi thì giơ tay."),
  ("stage", "[hỏi: đoán trước, chỗ sai nằm ở ô nào? Mời giơ tay chọn một: ngày, số tiền hay mục đích. Chờ cả phòng 20 giây.]"),
  ("stage", "[bật {s:tu_lam}. Chia cặp, mỗi cặp tự sửa phiếu số 3. Đi quanh phòng, bấm đồng hồ 4 phút.]"),
  ("fill", "[NGƯỜI HƯỚNG DẪN NÓI ĐÁP ÁN: chỗ sai đã cài trong phiếu số 3 nằm ở đâu, và vì sao bộ phận xử lý sẽ trả phiếu lại.]"),
  ("say", "y", "Có những lỗi không do thiếu hiểu biết mà do vội. Chỗ nào ta vội, chỗ đó cần đọc lại."),
  ("say", "y", "Ai tìm thấy rồi, ai chưa tìm thấy, đều không sao. Phiếu sai ở đây chỉ tốn một lần sửa. Phiếu sai khi đã nộp thì phải quay lại từ đầu."),
  ("stage", "[Biến sự cố thành bài học: nếu có cặp điền sai ở chỗ khác, chiếu phiếu đó (đã xin phép), cả phòng cùng sửa.]"),
  ("say", "hoc", "Giữ. Điền. Nộp. Làm đủ ba bước, phiếu đi một lần là xong."),
 ]))

SECTIONS.append(dict(
 id="ketluan", title="Kết luận", t0=25, t1=30, extra=3.6,
 extra_note="nhớ lại không nhìn slide, trả lời câu hỏi mở đầu",
 techs=[
  "4C: Kết nối – Khái niệm – Thực hành cụ thể – Kết luận: phần này là Kết luận, người học tự nói điều mang về.",
  "Bắt nhớ lại: không nhìn slide, nói ba bước bằng lời của mình.",
  "Gọi lại: tờ hoá đơn mờ ở phần mở đầu.",
  "Vòng mở: đóng lại câu hỏi ở phần mở đầu.",
  "Khẩu quyết / câu chốt mang về: Giữ. Điền. Nộp.",
  "Đối xứng tương phản: hoá đơn mờ vì chụp muộn, hoá đơn rõ vì chụp ngay.",
 ],
 slides=[
  ("nho_lai", "Không nhìn slide. Ba bước?", "Một màn hình tối, trước màn hình có ba ngón tay đang giơ lên, không có chữ."),
  ("ket", "Giữ. Điền. Nộp.", "Tờ hoá đơn của slide đầu, nay được chụp rõ nét và nằm trong một thư mục gọn gàng, không có chữ đọc được."),
 ],
 blocks=[
  ("stage", "[bật {s:nho_lai}. Che màn hình hoặc tắt slide.]"),
  ("say", "hoc", "Không nhìn màn hình. Ba bước là gì?"),
  ("stage", "[Bắt nhớ lại: quay sang bạn bên cạnh, nói ba bước bằng lời của mình. Chờ cả phòng 40 giây. Mời hai người nói to.]"),
  ("say", "y", "Hôm nay các bạn đã nhìn mình làm một phiếu, cùng làm một phiếu, và tự sửa một phiếu. Ba lượt, ba cách học."),
  ("say", "y", "Mình nghe các bạn nói bằng lời của mình, không phải lời của slide. Đó là bước đầu của nhớ."),
  ("stage", "[bật {s:ket}]"),
  ("say", "hoc", "Mình đã hứa hỏi lại: nếu chỉ còn tờ hoá đơn mờ này, bạn làm gì?"),
  ("stage", "[hỏi: ai trả lời giúp mình? Mời hai bạn giơ tay. Chờ cả phòng 20 giây.]"),
  ("say", "y", "Câu trả lời nằm ở bước một: giữ. Tờ hoá đơn mờ vì ta chụp muộn. Chụp ngay trong ngày thì hoá đơn còn rõ, phiếu còn đủ."),
  ("say", "hoc", "Làm đúng chưa đủ, phải chứng minh được."),
  ("say", "hoc", "Một việc làm ngay hôm nay: tìm một chứng từ đang nằm trong ví hoặc túi áo, và chụp nó."),
  ("fill", "[NGƯỜI HƯỚNG DẪN NHẮC: ai hỏi thêm thì hỏi ai, qua kênh nào; tên và cách liên hệ người nhận hồ sơ.]"),
  ("stage", "[hỏi: còn câu hỏi nào không? Mời hai bạn giơ tay. Chờ cả phòng 15 giây.]"),
  ("stage", "[dừng 3 giây. Nói chậm.]"),
  ("say", "hoc", "Giữ. Điền. Nộp. Cảm ơn các bạn."),
 ]))

SLACK = dict(title="Dư giờ", t0=30, t1=33, blocks=[("note", "Hỏi đáp riêng, hoặc làm thêm một phiếu mẫu.")])
