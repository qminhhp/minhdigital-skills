---
name: stickman-3d-vi
description: Làm video dọc 9:16 kiểu người que trong bối cảnh 3D (lớp học, công viên, siêu thị, ngoài trời đêm, phòng ngủ, văn phòng, bếp, đường phố) bằng CODE, chạy ngay trên máy bạn, không tốn credit, không hình mờ. AI hỏi ý tưởng, viết lời, tạo giọng, viết một file JSON kịch bản, rồi máy tự dựng MP4 có giọng, phụ đề khớp từng từ, nhạc nền nhẹ và hiệu ứng âm thanh. Dùng khi người dùng nói "làm video người que", "video stickman 3D", "làm video giải thích kiểu người que", "dựng video bằng code không tốn credit".
---

# Làm video người que 3D bằng code

Bạn (AI) làm cả quy trình: hỏi ý tưởng → viết lời → tạo giọng → viết JSON kịch bản → dựng → **tự xem lưới ảnh** → sửa → giao MP4. Phần nặng (vẽ 3D, chia phụ đề, trộn nhạc, ghép video) do script làm; bạn chỉ viết lời và một file JSON nhỏ. Video ra khổ **1080x1920, 30 fps, -14 LUFS**, vẽ bằng Three.js trong Chrome thật trên máy người dùng: **không tốn credit, không hình mờ, không gửi gì ra ngoài** (trừ khi người dùng chọn giọng Gemini).

Quy ước: `<S>` = thư mục chứa SKILL.md này. `<DA>` = thư mục dự án người dùng (nơi đặt `kich-ban.json`, `giong/`, `xuat/`; tạo mới nếu chưa có). `<PY>` = Python có Pillow, numpy, Playwright: Mac `~/.nguoi-que/venv/bin/python`, Windows `%USERPROFILE%\.nguoi-que\venv\Scripts\python.exe`; chưa có venv thì dùng `python3` (Mac) hoặc `py -3` (Windows). Chạy mọi lệnh từ `<DA>`. Mỗi bước script tự in thời gian.

## Luật cứng
1. **Mỗi lúc chỉ một lệnh dựng.** Không chạy hai `render.py` chồng nhau; script có khoá ffmpeg, đừng tìm cách lách.
2. **Không mở Chrome có giao diện, không cài gì vào máy** khi người dùng chưa đồng ý. Thiếu gì thì chạy `check.py` và đọc nguyên văn cách cài cho người dùng.
3. **Lệnh dài có hạn cứng**: render đặt `--han-khung` (mặc định 1800 s); vòng chờ của bạn cũng phải có hạn và đếm lần, đừng chờ vô tận.
4. **Chỉ viết điều chắc chắn.** Video giải thích hay dính chuyện sức khoẻ, tiền: viết mềm ("thường", "nhiều nghiên cứu cho thấy"), không bịa số, không hứa chữa bệnh. Người dùng đọc lại lời trước khi tạo giọng.
5. **Giấy phép giọng nói là chuyện thật** (mục "Giọng"): nếu kênh kiếm tiền thì KHÔNG dùng OmniVoice.
6. Tự xem ảnh bằng công cụ đọc ảnh trước khi giao; không giao video chưa xem.

## Các bước

### 0. Kiểm máy (một lần)
```
<PY> "<S>/scripts/check.py"
```
Thiếu gì (Python, Pillow/numpy/Playwright, ffmpeg, Chrome hoặc Edge) thì máy in dòng THIẾU kèm cách cài; đọc cho người dùng và chờ họ cài. whisper.cpp, OmniVoice, khoá Gemini là tuỳ chọn. `<PY> "<S>/scripts/render.py" --liet-ke` in danh sách bối cảnh, ánh sáng, hành động, điểm neo hợp lệ.

### 1. Hỏi ý tưởng (đủ 5 điều, đừng hỏi thừa)
- Chủ đề và **một câu hỏi/niềm tin** video trả lời (ví dụ "Chuyện gì xảy ra nếu bạn uống 3 ly cà phê mỗi ngày?").
- Độ dài mong muốn (mặc định 45-65 giây, 8-11 cảnh), ngôn ngữ lời đọc (vi hoặc en: `"ngon_ngu"`).
- **Kênh có kiếm tiền (bật kiếm tiền, nhận tài trợ, bán hàng) không?** Quyết định cách lấy giọng.
- Cách lấy giọng: tự thu / OmniVoice / Gemini / chưa có giọng (xem mục "Giọng", nói thật ưu nhược).
- Hai nhân vật: tên, **màu áo + chi tiết áo** (cổ polo, huy hiệu, thẻ tên, túi, sọc), phụ kiện (mũ lưỡi trai, mũ nồi, mũ len, kính, tóc dài/búi/ngắn, nơ, bút chì giắt tai, cà vạt). Mặc định: Nam (áo đỏ, mũ lưỡi trai + kính), Lan (áo vàng, tóc dài + nơ).

