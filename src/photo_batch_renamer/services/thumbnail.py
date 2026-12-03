from pathlib import Path

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtGui import QImage


class ThumbnailLoader(QObject):
    loaded = Signal(str, QImage)
    failed = Signal(str)

    @Slot(str)
    def load(self, filename: str) -> None:
        image = QImage(filename)
        if image.isNull():
            self.failed.emit(filename)
            return
        self.loaded.emit(filename, image.scaled(200, 150, aspectMode=1, mode=1))
