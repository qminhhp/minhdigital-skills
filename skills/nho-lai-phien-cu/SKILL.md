---
name: nho-lai-phien-cu
description: Tìm lại các phiên làm việc Claude Code cũ bằng từ khoá (lệnh đã chạy, file đã sửa, câu trả lời, lời nhắc của bạn), kể cả gõ không dấu. Chỉ mục nằm trên máy bạn, không cần model để tìm. Dùng khi người dùng hỏi "lần trước làm cái báo giá thế nào", "đã sửa file này chưa", "tuần trước làm gì", hoặc cần xem lại lệnh, kết quả, file của một phiên trước.
---

# Nhớ lại phiên làm việc cũ

Claude Code ghi mỗi phiên thành một file `.jsonl` trong `~/.claude/projects/` (Windows: `%USERPROFILE%\.claude\projects\`). Skill này đọc các file đó, lập một chỉ mục tìm kiếm toàn văn (SQLite FTS5) rồi cho bạn tìm lại bằng từ khoá. Không gọi model nào, không gửi dữ liệu đi đâu.

## Lưu ý (đọc trước khi dùng)

**Chỉ mục chứa mọi thứ đã gõ và đã hiện ra trong các phiên**: lời nhắc của bạn, lệnh đã chạy, kết quả lệnh, nội dung file đã sửa. Trong đó có thể có mật khẩu, khoá API, đường dẫn riêng, dữ liệu khách. Vì vậy:

- Chỉ mục (`~/.nho/nho.db`) **chỉ nằm trên máy bạn**. Không chép lên mạng, không đưa vào kho git, không gửi cho người khác, không đồng bộ lên thư mục chia sẻ.
- Không lưu kết quả lệnh và lệnh: đặt biến môi trường `NHO_BO_LOAI=ket_qua,lenh` trước khi nạp.
- Muốn xoá sạch: `python3 scripts/nho.py xoa-chi-muc` (chỉ xoá chỉ mục, không động vào bản ghi phiên gốc của Claude Code).

## Cài đặt

1. Cần Python 3.10 trở lên. Mac: `python3`. Windows: `python` (hoặc `py -3`). Không cần cài thêm thư viện.
2. Chép thư mục `nho-lai-phien-cu` vào `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`). Với agent khác đọc được `SKILL.md`, chép vào thư mục skill của agent đó.
3. Kiểm: `python3 ~/.claude/skills/nho-lai-phien-cu/scripts/nho.py gan-day` (Windows PowerShell: `python "$env:USERPROFILE\.claude\skills\nho-lai-phien-cu\scripts\nho.py" gan-day`). Lần đầu máy nạp toàn bộ phiên cũ, có thể mất vài chục giây nếu bạn có nhiều phiên.

Không cần hook: mỗi lần `tim` và `gan-day` máy tự nạp thêm phần mới trước. Nếu muốn chỉ mục luôn mới (tuỳ chọn), thêm hook vào `~/.claude/settings.json`:

```json
{"hooks": {"Stop": [{"hooks": [{"type": "command",
  "command": "python3 ~/.claude/skills/nho-lai-phien-cu/scripts/nho.py hook Stop"}]}]}}
```

Windows: đổi `command` thành `python "%USERPROFILE%\\.claude\\skills\\nho-lai-phien-cu\\scripts\\nho.py" hook Stop`.

## Cách dùng

`SKILL_DIR` là thư mục chứa file này. Cụm nhiều từ phải đặt trong dấu nháy kép.

```bash
python3 SKILL_DIR/scripts/nho.py tim "bảng giá" [--so 10] [--du-an tên-thư-mục] [--tu 2026-09-01] [--den 2026-09-30] [--loai prompt|lenh|tra_loi|ket_qua|file]
python3 SKILL_DIR/scripts/nho.py xem <8 ký tự đầu của id phiên>
python3 SKILL_DIR/scripts/nho.py xem <id> --day-du <số dòng>
python3 SKILL_DIR/scripts/nho.py gan-day --so 20
```

1. **Tìm.** Gõ không dấu vẫn khớp có dấu (`bao gia` = `báo giá`). Kết quả gom theo phiên: `id | ngày giờ | dự án | tiêu đề`, hai đoạn khớp `[loại #dòng]`, và các file đã sửa.
   - Tìm không ra thì bớt từ, bỏ từ chung chung, thử `--loai lenh` (lệnh đã chạy) hoặc `--loai prompt` (lời bạn đã nhắc).
2. **Xem một phiên.** `xem <id>` in dòng thời gian: lời nhắc, lệnh, file, câu trả lời rút gọn.
3. **Cần nguyên văn.** Lấy số `#dòng` trong kết quả rồi `xem <id> --day-du <dòng>`.
4. **Trả lời người dùng**: ngày, phiên nào, làm gì, kết quả, file hoặc đường dẫn liên quan. Nếu phiên có file báo cáo thì đọc thẳng file đó, không đoán.

Biến môi trường tuỳ chọn: `NHO_DIR` (nơi đặt chỉ mục, mặc định `~/.nho`), `NHO_PROJECTS` (nơi có bản ghi phiên), `NHO_BO_LOAI` (loại đoạn không lưu).

## Ví dụ câu gõ

- "Lần trước tôi làm cái báo giá thế nào, tìm lại giúp."
- "Tuần trước tôi sửa file nào trong dự án website?"
- "Tìm phiên có lệnh `ffmpeg` hôm thứ Hai."

## Giới hạn

- Chỉ tìm được các phiên Claude Code còn giữ bản ghi trong thư mục `projects`; Claude Code xoá bản ghi cũ theo cài đặt của nó thì chỉ mục vẫn giữ phần đã nạp.
- Kết quả lệnh cắt ở 2.000 ký tự, câu trả lời ở 8.000 ký tự, mỗi đoạn.
- Tìm theo từ khoá, không hiểu nghĩa: dùng nhiều cách gọi cho cùng một việc nếu không ra.
- Đã chạy thật trên Mac với bản ghi phiên mẫu (nạp, tìm có/không dấu, lọc theo dự án và ngày, xem phiên, xem nguyên văn dòng, hook, bỏ loại đoạn, xoá chỉ mục). Chưa thử thật trên Windows (cần Python có SQLite FTS5, bản python.org có sẵn).
