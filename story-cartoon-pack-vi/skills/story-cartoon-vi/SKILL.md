---
name: story-cartoon-vi
description: Làm video hoạt hình kể chuyện dọc 9:16 (hoặc ngang 16:9) từ ẢNH (tạo bằng ChatGPT) cộng chuyển động bằng code, giọng đọc, phụ đề khớp từng từ và nhạc nền của bạn, dựng ngay trên máy (Mac hoặc Windows), không tốn credit. AI hỏi ý tưởng, viết kịch bản cảnh, in câu lệnh ảnh để bạn dán vào ChatGPT, kiểm hình mờ ở bốn góc ảnh (chỉ báo), tạo giọng, rồi máy dựng MP4 1080x1920 30 fps, -14 LUFS. Dùng khi người dùng nói "làm hoạt hình kể chuyện từ ảnh", "làm video truyện cho bé", "biến ảnh ChatGPT thành video có giọng", "video kể chuyện nhân vật hoạt hình".
---

# Làm hoạt hình kể chuyện từ ảnh

Bạn (AI) làm cả quy trình: hỏi ý tưởng → viết kịch bản cảnh → **in câu lệnh ảnh** để người dùng dán vào ChatGPT → người dùng thả ảnh vào `anh/` → **kiểm hình mờ** → giọng → (tách lớp nhân vật nếu cần) → nhạc → dựng → **tự xem lưới ảnh** và chấm → giao MP4. Phần nặng (mốc từng từ, phụ đề, chuyển động, trộn nhạc, ghép video) do script làm. Video ra khổ **1080x1920, 30 fps, -14 LUFS**, vẽ bằng Chrome thật + ffmpeg trên máy người dùng: **không tốn credit, không gửi gì ra ngoài** (trừ khi người dùng tự chọn giọng Gemini). Việc tạo ảnh (ChatGPT) do người dùng làm ở trình duyệt của họ; skill này KHÔNG tự tạo ảnh.

Quy ước: `<S>` = thư mục chứa SKILL.md này. `<DA>` = thư mục dự án của người dùng (nơi đặt `kich-ban.json`, `anh/`, `giong/`, `nhac/`, `xuat/`; tạo mới nếu chưa có). `<PY>` = Python có Pillow, numpy, Playwright: Mac `~/.story-cartoon/venv/bin/python`, Windows `%USERPROFILE%\.story-cartoon\venv\Scripts\python.exe`; chưa có venv thì dùng `python3` (Mac) hoặc `py -3` (Windows). Chạy mọi lệnh từ `<DA>`. Mỗi bước script tự in thời gian.

## Luật cứng
1. **Mỗi lúc chỉ một lệnh dựng**, mỗi lệnh dùng đúng MỘT ffmpeg (script có khoá, đừng tìm cách lách; không nối hai ffmpeg qua ống).
2. **Hình mờ chỉ BÁO.** Không xoá, không che, không cắt, không "làm sạch" hình mờ của bất kỳ công cụ nào. Ảnh có hình mờ: nói cho người dùng biết và đề nghị tạo lại bằng công cụ khác.
3. **Không mở Chrome có giao diện, không cài gì vào máy** khi người dùng chưa đồng ý. Thiếu gì thì chạy `check.py` và đọc nguyên văn cách cài cho người dùng. Không cài skill vào thư mục skill của app thay người dùng.
4. **Lệnh dài có hạn cứng** (render `--han-khung`, mặc định 1800 s); vòng chờ của bạn phải có hạn và đếm lần.
5. **Giấy phép là chuyện thật**: giọng OmniVoice cấm thương mại; nhạc phải theo điều kiện của bài trong thư viện âm thanh YouTube; ảnh theo điều khoản công cụ tạo ảnh. Máy không đoán giấy phép thay người dùng: chỗ chưa chắc thì ghi "bạn tự đọc điều khoản".
6. **Chỉ viết điều chắc chắn** trong truyện/giải thích (nhất là sức khoẻ, tiền): không bịa số liệu. Người dùng đọc lại lời trước khi tạo giọng.
7. Tự xem ảnh (công cụ đọc ảnh) trước khi giao; không giao video chưa xem.

## Các bước

