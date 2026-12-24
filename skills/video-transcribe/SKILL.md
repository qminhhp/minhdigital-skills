---
name: video-transcribe
description: "Bóc lời nói thành chữ có mốc giây cho clip trong thư mục (xuất .srt, .txt, .json), tự bỏ clip câm, tự bắt câu máy nghe bịa trên nền nhạc. Có hàng chờ nhiều clip chạy tiếp được khi bị đứt (tắt máy, ngắt giữa chừng) và một clip lỗi không làm dừng cả hàng; soát lại bằng model nhận giọng lớn hơn rồi chỉ ra từng chỗ hai bản khác nhau (từ nghe sai, số liệu khác, clip nghi chỉ có nhạc); xuất lời theo mẫu (văn bản liền mạch, biên bản họp, bảng Excel, phụ đề gọn, kịch bản có mốc giây, hoặc mẫu của chính bạn). Dùng khi người dùng nói: bóc lời video, chuyển giọng nói thành chữ, lấy transcript, bóc lời cả thư mục clip, chạy tiếp phần chưa xong, soát lại lời bằng model lớn, kiểm tra lời có nghe sai không, làm biên bản từ ghi âm, xuất lời ra Excel, làm kịch bản từ lời nói."
---

# Bóc lời video thành chữ

`SKILL_DIR` là thư mục chứa file này. Python: Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`). Mac mà `python3` không cài được thư viện và người dùng đã tạo `~/skill-venv` thì mọi lệnh gõ `~/skill-venv/bin/python` thay cho `python3`. Kết quả ghi vào thư mục làm việc của người dùng (mặc định `boc-loi-ket-qua/`), không ghi vào thư mục skill. Mọi tính năng chạy trên máy người dùng, không gọi API trả phí, không gửi âm thanh đi đâu.

## Luật bắt buộc
1. Làm hết phần đã chắc, rồi mới hỏi phần thiếu. Có clip, có thư mục thì chạy luôn; chỉ hỏi những thứ máy không tự đoán được (ngôn ngữ nếu không phải tiếng Việt, tên riêng cần gợi ý, clip nào quan trọng để soát lại).
2. Mỗi lúc chỉ MỘT tiến trình nhận giọng trên máy. Không chạy hai lệnh bóc lời song song.
3. Lệnh bóc lời chạy lâu (nhiều clip, model lớn, máy chỉ có CPU). Khi chạy bằng công cụ chạy lệnh của trợ lý: đặt hạn giờ lớn nhất công cụ cho phép; không kết thúc lượt trả lời khi lệnh còn chạy nền; nếu lệnh bị cắt giữa chừng thì chạy lại ĐÚNG lệnh cũ, hàng chờ tự làm tiếp từ chỗ dở (phần đã xong không làm lại).
4. Mọi con số báo cho người dùng (bao nhiêu clip có lời, bao nhiêu lỗi, bao nhiêu chỗ khác) chép từ khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG` do máy in. Không tự đếm, không viết lại bằng lời khác.
5. Lời do máy bóc. Luôn đọc lại file `.txt`: tên riêng, số liệu, mã sản phẩm hay bị nghe sai. Đưa danh sách chỗ nghi ngờ cho người dùng sửa. Bộ lọc của lệnh bóc lời cơ bản xoá câu giống câu bịa quen thuộc ("cảm ơn các bạn đã xem", "hẹn gặp lại"...), kể cả khi người nói THẬT SỰ nói câu đó. Vì vậy khối tóm tắt có dòng `Clip xếp không lời nhưng có câu bị bộ lọc loại: N`: phải báo cho người dùng TỪNG clip đó kèm nguyên văn câu bị loại, rồi chạy soát lại (P2). TUYỆT ĐỐI không tóm là "clip này không có lời" khi clip có câu bị loại.
6. Chỉ bóc video của người dùng hoặc video họ được phép dùng.
7. Không nhắc đến tính năng skill này không có. Chỗ nào chưa thử thì nói "chưa thử", không đoán.

## Cài đặt (một lần)

### Cài vào dự án hay cài chung
Đây là hai cách khác nhau, làm một trong hai:

