---
name: phan-loai-hang-loat-bang-ai
description: Phân loại hàng trăm, hàng nghìn dòng văn bản (bình luận, câu hỏi của khách, từ khoá, câu cần kiểm luật) bằng model AI qua API bất kỳ. Chia lô, ước tính chi phí trước khi chạy, có trần chi phí, thử 20 đến 30 dòng và so với tự gán tay trước, đánh dấu ca lưng chừng để người đọc lại. Ngoài ra có ba việc nữa. Một, máy tự chờ và thử lại theo bậc thang khi API lỗi tạm (mất mạng, 429, 5xx, hết giờ), lô hỏng thì gác lại làm lô khác rồi quay lại, chạy xong có tóm tắt số lần đứt và lô còn hỏng. Hai, chạy cả bộ bằng model rẻ và chỉ gửi ca lưng chừng cho model xịn, ước tính và trần chi phí tính cả hai bậc, ghi cả hai nhãn. Ba, báo cáo so với nhãn gán tay dạng Markdown và CSV có khoảng tin cậy, bảng nhầm lẫn, độ đúng và độ phủ từng nhãn, tỉ lệ trùng theo mức chắc chắn, cặp nhãn hay nhầm. Dùng khi người dùng nói "phân loại 2.000 bình luận này thành 5 nhóm", "gán nhãn hàng loạt", "thử 30 dòng trước rồi mới chạy hết", "chạy nền mà mạng chập chờn", "dùng model rẻ trước, chỗ khó mới dùng model xịn", "làm báo cáo so với nhãn tôi gán tay", "cặp nhãn nào hay bị nhầm".
---

# Phân loại hàng loạt bằng AI

Quy trình an toàn cho việc lặp lại nhiều nhất khi dùng AI: gán một nhãn cho từng dòng trong một danh sách dài. Không gắn với nhà cung cấp nào: người dùng khai địa chỉ API, tên model và khoá qua biến môi trường.

Nguyên tắc: **ước tính tiền trước, thử mẫu trước, chỉ đọc lại ca lưng chừng**.

Lệnh cơ bản nằm ở `scripts/phan_loai.py` (ước tính, thử, so sánh ngắn, chạy). Ba tính năng mở rộng nằm ở `scripts/phan_loai_mo_rong.py` (P1 và P2) và `scripts/bao_cao.py` (P3).

## Cài đặt

Cần Python 3.10 trở lên. Chỉ dùng thư viện chuẩn, không cần `pip install`. Chạy được trên Mac và Windows (trên Windows gõ `python` hoặc `py -3` thay cho `python3`). Máy có hai bản Python thì dùng `py -3` hoặc đường dẫn đầy đủ.

Cần một API model ngôn ngữ có khoá, thuộc một trong hai kiểu: `AI_KIEU=openai` (mặc định, kiểu chat/completions, đa số nhà cung cấp và máy chủ model cục bộ) hoặc `AI_KIEU=anthropic` (kiểu messages).

Model rẻ (dùng cho lệnh cơ bản và bậc 1 của hai bậc):

```
export AI_API_KEY="<khoá của bạn>"
export AI_API_URL="<địa chỉ API đầy đủ>"
export AI_MODEL="<tên model rẻ>"
export AI_GIA_VAO_USD_1M="<giá USD cho 1 triệu token vào>"
export AI_GIA_RA_USD_1M="<giá USD cho 1 triệu token ra>"
```

Windows PowerShell: `$env:AI_API_KEY="<khoá>"` (có hiệu lực trong cửa sổ đang mở), tương tự cho các biến còn lại.

Model xịn (chỉ cần khi dùng `--hai-bac`, tính năng P2):

```
export AI_MODEL_XIN="<tên model xịn>"
export AI_GIA_VAO_XIN_USD_1M="<giá USD cho 1 triệu token vào của model xịn>"
export AI_GIA_RA_XIN_USD_1M="<giá USD cho 1 triệu token ra của model xịn>"
```

Nếu model xịn ở nhà cung cấp khác hoặc khác kiểu API, khai thêm `AI_API_URL_XIN`, `AI_API_KEY_XIN`, `AI_KIEU_XIN`. Khai `AI_API_URL_XIN` khác `AI_API_URL` mà thiếu `AI_API_KEY_XIN` thì máy từ chối chạy (không gửi khoá model rẻ sang địa chỉ khác). Nếu cùng nhà cung cấp thì chỉ cần ba biến ở trên, URL và khoá lấy theo model rẻ. `AI_EXTRA_JSON_XIN` (tuỳ chọn) gộp thêm vào thân yêu cầu của model xịn; không khai thì không gộp gì. Thiếu `AI_MODEL_XIN` hoặc giá model xịn thì máy dừng và nói rõ thiếu gì, không tự chạy một bậc thay thế.

