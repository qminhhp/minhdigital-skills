---
name: video-frame-reader
description: Đọc khung hình video để "xem" thay người: mỗi giây lấy ít nhất một khung, đo điểm cắt cảnh, nhịp cắt, cú máy, chữ trên hình (OCR), mặt người nhìn thẳng, ghép ảnh lưới có nhãn giây, ra bảng từng cảnh (phần đo miễn phí, chạy tại máy). Ngoài ra nhờ AI mô tả từng cảnh cho NHIỀU video bằng một lệnh (dùng API Claude hoặc model chạy tại chỗ có nhận ảnh), có trần chi phí DỪNG THẬT trước khi vượt và cộng dồn qua các lần chạy; bị ngắt (tắt máy, mất mạng, hết trần) thì gõ lại đúng lệnh cũ, máy chỉ gọi AI cho cảnh chưa xong; và xuất bảng cảnh thành kịch bản (Markdown, CSV mở bằng Excel, TXT), ghép chữ trên hình và lời thoại từ tệp .srt. Dùng khi người dùng nói "đọc khung hình video này", "liệt kê từng cảnh", "video này có mấy cảnh", "chữ trên hình là gì", "xem giúp tôi video", "nhờ AI mô tả từng cảnh của cả thư mục video", "mô tả cảnh nhưng không quá 1 đô", "chạy tiếp phần mô tả cảnh còn dở", "xuất kịch bản phân cảnh từ video", "làm bảng phân cảnh ra Excel".
---

# Đọc khung hình video

Biến video thành dữ liệu đọc được: bảng từng cảnh, ảnh lưới có nhãn giây, chữ trên hình, rồi mô tả từng cảnh bằng AI và xuất kịch bản. Phần đo chạy **tại máy, miễn phí**. Phần AI **tốn tiền API** (hoặc miễn phí nếu dùng model chạy tại chỗ).
Trợ lý nào đọc được ảnh (ví dụ Claude Code) cũng có thể "xem" video bằng cách mở các `bang-NN.jpg`, không cần API.

`<skill>` là thư mục chứa SKILL.md này. Mac gõ `python3`, Windows gõ `python` (không chạy thì `py -3`); Mac đã tạo `~/skill-venv` thì gõ `~/skill-venv/bin/python`. Kết quả ghi vào thư mục người dùng chọn (`--ra`), không ghi vào thư mục skill.

## Cài đặt (một lần)

| Thứ | Mac | Windows |
|---|---|---|
| ffmpeg (có kèm ffprobe) | `brew install ffmpeg` | `winget install Gyan.FFmpeg` rồi mở lại cửa sổ lệnh; không có winget thì tải bản "release essentials" ở gyan.dev, giải nén, thêm thư mục `bin` vào PATH |
| Python 3.10+ | `brew install python` | python.org (tick "Add Python to PATH") |
| Pillow, numpy | `pip3 install pillow numpy` | `pip install pillow numpy` |
| (Tuỳ chọn) dò mặt người | `pip3 install "opencv-python-headless<5"` | `pip install "opencv-python-headless<5"` (OpenCV 5 không còn bộ dò mặt này) |
| (Tuỳ chọn) chữ trên hình | `brew install tesseract tesseract-lang` rồi `pip3 install pytesseract` | cài Tesseract (kèm gói ngôn ngữ Vietnamese) từ trang UB Mannheim, thêm vào PATH, rồi `pip install pytesseract` |

Thiếu phần tuỳ chọn thì phần đó bị bỏ qua và ghi chú trong kết quả (kịch bản khi đó không có cột chữ trên hình hoặc mặt người).
Mac Python bị khoá cài gói: tạo `python3 -m venv ~/skill-venv`, rồi `~/skill-venv/bin/python -m pip install pillow numpy`.

## Khai API cho phần AI (chỉ khi cần mô tả cảnh)

Khoá chỉ đặt bằng biến môi trường, không dán vào lệnh hay tệp, không in ra.

