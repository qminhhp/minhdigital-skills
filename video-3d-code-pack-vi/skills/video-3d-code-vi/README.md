# Video 3D bằng code (Three.js): robot, người khối, thú tròn, 5 phong cách, không tốn credit

Bộ skill này cho AI (Antigravity, Claude Code, Codex) làm video **3D vẽ bằng code** ngay trên máy bạn: nhân vật ghép từ khối cơ bản có khớp (robot, người khối, thú tròn), **16 hành động** (đi, chạy, vẫy tay, chỉ, gật đầu, nhảy, ngồi, ngã...), **10 biểu cảm** trên mặt, **9 bối cảnh** (phòng khách hoàng hôn và 8 bối cảnh khác), máy quay bám theo/đẩy vào/quỹ đạo/cận mặt, **5 phong cách chọn bằng một từ**, giọng đọc, phụ đề khớp từng từ, nhạc tự tạo, MP4 dọc 1080x1920 hoặc ngang 1920x1080, âm lượng -14 LUFS.

- Chạy hoàn toàn trên máy bạn (Mac hoặc Windows): **không tốn credit, không hình mờ, không gửi video đi đâu**. Hình không phải ảnh AI: do code vẽ.
- Cài **kiểu dự án**: mọi thứ nằm trong MỘT thư mục (skill ở `.agents/skills/`, Python/ffmpeg riêng ở `.video-3d/`, luật an toàn cho AI ở `AGENTS.md`). Không ghi vào `~/.gemini`, `~/.claude`, `~/.codex`.

