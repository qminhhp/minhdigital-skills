# Nôê và con tàu: phim ngắn 3D làm bằng Blender + AI

Đủ mọi thứ để làm lại video "Blender + AI: phim 3D Kinh Thánh từ câu lệnh" (08/12/2026, vòng sửa 3 ngày 09/12): 10 câu lệnh, tệp `noah.py` do AI viết (dựng cả 6 cảnh từ cảnh Blender trống, chỉ bằng code, không tải mô hình hay ảnh vân), và `assemble.py` ghép phim bằng Video Sequence Editor có sẵn trong Blender.

- Bài hướng dẫn từng bước: https://minhdigital.com/posts/lam-phim-3d-noe-bang-blender-va-ai/
- Video hướng dẫn (có vòng sửa 3): https://youtu.be/yHn_-ekRKpM · bản 1 phút: https://youtube.com/shorts/hoXYdp5pdLs
- Bản tiếng Anh (bản chính, câu lệnh đã dán khi quay): [../blender-noahs-ark-en/](../blender-noahs-ark-en/)

## Có gì

| Tệp | Là gì |
|---|---|
| `CAU-LENH.md` | 10 câu lệnh bản tiếng Việt, theo đúng thứ tự dán trong Antigravity (7 câu ngày 08/12, 3 câu vòng sửa 3 ngày 09/12) |
| `noah.py` | Script dựng cảnh (bản cuối, sau vòng sửa 3: cỏ Geometry Nodes có hoa dại, tàu gỗ có giàn giáo, cầu dốc, gỗ súc và thú) |
| `assemble.py` | Ghép phim: tựa, chuyển mờ 1 giây, giọng kể, phụ đề in cứng, nhạc, thẻ cuối |
| `loi-ke-vi.txt` | 7 câu kể (trích Kinh Thánh bản Truyền Thống 1925, Sáng Thế Ký 6–9) |

## Chạy

Blender 5.3 (miễn phí, GPL): https://download.blender.org/release/Blender5.3/

Dựng một cảnh (Mac; Windows dùng đường dẫn tới `blender.exe` và `set` các biến trước):
```
SHOT=1 FRAMES=all RES_PCT=100 ASPECT=16:9 OUT=renders/shot1 /Applications/Blender.app/Contents/MacOS/Blender -b -P noah.py
```
- `SHOT` 1 tới 6, `FRAMES` "all" hoặc danh sách như "1,144,288", `RES_PCT` 50 để thử nhanh, `ASPECT` "16:9" (1920x1080) hoặc "9:16" (1080x1920), `OUT` thư mục ghi ảnh PNG.
- Rồi mỗi cảnh một video: `ffmpeg -framerate 24 -i renders/shot1/shot1_%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p renders/16x9/shot1.mp4`
- `assemble.py`: chạy `Blender -b -P assemble.py` cho phim 16:9, thêm `ASPECT=9:16` cho bản dọc, `LANG_CODE=vi` hoặc `en` để làm một thứ tiếng. Tệp gọi ffmpeg ở `/opt/homebrew/bin/ffmpeg` (Homebrew trên Mac): Windows hay Linux thì sửa `FFMPEG` ở đầu tệp. Tệp cần `renders/16x9/shot1.mp4` … `shot6.mp4`, `voice/vi/01.wav` … `07.wav` + `voice/vi/lines.txt`, `music/peaceful-desolation.mp3` và `fonts/BeVietnamPro-*.ttf`. Tự thu giọng mình, mỗi câu một tệp.

## Số đo (08 và 09/12/2026)

| Máy | Giây cho một khung 1920x1080 |
|---|---|
| Mac chip Apple (khung đầu mỗi cảnh, gồm cả lúc dịch shader) | 3,5 tới 9 |
| PC Windows, GTX 1660 SUPER, `noah.py` bản cuối (09/12) | trung bình 3,5 (1,9 tới 5,2 tuỳ cảnh): 1.800 khung ngang trong 109 phút; bản dọc trung bình 3,0, khoảng 92 phút |
| PC Windows, GTX 1660 SUPER, trước vòng sửa 3 (08/12) | trung bình 3,0: ngang 93 phút, dọc 79 phút |
| PC Windows, GTX 750 | 21 tới 67 (quá chậm) |

## Giấy phép
- `noah.py`, `assemble.py`, câu lệnh: dùng tự do cho phim của bạn (xem LICENSE của kho, không bán lại).
- Nhạc trong phim: "Peaceful Desolation" của Kevin MacLeod (incompetech.com), CC BY 4.0: phải ghi tên tác giả.
- Phông chữ: Be Vietnam Pro, SIL Open Font License.
- Lời Kinh Thánh: bản Truyền Thống 1925.

Phim không vẽ hình Đức Chúa Trời; người chỉ xuất hiện là bóng rất nhỏ ở xa.
