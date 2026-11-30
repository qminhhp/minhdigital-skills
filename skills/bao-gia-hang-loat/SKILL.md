---
name: bao-gia-hang-loat
description: "Tạo báo giá Word hàng loạt: mỗi khách một file riêng, tiền do code tính (thành tiền, chiết khấu, VAT, tổng, bằng chữ). Điền một file Word mẫu của người dùng cho cả danh sách khách, hoặc dùng 6 mẫu theo ngành (bán hàng, dịch vụ theo giờ hoặc gói, thi công lắp đặt có vật tư và nhân công, in ấn quảng cáo, phần mềm website theo hạng mục, tổ chức sự kiện theo đầu người); chiết khấu bậc thang theo tổng tiền hoặc số lượng; VAT từng dòng (0, 5, 8, 10%, không chịu thuế); xuất PDF cùng lúc; tạo thư nháp .eml cho mỗi khách (không gửi); chạy lại chỉ khách lỗi hoặc khách mới; nhận cột đặt tên tự nhiên như Người nhận, SL, ĐG. Dùng khi người dùng nói: làm báo giá cho nhiều khách, báo giá hàng loạt, mỗi khách một file báo giá, báo giá có chiết khấu theo số lượng, báo giá nhiều mức VAT, xuất báo giá ra PDF, soạn sẵn email báo giá cho từng khách, báo giá thi công, báo giá in ấn, báo giá sự kiện, báo giá làm website, mail merge Word."
---

# Báo giá hàng loạt

SKILL_DIR là thư mục chứa file này. Kết quả ghi vào thư mục người dùng chọn (mặc định `ket-qua/bao-gia/` trong thư mục làm việc), không ghi vào SKILL_DIR. Lệnh `python` không chạy được thì thử `py -3` hoặc `python3`. Mac mà đã tạo `~/skill-venv` thì gõ `~/skill-venv/bin/python` thay cho `python`.

Mọi lệnh dưới đây bắt đầu bằng `python SKILL_DIR/scripts/...`. Chương trình in sẵn lệnh của bước tiếp theo (đường dẫn đầy đủ, có nháy kép): cứ chép đúng lệnh đó.

## Luật bắt buộc
1. Chỉ HỎI TRƯỚC những điều không có trong dữ liệu: ngành (mẫu nào) nếu chưa rõ, thông tin bên bán, bậc chiết khấu nếu người dùng chưa nói, ngày báo giá, có cần PDF, có cần thư nháp. Không tự bịa đơn giá, số lượng, tên khách, email, mức thuế. Dữ liệu trông lạ (số lượng viết chữ, khách không có hàng, email thiếu...) thì KHÔNG dừng lại hỏi: xem cột, chạy thật ngay, để chương trình báo khách nào lỗi (xem "Thứ tự làm việc").
2. AI không tự tính tiền. Mọi phép tính do `bao_gia_mo_rong.py` làm; `kiem_tra_mo_rong.py` tự tính lại độc lập.
3. ĐIỀU KHOẢN TRONG MẪU không phải của người dùng: do skill viết sẵn (giao hàng, thanh toán, bảo hành, hiệu lực...). Trước khi chạy thật, nói cho người dùng biết mẫu đã chọn có những điều khoản nào (chạy `python SKILL_DIR/scripts/bao_gia_mo_rong.py --xem-dieu-khoan --mau <tên mẫu>` rồi đọc cho họ) và hỏi có muốn đổi không. Câu trả lời cuối cùng LUÔN nhắc: đọc lại điều khoản trước khi gửi khách. Muốn đổi điều khoản mà không sửa tệp trong thư mục skill: chép mẫu ra thư mục làm việc, sửa bằng Word, chạy với `--mau <đường dẫn bản chép>` (xem mục P1). Chương trình cũng in một dòng `NHẮC: điều khoản trong mẫu ...` ở cuối mỗi lần chạy.
4. Chưa được nói "xong" / "hoàn tất" khi chưa chạy `kiem_tra_mo_rong.py`. Còn khách báo `[LỖI]` vì dữ liệu của người dùng thì câu trả lời phải mở đầu bằng "chưa xong", kèm danh sách khách chưa làm được, lý do và câu hỏi để người dùng sửa; không dùng chữ "hoàn tất". Luôn dán NGUYÊN VĂN báo cáo của `kiem_tra_mo_rong.py`, không viết lại. `KET QUA: KHONG DAT` thì đọc dòng `[LỖI]`, sửa, chạy lại (tối đa 3 vòng; vẫn không đạt thì nói rõ chỗ chưa được). `KET QUA: DAT - còn N cảnh báo` là đạt nhưng có việc người dùng cần biết (xem luật 5).
5. Khách thiếu email khi có `--eml` KHÔNG phải lỗi: khách vẫn có Word và PDF, chỉ chưa có thư nháp ("chưa có thư nháp: thiếu email"). Phải nói với người dùng khách nào chưa có thư nháp và vì sao (lấy từ dòng `CẢNH BÁO` của chương trình và dòng `[CHÚ Ý]` của máy kiểm). Người dùng điền email vào file khách rồi chạy lại thì máy chỉ làm bù thư nháp đó (Word và PDF giữ nguyên). Email có nhưng sai dạng thì là lỗi.
6. Chương trình KHÔNG gửi thư và không gửi dữ liệu đi đâu. `.eml` chỉ là thư nháp để người dùng tự mở, đọc lại, bấm gửi. Không tự gửi thay người dùng.
7. Không sửa file mẫu và danh sách gốc của người dùng. Không xoá `so-trang-thai.json` trong thư mục kết quả (đó là sổ để chạy lại chỉ khách lỗi hoặc mới, và nhớ tuỳ chọn của lần trước).

