# 7 câu lệnh (dán trong Antigravity ngày 08/12/2026)
Buổi quay dán bản tiếng Anh (thư mục blender-noahs-ark-en). Bản tiếng Việt dưới đây dán cũng được. Dán theo đúng thứ tự, trong cùng một cuộc trò chuyện. Đổi đường dẫn Blender nếu máy bạn khác (Windows: thư mục có blender.exe).

## Câu lệnh 1: Kiểm Blender, dựng thử một ảnh (Bước 3)

```text
Mình mới dùng Blender lần đầu. Blender đã cài ở /Applications/Blender.app. Hãy chạy nó ở chế độ nền (không mở cửa sổ) và cho mình biết phiên bản. Sau đó dựng thử một ảnh nhỏ của cảnh mặc định bằng engine EEVEE, khổ 640x360, lưu vào thư mục test trong dự án này, và cho mình biết lần dựng mất bao nhiêu giây. Chỉ làm việc trong thư mục dự án này.
```

## Câu lệnh 2: Câu lệnh chính: noah.py dựng cả 6 cảnh (Bước 4)

```text
Làm một phim ngắn 3D đẹp, chất điện ảnh trong Blender về Nôê và con tàu (Sáng Thế Ký đoạn 6 đến 9). Viết MỘT tệp Python độc lập, noah.py, dựng mọi thứ từ một cảnh Blender trống chỉ bằng code (không tải mô hình, ảnh vân, HDRI hay add-on nào), và dựng hình bằng lệnh:
/Applications/Blender.app/Contents/MacOS/Blender -b -P noah.py

Phong cách: phim minh hoạ truyện Kinh Thánh hoành tráng nhưng êm, ánh sáng mềm có khối, sương mờ không khí, chất liệu phong phú, máy quay di chuyển chậm và mượt. Không có chữ trong cảnh 3D. Không thể hiện Đức Chúa Trời dưới bất kỳ hình dạng nào. Không có người, hoặc chỉ là bóng người rất nhỏ ở xa, không thấy mặt.

Sáu cảnh, 24 khung mỗi giây:
1. (12 giây) Con tàu gỗ đã đóng xong trên một ngọn đồi cỏ lúc chạng vạng. Mây giông tối kéo tới, nắng cuối ngày ấm chiếu lên thân tàu. Máy quay tiến chậm vào.
2. (12 giây) Giông bắt đầu: mưa to, chớp loé trong mây, nước dâng lên phủ đất quanh con tàu.
3. (13 giây) Con tàu một mình giữa biển giông mênh mông: sóng lớn cuộn, mưa, máy quay thấp sát mặt nước, chạy chậm song song với tàu.
4. (11 giây) Yên lặng sau cơn lũ: sương trên mặt nước phẳng, các đỉnh núi nhô lên khỏi nước, con tàu tấp trên sườn núi (Ararát).
5. (12 giây) Một con bồ câu trắng bay ra từ cửa sổ con tàu, bay xa trên mặt nước; rồi, ở cảnh gần hơn, bồ câu bay về, mỏ ngậm một lá ôlive xanh tươi.
6. (15 giây) Cầu vồng trên mây phía trên con tàu trên núi, nắng vàng xuyên qua mây, máy quay nâng lên chậm.

Con tàu: thân gỗ dài, gần như hình hộp nhưng mũi và đuôi cong nhẹ, thấy rõ các tấm ván nằm ngang, phần thân dưới trét chai màu tối, trên boong có một gian dài có mái, một hàng cửa sổ nhỏ và một cửa lớn bên hông. Tỉ lệ dài : rộng : cao khoảng 300 : 50 : 30.

Kỹ thuật: EEVEE, chuyển màu AgX, Ocean modifier cho biển, chất liệu thủ tục (noise và wave texture) cho ván gỗ, đá, cỏ và mây, world volume hoặc khối volume cho sương và tia nắng, mưa là các vệt mảnh chuyển động gần máy quay, chớp là những lần loé ngắn. Mọi chuyển động máy quay đều vào chậm, ra chậm, không giật.

Tệp phải đọc các biến môi trường: SHOT (1 đến 6), FRAMES (ví dụ "1,144,288", hoặc "all"), RES_PCT (mặc định 100), ASPECT ("16:9" = 1920x1080, mặc định, hoặc "9:16" = 1080x1920; ở 9:16 đặt lại máy quay để chủ thể chính vẫn nằm trong khung), OUT (thư mục ghi ảnh PNG). In ra mỗi khung mất bao nhiêu giây.

Rồi chạy thử: mỗi cảnh dựng 3 khung (đầu, giữa, cuối) ở RES_PCT=50 và ghép thành một ảnh lưới có ghi nhãn (cảnh và khung). ffmpeg ở /opt/homebrew/bin/ffmpeg. Tự xem kỹ ảnh lưới và sửa mọi chỗ sai hay xấu (khung đen, vật lơ lửng, con tàu quá nhỏ hoặc bị cắt, ánh sáng xám phẳng, vùng trắng cháy, hình vỡ) trước khi đưa mình xem. Cho mình biết số giây mỗi khung. Chỉ làm việc trong thư mục dự án này.
```

