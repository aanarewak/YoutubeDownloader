import os
import re
import subprocess
from pathlib import Path
from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QSizePolicy, QVBoxLayout
)
from core.engine import DownloadTaskWorker, ThumbnailWorker
from ui.icons import icon_close_circle, icon_folder, icon_pause_circle, icon_play_circle


class ElidedLabel(QLabel):
    """Label yang otomatis memotong teks panjang dengan '...' tanpa mendorong lebar layout."""
    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._full_text = text
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setMinimumWidth(40)
        self.setToolTip(text)

    def setFullText(self, text: str):
        self._full_text = text
        self.setToolTip(text)
        self._update_elided()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided()

    def _update_elided(self):
        fm = QFontMetrics(self.font())
        avail = max(self.width() - 2, 10)
        super().setText(fm.elidedText(self._full_text, Qt.ElideRight, avail))


class AdaptiveProgressBar(QProgressBar):
    """Progress bar dengan persentase di tengah dan warna teks adaptif mengikuti fill bar."""
    def __init__(self, is_dark: bool = True, parent=None):
        super().__init__(parent)
        self.is_dark = is_dark
        self.state = "running"
        self.exact_pct = 0.0
        self.setRange(0, 1000)
        self.setValue(0)
        self.setFixedHeight(17)
        self.setTextVisible(False)

    def set_theme(self, is_dark: bool):
        self.is_dark = is_dark
        self.update()

    def set_state(self, state: str):
        self.state = state
        self.update()

    def set_exact_progress(self, pct: float):
        self.exact_pct = max(0.0, min(100.0, float(pct)))
        self.setValue(int(round(self.exact_pct * 10)))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(0, 0, self.width(), self.height())
        path = QPainterPath()
        path.addRoundedRect(rect, 6, 6)
        p.setClipPath(path)

        track_color = QColor("#27272a") if self.is_dark else QColor("#e4e4e7")
        unfilled_text = QColor("#f4f4f6") if self.is_dark else QColor("#18181b")

        if self.state == "done":
            fill_color = QColor("#22c55e")
            filled_text = QColor("#052e16")
        elif self.state == "paused":
            fill_color = QColor("#eab308")
            filled_text = QColor("#18181b")
        elif self.state == "failed":
            fill_color = QColor("#ef4444")
            filled_text = QColor("#ffffff")
        else:
            fill_color = QColor("#f59e0b")
            filled_text = QColor("#111115")

        p.fillRect(rect, track_color)

        fill_w = rect.width() * (self.exact_pct / 100.0)
        fill_rect = QRectF(0, 0, fill_w, rect.height())
        if fill_w > 0:
            p.fillRect(fill_rect, fill_color)

        if self.state == "queued":
            label_text = "0%"
        elif self.state == "done" or self.exact_pct >= 100.0:
            label_text = "100%"
        else:
            label_text = f"{self.exact_pct:.1f}%"

        font = QFont(self.font())
        font.setPointSize(8)
        font.setBold(True)
        p.setFont(font)

        p.save()
        p.setClipRect(QRectF(fill_w, 0, rect.width() - fill_w, rect.height()), Qt.IntersectClip)
        p.setPen(unfilled_text)
        p.drawText(rect, Qt.AlignCenter, label_text)
        p.restore()

        if fill_w > 0:
            p.save()
            p.setClipRect(fill_rect, Qt.IntersectClip)
            p.setPen(filled_text)
            p.drawText(rect, Qt.AlignCenter, label_text)
            p.restore()

        p.end()