### 0. Kiểm máy (một lần)
```
<PY> "<S>/scripts/check.py"
```
Thiếu gì (Python, Pillow/numpy/Playwright, ffmpeg, Chrome hoặc Edge) thì máy in dòng THIẾU kèm cách cài; đọc cho người dùng và chờ họ cài. whisper.cpp (phụ đề khớp từng từ), OmniVoice, rembg, khoá Gemini là tuỳ chọn. `<PY> "<S>/scripts/render.py" --liet-ke` in các kiểu chuyển động, hạt, chuyển cảnh.

### 1. Hỏi ý tưởng (đủ 6 điều, đừng hỏi thừa)
- Chủ đề và **một thông điệp** truyện muốn để lại.
- Độ dài (mặc định 45-60 giây, 6-10 cảnh), ngôn ngữ lời đọc (vi hoặc en).
- **Nhân vật chính**: loài/người, màu, mắt, tai, phụ kiện... (phần KHÔNG đổi giữa các cảnh).
- Phong cách ảnh (mặc định: hoạt hình 3D dễ thương, ánh sáng ấm).
- **Kênh có kiếm tiền (bật kiếm tiền, nhận tài trợ, bán hàng) không?** Quyết định cách lấy giọng.
- Cách lấy giọng: tự thu / OmniVoice / Gemini (xem mục "Giọng").

### 2. Viết kịch bản → `<DA>/kich-ban.json`
Mẫu: `<S>/vi-du/ngua-van.json`. Mỗi cảnh một câu hoặc hai câu ngắn (8-22 từ), văn nói, một ý; **cảnh đầu là hook**; kết bằng câu hỏi hoặc lời nhắn. Số viết bằng chữ trong `cau`. `*từ khoá*` trong `phu_de` tô vàng; `_` nối âm tiết không được tách; `|` ép ngắt cụm.
Ngoài lời, kịch bản có:
- `nhan_vat`: đoạn mô tả nhân vật bằng **tiếng Anh**, cụ thể (chỉ phần không đổi giữa các cảnh; chuyện đổi theo cảnh như màu lông ghi ở `mo_ta_anh` của cảnh đó).
- `phong_cach`: một câu phong cách ảnh (tiếng Anh).
- `nguon_anh`: `"chatgpt"` (hoặc `"flow"`, `"gemini"`) để bảng giấy phép ghi đúng.
- `khung`: `"doc"` (mặc định, 9:16, 1080x1920: TikTok, Shorts, Reels) hoặc `"ngang"` (16:9, 1920x1080: YouTube thường). Hỏi người dùng đăng ở đâu. Khung ngang thì `prompts.py` in câu lệnh ảnh khổ 16:9 và ảnh phải khổ ngang (ảnh dọc sẽ bị cắt mất phần lớn). Khung ngang MỚI thử với ảnh cắt từ ảnh dọc (không phải ảnh 16:9 thật): nói thật với người dùng, xem lưới ảnh kỹ hơn bình thường.
- Mỗi cảnh: `mo_ta_anh` (tiếng Anh: ở đâu, nhân vật làm gì, ánh sáng), `chuyen_dong` (chọn ĐỔI kiểu giữa các cảnh liền nhau), `hat` (`lap_lanh` cho cảnh phép màu, `bui` cho cảnh đồng nội, `bong_mo`, `khong`), `tieu_diem` `[x,y]` (0-1: điểm máy quay hướng tới, thường là mặt nhân vật, vd `[0.5,0.38]`).
- `tieu_de` (chữ to 6 giây đầu, `*nhấn*`), `sua_phat_am` (vd `{"Zô": "Dô"}`: chỉ đổi chữ ĐƯA CHO MÁY ĐỌC, phụ đề vẫn hiện "Zô"), `nhac` (xem bước 8), `chuyen_canh` (`mo` mờ chồng | `truot` | `cat`).

### 3. DỪNG: người dùng đọc lại lời
Nói rõ "AI có thể bịa số liệu, bạn đọc từng câu". Chỉ đi tiếp khi họ đồng ý.

