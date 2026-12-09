import time
from PySide6.QtCore import QSize, Qt, QThreadPool, QTimer, QUrl
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QSlider, QStyle, QTextEdit, QVBoxLayout
)
from core.engine import ThumbnailTask, ThumbnailWorker, UpdateYtDlpWorker, format_duration
from core.paths import get_session_cookie_path, get_web_profile_dir
from ui.theme import apply_native_titlebar_theme

try:
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
    from PySide6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


class ThemedDialog(QDialog):
    def showEvent(self, event):
        super().showEvent(event)
        apply_native_titlebar_theme(self, getattr(self.parent(), "is_dark", True))


class ErrorDialog(ThemedDialog):
    """Popup error kustom dengan teks yang dapat di-select & di-copy bebas."""
    def __init__(self, title: str, message: str, is_warning: bool = False, show_login: bool = False, parent=None):
        super().__init__(parent)
        self.message = message
        self.login_requested = False
        self.setWindowTitle(title)
        self.setMinimumWidth(470)
        self.resize(520, 270)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        head_row = QHBoxLayout()
        head_row.setSpacing(10)
        icon_lbl = QLabel()
        std_ico = QStyle.SP_MessageBoxWarning if is_warning else QStyle.SP_MessageBoxCritical
        icon_lbl.setPixmap(self.style().standardIcon(std_ico).pixmap(28, 28))
        head_row.addWidget(icon_lbl)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size: 15px; font-weight: 700;")
        head_row.addWidget(title_lbl, 1)
        layout.addLayout(head_row)

        self.text_box = QTextEdit()
        self.text_box.setReadOnly(True)
        self.text_box.setPlainText(message)
        self.text_box.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        self.text_box.setStyleSheet(
            "QTextEdit { border: 1px solid rgba(128,128,128,0.35); border-radius: 8px; "
            "padding: 10px; font-family: Consolas, 'Segoe UI', monospace; font-size: 12px; }"
        )
        layout.addWidget(self.text_box, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        if show_login:
            login_btn = QPushButton("Login Akun Google")
            login_btn.setObjectName("PrimaryBtn")
            login_btn.clicked.connect(self._on_login)
            btn_row.addWidget(login_btn, 1)

        self.copy_btn = QPushButton("Salin Error")
        self.copy_btn.setObjectName("SecondaryBtn")
        self.copy_btn.clicked.connect(self._copy_text)
        btn_row.addWidget(self.copy_btn, 1)

        close_btn = QPushButton("Tutup")
        close_btn.setObjectName("SecondaryBtn" if show_login else "PrimaryBtn")
        close_btn.clicked.connect(self.reject)
        btn_row.addWidget(close_btn, 1)

        layout.addLayout(btn_row)

    def _copy_text(self):
        QApplication.clipboard().setText(self.message)
        self.copy_btn.setText("Tersalin!")
        QTimer.singleShot(1600, lambda: self.copy_btn.setText("Salin Error"))

    def _on_login(self):
        self.login_requested = True
        self.accept()


class SingleVideoDialog(ThemedDialog):
    def __init__(self, meta: dict, encoder: str, parent=None):
        super().__init__(parent)
        self.meta = meta
        self.encoder = encoder
        self.selected_task = None
        self.setWindowTitle("Detail Unduhan Video")
        self.setFixedWidth(480)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel(self.meta["title"])
        title.setWordWrap(True)
        title.setStyleSheet("font-size: 15px; font-weight: 700;")
        layout.addWidget(title)

        sub = QLabel(f"{self.meta['author']}   •   Durasi: {format_duration(self.meta['duration'])}")
        sub.setObjectName("MutedText")
        layout.addWidget(sub)

        self.thumb_label = QLabel("Memuat thumbnail...")
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setFixedHeight(235)
        self.thumb_label.setStyleSheet("background-color: #0e0e12; color: #a1a1aa; border-radius: 10px;")
        layout.addWidget(self.thumb_label)

        self.thumb_worker = ThumbnailWorker(self.meta.get("thumbnails", []))
        self.thumb_worker.loaded.connect(self._set_thumbnail)
        self.thumb_worker.start()

        lbl_fmt = QLabel("Pilih Format & Resolusi:")
        lbl_fmt.setStyleSheet("font-weight: 600;")
        layout.addWidget(lbl_fmt)

        self.combo = QComboBox()
        native = sorted(self.meta.get("available_resolutions", []), reverse=True)
        max_native = max(native) if native else 0

        res_fps = self.meta.get("res_fps", {})
        for h in native:
            if h >= 360:
                fps = res_fps.get(h, 30)
                fps_tag = f"{fps}" if fps >= 50 else ""
                self.combo.addItem(
                    f"{h}p{fps_tag}  MP4  —  Resolusi Asli (Direct)",
                    ("video", h, "none", f"{h}p{fps_tag} Asli")
                )

        for h in [1080, 1440, 2160]:
            if h > max_native:
                self.combo.addItem(
                    f"{h}p  MP4  —  Auto-Upscale ({self.encoder})",
                    ("video", h, "force", f"{h}p Upscale")
                )

        self.combo.addItem("Audio Only  MP3 192kbps  —  Direct", ("audio", 0, "none", "MP3 192k"))
        self.combo.setCurrentIndex(0)
        layout.addWidget(self.combo)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.dl_btn = QPushButton("DOWNLOAD")
        self.dl_btn.setObjectName("PrimaryBtn")
        self.dl_btn.clicked.connect(self._confirm)

        cancel_btn = QPushButton("BATAL")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.dl_btn, 1)
        btn_row.addWidget(cancel_btn, 1)
        layout.addLayout(btn_row)

    def _set_thumbnail(self, pix: QPixmap):
        scaled = pix.scaled(self.thumb_label.width(), self.thumb_label.height(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        self.thumb_label.setPixmap(scaled)

    def _confirm(self):
        mode, height, upscale, badge = self.combo.currentData()
        self.selected_task = {
            "url": self.meta["url"],
            "title": self.meta["title"],
            "thumbnails": self.meta.get("thumbnails", []),
            "duration": self.meta.get("duration", 0),
            "mode": mode,
            "height": height,
            "upscale": upscale,
            "badge": badge,
        }
        self.accept()


class PlaylistDialog(ThemedDialog):
    def __init__(self, playlist_meta: dict, encoder: str, parent=None):
        super().__init__(parent)
        self.playlist_meta = playlist_meta
        self.encoder = encoder
        self.selected_tasks = []
        self.thumb_pool = QThreadPool(self)
        self.thumb_pool.setMaxThreadCount(6)
        self.setWindowTitle("Pilih Video dari Playlist")
        self.resize(580, 580)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        header = QLabel(f"Playlist: {self.playlist_meta['title']}")
        header.setWordWrap(True)
        header.setStyleSheet("font-size: 15px; font-weight: 700;")
        layout.addWidget(header)

        sel_row = QHBoxLayout()
        self.select_all_cb = QCheckBox("Pilih Semua Video")
        self.select_all_cb.setChecked(True)
        self.select_all_cb.stateChanged.connect(self._toggle_all)
        sel_row.addWidget(self.select_all_cb)
        sel_row.addStretch()
        layout.addLayout(sel_row)

        self.list_widget = QListWidget()
        self.list_widget.setIconSize(QSize(84, 48))
        self.list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_widget.setTextElideMode(Qt.ElideRight)

        placeholder = QPixmap(84, 48)
        placeholder.fill(QColor("#111116"))
        default_icon = QIcon(placeholder)

        for idx, entry in enumerate(self.playlist_meta["entries"]):
            text = f"{entry['title']}\n{entry['author']}  •  {format_duration(entry['duration'])}"
            item = QListWidgetItem(default_icon, text)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked)
            item.setData(Qt.UserRole, entry)
            item.setToolTip(f"{entry['title']}\n{entry['author']}  •  {format_duration(entry['duration'])}")
            self.list_widget.addItem(item)

            if entry.get("thumbnails"):
                task = ThumbnailTask(idx, entry["thumbnails"])
                task.signals.loaded.connect(self._on_item_thumb)
                self.thumb_pool.start(task)

        self.list_widget.itemChanged.connect(self._update_count)
        layout.addWidget(self.list_widget, 1)

        opts_row = QHBoxLayout()
        opts_row.setSpacing(10)

        self.format_combo = QComboBox()
        self.format_combo.addItem("MP4 (Video + Audio)", "video")
        self.format_combo.addItem("MP3 (Audio 192kbps)", "audio")
        self.format_combo.currentIndexChanged.connect(self._on_format_change)

        self.quality_combo = QComboBox()
        self.quality_combo.addItem("Kualitas Asli Tertinggi", (0, "none", "Best Asli"))
        self.quality_combo.addItem("1080p (Auto-Upscale jika perlu)", (1080, "auto", "1080p Smart"))
        self.quality_combo.addItem("720p Maksimal", (720, "none", "720p"))
        self.quality_combo.addItem("480p Maksimal", (480, "none", "480p"))

        opts_row.addWidget(self.format_combo, 1)
        opts_row.addWidget(self.quality_combo, 1)
        layout.addLayout(opts_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.dl_btn = QPushButton(f"DOWNLOAD ({len(self.playlist_meta['entries'])})")
        self.dl_btn.setObjectName("PrimaryBtn")
        self.dl_btn.clicked.connect(self._confirm)

        cancel_btn = QPushButton("BATAL")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.dl_btn, 1)
        btn_row.addWidget(cancel_btn, 1)
        layout.addLayout(btn_row)

    def _on_item_thumb(self, idx: int, pix: QPixmap):
        item = self.list_widget.item(idx)
        if item:
            scaled = pix.scaled(84, 48, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            item.setIcon(QIcon(scaled))

    def _on_format_change(self):
        self.quality_combo.setEnabled(self.format_combo.currentData() == "video")

    def _toggle_all(self, state):
        checked = Qt.Checked if state == Qt.Checked.value else Qt.Unchecked
        self.list_widget.blockSignals(True)
        for i in range(self.list_widget.count()):
            self.list_widget.item(i).setCheckState(checked)
        self.list_widget.blockSignals(False)
        self._update_count()

    def _update_count(self):
        count = sum(
            1 for i in range(self.list_widget.count())
            if self.list_widget.item(i).checkState() == Qt.Checked
        )
        self.dl_btn.setText(f"DOWNLOAD ({count})")
        self.dl_btn.setEnabled(count > 0)

    def _confirm(self):
        self.thumb_pool.clear()
        mode = self.format_combo.currentData()
        height, upscale, badge = self.quality_combo.currentData()
        if mode == "audio":
            height, upscale, badge = 0, "none", "MP3 192k"

        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.Checked:
                entry = item.data(Qt.UserRole)
                self.selected_tasks.append({
                    "url": entry["url"],
                    "title": entry["title"],
                    "thumbnails": entry.get("thumbnails", []),
                    "duration": entry.get("duration", 0),
                    "mode": mode,
                    "height": height,
                    "upscale": upscale,
                    "badge": badge,
                })
        self.accept()


class GoogleLoginDialog(ThemedDialog):
    """Jendela Sign-In Akun Google langsung di dalam aplikasi."""
    LOGIN_URL = "https://accounts.google.com/ServiceLogin?service=youtube&passive=true&continue=https%3A%2F%2Fwww.youtube.com%2F"

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self._cookies_map = {}
        self._has_auth_cookie = False
        self.setWindowTitle("Login Akun Google (YouTube)")
        self.resize(500, 660)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 16)

        top_info = QHBoxLayout()
        status_txt = (
            "Status: Akun Google Terhubung (Opsional untuk video 18+ / privat)"
            if self.config.is_authenticated()
            else "Silakan masuk dengan akun Google Anda di bawah ini:"
        )
        self.info_lbl = QLabel(status_txt)
        self.info_lbl.setWordWrap(True)
        self.info_lbl.setStyleSheet("font-weight: 600;")
        top_info.addWidget(self.info_lbl, 1)

        if self.config.is_authenticated():
            logout_btn = QPushButton("Logout Akun")
            logout_btn.setObjectName("SecondaryBtn")
            logout_btn.clicked.connect(self._do_logout)
            top_info.addWidget(logout_btn)

        layout.addLayout(top_info)

        if not HAS_WEBENGINE:
            err = QLabel("Komponen QtWebEngine tidak tersedia di lingkungan Python ini.")
            err.setWordWrap(True)
            layout.addWidget(err)
            return

        self.profile = QWebEngineProfile("ScanproGoogleAuth", self)
        prof_dir = str(get_web_profile_dir())
        self.profile.setPersistentStoragePath(prof_dir)
        self.profile.setCachePath(prof_dir)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.ForcePersistentCookies)

        store = self.profile.cookieStore()
        store.cookieAdded.connect(self._on_cookie_added)
        store.loadAllCookies()

        self.page = QWebEnginePage(self.profile, self)
        self.webview = QWebEngineView(self)
        self.webview.setPage(self.page)
        self.webview.urlChanged.connect(self._on_url_changed)
        self.webview.load(QUrl(self.LOGIN_URL))
        layout.addWidget(self.webview, 1)

        btn_row = QHBoxLayout()
        self.save_btn = QPushButton("SIMPAN SESI LOGIN")
        self.save_btn.setObjectName("PrimaryBtn")
        self.save_btn.clicked.connect(self._save_and_close)

        cancel_btn = QPushButton("TUTUP")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.save_btn, 1)
        btn_row.addWidget(cancel_btn, 1)
        layout.addLayout(btn_row)

    def _on_cookie_added(self, cookie):
        domain = cookie.domain()
        if "youtube.com" not in domain and "google.com" not in domain:
            return
        name = bytes(cookie.name()).decode("utf-8", errors="ignore")
        value = bytes(cookie.value()).decode("utf-8", errors="ignore")
        path = cookie.path() or "/"
        secure = "TRUE" if cookie.isSecure() else "FALSE"
        exp_dt = cookie.expirationDate()
        exp = int(exp_dt.toSecsSinceEpoch()) if exp_dt.isValid() else int(time.time()) + 86400 * 30
        if exp <= 0:
            exp = int(time.time()) + 86400 * 30

        key = (domain, path, name)
        self._cookies_map[key] = (domain, path, secure, exp, name, value)

        if name in ("LOGIN_INFO", "SAPISID", "__Secure-1PSID", "__Secure-3PSID"):
            self._has_auth_cookie = True

    def _on_url_changed(self, url: QUrl):
        host = url.host().lower()
        if ("youtube.com" in host) and self._has_auth_cookie:
            self.info_lbl.setText("Login Google berhasil! Menyimpan sesi...")
            self.info_lbl.setStyleSheet("color: #22c55e; font-weight: 700;")
            QTimer.singleShot(1200, self._save_and_close)

    def _save_and_close(self):
        if not self._cookies_map:
            self.reject()
            return
        lines = ["# Netscape HTTP Cookie File"]
        for domain, path, secure, exp, name, value in self._cookies_map.values():
            flag = "TRUE" if domain.startswith(".") else "FALSE"
            lines.append(f"{domain}\t{flag}\t{path}\t{secure}\t{exp}\t{name}\t{value}")

        cookie_path = get_session_cookie_path()
        cookie_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.config.set("google_logged_in", self._has_auth_cookie)
        self._cleanup_webview()
        self.accept()

    def _do_logout(self):
        if HAS_WEBENGINE and hasattr(self, "profile"):
            self.profile.cookieStore().deleteAllCookies()
        self._cookies_map.clear()
        self._has_auth_cookie = False
        self.config.logout_google()
        self._cleanup_webview()
        self.accept()

    def _cleanup_webview(self):
        if HAS_WEBENGINE and hasattr(self, "webview"):
            self.webview.setPage(None)
            self.page.deleteLater()

    def closeEvent(self, event):
        self._cleanup_webview()
        super().closeEvent(event)


