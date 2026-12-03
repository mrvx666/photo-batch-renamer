from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QLabel,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


def _format_empty_card_numbers(numbers: tuple[int, ...], prefix: str) -> str:
    items = [f"{prefix}{number}" for number in numbers]
    return "\n".join("、".join(items[index:index + 8]) for index in range(0, len(items), 8))


def create_empty_cards_dialog(parent: QWidget | None, numbers: tuple[int, ...], prefix: str = "ZK") -> QDialog:
    dialog = QDialog(parent)
    dialog.setObjectName("emptyCardsDialog")
    dialog.setWindowTitle("存在空方框")
    dialog.setMinimumWidth(520)

    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(22, 20, 22, 18)
    layout.setSpacing(10)

    heading = QLabel("以下编号尚未放入照片：")
    layout.addWidget(heading)

    number_list = QLabel()
    number_list.setObjectName("emptyCardNumbers")
    number_list.setWordWrap(True)
    number_list.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    number_list.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
    number_list.setText(_format_empty_card_numbers(numbers, prefix))
    number_list.setContentsMargins(10, 8, 10, 8)

    number_scroll = QScrollArea()
    number_scroll.setObjectName("emptyCardNumbersScroll")
    number_scroll.setWidgetResizable(True)
    number_scroll.setFrameShape(QFrame.Shape.Box)
    number_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    number_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    number_scroll.setMinimumHeight(72)
    number_scroll.setMaximumHeight(180)
    number_scroll.setWidget(number_list)
    layout.addWidget(number_scroll)

    hint = QLabel("继续保存将跳过这些编号，是否继续？")
    hint.setWordWrap(True)
    layout.addWidget(hint)

    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Yes | QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QDialogButtonBox.StandardButton.Yes).setText("继续保存")
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    return dialog


def confirm_empty_cards(parent: QWidget, numbers: tuple[int, ...], prefix: str = "ZK") -> bool:
    return create_empty_cards_dialog(parent, numbers, prefix).exec() == QDialog.DialogCode.Accepted


def confirm_conflicts(parent: QWidget, conflicts: tuple[Path, ...]) -> bool:
    answer = QMessageBox.question(parent, "同名文件冲突", f"指定位置中存在同名文件，本次操作将覆盖这些文件。\n\n冲突文件数量：{len(conflicts)}\n\n是否继续？", QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
    return answer == QMessageBox.StandardButton.Ok
