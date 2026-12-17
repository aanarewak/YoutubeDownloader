# YouTube Downloader & Auto-Upscaler (ScanproYT)
> **Language:** **English** | [Bahasa Indonesia](README.id.md)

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
      This project is free, open-source, and community-supported. <a href="https://saweria.co/aanarewak"><b>Support development on Saweria!</b></a>
    </td>
  </tr>
</table>

<p align="center">
  <img src="mobile-android/assets/app_icon.png" width="160" alt="YouTube Downloader Logo" />
</p>

**YouTube Downloader & Auto-Upscaler (ScanproYT)** is a cross-platform YouTube video and audio downloader for **Windows (64-bit)** and **Android**, featuring **Auto-Upscaling** (NVENC / QSV / AMF / CPU), **Playlist Multi-Select**, an **ad-free built-in YouTube browser**, and integrated **Google Account sign-in**.

## Key Features

* **Original Resolution & Auto-Upscaling:** Downloads video up to maximum available quality (`1080p60` / `4K`) using `yt-dlp`, **QuickJS** (`qjs.exe`), and the `ejs:github` remote solver, with optional FFmpeg auto-upscaling.
* **MP3 Audio Extraction:** Converts audio directly to `MP3 192kbps` with embedded metadata and thumbnails.
* **Playlist Multi-Select & Parallel Queue:** Select multiple items from a playlist link and download them concurrently.
* **Share Integration & Ad-Free Browser (Android):** Share links directly from the official YouTube app or browse YouTube inside the built-in ad-free tab.
* **Integrated Google Sign-In:** Access age-restricted videos and content that requires account authentication.

## Download

* 🪟 **Windows 10/11 (64-bit Installer):** [`ScanproYT_Setup_v1.0.3.exe`](https://github.com/aanarewak/YoutubeDownloader/releases/download/windows-v1.0.3/ScanproYT_Setup_v1.0.3.exe) ([Windows Release Notes](https://github.com/aanarewak/YoutubeDownloader/releases/tag/windows-v1.0.3))
* 💼 **Windows Portable (ZIP):** [`ScanproYT_Portable_v1.0.3.zip`](https://github.com/aanarewak/YoutubeDownloader/releases/download/windows-v1.0.3/ScanproYT_Portable_v1.0.3.zip) *(extract all files and run `ScanproYT.exe`)*
* 🤖 **Android (APK):** [`YouTube_Downloader_Android_v1.0.3.apk`](https://github.com/aanarewak/YoutubeDownloader/releases/download/android-v1.0.3/YouTube_Downloader_Android_v1.0.3.apk) ([Android Release Notes](https://github.com/aanarewak/YoutubeDownloader/releases/tag/android-v1.0.3))
* 📦 **All Releases & Changelogs:** [GitHub Releases](https://github.com/aanarewak/YoutubeDownloader/releases)

### Security Verification & Installation Notes

Windows binaries are currently **not code-signed**, so Windows SmartScreen may display a warning on first launch. Please verify the file checksum against the `SHA256SUMS` file published on the release page before proceeding.

**Verify SHA-256 on Windows (PowerShell):**
```powershell
Get-FileHash .\ScanproYT_Setup_v1.0.3.exe -Algorithm SHA256
```

* **Windows:** After verifying the checksum, if SmartScreen shows *"Windows protected your PC"*, click **More info** → **Run anyway**.
* **Android:** If Play Protect prompts when installing the APK outside Google Play, tap **More details** → **Install anyway**.

## Screenshots

### Desktop (Windows)

| Dark Mode | Light Mode |
| :---: | :---: |
| ![Desktop Dark](docs/screenshots/desktop-ui-dark.png) | ![Desktop Light](docs/screenshots/desktop-ui-light.png) |

### Mobile (Android)

| Dark Mode (1) | Dark Mode (2) | Light Mode (1) | Light Mode (2) |
| :---: | :---: | :---: | :---: |
| ![Android Dark 1](docs/screenshots/android-ui-dark-1.png) | ![Android Dark 2](docs/screenshots/android-ui-dark-2.png) | ![Android Light 1](docs/screenshots/android-ui-light-1.png) | ![Android Light 2](docs/screenshots/android-ui-light-2.png) |

## Repository Structure

* `desktop-windows/` — Windows desktop application (Python, PySide6, PyInstaller, Inno Setup).
* `mobile-android/` — Android mobile application (Flutter, Kotlin, `youtubedl-android`, FFmpeg).

## Building from Source

Official release binaries are built transparently via **GitHub Actions** and accompanied by SHA-256 checksums.

### Windows Desktop (`desktop-windows/`)
Prerequisites: Python, **Inno Setup 6**, and `yt-dlp.exe`, `ffmpeg.exe`, and `qjs.exe` placed inside `desktop-windows/bin/`.

```powershell
cd desktop-windows
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
pyinstaller --noconfirm --clean ScanproYT.spec
```

Compile the installer with **Inno Setup 6** (`ISCC.exe`) using `desktop-windows/installer.iss`.

### Android Mobile (`mobile-android/`)
```bash
cd mobile-android
flutter pub get
flutter build apk --release
```

## Troubleshooting

* **Only 360p or 720p is detected:** Wait for the background `yt-dlp` update to finish, ensure you are on the latest release, or use the built-in **Google Sign-In** (**Key** icon) for videos that restrict guest access.
* **False positive / SmartScreen prompt:** Common for unsigned PyInstaller executables. Always compare the downloaded file's SHA-256 hash against the GitHub Release page, or build directly from source.

## Security, Contributing & License

* **Security Policy & Checksum Verification:** See [SECURITY.md](SECURITY.md).
* **Contributing:** Bug reports, feature requests, and pull requests are welcome—see [CONTRIBUTING.md](CONTRIBUTING.md).
* **License:** Open-source under the terms in [LICENSE](LICENSE).

## Third-Party Components

ScanproYT builds on the following open-source projects:
* [`yt-dlp`](https://github.com/yt-dlp/yt-dlp)
* [`FFmpeg`](https://ffmpeg.org/)
* [`QuickJS (quickjs-ng)`](https://github.com/quickjs-ng/quickjs)
* [`PySide6` / Qt](https://www.qt.io/)
* [`Flutter`](https://flutter.dev/)
* [`youtubedl-android`](https://github.com/yausername/youtubedl-android)

## Disclaimer

This tool is intended for downloading content you own or have permission to download, in compliance with YouTube's Terms of Service and applicable local laws.

---

© 2026 Moh. Aan Khunaifi — Licensed under the terms specified in [LICENSE](LICENSE).
