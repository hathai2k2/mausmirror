#!/usr/bin/env python3
"""MausMirror - Standalone Android Wireless Mirroring (Camera QR / Scrcpy v5.x) & Capture Tool."""

from __future__ import annotations

import argparse
import datetime
import getpass
import json
import mimetypes
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import uuid

from PyQt5.QtCore import QBuffer, QByteArray, QIODevice, QPoint, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

APP_NAME = "MausMirror"
APP_VERSION = "1.0.0"
GITHUB_REPO = os.environ.get("MAUSMIRROR_UPDATE_REPO", "hathai2k2/mausmirror")
_USER_TAG = re.sub(r"[^A-Za-z0-9_]", "_", getpass.getuser() or "user")
SAVE_DIR = os.path.expanduser("~/Pictures/MausMirror")
SAVE_VIDEO_DIR = os.path.expanduser("~/Videos/MausMirror")
RESOURCE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
ICON_PATH = os.path.join(RESOURCE_DIR, "mausmirror.svg")
UPLOAD_LOG_PATH = os.path.join(tempfile.gettempdir(), f"mausmirror_upload_{_USER_TAG}.log")


def is_wayland() -> bool:
    return sys.platform.startswith("linux") and (
        bool(os.environ.get("WAYLAND_DISPLAY"))
        or os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
    )


def self_command(*extra_args: str) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, *extra_args]
    return [sys.executable, os.path.abspath(__file__), *extra_args]


def spawn_detached(cmd: list[str]) -> None:
    kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if sys.platform == "win32":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        flags |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        flags |= getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        kwargs["creationflags"] = flags
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen(cmd, **kwargs)