## Thứ tự làm việc

Hỏi trước (chỉ những gì không có trong dữ liệu): ngành nếu chưa rõ, thông tin bên bán, bậc chiết khấu nếu người dùng chưa nói, ngày báo giá, PDF, thư nháp; đọc điều khoản của mẫu cho người dùng (luật 3). Rồi:
1. Chạy `--xem-cot` (bước 2) một lần. Cột lạ thì hỏi tên cột đó rồi thêm `--anh-xa` hoặc `--bo-cot`; còn lại KHÔNG dừng.
2. Chạy thật ngay (bước 3), dù dữ liệu trông có chỗ lạ. Chương trình báo khách nào lỗi (dòng nào, vì sao) và vẫn làm các khách còn lại.
3. Làm nốt mọi việc chắc chắn: PDF, thư nháp, bước kiểm (bước 4). Chỉ SAU ĐÓ mới báo cho người dùng: danh sách khách chưa làm được, lý do, câu hỏi để sửa; khách thiếu thư nháp vì thiếu email; việc đã xong.
4. Người dùng sửa file xong thì chạy lại bằng `--nhu-lan-truoc` (bước 6): máy bỏ qua khách đã xong, chỉ làm khách lỗi, khách mới và phần còn thiếu.

## Các bước (dùng cho mọi việc báo giá mới)

Bước 0. Nếu người dùng chưa chọn ngành, chạy:
`python SKILL_DIR/scripts/bao_gia_mo_rong.py --cac-mau`
Lệnh này liệt kê 6 mẫu, cột nào cần ở file khách và file hàng. Chọn mẫu gần nhất với việc của họ; người dùng muốn mẫu riêng của công ty thì xem mục "Mẫu riêng".

Bước 1. Thông tin bên bán: file JSON (xem `vi-du/nguoi-ban.json`, khoá `ten`, `dia_chi`, `dien_thoai`, `email`, `ma_so_thue`, `tai_khoan`, `nguoi_lap`). Hỏi người dùng từng thông tin, ghi vào `ket-qua/nguoi-ban.json` (UTF-8). Thiếu thông tin mà mẫu cần thì chương trình dừng và nói thiếu cái nào.