## Câu lệnh 3: Sửa vòng 1 (sau khi đổi model) (Bước 5)

```text
Model trước hết hạn mức trước khi kịp soát lại, nên mình đã đổi model. Lần dựng thử đã xong: 18 khung nằm trong test/frames, log nằm trong test/logs. Giữ noah.py và sửa nó. Trước hết làm ảnh lưới (tools/contact_sheet.py) và xem.

Đây là những gì mình thấy, hãy sửa hết:
1. Mọi thứ quá mờ sương và thiếu tương phản. Cảnh 1, 4 và 6 bị bạc màu (sương nâu hoặc be phủ cả hình). Dùng ít sương hơn nhiều, chỉ để ở xa, và cho mỗi cảnh một hướng sáng rõ, có bóng đổ thật.
2. Cảnh 1: trời phải là mây giông tối, có nắng vàng ấm thấp xuyên ra ở một bên và chiếu lên con tàu. Con tàu quá nhỏ trong khung; cuối cú tiến vào nó phải chiếm khoảng nửa bề ngang.
3. Cảnh 2 và 3: ánh chớp làm cả khung giữa trắng đục. Giữ chớp ngắn và chỉ ở trong mây, không bao giờ làm cháy trắng hình. Vệt mưa quá dày và quá sáng; làm mảnh hơn và trong hơn.
4. Cuối cảnh 3: con tàu trông như một tấm phẳng đang chìm. Cho nó cưỡi trên sóng, thân tàu nổi rõ trên mặt nước, máy quay cao hơn một chút.
5. Cảnh 4 và 6: ngọn núi có những sọc ngang lạ như ruộng bậc thang. Làm cho giống đá thật, có tuyết trên đỉnh. Con tàu quá nhỏ; đưa máy quay lại gần để con tàu rõ là chủ thể.
6. Cảnh 5: ở khung giữa không thấy bồ câu đâu. Giữ bồ câu đủ lớn để thấy ở mọi khung. Ở cảnh gần, bồ câu trông như đồ chơi tròn; cho nó hình bồ câu thật: đầu nhỏ hơn, có mỏ, thân dài, có đuôi và cánh có lông.
7. Cảnh 6: ánh sáng ấm và vàng (nắng chiều muộn), có trời xanh giữa các đám mây, và giữ cầu vồng.

Sửa xong, dựng lại đúng 18 khung thử ở RES_PCT=50, làm ảnh lưới mới, xem, và sửa tiếp chỗ nào còn sai trước khi đưa mình. Cho mình biết số giây mỗi khung.
```

## Câu lệnh 4: Sửa vòng 2 (Bước 6)

```text
Tốt hơn nhiều, núi và ánh sáng đã ổn. Vòng hai, chỉ sửa những chỗ này, giữ nguyên mọi thứ khác:
1. Cảnh 5 cận: con chim trông như ngỗng hay diệc (cổ dài, mỏ dài mảnh). Bồ câu có cổ ngắn, đầu nhỏ tròn, mỏ ngắn, ngực tròn đầy và đuôi vừa. Cánh vẫn trông như cái lược có gai: làm lông mềm, tròn, xếp chồng lên nhau, khép sát thân khi đậu.
2. Cảnh 3: bọt trắng trên biển trông như đá cẩm thạch hay tuyết nằm trên mặt nước. Chỉ giữ bọt là những vệt trắng mảnh trên đỉnh sóng và ở vệt nước sau đuôi tàu, và làm sóng lớn hơn, cuộn hơn, cho ra cảm giác biển đang giông.
3. Cảnh 5 khung giữa: ngọn núi đơn là một hình nón hoàn hảo. Cho nó hình đá lởm chởm không đều như ngọn núi ở cảnh 4.
4. Cảnh 6: mặt đất gần con tàu trông như cát sa mạc có sỏi. Làm thành đá ướt màu tối có những mảng cỏ xanh tươi, như nước vừa rút.

Dựng lại 18 khung thử ở RES_PCT=50, làm ảnh lưới, xem và cho mình biết số giây mỗi khung.
```