## Cài (hai bước: tải về, đọc, rồi chạy)
Mac (Terminal):
```
mkdir video-3d && cd video-3d
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code-vi.sh -o install-3d.sh
less install-3d.sh
bash install-3d.sh
```
Windows (PowerShell):
```
mkdir video-3d; cd video-3d
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code-vi.ps1 -OutFile install-3d.ps1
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
- **Bản 1.1.1 (07/12/2026):** hình và kịch bản của skill y như bản 1.1; cách vẽ hình (`render.py`) không đổi, nên cùng đầu vào vẫn ra đúng cùng một tệp MP4 (đo trên Mac: hai lần dựng bản 1.1 và hai lần dựng bản 1.1.1 cùng một đầu vào ra cùng md5). Sửa hai chỗ "chưa sạch" của bản 1.1. (1) Máy soát nhân vật cắt mép và phụ đề đè nhân vật báo oan nhiều và chính cảnh chuẩn của skill bị báo 13 mốc. Chạy lại cảnh chuẩn cũ với máy soát đã sửa thì còn 6 mốc và 6 mốc đó là thật (ảnh cận từ giây 6 đến 11 với `ty_le` 0,68 cắt robot 4 đến 21% bề rộng hoặc chiều cao ở mép khung); 7 mốc còn lại là báo nhầm do hộp bao quá rộng. Nay hộp bao nhân vật tính theo hình khối thật chứ không theo hộp lớn; bỏ qua nhân vật có tâm nằm ngoài khung (đang đi vào hoặc ra); chỉ báo cắt mép khi kéo dài từ 1,5 giây; phụ đề chỉ tính khi đè lên đầu và thân (che chân không tính; ngưỡng: quá 10% thân hoặc 5% đầu). Cảnh chuẩn (cả bản Việt và Anh) lùi ảnh cận từ 0,68 về 0,5 chiều cao khung; `cb-3-can-mat` khai ảnh cận có chủ ý 0,42; `robot-hoang-hon` (hai bản) lùi máy và dời vị trí. Kết quả: cả 7 ví dụ qua máy soát với 0 mốc (bản 1.1: cảnh chuẩn 13 mốc); ba cảnh cố ý cắt hoặc sát mép khung vẫn bị bắt (6, 6 và 6 mốc); phụ đề đè thân hoặc đầu thì bị báo, chỉ che chân thì không (thử bằng số đo dựng sẵn, chưa thử trên một video thật). Ngưỡng chọn bằng số ca nhỏ (3 cảnh cố ý, 7 ví dụ), chưa phải bộ mẫu lớn. (2) Chrome mất ngữ cảnh WebGL trên máy Windows thử: đã tìm ra điều kiện gây ra, chưa phải lỗi của skill. Mọi lần mất đều xảy ra khi chạy trong tác vụ hẹn giờ của tài khoản SYSTEM (phiên 0, không có màn hình). Cùng máy, với phép thử của skill người que (2 cảnh, 411 khung, 3 lần dựng liên tiếp): chạy trong phiên màn hình của người đang đăng nhập thì 9 lần dựng, 0 lần mất WebGL, mỗi lần 73 đến 83 giây (cảnh chuẩn của skill này dựng 3 lần trong phiên đó cũng 0 lần mất, 44 đến 48 giây); chạy trong phiên 0 thì nhiều lần mất ngay khung đầu, có lần phải mở lại Chrome 8 lần rồi dừng với LỖI (mã 2, không xuất video). Các cờ Chrome thử trong phiên 0 (n=6 lần dựng mỗi kiểu, nghỉ 2 giây giữa các lần mở lại) không giảm được: mặc định 2 trong 6 lần có mất, `--use-angle=d3d11` 5 trong 6, `--disable-gpu-watchdog` 3 trong 6, `--in-process-gpu` 5 trong 6; vẽ bằng CPU (SwiftShader) chậm gấp khoảng 4 lần và trong phiên 0 vẫn có lần mất. Vì vậy máy dựng không đổi; khuyến nghị: trên Windows chạy lệnh từ cửa sổ dòng lệnh mở trên màn hình đang đăng nhập (người dùng Antigravity thường đã như vậy), đừng chạy từ dịch vụ, tác vụ hẹn giờ SYSTEM hay phiên SSH. Chưa đo riêng phiên SSH (cũng là phiên 0) và chưa thử máy Windows khác. (3) Bộ cài nâng cấp được từ bản 1.1 (skill chưa sửa tay được nâng lên, bản cũ cất ở `.video-3d/sao-luu-skill`).
- **Bản 1.1 (07/12/2026):** hình và kịch bản y như bản 1.0. Năm chỗ sửa sau lần chạy thật trên Windows 11: (1) bộ cài nâng cấp được từ bản 1.0 (skill chưa sửa tay được nâng lên, bản cũ cất ở `.video-3d/sao-luu-skill` trong thư mục dự án; skill sửa tay thì dừng như cũ, mã thoát 3); dấu vân tay sắp theo đường dẫn dạng chữ POSIX nên giống nhau ở Mac và Windows; (2) lần dựng đầu sau khi mở Chrome mới có thể mở đầu bằng vài khung đen (có lúc kèm `CONTEXT_LOST_WEBGL`) mà vẫn báo XONG: nay máy khởi động nóng, chờ ngữ cảnh WebGL sẵn sàng, kiểm từng khung, chụp lại khung đen/trống, hoặc ảnh chụp báo lỗi (tối đa 4 lần), vẫn hỏng thì báo LỖI, thoát mã 2, không xuất video; khi Chrome mất ngữ cảnh WebGL (GPU bận hoặc vừa reset) thì máy bỏ khung đang vẽ, nghỉ 6 đến 30 giây, mở lại trình duyệt và vẽ tiếp, khung đã chụp được giữ, tối đa 8 lần rồi báo LỖI (trước đây hình sau lúc mất có thể tối hơn mà vẫn báo XONG); (3) bỏ dòng "LƯU Ý: bạn dùng --nha khác mặc định" khi cài kiểu dự án (dòng đó luôn hiện dù không cần đặt biến nào); (4) dòng "Thời gian" của bộ cài tính cả bước chép skill. (5) máy soát thêm hai lỗi trước đây bị bỏ sót: nhân vật chạm/bị cắt mép khung và phụ đề đè lên nhân vật (cả `render.py` lẫn `qa.py` báo). Dựng cùng đầu vào vẫn ra đúng cùng một tệp MP4 trên Mac (đo: ba lần dựng cùng md5).
