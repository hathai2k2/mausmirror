#!/usr/bin/env bash
set -euo pipefail

REPO="hathai2k2/mausmirror"
API_URL="https://api.github.com/repos/${REPO}/releases/latest"
TMP_DIR="$(mktemp -d /tmp/mausmirror-setup.XXXXXX)"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

echo "==> Đang kiểm tra phiên bản MausMirror mới nhất..."
RELEASE_JSON="$(curl -fsSL "$API_URL" 2>/dev/null || true)"
DEB_URL=""
TAR_URL=""

if [ -n "$RELEASE_JSON" ]; then
  DEB_URL="$(printf '%s' "$RELEASE_JSON" | python3 -c 'import json,sys
d=json.load(sys.stdin)
for a in d.get("assets",[]):
    if a.get("name","").endswith("_all.deb"):
        print(a["browser_download_url"]); break' 2>/dev/null || true)"
  TAR_URL="$(printf '%s' "$RELEASE_JSON" | python3 -c 'import json,sys
d=json.load(sys.stdin)
for a in d.get("assets",[]):
    if a.get("name","").endswith("-linux.tar.gz"):
        print(a["browser_download_url"]); break' 2>/dev/null || true)"
fi

if command -v apt-get >/dev/null 2>&1 && [ -n "$DEB_URL" ] && [ "${MAUSMIRROR_USER_INSTALL:-0}" != "1" ]; then
  echo "==> Tải gói .deb: $DEB_URL"
  DEB_FILE="$TMP_DIR/mausmirror.deb"
  curl -fsSL "$DEB_URL" -o "$DEB_FILE"
  chmod 0755 "$TMP_DIR"
  chmod 0644 "$DEB_FILE"
  rm -f "$HOME/.local/bin/mausmirror" "$HOME/.local/share/applications/mausmirror.desktop"
  run_apt() {
    sudo apt-get update -qq || true
    sudo apt-get install -y "$DEB_FILE"
  }
  if [ -r /dev/tty ]; then
    run_apt < /dev/tty
  else
    run_apt
  fi
  /usr/bin/mausmirror --version || true
  echo "==> Xong! Chạy 'mausmirror' để mở MausMirror."
  exit 0
fi

APP_DIR="$HOME/.local/share/mausmirror"
mkdir -p "$APP_DIR"
if [ -n "$TAR_URL" ]; then
  TAR_FILE="$TMP_DIR/mausmirror-linux.tar.gz"
  curl -fsSL "$TAR_URL" -o "$TAR_FILE"
  tar -xzf "$TAR_FILE" -C "$TMP_DIR"
  EXTRACTED_DIR="$(find "$TMP_DIR" -maxdepth 1 -type d -name 'mausmirror-*' | head -n 1)"
  cp -a "$EXTRACTED_DIR"/. "$APP_DIR"/
else
  if [ -d "$APP_DIR/.git" ]; then
    git -C "$APP_DIR" pull --ff-only
  else
    rm -rf "$APP_DIR"
    git clone "https://github.com/${REPO}.git" "$APP_DIR"
  fi
fi

chmod +x "$APP_DIR/install.sh"
"$APP_DIR/install.sh"
