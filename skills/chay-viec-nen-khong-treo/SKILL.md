---
name: chay-viec-nen-khong-treo
description: Quy tắc và lệnh mẫu (Mac, Linux, Windows PowerShell) để chạy việc nặng ở nền mà không treo máy hay treo âm thầm - đặt hạn cứng, đo "đứng" bằng thời gian CPU chứ không bằng trạng thái tiến trình, không nối nhiều tiến trình nặng qua ống, mỗi việc nặng một khoá hàng chờ, vòng chờ luôn có hạn. Dùng khi người dùng nói "chạy việc dựng video này ở nền", "việc này chạy cả đêm", "máy bị treo khi chạy hàng loạt", "kiểm xem việc nền có bị đứng không", hoặc khi agent sắp chạy một lệnh có thể kéo dài hơn vài phút.
---

# Chạy việc nền không treo

Việc nền hỏng theo hai kiểu: **ăn hết máy** (nhiều việc nặng chạy cùng lúc) và **treo âm thầm** (tiến trình vẫn "đang chạy" trong danh sách nhưng không làm gì, không ai hay). Năm quy tắc dưới đây chặn cả hai.

## Cài đặt

- Quy tắc và lệnh mẫu: không cần cài gì. Chép thư mục này vào `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`).
- Công cụ tiện tay `scripts/chay_co_han.py` (hạn cứng + báo đứng + khoá hàng chờ): Python 3.10+, không cần thư viện. Mac gõ `python3`, Windows gõ `python`.
- Mac cần `perl` (có sẵn). Linux dùng `timeout`. Windows dùng PowerShell 5.1 trở lên (có sẵn từ Windows 10).

## Năm quy tắc

1. **Mọi việc nền phải có hạn cứng.** Không có việc nào được chạy "đến khi xong". Hết hạn là bị diệt và báo, không chờ.
2. **"Đứng" đo bằng thời gian CPU, không bằng trạng thái.** Lấy vài mẫu thời gian CPU cách nhau 30 đến 60 giây; **không tăng là đứng**, dù trạng thái tiến trình trông bình thường (đang ngủ, đang dừng, "running"). Ngoại lệ: việc chờ mạng hoặc ổ đĩa dùng ít CPU nhưng không hỏng; với các việc đó, đo thêm thứ khác (kích thước file đầu ra có tăng không).
3. **Không nối nhiều tiến trình nặng qua ống vào cùng một script.** Hai ba tiến trình nặng (ví dụ hai lệnh `ffmpeg` đọc và ghi qua ống) nối nhau thì chỉ cần một đầu bị hãm là cả dây đứng gần như hẳn, mà trông vẫn "chạy". Làm tuần tự: tiến trình 1 ghi ra file tạm, xong rồi tiến trình 2 đọc file tạm đó. **Mỗi việc chỉ một tiến trình nặng mỗi lúc.**
4. **Việc nặng xếp hàng qua một khoá.** Nhiều agent hoặc nhiều script cùng đòi CPU, ổ đĩa, GPU thì máy cạn tài nguyên. Mỗi loại việc nặng dùng một khoá; ai đến sau thì chờ (có hạn, xem quy tắc 5).
5. **Vòng chờ nào cũng có hạn và có mốc báo.** Không viết `while true` chờ một file hay một trạng thái mà không có giờ chết. Đã nói với người dùng "khoảng 2 giờ" thì quá mốc đó phải tự kiểm và báo, không chờ họ hỏi.

## Công cụ: `scripts/chay_co_han.py`

Chạy một lệnh bất kỳ với hạn cứng, báo "đứng", khoá hàng chờ:

```bash
# hạn 2 giờ, đo CPU mỗi 30 giây, 4 lần liên tiếp không tăng thì CẢNH BÁO ĐỨNG
python3 scripts/chay_co_han.py --han 7200 -- python3 viec_nang.py

# diệt luôn khi đứng; mỗi lần chỉ một việc tên "video", chờ khoá tối đa 30 phút
python3 scripts/chay_co_han.py --han 7200 --khoa video --cho-khoa 1800 --giet-khi-dung -- python3 viec_nang.py
```

Windows (PowerShell): thay `python3` bằng `python`.

Mã thoát: mã của lệnh con; `3` quá hạn cứng; `5` bị diệt vì đứng; `4` không lấy được khoá. Quá hạn thì diệt cả cây tiến trình con, không chỉ tiến trình cha.

## Lệnh mẫu không cần công cụ

### Hạn cứng

Mac:
```bash
perl -e 'alarm shift; exec @ARGV' 7200 python3 viec_nang.py
```
(`timeout` có sẵn trong shell Linux và một số shell Mac cấu hình thêm, nhưng không có sẵn ở mọi nơi; `perl` thì luôn có trên Mac.)

