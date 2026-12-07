# Video 3D bằng code (Three.js): robot, người khối, thú tròn, 5 phong cách, không tốn credit

Bộ skill này cho AI (Antigravity, Claude Code, Codex) làm video **3D vẽ bằng code** ngay trên máy bạn: nhân vật ghép từ khối cơ bản có khớp (robot, người khối, thú tròn), **16 hành động** (đi, chạy, vẫy tay, chỉ, gật đầu, nhảy, ngồi, ngã...), **10 biểu cảm** trên mặt, **9 bối cảnh** (phòng khách hoàng hôn và 8 bối cảnh khác), máy quay bám theo/đẩy vào/quỹ đạo/cận mặt, **5 phong cách chọn bằng một từ**, giọng đọc, phụ đề khớp từng từ, nhạc tự tạo, MP4 dọc 1080x1920 hoặc ngang 1920x1080, âm lượng -14 LUFS.

- Chạy hoàn toàn trên máy bạn (Mac hoặc Windows): **không tốn credit, không hình mờ, không gửi video đi đâu**. Hình không phải ảnh AI: do code vẽ.
- Cài **kiểu dự án**: mọi thứ nằm trong MỘT thư mục (skill ở `.agents/skills/`, Python/ffmpeg riêng ở `.video-3d/`, luật an toàn cho AI ở `AGENTS.md`). Không ghi vào `~/.gemini`, `~/.claude`, `~/.codex`.

## Cài (hai bước: tải về, đọc, rồi chạy)
Mac (Terminal):
```
mkdir video-3d && cd video-3d
curl -fsSL https://minhdigital.com/install/video-3d-code-vi.sh -o install-3d.sh
less install-3d.sh
bash install-3d.sh
```
Windows (PowerShell):
```
mkdir video-3d; cd video-3d
irm https://minhdigital.com/install/video-3d-code-vi.ps1 -OutFile install-3d.ps1
notepad install-3d.ps1
powershell -ExecutionPolicy Bypass -File .\install-3d.ps1
```
Bộ cài tự lấy Python 3.12, Pillow, numpy, Playwright, ffmpeg (và một Chromium riêng nếu máy chưa có Chrome hoặc Edge) vào `.video-3d`; không cần mật khẩu quản trị; không đè skill cùng tên hay `AGENTS.md` đã có (gặp thì dừng hoặc viết `AGENTS-video-3d.md` bên cạnh). Cài xong: mở Antigravity, **Add Folder / New Project**, chọn thư mục `video-3d` (bước bấm tay duy nhất), gõ: "Dùng skill video-3d-code-vi, kiểm máy giúp tôi rồi làm video 3D bằng code". Gỡ: xoá `.video-3d` và `.agents/skills/video-3d-code-vi`.

Cài tay khi đã có Python 3.10+ và ffmpeg: trong thư mục dự án chạy `python3 install.py --vao-du-an .`.

## Phong cách (đổi bằng một từ trong JSON hoặc cờ `--phong-cach`)
Điểm do AI tự chấm theo tiêu chí "nhìn ảnh thu nhỏ biết ngay phong cách nào" trên cảnh chuẩn (robot đi qua phòng khách hoàng hôn, 12 giây, có ảnh cận ở giây 6 đến 12); n=1 cảnh, chưa có người chấm thứ hai. Luật của skill: dưới 6/10 thì không đưa vào hướng dẫn.
| Từ | Điểm | Chỗ yếu |
|---|---|---|
| `low_poly` | 7,5 | bóng đổ nhạt, không độ sâu trường ảnh |
| `toon` | 8,0 | dải sáng của sàn thành mảng lớn |
| `dat_set` | 6,5 | giống len nỉ hơn đất sét bóng |
| `giay_cat` | 7,0 | nền còn là vài tờ lớn |
| `tay_ve` | 6,0 | tông xám nâu xỉn, gạch bóng khó thấy ở ảnh nhỏ |

