from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QTimer, Qt
from PySide6.QtGui import QIntValidator
from PySide6.QtWidgets import (
    QButtonGroup, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QRadioButton,
    QScrollArea, QVBoxLayout, QWidget,
)

from photo_batch_renamer.models.enums import SaveMode
from photo_batch_renamer.models.task_item import PhotoTaskItem
from photo_batch_renamer.services.file_planner import build_operation_plan
from photo_batch_renamer.services.settings import SettingsStore
from photo_batch_renamer.ui.dialogs import confirm_conflicts, confirm_empty_cards
from photo_batch_renamer.ui.photo_card import PhotoCard
from photo_batch_renamer.ui.preview_dialog import PhotoPreviewDialog
from photo_batch_renamer.ui.theme import application_stylesheet
from photo_batch_renamer.ui.workers import SaveWorker
from photo_batch_renamer.utils.filename_rules import FilenameRuleError, is_supported_image, parse_number_range, validate_fixed_text


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = SettingsStore()
        self.cards: list[PhotoCard] = []
        self.worker: SaveWorker | None = None
        self.setWindowTitle("照片批量整理与重命名工具")
        self.resize(1280, 820)
        self.setStyleSheet(application_stylesheet())
        self._build_ui()
        self._restore_settings()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("appRoot")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        self.top_container = QWidget()
        self.top_layout = QGridLayout(self.top_container)
        self.top_layout.setContentsMargins(0, 0, 0, 0)
        self.top_layout.setHorizontalSpacing(14)
        self.top_layout.setVerticalSpacing(14)
        self.rule_surface = self._rule_group()
        self.mode_surface = self._mode_group()
        self.destination_surface = self._destination_group()
        self._reflow_top_sections()
        layout.addWidget(self.top_container)
        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        self.grid.setContentsMargins(0, 0, 0, 96)
        grid_host = QWidget()
        grid_host.setObjectName("cardsGridHost")
        grid_host.setLayout(self.grid)
        self.cards_grid_host = grid_host
        scroll = QScrollArea()
        scroll.setObjectName("cardsScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setWidget(grid_host)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.cards_scroll = scroll
        layout.addWidget(scroll, 1)
        self.clear_overlay = QFrame(scroll.viewport())
        self.clear_overlay.setObjectName("floatingClearAction")
        clear_layout = QHBoxLayout(self.clear_overlay)
        clear_layout.setContentsMargins(8, 8, 8, 8)
        self.cards_overlay = QFrame(scroll.viewport())
        self.cards_overlay.setObjectName("floatingActions")
        for overlay in (self.clear_overlay, self.cards_overlay):
            overlay.setAcceptDrops(True)
            overlay.installEventFilter(self)
        bottom = QHBoxLayout(self.cards_overlay)
        bottom.setContentsMargins(10, 10, 10, 10)
        bottom.setSpacing(8)
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.clear_button = QPushButton("一键清空")
        self.clear_button.setObjectName("clearActionButton")
        self.clear_button.setMinimumHeight(38)
        self.clear_button.clicked.connect(self.clear_all_photos)
        self.save_button = QPushButton("保存并重命名")
        self.save_button.setObjectName("primaryActionButton")
        self.save_button.setMinimumHeight(44)
        self.save_button.clicked.connect(self.save)
        clear_layout.addWidget(self.clear_button)
        bottom.addWidget(self.progress)
        bottom.addWidget(self.save_button)
        QTimer.singleShot(0, self._position_cards_overlay)

    def _surface(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        surface = QFrame()
        surface.setObjectName("surfaceCard")
        layout = QVBoxLayout(surface)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        label = QLabel(title)
        label.setObjectName("surfaceTitle")
        label.setFixedHeight(22)
        label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(label)
        return surface, layout

    def _rule_group(self) -> QFrame:
        group, layout = self._surface("命名规则")
        first_row = QHBoxLayout()
        self.engineering_name_edit = QLineEdit()
        self.engineering_name_edit.setObjectName("engineeringNameEdit")
        self.engineering_name_edit.setPlaceholderText("例如：xxx工程项目")
        self.borehole_prefix_edit = QLineEdit()
        self.borehole_prefix_edit.setObjectName("boreholePrefixEdit")
        self.borehole_prefix_edit.setPlaceholderText("ZK")
        self.borehole_prefix_edit.setMaximumWidth(90)
        self.engineering_name_edit.textChanged.connect(self.refresh_card_text)
        self.borehole_prefix_edit.textChanged.connect(self.refresh_card_text)
        self.start_number = QLineEdit("1")
        self.start_number.setObjectName("startNumberSpinBox")
        self.start_number.setValidator(QIntValidator(1, 1000, self))
        self.start_number.setMaximumWidth(72)
        self.end_number = QLineEdit("12")
        self.end_number.setObjectName("endNumberSpinBox")
        self.end_number.setValidator(QIntValidator(1, 1000, self))
        self.end_number.setMaximumWidth(72)
        self.end_number.textChanged.connect(self._auto_generate_cards)
        self.start_number.textChanged.connect(self._auto_generate_cards)
        first_row.addWidget(QLabel("工程名称")); first_row.addWidget(self.engineering_name_edit, 1)
        second_row = QHBoxLayout()
        second_row.addWidget(QLabel("钻孔前缀")); second_row.addWidget(self.borehole_prefix_edit)
        second_row.addWidget(QLabel("起始")); second_row.addWidget(self.start_number)
        second_row.addWidget(QLabel("结束")); second_row.addWidget(self.end_number)
        second_row.addStretch()
        layout.addLayout(first_row)
        layout.addLayout(second_row)
        self.file_format_label = QLabel("文件名格式：工程名称+钻孔前缀+编号")
        self.file_format_label.setObjectName("formatHint")
        layout.addWidget(self.file_format_label)
        return group

    def _number_range(self) -> tuple[int, int] | None:
        try:
            start = int(self.start_number.text())
            end = int(self.end_number.text())
        except ValueError:
            return None
        if 1 <= start <= end <= 1000:
            return start, end
        return None

    def _auto_generate_cards(self, _value: str) -> None:
        if self._number_range() is not None:
            self.generate_cards()

    def _mode_group(self) -> QFrame:
        group, layout = self._surface("保存方式")
        self.copy_mode = QRadioButton("复制到指定目录")
        self.move_mode = QRadioButton("移动到指定目录")
        self.in_place_mode = QRadioButton("原目录直接重命名")
        self.copy_mode.setChecked(True)
        self.mode_group = QButtonGroup(self)
        for button in (self.copy_mode, self.move_mode, self.in_place_mode):
            self.mode_group.addButton(button)
            layout.addWidget(button)
        self.in_place_mode.toggled.connect(self._update_destination_state)
        return group

    def _destination_group(self) -> QFrame:
        group, layout = self._surface("目标文件夹")
        self.destination_edit = QPlainTextEdit()
        self.destination_edit.setMinimumHeight(54)
        self.destination_edit.setMaximumHeight(54)
        self.destination_edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.destination_edit.setPlaceholderText("选择输出文件夹")
        choose = QPushButton("选择文件夹")
        choose.setObjectName("primaryActionButton")
        choose.clicked.connect(self.choose_destination)
        self.destination_button = choose
        layout.addWidget(self.destination_edit)
        layout.addWidget(choose)
        return group

    def _reflow_top_sections(self) -> None:
        while self.top_layout.count():
            self.top_layout.takeAt(0)
        for column in range(4):
            self.top_layout.setColumnStretch(column, 0)
        if self.width() >= 1080:
            self.top_layout.addWidget(self.rule_surface, 0, 0, 1, 2)
            self.top_layout.addWidget(self.mode_surface, 0, 2)
            self.top_layout.addWidget(self.destination_surface, 0, 3)
            self.top_layout.setColumnStretch(0, 2)
            self.top_layout.setColumnStretch(1, 2)
            self.top_layout.setColumnStretch(2, 1)
            self.top_layout.setColumnStretch(3, 2)
        else:
            self.top_layout.addWidget(self.rule_surface, 0, 0, 1, 2)
            self.top_layout.addWidget(self.mode_surface, 1, 0)
            self.top_layout.addWidget(self.destination_surface, 1, 1)
            self.top_layout.setColumnStretch(0, 1)
            self.top_layout.setColumnStretch(1, 1)

    def _update_destination_state(self, in_place: bool) -> None:
        self.destination_edit.setEnabled(not in_place)
        self.destination_button.setEnabled(not in_place)

    def choose_destination(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择目标文件夹", self.destination_edit.toPlainText())
        if folder:
            self.destination_edit.setPlainText(folder)

    def generate_cards(self) -> None:
        try:
            number_range = self._number_range()
            if number_range is None:
                return
            numbers = parse_number_range(*number_range)
        except FilenameRuleError as error:
            QMessageBox.warning(self, "命名规则错误", str(error))
            return
        previous_assignments = {
            card.number: (card.item.source_path, card.item.custom_name)
            for card in self.cards
            if card.item.source_path
        }
        for card in self.cards:
            self.grid.removeWidget(card)
            card.hide()
            card.setParent(None)
            card.deleteLater()
        self.cards = [PhotoCard(number) for number in numbers]
        self._card_columns = 0
        for index, card in enumerate(self.cards):
            card.set_number_label(self.borehole_prefix())
            card.files_dropped.connect(self.assign_dropped_files)
            card.card_dropped.connect(self.swap_cards)
            card.removed.connect(lambda current: current.clear())
            card.preview_requested.connect(self.show_preview)
            self.grid.addWidget(card, index, 0)
            previous_assignment = previous_assignments.get(card.number)
            if previous_assignment:
                previous_source, previous_name = previous_assignment
                if previous_source.is_file():
                    card.assign(previous_source, self.default_target_name(card.number, previous_source))
                    card.set_custom_name(previous_name)
                else:
                    card.mark_missing(previous_source, self.default_target_name(card.number, previous_source))
        QTimer.singleShot(0, self.relayout_cards)

    def relayout_cards(self) -> None:
        if not self.cards:
            return
        margins = self.grid.contentsMargins()
        scrollbar_width = 0
        if self.cards_scroll.verticalScrollBar().maximum() > 0:
            scrollbar_width = self.cards_scroll.verticalScrollBar().sizeHint().width()
        width = self.cards_scroll.viewport().width() - margins.left() - margins.right() - scrollbar_width
        if width >= 1100:
            columns = 6
        elif width >= 800:
            columns = 4
        elif width >= 590:
            columns = 3
        else:
            columns = 2
        if columns != self._card_columns:
            for index, card in enumerate(self.cards):
                self.grid.removeWidget(card)
                self.grid.addWidget(card, index // columns, index % columns)
            self._card_columns = columns
        available = max(90, width - self.grid.horizontalSpacing() * (columns - 1))
        card_width = max(90, available // columns)
        card_height = max(180, min(260, int(card_width * 1.18)))
        preview_height = max(100, card_height - 78)
        for card in self.cards:
            card.setFixedSize(card_width, card_height)
            card.preview.setMinimumHeight(preview_height)
            card.preview.setMaximumHeight(preview_height)
            card.refresh_thumbnail()

    def _position_cards_overlay(self) -> None:
        viewport = self.cards_scroll.viewport()
        self.clear_overlay.adjustSize()
        self.cards_overlay.adjustSize()
        clear_x = 16
        clear_y = max(10, viewport.height() - self.clear_overlay.height() - 16)
        x = max(10, viewport.width() - self.cards_overlay.width() - 16)
        y = max(10, viewport.height() - self.cards_overlay.height() - 16)
        self.clear_overlay.move(clear_x, clear_y)
        self.cards_overlay.move(x, y)
        self.clear_overlay.raise_()
        self.cards_overlay.raise_()
        self.clear_overlay.show()
        self.cards_overlay.show()

    def resizeEvent(self, event: object) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._reflow_top_sections()
        QTimer.singleShot(0, self.relayout_cards)
        QTimer.singleShot(0, self._position_cards_overlay)

    def eventFilter(self, watched: object, event: object) -> bool:  # type: ignore[override]
        is_action_overlay = watched is self.clear_overlay or watched is self.cards_overlay
        if is_action_overlay and event.type() in (QEvent.Type.DragEnter, QEvent.Type.DragMove, QEvent.Type.Drop):
            mime = event.mimeData()
            if mime.hasUrls():
                if event.type() == QEvent.Type.Drop:
                    viewport = self.cards_scroll.viewport()
                    viewport_position = watched.mapTo(viewport, event.position().toPoint())
                    for card in self.cards:
                        card_rect = card.rect().translated(card.mapTo(viewport, QPoint(0, 0)))
                        if card_rect.contains(viewport_position):
                            self.assign_dropped_files(card, [Path(url.toLocalFile()) for url in mime.urls()])
                            break
                event.acceptProposedAction()
                return True
        return super().eventFilter(watched, event)

    def naming_stem(self) -> str:
        engineering_name = self.engineering_name_edit.text().strip() or "xxx工程项目"
        borehole_prefix = self.borehole_prefix()
        return f"{engineering_name} {borehole_prefix}".strip()

    def borehole_prefix(self) -> str:
        return self.borehole_prefix_edit.text().strip() or "ZK"

    def default_target_name(self, number: int, source: Path) -> str:
        return f"{self.naming_stem()}{number}{source.suffix}"

    def preview_name(self, card: PhotoCard) -> str:
        source = card.item.source_path
        return self.default_target_name(card.number, source) if source else "拖入照片"

    def refresh_card_text(self) -> None:
        prefix = self.borehole_prefix()
        for card in self.cards:
            card.set_number_label(prefix)
            card.update_preview_name(self.preview_name(card))

    def assign_dropped_files(self, card: PhotoCard, paths: list[Path]) -> None:
        valid = [path for path in paths if is_supported_image(path) and path.is_file()]
        if valid and not self.destination_edit.toPlainText().strip() and not self.in_place_mode.isChecked():
            self.destination_edit.setPlainText(str(valid[0].parent / "批量重命名"))
        unique_valid: list[Path] = []
        seen_sources: set[Path] = set()
        for source in valid:
            resolved_source = source.resolve()
            if resolved_source not in seen_sources:
                seen_sources.add(resolved_source)
                unique_valid.append(source)
        assigned_cards = {
            assigned.item.source_path.resolve(): assigned
            for assigned in self.cards
            if assigned.item.source_path
        }
        start = self.cards.index(card)
        targets = [candidate for candidate in self.cards[start:] if candidate.item.source_path is None or candidate.is_missing]
        for target, source in zip(targets, unique_valid):
            existing = assigned_cards.get(source.resolve())
            existing_custom_name = existing.item.custom_name if existing else None
            if existing and existing is not target:
                existing.clear()
            target.assign(source, self.default_target_name(target.number, source))
            target.set_custom_name(existing_custom_name)

    def swap_cards(self, source: PhotoCard, target: PhotoCard) -> None:
        source_path, target_path = source.item.source_path, target.item.source_path
        source_name, target_name = source.item.custom_name, target.item.custom_name
        if source_path:
            target.assign(source_path, self.default_target_name(target.number, source_path))
            target.set_custom_name(source_name)
        else:
            target.clear()
        if target_path:
            source.assign(target_path, self.default_target_name(source.number, target_path))
            source.set_custom_name(target_name)
        else:
            source.clear()

    def _custom_target_names(self) -> dict[int, str]:
        return {card.number: card.item.custom_name for card in self.cards if card.item.custom_name}

    def create_preview_dialog(self, selected_card: PhotoCard) -> PhotoPreviewDialog:
        preview_items = [card.item for card in self.cards if card.item.source_path and card.item.source_path.is_file()]
        selected_index = preview_items.index(selected_card.item)
        dialog = PhotoPreviewDialog(preview_items, selected_index, self)
        dialog.filename_changed.connect(self._sync_custom_name_from_preview)
        for card in self.cards:
            card.name_changed.connect(lambda changed_card, name, preview=dialog: preview.sync_item_name(changed_card.item, name))
        return dialog

    def _sync_custom_name_from_preview(self, item: PhotoTaskItem, name: str) -> None:
        for card in self.cards:
            if card.item is item:
                card.set_custom_name(name)
                return

    def show_preview(self, selected_card: PhotoCard) -> None:
        if not selected_card.item.source_path or not selected_card.item.source_path.is_file():
            return
        self.create_preview_dialog(selected_card).exec()

    def _mode(self) -> SaveMode:
        if self.move_mode.isChecked(): return SaveMode.MOVE
        if self.in_place_mode.isChecked(): return SaveMode.RENAME_IN_PLACE
        return SaveMode.COPY

    def save(self) -> None:
        if not self.cards or not any(card.item.source_path for card in self.cards):
            QMessageBox.warning(self, "无法保存", "当前没有可保存的照片。")
            return
        mode = self._mode()
        destination = None if mode is SaveMode.RENAME_IN_PLACE else Path(self.destination_edit.toPlainText().strip())
        try:
            plan = build_operation_plan([card.item for card in self.cards], self.naming_stem(), mode, destination, target_names=self._custom_target_names())
        except Exception as error:
            QMessageBox.warning(self, "无法保存", str(error)); return
        if plan.issues:
            QMessageBox.warning(self, "保存前校验失败", "\n".join(issue.message for issue in plan.issues)); return
        if plan.empty_numbers and not confirm_empty_cards(self, plan.empty_numbers, self.borehole_prefix()): return
        if plan.conflicts and not confirm_conflicts(self, plan.conflicts): return
        self._start_worker(plan, bool(plan.conflicts))

    def _start_worker(self, plan: object, allow_overwrite: bool) -> None:
        self.save_button.setEnabled(False); self.progress.setVisible(True); self.progress.setRange(0, len(plan.items))
        self.worker = SaveWorker(plan, allow_overwrite, self)
        self.worker.progress.connect(lambda done, total, name: self.progress.setValue(done))
        self.worker.completed.connect(self._operation_done)
        self.worker.failed.connect(lambda message: self._operation_done(None, message))
        self.worker.start()

    def _operation_done(self, result: object | None, error: str = "") -> None:
        self.save_button.setEnabled(True); self.progress.setVisible(False)
        if error: QMessageBox.critical(self, "操作失败", error); return
        QMessageBox.information(self, "操作完成", f"成功：{result.succeeded}\n失败：{result.failed}\n覆盖文件：{result.overwritten}")

    def _restore_settings(self) -> None:
        values = self.settings.load()
        legacy_text = str(values.get("fixed_text", "")).strip()
        engineering_name = str(values.get("engineering_name", legacy_text)).strip()
        borehole_prefix = str(values.get("borehole_prefix", "")).strip()
        if "engineering_name" not in values and legacy_text.endswith("ZK"):
            engineering_name = legacy_text[:-2].strip()
        self.engineering_name_edit.setText(engineering_name)
        self.borehole_prefix_edit.setText(borehole_prefix)
        self.destination_edit.setPlainText(str(values.get("destination", "")))
        self.start_number.setText(str(values.get("start", 1)))
        self.end_number.setText(str(values.get("end", 12)))
        mode = values.get("mode", SaveMode.COPY.value)
        {SaveMode.COPY.value: self.copy_mode, SaveMode.MOVE.value: self.move_mode, SaveMode.RENAME_IN_PLACE.value: self.in_place_mode}.get(mode, self.copy_mode).setChecked(True)
        self.generate_cards()
        assignments = values.get("assignments", {})
        custom_names = values.get("custom_names", {})
        if isinstance(assignments, dict):
            for card in self.cards:
                stored_path = assignments.get(str(card.number))
                if stored_path:
                    source = Path(str(stored_path))
                    if source.is_file():
                        card.assign(source, self.default_target_name(card.number, source))
                        if isinstance(custom_names, dict):
                            card.set_custom_name(str(custom_names.get(str(card.number), "")))
                    else:
                        card.mark_missing(source, self.default_target_name(card.number, source))

    def _current_assignments(self) -> dict[str, str]:
        return {str(card.number): str(card.item.source_path) for card in self.cards if card.item.source_path}

    def _save_state(self) -> None:
        self.settings.save({"engineering_name": self.engineering_name_edit.text(), "borehole_prefix": self.borehole_prefix_edit.text(), "destination": self.destination_edit.toPlainText(), "start": self.start_number.text(), "end": self.end_number.text(), "mode": self._mode().value, "assignments": self._current_assignments(), "custom_names": {str(number): name for number, name in self._custom_target_names().items()}})

    def clear_all_photos(self) -> None:
        answer = QMessageBox.question(
            self,
            "确认一键清空",
            "将清除所有方格中的照片引用，磁盘中的原始照片不会被删除。\n\n是否继续？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        for card in self.cards:
            card.clear()
        self.engineering_name_edit.clear()
        self.borehole_prefix_edit.clear()
        self.start_number.setText("1")
        self.end_number.setText("12")
        self.generate_cards()
        self._save_state()

    def closeEvent(self, event: object) -> None:  # type: ignore[override]
        self._save_state()
        event.accept()
