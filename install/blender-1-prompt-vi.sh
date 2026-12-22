#!/bin/bash
# Blender in one prompt: let an AI assistant build 3D scenes and render them with Blender, project-level install (Vietnamese edition)
# Bộ cài MỘT DÒNG cho Mac / One-line installer for Mac (Apple chip only). Đọc trước khi chạy / read it before you run it.
#   mkdir my-blender && cd my-blender && curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt-vi.sh -o install-blender.sh   (tải về, ĐỌC, rồi chạy: bash install-blender.sh)
# Làm gì / what it does (KHÔNG cần mật khẩu quản trị, KHÔNG đụng Python/ffmpeg/Blender của máy, KHÔNG sửa tệp cấu hình shell hay PATH, KHÔNG ghi vào ~/.gemini ~/.claude ~/.codex):
#   Chạy TRONG thư mục dự án của bạn (tạo một thư mục riêng, ví dụ my-blender, rồi cd vào). Mọi thứ nằm trong <dự-án>/.blender-ai:
#   1. tải skill (zip) và kiểm mã sha256                                  -> .blender-ai/goi/
#   2. tải Blender 5.3.1 bản chính thức (download.blender.org, khoảng 360 MB), kiểm sha256 -> .blender-ai/blender/Blender.app
#   3. tải uv 0.13.8 (astral.sh, GitHub) kiểm sha256                       -> .blender-ai/bin/uv
#   4. uv lấy Python 3.12 riêng + venv + numpy, Pillow, opencv-python-headless -> .blender-ai/python, venv
#   5. tải ffmpeg + ffprobe 9.1 bản tĩnh (ffmpeg.martin-riedl.de) kiểm sha256 -> .blender-ai/bin
#   6. kiểm lần cuối (ffmpeg, Python, Blender chạy được)
#   7. chạy install.py của skill: chép skill vào <dự-án>/.claude/skills và .agents/skills, viết CLAUDE.md / AGENTS.md (không đè tệp có sẵn)
# Chỉ Mac chip Apple (M1 trở lên): Blender 5.3 không có bản cho Mac Intel.
# Tuỳ chọn / options (đặt trước chữ bash):  BLENDER_1P_THAY=1 (thay skill cùng tên khác bản)
#   BLENDER_1P_DU_AN=<thư mục> (dự án, mặc định thư mục hiện tại)   BLENDER_1P_HOME=<thư mục> (thay cho <dự-án>/.blender-ai)
#   BLENDER_1P_ZIP=<tệp zip cục bộ> (dùng zip skill đã có thay vì tải)   BLENDER_1P_ZIP_SHA=<sha256 của zip đó> (nếu có thì kiểm)
#   BLENDER_1P_BO_BLENDER=1  CHỈ ĐỂ THỬ NGHIỆM của người viết bộ cài: bỏ qua bước tải Blender. Đừng dùng.
# Gỡ / uninstall: xoá thư mục .blender-ai, .claude/skills/blender-1-prompt và .agents/skills/blender-1-prompt trong dự án (và CLAUDE.md / AGENTS.md nếu bộ cài đã viết).