Bước 2. Xem trước cột (chưa tạo gì):
`python SKILL_DIR/scripts/bao_gia_mo_rong.py --mau ban-hang --khach khach.csv --hang hang.csv --ban ket-qua/nguoi-ban.json --xem-cot`
Đọc kết quả: mỗi cột của người dùng được máy hiểu là trường nào. Dòng `CHƯA HIỂU` hoặc phần `CHƯA CHẠY ĐƯỢC` thì hỏi người dùng cột đó là gì, rồi:
- báo máy: thêm `--anh-xa "Tên cột của họ=ten_truong"` (dùng nhiều lần được);
- cố ý không dùng: thêm `--bo-cot "Tên cột của họ"`.
Máy tự hiểu các tên như `Tên khách hàng`, `Người nhận`, `E-mail`, `SL`, `ĐG`, `ĐVT`, `VAT`, `Hàng hóa`, `Số người`. Cột lạ thì máy DỪNG, không bỏ qua lặng lẽ.

Bước 3. Chạy thật. Ví dụ đầy đủ (chiết khấu bậc theo tổng tiền kiểu cộng dồn, PDF, thư nháp):
`python SKILL_DIR/scripts/bao_gia_mo_rong.py --mau ban-hang --khach khach.csv --hang hang.csv --ban ket-qua/nguoi-ban.json --ngay 16/11/2026 --bac-ck bac.csv --ck-theo tong-tien --ck-kieu luy-tien --pdf --eml --thu-mau loi-thu.txt --ra ket-qua/bao-gia`
Bỏ bớt tuỳ chọn không cần (`--bac-ck`, `--ck-theo`, `--ck-kieu`, `--pdf`, `--eml`, `--thu-mau`). Không có file hàng riêng thì bỏ `--hang`: mỗi dòng của file khách là một dòng hàng. Cuối lần chạy chương trình in dòng `Lệnh chạy lại:` (đầy đủ mọi tuỳ chọn, đường dẫn tuyệt đối, nháy kép): chép đúng dòng đó khi cần chạy lại.

Bước 4. Kiểm: chép đúng lệnh `kiem_tra_mo_rong.py` mà bước 3 in ở cuối (dạng `python SKILL_DIR/scripts/kiem_tra_mo_rong.py "ket-qua/bao-gia"`). Dán nguyên văn (luật 4).

Bước 5. Nhắc người dùng: mở thử 2 đến 3 file Word, đọc `bang-doi-chieu.csv` (mở bằng Excel), nếu có thư nháp thì mở vài file `.eml` xem lời thư, người nhận, tệp đính kèm, và đọc lại điều khoản trước khi gửi khách.

Bước 6. Chạy lại sau khi người dùng sửa dữ liệu: `python SKILL_DIR/scripts/bao_gia_mo_rong.py --nhu-lan-truoc --ra ket-qua/bao-gia` (chỉ cần `--ra`; chương trình nạp lại đường dẫn file và mọi tuỳ chọn đã lưu trong `so-trang-thai.json`). Máy bỏ qua khách đã xong mà dữ liệu không đổi; làm lại khách lỗi, khách mới, khách đổi dữ liệu và nói rõ từng khách vì sao; khách chỉ thiếu thư nháp thì chỉ làm bù thư nháp. Gõ thêm tuỳ chọn nào thì tuỳ chọn đó thắng lần trước. Nếu tuỳ chọn lần này khác lần trước, chương trình in đúng chỗ khác trước khi làm. Muốn làm lại tất cả: thêm `--lam-lai-tat-ca`. Dùng `Lệnh chạy lại:` đầy đủ thay cho `--nhu-lan-truoc` cũng được.

## Dữ liệu cần có theo mẫu

Cột nào cũng có thể đặt tên theo ý người dùng (xem bước 2). Dưới đây là tên máy dùng nội bộ. `--cac-mau` in đúng danh sách của từng mẫu.

| Mẫu (`--mau`) | Cột riêng ở file khách (thêm `ten_khach`, `nguoi_lien_he`) | Cột riêng ở file hàng (thêm `ten_khach`, `so_luong`, `don_gia`, tùy chọn `thue_suat`) |
|---|---|---|
| `ban-hang` | `dia_chi` | `ten_hang`, `dvt` |
| `dich-vu` | `pham_vi` | `ten_hang`, `dvt` (giờ hoặc gói) |
| `thi-cong` | `dia_diem_thi_cong`, `thoi_gian_thi_cong` | `nhom` (Vật tư hoặc Nhân công), `ten_hang`, `dvt` (nhân công có thể để trống) |
| `in-an` | `ngay_giao` | `ten_hang`, `quy_cach` |
| `phan-mem` | `ten_du_an` | `ma_hang_muc`, `ten_hang`, `mo_ta` (`so_luong` là người-ngày) |
| `su-kien` | `ten_su_kien`, `ngay_to_chuc`, `dia_diem`, `so_nguoi` | `ten_hang`, `cach_tinh` (đầu người hoặc trọn gói); `so_luong` để trống nếu tính theo đầu người |

