---
name: excel-workbooks
description: "Biến danh sách thô (file CSV hoặc Excel) thành sổ Excel có công thức thật, bảng tổng hợp theo nhóm và biểu đồ thật; so sánh hai kỳ (tháng này với tháng trước, có chênh lệch, phần trăm, nhóm mới hoặc biến mất); báo cáo lặp một lệnh có đặt lịch tự chạy; tám mẫu báo cáo dựng sẵn (doanh số, công nợ có tuổi nợ, tồn kho có cảnh báo, chi phí, thu chi theo tháng, đơn hàng theo khách, doanh số nhân viên so chỉ tiêu, lãi gộp theo sản phẩm). Dùng khi người dùng nói: làm báo cáo Excel, tổng hợp doanh số, tính thành tiền, cộng theo khu vực, theo nhân viên, vẽ biểu đồ, tra giá theo mã, so sánh tháng này với tháng trước, so hai kỳ, tăng giảm bao nhiêu phần trăm, báo cáo tuần/tháng tự chạy, đặt lịch báo cáo, báo cáo công nợ, tuổi nợ, tồn kho dưới mức tối thiểu, báo cáo chi phí, thu chi theo tháng, doanh số so chỉ tiêu, lãi gộp."
---

# Làm file Excel

SKILL_DIR là thư mục chứa file này. Kết quả ghi vào `ket-qua/` trong thư mục làm việc của người dùng, không ghi vào thư mục skill. Lệnh `python` không chạy được thì thử `py -3` hoặc `python3`.

## Luật bắt buộc
1. Thiếu thông tin thì hỏi (cột nào là tiền, gộp theo cột nào, kỳ nào là kỳ trước). Không tự bịa số. Tên cột, tên chỉ tiêu, tiêu đề viết trong lệnh và trong cấu hình giữ nguyên tiếng Việt có dấu (`Thành tiền`, `Chi nhánh`), không tự bỏ dấu.
2. Không được báo "xong" khi chưa chạy máy kiểm của đúng lệnh vừa dùng. Dán NGUYÊN VĂN báo cáo cho người dùng. Dòng cuối `KET QUA: KHONG DAT` thì sửa và chạy lại (tối đa 3 vòng). Dòng `TINH LAI: CHUA TINH` nghĩa là máy chưa có LibreOffice nên số liệu chưa được tính lại và đối chiếu: nói rõ điều đó với người dùng, không được nói là "đã kiểm số".
3. Số liệu trong sổ là công thức Excel, không gõ cứng kết quả. Không sửa file gốc, không gửi file đi đâu.

## Phần cơ bản (một file, tổng hợp theo nhóm)
1. Mở file nguồn xem tên cột. Hỏi cột tính (Thành tiền = Số lượng x Đơn giá), cột nhóm, dạng biểu đồ (cot, tron, duong, khong).
2. `python SKILL_DIR/scripts/tao_bang.py --nguon don-hang.csv --ra ket-qua/bao-cao.xlsx --tinh "Thành tiền=[Số lượng]*[Đơn giá]" --nhom "Khu vực" --gia-tri "Thành tiền" --bieu-do cot --tieu-de "Doanh số tháng 10"`
3. Tra giá từ bảng riêng: thêm `--bang-tra-cuu "Bảng giá=bang-gia.csv"` và `--tinh "Đơn giá=VLOOKUP([Mã SP],'Bảng giá'!A:C,3,FALSE)"` (đặt trước dòng tính Thành tiền).
4. Kiểm: `python SKILL_DIR/scripts/kiem_tra.py ket-qua/bao-cao.xlsx --nguon don-hang.csv`. Sổ có 3 sheet: Tổng hợp, Bảng tính, Dữ liệu gốc.

