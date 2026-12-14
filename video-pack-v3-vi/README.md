# Bộ skill dựng video v3 (Antigravity và Claude Code)

> **English:** This is the Vietnamese edition of video skill pack v3 (version 9) for Antigravity, Claude Code and Codex: ten skills that make 4 kinds of video (running clips, interior videos with a voice-over, with a virtual host, and an automated virtual host) in vertical 9:16 and horizontal 16:9, with scripts doing the heavy work to save free-plan quota. The skills' instructions and prompts are in Vietnamese; the English edition is in [`../video-pack-v3-en/`](../video-pack-v3-en/). Vietnamese text follows below.

Bộ skill này giúp người mới làm **4 loại video**, mỗi loại ra cả **khổ dọc 9:16** và **khổ ngang 16:9**:

1. Clip chạy bộ: thẻ chữ vàng + nhạc trên cảnh chạy.
2. Video nội thất có giọng đọc: cảnh sản phẩm + lời + phụ đề.
3. Nội thất có người dẫn ảo: như loại 2, thêm 3 đoạn ngắn người dẫn làm trên Google Flow.
4. Người dẫn ảo tự động: một câu chủ đề, máy làm hết (dừng một lần để bạn tạo clip trên Flow).

Cách làm để **tiết kiệm hạn mức** của gói miễn phí: **script làm phần nặng** (cắt, ghép, vẽ chữ, trộn nhạc, đo âm lượng -14 LUFS), AI chỉ nhìn vài tấm lưới ảnh thưa và điền một tệp kế hoạch nhỏ. Chạy được trên Mac và Windows. Dùng với Antigravity, Claude Code hoặc Codex.

## Cài đặt: dán đúng MỘT dòng (bản 9)

Không cần cài Python hay ffmpeg trước, không cần mật khẩu máy. Dòng lệnh tự lấy mọi thứ vào **một thư mục riêng `~/.edit-ai`** (Windows: `C:\Users\<tên bạn>\.edit-ai`), không đụng Python hay ffmpeg sẵn có của máy, không sửa tệp cấu hình nào. Mặc định chỉ cài skill cho **Antigravity**.

**Mac**: mở ứng dụng **Terminal** (bấm Command + Space, gõ Terminal, Enter), dán dòng này rồi bấm Enter:
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos-vi.sh | bash
```
**Windows**: bấm phím Windows, gõ **PowerShell**, mở nó (không cần "Run as administrator"), dán dòng này rồi bấm Enter:
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos-vi.ps1 | iex
```