def notify(title: str, message: str) -> None:
    try:
        if sys.platform.startswith("linux") and shutil.which("notify-send"):
            subprocess.Popen(
                ["notify-send", "-a", title, "-i", ICON_PATH if os.path.exists(ICON_PATH) else "phone", title, message],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return
        if sys.platform == "darwin" and shutil.which("osascript"):
            safe_m = message.replace('"', '\\"')
            safe_t = title.replace('"', '\\"')
            subprocess.Popen(
                ["osascript", "-e", f'display notification "{safe_m}" with title "{safe_t}"'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return
    except Exception:
        pass


def build_app_icon() -> QIcon:
    if os.path.exists(ICON_PATH):
        icon = QIcon(ICON_PATH)
        if not icon.isNull() and not icon.pixmap(32, 32).isNull():
            return icon
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(147, 51, 234))
    p.drawRoundedRect(4, 4, 56, 56, 14, 14)
    p.setPen(QPen(QColor(255, 255, 255), 3.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(19, 13, 22, 38, 4, 4)
    p.end()
    return QIcon(pm)


def copy_text_linux(text: str) -> None:
    if is_wayland() and shutil.which("wl-copy"):
        try:
            proc = subprocess.Popen(
                ["wl-copy"],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            if proc.stdin is not None:
                proc.stdin.write(text.encode("utf-8"))
                proc.stdin.close()
            proc.wait(timeout=2)
            return
        except Exception:
            pass

    kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
        "start_new_session": True,
    }
    if is_wayland() and os.environ.get("DISPLAY"):
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = "xcb"
        kwargs["env"] = env
    subprocess.Popen(self_command("--serve-text", text), **kwargs)


def copy_pixmap_linux(pm: QPixmap) -> None:
    if is_wayland() and shutil.which("wl-copy"):
        try:
            ba = QByteArray()
            buf = QBuffer(ba)
            buf.open(QIODevice.WriteOnly)
            pm.save(buf, "PNG")
            buf.close()
            proc = subprocess.Popen(
                ["wl-copy", "-t", "image/png"],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            if proc.stdin is not None:
                proc.stdin.write(bytes(ba))
                proc.stdin.close()
            proc.wait(timeout=2)
            return
        except Exception:
            pass

    fd, tmp_path = tempfile.mkstemp(prefix="mausmirror_clip_", suffix=".png")
    os.close(fd)
    pm.save(tmp_path, "PNG")
    kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
        "start_new_session": True,
    }
    if is_wayland() and os.environ.get("DISPLAY"):
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = "xcb"
        kwargs["env"] = env
    subprocess.Popen(self_command("--serve-clipboard", tmp_path), **kwargs)


def run_clipboard_server(png_path: str) -> None:
    app = QApplication(sys.argv)
    pm = QPixmap(png_path)
    try:
        os.remove(png_path)
    except OSError:
        pass
    if pm.isNull():
        return
    cb = app.clipboard()
    cb.setPixmap(pm)
    state = {"seen_first": False}

    def on_data_changed() -> None:
        if not state["seen_first"]:
            state["seen_first"] = True
            return
        app.quit()

    cb.dataChanged.connect(on_data_changed)
    QTimer.singleShot(1800 * 1000, app.quit)
    app.exec_()


def run_text_clipboard_server(text: str) -> None:
    app = QApplication(sys.argv)
    cb = app.clipboard()
    cb.setText(text)
    state = {"seen_first": False}

    def on_data_changed() -> None:
        if not state["seen_first"]:
            state["seen_first"] = True
            return
        app.quit()

    cb.dataChanged.connect(on_data_changed)
    QTimer.singleShot(1800 * 1000, app.quit)
    app.exec_()


def _log_upload(msg: str) -> None:
    try:
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(UPLOAD_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {msg}\n")
    except OSError:
        pass


def _upload_via_curl(
    curl_bin: str,
    url: str,
    form_fields: list[str],
    timeout_sec: int,
) -> tuple[bool, str]:
    cmd = [
        curl_bin, "-sS", "-L", "--http1.1",
        "--max-time", str(timeout_sec),
        "-A", f"MausMirror/{APP_VERSION}",
        "-w", "\n__HTTP__%{http_code}",
    ]
    for fld in form_fields:
        cmd += ["-F", fld]
    cmd.append(url)
    kwargs: dict = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "timeout": timeout_sec + 10,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    try:
        res = subprocess.run(cmd, **kwargs)
        out = res.stdout or ""
        err = (res.stderr or "").strip()
        http_code = ""
        if "\n__HTTP__" in out:
            body, http_code = out.rsplit("\n__HTTP__", 1)
            body = body.strip()
            http_code = http_code.strip()
        else:
            body = out.strip()
        if res.returncode != 0:
            return False, err or f"curl exit {res.returncode}"
        if http_code and not http_code.startswith("2"):
            return False, f"HTTP {http_code} ({body[:100]})"
        return True, body
    except Exception as e:
        return False, str(e)


def _upload_via_urllib(
    endpoint: str,
    fields: list[tuple[str, str]],
    file_field: str,
    file_path: str,
    timeout_sec: int,
) -> tuple[bool, str]:
    try:
        boundary = f"----MausMirrorBoundary{uuid.uuid4().hex}"
        chunks: list[bytes] = []
        for k, v in fields:
            chunks.append(
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
                f"{v}\r\n".encode("utf-8")
            )
        fname = os.path.basename(file_path) or "upload.bin"
        safe_fname = fname.replace('"', "_")
        ctype = mimetypes.guess_type(safe_fname)[0] or "application/octet-stream"
        with open(file_path, "rb") as f:
            raw_bytes = f.read()
        chunks.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; filename="{safe_fname}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n".encode("utf-8")
        )
        chunks.append(raw_bytes)
        chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
        body = b"".join(chunks)
        req = urllib.request.Request(
            endpoint,
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": f"MausMirror/{APP_VERSION}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            return True, resp.read().decode("utf-8", errors="replace").strip()
    except Exception as e:
        return False, str(e)


def upload_file_with_fallback(file_path: str, is_video: bool) -> tuple[bool, str, str]:
    """Stream-upload across reliable long-lived free hosts.

    1. catbox.moe (permanent, <= 200 MB, 2 attempts)
    2. qu.ax (30 days, <= 256 MB, direct link)
    3. gofile.io (long-lived, large files)
    4. tmpfiles.org (48h explicit expire=172800 instead of default 1h, <= 100 MB)
    """
    file_size = os.path.getsize(file_path)
    timeout_sec = 300 if is_video else 30
    curl_bin = shutil.which("curl")
    if sys.platform == "win32" and not curl_bin:
        win_curl = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
        if os.path.exists(win_curl):
            curl_bin = win_curl

    hosts: list[dict] = []
    if file_size <= 200 * 1024 * 1024:
        hosts.append({
            "name": "catbox.moe",
            "url": "https://catbox.moe/user/api.php",
            "fields": [("reqtype", "fileupload")],
            "file_field": "fileToUpload",
            "parser": "plain",
            "retries": 2,
        })
    if file_size <= 256 * 1024 * 1024:
        hosts.append({
            "name": "qu.ax (30 ngày)",
            "url": "https://qu.ax/upload.php",
            "fields": [],
            "file_field": "files[]",
            "parser": "quax",
            "retries": 1,
        })
    if file_size <= 1024 * 1024 * 1024:
        hosts.append({
            "name": "gofile.io",
            "url": "https://upload.gofile.io/uploadfile",
            "fields": [],
            "file_field": "file",
            "parser": "gofile",
            "retries": 1,
        })
    if file_size <= 100 * 1024 * 1024:
        hosts.append({
            "name": "tmpfiles.org (48h)",
            "url": "https://tmpfiles.org/api/v1/upload",
            "fields": [("expire", "172800")],
            "file_field": "file",
            "parser": "tmpfiles",
            "retries": 1,
        })

    if not hosts:
        return False, "File lớn hơn 1 GB (vượt giới hạn host miễn phí).", ""

    errors: list[str] = []
    for h in hosts:
        attempts = max(1, int(h.get("retries", 1)))
        for attempt in range(attempts):
            if curl_bin:
                form_fields = [f"{k}={v}" for k, v in h["fields"]]
                form_fields.append(f'{h["file_field"]}=@{file_path}')
                ok, raw = _upload_via_curl(curl_bin, h["url"], form_fields, timeout_sec)
            else:
                ok, raw = _upload_via_urllib(h["url"], h["fields"], h["file_field"], file_path, timeout_sec)

            if not ok:
                err_msg = f"{h['name']}: {raw[:160]}"
                _log_upload(f"FAIL {err_msg}")
                if attempt + 1 < attempts:
                    time.sleep(0.8)
                    continue
                errors.append(err_msg)
                break

            link = ""
            parser_kind = h["parser"]
            if parser_kind == "tmpfiles":
                try:
                    data = json.loads(raw)
                    cand = str(data.get("data", {}).get("url", "")).strip()
                    if cand.startswith("http"):
                        link = cand
                except Exception:
                    pass
            elif parser_kind == "quax":
                try:
                    data = json.loads(raw)
                    files_list = data.get("files") or []
                    if files_list and isinstance(files_list[0], dict):
                        cand = str(files_list[0].get("url", "")).strip()
                        if cand.startswith("http"):
                            link = cand
                except Exception:
                    pass
            elif parser_kind == "gofile":
                try:
                    data = json.loads(raw)
                    cand = str(data.get("data", {}).get("downloadPage", "")).strip()
                    if cand.startswith("http"):
                        link = cand
                except Exception:
                    pass
            elif raw.startswith("http://") or raw.startswith("https://"):
                first_line = raw.splitlines()[0].strip()
                if len(first_line) > 12:
                    link = first_line

            if link:
                _log_upload(f"OK {h['name']} ({file_size} bytes) -> {link}")
                return True, link, h["name"]

            err_msg = f"{h['name']}: phản hồi lạ ({raw[:100]})"
            _log_upload(f"BAD_RESP {err_msg}")
            if attempt + 1 < attempts:
                time.sleep(0.8)
                continue
            errors.append(err_msg)
            break

    return False, " | ".join(errors) if errors else "Không có host upload khả dụng.", ""


class PinWindow(QLabel):
    def __init__(self, pm: QPixmap):
        super().__init__()
        self._orig = pm
        self._scale = 1.0
        self._drag_pos: QPoint | None = None
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setStyleSheet("border: 2px solid #9333ea; background: #14141c;")
        self.setPixmap(pm)
        self.resize(pm.size())
        self.setToolTip("Kéo để di chuyển • Cuộn để phóng to/nhỏ • Nhấp đúp hoặc chuột phải để đóng")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
        elif event.button() == Qt.RightButton:
            self.close()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and (event.buttons() & Qt.LeftButton):
            self.move(event.globalPos() - self._drag_pos)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None

    def mouseDoubleClickEvent(self, _event) -> None:
        self.close()

    def wheelEvent(self, event) -> None:
        delta = event.angleDelta().y()
        factor = 1.1 if delta > 0 else 0.9
        self._scale = max(0.25, min(3.0, self._scale * factor))
        w = max(80, int(self._orig.width() * self._scale))
        h = max(80, int(self._orig.height() * self._scale))
        self.setPixmap(self._orig.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.resize(self.pixmap().size())


class PhoneCapturePreviewDialog(QWidget):
    """Fallback standalone capture preview when MausShot is not installed on the machine."""

    upload_finished = pyqtSignal(bool, str, str)

    def __init__(self, phone_pm: QPixmap) -> None:
        super().__init__()
        self.phone_pm = phone_pm
        self.setWindowTitle(f"Ảnh chụp điện thoại — {APP_NAME}")
        self.setWindowIcon(build_app_icon())
        self.setStyleSheet(
            """
            QWidget { background: #14141d; color: #f4f4f8; font-family: "Sans Serif", sans-serif; }
            QPushButton { background: #262638; color: #f4f4f8; border: 1px solid #3c3c56; border-radius: 7px; padding: 7px 14px; font-weight: 600; }
            QPushButton:hover { background: #34344d; }
            QPushButton#Primary { background: #7c3aed; border: none; color: #fff; }
            QPushButton#Primary:hover { background: #8b5cf6; }
            """
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        lbl = QLabel()
        lbl.setAlignment(Qt.AlignCenter)
        disp = phone_pm.scaled(420, 680, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        lbl.setPixmap(disp)
        lay.addWidget(lbl)

        self.status_lbl = QLabel(f"Độ phân giải gốc: {phone_pm.width()}×{phone_pm.height()}")
        self.status_lbl.setStyleSheet("color: #a1a1b5; font-size: 12px;")
        self.status_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.status_lbl)

        row = QHBoxLayout()
        btn_copy = QPushButton("📋 Copy ảnh")
        btn_copy.clicked.connect(self._copy)
        btn_save = QPushButton("💾 Lưu PNG")
        btn_save.clicked.connect(self._save)
        btn_pin = QPushButton("📌 Ghim")
        btn_pin.clicked.connect(self._pin)
        self.btn_up = QPushButton("☁ Up link")
        self.btn_up.setObjectName("Primary")
        self.btn_up.clicked.connect(self._upload)
        for b in (btn_copy, btn_save, btn_pin, self.btn_up):
            row.addWidget(b)
        lay.addLayout(row)

        self.upload_finished.connect(self._on_uploaded)
        self._pins: list[PinWindow] = []

    def _copy(self) -> None:
        if sys.platform.startswith("linux"):
            copy_pixmap_linux(self.phone_pm)
        else:
            QApplication.clipboard().setPixmap(self.phone_pm)
        self.status_lbl.setText("Đã copy ảnh gốc vào clipboard!")
        notify(APP_NAME, "Đã copy ảnh điện thoại vào clipboard!")

    def _save(self) -> None:
        os.makedirs(SAVE_DIR, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        default_p = os.path.join(SAVE_DIR, f"Phone_{ts}.png")
        out_p, _ = QFileDialog.getSaveFileName(self, "Lưu ảnh chụp điện thoại", default_p, "PNG (*.png)")
        if out_p:
            self.phone_pm.save(out_p, "PNG")
            self.status_lbl.setText(f"Đã lưu: {out_p}")

    def _pin(self) -> None:
        w = PinWindow(self.phone_pm)
        w.show()
        self._pins.append(w)

    def _upload(self) -> None:
        self.btn_up.setEnabled(False)
        self.btn_up.setText("Đang upload...")
        fd, tmp_p = tempfile.mkstemp(prefix="mausmirror_up_", suffix=".png")
        os.close(fd)
        self.phone_pm.save(tmp_p, "PNG")

        def worker() -> None:
            try:
                ok, res, host = upload_file_with_fallback(tmp_p, is_video=False)
            finally:
                try:
                    os.remove(tmp_p)
                except OSError:
                    pass
            self.upload_finished.emit(ok, res, host)

        threading.Thread(target=worker, daemon=True).start()

    def _on_uploaded(self, ok: bool, res: str, host: str) -> None:
        self.btn_up.setEnabled(True)
        if ok:
            if sys.platform.startswith("linux"):
                copy_text_linux(res)
            else:
                QApplication.clipboard().setText(res)
            self.btn_up.setText("✅ Đã copy link")
            self.status_lbl.setText(f"{res} ({host})")
            notify(APP_NAME, f"Upload xong ({host}) & đã copy link: {res}")
        else:
            self.btn_up.setText("☁ Up link")
            self.status_lbl.setText(f"Upload lỗi: {res[:120]}")


def find_mausshot_executable() -> list[str] | None:
    """Locate standalone MausShot binary if installed on this machine."""
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        cand = os.path.join(local_app, "Programs", "MausShot", "MausShot.exe")
        if os.path.isfile(cand):
            return [cand]
        w = shutil.which("mausshot") or shutil.which("MausShot")
        return [w] if w else None
    if sys.platform == "darwin":
        cand = "/Applications/MausShot.app/Contents/MacOS/MausShot"
        if os.path.isfile(cand):
            return [cand]
        w = shutil.which("mausshot")
        return [w] if w else None
    for cand in (
        os.path.expanduser("~/.local/bin/mausshot"),
        shutil.which("mausshot") or "",
        "/usr/bin/mausshot",
    ):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return [cand]
    return None


def open_phone_in_editor(phone_pm: QPixmap) -> QWidget | None:
    """Hand off phone frame to standalone MausShot (--annotate) in a separate process,
    or open built-in PhoneCapturePreviewDialog if MausShot is not installed.
    """
    if phone_pm.isNull():
        return None
    ms_cmd = find_mausshot_executable()
    if ms_cmd:
        fd, tmp_p = tempfile.mkstemp(prefix="mausmirror_annotate_", suffix=".png")
        os.close(fd)
        if phone_pm.save(tmp_p, "PNG"):
            spawn_detached([*ms_cmd, "--annotate", tmp_p, "--annotate-temp"])
            return None
        try:
            os.remove(tmp_p)
        except OSError:
            pass
    dlg = PhoneCapturePreviewDialog(phone_pm)
    dlg.show()
    dlg.raise_()
    dlg.activateWindow()
    return dlg


def main() -> None:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} — Android Wireless QR Mirroring & Capture")
    parser.add_argument("--device", metavar="SERIAL", default="", help="Immediately mirror a specific Android device serial")
    parser.add_argument("--serve-clipboard", metavar="PNG", help=argparse.SUPPRESS)
    parser.add_argument("--serve-text", metavar="TEXT", help=argparse.SUPPRESS)
    parser.add_argument("--version", action="store_true", help="Print MausMirror version")
    args = parser.parse_args()

    if args.version:
        print(f"{APP_NAME} {APP_VERSION}")
        return
    if args.serve_clipboard:
        run_clipboard_server(args.serve_clipboard)
        return
    if args.serve_text is not None:
        run_text_clipboard_server(args.serve_text)
        return

    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import maus_mirror

    maus_mirror.run_mirror_standalone(sys.modules[__name__], auto_serial=args.device)


if __name__ == "__main__":
    main()
