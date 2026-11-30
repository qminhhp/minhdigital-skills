---
name: lay-luot-tim-tu-khoa
description: Lấy lượt tìm kiếm thật theo tháng của từ khoá tiếng Việt từ Google Keyword Planner (Google Ads API hoặc tệp CSV tải về), gộp biến thể không dấu và sai dấu để không cộng trùng lượt tìm, phân nhóm theo ý định (mua ngay, so sánh, tìm hiểu). Chạy được từ vài nghìn từ khoá (đã thử 5.000) qua API theo lô, có sổ tiến độ, bị đứt thì chạy tiếp đúng lô chưa xong, gộp biến thể trên toàn bộ, không cần cài thư viện google-ads. Xuất kế hoạch bài từ các nhóm đã gộp và ý định (nhóm, từ khoá chính, từ phụ, tổng lượt tìm, ý định, loại bài gợi ý, thứ tự ưu tiên) bằng luật cố định, không dùng AI. Có đường không cần API chạy được trên Windows lẫn Mac: skill chia danh sách thành các tệp lô, chỉ từng bước bấm, người dùng tự tải CSV từ Keyword Planner của họ, skill nhận lại mọi tệp tải về (giao diện tiếng Anh hay tiếng Việt, UTF-16 hay UTF-8), báo lô nào còn thiếu và tệp lạ trong một lần rồi gộp. Dùng khi người dùng nói "lấy lượt tìm của danh sách từ khoá này", "chạy 5.000 từ khoá", "gộp biến thể không dấu", "tổng lượt tìm nhóm từ khoá", "Keyword Planner", "từ khoá nào đáng làm SEO", "lên kế hoạch bài từ danh sách từ khoá", "xếp thứ tự bài nên viết", "tôi dùng Windows không có API", "chia từ khoá thành lô để tải CSV", "gộp các tệp CSV Keyword Planner đã tải".
---

# Lấy lượt tìm từ khoá tiếng Việt

Skill gồm các phần cơ bản (gộp biến thể, ý định, đọc tệp Keyword Planner, `kwp_api.py`) và bốn tệp mở rộng trong `scripts/`: `kwp_lo.py` (chạy lô qua API, có sổ tiến độ), `ke_hoach_bai.py` (kế hoạch bài), `lo_thu_cong.py` (đường tải CSV tay, không cần API), `mo_rong_chung.py` (đồ dùng chung, không chạy trực tiếp).

Việc nền không đổi: người Việt gõ "bàn học gỗ", "ban hoc go", "bàn học gổ", và cộng hết các dòng là sai. Máy gộp theo từ khoá bỏ dấu, lượt tìm của nhóm là tổng các số KHÁC NHAU (cùng số nghĩa là Google đã gộp, chỉ tính một lần). Ý định phân loại trên bản có dấu của dòng đại diện.

## Luật cho trợ lý AI (đọc trước, làm đúng)

