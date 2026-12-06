---
name: contract-review
description: "Soát hợp đồng: so sánh hai bản hợp đồng Word (bản mình gửi và bản khách sửa) để thấy chỗ thêm, bớt, đổi kể cả trong bảng, rồi soát rủi ro theo 8 nhóm điều khoản; checklist riêng cho 6 loại hợp đồng (mua bán hàng hóa, dịch vụ, thuê nhà hoặc văn phòng, lao động, đại lý phân phối, thi công); so ba bản (bản mình gửi, khách sửa lần 1, lần 2) hoặc so hai bản bất kỳ theo từng điều và bắt chỗ khách sửa rồi sửa lại, kèm bảng tóm tắt từng điều; báo cáo Word tô màu theo mức rủi ro kèm danh sách câu hỏi mang đi hỏi người có chuyên môn; đọc hợp đồng PDF có lớp chữ; hợp đồng ảnh quét hoặc ảnh chụp thì xuất ảnh để trợ lý AI đọc và chép lại, có bước kiểm và bảng đối chiếu số. Dùng khi người dùng nói: khách sửa hợp đồng, so sánh hai hoặc ba bản hợp đồng, khách sửa lần hai, soát hợp đồng, xem hợp đồng có gì bất lợi, đọc nhanh hợp đồng trước khi ký, kiểm tra điều khoản phạt, checklist hợp đồng thuê nhà, hợp đồng lao động, hợp đồng đại lý, hợp đồng thi công, hợp đồng mua bán, hợp đồng dịch vụ, báo cáo rủi ro hợp đồng bằng Word, hợp đồng PDF, hợp đồng bản scan hoặc ảnh chụp, câu hỏi hỏi luật sư. Không phải tư vấn pháp lý."
---

# Soát hợp đồng

SKILL_DIR là thư mục chứa file này. Mọi kết quả ghi vào `ket-qua/` trong thư mục làm việc của người dùng, không ghi vào SKILL_DIR. Lệnh `python` không chạy được thì thử `py -3` (Windows) hoặc `python3` (Mac). Mac có `~/skill-venv` thì mọi lệnh chạy bằng `~/skill-venv/bin/python`.

Sau mỗi lệnh, chương trình in dòng `BƯỚC TIẾP THEO:` kèm lệnh đầy đủ. Dùng đúng lệnh đó, chỉ đổi tên tệp cho đúng ý người dùng.

## Nói ngay từ đầu: không thay luật sư
Đây là bản đọc nhanh do chương trình và trợ lý AI hỗ trợ, **không phải tư vấn pháp lý và không thay luật sư**. Hợp đồng giá trị lớn, có tranh chấp hoặc có điều khoản bất thường thì đưa người có chuyên môn xem trước khi ký. Checklist trong skill viết từ thực hành thông thường, **không viện dẫn số điều, số luật; phần luật chưa được người có chuyên môn kiểm**. Phải nói điều này với người dùng ngay từ đầu và nhắc lại ở cuối.

## Luật bắt buộc
1. Cần biết: (a) người dùng là bên nào (Bên A hay Bên B, bên thuê hay bên làm, bên bán hay bên mua), (b) các tệp theo thứ tự: bản mình gửi, khách sửa lần 1, khách sửa lần 2, (c) loại hợp đồng. Thiếu (a) hoặc (b) thì hỏi, không đoán. Về loại (c): người dùng đã nói đủ bên mình là bên nào và đưa đủ tệp thì KHÔNG dừng lại hỏi loại hợp đồng, cứ làm. Hợp đồng ngoài 6 loại (ví dụ bảo trì thiết bị, cho thuê thiết bị, vận chuyển) thì chọn loại GẦN NHẤT (bảo trì, vận chuyển, thiết kế: `dich-vu`; cho thuê thiết bị hoặc mặt bằng: `thue-nha`; hợp đồng hỗn hợp: chạy hai lần), nói rõ trong câu trả lời đã chọn loại nào và vì sao, và đánh dấu "không áp dụng" (mục B4) mọi điểm checklist không hợp với hợp đồng này. Không tự thêm số liệu hay điều khoản không có trong tệp.
2. Không báo "xong" khi chưa chạy bước kiểm của luồng đã dùng: luồng A chạy `kiem_tra.py`, luồng B chạy `kiem_bao_cao_word.py`, luồng C chạy `kiem_ban_chep.py`. `kiem_bao_cao_word.py` và `kiem_ban_chep.py` in một khối giữa dòng `=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===` và dòng `=== HẾT KHỐI DÁN ===`: dán NGUYÊN KHỐI đó (mọi dòng bên trong, kể cả dòng `KET QUA`) vào câu trả lời cuối cho người dùng; viết "bộ kiểm đạt" mà không dán khối là chưa đủ. Luồng A (`kiem_tra.py`) thì dán nguyên văn kết quả. Có dòng `KET QUA: KHONG DAT` thì sửa rồi chạy lại (tối đa 3 vòng, vẫn không đạt thì nói rõ chỗ chưa được). Mỗi lỗi nằm trên một dòng `[LỖI]` ghi rõ số điều hoặc mã điểm.
3. KHÔNG ghi số điều, tên điều luật từ trí nhớ, kể cả khi người dùng hỏi thẳng. Việc gì cần căn cứ pháp luật thì đưa vào danh sách câu hỏi cho người có chuyên môn. Muốn tra thì dùng công cụ tìm kiếm web của IDE (không dùng cửa sổ lệnh), chỉ tin vbpl.vn, congbao.chinhphu.vn, quochoi.vn, các trang .gov.vn, và nêu tên văn bản kèm đường dẫn. Không tra được thì ghi "chưa tra được, hỏi luật sư". Phần AI viết trong danh-gia.json mà có số điều hay số luật thì máy từ chối làm báo cáo.
4. Mức rủi ro là việc của bạn, không phải của máy. Máy chỉ lọc bằng từ khóa. Phải đọc hợp đồng thật rồi mới điền mức; không chép gợi ý của máy thành kết luận.
5. Không gửi file đi đâu, không sửa hay xóa các bản gốc của người dùng.
6. Ảnh quét: máy KHÔNG đọc chữ trong ảnh. Không nói "đã đọc ảnh quét" nếu chưa mở từng ảnh ra xem thật và chép lại, và không nói bản chép là chính xác khi chưa để người dùng đối chiếu. Mục C có luật riêng.
7. Khi trả lời người dùng về so sánh hai hoặc ba bản: chép NGUYÊN BẢNG MARKDOWN mà `so_sanh_3_ban.py` in ra (dưới dòng "Chép nguyên bảng này vào câu trả lời", cũng nằm trong `.md`, mục "Bảng tóm tắt"), đủ MỌI dòng, mỗi điều có thay đổi một dòng. Cột đầu là SỐ ĐIỀU THẬT ("Điều 3"); không tự đánh số thứ tự 1, 2, 3 và không đổi cột đầu thành "#", vì người đọc sẽ nhầm số thứ tự với số điều. Không tự kể theo trí nhớ, không bỏ điều nào dù điều đó chỉ nằm trong Word. Câu đếm số điều lấy nguyên từ dòng máy in ("N điều có thay đổi; bản gốc ... điều"), không tự tính lại.