main() {
set -u
NGON="vi"
SLUG="blender-1-prompt"
PHIEN="1.0.0"
ZIP_URL="https://github.com/qminhhp/minhdigital-skills/releases/download/blender-1-prompt-vi-v1.0.0/blender-1-prompt-vi-v1.0.0.zip"
ZIP_SHA="3453d43315701778933e07cf8adf9d2dc570cd43e6186c3256d40f0435921018"
URL_SH="https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt-vi.sh"
FILE_SH="install-blender.sh"
BL_VER="5.3.1"
BL_FILE="blender-5.3.1-macos-arm64.dmg"
BL_URL="https://download.blender.org/release/Blender5.3/$BL_FILE"
BL_SHA="06033f8b57a87dc29cd93ad0046cb9b8aabfdcc7f03414bf31d652670da7288f"
BL_SHA_URL="https://download.blender.org/release/Blender5.3/blender-5.3.1.sha256"
UV_VER="0.13.8"
UV_SHA_ARM="6b71028a6b904f2ae3340ef52e595512de807d06c0a20eaef2f692581b246558"
FF_VER="9.1"
FF_ARM="https://ffmpeg.martin-riedl.de/download/macos/arm64/1795207104_9.1"
FF_SHA_ARM="1f66e9a690a7f1c9e60b012379f8869c11818d1797f45b21dbb2f2564ba61ae1"
FP_SHA_ARM="6ef2df5f575042923a28537ab37adf936f28bf3e7b85de23a1447ed447ec1dbd"

m() { if [ "$NGON" = "en" ]; then printf '%s\n' "$2"; else printf '%s\n' "$1"; fi; }
buoc() { printf '\n[%s/7] %s\n' "$1" "$(m "$2" "$3")"; }
GOIY_MANG=0
loi() {
  printf '\n%s\n' "$(m "CHƯA CÀI XONG. $1" "NOT INSTALLED YET. $2")" >&2
  if [ "$GOIY_MANG" = "1" ]; then
    printf '%s\n' "$(m "Cách gỡ: kiểm mạng (mở thử một trang web), rồi dán lại ĐÚNG dòng lệnh cũ. Phần đã tải được giữ lại, không tải lại từ đầu." "What to do: check your internet (open any web page), then paste the SAME command again. What was already downloaded is kept.")" >&2
    printf '%s\n' "$(m "Vẫn lỗi: chụp màn hình Terminal này gửi người hướng dẫn." "Still failing: take a screenshot of this Terminal window and send it to whoever helps you.")" >&2
  fi
  exit 1
}
# con <giây> lệnh... : chạy lệnh có hạn cứng / run a command with a hard time limit
con() { perl -e 'alarm shift; exec @ARGV' "$@"; }

T0=$(date +%s)
TAI_BYTE=0
MONTADO=0
TAM=""
KHOA=""
unset PYTHONHOME PYTHONPATH
PROJ="${BLENDER_1P_DU_AN:-$PWD}"
PROJ="$(cd "$PROJ" 2>/dev/null && pwd -P)" || loi "Thư mục dự án không tồn tại." "The project folder does not exist."
if [ "$PROJ" = "$(cd "$HOME" && pwd -P)" ] || [ "$PROJ" = "/" ]; then
  loi "Đừng chạy trong thư mục Home. Tạo thư mục riêng: mkdir my-blender && cd my-blender rồi dán lại dòng lệnh." "Do not run this in your Home folder. Make a folder of its own: mkdir my-blender && cd my-blender and paste the command again."
fi
NHA="${BLENDER_1P_HOME:-$PROJ/.blender-ai}"
PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"

m "=== Cài skill Blender 1 prompt ($SLUG, bản $PHIEN) vào dự án $PROJ ===" "=== Installing the Blender in one prompt skill ($SLUG, version $PHIEN) into the project $PROJ ==="
m "Môi trường riêng nằm trong $NHA, skill nằm trong $PROJ/.claude/skills và $PROJ/.agents/skills. Không cần mật khẩu, không đụng Python, ffmpeg hay Blender sẵn có của máy." "The private runtime goes into $NHA, the skill into $PROJ/.claude/skills and $PROJ/.agents/skills. No password, the computer's own Python, ffmpeg or Blender are not touched."

[ "$(uname -s)" = "Darwin" ] || loi "Dòng lệnh này dành cho Mac. Trên Windows dùng dòng lệnh PowerShell trong README." "This command is for Mac. On Windows use the PowerShell command in the README."
if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = "1" ]; then KT=arm64; else KT=x86_64; fi
MACV=$(sw_vers -productVersion 2>/dev/null || echo 0)
m "Máy: macOS $MACV, chip $KT" "Computer: macOS $MACV, chip $KT"
if [ "$KT" != "arm64" ]; then
  loi "Máy này là Mac Intel. Blender 5.3 chỉ có bản cho Mac chip Apple (M1 trở lên), không có bản cho Mac Intel nên không cài được ở đây. Hãy dùng máy Mac chip Apple hoặc máy Windows." "This is an Intel Mac. Blender 5.3 is only built for Apple-chip Macs (M1 or newer) and has no Intel Mac version, so it cannot be installed here. Use an Apple-chip Mac or a Windows computer."
fi
TRONG=$(df -Pk "$PROJ" 2>/dev/null | awk 'NR==2{print int($4/1024)}')
if [ -n "${TRONG:-}" ] && [ "$TRONG" -lt 3072 ]; then
  loi "Ổ đĩa chứa thư mục dự án chỉ còn khoảng ${TRONG} MB trống, cần ít nhất 3 GB. Dọn bớt rồi chạy lại." "Only about ${TRONG} MB free on the disk that holds the project folder, at least 3 GB is needed. Free some space and run again."
