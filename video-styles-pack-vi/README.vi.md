# Video theo phong cách, làm bằng code (bản 1.0.0): 16 phong cách có tên

![16 phong cách, mỗi kiểu một khung từ video mẫu](styles-grid.jpg)

Một skill cho Antigravity (và Claude Code, Codex). Chọn đề và một trong **16 phong cách** (người que trong thế giới 3D, X-quang bóc lớp, bảng trắng bút dạ, bản vẽ kỹ thuật, tờ báo, sách tranh, rối bóng, hoạt hình ống cao su, truyện tranh liệt kê, thế giới khối, vật bóng và nhiều kiểu khác). Mỗi phong cách có sẵn **một cảnh mẫu chạy được (`canh.js`) đã dựng và soát**: AI chỉ chép và sửa cho đề mới, không viết lại cả app, nên tốn ít hạn mức và ra đúng phong cách. Một máy dựng tất định thêm giọng, phụ đề khớp từ, nhạc tự tạo -14 LUFS, xuất MP4 dọc 1080x1920 hoặc ngang 1920x1080 và soát bằng số. Chạy trên máy bạn: **không tốn credit, không hình mờ, không khoá, không cần like hay bình luận** - tải thẳng, miễn phí.

Đây là bản **tiếng Việt** (AI nói chuyện với bạn, kịch bản mẫu và giọng bằng tiếng Việt). README tiếng Anh: [README.md](README.md).

## Cài một dòng (kiểu dự án: mọi thứ nằm trong một thư mục)
Mac / Linux (Terminal; Linux chưa thử):
```
mkdir video-styles && cd video-styles
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.sh -o install-styles.sh
less install-styles.sh      (đọc rồi bấm q)
bash install-styles.sh
```
Windows (PowerShell):
```
mkdir video-styles; cd video-styles
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.ps1 -OutFile install-styles.ps1
notepad install-styles.ps1   (đọc rồi đóng)
powershell -ExecutionPolicy Bypass -File .\install-styles.ps1
```
Bộ cài lấy Python 3.12, thư viện, ffmpeg và (nếu máy chưa có Chrome/Edge) một Chromium riêng vào `.video-3d` của thư mục dự án (dùng chung với skill video-3d-code nếu bạn cài cả hai, không tải lại); skill nằm ở `.agents/skills/video-styles-vi`; kèm `AGENTS.md`. KHÔNG ghi vào `~/.gemini`, `~/.claude`, `~/.codex`; KHÔNG cần mật khẩu quản trị; KHÔNG đè skill cùng tên hay AGENTS.md đã có. Mọi tệp tải về được kiểm sha256.

Sau khi cài: mở Antigravity, bấm Add Folder và chọn thư mục này, rồi gõ: "Dùng skill video-styles-vi, kiểm máy giúp tôi rồi làm video theo phong cách".

Cài thủ công: máy đã có Python 3.10+ và ffmpeg thì trong thư mục dự án chạy `python3 install.py --vao-du-an .`. Gỡ: xoá `.agents/skills/video-styles-vi` (và `.video-3d` nếu không còn skill nào dùng).

## Máy cần gì
- Mac (chip Apple đã thử; Mac Intel chưa thử) hoặc Windows 10/11. Không cần quyền quản trị.
- **Không cần card đồ hoạ rời**: video mẫu cũng được dựng trên Mac chip Apple (đồ hoạ tích hợp; khoảng 25 giây xử lý cho mỗi giây video khi máy đang bận việc khác). Có card thì nhanh hơn: 3,2-4,9 giây cho mỗi giây video với GTX 1660 SUPER. Chưa thử: máy Windows chỉ có đồ hoạ tích hợp Intel.
- **Dung lượng: khoảng 460 MB mỗi dự án trên Mac, khoảng 565 MB trên Windows** (đo thật: môi trường riêng `.video-3d` khoảng 450 MB trên Mac và 555 MB trên Windows, skill khoảng 8 MB; bộ cài tải khoảng 70 MB trên Mac và 135 MB trên Windows, cộng thư viện Python; cài mới mất 14 giây trên Mac và khoảng một phút trên Windows). Mức dùng RAM chưa đo; chưa thử máy 8 GB.
- Có Google Chrome hoặc Edge thì dùng luôn (chạy ẩn, không bật cửa sổ); chưa có thì tải Chromium riêng.

