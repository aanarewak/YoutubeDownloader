# Contributing to ScanproYT

Contributions to **ScanproYT** (https://github.com/aanarewak/YoutubeDownloader) are welcome, including bug reports, feature suggestions, documentation updates, and pull requests.

## Ways to Contribute

- **Report Bugs:** Open an issue with steps to reproduce, expected behavior, and error logs.
- **Suggest Enhancements:** Propose new features or hardware acceleration improvements.
- **Submit Pull Requests:** Fork the repository, create a feature branch, and open a PR.

## Development Setup

- **Python 3.10+** (FastAPI, Uvicorn, `yt-dlp`)
- **FFmpeg** available in system `PATH`
- **Flutter SDK** (for Windows Desktop & Android client)
- **Inno Setup 6** (optional, for compiling the Windows installer)

### Workflow

```bash
git clone [https://github.com/aanarewak/YoutubeDownloader.git](https://github.com/aanarewak/YoutubeDownloader.git)
cd YoutubeDownloader
git checkout -b feat/your-feature-name
```

Keep commits focused and do not commit `.env` files, secrets, or compiled binaries.
