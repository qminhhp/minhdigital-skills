---
name: image-bg-remove
description: Tách nền trắng của ảnh do AI vẽ (logo, sticker, nhân vật, ảnh sản phẩm) thành PNG hoặc WebP trong suốt, cắt sát, đệm vuông tuỳ chọn. Chỉ xoá vùng trắng nối liền với mép ảnh nên mắt, răng, chữ trắng bên trong hình được giữ nguyên. Dùng khi người dùng nói "tách nền ảnh này", "làm PNG trong suốt", "xoá nền trắng", "làm sticker", "cắt sát logo".
---

# Tách nền ảnh

Biến ảnh nền trắng thành ảnh nền trong suốt, chạy hoàn toàn trên máy bạn, không gửi ảnh đi đâu.

## Cài đặt

Cần Python 3.10 trở lên (Mac và Windows đều chạy được).

```
pip install pillow numpy scipy
```

## Cách dùng

```
python scripts/tach_nen.py <ảnh-vào> <đường-dẫn-ra-không-đuôi> [tuỳ chọn]
```

| Tuỳ chọn | Ý nghĩa |
|---|---|
| `--vuong` | đệm thành ảnh vuông (hợp làm biểu tượng, sticker) |
| `--dem 0.06` | lề quanh hình, tính theo tỉ lệ cạnh dài (mặc định 0,06) |
| `--rong 512,256` | xuất thêm bản WebP với các chiều rộng này |
| `--nguong 238` | điểm sáng tối thiểu để coi là "trắng" (0 đến 255). Nền hơi xám thì hạ xuống 225 |

Ví dụ:

```
python scripts/tach_nen.py anh-goc.jpg ket-qua/logo --vuong --rong 512,128
```

Ra `ket-qua/logo.png`, `ket-qua/logo-512.webp`, `ket-qua/logo-128.webp`.

Thử ngay với ảnh mẫu tự vẽ:

```
python vi-du/tao_anh_mau.py
python scripts/tach_nen.py vi-du/anh-mau.png ket-qua/mau --vuong
```

Kết quả mẫu đã làm sẵn ở `vi-du/anh-mau-ket-qua.png`: hai "mắt" trắng nằm trong hình tròn vẫn còn, nền ngoài đã trong suốt.

## Ví dụ câu gõ với Claude

- "Tách nền trắng ảnh này thành PNG trong suốt, đệm vuông."
- "Tách nền cả thư mục ảnh sticker này, mỗi ảnh xuất thêm bản WebP rộng 256."

## Cách hoạt động

1. Coi điểm ảnh là "trắng" khi cả ba kênh màu đều sáng và gần như không lệch màu.
2. Gom các điểm trắng thành từng mảng liền nhau, chỉ giữ những mảng chạm mép ảnh làm nền.
3. Làm mềm viền một chút để không bị răng cưa, rồi cắt sát và thêm lề.

## Giới hạn

- Chỉ xử lý nền trắng hoặc gần trắng. Nền màu, nền chuyển sắc, ảnh chụp thật phức tạp không hợp.
- Nếu một phần của hình cũng trắng và chạm mép ảnh (ví dụ nhân vật mặc áo trắng cắt sát mép), phần đó sẽ bị coi là nền. Hãy chừa lề trắng quanh hình khi vẽ.
- Viền mềm chỉ làm trong 2 điểm ảnh; hình có lông, tóc mảnh thì nên kiểm lại bằng mắt trên nền màu tối.

## Lưu ý

- Luôn xem lại kết quả bằng mắt trên cả nền sáng và nền tối trước khi dùng.
- Chỉ xử lý ảnh bạn có quyền sử dụng.
- Đã chạy thử trên Mac. Chưa thử trên Windows.
