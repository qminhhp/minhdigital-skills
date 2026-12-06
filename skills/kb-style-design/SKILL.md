---
name: kb-style-design
description: Thiết kế icon, banner, ảnh minh hoạ và landing page theo "phong cách KB" (minh hoạ phẳng viền xanh đậm dày, đồ vật có mặt cười, thẻ bóng đổ lệch, đường răng cưa, ghi chú viết tay), với linh vật robot AI vỏ cam thống nhất. Dùng khi cần tạo icon/banner/ảnh bìa bài viết/ảnh hero, vẽ thêm biểu cảm cho robot, hoặc dựng trang landing theo phong cách này; vẽ bằng Grok, ChatGPT hay công cụ AI vẽ ảnh bất kỳ.
---

# Phong cách KB — icon, banner, landing page

"KB" là tên gọi tắt của một phong cách minh hoạ vui, nét viền đậm, hay gặp ở các trang marketing hiện đại.
Skill này **chỉ học đặc điểm chung** — nét vẽ, bố cục, nhịp màu. **Không bao giờ** chép logo, nhân vật, linh vật,
câu chữ hay ảnh của người khác; mọi nhân vật và đồ vật đều tự nghĩ.

## Cài đặt
- Chép thư mục skill này vào `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`); skill `chatgpt-images` để cạnh nếu muốn vẽ tự động.
- Python 3.10+ và `pip install pillow numpy scipy` nếu dùng `scripts/tach-nen.py`.

## Ví dụ câu gõ
- "Vẽ bộ 6 icon cho các dịch vụ của tôi theo phong cách này."
- "Làm ảnh bìa bài viết khổ 1200x630, có robot cam ở góc phải."
- "Dựng landing page giới thiệu dịch vụ theo phong cách KB."

## Cần gì

- Một công cụ AI vẽ ảnh: ChatGPT, Grok, Gemini… dùng ngay trên web bằng tay, hoặc tự động qua skill `chatgpt-images`
  (script `../chatgpt-images/scripts/gpt_ve.py`).
- Tách nền ảnh AI vẽ: `scripts/tach-nen.py` (Python 3.10+, `pip install pillow numpy scipy`).
- Ảnh linh vật robot ở `assets/` (dán làm ảnh tham chiếu khi nhờ AI vẽ robot):
  `robot-goc.jpg` (nền trắng, dùng để dán), `robot-goc-trong-suot-512.webp` (nền trong suốt),
  và 3 biểu cảm mẫu: `robot-mat-tim.jpg`, `robot-ngac-nhien.jpg`, `robot-nhay-mat.jpg`.
- Chữ: Be Vietnam Pro và Patrick Hand (cả hai miễn phí trên Google Fonts, có đủ dấu tiếng Việt).

## 1. ADN của phong cách

**Minh hoạ**
- Vector phẳng, **viền xanh đậm #2B3150 rất dày, đều nét** quanh mọi hình; khối tròn, mập, dễ thương.
- Chỉ tô màu phẳng — không gradient, không bóng 3D, không vân.
- Đồ vật có **mặt kawaii**: hai mắt bầu dục xanh đậm có đốm sáng trắng, miệng cười nhỏ, má hồng san hô.
- Quanh vật: **sao 4 cánh màu vàng** nhỏ, vài chấm xanh đậm, **đường nét đứt cong** nối các vật với nhau.
- Nền trắng trơn để tách nền dễ; không viền sticker, không đổ bóng.

**Bố cục trang**
- Tiêu đề rất đậm (800); 1–3 chữ quan trọng nằm trong **khối xanh đậm, chữ trắng** (`<mark class="to">`).
- **Ghi chú viết tay** (font Patrick Hand) nghiêng -3°, kèm **mũi tên cong** chỉ vào tiêu đề/nút.
- **Thẻ**: viền 3px xanh đậm, bo 16px, **bóng đổ lệch khối** `8px 8px 0 rgba(43,49,80,.16)`; hover dịch lên-trái.
- **Nút**: nền cam, viền 3px, **bóng đặc phía dưới** `0 5px 0 #2B3150`, chữ in hoa đậm; bấm thì lún xuống.
- **Đường răng cưa** (tam giác) ngăn giữa các khối màu khác nhau.
- Hero **trời xanh gradient + mây trắng viền đậm**; trên chân trang có **dải đồ vật đứng thành hàng** như phố nhỏ.
- Bảng: viền đậm, hàng tiêu đề nền xanh trời. Khối code: nền xanh đậm, chữ sáng, bóng lệch.
- Giọng chữ: vui, thẳng, tự tin; câu ngắn.