Khoá chỉ đọc từ biến môi trường: không có tham số nhận khoá, không ghi khoá ra tệp kết quả, tệp tiến độ hay nhật ký, và nếu máy chủ API lỡ lặp lại khoá trong thông báo lỗi thì khoá bị che thành `***` trước khi in. Đừng đưa khoá vào kho mã.

`AI_EXTRA_JSON` (tuỳ chọn): JSON gộp thêm vào thân yêu cầu, ví dụ để tắt hoặc giảm chế độ "nghĩ" của model nếu API hỗ trợ. Việc phân loại đơn giản không cần model nghĩ lâu; nhớ đo lại độ trùng ở bước thử mẫu. **`AI_EXTRA_JSON` chỉ áp cho model rẻ. Model xịn (hai bậc) phải khai riêng `AI_EXTRA_JSON_XIN`**; quên khai thì model xịn có thể dùng hết token cho phần nghĩ, trả rỗng mà vẫn tốn token (máy sẽ chẩn đoán và dừng bậc hai sớm, xem mục P2).

Ví dụ thật cho model có chế độ nghĩ. Đã đo trên Ollama qua địa chỉ có đuôi `/v1/chat/completions`: `{"reasoning_effort":"none"}` tắt được phần nghĩ, còn `{"think":false}` KHÔNG tắt được ở địa chỉ này. Máy chủ khác thì xem tài liệu của máy chủ đó, đừng đoán tên tham số. Cách đặt biến (nháy đơn ở ngoài, nháy kép ở trong JSON, đặt sai nháy thì máy báo "AI_EXTRA_JSON không phải JSON hợp lệ"):

```
Mac:                export AI_EXTRA_JSON='{"reasoning_effort":"none"}'
Windows PowerShell: $env:AI_EXTRA_JSON = '{"reasoning_effort":"none"}'
```

Cho model xịn thì đổi tên biến thành `AI_EXTRA_JSON_XIN`. Không tắt được phần nghĩ thì chữa bằng ba việc: nới trần token ra (`AI_EXTRA_JSON='{"max_tokens":4000}'`; khoá `max_tokens` trong biến này ghi đè trần máy tự đặt, đã kiểm trong mã và bằng bộ kiểm mã U5), giảm `--lo` (ví dụ 4) để mỗi lần hỏi ít dòng, và tăng `--het-gio` vì model nghĩ trả lời chậm.

## Lệnh chạy lâu (luật cho trợ lý)

Lệnh `thu` và `chay` có thể chạy nhiều phút, nhất là khi model nghĩ lâu hoặc API chậm.

- Đặt hạn giờ của công cụ chạy lệnh ở mức lớn nhất cho phép. Công cụ đẩy lệnh ra chạy nền khi quá hạn.
- KHÔNG kết thúc lượt trả lời khi lệnh còn chạy nền. Chờ nó xong rồi mới trả lời.
- Lệnh bị cắt hoặc bị dừng (quá hạn giờ, mất mạng, tắt máy): chạy lại ĐÚNG lệnh cũ. Với `chay`, máy tự làm tiếp từ tệp tiến độ `.tiendo.jsonl`, dòng đã xong không bị gọi lại. Lặp cho tới khi lệnh thoát mã 0 và in dòng tóm tắt cuối ("Xong N/N dòng"). Lệnh `thu` không có tệp tiến độ: chạy lại thì làm lại cả mẫu (chỉ 30 dòng).
- Mã thoát 2 là còn dòng chưa xong: chạy lại. Mã 1 là lỗi cấu hình hoặc lỗi không thử lại được (khoá sai, sai địa chỉ): không lặp, đọc lỗi rồi báo người dùng. Chạy lại mà số dòng xong không tăng thì cũng dừng lặp và báo lý do ghi trong tóm tắt.
- Chỉ khi đó mới báo kết quả cho người dùng.

## Quy trình chung

Dữ liệu: CSV có một cột văn bản (hoặc TXT mỗi dòng một mục). Nhãn: tệp `nhan.txt`, mỗi dòng `nhãn: mô tả ngắn` (mô tả ranh giới giữa các nhãn càng rõ, kết quả càng ổn). Mẫu: `vi-du/nhan.txt`, `vi-du/binh-luan.csv`, nhãn gán tay của bộ mẫu `vi-du/nhan-tay.csv`.