## Chọn luồng
- Người dùng có hai bản Word, cần xem nhanh khách sửa gì: luồng **A** (phần cơ bản).
- Có ba bản, hoặc muốn checklist theo loại hợp đồng, hoặc muốn báo cáo Word tô màu kèm câu hỏi: luồng **B**.
- Chỉ có một bản hợp đồng, chưa có ai sửa (ví dụ hợp đồng thuê nhà sắp ký): luồng **B** bỏ bước B2 (so ba bản) và bỏ `--so-sanh-3` ở các lệnh sau.
- So HAI bản bất kỳ (Word, PDF có lớp chữ, txt, kể cả bản chép từ ảnh quét): `so_sanh_3_ban.py` bỏ `--v2` (mục B2); với bản quét có thêm mục C3.
- Nhờ cùng lúc kiểm một bản quét và so các bản chữ: chép ảnh TRƯỚC (luồng C2), so sau (mục C3).
- Tệp là PDF hoặc ảnh: làm luồng **C** trước để có bản chữ. Luồng B nhận `.docx`, `.pdf` có lớp chữ và `.txt`; luồng A chỉ nhận `.docx` (bản chữ từ PDF hoặc ảnh phải chuyển sang Word trước).

## A. Soát hai bản Word (phần cơ bản)
1. Hỏi hai tệp: bản mình gửi (`--goc`) và bản khách sửa (`--khach`), đều `.docx`. Chỉ có một bản thì làm bước 3 đến 5 với bản đó, không có bước so sánh.
2. So sánh: `python SKILL_DIR/scripts/so_sanh.py --goc ban-minh-gui.docx --khach ban-khach-sua.docx --ra ket-qua`. Ra `so-sanh.json`, `bao-cao-so-sanh.docx`, `bao-cao-so-sanh.md`.
3. Quét 8 nhóm: `python SKILL_DIR/scripts/soat_rui_ro.py --khach ban-khach-sua.docx --so-sanh ket-qua/so-sanh.json --ra ket-qua`. Đọc `ket-qua/rui-ro-tu-khoa.md`; đây mới là bước lọc.
4. Đọc từng chỗ khác nhau trong `so-sanh.json` và từng nhóm rồi điền báo cáo theo mẫu `SKILL_DIR/assets/mau-bao-cao-rui-ro.md`, lưu `ket-qua/bao-cao-rui-ro.md` (xem bản điền sẵn `SKILL_DIR/assets/vi-du-bao-cao-da-dien.md`). Mỗi nhóm có: Mức rủi ro (Cao, Trung bình, Thấp hoặc Không có điều khoản), Khách sửa gì (ghi số so sánh), Vì sao đáng lo, Đề xuất. Mức Cao bắt buộc có đề xuất cụ thể. Ghi đúng dòng `Tổng số chỗ khác nhau: N` lấy từ `so-sanh.json`.
5. Kiểm: `python SKILL_DIR/scripts/kiem_tra.py --goc ban-minh-gui.docx --khach ban-khach-sua.docx --ra ket-qua`. Dán nguyên văn.
6. Muốn bản Word của báo cáo rủi ro: `python SKILL_DIR/scripts/md_sang_docx.py ket-qua/bao-cao-rui-ro.md ket-qua/bao-cao-rui-ro.docx`.
7. Nhắc lại "không phải tư vấn pháp lý".

8 nhóm: (1) phạt và bồi thường, (2) giảm trừ tiền theo từng đầu việc, (3) số kỳ vọng, KPI, cam kết kết quả, (4) điều kiện nghiệm thu và thanh toán, (5) thời hạn, gia hạn, chấm dứt, (6) sở hữu kết quả, (7) bảo mật, (8) luật áp dụng và nơi giải quyết tranh chấp. Nhóm nào hợp đồng không có thì ghi "Không có điều khoản" và nói thiếu có sao không.

