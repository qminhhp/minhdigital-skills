---
name: video-color-grade
description: Chỉnh màu video bằng ffmpeg theo 4 kiểu có sẵn (nhẹ, điện ảnh, mạnh, sáng), tự đẩy sáng cảnh tối không nhấp nháy, giữ màu da; xem ảnh thử và đoạn so sánh trái/phải trước khi xuất cả video, có thể xuất file LUT .cube. Không đụng file gốc. Dùng khi người dùng nói "chỉnh màu video", "video tối quá", "cho màu điện ảnh", "màu bệt", "làm đẹp màu".
---

# Chỉnh màu video

Một script Python gọi ffmpeg. Không cần kiến thức về màu: chọn kiểu, xem ảnh thử, hài lòng thì xuất cả video.
File gốc không bao giờ bị ghi đè; kết quả nằm trong thư mục `chinh-mau-ket-qua` cạnh video.

## Cài đặt (một lần)

| Thứ | Mac | Windows |
|---|---|---|
| ffmpeg (có kèm ffprobe) | `brew install ffmpeg` | `winget install Gyan.FFmpeg` rồi mở lại cửa sổ lệnh; không có winget thì tải bản "release essentials" ở gyan.dev, giải nén, thêm thư mục `bin` vào PATH |
| Python 3.10+ | `brew install python` | python.org (tick "Add Python to PATH") |

Không cần thư viện Python nào ngoài thư viện chuẩn. Kiểm: `ffmpeg -version`.
Python: Mac gõ `python3`, Windows gõ `python`. `<skill>` là thư mục chứa file SKILL.md này.

## Cách dùng (đi đúng thứ tự)

1. **Xem ảnh thử** (6 khung đều nhau, mỗi mốc 2 ảnh: gốc và đã chỉnh), rồi mở ảnh ra xem:
   ```bash
   python3 <skill>/scripts/chinh_mau.py xem video.mp4 --kieu dienanh
   ```
   Muốn xem đúng mốc giây khác: `--moc 5,20,40`.
2. **Thử một đoạn ngắn**, video ra có nửa trái là gốc, nửa phải là đã chỉnh:
   ```bash
   python3 <skill>/scripts/chinh_mau.py thu video.mp4 --kieu dienanh --tu 10 --dai 8
   ```
3. **Chỉnh cả video** khi đã ưng:
   ```bash
   python3 <skill>/scripts/chinh_mau.py chay video.mp4 --kieu dienanh
   ```
   Ra file `<tên video>-<kiểu>.mp4`, âm thanh giữ nguyên (copy). `--crf 17` nét hơn/file to hơn, `--crf 21` nhẹ hơn.
4. **(Tuỳ chọn) Xuất LUT** để nhập vào phần mềm dựng (CapCut, DaVinci, Premiere...):
   ```bash
   python3 <skill>/scripts/chinh_mau.py lut --kieu dienanh --ra thu-muc-ra
   ```
   LUT chỉ mang phần màu; phần tự đẩy sáng cảnh tối không nhét vào LUT được, phải dùng lệnh `chay`.

## Bốn kiểu

| Kiểu | Hợp với | Tính chất |
|---|---|---|
| `nhe` | muốn chỉnh rất nhẹ | đẩy sáng ít, màu gần như giữ nguyên, không hạt |
| `dienanh` (mặc định) | đa số video | đẩy sáng vừa, bóng ngả xanh lam, vùng sáng ngả vàng ấm, nâng nhẹ vùng đen cho hết bệt |
| `manh` | cảnh phẳng, thiếu sức sống | tương phản và màu gắt hơn, có hạt phim |
| `sang` | cảnh quay thiếu sáng | đẩy sáng và mở bóng mạnh |

Vặn tay thêm bằng các tham số (ghi đè kiểu): `--lift` sức đẩy sáng cảnh tối (0 tắt, 1 tối đa), `--nen` nâng vùng đen (0 đen đặc, 0.06 mờ sương),
`--bong` mở bóng, `--tp` tương phản, `--am` độ ám xanh/vàng (0 tắt), `--dam` độ đậm màu, `--ruc` độ rực (chỉ đẩy màu nhạt, giữ màu da),
`--hat` hạt phim (0 tắt), `--net` độ nét. Ví dụ: `chay video.mp4 --kieu dienanh --lift 0.8 --hat 0`.

## Quy tắc cho AI khi làm giúp người dùng
- Luôn chạy `xem` rồi **đọc ảnh** trước; đừng chỉnh cả video khi chưa nhìn ảnh thử.
- Cho người dùng chọn kiểu; không tự đổi tham số lung tung. Cảnh da người bị ngả màu lạ thì giảm `--am`.
- Mỗi lần chạy chỉ một ffmpeg, chạy tuần tự (script đã làm vậy). Video dài thì đặt hạn cứng cho lệnh.

## Giới hạn
- Chỉnh theo công thức chung, không phân tích từng clip. Video đã chỉnh màu xong hoặc quay log 10-bit phẳng cần chỉnh riêng, đừng dùng kiểu `manh`.
- Đẩy sáng tự động có thể làm nhiễu hạt ở cảnh rất tối.
- Xuất lại video là nén lại (mất chút chất lượng so với file gốc).

## Lưu ý
- Chỉ chỉnh video của bạn hoặc bạn được phép dùng.
- Skill không gọi API trả phí, không lên mạng, không điều khiển trình duyệt.
- Đã chạy thật trên Mac với video mẫu tự tạo (lệnh xem, thu, chay, lut). Windows: chưa thử thật.
