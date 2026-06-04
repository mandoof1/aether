from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush


class HighlightOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.showFullScreen()
        self._rect: QRect | None = None
        self._text: str = ""
        self.hide()

    def highlight(self, x: int, y: int, width: int = 60, height: int = 40, text: str = ""):
        self._rect = QRect(x - width // 2, y - height // 2, width, height)
        self._text = text
        self.show()
        self.raise_()
        self.update()

    def clear_highlight(self):
        self._rect = None
        self._text = ""
        self.hide()

    def paintEvent(self, event):
        if self._rect is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pen = QPen(QColor("#4fc3f7"), 3)
        painter.setPen(pen)
        brush = QBrush(QColor(79, 195, 247, 30))
        painter.setBrush(brush)
        painter.drawRoundedRect(self._rect, 8, 8)

        if self._text:
            painter.setPen(QPen(QColor("#ffffff"), 1))
            painter.drawText(self._rect.adjusted(4, 4, -4, -4),
                             Qt.AlignmentFlag.AlignCenter, self._text)

        painter.end()