1. **Làm hết phần đã chắc, rồi mới hỏi phần còn thiếu.** Dữ liệu trông lạ (ít dòng, nhiều nhóm 0 lượt) không phải lý do dừng giữa chừng: làm hết rồi nêu nhận xét ở cuối.
2. **Mọi con số báo người dùng chép từ khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG` mà lệnh in ra** (cùng nội dung trong `tom-tat.json`). Không đếm lại, không làm tròn lại.
3. **Sau mỗi lệnh có dòng `Bước tiếp:`.** Nếu là lệnh thì chạy đúng lệnh đó (đường dẫn đã đầy đủ). Nếu bắt đầu bằng `HỎI người dùng` thì dừng và hỏi, KHÔNG chạy tiếp. Máy chặn thì hỏi lại; tuyệt đối không tự bỏ lô, tự xoá tệp, tự sửa danh sách từ khoá hay số liệu của người dùng để chiều máy.
4. **Lệnh chạy lâu** (`kwp_lo.py chay`): đặt hạn giờ của công cụ chạy lệnh ở mức lớn nhất cho phép, KHÔNG kết thúc lượt trả lời khi lệnh còn chạy nền. Bị cắt hoặc bị dừng thì chạy lại ĐÚNG lệnh cũ (máy làm tiếp từ sổ tiến độ, lô đã xong không bị gọi lại). Mã thoát: 0 xong; 2 còn việc dở (chạy lại, hoặc làm theo dòng `Bước tiếp`); 1 lỗi cấu hình hoặc dữ liệu (đọc lỗi, báo người dùng, không lặp); 3 đang có lệnh khác chạy ở thư mục đó (chờ nó xong, không chạy hai lệnh cùng lúc). Chạy lại mà số lô xong không tăng thì dừng lặp và báo lý do.
5. **Khoá API:** chỉ đọc từ biến môi trường hoặc tệp `google-ads.yaml` nằm NGOÀI thư mục skill. Không có tham số nhận khoá. Không đòi người dùng dán khoá vào cuộc trò chuyện, không in khoá, không ghi khoá ra tệp. Không đăng nhập Google hộ người dùng, không lái trình duyệt, không mở Keyword Planner thay họ.
6. **Báo cuối lượt** phải nhắc lại mục người dùng chưa xác nhận: nhóm có cột `nhieu_dang_co_dau` bằng 1 (chép nguyên câu chuẩn: "nhóm có từ 2 cách viết có dấu khác nhau: thường là gõ sai dấu của cùng một từ, đôi khi là hai từ khác nghĩa bị gộp; hãy xem lại các nhóm này trước khi viết bài", kèm số nhóm máy in trong khối DÁN; KHÔNG diễn giải là "ghép nhầm hai từ khác nghĩa"), lô đã bỏ khi người dùng cho phép thiếu, dòng chỉ có khoảng (1K - 10K), ý định `khac` còn nhiều, điều chưa thử thật (xem mục Lưu ý). Không viết "đúng 100%".
7. Câu hỏi và báo cáo dùng nguyên văn tên, cột, lô người dùng ghi (không đổi chữ thường).

## Quy ước lệnh

- `<skill>` là thư mục chứa tệp SKILL.md này. Nơi cài mặc định chỉ là mặc định: Mac `~/.claude/skills/lay-luot-tim-tu-khoa`, Windows `%USERPROFILE%\.claude\skills\lay-luot-tim-tu-khoa`; skill cũng có thể nằm ở `.claude/skills` của thư mục dự án hoặc nơi khác. Lấy đường dẫn thật từ danh sách skill, đừng đoán.
- Mac gõ `python3 -B`, Windows gõ `python -B` (hoặc `py -3 -B`). Máy có hai bản Python thì dùng `py -3` hoặc đường dẫn đầy đủ. Các tệp trừ `kwp_api.py` chỉ dùng thư viện chuẩn của Python 3.10 trở lên, không cần `pip install` (riêng `kwp_api.py` cần `pip install google-ads`, xem mục A). Khi người dùng đã tạo `~/skill-venv` cho skill khác thì không cần dùng nó ở đây.
- Kết quả ghi vào thư mục làm việc của người dùng (`--ra-thu-muc`), không bao giờ vào thư mục skill. Đặt tên thư mục theo việc, ví dụ `luot-tim-5000`.
- Windows: cửa sổ PowerShell thường có thể hiện chữ vỡ dấu dù tệp ghi đúng. Gõ `$env:PYTHONIOENCODING='utf-8'` và `chcp 65001` trước, hoặc dùng Windows Terminal. Tệp CSV ra có BOM UTF-8, Excel mở đúng dấu.

## Chọn đường

| Người dùng có | Làm |
|---|---|
| Tài khoản Google Ads có chi tiêu, developer token, OAuth, muốn chạy tự động | Mục P1 (`kwp_lo.py`) |
| Không có API, hoặc dùng Windows, hoặc không muốn đưa khoá | Mục P4 (`lo_thu_cong.py`): người dùng tự tải CSV theo lô |
| Đã có sẵn một tệp CSV tải từ Keyword Planner | Mục B: `gop_bien_the.py` |
| Đã có `nhom.csv` | Mục P3: `ke_hoach_bai.py` |

Hỏi người dùng đường nào nếu chưa rõ. Chuỗi thường gặp: P1 hoặc P4 ra `nhom.csv` rồi P3 ra kế hoạch bài; mỗi lệnh in sẵn lệnh tiếp theo.

## A và B: danh sách nhỏ qua API, hoặc tệp CSV có sẵn

**A. Có Google Ads API, danh sách nhỏ** (cần `pip install google-ads`, tệp `google-ads.yaml` theo mẫu của thư viện):

```
python3 -B "<skill>/scripts/kwp_api.py" do tu-khoa.txt --khach-hang 1234567890 --ra luot-tim.csv --gop nhom.csv
python3 -B "<skill>/scripts/kwp_api.py" y-tuong "bàn học gỗ" "ghế công thái học" --khach-hang 1234567890 --ra y-tuong.csv
```

`do` chia mỗi lần 1.000 từ nhưng không có sổ tiến độ: bị đứt giữa chừng thì làm lại từ đầu. Danh sách vài nghìn từ thì dùng P1. `y-tuong` (gợi ý từ mới từ hạt giống) chỉ có ở `kwp_api.py`.

**B. Đã có tệp CSV tải từ Keyword Planner:**

```
python3 -B "<skill>/scripts/gop_bien_the.py" "Keyword Stats 2026-01-01.csv" --ra nhom.csv --chi-tiet chi-tiet.csv --y-dinh "<skill>/vi-du/y-dinh.json"
```

Tự nhận tệp UTF-16, phân cách TAB, có dòng rác ở đầu. Cột tự nhận: `Keyword` hoặc `tu_khoa`; `Avg. monthly searches`, `avg_thang`, `luot_tim`. Cột khác thì chỉ bằng `--cot-tu`, `--cot-luot`. Cột lạ mà không chỉ thì lệnh dừng và nêu các cột đã thấy.

Kết quả `nhom.csv`: `dai_dien` (cách viết có dấu đại diện), `luot_tim_khu_trung` (số dùng để báo cáo), `so_bien_the`, `cac_bien_the`, `cac_so`, `so_dong_trung_so`, `nhieu_dang_co_dau` (1 là nhóm có từ 2 cách viết có dấu khác nhau: thường là gõ sai dấu của cùng một từ, đôi khi là hai từ khác nghĩa bị gộp; hãy xem lại các nhóm này trước khi viết bài), `y_dinh`. Quy tắc ý định nằm trong JSON `{"nhãn": ["mẫu regex", ...]}`, khớp đầu tiên theo thứ tự thì thắng; sửa theo ngành của người dùng (xem `vi-du/y-dinh.json`).

## P1. Chạy từ 5.000 từ khoá qua API (có sổ tiến độ)

Khi nào dùng: danh sách từ vài trăm tới vài nghìn từ, người dùng có developer token và OAuth, muốn chạy một lệnh, bị đứt thì làm tiếp.

Cấu hình (người dùng tự đặt, trợ lý không hỏi giá trị). Khai bằng biến môi trường của cửa sổ đang chạy, hoặc tệp `google-ads.yaml` đặt ngoài thư mục skill (thư mục cá nhân, hoặc `--cau-hinh <tệp>`):

| Biến môi trường | Khoá trong google-ads.yaml |
|---|---|
| `GOOGLE_ADS_DEVELOPER_TOKEN` | `developer_token` |
| `GOOGLE_ADS_CLIENT_ID` | `client_id` |
| `GOOGLE_ADS_CLIENT_SECRET` | `client_secret` |
| `GOOGLE_ADS_REFRESH_TOKEN` | `refresh_token` |
| `GOOGLE_ADS_LOGIN_CUSTOMER_ID` (nếu đi qua tài khoản quản lý) | `login_customer_id` |
| `GOOGLE_ADS_CUSTOMER_ID` hoặc `--khach-hang` (10 chữ số, không gạch) | không có trong tệp |

Mac: `export GOOGLE_ADS_DEVELOPER_TOKEN="<khoá của bạn>"`. Windows PowerShell: `$env:GOOGLE_ADS_DEVELOPER_TOKEN="<khoá của bạn>"` (có hiệu lực trong cửa sổ đang mở). Thiếu cấu hình thì lệnh nêu TÊN biến còn thiếu (không in giá trị), không tạo sổ.

Lệnh:

```
python3 -B "<skill>/scripts/kwp_lo.py" uoc-tinh "<tu-khoa.txt>" [--lo 1000]
python3 -B "<skill>/scripts/kwp_lo.py" chay "<tu-khoa.txt>" --ra-thu-muc "<thư mục làm việc>/luot-tim-5000" [--lo 1000] [--y-dinh "<y-dinh.json>"]
python3 -B "<skill>/scripts/kwp_lo.py" chay --ra-thu-muc "<thư mục làm việc>/luot-tim-5000"
python3 -B "<skill>/scripts/kwp_lo.py" trang-thai --ra-thu-muc "<thư mục làm việc>/luot-tim-5000"
```

- `uoc-tinh`: đếm số từ (sau khi bỏ dòng trống và dòng trùng) và số lô, chưa gọi API. Chạy trước, báo người dùng.
- `chay` lần đầu cần tệp từ khoá (`.txt` mỗi dòng một từ, hoặc `.csv` kèm `--cot <tên cột>`). Chạy tiếp thì chỉ cần `--ra-thu-muc`: máy nhớ tệp từ khoá và tuỳ chọn lần trước trong sổ.
- Chia lô: mặc định 1.000 từ mỗi lần gọi (API cho tối đa 10.000, `--lo` chỉnh được). Mỗi lô một yêu cầu. Giữa hai lô nghỉ `--nghi-giua-lo` giây (mặc định 1).
- Sổ tiến độ `tien-do.json` trong thư mục kết quả: từng lô `cho`, `xong`, `loi` hoặc `bi-tu-choi`, số lần gọi, lỗi cuối. Kết quả từng lô nằm ở `lo/kq-0001.json`... ghi xong mới đánh dấu `xong`. Tắt máy giữa chừng thì lô đã có kết quả hợp lệ được coi là xong, không gọi lại.
- Lỗi tạm (429 hạn mức, 5xx, 408, mạng, hết giờ, phản hồi 200 không phải JSON): chờ rồi thử lại theo bậc thang `--cho-dau` (2 giây, gấp đôi mỗi lần, tối đa `--cho-toi-da` 60 giây), tôn trọng `Retry-After` của Google kể cả khi lớn hơn. Tối đa `--thu-lai` lần mỗi lô mỗi vòng (5). Lô vẫn hỏng thì gác lại, làm lô khác, rồi quay lại tối đa `--vong-lai` vòng (2). Trần tổng thời gian chờ `--tran-cho` (900 giây). Token OAuth hết hạn (401) thì làm mới một lần rồi gửi lại.
- Lỗi 401 sau khi làm mới, 403, 404: dừng cả lần chạy (thường là developer token, quyền, mã tài khoản hoặc phiên bản API), thoát mã 1. Lỗi 4xx khác cho một lô: lô đó `bi-tu-choi`, không thử lại; 3 lô liền bị từ chối thì dừng cả lần chạy. Lô bị từ chối thì dòng `Bước tiếp` là câu hỏi người dùng (từ khoá có thể không hợp lệ), không phải lệnh chạy lại.
- Chỉ khi MỌI lô xong mới gộp biến thể trên TOÀN BỘ dòng và ghi: `luot-tim.csv` (cùng dạng với `kwp_api.py`, có 12 tháng), `nhom.csv`, `chi-tiet.csv`, `tom-tat.json`. Thiếu lô thì không ghi kết quả gộp (gộp thiếu lô thì số sai) và thoát mã 2.
- Từ Google không trả số liệu: ghi 0 với `ghi_chu` = `khong-co-so-lieu`. Từ Google báo là biến thể gần giống đã gộp vào dòng khác (`closeVariants`) không có dòng riêng; khối tóm tắt nêu cả hai con số.
- Đổi danh sách hoặc cỡ lô trên thư mục kết quả cũ thì máy từ chối (tránh lẫn số). Muốn làm lại từ đầu: thư mục khác, hoặc `--bat-dau-lai`.
- Địa chỉ API và địa chỉ đổi token mặc định là của Google (https). Biến `GOOGLE_ADS_API_BASE`, `GOOGLE_OAUTH_TOKEN_URL` chỉ để thử với máy chủ giả trên chính máy (http chỉ chấp nhận với 127.0.0.1). Phiên bản API mặc định `v26`; Google hết hỗ trợ phiên bản cũ theo lịch ở trang sunset-dates của Google Ads API, đổi bằng `--phien-ban-api v27`.

Bước kiểm: chạy `kwp_lo.py chay`, đọc khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG`, đưa cho người dùng nguyên văn. Bộ kiểm `kiem/kiem.py --chi P1` dùng máy chủ API giả, 5.000 từ khoá giả có đáp án biết trước: mỗi từ được hỏi đúng một lần, từng nhóm sau gộp bằng đáp án.