## B. Checklist theo loại, so ba bản, báo cáo Word tô màu

### B1. Sáu loại hợp đồng
Xem danh sách: `python SKILL_DIR/scripts/checklist_hd.py --cac-loai`.

| `--loai` | Hợp đồng | Điểm riêng của loại này (ví dụ) |
|---|---|---|
| `mua-ban` | Mua bán hàng hóa | mô tả hàng, giao nhận, kiểm hàng và khiếu nại, đổi trả bảo hành, hủy đơn và cọc |
| `dich-vu` | Dịch vụ | phạm vi, số vòng sửa, việc phát sinh, quyền sở hữu sản phẩm, cam kết kết quả |
| `thue-nha` | Thuê nhà hoặc văn phòng | hiện trạng, tiền cọc, tăng giá, trả nhà sớm, cải tạo, chủ nhà bán nhà |
| `lao-dong` | Lao động | công việc, thử việc, bảo hiểm, hoàn phí đào tạo, kỷ luật và trừ lương, cấm cạnh tranh |
| `dai-ly` | Đại lý hoặc nhà phân phối | khu vực, độc quyền, chỉ tiêu doanh số, chiết khấu, ký quỹ, hàng tồn khi chấm dứt |
| `thi-cong` | Thi công | bản vẽ và vật liệu, giá trọn gói hay theo khối lượng, phát sinh, tiến độ, giữ lại tiền bảo hành, nghiệm thu |

Mỗi loại có 12 đến 14 điểm riêng và thêm 6 điểm chung (người ký, tranh chấp, bất khả kháng, thông báo, sửa đổi, chuyển giao). Mỗi điểm có "điểm cần xem" và "vì sao". Người dùng không rõ loại nào thì chọn loại gần nhất và nói rõ; hợp đồng hỗn hợp thì chạy hai lần với hai loại.

### B2. So ba bản (bản mình gửi, khách sửa lần 1, lần 2)
```
python SKILL_DIR/scripts/so_sanh_3_ban.py --v0 ban-minh-gui.docx --v1 khach-sua-lan-1.docx --v2 khach-sua-lan-2.docx --ra ket-qua
```
Thêm `--word` để có `so-sanh-3-ban.docx` riêng. **So hai bản** (không có bản lần 2, ví dụ "bản chép từ ảnh có khác bản PDF không"): bỏ `--v2`, ví dụ `python SKILL_DIR/scripts/so_sanh_3_ban.py --v0 ban-1.pdf --v1 ban-2.docx --ra ket-qua`; ra `so-sanh-2-ban.json` và `.md`, cùng cách ghép theo số điều. Hai bản giống hệt thì máy in "KẾT LUẬN: máy không thấy chỗ nào khác về chữ giữa hai bản". Hai bản có thể khác loại tệp (`.docx`, `.pdf` có lớp chữ, `.txt`). Máy chỉ so chữ. Mỗi tệp có thể là `.docx`, `.pdf` có lớp chữ hoặc `.txt` (kể cả bản chép từ ảnh quét đã qua `kiem_ban_chep.py`). Nên so cùng một loại tệp cho cả ba bản (PDF không giữ ô bảng, nên so PDF với Word có thể lệch ở bảng).

Ra `ket-qua/so-sanh-3-ban.json` và `.md`; máy cũng in ra màn hình BẢNG TÓM TẮT dạng bảng Markdown (cột đầu là số điều thật; mỗi điều có thay đổi một dòng: gốc → lần 1 → lần 2 theo số liệu chính, và loại thay đổi) và câu đếm điều (phần đầu hợp đồng và phần chữ ký tính riêng, không tính vào số điều). Hợp đồng có đánh số điều ("Điều 1.", "Điều 2." ở cả ba bản) thì máy ghép THEO ĐIỀU trước: mỗi điều là một mục, tiêu đề điều và các đoạn của điều nằm chung, nên người đọc thấy liền mạch một điều qua ba vòng (ví dụ "giới hạn 03 tháng" thành "không giới hạn" rồi "12 tháng" là một mục chứ không phải bốn). Điều bị khách xoá ở lần 1 rồi xuất hiện lại ở lần 2 vẫn là một điều. Khách chèn điều mới làm lệch số thì máy ghép theo nội dung, xếp mục `doi-so-dieu` (chỉ đổi số) và ghi "Đổi số điều"; nhắc người dùng kiểm các chỗ viện dẫn "theo Điều N". Câu "hợp đồng lập thành ... bản" và phần chữ ký cuối bản tách thành mục riêng để không dính vào điều cuối. Bên trong mỗi điều, máy ghép từng đoạn (đoạn cùng số mục như 4.1. được ghép dù viết lại nhiều). Hợp đồng không đánh số điều thì máy so theo đoạn như trước (`che_do` là `doan`). Mỗi mục xếp vào một trong các mẫu:

