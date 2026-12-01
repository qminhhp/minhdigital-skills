# Bộ skill dựng video v3 (Antigravity và Claude Code)

> Cài từ kho GitHub `qminhhp/minhdigital-skills`: `git clone https://github.com/qminhhp/minhdigital-skills.git` rồi `python3 minhdigital-skills/bo-video-v3-vi/cai-dat.py --chi claude`. Đoạn dưới mô tả cách cài bằng một dòng từ trang minhdigital.com; cả hai cách cho cùng kết quả.

Bộ skill này giúp người mới làm **4 loại video**, mỗi loại ra cả **khổ dọc 9:16** và **khổ ngang 16:9**:

1. Clip chạy bộ: thẻ chữ vàng + nhạc trên cảnh chạy.
2. Video nội thất có giọng đọc: cảnh sản phẩm + lời + phụ đề.
3. Nội thất có người dẫn ảo: như loại 2, thêm 3 đoạn ngắn người dẫn làm trên Google Flow.
4. Người dẫn ảo tự động: một câu chủ đề, máy làm hết (dừng một lần để bạn tạo clip trên Flow).

Cách làm để **tiết kiệm hạn mức** của gói miễn phí: **script làm phần nặng** (cắt, ghép, vẽ chữ, trộn nhạc, đo âm lượng -14 LUFS), AI chỉ nhìn vài tấm lưới ảnh thưa và điền một tệp kế hoạch nhỏ. Chạy được trên Mac và Windows. Dùng với Antigravity, Claude Code hoặc Codex.

## Cài đặt (một dòng)

Cần Python 3.10 trở lên và ffmpeg (xem mục "Máy cần có" bên dưới). Dán đúng một dòng vào Terminal (Mac) hoặc PowerShell (Windows). Bạn nên đọc dòng lệnh trước khi chạy: nó tải file zip về thư mục Downloads, giải nén, rồi chạy bộ cài. Bộ cài **không cài gì toàn máy**.

**Chỉ cho Antigravity** (khuyên dùng nếu bạn chỉ dùng Antigravity):

Mac:
```
cd ~/Downloads && curl -fsSLO https://minhdigital.com/wp-content/uploads/qua/le/dung-video-antigravity-v5.zip && unzip -oq dung-video-antigravity-v5.zip && python3 dung-video-antigravity/cai-dat.py --chi antigravity
```
Windows (PowerShell):
```
cd $HOME\Downloads; iwr https://minhdigital.com/wp-content/uploads/qua/le/dung-video-antigravity-v5.zip -OutFile dung-video-antigravity-v5.zip; Expand-Archive -Force dung-video-antigravity-v5.zip .; py -3 dung-video-antigravity\cai-dat.py --chi antigravity
```

Muốn cài cho mọi trợ lý tìm thấy trên máy (Antigravity, Claude Code, Codex): bỏ phần `--chi antigravity`. Chỉ Claude Code: `--chi claude`. Chỉ Codex: `--chi codex`.

**Bộ cài không bao giờ đè skill cùng tên.** Nếu thấy skill cùng tên đã có, nó dừng lại, không chép gì, liệt kê chỗ trùng và hỏi bạn: thay bằng bản mới (chạy lại thêm `--thay`), chỉ cài cho một trợ lý (`--chi ...`), hay chép sang thư mục khác (`--dich THƯ-MỤC`). Tên skill v3 khác tên bộ cũ nên thường không trùng.

Các tuỳ chọn khác: `--nha THƯ-MỤC` (nơi đặt môi trường Python riêng và font, mặc định `~/.edit-ai`; nếu đổi, đặt biến môi trường `EDIT_AI_HOME` cho khớp), `--chi-chep` (chỉ chép skill), `--chi-kiem` (chỉ kiểm máy), `--cai-ffmpeg` (Windows: tải ffmpeg riêng cho tài khoản của bạn).

Cài xong, **mở lại ứng dụng**, rồi nói với AI: "Dùng skill dung-video-antigravity để giúp tôi bắt đầu".

