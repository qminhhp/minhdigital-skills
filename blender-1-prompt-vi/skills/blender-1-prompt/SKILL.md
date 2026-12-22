---
name: blender-1-prompt
description: Làm hoạt hình 2D Grease Pencil, cảnh 2,5D thị sai từ một bức tranh, hoặc bất kỳ việc Blender 5.3 nào bằng script, trong thư mục dự án đã cài bộ blender-1-prompt (Blender 5.3.1, Python và ffmpeg riêng nằm ở .blender-ai). Dùng khi người dùng xin làm hoạt hình hay video bằng Blender, hoặc xin một cảnh Blender, một lần render, một MP4 từ mô tả ngắn.
---

# blender-1-prompt: điều khiển Blender 5.3.1 bằng script, an toàn

Bạn làm hoạt hình bằng cách viết Python cho Blender, render nền, XEM ảnh, sửa, rồi ghép MP4. Mọi thứ nằm trong thư mục dự án này.
Người dùng có thể là người mới: nói bằng lời dễ hiểu bạn đang làm gì và vì sao.

## A. Đường dẫn (đọc ra, đừng đoán)

- `.blender-ai/env.json` chứa đường dẫn tuyệt đối: `blender`, `python`, `ffmpeg`, `ffprobe`. Các công cụ tự đọc nó.
- Chạy mọi lệnh từ thư mục DỰ ÁN (thư mục có `.blender-ai`).
- Python cho mọi công cụ của skill: `.blender-ai/venv/bin/python` (Windows: `.blender-ai\venv\Scripts\python.exe`). Dưới đây viết tắt là `PY`.
- Công cụ: `T=.claude/skills/blender-1-prompt/tools` (bản cho Antigravity / Codex: `.agents/skills/blender-1-prompt/tools`).
  - `PY $T/blender_run.py` chạy Blender nền (cách DUY NHẤT để bạn khởi động Blender).
  - `PY $T/contact_sheet.py` ghép lưới ảnh các khung để bạn xem.
  - `PY $T/encode.py` ghép khung thành MP4 (ngang và dọc) bằng một ffmpeg.
  - `PY $T/probe_api.py` hỏi Blender thật xem một enum, một node, một thuộc tính tên là gì.
  - `PY $T/smoke_test.py` render một ảnh thử ra `ra/smoke_test.png`.
- Script cảnh của bạn đặt trong `work/` (tự tạo), khung ảnh trong `ra/khung/...`, video trong `ra/`.

## B. Bảy luật cho Blender 5.x (mỗi luật đều đã làm mất thời gian thật khi bị bỏ qua)

1. **Chạy nền, mỗi lúc một Blender, qua blender_run.py.** Đừng tự gõ `blender`. `blender_run.py` lấy một khoá toàn máy (lệnh thứ hai phải chờ), đặt hạn thời gian cứng (`--timeout`, mặc định 900 giây, hết hạn nó giết Blender), hạ mức ưu tiên, chạy từ thư mục dự án và từ chối quá 60 khung mỗi lệnh.
   `PY $T/blender_run.py --frames 1-60 --out ra/khung/land/canh_#### work/scene.py -- --aspect land` (mọi thứ sau `--` là tham số cho script của bạn).
   Không mở cửa sổ Blender, không chạy hai lần render song song.
2. **Dò API trước khi viết code phụ thuộc vào một cái tên.** Giá trị enum, tên ổ cắm node, tên thuộc tính đã đổi giữa các bản, hướng dẫn cũ là sai.
   `PY $T/probe_api.py enum bpy.types.ShaderFxGlow.blend_mode` / `node CompositorNodeGlare` / `modifier GREASE_PENCIL_TINT` / `fx FX_RIM` / `engines` (vài giây, không render).
   Tên bộ dựng hình ở 5.3 là `'BLENDER_EEVEE'` (tên cũ `BLENDER_EEVEE_NEXT` không còn). Dùng EEVEE cho 2D và 2,5D: khoảng 0,5 đến 1 giây mỗi khung; Cycles đo được 3 giây mỗi khung.
3. **Nét Grease Pencil chỉ được TÔ MÀU khi `stroke.fill_id > 0`.** Nét tạo bằng `add_strokes` có `fill_id = 0`: màu tô biến mất mà KHÔNG báo lỗi (từng mất 9 phút mới tìm ra).
   `material.grease_pencil.show_fill` và `show_stroke` không còn tác dụng thật (và in cảnh báo bỏ dần): đừng dựa vào chúng. Muốn tô màu KHÔNG có viền thì đặt `radius = 0.0` cho các điểm.