| Mẫu (`mau`) | Nghĩa |
|---|---|
| `giu` | không đổi |
| `doi-lan-1` | khách sửa lần 1, lần 2 giữ nguyên |
| `doi-lan-2` | lần 1 giữ, khách sửa ở lần 2 |
| `sua-roi-tra-ve` | khách sửa lần 1 rồi sửa lại đúng như bản gốc |
| `sua-hai-lan` | sửa cả hai lần, lần 2 khác cả bản gốc lẫn lần 1 |
| `bo-lan-1` / `bo-lan-2` | khách bỏ ở lần 1 / lần 2 và không khôi phục |
| `bo-roi-khoi-phuc` | bỏ ở lần 1 rồi khôi phục như bản gốc |
| `bo-roi-viet-lai` | bỏ ở lần 1, lần 2 viết lại khác bản gốc |
| `them-lan-1` / `them-lan-1-sua` | thêm ở lần 1 (giữ nguyên / sửa tiếp ở lần 2) |
| `them-roi-bo` | thêm ở lần 1 rồi bỏ ở lần 2 |
| `them-lan-2` | thêm mới ở lần 2 |
| `doi-so-dieu` | nội dung không đổi, chỉ khác số điều (do chèn hoặc bỏ điều) |

Cách đọc `so-sanh-3-ban.json`: `muc` là danh sách mục theo thứ tự hợp đồng (mỗi điều một mục; `che_do` là `dieu`, hoặc mỗi đoạn một mục nếu `che_do` là `doan`). Mỗi mục có `id` (số thứ tự, chỉ mục có đổi mới có), `dieu` (tiêu đề), `so_dieu` (số điều ở ba bản), `doi_so_dieu`, `mau`, `nhan`, `thay_doi`, `qua_lai`, `ban_goc`, `lan_1`, `lan_2` (chữ cả điều; null nếu bản đó không có điều này) và `hang` (số `id` các đoạn của điều). `hang` ở ngoài là từng đoạn: `ban_goc`, `lan_1`, `lan_2`, `so` (các số, tỷ lệ, thời hạn), `chi_tiet_goc_lan_1`, `chi_tiet_lan_1_lan_2`, `muc_ma`. Tóm tắt đếm theo điều: `tong_muc`, `tong_thay_doi`, `tong_qua_lai`, `dem_mau`; đếm theo đoạn: `tong_hang`, `tong_doan_thay_doi`, `tong_doan_qua_lai`. Chỉ đọc các mục `thay_doi: true`. Mục `qua_lai: true` là chỗ khách đổi qua đổi lại: báo người dùng riêng và đề nghị hỏi khách vì sao. `id` là số thứ tự nội bộ, KHÔNG dùng khi nói với người dùng; hãy dẫn chiếu bằng `nhan_ngan` ("Điều 8") và dùng `khoa` làm khóa trong `dieu` của `danh-gia.json` (B4).

Máy chỉ ghép được đoạn, không hiểu nghĩa. Đổi từ "05 ngày" thành "10 ngày" luôn được coi là đổi thật. Bảng được so theo hàng (ô trống bỏ qua). Có `theo_doi_thay_doi` hoặc `chu_thich` trong kết quả thì đọc và báo người dùng.

### B3. Checklist
```
python SKILL_DIR/scripts/checklist_hd.py --loai dich-vu --hop-dong khach-sua-lan-2.docx --ben-minh "Bên B" --so-sanh-3 ket-qua/so-sanh-3-ban.json --ra ket-qua
```
`--hop-dong` là bản mới nhất. `--so-sanh-3` có thì `checklist-<loai>.md` liệt kê các điều khách đã sửa và `danh-gia-mau-<loai>.json` có sẵn khung mục `dieu` cho từng điều đó. Máy KHÔNG tự gắn điều khách sửa vào điểm checklist bằng từ khóa (từ khóa yếu dễ gắn nhầm, ví dụ điều gia hạn bị gắn vào "thông báo"); bạn đọc điều đó rồi ghi mã điểm liên quan vào `diem_checklist` (B4). Ra `checklist-<loai>.json`, `checklist-<loai>.md` (đọc bản này) và `danh-gia-mau-<loai>.json`.

Máy gắn mỗi điểm một trong ba trạng thái: `khong-thay` (từ khóa không xuất hiện; kèm mức nếu thiếu), `co-nhac-den` (có đoạn nhắc, phải đọc nội dung), `co-dau-hieu-xau` (đoạn khớp mẫu bất lợi như "đơn phương chấm dứt bất kỳ lúc nào", "cọc không hoàn lại"). Đây chỉ là lọc từ khóa: có thể sót chỗ viết khác đi, và có thể báo thừa.

### B4. Đọc hợp đồng và điền `ket-qua/danh-gia.json`
Chép `danh-gia-mau-<loai>.json` thành `ket-qua/danh-gia.json` rồi điền. Phải điền MỌI mục trong `muc` (khóa là mã mục):

```
{
 "hop_dong": "tên tệp", "loai": "dich-vu", "ben_minh": "Bên B (công ty làm dịch vụ)", "ngay_soat": "16/11/2026",
 "tom_tat": ["3 đến 5 dòng: chỗ rủi ro cao nhất cần xử lý trước khi ký"],
 "muc": {
  "dich-vu.so-huu-san-pham": {
    "muc": "Cao",
    "hop_dong_ghi": "trích đúng chữ hoặc tóm ý kèm số so sánh; mục không có thì ghi không thấy",
    "vi_sao": "tùy chọn, bỏ trống thì dùng lời của checklist",
    "de_xuat": "bắt buộc khi Cao: đề nghị sửa thế nào, viết đủ để gửi lại bên kia",
    "cau_hoi": ["câu riêng cho người có chuyên môn về điểm này (bắt buộc khi Cao, trừ khi dùng giu_cau_mau)"],
    "giu_cau_mau": false
  },
  "dich-vu.giam-tru-tien": {"khong_ap_dung": true, "ly_do": "hợp đồng trọn gói theo tháng, không có cơ chế trừ tiền theo đầu việc"}
 },
 "dieu": {
  "8": {
    "muc": "Cao",
    "nhan_xet": "khách đổi gì ở điều này và ảnh hưởng gì tới bên mình",
    "de_xuat": "bắt buộc khi Cao",
    "cau_hoi": ["Điều 8: trần bồi thường đổi từ 03 tháng sang không giới hạn rồi 12 tháng phí dịch vụ, có chấp nhận được không? (bắt buộc khi Cao hoặc Trung bình: nêu số điều và số liệu)"],
    "diem_checklist": ["dich-vu.cham-dut-dich-vu"]
  }
 },
 "cau_hoi_them": [{"cau_hoi": "...", "ai_hoi": "luật sư", "lien_quan": "Điều 2 và Điều 3"}],
 "viec_tiep": ["tùy chọn; bỏ trống thì máy tự lập"]
}
```
Hai phần phải điền:

