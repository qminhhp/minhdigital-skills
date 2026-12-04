---
name: dung-video-antigravity
description: Điểm bắt đầu của bộ skill dựng video bằng Antigravity (dùng được cả với Claude Code): làm 4 loại video mẫu (clip chạy bộ, nội thất có giọng đọc, nội thất có người dẫn ảo, người dẫn ảo tự động), ra cả khổ dọc 9:16 và ngang 16:9. Dùng khi người dùng nói "dựng video", "bắt đầu", "làm video bằng Antigravity", "cài bộ skill dựng video", "tôi mới dùng, chỉ tôi làm video", hoặc chưa biết nên dùng skill nào trong bộ.
---

# Dựng video bằng Antigravity: bắt đầu từ đây

Bộ skill này làm một việc: biến clip/ảnh của bạn thành video có chữ, giọng đọc, nhạc, xuất cả khổ dọc 9:16 và khổ ngang 16:9. **Script làm phần nặng** (cắt, ghép, vẽ chữ, trộn nhạc, đo âm lượng). **AI chỉ làm phần nhẹ**: nhìn vài tấm lưới ảnh thưa và điền một tệp kế hoạch nhỏ. Thiết kế như vậy để tiết kiệm hạn mức của gói miễn phí.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này; **`<DA>`** = thư mục dự án (thư mục người dùng đang mở trong ứng dụng). `<PY>` = Python riêng của bộ skill: Mac `~/.edit-ai/venv/bin/python`, Windows `~\.edit-ai\venv\Scripts\python.exe` (gõ đúng như vậy, không để trong dấu ngoặc kép; máy cài kiểu cũ chưa có thư mục này thì dùng `python3` trên Mac, `python` trên Windows). Đừng dùng `python3` có sẵn của Mac: nó là bản 3.9, quá cũ. Mỗi lệnh là MỘT lệnh, chạy xong mới chạy lệnh kế tiếp.

**Đường dẫn `<S>` phải đúng nguyên văn**, lấy từ dòng đường dẫn của skill trong danh sách skill, không rút gọn, không đoán. Trước lệnh đầu tiên chạy `ls "<S>/scripts"` (Windows: `dir "<S>\scripts"`); không thấy script thì dừng và lấy lại đường dẫn đúng.

## Quyền chạy lệnh: hỏi bình thường, đừng bảo người dùng tắt

Ứng dụng sẽ hiện hộp xin quyền ("Allow ...?") khi chạy lệnh. Đó là cái phanh an toàn của người dùng. Luật cho bạn:

- **Cứ chạy lệnh bình thường và chờ người dùng bấm cho phép** ("Yes, allow this time" / cho phép lần này). Đừng chọn dòng "cho phép mãi mãi ở mọi dự án".
- **KHÔNG bảo người dùng tắt hỏi quyền**, bật chế độ Turbo/Auto, hay đổi cài đặt quyền cho nhanh. **KHÔNG dùng cờ bỏ qua quyền** của bất kỳ công cụ AI nào (ví dụ `--dangerously-skip-permissions`).
- Mỗi lệnh chỉ làm một việc, dùng đường dẫn đầy đủ trong thư mục dự án; nhờ vậy hộp hỏi ngắn, dễ đọc, và cả một video chỉ cần khoảng 10 lệnh.
- Lệnh bị từ chối: nói cho người dùng biết lệnh định làm gì, rồi hỏi. Đừng thử đường vòng.
- Hộp hiện đường dẫn ngoài thư mục dự án, hoặc có `rm`, `sudo`: giải thích rõ và khuyên người dùng chọn "No".

## Tiết kiệm hạn mức (bản miễn phí tính theo lượng việc AI làm)

- **Không nghiên cứu.** Không tải video về xem, không tìm tài liệu trên mạng, không đọc file ngoài danh sách của skill này.
- **Không tự mở clip.** Chỉ mở các tấm lưới ảnh do script tạo (`phan-tich/luoi-*.jpg`, `soat/.../luoi-*.jpg`, `kol/kiem-*.jpg`). Mỗi tấm chỉ mở một lần.
- **Chỉ viết cái script yêu cầu**: một tệp chữ ngắn hoặc một tệp kế hoạch nhỏ. Chép mẫu trong `vi-du/` rồi sửa, đừng viết từ trắng.
- **Mỗi bước một cuộc trò chuyện mới**; xong bước thì nhắc người dùng mở cuộc mới.
- Chọn mức suy nghĩ thấp ("Low") cho việc điền kế hoạch nếu ứng dụng cho chọn.
- **Sửa tối đa một vòng.** Thấy mình tự thử lệnh quá ba lần: dừng, đọc lỗi cuối, sửa đúng một dòng, chạy một lần.

