---
name: doc-chu-trong-anh-mac
description: Đọc chữ trong ảnh chụp, ảnh scan, hoá đơn, bảng giá bằng bộ đọc chữ có sẵn của máy Mac (Vision framework, hỗ trợ tiếng Việt), ra văn bản hoặc bảng CSV. Ảnh được xử lý ngay trên máy, không gửi lên mạng. Chỉ Mac. Dùng khi người dùng nói "đọc chữ trong ảnh", "OCR ảnh này", "gom chữ trong các ảnh hoá đơn vào một bảng", "chép lại chữ trong ảnh chụp".
---

# Đọc chữ trong ảnh (Chỉ Mac)

Dùng bộ nhận dạng chữ có sẵn trong macOS, không cần tài khoản, không cần mạng, không gửi ảnh đi đâu.

**Chỉ Mac.** Bộ đọc chữ này là một phần của macOS, không có trên Windows.

## Cài đặt

1. Máy Mac có macOS 13 trở lên (tiếng Việt được hỗ trợ từ bản này).
2. Công cụ lập trình của Apple (để biên dịch một tệp Swift nhỏ, chỉ làm một lần):

```
xcode-select --install
```

3. Python 3.10 trở lên. Chỉ cần thư viện chuẩn để chạy lệnh đọc chữ; Pillow chỉ cần nếu bạn muốn tạo ảnh mẫu (`pip install pillow`).

## Cách dùng

```
python3 scripts/doc_chu.py anh1.png anh2.jpg
python3 scripts/doc_chu.py thu-muc-anh --ra ket-qua.csv
python3 scripts/doc_chu.py thu-muc-anh --ra ket-qua.txt
```

- Lần đầu chạy, script tự biên dịch `scripts/ocr.swift` thành chương trình `ocr` đặt trong `~/.cache/doc-chu-trong-anh-mac/`.
- Kết quả CSV có ba cột: `tep` (tên ảnh), `so_dong`, `dong_chu`. Mở bằng Excel hoặc Google Sheets được.
- Muốn gọi thẳng chương trình Swift, không qua Python:

```
swiftc -O scripts/ocr.swift -o ocr
./ocr anh1.png anh2.png
```

Ra từng khối `===== tên-ảnh =====` rồi từng dòng chữ từ trên xuống dưới.

Đổi ngôn ngữ nhận dạng: thêm `--ngon-ngu vi-VN,en-US` (mặc định) hoặc `--lang=...` khi gọi `ocr`.

Thử ngay với ảnh mẫu tự soạn:

```
python3 vi-du/tao_anh_mau.py
python3 scripts/doc_chu.py vi-du/anh --ra ket-qua.csv
```

Kết quả mẫu: `vi-du/ket-qua-mau.csv`.

## Ví dụ câu gõ với Claude

- "Đọc chữ trong các ảnh hoá đơn trong thư mục này và gom vào một bảng."
- "Chép lại chữ trên ảnh chụp bảng giá này thành văn bản."
- "Đọc chữ từ 30 ảnh scan, xuất CSV rồi giúp tôi soát lại các dòng có số tiền."

## Giới hạn

- **Chữ Việt có dấu vẫn sai.** Trong ảnh mẫu, "BẢNG GIÁ" bị đọc thành "BÁNG GIÁ" và "HOÁ" thành "HÓÁ". Luôn soát bằng mắt, nhất là tên riêng, số tiền, mã số.
- Một dòng có khoảng trống lớn (tên món và giá cách xa) có thể bị tách thành hai dòng; kết quả có thể không đủ để dựng lại bảng đúng cột.
- Ảnh mờ, nghiêng nhiều, chữ viết tay, ảnh chụp lệch sáng cho kết quả kém. Chụp thẳng, đủ sáng, độ phân giải đủ lớn.
- Chỉ đọc chữ, không hiểu bố cục bảng.

## Lưu ý

- Ảnh chứa thông tin cá nhân (căn cước, hoá đơn có tên và số điện thoại) vẫn nằm trên máy bạn, nhưng đừng đưa kết quả cho người khác nếu chưa được phép.
- Chỉ đọc ảnh bạn có quyền sử dụng.
- Đã chạy thử trên Mac với ảnh tự soạn. Không chạy được trên Windows.
