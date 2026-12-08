# Người que 3D: làm video giải thích bằng code, không tốn credit

Bộ skill này cho AI (Antigravity hoặc Claude Code) làm video dọc 1080x1920 kiểu **nhân vật đầu tròn to áo màu, tay chân que, trong bối cảnh 3D** (bản 1.3.1: hình và kịch bản y như bản 1.1 trừ viền đầu nay chỉ còn một vòng thay vì hai, và đã sửa bộ cài và máy dựng sau lần chạy thật trên Windows 11, xem mục Thay đổi; vẫn có kiểu người que trắng cũ) (lớp học, công viên, siêu thị, cắm trại ban đêm, phòng ngủ, văn phòng, bếp, đường phố). Bạn chỉ cần nói chủ đề; AI viết lời, tạo giọng, viết một file JSON, máy tự dựng MP4 có **giọng, phụ đề khớp từng từ, nhạc nền nhẹ và hiệu ứng âm thanh**.

- Chạy hoàn toàn trên máy bạn (Mac hoặc Windows). **Không tốn credit, không hình mờ, không gửi video đi đâu.**
- Không có giọng vẫn ra video (phụ đề + nhạc).
- Mọi nhạc và hiệu ứng do máy tự tạo bằng toán, không dùng bản ghi của ai nên không vướng bản quyền nhạc.

## Cần có gì
| Thứ | Cách có | Bắt buộc |
|---|---|---|
| Python 3.10 trở lên | Mac: `brew install python`; Windows: python.org | có |
| Pillow, numpy, Playwright | xem dòng cài bên dưới | có |
| ffmpeg | Mac: `brew install ffmpeg`; Windows PowerShell: `winget install Gyan.FFmpeg` | có |
| Google Chrome (hoặc Edge có sẵn trên Windows) | tải từ google.com/chrome | có |
| whisper.cpp + một model | cho phụ đề khớp từng từ (không có thì máy ước lượng, lệch cỡ 0,1 s) | không |
| OmniVoice | chỉ khi cần giọng AI **phi thương mại** | không |

**Cách dễ nhất: bộ cài một dòng** (lấy dòng lệnh ở trang hướng dẫn của bộ này). Nó tự lo Python riêng, thư viện, ffmpeg và trình duyệt (nếu máy chưa có Chrome hoặc Edge), tất cả nằm trong `~/.nguoi-que`, không đụng Python hay ffmpeg của máy, không cần mật khẩu quản trị. Đã có bản 1.1 hoặc 1.2 trên máy: dán lại đúng dòng lệnh là nâng cấp, trên Mac lẫn Windows, không cần đặt thêm biến nào (bản cũ chưa sửa tay được cất sang `~/.nguoi-que/sao-luu-skill`; bản bạn sửa tay thì bộ cài dừng và hỏi, không đè).

**Đã thử thật tới đâu (bộ cài Windows, 07/12/2026):** bộ cài PowerShell đã chạy trên một máy Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, có Chrome): cài mới 28 giây, chạy lại 1 giây, dựng thử 2 cảnh (13,7 giây video) hết 77 giây, một lần đo (n=1). Bản 1.3 thử lại trên đúng máy đó: nâng cấp từ bản 1.1 (Việt và Anh) không cần `NGUOI_QUE_THAY`, mã 0; dựng thử nhiều lần liên tiếp, các video ra đều không có khung đen; thỉnh thoảng Chrome mất ngữ cảnh WebGL giữa chừng, khi đó máy tự mở lại trình duyệt hoặc, nếu GPU vẫn lỗi, dừng với thông báo rõ (mã 2, không xuất video) thay vì cho ra video tối mà vẫn báo XONG. Chưa thử: Windows 10 cũ, PowerShell 7, máy thiếu `curl.exe` hoặc `tar.exe`, máy chỉ có Edge hoặc không có Chrome/Edge (nhánh tải Chromium riêng), giọng OmniVoice/Gemini và whisper.cpp trên Windows, cả luồng AI trong Antigravity.

