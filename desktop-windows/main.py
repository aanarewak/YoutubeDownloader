try:
    from core.updater import APP_VERSION
except Exception:
    APP_VERSION = "1.0.3"

import ctypes
import os
import re
import sys
from datetime import datetime
from PySide6.QtCore import QCoreApplication, QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QProgressBar, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget
)
from core.config import AppConfig, is_windows_dark_mode
from core.engine import InfoWorker, UpdateYtDlpWorker, detect_hardware_encoder
from core.paths import get_icon_path
from core.updater import check_for_forced_update
from ui.dialogs import ErrorDialog, GoogleLoginDialog, PlaylistDialog, SettingsDialog, SingleVideoDialog
from ui.icons import (
    build_app_icon, build_hero_logo, icon_arrow_right, icon_key_user,
    icon_moon, icon_search, icon_settings, icon_sun
)
from ui.queue_item import QueueItemWidget
from ui.theme import DARK_PALETTE, LIGHT_PALETTE, apply_native_titlebar_theme, build_stylesheet


class ScanproMainWindow(QMainWindow):
    def __init__(self, app_icon: QIcon):
        super().__init__()
        self.setWindowTitle("Scanpro YouTube Downloader & Auto-Upscaler")
        self.setWindowIcon(app_icon)
        self.resize(860, 620)
        self.setMinimumSize(620, 460)

        self.config = AppConfig()
        self.encoder = detect_hardware_encoder(self.config.get("ffmpeg_custom_path", ""))
        self.info_worker = None
        self.queue_items: list[QueueItemWidget] = []
        self._last_auto_url = ""

        # Auto-update yt-dlp secara diam-diam saat aplikasi dijalankan
        self.bg_updater = UpdateYtDlpWorker()
        self.bg_updater.start()

        self.is_dark = self._resolve_initial_dark_mode()
        self._setup_ui()
        self._apply_theme()

    def showEvent(self, event):
        super().showEvent(event)
        apply_native_titlebar_theme(self, self.is_dark)

    def _resolve_initial_dark_mode(self) -> bool:
        mode = self.config.get("theme", "system")
        if mode == "dark":
            return True
        if mode == "light":
            return False
        return is_windows_dark_mode()

    @staticmethod
    def _build_copyright_text() -> str:
        start_year = 2026
        now_year = datetime.now().year
        year_text = f"{start_year}–{now_year}" if now_year > start_year else str(now_year)
        return f"© 2026 - {year_text} Moh. Aan Khunaifi \u2022 Scanpro YT Downloader. All rights reserved."

    def _setup_ui(self):
        root = QWidget()
        root.setObjectName("RootWidget")
        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(16, 12, 16, 12)
        top_layout.setSpacing(10)

        search_box = QFrame()
        search_box.setObjectName("SearchBox")
        s_layout = QHBoxLayout(search_box)
        s_layout.setContentsMargins(12, 4, 8, 4)
        s_layout.setSpacing(8)

        self.search_icon_lbl = QLabel()
        s_layout.addWidget(self.search_icon_lbl)

        self.url_input = QLineEdit()
        self.url_input.setObjectName("UrlInput")
        self.url_input.setPlaceholderText("Tempel URL YouTube / Playlist atau ketik kata kunci pencarian...")
        self.url_input.returnPressed.connect(self.trigger_fetch)
        self.url_input.textChanged.connect(self._on_text_changed)
        s_layout.addWidget(self.url_input, 1)

        self.submit_btn = QPushButton()
        self.submit_btn.setObjectName("IconBtn")
        self.submit_btn.setToolTip("Analisis URL")
        self.submit_btn.setIconSize(QSize(20, 20))
        self.submit_btn.clicked.connect(self.trigger_fetch)
        s_layout.addWidget(self.submit_btn)

        top_layout.addWidget(search_box, 1)

        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("IconBtn")
        self.theme_btn.setToolTip("Ganti Tema Gelap / Terang")
        self.theme_btn.setIconSize(QSize(22, 22))
        self.theme_btn.clicked.connect(self.toggle_theme)
        top_layout.addWidget(self.theme_btn)

        self.login_btn = QPushButton()
        self.login_btn.setObjectName("IconBtn")
        self.login_btn.setIconSize(QSize(22, 22))
        self.login_btn.clicked.connect(self.open_login_dialog)
        top_layout.addWidget(self.login_btn)

        self.settings_btn = QPushButton()
        self.settings_btn.setObjectName("IconBtn")
        self.settings_btn.setToolTip("Pengaturan")
        self.settings_btn.setIconSize(QSize(22, 22))
        self.settings_btn.clicked.connect(self.open_settings_dialog)
        top_layout.addWidget(self.settings_btn)

        main_layout.addWidget(top_bar)

        self.loading_bar = QProgressBar()
        self.loading_bar.setRange(0, 0)
        self.loading_bar.setFixedHeight(3)
        self.loading_bar.setVisible(False)
        main_layout.addWidget(self.loading_bar)

        self.content_stack = QVBoxLayout()
        self.content_stack.setContentsMargins(20, 16, 20, 12)

        self.empty_widget = QWidget()
        empty_lay = QVBoxLayout(self.empty_widget)
        empty_lay.setAlignment(Qt.AlignCenter)
        empty_lay.setSpacing(14)

        self.hero_logo_lbl = QLabel()
        self.hero_logo_lbl.setAlignment(Qt.AlignCenter)
        empty_lay.addWidget(self.hero_logo_lbl)

        self.hero_title = QLabel("Tempel <b>URL YouTube</b> atau masukkan <b>kata kunci</b> untuk memulai")
        self.hero_title.setAlignment(Qt.AlignCenter)
        empty_lay.addWidget(self.hero_title)

        self.hero_sub = QLabel(
            f"Mendukung Video Tunggal, Playlist Multi-Select, & Auto-Upscale ({self.encoder} + CPU Fallback)"
        )
        self.hero_sub.setObjectName("MutedText")
        self.hero_sub.setAlignment(Qt.AlignCenter)
        empty_lay.addWidget(self.hero_sub)

        self.content_stack.addWidget(self.empty_widget, 1)

        self.queue_container = QWidget()
        self.queue_container.setVisible(False)
        q_outer = QVBoxLayout(self.queue_container)
        q_outer.setContentsMargins(0, 0, 0, 0)
        q_outer.setSpacing(10)

        header_row = QHBoxLayout()
        lbl_file = QLabel("Daftar Unduhan & Upscaling")
        lbl_file.setStyleSheet("font-weight: 700; font-size: 14px;")
        self.clear_done_btn = QPushButton("Bersihkan yang Selesai")
        self.clear_done_btn.setObjectName("SecondaryBtn")
        self.clear_done_btn.clicked.connect(self.clear_completed)
        header_row.addWidget(lbl_file)
        header_row.addStretch()
        header_row.addWidget(self.clear_done_btn)
        q_outer.addLayout(header_row)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.list_host = QWidget()
        self.list_host.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.list_layout = QVBoxLayout(self.list_host)
        self.list_layout.setContentsMargins(0, 0, 4, 0)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch()

        self.scroll_area.setWidget(self.list_host)
        q_outer.addWidget(self.scroll_area, 1)

        self.content_stack.addWidget(self.queue_container, 1)
        main_layout.addLayout(self.content_stack, 1)

        # Footer fixed di bagian bawah jendela (selalu diam saat list di-scroll)
        self.footer_bar = QFrame()
        self.footer_bar.setObjectName("FooterBar")
        self.footer_bar.setFixedHeight(32)
        footer_layout = QHBoxLayout(self.footer_bar)
        footer_layout.setContentsMargins(16, 0, 16, 0)

        self.footer_lbl = QLabel(self._build_copyright_text())
        self.footer_lbl.setAlignment(Qt.AlignCenter)
        footer_layout.addWidget(self.footer_lbl, 1)

        self.about_btn = QPushButton("About")
        self.about_btn.setCursor(Qt.PointingHandCursor)
        self.about_btn.setToolTip("Tentang Aplikasi & Informasi Versi")
        self.about_btn.clicked.connect(self._show_about_dialog)
        footer_layout.addWidget(self.about_btn, 0, Qt.AlignRight | Qt.AlignVCenter)

        self.version_lbl = QLabel(f"v{APP_VERSION}")
        self.version_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.version_lbl.setToolTip(f"Versi terpasang: v{APP_VERSION}")
        footer_layout.addWidget(self.version_lbl, 0, Qt.AlignRight | Qt.AlignVCenter)

        main_layout.addWidget(self.footer_bar)
        self.setCentralWidget(root)

    def _show_about_dialog(self):
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl

        dlg = QDialog(self)
        dlg.setWindowTitle("About - Scanpro YT Downloader")
        dlg.setFixedWidth(450)

        bg = "#18181b" if self.is_dark else "#ffffff"
        fg = "#f4f4f6" if self.is_dark else "#18181b"
        sub = "#a1a1aa" if self.is_dark else "#52525b"
        card = "#27272a" if self.is_dark else "#f4f4f5"
        dlg.setStyleSheet(f"QDialog {{ background-color: {bg}; color: {fg}; }} QLabel {{ color: {fg}; }}")

        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(12)

        hdr = QHBoxLayout()
        ico_lbl = QLabel()
        ico_lbl.setPixmap(self.windowIcon().pixmap(48, 48))
        hdr.addWidget(ico_lbl)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        t1 = QLabel("<b>Scanpro YouTube Downloader & Auto-Upscaler</b>")
        t1.setStyleSheet("font-size: 14px;")
        t2 = QLabel(f"Versi v{APP_VERSION} (Windows 64-bit) \u2022 Oleh Moh. Aan Khunaifi")
        t2.setStyleSheet(f"font-size: 11px; color: {sub};")
        title_box.addWidget(t1)
        title_box.addWidget(t2)
        hdr.addLayout(title_box, 1)
        lay.addLayout(hdr)

        desc = QLabel(
            "Aplikasi pengunduh video & audio YouTube berkecepatan tinggi dengan fitur:\n"
            "\u2022 Unduh video hingga 1080p60 / 4K & ekstraksi audio MP3 192kbps\n"
            "\u2022 Dukungan Playlist multi-select dengan antrean paralel\n"
            "\u2022 Auto-Upscale video (NVIDIA NVENC / Intel QSV / AMD AMF / CPU)\n"
            "\u2022 Integrasi Login Akun Google & Auto-Update otomatis dari GitHub"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(f"background-color: {card}; border-radius: 8px; padding: 12px; font-size: 12px;")
        lay.addWidget(desc)

        btn_row = QHBoxLayout()
        gh_btn = QPushButton("GitHub")
        gh_btn.setCursor(Qt.PointingHandCursor)
        gh_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://github.com/aanarewak/YoutubeDownloader")))

        sw_btn = QPushButton("Dukung (Saweria)")
        sw_btn.setCursor(Qt.PointingHandCursor)
        sw_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://saweria.co/aanarewak")))

        close_btn = QPushButton("Tutup")
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(dlg.accept)

        btn_row.addWidget(gh_btn)
        btn_row.addWidget(sw_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(close_btn)
        lay.addLayout(btn_row)

        dlg.exec()

    def _apply_theme(self):
        tip_css = (
            "QToolTip { background-color: #1f1f26; color: #f4f4f6; border: 1px solid #3f3f46; padding: 6px 10px; border-radius: 6px; font-size: 12px; }"
            if self.is_dark
            else "QToolTip { background-color: #ffffff; color: #18181b; border: 1px solid #d4d4d8; padding: 6px 10px; border-radius: 6px; font-size: 12px; }"
        )
        footer_css = (
            "QFrame#FooterBar { background-color: #121216; border-top: 1px solid #27272a; }"
            if self.is_dark
            else "QFrame#FooterBar { background-color: #f4f4f5; border-top: 1px solid #e4e4e7; }"
        )
        self.setStyleSheet(build_stylesheet(self.is_dark) + "\n" + tip_css + "\n" + footer_css)
        apply_native_titlebar_theme(self, self.is_dark)

        pal = DARK_PALETTE if self.is_dark else LIGHT_PALETTE
        ico = pal["text"]
        muted = pal["text_muted"]

        self.footer_lbl.setStyleSheet(f"font-size: 11px; color: {muted};")
        if hasattr(self, "version_lbl"):
            self.version_lbl.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {muted}; padding-left: 8px;")
        if hasattr(self, "about_btn"):
            border_c = "#3f3f46" if self.is_dark else "#d4d4d8"
            self.about_btn.setStyleSheet(
                f"QPushButton {{ font-size: 11px; color: {muted}; background: transparent; border: 1px solid {border_c}; border-radius: 4px; padding: 1px 8px; }}"
                f"QPushButton:hover {{ color: {pal['text']}; border-color: #3b82f6; }}"
            )
        self.hero_title.setStyleSheet(f"font-size: 16px; color: {pal['text']};")
        self.hero_sub.setStyleSheet(f"font-size: 13px; color: {pal['text_muted']};")
        self.search_icon_lbl.setPixmap(icon_search(muted, 20).pixmap(20, 20))
        self.submit_btn.setIcon(icon_arrow_right(ico, 20))
        self.theme_btn.setIcon(icon_sun("#fbbf24", 22) if self.is_dark else icon_moon(ico, 22))
        self.settings_btn.setIcon(icon_settings(ico, 22))
        self.hero_logo_lbl.setPixmap(build_hero_logo(pal["hero_logo"], 124, 86))

        if self.config.is_authenticated():
            self.login_btn.setIcon(icon_key_user("#22c55e", 22))
            self.login_btn.setToolTip("Akun Google Terhubung (Klik untuk kelola)")
        else:
            self.login_btn.setIcon(icon_key_user(ico, 22))
            self.login_btn.setToolTip("Login Akun Google (Opsional untuk video 18+)")

        for item in self.queue_items:
            item._apply_icons(self.is_dark)

    def toggle_theme(self):
        self.is_dark = not self.is_dark
        self.config.set("theme", "dark" if self.is_dark else "light")
        self._apply_theme()

    def _on_text_changed(self, text: str):
        if not self.config.get("auto_clipboard", False):
            return
        clean = text.strip()
        if clean != self._last_auto_url and re.match(r"^https?://(www\.)?(youtube\.com|youtu\.be)/", clean):
            self._last_auto_url = clean
            self.trigger_fetch()

    def trigger_fetch(self):
        query = self.url_input.text().strip()
        if not query or (self.info_worker and self.info_worker.isRunning()):
            return
        self.loading_bar.setVisible(True)
        self.submit_btn.setEnabled(False)
        self.url_input.setEnabled(False)

        self.info_worker = InfoWorker(query, self.config.get_strategy_chain())
        self.info_worker.result_ready.connect(self._on_info_ready)
        self.info_worker.error_occurred.connect(self._on_info_error)
        self.info_worker.start()

    def _on_info_ready(self, meta: dict):
        self.loading_bar.setVisible(False)
        self.submit_btn.setEnabled(True)
        self.url_input.setEnabled(True)

        if meta.get("kind") == "playlist":
            dlg = PlaylistDialog(meta, self.encoder, self)
            if dlg.exec() and dlg.selected_tasks:
                self.url_input.clear()
                for t in dlg.selected_tasks:
                    self._enqueue_task(t)
        else:
            dlg = SingleVideoDialog(meta, self.encoder, self)
            if dlg.exec() and dlg.selected_task:
                self.url_input.clear()
                self._enqueue_task(dlg.selected_task)

    def _on_info_error(self, err: str):
        self.loading_bar.setVisible(False)
        self.submit_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        lower = err.lower()
        if ("confirm you" in lower or "not a bot" in lower or "sign in" in lower or "age" in lower) and not self.config.is_authenticated():
            msg = (
                "Video ini dibatasi oleh YouTube (verifikasi usia / privat / pembatasan bot).\n"
                "Silakan login dengan akun Google Anda untuk melanjutkan.\n\n"
                f"Detail Error:\n{err}"
            )
            dlg = ErrorDialog(
                "Video Memerlukan Login Akun Google",
                msg,
                is_warning=True,
                show_login=True,
                parent=self,
            )
            if dlg.exec() and dlg.login_requested:
                self.open_login_dialog()
        else:
            dlg = ErrorDialog(
                "Gagal Memuat Video",
                err,
                is_warning=False,
                show_login=False,
                parent=self,
            )
            dlg.exec()

    def _enqueue_task(self, task: dict):
        self.empty_widget.setVisible(False)
        self.queue_container.setVisible(True)

        widget = QueueItemWidget(task, self.config, self.encoder, self.is_dark, self)
        widget.state_changed.connect(self._schedule_queue)
        self.queue_items.insert(0, widget)
        self.list_layout.insertWidget(0, widget)
        self._schedule_queue()

    def _schedule_queue(self):
        limit = int(self.config.get("parallel_limit", 2))
        running = sum(1 for w in self.queue_items if w.status in ("running", "paused"))
        if running >= limit:
            return
        for w in reversed(self.queue_items):
            if w.status == "queued":
                w.start_task()
                running += 1
                if running >= limit:
                    break

    def clear_completed(self):
        remaining = []
        for w in self.queue_items:
            if w.status in ("done", "failed", "cancelled"):
                self.list_layout.removeWidget(w)
                w.deleteLater()
            else:
                remaining.append(w)
        self.queue_items = remaining
        if not self.queue_items:
            self.queue_container.setVisible(False)
            self.empty_widget.setVisible(True)

    def open_login_dialog(self):
        dlg = GoogleLoginDialog(self.config, self)
        if dlg.exec():
            self._apply_theme()

    def open_settings_dialog(self):
        dlg = SettingsDialog(self.config, self.encoder, self)
        if dlg.exec():
            self.is_dark = self._resolve_initial_dark_mode()
            self._apply_theme()
            self._schedule_queue()


if __name__ == "__main__":
    QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Scanpro.YouTubeDownloader.1.0.3")
        except Exception:
            pass
    app = QApplication(sys.argv)
    ico_file = get_icon_path()
    app_icon = QIcon(ico_file) if ico_file else build_app_icon()
    app.setWindowIcon(app_icon)
    win = ScanproMainWindow(app_icon)
    win.show()
    check_for_forced_update(win)
    sys.exit(app.exec())