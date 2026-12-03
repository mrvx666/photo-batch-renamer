from pathlib import Path

from PySide6.QtCore import QMimeData, QPoint, Qt, Signal
from PySide6.QtGui import QDrag, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from photo_batch_renamer.models.task_item import PhotoTaskItem


class PhotoCard(QFrame):
    files_dropped = Signal(object, object)
    card_dropped = Signal(object, object)
    removed = Signal(object)
    name_changed = Signal(object, str)
    preview_requested = Signal(object)

    def __init__(self, number: int, parent: object | None = None) -> None:
        super().__init__(parent)
        self.number = number
        self.item = PhotoTaskItem(number)
        self.is_missing = False
        self.setAcceptDrops(True)
        self.setMinimumSize(205, 245)
        self.setObjectName("photoCard")
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        self.number_label = QLabel(f"ZK{number}")
        self.number_label.setObjectName("numberBadge")
        self.remove_button = QPushButton("×")
        self.remove_button.setObjectName("removePhotoButton")
        self.remove_button.setToolTip("移除照片")
        self.remove_button.setFixedSize(24, 24)
        self.remove_button.clicked.connect(lambda: self.removed.emit(self))
        header.addWidget(self.number_label)
        header.addStretch()
        header.addWidget(self.remove_button)
        layout.addLayout(header)
        self.preview = QLabel("拖入照片")
        self.preview.setObjectName("previewArea")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.preview.setMinimumHeight(155)
        layout.addWidget(self.preview)
        self.filename_edit = QLineEdit("拖入照片")
        self.filename_edit.setObjectName("filenameLabel")
        self.filename_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.filename_edit.setReadOnly(True)
        self.filename_edit.editingFinished.connect(self._store_custom_name)
        self.filename_label = self.filename_edit
        layout.addWidget(self.filename_edit)
        self._drag_start: QPoint | None = None
        self._original_pixmap = QPixmap()
        self._set_empty_visual()

    def _store_custom_name(self) -> None:
        if self.item.source_path and not self.is_missing:
            self.item.custom_name = self.filename_edit.text().strip() or None
            self.name_changed.emit(self, self.item.custom_name or "")

    def _set_empty_visual(self) -> None:
        self.is_missing = False
        self.item.custom_name = None
        self.item.suggested_name = None
        self.remove_button.setVisible(False)
        self.preview.setText("🖼\n拖入照片")
        self.preview.setPixmap(QPixmap())
        self.preview.setStyleSheet("")
        self._original_pixmap = QPixmap()
        self.filename_edit.setReadOnly(True)
        self.filename_edit.setText("拖入照片")

    def assign(self, source: Path, preview_name: str) -> None:
        self.item.source_path = source
        self.item.custom_name = None
        self.item.suggested_name = preview_name
        self.is_missing = False
        self.preview.setStyleSheet("")
        self.remove_button.setVisible(True)
        if not source.is_file():
            self.mark_missing(source, preview_name)
            return
        self._original_pixmap = QPixmap(str(source))
        if not self._original_pixmap.isNull():
            self.refresh_thumbnail()
        else:
            self.preview.setText("缩略图加载失败")
        self.filename_edit.setReadOnly(False)
        self.filename_edit.setText(preview_name)

    def mark_missing(self, source: Path, preview_name: str) -> None:
        self.item.source_path = source
        self.item.custom_name = None
        self.item.suggested_name = preview_name
        self.is_missing = True
        self.remove_button.setVisible(True)
        self.preview.setPixmap(QPixmap())
        self.preview.setText("⚠\n原文件不存在")
        self.preview.setStyleSheet("color:#dc2626; border:2px dashed #fca5a5; border-radius:10px; font-weight:bold;")
        self.filename_edit.setReadOnly(True)
        self.filename_edit.setText(preview_name)

    def set_custom_name(self, name: str | None) -> None:
        self.item.custom_name = name.strip() if name else None
        if self.item.custom_name:
            self.filename_edit.setText(self.item.custom_name)
        elif self.item.suggested_name:
            self.filename_edit.setText(self.item.suggested_name)

    def set_number_label(self, prefix: str) -> None:
        self.number_label.setText(f"{prefix}{self.number}")

    def refresh_thumbnail(self) -> None:
        if not self._original_pixmap.isNull():
            self.preview.setPixmap(self._original_pixmap.scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event: object) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self.refresh_thumbnail()

    def clear(self) -> None:
        self.item.source_path = None
        self._set_empty_visual()

    def update_preview_name(self, preview_name: str) -> None:
        self.item.suggested_name = preview_name
        if self.item.source_path and not self.item.custom_name:
            self.filename_edit.setText(preview_name)

    def dragEnterEvent(self, event: object) -> None:  # type: ignore[override]
        event.acceptProposedAction()

    def dropEvent(self, event: object) -> None:  # type: ignore[override]
        mime = event.mimeData()
        if mime.hasUrls():
            self.files_dropped.emit(self, [Path(url.toLocalFile()) for url in mime.urls()])
        elif isinstance(event.source(), PhotoCard):
            self.card_dropped.emit(event.source(), self)
        event.acceptProposedAction()

    def mousePressEvent(self, event: object) -> None:  # type: ignore[override]
        if self.item.source_path:
            self._drag_start = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: object) -> None:  # type: ignore[override]
        if self.item.source_path and self._drag_start and (event.position().toPoint() - self._drag_start).manhattanLength() > 10:
            drag = QDrag(self)
            drag.setMimeData(QMimeData())
            drag.exec(Qt.DropAction.MoveAction)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: object) -> None:  # type: ignore[override]
        if self.item.source_path and self._drag_start and (event.position().toPoint() - self._drag_start).manhattanLength() <= 10:
            self.preview_requested.emit(self)
        self._drag_start = None
        super().mouseReleaseEvent(event)