class SettingsDialog(ThemedDialog):
    def __init__(self, config, encoder: str, parent=None):
        super().__init__(parent)
        self.config = config
        self.encoder = encoder
        self.setWindowTitle("Pengaturan Scanpro YT")
        self.setFixedWidth(490)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(20, 20, 20, 20)

        header = QLabel("Pengaturan Aplikasi")
        header.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(header)

        form = QFormLayout()
        form.setSpacing(12)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Ikuti Sistem Windows (System)", "system")
        self.theme_combo.addItem("Mode Gelap (Dark)", "dark")
        self.theme_combo.addItem("Mode Terang (Light)", "light")
        t_idx = self.theme_combo.findData(self.config.get("theme", "system"))
        if t_idx >= 0:
            self.theme_combo.setCurrentIndex(t_idx)
        form.addRow("Tema Tampilan:", self.theme_combo)

        folder_wrap = QHBoxLayout()
        self.out_input = QLineEdit(self.config.get("output_dir"))
        self.out_input.setObjectName("FieldInput")
        browse_btn = QPushButton("Ubah")
        browse_btn.setObjectName("SecondaryBtn")
        browse_btn.clicked.connect(self._browse_folder)
        folder_wrap.addWidget(self.out_input, 1)
        folder_wrap.addWidget(browse_btn)
        form.addRow("Folder Simpan:", folder_wrap)

        self.enc_combo = QComboBox()
        self.enc_combo.addItem(f"Otomatis ({self.encoder} -> CPU Fallback)", "auto")
        self.enc_combo.addItem("CPU Only (libx264 - Kompatibel Semua PC)", "cpu")
        self.enc_combo.addItem("NVIDIA GPU (h264_nvenc)", "h264_nvenc")
        self.enc_combo.addItem("Intel GPU (h264_qsv)", "h264_qsv")
        self.enc_combo.addItem("AMD GPU (h264_amf)", "h264_amf")
        e_idx = self.enc_combo.findData(self.config.get("encoder_mode", "auto"))
        if e_idx >= 0:
            self.enc_combo.setCurrentIndex(e_idx)
        form.addRow("Engine Upscaler:", self.enc_combo)

        slider_wrap = QHBoxLayout()
        self.parallel_slider = QSlider(Qt.Horizontal)
        self.parallel_slider.setRange(1, 5)
        self.parallel_slider.setValue(int(self.config.get("parallel_limit", 2)))
        self.parallel_lbl = QLabel(str(self.parallel_slider.value()))
        self.parallel_slider.valueChanged.connect(lambda v: self.parallel_lbl.setText(str(v)))
        slider_wrap.addWidget(self.parallel_slider, 1)
        slider_wrap.addWidget(self.parallel_lbl)
        form.addRow("Maks. Unduhan Paralel:", slider_wrap)

        layout.addLayout(form)

        self.auto_clip_cb = QCheckBox("Otomatis deteksi link YouTube saat di-paste ke kolom")
        self.auto_clip_cb.setChecked(self.config.get("auto_clipboard", False))
        layout.addWidget(self.auto_clip_cb)

        self.embed_sub_cb = QCheckBox("Sematkan subtitle otomatis (Inject subtitles)")
        self.embed_sub_cb.setChecked(self.config.get("embed_subtitles", False))
        layout.addWidget(self.embed_sub_cb)

        self.embed_meta_cb = QCheckBox("Sematkan thumbnail && metadata tag (Inject media tags)")
        self.embed_meta_cb.setChecked(self.config.get("embed_metadata", True))
        layout.addWidget(self.embed_meta_cb)

        self.skip_exist_cb = QCheckBox("Lewati file yang sudah ada (Skip existing files)")
        self.skip_exist_cb.setChecked(self.config.get("skip_existing", False))
        layout.addWidget(self.skip_exist_cb)

        self.update_btn = QPushButton("Periksa Pembaruan Engine yt-dlp")
        self.update_btn.setObjectName("SecondaryBtn")
        self.update_btn.clicked.connect(self._update_ytdlp)
        layout.addWidget(self.update_btn)

        btn_row = QHBoxLayout()
        save_btn = QPushButton("SIMPAN PENGATURAN")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._save)

        close_btn = QPushButton("TUTUP")
        close_btn.setObjectName("SecondaryBtn")
        close_btn.clicked.connect(self.reject)

        btn_row.addWidget(save_btn, 1)
        btn_row.addWidget(close_btn, 1)
        layout.addLayout(btn_row)

    def _browse_folder(self):
        chosen = QFileDialog.getExistingDirectory(self, "Pilih Folder Simpan", self.out_input.text())
        if chosen:
            self.out_input.setText(chosen)

    def _update_ytdlp(self):
        self.update_btn.setEnabled(False)
        self.update_btn.setText("Memperbarui yt-dlp...")
        self.upd_worker = UpdateYtDlpWorker()
        self.upd_worker.finished_msg.connect(self._on_updated)
        self.upd_worker.start()

    def _on_updated(self, msg: str):
        self.update_btn.setEnabled(True)
        self.update_btn.setText("Periksa Pembaruan Engine yt-dlp")
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Information)
        box.setWindowTitle("Update Engine")
        box.setText(msg)
        box.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        box.exec()

    def _save(self):
        self.config.set("theme", self.theme_combo.currentData())
        self.config.set("output_dir", self.out_input.text().strip())
        self.config.set("encoder_mode", self.enc_combo.currentData())
        self.config.set("parallel_limit", self.parallel_slider.value())
        self.config.set("auto_clipboard", self.auto_clip_cb.isChecked())
        self.config.set("embed_subtitles", self.embed_sub_cb.isChecked())
        self.config.set("embed_metadata", self.embed_meta_cb.isChecked())
        self.config.set("skip_existing", self.skip_exist_cb.isChecked())
        self.accept()