Khách có `email` nếu muốn tạo thư nháp. Ngày ở mọi cột `ngay_...` nhận `dd/mm/yyyy`, `d-m-yyyy`, `yyyy-mm-dd` và in ra một kiểu `dd/mm/yyyy`. Số tiền nhận `1.850.000`, `1,850,000`, `1850000`, `1.850.000 đ`; số lượng nhận `12,5`. Tên khách (hoặc cột khoá) không được trùng nhau.

## P1. Sáu mẫu theo ngành
Khi nào dùng: người dùng làm báo giá cho một trong sáu ngành. Mỗi mẫu khác nhau thật về cột và mục: `ban-hang` (bảng hàng có ĐVT, điều kiện giao và bảo hành), `dich-vu` (giờ hoặc gói, phạm vi công việc), `thi-cong` (hai bảng riêng vật tư và nhân công, cộng từng phần, tạm ứng), `in-an` (quy cách khổ, chất liệu, gia công, ngày giao, tạm ứng), `phan-mem` (mã hạng mục, mô tả phạm vi, người-ngày, thanh toán hai đợt), `su-kien` (hạng mục theo đầu người tự nhân với số người của khách, hạng mục trọn gói, bình quân mỗi người).
Lệnh: `--mau <tên ngành>` ở bước 3. Mẫu nằm ở `SKILL_DIR/mau/`; ĐỪNG sửa tệp trong thư mục skill. Xem điều khoản của một mẫu: `python SKILL_DIR/scripts/bao_gia_mo_rong.py --xem-dieu-khoan --mau <tên ngành>` (in cả lệnh chép mẫu). Đổi điều khoản: chép mẫu (vd `mau/ban-hang.docx`) ra thư mục làm việc thành `mau-cua-toi.docx`, mở bằng Word sửa chữ điều khoản (giữ nguyên các chỗ `{{...}}`), lưu, rồi chạy với `--mau mau-cua-toi.docx`; kiểm tra `kiem_tra_mo_rong.py` vẫn đọc được mẫu đã sửa. Đã thử: sửa một điều khoản bằng python-docx trên bản chép, chạy, chữ mới có trong file kết quả, máy kiểm vẫn DAT. Tạo lại bản gốc: `python SKILL_DIR/scripts/tao_mau_nganh.py --ra thu-muc-moi`.
Đầu ra: một file Word mỗi khách.
Kiểm: `kiem_tra_mo_rong.py`. Điều khoản trong mẫu chỉ là mẫu tham khảo, người dùng đọc và sửa theo công ty họ.

## P2. Chiết khấu bậc thang
Khi nào dùng: khách mua nhiều thì giảm theo bậc. Người dùng khai bảng bậc: CSV UTF-8 (hoặc xlsx), dòng đầu là `tu,phan_tram`; mỗi dòng sau là một bậc: `tu` là mức bắt đầu (đạt đúng mức đó là vào bậc), `phan_tram` là phần trăm giảm của bậc (0 đến 100). Ví dụ `20000000,3` nghĩa là từ 20.000.000 trở lên giảm 3%. Không cần dòng `0,0`: dưới bậc thấp nhất là 0% (đã thử bằng bảng không có dòng `0,0`, ra đúng số như bảng có dòng đó). Mức `tu` không được trùng nhau. Xem `vi-du/bac-theo-tien.csv`. Hỏi người dùng bậc theo tổng tiền hàng hay theo tổng số lượng nếu họ chưa nói.
Lệnh: thêm `--bac-ck bac.csv`, thêm `--ck-theo tong-tien` (mặc định) hoặc `--ck-theo so-luong`, và `--ck-kieu ca-don` (mặc định: tỷ lệ của bậc đạt được áp cho cả đơn) hoặc `--ck-kieu luy-tien` (như thuế lũy tiến: phần vượt qua từng mức áp tỷ lệ của bậc đó; chỉ dùng với tổng tiền).
Đầu ra: file Word có dòng "Trừ chiết khấu" (chỉ khi khách có chiết khấu). Chiết khấu chia vào từng dòng theo tỷ lệ thành tiền để tính thuế đúng.
Kiểm: `kiem_tra_mo_rong.py` tự tính lại chiết khấu từ bảng bậc. Tổng số lượng là tổng cột số lượng của mọi dòng, kể cả khi khác đơn vị: hỏi người dùng có hợp lý không.