Tự cài tay (nếu không muốn dùng bộ cài): cài Python, thư viện vào một thư mục riêng (không đụng Python của máy):
- Mac: `python3 -m venv ~/.nguoi-que/venv` rồi `~/.nguoi-que/venv/bin/python -m pip install pillow numpy playwright`
- Windows (PowerShell): `py -3 -m venv $HOME\.nguoi-que\venv` rồi `$HOME\.nguoi-que\venv\Scripts\python.exe -m pip install pillow numpy playwright`

Kiểm lại bất cứ lúc nào (không cài, không sửa gì): `python scripts/check.py` (dùng python của venv). Thiếu gì nó in dòng THIẾU và cách cài.

## Cài skill vào Antigravity hoặc Claude Code
Chép **cả thư mục `stickman-3d-vi`** (thư mục chứa SKILL.md này) vào thư mục skill của công cụ bạn dùng rồi mở lại công cụ:
- Antigravity: `~/.gemini/config/skills/` (hoặc `~/.gemini/antigravity/skills/`)
- Claude Code: `~/.claude/skills/`
Bộ cài một dòng chép đúng thư mục này vào Antigravity cho bạn (và không bao giờ đè lên skill cùng tên đã có). Muốn chép tay cũng được. Gỡ bằng cách xoá thư mục đó.

## Làm video đầu tiên
Mở Antigravity hoặc Claude Code, nói: **"Dùng skill stickman-3d-vi, làm cho tôi video người que về chủ đề ..."**. AI sẽ:
1. Hỏi ý tưởng, độ dài, và **kênh có kiếm tiền không** (để chọn cách lấy giọng cho đúng giấy phép).
2. Viết lời và **dừng cho bạn đọc lại** (AI có thể bịa số liệu, hãy đọc từng câu).
3. Tạo giọng (hoặc bảo bạn thu giọng), rồi **bạn nghe thử bằng tai**.
4. Viết JSON kịch bản, chụp thử vài khung cho nó tự xem, dựng MP4.
5. Tự xem lưới ảnh, chấm điểm, sửa tới khi đạt, rồi đưa bạn đường dẫn `xuat/<tên>.mp4`.

Muốn tự thử không qua AI: mở thư mục `vi-du/`, chạy
```
python scripts/render.py vi-du/ca-phe.json --tam tam --ra xuat/thu.mp4        # không giọng: chỉ phụ đề + nhạc
python scripts/render.py --liet-ke                                             # xem mọi bối cảnh, hành động, điểm neo
```

## Giọng đọc: chọn theo giấy phép
| Cách | Giá | Điều cần biết |
|---|---|---|
| **Tự thu giọng mình** (khuyên dùng) | miễn phí | Giọng của bạn, không dính giấy phép ai. Thu bằng điện thoại, mỗi câu cách nhau nửa giây im lặng. **Nên chọn khi kênh kiếm tiền.** |
| **OmniVoice** (chạy trên máy hoặc Colab) | miễn phí | Mã Apache-2.0 nhưng **trọng số model là CC-BY-NC: cấm dùng thương mại.** Chỉ để học, thử, video không kiếm tiền. Nặng: tải model vài GB. |
| **Gemini TTS bậc miễn phí** | miễn phí có điều kiện | Khoá lấy từ dự án Google AI Studio **không gắn thanh toán** (gắn là bị tính tiền); khoảng 10 lượt/ngày/model; Google có thể dùng chữ bạn gửi để cải thiện sản phẩm. Khoá để trong `~/.nguoi-que/aistudio-key.txt`, đừng dán vào chat. |

## Thời gian dựng (đo thật, máy Mac M1 Pro có GPU)
Video 60-75 giây: khoảng 2-4 phút (chụp ~1700-2200 khung ở ~25 khung/giây, ghép ffmpeg ~15 giây). Máy không có GPU cho trình duyệt (vẽ bằng CPU) chậm hơn nhiều. Số trên là số đo thật của người làm bộ này; máy bạn nhanh hay chậm hơn thì thời gian khác đi.

