import math
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap


def _render_icon(draw_fn, color_hex: str, size: int = 24) -> QIcon:
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    draw_fn(p, QColor(color_hex), size)
    p.end()
    return QIcon(pix)


def build_app_icon() -> QIcon:
    icon = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        pix = QPixmap(s, s)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        grad = QLinearGradient(0, 0, s, s)
        grad.setColorAt(0.0, QColor("#e11d48"))
        grad.setColorAt(1.0, QColor("#f59e0b"))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(grad))
        m = s * 0.06
        p.drawRoundedRect(QRectF(m, m, s - 2 * m, s - 2 * m), s * 0.24, s * 0.24)
        p.setBrush(QBrush(QColor("#ffffff")))
        tri = QPainterPath()
        tri.moveTo(s * 0.38, s * 0.28)
        tri.lineTo(s * 0.72, s * 0.50)
        tri.lineTo(s * 0.38, s * 0.72)
        tri.closeSubpath()
        p.drawPath(tri)
        p.end()
        icon.addPixmap(pix)
    return icon


def icon_search(color: str, size: int = 22) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 2.0, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(QRectF(s * 0.18, s * 0.18, s * 0.48, s * 0.48))
        p.drawLine(QPointF(s * 0.60, s * 0.60), QPointF(s * 0.84, s * 0.84))
    return _render_icon(draw, color, size)


def icon_arrow_right(color: str, size: int = 22) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 2.1, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(QPointF(s * 0.22, s * 0.50), QPointF(s * 0.78, s * 0.50))
        p.drawLine(QPointF(s * 0.54, s * 0.26), QPointF(s * 0.78, s * 0.50))
        p.drawLine(QPointF(s * 0.54, s * 0.74), QPointF(s * 0.78, s * 0.50))
    return _render_icon(draw, color, size)


def icon_moon(color: str, size: int = 22) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(c))
        path = QPainterPath()
        path.addEllipse(QRectF(s * 0.20, s * 0.16, s * 0.64, s * 0.68))
        cut = QPainterPath()
        cut.addEllipse(QRectF(s * 0.38, s * 0.10, s * 0.56, s * 0.58))
        p.drawPath(path.subtracted(cut))
    return _render_icon(draw, color, size)


def icon_sun(color: str, size: int = 22) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 1.9, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(QBrush(c))
        p.drawEllipse(QRectF(s * 0.33, s * 0.33, s * 0.34, s * 0.34))
        for i in range(8):
            ang = i * (math.pi / 4.0)
            p.drawLine(
                QPointF(s * 0.5 + math.cos(ang) * s * 0.26, s * 0.5 + math.sin(ang) * s * 0.26),
                QPointF(s * 0.5 + math.cos(ang) * s * 0.38, s * 0.5 + math.sin(ang) * s * 0.38),
            )
    return _render_icon(draw, color, size)


def icon_key_user(color: str, size: int = 22) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawEllipse(QRectF(s * 0.16, s * 0.32, s * 0.26, s * 0.26))
        p.drawLine(QPointF(s * 0.42, s * 0.45), QPointF(s * 0.84, s * 0.45))
        p.drawLine(QPointF(s * 0.68, s * 0.45), QPointF(s * 0.68, s * 0.62))
        p.drawLine(QPointF(s * 0.82, s * 0.45), QPointF(s * 0.82, s * 0.64))
    return _render_icon(draw, color, size)


def icon_settings(color: str, size: int = 22) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 2.0, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(QRectF(s * 0.34, s * 0.34, s * 0.32, s * 0.32))
        for i in range(8):
            ang = i * (math.pi / 4.0)
            p.drawLine(
                QPointF(s * 0.5 + math.cos(ang) * s * 0.25, s * 0.5 + math.sin(ang) * s * 0.25),
                QPointF(s * 0.5 + math.cos(ang) * s * 0.38, s * 0.5 + math.sin(ang) * s * 0.38),
            )
    return _render_icon(draw, color, size)


def icon_folder(color: str, size: int = 20) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        path = QPainterPath()
        path.moveTo(s * 0.16, s * 0.26)
        path.lineTo(s * 0.42, s * 0.26)
        path.lineTo(s * 0.50, s * 0.36)
        path.lineTo(s * 0.84, s * 0.36)
        path.lineTo(s * 0.84, s * 0.76)
        path.lineTo(s * 0.16, s * 0.76)
        path.closeSubpath()
        p.drawPath(path)
    return _render_icon(draw, color, size)


def icon_play_circle(color: str, size: int = 20) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawEllipse(QRectF(s * 0.14, s * 0.14, s * 0.72, s * 0.72))
        p.setBrush(QBrush(c))
        tri = QPainterPath()
        tri.moveTo(s * 0.42, s * 0.34)
        tri.lineTo(s * 0.66, s * 0.50)
        tri.lineTo(s * 0.42, s * 0.66)
        tri.closeSubpath()
        p.drawPath(tri)
    return _render_icon(draw, color, size)


def icon_pause_circle(color: str, size: int = 20) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 1.8, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(QRectF(s * 0.14, s * 0.14, s * 0.72, s * 0.72))
        p.drawLine(QPointF(s * 0.41, s * 0.35), QPointF(s * 0.41, s * 0.65))
        p.drawLine(QPointF(s * 0.59, s * 0.35), QPointF(s * 0.59, s * 0.65))
    return _render_icon(draw, color, size)


def icon_close_circle(color: str, size: int = 20) -> QIcon:
    def draw(p: QPainter, c: QColor, s: int):
        p.setPen(QPen(c, 1.8, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(QRectF(s * 0.14, s * 0.14, s * 0.72, s * 0.72))
        p.drawLine(QPointF(s * 0.38, s * 0.38), QPointF(s * 0.62, s * 0.62))
        p.drawLine(QPointF(s * 0.62, s * 0.38), QPointF(s * 0.38, s * 0.62))
    return _render_icon(draw, color, size)


def build_hero_logo(color: str, w: int = 128, h: int = 90) -> QPixmap:
    pix = QPixmap(w, h)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    c = QColor(color)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(c))
    p.drawRoundedRect(QRectF(4, 4, w - 8, h - 8), 24, 24)
    p.setBrush(QBrush(QColor("#1e1e24") if c.lightness() > 90 else QColor("#f4f4f6")))
    tri = QPainterPath()
    tri.moveTo(w * 0.42, h * 0.31)
    tri.lineTo(w * 0.65, h * 0.50)
    tri.lineTo(w * 0.42, h * 0.69)
    tri.closeSubpath()
    p.drawPath(tri)
    p.end()
    return pix