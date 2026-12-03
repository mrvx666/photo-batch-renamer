"""Immersive, switchable full-size photo preview dialog."""

from pathlib import Path

from PySide6.QtCore import QEasingCurve, QEvent, QPropertyAnimation, QRect, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from photo_batch_renamer.models.task_item import PhotoTaskItem


class PreviewImageArea(QFrame):
    pass


class PreviewImageLabel(QLabel):
    hover_changed = Signal(bool)
    resized = Signal()

    def __init__(self, parent: object | None = None) -> None:
        super().__init__(parent)
        self._photo_hovered = False
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def displayed_pixmap_rect(self) -> QRect:
        pixmap = self.pixmap()
        if pixmap.isNull():
            return QRect()
        x = (self.width() - pixmap.width()) // 2
        y = (self.height() - pixmap.height()) // 2
        return QRect(x, y, pixmap.width(), pixmap.height())

    def _update_photo_hover(self, hovered: bool) -> None:
        if hovered != self._photo_hovered:
            self._photo_hovered = hovered
            self.hover_changed.emit(hovered)

    def mouseMoveEvent(self, event: object) -> None:  # type: ignore[override]
        self._update_photo_hover(self.displayed_pixmap_rect().contains(event.position().toPoint()))
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: object) -> None:  # type: ignore[override]
        self._update_photo_hover(False)
        super().leaveEvent(event)

    def resizeEvent(self, event: object) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self.resized.emit()


class PhotoPreviewDialog(QDialog):
    filename_changed = Signal(object, str)

    def __init__(self, items: list[PhotoTaskItem], current_index: int, parent: object | None = None) -> None:
        super().__init__(parent)
        self.items = items
        self.current_index = current_index
        self._opacity_effects: dict[QPushButton, QGraphicsOpacityEffect] = {}
        self._opacity_animations: dict[QPushButton, QPropertyAnimation] = {}
        self.setWindowTitle("照片预览")
        self.resize(900, 680)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        layout = QVBoxLayout(self)
        self.image_area = PreviewImageArea()
        self.image_area.setObjectName("previewImageArea")
        image_layout = QVBoxLayout(self.image_area)
        image_layout.setContentsMargins(0, 0, 0, 0)
        self.image_label = PreviewImageLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(540, 420)
        image_layout.addWidget(self.image_label)
        self.previous_button = self._arrow_button("‹", "上一张")
        self.next_button = self._arrow_button("›", "下一张")
        self.previous_button.clicked.connect(self.previous_photo)
        self.next_button.clicked.connect(self.next_photo)
        self.image_label.hover_changed.connect(self._set_navigation_visible)
        self.image_label.resized.connect(self._position_navigation)
        layout.addWidget(self.image_area, 1)
        self.filename_edit = QLineEdit()
        self.filename_edit.setObjectName("previewFilenameEdit")
        self.filename_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = self.filename_edit.font()
        font.setPointSize(16)
        self.filename_edit.setFont(font)
        self.filename_edit.setMinimumHeight(42)
        self.filename_edit.editingFinished.connect(self._store_filename)
        self.filename_edit.installEventFilter(self)
        layout.addWidget(self.filename_edit)
        self.position_label = QLabel()
        self.position_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.position_label)
        self._set_navigation_visible(False, immediate=True)
        self._refresh()

    def _arrow_button(self, glyph: str, tooltip: str) -> QPushButton:
        button = QPushButton(glyph, self.image_label)
        button.setToolTip(tooltip)
        button.setFixedSize(52, 52)
        button.setStyleSheet(
            "QPushButton { background:rgba(17,24,39,145); color:white; border:none; border-radius:26px; font-size:38px; padding-bottom:6px; }"
            "QPushButton:hover { background:rgba(17,24,39,210); }"
            "QPushButton:disabled { background:rgba(17,24,39,70); color:rgba(255,255,255,110); }"
        )
        effect = QGraphicsOpacityEffect(button)
        button.setGraphicsEffect(effect)
        self._opacity_effects[button] = effect
        return button

    def _position_navigation(self) -> None:
        photo_rect = self.image_label.displayed_pixmap_rect()
        if photo_rect.isEmpty():
            return
        inset = 14
        y = photo_rect.center().y() - self.previous_button.height() // 2
        self.previous_button.move(photo_rect.left() + inset, y)
        self.next_button.move(photo_rect.right() - self.next_button.width() - inset + 1, y)
        self.previous_button.raise_()
        self.next_button.raise_()

    def _set_navigation_visible(self, visible: bool, *, immediate: bool = False) -> None:
        for button in (self.previous_button, self.next_button):
            button.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not visible)
            effect = self._opacity_effects[button]
            animation = self._opacity_animations.get(button)
            if animation:
                animation.stop()
            if immediate:
                effect.setOpacity(1.0 if visible else 0.0)
                continue
            animation = QPropertyAnimation(effect, b"opacity", self)
            animation.setDuration(180)
            animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
            animation.setStartValue(effect.opacity())
            animation.setEndValue(1.0 if visible else 0.0)
            self._opacity_animations[button] = animation
            animation.start()

    def previous_photo(self) -> None:
        if self.current_index > 0:
            self.current_index -= 1
            self._refresh()

    def next_photo(self) -> None:
        if self.current_index < len(self.items) - 1:
            self.current_index += 1
            self._refresh()

    def _store_filename(self) -> None:
        item = self.items[self.current_index]
        item.custom_name = self.filename_edit.text().strip() or None
        self.filename_changed.emit(item, item.custom_name or "")

    def sync_item_name(self, item: PhotoTaskItem, name: str) -> None:
        if item is self.items[self.current_index]:
            self.filename_edit.setText(name)

    def _refresh(self) -> None:
        item = self.items[self.current_index]
        source = Path(item.source_path)  # Main window filters missing sources.
        pixmap = QPixmap(str(source))
        if pixmap.isNull():
            self.image_label.setPixmap(QPixmap())
            self.image_label.setText("无法加载图片预览")
        else:
            self.image_label.setText("")
            self.image_label.setPixmap(pixmap.scaled(self.image_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.filename_edit.setText(item.custom_name or item.suggested_name or source.name)
        self.position_label.setText(f"{self.current_index + 1} / {len(self.items)}")
        self.previous_button.setEnabled(self.current_index > 0)
        self.next_button.setEnabled(self.current_index < len(self.items) - 1)
        self._position_navigation()

    def eventFilter(self, watched: object, event: object) -> bool:  # type: ignore[override]
        if watched is self.filename_edit and isinstance(event, QEvent) and event.type() == QEvent.Type.KeyPress:
            key_event = event  # PySide6 supplies QKeyEvent for KeyPress events.
            if key_event.key() == Qt.Key.Key_Left:
                self.previous_photo()
                return True
            if key_event.key() == Qt.Key.Key_Right:
                self.next_photo()
                return True
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event: object) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Left:
            self.previous_photo()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Right:
            self.next_photo()
            event.accept()
            return
        super().keyPressEvent(event)

    def resizeEvent(self, event: object) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._refresh()
