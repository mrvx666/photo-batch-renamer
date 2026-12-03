import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QPlainTextEdit, QScrollArea

from photo_batch_renamer.ui.dialogs import create_empty_cards_dialog


def _application() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_empty_cards_dialog_shows_all_numbers_in_a_scrollable_list() -> None:
    _application()
    numbers = tuple(range(1, 49))

    dialog = create_empty_cards_dialog(None, numbers, "BK")
    number_list = dialog.findChild(QLabel, "emptyCardNumbers")
    scroll_area = dialog.findChild(QScrollArea, "emptyCardNumbersScroll")

    assert dialog.minimumWidth() >= 500
    assert dialog.findChild(QPlainTextEdit, "emptyCardNumbers") is None
    assert number_list is not None
    assert "BK1" in number_list.text()
    assert "BK48" in number_list.text()
    assert "ZK1" not in number_list.text()
    assert scroll_area is not None
    assert scroll_area.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded
