# Blender in one prompt: let an AI assistant build 3D scenes and render them with Blender, project-level install (Vietnamese edition)
# One-line installer for Windows (PowerShell). Read it before you run it:
#   mkdir my-blender; cd my-blender; irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt-vi.ps1 -OutFile install-blender-vi.ps1   (download, READ it, then run: powershell -ExecutionPolicy Bypass -File .\install-blender-vi.ps1)
# What it does (NO admin rights, does NOT touch the computer's Python/ffmpeg/Blender, does NOT change PATH or any profile, does NOT write to ~/.gemini ~/.claude ~/.codex):
#   Run it INSIDE your project folder (make a folder of its own, e.g. my-blender, and cd into it). Everything stays in <project>\.blender-ai:
#   1. download the skill (zip), check sha256                                   -> .blender-ai\goi\
#   2. download Blender 5.3.1, official build from download.blender.org (about 425 MB), check sha256 -> .blender-ai\blender\
#   3. download uv 0.13.8 (astral.sh, GitHub), check sha256                     -> .blender-ai\bin\uv.exe
#   4. uv fetches a private Python 3.12 + venv + numpy, Pillow, opencv-python-headless -> .blender-ai\python, \venv
#   5. download ffmpeg + ffprobe 9.1 (gyan.dev build on GitHub GyanD/codexffmpeg), check sha256 -> .blender-ai\bin
#   6. final check (ffmpeg, Python and Blender run)
#   7. run the skill's install.py: copy the skill into <project>\.claude\skills and .agents\skills, write CLAUDE.md / AGENTS.md (never overwrites a different same-named skill or existing files)
# Windows 64-bit (x64 or ARM64). On ARM64 the ARM Blender build is used; uv and ffmpeg run in emulation.
# Options (set before the command):  $env:BLENDER_1P_THAY="1" (replace a same-named skill)
#   $env:BLENDER_1P_DU_AN="<folder>" (project, default: the current folder)   $env:BLENDER_1P_HOME="<folder>" (instead of <project>\.blender-ai)
#   $env:BLENDER_1P_ZIP="<local zip file>" (use a skill zip you already have instead of downloading)   $env:BLENDER_1P_ZIP_SHA="<sha256 of that zip>" (checked when given)
#   $env:BLENDER_1P_BO_BLENDER="1"  FOR THE INSTALLER AUTHOR'S TESTS ONLY: skips the Blender download. Do not use.
# Uninstall: delete the .blender-ai folder, .claude\skills\blender-1-prompt and .agents\skills\blender-1-prompt inside the project (and CLAUDE.md / AGENTS.md if this installer wrote them).
# Result code: $LASTEXITCODE is 0 (installed), 1 (NOT installed, see the message) or 3 (a different same-named skill was found and kept).
# All non-ASCII text below is written as [char] codes so the script reads the same whatever encoding the web server sends.