fi

mkdir -p "$NHA/bin" "$NHA/tai" "$NHA/goi" || loi "Không tạo được thư mục $NHA." "Cannot create the folder $NHA."
KHOA="$NHA/tai/.dang-cai"
if ! mkdir "$KHOA" 2>/dev/null; then
  if [ -n "$(find "$KHOA" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then rm -rf "$KHOA"; mkdir "$KHOA"; else
    KHOA=""
    loi "Đang có một lần cài khác chạy (hoặc vừa bị tắt ngang dưới 30 phút). Đợi nó xong rồi chạy lại." "Another install is running (or was cut off less than 30 minutes ago). Wait for it, then run again."
  fi
fi
TAM=$(mktemp -d "${TMPDIR:-/tmp}/blender-1p-cai.XXXXXX") || loi "Không tạo được thư mục tạm." "Cannot create a temporary folder."
don_dep() {
  if [ "$MONTADO" = "1" ]; then hdiutil detach "$TAM/mnt" -force >/dev/null 2>&1; MONTADO=0; fi
  [ -n "$TAM" ] && rm -rf "$TAM"
  [ -n "$KHOA" ] && rm -rf "$KHOA"
  return 0
}
trap don_dep EXIT
trap 'printf "\n%s\n" "$(m "Đã dừng giữa chừng. Dán lại dòng lệnh để làm tiếp." "Stopped half way. Paste the command again to continue.")"; exit 130' INT TERM

sha_ok() { [ -f "$1" ] && [ "$(shasum -a 256 "$1" | awk '{print $1}')" = "$2" ]; }
# tai <url> <tệp đích> <sha256> <tên cho người đọc>
tai() {
  if sha_ok "$2" "$3"; then m "  $4: đã có, không tải lại." "  $4: already here, not downloaded again."; return 0; fi
  m "  Đang tải $4..." "  Downloading $4..."
  local n=0 rc
  while [ $n -lt 3 ]; do
    n=$((n+1))
    curl -fL --progress-bar --connect-timeout 20 --retry 2 --retry-delay 3 --speed-time 60 --speed-limit 2000 -C - -o "$2.part" "$1"; rc=$?
    if [ $rc -eq 33 ] || [ $rc -eq 36 ] || [ $rc -eq 22 ]; then rm -f "$2.part"; fi
    if [ $rc -eq 0 ]; then break; fi
    m "  (tải lỗi, mã $rc, thử lại lần $n/3...)" "  (download failed, code $rc, retry $n/3...)"
    sleep 3
  done
  if [ $rc -ne 0 ]; then
    loi "Không tải được $4 (mạng chập chờn hoặc mất mạng, mã lỗi curl $rc)." "Could not download $4 (internet unstable or offline, curl error $rc)."
  fi
  if ! sha_ok "$2.part" "$3"; then
    rm -f "$2.part"
    loi "Tệp $4 tải về bị hỏng (mã kiểm sha256 không khớp). Đã xoá bản hỏng." "The downloaded $4 is damaged (sha256 does not match). The damaged copy was deleted."
  fi
  mv -f "$2.part" "$2"
  TAI_BYTE=$((TAI_BYTE + $(wc -c < "$2")))
}

# ---------- 1. bộ skill
GOIY_MANG=1
buoc 1 "Đang tải skill..." "Downloading the skill..."
if [ -n "${BLENDER_1P_ZIP:-}" ]; then
  ZIP="$BLENDER_1P_ZIP"
  [ -f "$ZIP" ] || loi "Không thấy tệp zip skill $ZIP." "The skill zip file $ZIP was not found."
  if [ -n "${BLENDER_1P_ZIP_SHA:-}" ]; then
    sha_ok "$ZIP" "$(printf '%s' "$BLENDER_1P_ZIP_SHA" | tr 'A-F' 'a-f')" || loi "Zip skill cục bộ có mã sha256 không khớp BLENDER_1P_ZIP_SHA." "The local skill zip does not match the sha256 given in BLENDER_1P_ZIP_SHA."
    m "  Dùng zip cục bộ $ZIP (đã kiểm sha256)." "  Using the local zip $ZIP (sha256 checked)."
  else
    m "  CẢNH BÁO: zip cục bộ, không kiểm sha256." "  WARNING: local zip, sha256 not checked."
  fi
else
  ZIP="$NHA/tai/${ZIP_URL##*/}"
  tai "$ZIP_URL" "$ZIP" "$ZIP_SHA" "$(m "skill" "the skill") ${ZIP_URL##*/}"
fi
GOI="$NHA/goi/$SLUG-v$PHIEN"
rm -rf "$GOI.moi"; mkdir -p "$GOI.moi"
unzip -q -o "$ZIP" -d "$GOI.moi" || loi "Không giải nén được skill." "Could not unzip the skill."
[ -f "$GOI.moi/$SLUG/install.py" ] || loi "Skill tải về thiếu tệp install.py." "The downloaded skill is missing install.py."
rm -rf "$GOI"; mv "$GOI.moi" "$GOI"
m "  Đã giải nén vào $GOI/$SLUG" "  Unzipped into $GOI/$SLUG"

# ---------- 2. Blender
buoc 2 "Đang chuẩn bị Blender $BL_VER (bản chính thức, riêng cho dự án này)..." "Preparing Blender $BL_VER (the official build, for this project only)..."
BLAPP="$NHA/blender/Blender.app"
BL="$BLAPP/Contents/MacOS/Blender"
# Bản Blender đọc từ Info.plist (tức thì, không chạy Blender): lần chạy ĐẦU của Blender.app có thể lâu vài phút vì macOS quét cả gói 1 GB
bl_plist() { [ -x "$BL" ] && [ "$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$BLAPP/Contents/Info.plist" 2>/dev/null)" = "$BL_VER" ]; }
bl_ok() { bl_plist && [ -f "$NHA/blender/.da-chay-$BL_VER" ]; }
# Chạy thử Blender NỀN (macOS quét trong lúc ta cài uv, Python, ffmpeg); bước 6 chờ kết quả
bl_khoi_dong() { rm -f "$NHA/tai/blender-version.txt"; ( con 1500 "$BL" --version > "$NHA/tai/blender-version.txt" 2>&1 ) & BL_NEN=$!; }
BL_NEN=""
if [ "${BLENDER_1P_BO_BLENDER:-}" = "1" ]; then
  m "  (chế độ thử của người viết bộ cài: bỏ qua Blender)" "  (installer-author test mode: Blender skipped)"
elif bl_ok; then
  m "  Blender $BL_VER đã có, không tải lại." "  Blender $BL_VER is already here, not downloaded again."
elif bl_plist; then
  m "  Blender $BL_VER đã tải, chưa chạy thử xong lần nào: chạy thử lại ở nền." "  Blender $BL_VER is already downloaded but has not finished a test run yet: testing it again in the background."
  bl_khoi_dong
else
  m "  Blender nặng khoảng 360 MB, có thể mất vài phút. Đừng tắt cửa sổ này." "  Blender is about 360 MB, this may take a few minutes. Do not close this window."
  OFF=$(curl -fsSL --connect-timeout 15 --max-time 30 "$BL_SHA_URL" 2>/dev/null | awk -v f="$BL_FILE" '{n=$2; sub(/^\*/, "", n); if (n == f) print tolower($1)}' | head -n 1)
  if [ -z "$OFF" ]; then
    m "  Không tải được tệp mã sha256 chính thức của Blender; dùng mã đã nhúng sẵn trong bộ cài." "  Could not fetch Blender's official sha256 list; using the checksum built into this installer."
  elif [ "$OFF" != "$BL_SHA" ]; then
    GOIY_MANG=0
    loi "Mã sha256 chính thức của Blender trên download.blender.org KHÁC mã trong bộ cài (nghi tệp bị đổi hoặc bộ cài đã cũ). Dừng để an toàn, không tải." "Blender's official sha256 on download.blender.org DIFFERS from the one in this installer (the file may have been changed, or this installer is out of date). Stopping to be safe, nothing was downloaded."
  else
    m "  Mã sha256 nhúng sẵn khớp với tệp chính thức của Blender." "  The built-in checksum matches Blender's official list."
  fi
  DMG="$NHA/tai/$BL_FILE"
  tai "$BL_URL" "$DMG" "$BL_SHA" "Blender $BL_VER ($(m "khoảng 360 MB" "about 360 MB"))"
  m "  Đang giải Blender (chép Blender.app, khoảng 1 phút)..." "  Unpacking Blender (copying Blender.app, about a minute)..."
  mkdir -p "$NHA/blender" "$TAM/mnt"
  printf 'Y\n' | hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$TAM/mnt" "$DMG" >/dev/null 2>&1 || loi "Không mở được tệp Blender đã tải (.dmg)." "Could not open the downloaded Blender disk image (.dmg)."
  MONTADO=1
  [ -d "$TAM/mnt/Blender.app" ] || loi "Tệp Blender tải về không có Blender.app bên trong." "The downloaded Blender image has no Blender.app inside."
  rm -rf "$BLAPP.moi"
  ditto "$TAM/mnt/Blender.app" "$BLAPP.moi" || loi "Không chép được Blender.app (ổ đĩa đầy?)." "Could not copy Blender.app (disk full?)."
  hdiutil detach "$TAM/mnt" -quiet >/dev/null 2>&1 || hdiutil detach "$TAM/mnt" -force >/dev/null 2>&1
  MONTADO=0
  rm -rf "$BLAPP"; mv "$BLAPP.moi" "$BLAPP"
  xattr -dr com.apple.quarantine "$BLAPP" >/dev/null 2>&1 || true
  bl_plist || loi "Blender tải về không đúng bản $BL_VER." "The downloaded Blender is not version $BL_VER."
  rm -f "$DMG"
  m "  macOS đang kiểm Blender lần đầu ở nền (máy chậm hoặc bận có thể mất vài phút); bộ cài làm tiếp các bước sau trong lúc chờ." "  macOS is checking Blender for the first time in the background (a few minutes on a slow or busy computer); the installer goes on with the next steps meanwhile."
  bl_khoi_dong
  m "  Đã có Blender $BL_VER trong $NHA/blender." "  Blender $BL_VER is ready in $NHA/blender."
fi

# ---------- 3. uv
buoc 3 "Đang tải uv (công cụ lấy Python riêng)..." "Downloading uv (the tool that fetches a private Python)..."
UV="$NHA/bin/uv"
if [ -x "$UV" ] && "$UV" --version 2>/dev/null | grep -q " $UV_VER"; then
  m "  uv $UV_VER: đã có, không tải lại." "  uv $UV_VER: already here, not downloaded again."
else
  UVT="uv-aarch64-apple-darwin"
  tai "https://github.com/astral-sh/uv/releases/download/$UV_VER/$UVT.tar.gz" "$NHA/tai/$UVT-$UV_VER.tar.gz" "$UV_SHA_ARM" "uv $UV_VER"
  tar -xzf "$NHA/tai/$UVT-$UV_VER.tar.gz" -C "$TAM" || loi "Không giải nén được uv." "Could not unpack uv."
  cp -f "$TAM/$UVT/uv" "$TAM/$UVT/uvx" "$NHA/bin/" && chmod +x "$NHA/bin/uv" "$NHA/bin/uvx"
  "$UV" --version >/dev/null 2>&1 || loi "uv tải về không chạy được trên máy này." "The downloaded uv does not run on this computer."
  rm -f "$NHA/tai/$UVT-$UV_VER.tar.gz"
  m "  Đã có uv $UV_VER." "  uv $UV_VER is ready."
fi
export UV_PYTHON_INSTALL_DIR="$NHA/python" UV_CACHE_DIR="$NHA/cache/uv" UV_PYTHON_PREFERENCE=only-managed UV_NO_CONFIG=1
export UV_TOOL_DIR="$NHA/uv-tools" UV_TOOL_BIN_DIR="$NHA/bin" UV_NO_MODIFY_PATH=1 UV_PYTHON_BIN_DIR="$NHA/python/bin"

# ---------- 4. Python riêng + venv + numpy, Pillow, opencv
buoc 4 "Đang chuẩn bị Python 3.12 riêng (chỉ cho skill này)..." "Preparing a private Python 3.12 (for this skill only)..."
VPY="$NHA/venv/bin/python"
if [ -x "$VPY" ] && "$VPY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
  m "  Python riêng đã có ($("$VPY" -c 'import platform; print(platform.python_version())')), giữ nguyên." "  The private Python is already here ($("$VPY" -c 'import platform; print(platform.python_version())')), kept."
else
  if [ -e "$NHA/venv" ]; then
    CU="$NHA/venv-cu-$(date +%Y%m%d-%H%M%S)"; mv "$NHA/venv" "$CU"
    m "  Môi trường cũ dùng Python dưới 3.10 hoặc hỏng: đổi tên thành $CU (không xoá)." "  The old environment had Python below 3.10 or was broken: renamed to $CU (not deleted)."
  fi
  m "  Đang tải Python 3.12 (khoảng 25 MB)..." "  Downloading Python 3.12 (about 25 MB)..."
  "$UV" python install --no-bin 3.12 || loi "Không tải được Python 3.12 (mạng hỏng, hoặc thư mục dự án nằm trên ổ USB/exFAT/FAT32 không hỗ trợ liên kết: hãy chuyển dự án sang ổ trong của máy)." "Could not set up Python 3.12 (the internet failed, or the project folder is on a USB stick or an exFAT/FAT32 drive that cannot make links: move the project to the computer's own drive)."
  "$UV" venv --seed -q --python 3.12 "$NHA/venv" || loi "Không tạo được môi trường Python riêng." "Could not create the private Python environment."
fi
m "  Lần đầu có thể chờ vài phút: macOS kiểm chữ ký thư viện numpy/opencv mới. Đừng tắt cửa sổ này." "  The first time may take a few minutes: macOS checks the signature of the new numpy/opencv libraries. Do not close this window."
if "$VPY" -c 'import numpy, PIL, cv2' 2>/dev/null; then
  m "  numpy, Pillow, opencv đã có, giữ nguyên." "  numpy, Pillow and opencv are already here, kept."
else
  m "  Đang cài numpy (tính toán), Pillow (ảnh), opencv-python-headless (xử lý khung hình)..." "  Installing numpy (math), Pillow (images) and opencv-python-headless (frame processing)..."
  "$UV" pip install -q --python "$VPY" numpy pillow opencv-python-headless || loi "Không cài được numpy, Pillow, opencv." "Could not install numpy, Pillow and opencv."
  "$VPY" -c 'import numpy, PIL, cv2' 2>/dev/null || loi "Cài xong nhưng numpy, Pillow, opencv không nạp được." "Installed, but numpy, Pillow and opencv fail to load."
fi
"$UV" cache clean -q >/dev/null 2>&1 || true   # bộ nhớ đệm tải về không cần nữa (môi trường đã cài xong không phụ thuộc nó)
rm -rf "$NHA/cache"

# ---------- 5. ffmpeg + ffprobe
buoc 5 "Đang chuẩn bị ffmpeg (máy ghép khung hình thành video)..." "Preparing ffmpeg (it joins the frames into a video)..."
if "$NHA/bin/ffmpeg" -version >/dev/null 2>&1 && "$NHA/bin/ffprobe" -version >/dev/null 2>&1; then
  m "  ffmpeg đã có ($("$NHA/bin/ffmpeg" -version | head -1 | awk '{print $3}')), không tải lại." "  ffmpeg is already here ($("$NHA/bin/ffmpeg" -version | head -1 | awk '{print $3}')), not downloaded again."
else
  for t in ffmpeg ffprobe; do
    if [ $t = ffmpeg ]; then S="$FF_SHA_ARM"; else S="$FP_SHA_ARM"; fi
    tai "$FF_ARM/$t.zip" "$NHA/tai/$t-$FF_VER-$KT.zip" "$S" "$t $FF_VER ($(m "khoảng 30 MB" "about 30 MB"))"
    unzip -q -o "$NHA/tai/$t-$FF_VER-$KT.zip" -d "$TAM/ff" || loi "Không giải nén được $t." "Could not unzip $t."
    mv -f "$TAM/ff/$t" "$NHA/bin/$t" && chmod +x "$NHA/bin/$t"
    "$NHA/bin/$t" -version >/dev/null 2>&1 || loi "$t tải về không chạy được trên máy này (macOS quá cũ?)." "The downloaded $t does not run on this computer (macOS too old?)."
    rm -f "$NHA/tai/$t-$FF_VER-$KT.zip"
  done
  m "  Đã có ffmpeg $FF_VER trong $NHA/bin." "  ffmpeg $FF_VER is ready in $NHA/bin."
fi

# ---------- 6. kiểm lần cuối
buoc 6 "Kiểm lần cuối" "Final check"
m "  Lần đầu có thể chờ vài phút (macOS kiểm chữ ký thư viện), đừng tắt cửa sổ." "  The first time may take a few minutes (macOS checks the libraries' signature), do not close the window."
"$NHA/bin/ffmpeg" -hide_banner -f lavfi -i "color=c=black:s=64x64:d=0.2" -f null - >/dev/null 2>&1 && m "  ffmpeg chạy được." "  ffmpeg runs." || m "  !! ffmpeg không chạy thử được." "  !! ffmpeg failed the test run."
"$VPY" -c 'import numpy, PIL, cv2, sys; print("  Python %d.%d + numpy %s + Pillow %s + opencv %s" % (sys.version_info[0], sys.version_info[1], numpy.__version__, PIL.__version__, cv2.__version__))' || loi "Python riêng không nạp được thư viện." "The private Python cannot load its libraries."
if [ "${BLENDER_1P_BO_BLENDER:-}" = "1" ]; then
  m "  (chế độ thử: không kiểm Blender)" "  (test mode: Blender not checked)"
else
  if [ -n "$BL_NEN" ]; then
    m "  Đang chờ macOS kiểm xong Blender (lần đầu, tối đa 25 phút; đừng tắt cửa sổ này)..." "  Waiting for macOS to finish checking Blender (first time only, up to 25 minutes; do not close this window)..."
    wait "$BL_NEN" 2>/dev/null
    BLV=$(head -n 1 "$NHA/tai/blender-version.txt" 2>/dev/null)
  else
    BLV=$(con 600 "$BL" --version 2>/dev/null | head -n 1)
  fi
  case "$BLV" in *"Blender $BL_VER"*) printf '  %s\n' "$BLV"; : > "$NHA/blender/.da-chay-$BL_VER";;
    *) loi "Blender chưa chạy được (đọc được: ${BLV:-không có gì}). Nếu máy đang rất bận, đợi vài phút rồi chạy lại đúng lệnh cài: phần đã tải được giữ lại." "Blender did not start yet (read: ${BLV:-nothing}). If the computer is very busy, wait a few minutes and run the same install command again: everything downloaded is kept.";; esac
