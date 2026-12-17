---
name: video-styles-vi
description: Làm video ngắn theo một trong 16 phong cách có tên (người que trong thế giới 3D, X-quang bóc lớp máy móc, bảng trắng bút dạ, bản vẽ kỹ thuật, tờ báo, đất nặn, pixel, sơ đồ isometric và nhiều kiểu khác, hoặc phong cách của riêng bạn) bằng CODE trên máy bạn, không tốn credit, không hình mờ. Mỗi phong cách có sẵn MỘT CẢNH MẪU CHẠY ĐƯỢC (canh.js) đã dựng thử; AI chép và sửa cho đề mới thay vì viết cả app từ đầu, nên tốn ít hạn mức và ra đúng phong cách. Một máy dựng tất định thêm giọng, phụ đề khớp từng từ, nhạc tự tạo -14 LUFS, xuất MP4 dọc 1080x1920 hoặc ngang 1920x1080 rồi soát bằng số. Dùng khi người dùng nói "làm video kiểu người que", "video X-quang bóc lớp", "video bảng trắng vẽ tay", "video đất nặn", "video pixel", "làm video theo phong cách không tốn credit", "tạo phong cách video của riêng tôi".
---

# Video theo phong cách, làm bằng code

Bạn (AI) chạy trọn quy trình: hỏi đề và phong cách, viết lời, làm giọng, **chép cảnh mẫu của phong cách rồi sửa cho đề mới**, chụp thử vài khung và tự xem, dựng, soát bằng số và bằng mắt, sửa, giao MP4. Phần nặng và lặp (vẽ từng khung trong Chrome ẩn theo thời gian do code đặt, cùng đầu vào ra cùng khung; mốc từ; phụ đề; nhạc; trộn; xuất; soát) do script làm. **Không tốn credit, không hình mờ, không gửi gì ra ngoài.**

Vì sao rẻ và giống phong cách hơn "phong cách viết bằng chữ": mỗi thư mục phong cách có một tệp cảnh đã dựng đúng (`styles/<tên>/canh.js`, 300-450 dòng, kèm kịch bản mẫu và lưới ảnh mẫu). Bạn đổi cảnh quay, đồ vật, màu, chữ; phần hàm dùng chung giữ nguyên. Không viết app mới, không dựng bundler hay framework.

Ngoài 16 phong cách, thư mục còn giữ **chế độ nhân vật khối** cũ (một máy nhân vật 3D với 5 chất liệu: low_poly, toon, dat_set, giay_cat, tay_ve; chạy `render.py` không có `--scene-code`). Đây là phần tặng thêm, KHÔNG tính vào 16 phong cách: năm kiểu dùng chung một robot và một căn phòng nên nhìn gần giống nhau.

Quy ước: `<S>` = thư mục chứa SKILL.md này (cài kiểu dự án: `.agents/skills/video-styles-vi`). `<PRJ>` = thư mục dự án (cha của `.agents`; chứa `kich-ban.json`, `canh.js`, `giong/`, `ra/`). `<PY>` = Python riêng của dự án: Mac `<PRJ>/.video-3d/venv/bin/python`, Windows `<PRJ>\.video-3d\venv\Scripts\python.exe`. (Thư mục môi trường dùng chung với skill `video-3d-code` có chủ ý: cùng Python, thư viện, ffmpeg, trình duyệt, cài cả hai trong một dự án không tải lại.) Chạy mọi lệnh từ `<PRJ>`. Script không tự thấy `.video-3d` thì đặt `VIDEO_3D_HOME` về đó.

