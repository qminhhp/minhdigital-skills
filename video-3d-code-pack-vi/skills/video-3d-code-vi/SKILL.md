---
name: video-3d-code-vi
description: Làm video 3D bằng CODE (Three.js) chạy ngay trên máy bạn, không tốn credit, không hình mờ: nhân vật ghép từ khối cơ bản (robot, người khối, thú tròn) có khớp và 16 hành động, 5 phong cách chọn bằng MỘT từ (low-poly, toon, đất sét, giấy cắt, tay vẽ), phòng khách hoàng hôn và 8 bối cảnh khác, khổ dọc 1080x1920 hoặc ngang 1920x1080. AI hỏi ý tưởng, viết lời, tạo giọng, viết một file JSON kịch bản, máy dựng MP4 có giọng, phụ đề khớp từng từ, nhạc tự tạo, âm lượng -14 LUFS. Dùng khi người dùng nói "làm video 3D bằng code", "video robot 3D", "dựng cảnh 3D không tốn credit", "đổi phong cách video 3D bằng một từ".
---

# Làm video 3D bằng code

Bạn (AI) làm cả quy trình: hỏi ý tưởng → viết lời → tạo giọng → viết JSON kịch bản → **chụp thử vài khung và tự xem** → dựng → **tự xem lưới ảnh và chấm** → sửa → giao MP4. Phần nặng (vẽ 3D, chia phụ đề, trộn nhạc, ghép video) do script làm; bạn chỉ viết lời và một file JSON. Video ra **1080x1920 (dọc, mặc định) hoặc 1920x1080 (ngang), 30 fps, -14 LUFS**, vẽ bằng Three.js (MIT) trong Chrome thật trên máy người dùng, từng khung theo thời gian do code điều khiển (cùng đầu vào cho cùng khung ra): **không tốn credit, không hình mờ, không gửi gì ra ngoài**.

Quy ước: `<S>` = thư mục chứa SKILL.md này (kiểu dự án: `.agents/skills/video-3d-code-vi`). `<DA>` = thư mục dự án (cha của `.agents`; nơi đặt `kich-ban.json`, `giong/`, `ra/`). `<PY>` = Python riêng của dự án: Mac `<DA>/.video-3d/venv/bin/python`, Windows `<DA>\.video-3d\venv\Scripts\python.exe`; không có thì `python3` / `py -3`. Chạy mọi lệnh từ `<DA>`. Script tự tìm `.video-3d` của dự án; nếu không thấy, đặt biến `VIDEO_3D_HOME` về thư mục đó. Mỗi bước script tự in thời gian, và mỗi lần dựng xong máy ghi một dòng vào `do-luong.md` trong `<DA>`.

## Luật cứng
1. **Mỗi lúc chỉ một lệnh dựng** (một Chrome, một ffmpeg). Không chạy hai `render.py` chồng nhau.
2. **Chỉ làm việc trong `<DA>`.** Không ghi vào `~/.gemini`, `~/.claude`, `~/.codex`, không cài gì toàn máy, không `curl | sh`, không xin khoá API. Thiếu gì thì chạy `check.py` và đọc nguyên văn cách cài cho người dùng.
3. **Không mở Chrome có giao diện.** Máy dựng bằng Chrome ẩn và tự đóng.
4. **Lệnh dài có hạn cứng**: render có `--han-khung` (mặc định 1800 s); vòng chờ của bạn cũng phải có hạn và đếm lần.
5. **Chỉ khoe phong cách đã chấm từ 6/10 trở lên** (bảng "Phong cách" bên dưới; `render.py --liet-ke` in tình trạng thật). Phong cách dưới 6 máy ghi "CHƯA ĐẠT, KHÔNG khoe": đừng đề xuất cho người dùng.
6. **Chỉ viết điều chắc chắn**: không bịa số liệu, không hứa chữa bệnh; người dùng đọc lại lời trước khi tạo giọng.
7. **Giấy phép giọng là chuyện thật** (mục "Giọng"): kênh kiếm tiền thì KHÔNG dùng OmniVoice. KHÔNG dùng giọng nhân bản của người khác khi chưa được đồng ý.
8. **Tự xem ảnh bằng công cụ đọc ảnh trước khi giao**; không giao video chưa xem.

## Các bước