1. `muc`: MỌI điểm checklist (khóa là mã mục). Điểm nào không hợp với loại hợp đồng này thì thay cả mục bằng `{"khong_ap_dung": true, "ly_do": "vài chữ"}`: báo cáo liệt kê các điểm đó ở cuối, không chấm mức và không sinh câu hỏi. Không được đánh dấu không áp dụng cho điểm mà máy báo `co-dau-hieu-xau`. Ví dụ hợp đồng bảo trì thiết bị: các điểm về số vòng chỉnh sửa, sở hữu sản phẩm, hồ sơ năng lực của loại `dich-vu` thường là không áp dụng.
2. `dieu` (khi có so ba bản hoặc so hai bản): MỘT mục cho TỪNG điều có thay đổi. Khóa là `khoa` của mục trong `so-sanh-3-ban.json`: số điều thật ở bản mới nhất có điều đó ("8" cho Điều 8; điều bị đổi số thì lấy số mới nhất); phần đầu và phần chữ ký là `dau-hop-dong`, `cuoi-hop-dong`; hợp đồng không đánh số điều thì khóa là số thứ tự đoạn. Mẫu `danh-gia-mau-<loai>.json` đã có sẵn khung `dieu` với đúng các khóa, kèm tiêu đề từng điều. `muc` là Cao, Trung bình hoặc Thấp đối với bên mình; `nhan_xet` nói khách đổi gì, ảnh hưởng gì; `de_xuat` bắt buộc khi Cao; `diem_checklist` là mã các điểm checklist liên quan, để `[]` nếu điều đó không thuộc điểm nào (điều đó vẫn có dòng riêng trong bảng "Rủi ro theo từng điều khách sửa"). **Điều mức Cao hoặc Trung bình bắt buộc có ít nhất một câu hỏi riêng trong `cau_hoi`, do bạn viết, nêu rõ số điều ("Điều 8: ...") và số liệu thay đổi** (ví dụ "Điều 8: trần bồi thường đổi từ 03 tháng sang không giới hạn rồi 12 tháng phí dịch vụ, có chấp nhận được không?"). Thiếu thì máy từ chối làm báo cáo và bộ kiểm báo `KET QUA: KHONG DAT`, nêu rõ điều nào. Thiếu hẳn một điều có thay đổi cũng bị từ chối. Mã trong `diem_checklist` và khóa trong `dieu` phải có thật.

Câu hỏi: câu hỏi mẫu của checklist KHÔNG tự lên danh sách chính, vì nhiều câu chung không hợp hợp đồng cụ thể. Mặc định chúng nằm ở mục "Câu hỏi thêm nếu cần". Chỉ khi bạn đọc thấy câu mẫu của một điểm mức Cao hoặc Trung bình thật sự cần hỏi thì đặt `"giu_cau_mau": true` trong mục của điểm đó. Điểm mức Cao phải có câu riêng (`cau_hoi`) hoặc `giu_cau_mau`. Danh sách chính chỉ gồm: câu riêng của điều khách sửa mức Cao, Trung bình; câu riêng của điểm mức Cao, Trung bình; câu mẫu bạn chọn giữ; câu trong `cau_hoi_them`. Câu của điều hoặc điểm mức Thấp và "Không có điều khoản" vào mục phụ "Câu hỏi thêm nếu cần". Không viết câu chung kiểu "các điểm này có đúng quy định pháp luật không" (ý đó đã có trong lời nhắc không thay luật sư). Trước khi ghi, GỘP các câu trùng ý (ví dụ ba câu cùng hỏi về bất khả kháng, hoặc ba câu cùng hỏi mức phạt) thành một câu; máy chỉ bỏ câu trùng chữ, không gộp được câu trùng ý.

Chọn mức cho điểm mà hợp đồng "không thấy" điều khoản: (a) điểm quan trọng với loại hợp đồng này mà thiếu thì bất lợi cho bên mình (ví dụ hợp đồng thi công thiếu điều khoản nghiệm thu): `Không có điều khoản`, nói rõ thiếu có hại cho bên nào; (b) thiếu mà vô hại hoặc có lợi cho bên mình: `Không có điều khoản` hoặc `Thấp`, ghi rõ lý do; (c) điểm vốn không thuộc loại hợp đồng này (ví dụ cơ chế trừ tiền theo đầu việc trong hợp đồng bảo trì trọn gói): đánh dấu `khong_ap_dung` kèm lý do, đừng chấm mức. Không chắc điểm có áp dụng hay không thì chọn (a) hoặc (b), đừng dùng `khong_ap_dung` để bỏ điểm khó.