## P1. So hai kỳ
Khi nào dùng: người dùng có hai file CÙNG CẤU TRÚC (ví dụ đơn hàng tháng 9 và tháng 10) và muốn biết tăng giảm.
1. Hỏi: file nào là kỳ trước, file nào là kỳ này; gộp theo cột nào (có thể nhiều cột, mỗi cột một bảng); cộng cột nào; có cần cột tính không; chỉ tiêu là chi phí thì thêm `--tang-la-xau` (tăng tô đỏ).
2. Lệnh:
   `python SKILL_DIR/scripts/so_hai_ky.py --truoc don-hang-thang-9.csv --nay don-hang-thang-10.csv --tinh "Thành tiền=[Số lượng]*[Đơn giá]" --nhom "Khu vực" --nhom "Tên hàng" --gia-tri "Thành tiền" --nhan-truoc "Tháng 9" --nhan-nay "Tháng 10" --ra ket-qua/so-sanh.xlsx`
3. Sổ ra: sheet `So sánh` (tổng quan, mỗi cột nhóm một bảng: kỳ trước, kỳ này, chênh lệch, % thay đổi, trạng thái, số dòng mỗi kỳ, biểu đồ hai kỳ cạnh nhau), sheet dữ liệu đã đổi kiểu của từng kỳ, sheet `Gốc ...` giữ nguyên file nguồn. Mọi số ở `So sánh` là công thức trỏ về sheet dữ liệu.
4. Nhóm chỉ có ở một kỳ ra "Mới xuất hiện" hoặc "Biến mất". Kỳ trước bằng 0 thì % ra `n/a`, không lỗi chia cho 0. Cẩn thận: nhóm "mới xuất hiện" và "biến mất" có thể chỉ là một nhóm bị ĐỔI TÊN (ví dụ "TP.HCM" thành "TP. Hồ Chí Minh") giữa hai kỳ. Vẫn tạo sổ và chạy máy kiểm trước, rồi nêu nghi vấn này và hỏi người dùng; đừng dừng lại chờ trả lời mà chưa ra file, và đừng kết luận nhóm mới hay nhóm mất khi chưa hỏi. Nếu là đổi tên thì sửa tên trong một bản sao của file rồi chạy lại.
5. Kiểm (bắt buộc, đưa đủ hai file nguồn theo thứ tự trước, nay):
   `python SKILL_DIR/scripts/kiem_bao_cao.py ket-qua/so-sanh.xlsx --nguon don-hang-thang-9.csv --nguon don-hang-thang-10.csv`
   Có LibreOffice thì máy tự tính lại công thức và đối chiếu từng ô với số Python tính độc lập từ file nguồn.
6. Hai file khác tên cột thì lệnh dừng và nêu cột thiếu/thừa: sửa file rồi chạy lại.

## P2. Báo cáo lặp một lệnh và đặt lịch
Khi nào dùng: người dùng làm CÙNG một báo cáo đều đặn (mỗi tuần, mỗi tháng) từ dữ liệu mới.
1. Lưu cấu hình (một lần):
   `python SKILL_DIR/scripts/bao_cao_lap.py luu cau-hinh.json --kieu mau --mau doanh-so --thu-muc du-lieu --mau-tep "*.csv" --ten doanh-so-tuan`
   Kiểu: `mau` (một trong tám mẫu), `tong-hop` (như phần cơ bản: `--tinh --nhom --gia-tri --bieu-do`), `so-sanh` (như P1; kỳ trước mặc định là tệp mới thứ hai trong thư mục, hoặc `--nguon-truoc tệp`). Nguồn: `--nguon tệp` cố định, hoặc `--thu-muc` để luôn lấy tệp mới nhất. Tệp JSON sửa tay được; đường dẫn tương đối tính từ thư mục chứa tệp JSON.
   **Quy tắc "tệp mới nhất trong thư mục"** (cố định, không đổi theo máy): trong các tệp khớp `--mau-tep` (mặc định `*.csv` và `*.xlsx`; bỏ tệp ẩn và tệp khoá `~$...` của Excel), tệp có GIỜ SỬA lớn nhất (tính đến giây) được chọn. Cùng giờ sửa thì xếp theo tên tự nhiên (số trong tên so như số, nên `thang-10` đứng sau `thang-9`) và lấy tên đứng sau. Mỗi lần `chay` in tệp được chọn và vì sao, và ghi lý do vào cột `chon_nguon` của nhật ký. Thư mục có nhiều loại tệp thì PHẢI đặt `--mau-tep` hẹp (ví dụ `ban-hang-thang-*.csv`), nếu không một tệp khác sửa sau cùng sẽ bị lấy nhầm. Kiểu `so-sanh` với `ke-truoc` lấy tệp mới thứ hai theo cùng quy tắc.