function EditAiMain {
$NGON = "vi"
$SLUG = "blender-1-prompt"
$PHIEN = "1.0.0"
$ZIP_URL = "https://github.com/qminhhp/minhdigital-skills/releases/download/blender-1-prompt-vi-v1.0.0/blender-1-prompt-vi-v1.0.0.zip"
$ZIP_SHA = "4a14c03c04c1ae67d75623e4a7c55cd5c3412a83464096907b959fc90cc9f327"
$URL_PS1 = "https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt-vi.ps1"
$FILE_PS1 = "install-blender-vi.ps1"
$BL_VER = "5.3.1"
$BL_SHA_URL = "https://download.blender.org/release/Blender5.3/blender-5.3.1.sha256"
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

$TAM = $null; $KHOA = $null; $CoKhoa = $false; $ExitRc = 0; $GoiYMang = $false
try {
$T0 = Get-Date
$script:TaiByte = 0
$PROJ = if ($env:BLENDER_1P_DU_AN) { $env:BLENDER_1P_DU_AN } else { (Get-Location).ProviderPath }
if (-not (Test-Path $PROJ)) { Loi "Th$([char]0x01B0) m$([char]0x1EE5)c d$([char]0x1EF1) $([char]0x00E1)n kh$([char]0x00F4)ng t$([char]0x1ED3)n t$([char]0x1EA1)i." "The project folder does not exist." }
$PROJ = (Resolve-Path $PROJ).ProviderPath.TrimEnd("\")
if (($PROJ -ieq $env:USERPROFILE.TrimEnd("\")) -or ($PROJ.Length -le 3)) { Loi "$([char]0x0110)$([char]0x1EEB)ng ch$([char]0x1EA1)y trong th$([char]0x01B0) m$([char]0x1EE5)c ng$([char]0x01B0)$([char]0x1EDD)i d$([char]0x00F9)ng hay $([char]0x1ED5) g$([char]0x1ED1)c. T$([char]0x1EA1)o th$([char]0x01B0) m$([char]0x1EE5)c ri$([char]0x00EA)ng (mkdir my-blender; cd my-blender) r$([char]0x1ED3)i d$([char]0x00E1)n l$([char]0x1EA1)i d$([char]0x00F2)ng l$([char]0x1EC7)nh." "Do not run this in your user folder or a drive root. Make a folder of its own (mkdir my-blender; cd my-blender) and paste the command again." }
$NHA = if ($env:BLENDER_1P_HOME) { $env:BLENDER_1P_HOME } else { Join-Path $PROJ ".blender-ai" }
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}
$ProgressPreference = "SilentlyContinue"
$env:PYTHONIOENCODING = "utf-8"
$EncCu = $null; try { $EncCu = [Console]::OutputEncoding; [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
Remove-Item Env:\PYTHONHOME -ErrorAction SilentlyContinue; Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue

Say "=== C$([char]0x00E0)i skill Blender 1 prompt ($SLUG, b$([char]0x1EA3)n $PHIEN) v$([char]0x00E0)o d$([char]0x1EF1) $([char]0x00E1)n $PROJ ===" "=== Installing the Blender in one prompt skill ($SLUG, version $PHIEN) into the project $PROJ ==="
Say "M$([char]0x00F4)i tr$([char]0x01B0)$([char]0x1EDD)ng ri$([char]0x00EA)ng n$([char]0x1EB1)m trong $NHA, skill n$([char]0x1EB1)m trong $PROJ\.claude\skills v$([char]0x00E0) $PROJ\.agents\skills. Kh$([char]0x00F4)ng c$([char]0x1EA7)n quy$([char]0x1EC1)n qu$([char]0x1EA3)n tr$([char]0x1ECB), kh$([char]0x00F4)ng $([char]0x0111)$([char]0x1EE5)ng Python, ffmpeg hay Blender s$([char]0x1EB5)n c$([char]0x00F3) c$([char]0x1EE7)a m$([char]0x00E1)y." "The private runtime goes into $NHA, the skill into $PROJ\.claude\skills and $PROJ\.agents\skills. No admin rights, the computer's own Python, ffmpeg or Blender are not touched."
if (-not [Environment]::Is64BitOperatingSystem) { Loi "M$([char]0x00E1)y Windows 32-bit kh$([char]0x00F4)ng ch$([char]0x1EA1)y $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c b$([char]0x1ED9) n$([char]0x00E0)y, c$([char]0x1EA7)n Windows 64-bit." "32-bit Windows is not supported, a 64-bit Windows is needed." }
$os = [Environment]::OSVersion.Version
if ($os.Major -lt 10) { Loi "Blender 5.3 c$([char]0x1EA7)n Windows 10 ho$([char]0x1EB7)c 11." "Blender 5.3 needs Windows 10 or 11." }
# Windows 11 still reports version 10.0 (build 22000 or higher is Windows 11, and a few preview builds below that are too), so ask the system for its product name first
$osTen = if ($os.Major -eq 10 -and $os.Build -ge 22000) { "11" } elseif ($os.Major -eq 10) { "10" } else { "$($os.Major).$($os.Minor)" }
try { $cap = "" + (Get-CimInstance -ClassName Win32_OperatingSystem -ErrorAction Stop).Caption; if ($cap -match "Windows Server") { $osTen = "Server" } elseif ($cap -match "Windows (\d+)") { $osTen = $Matches[1] } } catch {}
$arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
$IsArm = ("$arch" -ieq "ARM64")
if ($IsArm) {
  $BL_FILE = "blender-5.3.1-windows-arm64.zip"; $BL_DIR = "blender-5.3.1-windows-arm64"
  $BL_SHA = "0519b2b280885396e6a509defa1262b43216243bc89a10c0b6c0c6959a61fbc2"; $BL_MB = "300"
} else {
  $BL_FILE = "blender-5.3.1-windows-x64.zip"; $BL_DIR = "blender-5.3.1-windows-x64"
  $BL_SHA = "7545c1e6e505297e8ba63d2cd6939daeba6c90c91946a8f6b7ef741e334b8005"; $BL_MB = "425"
}
$BL_URL = "https://download.blender.org/release/Blender5.3/$BL_FILE"
Say "M$([char]0x00E1)y: Windows $osTen (build $($os.Build)), chip $(if ($IsArm) { 'ARM64' } else { 'x64' })" "Computer: Windows $osTen (build $($os.Build)), chip $(if ($IsArm) { 'ARM64' } else { 'x64' })"
try {
  $qual = Split-Path -Qualifier $PROJ
  if ($qual) {
    $drive = Get-PSDrive -Name $qual.TrimEnd(':')
    $freeMb = [int]($drive.Free / 1MB)
    if ($freeMb -lt 3072) { Loi "$([char]0x1ED4) $([char]0x0111)$([char]0x0129)a ch$([char]0x1EE9)a th$([char]0x01B0) m$([char]0x1EE5)c d$([char]0x1EF1) $([char]0x00E1)n ch$([char]0x1EC9) c$([char]0x00F2)n kho$([char]0x1EA3)ng $freeMb MB tr$([char]0x1ED1)ng, c$([char]0x1EA7)n $([char]0x00ED)t nh$([char]0x1EA5)t 3 GB. D$([char]0x1ECD)n b$([char]0x1EDB)t r$([char]0x1ED3)i ch$([char]0x1EA1)y l$([char]0x1EA1)i." "Only about $freeMb MB free on the drive that holds the project folder, at least 3 GB is needed. Free some space and run again." }
  }
} catch { if ("$_" -like "EDITAI:*") { throw } }

foreach ($d in @("bin", "tai", "goi")) { New-Item -ItemType Directory -Force -Path (Join-Path $NHA $d) | Out-Null }
$KHOA = Join-Path $NHA "tai\.dang-cai"
if (Test-Path $KHOA) {
  if (((Get-Date) - (Get-Item $KHOA).LastWriteTime).TotalMinutes -lt 30) { $KHOA = $null; Loi "$([char]0x0110)ang c$([char]0x00F3) m$([char]0x1ED9)t l$([char]0x1EA7)n c$([char]0x00E0)i kh$([char]0x00E1)c ch$([char]0x1EA1)y (ho$([char]0x1EB7)c v$([char]0x1EEB)a b$([char]0x1ECB) t$([char]0x1EAF)t ngang d$([char]0x01B0)$([char]0x1EDB)i 30 ph$([char]0x00FA)t). $([char]0x0110)$([char]0x1EE3)i n$([char]0x00F3) xong r$([char]0x1ED3)i ch$([char]0x1EA1)y l$([char]0x1EA1)i." "Another install is running (or was cut off less than 30 minutes ago). Wait for it, then run again." }
  Remove-Item -Recurse -Force $KHOA
}
New-Item -ItemType Directory -Force -Path $KHOA | Out-Null
$CoKhoa = $true
$TAM = Join-Path ([IO.Path]::GetTempPath()) ("blender-1p-cai-" + [Guid]::NewGuid().ToString("N").Substring(0, 8))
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
      try { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $part -TimeoutSec 1800; $ok = $true; $rc = 0 } catch { $rc = $_.Exception.Message }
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
function BlOk {
  if (-not (Test-Path $BL)) { return $false }
  try { $v = (& $BL --version 2>&1 | Out-String) } catch { return $false }
  return ($v -match ("Blender " + [regex]::Escape($BL_VER)))
}

  # ---------- 1. skill pack
  $GoiYMang = $true
  Buoc 1 "$([char]0x0110)ang t$([char]0x1EA3)i skill..." "Downloading the skill..."
  if ($env:BLENDER_1P_ZIP) {
    $ZIP = $env:BLENDER_1P_ZIP
    if (-not (Test-Path $ZIP)) { Loi "Kh$([char]0x00F4)ng th$([char]0x1EA5)y t$([char]0x1EC7)p zip skill $ZIP." "The skill zip file $ZIP was not found." }
    if ($env:BLENDER_1P_ZIP_SHA) {
      if (-not (ShaOk $ZIP ($env:BLENDER_1P_ZIP_SHA.ToLower()))) { Loi "Zip skill c$([char]0x1EE5)c b$([char]0x1ED9) c$([char]0x00F3) m$([char]0x00E3) sha256 kh$([char]0x00F4)ng kh$([char]0x1EDB)p BLENDER_1P_ZIP_SHA." "The local skill zip does not match the sha256 given in BLENDER_1P_ZIP_SHA." }
      Say "  D$([char]0x00F9)ng zip c$([char]0x1EE5)c b$([char]0x1ED9) $ZIP ($([char]0x0111)$([char]0x00E3) ki$([char]0x1EC3)m sha256)." "  Using the local zip $ZIP (sha256 checked)."
    } else {
      Say "  C$([char]0x1EA2)NH B$([char]0x00C1)O: zip c$([char]0x1EE5)c b$([char]0x1ED9), kh$([char]0x00F4)ng ki$([char]0x1EC3)m sha256." "  WARNING: local zip, sha256 not checked."
    }
  } else {
    $ZIP = Join-Path $NHA ("tai\" + [IO.Path]::GetFileName($ZIP_URL))
    Tai $ZIP_URL $ZIP $ZIP_SHA ((M "skill" "the skill") + " " + [IO.Path]::GetFileName($ZIP_URL))
  }
  $GOI = Join-Path $NHA "goi\$SLUG-v$PHIEN"
  if (Test-Path "$GOI.moi") { Remove-Item -Recurse -Force "$GOI.moi" }
  GiaiNen $ZIP "$GOI.moi"
  if (-not (Test-Path "$GOI.moi\$SLUG\install.py")) { Loi "Skill t$([char]0x1EA3)i v$([char]0x1EC1) thi$([char]0x1EBF)u t$([char]0x1EC7)p install.py." "The downloaded skill is missing install.py." }
  if (Test-Path $GOI) { Remove-Item -Recurse -Force $GOI }
  Move-Item "$GOI.moi" $GOI
  Say "  $([char]0x0110)$([char]0x00E3) gi$([char]0x1EA3)i n$([char]0x00E9)n v$([char]0x00E0)o $GOI\$SLUG" "  Unzipped into $GOI\$SLUG"

  # ---------- 2. Blender
  Buoc 2 "$([char]0x0110)ang chu$([char]0x1EA9)n b$([char]0x1ECB) Blender $BL_VER (b$([char]0x1EA3)n ch$([char]0x00ED)nh th$([char]0x1EE9)c, ri$([char]0x00EA)ng cho d$([char]0x1EF1) $([char]0x00E1)n n$([char]0x00E0)y)..." "Preparing Blender $BL_VER (the official build, for this project only)..."
  $BL = Join-Path $NHA "blender\$BL_DIR\blender.exe"
  if ($env:BLENDER_1P_BO_BLENDER -eq "1") {
    Say "  (ch$([char]0x1EBF) $([char]0x0111)$([char]0x1ED9) th$([char]0x1EED) c$([char]0x1EE7)a ng$([char]0x01B0)$([char]0x1EDD)i vi$([char]0x1EBF)t b$([char]0x1ED9) c$([char]0x00E0)i: b$([char]0x1ECF) qua Blender)" "  (installer-author test mode: Blender skipped)"
  }
  elseif (BlOk) { Say "  Blender $BL_VER $([char]0x0111)$([char]0x00E3) c$([char]0x00F3), kh$([char]0x00F4)ng t$([char]0x1EA3)i l$([char]0x1EA1)i." "  Blender $BL_VER is already here, not downloaded again." }
  else {
    Say "  Blender n$([char]0x1EB7)ng kho$([char]0x1EA3)ng $BL_MB MB, c$([char]0x00F3) th$([char]0x1EC3) m$([char]0x1EA5)t v$([char]0x00E0)i ph$([char]0x00FA)t. $([char]0x0110)$([char]0x1EEB)ng t$([char]0x1EAF)t c$([char]0x1EED)a s$([char]0x1ED5) n$([char]0x00E0)y." "  Blender is about $BL_MB MB, this may take a few minutes. Do not close this window."
    $off = $null
    try {
      $txt = (Invoke-WebRequest -UseBasicParsing -Uri $BL_SHA_URL -TimeoutSec 30).Content
      if ($txt -is [byte[]]) { $txt = [Text.Encoding]::ASCII.GetString($txt) }
      foreach ($ln in ("$txt" -split "`n")) {
        $p = ($ln.Trim() -split "\s+")
        if ($p.Count -ge 2 -and $p[1].TrimStart("*") -eq $BL_FILE) { $off = $p[0].ToLower(); break }
      }
    } catch {}
    if (-not $off) { Say "  Kh$([char]0x00F4)ng t$([char]0x1EA3)i $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c t$([char]0x1EC7)p m$([char]0x00E3) sha256 ch$([char]0x00ED)nh th$([char]0x1EE9)c c$([char]0x1EE7)a Blender; d$([char]0x00F9)ng m$([char]0x00E3) $([char]0x0111)$([char]0x00E3) nh$([char]0x00FA)ng s$([char]0x1EB5)n trong b$([char]0x1ED9) c$([char]0x00E0)i." "  Could not fetch Blender's official sha256 list; using the checksum built into this installer." }
    elseif ($off -ne $BL_SHA) { $GoiYMang = $false; Loi "M$([char]0x00E3) sha256 ch$([char]0x00ED)nh th$([char]0x1EE9)c c$([char]0x1EE7)a Blender tr$([char]0x00EA)n download.blender.org KH$([char]0x00C1)C m$([char]0x00E3) trong b$([char]0x1ED9) c$([char]0x00E0)i (nghi t$([char]0x1EC7)p b$([char]0x1ECB) $([char]0x0111)$([char]0x1ED5)i ho$([char]0x1EB7)c b$([char]0x1ED9) c$([char]0x00E0)i $([char]0x0111)$([char]0x00E3) c$([char]0x0169)). D$([char]0x1EEB)ng $([char]0x0111)$([char]0x1EC3) an to$([char]0x00E0)n, kh$([char]0x00F4)ng t$([char]0x1EA3)i." "Blender's official sha256 on download.blender.org DIFFERS from the one in this installer (the file may have been changed, or this installer is out of date). Stopping to be safe, nothing was downloaded." }
    else { Say "  M$([char]0x00E3) sha256 nh$([char]0x00FA)ng s$([char]0x1EB5)n kh$([char]0x1EDB)p v$([char]0x1EDB)i t$([char]0x1EC7)p ch$([char]0x00ED)nh th$([char]0x1EE9)c c$([char]0x1EE7)a Blender." "  The built-in checksum matches Blender's official list." }
    $bz = Join-Path $NHA "tai\$BL_FILE"
    Tai $BL_URL $bz $BL_SHA ("Blender $BL_VER (" + (M "kho$([char]0x1EA3)ng $BL_MB MB" "about $BL_MB MB") + ")")
    Say "  $([char]0x0110)ang gi$([char]0x1EA3)i n$([char]0x00E9)n Blender (c$([char]0x00F3) th$([char]0x1EC3) v$([char]0x00E0)i ph$([char]0x00FA)t)..." "  Unpacking Blender (may take a few minutes)..."
    $bdir = Join-Path $NHA "blender"
    New-Item -ItemType Directory -Force -Path $bdir | Out-Null
    $btmp = Join-Path $bdir "moi"
    if (Test-Path $btmp) { Remove-Item -Recurse -Force $btmp }
    GiaiNen $bz $btmp
    $bsrc = Join-Path $btmp $BL_DIR
    if (-not (Test-Path (Join-Path $bsrc "blender.exe"))) { Loi "T$([char]0x1EC7)p Blender t$([char]0x1EA3)i v$([char]0x1EC1) kh$([char]0x00F4)ng c$([char]0x00F3) blender.exe b$([char]0x00EA)n trong." "The downloaded Blender package has no blender.exe inside." }
    $bdst = Join-Path $bdir $BL_DIR
    if (Test-Path $bdst) { Remove-Item -Recurse -Force $bdst }
    Move-Item $bsrc $bdst
    Remove-Item -Recurse -Force $btmp -ErrorAction SilentlyContinue
    if (-not (BlOk)) { Loi "Blender t$([char]0x1EA3)i v$([char]0x1EC1) kh$([char]0x00F4)ng ch$([char]0x1EA1)y $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c tr$([char]0x00EA)n m$([char]0x00E1)y n$([char]0x00E0)y ho$([char]0x1EB7)c kh$([char]0x00F4)ng ph$([char]0x1EA3)i b$([char]0x1EA3)n $BL_VER." "The downloaded Blender does not run on this computer or is not version $BL_VER." }
    Remove-Item -Force $bz -ErrorAction SilentlyContinue
    Say "  $([char]0x0110)$([char]0x00E3) c$([char]0x00F3) Blender $BL_VER trong $NHA\blender." "  Blender $BL_VER is ready in $NHA\blender."
  }

  # ---------- 3. uv (the x64 build; it also runs on ARM64 Windows)
  Buoc 3 "$([char]0x0110)ang t$([char]0x1EA3)i uv (c$([char]0x00F4)ng c$([char]0x1EE5) l$([char]0x1EA5)y Python ri$([char]0x00EA)ng)..." "Downloading uv (the tool that fetches a private Python)..."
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

  # ---------- 4. private Python + venv + numpy, Pillow, opencv
  Buoc 4 "$([char]0x0110)ang chu$([char]0x1EA9)n b$([char]0x1ECB) Python 3.12 ri$([char]0x00EA)ng (ch$([char]0x1EC9) cho skill n$([char]0x00E0)y)..." "Preparing a private Python 3.12 (for this skill only)..."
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
    if ($LASTEXITCODE -ne 0) { Loi "Kh$([char]0x00F4)ng t$([char]0x1EA3)i $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c Python 3.12 (m$([char]0x1EA1)ng h$([char]0x1ECF)ng, ho$([char]0x1EB7)c th$([char]0x01B0) m$([char]0x1EE5)c d$([char]0x1EF1) $([char]0x00E1)n n$([char]0x1EB1)m tr$([char]0x00EA)n $([char]0x1ED5) USB/exFAT/FAT32 kh$([char]0x00F4)ng h$([char]0x1ED7) tr$([char]0x1EE3) li$([char]0x00EA)n k$([char]0x1EBF)t: h$([char]0x00E3)y chuy$([char]0x1EC3)n d$([char]0x1EF1) $([char]0x00E1)n sang $([char]0x1ED5) NTFS trong c$([char]0x1EE7)a m$([char]0x00E1)y)." "Could not set up Python 3.12 (the internet failed, or the project folder is on a USB stick or an exFAT/FAT32 drive that cannot make links: move the project to an NTFS drive inside the computer)." }
    & $UV venv --seed -q --python 3.12 $venvDir
    if ($LASTEXITCODE -ne 0) { Loi "Kh$([char]0x00F4)ng t$([char]0x1EA1)o $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c m$([char]0x00F4)i tr$([char]0x01B0)$([char]0x1EDD)ng Python ri$([char]0x00EA)ng." "Could not create the private Python environment." }
  }
  & $VPY -c "import numpy, PIL, cv2" *> $null
  if ($LASTEXITCODE -eq 0) { Say "  numpy, Pillow, opencv $([char]0x0111)$([char]0x00E3) c$([char]0x00F3), gi$([char]0x1EEF) nguy$([char]0x00EA)n." "  numpy, Pillow and opencv are already here, kept." }
  else {
    Say "  $([char]0x0110)ang c$([char]0x00E0)i numpy (t$([char]0x00ED)nh to$([char]0x00E1)n), Pillow ($([char]0x1EA3)nh), opencv-python-headless (x$([char]0x1EED) l$([char]0x00FD) khung h$([char]0x00EC)nh)..." "  Installing numpy (math), Pillow (images) and opencv-python-headless (frame processing)..."
    & $UV pip install -q --python $VPY numpy pillow opencv-python-headless
    if ($LASTEXITCODE -ne 0) { Loi "Kh$([char]0x00F4)ng c$([char]0x00E0)i $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c numpy, Pillow, opencv." "Could not install numpy, Pillow and opencv." }
    & $VPY -c "import numpy, PIL, cv2" *> $null
    if ($LASTEXITCODE -ne 0) { Loi "C$([char]0x00E0)i xong nh$([char]0x01B0)ng numpy, Pillow, opencv kh$([char]0x00F4)ng n$([char]0x1EA1)p $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c." "Installed, but numpy, Pillow and opencv fail to load." }
  }
  & $UV cache clean -q *> $null
  if (Test-Path (Join-Path $NHA "cache")) { Remove-Item -Recurse -Force (Join-Path $NHA "cache") -ErrorAction SilentlyContinue }

  # ---------- 5. ffmpeg + ffprobe
  Buoc 5 "$([char]0x0110)ang chu$([char]0x1EA9)n b$([char]0x1ECB) ffmpeg (m$([char]0x00E1)y gh$([char]0x00E9)p khung h$([char]0x00EC)nh th$([char]0x00E0)nh video)..." "Preparing ffmpeg (it joins the frames into a video)..."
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

  # ---------- 6. final check
  Buoc 6 "Ki$([char]0x1EC3)m l$([char]0x1EA7)n cu$([char]0x1ED1)i" "Final check"
  & $FFE -hide_banner -f lavfi -i "color=c=black:s=64x64:d=0.2" -f null - *> $null
  if ($LASTEXITCODE -eq 0) { Say "  ffmpeg ch$([char]0x1EA1)y $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c." "  ffmpeg runs." } else { Say "  !! ffmpeg kh$([char]0x00F4)ng ch$([char]0x1EA1)y th$([char]0x1EED) $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c." "  !! ffmpeg failed the test run." }
  & $VPY -c "import numpy, PIL, cv2, sys; print('  Python %d.%d + numpy %s + Pillow %s + opencv %s' % (sys.version_info[0], sys.version_info[1], numpy.__version__, PIL.__version__, cv2.__version__))"
  if ($LASTEXITCODE -ne 0) { Loi "Python ri$([char]0x00EA)ng kh$([char]0x00F4)ng n$([char]0x1EA1)p $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c th$([char]0x01B0) vi$([char]0x1EC7)n." "The private Python cannot load its libraries." }
  if ($env:BLENDER_1P_BO_BLENDER -eq "1") {
    Say "  (ch$([char]0x1EBF) $([char]0x0111)$([char]0x1ED9) th$([char]0x1EED): kh$([char]0x00F4)ng ki$([char]0x1EC3)m Blender)" "  (test mode: Blender not checked)"
  } else {
    $blv = ""
    try { $blv = ((& $BL --version 2>&1 | Out-String) -split "`n")[0].Trim() } catch {}
    if ($blv -like "*Blender $BL_VER*") { Write-Host ("  " + $blv) }
    else { Loi "Blender kh$([char]0x00F4)ng ch$([char]0x1EA1)y $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c ho$([char]0x1EB7)c sai b$([char]0x1EA3)n ($([char]0x0111)$([char]0x1ECD)c $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c: $blv)." "Blender does not run or is the wrong version (read: $blv)." }
  }
  Say "  C$([char]0x00E0)i l$([char]0x1EA1)i ho$([char]0x1EB7)c s$([char]0x1EED)a l$([char]0x1ED7)i: d$([char]0x00E1)n l$([char]0x1EA1)i $([char]0x0111)$([char]0x00FA)ng d$([char]0x00F2)ng l$([char]0x1EC7)nh n$([char]0x00E0)y b$([char]0x1EA5)t c$([char]0x1EE9) l$([char]0x00FA)c n$([char]0x00E0)o, th$([char]0x1EE9) $([char]0x0111)$([char]0x00E3) c$([char]0x00F3) kh$([char]0x00F4)ng t$([char]0x1EA3)i l$([char]0x1EA1)i." "  Reinstall or repair: paste this same command again any time, nothing already here is downloaded again."

  # ---------- 7. copy the skill (install.py prints the final summary)
  Buoc 7 "$([char]0x0110)ang ch$([char]0x00E9)p skill cho tr$([char]0x1EE3) l$([char]0x00FD) AI..." "Copying the skill for the AI assistant..."
  $oldEnc = [Console]::OutputEncoding
  try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
  $cargs = @("$GOI\$SLUG\install.py", "--project", $PROJ, "--home", $NHA, "--blender", $BL)
  if ($env:BLENDER_1P_THAY -eq "1") { $cargs += "--replace" }
  & $VPY @cargs
  $rc = $LASTEXITCODE
  try { [Console]::OutputEncoding = $oldEnc } catch {}
  $dt = [int]((Get-Date) - $T0).TotalSeconds
  $mb = [int]($script:TaiByte / 1MB)
  Say "  Th$([char]0x1EDD)i gian (c$([char]0x1EA3) 7 b$([char]0x01B0)$([char]0x1EDB)c): $([int][Math]::Floor($dt / 60)) ph$([char]0x00FA)t $($dt % 60) gi$([char]0x00E2)y; $([char]0x0111)$([char]0x00E3) t$([char]0x1EA3)i $mb MB (ch$([char]0x01B0)a t$([char]0x00ED)nh Python v$([char]0x00E0) th$([char]0x01B0) vi$([char]0x1EC7)n do uv/pip t$([char]0x1EA3)i)." "  Time (all 7 steps): $([int][Math]::Floor($dt / 60)) min $($dt % 60) s; downloaded $mb MB (not counting Python and libraries fetched by uv/pip)."
  try {
    $szMb = [int]((Get-ChildItem -Recurse -Force -File -Path $NHA -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum / 1MB)
    Say "  Dung l$([char]0x01B0)$([char]0x1EE3)ng th$([char]0x01B0) m$([char]0x1EE5)c ${NHA}: $szMb MB" "  Size of the folder ${NHA}: $szMb MB"
  } catch {}
  if ($rc -eq 3) {
    Write-Host ""
    Say "CH$([char]0x01AF)A CH$([char]0x00C9)P SKILL v$([char]0x00EC) m$([char]0x00E1)y $([char]0x0111)$([char]0x00E3) c$([char]0x00F3) skill c$([char]0x00F9)ng t$([char]0x00EA)n kh$([char]0x00E1)c b$([char]0x1EA3)n (xem $([char]0x0111)$([char]0x01B0)$([char]0x1EDD)ng d$([char]0x1EAB)n $([char]0x1EDF) tr$([char]0x00EA)n). Blender, Python, ffmpeg $([char]0x0111)$([char]0x00E3) s$([char]0x1EB5)n s$([char]0x00E0)ng." "SKILL NOT COPIED because a same-named skill of another version is already installed (see the path above). Blender, Python and ffmpeg are ready."
    Say "Mu$([char]0x1ED1)n THAY b$([char]0x1EB1)ng b$([char]0x1EA3)n m$([char]0x1EDB)i (b$([char]0x1EA3)n c$([char]0x0169) $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c c$([char]0x1EA5)t sang .blender-ai\sao-luu-skill, kh$([char]0x00F4)ng m$([char]0x1EA5)t), d$([char]0x00E1)n d$([char]0x00F2)ng n$([char]0x00E0)y:" "To REPLACE it with the new version (the old one is moved to .blender-ai\sao-luu-skill, not lost), paste this line:"
    Write-Host "  `$env:BLENDER_1P_THAY=`"1`"; powershell -ExecutionPolicy Bypass -File .\$FILE_PS1"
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
  if ($GoiYMang) {
    Say "C$([char]0x00E1)ch g$([char]0x1EE1): ki$([char]0x1EC3)m m$([char]0x1EA1)ng (m$([char]0x1EDF) th$([char]0x1EED) m$([char]0x1ED9)t trang web), r$([char]0x1ED3)i d$([char]0x00E1)n l$([char]0x1EA1)i $([char]0x0110)$([char]0x00DA)NG d$([char]0x00F2)ng l$([char]0x1EC7)nh c$([char]0x0169). Ph$([char]0x1EA7)n $([char]0x0111)$([char]0x00E3) t$([char]0x1EA3)i $([char]0x0111)$([char]0x01B0)$([char]0x1EE3)c gi$([char]0x1EEF) l$([char]0x1EA1)i, kh$([char]0x00F4)ng t$([char]0x1EA3)i l$([char]0x1EA1)i t$([char]0x1EEB) $([char]0x0111)$([char]0x1EA7)u." "What to do: check your internet (open any web page), then paste the SAME command again. What was already downloaded is kept."
    Say "V$([char]0x1EAB)n l$([char]0x1ED7)i: ch$([char]0x1EE5)p m$([char]0x00E0)n h$([char]0x00EC)nh c$([char]0x1EED)a s$([char]0x1ED5) n$([char]0x00E0)y g$([char]0x1EED)i ng$([char]0x01B0)$([char]0x1EDD)i h$([char]0x01B0)$([char]0x1EDB)ng d$([char]0x1EAB)n." "Still failing: take a screenshot of this window and send it to whoever helps you."
  }
}
finally {
  if ($EncCu) { try { [Console]::OutputEncoding = $EncCu } catch {} }
  if ($TAM -and (Test-Path $TAM)) { Remove-Item -Recurse -Force $TAM -ErrorAction SilentlyContinue }
  if ($CoKhoa -and $KHOA -and (Test-Path $KHOA)) { Remove-Item -Recurse -Force $KHOA -ErrorAction SilentlyContinue }
  # irm | iex runs no process of its own, so hand the result to whoever calls us through $LASTEXITCODE
  $global:LASTEXITCODE = $ExitRc
}
}
EditAiMain
# saved file run with -File: also exit with the code (never exits an irm | iex window, there $PSCommandPath is empty)
if ($PSCommandPath -and $global:LASTEXITCODE -ne 0) { exit $global:LASTEXITCODE }