### 0. Kiểm máy (một lần)
```
<PY> "<S>/scripts/check.py"
<PY> "<S>/scripts/render.py" --liet-ke
```
**Đo hạn mức AI**: bảo người dùng mở View Usage (Antigravity) và ghi % trước khi bắt đầu, rồi ghi % sau khi xong (skill không tự đọc được số này). `check.py` in dòng THIẾU kèm cách cài; đọc cho người dùng. `--liet-ke` in phong cách (kèm điểm), nhân vật, bối cảnh và điểm neo, ánh sáng, hành động, biểu cảm, hướng nhìn, kiểu máy quay, nhạc, hiệu ứng âm thanh: **luôn khớp mã, dùng nó thay cho trí nhớ**.

### 1. Hỏi ý tưởng (đủ 5 điều)
- Chủ đề và **một câu hỏi/niềm tin** video trả lời. Độ dài (mặc định 30-60 giây, 4-8 cảnh), ngôn ngữ lời đọc (`"ngon_ngu": "vi"` hoặc `"en"`), khổ dọc hay ngang.
- **Kênh có kiếm tiền không?** Quyết định cách lấy giọng.
- Nhân vật: loại (robot, nguoi_khoi, thu_tron), tên, màu (`mau`, `mau_phu`).
- Phong cách: cho xem bảng điểm trong mục "Phong cách", chọn MỘT từ (mặc định `toon`).
- Bối cảnh: phòng khách hoàng hôn hay một trong 8 bối cảnh khác.

### 2. Viết lời → trường `cau` của từng cảnh
8-16 từ mỗi câu, văn nói, một ý; câu đầu là hook (câu hỏi hoặc điều gây tò mò). Viết số bằng chữ trong `cau`; trong `phu_de` có thể dùng chữ số và máy tự khớp. `*từ khoá*` trong `phu_de` tô vàng, `_` nối âm tiết không được tách, `|` ép ngắt cụm.

### 3. DỪNG: người dùng đọc lại lời
Nói rõ "AI có thể bịa số liệu, bạn đọc từng câu". Chỉ đi tiếp khi họ đồng ý.

### 4. Tạo giọng (một lệnh theo cách đã chọn)
```
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do own --ra giong                                   # tự thu
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do omnivoice --thiet-ke "female, young adult" --ra giong   # chỉ phi thương mại
<PY> "<S>/scripts/voice.py" kich-ban.json --che-do none                                              # không giọng
```
Ra `giong/cau-01.wav`... (mỗi cảnh một tệp) và `giong/so.json`. Bảo người dùng **nghe thử bằng tai**; câu nào chưa ưng thì xoá tệp đó và chạy lại. Có whisper.cpp thì máy tự nghe lại và báo câu nào lệch chữ. (Chế độ `gemini` có trong mã nhưng CHƯA được thử và không đưa vào hướng dẫn.)

### 5. Viết JSON kịch bản (mẫu trong `<S>/vi-du/`: `canh-chuan.json` 12 giây, `robot-hoang-hon.json` 8 cảnh, `demo-nhan-vat.json` 16 hành động ngang)
Quy tắc cảnh đẹp:
- Mỗi cảnh một câu một góc nhìn; đổi bối cảnh hoặc góc máy theo câu.
- **Mặt nhân vật hướng về máy trong 3 giây đầu** (`"dau_nhin_may": true`; đi chéo 3/4 bằng `huong` 40 đến 55 thay vì nghiêng hẳn sang bên hay quay lưng). Máy kiểm số này (xem bước 8).
- **Ảnh cận**: thêm `"dat_nv": {"tu": 4.6, "den": 6.6, "ty_le": 0.5}` vào `camera` để từ giây 4,6 đến 6,6 (đẩy vào dưới 2 giây thì `qa.py` báo đỉnh giật) máy tiến lại cho nhân vật đầu tiên cao 50% khung, rồi giữ tới hết cảnh. Khổ dọc: dùng 0,4 đến 0,5; từ 0,55 trở lên đầu hoặc tay giơ ra bắt đầu chạm mép khung và `qa.py` báo "nhân vật cắt mép" (đã đo trên cảnh chuẩn: 0,68 cắt đỉnh đầu 19% và tay vẫy; 0,5 vừa khung). Khổ ngang chịu được 0,6 đến 0,7 (`vi_tri_y` tuỳ chọn, mặc định 0,46 từ trên xuống).
- Chuyển hành động theo nhịp lời: mốc `t` tính từ đầu cảnh; hành động chạy tới mốc kế (hoặc hết cảnh).
- Camera: dùng `"kieu": "theo"` (bám nhân vật, mặc định) hoặc `day_vao`, `lui_ra`, `quy_dao`, `lia`, `can_mat`, `co_dinh`. Muốn đúng góc máy của bản Blender: `"kieu": "khoa"` kèm `"tracks": "<tệp tracks>.json"` (và `"spec": "<tệp scene-spec>.json"` cho cảnh dựng từ đặc tả).
- Phong cách đặt một chỗ cho cả video (`"phong_cach": "toon"` ở đầu JSON) hoặc riêng từng cảnh. Đổi bằng MỘT từ, hoặc ép mọi cảnh bằng cờ `--phong-cach`.