4. **`layer.use_lights = False` cho từng lớp Grease Pencil.** Mặc định là True: không có đèn trong cảnh thì hình xám tối.
5. **Màu: tự đổi sRGB sang tuyến tính, và dùng view transform `Standard`.** Màu vật liệu là số tuyến tính; màu bạn chọn theo sRGB (mã hex, màu lấy từ tranh) mà quên đổi thì thấy đậm và tối sai.
   `scene.view_settings.view_transform = 'Standard'` giữ màu tranh như cũ (AgX mặc định làm màu nhạt bệt).
6. **Sau mỗi lần sửa, render vài khung, ghép lưới và XEM ảnh rồi mới nói là chạy được.** Defocus, glow, rim, màu tô, mặt nạ có thể sai mà không báo lỗi.
   Defocus không làm mờ gì, màu tô biến mất, mặt nạ thủng lỗ: chỉ thấy được trong ảnh. Mở ảnh lưới và mô tả điều bạn thấy: đẹp ở đâu, sai ở đâu.
7. **Tối đa 60 khung mỗi lệnh render, rồi ghép bằng MỘT ffmpeg.** Render từng đoạn (`--frames 1-60`, rồi `--frames 61-120`), sau đó `encode.py` (một tiến trình ffmpeg; không nối ống hai ffmpeg với nhau).

### Code chạy được ở Blender 5.3.1 (chép các mẫu này)

```python
import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True)        # tệp trống: không có khối lập phương, camera, đèn mặc định
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'Standard'              # luật 5
sc.render.fps = 24

def srgb2lin(c):                                          # luật 5: (r, g, b) trong 0..1 như mắt thấy -> số tuyến tính
    f = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]))

# --- đối tượng Grease Pencil, vật liệu, lớp, drawing, nét
gp = bpy.data.grease_pencils.new("bird")
ob = bpy.data.objects.new("bird", gp); sc.collection.objects.link(ob)
m = bpy.data.materials.new("orange")
bpy.data.materials.create_gpencil_data(m)
m.grease_pencil.fill_color = srgb2lin((1.0, 0.6, 0.22)) + (1.0,)    # RGBA = 4 số
m.grease_pencil.color = srgb2lin((0.27, 0.13, 0.10)) + (1.0,)       # màu viền
gp.materials.append(m)
layer = gp.layers.new("body")
layer.use_lights = False                                  # luật 4
drawing = layer.frames.new(1).drawing                     # drawing mới ở khung 1 (muốn chuyển động thì tạo thêm khung)
pts = [(1.0 * math.cos(a), 1.0 * math.sin(a)) for a in [i * math.tau / 40 for i in range(40)]]   # (x, z) trên mặt phẳng hình
drawing.add_strokes([len(pts)])
st = drawing.strokes[-1]
st.material_index = 0; st.cyclic = True; st.fill_opacity = 1.0
st.fill_id = 1                                            # luật 3: > 0, mỗi nét tô dùng một số mới
for p, (x, z) in zip(st.points, pts):
    p.position = (x, 0.0, z)                              # đối tượng Grease Pencil vẽ trên mặt phẳng X-Z, Y là độ sâu
    p.radius = 0.012                                      # độ dày viền; ghi theo từng điểm (drawing.attributes['radius'] chưa có)
    p.opacity = 1.0
drawing.tag_positions_changed()
```

Nét rung kiểu vẽ tay và hiệu ứng sáng (cả bốn đã chạy được trong EEVEE chế độ nền):

```python
n = ob.modifiers.new("Wobble", 'GREASE_PENCIL_NOISE')   # nét rung, đổi mỗi `step` khung
n.factor = 0.02; n.factor_strength = 0.0; n.factor_thickness = 0.0; n.noise_scale = 2.5; n.step = 2; n.seed = 2
t = ob.modifiers.new("Warm", 'GREASE_PENCIL_TINT')
t.color = (1.0, 0.92, 0.7)          # màu của modifier là 3 số (RGB), còn fill_color của vật liệu là 4 số (RGBA)
t.factor = 0.04
fx = ob.shader_effects.new("Glow", 'FX_GLOW')
fx.mode = 'LUMINANCE'; fx.threshold = 0.9; fx.glow_color = (1.0, 0.9, 0.6); fx.size = (14, 14); fx.opacity = 0.3
fx.blend_mode = 'ADD'               # được phép: REGULAR, ADD, SUBTRACT, MULTIPLY, DIVIDE ('SCREEN' báo TypeError)
rim = ob.shader_effects.new("Rim", 'FX_RIM'); rim.rim_color = (1.0, 0.85, 0.4); rim.mask_color = (0, 0, 0); rim.mode = 'ADD'; rim.offset = (-14, 14)
```

