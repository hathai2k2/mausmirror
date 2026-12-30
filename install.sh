#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"

PYTHON_BIN="python3"
if python3 -c "import PyQt5.QtWidgets, PyQt5.QtSvg" >/dev/null 2>&1; then
  PYTHON_BIN="$(command -v python3)"
elif command -v uv >/dev/null 2>&1; then
  uv venv "$APP_DIR/.venv" --python 3
  uv pip install --python "$APP_DIR/.venv/bin/python" -r "$APP_DIR/requirements.txt"
  PYTHON_BIN="$APP_DIR/.venv/bin/python"
elif python3 -m venv "$APP_DIR/.venv" >/dev/null 2>&1; then
  "$APP_DIR/.venv/bin/pip" install --upgrade pip
  "$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt"
  PYTHON_BIN="$APP_DIR/.venv/bin/python"
else
  echo "Missing PyQt5. Install via: sudo apt install -y python3-pyqt5 python3-pyqt5.qtsvg ffmpeg" >&2
  exit 1
fi

mkdir -p "$BIN_DIR" "$APPS_DIR"

cat > "$BIN_DIR/mausmirror" <<EOF
#!/usr/bin/env bash
exec "$PYTHON_BIN" "$APP_DIR/mausmirror.py" "\$@"
EOF
chmod +x "$BIN_DIR/mausmirror" "$APP_DIR/mausmirror.py"

cat > "$APPS_DIR/mausmirror.desktop" <<EOF
[Desktop Entry]
Name=MausMirror
Comment=Phản chiếu và quay màn hình Android qua QR Camera & Scrcpy
Exec=$BIN_DIR/mausmirror
Icon=$APP_DIR/mausmirror.svg
Terminal=false
Type=Application
Categories=Utility;Development;
Keywords=android;scrcpy;mirror;qr;adb;mausmirror;
StartupNotify=false
EOF
update-desktop-database "$APPS_DIR" 2>/dev/null || true

echo "MausMirror installed! Run 'mausmirror' or open MausMirror from your App Launcher."
if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "Note: install ffmpeg for H.264 decoding & MP4/GIF recording: sudo apt install -y ffmpeg"
fi
