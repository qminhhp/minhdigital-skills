---
name: tao-giong-clone
description: Tạo giọng đọc từ chính giọng của bạn (nhân bản giọng, chạy trên máy bạn) để lồng tiếng video theo từng câu: sửa một câu chỉ tạo lại câu đó; có bảng sửa từ cho chữ tiếng Việt đọc sai (nhiều bảng JSON/CSV/TXT, mẫu biểu thức, bảng dựng sẵn), tự đổi số, ngày, giờ, tiền, số điện thoại, đơn vị thành chữ, chạy hàng loạt nhiều tệp lời có hàng chờ chạy tiếp khi đứt, và máy nghe lại để bắt câu đọc lệch (số đo tín hiệu và so chữ), đề xuất mục bảng sửa từ, tạo lại riêng câu lệch. Chỉ clone giọng của chính mình hoặc có văn bản đồng ý. Dùng khi người dùng nói "đọc kịch bản này bằng giọng của tôi", "lồng tiếng bằng giọng tôi", "tạo giọng clone", "tạo giọng cho cả loạt kịch bản", "máy đọc sai chữ này", "soát xem câu nào đọc lệch", "tạo lại những câu lệch", "tôi không muốn tự thu âm lời thuyết minh".
---

# Tạo giọng đọc bằng giọng của mình

> **Chỉ clone giọng của chính mình hoặc người đã đồng ý bằng văn bản.** Không dùng để giả giọng người khác, không dùng cho lừa đảo, quảng cáo giả hay mạo danh. Script từ chối chạy nếu mẫu giọng chưa có xác nhận.

Skill chạy bộ máy giọng mã nguồn mở OmniVoice (giấy phép Apache-2.0) **trên máy bạn**; giọng và lời không gửi lên dịch vụ nào.
Skill **không kèm mẫu giọng của ai**: bạn tự thu một đoạn giọng của chính mình. (Tệp `vi-du/mau-giong-may.wav` là giọng máy tổng hợp bằng Piper, chỉ để thử; nguồn và giấy phép ghi ở `vi-du/NGUON-GIONG.txt`.)
Mỗi dòng lời thành một file âm thanh; sửa một dòng chỉ tạo lại dòng đó (lưu theo mã băm của chữ + mẫu giọng).

Phần cơ bản (tạo giọng, lưu mẫu) nằm ở `scripts/tao_giong.py`; phần mở rộng (bảng sửa từ, quy tắc đọc, hàng loạt, nghe lại) ở `scripts/tao_giong_mo_rong.py`. Cài một lần là dùng được cả hai.

## Cài đặt (một lần)