### 2. Viết lời → `<DA>/kich-ban.json` (trường `cau`)
- 8-11 câu, mỗi câu **8-16 từ**, văn nói, một ý. **Câu đầu là hook**: một câu hỏi hoặc điều gây tò mò, không chào hỏi dài.
- **Viết số bằng chữ trong `cau`** ("ba ly", "hai mươi bốn giờ"); trong `phu_de` có thể viết chữ số ("*3 ly*") và máy tự khớp với lời.
- Mỗi cảnh = một câu = một bối cảnh/góc nhìn. Kết bằng câu hỏi gọi bình luận hoặc lời khuyên.
- `*từ khoá*` trong `phu_de` tô vàng. `_` nối âm tiết không được tách (`tủ_lạnh`), `|` ép ngắt cụm. Mỗi cụm phụ đề tối đa 7 từ hoặc 30 ký tự; máy tự chia theo ngữ nghĩa (không cắt giữa từ ghép, không để "như", "và", "của"... đứng cuối cụm), dựa vào mốc từng từ của giọng.

### 3. DỪNG: người dùng đọc lại lời
Nói rõ "AI có thể bịa số liệu, bạn đọc từng câu". Chỉ đi tiếp khi họ đồng ý (họ có thể sửa trực tiếp `cau` trong JSON).

### 4. Tạo giọng (một lệnh theo cách đã chọn)
```
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do own --ra giong
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do omnivoice --ra giong --mau giong/mau/mau.wav --mau-loi "chữ đã nói trong mẫu"
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do gemini --ra giong
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do none      # không giọng
```
Ra `giong/cau-01.wav`... (mỗi cảnh một tệp) và `giong/so.json`. Bảo người dùng **nghe thử bằng tai** (không nhờ AI nghe); câu nào chưa ưng thì xoá tệp đó rồi chạy lại đúng lệnh (hoặc `--lam-lai` cho cả bộ). Có whisper.cpp thì máy tự nghe lại và báo câu nào lệch chữ.

### 5. Viết JSON kịch bản (xem "Cấu trúc JSON" bên dưới, mẫu `<S>/vi-du/ca-phe.json`)
Quy tắc cảnh đẹp:
- **Đổi bối cảnh hoặc góc camera mỗi câu**; cả video dùng ít nhất 4 bối cảnh khác nhau. Mỗi cảnh có `chu_lon` (nhãn 1-3 từ, in hoa); cảnh đầu `kieu: hook` (2 dòng, ngắn).
- **Hai nhân vật tương tác** trong hầu hết cảnh: một người `noi`/`chi`/`dua_vat`, người kia `lang_nghe`/`gat_dau`/`cuoi`; xoay mặt về nhau (`huong` 1 = nhìn phải, -1 = nhìn trái). Cảnh cần đối thoại thì để hai người cách nhau 1-1,6 m.
- Đặt `vi_tri` bằng **tên điểm neo** ("ban_lam_viec", "truoc_tu_lanh"...) hoặc `[x,y,z]`; `dich` để lệch.
- Đổi hành động theo nhịp lời (mốc `t` tính từ đầu cảnh, 0-6 s): cảnh 5 giây nên có 2 hành động.
- Camera mặc định **tự khung** (nhân vật lấp khung, chân ở 90% vùng cảnh): chỉ cần `goc` (xoay, độ), `zoom`, `can` (cận hơn khi >1; cảnh nằm nên dùng 1.3). Đừng tự đặt toạ độ camera.
- Hành động ngồi (`ngoi`, `ngoi_go`, `ngoi_noi`) cần ghế/log/ghế đá: dùng điểm neo `ban_lam_viec` (văn phòng); trên khúc gỗ ở cảnh đêm đặt `[x,0.12,z]`.
- Cảnh nằm (`nam`, `nga`): đặt `tren_giuong` hoặc `y=0`.