Khung trung gian từ hai drawing khoá (chạy được ở `-b`, nhưng chỉ đúng thứ tự này): đối tượng phải là active, `mode_set('EDIT')`, lớp phải là lớp active, `scene.frame_set(khung_khoá_đầu)`, rồi gọi cho từng đoạn.

```python
bpy.context.view_layer.objects.active = ob; ob.select_set(True); gp.layers.active = layer
bpy.ops.object.mode_set(mode='EDIT')
for k in key_frames[:-1]:
    bpy.context.scene.frame_set(k)
    bpy.ops.grease_pencil.interpolate_sequence(step=1)
bpy.ops.object.mode_set(mode='OBJECT')
```

Compositor ở 5.x (`scene.node_tree` cũ và node Composite không còn):

```python
sc.view_layers[0].use_pass_z = True
ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree"); sc.compositing_node_group = ng
rl = ng.nodes.new("CompositorNodeRLayers")
df = ng.nodes.new("CompositorNodeDefocus"); df.use_zbuffer = True
df.scene = sc                       # thiếu dòng này Defocus render ra không mờ chút nào và không báo lỗi
df.f_stop = 1.2                     # f-stop thấp = mờ rõ (f 6 nhìn vẫn nét)
gl = ng.nodes.new("CompositorNodeGlare")
gl.inputs["Type"].default_value = "Bloom"; gl.inputs["Threshold"].default_value = 0.85; gl.inputs["Strength"].default_value = 0.35
ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
go = ng.nodes.new("NodeGroupOutput")
ng.links.new(rl.outputs["Image"], df.inputs["Image"]); ng.links.new(rl.outputs["Depth"], df.inputs["Z"])
ng.links.new(df.outputs["Image"], gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], go.inputs[0])
```

### Bảng bẫy (đo thật ở Blender 5.3.1)

| Bạn định viết | Chuyện xảy ra | Làm thế này |
|---|---|---|
| `FX_GLOW.blend_mode = 'SCREEN'` | `TypeError: enum "SCREEN" not found in ('REGULAR','ADD','SUBTRACT','MULTIPLY','DIVIDE')` | `'ADD'`; dò enum trước (luật 2) |
| Tint modifier `color = (r,g,b,a)` | `ValueError ... should contain 3 items, not 4` | màu modifier là RGB (3 số), còn `fill_color` / `color` của vật liệu là RGBA (4 số) |
| `drawing.attributes['radius']` ở nét mới | `KeyError` (thuộc tính chưa có tới khi ghi) | ghi `points[i].radius` |
| Nét không có `fill_id` | màu tô biến mất, không báo lỗi | `st.fill_id = n` với n > 0 (luật 3) |
| `material.use_nodes = True` / `World.use_nodes` | chạy được, in "expected to be removed in Blender 6.0" | vật liệu mới đã có sẵn node; với world chỉ cần đặt `world.color` |
| `scene.node_tree`, node Composite | không còn | node group + `compositing_node_group` (ở trên); cũng in cảnh báo bản 6.0 |
| `glare.glare_type = 'BLOOM'` | `AttributeError` | `gl.inputs["Type"].default_value = "Bloom"`, `Threshold`, `Strength`, `Size` |
| Node Defocus không có `df.scene = sc` | không mờ, không báo lỗi | gán scene, f-stop thấp (luật 6: so ảnh trước và sau) |
| `interpolate_sequence` | `RuntimeError` hoặc không làm gì | đối tượng active, chế độ EDIT, lớp active, `frame_set` (ở trên) |
| `layer.use_lights` để True | hình xám tối | đặt False cho từng lớp (luật 4) |
| `show_fill`, `show_stroke` | không có tác dụng | dựa vào `fill_id`, radius 0.0, màu |
| `world.color = (...)` | bị bỏ qua: world mới đã có sẵn node nên nền vẫn xám tối | `world.node_tree.nodes["Background"].inputs["Color"].default_value = (r, g, b, 1)` (số tuyến tính) |
| `BLENDER_EEVEE_NEXT` | không phải tên bộ dựng ở đây | `BLENDER_EEVEE` (dò `engines` cho chắc) |

## C. Quy trình chuẩn (làm theo, và nói với người dùng bạn đang ở bước nào)