## Bước 0: hỏi người dùng đúng một lần (hỏi cả ba câu trong một tin)

1. Làm loại video nào?
   - **1. Clip chạy bộ**: thẻ chữ + nhạc trên cảnh chạy (skill `dung-video-the-chu`).
   - **2. Video nội thất có giọng đọc**: cảnh sản phẩm + lời đọc + phụ đề (skill `dung-video-long-tieng`).
   - **3. Nội thất có người dẫn ảo**: như loại 2, thêm 3 đoạn ngắn người dẫn làm bằng Google Flow (skill `dung-video-kol-ao`).
   - **4. Người dẫn ảo tự động**: chỉ đưa một câu chủ đề (skill `dung-video-kol-tu-dong`).
2. Ra khổ nào? **dọc 9:16** (TikTok, Reels, Shorts), **ngang 16:9** (YouTube) hay **cả hai** (mặc định, một lần dựng ra cả hai).
3. Giọng đọc (loại 2, 3, 4): **tự thu** bằng điện thoại (thật nhất, khuyên dùng); **giọng của chính bạn tạo trên Google Colab** (miễn phí, dễ nhất cho người mới: chỉ cần một đoạn mẫu 10-20 giây và tài khoản Gmail, máy GPU của Google làm, không tải gì nặng về máy); **đã có sẵn file giọng** `cau-01.wav`... (ví dụ làm bằng sổ tay Colab trên trình duyệt); **OmniVoice ngay trên máy** (không gửi dữ liệu đi đâu, lần đầu tải khoảng 7 GB, máy chỉ có CPU thì chậm); hay **Gemini** (chỉ khi đã có khoá Google AI Studio của dự án không gắn thanh toán; khoảng 10 lượt mỗi ngày, Google có thể dùng chữ bạn gửi để cải thiện sản phẩm)?

Nói thật với người dùng ngay từ đầu: loại 3 và 4 cần clip nhân vật do **họ tự tạo trên Google Flow**. Bản miễn phí của Flow cho khoảng 50 credit mỗi ngày (khoảng 5 clip), ở Việt Nam clip có hình mờ nhỏ, cả gói Pro cũng vậy (trợ giúp Flow chỉ ghi gói Ultra 20x là không bị gắn). Bộ skill KHÔNG tự bấm Flow thay họ. Không muốn dùng Flow thì loại 4 có chế độ 0 đồng: ảnh nhân vật có chuyển động chậm.

## Bước 1: khởi tạo dự án

```
<PY> "<S>/scripts/khoi-tao.py" --du-an "<DA>"
```
Lệnh tạo các thư mục (`clip-goc`, `nhac`, `giong`, `kol`, `ke-hoach`, `xuat`...) và kiểm máy: Python 3.10+, ffmpeg, Pillow, font. Thiếu gì thì bảo người dùng dán lại dòng cài một dòng (README.md, mục Cài đặt) vào Terminal (Mac) hoặc PowerShell (Windows): nó tự lấy Python và ffmpeg riêng vào `~/.edit-ai`, không cần quyền quản trị. **Đừng tự cài thứ gì toàn máy** (không `brew`, không `winget`, không `sudo`).

Bảo người dùng chép vào đúng chỗ (file thật nằm trong thư mục dự án, không phải đường dẫn tắt trỏ ra ổ ngoài):
- clip hoặc ảnh của họ vào `clip-goc/`;
- một bản nhạc họ có quyền dùng vào `nhac/` (bộ skill không kèm nhạc);
- loại 2, 3, 4: bản thu giọng vào `giong/` nếu họ chọn tự thu.

## Bước 2: đường đi theo loại video (MỖI DÒNG LÀ MỘT CUỘC TRÒ CHUYỆN MỚI)