### 6. Xem thử vài khung (rẻ, 20-30 giây), RỒI mới dựng
```
<PY> "<S>/scripts/render.py" kich-ban.json --giong giong --tam tam --thu 1,6,12,20,30 --khong-nhac --khong-sfx
```
Ra `tam/preview-sheet.png` (lưới các thời điểm). **Đọc ảnh đó** và soát: (a) nhân vật lấp khung, không sàn trống; (b) chữ lớn không đè tay/chân; (c) hai nhân vật cùng vào khung, không bị cắt mép; (d) mặt/biểu cảm đọc được; (e) vật cầm đúng tay. Sai thì sửa JSON, chụp thử lại.

### 7. Dựng
```
<PY> "<S>/scripts/render.py" kich-ban.json --giong giong --ra xuat/<tên>.mp4 --tam tam
```
Các bước máy tự in thời gian: mốc từng từ + cụm phụ đề, nhạc + hiệu ứng + trộn, vẽ khung bằng Chrome, ghép ffmpeg. Đo thật: 55 giây video ≈ 2-3 phút trên máy có GPU (xem README). Hết hạn giữa chừng: chạy lại **đúng lệnh cũ**, khung đã vẽ được giữ.
Nhạc: mặc định "binh_yen"; đổi bằng `"nhac": {"kieu": "vui"}` (vui, binh_yen, ky_bi, hoi_hop, hai), tắt bằng `"nhac": false`. Hiệu ứng nhẹ tự đặt; tắt bằng `"sfx": false`. Nhạc tự hạ khi có tiếng nói.

### 8. Tự xem video đã dựng và chấm
```
<PY> "<S>/scripts/sheet.py" xuat/<tên>.mp4 --ra xuat/luoi-<tên>.png
<PY> "<S>/scripts/sheet.py" xuat/<tên>.mp4 --ra xuat/luoi-hook.png --moi 0.5 --den 6    # soi 6 giây đầu
```
Đọc cả hai ảnh. Chấm 0-10 từng mục: bố cục (lấp khung), phụ đề (cụm không gãy giữa ý, không đè nhân vật), tương tác hai nhân vật, hook 3 giây đầu, bối cảnh đa dạng. **Dưới 8 thì sửa** (đổi camera/vị trí/hành động, sửa `phu_de` bằng `_` và `|`) rồi dựng lại; tối đa 3 vòng, ghi lại mỗi vòng đã sửa gì. Máy báo `lufs_final` gần -14 và đỉnh dưới -1 dBFS là đạt.

### 9. Giao
Báo đường dẫn MP4, độ dài, tổng thời gian dựng, `lufs_final`, và **nhắc**: không tốn credit, không hình mờ; giấy phép giọng đã dùng (nếu OmniVoice: chưa được đăng kiếm tiền); chưa đăng gì lên mạng. Dọn `tam/` khi xong (máy tự xoá khung, giữ `subtitles.json`, `stats.json`).

## Giọng: 3 lựa chọn, nói thật giấy phép
| Cách | Chi phí | Giấy phép / điều kiện | Khi nào chọn |
|---|---|---|---|
| **1. Tự thu giọng mình** (`--che-do own`) | miễn phí | Giọng của chính bạn, không dính giấy phép ai, không gửi dữ liệu đi đâu | **Khuyên dùng, nhất là khi kênh kiếm tiền.** Thu bằng điện thoại: mỗi cảnh một tệp `cau-01.m4a`... hoặc một bản thu dài, nghỉ nửa giây giữa các câu |
| **2. OmniVoice** (`--che-do omnivoice`) | miễn phí, chạy trên máy hoặc Colab | Mã nguồn Apache-2.0 nhưng **trọng số model là CC-BY-NC = CẤM dùng thương mại**. Cần torch, tải model vài GB, ~15 GB ổ trống | Học, thử, video không kiếm tiền. Nhân bản giọng chỉ khi đó là giọng của chính bạn hoặc người đã đồng ý |
| **3. Gemini TTS bậc miễn phí** (`--che-do gemini`) | miễn phí khi dự án khoá **không gắn thanh toán** | ~10 lượt/ngày/model; **Google có thể dùng chữ bạn gửi để cải thiện sản phẩm** (đừng gửi nội dung riêng tư); gắn thanh toán là bị tính tiền từ lần gọi đầu. Khoá lưu ở `~/.nguoi-que/aistudio-key.txt` hoặc biến `GEMINI_API_KEY`, **đừng dán khoá vào chat** | Khi không tiện tự thu và video không nhạy cảm. Đường gọi chưa được thử ở bản này |
| Không giọng (`--che-do none`) | miễn phí | Không có | Vẫn ra video có phụ đề + nhạc (thời lượng mỗi cảnh ước theo số từ) |