| | Cài vào dự án | Cài chung bằng `cai-dat.sh` / `cai-dat.ps1` |
|---|---|---|
| Làm gì | Chép thư mục `skills/video-transcribe` (trong zip) thành `<dự án>/.agents/skills/video-transcribe` (Claude Code: `<dự án>/.claude/skills/video-transcribe`) | Script chép skill vào thư mục chung trong thư mục người dùng (`~/.gemini`, `~/.claude`, `~/.codex`, cái nào đang có) |
| Dùng được ở đâu | Chỉ trong dự án đó | Mọi dự án trên máy |
| Đụng gì ngoài dự án | Không chép skill ra ngoài | Có: ghi vào các thư mục chung kể trên |

`cai-dat.sh` và `cai-dat.ps1` KHÔNG cài vào dự án. Muốn cài vào dự án thì đừng chạy chúng; nhờ AI: "Chép skills/video-transcribe vào .agents/skills của chính dự án này, không cài vào thư mục dùng chung." Khi cài vào dự án, thay `$HOME/.claude/skills/video-transcribe` trong các lệnh mẫu bằng đường dẫn đầy đủ của thư mục skill trong dự án.

### Những thứ cần có

| Thứ | Mac | Windows |
|---|---|---|
| ffmpeg (có kèm ffprobe) | `brew install ffmpeg` | `winget install Gyan.FFmpeg` rồi mở lại cửa sổ lệnh |
| Python 3.10+ | `brew install python` | python.org (tick "Add Python to PATH") |
| Bộ nhận giọng, chọn một | Mac chip Apple: `pip3 install mlx-whisper`. Mac Intel: `pip3 install faster-whisper` | `pip install faster-whisper` |

Cài bộ nhận giọng vào `.venv` của dự án cũng được (`python3 -m venv .venv` rồi `.venv/bin/pip install mlx-whisper`; Windows: `py -3 -m venv .venv` rồi `.venv\Scripts\pip install faster-whisper`). Skill tìm theo thứ tự: python đang chạy lệnh, `.venv`/`venv` của dự án (đi ngược từ thư mục đang đứng và từ chỗ đặt skill, không tính thư mục nhà), rồi PATH; không cần kích hoạt `.venv`.

Tên model (`--mo-hinh`, `--mo-hinh-lon`): gõ đúng tên của bộ nhận giọng đang dùng. Skill nhận cả tên ngắn trên Mac chip Apple, đổi sang tên đầy đủ và in ra tên đã đổi; tên lạ thì máy dừng (mã 2) và in danh sách tên hợp lệ.

| Cỡ | mlx-whisper (Mac chip Apple), tên đầy đủ | Tên ngắn chấp nhận trên mlx | faster-whisper (Windows, Mac Intel) |
|---|---|---|---|
| nhỏ nhất | `mlx-community/whisper-tiny` | `tiny` | `tiny` |
| nhỏ | `mlx-community/whisper-base-mlx` | `base` | `base` |
| vừa | `mlx-community/whisper-small-mlx` | `small` | `small` |
| lớn vừa | `mlx-community/whisper-medium-mlx` | `medium` | `medium` |
| lớn | `mlx-community/whisper-large-v3-mlx` | `large`, `large-v3` | `large-v3` |
| lớn, nhanh hơn | `mlx-community/whisper-large-v3-turbo` | `large-v3-turbo`, `turbo` | (chưa thử) |

Model nhận giọng tự tải ở lần chạy đầu (từ vài chục MB đến vài GB, cần mạng); sau đó chạy offline. Nếu `faster-whisper` báo lỗi `open() got an unexpected keyword argument 'metadata_errors'`: chạy `pip install "av<17"`. Máy chỉ có CPU (không có card NVIDIA dùng được): model lớn chạy rất chậm; dùng clip ngắn trước, đặt `--han-clip` lớn.