### 6. Chụp thử vài khung (rẻ, vài giây), RỒI mới dựng
```
<PY> "<S>/scripts/render.py" kich-ban.json --giong giong --tam tam --thu 1,6,"2@3.5" --khong-nhac --khong-sfx
```
(`"2@3.5"` = cảnh 2, giây 3,5 của cảnh.) Ra `tam/preview-sheet.png`: **đọc ảnh đó** và soát: nhân vật rõ ở khung nhỏ, mặt hướng máy, chữ không đè mặt, không vùng cháy trắng, vật cầm đúng tay. Sai thì sửa JSON, chụp lại. Đổi thử phong cách: thêm `--phong-cach dat_set`.

### 7. Dựng
```
<PY> "<S>/scripts/render.py" kich-ban.json --giong giong --ra ra/<tên>.mp4 --tam tam            # dọc
<PY> "<S>/scripts/render.py" kich-ban.json --giong giong --ra ra/<tên>-ngang.mp4 --tam tam --ngang   # ngang 16:9
```
Máy tự in thời gian từng bước. Đo thật 12 giây video ≈ 32 giây xử lý trên M1 Pro (xem `do-luong.md`). Hết hạn giữa chừng: chạy lại **đúng lệnh cũ**, khung đã vẽ được giữ. Nhạc: `"nhac": {"kieu": "binh_yen"}` (vui, binh_yen, ky_bi, hoi_hop, hai), tắt bằng `"nhac": false`; hiệu ứng tự đặt, tắt bằng `"sfx": false`.

### 8. Soát bằng số và bằng mắt
Sau khi dựng máy tự soát và in danh sách lỗi theo giây: vùng cháy trắng, khung trống, mặt không hướng về máy trong 3 giây đầu, chữ ra ngoài vùng an toàn (TikTok/Shorts), và (từ bản 1.1) nhân vật chạm/bị cắt mép khung (`nhan_vat_cat_mep`: hộp chặt bao cả người, tính theo từng đỉnh, vượt khung quá 3% bề ngang/bề cao, mép dưới cho tới 15% vì ảnh cận hay cắt chân; nhân vật có tâm nằm ngoài khung, tức đang đi vào/ra, không bị tính) và phụ đề đè lên nhân vật (`phu_de_de_nhan_vat`: phụ đề phủ hơn 10% phần đầu + thân + tay, không tính 35% dưới cùng là chân, hoặc hơn 5% hộp chặt của đầu). Hai lỗi này cũng hiện trong `qa.py`; ảnh cận cố ý cắt mép thì bỏ qua được, còn lại thì lùi máy, dời chỗ đứng hoặc rút ngắn cụm chữ rồi dựng lại. Rồi soát tiếp bằng số trên chính MP4 (giật, nháy sáng, âm lượng, vùng an toàn chữ) và tự xem:
```
<PY> "<S>/scripts/qa.py" ra/<tên>.mp4 --kb tam/kb.json                 # ghi ra/<tên>.soat.json + in lỗi theo giây
<PY> "<S>/scripts/cham.py" ra/<tên>.mp4 --phong-cach toon           # lưới 12 khung + số đo + bảng tiêu chí
<PY> "<S>/scripts/sheet.py" ra/<tên>.mp4 --ra ra/luoi-hook.png --moi 0.5 --den 6    # soi 6 giây đầu
```
Mở lưới ảnh, chấm 0-10 sáu tiêu chí (nhân vật đọc được, chất liệu đúng phong cách, ánh sáng và bóng, camera, chữ, giật/nháy). **Dưới 6 thì sửa tối đa 2 vòng**, ghi mỗi vòng đã sửa gì; vẫn dưới 6 thì nói thẳng "chưa đạt" và đừng giao như bản đẹp. Ghi điểm: `cham.py --ghi <phong_cach> <điểm> "<lý do>"`. Máy báo `lufs_final` gần -14 và đỉnh dưới -1 dBFS là đạt.