## P2. Đứt thì chạy tiếp

Không phải lệnh riêng: là hành vi của `kwp_lo.py chay` (mục P1). Khi máy báo `CHƯA XONG`, thoát mã 2, hoặc tiến trình bị tắt:

1. Chạy lại ĐÚNG lệnh cũ, hoặc lệnh ở dòng `Bước tiếp` (`chay --ra-thu-muc "<thư mục>"`). Chỉ lô chưa xong được gọi.
2. Muốn xem trạng thái: `trang-thai`.
3. Hai lệnh `chay` cùng một thư mục: lệnh sau bị từ chối (mã 3, nói rõ lý do). Khoá cũ do tiến trình đã chết để lại thì được tiếp quản tự động.

Bước kiểm: `kiem/kiem.py --chi P2` (lô hỏng 500, 429 có `Retry-After`, token hết hạn, kill tiến trình giữa chừng rồi chạy lại: lô đã xong không bị gọi lại).

## P3. Xuất kế hoạch bài

Khi nào dùng: có `nhom.csv` (từ P1, P4 hoặc `gop_bien_the.py`), người dùng muốn biết nên viết bài gì trước.

```
python3 -B "<skill>/scripts/ke_hoach_bai.py" "<nhom.csv>" --ra-thu-muc "<thư mục làm việc>/ke-hoach" [--luat "<luat-uu-tien.json>"] [--y-dinh "<y-dinh.json>"] [--toi-thieu-luot 1] [--khong-gom]
```

