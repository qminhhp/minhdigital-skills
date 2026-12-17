# video-styles-vi (thư mục skill)

Đọc `SKILL.md` trước: đó là quy trình AI làm theo. Tệp này dành cho người.

## Bên trong có gì
- `styles/<tên>/`: mỗi phong cách một thư mục: `STYLE.md` (thẻ phong cách, tiếng Anh, có dòng tóm tắt tiếng Việt),
  `canh.js` (cảnh mẫu chạy được), `kich-ban.json` (lời mẫu tiếng Anh), `kich-ban.vi.json` (lời mẫu tiếng Việt),
  `score.json` (điểm AI tự chấm, n=1; ĐẠT = từ 7), `mau/sheet.png` (khung hình của video mẫu đã dựng; MP4 mẫu nằm ở trang release, không trong zip).
- `scripts/`: máy dựng. `render.py` (chế độ tự do với `--scene-code canh.js`, chế độ nhân vật 3D cũ khi không có cờ),
  `voice.py`, `align.py`, `audio.py` (nhạc tự tạo), `qa.py`, `sheet.py`, `cham.py`, `licence.py`, `check.py`.
- `khung/`: máy vẽ khung. `tu-do.html` + `may-tu-do.js` = chế độ tự do (nạp `canh.js` của bạn, đưa cho nó Three.js r170,
  canvas 2D và các hàm tất định, rồi vẽ phụ đề); `index.html` + `may-3d.js` = chế độ nhân vật.
- `khung/font/`: Be Vietnam Pro và Patrick Hand (đều SIL OFL 1.1, đủ dấu tiếng Việt).

## Chế độ tự do trong một phút
```
cp .agents/skills/video-styles-vi/styles/whiteboard-marker/canh.js canh.js
cp .agents/skills/video-styles-vi/styles/whiteboard-marker/kich-ban.vi.json kich-ban.json
.video-3d/venv/bin/python .agents/skills/video-styles-vi/scripts/voice.py kich-ban.json --mode none
.video-3d/venv/bin/python .agents/skills/video-styles-vi/scripts/render.py kich-ban.json --try 1,5,12
.video-3d/venv/bin/python .agents/skills/video-styles-vi/scripts/render.py kich-ban.json --out ra/thu.mp4
```
Cùng đầu vào luôn ra cùng khung: tệp cảnh không được dùng đồng hồ hay `Math.random` (máy kiểm).

## Giấy phép
Mã và tài liệu: xem LICENSE.txt của gói. Bên thứ ba: `LICENSE-THIRD-PARTY.txt`. Không kèm ảnh, giọng hay nhạc; nhạc do
`audio.py` tự tạo. Giọng: tự thu là an toàn nhất; OmniVoice chỉ phi thương mại.

## Thay đổi
- 1.0.0 (17/12/2026): bản đầu. Chế độ tự do (`--scene-code`, `"scene_code"`), 16 phong cách có cảnh mẫu chạy được (xem bảng trong `SKILL.md`), 4 kiểu phụ đề `classic`, `pop`, `ink`, `label`, lỗi trong tệp cảnh báo kèm dòng và cột, kiểm tất định trước khi dựng, phông Patrick Hand, `render.py --list` in các phong cách tự do theo `score.json`, `check.py` nhận OmniVoice qua `OMNIVOICE_PYTHON`, bảng `do-luong.md` cố định, màu chớp chuyển cảnh cho phong cách nền sáng (`options.transitionColor`). Chế độ nhân vật khối cũ (5 chất liệu) giữ làm phần tặng thêm, không tính vào 16 phong cách.