## 2. Bộ màu + chữ

| Biến | Mã | Dùng cho |
|---|---|---|
| `--muc` | #2B3150 | viền, chữ đậm, khối nổi bật, bóng |
| `--cam` | #FF8A3D | vỏ robot, nút chính (chữ trắng) |
| `--cam-dam` | #E8671A | link, số liệu nhấn |
| `--xanh` / `--troi-2` / `--troi-1` | #5BC8F5 / #2BA3DC / #8FE3FF | hero, tai robot, đầu bảng |
| `--bac-ha` | #3DD6A3 | nét mặt trên màn hình robot, thanh tin, viền chân trang |
| `--vang` | #FFC94A | sao lấp lánh, chip danh mục |
| `--tim` | #8B7CF6 | điểm nhấn phụ |
| `--hong` | #FF6F61 | má hồng, tim |
| nền nhạt | #DDF4FD #FFE7D6 #D8F7EA #FFF1CC #E7E3FF #FFE0DC | nền thẻ theo chủ đề |

Chữ: **Be Vietnam Pro** 400/600/800 + **Patrick Hand** cho ghi chú viết tay. Tự lưu font vào thư mục của trang
(chỉ lấy bộ latin + vietnamese, tổng ~100 KB) thay vì gọi Google Fonts lúc chạy, cho nhanh và riêng tư.

### Khối CSS nền để dán vào dự án

```css
:root{--muc:#2B3150;--cam:#FF8A3D;--cam-dam:#E8671A;--xanh:#5BC8F5;--troi-2:#2BA3DC;--troi-1:#8FE3FF;
      --bac-ha:#3DD6A3;--vang:#FFC94A;--tim:#8B7CF6;--hong:#FF6F61}
body{font-family:"Be Vietnam Pro",system-ui,sans-serif;color:var(--muc);margin:0}
h1,h2{font-weight:800;line-height:1.15}
mark.to{background:var(--muc);color:#fff;padding:0 .25em;border-radius:6px}
.the{border:3px solid var(--muc);border-radius:16px;background:#fff;padding:20px;
     box-shadow:8px 8px 0 rgba(43,49,80,.16);transition:transform .15s,box-shadow .15s}
.the:hover{transform:translate(-3px,-3px);box-shadow:11px 11px 0 rgba(43,49,80,.16)}
.nut{display:inline-block;background:var(--cam);color:#fff;font-weight:800;text-transform:uppercase;
     border:3px solid var(--muc);border-radius:14px;padding:12px 22px;text-decoration:none;
     box-shadow:0 5px 0 var(--muc);transition:transform .1s,box-shadow .1s}
.nut:active{transform:translateY(5px);box-shadow:0 0 0 var(--muc)}
.ghi-chu{font-family:"Patrick Hand",cursive;transform:rotate(-3deg);display:inline-block;font-size:1.25rem}
.rang-cua{height:18px;background:linear-gradient(135deg,var(--muc) 25%,transparent 25%) -9px 0,
          linear-gradient(225deg,var(--muc) 25%,transparent 25%) -9px 0;background-size:18px 18px}
```

(Đường răng cưa chỉ là ví dụ đơn giản; có thể dùng SVG tam giác nếu muốn sắc hơn.)

## 3. Linh vật: robot AI vỏ cam

- **Ảnh gốc** (luôn dán làm tham chiếu): `assets/robot-goc.jpg` (bản trong suốt `assets/robot-goc-trong-suot-512.webp`).
- Nhận diện cố định: đầu robot **vỏ cam #FF8A3D**, **mảng tóc xanh đậm vuốt lên lệch một bên**,
  **ăng-ten bóng vàng**, **tai tròn xanh trời**, **mặt là màn hình xanh đậm**, nét mặt vẽ bằng đường sáng **xanh bạc hà**.
  Chỉ vẽ **phần đầu**, không thân.
