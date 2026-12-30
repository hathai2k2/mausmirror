#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-1.0.0}"
VERSION="${VERSION#v}"
DIST_DIR="$ROOT_DIR/dist"

rm -rf "$DIST_DIR"
mkdir -p "$DIST_DIR"

# 1. Build Debian/Ubuntu .deb package
DEB_STAGE="$DIST_DIR/deb-stage"
mkdir -p \
  "$DEB_STAGE/DEBIAN" \
  "$DEB_STAGE/opt/mausmirror" \
  "$DEB_STAGE/usr/bin" \
  "$DEB_STAGE/usr/share/applications" \
  "$DEB_STAGE/usr/share/icons/hicolor/scalable/apps"

install -m 0755 "$ROOT_DIR/mausmirror.py" "$DEB_STAGE/opt/mausmirror/mausmirror.py"
install -m 0644 "$ROOT_DIR/maus_mirror.py" "$DEB_STAGE/opt/mausmirror/maus_mirror.py"
install -m 0644 "$ROOT_DIR/maus_companion.py" "$DEB_STAGE/opt/mausmirror/maus_companion.py"
install -m 0644 "$ROOT_DIR/mausmirror-lite.apk" "$DEB_STAGE/opt/mausmirror/mausmirror-lite.apk"
install -m 0644 "$ROOT_DIR/mausmirror-companion.apk" "$DEB_STAGE/opt/mausmirror/mausmirror-companion.apk"
install -m 0644 "$ROOT_DIR/mausmirror.svg" "$DEB_STAGE/opt/mausmirror/mausmirror.svg"
printf '%s\n' "${VERSION}" > "$DEB_STAGE/opt/mausmirror/VERSION"
chmod 0644 "$DEB_STAGE/opt/mausmirror/VERSION"
install -m 0644 "$ROOT_DIR/mausmirror.svg" "$DEB_STAGE/usr/share/icons/hicolor/scalable/apps/mausmirror.svg"

cat > "$DEB_STAGE/usr/bin/mausmirror" <<'EOF'
#!/usr/bin/env bash
exec python3 /opt/mausmirror/mausmirror.py "$@"
EOF
chmod 0755 "$DEB_STAGE/usr/bin/mausmirror"

cat > "$DEB_STAGE/usr/share/applications/mausmirror.desktop" <<'EOF'
[Desktop Entry]
Name=MausMirror
Comment=Android Wireless Mirroring (Camera QR & Scrcpy v5.x) with Capture & Recording
Exec=/usr/bin/mausmirror
Icon=mausmirror
Terminal=false
Type=Application
Categories=Utility;Development;
Keywords=android;scrcpy;mirror;qr;adb;mausmirror;
StartupNotify=false
EOF
chmod 0644 "$DEB_STAGE/usr/share/applications/mausmirror.desktop"

INSTALLED_KB="$(du -sk "$DEB_STAGE/opt" "$DEB_STAGE/usr" | awk '{s+=$1} END{print s}')"

cat > "$DEB_STAGE/DEBIAN/control" <<EOF
Package: mausmirror
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: all
Installed-Size: ${INSTALLED_KB}
Maintainer: hathai2k2 <hathai0217@gmail.com>
Depends: python3 (>= 3.8), python3-pyqt5, python3-pyqt5.qtsvg, libnotify-bin, curl, ffmpeg
Recommends: wl-clipboard, x11-utils
Homepage: https://github.com/hathai2k2/mausmirror
Description: Standalone Android Wireless Mirroring (Camera QR + Scrcpy v5.x)
 Lightweight cross-platform Android mirroring hub featuring:
 - Tab 1: Normal Camera QR pairing with Play-Protect-clean 29 KB Lite APK (H.264 real-time stream & 30fps CFR MP4/GIF recording)
 - Tab 2: Zero-APK Developer Wireless Debugging QR pairing + auto-provisioned scrcpy v5.x, Clear App Data & Logcat Crash Inspector
 - Seamless screenshot handoff to standalone MausShot (--annotate) and 4-tier reliable file upload (catbox.moe / qu.ax / gofile.io / tmpfiles 48h).
EOF

cat > "$DEB_STAGE/DEBIAN/postinst" <<'EOF'
#!/usr/bin/env bash
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t /usr/share/icons/hicolor >/dev/null 2>&1 || true
fi
EOF
chmod 0755 "$DEB_STAGE/DEBIAN/postinst"

DEB_FILE="$DIST_DIR/mausmirror_${VERSION}_all.deb"
dpkg-deb --root-owner-group --build "$DEB_STAGE" "$DEB_FILE"
rm -rf "$DEB_STAGE"

# 2. Build portable Linux tarball
TAR_STAGE="$DIST_DIR/mausmirror-v${VERSION}-linux"
mkdir -p "$TAR_STAGE"
install -m 0755 "$ROOT_DIR/mausmirror.py" "$TAR_STAGE/mausmirror.py"
install -m 0644 "$ROOT_DIR/maus_mirror.py" "$TAR_STAGE/maus_mirror.py"
install -m 0644 "$ROOT_DIR/maus_companion.py" "$TAR_STAGE/maus_companion.py"
install -m 0644 "$ROOT_DIR/mausmirror-lite.apk" "$TAR_STAGE/mausmirror-lite.apk"
install -m 0644 "$ROOT_DIR/mausmirror-companion.apk" "$TAR_STAGE/mausmirror-companion.apk"
install -m 0644 "$ROOT_DIR/mausmirror.svg" "$TAR_STAGE/mausmirror.svg"
printf '%s\n' "${VERSION}" > "$TAR_STAGE/VERSION"
chmod 0644 "$TAR_STAGE/VERSION"
install -m 0755 "$ROOT_DIR/install.sh" "$TAR_STAGE/install.sh"
install -m 0644 "$ROOT_DIR/requirements.txt" "$TAR_STAGE/requirements.txt"
install -m 0644 "$ROOT_DIR/README.md" "$TAR_STAGE/README.md"
install -m 0644 "$ROOT_DIR/LICENSE" "$TAR_STAGE/LICENSE"

TAR_FILE="$DIST_DIR/mausmirror-v${VERSION}-linux.tar.gz"
tar -C "$DIST_DIR" -czf "$TAR_FILE" "mausmirror-v${VERSION}-linux"
rm -rf "$TAR_STAGE"

# 3. Checksums
(
  cd "$DIST_DIR"
  sha256sum "mausmirror_${VERSION}_all.deb" "mausmirror-v${VERSION}-linux.tar.gz" > SHA256SUMS.txt
)

echo "Built release artifacts in $DIST_DIR:"
ls -lh "$DIST_DIR"
cat "$DIST_DIR/SHA256SUMS.txt"
