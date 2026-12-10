import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

APP_VERSION = "1.0.1"
GITHUB_REPO = "aanarewak/youtube-downloader"


def _is_newer_version(remote: str, local: str) -> bool:
    r_parts = [int(x) for x in re.sub(r"[^0-9.]", "", remote).split(".") if x.isdigit()]
    l_parts = [int(x) for x in re.sub(r"[^0-9.]", "", local).split(".") if x.isdigit()]
    max_len = max(len(r_parts), len(l_parts))
    for i in range(max_len):
        r = r_parts[i] if i < len(r_parts) else 0
        l = l_parts[i] if i < len(l_parts) else 0
        if r > l:
            return True
        if r < l:
            return False
    return False


class _ReleaseCheckWorker(QThread):
    update_found = Signal(str, str, str)

    def run(self):
        try:
            url = f"https://api.github.com/repos/{GITHUB_REPO}/releases?per_page=15"
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "ScanproYT-Windows-Updater",
                    "Accept": "application/vnd.github+json",
                },
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status != 200:
                    return
                releases = json.loads(resp.read().decode("utf-8"))

            best_ver = APP_VERSION
            best_url = ""
            best_notes = ""

            for rel in releases:
                if rel.get("draft") or rel.get("prerelease"):
                    continue
                tag = str(rel.get("tag_name", ""))
                if not tag.lower().startswith("windows-v"):
                    continue
                ver = re.sub(r"^windows-v", "", tag, flags=re.IGNORECASE)
                if _is_newer_version(ver, best_ver):
                    for asset in rel.get("assets", []):
                        name = str(asset.get("name", "")).lower()
                        dl_url = str(asset.get("browser_download_url", ""))
                        if name.endswith(".exe") and dl_url:
                            best_ver = ver
                            best_url = dl_url
                            best_notes = str(rel.get("body", ""))
                            break

            if best_url:
                self.update_found.emit(best_ver, best_url, best_notes)
        except Exception:
            pass


class _DownloadInstallerWorker(QThread):
    progress = Signal(int, str)
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, url: str, version: str):
        super().__init__()
        self.url = url
        self.version = version

    def run(self):
        try:
            save_path = os.path.join(
                tempfile.gettempdir(), f"ScanproYT_Setup_v{self.version}.exe"
            )
            if os.path.exists(save_path):
                os.remove(save_path)

            req = urllib.request.Request(
                self.url, headers={"User-Agent": "ScanproYT-Windows-Updater"}
            )
            with urllib.request.urlopen(req, timeout=30) as resp, open(
                save_path, "wb"
            ) as out_f:
                total = int(resp.headers.get("Content-Length", 0))
                downloaded = 0
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        pct = min(100, int(downloaded * 100 / total))
                        mb_done = downloaded / (1024 * 1024)
                        mb_tot = total / (1024 * 1024)
                        self.progress.emit(
                            pct, f"Mengunduh installer: {mb_done:.1f} MB / {mb_tot:.1f} MB"
                        )
            self.finished_ok.emit(save_path)
        except Exception as exc:
            self.failed.emit(str(exc))


class ForcedUpdateDialog(QDialog):
    def __init__(self, parent, version: str, download_url: str, notes: str):
        super().__init__(parent)
        self.version = version
        self.download_url = download_url
        self.setWindowTitle(f"Pembaruan Wajib Tersedia (v{version})")
        self.setFixedWidth(460)
        self.setWindowFlags(
            Qt.Dialog | Qt.CustomizeWindowHint | Qt.WindowTitleHint
        )
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        title_lbl = QLabel(f"<b>Versi Baru v{version} Tersedia!</b>")
        title_lbl.setStyleSheet("font-size: 14px;")
        layout.addWidget(title_lbl)

        desc_lbl = QLabel(
            "Aplikasi akan mengunduh pembaruan secara otomatis dan memulai ulang setelah instalasi selesai."
        )
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)

        if notes.strip():
            notes_box = QTextEdit()
            notes_box.setReadOnly(True)
            notes_box.setMaximumHeight(110)
            notes_box.setPlainText(notes.strip())
            layout.addWidget(notes_box)

        self.pbar = QProgressBar()
        self.pbar.setRange(0, 100)
        layout.addWidget(self.pbar)

        self.status_lbl = QLabel("Menyiapkan unduhan...")
        layout.addWidget(self.status_lbl)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.retry_btn = QPushButton("Coba Lagi")
        self.retry_btn.setVisible(False)
        self.retry_btn.clicked.connect(self.start_download)
        btn_row.addWidget(self.retry_btn)
        layout.addLayout(btn_row)

        self.start_download()

    def closeEvent(self, event):
        event.ignore()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            event.ignore()
        else:
            super().keyPressEvent(event)

    def start_download(self):
        self.retry_btn.setVisible(False)
        self.pbar.setValue(0)
        self.worker = _DownloadInstallerWorker(self.download_url, self.version)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished_ok.connect(self._on_finished)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()

    def _on_progress(self, pct: int, text: str):
        self.pbar.setValue(pct)
        self.status_lbl.setText(text)

    def _on_failed(self, err: str):
        self.status_lbl.setText(f"Gagal mengunduh: {err}")
        self.retry_btn.setVisible(True)

    def _on_finished(self, installer_path: str):
        self.pbar.setValue(100)
        self.status_lbl.setText("Memasang pembaruan secara otomatis...")
        QApplication.processEvents()
        subprocess.Popen(
            [
                installer_path,
                "/SILENT",
                "/SUPPRESSMSGBOXES",
                "/NORESTART",
                "/CLOSEAPPLICATIONS",
                "/RESTARTAPPLICATIONS",
            ],
            close_fds=True,
        )
        os._exit(0)


def check_for_forced_update(parent_window):
    worker = _ReleaseCheckWorker(parent_window)

    def _launch_dialog(ver: str, url: str, notes: str):
        dlg = ForcedUpdateDialog(parent_window, ver, url, notes)
        dlg.exec()

    worker.update_found.connect(_launch_dialog)
    parent_window._yt_update_worker = worker
    worker.start()