## Câu lệnh 5: Bản dọc 9:16 (Bước 7)

```text
Giờ làm bản dọc cho Shorts và TikTok. Dựng lại 3 khung thử của mỗi cảnh với ASPECT=9:16 ở RES_PCT=50 và làm một ảnh lưới. Kiểm chủ thể chính của mỗi cảnh (con tàu, bồ câu, cầu vồng) nằm trong khung và không lọt vào 20% dưới cùng của hình, vì phụ đề sẽ nằm ở đó. Sửa máy quay 9:16 nếu cần, không đổi bản 16:9. Cho mình biết số giây mỗi khung.
```

## Câu lệnh 6: Ghép phim bằng Video Sequence Editor của Blender (Bước 10)

```text
Giờ ghép phim. Bản dựng đủ nằm ở renders/16x9/shot1.mp4 tới shot6.mp4 (24 khung/giây). Lời kể nằm ở voice/vi/01.wav tới 07.wav, mỗi câu một tệp, chữ phụ đề ở voice/vi/lines.txt (dòng N đi với tệp N). Nhạc là music/peaceful-desolation.mp3, "Peaceful Desolation" của Kevin MacLeod (incompetech.com), giấy phép CC BY 4.0. Phông chữ nằm trong thư mục fonts.

Viết assemble.py dùng Video Sequence Editor của Blender (chạy bằng Blender -b -P assemble.py) để làm film-vi.mp4, 1920x1080, 24 khung/giây:
- Tựa 4 giây trên đầu cảnh 1: "Nôê và con tàu", dòng nhỏ "Sáng Thế Ký 6–9" bên dưới, hiện dần và tắt dần.
- Sáu cảnh nối nhau, chuyển mờ 1 giây.
- Câu kể N bắt đầu 1 giây sau khi cảnh N mở ra (câu 1 tới 6). Nếu câu trước vẫn đang đọc thì bắt đầu 0,8 giây sau khi câu đó dứt. Không bao giờ cắt ngang giọng.
- Phụ đề in cứng ở dưới cho từng câu, tối đa 2 dòng, chữ trắng trên ô nền tối mờ.
- Nhạc chạy suốt, nhỏ hơn giọng khoảng 18 dB, hiện dần 2 giây, tắt dần 3 giây ở cuối.
- Thẻ cuối 6 giây nền đen với câu kể thứ 7: "Sáng Thế Ký 6–9", "Nhạc: Peaceful Desolation, Kevin MacLeod (incompetech.com), CC BY 4.0", "Làm bằng Blender + AI".
- Sau đó chỉ dùng ffmpeg (/opt/homebrew/bin/ffmpeg) để chỉnh âm lượng về -14 LUFS, đỉnh thật không quá -1,5 dBTP (loudnorm hai lượt), chép nguyên luồng hình.

Làm tương tự bằng tiếng Anh: voice/en/ và voice/en/lines.txt, tựa "Noah's Ark" với "Genesis 6–9", thẻ cuối "Genesis 6–9", "Music: Peaceful Desolation, Kevin MacLeod (incompetech.com), CC BY 4.0", "Made with Blender + AI", ra film-en.mp4.

Tự kiểm cả hai tệp: độ dài, ảnh lưới 12 khung mỗi tệp, và âm lượng, đỉnh thật đo được.
```

## Câu lệnh 7: Ghép bản dọc (Bước 10)

```text
Giờ làm bản dọc. Bản dựng dọc đủ khung nằm ở renders/9x16/shot1.mp4 tới shot6.mp4 (1080x1920). Dùng assemble.py theo cùng cách để làm film-vi-vertical.mp4 và film-en-vertical.mp4 khổ 1080x1920, cùng giọng, nhạc, tựa và thẻ cuối, giữ phụ đề và tựa ở trên 20% dưới cùng của hình. Kiểm cả hai tệp: độ dài, ảnh lưới 12 khung, âm lượng và đỉnh thật.
```

Buổi quay có thêm một câu ngắn sau câu lệnh 3, vì máy quay huỷ nhầm lần gửi đầu:

```text
Tin nhắn trước của mình bị dừng nhầm. Hãy làm lại toàn bộ yêu cầu trong đó, từ đầu.
```