## Cơ bản: bóc lời một thư mục hoặc một clip
`python3 SKILL_DIR/scripts/boc_loi.py thu-muc-clip --ra boc-loi-ket-qua --ngon-ngu vi` (thêm `--de-quy` để đi cả thư mục con, `--goi-y "tên riêng, từ khó"` để model nghe đúng, `--mo-hinh` và `--may` để chọn model và bộ nhận giọng, `--cau-ao-giac file.txt` để thêm câu muốn chặn, `--url` cho link YouTube của bạn). Mỗi clip ra `.srt`, `.txt` (có mốc `[mm:ss]`), `.json`, cộng `tong-hop.json` và `tong-hop.txt`. Cách bắt ảo giác của lệnh này: clip năng lượng quá thấp coi như câm; câu rơi hơn 70% vào đoạn im lặng thì bỏ; câu bịa quen thuộc ("hãy đăng ký kênh"), câu chép lại phần gợi ý, lặp ba lần thì bỏ; model bị lặp vòng thì chạy lại một lần. Lệnh cơ bản chỉ xử lý một lần từ đầu: bị ngắt thì phải chạy lại cả thư mục, một clip lỗi nặng làm dừng cả lệnh. Từ 2 clip trở lên hoặc khi sợ bị ngắt, dùng P1 bên dưới thay cho lệnh cơ bản.

## P1. Hàng chờ nhiều clip, chạy tiếp khi đứt
Khi nào dùng: người dùng đưa thư mục nhiều clip, hoặc clip dài, hoặc muốn để máy chạy qua đêm.

1. Lập hàng và chạy (một lệnh):
   `python3 SKILL_DIR/scripts/hang_cho.py chay thu-muc-clip --ra boc-loi-ket-qua --ngon-ngu vi`
   Có thể đưa nhiều thư mục hoặc nhiều clip một lúc. Thêm `--goi-y "..."`, `--mo-hinh TEN`, `--may mlx` hoặc `--may faster`, `--de-quy`, `--cau-ao-giac file.txt` như lệnh cơ bản. Hai tuỳ chọn riêng: `--han-clip 900` (giây tối đa cho một clip, mặc định 900; clip quá hạn bị dừng sạch và ghi lỗi tạm, hàng đi tiếp), `--dung-sau N` (chỉ chạy N clip rồi dừng, để chạy từng đợt; lúc đó mã thoát là 4).