Linux:
```bash
timeout 7200 python3 viec_nang.py
```

Windows PowerShell:
```powershell
$p = Start-Process -FilePath python -ArgumentList 'viec_nang.py' -PassThru -NoNewWindow
if (-not $p.WaitForExit(7200000)) {   # mili giây: 2 giờ
    taskkill /T /F /PID $p.Id         # diệt cả cây
    Write-Host "QUA HAN, da dung"
}
```

### Chạy ở nền rồi quay lại sau

Mac/Linux:
```bash
nohup perl -e 'alarm shift; exec @ARGV' 7200 python3 viec_nang.py > nhat-ky.txt 2>&1 &
echo $!        # ghi lại PID để đo CPU và diệt khi cần
```

Windows PowerShell:
```powershell
$p = Start-Process -FilePath python -ArgumentList 'viec_nang.py' -PassThru -WindowStyle Hidden `
     -RedirectStandardOutput nhat-ky.txt -RedirectStandardError loi.txt
$p.Id
```
(Với `Start-Process` ở nền, tự thêm hạn bằng một lệnh kiểm riêng, hoặc dùng `chay_co_han.py` để gói cả hai.)

### Đo "đứng" bằng thời gian CPU

Mac/Linux (thay `PID`; cột `TIME` là CPU đã dùng, không phải giờ đồng hồ):
```bash
ps -o time= -p PID; sleep 60; ps -o time= -p PID
```
Hai giá trị giống nhau là không tăng, tức là đứng. Việc có tiến trình con (ví dụ script gọi `ffmpeg`) thì đo cả tiến trình con: `ps -A -o pid,ppid,time,command | grep ffmpeg`.

Windows PowerShell:
```powershell
$a = (Get-Process -Id PID).TotalProcessorTime.TotalSeconds
Start-Sleep 60
$b = (Get-Process -Id PID).TotalProcessorTime.TotalSeconds
if ($b -le $a + 0.05) { "DUNG: CPU khong tang" } else { "dang chay" }
```

### Vòng chờ có hạn

Mac/Linux:
```bash
han=$((SECONDS + 600))                       # chờ tối đa 10 phút
until [ -s ket-qua.mp4 ]; do
  [ $SECONDS -ge $han ] && { echo "HET HAN CHO"; exit 1; }
  sleep 10
done
```

Windows PowerShell:
```powershell
$han = (Get-Date).AddMinutes(10)
while (-not (Test-Path ket-qua.mp4)) {
    if ((Get-Date) -gt $han) { Write-Host "HET HAN CHO"; exit 1 }
    Start-Sleep 10
}
```

### Tuần tự thay vì ống nối (ví dụ video)

Sai (hai `ffmpeg` nối qua ống, dễ đứng):
```bash
ffmpeg -i vao.mp4 -f rawvideo - | python3 xu_ly.py | ffmpeg -f rawvideo -i - ra.mp4
```
Đúng (mỗi lúc một `ffmpeg`, ghi qua file tạm):
```bash
ffmpeg -y -i vao.mp4 tam.mp4
python3 xu_ly.py tam.mp4 tam2.mp4
ffmpeg -y -i tam2.mp4 ra.mp4
```
Chỉ đưa qua Python những khung cần vẽ; đoạn còn lại để `ffmpeg` làm bằng bộ lọc `overlay`.

## Ví dụ câu gõ

- "Chạy việc dựng video này ở nền, có hạn 2 giờ và báo nếu bị đứng."
- "Kiểm xem tiến trình 4821 có đang đứng không."
- "Máy bị nặng khi tôi chạy 5 script cùng lúc, sắp xếp lại cho chạy lần lượt."

## Lưu ý

- Diệt tiến trình là mất công việc dở. Với việc dài, thiết kế để chạy lại được (ghi file kết quả từng phần, bỏ qua phần đã xong).
- Trên Windows, diệt bằng `taskkill /T /F` lấy cả cây; trên Mac/Linux, `chay_co_han.py` tạo nhóm tiến trình riêng để diệt cả nhóm.
- Đo CPU cho việc chờ mạng hay tải file cho kết quả "đứng" giả. Dùng `--giet-khi-dung` chỉ với việc thuần tính toán.
- Đã chạy thật trên Mac: `chay_co_han.py` (chạy xong bình thường, quá hạn thì diệt và mã 3, báo đứng và diệt mã 5, khoá hàng chờ: chờ đến lượt và hết giờ chờ mã 4). Lệnh `perl`, `ps` và vòng chờ bash là lệnh chuẩn. **Chưa thử thật trên Windows**: các lệnh PowerShell và phần đo CPU của `chay_co_han.py` trên Windows.
