# Security Policy

## Supported Versions

Only the latest released version of **YouTube Downloader & Auto-Upscaler** (`aanarewak/YoutubeDownloader`) receives active security updates (`yt-dlp`, `youtubedl-android`, `FFmpeg`, Python/PySide6, and Flutter dependencies).

| Version | Supported |
| :--- | :--- |
| Latest | Yes |
| < 1.0 | No |

## Build & Release Integrity

- Official Windows installers (`.exe`) and Android packages (`.apk`) are built transparently via **GitHub Actions** directly from https://github.com/aanarewak/YoutubeDownloader.
- Every release published under **GitHub Releases** includes a `SHA256SUMS.txt` checksum file so users can verify binary integrity prior to installation.

## Reporting a Vulnerability

1. **Do not** open a public GitHub Issue for undisclosed security vulnerabilities.
2. Report privately via **GitHub Security Advisories** (**Security** tab -> **Advisories** -> **Report a vulnerability**) at https://github.com/aanarewak/YoutubeDownloader/security.
3. Include reproduction steps, affected component (`desktop-windows` or `mobile-android`), and OS details. Expect an initial response within **48-72 hours**.
