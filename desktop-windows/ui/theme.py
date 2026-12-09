import ctypes
import os

DARK_PALETTE = {
    "bg": "#141418",
    "surface": "#1e1e24",
    "surface_alt": "#282830",
    "border": "#3a3a46",
    "text": "#f4f4f6",
    "text_muted": "#b0b0bc",
    "accent": "#f59e0b",
    "accent_hover": "#fbbf24",
    "accent_text": "#141418",
    "success": "#22c55e",
    "danger": "#ef4444",
    "hero_logo": "#2c2c36",
}

LIGHT_PALETTE = {
    "bg": "#f4f5f7",
    "surface": "#ffffff",
    "surface_alt": "#eef0f4",
    "border": "#d4d7df",
    "text": "#18181b",
    "text_muted": "#52525b",
    "accent": "#e11d48",
    "accent_hover": "#be123c",
    "accent_text": "#ffffff",
    "success": "#16a34a",
    "danger": "#dc2626",
    "hero_logo": "#d4d7df",
}


def apply_native_titlebar_theme(widget, dark: bool):
    """Mengubah warna title bar Windows 10/11 mengikuti mode gelap atau terang."""
    if os.name != "nt":
        return
    try:
        hwnd = int(widget.winId())
        value = ctypes.c_int(1 if dark else 0)
        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20 (Windows 11 & Win10 20H1+)
        res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(value), ctypes.sizeof(value)
        )
        if res != 0:
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 19, ctypes.byref(value), ctypes.sizeof(value)
            )
    except Exception:
        pass


def build_stylesheet(dark: bool) -> str:
    p = DARK_PALETTE if dark else LIGHT_PALETTE
    return f"""
    QMainWindow, QDialog, QMessageBox, QWidget#RootWidget {{
        background-color: {p['bg']};
        color: {p['text']};
        font-family: "Segoe UI", sans-serif;
        font-size: 13px;
    }}
    QLabel, QCheckBox, QRadioButton {{
        color: {p['text']};
        background: transparent;
    }}
    QLabel#MutedText {{
        color: {p['text_muted']};
    }}
    QLabel#BadgeTag {{
        background-color: {p['surface_alt']};
        color: {p['accent']};
        border: 1px solid {p['border']};
        border-radius: 5px;
        padding: 2px 8px;
        font-size: 11px;
        font-weight: 700;
    }}
    QFrame#TopBar {{
        background-color: {p['surface']};
        border-bottom: 1px solid {p['border']};
    }}
    QFrame#SearchBox {{
        background-color: {p['surface_alt']};
        border: 1px solid {p['border']};
        border-radius: 10px;
    }}
    QFrame#SearchBox:focus-within {{
        border: 1px solid {p['accent']};
    }}
    QLineEdit#UrlInput {{
        background: transparent;
        border: none;
        color: {p['text']};
        selection-background-color: {p['accent']};
        selection-color: {p['accent_text']};
        font-size: 14px;
        padding: 6px 4px;
    }}
    QPushButton#IconBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 8px;
        padding: 6px;
    }}
    QPushButton#IconBtn:hover {{
        background-color: {p['surface_alt']};
        border: 1px solid {p['border']};
    }}
    QPushButton#PrimaryBtn {{
        background-color: {p['accent']};
        color: {p['accent_text']};
        border: none;
        border-radius: 8px;
        padding: 9px 18px;
        font-weight: 700;
        font-size: 13px;
    }}
    QPushButton#PrimaryBtn:hover {{
        background-color: {p['accent_hover']};
    }}
    QPushButton#PrimaryBtn:disabled {{
        background-color: {p['surface_alt']};
        color: {p['text_muted']};
    }}
    QPushButton#SecondaryBtn {{
        background-color: {p['surface_alt']};
        color: {p['text']};
        border: 1px solid {p['border']};
        border-radius: 8px;
        padding: 9px 18px;
        font-weight: 600;
    }}
    QPushButton#SecondaryBtn:hover {{
        border: 1px solid {p['accent']};
    }}
    QComboBox, QLineEdit#FieldInput {{
        background-color: {p['surface_alt']};
        color: {p['text']};
        border: 1px solid {p['border']};
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 13px;
    }}
    QComboBox::drop-down {{
        border: none;
        width: 26px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p['surface']};
        color: {p['text']};
        border: 1px solid {p['border']};
        selection-background-color: {p['accent']};
        selection-color: {p['accent_text']};
        outline: 0;
    }}
    QScrollArea, QScrollArea > QWidget > QWidget {{
        background: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        background: {p['bg']};
        width: 8px;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical {{
        background: {p['border']};
        border-radius: 4px;
        min-height: 24px;
    }}
    QFrame#QueueRow {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: 10px;
    }}
    QFrame#QueueRow:hover {{
        border: 1px solid {p['accent']};
    }}
    QProgressBar {{
        background-color: {p['surface_alt']};
        border: none;
        border-radius: 3px;
        height: 6px;
        text-align: center;
    }}
    QProgressBar::chunk {{
        background-color: {p['accent']};
        border-radius: 3px;
    }}
    QListWidget {{
        background-color: {p['surface_alt']};
        color: {p['text']};
        border: 1px solid {p['border']};
        border-radius: 8px;
        padding: 4px;
    }}
    QListWidget::item {{
        color: {p['text']};
        padding: 8px;
        border-radius: 6px;
    }}
    QListWidget::item:selected {{
        background-color: {p['surface']};
        color: {p['text']};
    }}
    """