Mức (viết đúng chữ này): **Cao** = có thể gây thiệt hại tiền bạc lớn hoặc mất quyền chính, nên sửa trước khi ký. **Trung bình** = bất lợi nhưng thương lượng được hoặc chấp nhận nếu đổi lấy điều khác. **Thấp** = bình thường, chấp nhận được. **Không có điều khoản** (chỉ cho `muc`) = hợp đồng không nói; ghi rõ thiếu có lợi hay có hại cho bên của người dùng. Đánh giá theo góc bên của người dùng (hỏi ở luật 1); cùng một câu có thể lợi cho bên này và hại cho bên kia.

Cách đánh giá: đọc `checklist-<loai>.md` và đọc lại hợp đồng, nhất là các điều có thay đổi của so sánh. Không viện dẫn số điều, số luật; điểm nào cần căn cứ pháp luật thì thêm vào `cau_hoi`. `ai_hoi` nhận: luật sư, kế toán hoặc tư vấn thuế, tư vấn bảo hiểm.

### B5. Tạo báo cáo Word và kiểm
```
python SKILL_DIR/scripts/bao_cao_word.py --checklist ket-qua/checklist-dich-vu.json --danh-gia ket-qua/danh-gia.json --so-sanh-3 ket-qua/so-sanh-3-ban.json --ra ket-qua/bao-cao-soat-hop-dong.docx
python SKILL_DIR/scripts/kiem_bao_cao_word.py --bao-cao ket-qua/bao-cao-soat-hop-dong.docx --checklist ket-qua/checklist-dich-vu.json --danh-gia ket-qua/danh-gia.json --so-sanh-3 ket-qua/so-sanh-3-ban.json
```
Bỏ `--so-sanh-3` ở cả hai lệnh nếu không so ba bản. Lệnh đầu dừng (mã 2) và liệt kê chỗ cần sửa khi: thiếu mục, mức không hợp lệ, mức Cao chưa có đề xuất, một điều có thay đổi chưa được đánh giá trong `dieu`, mã điểm hoặc số điều không có thật, đánh dấu không áp dụng thiếu lý do, chưa có tóm tắt, có viện dẫn số điều hoặc số luật. Sửa `danh-gia.json` rồi chạy lại.

Báo cáo gồm: tóm tắt và bảng đếm theo mức (không tính điểm không áp dụng); bảng rủi ro theo từng điểm xếp từ Cao xuống, ô Mức tô đỏ (Cao), vàng (Trung bình), xanh (Thấp), xám (Không có điều khoản); bảng "Rủi ro theo từng điều khách sửa" (mỗi điều có thay đổi một dòng, cột đầu là số điều thật, xếp theo số điều tăng dần, tô màu theo mức); bảng so ba bản trên trang ngang, ô tím là chỗ sửa rồi sửa lại; danh sách câu hỏi chính (câu riêng của điều khách sửa mức Cao, Trung bình; câu của điểm mức Cao, Trung bình bạn viết hoặc chọn giữ), rồi mục "Câu hỏi thêm nếu cần" (câu của điều hoặc điểm mức Thấp hay không có điều khoản, và câu mẫu không được chọn giữ), câu trùng chữ chỉ giữ một, đánh số liên tục, chia theo người cần hỏi; việc cần làm tiếp; liệt kê điểm không áp dụng kèm lý do; phần chưa được kiểm. Bộ kiểm đọc lại tệp Word: màu đúng mức, đủ mục, mọi điều có thay đổi đều có dòng đánh giá, câu hỏi đủ và không trùng, không tràn lề. Dán nguyên khối kết quả kiểm (luật 2), rồi nói người dùng: mang danh sách câu hỏi đi hỏi người có chuyên môn trước khi ký.

## C. PDF và ảnh quét
### C1. PDF có lớp chữ
`python SKILL_DIR/scripts/doc_tep.py hop-dong.pdf --ra ket-qua`. Trích chữ từng trang, dựng lại đoạn văn, ghi `ket-qua/<tên>.doc-ra.txt` để người dùng xem. Mã thoát 0 là mọi trang có chữ. Mã 3 là có trang không có lớp chữ (PDF ảnh quét) hoặc lớp chữ hỏng (font cũ, chữ rác): lệnh in sẵn bước C2. Bảng trong PDF chỉ đọc gần đúng (ô xuống dòng có thể bị tách).

### C2. Ảnh quét, ảnh chụp, PDF chỉ có ảnh: trợ lý AI đọc rồi chép lại
Máy KHÔNG có OCR. Cách làm duy nhất của skill là bạn, trợ lý AI, đọc từng trang rồi gõ lại. Chỉ làm khi bạn xem được ảnh thật; nếu không xem được ảnh thì dừng và nói người dùng, không được bịa chữ. **Chép từ ảnh TRƯỚC**: trong lúc chép, không mở bản chữ (Word, PDF có lớp chữ, txt) của bất kỳ bản hợp đồng nào khác, kể cả bản người dùng định so; mở bản chữ rồi mới chép thì không còn phân biệt được đã đọc ảnh hay chép lại từ bản kia. Việc so với bản khác chỉ làm sau khi bản chép đã qua bước kiểm.

