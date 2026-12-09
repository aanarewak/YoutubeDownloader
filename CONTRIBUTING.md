# Contributing to YouTube Downloader & Auto-Upscaler

Contributions to **YouTube Downloader & Auto-Upscaler** (https://github.com/aanarewak/YoutubeDownloader) are welcome—including bug reports, feature suggestions, documentation updates, and pull requests.

## Ways to Contribute

- **Report Bugs:** Open an issue with steps to reproduce, expected behavior, and error logs.
- **Suggest Enhancements:** Propose new features, UI improvements, or hardware upscaling optimizations.
- **Submit Pull Requests:** Fork the repository, create a feature branch, and submit a PR.

## Development Setup

- **Windows Desktop (`desktop-windows/`):** Python 3.10+, PySide6, `yt-dlp`, FFmpeg, PyInstaller, Inno Setup 6.
- **Android Mobile (`mobile-android/`):** Flutter SDK, Android SDK / Kotlin, `youtubedl-android`, FFmpeg.

### Workflow

1. Fork the repository and clone `https://github.com/aanarewak/YoutubeDownloader.git`.
2. Create a dedicated feature branch (`git checkout -b feat/your-feature`).
3. Test your changes on Windows and/or Android before opening a Pull Request.
4. Do not commit `.env` files, API keys, signing keystores, or compiled build artifacts.