Chép thư mục skill này vào `~/.claude/skills/` (Windows `%USERPROFILE%\.claude\skills\`). Cần Python 3.12 trong một môi trường riêng (dùng công cụ `uv`), ffmpeg (hoặc gói `imageio-ffmpeg` đã kèm trong lệnh dưới), khoảng 5 đến 8 GB trống ổ cứng và mạng ở lần chạy đầu (tải bộ giọng khoảng 3 GB, bộ nghe chữ khoảng 1,6 GB). Phần mở rộng không cần thêm gì ngoài `numpy` (đã có trong lệnh dưới; cũng ghi trong `yeu-cau.txt`).

**Mac chip Apple (M1 trở lên):**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv --python 3.12 ~/TaoGiong/.venv
uv pip install --python ~/TaoGiong/.venv/bin/python "omnivoice==0.2.1" "torch==2.14.0" "torchaudio==2.11.0" "transformers==5.16.1" "librosa==1.0.0" "imageio-ffmpeg==0.6.0" numpy
```
**Windows 10/11 64-bit (PowerShell):**
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
uv venv --python 3.12 "$env:USERPROFILE\TaoGiong\.venv"
uv pip install --python "$env:USERPROFILE\TaoGiong\.venv\Scripts\python.exe" "omnivoice==0.2.1" "torch==2.14.0" "torchaudio==2.11.0" "transformers==5.16.1" "librosa==1.0.0" "imageio-ffmpeg==0.6.0" numpy
```
Sau khi cài `uv`, mở lại cửa sổ lệnh nếu máy không nhận lệnh `uv`.
Từ đây gọi Python trong môi trường vừa tạo là `<py>`: Mac `~/TaoGiong/.venv/bin/python`, Windows `%USERPROFILE%\TaoGiong\.venv\Scripts\python.exe`. `<skill>` là thư mục chứa file SKILL.md này.
Các lệnh KHÔNG cần bộ giọng (`kiem-bang`, `xem-chu`, `lo --xem-truoc`, `nghe-lai --khong-nghe`) chạy được bằng bất kỳ Python 3.10+ nào có `numpy` (Mac: `~/skill-venv/bin/python` nếu máy không cho `pip install` thẳng). Các lệnh tạo giọng và nghe chữ bắt buộc dùng `<py>`.
Máy chỉ có CPU (không card đồ hoạ NVIDIA, không chip Apple) vẫn chạy được nhưng chậm hơn nhiều.

## Cách dùng cơ bản

1. **Thu mẫu giọng của chính bạn:** một file ghi âm 10 đến 15 giây, một người nói, đọc rõ, ít tiếng ồn, cắt ở chỗ ngừng. Lưu mẫu (cờ xác nhận là bắt buộc):
   ```bash
   <py> <skill>/scripts/tao_giong.py mau ghi-am-cua-toi.m4a --ten toi --xac-nhan-giong-cua-minh --chu "lời bạn đã đọc trong đoạn ghi âm"
   ```
   Bỏ `--chu` thì máy tự nghe và chép lời của mẫu, **hãy đọc lại cho đúng**. Mẫu lưu ở `~/TaoGiong/mau` (đổi bằng biến môi trường `TAO_GIONG_NHA`). Xem các mẫu đã lưu: `... ds`.
2. **Viết lời** ra file `loi.txt`, mỗi dòng một câu.
3. **Tạo giọng một tệp:** `<py> <skill>/scripts/tao_giong.py tao loi.txt --mau toi --ra giong-ra --tu-nghe` (ra `cau/NNN_<mã>.wav`, `noi.wav`, `bao-cao.md`; mã thoát 2 là còn câu lệch).
4. Sửa một câu: sửa dòng đó, chạy lại; chỉ câu đó được tạo lại. `--lam-lai 3` ép tạo lại câu số 3.

Quy tắc cho AI khi dùng phần cơ bản:
- **Hỏi xác nhận trước khi lưu mẫu:** "Giọng này là của chính bạn, hay người đã đồng ý bằng văn bản?" Chỉ khi người dùng xác nhận mới thêm cờ `--xac-nhan-giong-cua-minh`. Không tự thêm cờ này. Nếu người dùng đưa giọng người khác chưa có văn bản đồng ý, từ chối.
- Không dùng giọng clone cho mục đích giả danh, lừa đảo, quảng cáo giả. Video có giọng do AI tạo thì bật nhãn nội dung AI theo yêu cầu của nền tảng khi đăng.
- Chạy tuần tự, mỗi lần một tiến trình tạo giọng (chiếm nhiều RAM/GPU).
- Máy nghe lại không kiểm chắc được số thập phân và từ nước ngoài; đọc báo cáo và nghe bằng tai những câu có số, tên riêng, từ tiếng Anh.

## Bảng sửa từ mở rộng

Dùng khi chữ đọc sai (tên công cụ, thương hiệu, viết tắt), hoặc người dùng có sẵn danh sách trong Excel.

- Nhiều bảng cùng lúc, lặp `--bang`: tệp `.json`, `.csv`, `.txt`. Bảng đứng trước thắng. Trong một bảng, chữ dài được áp trước, các mục kiểu `mau` áp sau cùng.
- Ba kiểu khớp: `tu` (cả từ, mặc định, không phân biệt hoa thường), `chinh-xac` (khớp cả khi dính chữ khác, ví dụ `m/s`), `mau` (biểu thức chính quy, chữ đọc dùng `\1`, ví dụ `(\d+)x(\d+)` thành `\1 nhân \2`). Thêm `phan_biet_hoa_thuong` để phân biệt hoa thường.
- Chữ đã thay bằng bảng được giữ nguyên, không bị quy tắc hay bảng khác thay lại.
- JSON: danh sách cặp `["chữ viết", "chữ đọc"]` (kiểu cơ bản) hoặc đối tượng `{"viet","doc","kieu","phan_biet_hoa_thuong","ghi_chu"}`. CSV: dòng đầu là tên cột (nhận `viet/doc/kieu/ghi_chu` và vài tên gần nghĩa như `Từ gốc`, `Cách đọc`). TXT: mỗi dòng `chữ viết => chữ đọc`, tiền tố `mau:`, `chinh-xac:`, `hoa:` đổi kiểu khớp; dòng bắt đầu `#` là ghi chú.
- Cột lạ trong CSV thì **dừng và nói rõ**, không bỏ qua: nối bằng `--cot "viet=TênCột,doc=TênCột"` hoặc cố ý bỏ bằng `--bo-qua-cot TênCột`.
- Bảng dựng sẵn trong skill (thư mục `mau/`): `--bang-mau cong-nghe`, `--bang-mau van-phong` (gợi ý, nghe lại và sửa cho hợp giọng bạn).

Soát bảng trước khi dùng (lỗi thì mã thoát 1 và lệnh `lo` cũng từ chối chạy):
```bash
<py> <skill>/scripts/tao_giong_mo_rong.py kiem-bang bang1.json bang2.csv --cot "viet=TênCột,doc=TênCột"
```
Lỗi bắt được: tệp hỏng, ô chữ đọc trống, biểu thức sai cú pháp, một chữ viết có hai chữ đọc khác nhau trong cùng bảng, khoá lạ, kiểu khớp lạ. Cảnh báo (không dừng): mục bị bảng đứng trước che, đọc y như viết, chữ viết một ký tự.

Xem máy sẽ đọc chữ gì, không cần tạo giọng:
```bash
<py> <skill>/scripts/tao_giong_mo_rong.py xem-chu loi.txt --bang bang1.json --bang bang2.csv --cot "viet=TênCột,doc=TênCột"
<py> <skill>/scripts/tao_giong_mo_rong.py xem-chu loi1.txt loi2.txt thu-muc-loi --bang bang1.json
<py> <skill>/scripts/tao_giong_mo_rong.py xem-chu --cau "Họp lúc 14h30 ngày 25/12/2026" --ra bang-xem-thu.md
```
`xem-chu` nhận nhiều tệp `.txt` và cả thư mục chứa `.txt` (như `lo`), có thể cộng thêm `--cau` (lặp được); nhiều tệp thì mỗi tệp có tiêu đề `== tên tệp`.
Cuối lệnh in luôn lệnh bước tiếp (đường dẫn đầy đủ) và những mục bảng chưa khớp câu nào.

## Quy tắc đọc ngày, giờ, tiền, số điện thoại, đơn vị

Mặc định bật (`--quy-tac mac-dinh`): `ngay` (25/12/2026, ngày 5/4, tháng 11/2026), `gio` (14h30, 9:05, 5h), `tien` (500k, 1,5tr, 1.500.000đ, 20 000 đ, 100 USD), `sdt` (0900 000 001 đọc từng chữ số), `don-vi` (25m2, 2,5kg, 16GB, 30°C), `so-lon` (3.000 đọc là ba nghìn; nếu không bật quy tắc thì đọc từng chữ số). Bật thêm `viet-tat` (API đọc từng chữ cái) bằng `--quy-tac tat-ca` hoặc `--quy-tac mac-dinh,viet-tat`; tắt hết bằng `--quy-tac khong`. Đọc `viet-tat` có thể sai với từ chữ hoa đọc như một từ (NASA): thêm vào bảng sửa từ để ghi đè. Dùng được ở `xem-chu` và `lo`. Thứ tự: bảng, rồi quy tắc, rồi đổi số thành chữ cơ bản. Không có quy tắc nào khớp thì chữ đọc giống hệt khi chỉ dùng phần cơ bản (`tao_giong.py`).

## Chạy hàng loạt, có hàng chờ

Dùng khi có nhiều tệp lời (một video một tệp) hoặc một thư mục kịch bản. Một lần chạy nạp bộ giọng một lần cho cả lô.

```bash
<py> <skill>/scripts/tao_giong_mo_rong.py lo thu-muc-loi --mau toi --ra-goc giong-ra --tu-nghe --bang bang1.json
<py> <skill>/scripts/tao_giong_mo_rong.py lo loi1.txt loi2.txt --mau toi --ra-goc giong-ra --xem-truoc
```
- `vao`: tệp `.txt` hoặc thư mục chứa các `.txt` (không đệ quy), nhiều đối số cũng được. Mỗi tệp một thư mục con trong `--ra-goc` (mặc định `giong-ra`), cùng cấu trúc như lệnh `tao`: `cau/`, `noi.wav`, `bao-cao.md`, `so.json`.
- Luôn chạy `--xem-truoc` trước khi tạo thật nếu lô lớn: liệt kê mỗi tệp bao nhiêu câu, cần tạo bao nhiêu, không nạp model, không tạo thư mục. Chưa có mẫu giọng thì vẫn chạy được, in `CẢNH BÁO: chưa có mẫu giọng '<tên>': lưu mẫu trước khi tạo thật` và mã thoát 0 (chạy thật mà chưa có mẫu thì dừng, mã 1).
- Hàng chờ ở `--ra-goc/hang-cho.json`; tổng kết ở `tong-ket.md`. Tệp lời nào đã xong và không đổi (cả bảng, mẫu, kiểu) thì chạy lại bị bỏ qua; tệp có sửa thì chỉ câu đổi chữ đọc được tạo lại.
- **Một tệp lỗi (trống, không đọc được) không làm dừng các tệp khác**; tệp lỗi ghi ở cuối kết quả và mã thoát là 1.
- Hạn: `--han <giây>` (mặc định 7200) dừng gọn sau câu đang làm, `--han-cung` (mặc định 7800) tự tắt hẳn. Bị cắt (hết hạn, tắt máy, đóng cửa sổ) thì **chạy lại đúng lệnh cũ**: câu đã tạo được giữ, chỉ phần chưa xong được làm. Lệnh chạy lại được in sẵn ở cuối kết quả.
- Mã thoát: 0 xong và không câu lệch; 2 xong nhưng còn câu lệch (khi có `--tu-nghe`); 4 chưa xong (hết hạn); 1 có tệp lỗi hoặc không tạo được giọng (thiếu bộ giọng); 3 quá hạn cứng.
- `--lam-lai 3,7` ép tạo lại câu số 3 và 7 của MỌI tệp trong lô (dùng cho một tệp thôi thì chạy `lo` với một tệp).
- Cuối lệnh in khối "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG": chép nguyên khối đó, đừng tự tính lại số.

## Nghe lại, bắt câu lệch, đề xuất sửa, tạo lại câu lệch

Chạy trên một thư mục giọng đã tạo (do `lo` hoặc do `tao_giong.py tao`):
```bash
<py> <skill>/scripts/tao_giong_mo_rong.py nghe-lai giong-ra/01-chao
<py> <skill>/scripts/tao_giong_mo_rong.py nghe-lai giong-ra/01-chao --khong-nghe
<py> <skill>/scripts/tao_giong_mo_rong.py nghe-lai giong-ra/01-chao --sua-lech --mau toi
```
Hai lớp kiểm:
1. **Số đo tín hiệu** (không cần model, `--khong-nghe` chỉ chạy lớp này): câm, đọc quá nhanh (nghi nuốt chữ), quá chậm, nhịp lệch so với các câu khác trong cùng thư mục, lặng giữa câu quá 0,9 giây (kèm giây bắt đầu), vỡ tiếng; ngoài ra lưu ý câu to nhỏ lệch (không tính là lệch).
2. **So chữ** (cần bộ nghe chữ): máy nghe lại từng câu, so từng từ với chữ máy đã đọc, báo thiếu, thừa, đổi từ nào; ngưỡng mặc định 0,85, `--nguong 0.95` nghiêm hơn. Mỗi câu được chấm hai cách rồi lấy điểm cao hơn (xem mục "Đọc điểm khớp thế nào"). Bộ nghe chữ không nạp được thì báo rõ "CHƯA làm" và vẫn làm lớp tín hiệu, không báo đạt giả. `nghe-lai` tự dùng lại bảng sửa từ và quy tắc của lần chạy `lo` (ghi trong `mo-rong.json`); muốn dùng bảng khác thì thêm `--bang`.

Kết quả: `bao-cao-nghe-lai.md`, `nghe-lai.json`, và `de-xuat-bang.json` khi có từ nghi đọc sai nằm đúng chỗ máy nghe lệch (số, viết tắt, từ nước ngoài, tên riêng). Mục đề xuất có cột chữ đọc **để trống** (trừ viết tắt, máy gợi ý cách đọc từng chữ cái): người dùng hoặc trợ lý điền cách đọc đúng, chạy `kiem-bang` rồi chạy lại `lo --bang de-xuat-bang.json`; chỉ câu có từ đó được tạo lại.
`--sua-lech --mau <tên mẫu>`: tạo lại riêng các câu lệch bằng hạt giống khác (tối đa `--so-lan` lần mỗi câu, mặc định 3, giữ bản tốt nhất), ghép lại `noi.wav`, kiểm lại. Mã thoát 0 hết lệch, 2 còn câu lệch.
Hết số lần mà câu vẫn lệch thì chương trình in, cho từng câu: số câu, đường dẫn tệp `.wav` để nghe, và hai cách đi tiếp. Tai nghe thấy ĐỌC ĐÚNG thì ghi chấp nhận bằng `nghe-lai <thư mục> --chap-nhan 2` (hoặc `2,5`): ghi vào `chap-nhan.json` kèm giờ và dòng "người dùng đã nghe và chấp nhận", từ đó `nghe-lai` và `lo` không báo lại câu đó (sửa chữ câu thì chấp nhận tự mất hiệu lực). Tai nghe thấy đọc SAI thì thêm từ vào bảng sửa từ rồi chạy lại đúng lệnh `lo` cũ. Chỉ ghi chấp nhận khi chính người dùng đã nghe; trợ lý không tự ghi.
Số đo tín hiệu và so chữ chỉ giúp tìm chỗ nghi: **vẫn phải nghe bằng tai** những câu có số, tên riêng, từ tiếng Anh.

### Đọc điểm khớp thế nào
- Điểm thấp ở câu có số, mã sản phẩm, viết tắt, tiền, giờ, từ nước ngoài thường do máy nghe ghi khác cách viết (nghe "ca pê hai một năm" mà ghi "KP215"), không hẳn máy đọc sai.
- Vì vậy máy chấm mỗi câu hai cách rồi lấy điểm cao hơn: (a) chữ máy nghe so thẳng với chữ máy đã đọc; (b) chữ máy nghe được đưa về cùng dạng bằng chính bảng sửa từ và quy tắc đọc (số, đơn vị, tiền, giờ, ngày, viết tắt, bảng của người dùng) rồi so với chữ đọc. Câu nào được cứu nhờ cách (b) được ghi "khớp theo chữ viết gốc (máy nghe ghi số hoặc viết tắt)" trong `bao-cao.md` và `bao-cao-nghe-lai.md`, kèm điểm so thẳng để người dùng thấy. Cả `lo --tu-nghe`, `nghe-lai` và `--sua-lech` dùng cách chấm này, không nới ngưỡng.
- Câu vẫn dưới ngưỡng sau cách chấm mới mới bị tính lệch: nghe bằng tai câu đó. Lệch do máy nghe lẫn lộn thì chọn `--chap-nhan`.
- `de-xuat-bang.json` chỉ nên điền khi tai nghe thấy đọc sai thật. Từ đã có trong bảng sửa từ của người dùng thì không được đề xuất lại; cột chữ đọc để trống là chưa dùng được.

## Quy tắc cho AI khi làm giúp người dùng

- Thứ tự mặc định: (1) `kiem-bang` nếu có bảng, (2) `xem-chu` để người dùng thấy chữ đọc, (3) `lo --xem-truoc`, (4) `lo --tu-nghe`, (5) `nghe-lai`, (6) sửa bảng hoặc `--sua-lech`. Làm hết phần đã chắc rồi mới hỏi phần thiếu: thiếu mẫu giọng thì làm trước phần `kiem-bang`, `xem-chu`, rồi mới hỏi người dùng về mẫu (kèm câu xác nhận ở trên).
- Chép lệnh từ phần in "Bước tiếp" của chương trình, không tự ghép lại đường dẫn. Mọi con số báo người dùng chép từ khối "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG".
- Lệnh `lo` và `nghe-lai` (không `--khong-nghe`) chạy lâu (CPU có thể vài chục giây đến vài phút mỗi câu): đặt hạn giờ lớn nhất của công cụ, **không kết thúc lượt trả lời khi lệnh còn chạy nền**; bị cắt thì chạy lại đúng lệnh cũ.
- Dòng `Bước tiếp` in đúng Python người dùng đã gọi, không phân giải liên kết. Python trên Mac chạy qua lớp khởi động nên chương trình thử lần lượt tham số gốc, biến `TAO_GIONG_PY`, môi trường ảo đang bật, rồi `~/TaoGiong/.venv`; muốn chắc, đặt `TAO_GIONG_PY` bằng đường dẫn đã gọi.
- Máy dùng chung với việc khác: mỗi lúc chỉ chạy một tiến trình tạo giọng.
- Không tự sửa bảng của người dùng khi chưa nói: đề xuất rồi điền theo ý họ. Không tự thêm cờ xác nhận giọng.
- `TAO_GIONG_DONG_CO=thu` là động cơ GIẢ chỉ dành cho bộ kiểm (không phải giọng người). Không bao giờ đặt nó khi làm cho người dùng.

## Giới hạn
- Chất lượng giọng phụ thuộc mẫu: mẫu có tiếng ồn, nhiều người nói, quá ngắn hoặc lời mẫu chép sai thì giọng ra kém.
- Từ viết tắt, tên riêng, từ tiếng Anh có thể đọc sai; dùng bảng sửa từ. Quy tắc `so-lon` coi số có dấu chấm ngăn nghìn (3.000) là số lượng; mã số, năm viết liền không bị đổi.
- Tạo giọng nhanh trên Mac chip Apple hoặc card NVIDIA; CPU chậm, vài chục giây đến vài phút mỗi câu.
- Câu rất dài đọc kém hơn câu ngắn; nên một dòng một câu. Không dùng cho nhạc hay hát.
- Đọc ngày: tháng 4 đọc là "tư"; ngày 1 đọc "một" (không "mùng"). Giờ có phút dưới 10 đọc "lẻ" (9:05 thành "chín giờ lẻ năm phút").
- Số đo tín hiệu hiệu chỉnh theo giọng OmniVoice trên Mac; giọng khác (nói rất nhanh hoặc rất chậm) có thể bị báo nhịp lệch, khi đó đọc câu báo và nghe bằng tai.

## Lưu ý
- **Chỉ clone giọng của chính mình hoặc người đã đồng ý bằng văn bản.** Lưu giữ văn bản đồng ý.
- Skill không gọi API trả phí; mọi xử lý chạy trên máy bạn. Chỉ cần mạng khi cài và tải model lần đầu.
- Đã thử trên Mac (chip Apple): bộ kiểm `kiem/kiem.py --that` đạt toàn bộ, gồm tạo giọng thật bằng OmniVoice và nghe lại bằng bộ nghe chữ thật, mẫu giọng là giọng máy tổng hợp Piper. Chưa thử `nghe-lai --sua-lech` bằng giọng thật với mẫu hiện kèm trong gói (đường này chỉ thử bằng động cơ thử).
- Đã thử trên Windows 10 (chỉ CPU, Python 3.14): bộ kiểm đạt toàn bộ phần không cần model (bảng sửa từ, quy tắc đọc, soát bảng, hàng loạt và hàng chờ, số đo tín hiệu, nghe lại và tạo lại câu lệch bằng động cơ thử). **Chưa thử tạo giọng thật trên Windows**: chưa dựng môi trường bộ giọng ở đó. Lệnh `tao` chưa thử thật trên Windows; lệnh `mau` và `ds` đã chạy.
- Chưa thử: Mac chip Intel, card NVIDIA, chạy lại các lệnh cài `uv` và `pip`. Ngưỡng của số đo tín hiệu mới được so với hai câu giọng thật trên Mac.
- Điểm khớp chữ dùng thước cơ bản: máy nghe chữ viết số bằng chữ số (14h30), thước đổi số thành chữ nên điểm có thể dưới 1,0 dù đọc đúng (một câu thật đạt 0,89). Ngưỡng 0,85 vẫn cho qua; để nghiêm hơn dùng `--nguong 0.95` và đọc danh sách từ lệch trong báo cáo.