Máy làm bằng luật cố định, không dùng AI, không gọi mạng. LUẬT (cũng ghi trong `ke-hoach-bai.md`):

1. Bỏ nhóm có tổng lượt tìm dưới `--toi-thieu-luot` (mặc định 1, tức bỏ nhóm 0 lượt). Nhóm bị bỏ vẫn liệt kê trong `ke-hoach-chi-tiet.csv`.
2. Gom bài: nhóm A là từ phụ của nhóm B khi cùng ý định và cụm từ khoá bỏ dấu của B (từ 2 từ trở lên) nằm trọn, theo ranh giới từ, trong cụm của A. Có nhiều B thì lấy B dài nhất, hoà thì lượt tìm cao hơn. Chuỗi A, B, C gom hết về C. Mỗi nhóm vào đúng một bài. `--khong-gom` tắt bước này.
3. Tổng lượt tìm của bài = tổng `luot_tim_khu_trung` của các nhóm trong bài.
4. Điểm = tổng lượt tìm nhân hệ số ý định. Mặc định: `mua-ngay` 1,5; `so-sanh-danh-gia` 1,2; `tim-hieu` 1,0; `khac` 0,6; nhãn lạ 1,0. Điểm lớn đứng trước; hoà thì tổng lượt tìm lớn hơn, rồi theo chữ cái từ khoá chính bỏ dấu. Thứ tự ưu tiên là số thứ tự sau khi xếp.
5. Loại bài gợi ý chọn theo ý định (trang danh mục hoặc sản phẩm, bài so sánh hoặc đánh giá, bài hướng dẫn hoặc giải thích; ý định `khac` thì ghi cần người chọn).