Nên đọc dòng lệnh trước khi chạy (mở đúng link đó trong trình duyệt là thấy toàn bộ script). Nó làm 6 chặng và in từng chặng bằng tiếng Việt:
1. Tải bộ skill (zip này), kiểm mã sha256.
2. Tải **uv** (công cụ lấy Python của Astral, bản 0.13.8, từ trang phát hành chính thức trên GitHub), kiểm sha256.
3. uv lấy **Python 3.12 riêng** (bản dựng chính thức python-build-standalone, uv tự kiểm mã) + môi trường riêng + **Pillow**.
4. Tải **ffmpeg + ffprobe 9.1** bản tĩnh, kiểm sha256: Mac từ [ffmpeg.martin-riedl.de](https://ffmpeg.martin-riedl.de) (chip Apple và chip Intel, bản đã ký); Windows bản "essentials" của [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) (bản lưu trên GitHub GyanD/codexffmpeg). Cả hai đều là nguồn được trang ffmpeg.org giới thiệu hoặc dẫn tới. Mã sha256 ghi sẵn trong script, tải về sai một byte là dừng.
5. Kiểm lần cuối (chạy thử ffmpeg, Python).
6. Chép 10 skill cho Antigravity, rồi in **CÀI XONG**, danh sách skill và câu "Thoát Antigravity (Command + Q) rồi mở lại".

**Đo thật 02/12/2026** (mạng cáp quang nhà, máy sạch giả lập): Mac chip Apple khoảng 15-20 giây, tải khoảng 100 MB, chiếm khoảng 270 MB ổ; nhánh Mac chip Intel khoảng 45 giây, tải khoảng 110 MB; Windows 10 64-bit khoảng 35 giây, tải khoảng 155 MB (ffmpeg Windows nặng hơn), chiếm khoảng 350 MB ổ. Mạng chậm thì lâu hơn theo tỉ lệ (ví dụ mạng 10 Mbps: khoảng 2-3 phút).

**Chạy lại an toàn**: dán lại đúng dòng đó bất cứ lúc nào (cài lại, sửa lỗi, mạng rớt giữa chừng). Thứ đã có không tải lại; skill đã đúng bản này thì giữ nguyên. **Không bao giờ đè skill cùng tên khác bản**: gặp thì dừng, không chép gì, in danh sách và dòng lệnh để thay nếu bạn muốn (khi thay, bản cũ được cất ở `~/.edit-ai/sao-luu-skill/`) (Mac: `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos-vi.sh | EDIT_AI_THAY=1 bash`; Windows: `$env:EDIT_AI_THAY="1"; irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos-vi.ps1 | iex`).

Cài cho trợ lý khác: Mac thêm `EDIT_AI_CHI=claude` (hoặc `codex`, `antigravity,claude`) ngay trước chữ `bash`; Windows chạy `$env:EDIT_AI_CHI="claude"` trước dòng `irm`.

**Gỡ**: xoá thư mục `~/.edit-ai` và các thư mục skill in ra lúc cài (`~/.gemini/config/skills/<tên skill>`...).

Cài xong, **thoát hẳn Antigravity rồi mở lại**, nói với AI: "Dùng skill edit-videos-with-antigravity-vi để giúp tôi bắt đầu".

### Cách thủ công (khi không muốn dùng dòng lệnh trên)

Máy phải có sẵn Python 3.10 trở lên và ffmpeg (bạn tự cài). Mac có sẵn `python3` bản 3.9 là quá cũ.

Mac:
```
cd ~/Downloads && curl -fsSLO https://github.com/qminhhp/minhdigital-skills/releases/download/edit-videos-with-antigravity-vi-v9/edit-videos-with-antigravity-vi-v9.zip && unzip -oq edit-videos-with-antigravity-vi-v9.zip && python3 edit-videos-with-antigravity-vi/cai-dat.py --chi antigravity
```
Windows (PowerShell):
```
cd $HOME\Downloads; iwr https://github.com/qminhhp/minhdigital-skills/releases/download/edit-videos-with-antigravity-vi-v9/edit-videos-with-antigravity-vi-v9.zip -OutFile edit-videos-with-antigravity-vi-v9.zip; Expand-Archive -Force edit-videos-with-antigravity-vi-v9.zip .; py -3 edit-videos-with-antigravity-vi\cai-dat.py --chi antigravity
```
Bỏ `--chi antigravity` để cài cho mọi trợ lý tìm thấy (Antigravity, Claude Code, Codex); `--chi claude` hoặc `--chi codex` để chọn một. Gặp skill cùng tên khác bản thì bộ cài dừng và hỏi: thay (`--thay`), chỉ cài cho một trợ lý (`--chi ...`), hay chép sang thư mục khác (`--dich THƯ-MỤC`). Tuỳ chọn khác: `--nha THƯ-MỤC` (nơi đặt môi trường Python riêng và font, mặc định `~/.edit-ai`; đổi thì đặt biến `EDIT_AI_HOME` cho khớp), `--chi-chep`, `--chi-kiem`, `--cai-ffmpeg` (Windows: tải ffmpeg riêng cho tài khoản của bạn).

## Máy cần có
- Cài bằng dòng lệnh một dòng: chỉ cần mạng, khoảng 1,5 GB ổ trống (Mac) hoặc 2 GB (Windows), macOS 11 trở lên hoặc Windows 10/11 64-bit.
- Script trong skill tự dùng Python riêng (`~/.edit-ai/venv`) và ffmpeg riêng (`~/.edit-ai/bin`) trước, rồi mới tới bản có sẵn trên máy.
- Mặt người trong cảnh được máy tránh chữ nếu cài thêm OpenCV (tuỳ chọn): Mac `~/.edit-ai/venv/bin/python -m pip install opencv-python-headless`; Windows `~\.edit-ai\venv\Scripts\python.exe -m pip install opencv-python-headless`. Không có thì chữ đặt ở vị trí cố định.

## Các skill trong bộ

| Skill | Việc |
|---|---|
| `edit-videos-with-antigravity-vi` | Điểm bắt đầu: hỏi bạn muốn loại nào, đưa đường đi từng bước |
| `manage-source-vi` | Quét clip/ảnh, đặt tên trung tính (bản sao), lập sổ, bản xem nhẹ |
| `analyse-source-vi` | Script loại đoạn tối/rung/trùng, lưới ảnh thưa; AI chỉ điền mô tả |
| `text-cards-vi` | Loại 1: thẻ chữ + nhạc, chủ đề bất kỳ |
| `voiceover-vi` | Loại 2: giọng đọc + cảnh theo câu + phụ đề |
| `virtual-host-vi` | Loại 3: câu lệnh Flow + ghép người dẫn 2 / 1,5 / 2 giây |
| `auto-host-vi` | Loại 4: từ một câu chủ đề; chế độ 0 đồng ảnh chuyển động |
| `check-text-vi` | Soát chữ và luật nội dung |
| `check-video-vi` | Soát bằng số đo của máy + lưới ảnh |
| `fix-video-vi` | Sửa đúng thẻ lỗi, một vòng, ghi luật của bạn |

Luồng chung: quản lý clip → đọc clip tiết kiệm → một skill dựng → soát video → (chưa đạt thì) sửa một vòng. **Mỗi bước một cuộc trò chuyện mới**: trạng thái nằm trong tệp của dự án nên không mất gì, và hạn mức tốn ít hơn.

## Thư mục dự án

```
<dự-án>/
  clip-goc/        clip, ảnh của bạn (file thật, không phải đường dẫn tắt)
  source/          bản sao tên chuẩn clip-01, clip-02... (bản gốc không bị đụng)
  xem-nhe/         bản xem nhẹ
  phan-tich/       số đo, mô tả, lưới ảnh
  nhac/            nhạc bạn có quyền dùng (bộ skill không kèm nhạc)
  giong/           giọng đọc cau-01.wav... (hoặc bản thu của bạn)
  kol/             clip người dẫn tạo trên Flow, câu lệnh Flow, ảnh kiểm
  ke-hoach/        tệp kế hoạch JSON
  xuat/            video thành phẩm (-9x16.mp4 và -16x9.mp4)
  soat/            kết quả soát
  luat-cua-toi.md  luật của bạn, ghi theo ngày
```

## Nói thật về giới hạn

- **Antigravity bản miễn phí có hạn mức theo tuần**, Google không công bố con số, và hạn mức tính theo lượng việc AI làm. Bộ skill được thiết kế để AI làm ít (xem phần trên) nhưng **chưa có số đo cho gói miễn phí**: các lần thử chạy trên gói Google AI Pro.
- **Clip người dẫn (loại 3, 4) làm bằng Google Flow, bạn tự bấm.** Bản miễn phí khoảng 50 credit/ngày (khoảng 5 clip), ở Việt Nam clip có hình mờ nhỏ (cả gói Pro; trợ giúp Flow chỉ ghi gói Ultra 20x là không bị gắn). Không cho phần mềm hay AI tự bấm Flow thay bạn. Có chế độ 0 đồng dùng ảnh chuyển động (không phải người nói thật).
- **Giọng đọc** (theo thứ tự gợi ý): (1) **tự thu** bằng điện thoại, thật nhất; (2) **Google Colab**: giọng của chính bạn tạo bằng OmniVoice trên máy GPU T4 miễn phí của Google, dễ nhất cho người mới (đăng nhập Gmail một lần bằng link + mã; đo 03/12: 7 câu mất khoảng 7 phút, phần lớn là chờ Google cấp máy GPU, tạo giọng chỉ 15 giây; giọng mẫu và lời được gửi lên máy ảo Colab của tài khoản bạn; GPU miễn phí có giới hạn theo ngày Google không công bố; mỗi tài khoản một phiên một lúc, không tạo thêm tài khoản để lách); (3) **có sẵn**: các file `cau-01.wav`... bạn đã có (ví dụ làm bằng sổ tay Colab trên trình duyệt), máy chỉ kiểm và chỉnh mức to; (4) **OmniVoice trên máy**: miễn phí, không gửi dữ liệu đi đâu, lần đầu tải khoảng 7 GB, máy chỉ có CPU thì chậm; (5) **Gemini** trong Google AI Studio, chỉ miễn phí khi dự án của khoá KHÔNG gắn tài khoản thanh toán (gắn là bị tính tiền từ lần đầu), khoảng 10 lượt mỗi ngày mỗi model, Google có thể dùng chữ bạn gửi để cải thiện sản phẩm, đừng đưa nội dung riêng tư.
- **Hỏi quyền**: Antigravity sẽ hiện hộp xin quyền khi chạy lệnh. Bấm "Allow this time". Bộ skill không bảo bạn tắt hỏi quyền và không dùng cờ bỏ qua quyền.
- Bộ skill không kèm nhạc và không kèm clip. Chỉ dùng clip, ảnh, nhạc bạn có quyền dùng.
- Dữ liệu giá và giới hạn của Google đọc ngày 30/11/2026, có thể đổi.

## Thay đổi

**Bản 9 (14/12/2026): mọi link tải và cài đều trỏ GitHub.**
- Câu lệnh cài, file zip và bộ cài ứng dụng giọng (`voice-setup/`) lấy từ github.com/qminhhp/minhdigital-skills, để trình duyệt, phần mềm diệt virus hay AI không phải tin một tên miền lạ. Bản thân các skill không đổi.

**Bản 8 (04/12/2026): không lấy nhầm giọng giữa các video, câu lệnh Flow sạch chữ hơn.**
- **Giọng đúng video**: làm video thứ hai trong cùng dự án với lời khác, trước đây máy giữ `cau-01.wav`... của video trước và dựng ra nhầm giọng. Nay câu nào lời đổi thì file cũ được cất sang `giong/cu-<giờ>/` (không xoá) rồi tạo lại; mỗi câu còn một bản theo lời trong `giong/theo-loi/` để dựng lại video cũ vẫn đúng giọng; thiếu giọng đúng thì máy dừng và báo, không dựng nhầm.
- **Câu lệnh Flow** không còn chữ "9:16" (Flow từng vẽ chữ này lên đỉnh khung hình); khổ hình chọn trong Flow như cũ.
- **Hình mờ Flow** nói rõ: ở Việt Nam cả gói Pro vẫn có hình mờ nhỏ, trợ giúp Flow chỉ ghi gói Ultra 20x là không bị gắn.
- **Người dẫn tự động (loại 4)**: ghi `"bo"` (bộ clip sản phẩm) là máy tự chèn cảnh của bộ đó cứ ba câu một lần; chế độ ảnh tĩnh chỉ dùng ảnh nhân vật mới nhất trong `kol/`, bỏ ảnh kiểm (trước đây lẫn cả tấm lưới kiểm và ảnh nhân vật của video khác).

**Bản 7 (03/12/2026): người dẫn ảo khép miệng chắc hơn, đăng nhập Colab gọn hơn.**
- Câu lệnh Flow cho người dẫn ảo (loại 3, 4) nói rõ hơn: cô ấy im lặng suốt clip, môi khép nhẹ với nụ cười, không nói và không mở miệng (bản cũ đôi khi ra clip người dẫn mấp máy môi).
- Đăng nhập Colab không còn ngồi chờ gõ mã trong cửa sổ lệnh của AI (trước đây trong Antigravity lệnh treo, mã dán vào chat bị xếp hàng). AI chạy lệnh đăng nhập thì chỉ in link; bạn dán mã vào chat. Muốn tự gõ mã ngay trong Terminal/PowerShell thì thêm `--hoi-ma`.

**Bản 6 (02/12/2026): cài bằng đúng một dòng, thêm giọng trên Google Colab.**
- **Một dòng lệnh** (Mac Terminal hoặc Windows PowerShell) tự lấy Python 3.12 riêng, ffmpeg riêng (kiểm sha256) và Pillow vào `~/.edit-ai`, không cần quyền quản trị, không đụng Python/ffmpeg của máy, không sửa tệp cấu hình. Chạy lại bao nhiêu lần cũng an toàn: không tải lại thứ đã có, skill cùng bản thì giữ nguyên, skill cùng tên khác bản thì dừng và hỏi.
- Mọi script dùng ffmpeg/ffprobe trong `~/.edit-ai/bin` trước, rồi mới tới bản trên máy. Skill chạy script bằng Python riêng `~/.edit-ai/venv` (Mac có sẵn Python 3.9, quá cũ).
- **Giọng trên Google Colab** (`--che-do colab`): OmniVoice chạy trên GPU T4 miễn phí bằng công cụ dòng lệnh Colab chính chủ của Google; AI đưa link đăng nhập, bạn dán mã vào chat; máy ảo tự tắt khi xong hoặc khi lỗi.
- **Giọng có sẵn** (`--che-do co-san`): dùng thẳng các file `cau-01.wav`... đã có trong `giong/` (ví dụ làm bằng sổ tay Colab), không tạo giọng mới.

**Bản 5 (01/12/2026): sửa ba lỗi lặp lại thấy trong các lần chạy thật, máy soát cũng bắt được ba lỗi này.**
- **Dấu `*` thừa trên chữ in lên hình** (ví dụ "RUN SLOWLY*,"): nguyên nhân là dấu đóng `*` đứng sát dấu câu (`*slowly*,`) bị máy vẽ chữ coi là một phần của từ. Nay chữ được tách bằng bộ đọc ký hiệu riêng, mọi markdown AI hay để lọt vào (`**đậm**`, `_nghiêng_`, `` `mã` ``, `#`, gạch đầu dòng, dấu `*` lẻ) được làm sạch ở mọi chữ in và lời đọc; kế hoạch có ký hiệu thừa thì máy báo CHÚ Ý. Soát video thêm mục **C5**: kiểm chữ máy THẬT SỰ vẽ lên hình (video dựng bằng bản cũ thì kiểm bằng luật vẽ cũ và báo lỗi).
- **Clip lạc chủ đề** (clip chạy bộ lọt vào video sofa vì chung thư mục `source/`): clip có **bộ** (tiền tố tên hoặc thư mục con của `clip-goc/`, cột `bo` trong sổ), mỗi video khai `"bo"` trong kế hoạch, máy từ chối clip ngoài bộ (cho phép bằng `"cho-phep-ngoai-bo": true`). Lệnh `draft` có `--bo` và không tự trộn nhiều bộ. Soát video mục **C7**.
- **Cảnh lặp** (cùng đoạn clip dùng hai lần, kể cả cách nhau chưa tới 2 giây trong clip gốc: quay chậm trông y hệt): kiểm kế hoạch và `draft` giữ cách tối thiểu 2 giây giữa hai lần dùng một clip; hết đoạn chưa dùng thì báo lỗi thay vì lặp ngầm (cho phép bằng `"cho-phep-lap": true`). Soát video mục **C8** (theo dữ liệu cảnh) và **C9** (so hình thật, bắt cả trường hợp hai file khác tên chứa cùng cảnh).
- **Chữ trắng đè nền trắng khó đọc**: máy đo độ sáng phía sau từng đoạn chữ, nền sáng thì tự vẽ dải nền tối bo góc sau chữ. Soát video mục **C6** đo tương phản (từ 3:1) trên video thành phẩm.
- Soát video nay có 18 mục (trước đây 13).

## Luật nội dung của video mẫu
Không tên công ty, khách, nhân viên; không logo. Video nội thất: không nói giá, %, "miễn phí", trả góp, phong thuỷ, đồ thờ (bật bằng `"luat": ["noi-that"]`). Người dẫn ảo: không chỉ tay vào máy quay, mặc kín, không chữ "AI" trên hình. Bạn có thể thêm luật riêng vào `luat-noi-dung.txt`.

## Bài hướng dẫn
- [Edit video miễn phí bằng Antigravity](https://minhdigital.com/posts/edit-video-mien-phi-bang-antigravity/) ([English](https://minhdigital.com/en/posts/edit-videos-free-antigravity/))
- [Dựng video bằng AI cho người mới hoàn toàn](https://minhdigital.com/posts/dung-video-bang-ai-cho-nguoi-moi/) ([English](https://minhdigital.com/en/posts/edit-videos-with-ai-for-complete-beginners/))

## Giấy phép
Xem `GIAY-PHEP.txt`: dùng thoải mái, không được bán lại. Font Be Vietnam Pro theo giấy phép OFL (`font/OFL.txt`).
