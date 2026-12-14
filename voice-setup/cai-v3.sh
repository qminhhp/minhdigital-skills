#!/bin/bash
# Cài ứng dụng "Tạo giọng" trên máy Mac chip Apple (M1 trở lên). Miễn phí.
# Cách dùng: dán dòng lệnh trong bài hướng dẫn vào Terminal rồi bấm Enter.
# Cài vào thư mục ~/TaoGiong và đặt biểu tượng "Tạo giọng" lên màn hình nền. Không cần mật khẩu máy.
set -e
NGUON="${TAO_GIONG_URL:-https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/voice-setup}"
APP_FILE="tao_giong-v3.py"
NHA="$HOME/TaoGiong"

echo ""
echo "=== Cài ứng dụng Tạo giọng ==="
echo ""
if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "Máy này không phải Mac chip Apple (M1, M2, M3, M4...). Bản hướng dẫn này mới chạy thử trên Mac chip Apple, nên dừng ở đây."
  exit 1
fi

echo "[1/4] Kiểm công cụ cài đặt..."
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  echo "      Chưa có, đang tải công cụ cài đặt uv (khoảng 20 MB)..."
  curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh >/dev/null 2>&1
fi
command -v uv >/dev/null 2>&1 || { echo "Không cài được công cụ uv. Kiểm tra mạng rồi chạy lại dòng lệnh."; exit 1; }
echo "      Xong."

echo "[2/4] Tải ứng dụng..."
mkdir -p "$NHA"
curl -fsSL "$NGUON/$APP_FILE" -o "$NHA/tao_giong.py"
echo "      Xong."

echo "[3/4] Cài bộ máy giọng (khoảng 1 GB, mất vài phút tuỳ mạng)..."
uv venv --quiet --allow-existing --python 3.12 "$NHA/.venv"
uv pip install --quiet --python "$NHA/.venv/bin/python" \
  "omnivoice==0.2.1" "torch==2.14.0" "torchaudio==2.11.0" "transformers==5.16.1" \
  "gradio==6.26.0" "librosa==1.0.0" "imageio-ffmpeg==0.6.0"
echo "      Xong."

echo "[4/4] Đặt biểu tượng lên màn hình nền..."
mkdir -p "$HOME/Desktop"
LOI="$HOME/Desktop/Tạo giọng.command"
cat > "$LOI" <<'LENH'
#!/bin/bash
clear
echo "Đang mở Tạo giọng trong trình duyệt..."
echo "Lần đầu máy tải bộ giọng khoảng 3 GB và bộ nghe chữ khoảng 1,6 GB, nên chờ vài phút."
cd "$HOME/TaoGiong" && exec "$HOME/TaoGiong/.venv/bin/python" "$HOME/TaoGiong/tao_giong.py"
LENH
chmod +x "$LOI"
echo "      Xong."
echo ""
echo "=== Cài xong ==="
echo "Bấm đúp biểu tượng \"Tạo giọng\" trên màn hình nền để mở ứng dụng."
echo ""