| Biến | Ý nghĩa |
|---|---|
| `AI_API_KEY` (hoặc `ANTHROPIC_API_KEY`) | khoá API; model chạy tại chỗ (địa chỉ 127.0.0.1) thì không cần |
| `AI_API_URL` | địa chỉ API; bỏ trống = API Claude (`https://api.anthropic.com/v1/messages`) |
| `AI_KIEU` | `anthropic` (đuôi `/messages`) hoặc `openai` (đuôi `/chat/completions`); bỏ trống thì đoán theo đuôi địa chỉ |
| `AI_MODEL` hoặc `--mo-hinh` | tên model; bỏ trống = `claude-sonnet-5-5` (chỉ khi dùng địa chỉ mặc định) |
| `AI_GIA_VAO_USD_1M`, `AI_GIA_RA_USD_1M` (hoặc `--gia-vao`, `--gia-ra`) | giá USD cho 1 triệu token vào và ra. BẮT BUỘC khi dùng địa chỉ riêng. Model chạy tại chỗ miễn phí thì đặt 0 (khi đó trần chi phí không có tác dụng). Giá mặc định 3 và 15 chỉ để ước tính, hãy đối chiếu bảng giá hiện hành |
| `AI_EXTRA_JSON` | JSON gộp thêm vào yêu cầu, ví dụ tắt chế độ "nghĩ" của model |

Đặt biến: Mac `export AI_API_KEY="..."`; Windows PowerShell `$env:AI_API_KEY="..."`.

**Đặt các biến `AI_*` TRƯỚC khi chạy `uoc-tinh`, trong CÙNG cửa sổ lệnh với lệnh `uoc-tinh` và `chay`.** Chưa đặt biến nào thì `uoc-tinh` vẫn chạy nhưng dùng địa chỉ, model và giá MẶC ĐỊNH của API Claude (khối ước tính in rõ "Đang dùng mặc định API Claude vì chưa khai AI_API_URL"); số tiền khi đó chỉ là của API Claude, không phải của model người dùng định dùng. Hỏi người dùng họ dùng API nào, đặt biến, rồi mới chạy `uoc-tinh` và đưa ước tính cho họ. Cuối `uoc-tinh` và `chay` có dòng nhắc tên các biến `AI_*` đang có (không in giá trị).

**Giá bằng 0 (model chạy tại máy, đặt `AI_GIA_VAO_USD_1M` và `AI_GIA_RA_USD_1M` bằng 0): không tốn tiền, không cần hỏi mức trần**, cứ để trần mặc định (1 USD, trần không dùng tới) và chỉ nói với người dùng rằng sẽ không tốn tiền. Vẫn nên cho người dùng xem số cảnh sắp gửi ảnh cho model.

**Model có chế độ "nghĩ"** có thể dùng hết token cho phần nghĩ rồi trả rỗng (mà vẫn tính tiền). Chữa: khai `AI_EXTRA_JSON` để tắt. Đã thử với Ollama qua địa chỉ có đuôi `/v1/chat/completions` (model `qwen3.5:9b`): `{"reasoning_effort":"none"}` cho kết quả bình thường. Máy chủ khác thì xem tài liệu của máy chủ đó, đừng đoán tên tham số. Cách đặt (nháy đơn ngoài, nháy kép trong JSON):
- Mac: `export AI_EXTRA_JSON='{"reasoning_effort":"none"}'`
- Windows PowerShell: `$env:AI_EXTRA_JSON = '{"reasoning_effort":"none"}'`
Không tắt được thì nới trần token ra: `AI_EXTRA_JSON='{"max_tokens":4000}'` (trần chi phí sẽ tự tính theo số này nên dừng sớm hơn), tăng `--het-gio`. Máy tự chẩn đoán: 2 cảnh liên tiếp trả rỗng mà token ra chạm trần thì dừng và in đúng chỉ dẫn này.

## Luật cho trợ lý

