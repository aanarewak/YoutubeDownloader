# ScanproYT — YouTube Downloader & Video Upscaler

[![Repository](https://img.shields.io/badge/GitHub-aanarewak%2FYoutubeDownloader-blue)](https://github.com/aanarewak/YoutubeDownloader)

**ScanproYT** is a cross-platform YouTube media downloader and video upscaler powered by a local **Python FastAPI** backend (`yt-dlp` + **FFmpeg** with NVIDIA NVENC hardware acceleration) and a **Flutter** client for Windows Desktop and Android.

---

## Key Features

- **Multi-Format Media Downloading:** Fetch video and audio streams in multiple resolutions and formats powered by `yt-dlp`.
- **Hardware-Accelerated Video Upscaling:** Uses **FFmpeg** with **NVIDIA NVENC** GPU acceleration for fast upscaling, transcoding, and audio/video muxing.
- **Local FastAPI Engine:** Lightweight `uvicorn` REST API managing download queues, real-time progress, and background tasks.
- **Cross-Platform Client:** Built with **Flutter** for a responsive UI across Windows Desktop and Android.
- **Transparent & Reproducible Builds:** Packaged into a Windows installer via **PyInstaller** and **Inno Setup 6**, built openly via GitHub Actions.

## Tech Stack

| Component | Technology |
| :--- | :--- |
| **Backend API** | Python 3.10+, FastAPI, Uvicorn |
| **Media Engine** | `yt-dlp`, FFmpeg (NVIDIA NVENC supported) |
| **Frontend UI** | Flutter / Dart (Windows & Android) |
| **Packaging & CI** | PyInstaller, Inno Setup 6, GitHub Actions |

## Screenshots

| Main Dashboard & Download Queue | Upscaling & Format Options |
| :---: | :---: |
| ![Main Dashboard](docs/screenshots/main-ui.png) | ![Upscaling Options](docs/screenshots/upscale-settings.png) |

---

## Installation & Usage

### For End Users (Windows Installer)

1. Download the latest installer `.exe` and `SHA256SUMS.txt` from [**GitHub Releases**](https://github.com/aanarewak/YoutubeDownloader/releases).
2. Verify the installer checksum in PowerShell:
   ```powershell
   Get-FileHash .\ScanproYT-Setup.exe -Algorithm SHA256
   ```
3. Run the installer and follow the setup wizard (*if Windows SmartScreen appears on unsigned builds, click **More info** -> **Run anyway***).

### For Developers (Run from Source)

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/aanarewak/YoutubeDownloader.git](https://github.com/aanarewak/YoutubeDownloader.git)
   cd YoutubeDownloader
   ```
2. **Run the FastAPI backend:**
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn main:app --host 127.0.0.1 --port 8000 --reload
   ```
3. **Run the Flutter client:**
   ```bash
   flutter pub get
   flutter run -d windows
   ```

## Reproducible Build (Windows Installer)

```powershell
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "ScanproYT-Backend" main.py
flutter build windows --release
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\setup.iss
```

## Security, Contributing & License

- **Security Policy:** See [SECURITY.md](SECURITY.md) for supported versions, checksum verification, and private vulnerability reporting.
- **Contributing:** See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.
- **License:** See [LICENSE](LICENSE).