## Máy cần có
- Python 3.10+ (Windows: tick "Add Python to PATH" khi cài; dùng `python` hoặc `py -3`; Mac dùng `python3`).
- ffmpeg (Mac: `brew install ffmpeg`; Windows: `python cai-dat.py --cai-ffmpeg`).
- Bộ cài tự tạo môi trường Python riêng và cài Pillow (thư viện vẽ chữ). Mặt người trong cảnh được máy tránh chữ nếu cài thêm OpenCV (tuỳ chọn): `pip install opencv-python-headless` trong môi trường riêng; không có thì chữ đặt ở vị trí cố định.

## Các skill trong bộ

| Skill | Việc |
|---|---|
| `dung-video-antigravity` | Điểm bắt đầu: hỏi bạn muốn loại nào, đưa đường đi từng bước |
| `quan-ly-clip` | Quét clip/ảnh, đặt tên trung tính (bản sao), lập sổ, bản xem nhẹ |
| `doc-clip-tiet-kiem` | Script loại đoạn tối/rung/trùng, lưới ảnh thưa; AI chỉ điền mô tả |
| `dung-video-the-chu` | Loại 1: thẻ chữ + nhạc, chủ đề bất kỳ |
| `dung-video-long-tieng` | Loại 2: giọng đọc + cảnh theo câu + phụ đề |
| `dung-video-kol-ao` | Loại 3: câu lệnh Flow + ghép người dẫn 2 / 1,5 / 2 giây |
| `dung-video-kol-tu-dong` | Loại 4: từ một câu chủ đề; chế độ 0 đồng ảnh chuyển động |
| `soat-chu-tren-hinh` | Soát chữ và luật nội dung |
| `soat-video-thanh-pham` | Soát bằng số đo của máy + lưới ảnh |
| `sua-video-mot-vong` | Sửa đúng thẻ lỗi, một vòng, ghi luật của bạn |

Luồng chung: quản lý clip → đọc clip tiết kiệm → một skill dựng → soát video → (chưa đạt thì) sửa một vòng. **Mỗi bước một cuộc trò chuyện mới**: trạng thái nằm trong tệp của dự án nên không mất gì, và hạn mức tốn ít hơn.

## Thư mục dự án

```
<dự-án>/
  clip-goc/        clip, ảnh của bạn (file thật, không phải đường dẫn tắt)
  source/          bản sao tên chuẩn clip-01, clip-02... (bản gốc không bị đụng)
  xem-nhe/         bản xem nhẹ
  phan-tich/       số đo, mô tả, lưới ảnh
  nhac/            nhạc bạn có quyền dùng (bộ skill không kèm nhạc)
  giong/           giọng đọc cau-01.wav... (hoặc bản thu của bạn)
  kol/             clip người dẫn tạo trên Flow, câu lệnh Flow, ảnh kiểm
  ke-hoach/        tệp kế hoạch JSON
  xuat/            video thành phẩm (-9x16.mp4 và -16x9.mp4)
  soat/            kết quả soát
  luat-cua-toi.md  luật của bạn, ghi theo ngày
```

## Nói thật về giới hạn

- **Antigravity bản miễn phí có hạn mức theo tuần**, Google không công bố con số, và hạn mức tính theo lượng việc AI làm. Bộ skill được thiết kế để AI làm ít (xem phần trên) nhưng **chưa có số đo cho gói miễn phí**: các lần thử chạy trên gói Google AI Pro.
- **Clip người dẫn (loại 3, 4) làm bằng Google Flow, bạn tự bấm.** Bản miễn phí khoảng 50 credit/ngày (khoảng 5 clip), ở Việt Nam có hình mờ. Không cho phần mềm hay AI tự bấm Flow thay bạn. Có chế độ 0 đồng dùng ảnh chuyển động (không phải người nói thật).
- **Giọng đọc** (ba cách, theo thứ tự): (1) **tự thu** bằng điện thoại, thật nhất; (2) **OmniVoice**: giọng của chính bạn tạo trên máy từ một đoạn mẫu 10-20 giây, miễn phí, không gửi dữ liệu đi đâu, lần đầu tải khoảng 7 GB, không cần card đồ hoạ, máy chỉ có CPU thì chậm; (3) **Gemini** trong Google AI Studio, chỉ miễn phí khi dự án của khoá KHÔNG gắn tài khoản thanh toán (gắn là bị tính tiền từ lần đầu), khoảng 10 lượt mỗi ngày mỗi model, Google có thể dùng chữ bạn gửi để cải thiện sản phẩm, đừng đưa nội dung riêng tư. Giọng có sẵn của máy tính đã bỏ từ 01/12/2026.
- **Hỏi quyền**: Antigravity sẽ hiện hộp xin quyền khi chạy lệnh. Bấm "Allow this time". Bộ skill không bảo bạn tắt hỏi quyền và không dùng cờ bỏ qua quyền.
- Bộ skill không kèm nhạc và không kèm clip. Chỉ dùng clip, ảnh, nhạc bạn có quyền dùng.
- Dữ liệu giá và giới hạn của Google đọc ngày 30/11/2026, có thể đổi.