Đổi hệ số và loại bài bằng JSON (chỉ ghi khoá muốn đổi, mẫu đầy đủ ở `mau/luat-uu-tien.json`). Khoá lạ trong tệp luật bị từ chối. Tệp vào không có cột ý định thì máy phân loại bằng `vi-du/y-dinh.json` trên từ khoá chính; có `--y-dinh` thì phân loại lại theo tệp đó.

Đầu ra trong `--ra-thu-muc`:

- `ke-hoach-bai.csv` (mở bằng Excel): `thu_tu_uu_tien`, `ma_bai`, `nhom` (số nhóm gốc trong nhom.csv), `tu_khoa_chinh`, `tu_phu` (tối đa 8 từ đầu theo lượt tìm, kèm "(+N từ nữa)"), `so_tu_phu`, `tong_luot_tim`, `y_dinh`, `loai_bai_goi_y`, `diem_uu_tien`, `cach_go_khac_cua_tu_chinh`, `so_nhom_gop`, `ghi_chu`.
- `ke-hoach-bai.md`: luật và 30 bài đầu, đọc ngay được.
- `ke-hoach-chi-tiet.csv`: mỗi nhóm thuộc bài nào, vai trò `chinh`, `phu` hoặc `bo`.

`ghi_chu` nêu: cụm lớn (từ 20 từ phụ trở lên, nên tách bài), nhóm nhiều dạng có dấu cần mắt người, nhãn ý định ngoài danh sách hệ số. Máy KHÔNG viết tiêu đề hay nội dung bài. Nếu người dùng muốn tiêu đề thì trợ lý AI của họ viết ở bước sau, dựa trên bảng này, và nói rõ đó là do AI viết.