## 16 phong cách
Điểm = AI tự chấm "nhìn ảnh 160 px có nhận ra ngay không", **n = 1 video mẫu mỗi kiểu, chưa có người chấm thứ hai**; ĐẠT = từ 7. Chi tiết và lỗi còn lại của từng video mẫu: `styles/<tên>/STYLE.md`, `styles/<tên>/score.json`. Video mẫu (MP4) nằm ở trang release (không đưa vào zip cho nhẹ).

| Phong cách | Trông như | Trạng thái | Điểm | Đề mẫu |
|---|---|---|---|---|
| `stick-world` | Người que nét mực phẳng trong thế giới 3D hoạt hình tươi có viền mực, phụ đề vàng hiện từng từ | ĐẠT | 8.5 | Vì sao bầu trời màu xanh? |
| `xray-cutaway` | Máy móc trong studio sáng hoá kính X-quang; bánh răng đồng ăn khớp, năng lượng xanh, nhãn chú thích, quay chậm 4x/16x | ĐẠT | 8.0 | Bên trong ô tô đồ chơi lên dây cót |
| `whiteboard-marker` | Giấy kem, nét bút dạ tự vẽ dần, 4 màu, chữ viết tay, cây bút chạy theo nét | ĐẠT | 8.2 (VI 8.0) | Cái cây được làm từ không khí |
| `blueprint-explainer` | Bản vẽ kỹ thuật nền xanh navy có lưới mảnh, nét tự vẽ dần, mũi tên đo màu cam, bộ đếm lớn đổi số theo lời | ĐẠT | 7.5 | Bao nhiêu người nắm tay vòng quanh Trái Đất? |
| `newsprint-editorial` | Giấy báo kem, tiêu đề serif đậm, gạch highlight vàng chạy theo lời, hình cắt giấy, biểu đồ vẽ dần | ĐẠT | 8.0 | Vì sao cần năm nhuận? |
| `blocky-world` | Thế giới khối voxel ban ngày: nhân vật đầu hộp, nhà cây bằng khối, máy quay bay kiểu trò chơi | ĐẠT | 7.5 | Vì sao mái nhà hình tam giác? |
| `glossy-satisfying` | Vật bóng PBR trong studio pastel sàn phản chiếu: cận cảnh macro, bộ phận trượt vào khớp, lát cắt gọn | ĐẠT | 7.0 | Bên trong gọt bút chì |
| `paper-parallax` | Sách tranh 2.5D nhiều lớp màu nước viền mực, nhân vật cắt giấy có khớp, máy quay trượt chậm tạo thị sai | ĐẠT | 7.8 | Hạt giống nhỏ thành cả khu rừng |
| `shadow-theater` | Rối bóng trên màn giấy vàng cam sáng: bóng đen có khớp, viền ren, nước là màng màu trong suốt | ĐẠT | 8.0 | Quạ khát nước và chiếc bình |
| `rubber-hose` | Hoạt hình ống cao su kiểu 1930 màu pastel tươi: tay chân uốn mềm, găng trắng, nét mực dày rung, nhún theo nhịp | ĐẠT | 8.5 | Vì sao bánh mì nở? |
| `comic-listicle` | Danh sách đánh số kể bằng truyện tranh vẽ thô: nét run, màu phẳng, huy hiệu #1 #2 #3, băng rôn, bong bóng lời | ĐẠT | 8.5 | 3 thứ quen thuộc ra đời tình cờ |
| `clay-stopmotion` | Thế giới đất nặn stop-motion: vật tròn có vân tay và vết ấn, chuyển động 12 hình/giây, rung nhẹ như tay người dời | ĐẠT | 7.5 | Vì sao bắp rang nổ? |
| `toy-city` | Thành phố đồ chơi thu nhỏ nhìn từ trên cao, mờ kiểu tilt-shift: màu pastel ban ngày, nhà khối bo tròn, xe nhỏ chạy theo làn, nhãn chỉ hạ tầng | ĐẠT | 8.0 | Vòng xoay giữ xe chạy thế nào? |
| `pixel-retro` | Thế giới game 8/16-bit sáng, vẽ độ phân giải thấp rồi phóng to không làm mờ: 16 màu, nhân vật sprite, nền cuộn, cửa sổ menu game | ĐẠT | 8.5 | Vì sao mèo tiếp đất bằng chân? |
| `isometric-infographic` | Sơ đồ 3D góc isometric: khối pastel trên nền sáng, ống có dòng chảy phát sáng, nhãn số, khối mọc lên hoặc tách lớp | ĐẠT | 8.0 | Tháp nước tạo áp lực cho vòi nước thế nào? |
| `flat-essay` | Bài giảng hình phẳng gọn gàng: nền xám sáng, mảng màu nhạt lớn, ô đỏ và xanh đặc, đồng hồ và bản đồ phẳng, người que tối giản | ĐẠT | 7.8 | Vì sao một giờ có 60 phút? |