## Thay đổi

**Bản 5 (01/12/2026): sửa ba lỗi lặp lại thấy trong các lần chạy thật, máy soát cũng bắt được ba lỗi này.**
- **Dấu `*` thừa trên chữ in lên hình** (ví dụ "RUN SLOWLY*,"): nguyên nhân là dấu đóng `*` đứng sát dấu câu (`*slowly*,`) bị máy vẽ chữ coi là một phần của từ. Nay chữ được tách bằng bộ đọc ký hiệu riêng, mọi markdown AI hay để lọt vào (`**đậm**`, `_nghiêng_`, `` `mã` ``, `#`, gạch đầu dòng, dấu `*` lẻ) được làm sạch ở mọi chữ in và lời đọc; kế hoạch có ký hiệu thừa thì máy báo CHÚ Ý. Soát video thêm mục **C5**: kiểm chữ máy THẬT SỰ vẽ lên hình (video dựng bằng bản cũ thì kiểm bằng luật vẽ cũ và báo lỗi).
- **Clip lạc chủ đề** (clip chạy bộ lọt vào video sofa vì chung thư mục `source/`): clip có **bộ** (tiền tố tên hoặc thư mục con của `clip-goc/`, cột `bo` trong sổ), mỗi video khai `"bo"` trong kế hoạch, máy từ chối clip ngoài bộ (cho phép bằng `"cho-phep-ngoai-bo": true`). Lệnh `draft` có `--bo` và không tự trộn nhiều bộ. Soát video mục **C7**.
- **Cảnh lặp** (cùng đoạn clip dùng hai lần, kể cả cách nhau chưa tới 2 giây trong clip gốc: quay chậm trông y hệt): kiểm kế hoạch và `draft` giữ cách tối thiểu 2 giây giữa hai lần dùng một clip; hết đoạn chưa dùng thì báo lỗi thay vì lặp ngầm (cho phép bằng `"cho-phep-lap": true`). Soát video mục **C8** (theo dữ liệu cảnh) và **C9** (so hình thật, bắt cả trường hợp hai file khác tên chứa cùng cảnh).
- **Chữ trắng đè nền trắng khó đọc**: máy đo độ sáng phía sau từng đoạn chữ, nền sáng thì tự vẽ dải nền tối bo góc sau chữ. Soát video mục **C6** đo tương phản (từ 3:1) trên video thành phẩm.
- Soát video nay có 18 mục (trước đây 13).

## Luật nội dung của video mẫu
Không tên công ty, khách, nhân viên; không logo. Video nội thất: không nói giá, %, "miễn phí", trả góp, phong thuỷ, đồ thờ (bật bằng `"luat": ["noi-that"]`). Người dẫn ảo: không chỉ tay vào máy quay, mặc kín, không chữ "AI" trên hình. Bạn có thể thêm luật riêng vào `luat-noi-dung.txt`.

## Giấy phép
Xem `GIAY-PHEP.txt`: dùng thoải mái, không được bán lại. Font Be Vietnam Pro theo giấy phép OFL (`font/OFL.txt`).