1. Làm hết phần chắc chắn trước, rồi mới hỏi phần thiếu. Phần đo miễn phí (bước 1) luôn chạy ngay, không cần hỏi.
2. Chỉ đề nghị AI mô tả khi người dùng thật sự cần mô tả bằng chữ. **Luôn đưa người dùng xem ước tính chi phí (khối do `uoc-tinh` in) và chờ họ đồng ý, kể cả mức trần, rồi mới thêm `--yes`.** Không tự thêm `--yes`. Không có `--yes` và không có bàn phím thì máy từ chối gọi API.
3. Con số nói với người dùng chép từ khối "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" do máy in, không tự tính lại, không làm tròn khác. **Câu trả lời cuối phải dán nguyên văn các khối `DÁN NGUYÊN KHỐI` của lệnh `chay`, `kich-ban` và `kiem-tra` (ba khối), rồi mới thêm nhận xét của bạn.** Không tự dựng bảng riêng thay cho khối. Khi cần đưa bảng cảnh cho người dùng, chép đúng chữ mô tả có trong tệp CSV (cột "Hình (mô tả AI)"), không viết lại theo ý mình.
4. Lệnh `chay` có thể chạy nhiều phút (đo video và chờ API). Đặt hạn giờ lớn nhất của công cụ chạy lệnh; không kết thúc lượt trả lời khi lệnh còn chạy nền. Bị cắt (hết hạn, mất mạng, tắt máy) thì chạy lại ĐÚNG lệnh cũ (dòng "Lệnh chạy lại"): máy làm tiếp từ chỗ dở, không gọi lại cảnh đã xong, không tính tiền lại.
5. Nhiều lệnh `chay` cùng một thư mục `--ra` không chạy song song được (máy chặn và báo). Chỉ một ffmpeg mỗi lúc: không chạy hai lệnh đo video cùng lúc.
6. Mô tả AI có thể sai hoặc dao động: coi là gợi ý. **Trước khi báo người dùng, mở `bang-NN.jpg` của TỪNG video đã mô tả (không bỏ video nào, mở đủ mọi tệp `bang-NN.jpg` của video đó), đối chiếu với mô tả trong CSV, và nêu rõ cảnh nào mô tả không khớp ảnh** (hoặc nói đã đối chiếu hết và không thấy cảnh nào lệch). Chữ trên hình (OCR) có thể sai dấu.
   Cột Mặt nhìn thẳng và cột Chữ trên hình để trống khi máy chưa cài bộ dò mặt hoặc Tesseract: khối tóm tắt có dòng `Chú ý: Cột ... để trống vì máy chưa cài ...`. Có dòng đó thì nói lại với người dùng cột nào trống, vì sao, và cách cài (xem mục Cài đặt); đừng để họ tưởng video không có mặt người hay không có chữ.
7. Không gửi video riêng tư lên API khi người dùng chưa đồng ý: phần AI gửi ảnh khung hình của video tới địa chỉ `AI_API_URL`.
8. Chỉ dùng video của người dùng hoặc video họ được phép dùng.

## Bước 1. Đo video (miễn phí, một video)

```
python3 <skill>/scripts/doc_khung.py video.mp4 --ra doc-khung-ket-qua
```
Mặc định đọc tối đa 900 giây đầu (`--toi-da`); `--khong-ocr` bỏ phần đọc chữ. Kết quả trong `--ra`: `bang-canh.txt` (bảng từng cảnh), `do.json`, `bang-01.jpg`... (lưới 12 ô, nhãn `CUT` đỏ ở khung ngay sau điểm cắt), `khung/`. Mở các `bang-NN.jpg` theo thứ tự để "xem" video. Lệnh này còn có `--mo-ta-ai` cho MỘT video (hỏi xác nhận, chỉ cảnh báo khi ước tính vượt `--tran-usd`, không dừng giữa chừng); nhiều video thì dùng bước dưới đây.

## Nhiều video: ước tính, mô tả AI có trần, chạy tiếp

Đầu vào `NGUON` (một hay nhiều): tệp video, thư mục chứa video (`.mp4 .mov .mkv .webm .m4v .avi`, không đi vào thư mục con), hoặc tệp `.txt` mỗi dòng một đường dẫn video (dòng trống và dòng bắt đầu bằng `#` bị bỏ qua). Mục nào không thấy thì máy dừng NGAY, liệt kê hết, chưa làm gì.

**P0. Ước tính (không gọi API, không cần khoá):**
```
python3 <skill>/scripts/doc_khung_mo_rong.py uoc-tinh NGUON --ra ket-qua
```
Đo từng video (miễn phí, có thể mất vài chục giây mỗi video), rồi in: số video, số cảnh, địa chỉ API, kiểu API và model đang dùng, số cảnh đã có mô tả trong sổ (không gọi lại), số cảnh cần gọi AI, token và tiền ước tính, và tiền trường hợp xấu nhất. Nhớ đặt biến `AI_*` trước (xem mục Khai API). Cuối in dòng `Bước tiếp` (lệnh `chay` đầy đủ, đường dẫn tuyệt đối). Đưa khối ước tính cho người dùng, hỏi: đồng ý không, trần bao nhiêu USD.