## P3. VAT từng dòng, tiền tính bằng số nguyên, bằng chữ
Khi nào dùng: mỗi dòng hàng có thuế khác nhau. Thêm cột `thue_suat` (hoặc `VAT`, `Thuế`) ở file hàng với giá trị `0`, `5`, `8`, `10` (có thể kèm %) hoặc `KCT` (không chịu thuế). Dòng để trống dùng mức `--vat` (mặc định 10). Mức khác 0, 5, 8, 10, KCT thì khách đó báo lỗi (luật đổi thì sửa `MUC_THUE` ở đầu `_mo_rong_chung.py`). Máy không tra luật thuế: hỏi người dùng hoặc kế toán mức nào đúng cho từng mặt hàng.
Quy tắc làm tròn (máy kiểm theo đúng các dòng này): thành tiền mỗi dòng làm tròn đến 1 đồng, nửa đồng làm tròn lên; chiết khấu làm tròn đến 1 đồng, nửa đồng lên; thuế tính theo từng mức trên tổng tiền hàng sau chiết khấu của các dòng cùng mức, làm tròn đến 1 đồng, nửa đồng lên; tổng cộng = tiền hàng sau chiết khấu + thuế các mức. Chi tiết ở đầu `scripts/_mo_rong_chung.py`. Không dùng số thực (float).
Đầu ra: bảng tổng kết, dòng "Chi tiết thuế GTGT theo từng mức" và dòng "Bằng chữ" trong file Word.
Kiểm: `kiem_tra_mo_rong.py` tính lại bằng phân số chính xác rồi so với số trong file Word, đọc ngược số tiền bằng chữ về số. Sửa trộm một số trong file Word là máy báo `KET QUA: KHONG DAT`.

## P4. Xuất PDF cùng lúc
Khi nào dùng: người dùng muốn PDF để gửi khách. Cần LibreOffice (miễn phí).
Lệnh: thêm `--pdf` vào lệnh ở bước 3. Chỉ đường LibreOffice nếu cần: `--soffice "đường dẫn tới soffice"` hoặc biến môi trường `SOFFICE`.
Đầu ra: thư mục `pdf/` trong thư mục kết quả, tên trùng tên file Word.
Không có LibreOffice: chương trình in cách cài, file Word vẫn ra, mã thoát 3. Cài xong chạy lại đúng lệnh cũ có `--pdf`: máy chỉ làm bù PDF, không làm lại Word. Máy không có Microsoft Word cũng xuất được vì dùng LibreOffice.
Kiểm: `kiem_tra_mo_rong.py` kiểm PDF có đúng dạng, có trang, và đọc chữ trong PDF để thấy tổng cộng. Việc đọc chữ cần thư viện `pypdf` (có trong `yeu-cau.txt`, cài cùng các thư viện khác). Máy chưa có `pypdf` thì vẫn chạy được và báo rõ phần chưa kiểm: "chưa kiểm chữ trong PDF: máy chưa có thư viện pypdf".