## Luật cứng
1. **Mỗi lúc một lệnh dựng** (một Chrome, một ffmpeg). Không chạy hai `render.py` cùng lúc.
2. **Chỉ làm trong `<PRJ>`.** Không ghi vào `~/.gemini`, `~/.claude`, `~/.codex`; không cài gì toàn máy; không `curl | sh`; không xin khoá API. Thiếu gì thì chạy `check.py` và đọc nguyên văn lời khuyên cho người dùng.
3. **Không mở cửa sổ Chrome.** Máy dựng trong Chrome ẩn rồi đóng.
4. **Hạn cứng**: render có `--frame-limit` (mặc định 1800 s). Vòng chờ của bạn cũng phải có hạn.
5. **Mã cảnh tất định**: hình phải là hàm của `t`. Trong `canh.js` cấm `Math.random`, `Date`, `performance.now`, `requestAnimationFrame`, hẹn giờ, `THREE.Clock`; dùng `api.rand(seed)` / `api.rng(seed)`. Dựng vật một lần trong `khoiTao`, trong `ve` chỉ dời/ẩn/hiện. Máy từ chối tệp cảnh vi phạm và chỉ rõ dòng.
6. **Chỉ khoe phong cách ĐẠT** (bảng dưới; `render.py --list` in trạng thái thật).
7. **Chỉ viết điều chắc chắn**: không bịa số, không hứa hẹn sức khoẻ; người dùng đọc lời trước khi làm giọng.
8. **Giấy phép giọng là thật**: kênh kiếm tiền KHÔNG dùng OmniVoice; không nhân bản giọng ai khi chưa được đồng ý.
9. **Tự xem ảnh bằng công cụ đọc ảnh trước khi giao**; không giao video chưa xem.
10. Chỉ đề tươi sáng (khoa học, đồ vật, thiên nhiên, mẹo hằng ngày). Không bạo lực, tội phạm, chết chóc, ma quái, tôn giáo, lễ hội, buồn. Không chép nhân vật, logo, tên kênh, nhạc của người khác.

## Các bước

### 0. Kiểm máy và ghi hạn mức (một lần)
```
<PY> "<S>/scripts/check.py"
<PY> "<S>/scripts/render.py" --list
```
**Nếu `check.py` in `OmniVoice found (via …)` thì giọng AI đã cài sẵn: tuyệt đối không đề nghị cài OmniVoice** (nặng vài GB). Chỉ khi nó in `THIẾU` ở dòng OmniVoice mới được đề nghị, và phải hỏi người dùng trước.

Ghi hạn mức AI **trước** khi bắt đầu (cuối việc ghi lại): chạy Antigravity bằng dòng lệnh thì tự gõ `agy usage` (in số % tuần và % 5 giờ còn lại); chạy trong app thì nhờ người dùng mở **View Usage** và đọc cho bạn cả hai số. `--list` in các phong cách và trạng thái (mục PHONG CÁCH TỰ DO).

### 1. Hỏi (năm điều)
- Đề và **một câu hỏi** video trả lời; độ dài (mặc định 30-45 s, 5-7 cảnh).
- **Phong cách**: đưa bảng dưới (chỉ kiểu ĐẠT) cho người dùng chọn. Mở `<S>/styles/<tên>/STYLE.md` và xem `<S>/styles/<tên>/mau/sheet.png` trước khi làm tiếp.
- Dọc (mặc định) hay ngang. Ngôn ngữ giọng (`"language": "vi"` hoặc `"en"`).
- **Kênh có kiếm tiền không?** Quyết định cách làm giọng.

### 2. Viết lời (trường `say` của từng cảnh)
8-16 từ mỗi câu, văn nói, mỗi cảnh một ý; **câu 1 là hook** (câu hỏi hoặc điều bất ngờ, nói xong dưới 2 giây). Theo "Story formula" của phong cách. Số viết bằng chữ trong `say`; `subtitle` được dùng chữ số, `*từ khoá*` để nhấn, `|` để ngắt cụm, `_` để nối từ không được tách (ví dụ `khí_quyển`).

### 3. DỪNG: người dùng đọc lời
Nói "AI có thể viết sai, nhờ bạn đọc từng câu". Chỉ đi tiếp khi người dùng đồng ý.

### 4. Làm giọng
```
<PY> "<S>/scripts/voice.py" kich-ban.json --mode own --out giong          # người dùng tự thu (an toàn nhất)
<PY> "<S>/scripts/voice.py" kich-ban.json --mode omnivoice --design "female, young adult" --out giong   # chỉ phi thương mại
<PY> "<S>/scripts/voice.py" kich-ban.json --mode none                     # không giọng: phụ đề + nhạc
```

### 5. Chép cảnh mẫu rồi SỬA (không viết từ đầu)
```
cp "<S>/styles/<tên>/canh.js" canh.js
cp "<S>/styles/<tên>/kich-ban.vi.json" kich-ban.json      # rồi thay lời bằng lời của bạn
```
- Làm theo mục "How to adapt canh.js" trong STYLE.md. Giữ nguyên khối SHARED HELPERS; đổi phần OBJECT/WORLD và `SHOTS`.
- Mỗi cảnh trong `kich-ban.json` ghi `"shot"`; trường thêm nào bạn đặt vào cảnh (ví dụ `"labels": [...]`) đến được mã qua `api.sc.<trường>`. Mọi chữ hiện trong hình đặt ở `labels` để đổi ngôn ngữ chỉ cần sửa JSON.
- Giữ `"scene_code": "canh.js"` ở đầu `kich-ban.json` (hoặc thêm cờ `--scene-code canh.js`).