### 9. Giao
Báo đường dẫn MP4, độ dài, tổng thời gian dựng (đọc từ `do-luong.md`), `lufs_final`, và **nhắc**: không tốn credit, không hình mờ; giấy phép giọng đã dùng (OmniVoice: chưa được đăng kiếm tiền); bảng giấy phép nằm ở `ra/<tên>.giay-phep.txt`; chưa đăng gì lên mạng. Nhắc người dùng ghi lại View Usage sau khi xong. Dọn `tam/` khi xong.

## Phong cách (đổi bằng một từ; điểm do AI tự chấm theo tiêu chí "nhìn ảnh thu nhỏ rộng 160 px biết ngay phong cách nào", n=1 cảnh chuẩn, chưa có người chấm thứ hai)
| Từ | Trông ra sao | Điểm | Chỗ yếu đã biết |
|---|---|---|---|
| `low_poly` | Mặt phẳng vát sắc, màu đậm, không viền | 7,5 | bóng đổ nhạt, không độ sâu trường ảnh |
| `toon` | Tô phẳng 3 dải, viền ĐEN dày, màu bão hoà | 8,0 | dải sáng của sàn thành mảng lớn |
| `dat_set` | Mập hơn, màu phấn, mép nhoè rung 12 khung/giây, hạt mịn | 6,5 | giống len nỉ hơn đất sét bóng |
| `giay_cat` | Mảng phẳng, đường cắt quanh từng tờ, bóng đổ lệch giữa tầng, đinh bấm vàng ở khớp, vân giấy | 7,0 | nền còn là vài tờ lớn |
| `tay_ve` | Giấy kem, nét viền dày run đứt quãng, màu loang, gạch bóng thưa | 6,0 | tông xám nâu xỉn, gạch bóng khó thấy ở ảnh nhỏ (sát ngưỡng) |
Bảng điểm đầy đủ và lý do: `<S>/data/diem-phong-cach.json`.

## Nhân vật, hành động, biểu cảm
- **Loại**: `robot` (trắng, xám, cam, mặt màn hình), `nguoi_khoi` (người khối), `thu_tron` (thú tròn). Đổi màu bằng `mau`, `mau_phu` trong `dan_nhan_vat`.
- **16 hành động**: dung, di, chay, quay, nhin_may, xoay_dau, vay_tay, chi, gat_dau, lac_dau, nhay, ngoi, nga, cuoi, gio_hai_tay, chao. Tham số: `den` [x,z] cho đi/chạy, `huong` (may, phai, trai, xa hoặc số độ), `thoi_luong`, `bieu_cam`, `huong_chi`, `lan`, `goc`, `dung_day`, `cao`.
- **10 biểu cảm** (khối 3D bật/tắt, không phải ảnh dán): vui, cuoi, ngo, mo_to, hoang, buon, gian, nham, met, cuoi_deu. Chớp mắt tất định.
- Mỗi nhân vật: `id`, `vi_tri` ([x,y,z] mét, trục Y hướng lên, camera nhìn về -Z; hoặc tên điểm neo), `huong` (0 = nhìn máy, +90 = nhìn sang phải màn hình), `dau_nhin_may`, `hanh_dong[]`.

## Bối cảnh và ánh sáng
- **phong_khach** (hoàng hôn: sofa, thảm, đèn sàn, kệ sách, cửa sổ, khối đồ chơi), phong_ngu, van_phong, bep, duong_pho, lop_hoc, cong_vien, sieu_thi, dem_ngoai_troi. Điểm neo từng bối cảnh: `render.py --liet-ke`.
- **Ánh sáng**: ngay, hoang_hon, dem, am_toi, binh_minh, dem_xanh, troi_xanh, dem_trang, sieu_thi.
- **Dựng đúng cảnh từ đặc tả** (`scene-spec.json` của bản Blender, đơn vị mét, trục Y hướng lên): đặt `"spec": "<đường>/scene-spec.json"` trong cảnh; máy dựng lại sofa, thảm, đèn, kệ, cửa sổ, ánh sáng theo đặc tả (bỏ nhánh robot, vì robot do máy vẽ). `<S>/vi-du/spec-blender/` là BẢN SAO đặc tả và đường máy quay lấy lúc dựng skill; có bản mới thì chép đè.