`ma_dong` là **số thứ tự dòng dữ liệu 1..N của tệp vào** (không tính dòng tiêu đề). Máy tự đánh số, ghi vào tệp kết quả, và mọi tệp nhãn tay ghép với kết quả qua số này.

Bộ dữ liệu nhỏ hơn 30 dòng, hoặc người dùng đã có sẵn nhãn tay cho cả bộ: **không cần bước `thu`**. Chạy thẳng `chay`, rồi `bao_cao.py` so với nhãn tay (ví dụ `--cot-nhan-tay` ở mục P3). Nếu vẫn gõ `thu -n` lớn hơn số dòng của bộ thì máy lấy hết các dòng và nói rõ như vậy.

1. **Ước tính, chưa tốn tiền**: `python3 scripts/phan_loai_mo_rong.py uoc-tinh --vao vi-du/binh-luan.csv --cot binh_luan --nhom vi-du/nhan.txt`
2. **Thử 30 dòng ngẫu nhiên**: `python3 scripts/phan_loai_mo_rong.py thu --vao vi-du/binh-luan.csv --cot binh_luan --nhom vi-du/nhan.txt -n 30`. Ghi `ket-qua-thu.csv` và `mau-thu-gan-tay.csv` (cột `nhan_tay` để trống).
3. **Người dùng TỰ gán nhãn tay 30 dòng đó**, chưa nhìn kết quả máy, rồi so: `python3 scripts/bao_cao.py --may ket-qua-thu.csv --tay mau-thu-gan-tay.csv --nhom vi-du/nhan.txt --cot binh_luan --ra bao-cao` (báo cáo đầy đủ, P3). Lệnh `so-sanh` ngắn của `phan_loai.py` cũng dùng được: `python3 scripts/phan_loai.py so-sanh --may ket-qua-thu.csv --tay mau-thu-gan-tay.csv`. Trùng thấp thì sửa mô tả nhãn rồi thử lại bằng mẫu khác; chỉ chạy cả bộ khi mức trùng đủ dùng.
4. **Chạy cả bộ**: `python3 scripts/phan_loai_mo_rong.py chay --vao binh-luan.csv --cot binh_luan --nhom nhan.txt --ra ket-qua.csv --tran-usd 2`

**Ước tính token ra và tiền chỉ sát với model KHÔNG nghĩ.** Model có chế độ nghĩ tính cả phần nghĩ vào token ra: một lượt thử ước 644 token ra, thực tế 9040 (lệch khoảng 14 lần). Khi token ra thực vượt 3 lần ước tính, `thu` và `chay` in dòng `CHÚ Ý bậc ...` nêu hai con số và gợi ý tắt phần nghĩ (cũng ghi vào `ket-qua.tom-tat.json`, mục `canh_bao_token_ra`). Thấy dòng đó thì nói lại với người dùng: tiền thật cao hơn ước tính.

**Con số báo cho người dùng phải chép, không tự đếm.** Số dòng mỗi nhãn, số trùng, số lệch, số dòng cần đọc lại, tiền: chép từ dòng tóm tắt máy in (có dòng `Số dòng theo nhãn (nhãn cuối cùng): ...`, cùng nội dung trong `ket-qua.tom-tat.json`, mục `theo_nhan`) hoặc từ báo cáo của `bao_cao.py` (`bao-cao.md`, `tong-quat.csv`). Không đếm nhẩm từ tệp kết quả, không làm tròn lại.

Kết quả có thêm cột `nhan`, `do_chac` (chac, kha_chac, luong_chung, loi) và `can_doc_lai` (1 là ca lưng chừng hoặc lỗi). **Chỉ cần đọc lại các dòng `can_doc_lai = 1`.** Tuỳ chọn chung: `--lo 20` (số dòng mỗi lô), `--che-sdt` (thay số điện thoại và email bằng `[sdt]`, `[email]` trước khi gửi), `--tran-usd` (trần chi phí, mặc định 1.0; ước tính vượt trần thì không chạy, chi phí thật vượt trần giữa chừng thì dừng, kết quả đã làm vẫn được giữ).

Tệp ra nằm cạnh `--ra`: `ket-qua.csv`, `ket-qua.tiendo.jsonl` (tiến độ), `ket-qua.tom-tat.json` (tóm tắt lần chạy). Lệnh `phan_loai.py` cũng đọc và ghi cùng tệp tiến độ.

## P1. Tự chạy tiếp khi đứt

Khi nào dùng: chạy cả bộ lâu, mạng chập chờn, API hay trả 429 hoặc 5xx, và người dùng không muốn ngồi gõ lại lệnh. Lệnh `chay` của `phan_loai_mo_rong.py` làm việc này mặc định, không cần bật gì.