| Loại | Các skill, theo thứ tự |
|---|---|
| 1 Chạy bộ | `quan-ly-clip` → `doc-clip-tiet-kiem` → `dung-video-the-chu` → `soat-video-thanh-pham` |
| 2 Nội thất có giọng đọc | `quan-ly-clip` → `doc-clip-tiet-kiem` → `dung-video-long-tieng` → `soat-video-thanh-pham` |
| 3 Nội thất + người dẫn ảo | `quan-ly-clip` → `doc-clip-tiet-kiem` → `dung-video-kol-ao` (dừng chờ clip Flow) → `soat-video-thanh-pham` |
| 4 Người dẫn ảo tự động | (`quan-ly-clip` + `doc-clip-tiet-kiem` nếu có cảnh phụ) → `dung-video-kol-tu-dong` (dừng MỘT lần chờ clip Flow) → `soat-video-thanh-pham` |
| Sau khi soát, còn lỗi | `sua-video-mot-vong` (chỉ MỘT vòng) |

`soat-chu-tren-hinh` chạy tự động trong lúc dựng; gọi riêng khi người dùng muốn soát chữ trước.

Vì sao mỗi bước một cuộc trò chuyện mới: cuộc trò chuyện dài làm mỗi lượt nặng hơn và hết hạn mức nhanh hơn. Trạng thái nằm trong các tệp của dự án, không nằm trong cuộc trò chuyện, nên mở cuộc mới không mất gì. Cuối mỗi skill, nhắc người dùng mở cuộc trò chuyện mới và dán câu mở đầu cho bước sau.

Câu dán mẫu cho từng bước (thay phần trong ngoặc vuông):
- Quản lý clip: "Tôi vừa chép clip vào thư mục clip-goc của dự án này. Dùng skill quan-ly-clip: đặt tên, lập sổ, làm bản xem nhẹ. Không đẩy lên đâu cả."
- Đọc clip tiết kiệm: "Dùng skill doc-clip-tiet-kiem cho dự án này. Xong thì dừng và báo tôi có bao nhiêu đoạn dùng được."
- Chạy bộ: "Dùng skill dung-video-the-chu dựng video 15 giây chủ đề [chủ đề], nhạc trong thư mục nhac. Dựng xong dừng, chưa soát."
- Nội thất có giọng: "Dùng skill dung-video-long-tieng dựng video 30 giây giới thiệu [sản phẩm] từ clip trong clip-goc. 7 câu: chất liệu, cảm giác khi dùng, hợp phòng nào. Không nói giá, không khuyến mãi. Xuất cả dọc và ngang."
- Người dẫn ảo: "Dùng skill dung-video-kol-ao viết 3 câu lệnh Flow cho nhân vật [mô tả]. Ghi ra kol/ rồi dừng chờ tôi tải clip về."
- Tự động: "Chủ đề: [chủ đề]. Dùng skill dung-video-kol-tu-dong làm trọn. Chỉ dừng một lần để tôi tạo clip trên Flow. Khi tôi nói 'đã tải' thì ghép và xuất cả hai khổ."
- Soát: "Dùng skill soat-video-thanh-pham soát video [tên]. Báo kết quả, chưa sửa gì."

## Luật nội dung của video mẫu (người dùng có thể đổi, nhưng hãy hỏi trước khi bỏ)

- Không tên công ty, khách hàng, nhân viên; không logo, biển hiệu, số điện thoại, email, biển số xe, mã sản phẩm hiện trên hình hay trong tên tệp.
- Video nội thất: không nói giá, phần trăm, "miễn phí", trả góp, phong thuỷ, đồ thờ. Thêm `"luat": ["noi-that"]` vào kế hoạch (hoặc `--luat noi-that` khi tạo nháp) thì máy chặn các từ này.
- Người dẫn ảo: không bao giờ chỉ tay vào máy quay (cử chỉ xoè tay), mặc kín, không chữ "AI" trên hình, không nói trong clip (giọng đọc được ghép sau).
- Không đưa mặt người thật khi chưa được phép; không dùng clip, ảnh, nhạc không có quyền dùng.

## Khi AI tự thử lệnh quá ba lần cùng một lỗi

Dừng ngay và làm đúng câu này: "Đọc lỗi cuối cùng, sửa đúng dòng đó trong tệp kế hoạch, chạy kiểm một lần. Không thử cách khác." Mã thoát 2 của mọi script nghĩa là **kế hoạch sai**: sửa tệp kế hoạch theo từng dòng lỗi, **không sửa script**.

## Dừng và hỏi người dùng khi

- Máy thiếu Python, ffmpeg hoặc Pillow.
- Người dùng chưa nói loại video, khổ, hoặc cách lấy giọng đọc.
- Clip có mặt người lạ, biển số, tem giá, logo, màn hình hiện thông tin cá nhân.
- Họ muốn "tắt hỏi quyền" cho nhanh: không làm, giải thích như mục Quyền chạy lệnh.