1. Xuất ảnh: `python SKILL_DIR/scripts/chuan_bi_anh_quet.py hop-dong-quet.pdf --ra ket-qua` (hoặc một thư mục ảnh, hoặc vài tệp ảnh của cùng một hợp đồng). Ra `ket-qua/anh-quet/<tên>/trang-01.png ...`, `ban-chep.txt` (có sẵn `=== TRANG n ===` và `[CHƯA CHÉP]`), `huong-dan-chep.txt`, `anh-quet.json`. Chữ nhỏ hay ảnh mờ thì thêm `--cat 2` (cắt mỗi trang thành 2 dải) hoặc `--lam-ro`; PDF chỉ vài trang là ảnh thì thêm `--trang 2,3`.
2. Mở từng ảnh bằng công cụ xem ảnh, đọc thật, chép vào `ban-chep.txt` thay `[CHƯA CHÉP]` của đúng trang. Luật chép: `ban-chep.txt` CHỈ gồm chữ có trong ảnh, nguyên văn từng chữ, từng số, không sửa lỗi của hợp đồng, không tóm tắt, không chèn nhận xét của bạn (như "[không thấy chữ ký]"): máy tính dòng đó là chữ của hợp đồng và báo khác biệt giả khi so; nhận xét về chữ ký, ký nháy, con dấu, chỗ khó đọc ghi vào tệp riêng `ghi-chu-anh.txt` (đã tạo sẵn cạnh `ban-chep.txt`); ngoài `[không rõ]` không dùng nhãn nào trong ngoặc vuông; **giữ đúng ranh giới trang** (chữ nằm ở trang nào trong ảnh thì chép vào trang đó: tiêu đề điều ở cuối trang 1, thân điều ở đầu trang 2 thì chép đúng như vậy, không dồn cả vào trang 1; máy chỉ cảnh báo khi một trang dài hay ngắn lệch nhiều so với trang khác); mỗi đoạn cách một dòng trống; tiêu đề `Điều n.` một dòng riêng; bảng mỗi hàng một dòng, ô cách nhau dấu `|`; số trang in ở chân trang bỏ qua; số tiền ghi cả số lẫn chữ thì chép cả hai. Chỗ không đọc chắc ghi `[không rõ]`; không đoán số tiền, ngày, tỷ lệ, số ngày. Người dùng nhắc chữ ký, ký nháy hoặc con dấu thì xem lại ảnh từng trang và báo rõ có thấy hay không, ở trang nào (máy không kiểm được các thứ này).
3. Kiểm: `python SKILL_DIR/scripts/kiem_ban_chep.py --ban-chep ket-qua/anh-quet/<tên>/ban-chep.txt --ra ket-qua`. Máy kiểm: đủ trang, không còn `[CHƯA CHÉP]`, trang không trống, số tiền bằng số khớp số tiền bằng chữ (đọc chữ ra số). Dán nguyên khối kết quả (luật 2). Đạt thì ra `ket-qua/ban-chep-da-kiem.txt`. Dòng `[CHÚ Ý]` về nhãn lạ trong ngoặc vuông hoặc trang dài ngắn lệch: mở ảnh xử lý, rồi chạy lại.
4. **Đưa người dùng `ket-qua/can-doi-chieu.md`** (mọi số tiền, ngày, tỷ lệ, thời hạn, chỗ `[không rõ]`, kèm số trang) và yêu cầu họ mở ảnh đối chiếu từng dòng. Nói thẳng: máy không đọc được ảnh, chữ này do trợ lý gõ lại nên có thể sai một chữ số; họ phải xem ảnh. Chưa đối chiếu xong thì không kết luận gì dựa trên các con số đó. Lời kết luận dùng cách nói "bản chép không thấy khác" (hoặc nêu chỗ khác) kèm lời nhắc đối chiếu số liệu với ảnh theo `can-doi-chieu.md`; không dùng các chữ "tuyệt đối", "chắc chắn".
5. Dùng `ket-qua/ban-chep-da-kiem.txt` làm bản hợp đồng cho luồng A (cần đổi sang Word trước) hoặc B (`--v0/--v1/--v2`, `--hop-dong`).
Số tiền bằng số và bằng chữ lệch nhau: có thể chép sai hoặc hợp đồng tự lệch; mở ảnh xem, sửa nếu chép sai. Hợp đồng gốc tự lệch thật thì báo người dùng đó là một điểm rủi ro của hợp đồng, và chạy lại với `--bo-qua-lech-so-chu` sau khi họ xác nhận.

### C3. So hai bản (kể cả bản quét với bản đã có)
Thứ tự khi người dùng nhờ cùng lúc so các bản chữ và kiểm một bản quét: làm phần CHÉP ẢNH (C2, đến hết bước kiểm) TRƯỚC, không mở bản chữ nào khác trong lúc chép; chép và kiểm xong mới làm phần so.

Người dùng hỏi "bản quét này có khác bản PDF (hoặc Word) lần 2 không": có `ban-chep-da-kiem.txt` rồi thì so hai bản: `python SKILL_DIR/scripts/so_sanh_3_ban.py --v0 ban-da-co.pdf --v1 ket-qua/ban-chep-da-kiem.txt --ra ket-qua` (không có `--v2`). Đọc `ket-qua/so-sanh-2-ban.md`: hai bản giống hệt thì máy in "KẾT LUẬN: máy không thấy chỗ nào khác về chữ giữa hai bản". Khác thì chép bảng tóm tắt (luật 7), và với mỗi chỗ khác mở lại ảnh xem là bản chép sai hay hợp đồng thật sự khác. Dòng nhận xét nằm riêng trong ngoặc vuông của bản chép được máy bỏ qua khi so; khác biệt máy báo ở phần chữ ký thì kiểm xem có phải do bản chép chèn chữ của bạn không, đừng giải thích là "bản quét thiếu phần chữ ký".