### 4. In câu lệnh ảnh để người dùng dán vào ChatGPT
```
<PY> "<S>/scripts/prompts.py" kich-ban.json
```
In từng câu lệnh (đoạn mô tả nhân vật lặp NGUYÊN VĂN ở đầu mọi câu; từ cảnh 2 có dòng "đính ảnh cảnh 1 làm tham chiếu") và bảng nhất quán nhân vật, ghi `anh-prompt.txt`. Đưa cho người dùng, bảo họ dán TỪNG câu vào ChatGPT (một cuộc trò chuyện cho cả bộ, đính ảnh cảnh 1 từ cảnh 2), tải ảnh về `anh/` theo thứ tự cảnh (tên bất kỳ). **Nói rõ**: ảnh ChatGPT không có hình mờ (đo 06/12/2026); ảnh Google Flow và Gemini ở Việt Nam có sao 4 cánh ở góc dưới phải, không gỡ được (trừ gói Ultra 20x). Khuyên dùng ChatGPT.

### 5. Người dùng thả ảnh vào `anh/` → kiểm
```
<PY> "<S>/scripts/prep.py" kich-ban.json
<PY> "<S>/scripts/watermark.py" anh --goc tam/goc.jpg
```
`prep.py` báo bằng lời thường: thiếu ảnh/giọng, ảnh lệch tỉ lệ khung (9:16, hoặc 16:9 khi `"khung": "ngang"`; sẽ bị cắt), ảnh nhỏ hơn khung (phải phóng). `watermark.py` nhận ra sao 4 cánh của Google và **chỉ báo**; nó KHÔNG nhận ra hình mờ dạng chữ/logo khác, nên **luôn mở `tam/goc.jpg` bằng công cụ đọc ảnh và tự nhìn bốn góc từng ảnh**. Có hình mờ: báo người dùng, KHÔNG xoá/che/cắt, đề nghị tạo lại ảnh bằng ChatGPT.

### 6. Giọng (một lệnh theo cách đã chọn)
```
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do own --ra giong
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do omnivoice --ra giong --mau giong/mau/mau.wav --mau-loi "chữ đã nói trong mẫu"
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do gemini --ra giong
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do none        # không giọng
```
Ra `giong/cau-01.wav`... (48 kHz, mỗi cảnh một tệp) và `giong/so.json`. Bảo người dùng **nghe thử bằng tai**; câu nào chưa ưng thì xoá tệp đó (hoặc `--chi 3,7`) rồi chạy lại. Có whisper.cpp thì máy tự nghe lại và báo câu nào lệch chữ (như 94% đúng ở bản thử): sửa chữ đưa cho máy đọc bằng `sua_phat_am` hoặc đổi từ khó. Giọng đã có sẵn từ nơi khác (mp3 ElevenLabs...): đặt `cau-NN.mp3` vào `giong/` rồi chạy `--che-do own --nguon-giong other` để máy chuẩn hoá và ghi đúng nguồn.

### 7. (Tuỳ chọn) Tách lớp nhân vật để nhân vật nhún/thở theo giọng
```
<PY> "<S>/scripts/cutout.py" anh/a3.png --che-do key       # ảnh nhân vật trên nền trơn một màu
<PY> "<S>/scripts/cutout.py" anh/a3.png --che-do rembg     # cần rembg
```
Ra `anh/a3.lop.png`; render tự thấy. Nền lia chậm, nhân vật lia nhanh hơn và nhún/thở theo biên độ giọng. **Nói thật với người dùng**: đường khoá màu mới thử trên ảnh vẽ tổng hợp, rembg chưa thử; không có chớp mắt/cử động tay chân (ảnh tĩnh); nếu không cần thì bỏ qua, video vẫn có đủ chuyển động máy quay + hạt.

### 8. Nhạc
Người dùng tải nhạc từ **thư viện âm thanh của YouTube** (YouTube Studio → Thư viện âm thanh), thả vào `nhac/`; hỏi tên bài và điều kiện ghi nguồn rồi ghi vào `nhac/nguon.txt` (dòng đầu: tên bài, nghệ sĩ, dòng ghi nguồn để dán vào mô tả). Máy tự lặp/cắt cho vừa phim, vào ra dần, **tự hạ nhạc khi có giọng**. Chọn bài: `"nhac": {"tep": "nhac/ten.mp3", "to_nho": 1.0, "ha": 10}`; tắt: `"nhac": false`. Máy KHÔNG tạo nhạc AI và không có hiệu ứng âm thanh.

