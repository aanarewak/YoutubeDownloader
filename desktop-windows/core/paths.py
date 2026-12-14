import os
import shutil
import sys
from pathlib import Path


def get_app_data_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ScanproYT"
    base.mkdir(parents=True, exist_ok=True)
    return base


def get_session_cookie_path() -> Path:
    return get_app_data_dir() / "google_session.txt"


def get_web_profile_dir() -> Path:
    p = get_app_data_dir() / "web_profile"
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def get_bundled_bin_dir() -> Path:
    bdir = get_base_dir() / "bin"
    bdir_str = str(bdir)
    if bdir.exists() and bdir_str not in os.environ.get("PATH", ""):
        os.environ["PATH"] = bdir_str + os.pathsep + os.environ.get("PATH", "")
    return bdir


def get_icon_path() -> str:
    ico = get_base_dir() / "assets" / "app_icon.ico"
    return str(ico) if ico.exists() else ""


def get_ffmpeg_path(custom_path: str = "") -> str:
    if custom_path and Path(custom_path).exists():
        return custom_path
    return str(get_bundled_bin_dir() / "ffmpeg.exe")


def get_js_runtime_spec() -> str:
    local_bin = get_app_data_dir() / "bin"
    local_bin.mkdir(parents=True, exist_ok=True)
    target_qjs = local_bin / "qjs.exe"
    bundled_qjs = get_bundled_bin_dir() / "qjs.exe"
    if bundled_qjs.exists():
        if (not target_qjs.exists()) or (bundled_qjs.stat().st_size != target_qjs.stat().st_size):
            shutil.copy2(bundled_qjs, target_qjs)
    if target_qjs.exists():
        return f"quickjs:{target_qjs}"
    local_deno = local_bin / "deno.exe"
    if local_deno.exists() and local_deno.stat().st_size > 10_000_000:
        return f"deno:{local_deno}"
    return ""


def get_ytdlp_path() -> str:
    local_bin = get_app_data_dir() / "bin"
    local_bin.mkdir(parents=True, exist_ok=True)
    target_ytdlp = local_bin / "yt-dlp.exe"
    bundled_ytdlp = get_bundled_bin_dir() / "yt-dlp.exe"
    if bundled_ytdlp.exists():
        if (not target_ytdlp.exists()) or (bundled_ytdlp.stat().st_mtime > target_ytdlp.stat().st_mtime + 60):
            shutil.copy2(bundled_ytdlp, target_ytdlp)
    return str(target_ytdlp)