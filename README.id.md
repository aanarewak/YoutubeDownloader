# YouTube Downloader & Auto-Upscaler (ScanproYT)

> **Bahasa:** [English](README.md) | **Bahasa Indonesia**

[![Download Windows](https://img.shields.io/badge/Download-Windows%20(64--bit)-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/aanarewak/YoutubeDownloader/releases/download/windows-v1.0.3/ScanproYT_Setup_v1.0.3.exe)
[![Download Android](https://img.shields.io/badge/Download-Android%20(APK)-3DDC84?style=for-the-badge&logo=android&logoColor=white)](https://github.com/aanarewak/YoutubeDownloader/releases/download/android-v1.0.3/YouTube_Downloader_Android_v1.0.3.apk)
[![Donate Saweria](https://img.shields.io/badge/Donate-Saweria-F59E0B?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://saweria.co/aanarewak)

![Release](https://img.shields.io/badge/release-v1.0.3-blue?style=flat-square)
![Downloads](https://img.shields.io/github/downloads/aanarewak/YoutubeDownloader/total?style=flat-square&color=brightgreen)
![Stars](https://img.shields.io/github/stars/aanarewak/YoutubeDownloader?style=flat-square&color=yellow)
![License](https://img.shields.io/github/license/aanarewak/YoutubeDownloader?style=flat-square)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Android-lightgrey?style=flat-square)

<table>
  <tr>
    <td align="center">
      Proyek ini gratis, <i>open-source</i>, dan didukung oleh komunitas. <a href="https://saweria.co/aanarewak"><b>Dukung pengembang melalui Saweria!</b></a>
    </td>
  </tr>
</table>

<p align="center">
  <img src="mobile-android/assets/app_icon.png" width="160" alt="YouTube Downloader Logo" />
</p>

**YouTube Downloader & Auto-Upscaler (ScanproYT)** adalah aplikasi pengunduh video dan audio YouTube lintas platform (**Windows 64-bit** & **Android**) yang dilengkapi fitur **Auto-Upscaling** (NVENC / QSV / AMF / CPU), **Playlist Multi-Select**, **browser YouTube tanpa iklan**, serta **Login Akun Google** terintegrasi.

## Fitur Utama

* **Resolusi Asli & Auto-Upscaling:** Mengunduh video hingga kualitas tertinggi (`1080p60` / `4K`) menggunakan `yt-dlp`, **QuickJS** (`qjs.exe`), dan solver `ejs:github`, serta dukungan peningkatan resolusi otomatis (*upscaling*) dengan FFmpeg.
* **Ekstraksi Audio MP3:** Konversi langsung ke format `MP3 192kbps` lengkap dengan metadata dan *thumbnail*.
* **Playlist Multi-Select & Antrean Paralel:** Pilih beberapa video sekaligus dari tautan *playlist* dan unduh secara bersamaan.
* **Integrasi Share & Browser Tanpa Iklan (Android):** Bagikan tautan langsung dari aplikasi YouTube resmi atau jelajahi YouTube melalui tab browser bawaan bebas iklan.
* **Login Akun Google Terintegrasi:** Akses video terbatas usia maupun konten yang memerlukan autentikasi akun.

## Download

* 🪟 **Windows 10/11 (64-bit Installer):** [`ScanproYT_Setup_v1.0.3.exe`](https://github.com/aanarewak/YoutubeDownloader/releases/download/windows-v1.0.3/ScanproYT_Setup_v1.0.3.exe) ([Halaman Rilis Windows](https://github.com/aanarewak/YoutubeDownloader/releases/tag/windows-v1.0.3))
* 💼 **Windows Portable (ZIP):** [`ScanproYT_Portable_v1.0.3.zip`](https://github.com/aanarewak/YoutubeDownloader/releases/download/windows-v1.0.3/ScanproYT_Portable_v1.0.3.zip) *(ekstrak semua file ke satu folder lalu jalankan `ScanproYT.exe`)*
* 🤖 **Android (APK):** [`YouTube_Downloader_Android_v1.0.3.apk`](https://github.com/aanarewak/YoutubeDownloader/releases/download/android-v1.0.3/YouTube_Downloader_Android_v1.0.3.apk) ([Halaman Rilis Android](https://github.com/aanarewak/YoutubeDownloader/releases/tag/android-v1.0.3))
* 📦 **Semua Versi & Catatan Rilis:** [GitHub Releases](https://github.com/aanarewak/YoutubeDownloader/releases)

### Verifikasi Keamanan & Catatan Instalasi

File biner Windows saat ini belum menggunakan sertifikat *code signing*, sehingga Windows SmartScreen dapat menampilkan peringatan saat pertama kali dijalankan. Verifikasi *checksum* file terlebih dahulu menggunakan file `SHA256SUMS` yang tertera pada halaman rilis sebelum memasangnya.

**Verifikasi SHA-256 di Windows (PowerShell):**
```powershell
Get-FileHash .\ScanproYT_Setup_v1.0.3.exe -Algorithm SHA256
```

* **Windows:** Setelah *checksum* cocok, jika SmartScreen menampilkan *"Windows protected your PC"*, klik **More info** → **Run anyway**.
* **Android:** Jika Play Protect memunculkan pemberitahuan saat memasang APK di luar Google Play, ketuk **Detail selengkapnya** → **Tetap instal**.

## Tangkapan Layar (Screenshots)

### Desktop (Windows)

| Dark Mode | Light Mode |
| :---: | :---: |
| ![Desktop Dark](docs/screenshots/desktop-ui-dark.png) | ![Desktop Light](docs/screenshots/desktop-ui-light.png) |

### Mobile (Android)

| Dark Mode (1) | Dark Mode (2) | Light Mode (1) | Light Mode (2) |
| :---: | :---: | :---: | :---: |
| ![Android Dark 1](docs/screenshots/android-ui-dark-1.png) | ![Android Dark 2](docs/screenshots/android-ui-dark-2.png) | ![Android Light 1](docs/screenshots/android-ui-light-1.png) | ![Android Light 2](docs/screenshots/android-ui-light-2.png) |

## Struktur Repositori

* `desktop-windows/` — Aplikasi desktop Windows (Python, PySide6, PyInstaller, Inno Setup).
* `mobile-android/` — Aplikasi mobile Android (Flutter, Kotlin, `youtubedl-android`, FFmpeg).

## Build dari Source Code

File biner rilis resmi dibangun secara terbuka melalui **GitHub Actions** dan dilengkapi *checksum* SHA-256.

### Windows Desktop (`desktop-windows/`)
Prasyarat: Python, **Inno Setup 6**, serta `yt-dlp.exe`, `ffmpeg.exe`, dan `qjs.exe` di dalam folder `desktop-windows/bin/`.

```powershell
cd desktop-windows
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
pyinstaller --noconfirm --clean ScanproYT.spec
```

Kompilasi installer menggunakan **Inno Setup 6** (`ISCC.exe`) pada file `desktop-windows/installer.iss`.

### Android Mobile (`mobile-android/`)
```bash
cd mobile-android
flutter pub get
flutter build apk --release
```

## Pemecahan Masalah (Troubleshooting)

* **Hanya terdeteksi 360p atau 720p:** Tunggu pembaruan otomatis `yt-dlp` di latar belakang selesai, pastikan Anda menggunakan rilis terbaru, atau gunakan tombol **Login Akun Google** (ikon **Kunci**) untuk video yang membatasi akses tamu.
* **Peringatan antivirus / SmartScreen:** Hal ini umum terjadi pada executable PyInstaller yang belum di-*sign*. Selalu cocokkan hash SHA-256 file unduhan dengan halaman rilis GitHub, atau bangun langsung dari *source code*.

## Keamanan, Kontribusi & Lisensi

* **Kebijakan Keamanan & Verifikasi Checksum:** Baca [SECURITY.md](SECURITY.md).
* **Panduan Kontribusi:** Laporan *bug*, usulan fitur, dan *pull request* diterima melalui [CONTRIBUTING.md](CONTRIBUTING.md).
* **Lisensi:** *Open-source* sesuai ketentuan di dalam [LICENSE](LICENSE).

## Komponen Pihak Ketiga

ScanproYT dibangun di atas beberapa proyek *open-source*:
* [`yt-dlp`](https://github.com/yt-dlp/yt-dlp)
* [`FFmpeg`](https://ffmpeg.org/)
* [`QuickJS (quickjs-ng)`](https://github.com/quickjs-ng/quickjs)
* [`PySide6` / Qt](https://www.qt.io/)
* [`Flutter`](https://flutter.dev/)
* [`youtubedl-android`](https://github.com/yausername/youtubedl-android)

## Sangkalan (Disclaimer)

Aplikasi ini ditujukan untuk mengunduh konten milik Anda sendiri atau konten yang Anda miliki izinnya, sesuai dengan Ketentuan Layanan YouTube serta peraturan hukum yang berlaku.

---

© 2026 Moh. Aan Khunaifi — Dilisensikan berdasarkan ketentuan pada [LICENSE](LICENSE).