### 6. Chụp thử vài khung (rẻ) và tự xem
```
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --tmp tam --try 1,"2@1","2@4","3@2","4@2","5@3","6@2" --no-music --no-sfx
```
(`"2@4"` = cảnh 2, giây thứ 4.) Đọc `tam/preview-sheet.png` theo QA checklist của phong cách. Lỗi JavaScript trong `canh.js` làm máy dừng và in câu lỗi kèm **dòng, cột**: sửa đúng dòng đó rồi chạy lại.

### 7. Dựng
```
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --out ra/<tên>.mp4 --tmp tam               # dọc
<PY> "<S>/scripts/render.py" kich-ban.json --voice giong --out ra/<tên>-ngang.mp4 --tmp tam --landscape   # ngang 16:9
```
Hết hạn giữa chừng thì chạy lại **đúng lệnh đó** (khung đã chụp được giữ).

### 8. Soát bằng số và bằng mắt
```
<PY> "<S>/scripts/qa.py" ra/<tên>.mp4 --kb tam/kb.json
<PY> "<S>/scripts/sheet.py" ra/<tên>.mp4 --out ra/luoi-a.png --every 0.5 --from 0 --to 18 --cols 8 --width 200
<PY> "<S>/scripts/sheet.py" ra/<tên>.mp4 --out ra/luoi-b.png --every 0.5 --from 18 --to 45 --cols 8 --width 200
```
Xem **từng 0,5 giây quanh mỗi điểm cắt và mỗi chỗ chạm** (bánh răng ăn khớp, tay gần đồ vật): xem 1 khung/giây sẽ bỏ sót vật xuyên qua nhau. Chấm 0-10: "nhìn ảnh 160 px có nói ngay được phong cách không", không bị cắt mép, không chữ đè chữ, không vật xuyên vật. **Dưới 7: sửa rồi dựng lại (tối đa 3 vòng)**, ghi lại mỗi vòng đã sửa gì. `qa.py` đo giật, đứng hình, nháy sáng, âm lượng (-14 LUFS), vùng an toàn phụ đề, vùng cháy trắng (`giat` = giật: 10 là không có cú nhảy ngoài chỗ cắt, không đứng hình, gần như không có khung giống hệt; 7 là tới 3 cú nhảy hoặc nhiều khung giống hệt, ví dụ nét vẽ dừng khi bút đang nghỉ, hoặc chuyển động giật bậc có chủ ý như đất nặn stop-motion và sprite pixel: những kiểu này xem bằng mắt, 7 là bình thường; 4 là đứng hình dài hoặc hơn 3 cú nhảy); nếu `canh.js` có `hop(t, api)` thì đo thêm vật chính bị cắt mép hay bị phụ đề che.

### 9. Giao
Báo đường MP4, độ dài, thời gian dựng (trong `do-luong.md`), âm lượng, điểm bạn chấm và lý do; bảng giấy phép `ra/<tên>.giay-phep.txt`; chưa đăng gì. **Đọc lại hạn mức** (`agy usage`, hoặc nhờ người dùng đọc View Usage) và ghi cả hai số vào hai cột cuối của dòng trong `do-luong.md` (`tuần% / 5 giờ%`; bảng cố định, xem tệp đó). Xoá `tam/` khi xong.

## Phong cách (16; điểm = AI tự chấm theo "nhìn ảnh 160 px có nhận ra ngay không", n = 1 video mẫu, chưa có người chấm thứ hai; ĐẠT = điểm từ 7 trở lên)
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

Chi tiết: `<S>/styles/<tên>/STYLE.md` (tiếng Anh, có dòng tóm tắt tiếng Việt), điểm ở `<S>/styles/<tên>/score.json`, khung hình xem trước ở `<S>/styles/<tên>/mau/sheet.png`. Video mẫu (MP4) không nằm trong zip cho nhẹ; xem ở trang GitHub Release.

