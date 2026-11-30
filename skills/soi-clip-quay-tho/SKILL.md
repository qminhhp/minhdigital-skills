---
name: soi-clip-quay-tho
description: Soi thư mục clip quay thô trước khi dựng video: đo clip mờ, rung, tối, cháy sáng, che ống kính (hình một màu), quá ngắn, không có tiếng, chiều xoay ghi trong file; ghép ảnh lưới có nhãn giây để bạn hoặc AI nhìn nhanh clip nào bỏ, clip nào xoay sai chiều. Chạy cục bộ, không tốn tiền. Dùng khi người dùng nói "soi clip", "clip nào hỏng thì loại", "kiểm tra clip quay", "lọc clip trước khi dựng", "clip này mờ hay rung".
---

# Soi clip quay thô trước khi dựng

Làm trước mọi lần dựng video: máy đo những thứ **đo được**, rồi cho bạn (hoặc AI) ảnh lưới để nhìn những thứ **cần mắt**.
Chạy hoàn toàn trên máy bạn, không gửi clip đi đâu, không tốn tiền.

## Cài đặt (một lần)

| Thứ | Mac | Windows |
|---|---|---|
| ffmpeg (có kèm ffprobe) | `brew install ffmpeg` | `winget install Gyan.FFmpeg` rồi mở lại cửa sổ lệnh; không có winget thì tải bản "release essentials" ở gyan.dev, giải nén, thêm thư mục `bin` vào PATH |
| Python 3.10+ | `brew install python` | python.org (tick "Add Python to PATH") |
| Pillow, numpy | `pip3 install pillow numpy` | `pip install pillow numpy` |

Python: Mac gõ `python3`, Windows gõ `python`. `<skill>` là thư mục chứa file SKILL.md này.

## Cách dùng

```bash
python3 <skill>/scripts/soi_clip.py thu-muc-clip --ra soi-ket-qua
```
Thêm `--de-quy` nếu clip nằm trong thư mục con, `--moi 2` để đổi khoảng cách giữa các ô ảnh lưới (giây).
Chạy một clip: `python3 <skill>/scripts/soi_clip.py clip.mp4`.

Kết quả trong thư mục `--ra`:
- `soi.txt`: bảng tóm tắt mỗi clip một dòng với kết luận **GIỮ / XEM LẠI / LOẠI**, lỗi, đoạn nghi hỏng theo giây;
- `soi.json`: đầy đủ số đo để đưa vào bước sau;
- `luoi-<tên clip>.jpg`: ảnh lưới, mỗi ô một khung cách nhau vài giây, có nhãn `mm:ss`, **viền đỏ** là khung máy nghi hỏng.

## Máy đo những gì

| Lỗi | Cách đo | Kết luận |
|---|---|---|
| Quá ngắn | thời lượng dưới 1,5 giây | LOẠI |
| Tối | độ sáng trung bình dưới 40/255 ở nửa số khung trở lên | LOẠI |
| Che ống kính / một màu | độ lệch chuẩn độ sáng rất thấp (hình gần như một màu: tay, vải, tường trơn) | LOẠI |
| Mờ | phương sai Laplace thấp ở nửa số khung trở lên | LOẠI |
| Cháy sáng | từ 12% điểm ảnh trắng cháy, ở 30% số khung trở lên | XEM LẠI |
| Rung | độ xóc của chuyển động giữa các khung liên tiếp (quay lia đều không bị tính là rung) | XEM LẠI |
| Không có tiếng | không có đường tiếng, hoặc âm lượng trung bình dưới -60 dB | chỉ ghi chú, không loại |
| Chiều xoay | đọc thông tin xoay ghi trong file, ghi chú clip ngang | chỉ ghi chú |

Ngưỡng mặc định chỉnh được: `--nguong-toi`, `--nguong-chay`, `--nguong-mot-mau`, `--nguong-net`, `--nguong-rung`, `--nguong-ngan`, `--nguong-tieng-cam`, `--nguong-ty-le`.
Muốn nghiêm hơn thì tăng ngưỡng mờ/tối; muốn dễ dãi hơn thì giảm.

## Quy tắc cho AI khi làm giúp người dùng
- Chạy máy đo trước, **rồi đọc ảnh lưới** của các clip XEM LẠI và clip bị LOẠI để chắc máy không loại nhầm (ví dụ cảnh cố tình tối, cận cảnh mảng phẳng).
- Chiều xoay đúng/sai phải **nhìn ảnh lưới** mới biết: máy chỉ báo thông tin xoay ghi trong file, không đoán được clip quay nghiêng.
- Lỗi dính quá nửa số clip trong thư mục thì đó có thể là phong cách quay, đừng loại hàng loạt; hỏi người dùng.
- Báo kết quả ngắn: bao nhiêu clip GIỮ / XEM LẠI / LOẠI, nêu tên clip loại kèm lý do.
- Không xoá hay di chuyển clip gốc; chỉ báo danh sách.

## Giới hạn
- Chỉ phân tích tối đa 180 giây đầu mỗi clip, lấy mẫu 4 đến 6 khung mỗi giây.
- Không biết hình đẹp hay đúng ý; không nhận ra chủ đề, người, chữ trên hình.
- Cảnh quay cận mảng phẳng có thể bị báo "mờ" hoặc "một màu" dù đó là nội dung muốn quay.
- Rung: đo trên chuyển động toàn khung, clip có chủ thể chuyển động lớn trong khung có thể bị đo sai.

## Lưu ý
- Chỉ soi clip của bạn hoặc bạn được phép dùng.
- Skill không gọi API trả phí, không lên mạng, không điều khiển trình duyệt.
- Đã chạy thật trên Mac với 9 clip mẫu tự tạo bằng ffmpeg (tốt, tối, một màu, mờ, quá ngắn, rung, quay lia, cháy sáng); máy phân loại đúng cả 9. Chưa thử trên clip quay thật từ điện thoại hay máy ảnh, và chưa thử clip xoay 90 độ ghi trong file. Windows: chưa thử thật.