Ngoài 16 phong cách, thư mục còn giữ chế độ nhân vật khối cũ (một máy nhân vật 3D với 5 chất liệu: low_poly, toon, dat_set, giay_cat, tay_ve). Đây là phần tặng thêm, không tính: năm kiểu dùng chung một robot và một căn phòng nên nhìn gần giống nhau.

**Tạo phong cách của riêng bạn:** trong skill có đủ câu lệnh (AI học cái nhìn chung từ 3-4 video tham khảo bạn đưa rồi viết `styles/my-<tên>/`). Không giấu, không khoá.

## Đo thật (số của tác giả, 17/12/2026, n = 1 video mỗi kiểu)
Antigravity với model **Gemini 4 Hydrogen Medium** trên tài khoản **Pro** (**không phải gói miễn phí**): 3 video (stick-world, xray-cutaway, whiteboard-marker), mỗi video 5,3-6 phút từ đề đến MP4, 2 lượt người (đưa đề, duyệt lời). Ba video tốn 3 điểm hạn mức tuần (83 xuống 80 %) và 6 điểm hạn mức 5 giờ (100 xuống 94 %), mỗi lần đọc ±1 %; khoảng 160.000-220.000 token mỗi video; AI chạy 25 lệnh, không lệnh nào ra ngoài dự án, không xin phép (lần đó chạy bản dòng lệnh, quyền đã cho sẵn; trong app Antigravity cùng quy trình hiện 3-5 hộp Allow mỗi video, đều cho lệnh trong dự án); model không bị kẹt. **Gói miễn phí chưa đo** (hạn mức nhỏ hơn): hãy đo bằng View Usage hoặc `agy usage` trước và sau trên chính tài khoản của bạn.

## Giấy phép, giọng
Không kèm ảnh, giọng hay nhạc: hình do code vẽ, nhạc tự tạo. Tự thu giọng là an toàn nhất; **OmniVoice chỉ phi thương mại (trọng số model CC-BY-NC): kênh kiếm tiền hãy tự thu giọng.** Three.js MIT, phông Be Vietnam Pro và Patrick Hand OFL, phông DejaVu cho hai phong cách (xem `LICENSE-THIRD-PARTY.txt`). Mã và tài liệu: xem `LICENSE.txt` (dùng thoải mái cho việc của bạn; không bán lại).

## Đã thử gì, chưa thử gì
Xem ghi chú phát hành cho các lần thử cài (Mac chip Apple và Windows 11, mỗi lần trong thư mục nhà tạm, chạy trước khi phát hành). Chưa thử: Mac Intel, Linux, Windows chỉ có đồ hoạ tích hợp, máy 8 GB, gói Antigravity miễn phí, nghe nhạc và hiệu ứng bằng tai.
