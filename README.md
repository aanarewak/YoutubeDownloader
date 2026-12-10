# YouTube Downloader & Auto-Upscaler

[![Download Windows](https://img.shields.io/badge/Download-Windows%20(64--bit)-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/aanarewak/YoutubeDownloader/releases/download/windows-v1.0.1/ScanproYT_Setup_v1.0.1.exe)
[![Download Android](https://img.shields.io/badge/Download-Android%20(APK)-3DDC84?style=for-the-badge&logo=android&logoColor=white)](https://github.com/aanarewak/YoutubeDownloader/releases/download/android-v1.0.1/YouTube_Downloader_Android_v1.0.1.apk)
[![Donate Saweria](https://img.shields.io/badge/Donate-Saweria-F59E0B?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://saweria.co/aanarewak)

![Release](https://img.shields.io/badge/release-v1.0.1-blue?style=flat-square)
![Downloads](https://img.shields.io/github/downloads/aanarewak/YoutubeDownloader/total?style=flat-square&color=brightgreen)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Android-lightgrey?style=flat-square)

<table>
  <tr>
    <td align="center">
      Pengembangan aplikasi ini sepenuhnya gratis dan didukung oleh komunitas. <a href="https://saweria.co/aanarewak"><b>Dukung pengembang melalui Saweria!</b></a>
    </td>
  </tr>
</table>

<p align="center">
  <img src="mobile-android/assets/app_icon.png" width="160" alt="YouTube Downloader Logo" />
</p>

**YouTube Downloader & Auto-Upscaler** adalah aplikasi pengunduh video dan audio YouTube lintas platform (**Windows** & **Android**) yang dilengkapi fitur **Auto-Upscaling** (NVENC / QSV / AMF / CPU), dukungan **Playlist Multi-Select**, **Browser YT Tanpa Iklan**, serta **Login Akun Google** terintegrasi.

### Fitur Utama

* **Resolusi Asli & Auto-Upscale:** Mendukung pengunduhan video hingga kualitas tertinggi (`1080p60` / `4K`) serta peningkatan resolusi otomatis (*upscaling*) menggunakan FFmpeg.
* **Ekstraksi Audio MP3:** Konversi langsung ke format `MP3 192kbps` lengkap dengan metadata dan *thumbnail*.
* **Playlist Multi-Select & Antrean Paralel:** Pilih beberapa video sekaligus dari tautan *playlist* dan unduh secara bersamaan.
* **Integrasi Share & Browser Tanpa Iklan (Android):** Bagikan tautan langsung dari aplikasi YouTube resmi atau jelajahi YouTube melalui tab browser bawaan bebas iklan.
* **Login Akun Google Terintegrasi:** Akses video terbatas usia maupun konten yang memerlukan autentikasi akun.

## Download

* 🪟 **Windows 10/11 (64-bit):** Unduh langsung [`ScanproYT_Setup_v1.0.1.exe`](https://github.com/aanarewak/YoutubeDownloader/releases/download/windows-v1.0.1/ScanproYT_Setup_v1.0.1.exe) ([Halaman Rilis Windows](https://github.com/aanarewak/YoutubeDownloader/releases/tag/windows-v1.0.1))
* 💼 **Windows Portable (ZIP):** Unduh langsung [`ScanproYT_Portable_v1.0.1.zip`](https://github.com/aanarewak/YoutubeDownloader/releases/download/windows-v1.0.1/ScanproYT_Portable_v1.0.1.zip) *(ekstrak & langsung jalankan)*
* 🤖 **Android (APK):** Unduh langsung [`YouTube_Downloader_Android_v1.0.1.apk`](https://github.com/aanarewak/YoutubeDownloader/releases/download/android-v1.0.1/YouTube_Downloader_Android_v1.0.1.apk) ([Halaman Rilis Android](https://github.com/aanarewak/YoutubeDownloader/releases/tag/android-v1.0.1))
* 📦 **Semua Versi & Catatan Rilis:** Lihat di halaman [GitHub Releases](https://github.com/aanarewak/YoutubeDownloader/releases)

> **Catatan Instalasi:**
> * **Windows:** Jika muncul peringatan biru *"Windows protected your PC"* dari SmartScreen, klik **More info** lalu pilih **Run anyway**.
> * **Android:** Jika muncul pemberitahuan Play Protect saat memasang APK di luar Play Store, ketuk **Detail selengkapnya** lalu pilih **Tetap instal**.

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

## Build dari Source Code (Reproducible Build)

### Windows Desktop (`desktop-windows/`)
```powershell
cd desktop-windows
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
pyinstaller --noconfirm --clean main.spec
```
Kompilasi installer menggunakan **Inno Setup 6** (`ISCC.exe`) pada skrip `.iss` di folder `desktop-windows/`.

### Android Mobile (`mobile-android/`)
```bash
cd mobile-android
flutter pub get
flutter build apk --release
```

## Keamanan, Kontribusi & Lisensi

- **Kebijakan Keamanan & Verifikasi Checksum:** Baca [SECURITY.md](SECURITY.md). Setiap rilis resmi dibangun terbuka melalui GitHub Actions dan dilengkapi file `SHA256SUMS.txt`.
- **Panduan Kontribusi:** Kontribusi, laporan *bug*, dan *pull request* terbuka melalui [CONTRIBUTING.md](CONTRIBUTING.md).
- **Lisensi:** Lihat file [LICENSE](LICENSE).

---

© 2026 Moh. Aan Khunaifi. All rights reserved.