2. Chạy lại bằng một lệnh: `python SKILL_DIR/scripts/bao_cao_lap.py chay cau-hinh.json`. Lệnh tự tạo báo cáo `ket-qua/<tên>-<năm-tháng-ngày>.xlsx` (chạy lần hai trong ngày ra `_2`, không đè), tự chạy máy kiểm tương ứng, ghi một dòng vào `nhat-ky/<tên>.csv`. Mã thoát 0 là đạt, 1 là không đạt, 2 là lỗi cấu hình hoặc nguồn. Dán nguyên phần in ra cho người dùng.
3. Đặt lịch (mặc định CHỈ IN việc sẽ làm, không tạo gì):
   `python SKILL_DIR/scripts/bao_cao_lap.py dat-lich cau-hinh.json --tan-suat hang-tuan --thu t2 --gio 08:00`
   `--tan-suat` là `hang-ngay`, `hang-tuan` (kèm `--thu t2..t7,cn`) hoặc `hang-thang` (kèm `--ngay 1..28`). Cho người dùng xem bản in, được đồng ý rồi mới thêm `--xac-nhan` để tạo thật. Bản in còn nói lịch sẽ dùng trình Python nào, có ghi đường dẫn LibreOffice vào lịch không, nhắc máy phải bật và đã đăng nhập vào giờ đó, và CẢNH BÁO nếu cấu hình hoặc nơi ra nằm trong thư mục tạm (`/tmp`, `/var/folders`, `%TEMP%`): gặp cảnh báo thì chuyển sang thư mục thường rồi đặt lại, đừng tạo lịch. Mac dùng launchd (tệp trong `~/Library/LaunchAgents`, nhãn `com.lamexcel.<tên>`); Windows dùng Task Scheduler (tên `lam-excel-<tên>`, kèm một tệp `.cmd` trong `nhat-ky/` cạnh cấu hình). Máy phải bật (Mac: đã đăng nhập) lúc đến giờ.
4. Xem lịch: `... ds-lich`. Gỡ: `... go-lich --ten <tên>` (in trước), thêm `--xac-nhan` để gỡ thật; sau khi gỡ chạy `ds-lich` để xác nhận đã hết.
5. Đừng đặt cấu hình và nhật ký trong thư mục tạm của hệ điều hành (launchd không tin thư mục tạm): để trong thư mục riêng của người dùng.
6. Windows: đường dẫn tệp `.cmd` tối đa 261 ký tự (giới hạn của schtasks); nếu dài quá lệnh báo lỗi, chuyển thư mục cấu hình về chỗ ngắn hơn.

## P3. Tám mẫu báo cáo
Khi nào dùng: người dùng cần đúng một loại báo cáo quen thuộc. Xem danh sách, cột cần có, bảng, biểu đồ: `python SKILL_DIR/scripts/tao_mau.py --danh-sach`.

| Mẫu | Dùng cho | Cột cần có |
|---|---|---|
| doanh-so | doanh số theo khu vực, sản phẩm | Ngày, Sản phẩm, Khu vực, Số lượng, Đơn giá |
| cong-no | công nợ, tuổi nợ 1-30, 31-60, 61-90, trên 90 ngày | Khách hàng, Số hoá đơn, Ngày hoá đơn, Hạn thanh toán, Giá trị hoá đơn, Đã thanh toán |
| ton-kho | tồn kho, cảnh báo dưới mức tối thiểu | Mã hàng, Tên hàng, Nhóm hàng, Tồn hiện tại, Mức tối thiểu, Giá vốn |
| chi-phi | chi phí theo hạng mục (Pareto), bộ phận, tháng | Ngày, Hạng mục, Bộ phận, Số tiền |
| thu-chi-thang | thu, chi, số dư lũy kế theo tháng | Ngày, Loại (Thu hoặc Chi), Hạng mục, Số tiền |
| don-hang-khach | số đơn, tổng, xếp hạng, phân hạng A/B/C theo khách | Mã đơn, Khách hàng, Ngày đặt, Giá trị đơn |
| nhan-vien-chi-tieu | doanh số nhân viên so chỉ tiêu | Ngày, Nhân viên, Doanh số, kèm bảng phụ Nhân viên, Chỉ tiêu |
| lai-gop | doanh thu, giá vốn, lãi gộp, biên theo sản phẩm | Ngày, Sản phẩm, Số lượng bán, Giá bán, Giá vốn |