2. Máy ghi trạng thái từng clip vào `boc-loi-ket-qua/hang-cho.json` SAU MỖI CLIP. Bị ngắt (tắt máy, đóng cửa sổ, lệnh bị cắt) thì chạy tiếp bằng lệnh ngắn: `python3 SKILL_DIR/scripts/hang_cho.py chay --ra boc-loi-ket-qua`. Máy nhớ thư mục nguồn và tuỳ chọn; clip đã xong không làm lại; clip đang dở làm lại; clip mới thả thêm vào thư mục nguồn được nhặt thêm; clip có tệp đã đổi (cỡ hoặc giờ sửa) tự đưa về chờ.
3. Trạng thái: `cho`, `dang-chay` (bị ngắt giữa chừng), `xong` (có lời), `khong-loi` (câm, nhạc hoặc tiếng ồn: đây là kết quả đúng, không phải lỗi), `nghi-loai-nham` (xếp không lời, nhưng bộ lọc đã xoá ít nhất một câu giống câu bịa quen thuộc; có thể là lời thật, xem mục "Clip nghi loại nhầm" dưới đây), `loi-tam` (quá hạn hoặc lệnh bóc lời cơ bản lỗi, lần chạy sau thử lại, tối đa 3 lần rồi `bo-cuoc`), `loi-tep` (tệp hỏng, không đọc được, hoặc không còn ở chỗ cũ; không thử lại cho tới khi tệp đổi). Một clip lỗi không làm dừng các clip khác. Xem trạng thái không chạy gì: `python3 SKILL_DIR/scripts/hang_cho.py xem --ra boc-loi-ket-qua`.
4. Mã thoát: 0 xong hết, không lỗi; 1 có clip lỗi thật (nêu trong khối tóm tắt); 2 sai cách dùng hoặc chưa cài bộ nhận giọng; 4 còn clip chờ (chỉ khi dùng `--dung-sau`).
5. Đổi tuỳ chọn của hàng đã lập (ví dụ đổi `--ngon-ngu`) thì máy DỪNG và hỏi; chỉ khi người dùng đồng ý làm lại tất cả mới thêm `--doi-tuy-chon`. Làm lại riêng một clip: `--lam-lai TEN` (TEN là tên trong `xem`). Clip `bo-cuoc` hoặc `loi-tam` vì quá hạn: nâng `--han-clip` rồi chạy lại.
6. Kết thúc lệnh in khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG`, rồi in lệnh bước tiếp theo (soát lại, xuất theo mẫu) và `Lệnh chạy lại` nếu còn việc. Dán nguyên khối cho người dùng.
7. Hàng chờ chỉ nhận tệp trong máy. Link YouTube: dùng lệnh cơ bản có `--url`.
8. Clip nghi loại nhầm (đọc kỹ, đây là chỗ bộ lọc có thể làm mất lời thật). Khối tóm tắt có dòng `Clip xếp không lời nhưng có câu bị bộ lọc loại: N` và liệt kê từng clip cùng nguyên văn câu bị loại (và giây bắt đầu của câu). Cách làm bắt buộc: (a) báo người dùng từng clip và từng câu đó, KHÔNG gộp vào "không có lời"; (b) chạy ngay P2 (`soat_lai.py`), vì P2 bóc lại các clip này bằng model lớn KHÔNG qua danh sách câu quen thuộc (vẫn giữ kiểm câm và đoạn im lặng); (c) chỉ nêu kết luận theo P2. Máy KHÔNG tự khôi phục lời. Clip nhạc hoặc tiếng ồn bị model nhỏ nghe thành "hãy đăng ký kênh" cũng có thể bị gắn cờ này: không sao, P2 sẽ phân biệt, và người dùng là người quyết định.

## P2. Soát lại bằng model lớn hơn
Khi nào dùng: lời có tên riêng, số liệu, hoặc clip quan trọng; hoặc lần đầu bóc bằng model nhỏ cho nhanh; BẮT BUỘC khi P1 báo có clip `nghi-loai-nham`. Cần hàng chờ của P1 đã chạy.

1. `python3 SKILL_DIR/scripts/soat_lai.py --ra boc-loi-ket-qua` (thêm `--mo-hinh-lon TEN` để chọn model; `--clip TEN ...` để chỉ soát vài clip; `--han-clip 1800`). Mặc định: Mac chip Apple dùng `mlx-community/whisper-large-v3-mlx` (khoảng 3 GB tải về lần đầu); faster-whisper lên một bậc so với model đã bóc (tiny, base lên small; small lên medium; medium lên large-v3). Model soát trùng model đã bóc thì máy dừng. Tên model xem bảng ở phần Cài đặt; tên ngắn như `--mo-hinh-lon large-v3-turbo` được đổi tên và in ra.
2. Máy bóc lại từng clip có lời bằng model lớn (kết quả cất ở `boc-loi-ket-qua/_soat/`, chạy lại không bóc lại clip đã soát), so hai bản theo từng từ, ghi `soat-lai.txt` (đọc được) và `soat-lai.json`. Mỗi clip một kết luận:
   - `KHỚP`: hai bản giống nhau từ 95% từ trở lên và không có số liệu khác nhau.
   - `NÊN NGHE LẠI`: có chỗ khác; báo từng chỗ (khoảng giây, từ ở bản nhỏ, từ ở bản lớn, chỉ khác dấu hay đổi từ), và `SỐ LIỆU khác nhau` nếu có con số chỉ có ở một bản.
   - `KHÁC NHIỀU`: dưới 75% từ khớp, nghe lại cả clip, bản nào cũng có thể sai.
   - `NGHI ẢO GIÁC`: bản nhỏ có chữ nhưng model lớn không nghe ra lời nào: thường là clip chỉ có nhạc.
   Bản nhỏ lặp một từ nhiều lần liên tiếp cũng được ghi vào lý do. Trong `soat-lai.txt` mỗi chỗ khác được chia thành cụm ngắn (tối đa khoảng 6 từ mỗi bên) kèm hai từ ngữ cảnh trước và sau, dạng `...trước | nhỏ "..." | lớn "..." | sau...`, để đối chiếu từng chỗ chứ không phải cả câu dài.
   Với clip `nghi-loai-nham`: máy bóc lại bằng model lớn không qua danh sách câu quen thuộc rồi so với câu đã bị loại. Từ 75% từ của câu bị loại trở lên có trong bản lớn thì kết luận `CÓ THỂ LÀ LỜI THẬT BỊ LOẠI NHẦM` và in nguyên câu, giây, độ tin của model lớn (`no_speech` càng thấp, `logprob` càng gần 0 thì càng chắc có tiếng nói) cùng lệnh khôi phục. Dưới 75% thì giữ `khong-loi` và ghi `MODEL LỚN KHÔNG XÁC NHẬN`. Cả hai đều chỉ là gợi ý: người dùng nghe lại clip rồi quyết.
3. Dán nguyên khối tóm tắt cho người dùng. Chỗ hai bản khác nhau thì người dùng nghe lại và quyết định. Model lớn cũng có thể sai; đừng nói "bản lớn chắc chắn đúng".
4. Khôi phục clip nghi loại nhầm: CHỈ sau khi người dùng nghe lại và đồng ý, chạy `python3 SKILL_DIR/scripts/soat_lai.py --ra boc-loi-ket-qua --khoi-phuc TEN`. Máy ghi `.srt`, `.txt`, `.json` từ bản model lớn, đổi trạng thái sang `xong`, ghi chú "khôi phục theo quyết định của người dùng"; khối tóm tắt sau đó vẫn nêu câu đã từng bị lọc. Chỉ dùng được cho clip đang `nghi-loai-nham` và đã soát lại; clip đã có lời thì máy từ chối (dùng `--ap-dung`). Không tự khôi phục thay người dùng.
5. Chỉ khi người dùng đồng ý dùng bản model lớn cho một clip: `python3 SKILL_DIR/scripts/soat_lai.py --ra boc-loi-ket-qua --ap-dung TEN` (bản cũ giữ ở `TEN.ban-dau.*`). Muốn xuất từ bản lớn mà không thay: P3 với `--ban lon`.
6. Mã thoát: 0 soát xong; 1 có clip không soát được (quá hạn, lỗi) hoặc `--khoi-phuc` bị từ chối; 2 sai cách dùng.

## P3. Xuất lời theo mẫu
Khi nào dùng: người dùng cần lời ở một dạng khác để dùng ngay (biên bản, bảng Excel, phụ đề gọn, kịch bản).

1. Xem mẫu có sẵn và chỗ giữ chỗ dùng được: `python3 SKILL_DIR/scripts/xuat_mau.py --danh-sach`. Năm mẫu: `van-ban` (.txt, lời chia đoạn), `bien-ban` (.md, biên bản họp có mốc thời gian, để trống mục quyết định và việc cần làm cho người điền), `bang-excel` (.csv UTF-8 có BOM, mở thẳng bằng Excel: STT, mốc, số từ, nội dung), `phu-de-gon` (.srt, mỗi phụ đề tối đa 2 dòng 38 ký tự), `kich-ban` (.md, bảng mốc, lời, cột ghi chú hình ảnh trống).
2. Xuất: `python3 SKILL_DIR/scripts/xuat_mau.py --ra boc-loi-ket-qua --mau bien-ban` (mọi clip có lời; thêm `--clip TEN` để chọn; `--ban lon` để dùng bản model lớn của P2). Máy in `ĐANG XUẤT BẢN: ĐÃ BÓC` hoặc `ĐANG XUẤT BẢN: MODEL LỚN` trước khi ghi. Bản đã bóc ra ở `boc-loi-ket-qua/xuat/<mẫu>/<tên clip>.<đuôi>`; bản lớn ra ở `boc-loi-ket-qua/xuat/<mẫu>-ban-lon/` nên không đè lên bản đã bóc; `--vao thu-muc` để đổi nơi ra.
3. Mẫu riêng: viết tệp `ten.duoi.mau` (ví dụ `thu-hop.md.mau`) rồi `--mau-tep thu-hop.md.mau`. Chỗ giữ chỗ dạng `{{ten_clip}}`; khối lặp mỗi câu một lần nằm giữa hai dòng `{{#cau}}` và `{{/cau}}`. Giữ chỗ không có trong danh sách (hoặc dùng `{{chu}}` ngoài khối) thì máy DỪNG và nêu tên; không bao giờ bỏ qua lặng lẽ. Đầu mẫu có thể có dòng `@@ bom=1` hoặc `@@ chia-dong=N`.
4. Nội dung mẫu `bien-ban` có chỗ trống (người ghi, quyết định, việc cần làm) là CHỖ NGƯỜI ĐIỀN. Không tự điền, không bịa.
5. Mã thoát: 0 xong; 1 có clip không xuất được (ví dụ `--ban lon` mà clip chưa có bản lớn); 2 mẫu lỗi hoặc sai cách dùng.

## Bộ kiểm
`python3 SKILL_DIR/kiem/kiem.py` chạy thật mọi tính năng trên clip mẫu trong `vi-du/` (có bóc lời thật, nên mất vài phút và lần đầu phải tải model) và in ĐẠT, CHƯA ĐẠT hoặc BỎ QUA từng mã. Chỉ chạy khi người dùng muốn kiểm skill. Đổi cặp model thử bằng `--mo-hinh-nho` và `--mo-hinh-lon`.

## Giới hạn
- Mốc giây theo từng câu, không theo từng từ. Mốc "khoảng giây" ở báo cáo soát lại là ước lượng chia đều trong câu.
- Giọng pha tiếng ồn mạnh, nhiều người nói chồng, tiếng địa phương nặng: sai nhiều hơn. Model nhỏ (tiny, base, small) sai nhiều rõ rệt với tiếng Việt; bản lớn đỡ hơn nhưng không đảm bảo đúng.
- Bản nhạc có lời hát có thể bị bóc ra như lời nói.
- Phân biệt lời thật bị lọc nhầm với nhạc bị nghe ảo giác nhờ model lớn là gợi ý, không phải bằng chứng: clip chỉ có nhạc mà model lớn cũng nghe ra "cảm ơn các bạn đã xem" vẫn có thể bị kết luận `CÓ THỂ LÀ LỜI THẬT`. Vì thế máy không bao giờ tự khôi phục, người dùng nghe lại rồi quyết.
- Máy chỉ cảnh báo ký tự ngoài bảng chữ Latin và tiếng Việt (chữ Hán, Kirin, Thái...) lọt vào lời: khối tóm tắt ghi `CẢNH BÁO ký tự lạ` kèm tên clip và ký tự đó; máy không tự sửa. Mỗi clip có cảnh báo này: báo người dùng, đọc lại clip đó.
- Con số: model có thể ghi "15" ở bản này và "mười lăm" ở bản kia; máy chỉ so các con số viết bằng chữ số, nên so số liệu chỉ là gợi ý để người nghe lại.
- Phụ đề có sẵn của YouTube (chỉ ở lệnh cơ bản `--url`) thường do máy tự sinh.

## Lưu ý
- Skill không gọi API trả phí; mọi nhận giọng chạy trên máy bạn.
- Đã chạy thật trên Mac chip Apple (mlx-whisper): P1, P1E, P1K (clip giọng Piper "Cảm ơn các bạn đã xem. Hẹn gặp lại ở video sau." bị gắn cờ nghi loại nhầm), P1L, P1N, P2, P2C, P2E, P2K (model lớn xác nhận rồi khôi phục theo lệnh), P3, P3E và phần cơ bản, trên clip mẫu giọng máy Piper tiếng Việt, nhạc tổng hợp và clip câm. Cặp model thử: bóc bằng whisper-tiny, soát lại bằng large-v3-turbo và bằng large-v3.
- Đã chạy thật trên Windows (chỉ CPU, faster-whisper) cùng các tính năng đó: bóc bằng tiny, soát lại bằng small. Riêng clip lời kết (P1K, P2K): model tiny nghe méo câu nên clip không bị gắn cờ, hai mã này ghi BỎ QUA; thử riêng bằng model small thì clip lời kết bị gắn cờ nghi loại nhầm còn clip nhạc thì không. Chưa thử trên Windows bước model lớn xác nhận và khôi phục (chưa có model lớn hơn small khi thử).
- Chưa thử: model medium trở lên trên máy chỉ có CPU; clip dài hơn 15 giây; giọng người thật có tiếng ồn; link YouTube trong hàng chờ (hàng chờ chỉ nhận tệp, link dùng lệnh cơ bản); Mac Intel; card NVIDIA.
- Bộ nhận giọng trong `.venv` của dự án: đã chạy thật trên Mac chip Apple (mlx-whisper). Trên Windows chưa thử (đường faster-whisper mới thử bằng gói giả trên Mac).
- Mẫu xuất `bang-excel` ghi CSV UTF-8 có BOM: đã đọc lại bằng bộ đọc CSV, chưa mở bằng Microsoft Excel thật.
