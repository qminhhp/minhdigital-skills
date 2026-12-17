# Video styles made with code: named styles for AI assistants, project-level install (Vietnamese edition)
# One-line installer for Windows (PowerShell). Read it before you run it:
#   mkdir video-styles; cd video-styles; irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.ps1 -OutFile install-styles.ps1   (download, READ it, then run: powershell -ExecutionPolicy Bypass -File .\install-styles.ps1)
# What it does (NO admin rights, does NOT touch the computer's Python/ffmpeg, does NOT change PATH or any profile, does NOT write to ~/.gemini ~/.claude ~/.codex):
#   Run it INSIDE your project folder (make a folder of its own, e.g. video-3d, and cd into it). Everything stays in that folder:
#   1. download the skill (zip), check sha256                      -> <project>\.video-3d\goi\
#   2. download uv 0.13.8 (astral.sh, GitHub), check sha256      -> <project>\.video-3d\bin\uv.exe
#   3. uv fetches a private Python 3.12 + venv + Pillow, numpy, Playwright -> <project>\.video-3d\python, \venv
#   4. download ffmpeg + ffprobe 9.1 (gyan.dev build on GitHub GyanD/codexffmpeg), check sha256 -> <project>\.video-3d\bin
#   5. browser: Edge or Chrome is used if present; otherwise Playwright's own Chromium -> <project>\.video-3d\browsers
#   6. run install.py with the private Python: copy the skill into <project>\.agents\skills and write AGENTS.md (never overwrites a different same-named skill or an existing AGENTS.md)
# Options (set before the command):  $env:VIDEO_3D_THAY="1" (replace a same-named skill)
#   $env:VIDEO_3D_DU_AN="<folder>" (project, default: the current folder)   $env:VIDEO_3D_HOME="<folder>" (instead of <project>\.video-3d)
# Uninstall: delete the .video-3d folder and .agents\skills\video-styles-vi inside the project.
# Result code: $LASTEXITCODE is 0 (installed), 1 (NOT installed, see the message) or 3 (a different same-named skill was found and kept).
# All non-ASCII text below is written as [char] codes so the script reads the same whatever encoding the web server sends.

