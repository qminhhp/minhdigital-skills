#!/bin/bash
# Video styles made with code: named styles for AI assistants, project-level install (Vietnamese edition)
# Bộ cài MỘT DÒNG cho Mac / One-line installer for Mac. Đọc trước khi chạy / read it before you run it.
#   mkdir video-styles && cd video-styles && curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.sh -o install-styles.sh   (tải về, ĐỌC, rồi chạy: bash install-styles.sh)
# Làm gì / what it does (KHÔNG cần mật khẩu quản trị, KHÔNG đụng Python/ffmpeg của máy, KHÔNG sửa tệp cấu hình shell, KHÔNG ghi vào ~/.gemini ~/.claude ~/.codex):
#   Chạy TRONG thư mục dự án của bạn (tạo một thư mục riêng, ví dụ video-styles, rồi cd vào). Mọi thứ nằm trong thư mục đó:
#   1. tải skill (zip) và kiểm mã sha256              -> <dự-án>/.video-3d/goi/
#   2. tải uv 0.13.8 (astral.sh, GitHub) kiểm sha256 -> <dự-án>/.video-3d/bin/uv
#   3. uv lấy Python 3.12 riêng + venv + Pillow, numpy, Playwright -> <dự-án>/.video-3d/python, venv
#   4. tải ffmpeg + ffprobe 9.1 bản tĩnh (ffmpeg.martin-riedl.de) kiểm sha256 -> <dự-án>/.video-3d/bin
#   5. trình duyệt: có Chrome hoặc Edge thì dùng luôn; chưa có thì tải Chromium riêng của Playwright -> <dự-án>/.video-3d/browsers
#   6. chép skill vào <dự-án>/.agents/skills/ (kiểu dự án của Antigravity) và viết AGENTS.md (không đè skill cùng tên khác bản, không đè AGENTS.md có sẵn)
# Tuỳ chọn / options (đặt trước chữ bash):  VIDEO_3D_THAY=1 (thay skill cùng tên khác bản)
#   VIDEO_3D_DU_AN=<thư mục> (dự án, mặc định thư mục hiện tại)   VIDEO_3D_HOME=<thư mục> (thay cho <dự-án>/.video-3d)
# Gỡ / uninstall: xoá thư mục .video-3d và .agents/skills/video-styles-vi trong dự án.