## Cấu trúc JSON (khoá tiếng Việt; khoá lạ bị bỏ qua, giá trị sai thì máy báo kèm danh sách hợp lệ)
```
{ "ten": "...", "ngon_ngu": "vi",
  "nhac": {"kieu": "vui", "bpm": 100, "to_nho": 1.0, "ha": 0.6} | false,   "sfx": true|false,   "chuyen_canh": 0.16,
  "dan_nhan_vat": { "Nam": {"ao": {"mau": "#d94f4f", "chi_tiet": ["co","logo"], "ten": "NAM"}, "phu_kien": ["mu_luoi_trai","kinh"]},
                    "Lan": {"ao": {"mau": "#f2b134", "chi_tiet": ["the_ten"], "ten": "LAN"}, "phu_kien": ["toc","no"]} },
  "kieu_nhan_vat": "dau-to" | "que-trang",   (mặc định dau-to; que-trang = người que trắng kiểu bản 1.0; đặt riêng từng người bằng "kieu" trong dan_nhan_vat)
  "canh": [ {
     "cau": "lời đọc (số viết bằng chữ)",   "phu_de": "tuỳ chọn: *nhấn*, tu_ghep, | ngắt",
     "boi_canh": "bep",   "anh_sang": "binh_minh",   "den_tat": 1.2 (giây tắt đèn, tuỳ chọn),
     "chu_lon": {"kieu": "hook|nhan", "noi_dung": "3 LY CÀ PHÊ\nMỖI NGÀY?", "t0": 0, "t1": 3.6},
     "nhan_vat": [ { "id": "Nam", "vi_tri": "truoc_tu_lanh" | [x,y,z] | {"neo":"...","dich":[x,y,z]}, "huong": 1 | -1,
         "di_chuyen": [{"t":0,"vi_tri":[..]},{"t":4,"vi_tri":[..]}],              (đi/chạy: nhớ hành động di|chay|day_xe)
         "hanh_dong": [ {"t": 0, "kieu": "noi", "bieu_cam": "vui", "vat_cam": "coc", "bieu_tuong": "?", "toc_do": 1.0} ] } ],
     "camera": {"goc": [-4, 4], "zoom": [1.0, 1.08], "can": 1.0, "tam": [x,z], "rung": 0.006},
     "vat": [{"loai": "hop|cau|tru|non", "vi_tri": [x,y,z], "co": [r,c,s], "mau": "#aabbcc"}],
     "sfx": [{"t": 1.2, "loai": "pop", "to_nho": 1.0}],  "bang_chu": "chữ trên bảng (lop_hoc)", "bien_1": "chữ biển (sieu_thi)" } ] }
```
`render.py --liet-ke` là bảng tra đầy đủ (luôn khớp mã). Tóm tắt:
- **Bối cảnh** (điểm neo): phong_ngu (truoc_giuong, canh_giuong, tren_giuong, cua_so), van_phong (ban_lam_viec, truoc_ban, canh_ke_sach), bep (truoc_tu_lanh, ben_may_ca_phe, truoc_ban_bep), duong_pho (via_he, long_duong), lop_hoc (bang, ban_giao_vien, ban_hoc), cong_vien (ghe, loi_di, goc_cay), sieu_thi (loi_di, ke_tay_trai, thu_ngan), dem_ngoai_troi (lua_trai_trai, lua_trai_phai, truoc_leu, gan_lua).
- **Ánh sáng**: am_toi, ngay, hoang_hon, binh_minh, dem_xanh, troi_xanh (công viên), dem_trang (cắm trại), sieu_thi.
- **Hành động**: dung, di, chay, day_xe, gio_tay, gio_hai_tay, ngoi_go, ngoi, ngoi_noi, uong, an, mo_tu_lanh, doc_sach, dien_thoai, lo_mo, gat_gu, nga, nam, khuyu, noi, lang_nghe, chi, bat_tay, dua_vat, cuoi, nhay, gat_dau, lac_dau, giat_minh, chong_nanh, gio_bien. Chuyển hành động trộn mượt 0,28 s.
- **Biểu cảm**: ngo (ngơ), mo_to (ngạc nhiên), hoang (hoảng), met (mệt), nham (nhắm mắt), vui, cuoi (cười lớn), gian (giận, nghiến răng), buon (buồn, có giọt nước mắt), cuoi_deu (cười đểu: mắt nửa nhắm, một mày nhướn), lanh (mặt lạnh). **Vật cầm**: coc, sach, dien_thoai, tui, gio, xe, bong, tao, bien. **Biểu tượng** trên đầu: "?", "!", "Zzz".
- **Phụ kiện**: mu_luoi_trai (hay `non`), mu_beret, mu_len, toc (dài, buộc đuôi), toc_bup, toc_ngan, kinh, but_chi, no, ca_vat (hoặc `{"kieu":"mu_luoi_trai","mau":"#2e6fd6"}`).
- **Áo** (kiểu `dau-to`): `"ao": "#màu"` hoặc `{"mau":"#màu","chi_tiet":["co","logo","the_ten","tui","soc"],"ten":"NAM"}`. Không khai thì máy tự chọn màu theo tên nhân vật. Huy hiệu là hình sao chung chung, không phải logo của ai: đừng vẽ lại nhân vật/logo/tên/biển chữ của kênh khác.
- **Bối cảnh bản 1.1** có nhiều vật nhỏ (biển, tranh, màn hình, đồ trên kệ), đèn ấm/lạnh, đổ bóng nhân vật lên sàn; chữ trên biển tự đổi theo `ngon_ngu`. Bếp, văn phòng, siêu thị, phòng ngủ, lớp học giàu chi tiết nhất.
- Thời lượng cảnh tự lấy từ độ dài giọng; không giọng thì ước theo số từ (hoặc ghi `thoi_luong` giây).

