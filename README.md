# MausMirror

Standalone, lightweight Android Wireless Screen Mirroring & Recording tool for **Linux, Windows, and macOS** (decoupled from [MausShot](https://github.com/hathai2k2/mausshot)).

## Features
- **Tab 1 — Normal Camera QR (Any Android device, zero Developer Options):**
  - Built-in LAN HTTP server + UDP auto-discovery.
  - Scan with normal Camera / Zalo to download the **29 KB Play-Protect-clean `MausMirror-Lite.apk`** (`MediaProjection` H.264 stream, no `AccessibilityService`).
  - Real-time H.264 viewer with aspect-fit window, 1-click Copy / Pin / Annotate (hands off to `mausshot --annotate` if installed), and **30fps CFR MP4 + GIF recording**.
- **Tab 2 — Dev / ADB (`scrcpy v5.x` 60fps + audio):**
  - Zero-APK Wireless Debugging QR pairing via mDNS, 1-click **USB → Wi-Fi** unplugging, auto-provisioned `scrcpy v5.x`, drag-and-drop APK install, **Clear App Data**, and **Logcat Crash Inspector**.
- **Reliable 4-Tier File Upload:**
  - `catbox.moe` (permanent, ≤ 200 MB, with retry) → `qu.ax` (30 days, ≤ 256 MB) → `gofile.io` → `tmpfiles.org` (48h explicit expiry).

## 1-Command Auto-Setup

### Linux (Ubuntu / Debian)
```bash
curl -fsSL https://raw.githubusercontent.com/hathai2k2/mausmirror/main/setup.sh | bash
```

### Windows (PowerShell)
```powershell
irm https://raw.githubusercontent.com/hathai2k2/mausmirror/main/setup.ps1 | iex
```

### macOS (Apple Silicon)
```bash
curl -fsSL https://raw.githubusercontent.com/hathai2k2/mausmirror/main/setup-macos.sh | bash
```

## CLI Flags
- `mausmirror` — Open the MausMirror Hub
- `mausmirror --device SERIAL` — Mirror a specific ADB device directly
- `mausmirror --version` — Print MausMirror version
