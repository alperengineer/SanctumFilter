import time

import cv2
from PyQt5.QtCore import QRect, Qt
from PyQt5.QtGui import QColor, QImage, QPainter
from PyQt5.QtWidgets import QWidget


class VideoWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.image = None
        self.result = None
        self.debug = False
        self.presentation_ms = 0
        self.setMinimumSize(480, 300)

    def present(self, result, debug=False, heart_enabled=False):
        start = time.perf_counter()
        rgb = cv2.cvtColor(result.frame, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        self.image = QImage(rgb.data, w, h, rgb.strides[0], QImage.Format_RGB888).copy()
        self.result, self.debug = result, debug
        self.heart_enabled = heart_enabled
        self.update()
        self.presentation_ms = (time.perf_counter() - start) * 1000

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#090b0e"))
        if self.image is None:
            painter.setPen(QColor("#FFC857"))
            painter.drawText(
                self.rect(), Qt.AlignCenter, "Ellerinle başka bir görünüm aç.\nBaşlat ile kaynağı açın."
            )
            return
        size = self.image.size().scaled(self.size(), Qt.KeepAspectRatio)
        rect = QRect(
            (self.width() - size.width()) // 2,
            (self.height() - size.height()) // 2,
            size.width(),
            size.height(),
        )
        painter.drawImage(rect, self.image)
        if self.debug:
            painter.setPen(QColor("#00ffb2"))
            for hand in self.result.debug_points:
                for x, y in hand:
                    painter.drawEllipse(
                        int(rect.x() + x * rect.width() / self.image.width()),
                        int(rect.y() + y * rect.height() / self.image.height()),
                        4,
                        4,
                    )
        if self.result.demo:
            text = "Demo — el takibi kullanılmıyor"
        elif self.result.vanish.hidden:
            return
        elif self.result.vanish.busy or self.result.vanish.ready:
            text = self.result.vanish.message
        elif self.result.gesture == "Kore kalbi":
            text = "♥  Kore kalbi"
        elif self.heart_enabled and self.result.hands == 1:
            text = self.result.heart_hint or "Kalp için avuç içinizi kendinize çevirin"
        else:
            text = "Portal hazır" if self.result.hands == 2 else "Portal için iki elinizi gösterin"
        painter.fillRect(12, 12, min(self.width() - 24, 340), 32, QColor(17, 19, 24, 220))
        painter.setPen(QColor("#FFF0C2"))
        painter.drawText(22, 33, text)