Khi trả lời về hai bản: chỉ nêu khác gì, ở điều nào, số nào. Chỉ đánh giá lợi hay hại khi đã biết bên mình (người dùng nói, hoặc đã ghi ở `danh-gia.json` của lượt làm trước trong cùng thư mục kết quả), và khi đánh giá phải nói theo vai của bên mình ở đúng điều đó: cùng một con số có thể lợi cho bên trả tiền và hại cho bên nhận tiền (ví dụ trần tăng phí từ 5% lên 10% có lợi cho bên cung cấp dịch vụ, bất lợi cho bên thuê dịch vụ). Chưa rõ bên mình thì hỏi, không đoán, và không viết "bất lợi cho Bên B" cho mọi khác biệt.

Nói rõ với người dùng: kết quả chỉ cho biết chữ của bản chép so với bản kia; không nói được ảnh có chữ ký, ký nháy, con dấu hay bị chỉnh sửa; số liệu vẫn đối chiếu với ảnh theo `can-doi-chieu.md`. Lời kết luận dùng cách nói "bản chép không thấy khác" (hoặc nêu chỗ khác); không dùng các chữ "chắc chắn", "tuyệt đối".

## Bộ kiểm của skill
`python SKILL_DIR/kiem/kiem.py` (Mac `python3`) chạy thật từng tính năng trên dữ liệu trong `vi-du/` và in một dòng ĐẠT hoặc CHƯA ĐẠT mỗi tính năng. Chạy khi nghi skill bị hỏng và dán kết quả cho người dùng.

## Cài đặt
- Python 3.10 trở lên. Thư viện: `python-docx`, `pypdfium2`, `pillow` (ghi trong `yeu-cau.txt`). Cài: `pip install -r yeu-cau.txt` hoặc `pip install python-docx pypdfium2 pillow` (Windows `python -m pip install ...`).
- Mac: nếu Python báo `externally-managed-environment`, tạo `~/skill-venv` (`python3 -m venv ~/skill-venv`, rồi `~/skill-venv/bin/pip install -r yeu-cau.txt`) và chạy mọi lệnh bằng `~/skill-venv/bin/python`. `skill-venv` có sẵn thì vẫn cài thêm gói của skill này vào đó.
- Không cần LibreOffice, không cần tesseract, không cần mạng.

## Ví dụ câu gõ
- "Khách sửa hợp đồng lần hai rồi, so ba bản giúp tôi và cho biết chỗ nào họ sửa rồi sửa lại."
- "Soát hợp đồng thuê văn phòng này, làm báo cáo Word tô màu và cho tôi danh sách câu hỏi đem đi hỏi luật sư."
- "Đây là bản scan hợp đồng đại lý, đọc rồi soát giúp tôi."

## Lưu ý (đã thử gì, chưa thử gì)
- Đã chạy thật trên Mac (Python 3.13) và Windows 10 (Python 3.14): bộ kiểm `kiem/kiem.py` đạt P1 đến P5 và L1 đến L3 trên cả hai hệ.
- Checklist 6 loại là danh sách điểm cần xem, viết từ thực hành thông thường. Không viện dẫn số điều, số luật. Phần luật chưa được người có chuyên môn kiểm. Máy lọc bằng từ khóa nên có thể sót hoặc báo thừa; mức rủi ro do trợ lý AI đánh giá.
- Ảnh quét: chỉ có đường trợ lý AI đọc ảnh rồi chép. Đường OCR tại máy (tesseract) đã bỏ vì không thử được trên Windows. Đã thử xuất ảnh, kiểm bản chép, đối chiếu số, bảng đối chiếu trên cả hai hệ. Việc trợ lý AI đọc ảnh đã làm một lần trên Mac với ảnh quét mẫu tự tạo (hai trang, hơi nghiêng, hơi mờ): bản chép khớp toàn bộ chữ của hợp đồng gốc dùng để tạo ảnh. Mẫu đó do chính skill tạo nên KHÔNG đại diện cho ảnh quét thật (chữ viết tay, ảnh tối, giấy nhàu, dấu mộc đè chữ). Chưa thử Windows ở bước trợ lý đọc ảnh. Độ chính xác phụ thuộc trợ lý của bạn, vì vậy bước đối chiếu số với ảnh là bắt buộc.
- PDF có lớp chữ: đã thử với PDF do LibreOffice xuất (chữ tiếng Việt có dấu, có bảng, có số trang). Chưa thử PDF nhiều cột, PDF có mật khẩu, PDF của máy quét đã có lớp chữ OCR sẵn (chữ có thể sai). Việc nhận ra lớp chữ hỏng do font cũ mới thử trên chuỗi mẫu, chưa thử PDF thật.
- So ba bản: đã thử với hợp đồng mẫu 13 điều (9 điều có đổi, 17 đoạn có đổi), kể cả khi bản lần 1 là PDF hoặc bản chép từ ảnh, và với ca điều bị xoá rồi khôi phục khác đi, ca chèn điều làm lệch số. Chỉ nhận số điều dạng "Điều N"; dạng khác thì máy so theo đoạn. Một điều có nhiều đoạn bị viết lại hoàn toàn khác thì các đoạn bên trong có thể xếp lệch hàng, nhưng vẫn nằm chung một mục.
- Chưa thử: Microsoft Word mở báo cáo (báo cáo đã mở bằng python-docx trên cả hai hệ và bằng LibreOffice để xem thử); Word bản tiếng Anh; file `.docx` có theo dõi thay đổi ở luồng ba bản; tra căn cứ pháp luật bằng tìm kiếm web.