## P5. Thư nháp .eml mỗi khách
Khi nào dùng: người dùng muốn có sẵn thư kèm báo giá cho từng khách. Khách cần có cột `email` (nhiều địa chỉ cách nhau dấu `;` hoặc `,` được).
Lệnh: thêm `--eml`. Tùy chọn: `--thu-mau loi-thu.txt` (lời thư, có thể dùng `{{ten_khach}}`, `{{nguoi_lien_he}}`, `{{so_bao_gia}}`, `{{ngay}}`, `{{tong_cong}}`, `{{bang_chu}}`, `{{han_hieu_luc}}`, `{{ban_ten}}`, `{{ban_dien_thoai}}`, `{{ban_nguoi_lap}}`; xem `vi-du/thu-mau.txt`), `--tieu-de "Báo giá {{so_bao_gia}} cho {{ten_khach}}"`, `--tu dia-chi-nguoi-gui`, `--dinh-kem tu-dong|docx|pdf|ca-hai` (`tu-dong`: PDF nếu đã có, không thì Word).
Đầu ra: thư mục `eml/`, mỗi khách một file `.eml` có dòng `X-Unsent: 1` nên khi mở bằng chương trình thư là thư nháp chưa gửi. Người gửi (dòng From): `--tu` nếu có; không thì email của bên bán trong file `nguoi-ban.json` kèm tên công ty; bên bán không có email thì thư không có dòng From (chương trình thư tự điền). Khách để trống email thì không có thư nháp nhưng khách vẫn XONG (xem luật 5, chương trình in danh sách `CẢNH BÁO`); email sai dạng thì khách đó báo lỗi, file Word vẫn ra.
Kiểm: `kiem_tra_mo_rong.py` đọc lại từng `.eml` (người gửi, người nhận, tiêu đề có dấu, X-Unsent, lời thư, tệp đính kèm mở được và đúng số tiền). Chương trình không có mã gửi thư nào. Chưa mở bằng Outlook hay Apple Mail thật.

## P6. Chạy lại chỉ khách lỗi hoặc mới
Chương trình ghi `so-trang-thai.json` (trạng thái từng khách và tuỳ chọn lần chạy) và `bang-doi-chieu.csv` trong thư mục kết quả. Chạy lại bằng `--nhu-lan-truoc --ra <thư mục kết quả>` (hoặc chạy đúng dòng `Lệnh chạy lại:`):
- khách đã xong, dữ liệu không đổi: BỎ QUA (file không bị ghi lại);
- khách lỗi lần trước: làm lại; khách mới: làm; khách đổi dữ liệu hoặc đổi mẫu hoặc đổi bảng bậc: làm lại và ghi "dữ liệu đổi";
- `--ngay` khác lần trước: làm lại và ghi "ngày báo giá đổi";
- khách chỉ mới điền thêm email: chỉ làm bù thư nháp, in "BỔ SUNG (thư nháp)", không làm lại Word; chương trình chỉ ghi "LÀM LẠI" khi thật sự ghi lại Word;
- khách không còn trong danh sách: file cũ giữ nguyên, bảng đối chiếu ghi "KHÔNG CÒN TRONG DANH SÁCH".
Tuỳ chọn lần này khác lần trước (vd quên `--pdf`) thì chương trình in trước khi làm: `TUỲ CHỌN KHÁC LẦN CHẠY TRƯỚC`, từng tuỳ chọn khác thế nào. Thấy khác mà không cố ý thì chạy lại bằng `--nhu-lan-truoc`.
Số báo giá cố định theo khách (khách mới được số kế tiếp). Một dòng lỗi không làm dừng các dòng khác; mã thoát 1 khi còn khách lỗi (cảnh báo thiếu email không tính là lỗi: mã thoát 0 nếu không còn lỗi nào khác). Đổi tên khách trong danh sách thì máy coi là khách mới; muốn giữ khách cũ khi đổi tên, đặt cột mã khách và thêm `--cot-khoa "Mã khách"` ngay từ đầu.

## Dữ liệu có chỗ lỗi: máy làm gì
- Số lượng viết bằng chữ (vd `hai`) không được hiểu: khách có dòng đó báo `[LỖI]` nêu số dòng và giá trị `'hai'`; người dùng sửa thành số.
- Khách không có dòng hàng nào: báo `[LỖI]` riêng cho khách đó.
- Thuế ngoài 0, 5, 8, 10, KCT; email sai dạng; ngày sai: khách đó báo lỗi.
- Các khách còn lại vẫn ra Word (và PDF, thư nháp). Mã thoát 1 khi còn khách lỗi.

