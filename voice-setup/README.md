# voice-setup

Installer for the free "Tao giong" (voice maker) app used by the `voiceover`, `virtual-host` and `auto-host` skills of the video pack. It installs the OmniVoice engine into `~/TaoGiong` (Windows: `%USERPROFILE%\TaoGiong`), no admin rights.

Mac (Apple chip):

```bash
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/voice-setup/cai-v3.sh -o /tmp/cai-tao-giong.sh && bash /tmp/cai-tao-giong.sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/voice-setup/cai-win-v3b.ps1 -OutFile "$env:TEMP\cai-tao-giong.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$env:TEMP\cai-tao-giong.ps1"
```

Download is about 7 GB and needs about 15 GB free disk. Read the script before you run it.

Tiếng Việt: cài ứng dụng "Tạo giọng" (miễn phí, chạy trên máy). Dán một trong hai dòng ở trên (Mac chip Apple hoặc Windows PowerShell), dung lượng tải khoảng 7 GB, cần khoảng 15 GB ổ trống. Nên đọc script trước khi chạy.