### 9. Xem thử vài khung (rẻ), RỒI mới dựng
```
<PY> "<S>/scripts/render.py" kich-ban.json --tam tam --thu 1,6,12,20,30
```
Ra `tam/preview-sheet.png`. **Đọc ảnh đó**: nhân vật có bị cắt mất đầu? chữ có đè mặt? tiêu đề đọc được? Sai thì sửa `tieu_diem`, `chuyen_dong`, `phu_de`.

### 10. Dựng
```
<PY> "<S>/scripts/render.py" kich-ban.json --tam tam --ra xuat/phim-1.mp4
```
Máy in thời gian từng bước, ghi `xuat/phim-1.mp4`, `phim-1.so-do.json`, `phim-1.giay-phep.txt`. Hết hạn giữa chừng: chạy lại **đúng lệnh cũ**, khung đã vẽ được giữ. `--tam` phải là ổ TRONG của máy (không ổ mạng).

### 11. Tự xem, soát, chấm
```
<PY> "<S>/scripts/sheet.py" xuat/phim-1.mp4 --ra xuat/luoi-phim-1.png                    # 1 khung / 2 giây
<PY> "<S>/scripts/sheet.py" xuat/phim-1.mp4 --ra xuat/luoi-hook.png --moi 0.5 --den 6    # soi 6 giây đầu
<PY> "<S>/scripts/qa.py" xuat/phim-1.mp4 --kb tam/kb.json                                # số đo: giật, nháy, âm lượng, vùng an toàn
```
Đọc cả hai ảnh. Chấm 0-10: **đẹp** (nhân vật đồng nhất, không méo), **chuyển động** (mượt, đổi kiểu giữa cảnh), **chữ đọc được trên điện thoại** (to, tương phản, nằm trên vùng giao diện TikTok/Shorts), **hook 3 giây đầu**, kèm điểm máy đo. **Dưới 8 thì sửa** rồi dựng lại; tối đa 3 vòng, ghi mỗi vòng đã sửa gì.

### 12. Giao
Báo: đường dẫn MP4, độ dài, **thời gian từng bước**, `lufs_final` (đạt -14 ±0,5), **credit đã tốn (0)**, bảng giấy phép từng thành phần (ảnh, giọng, nhạc: máy đã in và ghi `.giay-phep.txt`), dòng ghi nguồn nhạc để dán vào mô tả, việc chưa làm được. Nhắc: chưa đăng gì lên mạng. Dọn `tam/` khi xong (máy tự xoá khung).

## Giọng: 3 lựa chọn, nói thật giấy phép
| Cách | Chi phí | Giấy phép / điều kiện | Khi nào chọn |
|---|---|---|---|
| **1. Tự thu giọng mình** (`--che-do own`) | miễn phí | Giọng của bạn, không dính giấy phép ai, không gửi dữ liệu đi đâu | **Khuyên dùng, nhất là khi kênh kiếm tiền.** Thu bằng điện thoại: mỗi cảnh một tệp `cau-01.m4a`... hoặc một bản thu dài, nghỉ nửa giây giữa các câu |
| **2. OmniVoice** (`--che-do omnivoice`) | miễn phí, chạy trên máy hoặc Colab | Mã Apache-2.0 nhưng **trọng số model là CC-BY-NC = CẤM dùng thương mại**. Cần torch, tải model vài GB, ~15 GB ổ trống | Học, thử, video không kiếm tiền. Nhân bản giọng chỉ khi đó là giọng của chính bạn hoặc người đã đồng ý |
| **3. Gemini TTS bậc miễn phí** (`--che-do gemini`) | miễn phí khi dự án khoá **không gắn thanh toán** | ~10 lượt/ngày/model; **Google có thể dùng chữ bạn gửi để cải thiện sản phẩm**; gắn thanh toán là bị tính tiền. Khoá ở `~/.story-cartoon/aistudio-key.txt` hoặc biến `GEMINI_API_KEY`, **đừng dán khoá vào chat** | Khi không tiện tự thu và video không nhạy cảm. Đường gọi viết theo tài liệu Google, **chưa được thử ở bản này** |
| Không giọng (`--che-do none`) | miễn phí | Không có | Vẫn ra video có phụ đề + nhạc |