0. BƯỚC ĐẦU, luôn làm trước: xem trước cột. `python SKILL_DIR/scripts/tao_mau.py --mau cong-no --xem-cot --nguon cong-no.csv` in ra mẫu cần cột nào, tệp có cột nào, cột nào đã tự nhận (kể cả tên viết tắt quen của kế toán như Số HĐ, Ngày HĐ, Hạn TT, SL, ĐG, NV), cột nào CÒN THIẾU hoặc CẦN CHỌN, kèm sẵn mẫu `--cot "..."` để chép dán. Mã thoát 0 là đủ cột, 1 là còn việc. Cột nào hai cột của tệp cùng khớp một vai (ví dụ cả `Số tiền` và `Thành tiền` cho giá trị hoá đơn) thì lệnh dừng và hỏi, không đoán: hỏi người dùng cột nào đúng rồi thêm `--cot`.
1. Lệnh: `python SKILL_DIR/scripts/tao_mau.py --mau doanh-so --nguon don-hang.csv --ra ket-qua/doanh-so.xlsx`. Mẫu công nợ thêm `--ngay-chot 31/10/2026` (mặc định hôm nay; ngày chốt nằm ở sheet `Tham số`, sửa ô đó thì mọi số tự tính lại). Mẫu nhân viên thêm `--bang-phu chi-tieu.csv`. Ngưỡng đạt, ngưỡng biên cũng nằm ở sheet `Tham số`.
2. Tên cột của người dùng khác: ánh xạ bằng `--cot "Hạn thanh toán=Ngày đến hạn"` (lặp được; bảng phụ dùng `--cot-phu`). Một số tên quen (Tên hàng cho Sản phẩm, SL cho Số lượng...) được tự nhận. Thiếu cột thì lệnh dừng và nêu đúng tên cột thiếu kèm gợi ý `--cot`. Ô sai kiểu (chữ "mười hai" ở cột số, ngày không đọc được) bị chặn, nêu dòng và cột: sửa file rồi chạy lại.
3. Kiểm (bắt buộc): `python SKILL_DIR/scripts/kiem_bao_cao.py ket-qua/doanh-so.xlsx --nguon don-hang.csv` (mẫu nhân viên thêm `--nguon chi-tieu.csv` ở sau).
4. Mẫu công nợ (`cong-no`): quá hạn tính từ cột Hạn thanh toán đến ngày chốt. Mỗi hoá đơn còn nợ được xếp vào đúng một nhóm: `Chưa quá hạn` (hạn chưa qua hoặc đúng ngày chốt), `1-30 ngày`, `31-60 ngày`, `61-90 ngày`, `Trên 90 ngày`; hoá đơn đã trả đủ không vào ma trận. "Nợ quá hạn" trong bảng chỉ tiêu là mọi nhóm trừ `Chưa quá hạn`. Người dùng hỏi "quá hạn trên 60 ngày" thì cộng nhóm `61-90 ngày` với `Trên 90 ngày` (nhóm trên 60 ngày không có cột riêng). Không có lọc theo tháng trong một tệp: tệp nhiều tháng thì tách tệp trước, hoặc hỏi người dùng muốn tính cả tệp hay chỉ một khoảng; đừng tự lọc.
5. Sổ ra: `Tổng hợp` (chỉ tiêu chính, bảng, biểu đồ), `Bảng tính` (dữ liệu có cột tính là công thức), `Dữ liệu gốc` (giữ nguyên), có thể có `Tham số`.

## Bộ kiểm
`python SKILL_DIR/kiem/kiem.py` chạy thật mọi tính năng trên dữ liệu trong `vi-du/` và in ĐẠT, CHƯA ĐẠT hoặc BỎ QUA từng mã. Thêm `--lich-that` để thử tạo, kích chạy, gỡ một lịch thật (chỉ khi người dùng đồng ý).