## Mẫu riêng của công ty
`--mau` nhận cả đường dẫn một file `.docx` riêng (mẫu một file riêng): chỗ điền `{{ten_cot}}`, một hàng của bảng chứa `{{ten_hang}}`, `{{so_luong}}`, `{{don_gia}}`, `{{thanh_tien}}` là hàng mẫu (muốn chia nhiều bảng hàng thì thêm `{{nhom:ten}}` vào hàng đó và cột `nhom` ở file hàng). Các chỗ điền máy tự điền: `{{ngay}}`, `{{so_bao_gia}}`, `{{han_hieu_luc}}`, `{{tong_tien_hang}}`, `{{chiet_khau_tien}}`, `{{tien_hang_sau_ck}}`, `{{tong_thue}}`, `{{chi_tiet_thue}}`, `{{tong_cong}}`, `{{bang_chu}}`, `{{tam_ung_tien}}`, `{{con_lai_tien}}`, `{{thue_suat}}` (trong hàng), `{{ban_ten}}` và các `{{ban_...}}`. Hàng hay đoạn đặt `{{co:chiet_khau}}` ở đầu chỉ giữ lại khi khách có chiết khấu. Mẫu một file như `vi-du/mau-bao-gia.docx` chạy được với `bao_gia_mo_rong.py`.

## Loại cơ bản: một mẫu, một mức VAT
`tao_bao_gia.py` và `kiem_tra.py` nằm trong `scripts/` và chạy được độc lập (một mẫu, một mức VAT cho cả đơn; xem đầu mỗi tệp để biết lệnh). Việc mới nên dùng `bao_gia_mo_rong.py`.

## Cài đặt
- Python 3.10 trở lên. Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`).
- Thư viện: `python-docx`, `openpyxl`, `pypdf` (file `yeu-cau.txt`; `pypdf` để máy kiểm đọc chữ trong PDF; thiếu thì vẫn chạy và báo phần chưa kiểm). Windows: `python -m pip install -r yeu-cau.txt`. Mac không cho cài thẳng thì tạo `~/skill-venv` (`python3 -m venv ~/skill-venv`, rồi `~/skill-venv/bin/pip install -r yeu-cau.txt`) và chạy mọi lệnh bằng `~/skill-venv/bin/python`.
- Muốn PDF: cài LibreOffice (Mac `brew install --cask libreoffice`; Windows `winget install TheDocumentFoundation.LibreOffice`).
- Chạy bộ kiểm của skill: `python SKILL_DIR/kiem/kiem.py`.

## Lưu ý
- Đã thử bằng bộ kiểm `kiem/kiem.py` trên Mac và trên Windows 10 (Python 3.14): P1 đến P11 và phần cơ bản (L1 đến L3) đều chạy thật trên dữ liệu mẫu và được mở ra kiểm nội dung.
- PDF thử bằng LibreOffice trên cả hai hệ. Trên Windows chỉ thử với LibreOffice bản không cài đặt, chỉ đường bằng `--soffice`; chỗ cài chuẩn `C:\Program Files\LibreOffice` tìm tự động theo đọc mã, chưa chạy thử.
- Chưa thử: mở file `.eml` bằng Outlook, Apple Mail, Thunderbird thật (tệp đính kèm tên có dấu ghi theo chuẩn RFC 2231); mở file Word bằng Microsoft Word; xlsx nhiều sheet (`--sheet-khach`, `--sheet-hang` có trong lệnh nhưng chưa thử).
- Trình bày: mọi bảng trong một mẫu cùng lề và cùng bề rộng; khối ký (đại diện, xác nhận, tên) không bị cắt giữa hai trang, và khi sang trang sau thì kéo theo dòng điều kiện cuối. Đã xem tận mắt PDF của cả 6 mẫu trên dữ liệu ví dụ và bộ kiểm đọc lại chữ theo trang PDF (cần `pdftotext` hoặc `pypdf`, không có thì phần đó báo BỎ QUA).
- Điều khoản trong sáu mẫu là mẫu tham khảo viết cho gọn, không phải tư vấn pháp lý hay thuế. Mức thuế, điều kiện thanh toán, bảo hành do người dùng quyết.
- Giá trị trong file Word là số máy tính; vẫn mở thử vài file và đối chiếu `bang-doi-chieu.csv` trước khi gửi khách.
