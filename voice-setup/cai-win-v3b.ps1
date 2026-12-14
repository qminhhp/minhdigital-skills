# Cài ứng dụng "Tạo giọng" trên Windows 10/11 (64-bit). Miễn phí. Không cần quyền quản trị.
# Cách dùng: dán dòng lệnh trong bài hướng dẫn vào PowerShell rồi bấm Enter.
# Cài vào thư mục %USERPROFILE%\TaoGiong và đặt biểu tượng "Tạo giọng" lên màn hình nền.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Nguon = if ($env:TAO_GIONG_URL) { $env:TAO_GIONG_URL } else { "https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/voice-setup" }
$AppFile = "tao_giong-v3.py"
$Nha = Join-Path $env:USERPROFILE "TaoGiong"

Write-Host ""
Write-Host "=== Cài ứng dụng Tạo giọng ==="
Write-Host ""
if (-not [Environment]::Is64BitOperatingSystem) {
  Write-Host "Máy này là Windows 32-bit. Ứng dụng cần Windows 64-bit, nên dừng ở đây."
  exit 1
}

Write-Host "[1/4] Kiểm công cụ cài đặt..."
$UvDir = Join-Path $env:USERPROFILE ".local\bin"
$env:Path = "$UvDir;$env:Path"
if (-not (Test-Path (Join-Path $UvDir "uv.exe"))) {
  Write-Host "      Chưa có, đang tải công cụ cài đặt uv (khoảng 20 MB)..."
  $env:UV_NO_MODIFY_PATH = "1"
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" | Out-Null
}
if (-not (Test-Path (Join-Path $UvDir "uv.exe"))) {
  Write-Host "Không cài được công cụ uv. Kiểm tra mạng rồi chạy lại dòng lệnh."
  exit 1
}
Write-Host "      Xong."

Write-Host "[2/4] Tải ứng dụng..."
New-Item -ItemType Directory -Force -Path $Nha | Out-Null
Invoke-WebRequest -UseBasicParsing "$Nguon/$AppFile" -OutFile (Join-Path $Nha "tao_giong.py")
Write-Host "      Xong."

Write-Host "[3/4] Cài bộ máy giọng (khoảng 1 GB, mất vài phút tuỳ mạng)..."
$Py = Join-Path $Nha ".venv\Scripts\python.exe"
uv venv --quiet --allow-existing --python 3.12 (Join-Path $Nha ".venv")
if ($LASTEXITCODE -ne 0) { Write-Host "Không tạo được môi trường Python. Kiểm tra mạng rồi chạy lại dòng lệnh."; exit 1 }
uv pip install --quiet --python $Py `
  "omnivoice==0.2.1" "torch==2.14.0" "torchaudio==2.11.0" "transformers==5.16.1" `
  "gradio==6.26.0" "librosa==1.0.0" "imageio-ffmpeg==0.6.0"
if ($LASTEXITCODE -ne 0) { Write-Host "Cài bộ máy giọng chưa xong. Kiểm tra mạng rồi chạy lại dòng lệnh."; exit 1 }
Write-Host "      Xong."

Write-Host "[4/4] Đặt biểu tượng lên màn hình nền..."
$Desk = [Environment]::GetFolderPath("Desktop")
$W = New-Object -ComObject WScript.Shell
# WScript.Shell không lưu được tên có dấu tiếng Việt: lưu tên không dấu rồi đổi tên
$Tam = Join-Path $Desk "TaoGiong-tam.lnk"
$Dich = Join-Path $Desk "Tạo giọng.lnk"
$L = $W.CreateShortcut($Tam)
$L.TargetPath = $Py
$L.Arguments = '"' + (Join-Path $Nha "tao_giong.py") + '"'
$L.WorkingDirectory = $Nha
$L.Description = "Mở ứng dụng Tạo giọng"
$L.Save()
if (Test-Path -LiteralPath $Dich) { Remove-Item -LiteralPath $Dich -Force }
Rename-Item -LiteralPath $Tam -NewName "Tạo giọng.lnk"
Write-Host "      Xong."
Write-Host ""
Write-Host "=== Cài xong ==="
Write-Host "Bấm đúp biểu tượng ""Tạo giọng"" trên màn hình nền để mở ứng dụng."
Write-Host ""