## Tốc độ (đo thật trên một máy, xem `do-luong.md`)
12 giây video dọc 1080x1920 mất khoảng 32 giây xử lý trên Mac M1 Pro (vẽ 360 khung 27 giây, ghép ffmpeg 4 giây). Máy không có GPU cho trình duyệt vẫn chạy nhưng chậm hơn.

## Giọng đọc và giấy phép
Skill KHÔNG kèm ảnh, giọng hay nhạc: hình do code vẽ, nhạc do máy tự tạo bằng toán. **Giọng**: tự thu giọng mình là cách an toàn nhất (nhất là kênh kiếm tiền). OmniVoice miễn phí nhưng trọng số model là CC-BY-NC: **chỉ phi thương mại**; cần venv riêng, đặt biến `OMNIVOICE_PYTHON`. Máy in bảng giấy phép sau mỗi lần dựng (`ra/<tên>.giay-phep.txt`). Three.js MIT, phông Be Vietnam Pro OFL. Chi tiết: `LICENSE-THIRD-PARTY.txt`.

## Chỗ yếu thật
Tay vẽ mới 6,0/10 (sát ngưỡng), đất sét 6,5; khung ngang chỉ đạt robot cao 68% khung khi cảnh khai `dat_nv` (đã đo ở cảnh chuẩn ngang); cảnh khác nhân vật còn nhỏ vì dùng đường máy làm cho khung dọc; chưa có độ sâu trường ảnh, phản chiếu, bóng mềm thật; chưa nhập được model glTF; nhạc và hiệu ứng mới đo bằng số, chưa nghe bằng tai (bạn nghe trước khi đăng).

## Tệp trong skill
`SKILL.md` (AI đọc), `scripts/` (render, voice, align, audio, cham, qa3d, check, sheet...), `khung/` (Three.js r170, nhân vật, phong cách, bối cảnh), `data/diem-phong-cach.json`, `vi-du/` (cảnh chuẩn, truyện 8 cảnh, demo 16 hành động, `spec-blender/` bản sao đặc tả cảnh và đường máy quay), `do-luong.md`.

## Thay đổi
- **Bản 1.1 (07/12/2026):** hình và kịch bản y như bản 1.0. Năm chỗ sửa sau lần chạy thật trên Windows 11: (1) bộ cài nâng cấp được từ bản 1.0 (skill chưa sửa tay được nâng lên, bản cũ cất ở `.video-3d/sao-luu-skill` trong thư mục dự án; skill sửa tay thì dừng như cũ, mã thoát 3); dấu vân tay sắp theo đường dẫn dạng chữ POSIX nên giống nhau ở Mac và Windows; (2) lần dựng đầu sau khi mở Chrome mới có thể mở đầu bằng vài khung đen (có lúc kèm `CONTEXT_LOST_WEBGL`) mà vẫn báo XONG: nay máy khởi động nóng, chờ ngữ cảnh WebGL sẵn sàng, kiểm từng khung, chụp lại khung đen/trống, hoặc ảnh chụp báo lỗi (tối đa 4 lần), vẫn hỏng thì báo LỖI, thoát mã 2, không xuất video; khi Chrome mất ngữ cảnh WebGL (GPU bận hoặc vừa reset) thì máy bỏ khung đang vẽ, nghỉ 6 đến 30 giây, mở lại trình duyệt và vẽ tiếp, khung đã chụp được giữ, tối đa 8 lần rồi báo LỖI (trước đây hình sau lúc mất có thể tối hơn mà vẫn báo XONG); (3) bỏ dòng "LƯU Ý: bạn dùng --nha khác mặc định" khi cài kiểu dự án (dòng đó luôn hiện dù không cần đặt biến nào); (4) dòng "Thời gian" của bộ cài tính cả bước chép skill. (5) máy soát thêm hai lỗi trước đây bị bỏ sót: nhân vật chạm/bị cắt mép khung và phụ đề đè lên nhân vật (cả `render.py` lẫn `qa.py` báo). Dựng cùng đầu vào vẫn ra đúng cùng một tệp MP4 trên Mac (đo: ba lần dựng cùng md5).
