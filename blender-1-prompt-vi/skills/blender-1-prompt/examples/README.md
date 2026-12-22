# Mẫu

Chạy mọi lệnh từ thư mục DỰ ÁN (thư mục có `.blender-ai`). Lệnh viết cho Mac; trên Windows dùng `.blender-ai\venv\Scripts\python.exe` thay cho `.blender-ai/venv/bin/python` và dấu `\` trong đường dẫn.
Với Antigravity / Codex, bản skill nằm ở `.agents/skills/blender-1-prompt` (giống hệt). Khung ngang ra `ra/khung/land/`, khung dọc ra `ra/khung/port/`. Mỗi lệnh nằm trên một dòng.

## 1. `gp_bird_meadow.py`: 2D Grease Pencil (chú chim tròn trên khúc gỗ giữa đồng hoa, 5 giây)

```
# xem nhanh khung 1, 60 và 120 ở nửa kích thước, rồi ghép lưới ảnh để mở xem
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --still 1,60,120 --out ra/khung/draft/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect land --pct 50
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/contact_sheet.py ra/khung/draft --every 1 -o ra/draft.png

# render thật, hai đoạn 60 khung (1920x1080)
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 1-60   --out ra/khung/land/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect land --pct 100
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 61-120 --out ra/khung/land/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect land --pct 100

# bản dọc với camera dọc riêng (1080x1920), rồi ghép cả hai MP4
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 1-60   --out ra/khung/port/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect port --pct 100
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 61-120 --out ra/khung/port/canh_#### .claude/skills/blender-1-prompt/examples/gp_bird_meadow.py -- --aspect port --pct 100
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/encode.py --land ra/khung/land --port ra/khung/port --fps 24 --out ra/bird.mp4
```
Tham số của script, sau dấu `--`: `--aspect land|port`, `--pct N`, `--samples N` (mặc định 16), `--nofx` (tắt hiệu ứng shader), `--nomod` (tắt modifier), `--n N` (số khung).
Đo trên Apple M1 Max, ở 1920x1080, EEVEE, 16 mẫu: khoảng 0,45 giây mỗi khung (cộng khoảng 11 giây dựng cảnh) khi máy rảnh; 1,1 giây mỗi khung (cộng 46 giây dựng cảnh) khi máy đang rất bận việc khác (load average 55 đến 78).

## 2. `parallax_from_painting/`: máy quay 2,5D trôi qua một bức tranh (5 giây)

```
# 1) cắt tranh mẫu thành các lớp (Python thường, không cần Blender): ghi work/parallax_layers/layer-*.png và mask_sky.png
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/examples/parallax_from_painting/split_layers.py

# 2) xem nhanh, rồi render thật hai đoạn
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --still 1,60,120 --out ra/khung/draft/canh_#### .claude/skills/blender-1-prompt/examples/parallax_from_painting/scene.py -- --aspect land --pct 50
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/contact_sheet.py ra/khung/draft --every 1 -o ra/draft.png
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 1-60   --out ra/khung/land/canh_#### .claude/skills/blender-1-prompt/examples/parallax_from_painting/scene.py -- --aspect land
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/blender_run.py --frames 61-120 --out ra/khung/land/canh_#### .claude/skills/blender-1-prompt/examples/parallax_from_painting/scene.py -- --aspect land

# 3) MP4: bản ngang cộng bản dọc cắt từ giữa khung
.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/encode.py --land ra/khung/land --crop-port --fps 24 --out ra/parallax.mp4
```
Tham số của cảnh, sau dấu `--`: `--aspect land|port`, `--pct N`, `--layers DIR`, `--dolly 2.0`, `--dx 0.6`, `--samples 32`, `--noeffect`, `--save TỆP.blend`.
Đo trên Apple M1 Max, ở 1920x1080, EEVEE, 32 mẫu, Defocus + Glare: khoảng 0,8 giây mỗi khung khi máy rảnh; 3,1 giây mỗi khung khi máy rất bận (load average 55 đến 78).

**Lưu ý về đa giác tách lớp.** Các đa giác trong `split_layers.py` (đường sống núi, đồi, đường đi, tường đá và cây bên phải) và đường chân trời `V_H` trong `scene.py` được làm cho bức tranh mẫu `assets/painting.jpg`.
Với tranh khác, AI phải XEM ảnh (và xem `mask_sky.png`) rồi viết lại các đa giác và luật chọn trời. Mép các lớp là phần cần có mắt người (hoặc mắt AI).
Ba ảnh mẫu chỉ là ảnh minh hoạ nhỏ, để thử ví dụ.