fi
m "  Cài lại hoặc sửa lỗi: dán lại đúng dòng lệnh này bất cứ lúc nào, thứ đã có không tải lại." "  Reinstall or repair: paste this same command again any time, nothing already here is downloaded again."

# ---------- 7. chép skill (install.py in CÀI XONG / INSTALLED ở cuối)
buoc 7 "Đang chép skill cho trợ lý AI..." "Copying the skill for the AI assistant..."
THEM=""
[ "${BLENDER_1P_THAY:-}" = "1" ] && THEM="--replace"
"$VPY" "$GOI/$SLUG/install.py" --project "$PROJ" --home "$NHA" --blender "$BL" $THEM
RC=$?
DT=$(( $(date +%s) - T0 ))
m "  Thời gian (cả 7 bước): $((DT/60)) phút $((DT%60)) giây; đã tải $((TAI_BYTE/1048576)) MB (chưa tính Python và thư viện do uv/pip tải)." "  Time (all 7 steps): $((DT/60)) min $((DT%60)) s; downloaded $((TAI_BYTE/1048576)) MB (not counting Python and libraries fetched by uv/pip)."
m "  Dung lượng thư mục $NHA: $(du -sh "$NHA" 2>/dev/null | awk '{print $1}')" "  Size of the folder $NHA: $(du -sh "$NHA" 2>/dev/null | awk '{print $1}')"
if [ $RC -eq 3 ]; then
  m "" ""
  m "CHƯA CHÉP SKILL vì máy đã có skill cùng tên khác bản (xem đường dẫn ở trên). Blender, Python, ffmpeg đã sẵn sàng." "SKILL NOT COPIED because a same-named skill of another version is already installed (see the path above). Blender, Python and ffmpeg are ready."
  m "Muốn THAY bằng bản mới (bản cũ được cất sang .blender-ai/sao-luu-skill, không mất), dán dòng này:" "To REPLACE it with the new version (the old one is moved to .blender-ai/sao-luu-skill, not lost), paste this line:"
  printf '  BLENDER_1P_THAY=1 bash %s   (%s)\n' "$FILE_SH" "$URL_SH"
  exit 3
fi
[ $RC -eq 0 ] || loi "Bước chép skill báo lỗi (mã $RC, xem dòng ở trên)." "The skill copy step failed (code $RC, see the lines above)."

}
main "$@"