function EditAiMain {
$NGON = "vi"
$SLUG = "video-styles-vi"
$PHIEN = "1.0.0"
$ZIP_URL = "https://github.com/qminhhp/minhdigital-skills/releases/download/video-styles-vi-v1.0.0/video-styles-vi-v1.0.0.zip"
$ZIP_SHA = "e90ebffa8021ccf3ff8365e548258668095a6e57ad6db5741db93472266fa7ac"
$URL_PS1 = "https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.ps1"
$UV_VER = "0.13.8"
$UV_SHA = "529e78a9cec6cd7e3e014f7ecd8bda0c113969d4ed0f2efeedb85c30943325b8"
$FF_VER = "9.1"
$FF_URL = "https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip"
$FF_SHA = "b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd"
$FF_DIR = "ffmpeg-9.1-essentials_build"

function M($vi, $en) { if ($NGON -eq "en") { $en } else { $vi } }
function Say($vi, $en) { Write-Host (M $vi $en) }
function Buoc($n, $vi, $en) { Write-Host ""; Write-Host ("[" + $n + "/7] " + (M $vi $en)) -ForegroundColor Cyan }
function Loi($vi, $en) { throw ("EDITAI:" + (M $vi $en)) }

$TAM = $null; $KHOA = $null; $CoKhoa = $false; $ExitRc = 0
try {
$T0 = Get-Date
$script:TaiByte = 0
$PROJ = if ($env:VIDEO_3D_DU_AN) { $env:VIDEO_3D_DU_AN } else { (Get-Location).ProviderPath }
if (-not (Test-Path $PROJ)) { Loi "Th$([char]0x01B0) m$([char]0x1EE5)c d$([char]0x1EF1) $([char]0x00E1)n kh$([char]0x00F4)ng t$([char]0x1ED3)n t$([char]0x1EA1)i." "The project folder does not exist." }
$PROJ = (Resolve-Path $PROJ).ProviderPath.TrimEnd("\\")
if (($PROJ -ieq $env:USERPROFILE.TrimEnd("\\")) -or ($PROJ.Length -le 3)) { Loi "$([char]0x0110)$([char]0x1EEB)ng ch$([char]0x1EA1)y trong th$([char]0x01B0) m$([char]0x1EE5)c ng$([char]0x01B0)$([char]0x1EDD)i d$([char]0x00F9)ng hay $([char]0x1ED5) g$([char]0x1ED1)c. T$([char]0x1EA1)o th$([char]0x01B0) m$([char]0x1EE5)c ri$([char]0x00EA)ng (mkdir video-styles; cd video-styles) r$([char]0x1ED3)i d$([char]0x00E1)n l$([char]0x1EA1)i d$([char]0x00F2)ng l$([char]0x1EC7)nh." "Do not run this in your user folder or a drive root. Make a folder of its own (mkdir video-styles; cd video-styles) and paste the command again." }
$NHA = if ($env:VIDEO_3D_HOME) { $env:VIDEO_3D_HOME } else { Join-Path $PROJ ".video-3d" }
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}
$ProgressPreference = "SilentlyContinue"
$env:PYTHONIOENCODING = "utf-8"
$EncCu = $null; try { $EncCu = [Console]::OutputEncoding; [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}

Say "=== C$([char]0x00E0)i skill video theo phong c$([char]0x00E1)ch ($SLUG, b$([char]0x1EA3)n $PHIEN) v$([char]0x00E0)o d$([char]0x1EF1) $([char]0x00E1)n $PROJ ===" "=== Installing the video styles skill ($SLUG, version $PHIEN) into the project $PROJ ==="
Say "M$([char]0x00F4)i tr$([char]0x01B0)$([char]0x1EDD)ng ri$([char]0x00EA)ng n$([char]0x1EB1)m trong $NHA, skill n$([char]0x1EB1)m trong $PROJ\.agents\skills. Kh$([char]0x00F4)ng c$([char]0x1EA7)n quy$([char]0x1EC1)n qu$([char]0x1EA3)n tr$([char]0x1ECB), kh$([char]0x00F4)ng $([char]0x0111)$([char]0x1EE5)ng Python hay ffmpeg s$([char]0x1EB5)n c$([char]0x00F3) c$([char]0x1EE7)a m$([char]0x00E1)y." "The private runtime goes into $NHA, the skill into $PROJ\.agents\skills. No admin rights, the computer's own Python or ffmpeg are not touched."
if (-not [Environment]::Is64BitOperatingSystem) { Loi "M$([char]0x00E1)y Windows 32-bit kh$([char]0x00F4)ng ch$([char]0x1EA1)y $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c b$([char]0x1ED9) n$([char]0x00E0)y, c$([char]0x1EA7)n Windows 64-bit." "32-bit Windows is not supported, a 64-bit Windows is needed." }
$os = [Environment]::OSVersion.Version
# Windows 11 still reports version 10.0 (build 22000 or higher is Windows 11, and a few preview builds below that are too), so ask the system for its product name first
$osTen = if ($os.Major -eq 10 -and $os.Build -ge 22000) { "11" } elseif ($os.Major -eq 10) { "10" } else { "$($os.Major).$($os.Minor)" }
try { $cap = "" + (Get-CimInstance -ClassName Win32_OperatingSystem -ErrorAction Stop).Caption; if ($cap -match "Windows Server") { $osTen = "Server" } elseif ($cap -match "Windows (\d+)") { $osTen = $Matches[1] } } catch {}
Say "M$([char]0x00E1)y: Windows $osTen (build $($os.Build))" "Computer: Windows $osTen (build $($os.Build))"
try {
  $drive = Get-PSDrive -Name ((Split-Path -Qualifier $env:USERPROFILE).TrimEnd(':'))
  $freeMb = [int]($drive.Free / 1MB)
  if ($freeMb -lt 2000) { Loi "$([char]0x1ED4) $([char]0x0111)$([char]0x0129)a ch$([char]0x1EC9) c$([char]0x00F2)n kho$([char]0x1EA3)ng $freeMb MB tr$([char]0x1ED1)ng, c$([char]0x1EA7)n $([char]0x00ED)t nh$([char]0x1EA5)t 2 GB. D$([char]0x1ECD)n b$([char]0x1EDB)t r$([char]0x1ED3)i ch$([char]0x1EA1)y l$([char]0x1EA1)i." "Only about $freeMb MB free on disk, at least 2 GB is needed. Free some space and run again." }
} catch { if ("$_" -like "EDITAI:*") { throw } }

foreach ($d in @("bin", "tai", "goi")) { New-Item -ItemType Directory -Force -Path (Join-Path $NHA $d) | Out-Null }
$KHOA = Join-Path $NHA "tai\.dang-cai"
if (Test-Path $KHOA) {
  if (((Get-Date) - (Get-Item $KHOA).LastWriteTime).TotalMinutes -lt 30) { Loi "$([char]0x0110)ang c$([char]0x00F3) m$([char]0x1ED9)t l$([char]0x1EA7)n c$([char]0x00E0)i kh$([char]0x00E1)c ch$([char]0x1EA1)y (ho$([char]0x1EB7)c v$([char]0x1EEB)a b$([char]0x1ECB) t$([char]0x1EAF)t ngang d$([char]0x01B0)$([char]0x1EDB)i 30 ph$([char]0x00FA)t). $([char]0x0110)$([char]0x1EE3)i n$([char]0x00F3) xong r$([char]0x1ED3)i ch$([char]0x1EA1)y l$([char]0x1EA1)i." "Another install is running (or was cut off less than 30 minutes ago). Wait for it, then run again." }
  Remove-Item -Recurse -Force $KHOA
}
New-Item -ItemType Directory -Force -Path $KHOA | Out-Null
$CoKhoa = $true
$TAM = Join-Path ([IO.Path]::GetTempPath()) ("video-3d-cai-" + [Guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Force -Path $TAM | Out-Null
$HasCurl = [bool](Get-Command curl.exe -ErrorAction SilentlyContinue)
$HasTar = [bool](Get-Command tar.exe -ErrorAction SilentlyContinue)

function ShaOk($f, $sha) { (Test-Path $f) -and ((Get-FileHash -Algorithm SHA256 -Path $f).Hash.ToLower() -eq $sha) }
function Tai($url, $dst, $sha, $ten) {
  if (ShaOk $dst $sha) { Say "  ${ten}: $([char]0x0111)$([char]0x00E3) c$([char]0x00F3), kh$([char]0x00F4)ng t$([char]0x1EA3)i l$([char]0x1EA1)i." "  ${ten}: already here, not downloaded again."; return }
  Say "  $([char]0x0110)ang t$([char]0x1EA3)i $ten..." "  Downloading $ten..."
  $part = "$dst.part"; $ok = $false
  for ($n = 1; $n -le 3 -and -not $ok; $n++) {
    if ($HasCurl) {
      & curl.exe -fL --progress-bar --connect-timeout 20 --retry 2 --retry-delay 3 --speed-time 60 --speed-limit 2000 -C - -o $part $url
      $rc = $LASTEXITCODE
      if ($rc -eq 33 -or $rc -eq 36 -or $rc -eq 22) { Remove-Item -Force $part -ErrorAction SilentlyContinue }
      $ok = ($rc -eq 0)
    } else {
      try { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $part -TimeoutSec 600; $ok = $true; $rc = 0 } catch { $rc = $_.Exception.Message }
    }
    if (-not $ok) { Say "  (t$([char]0x1EA3)i l$([char]0x1ED7)i: $rc, th$([char]0x1EED) l$([char]0x1EA1)i l$([char]0x1EA7)n $n/3...)" "  (download failed: $rc, retry $n/3...)"; Start-Sleep -Seconds 3 }
  }
  if (-not $ok) { Loi "Kh$([char]0x00F4)ng t$([char]0x1EA3)i $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c $ten (m$([char]0x1EA1)ng ch$([char]0x1EAD)p ch$([char]0x1EDD)n ho$([char]0x1EB7)c m$([char]0x1EA5)t m$([char]0x1EA1)ng)." "Could not download $ten (internet unstable or offline)." }
  if (-not (ShaOk $part $sha)) { Remove-Item -Force $part -ErrorAction SilentlyContinue; Loi "T$([char]0x1EC7)p $ten t$([char]0x1EA3)i v$([char]0x1EC1) b$([char]0x1ECB) h$([char]0x1ECF)ng (m$([char]0x00E3) ki$([char]0x1EC3)m sha256 kh$([char]0x00F4)ng kh$([char]0x1EDB)p). $([char]0x0110)$([char]0x00E3) xo$([char]0x00E1) b$([char]0x1EA3)n h$([char]0x1ECF)ng." "The downloaded $ten is damaged (sha256 does not match). The damaged copy was deleted." }
  Move-Item -Force $part $dst
  $script:TaiByte += (Get-Item $dst).Length
}
function GiaiNen($zip, $dir) {
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  if ($HasTar) { & tar.exe -xf $zip -C $dir; if ($LASTEXITCODE -eq 0) { return } }
  Expand-Archive -Force -Path $zip -DestinationPath $dir
}

  # ---------- 1. skill pack
  Buoc 1 "$([char]0x0110)ang t$([char]0x1EA3)i skill..." "Downloading the skill..."
  $ZIP = Join-Path $NHA "tai\$SLUG-v$PHIEN.zip"
  Tai $ZIP_URL $ZIP $ZIP_SHA ((M "skill" "the skill") + " $SLUG-v$PHIEN.zip")
  $GOI = Join-Path $NHA "goi\$SLUG-v$PHIEN"
  if (Test-Path "$GOI.moi") { Remove-Item -Recurse -Force "$GOI.moi" }
  GiaiNen $ZIP "$GOI.moi"
  if (-not (Test-Path "$GOI.moi\$SLUG\install.py")) { Loi "Skill t$([char]0x1EA3)i v$([char]0x1EC1) thi$([char]0x1EBF)u t$([char]0x1EC7)p install.py." "The downloaded skill is missing install.py." }
  if (Test-Path $GOI) { Remove-Item -Recurse -Force $GOI }
  Move-Item "$GOI.moi" $GOI
  Say "  $([char]0x0110)$([char]0x00E3) gi$([char]0x1EA3)i n$([char]0x00E9)n v$([char]0x00E0)o $GOI\$SLUG" "  Unzipped into $GOI\$SLUG"

  # ---------- 2. uv
  Buoc 2 "$([char]0x0110)ang t$([char]0x1EA3)i uv (c$([char]0x00F4)ng c$([char]0x1EE5) l$([char]0x1EA5)y Python ri$([char]0x00EA)ng)..." "Downloading uv (the tool that fetches a private Python)..."
  $UV = Join-Path $NHA "bin\uv.exe"
  $uvOk = $false
  if (Test-Path $UV) { $v = (& $UV --version 2>$null); $uvOk = ("$v" -like "* $UV_VER*") }
  if ($uvOk) { Say "  uv ${UV_VER}: $([char]0x0111)$([char]0x00E3) c$([char]0x00F3), kh$([char]0x00F4)ng t$([char]0x1EA3)i l$([char]0x1EA1)i." "  uv ${UV_VER}: already here, not downloaded again." }
  else {
    $uz = Join-Path $NHA "tai\uv-x86_64-pc-windows-msvc-$UV_VER.zip"
    Tai "https://github.com/astral-sh/uv/releases/download/$UV_VER/uv-x86_64-pc-windows-msvc.zip" $uz $UV_SHA "uv $UV_VER"
    GiaiNen $uz "$TAM\uv"
    $uvexe = Get-ChildItem -Recurse -Path "$TAM\uv" -Filter "uv*.exe" | Where-Object { $_.Name -in @("uv.exe", "uvx.exe", "uvw.exe") }
    foreach ($f in $uvexe) { Copy-Item -Force $f.FullName (Join-Path $NHA "bin") }
    & $UV --version *> $null
    if ($LASTEXITCODE -ne 0) { Loi "uv t$([char]0x1EA3)i v$([char]0x1EC1) kh$([char]0x00F4)ng ch$([char]0x1EA1)y $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c tr$([char]0x00EA)n m$([char]0x00E1)y n$([char]0x00E0)y." "The downloaded uv does not run on this computer." }
    Remove-Item -Force $uz
    Say "  $([char]0x0110)$([char]0x00E3) c$([char]0x00F3) uv $UV_VER." "  uv $UV_VER is ready."
  }
  $env:UV_PYTHON_INSTALL_DIR = Join-Path $NHA "python"; $env:UV_CACHE_DIR = Join-Path $NHA "cache\uv"
  $env:UV_PYTHON_PREFERENCE = "only-managed"; $env:UV_NO_CONFIG = "1"; $env:UV_NO_MODIFY_PATH = "1"
  $env:UV_TOOL_DIR = Join-Path $NHA "uv-tools"; $env:UV_TOOL_BIN_DIR = Join-Path $NHA "bin"; $env:UV_PYTHON_BIN_DIR = Join-Path $NHA "python\bin"

  # ---------- 3. private Python + venv + Pillow, numpy, Playwright
  Buoc 3 "$([char]0x0110)ang chu$([char]0x1EA9)n b$([char]0x1ECB) Python 3.12 ri$([char]0x00EA)ng (ch$([char]0x1EC9) cho skill n$([char]0x00E0)y)..." "Preparing a private Python 3.12 (for this skill only)..."
  $VPY = Join-Path $NHA "venv\Scripts\python.exe"
  $pyOk = $false
  if (Test-Path $VPY) { & $VPY -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" *> $null; $pyOk = ($LASTEXITCODE -eq 0) }
  if ($pyOk) { Say "  Python ri$([char]0x00EA)ng $([char]0x0111)$([char]0x00E3) c$([char]0x00F3), gi$([char]0x1EEF) nguy$([char]0x00EA)n." "  The private Python is already here, kept." }
  else {
    $venvDir = Join-Path $NHA "venv"
    if (Test-Path $venvDir) {
      $cu = Join-Path $NHA ("venv-cu-" + (Get-Date -Format "yyyyMMdd-HHmmss")); Move-Item $venvDir $cu
      Say "  M$([char]0x00F4)i tr$([char]0x01B0)$([char]0x1EDD)ng c$([char]0x0169) d$([char]0x00F9)ng Python d$([char]0x01B0)$([char]0x1EDB)i 3.10 ho$([char]0x1EB7)c h$([char]0x1ECF)ng: $([char]0x0111)$([char]0x1ED5)i t$([char]0x00EA)n th$([char]0x00E0)nh $cu (kh$([char]0x00F4)ng xo$([char]0x00E1))." "  The old environment had Python below 3.10 or was broken: renamed to $cu (not deleted)."
    }
    Say "  $([char]0x0110)ang t$([char]0x1EA3)i Python 3.12 (kho$([char]0x1EA3)ng 25 MB)..." "  Downloading Python 3.12 (about 25 MB)..."
    & $UV python install --no-bin --no-registry 3.12
    if ($LASTEXITCODE -ne 0) { Loi "Kh$([char]0x00F4)ng t$([char]0x1EA3)i $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c Python 3.12." "Could not download Python 3.12." }
    & $UV venv --seed -q --python 3.12 $venvDir
    if ($LASTEXITCODE -ne 0) { Loi "Kh$([char]0x00F4)ng t$([char]0x1EA1)o $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c m$([char]0x00F4)i tr$([char]0x01B0)$([char]0x1EDD)ng Python ri$([char]0x00EA)ng." "Could not create the private Python environment." }
  }
  & $VPY -c "import PIL, numpy, playwright" *> $null
  if ($LASTEXITCODE -eq 0) { Say "  Pillow, numpy, Playwright $([char]0x0111)$([char]0x00E3) c$([char]0x00F3), gi$([char]0x1EEF) nguy$([char]0x00EA)n." "  Pillow, numpy and Playwright are already here, kept." }
  else {
    Say "  $([char]0x0110)ang c$([char]0x00E0)i Pillow (v$([char]0x1EBD) ch$([char]0x1EEF)), numpy (x$([char]0x1EED) l$([char]0x00FD) $([char]0x00E2)m thanh), Playwright ($([char]0x0111)i$([char]0x1EC1)u khi$([char]0x1EC3)n tr$([char]0x00EC)nh duy$([char]0x1EC7)t)..." "  Installing Pillow (text), numpy (audio) and Playwright (browser control)..."
    & $UV pip install -q --python $VPY pillow numpy playwright
    if ($LASTEXITCODE -ne 0) { Loi "Kh$([char]0x00F4)ng c$([char]0x00E0)i $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c Pillow, numpy, Playwright." "Could not install Pillow, numpy and Playwright." }
  }
  & $UV cache clean -q *> $null

  # ---------- 4. ffmpeg + ffprobe
  Buoc 4 "$([char]0x0110)ang chu$([char]0x1EA9)n b$([char]0x1ECB) ffmpeg (m$([char]0x00E1)y c$([char]0x1EAF)t gh$([char]0x00E9)p video)..." "Preparing ffmpeg (the video cutting tool)..."
  $FFE = Join-Path $NHA "bin\ffmpeg.exe"; $FPE = Join-Path $NHA "bin\ffprobe.exe"
  $ffOk = $false
  if ((Test-Path $FFE) -and (Test-Path $FPE)) { & $FFE -version *> $null; $a = $LASTEXITCODE; & $FPE -version *> $null; $ffOk = ($a -eq 0 -and $LASTEXITCODE -eq 0) }
  if ($ffOk) { Say "  ffmpeg $([char]0x0111)$([char]0x00E3) c$([char]0x00F3), kh$([char]0x00F4)ng t$([char]0x1EA3)i l$([char]0x1EA1)i." "  ffmpeg is already here, not downloaded again." }
  else {
    $fz = Join-Path $NHA ("tai\" + [IO.Path]::GetFileName($FF_URL))
    Tai $FF_URL $fz $FF_SHA ("ffmpeg $FF_VER (" + (M "kho$([char]0x1EA3)ng 115 MB, c$([char]0x00F3) th$([char]0x1EC3) m$([char]0x1EA5)t v$([char]0x00E0)i ph$([char]0x00FA)t" "about 115 MB, may take a few minutes") + ")")
    Say "  $([char]0x0110)ang gi$([char]0x1EA3)i n$([char]0x00E9)n ffmpeg..." "  Unpacking ffmpeg..."
    GiaiNen $fz "$TAM\ff"
    foreach ($t in @("ffmpeg.exe", "ffprobe.exe")) {
      $src = Join-Path "$TAM\ff" "$FF_DIR\bin\$t"
      if (-not (Test-Path $src)) { Loi "G$([char]0x00F3)i ffmpeg t$([char]0x1EA3)i v$([char]0x1EC1) thi$([char]0x1EBF)u $t." "The ffmpeg package is missing $t." }
      Copy-Item -Force $src (Join-Path $NHA "bin\$t")
    }
    & $FFE -version *> $null
    if ($LASTEXITCODE -ne 0) { Loi "ffmpeg t$([char]0x1EA3)i v$([char]0x1EC1) kh$([char]0x00F4)ng ch$([char]0x1EA1)y $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c tr$([char]0x00EA)n m$([char]0x00E1)y n$([char]0x00E0)y." "The downloaded ffmpeg does not run on this computer." }
    Remove-Item -Force $fz
    Say "  $([char]0x0110)$([char]0x00E3) c$([char]0x00F3) ffmpeg $FF_VER trong $NHA\bin." "  ffmpeg $FF_VER is ready in $NHA\bin."
  }

  # ---------- 5. browser (Edge/Chrome if present, else a private Chromium)
  Buoc 5 "$([char]0x0110)ang ki$([char]0x1EC3)m tr$([char]0x00EC)nh duy$([char]0x1EC7)t ($([char]0x0111)$([char]0x1EC3) v$([char]0x1EBD) khung h$([char]0x00EC)nh)..." "Checking the browser (it draws the frames)..."
  $env:VIDEO_3D_HOME = $NHA
  & $VPY "$GOI\$SLUG\install.py" --trinh-duyet --nha $NHA
  if ($LASTEXITCODE -ne 0) { Loi "Ch$([char]0x01B0)a c$([char]0x00F3) tr$([char]0x00EC)nh duy$([char]0x1EC7)t. Windows th$([char]0x01B0)$([char]0x1EDD)ng c$([char]0x00F3) s$([char]0x1EB5)n Edge; ho$([char]0x1EB7)c c$([char]0x00E0)i Google Chrome r$([char]0x1ED3)i d$([char]0x00E1)n l$([char]0x1EA1)i d$([char]0x00F2)ng l$([char]0x1EC7)nh." "No browser yet. Windows normally has Edge; or install Google Chrome and paste the command again." }

  # ---------- 6. final check
  Buoc 6 "Ki$([char]0x1EC3)m l$([char]0x1EA7)n cu$([char]0x1ED1)i" "Final check"
  & $FFE -hide_banner -f lavfi -i "color=c=black:s=64x64:d=0.2" -f null - *> $null
  if ($LASTEXITCODE -eq 0) { Say "  ffmpeg ch$([char]0x1EA1)y $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c." "  ffmpeg runs." } else { Say "  !! ffmpeg kh$([char]0x00F4)ng ch$([char]0x1EA1)y th$([char]0x1EED) $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c." "  !! ffmpeg failed the test run." }
  & $VPY -c "import PIL, numpy, playwright, sys; print('  Python %d.%d + Pillow %s + numpy %s + Playwright' % (sys.version_info[0], sys.version_info[1], PIL.__version__, numpy.__version__))"
  Say "  C$([char]0x00E0)i l$([char]0x1EA1)i ho$([char]0x1EB7)c s$([char]0x1EED)a l$([char]0x1ED7)i: d$([char]0x00E1)n l$([char]0x1EA1)i $([char]0x0111)$([char]0x00FA)ng d$([char]0x00F2)ng l$([char]0x1EC7)nh n$([char]0x00E0)y b$([char]0x1EA5)t c$([char]0x1EE9) l$([char]0x00FA)c n$([char]0x00E0)o, th$([char]0x1EE9) $([char]0x0111)$([char]0x00E3) c$([char]0x00F3) kh$([char]0x00F4)ng t$([char]0x1EA3)i l$([char]0x1EA1)i." "  Reinstall or repair: paste this same command again any time, nothing already here is downloaded again."

  # ---------- 7. copy the skill (prints the final summary)
  Buoc 7 "$([char]0x0110)ang ch$([char]0x00E9)p skill cho tr$([char]0x1EE3) l$([char]0x00FD) AI..." "Copying the skill for the AI assistant..."
  $oldEnc = [Console]::OutputEncoding
  try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
  $cargs = @("$GOI\$SLUG\install.py", "--vao-du-an", $PROJ, "--nha", $NHA, "--mot-dong")
  if ($env:VIDEO_3D_THAY -eq "1") { $cargs += "--thay" }
  $env:VIDEO_3D_HOME_CU = $env:VIDEO_3D_HOME; $env:VIDEO_3D_HOME = $NHA
  & $VPY @cargs
  $rc = $LASTEXITCODE
  $env:VIDEO_3D_HOME = $env:VIDEO_3D_HOME_CU; Remove-Item Env:\VIDEO_3D_HOME_CU -ErrorAction SilentlyContinue
  try { [Console]::OutputEncoding = $oldEnc } catch {}
  $dt = [int]((Get-Date) - $T0).TotalSeconds
  $mb = [int]($script:TaiByte / 1MB)
  Say "  Th$([char]0x1EDD)i gian (c$([char]0x1EA3) 7 b$([char]0x01B0)$([char]0x1EDB)c): $([int][Math]::Floor($dt / 60)) ph$([char]0x00FA)t $($dt % 60) gi$([char]0x00E2)y; $([char]0x0111)$([char]0x00E3) t$([char]0x1EA3)i $mb MB (ch$([char]0x01B0)a t$([char]0x00ED)nh Python v$([char]0x00E0) th$([char]0x01B0) vi$([char]0x1EC7)n do uv/pip t$([char]0x1EA3)i)." "  Time (all 7 steps): $([int][Math]::Floor($dt / 60)) min $($dt % 60) s; downloaded $mb MB (not counting Python and libraries fetched by uv/pip)."
  if ($rc -eq 3) {
    Write-Host ""
    Say "CH$([char]0x01AF)A CH$([char]0x00C9)P SKILL v$([char]0x00EC) m$([char]0x00E1)y $([char]0x0111)$([char]0x00E3) c$([char]0x00F3) skill c$([char]0x00F9)ng t$([char]0x00EA)n kh$([char]0x00E1)c b$([char]0x1EA3)n (xem $([char]0x0111)$([char]0x01B0)$([char]0x1EDD)ng d$([char]0x1EAB)n $([char]0x1EDF) tr$([char]0x00EA)n). Python, ffmpeg, tr$([char]0x00EC)nh duy$([char]0x1EC7)t $([char]0x0111)$([char]0x00E3) s$([char]0x1EB5)n s$([char]0x00E0)ng." "SKILL NOT COPIED because a same-named skill of another version is already installed (see the path above). Python, ffmpeg and the browser are ready."
    Say "Mu$([char]0x1ED1)n THAY b$([char]0x1EB1)ng b$([char]0x1EA3)n m$([char]0x1EDB)i (b$([char]0x1EA3)n c$([char]0x0169) $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c c$([char]0x1EA5)t sang .video-3d\sao-luu-skill, kh$([char]0x00F4)ng m$([char]0x1EA5)t), d$([char]0x00E1)n d$([char]0x00F2)ng n$([char]0x00E0)y:" "To REPLACE it with the new version (the old one is moved to .video-3d\sao-luu-skill, not lost), paste this line:"
    Write-Host "  `$env:VIDEO_3D_THAY=`"1`"; powershell -ExecutionPolicy Bypass -File .\install-styles.ps1"
    $ExitRc = 3
    return
  }
  if ($rc -ne 0) { Loi "B$([char]0x01B0)$([char]0x1EDB)c ch$([char]0x00E9)p skill b$([char]0x00E1)o l$([char]0x1ED7)i (m$([char]0x00E3) $rc, xem d$([char]0x00F2)ng $([char]0x1EDF) tr$([char]0x00EA)n)." "The skill copy step failed (code $rc, see the lines above)." }
}
catch {
  $ExitRc = 1
  $msg = "$($_.Exception.Message)"
  Write-Host ""
  if ($msg -like "EDITAI:*") { Write-Host ((M "CH$([char]0x01AF)A C$([char]0x00C0)I XONG. " "NOT INSTALLED YET. ") + $msg.Substring(7)) -ForegroundColor Yellow }
  else { Write-Host ((M "CH$([char]0x01AF)A C$([char]0x00C0)I XONG. L$([char]0x1ED7)i kh$([char]0x00F4)ng l$([char]0x01B0)$([char]0x1EDD)ng tr$([char]0x01B0)$([char]0x1EDB)c: " "NOT INSTALLED YET. Unexpected error: ") + $msg) -ForegroundColor Yellow }
  Say "C$([char]0x00E1)ch g$([char]0x1EE1): ki$([char]0x1EC3)m m$([char]0x1EA1)ng (m$([char]0x1EDF) th$([char]0x1EED) m$([char]0x1ED9)t trang web), r$([char]0x1ED3)i d$([char]0x00E1)n l$([char]0x1EA1)i $([char]0x0110)$([char]0x00DA)NG d$([char]0x00F2)ng l$([char]0x1EC7)nh c$([char]0x0169). Ph$([char]0x1EA7)n $([char]0x0111)$([char]0x00E3) t$([char]0x1EA3)i $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c gi$([char]0x1EEF) l$([char]0x1EA1)i, kh$([char]0x00F4)ng t$([char]0x1EA3)i l$([char]0x1EA1)i t$([char]0x1EEB) $([char]0x0111)$([char]0x1EA7)u." "What to do: check your internet (open any web page), then paste the SAME command again. What was already downloaded is kept."
  Say "V$([char]0x1EAB)n l$([char]0x1ED7)i: ch$([char]0x1EE5)p m$([char]0x00E0)n h$([char]0x00EC)nh c$([char]0x1EED)a s$([char]0x1ED5) n$([char]0x00E0)y g$([char]0x1EED)i ng$([char]0x01B0)$([char]0x1EDD)i h$([char]0x01B0)$([char]0x1EDB)ng d$([char]0x1EAB)n." "Still failing: take a screenshot of this window and send it to whoever helps you."
}
finally {
  if ($EncCu) { try { [Console]::OutputEncoding = $EncCu } catch {} }
  if ($TAM -and (Test-Path $TAM)) { Remove-Item -Recurse -Force $TAM -ErrorAction SilentlyContinue }
  if ($CoKhoa -and (Test-Path $KHOA)) { Remove-Item -Recurse -Force $KHOA -ErrorAction SilentlyContinue }
  # irm | iex runs no process of its own, so hand the result to whoever calls us through $LASTEXITCODE
  $global:LASTEXITCODE = $ExitRc
}
}
EditAiMain
# saved file run with -File: also exit with the code (never exits an irm | iex window, there $PSCommandPath is empty)
if ($PSCommandPath -and $global:LASTEXITCODE -ne 0) { exit $global:LASTEXITCODE }