Máy làm:

- Lỗi tạm (mất mạng, hết giờ, HTTP 408, 425, 429, 5xx, phản hồi 200 nhưng không phải JSON đúng dạng API): chờ rồi thử lại theo bậc thang `--cho-dau` giây (mặc định 2), gấp đôi mỗi lần, tối đa `--cho-toi-da` giây mỗi lần (mặc định 60). Nếu API gửi `Retry-After` lớn hơn thì chờ đúng theo đó (tôn trọng cả khi lớn hơn `--cho-toi-da`). Mỗi lô thử lại tối đa `--thu-lai` lần mỗi vòng (mặc định 5), mỗi lần gọi chờ tối đa `--het-gio` giây (mặc định 120).
- Trần tổng thời gian chờ cả lần chạy `--tran-cho` giây (mặc định 900). Hết trần thì dừng, kết quả giữ nguyên, báo rõ.
- Lô hỏng hẳn trong một vòng thì **gác lại**, làm các lô khác trước; làm hết rồi quay lại các lô đã gác, tối đa `--vong-lai` vòng (mặc định 2), nghỉ một nhịp trước mỗi vòng quay lại.
- Lỗi 401, 403, 404 (khoá sai, không có quyền, sai địa chỉ hoặc tên model): dừng cả lần chạy ngay, không thử lại. Lỗi 4xx khác là lô bị từ chối vĩnh viễn: không thử lại lô đó; 3 lô liên tiếp bị từ chối thì dừng cả lần chạy (thường là lỗi cấu hình hoặc hết hạn mức).
- Dòng nào model trả thiếu hoặc nhãn sai thì chỉ hỏi lại đúng các dòng đó (`--thu-lai-dinh-dang`, mặc định 2 lần), không hỏi lại cả lô. Dòng nào đã có kết quả thì ghi vào tệp tiến độ ngay và không bao giờ bị gọi lại.
- Trần chi phí vẫn canh: trước mỗi lần gọi, nếu tiền đã tiêu cộng ước tính lần gọi đó vượt `--tran-usd` thì dừng.
- Tắt máy giữa chừng hoặc dừng vì bất cứ lý do gì: gõ lại đúng lệnh cũ, chỉ phần chưa xong được làm tiếp. Tệp tiến độ có dòng dấu vết dữ liệu; đổi dữ liệu hoặc bộ nhãn mà dùng lại tên `--ra` cũ thì máy từ chối (đổi `--ra` hoặc xoá tệp tiến độ).

Chạy xong in tóm tắt: xong bao nhiêu dòng, số dòng theo từng nhãn, số lần gọi API, số lần đứt (chia theo 429, 5xx, mạng, hết giờ), tổng thời gian chờ, số lô gác lại rồi quay lại làm, lô nào còn hỏng (kèm dòng và lý do), chi phí. Cùng nội dung ghi vào `ket-qua.tom-tat.json`. Mã thoát 0 là xong hết; 2 là còn dòng chưa xong hoặc dừng giữa chừng; 1 là lỗi cấu hình hoặc lỗi không thử lại được.

Lệnh `chay` của `phan_loai.py` đơn giản hơn: thử một lô tối đa 3 lần, chờ 1, 2, 4 giây, coi mọi lỗi như nhau (chỉ 401 và 403 là dừng thử), không đọc `Retry-After`, lô hỏng thì bỏ qua và chỉ được làm lại khi người dùng gõ lại lệnh, không có trần tổng thời gian chờ, thử lại thì gửi lại cả lô kể cả dòng đã có kết quả, và không có tóm tắt số lần đứt. Cần các việc trên thì dùng `phan_loai_mo_rong.py`.

Bước kiểm: chạy `python3 kiem/kiem.py --chi P1`. Bộ kiểm dùng máy chủ giả cố ý trả 429 (có `Retry-After`), 500, 503, ngắt kết nối và chậm quá hạn, rồi xác nhận mọi dòng được gán nhãn đúng một lần, không dòng nào bị gọi lại sau khi đã xong (kể cả khi tiến trình bị ngắt giữa chừng bằng cách kill), và trần chi phí vẫn chặn được.

## P2. Hai bậc model cho ca lưng chừng

Khi nào dùng: bộ dữ liệu lớn, model rẻ làm được phần lớn, chỉ một phần nhỏ dòng khó cần model xịn; muốn trả tiền model xịn chỉ cho phần đó.

Lệnh: thêm `--hai-bac` vào `uoc-tinh`, `thu` hoặc `chay` của `phan_loai_mo_rong.py`, và khai biến model xịn như ở mục Cài đặt.