**P1 + P2 + P3. Mô tả AI, trần chi phí, chạy tiếp (một lệnh):**
```
python3 <skill>/scripts/doc_khung_mo_rong.py chay NGUON --ra ket-qua --tran-usd 0.5 --yes
```
- Mỗi cảnh một lượt gọi, gửi tối đa `--anh-moi-canh` ảnh (mặc định 2, rải đều trong cảnh). Ảnh chỉ lấy từ khung cách điểm cắt ít nhất 0,5 giây, vì khung sát điểm cắt có thể đã là hình của cảnh bên cạnh. Cảnh ngắn đến mức không còn khung nào như vậy thì máy trích riêng một khung ở giữa cảnh bằng ffmpeg và ghi `ghi_chu_anh` ("cảnh ngắn, ảnh mẫu có thể lẫn cảnh bên") vào `do.json`, cột Ghi chú của kịch bản và khối tóm tắt; mô tả của cảnh đó cần xem lại bằng mắt. Mô tả trả về: một câu về cảnh, cỡ cảnh (`toan|trung|can|cuc-can|khac`), tối đa 5 đối tượng, có người không.
- **Trần chi phí là trần cộng dồn của cả thư mục `--ra`**, mọi lần chạy cộng lại (sổ `tien-do-ai.jsonl`). Trước MỖI lượt gọi, máy tính tiền xấu nhất của lượt đó (token vào ước tính, token ra tối đa `--max-tokens`) cộng với tiền đã tiêu; vượt trần thì **dừng, không gọi**. Sau mỗi lượt máy chỉnh ước tính token vào theo số token thật API báo. Vì tính theo trường hợp xấu nhất nên thường dừng khi còn dư chút ít dưới trần. Lượt đang bay đúng lúc tắt máy có thể đã tốn tiền mà sổ chưa kịp ghi.
- Mã thoát: 0 xong hết; 2 dừng sớm (hết trần, hết thời gian chờ, API chưa ổn, model trả rỗng); 3 xong nhưng còn cảnh lỗi; 1 lỗi cấu hình hoặc lỗi không thử lại được (khoá sai, model từ chối nhiều cảnh liên tiếp). Mọi trường hợp kết quả đã làm vẫn lưu.
- Lỗi tạm (429, 5xx, mất mạng, hết giờ) thử lại tối đa `--thu-lai` lần (mặc định 3), chờ gấp đôi mỗi lần (`--cho-dau`, `--cho-toi-da`), nghe theo `Retry-After`; tổng chờ không quá `--tran-cho` giây (mặc định 600). Một cảnh bị API từ chối (400) không làm dừng các cảnh khác; mã thoát 3 và dòng `[LỖI]` nêu cảnh nào.
- Gõ lại đúng lệnh (hoặc `chay --ra ket-qua --nhu-lan-truoc --yes`, máy nạp lại tuỳ chọn lần trước) thì chỉ làm cảnh chưa xong. Muốn làm tiếp sau khi hết trần: nâng `--tran-usd` có chủ ý (hỏi người dùng).
- Đổi `--mo-hinh` hoặc `--anh-moi-canh` thì các cảnh được mô tả lại (tính tiền lại), vì kết quả cũ thuộc model cũ.
- Cuối lệnh máy in khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG` (video, cảnh, tiền lần này và cộng dồn, trần, số lượt, trạng thái), dòng `Lệnh chạy lại` và `Bước tiếp`.
- Kết quả: `ket-qua/<tên video>/` có `bang-canh.txt` (cột Mô tả AI đã điền), `do.json` (trường `mo_ta_ai` của từng cảnh), `bang-NN.jpg`, `khung/`; ngoài cùng `tien-do-ai.jsonl` (sổ tiền và tiến độ, KHÔNG xoá), `tom-tat.json`, `tuy-chon.json`.

**P4. Xuất kịch bản:**
```
python3 <skill>/scripts/doc_khung_mo_rong.py kich-ban --ra ket-qua --loi thu-muc-hoac-tep-srt
```
Mỗi video ra `ket-qua/kich-ban/<tên video>.md`, `.csv` (UTF-8 có BOM, mở thẳng bằng Excel), `.txt`; từ 2 video có thêm `tat-ca.csv`. Mỗi cảnh: thời gian, hình (mô tả AI), cỡ cảnh, cú máy, mặt người nhìn thẳng (máy đo), đối tượng, chữ trên hình, lời. `--dinh-dang md,csv,txt` chọn loại. Cảnh chưa có mô tả AI hiện đúng chữ "(chưa có mô tả AI)", không bịa; danh sách các cảnh đó nằm cuối tệp `.md` và trong khối tóm tắt.
- Lời thoại: `--loi` là một tệp `.srt` (khi chỉ một video) hoặc thư mục chứa `<tên video>.srt` cho từng video (tên không kể đuôi). Mỗi câu lời về cảnh có nhiều giây trùng nhất. Khối SRT hỏng và video thiếu tệp lời đều được báo: trong khối in, trong cột Ghi chú của CSV và trong tệp `.md` (ghi "không có tệp lời"). Khối in cho biết số cảnh có lời trên tổng số cảnh. Không có `--loi` thì kịch bản không có mục Lời. Muốn có lời thì bóc lời trước (ví dụ bằng skill video-transcribe) rồi đưa tệp `.srt` vào.
- Chữ trên hình hiện ở mọi cảnh mà nó xuất hiện từ nửa giây trở lên. Chữ lấy từ OCR nên có thể sai dấu.
- Chạy `kich-ban` lần sau GHI ĐÈ các tệp cùng tên của lần trước trong `kich-ban/`; muốn giữ bản cũ thì chép ra chỗ khác trước (hoặc dùng `--ra` khác).
- `kich-ban` cũng chạy được trên một `do.json` hoặc thư mục đã đo bằng `doc_khung.py` (kể cả không dùng AI): `kich-ban <thư mục> --ra ...`.

**P5. Kiểm:**
```
python3 <skill>/scripts/doc_khung_mo_rong.py kiem-tra --ra ket-qua
```
Kiểm số thứ tự cảnh, tổng tiền trong sổ so với trần (lấy từ lần `chay` gần nhất, hoặc `--tran-usd`), tệp kịch bản có đủ và số dòng CSV bằng số cảnh. In khối `DÁN NGUYÊN KHỐI` (có số cảnh có lời trên tổng số cảnh và danh sách video thiếu tệp lời, chỉ nêu chứ không tính là lỗi) và `KIỂM: ĐẠT` hoặc `KIỂM: KHÔNG ĐẠT` (mã thoát 1). Sửa lỗi rồi kiểm lại; dán nguyên văn khối cho người dùng. Chưa nói "xong" khi chưa chạy bước này.

Thứ tự đề nghị cho một yêu cầu "mô tả cả thư mục video và làm kịch bản": `uoc-tinh` → (người dùng đồng ý, chốt trần) → `chay ... --yes` → `kich-ban` → `kiem-tra`. Mỗi lệnh in sẵn lệnh của bước kế tiếp.

## Máy đo những gì (phần miễn phí)

| Mục | Cách đo | Độ tin |
|---|---|---|
| Điểm cắt cảnh | bộ lọc `scene` của ffmpeg, cộng độ khác nhau về phân bố màu giữa hai khung liền nhau; gộp các điểm cách nhau dưới 0,35 giây | khá tốt với cắt thẳng; cắt giữa hai cảnh cùng tông màu có thể sót |
| Cú máy | dịch chuyển toàn khung giữa các khung liền nhau | nhãn trung tính, không phân biệt zoom, xoay; chủ thể chuyển động lớn có thể bị gọi là "chuyển động trong khung" |
| Chữ trên hình | Tesseract (OCR) trên khung mỗi giây; chỉ giữ chữ xuất hiện từ hai khung trở lên | chữ lớn, rõ, nền đơn giản đọc tốt; chữ nhỏ, mờ, nền nhiều đường nét sai hoặc sót |
| Có mặt người | dò mặt nhìn thẳng (opencv) | chỉ bắt mặt nhìn thẳng |

## Giới hạn
- Chỉ đo và mô tả, không đánh giá hình có đẹp hay hay; mô tả AI chỉ dựa vào vài khung mỗi cảnh nên bỏ sót chi tiết.
- Phần đo lưu khung mỗi giây với nhãn giây làm tròn tới 0,25 giây, nên khung nhãn 3,0 giây có thể đã là hình sau một điểm cắt ở 3,07 giây (và nằm trong cảnh trước theo bảng cảnh). Khi chọn ảnh gửi AI, máy tránh việc này (bỏ khung cách điểm cắt dưới 0,5 giây), nhưng ảnh lưới `bang-NN.jpg` và thư mục `khung/` vẫn giữ nhãn như vậy: khi xem lưới, ô sát nhãn `CUT` có thể thuộc cảnh bên kia.
- Cảnh ngắn hơn khoảng 0,6 giây có thể không được tách thành cảnh riêng (máy gộp các điểm cắt đo bằng màu nếu gần nhau).
- Điểm cắt chính xác khoảng 0,25 giây ở chế độ đo màu. Video dài hơn `--toi-da` chỉ đọc phần đầu (mỗi video).
- Ước tính token ảnh theo công thức của API Claude (rộng nhân cao chia 750); model khác đếm khác. Máy chỉnh theo token thật sau mỗi lượt, nhưng lượt ĐẦU có thể lệch. Với model có "nghĩ", token ra thực có thể gấp nhiều lần ước tính nếu không tắt phần nghĩ; trần `--max-tokens` (hoặc `max_tokens` trong `AI_EXTRA_JSON`) vẫn chặn số token ra mỗi lượt.
- Phần AI gửi ảnh khung hình tới địa chỉ API bạn khai. Skill không gọi mạng ở bất kỳ chỗ nào khác.

## Lưu ý
- Bộ kiểm `kiem/kiem.py` chạy mọi tính năng trên 4 clip mẫu tự tạo (13 cảnh: hình màu phẳng có chữ, một cảnh có vạch chạy ngang; một clip có điểm cắt ở 3,07 giây và một cảnh dài 0,6 giây để thử việc chọn ảnh sát điểm cắt) bằng một máy chủ API giả trên máy. Máy chủ giả mô tả cảnh theo màu nền thật của ảnh nhận được nên bộ kiểm biết mô tả có gắn đúng cảnh hay không.
- ĐÃ THỬ trên Mac và trên Windows 10 (không màn hình), bằng máy chủ giả: hai kiểu API (`anthropic`, `openai`); mô tả nhiều video một lệnh; trần chi phí dừng thật (kể cả khi token thật gấp 3 lần ước tính, khi trần quá thấp, khi `AI_EXTRA_JSON` nới trần token ra); chạy tiếp sau khi hết trần, sau khi tiến trình bị giết, và chặn hai lệnh chạy cùng một thư mục; lỗi 429 có `Retry-After`, lỗi 400 một cảnh; model trả rỗng chạm trần; xuất kịch bản; lệnh `kiem-tra` bắt tiền vượt trần, CSV thiếu dòng, tệp kịch bản mất.
- ĐÃ THỬ trên Mac với model thật chạy tại chỗ (Ollama, `qwen3.5:9b`, kiểu `openai`, `{"reasoning_effort":"none"}`, giá 0): mô tả đúng hai cảnh của clip mẫu (nền hồng, nền nâu có chữ). Chưa thử model đó trên Windows.
- Windows: phần chữ trên hình (OCR) chưa thử trên Windows (kịch bản vẫn chạy, cột chữ trống khi không có OCR); kịch bản có chữ trên hình được kiểm bằng tệp đo sẵn `vi-du/do-mau` và bằng OCR trên Mac. Bộ dò mặt chưa thử trên Windows (OpenCV 5 không còn bộ dò mặt này), nên cột mặt người nhìn thẳng ghi `?` ở đó.
- CHƯA THỬ: API Claude thật và API trả phí của bất kỳ nhà cung cấp nào qua lệnh `chay` (chỉ máy chủ giả; riêng `--mo-ta-ai` của `doc_khung.py` thì đã có người gọi API Claude thật); số token thật của nhà cung cấp so với ước tính (máy chủ giả báo token theo công thức riêng); video quay thật ngoài đời (clip mẫu tự tổng hợp); dò mặt người trên mặt thật; OCR nhiều kiểu chữ và nền phức tạp; video dài hàng chục phút; nhiều video lớn một lúc.
