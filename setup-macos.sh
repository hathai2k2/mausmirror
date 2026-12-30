#!/usr/bin/env bash
set -euo pipefail

REPO="hathai2k2/mausmirror"
API_URL="https://api.github.com/repos/${REPO}/releases/latest"
TMP_DIR="$(mktemp -d /tmp/mausmirror-macos-setup.XXXXXX)"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

echo "==> Đang kiểm tra phiên bản MausMirror cho macOS..."
RELEASE_JSON="$(curl -fsSL "$API_URL")"
MAC_URL="$(printf '%s' "$RELEASE_JSON" | python3 -c 'import json,sys
d=json.load(sys.stdin)
for a in d.get("assets",[]):
    if a.get("name","").endswith("-macos-arm64.zip"):
        print(a["browser_download_url"]); break')"

if [ -z "$MAC_URL" ]; then
  echo "Không tìm thấy gói macOS trong bản release mới nhất." >&2
  exit 1
fi

ZIP_FILE="$TMP_DIR/mausmirror-macos.zip"
curl -fsSL "$MAC_URL" -o "$ZIP_FILE"
ditto -x -k "$ZIP_FILE" "$TMP_DIR/extracted"

pkill -x MausMirror 2>/dev/null || true
rm -rf /Applications/MausMirror.app
cp -R "$TMP_DIR/extracted/MausMirror.app" /Applications/MausMirror.app
xattr -dr com.apple.quarantine /Applications/MausMirror.app 2>/dev/null || true

open /Applications/MausMirror.app
echo "==> Xong! MausMirror đã được cài vào /Applications/MausMirror.app."