- Đổi cảm xúc = **chỉ đổi hình trên màn hình** + đạo cụ nhỏ bên cạnh. Có sẵn mẫu: vui (gốc), ngạc nhiên,
  nháy mắt, mắt tim. Muốn thêm: suy nghĩ (bóng đèn), buồn ngủ, tự hào…
- Đồ vật phụ (giấy, bút, sách, bánh răng…) **vẽ tự do**, không cần thống nhất nhân vật — chỉ cần đúng ADN mục 1.
- **Kiểm sau khi vẽ**: vỏ còn đúng cam chưa (AI hay đổi sang đỏ san hô → vẽ lại), tóc/ăng-ten/tai đủ chưa.
- Bạn có thể thay robot bằng linh vật của riêng bạn: đổi ảnh gốc, giữ nguyên ADN viền dày + mặt kawaii.

## 4. Mẫu prompt (tiếng Anh cho máy vẽ; thay phần `{…}`)

**Khối phong cách dùng chung** (dán cuối mọi prompt):
```
Style: bold flat vector illustration, extra-thick uniform dark navy outline (#2B3150, very heavy stroke like a marker)
around every shape, chunky rounded geometry, flat solid color fills only (no gradients, no texture, no 3D), limited
palette: sky blue #5BC8F5, coral #FF7A59, sunny yellow #FFC94A, mint green #3DD6A3, soft lilac #A99BFF, orange #FF8A3D
and white. Kawaii face on the main object: two small oval navy eyes with white highlight, small curved smile, tiny coral
blush. A few small four-point yellow sparkles and tiny navy dots around. Pure flat white background.
No sticker border, no drop shadow, no text, no letters, no numbers, no logos, no brand marks. Original character design.
```

**A. Icon đồ vật (vuông 1:1)**
```
Generate an image: a cute {đồ vật} character {đạo cụ/hành động} — represents {ý nghĩa}. {KHỐI PHONG CÁCH}
Centered with generous padding, square 1:1 composition.
```
Ví dụ đã dùng: bong bóng chat đeo cà vạt cầm cốc cà phê (chatbot đi làm), bút chì viết lên thẻ lệnh (viết prompt),
cân hai viên ngọc (chọn công cụ), sách đội mũ tốt nghiệp đeo tai nghe (tự học).
Tránh vật trông giống logo của hãng khác (nút play đỏ kiểu YouTube → ghi rõ "coral play button, not red").

**B. Robot đổi biểu cảm** (đính kèm `assets/robot-goc.jpg`)
```
Use EXACTLY this robot head character from the attached image — same WARM ORANGE (#FF8A3D) helmet shell (must stay
orange, not red), same swept dark navy hair piece, same antenna with yellow ball, same sky-blue ear pieces, same dark navy
screen face with glowing mint line-art features, same extra-thick navy outline and flat vector style. Head only.
Change only the screen expression to {BIỂU CẢM: mô tả mắt + miệng}; {đạo cụ nhỏ bên cạnh}. Square 1:1, centered.
{KHỐI PHONG CÁCH rút gọn}
```

