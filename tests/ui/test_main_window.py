import os
import json
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, QUrl, Qt
from PySide6.QtGui import QColor, QDragEnterEvent, QDropEvent, QImage, QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QScrollArea, QPushButton, QSpinBox

from photo_batch_renamer.ui.main_window import MainWindow
from photo_batch_renamer.ui.photo_card import PhotoCard


def _application() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_main_window_has_only_the_confirmed_controls() -> None:
    _application()
    window = MainWindow()
    assert window.engineering_name_edit.objectName() == "engineeringNameEdit"
    assert window.borehole_prefix_edit.objectName() == "boreholePrefixEdit"
    assert window.start_number.objectName() == "startNumberSpinBox"
    assert window.end_number.objectName() == "endNumberSpinBox"
    assert window.save_button.text() == "保存并重命名"
    assert len(window.findChildren(QPushButton, "savePreviewButton")) == 0
    assert len(window.findChildren(QPushButton, "refreshThumbnailButton")) == 0


def test_generating_range_creates_numbered_cards_and_in_place_disables_destination() -> None:
    _application()
    window = MainWindow()
    window.engineering_name_edit.setText("工程")
    window.borehole_prefix_edit.setText("ZK")
    window.start_number.setText("1")
    window.end_number.setText("3")
    window.generate_cards()
    assert [card.number for card in window.cards] == [1, 2, 3]
    assert window.cards[0].number_label.text() == "ZK1"
    window.in_place_mode.setChecked(True)
    assert not window.destination_edit.isEnabled()


def test_assigning_photo_refreshes_its_target_filename(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path / "settings"))
    _application()
    source = tmp_path / "raw.JPG"
    source.write_bytes(b"not a real image")
    window = MainWindow()
    window.engineering_name_edit.setText("工程")
    window.borehole_prefix_edit.setText("ZK")
    window.start_number.setText("1")
    window.end_number.setText("1")
    window.generate_cards()
    window.assign_dropped_files(window.cards[0], [source])
    assert window.cards[0].filename_label.text() == "工程 ZK1.JPG"


def test_startup_creates_twelve_cards_and_keeps_horizontal_scrolling_disabled(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _application()
    window = MainWindow()
    scroll = window.findChild(QScrollArea, "cardsScrollArea")
    assert len(window.cards) == 12
    assert scroll.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    assert scroll.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded


def test_import_sets_default_output_folder_without_import_popup(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path / "settings"))
    _application()
    source = tmp_path / "raw.jpg"
    source.write_bytes(b"not an image")
    window = MainWindow()
    called = []
    monkeypatch.setattr("photo_batch_renamer.ui.main_window.QMessageBox.information", lambda *args: called.append(args))
    window.assign_dropped_files(window.cards[0], [source])
    assert window.destination_edit.toPlainText() == str(tmp_path / "批量重命名")
    assert called == []


