---
name: tron-nhac-nen-vua-giong
description: Đặt nhạc nền vào video ở mức không lấn giọng nói (đo độ lớn theo LUFS, tự hạ nhạc khi có lời, nhạc vào ra tắt dần) rồi kiểm file thành phẩm xem nhạc có át giọng không. Dùng khi người dùng nói "thêm nhạc nền", "nhạc to quá át giọng", "nhạc nhỏ quá", "trộn nhạc vào video", "kiểm âm lượng nhạc", "ducking".
---

# Trộn nhạc nền không át giọng

Một script Python gọi ffmpeg. Skill **không kèm file nhạc nào**: bạn tự đưa file nhạc (mp3, wav, m4a...) mà bạn có quyền dùng.
Hình của video được giữ nguyên (không nén lại hình), chỉ làm lại đường tiếng.

## Cài đặt (một lần)

| Thứ | Mac | Windows |
|---|---|---|
| ffmpeg 4.4 trở lên (có kèm ffprobe) | `brew install ffmpeg` | `winget install Gyan.FFmpeg` rồi mở lại cửa sổ lệnh; không có winget thì tải bản "release essentials" ở gyan.dev, giải nén, thêm thư mục `bin` vào PATH |
| Python 3.10+ | `brew install python` | python.org (tick "Add Python to PATH") |

Không cần thư viện Python nào ngoài thư viện chuẩn. Python: Mac gõ `python3`, Windows gõ `python`. `<skill>` là thư mục chứa file SKILL.md này.

## Cách dùng (đi đúng thứ tự)

1. **Trộn nhạc vào video:**
   ```bash
   python3 <skill>/scripts/tron_nhac.py tron video.mp4 nhac.mp3 -o video-co-nhac.mp4
   ```
   Máy in ra độ lớn giọng, độ lớn nhạc, và số dB đã chỉnh. Cách làm:
   - đo độ lớn (LUFS) của giọng trong video và của **đoạn nhạc sẽ phát** (nhạc ngắn hơn video thì lặp lại), không đo cả bài;
   - đặt nhạc thấp hơn giọng `--duoi` LU (mặc định 14);
   - khi có lời nói, nhạc tự hạ thêm (sidechain, `--ha` mạnh hay nhẹ, mặc định 6);
   - nhạc vào dần `--vao-dan` giây, tắt dần `--tat-dan` giây ở cuối.
2. **Kiểm thành phẩm** (cần file có giọng gốc cùng mốc thời gian, thường là chính video trước khi trộn nhạc):
   ```bash
   python3 <skill>/scripts/tron_nhac.py kiem video-co-nhac.mp4 --giong video.mp4
   ```
   Máy dò đoạn có lời và đoạn lặng lời của giọng gốc, đo độ lớn thành phẩm ở hai loại đoạn đó rồi in "giọng nổi hơn nhạc nền bao nhiêu LU" kèm kết luận ĐẠT / GẦN ĐẠT / KHÔNG ĐẠT (ngưỡng mặc định 10 LU, chỉnh bằng `--toi-thieu`).
3. **Chưa đạt thì trộn lại** với `--duoi` lớn hơn (ví dụ 17), kiểm lại. Nhạc nhỏ quá thì giảm `--duoi` (ví dụ 11).
4. Chỉ muốn biết độ lớn giọng: `python3 <skill>/scripts/tron_nhac.py do video.mp4`.

Video không có tiếng: skill đặt nhạc ở mức `--nhac-khong-giong` (mặc định -16 LUFS).

## Quy tắc cho AI khi làm giúp người dùng
- Hỏi người dùng nhạc đến từ đâu; chỉ dùng nhạc họ có quyền dùng (tự tạo, mua bản quyền, thư viện cho phép dùng thương mại). Không tự tải nhạc từ video khác.
- Luôn chạy bước `kiem` sau khi trộn, báo số LU và kết luận cho người dùng.
- Mỗi lần chỉ một ffmpeg, chạy tuần tự (script đã làm vậy). Video dài thì đặt hạn cứng cho lệnh.

## Giới hạn
- Không tách giọng khỏi nhạc có sẵn trong video; chỉ làm việc với đường tiếng hiện có làm giọng.
- `kiem` cần cả đoạn có lời lẫn đoạn lặng lời (mỗi loại tối thiểu 1 giây). Giọng nói liên tục suốt video thì không kết luận được; khi đó nghe thử đoạn đầu và cuối.
- Ngưỡng 10 LU là mức tham khảo; nhạc có nhiều tiếng trầm hoặc tiếng nhạc cụ cùng dải với giọng có thể cần chênh hơn.
- Không chuẩn hoá độ lớn tổng của video theo chuẩn của từng nền tảng.

## Lưu ý
- Bản quyền nhạc là việc của người dùng: skill chỉ dạy cách trộn, không kèm kho nhạc, không tải nhạc.
- Skill không gọi API trả phí, không lên mạng, không điều khiển trình duyệt.
- Đã chạy thật trên Mac với giọng và nhạc mẫu tự tạo bằng ffmpeg (lệnh do, tron, kiem; kiểm phân biệt được bản đạt và bản nhạc to). Chưa thử với giọng người thật và nhạc thật. Windows: chưa thử thật.