## Cấu trúc JSON (khoá tiếng Việt; khoá tiếng Anh tương đương cũng nhận, khoá lạ bị bỏ qua, giá trị sai thì máy báo kèm danh sách hợp lệ)
```
{ "ten": "...", "ngon_ngu": "vi", "khung": "doc|ngang", "phong_cach": "toon",
  "nhac": {"kieu": "binh_yen"} | false, "sfx": true|false, "chuyen_canh": 0.16,
  "dan_nhan_vat": { "bi": {"loai": "robot"}, "mun": {"loai": "thu_tron", "mau": "#c98a52", "mau_phu": "#f1d5ae"} },
  "canh": [ {
     "cau": "lời đọc", "phu_de": "tuỳ chọn: *nhấn*, tu_ghep, | ngắt",
     "boi_canh": "phong_khach", "anh_sang": "hoang_hon", "phong_cach": "tuỳ chọn riêng cảnh",
     "thoi_luong_toi_thieu": 12,  "chu_lon": {"kieu": "hook", "noi_dung": "TIÊU ĐỀ", "t0": 0, "t1": 3},
     "camera": {"kieu": "theo|day_vao|lui_ra|quy_dao|lia|can_mat|co_dinh|khoa", "fov": 56},
     "spec": "scene-spec.json (tuỳ chọn)", "tracks": "tracks.json (tuỳ chọn, cho kieu khoa)",
     "nhan_vat": [ { "id": "bi", "vi_tri": [x,y,z], "huong": 55, "dau_nhin_may": true,
         "hanh_dong": [ {"t": 0, "kieu": "dung"}, {"t": 0.2, "kieu": "di", "den": [0.2, 0]}, {"t": 5, "kieu": "vay_tay", "bieu_cam": "vui"} ] } ] } ] }
```
Thời lượng cảnh tự lấy từ giọng (hoặc `thoi_luong`, hoặc `thoi_luong_toi_thieu` làm sàn).

## Gặp lỗi
| Máy báo | Làm gì |
|---|---|
| `hành động 'x' không có` / `bối cảnh ... không có` | Dùng đúng tên trong `render.py --liet-ke`; máy gợi ý tên gần đúng |
| `Không mở được trình duyệt` | Cài Google Chrome (hoặc Edge); bộ cài một dòng đã tải Chromium riêng nếu máy chưa có |
| `camera "spec" cần danh sách khoá` | Dùng `"kieu": "khoa"` kèm `tracks`, hoặc `"theo"` |
| `HẾT HẠN vòng chụp` | Chạy lại đúng lệnh cũ |
| `Khung ở giây ... vẫn hỏng` | Chrome hoặc GPU lỗi lúc mở trình duyệt lần đầu; máy KHÔNG xuất video. Chạy lại đúng lệnh cũ (khung đã chụp được giữ); vẫn lỗi thì đóng bớt chương trình đang dùng GPU rồi chạy lại |
| `Chrome mất ngữ cảnh WebGL liên tục` | GPU đang bận hoặc lỗi; máy đã mở lại trình duyệt 8 lần (nghỉ 6 đến 30 giây giữa các lần) và KHÔNG xuất video. Đóng bớt chương trình dùng GPU (trình duyệt khác, game, phần mềm dựng) rồi chạy lại đúng lệnh cũ; khung đã chụp được giữ. Trên Windows, chạy lệnh từ cửa sổ dòng lệnh mở trên màn hình đang đăng nhập (đừng chạy từ dịch vụ, tác vụ hẹn giờ của tài khoản SYSTEM hay phiên SSH: ở đó Chrome hay mất WebGL, xem README mục Thay đổi bản 1.1.1) |
| `Đang có một ffmpeg khác chạy` | Đợi lệnh kia xong |
| Cảnh báo máy không có GPU cho trình duyệt | Vẫn chạy (vẽ phần mềm) nhưng chậm; chờ lâu hơn, tăng `--han-khung` |
| `chu_ngoai_vung_an_toan` trong báo cáo | Rút ngắn câu/`phu_de` của cảnh đó |
| Mặt cháy trắng hoặc mặt không hướng máy 3 giây đầu | Máy báo kèm giây; giảm ánh sáng cảnh, đặt `dau_nhin_may` |

## Chỗ yếu thật (nói với người dùng khi hỏi)
- Tay vẽ chỉ 6,0/10 (sát ngưỡng), đất sét 6,5, giấy cắt 7,0. Điểm do AI tự chấm một cảnh chuẩn.
- Khổ ngang: robot cao 68% khung (đã đo, cảnh chuẩn ngang) chỉ khi cảnh khai `dat_nv`; không khai thì dùng đường máy dựng cho khổ dọc nên nhân vật nhỏ.
- Chưa có độ sâu trường ảnh, phản chiếu sàn, bóng mềm thật (nơi Blender hơn).
- Chưa nhập được model glTF; chưa tự phân tích video mẫu thành phong cách.
- Chưa nghe thử nhạc và hiệu ứng bằng tai (chỉ đo bằng số): người dùng nghe trước khi đăng.