```
python3 scripts/phan_loai_mo_rong.py uoc-tinh --vao binh-luan.csv --cot binh_luan --nhom nhan.txt --hai-bac --ty-le-lung-chung 0.2
python3 scripts/phan_loai_mo_rong.py chay --vao binh-luan.csv --cot binh_luan --nhom nhan.txt --ra ket-qua.csv --tran-usd 2 --hai-bac
python3 scripts/phan_loai_mo_rong.py chay --vao binh-luan.csv --cot binh_luan --nhom nhan.txt --ra ket-qua.csv --tran-usd 2 --hai-bac --bac-hai-tu kha_chac
```

Máy làm: chạy cả bộ bằng model rẻ (bậc 1). Dòng nào model rẻ đánh dấu lưng chừng (`do_chac` = 1) hoặc trả sai định dạng (thiếu mục, nhãn không có trong danh sách, sau số lần hỏi lại cho phép) thì gửi riêng cho model xịn (bậc 2, lô kích thước `--lo-xin`, mặc định bằng `--lo`). Dòng model rẻ báo chắc thì giữ nguyên; bậc hai không bắt được ca model rẻ sai mà vẫn tự tin.

Ngưỡng lên bậc hai `--bac-hai-tu`:

- `luong_chung` (mặc định): chỉ dòng lưng chừng và dòng lỗi định dạng lên bậc hai.
- `kha_chac`: thêm cả dòng model rẻ báo "khá chắc" (`do_chac` = 2). Dòng báo "chắc" không bao giờ lên bậc hai ở cả hai ngưỡng.
- Ước tính trước khi chạy, `--ty-le-tu` (đếm đúng các mức do_chac của mẫu theo ngưỡng đã chọn), tóm tắt màn hình và `ket-qua.tom-tat.json` (mục `bac_hai_tu`) đều theo ngưỡng đã chọn.
- Đổi ngưỡng giữa chừng trên cùng tệp tiến độ thì máy TỪ CHỐI, không gọi API (vì dòng đã qua hay chưa qua bậc hai sẽ lẫn hai kiểu). Muốn đổi thì dùng `--ra` khác, hoặc xoá tệp `.tiendo.jsonl` để làm lại từ đầu. Chạy lại cùng ngưỡng thì làm tiếp bình thường.

**Khi không dòng nào (hoặc rất ít dòng) lên bậc hai:** máy in một đoạn CHÚ Ý (và ghi vào `ket-qua.tom-tat.json`, mục `canh_bao_bac_hai`) nói model xịn CHƯA được dùng cho dòng nào vì model rẻ không báo dòng nào dưới ngưỡng, kèm phân bố `do_chac` của model rẻ (chắc, khá chắc, lưng chừng; mục `phan_bo_do_chac_model_re`) và gợi ý `--bac-hai-tu kha_chac`. **Luật cho trợ lý AI: phải nói lại điều này với người dùng. Không được nói "đã dùng model xịn cho chỗ khó" khi số dòng lên bậc hai bằng 0; kết quả lúc đó hoàn toàn là của model rẻ.**

**Model hết token cho phần nghĩ:** khi phản hồi rỗng hoặc bị cắt mà số token ra chạm hoặc gần trần, máy in chẩn đoán nêu đúng bậc nào và biến nào cần khai (`AI_EXTRA_JSON` cho model rẻ, `AI_EXTRA_JSON_XIN` cho model xịn). Lô như vậy không bị hỏi lại y nguyên (chỉ tốn thêm token). Ở bậc hai, 2 lô liên tiếp hỏng kiểu này thì dừng bậc hai sớm; các dòng chưa qua bậc hai giữ nhãn model rẻ và `can_doc_lai = 1`, mã thoát 2. Khai biến còn thiếu rồi gõ lại đúng lệnh cũ để làm tiếp. Chẩn đoán nêu luôn ví dụ: với Ollama qua địa chỉ `/v1/chat/completions`, đặt biến bằng `{"reasoning_effort":"none"}` (máy chủ khác thì xem tài liệu của máy chủ đó). Không tắt được phần nghĩ thì nới trần bằng `{"max_tokens":4000}`, giảm `--lo` (ví dụ 4), tăng `--het-gio`. Cách đặt biến trên Mac và PowerShell: xem mục Cài đặt.