main() {
set -u
NGON="vi"
SLUG="video-styles-vi"
PHIEN="1.0.0"
ZIP_URL="https://github.com/qminhhp/minhdigital-skills/releases/download/video-styles-vi-v1.0.0/video-styles-vi-v1.0.0.zip"
ZIP_SHA="e90ebffa8021ccf3ff8365e548258668095a6e57ad6db5741db93472266fa7ac"
URL_SH="https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.sh"
UV_VER="0.13.8"
UV_SHA_ARM="6b71028a6b904f2ae3340ef52e595512de807d06c0a20eaef2f692581b246558"
UV_SHA_X86="a04c2ffeac28b2003a2c13caf538ab425fcd7def3e4a41571f4a8fb370a66af3"
FF_VER="9.1"
FF_ARM="https://ffmpeg.martin-riedl.de/download/macos/arm64/1795207104_9.1"
FF_X86="https://ffmpeg.martin-riedl.de/download/macos/amd64/1795212433_9.1"
FF_SHA_ARM="1f66e9a690a7f1c9e60b012379f8869c11818d1797f45b21dbb2f2564ba61ae1"
FP_SHA_ARM="6ef2df5f575042923a28537ab37adf936f28bf3e7b85de23a1447ed447ec1dbd"
FF_SHA_X86="35b3d82cccc2c1d644d49d15f5e57eb913a08ef68f798042c90eecec62c51f1e"
FP_SHA_X86="41ca7b7cba7992e33f1da3f1bf54db8ec103a4d387b1bfac3162062e8b1074ad"

m() { if [ "$NGON" = "en" ]; then printf '%s\n' "$2"; else printf '%s\n' "$1"; fi; }
buoc() { printf '\n[%s/7] %s\n' "$1" "$(m "$2" "$3")"; }
loi() {
  printf '\n%s\n' "$(m "CHƯA CÀI XONG. $1" "NOT INSTALLED YET. $2")" >&2
  printf '%s\n' "$(m "Cách gỡ: kiểm mạng (mở thử một trang web), rồi dán lại ĐÚNG dòng lệnh cũ. Phần đã tải được giữ lại, không tải lại từ đầu." "What to do: check your internet (open any web page), then paste the SAME command again. What was already downloaded is kept.")" >&2
  printf '%s\n' "$(m "Vẫn lỗi: chụp màn hình Terminal này gửi người hướng dẫn." "Still failing: take a screenshot of this Terminal window and send it to whoever helps you.")" >&2
  exit 1
}

T0=$(date +%s)
TAI_BYTE=0
PROJ="${VIDEO_3D_DU_AN:-$PWD}"
PROJ="$(cd "$PROJ" 2>/dev/null && pwd -P)" || loi "Thư mục dự án không tồn tại." "The project folder does not exist."
if [ "$PROJ" = "$(cd "$HOME" && pwd -P)" ] || [ "$PROJ" = "/" ]; then
  loi "Đừng chạy trong thư mục Home. Tạo thư mục riêng: mkdir video-styles && cd video-styles rồi dán lại dòng lệnh." "Do not run this in your Home folder. Make a folder of its own: mkdir video-styles && cd video-styles and paste the command again."
fi
NHA="${VIDEO_3D_HOME:-$PROJ/.video-3d}"
PATH="/usr/bin:/bin:/usr/sbin:/sbin:$PATH"

m "=== Cài skill video theo phong cách ($SLUG, bản $PHIEN) vào dự án $PROJ ===" "=== Installing the video styles skill ($SLUG, version $PHIEN) into the project $PROJ ==="
m "Môi trường riêng nằm trong $NHA, skill nằm trong $PROJ/.agents/skills. Không cần mật khẩu, không đụng Python hay ffmpeg sẵn có của máy." "The private runtime goes into $NHA, the skill into $PROJ/.agents/skills. No password, the computer's own Python or ffmpeg are not touched."

[ "$(uname -s)" = "Darwin" ] || loi "Dòng lệnh này dành cho Mac. Trên Windows dùng dòng lệnh PowerShell trong README." "This command is for Mac. On Windows use the PowerShell command in the README."
if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = "1" ]; then KT=arm64; else KT=x86_64; fi
case "${VIDEO_3D_KT:-}" in arm64|x86_64) KT="$VIDEO_3D_KT";; esac   # chỉ để thử bản Intel trên máy chip Apple (Rosetta)
MACV=$(sw_vers -productVersion 2>/dev/null || echo 0)
case "$MACV" in 10.*) m "LƯU Ý: macOS $MACV cũ, có thể ffmpeg không chạy. Nên dùng macOS 11 trở lên." "NOTE: macOS $MACV is old, ffmpeg may not run. macOS 11 or newer is recommended.";; esac
m "Máy: macOS $MACV, chip $KT" "Computer: macOS $MACV, chip $KT"
TRONG=$(df -Pk "$HOME" 2>/dev/null | awk 'NR==2{print int($4/1024)}')
if [ -n "${TRONG:-}" ] && [ "$TRONG" -lt 1500 ]; then
  loi "Ổ đĩa chỉ còn khoảng ${TRONG} MB trống, cần ít nhất 1,5 GB. Dọn bớt rồi chạy lại." "Only about ${TRONG} MB free on disk, at least 1.5 GB is needed. Free some space and run again."
fi