## Máy bố cục thế nào (để bạn khỏi chỉnh tay)
Cảnh 3D chiếm 1080x1480 phía trên; dải phụ đề 1080x440 phía dưới có thanh tiến độ. Phụ đề **không bao giờ đè lên nhân vật**. Camera tự khung nhân vật (chân ở ~90% vùng cảnh, đầu cách nhãn chữ lớn). Chữ lớn nằm ở đỉnh. Chuyển cảnh tối nhanh 0,16 s. Nhân vật là hình 2D đầu tròn to viền đậm, thân áo màu, tay chân que đen (khuỷu và đầu gối cong) đặt trong cảnh 3D luôn quay về camera, có đổ bóng thật lên sàn và tường.

## Gặp lỗi
| Máy báo | Làm gì |
|---|---|
| `Cảnh N: hành động 'x' không có` | Dùng đúng tên trong danh sách máy in kèm theo, hoặc `--liet-ke` |
| `điểm neo ... không có trong <bối cảnh>` | Dùng điểm neo của đúng bối cảnh đó hoặc `[x,y,z]` |
| `Không mở được trình duyệt` | Cài Google Chrome (hoặc Edge trên Windows) hoặc `python -m playwright install chromium` |
| `CẢNH BÁO: máy không có GPU cho trình duyệt` | Vẫn chạy nhưng chậm vài khung/giây; chờ lâu hơn, tăng `--han-khung` |
| `HẾT HẠN vòng chụp` | Chạy lại đúng lệnh cũ để chụp tiếp |
| `Khung ở giây ... vẫn hỏng` | Chrome hoặc GPU lỗi lúc mở trình duyệt lần đầu; máy KHÔNG xuất video. Chạy lại đúng lệnh cũ (khung đã chụp được giữ); vẫn lỗi thì đóng bớt chương trình đang dùng GPU rồi chạy lại |
| `Chrome mất ngữ cảnh WebGL liên tục` | GPU đang bận hoặc lỗi; máy đã mở lại trình duyệt 8 lần (nghỉ 6 đến 30 giây giữa các lần) và KHÔNG xuất video. Đóng bớt chương trình dùng GPU (trình duyệt khác, game, phần mềm dựng) rồi chạy lại đúng lệnh cũ; khung đã chụp được giữ |
| `Đang có một ffmpeg khác chạy` | Đợi lệnh kia xong; đừng chạy hai lệnh dựng cùng lúc |
| `khớp 0.xx <- NGHE LẠI BẰNG TAI` (voice.py) | Câu đọc sai/sai dấu: tạo lại đúng câu đó, người dùng nghe bằng tai |
| Phụ đề gãy giữa từ ghép | Thêm `_` giữa các âm tiết trong `phu_de`, hoặc thêm từ vào `<S>/data/tu-ghep-vi.txt` |