**C. Banner bài viết (16:9, sau cắt 1200×630)**
```
Generate an image: {1 vật chính có mặt} with {2–3 vật phụ} connected by navy dashed lines, a few sparkles —
represents {chủ đề bài}. {KHỐI PHONG CÁCH} Wide 16:9 composition, airy, empty margins.
```
Hậu kỳ: tách nền rồi đặt lên nền nhạt theo màu chủ đề (#DDF4FD…) khổ 1200×630.
**Không vẽ chữ bằng AI** (sai dấu tiếng Việt); chữ nếu cần thì ghép bằng Pillow.

**D. Ảnh hero / landing (16:9, có robot)** — đính kèm ảnh gốc robot
```
{giữ nhân vật như mục B} Wide 16:9 scene: the robot head large on the right third, happy expression; around it small cute
objects with kawaii faces — {danh sách vật} — connected to the robot by navy dashed curvy lines; three small white fluffy
clouds with navy outline. Empty space in the left half for a headline. {KHỐI PHONG CÁCH}
```

**E. Dải đồ vật trên chân trang (3:1)**
```
Wide panoramic 3:1 strip: a row of small cute objects with tiny kawaii faces standing side by side on a thin mint-green
ground line — {8–10 vật}, the robot head in the middle slightly bigger — evenly spaced like a friendly skyline. {KHỐI PHONG CÁCH}
```
(Khung dẹt hơn 3:1 thì nhiều máy vẽ trả sai tỉ lệ — xin 3:1 rồi tự cắt.)

## 5. Prompt dựng landing page (giao cho Claude/AI code)

```
Dựng landing page {chủ đề} theo phong cách KB (skill kb-style-design):
- Thanh tin mảnh nền bạc hà trên cùng; header trắng, viền dưới 5px #2B3150, logo = robot + chữ đậm; 1 nút cam.
- Hero trời xanh gradient (#2BA3DC→#5BC8F5→#8FE3FF) có mây SVG viền đậm; H1 800 với 1 cụm chữ trong khối #2B3150;
  mô tả 1–2 câu; 2 nút (cam + trắng) có bóng đặc phía dưới; ghi chú viết tay Patrick Hand + mũi tên cong; ảnh hero bên phải.
- Đường răng cưa giữa mọi khối khác màu. Các khối xen kẽ trắng / #F4F6FA.
- Lưới thẻ viền 3px + bóng lệch 8px; mỗi thẻ 1 icon đồ vật trên nền nhạt theo màu chủ đề.
- 1 khối "vì sao khác" 3 thẻ, mỗi thẻ 1 biểu cảm robot.
- Dải kêu gọi hành động nền trời xanh + robot suy nghĩ + 1 nút cam.
- Chân trang: dải đồ vật + nền #2B3150, viền trên bạc hà.
- CSS nội tuyến, không jQuery, ảnh WebP có width/height, font tự lưu, chuẩn điện thoại 390px (không tràn ngang).
Dùng khối CSS nền trong skill làm điểm bắt đầu.
```

## 6. Quy trình máy móc

```bash
# 1) soạn danh sách [{"ten","lenh"[, "anh"]}] vào prompt/<lo>.json
# 2) vẽ: một trong hai cách
python3 ../chatgpt-images/scripts/gpt_ve.py prompt/<lo>.json anh-ve/<thu-muc>      # tự động bằng ChatGPT (~1–2 phút/ảnh)
#    hoặc dán từng prompt vào Grok / ChatGPT / Gemini trên web rồi lưu ảnh tay
# 3) ghép bảng xem bằng mắt (PIL) — soát: đúng ADN, robot đúng vỏ cam, không chữ/logo lạ
# 4) tách nền + xuất WebP cho web
python3 scripts/tach-nen.py <anh.jpg> <ra-khong-duoi> --vuong --rong 320       # ra <ra>.png và <ra>-320.webp
```

- Chạy nối tiếp, **không** chạy 2 lô cùng lúc trên một tài khoản (chung hồ sơ trình duyệt).
- Công cụ vẽ đôi khi "treo" vài phút → chạy lại riêng ảnh đó.
- Ảnh gốc AI vẽ lưu riêng; bản dùng trên web là WebP đã tách nền, có `width`/`height`.
- Nội dung ảnh nên sạch: không gợi dục, không bạo lực, không logo hay nhân vật của người khác.

## Lưu ý
- Nếu vẽ tự động qua `chatgpt-images`: tự động hoá giao diện ChatGPT có thể trái điều khoản dịch vụ và bị khoá tài khoản; mỗi tài khoản chỉ dùng một hồ sơ trình duyệt. Đọc phần "Lưu ý" của skill đó trước.
- Phong cách chỉ học đặc điểm chung (nét viền, bố cục, màu). Không chép logo, nhân vật, câu chữ của người khác. Linh vật robot trong `assets/` có thể thay bằng linh vật của riêng bạn.
- Ảnh do AI tạo ra thì bật nhãn nội dung AI theo yêu cầu của từng nền tảng khi đăng.
- Đã chạy thật trên Mac: `scripts/tach-nen.py` tách nền và xuất WebP từ ảnh mẫu. Phần vẽ ảnh bằng AI và dựng landing page chưa thử lại ở bản kho này. Chưa thử thật trên Windows.