## Hỏi nhanh
- **Máy treo giữa chừng?** Chạy lại đúng lệnh; khung đã vẽ được giữ, chỉ vẽ tiếp phần thiếu.
- **Muốn nhân vật khác (mũ, tóc, kính...)?** Sửa `dan_nhan_vat` trong JSON; danh sách phụ kiện ở `python scripts/render.py --liet-ke`.
- **Phụ đề cắt giữa từ ghép?** Thêm từ vào `data/tu-ghep-vi.txt` hoặc viết `tủ_lạnh` trong `phu_de`.
- **Muốn nhạc của bạn?** `"nhac": {"tep": "duong/dan/nhac.mp3"}`: bạn tự chịu trách nhiệm giấy phép (nguồn CC0 nên ghi nguồn trong mô tả video).
- **Giới hạn hiện tại:** 8 bối cảnh dựng sẵn (thêm bối cảnh mới phải viết thêm vài chục dòng trong `khung/boi-canh.js`); nhân vật là người que 2D đặt trong cảnh 3D (xoay camera không thấy mặt sau của nhân vật); không có lip-sync thật (miệng mở theo hành động nói).

## Giấy phép các thành phần
Three.js (MIT, `khung/three.module.js`), phông Be Vietnam Pro (SIL OFL 1.1, `khung/font/OFL.txt`). Mã trong bộ này do người làm bộ viết cho mục đích dạy làm video bằng code.

## Thay đổi
- **Bản 1.3.1 (08/12/2026):** sửa lỗi kiểu đầu to vẽ thêm một vòng thứ hai bên trong viền đầu. Viền đầu trước đây vẽ theo đường của lớp bóng mặt nên nhân vật đầu to có một vòng viền dày cộng một vòng nữa lệch vào trong; nay viền vẽ theo đúng hình tròn của đầu, lớp bóng mặt vẫn còn. Kịch bản và mọi thứ khác không đổi; kiểu người que trắng cũ (`que-trang`) không bị ảnh hưởng.
- **Bản 1.3 (07/12/2026):** hình và kịch bản y như bản 1.1. Ba chỗ sửa sau lần chạy thật trên Windows 11: (1) nâng cấp từ bản 1.1 và 1.2 trên Windows chạy được như trên Mac, không cần đặt `NGUOI_QUE_THAY=1` (trước đó bộ cài dừng mã 3 dù skill chưa sửa tay, vì dấu vân tay thư mục tính theo thứ tự khác nhau ở Windows và Mac; nay sắp theo đường dẫn dạng chữ POSIX); (2) lần dựng đầu sau khi mở Chrome mới có thể mở đầu bằng vài khung đen mà vẫn báo XONG: nay máy khởi động nóng (vẽ vài khung bỏ đi trước khung 0, chờ ngữ cảnh WebGL sẵn sàng), kiểm từng khung chụp, chụp lại khung đen/trống, hoặc ảnh chụp báo lỗi (tối đa 4 lần) và nếu vẫn hỏng thì báo LỖI, thoát mã 2, không xuất video; khi Chrome mất ngữ cảnh WebGL (GPU bận hoặc vừa reset, thấy trên máy Windows thử) thì máy bỏ khung đang vẽ, nghỉ 6 đến 30 giây, mở lại trình duyệt và vẽ tiếp, khung đã chụp được giữ, tối đa 8 lần rồi báo LỖI (trước đây hình vẽ sau lúc mất có thể tối hơn mà vẫn báo XONG); (3) dòng "Thời gian" của bộ cài tính cả bước chép skill. Dựng cùng đầu vào vẫn ra đúng cùng một tệp MP4 trên Mac (đo: ba lần dựng cùng md5); trên Windows có GPU các lần dựng giống nhau bằng mắt nhưng không chắc từng byte.
- Bản 1.2: bộ cài PowerShell trả mã thoát qua `$LASTEXITCODE` khi chạy `irm | iex`, ghi đúng Windows 11; biết nâng cấp từ bản 1.1.
- Bản 1.1: nhân vật đầu to viền đậm, 11 biểu cảm, áo màu có chi tiết, bối cảnh nhiều vật nhỏ, ánh sáng ấm-lạnh, bóng đổ.