## Chế độ tự do: tệp cảnh nhận được gì
`canh.js` là một module ES phục vụ từ `<PRJ>`:
```
export const options = { subtitleStyle: 'classic' | 'pop' | 'ink' | 'label', subtitles: true, transition: 'dip' | 'none', transitionColor: '#rrggbb' /* màu chớp khi chuyển cảnh, mặc định đen; phong cách nền sáng nên dùng màu sáng */ };
export async function khoiTao(api) { /* một lần: dựng vật, texture, canvas phụ */ }
export function ve(t, api) { /* mỗi khung: đặt dáng và vẽ ở thời điểm t; 3D thì gọi api.renderer.render(scene, camera) */ }
export function hop(t, api) { return [[x0, y0, x1, y1]]; }   // tuỳ chọn: hộp (px) của vật chính để máy soát
```
`api`: `THREE` (r170), `renderer` (canvas WebGL, lớp dưới), `ctx` (canvas 2D phía trên, xoá mỗi khung), `W`, `H`, `ngang`, `t`, `canh` (chỉ số cảnh), `tCanh` (giây trong cảnh), `dur`, `u` (0-1 trong cảnh), `dsCanh` (mọi cảnh: `t0`, `t1`, `dur`, `say`, `subtitle`, `cum` cụm phụ đề có mốc, `words` từng từ có mốc ước, cộng mọi trường thêm của cảnh trong JSON), `sc` (cảnh hiện tại), `rand(seed)`, `rng(seed)`, `ease`, `clamp`, `lerp`, `wordTime(từ[, cảnh])`, `font`, `fontHand` (Patrick Hand, có dấu tiếng Việt), `safe`, `subBox`. Máy vẽ phụ đề và chớp tối chuyển cảnh lên lớp trên cùng sau `ve`. Tắt phụ đề: `"subtitles": false` trong cảnh hoặc `options.subtitles = false`.

## Tạo phong cách của riêng bạn
Dán câu này cho AI (điền chỗ ngoặc):
```
Dùng skill video-styles-vi. Tôi muốn một phong cách mới tên my-[tên]. Video tham khảo (3-4 video, của tôi hoặc được phép học):
[link 1] [link 2] [link 3]
1. Chỉ trong thư mục dự án này, dùng yt-dlp trong .video-3d của dự án (thiếu thì cài vào đó bằng
   <PY> -m pip install yt-dlp) để tải phụ đề và vài khung hình của mỗi video, không tải cả video:
   <PY> -m yt_dlp --skip-download --write-auto-subs --sub-langs vi,en -o "ref/%(id)s" [link]
   <PY> -m yt_dlp -f "bv*[height<=720]" --download-sections "*0-20" -o "ref/%(id)s.mp4" [link]
   rồi tách 1 khung/giây của 20 giây đầu bằng ffmpeg vào ref/<id>/ (mỗi lúc một ffmpeg) và TỰ XEM các khung đó.
2. Ghi điểm chung của cái nhìn: bảng màu (hex), hình khối, nét, chất liệu, ánh sáng, máy quay, chữ, nhịp, hook.
   Chỉ học cái nhìn chung. KHÔNG chép nhân vật, logo, tên kênh, nhạc hay cảnh y hệt của người khác.
3. Tạo styles/my-[tên]/STYLE.md cùng các mục như <S>/styles/stick-world/STYLE.md
   (Look, Motion & camera, Captions, Music & sound, Story formula, 5 đề tươi sáng, How to adapt canh.js, QA checklist, Known limits).
4. Bắt đầu styles/my-[tên]/canh.js từ phong cách gần nhất (thế giới 3D: stick-world; đồ vật/cơ chế: xray-cutaway;
   vẽ phẳng: whiteboard-marker), giữ hàm dùng chung, đổi cái nhìn. Viết kich-ban.json cho đề 1 (5-7 cảnh).
5. Chụp thử --try, đặt cạnh khung tham khảo để so, sửa (tối đa 3 vòng), dựng mẫu, chấm thật theo phép thử 160 px,
   ghi score.json, xoá ref/ khi xong.
```
Dựng một phong cách nằm trong dự án: `render.py kich-ban.json --scene-code styles/my-[tên]/canh.js`.

