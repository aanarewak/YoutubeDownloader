import json
import os
from pathlib import Path
from core.paths import get_app_data_dir, get_js_runtime_spec, get_session_cookie_path

if os.name == "nt":
    import winreg


def is_windows_dark_mode() -> bool:
    if os.name != "nt":
        return True
    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return val == 0
    except Exception:
        return True


DEFAULT_CONFIG = {
    "theme": "system",
    "output_dir": str(Path.home() / "Downloads" / "ScanproYT"),
    "auto_clipboard": False,
    "embed_subtitles": False,
    "embed_metadata": True,
    "skip_existing": False,
    "parallel_limit": 2,
    "encoder_mode": "auto",
    "ffmpeg_custom_path": "",
    "google_logged_in": False,
    "google_account_hint": "",
}


class AppConfig:
    def __init__(self):
        self.config_file = get_app_data_dir() / "settings.json"
        self.data = dict(DEFAULT_CONFIG)
        self.load()

    def load(self):
        if self.config_file.exists():
            try:
                self.data.update(json.loads(self.config_file.read_text(encoding="utf-8")))
            except Exception:
                pass
        self.data.pop("auth_mode", None)
        self.data.pop("auth_browser", None)
        self.data.pop("auth_cookie_file", None)

    def save(self):
        self.config_file.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def get(self, key: str, default=None):
        return self.data.get(key, default if default is not None else DEFAULT_CONFIG.get(key))

    def set(self, key: str, value):
        self.data[key] = value
        self.save()

    def is_authenticated(self) -> bool:
        cpath = get_session_cookie_path()
        return bool(self.get("google_logged_in", False)) and cpath.exists() and cpath.stat().st_size > 50

    def get_strategy_chain(self) -> list[list[str]]:
        """Menyusun urutan strategi anti-blokir & resolusi penuh (1080p60 / 4K)."""
        base = ["--force-ipv4", "--geo-bypass", "--remote-components", "ejs:github"]
        js_spec = get_js_runtime_spec()
        if js_spec:
            base.extend(["--js-runtimes", js_spec])

        if self.is_authenticated():
            cfile = str(get_session_cookie_path())
            return [
                [*base, "--cookies", cfile],
                [*base, "--cookies", cfile, "--extractor-args", "youtube:player_client=web,tv,web_safari"],
                [*base, "--extractor-args", "youtube:player_client=tv,web_safari"],
                [*base],
            ]
        return [
            [*base],
            [*base, "--extractor-args", "youtube:player_client=tv,web_safari"],
            [*base, "--extractor-args", "youtube:player_client=web_embedded,tv,mweb"],
        ]

    def logout_google(self):
        self.set("google_logged_in", False)
        self.set("google_account_hint", "")
        cpath = get_session_cookie_path()
        if cpath.exists():
            try:
                cpath.unlink()
            except Exception:
                pass