mkdir -p "$NHA/bin" "$NHA/tai" "$NHA/goi" || loi "Không tạo được thư mục $NHA." "Cannot create the folder $NHA."
KHOA="$NHA/tai/.dang-cai"
if ! mkdir "$KHOA" 2>/dev/null; then
  if [ -n "$(find "$KHOA" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then rm -rf "$KHOA"; mkdir "$KHOA"; else
    loi "Đang có một lần cài khác chạy (hoặc vừa bị tắt ngang dưới 30 phút). Đợi nó xong rồi chạy lại." "Another install is running (or was cut off less than 30 minutes ago). Wait for it, then run again."
  fi
fi
TAM=$(mktemp -d "${TMPDIR:-/tmp}/video-3d-cai.XXXXXX") || loi "Không tạo được thư mục tạm." "Cannot create a temporary folder."
trap 'rm -rf "$TAM" "$KHOA"' EXIT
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
buoc 1 "Đang tải skill..." "Downloading the skill..."
ZIP="$NHA/tai/$SLUG-v$PHIEN.zip"
tai "$ZIP_URL" "$ZIP" "$ZIP_SHA" "$(m "skill" "the skill") $SLUG-v$PHIEN.zip"
GOI="$NHA/goi/$SLUG-v$PHIEN"
rm -rf "$GOI.moi"; mkdir -p "$GOI.moi"
unzip -q -o "$ZIP" -d "$GOI.moi" || loi "Không giải nén được skill." "Could not unzip the skill."
[ -f "$GOI.moi/$SLUG/install.py" ] || loi "Skill tải về thiếu tệp install.py." "The downloaded skill is missing install.py."
rm -rf "$GOI"; mv "$GOI.moi" "$GOI"
m "  Đã giải nén vào $GOI/$SLUG" "  Unzipped into $GOI/$SLUG"

# ---------- 2. uv
buoc 2 "Đang tải uv (công cụ lấy Python riêng)..." "Downloading uv (the tool that fetches a private Python)..."
UV="$NHA/bin/uv"
if [ -x "$UV" ] && "$UV" --version 2>/dev/null | grep -q " $UV_VER"; then
  m "  uv $UV_VER: đã có, không tải lại." "  uv $UV_VER: already here, not downloaded again."
else
  if [ "$KT" = arm64 ]; then UVT="uv-aarch64-apple-darwin"; UVS="$UV_SHA_ARM"; else UVT="uv-x86_64-apple-darwin"; UVS="$UV_SHA_X86"; fi
  tai "https://github.com/astral-sh/uv/releases/download/$UV_VER/$UVT.tar.gz" "$NHA/tai/$UVT-$UV_VER.tar.gz" "$UVS" "uv $UV_VER"
  tar -xzf "$NHA/tai/$UVT-$UV_VER.tar.gz" -C "$TAM" || loi "Không giải nén được uv." "Could not unpack uv."
  cp -f "$TAM/$UVT/uv" "$TAM/$UVT/uvx" "$NHA/bin/" && chmod +x "$NHA/bin/uv" "$NHA/bin/uvx"
  "$UV" --version >/dev/null 2>&1 || loi "uv tải về không chạy được trên máy này." "The downloaded uv does not run on this computer."
  rm -f "$NHA/tai/$UVT-$UV_VER.tar.gz"
  m "  Đã có uv $UV_VER." "  uv $UV_VER is ready."
fi
export UV_PYTHON_INSTALL_DIR="$NHA/python" UV_CACHE_DIR="$NHA/cache/uv" UV_PYTHON_PREFERENCE=only-managed UV_NO_CONFIG=1
export UV_TOOL_DIR="$NHA/uv-tools" UV_TOOL_BIN_DIR="$NHA/bin" UV_NO_MODIFY_PATH=1 UV_PYTHON_BIN_DIR="$NHA/python/bin"

# ---------- 3. Python riêng + venv + Pillow, numpy, Playwright
buoc 3 "Đang chuẩn bị Python 3.12 riêng (chỉ cho skill này)..." "Preparing a private Python 3.12 (for this skill only)..."
VPY="$NHA/venv/bin/python"
if [ -x "$VPY" ] && "$VPY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
  m "  Python riêng đã có ($("$VPY" -c 'import platform; print(platform.python_version())')), giữ nguyên." "  The private Python is already here ($("$VPY" -c 'import platform; print(platform.python_version())')), kept."
else
  if [ -e "$NHA/venv" ]; then
    CU="$NHA/venv-cu-$(date +%Y%m%d-%H%M%S)"; mv "$NHA/venv" "$CU"
    m "  Môi trường cũ dùng Python dưới 3.10 hoặc hỏng: đổi tên thành $CU (không xoá)." "  The old environment had Python below 3.10 or was broken: renamed to $CU (not deleted)."
  fi
  m "  Đang tải Python 3.12 (khoảng 25 MB)..." "  Downloading Python 3.12 (about 25 MB)..."
  "$UV" python install --no-bin 3.12 || loi "Không tải được Python 3.12." "Could not download Python 3.12."
  "$UV" venv --seed -q --python 3.12 "$NHA/venv" || loi "Không tạo được môi trường Python riêng." "Could not create the private Python environment."
fi
m "  Lần đầu có thể chờ vài phút: macOS kiểm chữ ký thư viện numpy/Pillow mới. Đừng tắt cửa sổ này." "  The first time may take a few minutes: macOS checks the signature of the new numpy/Pillow libraries. Do not close this window."
if "$VPY" -c 'import PIL, numpy, playwright' 2>/dev/null; then
  m "  Pillow, numpy, Playwright đã có, giữ nguyên." "  Pillow, numpy and Playwright are already here, kept."
else
  m "  Đang cài Pillow (vẽ chữ), numpy (xử lý âm thanh), Playwright (điều khiển trình duyệt)..." "  Installing Pillow (text), numpy (audio) and Playwright (browser control)..."
  "$UV" pip install -q --python "$VPY" pillow numpy playwright || loi "Không cài được Pillow, numpy, Playwright." "Could not install Pillow, numpy and Playwright."
fi
"$UV" cache clean -q >/dev/null 2>&1 || true   # bộ nhớ đệm tải về không cần nữa (môi trường đã cài xong không phụ thuộc nó)

# ---------- 4. ffmpeg + ffprobe
buoc 4 "Đang chuẩn bị ffmpeg (máy cắt ghép video)..." "Preparing ffmpeg (the video cutting tool)..."
if "$NHA/bin/ffmpeg" -version >/dev/null 2>&1 && "$NHA/bin/ffprobe" -version >/dev/null 2>&1; then
  m "  ffmpeg đã có ($("$NHA/bin/ffmpeg" -version | head -1 | awk '{print $3}')), không tải lại." "  ffmpeg is already here ($("$NHA/bin/ffmpeg" -version | head -1 | awk '{print $3}')), not downloaded again."
else
  if [ "$KT" = arm64 ]; then FB="$FF_ARM"; S1="$FF_SHA_ARM"; S2="$FP_SHA_ARM"; else FB="$FF_X86"; S1="$FF_SHA_X86"; S2="$FP_SHA_X86"; fi
  for t in ffmpeg ffprobe; do
    if [ $t = ffmpeg ]; then S="$S1"; else S="$S2"; fi
    tai "$FB/$t.zip" "$NHA/tai/$t-$FF_VER-$KT.zip" "$S" "$t $FF_VER ($(m "khoảng 30 MB" "about 30 MB"))"
    unzip -q -o "$NHA/tai/$t-$FF_VER-$KT.zip" -d "$TAM/ff" || loi "Không giải nén được $t." "Could not unzip $t."
    mv -f "$TAM/ff/$t" "$NHA/bin/$t" && chmod +x "$NHA/bin/$t"
    "$NHA/bin/$t" -version >/dev/null 2>&1 || loi "$t tải về không chạy được trên máy này (macOS quá cũ?)." "The downloaded $t does not run on this computer (macOS too old?)."
    rm -f "$NHA/tai/$t-$FF_VER-$KT.zip"
  done
  m "  Đã có ffmpeg $FF_VER trong $NHA/bin." "  ffmpeg $FF_VER is ready in $NHA/bin."
fi

# ---------- 5. trình duyệt (Chrome/Edge có sẵn thì dùng, không thì Chromium riêng)
buoc 5 "Đang kiểm trình duyệt (để vẽ khung hình)..." "Checking the browser (it draws the frames)..."
"$VPY" "$GOI/$SLUG/install.py" --trinh-duyet --nha "$NHA" || loi "Chưa có trình duyệt. Cài Google Chrome (google.com/chrome) rồi dán lại dòng lệnh." "No browser yet. Install Google Chrome (google.com/chrome), then paste the command again."

# ---------- 6. kiểm lần cuối
buoc 6 "Kiểm lần cuối" "Final check"
m "  Lần đầu có thể chờ vài phút (macOS kiểm chữ ký thư viện), đừng tắt cửa sổ." "  The first time may take a few minutes (macOS checks the libraries' signature), do not close the window."
"$NHA/bin/ffmpeg" -hide_banner -f lavfi -i "color=c=black:s=64x64:d=0.2" -f null - >/dev/null 2>&1 && m "  ffmpeg chạy được." "  ffmpeg runs." || m "  !! ffmpeg không chạy thử được." "  !! ffmpeg failed the test run."
"$VPY" -c 'import PIL, numpy, playwright, sys; print("  Python %d.%d + Pillow %s + numpy %s + Playwright" % (sys.version_info[0], sys.version_info[1], PIL.__version__, numpy.__version__))'
m "  Cài lại hoặc sửa lỗi: dán lại đúng dòng lệnh này bất cứ lúc nào, thứ đã có không tải lại." "  Reinstall or repair: paste this same command again any time, nothing already here is downloaded again."
# ---------- 7. chép skill (in CÀI XONG ở cuối)
buoc 7 "Đang chép skill cho trợ lý AI..." "Copying the skill for the AI assistant..."
THEM=""
[ "${VIDEO_3D_THAY:-}" = "1" ] && THEM="--thay"
VIDEO_3D_HOME="$NHA" "$VPY" "$GOI/$SLUG/install.py" --vao-du-an "$PROJ" --nha "$NHA" --mot-dong $THEM
RC=$?
DT=$(( $(date +%s) - T0 ))
m "  Thời gian (cả 7 bước): $((DT/60)) phút $((DT%60)) giây; đã tải $((TAI_BYTE/1048576)) MB (chưa tính Python và thư viện do uv/pip tải)." "  Time (all 7 steps): $((DT/60)) min $((DT%60)) s; downloaded $((TAI_BYTE/1048576)) MB (not counting Python and libraries fetched by uv/pip)."
if [ $RC -eq 3 ]; then
  m "" ""
  m "CHƯA CHÉP SKILL vì máy đã có skill cùng tên khác bản (xem đường dẫn ở trên). Python, ffmpeg, trình duyệt đã sẵn sàng." "SKILL NOT COPIED because a same-named skill of another version is already installed (see the path above). Python, ffmpeg and the browser are ready."
  m "Muốn THAY bằng bản mới (bản cũ được cất sang .video-3d/sao-luu-skill, không mất), dán dòng này:" "To REPLACE it with the new version (the old one is moved to .video-3d/sao-luu-skill, not lost), paste this line:"
  printf '  VIDEO_3D_THAY=1 bash install-styles.sh   (%s)\n' "$URL_SH"
  exit 3
fi
[ $RC -eq 0 ] || loi "Bước chép skill báo lỗi (mã $RC, xem dòng ở trên)." "The skill copy step failed (code $RC, see the lines above)."

}
main "$@"