def test_card_grid_resizes_to_the_visible_startup_width_and_destination_wraps(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    application = _application()
    window = MainWindow()
    window.show()
    application.processEvents()
    window.relayout_cards()
    assert window.cards_scroll.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    assert sum(card.width() for card in window.cards[:6]) <= window.cards_scroll.viewport().width()
    assert isinstance(window.destination_edit, QPlainTextEdit)
    assert window.destination_edit.minimumHeight() >= 50


def test_half_screen_uses_four_readable_columns(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    application = _application()
    window = MainWindow()
    window.resize(960, 1040)
    window.show()
    application.processEvents()
    window.relayout_cards()
    assert window._card_columns == 4
    assert window.cards[0].width() >= 190


def test_prefix_updates_card_labels_and_target_names(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _application()
    source = tmp_path / "photo.jpg"
    source.write_bytes(b"not an image")
    window = MainWindow()
    window.engineering_name_edit.setText("海口项目 ")
    window.borehole_prefix_edit.setText("SK")
    window.assign_dropped_files(window.cards[0], [source])
    assert window.cards[0].number_label.text() == "SK1"
    assert window.cards[0].filename_label.text() == "海口项目 SK1.jpg"


def test_startup_restores_assigned_files_and_marks_missing_files(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    existing = tmp_path / "exists.jpg"
    existing.write_bytes(b"not an image")
    config = tmp_path / "PhotoBatchRenamer" / "config.json"
    config.parent.mkdir()
    config.write_text(json.dumps({
        "engineering_name": "工程 ", "borehole_prefix": "SK", "start": 1, "end": 2,
        "assignments": {"1": str(existing), "2": str(tmp_path / "missing.jpg")},
    }), encoding="utf-8")
    _application()
    window = MainWindow()
    assert window.cards[0].item.source_path == existing
    assert window.cards[0].number_label.text() == "SK1"
    assert window.cards[0].filename_edit.text() == "工程 SK1.jpg"
    assert window.cards[1].item.source_path == tmp_path / "missing.jpg"
    assert window.cards[1].is_missing


def test_dropping_a_new_photo_replaces_a_restored_missing_photo(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _application()
    replacement = tmp_path / "replacement.jpg"
    replacement.write_bytes(b"not an image")
    window = MainWindow()
    window.cards[0].mark_missing(tmp_path / "gone.jpg", "工程 ZK1.jpg")
    window.assign_dropped_files(window.cards[0], [replacement])
    assert window.cards[0].item.source_path == replacement
    assert not window.cards[0].is_missing
    assert "#fca5a5" not in window.cards[0].preview.styleSheet()


def test_rule_controls_use_two_rows_and_end_number_regenerates_cards(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    application = _application()
    window = MainWindow()
    window.show()
    application.processEvents()
    assert window.engineering_name_edit.y() < window.borehole_prefix_edit.y()
    assert window.engineering_name_edit.width() > window.borehole_prefix_edit.width()
    assert not any(button.text() == "生成方框" for button in window.findChildren(QPushButton))
    window.end_number.setText("4")
    assert [card.number for card in window.cards] == [1, 2, 3, 4]
    assert window.file_format_label.text() == "文件名格式：工程名称+钻孔前缀+编号"


def test_missing_card_has_only_one_warning_inside_preview(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _application()
    window = MainWindow()
    card = window.cards[0]
    card.mark_missing(tmp_path / "missing.jpg", "工程 ZK1.jpg")
    assert "⚠" in card.preview.text()
    assert not hasattr(card, "missing_indicator")


def test_clear_button_requires_confirmation_and_only_removes_task_references(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path / "settings"))
    _application()
    source = tmp_path / "photo.jpg"
    source.write_bytes(b"not an image")
    window = MainWindow()
    window.assign_dropped_files(window.cards[0], [source])
    monkeypatch.setattr("photo_batch_renamer.ui.main_window.QMessageBox.question", lambda *args: QMessageBox.StandardButton.Cancel)
    window.clear_all_photos()
    assert window.cards[0].item.source_path == source
    monkeypatch.setattr("photo_batch_renamer.ui.main_window.QMessageBox.question", lambda *args: QMessageBox.StandardButton.Yes)
    window.clear_all_photos()
    assert all(card.item.source_path is None for card in window.cards)
    assert source.is_file()
    assert window.clear_button.styleSheet() == window.destination_button.styleSheet()


def test_fluent_visual_shell_uses_named_surfaces_and_action_hierarchy(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _application()
    window = MainWindow()

    assert window.centralWidget().objectName() == "appRoot"
    assert window.rule_surface.objectName() == "surfaceCard"
    assert window.mode_surface.objectName() == "surfaceCard"
    assert window.destination_surface.objectName() == "surfaceCard"
    assert window.cards_overlay.objectName() == "floatingActions"
    assert window.save_button.objectName() == "primaryActionButton"
    assert window.clear_button.objectName() == "clearActionButton"
    assert window.destination_button.objectName() == "primaryActionButton"


def test_photo_card_uses_the_compact_fluent_visual_parts(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _application()
    card = MainWindow().cards[0]

    assert card.number_label.objectName() == "numberBadge"
    assert card.preview.objectName() == "previewArea"
    assert card.filename_label.objectName() == "filenameLabel"
    assert card.remove_button.objectName() == "removePhotoButton"


def test_range_uses_natural_number_text_inputs_and_floating_table_actions(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    application = _application()
    window = MainWindow()
    window.show()
    application.processEvents()

    assert isinstance(window.start_number, QLineEdit)
    assert isinstance(window.end_number, QLineEdit)
    assert not window.findChildren(QSpinBox)
    assert window.clear_button.parentWidget() is window.clear_overlay
    assert window.save_button.parentWidget() is window.cards_overlay


def test_card_manual_filename_is_used_as_a_custom_target_name(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    source = tmp_path / "raw.jpg"
    source.write_bytes(b"photo")
    _application()
    window = MainWindow()
    window.assign_dropped_files(window.cards[0], [source])

    window.cards[0].filename_edit.setText("现场照片.jpeg")
    window.cards[0].filename_edit.editingFinished.emit()

    assert window.cards[0].item.custom_name == "现场照片.jpeg"
    assert window._custom_target_names() == {1: "现场照片.jpeg"}


def test_preview_dialog_starts_on_clicked_photo_and_switches_between_photos(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    first = tmp_path / "first.jpg"
    second = tmp_path / "second.png"
    first.write_bytes(b"first")
    second.write_bytes(b"second")
    _application()
    window = MainWindow()
    window.assign_dropped_files(window.cards[0], [first, second])

    dialog = window.create_preview_dialog(window.cards[1])
    assert dialog.current_index == 1
    dialog.previous_photo()
    assert dialog.current_index == 0
    dialog.next_photo()
    assert dialog.current_index == 1


def test_confirmed_clear_resets_photo_references_and_naming_defaults(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _application()
    window = MainWindow()
    window.engineering_name_edit.setText("测试工程")
    window.borehole_prefix_edit.setText("SK")
    window.start_number.setText("3")
    window.end_number.setText("8")
    monkeypatch.setattr("photo_batch_renamer.ui.main_window.QMessageBox.question", lambda *args: QMessageBox.StandardButton.Yes)

    window.clear_all_photos()

    assert window.engineering_name_edit.text() == ""
    assert window.borehole_prefix_edit.text() == ""
    assert window.start_number.text() == "1"
    assert window.end_number.text() == "12"
    assert [card.number for card in window.cards] == list(range(1, 13))


def test_manual_filename_survives_regenerating_the_card_range(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    source = tmp_path / "raw.jpg"
    source.write_bytes(b"photo")
    _application()
    window = MainWindow()
    window.assign_dropped_files(window.cards[0], [source])
    window.cards[0].filename_edit.setText("保留名称.jpg")
    window.cards[0].filename_edit.editingFinished.emit()

    window.end_number.setText("6")

    assert window.cards[0].item.custom_name == "保留名称.jpg"


def test_preview_uses_hover_arrows_keyboard_navigation_and_synced_filename(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    first = tmp_path / "first.jpg"
    second = tmp_path / "second.png"
    first_image = QImage(400, 400, QImage.Format.Format_RGB32)
    first_image.fill(QColor("#2563eb"))
    assert first_image.save(str(first))
    second_image = QImage(400, 400, QImage.Format.Format_RGB32)
    second_image.fill(QColor("#16a34a"))
    assert second_image.save(str(second))
    application = _application()
    window = MainWindow()
    window.engineering_name_edit.setText("测试工程")
    window.borehole_prefix_edit.setText("BK")
    window.assign_dropped_files(window.cards[0], [first, second])
    dialog = window.create_preview_dialog(window.cards[0])
    dialog.show()
    application.processEvents()

    assert dialog.filename_edit.text() == "测试工程 BK1.jpg"
    assert dialog.previous_button.parentWidget() is dialog.image_label
    assert dialog.next_button.parentWidget() is dialog.image_label
    assert dialog._opacity_effects[dialog.next_button].opacity() == 0.0
    QTest.mouseMove(dialog.image_label, dialog.image_label.rect().center())
    QTest.qWait(220)
    assert dialog._opacity_effects[dialog.next_button].opacity() > 0.9
    QTest.mouseMove(dialog.image_label, QPoint(1, 1))
    QTest.qWait(220)
    assert dialog._opacity_effects[dialog.next_button].opacity() < 0.1
    dialog.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier))
    assert dialog.current_index == 1
    dialog.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Left, Qt.KeyboardModifier.NoModifier))
    assert dialog.current_index == 0
    dialog.filename_edit.setText("预览修改.jpeg")
    dialog.filename_edit.editingFinished.emit()
    assert window.cards[0].filename_edit.text() == "预览修改.jpeg"
    window.cards[0].filename_edit.setText("主界面修改.png")
    window.cards[0].filename_edit.editingFinished.emit()
    assert dialog.filename_edit.text() == "主界面修改.png"


def test_empty_borehole_prefix_uses_the_gray_zk_default_and_primary_action_style(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    application = _application()
    window = MainWindow()
    window.show()
    application.processEvents()

    assert window.borehole_prefix_edit.text() == ""
    assert window.borehole_prefix_edit.placeholderText() == "ZK"
    assert window.naming_stem() == "xxx工程项目 ZK"
    assert window.cards[0].number_label.text() == "ZK1"
    assert window.clear_button.objectName() == "clearActionButton"
    assert window.destination_button.objectName() == "primaryActionButton"
    title_positions = [surface.findChild(QLabel, "surfaceTitle").y() for surface in (window.rule_surface, window.mode_surface, window.destination_surface)]
    assert title_positions[0] == title_positions[1] == title_positions[2]


def test_clear_action_floats_at_left_and_photo_grid_uses_a_white_surface(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    application = _application()
    window = MainWindow()
    window.show()
    application.processEvents()

    assert window.clear_overlay.objectName() == "floatingClearAction"
    assert window.clear_overlay.x() < window.cards_overlay.x()
    assert window.cards_grid_host.objectName() == "cardsGridHost"


def test_many_cards_keep_usable_drop_targets_and_enable_vertical_scrolling(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    application = _application()
    window = MainWindow()
    window.resize(1280, 820)
    window.end_number.setText("24")
    window.show()
    application.processEvents()
    window.relayout_cards()

    viewport = window.cards_scroll.viewport()
    assert window.cards_scroll.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded
    assert window.cards_grid_host.height() > viewport.height()
    assert window.cards_scroll.verticalScrollBar().maximum() > 0
    assert window.cards[0].height() >= 180
    assert window.cards[0].preview.minimumHeight() >= 100
    rightmost_card = window.cards[5]
    rightmost_edge = rightmost_card.mapToGlobal(rightmost_card.rect().topRight()).x()
    viewport_edge = viewport.mapToGlobal(viewport.rect().topRight()).x()
    assert rightmost_edge <= viewport_edge
    assert len([card for card in window.findChildren(PhotoCard) if card.isVisible()]) == len(window.cards)


def test_file_drop_on_card_filename_field_reaches_bk26(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    source = tmp_path / "bk26.jpg"
    source.write_bytes(b"photo")
    _application()
    window = MainWindow()
    window.end_number.setText("36")
    card = window.cards[25]
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(source))])
    enter_event = QDragEnterEvent(QPoint(10, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    event = QDropEvent(QPointF(10, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)

    QApplication.sendEvent(card.filename_edit, enter_event)
    QApplication.sendEvent(card.filename_edit, event)

    assert card.item.source_path == source


def test_file_drop_over_floating_save_action_reaches_underlying_bk36(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    source = tmp_path / "bk36.jpg"
    source.write_bytes(b"photo")
    application = _application()
    window = MainWindow()
    window.resize(1280, 820)
    window.end_number.setText("50")
    window.show()
    application.processEvents()
    window.relayout_cards()
    application.processEvents()
    card = window.cards[35]
    viewport = window.cards_scroll.viewport()
    card_content_y = card.mapTo(window.cards_grid_host, QPoint(0, 0)).y()
    window.cards_scroll.verticalScrollBar().setValue(card_content_y - window.cards_overlay.y())
    application.processEvents()
    card_rect = card.rect().translated(card.mapTo(viewport, QPoint(0, 0)))
    overlap = card_rect.intersected(window.cards_overlay.geometry())
    assert not overlap.isEmpty()
    drop_position = overlap.center() - window.cards_overlay.pos()
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(source))])
    enter_event = QDragEnterEvent(drop_position, Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    event = QDropEvent(QPointF(drop_position), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)

    QApplication.sendEvent(window.cards_overlay, enter_event)
    QApplication.sendEvent(window.cards_overlay, event)

    assert card.item.source_path == source


@pytest.mark.parametrize("target_number", [26, 32, 36, 37, 50])
def test_dropping_an_already_loaded_photo_moves_it_to_the_requested_empty_card(
    monkeypatch: object, tmp_path: Path, target_number: int
) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    source = tmp_path / "loaded.jpg"
    source.write_bytes(b"photo")
    _application()
    window = MainWindow()
    window.end_number.setText("50")
    original = window.cards[0]
    target = window.cards[target_number - 1]
    window.assign_dropped_files(original, [source])
    original.set_custom_name("自定义照片名.jpg")

    window.assign_dropped_files(target, [source])

    assert original.item.source_path is None
    assert target.item.source_path == source
    assert target.item.custom_name == "自定义照片名.jpg"


def test_empty_engineering_name_uses_the_default_prefix_in_card_filenames(monkeypatch: object, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    source = tmp_path / "raw.jpg"
    source.write_bytes(b"photo")
    _application()
    window = MainWindow()

    window.assign_dropped_files(window.cards[0], [source])

    assert window.cards[0].filename_edit.text() == "xxx工程项目 ZK1.jpg"