## Khi có lỗi
| Máy báo | Làm gì |
|---|---|
| `Lỗi trong tệp cảnh: canh.js ve(t=...)... at canh.js line N` | Sửa dòng N của `canh.js`, chụp thử lại |
| `dùng thứ làm video không tất định: dòng N` | Thay bằng `api.rand`/`api.rng` hoặc hàm của `t` |
| `thiếu export function ve(t, api)` | Thêm `export function ve` vào tệp cảnh |
| `unknown shot "x"` | Dùng tên cảnh quay có trong `SHOTS`, hoặc thêm vào |
| `Khung ở giây ... vẫn hỏng` | `ve` vẽ ra một màu phẳng (khung trống) hoặc GPU trục trặc: mỗi khung phải vẽ nền; chạy lại |
| `cụm phụ đề lọt ngoài vùng an toàn` | Rút ngắn `subtitle` của cảnh đó hoặc thêm `|` |
| `chay_sang` (cháy trắng) trong bản soát | Đổi mảng trắng lớn thành trắng ngà (dưới 250) |
| `Không mở được trình duyệt` | Cài Google Chrome (hoặc Edge); bộ cài tự tải Chromium riêng khi máy chưa có |

## Đo thật (số của tác giả, 17/12/2026; n = 1 video mỗi phong cách)
Antigravity, model **Gemini 4 Hydrogen Medium**, tài khoản **Pro** (KHÔNG phải gói miễn phí), skill cài kiểu dự án, giọng tiếng Anh bằng OmniVoice, đề đưa trong một tin nhắn:
| Phong cách | Giây video | Giây dựng | Giây xử lý / giây video | Từ đề đến MP4 | Hạn mức tuần còn %, trước / sau | Hạn mức 5 giờ còn %, trước / sau |
|---|---|---|---|---|---|---|
| `stick-world` | 31,5 | 123,4 (+26,0 giọng) | 3,92 | 5,3-6 phút | 83 / 81 | 100 / 97 |
| `xray-cutaway` | 33,1 | 162,3 | 4,90 | 5,3-6 phút | 81 / 80 | 97 / 95 |
| `whiteboard-marker` | 32,0 | 108,8 | 3,40 | 5,3-6 phút | 80 / 80 | 95 / 94 |
- **Ba video tốn 3 điểm hạn mức tuần (83 xuống 80 %) và 6 điểm hạn mức 5 giờ (100 xuống 94 %)**; mỗi lần đọc làm tròn 1 %, nên số thật lệch ±1 mỗi lần đọc. Khoảng 160.000-220.000 token mỗi video. 2 lượt người mỗi video (đưa đề, rồi duyệt lời).
- AI chạy 25 lệnh, 0 lệnh ra ngoài thư mục dự án, 0 lần xin phép; Hydrogen không bị kẹt; không lệnh nào phải chạy lại vì lỗi.
- Cài: 11-14 giây khi mạng nhanh, tải khoảng 68 MB cộng thư viện Python; `.video-3d` chiếm khoảng 450 MB mỗi dự án trên Mac và 555 MB trên Windows, cộng khoảng 8 MB cho skill (bộ cài Windows tải khoảng 135 MB).
- Tốc độ dựng: 3,2-4,9 giây xử lý cho mỗi giây video trên máy có card GTX 1660 (máy không có card đồ hoạ rời chậm hơn: 25 giây mỗi giây trên một chiếc Mac đang bận việc khác).
- **Gói miễn phí chưa đo**: hạn mức của nó nhỏ hơn tài khoản Pro. Hãy đo bằng View Usage (hoặc `agy usage`) trước và sau trên chính tài khoản của bạn; đừng đoán số.

## Chỗ yếu thật (nói khi được hỏi)
- Điểm do AI tự chấm một video mẫu mỗi phong cách, chưa có người chấm thứ hai. Một số video mẫu còn lỗi nhỏ; mỗi `score.json` liệt kê.
- Đo trên một tài khoản Pro với một model (Hydrogen Medium); gói miễn phí, model khác và máy khác chưa đo.
- Windows: việc dựng đã chạy trên máy Windows 10 và Windows 11 (Chrome ẩn dùng card đồ hoạ); bộ cài một dòng `.ps1` đã thử trong thư mục nhà tạm trên Windows 11 (kết quả ở ghi chú phát hành).
- Răng bánh răng là hình thang đơn giản; kính X-quang là hiệu ứng shader; người que là hình vẽ phẳng.
- Nhạc và hiệu ứng mới đo bằng số, chưa nghe bằng tai.