## Cài đặt
- Python 3.10 trở lên. Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`).
- Thư viện: `openpyxl` (đã ghi trong `yeu-cau.txt`; cài bằng `pip install -r yeu-cau.txt` hoặc `pip install openpyxl`; Windows: `python -m pip install openpyxl`).
- Mac: nếu Python không cho cài gói thẳng (báo "externally-managed-environment"), hãy tạo môi trường riêng `~/skill-venv` (`python3 -m venv ~/skill-venv`) rồi cài `yeu-cau.txt` vào đó. Khi đó MỌI lệnh trong tài liệu này chạy bằng `~/skill-venv/bin/python` thay cho `python3`. `~/skill-venv` có sẵn từ skill khác thì vẫn phải cài thêm gói của skill này vào đó (`~/skill-venv/bin/python -m pip install -r yeu-cau.txt`). Lệnh `dat-lich` ghi vào lịch đúng trình Python đang chạy nó (`sys.executable`), nên phải gõ `dat-lich` bằng đúng trình Python đó.
- Gõ các lệnh `tao_bang.py`, `kiem_tra.py` kèm `-B` (ví dụ `python3 -B scripts/kiem_tra.py ...`) để không sinh thư mục `__pycache__` trong thư mục skill. Các lệnh còn lại tự không sinh.
- Tuỳ chọn: LibreOffice (lệnh `soffice`) để máy kiểm tự tính lại công thức. Ở chỗ lạ thì đặt biến môi trường `SOFFICE` trỏ tới `soffice` (Windows: `soffice.exe`).

## Lưu ý
- Sổ tạo ra chứa công thức chưa có giá trị tính sẵn. Mở bằng Excel hoặc LibreOffice thì tự tính ngay. Nhưng xem trước trên điện thoại, trong ứng dụng nhắn tin hoặc thư có thể thấy ô trống. Cách xử lý: mở sổ bằng Excel, lưu lại một lần rồi mới gửi. Skill này không lưu sẵn giá trị.
- Dữ liệu thô bẩn (số viết bằng chữ, đơn giá kèm "đ") làm công thức ra `#VALUE!` ở lệnh `tao_bang.py` và bị máy kiểm báo; ở lệnh mẫu thì bị chặn ngay lúc đọc. Làm sạch cột rồi chạy lại.
- Mỗi nhóm tối đa 40 giá trị khác nhau; nhiều hơn thì chọn cột nhóm khác.
- Nhóm được so khớp không phân biệt chữ hoa thường (giống Excel); ô nhóm trống được ghi là `(Trống)`.
- Đã thử và đạt trên cả Mac và Windows (bộ kiểm `kiem/kiem.py`, mã P1, P1T, P1E, P2, P2D, P2L, P3, P3T, L1, L2): so hai kỳ, tính lại bằng LibreOffice và đối chiếu số Python, bắt lỗi của máy kiểm, báo cáo lặp một lệnh (kiểu mẫu, so-sanh, tong-hop), xem trước lịch, đặt lịch thật rồi kích chạy ngay và gỡ sạch, tám mẫu, phần cơ bản.
- Hệ điều hành không chuyển biến môi trường `SOFFICE` của phiên gõ lệnh sang lần chạy do lịch kích. Vì vậy `dat-lich` ghi đường dẫn soffice (lấy từ biến `SOFFICE` hoặc tham số `--soffice`) vào tệp lịch, để lần chạy do lịch kích cũng tính lại được công thức. Đặt `SOFFICE` trước khi gõ `dat-lich`, nếu không lần chạy do lịch kích sẽ tự tìm soffice ở chỗ mặc định và ghi "chưa tính lại" khi không thấy.
- Chưa thử: mở sổ bằng Microsoft Excel thật (mọi đối chiếu số làm bằng LibreOffice); lịch chạy khi máy tắt, đang khoá hoặc chưa đăng nhập; nguồn là file Excel nhiều sheet qua báo cáo lặp; dữ liệu hơn vài nghìn dòng; Windows có tài khoản đặt mật khẩu bắt buộc cho tác vụ lịch.