Nói thật về hiệu quả: hai bậc chỉ có tác dụng khi model rẻ biết tự báo chỗ nào chưa chắc. Model hay tự báo "chắc" ở mọi dòng thì gần như không dòng nào lên bậc hai và hai bậc ít tác dụng. Vì vậy hãy chạy `thu` bằng model rẻ trước, xem trong `ket-qua-thu.csv` (hoặc báo cáo P3, mục theo `do_chac`) model báo mấy dòng khá chắc và lưng chừng, rồi mới chọn ngưỡng và dùng `--ty-le-tu`. Ca model rẻ sai mà vẫn báo chắc thì không lên bậc hai ở bất cứ ngưỡng nào.

Cột kết quả thêm (sau các cột của `phan_loai.py`): `nhan_re`, `do_chac_re`, `nhan_xin`, `do_chac_xin`, `model_quyet` (`re` hoặc `xin`), `hai_model_dong_y` (`co`, `khong`, hoặc trống nếu không đủ hai nhãn). `nhan` và `do_chac` là nhãn cuối cùng. `can_doc_lai = 1` khi model xịn cũng lưng chừng, hoặc hai model lệch nhau, hoặc dòng chưa qua được bậc hai (khi đó giữ nhãn model rẻ).

Ước tính trước khi chạy tính cả hai bậc. Số dòng lên bậc hai lấy theo giả định `--ty-le-lung-chung` (mặc định 0.2), hoặc theo tỉ lệ thật của mẫu nếu đưa tệp kết quả của lệnh `thu` vào `--ty-le-tu ket-qua-thu.csv` (nên chạy `thu` bằng model rẻ trước). Trần `--tran-usd` tính gộp cả hai bậc: ước tính hai bậc vượt trần thì không gọi API lần nào.

Chạy xong in: bao nhiêu dòng lên bậc hai, tiền từng bậc, hai model đồng ý bao nhiêu và lệch bao nhiêu, và so với chạy toàn bộ bằng model xịn thì đỡ bao nhiêu (ước tính bằng số token thật đo ở bậc 1, nhân giá model xịn người dùng khai; nếu giá model xịn gần hoặc bằng giá model rẻ thì hai bậc không rẻ hơn và máy nói thẳng như vậy). Ghi vào `ket-qua.tom-tat.json` (mục `bac1`, `bac2`, `toan_bo_bang_xin_usd`, `do_di_usd`).

Bước kiểm: `python3 kiem/kiem.py --chi P2`. Bộ kiểm dùng hai máy chủ giả đóng vai hai nhà cung cấp (khác kiểu API, khác khoá) và xác nhận: model xịn chỉ được hỏi đúng các dòng lưng chừng hoặc lỗi định dạng, khoá không bị gửi nhầm sang nhà cung cấp kia, từng cột kết quả đúng với đáp án biết trước, tiền từng bậc khớp với số token máy chủ giả đã trả.

## P3. Báo cáo so với nhãn gán tay

Khi nào dùng: đã gán tay một mẫu (thường 30 đến vài trăm dòng) và muốn biết máy đúng đến đâu, sai kiểu gì, nên sửa mô tả nhãn nào.

```
python3 scripts/bao_cao.py --may ket-qua-thu.csv --tay mau-thu-gan-tay.csv --nhom nhan.txt --cot binh_luan --ra bao-cao
```

`--may` là tệp kết quả (của `thu` hoặc `chay`, một bậc hay hai bậc). `--tay` là CSV nhãn tay (gán tay một phần số dòng cũng được; chỉ các dòng có cả hai nhãn được so). Có ba cách đưa nhãn tay vào:

- **Tệp riêng có cột `ma_dong` và `nhan_tay`**: ghép theo `ma_dong`.
- **Nhãn tay nằm trong chính tệp của người dùng** (ví dụ cột "Nhãn của tôi"): `--tay tep-cua-nguoi-dung.csv --cot-nhan-tay "Nhãn của tôi" --cot "Câu hỏi"`. Tên cột bất kỳ, so không phân biệt hoa thường và dấu cách thừa. Nếu tệp này không có cột `ma_dong`, máy ghép theo thứ tự dòng, CHỈ KHI số dòng bằng nhau và (khi có `--cot`) nội dung cột văn bản khớp từng dòng; lệch thì dừng và nêu dòng nào lệch, không ghép bừa. Không có `--cot` thì máy vẫn ghép khi số dòng bằng nhau nhưng ghi rõ vào báo cáo là chưa kiểm được nội dung, nên luôn nên đưa `--cot`.
- **Nhãn tay đã nằm sẵn trong tệp kết quả** (vì `chay` giữ nguyên các cột gốc của tệp vào): bỏ `--tay`, chỉ cần `--may ket-qua.csv --cot-nhan-tay "Nhãn của tôi"`.