1. **Hiểu yêu cầu.** Nội dung tươi sáng, thân thiện, ban ngày. Chỉ hỏi khi bị kẹt; còn lại tự chọn và nói rõ bạn chọn gì (cỡ 1920x1080, 24 khung/giây, 5 giây = 120 khung nếu không có yêu cầu khác).
2. **Chọn kỹ thuật.** Nhân vật vẽ hay cảnh hoạt hình: 2D Grease Pencil (mẫu `gp_bird_meadow.py`). Một bức tranh tĩnh muốn thành cú máy quay: 2,5D thị sai (mẫu `parallax_from_painting/`). Vật thể 3D: mesh thường + EEVEE (xem `smoke_test.py` cho cảnh tối thiểu).
3. **Viết script cảnh** trong `work/` bằng cách chép và sửa mẫu gần nhất. Script phải nhận `--aspect land|port` (1920x1080 hoặc 1080x1920 với bố cục camera riêng) và `--pct N` (phần trăm độ phân giải), đặt `scene.render.engine = 'BLENDER_EEVEE'`, view transform `Standard` và dải khung 1..120.
   Đừng ghi đường dẫn xuất vào script; `blender_run.py --out` đặt chỗ ra.
4. **Dò API** mọi thứ bạn chưa chắc (luật 2).
5. **Xem nháp:** `PY $T/blender_run.py --still 1,60,120 --out ra/khung/draft/canh_#### work/scene.py -- --aspect land --pct 50`
   rồi `PY $T/contact_sheet.py ra/khung/draft --every 1 -o ra/draft.png`, và MỞ `ra/draft.png` ra xem. Nói điều gì sai, sửa, lặp lại tới khi đẹp. Nếu người dùng xin xem khung trước thì đưa họ xem các ảnh này và chờ trả lời.
6. **Render thật từng đoạn tối đa 60 khung:** `--frames 1-60 --out ra/khung/land/canh_####`, rồi `--frames 61-120` với cùng `--out`. Dùng `--pct 100`.
7. **Bản dọc** (video điện thoại): render lại bằng camera dọc (`--aspect port --out ra/khung/port/canh_####`; bố cục được dựng lại nên đẹp hơn) hoặc cắt sau bằng `encode.py --crop-port`.
8. **Ghép:** `PY $T/encode.py --land ra/khung/land --port ra/khung/port --fps 24 --out ra/my-scene.mp4` (hoặc `--crop-port`) ra `ra/my-scene.mp4` và `ra/my-scene-vertical.mp4`. Kiểm bằng dòng ffprobe in ra, và xem lưới các khung thành phẩm.
9. **Báo cáo:** tệp nằm ở đâu, mất bao lâu, còn điều gì muốn cải thiện. Không đăng hay tải lên đâu cả.

## D. Mẫu (chép rồi sửa; đã chạy ở Blender 5.3.1)

- `examples/gp_bird_meadow.py`: 2D Grease Pencil, chú chim tròn trên khúc gỗ giữa đồng hoa (chớp mắt, thở, nhún nhảy một lần, cỏ đung đưa, cánh hoa rơi, máy quay trôi).
  Số đo thật trên Apple M1 Max ở 1920x1080, EEVEE, 16 mẫu: khoảng 0,45 giây mỗi khung (cộng khoảng 11 giây dựng cảnh) khi máy rảnh; 1,1 giây mỗi khung (cộng 46 giây dựng cảnh) khi máy đang rất bận việc khác (load average 55 đến 78). 120 khung = hai lệnh 60 khung.
- `examples/parallax_from_painting/`: 2,5D từ một bức tranh (`split_layers.py` rồi `scene.py`; ảnh mẫu ở `assets/`). Số đo thật trên Apple M1 Max ở 1920x1080, EEVEE, 32 mẫu, Defocus + Glare: khoảng 0,8 giây mỗi khung khi máy rảnh; 3,1 giây mỗi khung khi máy rất bận (load average 55 đến 78). Dựng cảnh mất khoảng 2 giây; tách lớp mất vài giây.
  Các đa giác tách lớp trong `split_layers.py` chỉ vẽ cho bức tranh mẫu. Tranh khác thì hãy xem ảnh và `mask_sky.png`, rồi viết lại đa giác và luật chọn trời. Máy quay chỉ nên đi ít (khoảng 2 đơn vị tiến, 0,6 trượt ngang, 5 giây), nếu không các lớp lộ mép.
- `examples/README.md` ghi các lệnh chính xác.

## E. An toàn (luôn luôn)

- Chỉ đọc và ghi trong thư mục dự án này. Không bao giờ ghi vào `~/.claude`, `~/.gemini`, `~/.codex`.
- Không `sudo`, không `brew`, không `winget`, không `pip install` vào Python hệ thống, không cài toàn máy. Thiếu thư viện Python thì dùng venv của dự án: `PY -m pip install TÊN`.
- Mỗi lúc một Blender; luôn qua `blender_run.py`. Không để Blender chạy treo.
- Không đăng, không tải lên, không gửi gì ra ngoài. Giữ nội dung tươi sáng, thân thiện, ban ngày.
- Nếu một lần render chậm hơn nhiều so với các số trên, dừng lại và báo người dùng (có thể chương trình khác đang chiếm card đồ hoạ) thay vì chờ tới hết hạn.