Mã thoát 1 khi có dòng có lượt tìm không đọc được (máy làm hết dòng tốt, nêu dòng xấu, dòng `Bước tiếp` là câu hỏi người dùng) hoặc kiểm bảo toàn sai. Khối tóm tắt có dòng `Kiểm bảo toàn`: tổng lượt tìm và số nhóm trong kế hoạch phải bằng đầu vào đã giữ.

Bước kiểm: `kiem/kiem.py --chi P3` (đáp án tính tay cho 15 nhóm, cả hai thứ tự khi đổi luật, và bản 3.600 nhóm kiểm bảo toàn, từ phụ hợp luật, không bỏ sót gom). Phần nhắc thiếu lô và lối đi `--bo-qua` được kiểm ở `--chi P4`.

## P4. Đường không cần API (Mac và Windows)

Khi nào dùng: người dùng không có Google Ads API, hoặc dùng Windows, hoặc không muốn đưa khoá. Người dùng tự đăng nhập Keyword Planner của họ và tự bấm; skill KHÔNG lái trình duyệt, KHÔNG đăng nhập hộ, KHÔNG mở Keyword Planner. Skill làm hai đầu việc: chia lô trước, nhận và gộp sau.

Bước 1, chia lô:

```
python3 -B "<skill>/scripts/lo_thu_cong.py" chia "<tu-khoa.txt>" --ra-thu-muc "<thư mục làm việc>/luot-tim-thu-cong" [--lo 1000]
```

Ra: `lo/lo-001.txt`, `lo/lo-001.csv`... (mỗi lô tối đa `--lo` từ, mặc định 1.000, không từ nào ở hai lô), `HUONG-DAN-TUNG-LO.md` (các bước bấm), thư mục `nhan/` để bỏ tệp tải về, `tien-do-thu-cong.json`. Đưa người dùng đọc `HUONG-DAN-TUNG-LO.md` và đợi họ làm xong từng lô. Tóm tắt cho họ: mở Trình lập kế hoạch từ khoá, chọn "Nhận số liệu về lượt tìm kiếm và dự báo", dán nội dung `lo-001.txt` (hoặc tải lên `lo-001.csv`), đặt Việt Nam và tiếng Việt, bấm tải xuống chọn CSV, chép tệp vào thư mục `nhan/`. Không cần đổi tên tệp. Chỉ bỏ vào `nhan/` các tệp của lần làm này (đừng trỏ `--tep-vao` vào thư mục Tải xuống chung, còn tệp việc khác sẽ lẫn vào và bị báo là tệp lạ). Tên nút có thể khác theo giao diện của Google; nếu khác thì họ tìm nút Tải xuống và chọn CSV.

Bước 2, khi người dùng nói đã bỏ tệp tải về vào `nhan/`:

```
python3 -B "<skill>/scripts/lo_thu_cong.py" nhan --ra-thu-muc "<thư mục làm việc>/luot-tim-thu-cong" [--tep-vao "<thư mục hoặc tệp khác>"] [--bo-qua "<tên tệp>"] [--cot-tu "<tên cột>" --cot-luot "<tên cột>"] [--cho-phep-thieu]
```

Máy làm: đọc mọi tệp `.csv`, `.tsv`, `.txt` trong `nhan/` (hoặc nơi `--tep-vao` chỉ); nhận mã hoá (UTF-16, UTF-8 có hoặc không BOM), dấu phân cách (TAB, phẩy, chấm phẩy), dòng rác ở đầu tệp, tiêu đề tiếng Anh (`Keyword`, `Avg. monthly searches`) hoặc tiếng Việt (`Từ khóa`, `Số lượt tìm kiếm trung bình hàng tháng`); nhận ra tệp của lô nào bằng NỘI DUNG từ khoá nên không cần đổi tên; tệp chép trùng chỉ tính một lần; dòng không thuộc danh sách (ý tưởng Google gợi thêm) ghi riêng ở `ngoai-danh-sach.csv`, không vào tổng. Lô coi là đã nhận khi các tệp phủ ít nhất 30% số từ của lô (Google bỏ từ không có số liệu và gộp biến thể gần giống, nên phủ dưới 100% là bình thường); lô phủ dưới 80% có dòng lưu ý.