Nhãn tay phải đúng một nhãn trong danh sách (`--nhom`; không có `--nhom` thì máy lấy các nhãn model đã gán). Nhãn gõ sai, khác hoa thường hay thừa dấu cách bị nêu rõ từng dòng (kèm gợi ý nhãn gần giống), ghi vào `nhan-tay-khong-hop-le.csv`, và KHÔNG tính vào so sánh, thay vì lặng lẽ tính là lệch. Người dùng sửa nhãn tay rồi chạy lại. `--nhom` (tuỳ chọn) để xếp thứ tự nhãn và hiện cả nhãn chưa dòng nào. `--cot` (tuỳ chọn, nên có) hiện nội dung các dòng lệch và dùng để kiểm việc ghép theo thứ tự dòng.

Ra trong thư mục `--ra`: `bao-cao.md` (đọc được ngay) cùng các tệp CSV mở bằng Excel: `tong-quat.csv`, `nham-lan.csv`, `tung-nhan.csv`, `theo-do-chac.csv`, `dong-lech.csv`, `hai-model.csv` khi kết quả có hai model, và `nhan-tay-khong-hop-le.csv` khi có nhãn tay không thuộc danh sách. Nội dung:

1. Tỉ lệ trùng chung kèm cỡ mẫu và khoảng tin cậy 95% (công thức Wilson). Mẫu dưới 30 dòng được ghi rõ là rất nhỏ, dưới 100 dòng là nhỏ, và số chỉ là ước lượng.
2. Bảng nhầm lẫn: hàng là nhãn tay, cột là nhãn máy.
3. Độ đúng (trong các dòng máy gán nhãn này, tay cũng gán nhãn này bao nhiêu phần trăm) và độ phủ (trong các dòng tay gán nhãn này, máy tìm ra bao nhiêu phần trăm) từng nhãn.
4. Tỉ lệ trùng tách theo `do_chac`, kèm nhận xét ca lưng chừng có thật sự kém hơn ca chắc không.
5. Nếu có hai model: so từng model với nhãn tay (cả mẫu, và riêng các dòng đã lên bậc hai để so công bằng), và khi hai model đồng ý hoặc lệch nhau thì ai đúng.
6. Các dòng lệch xếp theo cặp nhãn hay nhầm nhất (gộp hai chiều, xếp theo số dòng, hoà thì theo thứ tự chữ cái), kèm gợi ý xem lại mô tả của hai nhãn trong cặp từ 2 dòng lệch trở lên. Báo cáo chỉ nêu cặp, không tự viết lại nhãn.

Bước kiểm: `python3 kiem/kiem.py --chi P3`. Bộ kiểm dựng sẵn tệp kết quả và nhãn tay có đáp án biết trước (bảng nhầm lẫn 4 x 4 tính tay, trùng 30/40, khoảng tin cậy, độ đúng và độ phủ từng nhãn, tách theo `do_chac`, thứ tự cặp nhầm, và một bộ hai model 20 dòng) rồi so từng con số của báo cáo với số tính tay. Có thể thử ngay: `python3 scripts/bao_cao.py --may vi-du/ket-qua-hai-bac-mau.csv --tay vi-du/nhan-tay.csv --nhom vi-du/nhan.txt --cot binh_luan --ra bao-cao` (tệp mẫu này do máy chủ giả tạo, nhãn không phản ánh chất lượng của model thật).

## Ví dụ câu gõ với trợ lý

- "Phân loại 2.000 bình luận này thành 5 nhóm, thử 30 dòng trước."
- "Ước tính chi phí gán nhãn cột câu_hỏi trong tệp này nếu dùng model rẻ trước, model xịn cho ca khó."
- "Chạy tiếp tệp phân loại bị ngắt hôm qua."
- "Làm báo cáo so với 30 dòng tôi gán tay, cặp nhãn nào hay bị nhầm?"

## Giới hạn

- Nhãn do máy gán là ước lượng, không phải sự thật. Mức trùng đo trên 20 đến 30 mẫu chỉ cho cảm giác. Nhãn gán tay cũng do người gán, có thể sai.
- Mô tả nhãn mơ hồ, hai nhãn chồng nhau thì kết quả kém dù model tốt đến đâu.
- Mỗi dòng chỉ một nhãn. Dòng có nhiều ý sẽ bị ép về một nhãn.
- Hai bậc: ca model rẻ sai mà báo chắc thì không bị gửi lên bậc hai. Mức đỡ tiền chỉ là ước tính theo giá người dùng tự khai; người dùng tự chịu trách nhiệm khai đúng giá.
- Chờ và thử lại không biến một API hỏng thành chạy được: hết trần chờ hoặc hết số lần thử thì dừng và báo.
- Chi phí chỉ đọc từ phần số token mà API trả về; API không trả số token thì chi phí thật hiện 0 và chỉ có ước tính để canh.