class QueueItemWidget(QFrame):
    state_changed = Signal()

    def __init__(self, task: dict, config, encoder: str, is_dark: bool, parent=None):
        super().__init__(parent)
        self.setObjectName("QueueRow")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.task = task
        self.config = config
        self.encoder = encoder
        self.is_dark = is_dark
        self.status = "queued"
        self.final_filepath = ""
        self.last_stage_text = "Memulai..."
        self.last_speed_text = "Menyiapkan..."
        self.worker = None

        self.setToolTip(self.task["title"])

        self._build_ui()
        self._apply_icons(is_dark)

    def _build_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(12)

        self.thumb = QLabel()
        self.thumb.setFixedSize(96, 54)
        self.thumb.setAlignment(Qt.AlignCenter)
        self.thumb.setStyleSheet("background-color: #111115; border-radius: 6px;")
        layout.addWidget(self.thumb)

        self.thumb_worker = ThumbnailWorker(self.task.get("thumbnails", []))
        self.thumb_worker.loaded.connect(self._on_thumb)
        self.thumb_worker.start()

        mid = QVBoxLayout()
        mid.setSpacing(6)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.title_lbl = ElidedLabel(self.task["title"])
        self.title_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")

        self.badge_lbl = QLabel(self.task.get("badge", "MP4"))
        self.badge_lbl.setObjectName("BadgeTag")
        self.badge_lbl.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)

        title_row.addWidget(self.title_lbl, 1)
        title_row.addWidget(self.badge_lbl, 0)
        mid.addLayout(title_row)

        self.progress = AdaptiveProgressBar(self.is_dark)
        self.progress.set_state("queued")
        mid.addWidget(self.progress)

        layout.addLayout(mid, 1)

        status_col = QVBoxLayout()
        status_col.setSpacing(2)
        status_col.setContentsMargins(0, 0, 0, 0)

        self.stage_lbl = QLabel("Menunggu...")
        self.stage_lbl.setMinimumWidth(98)
        self.stage_lbl.setMaximumWidth(118)
        self.stage_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.stage_lbl.setStyleSheet("font-size: 12px; font-weight: 600;")

        self.speed_lbl = QLabel("Antrean")
        self.speed_lbl.setMinimumWidth(98)
        self.speed_lbl.setMaximumWidth(118)
        self.speed_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.speed_lbl.setObjectName("MutedText")
        self.speed_lbl.setStyleSheet("font-size: 11px;")

        status_col.addWidget(self.stage_lbl)
        status_col.addWidget(self.speed_lbl)
        layout.addLayout(status_col)

        self.pause_btn = QPushButton()
        self.pause_btn.setObjectName("IconBtn")
        self.pause_btn.setToolTip("Jeda (Pause)")
        self.pause_btn.setIconSize(QSize(20, 20))
        self.pause_btn.setVisible(False)
        self.pause_btn.clicked.connect(self.toggle_pause)
        layout.addWidget(self.pause_btn)

        self.cancel_btn = QPushButton()
        self.cancel_btn.setObjectName("IconBtn")
        self.cancel_btn.setToolTip("Batalkan")
        self.cancel_btn.setIconSize(QSize(20, 20))
        self.cancel_btn.clicked.connect(self.cancel_task)
        layout.addWidget(self.cancel_btn)

        self.folder_btn = QPushButton()
        self.folder_btn.setObjectName("IconBtn")
        self.folder_btn.setToolTip("Buka Lokasi File")
        self.folder_btn.setIconSize(QSize(20, 20))
        self.folder_btn.setVisible(False)
        self.folder_btn.clicked.connect(self.open_file_location)
        layout.addWidget(self.folder_btn)

        self.play_btn = QPushButton()
        self.play_btn.setObjectName("IconBtn")
        self.play_btn.setToolTip("Putar Video (Pemutar Windows)")
        self.play_btn.setIconSize(QSize(20, 20))
        self.play_btn.setVisible(False)
        self.play_btn.clicked.connect(self.play_video)
        layout.addWidget(self.play_btn)

    def _apply_icons(self, dark: bool):
        self.is_dark = dark
        self.progress.set_theme(dark)
        ico_color = "#f4f4f6" if dark else "#18181b"
        self.cancel_btn.setIcon(icon_close_circle("#ef4444", 20))
        self.folder_btn.setIcon(icon_folder(ico_color, 20))
        self.play_btn.setIcon(icon_play_circle("#22c55e", 20))
        if self.status == "paused":
            self.pause_btn.setIcon(icon_play_circle("#f59e0b", 20))
        else:
            self.pause_btn.setIcon(icon_pause_circle(ico_color, 20))

    def _on_thumb(self, pix: QPixmap):
        scaled = pix.scaled(96, 54, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        self.thumb.setPixmap(scaled)

    def start_task(self):
        if self.status != "queued":
            return
        self.status = "running"
        self.progress.set_state("running")
        self.stage_lbl.setText("Memulai...")
        self.speed_lbl.setText("Menghubungkan...")
        self.pause_btn.setVisible(True)
        self.worker = DownloadTaskWorker(self.task, self.config, self.encoder)
        self.worker.progress_changed.connect(self._on_progress)
        self.worker.completed.connect(self._on_completed)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()
        self.state_changed.emit()

    def toggle_pause(self):
        if not self.worker or self.status not in ("running", "paused"):
            return
        if self.status == "running":
            self.status = "paused"
            self.worker.set_paused(True)
            self.progress.set_state("paused")
            self.stage_lbl.setText("Dijeda")
            self.stage_lbl.setStyleSheet("color: #f59e0b; font-size: 12px; font-weight: 600;")
            self.speed_lbl.setText("Klik Play lanjut")
            self.pause_btn.setToolTip("Lanjutkan (Resume)")
            self.pause_btn.setIcon(icon_play_circle("#f59e0b", 20))
        else:
            self.status = "running"
            self.worker.set_paused(False)
            self.progress.set_state("running")
            self.stage_lbl.setText(self.last_stage_text)
            self.stage_lbl.setStyleSheet("font-size: 12px; font-weight: 600;")
            self.speed_lbl.setText(self.last_speed_text)
            self.pause_btn.setToolTip("Jeda (Pause)")
            ico_color = "#f4f4f6" if self.is_dark else "#18181b"
            self.pause_btn.setIcon(icon_pause_circle(ico_color, 20))

    def cancel_task(self):
        if self.worker:
            self.worker.cancel()
        self.status = "cancelled"
        self.progress.set_state("failed")
        self.stage_lbl.setText("Dibatalkan")
        self.stage_lbl.setStyleSheet("font-size: 12px; font-weight: 600;")
        self.speed_lbl.setText("Dihentikan")
        self.pause_btn.setVisible(False)
        self.cancel_btn.setEnabled(False)
        self.state_changed.emit()

    def _on_progress(self, pct: float, text: str):
        self.progress.set_exact_progress(pct)

        spd_match = re.search(r"\(([^)]+)\)", text)
        speed_txt = spd_match.group(1).strip() if spd_match else ""
        stage_txt = re.sub(r"\s*\([^)]*\)", "", text)
        stage_txt = re.sub(r"\s+\d+(?:\.\d+)?%", "", stage_txt).strip() or "Memproses"

        self.last_stage_text = stage_txt
        self.last_speed_text = speed_txt if speed_txt else "Berjalan..."

        if self.status == "running":
            self.stage_lbl.setText(self.last_stage_text)
            self.speed_lbl.setText(self.last_speed_text)

    def _on_completed(self, filepath: str):
        self.status = "done"
        self.final_filepath = filepath
        self.progress.set_state("done")
        self.progress.set_exact_progress(100.0)
        self.stage_lbl.setText("Selesai")
        self.stage_lbl.setStyleSheet("color: #22c55e; font-size: 12px; font-weight: 700;")
        self.speed_lbl.setText("Tersimpan")
        self.pause_btn.setVisible(False)
        self.cancel_btn.setVisible(False)
        self.folder_btn.setVisible(True)
        self.play_btn.setVisible(True)
        self.state_changed.emit()

    def _on_failed(self, err: str):
        self.status = "failed"
        self.progress.set_state("failed")
        self.stage_lbl.setText("Gagal")
        self.stage_lbl.setToolTip(err)
        self.stage_lbl.setStyleSheet("color: #ef4444; font-size: 12px; font-weight: 700;")
        self.speed_lbl.setText("Cek error")
        self.speed_lbl.setToolTip(err)
        self.pause_btn.setVisible(False)
        self.cancel_btn.setEnabled(False)
        self.state_changed.emit()

    def open_file_location(self):
        target = Path(self.final_filepath) if self.final_filepath else Path(self.config.get("output_dir"))
        if target.exists() and target.is_file():
            subprocess.Popen(["explorer", "/select,", str(target.resolve())])
        else:
            folder = target.parent if target.parent.exists() else Path(self.config.get("output_dir"))
            if folder.exists():
                os.startfile(str(folder.resolve()))

    def play_video(self):
        target = Path(self.final_filepath)
        if target.exists():
            os.startfile(str(target.resolve()))
        else:
            QMessageBox.warning(self, "File Tidak Ditemukan", "File video sudah dipindahkan atau dihapus.")