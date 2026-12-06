---
name: slide-decks
description: "Làm bộ slide PowerPoint (.pptx) từ tài liệu hoặc ý tưởng của người dùng: gọn chữ, không tràn khung, có ghi chú người nói, dùng được file slide mẫu của công ty. Dùng khi người dùng nói: làm slide, làm PowerPoint, làm bài thuyết trình, trình bày lại báo cáo thành slide, họp, đào tạo nội bộ."
---

# Làm slide

SKILL_DIR là thư mục chứa file này. Kết quả ghi vào `ket-qua/` trong thư mục làm việc của người dùng. Lệnh `python` không chạy được thì thử `py -3` hoặc `python3`.

## Luật bắt buộc
1. Thiếu thông tin thì hỏi (đối tượng nghe, thời lượng, ý chính). Không tự bịa số liệu, tên, ngày.
2. Không được báo "xong" khi chưa chạy `kiem_tra.py`. Dán NGUYÊN VĂN báo cáo cho người dùng. Dòng cuối `KET QUA: KHONG DAT` thì sửa dàn ý và chạy lại (tối đa 3 vòng).
3. Không sửa file gốc, không gửi file đi đâu.

## Các bước
1. Hỏi: nói cho ai, bao lâu (khoảng 1 phút một slide), có file slide mẫu của công ty không.
2. Đọc tài liệu gốc (nếu có), chọn ý chính. Mỗi slide một ý, tối đa 7 gạch đầu dòng, mỗi gạch ngắn. Số liệu lấy đúng từ tài liệu.
3. Viết dàn ý Markdown vào `ket-qua/dan-y.md`. Các slide cách nhau bằng dòng chỉ có `---`:
   - `# Tiêu đề` (slide đầu là slide tựa đề, thêm `## Phụ đề`)
   - `- ý chính`, thụt 2 ký tự cho ý con, `**đậm**` để nhấn
   - `@cot` chia hai cột; `| A | B |` bảng (dòng đầu là tiêu đề cột)
   - `> lời người nói` ghi chú, mỗi slide nên có
   - `@chuong` slide phân chương; `@ket` slide kết
   Ví dụ đủ ở `vi-du/dan-y.md` trong thư mục skill này.
4. Tạo slide:
   `python SKILL_DIR/scripts/tao_slide.py --dan-y ket-qua/dan-y.md --ra ket-qua/bai-trinh-bay.pptx`
   Có mẫu của công ty: thêm `--mau mau.pptx` (dùng đúng bố cục và font của mẫu).
5. Kiểm tra:
   `python SKILL_DIR/scripts/kiem_tra.py ket-qua/bai-trinh-bay.pptx --dan-y ket-qua/dan-y.md`
6. Dán nguyên báo cáo. Nếu máy có PowerPoint, nhắc người dùng mở lướt một lượt để xem mắt thường.

## Cài đặt
- Python 3.10 trở lên. Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`).
- Thư viện: `pip install python-pptx pillow` (Windows: `python -m pip install python-pptx pillow`).
- Chép thư mục skill này vào `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`) hoặc thư mục skill của agent bạn dùng.

## Ví dụ câu gõ
- "Làm 10 slide giới thiệu công ty từ tài liệu này."
- "Trình bày lại báo cáo quý thành slide, có ghi chú cho người nói."
- "Dùng file slide mẫu của công ty để làm bài đào tạo nội bộ."

## Lưu ý
- Slide gọn chữ nên số liệu và tên riêng vẫn phải tự soát; skill không tự bịa số.
- Đã chạy thật trên Mac (cả có và không có file mẫu); chưa thử thật trên Windows và PowerPoint bản tiếng Anh.