## Lưu ý

- Gọi API trả phí: luôn xem số ước tính trước khi chạy; đặt `--tran-usd` thấp ở lần đầu.
- Dữ liệu gửi cho API sẽ rời khỏi máy bạn. Đừng gửi dữ liệu khách hàng, số điện thoại, email, nội dung bí mật cho bên thứ ba khi chưa được phép; dùng `--che-sdt` và tự rà thêm các thông tin định danh khác (tên, địa chỉ). Với hai bậc, dữ liệu có thể đi tới hai nhà cung cấp.
- Skill chạy ngoại tuyến trừ chính các lệnh gọi API; không gọi mạng nào khác.
- Đã thử trên Mac (Python 3.13) bằng bộ kiểm `kiem/kiem.py`: các mã L1 đến L3, P1 đến P3, K1, B1, U1 đến U5, C1 chạy bằng máy chủ giả trên máy, theo cả hai kiểu API. Trên Windows 10 (Python 3.14) chỉ thử bằng máy chủ giả, cũng đạt đủ 14 mã (kể cả phép kill tiến trình giữa chừng). Chưa thử trên Windows với model thật. Ví dụ `{"reasoning_effort":"none"}` và cách nới trần token đã chạy thật trên máy chủ model tại chỗ qua địa chỉ `/v1/chat/completions`; với máy chủ khác chưa thử. Cảnh báo token ra vượt 3 lần ước tính và dòng số dòng theo nhãn mới chỉ kiểm bằng máy chủ giả (mã U5).
- Đã thử với model thật chạy tại chỗ trên Mac, qua API kiểu chat/completions (`AI_KIEU=openai`), trên 40 dòng mẫu: một bậc (thử 30 dòng), hai bậc, và báo cáo so với nhãn gán tay. Giá khai trong lần thử là giá giả định để thấy phép tính, model tại chỗ không tốn tiền. Chưa thử với API trả phí của nhà cung cấp nào; chưa thử kiểu messages (`AI_KIEU=anthropic`) với máy chủ thật.
- Điều rút ra từ model thật, cần biết khi dùng:
  - Model hay trả mảng JSON xuống dòng, thụt lề, tốn khoảng 25 token mỗi dòng. `phan_loai_mo_rong.py` vì vậy đặt trần token ra rộng (40 mỗi dòng cộng 300) và ước tính 26 token ra mỗi dòng (`phan_loai.py` ước 14 mỗi dòng). Câu trả lời bị cắt giữa chừng (mất dấu `]`) vẫn được nhặt các dòng đã trả đủ.
  - Model đôi khi bỏ sót một dòng mà không báo; máy chỉ hỏi lại đúng dòng đó.
  - Model có chế độ "nghĩ" có thể dùng hết trần token cho phần nghĩ và trả nội dung rỗng. Khi đó khai `AI_EXTRA_JSON` (model rẻ) hoặc `AI_EXTRA_JSON_XIN` (model xịn, khai riêng, không dùng chung) để tắt hoặc giảm chế độ nghĩ rồi thử lại. Tên tham số tuỳ máy chủ: ví dụ thật đã đo và cách chữa khi không tắt được nằm ở mục Cài đặt (đoạn `AI_EXTRA_JSON`). Đừng đoán `{"think":false}`: ở địa chỉ `/v1/chat/completions` của Ollama nó không có tác dụng.
  - Model nhỏ chạy tại chỗ tự báo "rất chắc" gần như mọi dòng, kể cả câu mơ hồ: trên 40 dòng mẫu chỉ 3 dòng khá chắc, không dòng nào lưng chừng; trên 24 câu mơ hồ tự viết, cả 24 dòng báo chắc dù 5 dòng sai. Vì vậy ở hai bậc, số dòng lên bậc hai chủ yếu đến từ lỗi định dạng chứ không từ lưng chừng. Hãy đo tỉ lệ này bằng `thu` rồi dùng `--ty-le-tu`; nếu model của bạn không bao giờ báo lưng chừng thì hai bậc ít có tác dụng. Thử với `--bac-hai-tu kha_chac` trên 40 dòng mẫu (cùng model tại chỗ): 3 dòng khá chắc lên bậc hai, hai model đồng ý cả 3, một dòng trong đó cả hai cùng sai so với nhãn tay.
