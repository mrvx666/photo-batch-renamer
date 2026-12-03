import sys

from PySide6.QtWidgets import QApplication

from photo_batch_renamer.ui.main_window import MainWindow


def main() -> int:
    application = QApplication(sys.argv)
    application.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