## Cấu trúc JSON (khoá tiếng Việt; bản EN dùng khoá tiếng Anh, khoá tiếng Việt vẫn nhận)
```
{ "ten": "...", "ngon_ngu": "vi", "nguon_anh": "chatgpt", "khung": "doc|ngang",
  "tieu_de": "Vì sao ngựa vằn có *sọc*?"  |  {"chu": "...", "t1": 6},
  "nhan_vat": "Zo, a cute baby foal with ...",  "phong_cach": "Cute 3D Pixar-style ...",
  "sua_phat_am": {"Zô": "Dô"},
  "nhac": {"tep": "nhac/ten.mp3", "to_nho": 1.0, "ha": 10} | false,     "chuyen_canh": "mo|truot|cat",
  "canh": [ { "cau": "lời đọc", "phu_de": "tuỳ chọn: *nhấn*, tu_ghep, | ngắt",
              "mo_ta_anh": "scene description in English", "anh": "anh/ten.png (tuỳ chọn, mặc định theo thứ tự)",
              "chuyen_dong": "day_vao", "hat": "lap_lanh", "tieu_diem": [0.5, 0.4],
              "lop": "anh/ten.lop.png (tuỳ chọn)", "chan": [0.5, 1.0], "thoi_luong": 6 (chỉ khi không giọng) } ] }
```
- **Chuyển động** (`render.py --liet-ke`): `day_vao` (đẩy vào), `lui_ra`, `lia_trai`, `lia_phai`, `lia_len`, `lia_xuong`, `giu_rung` (rung nhẹ cầm tay), `tho` (phồng xẹp chậm), `cheo` (đẩy vào chéo). Chưa đặt thì máy tự luân phiên.
- **Hạt**: `lap_lanh`, `bui`, `bong_mo`, `khong`. **Chuyển cảnh**: `mo` (mờ chồng, cảnh cũ chạy tiếp), `truot`, `cat`.
- Phụ đề: chữ Be Vietnam Pro 66 px, viền tối trên nền mờ, tối đa 3 dòng, nằm y 1310-1600 (trên vùng giao diện TikTok/Shorts), cụm 3-4 từ theo mốc từng từ (whisper), từ khoá tô vàng. Máy tự kiểm mọi cụm có nằm trong vùng an toàn.

## Gặp lỗi
| Máy báo | Làm gì |
|---|---|
| `Có N cảnh nhưng thư mục anh/ chỉ có M ảnh` | Thả thêm ảnh vào `anh/` (đúng thứ tự cảnh) hoặc bớt cảnh |
| `giong/ có N/M tệp` | Chạy lại `voice.py` cho đủ, hoặc xoá hết để dựng không giọng |
| `tỉ lệ ảnh lệch xa khổ dọc` | Tạo lại ảnh khổ 9:16 (ảnh vuông/ngang bị cắt mất phần lớn) |
| `Không mở được trình duyệt` | Cài Google Chrome (hoặc Edge trên Windows) hoặc `python -m playwright install chromium` |
| `HẾT HẠN vòng chụp` | Chạy lại đúng lệnh cũ để chụp tiếp |
| `Khung ở giây ... vẫn hỏng` | Chrome hoặc GPU lỗi lúc mở trình duyệt lần đầu; máy KHÔNG xuất video. Chạy lại đúng lệnh cũ (khung đã chụp được giữ); vẫn lỗi thì đóng bớt chương trình đang dùng GPU rồi chạy lại |
| `Đang có một ffmpeg khác chạy` | Đợi lệnh kia xong; đừng chạy hai lệnh dựng cùng lúc |
| `khớp 0.xx <- NGHE LẠI BẰNG TAI` | Câu đọc sai/sai dấu: tạo lại đúng câu đó (`--chi N`), người dùng nghe bằng tai |
| `phụ đề chỉ ước lượng` | Chưa có whisper.cpp hoặc nghe không khớp: cài whisper.cpp (xem `check.py`) |