Kết quả theo mã thoát:

- **0**: đủ lô, đã ghi `luot-tim.csv`, `nhom.csv`, `chi-tiet.csv`, `tom-tat.json` (cùng dạng như P1) và in khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG`. Nếu có dòng chỉ có khoảng (tài khoản Google Ads không có chi tiêu), khối nêu số dòng, tổng không gồm các dòng đó, và `Bước tiếp` là câu hỏi người dùng.
- **2 hoặc 1 (bị chặn)**: máy KHÔNG ghi kết quả gộp và in một bản `TỔNG HỢP VẤN ĐỀ` nêu ĐỦ mọi vấn đề trong cùng một lần dừng: tệp không nhận ra (tên và cột đã thấy; tệp Excel `.xlsx` chưa đọc được, nhờ họ tải lại dạng CSV), lô còn thiếu (số từ, tệp lô), tệp trùng, xung đột số, dòng ngoài danh sách. Hỏi người dùng ĐÚNG MỘT LẦN, gộp mọi câu, rồi chạy lệnh ứng với câu trả lời (máy in sẵn các lệnh, bản đầy đủ đường dẫn):
  - Tệp lạ KHÔNG phải tệp lượt tìm: chạy lại kèm `--bo-qua "<tên tệp>"` (đúng tên tệp, dùng nhiều lần được). Máy bỏ qua đúng tệp đó, không đọc, không xoá, không dời; người dùng KHÔNG phải tự dời tệp. CHỈ chạy sau khi người dùng xác nhận tệp đó không phải tệp lượt tìm. Trợ lý không tự xoá, dời hay sửa tệp của họ.
  - Tệp lạ ĐÚNG là tệp lượt tìm nhưng đặt tên cột khác: chạy lại kèm `--cot-tu` và `--cot-luot` đúng nguyên văn tên cột trong tệp.
  - Lô thiếu: nhắc họ làm nốt theo hướng dẫn rồi chạy lại. Chỉ khi người dùng nói rõ không cần các lô đó mới thêm `--cho-phep-thieu`.
- Khi đã dùng `--cho-phep-thieu`, khối tóm tắt nêu đủ: `Danh sách: N từ; đã có lượt tìm: M từ (x/y lô); CÒN THIẾU: K từ ở lô ... (tệp lô)`, và `tom-tat.json` ghi `so_tu_danh_sach`, `so_tu_thieu`, `lo_thieu`. Khi báo người dùng phải nêu cả phần còn thiếu. `ke_hoach_bai.py` chạy trên kết quả đó tự nhắc "kế hoạch này còn thiếu K từ của lô ... chưa có lượt tìm" (cả trong khối in lẫn `ke-hoach-bai.md`): nhắc lại cho người dùng, đừng bỏ.

Bước kiểm: `kiem/kiem.py --chi P4`: 5.000 từ khoá giả chia 5 lô, tệp trả về giả dạng xuất của Keyword Planner (tiếng Anh UTF-16, tiếng Việt UTF-16, tiếng Việt UTF-8 có BOM, tiếng Anh UTF-8 có số ngăn nghìn trong nháy kép), thiếu lô, tệp lạ, tệp trùng, cột đặt tên lạ, dòng chỉ có khoảng; so từng nhóm với đáp án. Tệp thử dựng theo dạng đã mô tả trong tài liệu skill, chưa đối chiếu với tệp tải thật.

## Ví dụ câu gõ với trợ lý

- "Lấy lượt tìm của 5.000 từ khoá này bằng API của tôi, bị đứt thì chạy tiếp."
- "Tôi dùng Windows, không có API: chia danh sách này thành lô để tôi tải CSV."
- "Tôi đã tải xong các tệp CSV vào thư mục nhan, gộp lại giúp tôi."
- "Từ nhóm đã gộp này, lập kế hoạch bài và xếp thứ tự nên viết trước."

## Giới hạn

- "Tổng các số khác nhau" là quy ước hợp lý, không tuyệt đối: hai cách gõ khác nhau có thể trùng số ngẫu nhiên nên bị tính một lần, làm tổng hơi thấp.
- Số của Keyword Planner là ước lượng của Google, thường làm tròn.
- Tài khoản không chi tiêu chỉ nhận khoảng làm tròn (1K - 10K): các dòng đó không cộng vào tổng.
- Quy tắc ý định đơn giản, theo từ; cụm mơ hồ rơi vào `khac`. Soát các nhóm lớn bằng mắt.
- Gộp theo bỏ dấu: phần lớn nhóm nhiều cách viết có dấu là gõ sai dấu cùng một từ (gỗ/gổ), chỉ đôi khi là hai từ khác nghĩa bị gộp (kệ/kế); cột `nhieu_dang_co_dau` đánh dấu để xem lại.
- Kế hoạch bài: gom từ phụ chỉ theo cụm từ nằm trong nhau và cùng ý định; không hiểu nghĩa. Hệ số ý định là quy ước để xếp thứ tự, không phải dự báo lượng truy cập hay doanh thu. Từ khoá chính và từ phụ là gợi ý, người viết quyết định.
- Máy không viết tiêu đề hay nội dung bài.

## Lưu ý

- Cần tài khoản Google Ads có chi tiêu để có số cụ thể. Khoá, token, `google-ads.yaml`, mã tài khoản là thông tin riêng: không đăng lên mạng, không để trong thư mục skill. Lệnh che dãy số dài và mọi giá trị khoá khi in lỗi.
- Skill chạy ngoại tuyến, trừ chính các lệnh gọi Google Ads API của P1. Không gọi mạng nào khác.
- Đã thử bằng bộ kiểm `kiem/kiem.py` trên Mac (Python 3.13) và Windows 10 (Python 3.14, không màn hình): mọi mã đạt trên cả hai. Bộ kiểm dùng máy chủ API giả chạy trên chính máy, dữ liệu giả có đáp án biết trước, và chèn lỗi vào bản chép để chắc phép kiểm bắt được lỗi.
- Đã đo ở cỡ 5.000 từ khoá (không đo cỡ khác): chạy P1 và P4 trọn gói, gộp 3.600 nhóm, mất khoảng 1 đến 2 giây và dưới 80 MB bộ nhớ đỉnh trên cả hai máy (Mac khoảng 62 đến 69 MB, Windows khoảng 43 MB); lập kế hoạch bài từ 3.600 nhóm dưới 1 giây. Đó là máy chủ giả trên chính máy, không có độ trễ mạng; thời gian thật phụ thuộc Google và thời gian nghỉ giữa lô (mặc định 1 giây).
- **Chưa thử với Google Ads API thật.** Địa chỉ, tên trường, header của P1 viết theo tài liệu REST của Google Ads API (đọc ngày 16/11/2026, phiên bản v26); chưa gọi thật vì cần developer token và tài khoản có chi tiêu. Nếu Google đổi phiên bản hoặc tên trường, lệnh báo lỗi rõ và không sửa dữ liệu nào.
- **Chưa thử với tệp tải thật và giao diện Keyword Planner thật.** Tệp thử dựng theo dạng đã mô tả (UTF-16, TAB, hai dòng rác ở đầu, tiêu đề tiếng Anh; tiêu đề tiếng Việt viết theo cách dịch tên cột tiếng Anh, chưa đối chiếu với tệp thật). Tên cột khác thì lệnh dừng và nêu cột, chỉ bằng `--cot-tu`, `--cot-luot`. Các bước bấm trong `HUONG-DAN-TUNG-LO.md` lấy từ tài liệu của skill, chưa thử trên giao diện thật; giao diện Google đổi thường xuyên.
- Phần lái Chrome bằng Apple Event (`tham-khao/lai-chrome-keyword-planner-chi-mac.md`) nằm riêng, không dùng trong quy trình chính: chỉ Mac, chưa thử thật, có thể trái điều khoản dịch vụ của Google, không chạy hàng loạt dày đặc. Đường P4 không dùng nó.
- Lệnh `y-tuong` và `do` của `kwp_api.py` cần `pip install google-ads` và chưa thử thật với API; P1 không cần thư viện đó.
